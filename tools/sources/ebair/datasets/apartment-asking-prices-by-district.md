# Dataset: Ulaanbaatar Apartment Asking Prices by District, MNT per m²

- **ID**: apartment-asking-prices-by-district (split of `ebair-apartment-asking-prices`)
- **Source**: ebair.mn, see `tools/sources/ebair/source.md`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build rule
`districts()` in `build_datasets.py`: monthly median sale asking price per district from January 2026.
Only district-months with at least 30 observations are published, in the chart and the downloads alike.

## Chart
Multi-line by district, fixed colour per district; legend order is the December 2026 price, highest first (same in MN).
Re-check that order and the excerpt on each refresh.

## Update
Follow "Update" in `tools/sources/ebair/source.md`.
