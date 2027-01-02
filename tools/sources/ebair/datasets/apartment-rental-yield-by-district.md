# Dataset: Ulaanbaatar Gross Rental Yield on Apartments by District, % (January to December 2026)

- **ID**: apartment-rental-yield-by-district (parent: ebair-apartment-asking-prices)
- **Source**: ebair.mn, see `tools/sources/ebair/source.md`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build rule
`build_datasets.py` computes `median rent per m² x 12 / median price per m² x 100` from `ub-district-monthly.csv` district medians.
Only district-months with at least 30 sale and 30 rent observations are published, in the chart and the downloads alike.

## Chart notes
One line per district, fixed colours per district, domain ordered by December 2026 yield (highest first). Y axis in %, not from zero.

## Update
Follow the Update section of `tools/sources/ebair/source.md`. Then refresh the excerpt, title span, `dataDate` and the colour-domain order.
