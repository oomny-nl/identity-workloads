"""Isolated test realm. One service principal per synthetic actor, including human stand-ins."""

import json
import secrets
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ACTORS = ["report-job"]
REALM = Path("/realm/lindevoort-realm.json")
ENDPOINT = "http://keycloak:8080/realms/lindevoort/protocol/openid-connect/"


def seed() -> None:
    """Create ephemeral local test data before Keycloak imports the realm."""
    if REALM.is_file():
        return
    clients = [
        {
            "clientId": actor,
            "secret": secrets.token_hex(32),
            "enabled": True,
            "fullScopeAllowed": False,
            "protocolMappers": [
                {
                    "name": "local audience",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper",
                    "config": {
                        "included.client.audience": actor,
                        "access.token.claim": "true",
                        "introspection.token.claim": "true",
                    },
                }
            ],
            "serviceAccountsEnabled": True,
            "standardFlowEnabled": False,
            "directAccessGrantsEnabled": False,
            "protocol": "openid-connect",
        }
        for actor in ACTORS
    ]
    content = {"realm": "lindevoort", "enabled": True, "sslRequired": "none", "clients": clients}
    REALM.write_text(json.dumps(content), encoding="utf-8")


def authenticate(actor: str) -> str:
    """Verify a local service account and return its confirmed client identifier."""
    if actor not in ACTORS:
        raise ValueError("Unknown demo actor")
    clients = json.loads(REALM.read_text(encoding="utf-8"))["clients"]
    client = next(item for item in clients if item["clientId"] == actor)
    auth = {"client_id": actor, "client_secret": client["secret"]}
    body = urlencode({**auth, "grant_type": "client_credentials"}).encode()
    with urlopen(ENDPOINT + "token", body, timeout=10) as response:
        token = json.load(response)["access_token"]
    request = urlencode({**auth, "token": token}).encode()
    with urlopen(ENDPOINT + "token/introspect", request, timeout=10) as response:
        result = json.load(response)
    if result.get("active") is not True or result.get("client_id") != actor:
        raise RuntimeError("Keycloak did not confirm the requested actor")
    return actor


if __name__ == "__main__":
    seed()
