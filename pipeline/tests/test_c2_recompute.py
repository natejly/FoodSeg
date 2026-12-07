"""Tests of pipeline/tools/c2_recompute.py, the independent recomputation of the second sealed plate test.

Three kinds of test.  (1) CHECKS: hand-derived expectations on synthetic rows, one function per rule of the text (CONFIRM2_PREREG_V3.md sections 2, 3, 4, 7).  (2) MUTANTS: at least ten
deliberate defects, each planted into the module in turn; every one must make at least one CHECK fail.  (3) ANCHORS: the development rows (the first sealed set's published rows and the
replay's rows `tv_rows_s1_main.csv`) against committed development numbers (results/bench_best_arm, results/fullplates/thin, results/confirm/main/summary.json), numbers only.
The scorer of the second test is neither imported nor read by any of this.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("c2_recompute", REPO / "pipeline/tools/c2_recompute.py")
M = importlib.util.module_from_spec(_spec)
sys.modules["c2_recompute"] = M
_spec.loader.exec_module(M)

MEMBERS = {"tortilla chips": (2.0, 10.0, 50.0)}   # t = 2 mm, H = 10 mm, L = 50 mm: cap = A * 2 / 10 cm^3, needs h <= 10 and A <= 25 cm^2
KNOWN = {"tortilla chips", "apple"}


# ------------------------------------------------------------------------------------------------------------------------------------ fixtures
def kept(item_id, name="apple", vs=16.0, vc=1.0, vp=16.0, venv=18.0, gate="plane", A=50.0, h=30.0, **kw):
    d = dict(root_tag="t", arm="FROZEN1", capture="T2", variant="iphone_v2", set="x", chain_item_id=item_id, item_name=name, v_stock=vs, v_carve=vc, v_plane=vp, v_env=venv,
             gate_path=gate, carve_available=True, footprint_cm2=A, height_med_mm=h, geom_equal=True, identity_ok=True, audit_ok=True, inputs_ok=True, identity_conflict=False,
             identity_pass=True, row_status="ok", cell_status="ok", cell_identity_ok=True)
    d.update(kw)
    return d


def scored(gid, vg, row_item=None, vhat=None, family="FA", name="apple"):
    found = row_item is not None
    vh = vhat if found else 0.0
    ape = 100.0 * abs(vh / vg - 1.0) if found else 100.0
    return dict(arm="FROZEN1", gid=gid, family=family, V_g=vg, found=int(found), row_item=(row_item if found else np.nan), V_hat=vh, pred_name=name, ape=ape,
                signed=100.0 * (vh / vg - 1.0) if found else -100.0)


def fixture(plates):
    items, scenes, tvs = [], [], []
    for P in plates:
        s = P["scene"]
        items += [dict(r, scene=s) for r in P["scored"]]
        vg = sum(r["V_g"] for r in P["scored"])
        rows = [dict(r, scene=s) for r in P.get("kept", [])]
        tot = sum(r["v_stock"] for r in rows) + P.get("tot_extra", 0.0)
        sgn = 100.0 * (tot / vg - 1.0) if vg else 0.0
        status = P.get("status", "ok")
        ape = abs(sgn) * P.get("tot_scale", 1.0)
        if status != "ok":
            ape, sgn = 100.0, -100.0
        scenes.append(dict(arm="FROZEN1", scene=s, status=status, n_items=P.get("n_items", len(rows)), tot_v_ape=ape, tot_v_sgn=sgn, n_scored=len(P["scored"])))
        tvs += rows if status == "ok" else []
    return pd.DataFrame(items), pd.DataFrame(scenes), pd.DataFrame(tvs)


def build(plates):
    it, sc, tv = fixture(plates)
    return M.build_root(it, sc, tv, MEMBERS, KNOWN, None)


def close(a, b, rel=1e-9):
    assert M.rel_close(a, b, rel), f"{a} != {b}"


def ids(it, col, val):
    return sorted(f"{s}/g{g}" for s, g, v in zip(it["scene"], it["gid"], it[col]) if v == val)


# ------------------------------------------------------------------------------------------------------------------------------------ CHECKS (hand-derived)
def check_blend():
    close(M.blend(16.0, 1.0), 8.0)           # 16^0.75 * 1^0.25
    close(M.blend(1.0, 16.0), 2.0)           # 1^0.75 * 16^0.25: the weight 0.75 is on plane closing
    close(M.blend(0.5, 16.0), 2.0)           # F(0.5) = 1 mL
    close(M.blend(-3.0, 16.0), 2.0)          # F of a negative volume = 1 mL
    close(M.blend(16.0, -3.0), 8.0)


def check_item_error():
    e = M.item_error([16.0, 0.0, 5.0, 0.0, -5.0], [10.0, 10.0, 10.0, 10.0, 10.0], [True, False, True, True, True])
    assert list(np.round(e, 9)) == [60.0, 100.0, 50.0, 100.0, 150.0]   # missed counts 100; a found item of volume 0 has error 100; negative volumes are not floored


def check_plate_total():
    close(M.plate_total_error(34.0, 23.0, False), 100.0 * (34.0 / 23.0 - 1.0))
    assert M.plate_total_error(5.0, 23.0, True) == 100.0 and M.plate_total_error(0.0, 23.0, False) == 100.0


def check_cap_boundaries():
    area = np.array([25.0, 25.0000001, 20.0, 20.0, np.nan, 20.0, 20.0, 20.0])
    h = np.array([10.0, 10.0, 10.0000001, 8.0, 8.0, np.nan, 8.0, 8.0])
    vx = np.array([100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 3.0, 4.0])
    v, ch = M.t2_cap(vx, area, h, np.ones(8, bool), np.full(8, 2.0), np.full(8, 10.0), np.full(8, 50.0))
    assert list(v) == [5.0, 100.0, 100.0, 4.0, 100.0, 100.0, 3.0, 4.0]       # both size conditions inclusive; NaN leaves V_X; min, never a raise
    assert list(ch) == [True, False, False, True, False, False, False, False]  # A t / 10 < V_X strictly: a cap equal to V_X changes nothing
    v, ch = M.t2_cap([100.0], [20.0], [8.0], [False], [2.0], [10.0], [50.0])
    assert v[0] == 100.0 and not ch[0]                                          # a name outside the class is never capped


def check_arms_and_cap():
    R = build([dict(scene="s0", scored=[scored(1, 10.0, 1, 16.0), scored(2, 5.0, 2, 16.0, name="tortilla chips"), scored(3, 8.0)],
                    kept=[kept(1), kept(2, name="tortilla chips", A=20.0, h=8.0), kept(3, name="tortilla chips", vs=2.0, vc=2.0, vp=2.0, A=20.0, h=8.0)])])
    it, pl = R["items"], R["plates"]
    want = {"R0": [60, 220, 100], "CV": [90, 80, 100], "C2": [60, 220, 100], "C1": [20, 60, 100], "T2R0": [60, 20, 100], "T2C1": [20, 20, 100], "T2C2": [60, 20, 100]}
    for a, w in want.items():
        for got, exp in zip(it["err_" + a], w):
            close(got, exp)
    assert list(it["changed"]) == [False, True, False] and list(it["found"]) == [True, True, False]
    wt = {"R0": 34.0, "CV": 4.0, "C2": 34.0, "C1": 18.0, "T2R0": 22.0, "T2C1": 14.0, "T2C2": 22.0}
    for a, tot in wt.items():
        close(pl["tot_err_" + a][0], 100.0 * abs(tot / 23.0 - 1.0))        # extras and absorbed fragments are in the total, missed items are not
    assert R["s1"]["failed_plates"] == 0 and R["s1"]["verdict"] == "PASSED"


def check_fallback():
    one = lambda i, **kw: kept(i, **kw)   # noqa: E731
    P = [dict(scene="s1", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1), one(2, identity_pass=False)]),
         dict(scene="s2", scored=[scored(1, 10.0, 1, 16.0), scored(2, 2.0, 2, 0.001)], kept=[one(1), one(2, vs=0.001 * (1 + 1e-5), vc=0.001, vp=0.001)]),
         dict(scene="s3", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1)], tot_extra=16.0, n_items=2),
         dict(scene="s4", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1), one(2)], n_items=1),
         dict(scene="s5", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1), one(2)], tot_scale=1.00001),
         dict(scene="s6", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1), one(2, cell_identity_ok=False)]),   # V7: `cell_identity_ok` is not read (row status and cell status are): passes
         dict(scene="s7", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[one(1), one(2)])]
    R = build(P)
    it, pl, s1 = R["items"], R["plates"].set_index("scene"), R["s1"]
    assert s1["failed_plate_ids"] == ["s1", "s2", "s3", "s4", "s5"] and s1["failed_plates"] == 5 and not pl.loc["s6", "failed"] and not pl.loc["s7", "failed"]
    assert s1["fallback_item_ids"] == ["s1/g2", "s2/g2", "s3/g2", "s4/g1", "s4/g2", "s5/g1", "s5/g2"] and s1["fallback_items"] == 7     # s3: only the item without a replay row (text v7, third repair)
    assert s1["fallback_reasons"] == {"replay_flag": 1, "compare": 1, "plate_total": 2, "no_replay_row": 1, "extra_rows": 2}
    row = it.set_index(["scene", "gid"])
    close(row.loc[("s1", 2), "err_C1"], 60.0)       # the fallback volume is the chain's own: V_hat = 16, not the blend 8
    close(row.loc[("s1", 1), "err_C1"], 20.0)
    close(pl.loc["s1", "tot_err_C1"], 20.0)         # (8 + 16) / 20 = 1.2
    close(row.loc[("s2", 2), "err_R0"], 99.95)      # a failed comparison takes the published V_hat (0.001), reading R3
    for a in M.ARMS:
        close(pl.loc["s4", "tot_err_" + a], 60.0)  # on a failed plate every kept item takes v_stock: the chain's published total
    for a, want in (("R0", 60.0), ("CV", 15.0), ("C2", 60.0), ("C1", 20.0), ("T2R0", 60.0), ("T2C1", 20.0), ("T2C2", 60.0)):
        close(pl.loc["s3", "tot_err_" + a], want)   # s3: one replay row of two, the total passes with the missing item at its V_hat (16): row 1 under the arm + 16, over 20
    for a in M.ARMS:
        close(pl.loc["s5", "tot_err_" + a], 60.0 * 1.00001)
    assert not row.loc[("s7", 2), "fb"] and row.loc[("s7", 2), "changed"] == False   # noqa: E712
    assert M.stage1_verdict(7, 6, 0.0) == "NOT TESTED"


def check_a1():
    a1 = dict(vp=np.nan, venv=-0.5, vs=-0.5, vc=1.0, A=10.0, h=5.0, identity_ok=False, audit_ok=False, identity_pass=False, cell_identity_ok=False)
    P = [dict(scene="s8", scored=[scored(1, 10.0, 1, 16.0), scored(2, 2.0, 2, -0.5)], kept=[kept(1), kept(2, **a1)]),
         dict(scene="s9", scored=[scored(1, 10.0, 1, 16.0), scored(2, 2.0, 2, -0.5)], kept=[kept(1), kept(2, **dict(a1, inputs_ok=False))]),
         dict(scene="s10", scored=[scored(1, 10.0, 1, 16.0), scored(2, 2.0, 2, 3.0)], kept=[kept(1), kept(2, vp=np.nan, venv=3.0, vs=3.0, identity_pass=True)])]
    R = build(P)
    row, pl, s1 = R["items"].set_index(["scene", "gid"]), R["plates"].set_index("scene"), R["s1"]
    assert not row.loc[("s8", 2), "fb"] and row.loc[("s9", 2), "fb"] and row.loc[("s10", 2), "fb"]
    assert s1["a1_rows"] == 2 + 0 and s1["failed_plate_ids"] == ["s10", "s9"]       # s8 and s9 are A1 rows (v_env <= 0); s10 has an envelope above 0: not A1
    close(row.loc[("s8", 2), "vol_C2"], -0.5)       # v_plane := v_env, not floored
    close(row.loc[("s8", 2), "vol_C1"], 1.0)        # inside the blend F floors it to 1 mL
    close(row.loc[("s8", 2), "vol_R0"], -0.5)
    close(row.loc[("s8", 2), "err_R0"], 125.0)
    close(row.loc[("s8", 2), "err_C1"], 50.0)
    close(pl.loc["s8", "tot_err_R0"], 100.0 * abs(15.5 / 12.0 - 1.0))
    close(pl.loc["s8", "tot_err_C1"], 25.0)
    close(row.loc[("s9", 2), "err_C1"], 125.0)      # failed other flag: fallback


def check_crash_and_population():
    P = [dict(scene="s11", scored=[scored(1, 10.0), scored(2, 5.0)], status="pipeline_failure"),
         dict(scene="s12", scored=[]),
         dict(scene="s13", scored=[scored(1, 10.0, 1, 16.0)], kept=[kept(1)])]
    R = build(P)
    it, pl = R["items"], R["plates"].set_index("scene")
    assert list(pl.index) == ["s11", "s13"] and bool(pl.loc["s11", "crash"]) and R["s1"]["n_plates"] == 2     # a plate without a scored item is not counted
    assert list(it[it["scene"] == "s11"]["err_T2C1"]) == [100.0, 100.0]
    for a in M.ARMS:
        assert pl.loc["s11", "tot_err_" + a] == 100.0
    assert R["s1"]["failed_plates"] == 0


def check_names():
    P = [dict(scene="s0", scored=[scored(1, 5.0, 1, 16.0), scored(2, 5.0, 2, 16.0), scored(3, 5.0, 3, 16.0)],
              kept=[kept(1, name="mystery", A=20.0, h=8.0), kept(2, name="Tortilla chips", A=20.0, h=8.0), kept(3, name=" tortilla chips ", A=20.0, h=8.0)])]
    R = build(P)
    assert list(R["items"]["changed"]) == [False, False, True]                       # no case folding, white space stripped
    assert R["s1"]["names_outside_table"] == [("Tortilla chips", 1), ("mystery", 1)]


def check_holm():
    out = M.holm_adjust([("HA1", 0.01), ("HA2", 0.04), ("HA3", 1.0), ("HA4", 0.02), ("HA5", 0.03)])
    want = {"HA1": (0.05, 1), "HA4": (0.08, 2), "HA5": (0.09, 3), "HA2": (0.09, 4), "HA3": (1.0, 5)}   # HA2: 2 * 0.04 = 0.08 is lifted to the running maximum 0.09
    for k, (p, r) in want.items():
        close(out[k][0], p)
        assert out[k][1] == r
    close(out["HA1"][2], 0.01)       # thresholds 0.05 / (5 - rank + 1) by rank
    close(out["HA4"][2], 0.0125)
    close(out["HA5"][2], 0.05 / 3)
    close(out["HA2"][2], 0.025)
    close(out["HA3"][2], 0.05)
    tie = M.holm_adjust([("a", 0.01), ("b", 0.01)])
    assert tie["a"][1] == 1 and tie["b"][1] == 2                                     # equal p keep the listing order
    close(tie["a"][0], 0.02)
    close(tie["b"][0], 0.02)
    assert M.holm_adjust([("a", 0.9), ("b", 0.8)])["a"][0] == 1.0                    # min(1, .)


def check_p_value():
    close(M.p_value(np.array([-1.0, -2.0, -3.0, 0.5]), 4), 0.8)                       # 2 (1 + min(3, 1)) / 5
    close(M.p_value(np.array([-1.0] * 9999), 9999), 2.0 / 10000.0)
    assert M.p_value(np.array([0.0, 0.0]), 2) == 1.0                                  # min(1, 2 (1 + 2) / 3)


def check_labels():
    assert M.label_h1(-3.0, -0.5) == "SUPPORTED" and M.label_h1(-3.0, 0.0) == "INCONCLUSIVE"       # U < 0 strictly
    assert M.label_h1(-1.0, 0.5) == "NOT SUPPORTED" and M.label_h1(-2.0, 0.5) == "INCONCLUSIVE"    # L > -2.0 strictly
    assert M.label_h1(0.5, 3.0) == "NOT SUPPORTED" and M.label_h1(-5.0, 1.0) == "INCONCLUSIVE"
    assert M.label_h1f(-0.001) == "SUPPORTED-F" and M.label_h1f(0.0) == "NOT SHOWN-F"
    assert M.label_ha(-1.0, 0.0499) == "SUPPORTED" and M.label_ha(-1.0, 0.05) == "NOT SHOWN"        # an adjusted p of 0.05 is not below 0.05
    assert M.label_ha(1.0, 0.01) == "REVERSED" and M.label_ha(-1.0, 0.5) == "NOT SHOWN" and M.label_ha(-1.0, 0.01, tested=False) == "NOT TESTED"
    assert M.label_r6(-0.1) == "SUPPORTED" and M.label_r6(0.0) == "NOT SHOWN"
    assert M.ha3_testable(20, 8) and not M.ha3_testable(19, 8) and not M.ha3_testable(20, 7)


def check_flags():
    assert M.flag_status(0.0) == "ok" and M.flag_status(1e-12) == "raised" and M.flag_status(-3.0) == "ok"
    assert M.flag_status(float("nan")) == "not evaluated" and M.flag_status(None) == "not evaluated"
    e0 = np.full(20, 50.0)
    e1 = e0.copy()
    e1[:5] = 61.0
    f = M.flag5(e1, e0)
    assert f["n"] == 20 and f["n_worse"] == 5 and f["applies"] and not f["raised"]                  # exactly 25 %: not more than 25 %
    e1[5] = 61.0
    assert M.flag5(e1, e0)["raised"]                                                                # 6 of 20 = 30 %
    e1 = e0 + 10.0
    assert M.flag5(e1, e0)["n_worse"] == 0                                                          # exactly 10 points: not more than 10
    f = M.flag5(np.full(19, 99.0), np.full(19, 1.0))
    assert not f["applies"] and not f["raised"] and f["n"] == 19                                    # fewer than 20 changed items: not applicable, not raised


def _flags(**over):
    base = {x: {"F1": "ok", "F2": "ok", "F3": "ok", "F4": "ok", "F5": "not applicable"} for x in M.FLAG_ARMS}
    base["T2C1"]["F5"] = "ok"
    for k, v in over.items():
        x, f = k.split("_")
        base[x][f] = v
    return base


def check_ship():
    S = M.ship_decision
    assert S("SUPPORTED", _flags(), "SUPPORTED", "SUPPORTED", "NOT SHOWN", 15.0, 14.0)["decision"] == "FROZEN-2"
    assert S("SUPPORTED", _flags(), "NOT SHOWN", "NOT SHOWN", "SUPPORTED", 15.0, 14.0)["decision"] == "FROZEN-2"
    r = S("SUPPORTED", _flags(T2C1_F3="raised"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)
    assert r["decision"] == "C1" and r["route"] == "component rule" and r["blocked_by"] == [{"code": "F3 of T2(C1)", "reason": "raised"}]
    assert S("SUPPORTED", _flags(T2C1_F2="not evaluated"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "C1"   # not evaluated counts as raised
    assert S("SUPPORTED", _flags(T2C1_F5="raised"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "C1"
    assert S("SUPPORTED", _flags(T2C1_F5="not evaluated"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "C1"
    assert S("SUPPORTED", _flags(), "SUPPORTED", "SUPPORTED", "REVERSED", 15.0, 14.0)["decision"] == "C2"                          # HA3 REVERSED blocks FROZEN-2
    assert S("INCONCLUSIVE", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)["decision"] == "C2"                      # the lower point estimate
    assert S("NOT SUPPORTED", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 14.0, 15.0)["decision"] == "C1"
    assert S("INCONCLUSIVE", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 14.0, 14.0)["decision"] == "C1"                      # exact tie: C1
    assert S("INCONCLUSIVE", _flags(C2_F4="raised"), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)["decision"] == "C1"        # C2 has a flag: not admitted
    r = S("INCONCLUSIVE", _flags(C1_F1="raised", C2_F3="not evaluated"), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)
    assert r["decision"] == "FROZEN-1" and not r["admitted_C1"] and not r["admitted_C2"]
    assert S("INCONCLUSIVE", _flags(C1_F5="raised"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "C1"        # flag 5 is not a component flag
    assert S("INCONCLUSIVE", _flags(), "NOT SHOWN", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "FROZEN-1"                # HA1 and HA2 not supported
    assert S("NOT TESTED", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)["decision"] == "not decided"


def check_stage1_verdict():
    V = M.stage1_verdict
    assert [V(200, f, 0.0) for f in (0, 4, 5, 20, 21)] == ["PASSED", "PASSED", "FALLBACK", "FALLBACK", "NOT TESTED"]
    assert [V(285, f, 0.0) for f in (5, 6, 28, 29)] == ["PASSED", "FALLBACK", "FALLBACK", "NOT TESTED"]
    assert V(200, 0, 1e-9) == "PASSED" and V(200, 0, 2e-9) == "NOT TESTED" and V(200, 5, 2e-9) == "NOT TESTED"


def _rng_data(n):
    r = np.random.default_rng(5)
    lab = r.choice(["s9", "s10", "s2", "s33", "s4", "s1", "s70", "s5", "s8"], n)
    return r.normal(size=n) * 10, r.normal(size=n) * 10 + 2, lab


def check_engine_equals_naive():
    for n in (60, 61):
        a, b, lab = _rng_data(n)
        r1, n1 = M.boot_single(a, lab, B=300, chunk=17), M.naive_boot1(a, lab, 300)
        assert (r1["point"], r1["lo"], r1["hi"]) == n1
        r2, n2 = M.boot_paired(a, b, lab, B=300, chunk=17), M.naive_boot2(a, b, lab, 300)
        assert (r2["point"], r2["lo"], r2["hi"], r2["p"], r2["B_eff"]) == n2


def check_chunk_invariance():
    a, b, lab = _rng_data(60)
    assert M.boot_paired(a, b, lab, B=300, chunk=7) == M.boot_paired(a, b, lab, B=300, chunk=300)


def check_part_skips():
    lab = np.array(list("aaabbbcccddd"))
    a, b = np.arange(12.0), np.arange(12.0)[::-1] * 0.5
    mask = lab == "c"
    r, n = M.boot_paired(a, b, lab, B=500, mask=mask), M.naive_boot2(a, b, lab, 500, mask=mask)
    assert (r["point"], r["lo"], r["hi"], r["p"], r["B_eff"]) == n
    assert r["skipped"] == 500 - n[4] and 0 < r["skipped"] < 500 and r["n_scenes_part"] == 1 and r["n"] == 3 and r["n_scenes"] == 4
    z = M.boot_paired(a, b, lab, B=50, mask=np.zeros(12, bool))
    assert z["n"] == 0 and z["B_eff"] == 0 and z["skipped"] == 50 and z["p"] != z["p"]


def check_compare():
    doc = {"quantities": {"x.pt": {"value": 1.0, "kind": "point"}, "x.pt2": {"value": 1.0, "kind": "point"}, "x.lo": {"value": 2.0, "kind": "interval_end"},
                          "x.lab": {"value": "SUPPORTED", "kind": "label"}, "x.n": {"value": 3, "kind": "count"}, "x.n2": {"value": 3, "kind": "count"},
                          "x.gone": {"value": 1, "kind": "count"}, "x.free": {"value": 1, "kind": "count"}, "x.nul": {"value": None, "kind": "point"}}}
    sc = {"a": {"pt": 1.0 + 1e-8, "pt2": 1.0 + 1e-10, "lo": 2.0 * (1 + 1e-15), "lab": "NOT SHOWN", "n": 3, "n2": 4, "nul": None}}
    mp = {"x.pt": "a.pt", "x.pt2": "a.pt2", "x.lo": "a.lo", "x.lab": "a.lab", "x.n": "a.n", "x.n2": "a.n2", "x.gone": "a.nothing", "x.nul": "a.nul", "y.unknown": "a.n"}
    rep = M.compare(doc, sc, mp)
    st = {r["name"]: r["status"] for r in rep["rows"]}
    assert st == {"x.pt": "different", "x.pt2": "equal", "x.lo": "equal", "x.lab": "different", "x.n": "equal", "x.n2": "different", "x.gone": "missing_in_scorer",
                  "x.free": "unmapped", "x.nul": "equal"}                                      # numbers at 1e-9 relative, counts and labels exactly
    assert rep["exit_code"] == 1 and rep["counts"]["different"] == 3 and rep["mapping_names_without_quantity"] == ["y.unknown"]
    assert M.compare(doc, sc, mp, interval_rel=0.0)["counts"]["different"] == 4              # interval ends can be compared exactly on request
    ok = M.compare({"quantities": {"x.n": doc["quantities"]["x.n"]}}, sc, {"x.n": "a.n"})
    assert ok["exit_code"] == 0


def check_r0_published():
    """Planner, 2026-12-07, item 1: R0 is the published V_hat; the replay's v_stock (here 1e-7 relative away: passes stage 1) is only compared with it."""
    R = build([dict(scene="s0", scored=[scored(1, 10.0, 1, 16.0000016), scored(2, 10.0, 2, 16.0)], kept=[kept(1), kept(2)])])
    it, pl = R["items"], R["plates"]
    close(it["err_R0"][0], 100.0 * abs(16.0000016 / 10.0 - 1.0), 1e-12)            # 60.00016, not the 60.0 of v_stock
    assert not it["fb"][0] and R["s1"]["failed_plates"] == 0
    close(pl["tot_err_R0"][0], 100.0 * abs((16.0000016 + 16.0) / 20.0 - 1.0), 1e-12)
    close(R["s1"]["median_r0_recomputed"], float(np.median(it["err_R0"])), 1e-12)


def check_capture():
    C = M.capture_recommendation
    assert C("FROZEN-2", "SUPPORTED", "NOT SHOWN", -0.5, 3.0) is True
    assert C("FROZEN-2", "SUPPORTED", "NOT SHOWN", 0.0, 3.0) is True               # a lower end of 0 does not lie wholly above 0
    assert C("FROZEN-2", "SUPPORTED", "SUPPORTED", 0.1, -5.0) is False              # D6t of T2(C1), not of R0, decides when FROZEN-2 ships
    assert C("FROZEN-2", "NOT SHOWN", "SUPPORTED", -1.0, -1.0) is False             # HA5 decides, not R6
    assert C("FROZEN-1", "NOT SHOWN", "SUPPORTED", 5.0, -1.0) is True               # R6 and D6t of R0 when FROZEN-1 ships
    assert C("not decided", "SUPPORTED", "SUPPORTED", 5.0, -1.0) is True      # H1 NOT TESTED reads R6
    assert C("not decided", "SUPPORTED", "NOT SHOWN", 5.0, -1.0) is False
    assert C("C1", "SUPPORTED", "SUPPORTED", -1.0, -1.0) is False and C("C2", "SUPPORTED", "SUPPORTED", -1.0, -1.0) is False     # no test registered for C1 and C2
    assert C("FROZEN-2", "SUPPORTED", "SUPPORTED", float("nan"), -1.0) is False     # a number that is not evaluated: not recommended, never empty


def check_words():
    assert M.fallback_words("FALLBACK", 7) == "with 7 plates on the fallback"
    assert M.fallback_words("PASSED", 3) == "" and M.fallback_words("NOT TESTED", 25) == ""
    P = [dict(scene=f"s{i:02d}", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[kept(1), kept(2, identity_pass=(i != 3))]) for i in range(20)]
    R = build(P)       # one failed plate of 20: floor(0.02 * 20) = 0 < 1 <= floor(0.10 * 20) = 2
    assert R["s1"]["failed_plates"] == 1 and R["s1"]["verdict"] == "FALLBACK" and R["s1"]["words"] == "with 1 plate on the fallback"


def check_mirrors():
    F = M.mirrors_of
    assert F("main.D2.lo", "interval_end") == {"boot", "blend", "replay"}
    assert F("main.D3.point", "point") == {"replay"}
    assert F("main.D1.point", "point") == {"thin", "blend", "replay"}
    assert F("main.abs.BASE.median_ape.point", "point") == set() and F("main.abs.BASE.median_ape.lo", "interval_end") == {"boot"}
    assert F("main.abs.R0.median_ape.point", "point") == set() and F("main.n.plates", "count") == set()
    assert F("main.abs.T2C1.median_ape.point", "point") == {"thin", "blend", "replay"}
    assert F("main.s1.failed_plates", "count") == {"replay"} and "thin" in F("main.s1.names_outside_table", "list")
    assert {"boot", "thin", "blend", "replay"} <= F("test.ship.decision", "label")
    assert F("test.HA2.p_adj", "p") >= {"boot", "thin", "blend", "replay"}          # a Holm-adjusted p reads all the p-values of the family
    assert F("main.F3.C2.lo", "interval_end") == {"boot", "replay"}


CHECKS = [check_blend, check_item_error, check_plate_total, check_cap_boundaries, check_arms_and_cap, check_fallback, check_a1, check_crash_and_population, check_names,
          check_holm, check_p_value, check_labels, check_flags, check_ship, check_stage1_verdict, check_engine_equals_naive, check_chunk_invariance, check_part_skips, check_compare,
          check_r0_published, check_capture, check_words, check_mirrors]


@pytest.mark.parametrize("fn", CHECKS, ids=lambda f: f.__name__)
def test_check(fn):
    fn()


# ------------------------------------------------------------------------------------------------------------------------------------ MUTANTS (deliberate defects)
def _t2_factory(h_ok=lambda h, H: h <= H, a_ok=lambda a, L: a <= L ** 2 / 100.0, pick=np.minimum, binds=lambda cap, vx: cap < vx):
    def t2(vx, area, height, in_class, t, H, L):
        vx, area, height = (np.asarray(x, float) for x in (vx, area, height))
        with np.errstate(invalid="ignore"):
            cap = area * np.asarray(t, float) / 10.0
            use = np.asarray(in_class, bool) & h_ok(height, np.asarray(H, float)) & a_ok(area, np.asarray(L, float)) & np.isfinite(cap)
            return np.where(use, pick(vx, cap), vx), use & binds(cap, vx)
    return t2


def _blend_factory(w, floor):
    return lambda vp, vc: np.exp(w * np.log(np.maximum(np.asarray(vp, float), floor)) + (1.0 - w) * np.log(np.maximum(np.asarray(vc, float), floor)))


def _holm_factory(running_max=True, mult=lambda m, r: m - r, key=lambda ps, i: (ps[i][1], i)):
    def holm(ps):
        m, run, out = len(ps), 0.0, {}
        for r, i in enumerate(sorted(range(m), key=lambda i: key(ps, i))):
            v = min(1.0, mult(m, r) * ps[i][1])
            run = max(run, v) if running_max else v
            out[ps[i][0]] = (run, r + 1, 0.05 / (m - r))
        return out
    return holm


_CAP = M.capture_recommendation
_orig = {n: getattr(M, n) for n in ("flag_status", "flag5", "label_h1", "ship_decision", "stage1_verdict", "boot_paired", "groups_of", "_wmedian", "rel_close")}


def _flag5_factory(share_ge=False, diff_ge=False):
    def f5(e1, e0):
        e1, e0 = np.asarray(e1, float), np.asarray(e0, float)
        n = len(e1)
        w = int((((e1 - e0) >= 10.0) if diff_ge else ((e1 - e0) > 10.0)).sum())
        sh = w / n if n else float("nan")
        return {"n": n, "n_worse": w, "share_worse": sh, "applies": n >= M.MIN_CHANGED, "raised": bool(n >= M.MIN_CHANGED and (sh >= 0.25 if share_ge else sh > 0.25))}
    return f5


def _ship_tie_c2(*a, **k):
    out = _orig["ship_decision"](*a, **k)
    if out["admitted_C1"] and out["admitted_C2"] and a[5] == a[6]:
        out = dict(out, decision="C2")
    return out


def _label_h1_wrong(lo, hi):
    return "SUPPORTED" if hi < 0 else ("NOT SUPPORTED" if lo > 0 else "INCONCLUSIVE")


def _groups_unsorted(labels):
    lab = np.asarray(labels, dtype=object).tolist()
    index = {}
    for x in lab:
        index.setdefault(x, len(index))
    return np.array([index[x] for x in lab], dtype=np.int64), len(index)


def _wmedian_lower(sv, sg, C):
    cum = np.cumsum(C[:, sg], axis=1)
    tot = cum[:, -1]
    i1 = (cum > ((tot - 1) // 2)[:, None]).argmax(axis=1)
    return sv[i1], tot


MUTANTS = {
    "holm_without_running_max": ("holm_adjust", _holm_factory(running_max=False)),
    "holm_bonferroni": ("holm_adjust", _holm_factory(mult=lambda m, r: m)),
    "holm_ties_in_reverse_order": ("holm_adjust", _holm_factory(key=lambda ps, i: (ps[i][1], -i))),
    "cap_height_strict": ("t2_cap", _t2_factory(h_ok=lambda h, H: h < H)),
    "cap_area_strict": ("t2_cap", _t2_factory(a_ok=lambda a, L: a < L ** 2 / 100.0)),
    "cap_raises_volumes": ("t2_cap", _t2_factory(pick=np.maximum)),
    "cap_binds_when_equal": ("t2_cap", _t2_factory(binds=lambda cap, vx: cap <= vx)),
    "blend_weights_swapped": ("blend", _blend_factory(0.25, 1.0)),
    "blend_without_floor": ("blend", _blend_factory(0.75, 1e-300)),
    "missed_item_error_zero": ("item_error", lambda vol, vg, found: np.where(np.asarray(found, bool), 100.0 * np.abs(np.asarray(vol, float) / np.asarray(vg, float) - 1.0), 0.0)),
    "h1_not_supported_at_zero": ("label_h1", _label_h1_wrong),
    "flag_at_zero": ("flag_status", lambda lo: "not evaluated" if lo is None or not math.isfinite(lo) else ("raised" if lo >= 0 else "ok")),
    "flag5_share_at_25_percent": ("flag5", _flag5_factory(share_ge=True)),
    "flag5_difference_at_10_points": ("flag5", _flag5_factory(diff_ge=True)),
    "flag5_needs_19_items": ("MIN_CHANGED", 19),
    "p_value_without_one": ("p_value", lambda d, B: float(min(1.0, 2.0 * min(int((d <= 0).sum()), int((d >= 0).sum())) / (B + 1)))),
    "crash_plate_total_zero": ("plate_total_error", lambda tv, vg, crash: 0.0 if crash else 100.0 * abs(tv / vg - 1.0)),
    "ship_tie_goes_to_c2": ("ship_decision", _ship_tie_c2),
    "stage1_limit_off_by_one": ("stage1_verdict", lambda n, failed, d: _orig["stage1_verdict"](n, failed + 1, d)),
    "no_fallback_detection": ("rel_close", lambda a, b, rel: True),
    "names_case_folded": ("norm_name", lambda x: x.strip().lower() if isinstance(x, str) else ""),
    "groups_not_sorted": ("groups_of", _groups_unsorted),
    "median_of_even_count_is_lower": ("_wmedian", _wmedian_lower),
    "mask_ignored_in_paired_bootstrap": ("boot_paired", lambda a, b, labels, B=M.B_DEFAULT, mask=None, chunk=M.CHUNK: _orig["boot_paired"](a, b, labels, B=B, mask=None, chunk=chunk)),
    "class_lookup_empty": ("lookup", lambda names, members: (np.zeros(len(names), bool),) + tuple(np.full(len(names), np.nan) for _ in range(3))),
    "r0_taken_from_the_replay": ("r0_volume", lambda v_hat, v_stock: v_stock),
    "capture_reads_the_wrong_arm": ("capture_recommendation", lambda d, ha5, r6, lo_t2c1, lo_r0: _CAP(d, ha5, r6, lo_r0, lo_t2c1)),
    "fallback_words_dropped": ("fallback_words", lambda verdict, k: ""),
    "mirror_declaration_dropped": ("mirrors_of", lambda name, kind: set()),
}


def test_baseline_has_no_failing_check_and_enough_mutants():
    assert len(MUTANTS) >= 10
    assert [fn.__name__ for fn in CHECKS if _fails(fn)] == []


def _fails(fn):
    try:
        fn()
    except Exception:
        return True
    return False


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_mutant_is_caught(name, monkeypatch):
    attr, repl = MUTANTS[name]
    assert hasattr(M, attr), attr
    monkeypatch.setattr(M, attr, repl)
    caught = [fn.__name__ for fn in CHECKS if _fails(fn)]
    assert caught, f"mutant {name} survived: no check failed"


# ------------------------------------------------------------------------------------------------------------------------------------ integration on a synthetic world
def _world(tmp_path, roots=("main", "v3b_nom")):
    """30 scenes, each with an apple (V_g 100: v_stock 130, plane 120, carve 110) and chips (V_g 10, A 20, h 8: v_stock 40, plane 30, carve 20; cap = 4 mL).  Every resample holds as many
    apples as chips, so every statistic of a resample is the same: hand-derived values (R0 165, C2 110, CV 55, C1 (e_a + e_c) / 2, T2(C1) (e_a + 60) / 2)."""
    P = [dict(scene=f"s{k:03d}", scored=[scored(1, 100.0, 1, 130.0, family="FA"), scored(2, 10.0, 2, 40.0, family="FB", name="tortilla chips")],
              kept=[kept(1, vs=130.0, vp=120.0, vc=110.0), kept(2, name="tortilla chips", vs=40.0, vp=30.0, vc=20.0, A=20.0, h=8.0)]) for k in range(30)]
    it, sc, tv = fixture(P)
    members = tmp_path / "prior.csv"
    members.write_text("name,j1_thk_typ,j2_thk_typ,j1_height_mm,j2_height_mm,j1_dim_mm,j2_dim_mm\n" + "".join(f"{n},2,2,10,10,50,50\n" for n in M.S2_NAMES) + "apple,,,,,,\n")
    spec = {"prior_table": str(members), "check_prior_sha": False, "roots": {}}
    for r in roots:
        it.to_csv(tmp_path / f"{r}_items.csv", index=False)
        sc.to_csv(tmp_path / f"{r}_scenes.csv", index=False)
        tv.to_csv(tmp_path / f"{r}_tv.csv", index=False)
        (tmp_path / f"{r}_sum.json").write_text(json.dumps({"absolute": {"FROZEN1": {"median_ape": [165.0, 0, 0]}}}))
        spec["roots"][r] = {"rows_items": f"{r}_items.csv", "rows_scenes": f"{r}_scenes.csv", "summary": f"{r}_sum.json", "replay_rows": f"{r}_tv.csv"}
    (tmp_path / "roots.json").write_text(json.dumps(spec))
    return tmp_path / "roots.json"


def test_world_end_to_end_and_compare(tmp_path):
    doc = M.compute(_world(tmp_path), tmp_path / "out", B=1000, B_family=1000)
    q = {k: v["value"] for k, v in doc["quantities"].items()}
    ea = abs(math.exp(0.75 * math.log(120) + 0.25 * math.log(110)) - 100.0)              # |C1 / V_g - 1| * 100 for the apple
    ec = abs(math.exp(0.75 * math.log(30) + 0.25 * math.log(20)) / 10.0 - 1.0) * 100.0   # for the chips
    assert q["main.n.plates"] == 30 and q["main.n.scored_items"] == 60 and q["main.s1.verdict"] == "PASSED" and q["main.s1.median_r0_absdiff"] == 0.0
    close(q["main.abs.R0.median_ape.point"], 165.0)
    close(q["main.abs.C2.median_ape.point"], 110.0)
    close(q["main.abs.CV.median_ape.point"], 55.0)
    close(q["main.abs.C1.median_ape.point"], (ea + ec) / 2.0)
    close(q["main.abs.T2C1.median_ape.point"], (ea + 60.0) / 2.0)
    close(q["main.D1.point"], (ea + 60.0) / 2.0 - 165.0)
    assert q["main.D1.lo"] == q["main.D1.hi"] == q["main.D1.point"]                       # every resample holds as many apples as chips
    assert q["main.changed.n_items"] == 30 and q["main.changed.n_scenes"] == 30
    close(q["main.D4.point"], 60.0 - ec)
    assert q["main.D4.n"] == 30 and q["main.D4.skipped"] == 0 and q["main.D4.B_eff"] == 1000
    close(q["main.F3.T2C1.point"], ea - 30.0)                                              # the apples are the items of 80 mL and above
    assert q["main.F3.T2C1.status"] == "ok" and q["main.F4.C2.status"] == "ok" and q["main.flag5.T2C1.raised"] is False and q["main.flag5.T2C1.n_worse"] == 0
    assert q["test.H1.label"] == "SUPPORTED" and q["test.H1F.label"] == "SUPPORTED-F" and q["test.H1F.n_families"] == 2
    assert q["test.HA1.label"] == q["test.HA2.label"] == q["test.HA3.label"] == q["test.HA4.label"] == "SUPPORTED"
    assert q["test.HA5.label"] == "NOT TESTED" and q["test.holm.complete"] is False and q["test.R6.label"] == "NOT TESTED" and q["test.capture.recommended"] is False
    close(q["test.HA1.p_raw"], 2.0 / 1001.0)
    close(q["test.HA1.p_adj"], 5 * 2.0 / 1001.0)
    assert q["test.ship.decision"] == "FROZEN-2" and q["test.ship.route"] == "H1"
    assert q["main.S3.D2.n_scenes"] == 2 and q["main.S3.D2.hi"] < 0 and q["main.S3.D3.hi"] < 0 and q["test.words.main"] == "" and q["main.s1.words"] == ""   # two family clusters
    assert doc["quantities"]["main.D1.lo"]["mirrors"] == ["blend", "boot", "replay", "thin"] and doc["quantities"]["main.n.plates"]["mirrors"] == []
    assert (tmp_path / "out" / "recompute.json").exists() and (tmp_path / "out" / "joined_main.csv").exists()
    # compare: identical -> exit 0; one planted difference -> exit 1 and every difference listed
    scorer = {"quantities": doc["quantities"]}
    mp = {k: ["quantities", k, "value"] for k in doc["quantities"]}
    assert M.compare(doc, scorer, mp)["exit_code"] == 0
    bad = json.loads(json.dumps(scorer))
    bad["quantities"]["main.D1.point"]["value"] *= 1.0000001
    bad["quantities"]["main.n.plates"]["value"] += 1
    bad["quantities"]["test.ship.decision"]["value"] = "C1"
    rep = M.compare(doc, bad, mp)
    assert rep["exit_code"] == 1 and rep["counts"]["different"] == 3
    cls = {r["name"]: r.get("class") for r in rep["rows"] if r["status"] == "different"}
    assert cls == {"main.D1.point": "deviation_candidate", "main.n.plates": "scorer_bug_candidate", "test.ship.decision": "deviation_candidate"}   # a mirror carries the difference


def test_program_imports_no_scorer_and_hashes_are_the_frozen_ones():
    src = (REPO / "pipeline/tools/c2_recompute.py").read_text()
    mods = set(re.findall(r"^\s*(?:from|import)\s+([\w\.]+)", src, re.M))
    assert not [m for m in mods if m.split(".")[0] in ("eval", "foodscan", "synth_learn")], mods
    assert M.sha256_file(REPO / "results/fullplates/thin/prior_table.csv") == M.PRIOR_TABLE_SHA256
    assert M.sha256_file(REPO / "pipeline/eval/fullplates_thin.py") == M.THIN_MODULE_SHA256


# ------------------------------------------------------------------------------------------------------------------------------------ ANCHORS on the development rows
RES = REPO / "results"
DEV_OK = all((REPO / p).exists() for p in ("results/confirm/main/rows_items.csv", "results/fullplates/stage2/tv_rows_s1_main.csv", "results/bench_best_arm/headline.csv"))
pytestmark_dev = pytest.mark.skipif(not DEV_OK, reason="development rows not present")


@pytest.fixture(scope="module")
def dev(tmp_path_factory):
    out = tmp_path_factory.mktemp("dev")
    spec = {"prior_table": str(RES / "fullplates/thin/prior_table.csv"),
            "roots": {"main": {"rows_items": str(RES / "confirm/main/rows_items.csv"), "rows_scenes": str(RES / "confirm/main/rows_scenes.csv"), "summary": str(RES / "confirm/main/summary.json"),
                               "replay_rows": str(RES / "fullplates/stage2/tv_rows_s1_main.csv"), "replay_root_tag": "s1_main"}}}
    (out / "roots.json").write_text(json.dumps(spec))
    doc = M.compute(out / "roots.json", out, B=M.B_DEFAULT, B_family=M.B_DEFAULT)
    items_all, scenes_all = pd.read_csv(RES / "confirm/main/rows_items.csv"), pd.read_csv(RES / "confirm/main/rows_scenes.csv")
    members, known = M.load_s2_class(RES / "fullplates/thin/prior_table.csv")
    R = M.build_root(items_all, scenes_all, pd.read_csv(RES / "fullplates/stage2/tv_rows_s1_main.csv"), members, known, None)
    return {"q": {k: v["value"] for k, v in doc["quantities"].items()}, "R": R, "items_all": items_all, "members": members}


BENCH = {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "T2C1": "T2_C1", "T2C2": "T2_C2", "T2R0": "T2_R0"}


@pytestmark_dev
def test_anchor_stage1_and_changed_items(dev):
    q = dev["q"]
    assert q["main.s1.verdict"] == "PASSED" and q["main.s1.failed_plates"] == 0 and q["main.s1.fallback_items"] == 0 and q["main.s1.median_r0_absdiff"] == 0.0
    assert q["main.s1.a1_rows"] == 11 and q["main.s1.names_outside_table"] == [] and q["main.n.name_mismatch_items"] == 0
    cells, hold = pd.read_csv(RES / "fullplates/thin/cells4.csv"), pd.read_csv(RES / "fullplates/thin/hold4_cells.csv")
    sel = lambda d: d[(d["arm"] == "T2_C1") & (d["cell"] == "K/ip")].iloc[0]   # noqa: E731
    assert q["main.changed.n_items"] == int(sel(cells)["n_affected"]) + int(sel(hold)["n_affected"]) == 54
    assert q["main.flag5.T2C1.n_worse"] == int(sel(cells)["n_worse10"]) + int(sel(hold)["n_worse10"])
    head = pd.read_csv(RES / "bench_best_arm/headline.csv")
    assert int(head[(head["population"] == "P1_ip_all") & (head["arm"] == "T2_C1")].iloc[0]["affected_by_cap"]) == q["main.changed.n_items"]


@pytestmark_dev
def test_anchor_bench_headline_paired_plates(dev):
    q = dev["q"]
    head = pd.read_csv(RES / "bench_best_arm/headline.csv")
    head = head[(head["population"] == "P1_ip_all") & (head["part"] == "all")].set_index("arm")
    plates = pd.read_csv(RES / "bench_best_arm/plates.csv")
    plates = plates[plates["population"] == "P1_ip_all"].set_index("arm")
    n = 0
    for mine, theirs in BENCH.items():
        if theirs not in head.index:
            continue
        h = head.loc[theirs]
        for name, val in ((f"main.abs.{mine}.median_ape.point", h["median"]), (f"main.abs.{mine}.median_ape.lo", h["lo"]), (f"main.abs.{mine}.median_ape.hi", h["hi"]),
                          (f"main.abs.{mine}.mean_ape_cap100", h["mean_cap100"]), (f"main.abs.{mine}.p90", h["p90"]), (f"main.abs.{mine}.signed_found.point", h["signed_median_found"]),
                          (f"main.abs.{mine}.le10", h["le10"]), (f"main.abs.{mine}.le20", h["le20"]), (f"main.abs.{mine}.missed_share", h["missed"] / h["items"])):
            close(q[name], val, 1e-11)
            n += 1
        if theirs in plates.index:
            p = plates.loc[theirs]
            for name, val in ((f"main.abs.{mine}.plate_median.point", p["plate_median"]), (f"main.abs.{mine}.plate_median.lo", p["plate_lo"]), (f"main.abs.{mine}.plate_median.hi", p["plate_hi"]),
                              (f"main.abs.{mine}.plate_mean", p["plate_mean"]), (f"main.abs.{mine}.plate_p90", p["plate_p90"])):
                close(q[name], val, 1e-11)
                n += 1
    assert n >= 30 and {"R0", "C1", "T2_C1"} <= set(head.index)
    pr = pd.read_csv(RES / "bench_best_arm/paired.csv")
    pr = pr[pr["population"] == "P1_ip_all"].set_index("comparison")
    k = 0
    for D, comp in (("D1", "T2_C1_vs_R0"), ("D2", "C1_vs_R0"), ("D3", "C2_vs_R0")):
        if comp in pr.index:
            for f, col in (("point", "diff"), ("lo", "lo"), ("hi", "hi"), ("p", "p")):
                close(q[f"main.{D}.{f}"], pr.loc[comp, col], 1e-11)
                k += 1
    assert k >= 8


@pytestmark_dev
def test_anchor_family_medians(dev):
    fam = pd.read_csv(RES / "bench_best_arm/families.csv")
    fam = fam[fam["population"] == "P1_ip_all"].set_index("family")
    it = dev["R"]["items"]
    got = it.groupby("family")[[f"err_{a}" for a in M.ARMS]].median()
    checked = 0
    for mine, theirs in BENCH.items():
        if f"median_{theirs}" in fam.columns:
            for f in fam.index:
                close(got.loc[f, f"err_{mine}"], fam.loc[f, f"median_{theirs}"], 1e-11)
                checked += 1
    assert checked >= 27 * 3
    assert int(fam["affected_by_cap"].sum()) == int(it["changed"].sum())


@pytestmark_dev
def test_anchor_first_test_published_summary(dev):
    s = json.load(open(RES / "confirm/main/summary.json"))
    q, ia = dev["q"], dev["items_all"]
    n = 0
    for arm, o in s["absolute"].items():
        for kx, pub in (("median_ape", o["median_ape"]), ("signed_found", o["median_signed_found"])):
            for i, f in enumerate(("point", "lo", "hi")):
                close(q[f"main.abs.{arm}.{kx}.{f}"], pub[i], 1e-12)
                n += 1
        close(q[f"main.abs.{arm}.missed_share"], o["missed_share_items"], 1e-12)
        close(q[f"main.abs.{arm}.le10"], o["share_ape_le_10"], 1e-12)
        close(q[f"main.abs.{arm}.mean_ape_cap100"], o["mean_ape_cap100"], 1e-12)
        close(q[f"main.abs.{arm}.p90"], o["p90_ape"], 1e-12)
        n += 4
    assert n >= 9 * 10
    key = lambda arm: ia[ia["arm"] == arm].assign(g=lambda d: d["gid"].astype(int)).sort_values(["scene", "g"])   # noqa: E731
    f1, base = key("FROZEN1"), key("BASE")
    h1 = s["hypotheses"]["H1"]
    r = M.boot_paired(f1["ape"], base["ape"], f1["scene"], B=s["B"])
    for f, v in (("point", h1["point"]), ("lo", h1["lo"]), ("hi", h1["hi"])):
        close(r[f], v, 1e-12)
    rf = M.boot_paired(f1["ape"], base["ape"], f1["family"].astype(str), B=s["B"])
    close(rf["lo"], h1["family_clustered"]["lo"], 1e-12)
    close(rf["hi"], h1["family_clustered"]["hi"], 1e-12)
    assert rf["n_scenes"] == 27


@pytestmark_dev
def test_anchor_thin_module_and_blend():
    sys.path.insert(0, str(REPO / "pipeline"))
    TH = pytest.importorskip("eval.fullplates_thin")
    TP = pytest.importorskip("eval.thinprior")
    VB = pytest.importorskip("eval.voldial_r2a")
    prior = TH.Prior(TP.load_table(str(RES / "fullplates/thin/prior_table.csv")))
    members, _ = M.load_s2_class(RES / "fullplates/thin/prior_table.csv")
    assert prior.names_in("S2") == sorted(members) == sorted(M.S2_NAMES)
    for nm, (t, H, L) in members.items():
        for mine, theirs in zip((t, H, L), prior.members["S2"][nm]):
            close(mine, theirs, 1e-12)
    tv = pd.read_csv(RES / "fullplates/stage2/tv_rows_s1_main.csv")
    names = [M.norm_name(x) for x in tv["item_name"]]
    cls, t, H, L = prior.lookup(names, "S2")
    c2, t2_, H2, L2 = M.lookup(names, members)
    assert (cls == c2).all()
    vs, area, hgt = tv["v_stock"].to_numpy(float), tv["footprint_cm2"].to_numpy(float), tv["height_med_mm"].to_numpy(float)
    ref, aff = TH.thin_arm(vs, area, hgt, cls, t, H, L)
    mine, ch = M.t2_cap(vs, area, hgt, c2, t2_, H2, L2)
    assert np.array_equal(ref, mine) and np.array_equal(aff, ch)
    vp = pd.to_numeric(tv["v_plane"], errors="coerce").fillna(tv["v_env"]).to_numpy(float)
    vc = tv["v_carve"].to_numpy(float)
    assert np.array_equal(VB.log_blend(vp, vc, 0.75), M.blend(vp, vc))


def test_world_main_not_tested(tmp_path):
    roots = _world(tmp_path, roots=("main",))
    tv = pd.read_csv(tmp_path / "main_tv.csv")
    tv["v_stock"] *= 1.1                                  # the replay disagrees with the published volumes on every plate
    tv.to_csv(tmp_path / "main_tv.csv", index=False)
    doc = M.compute(roots, tmp_path / "out", B=200, B_family=200)
    q = {k: v["value"] for k, v in doc["quantities"].items()}
    assert q["main.s1.verdict"] == "NOT TESTED" and q["main.s1.failed_plates"] == 30 and q["main.s1.fallback_reasons"]["plate_total"] == 60
    assert q["test.H1.label"] == "NOT TESTED" and q["test.H1F.label"] == "NOT TESTED" and all(q[f"test.{h}.label"] == "NOT TESTED" for h in M.HA_NAMES)
    assert q["test.ship.decision"] == "not decided" and "main.D1.point" not in q
    assert "main.abs.FROZEN1.median_ape.point" in q       # the chain arms are still reported


def test_names_template_and_cli(tmp_path):
    M.compute(_world(tmp_path), tmp_path / "out", B=200, B_family=200)
    tpl = tmp_path / "template.json"
    assert M.main(["names", "--recompute", str(tmp_path / "out/recompute.json"), "--template", str(tpl)]) == 0
    tp = json.loads(tpl.read_text())
    assert "main.D1.lo" in tp and all(v is None for v in tp.values())
    rep = M.compare(json.loads((tmp_path / "out/recompute.json").read_text()), {}, tp)         # an unfilled template maps nothing: everything is unmapped, nothing differs
    assert rep["counts"]["unmapped"] == len(tp) and rep["exit_code"] == 0


@pytestmark_dev
def test_anchor_item_level_changed_items(dev):
    """The two changed items of the HOLD families (hold4_affected.csv, T2_C1 on K/ip) match item by item; the other 52 reproduce the committed FIT numbers of cells4.csv."""
    ha = pd.read_csv(RES / "fullplates/thin/hold4_affected.csv")
    ha = ha[(ha["arm"] == "T2_C1") & (ha["cell"] == "K/ip")]
    it = dev["R"]["items"]
    chg = it[it["changed"]]
    assert len(ha) == 2 and len(chg) == 54
    drop = []
    for _, r in ha.iterrows():
        m = chg[(chg["scene"] == r["scene"]) & (np.abs(chg["V_g"] - r["vt"]) <= 1e-9 * abs(r["vt"]))]
        assert len(m) == 1
        close(m["err_C1"].iloc[0], r["ape_x"], 1e-9)
        close(m["err_T2C1"].iloc[0], r["ape_t"], 1e-9)
        drop.append(m.index[0])
    fit = chg.drop(index=drop)
    cells = pd.read_csv(RES / "fullplates/thin/cells4.csv")
    c = cells[(cells["arm"] == "T2_C1") & (cells["cell"] == "K/ip")].iloc[0]
    assert len(fit) == int(c["n_affected"]) == 52
    close(float(np.median(fit["err_C1"])), c["aff_med_x"], 1e-9)
    close(float(np.median(fit["err_T2C1"])), c["aff_med_t"], 1e-9)
    close(float(np.median(fit["err_T2C1"]) - np.median(fit["err_C1"])), c["aff_diff"], 1e-9)


def test_cli_compare_exit_codes(tmp_path):
    doc = M.compute(_world(tmp_path), tmp_path / "out", B=200, B_family=200)
    mp = {k: ["quantities", k, "value"] for k in doc["quantities"]}
    (tmp_path / "map.json").write_text(json.dumps(mp))
    (tmp_path / "scorer.json").write_text(json.dumps({"quantities": doc["quantities"]}))
    args = ["compare", "--recompute", str(tmp_path / "out/recompute.json"), "--scorer", str(tmp_path / "scorer.json"), "--mapping", str(tmp_path / "map.json"),
            "--report", str(tmp_path / "rep.json")]
    assert M.main(args) == 0
    bad = {"quantities": json.loads(json.dumps(doc["quantities"]))}
    bad["quantities"]["test.H1.label"]["value"] = "INCONCLUSIVE"
    bad["quantities"]["main.D1.n"]["value"] += 1
    (tmp_path / "scorer.json").write_text(json.dumps(bad))
    assert M.main(args) == 1
    rep = json.loads((tmp_path / "rep.json").read_text())
    assert rep["counts"]["different"] == 2 and rep["counts"]["equal"] == len(mp) - 2          # every quantity is compared, the run does not stop at the first difference
