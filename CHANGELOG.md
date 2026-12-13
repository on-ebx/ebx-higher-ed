# Changelog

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
