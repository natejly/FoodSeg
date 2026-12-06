"""MAIN/realsession A10 check: PAR's re-implementation of the sheet validator (par_kcal_session.read_sheet) against MAIN's own (eval.realsession_sheet.validate_items), item by item.

usage (PYTHONPATH = the clean copy of PAR's tool commit and its pipeline folder; MAIN's module is loaded BY FILE under another name, the two trees both have a package `eval`):
    python sheet_differential.py MAIN_WORKTREE OUT.txt [N_RANDOM_ROWS]

1. the real sheets of MAIN that exist (data/real_session/sample2/items.csv, results/realsession/a9_rehearsal/session/items.csv, data/real_session/sheet_template.csv);
2. N random rows (seed 20261206) that cover the edges of every rule: a drift of exactly 3.0 %, readings at the spread limit, a volume at the 20 mL floor, a reading at the blank, out-of-range cells,
   blank cells, text in a numeric cell, kcal outside the limits, calibration items.
Compared per FOOD item: valid_volume, displacement mean (mL), valid_mass, weighed mass (g), kcal truth.  Nothing is judged beyond equality of the two implementations.
"""
import csv
import importlib.util
import math
import random
import sys
import tempfile
from pathlib import Path

M, OUT = sys.argv[1:3]
NR = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
spec = importlib.util.spec_from_file_location("main_realsession_sheet", f"{M}/pipeline/eval/realsession_sheet.py")
MS = importlib.util.module_from_spec(spec)
sys.modules["main_realsession_sheet"] = MS          # dataclasses / typing need the module registered
spec.loader.exec_module(MS)
from eval import par_kcal_session as PK  # noqa: E402  (PAR's tool, from PYTHONPATH)

L = []
P = L.append


def main_truth(path):
    issues = MS.Issues()
    rows = MS.read_rows(path, MS.ITEM_COLUMNS, issues, "items sheet")
    items = MS.validate_items(rows, issues)
    return {i["item_id"]: i for i in items if i["kind"] == "food"}, {i["item_id"] for i in items if i["kind"] != "food"}, issues


def same(a, b):
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


def compare(path, label):
    mt, mo, issues = main_truth(path)
    try:
        pt, po, pi = PK.read_sheet(path)
    except Exception as e:                                       # noqa: BLE001
        P(f"{label}: PAR's read_sheet RAISED {e!r}")
        return 1, 0
    bad = []
    if set(mt) != set(pt):
        bad.append(f"food item sets differ: only MAIN {sorted(set(mt) - set(pt))[:5]}, only PAR {sorted(set(pt) - set(mt))[:5]}")
    if set(mo) != set(po):
        bad.append("non-food item sets differ")
    for k in sorted(set(mt) & set(pt)):
        a, b = mt[k], pt[k]
        for name, x, y in (("valid_volume", a["valid_volume"], b["valid_volume"]), ("valid_mass", a["valid_mass"], b["valid_mass"]),
                           ("volume_mean", a["vol_mean_ml"], b["volume_true_ml"]), ("mass_truth", a["mass_truth_g"], b["mass_true_g"]), ("kcal_truth", a["kcal_truth"], b["kcal_true"]),
                           ("plate", a["plate_id"], b["plate"]), ("food_name", a["food_name"], b["food_name"]), ("shape_class", a["shape_class"], b["shape_class"]),
                           ("aliases", a["name_aliases"], b["aliases"]), ("kcal_per_100g", a["kcal_per_100g"], b["kcal100_true"])):
            ok = (x == y) if isinstance(x, (bool, str, list)) or isinstance(y, (bool, str, list)) else same(x, y)
            if not ok:
                bad.append(f"{k}: {name}: MAIN {x!r} PAR {y!r}")
    nv, nm = sum(1 for a in mt.values() if a["valid_volume"]), sum(1 for a in mt.values() if a["valid_mass"])
    nk, nd = sum(1 for a in mt.values() if a["kcal_truth"] is not None), sum(1 for a in mt.values() if a["mass_truth_g"] is not None and a["mass_drift_pct"] is not None and abs(a["mass_drift_pct"] - 3.0) < 1e-9)
    P(f"{label}: food items {len(mt)} (MAIN) / {len(pt)} (PAR); non-food {len(mo)} / {len(po)}; mismatches {len(bad)}" + ("" if not bad else " -> " + " | ".join(bad[:8])))
    P(f"    mix of the compared items (MAIN's flags): valid volume {nv}, invalid volume {len(mt) - nv}; valid mass {nm}, invalid mass {len(mt) - nm}; with a kcal truth {nk}; drift exactly 3.0 %: {nd}")
    return len(bad), len(mt)


tot_bad = 0
for p, label in ((f"{M}/data/real_session/sample2/items.csv", "real sheet sample2/items.csv"),
                 (f"{M}/results/realsession/a9_rehearsal/session/items.csv", "real sheet a9_rehearsal/session/items.csv"),
                 (f"{M}/data/real_session/sample/items_sample.csv", "real sheet sample/items_sample.csv"),
                 (f"{M}/data/real_session/sheet_template.csv", "template sheet_template.csv")):
    if Path(p).is_file():
        try:
            b, n = compare(p, label)
        except Exception as e:                                   # noqa: BLE001
            P(f"{label}: comparison raised {e!r}")
            b = 1
        tot_bad += b

rnd = random.Random(20261206)
H = MS.ITEM_COLUMNS
rows = []
letters = "abcdefghijklmnopqrstuvwxyz"


def num(x, nd=4):
    return "" if x is None else f"{x:.{nd}f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


for n in range(NR):
    plate = f"P{1 + n // 20:02d}" if n < 20 * 99 else "P99"
    iid = plate + letters[n % 20]
    kind = "food"
    if n % 17 == 0:
        plate, kind = "C01", "calibration"
        iid = "C01" + letters[(n // 17) % 26]
    if any(r[1] == iid for r in rows):
        continue
    temp = rnd.choice([20.0, 22.5, 15.0, 5.0, 35.0, 4.9, 35.1, None, None, 18.3])
    rho = MS.water_density_g_ml(temp) if temp is not None and 5.0 <= temp <= 35.0 else 0.9982
    blank = rnd.choice([0.0, 0.0, 12.4, 200.0, 201.0, None, 40.0])
    vol = rnd.choice([rnd.uniform(5, 40), 20.0 + 1e-9, 19.99, rnd.uniform(20, 400), rnd.uniform(60, 600)])
    b0 = 0.0 if blank is None else blank
    base = vol * rho + b0
    mode = rnd.choice(["tight", "limit", "over", "ok", "ok", "ok", "ok", "below_blank", "missing"])
    sp = max(1.0, 0.02 * vol)
    if mode == "tight":
        rd_ = [base, base + 0.1 * rho, base - 0.1 * rho]
    elif mode == "limit":                                         # the range of the volumes equals the allowed spread (the mean moves a little)
        rd_ = [base - sp * rho / 2, base, base + sp * rho / 2]
    elif mode == "over":
        rd_ = [base - sp * rho, base, base + 1.5 * sp * rho]
    elif mode == "below_blank":
        rd_ = [b0 - 0.5, base, base]
    elif mode == "missing":
        rd_ = [base, None, base]
    else:
        rd_ = [base + rnd.uniform(-0.3, 0.3), base + rnd.uniform(-0.3, 0.3), base + rnd.uniform(-0.3, 0.3)]
    mb = rnd.choice([rnd.uniform(5, 400), 100.0, 250.0, 0.5, 2500.0, None, 95.0])
    drift = rnd.choice([0.0, 0.03, -0.03, 0.0301, 0.029, 0.05, rnd.uniform(-0.04, 0.04)])
    ma = None if mb is None else (mb * (1.0 + drift) if rnd.random() > 0.08 else None)
    cells = {"plate_id": plate, "item_id": iid, "kind": kind, "food_name": rnd.choice(["kiwi", "sweet potato", "french fries", "", "Apple, raw", "pad thai", "chicken wings"]),
             "name_aliases": rnd.choice(["", "mango;kiwifruit", "a;b"]), "shape_class": rnd.choice(["round", "pile", "thin", "undercut", "other", "", "blob"]), "bagged": rnd.choice(["yes", "no", ""]),
             "mass_before_g": num(mb), "mass_after_g": num(ma), "disp_1_g": num(rd_[0]), "disp_2_g": num(rd_[1]), "disp_3_g": num(rd_[2]), "holder_blank_g": num(blank), "water_temp_c": num(temp),
             "known_volume_ml": "", "kcal_per_100g": rnd.choice(["", "61", "86", "900", "901", "0", "-1", str(rnd.randint(1, 800))]), "notes": ""}
    if rnd.random() < 0.03:
        cells["mass_before_g"] = rnd.choice(["95 g", "95,5", "abc", "nan", "inf"])
    rows.append([cells[c] for c in H])
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "random_items.csv"
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(H)
        w.writerows(rows)
    b, n = compare(str(p), f"random sheet ({len(rows)} rows, seed 20261206)")
    tot_bad += b
P(f"RESULT: {'the two implementations agree on every compared field of every food item' if tot_bad == 0 else str(tot_bad) + ' mismatch group(s): see above'}")
open(OUT, "w").write("\n".join(L) + "\n")
print("\n".join(L))
