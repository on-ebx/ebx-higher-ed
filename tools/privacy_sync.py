#!/usr/bin/env python3
"""Keeps ebx-privacy in step with the persons of Higher Ed People 360 (idempotent; run after tools/privacy_domain.py,
then whenever persons change, e.g. from a scheduled job).

  EBX_URL=http://localhost:8080 EBX_USER=admin EBX_PASSWORD=... tools/privacy_sync.py [--dry-run]

For every golden person (status not Merged), through the ebx-privacy contract (POST /ebx-privacy/rest/v1/contract):
- subject.register: domain HIGHER_ED_PEOPLE, record key = Person.enterpriseGuid, the residence (below), the person
  category from the primary affiliation and the language. ebx-privacy then applies the regulations of the residence
  and those of the domain (FERPA, GLBA Safeguards Rule).
- the FERPA directory opt-out: Person.ferpaDirectoryBlock true is recorded as a REFUSED decision on the purpose
  "Disclosure of directory information"; a block lifted later is recorded as GRANTED. Only changes are sent.
Residence: the primary valid home address of PersonAddress (else Person.homeAddress); a US address gives its state
when ebx-privacy has a breach law for it (US-CA, US-CO, US-MA, US-NH), otherwise the country.
"""
import base64, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import date

URL = os.environ.get('EBX_URL', 'http://localhost:8080').rstrip('/')
DRY = '--dry-run' in sys.argv
HE = '/ebx-dataservices/rest/data/v1/BHigherEdMastering/HigherEdPeople360/root/'
PRIVACY = '/ebx-dataservices/rest/data/v1/BPrivacy/Privacy/root/'
DOMAIN = 'HIGHER_ED_PEOPLE'
STATES = {'US-CA', 'US-CO', 'US-MA', 'US-NH'}
CATEGORY = {'UGRAD': 'STUDENT', 'GRAD': 'STUDENT', 'PROF_STUDENT': 'STUDENT', 'APPLICANT': 'APPLICANT', 'ALUM': 'ALUMNUS',
            'FACULTY': 'EMPLOYEE', 'STAFF': 'EMPLOYEE', 'ADJUNCT': 'EMPLOYEE', 'POSTDOC': 'EMPLOYEE'}
PURPOSE_EN = 'Disclosure of directory information'


def auth():
    user = os.environ.get('EBX_USER') or input('EBX login: ')
    password = os.environ.get('EBX_PASSWORD') or getpass.getpass('EBX password: ')
    return 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode()


AUTH = auth()


def call(method, path, body=None):
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), method=method,
                                     headers={'Authorization': AUTH, 'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            text = response.read().decode()
            return response.status, (json.loads(text) if text.strip() else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:600]


def rows(base, table):
    out, path = [], base + table + '?pageSize=10000&includeSelector=false&includeDetails=false'
    while path:
        code, page = call('GET', path)
        if code != 200:
            sys.exit(f'{table}: HTTP {code} {page}')
        out += [r['content'] for r in page.get('rows', [])]
        nxt = (page.get('pagination') or {}).get('nextPage')
        path = nxt[len(URL):] if nxt else None
    return out


def value(content, *path):
    node = content
    for p in path:
        node = (node or {}).get(p) or {}
        node = node.get('content') if isinstance(node, dict) else node
    return node if node not in ({}, '') else None


def contract(method, params):
    if DRY and method not in ('subject.resolve', 'consent.check'):
        return {'dry': True}
    code, answer = call('POST', '/ebx-privacy/rest/v1/contract', {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})
    if code != 200 or not isinstance(answer, dict) or 'error' in answer:
        raise RuntimeError(f'{method}: HTTP {code} {answer}')
    return answer.get('result')


def residence(person, homes):
    country, region = None, None
    if homes:
        best = sorted(homes, key=lambda a: (not value(a, 'isPrimary'), str(value(a, 'addressId'))))[0]
        country, region = value(best, 'country'), value(best, 'stateProvince')
    if not country:
        country, region = value(person, 'homeAddress', 'country'), value(person, 'homeAddress', 'state')
    if not country:
        return None
    if country == 'US' and region:
        region = region if region.startswith('US-') else 'US-' + region
        if region in STATES:
            return region
    return country


def main():
    purposes = [p for p in rows(PRIVACY, 'Purpose') if value(p, 'labelEn') == PURPOSE_EN]
    if not purposes:
        sys.exit('No directory information purpose: run tools/privacy_domain.py first.')
    purpose = str(value(purposes[0], 'id'))
    today = date.today().isoformat()
    homes = {}
    for a in rows(HE, 'PersonAddress'):
        valid_to = value(a, 'validTo')
        if value(a, 'addressType') == 'Home' and value(a, 'country') and (not valid_to or valid_to >= today):
            homes.setdefault(value(a, 'person'), []).append(a)
    registered = created = consents = 0
    for person in rows(HE, 'Person'):
        if value(person, 'personStatus') == 'Merged':
            continue
        key = value(person, 'enterpriseGuid')
        params = {'domain': DOMAIN, 'recordKey': key}
        country = residence(person, homes.get(key))
        if country:
            params['residenceCountry'] = country
        category = CATEGORY.get(value(person, 'primaryAffiliation') or '')
        if category:
            params['category'] = category
        language = value(person, 'preferredLanguage')
        if language:
            params['language'] = str(language)[:2].lower()
        answer = contract('subject.register', params)
        registered += 1
        created += bool((answer or {}).get('created'))
        blocked = value(person, 'ferpaDirectoryBlock') is True
        subject = {'domain': DOMAIN, 'recordKey': key}
        if DRY and not contract('subject.resolve', subject):
            continue
        check = ((contract('consent.check', dict(subject, purpose=purpose)) or {}).get('results') or [{}])[0]
        refused = check.get('reason') in ('CONSENT_REFUSED', 'CONSENT_WITHDRAWN')
        if blocked != refused and not str(check.get('reason', '')).startswith('PERSON_'):   # an erased or restricted person is left alone
            contract('consent.record', dict(subject, purpose=purpose, status='REFUSED' if blocked else 'GRANTED',
                                            channel='Higher Ed People 360', proof='Person.ferpaDirectoryBlock'))
            consents += 1
    print(f'{registered} persons registered ({created} new), {consents} directory decisions recorded' + (' (dry run)' if DRY else ''))


if __name__ == '__main__':
    main()
