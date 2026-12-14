# CLAUDE.md

Read `AGENTS.md` first: what is exported from the reference server versus edited here, how to build, test and package,
and the rules (fictional data only, merge mode disabled, credentials from the environment, idempotent installer).

Before proposing a change:

1. `EBX_LIB_DIR=<server>/lib bash tools/test.sh` ends with "All checks passed".
2. Nothing under `staging/archives/` or `staging/expanded/` was edited by hand.
3. A new or changed element of the accelerator is listed in `CHANGELOG.md`.
4. No customer name came back into a technical name: `grep -rIn "UMass[A-Z0-9]" --exclude-dir=.git --exclude-dir=expanded --exclude=AGENTS.md --exclude=CHANGELOG.md .`
   finds nothing (campus names in sample data and labels are fine).
5. A change to the install steps keeps the order in `AGENTS.md` ("Install order on a fresh server").
