"""Inventory and access to synthetic files in an isolated report store."""

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from evidence import Decision, Evidence
from principals import authenticate
from relations import Relations


@dataclass(frozen=True)
class Workload:
    name: str
    owner: str | None
    report: str


JOBS = (
    Workload("report-job", "caseworker-7", "C-17.csv"),
    Workload("old-export", None, "C-18.csv"),
)


def read_report(
    store: Relations, root: Path, job: Workload, report: str, now: datetime
) -> str | None:
    """Only serve known files after checking both inventory and current assignment."""
    if job not in JOBS or not job.owner or report not in {j.report for j in JOBS}:
        return None
    if not store.check(job.name, report, now):
        return None
    if report != job.report:
        return None
    return hashlib.sha256((root / report).read_bytes()).hexdigest()


def run() -> None:
    log = Evidence("identity-workloads")
    store = Relations()
    now = datetime.now(UTC)
    end = now + timedelta(minutes=5)
    job, orphan = JOBS
    store.grant(authenticate(job.name), job.report, now, end)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for item in JOBS:
            (root / item.report).write_text(
                f"case,total\n{item.report[:-4]},17\n", encoding="utf-8"
            )

        def read(
            actor: Workload, file: str, at: datetime, expected: bool, labels: tuple[str, str]
        ) -> None:
            digest = read_report(store, root, actor, file, at)
            if digest and digest != hashlib.sha256(b"case,total\nC-17,17\n").hexdigest():
                raise RuntimeError("Unexpected report contents")
            rule = "owner_review" if not actor.owner else "file_assignment"
            log.record(
                Decision(
                    actor.name,
                    "read",
                    file,
                    digest is not None,
                    rule,
                    actor.owner or "unassigned",
                    end.isoformat(),
                ),
                expected,
                *labels,
            )

        read(
            job,
            job.report,
            now,
            True,
            ("Assigned report processed.", "Toegewezen rapport verwerkt."),
        )
        read(
            job,
            orphan.report,
            now,
            False,
            ("A second report is outside scope.", "Een tweede rapport valt buiten de opdracht."),
        )
        read(
            orphan,
            orphan.report,
            now,
            False,
            ("Owner missing. Review required.", "Eigenaar ontbreekt. Herbeoordeling nodig."),
        )
        read(
            job,
            job.report,
            end,
            False,
            ("The access window ended.", "De toegangstermijn is voorbij."),
        )
        store.revoke(job.name, job.report)
        read(
            job,
            job.report,
            now,
            False,
            (
                "Even within the window, removal takes effect.",
                "Ook binnen de termijn werkt intrekking.",
            ),
        )


if __name__ == "__main__":
    run()
