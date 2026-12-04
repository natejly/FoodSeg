"""Tests of the dual-estimator aggregation (docs/POSE_REALISTIC.md amendment A2 item 3, gate G5): the T0 row of results/par_posereal/gate_fixed_offline.md reproduced from the committed T0 file, the published
contrasts reproduced from stock volumes equal to the published rows, graded G5 (PASS / PASS_ENV_DRIFT / STOP, withheld tables), the collector's semantics through synthetic job outputs, the CLI.

Run from pipeline/ with the repo root on PYTHONPATH:   PYTHONPATH=<repo>:. python -m pytest tests/test_par_dual_agg.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

from eval import lowring_agg as LA
from eval import par_dual_agg as DA
from eval import par_posereal_agg as AG

REPO = Path(__file__).resolve().parents[2]
ITEMS = REPO / "results" / "lowring" / "dev" / "items.csv"
OFFLINE_MD = REPO / "results" / "par_posereal" / "gate_fixed_offline.md"
OFFLINE_JSON = REPO / "results" / "par_posereal" / "gate_fixed_offline.json"
LOW_RING = REPO / "docs" / "LOW_RING.md"


@pytest.fixture(scope="module")
def R_pub():
    return AG.load_published(ITEMS)


@pytest.fixture(scope="module")
def scenes(R_pub):
    return AG.expected_scenes(R_pub, DA.ARMS)


def test_tag_is_the_directory_the_runner_writes():
    from eval import corrfit_dual_run as DR
    assert DR.tag_of("pipeline", "pipeline", "adopted", "gt") == DA.TAG == "dual_ppipeline_dpipeline_adopted"


# ------------------------------------------------------------------------------------------------------------- T0: the committed file reproduces the offline table
def _md_row(path, start):
    return next(ln for ln in path.read_text().splitlines() if ln.startswith(start))


def test_t0_row_of_the_offline_note_is_reproduced_from_the_committed_file(R_pub, scenes):
    """gate_fixed_offline.md section 1.2 (row T0 / B) and 1.4: shipped 13.6, always carve 18.8, always plane 9.4 with their intervals; the paired differences against the shipped gate; path counts 47 / 19."""
    rows = DA.load_t0(DA.T0_CSV, scenes)
    assert len(rows) == 66 and {r["scene"] for r in rows} == set(scenes)
    res = DA.all_tables({"T0": rows}, R_pub, ["T0"], scenes, boot=2000)
    P = res["policies"]["T0"]
    cells = [c.strip().replace(" [C]", "") for c in _md_row(OFFLINE_MD, "| T0 | B | 66 |").strip().strip("|").split("|")]
    assert cells[3] == "47 / 19"
    assert [DA._cell(P[p]) for p in DA.POLICIES] == cells[4:7] == ["13.6 [9.6, 19.2] / 10.6 [5.4, 17.2]", "18.8 [13.0, 24.7] / 18.7 [12.6, 24.7]", "9.4 [7.1, 14.0] / -4.7 [-7.9, -0.6]"]
    pc = res["paths"]["T0"]
    assert (pc["items_carve"], pc["items_plane"], pc["scenes_carve"], pc["scenes_plane"], pc["scenes_mixed"]) == (47, 19, 15, 6, 0)
    # section 1.4: the paired differences against the shipped gate and the shares of items better / worse
    md = OFFLINE_MD.read_text()
    for pol, line in (("carve", "| carve | 18.8 [13.0, 24.7] | 18.7 [12.6, 24.7] | 5.2 [0.0, 12.1] | 8.2 [1.3, 16.2] | 0.08 / 0.21 |"), ("plane", "| plane | 9.4 [7.1, 14.0] | -4.7 [-7.9, -0.6] | -4.3 [-10.5, -0.0] | -15.3 [-21.2, -10.4] | 0.48 / 0.23 |")):
        assert line in md
        x = res["vs_shipped"]["T0"][pol]
        assert f"| {DA._f(x['ape_a'])} | {DA._f(x['signed_a'])} | {DA._f(x['delta_ape'])} | {DA._f(x['delta_signed'])} | {x['share_better']:.2f} / {x['share_worse']:.2f} |" in line
    j = json.loads(OFFLINE_JSON.read_text())["task1"]["t0_three_policies_B"]["policies"]
    for p in DA.POLICIES:
        assert [round(v, 1) for v in P[p]["ape"]] == j[p]["ape"] and [round(v, 1) for v in P[p]["signed"]] == j[p]["signed"]
    assert [round(v, 1) for v in res["vs_shipped"]["T0"]["carve"]["delta_ape"]] == j["carve"]["delta_ape_vs_shipped"]
    assert [round(v, 1) for v in res["vs_shipped"]["T0"]["plane"]["delta_signed"]] == j["plane"]["delta_signed_vs_shipped"]


def test_g5_passes_on_the_committed_t0_file(R_pub, scenes):
    g = DA.run_g5({"T0": DA.load_t0(DA.T0_CSV, scenes)}, R_pub, ["T0"], scenes)
    r = g["per_arm"]["T0"]
    assert g["status"] == "PASS" and not g["stop"] and not g["env_drift"] and r["n_items"] == 66 and r["n_scenes"] == 21 and r["item_set_equal"] and r["path_equal"]
    assert r["max_abs_diff_ml"] < 1e-9 and r["name_mismatches"] == 0 and r["max_abs_diff_gt_ml"] == 0.0 and r["scenes_missing"] == []
    json.dumps(g, default=float)


def test_the_t0_file_is_the_stock_scans_plates_only_and_every_row_is_eligible(scenes):
    rows = DA.load_t0(DA.T0_CSV, scenes)
    assert all(DA.eligible(r) and r["dish"] == "plate" for r in rows)
    allrows = DA.load_t0(DA.T0_CSV)
    assert len(allrows) == 121 and sum(r["dish"] == "plate" for r in allrows) == 66


# ------------------------------------------------------------------------------------------------------------- synthetic outputs of the job
def _row(scene, iid, name, gt, stock, carved, plane, env=None):
    return {"scene": scene, "split": "ext", "recipe": "v1", "item_id": iid, "name": name, "rm_kind": "single", "category": "", "family": "", "mesh": "", "mesh_split": "", "shape_kind": "", "dish": "plate",
            "true_vol_ml": gt, "geom_vol_ml": stock, "y": 0.0, "y_unclipped": 0.0, "n_gt": 1, "gt_ids": [iid], "gt_names": [name], "touch": 0.0, "asset": "", "container": "plate", "scored": True, "n_kept": 2,
            "gate": True, "f": {}, "x": {}, "v_final": stock, "v_plane": plane, "v_env": env if env is not None else plane, "v_carved": carved}


def write_scene(root, arm, scene, items, gate_used, sigma=8.0, error=None, tag=DA.TAG):
    """One output json of eval.corrfit_dual_run: items = [(id, name, gt, stock, carve, plane)]; the stock gate chose carve when gate_used (no second run: the carve volume is the stock one), else plane closing
    (a second run with volume=carve gives the carve volume)."""
    d = Path(root) / arm / tag
    d.mkdir(parents=True, exist_ok=True)
    if error:
        (d / f"{scene}.json").write_text(json.dumps({"scene": scene, "tag": tag, "error": error, "scene_row": {"scene": scene}}))
        return
    stock = [_row(scene, i, n, gt, s, (s if gate_used else None), p) for i, n, gt, s, c, p in items]
    carve = None if gate_used else [_row(scene, i, n, gt, c, c, p) for i, n, gt, s, c, p in items]
    res = {"scene": scene, "tag": tag, "gate": {"used": gate_used, "why": "ok" if gate_used else "depth noise estimate 0.013 outside (0.0003, 0.012)", "sigma_mm": sigma, "margin_mm": sigma, "has_carve_info": True, "forced_rung": False},
           "scene_row": {"scene": scene, "split": "ext", "recipe": "v1", "dish": "plate"}, "rows_stock": stock, "rows_carve": carve}
    (d / f"{scene}.json").write_text(json.dumps(res))


def synth_job(root, R_pub, arms=DA.DUAL_ARMS, perturb=None, drop=(), carve_factor=1.3, plane_factor=0.9):
    """Dual-job outputs whose stock volume IS the published rung-B row (volume = gt + total_ml, path as published); always carve = carve_factor x stock on plane-path scenes, always plane = plane_factor x stock on
    carve-path scenes.  perturb[(arm, scene)] = multiplier on the stock volume of that scene's items."""
    perturb = perturb or {}
    for arm in arms:
        by_scene: dict = {}
        for (sc, i), r in R_pub[arm]["B"].items():
            by_scene.setdefault(sc, []).append((i, r))
        for sc, lst in by_scene.items():
            if (arm, sc) in drop:
                continue
            gate_used = all(r["path"] == "carve" for _, r in lst)
            items = []
            for i, r in sorted(lst, key=lambda x: x[0]):
                stock = (r["gt_ml"] + r["total_ml"]) * perturb.get((arm, sc), 1.0)
                items.append((i, r["name"], r["gt_ml"], stock, stock if gate_used else stock * carve_factor, stock * plane_factor if gate_used else stock))
            write_scene(root, arm, sc, items, gate_used)


def test_collector_semantics_stock_carve_plane_and_path(tmp_path):
    write_scene(tmp_path, "T2", "s1", [(1, "a", 100.0, 110.0, 110.0, 90.0), (2, "b", 50.0, 52.0, 52.0, 45.0)], gate_used=True)
    write_scene(tmp_path, "T2", "s2", [(1, "a", 100.0, 80.0, 130.0, 80.0)], gate_used=False)
    rows, info = DA.load_arm(tmp_path, "T2", ["s1", "s2", "s3"])
    by = {(r["scene"], r["id"]): r for r in rows}
    assert info["missing"] == ["s3"] and info["errors"] == {} and info["found"]
    assert (by["s1", 1]["stock"], by["s1", 1]["carve"], by["s1", 1]["plane"], by["s1", 1]["path_plane"]) == (110.0, 110.0, 90.0, False)         # gate on: always carve = the stock volume
    assert (by["s2", 1]["stock"], by["s2", 1]["carve"], by["s2", 1]["plane"], by["s2", 1]["path_plane"]) == (80.0, 130.0, 80.0, True)            # gate off: stock = plane closing, carve from the second run
    assert all(DA.eligible(r) for r in rows) and by["s1", 1]["gt"] == 100.0
    assert DA.load_arm(tmp_path, "T6", ["s1"])[1]["found"] is False


def test_canon_and_eligibility():
    base = {"scene": "s1", "item_id": "3", "name": "x", "dish": "plate", "true_vol_ml": "10.0", "n_gt": "1.0", "scored": "True", "dual_v_stock": "9", "dual_v_carve": "", "dual_v_plane": "nan", "dual_path_plane": "1.0"}
    r = DA.canon(base)
    assert r["id"] == 3 and r["path_plane"] is True and np.isnan(r["carve"]) and np.isnan(r["plane"]) and DA.eligible(r)
    assert not DA.eligible(DA.canon({**base, "n_gt": "0"})) and not DA.eligible(DA.canon({**base, "n_gt": "2"})) and not DA.eligible(DA.canon({**base, "scored": "False"})) and not DA.eligible(DA.canon({**base, "true_vol_ml": ""}))
    assert DA.canon({**base, "dual_path_plane": "0"})["path_plane"] is False and DA.canon({**base, "dual_path_plane": 1})["path_plane"] is True


def test_shipped_policy_is_the_published_rows_and_contrasts_reproduce_the_published_ones(tmp_path, R_pub, scenes):
    """With stock volumes equal to the published rows the shipped policy IS the published rows: T2 - T0 = -2.3 [-9.9, 2.5] and T6 - T2 = 8.4 [0.7, 19.4] (docs/LOW_RING.md), T6s on 65 items."""
    synth_job(tmp_path, R_pub)
    rows = {"T0": DA.load_t0(DA.T0_CSV, scenes)}
    for a in DA.DUAL_ARMS:
        rows[a], info = DA.load_arm(tmp_path, a, scenes)
        assert info["missing"] == [] and info["errors"] == {}
    g = DA.run_g5(rows, R_pub, DA.ARMS, scenes)
    assert g["status"] == "PASS" and not g["stop"] and [g["per_arm"][a]["n_items"] for a in DA.ARMS] == [66, 66, 65, 66]
    XA = {}
    for a in DA.ARMS:
        X, info = DA.policy_tables(rows[a], R_pub[a]["B"])
        assert info["no_published_row"] == 0 and info["nan_volume"] == 0
        XA.update({f"{a}/{p}": X[p] for p in DA.POLICIES})
    t2t0 = DA.paired(XA, "T2/shipped", "T0/shipped", scenes, 2000)
    t6t2 = DA.paired(XA, "T6/shipped", "T2/shipped", scenes, 2000)
    assert LA.fmt(t2t0["delta_ape"]) == "-2.3 [-9.9, 2.5]" and LA.fmt(t6t2["delta_ape"]) == "8.4 [0.7, 19.4]" and t2t0["n"] == 66 and t6t2["n"] == 66
    assert LA.fmt(DA.stats_one(XA, "T6s/shipped", set(scenes), 2000)["ape"]) == "19.2 [11.7, 31.6]" and DA.stats_one(XA, "T6s/shipped", set(scenes), 2000)["n"] == 65


def test_graded_g5_pass_env_drift_and_stop(tmp_path, R_pub, scenes):
    rows = {}
    synth_job(tmp_path, R_pub, arms=("T2",), perturb={("T2", scenes[3]): 1.0 + 5e-4})               # 0.05 % of the volume on every item of one scene: environment drift
    rows["T2"], info = DA.load_arm(tmp_path, "T2", scenes)
    g = DA.run_g5(rows, R_pub, ["T2"], scenes)
    assert g["status"] == "PASS_ENV_DRIFT" and g["env_drift"] and not g["stop"] and g["per_arm"]["T2"]["max_rel_diff"] < 1e-3
    synth_job(tmp_path, R_pub, arms=("T2",), perturb={("T2", scenes[3]): 1.01})                     # 1 %: a different estimator run
    rows["T2"], info = DA.load_arm(tmp_path, "T2", scenes)
    g = DA.run_g5(rows, R_pub, ["T2"], scenes)
    assert g["status"] == "STOP" and g["stop"] and g["per_arm"]["T2"]["max_rel_diff"] > 1e-3
    synth_job(tmp_path, R_pub, arms=("T2",))
    rows["T2"], info = DA.load_arm(tmp_path, "T2", scenes)
    assert DA.run_g5(rows, R_pub, ["T2"], scenes)["status"] == "PASS"
    flipped = [dict(r, path_plane=not r["path_plane"]) if r["scene"] == scenes[0] else r for r in rows["T2"]]          # a carve / plane flip of one scene
    assert DA.run_g5({"T2": flipped}, R_pub, ["T2"], scenes)["status"] == "STOP"
    missing_item = [r for r in rows["T2"] if not (r["scene"] == scenes[0] and r["id"] == min(x["id"] for x in rows["T2"] if x["scene"] == scenes[0]))]
    g = DA.run_g5({"T2": missing_item}, R_pub, ["T2"], scenes)
    assert g["status"] == "STOP" and not g["per_arm"]["T2"]["item_set_equal"]
    extra = rows["T2"] + [dict(rows["T2"][0], id=999)]                                                                # an item the published rows do not have (a scored single-owner item)
    g = DA.run_g5({"T2": extra}, R_pub, ["T2"], scenes)                                                               # A4 item 1: graded on the published item set, the extra item is listed
    assert g["status"] == "PASS" and not g["stop"] and [e["id"] for e in g["per_arm"]["T2"]["extra_items"]] == [999] and g["per_arm"]["T2"]["extra_items_tolerated"]
    assert DA.run_g5({"T2": extra}, R_pub, ["T2"], scenes, extra_items="stop")["status"] == "STOP"                    # diagnosis: the item set graded as G2 does
    g = DA.run_g5({"T2": missing_item + [dict(rows["T2"][0], id=999)]}, R_pub, ["T2"], scenes)                       # an extra item does not excuse a missing published item
    assert g["status"] == "STOP" and g["per_arm"]["T2"]["missing_in_new"] and not g["per_arm"]["T2"]["extra_items_tolerated"]
    nothing = DA.run_g5({"T2": [dict(rows["T2"][0], id=999)]}, R_pub, ["T2"], scenes)["per_arm"]["T2"]                # published items on the scene and none of them in the job output: missing, not "nothing to compare"
    assert nothing["status"] == "STOP" and "none of the published items" in nothing["why"]
    orphan = rows["T2"] + [dict(rows["T2"][0], id=999, n_gt=0.0)]                                                     # an orphan (no GT owner) is not an item of the published rows and is ignored
    assert DA.run_g5({"T2": orphan}, R_pub, ["T2"], scenes)["status"] == "PASS"
    strict = DA.run_g5({"T2": [r for r in rows["T2"] if r["scene"] != scenes[5]]}, R_pub, ["T2"], scenes, strict=True)
    assert strict["status"] == "STOP" and "requested scenes" in strict["per_arm"]["T2"]["why"]
    assert DA.run_g5({"T2": [r for r in rows["T2"] if r["scene"] != scenes[5]]}, R_pub, ["T2"], scenes)["status"] == "PASS"          # lax: the missing scene is listed, not a stop
    assert DA.run_g5({}, R_pub, ["T2"], scenes)["status"] == "NA"


def test_tables_have_the_declared_policies_and_the_withheld_report(tmp_path, R_pub, scenes):
    synth_job(tmp_path, R_pub, carve_factor=1.5, plane_factor=0.5)
    rows = {"T0": DA.load_t0(DA.T0_CSV, scenes)}
    for a in DA.DUAL_ARMS:
        rows[a] = DA.load_arm(tmp_path, a, scenes)[0]
    res = DA.build(rows, R_pub, DA.ARMS, scenes, boot=40)
    assert res["g5"]["status"] == "PASS" and res["readable"] and set(res["policies"]) == set(DA.ARMS) and set(res["contrasts"]) == {"T2-T0", "T6-T2"}
    assert all(set(res["contrasts"][c]) == set(DA.POLICIES) for c in res["contrasts"]) and set(res["vs_shipped"]["T6"]) == {"carve", "plane"}
    # the always-plane policy on a plane-path scene is the shipped volume, the always-carve one on a carve-path scene too: the paired differences are zero on those items
    x = res["vs_shipped"]["T6"]["plane"]
    assert x["share_better"] + x["share_worse"] < 1.0 and 0.0 <= x["share_better"] and res["paths"]["T6"]["items_plane"] > 0
    md = DA.render_md(res)
    for needle in ("## Gate G5", "| T6s | **PASS** | 65 |", "## 1. Median strict APE", "## 2. Paired differences against the shipped gate", "## 3. Contrasts between arms under each policy", "| T6 - T2 |", "| T2 - T0 |",
                   "always carve - shipped", "always plane - shipped", "A2 item 6"):
        assert needle in md, needle
    # a STOP of an arm withholds that arm's rows and every contrast with it, and only those
    synth_job(tmp_path, R_pub, arms=("T6",), perturb={("T6", scenes[2]): 1.05})
    rows["T6"] = DA.load_arm(tmp_path, "T6", scenes)[0]
    stop = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20)
    assert stop["g5"]["stop"] and stop["withheld_arms"] == ["T6"] and stop["readable"] and set(stop["policies"]) == {"T0", "T2", "T6s"} and set(stop["contrasts"]) == {"T2-T0"}
    assert set(stop["withheld"]["policies"]) == {"T6"} and stop["withheld"]["policies"]["T6"]["shipped"]["n"] == 66 and set(stop["withheld"]["contrasts"]) == {"T6-T2"}
    md = DA.render_md(stop)
    assert "| T6 | **STOP** |" in md and "| T6 | withheld (G5 STOP) |" in md and "| T6 - T2 | withheld (G5 STOP of T6) |" in md and "| T2 - T0 |" in md and "| T2 | 66 / 21 |" in md
    assert "STOP for T6: their rows and every contrast with them are withheld" in md and "| T6 | 66 / 21 |" not in md
    shown = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20, show_on_stop=True)
    assert shown["withheld_arms"] == [] and set(shown["policies"]) == set(DA.ARMS) and set(shown["contrasts"]) == {"T2-T0", "T6-T2"} and "shown for diagnosis only" in DA.render_md(shown)
    # every arm stopped: nothing is readable
    for a in DA.DUAL_ARMS:
        synth_job(tmp_path, R_pub, arms=(a,), perturb={(a, scenes[2]): 1.05})
        rows[a] = DA.load_arm(tmp_path, a, scenes)[0]
    allstop = DA.build(rows, R_pub, DA.DUAL_ARMS, scenes, boot=20)
    assert allstop["withheld_arms"] == list(DA.DUAL_ARMS) and not allstop["readable"] and allstop["policies"] == {} and allstop["contrasts"] == {}


def test_g5_is_graded_on_the_published_item_set_extra_job_items_are_listed_and_left_out_of_every_table(tmp_path, R_pub, scenes):
    """A4 item 1.  T6s at rung B is published with 65 items: eval.surfbias_run skips s902016 item 3 ('no capture'), the dual runner reports every kept item.  G5 is graded on the published item set: that
    item is listed with its stock volume and left out of every table; a published item the job lacks is a STOP for that arm; `extra_items="stop"` (diagnosis) grades the item set as G2 does."""
    synth_job(tmp_path, R_pub)
    sc = "s902016"
    assert (sc, 3) not in R_pub["T6s"]["B"] and (sc, 3) in R_pub["T6"]["B"]
    d = tmp_path / "T6s" / DA.TAG / f"{sc}.json"
    z = json.loads(d.read_text())
    assert z["gate"]["used"] is False                                                                    # published T6s s902016 is on the plane path at rung B
    extra = dict(z["rows_stock"][0], item_id=3, name="x3", geom_vol_ml=-0.118, v_final=-0.118, v_plane=-0.118, true_vol_ml=5.0, gt_ids=[3], gt_names=["x3"])
    z["rows_stock"].append(extra)
    if z["rows_carve"] is not None:
        z["rows_carve"].append(dict(extra, geom_vol_ml=2.0, v_final=2.0, v_carved=2.0))
    d.write_text(json.dumps(z))
    rows = {a: DA.load_arm(tmp_path, a, scenes)[0] for a in ("T2", "T6s", "T6")}
    rows["T0"] = DA.load_t0(DA.T0_CSV, scenes)
    assert DA.G5_EXTRA_ITEMS == "report"                                                                  # A4 item 1: the published item set is the default
    g = DA.run_g5(rows, R_pub, DA.ARMS, scenes)
    r = g["per_arm"]["T6s"]
    assert g["status"] == "PASS" and not g["stop"] and r["status"] == "PASS" and r["extra_items_tolerated"] and r["extra_items_mode"] == "report" and r["item_set_equal"] is False
    assert r["n_items"] == 65 and r["extra_in_new"] == [(sc, 3)] and r["missing_in_new"] == [] and all(g["per_arm"][a]["status"] == "PASS" for a in ("T0", "T2", "T6"))
    e = r["extra_items"][0]
    assert len(r["extra_items"]) == 1 and e["scene"] == sc and e["id"] == 3 and e["stock_ml"] == pytest.approx(-0.118) and e["path"] == "plane"
    assert r["status_on_published_items"] == "PASS" and r["max_abs_diff_ml_published_items"] < 1e-9
    # the extra item is in no table: not in any policy, counted as left out
    X, info = DA.policy_tables(rows["T6s"], R_pub["T6s"]["B"])
    assert info["no_published_row"] == 1 and all((sc, 3) not in X[p]["B"] for p in DA.POLICIES) and len(X["shipped"]["B"]) == 65
    res = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20)
    assert res["withheld_arms"] == [] and res["readable"] and set(res["policies"]) == set(DA.ARMS) and set(res["contrasts"]) == {"T2-T0", "T6-T2"}
    assert res["policies"]["T6s"]["shipped"]["n"] == 65 and res["coverage"]["T6s"] == {"published_items": 65, "tabulated_items": 65, "complete": True} and res["left_out"]["T6s"]["no_published_row"] == 1
    md = DA.render_md(res)
    assert f"job items the published rows do not list, listed and left out of every table (A4 item 1): {sc} #3 (stock -0.118 mL, plane path)" in md and "| T6s | **PASS** | 65 |" in md
    assert "withheld" not in md.split("## 1.")[0].split("G5:")[-1] and "Incomplete coverage" not in md
    # a published item the job lacks is a STOP for that arm, also when the same arm carries an extra item; a real difference on a published item is a STOP too
    lacks = {**rows, "T6s": [x for x in rows["T6s"] if (x["scene"], x["id"]) != (scenes[3], 1)]}
    gl = DA.run_g5(lacks, R_pub, DA.ARMS, scenes)["per_arm"]["T6s"]
    assert gl["status"] == "STOP" and gl["missing_in_new"] == [(scenes[3], 1)] and gl["extra_in_new"] == [(sc, 3)] and not gl["extra_items_tolerated"]
    assert DA.build(lacks, R_pub, DA.ARMS, scenes, boot=20)["withheld_arms"] == ["T6s"]
    bad_rows = {**rows, "T6s": [dict(x, stock=x["stock"] * 1.05) if (x["scene"], x["id"]) == (scenes[3], 1) else x for x in rows["T6s"]]}
    assert DA.run_g5(bad_rows, R_pub, DA.ARMS, scenes)["per_arm"]["T6s"]["status"] == "STOP"
    # diagnosis only: the item set graded as G2 does (the extra item is a STOP; the record says what the grade is on the published items alone)
    st = DA.run_g5(rows, R_pub, DA.ARMS, scenes, extra_items="stop")
    s = st["per_arm"]["T6s"]
    assert st["stop"] and s["status"] == "STOP" and not s["extra_items_tolerated"] and s["status_on_published_items"] == "PASS" and s["extra_items_mode"] == "stop"
    sres = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20, extra_items="stop")
    smd = DA.render_md(sres)
    assert sres["withheld_arms"] == ["T6s"] and f"job items the published rows do not list: {sc} #3 (stock -0.118 mL, " in smd and "on the published items alone: PASS" in smd and "| T6s | withheld (G5 STOP) |" in smd
    with pytest.raises(ValueError):
        DA.run_g5(rows, R_pub, DA.ARMS, scenes, extra_items="tolerate")
    # the CLI: the published item set by default; the per-task gate of the (arm, scene) that holds the extra item passes (exit 0, g5=PASS in the STATUS line of the job); `--g5-extra-items stop` is the diagnosis
    j = tmp_path / "out"
    assert DA.main(["agg", "--dual-root", str(tmp_path), "--out", str(j), "--boot", "20"]) == 0
    jj = json.loads((j / "dual.json").read_text())
    assert jj["g5"]["status"] == "PASS" and jj["withheld_arms"] == [] and jj["g5"]["per_arm"]["T6s"]["extra_items_tolerated"] is True and jj["g5"]["per_arm"]["T6s"]["extra_items"][0]["id"] == 3
    assert DA.main(["agg", "--dual-root", str(tmp_path), "--out", str(tmp_path / "out_stop"), "--boot", "20", "--g5-extra-items", "stop"]) == 3
    gj = tmp_path / "g5_t6s.json"
    assert DA.main(["gate", "--dual-root", str(tmp_path), "--arms", "T6s", "--scenes", sc, "--strict", "--out", str(gj)]) == 0 and json.loads(gj.read_text())["status"] == "PASS"
    assert DA.main(["gate", "--dual-root", str(tmp_path), "--arms", "T6s", "--scenes", sc, "--strict", "--g5-extra-items", "stop"]) == 3


def test_cli_agg_and_gate_end_to_end(tmp_path, R_pub, scenes):
    root = tmp_path / "dual"
    synth_job(root, R_pub, drop=[("T6s", scenes[0])])
    out = tmp_path / "out"
    rc = DA.main(["agg", "--dual-root", str(root), "--out", str(out), "--boot", "30"])
    assert rc == 0
    res = json.loads((out / "dual.json").read_text())
    assert res["g5"]["status"] == "PASS" and res["g5"]["per_arm"]["T6s"]["scenes_missing"] == [scenes[0]] and res["inputs"]["T6s"]["found"] and res["inputs"]["T0"]["n_rows"] == 66
    assert res["policies"]["T2"]["shipped"]["n"] == 66 and res["policies"]["T6s"]["shipped"]["n_scenes"] == 20 and "T6-T2" in res["contrasts"]
    md = (out / "dual.md").read_text()
    assert md.startswith("# posereal: the dual-estimator job") and "| T0 | 66 / 21 | 47 / 19 (15 / 6) |" in md
    # the gate subcommand of one task: strict (a requested scene without a result is a STOP) and the exit codes
    gj = tmp_path / "g5.json"
    assert DA.main(["gate", "--dual-root", str(root), "--arms", "T2", "--scenes", scenes[1], "--strict", "--out", str(gj)]) == 0
    assert json.loads(gj.read_text())["status"] == "PASS"
    assert DA.main(["gate", "--dual-root", str(root), "--arms", "T6s", "--scenes", scenes[0], "--strict", "--out", str(gj)]) == 4         # no dual result at all for the requested pair: its own exit code (a failed task)
    assert json.loads(gj.read_text())["stop"] is True
    assert DA.main(["gate", "--dual-root", str(root), "--arms", "T6s", "--scenes", scenes[0]]) == 0                                       # not strict: a missing scene is listed, not graded
    synth_job(root, R_pub, arms=("T2",), perturb={("T2", scenes[4]): 1.02})
    assert DA.main(["gate", "--dual-root", str(root), "--arms", "T2", "--scenes", scenes[4], "--strict"]) == 3
    # a stopped aggregation exits 3 and writes the report with the stopped arm withheld
    out2 = tmp_path / "out2"
    assert DA.main(["agg", "--dual-root", str(root), "--out", str(out2), "--boot", "20"]) == 3
    md2 = (out2 / "dual.md").read_text()
    j2 = json.loads((out2 / "dual.json").read_text())
    assert "| T2 | withheld (G5 STOP) |" in md2 and j2["withheld_arms"] == ["T2"] and j2["readable"] is True and "T6-T2" not in j2["contrasts"] and "T6s" in j2["policies"]
    out2b = tmp_path / "out2b"
    assert DA.main(["agg", "--dual-root", str(root), "--out", str(out2b), "--boot", "20", "--show-on-stop"]) == 3
    assert json.loads((out2b / "dual.json").read_text())["withheld_arms"] == [] and "shown for diagnosis only" in (out2b / "dual.md").read_text()
    # errors of the job are reported and make the scene missing
    (root / "T6" / DA.TAG / f"{scenes[7]}.json").write_text(json.dumps({"scene": scenes[7], "tag": DA.TAG, "error": "boom", "scene_row": {"scene": scenes[7]}}))
    assert DA.main(["agg", "--dual-root", str(root), "--arms", "T6", "--out", str(tmp_path / "out3"), "--boot", "20", "--show-on-stop"]) in (0, 3)
    g = json.loads((tmp_path / "out3" / "dual.json").read_text())["g5"]["per_arm"]["T6"]
    assert g["errors"] == {scenes[7]: "boom"} and scenes[7] in g["scenes_missing"]


def test_coverage_is_reported_and_duplicates_are_a_stop(tmp_path, R_pub, scenes):
    """The shipped-gate column is the published row set only when every published item is tabulated: a job row left out under a policy (NaN carve volume) or a scene without a result is said so; a (scene, id)
    row twice is never collapsed silently."""
    synth_job(tmp_path, R_pub, drop=[("T6", scenes[2])])
    rows = {"T0": DA.load_t0(DA.T0_CSV, scenes)}
    for a in DA.DUAL_ARMS:
        rows[a] = DA.load_arm(tmp_path, a, scenes)[0]
    rows["T2"][0] = dict(rows["T2"][0], carve=float("nan"))                                     # one item whose carve volume does not exist
    res = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20)
    pub_n = {a: sum(1 for k in R_pub[a]["B"]) for a in DA.ARMS}
    assert res["g5"]["per_arm"]["T2"]["status"] == "PASS" and res["g5"]["per_arm"]["T6"]["status"] == "PASS"                            # the gate compares the stock volumes: both still pass
    assert res["coverage"]["T0"] == {"published_items": 66, "tabulated_items": 66, "complete": True} and res["coverage"]["T6s"]["complete"] and res["coverage"]["T6s"]["published_items"] == 65
    assert res["coverage"]["T2"] == {"published_items": pub_n["T2"], "tabulated_items": pub_n["T2"] - 1, "complete": False} and res["left_out"]["T2"]["nan_volume"] == 1
    t6 = res["coverage"]["T6"]
    assert not t6["complete"] and t6["published_items"] == 66 and t6["tabulated_items"] == 66 - sum(1 for k in R_pub["T6"]["B"] if k[0] == scenes[2])           # a scene without a result
    md = DA.render_md(res)
    assert "**Incomplete coverage**" in md and "T2 65 of 66 published items tabulated" in md and "T6 " in md.split("**Incomplete coverage**")[1].split("\n")[0] and "T0 66 of 66" not in md
    assert "for the arms whose coverage is complete" in md
    ok = {"T0": rows["T0"], "T2": DA.load_arm(tmp_path, "T2", scenes)[0]}
    clean = DA.build(ok, R_pub, ("T0", "T2"), scenes, boot=20)
    assert all(c["complete"] for c in clean["coverage"].values()) and "Incomplete coverage" not in DA.render_md(clean)
    dup = [r for r in ok["T2"]] + [dict(ok["T2"][3])]                                            # the same (scene, id) twice
    g = DA.run_g5({"T2": dup}, R_pub, ["T2"], scenes)
    assert g["stop"] and g["per_arm"]["T2"]["status"] == "STOP" and g["per_arm"]["T2"]["duplicate_items"] == [[ok["T2"][3]["scene"], ok["T2"][3]["id"]]]
    assert "duplicate (scene, id) rows in the job output" in DA._gate_note(g["per_arm"]["T2"])
    assert DA.run_g5({"T2": ok["T2"]}, R_pub, ["T2"], scenes)["per_arm"]["T2"]["duplicate_items"] == []


def test_the_module_imports_nothing_that_needs_the_renderer():
    src = (REPO / "pipeline" / "eval" / "par_dual_agg.py").read_text()
    assert "import torch" not in src and "foodscan" not in src and "synth" not in src.replace("synthetic", "")


def test_env_drift_flag_is_printed_with_every_section_of_the_report(tmp_path, R_pub, scenes):
    synth_job(tmp_path, R_pub, perturb={("T2", scenes[3]): 1.0 + 5e-4})                             # environment drift on one scene: PASS_ENV_DRIFT, not a stop
    rows = {"T0": DA.load_t0(DA.T0_CSV, scenes)}
    for a in DA.DUAL_ARMS:
        rows[a] = DA.load_arm(tmp_path, a, scenes)[0]
    res = DA.build(rows, R_pub, DA.ARMS, scenes, boot=20)
    assert res["g5"]["status"] == "PASS_ENV_DRIFT" and res["g5"]["env_drift"] and not res["g5"]["stop"] and res["withheld_arms"] == []
    md = DA.render_md(res)
    assert "ENV-DRIFT flag raised" in md and md.count("[ENV-DRIFT]") == 3 and "(scene-clustered 95 % intervals) [ENV-DRIFT]" in md
