#!/usr/bin/env sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir/salesforce"
# Alias is not a credential. Interactive official OAuth is handled by sf, never by chat.
org_alias=${1:-fairgate-dev}
"$project_dir/.venv/bin/python" "$project_dir/scripts/assert_dev_org.py" "$org_alias"
"$project_dir/scripts/sf.sh" project deploy start --source-dir force-app/main/default/objects --source-dir force-app/main/default/customPermissions --target-org "$org_alias" --wait 30
"$project_dir/scripts/sf.sh" project deploy start --source-dir force-app/main/default/classes --source-dir force-app/main/default/permissionsets/Fairgate_Reader.permissionset-meta.xml --source-dir force-app/main/default/permissionsets/Fairgate_Operator.permissionset-meta.xml --source-dir force-app/main/default/permissionsets/Fairgate_Reviewer.permissionset-meta.xml --target-org "$org_alias" --test-level RunSpecifiedTests --tests FairgateActionsTest --wait 30
