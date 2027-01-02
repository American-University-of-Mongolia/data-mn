# Dataset: Ulaanbaatar Apartment Asking Prices by Residential Complex, MNT per m² (January to December 2026)

- **ID**: apartment-asking-prices-by-complex (split of `ebair-apartment-asking-prices`)
- **Source**: ebair.mn, see `tools/sources/ebair/source.md`
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build rule
Built by `build_datasets.py` from the 12-month complex file: complexes with 10+ sale observations;
rent and gross rental yield blank below 10 rental observations. The chart CSV drops complexes without a year built.

## Chart
Scatter of asking price by year built, fixed colour per district. Missing rent, yield and neighborhood
show as a dash in tooltips. Re-check the excerpt counts, middle value and the "six without a year" note on each refresh.

## Update
Follow "Update" in `tools/sources/ebair/source.md`.
