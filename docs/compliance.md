# Campus compliance and privacy: Higher Ed uses ebx-privacy

Status: design and reference data, 2026-12-07. Not applied on an instance yet.

## The split

| Regulation | Owner | Why |
|---|---|---|
| FERPA, GLBA Safeguards Rule, state breach laws (MA c. 93H, NH RSA 359-C) | **ebx-privacy** | Privacy laws: rights and deadlines, regulators, breach notices. Higher Ed registers as a domain of ebx-privacy and inherits them. |
| Clery Act, Title IX | **Higher Ed**, with the privacy side in ebx-privacy | The roles, places and categories are campus master data. Their confidentiality and 7-year retention go through ebx-privacy (RECORDKEEPING holds). |
| FEMA ICS/NIMS, state campus safety and emergency acts | **Higher Ed** | No privacy dimension: positions, training and which law applies to which campus. |

EBX governs the master data these obligations depend on: who holds which role, which locations count, which law applies where. Logging incidents, running an emergency operations centre and writing reports stay in the incident management tool. EBX can feed that tool through ebx-connectors.

## 1. Higher Ed as a domain of ebx-privacy

`tools/privacy_domain.py` registers `HIGHER_ED_PEOPLE`: 8 tables, 47 personal fields, each with a category, an anonymization rule and its role in identifying a requester.
- **Regulations of the domain:** FERPA and GLBA_SR apply to every person of the domain, whatever the residence. This needs `RegisteredDomain.regulations`, added in PhilippeAssuncao/ebx-privacy PR #3.
- **Residence:** `Person.privacyResidence` (new computed field) gives `US-MA`, `US-NH` or `US-CA` for a US home address in those states, otherwise the ISO country. The state breach laws then follow the residence.
- **Education records are kept on erasure:** academic records, degrees and transcripts use `KEEP`. Admission documents and application files are emptied.
- **FERPA directory opt-out:** `Person.ferpaDirectoryBlock` becomes a consent in ebx-privacy (`consent.record`, status REFUSED, purpose `FERPA_DIRECTORY`), so every system asks one place. The flag stays on Person for the existing REST lookup until callers move to `consent.check`.

## 2. Clery Act

New tables in `UMassPeople360`:
- **CleryGeography:** campus, name, type (`CAMPUS`, `ON_CAMPUS_STUDENT_HOUSING`, `NONCAMPUS`, `PUBLIC_PROPERTY`), address, coordinates, owned/controlled by, valid from/to. The types follow the definitions in 34 CFR 668.46(a).
- **CleryOffense** (21 rows): the criminal offenses of 668.46(c)(1)(i), the four offenses counted only as hate crimes, the three VAWA offenses, and the three arrest/referral categories.
- **CleryBiasCategory** (8 rows): race, religion, gender, gender identity, sexual orientation, ethnicity, national origin, disability.
- **ComplianceRole** with role `CAMPUS_SECURITY_AUTHORITY` and its CSA category (1 to 4 as in 668.46(a)), per person and campus, with training dates.

Privacy side: timely warnings must not identify victims (668.46(e)(1)). Persons involved in a Clery record get a `RECORDKEEPING` hold for 84 months (7 years), so an erasure request cannot remove what the Annual Security Report rests on.

## 3. Title IX (2020 rule)

The 2024 rule was vacated on 2025-01-09 (Tennessee v. Cardona), and the Department enforces the 2020 rule.
- **ComplianceRole:** `TITLE_IX_COORDINATOR`, `TITLE_IX_INVESTIGATOR`, `TITLE_IX_DECISION_MAKER`, `TITLE_IX_INFORMAL_RESOLUTION`. All four must be trained and free of conflicts of interest (106.45(b)(1)(iii)), so the role carries a training date and a due date.
- **Retention:** case records, appeals, informal resolutions and training materials are kept 7 years (106.45(b)(10)). Persons involved get a `RECORDKEEPING` hold, opened by the case system through the ebx-privacy contract (`legalHold.put`, appliesTo `ORIGIN_DOMAIN`).

## 4. FEMA ICS / NIMS

- **IcsPosition** (8 rows): Incident Commander; Command Staff (Public Information Officer, Safety Officer, Liaison Officer); General Staff (the Operations, Planning, Logistics and Finance/Administration Section Chiefs).
- **ComplianceRole** with role `ICS_POSITION`, an FK to IcsPosition, campus, and the training completed (IS-100, IS-200, IS-700, IS-800, ICS-300, ICS-400) with dates. This answers "who can stand up incident command on this campus tonight".

## 5. Regulations by campus

- **ComplianceRegulation:** one register in Higher Ed, with level (federal/state), area (campus safety, civil rights, emergency management, privacy), jurisdiction and source. A privacy entry points at the ebx-privacy regulation that governs it (`privacyRegulation`).
- **CampusRegulation:** which regulation applies to which campus. The state campus-safety and emergency-management acts for MA and NH still need research before they are loaded.

## Files

- `staging/compliance/reference.json`: reference rows (regulations, Clery offenses and bias categories, ICS positions), with sources.
- `tools/privacy_domain.py`: registers the domain in ebx-privacy.
- To do once 8100 is up: model patch for the new tables and `Person.privacyResidence`, a loader for `reference.json`, `ferpaDirectoryBlock` → consent sync, forms and a "Compliance" perspective section, then a staging export.
