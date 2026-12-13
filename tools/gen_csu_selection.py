"""Colorado State sample for the Selection Studio: 3 opportunities at Fort Collins, applicants
(new and already known to CSU), reviews and rubric scores, shaped on the UMass pools in
people360/studio/data.json. Fictional people only. Writes people360/studio/csu_selection.json
(rows as {content:{field:{content:value}}}, ready for POST {rows:[...]}?updateOrInsert=true)."""
import json, os, copy
STUDIO = os.path.expanduser('~/mnt/common/people360/studio')
src = json.load(open(os.path.join(STUDIO, 'data.json')))
V = lambda r, k: r['content'].get(k, {}).get('content')
def row(d): return {'content': {k: {'content': v} for k, v in d.items() if v is not None}}

DISC = ("AI tools help prepare this review: they summarise application materials, flag missing items and check reviewer forms "
        "for gaps. They do not score, rank, select or reject anyone. Every score and decision is made by faculty reviewers "
        "using the published rubric, and AI outputs are kept in the application file.")
OPPS = [
  # code, template opp, title, track, ou, program, cycle, seats, opens, deadline, rubric, chair, desc, stipend, fee
  ('UG-CSUFC-DS-F27', 'UG-AMH-CICS-F27', 'First-year admission · Data Science, Fall 2027', 'Undergraduate admission', 'CSU-FC-LA',
   'CSU-FC-BACH-3070', 'Fall 2027', 4, '2026-08-01', '2027-02-01', 'RUB-UG', 'CSU20000481',
   'Early-action pool for the BS in Data Science at Fort Collins.', None, 50, 6),
  ('RD-CSUFC-ATS-F27', 'RD-BOS-CS-F27', 'PhD Atmospheric Science, Fall 2027', 'Research degree', 'CSU-FC-ATS',
   'CSU-FC-DOC_RES-4004', 'Fall 2027', 2, '2026-09-01', '2026-12-15', 'RUB-RD', 'CSU20000555',
   'Funded PhD positions (graduate research assistantships) in the Department of Atmospheric Science.', 38000, 70, 5),
  ('FAC-CSUFC-ATS-27', 'FAC-AMH-CICS-27', 'Assistant Professor · Climate Dynamics (tenure track)', 'Faculty position', 'CSU-FC-ATS',
   None, '2026-27 search', 1, '2026-08-15', '2026-11-30', 'RUB-FAC', 'CSU20000518',
   'Tenure-track search in climate dynamics, finalist stage.', 98000, 0, 5),
]
NEW = {  # new fictional applicants (not yet known to CSU), per opportunity
 'UG-CSUFC-DS-F27': [('Wren','Castellano','Poudre High School'),('Mateo','Abeyta','Fort Collins High School'),
                     ('Juniper','Haskins','Grand Junction High School'),('Kai','Nakashima','Denver School of the Arts'),
                     ('Aaliyah','Romero','Pueblo West High School'),('Silas','Brandt','Loveland High School')],
 'RD-CSUFC-ATS-F27': [('Anika','Sørlie','University of Utah · MS Meteorology'),('Tomás','Quintero','Texas A&M · BS Atmospheric Sciences'),
                      ('Leah','Oyelaran','Penn State · BS Meteorology')],
 'FAC-CSUFC-ATS-27': [('Benedikt','Arnason','Postdoc, Max Planck Institute for Meteorology'),('Chiara','Valsecchi','Research scientist, NCAR'),
                      ('Rohan','Iyer','Postdoc, Scripps Institution of Oceanography')],
}
KNOWN = {  # people CSU already knows, applying again
 'RD-CSUFC-ATS-F27': [('CSU20000185','MS student in Atmospheric Science at Fort Collins (graduate research assistant)'),
                      ('CSU20000222','Graduate student at Fort Collins')],
 'FAC-CSUFC-ATS-27': [('CSU20000592','Postdoctoral researcher at Fort Collins since 2024'),
                      ('CSU20000666','Adjunct instructor at Pueblo')],
}
REVIEWERS = ['CSU20000481','CSU20000555','CSU20000518','CSU20000629','CSU20000703']

out = {'Person': [], 'Opportunity': [], 'Application': [], 'Review': [], 'ReviewScore': []}
tmpl_opp = {V(r,'opportunityCode'): r for r in src['Opportunity']}
apps_by_opp = {}
for r in src['Application']: apps_by_opp.setdefault(V(r,'opportunity'), []).append(r)
revs_by_app = {}
for r in src['Review']: revs_by_app.setdefault(V(r,'application'), []).append(r)
scores_by_rev = {}
for r in src['ReviewScore']: scores_by_rev.setdefault(V(r,'review'), []).append(r)
rmap = {}
guid = 20001001
for code, tcode, title, track, ou, prog, cycle, seats, opens, dl, rub, chair, desc, stipend, fee, n in OPPS:
    out['Opportunity'].append(row({'opportunityCode': code, 'title': title, 'track': track, 'campus': 'CSU-FC', 'orgUnit': ou,
        'program': prog, 'cycle': cycle, 'seats': seats, 'opensOn': opens, 'deadline': dl, 'rubric': rub, 'chair': chair,
        'status': 'In review', 'description': desc, 'aiDisclosure': DISC, 'stipendAmount': stipend, 'applicationFee': fee,
        'currency': 'USD', 'instructionLanguage': 'en'}))
    people = [('new', p) for p in NEW[code]] + [('known', k) for k in KNOWN.get(code, [])]
    tapps = apps_by_opp[tcode][:len(people)]
    short = code.split('-')[0]
    for i, (t, ((kind, p))) in enumerate(zip(tapps, people), 1):
        if kind == 'new':
            g = 'CSU%d' % guid; guid += 1
            first, last, inst = p
            out['Person'].append(row({'enterpriseGuid': g, 'legalFirstName': first, 'legalLastName': last,
                'primaryAffiliation': 'APPLICANT', 'primaryCampus': 'CSU-FC', 'lifecycleStage': 'Applicant', 'personStatus': 'Active'}))
            known, ident = None, 'Resolved: new to the university'
        else:
            g, known = p; inst = None; ident = 'Resolved: known to the university'
        a = copy.deepcopy(t['content'])
        aid = 'APP-CSU-%s-%03d' % (short, i)
        a['applicationId'] = {'content': aid}; a['applicant'] = {'content': g}; a['opportunity'] = {'content': code}
        if inst: a['priorInstitution'] = {'content': inst}
        if known: a['knownAs'] = {'content': known}
        a['identityStatus'] = {'content': ident}
        for k in ('decidedBy', 'orcid'): a.pop(k, None)
        out['Application'].append({'content': a})
        for j, rv in enumerate(revs_by_app.get(V(t,'applicationId'), []), 1):
            r = copy.deepcopy(rv['content']); rid = '%s-R%d' % (aid, j)
            r['reviewId'] = {'content': rid}; r['application'] = {'content': aid}
            old = V(rv, 'reviewer'); rmap.setdefault(old, REVIEWERS[len(rmap) % len(REVIEWERS)])
            r['reviewer'] = {'content': rmap[old]}
            out['Review'].append({'content': r})
            for s in scores_by_rev.get(V(rv,'reviewId'), []):
                c = copy.deepcopy(s['content']); sid = c['scoreId']['content']
                c['scoreId'] = {'content': rid + sid[len(V(rv,'reviewId')):]}; c['review'] = {'content': rid}
                out['ReviewScore'].append({'content': c})
json.dump(out, open(os.path.join(STUDIO, 'csu_selection.json'), 'w'), ensure_ascii=False)
print({k: len(v) for k, v in out.items()})
