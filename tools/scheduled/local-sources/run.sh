#!/usr/bin/env bash
# Monthly local-only sources update (eBarilga, Parliament) for data.mn. Runs Claude Code headless in a
# throwaway worktree of origin/main; the result is a PR (or an issue) to review.
# Installed as a systemd user timer on the ritz server; see README.md.
set -euo pipefail
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
STAMP=$(date +%Y-%m-%d)
BRANCH="local-sources-$STAMP"
WT="$HOME/.cache/datamn/local-sources-$STAMP"
LOG="$HOME/.local/state/datamn/local-sources-$STAMP.log"
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
# Long-lived token from `claude setup-token`: CLAUDE_CODE_OAUTH_TOKEN=...
[ -f "$HOME/.config/datamn/claude.env" ] && set -a && . "$HOME/.config/datamn/claude.env" && set +a

mkdir -p "$(dirname "$LOG")" "$(dirname "$WT")"
exec >>"$LOG" 2>&1
echo "== $(date -Is) start"
git -C "$REPO" fetch -q origin main
rm -rf "$WT"; git -C "$REPO" worktree prune
git -C "$REPO" worktree add -q -B "$BRANCH" "$WT" origin/main
cd "$WT"
status=0
# The prompt comes from origin/main, so edits to it take effect once merged.
claude -p "$(cat tools/scheduled/local-sources/prompt.md)" \
  --permission-mode acceptEdits \
  --allowedTools "Bash Read Edit Write Glob Grep" \
  --output-format text || status=$?
echo "== $(date -Is) claude exit $status"
if [ "$status" -ne 0 ]; then
  # Keep the worktree so a human can inspect or salvage the partial run.
  echo "== worktree kept for inspection: $WT"
  exit $status
fi
# Git-ignored source files (eBarilga geojsons over 5 MB, .attrs.jsonl caches) are
# not in the PR, and this server holds the only copy. The worktree started
# with none of them, so every one here was written by this run: copy them back
# into the main checkout before the worktree is deleted.
git ls-files -z -o -i --exclude-standard -- tools/sources \
  | { grep -zv '__pycache__' || true; } \
  | rsync -a --from0 --files-from=- --itemize-changes "$WT/" "$REPO/" || status=$?
echo "== $(date -Is) ignored source files copied back (rsync exit $status)"
cd "$REPO"
[ "$status" -eq 0 ] && git worktree remove --force "$WT"
exit $status
