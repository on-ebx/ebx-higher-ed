"""Generates the Selection Studio form and explorer layouts (ids 101-104, 38-39)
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
def form(i, label, table, tabs):
    return {"id": i, "label": label, "model": M, "table": table, "active": True,
            "layout": {"format": "ebx-form-layout/1", "name": label.split(" · ")[-1], "model": M, "table": table, "locales": ["en-US"], "tabs": tabs}}
AI = "AI-prepared text supports reviewers: it summarises and checks, and never scores, ranks, selects or rejects anyone. Verify it against the file."
app = form(101, "Higher Ed Selection Studio · Application 360", "/root/Application", [
  tab("Evaluation", [
    row({"type": "hero", "id": "a-hero", "title": "/applicant", "sub": ["/applicationId", "/opportunity", "/submittedOn"], "chips": ["/status", "/band", "/identityStatus"], "status": "/status", "meter": "/score"}),
    row({"type": "facts", "id": "a-facts", "items": ["/score", "/reviewsDone", "/spread", "/rankInPool", "/materialsComplete"], "count": "/reviews"}),
    row({"type": "validation", "id": "a-val", "title": E("To resolve"), "sev": {"error": True, "warning": True, "info": False}, "group": "severity", "max": 5, "links": True, "hideEmpty": True}),
    row(panel("a-known", "Who the university already knows", ["/identityStatus", {"p": "/knownAs", "w": "area", "wide": True}, "/applicant"],
              "Resolved against the governed person record across every campus: current and past roles, newest first."),
        [panel("a-score", "Score and calibration", ["/score", "/band", "/rankInPool", "/reviewsDone", "/spread", {"p": "/needsCalibration", "w": "yesno"}],
               "Scores come only from faculty reviewers using the published rubric. A band needs two submitted reviews; a spread of 2 or more levels on any criterion asks the committee to calibrate."),
         {"type": "checklist", "id": "a-ready", "title": E("Ready for committee"), "items": [
            {"label": E("Identity resolved"), "when": {"filled": "/identityStatus"}},
            {"label": E("Reviewer brief prepared"), "when": {"filled": "/aiBrief"}},
            {"label": E("Completeness checked"), "when": {"filled": "/aiChecks"}},
            {"label": E("At least one review submitted"), "when": {"filled": "/score"}},
            {"label": E("Band assigned"), "when": {"filled": "/rankInPool"}}]}], ratio="11"),
    row({"type": "chart", "id": "a-rec", "title": E("Reviewer recommendations"), "a": "/reviews", "by": "/recommendation", "measure": {"fn": "count"}, "shape": "donut", "top": 6, "hideCreate": True},
        {"type": "chart", "id": "a-rst", "title": E("Reviews by status"), "a": "/reviews", "by": "/status", "measure": {"fn": "count"}, "shape": "bars", "top": 6, "hideCreate": True}, ratio="11"),
    row({"type": "grid", "id": "a-reviews", "a": "/reviews", "style": "native", "title": E("Reviews"), "note": E("Open a review to see each criterion score and its evidence.")}),
  ], ["/reviews"]),
  tab("Evidence", [
    row(panel("a-study", "Prior study", ["/priorDegree", "/priorInstitution", "/gpa", "/gpaScale"]),
        panel("a-research", "Research and teaching", ["/publications", "/fwciPercentile", "/grantsUsd", "/teachingYears", "/orcid", "/researchTags"],
              "Field-normalised indicators only, in line with DORA and CoARA: no journal impact factors or h-index."), ratio="11"),
    row(panel("a-mat", "Materials", [{"p": "/cvReceived", "w": "yesno"}, {"p": "/statementReceived", "w": "yesno"}, {"p": "/transcriptReceived", "w": "yesno"}, "/lettersRequired", "/lettersReceived", "/materialsComplete", "/interviewAt"])),
  ]),
  tab("AI preparation", [
    row(panel("a-ai", "Prepared for reviewers", [{"p": "/aiBrief", "w": "area", "wide": True}, {"p": "/aiChecks", "w": "area", "wide": True}, {"p": "/aiScoreExplanation", "w": "area", "wide": True}], AI)),
  ]),
  tab("Decision", [
    row(panel("a-dec", "Committee decision", ["/decision", {"p": "/decisionRationale", "w": "area", "wide": True}, "/decidedBy", "/decidedOn"],
              "Recorded by the committee or search chair through the decision workflow. Every decision needs a rationale, a decider and a date."),
        panel("a-letter", "Letter", [{"p": "/aiLetterDraft", "w": "area", "wide": True}], "Draft only: staff edit and send it. It communicates the recorded decision and never makes one."), ratio="11"),
  ]),
  tab("History", [row({"type": "history", "id": "a-hist", "title": E("Change history"), "fields": ["/status", "/score", "/band", "/rankInPool", "/needsCalibration", "/decision", "/decidedBy"], "max": 15, "author": True})]),
])
rev = form(102, "Higher Ed Selection Studio · Review", "/root/Review", [
  tab("Review", [
    row({"type": "hero", "id": "r-hero", "title": "/reviewer", "sub": ["/application", "/stage", "/submittedOn"], "chips": ["/status", "/recommendation"], "status": "/status", "meter": "/composite"}),
    row({"type": "validation", "id": "r-val", "title": E("To resolve"), "sev": {"error": True, "warning": True, "info": False}, "group": "severity", "max": 5, "links": True, "hideEmpty": True}),
    row([panel("r-main", "Your evaluation", [{"p": "/noConflict", "w": "yesno"}, "/recommendation", {"p": "/comments", "w": "area", "wide": True}, "/composite"],
               "Score each criterion against its anchors and cite the evidence. The composite recalculates when you save."),
         {"type": "checklist", "id": "r-ready", "title": E("Before you submit"), "items": [
            {"label": E("No conflict of interest declared"), "when": {"filled": "/noConflict"}},
            {"label": E("Recommendation chosen"), "when": {"filled": "/recommendation"}},
            {"label": E("Comments written"), "when": {"filled": "/comments"}},
            {"label": E("Form checked"), "when": {"filled": "/aiReviewCheck"}}]}],
        panel("r-ai", "Form check (AI-prepared)", [{"p": "/aiReviewCheck", "w": "area", "wide": True}], "Flags gaps in your own form. It never proposes scores."), ratio="21"),
    row({"type": "grid", "id": "r-scores", "a": "/scores", "style": "native", "title": E("Criterion scores (0-4, with evidence)")}),
  ], ["/scores"]),
  tab("History", [row({"type": "history", "id": "r-hist", "title": E("Change history"), "fields": ["/status", "/recommendation", "/composite", "/noConflict"], "max": 15, "author": True})]),
])
opp = form(103, "Higher Ed Selection Studio · Opportunity", "/root/Opportunity", [
  tab("Pool", [
    row({"type": "hero", "id": "o-hero", "title": "/title", "sub": ["/opportunityCode", "/campus", "/cycle"], "chips": ["/track", "/status"], "status": "/status"}),
    row({"type": "facts", "id": "o-facts", "items": ["/seats", "/opensOn", "/deadline", "/rubric", "/chair"], "count": "/applications"}),
    row({"type": "chart", "id": "o-band", "title": E("Applications by band"), "a": "/applications", "by": "/band", "measure": {"fn": "count"}, "shape": "bars", "top": 6, "hideCreate": True},
        {"type": "chart", "id": "o-st", "title": E("Applications by status"), "a": "/applications", "by": "/status", "measure": {"fn": "count"}, "shape": "donut", "top": 8, "hideCreate": True}, ratio="11"),
    row({"type": "chart", "id": "o-id", "title": E("Applicants by identity status"), "a": "/applications", "by": "/identityStatus", "measure": {"fn": "count"}, "shape": "bars", "top": 6, "hideCreate": True}),
    row({"type": "grid", "id": "o-apps", "a": "/applications", "style": "native", "title": E("Applicant pool"), "note": E("Rank in pool orders banded applications by reviewer score; the committee decides.")}),
  ], ["/applications"]),
  tab("Details", [row(panel("o-det", "Opportunity", ["/opportunityCode", "/title", "/track", "/campus", "/orgUnit", "/program", "/cycle", "/seats", "/opensOn", "/deadline", "/rubric", "/chair", "/status", {"p": "/description", "w": "area", "wide": True}]),
                      panel("o-ai", "AI disclosure shown to applicants", [{"p": "/aiDisclosure", "w": "area", "wide": True}]), ratio="21")]),
])
rub = form(104, "Higher Ed Selection Studio · Rubric", "/root/Rubric", [
  tab("Rubric", [
    row({"type": "hero", "id": "b-hero", "title": "/name", "sub": ["/code", "/version"], "chips": ["/track"]}),
    row(panel("b-det", "Rubric", ["/code", "/name", "/track", "/version", {"p": "/locked", "w": "yesno"}, {"p": "/description", "w": "area", "wide": True}],
              "Lock a rubric before the first review of a cycle so every applicant is judged on the same criteria and weights."),
        panel("b-ai", "AI disclosure", [{"p": "/aiDisclosure", "w": "area", "wide": True}]), ratio="21"),
    row({"type": "chart", "id": "b-w", "title": E("Criteria by category"), "a": "/criteria", "by": "/category", "measure": {"fn": "count"}, "shape": "donut", "top": 8, "hideCreate": True}),
    row({"type": "grid", "id": "b-crit", "a": "/criteria", "style": "native", "title": E("Criteria, weights and anchors")}),
  ], ["/criteria"]),
])
def explorer(i, label, table, layout): return {"id": i, "label": label, "model": M, "table": table, "active": True, "layout": layout, "version": None}
BAND = {"Exceptional": "ok", "Strong": "ok", "Viable": "info", "Not yet competitive": "muted", "Awaiting reviews": "warn"}
pool = explorer(38, "Higher Ed Selection Studio applicant pool", "/root/Application", {
  "format": "ebx-layout-designer/explorer", "version": 1, "title": E("Selection Studio · Applicant pool"), "openTo": [],
  "derived": {"reviews": {"type": "count", "association": "/reviews"}},
  "variants": [{"id": "std", "name": E("Standard"), "roles": [], "layout": {
    "search": {"fields": ["/applicationId", "/knownAs", "/researchTags", "/priorInstitution"], "placeholder": E("Application, role, research area, institution…")},
    "facets": [
      {"id": "flag", "kind": "flags", "title": E("Highlights"), "flags": [
        {"id": "CAL", "tone": "warn", "label": E("Reviewers disagree: calibrate"), "when": {"field": "/needsCalibration", "in": [True]}},
        {"id": "KNOWN", "tone": "info", "label": E("Already known to the university"), "when": {"field": "/identityStatus", "in": ["Resolved: known to the university"]}},
        {"id": "UNRES", "tone": "bad", "label": E("Identity unresolved"), "when": {"field": "/identityStatus", "in": ["Unresolved: merged into another person record", "Unresolved: possible duplicate person", "Unresolved: not linked to a person", "Unresolved: person not found"]}},
        {"id": "AWAIT", "tone": "muted", "label": E("Awaiting reviews"), "when": {"field": "/band", "in": ["Awaiting reviews"]}},
        {"id": "INC", "tone": "warn", "label": E("Materials incomplete"), "when": {"field": "/status", "in": ["Incomplete"]}}]},
      {"id": "opp", "kind": "field", "field": "/opportunity", "title": E("Opportunity"), "widget": "chips"},
      {"id": "band", "kind": "field", "field": "/band", "title": E("Band"), "widget": "chips"},
      {"id": "status", "kind": "field", "field": "/status", "title": E("Status"), "widget": "chips"},
      {"id": "ident", "kind": "field", "field": "/identityStatus", "title": E("Identity")},
      {"id": "score", "kind": "ranges", "field": "/score", "title": E("Reviewer score"), "ranges": [
        {"code": "ex", "min": 85, "label": E("85 and above")}, {"code": "st", "min": 75, "max": 85, "label": E("75 to 84")},
        {"code": "vi", "min": 65, "max": 75, "label": E("65 to 74")}, {"code": "lo", "max": 65, "label": E("Below 65")}]},
      {"id": "fav", "kind": "favorites"}],
    "tiles": [
      {"id": "top", "label": E("Exceptional and strong"), "tone": "ok", "set": {"band": ["Exceptional", "Strong"]}},
      {"id": "cal", "label": E("Needs calibration"), "tone": "warn", "flag": "CAL"},
      {"id": "known", "label": E("Known to the university"), "tone": "info", "flag": "KNOWN"},
      {"id": "await", "label": E("Awaiting reviews"), "tone": "muted", "flag": "AWAIT"},
      {"id": "inc", "label": E("Incomplete files"), "tone": "warn", "flag": "INC"}],
    "sorts": [{"field": "/score", "dir": "desc", "label": E("Highest reviewer score first")},
              {"field": "/rankInPool", "dir": "asc", "label": E("Rank in pool")},
              {"field": "/spread", "dir": "desc", "label": E("Largest reviewer disagreement first")},
              {"field": "/submittedOn", "dir": "desc", "label": E("Newest first")}],
    "pageSize": 48,
    "card": {"layout": "vertical", "minWidth": 300, "edge": "pill", "title": "/applicant",
      "overline": [{"field": "/applicationId", "widget": "text"}, {"field": "/opportunity", "widget": "text"}],
      "pill": {"field": "/band", "colors": BAND, "default": "muted"},
      "subtitle": [{"field": "/status", "widget": "bold"}, {"field": "/identityStatus", "widget": "text"}],
      "lines": [{"field": "/knownAs", "widget": "text", "label": E("Known as")},
                {"field": "/priorInstitution", "widget": "text", "label": E("From")},
                {"field": "/researchTags", "widget": "text", "label": E("Interests")}],
      "kpis": [{"field": "/score", "widget": "num", "label": E("score")}, {"field": "/rankInPool", "widget": "num", "label": E("rank")}, {"derived": "reviews", "widget": "num", "label": E("reviews")}],
      "tags": [{"flags": "flag"}], "actions": [{"action": "open"}, {"action": "favorite"}]}}}]})
opps = explorer(39, "Higher Ed Selection Studio opportunities", "/root/Opportunity", {
  "format": "ebx-layout-designer/explorer", "version": 1, "title": E("Selection Studio · Opportunities"), "openTo": [],
  "derived": {"apps": {"type": "count", "association": "/applications"}},
  "variants": [{"id": "std", "name": E("Standard"), "roles": [], "layout": {
    "search": {"fields": ["/opportunityCode", "/title", "/cycle"], "placeholder": E("Opportunity, title, cycle…")},
    "facets": [{"id": "track", "kind": "field", "field": "/track", "title": E("Track"), "widget": "chips"},
               {"id": "campus", "kind": "field", "field": "/campus", "title": E("Campus"), "widget": "chips"},
               {"id": "status", "kind": "field", "field": "/status", "title": E("Status"), "widget": "chips"}],
    "tiles": [{"id": "stu", "label": E("Student admissions"), "tone": "info", "set": {"track": ["Undergraduate admission", "Graduate admission", "Research degree"]}},
              {"id": "sch", "label": E("Research scholars"), "tone": "info", "set": {"track": ["Research scholar"]}},
              {"id": "fac", "label": E("Faculty searches"), "tone": "ok", "set": {"track": ["Faculty position"]}}],
    "sorts": [{"field": "/deadline", "dir": "asc", "label": E("Deadline soonest")}], "pageSize": 24,
    "card": {"layout": "vertical", "minWidth": 300, "edge": "pill", "title": "/title",
      "overline": [{"field": "/opportunityCode", "widget": "text"}, {"field": "/campus", "widget": "text"}],
      "pill": {"field": "/track", "colors": {"Faculty position": "ok", "Research scholar": "info", "Research degree": "info", "Graduate admission": "info", "Undergraduate admission": "info"}, "default": "muted"},
      "subtitle": [{"field": "/cycle", "widget": "bold"}, {"field": "/status", "widget": "text"}],
      "lines": [{"field": "/deadline", "widget": "text", "label": E("Deadline")}, {"field": "/rubric", "widget": "text", "label": E("Rubric")}, {"field": "/chair", "widget": "text", "label": E("Chair")}],
      "kpis": [{"field": "/seats", "widget": "num", "label": E("seats")}, {"derived": "apps", "widget": "num", "label": E("applications")}],
      "actions": [{"action": "open"}]}}}]})
for fname, new in (("forms.json", [app, rev, opp, rub]), ("explorers.json", [pool, opps])):
    p = os.path.join("staging", "config", fname); d = json.load(open(p))
    keep = [r for r in d["rows"] if r["id"] not in {n["id"] for n in new}]
    d["rows"] = keep + new
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
    print(fname, len(d["rows"]))
# a copy the browser can fetch to upsert them on the running server
srv = os.path.expanduser("~/mnt/common/people360/studio"); os.makedirs(srv, exist_ok=True)
json.dump({"forms": [app, rev, opp, rub], "explorers": [pool, opps]}, open(os.path.join(srv, "layouts.json"), "w"), ensure_ascii=False)
print("served copy written")
