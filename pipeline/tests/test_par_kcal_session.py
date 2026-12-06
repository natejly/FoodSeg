"""Tests of pipeline/eval/par_kcal_session.py (stage K8 of track PAR/kcal): the read-out tool of the weighed real capture session.

Everything here runs on SYNTHETIC fixtures (made-up sheets, volumes and chain output with the real headers of MAIN's files) and on the frozen function files; no session scan, no
held-out record and no weight of the TEST categories is read.  A TEST category name ('egg', 'tomato') is only priced to show that the guard can be lifted and restored.
"""
import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from eval import par_kcal_e100 as E100
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_session as S
from eval import par_kcal_truth as T

ROOT = T.ROOT
FROZEN = ROOT / "results" / "par_kcal" / "frozen"
INDEP = ROOT / "results" / "par_kcal" / "scripts" / "k8_indep.py"
# the real headers of MAIN's files (realsession_threevol.ROW_FIELDS, realsession_sheet.ITEM_COLUMNS, the item rows of realsession_driver.scan_log)
TV_HEADER = ("order,scan_folder,plate_id,mode,repeat,scan_valid,item_id,food_name,shape_class,vol_truth_ml,valid_volume,pred_name,pred_item_id,stock_ml,carve_ml,plane_ml,p3_ml,p5_ml,"
             "err_stock_pct,err_carve_pct,err_plane_pct,err_p3_pct,err_p5_pct,abs_err_stock_pct,abs_err_carve_pct,abs_err_plane_pct,abs_err_p3_pct,abs_err_p5_pct,gate_estimator,sigma_mm,"
             "carve_available,identity_ok,envelope_ml,footprint_cm2,height_mm,height_med_mm,kind,status,e1_ml,e2_ml,e3_ml,e4_ml,err_e1_pct,err_e2_pct,err_e3_pct,err_e4_pct,"
             "abs_err_e1_pct,abs_err_e2_pct,abs_err_e3_pct,abs_err_e4_pct").split(",")
SHEET_HEADER = "plate_id,item_id,kind,food_name,name_aliases,shape_class,bagged,mass_before_g,mass_after_g,disp_1_g,disp_2_g,disp_3_g,holder_blank_g,water_temp_c,known_volume_ml,kcal_per_100g,notes".split(",")
PERITEM_HEADER = "scan_folder,plate_id,mode,pipeline,arm,order,rank_by_volume,item_id,name,name_source,kind,volume_ml,mass_g,kcal,nutrition_kind".split(",")
RHO = S.water_density_g_ml(20.0)
ITEMS = [("P01", "P01a", "apple", "round", 100.0, 85.0, 52.0), ("P01", "P01b", "banana", "undercut", 150.0, 140.0, 89.0), ("P02", "P02a", "egg", "round", 60.0, 62.0, 155.0),
         ("P02", "P02b", "broccoli", "pile", 80.0, 30.0, 34.0), ("P03", "P03a", "unknownfood", "other", 120.0, 100.0, None)]
CHAIN_NAME = {"P01a": "apple", "P01b": "banana", "P02a": "tomato", "P02b": "broccoli", "P03a": "unknownfood"}
PRED_ID = {"P01a": 1, "P01b": 2, "P02a": 1, "P02b": 2, "P03a": 1}


def write_rows(path, header, rows, comment=None):
    with open(path, "w", newline="") as f:
        if comment:
            f.write(f"# {comment}\n")
        w = csv.DictWriter(f, fieldnames=header, restval="", extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_rows(path):
    lines = [ln for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    return list(csv.DictReader(lines))


def sheet_rows(items=ITEMS, extra=()):
    out = []
    for plate, item, name, shape, vol, mass, kcal in items:
        g = vol * RHO
        out.append({"plate_id": plate, "item_id": item, "kind": "food", "food_name": name, "name_aliases": "", "shape_class": shape, "bagged": "no", "mass_before_g": mass, "mass_after_g": mass,
                    "disp_1_g": g, "disp_2_g": g, "disp_3_g": g, "holder_blank_g": 0, "water_temp_c": 20.0, "kcal_per_100g": "" if kcal is None else kcal})
    return out + list(extra)


def fac(i):
    return 1.0 + 0.06 * math.sin(1.7 * i + 0.3)


def tv_rows(items=ITEMS, orders=("masks-first", "automatic"), extra=()):
    rows, i = [], 0
    for order in orders:
        for plate, item, name, shape, vol, mass, kcal in items:
            for scan, mode in (("g1", "guided"), ("g2", "guided"), ("f1", "free")):
                i += 1
                stock, plane = vol * fac(i), vol * fac(i + 5)
                e3, e4 = math.exp(0.75 * math.log(plane) + 0.25 * math.log(stock)), math.sqrt(plane * stock)
                r = {c: "" for c in TV_HEADER}
                r.update(order=order, scan_folder=f"{plate}_{scan}", plate_id=plate, mode=mode, repeat=1, scan_valid="True", item_id=item, food_name=name, shape_class=shape, vol_truth_ml=vol,
                        valid_volume="True", pred_name=CHAIN_NAME[item], pred_item_id=PRED_ID[item], stock_ml=stock, carve_ml=stock, plane_ml=plane, gate_estimator="carve", identity_ok="True",
                        kind="single", status="ok", e1_ml=plane, e2_ml=stock, e3_ml=e3, e4_ml=e4)
                rows.append(r)
    return rows + list(extra)


def per_item_rows(tv):
    out = []
    for r in tv:
        if r["status"] != "ok":
            continue
        arm = "FROZEN1" if r["mode"] == "guided" else "SEG"
        for fam, a in (("frozen", arm), ("shipped", "CAP" if r["mode"] == "guided" else "BASE")):
            out.append({"scan_folder": r["scan_folder"], "plate_id": r["plate_id"], "mode": r["mode"], "pipeline": fam, "arm": a, "order": r["order"], "rank_by_volume": 1,
                        "item_id": r["pred_item_id"], "name": r["pred_name"], "name_source": "A1", "kind": "single",
                        "volume_ml": r["stock_ml"], "mass_g": float(r["stock_ml"]) * (1.0 if fam == "frozen" else 7.0), "kcal": float(r["stock_ml"]) * 0.5, "nutrition_kind": "table"})
    return out


def make_world(tmp, per_item=True, tv_extra=(), sheet_extra=()):
    tmp.mkdir(parents=True, exist_ok=True)
    tv = tv_rows(extra=tv_extra)
    write_rows(tmp / "three_volumes.csv", TV_HEADER, tv)
    write_rows(tmp / "items.csv", SHEET_HEADER, sheet_rows(extra=sheet_extra), comment="SYNTHETIC SHEET for the tests")
    if per_item:
        write_rows(tmp / "per_item_all.csv", PERITEM_HEADER, per_item_rows(tv))
    return {"tv": tmp / "three_volumes.csv", "items": tmp / "items.csv", "per_item": tmp / "per_item_all.csv" if per_item else None}


def readout_args(w, out, *more):
    a = ["readout", "--three-volumes", str(w["tv"]), "--items", str(w["items"]), "--out", str(out), "--boot", "300"]
    if w["per_item"]:
        a += ["--per-item", str(w["per_item"])]
    return a + list(more)


def file_hashes(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir()) if p.is_file() and p.name != "run.json"}


@pytest.fixture(scope="module")
def f1():
    return S.load_f1(H.validate_freeze())


@pytest.fixture(scope="module")
def world_run(tmp_path_factory, f1):
    tmp = tmp_path_factory.mktemp("world")
    w = make_world(tmp / "in")
    assert S.main(readout_args(w, tmp / "out")) == 0
    return {"w": w, "out": tmp / "out"}


# ------------------------------------------------------------------------------------------------------------------------------ units
def test_bootstrap_equals_the_registered_loop():
    rng = np.random.default_rng(5)
    plates = ["A", "A", "A", "B", "C", "C", "D", "E", "E", "E", "E", "F", "F"]
    v = np.round(rng.normal(0, 5, len(plates)), 1)
    v[3] = v[4]                                                        # ties
    for stat, fn in (("mean", np.mean), ("median", np.median)):
        ids = sorted(set(plates))
        idx = {c: np.flatnonzero(np.array(plates) == c) for c in ids}
        draws = np.random.default_rng(S.SEED).integers(0, len(ids), size=(400, len(ids)))
        st = np.array([fn(v[np.concatenate([idx[ids[j]] for j in draws[b]])]) for b in range(400)])
        want = (float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5)))
        got = S._interval(v, plates, stat, 400, S.SEED)
        assert got == pytest.approx(want, abs=1e-9)


def test_fewer_than_two_plates_gives_no_interval():
    one = S.stat_line({"a": 3.0, "b": -5.0}, {"a": "P1", "b": "P1"}, 200)
    assert one["n_plates"] == 1 and one["median_abs"] == 4.0 and one["mean_signed"] == -1.0
    assert one["mean_signed_lo"] is None and one["median_abs_hi"] is None
    two = S.stat_line({"a": 3.0, "b": -5.0}, {"a": "P1", "b": "P2"}, 200)
    assert two["mean_signed_lo"] is not None and two["median_abs_lo"] is not None
    assert S.paired_line({"a": 3.0}, {"a": 1.0}, {"a": "P1"}, 200)["mean_diff_lo"] is None


def test_resolve_row_is_version_1s_rule_and_the_hook(f1):
    row = S.resolve_row("Apple", f1.table)
    assert row is not None and row["category"] == f1.table["rows"]["apple"]["category"]
    assert S.resolve_row("apples", f1.table) is row                    # plural cut by the frozen normaliser
    assert S.resolve_row("unknownfood", f1.table) is None
    assert S.resolve_row("unknownfood", f1.table, aliases=["apple"]) is None      # version 1 ignores aliases
    assert S.resolve_row("egg", f1.table) is None


def test_price_one_equals_the_frozen_function(f1):
    with S.test_names_priceable():
        for name in ("apple", "kiwi", "banana", "sweet potato", "egg", "unknownfood"):
            for v in (7.5, 100.0, 313.37):
                p, want = S.price_one(name, v, [f1]), P.price_modes(name, v, f1.table)
                for lab, mode in (("S", "s"), ("F1", "dsh")):
                    x, w = p["f"][lab], want[mode]
                    assert x["mass_g"] == w["mass_g"] and x["density_g_ml"] == w["density_g_ml"] and x["source"] == w["density_source"]
                    assert x["row_n"] == w["row_n"] and x["row_category"] == w["row_category"] and x["kcal_e0"] == w["kcal_e0"]
                assert p["shipped_kind"] == want["s"]["shipped_kind"] and p["kcal100_e0_source"] == want["s"]["kcal100_e0_source"]


def test_test_category_name_is_priced_and_the_guard_is_restored(f1):
    E100._GUARD.pop("g", None)
    with pytest.raises(ValueError):                                    # refused outside (this call loads the guard)
        P.price_modes("egg", 100.0, f1.table)
    before = E100._GUARD["g"]
    with S.test_names_priceable(False):
        p = S.price_one("egg", 100.0, [f1])
        assert p["f"]["S"]["mass_g"] > 0 and p["f"]["F1"]["source"] == "shipped rule"
    assert E100._GUARD["g"] is before
    with pytest.raises(ValueError):
        P.price_modes("egg", 100.0, f1.table)
    with pytest.raises(RuntimeError):                                  # also after an exception
        with S.test_names_priceable(False):
            S.price_one("tomato", 50.0, [f1])
            raise RuntimeError("boom")
    assert E100._GUARD["g"] is before
    E100._GUARD.pop("g")                                               # no entry before: no entry after
    with S.test_names_priceable(False):
        S.price_one("egg", 10.0, [f1])
    assert "g" not in E100._GUARD


def test_an_invalid_freeze_stops_before_the_guard_is_touched(monkeypatch, f1):
    E100._GUARD.pop("g", None)
    monkeypatch.setattr(H, "validate_freeze", lambda *a, **k: (_ for _ in ()).throw(H.FreezeError("a file differs")))
    with pytest.raises(H.FreezeError):
        with S.test_names_priceable(False):
            pass
    assert "g" not in E100._GUARD


def test_sheet_reader_follows_the_validator(tmp_path):
    rows = sheet_rows()
    rows[1].update(disp_3_g=float(rows[1]["disp_3_g"]) * 1.05)                          # readings spread by more than 2 %
    rows[2].update(mass_after_g=float(rows[2]["mass_before_g"]) * 1.05)                  # mass drift above 3 %
    rows[3].update(disp_1_g="")                                                          # missing reading
    rows.append({"plate_id": "C01", "item_id": "C01a", "kind": "calibration", "food_name": "ball", "mass_before_g": 300, "mass_after_g": 300, "disp_1_g": 150, "disp_2_g": 150, "disp_3_g": 150,
                 "water_temp_c": 20, "known_volume_ml": 150})
    small = sheet_rows(items=[("P09", "P09a", "pea", "pile", 10.0, 9.0, 80.0)])           # below the 20 mL floor
    p = tmp_path / "items.csv"
    write_rows(p, SHEET_HEADER, rows + small, comment="a comment line is skipped")
    truth, other, issues = S.read_sheet(p)
    assert other == ["C01a"] and issues == []
    a = truth["P01a"]
    assert a["valid_volume"] and a["valid_mass"] and a["volume_true_ml"] == pytest.approx(100.0, rel=1e-12) and a["mass_true_g"] == 85.0 and a["kcal_true"] == pytest.approx(85 * 0.52)
    assert not truth["P01b"]["valid_volume"] and truth["P01b"]["valid_mass"]
    assert not truth["P02a"]["valid_mass"] and truth["P02a"]["valid_volume"]
    assert not truth["P02b"]["valid_volume"] and truth["P02b"]["volume_true_ml"] is None
    assert not truth["P09a"]["valid_volume"] and truth["P09a"]["volume_true_ml"] == pytest.approx(10.0)
    assert S.water_density_g_ml(20.0) == pytest.approx(0.9982071, abs=1e-6)             # Tanaka et al. 2001, air-free water: 998.2071 kg/m3 at 20 C


# ------------------------------------------------------------------------------------------------------------------------------ the generic form
def generic(tmp, plates=("X", "Y", "Z"), pile=False, nokcal=True):
    tmp.mkdir(parents=True, exist_ok=True)
    names = ["apple", "egg", "unknownfood"]
    truth = [{"item": f"{p}{i + 1}", "plate": p, "food_name": n, "name_aliases": "", "shape_class": "pile" if (pile and i == 1) else "round", "mass_g": 90 + 10 * i, "volume_ml": 100 + 20 * i,
              "kcal_per_100g": "" if (nokcal and i == 2) else 50 + i} for i, (p, n) in enumerate(zip(plates, names))]
    arms = []
    for t in truth:
        for scan, vol in (("s1", float(t["volume_ml"]) * 1.1), ("s2", float(t["volume_ml"]) * 0.9)):
            for arm in ("gate", "e3"):
                for nk, nm in (("true", t["food_name"]), ("chain", "apple")):
                    arms.append({"order": "masks-first", "scan": f"{t['plate']}{scan}", "item": t["item"], "arm": arm, "volume_ml": vol * (1.0 if arm == "gate" else 1.05), "name_kind": nk,
                                 "name": nm, "chain_mass_g": vol * 1.0, "chain_kcal": vol * 0.6, "mode": "guided"})
    write_rows(tmp / "truth.csv", ["item", "plate", "food_name", "name_aliases", "shape_class", "mass_g", "volume_ml", "kcal_per_100g"], truth)
    write_rows(tmp / "arms.csv", ["order", "scan", "item", "arm", "volume_ml", "name_kind", "name", "mode", "chain_mass_g", "chain_kcal"], arms)
    return tmp / "arms.csv", tmp / "truth.csv"


def run_price(tmp, *more, **kw):
    arms, truth = generic(tmp, **kw)
    out = tmp / "out"
    assert S.main(["price", "--arms", str(arms), "--truth", str(truth), "--out", str(out), "--boot", "300"] + list(more)) == 0
    return out


def test_generic_form_prices_the_arms(tmp_path, f1):
    out = run_price(tmp_path)
    rows = read_rows(out / "arm_items.csv")
    assert len(rows) == 3 * 2 * 2 * 2
    apple = [r for r in rows if r["item"] == "X1" and r["arm"] == "gate" and r["name_kind"] == "true" and r["scan"] == "Xs1"][0]
    d = f1.table["rows"]["apple"]["d_shrunk"]
    assert float(apple["mass_g_F1"]) == pytest.approx(110.0 * d, rel=1e-11) and apple["source_F1"] == "row" and float(apple["row_n_F1"]) == f1.table["rows"]["apple"]["n"]
    assert float(apple["mass_g_S"]) == pytest.approx(P.price_modes("apple", 110.0, f1.table)["s"]["mass_g"], rel=1e-11)
    assert float(apple["err_mass_pct_F1"]) == pytest.approx(100 * (110.0 * d - 90) / 90, rel=1e-9)
    egg = [r for r in rows if r["item"] == "Y2" and r["arm"] == "gate" and r["name_kind"] == "true"][0]            # a TEST name, priced
    with S.test_names_priceable(False):
        assert float(egg["mass_g_S"]) == pytest.approx(P.price_modes("egg", float(egg["volume_ml"]), f1.table)["s"]["mass_g"], rel=1e-11)
    run = json.loads((out / "run.json").read_text())
    assert run["counts"]["rows_priced"] == 24 and run["freeze_json_sha256"] == hashlib.sha256((FROZEN / "FREEZE.json").read_bytes()).hexdigest()
    assert run["functions"][0]["table_sha256"] == hashlib.sha256((FROZEN / "table.json").read_bytes()).hexdigest()
    assert "git" in run and "commit" in run["git"] and run["inputs"]["arms"]["sha256"]
    cells = read_rows(out / "cells.csv")
    prim = [c for c in cells if c["readout"] == "M" and c["primary"] == "1" and c["arm"] == "gate" and c["name_kind"] == "true" and c["function"] == "F1"]
    assert len(prim) == 1 and prim[0]["n_items"] == "3" and prim[0]["n_plates"] == "3" and prim[0]["mean_signed_lo"] != ""


def test_a_name_without_a_row_falls_back_to_S_and_says_so(tmp_path, f1):
    out = run_price(tmp_path)
    allrows = read_rows(out / "arm_items.csv")
    rows = [r for r in allrows if r["name"] == "unknownfood"]
    assert rows and all(r["source_F1"] == "shipped rule" and r["row_n_F1"] == "" and r["mass_g_F1"] == r["mass_g_S"] for r in rows)
    assert all(r["nutrition_table"] == "generic" and r["kcal100_e0_source"].startswith("generic") for r in rows)       # the shipped generic nutrition row, flagged
    run = json.loads((out / "run.json").read_text())
    assert run["counts"]["rows_F1_name_without_row_priced_by_S_true"] == sum(1 for r in allrows if r["name_kind"] == "true" and r["source_F1"] == "shipped rule") == 8   # egg and zzz
    assert run["counts"]["rows_nutrition_generic"] == len(rows) == 4
    assert all(r["source_F1"] == "row" for r in allrows if r["name"] == "apple")


def test_missing_or_non_positive_volume_is_counted_not_priced(tmp_path):
    arms, truth = generic(tmp_path)
    rows = read_rows(arms)
    for r, v in zip(rows[:4], ("", "0", "-5", "nan")):
        r["volume_ml"] = v
    write_rows(arms, list(rows[0].keys()), rows)
    out = tmp_path / "out"
    assert S.main(["price", "--arms", str(arms), "--truth", str(truth), "--out", str(out), "--boot", "100"]) == 0
    run = json.loads((out / "run.json").read_text())
    assert run["counts"]["rows_volume_missing_or_not_positive"] == 4 and run["counts"]["rows_priced"] == 20
    assert len(read_rows(out / "arm_items.csv")) == 20


def test_kcal_lines_only_for_items_with_kcal_per_100g(tmp_path):
    out = run_price(tmp_path)
    cells = read_rows(out / "cells.csv")
    key = lambda ro: [c for c in cells if c["readout"] == ro and c["primary"] == "1" and c["arm"] == "e3" and c["name_kind"] == "true" and c["function"] == "S"][0]   # noqa: E731
    assert key("M")["n_items"] == "3" and key("K")["n_items"] == "2"
    rows = [r for r in read_rows(out / "arm_items.csv") if r["item"] == "Z3"]
    assert rows and all(r["err_kcal_pct_S"] == "" and r["err_mass_pct_S"] != "" and r["kcal_e0_S"] != "" for r in rows)
    run = json.loads((out / "run.json").read_text())
    assert any("no kcal_per_100g" in x for x in run["not_available"])


def test_a_pile_item_is_listed_but_left_out_of_the_summary_of_D(tmp_path):
    out = run_price(tmp_path, pile=True)
    d = read_rows(out / "density_items.csv")
    pile = [r for r in d if r["shape_class"] == "pile"]
    assert len(d) == 3 and len(pile) == 1 and pile[0]["in_summary"] == "0" and pile[0]["err_mass_pct_S"] != "" and "pile" in pile[0]["status"]
    cells = read_rows(out / "cells.csv")
    dcell = [c for c in cells if c["readout"] == "D" and c["function"] == "S"][0]
    assert dcell["n_items"] == "2" and dcell["n_plates"] == "2"
    ok = [r for r in d if r["in_summary"] == "1"]
    errs = [abs(float(r["err_mass_pct_S"])) for r in ok]
    assert float(dcell["median_abs"]) == pytest.approx(float(np.median(errs)), rel=1e-9)
    for r in ok:                                                       # D by hand: S at the displacement volume with the true name against the weighed mass
        assert float(r["err_mass_pct_F1"]) == pytest.approx(100 * (float(r["mass_g_F1"]) - float(r["mass_true_g"])) / float(r["mass_true_g"]), rel=1e-9)


def test_fewer_than_two_plates_in_a_run_prints_no_interval(tmp_path):
    out = run_price(tmp_path, plates=("X", "X", "X"))
    cells = read_rows(out / "cells.csv")
    assert cells and all(c["median_abs_lo"] == "" and c["mean_signed_lo"] == "" for c in cells)
    assert all(p["mean_diff_lo"] == "" for p in read_rows(out / "paired.csv"))
    two = run_price(tmp_path / "two", plates=("X", "X", "Y"))
    assert any(c["mean_signed_lo"] != "" for c in read_rows(two / "cells.csv"))


def test_a_second_version_with_a_copy_of_the_table_equals_the_first(tmp_path):
    for n in ("table.json", "halfwidths.json", "resid_true_volume.csv"):
        (tmp_path / ("v2_" + n)).write_bytes((FROZEN / n).read_bytes())
    out = run_price(tmp_path, "--table2", str(tmp_path / "v2_table.json"), "--halfwidths2", str(tmp_path / "v2_halfwidths.json"), "--resid2", str(tmp_path / "v2_resid_true_volume.csv"))
    rows = read_rows(out / "arm_items.csv")
    for r in rows:
        for c in ("mass_g", "density_g_ml", "source", "row_n", "row_category", "kcal_e0", "err_mass_pct", "err_kcal_pct"):
            assert r[f"{c}_F1"] == r[f"{c}_F2"]
    cells = read_rows(out / "cells.csv")
    for c in cells:
        if c["function"] == "F1":
            twin = [x for x in cells if x["function"] == "F2" and all(x[k] == c[k] for k in ("readout", "cell", "quantity", "arm", "name_kind"))]
            assert len(twin) == 1 and all(twin[0][k] == c[k] for k in ("n_items", "median_abs", "mean_signed", "median_abs_lo", "mean_signed_hi"))
    f2 = [p for p in read_rows(out / "paired.csv") if p["function"] == "F2" and p["reference"] == "F1"]
    assert f2 and all(float(p["mean_diff"]) == 0.0 for p in f2 if p["mean_diff"] != "")
    ranges = read_rows(out / "ranges.csv")
    assert {r["function"] for r in ranges} == {"F1", "F2"} and all(r["share"] != "" for r in ranges)
    run = json.loads((out / "run.json").read_text())
    assert [f["label"] for f in run["functions"]] == ["F1", "F2"] and run["functions"][1]["table_sha256"] == run["functions"][0]["table_sha256"]
    assert "F2 (exploratory)" in (out / "tables.md").read_text() and run["f2_status"] == "exploratory"           # not logged in advance: labelled exploratory
    v2 = ["--table2", str(tmp_path / "v2_table.json"), "--halfwidths2", str(tmp_path / "v2_halfwidths.json")]
    rc, text = indep(out, *v2)
    assert rc == 0 and "0 mismatches" in text.splitlines()[-1], text[-500:]
    out3 = tmp_path / "registered"
    assert S.main(["price", "--arms", str(tmp_path / "arms.csv"), "--truth", str(tmp_path / "truth.csv"), "--out", str(out3), "--boot", "100", *v2, "--resid2", str(tmp_path / "v2_resid_true_volume.csv"),
                   "--f2-status", "registered", "--item-table"]) == 0
    md3 = (out3 / "tables.md").read_text()
    assert "F2 (exploratory)" not in md3 and "## Per scan and item" in md3 and json.loads((out3 / "run.json").read_text())["f2_status"] == "registered"
    rc, text = indep(out3, *v2)                                                                                 # the check also reads the per-scan, per-item table
    assert rc == 0 and "0 mismatches" in text.splitlines()[-1] and "(per scan and item)" in text, text[-500:]
    # without a residual file the F2 range at E3 says so
    out2 = tmp_path / "no_resid"
    arms, truth = tmp_path / "arms.csv", tmp_path / "truth.csv"
    assert S.main(["price", "--arms", str(arms), "--truth", str(truth), "--out", str(out2), "--boot", "100", "--table2", str(tmp_path / "v2_table.json"),
                   "--halfwidths2", str(tmp_path / "v2_halfwidths.json")]) == 0
    e3 = [r for r in read_rows(out2 / "ranges.csv") if r["range"] == "E3" and r["function"] == "F2"]
    assert e3 and all(r["share"] == "" and "not available" in r["h_note"] for r in e3)


def test_a_second_version_needs_both_files(tmp_path):
    arms, truth = generic(tmp_path)
    assert S.main(["price", "--arms", str(arms), "--truth", str(truth), "--out", str(tmp_path / "o"), "--table2", str(FROZEN / "table.json")]) == 2


# ------------------------------------------------------------------------------------------------------------------------------ the adapter
def test_adapter_reads_the_real_headers(world_run):
    out = world_run["out"]
    arms, truth = read_rows(out / "arms_generic.csv"), read_rows(out / "truth_generic.csv")
    assert len(truth) == 5 and {t["item"] for t in truth} == {i[1] for i in ITEMS}
    assert len(arms) == 30 * 5 * 2 and {a["arm"] for a in arms} == {"gate", "e1", "e2", "e3", "e4"} and {a["name_kind"] for a in arms} == {"true", "chain"}
    r = [a for a in arms if a["item"] == "P02a" and a["name_kind"] == "chain"][0]
    assert r["name"] == "tomato" and r["chain_name"] == "tomato" and r["order"] in ("masks-first", "automatic") and r["mode"] in ("guided", "free")
    tv = [x for x in read_rows(world_run["w"]["tv"]) if x["order"] == r["order"] and x["scan_folder"] == r["scan"] and x["item_id"] == "P02a"][0]
    assert float(r["chain_mass_g"]) == pytest.approx(float(tv["stock_ml"]), rel=1e-11) and float(r["chain_kcal"]) == pytest.approx(0.5 * float(tv["stock_ml"]), rel=1e-11)     # the frozen row, not the shipped one
    run = json.loads((out / "run.json").read_text())
    c = run["counts"]
    assert c["tv_rows_read"] == 30 and c["tv_rows_used"] == 30 and c["tv_rows_with_chain_mass"] == 30 and run["sheet_check"]["agree"]
    assert run["checks"]["all"]["rows"] == 30 and run["checks"]["gate_carve"]["rows"] == 30
    assert run["inputs"]["three_volumes"]["sha256"] and run["inputs"]["per_item_all"]["sha256"] and run["inputs"]["items sheet"]["sha256"]
    assert any(x.startswith("F2: not given") for x in run["not_available"]) and not any(x.startswith("WARNING") for x in run["not_available"])


def test_adapter_drops_what_the_registered_readout_drops(tmp_path):
    base = tv_rows()[0]

    def row(**kw):
        return dict(base, **kw)
    extra = [row(scan_valid="False", scan_folder="bad1"), row(status="item not found", scan_folder="bad2"), row(identity_ok="False", scan_folder="bad3"),
             row(valid_volume="False", scan_folder="bad4"), row(item_id="C01a", plate_id="C01", scan_folder="cal1", food_name="ball"), row(carve_ml="", scan_folder="bad5", e2_ml="")]
    w = make_world(tmp_path / "in", tv_extra=extra, sheet_extra=[{"plate_id": "C01", "item_id": "C01a", "kind": "calibration", "food_name": "ball", "mass_before_g": 300, "mass_after_g": 300,
                                                                "disp_1_g": 150, "disp_2_g": 150, "disp_3_g": 150, "water_temp_c": 20, "known_volume_ml": 150}])
    out = tmp_path / "out"
    assert S.main(readout_args(w, out)) == 0
    c = json.loads((out / "run.json").read_text())["counts"]
    assert c["tv_rows_read"] == 36 and c["tv_rows_used"] == 31 and c["sheet_items_not_food"] == 1
    assert (c["tv_rows_dropped_scan_not_valid"], c["tv_rows_dropped_status_not_ok"], c["tv_rows_dropped_identity_not_ok"], c["tv_rows_dropped_truth_volume_not_valid"],
            c["tv_rows_dropped_item_not_a_food_item_of_the_sheet"]) == (1, 1, 1, 1, 1)
    assert c["arm_volume_missing_e2"] == 1 and c.get("arm_volume_missing_gate", 0) == 0
    assert not any(a["scan"] in ("bad1", "bad2", "bad3", "bad4", "cal1") for a in read_rows(out / "arms_generic.csv"))


def test_without_the_chain_files_the_reference_lines_say_not_available(tmp_path):
    w = make_world(tmp_path / "in", per_item=False)
    out = tmp_path / "out"
    assert S.main(readout_args(w, out)) == 0
    run = json.loads((out / "run.json").read_text())
    assert any("chain's own mass" in x for x in run["not_available"])
    md = (out / "tables.md").read_text()
    assert "not available (no chain mass in the inputs)" in md and "S on the gate volume against the chain's own mass: not available" in md
    rows = read_rows(out / "arm_items.csv")
    assert all(r["chain_mass_g"] == "" and r["err_mass_pct_chain"] == "" for r in rows) and any(r["name_kind"] == "chain" for r in rows)       # the chain's NAME comes from three_volumes.csv
    assert all(p["n_items"] == "0" for p in read_rows(out / "paired.csv") if p["reference"] == "chain")


def test_per_item_from_the_fetched_run_files_equals_the_csv(tmp_path):
    tv = tv_rows(orders=("masks-first", "automatic"))
    fetch = tmp_path / "fetch"
    by = {}
    for r in per_item_rows(tv):
        if r["pipeline"] != "frozen":
            continue
        by.setdefault((r["order"], r["arm"], r["scan_folder"]), []).append({"id": int(r["item_id"]), "name": r["name"], "mass_g": float(r["mass_g"]), "kcal": float(r["kcal"])})
    for (order, arm, scan), items in by.items():
        d = fetch / ("root" if order == "automatic" else "root_m") / "runs" / arm / "real"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{scan}.json").write_text(json.dumps({"status": "ok", "items": items}))
        (d / f"{scan}.lift.json").write_text(json.dumps({"items": [{"id": 99, "name": "never read", "mass_g": 1, "kcal": 1}]}))
    write_rows(tmp_path / "pi.csv", PERITEM_HEADER, per_item_rows(tv))
    a, b = S.per_item_from_fetch(fetch), S.read_per_item(tmp_path / "pi.csv")
    assert a == b and len(a) == 30 and all(k[2] != "never read" for k in a)


def test_a_sheet_that_disagrees_with_the_scored_one_is_flagged(tmp_path):
    w = make_world(tmp_path / "in")
    rows = read_rows(w["tv"])
    for r in rows:
        if r["item_id"] == "P01a":
            r["vol_truth_ml"] = "101.0"
    write_rows(w["tv"], TV_HEADER, rows)
    out = tmp_path / "out"
    assert S.main(readout_args(w, out)) == 0
    run = json.loads((out / "run.json").read_text())
    assert not run["sheet_check"]["agree"] and any(x.startswith("WARNING") for x in run["not_available"])


def test_a_missing_column_or_file_is_a_clear_error(tmp_path, capsys):
    w = make_world(tmp_path / "in")
    rows = read_rows(w["tv"])
    write_rows(w["tv"], [c for c in TV_HEADER if c != "pred_item_id"], rows)
    assert S.main(readout_args(w, tmp_path / "o")) == 2 and "missing column" in capsys.readouterr().err
    assert S.main(["readout", "--three-volumes", str(tmp_path / "nope.csv"), "--items", str(w["items"]), "--out", str(tmp_path / "o")]) == 2


def test_arms_that_are_not_in_the_file_are_listed_and_extra_arms_are_priced(tmp_path):
    w = make_world(tmp_path / "in")
    rows = read_rows(w["tv"])
    for r in rows:
        r["e1s_ml"] = r["e1_ml"]
    write_rows(w["tv"], TV_HEADER + ["e1s_ml"], rows)                                    # an A9-style column is found by name
    out = tmp_path / "out"
    assert S.main(readout_args(w, out, "--arm", "p3=p3_ml", "--arm", "q9=nope_ml")) == 0
    run = json.loads((out / "run.json").read_text())
    arms = {a["arm"] for a in read_rows(out / "arms_generic.csv")}
    assert arms == {"gate", "e1", "e2", "e3", "e4", "e1s"}                                 # p3_ml is a column but blank in every row: counted, not priced
    assert run["counts"]["arm_volume_missing_p3"] == 30 and any(x.startswith("arm q9: column nope_ml is not in") for x in run["not_available"])
    assert "e1s" in {c["arm"] for c in read_rows(out / "cells.csv")} and "| e1s | true | S |" in (out / "tables.md").read_text()


def test_readout_equals_price_on_its_own_generic_tables(world_run, tmp_path):
    out2 = tmp_path / "again"
    assert S.main(["price", "--arms", str(world_run["out"] / "arms_generic.csv"), "--truth", str(world_run["out"] / "truth_generic.csv"), "--out", str(out2), "--boot", "300"]) == 0
    a, b = file_hashes(world_run["out"]), file_hashes(out2)
    for name in ("arm_items.csv", "item_errors.csv", "cells.csv", "paired.csv", "density_items.csv", "ranges.csv", "range_items.csv"):
        assert a[name] == b[name], name


def test_two_runs_are_byte_identical_except_run_json(world_run, tmp_path):
    out2 = tmp_path / "second"
    assert S.main(readout_args(world_run["w"], out2)) == 0
    assert file_hashes(world_run["out"]) == file_hashes(out2)
    assert (out2 / "run.json").exists()


def test_rehearsal_prints_no_numbers_for_D_and_titles_every_table(tmp_path):
    w = make_world(tmp_path / "in")
    out = tmp_path / "out"
    assert S.main(readout_args(w, out, "--rehearsal")) == 0
    md = (out / "tables.md").read_text()
    title = "rehearsal, development data, two scans of one meal"
    assert "not a result: circular" in md and all(title in ln for ln in md.splitlines() if ln.startswith("## ")) and "## Per scan and item" in md
    rc, text = indep(out)                                                                                       # a rehearsal run is also read by the independent check
    assert rc == 0 and "0 mismatches" in text.splitlines()[-1], text[-500:]
    d = read_rows(out / "density_items.csv")
    assert d and not any(c.startswith("mass_g_") for c in d[0].keys()) and all(r["status"] == "not a result: circular" for r in d)
    assert not [c for c in read_rows(out / "cells.csv") if c["readout"] == "D"] and (out / "density_items.csv").read_text().startswith("# not a result: circular")


def test_the_primary_cell_is_guided_in_the_primary_order_and_comes_first(world_run):
    cells = read_rows(world_run["out"] / "cells.csv")
    m = [c for c in cells if c["readout"] == "M"]
    first = m[0]["cell"]
    assert first == "guided scans, stage order masks-first [primary cell]" and {c["primary"] for c in m if c["cell"] == first} == {"1"}
    assert {c["cell"] for c in m} == {"guided scans, stage order masks-first [primary cell]", "guided scans, stage order automatic [descriptive]",
                                      "free scans, stage order masks-first [descriptive]", "free scans, stage order automatic [descriptive]"}
    md = (world_run["out"] / "tables.md").read_text()
    assert md.index("masks-first [primary cell]") < md.index("automatic [descriptive]")
    assert "| true (check) |" in md and md.index("## M, mass") < md.index("## K, kcal") and "| true (check) |" in md[md.index("## K, kcal"):] and "| true (check) |" not in md[:md.index("## K, kcal")]


def test_the_gate_identity_check_counts_the_chain_equal_rows(world_run):
    run = json.loads((world_run["out"] / "run.json").read_text())
    rows = [r for r in read_rows(world_run["out"] / "arm_items.csv") if r["arm"] == "gate" and r["name_kind"] == "chain"]
    eq = sum(1 for r in rows if abs(float(r["mass_g_S"]) - float(r["chain_mass_g"])) <= 1e-6 * float(r["chain_mass_g"]))
    assert run["checks"]["all"]["equal"] == eq and run["checks"]["all"]["rows"] == len(rows)


# ------------------------------------------------------------------------------------------------------------------------------ independent check
def indep(d, *more):
    r = subprocess.run([sys.executable, "-I", str(INDEP), "--dir", str(d)] + list(more), capture_output=True, text=True)
    return r.returncode, r.stdout


def test_the_independent_check_passes_and_finds_a_tampered_file(world_run, tmp_path):
    rc, text = indep(world_run["out"])
    assert rc == 0 and "0 mismatches" in text.splitlines()[-1], text[-600:]
    import shutil
    bad = tmp_path / "bad"
    shutil.copytree(world_run["out"], bad)
    rows = read_rows(bad / "arm_items.csv")
    rows[3]["mass_g_F1"] = str(float(rows[3]["mass_g_F1"]) * 1.01)
    write_rows(bad / "arm_items.csv", list(rows[0].keys()), rows)
    rc, text = indep(bad)
    assert rc == 1 and "0 mismatches" not in text.splitlines()[-1]
    bad2 = tmp_path / "bad2"
    shutil.copytree(world_run["out"], bad2)
    cells = read_rows(bad2 / "cells.csv")
    cells[5]["median_abs"] = str(float(cells[5]["median_abs"]) + 0.5)
    write_rows(bad2 / "cells.csv", list(cells[0].keys()), cells)
    assert indep(bad2)[0] == 1


def test_the_independent_check_covers_D_and_the_ranges(tmp_path):
    out = run_price(tmp_path, pile=True)
    rc, text = indep(out)
    assert rc == 0 and "0 mismatches" in text.splitlines()[-1], text[-600:]
    rows = read_rows(out / "density_items.csv")
    rows[0]["mass_g_S"] = str(float(rows[0]["mass_g_S"]) * 1.2)
    write_rows(out / "density_items.csv", list(rows[0].keys()), rows)
    assert indep(out)[0] == 1


def test_an_arm_file_adds_arms_joined_on_order_scan_and_item(tmp_path):
    w = make_world(tmp_path / "in")
    tv = read_rows(w["tv"])
    sup = [{"order": "masks-first", "scan_folder": r["scan_folder"], "item_id": r["item_id"], "e2s_ml": float(r["carve_ml"]) * 1.1, "e3s_ml": ""}
           for r in tv if r["order"] == "masks-first" and r["mode"] == "guided"]
    write_rows(tmp_path / "support_items.csv", ["order", "scan_folder", "item_id", "e2s_ml", "e3s_ml"], sup)
    out = tmp_path / "out"
    assert S.main(readout_args(w, out, "--arm-file", str(tmp_path / "support_items.csv"), "--arm", "e2s=e2s_ml", "--arm", "e3s=e3s_ml")) == 0
    run = json.loads((out / "run.json").read_text())
    e2s = [a for a in read_rows(out / "arms_generic.csv") if a["arm"] == "e2s"]
    assert len(e2s) == 2 * len(sup) == 20 and {a["order"] for a in e2s} == {"masks-first"} and {a["mode"] for a in e2s} == {"guided"}
    assert run["counts"]["arm_volume_missing_e2s"] == 30 - len(sup) and run["counts"]["arm_volume_missing_e3s"] == 30 and "arm file" in run["inputs"]
    row = [a for a in e2s if a["item"] == "P01a" and a["name_kind"] == "true"][0]
    src = [x for x in tv if x["order"] == "masks-first" and x["scan_folder"] == row["scan"] and x["item_id"] == "P01a"][0]
    assert float(row["volume_ml"]) == pytest.approx(1.1 * float(src["carve_ml"]), rel=1e-11)
    assert "e2s" in {c["arm"] for c in read_rows(out / "cells.csv")}
    write_rows(tmp_path / "noorder.csv", ["scan_folder", "item_id", "e2s_ml"], [dict({k: r[k] for k in ("scan_folder", "item_id")}, e2s_ml=1.0) for r in tv])
    assert S.main(readout_args(w, tmp_path / "o2", "--arm-file", str(tmp_path / "noorder.csv"))) == 2        # no order column: the two stage orders collide


# ------------------------------------------------------------------------------------------------------------------------------ A10.1: version 2 as frozen, the arm-file join
V2_DIR = ROOT / "results" / "par_kcal" / "v2"
INDEP_B = ROOT / "results" / "par_kcal" / "scripts" / "k8_indep_b.py"
ALIAS_NAMES = {"P01a": ("green apple", "green apple;red apple"), "P03a": ("yellow fruit", "yellow fruit")}        # item -> (the chain's name, the aliases of the sheet)


def make_alias_world(tmp):
    """The world of `make_world` in which the chain calls the apple `green apple` (an alias of the sheet; the food has a row) and the unknown food `yellow fruit` (an alias; the food has no row)."""
    w = make_world(tmp)
    tv = read_rows(w["tv"])
    for r in tv:
        if r["item_id"] in ALIAS_NAMES:
            r["pred_name"] = ALIAS_NAMES[r["item_id"]][0]
    write_rows(w["tv"], TV_HEADER, tv)
    write_rows(w["per_item"], PERITEM_HEADER, per_item_rows(tv))
    sh = read_rows(w["items"])
    for r in sh:
        if r["item_id"] in ALIAS_NAMES:
            r["name_aliases"] = ALIAS_NAMES[r["item_id"]][1]
    write_rows(w["items"], SHEET_HEADER, sh, comment="SYNTHETIC SHEET for the tests")
    return w


def support_file(path, tv, keep=lambda r: r["order"] == "masks-first" and r["mode"] == "guided"):
    sup = [{"order": r["order"], "scan_folder": r["scan_folder"], "item_id": r["item_id"], "e1s_ml": float(r["plane_ml"]) * 1.02, "e2s_ml": float(r["carve_ml"]) * 1.1,
            "e3s_ml": float(r["e3_ml"]) * 1.03, "e4s_ml": float(r["e4_ml"]) * 1.04} for r in tv if keep(r)]
    write_rows(path, ["order", "scan_folder", "item_id", "e1s_ml", "e2s_ml", "e3s_ml", "e4s_ml"], sup)
    return sup


@pytest.fixture(scope="module")
def f2():
    return S.Fn.frozen_version2()


@pytest.fixture(scope="module")
def world_v2(tmp_path_factory, f1):
    tmp = tmp_path_factory.mktemp("worldv2")
    w = make_alias_world(tmp / "in")
    sup = support_file(tmp / "support_items.csv", read_rows(w["tv"]))
    assert S.main(readout_args(w, tmp / "out_v1")) == 0
    assert S.main(readout_args(w, tmp / "out", "--version2")) == 0
    assert S.main(readout_args(w, tmp / "out_arm", "--version2", "--arm-file", str(tmp / "support_items.csv"))) == 0
    return {"w": w, "out": tmp / "out", "out_v1": tmp / "out_v1", "out_arm": tmp / "out_arm", "support": tmp / "support_items.csv", "n_support": len(sup)}


def test_version2_path_on_the_real_frozen_files(world_v2):
    from eval import par_kcal_v2 as V
    out = world_v2["out"]
    run = json.loads((out / "run.json").read_text())
    rows = read_rows(out / "arm_items.csv")
    table = json.loads((V2_DIR / "table.json").read_text())
    amap = run["info"]["alias_map_from_sheet"]
    assert amap == {"green apple": "apple", "red apple": "apple", "yellow fruit": "unknownfood"}
    with S.test_names_priceable(False):
        for r in rows:                                                    # every F2 line is par_kcal_v2.price_v2 under the steps in force, with the alias map of the sheet
            x = V.price_v2(r["name"], float(r["volume_ml"]), table, aliases=amap, mode="dsh")
            assert float(r["mass_g_F2"]) == pytest.approx(x["mass_g"], rel=1e-11) and r["source_F2"] == x["density_source"]
            assert (r["resolve_step_F2"] or None) == x["resolve_step"] and (r["row_name_F2"] or None) == x["row_name"]
    apple = [r for r in rows if r["item"] == "P01a" and r["name_kind"] == "chain"]
    assert apple and all((r["resolve_step_F2"], r["row_name_F2"], r["source_F2"], r["source_F1"]) == ("b", "apple", "row", "shipped rule") for r in apple)
    unk = [r for r in rows if r["item"] == "P03a" and r["name_kind"] == "chain"]
    assert unk and all(r["resolve_step_F2"] == "" and r["source_F2"] == "shipped rule" and float(r["mass_g_F2"]) == pytest.approx(float(r["shipped_mass_g"])) for r in unk)
    egg = [r for r in rows if r["item"] == "P02a" and r["name_kind"] == "true"]                  # egg: a row of version 2, none of version 1
    assert egg and all((r["resolve_step_F2"], r["source_F2"], r["source_F1"]) == ("a", "row", "shipped rule") for r in egg)
    assert run["version2"]["steps_in_force"] == ["a", "b"] and run["version2"]["files_verified"] == 13
    assert run["version2"]["freeze_file_sha256"] == hashlib.sha256((V2_DIR / "FREEZE_V2.json").read_bytes()).hexdigest()
    f2d = [f for f in run["functions"] if f["label"] == "F2"][0]
    assert f2d["table_sha256"] == hashlib.sha256((V2_DIR / "table.json").read_bytes()).hexdigest() and f2d["table_rows"] == 55
    assert run["f2_status"] == "exploratory" and "F2 (exploratory)" in (out / "tables.md").read_text()
    assert run["counts"]["rows_F2_row_by_step_b_chain"] > 0 and "items_true_name_has_row_F2" in run["counts"]
    # ranges: the version-2 half-widths; at E3 the version-2 residuals convolved with the development volume errors of version 1
    hw = json.loads((V2_DIR / "halfwidths.json").read_text())
    resid, volerr = V.load_resid_v2(V2_DIR / "resid_true_volume.csv"), H.load_volerr()
    for source in ("row", "shipped rule"):
        want = V.conv_h_v2(hw, resid, volerr, "ip", "mass", source, "C1", "gt")
        assert run["range_convolution"]["half_widths"][f"F2|{source}"] == pytest.approx(want, rel=1e-11)
    dsrc = {r["item"]: r["source_F2"] for r in read_rows(out / "density_items.csv")}
    ri = [r for r in read_rows(out / "range_items.csv") if r["range"] == "D" and r["function"] == "F2"]
    assert ri and all(float(r["h"]) == pytest.approx(hw["half_widths"][f"mass|{dsrc[r['item']]}"]["h"], rel=1e-11) for r in ri)
    assert any(r["range"] == "E3" and r["function"] == "F2" and r["h"] for r in read_rows(out / "range_items.csv"))
    # nothing of S, F1 or the chain's own lines moves when F2 is added
    for name in ("cells.csv", "item_errors.csv", "paired.csv"):
        keep = lambda d: [r for r in read_rows(d / name) if r["function"] in ("chain", "S", "F1")]                      # noqa: E731
        assert keep(out) == keep(world_v2["out_v1"]), name
    a1, a2 = read_rows(world_v2["out_v1"] / "arm_items.csv"), read_rows(out / "arm_items.csv")
    assert len(a1) == len(a2) and all(x == {k: v for k, v in y.items() if not k.endswith("_F2")} for x, y in zip(a1, a2))


def test_the_alias_rule_an_alias_of_the_sheet_reaches_the_row_only_when_its_food_has_one(f1, f2):
    truth = {"a": {"food_name": "apple", "aliases": ["green apple", "Apples", "granny smith"]}, "b": {"food_name": "unknownfood", "aliases": ["yellow fruit", "granny smith"]},
             "c": {"food_name": "banana", "aliases": ["-", "fresh banana"]}}
    amap, info = S.sheet_alias_map(truth)
    assert amap == {"green apple": "apple", "yellow fruit": "unknownfood", "fresh banana": "banana"}              # `Apples` is the food's own name; `granny smith` is claimed by two foods
    assert info["aliases_left_out_ambiguous"] == ["granny smith"] and info["aliases_left_out_empty_after_normalising"] == ["-"]
    with S.test_names_priceable(False):
        x = S.price_one("green apple", 100.0, [f1, f2], ["green apple"], amap)["f"]
        assert x["F1"]["source"] == "shipped rule"                                                               # version 1 ignores aliases
        assert (x["F2"]["source"], x["F2"]["resolve_step"], x["F2"]["row_name"], x["F2"]["row_category"]) == ("row", "b", "apple", "Apple")
        assert x["F2"]["mass_g"] == pytest.approx(100.0 * f2.table["rows"]["apple"]["d_shrunk"], rel=1e-12)
        y = S.price_one("yellow fruit", 100.0, [f2], None, amap)["f"]["F2"]                                      # the alias of a food that has no row: no row
        assert (y["source"], y["resolve_step"], y["row_n"]) == ("shipped rule", None, None)
        z = S.price_one("granny smith", 100.0, [f2], None, amap)["f"]["F2"]                                      # left out of the map: no row
        assert z["source"] == "shipped rule" and z["resolve_step"] is None
        g = S.price_one("granny smith", 100.0, [f2], None, {"granny smith": "apple"})["f"]["F2"]                 # in the map, but the guard of A4 item 6 (kind pile against single) blocks it
        assert g["source"] == "shipped rule" and g["resolve_step"] is None
    assert f2.resolve("apple", None, {})[1] == "a" and f2.resolve("Apples", None, {})[1] == "a" and f1.resolve("apple")[1] == "a"


def test_an_arm_file_that_joins_on_no_row_says_so(tmp_path, capsys):
    w = make_world(tmp_path / "in")
    write_rows(tmp_path / "support_items.csv", ["order", "scan_folder", "item_id", "e1s_ml", "e2s_ml", "e3s_ml", "e4s_ml"],
               [{"order": "masks-first", "scan_folder": "P99_g1", "item_id": "P99a", "e1s_ml": 10, "e2s_ml": 11, "e3s_ml": 12, "e4s_ml": 13}])
    out = tmp_path / "out"
    assert S.main(readout_args(w, out, "--arm-file", str(tmp_path / "support_items.csv"))) == 0
    err = capsys.readouterr().err
    assert "joins on 0 of the 30 used rows" in err and "support_items.csv" in err and "e1s_ml, e2s_ml, e3s_ml, e4s_ml" in err
    run = json.loads((out / "run.json").read_text())
    af = run["arm_file"]
    assert af["joins_on_zero_rows"] is True and af["three_volume_rows_used"] == 30 and af["three_volume_rows_used_that_found_their_key"] == 0 and af["file_rows"] == 1
    assert af["file_rows_matched_by_a_used_row"] == 0 and any("joins on 0 of the 30 used rows" in x for x in run["not_available"])
    na_part = (out / "tables.md").read_text().split("## Not available")[1]
    assert "joins on 0 of the 30 used rows" in na_part
    assert not any(a["arm"] in ("e1s", "e2s", "e3s", "e4s") for a in read_rows(out / "arms_generic.csv"))
    assert af["three_volume_rows_used_with_a_volume"] == 0
    # a file whose keys are found but whose volumes are all empty (a plate without a measured plate floor) gives no line either: the same message, other words
    sup = support_file(tmp_path / "support_empty.csv", read_rows(w["tv"]))
    write_rows(tmp_path / "support_empty.csv", ["order", "scan_folder", "item_id", "status_a9", "e1s_ml", "e2s_ml", "e3s_ml", "e4s_ml"],
               [dict(r, status_a9="ok", e1s_ml="", e2s_ml="", e3s_ml="", e4s_ml="") for r in sup])
    assert S.main(readout_args(w, tmp_path / "out3", "--arm-file", str(tmp_path / "support_empty.csv"))) == 0
    err = capsys.readouterr().err
    assert "joins on 0 rows with a volume: 10 of the 30 used rows" in err and "status_a9" not in err and "e1s_ml, e2s_ml, e3s_ml, e4s_ml" in err        # only the priced columns are named
    af3 = json.loads((tmp_path / "out3" / "run.json").read_text())["arm_file"]
    assert af3["joins_on_zero_rows"] is True and af3["three_volume_rows_used_that_found_their_key"] == 10 and af3["three_volume_rows_used_with_a_volume"] == 0
    assert "joins on 0 rows with a volume" in (tmp_path / "out3" / "tables.md").read_text().split("## Not available")[1]
    # a file with no volume column that is not already in three_volumes.csv is said too
    write_rows(tmp_path / "plain.csv", ["scan_folder", "item_id"], [{"scan_folder": "P01_g1", "item_id": "P01a"}])
    assert S.main(readout_args(w, tmp_path / "out2", "--arm-file", str(tmp_path / "plain.csv"))) == 0
    assert "no volume column" in capsys.readouterr().err


def test_an_arm_file_that_joins_records_the_join_and_prints_nothing(world_v2):
    run = json.loads((world_v2["out_arm"] / "run.json").read_text())
    af = run["arm_file"]
    assert af["joins_on_zero_rows"] is False and af["three_volume_rows_used"] == 30 and af["three_volume_rows_used_that_found_their_key"] == world_v2["n_support"] == 10
    assert af["file_rows"] == 10 and af["file_rows_matched_by_a_used_row"] == 10 and af["arm_columns_priced_from_the_file"] == ["e1s_ml", "e2s_ml", "e3s_ml", "e4s_ml"]
    assert af["three_volume_rows_used_with_a_volume"] == 10
    assert not any("joins on 0" in x for x in run["not_available"])
    rows = read_rows(world_v2["out_arm"] / "arm_items.csv")
    assert {r["arm"] for r in rows if r["arm"].endswith("s")} == {"e1s", "e2s", "e3s", "e4s"}
    assert len([r for r in rows if r["arm"] == "e3s" and r["name_kind"] == "true"]) == 10
    assert "e3s" in {c["arm"] for c in read_rows(world_v2["out_arm"] / "cells.csv")}


def test_a_version_2_hash_that_differs_stops_the_run_before_the_folder_is_read(tmp_path, monkeypatch, capsys):
    import shutil
    rec = json.loads((V2_DIR / "FREEZE_V2.json").read_text())
    scratch = tmp_path / "copy"
    for rel in list(rec["files"]) + ["results/par_kcal/v2/FREEZE_V2.json"]:
        (scratch / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, scratch / rel)
    assert S.Fn.frozen_version2(root=scratch).label == "F2"                                                    # an unchanged copy passes
    t = scratch / "results" / "par_kcal" / "v2" / "table.json"
    t.write_bytes(t.read_bytes() + b" ")                                                                       # one byte more: the sha256 in FREEZE_V2.json no longer fits
    with pytest.raises(S.SessionError, match="version 2 is not verified"):
        S.Fn.frozen_version2(root=scratch)
    monkeypatch.setattr(S, "V2_ROOT", scratch)                                                                 # the command: the same refusal, exit status 2, no table written
    w = make_world(tmp_path / "in")
    out = tmp_path / "out"
    assert S.main(readout_args(w, out, "--version2")) == 2
    assert "version 2 is not verified" in capsys.readouterr().err and not (out / "tables.md").exists() and not (out / "run.json").exists()
    monkeypatch.undo()
    t.write_bytes(t.read_bytes()[:-1])                                                                         # restored: passes again
    assert S.Fn.frozen_version2(root=scratch).label == "F2"


def test_version2_excludes_the_table_options(tmp_path, capsys):
    w = make_world(tmp_path / "in")
    assert S.main(readout_args(w, tmp_path / "out", "--version2", "--table2", str(FROZEN / "table.json"), "--halfwidths2", str(FROZEN / "halfwidths.json"))) == 2
    assert "cannot be combined" in capsys.readouterr().err


def indep_b(d, *more):
    r = subprocess.run([sys.executable, "-I", str(INDEP_B), "--dir", str(d)] + list(more), capture_output=True, text=True)
    return r.returncode, r.stdout


def test_the_independent_check_b_covers_version_2_and_the_arm_file(world_v2, tmp_path):
    import shutil
    for key in ("out", "out_arm"):
        rc, text = indep_b(world_v2[key])
        assert rc == 0 and "0 mismatches" in text.splitlines()[-1], text[-800:]
    assert "arm file" in indep_b(world_v2["out_arm"])[1]
    bad = tmp_path / "bad_step"                                                                               # a wrong resolution step of F2
    shutil.copytree(world_v2["out"], bad)
    rows = read_rows(bad / "arm_items.csv")
    k = [i for i, r in enumerate(rows) if r["resolve_step_F2"] == "b"][0]
    rows[k]["resolve_step_F2"] = "a"
    write_rows(bad / "arm_items.csv", list(rows[0].keys()), rows)
    assert indep_b(bad)[0] == 1
    bad2 = tmp_path / "bad_half_width"                                                                        # a wrong F2 half-width at E3
    shutil.copytree(world_v2["out"], bad2)
    run = json.loads((bad2 / "run.json").read_text())
    run["range_convolution"]["half_widths"]["F2|row"] += 0.01
    (bad2 / "run.json").write_text(json.dumps(run))
    assert indep_b(bad2)[0] == 1
    bad3 = tmp_path / "bad_arm_volume"                                                                        # a wrong volume of an A9 arm
    shutil.copytree(world_v2["out_arm"], bad3)
    rows = read_rows(bad3 / "arm_items.csv")
    k = [i for i, r in enumerate(rows) if r["arm"] == "e2s"][0]
    rows[k]["volume_ml"] = str(float(rows[k]["volume_ml"]) * 1.01)
    write_rows(bad3 / "arm_items.csv", list(rows[0].keys()), rows)
    assert indep_b(bad3)[0] == 1
