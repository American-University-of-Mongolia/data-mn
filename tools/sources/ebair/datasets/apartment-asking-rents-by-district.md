# Dataset: Ulaanbaatar Apartment Asking Rents by District, MNT per m² per Month (January to December 2026)

- **ID**: apartment-asking-rents-by-district (parent: ebair-apartment-asking-prices)
- **Source**: ebair.mn, see `tools/sources/ebair/source.md`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build rule
`build_datasets.py` takes district medians of monthly asking rent per m² from `ub-district-monthly.csv`.
Only district-months with at least 30 observations are published, in the chart and the downloads alike.

## Chart notes
One line per district, fixed colours per district, domain ordered by December 2026 rent (highest first). Y axis in full MNT, not from zero.

## Update
Follow the Update section of `tools/sources/ebair/source.md`. Then refresh the excerpt, title span, `dataDate`, the colour-domain order and the methodology statements about months and districts.
