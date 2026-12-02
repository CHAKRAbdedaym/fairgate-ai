"""Fail closed before metadata deployment outside an explicitly verified Developer Edition."""

import argparse, json, subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("alias")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
result = subprocess.run(
    [
        str(root / "scripts/sf.sh"),
        "data",
        "query",
        "--query",
        "SELECT Id, OrganizationType FROM Organization LIMIT 1",
        "--target-org",
        args.alias,
        "--json",
    ],
    capture_output=True,
    text=True,
)
if result.returncode:
    raise SystemExit(
        "Cannot verify the authorized org. Complete the official CLI browser authorization first."
    )
try:
    row = json.loads(result.stdout)["result"]["records"][0]
except (ValueError, KeyError, IndexError):
    raise SystemExit(
        "Org identity response could not be verified. No deployment was attempted."
    )
if row["OrganizationType"] != "Developer Edition":
    raise SystemExit(
        "Deployment is restricted to a verified free Developer Edition; no changes were made."
    )
print("Verified Developer Edition organization:", row["Id"])
