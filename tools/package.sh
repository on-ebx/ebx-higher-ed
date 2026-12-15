#!/usr/bin/env bash
# Builds the Higher Ed People 360 release into dist/ (git-ignored):
#   ebx-higher-ed-<version>.war            the module: People 360 pages and icons, the installer, the staging archive,
#                                          Match and Merge configuration, Layout Designer rows and the DAM files
#   ebx-higher-ed-<version>.zip            the war, the documentation, the tools and SHA256SUMS
#   ebx-higher-ed-<version>.zip.sha256
# Usage: EBX_LIB_DIR=<server>/lib tools/package.sh      (no Maven; the lib folder holds ebx-lib.jar and servlet-api.jar)
# ALLOW_DIRTY=1 packages a working tree with uncommitted changes (the version then ends in -dirty).
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
lib="${EBX_LIB_DIR:?set EBX_LIB_DIR to the lib folder of the EBX server project}"
[[ -f "$lib/ebx-lib.jar" ]] || { echo "No ebx-lib.jar under $lib" >&2; exit 2; }
command -v zip >/dev/null 2>&1 || { echo "package.sh needs the zip command." >&2; exit 2; }
version="$(tr -d '[:space:]' < "$root/VERSION")"
if [[ -n "$(git -C "$root" status --porcelain --untracked-files=no 2>/dev/null)" ]]; then
	[[ "${ALLOW_DIRTY:-0}" == "1" ]] || { echo "Uncommitted changes: commit them, or set ALLOW_DIRTY=1." >&2; exit 1; }
	version="$version-dirty"
fi
commit="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo unknown)"
if command -v shasum >/dev/null 2>&1; then SHA=(shasum -a 256); else SHA=(sha256sum); fi
work="$(mktemp -d "${TMPDIR:-/tmp}/highered-package.XXXXXX")"; trap 'rm -rf "$work"' EXIT

echo "== checks"
bash "$root/tools/test.sh"

echo "== compile"
war="$work/war"; mkdir -p "$war/WEB-INF/classes"
find "$root/ebx-higher-ed/src/main/java" -name '*.java' > "$work/src.txt"
javac --release "${JAVA_RELEASE:-11}" -encoding UTF-8 -nowarn -cp "$lib/*" -d "$war/WEB-INF/classes" @"$work/src.txt"

echo "== war"
cp -R "$root/ebx-higher-ed/src/main/webapp/." "$war/"
mkdir -p "$war/WEB-INF/staging/config/rest" "$war/WEB-INF/staging/matching" "$war/WEB-INF/assets"
cp "$root/staging/archives/ebx.higher.ed.core.zip" "$root/staging/archives/ebx.higher.ed.app.zip" "$war/WEB-INF/staging/"
cp "$root/staging/config/ai_functions.json" "$root/staging/config/privacy_domain.json" "$war/WEB-INF/staging/config/"
cp "$root/staging/config/rest/"*.json "$war/WEB-INF/staging/config/rest/"
cp "$root/staging/matching/"*.json "$war/WEB-INF/staging/matching/"
for d in HigherEdImages HigherEdDocuments; do cp -R "$root/assets/$d" "$war/WEB-INF/assets/"; done
printf 'version=%s\ncommit=%s\nbuiltAt=%s\n' "$version" "$commit" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$war/WEB-INF/classes/ebx-higher-ed-version.properties"
find "$war" -name '.DS_Store' -delete
printf 'Manifest-Version: 1.0\nImplementation-Title: ebx-higher-ed\nImplementation-Version: %s\nImplementation-Build: %s\n' "$version" "$commit" > "$work/MANIFEST.MF"
mkdir -p "$root/dist"
name="ebx-higher-ed-$version"
stage="$work/$name"; mkdir -p "$stage/docs" "$stage/tools"
jar cfm "$stage/ebx-higher-ed.war" "$work/MANIFEST.MF" -C "$war" .

echo "== release zip"
cp "$root/README.md" "$root/CHANGELOG.md" "$root/LICENSE" "$root/NOTICE" "$stage/"
cp -R "$root/docs/." "$stage/docs/"
cp "$root/tools/install.sh" "$root/tools/smoke.sh" "$root/tools/apply_config.py" "$root/tools/staging_import.sh" "$root/tools/_ebx.sh" \
  "$root/tools/privacy_domain.py" "$root/tools/privacy_sync.py" "$stage/tools/"
mkdir -p "$stage/tools/compliance" "$stage/staging/compliance"   # load.py reads ../../staging/compliance
cp "$root/tools/compliance/load.py" "$stage/tools/compliance/"
cp "$root/staging/compliance/"*.json "$stage/staging/compliance/"
(cd "$stage" && find . -type f ! -name SHA256SUMS | sort | xargs "${SHA[@]}" > SHA256SUMS)
cp "$stage/ebx-higher-ed.war" "$root/dist/$name.war"
(cd "$work" && rm -f "$root/dist/$name.zip" && zip -qr "$root/dist/$name.zip" "$name")
(cd "$root/dist" && "${SHA[@]}" "$name.zip" > "$name.zip.sha256")
echo "Built dist/$name.war ($(wc -c < "$root/dist/$name.war") bytes) and dist/$name.zip"
