"""Read-only real-org verification using an existing CLI authorization, never a mock.
Does not start an agent or consume model generations. Full Agentforce workflow evidence
must be captured separately after an authorized interactive session.
"""

import argparse, json, subprocess, os
from pathlib import Path
import httpx

parser = argparse.ArgumentParser()
parser.add_argument("--target-org", default="fairgate-dev")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
r = subprocess.run(
    [
        str(root / "scripts/sf.sh"),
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
if r.returncode:
    raise SystemExit(
        "BLOCKED: no authorized org. Complete the official Salesforce browser login first. No live verification was performed."
    )
org = json.loads(r.stdout)["result"]
summary = {
    "live": True,
    "organization_id": org["id"],
    "checks": [],
    "agentforce_live": False,
}
with httpx.Client(
    timeout=20,
    follow_redirects=False,
    headers={"Authorization": "Bearer " + org["accessToken"]},
) as client:
    for obj in [
        "Campaign",
        "Contact",
        "CampaignMember",
        "Fairgate_Content__c",
        "Fairgate_Consent__c",
        "Fairgate_Audit__c",
        "Fairgate_Finding__c",
        "Fairgate_Approval__c",
    ]:
        response = client.get(
            org["instanceUrl"] + "/services/data/v66.0/sobjects/" + obj + "/describe"
        )
        summary["checks"].append(
            {
                "object": obj,
                "http_status": response.status_code,
                "verified": response.status_code == 200,
            }
        )
summary["passed"] = all(x["verified"] for x in summary["checks"])
output = root / "artifacts/live-org-verification.json"
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
if not summary["passed"]:
    raise SystemExit(1)
