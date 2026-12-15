# EBX Higher Ed accelerator: People 360

Master data for colleges and universities on EBX 6.3. **People 360** gives every student, applicant, employee, faculty
member and alum one governed identity across every campus: records from the student systems, HR, admissions CRM and
advancement are landed, cleansed, matched and mastered into one golden record per person, with stewardship, FERPA
and consent controls, multi-campus dashboards, AI Assistant functions and a faculty and admissions Selection Studio.
**Campus compliance** keeps the master data behind the Clery Act, Title IX and FEMA NIMS (who holds which role on which
campus, their training, Clery geography), and the accelerator registers itself with the **ON EBX Privacy** module for
FERPA, the GLBA Safeguards Rule and the state breach laws.

Version **1.1.0** (see [CHANGELOG](CHANGELOG.md)). The sample tenant is two fictional-people university systems on
real campus names.

## Install (release zip)

0. Install the ON EBX Reference Data Hub (1.5 or later) first: Higher Ed's countries, states and languages come from it.
   Optional: install ON EBX Privacy (with the US higher education regulations) first too, and the module registers
   Higher Ed with it; without it that step is skipped.
1. Download `ebx-higher-ed-<version>.zip` from the GitHub release; check it with
   `shasum -a 256 -c ebx-higher-ed-<version>.zip.sha256`; unzip.
2. `tools/install.sh <tomcat>/webapps` (or copy `ebx-higher-ed.war` beside `ebx.war`).
3. Set `HIGHERED_INSTALL_URL`, `HIGHERED_INSTALL_USER`, `HIGHERED_INSTALL_PASSWORD` (and `HIGHERED_ASSETS_DIR`) and
   restart EBX: the module installs everything on first start.
4. `EBX_AUTH=user:password tools/smoke.sh https://<your-ebx>` checks the installation.
5. Open the **Higher Ed People 360** perspective (or its Colorado State and All universities variants).
6. With ON EBX Privacy: `EBX_URL=https://<your-ebx> EBX_USER=<admin> python3 tools/privacy_sync.py` registers every
   person (residence, category, FERPA directory opt-outs); run it again when persons change.

Requirements, the settings and what each step does: [docs/INSTALL.md](docs/INSTALL.md). Running it:
[docs/OPERATIONS.md](docs/OPERATIONS.md). Selection Studio: [docs/selection-studio.md](docs/selection-studio.md).
Campus compliance and privacy: [docs/compliance.md](docs/compliance.md).

## Quick start from source

You need an EBX 6.3 server project (its `lib` folder with `ebx-lib.jar` and `servlet-api.jar`), a JDK 11+, git, python3, zip.

```bash
git clone https://github.com/on-ebx/ebx-higher-ed.git && cd ebx-higher-ed
export EBX_LIB_DIR=/path/to/ebx/server/lib
bash tools/test.sh                  # server-less checks
bash tools/package.sh               # dist/ebx-higher-ed-<version>.war and .zip (+ .sha256)
bash tools/install.sh /path/to/tomcat/webapps dist/ebx-higher-ed-<version>.war
```

## What is in the module

| Piece | Where it comes from |
|---|---|
| People 360 pages, Selection Studio pages, menu icons, sample photos | `ebx-higher-ed/src/main/webapp/www/people360` (served at `/ebx-higher-ed/www/people360`) |
| Installer | `HigherEdAutoInstaller` (runs on start when configured), `PrivacyRegistration` (its ebx-privacy step) |
| Staging archives: dataspaces, models, datasets and data (campus compliance included), workflows, roles, perspectives, DAM components | `staging/archives/ebx.higher.ed.core.zip` and `ebx.higher.ed.app.zip` (readable copies in `staging/expanded/`) |
| Campus compliance (Clery, Title IX, FEMA NIMS) and the ebx-privacy domain | `docs/compliance.md`, `staging/compliance/`, `staging/config/privacy_domain.json`, `tools/compliance/`, `tools/privacy_*.py` |
| Match and Merge configuration | `staging/matching/` |
| Layout Designer forms, explorers, home pages; toolbox launchers | `staging/config/` (REST rows in `staging/config/rest/`) |
| DAM files | `assets/HigherEdImages`, `assets/HigherEdDocuments` |

## Repository layout

| Path | What it holds |
|---|---|
| `ebx-higher-ed/` | the EBX module (WAR sources) |
| `staging/` | the two archives and their readable copies, matching, Layout Designer and launcher rows, compliance reference and sample rows, the privacy domain description, domain manifest |
| `assets/` | DAM drive files |
| `scripts/` | EBX-Script REST service `highered.people.lookup` and its OpenAPI |
| `tools/` | package, install, smoke, test, export and generator scripts; `compliance/` (model as data, reference loader), `privacy_domain.py`, `privacy_sync.py` |
| `docs/` | install, operations, Selection Studio, campus compliance and privacy |
| `AGENTS.md`, `CLAUDE.md` | guide for coding agents and reviewers |
