#!/usr/bin/env python3
"""Applies what the staging archive does not carry, after tools/staging_import.sh:

  1. Match and Merge: staging/matching/<Table>.json through EBX's MCP endpoint (match-merge-admin). The three member
     tables take apply_matching_config; Person, the business object's main table, is refused by it and is built with
     the business-object tools (merge policy, policies, trusted sources, settings), then the business object is activated.
  2. The mastering model is published again (data-model MCP), which compiles its trigger scripts: two of them read
     Person.Linked_Field_State, a field Match and Merge adds.
  3. Layout designer: forms, explorers and home pages; toolbox launchers; org chart (DMDV) configuration.
  4. DAM files: assets/<drive> copied into the drive folders (EBX_ASSETS_DIR), when given.
  The AI Assistant functions are not applied: see docs/INSTALL.md (each server names its own language model).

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
MODEL = "urn:ebx:publication:HigherEdPeople360"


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
    tables = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json") and not f.startswith("_") and f != "Person.json")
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
    return person() and ok


def person():
    """Person is the main table of the Person business object: apply_matching_config refuses it."""
    cfg = json.load(open(os.path.join(REPO, "staging", "matching", "Person.json")))
    target = {"dataModel": MODEL, "businessObject": "/root/Person", "table": "/root/Person"}
    existing = mcp("get_matching_config", target) if not DRY else {}
    if existing.get("success") and not FORCE_MATCHING:
        print("  matching /root/Person: already configured, kept (use --force-matching to replace)")
        res = mcp("activate_business_object_matching", {"dataModel": MODEL, "businessObject": "/root/Person"})
        print(f"  matching /root/Person, business object activation: {'done' if res.get('success') is True else 'FAILED ' + json.dumps(res)[:300]}")
        return res.get("success") is True
    if DRY:
        print("  matching /root/Person: would build the business object"); return True
    steps = [("merge policy " + m["code"], "generate_merge_policy", {**target, "mergePolicy": m}) for m in cfg.get("mergePolicies", [])]
    for with_merge in (False, True):  # a policy that names a merge policy comes after it
        steps += [("policy " + p["processCode"], "generate_matching_policy", {**target, "matchingPolicy": p})
                  for p in cfg["matchingPolicies"] if bool(p.get("mergePolicyCode")) == with_merge]
    if cfg.get("trustedSources"):
        steps.append(("trusted sources", "set_trusted_sources", {"dataModel": MODEL, "table": "/root/Person", "trustedSources": cfg["trustedSources"]}))
    if cfg.get("tableSettings"):
        steps.append(("table settings", "set_table_settings", {"dataModel": MODEL, "table": "/root/Person", "settings": cfg["tableSettings"]}))
    steps.append(("business object activation", "activate_business_object_matching", {"dataModel": MODEL, "businessObject": "/root/Person"}))
    ok = True
    for what, tool, args in steps:
        res = mcp(tool, args)
        good = res.get("success") is True
        ok &= good
        print(f"  matching /root/Person, {what}: {'done' if good else 'FAILED ' + json.dumps(res)[:300]}")
    return ok


def republish():
    """Publishes HigherEdPeople360 again, so its trigger scripts compile now that Person's matching fields exist."""
    if DRY:
        print("  republish HigherEdPeople360: would run"); return True
    server = os.environ.get("EBX_MODEL_MCP", "data-model")
    st, out = call("POST", f"/ebx-assistant/mcp/v1/{server}",
                   {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "publish_data_model",
                    "arguments": {"data_model_name": "HigherEdPeople360", "publication_name": "HigherEdPeople360"}}},
                   accept="application/json, text/event-stream")
    try:
        res = json.loads(out["result"]["content"][0]["text"])
    except Exception:
        res = {"published": False, "body": str(out)[:300]}
    good = res.get("published") is True
    print(f"  republish HigherEdPeople360 (trigger scripts): {'done' if good else 'FAILED ' + json.dumps(res)[:400]}")
    return good


def rest_rows(path, file):
    """Upserts a packaged data REST rows file (staging/config/rest/<file>)."""
    doc = json.load(open(os.path.join(REPO, "staging", "config", "rest", file)))
    if DRY:
        print(f"  {file}: {len(doc['rows'])} rows checked"); return True
    st, out = call("POST", f"/ebx-dataservices/rest/data/v1/{path}?updateOrInsert=true", doc)
    ok = st in (200, 201, 204)
    print(f"  {file}: {len(doc['rows'])} rows {'upserted' if ok else 'FAILED ' + str(st) + ' ' + str(out)[:200]}")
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
    matched = matching()
    dmdv = "Bebx-addon-dmdv-configuration/ebx-addon-dmdv-configuration/root/dataConfiguration/"
    results = [roles(), matched, republish() if matched else False,
               rest_rows("BLayoutDesigner/LayoutDesigner/root/FormLayout", "forms.json"),
               rest_rows("BLayoutDesigner/LayoutDesigner/root/ExplorerLayout", "explorers.json"),
               rest_rows("BLayoutDesigner/LayoutDesigner/root/HomePage", "homepages.json"),
               rest_rows("BTechnicalConfiguration/TechnicalConfiguration/root/WorkflowLauncher", "launchers.json"),
               rest_rows(dmdv + "configuration", "dmdv_configuration.json"),
               rest_rows(dmdv + "tableConfiguration", "dmdv_tableConfiguration.json"),
               rest_rows(dmdv + "linkConfiguration", "dmdv_linkConfiguration.json"),
               assets()]
    print("Done" if all(results) else "Done with errors (see above)")
    sys.exit(0 if all(results) else 1)
