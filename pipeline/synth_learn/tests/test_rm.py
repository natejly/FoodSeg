"""Tests of the run_meal-trained correction (synth_learn.rm_*, apply): features, GT matching, CQR calibration, gate, version refusal, leakage check."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")                       # synth_learn.rm_model imports scikit-learn; without it the module cannot be collected

from synth_learn import apply as AP
from synth_learn import rm_apply as RA
from synth_learn import rm_features as F
from synth_learn import rm_match as RM
from synth_learn import rm_model as M


def fake_item(i, name="rice", vol=100.0, kind="pile", h=30.0):
    return {"id": i, "name": name, "kind": kind, "volume_ml": vol, "volume_envelope_ml": vol * 1.1, "volume_carved_ml": vol, "carve_model_ml": vol * 1.05, "hidden_ml": 5.0, "footprint_cm2": 50.0,
            "height_mm": h, "height_max_mm": h + 5, "n_points": 3000, "label_margin": 0.9, "agree_fraction": 0.95, "mass_g": 80.0, "kcal": None, "density_g_per_ml": 0.8,
            "hull_feat": {"ok": 1, "fullness": 0.7, "aspect": 1.2, "lists": [1, 2]}, "support_local": {"dish_dz_mm": 6.0}}


def fake_result(n_items, seed=0, with_version="v1"):
    rng = np.random.default_rng(seed)
    items = [fake_item(i + 1, f"food{i}", float(rng.uniform(30, 200)), "pile" if i % 2 else "pieces", float(rng.uniform(15, 40))) for i in range(n_items)]
    r = {"scan": "s0", "frames": 24, "items": items, "dropped_items": [], "plane_normal": [0, 1, 0],
         "support": {"carve": {"sigma_mm": 2.0, "used": True}, "views": {"n_good": 24, "stride": 1}, "merge": {"merged": {}, "items": n_items}, "lift": {"agree_fraction": 0.95},
                     "dish_surface": {"mode": "flat", "status": "ok", "scale_mm": 1.2}, "plane": {"tilt_deg": 1.0}}}
    r["support"]["pose_correct"] = {"refine": {"mode": "refine", "n_views": 24, "rho": 0.5, "gain_all": 0.1, "total_s": 4.0 + seed,
                                               "timing": {"fit_solve_s": 1.0 + seed, "check_s": 2.0, "final_solve_s": 3.0}}}
    if with_version:
        r["pipeline_version"] = with_version
    return r


def with_timings(r, k):
    """Same result with every wall-clock number of the pose refinement multiplied by k (a k-times slower node)."""
    r = json.loads(json.dumps(r))
    rf = r["support"]["pose_correct"]["refine"]
    rf["total_s"] *= k
    rf["timing"] = {n: v * k for n, v in rf["timing"].items()}
    return r


def toy_table(n_scenes=60, seed=0):
    rows = []
    rng = np.random.default_rng(seed)
    for s in range(n_scenes):
        res = fake_result(int(rng.integers(2, 5)), seed=s)
        t = F.item_table(res, scene=f"set:s{s}")
        t["target_ml"] = t["v_pipe"] * np.exp(0.2 - 0.004 * t["height_mm"] + rng.normal(0, 0.1, len(t)))   # a learnable bias that depends on a feature
        rows.append(t)
    df = pd.concat(rows, ignore_index=True)
    df["n_gt"], df["asset"] = 1, ""
    return df


def test_item_table_has_no_gt_and_no_mass_columns():
    t = F.item_table(fake_result(3))
    assert len(t) == 3 and (t["v_pipe"] > 0).all()
    cols = set(t.columns)
    assert not any(c.startswith(("gt_", "mass_g", "kcal", "density")) for c in cols)
    assert {"hf_fullness", "sl_dish_dz_mm", "s_carve_sigma_mm", "s_ds_ok", "d_hidden_frac", "kind_pile"} <= cols
    assert "hf_lists" not in cols                                   # lists are skipped
    nn = set(F.feature_columns(t.columns, use_name=False))
    assert not nn & ({"kind", "envelope_ratio", "volume_solid_est_ml"} | {f"kind_{k}" for k in F.KINDS})
    assert "height_mm" in nn and "kind_pile" in set(F.feature_columns(t.columns, use_name=True))


def test_cqr_gives_nominal_coverage_on_heldout():
    rng = np.random.default_rng(1)
    n = 4000
    y = rng.normal(0, 0.3, n) * (1 + (rng.random(n) > 0.5))           # heteroscedastic
    lo, hi = np.full(n, -0.15), np.full(n, 0.15)                       # a deliberately too narrow "80 %" interval
    Q = M.cqr_q(y[:2000], lo[:2000], hi[:2000], 0.2)
    cov_raw = ((y[2000:] >= lo[2000:]) & (y[2000:] <= hi[2000:])).mean()
    cov_cal = ((y[2000:] >= lo[2000:] - Q) & (y[2000:] <= hi[2000:] + Q)).mean()
    assert cov_raw < 0.5 and abs(cov_cal - 0.8) < 0.03


def test_fit_predict_and_checkpoint_roundtrip(tmp_path):
    df = toy_table()
    cols = F.feature_columns(df.columns)
    y = M.target_of(df)
    b = M.with_cqr(M.fit(M.Spec(n_iter=60, depth=2), df, cols, y), 0.05)
    p = M.save_ckpt(tmp_path / "m.pkl", {"item": b}, {"pipeline_version": "v1", "gate_min_items": 2})
    models, meta = M.load_ckpt(tmp_path / "m.pkl")
    out = models["item"].predict(df)
    assert len(p) == 64 and meta["gate_min_items"] == 2
    assert np.median(np.abs(out["vol"] / df["target_ml"] - 1)) < np.median(np.abs(df["v_pipe"] / df["target_ml"] - 1))     # learned the bias
    assert (out["q10"] <= out["vol"] * 1.0001).mean() > 0.9 and (out["width"] > 0).all()


def _ckpt(tmp_path, version="v1"):
    df = toy_table()
    cols = F.feature_columns(df.columns)
    y = M.target_of(df)
    b = M.with_cqr(M.fit(M.Spec(n_iter=40, depth=2), df, cols, y), 0.05)
    M.save_ckpt(tmp_path / "m.pkl", {"item": b}, {"pipeline_version": version, "gate_min_items": 2, "cond": "toy", "width_thr": {"item": {"0.8": 0.3}}})
    return str(tmp_path / "m.pkl")


def test_apply_gate_leaves_single_item_scans_untouched(tmp_path):
    ck = _ckpt(tmp_path)
    one = fake_result(1)
    out = AP.apply_result(one, ck)
    assert out["items"][0]["volume_learned_ml"] == out["items"][0]["volume_ml"] == one["items"][0]["volume_ml"]
    assert out["items"][0]["learned_applied"] is False
    two = AP.apply_result(fake_result(3), ck)
    assert all(it["learned_applied"] for it in two["items"]) and any(it["volume_learned_ml"] != it["volume_ml"] for it in two["items"])
    assert all(it["volume_ml"] == o["volume_ml"] for it, o in zip(two["items"], fake_result(3)["items"]))      # the reported volume and mass are never edited
    assert {c["name"] for c in two["learned"]["classes"]} == {f"food{i}" for i in range(3)}


def test_apply_refuses_other_pipeline_version(tmp_path):
    ck = _ckpt(tmp_path, version="trained-against-A")
    with pytest.raises(AP.VersionMismatch):
        AP.apply_result(fake_result(3, with_version="B"), ck)
    assert AP.apply_result(fake_result(3, with_version="B"), ck, force=True)["items"][0]["learned_applied"]
    assert AP.apply_result(fake_result(3, with_version="trained-against-A"), ck)["items"][0]["learned_applied"]


def _scene(tmp_path, shift=0.0):
    """Two GT blobs (ids 1, 2; 2 is tiny) next to each other; lift cloud = GT points shifted by `shift` m with SAM-like labels (the big item covers the boundary of the small one)."""
    rng = np.random.default_rng(0)
    big = rng.normal([0, 0, 0.02], [0.02, 0.02, 0.005], (6000, 3))
    small = rng.normal([0.05, 0, 0.01], [0.006, 0.006, 0.004], (800, 3))
    g = np.r_[big, small]
    gl = np.r_[np.full(6000, 1), np.full(800, 2)]
    sd = tmp_path / "sc"
    (sd / "gt").mkdir(parents=True, exist_ok=True)
    np.savez(sd / "gt/points.npz", xyz=g, label=gl)
    (sd / "gt.json").write_text(json.dumps({"container": {"kind": "plate"}, "items": [
        {"id": 1, "name": "a", "source": "procedural_piece", "asset_id": None, "volume_ml": 100.0}, {"id": 2, "name": "b", "source": "procedural_piece", "asset_id": None, "volume_ml": 20.0}]}))
    xyz = g + shift
    lab = gl.copy()
    np.savez(tmp_path / "lift.npz", xyz=xyz, lift_label=lab, lift_nvotes=np.full(len(xyz), 5))
    res = {"items": [{"id": 1}, {"id": 2}], "dropped_items": [], "support": {"merge": {"merged": {}}}}
    return sd, res


def test_match_identity_and_registered(tmp_path):
    sd, res = _scene(tmp_path, shift=0.0)
    m = RM.match_scene(res, tmp_path / "lift.npz", sd, identity=True)
    assert m["items"][1]["target_ml"] == 100.0 and m["items"][2]["target_ml"] == 20.0 and not m["unmatched"]
    sd, res = _scene(tmp_path, shift=0.012)                                    # drifted cloud: ICP must undo a 12 mm offset
    m = RM.match_scene(res, tmp_path / "lift.npz", sd, identity=False)
    assert m["items"][1]["gt_ids"] == [1] and m["items"][2]["gt_ids"] == [2]
    res["support"]["merge"]["merged"] = {"2": 1}                               # item 2 merged into 1 (same-name touching): item 1 covers both, target = sum
    res["items"] = [{"id": 1}]
    m = RM.match_scene(res, tmp_path / "lift.npz", sd, identity=True)
    assert m["items"][1]["n_gt"] == 2 and m["items"][1]["target_ml"] == 120.0


def test_heldout_check_flags_train_assets(tmp_path):
    from synth_learn import heldout_check as H
    from synth_learn.assets import NOVEL_POOL_ASSETS, TEST_POOL_ASSETS, TRAIN_ASSETS
    d = tmp_path / "test" / "scans"
    for sid, asset in (("s003000", sorted(TEST_POOL_ASSETS)[0]), ("s003001", sorted(TRAIN_ASSETS)[0]), ("s003002", sorted(NOVEL_POOL_ASSETS)[0])):
        (d / sid).mkdir(parents=True)
        (d / sid / "gt.json").write_text(json.dumps({"provenance": {"seed": 3, "scene_index": int(sid[1:])}, "items": [{"asset_id": asset}, {"asset_id": None}]}))
    ns, ni, bad = H.check_root(tmp_path / "test", "test", 3, 3000)
    assert ns == 3 and len(bad) == 2 and any("TRAIN pool" in b for b in bad) and any("other held-out pool" in b for b in bad)
    (d / "s003000" / "gt.json").write_text(json.dumps({"provenance": {"seed": 2, "scene_index": 2000}, "items": []}))
    assert any("provenance" in b for b in H.check_root(tmp_path / "test", "test", 3, 3000)[2])


def test_wallclock_columns_are_found_and_excluded_from_every_feature_list():
    t = F.item_table(fake_result(3), scene="s")
    wall = sorted(c for c in t.columns if F.is_wallclock(c))
    assert wall == ["s_rf_timing_check_s", "s_rf_timing_final_solve_s", "s_rf_timing_fit_solve_s", "s_rf_total_s"]     # the tables still carry them (the old checkpoint used them)
    for use_name in (True, False):
        assert not any(F.is_wallclock(c) for c in F.feature_columns(t.columns, use_name))
    assert "s_rf_gain_all" in F.feature_columns(t.columns) and "hf_s_over_v_cm" not in wall and not F.is_wallclock("s_ds_n_wall")
    assert F.is_wallclock("sc_s_rf_total_s") and F.is_wallclock("sc_s_rf_timing_check_s")                               # class-level copies


def test_corrected_volumes_do_not_depend_on_wallclock_timings(tmp_path):
    ck = _ckpt(tmp_path)
    models, _ = M.load_ckpt(ck)
    assert not any(F.is_wallclock(c) for b in models.values() for c in b.cols)
    base = AP.apply_result(fake_result(4), ck)
    for k in (0.1, 2.0, 50.0):
        slow = AP.apply_result(with_timings(fake_result(4), k), ck)
        assert [it["volume_learned_ml"] for it in slow["items"]] == [it["volume_learned_ml"] for it in base["items"]]
        assert slow["learned"]["dish_total"] == base["learned"]["dish_total"]
