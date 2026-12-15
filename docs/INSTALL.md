# Installing Higher Ed People 360

Deploying `ebx-higher-ed.war` is the whole install. When the module starts with three settings, it creates
everything on the server itself: dataspaces, data models, datasets with the sample university system, workflows,
roles, the three perspectives, views, Match and Merge rules, Layout Designer forms, explorers and home pages, workflow
launchers, the org chart and the DAM files. The AI Assistant functions are the one manual step (see below).

## Requirements

| Needed | Why |
|---|---|
| EBX 6.3 on Tomcat 10+ (Jakarta), Java 11+ | the module's API level |
| **ON EBX Reference Data Hub** (`ebx-reference-data` 1.5 or later), installed first | Higher Ed's country, state and language fields refer to its dataset `ReferenceData/ReferenceDataHub`; the staging import refuses the archive without it (the installer warns when it is missing) |
| Match and Merge add-on (`ebx-addon-mame`) with its MCP endpoint, and the EBX data-model MCP endpoint (EBX AI Assistant enabled) | identity resolution; the installer builds the rules through the Match and Merge MCP tools and republishes the mastering model through `publish_data_model` |
| Data Model Diagram Viewer add-on (`ebx-addon-dmdv`) | the "Reporting lines (org chart)" menu item |
| Digital Asset Manager add-on (`ebx-addon-dama`) | photos, transcripts and certificates |
| ON EBX Layout Designer **with home pages, the explorer timeline, match panel, scale and trail blocks** (PR #6 of the Layout Designer, release 1.38.0 or later) | Person 360 timeline, search before create, rubric scoring, record trail, home pages. An older Layout Designer has no `HomePage` table: the home-page step then fails with HTTP 404 and the rest installs. On 1.37.x the newer blocks show a "not set up" note and the timeline view falls back to cards |
| FastTrack toolbox (TechnicalConfiguration dataset) | the generic create / edit / delete workflow launchers |
| An administrator account | the installer runs as this user |
| Optional: **ON EBX Privacy** (`ebx-privacy`) with the US higher education regulations | Higher Ed registers as a privacy domain (FERPA, GLBA Safeguards Rule, state breach laws, erasure, directory opt-out). Without it the privacy step is skipped and everything else installs |

## Steps

1. Download `ebx-higher-ed-<version>.zip` from the GitHub release and check it:
   `shasum -a 256 -c ebx-higher-ed-<version>.zip.sha256`, then unzip.
2. Copy the module next to `ebx.war`: `tools/install.sh <tomcat>/webapps` (or copy `ebx-higher-ed.war` by hand; keep the
   name, it is the module's context path `/ebx-higher-ed`).
3. Give the installer its settings, as environment variables, JVM system properties (`-D…`, e.g. in Tomcat's
   `setenv.sh`) or in the file `<catalina.base>/conf/ebx-higher-ed.properties` (same names, `NAME=value` lines; read each
   time the module starts, so a WAR dropped into a running Tomcat installs without a restart):

   ```bash
   export HIGHERED_INSTALL_URL=http://localhost:8080          # this server, as it answers itself
   export HIGHERED_INSTALL_USER=<administrator login>
   export HIGHERED_INSTALL_PASSWORD=<its password>
   export HIGHERED_ASSETS_DIR=<ebx home>/../ebx-ps-fasttrack-data/assets   # folder of the DAM drives (see below)
   ```

4. Start (or restart) EBX. The installer waits for EBX to answer, then logs one line per step, each starting with
   `ebx-higher-ed:`, and ends with `installed.` or `installed with N problem(s): …`.
5. Check: `EBX_AUTH=<login>:<password> tools/smoke.sh http://localhost:8080` (every line `ok`).
6. Remove `HIGHERED_INSTALL_PASSWORD` from the settings (or the properties file) once installed (a restart without it leaves the installation
   as it is).

## What each step does

| Step | Runs | When already there |
|---|---|---|
| Roles `HigherEdReviewer`, `HigherEdChair`, `HigherEdSelectionStaff` | upsert in the directory | updated |
| Staging archives `ebx.higher.ed.core` (dataspaces, data models, datasets and data, profiles, permissions) then `ebx.higher.ed.app` (staging model, workflows, perspectives, views, DAM) | synchronous imports; each import report decides success, and its failed items are logged | skipped while dataspace `HigherEdMastering` exists (`HIGHERED_INSTALL_FORCE=true` imports again) |
| Match and Merge: PersonAddress, PersonContactPoint, PersonIdentifier (`apply_matching_config`), then the Person business object (merge policy, the duplicate search and default policies, trusted sources, settings, activation) | Match and Merge MCP tools | kept (`HIGHERED_FORCE_MATCHING=true` replaces it and loses the recorded exclusions) |
| Mastering model `HigherEdPeople360` republished | data-model MCP `publish_data_model`; compiles its 10 trigger scripts (they need the Person matching fields, so this comes after matching) | republished |
| Layout Designer forms (24), explorers (44), home pages (9), toolbox launchers (123), org chart configuration (3 rows) | upsert by key | updated to the packaged version |
| Menu icons of the three perspectives | pointed at `/ebx-higher-ed/www/people360/icons` | nothing to do |
| DAM files of the drives `HigherEdImages`, `HigherEdDocuments` | copied into `HIGHERED_ASSETS_DIR` | existing files kept; skipped when the setting is missing |
| ebx-privacy: domain `HIGHER_ED_PEOPLE` (17 tables, 81 personal fields), the FERPA directory information purpose, the directory opt-outs already set on Person | Data Services on dataset `Privacy`, then the ebx-privacy contract | tables and fields added when missing, never rewritten; skipped, with the reason logged, without ebx-privacy or its US regulations |

After the install, register every person with ebx-privacy (residence, category, later directory opt-outs) with
`EBX_URL=… EBX_USER=… python3 tools/privacy_sync.py`, and run it again when persons change (a scheduled job). Campus
compliance is described in docs/compliance.md.

The DAM drives are created by the archive with the root paths `../ebx-ps-fasttrack-data/assets/HigherEdImages` and
`…/HigherEdDocuments` (relative to the EBX home). Point `HIGHERED_ASSETS_DIR` at the folder holding those two, or change
the drives' root path in the Digital Asset Manager and copy the files there.

## AI Assistant functions (manual)

The nine AI Assistant functions (reviewer brief, completeness check, score explanation, decision letter, review check,
case recommendation, steward note, record next action, credential classification) are not installed automatically:
each server names its own language models, and EBX accepts a function only with a model that exists. They are packaged in
`WEB-INF/staging/config/ai_functions.json` (and `staging/config/ai_functions.json` in the repository): table, label,
description, prompt, temperature, input and output fields.

Add them in the Data Model Assistant (model `HigherEdPeople360` › AI Assistant › Assistance functions), choosing your
language model for each, then publish the model. They are suggestions only: every output field is reviewed by a person
before it is saved.

## Without the installer

`tools/staging_import.sh` (the two staging archives, then `tools/apply_config.py`: roles, matching, model republish,
layouts, launchers, org chart, DAM files)
do the same from a workstation: `EBX_URL=… EBX_USER=… tools/staging_import.sh && python3 tools/apply_config.py`.

## Safe defaults

- Survivorship (merge policy `HigherEdPersonSurvivorship`) ships **disabled**: matching suggests, stewards decide. Turn
  automatic merging on only after reviewing the rules.
- `modifyMergedRecords` is off on Person.
- The sample data is fictional people on two university systems; replace it with your own loads (see OPERATIONS.md).
