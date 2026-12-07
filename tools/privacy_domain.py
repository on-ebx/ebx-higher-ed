#!/usr/bin/env python3
"""Registers Higher Ed People 360 as a domain of ebx-privacy (idempotent), so the Privacy module governs its persons:
requests, erasure, consents, legal holds and breaches. The Higher Ed model does not change for this: the domain
describes itself by data (RegisteredDomain, RegisteredTable, PersonalDataField), as ebx-privacy expects.

  EBX_URL=http://localhost:8100 EBX_USER=... EBX_PASSWORD=... tools/privacy_domain.py [--dry-run]

Needs ebx-privacy with RegisteredDomain.regulations and the US reference data (FERPA, GLBA_SR, EDUCATION, STUDENT):
PhilippeAssuncao/ebx-privacy, branch feature/us-higher-ed-regulations (PR #3).

What it writes:
- RegisteredDomain HIGHER_ED_PEOPLE: dataspace HigherEdMastering, dataset HigherEdPeople360, person table /root/Person,
  residence from ./privacyResidence (US-MA, US-NH, or the ISO country), default category STUDENT, and the regulations
  every person of the domain falls under whatever the residence: FERPA and the GLBA Safeguards Rule.
- One RegisteredTable per table holding personal data (all historized: profile ebx-allBranches), with the path to the
  person.
- One PersonalDataField per personal field: category, anonymization rule, and the role it plays in identifying a
  person who sends a request. Academic records and degrees are KEPT on erasure (an institution keeps transcripts);
  the hold that says why comes from the RECORDKEEPING reason (see docs/compliance.md).
"""
import base64, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request

URL = os.environ.get("EBX_URL", "http://localhost:8100").rstrip("/")
USER = os.environ.get("EBX_USER") or input("EBX login: ")
PASSWORD = os.environ.get("EBX_PASSWORD") or getpass.getpass("EBX password: ")
DRY = "--dry-run" in sys.argv
AUTH = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
BASE = "/ebx-dataservices/rest/data/v1/BPrivacy/Privacy/root/"

DOMAIN = "HIGHER_ED_PEOPLE"
DOMAIN_ROW = {
    "code": DOMAIN, "label": "Personnes de l'enseignement supérieur (Higher Ed People 360)",
    "labelEn": "Higher education people (Higher Ed People 360)",
    "dataspace": "HigherEdMastering", "dataset": "HigherEdPeople360", "dataModel": "urn:ebx:publication:UMassPeople360",
    "subjectTable": "/root/Person", "residenceCountryPath": "./privacyResidence", "relationEndPath": None,
    "lastContactPath": None, "defaultCategory": "STUDENT", "active": True, "regulations": ["FERPA", "GLBA_SR"],
}

# table: (path to the person, erasure, [(field, category, anonymization rule, identifier role)])
TABLES = {
    "/root/Person": (None, "ANONYMIZE", [
        ("./enterpriseGuid", "IDENTITY", "KEEP", "CUSTOMER_ID"),
        ("./legalFirstName", "IDENTITY", "EMPTY", "FIRST_NAME"),
        ("./legalMiddleName", "IDENTITY", "EMPTY", None),
        ("./legalLastName", "IDENTITY", "EMPTY", "LAST_NAME"),
        ("./preferredFirstName", "IDENTITY", "EMPTY", None),
        ("./nameSuffix", "IDENTITY", "EMPTY", None),
        ("./pronouns", "IDENTITY", "EMPTY", None),
        ("./dateOfBirth", "IDENTITY", "YEAR_ONLY", "BIRTH_DATE"),
        ("./universityEmail", "CONTACT", "EMPTY", "EMAIL"),
        ("./personalEmail", "CONTACT", "EMPTY", "EMAIL"),
        ("./mobilePhone", "CONTACT", "EMPTY", "PHONE"),
        ("./homeAddress/line1", "CONTACT", "EMPTY", None),
        ("./homeAddress/line2", "CONTACT", "EMPTY", None),
        ("./homeAddress/city", "CONTACT", "EMPTY", None),
        ("./homeAddress/postalCode", "CONTACT", "EMPTY", None),
        ("./homeAddress/state", "LOCATION", "KEEP", None),
        ("./homeAddress/country", "LOCATION", "KEEP", "COUNTRY"),
        ("./citizenshipCountry", "IDENTITY", "EMPTY", None),
        ("./netId", "ONLINE_ID", "UNIQUE_TOKEN", None),
        ("./photo", "IMAGE", "EMPTY", None),
        ("./identityDocuments", "ID_DOCUMENT", "EMPTY", None),
    ]),
    "/root/PersonIdentifier": ("./person", "ANONYMIZE", [
        ("./identifierValue", "ID_DOCUMENT", "UNIQUE_TOKEN", None),
        ("./documentImage", "ID_DOCUMENT", "EMPTY", None),
    ]),
    "/root/PersonAddress": ("./person", "ANONYMIZE", [
        ("./line1", "CONTACT", "EMPTY", None), ("./line2", "CONTACT", "EMPTY", None),
        ("./city", "CONTACT", "EMPTY", None), ("./postalCode", "CONTACT", "EMPTY", None),
        ("./stateProvince", "LOCATION", "KEEP", None), ("./country", "LOCATION", "KEEP", None),
    ]),
    "/root/PersonContactPoint": ("./person", "ANONYMIZE", [
        ("./contactValue", "CONTACT", "EMPTY", None),
    ]),
    "/root/AcademicRecord": ("./person", "ANONYMIZE", [
        ("./studentId", "EDUCATION", "KEEP", None),
        ("./cumulativeGpa", "EDUCATION", "KEEP", None),
        ("./academicStanding", "EDUCATION", "KEEP", None),
        ("./transcripts", "EDUCATION", "KEEP", None),
        ("./admissionDocuments", "EDUCATION", "EMPTY", None),
    ]),
    "/root/Degree": ("./person", "ANONYMIZE", [
        ("./degreeName", "EDUCATION", "KEEP", None),
        ("./diploma", "EDUCATION", "KEEP", None),
    ]),
    "/root/Employment": ("./person", "ANONYMIZE", [
        ("./hrEmplId", "PROFESSIONAL", "UNIQUE_TOKEN", None),
        ("./jobTitle", "PROFESSIONAL", "KEEP", None),
        ("./employmentDocuments", "PROFESSIONAL", "EMPTY", None),
    ]),
    "/root/Application": ("./applicant", "ANONYMIZE", [
        ("./gpa", "EDUCATION", "EMPTY", None),
        ("./priorInstitution", "EDUCATION", "EMPTY", None),
        ("./orcid", "ONLINE_ID", "EMPTY", None),
        ("./knownAs", "PROFESSIONAL", "EMPTY", None),
        ("./aiBrief", "EDUCATION", "EMPTY", None),
        ("./aiLetterDraft", "EDUCATION", "EMPTY", None),
        ("./decisionRationale", "EDUCATION", "EMPTY", None),
    ]),
}


def call(method, path, body=None):
    if DRY and method != "GET":
        print("DRY", method, path, json.dumps(body)[:200]); return 200, {}
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={"Authorization": AUTH, "Accept": "application/json", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            text = r.read().decode()
            return r.status, (json.loads(text) if text.strip().startswith(("{", "[")) else text)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def wrap(v):
    if isinstance(v, list):
        return {"content": [{"content": x} for x in v]}
    return {"content": v}


def find(table, predicate):
    st, out = call("GET", BASE + table + "?filter=" + urllib.parse.quote(predicate) + "&includeDetails=false&pageSize=5")
    if st != 200:
        sys.exit(f"{table}: HTTP {st} {out}")
    rows = out.get("rows", []) if isinstance(out, dict) else []
    return rows[0]["content"] if rows else None


def ensure(table, predicate, content):
    row = find(table, predicate)
    if row:
        return row.get("id", {}).get("content")
    st, out = call("POST", BASE + table + "?includeDetails=false", {"rows": [{"content": {k: wrap(v) for k, v in content.items()}}]})
    if st not in (200, 201):
        sys.exit(f"{table}: HTTP {st} {out}")
    row = find(table, predicate)
    return row.get("id", {}).get("content") if row else None


def main():
    existing = find("RegisteredDomain", f"./code='{DOMAIN}'")
    content = {k: wrap(v) for k, v in DOMAIN_ROW.items()}
    if existing:
        st, out = call("PUT", BASE + f"RegisteredDomain/{DOMAIN}", {"content": content})
        print("RegisteredDomain updated:", DOMAIN, st)
    else:
        st, out = call("POST", BASE + "RegisteredDomain", {"rows": [{"content": content}]})
        print("RegisteredDomain created:", DOMAIN, st)
    if st not in (200, 201, 204):
        sys.exit(f"RegisteredDomain: HTTP {st} {out}")
    fields = 0
    for path, (to_person, erasure, specs) in TABLES.items():
        table_id = ensure("RegisteredTable", f"./domain='{DOMAIN}' and ./tablePath='{path}'",
                          {"domain": DOMAIN, "tablePath": path, "pathToSubject": to_person, "historized": True, "onErasure": erasure})
        for field, category, rule, role in specs:
            ensure("PersonalDataField", f"./registeredTable='{table_id}' and ./fieldPath='{field}'",
                   {"registeredTable": str(table_id), "fieldPath": field, "category": category, "anonymizationRule": rule,
                    "identifierRole": role, "status": "VALIDATED"})
            fields += 1
    print(f"{DOMAIN}: {len(TABLES)} tables, {fields} personal fields registered")


if __name__ == "__main__":
    main()
