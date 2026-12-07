"""Tests of pipeline/eval/c2_s18.py (row S18 of the CONFIRM-2 pre-registration: the parallel session's two calorie lines on the volume of R0 and of T2(C1)).

Synthetic tables only, with a stand-in for the two commands that has the commands' interface (input row_id,name,volume_ml,object_id; output row_id,mass_g,kcal,kcal_lo,kcal_hi,rule; the
rules `row:..|step:a|n:..`, `shipped rule`, `invalid name`, `invalid volume`, and the table suffix of loo).  Every expected number of the synthetic world is derived by hand in the
comments of WORLD below and is compared with the module, never with a second copy of the module's own arithmetic.  The last block runs the real export of the parallel session at the
frozen commit when it is present (self-test, a round trip of made-up rows, the kind function, the whole command line); those tests are skipped without it.

The module under test is loaded from the path in the environment variable C2S18_MODULE when it is set (the mutant runner pipeline/eval/c2_s18_mutants.py uses that), else from the repository."""
import csv
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import frozen_score as FS  # noqa: E402

_spec = importlib.util.spec_from_file_location("c2_s18_under_test", os.environ.get("C2S18_MODULE", str(ROOT / "pipeline/eval/c2_s18.py")))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

B = 200
EXPORT = Path(os.environ.get("C2S18_EXPORT", "/home/nate/data/foodseg_main/s18/par_code"))
IDS_REAL = Path("/home/nate/data/foodseg_par/coord/pack_ids_for_main.csv")
needs_export = pytest.mark.skipif(not ((EXPORT / "EXPORT_COMMIT.txt").exists() and IDS_REAL.exists()), reason="the export of the parallel session's commit is not on this machine")

# ---------------------------------------------------------------------------------------------------------------- the synthetic world
# The stand-in lines.  Table rows (both lines): apple (density 0.80, category Apple), bread (0.30, Bread).  Shipped rule: mass = volume x SHIP[name].  kcal = mass x E0[name] / 100.
ROW_DENS, ROW_CAT = {"apple": 0.80, "bread": 0.30}, {"apple": "Apple", "bread": "Bread"}
SHIP = {"apple": 0.5, "bread": 0.25, "chili": 0.9, "rice": 0.7, "crisps": 0.1}
E0 = {"apple": 52.0, "bread": 265.0, "chili": 40.0, "rice": 130.0, "crisps": 536.0}
NAME_KIND = {"apple": "pieces", "bread": "solid", "chili": "pieces", "rice": "pile", "crisps": "topping", "": "pile"}
VOL_RE = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?\Z")

NAN = np.nan
ITEM_COLUMNS = ["root", "scene", "item", "is_row", "gid", "name", "kind", "gate_path", "object_id", "vol_R0", "vol_T2C1", "mass_volume_ml", "mass_g", "kcal", "kcal_K_T2C1", "true_mass_g", "true_kcal", "mass_suspect"]
# (root scene item is_row gid name kind gate_path object vol_R0 vol_T2C1 mass_volume mass kcal kcal_K_T2C1 true_mass true_kcal suspect)
#  s1 item 1: apple, row rule, carve; chain mass 100 x 0.5 = 50; kcal 26.0; truth 80 g, 41.6 kcal.   Line: 80 g, 41.6 kcal on both volumes (error 0).
#  s1 item 2: rice, shipped rule, carve (the wiring item); chain mass 200 x 0.7 = 140 = the line's; kcal 182.0; T2(C1) volume 150: K = 136.5, line 105 g / 136.5 kcal; truth 150 g, 195 kcal.
#  s1 item 3: a kept item that is no row (apple): chain kcal 2.6, K under T2(C1) 2.08.
#  s2 item 4: chili, shipped, PLANE path: chain mass 40 (raw envelope) but the line gives 50 x 0.9 = 45: exempt from the identity.  kcal 16.0; K 19.2; T2(C1) 60 mL: line 54 g / 21.6.
#  s2 item 5: empty name: rule invalid name (mass 0, kcal 0).  Chain 20 g / 10 kcal.
#  s2 item 6: bread with v_stock 0: rule invalid volume on R0 (chain mass 0, kcal 0); on T2(C1) 40 mL: row, 12 g / 31.8 kcal; K 8.0.
#  s3 item 7: apple flagged mass_suspect (never in an item read-out).  s3 item 8: crisps, kind topping, carve: chain mass 3.0 (thin layer), line 20 x 0.1 = 2.0: exempt (topping).
#  s3 is not in M10's population (kcal_pop 0).
ROWS = [
    ("main", "s1", 1, 1, 1, "apple", "pieces", "carve", "A1", 100, 100, 100, 50.0, 26.0, 26.0, 80, 41.6, 0),
    ("main", "s1", 2, 1, 2, "rice", "pile", "carve", "B1", 200, 150, 200, 140.0, 182.0, 136.5, 150, 195.0, 0),
    ("main", "s1", 3, 0, NAN, "apple", "pieces", "carve", NAN, 10, 8, 10, 5.0, 2.6, 2.08, NAN, NAN, NAN),
    ("main", "s2", 4, 1, 1, "chili", "pieces", "plane", "C1", 50, 60, 50, 40.0, 16.0, 19.2, 45, 18.0, 0),
    ("main", "s2", 5, 1, 2, NAN, "pile", "carve", "D1", 30, 30, 30, 20.0, 10.0, 10.0, 25, 12.0, 0),
    ("main", "s2", 6, 1, 3, "bread", "solid", "carve", "F1", 0, 40, 0, 0.0, 0.0, 8.0, 15, 39.75, 0),
    ("main", "s3", 7, 1, 1, "apple", "pieces", "carve", "A2", 100, 100, 100, 50.0, 26.0, 26.0, 80, 41.6, 1),
    ("main", "s3", 8, 1, 2, "crisps", "topping", "carve", "E1", 20, 12, 20, 3.0, 16.08, 9.648, 10, 53.6, 0),
]
PLATES = [("main", "s1", 41.6 + 195.0 + 100.0, 1), ("main", "s2", 18.0 + 12.0 + 39.75, 1), ("main", "s3", 41.6 + 53.6, 0)]     # s1 holds a missed item of 100 kcal
IDS = [("A1", "Apple", "test", "test_in_v2_33", "1"), ("A2", "Apple", "test", "test_heldout_102", "1"), ("B1", "Rice", "train", "dev_210", "1"), ("C1", "Chili", "train", "dev_210", "1"),
       ("D1", "Apple", "train", "test_in_v2_33", "1"), ("F1", "Bread", "train", "dev_210", "1"), ("E1", "Crisps", "val", "dev_210", "1")]
# what the lines give, by hand (mass, kcal), found items 1 2 4 5 6 7 8
LINE = {"R0": {1: (80.0, 41.6), 2: (140.0, 182.0), 4: (45.0, 18.0), 5: (0.0, 0.0), 6: (0.0, 0.0), 7: (80.0, 41.6), 8: (2.0, 10.72)},
        "T2C1": {1: (80.0, 41.6), 2: (105.0, 136.5), 4: (54.0, 21.6), 5: (0.0, 0.0), 6: (12.0, 31.8), 7: (80.0, 41.6), 8: (1.2, 6.432)}}
TRUE_M = {1: 80.0, 2: 150.0, 4: 45.0, 5: 25.0, 6: 15.0, 7: 80.0, 8: 10.0}
TRUE_K = {1: 41.6, 2: 195.0, 4: 18.0, 5: 12.0, 6: 39.75, 7: 41.6, 8: 53.6}
OWN_M = {1: 50.0, 2: 140.0, 4: 40.0, 5: 20.0, 6: 0.0, 7: 50.0, 8: 3.0}
OWN_K = {1: 26.0, 2: 182.0, 4: 16.0, 5: 10.0, 6: 0.0, 7: 26.0, 8: 16.08, 3: 2.6}
KT2 = {1: 26.0, 2: 136.5, 4: 19.2, 5: 10.0, 6: 8.0, 7: 26.0, 8: 9.648, 3: 2.08}
POP = [1, 2, 4, 5, 6, 8]                                    # found, both truths, not suspect
SCENE_OF = {1: "s1", 2: "s1", 3: "s1", 4: "s2", 5: "s2", 6: "s2", 7: "s3", 8: "s3"}
STRATUM_OF = {1: "test_in_v2_33", 2: "dev_210", 4: "dev_210", 5: "test_in_v2_33", 6: "dev_210", 7: "test_heldout_102", 8: "dev_210"}


def make_world():
    items = pd.DataFrame(ROWS, columns=ITEM_COLUMNS)
    plates = pd.DataFrame(PLATES, columns=["root", "scene", "T", "kcal_pop"])
    idt = pd.DataFrame(IDS, columns=["object_id", "category", "split", "stratum", "loo_has_own_category_row"])
    return items, plates, idt


def write_world(tmp_path, items, plates, idt):
    ip, pp, dp = tmp_path / "items.csv", tmp_path / "plates.csv", tmp_path / "ids.csv"
    items.to_csv(ip, index=False, na_rep="")
    plates.to_csv(pp, index=False, na_rep="")
    idt.to_csv(dp, index=False)
    return ip, pp, dp


def fmt(x):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else "%.12g" % x


def make_fake_price(ship_scale=1.0, calls=None):
    """A stand-in with the interface of `price --line L`: the rule column, the table suffix of loo, the two invalid rules, 12 significant digits."""
    def price(line, in_csv, out_csv):
        if calls is not None:
            calls.append(line)
        with open(in_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(S.PRICED_COLS)
            for r in rows:
                name, vtxt, oid = r["name"], r["volume_ml"].strip(), r["object_id"]
                tail = ("|table:without:" + oid if oid else "|table:full") if line == "loo" else ""
                if not name:
                    w.writerow([r["row_id"], "", "", "", "", "invalid name"])
                    continue
                v = float(vtxt) if VOL_RE.match(vtxt) else None
                if v is None or not math.isfinite(v) or v <= 0:
                    w.writerow([r["row_id"], "", "", "", "", "invalid volume"])
                    continue
                if name in ROW_DENS:
                    mass, rule = v * ROW_DENS[name], f"row:{name}|step:a|n:3{tail}"
                else:
                    mass, rule = v * SHIP[name] * ship_scale, "shipped rule" + tail
                w.writerow([r["row_id"], fmt(mass), fmt(mass * E0[name] / 100.0), fmt(0.8 * mass), fmt(1.2 * mass), rule])
        return {"returncode": 0}
    return price


def fake_kinds(names):
    return [NAME_KIND["" if (n is None or (isinstance(n, float) and math.isnan(n))) else n] for n in names]


def fake_selftest():
    return {"returncode": 0, "last_line": "self-test OK", "lines": ["self-test OK"], "stderr": ""}


def gates(tmp_path, world=None, price=None, **kw):
    items, plates, idt = world or make_world()
    ip, pp, dp = write_world(tmp_path, items, plates, idt)
    out = tmp_path / "out"
    logs = []
    kw.setdefault("kinds_fn", fake_kinds)
    kw.setdefault("selftest_fn", fake_selftest)
    rec = S.run_gates(ip, pp, dp, None, out, price_fn=price or make_fake_price(), verify=False, log=logs.append, **kw)
    return (ip, pp, dp, out), rec, logs


def prepared(tmp_path, world=None, price=None):
    """found items joined with the id table and the four priced frames, without the file layer."""
    items, plates, idt = world or make_world()
    found = S.join_ids(S.found_rows(items), idt)
    price = price or make_fake_price()
    runs = {}
    for line in S.LINES:
        for vol in S.VOLUMES:
            inp, outp = tmp_path / f"i_{line}_{vol}.csv", tmp_path / f"o_{line}_{vol}.csv"
            S.write_line_input(found, vol, inp)
            price(line, inp, outp)
            runs[(line, vol)] = S.priced_frame(S.read_priced(outp, list(found["row_id"])))
    return items, plates, idt, found, runs


def pick(df, line, vol, subset, qty, what):
    r = df[(df["line"] == line) & (df["volume"] == vol) & (df["subset"] == subset) & (df["quantity"] == qty) & (df["what"] == what)]
    assert len(r) == 1, (line, vol, subset, qty, what, len(r))
    return r.iloc[0]


def med(xs):
    return float(np.median(np.asarray(xs, float)))


def ape(e, t):
    return 100.0 * abs(e / t - 1.0)


# ================================================================================================================ formats and parsing
def test_frozen_constants_are_the_ones_of_the_item():
    assert S.PAR_COMMIT == "f005ee1e83021d3da461ba381d86057d3d578a92"
    assert S.PACK_SHA256 == "99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb"
    assert S.IDTABLE_SHA256 == "b09c5970af791844005d4fdd45c86ca8550d2793bc836ab03ec592e182cc5dce"
    assert S.NOTE_SHA256 == "56a0586c05d42a2643f05643817c043f50b99c441bcfc3e26801c5549492c0cc"
    assert S.PACK_REL == "results/par_kcal/lines/pack_345.json"
    assert S.WIRING_RTOL == 1e-6 and S.CPG_RTOL == 1e-9 and S.B_DEFAULT == 10000 and S.LINES == ("v2", "loo") and S.VOLUMES == ("R0", "T2C1")
    assert S.VOL_COL == {"R0": "vol_R0", "T2C1": "vol_T2C1"}


def test_the_statistics_are_the_first_scorers():
    assert S.FS.boot1 is FS.boot1 and S.FS.boot2 is FS.boot2


def test_fmt_volume_is_the_number_as_it_is_in_mL():
    assert S.fmt_volume(100) == "100.0"
    assert S.fmt_volume(0.1) == "0.1"
    assert S.fmt_volume(-1.5) == "-1.5"
    assert S.fmt_volume(float("nan")) == "" and S.fmt_volume(float("inf")) == "" and S.fmt_volume(None) == ""
    assert float(S.fmt_volume(1.2345678901234567e-5)) == 1.2345678901234567e-5


def test_classify_rule_all_forms_and_refusal():
    assert S.classify_rule("invalid name") == ("invalid name", None)
    assert S.classify_rule("invalid volume") == ("invalid volume", None)
    assert S.classify_rule("shipped rule") == ("shipped rule", None)
    assert S.classify_rule("shipped rule|table:full") == ("shipped rule", None)
    assert S.classify_rule("shipped rule|table:without:A1") == ("shipped rule", None)
    assert S.classify_rule("row:apple|step:a|n:6") == ("row", "apple")
    assert S.classify_rule("row:apple|step:b|n:6|table:without:metafood3d_Apple_apple_2") == ("row", "apple")
    assert S.classify_rule("row:french fries|step:a|n:2|table:full") == ("row", "french fries")
    with pytest.raises(S.GateError):
        S.classify_rule("shipped rules")
    with pytest.raises(S.GateError):
        S.classify_rule("")


def test_read_priced_refuses_other_columns_and_other_ids(tmp_path):
    p = tmp_path / "o.csv"
    p.write_text("row_id,mass_g,kcal,kcal_lo,kcal_hi,rule\na,1,2,3,4,shipped rule\nb,,,,,invalid name\n")
    assert list(S.read_priced(p, ["a", "b"])["row_id"]) == ["a", "b"]
    with pytest.raises(S.GateError):
        S.read_priced(p, ["b", "a"])
    with pytest.raises(S.GateError):
        S.read_priced(p, ["a"])
    p.write_text("row_id,mass_g,kcal,rule\na,1,2,shipped rule\n")
    with pytest.raises(S.GateError):
        S.read_priced(p, ["a"])


def test_rows_not_priced_count_as_mass_0_and_calories_0():
    raw = pd.DataFrame({"row_id": ["a", "b", "c", "d"], "mass_g": [10.0, np.nan, np.nan, 5.0], "kcal": [20.0, np.nan, np.nan, np.nan], "kcal_lo": np.nan, "kcal_hi": np.nan,
                        "rule": ["row:apple|step:a|n:3", "invalid name", "invalid volume", "shipped rule"]})
    pf = S.priced_frame(raw)
    assert list(pf["status"]) == ["row", "invalid name", "invalid volume", "shipped rule"]
    assert list(pf["priced"]) == [True, False, False, True]
    assert list(pf["mass"]) == [10.0, 0.0, 0.0, 5.0] and list(pf["kcal"]) == [20.0, 0.0, 0.0, 0.0]
    assert list(pf["kcal_missing"]) == [False, False, False, True]               # a priced row without calories counts 0 and is counted
    assert np.isnan(pf["mass_raw"].iloc[1]) and np.isnan(pf["kcal_raw"].iloc[2])
    bad = raw.copy()
    bad.loc[0, "mass_g"] = np.nan
    with pytest.raises(S.GateError):
        S.priced_frame(bad)


def test_unpriced_counts_per_line_and_volume(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    u = S.unpriced_counts(runs)
    r0 = u[(u["line"] == "v2") & (u["volume"] == "R0")].iloc[0]
    t2 = u[(u["line"] == "loo") & (u["volume"] == "T2C1")].iloc[0]
    assert (r0["n_found"], r0["n_invalid_name"], r0["n_invalid_volume"]) == (7, 1, 1)          # item 5 has no name, item 6 has no volume on R0
    assert (t2["n_invalid_name"], t2["n_invalid_volume"]) == (1, 0)                              # on T2(C1) item 6 has a volume
    assert r0["n_row"] == 2 and r0["n_shipped_rule"] == 3 and t2["n_row"] == 3 and t2["n_shipped_rule"] == 3


def test_write_line_input_gives_the_chains_name_as_it_is_and_the_reported_volume(tmp_path):
    items, plates, idt = make_world()
    items.loc[0, "name"] = " Apple, red "
    items.loc[0, "mass_volume_ml"] = 128.0                                                       # the stored mass volume differs from the reported volume: never fed
    found = S.join_ids(S.found_rows(items), idt)
    for vol, expect in (("R0", [100, 200, 50, 30, 0, 100, 20]), ("T2C1", [100, 150, 60, 30, 40, 100, 12])):
        p = tmp_path / f"in_{vol}.csv"
        S.write_line_input(found, vol, p)
        with open(p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert list(rows[0].keys()) == ["row_id", "name", "volume_ml", "object_id"]
        assert [r["row_id"] for r in rows] == ["main|s1|1", "main|s1|2", "main|s2|4", "main|s2|5", "main|s2|6", "main|s3|7", "main|s3|8"]
        assert [r["name"] for r in rows] == [" Apple, red ", "rice", "chili", "", "bread", "apple", "crisps"]
        assert [float(r["volume_ml"]) for r in rows] == [float(x) for x in expect]
        assert [r["object_id"] for r in rows] == ["A1", "B1", "C1", "D1", "F1", "A2", "E1"]
    assert not open(p).read().count("\r")


def test_read_items_checks_the_table(tmp_path):
    items, plates, idt = make_world()
    ip, pp, dp = write_world(tmp_path, items, plates, idt)
    got = S.read_items(ip)
    assert len(got) == 8 and got["name"].isna().sum() == 1 and pd.isna(got.loc[4, "name"])
    assert got["vol_R0"].tolist()[:2] == [100.0, 200.0] and got["is_row"].tolist() == [1, 1, 0, 1, 1, 1, 1, 1]
    for mutate, msg in ((lambda d: d.assign(item=[1] * len(d), scene="s1"), "not unique"), (lambda d: d.assign(gate_path=d["gate_path"].replace("plane", "x")), "gate_path"),
                        (lambda d: d.assign(mass_suspect=d["mass_suspect"].where(d["item"] != 4, np.nan)), "mass_suspect")):
        bad = mutate(items.copy())
        bp = tmp_path / "bad.csv"
        bad.to_csv(bp, index=False, na_rep="")
        with pytest.raises(S.GateError, match=msg):
            S.read_items(bp)
    miss = tmp_path / "miss.csv"
    items.drop(columns=["kcal"]).to_csv(miss, index=False)
    with pytest.raises(S.GateError, match="columns missing"):
        S.read_items(miss)


# ================================================================================================================ gates before the run
def test_id_join_is_exact_and_the_stratum_follows_the_object_not_the_name(tmp_path):
    items, plates, idt = make_world()
    found = S.found_rows(items)
    j = S.join_ids(found, idt)
    assert list(j["stratum"]) == [STRATUM_OF[i] for i in (1, 2, 4, 5, 6, 7, 8)]
    assert list(j["category"]) == ["Apple", "Rice", "Chili", "Apple", "Bread", "Apple", "Crisps"]
    assert j.loc[0, "name"] == "apple" and j.loc[5, "name"] == "apple" and j.loc[0, "stratum"] != j.loc[5, "stratum"]      # same name, two objects, two strata
    rep = S.id_join_report(found, idt)
    assert (rep["n_found"], rep["n_empty"], rep["n_unknown"], rep["n_distinct_ids"]) == (7, 0, 0, 7)


def test_id_join_refuses_unknown_empty_and_duplicate_ids(tmp_path):
    items, plates, idt = make_world()
    found = S.found_rows(items)
    f = found.copy()
    f.loc[0, "object_id"] = "ZZ"
    with pytest.raises(S.GateError, match="do not join"):
        S.join_ids(f, idt)
    assert S.id_join_report(f, idt)["unknown_ids"] == ["ZZ"]
    f = found.copy()
    f.loc[1, "object_id"] = np.nan
    with pytest.raises(S.GateError, match="do not join"):
        S.join_ids(f, idt)
    f.loc[1, "object_id"] = "  "
    with pytest.raises(S.GateError, match="do not join"):
        S.join_ids(f, idt)
    p = tmp_path / "dup.csv"
    pd.concat([idt, idt.iloc[[0]]]).to_csv(p, index=False)
    with pytest.raises(S.GateError, match="twice"):
        S.read_id_table(p)


def test_verify_frozen_refuses_a_wrong_pack(tmp_path):
    exp = tmp_path / "exp"
    (exp / "results/par_kcal/lines").mkdir(parents=True)
    pack = exp / S.PACK_REL
    pack.write_text("not the pack\n")
    (pack.parent / "pack_345.json.sha256").write_text(S.PACK_SHA256 + "  pack_345.json\n")
    ids = tmp_path / "ids.csv"
    ids.write_text("object_id,category,stratum\n")
    with pytest.raises(S.GateError, match="wrong pack"):
        S.verify_frozen(exp, ids)
    with pytest.raises(S.GateError, match="not in the export"):
        S.verify_frozen(tmp_path / "nowhere", ids)


# ================================================================================================================ the wiring identity
def test_wiring_identity_population_is_shipped_rule_carve_not_topping(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    for line in S.LINES:
        w = S.wiring_identity(found, runs[(line, "R0")])
        # item 2 only: items 1 and 7 have a table row (chain 50, line 80), item 4 is on the plane path (chain 40, line 45), item 8 is a topping (3.0 against 2.0), items 5 and 6 are not priced
        assert (w["n_population"], w["n_fail"], w["ok"]) == (1, 0, True)
        assert w["max_rel_diff"] <= 1e-12 and w["rtol"] == 1e-6


def test_wiring_identity_tolerance_is_one_in_a_million_relative_and_inclusive(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    pr = runs[("v2", "R0")].copy()
    i2 = 1                                                            # found item 2 (rice) is row 1 of the found table
    for factor, ok in ((1 + 0.9e-6, True), (1 + 1.1e-6, False), (1 - 1.1e-6, False), (1.0, True)):
        p2 = pr.copy()
        p2.loc[i2, "mass_raw"] = 140.0 * factor
        w = S.wiring_identity(found, p2)
        assert w["ok"] is ok, factor
        assert w["n_fail"] == (0 if ok else 1) and w["failing_row_ids"] == ([] if ok else ["main|s1|2"])
    p2 = pr.copy()
    p2.loc[i2, "mass_raw"] = 140.0 * 1.001                            # an error of 1e-3 relative is a wiring error
    assert not S.wiring_identity(found, p2)["ok"]


def test_wiring_identity_chain_mass_zero_missing_and_empty_population(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    pr = runs[("v2", "R0")]
    f2 = found.copy()
    f2.loc[1, "mass_g"] = np.nan
    assert not S.wiring_identity(f2, pr)["ok"]                         # a population item without a chain mass fails
    f3 = found.copy()
    f3.loc[1, "mass_g"] = 0.0
    assert not S.wiring_identity(f3, pr)["ok"]                         # the line gives 140, the chain 0
    only_rows = found.iloc[[0, 3]].reset_index(drop=True)              # items 1 and 5: no shipped-rule carve item at all
    w = S.wiring_identity(only_rows, pr.iloc[[0, 3]].reset_index(drop=True))
    assert w["n_population"] == 0 and not w["ok"]                      # open choice 8: nothing to compare stops the run


def test_wiring_identity_ignores_rows_that_are_not_priced(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    pr = runs[("v2", "R0")].copy()
    pr.loc[1, ["status", "priced"]] = ["invalid volume", False]        # the one population item is not priced: exempt, and then nothing is left to compare
    w = S.wiring_identity(found, pr)
    assert w["n_population"] == 0


def test_kind_diagnostics_counts_and_the_mask_of_equal_kinds():
    f = pd.DataFrame({"row_id": list("abcdef"), "name": list("abcdef"), "gate_path": ["carve", "carve", "carve", "carve", "plane", "carve"],
                      "kind": ["single", "pieces", "single", "pieces", "single", "pieces"], "vol_R0": [100.0] * 6, "mass_volume_ml": [128.0, 100.0, 128.0, 100.0, 128.0, 128.0]})
    nk = ["single", "pieces", "pieces", "single", "pieces", "pieces"]
    d = S.kind_diagnostics(f, nk)
    assert d["n_carve_found"] == 5
    assert d["n_kind_differs"] == 2                                   # c (stored single, name pieces) and d (stored pieces, name single); the plane item e is not counted
    assert d["n_ratio_mismatch"] == 3                                 # c: 1.28 for a non-single; d: 1.0 for a single; f: 1.28 for a non-single name
    assert list(d["kinds_equal_mask"]) == [True, True, False, False, False, True]      # the mask is the kind condition alone: f has equal kinds although its ratio is not that of its kind
    assert {e["row_id"] for e in d["examples"]} == {"c", "d", "f"}


def test_kind_diagnostics_zero_when_everything_agrees(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    d = S.kind_diagnostics(found, fake_kinds(list(found["name"])))
    assert (d["n_kind_differs"], d["n_ratio_mismatch"]) == (0, 0) and d["n_carve_found"] == 6                    # items 1 2 5 6 7 8 are on the carve path, item 4 is not


def test_the_kind_condition_leaves_out_the_item_whose_kinds_differ_and_lists_it(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    f2 = found.copy()
    f2.loc[1, "kind"] = "single"                                      # the chain's item 2 was a single at the volume stage, but its name says pile
    f2.loc[1, "mass_volume_ml"] = 256.0
    f2.loc[1, "mass_g"] = 140.0 * 1.28                                # so the chain's mass is 1.28 times the line's: the identity without the kind condition fails, for a reason that is not wiring
    nk = fake_kinds(list(f2["name"]))
    pr = runs[("v2", "R0")]
    assert not S.wiring_identity(f2, pr)["ok"]
    w = S.wiring_identity(f2, pr, nk)
    assert w["n_population"] == 0 and not w["ok"]                     # the only population item is left out by the kind condition (an empty evaluation is no pass, open choice 8)
    lo = S.left_out_by_kind(f2, pr, nk)
    assert [(e["row_id"], e["stored_kind"], e["name_kind"], e["in_population_without_kind_condition"], e["identity_holds"]) for e in lo] == [("main|s1|2", "single", "pile", True, False)]
    assert lo[0]["rel_diff"] == pytest.approx(0.21875, rel=1e-9) and lo[0]["chain_mass_g"] == pytest.approx(179.2) and lo[0]["line_mass_g"] == pytest.approx(140.0)
    f3 = found.copy()
    f3.loc[0, "kind"] = "single"                                      # item 1 (a table row): its kinds differ too, but it is outside the identity's population for another reason
    e = S.left_out_by_kind(f3, pr, nk)
    assert [(x["row_id"], x["in_population_without_kind_condition"], x["identity_holds"]) for x in e] == [("main|s1|1", False, None)]


# ================================================================================================================ the loo suffix
def test_loo_suffix_gate_passes_on_correct_suffixes_and_exempts_rows_not_priced(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    for vol in S.VOLUMES:
        g = S.loo_suffix_check(found, runs[("loo", vol)])
        assert g["ok"] and g["n_fail"] == 0
    assert S.loo_suffix_check(found, runs[("loo", "R0")])["n_priced"] == 5          # items 1 2 4 7 8 (5 and 6 are not priced)


def test_loo_suffix_gate_fails_on_another_object_on_full_table_and_on_a_longer_id(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    for new in ("row:apple|step:a|n:3|table:without:A2",                  # another object left out
                "row:apple|step:a|n:3|table:full",                         # nothing left out although the row has an object
                "row:apple|step:a|n:3|table:without:xA1",                  # an id that merely ends like the right one
                "row:apple|step:a|n:3",                                    # no suffix
                "row:apple|step:a|n:3|table:without:A1|table:without:A2"):
        pr = runs[("loo", "R0")].copy()
        pr.loc[0, "rule"] = new
        g = S.loo_suffix_check(found, pr)
        assert not g["ok"] and g["failing_row_ids"] == ["main|s1|1"], new
    pr = runs[("loo", "R0")].copy()
    pr.loc[0, "rule"] = "row:apple|step:a|n:3|table:without:A1"
    assert S.loo_suffix_check(found, pr)["ok"]


# ================================================================================================================ run_gates and run_readouts
ALLOWED_PREFIXES = ("id join", "self-test", "kind counts", "wiring identity", "  without the kind condition", "loo rule suffix", "all gates passed")


def test_run_gates_passes_and_prints_only_gate_results(tmp_path):
    (ip, pp, dp, out), rec, logs = gates(tmp_path)
    assert rec["passed"] and rec["lines"] == ["v2", "loo"] and rec["root"] == "main"
    assert all(l.startswith(ALLOWED_PREFIXES) for l in logs), logs
    assert not any(w in " ".join(logs) for w in ("median", "error", "kcal per", "readout"))
    assert rec["id_join"]["n_unknown"] == 0 and rec["kind_counts"]["n_kind_differs"] == 0 and rec["kind_counts"]["n_ratio_mismatch"] == 0
    assert rec["wiring"]["v2"]["gate"]["n_population"] == 1 and rec["wiring"]["loo"]["gate"]["ok"] and rec["readouts_computed"] is False and rec["verdict"].startswith("all gates passed")
    assert rec["loo_suffix"]["ok"] and rec["loo_suffix_t2c1"]["ok"] and rec["frozen_verified"] is False
    assert len(rec["open_choices"]) == len(S.OPEN_CHOICES) == len({c[0] for c in S.OPEN_CHOICES})
    assert sorted(rec["files"]) == sorted(f"{k}_{l}_{v}.csv" for k in ("in", "priced") for l in S.LINES for v in S.VOLUMES)
    assert json.loads((out / "gates.json").read_text())["passed"] is True
    assert rec["unpriced"][0]["line"] == "v2" and "readout" not in " ".join(logs)


def test_run_gates_stops_when_the_line_is_fed_the_mass_volume(tmp_path):
    items, plates, idt = make_world()
    items["kind"] = items["kind"].where(items["item"] != 2, "single")
    items["mass_volume_ml"] = items["mass_volume_ml"].where(items["item"] != 2, 256.0)         # item 2: the chain stored 200 x 1.28
    items.loc[items["item"] == 2, "kind"] = "single"
    # the chain's mass is the carve-convention mass 200 x 0.7 = 140; fed with the reported volume the line gives 140: the identity holds
    single_rice = lambda names: ["single" if n == "rice" else k for n, k in zip(names, fake_kinds(names))]       # the kind that follows from the name alone is single too: the item stays in the gate's population
    (ip, pp, dp, out), rec, logs = gates(tmp_path, (items, plates, idt), kinds_fn=single_rice)
    assert rec["passed"] and rec["wiring"]["v2"]["gate"]["n_population"] == 1
    # fed with the stored mass volume (256) the line would give 179.2 and the identity would fail: that is what the gate is for
    found = S.join_ids(S.found_rows(items), idt)
    found2 = found.copy()
    found2["vol_R0"] = found2["mass_volume_ml"]
    price = make_fake_price()
    inp, outp = tmp_path / "x_in.csv", tmp_path / "x_out.csv"
    S.write_line_input(found2, "R0", inp)
    price("v2", inp, outp)
    pr = S.priced_frame(S.read_priced(outp, list(found2["row_id"])))
    assert not S.wiring_identity(found, pr)["ok"]


def test_run_gates_stops_on_a_wrong_line_mass_and_records_it(tmp_path):
    with pytest.raises(S.GateError, match="a gate failed"):
        gates(tmp_path, price=make_fake_price(ship_scale=1.001))
    rec = json.loads((tmp_path / "out" / "gates.json").read_text())
    assert rec["passed"] is False and rec["wiring"]["v2"]["gate"]["n_fail"] == 1
    assert not (tmp_path / "out" / "readouts.json").exists()


def test_run_gates_unknown_id_stops_before_any_command_is_run(tmp_path):
    items, plates, idt = make_world()
    items.loc[1, "object_id"] = "ZZ"
    calls = []
    with pytest.raises(S.GateError, match="do not join"):
        gates(tmp_path, (items, plates, idt), price=make_fake_price(calls=calls))
    assert calls == []
    assert json.loads((tmp_path / "out" / "gates.json").read_text())["passed"] is False


def test_run_gates_self_test_failure_stops(tmp_path):
    def bad():
        raise S.GateError("self-test of the deployment does not print OK")
    with pytest.raises(S.GateError, match="self-test"):
        gates(tmp_path, selftest_fn=bad)


def test_run_gates_loo_suffix_failure_stops(tmp_path):
    base = make_fake_price()

    def broken(line, in_csv, out_csv):
        base(line, in_csv, out_csv)
        if line == "loo":
            t = Path(out_csv).read_text().replace("|table:without:A1", "|table:without:A2")
            Path(out_csv).write_text(t)
    with pytest.raises(S.GateError, match="a gate failed"):
        gates(tmp_path, price=broken)
    rec = json.loads((tmp_path / "out" / "gates.json").read_text())
    assert rec["loo_suffix"]["ok"] is False and rec["wiring"]["loo"]["gate"]["ok"] is True


def test_the_wiring_gate_needs_the_kind_function(tmp_path):
    with pytest.raises(S.GateError, match="kind function"):
        gates(tmp_path, kinds_fn=None)
    assert json.loads((tmp_path / "out" / "gates.json").read_text())["passed"] is False


def test_run_readouts_refuses_without_gates_after_failed_gates_and_after_any_change(tmp_path):
    (ip, pp, dp, out), rec, logs = gates(tmp_path)
    cats = {"v2": ROW_CAT, "loo": ROW_CAT}
    kw = dict(root=None, B=B, require_verified=False, row_categories=cats, log=lambda *_: None)
    with pytest.raises(S.GateError, match="no gates.json"):
        S.run_readouts(tmp_path / "empty", tmp_path / "ro", ip, pp, dp, None, **kw)
    gj = json.loads((out / "gates.json").read_text())
    bad = dict(gj, passed=False)
    (out / "gates.json").write_text(json.dumps(bad))
    with pytest.raises(S.GateError, match="did not pass"):
        S.run_readouts(out, tmp_path / "ro", ip, pp, dp, None, **kw)
    (out / "gates.json").write_text(json.dumps(dict(gj, module_sha256="0" * 64)))
    with pytest.raises(S.GateError, match="different version"):
        S.run_readouts(out, tmp_path / "ro", ip, pp, dp, None, **kw)
    (out / "gates.json").write_text(json.dumps(gj))
    with pytest.raises(S.GateError, match="not verified"):
        S.run_readouts(out, tmp_path / "ro", ip, pp, dp, None, **dict(kw, require_verified=True))
    changed = pd.read_csv(ip, dtype=str, keep_default_na=False)
    changed.loc[0, "true_kcal"] = "99"
    changed.to_csv(tmp_path / "items2.csv", index=False)
    with pytest.raises(S.GateError, match="items_sha256"):
        S.run_readouts(out, tmp_path / "ro", tmp_path / "items2.csv", pp, dp, None, **kw)
    priced = out / "priced_v2_R0.csv"
    priced.write_text(priced.read_text().replace("141", "142") + " ")
    with pytest.raises(S.GateError, match="not the file the gates saw"):
        S.run_readouts(out, tmp_path / "ro", ip, pp, dp, None, **kw)


def test_run_readouts_writes_every_table(tmp_path):
    (ip, pp, dp, out), rec, logs = gates(tmp_path)
    ro = tmp_path / "ro"
    res = S.run_readouts(out, ro, ip, pp, dp, None, root=None, B=B, require_verified=False, row_categories={"v2": ROW_CAT, "loo": ROW_CAT}, log=lambda *_: None)
    assert sorted(res["written"]) == ["readout_counts.csv", "readout_cpg.csv", "readout_items.csv", "readout_plates.csv", "readout_tally.csv", "readout_tally_detail.csv", "readout_unpriced.csv"]
    items = pd.read_csv(ro / "readout_items.csv")
    assert set(items["line"]) == {"v2", "loo"} and set(items["volume"]) == {"R0", "T2C1"} and {"all", "cpg:agree"} <= set(items["subset"])
    assert json.loads((ro / "readouts.json").read_text())["B"] == B


# ================================================================================================================ the read-outs
def test_item_population_needs_both_truths_and_no_suspect_flag_and_not_the_plate_flag(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    pop = S.item_population(found)
    assert list(pop) == [True, True, True, True, True, False, True]            # item 7 is flagged mass_suspect; item 8 is on a plate outside kcal_pop and stays
    f2 = found.copy()
    f2.loc[0, "true_mass_g"] = np.nan
    f2.loc[1, "true_kcal"] = 0.0
    f2.loc[2, "true_mass_g"] = 0.0
    assert list(S.item_population(f2)) == [False, False, False, True, True, False, True]


def test_item_readout_equals_the_hand_derivation_for_both_lines_and_both_volumes(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_items(found, runs, B=B)
    scenes = [SCENE_OF[i] for i in POP]
    for line in S.LINES:
        for vol in S.VOLUMES:
            lm = [ape(LINE[vol][i][0], TRUE_M[i]) for i in POP]
            lk = [ape(LINE[vol][i][1], TRUE_K[i]) for i in POP]
            om = [ape(OWN_M[i], TRUE_M[i]) for i in POP]
            ok = [ape(OWN_K[i], TRUE_K[i]) for i in POP]
            kk = [ape((OWN_K if vol == "R0" else KT2)[i], TRUE_K[i]) for i in POP]
            for qty, what, ref in (("mass", "line", lm), ("mass", "own", om), ("kcal", "line", lk), ("kcal", "own", ok), ("kcal", "K", kk)):
                r = pick(df, line, vol, "all", qty, what)
                assert r["n_items"] == 6 and r["n_scenes"] == 3
                assert r["point"] == pytest.approx(med(ref), rel=1e-9)
                ref_b = FS.boot1(np.array(ref), np.array(scenes), np.median, B)
                assert (r["lo"], r["hi"]) == pytest.approx(ref_b[1:], rel=1e-9)
            for qty, what, a, b in (("mass", "diff_own", lm, om), ("kcal", "diff_own", lk, ok), ("kcal", "diff_K", lk, kk)):
                r = pick(df, line, vol, "all", qty, what)
                d = FS.boot2(np.array(a), np.array(b), np.array(scenes), np.median, B)
                assert r["point"] == pytest.approx(med(a) - med(b), rel=1e-9, abs=1e-9)         # line minus comparator
                assert (r["lo"], r["hi"], r["p"]) == pytest.approx((d["lo"], d["hi"], d["p"]), rel=1e-9)
    # a few numbers by hand: the line's mass errors on R0 are 0, 6.667, 0, 100, 100, 80 (median 43.33); the chain's own 37.5, 6.667, 11.11, 20, 100, 70 (median 28.75)
    assert pick(df, "v2", "R0", "all", "mass", "line")["point"] == pytest.approx(43.3333333, rel=1e-6)
    assert pick(df, "v2", "R0", "all", "mass", "own")["point"] == pytest.approx(28.75, rel=1e-9)
    assert pick(df, "v2", "R0", "all", "mass", "diff_own")["point"] == pytest.approx(43.3333333 - 28.75, rel=1e-6)


def test_path_K_under_R0_is_the_chains_own_calories_and_the_comparators_do_not_depend_on_the_line(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_items(found, runs, B=B)
    a, b = pick(df, "v2", "R0", "all", "kcal", "own"), pick(df, "v2", "R0", "all", "kcal", "K")
    assert (a["point"], a["lo"], a["hi"]) == (b["point"], b["lo"], b["hi"])
    c = pick(df, "loo", "T2C1", "all", "kcal", "own")
    d = pick(df, "v2", "T2C1", "all", "kcal", "own")
    assert (c["point"], c["lo"], c["hi"]) == (d["point"], d["lo"], d["hi"])
    k = pick(df, "v2", "T2C1", "all", "kcal", "K")
    assert k["point"] == pytest.approx(med([ape(KT2[i], TRUE_K[i]) for i in POP]), rel=1e-9)


def test_rows_not_priced_stay_in_every_read_out_as_error_100(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_items(found, runs, B=B)
    assert pick(df, "v2", "R0", "all", "mass", "line")["n_items"] == 6                  # items 5 and 6 are not priced on R0 and stay in the 6
    assert pick(df, "v2", "T2C1", "all", "mass", "line")["n_items"] == 6
    c = S.subset_counts(found, runs)
    nc = c[(c["line"] == "v2") & (c["volume"] == "R0") & (c["subset"] == "cell:not priced")].iloc[0]
    assert (nc["n_found"], nc["n_readout_population"]) == (2, 2)
    # a read-out over the two not priced items alone is exactly 100 for mass and for calories
    r = pick(df, "v2", "R0", "cell:not priced", "mass", "line")
    assert r["point"] == 100.0 and pick(df, "v2", "R0", "cell:not priced", "kcal", "line")["point"] == 100.0


def test_four_cells_and_strata_counts_and_membership(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    c = S.subset_counts(found, runs)

    def n(line, vol, sub):
        r = c[(c["line"] == line) & (c["volume"] == vol) & (c["subset"] == sub)].iloc[0]
        return int(r["n_found"]), int(r["n_readout_population"])
    # R0: row items 1 and 7 (carve); shipped carve 2, 5 is not priced, 6 is not priced, 8; shipped plane 4
    assert n("v2", "R0", "cell:carve|row") == (2, 1)
    assert n("v2", "R0", "cell:carve|shipped rule") == (2, 2)                           # items 2 and 8
    assert n("v2", "R0", "cell:plane|row") == (0, 0)
    assert n("v2", "R0", "cell:plane|shipped rule") == (1, 1)                           # item 4
    assert n("v2", "R0", "cell:not priced") == (2, 2)
    assert n("v2", "T2C1", "cell:carve|row") == (3, 2) and n("v2", "T2C1", "cell:not priced") == (1, 1)    # item 6 is a row (bread) on T2(C1)
    for vol in S.VOLUMES:
        total = sum(n("loo", vol, f"cell:{x}")[0] for x in S.CELLS)
        assert total == 7 == n("loo", vol, "all")[0]                                      # the cells add up to the found items
    assert n("v2", "R0", "stratum:test_in_v2_33") == (2, 2) and n("v2", "R0", "stratum:test_heldout_102") == (1, 0) and n("v2", "R0", "stratum:dev_210") == (4, 4)
    df = S.readout_items(found, runs, B=B)
    assert pick(df, "v2", "R0", "stratum:test_in_v2_33", "mass", "line")["point"] == pytest.approx(med([ape(80, 80), ape(0, 25)]), rel=1e-9)     # items 1 and 5
    assert pick(df, "v2", "R0", "cell:carve|row", "mass", "line")["n_items"] == 1


def test_calories_per_gram_differ_counts_and_the_paired_comparison_on_the_agreeing_items(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    # the chain's calories per gram: item 1 26/50 = 0.52, 2 1.30, 4 0.40, 5 0.5, 6 not defined (mass 0), 7 0.52, 8 5.36; the line's E0: apple 0.52, rice 1.30, chili 0.40, crisps 5.36
    c = S.readout_cpg(found, runs)
    r0 = c[(c["line"] == "v2") & (c["volume"] == "R0") & (c["subset"] == "all")].iloc[0]
    assert (r0["n_found"], r0["n_priced"], r0["n_comparable"], r0["n_differ"], r0["n_agree"]) == (7, 5, 5, 0, 5)       # items 1 2 4 7 8 are comparable; 5 and 6 are not priced
    f2 = found.copy()
    f2.loc[1, "kcal"] = 182.0 * (1 + 1e-4)                                              # item 2's chain calories per gram differ by 1e-4 relative
    f2.loc[0, "kcal"] = 26.0 * (1 + 1e-10)                                              # below the tolerance of 1e-9 (the planner's decision): agree
    c2 = S.readout_cpg(f2, runs)
    r1 = c2.query("line == 'v2' and volume == 'R0' and subset == 'all'").iloc[0]
    assert (r1["n_differ"], r1["n_agree"]) == (1, 4)
    f3 = f2.copy()
    f3.loc[0, "kcal"] = 26.0 * (1 + 1e-8)                                              # above 1e-9 (the earlier tolerance of 1e-6 would have called it equal): differ
    r3 = S.readout_cpg(f3, runs).query("line == 'v2' and volume == 'R0' and subset == 'all'").iloc[0]
    assert (r3["n_differ"], r3["n_agree"]) == (2, 3)

    def cell(frame, sub):
        r = frame.query("line == 'v2' and volume == 'R0'").set_index("subset").loc[sub]
        return tuple(int(r[k]) for k in ("n_found", "n_priced", "n_comparable", "n_differ", "n_agree"))
    assert cell(c, "cell:carve|row") == (2, 2, 2, 0, 2) and cell(c, "cell:carve|shipped rule") == (2, 2, 2, 0, 2) and cell(c, "cell:plane|shipped rule") == (1, 1, 1, 0, 1)
    assert cell(c, "cell:plane|row") == (0, 0, 0, 0, 0) and cell(c, "cell:not priced") == (2, 0, 0, 0, 0)
    assert cell(c2, "cell:carve|shipped rule") == (2, 2, 2, 1, 1)                          # item 2 differs, item 8 agrees
    assert cell(c, "stratum:test_in_v2_33") == (2, 1, 1, 0, 1) and cell(c, "stratum:test_heldout_102") == (1, 1, 1, 0, 1) and cell(c, "stratum:dev_210") == (4, 3, 3, 0, 3)
    assert cell(c2, "stratum:dev_210") == (4, 3, 3, 1, 2)
    ag = S.cpg_masks(f2, runs[("v2", "R0")])["agree"]
    assert list(ag) == [True, False, True, False, False, True, True]
    df = S.readout_items(found, runs, B=B)
    r = pick(df, "v2", "R0", "cpg:agree", "kcal", "line")
    assert r["n_items"] == 4                                                             # agree: items 1 2 4 8 (item 7 is suspect)
    assert r["point"] == pytest.approx(med([ape(LINE["R0"][i][1], TRUE_K[i]) for i in (1, 2, 4, 8)]), rel=1e-9)
    d = pick(df, "v2", "R0", "cpg:agree", "kcal", "diff_own")
    assert d["point"] == pytest.approx(med([ape(LINE["R0"][i][1], TRUE_K[i]) for i in (1, 2, 4, 8)]) - med([ape(OWN_K[i], TRUE_K[i]) for i in (1, 2, 4, 8)]), rel=1e-9, abs=1e-9)


def test_rule_tally_against_the_true_category(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    summ, det = S.rule_tally(found, runs, {"v2": ROW_CAT, "loo": ROW_CAT})

    def n(line, vol, b, stratum="all"):
        r = summ[(summ["line"] == line) & (summ["volume"] == vol) & (summ["bucket"] == b) & (summ["stratum"] == stratum)]
        assert len(r) == 1
        return int(r["n"].iloc[0])
    # R0: items 1 and 7 are apple rows of objects of category Apple; items 2 4 8 shipped; items 5 and 6 not priced.  T2(C1): item 6 is a bread row of an object of category Bread
    assert [n("v2", "R0", b) for b in S.BUCKETS] == [2, 0, 3, 2]
    assert [n("v2", "T2C1", b) for b in S.BUCKETS] == [3, 0, 3, 1]
    # by the stratum of the item's object (R0): test_in_v2_33 holds items 1 (apple row, object of category Apple) and 5 (not priced); test_heldout_102 item 7; dev_210 items 2 4 8 (shipped) and 6 (not priced)
    assert [n("v2", "R0", b, "test_in_v2_33") for b in S.BUCKETS] == [1, 0, 0, 1]
    assert [n("v2", "R0", b, "test_heldout_102") for b in S.BUCKETS] == [1, 0, 0, 0]
    assert [n("v2", "R0", b, "dev_210") for b in S.BUCKETS] == [0, 0, 3, 1]
    cats = dict(ROW_CAT, apple="Banana")                                                # the table says the row 'apple' is category Banana: now the rows are of another category
    s2, _ = S.rule_tally(found, runs, {"v2": cats, "loo": cats})
    assert int(s2[(s2["line"] == "v2") & (s2["volume"] == "R0") & (s2["bucket"] == S.BUCKETS[1])]["n"].iloc[0]) == 2
    assert {(r["row"], r["true_category"], r["n"]) for _, r in det[(det["line"] == "v2") & (det["volume"] == "T2C1")].iterrows()} == {("apple", "Apple", 2), ("bread", "Bread", 1)}
    with pytest.raises(S.GateError, match="does not hold"):
        S.rule_tally(found, runs, {"v2": {"bread": "Bread"}, "loo": ROW_CAT})


def test_row_of_another_category_when_the_object_is_of_another_category(tmp_path):
    items, plates, idt = make_world()
    idt.loc[idt["object_id"] == "A1", "category"] = "Pear"                               # item 1 is an apple row but its object is a pear
    items, plates, idt, found, runs = prepared(tmp_path, (items, plates, idt))
    summ, det = S.rule_tally(found, runs, {"v2": ROW_CAT, "loo": ROW_CAT})
    got = [int(summ[(summ["line"] == "loo") & (summ["volume"] == "R0") & (summ["bucket"] == b)]["n"].iloc[0]) for b in S.BUCKETS]
    assert got == [1, 1, 3, 2]


def test_plate_readout_rule_for_found_items_and_kept_items_that_are_no_row(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_plates(items, found, plates, runs, B=B)
    T = {"s1": 336.6, "s2": 69.75}
    for line in S.LINES:
        for vol in S.VOLUMES:
            k = KT2 if vol == "T2C1" else OWN_K
            # s1: found items 1 and 2 take the line's calories, item 3 (no row) keeps path K of the same volume arm; s2: items 4, 5, 6 take the line's (5 and 6 may be 0)
            P = {"s1": LINE[vol][1][1] + LINE[vol][2][1] + k[3], "s2": LINE[vol][4][1] + LINE[vol][5][1] + LINE[vol][6][1]}
            own = {"s1": OWN_K[1] + OWN_K[2] + OWN_K[3], "s2": OWN_K[4] + OWN_K[5] + OWN_K[6]}
            kp = {"s1": k[1] + k[2] + k[3], "s2": k[4] + k[5] + k[6]}
            for what, ref in (("line", P), ("own", own), ("K", kp)):
                r = pick(df, line, vol, "all", "plate_kcal", what)
                vals = [ape(ref[s], T[s]) for s in ("s1", "s2")]
                assert r["n_scenes"] == 2                                                # s3 is not in M10's population
                assert r["point"] == pytest.approx(med(vals), rel=1e-9)
                assert (r["lo"], r["hi"]) == pytest.approx(FS.boot1(np.array(vals), np.array(["s1", "s2"]), np.median, B)[1:], rel=1e-9)
            a = [ape(P[s], T[s]) for s in ("s1", "s2")]
            for what, ref in (("diff_own", own), ("diff_K", kp)):
                r = pick(df, line, vol, "all", "plate_kcal", what)
                assert r["point"] == pytest.approx(med(a) - med([ape(ref[s], T[s]) for s in ("s1", "s2")]), rel=1e-9, abs=1e-9)


def test_plate_error_counts_a_missed_item_in_the_truth_and_not_in_the_prediction(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    plates2 = plates.copy()
    plates2.loc[0, "T"] = 41.6 + 195.0                                                    # without the missed item of 100 kcal the plate's truth is smaller
    d1 = S.readout_plates(items, found, plates, runs, B=B)
    d2 = S.readout_plates(items, found, plates2, runs, B=B)
    a1 = pick(d1, "v2", "R0", "all", "plate_kcal", "own")["point"]
    a2 = pick(d2, "v2", "R0", "all", "plate_kcal", "own")["point"]
    assert a1 != a2
    assert pick(d2, "v2", "R0", "all", "plate_kcal", "own")["point"] == pytest.approx(med([ape(210.6, 236.6), ape(26.0, 69.75)]), rel=1e-9)


def test_plate_population_is_kcal_pop_and_T_above_0(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    p2 = plates.copy()
    p2.loc[2, "kcal_pop"] = 1
    r = pick(S.readout_plates(items, found, p2, runs, B=B), "v2", "R0", "all", "plate_kcal", "line")
    assert r["n_scenes"] == 3
    p3 = plates.copy()
    p3.loc[1, "T"] = 0.0
    assert pick(S.readout_plates(items, found, p3, runs, B=B), "v2", "R0", "all", "plate_kcal", "line")["n_scenes"] == 1
    p4 = plates.iloc[:2]
    with pytest.raises(S.GateError, match="not in the plates table"):
        S.readout_plates(items, found, p4, runs, B=B)


def test_plate_readout_in_a_cell_applies_the_line_to_that_cell_only(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_plates(items, found, plates, runs, B=B)
    # R0, cell carve|shipped rule holds found items 2 (s1) and 8 (s3): the plates with such an item and kcal_pop are s1 only; the line applies to item 2 only, the others keep path K
    r = pick(df, "v2", "R0", "cell:carve|shipped rule", "plate_kcal", "line")
    assert r["n_scenes"] == 1 and r["n_items"] == 2
    assert r["point"] == pytest.approx(ape(OWN_K[1] + LINE["R0"][2][1] + OWN_K[3], 336.6), rel=1e-9)      # item 1 stays at path K (= own on R0)
    r2 = pick(df, "v2", "T2C1", "cell:carve|shipped rule", "plate_kcal", "line")
    assert r2["point"] == pytest.approx(ape(KT2[1] + LINE["T2C1"][2][1] + KT2[3], 336.6), rel=1e-9)
    assert pick(df, "v2", "R0", "cell:plane|row", "plate_kcal", "line")["n_scenes"] == 0


def test_the_cluster_unit_is_the_scene_not_the_item(tmp_path):
    rng = np.random.default_rng(3)
    rows, plates = [], []
    for s in range(8):
        eff = rng.normal(0, 0.35)
        for k in range(5):
            n = s * 5 + k + 1
            true_m = 100.0 * math.exp(eff + rng.normal(0, 0.05))
            rows.append(("main", f"b{s}", n, 1, 1, "rice", "pile", "carve", "B1", 100.0, 100.0, 100.0, 70.0, 91.0, 91.0, true_m, true_m * 1.3, 0))
        plates.append(("main", f"b{s}", 1000.0, 1))
    items = pd.DataFrame(rows, columns=ITEM_COLUMNS)
    pl = pd.DataFrame(plates, columns=["root", "scene", "T", "kcal_pop"])
    idt = pd.DataFrame(IDS, columns=["object_id", "category", "split", "stratum", "loo_has_own_category_row"])
    items, plates, idt, found, runs = prepared(tmp_path, (items, pl, idt))
    df = S.readout_items(found, runs, B=B)
    r = pick(df, "v2", "R0", "all", "mass", "line")
    ape_l = np.array([ape(70.0, t) for t in found["true_mass_g"]])
    by_scene = FS.boot1(ape_l, found["scene"].to_numpy(), np.median, B)
    by_item = FS.boot1(ape_l, np.arange(len(found)).astype(str), np.median, B)
    assert (r["lo"], r["hi"]) == pytest.approx(by_scene[1:], rel=1e-9)
    assert abs(by_scene[2] - by_scene[1] - (by_item[2] - by_item[1])) > 1e-6          # the two units give different intervals here, so this test can tell them apart
    assert r["n_scenes"] == 8


def test_pairing_direction_is_line_minus_comparator(tmp_path):
    items, plates, idt, found, runs = prepared(tmp_path)
    df = S.readout_items(found, runs, B=B)
    r = pick(df, "v2", "R0", "all", "mass", "diff_own")
    assert r["point"] > 0                                                              # on these rows the line's median mass error (43.3) exceeds the chain's own (28.75)
    pl = S.readout_plates(items, found, plates, runs, B=B)
    assert pick(pl, "v2", "R0", "all", "plate_kcal", "diff_own")["point"] > 0           # plates: the line's errors are 32.8 and 74.2 (median 53.5), the chain's 37.4 and 62.7 (median 50.1): +3.4
    own = [ape(210.6, 336.6), ape(26.0, 69.75)]
    line = [ape(41.6 + 182.0 + 2.6, 336.6), ape(18.0, 69.75)]
    assert pick(pl, "v2", "R0", "all", "plate_kcal", "diff_own")["point"] == pytest.approx(med(line) - med(own), rel=1e-9)


def test_open_choices_are_numbered_and_recorded():
    ids = [c[0] for c in S.OPEN_CHOICES]
    assert ids == list(range(1, len(ids) + 1)) and all(isinstance(c[1], str) and len(c[1]) > 40 for c in S.OPEN_CHOICES)


def test_the_commands_are_the_two_of_the_item_with_no_aliases_and_the_frozen_pack(tmp_path, monkeypatch):
    seen = []

    class Done:
        returncode, stdout, stderr = 0, "", ""

    def fake_run(cmd, **kw):
        seen.append((cmd, kw))
        return Done()
    monkeypatch.setattr(S.subprocess, "run", fake_run)
    par = tmp_path / "par"
    price = S.make_price_fn(par, python="PY")
    price("v2", "IN", "OUT")
    price("loo", "IN", "OUT")
    S.make_selftest_fn(par, python="PY")
    with pytest.raises(S.GateError):
        S.make_selftest_fn(par, python="PY")()                     # the stand-in prints nothing, so no self-test OK
    script = str(par / "pipeline/eval/par_kcal_lines.py")
    assert seen[0][0] == ["PY", "-I", script, "price", "--line", "v2", "--in", "IN", "--out", "OUT"]
    assert seen[1][0] == ["PY", "-I", script, "price", "--line", "loo", "--in", "IN", "--out", "OUT", "--pack", str(par / "results/par_kcal/lines/pack_345.json")]
    assert seen[2][0] == ["PY", "-I", script, "self-test", "--pack", str(par / "results/par_kcal/lines/pack_345.json")]
    assert seen[0][1]["env"] == {"PATH": "/usr/bin:/bin", "HOME": "/tmp"}                # a clean environment: nothing of this tree can reach the export's interpreter


# ================================================================================================================ the real export of the parallel session (skipped without it)
@needs_export
def test_real_self_test_prints_ok():
    rec = S.make_selftest_fn(EXPORT)()
    assert rec["last_line"] == "self-test OK" and rec["returncode"] == 0


@needs_export
def test_real_frozen_files_verify_with_the_blobs_of_the_frozen_commit_and_refuse_another_id_table(tmp_path):
    rec = S.verify_frozen(EXPORT, IDS_REAL, repo=ROOT)
    assert rec["pack_sha256"] == S.PACK_SHA256 and rec["blob_check"].startswith("7 files")
    other = tmp_path / "ids.csv"
    other.write_bytes(IDS_REAL.read_bytes() + b"\n")
    with pytest.raises(S.GateError, match="wrong id table"):
        S.verify_frozen(EXPORT, other)


@needs_export
def test_real_kind_function_and_row_categories():
    kinds = S.make_kinds_fn(EXPORT)(["apple", "chicken nuggets", "apple", np.nan])
    assert kinds[0] == kinds[2] and all(isinstance(k, str) for k in kinds)
    cats = S.load_row_categories(EXPORT)
    assert cats["v2"]["apple"] == "Apple" and cats["loo"]["apple"] == "Apple" and len(cats["loo"]) > len(cats["v2"])


@needs_export
def test_real_price_round_trip_on_made_up_rows_and_the_loo_suffix_on_real_output(tmp_path):
    idt = S.read_id_table(IDS_REAL)
    ids = list(idt["object_id"][idt["category"] == "Apple"])[:3]
    names = ["apple", "Apple", "no such food", "", "apple"]
    vols = [250.0, 180.5, 100.0, 50.0, 0.0]
    items = pd.DataFrame({"root": "main", "scene": ["s1", "s1", "s2", "s2", "s2"], "item": range(1, 6), "is_row": 1, "gid": range(1, 6), "name": [n if n else np.nan for n in names], "kind": "pieces",
                          "gate_path": "carve", "object_id": [ids[0], ids[1], ids[2], ids[0], ids[1]], "vol_R0": vols, "vol_T2C1": vols, "mass_volume_ml": vols, "mass_g": 1.0, "kcal": 1.0,
                          "kcal_K_T2C1": 1.0, "true_mass_g": 100.0, "true_kcal": 100.0, "mass_suspect": 0})
    found = S.join_ids(S.found_rows(items), idt)
    price = S.make_price_fn(EXPORT)
    runs = {}
    for line in S.LINES:
        inp, outp = tmp_path / f"{line}_in.csv", tmp_path / f"{line}_out.csv"
        S.write_line_input(found, "R0", inp)
        price(line, inp, outp)
        runs[line] = S.priced_frame(S.read_priced(outp, list(found["row_id"])))
    assert list(runs["v2"]["status"]) == ["row", "row", "shipped rule", "invalid name", "invalid volume"]
    assert list(runs["loo"]["status"]) == list(runs["v2"]["status"])
    assert S.loo_suffix_check(found, runs["loo"])["ok"] and S.loo_suffix_check(found, runs["loo"])["n_priced"] == 3
    assert runs["loo"]["rule"].iloc[0].endswith("|table:without:" + ids[0])
    cats = S.load_row_categories(EXPORT)
    assert all(rn in cats["loo"] for rn in runs["loo"]["row_name"].dropna())


@needs_export
def test_real_command_line_end_to_end_on_made_up_rows(tmp_path):
    idt = S.read_id_table(IDS_REAL)
    sel = idt[idt["category"].isin(["Apple", "Bread", "Rice"])].groupby("category").head(2).reset_index(drop=True)
    names = ["apple", "bread", "rice", "apple", "no such food", "bread"]
    n = len(sel)
    items = pd.DataFrame({"root": "main", "scene": [f"s{i // 2}" for i in range(n)], "item": range(1, n + 1), "is_row": 1, "gid": range(1, n + 1), "name": names[:n], "kind": "pieces",
                          "gate_path": "carve", "object_id": list(sel["object_id"]), "vol_R0": [120.0 + 10 * i for i in range(n)], "vol_T2C1": [100.0 + 10 * i for i in range(n)],
                          "mass_volume_ml": [120.0 + 10 * i for i in range(n)], "mass_g": 1.0, "kcal": 1.0, "kcal_K_T2C1": 1.0, "true_mass_g": 100.0, "true_kcal": 100.0, "mass_suspect": 0})
    items["kind"] = S.make_kinds_fn(EXPORT)(list(items["name"]))                  # the stored kind equals the kind of the name (the kind condition of the wiring gate)
    found = S.join_ids(S.found_rows(items), idt)
    inp, outp = tmp_path / "pre_in.csv", tmp_path / "pre_out.csv"
    S.write_line_input(found, "R0", inp)
    S.make_price_fn(EXPORT)("v2", inp, outp)
    pre = S.priced_frame(S.read_priced(outp, list(found["row_id"])))
    items["mass_g"] = pre["mass_raw"].fillna(1.0).to_numpy()                       # the chain's own mass := the line's (plumbing test: the identity holds by construction)
    plates = pd.DataFrame({"root": "main", "scene": sorted(set(items["scene"])), "T": 500.0, "kcal_pop": 1})
    ip, pp, dp = write_world(tmp_path, items, plates, idt.assign(stratum=idt["stratum"]))
    dp = IDS_REAL
    out = tmp_path / "out"
    rc = S.main(["gates", "--items", str(ip), "--plates", str(pp), "--ids", str(dp), "--par-root", str(EXPORT), "--out", str(out), "--repo", str(ROOT)])
    assert rc == 0 and json.loads((out / "gates.json").read_text())["passed"] and json.loads((out / "gates.json").read_text())["frozen_verified"]
    ro = tmp_path / "ro"
    readouts_args = ["readouts", "--gates", str(out), "--items", str(ip), "--plates", str(pp), "--ids", str(dp), "--par-root", str(EXPORT), "--out", str(ro), "--B", "50"]
    rc = S.main(readouts_args)
    assert rc == 0 and (ro / "readout_items.csv").exists() and (ro / "readout_plates.csv").exists() and not list(out.glob("readout*"))
    assert S.main(readouts_args) == 3                                              # the read-out directory exists now: the command refuses a second computation
    assert S.main(["gates", "--items", str(ip), "--plates", str(pp), "--ids", str(dp), "--par-root", str(EXPORT), "--out", str(out)]) == 3      # and so does an existing gates directory
    # the command line refuses a table with two roots without --root
    two = items.copy()
    two2 = items.assign(root="rep2")
    pd.concat([two, two2]).to_csv(tmp_path / "two.csv", index=False)
    assert S.main(["gates", "--items", str(tmp_path / "two.csv"), "--plates", str(pp), "--ids", str(dp), "--par-root", str(EXPORT), "--out", str(tmp_path / "o2")]) == 3


def test_row_categories_are_keyed_by_the_name_the_rule_prints(tmp_path):
    (tmp_path / S.V2_TABLE_REL).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / S.PACK_REL).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / S.V2_TABLE_REL).write_text(json.dumps({"rows": {"melon": {"category": "Melons", "name": "melons"}, "apple": {"category": "Apple", "name": "apple"}}}))
    (tmp_path / S.PACK_REL).write_text(json.dumps({"full": {"rows": {"biscuit": {"category": "Biscuits", "name": "biscuits"}}}}))
    assert S.load_row_categories(tmp_path) == {"v2": {"melons": "Melons", "apple": "Apple"}, "loo": {"biscuits": "Biscuits"}}      # not "melon": the rule prints the name
    for bad_rows, msg in (({"a": {"category": "X", "name": "n"}, "b": {"category": "Y", "name": "n"}}, "two rows"), ({"a": {"category": "X"}}, "no name")):
        (tmp_path / S.V2_TABLE_REL).write_text(json.dumps({"rows": bad_rows}))
        with pytest.raises(S.GateError, match=msg):
            S.load_row_categories(tmp_path, lines=("v2",))


@needs_export
def test_real_tables_name_every_row_once_and_the_plural_names_resolve():
    cats = S.load_row_categories(EXPORT)
    v2 = json.loads((EXPORT / S.V2_TABLE_REL).read_text())["rows"]
    full = json.loads((EXPORT / S.PACK_REL).read_text())["full"]["rows"]
    assert len(cats["v2"]) == len(v2) and len(cats["loo"]) == len(full)
    assert cats["v2"]["melons"] == "Melons" and "chicken wings" in cats["v2"] and cats["loo"]["biscuits"] == "Biscuits" and "melon" not in cats["v2"]


@needs_export
def test_real_rules_that_name_a_plural_row_resolve(tmp_path):
    idt = S.read_id_table(IDS_REAL)
    ids = list(idt["object_id"][idt["category"] == "Apple"])[:3]
    vols = [56.3, 43.4, 34.9]
    items = pd.DataFrame({"root": "main", "scene": "s1", "item": range(1, 4), "is_row": 1, "gid": range(1, 4), "name": ["melon", "chicken wing", "biscuit"], "kind": "pieces", "gate_path": "carve",
                          "object_id": ids, "vol_R0": vols, "vol_T2C1": vols, "mass_volume_ml": vols, "mass_g": 1.0, "kcal": 1.0, "kcal_K_T2C1": 1.0, "true_mass_g": 100.0, "true_kcal": 100.0, "mass_suspect": 0})
    found = S.join_ids(S.found_rows(items), idt)
    price = S.make_price_fn(EXPORT)
    runs = {}
    for line in S.LINES:
        inp, outp = tmp_path / f"{line}_in.csv", tmp_path / f"{line}_out.csv"
        S.write_line_input(found, "R0", inp)
        price(line, inp, outp)
        runs[line] = S.priced_frame(S.read_priced(outp, list(found["row_id"])))
    cats = S.load_row_categories(EXPORT)
    assert {"melons", "chicken wings"} <= set(runs["v2"]["row_name"].dropna()) and "biscuits" in set(runs["loo"]["row_name"].dropna())     # the rules print plural names; the tables' keys are singular
    for line in S.LINES:
        assert all(rn in cats[line] for rn in runs[line]["row_name"].dropna())


# ================================================================================================================ the final text's changes (worker M3, 2026-12-07)
def world_with_kind_conflict():
    """The base world plus item 9 (chili, shipped rule, carve, kind pieces, chain mass 90 = the line's) and item 2 re-labelled a single whose chain mass is 1.28 times the line's (stored kind single, kind of the name pile)."""
    items, plates, idt = make_world()
    items.loc[items["item"] == 2, ["kind", "mass_volume_ml", "mass_g"]] = ["single", 256.0, 140.0 * 1.28]
    extra = pd.DataFrame([("main", "s1", 9, 1, 4, "chili", "pieces", "carve", "C1", 100, 100, 100, 90.0, 36.0, 36.0, 80, 32.0, 0)], columns=ITEM_COLUMNS)
    return pd.concat([items, extra], ignore_index=True), plates, idt


def test_the_wiring_gate_leaves_out_the_items_whose_kinds_differ_counts_and_lists_them(tmp_path):
    (ip, pp, dp, out), rec, logs = gates(tmp_path, world_with_kind_conflict())
    assert rec["passed"] and rec["wiring_ok"] is True and rec["kind_counts"]["n_kind_differs"] == 1
    for line in S.LINES:
        w = rec["wiring"][line]
        assert (w["gate"]["n_population"], w["gate"]["n_fail"], w["gate"]["ok"]) == (1, 0, True)                                  # item 9 only
        assert (w["without_kind_condition"]["n_population"], w["without_kind_condition"]["n_fail"], w["without_kind_condition"]["ok"]) == (2, 1, False)    # information: item 2 fails without it
        assert w["n_left_out_by_kind"] == 1 and w["n_taken_out_of_the_population"] == 1
        e = w["left_out_by_kind"][0]
        assert (e["row_id"], e["stored_kind"], e["name_kind"], e["in_population_without_kind_condition"], e["identity_holds"]) == ("main|s1|2", "single", "pile", True, False)
        assert e["rel_diff"] == pytest.approx(0.21875, rel=1e-9)
    assert any("1 carve-path items left out because the two kinds differ" in l for l in logs) and any(l.startswith("  without the kind condition") for l in logs)


def test_the_wiring_gate_still_stops_when_an_item_of_equal_kinds_fails(tmp_path):
    with pytest.raises(S.WiringGateError, match="a gate failed"):
        gates(tmp_path, world_with_kind_conflict(), price=make_fake_price(ship_scale=1.01))          # item 9 (kinds equal) is 1 % off; item 2 is left out
    rec = json.loads((tmp_path / "out" / "gates.json").read_text())
    assert rec["wiring"]["v2"]["gate"]["failing_row_ids"] == ["main|s1|9"]


def test_the_wiring_gate_feeds_the_line_with_vol_R0_the_published_volume_and_nothing_else(tmp_path):
    items, plates, idt = make_world()
    items["mass_volume_ml"] = items["vol_R0"] * 1.28                  # the stored mass volume differs from the published volume everywhere; so does the volume under T2(C1) for some items
    (ip, pp, dp, out), rec, logs = gates(tmp_path, (items, plates, idt))
    found = S.join_ids(S.found_rows(items), idt)
    fin = pd.read_csv(out / "in_v2_R0.csv", dtype=str, keep_default_na=False)
    assert list(fin["volume_ml"]) == [S.fmt_volume(v) for v in found["vol_R0"]]
    assert list(fin["volume_ml"]) != [S.fmt_volume(v) for v in found["mass_volume_ml"]] and list(fin["volume_ml"]) != [S.fmt_volume(v) for v in found["vol_T2C1"]]
    fit = pd.read_csv(out / "in_loo_T2C1.csv", dtype=str, keep_default_na=False)
    assert list(fit["volume_ml"]) == [S.fmt_volume(v) for v in found["vol_T2C1"]]


def test_gates_refuse_an_existing_output_directory_and_write_nothing(tmp_path):
    items, plates, idt = make_world()
    ip, pp, dp = write_world(tmp_path, items, plates, idt)
    out = tmp_path / "out"
    out.mkdir()
    (out / "keep.txt").write_text("x")
    calls = []
    with pytest.raises(S.GateError, match="must not exist"):
        S.run_gates(ip, pp, dp, None, out, price_fn=make_fake_price(calls=calls), kinds_fn=fake_kinds, selftest_fn=fake_selftest, verify=False, log=lambda *_: None)
    assert calls == [] and sorted(p.name for p in out.iterdir()) == ["keep.txt"]


def test_readouts_refuse_an_existing_output_directory_and_a_refusal_writes_nothing(tmp_path):
    (ip, pp, dp, out), rec, logs = gates(tmp_path)
    kw = dict(root=None, B=B, require_verified=False, row_categories={"v2": ROW_CAT, "loo": ROW_CAT}, log=lambda *_: None)
    ro = tmp_path / "ro"
    ro.mkdir()
    with pytest.raises(S.GateError, match="must not exist"):
        S.run_readouts(out, ro, ip, pp, dp, None, **kw)
    assert list(ro.iterdir()) == []
    ro.rmdir()
    gj = json.loads((out / "gates.json").read_text())
    (out / "gates.json").write_text(json.dumps(dict(gj, passed=False)))
    with pytest.raises(S.GateError, match="did not pass"):
        S.run_readouts(out, ro, ip, pp, dp, None, **kw)
    assert not ro.exists()                                            # a refusal does not even create the directory
    (out / "gates.json").write_text(json.dumps(gj))
    S.run_readouts(out, ro, ip, pp, dp, None, **kw)
    assert (ro / "readouts.json").exists() and not list(out.glob("readout*"))
    with pytest.raises(S.GateError, match="must not exist"):
        S.run_readouts(out, ro, ip, pp, dp, None, **kw)               # once only


def test_a_failed_wiring_gate_computes_nothing_says_so_in_the_record_and_leaves_no_read_out(tmp_path):
    with pytest.raises(S.WiringGateError):
        gates(tmp_path, price=make_fake_price(ship_scale=1.001))
    out = tmp_path / "out"
    rec = json.loads((out / "gates.json").read_text())
    assert rec["passed"] is False and rec["readouts_computed"] is False and rec["wiring_ok"] is False
    assert rec["verdict"].startswith("WIRING GATE FAILED") and "computed nothing of S18" in rec["verdict"]
    assert not list(out.glob("readout*"))
    ip, pp, dp = tmp_path / "items.csv", tmp_path / "plates.csv", tmp_path / "ids.csv"
    with pytest.raises(S.GateError, match="did not pass"):
        S.run_readouts(out, tmp_path / "ro", ip, pp, dp, None, root=None, B=B, require_verified=False, row_categories={}, log=lambda *_: None)
    assert not (tmp_path / "ro").exists()


def test_other_stops_say_so_in_the_record_too(tmp_path):
    with pytest.raises(S.GateError, match="a gate failed"):
        def broken(line, in_csv, out_csv):
            make_fake_price()(line, in_csv, out_csv)
            if line == "loo":
                Path(out_csv).write_text(Path(out_csv).read_text().replace("|table:without:A1", "|table:without:A2"))
        gates(tmp_path, price=broken)
    rec = json.loads((tmp_path / "out" / "gates.json").read_text())
    assert rec["passed"] is False and rec["readouts_computed"] is False and rec["loo_suffix_ok"] is False and rec["wiring_ok"] is True and rec["verdict"].startswith("STOPPED")


def test_exit_codes_and_the_layout_of_the_run_command(tmp_path, monkeypatch):
    seen, mode = [], {"fail": None}

    def fake_gates(items, plates, ids, par, out, **kw):
        seen.append(("gates", Path(out)))
        Path(out).mkdir(parents=True)
        if mode["fail"] == "wiring":
            raise S.WiringGateError("w")
        if mode["fail"] == "other":
            raise S.GateError("o")
        return {}

    def fake_readouts(g, out, *a, **kw):
        seen.append(("readouts", Path(g), Path(out)))
        return {}
    monkeypatch.setattr(S, "run_gates", fake_gates)
    monkeypatch.setattr(S, "run_readouts", fake_readouts)
    argv = lambda out: ["run", "--items", "i", "--plates", "p", "--ids", "d", "--par-root", "x", "--out", str(out)]
    assert S.main(argv(tmp_path / "a")) == 0
    assert seen == [("gates", tmp_path / "a" / "gates"), ("readouts", tmp_path / "a" / "gates", tmp_path / "a" / "readouts")]
    seen.clear()
    mode["fail"] = "wiring"
    assert S.main(argv(tmp_path / "b")) == 4 and [x[0] for x in seen] == ["gates"] and not (tmp_path / "b" / "readouts").exists()
    seen.clear()
    mode["fail"] = "other"
    assert S.main(argv(tmp_path / "c")) == 3 and [x[0] for x in seen] == ["gates"]
    seen.clear()
    (tmp_path / "d").mkdir()
    assert S.main(argv(tmp_path / "d")) == 3 and seen == []           # `run` refuses an existing output directory
    with pytest.raises(SystemExit):                                   # `readouts` names the gates directory
        S.main(["readouts", "--items", "i", "--plates", "p", "--ids", "d", "--par-root", "x", "--out", str(tmp_path / "e")])
    with pytest.raises(SystemExit):                                   # the old option that chose the stopping gate is gone
        S.main(["gates", "--items", "i", "--plates", "p", "--ids", "d", "--par-root", "x", "--out", str(tmp_path / "f"), "--wiring-variant", "as_written"])
    assert S.EXIT_STOPPED == 3 and S.EXIT_WIRING == 4


def test_calories_per_gram_differ_is_more_than_1e_9_relative_to_the_chains_value():
    found = pd.DataFrame({"mass_g": [100.0] * 6, "kcal": [500.0, 500.0, 10.0, 500.0, 0.0, 500.0]})
    pr = pd.DataFrame({"mass_raw": [100.0] * 6, "priced": True, "kcal_raw": [500.0 + 6e-7, 500.0 + 3e-7, 10.0 + 5e-8, 500.0, 1e-3, 500.0 * (1 - 4e-9)]})
    m = S.cpg_masks(found, pr)
    # chain 5.0 g: threshold 5e-9, the line is 6e-9 above (differ) / 3e-9 above (agree); chain 0.1: threshold 1e-10, 5e-10 above (differ); equal (agree); chain 0: any other value differs; 4e-9 relative below (differ)
    assert list(m["differ"]) == [True, False, True, False, True, True] and list(m["agree"]) == [False, True, False, True, False, False]
