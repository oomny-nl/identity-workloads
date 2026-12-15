import json

import pytest

from evidence import Decision, Evidence


def test_no_false_success():
    with pytest.raises(RuntimeError):
        Evidence("demo").record(Decision("a", "t", "r", False, "denied"), True, "ok", "ja")


def test_parity(monkeypatch, capsys):
    monkeypatch.setenv("TRACE_ID", "ab" * 16)
    monkeypatch.setenv("FORMAT", "json")
    outputs = []
    for language in ("nl", "en"):
        monkeypatch.setenv("LANGUAGE", language)
        Evidence("demo").record(Decision("a", "t", "r", True, "rule"), True, "ok", "ja")
        outputs.append(json.loads(capsys.readouterr().out))
    assert outputs[0] == outputs[1]
    assert outputs[0]["allowed"] is True


def test_invalid_trace(monkeypatch):
    monkeypatch.setenv("TRACE_ID", "untrusted")
    with pytest.raises(ValueError):
        Evidence("demo")


def test_localized_summary(monkeypatch, capsys):
    monkeypatch.delenv("FORMAT", raising=False)
    monkeypatch.delenv("TRACE_ID", raising=False)
    decision = Decision("agent", "write_note", "file", False, "review_required")
    for language, expected in (("nl", "01  NEE    Geweigerd."), ("en", "01  DENY   Denied.")):
        monkeypatch.setenv("LANGUAGE", language)
        Evidence("demo").record(decision, False, "Denied.", "Geweigerd.")
        lines = capsys.readouterr().out.splitlines()
        assert lines[0] == expected
        if language == "nl":
            assert lines == [expected]
        else:
            assert "review_required" in lines[1]
