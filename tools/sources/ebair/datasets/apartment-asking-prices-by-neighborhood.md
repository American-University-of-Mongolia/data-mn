# Dataset: Ulaanbaatar Apartment Asking Prices by Neighborhood

- **ID**: apartment-asking-prices-by-neighborhood (split of `ebair-apartment-asking-prices`)
- **Source**: ebair.mn (`ebair`), see `tools/sources/ebair/source.md`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build rule
`build_datasets.py` takes `ub-neighborhood-12m.csv` (12-month pooled medians).
Downloads keep neighborhoods with 10+ sale observations; rent and yield are blank below 10 rent observations.
The chart keeps the 25 with the most sale observations.

## Chart
Horizontal bars sorted by price, coloured by district (explicit domain: re-check which districts are in the chart CSV).

## Update
Follow "Update" in `tools/sources/ebair/source.md`. Then re-check the excerpt names, values and counts (25, 82).
