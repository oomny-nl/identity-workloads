"""Sample S3 policy changes using a single non-renewable STS session."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from aws_federation import OPERATION, SESSION, _sts, _sts_error, credentials
from azure_windows import sample
from cloud import EXPECTED, command

DENIED = "An error occurred (AccessDenied) when calling the GetObject operation"


def read(store: str, report: str, auth: dict[str, str], owner: str) -> bool:
    """Require the exact fixture or an explicit denial from GetObject."""
    with TemporaryDirectory() as folder:
        output = Path(folder) / "report"
        args = command("aws", store, report + ".csv", output)
        result = subprocess.run(
            [*args, "--expected-bucket-owner", owner, "--region", "eu-north-1"],
            env={
                "PATH": os.environ["PATH"],
                "AWS_CONFIG_FILE": "/dev/null",
                "AWS_SHARED_CREDENTIALS_FILE": "/dev/null",
                "AWS_EC2_METADATA_DISABLED": "true",
                "AWS_MAX_ATTEMPTS": "1",
                **auth,
            },
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if not result.returncode and report == "C-17" and output.read_bytes() == EXPECTED:
            return True
        if _sts_error(result, DENIED) and not output.exists():
            return False
        raise ValueError("Unexpected GetObject response")


def measure(role: str, token: str, store: str, deadline: str) -> None:
    """Exchange one job token and check two objects across four policy windows."""
    match = re.fullmatch(r"arn:aws:iam::([0-9]{12}):role/(iam2027-s3-[a-f0-9]{14})", role)
    if not match or not token:
        raise ValueError("Invalid job identity")
    result = _sts(OPERATION, {}, role=role, token=token)
    if result.returncode:
        raise PermissionError("STS exchange failed")
    expected = f"arn:aws:sts::{match[1]}:assumed-role/{match[2]}/{SESSION}"
    auth = credentials(json.loads(result.stdout), expected)
    sample(
        deadline, lambda report: read(store, report, auth, match[1]), ("verified", "AccessDenied")
    )


if __name__ == "__main__":
    try:
        measure(
            os.environ["ROLE_ARN"],
            sys.stdin.read(),
            os.environ["LAB_STORE"],
            os.environ["DEADLINE"],
        )
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"S3 file check failed ({type(exc).__name__}). Check role, fixtures and timing.")
