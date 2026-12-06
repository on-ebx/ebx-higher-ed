# EBX Higher Ed accelerator

Master data for colleges and universities on EBX. The first domain is **People 360**: one governed identity for every
student, applicant, employee, faculty member and alum, consolidated from the student information system, HR,
admissions CRM and advancement, with match and merge, golden records, governed change workflows and a steward home page.

Status: 0.1.0-SNAPSHOT, packaging in progress. The sample tenant is still the UMass system; a fictional university
replaces it before the first release.

## Layout

| Path | What it holds |
|---|---|
| `ebx-higher-ed/` | The EBX module (WAR): module registration, the People 360 home page (`www/people360`), later the lookup API and MCP tools. |
| `staging/domain.json` | The staging domain `ebx.higher.ed`: every EBX element the accelerator owns, in dependency order. |
| `staging/archives/ebx.higher.ed.zip` | The staging archive exported from the reference server. This is what gets installed. |
| `staging/expanded/` | The same archive unpacked, so git shows what changed between exports. Never edited by hand. |
| `staging/matching/` | Match and Merge configuration of Person and its three related tables, plus the business object (JSON, as `get_matching_config` returns it). |
| `staging/config/` | Layout designer forms (19) and explorers (6), toolbox workflow launcher rows (93). |
| `assets/` | DAM files: campus photos and illustrated avatars (drive `HigherEdImages`). |
| `tools/` | Export, import and domain scripts. |
| `docs/` | Architecture, data dictionary, operations. |

## What the staging archive installs

Dataspaces `HigherEdMastering`, `HigherEdLanding`, `HigherEdStaging` with their permissions; the three data models and
publications; the datasets and all 32 tables of data; four workflow models **and their publications** (resolve a
reconciliation case, change an affiliation or status, onboard a new person, load the sample tenant); the
**Higher Ed People 360 perspective** and its permissions; six published views (organization tree and hierarchy,
programs by degree level, affiliations, consents, status lineage); 14 DAM components and the two drives.

The DAM drives travel with their asset records (file names, checksums, links to records); the files themselves are in
`assets/`. Not in the archive, applied by `tools/apply_config.py` after the import: Match and Merge configuration,
layout designer forms and explorers, toolbox workflow launcher rows, and the copy of the DAM files into the drive folder.
A table that already has a Match and Merge configuration is left alone unless `--force-matching` (replacing it drops
the exclusion decisions recorded against the old policy keys).

## Developer loop

1. Change the accelerator in EBX (local FastTrack server).
2. `tools/staging_export.sh` writes `staging/archives/ebx.higher.ed.zip` and refreshes `staging/expanded/`.
3. Review the diff of `staging/expanded/`, commit.

A new element (a table, a view, a workflow) goes into `staging/domain.json` first; `tools/staging_define_domain.sh`
recreates the domain on a development server from that file.

## Install (target)

Deploying the WAR is the whole install: on repository startup the module checks whether the accelerator is present
and, when it is not, imports the bundled staging archive through the server's own staging REST service, then applies
the matching and layout configuration. The workflows arrive published and the perspective active. Until that
step ships, run `tools/staging_import.sh` against the server.

## Requirements

EBX 6.3 with the Match and Merge add-on and the Digital Asset Manager add-on. FastTrack toolbox (generic
create / edit / delete workflows), layout designer.
