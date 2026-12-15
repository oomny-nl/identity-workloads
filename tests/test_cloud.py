from pathlib import Path
from subprocess import CompletedProcess

import pytest

from cloud import DENIALS, EXPECTED, command, verify


@pytest.mark.parametrize("platform", DENIALS)
@pytest.mark.parametrize("reason", ["denied", "network", "missing", "allowed"])
def test_cloud_boundary(monkeypatch, platform, reason):
    def execute(args, **kwargs):
        if args[-1].endswith("assigned") or "C-17.csv" in args:
            (
                Path(args[args.index("--file") + 1]) if "--file" in args else Path(args[-1])
            ).write_bytes(EXPECTED)
            return CompletedProcess(args, 0)
        error = DENIALS[platform] if reason == "denied" else reason
        return CompletedProcess(args, 0 if reason == "allowed" else 1, stderr=error.encode())

    monkeypatch.setattr("cloud.subprocess.run", execute)
    if reason == "denied":
        verify(platform, "iamlabtest")
    else:
        with pytest.raises(RuntimeError):
            verify(platform, "iamlabtest")


def test_only_fixtures():
    with pytest.raises(ValueError):
        command("aws", "iamlabtest", "unlisted", Path("result"))
    with pytest.raises(ValueError):
        command("google", "other", "C-17.csv", Path("result"))
