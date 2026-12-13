"""Writes staging/config/rest/*.json: the layout and launcher rows in the data REST "rows" shape,
packaged into the module for HigherEdAutoInstaller. Run after export_config.py."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(ROOT, "staging", "config", "rest"), exist_ok=True)
for f in ["forms.json", "explorers.json", "launchers.json", "homepages.json"]:
    d = json.load(open(os.path.join(ROOT, "staging", "config", f)))
    rows = []
    for r in d["rows"]:
        c = {k: {"content": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
             for k, v in r.items() if k not in ("updatedBy", "updatedOn") and v is not None}
        rows.append({"content": c})
    json.dump({"rows": rows}, open(os.path.join(ROOT, "staging", "config", "rest", f), "w"), ensure_ascii=False)
    print(f"  rest rows: {f} {len(rows)}")
