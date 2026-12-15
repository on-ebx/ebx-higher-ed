# Changelog

## 1.1.0 (unreleased)

Campus compliance, and Higher Ed as a domain of the ebx-privacy module (docs/compliance.md).

- **Campus compliance tables** in `HigherEdPeople360`, under "Campus compliance" in the three perspectives:
  `ComplianceRegulation`, `CampusRegulation`, `CleryGeography`, `CleryOffense`, `HateCrimeBiasCategory`,
  `ComplianceRoleType`, `IncidentCommandPosition`, `ComplianceCourse`, `ComplianceAssignment`, `ComplianceTraining`, with
  their reference rows (8 regulations, 22 Clery offenses including hazing, 8 bias categories, 6 role types, 8 incident
  command positions, 9 courses), the campus links (every campus gets the federal regulations, a state law the campuses of
  its state) and fictional sample role holders and trainings. Additive: no existing field changes. Sources checked
  2026-12-14 (Title IX: the 2026-09-29 rule restoring the 2020 regulations; Clery: the Stop Campus Hazing Act).
- **ebx-privacy registration.** When ebx-privacy is on the server with the US higher education regulations, the
  installer registers the domain `HIGHER_ED_PEOPLE` (17 tables, 81 personal fields, FERPA and the GLBA Safeguards Rule for
  every person, education records kept on erasure), the FERPA directory information purpose, and records the directory
  opt-outs already set on Person as refusals. Without ebx-privacy the step says why and does nothing.
  `tools/privacy_domain.py` describes the domain (`--spec` writes the packaged `staging/config/privacy_domain.json`);
  `tools/privacy_sync.py` registers every person with the residence of their home address and keeps directory opt-outs in
  step.
- **Tools.** `tools/compliance/model.py` (the model patch and table settings as data), `tools/compliance/load.py` (the
  reference rows, for an instance installed from 1.0.0). `tools/test.sh` checks the names, the reference rows against
  their enumerations, the sample rows, and that the packaged privacy description matches the tool.
- **Archives refreshed** from the test server: core 63 components (the ten compliance tables added, their value labels), app 40 (the
  "Campus compliance" menus of the three perspectives, 11 new menu icons in the module).
- **Not in 1.1.0, on purpose.** State campus-safety and emergency-management acts (they differ by state: an institution
  adds its own). Review comments stay with the application's admission record (ebx-privacy registers a table through a
  single link to the person).

## 1.0.0 (2026-12-14)

First release. Deploying `ebx-higher-ed.war` installs the whole accelerator (see docs/INSTALL.md).

- **Neutral technical names.** The mastering data model and publication are `HigherEdPeople360` (was `UMassPeople360`),
  the workflows `HigherEd360ResolveCase`, `HigherEd360NewPerson`, `HigherEd360AffiliationChange` (were `UMass360…`).
  The obsolete "load sample tenant" workflow is gone. Layouts, launchers, matching, perspectives, home pages and the
  Selection Studio pages use the new names.
- **Install proven on a fresh server.** Two staging archives (`ebx.higher.ed.core`, `ebx.higher.ed.app`) replace the
  single one; the mastering model ships without its trigger scripts compiled and is republished after Match and Merge,
  because its scripts name the model and read the Person matching fields. The installer no longer relies on the staging
  dry run (EBX ignores it and imports for real) and logs the import report's failed items.
- **Person matching installs.** Person is a business object's main table, which `apply_matching_config` refuses; the
  installer builds it with the business-object tools and activates the business object. Survivorship stays disabled.
- **Org chart.** "Reporting lines (org chart)" in the UMass and All perspectives: a DMDV org chart of the university
  leadership (19 fictional leaders with photos, reporting lines through Employment supervisors), installed with the
  module.
- **Known limits in 1.0.0.** The seven saved table views (organisation tree, programs by degree level, ...) are not
  shipped: EBX creates views only in its UI, so "Organization tree" and "Programs by degree level" open the plain tables.
  Home pages need the Layout Designer with home pages (PR #6); with an older one that step reports HTTP 404 and the rest
  installs.
- **AI Assistant functions** (nine) are packaged in `staging/config/ai_functions.json` and added by hand with the
  server's own language model (docs/INSTALL.md).

- **One-step install.** On first start, with `HIGHERED_INSTALL_URL/USER/PASSWORD` set, the module imports the staging
  archive and applies the roles, the Match and Merge rules (through the Match and Merge MCP endpoint), the Layout Designer
  forms, explorers and home pages, the toolbox launchers, the menu icons and the DAM files (`HIGHERED_ASSETS_DIR`).
  Settings from the environment, JVM properties or `conf/ebx-higher-ed.properties` (no restart needed). Idempotent; `HIGHERED_INSTALL_FORCE` and `HIGHERED_FORCE_MATCHING` re-apply data and matching on purpose.
- **Two university systems, three perspectives**: `HigherEdPeople360`, `HigherEdPeople360CSU`, `HigherEdPeople360All`,
  on the same data, each with its Person 360 timeline explorer and its scoped lists.
- **Archives refreshed** (core 53 and app 40 components; the obsolete "load sample tenant" workflow is gone, the sample data ships in the archive): the Credential table (transcripts and certifications) with its DAM component
  `HigherEdCredentialFiles` and sample documents, the Selection Studio tables (Rubric, RubricCriterion, Opportunity,
  Application, Review, ReviewScore), the two perspectives above, the Selection Studio workflows and profiles.
- **Nine home pages** `HE-<UMASS|CSU|ALL>-<LEAD|STEW|INTG>` (leadership, steward desk, integration health), packaged and
  generated by `tools/gen_home_pages.py`; automatic-handling shares count decided records only.
- **Search before create**: Match and Merge policy `HigherEdPersonSearch` added to the packaged Person configuration.
- **Module serves its own pages and icons** (`/ebx-higher-ed/www/people360`), previously served by ebx-connectors.
- **AI Assistant**: credential classification function on the Credential table (category, CIP field of study, issuer
  type, confidence, evidence).
- Release tooling: `tools/package.sh` (no Maven), `tools/install.sh`, `tools/smoke.sh`, `tools/test.sh`; docs INSTALL and
  OPERATIONS; AGENTS.md and CLAUDE.md.
- Requires the ON EBX Reference Data Hub (1.5 or later) and the ON EBX Layout Designer with the timeline view, match panel, scale and trail blocks (Layout Designer PR #6).

## Unreleased (2026-12-06)

- Selection Studio: score recalculation on save (review composite, application score, spread, calibration flag, band, rank in pool) with EBX-Script triggers.
- Applicant identity resolution: `identityStatus` and `knownAs` from the golden person and every campus role.
- Five AI Assistant functions that prepare, never score: reviewer brief, completeness check, score explanation, decision letter draft, review form check.
- Workflows `HigherEdReviewApplication` and `HigherEdDecideApplication`, launchers on Review and Application, roles HigherEdReviewer / HigherEdChair / HigherEdSelectionStaff.
- Layouts: Application 360, Review, Opportunity and Rubric forms; Applicant pool and Opportunities explorers; perspective section "Selection Studio".
- Person lookup REST service `highered.people.lookup` (FERPA-aware).
- `HigherEdAutoInstaller`: installs the staging archive and layout rows on first deployment when HIGHERED_INSTALL_URL/USER/PASSWORD are set.

## 0.1.0 (unreleased)
- Module created from the Higher Ed People 360 build on the local FastTrack server.
- Staging domain `ebx.higher.ed` (80 components) and its first archive.
- DAM files of the Higher Ed images drive, including 36 photorealistic portraits (fictional people) on the main students, faculty, staff and alumni.
- Archive refreshed with the two DAM drives (asset records); Match and Merge, layouts and launcher rows exported to `staging/matching` and `staging/config`.
- `tools/apply_config.py`: applies them after the import (upserts by key, keeps an existing matching configuration).
