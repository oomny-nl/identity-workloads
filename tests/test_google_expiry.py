import pytest

import google_expiry as lab

ACCOUNT = "worker@demo-iam.iam.gserviceaccount.com"
DENIED = (401, {"error": {"status": "UNAUTHENTICATED"}})


def test_same_token_and_one_wait(monkeypatch, capsys):
    requests = []
    replies = iter(
        [
            (200, {}),
            (
                401,
                {
                    "error": {
                        "status": "UNAUTHENTICATED",
                        "details": [{"reason": "ACCESS_TOKEN_EXPIRED"}],
                    }
                },
            ),
        ]
    )

    def request(account, token):
        requests.append((account, token))
        return next(replies)

    monkeypatch.setattr(lab, "_request", request)
    monkeypatch.setattr(lab.time, "sleep", requests.append)
    lab.measure(ACCOUNT, "synthetic")
    assert requests == [(ACCOUNT, "synthetic"), 660, (ACCOUNT, "synthetic")]
    output = capsys.readouterr().out
    assert "ACCESS_TOKEN_EXPIRED" in output
    assert ACCOUNT not in output and "synthetic" not in output


@pytest.mark.parametrize(
    "first,second",
    [
        (DENIED, DENIED),
        ((200, {"error": {}}), DENIED),
        ((200, {}), (200, {})),
        ((200, {}), (403, {"error": {"status": "PERMISSION_DENIED"}})),
        ((200, {}), (401, {"error": {"status": "OTHER"}})),
        ((200, {}), (500, {})),
    ],
)
def test_inconclusive_results_fail(monkeypatch, first, second):
    replies = iter([first, second])
    monkeypatch.setattr(lab, "_request", lambda *args: next(replies))
    monkeypatch.setattr(lab.time, "sleep", lambda seconds: None)
    with pytest.raises(ValueError):
        lab.measure(ACCOUNT, "synthetic")


@pytest.mark.parametrize("account,token", [("unknown", "item"), (ACCOUNT, ""), (ACCOUNT, "a\nb")])
def test_bad_input_never_reaches_google(monkeypatch, account, token):
    monkeypatch.setattr(lab, "_request", lambda *args: pytest.fail("unexpected request"))
    with pytest.raises(ValueError):
        lab.measure(account, token)
