"""Higher Ed operations home pages for the Layout Designer: 3 views x 3 scopes, from one template."""
import json
DS, SET = 'HigherEdMastering', 'HigherEdPeople360'
CSU = "starts-with({f},'CSU')"
SCOPES = {
    'UMASS': ('University of Massachusetts', lambda f: "not(" + CSU.format(f=f) + ")", 'HigherEdPeople360'),
    'CSU':   ('Colorado State University', lambda f: CSU.format(f=f), 'HigherEdPeople360CSU'),
    'ALL':   ('All universities', lambda f: '', 'HigherEdPeople360All'),
}
WEEK = "not(date-less-than(./receivedAt, '{now-7d}'))"
PREV = "date-less-than(./receivedAt, '{now-7d}') and not(date-less-than(./receivedAt, '{now-14d}'))"
D28 = "not(date-less-than(./receivedAt, '{now-28d}'))"
AUTO = "(./outcome = 'Auto-matched' or ./outcome = 'New identity')"
DONE = "./outcome != 'Pending'"  # a share counts decided records only (pending ones are not yet matched or created)
OPEN = "./status != 'Resolved' and ./status != 'Closed'"
L = lambda en: {'en-US': en}
def AND(*p): p = [x for x in p if x]; return ' and '.join('(' + x + ')' if ' or ' in x else x for x in p)
def src(table, pred=''): return dict(ds=DS, dataset=SET, table='/root/' + table, pred=pred)
def fig(label, sub, table, pred, **kw):
    d = dict(kind='ebx', count=True, value='', tone='accent', label=L(label), sub=L(sub), **src(table, pred)); d.update(kw); return d

def page(view, scope):
    name, sc, persp = SCOPES[scope]
    sr, rc, pub, ev, camp = sc('./campus'), sc('./owningCampus'), sc('./person'), sc('./campus'), sc('./code')
    B, rows = {}, []
    def row(*cols, ratio=None):
        ids = []
        for c in cols:
            bid = 'b%d' % (len(B) + 1); B[bid] = c; ids.append([bid])
        rows.append(dict(id='r%d' % (len(rows) + 1), cols=len(ids), ratio=ratio or '1' * len(ids), al='stretch', c=ids))
    title = {'lead': 'Leadership overview', 'stew': 'Steward desk', 'intg': 'Integration health'}[view]
    row(dict(type='heading', frame='none', ey=L(name + ' · {date}'), text=L(title), sub=L({
        'lead': 'How identity mastering is doing this week, against last week and the last 12 weeks.',
        'stew': 'What is waiting for a steward, how old it is and who holds it.',
        'intg': 'What each source system sends, how much EBX matches on its own, and what each downstream system accepts.'}[view]), level='2'))
    if view == 'lead':
        row(dict(type='facts', frame='none', items=[
            fig('Records received', 'last 7 days', 'SourceRecord', AND(sr, WEEK), prevPred=AND(sr, PREV), better='up'),
            fig('Handled automatically', 'matched or created with no steward', 'SourceRecord', AND(sr, WEEK, AUTO), percentOf=AND(sr, WEEK, DONE),
                prevPred=AND(sr, PREV, AUTO), prevPercentOf=AND(sr, PREV, DONE), good='70', warn='60', better='up'),
            fig('Open cases', 'waiting for a steward', 'ReconciliationCase', AND(rc, OPEN), good='5', warn='10', better='down'),
            fig('Past the deadline', 'open cases older than allowed', 'ReconciliationCase', AND(rc, OPEN, "date-less-than(./dueAt, '{now}')"), good='0', warn='3', better='down'),
            fig('Failed deliveries', 'a downstream system refused', 'Publication', AND(pub, "./status = 'Failed'"), good='0', warn='2', better='down')]))
        row(dict(type='chart', frame='panel', title=L('Records received per week'), by='week', field='./receivedAt', weeks=12, **src('SourceRecord', sr)),
            dict(type='chart', frame='panel', title=L('Handled automatically, per week'), by='week', field='./receivedAt', weeks=12, sharePred=AUTO, **src('SourceRecord', AND(sr, DONE))))
        row(dict(type='map', frame='panel', title=L('Records received this week, by campus'), lat='./latitude', lng='./longitude', sub='./city', max=50, h=340,
                 cTable='/root/SourceRecord', cField='./campus', cPred=AND(sr, WEEK), **src('Campus', camp)),
            dict(type='chart', frame='panel', title=L('Cases resolved per week'), by='week', field='./resolvedAt', weeks=12, **src('ReconciliationCase', AND(rc, "./status = 'Resolved'"))),
            ratio='11')
        row(dict(type='quality', frame='panel', title=L('Golden record completeness'), cfields=['./netId', './personalEmail', './mobilePhone', './homeAddress/line1', './citizenshipCountry', './preferredLanguage', './countryOfBirth'],
                 group='./primaryCampus', chart='bars', validation=False, good=90, warn=70, **src('Person', AND(sc('./primaryCampus'), './Linked_Field_State = 1'))))
    if view == 'stew':
        row(dict(type='facts', frame='none', items=[
            fig('Open cases', 'waiting for a steward', 'ReconciliationCase', AND(rc, OPEN), good='5', warn='10', better='down'),
            fig('Past the deadline', 'older than allowed for their reason', 'ReconciliationCase', AND(rc, OPEN, "date-less-than(./dueAt, '{now}')"), good='0', warn='3', better='down'),
            fig('Waiting over 3 days', 'opened more than 72 hours ago', 'ReconciliationCase', AND(rc, OPEN, "date-less-than(./openedAt, '{now-3d}')"), good='0', warn='2', better='down'),
            fig('Resolved this week', 'cases closed in the last 7 days', 'ReconciliationCase', AND(rc, "./status = 'Resolved'", "not(date-less-than(./resolvedAt, '{now-7d}'))"),
                prevPred=AND(rc, "./status = 'Resolved'", "date-less-than(./resolvedAt, '{now-7d}')", "not(date-less-than(./resolvedAt, '{now-14d}'))"), better='up')]))
        row(dict(type='tasks', frame='panel', title=L('My tasks'), show='all', pubs=['HigherEd360ResolveCase'], sort='oldest', max=6, summary=True),
            dict(type='chart', frame='panel', title=L('Open cases per steward'), by='value', field='./assignedTo', chart='bars', groups=8, **src('ReconciliationCase', AND(rc, OPEN))),
            ratio='11')
        row(dict(type='chart', frame='panel', title=L('Cases opened per day'), by='day', field='./openedAt', days=30, **src('ReconciliationCase', rc)),
            dict(type='chart', frame='panel', title=L('Cases resolved per day'), by='day', field='./resolvedAt', days=30, **src('ReconciliationCase', AND(rc, "./status = 'Resolved'"))))
        row(dict(type='records', frame='panel', title=L('Open cases, oldest deadline first'), cols=['./caseType', './owningCampus', './priority', './assignedTo', './dueAt'],
                 sort='./dueAt', desc=False, max=10, style='table', showTotal=True, more=True, rowLink=True, **src('ReconciliationCase', AND(rc, OPEN))),
            dict(type='suspects', frame='none', label=L('Duplicate suspects to decide'), tone='warn', ds=DS, dataset=SET, table='/root/Person'),
            ratio='31')
    if view == 'intg':
        row(dict(type='facts', frame='none', items=[
            fig('Records received', 'last 7 days', 'SourceRecord', AND(sr, WEEK), prevPred=AND(sr, PREV), better='up'),
            fig('Matched automatically', 'last 7 days', 'SourceRecord', AND(sr, WEEK, AUTO), percentOf=AND(sr, WEEK, DONE), prevPred=AND(sr, PREV, AUTO), prevPercentOf=AND(sr, PREV, DONE),
                good='70', warn='60', better='up'),
            fig('Delivered', 'acknowledged by downstream systems, last 7 days', 'Publication', AND(pub, "./status = 'Acknowledged'", "not(date-less-than(./sentAt, '{now-7d}'))"),
                percentOf=AND(pub, "not(date-less-than(./sentAt, '{now-7d}'))"), good='98', warn='95', better='up'),
            fig('Failed deliveries', 'waiting for a fix', 'Publication', AND(pub, "./status = 'Failed'"), good='0', warn='2', better='down')]))
        row(dict(type='chart', frame='panel', title=L('Records per source system, last 7 days'), by='value', field='./sourceSystem', chart='bars', groups=10, **src('SourceRecord', AND(sr, WEEK))),
            dict(type='chart', frame='panel', title=L('Matched automatically per source system, last 4 weeks'), by='value', field='./sourceSystem', chart='bars', groups=10, sharePred=AUTO, **src('SourceRecord', AND(sr, D28, DONE))))
        row(dict(type='chart', frame='panel', title=L('Delivered per downstream system, last 4 weeks'), by='value', field='./downstreamSystem', chart='bars', groups=6,
                 sharePred="./status = 'Acknowledged'", **src('Publication', AND(pub, "not(date-less-than(./sentAt, '{now-28d}'))"))),
            dict(type='records', frame='panel', title=L('Failed deliveries'), cols=['./person', './downstreamSystem', './errorMessage', './sentAt'], sort='./sentAt', desc=True,
                 max=8, style='table', showTotal=True, more=True, rowLink=True, **src('Publication', AND(pub, "./status = 'Failed'"))))
        row(dict(type='records', frame='panel', title=L('Latest processing steps'), cols=['./stage', './actor', './outcome', './detail', './occurredAt'], sort='./occurredAt', desc=True,
                 max=10, style='table', showTotal=False, more=True, rowLink=True, **src('ProcessingEvent', ev)))
    return dict(v=1, personal=True, settings=dict(maxW='full', gap='16', bg='#F8F6FA'), rows=rows, blocks=B), title, name, persp

out = {}
for scope in SCOPES:
    for view in ('lead', 'stew', 'intg'):
        p, title, name, persp = page(view, scope)
        code = 'HE-%s-%s' % (scope, view.upper())
        out[code] = dict(page=p, label='%s · %s' % (title, name), persp=persp, view=view)
import os
repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [dict(code=k, label=v['label'], isDefault=False, editors='administrator', page=v['page']) for k, v in out.items()]
json.dump({'table': 'HomePage', 'rows': rows}, open(os.path.join(repo, 'staging', 'config', 'homepages.json'), 'w'), indent=1, ensure_ascii=False)
print({k: (v['label'], len(v['page']['blocks'])) for k, v in out.items()})
