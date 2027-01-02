# Dataset: Ulaanbaatar Apartment Asking Price Index

- **ID**: apartment-asking-price-index-ulaanbaatar
- **Source**: ebair.mn (`ebair`), parent `ebair-apartment-asking-prices`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build
`build_datasets.py` takes `price_index_jan2026_100` from `ub-citywide-monthly.csv`, from January 2026.
The chart CSV adds sale observation counts; the download (`-all-`) files hold month and index only.

## Chart
Single line with a dashed rule at 100 (inline data layer); y axis does not start at zero.

## Update
See `tools/sources/ebair/source.md`. Then refresh the title range, excerpt and `dataDate` in both MDX pages.
