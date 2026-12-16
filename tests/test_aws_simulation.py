import json

import pytest

from aws_simulation import ACTION, ASSIGNED, END, OTHER, START, check_decisions, simulation_request


def test_policy_is_scoped_and_uses_supplied_time():
    request = simulation_request(START, True)
    assert request["ContextEntries"][0]["ContextKeyValues"] == [START]
    allow, deny = json.loads(request["PolicyInputList"][0])["Statement"]
    assert allow["Resource"] == deny["Resource"] == ASSIGNED
    assert allow["Condition"]["DateLessThan"] == {"aws:CurrentTime": END}
    assert deny["Effect"] == "Deny"
    assert len(json.loads(simulation_request(START, False)["PolicyInputList"][0])["Statement"]) == 1


def mixed_response():
    return {
        "EvaluationResults": [
            {
                "EvalActionName": ACTION,
                "EvalDecision": "implicitDeny",
                "ResourceSpecificResults": [
                    {"EvalResourceName": OTHER, "EvalResourceDecision": "implicitDeny"},
                    {"EvalResourceName": ASSIGNED, "EvalResourceDecision": "allowed"},
                ],
            }
        ]
    }


def test_per_report_decisions_override_aggregate_denial():
    check_decisions(mixed_response(), "allowed")


@pytest.mark.parametrize("change", ["duplicate", "missing", "extra", "context", "unexpected"])
def test_incomplete_or_incorrect_evidence_fails(change):
    response = mixed_response()
    rows = response["EvaluationResults"][0]["ResourceSpecificResults"]
    if change == "duplicate":
        rows[1] = rows[0]
    elif change == "missing":
        rows.pop()
    elif change == "extra":
        rows.append(rows[0])
    elif change == "context":
        rows[0]["MissingContextValues"] = ["aws:CurrentTime"]
    else:
        rows[0]["EvalResourceDecision"] = "allowed"
    with pytest.raises(ValueError):
        check_decisions(response, "allowed")


def test_truncated_result_fails():
    with pytest.raises(ValueError):
        check_decisions(dict(mixed_response(), IsTruncated=True), "allowed")
