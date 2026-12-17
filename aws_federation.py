"""Verify an AWS STS exchange or a deliberate refusal. No S3 requests."""

import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime

ROLE = "iam2027-github-federation"
SESSION = "iam2027-check"
OPERATION = "assume-role-with-web-identity"
DENIAL = "An error occurred (AccessDenied) when calling the AssumeRoleWithWebIdentity operation"
EXPIRED = "An error occurred (ExpiredToken) when calling the GetCallerIdentity operation"


def _sts_error(result: subprocess.CompletedProcess, message: str) -> bool:
    prefixes = tuple(
        f"{prefix}{message}{retry}:"
        for prefix in ("", "aws: [ERROR]: ")
        for retry in ("", " (reached max retries: 0)")
    )
    return result.returncode == 254 and result.stderr.strip().startswith(prefixes)


def _sts(
    action: str, credentials: dict[str, str], *, role: str = "", token: str = ""
) -> subprocess.CompletedProcess:
    command = ["aws", "sts", action, "--region", "eu-north-1", "--output", "json", "--no-cli-pager"]
    if action == OPERATION:
        command.extend(
            [
                "--no-sign-request",
                "--role-arn",
                role,
                "--role-session-name",
                SESSION,
                "--duration-seconds",
                "900",
                "--web-identity-token",
                "file:///dev/stdin",
            ]
        )
    return subprocess.run(
        command,
        env={
            "PATH": os.environ["PATH"],
            "AWS_CONFIG_FILE": "/dev/null",
            "AWS_SHARED_CREDENTIALS_FILE": "/dev/null",
            "AWS_EC2_METADATA_DISABLED": "true",
            "AWS_MAX_ATTEMPTS": "1",
            **credentials,
        },
        input=token,
        capture_output=True,
        text=True,
        timeout=35,
        check=False,
    )


def _confirm(auth: dict[str, str], expected: str) -> None:
    result = _sts("get-caller-identity", auth)
    if result.returncode or json.loads(result.stdout)["Arn"] != expected:
        raise ValueError("Identity check failed")


def _expiry(auth: dict[str, str], expected: str, expiration: str) -> None:
    deadline = datetime.fromisoformat(expiration)
    remaining = (deadline - datetime.now(UTC)).total_seconds()
    if not 810 <= remaining <= 920:
        raise ValueError("Unexpected session lifetime")
    print("STS expiration", deadline.astimezone(UTC).isoformat())
    time.sleep(remaining - 60)
    _confirm(auth, expected)
    accepted = datetime.now(UTC)
    if accepted >= deadline:
        raise ValueError("Missed the pre-expiry check")
    print(accepted.isoformat(), "Same session verified before expiry")
    time.sleep((deadline - accepted).total_seconds() + 60)
    if datetime.now(UTC) <= deadline:
        raise ValueError("Missed the post-expiry check")
    if not _sts_error(_sts("get-caller-identity", auth), EXPIRED):
        raise ValueError("Expected an expired STS session")
    print(datetime.now(UTC).isoformat(), "Same session rejected by STS (ExpiredToken)")


def credentials(response: dict, expected: str) -> dict[str, str]:
    """Verify the returned session and its caller before using the credentials."""
    if response["AssumedRoleUser"]["Arn"] != expected:
        raise ValueError("Unexpected session")
    keys = response["Credentials"]
    auth = {
        "AWS_ACCESS_KEY_ID": keys["AccessKeyId"],
        "AWS_SECRET_ACCESS_KEY": keys["SecretAccessKey"],
        "AWS_SESSION_TOKEN": keys["SessionToken"],
    }
    if not all(isinstance(value, str) and value for value in auth.values()):
        raise ValueError("Incomplete session")
    _confirm(auth, expected)
    return auth


def _identity(response: dict, account: str, *, measure_expiry: bool) -> None:
    expected = f"arn:aws:sts::{account}:assumed-role/{ROLE}/{SESSION}"
    auth = credentials(response, expected)
    if measure_expiry:
        _expiry(auth, expected, response["Credentials"]["Expiration"])


def verify(role: str, token: str, expected: str) -> str:
    """Check one job's STS decision without exposing identifiers or credentials."""
    match = re.fullmatch(rf"arn:aws:iam::([0-9]{{12}}):role/{ROLE}", role)
    if not match or expected not in ("allow", "deny", "expiry") or not token:
        raise ValueError("Invalid input")
    result = _sts(OPERATION, {}, role=role, token=token)
    denied = _sts_error(result, DENIAL)
    if expected == "deny":
        if denied:
            return "Direct job rejected by STS (AccessDenied)"
        raise ValueError("Expected an explicit refusal")
    if result.returncode:
        if denied:
            raise PermissionError("Unexpected STS denial")
        raise ValueError("Exchange failed")
    _identity(json.loads(result.stdout), match[1], measure_expiry=expected == "expiry")
    return "Reusable workflow verified by STS GetCallerIdentity"


def main() -> int:
    """Print only fixed outcomes. CLI error messages can include sensitive values."""
    try:
        result = verify(os.environ["FEDERATION_ROLE_ARN"], sys.stdin.read(), os.environ["EXPECTED"])
    except PermissionError:
        print("Check access to the role and the workflow trust conditions.")
        return 1
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        print("Check the lab role, AWS CLI and job trust conditions.")
        return 1
    print(datetime.now(UTC).isoformat(), result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
