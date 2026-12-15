"""Read two controlled fixtures in a dedicated, pre-provisioned test account."""

import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

EXPECTED = b"case,total\nC-17,17\n"
DENIALS = {
    "aws": "An error occurred (AccessDenied)",
    "azure": "AuthorizationPermissionMismatch",
    "google": "HTTPError 403",
}


def command(platform: str, store: str, report: str, output: Path) -> list[str]:
    """Build read-only commands for a fixed pair of synthetic files."""
    if not re.fullmatch(r"iamlab[a-z0-9]{3,18}", store):
        raise ValueError("LAB_STORE must start with iamlab and contain 3 to 18 letters or digits")
    if report not in ("C-17.csv", "C-18.csv"):
        raise ValueError("Unknown report")
    return {
        "azure": [
            "az",
            "storage",
            "blob",
            "download",
            "--auth-mode",
            "login",
            "--account-name",
            store,
            "--container-name",
            "reports",
            "--name",
            report,
            "--file",
            str(output),
            "--only-show-errors",
        ],
        "aws": ["aws", "s3api", "get-object", "--bucket", store, "--key", report, str(output)],
        "google": ["gcloud", "storage", "cp", f"gs://{store}/{report}", str(output)],
    }[platform]


def verify(platform: str, store: str) -> None:
    """A missing file or a connection failure cannot count as a denial."""
    with TemporaryDirectory() as folder:
        result = Path(folder) / "assigned"
        other = Path(folder) / "other"
        first = subprocess.run(
            command(platform, store, "C-17.csv", result),
            check=False,
            capture_output=True,
            timeout=60,
        )
        if first.returncode or result.read_bytes() != EXPECTED:
            raise RuntimeError(f"{platform}: assigned fixture missing or incorrect")
        second = subprocess.run(
            command(platform, store, "C-18.csv", other),
            check=False,
            capture_output=True,
            timeout=60,
        )
        if (
            second.returncode == 0
            or other.exists()
            or DENIALS[platform] not in second.stderr.decode()
        ):
            raise RuntimeError(f"{platform}: no explicit denial for the second fixture")
        print(f"{platform}: C-17 verified, C-18 denied")


if __name__ == "__main__":
    verify(os.environ["PLATFORM"], os.environ["LAB_STORE"])
