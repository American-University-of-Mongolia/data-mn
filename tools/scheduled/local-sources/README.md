# Local-only sources job

Monthly update of the sources that refuse connections from cloud sessions:
eBarilga (`ebarilga.ub.gov.mn`: connection reset / upstream timeout) and
Parliament (`att.parliament.mn`: 403). Everything else is updated weekly by
the cloud task (`tools/scheduled/cloud-weekly-update/prompt.md`). Runs Claude
Code headless on a machine in Mongolia, the same way as `agaar-archive`.

| File | Purpose |
|------|---------|
| `prompt.md` | Instructions for the headless run (read from `origin/main` at run time) |
| `run.sh` | Creates a throwaway worktree, runs `claude -p`, copies git-ignored source files (large eBarilga geojsons, attribute caches) back to `~/projects/data`, cleans up. A failed run keeps its worktree in `~/.cache/datamn/` |
| `datamn-local-sources.{service,timer}` | systemd user units: 5th of each month, 10:00 |

Each run opens a PR "Local sources update YYYY-MM-DD" with before/after counts
and a **Decisions needed** section. It never merges or deploys.

## Install (ritz server)

Needs `CLAUDE_CODE_OAUTH_TOKEN` in `~/.config/datamn/claude.env` (shared with
`agaar-archive`; see its README) and `gh` signed in for opening PRs.

```bash
systemctl --user link ~/projects/data/tools/scheduled/local-sources/datamn-local-sources.{service,timer}
systemctl --user enable --now datamn-local-sources.timer
```

Run once now: `systemctl --user start datamn-local-sources.service`.
Logs: `~/.local/state/datamn/local-sources-YYYY-MM-DD.log`.
