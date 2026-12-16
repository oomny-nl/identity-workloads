"""Verify an AWS STS exchange or a deliberate refusal. No S3 requests."""

import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime

ROLE = "iam2027-github-federation"
SESSION = "iam2027-check"
OPERATION = "assume-role-with-web-identity"
DENIAL = "An error occurred (AccessDenied) when calling the AssumeRoleWithWebIdentity operation"
DENIAL_PREFIXES = tuple(
    f"{prefix}{DENIAL}{retry}:"
    for prefix in ("", "aws: [ERROR]: ")
    for retry in ("", " (reached max retries: 0)")
)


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


def _identity(response: dict, account: str) -> None:
    expected = f"arn:aws:sts::{account}:assumed-role/{ROLE}/{SESSION}"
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
    result = _sts("get-caller-identity", auth)
    if result.returncode or json.loads(result.stdout)["Arn"] != expected:
        raise ValueError("Identity check failed")


def verify(role: str, token: str, expected: str) -> str:
    """Check one job's STS decision without exposing identifiers or credentials."""
    match = re.fullmatch(rf"arn:aws:iam::([0-9]{{12}}):role/{ROLE}", role)
    if not match or expected not in ("allow", "deny") or not token:
        raise ValueError("Invalid input")
    result = _sts(OPERATION, {}, role=role, token=token)
    denied = result.returncode == 254 and result.stderr.strip().startswith(DENIAL_PREFIXES)
    if expected == "deny":
        if denied:
            return "Direct job rejected by STS (AccessDenied)"
        raise ValueError("Expected an explicit refusal")
    if result.returncode:
        if denied:
            raise PermissionError("Unexpected STS denial")
        raise ValueError("Exchange failed")
    _identity(json.loads(result.stdout), match[1])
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
