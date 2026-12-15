# Operating Higher Ed People 360

## What is installed

| Element | Names |
|---|---|
| Dataspaces | `HigherEdLanding` (raw source events), `HigherEdStaging` (cleansed, match keys), `HigherEdMastering` (golden records) |
| Data models | `HigherEdPeople360` (mastering: 30 tables), `HigherEdLanding`, `HigherEdStaging` |
| Perspectives | `HigherEdPeople360` (first university system), `HigherEdPeople360CSU` (second), `HigherEdPeople360All` (both) |
| Workflows | resolve a reconciliation case, change an affiliation or status, onboard a new person, load the sample tenant, review an application, decide an application |
| Roles | `HigherEdReviewer`, `HigherEdChair`, `HigherEdSelectionStaff` |
| Match and Merge | Person business object with addresses, contact points and identifiers; policy `HigherEdPersonBO` (identifier, name and birth date, weighted similarity) and `HigherEdPersonSearch` (search before create); survivorship `HigherEdPersonSurvivorship` (disabled) |
| AI Assistant | assistance functions on the data model (reviewer brief, completeness check, score explanation, decision letter draft, review form check, credential classification) |
| Layout Designer | 24 forms, 44 explorers (Person 360 timeline per university, People, Incoming records, Reconciliation cases, Campuses, Applicant pool…), 9 home pages `HE-<UMASS|CSU|ALL>-<LEAD|STEW|INTG>` |
| REST | EBX-Script service `highered.people.lookup` (FERPA-aware person lookup, OpenAPI in `scripts/`) |

Technical names are neutral: data model and publication `HigherEdPeople360`, workflows `HigherEd360ResolveCase`,
`HigherEd360NewPerson`, `HigherEd360AffiliationChange`, `HigherEdReviewApplication`, `HigherEdDecideApplication`. The
sample tenant (UMass campuses, `HE-UMASS-*` home pages) is data and can be replaced.

## Day to day

- **Stewards** work from the Steward desk home page and the Reconciliation cases explorer: assign, merge, link, keep
  separate, with a note. Cases past their deadline show first.
- **Leaders** read the Leadership overview home page (records received, handled automatically, open cases, failed
  deliveries) per university or for the whole system.
- **Integration owners** read Integration health: what each source sent, how much matched on its own, what each
  downstream system acknowledged.

## Loading your own data

The sample tenant is fictional. To load real sources, map them into `HigherEdLanding` (one table per source family:
SIS events, HR workers, admissions leads, advancement constituents), let the cleansing rules and value mappings of
`HigherEdStaging` normalise them, then run matching in `HigherEdMastering`. Delete the sample records first (people, source records and
cases of the sample campuses) or install on a fresh server.

## Upgrading

Deploy the new WAR. On restart the installer updates the configuration rows (forms, explorers, home pages, launchers)
and the roles; it never re-imports data or replaces a matching configuration unless told to
(`HIGHERED_INSTALL_FORCE`, `HIGHERED_FORCE_MATCHING`). Read the CHANGELOG for anything else.

## Exporting changes (for maintainers)

After changing the accelerator on the reference server: `tools/staging_export.sh` (archive and readable copy in
`staging/expanded`), `python3 tools/export_config.py` (matching, layouts, launchers), `python3 tools/gen_home_pages.py`
and `python3 tools/build_rest_rows.py`, then `EBX_LIB_DIR=… tools/test.sh` and commit. A new element goes into the
server's staging domain `ebx.higher.ed` first (and into `staging/domain.json`).

## Troubleshooting

| Log line | Meaning |
|---|---|
| `automatic install is off` | one of the three `HIGHERED_INSTALL_*` settings is missing |
| `staging archive import: HTTP 4xx` | the server refused the archive: a missing add-on (Match and Merge, Digital Asset Manager) or a module the models refer to |
| `matching …: no Match and Merge MCP server` | the AI Assistant MCP endpoint is off, or the server has another name: set `HIGHERED_MATCH_MCP` |
| `DAM files: skipped` | set `HIGHERED_ASSETS_DIR` and restart (or copy `WEB-INF/assets/*` by hand) |
| menu icons missing | the module is not deployed under `/ebx-higher-ed`, or the installer has not run the icon step |
