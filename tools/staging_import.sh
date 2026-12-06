#!/usr/bin/env bash
# Imports staging/archives/<domain>.zip into an EBX server: dataspaces, data models, datasets and data, workflow
# models and their publications, perspective, views and DAM components. Then applies what staging does not carry
# (tools/apply_config.sh). Safe to re-run: EBX's import replaces the elements of the archive.
# Usage: tools/staging_import.sh            (EBX_URL, EBX_USER, EBX_PASSWORD, STAGING_DOMAIN optional)
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
[[ -f "$ARCHIVE" ]] || { echo "HE-IMPORT-1: no archive at $ARCHIVE (run tools/staging_export.sh on the source server)" >&2; exit 2; }
ebx_curl -X POST -H 'Content-Type: application/zip' --data-binary "@$ARCHIVE" "$STAGING/archives"
echo
echo "Imported ${ARCHIVE#$REPO_DIR/} into $EBX_URL"
# What staging does not carry: matching, layouts, launchers, DAM files.
EBX_URL="$EBX_URL" EBX_USER="$EBX_USER" EBX_PASSWORD="$EBX_PASSWORD" python3 "$REPO_DIR/tools/apply_config.py"
