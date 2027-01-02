# Data Update Command

Check all registered data sources for updates and process them using parallel worker agents.

## Overview

This command orchestrates dataset updates in two phases:
1. **Discovery Phase**: Check all datasets for available updates (sequential)
2. **Execution Phase**: Update datasets in parallel batches using worker agents

## Critical: Understanding Parent/Split Relationships

Datasets can be:
1. **Standalone**: No parent, no splits (simple datasets)
2. **Parent**: Has `is_parent=1`, contains splits defined in `## Splits` section
3. **Split**: Has `parent_id` pointing to parent, has `split_filter` JSON

**When updating**:
- Only check PARENT datasets (or standalone) for source updates
- When a parent updates, ALL its splits must be regenerated (handled by worker)
- Never check splits directly - they derive from parent data

---

## Phase 1: Discovery (Sequential)

### 1.1 Load Registry

```bash
cd tools && python -m registry list   # run from the repository root
```

Get all datasets that are candidates for updates:
- `auto_update=1` (enabled for automatic updates)
- Either standalone (`parent_id IS NULL AND is_parent=0`) OR parent (`is_parent=1`)
- **Skip splits** (`parent_id IS NOT NULL`) - these are updated by their parent
- **Skip deprecated datasets** (`status = 'deprecated'`) - their source is retired; see `docs/principles/url-stability.md`
- **Skip local-only sources when running in the cloud** (see below)

### 1.1b Cloud vs Local Runs

Some sources refuse connections from outside Mongolia, so they can't be
checked or fetched from a cloud session (Claude Code on the web, scheduled
cloud tasks):

| Source | From the cloud | Where it runs |
|--------|----------------|---------------|
| `nso-1212` | ✅ | cloud weekly task |
| `mongolbank` | ✅ (daily FX POST works without Playwright) | cloud weekly task |
| `mrpam` | ✅ | cloud weekly task |
| `agaar` | ✅ | cloud weekly task (the hourly **archive** stays on the local `agaar-archive` job) |
| `ebarilga` | ❌ connection reset / upstream timeout | local monthly task |
| `parliament` (`att.parliament.mn`) | ❌ 403 from the site | local monthly task |
| `ebair` | ❌ 403 from ebair's Cloudflare until ebair allows `/open-data/data-mn/` | by hand, monthly after the 2nd: see `tools/sources/ebair/source.md` |

In a cloud run, pass `--exclude-source ebarilga,parliament` (the cloud task
does this) and list both under "Skipped (local-only)" in the report instead
of as errors. The local monthly job is in `tools/scheduled/local-sources/`.

### 1.2 Check Each Dataset for Updates

For each candidate dataset, determine if an update is available.

#### For API Sources (nso-1212)

1. Read the source definition: `tools/sources/nso-1212/source.md`
2. Query the API to get the table's `updated` timestamp:
   ```
   GET https://data.1212.mn/api/v1/en/NSO/{sector}/{subsector}/
   ```
3. Find the table by its ID (e.g., `DT_NSO_0300_003V1.px`)
4. Compare API's `updated` field with dataset's `source_updated_at` in registry
5. If API timestamp is newer → update available

#### Handle Missing Tables

When checking a dataset, if the table ID (e.g., `DT_NSO_0300_003V1.px`) is NOT found in the API response:

1. **Mark as error** in the check results:
   ```python
   {
       "dataset_id": "...",
       "source_id": "nso-1212",
       "has_update": False,
       "error": "table_not_found",
       "source_ref": "DT_NSO_0400_021V1.px",
       "suggestion": None  # Will be populated by search
   }
   ```

2. **Search for similar tables** using the skill cache:
   ```bash
   # From the repository root
   cd .claude/skills/datamn-source-nso
   python3 query_api.py [keywords from dataset name]
   ```

3. **Record suggestions** if similar tables found:
   ```python
   result["suggestion"] = {
       "similar_tables": ["DT_NSO_0400_053V1.px", "DT_NSO_0400_022V1.px"],
       "reason": "Tables with 'salary' or 'wage' in name"
   }
   ```

4. **Report in Phase 1.3** with special formatting:
   ```
   ⚠️ Missing Tables (1):
     - average-salary: Table DT_NSO_0400_021V1.px not found in API
       Possible replacements:
       - DT_NSO_0400_053V1.px: Labour share of GDP (wages)
       - MONTHLY AVERAGE NOMINAL WAGES: Monthly wages by category

       Action needed: Update source_ref in registry or investigate API changes
   ```

5. **Skip these datasets** in Phase 2 execution - they require manual intervention.

#### For PDF/Web Sources (mrpam, mongolbank)

1. Read the source definition: `tools/sources/{source}/source.md`
2. Find the latest period the source publishes, without a browser where possible:
   - **MongolBank stat portal**: one `POST https://stat.mongolbank.mn/api/report/list?lang=en`
     (header `Origin: https://stat.mongolbank.mn`, body `{"parentId": 83}`) returns
     every report with its `maxdate`; match on the report ID in the dataset definition.
   - **MongolBank exchange rates**: `POST https://www.mongolbank.mn/mn/currency-rates/data?startDate=…&endDate=…`
     (header `X-Requested-With: XMLHttpRequest`) returns the latest `RATE_DATE`.
   - **MRPAM**: `python3 .claude/skills/datamn-source-mrpam/fetch_report.py --list --year {YYYY}`
     lists the monthly reports without downloading.
   - Otherwise fall back to Playwright on the source page.
3. Compare with the dataset's `data_as_of` in the registry (month precision)
4. If the source has a newer period → update available

#### Record Results

For each dataset, record:
```python
{
    "dataset_id": "nso-population-by-age-sex",
    "source_id": "nso-1212",
    "has_update": True,
    "source_updated_at": "2025-11-15T00:00:00Z",
    "source_definition_path": "tools/sources/nso-1212/source.md",
    "dataset_definition_path": "tools/sources/nso-1212/datasets/population-by-age-sex.md"
}
```

### 1.3 Report Status to User

Display a summary of findings:

```
Checking 8 datasets for updates...

Updates available (4):
  - nso-population-by-age-sex (source updated: 2025-11-15)
  - nso-gdp-quarterly (source updated: 2025-11-10)
  - mrpam-monthly-mining (new report: October 2025)
  - mongolbank-exchange-rates (source updated: 2025-11-28)

Already current (3):
  - nso-trade-balance (checked, no updates)
  - nso-employment (checked, no updates)
  - mongolbank-interest-rates (checked, no updates)

Errors (1):
  - mrpam-licensing: Could not access page (timeout)

Proceed with 4 updates? [Y/n]
```

Wait for user confirmation before proceeding.

---

## Phase 2: Parallel Execution

After user confirms, process updates using parallel worker agents.

### 2.1 Batch Datasets

Group datasets needing updates into batches of **4 workers maximum**.

Example with 7 datasets:
- Batch 1: datasets 1-4 (parallel)
- Batch 2: datasets 5-7 (parallel)

### 2.2 Spawn Worker Agents

For each batch, spawn Task agents in parallel using `subagent_type="datamn-dataset-worker"`.

**The agent file contains complete instructions** - you just need to provide parameters.

#### Worker Task Prompt

For each dataset, spawn a `datamn-dataset-worker` agent:

```
Task tool:
  subagent_type: "datamn-dataset-worker"
  prompt: |
    UPDATE existing dataset with these parameters:

    - DATASET_ID: {dataset_id}
    - SOURCE_ID: {source_id}
    - SOURCE_UPDATED_AT: {source_updated_at}
    - MODE: update (not create)

    Source definition: tools/sources/{source_id}/source.md
    Dataset definition: tools/sources/{source_id}/datasets/{dataset_id}.md

    Follow your standard workflow:
    1. Read definitions
    2. Fetch latest data
    3. Process splits (if parent)
    4. Generate charts and MDX. Update every year range in the title,
       excerpt and <VegaChart title> to the new data span (e.g. a page
       titled "(2021-2025)" whose data now reaches 2026 becomes "(2021-2026)"),
       in BOTH the EN and MN pages. Then rewrite every sentence in the
       excerpt and page prose that quotes a value for a period ("reaching
       19.1 trillion MNT in July 2026", "154,294 vehicles in 2024") from the
       NEW CSV, in BOTH languages: latest-value claims move to the new latest
       period; "peaked at X" claims must be re-derived from the data
    5. Update registry
    6. Report WORKER_RESULT
```

The agent has complete instructions in `.claude/agents/datamn-dataset-worker.md`.

#### Spawning Parallel Tasks

**IMPORTANT**: Send all Task tool calls for a batch in a SINGLE message to ensure parallel execution.

Example for a batch of 4:

```
Use Task tool 4 times in ONE message:

Task 1: subagent_type="general-purpose", description="Update nso-population-by-age-sex"
  [Worker prompt for dataset 1]

Task 2: subagent_type="general-purpose", description="Update nso-gdp-quarterly"
  [Worker prompt for dataset 2]

Task 3: subagent_type="general-purpose", description="Update mrpam-monthly-mining"
  [Worker prompt for dataset 3]

Task 4: subagent_type="general-purpose", description="Update mongolbank-exchange-rates"
  [Worker prompt for dataset 4]
```

### 2.3 Collect Results

Each worker returns a structured WORKER_RESULT. Parse these results:

**Success example:**
```json
{
  "dataset_id": "nso-population-by-age-sex",
  "status": "success",
  "new_version": 3,
  "row_count": 2880,
  "rows_changed": 48,
  "splits_updated": ["population-total", "population-pyramid", "population-by-sex"],
  "files_generated": [...]
}
```

**Error example:**
```json
{
  "dataset_id": "mrpam-monthly-mining",
  "status": "error",
  "failed_at_step": "Step 4: Fetch Data",
  "error_message": "PDF table structure changed",
  "suggestion": "Update extraction instructions in dataset definition"
}
```

### 2.4 Process Next Batch

If more datasets remain, spawn the next batch of up to 4 workers.
Continue until all batches are complete.

---

## Phase 3: Validation & Summary

### 3.1 Validate All Charts

**CRITICAL**: After all workers complete, validate all generated charts:

```bash
cd data.mn && python3 ../tools/scripts/validate_vega.py --all
```

**Do NOT proceed if the validator reports errors.** Fix all errors before finishing.

### 3.1b Check Title Year Ranges

Refreshed data usually extends the year range, and titles like "(2021-2025)"
or excerpts like "January 2016 to February 2026" go stale. Rewrite spans that
clearly cover the series, then review the rest. `--fix` only moves the span:
also update any latest-value sentence beside it ("stood at X in Q3 2025") from
the new CSV. `validate_dataset.py --all` fails on stale spans.

```bash
python3 tools/scripts/validate_title_years.py --fix
python3 tools/scripts/validate_title_years.py   # must report 0 stale
```

`REVIEW` lines are ranges the data doesn't span (baselines like 1981-2010,
chart sub-periods, or a wrong start year). Check each and fix the wrong ones
by hand.

### 3.1c Check Numeric Claims

Excerpts and prose quote values ("stood at -45,715 million USD in Q2 2026").
After a refresh they lag the data or no longer match revised numbers:

```bash
python3 tools/scripts/validate_claims.py   # must report 0 problems
```

- `STALE`: the sentence's newest period is older than the data. Rewrite it
  with the latest value, or reword as historical ("peaked at ... in 2024").
- `MISMATCH`: the quoted number isn't in the CSV for that period. Look the
  value up in the CSV and correct it; never edit the number to make the
  check pass without confirming it.

`validate_dataset.py --all` fails on either. Numbers are compared with unit
scaling ("12.4 trillion" vs 12,415 billion) and hedges ("over", "about",
"орчим", "гаруй") widen the tolerance; percentages and small counts aren't checked.

### 3.2 Display Final Summary

```
=== Update Complete ===

Successful (3/4):
  nso-population-by-age-sex: v3
    - 2880 rows (48 new)
    - Splits updated: population-total, population-pyramid, population-by-sex
    - 6 MDX pages, 3 charts, 3 CSVs generated

  nso-gdp-quarterly: v5
    - 240 rows (4 new)
    - 2 MDX pages, 1 chart, 1 CSV generated

  mongolbank-exchange-rates: v12
    - 3650 rows (30 new)
    - 2 MDX pages, 1 chart, 1 CSV generated

Failed (1/4):
  mrpam-monthly-mining
    - Error at: Step 4 (Fetch Data)
    - Reason: PDF table structure changed on page 3
    - Suggestion: Update tools/sources/mrpam/datasets/monthly-mining-stats.md

Chart Validation: PASSED (5 charts validated)

Files Generated:
  - 10 MDX pages (5 EN, 5 MN)
  - 5 Vega-Lite chart specs
  - 5 CSV files
  - 5 XLSX files

Next Steps:
  1. Review failed dataset definition
  2. Create changelog entries for updated datasets
  3. Preview changes: cd data.mn && npm run dev
  4. Build site: cd data.mn && npm run build
  5. Deploy: kamal deploy
```

---

## Creating Changelog Entries

**IMPORTANT**: After successfully updating datasets, create changelog entries to document significant changes.

### When to Create Changelog Entries for Updates

Create a changelog entry when:
- **Major data updates**: New data covering multiple months/quarters/years
- **Structural changes**: New variables, changed categories, extended time range
- **Data quality improvements**: Corrections, revisions, or restatements
- **Source changes**: Dataset now uses a different or additional source

**Skip changelog entries for:**
- Minor routine updates (adding 1-2 recent data points)
- Automated monthly/quarterly updates without significant changes
- Technical fixes that don't affect data content

### Changelog Entry Template for Updates

Create two MDX files (one for each language):

**File names:**
- English: `data.mn/src/data/changelog/en/{YYYY-MM-DD}-{dataset-id}.mdx`
- Mongolian: `data.mn/src/data/changelog/mn/{YYYY-MM-DD}-{dataset-id}.mdx`

Use today's date in YYYY-MM-DD format.

**Template content (identical for both EN and MN files):**

```mdx
---
date: {YYYY-MM-DD}
action: updated
dataset_id: {dataset-id}
dataset_name_en: {English dataset title}
dataset_name_mn: {Mongolian dataset title}
description_en: {1-2 sentence English description of what changed, what's new, or what was improved}
description_mn: {1-2 sentence Mongolian description of what changed, what's new, or what was improved}
source: {Source name, e.g., "National Statistics Office"}
version: {new version number}
---
```

### Example Changelog Entry for Update

**File: `data.mn/src/data/changelog/en/2025-12-05-gdp-quarterly.mdx`**
**File: `data.mn/src/data/changelog/mn/2025-12-05-gdp-quarterly.mdx`**

```mdx
---
date: 2025-12-05
action: updated
dataset_id: gdp-quarterly
dataset_name_en: Mongolia Quarterly GDP (2000-2024)
dataset_name_mn: Монгол Улсын улирлын ДНБ (2000-2024)
description_en: Updated with Q3 2024 data from Bank of Mongolia. Added year-over-year growth rate calculations and extended historical coverage back to 2000.
description_mn: Монголбанкнаас авсан 2024 оны 3-р улирлын өгөгдлөөр шинэчлэв. Өмнөх оны мөн үеэс өссөн хурдыг нэмж тооцоолж, түүхэн өгөгдлийг 2000 он хүртэл сунгав.
source: Bank of Mongolia
version: 5
---
```

### Notes

- The frontmatter is identical in both language files
- Version number should match the new version in the registry
- Focus on what's **new or changed**, not a full dataset description
- For split datasets, create ONE changelog entry for the parent dataset
- See `data.mn/CHANGELOG_TEMPLATE.md` for complete documentation

---

## Error Handling

### Worker Failures

- Workers are independent - one failure doesn't affect others
- Failed workers report detailed errors
- Orchestrator collects all results before showing summary
- No registry updates occur for failed datasets (atomic per-dataset)

### Discovery Errors

If a source cannot be checked during discovery:
- Log the error
- Skip that dataset
- Continue checking others
- Report in summary

### Missing Source Tables

If a dataset's source table no longer exists in the API:
- This is NOT an automatic retry situation
- User must investigate: was the table renamed, removed, or restructured?
- Use `datamn-source-nso` skill to search for replacement tables
- Update the dataset's `source_ref` in the registry once resolved
- Consider refreshing the skill cache: `python3 query_api.py --refresh`

### Table Replacement Process

When a source table is renamed or restructured (e.g., `DT_NSO_0400_021V1.px` → `DT_NSO_0400_022V1.px`):

1. **Keep the old version** - The version history preserves all previous data
2. **Find the replacement** using the skill:
   ```bash
   # From the repository root
   cd .claude/skills/datamn-source-nso
   python3 query_api.py [keywords]  # e.g., "salary wages"
   ```
3. **Update the registry** with new source_ref
4. **Log the replacement** in activity_log with message:
   ```
   TABLE REPLACED: Old source X no longer exists. Replaced with Y.
   Note: [any data differences, e.g., time range changes]
   ```
5. **Re-fetch and regenerate** the dataset with new source

**Important**: Document any data loss (e.g., "Lost 1995-2000 data, now starts 2001") in the activity log for audit trail.

### Retry Option

After showing summary, offer:
```
Would you like to retry failed datasets? [y/N]
```

If yes, spawn new workers for failed datasets only.

---

## Command Options

Parse these from user input if provided:

- `--source {source_id}` - Only check/update datasets from this source
- `--exclude-source {id,id}` - Skip these sources (cloud runs: `ebarilga,parliament`)
- `--dataset {dataset_id}` - Only check/update this specific dataset
- `--dry-run` - Check for updates but don't fetch/process. Writes nothing,
  not even `check` rows in the activity log
- `--force` - Re-fetch even if no updates detected
- `--batch-size {n}` - Override default batch size of 4

Examples:
```
/data-update --source nso-1212
/data-update --dataset nso-population-by-age-sex --force
/data-update --dry-run
```

---

## Activity Logging

All operations are logged to the registry's activity_log table:

- Discovery: `action='check'` for each dataset checked (not in `--dry-run`)
- Updates: Workers log their own `action='update'` entries
- Errors: `action='error'` with details

---

## Notes

- Run from the repository root
- Safe to run multiple times (idempotent)
- Workers have access to all tools (Bash, Read, Write, Playwright MCP, etc.)
- Typical update cycle: 5-15 minutes depending on number of datasets
- Maximum parallel workers: 4 (conservative limit for stability)
- Uses skills: `datamn-registry`, `datamn-source-nso`, `datamn-chart-vega`, `datamn-page-mdx` (translations), `datamn-transform-split` (CSV/XLSX)
- Spawns `datamn-dataset-worker` agents for parallel updates (see `.claude/agents/datamn-dataset-worker.md`)
- **Always validate charts** before completing the update
