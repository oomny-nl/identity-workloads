"""Verify two IAM time windows and early removal with one federated credential."""

import http.client
import json
import os
import re
import sys
import time
from datetime import UTC, datetime

from cloud import EXPECTED


def read(store: str, report: str, token: str) -> bool:
    """Accept only the expected bytes or an explicit object access refusal."""
    connection = http.client.HTTPSConnection("storage.googleapis.com", timeout=10)
    try:
        connection.request(
            "GET",
            f"/storage/v1/b/{store}/o/{report}.csv?alt=media",
            headers={"Authorization": "Bearer " + token, "Cache-Control": "no-cache"},
        )
        response = connection.getresponse()
        payload = response.read(16384)
        print(f"{report}: HTTP {response.status}, {len(payload)} bytes", flush=True)
        if response.status == 200 and report == "C-17" and payload == EXPECTED:
            return True
        if response.status == 403:
            error = json.loads(payload)["error"]
            reasons = [item["reason"] for item in error["errors"]]
            if error["code"] == 403 and reasons == ["forbidden"]:
                return False
            raise ValueError("Unexpected refusal category")
        raise ValueError(f"{report}: unexpected storage response (HTTP {response.status})")
    finally:
        connection.close()


def initial_read(store: str, token: str, end: int) -> bool:
    """Allow a new binding to propagate, leaving time to check both objects."""
    for _ in range(10):
        if read(store, "C-17", token):
            return True
        if time.time() + 15 >= end:
            break
        time.sleep(10)
    return False


def measure(store: str, deadline: str, token: str) -> None:
    """Sample C-17 and C-18 at four agreed times without refreshing the token."""
    if not re.fullmatch(r"iamlab[a-z0-9]{3,18}", store):
        raise ValueError("Invalid lab bucket")
    if not re.fullmatch(r"[0-9]{10}", deadline) or not 5 < int(deadline) - time.time() < 260:
        raise ValueError("Start this job between 5 and 260 seconds before expiry")
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError("Missing or invalid access token")
    end = int(deadline)
    for label, at, before, expected in (
        ("initial", 0, end, True),
        ("expired", end + 10, end + 60, False),
        ("renewed", end + 70, end + 120, True),
        ("removed", end + 225, end + 900, False),
    ):
        time.sleep(max(0, at - time.time()))
        print(f"Checking {label}", flush=True)
        granted = initial_read(store, token, end) if not at else read(store, "C-17", token)
        other = read(store, "C-18", token)
        if granted != expected or other or time.time() >= before:
            raise ValueError(f"Unexpected result or timing for {label}")
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        status = 200 if granted else 403
        print(f"{stamp} {label}: C-17 HTTP {status}, C-18 HTTP 403", flush=True)


if __name__ == "__main__":
    try:
        measure(os.environ["LAB_STORE"], os.environ["ACCESS_DEADLINE"], sys.stdin.read().strip())
    except (ValueError, KeyError, TypeError, OSError, http.client.HTTPException) as exc:
        print(f"Failure class: {type(exc).__name__}", flush=True)
        sys.exit("Google file check failed. Verify the fixtures, IAM windows and cleanup time.")
