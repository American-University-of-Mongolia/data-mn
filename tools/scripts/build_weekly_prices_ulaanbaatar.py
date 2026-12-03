#!/usr/bin/env python3
"""Rebuild the six weekly Ulaanbaatar price splits from a raw NSO snapshot."""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "data.mn/public/datasets"
SPLITS = {
    "weekly-meat-prices-ulaanbaatar": ["Beef, kg", "Beef, without bones, kg", "Goat meat, kg", "Horse meat, kg", "Mutton, kg"],
    "weekly-dairy-prices-ulaanbaatar": ["Butter cream, Sain zuuhii, 450 g", "Milk, fresh, not pasteurised, l", "Milk, pasteurised, 500 g", "Milk, pasteurised, l", "Yoghurt, Tsutsgiitei, plain, 900 g"],
    "weekly-bread-prices-ulaanbaatar": ["Bread, piece", "Bread, rye, piece", "Flour, grade 1, prepacked, kg", "Rice, prepacked, kg", "Sliced bread, 600 gr, piece"],
    "weekly-grocery-prices-ulaanbaatar": ["Egg, piece, domestic", "Green tea, prepacked, 90 g", "Sugar, prepacked, kg, imported", "Vegetable oil, l, imported"],
    "weekly-vegetable-prices-ulaanbaatar": ["Apple, kg, China", "Beet, kg", "Cabbage, kg", "Carrot, kg", "Onion, kg", "Tomato, kg"],
    "weekly-fuel-prices-ulaanbaatar": ["Diesel fuel, l", "Petrol, A-80, l", "Petrol, A-92, l"],
}
snap = Path(sys.argv[1])
en = pd.read_csv(snap / "nso-0600-001v4-en.csv")
mn = pd.read_csv(snap / "nso-0600-001v4-mn.csv")
en.columns = ["p", "d", "v"]; mn.columns = ["p", "d", "v"]
norm = lambda s: " ".join(str(s).split()).replace(" ,", ",")
en_p = [x for x in en.p.unique()]; mn_p = [x for x in mn.p.unique()]
assert len(en_p) == len(mn_p)
pmap = {norm(a): b.strip() for a, b in zip(en_p, mn_p)}
en["p"] = en.p.map(norm)
en["d"] = pd.to_datetime(en.d.str.replace(".", "-", regex=False)).dt.strftime("%Y-%m-%d")
mn["d"] = pd.to_datetime(mn.d).dt.strftime("%Y-%m-%d")
mnv = {(p.strip(), d): v for p, d, v in zip(mn.p, mn.d, mn.v)}
for sid, prods in SPLITS.items():
    s = en[en.p.isin(prods) & en.v.notna()].copy()
    assert set(s.p) == set(prods), (sid, set(prods) - set(s.p))
    s["mn"] = s.p.map(pmap)
    s["chk"] = [mnv.get((m, d)) for m, d in zip(s.mn, s.d)]
    assert (s.chk == s.v).all(), sid
    s = s.sort_values(["p", "d"])
    s[["p", "d", "v"]].rename(columns={"p": "product", "d": "date", "v": "price"}).to_csv(PUBLIC / f"{sid}-en.csv", index=False)
    s[["mn", "d", "v"]].rename(columns={"mn": "бүтээгдэхүүн", "d": "огноо", "v": "үнэ"}).to_csv(PUBLIC / f"{sid}-mn.csv", index=False)
    print(sid, len(s), s.d.min(), s.d.max())
