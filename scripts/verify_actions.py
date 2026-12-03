"""Execute real Salesforce Apex actions. Never substitutes local/mock results."""

import argparse, json, os, subprocess, time
from pathlib import Path
import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target-org", default="fairgate-dev")
    p.add_argument("--campaign-id", default="701Qy00002VS8MLIA1")
    p.add_argument("--get-only", action="store_true")
    p.add_argument("--include-audit", action="store_true")
    args = p.parse_args()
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
        text=True,
        timeout=90,
        env={**os.environ, "SF_TEMP_SHOW_SECRETS": "true"},
    )
    if raw.returncode:
        raise SystemExit(
            "Salesforce CLI login requires renewal through the official browser."
        )
    org = json.loads(raw.stdout)["result"]
    conf = dotenv_values(ROOT / ".env")
    classes = ["FairgateGetCampaign"]
    if not args.get_only:
        if args.include_audit:
            classes += ["FairgateRunAudit"]
        classes += [
            "FairgateGetAuditStatus",
            "FairgateExplainFindings",
            "FairgateGetRemediation",
            "FairgateCompareVersions",
            "FairgateCheckEligibility",
        ]
    results = []
    with httpx.Client(
        base_url=org["instanceUrl"] + "/services/data/v66.0",
        headers={"Authorization": "Bearer " + org["accessToken"]},
        timeout=75,
    ) as c:
        identity = c.get(
            "/query",
            params={"q": "SELECT Id,OrganizationType FROM Organization LIMIT 1"},
        )
        identity.raise_for_status()
        row = identity.json()["records"][0]
        if (
            row["Id"] != conf.get("SALESFORCE_ORG_ID")
            or row["OrganizationType"] != "Developer Edition"
        ):
            raise SystemExit("Unexpected org; no actions executed.")
        for cls in classes:
            for attempt in range(3 if cls != "FairgateRunAudit" else 1):
                r = c.post(
                    "/actions/custom/apex/" + cls,
                    json={"inputs": [{"campaignId": args.campaign_id}]},
                )
                r.raise_for_status()
                item = r.json()[0]
                out = item.get("outputValues", {})
                if item.get("isSuccess") and out.get("success"):
                    break
                if attempt < 2 and cls != "FairgateRunAudit":
                    time.sleep(3)
                else:
                    raise SystemExit(
                        cls
                        + " failed: "
                        + str(out.get("error", "Salesforce rejected action"))
                    )
            result = json.loads(out["resultJson"])
            if (
                cls == "FairgateGetCampaign"
                and args.include_audit
                and result["result"].get("status")
                in ["approved_for_activation", "pending_approval"]
            ):
                raise SystemExit(
                    "Preserving reviewed campaign; audit verification refused."
                )
            results.append({"action": cls, "success": True, "result": result})
            print(cls + ": live success", flush=True)
    target = ROOT / "artifacts/runtime/actions-verification.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
