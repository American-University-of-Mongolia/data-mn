# agaar.gov.mn pull log

Per-month detail (rows, validated rows, empty stations, unavailable days) is in
`raw/agaar-pulls.json`. This file records runs and what was learned.

## 2026-10-03 to 2026-10-06: initial backfill

Everything the site served, 2025-02 → 2026-10-03, all 46 catalog stations.

| | Hourly | Daily |
|---|---|---|
| First data | 2025-06-01 | 2025-02-19 |
| Rows | 395,735 | 16,972 |
| Validated rows | 114,008 | 4,284 |
| Rows with concentrations | 281,011 | 16,972 |
| Size | ~27 MB | ~0.7 MB |

- **Coverage grows over time.** Daily 2025-02 to 2025-05 has only 1–3 aimag
  stations, 2025-06 to 2025-08 has 9–17, and the UB stations start 2025-09.
  Hourly starts 2025-06. 2025-04 has no daily rows at all.
- **Hourly concentrations are missing for validated months.** The site serves
  validated hours (2025-09, 2026-01 to 2026-07, partly) with AQI only. That
  accounts for most of the ~115k hourly rows without concentrations. Use
  daily means for those months.
- **28 station-days are unavailable.** For these the server returns an SQL
  error page every time (see SKILL.md). They are listed as `unavailable_days`
  in the manifest.
- **Some stations have little or no data.** 10702 (Өндөрхаан-02) has never
  reported. 12305 starts 2026-01, and 12306, 12404 and 12803 start 2026-09.
  11404 and 11405 report rarely.
- The first run hit a local network outage during daily 2025-03. It was
  re-run on 2026-10-06; the finished months were unaffected.

## 2026-10-06: merge fix and first `--update`

- From the PR review: `--update` used to overwrite each month's CSV, so
  NAMEM validating a month would have erased its archived hourly
  concentrations. The fetcher now merges field by field and records
  `concentrations_source`. Existing files were rewritten to add that column,
  with no values changed.
- A month now counts as complete only once it is validated (or 12 months old).
  `--update` re-fetched 2025-11, 2025-12 and 2026-08 to 2026-10. There were
  0 failures, and no file has fewer rows with concentrations than before. No
  newly validated rows appeared yet.

## 2026-10-06: first scheduled run

- Re-fetched 2025-11, 2025-12 and 2026-08 to 2026-10 (hourly + daily), 0 failed. Only 2026-10 grew:
  hourly +24 rows (+24 with concentrations); everything else was unchanged in row count. No newly validated months.
  0 rows and 0 values lost. 2025-10 passed the 12-month cutoff unvalidated. The fetcher writes CRLF but the committed
  CSVs use LF, so the files were normalized to LF. Real-time quirks: 11201 NO2 down to -90.9 µg/m³ (2026-09),
  CO > 50 mg/m³ at 11403 (2026-08-31) and 10301 (2026-09-28/29), and 11404/11405 silent since 2026-09-17.

## 2026-11-02: scheduled run

- Re-fetched 2025-12, 2026-08 to 2026-10, and the new 2026-11 (hourly + daily), 0 failed. 2026-10 filled out (hourly +25,162 rows, all with
  concentrations; daily +1,056), and 2026-11 started (1,387 hourly / 80 daily rows). The other months were byte-identical. No newly validated months:
  2026-07 is still the latest validated. 2025-11 passed the 12-month cutoff unvalidated (it was skipped, last fetched 2026-10-06), and 2025-12 reaches it next run.
  0 rows and 0 values lost. One new unavailable day: daily 12304 2026-10-30. 12305, 12503 and 12603 went silent on 10-26, 10-29 and 10-30 (no data in 2026-11, nothing live).
  Real-time quirks: O3 997.5 µg/m³ at 10801 (2026-10-23 17–18h), CO flat at 0 for 140 h at 12306, and PM10 900+ at several gobi stations on 2026-10-22 (likely dust).

## 2026-12-02: scheduled run

- Re-fetched 2026-08 to 2026-11 and the new 2026-12 (hourly + daily), 0 failed. 2026-11 filled out (hourly 1,387 → 29,693 rows, all with concentrations;
  daily 80 → 1,245) and 2026-12 started (1,487 hourly / 83 daily rows). 2026-08 to 2026-10 were unchanged. No newly validated months (2026-07 is still
  the latest). 2025-12 passed the 12-month cutoff unvalidated (skipped; last fetched 2026-11-02). 0 rows and 0 values lost. 12305, 12503 and 12603 are
  back (from 11-10, 11-05, 11-03). New daily unavailable days: 10602 11-17/18, 12304 six days in Nov, 12601 11-03, 12303 12-01/02, 12501 12-02; hourly
  data exists for all of them. Catalog matches the live site (46). Real-time quirks: CO flat at 0 for 140 h at 12601 (to 11-08), negatives as usual.

## Next runs

`fetch_data.py --update`, at least monthly (see source.md). Add a dated line
here when a run finds something new (catalog changes, new error patterns,
validation catching up).
