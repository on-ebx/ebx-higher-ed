#!/usr/bin/env bash
# Copies the module next to ebx.war. Usage: tools/install.sh <tomcat>/webapps [path/to/ebx-higher-ed.war]
# Then restart Tomcat (or let autoDeploy pick it up) with HIGHERED_INSTALL_URL, HIGHERED_INSTALL_USER and
# HIGHERED_INSTALL_PASSWORD set (and HIGHERED_ASSETS_DIR for the DAM files): see docs/INSTALL.md.
set -euo pipefail
target="${1:?usage: tools/install.sh <tomcat>/webapps [war]}"
here="$(cd "$(dirname "$0")/.." && pwd)"
war="${2:-}"
[[ -n "$war" ]] || war="$(ls "$here"/ebx-higher-ed.war "$here"/dist/ebx-higher-ed-*.war 2>/dev/null | tail -1)"
[[ -f "$war" ]] || { echo "No ebx-higher-ed war found; build it with tools/package.sh or give its path." >&2; exit 2; }
[[ -d "$target" ]] || { echo "$target is not a folder." >&2; exit 2; }
cp "$war" "$target/ebx-higher-ed.war"
echo "Copied $(basename "$war") to $target/ebx-higher-ed.war. Restart EBX with the HIGHERED_INSTALL_* settings, then run tools/smoke.sh."
