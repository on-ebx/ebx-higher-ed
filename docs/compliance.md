# Campus compliance and privacy

Higher Ed People 360 1.1.0 keeps the master data that campus safety, civil rights and emergency management depend on, and
hands its privacy obligations to the ebx-privacy module. Reference rows were checked on 2026-12-14 against the sources
named in `staging/compliance/reference.json`. They are a starting point for an institution's compliance office and its
counsel, not legal advice.

## Who owns what

| Regulation | Owner | Why |
|---|---|---|
| FERPA, GLBA Safeguards Rule, state breach laws (MA c. 93H, NH RSA 359-C, CO 6-1-716 and 24-73-103) | **ebx-privacy** | Privacy laws: rights and deadlines, regulators, breach notices. Higher Ed registers as a domain of ebx-privacy and inherits them. |
| Clery Act, Title IX | **Higher Ed**, with the privacy side in ebx-privacy | The roles, places and categories are campus master data. Retention of the records behind them goes through ebx-privacy (`RECORDKEEPING` holds). |
| FEMA NIMS | **Higher Ed** | No privacy dimension: who can take which incident command position, and their training. |

EBX governs the master data these obligations rest on: who holds which role, which places count, which law applies
where. Logging incidents, running cases and an emergency operations centre, and writing the Annual Security Report stay
in the institution's incident and case tools, which EBX can feed through ebx-connectors.

## The compliance tables

All in `HigherEdPeople360`, historized like the rest of the model, under **Campus compliance** in the three perspectives.

| Table | Holds |
|---|---|
| `ComplianceRegulation` | One register of the laws and standards: level (federal, state), area (campus safety, civil rights, emergency management, privacy), jurisdiction, source. A privacy law names the ebx-privacy regulation that governs it (`privacyRegulation`). |
| `CampusRegulation` | Which regulation applies to which campus: every campus gets the federal ones, a state law goes to the campuses of its state. |
| `CleryGeography` | Places counted in the Annual Security Report, per campus: campus, on-campus student housing, noncampus, public property (34 CFR 668.46(a)). |
| `CleryOffense` | The 22 offenses counted: criminal offenses, the four counted only as hate crimes, the three VAWA offenses, arrests and referrals, and hazing (Stop Campus Hazing Act, collected from 2025-01-01). |
| `HateCrimeBiasCategory` | The eight bias categories recorded for a hate crime. |
| `ComplianceRoleType` | Roles a regulation asks the institution to staff: campus security authority; Title IX Coordinator, investigator, decision-maker, informal resolution facilitator; incident command position holder. |
| `IncidentCommandPosition` | The eight Incident Command System positions: Incident Commander, the Command Staff, the General Staff section chiefs. |
| `ComplianceCourse` | Training courses: FEMA IS-100.c, IS-200.c, IS-700.b, IS-800.d, IS-363, ICS-300, ICS-400, and the institution's own Title IX and campus security authority trainings (yearly). |
| `ComplianceAssignment` | Who holds which role, on which campus, from when to when. A campus security authority carries its category (one of the four of 668.46(a), named rather than numbered); an incident command holder carries the position. |
| `ComplianceTraining` | Courses a person completed, with the date it expires. |

Each person's roles and trainings show on Person (`complianceAssignments`, `complianceTrainings`); each campus shows its
Clery geography and regulations. The sample data names fictional role holders on eight campuses and leaves two yearly
trainings lapsed, so the gaps can be shown.

`tools/compliance/model.py` is the model as data (the patch and the table settings); `tools/compliance/load.py` loads the
reference rows and the campus links into an instance installed from 1.0.0 (the 1.1.0 archive already carries them).

## Higher Ed as a domain of ebx-privacy

`tools/privacy_domain.py` describes the domain `HIGHER_ED_PEOPLE`; the installer applies the same description
(`staging/config/privacy_domain.json`) when ebx-privacy is on the server with the US higher education regulations, and
says why it skips otherwise.

- **Regulations of the domain:** FERPA and the GLBA Safeguards Rule apply to every person of the domain, whatever the
  residence (`RegisteredDomain.regulations`).
- **17 tables, 81 personal fields**, each with a category, an anonymization rule and, for the fields that identify a
  requester, an identifier role. The source copies (`SourceRecord`), case evidence, processing and lifecycle event texts,
  salaries and the compliance tables' notes are included.
- **Education records are kept on erasure:** academic records, degrees, diplomas and transcripts use `KEEP`; admission
  documents, application texts and AI drafts are emptied.
- **Residence:** `tools/privacy_sync.py` registers each golden person with ebx-privacy, with the residence of their primary
  home address: the state for US-CA, US-CO, US-MA and US-NH (the states ebx-privacy has a breach law for), otherwise the
  country. ebx-privacy then applies the state breach law of that residence.
- **FERPA directory opt-out:** the processing activity "Student directory information (FERPA)" and its purpose "Disclosure
  of directory information" are registered. `Person.ferpaDirectoryBlock` becomes a `REFUSED` decision on that purpose
  (the installer records the blocks already set; `privacy_sync.py` keeps later changes in step), so every system can ask
  ebx-privacy (`consent.check`). The flag stays on Person for the existing REST lookup.
- **Review comments** (`Review.comments`) are linked to the application, not to a person, and ebx-privacy registers a
  table through a single link to the person: they are kept with the application's admission record, which is anonymized.

## Record retention for Clery and Title IX

Clery supporting records are kept for three years after the Annual Security Report they support (34 CFR 668.24(e)), so up
to seven years after an incident. Title IX case records, appeals, informal resolutions and training materials are kept
seven years (34 CFR 106.45(b)(10)). The case tool that holds those records opens a hold in ebx-privacy for each person
involved, so an erasure request cannot remove what they rest on:

```json
{"jsonrpc": "2.0", "id": 1, "method": "legalHold.put",
 "params": {"domain": "HIGHER_ED_PEOPLE", "recordKey": "<Person.enterpriseGuid>", "reason": "RECORDKEEPING",
            "legalReference": "34 CFR 106.45(b)(10)", "durationMonths": 84, "appliesTo": "ORIGIN_DOMAIN"}}
```

posted to `/ebx-privacy/rest/v1/contract` by an account with the PrivacyIntake or PrivacyOffice role.

## Title IX rule in force

The 2024 rule was vacated nationwide (Tennessee v. Cardona, 2025-01-09) and the Department enforced the 2020 rule; its
final rule of 2026-09-29 removed the 2024 text and restored the 2020 regulations. The roles and the seven-year retention
above follow the 2020 regulations.

## What an institution adds

State campus-safety and emergency-management acts differ by state and are not loaded: an institution adds those that apply
to it in `ComplianceRegulation` and links them to its campuses. The same goes for its own courses and role types.
