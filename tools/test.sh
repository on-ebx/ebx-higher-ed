#!/usr/bin/env bash
# Server-less checks of the release: installer helpers, packaged files, staging archive. Usage: EBX_LIB_DIR=<server>/lib tools/test.sh
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
lib="${EBX_LIB_DIR:?set EBX_LIB_DIR to the lib folder of the EBX server project}"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
find "$root/ebx-higher-ed/src/main/java" -name '*.java' > "$work/src.txt"
echo "$root/tools/test/InstallerCheck.java" >> "$work/src.txt"
javac --release 11 -encoding UTF-8 -nowarn -cp "$lib/*" -d "$work/classes" @"$work/src.txt"
java -Dhighered.root="$root" -cp "$work/classes:$lib/*" com.on.ebx.highered.InstallerCheck
python3 - "$root" <<'PY'
import json, os, sys, zipfile
root = sys.argv[1]; bad = 0
def check(ok, what):
    global bad
    print(("ok   " if ok else "FAIL ") + what); bad += 0 if ok else 1
class Both:
    """The two release archives read as one: core (models, data) then app (workflows, perspectives, views, DAM)."""
    def __init__(self, paths): self.z = [zipfile.ZipFile(p) for p in paths]
    def namelist(self): return [n for z in self.z for n in z.namelist()]
    def read(self, name):
        for z in self.z:
            if name in z.namelist(): return z.read(name)
        raise KeyError(name)
zs = [os.path.join(root, f"staging/archives/ebx.higher.ed.{p}.zip") for p in ("core", "app")]
for p in zs:
    check(zipfile.ZipFile(p).testzip() is None, os.path.basename(p) + " reads back")
z = Both(zs)
names = {n.split("/")[0] for n in z.namelist()}
check(not any("umass" in n.lower() and ("datamodel" in n.lower() or "workflow" in n.lower()) for n in names), "no UMass technical name in the archives")
low = {n.lower() for n in names}
for need in ["higheredpeople360datamodelpublication", "higheredpeople360perspective", "higheredpeople360csuperspective1",
             "higheredpeople360allperspective1", "credentialdatatable1.xml", "applicationdatatable1.xml", "personDataTable1.xml",
             "higheredreviewapplicationworkflowpublication1", "highered360resolvecaseworkflowpublication",
             "higheredcredentialfilesdigitalassetcomponent1", "rhigheredreviewerprofile1"]:
    check(need.lower() in low, "archive holds " + need)
pub = [n for n in z.namelist() if n.startswith("HigherEdPeople360DatamodelPublication/") and n.endswith(".xsd")]
check(len(pub) == 1 and "osd:trigger" not in z.read(pub[0]).decode("utf-8", "ignore"),
      "the mastering publication ships without trigger scripts (they compile at install, after matching)")
for f in ["forms", "explorers", "launchers", "homepages", "dmdv_configuration", "dmdv_tableConfiguration", "dmdv_linkConfiguration"]:
    d = json.load(open(os.path.join(root, "staging/config/rest", f + ".json")))
    check(len(d["rows"]) > 0, f"rows packaged: {f} ({len(d['rows'])})")
ai = json.load(open(os.path.join(root, "staging/config/ai_functions.json")))
check(len(ai) == 9 and all("llm" not in f for f in ai), "AI functions packaged without a server-specific LLM id (9)")
m = json.load(open(os.path.join(root, "staging/matching/Person.json")))
codes = [p["processCode"] for p in m["matchingPolicies"]]
check(codes == ["HigherEdPersonBO", "HigherEdPersonSearch"], "Person matching: the merge policy and the duplicate search")
check(all(mp["mode"] == "DISABLED" for mp in m["mergePolicies"]), "survivorship ships disabled (merge on demand)")
import re, glob
for drive in ["HigherEdImages", "HigherEdDocuments"]:
    folder = {"HigherEdImages": "5E1D0A11-7C3B-4D2E-9F10-AB0000000101DigitalAsset1", "HigherEdDocuments": "5E1D0A11-7C3B-4D2E-9F10-AB0000000102DigitalAsset1"}[drive]
    xml = z.read(f"{folder}/0_digitalAssetVersion.xml").decode()
    vers = re.findall(r"<uuidVersion>([^<]+)</uuidVersion>.*?<FKDigitalAsset>([^<]+)</FKDigitalAsset>", xml, re.S)
    files = {os.path.basename(p).rsplit(".", 1)[0] for p in glob.glob(os.path.join(root, "assets", drive, "**", "*"), recursive=True) if os.path.isfile(p)}
    check(all(f"{a}_{v}" in files for v, a in vers), f"every {drive} file the archive refers to is in assets/ ({len(vers)})")
icons = glob.glob(os.path.join(root, "ebx-higher-ed/src/main/webapp/www/people360/icons/*.svg"))
used = set()
for p in ["HigherEdPeople360Perspective", "HigherEdPeople360CSUPerspective1", "HigherEdPeople360AllPerspective1"]:
    for n in z.namelist():
        if n.startswith(p + "/"):
            used |= set(re.findall(r"people360/icons/([A-Za-z0-9_.-]+\.svg)", z.read(n).decode("utf-8", "ignore")))
have = {os.path.basename(i) for i in icons}
check(used <= have, f"every menu icon the perspectives use is in the module ({len(used)} used, {len(have)} shipped)" + ("" if used <= have else f": missing {sorted(used - have)[:5]}"))
sys.exit(1 if bad else 0)
PY
echo "All checks passed"
