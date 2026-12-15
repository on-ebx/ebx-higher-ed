# Selection Studio

Evaluate students, research scholars and faculty candidates on one rubric framework, on top of the
governed People 360 identity. AI prepares; faculty score; committees decide.

## What is in the box

| Part | EBX element | Notes |
| --- | --- | --- |
| Rubrics, criteria, opportunities, applications, reviews, scores | Data model `HigherEdPeople360` | 6 tables; associations Application/reviews, Review/scores, Opportunity/applications, Rubric/criteria, Person/applications |
| Composite per review | EBX-Script triggers on ReviewScore (`recalcReview*`) | sum(weight x score) / sum(weight of scored criteria) / 4 x 100, one decimal; unscored criteria excluded |
| Score, spread, calibration, band, rank | EBX-Script triggers on Review (`recalcApplication*`) | mean of submitted composites; calibration at a spread of 2+ levels; band needs 2 submitted reviews (85 Exceptional, 75 Strong, 65 Viable); rank among banded applications of the opportunity |
| Identity resolution of applicants | EBX-Script triggers on Application (`resolveIdentity*`) | `identityStatus` (resolved known / new, or unresolved merged / possible duplicate) and `knownAs` (every role on every campus, newest first) |
| AI preparation (never scores) | AI Assistant functions 11-15 | reviewer brief, completeness check, score explanation, decision letter draft (Application); review form check (Review) |
| Workflows | `HigherEdReviewApplication`, `HigherEdDecideApplication` | child dataspace, DQ gate, chair calibration / staff check, merge; launchers 100-101 on Review and Application |
| Roles | `HigherEdReviewer`, `HigherEdChair`, `HigherEdSelectionStaff` | in the staging domain as profiles; also upserted by `tools/apply_config.py` |
| Forms | Layout Designer forms 101-104 | Application 360, Review, Opportunity, Rubric |
| Explorers | Layout Designer explorers 38-39 | Applicant pool (tiles: exceptional and strong, needs calibration, known to the university, awaiting reviews, incomplete), Opportunities |
| Perspective | Section "Selection Studio" | pool, calibration queue, opportunities, by track, data tables |
| Person lookup API | REST script `highered.people.lookup` | `GET /ebx-dataservices/script/highered/people/lookup/persons?guid=|netId=|email=`; withholds NetID and email for FERPA-blocked or confidential people |

## Responsible AI

The design follows the University of Washington 2026 guidance (AI may not judge potential or fit, or
rank, select or eliminate candidates), treats admissions and hiring as high-risk uses under the EU AI Act
(Annex III), and uses responsible research indicators (DORA, CoARA). Every AI field is labelled
"AI-prepared, verify"; prompts forbid scoring, ranking, recommending and personal characteristics.

## Installing the REST script

Scripts are not part of the staging archive yet. Import `scripts/highered.people.lookup.ebx` in the EBX
IDE (REST service, OpenAPI in `scripts/highered.people.lookup.openapi.json`) and publish it.
