# ebair.mn - Ulaanbaatar Apartment Asking Prices

## Source Information

- **ID**: `ebair`
- **Name**: ebair.mn
- **URL**: https://www.ebair.mn
- **Type**: CSV files at fixed URLs (`https://images.ebair.mn/open-data/data-mn/`)
- **Update Frequency**: monthly, on the 2nd; every file carries the full revised history
- **Language**: bilingual names (English and Mongolian columns)
- **License**: CC BY 4.0. ebair also gave Data.mn written permission (email, 2 January 2027) to republish, chart and offer the data as CSV and Excel in both languages.
- **Attribution (required on every page)**: `Source: ebair.mn — Ulaanbaatar Residential Asking-Price Dataset (CC BY 4.0), https://www.ebair.mn/en/price-index`
- **Contact**: info@ebair.mn

Use only these files. Do not scrape the ebair site: its terms (section 8) prohibit automated harvesting.

## Update

```bash
python3 tools/sources/ebair/fetch_data.py
python3 tools/sources/ebair/build_datasets.py
# then, per dataset: delete the old XLSX and run
python3 tools/scripts/rebuild_downloads.py --dataset <id> --apply
```

Then refresh titles, excerpts and `dataDate` from the new CSVs, and the
registry (`register.py`).

**Known blocker (2 January 2027):** ebair's Cloudflare answers 403 to requests
from Claude Code cloud sessions, for every path on the domain. Until ebair
allows `/open-data/data-mn/`, save the five files in a browser and run
`fetch_data.py --from-dir DIR`. Do not disguise the client to get past it.

## What the numbers are

- **Asking prices** from listings, never completed sales. Label them that way.
- Medians of MNT per m² over deduplicated listings: reposts of the same unit in
  one calendar month count once. A unit listed in three months counts three times.
- Kept by ebair: apartments of 15-400 m²; sale prices of 1.5-20 million MNT/m²;
  rents of 10,000-200,000 MNT/m² per month.
- `price_index` compares like with like (same complex and room count), so it is
  less affected by the listing mix than the medians are. ebair's method note calls
  it "repeat-cell hedonic".
- 12-month files pool listings from the whole window.

## Publication rules

| Rule | Value | Why |
|---|---|---|
| Monthly series start | January 2026 | Sale observations were 26-131 a month in 2025; the index rose 8% in May 2025 on 27 observations |
| Index base | January 2026 = 100 (`price_index_jan2026_100`) | Same reason; suggested by ebair |
| Minimum observations | 10 | Agreed with ebair; no median below it is published (the count itself can be) |
| Minimum for a district-month | 30 | Early-2026 district medians swing by 20-40% on 10-20 listings (Khan-Uul rent: 57,550 in January on 14 listings, 38,961 in April on 75) |
| District rental yield | `rent x 12 / price x 100` from the two district medians | ebair supplies yield only in the 12-month files; same formula |

Constants are at the top of `build_datasets.py`.

## Checked on 2 January 2027

- **October 2026 holds 47% of all sale observations** (18,583 of 39,753 since April 2025; 39,175 in 2026). It looks
  like broader collection (the cause is not confirmed by ebair), not a different market: district shares match
  neighbouring months (Khan-Uul 40%, 40% in August), and across the 71 complexes
  with 10+ observations in both August and October the median price ratio is 1.00.
  It does carry about half the weight in the 12-month medians. Counts are
  therefore not a measure of market activity, so don't chart them as one.
- **The citywide rent median falls 25% from January to December 2026** (48,958 to
  36,667). January rests on 66 observations and February on 57. Comparing
  complexes with themselves gives roughly half that fall, on even fewer
  observations. Don't report it as a 25% rent decline.
- **Active listings by neighborhood and complex are not published.** 37 of 104
  neighborhoods show zero, including Marshall Town (1,352 sale observations), so
  the zeros look like a matching gap. District counts don't have this pattern.
- Active listings exist for the latest month only. `build_datasets.py` saves each
  month's snapshot in `derived/active-listings-history.csv`.
- Over all months, summed districts fall 96 sale observations short of the citywide file (listings
  without a district).
- 16 English complex names are used by two complexes each; `complex_id` is the key.

## Datasets

Parent: `ebair-apartment-asking-prices` (the raw files). Splits are listed in
`datasets/ebair-apartment-asking-prices.md`.
