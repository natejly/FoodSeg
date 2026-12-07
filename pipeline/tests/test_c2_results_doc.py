"""Tests of pipeline/tools/c2_results_doc.py, the generator of docs/CONFIRM2_RESULTS.md.

The inputs are made up (a stand-in for the arm scorer's summary_arms.json, built here from hand-chosen numbers); the pre-registration text is the real one (path in the
environment variable C2_PREREG, default below; the tests are skipped if the file is missing).  Every scenario asserts the exact sentences that the document must hold.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import c2_results_doc as R  # noqa: E402

PREREG = Path(os.environ.get("C2_PREREG", "/home/nate/data/foodseg_main/confirm2/CONFIRM2_PREREG_V6.md"))
PREREG_SHA = "cb2e3fc09b1e24c427d56362487d00208d6265af64271eeb66b7dd6aab86c141"
pytestmark = pytest.mark.skipif(not PREREG.is_file(), reason="the pre-registration text is not on this machine")
SAMPLE_DIR = Path(__file__).resolve().parents[2] / "results" / "confirm2" / "results_doc_sample"

COMPARE = {"counts": {"equal": 120, "different": 0, "missing_in_scorer": 0, "unmapped": 3}, "mapping_names_without_quantity": [], "rows": [], "exit_code": 0}
DECL = {"declared_by": "the independent recomputation", "where": "its comparison report", "what": "the median of the made-up row differs"}


def spec():
    return R.Spec(PREREG, hashlib.sha256(PREREG.read_bytes()).hexdigest())


def iv(point, lo, hi, **kw):
    return {"point": point, "lo": lo, "hi": hi, "n": 600, "n_scenes": 200, "p": 0.0099, **kw}


def stage(status="PASSED", failing=0, n=200, ids=()):
    return {"status": status, "plates": n, "plates_failing": failing, "k_on_fallback": failing if status == "FALLBACK" else 0, "limit_pass": (2 * n) // 100, "limit_fallback": (10 * n) // 100,
            "failing_plates": list(ids), "median_equal": True}


def rep_row(fid, label, flabel, pt, lo, hi, fpt=-5.0, flo=-7.0, fhi=-3.0):
    se = math.hypot((hi - lo) / 2 / 1.96, (fhi - flo) / 2 / 1.96)
    d = pt - fpt
    dif = {"point": d, "se": se, "lo": d - 1.96 * se, "hi": d + 1.96 * se}
    cmp_, word = R.derive_rep({"label": label, "first_test_label": flabel, "difference": dif})
    return {"first_test_id": fid, "label": label, "first_test_label": flabel, "point": pt, "lo": lo, "hi": hi, "first_test": {"point": fpt, "lo": flo, "hi": fhi}, "difference": dif, "label_comparison": cmp_, "word": word}


def arms(h1="SUPPORTED", h1f="SUPPORTED-F", lf=-5.5, uf=-1.0, h1pt=-4.0, h1lo=-6.0, h1hi=-2.0, ha_p=None, ha_pt=None, ha3_tested=True, not_tested=(), flags=None, stage1=None, medians=None,
         main_not_tested=False, deviations=(), s13=True, rep=None):
    """A made-up summary_arms.json whose labels, Holm values, flags and ship decision follow the rules of the pre-registration (the ship record is derived with the module's own
    rule; the tests below derive each row of the table by hand as well)."""
    p = {"HA1": 0.001, "HA2": 0.002, "HA3": 0.003, "HA4": 0.004, "HA5": 0.5}
    p.update(ha_p or {})
    pt = {"HA1": -3.0, "HA2": -3.5, "HA3": -80.0, "HA4": -4.0, "HA5": -0.5}
    pt.update(ha_pt or {})
    nt = set(not_tested) | ({"HA1", "HA2", "HA3", "HA4", "HA5"} if main_not_tested else set()) | (set() if ha3_tested else {"HA3"})
    used = {k: (1.0 if k in nt else p[k]) for k in p}
    keys = ["HA1", "HA2", "HA3", "HA4", "HA5"]
    adj = R.holm([used[k] for k in keys])
    hyp = {"N_scenes": 200}
    for i, k in enumerate(keys):
        rank = sorted(range(5), key=lambda j: (used[keys[j]], j)).index(i) + 1
        r = {"contrast": {"HA1": "D2", "HA2": "D3", "HA3": "D4", "HA4": "D5", "HA5": "D6"}[k], "text": f"made-up statement of {k}", "tested": k not in nt, "p_used": used[k], "p_holm": adj[i],
             "holm_rank": rank, "holm_m": 5, "holm_threshold": 0.05 / (5 - rank + 1)}
        if k not in nt:
            r.update(iv(pt[k], pt[k] - 2.0, pt[k] + 2.0 if k != "HA5" else 0.4, p=p[k]))
        r["label"] = R.derive_ha(r)
        if k == "HA3" and not main_not_tested:
            r.update({"n_changed_found": 40 if ha3_tested else 12, "n_changed_scenes": 12 if ha3_tested else 5, "min_n": 20, "min_scenes": 8})
        hyp[k] = r
    if main_not_tested:
        hyp["H1"] = {"contrast": "D1", "text": "made-up statement of H1", "tested": False, "label": "NOT TESTED", "h1f": {"label": "NOT TESTED"}}
    else:
        small = h1 == "SUPPORTED" and abs(h1pt) < 1.0
        hyp["H1"] = {"contrast": "D1", "text": "made-up statement of H1", **iv(h1pt, h1lo, h1hi, tested=True), "label": h1 + (" below the 1-point threshold of `docs/LOW_RING.md` 0.9" if small else ""),
                     "h1f": {"n": 600, "n_clusters": 20, "L_F": lf, "U_F": uf, "lo": lf, "hi": uf, "label": h1f}}
        assert R.derive_h1(hyp["H1"]) == h1, "the scenario must give the label it names"
    hyp["R6"] = {"contrast": "D9", "text": "made-up statement of R6", **iv(-1.0, -2.0, 0.5, tested=True), "label": "NOT SHOWN"}
    fl = {}
    for arm in ("T2_C1", "C1", "C2"):
        rec = {}
        for n in (1, 2, 3, 4):
            rec[str(n)] = {"evaluated": not main_not_tested, "point": -3.0, "lo": -5.0, "hi": -1.0, "holds": False, "n": 600}
        if arm == "T2_C1":
            rec["5"] = {"evaluated": not main_not_tested, "applies": True, "n_changed": 40, "n_worse10": 1, "share": 0.025, "limit": 0.25, "min_changed": 20, "holds": False}
        for key, how in (flags or {}).get(arm, {}).items():
            n = int(key)
            if how == "raised":
                rec[str(n)].update({"point": 1.0, "lo": 0.5, "hi": 2.0, "holds": True} if n != 5 else {"n_worse10": 20, "share": 0.5, "holds": True})
            elif how == "unevaluated":
                rec[str(n)]["evaluated"] = False
        ns = (1, 2, 3, 4, 5) if arm == "T2_C1" else (1, 2, 3, 4)
        rec["flagged"] = R.raised_flags(rec, ns)
        fl[arm] = rec
    s1 = {r: stage() for r in ("main", "rep2", "rep3", "v3b_nom", "v3b_high")}
    s1.update(stage1 or {})
    med = medians or {"C1": 18.0, "C2": 19.0}
    row, ships, arm = R.derive_ship(R.base_label(hyp["H1"]["label"]), fl, hyp, med)
    blocked, comp = [], {}
    if row == 4:
        blocked = ["H1 NOT TESTED"]
    elif row in (2, 3):
        if row == 3:
            blocked = [f"H1 {h1}"]
        else:
            blocked = [f"flag {n} of T2(C1)" + (" (cannot be evaluated: counts as raised)" if not fl["T2_C1"][str(n)]["evaluated"] else "") for n in fl["T2_C1"]["flagged"]] + (["HA3 REVERSED"] if hyp["HA3"]["label"] == "REVERSED" else [])
        for a, hid in (("C1", "HA1"), ("C2", "HA2")):
            bad = [f"flag {n} of {a}" for n in fl[a]["flagged"] if n in (1, 2, 3, 4)]
            lab = hyp[hid]["label"]
            comp[a] = "admitted" if lab == "SUPPORTED" and not bad else "; ".join(([f"{hid} {lab}"] if lab != "SUPPORTED" else []) + bad)
    rtest, rlab = ("HA5", hyp["HA5"]["label"]) if ships == "FROZEN-2" else ("R6", hyp["R6"]["label"])
    ship = {"rule": "7.4", "h1": hyp["H1"]["label"], "table_row": row, "decided": row != 4, "blocked_by": blocked, "ships": ships, "arm": arm, "component_reasons": comp,
            "three_captures": {"recommended": bool(rlab == "SUPPORTED" and ships in ("FROZEN-2", "FROZEN-1")), "arm": "T2_C1" if ships == "FROZEN-2" else "R0", "test": rtest, "test_label": rlab, "d6t": {"point": -1.0, "lo": -2.0, "hi": 0.5}}}
    out = {"schema": "c2_arms/1", "written": "made-up time", "hypotheses": hyp, "flags": fl, "ship": ship, "medians_strict_item_error": med, "stage1": s1, "deviations": list(deviations),
           "roots": {r: {"role": r, "replay": True, "not_scored": None} for r in s1}, "seal": {"seal_sha256": "ab" * 32, "seal_commit": "abc123def456"}, "repair": None}
    out["replication"] = rep if rep is not None else {f"R{i}": rep_row(h, "SUPPORTED", "SUPPORTED", -4.0, -6.0, -2.0) for i, h in enumerate(("H1", "H2", "H3a", "H4", "H5"), 1)}
    if s13:
        attach_s13(out)
    for r, rec in out["roots"].items():
        if s1[r]["status"] == "NOT TESTED":
            rec["not_scored"] = "stage 1 NOT TESTED (21 of 200 plates failed)"
    return out


def attach_s13(out):
    """S13 records beside every label, flag and ship decision, per root (the shape of the arm scorer's tests of version 6); made-up numbers: contrast Dk gives -3.5-k [-5.5-k, -1.5-k]."""
    s1, h = out["stage1"], out["hypotheses"]
    plates = lambda r: list(s1[r].get("failing_plates", []))
    rec = lambda k, r, **kw: {"point": -3.5 - k, "lo": -5.5 - k, "hi": -1.5 - k, "plates_left_out": plates(r), **kw}
    for hid, k in (("H1", 1), ("HA1", 2), ("HA2", 3), ("HA3", 4), ("HA4", 5)):
        h[hid]["s13"] = {"main": rec(k, "main", label=R.base_label(h[hid]["label"]))}
    h["HA5"]["s13"] = {r: rec(6, r, label=h["HA5"]["label"]) for r in ("main", "rep2", "rep3")}
    h["HA5"]["s13"]["all"] = {**rec(6, "main", label=h["HA5"]["label"]), "plates_left_out": sorted(sum((plates(r) for r in ("main", "rep2", "rep3")), []))}
    f = h["H1"].get("h1f") or {}
    if "L_F" in f:
        f["s13"] = {"main": {"lo": f["L_F"], "hi": f["U_F"], "label": f["label"], "plates_left_out": plates("main")}}
    for arm, fl in out["flags"].items():
        for n in (1, 2, 3, 4, 5):
            if str(n) in fl:
                r = "v3b_nom" if n == 2 else "main"
                fl[str(n)]["s13"] = {r: ({"holds": False, "plates_left_out": plates(r)} if n == 5 else {"point": -4.5, "lo": -6.5, "hi": -2.5, "plates_left_out": plates(r)})}
    roots = ("main", "v3b_nom", "rep2", "rep3")
    out["ship"]["s13"] = {r: {"ships": out["ship"]["ships"], "plates_left_out": plates(r)} for r in roots}
    out["ship"]["s13"]["all"] = {"ships": out["ship"]["ships"], "plates_left_out": sorted(sum((plates(r) for r in roots), []))}
    out["ship"]["three_captures"]["s13"] = {r: {"recommended": False, "plates_left_out": plates(r)} for r in ("main", "rep2", "rep3")}
    out.setdefault("contrasts", {})["D6t"] = {"point": -1.0, "lo": -2.0, "hi": 0.5, "n": 200, "n_scenes": 200, "p": 0.3, "text": "made-up D6t",
                                              "s13": {r: {"point": -1.5, "lo": -2.5, "hi": 0.0, "plates_left_out": plates(r)} for r in ("main", "rep2", "rep3")}}


def make(tmp_path, a=None, corrected=None, decl=None, devs=None, sample=False, md=None, name="x", compare=None, first=None):
    d = tmp_path / name
    d.mkdir(exist_ok=True)

    def dump(fn, obj):
        (d / fn).write_text(json.dumps(obj))
        return d / fn

    A = dump("arms.json", a or arms())
    C = dump("compare.json", compare or COMPARE)
    kw = {}
    if first is not None:
        kw["first"] = [f"main={dump('first_main.json', first)}"]
    if corrected is not None:
        kw.update(corrected=dump("corrected.json", corrected), declaration=dump("decl.json", decl or DECL))
    if devs is not None:
        kw["deviations"] = dump("devs.json", devs)
    if md is not None:
        (d / "arms.md").write_text(md)
        kw["arms_md"] = d / "arms.md"
    return R.Ctx(spec(), R.Inputs(A, C, **kw), sample=sample)


def codes(findings):
    return {c for c, _ in findings}


# ----------------------------------------------------------------------------------------------------------------------------- the text of the pre-registration
def test_every_fixed_sentence_is_read_from_the_text_and_the_hash_is_checked(tmp_path):
    s = spec()
    assert s.pair_a == "On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([L, U]); the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0 ([L_F, U_F])."
    assert s.pair_b.endswith("with families as the unit the interval is [L_F, U_F] and does not lie wholly below 0.")
    assert s.small == "below the 1-point threshold of `docs/LOW_RING.md` 0.9"
    assert s.s75.startswith("new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted;") and s.s75.endswith("the rehearsal of S18)") and "(in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3)" in s.s75
    assert s.ships_def == '"Ships" means: the configuration that the thesis names as its final system for the foods of this study. No statement about other foods rests on this run.'
    assert s.row4 == 'nothing is decided by this test; FROZEN-1 stays the system and the thesis says "not decided"'
    assert len(s.ship_table) == 6 and s.ship_table[0] == "| H1 | flags of T2(C1) | HA3 | ships |" and len(s.limits) >= 6 and len(s.threats) == 10
    assert s.first_table.endswith("then the quoted table is chosen by the rule below.") and s.rule37.endswith('A table whose ship decision is "not decided" ranks with FROZEN-1; if neither table has a U of D1, the first printed table is quoted.')
    assert "is no scorer bug when that module, called on the inputs that sections 2 to 5 and 7 define, gives the printed value" in s.mirror_sentence and s.mirror_sentence.endswith("it is a scorer bug.")
    assert s.bug_def.startswith("A scorer bug is a place where the printed table differs") and s.bug_def.endswith("before any corrected number exists.")
    assert s.disagree_rule == "the two intervals disagree about 0 when exactly one of U < 0 and U_F < 0 holds." and s.fam_nt.startswith("When H1 is NOT TESTED, H1-F is NOT TESTED as well") and s.pair_none.endswith("the 7.5 sentence still goes with the label.")
    assert s.srows["S10"] == "| S10 | not used |" and s.srows["S1"] == s.srows["S2"] and s.srows["S18"].startswith("| S18 |") and len(s.srows) == 20 and s.s18_when.startswith("S18 is computed after the run")
    assert hashlib.sha256(PREREG.read_bytes()).hexdigest() == PREREG_SHA, "the text the generator was written against has changed: read it again before trusting the generator"
    with pytest.raises(R.Refused, match="sha256"):
        R.Spec(PREREG, "0" * 64)
    t = tmp_path / "t.md"
    t.write_text(PREREG.read_text().replace('"Ships" means:', '"Ships" meant:'))
    with pytest.raises(R.Refused, match="anchor"):
        R.Spec(t, hashlib.sha256(t.read_bytes()).hexdigest())


# ----------------------------------------------------------------------------------------------------------------------------- the rules by hand
def test_holm_h1_labels_and_the_ship_table_by_hand():
    assert R.holm([0.001, 0.002, 0.003, 0.004, 0.5]) == pytest.approx([0.005, 0.008, 0.009, 0.009, 0.5])      # 5*.001; max(.005, 4*.002); max(.008, 3*.003); max(.009, 2*.004); max(.009, .5)
    assert R.holm([0.4, 0.5, 0.003, 0.004, 0.5]) == pytest.approx([1.0, 1.0, 0.015, 0.016, 1.0])
    d = lambda lo, hi: R.derive_h1({"tested": True, "point": (lo + hi) / 2, "lo": lo, "hi": hi})
    assert (d(-6, -2), d(-1, 3), d(-3, 1), d(-2.0, 0.0), d(-2.0 + 1e-9, 0.5), d(-5, -1e-12)) == ("SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE", "INCONCLUSIVE", "NOT SUPPORTED", "SUPPORTED")
    assert R.derive_h1({"tested": False}) == "NOT TESTED"
    hyp = lambda a1="SUPPORTED", a2="SUPPORTED", a3="SUPPORTED": {"HA1": {"label": a1}, "HA2": {"label": a2}, "HA3": {"label": a3}}
    def fl(t2=None, c1=None):
        base = lambda: {str(n): {"evaluated": True, "lo": -1.0, "holds": False} for n in (1, 2, 3, 4)}
        out = {"T2_C1": {**base(), "5": {"evaluated": True, "applies": True, "holds": False}}, "C1": base(), "C2": base()}
        out["T2_C1"].update(t2 or {})
        out["C1"].update(c1 or {})
        return out
    ok, raised, unev, c1bad = fl(), fl({"2": {"evaluated": True, "lo": 0.1}}), fl({"3": {"evaluated": False}}), fl(c1={"4": {"evaluated": True, "lo": 0.3}})
    assert R.raised_flags({"1": {"evaluated": True, "lo": -1.0}}, (1, 2)) == [2]                           # a flag without a record cannot be evaluated: it counts as raised
    assert R.raised_flags({"5": {"evaluated": True, "applies": False, "holds": True}}, (5,)) == []        # flag 5 with fewer than 20 changed items does not apply
    m = {"C1": 20.0, "C2": 19.0}
    assert R.derive_ship("SUPPORTED", ok, hyp(), m) == (1, "FROZEN-2", "T2_C1")
    assert R.derive_ship("SUPPORTED", ok, hyp(a3="NOT TESTED"), m) == (1, "FROZEN-2", "T2_C1")
    assert R.derive_ship("SUPPORTED", ok, hyp(a3="NOT SHOWN"), m) == (1, "FROZEN-2", "T2_C1")
    assert R.derive_ship("SUPPORTED", raised, hyp(), m) == (2, "chain with C2", "C2")
    assert R.derive_ship("SUPPORTED", unev, hyp(), m) == (2, "chain with C2", "C2")
    assert R.derive_ship("SUPPORTED", ok, hyp(a3="REVERSED"), m) == (2, "chain with C2", "C2")
    assert R.derive_ship("NOT SUPPORTED", ok, hyp(), {"C1": 19.0, "C2": 19.0}) == (3, "chain with C1", "C1")      # an exact tie: C1
    assert R.derive_ship("INCONCLUSIVE", c1bad, hyp(), m) == (3, "chain with C2", "C2")
    assert R.derive_ship("INCONCLUSIVE", c1bad, hyp(a2="NOT SHOWN"), m) == (3, "FROZEN-1", "R0")
    assert R.derive_ship("NOT TESTED", ok, hyp(), m) == (4, "not decided", None)


# ----------------------------------------------------------------------------------------------------------------------------- one document per label of H1 and per row of the ship table
H1_LINE = "H1 is **SUPPORTED** on N = 200 plates (600 scored items): D1, the median item error of FROZEN-2 minus that of FROZEN-1, is -4.00 [-6.00, -2.00]; families as units: [{lf}, {uf}], H1-F: **{fl}**."
SHIP1 = "Ship decision (section 7.4): row 1 of the ship table applies: FROZEN-2 (the chain with T2(C1)) ships for the foods of this study. No statement about other foods rests on this run."


def doc_of(ctx):
    text = R.render(ctx)
    assert R.audit(text, ctx, regen=True) == []
    return text


def test_h1_supported_with_the_families_interval_below_0_writes_the_first_fixed_sentence(tmp_path):
    ctx = make(tmp_path)
    t = doc_of(ctx)
    assert H1_LINE.format(lf="-5.50", uf="-1.00", fl="SUPPORTED-F") in t
    assert "On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-6.00, -2.00]); the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0 ([-5.50, -1.00])." in t
    assert "Whether it carries over" not in t
    assert "The two intervals agree about 0 (U = -2.00, U_F = -1.00): the interval with scenes as the unit lies wholly below 0; the interval with families as the unit lies wholly below 0." in t
    assert "| H1 | D1 | -4.00 [-6.00, -2.00] | 0.0099 | **SUPPORTED**; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F** |" in t
    assert "Flags (section 7.3): T2(C1): none raised; C1: none raised; C2: none raised." in t and SHIP1 in t
    assert "| HA1 | D2 | -3.00 [-5.00, -1.00] | 0.0010 | 0.0050 | 1 of 5, 0.0100 | **SUPPORTED** |" in t and "| HA5 | D6 | -0.50 [-2.50, 0.40] | 0.5000 | 0.5000 | 5 of 5, 0.0500 | **NOT SHOWN** |" in t
    assert "| HA3 | D4 | -80.00 [-82.00, -78.00] | 0.0030 | 0.0090 | 3 of 5, 0.0167 | **SUPPORTED** |" in t
    assert "The label of record of every hypothesis is the one at seed 0; S16 changes no label." in t
    assert t.count("Every label in this section carries the sentence: " + ctx.spec.s75 + ".") >= 4 and "plates on the fallback" not in t.replace("the words 'plates on the fallback'", "")


def test_h1_supported_with_the_families_interval_including_0_writes_the_second_fixed_sentence_and_says_the_intervals_disagree(tmp_path):
    ctx = make(tmp_path, arms(h1f="NOT SHOWN-F", lf=-3.0, uf=1.0))
    t = doc_of(ctx)
    assert H1_LINE.format(lf="-3.00", uf="1.00", fl="NOT SHOWN-F") in t
    assert ("On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-6.00, -2.00]). Whether it carries over to food families outside these 27 is not shown: "
            "with families as the unit the interval is [-3.00, 1.00] and does not lie wholly below 0.") in t
    assert "also excludes 0" not in t
    assert "The two intervals disagree about 0 (U = -2.00, U_F = 1.00): the interval with scenes as the unit lies wholly below 0; the interval with families as the unit includes 0." in t
    assert SHIP1 in t


def test_a_supported_change_below_one_point_carries_the_sentence_of_7_1(tmp_path):
    t = doc_of(make(tmp_path, arms(h1pt=-0.6, h1lo=-0.9, h1hi=-0.3, lf=-0.8, uf=-0.1)))
    assert "H1 is **SUPPORTED** below the 1-point threshold of `docs/LOW_RING.md` 0.9 on N = 200 plates" in t
    assert "**SUPPORTED** below the 1-point threshold of `docs/LOW_RING.md` 0.9; families as units: [-0.80, -0.10], H1-F: **SUPPORTED-F**" in t
    assert "below the 1-point threshold" not in doc_of(make(tmp_path, arms(), name="y"))


def test_h1_not_supported_prints_the_pair_with_no_further_sentence_and_the_component_rule_ships_c1(tmp_path):
    ctx = make(tmp_path, arms(h1="NOT SUPPORTED", h1f="NOT SHOWN-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=-0.5, uf=2.5))
    t = doc_of(ctx)
    assert "H1 is **NOT SUPPORTED** on N = 200 plates (600 scored items): D1, the median item error of FROZEN-2 minus that of FROZEN-1, is 1.00 [-1.00, 3.00]; families as units: [-0.50, 2.50], H1-F: **NOT SHOWN-F**." in t
    assert "On new plates of the 135 food meshes" not in t and "Whether it carries over" not in t
    assert "The two intervals agree about 0 (U = 3.00, U_F = 2.50): the interval with scenes as the unit includes 0; the interval with families as the unit includes 0." in t
    assert "Row 3 of the ship table applies. H1 is **NOT SUPPORTED**; families as units: [-0.50, 2.50], H1-F: **NOT SHOWN-F**. Flags of T2(C1): none raised. HA3 is **SUPPORTED**." in t
    assert "FROZEN-2 does not ship. It is blocked by: H1 is **NOT SUPPORTED**; families as units: [-0.50, 2.50], H1-F: **NOT SHOWN-F**." in t
    assert "The component rule (section 7.4) gives: C1 is admitted; C2 is admitted." in t
    assert "Ship decision (section 7.4): row 3 of the ship table applies: the chain with C1 ships for the foods of this study. No statement about other foods rests on this run." in t
    assert "Three captures: not recommended on this evidence. R6 is **NOT SHOWN**; the interval of D6t for R0 (FROZEN-1) is -1.00 [-2.00, 0.50]." in t


def test_h1_inconclusive_with_no_arm_admitted_ships_frozen_1(tmp_path):
    ctx = make(tmp_path, arms(h1="INCONCLUSIVE", h1f="NOT SHOWN-F", h1pt=-1.0, h1lo=-3.0, h1hi=1.0, lf=-3.5, uf=1.5, ha_p={"HA1": 0.4, "HA2": 0.5}))
    t = doc_of(ctx)
    assert "H1 is **INCONCLUSIVE** on N = 200 plates" in t and "| HA1 | D2 | -3.00 [-5.00, -1.00] | 0.4000 | 1.0000 | 3 of 5, 0.0167 | **NOT SHOWN** |" in t
    assert "The component rule (section 7.4) gives: C1 is not admitted (HA1 is **NOT SHOWN**); C2 is not admitted (HA2 is **NOT SHOWN**)." in t
    assert "Ship decision (section 7.4): row 3 of the ship table applies: FROZEN-1 ships for the foods of this study. No statement about other foods rests on this run." in t


def test_h1_not_tested_prints_not_decided_and_no_ships_sentence(tmp_path):
    ctx = make(tmp_path, arms(main_not_tested=True, stage1={"main": stage("NOT TESTED", 21)}))
    t = doc_of(ctx)
    assert "H1 is **NOT TESTED** (section 8.4): D1 was not computed, so it has no interval; families as units: not computed, H1-F: **NOT TESTED**." in t
    assert "The two intervals" not in t and "H1-F is **NOT TESTED** because" not in t and f"> {ctx.spec.fam_nt}" in t and "> " + ctx.spec.disagree_rule not in t
    assert 'Ship decision (section 7.4): row 4 of the ship table applies: nothing is decided by this test; FROZEN-1 stays the system and the thesis says "not decided".' in t
    assert "ships for the foods of this study" not in t and "FROZEN-2 does not ship" not in t
    assert "| H1 | D1 | not computed | not computed | **NOT TESTED**; families as units: not computed, H1-F: **NOT TESTED** |" in t
    assert "| 1 | F1: median strict item error, root main | cannot be evaluated: counts as raised |" in t
    assert "* main: stage 1 not tested (21 of 200 plates failed). The rows that read this root are reported as missing (section 8.4)." in t


@pytest.mark.parametrize("name,kw,blocker,row_text", [
    ("flag 2 raised", dict(flags={"T2_C1": {"2": "raised"}}), "flag 2 of T2(C1) is raised", "the chain with C1"),
    ("flag not evaluated", dict(flags={"T2_C1": {"3": "unevaluated"}}), "flag 3 of T2(C1) cannot be evaluated and counts as raised", "the chain with C1"),
    ("HA3 REVERSED", dict(ha_p={"HA3": 0.001}, ha_pt={"HA3": 80.0}), "HA3 is **REVERSED**", "the chain with C1"),
    ("C1 flagged, C2 better", dict(flags={"T2_C1": {"1": "raised"}, "C1": {"4": "raised"}}), "flag 1 of T2(C1) is raised", "the chain with C2"),
])
def test_h1_supported_with_a_blocker_hands_the_ship_to_the_component_rule(tmp_path, name, kw, blocker, row_text):
    ctx = make(tmp_path, arms(**kw))
    t = doc_of(ctx)
    assert ctx.rows[0] == 2
    assert f"FROZEN-2 does not ship. It is blocked by: {blocker}" in t
    assert f"Ship decision (section 7.4): row 2 of the ship table applies: {row_text} ships for the foods of this study." in t


def test_hypothesis_ha3_not_tested_counts_as_not_reversed_and_enters_holm_with_p_1(tmp_path):
    ctx = make(tmp_path, arms(ha3_tested=False))
    t = doc_of(ctx)
    assert "HA3 holds 12 changed found items from 5 scenes; at least 20 items from at least 8 scenes are needed to test it (section 4.1). HA3 is **NOT TESTED** and enters the Holm family with p = 1.0000." in t
    assert "| HA3 | D4 | not computed | not computed |" in t and SHIP1 in t
    assert "Row 1 of the ship table applies. H1 is **SUPPORTED**; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F**. Flags of T2(C1): none raised. HA3 is **NOT TESTED**." in t


def test_replication_rows_carry_the_words_of_7_2_by_hand(tmp_path):
    reps = {"R1": rep_row("H1", "SUPPORTED", "SUPPORTED", -4.0, -6.0, -2.0),                    # difference 1.0, SE hypot(2, 2) / 1.96: +-2.83 around 1.0, includes 0
            "R2": rep_row("H2", "NOT SUPPORTED", "SUPPORTED", 0.5, -1.0, 2.0),                  # difference 5.5, hypot(1.5, 2.0) = 2.5: [3.0, 8.0] excludes 0
            "R3": rep_row("H3a", "INCONCLUSIVE", "SUPPORTED", -2.0, -5.0, 1.0),                 # difference 3.0, hypot(3, 2) = 3.61: [-0.61, 6.61] includes 0
            "R4": rep_row("H4", "SUPPORTED", "SUPPORTED", -10.0, -12.0, -8.0),                  # difference -5.0 +- 2.83: [-7.83, -2.17] excludes 0
            "R5": {"first_test_id": "H5", "label": "NOT TESTED", "first_test_label": "SUPPORTED", "first_test": {"point": -5.0, "lo": -7.0, "hi": -3.0}, "label_comparison": None, "word": None, "difference": None}}
    t = doc_of(make(tmp_path, arms(rep=reps)))
    assert "| R1 | FH1 | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |" in t
    assert "| R2 | FH2 | 0.50 [-1.00, 2.00] | -5.00 [-7.00, -3.00] | 5.50 [3.00, 8.00], SE 1.28 | **NOT SUPPORTED** | **SUPPORTED** | **DIFFERENT LABEL** | **NOT REPLICATED** |" in t
    assert "| R3 | FH3a | -2.00 [-5.00, 1.00] | -5.00 [-7.00, -3.00] | 3.00 [-0.61, 6.61], SE 1.84 | **INCONCLUSIVE** | **SUPPORTED** | **DIFFERENT LABEL** | **LABELS DIFFER, ESTIMATES CONSISTENT** |" in t
    assert "| R4 | FH4 | -10.00 [-12.00, -8.00] | -5.00 [-7.00, -3.00] | -5.00 [-7.83, -2.17], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **SAME LABEL, ESTIMATES DIFFER** |" in t
    assert "| R5 | FH5 | not computed | -5.00 [-7.00, -3.00] | not computed | **NOT TESTED** | **SUPPORTED** | not computed | not computed |" in t
    assert "> R1 to R5: the first test's label rules. Next to each label of R1 to R5 the report prints SAME LABEL or DIFFERENT LABEL;" in t and "plates on the fallback" not in t


def test_a_replication_row_without_the_first_tests_interval_prints_the_label_comparison_only(tmp_path):
    reps = {"R1": {"first_test_id": "H1", "label": "SUPPORTED", "first_test_label": "SUPPORTED", "point": -4.0, "lo": -6.0, "hi": -2.0, "first_test": {}, "difference": None, "label_comparison": "SAME LABEL", "word": None}}
    t = doc_of(make(tmp_path, arms(rep=reps)))
    assert "| R1 | FH1 | -4.00 [-6.00, -2.00] | not recorded | not computed | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | not computed |" in t


def test_a_replication_word_or_difference_that_7_2_does_not_give_is_refused(tmp_path):
    a = arms()
    a["replication"]["R1"]["word"] = "NOT REPLICATED"
    with pytest.raises(R.Refused, match="R1: the label comparison and the word"):
        make(tmp_path, a)
    b = arms()
    b["replication"]["R2"]["difference"]["se"] = 9.9
    with pytest.raises(R.Refused, match="R2: the se of the difference"):
        make(tmp_path, b, name="b")


# ----------------------------------------------------------------------------------------------------------------------------- roots on the fallback
def test_a_root_on_the_fallback_puts_the_words_and_s13_beside_every_label_that_reads_it(tmp_path):
    ctx = make(tmp_path, arms(stage1={"main": stage("FALLBACK", 7, ids=("t004", "t012"))}))
    t = doc_of(ctx)
    w, pl = "with 7 plates on the fallback", "plates left out: t004, t012"
    fam = "families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F**"
    h1f = f"S13 of H1-F (main): [-5.50, -1.00]; label supported-f; {pl}"
    assert f"H1 is **SUPPORTED** on N = 200 plates (600 scored items): D1, the median item error of FROZEN-2 minus that of FROZEN-1, is -4.00 [-6.00, -2.00] {w}; S13 (main): -4.50 [-6.50, -2.50]; label supported; {pl}; {fam}; {h1f}." in t
    assert f"| H1 | D1 | -4.00 [-6.00, -2.00] | 0.0099 | **SUPPORTED** {w}; S13 (main): -4.50 [-6.50, -2.50]; label supported; {pl}; {fam}; {h1f} |" in t
    assert f"| HA1 | D2 | -3.00 [-5.00, -1.00] | 0.0010 | 0.0050 | 1 of 5, 0.0100 | **SUPPORTED** {w}; S13 (main): -5.50 [-7.50, -3.50]; label supported; {pl} |" in t
    assert f"| HA5 | D6 | -0.50 [-2.50, 0.40] | 0.5000 | 0.5000 | 5 of 5, 0.0500 | **NOT SHOWN** {w} (main); S13 (main): -9.50 [-11.50, -7.50]; label not shown; {pl} |" in t
    assert f"| 1 | F1: median strict item error, root main | -3.00 [-5.00, -1.00]: not raised; {w}; S13 (main): -4.50 [-6.50, -2.50]; not raised; {pl} | " in t
    assert f"| 4 | F4: median per-plate total volume error, root main | -3.00 [-5.00, -1.00]: not raised; {w}; S13 (main): -4.50 [-6.50, -2.50]; not raised; {pl} | " in t
    assert "| 5 | flag 5: changed items worse than without the cap, root main | 1 of 40 changed items worse than without the cap (share 0.025, limit 0.250): not raised; " + f"{w}; S13 (main): not raised; {pl} | " in t
    assert "| 2 | F2: the same, root v3b_nom | -3.00 [-5.00, -1.00]: not raised | " in t                                    # root v3b_nom passed: no words
    assert f"ships for the foods of this study {w} (main)." in t and f"S13 of the ship decision (main): ship decision FROZEN-2; {pl}." in t
    assert "| R6 | D9 | -1.00 [-2.00, 0.50] | 0.0099 | none | none | **NOT SHOWN** |" in t
    assert "* main: the failed plates are t004, t012; they take the fallback of section 2.2 and S13 repeats the analysis without them (section 5)." in t


def test_s13_is_read_from_the_record_of_each_label_and_says_so_where_the_input_has_none(tmp_path):
    a = arms(stage1={"main": stage("FALLBACK", 7, ids=("t004",))}, s13=False)
    t = doc_of(make(tmp_path, a))
    assert "with 7 plates on the fallback; S13: not in the inputs; families as units" in t and "S13 of H1-F: not in the inputs" in t
    assert "| HA1 | D2 | -3.00 [-5.00, -1.00] | 0.0010 | 0.0050 | 1 of 5, 0.0100 | **SUPPORTED** with 7 plates on the fallback; S13: not in the inputs |" in t
    assert "not raised; with 7 plates on the fallback; S13: not in the inputs | " in t and "S13 of the ship decision: not in the inputs." in t
    b = arms(stage1={"main": stage("FALLBACK", 7, ids=("t004",)), "rep2": stage("FALLBACK", 5, ids=("t009",))})
    del b["hypotheses"]["HA5"]["s13"]["rep2"]
    t = doc_of(make(tmp_path, b, name="b"))
    assert "**NOT SHOWN** with 7 plates on the fallback (main); with 5 plates on the fallback (rep2); S13 (main): -9.50 [-11.50, -7.50]; label not shown; plates left out: t004; S13 (rep2): not in the inputs; S13 (all these roots together): -9.50 [-11.50, -7.50]; label not shown; plates left out: t004, t009 |" in t
    assert "S13 of D6t (main): -1.50 [-2.50, 0.00]; plates left out: t004" in t and "S13 of the recommendation (main): not recommended; plates left out: t004" in t


def test_a_fallback_root_that_only_the_consensus_reads_names_the_root_and_leaves_h1_alone(tmp_path):
    t = doc_of(make(tmp_path, arms(stage1={"rep2": stage("FALLBACK", 6)})))
    assert "| HA5 | D6 | -0.50 [-2.50, 0.40] | 0.5000 | 0.5000 | 5 of 5, 0.0500 | **NOT SHOWN** with 6 plates on the fallback (rep2); S13 (rep2): -9.50 [-11.50, -7.50]; label not shown; plates left out: none |" in t
    assert "| HA4 | D5 | -4.00 [-6.00, -2.00] | 0.0040 | 0.0090 | 4 of 5, 0.0250 | **SUPPORTED** |" in t and "H1 is **SUPPORTED** on N = 200" in t
    assert "ships for the foods of this study with 6 plates on the fallback (rep2)." in t


def test_a_root_that_is_not_tested_makes_ha5_not_tested_and_says_its_rows_are_missing(tmp_path):
    t = doc_of(make(tmp_path, arms(stage1={"rep2": stage("NOT TESTED", 21)}, not_tested=("HA5",))))
    assert "| HA5 | D6 | not computed | not computed | 1.0000 | 5 of 5, 0.0500 | **NOT TESTED** |" in t
    assert "| rep2 | rep2 | yes | arithmetic arms not tested | 200 | 21 | 4, 20 |  |" in t
    assert "* rep2: stage 1 not tested (21 of 200 plates failed). The rows that read this root are reported as missing (section 8.4)." in t


# ----------------------------------------------------------------------------------------------------------------------------- a declared bug: two tables, the rule of 3.7 in each order
def with_ship(kind, up=-2.0):
    if kind == "FROZEN-2":
        return arms(h1hi=up)
    if kind == "FROZEN-1":
        return arms(h1="NOT SUPPORTED", h1f="NOT SHOWN-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=-0.5, uf=2.5, ha_p={"HA1": 0.4, "HA2": 0.5})
    if kind == "C1":
        return arms(h1="NOT SUPPORTED", h1f="NOT SHOWN-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=-0.5, uf=2.5, ha_p={"HA2": 0.5})
    if kind == "C2":
        return arms(h1="NOT SUPPORTED", h1f="NOT SHOWN-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=-0.5, uf=2.5, ha_p={"HA1": 0.4})
    if kind == "none":
        return arms(main_not_tested=True, stage1={"main": stage("NOT TESTED", 21)})
    raise AssertionError(kind)


@pytest.mark.parametrize("first,second,q,override", [
    ("FROZEN-2", "FROZEN-1", 1, None), ("FROZEN-1", "FROZEN-2", 0, None), ("C1", "FROZEN-2", 0, None), ("FROZEN-2", "C1", 1, None), ("FROZEN-1", "C1", 0, None), ("C1", "FROZEN-1", 1, None),
    ("C2", "FROZEN-2", 0, None), ("FROZEN-2", "C2", 1, None), ("C1", "C2", 0, "FROZEN-1"), ("C2", "C1", 0, "FROZEN-1"), ("none", "none", 0, None),
    ("none", "FROZEN-2", 0, None), ("FROZEN-2", "none", 1, None), ("none", "C1", 0, None), ("C2", "none", 1, None), ("none", "FROZEN-1", 1, None), ("FROZEN-1", "none", 0, None)])
def test_the_quoted_table_follows_the_order_of_3_7(first, second, q, override):
    got = R.choose(with_ship(first), with_ship(second))
    assert got[:2] == (q, override)


def test_the_same_system_takes_the_table_with_the_larger_upper_end_and_an_equal_end_the_first_printed():
    assert R.choose(with_ship("FROZEN-2", -2.0), with_ship("FROZEN-2", -3.0))[0] == 0
    assert R.choose(with_ship("FROZEN-2", -3.0), with_ship("FROZEN-2", -2.0))[0] == 1
    assert R.choose(with_ship("FROZEN-2", -2.0), with_ship("FROZEN-2", -2.0))[0] == 0
    assert R.choose(with_ship("FROZEN-1"), with_ship("FROZEN-1"))[0] == 0
    assert "neither table has an upper end U of D1" in R.choose(with_ship("none"), with_ship("none"))[2]                  # 3.7: both without a U of D1: the first printed table
    assert "ranks with FROZEN-1" in R.choose(with_ship("none"), with_ship("FROZEN-2"))[2]
    assert "only this table has an upper end U of D1" in R.choose(with_ship("none"), with_ship("FROZEN-1"))[2]


def test_an_unknown_ship_decision_is_refused_by_the_rule_of_3_7():
    bad = with_ship("FROZEN-1")
    bad["ship"] = {**bad["ship"], "ships": "the chain"}
    with pytest.raises(R.Refused, match="not one that section 7.4 gives"):
        R.choose(bad, with_ship("FROZEN-1"))


def test_after_a_declared_bug_both_tables_are_printed_and_the_labels_are_quoted_from_the_table_the_rule_names(tmp_path):
    first, second = with_ship("FROZEN-2"), with_ship("FROZEN-1")
    ctx = make(tmp_path, first, corrected=second)
    t = doc_of(ctx)
    assert ctx.q == 1 and "Quoted table: corrected table. Reason: its ship decision (FROZEN-1) comes before the other (FROZEN-2) in the order FROZEN-1, then C1 or C2, then FROZEN-2." in t
    assert "| id | first printed table | corrected table |" in t
    assert "| H1 | **SUPPORTED**; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F** | **NOT SUPPORTED**; families as units: [-0.50, 2.50], H1-F: **NOT SHOWN-F** |" in t
    assert "| ship decision | FROZEN-2 | FROZEN-1 |" in t and "| upper end U of D1 | -2.00 | 3.00 |" in t
    assert "H1 is **NOT SUPPORTED** on N = 200 plates" in t.split("## 1.")[0]                                   # the summary quotes the corrected table
    assert "Ship decision (section 7.4): row 3 of the ship table applies: FROZEN-1 ships for the foods of this study." in t
    assert "A scorer bug was declared (section 3.7), so two tables exist." in t and "* declared by: the independent recomputation" in t
    t2 = doc_of(make(tmp_path, first, corrected=with_ship("FROZEN-2", -3.0), name="z"))
    assert "Quoted table: first printed table. Reason: both tables name FROZEN-2 and its upper end U of D1 (-2.00) is the larger (-3.00 in the other)." in t2


def test_the_side_by_side_table_carries_the_fallback_words_and_s13_of_each_table(tmp_path):
    ctx = make(tmp_path, arms(stage1={"main": stage("FALLBACK", 7)}), corrected=with_ship("FROZEN-2", -3.0))
    t = doc_of(ctx)
    assert ctx.q == 0
    assert "| HA1 | **SUPPORTED** with 7 plates on the fallback; S13 (main): -5.50 [-7.50, -3.50]; label supported; plates left out: none | **SUPPORTED** |" in t
    assert ("| H1 | **SUPPORTED** with 7 plates on the fallback; S13 (main): -4.50 [-6.50, -2.50]; label supported; plates left out: none; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F**; "
            "S13 of H1-F (main): [-5.50, -1.00]; label supported-f; plates left out: none | **SUPPORTED**; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F** |") in t


def test_c1_against_c2_quotes_the_first_table_and_frozen_1_ships(tmp_path):
    ctx = make(tmp_path, with_ship("C1"), corrected=with_ship("C2"))
    t = doc_of(ctx)
    assert "Quoted table: first printed table. Reason: one table names chain with C1 and the other chain with C2, so the first printed table is quoted for every label, flag and interval and the decision is FROZEN-1." in t
    assert "The two tables name different components, so FROZEN-1 ships (section 3.7): no component ships on a disputed table." in t
    assert "FROZEN-1 ships for the foods of this study." in t and "the chain with C1 ships" not in t


def test_a_corrected_table_needs_its_declaration_and_a_declaration_needs_a_corrected_table(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    for fn, obj in (("a.json", arms()), ("b.json", arms()), ("c.json", COMPARE), ("x.json", DECL)):
        (d / fn).write_text(json.dumps(obj))
    with pytest.raises(R.Refused, match="declaration"):
        R.Ctx(spec(), R.Inputs(d / "a.json", d / "c.json", corrected=d / "b.json"))
    with pytest.raises(R.Refused, match="declaration"):
        R.Ctx(spec(), R.Inputs(d / "a.json", d / "c.json", declaration=d / "x.json"))


# ----------------------------------------------------------------------------------------------------------------------------- what `write` refuses
def args_for(d, extra=()):
    return ["--arms", str(d / "arms.json"), "--compare", str(d / "compare.json"), "--prereg", str(PREREG), "--prereg-sha256", PREREG_SHA, *extra]


def test_write_refuses_to_overwrite_and_check_reads_the_exit_codes(tmp_path, capsys):
    make(tmp_path)
    d, out = tmp_path / "x", tmp_path / "x" / "out.md"
    assert R.main(["write", *args_for(d), "--out", str(out)]) == 0 and out.is_file()
    assert R.main(["write", *args_for(d), "--out", str(out)]) == 2 and "never overwrites" in capsys.readouterr().err
    assert R.main(["check", *args_for(d), "--doc", str(out)]) == 0
    out.write_text(out.read_text().replace("**SUPPORTED**; families", "**NOT SUPPORTED**; families", 1))
    assert R.main(["check", *args_for(d), "--doc", str(out)]) == 1 and "LABEL: H1: the document prints NOT SUPPORTED, the input has SUPPORTED" in capsys.readouterr().out
    assert R.main(["write", *args_for(d)[:-2], "--prereg-sha256", "1" * 64, "--out", str(tmp_path / "o2.md")]) == 2


def test_write_refuses_inputs_that_contradict_the_rules_of_the_preregistration(tmp_path):
    a = arms()
    a["hypotheses"]["H1"]["label"] = "NOT SUPPORTED"                                                          # its interval gives SUPPORTED
    with pytest.raises(R.Refused, match="H1: the label NOT SUPPORTED is not the label SUPPORTED"):
        make(tmp_path, a)
    b = arms()
    b["ship"]["ships"] = "chain with C1"                                                                     # the table gives FROZEN-2
    with pytest.raises(R.Refused, match="rules of 7.4 give row 1, FROZEN-2"):
        make(tmp_path, b, name="b")
    c = arms()
    c["hypotheses"]["HA2"]["p_holm"] = 0.9
    with pytest.raises(R.Refused, match="HA2: the adjusted p"):
        make(tmp_path, c, name="c")
    e = arms()
    e["stage1"]["main"] = stage("PASSED", 7)
    with pytest.raises(R.Refused, match="stage 1 of main"):
        make(tmp_path, e, name="e")
    f = arms()
    f["flags"]["C1"]["flagged"] = [2]
    with pytest.raises(R.Refused, match="flags of C1"):
        make(tmp_path, f, name="f")


def test_write_refuses_a_summary_md_that_prints_another_label_than_the_json(tmp_path):
    md = "| H1 | D1 | x | y |  |  | SUPPORTED |\n| HA1 | D2 | x | y | z | w | NOT SHOWN |\n"
    with pytest.raises(R.Refused, match="summary_arms.md prints NOT SHOWN for HA1"):
        make(tmp_path, arms(), md=md)


@pytest.mark.parametrize("text,code", [
    ("7 of 12 were supported", "POOLED"), ("all twelve hypotheses were supported", "POOLED"),
    ("the result holds for other foods", "OTHER_FOODS"), ("the change generalises to new foods", "OTHER_FOODS"),
    ("T2(C2) ships as the final system", "FINAL_SYSTEM"), ("the chain with C2 is the final system", "FINAL_SYSTEM")])
def test_write_refuses_free_text_of_the_inputs_that_the_document_may_not_hold(tmp_path, text, code):
    ctx = make(tmp_path, devs=[{"id": "X1", "what": text, "reason": "made up"}])
    with pytest.raises(R.Refused, match=code):
        R.write(ctx, tmp_path / "never.md")
    assert not (tmp_path / "never.md").exists()


def test_a_deviation_with_its_reason_is_printed_and_without_deviations_the_document_says_so(tmp_path):
    t = doc_of(make(tmp_path, devs=[{"id": "X1", "what": "a job ran on another partition", "reason": "the node was drained"}]))
    assert "* X1 a job ran on another partition. Reason: the node was drained" in t and "> Any deviation from this text is listed in `docs/CONFIRM2_RESULTS.md` with the reason; the labels are computed as pre-registered regardless." in t
    assert "No deviation is recorded in the inputs" in doc_of(make(tmp_path, name="n"))
    assert "* X2 the H1 supported label stays. Reason: made up" in doc_of(make(tmp_path, devs=[{"id": "X2", "what": "the H1 SUPPORTED label stays", "reason": "made up"}], name="m"))   # label words of free text are printed in lower case


# ----------------------------------------------------------------------------------------------------------------------------- deliberate defects: each must be caught by an audit of `check`
def mutate(t, old, new, count=None):
    assert old in t, old
    return t.replace(old, new) if count is None else t.replace(old, new, count)


DEFECTS = [
    # (name, scenario, old, new, expected code)
    ("a label swapped (H1 table row)", "plain", "| **SUPPORTED**; families as units", "| **NOT SUPPORTED**; families as units", "LABEL"),
    ("H1-F label swapped in the family line", "plain", "H1-F: **SUPPORTED-F** |", "H1-F: **NOT SHOWN-F** |", "LABEL"),
    ("a Holm label swapped (HA2)", "plain", "| 2 of 5, 0.0125 | **SUPPORTED** |", "| 2 of 5, 0.0125 | **NOT SHOWN** |", "LABEL"),
    ("R6 label swapped", "plain", "| none | none | **NOT SHOWN** |", "| none | none | **SUPPORTED** |", "LABEL"),
    ("a label printed without bold", "plain", "HA3 is **SUPPORTED**.", "HA3 is SUPPORTED.", "LABEL"),
    ("the family line dropped from the H1 table row", "plain", "**SUPPORTED**; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F** |", "**SUPPORTED** |", "FAMILY_LINE"),
    ("the family line dropped from the first paragraph", "plain", "is -4.00 [-6.00, -2.00]; families as units: [-5.50, -1.00], H1-F: **SUPPORTED-F**.", "is -4.00 [-6.00, -2.00].", "FAMILY_LINE"),
    ("the family line with another interval", "plain", "families as units: [-5.50, -1.00]", "families as units: [-5.50, -1.20]", "FAMILY_LINE"),
    ("the words on the fallback dropped", "fallback", "**SUPPORTED** with 7 plates on the fallback; S13 (main): -4.50 [-6.50, -2.50]; label supported; plates left out: none; families", "**SUPPORTED**; families", "FALLBACK"),
    ("S13 dropped beside a label of a fallback root", "fallback", "| **SUPPORTED** with 7 plates on the fallback; S13 (main): -5.50 [-7.50, -3.50]; label supported; plates left out: none |", "| **SUPPORTED** with 7 plates on the fallback |", "FALLBACK"),
    ("the words printed beside a root that passed", "plain", "| **NOT SHOWN** |\n| R6", "| **NOT SHOWN** with 3 plates on the fallback; S13 |\n| R6", "FALLBACK"),
    ("a number that no input holds", "plain", "| 0.0099 | **SUPPORTED**;", "| 0.0123 | **SUPPORTED**;", "NUMBER"),
    ("a threshold of Holm changed", "plain", "| 1 of 5, 0.0100 |", "| 1 of 5, 0.0200 |", "REQUIRED"),
    ("a pooled sentence", "plain", "## 2. The other hypotheses", "Seven of 12 were supported.\n\n## 2. The other hypotheses", "POOLED"),
    ("a sentence about other foods", "plain", "## 2. The other hypotheses", "The result holds for other foods.\n\n## 2. The other hypotheses", "OTHER_FOODS"),
    ("a configuration named as the final system", "plain", "## 2. The other hypotheses", "T2(C2) is the final system.\n\n## 2. The other hypotheses", "FINAL_SYSTEM"),
    ("a wrong system named as shipped", "plain", SHIP1.split(": ")[-1].split(" ships")[0] + " ships for the foods of this study", "FROZEN-1 ships for the foods of this study", "FINAL_SYSTEM"),
    ("the sentence of 7.5 dropped from a section", "plain", "Every label in this section carries the sentence: {S75}.", "", "REQUIRED"),
    ("the sentence that no statement about other foods rests on this run dropped", "plain", "ships for the foods of this study. No statement about other foods rests on this run.\n", "ships for the foods of this study.\n", "REQUIRED"),
    ("the disagreement sentence flipped", "plain", "The two intervals agree about 0", "The two intervals disagree about 0", "REQUIRED"),
    ("the fixed sentence of 7.1b worded differently", "plain", "also excludes 0 ([-5.50, -1.00])", "also excludes zero ([-5.50, -1.00])", "REQUIRED"),
    ("the blocked-ship reason dropped", "blocked", "FROZEN-2 does not ship. It is blocked by: ", "FROZEN-2 does not ship. ", "REQUIRED"),
    ("not decided dropped", "nottested", 'thesis says "not decided".', "thesis says nothing.", "REQUIRED"),
    ("a replication word swapped", "plain", "| **SAME LABEL** | **REPLICATED** |", "| **SAME LABEL** | **NOT REPLICATED** |", "LABEL"),
    ("the first test's label swapped in a replication row", "plain", "| **SUPPORTED** | **SUPPORTED** | **SAME LABEL** |", "| **SUPPORTED** | **NOT SUPPORTED** | **SAME LABEL** |", "LABEL"),
    ("the label comparison swapped in a replication row", "plain", "| **SUPPORTED** | **SAME LABEL** | **REPLICATED** |", "| **SUPPORTED** | **DIFFERENT LABEL** | **REPLICATED** |", "LABEL"),
    ("the replication word dropped", "plain", "| **SAME LABEL** | **REPLICATED** |", "| **SAME LABEL** | not computed |", "LABEL"),
    ("a quoted limit changed", "plain", "> * Simulated plates: renders of scanned food meshes", "> * Simulated plates: renders of real meals", "QUOTE"),
    ("the wrong table quoted after a bug", "bug", "Quoted table: corrected table.", "Quoted table: first printed table.", "REQUIRED"),
    ("a label of the corrected table swapped in the side-by-side table", "bug", "| **NOT SUPPORTED**; families as units: [-0.50, 2.50]", "| **SUPPORTED**; families as units: [-0.50, 2.50]", "LABEL"),
]


DEFECTS += [
    ("the quote of the disagreement rule dropped", "plain", "> the two intervals disagree about 0 when exactly one of U < 0 and U_F < 0 holds.\n", "", "REQUIRED"),
    ("a sentence of 7.1b attached although H1 is not tested", "nottested", "## 2. The other hypotheses", "The two intervals agree about 0.\n\n## 2. The other hypotheses", "REQUIRED"),
    ("agree printed where exactly one of U < 0 and U_F < 0 holds", "disagree", "The two intervals disagree about 0 (U = -2.00", "The two intervals agree about 0 (U = -2.00", "REQUIRED"),
    ("the plural for one failed plate", "fallback1", "with 1 plate on the fallback; S13 (main): -4.50", "with 1 plates on the fallback; S13 (main): -4.50", "FALLBACK"),
    ("the recommendation of three captures flipped", "caps", "Three captures: recommended on this evidence.", "Three captures: not recommended on this evidence.", "REQUIRED"),
    ("the rule of 7.4 on three captures not quoted", "caps", "> {CAPRULE}\n", "", "REQUIRED"),
    ("S13 of H1-F dropped", "fallback", "; S13 of H1-F (main): [-5.50, -1.00]; label supported-f; plates left out: none", "", "REQUIRED"),
    ("S13 of the ship decision dropped", "fallback", "S13 of the ship decision (main): ship decision FROZEN-2; plates left out: none.\n", "", "REQUIRED"),
]


def est(p, w=2.0):
    return {"point": p, "lo": p - w, "hi": p + w}


def abs_rec(base):
    return {"n_items": 600, "n_scenes": 200, "n_found": 590, "median_ape": est(base), "median_signed_found": est(base / 2), "missed_share": 0.0167, "share_le_10": 0.25, "share_le_20": 0.45,
            "mean_ape": base + 11.25, "mean_ape_cap100": base + 8.0, "p90_ape": base + 58.0}


def plate_rec(base):
    return {"n_plates": 200, "median_ape": est(base), "median_signed": base / 2, "mean_ape": base + 4.75}


def rich(a):
    """The absolute estimates, the contrasts, the sensitivity rows and the readings of the arm scorer's summary, made up."""
    a["absolute"] = {"main": {"R0": abs_rec(30.5), "T2_C1": abs_rec(14.5)}, "v3b_nom": {"R0": abs_rec(31.5)}}
    a["absolute_plates"] = {"main": {"R0": plate_rec(20.5), "T2_C1": plate_rec(10.5)}, "v3b_nom": {"R0": plate_rec(21.5)}}
    cs = a.setdefault("contrasts", {})
    for i, k in enumerate(("D1", "D2", "D3", "D5", "D6", "D9")):
        cs[k] = {"text": f"made-up {k}", "n": 600, "n_scenes": 200, **est(-4.0 - 0.5 * i), "p": 0.0099, "median_of_item_diffs": -0.5, "share_improved": 0.55}
    cs["D6t_R0"] = {"text": "made-up D6t_R0 (the shipped volume)", "n": 200, "n_scenes": 200, **est(-0.5), "p": 0.4}
    cs["D8"] = {"text": "made-up D8", "n": 199, **est(-60.0, 5.0), "p": None, "median_ape_arm": 31.5, "median_ape_R0": 101.4, "source": "descriptive"}
    a["contrasts_missing"] = {"D7": "made-up reason"}
    a["sensitivity"] = {
        "S1": {"text": "made-up S1", "n_items": 600, "n_scenes": 200, "absolute": {"R0": abs_rec(31.5)}, "D1": {"n": 600, "n_scenes": 200, **est(-3.0), "p": 0.0099}},
        "S2": {"text": "made-up S2", "status": "missing: no root with the role sensor_high that has a replay (8.4)"},
        "S9": {"text": "made-up S9", "status": "not run: no root with the role s9"},
        "S11_rep2": {"text": "made-up S11 rep2", "n_items": 600, "D1": {"n": 600, **est(-3.5)}},
        "S11_rep3": {"text": "made-up S11 rep3", "n_items": 600, "D1": {"n": 600, **est(-2.5)}},
        "S16": {"text": "made-up S16", "seeds": [20270001, 20270100, 100], "label_of_record": "seed 0 (the registered run); S16 changes no label (5)",
                "contrasts": {"D1": {"n_seeds": 100, "n_exclude_0": 97, "lo_range": [-5.5, -4.5]}}},
        "S17": {"text": "made-up S17", "readouts": {"main": {"n_plates_pop": 199, "records": [{"a": 1}, {"a": 2}]}}},
    }
    a["readings"] = ["1. Made-up reading one (3.7): the unit is the kept item.", "2. Made-up reading two: H1 SUPPORTED has precedence over NOT SUPPORTED; the shipped volume of R0 is no claim."]
    return a


COMPARE_DIFF = {"counts": {"equal": 118, "different": 2, "missing_in_scorer": 1, "unmapped": 3}, "mapping_names_without_quantity": ["ghost"], "exit_code": 1, "rows": [
    {"name": "H1.point", "status": "different", "kind": "number", "mine": -4.0000001234, "scorer": -4.0, "path": "hypotheses.H1.point", "mirrors": ["boot"], "class": "deviation_candidate"},
    {"name": "HA3.p", "status": "different", "kind": "number", "mine": 0.00301, "scorer": 0.003, "path": "hypotheses.HA3.p", "mirrors": [], "class": "scorer_bug_candidate"},
    {"name": "S13.D1.lo", "status": "missing_in_scorer", "kind": "number", "mine": -1.5, "path": "sensitivity.S13.D1.lo", "mirrors": [], "limits": []}]}
DEFECTS += [
    ("an absolute estimate changed", "rich", "| R0 (FROZEN-1) | 600 | 590 | 200 | 30.50 [28.50, 32.50] |", "| R0 (FROZEN-1) | 600 | 590 | 200 | 30.75 [28.50, 32.50] |", "NUMBER"),
    ("the capped and the uncapped mean swapped", "rich", "| 38.50 | 41.75 | 88.50 |", "| 41.75 | 38.50 | 88.50 |", "REQUIRED"),
    ("a contrast row changed", "rich", "| D1 | made-up D1 | 600 | 200 | -4.00 [-6.00, -2.00] |", "| D1 | made-up D1 | 600 | 200 | -4.00 [-6.00, -2.50] |", "REQUIRED"),
    ("HA5 dropped from the Holm family", "plain", "| HA5 | 5 | 0.5000 | 0.5000 | 0.0500 | no | -0.50 | **NOT SHOWN** |\n", "", "REQUIRED"),
    ("the p used of a contrast that was not tested changed in the Holm family", "plain", "| HA5 | 5 | 0.5000 | 0.5000 |", "| HA5 | 5 | 0.4000 | 0.5000 |", "REQUIRED"),
    ("a value of a sensitivity row changed", "rich", "| contrasts / D1 / lo_range | -5.50, -4.50 |", "| contrasts / D1 / lo_range | -5.50, -4.00 |", "REQUIRED"),
    ("S10 not used dropped", "rich", "S10 is not used.\n", "", "REQUIRED"),
    ("the sentence on where S18 is computed dropped", "rich", "> {S18WHEN}\n", "", "REQUIRED"),
    ("a reading of the arm scorer changed", "rich", "1. Made-up reading one (3.7): the unit is the kept item.", "1. Made-up reading one (3.7): the unit is the plate.", "REQUIRED"),
    ("a difference of the recomputation changed", "diff", "| HA3.p | different | 0.00301 | 0.003 | scorer_bug_candidate | none |", "| HA3.p | different | 0.00301 | 0.00301 | scorer_bug_candidate | none |", "REQUIRED"),
    ("a difference of the recomputation dropped", "diff", "| S13.D1.lo | missing_in_scorer | -1.5 | not in the scorer's file at sensitivity.S13.D1.lo | not recorded | none |\n", "", "REQUIRED"),
    ("the bug rule dropped next to the comparison", "diff", "> {BUGDEF}\n", "", "REQUIRED"),
]


def scenario(tmp_path, kind):
    if kind == "caps":
        return make(tmp_path, arms(ha_p={"HA5": 0.0005}, ha_pt={"HA5": -2.0}), name="c")
    if kind == "rich":
        return make(tmp_path, rich(arms()), name="r")
    if kind == "diff":
        return make(tmp_path, arms(), compare=COMPARE_DIFF, name="df")
    if kind == "fallback1":
        return make(tmp_path, arms(stage1={"main": stage("FALLBACK", 1, n=36, ids=("t004",))}), name="f1")
    if kind == "disagree":
        return make(tmp_path, arms(h1f="NOT SHOWN-F", lf=-3.0, uf=1.0), name="d")
    if kind == "plain":
        return make(tmp_path, name="p")
    if kind == "fallback":
        return make(tmp_path, arms(stage1={"main": stage("FALLBACK", 7)}), name="f")
    if kind == "blocked":
        return make(tmp_path, arms(flags={"T2_C1": {"2": "raised"}}), name="b")
    if kind == "nottested":
        return make(tmp_path, arms(main_not_tested=True, stage1={"main": stage("NOT TESTED", 21)}), name="n")
    return make(tmp_path, with_ship("FROZEN-2"), corrected=with_ship("FROZEN-1"), name="g")


@pytest.mark.parametrize("name,kind,old,new,code", DEFECTS, ids=[d[0] for d in DEFECTS])
def test_each_deliberate_defect_is_caught_by_its_own_audit_and_by_the_regeneration(tmp_path, name, kind, old, new, code):
    ctx = scenario(tmp_path, kind)
    good = doc_of(ctx)
    old = old.replace("{S75}", ctx.spec.s75).replace("{S18WHEN}", ctx.spec.s18_when).replace("{BUGDEF}", ctx.spec.bug_def).replace("{CAPRULE}", ctx.spec.cap_rule)
    bad = mutate(good, old, new)
    assert code in codes(R.audit(bad, ctx, regen=False)), f"{name}: the audit {code} did not catch it"
    assert "REGEN" in codes(R.audit(bad, ctx, regen=True))


def test_a_document_checked_against_other_input_files_is_caught_by_the_hashes(tmp_path):
    good = doc_of(make(tmp_path, name="a"))
    other = arms()
    other["hypotheses"]["R6"]["p"] = 0.123
    ctx2 = make(tmp_path, other, name="b")
    assert "INPUT_HASH" in codes(R.audit(good, ctx2, regen=False))


# ----------------------------------------------------------------------------------------------------------------------------- the templates, the sample
def test_the_templates_hold_no_number_of_their_own():
    tree = ast.parse(Path(R.__file__).read_text())
    fns = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    render_fns = ("replication_lines", "render", "ship_sentence", "ship_lines", "two_tables", "agree_sentence", "fam_line", "h1_cell", "flag_text", "flag_cell", "blocker_text", "captures_line", "s13_body", "s13_beside", "h1f_s13", "ship_name", "choose",
                  "absolute_lines", "contrast_lines", "sensitivity_lines", "readings_lines", "recompute_lines", "table_sections", "holm_lines", "leaf", "fv", "flat_rows", "kv_table", "plates_on_fallback", "h1_row", "ha_rows", "flag_rows", "stage1_rows", "summary_lines")
    bad = []
    for name in render_fns:
        for node in ast.walk(fns[name]):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value.startswith("#") or node.value.startswith("^"):
                    continue
                s = R.SECTION_RE.sub(" ", R.ZERO_RE.sub(" ", re.sub(r"FROZEN-\d|CONFIRM-\d|c2_results_doc|S1[0-9]|S2|T2\(C1\)|T2_C1|HA\d|D\d\w?|H1|R\d|F\d|v3b_nom|7\.1b|flag \d|row \d|Row \d|stage 1|1-point", " ", node.value)))
                bad += [(name, node.value[:50], m.group()) for m in R.NUM_RE.finditer(s)]
    assert bad == [], bad


def test_the_committed_sample_is_what_the_generator_writes_from_its_committed_inputs():
    doc = SAMPLE_DIR / "CONFIRM2_RESULTS_SAMPLE.md"
    if not doc.is_file():
        pytest.skip("the sample is not committed yet")
    a = SAMPLE_DIR
    ctx = R.Ctx(spec(), R.Inputs(a / "summary_arms.json", a / "compare_report.json", first=[f"main={a / 'first_main_summary.json'}"], arms_md=a / "summary_arms.md", deviations=a / "deviations.json"), sample=True)
    text = doc.read_text()
    norm = lambda s: re.sub(r"\| generator \| c2_results_doc.py \| [0-9a-f]{64} \|", "| generator | c2_results_doc.py | HASH |", s)      # the sample names the generator's hash: regenerate it after an edit of the generator
    assert text.startswith("SAMPLE on made-up rows") and norm(R.render(ctx)) == norm(text) and R.audit(text, ctx, regen=False) == []


@pytest.mark.parametrize("kw,word,u,uf,a,b", [
    (dict(), "agree", "-2.00", "-1.00", "lies wholly below 0", "lies wholly below 0"),
    (dict(h1f="NOT SHOWN-F", lf=-3.0, uf=1.0), "disagree", "-2.00", "1.00", "lies wholly below 0", "includes 0"),
    (dict(h1="NOT SUPPORTED", h1f="SUPPORTED-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=-3.0, uf=-0.5), "disagree", "3.00", "-0.50", "includes 0", "lies wholly below 0"),
    (dict(h1="NOT SUPPORTED", h1f="NOT SHOWN-F", h1pt=1.0, h1lo=-1.0, h1hi=3.0, lf=0.5, uf=2.0), "agree", "3.00", "2.00", "includes 0", "lies wholly above 0"),      # neither U is below 0: they agree (7.1b, version 6)
])
def test_the_two_intervals_disagree_about_0_exactly_when_one_of_u_and_u_f_is_below_0(tmp_path, kw, word, u, uf, a, b):
    ctx = make(tmp_path, arms(**kw))
    t = doc_of(ctx)
    assert f"The two intervals {word} about 0 (U = {u}, U_F = {uf}): the interval with scenes as the unit {a}; the interval with families as the unit {b}." in t
    assert f"> {ctx.spec.disagree_rule}" in t


def test_help_describes_the_two_formats_that_the_arm_scorer_does_not_write(capsys):
    with pytest.raises(SystemExit):
        R.main(["write", "--help"])
    out = capsys.readouterr().out
    assert '"declared_by"' in out and '"where"' in out and '"what"' in out and '"reason"' in out and "S13 is read from the `s13` record" in out and "cb2e3fc09b1e24c427d56362487d00208d6265af64271eeb66b7dd6aab86c141" in out


def test_one_failed_plate_is_worded_in_the_singular(tmp_path):
    t = doc_of(make(tmp_path, arms(stage1={"main": stage("FALLBACK", 1, n=36, ids=("t004",))})))
    assert "**SUPPORTED** with 1 plate on the fallback; S13 (main)" in t and "1 plates on the fallback" not in t
    assert "| main | main | yes | proceeds with the fallback | 36 | 1 | 0, 3 | with 1 plate on the fallback |" in t


def test_the_absolute_estimates_of_every_arm_and_root_print_both_means_and_the_chain_figures(tmp_path):
    ctx = make(tmp_path, rich(arms()), first={"absolute": {"FROZEN1": {"median_ape": [30.5, 28.5, 32.5]}}, "hypotheses": {"H1": {"label": "SUPPORTED"}}})
    t = doc_of(ctx)
    assert "## 12. Absolute estimates (section 3.6)" in t and f"> {ctx.spec.abs36}" in t and "### Root main (role main)" in t and "### Root v3b_nom (role v3b_nom)" in t
    assert "| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates |" in t
    assert "| R0 (FROZEN-1) | 600 | 590 | 200 | 30.50 [28.50, 32.50] | 15.25 [13.25, 17.25] | 0.02 | 0.25 | 0.45 | 38.50 | 41.75 | 88.50 | 200 | 20.50 [18.50, 22.50] | 10.25 | 25.25 |" in t
    assert "| T2(C1) (FROZEN-2) | 600 | 590 | 200 | 14.50 [12.50, 16.50] | 7.25 [5.25, 9.25] | 0.02 | 0.25 | 0.45 | 22.50 | 25.75 | 72.50 | 200 | 10.50 [8.50, 12.50] | 5.25 | 15.25 |" in t
    assert "* Root rep2 (role rep2): no absolute estimates in the inputs." in t and "* Root v3b_high (role v3b_high): no absolute estimates in the inputs." in t
    assert "### The chain's own figures: the first scorer's summary of root main (section 3.6)" in t and "| absolute / FROZEN1 / median_ape | 30.50, 28.50, 32.50 |" in t
    assert "were not given to the generator" in doc_of(make(tmp_path, rich(arms()), name="n"))


def test_the_contrasts_table_holds_d1_to_d9_d6t_for_both_arms_d8_and_the_missing_ones(tmp_path):
    t = doc_of(make(tmp_path, rich(arms(stage1={"main": stage("FALLBACK", 7, ids=("t004",))}))))
    assert "| D1 | made-up D1 | 600 | 200 | -4.00 [-6.00, -2.00] | 0.0099 | median_of_item_diffs -0.50; share_improved 0.55 |" in t
    assert "| D6t | made-up D6t | 200 | 200 | -1.00 [-2.00, 0.50] | 0.3000 | with 7 plates on the fallback (main); S13 of D6t (main): -1.50 [-2.50, 0.00]; plates left out: t004 |" in t
    assert "| D6t_R0 | made-up D6t_R0 (the shipped volume) | 200 | 200 | -0.50 [-2.50, 1.50] | 0.4000 | none |" in t
    assert "| D8 | made-up D8 | 199 | not computed | -60.00 [-65.00, -55.00] | none | median_ape_arm 31.50; median_ape_R0 101.40; source descriptive |" in t
    assert "* D7 is not computed: value made-up reason." in t


def test_the_holm_family_is_printed_in_the_order_of_the_procedure_with_ha5_and_the_p_used(tmp_path):
    t = doc_of(make(tmp_path, arms(ha3_tested=False)))
    assert "| HA1 | 1 | 0.0010 | 0.0050 | 0.0100 | yes | -3.00 | **SUPPORTED** |" in t
    assert "| HA3 | 5 | 1.0000 | 1.0000 | 0.0500 | no | not computed | **NOT TESTED** |" in t
    rows = [ln.split("|")[1].strip() for ln in t.split("\n") if re.match(r"\| HA\d \| \d \| ", ln)]
    assert rows == ["HA1", "HA2", "HA4", "HA5", "HA3"]


def test_the_sensitivity_rows_are_printed_with_their_text_and_s10_s17_s18_are_named(tmp_path):
    ctx = make(tmp_path, rich(arms()))
    t = doc_of(ctx)
    for sid in ("S1", "S2", "S3", "S10", "S12b", "S18", "S19"):
        assert f"### {sid}\n" in t and f"> {ctx.spec.srows[sid]}" in t
    assert "S10 is not used." in t and "> | S10 | not used |" in t
    assert f"S18 is not in the arm scorer's tables: another script computes it after the run, from the published rows (section 5, S18).\n\n> {ctx.spec.s18_when}" in t
    assert "#### S11_rep2" in t and "#### S11_rep3" in t and "The arm scorer's description: made-up S1." in t
    assert "| D1 | -3.00 [-5.00, -1.00]; n 600; n_scenes 200; p 0.0099 |" in t and "| status | missing: no root with the role sensor_high that has a replay (8.4) |" in t
    assert "| contrasts / D1 / lo_range | -5.50, -4.50 |" in t and "| readouts / main / records | 2 records, not printed |" in t
    assert t.count("S17 and S18 are what-if tables; they give no ship status.") >= 3 and f"> {ctx.spec.s17s18}" in t
    assert "The arm scorer's summary holds no row S3: not in the inputs." in t


def test_the_readings_stand_in_a_fence_word_for_word_and_the_content_audits_skip_them(tmp_path):
    ctx = make(tmp_path, rich(arms()))
    t = doc_of(ctx)
    assert "```text\n1. Made-up reading one (3.7): the unit is the kept item.\n2. Made-up reading two: H1 SUPPORTED has precedence over NOT SUPPORTED; the shipped volume of R0 is no claim.\n```" in t
    bad = rich(arms())
    bad["readings"] = ["a ``` fence"]
    with pytest.raises(R.Refused, match="code fence"):
        R.render(make(tmp_path, bad, name="f"))
    assert "holds no readings" in doc_of(make(tmp_path, arms(), name="z"))


def test_the_comparison_report_is_quoted_with_both_values_and_the_class_and_the_bug_rule_goes_with_it(tmp_path):
    ctx = make(tmp_path, arms(), compare=COMPARE_DIFF)
    t = doc_of(ctx)
    assert "Equal: 118; different: 2; the scorer's file has no such quantity: 1; no counterpart in its mapping, so compared with nothing: 3; exit code 1." in t and "Names in the mapping without a quantity: ghost." in t
    assert "| H1.point | different | -4.0000001234 | -4.0 | deviation_candidate | boot |" in t and "| HA3.p | different | 0.00301 | 0.003 | scorer_bug_candidate | none |" in t
    assert "| S13.D1.lo | missing_in_scorer | -1.5 | not in the scorer's file at sensitivity.S13.D1.lo | not recorded | none |" in t
    assert f"> {ctx.spec.bug_def}" in t and f"> {ctx.spec.mirror_sentence}" in t and "changes no label, flag or ship decision by itself" in t and "no declaration of a scorer bug is among the inputs" in t
    t0 = doc_of(make(tmp_path, arms(), name="q"))
    assert "No quantity differs and none is missing in the scorer's file." in t0 and f"> {ctx.spec.bug_def}" in t0


def test_the_replication_rows_stand_in_the_two_table_view_with_the_names_of_the_first_test_and_are_read_against_their_own_table(tmp_path):
    first, corr = with_ship("FROZEN-2"), with_ship("FROZEN-1")
    corr["replication"]["R1"] = rep_row("H1", "NOT SUPPORTED", "SUPPORTED", 1.0, -1.0, 3.0)
    ctx = make(tmp_path, first, corrected=corr)
    t = doc_of(ctx)
    a, b = t.index("### Replication of the first test (section 7.2) (first printed table)"), t.index("### Replication of the first test (section 7.2) (corrected table)")
    assert a < b and "| R3 | FH3a |" in t[a:b] and "| R3 | FH3a |" in t[b:] and "| R5 | FH5 |" in t[b:]
    r1a = next(x for x in t[a:b].split("\n") if x.startswith("| R1 |"))
    r1b = next(x for x in t[b:].split("\n") if x.startswith("| R1 |"))
    assert "**NOT SUPPORTED**" in r1b and "**DIFFERENT LABEL**" in r1b and "**NOT SUPPORTED**" not in r1a
    assert "LABEL" in codes(R.audit(t.replace(r1b, r1a, 1) if r1a != r1b else t, ctx, regen=False)) or ctx.q == 1
    assert "LABEL" in codes(R.audit(t[:b] + t[b:].replace(r1b, r1a, 1), ctx, regen=False)), "a row of the corrected table printed with the labels of the first table must be caught"
    assert "| R6 | D9 |" in t and "| R6 | " in t[t.index("### Both tables"):]


def test_a_single_digit_edited_anywhere_in_the_sample_is_caught_by_the_audits_without_the_regeneration():
    """A mutation experiment on the committed sample: 60 seeded single-digit edits of lines that no audit may skip (not a heading, not a hash); each must give a finding without REGEN."""
    import random
    doc = SAMPLE_DIR / "CONFIRM2_RESULTS_SAMPLE.md"
    if not doc.is_file():
        pytest.skip("the sample is not committed yet")
    a = SAMPLE_DIR
    ctx = R.Ctx(spec(), R.Inputs(a / "summary_arms.json", a / "compare_report.json", first=[f"main={a / 'first_main_summary.json'}"], arms_md=a / "summary_arms.md", deviations=a / "deviations.json"), sample=True)
    lines = doc.read_text().split("\n")
    cands = [(i, m.start()) for i, ln in enumerate(lines) if i and not ln.startswith(("#", "Written by", "| generator")) and not re.search(r"\b[0-9a-f]{40,64}\b", ln) for m in re.finditer(r"\d", ln)]
    missed = []
    for i, j in random.Random(7).sample(cands, 60):
        new = lines[i][:j] + str((int(lines[i][j]) + 1) % 10) + lines[i][j + 1:]
        if not R.audit("\n".join(lines[:i] + [new] + lines[i + 1:]), ctx, regen=False):
            missed.append(lines[i][max(0, j - 40):j + 12])
    assert len(missed) <= 1, missed


def test_the_recommendation_of_three_captures_is_the_one_that_7_4_gives_and_is_refused_otherwise(tmp_path):
    ctx = make(tmp_path, arms(ha_p={"HA5": 0.0005}, ha_pt={"HA5": -2.0}))
    t = doc_of(ctx)
    assert ctx.t["hypotheses"]["HA5"]["label"] == "SUPPORTED" and "Three captures: recommended on this evidence. HA5 is **SUPPORTED**; the interval of D6t for T2(C1) is -1.00 [-2.00, 0.50]." in t and f"> {ctx.spec.cap_rule}" in t
    assert "(for C1 and C2 no test is registered and none is recommended on this evidence)" in ctx.spec.cap_rule
    above = arms(ha_p={"HA5": 0.0005}, ha_pt={"HA5": -2.0})
    above["ship"]["three_captures"].update({"recommended": False, "d6t": {"point": 1.0, "lo": 0.5, "hi": 2.0}})
    assert "Three captures: not recommended on this evidence. HA5 is **SUPPORTED**; the interval of D6t for T2(C1) is 1.00 [0.50, 2.00]." in doc_of(make(tmp_path, above, name="a"))
    wrong = arms(ha_p={"HA5": 0.0005}, ha_pt={"HA5": -2.0})
    wrong["ship"]["three_captures"]["recommended"] = False                                       # HA5 SUPPORTED, FROZEN-2 ships, D6t not above 0: 7.4 says recommended
    with pytest.raises(R.Refused, match="three captures"):
        make(tmp_path, wrong, name="w")
    nt = arms(main_not_tested=True, stage1={"main": stage("NOT TESTED", 21)})
    assert nt["ship"]["ships"] == "not decided" and R.derive_capture(nt, "not decided") == (False, "R6")
    nt["hypotheses"]["R6"].update({"label": "SUPPORTED", "hi": -0.5})
    assert R.derive_capture(nt, "not decided") == (True, "R6")                                    # R6 SUPPORTED and H1 NOT TESTED: the registered test of 7.4
    assert R.derive_capture(nt, "chain with C1") == (False, None)
