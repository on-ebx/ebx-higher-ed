#!/usr/bin/env bash
# Server-less checks of the release: installer helpers, packaged files, staging archive. Usage: EBX_LIB_DIR=<server>/lib tools/test.sh
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
lib="${EBX_LIB_DIR:?set EBX_LIB_DIR to the lib folder of the EBX server project}"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
find "$root/ebx-higher-ed/src/main/java" -name '*.java' > "$work/src.txt"
echo "$root/tools/test/InstallerCheck.java" >> "$work/src.txt"
javac --release 11 -encoding UTF-8 -nowarn -cp "$lib/*" -d "$work/classes" @"$work/src.txt"
java -cp "$work/classes:$lib/*" com.on.ebx.highered.InstallerCheck
python3 - "$root" <<'PY'
import json, os, sys, zipfile
root = sys.argv[1]; bad = 0
def check(ok, what):
    global bad
    print(("ok   " if ok else "FAIL ") + what); bad += 0 if ok else 1
z = zipfile.ZipFile(os.path.join(root, "staging/archives/ebx.higher.ed.zip"))
check(z.testzip() is None, "staging archive reads back")
names = {n.split("/")[0] for n in z.namelist()}
for need in ["perspective_higheredpeople360", "perspective_higheredpeople360csu", "perspective_higheredpeople360all",
             "datatable_root_credential.xml", "datatable_root_application.xml", "workflowpublication_higheredreviewapplication",
             "dam_higheredcredentialfiles", "profile_rhigheredreviewer"]:
    check(need in names, "archive holds " + need)
for f in ["forms", "explorers", "launchers", "homepages"]:
    d = json.load(open(os.path.join(root, "staging/config/rest", f + ".json")))
    check(len(d["rows"]) > 0, f"rows packaged: {f} ({len(d['rows'])})")
m = json.load(open(os.path.join(root, "staging/matching/Person.json")))
codes = [p["processCode"] for p in m["matchingPolicies"]]
check(codes == ["HigherEdPersonBO", "HigherEdPersonSearch"], "Person matching: the merge policy and the duplicate search")
check(all(mp["mode"] == "DISABLED" for mp in m["mergePolicies"]), "survivorship ships disabled (merge on demand)")
import re, glob
for drive in ["HigherEdImages", "HigherEdDocuments"]:
    xml = z.read(f"dam_assets_{drive.lower()}/0_digitalAssetVersion.xml").decode()
    vers = re.findall(r"<uuidVersion>([^<]+)</uuidVersion>.*?<FKDigitalAsset>([^<]+)</FKDigitalAsset>", xml, re.S)
    files = {os.path.basename(p).rsplit(".", 1)[0] for p in glob.glob(os.path.join(root, "assets", drive, "**", "*"), recursive=True) if os.path.isfile(p)}
    check(all(f"{a}_{v}" in files for v, a in vers), f"every {drive} file the archive refers to is in assets/ ({len(vers)})")
icons = glob.glob(os.path.join(root, "ebx-higher-ed/src/main/webapp/www/people360/icons/*.svg"))
used = set()
for p in ["perspective_higheredpeople360", "perspective_higheredpeople360csu", "perspective_higheredpeople360all"]:
    for n in z.namelist():
        if n.startswith(p + "/"):
            used |= set(re.findall(r"people360/icons/([A-Za-z0-9_.-]+\.svg)", z.read(n).decode("utf-8", "ignore")))
have = {os.path.basename(i) for i in icons}
check(used <= have, f"every menu icon the perspectives use is in the module ({len(used)} used, {len(have)} shipped)" + ("" if used <= have else f": missing {sorted(used - have)[:5]}"))
sys.exit(1 if bad else 0)
PY
echo "All checks passed"
