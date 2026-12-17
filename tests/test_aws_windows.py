"""Validate exact AWS file evidence and identity reuse."""

from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest

import aws_windows as lab


@pytest.mark.parametrize(
    "report,code,message,data,expected",
    [
        ("C-17", 0, "", lab.EXPECTED, True),
        ("C-18", 254, lab.DENIED + ": synthetic", None, False),
        ("C-17", 254, lab.DENIED + ": synthetic", None, False),
        ("C-18", 254, lab.DENIED + ": synthetic", b"", None),
        ("C-18", 1, lab.DENIED + ": synthetic", None, None),
        ("C-18", 254, "NoSuchKey", None, None),
        ("C-18", 254, "ExpiredToken", None, None),
        ("C-17", 0, "", lab.EXPECTED + b"!", None),
        ("C-18", 0, "", lab.EXPECTED, None),
    ],
)
def test_result(monkeypatch, report, code, message, data, expected):
    def run(args, **kw):
        assert args[1:3] == ["s3api", "get-object"]
        assert kw["env"]["AWS_SESSION_TOKEN"] == "synthetic"
        assert "AWS_PROFILE" not in kw["env"]
        if data is not None:
            Path(args[7]).write_bytes(data)
        return CompletedProcess(args, code, "", message)

    monkeypatch.setattr(lab.subprocess, "run", run)
    args = ("iamlabtest", report, {"AWS_SESSION_TOKEN": "synthetic"}, "000000000000")
    if expected is None:
        with pytest.raises(ValueError):
            lab.read(*args)
    else:
        assert lab.read(*args) is expected


def test_single_session(monkeypatch):
    exchange = Mock(return_value=CompletedProcess([], 0, "{}", ""))
    monkeypatch.setattr(lab, "_sts", exchange)
    auth = {"AWS_SESSION_TOKEN": "synthetic"}
    monkeypatch.setattr(lab, "credentials", lambda *args: auth)
    reader = Mock()
    monkeypatch.setattr(lab, "read", reader)
    monkeypatch.setattr(lab, "sample", lambda d, check, labels: [check("C-17") for _ in range(4)])
    role = "arn:aws:iam::000000000000:role/iam2027-s3-0123456789abcd"
    lab.measure(role, "job", "iamlabtest", "1800000120")
    exchange.assert_called_once()
    assert reader.call_count == 4
    assert all(call.args[2] is auth for call in reader.call_args_list)
    with pytest.raises(ValueError):
        lab.measure(role + "!", "job", "iamlabtest", "1800000120")
