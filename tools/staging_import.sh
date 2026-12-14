#!/usr/bin/env bash
# Imports staging/archives/ebx.higher.ed.core.zip then ebx.higher.ed.app.zip into an EBX server (the order matters: app
# needs core's data model), then applies what staging does not carry (tools/apply_config.py). The deployed module's
# installer does the same in one step; use this script for a server where the WAR's installer is off.
# Usage: tools/staging_import.sh            (EBX_URL, EBX_USER, EBX_PASSWORD optional)
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
for part in core app; do
  archive="$REPO_DIR/staging/archives/ebx.higher.ed.$part.zip"
  [[ -f "$archive" ]] || { echo "HE-IMPORT-1: no archive at $archive (run tools/staging_export.sh on the source server)" >&2; exit 2; }
  report="$(ebx_curl -X POST -H 'Content-Type: application/octet-stream' --data-binary "@$archive" "$STAGING/archives?asyncImport=false&importDefinition=true")"
  status="$(printf '%s' "$report" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("status",""))')"
  echo "Imported ${archive#$REPO_DIR/}: $status"
  if [[ "$status" != "SUCCESS" ]]; then printf '%s' "$report" | python3 -c 'import json,sys; [print("  -", m["content"]) for m in json.load(sys.stdin).get("messages",[]) if m.get("level")=="error"]'; exit 3; fi
done
# What staging does not carry: matching, trigger republish, layouts, launchers, org chart, DAM files.
EBX_URL="$EBX_URL" EBX_USER="$EBX_USER" EBX_PASSWORD="$EBX_PASSWORD" python3 "$REPO_DIR/tools/apply_config.py"
