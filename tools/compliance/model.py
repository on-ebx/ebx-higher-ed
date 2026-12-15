#!/usr/bin/env python3
"""Campus compliance tables of HigherEdPeople360, as data (docs/compliance.md).

  python3 tools/compliance/model.py > ops.json                          # apply_data_model_patch operations
  python3 tools/compliance/model.py --table-operations > table-ops.json   # then these, one execute_operation each

Additive only: new tables and the associations that show them on Person and Campus. No existing field changes.
Field spec: (name, type, label, description?, mandatory?). Types: pk_auto, pk_str(n), s(n), TEXT, INT, BOOL, DATE,
DECIMAL, URI, fk(T, n), enum(n, values), assoc(T, fk field).
"""
import json, sys

def pk_auto(): return ('pk_auto',)
def pk_str(n): return ('pk_str', n)
def s(n): return ('str', n)
def fk(t, n=40): return ('fk', t, n)
def enum(n, *values): return ('enum', n, values)
def assoc(t, fk_field): return ('assoc', t, fk_field)
TEXT, INT, BOOL, DATE, DECIMAL, URI = ('text',), ('int',), ('bool',), ('date',), ('decimal',), ('uri',)
M = True   # mandatory

LEVELS = ('FEDERAL', 'STATE')
AREAS = ('CAMPUS_SAFETY', 'CIVIL_RIGHTS', 'EMERGENCY_MANAGEMENT', 'PRIVACY')
GEOGRAPHY_TYPES = ('CAMPUS', 'ON_CAMPUS_STUDENT_HOUSING', 'NONCAMPUS', 'PUBLIC_PROPERTY')   # 34 CFR 668.46(a)
OFFENSE_GROUPS = ('CRIMINAL_OFFENSE', 'HATE_CRIME_ONLY', 'VAWA_OFFENSE', 'ARREST_OR_REFERRAL', 'HAZING')
# the four kinds of campus security authority of 34 CFR 668.46(a), named rather than numbered
CSA_CATEGORIES = ('CAMPUS_POLICE_OR_SECURITY', 'SECURITY_RESPONSIBILITY', 'DESIGNATED_REPORTING_OFFICIAL', 'SIGNIFICANT_RESPONSIBILITY')
STAFF_GROUPS = ('COMMAND', 'COMMAND_STAFF', 'GENERAL_STAFF')

# Labels of the enumeration values (en-US). The data-model tools cannot write them: they were entered in the DMA screen
# (field > Simple controls > Enumeration) and travel with the model in the core archive. Keep them in step.
ENUM_LABELS = {
    'FEDERAL': 'Federal', 'STATE': 'State', 'CAMPUS_SAFETY': 'Campus safety', 'CIVIL_RIGHTS': 'Civil rights',
    'EMERGENCY_MANAGEMENT': 'Emergency management', 'PRIVACY': 'Privacy', 'CAMPUS': 'Campus',
    'ON_CAMPUS_STUDENT_HOUSING': 'On-campus student housing', 'NONCAMPUS': 'Noncampus building or property',
    'PUBLIC_PROPERTY': 'Public property', 'INSTITUTION': 'The institution',
    'RECOGNIZED_STUDENT_ORGANIZATION': 'A recognized student organization', 'CRIMINAL_OFFENSE': 'Criminal offense',
    'HATE_CRIME_ONLY': 'Counted only as a hate crime', 'VAWA_OFFENSE': 'VAWA offense',
    'ARREST_OR_REFERRAL': 'Arrest or disciplinary referral', 'HAZING': 'Hazing',
    'CAMPUS_POLICE_OR_SECURITY': 'Campus police or security department',
    'SECURITY_RESPONSIBILITY': 'Has campus security responsibilities',
    'DESIGNATED_REPORTING_OFFICIAL': 'Designated to receive crime reports',
    'SIGNIFICANT_RESPONSIBILITY': 'Significant responsibility for students and campus activities',
    'COMMAND': 'Command', 'COMMAND_STAFF': 'Command Staff', 'GENERAL_STAFF': 'General Staff',
}

TABLES = [
    ('ComplianceRegulation', 'Regulations', 'The laws and standards the campuses answer to, one register', [
        ('code', pk_str(30), 'Code'),
        ('name', s(200), 'Name', None, M),
        ('level', enum(20, *LEVELS), 'Level', None, M),
        ('area', enum(30, *AREAS), 'Area', None, M),
        ('jurisdiction', s(60), 'Jurisdiction', 'United States, or the state (ISO 3166-2, e.g. US-MA).'),
        ('privacyRegulation', s(30), 'Regulation in ebx-privacy',
         'For a privacy law: the code of the regulation in ebx-privacy that governs it (requests, deadlines, breaches).'),
        ('sourceUrl', URI, 'Source'),
        ('notes', TEXT, 'Notes'),
        ('campuses', assoc('CampusRegulation', 'regulation'), 'Campuses'),
    ]),
    ('CampusRegulation', 'Campus regulations', 'Which regulation applies to which campus', [
        ('id', pk_auto(), 'Id'),
        ('campus', fk('Campus', 20), 'Campus', None, M),
        ('regulation', fk('ComplianceRegulation', 30), 'Regulation', None, M),
        ('appliesFrom', DATE, 'Applies from'),
        ('notes', s(500), 'Notes'),
    ]),
    ('CleryGeography', 'Clery geography', 'Places counted in the Annual Security Report (34 CFR 668.46(a))', [
        ('id', pk_auto(), 'Id'),
        ('campus', fk('Campus', 20), 'Campus', None, M),
        ('name', s(200), 'Name', None, M),
        ('geographyType', enum(30, *GEOGRAPHY_TYPES), 'Clery geography type', None, M),
        ('line1', s(200), 'Address'),
        ('city', s(100), 'City'),
        ('stateProvince', s(10), 'State (ISO 3166-2)'),
        ('postalCode', s(20), 'Postal code'),
        ('latitude', DECIMAL, 'Latitude'),
        ('longitude', DECIMAL, 'Longitude'),
        ('controlledBy', enum(40, 'INSTITUTION', 'RECOGNIZED_STUDENT_ORGANIZATION'), 'Owned or controlled by'),
        ('validFrom', DATE, 'Counted from'),
        ('validTo', DATE, 'Counted until'),
    ]),
    ('CleryOffense', 'Clery offenses', 'Offenses counted in the Annual Security Report (34 CFR 668.46(c))', [
        ('code', pk_str(40), 'Code'),
        ('name', s(200), 'Name', None, M),
        ('offenseGroup', enum(30, *OFFENSE_GROUPS), 'Group', None, M),
        ('citation', s(100), 'Citation'),
    ]),
    ('HateCrimeBiasCategory', 'Hate crime bias categories', 'Categories of bias recorded for a hate crime (34 CFR 668.46(c)(4))', [
        ('code', pk_str(30), 'Code'),
        ('name', s(100), 'Name', None, M),
    ]),
    ('ComplianceRoleType', 'Compliance roles', 'Roles a regulation asks the institution to staff', [
        ('code', pk_str(40), 'Code'),
        ('name', s(200), 'Name', None, M),
        ('regulation', fk('ComplianceRegulation', 30), 'Regulation', None, M),
        ('trainingRequired', BOOL, 'Training required'),
        ('description', TEXT, 'Description'),
    ]),
    ('IncidentCommandPosition', 'Incident command positions', 'Positions of the Incident Command System (FEMA NIMS)', [
        ('code', pk_str(40), 'Code'),
        ('name', s(100), 'Name', None, M),
        ('staffGroup', enum(20, *STAFF_GROUPS), 'Staff group', None, M),
    ]),
    ('ComplianceCourse', 'Compliance courses', 'Training courses a role can require', [
        ('code', pk_str(30), 'Code'),
        ('name', s(200), 'Name', None, M),
        ('provider', s(100), 'Provider'),
        ('validityMonths', INT, 'Valid for (months)', 'Empty when the course does not expire.'),
        ('sourceUrl', URI, 'Source'),
    ]),
    ('ComplianceAssignment', 'Compliance assignments', 'Who holds which compliance role, on which campus, and when', [
        ('id', pk_auto(), 'Id'),
        ('person', fk('Person', 64), 'Person', None, M),
        ('roleType', fk('ComplianceRoleType', 40), 'Role', None, M),
        ('campus', fk('Campus', 20), 'Campus'),
        ('csaCategory', enum(40, *CSA_CATEGORIES), 'Campus security authority category',
         'For the role CAMPUS_SECURITY_AUTHORITY: which of the four kinds of 34 CFR 668.46(a).'),
        ('incidentCommandPosition', fk('IncidentCommandPosition', 40), 'Incident command position',
         'For the role INCIDENT_COMMAND: the position the person can take.'),
        ('validFrom', DATE, 'From', None, M),
        ('validTo', DATE, 'Until'),
        ('notes', s(500), 'Notes'),
    ]),
    ('ComplianceTraining', 'Compliance trainings', 'Courses completed by a person', [
        ('id', pk_auto(), 'Id'),
        ('person', fk('Person', 64), 'Person', None, M),
        ('course', fk('ComplianceCourse', 30), 'Course', None, M),
        ('completedOn', DATE, 'Completed on', None, M),
        ('expiresOn', DATE, 'Expires on'),
        ('evidence', s(300), 'Evidence', 'Certificate number or link.'),
    ]),
]

# record label of each new table (what a foreign key to it shows)
LABELS = {
    'ComplianceRegulation': '${./name}', 'CampusRegulation': '${./campus} · ${./regulation}', 'CleryGeography': '${./name} (${./campus})',
    'CleryOffense': '${./name}', 'HateCrimeBiasCategory': '${./name}', 'ComplianceRoleType': '${./name}',
    'IncidentCommandPosition': '${./name}', 'ComplianceCourse': '${./code} ${./name}',
    'ComplianceAssignment': '${./person} · ${./roleType}', 'ComplianceTraining': '${./person} · ${./course} (${./completedOn})',
}

# associations added to existing tables
EXISTING = [
    ('Person', 'complianceAssignments', assoc('ComplianceAssignment', 'person'), 'Compliance roles'),
    ('Person', 'complianceTrainings', assoc('ComplianceTraining', 'person'), 'Compliance trainings'),
    ('Campus', 'cleryGeography', assoc('CleryGeography', 'campus'), 'Clery geography'),
    ('Campus', 'complianceRegulations', assoc('CampusRegulation', 'campus'), 'Regulations'),
]


def ops():
    out = []
    def op(name, **args): out.append({'op': name, 'arguments': args})
    def doc(path, label, description=None):
        op('set_element_documentation', element_path=path, label=label, description=description, locale='en-US')
    def prop(path, p, v): op('set_element_property', element_path=path, property=p, value=v)
    deferred = []
    for table, label, description, fields in TABLES:
        tpath = '/root/' + table
        op('create_table', table_path=tpath)
        doc(tpath, label, description)
        for f in fields:
            name, ftype, flabel = f[0], f[1], f[2]
            fdesc = f[3] if len(f) > 3 else None
            mandatory = len(f) > 4 and f[4]
            path = f'{tpath}/{name}'
            kind = ftype[0]
            if kind == 'assoc':
                deferred.append((path, ftype, flabel))
                continue
            if kind == 'pk_auto':
                op('create_field', field_path=path, field_type='int', is_primary_key=True)
                prop(path, 'autoIncrementStart', '1')
            elif kind == 'pk_str':
                op('create_field', field_path=path, field_type='string', is_primary_key=True)
                prop(path, 'maxLength', str(ftype[1]))
            elif kind in ('str', 'enum', 'fk'):
                op('create_field', field_path=path, field_type='string')
                prop(path, 'maxLength', str(ftype[2] if kind == 'fk' else ftype[1]))
                if kind == 'enum':
                    prop(path, 'enumeration', ','.join(ftype[2]))
                if kind == 'fk':
                    deferred.insert(0, (path, ftype, None))
            else:
                op('create_field', field_path=path, field_type={'text': 'text', 'int': 'int', 'bool': 'boolean', 'date': 'date',
                                                                 'decimal': 'decimal', 'uri': 'anyURI'}[kind])
                if kind in ('text', 'uri'):   # a historized table refuses unbounded strings
                    prop(path, 'maxLength', '2000' if kind == 'text' else '500')
            if mandatory:
                prop(path, 'minOccurs', '1')
                prop(path, 'mandatory', 'true')
            doc(path, flabel, fdesc)
    for table, name, ftype, flabel in EXISTING:
        deferred.append((f'/root/{table}/{name}', ftype, flabel))
    for path, ftype, flabel in [d for d in deferred if d[1][0] == 'fk']:
        op('add_foreign_key', field_path=path, target_table_path='/root/' + ftype[1])
    for path, ftype, flabel in [d for d in deferred if d[1][0] == 'assoc']:
        op('create_field', field_path=path, field_type='string')
        op('set_association', field_path=path, mode='tableRefInverse', fk_field_path=f'/root/{ftype[1]}/{ftype[2]}')
        doc(path, flabel)
    return out


def table_operations():
    """The table settings that apply_data_model_patch does not carry: execute_operation calls, run after the patch.
    Each new table gets its record label, the model's history profile (ebx-privacy erases history too) and the
    toolbars every other table of the model has."""
    out = []
    for table, *_ in TABLES:
        path = '/root/' + table
        out.append(('set_default_label', {'element_path': path, 'label': LABELS[table]}))
        out.append(('set_history_profile', {'element_path': path, 'history_profile': 'ebx-allBranches'}))
        out.append(('set_toolbars', {'element_path': path, 'locations': 'TABLE_VIEW_TOP', 'toolbar': 'HigherEdTableToolbar'}))
        out.append(('set_toolbars', {'element_path': path, 'locations': 'RECORD_VIEW_TOP', 'toolbar': 'HigherEdRecordToolbar'}))
    return out


if __name__ == '__main__':
    if '--table-operations' in sys.argv:
        json.dump([{'operation': o, 'arguments': a} for o, a in table_operations()], sys.stdout, ensure_ascii=False)
        sys.exit()
    o = ops()
    json.dump(o, sys.stdout, ensure_ascii=False)
    print(f'\n{len(o)} ops, {len(TABLES)} new tables', file=sys.stderr)
