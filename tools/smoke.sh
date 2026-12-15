#!/usr/bin/env bash
# Checks an installation. Usage: EBX_AUTH=user:password tools/smoke.sh https://<your-ebx>
set -uo pipefail
base="${1:?usage: EBX_AUTH=user:password tools/smoke.sh <ebx url>}"; base="${base%/}"
auth="${EBX_AUTH:?set EBX_AUTH=user:password}"
fail=0
check() { local what="$1" url="$2" want="${3:-200}"; local code; code="$(curl -s -o /dev/null -w '%{http_code}' -u "$auth" "$base$url")"
	if [[ "$code" == "$want" ]]; then echo "ok   $what"; else echo "FAIL $what (HTTP $code)"; fail=1; fi; }
count() { local what="$1" url="$2" min="$3"; local n; n="$(curl -s -u "$auth" "$base$url" | python3 -c 'import json,sys
try: print(len(json.load(sys.stdin).get("rows",[])))
except Exception: print(0)')"
	if (( n >= min )); then echo "ok   $what ($n)"; else echo "FAIL $what ($n, expected at least $min)"; fail=1; fi; }
check "module pages served" "/ebx-higher-ed/www/people360/icons/leadership.svg"
for ds in BHigherEdMastering BHigherEdLanding BHigherEdStaging; do check "dataspace $ds" "/ebx-dataservices/rest/data/v1/$ds"; done
for p in HigherEdPeople360 HigherEdPeople360CSU HigherEdPeople360All; do check "perspective $p" "/ebx-dataservices/rest/data/v1/Bebx-manager/$p"; done
count "golden people" "/ebx-dataservices/rest/data/v1/BHigherEdMastering/HigherEdPeople360/root/Person?pageSize=1000&includeDetails=false" 100
count "credentials" "/ebx-dataservices/rest/data/v1/BHigherEdMastering/HigherEdPeople360/root/Credential?pageSize=1000&includeDetails=false" 7
hp="$(curl -s -u "$auth" "$base/ebx-dataservices/rest/data/v1/BLayoutDesigner/LayoutDesigner/root/HomePage?pageSize=500&includeDetails=false" | grep -o '"HE-[A-Z]*-[A-Z]*"' | sort -u | wc -l | tr -d ' ')"
if (( hp >= 9 )); then echo "ok   home pages ($hp)"; else echo "FAIL home pages ($hp, expected 9)"; fail=1; fi
leftover="$(curl -s -u "$auth" "$base/ebx-dataservices/rest/data/v1/Bebx-manager/HigherEdPeople360/domain/menuItem?pageSize=2000&includeDetails=false" | grep -c '/ebx-connectors/www/common/people360/' || true)"
if [[ "$leftover" == "0" ]]; then echo "ok   menu icons served by this module"; else echo "FAIL menu icons still point to ebx-connectors"; fail=1; fi
exit $fail
