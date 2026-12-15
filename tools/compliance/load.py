#!/usr/bin/env python3
"""Loads the campus compliance reference rows (staging/compliance/reference.json) into HigherEdPeople360, and links each
campus to the regulations that apply to it. Idempotent: a row whose natural key exists is left as it is.

  EBX_URL=http://localhost:8080 EBX_USER=admin EBX_PASSWORD=... tools/compliance/load.py [--sample] [--dry-run]

Campus regulations: every campus gets the federal regulations; a state regulation goes to the campuses of its state
(Campus.stateProvince). --sample also loads staging/compliance/sample.json (fictional role holders, trainings and Clery
geography for the demo people). The 1.1.0 archive already carries these rows; this tool is for an instance installed
from 1.0.0, or after the reference rows change.
"""
import base64, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
URL = os.environ.get('EBX_URL', 'http://localhost:8080').rstrip('/')
BASE = '/ebx-dataservices/rest/data/v1/BHigherEdMastering/HigherEdPeople360/root/'
DRY = '--dry-run' in sys.argv
KEYS = {   # natural key of each table, in load order (a referenced row before the rows that point at it)
    'ComplianceRegulation': ['code'], 'CleryOffense': ['code'], 'HateCrimeBiasCategory': ['code'], 'ComplianceRoleType': ['code'],
    'IncidentCommandPosition': ['code'], 'ComplianceCourse': ['code'], 'CampusRegulation': ['campus', 'regulation'],
    'CleryGeography': ['campus', 'name'], 'ComplianceAssignment': ['person', 'roleType', 'campus', 'incidentCommandPosition'],
    'ComplianceTraining': ['person', 'course', 'completedOn'],
}


def auth():
    user = os.environ.get('EBX_USER') or input('EBX login: ')
    password = os.environ.get('EBX_PASSWORD') or getpass.getpass('EBX password: ')
    return 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode()


AUTH = None if DRY else auth()


def call(method, path, body=None):
    request = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), method=method)
    request.add_header('Authorization', AUTH)
    request.add_header('Accept', 'application/json')
    if body is not None:
        request.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            text = response.read().decode()
            return response.status, (json.loads(text) if text.strip() else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:600]


def rows(table):
    out, path = [], BASE + table + '?pageSize=10000&includeSelector=false&includeDetails=false'
    while path:
        code, page = call('GET', path)
        if code != 200:
            sys.exit(f'{table}: HTTP {code} {page} (is the 1.1.0 model published?)')
        out += [r['content'] for r in page.get('rows', [])]
        nxt = (page.get('pagination') or {}).get('nextPage')
        path = nxt[len(URL):] if nxt else None
    return out


def value(content, field):
    v = (content.get(field) or {}).get('content')
    return None if v is None else str(v)


def key(record, fields):
    return tuple(None if record.get(f) is None else str(record[f]) for f in fields)


def load(table, records):
    fields = KEYS[table]
    have = set() if DRY else {tuple(value(c, f) for f in fields) for c in rows(table)}
    todo = [r for r in records if key(r, fields) not in have]
    if DRY:
        print(f'{table}: {len(todo)} rows'); return
    if not todo:
        print(f'{table}: nothing to insert'); return
    body = {'rows': [{'content': {k: {'content': v} for k, v in r.items() if v is not None}} for r in todo]}
    code, answer = call('POST', BASE + table + '?includeDetails=false', body)
    if code not in (200, 201):
        sys.exit(f'{table}: HTTP {code} {answer}')
    print(f'{table}: {len(todo)} inserted')


def campus_regulations(regulations):
    campuses = [] if DRY else [(value(c, 'code'), value(c, 'stateProvince')) for c in rows('Campus')]
    out = []
    for campus, state in campuses:
        for r in regulations:
            if r['level'] == 'FEDERAL' or r.get('jurisdiction') == state:
                out.append({'campus': campus, 'regulation': r['code']})
    return out


def main():
    reference = json.load(open(os.path.join(ROOT, 'staging', 'compliance', 'reference.json')))
    for table in ('ComplianceRegulation', 'CleryOffense', 'HateCrimeBiasCategory', 'ComplianceRoleType', 'IncidentCommandPosition',
                  'ComplianceCourse'):
        load(table, reference[table])
    load('CampusRegulation', campus_regulations(reference['ComplianceRegulation']))
    if '--sample' in sys.argv:
        sample = json.load(open(os.path.join(ROOT, 'staging', 'compliance', 'sample.json')))
        for table in ('CleryGeography', 'ComplianceAssignment', 'ComplianceTraining'):
            load(table, sample[table])


if __name__ == '__main__':
    main()
