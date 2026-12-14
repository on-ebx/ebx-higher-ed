"""Generates the Transcripts and certifications form (105) and explorer (40)
and merges them into staging/config/forms.json and explorers.json."""
import json, os
M = "urn:ebx:publication:HigherEdPeople360"
E = lambda s: {"en-US": s}
def row(*cols, ratio=None):
    r = {"columns": len(cols), "blocks": [list(c) if isinstance(c, (list, tuple)) else [c] for c in cols]}
    if ratio: r["ratio"] = ratio
    return r
def panel(i, t, fields, note=None):
    b = {"type": "panel", "id": i, "title": E(t), "fields": [f if isinstance(f, dict) else {"p": f} for f in fields]}
    if note: b["note"] = E(note)
    return b
def tab(label, rows, count=None): return {"label": E(label), "rows": rows, "count": count or []}
LABEL = "Higher Ed People 360 · Transcript or certification"
form = {"id": 105, "label": LABEL, "model": M, "table": "/root/Credential", "active": True,
  "layout": {"format": "ebx-form-layout/1", "name": "Transcript or certification", "model": M, "table": "/root/Credential", "locales": ["en-US"], "tabs": [
    tab("Document", [
      row({"type": "hero", "id": "c-hero", "title": "/credentialName", "sub": ["/credentialId", "/person", "/issuer"], "chips": ["/documentType", "/verificationStatus"], "status": "/verificationStatus"}),
      row({"type": "facts", "id": "c-facts", "items": ["/issuedOn", "/expiresOn", "/verifiedOn", "/retentionUntil"]}),
      row({"type": "validation", "id": "c-val", "title": E("To resolve"), "sev": {"error": True, "warning": True, "info": False}, "group": "severity", "max": 5, "links": True, "hideEmpty": True}),
      row(panel("c-doc", "Document", ["/documentType", "/credentialName", "/issuer", "/issuingCampus", "/issuingCountry", "/documentLanguage", "/credentialNumber", "/issuedOn", "/expiresOn"],
                "Sample records: generated for the demo, not real people or documents."),
          panel("c-ver", "Verification", ["/verificationStatus", "/verificationMethod", "/verifiedBy", "/verifiedOn",
                {"p": "/confidential", "w": "yesno"}, "/retentionUntil", {"p": "/notes", "w": "area", "wide": True}],
                "Verified documents keep their verification date. A document past its expiry date is marked Expired automatically."), ratio="11"),
      row(panel("c-link", "Linked to", ["/person", "/academicRecord", "/application"])),
      row(panel("c-files", "Files", [{"p": "/files", "wide": True}], "Upload one or more files (PDF, image). Several files can be attached to one document.")),
    ])]}}
STATUS = {"Verified": "ok", "Under verification": "info", "Received": "muted", "Rejected": "bad", "Expired": "warn", "Superseded": "muted"}
explorer = {"id": 40, "label": "Higher Ed People 360 transcripts and certifications", "model": M, "table": "/root/Credential", "active": True, "version": None, "layout": {
  "format": "ebx-layout-designer/explorer", "version": 1, "title": E("Transcripts and certifications (sample records)"), "openTo": [],
  "variants": [{"id": "std", "name": E("Standard"), "roles": [], "layout": {
    "header": {"create": {"label": E("Add a document")}},
    "search": {"fields": ["/credentialId", "/credentialName", "/issuer", "/credentialNumber"], "placeholder": E("Document, issuer, number…")},
    "facets": [
      {"id": "flag", "kind": "flags", "title": E("Highlights"), "flags": [
        {"id": "TODO", "tone": "warn", "label": E("Awaiting verification"), "when": {"field": "/verificationStatus", "in": ["Received", "Under verification"]}},
        {"id": "EXP", "tone": "warn", "label": E("Expired"), "when": {"field": "/verificationStatus", "in": ["Expired"]}},
        {"id": "REJ", "tone": "bad", "label": E("Rejected"), "when": {"field": "/verificationStatus", "in": ["Rejected"]}},
        {"id": "CONF", "tone": "info", "label": E("Confidential (FERPA)"), "when": {"field": "/confidential", "in": [True]}}]},
      {"id": "type", "kind": "field", "field": "/documentType", "title": E("Document type"), "widget": "chips"},
      {"id": "status", "kind": "field", "field": "/verificationStatus", "title": E("Verification"), "widget": "chips"},
      {"id": "method", "kind": "field", "field": "/verificationMethod", "title": E("Verified through")},
      {"id": "campus", "kind": "field", "field": "/issuingCampus", "title": E("Issuing campus"), "widget": "chips"},
      {"id": "fav", "kind": "favorites"}],
    "tiles": [
      {"id": "todo", "label": E("Awaiting verification"), "tone": "warn", "flag": "TODO"},
      {"id": "ok", "label": E("Verified"), "tone": "ok", "set": {"status": ["Verified"]}},
      {"id": "exp", "label": E("Expired"), "tone": "warn", "flag": "EXP"},
      {"id": "conf", "label": E("Confidential"), "tone": "info", "flag": "CONF"}],
    "sorts": [{"field": "/issuedOn", "dir": "desc", "label": E("Newest first")}, {"field": "/expiresOn", "dir": "asc", "label": E("Expiring soonest")}],
    "pageSize": 48,
    "card": {"layout": "vertical", "minWidth": 300, "edge": "pill", "title": "/credentialName",
      "overline": [{"field": "/credentialId", "widget": "text"}, {"field": "/documentType", "widget": "text"}],
      "pill": {"field": "/verificationStatus", "colors": STATUS, "default": "muted"},
      "subtitle": [{"field": "/person", "widget": "bold"}, {"field": "/issuer", "widget": "text"}],
      "lines": [{"field": "/issuedOn", "widget": "text", "label": E("Issued")}, {"field": "/expiresOn", "widget": "text", "label": E("Expires")},
                {"field": "/verificationMethod", "widget": "text", "label": E("Verified through")}],
      "tags": [{"flags": "flag"}], "actions": [{"action": "open"}, {"action": "favorite"}]}}}]}}
for fname, new in (("forms.json", [form]), ("explorers.json", [explorer])):
    p = os.path.join("staging", "config", fname); d = json.load(open(p))
    d["rows"] = [r for r in d["rows"] if r["id"] != new[0]["id"]] + new
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False); print(fname, len(d["rows"]))
srv = os.path.expanduser("~/mnt/common/people360/studio")
json.dump({"forms": [form], "explorers": [explorer]}, open(os.path.join(srv, "credential_layouts.json"), "w"), ensure_ascii=False)
print("served copy written")
