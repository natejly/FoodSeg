"""Tests of tier 1b of the posereal study (docs/POSE_REALISTIC.md amendment A2 items 4 and 5; A3 item 15): gate G4 on the forced-carve twins, the twin tables and contrasts, sigma by frame subset
rebuilt from the sidecar histograms, the CLI, and that tiers 1 to 3 are read exactly as before.

Run from pipeline/ with the repo root on PYTHONPATH:   PYTHONPATH=<repo>:. python -m pytest tests/test_par_posereal_1b.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

from eval import par_posereal as PP
from eval import par_posereal_1b as B1
from eval import par_posereal_agg as AG
from eval import par_posereal_run as PR

REPO = Path(__file__).resolve().parents[2]
SCENES = [f"s9{i:05d}" for i in range(6)]
B = 40


# ------------------------------------------------------------------------------------------------------------- synthetic runs
def item_rows(vals, path="carve", sigma=8.0, gt=100.0):
    return [(i, {"total_ml": float(v), "gt_ml": gt, "path": path, "sigma_mm": sigma, "name": "x"}) for i, v in enumerate(vals)]


def carve_block(sigma, used=True):
    return {"mode": "auto", "used": used, "why": "ok" if used else "sigma outside range", "sigma_mm": sigma, "margin_mm": sigma, "gate_centre": "food"}


def write_run(root, tag, scene, rows, sigma=8.0, used=True, side=None, with_carve=True):
    d = Path(root) / tag / "B" / tag
    d.mkdir(parents=True, exist_ok=True)
    z = {"scene": scene, "set": tag, "rung": "B", "tag": tag, "items": [dict(r, id=i) for i, r in rows], "skipped": [], "run": {"seconds": 60.0}}
    if with_carve:
        z["run"]["carve"] = carve_block(sigma, used)
    (d / f"{scene}.json").write_text(json.dumps(z))
    if side is not None:
        (d / f"{scene}.pose.json").write_text(json.dumps(side))


def sigma_block(rng, view_sds, view_index, elev, tilt=1.0, fallback=False, px=3000):
    """A sidecar `sigma` block from per-view residual scales (mm): histograms of |N(0, sd)| clipped to the 20 mm band, and the exact estimator value of the pooled residuals."""
    res = []
    for sd in view_sds:
        r = np.abs(rng.normal(0, sd, px)) / 1e3
        res.append(r[r < 0.02])
    hist = [PR.hist_counts(r) for r in res]
    exact = 1.4826 * np.median(np.concatenate(res)) * 1e3
    return {"schema": 1, "recorded": True, "calls": 1, "sigma_hook_mm": float(exact), "n_views": len(res), "stride": 3, "band_mm": 20.0, "bins": 200, "bin_mm": 0.1, "n_px": [len(r) for r in res], "hist": hist,
            "view_index": list(view_index), "elev_true_deg": None if elev is None else [float(e) for e in elev], "plane_tilt_deg": tilt, "gravity_fallback": fallback}, float(exact), res


def arm_views(arm, steep_sd, low_sd):
    """(view_sds, view_index, elevations) of one scene of an arm: T0 24 steep frames; T2 24 stock + 8 low; T6 64 frames of which the upper half is at 40-70 deg and the lower half at 15-30 deg."""
    if arm == "T0":
        return [steep_sd] * 24, range(24), np.linspace(30, 80, 24)
    if arm == "T2":
        return [steep_sd] * 24 + [low_sd] * 8, range(32), np.r_[np.linspace(34, 60, 24), np.full(8, 20.0)]
    return [steep_sd] * 32 + [low_sd] * 32, range(64), np.r_[np.linspace(40, 70, 32), np.linspace(15, 30, 32)]


def build_study(root, arms=("T2", "T6"), scenes=SCENES, twin_delta=None, gate_off=(), seed=0, with_twins=True, twin_sigma_shift=0.0):
    """Runs of C0, G, RF and (with_twins) C0c, Gc, RFc for every arm and scene.  A scene in gate_off is on the plane path in the untwinned runs (its residuals are wide: sigma above 12 mm); the twin rows equal
    the untwinned ones on the other scenes and differ by twin_delta[(arm, scene)] on the gate-off scenes.  The gate's own sigma (`run.carve.sigma_mm`) of every run is the estimate its histograms hold, as in
    a real run (the hook sees what the gate saw); the untwinned runs are the same whether or not the twins are written.  Returns the exact sigma(all) of the twin scenes."""
    rng = np.random.default_rng(seed)
    twin_delta = twin_delta or {}
    exact = {}
    for arm in arms:
        for k, sc in enumerate(scenes):
            off = sc in gate_off
            base = {"C0": [10.0 + k, 12.0 + k], "G": [5.0 + k / 2, 6.0], "RF": [8.0, 9.0 + k / 3]}
            for c, vals in base.items():
                if arm == "T6":
                    vals = [v + 8.0 for v in vals]
                sds, vi, el = arm_views(arm, *((20.0, 24.0) if off else (4.0 + 0.3 * k, 8.0 + 0.3 * k)))
                blk, ex, _ = sigma_block(rng, sds, vi, el, fallback=off)
                exact[(arm, c, sc)] = ex
                write_run(root, f"{arm}__{c}", sc, item_rows(vals, "plane" if off else "carve", ex), ex, used=not off, side={"scene": sc, "refine_mode": "refine", "plane": {"tilt_deg": 1.0, "gravity_fallback": False}})
                if with_twins:
                    tvals = [v + (twin_delta.get((arm, sc), 12.0) if off else 0.0) for v in vals]
                    write_run(root, f"{arm}__{c}c", sc, item_rows(tvals, "carve", ex + twin_sigma_shift), ex + twin_sigma_shift, used=True,
                              side={"scene": sc, "refine_mode": "refine", "kw": {"volume": "carve"}, "plane": {"tilt_deg": 1.0, "gravity_fallback": off}, "sigma": blk})
    return exact


def load(root, arms=("T2", "T6")):
    tags = [AG.tag(a, c) for a in arms for c in ("C0", "G", "RF", "C0c", "Gc", "RFc")]
    return AG.load_runs(root, tags)


# ------------------------------------------------------------------------------------------------------------- gate G4
def test_g4_passes_when_the_twins_equal_the_untwinned_runs_on_carve_scenes_and_are_all_carve(tmp_path):
    build_study(tmp_path, gate_off=(SCENES[1], SCENES[4]))
    g = B1.run_g4(load(tmp_path), ["T2", "T6"], SCENES)
    assert g["status"] == "PASS" and not g["stop"] and not g["env_drift"]
    c = g["per_arm"]["T2"]["C0"]
    assert c["status"] == "PASS" and c["scenes_carve"] == [s for s in SCENES if s not in (SCENES[1], SCENES[4])] and c["scenes_plane"] == [SCENES[1], SCENES[4]] and c["scenes_missing"] == []
    assert c["totals"]["n_items"] == 8 and c["totals"]["max_abs_diff_ml"] == 0.0 and c["sigma_status"] == "PASS" and c["path_status"] == "PASS" and c["twin_items_not_carve"] == []
    assert set(g["per_arm"]) == {"T2", "T6"} and set(g["per_arm"]["T6"]) == {"C0", "G", "RF"}
    json.dumps(g, default=float)


def test_g4_is_graded_like_g2_and_stops_on_a_path_a_total_or_a_sigma_that_differs(tmp_path):
    study = tmp_path / "s"
    build_study(study, arms=("T2",))
    base = load(study, ("T2",))
    assert B1.run_g4(base, ["T2"], SCENES)["status"] == "PASS"
    # a total that differs by 0.05 % of the item's volume on a carve scene: PASS_ENV_DRIFT (the flag), 1 % : STOP
    for factor, want in ((5e-4, "PASS_ENV_DRIFT"), (1e-2, "STOP")):
        r = load(study, ("T2",))
        k = (SCENES[2], 0)
        r["R"]["T2__RFc"]["B"][k] = dict(r["R"]["T2__RFc"]["B"][k], total_ml=r["R"]["T2__RF"]["B"][k]["total_ml"] + factor * (100.0 + r["R"]["T2__RF"]["B"][k]["total_ml"]))
        g = B1.run_g4(r, ["T2"], SCENES)
        assert g["status"] == want and g["per_arm"]["T2"]["RF"]["status"] == want and g["per_arm"]["T2"]["C0"]["status"] == "PASS" and g["env_drift"] == (want == "PASS_ENV_DRIFT") and g["stop"] == (want == "STOP")
    # a twin item that took the plane path is a STOP (b)
    r = load(study, ("T2",))
    r["R"]["T2__Gc"]["B"][(SCENES[0], 1)] = dict(r["R"]["T2__Gc"]["B"][(SCENES[0], 1)], path="plane")
    g = B1.run_g4(r, ["T2"], SCENES)
    assert g["stop"] and g["per_arm"]["T2"]["G"]["path_status"] == "STOP" and g["per_arm"]["T2"]["G"]["twin_items_not_carve"] == [[SCENES[0], 1]]
    # sigma changed (c): 1e-6 mm passes, 0.05 % is the ENV-DRIFT flag, 5 % a STOP; no carve block = STOP
    r = load(study, ("T2",))
    sig = r["carve"][("T2__C0c", "B", SCENES[3])]["sigma_mm"]
    for new, want in ((sig + 5e-7, "PASS"), (sig * 1.0005, "PASS_ENV_DRIFT"), (sig * 1.05, "STOP")):
        r["carve"][("T2__C0c", "B", SCENES[3])] = dict(r["carve"][("T2__C0c", "B", SCENES[3])], sigma_mm=new)
        assert B1.run_g4(r, ["T2"], SCENES)["per_arm"]["T2"]["C0"]["sigma_status"] == want
    r["carve"][("T2__C0c", "B", SCENES[3])] = None
    r["R"]["T2__C0c"]["B"] = {k: {kk: vv for kk, vv in v.items() if kk != "sigma_mm"} for k, v in r["R"]["T2__C0c"]["B"].items()}               # nothing recorded either
    assert B1.run_g4(r, ["T2"], SCENES)["per_arm"]["T2"]["C0"]["sigma_status"] == "STOP"
    assert B1.sigma_pair_status(None, None) == "PASS" and B1.sigma_pair_status(None, 3.0) == "STOP" and B1.sigma_pair_status(2.0, None) == "STOP"
    # a scene on which the item set differs
    r = load(study, ("T2",))
    del r["R"]["T2__RFc"]["B"][(SCENES[5], 1)]
    assert B1.run_g4(r, ["T2"], SCENES)["per_arm"]["T2"]["RF"]["status"] == "STOP"


def test_g4_strict_requires_both_runs_of_every_requested_scene_and_lax_counts_the_missing(tmp_path):
    build_study(tmp_path, arms=("T6",))
    (tmp_path / "T6__RFc" / "B" / "T6__RFc" / f"{SCENES[2]}.json").unlink()
    runs = load(tmp_path, ("T6",))
    lax = B1.run_g4(runs, ["T6"], SCENES)
    assert lax["status"] == "PASS" and lax["per_arm"]["T6"]["RF"]["scenes_missing"] == [SCENES[2]] and lax["per_arm"]["T6"]["C0"]["scenes_missing"] == []
    strict = B1.run_g4(runs, ["T6"], SCENES, strict=True)
    assert strict["stop"] and "requested scenes" in strict["per_arm"]["T6"]["RF"]["why"] and strict["per_arm"]["T6"]["C0"]["status"] == "PASS"
    assert B1.run_g4(load(tmp_path / "none", ("T6",)), ["T6"], SCENES)["status"] == "NA"


# ------------------------------------------------------------------------------------------------------------- sigma from the histograms
def test_sigma_from_counts_reads_the_estimator_value_off_the_pooled_histogram():
    rng = np.random.default_rng(1)
    for sd in (2.0, 6.0, 12.0):
        r = np.abs(rng.normal(0, sd, 40000)) / 1e3
        r = r[r < 0.02]
        counts = PR.hist_counts(r)
        assert abs(B1.sigma_from_counts(counts) - 1.4826 * np.median(r) * 1e3) < 0.02
    assert B1.sigma_from_counts([0] * 199 + [2000]) is None and B1.sigma_from_counts([0] * 199 + [2001]) is not None                      # more than 2000 pixels are needed
    assert B1.sigma_from_counts([10] + [0] * 199 + [0]) is None
    assert B1.sigma_from_counts([0, 5000] + [0] * 198) == pytest.approx(1.4826 * 0.15)                                                       # all in the second bin: the median is mid-bin (0.15 mm)


def test_frame_sets_of_the_declared_subsets():
    n = 32
    el = list(np.r_[np.linspace(34, 60, 24), np.full(8, 20.0)])
    t2 = B1.frame_sets("T2", list(range(n)), el)
    assert t2["steep"] == list(range(24)) and t2["low"] == list(range(24, 32)) and t2["all"] == list(range(32))
    assert t2["hi35"] == [k for k in range(24) if el[k] >= 35.0] and t2["lo35"] == [k for k in range(32) if el[k] < 35.0] and 0 in t2["lo35"] and 0 not in t2["hi35"]      # the 35-degree split is not the stock 24
    # the views are attributed through the frame index, not their position: a scan whose views skip frames
    vi = [0, 1, 2, 30, 31]
    s = B1.frame_sets("T2", vi, None)
    assert s["steep"] == [0, 1, 2] and s["low"] == [3, 4] and s["hi35"] is None and s["lo35"] is None
    assert B1.frame_sets("T2", None, el)["steep"] is None                                                   # no frame index: the stock / low split of T2 cannot be formed
    t0 = B1.frame_sets("T0", list(range(24)), list(np.linspace(28, 80, 24)))
    assert t0["steep"] == list(range(24)) and t0["low"] == [] and t0["lo35"] and t0["hi35"]               # T0: all frames are steep by declaration, the 35-degree split is reported too
    el6 = [10.0, 34.99, 35.0, 80.0]
    t6 = B1.frame_sets("T6", list(range(4)), el6)
    assert t6["steep"] == t6["hi35"] == [2, 3] and t6["low"] == t6["lo35"] == [0, 1]                        # 35 degrees or more
    assert B1.frame_sets("T6s", list(range(4)), None)["steep"] is None and B1.frame_sets("T6", None, None) == {k: None for k in B1.SUBSETS}


def test_scene_sigma_subsets_and_the_check_against_the_gates_own_value():
    rng = np.random.default_rng(2)
    sds, vi, el = arm_views("T2", 5.0, 12.0)
    blk, exact, res = sigma_block(rng, sds, vi, el)
    r = B1.scene_sigma(blk, "T2", exact)
    steep = 1.4826 * np.median(np.concatenate(res[:24])) * 1e3
    low = 1.4826 * np.median(np.concatenate(res[24:])) * 1e3
    assert abs(r["all"] - exact) < 0.05 and r["diff_all_vs_run_mm"] < 0.05 and r["hook_vs_run_mm"] == 0.0
    assert abs(r["steep"] - steep) < 0.05 and abs(r["low"] - low) < 0.05 and r["low"] > r["all"] > r["steep"]                      # low frames raise sigma(all) above sigma(steep)
    assert r["n_views"]["steep"] == 24 and r["n_views"]["low"] == 8 and r["n_views"]["all"] == 32 and r["n_views"]["lo35"] == 9 and r["n_views"]["hi35"] == 23       # the 35-degree split is not the stock 24: one stock frame is at 34 degrees
    assert B1.scene_sigma({"recorded": False}, "T2", 5.0) is None and B1.scene_sigma({}, "T2", 5.0) is None
    t0 = B1.scene_sigma(sigma_block(rng, *arm_views("T0", 6.0, 0.0))[0], "T0", None)
    assert t0["steep"] == t0["all"] and t0["low"] is None and t0["diff_all_vs_run_mm"] is None
    # the check of sigma(all) against the gate's own value: consistent within 0.05 mm, a value the gate did not have (or the reverse) and a difference above 0.05 mm are not
    ok = B1.summarize_sigma({"a": r, "b": B1.scene_sigma(blk, "T2", exact + 0.03)}, 30)["check"]
    assert ok["ok"] and ok["n_inconsistent"] == 0 and ok["max_abs_diff_mm"] < 0.05 + 1e-12
    bad = B1.summarize_sigma({"a": r, "b": B1.scene_sigma(blk, "T2", exact + 0.2)}, 30)["check"]
    assert not bad["ok"] and bad["n_inconsistent"] == 1 and bad["max_abs_diff_mm"] > 0.05
    none_gate = B1.summarize_sigma({"a": r, "b": t0}, 30)["check"]                                              # the histograms hold a sigma, the gate recorded none
    assert not none_gate["ok"] and none_gate["n_inconsistent"] == 1 and none_gate["n_unchecked"] == 1
    few = B1.scene_sigma({**blk, "hist": [[0] * 200 for _ in range(32)]}, "T2", None)                          # too few pixels for the estimator: None on both sides is consistent
    assert few["all"] is None and few["both_none"] and B1.summarize_sigma({"a": few}, 30)["check"]["ok"] is True


# ------------------------------------------------------------------------------------------------------------- report
def test_report_tables_and_sigma_summary(tmp_path):
    exact = build_study(tmp_path, gate_off=(SCENES[1], SCENES[4]), twin_delta={("T2", SCENES[1]): 20.0, ("T2", SCENES[4]): 4.0, ("T6", SCENES[1]): 30.0, ("T6", SCENES[4]): 10.0})
    runs = load(tmp_path)
    rep = B1.report(runs, ["T2", "T6"], SCENES, boot=B)
    assert rep["g4"]["status"] == "PASS" and rep["readable"]
    # (1) twin against untwinned on the same items; the twin changes only the items of the gate-off scenes
    x = rep["twins"]["T2"]["C0"]
    c = x["compare"]
    assert c["n"] == 12 and c["n_scenes"] == 6 and x["n_plane_items"] == 4 and x["n_plane_scenes"] == 2 and x["share_plane_items"] == pytest.approx(4 / 12) and c["path_changed"] == pytest.approx(4 / 12)
    assert x["plane"]["dV_ml"][0] == pytest.approx(12.0) and x["plane"]["dV_pct_of_gt"][0] == pytest.approx(12.0) and x["plane"]["dAPE"][0] == pytest.approx(12.0) and x["plane"]["share_worse"] == 1.0
    assert rep["twins"]["T6"]["RF"]["plane"]["dV_ml"][0] == pytest.approx(20.0)                                       # items of the two gate-off scenes: +30 and +10 mL, median 20
    # (2) contrasts within each condition, untwinned next to forced carve
    assert set(rep["contrasts"]) == {"C0", "G", "RF", "C0c", "Gc", "RFc"} and set(rep["contrasts"]["C0"]) == {"T6-T2"}
    assert rep["contrasts"]["C0"]["T6-T2"]["delta"][0] == pytest.approx(8.0 + 0.0)
    # (3) sigma by frame subset: every scene recorded, the check against the gate's own sigma passes
    s = rep["sigma"]["T2"]["RFc"]
    assert s["n_scenes"] == 6 and s["check"]["ok"] and s["check"]["max_abs_diff_mm"] < 0.05 and s["check"]["hook_max_abs_diff_mm"] == 0.0 and s["gravity_fallback_scenes"] == 2
    assert s["low"]["median_ci"][0] > s["all"]["median_ci"][0] > s["steep"]["median_ci"][0] and s["paired_all_minus_steep"]["n"] == 6 and s["paired_all_minus_steep"]["median_ci"][0] > 0
    assert s["above_all"] == {"n_above": 2, "n_defined": 6} and s["above_steep"] == {"n_above": 2, "n_defined": 6}                          # the two gate-off scenes have wide residuals on every frame; the others ~ 4-8 mm
    t6 = rep["sigma"]["T6"]["C0c"]
    assert t6["n_scenes"] == 6
    assert t6["steep"]["median_ci"][0] == pytest.approx(t6["hi35"]["median_ci"][0]) and t6["low"]["median_ci"][0] == pytest.approx(t6["lo35"]["median_ci"][0])      # T6: steep = the 35-degree split
    # (4) the gate's own sigma, stored in every run json, and the real scans
    st = rep["sigma_stored"]["T2"]
    assert st["C0"]["gate_on"] == 4 and st["C0"]["n_scenes"] == 6 and st["C0"]["n_above"] == 2 and st["RFc"]["gate_on"] == 6 and st["RFc"]["median_ci"][0] > 0
    real = rep["real_sigma"]["values_mm"]
    assert sorted(round(v, 2) for v in real.values()) == [2.25, 4.39]
    # the stored sigma of a scene equals the hook's exact value under the twin (the gate saw it)
    k = (("T2", "RF", SCENES[0]))
    assert abs(rep["sigma"]["T2"]["RFc"]["per_scene"][SCENES[0]]["all"] - exact[k]) < 0.05
    md = B1.render_twins_md(rep)
    for needle in ("## Gate G4", "G4: **PASS**", "## 1. Twin against untwinned", "| T2 | C0c vs C0 |", "## 2. On the items whose untwinned path is plane", "## 3. Contrasts between arms", "| C0 |", "| RFc |", "A2 item 6"):
        assert needle in md, needle
    smd = B1.render_sigma_md(rep)
    for needle in ("## 1. Sigma by frame subset", "| T2 | RFc | 6 |", "OK", "## 2. The gate's own sigma", "2.25 mm", "A2 item 6"):
        assert needle in smd, needle
    json.dumps(rep, default=lambda o: float(o))


def test_items_only_one_run_has_are_counted_never_paired_and_twin_contrasts_use_the_untwinned_items(tmp_path):
    """A forced carve can keep an item the plane path lost (T6s s902016 item 3 is skipped by surfbias_run on the plane path): G4 grades the item set on carve scenes only, the report counts the others, the twin
    table pairs on the matched items and the twin contrasts rest on the items of the untwinned runs."""
    build_study(tmp_path, arms=("T2", "T6"), gate_off=(SCENES[1],))
    extra = (SCENES[1], 7)                                                                         # on the plane scene of T6: an item only the twin reports
    p = tmp_path / "T6__C0c" / "B" / "T6__C0c" / f"{SCENES[1]}.json"
    z = json.loads(p.read_text())
    z["items"].append(dict(z["items"][0], id=7, total_ml=55.0))
    p.write_text(json.dumps(z))
    runs = load(tmp_path)
    assert extra in runs["R"]["T6__C0c"]["B"] and extra not in runs["R"]["T6__C0"]["B"]
    rep = B1.report(runs, ["T2", "T6"], SCENES, boot=B)
    assert rep["g4"]["status"] == "PASS" and rep["g4"]["per_arm"]["T6"]["C0"]["status"] == "PASS"                        # not graded on a plane scene
    x = rep["twins"]["T6"]["C0"]
    assert (x["n_twin"], x["n_untwinned"], x["compare"]["n"]) == (13, 12, 12) and x["twin_only"] == [[SCENES[1], 7]] and x["untwinned_only"] == []
    assert rep["twins"]["T2"]["C0"]["n_twin"] == rep["twins"]["T2"]["C0"]["n_untwinned"] == 12 and rep["twins"]["T2"]["C0"]["twin_only"] == []
    md = B1.render_twins_md(rep)
    assert "Items only one of the two runs has (counted, never paired, not in the tables): T6 C0c vs C0: only in the twin [['s900001', 7]]" in md and "| T6 | C0c vs C0 | 12 / 6 | 13 / 12 |" in md
    # the twin contrast T6 - T2 within C0c is on the items of the untwinned runs: n 12, as within C0
    assert rep["contrasts"]["C0c"]["T6-T2"]["n"] == rep["contrasts"]["C0"]["T6-T2"]["n"] == 12
    R2 = B1.restricted_to_untwinned(runs["R"])
    assert extra not in R2["T6__C0c"]["B"] and extra in runs["R"]["T6__C0c"]["B"] and R2["T6__C0"] is runs["R"]["T6__C0"] and set(R2["T2__RFc"]["B"]) == set(runs["R"]["T2__RFc"]["B"])


def test_sigma_from_counts_ignores_corrupt_counts():
    good = [0] * 5 + [3000] + [0] * 194
    assert B1.sigma_from_counts(good) == B1.sigma_from_counts([float("nan")] + good[1:]) == B1.sigma_from_counts([-5] + good[1:]) and B1.sigma_from_counts(good) is not None
    assert B1.sigma_from_counts([float("nan")] * 200) is None and B1.sigma_from_counts([-9000] + [100] * 199) is not None


def test_a_failing_tier_1b_report_does_not_hide_the_labels(tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    build_study(runs, arms=("T2",), gate_off=(SCENES[1],))
    pub = tmp_path / "items.csv"
    _pub_csv(pub, runs, ("T2",))
    (tmp_path / "scenes.txt").write_text("\n".join(SCENES) + "\n")
    monkeypatch.setattr(B1, "report", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    out = tmp_path / "out"
    rc = AG.main(["agg", "--runs", str(runs), "--arms", "T2", "--published", str(pub), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(out), "--boot", str(B)])
    assert rc == 1 and (out / "summary.md").exists() and (out / "summary.json").exists() and not (out / "twins.md").exists()


def test_a_g4_stop_withholds_the_twin_tables_and_not_the_sigma_check(tmp_path):
    build_study(tmp_path, gate_off=(SCENES[1],), twin_sigma_shift=0.5)                                       # the twin's sigma is not the untwinned one: G4 (c)
    rep = B1.report(load(tmp_path), ["T2", "T6"], SCENES, boot=B)
    assert rep["g4"]["stop"] and not rep["readable"] and rep["g4"]["per_arm"]["T2"]["C0"]["sigma_status"] == "STOP"
    md = B1.render_twins_md(rep)
    assert "the twin tables are withheld, no number is read" in md and "## 1. Twin against untwinned" not in md and "| T2 | C0 -> C0c | **STOP** |" in md
    assert "## 1. Twin against untwinned" in B1.render_twins_md(rep, show=True)
    assert "Gate G4: **STOP**" in B1.render_sigma_md(rep) and "## 1. Sigma by frame subset" in B1.render_sigma_md(rep)
    assert "**MISMATCH (6 scenes)**" in B1.render_sigma_md(rep)                                              # the stored sigma was shifted by 0.5 mm: the hook's histograms no longer match it to 0.05 mm


def test_missing_sigma_records_and_missing_elevations_are_counted_not_guessed(tmp_path):
    build_study(tmp_path, arms=("T6",), scenes=SCENES[:3])
    d = tmp_path / "T6__RFc" / "B" / "T6__RFc"
    side = json.loads((d / f"{SCENES[0]}.pose.json").read_text())
    side["sigma"]["elev_true_deg"] = None
    (d / f"{SCENES[0]}.pose.json").write_text(json.dumps(side))
    side = json.loads((d / f"{SCENES[1]}.pose.json").read_text())
    side["sigma"] = {"schema": 1, "recorded": False, "calls": 0}
    (d / f"{SCENES[1]}.pose.json").write_text(json.dumps(side))
    (d / f"{SCENES[2]}.pose.json").unlink()
    rep = B1.report(load(tmp_path, ("T6",)), ["T6"], SCENES[:3], boot=B)
    s = rep["sigma"]["T6"]["RFc"]
    assert s["n_scenes"] == 1 and s["n_without_elevation"] == 1 and s["all"]["n"] == 1 and s["steep"]["n"] == 0 and s["steep"]["median_ci"] is None and s["hi35"]["median_ci"] is None
    assert "n/a" in B1.render_sigma_md(rep)


# ------------------------------------------------------------------------------------------------------------- CLI, and tiers 1-3 read exactly as before
def test_cli_g4_strict_exit_codes(tmp_path):
    build_study(tmp_path / "runs", arms=("T2",))
    out = tmp_path / "g4.json"
    assert AG.main(["g4", "--runs", str(tmp_path / "runs"), "--arms", "T2", "--scenes", SCENES[0], "--strict", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["status"] == "PASS"
    (tmp_path / "runs" / "T2__Gc" / "B" / "T2__Gc" / f"{SCENES[0]}.json").unlink()
    assert AG.main(["g4", "--runs", str(tmp_path / "runs"), "--arms", "T2", "--scenes", SCENES[0], "--strict", "--out", str(out)]) == 3
    assert json.loads(out.read_text())["stop"] is True
    assert AG.main(["g4", "--runs", str(tmp_path / "runs"), "--arms", "T2", "--scenes", SCENES[1], "--strict"]) == 0


def _pub_csv(path, runs_root, arms):
    cols = ["arm", "rung", "scene", "id", "name", "kind", "path", "convexity", "gt_ml", "total_ml"]
    with open(path, "w") as f:
        f.write(",".join(cols) + "\n")
        for arm in arms:
            for sc in SCENES:
                z = json.loads((Path(runs_root) / f"{arm}__C0" / "B" / f"{arm}__C0" / f"{sc}.json").read_text())
                for r in z["items"]:
                    for rung in ("B", "P"):
                        f.write(",".join(str(x) for x in [arm, rung, sc, r["id"], "x", "plate", r["path"], "", r["gt_ml"], r["total_ml"]]) + "\n")


def test_cli_agg_writes_twins_and_sigma_only_when_twin_runs_exist_and_never_changes_the_tier_1_reading(tmp_path):
    runs = tmp_path / "runs"
    build_study(runs, arms=("T2", "T6"), gate_off=(SCENES[1],))
    pub = tmp_path / "items.csv"
    _pub_csv(pub, runs, ("T2", "T6"))
    (tmp_path / "scenes.txt").write_text("\n".join(SCENES) + "\n")
    base = ["agg", "--runs", str(runs), "--arms", "T2,T6", "--published", str(pub), "--scenes", str(tmp_path / "scenes.txt"), "--boot", str(B)]
    out1 = tmp_path / "with"
    assert AG.main(base + ["--out", str(out1)]) == 0
    for name in ("summary.json", "summary.md", "items.csv", "twins.md", "twins.json", "sigma.md", "sigma.json"):
        assert (out1 / name).exists(), name
    # the same tier-1 runs without the twin runs: the reading, the labels and the flags are byte for byte the same; no tier-1b file
    runs2 = tmp_path / "runs_no_twins"
    build_study(runs2, arms=("T2", "T6"), gate_off=(SCENES[1],), with_twins=False)
    out2 = tmp_path / "without"
    assert AG.main(["agg", "--runs", str(runs2), "--arms", "T2,T6", "--published", str(pub), "--scenes", str(tmp_path / "scenes.txt"), "--boot", str(B), "--out", str(out2)]) == 0
    assert not (out2 / "twins.md").exists() and not (out2 / "sigma.md").exists()
    assert (out1 / "summary.json").read_text() == (out2 / "summary.json").read_text() and (out1 / "summary.md").read_text() == (out2 / "summary.md").read_text()
    s = json.loads((out1 / "summary.json").read_text())
    assert all(set(r["conditions"]) <= set(PP.CONDS) for r in s["arms"].values()) and all(c not in str(s["gates"]) for c in ("C0c", "Gc", "RFc"))
    assert "C0c" in (out1 / "items.csv").read_text() and "C0c" not in (out2 / "items.csv").read_text()
    tw = json.loads((out1 / "twins.json").read_text())
    assert tw["g4"]["status"] == "PASS" and "sigma" not in tw and tw["twins"]["T2"]["C0"]["compare"]["n"] > 0
    sg = json.loads((out1 / "sigma.json").read_text())
    assert set(sg) >= {"sigma", "sigma_stored", "real_sigma", "g4"} and sg["sigma"]["T2"]["RFc"]["n_scenes"] == 6
    # a G4 stop leaves the labels alone (the gate of the labels is G2 / G3 only)
    runs3 = tmp_path / "runs_stop"
    build_study(runs3, arms=("T2", "T6"), gate_off=(SCENES[1],), twin_sigma_shift=0.5)
    out3 = tmp_path / "stopped"
    assert AG.main(["agg", "--runs", str(runs3), "--arms", "T2,T6", "--published", str(pub), "--scenes", str(tmp_path / "scenes.txt"), "--boot", str(B), "--out", str(out3)]) == 0
    assert (out3 / "summary.json").read_text() == (out1 / "summary.json").read_text()
    assert "withheld" in (out3 / "twins.md").read_text() and json.loads((out3 / "twins.json").read_text())["g4"]["stop"]


def test_real_scan_sigmas_are_read_from_the_committed_run_jsons():
    real = B1.real_sigmas()
    assert real["source"].startswith("results/frozen/real_runs") and sorted(round(v, 2) for v in real["values_mm"].values()) == sorted(B1.REAL_SIGMA_DECLARED.values()) == [2.25, 4.39]


def test_env_drift_flag_is_printed_with_every_section_of_the_twin_report(tmp_path):
    build_study(tmp_path, arms=("T2",), gate_off=(SCENES[1],))
    r = load(tmp_path, ("T2",))
    k = (SCENES[2], 0)
    r["R"]["T2__RFc"]["B"][k] = dict(r["R"]["T2__RFc"]["B"][k], total_ml=r["R"]["T2__RF"]["B"][k]["total_ml"] + 5e-4 * (100.0 + r["R"]["T2__RF"]["B"][k]["total_ml"]))      # 0.05 % of the item's volume
    rep = B1.report(r, ["T2"], SCENES, boot=B)
    assert rep["g4"]["status"] == "PASS_ENV_DRIFT" and rep["g4"]["env_drift"] and rep["readable"]
    md = B1.render_twins_md(rep)
    assert "ENV-DRIFT flag raised" in md and md.count("[ENV-DRIFT]") == 3
    assert "[ENV-DRIFT]" in B1.render_sigma_md(rep)
