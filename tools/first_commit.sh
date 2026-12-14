#!/usr/bin/env bash
# One-time setup of the ebx-higher-ed repository: cleans the scratch files, rebuilds staging/expanded from the
# archive, creates the git repository with a first commit and, if you confirm, a private GitHub repository
# on-ebx/ebx-higher-ed that it pushes to. Safe to stop at any prompt.
# Usage (from anywhere):  bash "<path>/ebx-higher-ed/tools/first_commit.sh"
set -euo pipefail
cd "$(dirname "$0")/.."
REPO_DIR="$(pwd)"
echo "Repository folder: $REPO_DIR"

# 1. Scratch files left by the packaging session (copied EBX classes, a failed download).
rm -rf "$REPO_DIR/_to_delete"

# 2. Rebuild the readable copy of the archive from scratch, so no stale file stays in it.
rm -rf "$REPO_DIR/staging/expanded"
mkdir -p "$REPO_DIR/staging/expanded"
for p in core app; do mkdir -p "$REPO_DIR/staging/expanded/$p" && (cd "$REPO_DIR/staging/expanded/$p" && unzip -q "$REPO_DIR/staging/archives/ebx.higher.ed.$p.zip"); done
echo "staging/expanded rebuilt: $(find "$REPO_DIR/staging/expanded" -type f | wc -l | tr -d ' ') files"

# 3. Git repository and first commit.
if [[ ! -d .git ]]; then
	git init -q -b main
fi
git add -A
if git diff --cached --quiet; then
	echo "Nothing new to commit."
else
	git commit -q -F - <<'MSG'
EBX Higher Ed accelerator 0.1.0: module, staging package, tools

- ebx-higher-ed WAR module (registration, People 360 home page)
- staging domain ebx.higher.ed: archive, manifest, readable copy
- Match and Merge, layout and launcher configuration (staging/matching, staging/config)
- DAM files (assets/HigherEdImages)
- tools: staging_export.sh, staging_import.sh, staging_define_domain.sh, export_config.py, apply_config.py

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_014tRKwYHvWck8zufG7kqhfj
MSG
	git log --oneline -1
fi

# 4. GitHub (optional): a private repository under on-ebx, then push.
if git remote get-url origin >/dev/null 2>&1; then
	echo "Remote already set: $(git remote get-url origin)"; git push -u origin main
else
	read -r -p "Create the private GitHub repository on-ebx/ebx-higher-ed and push? [y/N] " answer
	if [[ "$answer" == "y" || "$answer" == "Y" ]]; then
		gh repo create on-ebx/ebx-higher-ed --private --source . --remote origin --push \
			--description "EBX Higher Ed accelerator: People 360 master data for colleges and universities"
	else
		echo "Skipped. Later: gh repo create on-ebx/ebx-higher-ed --private --source . --remote origin --push"
	fi
fi
