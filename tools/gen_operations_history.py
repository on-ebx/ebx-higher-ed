"""12 weeks of sample identity operations for UMass and Colorado State (fictional people).
Dates are relative to the run date: weeks 1..11 before today (the current week already has its own sample records).
Rerun with a later date to move the history forward. IDs start with H<yyww> so a rerun adds a new history."""
import json, random, datetime as dt, sys
TODAY = dt.datetime.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.datetime.now().replace(microsecond=0)
# CURRENT=1: only the last 7 days (week 0), with its own ids, scaled by SCALE (the current week's open cases stay open)
CURRENT = len(sys.argv) > 2 and sys.argv[2] == 'current'
P = 'C' if CURRENT else 'H'
random.seed(42)
UM_PEOPLE = """UM10000174|AMH|S UM10000211|AMH|SE UM10000248|AMH|E UM10000285|CHAN|S UM10000322|AMH|S UM10000359|LAW|S UM10000396|UMP|E UM10000470|LOW|S UM10000507|DAR|E UM10000544|BOS|S UM10000581|AMH|S UM10000618|BOS|SE UM10000655|DAR|S UM10000692|LOW|AE UM10000729|AMH|E UM10000766|CHAN|A UM10000803|BOS|SE UM10000840|LOW|E UM10000877|AMH|S UM10000914|DAR|A UM10000951|AMH|S UM10000988|BOS|SE UM10001025|DAR|S UM10001062|LOW|E UM10001099|AMH|E UM10001136|CHAN|A UM10001173|BOS|SE UM10001210|LOW|E UM10001247|AMH|S UM10001284|DAR|A UM10001321|AMH|S UM10001358|BOS|SE UM10001395|DAR|S UM10001432|LOW|E UM10001469|AMH|AE UM10001506|CHAN|A UM10001543|BOS|SE UM10001580|LOW|AE UM10001617|AMH|S UM10001654|DAR|A UM10001691|AMH|S UM10001728|BOS|SE UM10001765|DAR|S UM10001802|LOW|AE UM10001839|AMH|E UM10001876|CHAN|A UM10001913|BOS|SE UM10001950|LOW|E UM10001987|AMH|S""".split()
CSU_PEOPLE = """CSU20000037|CSU-FC|S CSU20000074|CSU-FC|S CSU20000111|CSU-FC|S CSU20000148|CSU-FC|S CSU20000185|CSU-FC|S CSU20000222|CSU-FC|S CSU20000259|CSU-PUE|S CSU20000296|CSU-PUE|S CSU20000333|CSU-PUE|S CSU20000370|CSU-GLB|S CSU20000407|CSU-GLB|S CSU20000444|CSU-GLB|S CSU20000481|CSU-FC|E CSU20000518|CSU-FC|E CSU20000555|CSU-FC|E CSU20000592|CSU-FC|E CSU20000629|CSU-PUE|E CSU20000666|CSU-PUE|E CSU20000703|CSU-FC|E CSU20000740|CSU-FC|E CSU20000777|CSU-SPUR|E CSU20000814|CSUS-SO|E CSU20000851|CSU-PUE|E CSU20000888|CSU-FC|SE""".split()
FIRST = "Ava Liam Maya Noah Zara Eli Ines Omar Lena Theo Nadia Ravi Clara Yusuf Iris Mateo Hana Kofi Elsa Arlo Nina Sami Lucia Dev Mira Joel Talia Ezra Rina Bo".split()
LAST = "Park Quinn Sato Alvarez Brennan Osei Haug Lindgren Moretti Tan Novak Ibarra Kaur Duval Ferro Yildiz Abbott Castillo Dube Hale Ito Kerr Lowe Marsh Nunez Ortiz Pike Rhee Soto Vance".split()
UMSYS = {'AMH': 'SPIRE', 'BOS': 'BDL_STUDENT', 'DAR': 'BDL_STUDENT', 'LOW': 'BDL_STUDENT', 'CHAN': 'CHAN_STUDENT', 'LAW': 'BDL_STUDENT', 'UMP': 'HR_DIRECT'}
STEW = {'AMH': 'amherst.steward', 'BOS': 'boston.steward', 'DAR': 'dartmouth.steward', 'LOW': 'lowell.steward', 'CHAN': 'chan.steward', 'LAW': 'boston.steward', 'UMP': 'presoffice.steward',
        'CSU-FC': 'ftcollins.steward', 'CSU-PUE': 'pueblo.steward', 'CSU-GLB': 'global.steward', 'CSU-SPUR': 'spur.steward', 'CSUS-SO': 'csusystem.steward'}
def system(uni, campus, kind):
    if uni == 'CSU':
        return 'CSU_HR' if kind == 'E' else ('CSUG_SIS' if campus == 'CSU-GLB' else 'CSU_SIS')
    if kind in ('E', 'AE'): return random.choice(['HR_DIRECT', 'HR_DIRECT', 'PAGEUP'])
    if kind == 'A': return 'ADVANCE'
    if kind == 'SE': return random.choice([UMSYS[campus], 'HR_DIRECT'])
    return random.choice([UMSYS[campus], UMSYS[campus], UMSYS[campus], 'SALESFORCE'])
HINT = {'S': ['UGRAD', 'UGRAD', 'GRAD'], 'SE': ['STUDENT_EMP'], 'E': ['STAFF', 'STAFF', 'FACULTY'], 'AE': ['STAFF', 'ALUM'], 'A': ['ALUM']}
T = lambda d: d.strftime('%Y-%m-%dT%H:%M:%S')
SR, CASES, EV, PUB = [], [], [], []
cnt = {'ev': 0, 'pub': 0, 'case': 0}
def ev(t, sid, guid, case, stage, atype, actor, out, campus, detail):
    cnt['ev'] += 1; i = 'EV-%s%05d' % (P, cnt['ev'])
    EV.append(dict(eventId=i, occurredAt=T(t), sourceRecord=sid, person=guid, reconciliationCase=case, stage=stage, actorType=atype, actor=actor, outcome=out, campus=campus, detail=detail)); return i
def gen(uni, people, base, auto0, auto1):
    for w in ([0] if CURRENT else range(11, 0, -1)):    # 11 weeks ago ... last week, or the current week
        prog = (11 - w) / 10.0                       # 0 → 1: the automatic rate improves over the period
        auto = auto0 + (auto1 - auto0) * prog
        n = int(base * (0.85 + 0.3 * random.random()) * (1.25 if w in (2, 3) else 1))   # a peak (term start)
        if CURRENT: n = int(n * SCALE[uni])
        for k in range(n):
            g, campus, kind = random.choice(people).split('|')
            t = TODAY - dt.timedelta(days=7 * w + random.random() * 7, hours=random.random() * 10)
            if CURRENT and t > TODAY - dt.timedelta(hours=3): t = TODAY - dt.timedelta(hours=3 + random.random() * 20)
            t = t.replace(hour=random.choice([6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 18, 22]), minute=random.randint(0, 59), second=0)
            sysc = system(uni, campus, kind)
            sid = '%s|%s%s%02d%03d' % (sysc, P, uni[0], w, k)
            f, l = random.choice(FIRST), random.choice(LAST)
            r = random.random()
            outcome = 'Auto-matched' if r < auto - 0.06 else ('New identity' if r < auto else ('Validation failed' if r < auto + 0.06 else 'Potential match'))
            rec = dict(sourceRecordId=sid, sourceSystem=sysc, campus=campus, localId=sid.split('|')[1], receivedAt=T(t), firstName=f, lastName=l,
                       affiliationHint=random.choice(HINT[kind]), outcome=outcome)
            ev(t, sid, None, None, 'Received', 'Integration', 'Boomi', 'Success', campus, 'Sample history: received from ' + sysc)
            t1 = t + dt.timedelta(minutes=1)
            case = None
            if outcome == 'Validation failed':
                ev(t1, sid, None, None, 'Failed', 'System', 'EBX validation', 'Failure', campus, 'A required field is missing')
            else:
                ev(t1, sid, None, None, 'Validated', 'System', 'EBX validation', 'Success', campus, 'Required fields present')
            t2 = t + dt.timedelta(minutes=3)
            if outcome in ('Potential match', 'Validation failed'):
                cnt['case'] += 1; cid = 'RC-%s%04d' % (P, cnt['case']); case = cid
                hours = {'Potential match': 24, 'Validation failed': 72}[outcome]
                tier = 'Enterprise' if random.random() < 0.15 else 'Campus'
                who = 'enterprise.steward' if tier == 'Enterprise' else STEW[campus]
                ttr = random.lognormvariate(2.6 - 0.5 * prog, 0.8) * (2.5 if CURRENT else 1)        # hours to resolve: falls as the team settles in
                resolved = t2 + dt.timedelta(hours=ttr)
                c = dict(caseId=cid, sourceRecord=sid, caseType='Potential duplicate' if outcome == 'Potential match' else 'Missing required data',
                         reasonCode=random.choice(['M01', 'M01', 'M03']) if outcome == 'Potential match' else 'Q01',
                         priority=random.choice(['Low', 'Medium', 'Medium', 'High']), owningCampus=campus, tier=tier, assignedTo=who,
                         openedAt=T(t2), dueAt=T(t2 + dt.timedelta(hours=hours)), matchScore=random.randint(72, 89) if outcome == 'Potential match' else None,
                         candidatePerson=g if outcome == 'Potential match' else None, evidence='Sample history')
                ev(t2, sid, None, cid, 'Exception raised', 'System', 'EBX match and merge', 'Warning', campus, 'Sent to a steward')
                ev(t2 + dt.timedelta(minutes=30), sid, None, cid, 'Assigned', 'Steward', who, 'Info', campus, 'Taken by ' + who)
                if resolved < TODAY - dt.timedelta(hours=2):
                    c.update(status='Resolved', resolvedAt=T(resolved), resolution=random.choice(['Linked to existing', 'Linked to existing', 'Merged', 'Kept separate']), resolvedPerson=g)
                    ev(resolved, sid, g, cid, 'Resolved', 'Steward', who, 'Success', campus, 'Resolved by ' + who)
                    rec.update(stage='Published', person=g)
                    t3 = resolved
                else:
                    c.update(status=random.choice(['Assigned', 'Assigned', 'Open'])); rec.update(stage='Exception'); t3 = None
                    if c['status'] == 'Open': c['assignedTo'] = None
                CASES.append(c)
            else:
                rec.update(stage='Published', person=g, matchScore=100 if outcome == 'Auto-matched' else None, matchedRule='R1 Same source key' if outcome == 'Auto-matched' else None)
                ev(t2, sid, g, None, 'Matched', 'System', 'EBX match and merge', 'Success', campus, 'Matched to ' + g if outcome == 'Auto-matched' else 'New identity ' + g)
                t3 = t2
            if t3:
                ev(t3 + dt.timedelta(minutes=1), sid, g, None, 'Mastered', 'System', 'EBX', 'Success', campus, 'Golden record updated')
                e = ev(t3 + dt.timedelta(minutes=2), sid, g, None, 'Published', 'Integration', 'Boomi', 'Success', campus, 'Sent to downstream systems')
                cnt['pub'] += 1
                down = random.choice(['ORACLE_IAM', 'ORACLE_IAM', 'ORACLE_IAM', 'CAMPUS_DIR'])
                failed = random.random() < (0.06 - 0.03 * prog)
                ok_at = t3 + dt.timedelta(minutes=4)
                p = dict(publicationId='PUB-%s%05d' % (P, cnt['pub']), person=g, downstreamSystem=down, changeType=random.choice(['Update', 'Update', 'Create']), sentAt=T(t3 + dt.timedelta(minutes=2)), triggeringEvent=e)
                if failed and w <= 1:
                    p.update(status='Failed', attempts=3, errorMessage=random.choice(['IAM-409: NetID already assigned to another identity', 'Directory feed timeout after 3 attempts']))
                    ev(ok_at, sid, g, None, 'Failed', 'Integration', down, 'Failure', campus, p['errorMessage'])
                else:
                    p.update(status='Acknowledged', attempts=2 if failed else 1, acknowledgedAt=T(ok_at + dt.timedelta(minutes=30 if failed else 0)))
                    ev(ok_at, sid, g, None, 'Acknowledged', 'Integration', down, 'Success', campus, 'Acknowledged by ' + down)
                PUB.append(p)
                rec.update(lastEventAt=T(ok_at))
            else:
                rec.update(lastEventAt=T(t2 + dt.timedelta(minutes=30)), nextAction='Campus steward decision', waitingOn=c['assignedTo'])
            SR.append(rec)
SCALE = {'UMASS': 0.85, 'CSU': 0.25}
gen('UMASS', UM_PEOPLE, 48, 0.58, 0.74)
gen('CSU', CSU_PEOPLE, 22, 0.60, 0.71)
def rows(table, lst): return [dict(table=table, content={k: {'content': v} for k, v in r.items() if v is not None}) for r in lst]
out = rows('SourceRecord', SR) + rows('ReconciliationCase', CASES) + rows('ProcessingEvent', EV) + rows('Publication', PUB)
json.dump(out, open('current.json' if CURRENT else 'history.json', 'w'))
print(TODAY, len(SR), len(CASES), len(EV), len(PUB), sum(1 for c in CASES if c['status'] != 'Resolved'))
