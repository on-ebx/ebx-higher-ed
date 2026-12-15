#!/usr/bin/env python3
"""Exports what the staging archive does not carry into staging/matching and staging/config (the reverse of
apply_config.py): Match and Merge configuration of Person and its related tables plus the business object, the layout
designer forms and explorers of the data model, and the toolbox workflow launcher rows. Same settings as apply_config.py.
"""
import json, os, sys
sys.argv.append("--no-run")
from apply_config import REPO, MODEL, call, mcp  # noqa: E402  (shares URL and credentials)

MATCH_TABLES = ["Person", "PersonAddress", "PersonContactPoint", "PersonIdentifier"]


def plain(row):
    return {k: (v.get("content") if isinstance(v, dict) and "content" in v else v) for k, v in row.items()}


def rows(space, dataset, table):
    st, out = call("GET", f"/ebx-dataservices/rest/data/v1/B{space}/{dataset}/root/{table}"
                   "?pageSize=2000&includeLabel=no&includeSelector=false&includeDetails=false")
    if st != 200:
        sys.exit(f"HE-EXPORT-1: {table}: HTTP {st} {str(out)[:200]}")
    return [plain(r["content"]) for r in out.get("rows", [])]


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    for t in MATCH_TABLES:
        res = mcp("get_matching_config", {"table": f"/root/{t}", "dataModel": MODEL})
        if not res.get("success"):
            sys.exit(f"HE-EXPORT-2: matching /root/{t}: {json.dumps(res)[:200]}")
        write(os.path.join(REPO, "staging", "matching", t + ".json"), res["data"])
    bo = mcp("get_business_object_config", {"businessObject": "/root/Person", "dataModel": MODEL})
    write(os.path.join(REPO, "staging", "matching", "_businessObject_Person.json"), bo.get("data", bo))
    for name, (space, dataset, table) in {"forms": ("LayoutDesigner", "LayoutDesigner", "FormLayout"),
                                          "explorers": ("LayoutDesigner", "LayoutDesigner", "ExplorerLayout"),
                                          "launchers": ("TechnicalConfiguration", "TechnicalConfiguration", "WorkflowLauncher")}.items():
        picked = [r for r in rows(space, dataset, table) if MODEL in (r.get("model"), r.get("Schema"))]
        for r in picked:
            r.pop("updatedBy", None); r.pop("updatedOn", None)
            if isinstance(r.get("layout"), str):
                try:
                    r["layout"] = json.loads(r["layout"])
                except ValueError:
                    pass
        write(os.path.join(REPO, "staging", "config", name + ".json"), {"model": MODEL, "rows": picked})
        print(f"  {name}: {len(picked)} rows")
    print("  matching: " + ", ".join(MATCH_TABLES) + " and the business object")
    # Org chart (DMDV): the HigherEdReportingLines configuration and its table and link rows, in data REST shape.
    dmdv = "Bebx-addon-dmdv-configuration/ebx-addon-dmdv-configuration/root/dataConfiguration/"
    for part in ("configuration", "tableConfiguration", "linkConfiguration"):
        st, out = call("GET", f"/ebx-dataservices/rest/data/v1/{dmdv}{part}?pageSize=1000&includeDetails=false&includeSelector=false&includeLabel=no")
        picked = [{"content": r["content"]} for r in (out.get("rows", []) if isinstance(out, dict) else [])
                  if "7a1c2e10-4b6d-4f3a-9e21-0d5f8c3b7a0" in json.dumps(r["content"])]
        write(os.path.join(REPO, "staging", "config", "rest", f"dmdv_{part}.json"), {"rows": picked})
        print(f"  org chart {part}: {len(picked)} rows")
    # AI Assistant functions of the mastering model, without the server-specific LLM id.
    st, out = call("POST", "/ebx-assistant/mcp/v1/data-model",
                   {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute_query",
                    "arguments": {"operation": "get_data_model_ai_assistant", "data_model_name": "HigherEdPeople360"}}},
                   accept="application/json, text/event-stream")
    try:
        funcs = json.loads(out["result"]["content"][0]["text"]).get("functions", [])
    except Exception:
        funcs = []
    if funcs:
        keep = ("tablePath", "label", "description", "enabled", "temperature", "prompt", "inputFields",
                "virtualInputFields", "outputFields", "virtualOutputFields")
        write(os.path.join(REPO, "staging", "config", "ai_functions.json"), [{k: f.get(k) for k in keep} for f in funcs])
    print(f"  AI functions: {len(funcs)}" + ("" if funcs else " (none on the server: staging/config/ai_functions.json kept)"))
