"""Configure a narrow bridge using protected Salesforce Connect API credentials.
Requires an existing CLI login and a private .env. Never prints credential values.
"""

import argparse, json, os, subprocess
from pathlib import Path
from urllib.parse import urlparse
import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-org", default="fairgate-dev")
    parser.add_argument(
        "--url",
        required=True,
        help="Current HTTPS URL of the restricted port-8001 proxy",
    )
    parser.add_argument(
        "--rotate-token",
        action="store_true",
        help="Explicitly replace the protected bearer token",
    )
    args = parser.parse_args()
    endpoint = urlparse(args.url)
    if (
        endpoint.scheme != "https"
        or not endpoint.hostname
        or endpoint.username
        or endpoint.query
        or endpoint.fragment
        or endpoint.path not in ("", "/")
    ):
        raise SystemExit(
            "Provide an HTTPS origin without credentials, path, query or fragment."
        )
    values = dotenv_values(ROOT / ".env")
    bridge_token = values.get("AGENT_BRIDGE_TOKEN", "")
    if len(bridge_token) < 40:
        raise SystemExit(
            "Generate AGENT_BRIDGE_TOKEN privately before configuring the bridge."
        )
    result = subprocess.run(
        [
            str(ROOT / "scripts/sf.sh"),
            "org",
            "display",
            "--target-org",
            args.target_org,
            "--verbose",
            "--json",
        ],
        capture_output=True,
        text=True,
        timeout=90,
        env={**os.environ, "SF_TEMP_SHOW_SECRETS": "true"},
    )
    if result.returncode:
        raise SystemExit("Salesforce CLI authorization is required.")
    org = json.loads(result.stdout)["result"]
    with httpx.Client(
        base_url=org["instanceUrl"] + "/services/data/v66.0",
        headers={"Authorization": "Bearer " + org["accessToken"]},
        timeout=45,
    ) as client:

        def request(method, path, body=None):
            response = client.request(method, path, json=body)
            if response.status_code >= 400:
                raise SystemExit(
                    f"Credential configuration failed HTTP {response.status_code}; sensitive response withheld."
                )
            return response.json() if response.content else {}

        row = client.get(
            "/query",
            params={"q": "SELECT Id,OrganizationType FROM Organization LIMIT 1"},
        )
        row.raise_for_status()
        identity = row.json()["records"][0]
        if identity["OrganizationType"] != "Developer Edition" or identity[
            "Id"
        ] != values.get("SALESFORCE_ORG_ID"):
            raise SystemExit(
                "Configuration is restricted to the authorized Developer Edition in .env."
            )
        body = {
            "developerName": "FairgateBridgeAuth",
            "masterLabel": "FAIRGATE Bridge Auth",
            "authenticationProtocol": "Custom",
            "principals": [
                {
                    "principalName": "BridgePrincipal",
                    "principalType": "NamedPrincipal",
                    "sequenceNumber": 1,
                }
            ],
            "customHeaders": [
                {
                    "headerName": "Authorization",
                    "headerValue": '{!"Bearer " & $Credential.FairgateBridgeAuth.BridgeToken}',
                    "sequenceNumber": 1,
                }
            ],
        }
        existing = client.get(
            "/named-credentials/external-credentials/FairgateBridgeAuth"
        )
        if existing.status_code == 404:
            request("POST", "/named-credentials/external-credentials", body)
        elif existing.status_code != 200:
            raise SystemExit(
                f"Cannot inspect external credential: HTTP {existing.status_code}."
            )
        secret = {
            "authenticationProtocol": "Custom",
            "externalCredential": "FairgateBridgeAuth",
            "principalName": "BridgePrincipal",
            "principalType": "NamedPrincipal",
            "credentials": {"BridgeToken": {"value": bridge_token, "encrypted": True}},
        }
        response = client.post("/named-credentials/credential", json=secret)
        if response.status_code == 409 and args.rotate_token:
            request("PUT", "/named-credentials/credential", secret)
        elif response.status_code >= 400 and response.status_code != 409:
            raise SystemExit(
                f"Protected credential storage failed HTTP {response.status_code}; values withheld."
            )
        body = {
            "developerName": "FairgateBridge",
            "masterLabel": "FAIRGATE Bridge",
            "type": "SecuredEndpoint",
            "calloutUrl": args.url.rstrip("/"),
            "externalCredentials": [{"developerName": "FairgateBridgeAuth"}],
            "calloutOptions": {
                "allowMergeFieldsInBody": False,
                "allowMergeFieldsInHeader": True,
                "generateAuthorizationHeader": False,
            },
        }
        existing = client.get(
            "/named-credentials/named-credential-setup/FairgateBridge"
        )
        if existing.status_code == 404:
            request("POST", "/named-credentials/named-credential-setup", body)
        elif existing.status_code == 200:
            request(
                "PUT", "/named-credentials/named-credential-setup/FairgateBridge", body
            )
        else:
            raise SystemExit(
                f"Cannot inspect named credential: HTTP {existing.status_code}."
            )
    print(
        "Named Credential configured with an encrypted authentication parameter. Run an actual action to verify connectivity."
    )


if __name__ == "__main__":
    main()
