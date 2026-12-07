"""Tests of the third repair of pipeline/tools/c2_recompute.py (planner's five points of 2026-12-07; text: docs/CONFIRM2_PREREG.md version 7).  Every expectation is derived by hand from the text:

1. 3.7: a plate with FEWER replay rows than kept items: exactly the kept item without a row takes the fallback (R0, the published volume) and the plate counts as failed; the whole plate only when
   its TOTAL fails or it has MORE replay rows than kept chain items; the number of kept items is the chain's (published count), never the number of replay rows.
2. 8.4, 7.4 fourth row: root `main` NOT TESTED: H1, HA1 to HA5 and EVERY flag NOT TESTED (flags `not evaluated`, F2 too), ship decision `not decided`, one blocker H1 / NOT TESTED.
3. Fixed words: flag statuses ok / raised / not applicable / not evaluated, blockers {code, reason} with the codes of the text, arm names R0 CV C2 C1 T2(R0) T2(C1) T2(C2), null shares.
4. S7: a plate without a replay row, or whose rows disagree about the gate path, is in no stratum (`S7.no_stratum`), its items' label is empty or `disagree`.
5. 3.7: the words 'with k plates on the fallback' on every label, flag and the ship decision that reads a root on the fallback (each root named with its own k), S13 beside them.
Each point has a deliberate defect (MUTANTS) that its check catches."""
from __future__ import annotations

import importlib.util
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("c2_recompute", REPO / "pipeline/tools/c2_recompute.py")
M = importlib.util.module_from_spec(_spec)
sys.modules["c2_recompute"] = M
_spec.loader.exec_module(M)

MEMBERS = {"tortilla chips": (2.0, 10.0, 50.0)}
KNOWN = {"tortilla chips", "apple"}


# ------------------------------------------------------------------------------------------------------------------------------------ fixtures (as the M1 file's)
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
        scenes.append(dict(arm="FROZEN1", scene=s, status="ok", n_items=P.get("n_items", len(rows)), tot_v_ape=abs(sgn), tot_v_sgn=sgn, n_scored=len(P["scored"])))
        tvs += rows
    return pd.DataFrame(items), pd.DataFrame(scenes), pd.DataFrame(tvs)


def build(plates):
    it, sc, tv = fixture(plates)
    return M.build_root(it, sc, tv, MEMBERS, KNOWN, None)


def close(a, b, rel=1e-9):
    assert M.rel_close(a, b, rel), f"{a} != {b}"


def qv(Q):
    return {k: v["value"] for k, v in Q.q.items()}


# ------------------------------------------------------------------------------------------------------------------------------------ point 1: fewer replay rows than kept items
def _planted(delete_row=True):
    """A plate with 6 kept chain items (V_g 10, V_hat = v_stock 16, plane 16, carve 1) among 285 plates (the others hold one item); with `delete_row` the replay row of the row item g4 is missing."""
    rows = [kept(i) for i in range(1, 7)]
    P = [dict(scene="p000", scored=[scored(i, 10.0, i, 16.0) for i in range(1, 7)], kept=[r for r in rows if r["chain_item_id"] != 4] if delete_row else rows,
              tot_extra=16.0 if delete_row else 0.0, n_items=6)]
    P += [dict(scene=f"p{q:03d}", scored=[scored(1, 10.0, 1, 16.0)], kept=[kept(1)]) for q in range(1, 285)]
    return P


def check_planted_plate_with_a_missing_row():
    R = build(_planted())
    s1, it, pl = R["s1"], R["items"], R["plates"].set_index("scene")
    assert s1["n_plates"] == 285 and s1["failed_plates"] == 1 and s1["failed_plate_ids"] == ["p000"]
    assert s1["fallback_items"] == 1 and s1["fallback_item_ids"] == ["p000/g4"] and s1["fallback_reasons"] == {"no_replay_row": 1}     # exactly the item without a row
    assert s1["verdict"] == "PASSED" and s1["limit_pass"] == 5 and s1["words"] == ""                                                    # 1 <= floor(0.02 * 285) = 5
    full = build(_planted(delete_row=False))["s1"]
    assert full["failed_plates"] == 0 and full["fallback_items"] == 0
    assert s1["n_kept"] == full["n_kept"] == 6 + 284 and s1["n_kept_non_row"] == full["n_kept_non_row"] == 0     # the count of kept items is unchanged: the chain's, not the replay rows'
    assert s1["n_replay_rows"] == 289 and full["n_replay_rows"] == 290
    row = it.set_index(["scene", "gid"])
    assert bool(row.loc[("p000", 4), "fb"]) and not any(bool(row.loc[("p000", g), "fb"]) for g in (1, 2, 3, 5, 6))
    close(row.loc[("p000", 4), "err_C1"], 60.0)        # the item without a row takes R0 = 16 (16 / 10 - 1)
    close(row.loc[("p000", 1), "err_C1"], 20.0)        # the others keep their arm volumes: C1 = 16^0.75 * 1^0.25 = 8
    close(row.loc[("p000", 1), "err_CV"], 90.0)
    close(row.loc[("p000", 5), "err_C2"], 60.0)
    for a, want in (("R0", 60.0), ("CV", 65.0), ("C2", 60.0), ("C1", 100.0 * (1.0 - 56.0 / 60.0)), ("T2R0", 60.0), ("T2C1", 100.0 * (1.0 - 56.0 / 60.0)), ("T2C2", 60.0)):
        close(pl.loc["p000", "tot_err_" + a], want)    # five items under the arm + 16 for the sixth, over 60 (C1: 5 * 8 + 16 = 56; CV: 5 * 1 + 16 = 21)


def check_missing_non_row_item():
    """4 kept items (three row items of 16 and a non-row item of 20), the replay row of the non-row item missing: it has no id, takes the fallback, the plate counts as failed."""
    P = [dict(scene="q", scored=[scored(i, 10.0, i, 16.0) for i in (1, 2, 3)], kept=[kept(i) for i in (1, 2, 3)], tot_extra=20.0, n_items=4)]
    P += [dict(scene=f"r{i}", scored=[scored(1, 10.0, 1, 16.0)], kept=[kept(1)]) for i in range(9)]
    R = build(P)
    s1, pl = R["s1"], R["plates"].set_index("scene")
    assert s1["failed_plate_ids"] == ["q"] and s1["fallback_items"] == 1 and s1["fallback_item_ids"] == ["q/missing1"] and s1["fallback_reasons"] == {"no_replay_row": 1}
    assert s1["n_kept"] == 4 + 9 and s1["n_kept_non_row"] == 1
    for a, want in (("R0", 100.0 * (68.0 / 30.0 - 1.0)), ("C2", 100.0 * (68.0 / 30.0 - 1.0)), ("C1", 100.0 * (44.0 / 30.0 - 1.0)), ("CV", 100.0 * (1.0 - 23.0 / 30.0))):
        close(pl.loc["q", "tot_err_" + a], want)       # the missing item stands at what the published total leaves (20) in every arm: 3 * arm + 20 over 30
    assert not R["items"].set_index(["scene", "gid"]).loc[("q", 1), "fb"]


def check_total_fails_with_fewer_rows():
    """One row of six missing AND the published total is 1 mL larger than the rows and the missing item's V_hat make: the plate's TOTAL fails, every kept item takes the fallback."""
    P = [dict(scene="p000", scored=[scored(i, 10.0, i, 16.0) for i in range(1, 7)], kept=[kept(i) for i in (1, 2, 3, 5, 6)], tot_extra=17.0, n_items=6)]
    P += [dict(scene=f"p{q:03d}", scored=[scored(1, 10.0, 1, 16.0)], kept=[kept(1)]) for q in range(1, 60)]
    R = build(P)
    s1, pl = R["s1"], R["plates"].set_index("scene")
    assert s1["failed_plate_ids"] == ["p000"] and s1["fallback_items"] == 6 and s1["fallback_reasons"] == {"plate_total": 5, "no_replay_row": 1}
    for a in M.ARMS:
        close(pl.loc["p000", "tot_err_" + a], 100.0 * (97.0 / 60.0 - 1.0))     # every kept item takes R0: the chain's own total
    close(R["items"].set_index(["scene", "gid"]).loc[("p000", 1), "err_C1"], 60.0)


# ------------------------------------------------------------------------------------------------------------------------------------ point 2: root main NOT TESTED
def check_main_not_tested_everything():
    Q = M.Quantities()
    s1s = {"main": {"verdict": "NOT TESTED", "words": ""}, "v3b_nom": {"verdict": "PASSED", "words": ""}}
    M.decide_not_tested(Q, s1s, None)
    q = qv(Q)
    assert all(q[f"test.{h}.label"] == "NOT TESTED" for h in ("H1", "H1F", "HA1", "HA2", "HA3", "HA4", "HA5"))
    codes = M.flag_codes()
    assert len(codes) == 13 and codes[0] == ("F1", "T2C1") and codes[4] == ("F5", "T2C1") and codes[5] == ("F1", "C1") and codes[-1] == ("F4", "C2")
    for f, x in codes:
        assert q[f"test.{f}.{x}.status"] == "not evaluated"
    assert all(q[f"test.F2.{x}.status"] == "not evaluated" for x in ("T2C1", "C1", "C2"))       # F2 reads v3b_nom and is still not evaluated
    assert q["test.ship.decision"] == "not decided" and q["test.ship.route"] == "not tested" and q["test.ship.blocked_by"] == [{"code": "H1", "reason": "NOT TESTED"}]
    assert q["test.ship.admitted_C1"] is False and q["test.ship.admitted_C2"] is False and q["test.capture.recommended"] is False and q["test.R6.label"] == "NOT TESTED"
    json.dumps(Q.q, allow_nan=False)


# ------------------------------------------------------------------------------------------------------------------------------------ point 3: fixed words and codes
def _flags(**over):
    base = {x: {"F1": "ok", "F2": "ok", "F3": "ok", "F4": "ok", "F5": "not applicable"} for x in M.FLAG_ARMS}
    base["T2C1"]["F5"] = "ok"
    for k, v in over.items():
        x, f = k.split("_")
        base[x][f] = v
    return base


def check_codes_statuses_and_blockers():
    assert M.ARM_WORDS == {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "T2R0": "T2(R0)", "T2C1": "T2(C1)", "T2C2": "T2(C2)"}
    assert M.flag_status(float("nan")) == "not evaluated" and M.flag_status(None) == "not evaluated" and M.flag_status(0.5) == "raised" and M.flag_status(0.0) == "ok"
    assert M.NOT_APPLICABLE == "not applicable" and M.NOT_EVALUATED == "not evaluated" and M.NOT_DECIDED == "not decided"
    S = M.ship_decision
    r = S("SUPPORTED", _flags(T2C1_F3="raised", T2C1_F5="not evaluated"), "SUPPORTED", "NOT SHOWN", "REVERSED", 15.0, 14.0)
    assert r["blocked_by"][:3] == [{"code": "F3 of T2(C1)", "reason": "raised"}, {"code": "F5 of T2(C1)", "reason": "not evaluated"}, {"code": "HA3", "reason": "REVERSED"}] and r["decision"] == "C1"
    assert S("INCONCLUSIVE", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)["blocked_by"] == [{"code": "H1", "reason": "INCONCLUSIVE"}]
    assert S("NOT SUPPORTED", _flags(), "NOT SHOWN", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)["blocked_by"] == [{"code": "H1", "reason": "NOT SUPPORTED"}]
    r = S("SUPPORTED", _flags(T2C1_F1="raised", C1_F2="raised", C2_F4="not evaluated"), "SUPPORTED", "NOT SHOWN", "NOT SHOWN", 15.0, 14.0)
    assert r["decision"] == "FROZEN-1" and r["blocked_by"] == [{"code": "F1 of T2(C1)", "reason": "raised"}, {"code": "F2 of C1", "reason": "raised"}]      # C2's flag is not what stops C2: HA2 is
    r = S("SUPPORTED", _flags(T2C1_F2="raised", C1_F1="raised", C2_F3="raised"), "SUPPORTED", "SUPPORTED", "NOT SHOWN", 15.0, 14.0)
    assert [b["code"] for b in r["blocked_by"]] == ["F2 of T2(C1)", "F1 of C1", "F3 of C2"]
    r = S("NOT TESTED", _flags(), "SUPPORTED", "SUPPORTED", "SUPPORTED", 15.0, 14.0)
    assert r["decision"] == "not decided" and r["blocked_by"] == [{"code": "H1", "reason": "NOT TESTED"}]
    assert S("SUPPORTED", _flags(), "SUPPORTED", "SUPPORTED", "NOT SHOWN", 15.0, 14.0)["decision"] == "FROZEN-2"
    assert S("SUPPORTED", _flags(), "SUPPORTED", "SUPPORTED", "NOT SHOWN", 15.0, 14.0)["blocked_by"] == []


def _small_main(n=12):
    P = [dict(scene=f"s{i:02d}", scored=[scored(1, 10.0, 1, 16.0 + i)], kept=[kept(1, vs=16.0 + i, vc=1.0, vp=16.0 + i)]) for i in range(n)]
    return build(P)


def check_flag5_null_share_and_not_applicable():
    R = _small_main()
    Q = M.Quantities()
    S = M.root_statistics(Q, "t", R, 200, family_clusters=False)
    q = qv(Q)
    assert q["t.changed.n_items"] == 0 and q["t.flag5.T2C1.n_changed"] == 0 and q["t.flag5.T2C1.applies"] is False and q["t.flag5.T2C1.raised"] is False
    assert q["t.flag5.T2C1.share_worse"] is None and q["t.D4.point"] is None and q["t.D4.lo"] is None and q["t.D4.hi"] is None and q["t.D4.p"] is None and q["t.D4.n"] == 0
    json.dumps(Q.q, allow_nan=False)
    Q2 = M.Quantities()
    M.decide(Q2, {"main": S, "main_abs_point": {"C1": 8.0, "C2": 16.0}}, {"main": {"verdict": "PASSED", "words": ""}}, 0, None, None)
    q2 = qv(Q2)
    assert q2["test.F5.T2C1.status"] == "not applicable" and q2["test.HA3.label"] == "NOT TESTED"
    assert all(q2[f"test.F2.{x}.status"] == "not evaluated" for x in ("T2C1", "C1", "C2"))          # no second-sensor root: F2 cannot be evaluated
    assert q2["test.H1.label"] == "SUPPORTED" and q2["test.ship.decision"] != "FROZEN-2"             # a flag not evaluated counts as raised
    assert {"code": "F2 of T2(C1)", "reason": "not evaluated"} in q2["test.ship.blocked_by"]
    assert all(q2[f"test.{f}.{x}.words"] == "" for f, x in M.flag_codes()) and q2["test.H1.words"] == "" and q2["test.ship.words"] == ""


# ------------------------------------------------------------------------------------------------------------------------------------ point 4: S7
def check_s7_no_stratum():
    P = [dict(scene="a", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0), scored(3, 10.0)], kept=[kept(1, gate="plane"), kept(2, gate="plane")]),
         dict(scene="b", scored=[scored(1, 10.0, 1, 16.0)], kept=[], tot_extra=16.0, n_items=1),                                # no replay row at all
         dict(scene="c", scored=[scored(1, 10.0, 1, 16.0), scored(2, 10.0, 2, 16.0)], kept=[kept(1, gate="plane"), kept(2, gate="carve")]),   # rows disagree about the path
         dict(scene="d", scored=[scored(1, 10.0, 1, 16.0)], kept=[kept(1, gate="carve")])]
    R = build(P)
    it = R["items"].set_index(["scene", "gid"])
    assert it.loc[("a", 3), "gate"] == "plane" and it.loc[("a", 1), "gate"] == "plane" and it.loc[("d", 1), "gate"] == "carve"      # a missed item belongs to its plate's stratum
    assert it.loc[("b", 1), "gate"] == "" and it.loc[("c", 1), "gate"] == "disagree" and it.loc[("c", 2), "gate"] == "disagree"
    Q = M.Quantities()
    M.sensitivity_rows(Q, "t", R, 200)
    q = qv(Q)
    assert q["t.S7.no_stratum"] == 3 and q["t.S7.no_stratum_plates"] == 2 and q["t.S7.n_plates_gate_conflict"] == 1          # b's item, c's two
    assert q["t.S7.plane.D1.n"] == 3 and q["t.S7.carve.D1.n"] == 1 and "t.S7.n_items_without_path" not in q


# ------------------------------------------------------------------------------------------------------------------------------------ point 5: words
def check_words_format():
    assert M.fallback_words("FALLBACK", 5) == "with 5 plates on the fallback" and M.fallback_words("FALLBACK", 1) == "with 1 plate on the fallback"
    assert M.fallback_words("PASSED", 3) == "" and M.fallback_words("NOT TESTED", 3) == ""
    s1s = {"main": {"verdict": "FALLBACK", "words": M.fallback_words("FALLBACK", 5)}, "rep2": {"verdict": "FALLBACK", "words": M.fallback_words("FALLBACK", 1)},
           "rep3": {"verdict": "PASSED", "words": ""}, "v3b_nom": {"verdict": "NOT TESTED", "words": ""}}
    assert M.words_of(s1s, ["main"]) == "with 5 plates on the fallback (main)"
    assert M.words_of(s1s, ["main", "rep2", "rep3"]) == "with 5 plates on the fallback (main); with 1 plate on the fallback (rep2)"
    assert M.words_of(s1s, ["rep3"]) == "" and M.words_of(s1s, ["v3b_nom"]) == "" and M.words_of(s1s, ["main", "v3b_nom"]) == "with 5 plates on the fallback (main)"


def _world(tmp, roots=("main", "v3b_nom"), edit=None):
    """As the M1 file's world: 30 scenes, an apple (V_g 100: v_stock 130, plane 120, carve 110) and chips (V_g 10, A 20, h 8: v_stock 40, plane 30, carve 20; cap 4 mL).  Hand-derived: R0 errors 30
    and 300 (median 165), C1 of the apple 17.4 (e_a), T2(C1) of the chips 60 (cap), so D1 = (e_a + 60) / 2 - 165 on plates without the fallback.  `edit(root, tv)` changes a root's replay rows."""
    P = [dict(scene=f"s{k:03d}", scored=[scored(1, 100.0, 1, 130.0, family="FA"), scored(2, 10.0, 2, 40.0, family="FB", name="tortilla chips")],
              kept=[kept(1, vs=130.0, vp=120.0, vc=110.0), kept(2, name="tortilla chips", vs=40.0, vp=30.0, vc=20.0, A=20.0, h=8.0)]) for k in range(30)]
    it, sc, tv = fixture(P)
    members = Path(tmp) / "prior.csv"
    members.write_text("name,j1_thk_typ,j2_thk_typ,j1_height_mm,j2_height_mm,j1_dim_mm,j2_dim_mm\n" + "".join(f"{n},2,2,10,10,50,50\n" for n in M.S2_NAMES) + "apple,,,,,,\n")
    spec = {"prior_table": str(members), "check_prior_sha": False, "roots": {}}
    for r in roots:
        t = tv.copy()
        if edit:
            t = edit(r, t)
        it.to_csv(Path(tmp) / f"{r}_items.csv", index=False)
        sc.to_csv(Path(tmp) / f"{r}_scenes.csv", index=False)
        t.to_csv(Path(tmp) / f"{r}_tv.csv", index=False)
        (Path(tmp) / f"{r}_sum.json").write_text(json.dumps({"absolute": {"FROZEN1": {"median_ape": [165.0, 0, 0]}}}))
        spec["roots"][r] = {"rows_items": f"{r}_items.csv", "rows_scenes": f"{r}_scenes.csv", "summary": f"{r}_sum.json", "replay_rows": f"{r}_tv.csv"}
    (Path(tmp) / "roots.json").write_text(json.dumps(spec))
    return Path(tmp) / "roots.json"


def _fail_apple_rows(scenes_by_root):
    def edit(root, tv):
        tv = tv.copy()
        for s in scenes_by_root.get(root, ()):
            tv.loc[(tv["scene"] == s) & (tv["chain_item_id"] == 1), "identity_pass"] = False       # the apple's row fails its identity flag: the apple takes R0
        return tv
    return edit


def _compute(tmp, edit, B=300):
    doc = M.compute(_world(tmp, edit=edit), Path(tmp) / "out", B=B, B_family=B)
    return {k: v["value"] for k, v in doc["quantities"].items()}


def check_world_words_and_s13():
    with tempfile.TemporaryDirectory() as tmp:
        q = _compute(tmp, _fail_apple_rows({"main": ["s000", "s001"], "v3b_nom": ["s000"]}))
    assert q["main.s1.verdict"] == "FALLBACK" and q["main.s1.failed_plates"] == 2 and q["v3b_nom.s1.verdict"] == "FALLBACK" and q["v3b_nom.s1.failed_plates"] == 1
    assert q["test.words.main"] == "with 2 plates on the fallback" and q["test.words.v3b_nom"] == "with 1 plate on the fallback"
    wm, wv = "with 2 plates on the fallback (main)", "with 1 plate on the fallback (v3b_nom)"
    for nm in ("H1", "H1F", "HA1", "HA2", "HA3", "HA4"):
        assert q[f"test.{nm}.words"] == wm, nm
    assert q["test.HA5.label"] == "NOT TESTED" and q["test.HA5.words"] == ""                          # nothing is computed from an arm: no words
    for f, x in M.flag_codes():
        assert q[f"test.{f}.{x}.words"] == (wv if f == "F2" else wm), (f, x)
    assert q["test.ship.words"] == wm + "; " + wv
    assert "test.R6.words" not in q and "test.S13.H1.words" not in q                                      # R1 to R6 never carry them; S13 is the analysis without the plates
    e_a = abs(120.0 ** 0.75 * 110.0 ** 0.25 / 100.0 - 1.0) * 100.0
    close(q["test.H1.point"], 45.0 - 165.0)                                                               # 28 apples at e_a, 2 at 30 (R0), 30 chips at 60: median 45; R0 165
    close(q["test.S13.H1.point"], (e_a + 60.0) / 2.0 - 165.0)                                             # S13: 28 plates: median (e_a + 60) / 2
    assert q["main.S13.n_plates_removed"] == 2 and q["test.S13.H1.point"] == q["main.S13.D1.point"] and q["test.S13.H1.lo"] == q["main.S13.D1.lo"] and q["test.S13.H1.hi"] == q["main.S13.D1.hi"]
    for nm in ("H1", "H1F", "HA1", "HA2", "HA3", "HA4"):
        assert f"test.S13.{nm}.label" in q, nm
    assert all(f"test.S13.{f}.{x}.status" in q for f, x in M.flag_codes()) and q["test.S13.ship.decision"] in ("FROZEN-2", "C1", "C2", "FROZEN-1")
    assert q["test.S13.F2.C1.status"] in ("ok", "raised") and q["test.S13.HA5.label"] == "NOT TESTED"


def check_world_main_not_tested_second_sensor_tested():
    def edit(root, tv):
        tv = tv.copy()
        if root == "main":
            tv["v_stock"] = tv["v_stock"] * 1.1                       # the replay disagrees with the published volumes on every plate of main
        return tv
    with tempfile.TemporaryDirectory() as tmp:
        q = _compute(tmp, edit, B=200)
    assert q["main.s1.verdict"] == "NOT TESTED" and q["v3b_nom.s1.verdict"] == "PASSED" and "v3b_nom.D1.point" in q and "main.D1.point" not in q
    assert q["test.H1.label"] == "NOT TESTED" and all(q[f"test.HA{i}.label"] == "NOT TESTED" for i in range(1, 6))
    assert all(q[f"test.{f}.{x}.status"] == "not evaluated" for f, x in M.flag_codes())            # F2 included, although the second sensor root was evaluated
    assert q["test.ship.decision"] == "not decided" and q["test.ship.blocked_by"] == [{"code": "H1", "reason": "NOT TESTED"}]
    assert not any(k.startswith("test.S13.") for k in q)


CHECKS = [check_planted_plate_with_a_missing_row, check_missing_non_row_item, check_total_fails_with_fewer_rows, check_main_not_tested_everything, check_codes_statuses_and_blockers,
          check_flag5_null_share_and_not_applicable, check_s7_no_stratum, check_words_format, check_world_words_and_s13, check_world_main_not_tested_second_sensor_tested]


@pytest.mark.parametrize("fn", CHECKS, ids=lambda f: f.__name__)
def test_check(fn):
    fn()


# ------------------------------------------------------------------------------------------------------------------------------------ deliberate defects: (module name, wrong version, the check that must fail)
_O = {n: getattr(M, n) for n in ("ship_decision", "flag5", "plate_gate_paths", "words_of", "decide_s13", "decide_not_tested", "flag_codes", "flag_status")}


def _no_conflict_paths(k):
    last = {}
    for s, g in zip(k["scene"].astype(str), k["gate_path"].astype(str)):
        last[s] = g
    return last, []


def _blocked_as_text(*a, **kw):
    r = _O["ship_decision"](*a, **kw)
    return dict(r, blocked_by=[f"{b['code']} {b['reason']}" for b in r["blocked_by"]])


def _no_blockers_when_not_tested(*a, **kw):
    return dict(_O["ship_decision"](*a, **kw), blocked_by=[])


def _words_without_roots(roots_s1, roots):
    return "; ".join(roots_s1[r]["words"] for r in roots if r in roots_s1 and roots_s1[r]["verdict"] == "FALLBACK")


def _flag5_zero_share(e1, e0):
    return dict(_O["flag5"](e1, e0), share_worse=0.0)


def _flag_status_old_words(lo):
    r = _O["flag_status"](lo)
    return r.replace(" ", "_")


MUTANTS = {
    "fewer_rows_send_the_whole_plate_to_the_fallback": ("plate_goes_full", lambda total_fail, n_replay, n_kept: bool(total_fail or n_replay != n_kept), check_planted_plate_with_a_missing_row),
    "kept_items_counted_from_the_replay_rows": ("kept_count", lambda n_published, n_replay: int(n_replay), check_planted_plate_with_a_missing_row),
    "missing_row_volume_left_out_of_the_stage_1_total": ("missing_rows_volume", lambda vhat, miss: 0.0, check_planted_plate_with_a_missing_row),
    "fewer_rows_do_not_fail_the_plate": ("plate_failed", lambda full, any_fb, n_replay, n_kept: bool(full or any_fb), check_missing_non_row_item),
    "plate_total_never_fails_with_fewer_rows": ("plate_goes_full", lambda total_fail, n_replay, n_kept: bool(n_replay > n_kept), check_total_fails_with_fewer_rows),
    "not_tested_ship_without_blocker": ("ship_decision", _no_blockers_when_not_tested, check_main_not_tested_everything),
    "not_tested_flags_skip_f2": ("flag_codes", lambda: [(f, x) for x in M.FLAG_ARMS for f in ("F1", "F3", "F4")], check_main_not_tested_everything),
    "not_tested_word_for_flags": ("NOT_EVALUATED", "NOT TESTED", check_main_not_tested_everything),
    "ship_decision_old_word": ("NOT_DECIDED", "NOT DECIDED", check_main_not_tested_everything),
    "blockers_as_text": ("ship_decision", _blocked_as_text, check_codes_statuses_and_blockers),
    "arm_names_without_brackets": ("ARM_WORDS", {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "T2R0": "T2R0", "T2C1": "T2C1", "T2C2": "T2C2"}, check_codes_statuses_and_blockers),
    "flag_status_with_underscores": ("flag_status", _flag_status_old_words, check_codes_statuses_and_blockers),
    "flag_5_not_applicable_word_old": ("NOT_APPLICABLE", "not_applicable", check_flag5_null_share_and_not_applicable),
    "flag_5_share_zero_when_nothing_changed": ("flag5", _flag5_zero_share, check_flag5_null_share_and_not_applicable),
    "rows_that_disagree_get_a_stratum": ("plate_gate_paths", _no_conflict_paths, check_s7_no_stratum),
    "singular_word_old": ("fallback_words", lambda verdict, k: f"with {k} plates on the fallback" if verdict == "FALLBACK" else "", check_words_format),
    "words_without_the_root_names": ("words_of", _words_without_roots, check_words_format),
    "no_words_on_labels": ("words_of", lambda roots_s1, roots: "", check_world_words_and_s13),
    "s13_is_not_the_analysis_without_the_plates": ("restricted", lambda R: R, check_world_words_and_s13),
    "s13_only_for_the_per_root_rows": ("decide_s13", lambda *a, **k: None, check_world_words_and_s13),
}


def test_baseline_has_no_failing_check_and_enough_mutants():
    assert len(MUTANTS) >= 15
    for fn in CHECKS:
        fn()


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_mutant_is_caught(name, monkeypatch):
    attr, repl, check = MUTANTS[name]
    assert hasattr(M, attr), attr
    monkeypatch.setattr(M, attr, repl)
    with pytest.raises(Exception):          # noqa: B017
        check()
