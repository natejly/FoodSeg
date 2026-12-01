"""Plated stack (C1 prompt + merge none + learned volume correction): opt-in switches, default unchanged, correction stage, fingerprint, generic-prompt backend."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from foodscan import main as fm
from foodscan import run_meal as rm
from foodscan import segment


def test_default_settings_unchanged_and_switch_overlays():
    assert fm.SETTINGS["plated_stack"] == "auto"
    base = {**fm.SETTINGS, "plated_stack": False}
    assert fm.effective_settings() == base and fm.effective_settings(meta={"scanMode": "single"}) == base
    on = fm.effective_settings(True)
    assert on["merge"] == "none" and on["generic_prompt"] == "single food item" and on["learned_correction"] == fm.PLATED_STACK_CKPT and on["plated_stack"] is True
    assert all(on[k] == fm.SETTINGS[k] for k in fm.SETTINGS if k not in fm.PLATED_STACK | {"plated_stack": 0})
    assert fm.SETTINGS["merge"] == "name" and "learned_correction" not in fm.SETTINGS and "generic_prompt" not in fm.SETTINGS


def test_auto_gate_follows_the_scan_declaration_and_explicit_flags_win():
    for mode in ("plated", "meal", "Plated"):
        assert fm.effective_settings(meta={"scanMode": mode}) == fm.effective_settings(True)
    assert fm.effective_settings(meta={"scanMode": "single"}, names=["rice", "beans"]) == {**fm.SETTINGS, "plated_stack": False}   # scanMode overrides the names, both ways
    assert fm.effective_settings(meta={"scanMode": "plated"}, names=["rice"]) == fm.effective_settings(True)
    plated = {"scanMode": "plated"}
    assert fm.effective_settings(False, plated) == {**fm.SETTINGS, "plated_stack": False}
    assert fm.effective_settings(True, {}) == fm.effective_settings(True)
    assert fm.effective_settings(False, {}, ["rice", "beans"]) == {**fm.SETTINGS, "plated_stack": False}
    assert fm.effective_settings(True, {}, ["rice"]) == fm.effective_settings(True)
    assert fm.is_plated_scan(None) is False and fm.is_plated_scan({"depthSource": "lidar"}) is False


def test_distinct_food_items_rule():
    d = fm.distinct_food_items
    assert d(["rice"]) == ["rice"] and d([]) == [] and d(["food", "meal"]) == []
    assert d(["steak", "gravy", "parsley"]) == ["steak"]                       # sauce / garnish never make a second item
    assert d(["pasta", "tomato sauce"]) == ["pasta"] and d(["chicken", "soy sauce", "green onion"]) == ["chicken"]
    assert d(["Apples", "apple", "kiwis"]) == ["apple", "kiwi"]               # plural / case dedupe
    assert d(["chicken", "grilled chicken breast"]) == ["grilled chicken breast"]   # subset names are one item
    assert d(["sesame chicken"]) == ["sesame chicken"]                         # a garnish word that is not the head stays a dish
    assert len(d(["rice", "grilled chicken breast", "broccoli"])) == 3


def test_gate_decision_records_source_and_reason():
    g = fm.gate_decision(None, {}, ["rice", "beans"])
    assert g["plated"] is True and g["source"] == "names" and g["distinct_items"] == ["rice", "bean"] and "2 distinct" in g["reason"]
    g = fm.gate_decision(None, {}, ["steak", "gravy"])
    assert g["plated"] is False and "1 distinct" in g["reason"]
    assert fm.gate_decision(None, {"scanMode": "meal"}, ["rice"]) ["source"] == "scanMode"
    assert fm.gate_decision(True, {})["source"] == "flag" and fm.gate_decision(False, {"scanMode": "plated"})["plated"] is False
    assert fm.gate_decision(None, {}, None, defer=True)["plated"] is None          # live VLM naming: undecided until the names exist
    assert fm.gate_decision(None, {})["plated"] is False                           # oracle masks, no names: off


def _spy_run_meal(monkeypatch):
    from foodscan import run_meal
    seen = []
    monkeypatch.setattr(run_meal, "run", lambda *a, **k: seen.append(k) or (_ for _ in ()).throw(RuntimeError("stop")))
    return seen


def test_single_item_scan_keeps_the_default_path(tmp_path, monkeypatch):
    seen = _spy_run_meal(monkeypatch)
    for meta in ({}, {"scanMode": "single"}):
        (tmp_path / "meta.json").write_text(json.dumps(meta))
        with pytest.raises(RuntimeError):
            fm.run(tmp_path, tmp_path / "out", names=["rice"])
        k = seen[-1]
        assert k["merge"] == "name" and "learned_correction" not in k and "generic_prompt" not in k and "plated_stack" not in k


def test_names_route_single_to_old_path_and_multi_to_stack(tmp_path, monkeypatch):
    seen = _spy_run_meal(monkeypatch)
    (tmp_path / "meta.json").write_text("{}")
    for names in (["rice"], ["steak", "gravy"]):
        with pytest.raises(RuntimeError):
            fm.run(tmp_path, tmp_path / "out", names=names)
        k = seen[-1]
        assert k["merge"] == "name" and "learned_correction" not in k and "generic_prompt" not in k
    with pytest.raises(RuntimeError):
        fm.run(tmp_path, tmp_path / "out", names=["rice", "chicken"])
    k = seen[-1]
    assert k["merge"] == "none" and k["generic_prompt"] == "single food item" and k["learned_correction"] == fm.PLATED_STACK_CKPT
    with pytest.raises(RuntimeError):                                          # --no-plated-stack wins over the names
        fm.run(tmp_path, tmp_path / "out", names=["rice", "chicken"], plated_stack=False)
    assert seen[-1]["merge"] == "name" and "learned_correction" not in seen[-1]


def _spy_naming(monkeypatch, vlm_names):
    """run_meal.run stand-in for live VLM mode: calls the plated_gate hook with the VLM names like _run does after naming, then stops."""
    from foodscan import run_meal
    seen = []

    def fake(scan, *a, **k):
        seen.append(k)
        if k["plated_gate"]:
            k["plated_gate"](vlm_names)
        raise RuntimeError("stop")
    monkeypatch.setattr(run_meal, "run", fake)
    return seen


def test_vlm_naming_gate_single_item_keeps_old_kwargs_multi_turns_the_stack_on(tmp_path, monkeypatch):
    (tmp_path / "meta.json").write_text("{}")
    seen = _spy_naming(monkeypatch, ["steak", "gravy"])
    with pytest.raises(RuntimeError):
        fm.run(tmp_path, tmp_path / "out")
    k = seen[-1]
    assert k["merge"] == "name" and "learned_correction" not in k and "generic_prompt" not in k and k["plated_gate"].overrides == {}
    assert k["plated_gate"].decision["plated"] is False
    seen = _spy_naming(monkeypatch, ["rice", "grilled chicken", "broccoli"])
    with pytest.raises(RuntimeError):
        fm.run(tmp_path, tmp_path / "out")
    g = seen[-1]["plated_gate"]
    assert g.decision["plated"] is True and g.decision["source"] == "vlm_names" and g.overrides == fm.PLATED_STACK
    for forced, key in ((True, "plated_gate"), (False, "plated_gate")):       # explicit flag: no hook at all
        with pytest.raises(RuntimeError):
            fm.run(tmp_path, tmp_path / "out", plated_stack=forced)
        assert seen[-1][key] is None
    (tmp_path / "meta.json").write_text(json.dumps({"scanMode": "single"}))    # scanMode present: decided before naming
    with pytest.raises(RuntimeError):
        fm.run(tmp_path, tmp_path / "out")
    assert seen[-1]["plated_gate"] is None and seen[-1]["merge"] == "name"


def test_run_meal_applies_gate_overrides_and_correction(monkeypatch):
    from foodscan import run_meal
    gate = type("G", (), {"overrides": dict(fm.PLATED_STACK)})()
    seen = []
    monkeypatch.setattr(run_meal, "_run", lambda scan, *a, **k: {"status": "ok", "items": []})
    monkeypatch.setattr(run_meal, "apply_learned", lambda res, ckpt, sd: seen.append(ckpt) or res)
    run_meal.run(Path("."), plated_gate=gate)
    assert seen == [fm.PLATED_STACK_CKPT]
    run_meal.run(Path("."), plated_gate=type("G", (), {"overrides": {}})())
    run_meal.run(Path("."))
    assert seen == [fm.PLATED_STACK_CKPT]


def test_plated_scan_routes_through_the_stack(tmp_path, monkeypatch):
    seen = _spy_run_meal(monkeypatch)
    (tmp_path / "meta.json").write_text(json.dumps({"scanMode": "plated"}))
    with pytest.raises(RuntimeError):
        fm.run(tmp_path, tmp_path / "out", names=["rice"])
    k = seen[-1]
    assert k["merge"] == "none" and k["generic_prompt"] == "single food item" and k["learned_correction"] == fm.PLATED_STACK_CKPT


def test_checkpoint_is_the_frozen_one_by_sha256():
    import hashlib
    assert hashlib.sha256(fm.PLATED_STACK_CKPT.read_bytes()).hexdigest() == fm.PLATED_STACK_SHA256


def test_tampered_checkpoint_is_refused(tmp_path, monkeypatch):
    seen = _spy_run_meal(monkeypatch)
    (tmp_path / "meta.json").write_text(json.dumps({"scanMode": "plated"}))
    bad = tmp_path / "bad.pkl"
    bad.write_bytes(b"not the frozen checkpoint")
    monkeypatch.setattr(fm, "PLATED_STACK_CKPT", bad)
    monkeypatch.setitem(fm.PLATED_STACK, "learned_correction", bad)
    with pytest.raises(RuntimeError, match="sha256"):
        fm.run(tmp_path, tmp_path / "out", names=["rice"])
    assert not seen


def test_run_meal_exposes_the_flags():
    import inspect
    assert inspect.signature(rm._run).parameters["generic_prompt"].default is None
    assert inspect.signature(rm.run).parameters["learned_correction"].default is None


def test_missing_checkpoint_is_an_error_not_a_silent_skip(tmp_path, monkeypatch):
    (tmp_path / "meta.json").write_text("{}")
    monkeypatch.setitem(fm.PLATED_STACK, "learned_correction", tmp_path / "nope.pkl")
    with pytest.raises(FileNotFoundError):
        fm.run(tmp_path, tmp_path / "out", names=["rice"], masks_dir=tmp_path, plated_stack=True)


def test_generic_prompt_backend_maps_only_the_generic_key():
    seen = []

    class Inner:
        def set_image(self, img):
            return img

        def detect(self, state, prompt):
            seen.append(prompt)
            return np.zeros((0, 2, 2), bool), np.zeros(0, np.float32)

    b = segment.GenericPrompt(Inner(), "single food item")
    b.detect(None, segment.FOOD)
    b.detect(None, "rice")
    assert seen == ["single food item", "rice"]


def test_fingerprint_ignores_non_geometry_files(tmp_path):
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    d = tmp_path / "foodscan"
    d.mkdir()
    for n in ("run_meal.py", "matching.py", "dish_subtract.py", "main.py"):
        (d / n).write_text("a")
    f0 = F.pipeline_fingerprint(d)
    for n in ("matching.py", "dish_subtract.py", "main.py"):
        (d / n).write_text("changed")
    assert F.pipeline_fingerprint(d) == f0
    (d / "run_meal.py").write_text("changed")
    assert F.pipeline_fingerprint(d) != f0


def _toy_ckpt(tmp_path, version):
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    from synth_learn import rm_model as M
    from synth_learn.tests.test_rm import toy_table
    df = toy_table()
    b = M.with_cqr(M.fit(M.Spec(n_iter=40, depth=2), df, F.feature_columns(df.columns), M.target_of(df)), 0.05)
    M.save_ckpt(tmp_path / "m.pkl", {"item": b}, {"pipeline_version": version, "gate_min_items": 2, "cond": "toy", "width_thr": {"item": {"0.8": 0.3}}})
    return tmp_path / "m.pkl"


def test_apply_learned_replaces_volume_scales_mass_and_gates_single_items(tmp_path):
    pytest.importorskip("pandas")
    from synth_learn.tests.test_rm import fake_result
    ck = _toy_ckpt(tmp_path, "v1")
    one = fake_result(1)
    o1 = rm.apply_learned(one, ck, tmp_path)
    assert o1["items"][0]["volume_ml"] == one["items"][0]["volume_ml"] and "volume_pipeline_ml" not in o1["items"][0]
    base = fake_result(3)
    for it in base["items"]:
        it.update(kcal=100.0, protein_g=1.0, carb_g=2.0, fat_g=3.0)
    base["totals"] = {"volume_ml": sum(i["volume_ml"] for i in base["items"])}
    out = rm.apply_learned(json.loads(json.dumps(base)), ck, tmp_path)
    for it, b in zip(out["items"], base["items"]):
        assert it["volume_pipeline_ml"] == b["volume_ml"] and it["volume_ml"] == it["volume_learned_ml"] != b["volume_ml"]
        r = it["volume_ml"] / b["volume_ml"]
        assert it["mass_g"] == pytest.approx(b["mass_g"] * r) and it["kcal"] == pytest.approx(100.0 * r)
    assert out["totals"]["volume_ml"] == pytest.approx(sum(i["volume_ml"] for i in out["items"]))
    assert out["learned"]["ckpt"] == str(ck)


def test_apply_learned_refuses_other_geometry(tmp_path):
    pytest.importorskip("pandas")
    from synth_learn.apply import VersionMismatch
    from synth_learn.tests.test_rm import fake_result
    ck = _toy_ckpt(tmp_path, "trained-against-A")
    with pytest.raises(VersionMismatch):
        rm.apply_learned(fake_result(3, with_version="B"), ck, tmp_path)


def _fake_run(scene, items, sset="v3train"):
    return {"scene": scene, "set": sset, "scene_dir": "/nonexistent", "items": [], "gt_match": {"gt_items": [
        {"id": i, "name": n, "asset": a, "scored": True, "volume_ml": 10.0} for i, (n, a) in enumerate(items)]}}


def test_split_is_group_disjoint_and_links_runs(tmp_path):
    pytest.importorskip("pandas")
    from synth_learn import stack_split as S
    rng = np.random.default_rng(0)
    assets = [f"nv3d_id-{i}-x" for i in range(30)]
    for cond in ("sam", "gt"):
        d = tmp_path / "runs" / cond / "v3train"
        d.mkdir(parents=True)
        r2 = np.random.default_rng(1)
        for k in range(150):
            its = [(f"f{j}", assets[int(r2.integers(0, 30))] if r2.random() < 0.6 else "") for j in range(int(r2.integers(2, 4)))]
            (d / f"s{k:06d}.json").write_text(json.dumps(_fake_run(f"s{k:06d}", its)))
    class A:  # noqa: D401
        runs, out = str(tmp_path / "runs"), str(tmp_path / "out")
    info = S.cmd_split(A)
    assert info["n_tune"] > 0 and info["n_test"] > 0 and not set(info["tune"]) & set(info["test"])
    grp = lambda s: {g["asset"] or f"proc:{g['name']}" for g in json.loads((tmp_path / "runs/gt/v3train" / (s.split(":")[1] + ".json")).read_text())["gt_match"]["gt_items"]}   # noqa: E731
    tune_g = set().union(*[grp(s) for s in info["tune"]])
    test_fold_g = set().union(*[grp(s) for s in info["test"]]) - tune_g
    assert test_fold_g and (tmp_path / "out/runs_tune/sam/fresh_test").is_dir()
    r = json.loads(next((tmp_path / "out/runs_tune/gt/fresh_test").glob("*.json")).read_text())
    assert r["set"] == "fresh_test"


def test_rule_adopts_only_with_ci_below_zero_and_dish_not_worse(tmp_path):
    pd = pytest.importorskip("pandas")
    from synth_learn import stack_split as S
    sel = tmp_path / "sel_sam"
    sel.mkdir()
    conv = "unmatched counted as 100 % error"

    def write(d_hi, dish_l):
        pd.DataFrame([{"estimator": "v_pipe", "convention": conv, "subset": "all", "n": 100, "med_ape": 0.3}, {"estimator": "v_learned", "convention": conv, "subset": "all", "n": 100, "med_ape": 0.2,
                      "d_med": -0.1, "d_med_lo": -0.15, "d_med_hi": d_hi}]).to_csv(sel / "oof_items.csv", index=False)
        pd.DataFrame([{"estimator": "v_pipe", "med_ape": 0.12}, {"estimator": "v_item_sum(oof items)", "med_ape": dish_l}]).to_csv(sel / "oof_scene.csv", index=False)

    class A:
        pass
    A.sel, A.out = str(tmp_path), str(tmp_path / "d.json")
    write(-0.03, 0.12)
    assert S.cmd_rule(A)["adopt_learned_correction"] is True
    write(0.01, 0.12)
    assert S.cmd_rule(A)["adopt_learned_correction"] is False         # CI includes 0
    write(-0.03, 0.14)
    assert S.cmd_rule(A)["adopt_learned_correction"] is False         # dish total worse by 2 pp


def test_fingerprint_skips_the_opt_in_and_eval_only_files(tmp_path):
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    d = tmp_path / "foodscan"
    d.mkdir()
    (d / "run_meal.py").write_text("a")
    f0 = F.pipeline_fingerprint(d)
    for n in ("multisource.py", "name_hedge.py", "semantic_match.py"):
        (d / n).write_text("new opt-in file")
    assert F.pipeline_fingerprint(d) == f0


def test_frozen_checkpoint_is_accepted_on_this_tree_and_a_geometry_edit_is_not():
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    from synth_learn import rm_model as M
    from synth_learn.apply import VersionMismatch, check_version
    try:
        _, meta = M.load_ckpt(fm.PLATED_STACK_CKPT)
    except Exception as e:                       # noqa: BLE001  numpy 2 / sklearn of the training env needed to unpickle
        pytest.skip(f"checkpoint not loadable here: {e}")
    assert check_version({}, meta) == F.pipeline_fingerprint()          # no --force: skip list + the verified alias
    with pytest.raises(VersionMismatch):
        check_version({"pipeline_version": "0" * 64}, meta)


def test_head_fingerprint_is_accepted_by_the_configured_checkpoint():
    """Needs no unpickling (never skips): any foodscan edit that moves the fingerprint off the adopted checkpoint's accepted set breaks plated scans, so fail here."""
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    ckpt_fp = "ab7f57618149e1c5e6cdc796c086734dd60e01ce404fd2e6d925c2ae37f72698"      # fingerprint stamped in results/plated_volume/frozen/stack_sam.pkl
    have = F.pipeline_fingerprint()
    assert have == ckpt_fp or have in F.FINGERPRINT_ALIASES[ckpt_fp], f"foodscan fingerprint {have} not accepted by the plated checkpoint: verify the diff is geometry-neutral and alias it, or retrain"


def test_adopted_checkpoint_is_timing_free_and_carries_head_fingerprint():
    pytest.importorskip("pandas")
    from synth_learn import rm_features as F
    from synth_learn import rm_model as M
    try:
        models, meta = M.load_ckpt(fm.PLATED_STACK_CKPT)
    except Exception as e:                       # noqa: BLE001  numpy 2 needed to unpickle
        pytest.skip(f"checkpoint not loadable here: {e}")
    assert not any(F.is_wallclock(c) for b in models.values() for c in b.cols)
    assert meta["pipeline_version"] == F.pipeline_fingerprint()        # native, no alias
