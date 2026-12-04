"""Tests of the posereal aggregator: reproduction of the published lowring table from results/lowring/dev/items.csv, graded gates G2 / G3 (amendment A1.7), the reading rule of section 5 on synthetic
tables (every label and every flag), loading of run jsons and sidecars, the CLI.

Run from pipeline/ with the repo root on PYTHONPATH:   PYTHONPATH=<repo>:. python -m pytest tests/test_par_posereal_agg.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest

from eval import lowring_agg as LA
from eval import par_posereal_agg as AG

REPO = Path(__file__).resolve().parents[2]
ITEMS = REPO / "results" / "lowring" / "dev" / "items.csv"
LOW_RING = REPO / "docs" / "LOW_RING.md"
PREREG = REPO / "docs" / "POSE_REALISTIC.md"
SIM_V2 = REPO / "docs" / "SIM_V2.md"
SCENES = [f"s9{i:05d}" for i in range(21)]
B = 60                                                       # bootstrap resamples of the synthetic tables (the published table is recomputed with 2000)


# ------------------------------------------------------------------------------------------------------------- reproduction of the published numbers
@pytest.fixture(scope="module")
def R_pub():
    return AG.load_published(ITEMS)


def _doc_rows(path, header_start, n):
    lines = path.read_text().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(header_start))
    return lines[i + 2:i + 2 + n]


def test_aggregator_reproduces_the_published_arm_by_rung_table(R_pub):
    """docs/LOW_RING.md section 1.1 (lines 146-156): n, APE arm (T0 on the same items), Delta APE [CI], signed bias arm (T0), Delta signed [CI], from the committed items.csv, 2000 resamples seed 0."""
    rows = AG.lowring_table(R_pub, 2000)
    want = _doc_rows(LOW_RING, "| arm | rung | n | APE arm (T0 on the same items)", 9)
    assert len(rows) == 9
    pat = re.compile(r"\| (T\d\w*) \| (B|P|NP) \| (\d+) \| ([-\d.]+) \(([-\d.]+)\) \| \*\*([-\d.]+) \[([-\d.]+), ([-\d.]+)\]\*\* \| ([-\d.]+) \(([-\d.]+)\) \| ([-\d.]+) \[([-\d.]+), ([-\d.]+)\] \|")
    for r, line in zip(rows, want):
        m = pat.match(line)
        assert m, line
        got = (r["arm"], r["rung"], str(r["n"]), f"{r['ape'][0]:.1f}", f"{r['ape_t0'][0]:.1f}", f"{r['delta'][0]:.1f}", f"{r['delta'][1]:.1f}", f"{r['delta'][2]:.1f}",
               f"{r['signed'][0]:.1f}", f"{r['signed_t0'][0]:.1f}", f"{r['delta_signed'][0]:.1f}", f"{r['delta_signed'][1]:.1f}", f"{r['delta_signed'][2]:.1f}")
        assert got == m.groups(), (got, m.groups())
    assert "| T2 | B | 66 | 11.3 (13.6) | **-2.3 [-9.9, 2.5]** |" in AG.lowring_table_md(rows) and "| T6s | B | 65 |" in AG.lowring_table_md(rows)


def test_aggregator_reproduces_the_budget_table_and_the_t6_against_t2_loss(R_pub):
    """docs/POSE_REALISTIC.md 1.5: median strict APE % / median signed bias % per arm and rung (the table the C0 rerun must reproduce) and the paired T6 against T2 loss at B (+8.4 [0.7, 19.4])."""
    arms, rungs = ("T0", "T2", "T6s", "T6"), ("B", "P", "NP")
    scenes, _ = LA.complete_scenes(R_pub, arms, rungs)
    for line, arm in zip(_doc_rows(PREREG, "| arm | B | P | NP |", 4), arms):
        cells = [c.strip() for c in line.strip("|").split("|")]
        assert cells[0] == arm
        for cell, g in zip(cells[1:], rungs):
            ape, sgn = [x.strip() for x in cell.split("/")]
            b = LA.budget_row(R_pub, arm, g, scenes)
            assert (f"{b['ape']:.1f}", f"{b['signed']:.1f}") == (ape, sgn), (arm, g, cell, b["ape"], b["signed"])
    x = AG.compare(R_pub, "T6", "T2", sorted(scenes), 2000)
    assert LA.fmt(x["delta"]) == "8.4 [0.7, 19.4]" and x["n"] == 66 and x["n_scenes"] == 21


def test_compare_uses_the_lowring_bootstrap(R_pub):
    scenes = sorted(LA.complete_scenes(R_pub, ("T0", "T2"), ("B",))[0])
    x = AG.compare(R_pub, "T2", "T0", scenes, 300)
    y = LA.paired_delta(R_pub, "T2", "B", "T0", set(scenes), LA.ape, n=300)
    assert x["delta"] == y["delta"] and x["ape"] == y["arm"] and x["ape_ref"] == y["base"] and x["D"] == (-y["delta"][0], -y["delta"][2], -y["delta"][1])
    assert x["dropped_scenes"] == [] and 0 <= x["path_changed"] <= 1


def test_published_rows_have_the_fields_the_gates_need(R_pub):
    r = R_pub["T0"]["B"][("s901000", 1)]
    assert set(r) >= {"scene", "id", "path", "gt_ml", "total_ml"} and r["path"] in ("carve", "plane") and isinstance(r["total_ml"], float)
    assert {k[0] for k in R_pub["T6"]["B"]} == {k[0] for k in R_pub["T2"]["P"]} and len({k[0] for k in R_pub["T0"]["B"]}) == 21
    assert len(R_pub["T6s"]["B"]) == 65 and len(R_pub["T6s"]["P"]) == 66


# ------------------------------------------------------------------------------------------------------------- graded gates (A1.7)
def _rows(vals, path="carve", scene="s1"):
    return {(scene, i): {"scene": scene, "id": i, "total_ml": v, "gt_ml": 100.0, "path": path} for i, v in enumerate(vals)}


def test_grade_pass_when_every_total_agrees_to_1e6():
    pub = _rows([1.5, -3.25, 20.0])
    assert AG.grade(pub, _rows([1.5, -3.25, 20.0]), {"s1"})["status"] == "PASS"
    g = AG.grade(pub, _rows([1.5 + 9e-7, -3.25 - 5e-7, 20.0]), {"s1"})
    assert g["status"] == "PASS" and g["max_abs_diff_ml"] < 1e-6 and g["item_set_equal"] and g["path_equal"]


def test_grade_pass_with_env_drift_inside_a_tenth_of_a_percent():
    """A3.1: the band is 0.1 % of the item's volume V_final (here gt_ml 100 + total_ml: 101.5, 96.75, 120.0 mL)."""
    pub = _rows([1.5, -3.25, 20.0])
    new = _rows([1.5 + 0.0009 * 101.5, -3.25, 20.0 - 0.0008 * 120.0])         # 0.09 % and 0.08 % of the volumes
    g = AG.grade(pub, new, {"s1"})
    assert g["status"] == "PASS_ENV_DRIFT" and g["item_set_equal"] and g["path_equal"] and g["max_rel_diff"] < 1e-3 and g["rel_basis"] == "volume"


@pytest.mark.parametrize("why,new", [
    ("0.2 % of the volume", _rows([1.5, -3.25, 20.0 + 0.002 * 120.0])),
    ("path flip", {**_rows([1.5, -3.25, 20.0]), ("s1", 1): {"scene": "s1", "id": 1, "total_ml": -3.25, "gt_ml": 100.0, "path": "plane"}}),
    ("item missing", {k: v for k, v in _rows([1.5, -3.25, 20.0]).items() if k[1] != 2}),
    ("extra item", {**_rows([1.5, -3.25, 20.0]), ("s1", 9): {"scene": "s1", "id": 9, "total_ml": 0.0, "gt_ml": 100.0, "path": "carve"}}),
])
def test_grade_stop(why, new):
    pub = _rows([1.5, -3.25, 20.0])
    assert AG.grade(pub, new, {"s1"})["status"] == "STOP", why


def test_grade_tolerance_is_never_tighter_or_looser_than_declared():
    """A3.1: PASS inside 1e-6 mL; PASS_ENV_DRIFT inside max(1e-6 mL, 0.1 % of the item's volume V_final); STOP beyond."""
    pub0 = _rows([1.5, 0.0005, 20.0])                                                         # V_final 101.5, 100.0005, 120.0 mL: 0.1 % = 0.1015, 0.1000005, 0.12 mL
    assert AG.grade(pub0, _rows([1.5, 0.000505, 20.0]), {"s1"})["status"] == "PASS_ENV_DRIFT"   # 5e-6 mL on a 100 mL item: inside the volume band although it is 1 % of the published total_ml 5e-4
    assert AG.grade(pub0, _rows([1.5, 0.0005 + 8e-7, 20.0]), {"s1"})["status"] == "PASS"       # inside 1e-6 mL: PASS whatever the relative size
    assert AG.grade(pub0, _rows([1.5, 0.0005 + 0.0999, 20.0]), {"s1"})["status"] == "PASS_ENV_DRIFT"
    assert AG.grade(pub0, _rows([1.5, 0.0005 + 0.101, 20.0]), {"s1"})["status"] == "STOP"      # 0.101 mL on 100.0005 mL: above 0.1 %
    assert AG.grade(_rows([1.5, -3.25, 20.0]), _rows([1.5, -3.25 + 5e-6, 20.0]), {"s1"})["status"] == "PASS_ENV_DRIFT"
    # a published volume so small that 0.1 % of it is below 1e-6 mL: the band is the 1e-6 mL floor, never tighter and never wider than that
    tiny = {("s1", 0): {"scene": "s1", "id": 0, "total_ml": -0.00049, "gt_ml": 0.0005, "path": "carve"}}     # V_final 1e-5 mL: 0.1 % = 1e-8 mL
    shifted = lambda d: {("s1", 0): dict(tiny[("s1", 0)], total_ml=-0.00049 + d)}                             # noqa: E731
    assert AG.grade(tiny, shifted(9e-7), {"s1"})["status"] == "PASS" and AG.grade(tiny, shifted(1.5e-6), {"s1"})["status"] == "STOP"
    mid = {("s1", 0): {"scene": "s1", "id": 0, "total_ml": -0.0004, "gt_ml": 0.5, "path": "carve"}}            # V_final 0.4996 mL: 0.1 % = 5e-4 mL, above the floor
    assert AG.grade(mid, {("s1", 0): dict(mid[("s1", 0)], total_ml=-0.0004 + 4e-4)}, {"s1"})["status"] == "PASS_ENV_DRIFT"
    assert AG.grade(mid, {("s1", 0): dict(mid[("s1", 0)], total_ml=-0.0004 + 6e-4)}, {"s1"})["status"] == "STOP"


def test_grade_na_when_there_is_nothing_to_compare():
    assert AG.grade(_rows([1.0]), {}, {"s1"})["status"] == "NA" and AG.grade({}, {}, set())["status"] == "NA"


def _write_run(root, tag, scene, rows, rung="B", mode=None, seconds=50.0, used=None, plane=None):
    d = root / tag / rung / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{scene}.json").write_text(json.dumps({"scene": scene, "set": tag, "rung": rung, "tag": tag, "items": [dict(r, id=i) for i, r in rows], "skipped": [], "run": {"seconds": seconds}}))
    if mode is not None:
        side = {"scene": scene, "rung": rung, "refine_mode": mode, "given": {"rigid_t_med": 8.0, "rigid_r_med": 2.0, "raw_t_med": 12.0, "raw_r_med": 3.0}, "used": used or {"rigid_t_med": 2.0, "rigid_r_med": 0.5},
                "plane": plane or {"tilt_deg": 0.5, "gravity_fallback": False}}
        (d / f"{scene}.pose.json").write_text(json.dumps(side))


def _pub_csv(path, pub_by_arm_rung):
    cols = ["arm", "rung", "scene", "id", "name", "kind", "path", "convexity", "gt_ml", "total_ml"]
    with open(path, "w") as f:
        f.write(",".join(cols) + "\n")
        for (arm, rung), rows in pub_by_arm_rung.items():
            for (sc, i), r in sorted(rows.items()):
                f.write(",".join(str(x) for x in [arm, rung, sc, i, "x", "plate", r["path"], "", r["gt_ml"], r["total_ml"]]) + "\n")


def test_run_gates_g2_g3_on_runs_on_disk(tmp_path):
    scenes = ["s1", "s2", "s3"]
    pubB = {sc: {(sc, i): {"scene": sc, "id": i, "total_ml": 3.0 * (i + 1) + k, "gt_ml": 100.0, "path": "carve"} for i in range(2)} for k, sc in enumerate(scenes)}
    pubP = {sc: {(sc, i): {"scene": sc, "id": i, "total_ml": 1.0 * (i + 1) + k, "gt_ml": 100.0, "path": "plane" if i else "carve"} for i in range(2)} for k, sc in enumerate(scenes)}
    R_pub = {"T2": {"B": {k: v for sc in scenes for k, v in pubB[sc].items()}, "P": {k: v for sc in scenes for k, v in pubP[sc].items()}}}
    for sc in scenes:
        _write_run(tmp_path, "T2__C0", sc, [(i, dict(r)) for (s, i), r in pubB[sc].items()])
        mode = "refine" if sc == "s3" else "refused"
        rowsG = [(i, dict(r)) for (s, i), r in pubP[sc].items()]
        if sc == "s3":
            rowsG = [(i, dict(r, total_ml=r["total_ml"] + 7.0)) for i, r in rowsG]            # refined on GT poses: differs from P, and is not graded
        _write_run(tmp_path, "T2__G", sc, rowsG, mode=mode)
    runs = AG.load_runs(tmp_path, ["T2__C0", "T2__G"])
    g = AG.run_gates(runs, R_pub, ["T2"], scenes)
    assert g["G2"]["status"] == "PASS" and g["G3"]["status"] == "PASS" and not g["env_drift"] and not g["stop"]
    r3 = g["G3"]["per_arm"]["T2"]
    assert r3["scenes_graded"] == ["s1", "s2"] and r3["scenes_refined"] == ["s3"] and r3["n_items"] == 4
    # the published rung P re-run on the original (smoke wave) is information only: it never stops anything
    assert g["P_rerun"] == {}
    for sc in scenes:
        _write_run(tmp_path, "T2__C0", sc, [(i, dict(r, total_ml=r["total_ml"] + (0.5 if sc == "s2" else 0.0))) for (s, i), r in pubP[sc].items()], rung="P")
    g = AG.run_gates(AG.load_runs(tmp_path, ["T2__C0", "T2__G"], rungs=("B", "P")), R_pub, ["T2"], scenes)
    assert g["P_rerun"]["T2"]["status"] == "STOP" and g["P_rerun"]["T2"]["n_items"] == 6 and g["G2"]["status"] == "PASS" and not g["stop"]
    # environment drift on one C0 item: graded PASS_ENV_DRIFT, the flag is raised, the chain does not stop
    _write_run(tmp_path, "T2__C0", "s2", [(i, dict(r, total_ml=r["total_ml"] * 1.0005)) for (s, i), r in pubB["s2"].items()])
    g = AG.run_gates(AG.load_runs(tmp_path, ["T2__C0", "T2__G"]), R_pub, ["T2"], scenes)
    assert g["G2"]["status"] == "PASS_ENV_DRIFT" and g["env_drift"] and not g["stop"]
    # a path flip is a STOP
    rows = [(i, dict(r, path="plane" if r["path"] == "carve" else "carve")) for (s, i), r in pubB["s1"].items()]
    _write_run(tmp_path, "T2__C0", "s1", rows)
    g = AG.run_gates(AG.load_runs(tmp_path, ["T2__C0", "T2__G"]), R_pub, ["T2"], scenes)
    assert g["G2"]["status"] == "STOP" and g["stop"]


def test_run_gates_strict_and_missing_runs(tmp_path):
    pub = {(sc, 0): {"scene": sc, "id": 0, "total_ml": 1.0, "gt_ml": 100.0, "path": "carve"} for sc in ("s1", "s2")}
    R_pub = {"T0": {"B": pub, "P": pub}}
    _write_run(tmp_path, "T0__C0", "s1", [(0, pub[("s1", 0)])])
    _write_run(tmp_path, "T0__G", "s1", [(0, pub[("s1", 0)])], mode="none")
    (tmp_path / "T0__C0" / "B" / "T0__C0" / "s2.json").write_text(json.dumps({"scene": "s2", "error": "boom", "tb": ""}))
    runs = AG.load_runs(tmp_path, ["T0__C0", "T0__G"])
    assert runs["errors"][("T0__C0", "B")] == {"s2": "boom"}
    lax = AG.run_gates(runs, R_pub, ["T0"], ["s1", "s2"])
    assert lax["G2"]["status"] == "PASS" and lax["G2"]["per_arm"]["T0"]["scenes_missing"] == ["s2"]            # the reading rule counts missing scenes
    strict = AG.run_gates(runs, R_pub, ["T0"], ["s1", "s2"], strict=True)
    assert strict["G2"]["status"] == "STOP" and strict["stop"] and "s2" in strict["G2"]["per_arm"]["T0"]["why"]
    nothing = AG.run_gates(AG.load_runs(tmp_path / "none", ["T0__C0"]), R_pub, ["T0"], ["s1"])
    assert nothing["G2"]["status"] == "NA" and not nothing["stop"]


# ------------------------------------------------------------------------------------------------------------- the reading rule: numbers
def test_claim_a_labels_and_thresholds():
    a0 = 14.0
    assert AG.label_claim_a(a0, 9.0, -9.5, -8.0) == ("MOST", [])
    assert AG.label_claim_a(a0, 7.0, -9.0, -1.0) == ("MOST", [])                    # D >= 0.50 a(C0) exactly
    assert AG.label_claim_a(a0, 6.99, -9.0, -1.0) == ("PARTIAL", [])
    assert AG.label_claim_a(a0, 3.5, -6.0, -0.1) == ("PARTIAL", [])                 # D >= 0.25 a(C0) exactly
    assert AG.label_claim_a(a0, 3.49, -6.9, -0.1) == ("LITTLE", [])                # the interval excludes "most": lo > -0.50 a(C0) = -7
    assert AG.label_claim_a(a0, 9.0, -9.5, 0.0)[0] == "INCONCLUSIVE"               # hi_RF must be below 0
    assert AG.label_claim_a(a0, 5.0, -6.0, 0.2)[0] == "INCONCLUSIVE"
    assert AG.label_claim_a(a0, 1.0, -7.0, 2.0)[0] == "INCONCLUSIVE"               # lo_RF = -0.50 a(C0): not above it, "most" is not excluded
    assert AG.label_claim_a(a0, -2.0, 0.5, 3.5) == ("LITTLE", ["WORSE"])           # lo_RF > 0: the matched model raises the error
    assert AG.label_claim_a(a0, 0.0, -0.4, 0.4) == ("LITTLE", [])
    assert AG.label_claim_a(a0, float("nan"), -1, 1)[0] == "INCONCLUSIVE"


def test_claim_b_labels_use_gap_a_and_resolvability():
    gap = 12.0
    assert AG.is_resolvable(12.0, -3.0) and AG.is_resolvable(5.0, -0.1) and not AG.is_resolvable(4.99, -3.0) and not AG.is_resolvable(12.0, 0.0) and not AG.is_resolvable(float("nan"), -1)
    assert AG.label_claim_b(gap, 6.0, -8, -2, True) == ("MOST", []) and AG.label_claim_b(gap, 5.99, -8, -2, True) == ("PARTIAL", [])
    assert AG.label_claim_b(gap, 3.0, -8, -2, True) == ("PARTIAL", []) and AG.label_claim_b(gap, 2.99, -5.9, -2, True) == ("LITTLE", [])
    assert AG.label_claim_b(gap, 2.99, -6.0, 1.0, True)[0] == "INCONCLUSIVE" and AG.label_claim_b(gap, 7.0, -8, 0.5, True)[0] == "INCONCLUSIVE"
    assert AG.label_claim_b(gap, -1.0, 0.2, 3.0, True) == ("LITTLE", ["RF raises the error (interval above 0)"])     # the remark WORSE is claim A's (section 5); claim B says the same plainly
    assert AG.label_claim_b(gap, 9.0, -10, -8, False) == ("NOT RESOLVABLE", [])


def test_loss_status_rules():
    assert AG.loss_status(8.4, 0.7, 19.4, 8.4) == "PERSISTS"
    assert AG.loss_status(6.0, 1.0, 12.0, 8.0) == "PERSISTS"                         # 0.75 L_C0 exactly (8.0: exactly representable factors)
    assert AG.loss_status(5.99, 1.0, 12.0, 8.0) == "PARTLY"
    assert AG.loss_status(2.0, -3.0, 6.0, 8.0) == "GONE"                             # <= 0.25 L_C0 and the interval contains 0
    assert AG.loss_status(2.01, -3.0, 6.0, 8.0) == "PARTLY"
    assert AG.loss_status(2.0, 0.3, 4.0, 8.0) == "PARTLY"                            # small but the interval excludes 0
    assert AG.loss_status(4.0, -2.0, 9.0, 8.0) == "PARTLY"
    assert AG.loss_status(1.0, -1.0, 3.0, -2.0) == "NO LOSS AT C0" and AG.loss_status(float("nan"), 0, 0, 1) == "n/a"


def test_flag_rules():
    assert AG.flag_absorbed(5.0, 5.5, 1.0, 1.05) and not AG.flag_absorbed(5.0, 6.5, 1.0, 1.05) and not AG.flag_absorbed(5.0, 5.5, 0.7, 1.05)     # < 20 % in BOTH
    assert not AG.flag_absorbed(4.0, 5.0, 1.0, 1.0) and AG.flag_absorbed(4.01, 5.0, 1.0, 1.0)                                                       # exactly 20 % is not "less than"
    assert AG.flag_non_monotone({"G": 5.0, "K25": 3.5, "K50": 8.0, "C0": 14.0}) and not AG.flag_non_monotone({"G": 5.0, "K25": 4.0, "K50": 8.0, "C0": 14.0})     # a decrease of exactly 1.0 is not "more than"
    assert AG.flag_non_monotone({"G": 5.0, "K25": 6.0, "K50": 9.0, "C0": 7.9}) and not AG.flag_non_monotone({"G": 5.0, "K25": 6.0, "K50": 9.0, "C0": 14.0})
    assert AG.tag("T0", "R2") == "T0__R1" and AG.tag("T0", "RT") == "T0__RF" and AG.tag("T0", "R2off") == "T0__R1off" and AG.tag("T2", "R2") == "T2__R2" and AG.tag("T6", "C0") == "T6__C0"


# ------------------------------------------------------------------------------------------------------------- the reading rule: synthetic tables through read_arm / read_all
def mk_R(tables, n_items=3):
    """tables[arm][cond] = APE %, a float or one value per scene (21); rows: gt_ml 100 and total_ml = APE (so strict APE = value, signed = +value)."""
    R = {}
    for arm, conds in tables.items():
        for cond, v in conds.items():
            vals = np.broadcast_to(np.asarray(v, float), (len(SCENES),))
            R[AG.tag(arm, cond)] = {"B": {(s, j): {"scene": s, "id": j, "total_ml": float(vals[i]), "gt_ml": 100.0, "path": "carve"} for i, s in enumerate(SCENES) for j in range(n_items)}}
    return R


def mk_meta(arm, cond, modes="refine", used_t=2.0, used_r=0.5, scenes=SCENES):
    meta = {}
    for i, s in enumerate(scenes):
        m = modes[i] if isinstance(modes, (list, tuple)) else modes
        meta[(AG.tag(arm, cond), "B", s)] = {"scene": s, "refine_mode": m, "used": {"rigid_t_med": used_t, "rigid_r_med": used_r}, "given": {"rigid_t_med": 8.0, "rigid_r_med": 2.0}, "plane": {"tilt_deg": 0.4, "gravity_fallback": False}}
    return meta


def _noise(seed=0, sd=1.0):
    return np.random.default_rng(seed).normal(0, sd, len(SCENES))


def read(R, meta, arm, **kw):
    return AG.read_arm(R, meta, arm, SCENES, boot=B, **kw)


@pytest.mark.parametrize("rf,label,rem", [(5.0, "MOST", []), (9.0, "PARTIAL", []), (13.5, "LITTLE", []), (16.0, "LITTLE", ["WORSE"])])
def test_claim_a_end_to_end_t2(rf, label, rem):
    r = read(mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": rf}}), {}, "T2")
    assert (r["label"], r["remarks"][:len(rem)]) == (label, rem)
    assert r["claim_basis"]["a_C0"][0] == 14.0 and r["gap"]["gap_pts"] == 8.0 and r["gap"]["resolvable"] and r["floor"][0] == pytest.approx(1 - 6.0 / 14.0)


def test_claim_a_inconclusive_when_the_interval_straddles_a_threshold():
    rf = np.where(np.arange(21) < 11, 2.0, 14.0)                     # the median flips between 2 and 14 under resampling: the interval reaches Delta = 0
    r = read(mk_R({"T0": {"C0": 14.0, "G": 6.0, "RF": rf}}), {}, "T0")
    assert r["label"] == "INCONCLUSIVE" and r["conditions"]["RF"]["delta"][2] >= 0


def test_claim_a_arm_not_resolvable_keeps_its_label_but_says_so():
    r = read(mk_R({"T0": {"C0": 14.0, "G": 11.0, "RF": 13.0}}), {}, "T0")
    assert r["gap"]["gap_pts"] == 3.0 and not r["gap"]["resolvable"] and r["label"] == "LITTLE" and any("NOT RESOLVABLE" in x for x in r["remarks"])


@pytest.mark.parametrize("rf,label", [(13.0, "MOST"), (16.0, "PARTIAL"), (19.5, "LITTLE"), (22.0, "LITTLE")])
def test_claim_b_end_to_end_t6(rf, label):
    r = read(mk_R({"T6": {"C0": 20.0, "G": 8.0, "RF": rf}}), {}, "T6")
    assert r["label"] == label and r["gap"]["gap_pts"] == 12.0 and r["gap"]["resolvable"]
    assert (r["remarks"] == ["RF raises the error (interval above 0)"]) == (rf == 22.0) and "WORSE" not in r["remarks"]


def test_claim_b_not_resolvable_and_inconclusive():
    r = read(mk_R({"T6s": {"C0": 20.0, "G": 17.0, "RF": 12.0}}), {}, "T6s")
    assert r["label"] == "NOT RESOLVABLE" and not r["gap"]["resolvable"]
    g = np.where(np.arange(21) < 11, 8.0, 22.0)                       # G median 8 (Gap_A 12) but the interval of Delta_G reaches +2: hi_G >= 0, so not resolvable
    r = read(mk_R({"T6": {"C0": 20.0, "G": g, "RF": 13.0}}), {}, "T6")
    assert r["gap"]["gap_pts"] == 12.0 and r["gap"]["hi_G"] >= 0 and not r["gap"]["resolvable"] and r["label"] == "NOT RESOLVABLE"
    rf = np.where(np.arange(21) < 11, 13.0, 25.0)                     # resolvable arm, noisy RF: the interval reaches Delta_RF >= 0
    r = read(mk_R({"T6": {"C0": 20.0, "G": 8.0, "RF": rf}}), {}, "T6")
    assert r["gap"]["resolvable"] and r["conditions"]["RF"]["delta"][2] >= 0 and r["label"] == "INCONCLUSIVE"


def test_missing_scenes_gate_and_g1_decide_whether_a_label_is_issued():
    tabs = {"T2": {"C0": 14.0, "G": 6.0, "RF": 5.0}}
    R = mk_R(tabs)
    assert read(R, {}, "T2")["label"] == "MOST"
    for s in SCENES[:2]:                                              # two scenes missing for RF: still labelled
        R[AG.tag("T2", "RF")]["B"] = {k: v for k, v in R[AG.tag("T2", "RF")]["B"].items() if k[0] != s}
    r = read(R, {}, "T2")
    assert r["label"] == "MOST" and len(r["missing_scenes"]) == 2 and r["conditions"]["RF"]["n_scenes"] == 19
    R[AG.tag("T2", "RF")]["B"] = {k: v for k, v in R[AG.tag("T2", "RF")]["B"].items() if k[0] != SCENES[5]}
    r = read(R, {}, "T2")
    assert r["label"] == "INCONCLUSIVE" and "3 scenes" in r["label_reason"]
    r = read(mk_R(tabs), {}, "T2", gates={"stop": True, "env_drift": False})
    assert r["label"] == "INCONCLUSIVE" and r["gate_failed"] and "plumbing gate STOP" in r["label_reason"]                  # section 5: INCONCLUSIVE also covers a failed plumbing gate (no label)
    r = read(mk_R(tabs), {}, "T2", g1_ok=False)
    assert r["label"] == "INCONCLUSIVE" and r["gate_failed"] and "G1" in r["label_reason"]
    assert not read(mk_R(tabs), {}, "T2", gates={"stop": False, "env_drift": False}, g1_ok=True)["gate_failed"]
    r = read(mk_R({"T2": {"C0": 14.0, "G": 6.0}}), {}, "T2")                      # no RF run at all
    assert r["label"] == "INCONCLUSIVE" and "missing" in r["label_reason"]


def test_flag_env_drift_is_printed_next_to_the_label():
    r = read(mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": 5.0}}), {}, "T2", gates={"stop": False, "env_drift": True})
    assert r["label"] == "MOST" and "ENV-DRIFT" in r["flags"]
    assert "ENV-DRIFT" not in read(mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": 5.0}}), {}, "T2", gates={"stop": False, "env_drift": False})["flags"]


def test_flag_absorbed_from_the_poses_the_fusion_used():
    R = mk_R({"T6": {"C0": 20.0, "G": 8.0, "RF": 19.0}})
    meta = {**mk_meta("T6", "C0", used_t=5.5, used_r=1.05), **mk_meta("T6", "RF", used_t=5.0, used_r=1.0)}
    assert "ABSORBED" in read(R, meta, "T6")["flags"]
    meta = {**mk_meta("T6", "C0", used_t=5.5, used_r=1.05), **mk_meta("T6", "RF", used_t=3.0, used_r=1.0)}
    r = read(R, meta, "T6")
    assert "ABSORBED" not in r["flags"] and r["absorbed"]["rf_t"] == 3.0 and not r["absorbed"]["flag"]
    assert "absorbed" not in read(R, {}, "T6")                                       # no sidecars: not evaluable


def test_flag_refusal_dominated_at_a_quarter_of_the_scenes():
    R = mk_R({"T6": {"C0": 20.0, "G": 8.0, "RF": 13.0}})
    six = ["refused"] * 6 + ["refine"] * 15                                          # 6 / 21 = 28.6 %
    five = ["refused"] * 5 + ["refine"] * 16                                         # 5 / 21 = 23.8 %
    r = read(R, {**mk_meta("T6", "C0"), **mk_meta("T6", "RF", modes=six)}, "T6")
    assert any(f.startswith("REFUSAL-DOMINATED") and "RF" in f for f in r["flags"]) and r["refusal"]["RF"]["refused"] == 6
    r = read(R, {**mk_meta("T6", "C0"), **mk_meta("T6", "RF", modes=five)}, "T6")
    assert not any(f.startswith("REFUSAL") for f in r["flags"])
    r = read(R, {**mk_meta("T6", "C0", modes=["none"] * 6 + ["refine"] * 15), **mk_meta("T6", "RF")}, "T6")                # 'none' leaves the injected poses raw as well
    assert any(f.startswith("REFUSAL-DOMINATED") and "C0" in f for f in r["flags"])


def test_flag_non_monotone_along_kappa():
    base = {"C0": 14.0, "RF": 5.0}
    r = read(mk_R({"T2": {**base, "G": 5.0, "K25": 3.5, "K50": 8.0}}), {}, "T2")
    assert any(f.startswith("NON-MONOTONE") for f in r["flags"]) and r["non_monotone"]["medians"] == {"G": 5.0, "K25": 3.5, "K50": 8.0, "C0": 14.0}
    r = read(mk_R({"T2": {**base, "G": 5.0, "K25": 5.8, "K50": 9.0}}), {}, "T2")
    assert not any(f.startswith("NON-MONOTONE") for f in r["flags"]) and r["non_monotone"]["flag"] is False
    assert "non_monotone" not in read(mk_R({"T2": {**base, "G": 5.0}}), {}, "T2")                # tier 2 absent: not evaluable


def test_flag_fragile_when_the_label_changes_under_replicates_rflo_rfhi_or_rt():
    base = {"C0": 14.0, "G": 6.0, "RF": 5.0}
    r = read(mk_R({"T2": {**base, "RFlo": 9.0, "RFhi": 5.0}}), {}, "T2")                      # RFlo: PARTIAL instead of MOST
    assert r["label"] == "MOST" and any(f.startswith("FRAGILE") and "RFlo: PARTIAL" in f for f in r["flags"]) and r["alt_labels"] == {"RFlo": "PARTIAL", "RFhi": "MOST"}
    r = read(mk_R({"T2": {**base, "RFk1": 11.0, "RFk2": 11.0}}), {}, "T2")                    # pooled per-item mean APE 9: PARTIAL
    assert any(f.startswith("FRAGILE") and "RFpool: PARTIAL" in f for f in r["flags"])
    r = read(mk_R({"T2": {**base, "RFk1": 5.0, "RFk2": 5.0, "RFlo": 5.5, "RFhi": 4.0}}), {}, "T2")
    assert not any(f.startswith("FRAGILE") for f in r["flags"]) and set(r["alt_labels"]) == {"RFpool", "RFlo", "RFhi"}
    t6 = {"C0": 20.0, "G": 8.0, "RF": 13.0}
    r = read(mk_R({"T6": {**t6, "RT": 17.5}}), {}, "T6")                                      # claim B read with RT: D = 2.5 < 0.25 Gap_A: LITTLE instead of MOST
    assert r["label"] == "MOST" and any(f.startswith("FRAGILE") and "RT: LITTLE" in f for f in r["flags"])
    assert not any(f.startswith("FRAGILE") for f in read(mk_R({"T6": {**t6, "RT": 13.5}}), {}, "T6")["flags"])
    assert "RT" not in read(mk_R({"T2": {**base, "RT": 13.5}}), {}, "T2").get("alt_labels", {})  # RT is a claim B reading only
    assert read(mk_R({"T2": base}), {}, "T2")["alt_labels"] == {}                              # tiers 2 / 3 absent: nothing to test, no flag


def test_twins_ladder_dose_response_per_scene_and_modes_are_reported():
    tabs = {"T2": {"C0": 14.0, "G": 6.0, "RF": 8.0, "C0off": 10.0, "RFoff": 9.0, "R1": 11.0, "R2": 10.0, "RT": 9.0, "K25": 8.0, "K50": 10.5}}
    modes = ["refine"] * 18 + ["refused"] * 3
    meta = {**mk_meta("T2", "C0", modes=modes), **mk_meta("T2", "G", modes="refused"), **mk_meta("T2", "RF")}
    r = read(mk_R(tabs), meta, "T2")
    assert r["twins"]["C0off"]["delta"][0] == -4.0 and r["twins"]["C0off"]["ape"][0] == 10.0 and r["twins"]["C0off"]["ape_ref"][0] == 14.0         # off against on, same poses
    assert r["twins"]["RFoff"]["delta"][0] == 1.0 and set(r["twins"]) == {"C0off", "RFoff"}
    assert len(r["per_scene"]) == 21 and r["per_scene"][0] == {"scene": SCENES[0], "n": 3, "C0": 14.0, "G": 6.0, "RF": 8.0, "RF_minus_C0": -6.0, "G_minus_C0": -8.0}
    assert r["modes_by_scene"]["C0"][SCENES[0]] == "refine" and r["modes_by_scene"]["C0"][SCENES[20]] == "refused" and "C0off" not in r["modes_by_scene"]
    assert r["poses"]["C0"]["modes"] == {"refine": 18, "refused": 3} and r["poses"]["C0"]["gravity_fallback_rate"] == 0.0 and r["poses"]["C0"]["plane_tilt_deg_med"] == 0.4
    assert r["poses"]["RF"]["used_rigid_t_med_ci"] == [2.0, 2.0]
    md = AG.render_md({"arms": {"T2": r}, "gates": None})
    for needle in ("median of the paired item differences", "### T2: per-scene paired difference of the median item APE, condition - C0", "| R2 - C0 |", "D_R2 [CI]", "### T2: Ladder (C0, R1, R2, RF, RT)", "### T2: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)", "### T2: refinement twins", "| C0off vs C0 |", "### T2: per scene", "| A / R / A |", "| R / R / A |"):
        assert needle in md, needle


def test_t0_aliases_are_read_from_r1_and_rf():
    R = mk_R({"T0": {"C0": 14.0, "G": 6.0, "RF": 5.0, "R1": 9.0, "R1off": 12.0}})
    r = read(R, {}, "T0")
    assert r["conditions"]["R2"]["ape"][0] == 9.0 and r["conditions"]["RT"]["ape"][0] == 5.0 and r["conditions"]["R2off"]["ape"][0] == 12.0
    assert r["conditions"]["R1"]["delta"] == r["conditions"]["R2"]["delta"]


def test_loss_t6_against_t2_and_the_statement_under_ground_truth_poses():
    tabs = {"T2": {"C0": 11.5, "G": 7.0, "RF": 8.0, "RT": 9.0}, "T6": {"C0": 20.0, "G": 14.0, "RF": 12.0, "RT": 16.0}}
    res = AG.read_all(mk_R(tabs), {}, ["T2", "T6"], SCENES, boot=B)
    L = res["loss_T6_vs_T2"]
    assert L["C0"]["delta"][0] == pytest.approx(8.5) and L["C0"]["status"] == "reference"
    assert L["G"]["delta"][0] == pytest.approx(7.0) and L["G"]["status"] == "PERSISTS" and res["loss_persists_under_G"]            # 7.0 >= 0.75 x 8.5
    assert L["RF"]["delta"][0] == pytest.approx(4.0) and L["RF"]["status"] == "PARTLY" and L["RT"]["status"] == "PERSISTS"
    tabs = {"T2": {"C0": 11.5, "G": 7.0 + _noise(2, 2.5), "RF": 8.0}, "T6": {"C0": 20.0, "G": 7.2 + _noise(3, 2.5), "RF": 12.0}}      # perfect poses remove the loss: GONE (interval contains 0)
    res = AG.read_all(mk_R(tabs), {}, ["T2", "T6"], SCENES, boot=B)
    assert res["loss_T6_vs_T2"]["G"]["status"] == "GONE" and not res["loss_persists_under_G"]


def test_read_all_without_t2_or_t6_has_no_loss_block():
    res = AG.read_all(mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": 5.0}}), {}, ["T2"], SCENES, boot=B)
    assert "loss_T6_vs_T2" not in res and res["arms"]["T2"]["label"] == "MOST"


def test_below_target_is_descriptive_and_needs_the_upper_bound():
    r = read(mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": 9.0}}), {}, "T2")
    assert r["conditions"]["G"]["below_target"] and r["conditions"]["RF"]["below_target"] and not r["conditions"]["C0"]["below_target"]
    noisy = np.where(np.arange(21) % 2 == 0, 4.0, 22.0)
    r = read(mk_R({"T2": {"C0": 14.0, "G": noisy, "RF": 9.0}}), {}, "T2")
    assert r["conditions"]["G"]["ape"][0] < 10 and not r["conditions"]["G"]["below_target"]       # median below 10 but the upper bound is not


# ------------------------------------------------------------------------------------------------------------- loading, report, CLI, match check
def test_gate_tolerance_basis_is_a_declared_constant_with_the_first_reading_available():
    """A3.1: the 0.1 % is taken of the item's volume V_final (the published total_ml is a signed error and can be close to zero); the first implementation took it of |total_ml| (basis 'total_ml'), one argument away."""
    assert AG.GATE_REL_BASIS == "volume" and AG.GATE_ABS_ML == 1e-6 and AG.GATE_REL == 1e-3
    pub = {("s1", 0): {"scene": "s1", "id": 0, "total_ml": 0.5, "gt_ml": 100.0, "path": "carve"}}
    new = {("s1", 0): {"scene": "s1", "id": 0, "total_ml": 0.5 + 5e-3, "gt_ml": 100.0, "path": "carve"}}         # 5e-3 mL: 1 % of the published total_ml, 0.005 % of the volume
    assert AG.grade(pub, new, {"s1"})["status"] == "PASS_ENV_DRIFT" and AG.grade(pub, new, {"s1"}, basis="total_ml")["status"] == "STOP"
    assert AG.grade(pub, new, {"s1"})["rel_basis"] == "volume" and AG.grade(pub, new, {"s1"}, basis="total_ml")["rel_basis"] == "total_ml"
    with pytest.raises(ValueError):
        AG.grade(pub, new, {"s1"}, basis="something else")


def test_strict_g3_stops_on_a_g_run_without_sidecar_and_lax_does_not(tmp_path):
    pub = {(sc, 0): {"scene": sc, "id": 0, "total_ml": 1.0, "gt_ml": 100.0, "path": "carve"} for sc in ("s1", "s2")}
    R_pub = {"T0": {"B": pub, "P": pub}}
    _write_run(tmp_path, "T0__C0", "s1", [(0, pub[("s1", 0)])])
    _write_run(tmp_path, "T0__G", "s1", [(0, pub[("s1", 0)])], mode=None)                                          # the hook recorded nothing
    runs = AG.load_runs(tmp_path, ["T0__C0", "T0__G"])
    g = AG.run_gates(runs, R_pub, ["T0"], ["s1"], strict=True)
    assert g["G3"]["status"] == "STOP" and g["stop"] and "no sidecar" in g["G3"]["per_arm"]["T0"]["why"]
    lax = AG.run_gates(runs, R_pub, ["T0"], ["s1"])
    assert lax["G3"]["status"] == "NA" and not lax["stop"] and lax["G3"]["per_arm"]["T0"]["scenes_unclassified"] == ["s1"]


def test_g1_not_verified_is_flagged_when_no_g1_report_is_given():
    R = mk_R({"T2": {"C0": 14.0, "G": 6.0, "RF": 5.0}})
    r = read(R, {}, "T2")
    assert any(f.startswith("G1 NOT VERIFIED") for f in r["flags"]) and r["label"] == "MOST"
    assert not any(f.startswith("G1") for f in read(R, {}, "T2", g1_ok=True)["flags"])
    md = AG.render_md({"arms": {"T2": r}, "gates": {"G2": {"status": "PASS", "per_arm": {}}, "G3": {"status": "NA", "per_arm": {}}, "env_drift": False, "stop": False}})
    assert "G1 NOT VERIFIED" in md and "no g1.json was given" in md and "G3 is NA" in md


def test_refusal_is_reported_for_every_refinement_on_condition_and_unrecorded_scenes_are_counted():
    tabs = {"T6": {"C0": 20.0, "G": 8.0, "RF": 13.0, "R1": 15.0, "C0off": 18.0}}
    meta = {**mk_meta("T6", "C0", modes=["refused"] * 3 + ["refine"] * 18), **mk_meta("T6", "RF", scenes=SCENES[:15]), **mk_meta("T6", "R1", modes="refused")}
    r = read(mk_R(tabs), meta, "T6")
    assert set(r["refusal"]) == {"C0", "G", "RF", "R1"}                                                           # C0off has the refinement OFF: nothing to refuse
    assert r["refusal"]["RF"]["n"] == 15 and r["refusal"]["RF"]["n_unrecorded"] == 6 and r["refusal"]["R1"]["share"] == 1.0 and r["refusal"]["C0"]["refused"] == 3
    assert r["refusal"]["G"] == {"n": 0, "n_unrecorded": 21, "share": None}


def test_remark_when_g_and_rf_rest_on_different_item_sets():
    R = mk_R({"T6s": {"C0": 20.0, "G": 8.0, "RF": 13.0}})
    del R[AG.tag("T6s", "G")]["B"][(SCENES[3], 1)]                                                                  # the item sets of the two comparisons with C0 differ by one item
    r = read(R, {}, "T6s")
    assert any("different item sets" in x for x in r["remarks"]) and r["conditions"]["G"]["n"] == r["conditions"]["RF"]["n"] - 1


def test_cli_agg_end_to_end_on_synthetic_runs(tmp_path):
    """Published rows (B and P) and re-runs written to disk: C0 = the published B rows, G = the published P rows (refinement refused on GT poses), RF generated; every scene has the same +0.1 / +0.2
    offset in every condition, so the paired differences are exact and the labels are known: T0 MOST, T2 MOST, T6s PARTIAL, T6 MOST."""
    runs = tmp_path / "runs"
    ape_b, ape_p, ape_rf = {"T0": 14.0, "T2": 11.0, "T6s": 20.0, "T6": 20.0}, {"T0": 6.0, "T2": 5.0, "T6s": 8.0, "T6": 8.0}, {"T0": 6.5, "T2": 5.0, "T6s": 15.0, "T6": 12.0}
    off = lambda k: 0.1 * (k % 3)                                                      # noqa: E731
    mk = lambda sc, k, v, path="carve": {"scene": sc, "total_ml": v + off(k), "gt_ml": 100.0, "path": path}      # noqa: E731
    pub = {}
    for arm in AG.ARMS:
        pub[(arm, "B")] = {(sc, i): mk(sc, k, ape_b[arm]) for k, sc in enumerate(SCENES) for i in range(2)}
        pub[(arm, "P")] = {(sc, i): mk(sc, k, ape_p[arm]) for k, sc in enumerate(SCENES) for i in range(2)}
    _pub_csv(tmp_path / "items.csv", pub)
    for arm in AG.ARMS:
        for k, sc in enumerate(SCENES):
            _write_run(runs, f"{arm}__C0", sc, [(i, dict(pub[(arm, "B")][(sc, i)])) for i in range(2)], mode="refine", used={"rigid_t_med": 5.5, "rigid_r_med": 1.0}, seconds=80.0)
            _write_run(runs, f"{arm}__G", sc, [(i, dict(pub[(arm, "P")][(sc, i)])) for i in range(2)], mode="refused", used={"rigid_t_med": 0.0, "rigid_r_med": 0.0})
            _write_run(runs, f"{arm}__RF", sc, [(i, mk(sc, k, ape_rf[arm])) for i in range(2)], mode="refine", used={"rigid_t_med": 3.0, "rigid_r_med": 0.8}, seconds=50.0)
    (tmp_path / "scenes.txt").write_text("\n".join(SCENES) + "\n")
    (tmp_path / "g1.json").write_text(json.dumps({"ok": True}))
    out = tmp_path / "out"
    rc = AG.main(["agg", "--runs", str(runs), "--published", str(tmp_path / "items.csv"), "--scenes", str(tmp_path / "scenes.txt"), "--g1", str(tmp_path / "g1.json"), "--out", str(out), "--boot", "40"])
    assert rc == 0
    res = json.loads((out / "summary.json").read_text())
    assert {a: res["arms"][a]["label"] for a in AG.ARMS} == {"T0": "MOST", "T2": "MOST", "T6s": "PARTIAL", "T6": "MOST"}
    assert res["gates"]["G2"]["status"] == "PASS" and res["gates"]["G3"]["status"] == "PASS" and not res["gates"]["stop"] and not res["gates"]["env_drift"]
    assert all(res["arms"][a]["flags"] == [] and res["arms"][a]["gap"]["resolvable"] for a in AG.ARMS)
    assert res["arms"]["T6"]["gap"]["gap_pts"] == pytest.approx(12.0) and res["arms"]["T6"]["conditions"]["RF"]["D"][0] == pytest.approx(8.0)
    assert res["arms"]["T2"]["poses"]["RF"]["used_rigid_t_med"] == 3.0 and res["arms"]["T2"]["poses"]["C0"]["modes"] == {"refine": 21} and res["arms"]["T2"]["poses"]["G"]["modes"] == {"refused": 21}
    assert res["loss_T6_vs_T2"]["C0"]["delta"][0] == pytest.approx(9.0) and res["loss_T6_vs_T2"]["G"]["delta"][0] == pytest.approx(3.0)
    assert res["g1"] == {"provided": True, "ok": True} and res["seconds_median"]["T2__RF"] == 50.0 and res["seconds_median"]["T6__C0"] == 80.0
    md = (out / "summary.md").read_text()
    assert "The four primary readings" in md and "Plumbing gates" in md and "T6 against T2" in md and "below the 10 % target" in md
    assert "| T0 | A | **MOST** |" in md and "| T6s | B | **PARTIAL** |" in md
    assert (out / "items.csv").read_text().startswith("tag,rung,scene,id")
    # gates CLI: one scene, strict; exit 0 on PASS, 3 on STOP (a path flip in the re-run C0)
    gj = tmp_path / "gates.json"
    assert AG.main(["gates", "--runs", str(runs), "--published", str(tmp_path / "items.csv"), "--arms", "T2,T6", "--scenes", SCENES[0], "--strict", "--out", str(gj)]) == 0
    assert json.loads(gj.read_text())["G2"]["status"] == "PASS"
    _write_run(runs, "T2__C0", SCENES[0], [(i, dict(pub[("T2", "B")][(SCENES[0], i)], path="plane")) for i in range(2)], mode="refine")
    assert AG.main(["gates", "--runs", str(runs), "--published", str(tmp_path / "items.csv"), "--arms", "T2", "--scenes", SCENES[0], "--strict", "--out", str(gj)]) == 3
    assert json.loads(gj.read_text())["stop"] is True
    # a failed gate leaves the tables and withholds the labels
    rc = AG.main(["agg", "--runs", str(runs), "--published", str(tmp_path / "items.csv"), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(tmp_path / "out2"), "--boot", "20"])
    res = json.loads((tmp_path / "out2" / "summary.json").read_text())
    assert res["gates"]["stop"] and all(res["arms"][a]["label"] == "INCONCLUSIVE" and res["arms"][a]["gate_failed"] for a in AG.ARMS) and res["arms"]["T2"]["conditions"]["RF"]["n"] > 0
    assert "INCONCLUSIVE (plumbing gate STOP: no label issued)" in (tmp_path / "out2" / "summary.md").read_text()


def test_cons_table_reference_values_come_from_the_committed_files(tmp_path):
    tab = AG.cons_table(tmp_path)                                    # no run directories: only the reference columns
    real = tab["reference"]["real"]
    assert round(real["t_mm"], 2) == 3.41 and round(real["r_deg"], 3) == 0.224 and round(real["plane.normal_rms_deg"], 3) == 0.789 and round(real["t_vert_mm"], 3) == 0.546
    assert round(real["summary.gap_first_last_t_mm"], 2) == 4.91 and round(real["summary.gap_first_last_r_deg"], 3) == 0.847
    # the 6-scene constants are the table of docs/SIM_V2.md lines 61-68
    rows = {ln.split("|")[1].strip(): [c.strip() for c in ln.strip("|").split("|")[1:]] for ln in _doc_rows(SIM_V2, "| statistic | real | v1 (6 scenes)", 6)}
    s6 = AG.SIM_V2_6SCENE
    assert [str(x) for x in s6["icp_r_deg"]] == rows["ICP rotation correction (deg)"][:3] and [str(x) for x in s6["icp_t_mm"]] == rows["ICP translation correction (mm)"][:3]
    assert [str(x) for x in s6["normal_rms_deg"]] == rows["table-normal spread RMS (deg)"][:3] and [str(x) for x in s6["t_vert_mm"]] == rows["correction along table normal (mm)"][:3]
    assert [str(x) for x in s6["resid_after_mm"]] == rows["residual after ICP (mm)"][:3]
    assert ["%s / %s" % (a, b) for a, b in zip(s6["gap_t_mm"], s6["gap_r_deg"])] == rows["first-vs-last gap, t (mm) / r (deg)"][:3]


def test_cons_table_on_synthetic_consistency_jsons(tmp_path):
    for combo, k in (("T0__C0", 1.0), ("T0__RF", 0.5), ("T6__C0", 2.0)):
        d = tmp_path / combo
        d.mkdir()
        for sc in ("s1", "s2", "s3"):
            fr = [{"t_mm": k * x, "r_deg": 0.1 * k * x, "t_vert_mm": 0.2 * x, "resid_after_mm": 0.5} for x in (1.0, 2.0, 3.0)]
            rec = {"scan": sc, "cond": "D", "summary": {"gap_first_last_t_mm": 4.0 * k, "gap_first_last_r_deg": 0.5 * k}, "plane": {"normal_rms_deg": 0.8 * k}, "steps": {}, "frames": fr}
            (d / f"{sc}.D.n24.json").write_text(json.dumps(rec))
    tab = AG.cons_table(tmp_path)
    assert set(tab["groups"]) == {"T0__C0", "T0__RF", "T6__C0"}
    g = tab["groups"]
    assert g["T0__C0"]["t_mm"] == 2.0 and g["T0__RF"]["t_mm"] == 1.0 and g["T6__C0"]["plane.normal_rms_deg"] == 1.6 and g["T0__C0"]["n_scans"] == 3
    md = AG.cons_md(tab)
    assert "ICP translation correction (mm)" in md and "T0__RF" in md and "Reported, never used to tune" in md


def test_lowring_table_cli_prints_the_table(capsys):
    assert AG.main(["lowring-table", "--boot", "30"]) == 0
    assert "| T6 | B | 66 |" in capsys.readouterr().out
