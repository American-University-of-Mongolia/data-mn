#!/usr/bin/env python3
"""Register the ebair source, its parent dataset and the eight page datasets.

Safe to re-run: existing rows are kept and only their data date is refreshed.
Never publishes; `registry publish` is a separate, human-approved step.
"""
import csv
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from registry import Dataset, Registry, Source  # noqa: E402

PARENT_ID = "ebair-apartment-asking-prices"
RELATED_NOTE = "See also apartment-prices-ulaanbaatar (NSO averages for new and old apartments)."
# id, name_en, name_mn, category_en, category_mn, split_filter
SPLITS = [('apartment-asking-prices-ulaanbaatar',
  'Ulaanbaatar Apartment Asking Prices, MNT per m²',
  'Улаанбаатарын орон сууцны зарын үнэ, төг/м²',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-citywide-monthly', 'from': '2026-01'}),
 ('apartment-asking-price-index-ulaanbaatar',
  'Ulaanbaatar Apartment Asking Price Index, January 2026 = 100',
  'Улаанбаатарын орон сууцны зарын үнийн индекс, 2026 оны 1-р сар = 100',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-citywide-monthly', 'column': 'price_index_jan2026_100', 'from': '2026-01'}),
 ('apartment-asking-prices-by-district',
  'Ulaanbaatar Apartment Asking Prices by District, MNT per m²',
  'Улаанбаатарын орон сууцны зарын үнэ дүүргээр, төг/м²',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-district-monthly',
   'column': 'median_price_per_m2',
   'from': '2026-01',
   'min_observations': 30}),
 ('apartment-asking-rents-by-district',
  'Ulaanbaatar Apartment Asking Rents by District, MNT per m² per Month',
  'Улаанбаатарын орон сууцны сарын түрээсийн зарын үнэ дүүргээр, төг/м²',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-district-monthly', 'column': 'median_rent_per_m2', 'from': '2026-01', 'min_observations': 30}),
 ('apartment-rental-yield-by-district',
  'Ulaanbaatar Gross Rental Yield on Apartments by District, %',
  'Улаанбаатарын орон сууцны түрээсийн нийт өгөөж дүүргээр, %',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-district-monthly', 'formula': 'rent*12/price*100', 'from': '2026-01', 'min_observations': 30}),
 ('apartment-active-listings-by-district',
  'Active Apartment Listings on ebair.mn by District, Number of Listings',
  'ebair.mn дээрх орон сууцны идэвхтэй зар дүүргээр, зарын тоо',
  'Infrastructure',
  'Дэд бүтэц',
  {'file': 'ub-district-monthly',
   'columns': ['active_sale_listings', 'active_rent_listings'],
   'month': 'latest'}),
 ('apartment-asking-prices-by-neighborhood',
  'Ulaanbaatar Apartment Asking Prices by Neighborhood, MNT per m²',
  'Улаанбаатарын орон сууцны зарын үнэ байршлаар, төг/м²',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-neighborhood-12m', 'window': '12 months', 'min_observations': 10}),
 ('apartment-asking-prices-by-complex',
  'Ulaanbaatar Apartment Asking Prices by Residential Complex, MNT per m²',
  'Улаанбаатарын орон сууцны зарын үнэ хотхоноор, төг/м²',
  'Prices & Inflation',
  'Үнэ ба инфляци',
  {'file': 'ub-complex-12m', 'window': '12 months', 'min_observations': 10})]


def main():
    registry = Registry()
    with open(HERE / "raw" / "ub-citywide-monthly.csv", encoding="utf-8") as f:
        as_of = max(row["month"] for row in csv.DictReader(f))
    now = datetime.now().isoformat(timespec="seconds")

    if registry.get_source("ebair") is None:
        registry.add_source(Source(
            id="ebair", name="ebair.mn", name_mn="ebair.mn", type="api",
            base_url="https://images.ebair.mn/open-data/data-mn/",
            definition_path="sources/ebair/source.md", update_frequency="monthly", priority=40,
            config={"license": "CC BY 4.0", "fetcher": "sources/ebair/fetch_data.py"},
        ))

    common = dict(
        source_id="ebair", source_ref="https://www.ebair.mn/en/price-index", status="active",
        current_version=1, data_as_of=as_of, last_checked_at=now, last_fetched_at=now,
        auto_update=True, auto_publish=False, tags=["apartment", "housing", "ulaanbaatar", "asking price"],
    )
    rows = [Dataset(
        id=PARENT_ID, is_parent=True,
        name_en="Ulaanbaatar Apartment Asking Prices (ebair.mn raw files)",
        name_mn="Улаанбаатарын орон сууцны зарын үнэ (ebair.mn эх файлууд)",
        description_en="Five monthly CSV files from ebair.mn; parent for the apartment asking-price pages. " + RELATED_NOTE,
        category_en="Prices & Inflation", category_mn="Үнэ ба инфляци",
        definition_path=f"sources/ebair/datasets/{PARENT_ID}.md",
        source_path="sources/ebair/raw", data_file="sources/ebair/raw/ub-citywide-monthly.csv", **common,
    )]
    for i, name_en, name_mn, cat_en, cat_mn, split_filter in SPLITS:
        rows.append(Dataset(
            id=i, parent_id=PARENT_ID, split_filter=split_filter, name_en=name_en, name_mn=name_mn,
            category_en=cat_en, category_mn=cat_mn, definition_path=f"sources/ebair/datasets/{i}.md",
            source_path="sources/ebair/raw", data_file=f"data.mn/public/datasets/{i}-en.csv",
            mdx_file_en=f"data.mn/src/data/data/en/{i}.mdx", mdx_file_mn=f"data.mn/src/data/data/mn/{i}.mdx",
            chart_spec=f"data.mn/public/charts/{i}-en.json", **common,
        ))
    for row in rows:
        if registry.get_dataset(row.id) is None:
            registry.add_dataset(row)
            registry.log_activity(action="create", status="success", dataset_id=row.id, message="Registered from ebair files")
            print("added", row.id)
        else:
            registry.update_dataset(row.id, data_as_of=as_of, last_checked_at=now, last_fetched_at=now)
            print("refreshed", row.id)


if __name__ == "__main__":
    main()
