"""Verify two synthetic report decisions with the AWS IAM policy simulator."""

import argparse
import json
import subprocess

ASSIGNED = "arn:aws:s3:::iamlabexample/C-17.csv"
OTHER = "arn:aws:s3:::iamlabexample/C-18.csv"
ACTION = "s3:GetObject"
MUTATIONS = ("s3:PutObject", "s3:DeleteObject")
START = "2026-01-01T10:00:00Z"
END = "2026-01-01T10:10:00Z"
CASES = (
    ("before", "2026-01-01T09:59:59Z", False, "implicitDeny"),
    ("start", START, False, "allowed"),
    ("active", "2026-01-01T10:05:00Z", False, "allowed"),
    ("blocked", "2026-01-01T10:05:00Z", True, "explicitDeny"),
    ("end", END, False, "implicitDeny"),
)


def simulation_request(instant: str, blocked: bool) -> dict:
    """Build an isolated policy evaluation with a supplied clock and no S3 calls."""
    statement = {"Action": ACTION, "Resource": ASSIGNED}
    window = {
        "DateGreaterThanEquals": {"aws:CurrentTime": START},
        "DateLessThan": {"aws:CurrentTime": END},
    }
    statements = [dict(statement, Effect="Allow", Condition=window)]
    if blocked:
        statements.append(dict(statement, Effect="Deny"))
    policy = {"Version": "2012-10-17", "Statement": statements}
    return {
        "PolicyInputList": [json.dumps(policy)],
        "ActionNames": [ACTION],
        "ResourceArns": [ASSIGNED, OTHER],
        "ContextEntries": [
            {
                "ContextKeyName": "aws:CurrentTime",
                "ContextKeyType": "date",
                "ContextKeyValues": [instant],
            }
        ],
    }


def check_decisions(response: dict, expected: str, *, check_writes: bool = False) -> None:
    """Require exactly one complete decision per requested action and report."""
    results = response["EvaluationResults"]
    actions = [ACTION, *MUTATIONS] if check_writes else [ACTION]
    if response.get("IsTruncated", False) is not False or not isinstance(results, list):
        raise ValueError("Incomplete IAM response. Check pagination and the result list.")
    if sorted(row["EvalActionName"] for row in results) != sorted(actions):
        raise ValueError("Unexpected IAM actions. Check for duplicate or missing results.")
    for result in results:
        decision = expected if result["EvalActionName"] == ACTION else "implicitDeny"
        _check_reports(result, decision)


def _check_reports(result: dict, expected: str) -> None:
    if result.get("MissingContextValues", []) != []:
        raise ValueError("Missing IAM context. Check the simulated clock.")
    # AWS can return a single aggregate denial for a mixed pair of decisions.
    rows = result["ResourceSpecificResults"]
    observed = sorted(
        (row["EvalResourceName"], row["EvalResourceDecision"], row.get("MissingContextValues", []))
        for row in rows
    )
    if observed != [(ASSIGNED, expected, []), (OTHER, "implicitDeny", [])]:
        raise ValueError("Unexpected report decisions. Check both resource ARNs and the policy.")


def main() -> None:
    """Call only the IAM simulation API for the explicitly selected profile and region."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--region", required=True)
    args = parser.parse_args()
    for label, instant, blocked, expected in CASES:
        request = simulation_request(instant, blocked)
        check_writes = label == "active"
        if check_writes:
            request["ActionNames"].extend(MUTATIONS)
        command = [
            "aws",
            "--profile",
            args.profile,
            "--region",
            args.region,
            "iam",
            "simulate-custom-policy",
            "--cli-input-json",
            json.dumps(request),
            "--no-cli-pager",
            "--output",
            "json",
        ]
        result = subprocess.run(command, capture_output=True, timeout=60, check=False)
        if result.returncode:
            raise RuntimeError(f"{label} failed. Check AWS login and iam:SimulateCustomPolicy.")
        check_decisions(json.loads(result.stdout), expected, check_writes=check_writes)
        print(f"{label} · C-17 {expected} · C-18 implicitDeny")
        if check_writes:
            for action in MUTATIONS:
                print(f"{label} · {action} · C-17 implicitDeny · C-18 implicitDeny")


if __name__ == "__main__":
    main()
