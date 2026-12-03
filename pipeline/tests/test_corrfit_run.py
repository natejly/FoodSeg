"""corrfit stage 1: row builder, rung / tag / recipe rules, manifest + SPLIT loaders, claim, collector (mock run_meal result, no scan data needed)."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from eval import corrfit_collect as CC
from eval import corrfit_run as C

CKPT = Path(__file__).resolve().parents[2] / "results/plated_volume/frozen/stack_sam_v2.pkl"


def mock_result():
    items = [{"id": 1, "name": "gyoza", "kind": "pieces", "volume_ml": 20.0, "footprint_cm2": 30.0, "height_mm": 15.0, "height_max_mm": 20.0},
             {"id": 2, "name": "chicken nugget", "kind": "pile", "volume_ml": 50.0, "footprint_cm2": 40.0, "height_mm": 20.0, "height_max_mm": 25.0},
             {"id": 3, "name": "orphan", "kind": "single", "volume_ml": 2.0}]
    gm = {"container": "plate", "scored_total_ml": 90.0, "unmatched": [5],
          "gt_items": [{"id": 1, "scored": True}, {"id": 2, "scored": True}, {"id": 5, "scored": True}],
          "items": {"1": {"n_gt": 1, "gt_ids": [1], "target_ml": 18.56, "gt_names": ["gyoza"], "asset": "mA", "touch": 0.0},
                    "2": {"n_gt": 1, "gt_ids": [2], "target_ml": 25.628, "gt_names": ["chicken nugget"], "asset": "mB", "touch": 0.1},
                    "3": {"n_gt": 0, "gt_ids": [], "target_ml": 0.0, "gt_names": [], "asset": "", "touch": 0.0}}}
    return {"items": items, "extras": {"1": {"contact_frac": 0.2, "n_nbr": 1.0}}, "gt_match": gm, "support": {"carve": {"used": 1}}, "seconds": 1.0, "pipeline_version": "x", "frames": 24}


META = {"split": "test", "recipe": "v1", "dish": "plate", "mesh_of": {1: "metafood3d_Gyoza_new_gyoza_4", 2: "metafood3d_Chicken_Nugget_nugget_1"}}
SPLIT = {"metafood3d_Gyoza_new_gyoza_4": {"category": "Gyoza", "family": "Gyoza", "shape_kind": "flat", "split": "train"},
         "metafood3d_Chicken_Nugget_nugget_1": {"category": "Chicken_Nugget", "family": "Chicken_Nugget", "shape_kind": "piece", "split": "test"}}


def test_rung_tag_recipe():
    assert [C.rung_of(p, d) for p in ("pipeline", "gt") for d in ("pipeline", "clean")] == ["B", "N", "P", "NP"]
    assert C.tag_of("gt", "clean", "adopted") == "pgt_dclean_adopted"
    assert C.recipe_of("s930000") == "v1" and C.recipe_of("s910003") == "v1"
    assert all(C.recipe_of(f"s{p}0001") == "v2" for p in (95, 96, 97))
    assert C.recipe_of("s930000", {"recipe": "v9"}) == "v9"


def test_rows_and_scene_row():
    rows, s = C.build_rows(mock_result(), "s930000", META, SPLIT)
    assert len(rows) == 3
    r1, r2, r3 = rows
    assert r1["true_vol_ml"] == pytest.approx(18.56) and r1["geom_vol_ml"] == 20.0
    assert r1["y"] == pytest.approx(math.log(18.56 / 20.0))
    assert (r1["category"], r1["shape_kind"], r1["mesh_split"], r1["dish"], r1["recipe"], r1["split"]) == ("Gyoza", "flat", "train", "plate", "v1", "test")
    assert r2["gt_ids"] == [2] and r2["gt_names"] == ["chicken nugget"]
    assert math.isnan(r3["y"]) and not r3["scored"] and r3["n_gt"] == 0
    assert list(r1["f"]) == list(C.F_COLS) and len(r1["f"]) == 119
    assert r1["f"]["x_contact_frac"] == 0.2 and r2["f"]["x_contact_frac"] is None      # extras only for item 1 in the mock
    assert r1["f"]["kind_pieces"] == 1.0 and r1["f"]["log_v_pipe"] == pytest.approx(math.log(20.0))
    assert r1["gate"] and r1["n_kept"] == 3
    assert s["n_unmatched"] == 1 and s["unmatched_gt_ids"] == [5] and s["n_scored_rows"] == 2 and s["n_orphans"] == 1
    assert s["geom_total_ml"] == pytest.approx(72.0) and s["gt_total_ml"] == 90.0


def test_y_clip():
    res = mock_result()
    res["gt_match"]["items"]["1"]["target_ml"] = 20.0 * math.exp(-5)
    res["gt_match"]["items"]["1"]["target_ml"] = max(res["gt_match"]["items"]["1"]["target_ml"], 1.0)    # 1 mL floor -> still scored only if > 1
    res["gt_match"]["items"]["2"]["target_ml"] = 50.0 * math.exp(5)
    rows, _ = C.build_rows(res, "s930000", META, SPLIT)
    assert rows[1]["y"] == C.CLIP and rows[1]["y_unclipped"] == pytest.approx(5.0)


def test_loaders(tmp_path):
    m = tmp_path / "m.jsonl"
    m.write_text("\n".join(json.dumps(x) for x in [{"scene": "s910000", "status": "rejected"}, {"scene": "s910000", "status": "accepted", "split": "train"}, {"scene": "s910001", "status": "fail"}]))
    assert list(C.load_manifest(m)) == ["s910000"]
    sj = tmp_path / "s.json"
    sj.write_text(json.dumps({"families": [["Chicken_Nugget", "Chicken_breast"]], "meshes": [{"id": "a", "category": "Chicken_breast", "shape_kind": "flat", "split": "val"}]}))
    assert C.load_split(sj)["a"] == {"category": "Chicken_breast", "family": "Chicken_Nugget", "shape_kind": "flat", "split": "val"}


def test_claim_and_missing_masks(tmp_path):
    assert C.claim(tmp_path, "t", "s1") and not C.claim(tmp_path, "t", "s1")
    res = C.run_scene("s930000", tmp_path, {"s930000": {"split": "test", "container": {"kind": "plate"}, "items": []}}, SPLIT, tmp_path / "none")
    assert "error" in res and "no GT masks" in res["error"]
    assert C.done(tmp_path, "ppipeline_dpipeline_adopted", "s930000")
    assert not C.done(tmp_path, "ppipeline_dpipeline_adopted", "s930000", retry_errors=True)


def test_collect_tolerates_missing_and_errors(tmp_path):
    tag = "ppipeline_dpipeline_adopted"
    (tmp_path / tag).mkdir()
    rows, s = C.build_rows(mock_result(), "s930000", META, SPLIT)
    (tmp_path / tag / "s930000.json").write_text(json.dumps({"scene": "s930000", "scene_row": s, "rows": rows}))
    (tmp_path / tag / "s930001.json").write_text(json.dumps({"scene": "s930001", "error": "boom", "scene_row": {"scene": "s930001"}}))
    it, sc, xd, rep = CC.collect(tmp_path, None, ["s930000", "s930001", "s930002"], extra=True)
    assert list(it.columns[:11]) == ["scene", "split", "recipe", "item_id", "name", "category", "kind", "dish", "true_vol_ml", "geom_vol_ml", "y"]
    assert [c for c in it.columns if c.startswith("f_")] == [f"f_{c}" for c in C.F_COLS]
    assert len(it) == 3 and it["kind"].tolist()[:2] == ["flat", "piece"] and rep["missing"] == ["s930002"] and rep["n_error"] == 1 and rep["n_scored"] == 2
    assert set(sc["status"]) == {"ok", "error"} and "x_v_pipe" in xd.columns and len(xd) == 3


@pytest.mark.skipif(not CKPT.exists(), reason="frozen checkpoint not present")
def test_cols_match_frozen_stack():
    pytest.importorskip("sklearn")
    from synth_learn import rm_features as F
    from synth_learn import rm_model as M
    models, meta = M.load_ckpt(str(CKPT))
    assert tuple(models["item"].cols) == C.F_COLS
    assert meta["pipeline_version"] == F.PLATED_STACK_V2_FP
    assert F.pipeline_fingerprint() == F.PLATED_STACK_V2_FP or F.pipeline_fingerprint() in F.FINGERPRINT_ALIASES.get(F.PLATED_STACK_V2_FP, {}), "foodscan fingerprint no longer valid"
