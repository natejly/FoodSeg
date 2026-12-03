"""Reference tables for the kcal-path study (docs/KCAL_PATHS.md). CPU only, offline after the one public download.

    cd pipeline
    # 1. one public download (USDA FoodData Central FNDDS 2022-10-28 CSV zip; same source as eval/fndds_cup_density.py), into its own dir:
    mkdir -p /tmp/kcalpath/dl_fndds && curl -sSL -o /tmp/kcalpath/dl_fndds/survey.zip https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2022-10-28.zip
    mkdir -p /tmp/kcalpath/dl_fndds/x && (cd /tmp/kcalpath/dl_fndds/x && unzip -q -o ../survey.zip)
    # 2. build
    PYTHONPATH=. python -I tools/kcalpath_tables.py build --fndds-dir /tmp/kcalpath/dl_fndds/x/FoodData_Central_survey_food_csv_2022-10-28 --out /tmp/kcalpath

Writes under --out:
  kcal_per_ml.csv          P2 table. kcal/mL = FNDDS kcal/100 g x density / 100.
                           source fndds_cup : density = FNDDS household-volume (cup / fl oz / tbsp) portion weight density of THE SAME food code (data/density/fndds_cup_density.csv, 4,133 foods)
                           source ausnut / fao : density of an AUSNUT 2023 / FAO-INFOODS v2.0 row x kcal of the FNDDS food its NAME matches (matcher L1b top-1); `strict`=1 only when
                                                 every content word of the source name is in the matched FNDDS entry (secondary source, provenance in `basis`)
  fndds_portions.csv       every FNDDS portion row with a gram weight, classified: unit (small / medium / large / slice / piece / egg ...), volume (cup, fl oz ...), other
Nothing here uses an MF3D or Nutrition5k value.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DD = ROOT / "data" / "density"
FN = ROOT / "data" / "fndds" / "fndds_2019_2020_per100g.csv"

VOLUME_WORDS = {"cup", "cups", "tablespoon", "teaspoon", "fl", "cubic", "surface"}
UNIT_WORDS = {"small", "medium", "large", "regular", "piece", "slice", "egg", "whole", "bar", "fillet", "patty", "link", "stick", "cookie", "item", "each",
              "extra", "jumbo", "miniature", "wedge", "half", "ear", "head", "clove", "strip", "sandwich", "roll", "biscuit", "muffin", "cracker", "pancake", "waffle", "wing", "leg",
              "breast", "thigh", "drumstick", "fruit", "ball", "spear", "stalk", "nugget", "sausage", "slider", "taco", "burrito", "pretzel", "bagel", "tortilla", "fish"}
BAD_UNIT = {"yields", "yield", "guideline", "nfs", "package", "pouch", "packet", "bag", "container", "bottle", "can", "drink", "serving", "calorie", "dry", "unpopped", "pan", "tray"}


def classify(desc: str) -> tuple[str, float | None]:
    """(class, amount) of a portion description: unit | volume | other. amount is the leading number (fractions allowed), None when absent."""
    d = (desc or "").strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?(?:\s+\d+/\d+)?|\d+/\d+)\s*(.*)$", d)
    if not m:
        return "other", None
    num = m.group(1)
    try:
        amt = sum(float(eval(p)) if "/" in p else float(p) for p in num.split())
    except Exception:   # noqa: BLE001
        return "other", None
    rest = re.sub(r"\(.*?\)", " ", m.group(2))
    words = set(re.findall(r"[a-z]+", rest))
    if not words or "quantity" in words:
        return "other", amt
    if words & VOLUME_WORDS or rest.strip().startswith("oz"):
        return "volume", amt
    if words & BAD_UNIT:
        return "other", amt
    if words & UNIT_WORDS:
        return "unit", amt
    return "other", amt


def build_portions(fndds_dir: Path, out: Path) -> int:
    fdc2code = {r["fdc_id"]: r["food_code"] for r in csv.DictReader(open(fndds_dir / "survey_fndds_food.csv"))}
    desc = {r["food_code"]: r["description"] for r in csv.DictReader(open(FN))}
    n = 0
    with open(out / "fndds_portions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["food_code", "description", "portion_description", "amount", "gram_weight", "class"])
        for r in csv.DictReader(open(fndds_dir / "food_portion.csv")):
            code = fdc2code.get(r["fdc_id"])
            g = float(r["gram_weight"] or 0)
            if code is None or code not in desc or g <= 0:
                continue
            cls, amt = classify(r["portion_description"])
            w.writerow([code, desc[code], r["portion_description"].strip(), "" if amt is None else amt, g, cls])
            n += 1
    return n


def build_kcal_per_ml(out: Path) -> dict:
    import sys
    sys.path.insert(0, str(ROOT / "pipeline"))
    from foodscan import matching as M
    from foodscan import nutrition as N
    M.set_level("L1b")
    kc = {r["food_code"]: float(r["kcal"]) for r in csv.DictReader(open(FN))}
    rows, cnt = [], {"fndds_cup": 0, "ausnut": 0, "ausnut_strict": 0, "fao": 0, "fao_strict": 0}
    for r in csv.DictReader(open(DD / "fndds_cup_density.csv")):
        k = kc.get(r["food_code"])
        if k is None:
            continue
        d = float(r["density_g_ml"])
        rows.append([r["food_code"], r["description"], k, d, round(k * d / 100, 4), "fndds_cup", 1, r["basis"]])
        cnt["fndds_cup"] += 1

    def toks(s):
        return {w for w in N._toks(s, alias=True) if w not in ("nfs", "ns", "as", "to", "or", "and", "with", "of")}

    def add(path, namecol, source, label):
        for r in csv.DictReader(open(path)):
            name = r[namecol]
            try:
                d = float(r["density_g_ml"])
            except ValueError:
                continue
            top = N.fndds_ranked(name.split(",")[0] if source == "fao" else name, 1)
            if not top:
                continue
            code = top[0]["code"]
            ent = set(top[0]["head"]) | top[0]["rest"]
            strict = int(toks(name.split(",")[0]) <= ent)
            rows.append([code, top[0]["desc"], kc[code], d, round(kc[code] * d / 100, 4), source, strict, f"{label} '{name}' density {d:.3f} x FNDDS {code} '{top[0]['desc']}'"])
            cnt[source] += 1
            cnt[source + "_strict"] += strict

    add(DD / "ausnut_density.csv", "food_name", "ausnut", "AUSNUT 2023")
    add(DD / "fao" / "fao_infoods_density_v2_values.csv", "food", "fao", "FAO/INFOODS v2.0")
    with open(out / "kcal_per_ml.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["food_code", "description", "kcal_per_100g", "density_g_ml", "kcal_per_ml", "source", "strict", "basis"])
        w.writerows(rows)
    return cnt


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--fndds-dir", type=Path, required=True)
    b.add_argument("--out", type=Path, default=Path("/tmp/kcalpath"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    print("portions rows:", build_portions(a.fndds_dir, a.out))
    print("kcal_per_ml rows by source:", build_kcal_per_ml(a.out))


if __name__ == "__main__":
    main()
