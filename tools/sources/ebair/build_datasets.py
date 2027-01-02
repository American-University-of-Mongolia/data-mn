#!/usr/bin/env python3
"""Build the eight ebair page datasets from raw/.

Writes data.mn/public/datasets/{id}-{en,mn}.csv (charts) and
{id}-all-{en,mn}.csv (downloads). Run fetch_data.py first; afterwards run
tools/scripts/rebuild_downloads.py for each dataset to refresh the XLSX.

Rules (reasons in source.md):
  START       monthly series begin here; 2025 samples are too thin
  MIN_OBS     citywide, neighborhood and complex figures need this many observations
  DISTRICT_MIN_OBS  district-months need more, because they swing widely on 10-20
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
OUT = HERE.parents[2] / "data.mn" / "public" / "datasets"
LISTINGS_HISTORY = HERE / "derived" / "active-listings-history.csv"

START = "2026-01"
MIN_OBS = 10
DISTRICT_MIN_OBS = 30
CHART_NEIGHBORHOODS = 25

PRICE, RENT = "median_price_per_m2", "median_rent_per_m2"
SALE_N, RENT_N = "sale_observations", "rent_observations"

MN = {
    "month": "сар", "district": "дүүрэг", "indicator": "үзүүлэлт", "value": "утга",
    "price_mnt_per_m2": "үнэ_төг_м2", "rent_mnt_per_m2": "түрээс_төг_м2",
    "price_index": "үнийн_индекс", "gross_rental_yield_pct": "түрээсийн_өгөөж_хувь",
    "observations": "ажиглалтын_тоо", "sale_observations": "зарах_ажиглалтын_тоо",
    "rent_observations": "түрээсийн_ажиглалтын_тоо", "listing_type": "зарын_төрөл",
    "active_listings": "идэвхтэй_зар", "neighborhood": "байршил", "complex": "хотхон",
    "complex_id": "хотхоны_id", "khoroo": "хороо", "year_built": "ашиглалтад_орсон_он",
}
LABELS = {
    "Median asking price (MNT per m²)": "Зарын үнийн медиан (төг/м²)",
    "Median asking rent (MNT per m² per month)": "Сарын түрээсийн зарын үнийн медиан (төг/м²)",
    "Sale observations": "Зарах зарын ажиглалтын тоо",
    "Rent observations": "Түрээсийн зарын ажиглалтын тоо",
    "For sale": "Зарах", "For rent": "Түрээслэх",
}


def write(dataset_id, df, chart=None, translate=()):
    """Write both languages. `{col}_mn` columns hold the Mongolian labels."""
    for suffix, frame in (("", df if chart is None else chart), ("-all", df)):
        en = frame[[c for c in frame.columns if not c.endswith("_mn")]]
        mn = en.copy()
        for c in en.columns:
            if c + "_mn" in frame.columns:
                mn[c] = frame[c + "_mn"]
            elif c in translate:
                mn[c] = en[c].map(LABELS)
        mn.columns = [MN[c] for c in en.columns]
        for lang, out in (("en", en), ("mn", mn)):
            out.to_csv(OUT / f"{dataset_id}{suffix}-{lang}.csv", index=False, lineterminator="\n")
    print(f"{dataset_id}: {len(df)} rows, {len(df if chart is None else chart)} charted")


def first_day(frame):
    return frame.assign(month=frame["month"] + "-01")


def citywide():
    t = first_day(pd.read_csv(RAW / "ub-citywide-monthly.csv").query("month >= @START"))
    assert t[[SALE_N, RENT_N]].min().min() >= MIN_OBS
    names = dict(zip([PRICE, RENT, SALE_N, RENT_N], LABELS))
    long = t.melt("month", list(names), "indicator", "value")
    long["indicator"] = pd.Categorical(long["indicator"].map(names), list(names.values()))
    long = long.sort_values(["month", "indicator"]).astype({"indicator": str})
    chart = t[["month", PRICE, SALE_N]].set_axis(["month", "price_mnt_per_m2", "observations"], axis=1)
    write("apartment-asking-prices-ulaanbaatar", long, chart, translate=["indicator"])
    idx = t[["month", "price_index_jan2026_100", SALE_N]].set_axis(["month", "price_index", "observations"], axis=1)
    write("apartment-asking-price-index-ulaanbaatar", idx[["month", "price_index"]], idx)


def districts():
    raw = pd.read_csv(RAW / "ub-district-monthly.csv")
    t = first_day(raw.query("month >= @START")).rename(columns={"district_en": "district"})
    t = t.sort_values(["month", "district"])
    t["yield"] = (t[RENT] * 12 / t[PRICE] * 100).round(2)
    t["both"] = t[[SALE_N, RENT_N]].min(axis=1)
    keys = ["month", "district", "district_mn"]
    for dataset_id, col, n, name in (
        ("apartment-asking-prices-by-district", PRICE, SALE_N, "price_mnt_per_m2"),
        ("apartment-asking-rents-by-district", RENT, RENT_N, "rent_mnt_per_m2"),
        ("apartment-rental-yield-by-district", "yield", "both", "gross_rental_yield_pct"),
    ):
        f = t[t[n] >= DISTRICT_MIN_OBS].rename(columns={col: name})
        if col != "yield":
            f = f.astype({name: int})
        counts = [SALE_N, RENT_N] if col == "yield" else [n]
        chart = f[keys + [name] + counts]
        if col != "yield":
            chart = chart.rename(columns={n: "observations"})
        write(dataset_id, f[keys + [name]], chart)

    # ebair fills active listings for the latest month only, so keep each
    # month's snapshot before the next refresh blanks it.
    cols = ["month", "district_en", "district_mn", "active_sale_listings", "active_rent_listings"]
    snap = raw.dropna(subset=["active_sale_listings"])[cols]
    snap = snap.astype({c: int for c in cols[3:]})
    if LISTINGS_HISTORY.exists():
        snap = pd.concat([pd.read_csv(LISTINGS_HISTORY), snap])
    snap = snap.drop_duplicates(["month", "district_en"], keep="last").sort_values(["month", "district_en"])
    LISTINGS_HISTORY.parent.mkdir(exist_ok=True)
    snap.to_csv(LISTINGS_HISTORY, index=False, lineterminator="\n")
    now = snap[snap.month == snap.month.max()].rename(columns={
        "district_en": "district", "active_sale_listings": "For sale", "active_rent_listings": "For rent"})
    long = now.melt(["district", "district_mn"], ["For sale", "For rent"], "listing_type", "active_listings")
    long = long.sort_values(["district", "listing_type"], ascending=[True, False])
    write("apartment-active-listings-by-district", long, translate=["listing_type"])


def rollup(path, rename):
    """12-month medians: sale price needs MIN_OBS; rent is blanked below it."""
    t = pd.read_csv(RAW / path).rename(columns={
        **rename, "district_en": "district", PRICE: "price_mnt_per_m2", RENT: "rent_mnt_per_m2",
        "sale_observations_12m": SALE_N, "rent_observations_12m": RENT_N})
    t = t[t[SALE_N] >= MIN_OBS].astype({"price_mnt_per_m2": int})
    t["rent_mnt_per_m2"] = t["rent_mnt_per_m2"].where(t[RENT_N] >= MIN_OBS).astype("Int64")
    return t


MEASURES = ["price_mnt_per_m2", "rent_mnt_per_m2", "gross_rental_yield_pct", SALE_N, RENT_N]


def neighborhoods():
    t = rollup("ub-neighborhood-12m.csv", {"name_en": "neighborhood", "name_mn": "neighborhood_mn"})
    t = t.sort_values(["district", "neighborhood"])
    t = t[["neighborhood", "neighborhood_mn", "district", "district_mn", *MEASURES]]
    write("apartment-asking-prices-by-neighborhood", t,
          t[t[SALE_N].rank(method="first", ascending=False) <= CHART_NEIGHBORHOODS])


def complexes():
    t = rollup("ub-complex-12m.csv", {"name_en": "complex", "name_mn": "complex_mn", "neighborhood_en": "neighborhood"})
    t = t.sort_values(["district", "complex", "complex_id"])
    t["year_built"] = t["year_built"].astype("Int64")
    t = t[["complex_id", "complex", "complex_mn", "district", "district_mn", "khoroo",
           "neighborhood", "neighborhood_mn", "year_built", *MEASURES]]
    write("apartment-asking-prices-by-complex", t, t.dropna(subset=["year_built"]))


if __name__ == "__main__":
    citywide()
    districts()
    neighborhoods()
    complexes()
