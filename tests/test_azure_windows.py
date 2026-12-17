"""Only verified file decisions at the intended times count as evidence."""

from unittest.mock import Mock

import pytest

import azure_windows as lab
from cloud import EXPECTED


@pytest.mark.parametrize(
    "report,status,reason,body",
    [
        ("C-17", 404, "BlobNotFound", b""),
        ("C-17", 401, "AuthenticationFailed", b""),
        ("C-17", 403, "AuthorizationFailure", b""),
        ("C-17", 200, None, EXPECTED + b"!"),
        ("C-18", 200, None, EXPECTED),
    ],
)
def test_unexpected_results(monkeypatch, report, status, reason, body):
    client = Mock()
    response = client.getresponse.return_value
    response.status = status
    response.read.return_value = body
    response.getheader.return_value = reason
    monkeypatch.setattr(lab.http.client, "HTTPSConnection", lambda *a, **kw: client)
    with pytest.raises(ValueError):
        lab.read("iamlabtest", report, "synthetic")
    client.close.assert_called_once()


@pytest.mark.parametrize("failure", [None, 1, 2, 4, 6, 7])
def test_windows(monkeypatch, failure, capsys):
    clock = Mock()
    clock.time.return_value = 1800000000
    clock.sleep.side_effect = lambda dt: setattr(clock.time, "return_value", clock.time() + dt)
    monkeypatch.setattr(lab, "time", clock)
    client = Mock()
    monkeypatch.setattr(lab.http.client, "HTTPSConnection", lambda *a, **kw: client)
    allow = Mock(status=200, read=lambda _: EXPECTED)
    deny = Mock(status=403, getheader=lambda _: "AuthorizationPermissionMismatch")
    results = [allow, deny, deny, deny, allow, deny, deny, deny]
    if failure is not None:
        results[failure] = deny if results[failure] is allow else allow
    client.getresponse.side_effect = results + [allow, deny] * 40
    if failure is not None:
        with pytest.raises(ValueError):
            lab.measure("iamlabtest", "1800000120", "synthetic")
        return
    lab.measure("iamlabtest", "1800000120", "synthetic")
    assert client.request.call_count == 8
    for call in client.request.call_args_list:
        assert call.kwargs["headers"]["Authorization"] == "Bearer synthetic"
    output = capsys.readouterr().out
    assert "synthetic" not in output
    assert output.count("C-18 HTTP 403") == 4
