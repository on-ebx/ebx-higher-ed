#!/usr/bin/env bash
# (Re)creates the staging domain on a development server from staging/domain.json: one POST per component, in
# the file's order. Use it on a fresh development server before tools/staging_export.sh.
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
manifest="$REPO_DIR/staging/domain.json"
python3 - "$manifest" > /tmp/he_domain.$$ <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(json.dumps({"uniqueName":d["domain"],"label":d["label"],"description":d["description"]}))
for c in d["components"]:
    name=(c["typeName"]+"_"+c["id"]).lower()
    name="".join(ch if ch.isalnum() else "_" for ch in name)[:80]
    print(json.dumps({"element":{"typeName":c["typeName"],"id":c["id"],"context":c["context"]},"name":name}))
PY
first=1; ok=0; bad=0
while IFS= read -r line; do
	if [[ $first == 1 ]]; then
		ebx_curl -o /dev/null -X POST -H 'Content-Type: application/json' -d "$line" "$STAGING/domains" || echo "(domain exists, adding components)"
		first=0; continue
	fi
	if ebx_curl -o /dev/null -X POST -H 'Content-Type: application/json' -d "$line" "$STAGING/domains/$DOMAIN/components"; then ok=$((ok+1)); else bad=$((bad+1)); fi
done < /tmp/he_domain.$$
rm -f /tmp/he_domain.$$
echo "Components added: $ok, refused: $bad"
