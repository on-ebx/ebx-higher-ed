# Shared settings for the staging scripts. EBX_URL defaults to the local FastTrack server.
# Credentials come from EBX_USER / EBX_PASSWORD (prompted when unset); they are never written to disk.
EBX_URL="${EBX_URL:-http://localhost:8100}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# The release is two staging domains: ebx.higher.ed.core (models, data) and ebx.higher.ed.app (workflows, perspectives, views, DAM).
if [[ -z "${EBX_USER:-}" ]]; then read -r -p "EBX login: " EBX_USER; fi
if [[ -z "${EBX_PASSWORD:-}" ]]; then read -r -s -p "EBX password: " EBX_PASSWORD; echo; fi
STAGING="$EBX_URL/ebx-dataservices/rest/staging/v1"
ebx_curl() { curl -sS --fail-with-body -u "$EBX_USER:$EBX_PASSWORD" "$@"; }
