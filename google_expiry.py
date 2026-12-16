"""Check the same ephemeral Google credential twice without refreshing it."""

import http.client
import json
import os
import re
import sys
import time
from datetime import UTC, datetime

WAIT_SECONDS = 660
PERMISSION = "iam.serviceAccounts.get"


def _request(account: str, token: str) -> tuple[int, dict]:
    connection = http.client.HTTPSConnection("iam.googleapis.com", timeout=20)
    try:
        connection.request(
            "POST",
            f"/v1/projects/-/serviceAccounts/{account}:testIamPermissions",
            body=json.dumps({"permissions": [PERMISSION]}),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        data = json.loads(response.read(65536))
        if not isinstance(data, dict):
            raise TypeError("Invalid response")
        return response.status, data
    finally:
        connection.close()


def measure(account: str, token: str) -> None:
    """Compare two IAM responses for one unchanged token without calling storage."""
    if not re.fullmatch(r"[a-z0-9-]+@[a-z0-9-]+\.iam\.gserviceaccount\.com", account):
        raise ValueError("Expected the lab service account")
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError("Expected a single access token")
    status, data = _request(account, token)
    if status != 200 or data not in ({}, {"permissions": []}, {"permissions": [PERMISSION]}):
        raise ValueError("Could not verify the initial token")
    print(datetime.now(UTC).isoformat(), "IAM accepted the token (HTTP 200)", flush=True)
    time.sleep(WAIT_SECONDS)
    status, data = _request(account, token)
    error = data.get("error")
    if status != 401 or not isinstance(error, dict) or error.get("status") != "UNAUTHENTICATED":
        raise ValueError("Expected HTTP 401 UNAUTHENTICATED")
    print(datetime.now(UTC).isoformat(), "IAM rejected the same token (HTTP 401 UNAUTHENTICATED)")
    if any(item.get("reason") == "ACCESS_TOKEN_EXPIRED" for item in error.get("details", [])):
        print("Google confirmed ACCESS_TOKEN_EXPIRED")


if __name__ == "__main__":
    try:
        measure(os.environ["SERVICE_ACCOUNT"], sys.stdin.read().strip())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, http.client.HTTPException):
        sys.exit("Check the service account, token lifetime and Google IAM availability.")
