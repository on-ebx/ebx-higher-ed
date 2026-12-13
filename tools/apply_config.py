#!/usr/bin/env python3
"""Applies what the staging archive does not carry, after tools/staging_import.sh:

  1. Match and Merge: staging/matching/<Table>.json through EBX's MCP endpoint (match-merge-admin,
     apply_matching_config), Person last so its business object finds its related tables configured.
  2. Layout designer: staging/config/forms.json and explorers.json into LayoutDesigner/LayoutDesigner.
  3. Toolbox launchers: staging/config/launchers.json into TechnicalConfiguration/TechnicalConfiguration.
  4. DAM files: assets/<drive> copied into the drive folders (EBX_ASSETS_DIR), when given.

Rows are upserted by primary key, so a re-run updates instead of duplicating. Python 3.8+, no dependency.
Settings: EBX_URL (default http://localhost:8100), EBX_USER, EBX_PASSWORD (prompted when unset),
EBX_ASSETS_DIR (the folder holding the DAM drives, e.g. .../ebx-ps-fasttrack-data/assets), --dry-run,
--force-matching (replace an existing Match and Merge configuration; its exclusion decisions are lost).
"""
import base64, getpass, json, os, shutil, sys, urllib.error, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.environ.get("EBX_URL", "http://localhost:8100").rstrip("/")
USER = os.environ.get("EBX_USER") or input("EBX login: ")
PASSWORD = os.environ.get("EBX_PASSWORD") or getpass.getpass("EBX password: ")
DRY = "--dry-run" in sys.argv
FORCE_MATCHING = "--force-matching" in sys.argv
AUTH = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
MODEL = "urn:ebx:publication:UMassPeople360"


def call(method, path, body=None, accept="application/json"):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(URL + path, data=data, method=method,
                                 headers={"Authorization": AUTH, "Accept": accept, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            text = r.read().decode()
            return r.status, (json.loads(text) if text.strip().startswith(("{", "[")) else text)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


MCP_SERVERS = [os.environ["EBX_MATCH_MCP"]] if os.environ.get("EBX_MATCH_MCP") else ["match-merge-admin", "match-merge"]
_mcp_server = None


def mcp_server():
    """The Match and Merge MCP server name differs between EBX builds: the first one that answers tools/list wins."""
    global _mcp_server
    if _mcp_server is None:
        for name in MCP_SERVERS:
            st, out = call("POST", f"/ebx-assistant/mcp/v1/{name}", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                           accept="application/json, text/event-stream")
            if st == 200 and isinstance(out, dict) and "result" in out:
                _mcp_server = name
                break
        else:
            sys.exit("HE-APPLY-1: no Match and Merge MCP server found (tried " + ", ".join(MCP_SERVERS) + "); set EBX_MATCH_MCP")
    return _mcp_server


def mcp(tool, args):
    st, out = call("POST", f"/ebx-assistant/mcp/v1/{mcp_server()}",
                   {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}},
                   accept="application/json, text/event-stream")
    if st != 200 or not isinstance(out, dict):
        return {"success": False, "http": st, "body": out}
    try:
        return json.loads(out["result"]["content"][0]["text"])
    except Exception:
        return {"success": False, "body": out}


def matching():
    folder = os.path.join(REPO, "staging", "matching")
    tables = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json") and not f.startswith("_"))
    tables.sort(key=lambda t: t == "Person")  # Person last
    ok = True
    for t in tables:
        cfg = json.load(open(os.path.join(folder, t + ".json")))
        existing = mcp("get_matching_config", {"table": f"/root/{t}", "dataModel": MODEL}) if not DRY else {}
        if existing.get("success") and not FORCE_MATCHING:
            # Re-applying gives the policies new keys and drops the exclusions the metadataset holds against the
            # old ones, so a configured table is left alone unless --force-matching.
            print(f"  matching /root/{t}: already configured, kept (use --force-matching to replace)"); continue
        if DRY:
            print(f"  matching /root/{t}: would apply"); continue
        res = mcp("apply_matching_config", {"table": f"/root/{t}", "dataModel": MODEL, "config": cfg})
        good = res.get("success") is True
        ok &= good
        print(f"  matching /root/{t}: {'applied' if good else 'FAILED ' + json.dumps(res)[:300]}")
    return ok


def rows(space, dataset, table, file, key):
    doc = json.load(open(os.path.join(REPO, "staging", "config", file)))
    ok = True
    for r in doc["rows"]:
        content = {}
        for k, v in r.items():
            if k in ("updatedBy", "updatedOn"):
                continue
            if isinstance(v, (dict, list)):
                v = json.dumps(v, ensure_ascii=False)
            content[k] = {"content": v}
        if DRY:
            continue
        st, out = call("POST", f"/ebx-dataservices/rest/data/v1/B{space}/{dataset}/root/{table}?updateOrInsert=true",
                       {"content": content})
        if st not in (200, 201, 204):
            ok = False
            print(f"  {table} {r.get(key)}: FAILED {st} {str(out)[:200]}")
    print(f"  {table}: {len(doc['rows'])} rows {'checked' if DRY else 'upserted'}")
    return ok


def assets():
    target = os.environ.get("EBX_ASSETS_DIR")
    if not target:
        print("  DAM files: skipped (set EBX_ASSETS_DIR to the folder that holds the drives)")
        return True
    for drive in os.listdir(os.path.join(REPO, "assets")):
        src = os.path.join(REPO, "assets", drive)
        if not os.path.isdir(src) or drive == "source":
            continue
        if not DRY:
            shutil.copytree(src, os.path.join(target, drive), dirs_exist_ok=True)
        print(f"  DAM files: {drive} -> {target}")
    return True


def roles():
    """Selection Studio workflow roles (the directory is not part of the staging archive)."""
    names = ["HigherEdReviewer", "HigherEdChair", "HigherEdSelectionStaff"]
    if DRY:
        print(f"  roles: {len(names)} would be upserted"); return True
    st, out = call("POST", "/ebx-dataservices/rest/data/v1/Bebx-directory/ebx-directory/directory/roles?updateOrInsert=true",
                   {"rows": [{"content": {"name": {"content": n}}} for n in names]})
    ok = st in (200, 201, 204)
    print(f"  roles: {', '.join(names)} {'upserted' if ok else 'FAILED ' + str(out)[:200]}")
    return ok


if __name__ == "__main__" and "--no-run" not in sys.argv:
    print(f"Applying the Higher Ed configuration to {URL}{' (dry run)' if DRY else ''}")
    results = [roles(), matching(),
               rows("LayoutDesigner", "LayoutDesigner", "FormLayout", "forms.json", "id"),
               rows("LayoutDesigner", "LayoutDesigner", "ExplorerLayout", "explorers.json", "id"),
               rows("TechnicalConfiguration", "TechnicalConfiguration", "WorkflowLauncher", "launchers.json", "Id"),
               assets()]
    print("Done" if all(results) else "Done with errors (see above)")
    sys.exit(0 if all(results) else 1)
