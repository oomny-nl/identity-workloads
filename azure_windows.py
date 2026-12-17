"""Sample Azure Blob authorization with a single short-lived federated token."""

import http.client
import re
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import formatdate

from cloud import EXPECTED


def read(store: str, report: str, token: str) -> bool:
    """Require the assigned bytes or an explicit Azure permission denial."""
    if not re.fullmatch(r"iamlab[a-z0-9]{3,18}", store) or report not in ("C-17", "C-18"):
        raise ValueError("Invalid fixture")
    client = http.client.HTTPSConnection(store + ".blob.core.windows.net", timeout=10)
    headers = {
        "Authorization": "Bearer " + token,
        "x-ms-version": "2023-11-03",
        "x-ms-date": formatdate(usegmt=True),
    }
    try:
        client.request("GET", f"/reports/{report}.csv", headers=headers)
        response = client.getresponse()
        if response.status == 200 and report == "C-17" and response.read(128) == EXPECTED:
            return True
        reason = response.getheader("x-ms-error-code")
        if response.status == 403 and reason == "AuthorizationPermissionMismatch":
            return False
        raise ValueError(f"{report}: unexpected decision (HTTP {response.status})")
    finally:
        client.close()


def measure(store: str, deadline: str, token: str) -> None:
    """Check time-based expiry, reactivation and manual removal on the same token."""
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError("Missing or invalid storage token")
    sample(deadline, lambda report: read(store, report, token), ("HTTP 200", "HTTP 403"))


def sample(deadline: str, check: Callable[[str], bool], labels: tuple[str, str]) -> None:
    """Sample both objects in each window using the same authenticated reader."""
    if not re.fullmatch("[0-9]{10}", deadline) or not 10 < int(deadline) - time.time() < 360:
        raise ValueError("Start within six minutes of expiry")
    end = int(deadline)
    for label, offset, limit, expected in (
        ("initial", -360, 0, True),
        ("expired", 10, 50, False),
        ("renewed", 80, 115, True),
        ("removed", 160, 720, False),
    ):
        time.sleep(max(0, end + offset - time.time()))
        while True:
            granted = check("C-17")
            if check("C-18") or time.time() >= end + limit:
                raise ValueError(f"Unexpected result or timing for {label}")
            if granted == expected:
                break
            if label not in ("initial", "removed"):
                raise ValueError(f"Unexpected decision for {label}")
            time.sleep(15)
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        status = labels[0] if granted else labels[1]
        print(f"{stamp} {label}: C-17 {status}, C-18 {labels[1]}", flush=True)


if __name__ == "__main__":
    try:
        measure(sys.argv[1], sys.argv[2], sys.stdin.read().strip())
    except (ValueError, OSError, http.client.HTTPException, IndexError) as exc:
        sys.exit(f"Azure file check failed ({type(exc).__name__}). Check role and timing.")
