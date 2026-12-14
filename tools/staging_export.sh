#!/usr/bin/env bash
# Exports the accelerator's two staging domains into staging/archives/ebx.higher.ed.{core,app}.zip and unpacks a readable
# copy of each into staging/expanded/{core,app}/ (so git shows what changed). Run it after changing the accelerator in
# EBX, then commit. Before exporting core, take the trigger scripts and AI functions off the mastering model and publish
# it (see AGENTS.md, "Install order on a fresh server"); put them back afterwards.
# Usage: tools/staging_export.sh            (EBX_URL, EBX_USER, EBX_PASSWORD optional)
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
mkdir -p "$REPO_DIR/staging/archives"
rm -rf "$REPO_DIR/staging/expanded" && mkdir -p "$REPO_DIR/staging/expanded"
for part in core app; do
  domain="ebx.higher.ed.$part"; archive="$REPO_DIR/staging/archives/$domain.zip"; tmp="$archive.part"
  ebx_curl -H 'Accept: application/octet-stream' -o "$tmp" "$STAGING/archives/$domain"
  mv "$tmp" "$archive"
  mkdir -p "$REPO_DIR/staging/expanded/$part" && (cd "$REPO_DIR/staging/expanded/$part" && unzip -q -o "$archive")
  echo "Exported $domain -> ${archive#$REPO_DIR/} ($(wc -c < "$archive") bytes)"
done
# What staging does not carry: matching, layouts, launchers, org chart.
(cd "$REPO_DIR/tools" && EBX_URL="$EBX_URL" EBX_USER="$EBX_USER" EBX_PASSWORD="$EBX_PASSWORD" python3 export_config.py)
python3 "$(dirname "$0")/build_rest_rows.py"
