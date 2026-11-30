"""Builds the Z3 source files (results/mass_model/ZEROSHOT_PREREG.md) from two public downloads; no MF3D value is read.

    python -m eval.fndds_cup_density --fndds-dir DIR --ausnut-xlsx FILE
      DIR  holds food_portion.csv, measure_unit.csv, survey_fndds_food.csv (FoodData_Central_survey_food_csv_2022-10-28.zip)
      FILE AUSNUT 2023 - Food measures.xlsx (foodstandards.gov.au)
    -> data/density/fndds_cup_density.csv  (food_code, description, n_portions, density_g_ml, basis)
       data/density/ausnut_density.csv     (public_food_key, food_name, density_g_ml)
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
import zipfile
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "data" / "density"
ML = {"cup": 236.588, "tablespoon": 14.7868, "teaspoon": 4.92892, "fl oz": 29.5735, "cubic inch": 16.3871}
NUM = r"(\d+(?:\.\d+)?(?:\s+\d+/\d+)?|\d+/\d+)"
PORTION = re.compile(rf"^\s*{NUM}\s*(cup|tablespoon|teaspoon|fl oz|cubic inch)(?:,\s*([^()]*))?$", re.I)
BAD_MOD = ("yield", "dry", "unpopped", "melted", "ice", "equivalent", "shell", "bone")
# DEVIATION (ZEROSHOT.md): the pre-registered rule was meant as whole words, but the run used SUBSTRINGS, so "diced" / "sliced" / "juice" were excluded by "ice".
# WORDS=False reproduces the run (data/density/fndds_cup_density.csv); WORDS=True is the post-hoc corrected file (fndds_cup_density_wb.csv, level L1zw).
WORDS = False
LO, HI = 0.02, 2.0


def amount(s: str) -> float:
    return float(sum(Fraction(p) for p in s.split()))


def parse_portion(desc: str):
    """(mL, modifier) of a household-volume portion string, or None (rules fixed in ZEROSHOT_PREREG.md)."""
    m = PORTION.match(desc or "")
    if not m:
        return None
    mod = (m.group(3) or "").lower()
    if any((b in mod.replace(",", " ").split()) if WORDS else (b in mod) for b in BAD_MOD):
        return None
    return amount(m.group(1)) * ML[m.group(2).lower()], mod


def fndds(src: Path) -> list[dict]:
    fdc2code = {r["fdc_id"]: r["food_code"] for r in csv.DictReader(open(src / "survey_fndds_food.csv"))}
    desc = {r["food_code"]: r["description"] for r in csv.DictReader(open(D.parent / "fndds" / "fndds_2019_2020_per100g.csv"))}
    by: dict[str, list] = {}
    for r in csv.DictReader(open(src / "food_portion.csv")):
        code = fdc2code.get(r["fdc_id"])
        p = parse_portion(r["portion_description"])
        g = float(r["gram_weight"] or 0)
        if code is None or p is None or g <= 0:
            continue
        d = g / p[0]
        if LO <= d <= HI:
            by.setdefault(code, []).append((r["portion_description"].strip(), g, d))
    out = []
    for code, ps in sorted(by.items()):
        out.append(dict(food_code=code, description=desc.get(code, ""), n_portions=len(ps), density_g_ml=round(statistics.median(d for *_, d in ps), 4),
                        basis="; ".join(f"{s} = {g:g} g" for s, g, _ in ps)))
    return out


def ausnut(xlsx: Path) -> list[dict]:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(xlsx)
    ss = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    out = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet2.xml")).iter(ns + "row"):
        d = {}
        for c in r:
            v = c.find(ns + "v")
            if v is not None:
                d[re.match(r"[A-Z]+", c.get("r")).group()] = ss[int(v.text)] if c.get("t") == "s" else v.text
        if d.get("F", "").strip().lower() == "density" and d.get("J"):
            x = float(d["J"])
            if LO <= x <= HI:
                out.append(dict(public_food_key=d.get("B", ""), food_name=d.get("C", ""), density_g_ml=round(x, 4)))
    return out


def write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fndds-dir", type=Path, required=True); ap.add_argument("--ausnut-xlsx", type=Path, required=False)
    ap.add_argument("--words", action="store_true", help="post-hoc: whole-word modifier exclusion -> fndds_cup_density_wb.csv only")
    a = ap.parse_args()
    WORDS = a.words
    f = fndds(a.fndds_dir)
    if a.words:
        write(D / "fndds_cup_density_wb.csv", f); print(len(f), "FNDDS codes (whole-word exclusion)")
    else:
        u = ausnut(a.ausnut_xlsx); write(D / "fndds_cup_density.csv", f); write(D / "ausnut_density.csv", u)
        print(len(f), "FNDDS codes with a volume portion;", len(u), "AUSNUT density rows")
