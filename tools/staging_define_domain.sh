#!/usr/bin/env bash
# (Re)creates the two staging domains (ebx.higher.ed.core, ebx.higher.ed.app) on a development server from
# staging/domain.json: one POST per component, in the file's order. Use it on a fresh development server before
# tools/staging_export.sh.
set -euo pipefail
source "$(dirname "$0")/_ebx.sh"
manifest="$REPO_DIR/staging/domain.json"
python3 - "$manifest" > /tmp/he_domain.$$ <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
for dom in d["domains"]:
    print("DOMAIN\t"+dom["domain"]+"\t"+json.dumps({"uniqueName":dom["domain"],"label":dom["label"],"description":dom["description"]}))
    for c in dom["components"]:
        name=(c["typeName"]+"_"+c["id"]).lower()
        name="".join(ch if ch.isalnum() else "_" for ch in name)[:80]
        print("ITEM\t"+dom["domain"]+"\t"+json.dumps({"element":{"typeName":c["typeName"],"id":c["id"],"context":c["context"]},"name":name}))
PY
ok=0; bad=0
while IFS=$'\t' read -r kind domain line; do
	if [[ $kind == DOMAIN ]]; then
		ebx_curl -o /dev/null -X POST -H 'Content-Type: application/json' -d "$line" "$STAGING/domains" || echo "($domain exists, adding components)"
		continue
	fi
	if ebx_curl -o /dev/null -X POST -H 'Content-Type: application/json' -d "$line" "$STAGING/domains/$domain/components"; then ok=$((ok+1)); else bad=$((bad+1)); fi
done < /tmp/he_domain.$$
rm -f /tmp/he_domain.$$
echo "Components added: $ok, refused: $bad"
