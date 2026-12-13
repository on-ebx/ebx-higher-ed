# Installing Higher Ed People 360

Deploying `ebx-higher-ed.war` is the whole install. When the module starts with three settings, it creates
everything on the server itself: dataspaces, data models, datasets with the sample university system, workflows,
roles, the three perspectives, views, Match and Merge rules, Layout Designer forms, explorers and home pages, workflow
launchers and the DAM files.

## Requirements

| Needed | Why |
|---|---|
| EBX 6.3 on Tomcat 10+ (Jakarta), Java 11+ | the module's API level |
| **ON EBX Reference Data Hub** (`ebx-reference-data` 1.5 or later), installed first | Higher Ed's country, state and language fields refer to its dataset `ReferenceData/ReferenceDataHub`; the staging import refuses the archive without it |
| Match and Merge add-on (`ebx-addon-mame`) with its MCP endpoint (EBX AI Assistant enabled) | identity resolution; the installer applies the rules through the MCP tool `apply_matching_config` |
| Digital Asset Manager add-on (`ebx-addon-dama`) | photos, transcripts and certificates |
| ON EBX Layout Designer **with the explorer timeline, match panel, scale and trail blocks** (PR #6 of the Layout Designer, release 1.38.0 or later) | Person 360 timeline, search before create, rubric scoring, record trail, home pages. On 1.37.x those blocks show a "not set up" note and the timeline view falls back to cards |
| FastTrack toolbox (TechnicalConfiguration dataset) | the generic create / edit / delete workflow launchers |
| An administrator account | the installer runs as this user |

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
| Staging archive `ebx.higher.ed` | a dry run first (it lists anything this server lacks, then stops), then the synchronous import; the import report decides success | skipped while dataspace `HigherEdMastering` exists (`HIGHERED_INSTALL_FORCE=true` imports again) |
| Match and Merge: PersonAddress, PersonContactPoint, PersonIdentifier, then Person (merge policy and duplicate search) | MCP `apply_matching_config` | kept (`HIGHERED_FORCE_MATCHING=true` replaces it and loses the recorded exclusions) |
| Layout Designer forms (24), explorers (44), home pages (9), toolbox launchers (123) | upsert by key | updated to the packaged version |
| Menu icons of the three perspectives | pointed at `/ebx-higher-ed/www/people360/icons` | nothing to do |
| DAM files of the drives `HigherEdImages`, `HigherEdDocuments` | copied into `HIGHERED_ASSETS_DIR` | existing files kept; skipped when the setting is missing |

The DAM drives are created by the archive with the root paths `../ebx-ps-fasttrack-data/assets/HigherEdImages` and
`…/HigherEdDocuments` (relative to the EBX home). Point `HIGHERED_ASSETS_DIR` at the folder holding those two, or change
the drives' root path in the Digital Asset Manager and copy the files there.

## Without the installer

`tools/staging_import.sh` (staging archive) and `tools/apply_config.py` (roles, matching, layouts, launchers, DAM files)
do the same from a workstation: `EBX_URL=… EBX_USER=… tools/staging_import.sh && python3 tools/apply_config.py`.

## Safe defaults

- Survivorship (merge policy `HigherEdPersonSurvivorship`) ships **disabled**: matching suggests, stewards decide. Turn
  automatic merging on only after reviewing the rules.
- `modifyMergedRecords` is off on Person.
- The sample data is fictional people on two university systems; replace it with your own loads (see OPERATIONS.md).
