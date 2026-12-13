# AGENTS.md: working on the Higher Ed accelerator

Guide for coding agents and reviewers. `CLAUDE.md` points here.

## What this repository is

An EBX 6.3 accelerator delivered as one module, `ebx-higher-ed.war`. Most of the accelerator is **EBX configuration and
data**, built on a reference server and exported; the Java code only installs it and serves the web pages.

| Kind | Source of truth | How it gets here |
|---|---|---|
| Data models, dataspaces, datasets and data, workflows, roles, perspectives, views, DAM components | the reference server's staging domain `ebx.higher.ed` | `tools/staging_export.sh` → `staging/archives/ebx.higher.ed.zip` + `staging/expanded/` |
| Match and Merge (Person and its 3 related tables, business object) | reference server | `tools/export_config.py` → `staging/matching/` |
| Layout Designer forms and explorers, toolbox launchers | reference server | `tools/export_config.py` → `staging/config/*.json` |
| Home pages `HE-*` | `tools/gen_home_pages.py` (generated, then saved to the server) | → `staging/config/homepages.json` |
| REST rows packaged in the WAR | `tools/build_rest_rows.py` | → `staging/config/rest/` |
| Web pages, icons, photos | `ebx-higher-ed/src/main/webapp/www/people360` | edited here |
| Installer | `ebx-higher-ed/src/main/java/.../HigherEdAutoInstaller.java` | edited here |

**Never edit `staging/archives/` or `staging/expanded/` by hand**: the archive carries a hash and the staging import
refuses an altered one. Change the element on the server, then export.

## Build, test, package

```bash
export EBX_LIB_DIR=<server>/lib     # ebx-lib.jar, servlet-api.jar
bash tools/test.sh                  # installer helpers + archive / packaged files / DAM files / icons consistency
bash tools/package.sh               # dist/ebx-higher-ed-<VERSION>.war, .zip, .zip.sha256 (clean tree, or ALLOW_DIRTY=1)
```

No Maven needed (`ebx-higher-ed/pom.xml` builds the same WAR for those who use Maven).

## Refreshing from the reference server

1. A new element (table, workflow, perspective, DAM component) is first added to the server's staging domain
   `ebx.higher.ed` (and to `staging/domain.json`); `tools/staging_define_domain.sh` recreates the domain from that file.
2. `tools/staging_export.sh` (needs `EBX_URL`, `EBX_USER`, `EBX_PASSWORD`), then `python3 tools/gen_home_pages.py` and
   `python3 tools/build_rest_rows.py`.
3. `tools/test.sh`, review the diff of `staging/expanded/`, commit.

## Rules

- Fictional people only in sample data; no real student, employee or donor data, no salaries in demos.
- Merge mode (survivorship) ships **disabled**; `modifyMergedRecords` stays false on Person.
- Credentials only through environment variables (`EBX_*`, `HIGHERED_INSTALL_*`); never commit them.
- The installer must stay idempotent: data and matching are never re-applied over an existing installation without an
  explicit `HIGHERED_INSTALL_FORCE` / `HIGHERED_FORCE_MATCHING`.
- Depends on the ON EBX Layout Designer with the timeline view, match panel, scale and trail blocks (Layout Designer
  PR #6 / 1.38.0); say so in the CHANGELOG when a form needs a newer Layout Designer.

## Conventions

- Branches `feature/…`, `fix/…`, `release/x.y.z`; tags `vX.Y.Z`; `VERSION` holds the release version.
- Commit subject `Area: what changed` (`Module:`, `Staging:`, `Installer:`, `Tools:`, `Docs:`).
- CHANGELOG newest first, one line per change a user would notice.
