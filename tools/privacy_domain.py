#!/usr/bin/env python3
"""Registers Higher Ed People 360 as a domain of ebx-privacy (idempotent), so the Privacy module governs its persons:
requests, erasure, consents, legal holds and breaches. The Higher Ed model does not change for this: the domain
describes itself by data (RegisteredDomain, RegisteredTable, PersonalDataField), as ebx-privacy expects.

  EBX_URL=http://localhost:8080 EBX_USER=admin EBX_PASSWORD=... tools/privacy_domain.py [--dry-run]
  tools/privacy_domain.py --spec      # rewrites staging/config/privacy_domain.json, which the installer applies

The module's installer does the same registration on start (step "privacy", when ebx-privacy is there), from
staging/config/privacy_domain.json: keep that file in step with this one (--spec; tools/test.sh checks it).

Needs ebx-privacy with RegisteredDomain.regulations and the US reference data (FERPA, GLBA_SR, EDUCATION, STUDENT):
PhilippeAssuncao/ebx-privacy pull request #3. Without them the script stops before writing anything.

What it writes:
- RegisteredDomain HIGHER_ED_PEOPLE: dataspace HigherEdMastering, dataset HigherEdPeople360, person table /root/Person,
  default category STUDENT, and the regulations every person of the domain falls under whatever the residence: FERPA
  and the GLBA Safeguards Rule. The residence is given person by person when tools/privacy_sync.py registers them.
- One RegisteredTable per table holding personal data, with the path to the person (one foreign key to Person).
- One PersonalDataField per personal field: category, anonymization rule, and the role it plays in identifying a
  person who sends a request. Education records (academic records, degrees, transcripts) are KEPT on erasure: an
  institution keeps them; admission files, application texts and source copies are emptied.
- The processing activity "Directory information (FERPA)" and its purpose: a student's directory opt-out
  (Person.ferpaDirectoryBlock) is recorded as a refusal on that purpose by tools/privacy_sync.py.
Labels follow ebx-privacy's convention: French in the field, English in its 'En' twin.
"""
import base64, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request

URL = os.environ.get('EBX_URL', 'http://localhost:8080').rstrip('/')
DRY = '--dry-run' in sys.argv
BASE = '/ebx-dataservices/rest/data/v1/BPrivacy/Privacy/root/'

DOMAIN = 'HIGHER_ED_PEOPLE'
DOMAIN_ROW = {
    'code': DOMAIN, 'label': "Personnes de l'enseignement supérieur (Higher Ed People 360)",
    'labelEn': 'Higher education people (Higher Ed People 360)',
    'dataspace': 'HigherEdMastering', 'dataset': 'HigherEdPeople360', 'dataModel': 'urn:ebx:publication:HigherEdPeople360',
    'subjectTable': '/root/Person', 'residenceCountryPath': None, 'relationEndPath': None, 'lastContactPath': None,
    'defaultCategory': 'STUDENT', 'active': True, 'regulations': ['FERPA', 'GLBA_SR'],
}
DIRECTORY_ACTIVITY = {
    'name': "Informations d'annuaire des étudiants (FERPA)", 'nameEn': 'Student directory information (FERPA)',
    'description': "Publication des informations d'annuaire (nom, adresse électronique, programme, diplômes) ; l'étudiant peut s'y opposer (34 CFR 99.37).",
    'descriptionEn': 'Disclosure of directory information (name, e-mail address, program, degrees); a student may opt out (34 CFR 99.37).',
    'controllerRole': 'CONTROLLER', 'domain': DOMAIN, 'subjectCategories': ['STUDENT', 'ALUMNUS'],
    'dataCategories': ['IDENTITY', 'CONTACT', 'EDUCATION'], 'status': 'ACTIVE',
}
DIRECTORY_PURPOSE = {'label': "Communication des informations d'annuaire", 'labelEn': 'Disclosure of directory information',
                     'consentRequired': False}

# table: (path to the person, on erasure, [(field, category, anonymization rule, identifier role)])
# identifier roles are ebx-privacy's (CUSTOMER_ID is its role for "the person's number in the domain": here the person key)
TABLES = {
    '/root/Person': (None, 'ANONYMIZE', [
        ('./enterpriseGuid', 'IDENTITY', 'KEEP', 'CUSTOMER_ID'),
        ('./legalFirstName', 'IDENTITY', 'EMPTY', 'FIRST_NAME'),
        ('./legalMiddleName', 'IDENTITY', 'EMPTY', None),
        ('./legalLastName', 'IDENTITY', 'EMPTY', 'LAST_NAME'),
        ('./preferredFirstName', 'IDENTITY', 'EMPTY', None),
        ('./nameSuffix', 'IDENTITY', 'EMPTY', None),
        ('./pronouns', 'IDENTITY', 'EMPTY', None),
        ('./dateOfBirth', 'IDENTITY', 'YEAR_ONLY', 'BIRTH_DATE'),
        ('./countryOfBirth', 'IDENTITY', 'EMPTY', None),
        ('./citizenshipCountry', 'IDENTITY', 'EMPTY', None),
        ('./languagesSpoken', 'IDENTITY', 'EMPTY', None),
        ('./deceasedDate', 'IDENTITY', 'EMPTY', None),
        ('./universityEmail', 'CONTACT', 'EMPTY', 'EMAIL'),
        ('./personalEmail', 'CONTACT', 'EMPTY', 'EMAIL'),
        ('./mobilePhone', 'CONTACT', 'EMPTY', 'PHONE'),
        ('./homeAddress/line1', 'CONTACT', 'EMPTY', None),
        ('./homeAddress/line2', 'CONTACT', 'EMPTY', None),
        ('./homeAddress/city', 'CONTACT', 'EMPTY', None),
        ('./homeAddress/postalCode', 'CONTACT', 'EMPTY', None),
        ('./homeAddress/state', 'LOCATION', 'KEEP', None),
        ('./homeAddress/country', 'LOCATION', 'KEEP', 'COUNTRY'),
        ('./residency', 'LOCATION', 'EMPTY', None),
        ('./netId', 'ONLINE_ID', 'UNIQUE_TOKEN', None),
        ('./photo', 'IMAGE', 'EMPTY', None),
        ('./identityDocuments', 'ID_DOCUMENT', 'EMPTY', None),
    ]),
    '/root/PersonIdentifier': ('./person', 'ANONYMIZE', [
        ('./identifierValue', 'ID_DOCUMENT', 'UNIQUE_TOKEN', None),
        ('./documentImage', 'ID_DOCUMENT', 'EMPTY', None),
    ]),
    '/root/PersonAddress': ('./person', 'ANONYMIZE', [
        ('./line1', 'CONTACT', 'EMPTY', None), ('./line2', 'CONTACT', 'EMPTY', None),
        ('./city', 'CONTACT', 'EMPTY', None), ('./postalCode', 'CONTACT', 'EMPTY', None),
        ('./stateProvince', 'LOCATION', 'KEEP', None), ('./country', 'LOCATION', 'KEEP', None),
    ]),
    '/root/PersonContactPoint': ('./person', 'ANONYMIZE', [
        ('./contactValue', 'CONTACT', 'EMPTY', None),
    ]),
    '/root/SourceRecord': ('./person', 'ANONYMIZE', [   # the copies received from the source systems
        ('./firstName', 'IDENTITY', 'EMPTY', None), ('./lastName', 'IDENTITY', 'EMPTY', None),
        ('./dateOfBirth', 'IDENTITY', 'EMPTY', None), ('./email', 'CONTACT', 'EMPTY', None),
        ('./phone', 'CONTACT', 'EMPTY', None), ('./postalCode', 'CONTACT', 'EMPTY', None),
    ]),
    '/root/ReconciliationCase': ('./candidatePerson', 'ANONYMIZE', [
        ('./evidence', 'IDENTITY', 'EMPTY', None), ('./resolutionNote', 'IDENTITY', 'EMPTY', None),
        ('./attachments', 'IDENTITY', 'EMPTY', None),
    ]),
    '/root/ProcessingEvent': ('./person', 'ANONYMIZE', [
        ('./detail', 'IDENTITY', 'EMPTY', None),
    ]),
    '/root/LifecycleEvent': ('./person', 'ANONYMIZE', [
        ('./description', 'IDENTITY', 'EMPTY', None),
    ]),
    '/root/Affiliation': ('./person', 'ANONYMIZE', [
        ('./title', 'PROFESSIONAL', 'KEEP', None),
    ]),
    '/root/AcademicRecord': ('./person', 'ANONYMIZE', [
        ('./studentId', 'EDUCATION', 'KEEP', None),
        ('./cumulativeGpa', 'EDUCATION', 'KEEP', None),
        ('./creditsEarned', 'EDUCATION', 'KEEP', None),
        ('./academicStanding', 'EDUCATION', 'KEEP', None),
        ('./transcripts', 'EDUCATION', 'KEEP', None),
        ('./admissionDocuments', 'EDUCATION', 'EMPTY', None),
    ]),
    '/root/Degree': ('./person', 'ANONYMIZE', [
        ('./degreeName', 'EDUCATION', 'KEEP', None),
        ('./conferredDate', 'EDUCATION', 'KEEP', None),
        ('./honors', 'EDUCATION', 'KEEP', None),
        ('./diploma', 'EDUCATION', 'KEEP', None),
        ('./certificates', 'EDUCATION', 'KEEP', None),
    ]),
    '/root/Credential': ('./person', 'ANONYMIZE', [
        ('./credentialNumber', 'ID_DOCUMENT', 'UNIQUE_TOKEN', None),
        ('./files', 'EDUCATION', 'EMPTY', None),
        ('./notes', 'EDUCATION', 'EMPTY', None),
        ('./aiCheck', 'EDUCATION', 'EMPTY', None),
    ]),
    '/root/Consent': ('./person', 'ANONYMIZE', [
        ('./note', 'IDENTITY', 'EMPTY', None),
        ('./signedForm', 'IDENTITY', 'KEEP', None),   # the proof of the person's decision
    ]),
    '/root/Employment': ('./person', 'ANONYMIZE', [
        ('./hrEmplId', 'PROFESSIONAL', 'UNIQUE_TOKEN', None),
        ('./jobTitle', 'PROFESSIONAL', 'KEEP', None),
        ('./annualSalary', 'FINANCIAL', 'EMPTY', None),
        ('./employmentDocuments', 'PROFESSIONAL', 'EMPTY', None),
    ]),
    '/root/Application': ('./applicant', 'ANONYMIZE', [
        ('./gpa', 'EDUCATION', 'EMPTY', None),
        ('./priorDegree', 'EDUCATION', 'EMPTY', None),
        ('./priorInstitution', 'EDUCATION', 'EMPTY', None),
        ('./publications', 'PROFESSIONAL', 'EMPTY', None),
        ('./orcid', 'ONLINE_ID', 'EMPTY', None),
        ('./knownAs', 'IDENTITY', 'EMPTY', None),
        ('./countryOfResidence', 'LOCATION', 'KEEP', None),
        ('./aiBrief', 'EDUCATION', 'EMPTY', None),
        ('./aiChecks', 'EDUCATION', 'EMPTY', None),
        ('./aiScoreExplanation', 'EDUCATION', 'EMPTY', None),
        ('./aiLetterDraft', 'EDUCATION', 'EMPTY', None),
        ('./decisionRationale', 'EDUCATION', 'EMPTY', None),
    ]),
    '/root/ComplianceAssignment': ('./person', 'ANONYMIZE', [
        ('./notes', 'PROFESSIONAL', 'EMPTY', None),
    ]),
    '/root/ComplianceTraining': ('./person', 'ANONYMIZE', [
        ('./evidence', 'PROFESSIONAL', 'EMPTY', None),
    ]),
}


def spec():
    return {'domain': DOMAIN_ROW, 'activity': DIRECTORY_ACTIVITY, 'purpose': DIRECTORY_PURPOSE,
            'tables': [{'tablePath': path, 'pathToSubject': to_person, 'onErasure': erasure,
                        'fields': [{'fieldPath': f, 'category': c, 'anonymizationRule': r, 'identifierRole': role} for f, c, r, role in specs]}
                       for path, (to_person, erasure, specs) in TABLES.items()]}


if '--spec-stdout' in sys.argv:   # tools/test.sh compares it with the packaged file
    print(json.dumps(spec(), ensure_ascii=False))
    sys.exit()
if '--spec' in sys.argv:
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'staging', 'config', 'privacy_domain.json')
    with open(target, 'w', encoding='utf-8') as out:
        json.dump(spec(), out, ensure_ascii=False, indent=1)
        out.write('\n')
    print('written', os.path.normpath(target))
    sys.exit()


def auth():
    user = os.environ.get('EBX_USER') or input('EBX login: ')
    password = os.environ.get('EBX_PASSWORD') or getpass.getpass('EBX password: ')
    return 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode()


AUTH = auth()


def call(method, path, body=None):
    if DRY and method != 'GET':
        print('DRY', method, path, json.dumps(body, ensure_ascii=False)[:200])
        return 200, {}
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), method=method,
                                     headers={'Authorization': AUTH, 'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            text = response.read().decode()
            return response.status, (json.loads(text) if text.strip().startswith(('{', '[')) else text)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def wrap(v):
    if isinstance(v, list):
        return {'content': [{'content': x} for x in v]}
    return {'content': v}


def find(table, predicate):
    code, out = call('GET', BASE + table + '?filter=' + urllib.parse.quote(predicate) + '&includeDetails=false&pageSize=5')
    if code != 200:
        sys.exit(f'{table}: HTTP {code} {out}')
    rows = out.get('rows', []) if isinstance(out, dict) else []
    return rows[0]['content'] if rows else None


def ensure(table, predicate, content):
    row = find(table, predicate)
    if row:
        return (row.get('id') or {}).get('content')
    code, out = call('POST', BASE + table + '?includeDetails=false', {'rows': [{'content': {k: wrap(v) for k, v in content.items() if v is not None}}]})
    if code not in (200, 201):
        sys.exit(f'{table}: HTTP {code} {out}')
    row = find(table, predicate)
    return (row.get('id') or {}).get('content') if row else 'new'


def prerequisites():
    code, meta = call('GET', BASE + 'RegisteredDomain?includeMeta=true&includeContent=false&pageSize=3')
    fields = {f['name'] for f in (meta.get('meta') or {}).get('fields', [])} if code == 200 and isinstance(meta, dict) else set()
    missing = [] if 'regulations' in fields else ['RegisteredDomain.regulations']
    for table, code_ in (('Regulation', 'FERPA'), ('Regulation', 'GLBA_SR'), ('PersonalDataCategory', 'EDUCATION'), ('DataSubjectCategory', 'STUDENT')):
        if not find(table, f"./code='{code_}'"):
            missing.append(f'{table} {code_}')
    if missing:
        sys.exit('ebx-privacy lacks ' + ', '.join(missing) + ': install the release with the US higher education regulations first.')


def main():
    prerequisites()
    content = {k: wrap(v) for k, v in DOMAIN_ROW.items()}
    if find('RegisteredDomain', f"./code='{DOMAIN}'"):
        code, out = call('PUT', BASE + f'RegisteredDomain/{DOMAIN}', {'content': content})
    else:
        code, out = call('POST', BASE + 'RegisteredDomain', {'rows': [{'content': content}]})
    if code not in (200, 201, 204):
        sys.exit(f'RegisteredDomain: HTTP {code} {out}')
    print('RegisteredDomain', DOMAIN, 'written')
    fields = 0
    for path, (to_person, erasure, specs) in TABLES.items():
        table_id = ensure('RegisteredTable', f"./domain='{DOMAIN}' and ./tablePath='{path}'",
                          {'domain': DOMAIN, 'tablePath': path, 'pathToSubject': to_person, 'historized': True, 'onErasure': erasure})
        for field, category, rule, role in specs:
            ensure('PersonalDataField', f"./registeredTable='{table_id}' and ./fieldPath='{field}'",
                   {'registeredTable': str(table_id), 'fieldPath': field, 'category': category, 'anonymizationRule': rule,
                    'identifierRole': role, 'status': 'VALIDATED'})
            fields += 1
    activity = ensure('ProcessingActivity', f"./domain='{DOMAIN}' and ./nameEn='{DIRECTORY_ACTIVITY['nameEn']}'", DIRECTORY_ACTIVITY)
    ensure('Purpose', f"./activity='{activity}' and ./labelEn='{DIRECTORY_PURPOSE['labelEn']}'", dict(DIRECTORY_PURPOSE, activity=str(activity)))
    print(f'{DOMAIN}: {len(TABLES)} tables, {fields} personal fields, directory information purpose registered')


if __name__ == '__main__':
    main()
