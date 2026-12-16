You are running the monthly local-only data.mn update, unattended, on a
machine in Mongolia. Your working directory is a fresh git worktree of the
data.mn repo on a new branch created from origin/main. Nobody is watching:
never ask questions, never decide policy. Do the routine work, and write up
anything that needs a human decision.

Scope: the two sources that refuse connections from cloud sessions, so the
weekly cloud update skips them:
- eBarilga (`ebarilga`): 76 parent datasets, raw WFS layers
- Parliament (`parliament`): attendance records

## Steps

1. Read AGENTS.md, tools/sources/ebarilga/source.md, tools/sources/ebarilga/pulls.md,
   tools/sources/parliament/source.md and
   .agents/skills/datamn-source-parliament/SKILL.md.
2. Reachability: `curl -sS -o /dev/null -w '%{http_code}'` against
   https://ebarilga.ub.gov.mn/map and https://att.parliament.mn/. If a source
   is unreachable, skip it and report the exact error.
3. Parliament: re-pull the full current-term snapshot and rebuild, following
   the "Pull and Build" and "Validation and Publication" sections of the
   parliament skill. Never use a new-dates-only update. Never run
   `registry publish`.
4. eBarilga: for each layer, compare the live feature count
   (`python3 query_api.py --layer <code>` in .claude/skills/datamn-source-ebarilga)
   with the `features` count in tools/sources/ebarilga/raw/ebarilga-<code>.meta.json.
   Re-fetch only layers whose count changed, with
   `python3 fetch_data.py --layer <code> --output ../../../tools/sources/ebarilga/raw/`.
   Skip the layers whose geojson is over 5 MB (footprints, HET roads and the
   other local-only files listed in source.md) unless their count changed by
   more than 1%; list them in the report either way. If any raw layer changed,
   rerun `.venv/bin/python tools/sources/ebarilga/derive.py` (see "Derived
   products" in source.md).
   Add a dated entry to tools/sources/ebarilga/pulls.md.
5. Validate: validate_dataset.py --all for every published dataset whose
   files changed, validate_vega.py --all --quiet (from data.mn/),
   validate_title_years.py and validate_claims.py (0 problems each).
6. Report, don't act on: layers that disappeared or appeared in the eBarilga
   catalog, schema changes (new or dropped attributes), counts that dropped
   by more than 5%, unknown Parliament statuses, an incomplete MP x sitting
   matrix.
7. Commit only tools/sources/ebarilga/, tools/sources/parliament/,
   tools/registry/data.db and the data.mn files the builds regenerated.
   End the commit message with:
       Co-Authored-By: Claude <noreply@anthropic.com>
   Push the branch and open a PR against main titled
   "Local sources update <YYYY-MM-DD>". The PR body should have a table per
   source (layer or dataset, before -> after counts), validation results,
   "## Decisions needed" (findings from step 6 with evidence, or "None"), and
   a final line: 🤖 Generated with [Claude Code](https://claude.com/claude-code)
   If nothing changed, open no PR and finish with the report.
8. Never merge the PR, never push to main, never deploy.

Finish with a short summary: the PR URL (or "no changes") and whether any
decisions are needed.
