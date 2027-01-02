# apartment-asking-prices-ulaanbaatar

- **ID**: `apartment-asking-prices-ulaanbaatar`
- **Source**: `ebair` (parent `ebair-apartment-asking-prices`)
- **Category**: Prices & Inflation / Үнэ ба инфляци

## Build

`build_datasets.py` takes the citywide monthly file from January 2026: chart CSV has the
median asking price per m² and sale observations; the download adds median asking rent
and rent observations.

## Chart

Single-series line by month, y axis not from zero. The median depends on the listing mix;
do not describe the rent series as a decline (early months have few listings).

## Update

Follow `tools/sources/ebair/source.md`, then rewrite the title, excerpt and `dataDate`.
