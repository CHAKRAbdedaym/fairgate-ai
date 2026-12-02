#!/usr/bin/env sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ -x "$project_dir/.tools/node_modules/.bin/sf" ]; then
  node_binary=${FAIRGATE_NODE_BINARY:-node}
  if [ "$("$node_binary" -p 'Number(process.versions.node.split(".")[0])')" -lt 22 ]; then
    for candidate in "$HOME"/.nvm/versions/node/v22.*/bin/node; do
      if [ -x "$candidate" ]; then node_binary=$candidate; fi
    done
  fi
  exec "$node_binary" "$project_dir/.tools/node_modules/@salesforce/cli/bin/run.js" "$@"
fi
exec sf "$@"
