# Dataset: Ulaanbaatar Apartment Asking Prices (ebair.mn raw files)

## Identification
- **ID**: ebair-apartment-asking-prices (parent, no page)
- **Source**: ebair.mn, see `tools/sources/ebair/source.md` for licence, attribution, method and publication rules
- **Category**: Prices & Inflation / Үнэ ба инфляци
- **Related**: `apartment-prices-ulaanbaatar` (NSO monthly averages for new and old apartments in six central districts). That one is an official average; this one is a median of listings with finer geography.

## Files (`tools/sources/ebair/raw/`)
| File | One row per | Used by splits |
|---|---|---|
| `ub-citywide-monthly.csv` | month | 1, 2 |
| `ub-district-monthly.csv` | district and month | 3-6 |
| `ub-neighborhood-12m.csv` | neighborhood, 12-month window | 7 |
| `ub-complex-12m.csv` | complex, 12-month window | 8 |
| `ub-complex-monthly.csv` | complex and month | none: most complexes have under 10 observations a month |

## Splits
1. `apartment-asking-prices-ulaanbaatar` — Ulaanbaatar Apartment Asking Prices, MNT per m²
2. `apartment-asking-price-index-ulaanbaatar` — Ulaanbaatar Apartment Asking Price Index, January 2026 = 100
3. `apartment-asking-prices-by-district` — Ulaanbaatar Apartment Asking Prices by District, MNT per m²
4. `apartment-asking-rents-by-district` — Ulaanbaatar Apartment Asking Rents by District, MNT per m² per Month
5. `apartment-rental-yield-by-district` — Ulaanbaatar Gross Rental Yield on Apartments by District, %
6. `apartment-active-listings-by-district` — Active Apartment Listings on ebair.mn by District, Number of Listings
7. `apartment-asking-prices-by-neighborhood` — Ulaanbaatar Apartment Asking Prices by Neighborhood, MNT per m²
8. `apartment-asking-prices-by-complex` — Ulaanbaatar Apartment Asking Prices by Residential Complex, MNT per m²

All are built by `tools/sources/ebair/build_datasets.py`.
