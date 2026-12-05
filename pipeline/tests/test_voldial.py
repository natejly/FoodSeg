"""The volume-dial harness (docs/VOL_DIAL.md): knob sets and their run-time overrides, the cells file and builder (scene guard, TEST gate), the collector, the identity gate.  Synthetic fixtures only (no cluster data,
no open3d: the foodscan modules the overrides patch are replaced by fakes)."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import voldial_cells as VC  # noqa: E402
from eval import voldial_collect as VL  # noqa: E402
from eval import voldial_common as C  # noqa: E402
from eval import voldial_identity as VI  # noqa: E402
from eval import voldial_knobs as K  # noqa: E402
from tools import voldial_scans_table as ST  # noqa: E402


# ------------------------------------------------------------------ knobs
def test_stock_resolves_to_stock_and_is_run_without_any_override():
    for src in K.SOURCES:
        r = K.resolve({}, src, "B")
        assert K.is_stock(r, src, "B")
        assert K.changes(r, src, "B") == {}
        assert K.run_kwargs(r, src, "B") == {}
    assert K.resolve({}, "gt", "B")["refine_order"] == "masks_first"
    assert K.resolve({}, "sam", "B")["refine_order"] == "automatic"


def test_hash_depends_on_the_resolved_settings_only():
    h0 = K.knob_hash(K.resolve({}, "gt", "B"))
    assert K.knob_hash(K.resolve({"hidden_scale": 1.0, "margin_k": 1}, "gt", "B")) == h0
    assert K.knob_hash(K.resolve({"hidden_scale": 0.5}, "gt", "B")) != h0
    # 'other' on GT masks is the automatic order, the same settings as asking for it by name
    assert K.knob_hash(K.resolve({"refine_order": "other"}, "gt", "B")) == K.knob_hash(K.resolve({"refine_order": "automatic"}, "gt", "B"))
    assert len(h0) == 12


def test_refine_order_resolution_per_source_and_rung():
    assert K.resolve({"refine_order": "other"}, "gt", "B")["refine_order"] == "automatic"
    assert K.resolve({"refine_order": "other"}, "sam", "B")["refine_order"] == "masks_first"
    assert K.resolve({"refine_order": "other"}, "real", "B")["refine_order"] == "automatic"
    for rung in ("P", "NP"):
        assert K.resolve({}, "gt", rung)["refine_order"] == "n/a"
        with pytest.raises(ValueError):
            K.resolve({"refine_order": "other"}, "gt", rung)


def test_validate_rejects_unknown_f7_and_out_of_range():
    with pytest.raises(ValueError):
        K.validate({"nonsense": 1})
    with pytest.raises(NotImplementedError):
        K.validate({"sil_dilate_px": 4})
    with pytest.raises(ValueError):
        K.validate({"vote_frac": 1.5})
    with pytest.raises(ValueError):
        K.validate({"hidden_scale": -1})
    with pytest.raises(ValueError):
        K.validate({"refine_order": "sideways"})


def test_run_kwargs_name_the_constants_of_run_meal():
    r = K.resolve({"shell_scale": 0.5, "margin_k": 0.75, "margin_floor_mm": 0.5}, "gt", "B")
    assert K.run_kwargs(r, "gt", "B") == {"carve_shell_model_scale": 0.5, "carve_margin_k": 0.75, "carve_margin_floor_mm": 0.5}
    from eval.rmask_dev import MASKLESS_REFINE
    assert K.MASKLESS_REFINE == MASKLESS_REFINE
    a = K.resolve({"refine_order": "automatic"}, "gt", "B")
    kw = K.run_kwargs(a, "gt", "B")
    assert kw["support_local"] is False and kw["pose_refine_kw"] == MASKLESS_REFINE
    # masks first on the SAM replay entry has no keyword; on the saved-mask entry the automatic order of the SAM source needs the keywords
    with pytest.raises(NotImplementedError):
        K.run_kwargs(K.resolve({"refine_order": "other"}, "sam", "B"), "sam", "B")
    assert K.run_kwargs(K.resolve({"refine_order": "other"}, "sam", "B"), "sam", "B", entry_order="masks_first") == {}
    assert K.run_kwargs(K.resolve({}, "sam", "B"), "sam", "B", entry_order="masks_first")["support_local"] is False
    assert K.run_kwargs(K.resolve({}, "sam", "B"), "sam", "B") == {}


def test_names_and_the_declared_round2a_grid():
    assert K.knob_name({}) == "stock"
    sets = K.round2a_knobsets()
    assert len(sets) == 14                                   # stock + F3 (3) + F4 (4) + F5 (5) + F6 (1)
    fam = [K.family_of_set(v) for v in sets.values()]
    assert fam.count("F3") == 3 and fam.count("F4") == 4 and fam.count("F5") == 5 and fam.count("F6") == 1 and fam.count("stock") == 1
    hashes = {K.knob_hash(K.resolve(v, "gt", "B")) for v in sets.values()}
    assert len(hashes) == 14                                 # no two sets resolve to the same settings
    assert K.knob_name({"margin_k": 0.75, "vote_frac": 0.1}) == "mk0.75_vf0.1"
    assert K.knob_name({"refine_order": "other"}) == "ro-other"


def _fake_foodscan(monkeypatch):
    vol = types.ModuleType("foodscan.volume")
    vol.CARVE_VOTE_FRAC = 0.05
    par = types.ModuleType("foodscan.partition")
    par.CARVE_VOTE_FRAC = 0.05
    monkeypatch.setitem(sys.modules, "foodscan.volume", vol)
    monkeypatch.setitem(sys.modules, "foodscan.partition", par)
    import foodscan.hull_excess as HE
    return vol, par, HE


def test_applied_patches_and_restores_the_module_globals(monkeypatch):
    vol, par, HE = _fake_foodscan(monkeypatch)
    orig = HE.excess_ml
    r = K.resolve({"vote_frac": 0.1, "hidden_scale": 0.5}, "gt", "B")
    with K.applied(r, "gt", "B") as kw:
        assert kw == {}
        assert vol.CARVE_VOTE_FRAC == 0.1 and par.CARVE_VOTE_FRAC == 0.1
        assert HE.excess_ml is not orig and HE.excess_ml._voldial_scale == 0.5
    assert vol.CARVE_VOTE_FRAC == 0.05 and par.CARVE_VOTE_FRAC == 0.05 and HE.excess_ml is orig
    with K.applied(K.resolve({}, "gt", "B"), "gt", "B") as kw:                 # stock patches nothing
        assert kw == {} and vol.CARVE_VOTE_FRAC == 0.05 and HE.excess_ml is orig
    with pytest.raises(RuntimeError):                                          # restored also when the body raises
        with K.applied(r, "gt", "B"):
            raise RuntimeError("boom")
    assert vol.CARVE_VOTE_FRAC == 0.05 and HE.excess_ml is orig


def test_scaled_excess_scales_the_shipped_subtraction_and_keeps_the_clip(monkeypatch):
    _, _, HE = _fake_foodscan(monkeypatch)
    f = {"ok": 1, "footprint_cm2": 20.0, "V_ml": 100.0}
    x1 = HE.excess_ml("frac", f, 100.0, True)
    assert x1 > 0
    assert K.scaled_excess(HE.excess_ml, 0.0)("frac", f, 100.0, True) == 0.0
    assert K.scaled_excess(HE.excess_ml, 0.5)("frac", f, 100.0, True) == pytest.approx(0.5 * x1, rel=1e-12)
    assert K.scaled_excess(HE.excess_ml, 1.5)("frac", f, 100.0, True) == pytest.approx(1.5 * x1, rel=1e-12)
    big = {"ok": 1, "footprint_cm2": 1000.0, "V_ml": 100.0}                      # shipped clip at 0.5 x carved binds; the scaled one keeps that cap
    assert HE.excess_ml("frac", big, 100.0, True) == pytest.approx(30.0) or HE.excess_ml("frac", big, 100.0, True) <= 50.0
    assert K.scaled_excess(HE.excess_ml, 4.0)("frac", big, 100.0, True) <= 50.0 + 1e-12
    assert K.scaled_excess(HE.excess_ml, 1.0)("frac", f, 100.0, True) == x1


# ------------------------------------------------------------------ common and cells
def test_forbidden_scene_range():
    assert C.forbidden_scene("s996000") and C.forbidden_scene("s997999") and C.forbidden_scene("s997000")
    assert not C.forbidden_scene("s995999") and not C.forbidden_scene("s998000") and not C.forbidden_scene("s901000")
    with pytest.raises(PermissionError):
        C.check_scene("s996500")


def _scans(tmp_path, rows=None):
    rows = rows or []
    for obj, cat, split in (("o1", "apple", "DEV"), ("o2", "apple", "DEV"), ("o3", "egg", "DEV"), ("o4", "egg", "TEST")):
        for cap in ("T0", "T2", "T6"):
            for sen in ("ip", "v3b"):
                rows.append({"scene": f"s9980{len(rows):02d}", "scan_dir": f"/x/{cap}/{sen}/s9980{len(rows):02d}", "capture": cap, "sensor": sen, "split": split, "category": cat, "object": obj})
    p = tmp_path / "scans.tsv"
    pd.DataFrame(rows).to_csv(p, sep="\t", index=False)
    return p, rows


def test_cells_file_roundtrip_and_builder_counts(tmp_path):
    p, rows = _scans(tmp_path)
    scans = VC.read_scans(p)
    plan = VC.default_plan("1", "EASY", sam_dump="/dump")
    knobs = {"stock": {}, **K.round2a_knobsets()}
    cells, summ = VC.build(scans, plan, knobs)
    dev = [r for r in rows if r["split"] == "DEV"]
    assert summ["groups"]["r1_gt"]["cells"] == len(dev) * 3                   # B, P, NP
    assert [g for g in summ["groups"] if g.startswith("r1_sam")] == ["r1_sam_T0", "r1_sam_T2", "r1_sam_T6"]
    assert sum(summ["groups"][g]["cells"] for g in ("r1_sam_T0", "r1_sam_T2", "r1_sam_T6")) == len(dev)      # rung B only, one group per capture
    assert all(c.split == "DEV" for c in cells)
    assert len({(c.celltag, c.scene) for c in cells}) == len(cells)
    C.write_cells(tmp_path / "cells.tsv", cells)
    assert C.read_cells(tmp_path / "cells.tsv") == cells
    sam = [c for c in cells if c.masks == "sam"]
    assert sam and all(c.masks_src == f"/dump/{c.capture}" and c.set == "EASY" for c in sam)                # a dump root per capture: the file is keyed by the scene id only
    assert {(c.capture, c.sensor) for c in sam} == {(cap, sen) for cap in ("T0", "T2", "T6") for sen in ("ip", "v3b")}
    assert {c.masks_src for c in sam if c.sensor == "ip"} == {c.masks_src for c in sam if c.sensor == "v3b"}   # the two sensors of a capture share its dump


def test_builder_refuses_test_without_the_frozen_file_and_other_knobs(tmp_path):
    p, _ = _scans(tmp_path)
    scans = VC.read_scans(p)
    knobs = {"stock": {}, **K.round2a_knobsets()}
    plan = {"set": "EASY", "groups": [{"name": "t", "splits": ["TEST"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "knobs": ["stock", "hs0.5"], "budget": False}]}
    with pytest.raises(PermissionError):
        VC.build(scans, plan, knobs)
    fz = tmp_path / "frozen.json"
    fz.write_text(json.dumps({"frozen": True, "configs": [{"name": "ss2", "capture": "T2", "knobs": {"shell_scale": 2.0}}]}))
    with pytest.raises(PermissionError):                                       # hs0.5 is not in the frozen file
        VC.build(scans, plan, knobs, fz)
    plan["groups"][0]["knobs"] = ["stock", "ss2"]
    cells, summ = VC.build(scans, plan, knobs, fz)
    assert len(cells) == 2 and summ["test_gate"]["allowed_knobs"] == ["ss2", "stock"]
    plan["groups"][0]["captures"] = ["T6"]                                     # the frozen configuration names T2 only
    with pytest.raises(PermissionError):
        VC.build(scans, plan, knobs, fz)
    plan["groups"][0]["captures"] = ["T2"]
    with pytest.raises(PermissionError):                                       # the same NAME with another definition is not the frozen knob set
        VC.build(scans, plan, {**knobs, "ss2": {"shell_scale": 1.5}}, fz)
    (tmp_path / "bad.json").write_text(json.dumps({"frozen": False, "configs": []}))
    with pytest.raises(ValueError):
        C.load_frozen(tmp_path / "bad.json")
    (tmp_path / "bad2.json").write_text(json.dumps({"frozen": True, "configs": [{"name": "x"}]}))
    with pytest.raises(ValueError):                                            # a config without its knobs
        C.load_frozen(tmp_path / "bad2.json")


def test_conflicting_duplicate_cells_are_an_error_not_a_silent_merge(tmp_path):
    p, _ = _scans(tmp_path)
    scans = VC.read_scans(p)
    knobs = {"stock": {}, **K.round2a_knobsets()}
    g = {"name": "a", "splits": ["DEV"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "knobs": ["stock"], "budget": False}
    h = {**g, "name": "b", "budget": True}
    with pytest.raises(ValueError):
        VC.build(scans, {"set": "E", "groups": [g, h]}, knobs)
    cells, _ = VC.build(scans, {"set": "E", "groups": [g, {**g, "name": "c"}]}, knobs)       # an identical repeat is merged
    assert len(cells) == len({c.scene for c in cells})


def test_an_object_cannot_be_on_both_sides_of_the_split(tmp_path):
    rows = [{"scene": "s998001", "scan_dir": "/x/s998001", "capture": "T2", "sensor": "ip", "split": "DEV", "category": "a", "object": "o1"},
            {"scene": "s998002", "scan_dir": "/x/s998002", "capture": "T2", "sensor": "ip", "split": "TEST", "category": "a", "object": "o1"}]
    p = tmp_path / "s.tsv"
    pd.DataFrame(rows).to_csv(p, sep="\t", index=False)
    with pytest.raises(ValueError):
        VC.read_scans(p)


def test_builder_refuses_forbidden_scenes_empty_groups_and_unresolvable_knobs(tmp_path):
    rows = [{"scene": "s996100", "scan_dir": "/x/s996100", "capture": "T2", "sensor": "ip", "split": "DEV", "category": "a", "object": "o"}]
    p = tmp_path / "bad_scans.tsv"
    pd.DataFrame(rows).to_csv(p, sep="\t", index=False)
    with pytest.raises(PermissionError):
        VC.read_scans(p)
    p2, _ = _scans(tmp_path)
    scans = VC.read_scans(p2)
    knobs = {"stock": {}, **K.round2a_knobsets()}
    with pytest.raises(ValueError):
        VC.build(scans, {"set": "E", "groups": [{"name": "g", "splits": ["VAL"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B"], "knobs": ["stock"]}]}, knobs)
    with pytest.raises(ValueError):                                            # F6 at rung P has no meaning
        VC.build(scans, {"set": "E", "groups": [{"name": "g", "splits": ["DEV"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["P"], "knobs": ["ro-other"]}]}, knobs)
    with pytest.raises(ValueError):
        VC.build(scans, {"set": "E", "groups": [{"name": "g", "splits": ["DEV"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B"], "knobs": ["nope"]}]}, knobs)


def test_skip_inapplicable_drops_and_lists_the_refine_order_at_p_and_np(tmp_path):
    p, _ = _scans(tmp_path)
    scans = VC.read_scans(p)
    knobs = {"stock": {}, **K.round2a_knobsets()}
    g = {"name": "short", "splits": ["DEV"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B", "P", "NP"], "masks": "gt", "masks_src": "-", "knobs": ["stock", "hs0.5", "ro-other"], "budget": True}
    with pytest.raises(ValueError):
        VC.build(scans, {"set": "E", "groups": [g]}, knobs)
    cells, summ = VC.build(scans, {"set": "E", "groups": [{**g, "skip_inapplicable": True}]}, knobs)
    n = len({c.scene for c in cells})
    assert summ["groups"]["short"]["skipped_inapplicable"] == ["ro-other@P", "ro-other@NP"]
    assert len(cells) == n * 7                                                       # stock and hs0.5 at B, P, NP (6) + ro-other at B (1)
    assert not any(c.knob == "ro-other" and c.rung != "B" for c in cells)


def test_default_plans_follow_the_declaration():
    p2 = VC.default_plan("2a", "EASY")
    g = p2["groups"][0]
    assert g["captures"] == ["T2", "T6"] and g["rungs"] == ["B"] and g["masks"] == "gt" and g["budget"] is False and len(g["knobs"]) == 14
    p1 = VC.default_plan("1", "EASY")
    assert p1["groups"][0]["rungs"] == ["B", "P", "NP"] and p1["groups"][0]["budget"] is True and p1["groups"][0]["splits"] == ["DEV"]


# ------------------------------------------------------------------ collector
def _cell_json(scene="s998001", knob="stock", masks="gt", split="DEV", gate_used=True, has_run2=False, err=None, true=100.0, vstock=110.0, with_budget=True):
    comps = {"support": 0.0, "top": -1.0, "side": 2.0, "bottom_vis": 0.0, "hidden": 8.0, "neighbour": 0.0, "far": 1.0, "deep": 0.0, "shell": 3.0, "mesh_closing": 0.0, "hidden_model": -3.0, "residual": 0.0}
    tot = vstock - true
    comps["residual"] = tot - sum(v for k, v in comps.items() if k != "residual")
    bud = {"id": 1, "total_ml": tot, "gt_ml": true, "v_final_ml": vstock, "area_cm2": 80.0, "check_sum": 0.0, "path": "carve", **comps} if with_budget else None
    j = {"celltag": f"EASY_T2_ip_B_{masks}_{knob}", "set": "EASY", "scene": scene, "scan_dir": f"/x/{scene}", "capture": "T2", "sensor": "ip", "rung": "B", "masks": masks, "masks_src": "-", "knob": knob,
         "split": split, "budget_on": True, "commit": "abc", "entry": "meal", "harness": "voldial-1", "knobs": K.resolve({}, "gt", "B"), "knob_hash": K.knob_hash(K.resolve({}, "gt", "B")), "knob_stock": True,
         "gate": {"used": gate_used, "why": "ok", "sigma_mm": 2.0, "margin_mm": 2.0}, "has_run2": has_run2,
         "scene_info": {"frames": 32, "n_kept": 1, "refine": {"mode": "refine", "gain_all": 0.5}, "carve_info": {}, "gt_convexity": {"1": 0.9}}, "budget_scene": {"reg_mode": "icp"}, "seconds": 5.0,
         "rows": [{"item_id": 1, "name": "apple", "true_vol_ml": true, "n_gt": 1, "gt_ids": [1], "scored": True, "touch": 0.0, "v_stock": vstock, "v_final": vstock, "v_plane": 95.0, "v_env": 120.0,
                   "v_carve": vstock if gate_used else None, "x": {"height_med_mm": 30.0, "carve_raw_ml": 120.0}, "x2": {}, "budget": bud, "budget_carve": None}]}
    if err:
        return {k: j[k] for k in ("celltag", "set", "scene", "capture", "sensor", "rung", "masks", "knob", "split")} | {"error": err}
    return j


def _write_cells(root: Path, cells):
    for j in cells:
        f = root / j["celltag"] / f"{j['scene']}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(j))


def test_collector_flattens_budget_drops_test_and_lists_errors(tmp_path):
    _write_cells(tmp_path, [_cell_json("s998001"), _cell_json("s998002", split="TEST"), _cell_json("s998003", err="boom"), _cell_json("s998004", gate_used=False, has_run2=False)])
    scans = pd.DataFrame({"scene": ["s998001", "s998004"], "capture": ["T2"] * 2, "sensor": ["ip"] * 2, "object": ["o1", "o2"], "category": ["apple", "egg"], "split": ["DEV", "DEV"]})
    it, sc, rep = VL.collect_cells(tmp_path, scans)
    assert sorted(it["scene"]) == ["s998001", "s998004"]
    assert rep["test_rows_dropped"] == 1 and rep["n_error_cells"] == 1 and "EASY_T2_ip_B_gt_stock/s998003" in rep["errors"]
    r = it[it["scene"] == "s998001"].iloc[0]
    assert r["category"] == "apple" and r["object"] == "o1" and r["b_hidden"] == 8.0 and r["b_total_ml"] == pytest.approx(10.0) and r["b2_same"] == 1.0 and r["b2_hidden"] == 8.0
    assert r["gt_convexity"] == pytest.approx(0.9) and r["k_hidden_scale"] == 1.0 and r["k_refine_order"] == "masks_first"
    r4 = it[it["scene"] == "s998004"].iloc[0]
    assert r4["b2_same"] == 0.0 and np.isnan(r4["v_carve"])                   # gate off, no second run: no carve volume, no carve budget
    v = VL.verify(it)
    assert v["budget_closure_bad"] == 0 and v["budget_rows"] == 2 and v["budget_closure_max_abs_ml"] < 1e-9 and v["budget_vs_run_volume_bad"] == 0
    # with the frozen file TEST rows are kept
    fz = tmp_path / "frozen.json"
    fz.write_text(json.dumps({"frozen": True, "configs": [{"name": "stock", "capture": "T2", "knobs": {}}]}))
    it2, _, rep2 = VL.collect_cells(tmp_path, scans, allow_test=fz)
    assert "s998002" in set(it2["scene"]) and rep2["test_rows_dropped"] == 0


def test_collector_lists_error_groups_over_two_percent_and_takes_the_split_from_the_scans_table(tmp_path):
    ok = [_cell_json(f"s9981{i:02d}") for i in range(1, 49)]
    ok += [_cell_json("s998201", err="boom")]                                                   # 1 error of 49 cells = 2.04 %: over the limit
    _write_cells(tmp_path, ok)
    scans = pd.DataFrame({"scene": [c["scene"] for c in ok], "capture": ["T2"] * len(ok), "sensor": ["ip"] * len(ok), "object": [f"o{i}" for i in range(len(ok))], "category": ["apple"] * len(ok),
                          "split": ["DEV"] * len(ok)})
    it, _, rep = VL.collect_cells(tmp_path, scans)
    assert len(rep["error_groups"]) == 1 and rep["error_groups"][0]["error"] == 1 and rep["error_groups"][0]["error_fraction"] > 0.02
    _write_cells(tmp_path / "r2", ok[:49] + [_cell_json("s998202")])                           # 1 error of 50 = exactly 2 %: not over
    it2, _, rep2 = VL.collect_cells(tmp_path / "r2", None)
    assert rep2["error_groups"] == [] and rep2["group_cells"]
    # a cell labelled DEV whose scan is TEST in the scans table is a TEST row: dropped, counted, and the scans table is the authority
    scans2 = scans.copy()
    scans2.loc[scans2["scene"] == "s998101", "split"] = "TEST"
    it3, _, rep3 = VL.collect_cells(tmp_path, scans2)
    assert "s998101" not in set(it3["scene"]) and rep3["test_rows_dropped"] == 1 and rep3["split_mismatch_rows"] == 1
    assert (it3["split"] == it3["split_cell"]).all()                                           # (the remaining rows agree)
    assert it["gt_id"].notna().all() and (it["gt_id"] == 1).all()                              # the ground-truth owner of the item


def test_collector_refuses_forbidden_scenes_and_catches_a_broken_budget(tmp_path):
    j = _cell_json("s996001")
    _write_cells(tmp_path, [j, _cell_json("s998001")])
    it, _, rep = VL.collect_cells(tmp_path)
    assert rep["forbidden"] == ["EASY_T2_ip_B_gt_stock/s996001"] and list(it["scene"]) == ["s998001"]
    bad = _cell_json("s998005")
    bad["rows"][0]["budget"]["top"] += 0.5                                      # components no longer sum to the signed error
    root2 = tmp_path / "r2"
    _write_cells(root2, [bad])
    it2, _, _ = VL.collect_cells(root2)
    assert VL.verify(it2)["budget_closure_bad"] == 1
    wrong = _cell_json("s998006")
    wrong["rows"][0]["budget"]["v_final_ml"] += 5.0                              # a budget row that carries another item's volume
    root3 = tmp_path / "r3"
    _write_cells(root3, [wrong])
    it3, _, _ = VL.collect_cells(root3)
    assert VL.verify(it3)["budget_vs_run_volume_bad"] == 1


def test_mark_writes_done_and_incomplete(tmp_path):
    _write_cells(tmp_path, [_cell_json("s998001"), _cell_json("s998003", err="boom")])
    cells = tmp_path / "cells.tsv"
    c1 = C.Cell("EASY_T2_ip_B_gt_stock", "EASY", "/x/s998001", "T2", "ip", "B", "gt", "-", "stock", True, "DEV")
    c2 = C.Cell("EASY_T2_ip_B_gt_stock", "EASY", "/x/s998003", "T2", "ip", "B", "gt", "-", "stock", True, "DEV")
    c3 = C.Cell("EASY_T2_ip_B_gt_stock", "EASY", "/x/s998009", "T2", "ip", "B", "gt", "-", "stock", True, "DEV")
    C.write_cells(cells, [c1, c2])
    assert VL.mark(tmp_path, cells, "r1")["missing"] == [] and (tmp_path / "DONE_r1").exists()
    C.write_cells(cells, [c1, c2, c3])
    st = VL.mark(tmp_path, cells, "r1")
    assert st["missing"] == ["EASY_T2_ip_B_gt_stock/s998009"] and (tmp_path / "INCOMPLETE_r1").exists() and not (tmp_path / "DONE_r1").exists()


# ------------------------------------------------------------------ identity gate
def _published_and_items(shift=0.0):
    pub = pd.DataFrame({"celltag": ["D_T0_ip"] * 2, "scene": ["s901000"] * 2, "item_id": [1, 2], "capture": ["T0"] * 2, "sensor": ["ip"] * 2, "geom_vol_ml": [10.0, 20.0], "dual_v_carve": [11.0, 20.0],
                        "dual_v_plane": [9.0, 19.0], "dual_path_plane": [1, 0], "true_vol_ml": [10.5, 19.5], "refine_mode": ["refine", "refine"]})
    it = pd.DataFrame({"set": ["D"] * 2, "scene": ["s901000"] * 2, "item_id": [1, 2], "capture": ["T0"] * 2, "sensor": ["ip"] * 2, "rung": ["B"] * 2, "masks": ["gt"] * 2, "knob": ["stock"] * 2,
                       "v_stock": [10.0 + shift, 20.0], "v_carve": [11.0, 20.0], "v_plane": [9.0, 19.0], "gate_used": [False, True], "true_vol_ml": [10.5, 19.5], "refine_mode": ["refine", "refine"]})
    return pub, it


def test_identity_gate_szp_pass_drift_and_stop():
    pub, it = _published_and_items()
    assert VI.gate_szp(it, pub)["status"] == "PASS"
    pub2, it2 = _published_and_items(shift=5e-3)                                 # 0.05 % of 10 mL: drift
    assert VI.gate_szp(it2, pub2)["status"] == "PASS_DRIFT"
    pub3, it3 = _published_and_items(shift=1.0)
    assert VI.gate_szp(it3, pub3)["status"] == "STOP"
    pub4, it4 = _published_and_items()
    extra = pub4.iloc[:1].assign(scene="s901099")
    assert VI.gate_szp(it4, pd.concat([pub4, extra]))["status"] == "PASS"         # only the published rows of the SCENES the harness ran are compared ...
    assert VI.gate_szp(it4.iloc[:1], pub4)["status"] == "STOP"                    # ... but a published item of a run scene that is missing is a STOP
    it5 = it4.copy()
    it5.loc[1, "scene"] = "s901001"
    assert VI.gate_szp(it5, pub4)["status"] == "STOP"
    it6 = it4.copy()
    it6["gate_used"] = [True, True]                                               # gate path differs from the published one
    assert VI.gate_szp(it6, pub4)["status"] == "STOP"


def test_identity_gate_checks_duplicate_cells_for_reproducibility():
    pub, it = _published_and_items()
    twice = pd.concat([it, it])
    r = VI.gate_szp(twice, pub)
    assert r["status"] == "PASS" and r["duplicate_rows"] == 4 and r["duplicate_max_abs_ml"] == 0.0 and r["items_compared"] == 2
    other = it.copy()
    other["v_stock"] = other["v_stock"] + 1e-3                                      # the same cell, run twice, gave different volumes: not reproducible
    r2 = VI.gate_szp(pd.concat([it, other]), pub)
    assert r2["duplicate_max_abs_ml"] == pytest.approx(1e-3) and r2["status"] == "STOP"


def test_identity_gate_frozen_matches_by_scene_and_pipeline_item_id():
    pub = pd.DataFrame({"arm": ["BASE", "BASE", "CAP", "FROZEN1"], "scene": ["s901000"] * 4, "row_item": [1, 2, 1, 1], "found": [1, 1, 1, 1], "V_hat": [10.0, 20.0, 11.0, 99.0]})
    it = pd.DataFrame({"scene": ["s901000"] * 3, "item_id": [1, 2, 1], "capture": ["T0", "T0", "T2"], "rung": ["B"] * 3, "masks": ["samdir"] * 3, "knob": ["stock"] * 3, "v_stock": [10.0, 20.0, 11.0]})
    r = VI.gate_frozen(it, pub)
    assert r["status"] == "PASS" and r["items_compared"] == 3 and r["items_published"] == 3                   # FROZEN1 is not an arm of this gate
    it2 = it.copy()
    it2.loc[2, "v_stock"] = 11.5
    assert VI.gate_frozen(it2, pub)["status"] == "STOP"
    assert VI.gate_frozen(it.iloc[:2], pub)["items_published"] == 2                                          # only the capture present in the harness rows is compared


def test_identity_gate_replay_against_published_run_files(tmp_path):
    (tmp_path / "pub").mkdir()
    (tmp_path / "pub" / "s901000.json").write_text(json.dumps({"items": [{"id": 1, "volume_ml": 10.0}, {"id": 2, "volume_ml": 20.0, "volume_pipeline_ml": 21.0}]}))
    it = pd.DataFrame({"scene": ["s901000"] * 2, "item_id": [1, 2], "rung": ["B"] * 2, "masks": ["sam"] * 2, "knob": ["stock"] * 2, "v_stock": [10.0, 21.0]})
    r = VI.gate_replay(it, tmp_path / "pub")
    assert r["status"] == "PASS" and r["items_compared"] == 2                       # volume_pipeline_ml wins where a correction replaced volume_ml
    assert VI.gate_replay(it.iloc[:1], tmp_path / "pub")["status"] == "STOP"          # a published item the harness lacks
    assert VI.gate_replay(it.assign(scene="s901001"), tmp_path / "pub")["status"] == "STOP"       # no published file for the scene
    it2 = it.copy()
    it2.loc[0, "v_stock"] = 10.5
    assert VI.gate_replay(it2, tmp_path / "pub")["status"] == "STOP"


def test_directions_checks_the_exact_hidden_scale_prediction():
    key = {"set": "D", "capture": "T2", "sensor": "ip", "scene": "s901000", "rung": "B", "masks": "gt"}
    base = pd.DataFrame([{**key, "item_id": i, "knob": "stock", "v_stock": 100.0 + i, "true_vol_ml": 100.0, "gate_used": True, "b_hidden_model": -(5.0 + i), "b_carve_raw_ml": 120.0, "k_hidden_scale": 1.0,
                          "k_margin_k": 1.0, "k_vote_frac": 0.05, "k_refine_order": "masks_first"} for i in range(1, 4)])
    hs = base.copy()
    hs["knob"], hs["k_hidden_scale"] = "hs1.5", 1.5
    hs["v_stock"] = base["v_stock"] + 0.5 * base["b_hidden_model"]
    out = VI.directions(pd.concat([base, hs]))
    assert out["hs1.5"]["hidden_exact_max_abs_ml"] < 1e-12 and out["hs1.5"]["frac_down"] == 1.0 and "down" in out["hs1.5"]["expected"]["volume"]


# ------------------------------------------------------------------ the scans table from lists and metadata
def test_scans_table_from_lists_and_a_metadata_table(tmp_path):
    (tmp_path / "T2_ip.txt").write_text("EASY\t/x/T2/s998001\nEASY\t/x/T2/s998002\n")
    (tmp_path / "T6_v3b.txt").write_text("/x/T6/v3b/s998001\n")
    meta = tmp_path / "meta.tsv"
    meta.write_text("scene_id\tasset\tfamily\trole\ns998001\tapple_1\tapple\tdevelopment\ns998002\tegg_1\tegg\ttest\n")
    out = tmp_path / "scans.tsv"
    ST.main(["--lists", f"T2:ip={tmp_path / 'T2_ip.txt'},T6:v3b={tmp_path / 'T6_v3b.txt'}", "--meta", str(meta), "--out", str(out)])
    d = pd.read_csv(out, sep="\t")
    assert list(d.columns) == ["scene", "scan_dir", "capture", "sensor", "split", "category", "object"] and len(d) == 3
    assert set(d[d["scene"] == "s998002"]["split"]) == {"TEST"} and set(d[d["scene"] == "s998001"]["split"]) == {"DEV"}
    assert len(VC.read_scans(out)) == 3                                          # the builder reads what this tool writes
    # json metadata, {scene: fields}
    mj = tmp_path / "meta.json"
    mj.write_text(json.dumps({"s998001": {"object": "apple_1", "category": "apple", "split": "DEV"}, "s998002": {"object": "egg_1", "category": "egg", "split": "TEST"}}))
    assert len(ST.build({("T2", "ip"): ST.read_list(tmp_path / "T2_ip.txt")}, ST.read_meta(mj))) == 2


def test_scans_table_refuses_guesses(tmp_path):
    lst = {("T2", "ip"): ["/x/s998001", "/x/s998002"]}
    ok = {"s998001": {"object": "a", "category": "c", "split": "dev"}, "s998002": {"object": "b", "category": "c", "split": "dev"}}
    assert len(ST.build(lst, ok)) == 2
    with pytest.raises(ValueError):                                              # a scene without metadata
        ST.build(lst, {"s998001": ok["s998001"]})
    with pytest.raises(ValueError):                                              # an unknown split value
        ST.build(lst, {**ok, "s998002": {"object": "b", "category": "c", "split": "holdout"}})
    with pytest.raises(ValueError):                                              # no split anywhere
        ST.build(lst, {**ok, "s998002": {"object": "b", "category": "c", "split": None}})
    with pytest.raises(ValueError):                                              # one object on both sides
        ST.build(lst, {"s998001": {"object": "a", "category": "c", "split": "dev"}, "s998002": {"object": "a", "category": "c", "split": "test"}})
    with pytest.raises(ValueError):                                              # a missing category
        ST.build(lst, {**ok, "s998002": {"object": "b", "category": None, "split": "dev"}})


def test_builder_group_filter(tmp_path):
    p, _ = _scans(tmp_path)
    scans = VC.read_scans(p)
    plan = VC.default_plan("1", "EASY", sam_dump="/dump")
    knobs = {"stock": {}}
    cells, summ = VC.build(scans, {**plan, "groups": [g for g in plan["groups"] if g["name"].startswith("r1_sam")]}, knobs)
    assert set(summ["groups"]) == {"r1_sam_T0", "r1_sam_T2", "r1_sam_T6"} and {c.masks for c in cells} == {"sam"}
    cells2, summ2 = VC.build(scans, {**plan, "groups": [g for g in plan["groups"] if g["name"] == "r1_sam_T2"]}, knobs)
    assert set(summ2["groups"]) == {"r1_sam_T2"} and {c.capture for c in cells2} == {"T2"} and all(c.masks_src == "/dump/T2" for c in cells2)


def test_repro_of_the_same_cells_run_twice_needs_exact_agreement(tmp_path):
    a = pd.DataFrame({"celltag": "EASY_T2_ip_B_gt_stock", "scene": ["s998000", "s998000", "s998001"], "item_id": [1, 2, 1], "knob": "stock", "v_stock": [10.0, 20.0, 30.0], "v_carve": [10.5, np.nan, 31.0],
                      "v_plane": [9.5, 19.0, 29.0], "v_env": [10.0, 20.0, 30.0], "v_final": [10.0, 20.0, 30.0], "b_total_ml": [0.1, 0.2, np.nan]})
    assert VI.repro(a, a.copy())["status"] == "PASS" and VI.repro(a, a.copy())["n_matched"] == 3
    b = a.copy()
    b.loc[1, "v_stock"] += 5e-7
    assert VI.repro(a, b)["status"] == "PASS"                                                 # inside the 1e-6 mL tolerance
    b.loc[1, "v_stock"] += 1e-3
    r = VI.repro(a, b)
    assert r["status"] == "STOP" and r["columns"]["v_stock"]["max_abs"] > 1e-6                # a drift is not accepted for the same code on the same scan
    assert VI.repro(a, a.iloc[:2])["status"] == "STOP" and VI.repro(a, a.iloc[:2])["n_missing"] == 1
    c = a.copy()
    c.loc[0, "v_carve"] = np.nan
    assert VI.repro(a, c)["status"] == "STOP"                                                 # a value that exists on one side only
    with pytest.raises(ValueError):
        VI.repro(pd.concat([a, a]), a)
    pa, pb = tmp_path / "a.csv", tmp_path / "b.csv"
    a.to_csv(pa, index=False)
    a.to_csv(pb, index=False)
    with pytest.raises(SystemExit) as e:
        VI.main(["repro", "--a", str(pa), "--b", str(pb), "--out", str(tmp_path / "o.json")])
    assert e.value.code == 0 and json.loads((tmp_path / "o.json").read_text())["status"] == "PASS"
