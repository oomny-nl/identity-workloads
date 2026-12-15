"""Disposable OpenFGA store per run, with an explicit clock for boundary tests."""

import json
from datetime import datetime
from typing import Any
from urllib.request import Request, urlopen


def post(url: str, data: dict[str, Any]) -> dict[str, Any]:
    """Require a JSON object. Network and service failures abort the demo."""
    request = Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=8) as response:
        result = json.load(response)
    if not isinstance(result, dict):
        raise TypeError(f"Expected a JSON object from {url}")
    return result


MODEL = {
    "schema_version": "1.1",
    "type_definitions": [
        {"type": "actor"},
        {
            "type": "resource",
            "relations": {"access": {"this": {}}},
            "metadata": {
                "relations": {
                    "access": {
                        "directly_related_user_types": [{"type": "actor", "condition": "active"}]
                    }
                }
            },
        },
    ],
    "conditions": {
        "active": {
            "name": "active",
            "expression": "start <= now && now < end",
            "parameters": {
                field: {"type_name": "TYPE_NAME_TIMESTAMP"} for field in ("start", "end", "now")
            },
        }
    },
}


class Relations:
    def __init__(self) -> None:
        root = "http://fga:8080/stores"
        self.url = root + "/" + post(root, {"name": "municipality"})["id"]
        self.model = post(self.url + "/authorization-models", MODEL)["authorization_model_id"]

    @staticmethod
    def key(actor: str, resource: str) -> dict[str, str]:
        return {"user": "actor:" + actor, "relation": "access", "object": "resource:" + resource}

    def grant(self, actor: str, resource: str, start: datetime, end: datetime) -> None:
        """Assign a half-open interval to one actor and resource."""
        if start >= end or start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Expected an increasing interval with time zone")
        context = {"start": start.isoformat(), "end": end.isoformat()}
        entry = dict(self.key(actor, resource), condition={"name": "active", "context": context})
        post(
            self.url + "/write",
            {"writes": {"tuple_keys": [entry]}, "authorization_model_id": self.model},
        )

    def revoke(self, actor: str, resource: str) -> None:
        entry = self.key(actor, resource)
        post(
            self.url + "/write",
            {"deletes": {"tuple_keys": [entry]}, "authorization_model_id": self.model},
        )

    def check(self, actor: str, resource: str, now: datetime) -> bool:
        """Ask the target for effective access, independent of the requesting system."""
        payload = {
            "tuple_key": self.key(actor, resource),
            "authorization_model_id": self.model,
            "context": {"now": now.isoformat()},
            "consistency": "HIGHER_CONSISTENCY",
        }
        allowed = post(self.url + "/check", payload)["allowed"]
        if type(allowed) is not bool:
            raise ValueError("OpenFGA did not return a boolean")
        return allowed
