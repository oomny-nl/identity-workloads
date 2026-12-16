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


def active_response():
    response = mixed_response()
    for action in ("s3:PutObject", "s3:DeleteObject"):
        row = mixed_response()["EvaluationResults"][0]
        row["EvalActionName"] = action
        row["ResourceSpecificResults"][1]["EvalResourceDecision"] = "implicitDeny"
        response["EvaluationResults"].insert(0, row)
    return response


def test_active_checks_are_unordered_and_required_only_when_requested():
    check_decisions(active_response(), "allowed", check_writes=True)
    with pytest.raises(ValueError):
        check_decisions(active_response(), "allowed")
    with pytest.raises(ValueError):
        check_decisions(mixed_response(), "allowed", check_writes=True)


@pytest.mark.parametrize("action_index", [0, 1])
@pytest.mark.parametrize("object_index", [0, 1])
def test_any_writable_object_fails(action_index, object_index):
    response = active_response()
    action = response["EvaluationResults"][action_index]
    action["ResourceSpecificResults"][object_index]["EvalResourceDecision"] = "allowed"
    with pytest.raises(ValueError):
        check_decisions(response, "allowed", check_writes=True)


@pytest.mark.parametrize("replacement", ["s3:PutObject", "s3:ListBucket"])
def test_duplicate_or_unrequested_action_fails(replacement):
    response = active_response()
    response["EvaluationResults"][0]["EvalActionName"] = replacement
    with pytest.raises(ValueError):
        check_decisions(response, "allowed", check_writes=True)


def test_missing_action_context_fails():
    response = active_response()
    response["EvaluationResults"][0]["MissingContextValues"] = ["aws:CurrentTime"]
    with pytest.raises(ValueError):
        check_decisions(response, "allowed", check_writes=True)
