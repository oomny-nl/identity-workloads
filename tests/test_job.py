from datetime import UTC, datetime, timedelta

from demo import JOBS, read_report, run
from relations import Relations


def test_scenario():
    run()


def test_orphan_and_unknown_file(tmp_path):
    store = Relations()
    job, orphan = JOBS
    now = datetime.now(UTC)
    store.grant(orphan.name, orphan.report, now, now + timedelta(hours=1))
    assert read_report(store, tmp_path, orphan, orphan.report, now) is None
    assert read_report(store, tmp_path, job, "unknown", now) is None
