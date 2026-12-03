"""Explicit, idempotent synthetic seed into one authorized free Developer Edition.
Uses an existing Salesforce CLI OAuth login; never prints tokens. No marketing sends.
"""

import argparse, json, subprocess, os, sys
from pathlib import Path
import httpx
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--target-org", default="fairgate-dev")
parser.add_argument("--confirm-synthetic-seed", action="store_true", required=True)
args = parser.parse_args()
raw = subprocess.run(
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
    env={**os.environ, "SF_TEMP_SHOW_SECRETS": "true"},
    text=True,
)
if raw.returncode:
    raise SystemExit("Authorize the free dev org with sf org login web before seeding.")
org = json.loads(raw.stdout)["result"]
base = org["instanceUrl"]
token = org["accessToken"]
version = "v66.0"
with httpx.Client(
    timeout=30,
    follow_redirects=False,
    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
) as client:

    def request(method, path, body=None):
        r = client.request(method, base + "/services/data/" + version + path, json=body)
        if r.status_code >= 400:
            raise SystemExit(
                f"Salesforce seed failed HTTP {r.status_code}; no credentials are printed. Check permissions and deployed metadata."
            )
        return r.json() if r.content else {}

    orgs = request(
        "GET", "/query?q=SELECT+Id,OrganizationType+FROM+Organization+LIMIT+1"
    )["records"]
    if orgs[0]["OrganizationType"] != "Developer Edition":
        raise SystemExit(
            "Synthetic seed is restricted to a confirmed Developer Edition, not a production org."
        )

    def upsert(obj, key, body):
        path = (
            f"/sobjects/{obj}/"
            + (
                "Fairgate_Demo_Key__c"
                if obj in ["Campaign", "Contact"]
                else "External_Key__c"
            )
            + "/"
            + key
        )
        result = request("PATCH", path, body)
        if result.get("id"):
            return result["id"]
        return request("GET", path)["Id"]

    limits = request("GET", "/limits").get("DailyApiRequests", {})
    if limits.get("Remaining", 0) < 700:
        raise SystemExit(
            "Insufficient free API budget for the synthetic seed; no records were written."
        )
    campaign = upsert(
        "Campaign",
        "fairgate-demo-morocco-2027",
        {
            "Name": "Digital Future Morocco 2027",
            "Description": "Synthetic FAIRGATE demonstration. Fictional Digital Future Academy. No evidence supports the guarantee.",
            "Type": "Email",
            "IsActive": False,
        },
    )
    upsert(
        "Fairgate_Content__c",
        "fairgate-demo-content-v1",
        {
            "Campaign__c": campaign,
            "Version__c": 1,
            "Subject__c": "Votre avenir commence ici",
            "Body__c": "Join Digital Future Morocco 2027!\n100% guaranteed employment after graduation.\nRegister today and transform your future.",
            "Language__c": "fr",
            "Variants_JSON__c": "{}",
            "Evidence_JSON__c": "[]",
        },
    )
    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )
    for i in range(1, 101):
        contact = upsert(
            "Contact",
            f"fairgate-demo-contact-{i:03}",
            {
                "LastName": f"Synthetic Contact {i:03}",
                "Email": f"contact{i:03}@example.invalid",
                "HasOptedOutOfEmail": i <= 20,
                "Fairgate_Language__c": "ar" if i % 10 < 3 else "fr",
            },
        )
        upsert(
            "Fairgate_Consent__c",
            f"fairgate-demo-consent-{i:03}",
            {
                "Contact__c": contact,
                "Channel__c": "email",
                "State__c": (
                    "denied" if i <= 20 else "unknown" if i <= 30 else "granted"
                ),
                "Source__c": "Synthetic preference center",
                "Recorded_At__c": timestamp,
                "Evidence__c": f"Synthetic fixture permission record {i:03}; not customer consent.",
            },
        )
        # The native CampaignMember composite key is checked before insert to keep this seed repeatable.
        query = f"SELECT Id FROM CampaignMember WHERE CampaignId = '{campaign}' AND ContactId = '{contact}'"
        r = client.get(
            base + "/services/data/" + version + "/query", params={"q": query}
        )
        if r.status_code != 200:
            raise SystemExit("Cannot verify campaign membership; seed stopped.")
        if not r.json()["records"]:
            request(
                "POST",
                "/sobjects/CampaignMember",
                {"CampaignId": campaign, "ContactId": contact},
            )
    print("Synthetic Salesforce seed complete. Campaign ID:", campaign)
    print(
        "100 contacts; 20 denied, 10 unknown, 70 granted; 30 Arabic, 70 French. No messages sent."
    )
