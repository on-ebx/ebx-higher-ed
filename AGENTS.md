# AGENTS.md: working on the Higher Ed accelerator

Guide for coding agents and reviewers. `CLAUDE.md` points here.

## What this repository is

An EBX 6.3 accelerator delivered as one module, `ebx-higher-ed.war`. Most of the accelerator is **EBX configuration and
data**, built on a reference server and exported; the Java code only installs it and serves the web pages.

| Kind | Source of truth | How it gets here |
|---|---|---|
| Dataspaces, data models, datasets and data, profiles and permissions | the reference server's staging domain `ebx.higher.ed.core` | `tools/staging_export.sh` → `staging/archives/ebx.higher.ed.core.zip` + `staging/expanded/core/` |
| Staging model, workflows, perspectives, views, DAM components and drives | the reference server's staging domain `ebx.higher.ed.app` | `tools/staging_export.sh` → `staging/archives/ebx.higher.ed.app.zip` + `staging/expanded/app/` |
| Match and Merge (Person business object and its 3 member tables) | reference server | `tools/export_config.py` → `staging/matching/` |
| AI Assistant functions (9, on the mastering model) | reference server | `tools/export_config.py` → `staging/config/ai_functions.json` (the LLM is chosen at install) |
| Org chart (DMDV configuration `HigherEdReportingLines`) | reference server | `tools/export_config.py` → `staging/config/rest/dmdv.json` |
| Layout Designer forms and explorers, toolbox launchers | reference server | `tools/export_config.py` → `staging/config/*.json` |
| Home pages `HE-*` | `tools/gen_home_pages.py` (generated, then saved to the server) | → `staging/config/homepages.json` |
| REST rows packaged in the WAR | `tools/build_rest_rows.py` | → `staging/config/rest/` |
| Campus compliance tables (model) | `tools/compliance/model.py` (applied to the reference server, then exported in `core`) | `staging/archives/ebx.higher.ed.core.zip` |
| Campus compliance reference and sample rows | `staging/compliance/reference.json`, `sample.json` | `tools/compliance/load.py` on the reference server, then exported in `core` |
| ebx-privacy domain description | `tools/privacy_domain.py` | `--spec` → `staging/config/privacy_domain.json` (read by the installer) |
| Web pages, icons, photos | `ebx-higher-ed/src/main/webapp/www/people360` | edited here |
| Installer | `ebx-higher-ed/src/main/java/.../HigherEdAutoInstaller.java` | edited here |

**Never edit `staging/archives/` or `staging/expanded/` by hand**: every component in an archive carries a hash and
the staging import refuses an altered archive as corrupted. Change the element on the server, then export.

## Technical names

The mastering data model and publication are `HigherEdPeople360` (dataset `HigherEdPeople360` in dataspace
`HigherEdMastering`); the workflows are `HigherEd360ResolveCase`, `HigherEd360NewPerson`, `HigherEd360AffiliationChange`,
`HigherEdReviewApplication`, `HigherEdDecideApplication`. No technical name may carry a customer's name (the
`UMassPeople360` / `UMass360…` names of the first build were removed in 1.0.0). The sample tenant (UMass campuses,
`HE-UMASS-*` home pages) is data, not a technical name.

## Install order on a fresh server

The installer (`HigherEdAutoInstaller`) runs these steps, in this order, because each one needs the previous:

1. Workflow roles.
2. `ebx.higher.ed.core.zip`: the mastering model is exported **without its trigger scripts and AI functions**. Its
   triggers say `references model "HigherEdPeople360"`, which cannot compile before the publication exists, and AI
   functions name an LLM id that differs per server.
3. `ebx.higher.ed.app.zip`.
4. Match and Merge. The three member tables take `apply_matching_config`; **Person is the business object's main table
   and is refused by it**: create it with `generate_merge_policy`, `generate_matching_policy` (search policy first, the
   default policy after the merge policy), `set_trusted_sources`, `set_table_settings`, all with
   `businessObject: /root/Person`, then `activate_business_object_matching`.
5. Trigger scripts (10) and a republish. `resolveIdentityOnCreate/Modify` read `Person.Linked_Field_State`, which only
   exists once Person matching is on, so this step comes after step 4.
6. AI functions, bound to `HIGHERED_LLM_ID` or the first LLM the server lists (skipped with a warning when there is none).
   The data-model tools refuse them once matching is on (the DMA compile cannot see the `_MDS` datasets); the installer
   therefore writes them before activating matching, or reports them as a manual step.
7. Layout Designer forms, explorers, home pages; toolbox launchers; DMDV org chart; menu icons; DAM files.
8. ebx-privacy registration (`PrivacyRegistration`), only when ebx-privacy is there with `RegisteredDomain.regulations`
   and FERPA: domain, tables and personal fields (added when missing, never rewritten), the FERPA directory purpose, the
   directory opt-outs already set. It needs the persons (step 2) and is optional: without ebx-privacy it logs why it skips.

The staging REST import ignores `dryRun=true` (it imports for real): never rely on it. Log the import report's failed
items when a step fails.

## What the tools cannot do (manual steps)

- **Table views** (`ebx-views`): REST cannot insert a view and cannot change a view's `schemaKey`. Views are created in
  the EBX UI, then completed over REST (PUT), or shipped in the app archive.
- **AI functions** on a model that already has matching: add them in the DMA UI.
- **Enumeration labels**: the data-model tools cannot write them. Enter them in the DMA screen (field › Simple controls ›
  Enumeration); `tools/compliance/model.py` (`ENUM_LABELS`) keeps the compliance ones, and `tools/test.sh` checks they
  are in the core archive.
- **Publishing a model imported from another server** can be refused by `publish_data_model`
  (`PUBLICATION_OWNED_BY_ANOTHER_MODEL`, seen on ebx-privacy upgraded over an old install); the DMA Publish screen works.

## Build, test, package

```bash
export EBX_LIB_DIR=<server>/lib     # ebx-lib.jar, servlet-api.jar
bash tools/test.sh                  # installer helpers + archive / packaged files / DAM files / icons consistency
bash tools/package.sh               # dist/ebx-higher-ed-<VERSION>.war, .zip, .zip.sha256 (clean tree, or ALLOW_DIRTY=1)
```

No Maven needed (`ebx-higher-ed/pom.xml` builds the same WAR for those who use Maven).

## Refreshing from the reference server

1. A new element (table, workflow, perspective, DAM component) is first added to the server's staging domain
   `ebx.higher.ed.core` or `ebx.higher.ed.app` (and to `staging/domain.json`); `tools/staging_define_domain.sh`
   recreates the domains from that file. Before exporting `core`, take the trigger declarations (10) and AI functions
   off the mastering model and publish it, then declare the triggers again and restore their bodies **without
   publishing**: the archive then carries a publication without triggers and a model with them (the installer
   publishes it after matching). Publish after the export so the reference server runs its triggers again.
2. `tools/staging_export.sh` (needs `EBX_URL`, `EBX_USER`, `EBX_PASSWORD`), then `python3 tools/gen_home_pages.py` and
   `python3 tools/build_rest_rows.py`.
3. `tools/test.sh`, review the diff of `staging/expanded/`, commit.

## Rules

- Fictional people only in sample data; no real student, employee or donor data, no salaries in demos.
- Merge mode (survivorship) ships **disabled**; `modifyMergedRecords` stays false on Person.
- Credentials only through environment variables (`EBX_*`, `HIGHERED_INSTALL_*`); never commit them.
- The installer must stay idempotent: data and matching are never re-applied over an existing installation without an
  explicit `HIGHERED_INSTALL_FORCE` / `HIGHERED_FORCE_MATCHING`.
- Depends on the ON EBX Layout Designer with home pages, the timeline view, match panel, scale and trail blocks
  (Layout Designer PR #6 / 1.38.0). An older Layout Designer has no `HomePage` table and the home-page step fails with
  HTTP 404. Say so in the CHANGELOG when a form needs a newer Layout Designer.
- Depends on Reference Data Hub 1.5 or later (country, state and language fields).
- ebx-privacy is optional. The privacy step needs the release with the US higher education regulations
  (PhilippeAssuncao/ebx-privacy PR #3: `RegisteredDomain.regulations`, FERPA, GLBA_SR, the MA, NH and CO breach laws).
  Keep `staging/config/privacy_domain.json` in step with `tools/privacy_domain.py` (`--spec`; `tools/test.sh` checks).
- Compliance reference rows cite their source; re-check them when a rule changes (Title IX, Clery) and say so in the
  CHANGELOG. They are not legal advice.

## Conventions

- Branches `feature/…`, `fix/…`, `release/x.y.z`; tags `vX.Y.Z`; `VERSION` holds the release version.
- Commit subject `Area: what changed` (`Module:`, `Staging:`, `Installer:`, `Tools:`, `Docs:`).
- CHANGELOG newest first, one line per change a user would notice.
