# Changelog

## 0.1.0 (unreleased)
- Module created from the Higher Ed People 360 build on the local FastTrack server.
- Staging domain `ebx.higher.ed` (80 components) and its first archive.
- DAM files of the Higher Ed images drive, including 36 photorealistic portraits (fictional people) on the main students, faculty, staff and alumni.
- Archive refreshed with the two DAM drives (asset records); Match and Merge, layouts and launcher rows exported to `staging/matching` and `staging/config`.
- `tools/apply_config.py`: applies them after the import (upserts by key, keeps an existing matching configuration).
