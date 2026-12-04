"""Family M (eval.famm_run, eval.famm_table; docs/FAMILY_M.md): the supplied-mask entry point is called with the automatic arm's own masks and nothing else differs; the run comparison, the cell
bookkeeping, the decision counts and the statistics glue.  CPU, no GPU, no scan data: `foodscan.run_meal` (open3d) is replaced by a recorder, `foodscan.main.run` is the real one.

The end-to-end check on real pipeline code (pose refinement switched off in both orders, 21 DEV scenes' worth of inputs) is `python -m eval.famm_run check` (docs/FAMILY_M.md); here the same claim is tested at
the call level: the two entry points reach `run_meal.run` with identical keyword arguments except the segmentation ones, and the masks exist before the pose refinement only in the M order."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from eval import famm_run as FM
from eval import famm_table as FT
from eval import frozen_run as FR

LIVE_ONLY = {"segment", "vlm_names", "require_names", "seg_mode", "linker", "plated_gate"}     # the live path's own arguments (SAM 3 + namer); M gives masks instead


# ------------------------------------------------------------------------------------------------------------------------------ a recorder in place of foodscan.run_meal
class FakeRunMeal(types.ModuleType):
    """run_meal.run recorder.  With segment=True it writes the masks (as SAM 3 would); the volume it returns is 5 % higher when the masks already existed before the pose refinement (the M order)."""

    def __init__(self):
        super().__init__("foodscan.run_meal")
        self.calls: list[dict] = []

    def run(self, scan_dir, *a, **kw):
        md = Path(kw["masks_dir"]) if kw.get("masks_dir") is not None else None
        existed = bool(md is not None and (md / "instances.json").exists())
        digest = FM.tree_digest(md) if existed else None
        if kw.get("segment"):
            md.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.full((4, 6), 1, np.uint8)).save(md / "000000.png")
            (md / "instances.json").write_text(json.dumps({"1": {"name": "kiwi", "kind": "food"}, "2": {"name": "sweet potato", "kind": "food"}}))
            (md / "concepts.json").write_text(json.dumps({"link": {"linker": "covote"}}))
        names = list(kw.get("names") or [])
        if kw.get("vlm_names") and not names:                                                    # run_meal asks the namer (patched to the stored names by frozen_run.patched_shipped)
            from foodscan import naming
            names = [i["name"] for i in naming.name_scan([], vote=True)]
        self.calls.append({"kw": dict(kw), "masks_existed_at_call": existed, "masks_digest_at_call": digest})
        np.savez_compressed(Path(scan_dir) / "lift.npz", lift_label=np.array([0, 1, 2], np.int32), xyz=np.zeros((3, 3)))
        k = 1.05 if existed else 1.0
        items = [{"id": 1, "name": "kiwi", "volume_ml": 100.0 * k, "volume_envelope_ml": 110.0, "footprint_cm2": 10.0, "height_mm": 20.0, "mass_g": 100.0, "kcal": 60.0, "kind": "single"},
                 {"id": 2, "name": "sweet potato", "volume_ml": 250.0 * k, "volume_envelope_ml": 260.0, "footprint_cm2": 30.0, "height_mm": 40.0, "mass_g": 270.0, "kcal": 230.0, "kind": "single"}]
        refine = {"mode": "refine" if existed else "refused", "gain_all": 0.27, "gain_obj": 0.31}
        return {"status": "ok", "items": items, "pose_source": "arkit", "dropped_items": [], "prompt_names": names,
                "support": {"pose_correct": {"mode": "off", "refine": refine}, "mask_evidence": {"support_local": existed} if existed else {"support_local": False, "skipped": "no masks"}, "carve": {"used": True}}}


@pytest.fixture
def fake(monkeypatch):
    fm = FakeRunMeal()
    import foodscan
    import foodscan.main as M
    monkeypatch.setitem(sys.modules, "foodscan.run_meal", fm)
    monkeypatch.setattr(foodscan, "run_meal", fm, raising=False)
    monkeypatch.setattr(M, "render_overlay", lambda *a, **k: None)                                 # cv2
    return fm


def make_scan(tmp_path: Path, name: str = "s1") -> Path:
    sd = tmp_path / "scans" / name
    (sd / "rgb").mkdir(parents=True)
    Image.fromarray(np.zeros((4, 6, 3), np.uint8)).save(sd / "rgb" / "000000.jpg")
    (sd / "frames.jsonl").write_text(json.dumps({"index": 0}) + "\n")
    (sd / "meta.json").write_text(json.dumps({"scanMode": "plated"}))
    return sd


def make_auto_root(tmp_path: Path, sd: Path, arm: str = "BASE", cap: str = "T0") -> Path:
    root = tmp_path / "auto"
    (root / "names8b" / cap).mkdir(parents=True)
    (root / "names8b" / cap / f"{sd.name}.json").write_text(json.dumps({"names": ["kiwi", "sweet potato"], "items": [{"name": "kiwi"}, {"name": "sweet potato"}]}))
    (root / "lists").mkdir()
    (root / "lists" / f"{cap}.txt").write_text(f"segbench\t{sd}\n")
    return root


# ------------------------------------------------------------------------------------------------------------------------------ tests
def test_m_entry_point_differs_from_the_automatic_call_only_in_the_masks_arguments(fake, tmp_path):
    sd = make_scan(tmp_path)
    auto_root = make_auto_root(tmp_path, sd)
    res_a = FR.run_shipped("BASE", "T0", "segbench", sd, auto_root, "arkit")
    saved = FM.masks_path(auto_root, "BASE", "segbench", sd.name)
    assert (saved / "instances.json").exists() and (saved / "000000.png").exists()               # the runner kept the masks it used
    m_root = tmp_path / "m"
    (m_root / "lists").mkdir(parents=True)
    auto, msrc, why = FM.load_auto(auto_root, "BASE", "segbench", sd)
    assert why is None and msrc == saved
    res_m = FM.run_shipped_m("BASE", "T0", "segbench", sd, m_root, auto_root, "arkit", auto, msrc)
    ca, cm = fake.calls
    # the keyword arguments of run_meal.run: identical except the live path's own (SAM 3, namer, gate) and the masks / names that M supplies
    strip = lambda kw, extra: {k: v for k, v in kw.items() if k not in LIVE_ONLY | {"masks_dir", "names"} | extra}      # noqa: E731
    assert strip(ca["kw"], set()) == strip(cm["kw"], set()) and ca["kw"]["pose_refine"] is True and ca["kw"]["merge"] == "none" and ca["kw"]["learned_correction"] is None
    assert ca["kw"]["segment"] is True and ca["kw"]["vlm_names"] is True and "segment" not in cm["kw"] and "vlm_names" not in cm["kw"]        # no SAM 3, no namer in M
    # the stage order: the masks do not exist before the refinement in the automatic order, and are exactly the saved ones in M
    assert ca["masks_existed_at_call"] is False and cm["masks_existed_at_call"] is True and cm["masks_digest_at_call"] == FM.tree_digest(saved) == res_m["masks_sha256"]
    # same item ids and names, same prompts, same pricing fields; only the numbers the poses move differ (here: volume), plus the refinement bookkeeping
    d = FM.compare_runs(json.loads(json.dumps(res_a, default=str)), json.loads(json.dumps(res_m, default=str)))
    assert d["identity"] == [] and any("volume" in p for p in d["downstream"]) and any("pose_correct.refine.mode" in p for p in d["refinement"])
    assert all(p in {"seconds", "family", "masks_first", "masks_source", "masks_sha256", "auto_run"} or p.startswith("timings_s.") for p in d["meta"])
    assert res_m["family"] == "M" and res_m["masks_first"] is True and res_m["prompt_names"] == res_a["prompt_names"] == ["kiwi", "sweet potato"]
    assert [i["name"] for i in res_m["items"]] == [i["name"] for i in res_a["items"]] and [i["id"] for i in res_m["items"]] == [1, 2]
    assert (m_root / "runs" / "BASE" / "segbench" / f"{sd.name}.lift.npz").exists()
    # the saved masks of the automatic run were not touched
    assert FM.tree_digest(saved) == res_m["masks_sha256"]


def test_compare_runs_classes():
    a = {"status": "ok", "seconds": 1.0, "items": [{"id": 1, "name": "kiwi", "kind": "single", "volume_ml": 10.0, "kcal": 5.0, "nutrition_provenance": {"kind": "table"}}],
         "support": {"pose_correct": {"refine": {"mode": "refused"}}, "mask_evidence": {"skipped": "no masks"}, "carve": {"used": True}}, "prompt_names": ["kiwi"]}
    b = json.loads(json.dumps(a))
    b["seconds"], b["family"] = 2.0, "M"
    b["items"][0]["volume_ml"], b["items"][0]["kcal"] = 11.0, 5.5
    b["support"]["pose_correct"]["refine"]["mode"] = "refine"
    b["support"]["mask_evidence"] = {"support_local": True}
    d = FM.compare_runs(a, b)
    assert d["identity"] == [] and set(d["meta"]) == {"seconds", "family"} and d["downstream"] == ["items[0].kcal", "items[0].volume_ml"]
    assert d["refinement"] == ["support.mask_evidence.skipped", "support.mask_evidence.support_local", "support.pose_correct.refine.mode"]
    b["items"][0]["name"] = "mango"
    b["items"].append({"id": 2, "name": "x"})
    c = FM.compare_runs(a, b)
    assert "items[0].name" in c["identity"] and "items[1].id" in c["identity"]
    assert FM.compare_runs(a, json.loads(json.dumps(a))) == {"meta": [], "refinement": [], "identity": [], "downstream": []}
    nan = {"x": float("nan")}
    assert FM.diff_paths(nan, {"x": float("nan")}) == []


def test_frozen_arms_rerun_a1_on_the_new_lift_with_the_saved_name_set(fake, tmp_path, monkeypatch):
    sd = make_scan(tmp_path, "s2")
    auto_root = tmp_path / "auto"
    auto = {"items": [{"id": 1, "name": "kiwi"}], "status": "ok", "arm": "FROZEN1", "name_list": ["kiwi", "sweet potato"], "name_counts": {"kiwi": 1, "sweet potato": 1}, "prompt_names": ["kiwi", "sweet potato"],
            "a5_instance_names": {"1": "kiwi"}, "chain": "frozen", "names_source": "A5", "p8": {"topk": "count"}}
    (auto_root / "runs" / "FROZEN1" / "segbench").mkdir(parents=True)
    (auto_root / "runs" / "FROZEN1" / "segbench" / "s2.json").write_text(json.dumps(auto))
    msrc = FM.masks_path(auto_root, "FROZEN1", "segbench", "s2")
    msrc.mkdir()
    Image.fromarray(np.full((4, 6), 1, np.uint8)).save(msrc / "000000.png")
    (msrc / "instances.json").write_text(json.dumps({"1": {"name": "kiwi"}, "2": {"name": "sweet potato"}}))
    seen = {}
    monkeypatch.setattr(FR, "build_p8_dump", lambda a, b, out, names, counts, cfg=None: seen.update(dumps=(a, b), names=names, counts=counts) or Path(out).write_bytes(b"x"))
    from eval import frozen_a1 as A1
    monkeypatch.setattr(A1, "assign_names", lambda sd_, dump, items, lift, names, counts, cache, cfg=None: seen.update(a1=(Path(dump).name, [i["id"] for i in items], Path(lift).name, names, counts, Path(cache))) or ({1: [("kiwi", 1.0)], 2: [("mango", 1.0)]}, {"note": "stub"}))
    monkeypatch.setattr(FR, "_reprice", lambda res, raw, assign: seen.update(assign=assign) or [it.update(name=assign[it["id"]][0][0], name_source="A1") for it in res["items"]])
    m_root = tmp_path / "m"
    res = FM.run_frozen_m("FROZEN1", "T2", "segbench", sd, m_root, auto_root, "arkit", auto, msrc)
    assert seen["names"] == ["kiwi", "sweet potato"] and seen["counts"] == {"kiwi": 1, "sweet potato": 1}                      # the saved set and counts, nothing asked of A5
    assert seen["dumps"] == (auto_root / "dump" / "T2" / "s2.npz", auto_root / "dumpb" / "T2" / "s2.npz")                       # the primary's dumps, read only
    dump_name, ids, lift_name, names, counts, cache = seen["a1"]
    assert dump_name == "dump_p8.npz" and ids == [1, 2] and lift_name == "lift.npz" and counts == [1, 1] and cache == m_root / "cache" / "T2" / "s2.npz"    # own cache copy, never AUTO's
    assert res["a1_assign"] == {"1": [("kiwi", 1.0)], "2": [("mango", 1.0)]} and [i["name"] for i in res["items"]] == ["kiwi", "mango"]
    assert res["name_list"] == ["kiwi", "sweet potato"] and res["family"] == "M" and fake.calls[0]["masks_existed_at_call"] is True and "segment" not in fake.calls[0]["kw"]


def test_a_cell_without_masks_is_an_error_row_not_a_silent_skip(fake, tmp_path):
    sd = make_scan(tmp_path)
    auto_root = make_auto_root(tmp_path, sd)
    (auto_root / "runs" / "BASE" / "segbench").mkdir(parents=True)
    (auto_root / "runs" / "BASE" / "segbench" / f"{sd.name}.json").write_text(json.dumps({"status": "ok", "items": [{"id": 1, "name": "kiwi"}]}))
    m_root = tmp_path / "m"
    (m_root / "lists").mkdir(parents=True)
    (m_root / "lists" / "T0.txt").write_text(f"segbench\t{sd}\n")
    with pytest.raises(RuntimeError, match="no saved masks"):
        FM.run_arm_m("BASE", "T0", "segbench", sd, m_root, auto_root, "arkit")
    n = FM.stage_run(m_root, auto_root, ["BASE"], None, "arkit", 0, 1)
    assert n["error"] == 1 and "no saved masks" in json.loads((m_root / "runs" / "BASE" / "segbench" / f"{sd.name}.json").read_text())["error"]
    assert FM.stage_run(m_root, auto_root, ["BASE"], None, "arkit", 0, 1)["done_before"] == 1                                     # resumable, an error row stays (frozen_run rule)
    # an automatic run that itself failed (naming) is carried over as the same failure, never invented
    (auto_root / "runs" / "BASE" / "segbench" / f"{sd.name}.json").write_text(json.dumps({"status": "naming_failed", "items": []}))
    res = FM.run_arm_m("BASE", "T0", "segbench", sd, m_root, auto_root, "arkit")
    assert res["status"] == "naming_failed" and res["masks_first"] is False


def test_roots_are_checked(tmp_path):
    with pytest.raises(SystemExit):
        FM.check_roots(tmp_path / "a", tmp_path / "a")
    with pytest.raises(SystemExit):
        FM.check_roots(tmp_path / "a", tmp_path / "a" / "m")
    with pytest.raises(SystemExit):
        FM.check_roots(tmp_path / "a", tmp_path / "frozen" / "confirm" / "famm")
    FM.check_roots(tmp_path / "a", tmp_path / "famm" / "dev_m")
    with pytest.raises(SystemExit):
        FM.stage_run(tmp_path / "x", tmp_path / "x", ["BASE"], None, "arkit", 0, 1)
    with pytest.raises(SystemExit):
        FM.stage_run(tmp_path / "m", tmp_path / "a", ["NAM8"], None, "arkit", 0, 1)


def test_neutralised_restores_the_settings():
    from foodscan import main as M
    before = dict(M.SETTINGS)
    with FM.neutralised(False):
        assert M.SETTINGS["pose_refine"] is False and M.SETTINGS["support_local"] is False
    assert M.SETTINGS == before


# ------------------------------------------------------------------------------------------------------------------------------ the tables
def _rows(arm, scene, gid, ape, signed, vhat, mode, carve="True", name="kiwi", found=1):
    it = {"arm": arm, "scene": scene, "gid": gid, "true_name": "kiwi", "V_g": 100.0, "convexity": 0.9, "convex": "True", "family": "kiwi", "family_fresh": "", "mesh_in_old_pool": "", "recipe": "v1", "variant": "iphone_v2",
          "found": found, "row_item": 1, "V_hat": vhat, "ape": ape, "signed": signed, "pred_name": name, "exact": 1, "price": 1, "true_kcal": 50.0, "pred_kcal": 50.0, "k_ape": 0.0, "mass_suspect": 0, "volume_source": ""}
    return it


def _scene(arm, scene, mode, carve="True", tv=5.0, k=10.0):
    return {"arm": arm, "scene": scene, "status": "ok", "failure_reason": "", "n_items": 2, "extras": 0, "absorbed": 0, "extra_vol_share": 0.0, "tot_v_ape": tv, "tot_v_sgn": tv, "tot_k_ape": k, "tot_k_sgn": k,
            "kcal_ok": 1, "any_mass_suspect": 0, "kcal_pop": 1, "missed_share": 0.0, "runtime_s": 1.0, "n_scored": 2, "recipe": "v1", "hm_strict_diff_items": 0, "refine_mode": mode,
            "refine_gain_all": 0.27, "refine_gain_obj": 0.31, "carve_used": carve}


def _synthetic(shift: float, flip_scene: str | None):
    items, scenes = [], []
    rng = np.random.default_rng(1)
    for arm in FT.ARMS:
        for s in range(6):
            sc = f"s{s}"
            for g in (1, 2):
                v = 100.0 + 10 * rng.standard_normal() + (shift if flip_scene else 0.0)
                items.append(_rows(arm, sc, g, abs(v - 100.0), v - 100.0, v, "refine"))
            mode = "refused" if (flip_scene == sc and shift == 0.0) else "refine"
            scenes.append(_scene(arm, sc, mode))
    return items, scenes


def test_decisions_count_flips_and_changes():
    a_items, a_scenes = _synthetic(0.0, "s2")                                          # automatic: s2 refused
    m_items, m_scenes = [dict(r) for r in a_items], [dict(r) for r in a_scenes]
    for r in m_scenes:
        r["refine_mode"] = "refine"                                                  # M: every scene accepted
        if r["scene"] == "s3":
            r["carve_used"] = "False"
    for r in m_items:
        if r["scene"] == "s2" and r["gid"] == 1:
            r["V_hat"] = float(r["V_hat"]) * 1.30
    d = FT.decisions(a_scenes, m_scenes, a_items, m_items, "BASE")
    assert d["n_scenes"] == 6 and d["n_flip"] == 1 and d["flip_scenes"] == ["s2"] and d["flip_refused_to_refined"] == ["s2"] and d["flip_refined_to_refused"] == []
    assert d["auto_refine_mode"] == {"refine": 5, "refused": 1} and d["m_refine_mode"] == {"refine": 6}
    assert d["carve_agree"] == 5 and d["carve_disagree_scenes"] == ["s3"] and d["n_items_abs_change_gt_2pct"] == 1 and d["n_items_both_found"] == 12
    assert abs(d["flip_detail"]["s2"]["item_change_pct"][0] - 30.0) < 1e-6


def test_dev_report_and_markdown_smoke():
    a = _synthetic(0.0, "s2")
    m_items = [dict(r, V_hat=float(r["V_hat"]) * 1.02, ape=float(r["ape"]) + 0.5, signed=float(r["signed"]) + 2.0) for r in a[0]]
    S = FT.dev_report(a, (m_items, a[1]), 200)
    assert S["n_scenes"] == 6 and S["n_items"] == 12 and set(S["paired_m_minus_auto"]) == set(FT.ARMS) and set(S["family_contrasts"]["M"]) == {"C1", "C2", "C3", "C4", "C5"}
    c = S["paired_m_minus_auto"]["BASE"]["median_ape"]
    assert abs(c["point"] - 0.5) < 1e-9 and c["lo"] <= c["point"] <= c["hi"]
    sg = S["paired_m_minus_auto"]["FROZEN1"]["median_signed_all"]
    assert abs(sg["point"] - 2.0) < 1e-9
    assert abs(S["primary_difference_of_contrasts"]["point"]) < 1e-9                    # BASE and FROZEN1 shift by the same amount: the primary contrasts are equal
    md = FT.dev_md(S, "t")
    assert "FROZEN1-M - BASE-M" in md and "Refinement decision" in md


def test_cell_classes_counts_identity_cells(tmp_path):
    for root, vol, name in (("a", 10.0, "kiwi"), ("m", 11.0, "kiwi"), ("m2", 11.0, "mango")):
        for scene in ("s1", "s2"):
            p = tmp_path / root / "runs" / "BASE" / "segbench"
            p.mkdir(parents=True, exist_ok=True)
            (p / f"{scene}.json").write_text(json.dumps({"status": "ok", "items": [{"id": 1, "name": name if scene == "s1" else "kiwi", "volume_ml": vol}], "support": {"pose_correct": {"refine": {"mode": "refine"}}}}))
    r = FT.cell_classes(tmp_path / "a", tmp_path / "m", ("BASE",))["BASE"]
    assert r["cells"] == 2 and r["cells_with_difference_in_class"] == {"meta": 0, "refinement": 0, "identity": 0, "downstream": 2} and r["identity_cells"] == []
    assert "a1_lift_label_transfer" not in r
    for root, mode in (("a", None), ("m", "nn")):
        f = tmp_path / root / "runs" / "BASE" / "segbench" / "s1.json"
        j = json.loads(f.read_text())
        j["a1"] = {"lab0_map": mode} if mode else {}
        f.write_text(json.dumps(j))
    assert FT.cell_classes(tmp_path / "a", tmp_path / "m", ("BASE",))["BASE"]["a1_lift_label_transfer"] == {"automatic": {"direct": 1}, "M": {"nn": 1}}
    r2 = FT.cell_classes(tmp_path / "a", tmp_path / "m2", ("BASE",))["BASE"]
    assert r2["cells_with_difference_in_class"]["identity"] == 1 and r2["identity_cells"][0]["scene"] == "s1"


def test_combine_refuses_different_row_sets():
    a = _synthetic(0.0, None)
    FT.combine(a, a)
    with pytest.raises(SystemExit, match="not the same"):
        FT.combine(a, ([r for r in a[0] if r["scene"] != "s0"], [r for r in a[1] if r["scene"] != "s0"]))


def test_repro_detects_a_difference(tmp_path):
    a = _synthetic(0.0, None)
    for name, rows in (("new", a), ("ref", a)):
        d = tmp_path / name
        d.mkdir()
        from eval import frozen_score as FS
        FS.write_csv(d / "rows_items.csv", FS.ITEM_FIELDS, rows[0])
        FS.write_csv(d / "rows_scenes.csv", FS.SCENE_FIELDS, rows[1])
    r = FT.repro(tmp_path / "new", tmp_path / "ref")
    assert r["identical"] is True and r["BASE"]["max_abs_dV_ml"] == 0.0
    from eval import frozen_score as FS
    bad = [dict(x, V_hat=float(x["V_hat"]) + 0.5) if x["scene"] == "s0" else x for x in a[0]]
    FS.write_csv(tmp_path / "new" / "rows_items.csv", FS.ITEM_FIELDS, bad)
    assert FT.repro(tmp_path / "new", tmp_path / "ref")["identical"] is False


def test_real_report_pairs_by_volume_rank(tmp_path):
    truth = {"scanA": {"kiwi": {"volume_ml": 90.5, "mass_g": 95}, "sweet potato": {"volume_ml": 252, "mass_g": 270}},
             "scanB": {"kiwi": {"volume_ml": 90.5, "mass_g": 95}, "sweet potato": {"volume_ml": 252, "mass_g": 270}}, "note": "x"}
    (tmp_path / "t.json").write_text(json.dumps(truth))
    for root, k in (("auto", 1.0), ("m", 1.1)):
        for scan, f in (("scanA", 1.0), ("scanB", 0.8)):
            p = tmp_path / root / "runs" / "BASE" / "R"
            p.mkdir(parents=True, exist_ok=True)
            (p / f"{scan}.json").write_text(json.dumps({"items": [{"name": "sweet potato", "volume_pipeline_ml": 260.0 * f * k, "mass_g": 1, "kcal": 1}, {"name": "kiwi", "volume_pipeline_ml": 100.0 * f * k, "mass_g": 1, "kcal": 1}],
                                                        "support": {"pose_correct": {"refine": {"mode": "refine" if root == "m" else "refused", "gain_all": 0.27}}, "carve": {"used": True}}}))
    S = FT.real_report(tmp_path / "auto", tmp_path / "m", tmp_path / "t.json", None, ("BASE",))
    assert len(S["rows"]) == 4 and {r["true"] for r in S["rows"]} == {"kiwi", "sweet potato"}
    kiwi = [r for r in S["rows"] if r["true"] == "kiwi" and r["scan"] == "scanA"][0]
    assert abs(kiwi["vol_auto"] - 100.0) < 1e-9 and abs(kiwi["vol_m"] - 110.0) < 1e-9
    assert abs(S["ratios_first_over_second_scan"][0]["ratio_auto"] - 1.25) < 1e-9
    assert "Ratio of the same item" in FT.real_md(S, "t")


def test_no_file_of_this_track_is_in_the_seal():
    """The sealed run is in progress: nothing family M adds or changes may be a file the seal hashes (results/confirm/sealed/SEAL.json, `files`)."""
    root = Path(__file__).resolve().parents[2]
    seal = root / "results" / "confirm" / "sealed" / "SEAL.json"
    if not seal.exists():
        pytest.skip("no SEAL.json in this checkout")
    files = set(json.loads(seal.read_text())["files"])
    mine = [str(p.relative_to(root)) for pat in ("pipeline/eval/famm_*.py", "pipeline/tests/test_famm*.py", "scripts/bouchet/fm_*", "scripts/famm_*", "docs/FAMILY_M.md", "results/famm/**/*") for p in root.glob(pat) if p.is_file()]
    assert mine and not [m for m in mine if m in files]
