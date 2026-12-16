import json
from datetime import UTC, datetime, timedelta
from subprocess import CompletedProcess

import pytest

import aws_federation as lab

ROLE = f"arn:aws:iam::000000000000:role/{lab.ROLE}"
ARN = f"arn:aws:sts::000000000000:assumed-role/{lab.ROLE}/{lab.SESSION}"


def reply(data):
    return CompletedProcess([], 0, json.dumps(data), "")


def session():
    return reply(
        {
            "AssumedRoleUser": {"Arn": ARN},
            "Credentials": dict.fromkeys(
                ("AccessKeyId", "SecretAccessKey", "SessionToken"), "item"
            ),
        }
    )


def test_confirm_with_temporary_identity(monkeypatch):
    calls = []

    def run(command, **kwargs):
        calls.append(command[2])
        assert "test-input" not in str(command)
        if command[2] == lab.OPERATION:
            assert kwargs["input"] == "test-input"
            assert command[command.index("--web-identity-token") + 1] == "file:///dev/stdin"
            assert command[command.index("--role-arn") + 1] == ROLE
            assert command[command.index("--role-session-name") + 1] == lab.SESSION
            assert command[command.index("--duration-seconds") + 1] == "900"
            assert "AWS_ACCESS_KEY_ID" not in kwargs["env"]
            return session()
        assert kwargs["env"]["AWS_SESSION_TOKEN"] == "item"
        return reply({"Arn": ARN})

    monkeypatch.setattr(lab.subprocess, "run", run)
    assert "GetCallerIdentity" in lab.verify(ROLE, "test-input", "allow")
    assert calls == [lab.OPERATION, "get-caller-identity"]


def test_wrong_caller(monkeypatch):
    responses = iter([session(), reply({"Arn": "unexpected"})])
    monkeypatch.setattr(lab.subprocess, "run", lambda *a, **k: next(responses))
    with pytest.raises(ValueError):
        lab.verify(ROLE, "test-input", "allow")


@pytest.mark.parametrize("prefix", ["", "aws: [ERROR]: "])
@pytest.mark.parametrize("retry", ["", " (reached max retries: 0)"])
def test_only_explicit_sts_denial_passes(monkeypatch, prefix, retry):
    result = CompletedProcess([], 254, "", f"\n{prefix}{lab.DENIAL}{retry}: test")
    monkeypatch.setattr(lab.subprocess, "run", lambda *a, **k: result)
    assert "AccessDenied" in lab.verify(ROLE, "test-input", "deny")
    with pytest.raises(PermissionError):
        lab.verify(ROLE, "test-input", "allow")


@pytest.mark.parametrize(
    "response",
    [
        session(),
        CompletedProcess([], 254, "", "InvalidIdentityToken"),
        CompletedProcess([], 255, "", lab.DENIAL + ": test"),
        CompletedProcess([], 254, "", lab.DENIAL + " unknown: test"),
        CompletedProcess([], 254, "", "Network error"),
        CompletedProcess([], 254, "", "An error occurred (AccessDenied) when calling GetObject"),
    ],
)
def test_inconclusive_or_allowed_is_not_a_denial(monkeypatch, response):
    monkeypatch.setattr(lab.subprocess, "run", lambda *a, **k: response)
    with pytest.raises(ValueError):
        lab.verify(ROLE, "test-input", "deny")


@pytest.mark.parametrize("role,token,expected", [("other", "x", "allow"), (ROLE, "", "deny")])
def test_bad_input(role, token, expected):
    with pytest.raises(ValueError):
        lab.verify(role, token, expected)


class Clock(datetime):
    elapsed = 0.0

    @classmethod
    def now(cls, tz=None):
        return datetime(2030, 1, 1, tzinfo=tz) + timedelta(seconds=cls.elapsed)


@pytest.fixture
def clock(monkeypatch):
    def advance(seconds):
        Clock.elapsed += seconds

    monkeypatch.setattr(Clock, "elapsed", 0.0)
    monkeypatch.setattr(lab, "datetime", Clock)
    monkeypatch.setattr(lab.time, "sleep", advance)
    return Clock


def test_reuse_one_session_until_expiry(monkeypatch, clock, capsys):
    issued = json.loads(session().stdout)
    issued["Credentials"]["Expiration"] = "2030-01-01T00:15:00Z"
    calls = []

    def sts(operation, auth, **kwargs):
        calls.append((operation, clock.elapsed))
        if operation == lab.OPERATION:
            return reply(issued)
        assert auth["AWS_SESSION_TOKEN"] == "item"
        if clock.elapsed < 900:
            return reply({"Arn": ARN})
        return CompletedProcess([], 254, "", f"aws: [ERROR]: {lab.EXPIRED}: test")

    monkeypatch.setattr(lab, "_sts", sts)
    assert "GetCallerIdentity" in lab.verify(ROLE, "test-input", "expiry")
    assert calls == [(lab.OPERATION, 0)] + [("get-caller-identity", v) for v in (0, 840, 960)]
    output = capsys.readouterr().out
    assert "ExpiredToken" in output and "item" not in output and ARN not in output


@pytest.mark.parametrize(
    "last",
    [
        reply({"Arn": ARN}),
        CompletedProcess([], 254, "", lab.DENIAL + ": test"),
        CompletedProcess([], 254, "", "Network error"),
        CompletedProcess([], 255, "", lab.EXPIRED + ": test"),
    ],
)
def test_reject_inconclusive_expiry(monkeypatch, clock, last):
    responses = iter([reply({"Arn": ARN}), last])
    monkeypatch.setattr(lab, "_sts", lambda *args: next(responses))
    with pytest.raises(ValueError, match="expired STS session"):
        lab._expiry({}, ARN, (clock.now(UTC) + timedelta(seconds=900)).isoformat())


@pytest.mark.parametrize("seconds", [-1, 0, 600, 3600])
def test_unexpected_lifetime_stops_before_wait(clock, seconds):
    with pytest.raises(ValueError, match="lifetime"):
        lab._expiry({}, ARN, (clock.now(UTC) + timedelta(seconds=seconds)).isoformat())
    assert clock.elapsed == 0
