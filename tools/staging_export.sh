#!/usr/bin/env bash
# Exports the accelerator's staging domain into staging/archives/<domain>.zip and unpacks a readable copy into
# staging/expanded/ (so git shows what changed). Run it after changing the accelerator in EBX, then commit.
# Usage: tools/staging_export.sh            (EBX_URL, EBX_USER, EBX_PASSWORD, STAGING_DOMAIN optional)
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
mkdir -p "$(dirname "$ARCHIVE")"
tmp="$ARCHIVE.part"
ebx_curl -H 'Accept: application/octet-stream' -o "$tmp" "$STAGING/archives/$DOMAIN"
mv "$tmp" "$ARCHIVE"
rm -rf "$REPO_DIR/staging/expanded" && mkdir -p "$REPO_DIR/staging/expanded"
(cd "$REPO_DIR/staging/expanded" && unzip -q -o "$ARCHIVE")
echo "Exported $DOMAIN -> ${ARCHIVE#$REPO_DIR/} ($(wc -c < "$ARCHIVE") bytes)"
# What staging does not carry: matching, layouts, launchers.
(cd "$REPO_DIR/tools" && EBX_URL="$EBX_URL" EBX_USER="$EBX_USER" EBX_PASSWORD="$EBX_PASSWORD" python3 export_config.py)
python3 "$(dirname "$0")/build_rest_rows.py"
