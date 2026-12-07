"""Tests of the M2 part of pipeline/tools/c2_recompute.py (text: CONFIRM2_PREREG_V5.md): the row verdict of 2.2 (R1, R2 decided), the consensus rows, the replication rows R1 to R5,
the strata and sensitivity rows, S9, S14, S16, `compare-rows`.  Three kinds of test, as for M1: CHECKS (hand-derived expectations on synthetic rows), MUTANTS (deliberate defects, each
planted in turn; every one must make at least one CHECK fail) and ANCHORS (development rows against committed development numbers: the consensus result of the validation plates
`results/valrep/consensus/consensus.json`, the first test's `results/confirm/main/summary.json`).  The arm scorer of the second test is neither imported nor read by any of this.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("c2_recompute_m2", Path(os.environ.get("C2_RECOMPUTE_UNDER_TEST") or REPO / "pipeline/tools/c2_recompute.py"))
M = importlib.util.module_from_spec(_spec)
sys.modules["c2_recompute_m2"] = M
_spec.loader.exec_module(M)

MEMBERS = {"tortilla chips": (2.0, 10.0, 50.0)}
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
    return dict(arm="FROZEN1", gid=gid, family=family, V_g=vg, found=int(found), row_item=(row_item if found else np.nan), V_hat=vh, pred_name=name,
                ape=100.0 * abs(vh / vg - 1.0) if found else 100.0, signed=100.0 * (vh / vg - 1.0) if found else -100.0)


def fixture(plates):
    items, scenes, tvs = [], [], []
    for P in plates:
        s = P["scene"]
        items += [dict(r, scene=s) for r in P["scored"]]
        vg = sum(r["V_g"] for r in P["scored"])
        rows = [dict(r, scene=s) for r in P.get("kept", [])]
        tot = sum(r["v_stock"] for r in rows)
        sgn = 100.0 * (tot / vg - 1.0) if vg else 0.0
        scenes.append(dict(arm="FROZEN1", scene=s, status="ok", n_items=len(rows), tot_v_ape=abs(sgn), tot_v_sgn=sgn, n_scored=len(P["scored"])))
        tvs += rows
    return pd.DataFrame(items), pd.DataFrame(scenes), pd.DataFrame(tvs)


def build(plates):
    it, sc, tv = fixture(plates)
    return M.build_root(it, sc, tv, MEMBERS, KNOWN, None)


def close(a, b, rel=1e-9):
    assert M.rel_close(a, b, rel), f"{a} != {b}"


def qv(Q):
    return {k: v["value"] for k, v in Q.q.items()}


NAN = float("nan")


# ------------------------------------------------------------------------------------------------------------------------------------ CHECKS
def _capture_root(vh, extra):
    """One capture of scene s0: three scored items (V_g 10 each, matched volumes `vh`, None = missed) and one kept item that is no row (volume `extra`); every arm has the same volume."""
    sc, kp = [], []
    for g, v in enumerate(vh, start=1):
        if v is None:
            sc.append(scored(g, 10.0))
        else:
            sc.append(scored(g, 10.0, g, v))
            kp.append(kept(g, vs=v, vc=v, vp=v))
    kp.append(kept(9, vs=extra, vc=extra, vp=extra))
    return build([dict(scene="s0", scored=sc, kept=kp)])


def _three_captures():
    return [_capture_root([16.0, 12.0, 15.0], 4.0), _capture_root([13.0, None, None], 6.0), _capture_root([10.0, 8.0, None], 5.0)]


def check_consensus_hand():
    """2.2 Three captures.  Volumes: item 1 (16, 13, 10) -> 13; item 2 (12, 0, 8) -> 8, found in 2 of 3; item 3 (15, 0, 0) -> 0, found in 1 of 3: not found, error 100.
    Plate totals (47, 19, 23) -> 23 against V_g total 30."""
    ci, cp, unj = M.consensus_items(_three_captures())
    assert unj == {"items": [0, 0, 0], "plates": [0, 0, 0]} and list(ci["gid"]) == [1, 2, 3]
    assert list(ci["found_cons"]) == [True, True, False] and list(ci["found_all"]) == [True, False, False]
    for a in M.ARMS:
        for got, want in zip(ci["vol_" + a], [13.0, 8.0, 0.0]):
            close(got, want)
        for got, want in zip(ci["err_" + a], [30.0, 20.0, 100.0]):
            close(got, want)
        for got, want in zip(ci["err1_" + a], [60.0, 20.0, 50.0]):
            close(got, want)
        close(cp["tot_vol_" + a][0], 23.0)
        close(cp["tot_err_" + a][0], 100.0 * abs(23.0 / 30.0 - 1.0))
        close(cp["tot_err1_" + a][0], 100.0 * abs(47.0 / 30.0 - 1.0))
    Q = M.Quantities()
    S = M.consensus_statistics(Q, _three_captures(), 50, True)
    q = qv(Q)
    close(q["test.cons.D9.point"], 30.0 - 50.0)                       # median(30, 20, 100) - median(60, 20, 50)
    close(q["test.cons.D6.point"], -20.0)
    close(q["test.cons.D6t.R0.point"], 100.0 * (abs(23.0 / 30.0 - 1.0) - abs(47.0 / 30.0 - 1.0)))
    close(q["test.cons.D6t.T2C1.point"], q["test.cons.D6t.R0.point"])
    assert q["test.cons.n.items"] == 3 and q["test.cons.n.found_consensus"] == 2 and q["test.cons.n.found_all"] == 1 and q["test.cons.n.plates"] == 1
    assert q["test.cons.S12b.D9.n"] == 1
    close(q["test.cons.S12b.D9.point"], 30.0 - 60.0)                  # only item 1 is found in all three captures
    for c, w in ((1, 50.0), (2, 100.0), (3, 20.0)):
        close(q[f"test.cons.S12.R0.cap{c}.median_ape.point"], w)
    close(q["test.cons.S12.R0.c12.point"], 100.0 - 50.0)              # the mean of captures 1 and 2: item 1 14.5 (45), items 2 and 3 not found in both (100)
    close(q["test.cons.S12.R0.c13.point"], 30.0 - 50.0)               # items 13 (30), 10 (0, found in both), 100
    close(q["test.cons.S12.R0.c123.point"], q["test.cons.D9.point"])
    close(q["test.cons.S12.R0.spread.sd_pct_median"], 100.0 * math.sqrt(112.0 / 3.0) / 10.0)    # sd of (12, 0, 8) with ddof 1, as percent of V_g
    close(q["test.cons.S12.R0.spread.sd_ml_median"], math.sqrt(112.0 / 3.0))
    close(q["test.cons.S12.R0.spread.range_pct_median"], 100.0 * 12.0 / 10.0)
    assert S["D6"]["n"] == 3 and "T2C1" in S["D6t"]
    Q2 = M.Quantities()
    S2 = M.consensus_statistics(Q2, _three_captures(), 50, False)     # a root NOT TESTED at stage 1: only R0, the published volume
    assert "test.cons.D9.point" in Q2.q and "test.cons.D6.point" not in Q2.q and "test.cons.abs.C1.median_ape.point" not in Q2.q and "D6" not in S2


def check_replication_words():
    """7.2: SE = half-width / 1.96, SE_diff = sqrt(SE1^2 + SE2^2), the difference this minus first with d +- 1.96 SE_diff."""
    V = M.replication_verdict
    e1 = (-5.0, -7.0, -3.0)      # SE 1.0204
    r = V("SUPPORTED", "SUPPORTED", (-4.0, -6.0, -2.0), e1)
    assert r["verdict"] == "REPLICATED" and r["same"] == "SAME LABEL"
    close(r["diff"], 1.0)
    close(r["se_diff"], math.sqrt(2.0) * 2.0 / 1.96)
    close(r["lo"], 1.0 - 1.96 * r["se_diff"])
    assert V("SUPPORTED", "SUPPORTED", (-1.5, -3.5, 0.5), e1)["verdict"] == "SAME LABEL, ESTIMATES DIFFER"        # d = 3.5 lies outside 2.83, inside 4.0 (a summed SE) and 5.7 (a full width)
    assert V("NOT SHOWN", "SUPPORTED", (-4.5, -6.5, -2.5), e1)["verdict"] == "LABELS DIFFER, ESTIMATES CONSISTENT"
    assert V("NOT SHOWN", "SUPPORTED", (4.0, 2.0, 6.0), e1)["verdict"] == "NOT REPLICATED" and V("NOT SHOWN", "SUPPORTED", (4.0, 2.0, 6.0), e1)["same"] == "DIFFERENT LABEL"
    assert V("SUPPORTED", "SUPPORTED", (4.0, 2.0, 6.0), e1)["verdict"] == "SAME LABEL, ESTIMATES DIFFER"
    close(M.se_from_interval(-7.0, -3.0), 2.0 / 1.96)
    close(M.se_diff(3.0, 4.0), 5.0)


def check_replication_labels():
    P = M.label_ha_pos
    assert P(0.2, 0.04) == "SUPPORTED" and P(0.2, 0.05) == "NOT SHOWN" and P(-0.2, 0.01) == "REVERSED" and P(0.0, 0.01) == "NOT SHOWN" and P(0.2, 0.5) == "NOT SHOWN"
    L = M.label_r4
    assert L("SUPPORTED", -0.1, -0.02) == "SUPPORTED WITH CAVEAT (exact reverses)" and L("SUPPORTED", -0.1, 0.02) == "SUPPORTED" and L("SUPPORTED", 0.1, 0.2) == "SUPPORTED"
    assert L("NOT SHOWN", -0.1, -0.02) == "NOT SHOWN"
    assert M.label_ha(-1.0, 0.04) == "SUPPORTED" and M.label_ha(1.0, 0.04) == "REVERSED"


def _chain_frames():
    """Six scenes of two scored items each; every resample holds the same items, so lo = hi = point.  ape: FROZEN1 20, BASE 40, GTM_T2 10, GTM_T0 30; price: BASE 0, SEG 1,
    FROZEN1 1, NAM8 (1, 0); exact: FROZEN1 0, NAM8 1; kcal ape FROZEN1 30, BASE 50 (BASE of scene s5 outside the kcal population)."""
    spec = {"BASE": (40.0, [0, 0], [0, 0]), "FROZEN1": (20.0, [1, 1], [0, 0]), "GTM_T0": (30.0, [0, 0], [0, 0]), "GTM_T2": (10.0, [0, 0], [0, 0]), "SEG": (30.0, [1, 1], [0, 0]),
            "NAM8": (30.0, [1, 0], [1, 1])}
    items, scenes = [], []
    for arm, (ape, price, exact) in spec.items():
        for s in range(6):
            for g in (1, 2):
                items.append(dict(arm=arm, scene=f"s{s}", gid=g, ape=ape, price=price[g - 1], exact=exact[g - 1]))
        for s in range(6):
            scenes.append(dict(arm=arm, scene=f"s{s}", kcal_pop=not (arm == "BASE" and s == 5), tot_k_ape={"FROZEN1": 30.0, "BASE": 50.0}.get(arm, 0.0)))
    return pd.DataFrame(items), pd.DataFrame(scenes)


def check_replication_contrasts_hand():
    it, sc = _chain_frames()
    c = M.replication_contrasts(it, sc, 1000)
    for r, (pt, n) in {"R1": (-20.0, 12), "R2": (-20.0, 12), "R3": (1.0, 12), "R4": (0.5, 12), "R4x": (-1.0, 12), "R5": (-20.0, 5)}.items():
        close(c[r]["point"], pt)
        assert c[r]["lo"] == c[r]["hi"] == c[r]["point"] and c[r]["n"] == n, r
    assert c["R5"]["n_scenes"] == 5 and c["R1"]["n_scenes"] == 6
    close(c["R2"]["p"], 2.0 / 1001.0)
    first = {"R1": dict(label="SUPPORTED", point=-19.0, lo=-21.0, hi=-17.0), "R2": dict(label="SUPPORTED", point=-20.0, lo=-22.0, hi=-18.0),
             "R3": dict(label="SUPPORTED", point=0.9, lo=0.7, hi=1.1), "R4": dict(label="SUPPORTED", point=0.5, lo=0.4, hi=0.6), "R5": dict(label="NOT SHOWN", point=-20.0, lo=-40.0, hi=5.0)}
    Q = M.Quantities()
    lab = M.replication_rows(Q, c, first)
    q = qv(Q)
    assert lab == {"R1": "SUPPORTED", "R2": "SUPPORTED", "R3": "SUPPORTED", "R4": "SUPPORTED WITH CAVEAT (exact reverses)", "R5": "SUPPORTED"}
    close(q["test.R3.p_adj"], 4 * 2.0 / 1001.0)                       # Holm among the four p-values of R2 to R5; R1 stays unadjusted
    assert "test.R1.p_adj" not in q and q["test.R5.holm_rank"] == 4
    assert [q[f"test.R{i}.verdict"] for i in (1, 2, 3)] == ["REPLICATED"] * 3
    assert q["test.R4.same_label"] == "DIFFERENT LABEL" and q["test.R4.verdict"] == "LABELS DIFFER, ESTIMATES CONSISTENT"      # the caveat label is not the first test's SUPPORTED
    assert q["test.R5.same_label"] == "DIFFERENT LABEL" and q["test.R5.first_label"] == "NOT SHOWN" and q["test.R5.verdict"] == "LABELS DIFFER, ESTIMATES CONSISTENT"
    close(q["test.R1.diff"], -1.0)
    assert q["test.R4.exact_point"] == -1.0


def check_boot_mean_unpaired_naive():
    rng = np.random.default_rng(5)
    lab = np.array(list("aaabbbbcccdd") * 3)
    a, b = rng.normal(size=36), rng.normal(size=36)
    r, n = M.boot_paired(a, b, lab, B=300, stat="mean"), M.naive_boot2(a, b, lab, 300, stat=np.mean)
    for x, y in zip((r["point"], r["lo"], r["hi"], r["p"]), n[:4]):
        close(x, y, 1e-12)
    assert r["B_eff"] == n[4]
    r, n = M.boot_paired(a, b, lab, B=200, stat="mean", mask=(lab == "c"), seed=7), M.naive_boot2(a, b, lab, 200, mask=(lab == "c"), stat=np.mean, seed=7)
    close(r["lo"], n[1], 1e-12)
    lab12 = np.repeat(np.arange(12).astype(str), 3)
    r = M.boot_paired(a, b, lab12, B=100, seed=3)
    n = M.naive_boot2(a, b, lab12, 100, seed=3)
    assert (r["point"], r["lo"], r["hi"], r["p"]) == n[:4]               # the seed argument reaches the generator
    r4 = M.boot_paired(a, b, lab12, B=100, seed=4)
    assert (r4["lo"], r4["hi"], r4["p"]) != (r["lo"], r["hi"], r["p"])
    la, lb = np.array(list("aabbbccd")), np.array(list("xxyzzzw"))
    va, vb = rng.normal(size=8), rng.normal(size=7)
    u, nu = M.boot_unpaired(va, la, vb, lb, B=400), M.naive_boot_unpaired(va, la, vb, lb, 400)
    assert (u["point"], u["lo"], u["hi"], u["p"]) == nu and u["scenes_a"] == 4 and u["scenes_b"] == 4 and u["n_a"] == 8 and u["n_b"] == 7
    close(u["point"], np.median(va) - np.median(vb))


def _strata_world():
    vgs = [9.99, 10.0, 19.99, 20.0, 79.99, 80.0, 5.0, 30.0]
    P = []
    for k, vg in enumerate(vgs):
        fam = "FA" if k < 4 else "FB"
        sc = [scored(1, vg, 1, vg * 1.5, family=fam)]
        if k == 7:
            sc.append(scored(2, 12.0, family=fam))                       # a missed item in the last plate
        P.append(dict(scene=f"s{k}", scored=sc, kept=[kept(1, vs=vg * 1.5, vp=vg * 1.4, vc=vg * 1.3, gate="carve" if k < 2 else "plane", identity_pass=(k != 3))]))
    return build(P)


def check_strata():
    """S5 (bands, lower end included), S4 (a given list), S7 (the plate's gate path, found or missed items), S8 (plates with a missed item), S13 (without the plates on the fallback)."""
    R = _strata_world()
    Q = M.Quantities()
    M.sensitivity_rows(Q, "t", R, 50, ["FB"])
    q = qv(Q)
    assert [q[f"t.S5.{b}.D1.n"] for b in ("lt10", "10_20", "20_80", "ge80")] == [2, 3, 3, 1]
    assert q["t.S4.hold.D1.n"] == 5 and q["t.S4.other.D1.n"] == 4
    assert q["t.S7.carve.D1.n"] == 2 and q["t.S7.plane.D1.n"] == 7        # the missed item of plate 7 is in its plate's stratum
    assert q["t.S8.plates_with_missed.D1.n"] == 2 and q["t.S8.plates_without_missed.D1.n"] == 7
    assert q["t.S13.n_plates_removed"] == 1 and q["t.S13.D1.n"] == 8 and q["t.S13.D5.n"] == 7        # plate s3 failed its identity flag
    close(q["t.S8.extras_per_plate"], 0.0)
    assert q["t.S5.ge80.D1.n_scenes"] == 1
    Q2 = M.Quantities()
    M.sensitivity_rows(Q2, "t", R, 50)
    assert not [k for k in Q2.q if ".S4." in k]                            # S4 only with the list of HOLD families
    assert M.in_band(np.array([9.99, 10.0, 20.0, 80.0]), 10.0, 20.0).tolist() == [False, True, False, False]


def check_compare_rows():
    mine = pd.DataFrame({"scene": ["a", "a", "b", "c"], "gid": [1, 2, 1, 1], "vol_R0": [10.0, 20.0, 30.0, 40.0], "vol_C1": [1.0, 2.0, 3.0, 4.0],
                         "fb": [False, False, True, False], "changed": [False, True, False, False], "extra": [1, 2, 3, 4]})
    theirs = pd.DataFrame({"sc": ["a", "a", "b", "d"], "g": [1, 2, 1, 9], "v0": [10.0, 20.0 * (1 + 1e-7), 30.0, 5.0], "v1": [1.0, 2.0, 3.0 * (1 + 1e-11), 5.0],
                           "fallback": [False, False, False, False], "chg": [False, False, False, False]})
    key = {"scene": "sc", "gid": "g"}
    cm = {"vol_R0": "v0", "vol_C1": "v1", "fb": "fallback", "changed": "chg", "extra": None}
    r = M.compare_rows(mine, theirs, key, cm)
    assert r["n_joined"] == 3 and r["n_only_mine"] == 1 and r["n_only_theirs"] == 1 and r["only_mine"] == [["c", "1"]] and r["only_theirs"] == [["d", "9"]]
    assert r["columns"]["vol_R0"]["n_different"] == 1 and r["columns"]["vol_C1"]["n_different"] == 0           # 1e-7 differs, 1e-11 does not (1e-9 relative)
    assert r["columns"]["fb"]["n_different"] == 1 and r["columns"]["changed"]["n_different"] == 1 and r["unmapped_columns"] == ["extra"]
    assert r["n_different_cells"] == 3 and r["exit_code"] == 1
    assert r["columns"]["vol_R0"]["mirrors"] == [] and r["columns"]["changed"]["mirrors"] == ["blend", "replay", "thin"] and r["columns"]["vol_C1"]["mirrors"] == ["blend", "replay"]
    ok = M.compare_rows(mine.iloc[:3], theirs.iloc[:3].assign(v0=mine["vol_R0"][:3].to_numpy(), v1=mine["vol_C1"][:3].to_numpy(), fallback=mine["fb"][:3].to_numpy(),
                                                              chg=mine["changed"][:3].to_numpy()), key, cm)
    assert ok["exit_code"] == 0 and ok["n_different_cells"] == 0


def _bases(main_ape, s9_ape, rep3_vhat):
    def rows(scenes, ape, vhat):
        return pd.DataFrame([dict(arm="BASE", scene=s, gid=1, ape=a, V_hat=v) for s, a, v in zip(scenes, ape, vhat)])
    return {"main": (rows(["a", "b", "c", "d"], main_ape, [50.0, 60.0, 70.0, 80.0]), None), "s9": (rows(["x", "y"], s9_ape, [1.0, 2.0]), None),
            "rep2": (rows(["a", "b", "c", "d"], main_ape, [50.0, 60.0, 70.0, 80.0]), None), "rep3": (rows(["a", "b", "c", "d"], main_ape, rep3_vhat), None)}


def check_s9_s14():
    ch = _bases([10.0, 20.0, 30.0, 40.0], [50.0, 70.0], [50.0, 60.0, 70.0, 100.0])
    Q = M.Quantities()
    M.s9_check(Q, ch, 300)
    q = qv(Q)
    pt, lo, hi, p = M.naive_boot_unpaired(np.array([10.0, 20.0, 30.0, 40.0]), np.array(list("abcd")), np.array([50.0, 70.0]), np.array(list("xy")), 300)
    close(q["test.S9.point"], 35.0 + 0.0 * pt)                           # median(s9) - median(main) = 60 - 25
    assert q["test.S9.point"] > 0 and q["test.S9.lo"] == -hi and q["test.S9.hi"] == -lo and q["test.S9.p"] == p      # main's scenes are drawn first, the difference is s9 minus main
    assert q["test.S9.n_main"] == 4 and q["test.S9.n_s9"] == 2 and q["test.S9.scenes_s9"] == 2
    Q = M.Quantities()
    ch["rep3"][0].loc[3, "ape"] = 10.0
    M.s14_rows(Q, ch, 200)
    q = qv(Q)
    assert q["test.S14.main_rep2.point"] == 0.0 and q["test.S14.main_rep2.n_volume_differs"] == 0 and q["test.S14.main_rep2.max_rel_volume_diff"] == 0.0
    assert q["test.S14.main_rep3.n_volume_differs"] == 1 and q["test.S14.rep2_rep3.n_volume_differs"] == 1
    close(q["test.S14.main_rep3.max_rel_volume_diff"], 20.0 / 100.0)     # |80 - 100| / max
    close(q["test.S14.main_rep3.point"], 15.0 - 25.0)                    # median of (10, 20, 30, 10) = 15 against median of (10, 20, 30, 40) = 25
    assert q["test.S14.main_rep3.n"] == 4 and q["test.S14.main_rep3.n_unjoined"] == 0


def check_limits_and_disagreement():
    L = M.limits_of
    assert L("main.s1.failed_plates") == {"r0_non_row_items"} and L("main.s1.a1_rows") == set() and L("main.D1.point") == set() and L("main.n.plates") == set()
    assert L("main.D5.lo") == L("main.F4.C1.point") == L("test.cons.D6t.R0.point") == L("test.ship.decision") == L("main.S13.D1.n") == {"r0_non_row_items"}
    assert L("main.abs.T2C1.plate_median.lo") == {"r0_non_row_items"} and L("main.abs.BASE.plate_median.lo") == set() and L("main.abs.T2C1.median_ape.lo") == set()
    D = M.intervals_disagree
    assert [D(-1.0, -1.0), D(-1.0, 0.5), D(0.5, -1.0), D(0.5, 0.5), D(0.0, -1.0), D(-1e-9, 0.0)] == [False, True, True, False, True, True]


def check_cv_fallback_and_c1():
    """2.2: C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(CV)); CV = the forced carve or, where it could not be computed (`carve_available` false or `v_carve` not finite), the plane volume."""
    rows = [kept(1, vp=16.0, vc=1.0), kept(2, vp=16.0, vc=NAN), kept(3, vp=16.0, vc=1.0, carve_available=False), kept(4, vp=0.5, vc=16.0)]
    k = M.prepare_replay(pd.DataFrame([dict(r, scene="s") for r in rows]), MEMBERS)
    for got, want in zip(k["vol_CV"], [1.0, 16.0, 16.0, 16.0]):
        close(got, want)
    for got, want in zip(k["vol_C1"], [8.0, 16.0, 16.0, 2.0]):        # 16^0.75; the plane volume twice; F(0.5) = 1 mL: 16^0.25
        close(got, want)
    assert list(k["cv_fallback"]) == [False, True, True, False]


def check_chain_other_hand():
    """3.6 for the chain arms: names, calories, extras, crashes, run time (hand-derived on two scenes)."""
    it = pd.DataFrame([dict(arm="BASE", scene="a", gid=1, found=1, exact=1.0, price=1.0, signed=10.0, ape=10.0), dict(arm="BASE", scene="a", gid=2, found=1, exact=0.0, price=1.0, signed=-20.0, ape=20.0),
                       dict(arm="BASE", scene="b", gid=1, found=0, exact=0.0, price=0.0, signed=-100.0, ape=100.0)])
    sc = pd.DataFrame([dict(arm="BASE", scene="a", status="ok", extras=2, extra_vol_share=0.1, missed_share=0.0, runtime_s=100.0, kcal_pop=True, tot_k_ape=10.0, tot_k_sgn=-10.0),
                       dict(arm="BASE", scene="b", status="pipeline_failure", extras=0, extra_vol_share=0.3, missed_share=1.0, runtime_s=300.0, kcal_pop=False, tot_k_ape=99.0, tot_k_sgn=99.0)])
    Q = M.Quantities()
    M.put_chain_other(Q, "r", it, sc, 50)
    q = qv(Q)
    for nm, want in (("rnri_exact", 1 / 3), ("rnri_price", 2 / 3), ("name_acc_found_exact", 0.5), ("name_acc_found_price", 1.0), ("median_signed_all", -20.0), ("per_plate_kcal_ape", 10.0),
                     ("per_plate_kcal_signed", -10.0)):
        close(q[f"r.chain.BASE.{nm}.point"], want)
    for nm, want in (("extras_per_scene", 1.0), ("missed_share_scene_mean", 0.5), ("extra_volume_share_mean", 0.2), ("runtime_s_median", 200.0), ("crashed_scenes", 1)):
        close(q[f"r.chain.BASE.{nm}"], want)
    assert M.limits_of("r.chain.BASE.rnri_exact.lo") == set() and M.mirrors_of("r.chain.BASE.rnri_exact.lo", "interval_end") == {"boot"}


# ------------------------------------------------------------------------------------------------------------------------------------ the repair of 2026-12-07 (DECISIONS_12 items 1 to 4, text version 7)
def check_row_verdict_v7():
    """2.2 of version 7.  A plain row (it has a plane volume) passes iff its row status AND its cell status are ok and `identity_pass` is true (`cell_identity_ok` is not read).  A row without a
    plane volume passes only as the row of amendment A1: row status and cell status ok, `inputs_ok`, no conflict, `v_stock` finite and, on the plane path, `v_stock` = `v_env` to 1e-6 relative;
    a `v_carve` that is not finite does not fail the row, it is handled as in CV (CV := the plane volume, the item counted)."""
    inf = float("inf")
    a1 = dict(vp=NAN, venv=-0.5, vs=-0.5, vc=1.0, identity_pass=False, identity_ok=False, audit_ok=False, geom_equal=False, cell_identity_ok=False)
    cases = [("plain", dict(), True), ("plain identity_pass false", dict(identity_pass=False), False), ("plain, cell flag false", dict(cell_identity_ok=False), True),
             ("plain, row status crash", dict(row_status="crash"), False), ("plain, cell status partial", dict(cell_status="partial"), False),
             ("plain, geom_equal false", dict(geom_equal=False, inputs_ok=False), True), ("plain, carve not finite", dict(vc=NAN, carve_available=False), True),
             ("no plane volume, envelope above 0", dict(vp=NAN, venv=3.0), False), ("a1", a1, True), ("a1 row status", dict(a1, row_status="x"), False),
             ("a1 cell status", dict(a1, cell_status="partial"), False), ("a1 inputs", dict(a1, inputs_ok=False), False), ("a1 conflict", dict(a1, identity_conflict=True), False),
             ("a1 v_stock 2e-5 off", dict(a1, vs=-0.50001), False), ("a1 v_stock 2e-10 off", dict(a1, vs=-0.5000000001), True), ("a1 v_stock nan", dict(a1, vs=NAN), False),
             ("a1 v_stock infinite, carve path", dict(a1, gate="carve", vs=inf), False),
             ("a1 carve not finite, flag false", dict(a1, vc=NAN, carve_available=False), True), ("a1 carve nan, flag true", dict(a1, vc=NAN), True), ("a1 carve infinite", dict(a1, vc=inf), True),
             ("a1 carve path, v_stock not the envelope", dict(a1, gate="carve", vs=7.0), True)]
    tv = pd.DataFrame([dict(kept(1 + i, **kw), scene="s") for i, (_, kw, _) in enumerate(cases)])
    k = M.prepare_replay(tv, MEMBERS)
    got = [bool(x) for x in k["row_pass"]]
    assert got == [w for _, _, w in cases], [(c[0], g, c[2]) for c, g in zip(cases, got) if g != c[2]]
    assert list(k["a1"]) == [c[1].get("vp") is not None and c[1].get("venv", 18.0) <= 0 and math.isnan(c[1].get("vp", 1.0)) for c in cases]
    cvnf = [i for i, (_, kw, _) in enumerate(cases) if "vc" in kw and not math.isfinite(kw["vc"])]
    assert len(cvnf) == 4 and all(bool(k["cv_fallback"][i]) and M.rel_close(k["vol_CV"][i], k["v_plane"][i], 1e-12) for i in cvnf)     # CV := the plane volume, such items are counted


def _gate_world():
    """Five plates: s0 carve (one found, one missed item), s1 plane (one found, two missed), s2 plane (one found item and one found item without a replay row), s3 without any replay row
    (one missed item), s4 whose replay rows disagree about the gate path (one found, one missed)."""
    P = [dict(scene="s0", scored=[scored(1, 10.0, 1, 12.0), scored(2, 12.0)], kept=[kept(1, vs=12.0, vp=12.0, vc=11.0, gate="carve")]),
         dict(scene="s1", scored=[scored(1, 10.0, 1, 12.0), scored(2, 12.0), scored(3, 8.0)], kept=[kept(1, vs=12.0, vp=12.0, vc=11.0, gate="plane")]),
         dict(scene="s2", scored=[scored(1, 10.0, 1, 12.0), scored(2, 9.0, 2, 9.5)], kept=[kept(1, vs=12.0, vp=12.0, vc=11.0, gate="plane")]),
         dict(scene="s3", scored=[scored(1, 7.0)], kept=[]),
         dict(scene="s4", scored=[scored(1, 10.0, 1, 12.0), scored(2, 6.0)], kept=[kept(1, vs=12.0, vp=12.0, vc=11.0, gate="carve"), kept(2, vs=3.0, vp=3.0, vc=3.0, gate="plane")])]
    return build(P)


def check_gate_path_strata():
    """Row S7 (DECISIONS_12 item 1): the gate path is chosen once per plate, so every scored item of a plate, found or MISSED, belongs to its plate's stratum (the plate's path is read from the
    replay rows of its kept items); a plate without a replay row, or whose rows disagree, is in no stratum, and these items and plates are counted."""
    R = _gate_world()
    it = R["items"].set_index(["scene", "gid"])
    want = {("s0", 1): "carve", ("s0", 2): "carve", ("s1", 1): "plane", ("s1", 2): "plane", ("s1", 3): "plane", ("s2", 1): "plane", ("s2", 2): "plane", ("s3", 1): "", ("s4", 1): "disagree", ("s4", 2): "disagree"}   # no replay row: empty; rows that disagree: `disagree` (third repair)
    assert {kx: it.loc[kx, "gate"] for kx in want} == want
    assert R["gate_conflicts"] == ["s4"]
    Q = M.Quantities()
    M.sensitivity_rows(Q, "t", R, 50)
    q = qv(Q)
    assert q["t.S7.carve.D1.n"] == 2 and q["t.S7.plane.D1.n"] == 5 and q["t.S7.no_stratum"] == 3 and q["t.S7.n_plates_gate_conflict"] == 1
    assert q["t.S7.carve.D1.n"] + q["t.S7.plane.D1.n"] + q["t.S7.no_stratum"] == len(R["items"])


def check_pair_consensus_v7():
    """5, S12 (version 7 and the planner's addition of 2026-12-07): the consensus of two captures is the MEAN of the two volumes, a missed item counting 0 (an item found in one capture has half its
    volume); the item counts as found only if found in both; the plate total is the mean of the two totals; the pairs are capture 1 with repeat 2 and capture 1 with repeat 3.  Hand-derived on
    `_three_captures`: item 1 (16, 13, 10), item 2 (12, 0, 8), item 3 (15, 0, 0), V_g 10 each; plate totals 47, 19, 23 against V_g 30.  Also: 'includes 0' is L <= 0 <= U (3.5)."""
    assert M.CONS_PAIRS == ((0, 1), (0, 2))
    ci, cp, _ = M.consensus_items(_three_captures())
    for a in M.ARMS:
        p12, p13 = M.pair_consensus(ci, cp, a, 0, 1), M.pair_consensus(ci, cp, a, 0, 2)
        for got, want in zip(p12["vol"], [14.5, 6.0, 7.5]):                  # items 2 and 3 are found in capture 1 only: half of 12 and half of 15
            close(got, want)
        assert list(p12["found"]) == [True, False, False]
        for got, want in zip(p12["err"], [45.0, 100.0, 100.0]):
            close(got, want)
        close(p12["tot_vol"][0], 33.0)
        close(p12["tot_err"][0], 10.0)
        for got, want in zip(p13["vol"], [13.0, 10.0, 7.5]):
            close(got, want)
        assert list(p13["found"]) == [True, True, False]
        for got, want in zip(p13["err"], [30.0, 0.0, 100.0]):
            close(got, want)
        close(p13["tot_vol"][0], 35.0)
        close(p13["tot_err"][0], 100.0 / 6.0)
    Q = M.Quantities()
    M.consensus_statistics(Q, _three_captures(), 50, True)
    q = qv(Q)
    close(q["test.cons.S12.R0.c12.point"], 100.0 - 50.0)                     # median(45, 100, 100) - median(60, 20, 50)
    close(q["test.cons.S12.R0.c13.point"], 30.0 - 50.0)                      # median(30, 0, 100) - median(60, 20, 50)
    assert q["test.cons.S12.R0.c12.n_found"] == 1 and q["test.cons.S12.R0.c13.n_found"] == 2
    close(q["test.cons.S12.R0.c12.plate.point"], 10.0 - 100.0 * (47.0 / 30.0 - 1.0))
    close(q["test.cons.S12.R0.c13.plate.point"], 100.0 / 6.0 - 100.0 * (47.0 / 30.0 - 1.0))
    assert not [kx for kx in q if ".c23." in kx and ".S12." in kx and kx.endswith(".point") and ".corr." not in kx]
    assert M.replication_verdict("A", "A", (1.0, 1.0, 1.0), (1.0, 1.0, 1.0))["verdict"] == "REPLICATED"        # the interval [0, 0] includes 0
    assert M.replication_verdict("A", "B", (1.0, 1.0, 1.0), (1.0, 1.0, 1.0))["verdict"] == "LABELS DIFFER, ESTIMATES CONSISTENT"


def check_compare_nan_empty_and_tolerance():
    """DECISIONS_12 items 2 and 4.  `compare`: two empty values (NaN, null, empty text) are equal, a NaN against a number is a difference, numbers differ above 1e-9 of the larger magnitude, two numbers
    that are both smaller than 1e-9 in magnitude are equal, counts, labels, flags and the ship decision are exact; the report is valid JSON (NaN as null with a field that says so).
    `compare_rows`: the same on the cells of two tables."""
    def rec(v, kind):
        return {"value": v, "kind": kind, "mirrors": [], "limits": []}
    nan = float("nan")
    cases = {"nan_nan": (rec(None, "point"), nan, True), "nan_num": (rec(None, "point"), 2.0, False), "num_nan": (rec(1.0, "point"), nan, False), "zero_tiny": (rec(0.0, "point"), 5e-10, True),
             "tiny_tiny": (rec(3e-10, "interval_end"), 2e-10, True), "edge": (rec(1e-9, "point"), 3e-9, False), "edge0": (rec(1e-9, "point"), 0.0, False),
             "rel_in": (rec(1.0, "share"), 1.0 + 9e-10, True), "rel_out": (rec(1.0, "p"), 1.0 + 3e-9, False), "count_float": (rec(5, "count"), 5.5, False), "label": (rec("SUPPORTED", "label"), "SUPPORTED", True),
             "label_empty": (rec("", "text"), None, True), "flag": (rec(True, "bool"), False, False), "ship": (rec("FROZEN-2", "label"), "FROZEN-1", False), "count_none": (rec(0, "count"), None, False)}
    mine = {"quantities": {n: c[0] for n, c in cases.items()}}
    theirs = {"x": {n: c[1] for n, c in cases.items()}}
    mp = {n: "x." + n for n in cases}
    rep = M.compare(mine, theirs, mp)
    rep = json.loads(json.dumps(rep, allow_nan=False))                       # valid JSON: no NaN anywhere
    got = {r["name"]: r["status"] == "equal" for r in rep["rows"]}
    assert got == {n: c[2] for n, c in cases.items()}, [n for n in cases if got[n] != cases[n][2]]
    assert rep["counts"]["equal"] == 6 and rep["counts"]["different"] == 9 and rep["exit_code"] == 1
    row = {r["name"]: r for r in rep["rows"]}
    assert row["nan_nan"]["mine"] is None and row["nan_nan"]["scorer"] is None and row["nan_nan"]["mine_nan"] is True and row["nan_nan"]["scorer_nan"] is True
    assert row["nan_num"]["scorer"] == 2.0 and row["nan_num"]["scorer_nan"] is False and row["num_nan"]["scorer_nan"] is True and row["num_nan"]["mine_nan"] is False
    assert M.num_equal(10.0, 11.05, 0.1) and M.num_equal(11.05, 10.0, 0.1) and not M.num_equal(10.0, 11.2, 0.1) and M.num_equal(0.0, 0.0) and M.num_equal(float("inf"), float("inf"))
    m = pd.DataFrame({"scene": ["a", "a", "b", "b", "c"], "gid": [1, 2, 1, 2, 1], "vol_R0": [10.0, nan, nan, 4.0, 1e-10], "gate": ["plane", "", "carve", "plane", ""], "fb": [False] * 5})
    t = pd.DataFrame({"sc": ["a", "a", "b", "b", "c"], "g": [1, 2, 1, 2, 1], "v0": [10.0, nan, 7.0, nan, 5e-10], "gt": ["plane", nan, nan, "plane", ""], "f": [False, False, False, False, nan]})
    r = M.compare_rows(m, t, {"scene": "sc", "gid": "g"}, {"vol_R0": "v0", "gate": "gt", "fb": "f"})
    r = json.loads(json.dumps(r, allow_nan=False))
    c = r["columns"]
    assert c["vol_R0"]["n_different"] == 2 and c["gate"]["n_different"] == 1 and c["fb"]["n_different"] == 1 and r["n_different_cells"] == 4 and r["exit_code"] == 1
    ex = {(e["key"]["scene"], e["key"]["gid"]): e for e in c["vol_R0"]["examples"]}
    assert ex[("b", 1)]["mine"] is None and ex[("b", 1)]["mine_nan"] is True and ex[("b", 1)]["theirs"] == 7.0 and ex[("b", 1)]["theirs_nan"] is False
    assert ex[("b", 2)]["theirs"] is None and ex[("b", 2)]["theirs_nan"] is True and ex[("b", 2)]["mine"] == 4.0


def check_wording_v7():
    """DECISIONS_12 item 3, the text's words: the stage-1 status words are PASSED, FALLBACK and NOT TESTED; a hypothesis that cannot be tested is NOT TESTED; the ship decision is one of
    'not decided', FROZEN-1, FROZEN-2, C1, C2; the capture recommendation is False (never empty) when it cannot be evaluated."""
    V = M.stage1_verdict
    assert [V(200, f, 0.0) for f in (0, 4, 5, 20, 21)] == ["PASSED", "PASSED", "FALLBACK", "FALLBACK", "NOT TESTED"] and V(200, 0, 2e-9) == "NOT TESTED"
    assert M.fallback_words("FALLBACK", 7) == "with 7 plates on the fallback" and M.fallback_words("PASSED", 7) == "" and M.fallback_words("NOT TESTED", 7) == ""
    assert M.label_ha(-1.0, 1.0, tested=False) == "NOT TESTED" and M.label_ha(-1.0, 0.01) == "SUPPORTED"
    fl = {x: {"F1": "ok", "F2": "ok", "F3": "ok", "F4": "ok", "F5": "ok"} for x in ("T2C1", "C1", "C2")}
    S = M.ship_decision
    assert S("NOT TESTED", fl, "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)["decision"] == "not decided"
    assert S("SUPPORTED", fl, "NOT SHOWN", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "FROZEN-2"
    assert S("NOT SUPPORTED", fl, "NOT SHOWN", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "FROZEN-1"
    assert S("NOT SUPPORTED", fl, "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["decision"] == "C1"
    assert S("NOT SUPPORTED", fl, "NOT SHOWN", "SUPPORTED", "NOT SHOWN", 15.0, 14.0)["decision"] == "C2"
    C = M.capture_recommendation
    assert C("not decided", "NOT TESTED", "SUPPORTED", None, -1.0) is True and C("not decided", "NOT TESTED", "NOT SHOWN", None, -1.0) is False
    for args in (("FROZEN-2", "NOT TESTED", "SUPPORTED", None, None), ("FROZEN-2", "SUPPORTED", "SUPPORTED", None, -1.0), ("FROZEN-1", "SUPPORTED", "NOT TESTED", None, None),
                 ("not decided", "NOT TESTED", "NOT TESTED", None, -1.0), ("not decided", "NOT TESTED", "SUPPORTED", None, None), ("FROZEN-2", "SUPPORTED", "SUPPORTED", float("nan"), -1.0)):
        assert C(*args) is False, args


def test_decide_without_the_three_captures_is_not_tested_and_false(tmp_path):
    """The run has root `main` and the v3b roots but not rep2 and rep3: HA5 and R6 cannot be tested (NOT TESTED, not 'NOT COMPUTED') and the capture recommendation is False, not empty."""
    spec = json.loads(_world2(tmp_path).read_text())
    spec["roots"] = {r: v for r, v in spec["roots"].items() if r not in ("rep2", "rep3")}
    (tmp_path / "roots_main_only.json").write_text(json.dumps(spec))
    q = {kx: v["value"] for kx, v in M.compute(tmp_path / "roots_main_only.json", tmp_path / "out", B=200, B_family=200)["quantities"].items()}
    assert q["test.HA5.label"] == "NOT TESTED" and q["test.holm.complete"] is False and q["test.R6.label"] == "NOT TESTED" and q["test.capture.recommended"] is False
    assert q["test.ship.decision"] == "FROZEN-2" and q["main.s1.verdict"] == "PASSED"


CHECKS = [check_chain_other_hand, check_cv_fallback_and_c1, check_limits_and_disagreement, check_row_verdict_v7, check_consensus_hand, check_replication_words, check_replication_labels, check_replication_contrasts_hand, check_boot_mean_unpaired_naive,
          check_strata, check_compare_rows, check_s9_s14,
          check_gate_path_strata, check_pair_consensus_v7, check_compare_nan_empty_and_tolerance, check_wording_v7]


@pytest.mark.parametrize("fn", CHECKS, ids=lambda f: f.__name__)
def test_check(fn):
    fn()


# ------------------------------------------------------------------------------------------------------------------------------------ MUTANTS (deliberate defects)
_O = {n: getattr(M, n, None) for n in ("prepare_replay", "replication_verdict", "boot_unpaired", "compare_rows", "build_root", "stage1_verdict", "capture_recommendation", "num_equal", "num_equal_arr")}


def _prep(change):
    def f(tv, members):
        k = _O["prepare_replay"](tv, members)
        k["row_pass"] = change(k, M.as_bool)
        return k
    return f


def _cv_raw(k, tv):
    raw = pd.to_numeric(tv["v_carve"], errors="coerce").to_numpy(float)
    k["vol_CV"] = raw
    k["vol_C1"] = M.blend(k["v_plane"].to_numpy(float), raw)
    return k


def _wmean_wrong(vals, gid, C):
    G = C.shape[1]
    s = np.bincount(gid, weights=vals, minlength=G)
    n = np.bincount(gid, minlength=G).astype(float)
    return (C @ s) / G, C @ n


def _unpaired_swapped(a, la, b, lb, B=M.B_DEFAULT, chunk=M.CHUNK, seed=M.SEED):
    r = _O["boot_unpaired"](b, lb, a, la, B, chunk, seed)       # b's scenes are drawn first
    return dict(r, n_a=r["n_b"], n_b=r["n_a"], scenes_a=r["scenes_b"], scenes_b=r["scenes_a"], point=-r["point"], lo=-r["hi"], hi=-r["lo"])


def _unpaired_negated(a, la, b, lb, B=M.B_DEFAULT, chunk=M.CHUNK, seed=M.SEED):
    r = _O["boot_unpaired"](a, la, b, lb, B, chunk, seed)
    return dict(r, point=-r["point"], lo=-r["hi"], hi=-r["lo"])


def _verdict_by_labels(label2, label1, est2, est1):
    r = _O["replication_verdict"](label2, label1, est2, est1)
    return dict(r, verdict="REPLICATED" if label2 == label1 else "NOT REPLICATED")


def _verdict_strict_zero(label2, label1, est2, est1):
    r = _O["replication_verdict"](label2, label1, est2, est1)
    inc = r["lo"] < 0.0 < r["hi"] and abs(r["diff"]) < 1.0
    return dict(r, verdict=("REPLICATED" if inc else "SAME LABEL, ESTIMATES DIFFER") if label2 == label1 else ("LABELS DIFFER, ESTIMATES CONSISTENT" if inc else "NOT REPLICATED"))


def _missed_have_no_gate(*a, **kw):
    R = _O["build_root"](*a, **kw)
    it = R["items"]
    it.loc[~it["found"].to_numpy(bool), "gate"] = ""
    return R


def _old_stage1(n, f, d):
    return {"PASSED": "PASS", "FALLBACK": "PROCEEDS"}.get(_O["stage1_verdict"](n, f, d), "NOT TESTED")


def _capture_empty(decision, ha5, r6, lo_t, lo_r):
    lo = lo_t if decision == "FROZEN-2" else lo_r
    return None if (lo is None or not math.isfinite(lo)) else _O["capture_recommendation"](decision, ha5, r6, lo_t, lo_r)


def _first_only(a, b, rel=1e-9, tiny=1e-9):
    return float(a) == float(b) or abs(float(a) - float(b)) <= rel * abs(float(a))


MUTANTS = {
    "row_pass_reads_the_cell_flag": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() & ab(k["cell_identity_ok"]))),
    "a1_row_needs_identity_pass": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() & (ab(k["identity_pass"]) | ~k["a1"].to_numpy(bool)))),
    "a1_row_always_passes": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() | k["a1"].to_numpy(bool))),
    "row_without_plane_volume_passes": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() | ab(k["identity_pass"]))),
    "consensus_volume_is_the_mean": ("cons_volume", lambda v: np.mean(np.asarray(v, float), axis=0)),
    "consensus_found_if_found_anywhere": ("cons_found", lambda f: np.asarray(f, bool).any(axis=0)),
    "consensus_found_needs_all_three": ("cons_found", lambda f: np.asarray(f, bool).all(axis=0)),
    "consensus_plate_total_is_the_mean": ("cons_total", lambda t: np.mean(np.asarray(t, float), axis=0)),
    "spread_with_population_sd": ("spread_sd", lambda v: np.std(np.asarray(v, float), axis=0, ddof=0)),
    "se_diff_summed": ("se_diff", lambda a, b: a + b),
    "se_from_the_full_width": ("se_from_interval", lambda lo, hi: (hi - lo) / 1.96),
    "replication_verdict_by_labels_only": ("replication_verdict", _verdict_by_labels),
    "replication_interval_strict_at_zero": ("replication_verdict", _verdict_strict_zero),
    "rnri_label_with_the_wrong_sign": ("label_ha_pos", lambda p, a: M.label_ha(p, a)),
    "h4_caveat_dropped": ("label_r4", lambda label, ep, eh: label),
    "bands_upper_end_included": ("in_band", lambda vg, lo, hi: (np.asarray(vg, float) > lo) & (np.asarray(vg, float) <= hi)),
    "s13_keeps_the_failed_plates": ("s13_keep", lambda pl: set(pl["scene"])),
    "unpaired_draw_order_swapped": ("boot_unpaired", _unpaired_swapped),
    "unpaired_sign_flipped": ("boot_unpaired", _unpaired_negated),
    "mean_bootstrap_divides_by_the_group_count": ("_wmean", _wmean_wrong),
    "cv_fallback_ignored": ("prepare_replay", lambda tv, members: _cv_raw(_O["prepare_replay"](tv, members), tv)),
    "disagreement_is_either_below_zero": ("intervals_disagree", lambda hi, hf: bool((hi < 0) or (hf < 0))),
    "limits_dropped": ("limits_of", lambda name: set()),
    "s7_missed_items_have_no_gate_path": ("build_root", _missed_have_no_gate),
    "plain_row_ignores_the_row_status": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() | (~k["a1"].to_numpy(bool) & ab(k["identity_pass"]) & (k["cell_status"].astype(str) == "ok").to_numpy()))),
    "plain_row_ignores_the_cell_status": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() | (~k["a1"].to_numpy(bool) & ab(k["identity_pass"]) & (k["row_status"].astype(str) == "ok").to_numpy()))),
    "a1_row_needs_a_finite_carve_volume": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() & (~k["a1"].to_numpy(bool) | np.isfinite(k["v_carve"].to_numpy(float))))),
    "a1_row_passes_with_an_infinite_stock_volume": ("prepare_replay", _prep(lambda k, ab: k["row_pass"].to_numpy() | (k["a1"].to_numpy(bool) & (k["row_status"].astype(str) == "ok").to_numpy() & (k["cell_status"].astype(str) == "ok").to_numpy() & ab(k["inputs_ok"]) & ~ab(k["identity_conflict"])))),
    "pair_found_if_found_in_either": ("cons_pair_found", lambda a, b: np.asarray(a, bool) | np.asarray(b, bool)),
    "pair_volume_of_the_capture_that_found_it": ("cons_pair_volume", lambda a, b: np.maximum(np.asarray(a, float), np.asarray(b, float))),
    "pair_total_is_the_smaller_total": ("cons_pair_total", lambda a, b: np.minimum(np.asarray(a, float), np.asarray(b, float))),
    "pairs_are_one_two_and_two_three": ("CONS_PAIRS", ((0, 1), (1, 2))),
    "compare_rows_two_empty_cells_differ": ("empty_mask", lambda s: np.zeros(len(pd.Series(s)), bool)),
    "compare_rows_an_empty_cell_equals_anything": ("empty_mask", lambda s: np.ones(len(pd.Series(s)), bool)),
    "report_keeps_nan": ("jclean", lambda x: x),
    "tolerance_relative_to_the_first_number": ("num_equal", _first_only),
    "tolerance_without_the_near_zero_rule": ("num_equal", lambda a, b, rel=1e-9, tiny=0.0: _O["num_equal"](a, b, rel, 0.0)),
    "near_zero_rule_too_wide": ("num_equal", lambda a, b, rel=1e-9, tiny=1e-6: _O["num_equal"](a, b, rel, 1e-6)),
    "rows_tolerance_without_the_near_zero_rule": ("num_equal_arr", lambda a, b, rel=1e-9, tiny=0.0: _O["num_equal_arr"](a, b, rel, 0.0)),
    "untested_word_is_not_computed": ("NOT_TESTED", "NOT COMPUTED"),
    "ship_decision_old_words": ("NOT_DECIDED", "NOT DECIDED (FROZEN-1 stays)"),
    "stage1_old_words": ("stage1_verdict", _old_stage1),
    "stage1_passed_word_old": ("PASSED", "PASS"),
    "stage1_fallback_word_old": ("FALLBACK", "PROCEEDS"),
    "capture_recommendation_empty_when_not_evaluated": ("capture_recommendation", _capture_empty),
    "compare_rows_numbers_only": ("compare_rows", lambda m, t, key, cm, rel=1e-9, limit=20: _O["compare_rows"](m, t, key, {k: v for k, v in cm.items() if k.startswith("vol_")}, rel, limit)),
}


def test_baseline_has_no_failing_check_and_enough_mutants():
    assert len(MUTANTS) >= 10
    bad = []
    for fn in CHECKS:
        try:
            fn()
        except Exception as e:          # noqa: BLE001
            bad.append((fn.__name__, repr(e)[:200]))
    assert bad == []


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_mutant_is_caught(name, monkeypatch):
    attr, repl = MUTANTS[name]
    assert hasattr(M, attr), attr
    monkeypatch.setattr(M, attr, repl)
    caught = []
    for fn in CHECKS:
        try:
            fn()
        except Exception:                # noqa: BLE001
            caught.append(fn.__name__)
    assert caught, f"mutant {name} survived: no check failed"


# ------------------------------------------------------------------------------------------------------------------------------------ integration on a synthetic world with the three captures
def _world2(tmp_path):
    """30 scenes per root, each with an apple (V_g 100; every volume of the replay = the chain's volume) and tortilla chips (V_g 10, v_stock 40, plane 30, carve 20, cap 4 mL).
    Apple volumes: main 130, rep2 110, rep3 120, v3b roots 130.  Hand-derived: R0 per capture (apple e, chips 300); consensus apple 120 (20), capture 1 apple 130 (30); with 30 apples and
    30 chips in every resample the medians are (e_apple + e_chips) / 2, so D9 = (20 - 30) / 2 = -5; T2(C1) caps the chips at 4 (error 60): D6 = (20 - 30) / 2 = -5.  Plate totals (R0)
    170, 150, 160 -> 160 against V_g 110: D6t = 100 (160 - 170) / 110."""
    apple = {"main": 130.0, "rep2": 110.0, "rep3": 120.0, "v3b_nom": 130.0, "v3b_high": 130.0}
    members = tmp_path / "prior.csv"
    members.write_text("name,j1_thk_typ,j2_thk_typ,j1_height_mm,j2_height_mm,j1_dim_mm,j2_dim_mm\n" + "".join(f"{n},2,2,10,10,50,50\n" for n in M.S2_NAMES) + "apple,,,,,,\n")
    spec = {"prior_table": str(members), "check_prior_sha": False, "roots": {}}
    for r, va in apple.items():
        P = [dict(scene=f"s{k:03d}", scored=[scored(1, 100.0, 1, va, family="FA"), scored(2, 10.0, 2, 40.0, family="FB", name="tortilla chips")],
                  kept=[kept(1, vs=va, vp=va, vc=va), kept(2, name="tortilla chips", vs=40.0, vp=30.0, vc=20.0, A=20.0, h=8.0)]) for k in range(30)]
        it, sc, tv = fixture(P)
        its, scs = [it.assign(price=1.0, exact=0.0)], [sc.assign(kcal_pop=True, tot_k_ape=30.0)]
        base_v = 60.0 if r == "rep3" else 50.0
        for arm, ape_a, ape_c, kc in (("BASE", abs(base_v - 100.0), 30.0, 50.0), ("GTM_T0", 30.0, 30.0, 0.0), ("GTM_T2", 10.0, 10.0, 0.0), ("SEG", 30.0, 30.0, 0.0), ("NAM8", 30.0, 30.0, 0.0)):
            a = it.copy()
            a["arm"] = arm
            a["ape"] = np.where(a["gid"] == 1, ape_a, ape_c)
            a["V_hat"] = np.where(a["gid"] == 1, base_v if arm == "BASE" else 70.0, 7.0)
            its.append(a.assign(price=1.0 if arm != "BASE" else 0.0, exact=0.0))
            scs.append(sc.assign(arm=arm, kcal_pop=True, tot_k_ape=kc))
        pd.concat(its).to_csv(tmp_path / f"{r}_items.csv", index=False)
        pd.concat(scs).to_csv(tmp_path / f"{r}_scenes.csv", index=False)
        tv.to_csv(tmp_path / f"{r}_tv.csv", index=False)
        spec["roots"][r] = {"rows_items": f"{r}_items.csv", "rows_scenes": f"{r}_scenes.csv", "replay_rows": f"{r}_tv.csv"}
    s9 = pd.DataFrame([dict(arm="BASE", scene=f"x{k}", gid=1, ape=60.0 + k, V_hat=10.0, price=0.0, exact=0.0, found=1, signed=60.0 + k) for k in range(10)])
    s9.to_csv(tmp_path / "s9_items.csv", index=False)
    pd.DataFrame([dict(arm="BASE", scene=f"x{k}", status="ok", n_items=1, tot_v_ape=10.0, tot_v_sgn=10.0) for k in range(10)]).to_csv(tmp_path / "s9_scenes.csv", index=False)
    spec["roots"]["s9"] = {"rows_items": "s9_items.csv", "rows_scenes": "s9_scenes.csv"}
    (tmp_path / "first.json").write_text(json.dumps({"hypotheses": {h: {"label": "SUPPORTED", "point": p, "lo": p - 1.0, "hi": p + 1.0} for h, p in
                                                                     (("H1", -20.0), ("H2", -20.0), ("H3a", 1.0), ("H4", 0.5), ("H5", -20.0))}}))
    spec["first_test_summary"] = "first.json"
    (tmp_path / "roots.json").write_text(json.dumps(spec))
    return tmp_path / "roots.json"


def test_world_with_three_captures_end_to_end(tmp_path):
    doc = M.compute(_world2(tmp_path), tmp_path / "out", B=1000, B_family=1000, s16=2)
    q = {k: v["value"] for k, v in doc["quantities"].items()}
    for r in ("rep2", "rep3", "v3b_nom", "v3b_high"):                  # S1, S2 (v3b), S11 (rep2, rep3): D1 to D5 and the absolute estimates are the root's
        assert q[f"{r}.s1.verdict"] == "PASSED" and f"{r}.D1.point" in q and f"{r}.D5.point" in q and f"{r}.abs.T2C1.median_ape.point" in q
    close(q["test.cons.D9.point"], -5.0)
    assert q["test.cons.D9.lo"] == q["test.cons.D9.hi"] == q["test.cons.D9.point"]
    close(q["test.cons.D6.point"], -5.0)
    close(q["test.cons.D6t.R0.point"], 100.0 * (abs(160.0 / 110.0 - 1.0) - abs(170.0 / 110.0 - 1.0)))
    close(q["test.cons.D6t.T2C1.point"], 100.0 * (abs(124.0 / 110.0 - 1.0) - abs(134.0 / 110.0 - 1.0)))
    assert q["test.H1F.intervals_disagree"] is False and doc["quantities"]["main.s1.failed_plates"]["limits"] == ["r0_non_row_items"] and "r0_non_row_items" in doc["limit_legend"]
    assert q["test.holm.complete"] is True and q["test.HA5.label"] == "SUPPORTED" and q["test.R6.label"] == "SUPPORTED"
    close(q["test.HA5.p_adj"], 5 * 2.0 / 1001.0)
    assert q["test.ship.decision"] == "FROZEN-2" and q["test.F2.T2C1.status"] == "ok" and q["test.capture.recommended"] is True
    assert q["test.R1.n"] == 60 and q["test.R5.n"] == 30 and q["test.R1.verdict"] in ("REPLICATED", "SAME LABEL, ESTIMATES DIFFER", "LABELS DIFFER, ESTIMATES CONSISTENT", "NOT REPLICATED")
    assert q["test.S9.n_s9"] == 10 and q["test.S9.n_main"] == 60
    assert q["test.S14.main_rep3.n_volume_differs"] == 30 and q["test.S14.main_rep2.n_volume_differs"] == 0
    close(q["test.S14.main_rep3.point"], -5.0)
    assert q["main.S16.D1.n_seeds"] == 2 and q["main.S16.D1.n_exclude_0"] == 2 and q["main.S16.D1.lo_min"] == q["main.D1.point"] and q["test.cons.S16.D9.n_seeds"] == 2
    kp = pd.read_csv(tmp_path / "out" / "kept_main.csv")
    assert len(kp) == 60 and list(kp.columns[:4]) == ["scene", "chain_item_id", "nonrow", "fb"] and not kp["nonrow"].any() and not kp["fb"].any() and "vol_T2C1" in kp.columns
    assert doc["quantities"]["test.cons.D9.point"]["mirrors"] == [] and doc["quantities"]["test.cons.D6.lo"]["mirrors"] == ["blend", "boot", "replay", "thin"]
    assert "R1 to R5 (replication rows)" not in doc["unavailable"] and "S4" in doc["unavailable"] and "S16" not in doc["unavailable"]
    # compare-rows through the CLI: identical rows exit 0; a planted difference exits 1
    mine = pd.read_csv(tmp_path / "out" / "joined_main.csv")
    mine.rename(columns={"vol_R0": "v_r0", "fb": "fallback"}).to_csv(tmp_path / "theirs.csv", index=False)
    mp = {"key": {"scene": "scene", "gid": "gid"}, "columns": {"vol_R0": "v_r0", "vol_T2C1": "vol_T2C1", "fb": "fallback", "changed": "changed", "name": None}}
    (tmp_path / "map.json").write_text(json.dumps(mp))
    assert M.main(["compare-rows", "--joined", str(tmp_path / "out/joined_main.csv"), "--scorer-rows", str(tmp_path / "theirs.csv"), "--mapping", str(tmp_path / "map.json"),
                   "--report", str(tmp_path / "rep.json")]) == 0
    bad = mine.rename(columns={"vol_R0": "v_r0", "fb": "fallback"})
    bad.loc[0, "v_r0"] *= 1.001
    bad.loc[1, "changed"] = not bad.loc[1, "changed"]
    bad.to_csv(tmp_path / "theirs.csv", index=False)
    assert M.main(["compare-rows", "--joined", str(tmp_path / "out/joined_main.csv"), "--scorer-rows", str(tmp_path / "theirs.csv"), "--mapping", str(tmp_path / "map.json"),
                   "--report", str(tmp_path / "rep.json")]) == 1
    rep = json.loads((tmp_path / "rep.json").read_text())
    assert rep["columns"]["vol_R0"]["n_different"] == 1 and rep["columns"]["changed"]["n_different"] == 1 and rep["unmapped_columns"] == ["name"]
    M.main(["names", "--recompute", str(tmp_path / "out/recompute.json"), "--joined", str(tmp_path / "out/joined_main.csv"), "--rows-template", str(tmp_path / "tmpl.json")])
    t = json.loads((tmp_path / "tmpl.json").read_text())
    assert t["key"] == {"scene": None, "gid": None} and "vol_T2C1" in t["columns"] and "scene" not in t["columns"]


# ------------------------------------------------------------------------------------------------------------------------------------ ANCHORS (development rows, committed numbers)
def _dev_roots(tmp_path, which):
    R = REPO / "results"
    prior = str(R / "fullplates/thin/prior_table.csv")
    if which == "main":
        spec = {"prior_table": prior, "first_test_summary": str(R / "confirm/main/summary.json"),
                "roots": {"main": {"rows_items": str(R / "confirm/main/rows_items.csv"), "rows_scenes": str(R / "confirm/main/rows_scenes.csv"), "summary": str(R / "confirm/main/summary.json"),
                                   "replay_rows": str(R / "fullplates/stage2/tv_rows_s1_main.csv"), "replay_root_tag": "s1_main"}}}
    else:
        lst = str(R / "valrep/val_plates_3valid.txt")
        spec = {"prior_table": prior, "roots": {
            "main": {"rows_items": str(R / "frozen/val/rows_items.csv"), "rows_scenes": str(R / "frozen/val/rows_scenes.csv"), "replay_rows": str(R / "fullplates/stage2/tv_rows_val.csv"),
                     "replay_root_tag": "val", "scene_list": lst},
            "rep2": {"rows_items": str(R / "valrep/pipe/rep2/score_rows/rows_items.csv"), "rows_scenes": str(R / "valrep/pipe/rep2/score_rows/rows_scenes.csv"),
                     "replay_rows": str(R / "fullplates/stage2r/tv_rows_valrep2.csv"), "replay_root_tag": "valrep2", "scene_list": lst},
            "rep3": {"rows_items": str(R / "valrep/pipe/rep3/score_rows/rows_items.csv"), "rows_scenes": str(R / "valrep/pipe/rep3/score_rows/rows_scenes.csv"),
                     "replay_rows": str(R / "fullplates/stage2r/tv_rows_valrep3.csv"), "replay_root_tag": "valrep3", "scene_list": lst}}}
    p = tmp_path / f"roots_{which}.json"
    p.write_text(json.dumps(spec))
    return p


_have_dev = all((REPO / f).exists() for f in ("results/valrep/consensus/consensus.json", "results/confirm/main/summary.json", "results/fullplates/stage2r/tv_rows_valrep2.csv",
                                                "results/fullplates/stage2/tv_rows_val.csv", "results/valrep/val_plates_3valid.txt"))
dev_only = pytest.mark.skipif(not _have_dev, reason="development rows not present")


@pytest.fixture(scope="module")
def dev_val(tmp_path_factory):
    p = tmp_path_factory.mktemp("devval")
    return {k: v["value"] for k, v in M.compute(_dev_roots(p, "val"), p / "out", B=10000, B_family=0)["quantities"].items()}


@pytest.fixture(scope="module")
def dev_main(tmp_path_factory):
    p = tmp_path_factory.mktemp("devmain")
    return {k: v["value"] for k, v in M.compute(_dev_roots(p, "main"), p / "out", B=10000, B_family=0)["quantities"].items()}


@dev_only
def test_anchor_consensus_of_the_validation_plates(dev_val):
    """The committed three-capture consensus of the validation plates (92 scenes, 366 items; arm FROZEN1 = R0 here, `docs/VAL_REPEAT.md` 8): the registered contrast (D9), each capture
    alone, the consensus of two captures (the committed `mean12`, `mean13`), the spread and the correlation of the captures."""
    q = dev_val
    top = json.loads((REPO / "results/valrep/consensus/consensus.json").read_text())["results"]["rows"]["auto/FROZEN1"]["vol"]
    for r in ("main", "rep2", "rep3"):
        assert q[f"{r}.s1.verdict"] == "PASSED" and q[f"{r}.s1.failed_plates"] == 0
    m3 = top["variants"]["med3"]
    for kx, name in (("point", "point"), ("lo", "lo"), ("hi", "hi"), ("p", "p")):
        close(q[f"test.cons.D9.{name}"], m3[kx], 1e-9)
    assert q["test.cons.D9.n"] == m3["n"] == 366 and q["test.cons.D9.n_scenes"] == m3["n_scenes"] == 92 and q["test.cons.n.found_all"] == 366
    for c in (1, 2, 3):
        s = top["single_S3"][str(c)]["ape"]
        for kx in ("point", "lo", "hi"):
            close(q[f"test.cons.S12.R0.cap{c}.median_ape.{kx}"], s[kx], 1e-9)
    for pair, key in (("c12", "mean12"), ("c13", "mean13")):
        for kx in ("point", "lo", "hi", "p"):
            close(q[f"test.cons.S12.R0.{pair}.{kx}"], top["variants"][key][kx], 1e-9)
    sp = json.loads((REPO / "results/valrep/consensus/consensus.json").read_text())["results"]["rows"]["auto/FROZEN1"]["vol"]["spread_S3"]["all_items"]
    for kx in ("sd_pct_median", "sd_pct_rms", "sd_pct_mean", "range_pct_median", "sd_ml_median", "sd_ml_rms"):
        close(q[f"test.cons.S12.R0.spread.{kx}"], sp[kx], 1e-9)
    for pair, key in (("c12", "1-2"), ("c13", "1-3"), ("c23", "2-3")):
        for kx in ("pearson", "spearman"):
            close(q[f"test.cons.S12.R0.corr.{pair}.{kx}"], top["correlation_S3"][key][kx], 1e-9)
    assert q["test.holm.complete"] is True and q["test.HA5.label"] == "NOT SHOWN" and q["test.R6.label"] == ("SUPPORTED" if m3["hi"] < 0 else "NOT SHOWN")


@dev_only
def test_anchor_replication_rows_reproduce_the_first_test(dev_main):
    """R1 to R5 computed on the first test's own rows against the first test's `summary.json`: the estimates, the intervals, the p-values, the Holm-adjusted p and the labels are the
    published ones (the first test replicates itself: the same label and a difference of 0)."""
    q = dev_main
    hyp = json.loads((REPO / "results/confirm/main/summary.json").read_text())["hypotheses"]
    for r, h in M.FIRST_KEYS.items():
        for kx in ("point", "lo", "hi"):
            close(q[f"test.{r}.{kx}"], hyp[h][kx], 1e-9)
        assert q[f"test.{r}.label"] == hyp[h]["label"] and q[f"test.{r}.verdict"] == "REPLICATED" and q[f"test.{r}.same_label"] == "SAME LABEL"
        assert abs(q[f"test.{r}.diff"]) < 1e-12
        if r != "R1":
            close(q[f"test.{r}.p"], hyp[h]["p"], 1e-9)
            close(q[f"test.{r}.p_adj"], hyp[h]["p_holm"], 1e-9)
    assert q["test.R1.n"] == 1209 and q["test.R5.n"] == 98 and q["test.R5.n_scenes"] == 98


def _committed_path_counts():
    d = REPO / "results/fullplates/stage2"
    out = {}
    for f, unit in (("strata2_path.csv", "FIT_main"), ("hold2_path.csv", "HOLD_main")):
        t = pd.read_csv(d / f)
        t = t[(t["unit"] == unit) & (t["arm"] == "R0")]
        assert len(t) == 2 and sorted(t["path"]) == ["carve", "plane"]
        for p, n in zip(t["path"], t["n"]):
            out[p] = out.get(p, 0) + int(n)
    return out


@dev_only
def test_anchor_strata_and_sensitivity_rows_on_the_development_rows(dev_main):
    q = dev_main
    assert q["main.S5.ge80.D1.n"] == 183                                   # the items of 80 mL and above (F3 of the dev stages)
    assert _committed_path_counts() == {"carve": 928, "plane": 281}       # strata2_path.csv (FIT_main) + hold2_path.csv (HOLD_main), arm R0: every scored item, found or missed
    assert q["main.S7.carve.D1.n"] == 928 and q["main.S7.plane.D1.n"] == 281 and q["main.S7.no_stratum"] == 0 and q["main.S7.n_plates_gate_conflict"] == 0
    assert q["main.S6.convex.cut_mismatch_items"] == 0                     # the published `convex` column is `convexity` at the cut 0.8411
    assert q["main.S19.changed.true_names"] == {"tortilla chips": 50, "french fry": 2, "gyoza": 2} and q["main.S19.changed.n_chips"] == 50
    assert q["main.S13.n_plates_removed"] == 0
    for kx in ("point", "lo", "hi"):
        close(q[f"main.S13.D1.{kx}"], q[f"main.D1.{kx}"], 1e-12)           # no failed plate: S13 is the registered analysis
    assert "test.S9.point" not in q and "main.S4.hold.D1.n" not in q       # S9 needs root s9; S4 is not run on development rows (HOLD rule)


def test_replay_record_decides_the_root(tmp_path):
    """3.8, 8.4 (planner): a root is not completed only if the replay's record does not verify; the program reads no exit code."""
    roots = _world2(tmp_path)
    spec = json.loads(roots.read_text())
    sha = M.sha256_file(tmp_path / "main_tv.csv")
    (tmp_path / "tv_ok.sha256").write_text(f"{sha}  main_tv.csv\n")
    (tmp_path / "tv_bad.sha256").write_text(f"{'0' * 64}  main_tv.csv\n")
    out = {}
    for tag in ("ok", "bad", "none"):
        spec["roots"]["main"].pop("replay_record", None)
        if tag != "none":
            spec["roots"]["main"]["replay_record"] = f"tv_{tag}.sha256"
        (tmp_path / "r.json").write_text(json.dumps(spec))
        out[tag] = {k: v["value"] for k, v in M.compute(tmp_path / "r.json", tmp_path / f"o_{tag}", B=50, B_family=0, only=["main"])["quantities"].items()}
    assert out["ok"]["main.s1.replay_record_verifies"] is True and out["ok"]["main.s1.verdict"] == "PASSED" and "main.D1.point" in out["ok"]
    assert out["bad"]["main.s1.replay_record_verifies"] is False and out["bad"]["main.s1.verdict"] == "NOT TESTED" and "main.D1.point" not in out["bad"] and out["bad"]["test.ship.decision"] == "not decided"
    assert out["none"]["main.s1.replay_record_verifies"] is None and out["none"]["main.s1.verdict"] == "PASSED"


def test_root_of_the_three_captures_not_tested(tmp_path):
    """8.4: rep2 NOT TESTED at stage 1: HA5, D6 and D6t of T2(C1) are not tested (HA5 enters Holm with p = 1), three captures are not recommended when FROZEN-2 ships; D9, R6 and the
    D6t of R0 (the published volume) are still evaluated."""
    roots = _world2(tmp_path)
    tv = pd.read_csv(tmp_path / "rep2_tv.csv")
    tv.loc[tv["scene"].isin([f"s{k:03d}" for k in range(8)]) & (tv["chain_item_id"] == 2), "identity_pass"] = False       # 8 failed plates of 30 > floor(0.10 * 30) = 3
    tv.to_csv(tmp_path / "rep2_tv.csv", index=False)
    q = {k: v["value"] for k, v in M.compute(roots, tmp_path / "o", B=200, B_family=0)["quantities"].items()}
    assert q["rep2.s1.verdict"] == "NOT TESTED" and q["main.s1.verdict"] == "PASSED" and "rep2.D1.point" not in q and q["rep2.s1.failed_plates"] == 8
    assert q["test.HA5.label"] == "NOT TESTED" and q["test.HA5.p_raw"] == 1.0 and q["test.holm.complete"] is True and "test.cons.D6.point" not in q and "test.cons.D6t.T2C1.point" not in q
    assert "test.cons.D9.point" in q and "test.cons.D6t.R0.point" in q and q["test.R6.label"] == "SUPPORTED"
    assert q["test.ship.decision"] == "FROZEN-2" and q["test.capture.recommended"] is False


@dev_only
def test_anchor_chain_arms_other_quantities(dev_main):
    """The chain arms' names, calories, extras, crashes and run time against the first test's own summary.json, for all nine arms (the definitions come from these numbers)."""
    ab = json.loads((REPO / "results/confirm/main/summary.json").read_text())["absolute"]
    n = 0
    for arm, a in ab.items():
        for nm in ("rnri_exact", "rnri_price", "name_acc_found_exact", "name_acc_found_price", "median_signed_all", "per_plate_kcal_ape", "per_plate_kcal_signed"):
            for kx, v in zip(("point", "lo", "hi"), a[nm]):
                close(dev_main[f"main.chain.{arm}.{nm}.{kx}"], v, 1e-9)
                n += 1
        for nm in ("extras_per_scene", "missed_share_scene_mean", "crashed_scenes", "extra_volume_share_mean", "runtime_s_median"):
            close(dev_main[f"main.chain.{arm}.{nm}"], a[nm], 1e-9)
            n += 1
    assert n == 9 * (21 + 5)


@pytest.fixture(scope="module")
def dev_full(tmp_path_factory):
    p = tmp_path_factory.mktemp("devfull")
    R = REPO / "results"
    spec = {"prior_table": str(R / "fullplates/thin/prior_table.csv"), "first_test_summary": str(R / "confirm/main/summary.json"), "roots": {
        "main": {"rows_items": str(R / "confirm/main/rows_items.csv"), "rows_scenes": str(R / "confirm/main/rows_scenes.csv"), "summary": str(R / "confirm/main/summary.json"),
                 "replay_rows": str(R / "fullplates/stage2/tv_rows_s1_main.csv"), "replay_root_tag": "s1_main"},
        "v3b_nom": {"rows_items": str(R / "confirm/v3b_nom/rows_items.csv"), "rows_scenes": str(R / "confirm/v3b_nom/rows_scenes.csv"), "summary": str(R / "confirm/v3b_nom/summary.json"),
                    "replay_rows": str(R / "fullplates/stage2/tv_rows_s1_v3b.csv"), "replay_root_tag": "s1_v3b"},
        "s9": {"rows_items": str(R / "confirm/s9/rows_items.csv"), "rows_scenes": str(R / "confirm/s9/rows_scenes.csv")}}}
    (p / "roots.json").write_text(json.dumps(spec))
    return {k: v["value"] for k, v in M.compute(p / "roots.json", p / "out", B=10000, B_family=0)["quantities"].items()}


@dev_only
def test_anchor_s9_and_the_second_sensor_root(dev_full):
    """S9 against the first test's committed selection check (`results/confirm/s9_report/s9.json`: excluded minus included, the 23 scenes of root s9 against the 285): sign, draw order and
    numbers.  The second sensor root (S1, S2): stage 1 on its replay rows, its chain arms against its own summary, F2 evaluated, the ship decision of a development run."""
    q = dev_full
    s9 = json.loads((REPO / "results/confirm/s9_report/s9.json").read_text())
    assert q["test.S9.n_main"] == s9["included"]["n_items"] == 1209 and q["test.S9.n_s9"] == s9["excluded_t2_failed"]["n_items"] == 95
    assert q["test.S9.scenes_main"] == s9["included"]["n_scenes"] == 285 and q["test.S9.scenes_s9"] == s9["excluded_t2_failed"]["n_scenes"] == 23
    for kx in ("point", "lo", "hi"):
        close(q[f"test.S9.{kx}"], s9["difference_excluded_minus_included"][kx], 1e-9)
    assert q["v3b_nom.s1.verdict"] == "PASSED" and q["v3b_nom.s1.failed_plates"] == 0 and q["v3b_nom.s1.median_r0_absdiff"] <= 1e-9 and q["v3b_nom.s1.a1_rows"] == 10
    ab = json.loads((REPO / "results/confirm/v3b_nom/summary.json").read_text())["absolute"]["FROZEN1"]["median_ape"]
    for kx, v in zip(("point", "lo", "hi"), ab):
        close(q[f"v3b_nom.abs.FROZEN1.median_ape.{kx}"], v, 1e-9)
    assert q["test.F2.T2C1.status"] == q["test.F2.C1.status"] == q["test.F2.C2.status"] == "ok" and q["v3b_nom.D1.hi"] < 0
    assert q["test.ship.decision"] == "FROZEN-2" and q["test.ship.route"] == "H1" and q["main.F3.C2.status"] == "raised"      # C2 would be flagged by F3 on the development rows


def _strict(path):
    def bad(c):
        raise ValueError(f"not valid JSON: {c}")
    return json.loads(Path(path).read_text(), parse_constant=bad)


def test_cli_compare_rows_and_compare_with_nan_write_valid_json(tmp_path):
    """DECISIONS_12 item 2 end to end through the command line: NaN and empty cells do not stop the reports and the reports are valid JSON."""
    pd.DataFrame({"scene": ["a", "b"], "gid": [1, 1], "vol_R0": [1.0, NAN], "gate": ["plane", ""]}).to_csv(tmp_path / "mine.csv", index=False)
    pd.DataFrame({"sc": ["a", "b"], "g": [1, 1], "v0": [NAN, NAN], "gt": ["plane", NAN]}).to_csv(tmp_path / "theirs.csv", index=False)
    (tmp_path / "map.json").write_text(json.dumps({"key": {"scene": "sc", "gid": "g"}, "columns": {"vol_R0": "v0", "gate": "gt"}}))
    rc = M.main(["compare-rows", "--joined", str(tmp_path / "mine.csv"), "--scorer-rows", str(tmp_path / "theirs.csv"), "--mapping", str(tmp_path / "map.json"), "--report", str(tmp_path / "rep.json")])
    rep = _strict(tmp_path / "rep.json")
    assert rc == 1 and rep["columns"]["vol_R0"]["n_different"] == 1 and rep["columns"]["gate"]["n_different"] == 0 and rep["columns"]["vol_R0"]["examples"][0]["theirs_nan"] is True
    q = {"a": {"value": None, "kind": "point", "mirrors": [], "limits": []}, "b": {"value": 1.0, "kind": "point", "mirrors": [], "limits": []}, "c": {"value": 2.0, "kind": "point", "mirrors": [], "limits": []}}
    (tmp_path / "rec.json").write_text(json.dumps({"quantities": q}))
    (tmp_path / "scorer.json").write_text('{"a": NaN, "b": NaN, "c": 2.0}')            # Python writes NaN as the bare word NaN; the scorer may do the same
    (tmp_path / "cmap.json").write_text(json.dumps({"a": "a", "b": "b", "c": "c"}))
    rc = M.main(["compare", "--recompute", str(tmp_path / "rec.json"), "--scorer", str(tmp_path / "scorer.json"), "--mapping", str(tmp_path / "cmap.json"), "--report", str(tmp_path / "crep.json")])
    rep = _strict(tmp_path / "crep.json")
    assert rc == 1 and rep["counts"]["equal"] == 2 and rep["counts"]["different"] == 1 and [r["name"] for r in rep["rows"] if r["status"] == "different"] == ["b"]
