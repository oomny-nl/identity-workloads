"""Protocol and timing failures must not produce evidence of a revoked grant."""

from unittest.mock import Mock

import pytest

import google_windows as lab
from cloud import EXPECTED

DENIED = b'{"error":{"code":403,"errors":[{"reason":"forbidden"}]}}'


@pytest.mark.parametrize(
    "status,data",
    [(200, b""), (401, DENIED), (404, DENIED), (403, b"{}"), (403, DENIED.replace(b"403", b"429"))],
)
def test_invalid_response(monkeypatch, status, data):
    connection = Mock()
    connection.getresponse.return_value = Mock(status=status, read=lambda _: data)
    monkeypatch.setattr(lab.http.client, "HTTPSConnection", lambda *a, **kw: connection)
    with pytest.raises((ValueError, KeyError)):
        lab.read("iamlabtest", "C-17", "synthetic")
    assert connection.close.call_count == (2 if status == 403 else 1)


@pytest.mark.parametrize("status", [200, 401, 403, 404, 500])
def test_plain_media_response_requires_independent_confirmation(monkeypatch, status):
    endpoint = Mock(side_effect=[(403, b"access denied"), (status, DENIED)])
    monkeypatch.setattr(lab, "_get", endpoint)
    if status == 403:
        assert not lab.read("iamlabtest", "C-18", "synthetic")
    else:
        with pytest.raises(ValueError):
            lab.read("iamlabtest", "C-18", "synthetic")
    assert [call.args[-1] for call in endpoint.call_args_list] == ["alt=media", "alt=json"]


@pytest.mark.parametrize("failure", [None, 1, 2, 4, 6, 7])
def test_windows(monkeypatch, failure):
    clock = Mock()
    clock.time.return_value = 1800000000
    clock.sleep.side_effect = lambda seconds: setattr(
        clock.time, "return_value", clock.time.return_value + seconds
    )
    monkeypatch.setattr(lab, "time", clock)
    connection = Mock()
    monkeypatch.setattr(lab.http.client, "HTTPSConnection", lambda *a, **kw: connection)
    allow = Mock(status=200, read=lambda _: EXPECTED)
    deny = Mock(status=403, read=lambda _: DENIED)
    results = [allow, deny, deny, deny, allow, deny, deny, deny]
    if failure is not None:
        results[failure] = deny if results[failure] is allow else allow
    connection.getresponse.side_effect = [
        item for result in results for item in ([result, result] if result is deny else [result])
    ]
    if failure is not None:
        with pytest.raises(ValueError):
            lab.measure("iamlabtest", "1800000100", "synthetic")
        return
    lab.measure("iamlabtest", "1800000100", "synthetic")
    assert connection.request.call_count == 14
    assert clock.time.return_value == 1800000325
    for call in connection.request.call_args_list:
        assert call.kwargs["headers"]["Authorization"] == "Bearer synthetic"


def test_initial_iam_propagation(monkeypatch):
    reader = Mock(side_effect=[False, True])
    monkeypatch.setattr(lab, "read", reader)
    monkeypatch.setattr(lab.time, "sleep", Mock())
    assert lab.initial_read("iamlabtest", "synthetic", int(lab.time.time()) + 90)
    assert reader.call_count == 2


def test_unavailable_first_grant(monkeypatch):
    reader = Mock(return_value=False)
    monkeypatch.setattr(lab, "read", reader)
    assert not lab.initial_read("iamlabtest", "synthetic", int(lab.time.time()) + 10)
    assert reader.call_count == 1


@pytest.mark.parametrize("value", ["", "tomorrow", "1800000000", "1800000261"])
def test_deadline(monkeypatch, value):
    monkeypatch.setattr(lab.time, "time", lambda: 1800000000)
    with pytest.raises(ValueError, match="before expiry"):
        lab.measure("iamlabtest", value, "synthetic")
