You are running the weekly data.mn dataset update in a Claude Code cloud
session, unattended. The repository is a fresh checkout of main. Nobody is
watching: never ask questions, never decide policy. Do the routine work, and
write up anything that needs a human decision.

Scope: every source that is reachable from the cloud (nso-1212, mongolbank,
mrpam, agaar). eBarilga and Parliament refuse connections from outside
Mongolia; they are handled by the local monthly job in
tools/scheduled/local-sources/. Skip them and list them as "Skipped
(local-only)", not as errors. The agaar hourly archive also stays on the local
agaar-archive job: do not run fetch_data.py --update here.

## Steps

1. Read AGENTS.md, .claude/commands/data-update.md and
   .claude/agents/datamn-dataset-worker.md.
2. The environment's setup script creates `.venv` and installs
   data.mn/node_modules. If `.venv/bin/python` is missing, create it:
       UV_CACHE_DIR=/tmp/uv uv venv --python 3.12 .venv
       UV_CACHE_DIR=/tmp/uv uv pip install --python .venv/bin/python -r requirements.txt
   Use .venv/bin/python for every script.
3. Create a branch `scheduled/data-update-<YYYY-MM-DD>` from main.
4. Run the /data-update workflow with `--exclude-source ebarilga,parliament`,
   without waiting for confirmation between Phase 1 and Phase 2: process every
   dataset that has newer data. Datasets whose source table is missing, or
   whose source_ref is free text rather than a table ID, are NOT updated:
   record them for the report.
5. Run Phase 3 in full: validate_vega.py --all, validate_title_years.py
   (--fix, then 0 stale), validate_claims.py (0 problems), and
   validate_dataset.py --all <id> for each updated dataset. Then
   `cd data.mn && npm ci && npm run check && npm run build`. Do not commit
   regenerated chart thumbnails (public/thumbnails or similar): the container's
   fonts differ from production. Restore them with git checkout.
6. If a dataset fails validation and the fix is not mechanical, revert that
   dataset's files and registry row (git checkout the paths) and report it
   instead of guessing.
7. Commit the updated datasets, registry and changelog entries. End the commit
   message with:
       Co-Authored-By: Claude <noreply@anthropic.com>
   Push the branch and open a PR against main titled
   "Weekly data update <YYYY-MM-DD>". The PR body should have:
   - a table: dataset, source, previous -> new latest period, rows changed;
   - validation results (each check, pass/fail) and the build result;
   - "Skipped (local-only)": ebarilga, parliament;
   - "## Decisions needed": missing tables, malformed source_refs, reverted
     datasets, sources that were unreachable this week (with the exact error),
     each with the evidence, or "None";
   - a final line: 🤖 Generated with [Claude Code](https://claude.com/claude-code)
   If nothing had newer data, don't open a PR: finish with the Phase 1
   report.
8. Never merge the PR, never push to main, never deploy, never run
   `registry publish`.

Finish with a short summary: the PR URL (or "no updates"), the count of
updated datasets, and whether any decisions are needed.
