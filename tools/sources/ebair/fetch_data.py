#!/usr/bin/env python3
"""Download ebair.mn's monthly open-data files into raw/.

ebair refreshes the same fixed URLs on the 2nd of each month, and every file
carries the full revised history, so each run replaces the previous copy.

    python3 tools/sources/ebair/fetch_data.py                  # download
    python3 tools/sources/ebair/fetch_data.py --from-dir DIR   # use files saved by hand

Nothing in raw/ is replaced unless every file passes its checks.
"""
import argparse
import io
import sys
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
BASE = "https://images.ebair.mn/open-data/data-mn/"
OBS = ["sale_observations", "rent_observations"]
MEDIANS = ["median_price_per_m2", "median_rent_per_m2"]
# file -> columns the build depends on
FILES = {
    "ub-citywide-monthly.csv": ["month", *MEDIANS, "price_index", "price_index_jan2026_100", *OBS],
    "ub-district-monthly.csv": ["month", "district_en", "district_mn", *MEDIANS, *OBS,
                                "active_sale_listings", "active_rent_listings"],
    "ub-complex-monthly.csv": ["month", "complex_id", *MEDIANS, *OBS],
    "ub-neighborhood-12m.csv": ["window_start", "window_end", "name_en", "name_mn", "district_en",
                                "district_mn", *MEDIANS, "gross_rental_yield_pct",
                                "sale_observations_12m", "rent_observations_12m"],
    "ub-complex-12m.csv": ["window_start", "window_end", "complex_id", "name_en", "name_mn",
                           "district_en", "district_mn", "khoroo", "neighborhood_en",
                           "neighborhood_mn", "year_built", *MEDIANS, "gross_rental_yield_pct",
                           "sale_observations_12m", "rent_observations_12m"],
}


def read(name, from_dir):
    if from_dir:
        return (from_dir / name).read_bytes()
    r = requests.get(BASE + name, timeout=60)
    if r.status_code == 403 and "cloudflare" in r.headers.get("server", "").lower():
        sys.exit(f"{name}: blocked by ebair's Cloudflare (403, ray {r.headers.get('cf-ray')}).\n"
                 "Ask info@ebair.mn to allow /open-data/data-mn/, or save the files by hand "
                 "and use --from-dir. Do not disguise the client.")
    r.raise_for_status()
    return r.content


def check(name, body):
    try:
        df = pd.read_csv(io.BytesIO(body))
    except ValueError as e:
        sys.exit(f"{name}: not a CSV ({e})")
    missing = [c for c in FILES[name] if c not in df.columns]
    if missing or df.empty:
        sys.exit(f"{name}: unexpected content (missing columns {missing}, {len(df)} rows)")
    old = RAW / name
    key = "month" if "month" in df.columns else "window_end"
    if old.exists() and df[key].max() < pd.read_csv(old)[key].max():
        sys.exit(f"{name}: older than the copy in raw/ ({df[key].max()})")
    return df[key].max()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-dir", type=Path, help="folder holding the five CSVs under their original names")
    args = ap.parse_args()
    bodies = {name: read(name, args.from_dir) for name in FILES}
    latest = {name: check(name, body) for name, body in bodies.items()}
    if len(set(latest.values())) != 1:
        sys.exit(f"files cover different periods: {latest}")
    RAW.mkdir(exist_ok=True)
    for name, body in bodies.items():
        changed = not (RAW / name).exists() or (RAW / name).read_bytes() != body
        (RAW / name).write_bytes(body)
        print(f"{name}: to {latest[name]}, {'updated' if changed else 'unchanged'}")


if __name__ == "__main__":
    main()
