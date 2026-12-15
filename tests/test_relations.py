from datetime import UTC, datetime, timedelta

from relations import Relations


def test_effective_interval():
    store = Relations()
    now = datetime.now(UTC)
    delta = timedelta(seconds=1)
    store.grant("one", "report", now, now + delta)
    assert not store.check("one", "report", now - delta)
    assert store.check("one", "report", now)
    assert not store.check("two", "report", now)
    assert not store.check("one", "other", now)
    assert not store.check("one", "report", now + delta)
    store.revoke("one", "report")
    assert not store.check("one", "report", now)
