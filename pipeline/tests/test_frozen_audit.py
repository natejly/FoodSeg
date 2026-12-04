"""Audit additions (docs/FROZEN_AUDIT.md): scorer behaviour that docs/CONFIRM_PREREG.md section 3 / 4 / 8 requires and the first scorer did not have (metadata join, convexity from the stock scan's ground truth,
N of 6.4, the Holm family of four, crash vs infrastructure re-run, subsets aligned by key, extra volume share, seal refusal), the runner's failure rules, and the sealing kit (eval.frozen_seal)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from eval import frozen_config as C
from eval import frozen_score as FS
from eval import frozen_seal as FSEAL


# ------------------------------------------------------------------------------------------------------------------------------ a tiny scene on disk
def _sphere(c, r, n, seed):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return np.asarray(c) + r * v


def make_scene(d: Path, names=("apple", "pear"), vols=(60.0, 50.0), asset=("mesh_a", "mesh_b")) -> Path:
    """A scan dir with gt.json, gt/points.npz (one dense sphere of GT points per item) and nothing else."""
    (d / "gt").mkdir(parents=True)
    items = [{"id": i + 1, "name": names[i], "category": names[i].title(), "asset_id": asset[i], "volume_ml": vols[i], "mass_g": vols[i] * 0.8, "kcal": vols[i] * 1.5, "off_container": False}
             for i in range(len(names))]
    gt = {"scene_id": d.name, "container": {"kind": "plate"}, "items": items, "world_to_arkit": np.eye(4).tolist()}
    (d / "gt.json").write_text(json.dumps(gt))
    pts = [_sphere([0.06 * i, 0.0, 0.0], 0.02, 600, i) for i in range(len(names))]
    lab = np.concatenate([np.full(len(p), i + 1) for i, p in enumerate(pts)])
    np.savez(d / "gt" / "points.npz", xyz=np.concatenate(pts).astype(np.float32), label=lab.astype(np.int32))
    return d


def make_run(root: Path, arm: str, sset: str, sd: Path, vols=(66.0, 45.0), names=("apple", "pear"), extra=None) -> None:
    """A run JSON + lift npz whose items 1, 2 are the two GT spheres (lift labels = GT labels); optional extra item owning no GT point."""
    f = root / "runs" / arm / sset / f"{sd.name}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    z = np.load(sd / "gt" / "points.npz")
    xyz, lab = z["xyz"].astype(np.float64), z["label"].astype(np.int32)
    its = [{"id": i + 1, "name": names[i], "volume_ml": vols[i], "volume_pipeline_ml": vols[i], "mass_g": vols[i] * 0.8, "kcal": vols[i] * 1.5} for i in range(len(vols))]
    if extra:
        its.append({"id": 9, "name": "crumb", "volume_ml": extra, "volume_pipeline_ml": extra, "mass_g": 1.0, "kcal": 2.0})
        xyz = np.concatenate([xyz, _sphere([0.5, 0.5, 0.5], 0.01, 80, 9)])
        lab = np.concatenate([lab, np.full(80, 9, np.int32)])
    np.savez(f.with_suffix(".lift.npz"), xyz=xyz, lift_label=lab)
    f.write_text(json.dumps({"status": "ok", "items": its, "support": None, "seconds": 1.0}))


def make_root(tmp: Path, scenes=("s1", "s2"), with_runs=True):
    root = tmp / "root"
    (root / "lists").mkdir(parents=True)
    sds = {}
    for k in ("T0", "T2"):
        (root / "lists" / f"{k}.txt").write_text("".join(f"confirm\t{tmp / k / s}\n" for s in scenes))
    for s in scenes:
        for k in ("T0", "T2"):
            sds[(k, s)] = make_scene(tmp / k / s)
    if with_runs:
        for arm in ("BASE", "FROZEN1"):
            cap = C.ARM_SPEC[arm][0]
            for s in scenes:
                make_run(root, arm, "confirm", sds[(cap, s)], extra=(5.0 if (arm == "BASE" and s == "s1") else None))
    return root, sds


def _lists(root: Path):
    return {c: FS.read_list(root / "lists" / f"{c}.txt") for c in ("T0", "T2")}


# ------------------------------------------------------------------------------------------------------------------------------ scorer
def test_convexity_is_computed_from_the_stock_ground_truth_even_when_the_metadata_has_items(tmp_path, monkeypatch):
    """First scorer: with a metadata file that held items (every CONFIRM run) the convexity was never computed (NaN, S5 empty)."""
    root, sds = make_root(tmp_path)
    called = []
    monkeypatch.setattr(FS, "convexity_by_gid", lambda sd: (called.append(Path(sd)), {1: 0.9, 2: 0.7})[1])
    meta = {"scenes": {"s1": {"recipe": "v1"}, "s2": {"recipe": "v2"}}, "items": {f"{s}:{g}": {"mesh": m, "family": f"f{g}", "family_fresh": g == 1, "mesh_in_old_pool": g == 2, "mass_suspect": False}
                                                                                     for s in ("s1", "s2") for g, m in ((1, "mesh_a"), (2, "mesh_b"))}}
    items, scenes, crash = FS.build_rows(root, ["BASE", "FROZEN1"], _lists(root), meta, tmp_path / "work", log=lambda *a: None, variant="v3b_nom")
    assert crash == []
    by = {(r["arm"], r["scene"], r["gid"]): r for r in items}
    assert by[("BASE", "s1", 1)]["convexity"] == 0.9 and by[("BASE", "s1", 2)]["convex"] is False and by[("BASE", "s1", 1)]["convex"] is True
    assert by[("FROZEN1", "s1", 2)]["convexity"] == 0.7                    # the same value for the other arm / capture
    assert all(p.parent.name == "T0" for p in called)                       # always the STOCK scan's ground truth
    assert {r["variant"] for r in items} == {"v3b_nom"} and by[("BASE", "s2", 1)]["recipe"] == "v2"
    sc = {(r["arm"], r["scene"]): r for r in scenes}
    assert sc[("BASE", "s1")]["extras"] == 1 and sc[("BASE", "s1")]["extra_vol_share"] == pytest.approx(5.0 / (66.0 + 45.0 + 5.0))
    assert sc[("FROZEN1", "s1")]["extra_vol_share"] == 0.0


def test_metadata_join_failures_abort(tmp_path, monkeypatch):
    root, _ = make_root(tmp_path)
    monkeypatch.setattr(FS, "convexity_by_gid", lambda sd: {1: 0.9, 2: 0.7})
    lists = _lists(root)
    with pytest.raises(AssertionError, match="missing from the metadata"):              # a scene missing from the metadata
        FS.build_rows(root, ["BASE"], lists, {"scenes": {"s1": {}}, "items": {}}, tmp_path / "w1", log=lambda *a: None)
    meta = {"scenes": {"s1": {}, "s2": {}}, "items": {"s1:1": {"mesh": "mesh_a"}}}      # an item missing from the metadata
    with pytest.raises(AssertionError, match="no entry in the metadata"):
        FS.build_rows(root, ["BASE"], lists, meta, tmp_path / "w2", log=lambda *a: None)
    meta = {"scenes": {"s1": {}, "s2": {}}, "items": {f"{s}:{g}": {"mesh": "WRONG"} for s in ("s1", "s2") for g in (1, 2)}}       # mesh id disagrees with gt.json asset_id
    with pytest.raises(AssertionError, match="metadata join failed"):
        FS.build_rows(root, ["BASE"], lists, meta, tmp_path / "w3", log=lambda *a: None)


def test_absent_run_is_a_crash_row_and_an_infra_rerun_is_not_a_crash(tmp_path, monkeypatch):
    root, sds = make_root(tmp_path)
    monkeypatch.setattr(FS, "convexity_by_gid", lambda sd: {1: 0.9, 2: 0.7})
    (root / "runs" / "FROZEN1" / "confirm" / "s2.json").unlink()
    (root / "runs" / "FROZEN1" / "confirm" / "s2.lift.npz").unlink()
    (root / "infra_reruns.json").write_text(json.dumps({"BASE/s1": "node failure, logged 2026-12-04"}))
    items, scenes, crash = FS.build_rows(root, ["BASE", "FROZEN1"], _lists(root), {}, tmp_path / "w", log=lambda *a: None)
    assert [(c["arm"], c["scene"], c["failure_reason"]) for c in crash] == [("FROZEN1", "s2", "absent run file")]
    st = {(r["arm"], r["scene"]): r["status"] for r in scenes}
    assert st[("BASE", "s1")] == "infra_rerun_ok" and st[("FROZEN1", "s2")] == "pipeline_failure" and st[("BASE", "s2")] == "ok"
    miss = [r for r in items if r["arm"] == "FROZEN1" and r["scene"] == "s2"]
    assert len(miss) == 2 and all(r["found"] == 0 and float(r["ape"]) == 100.0 and float(r["signed"]) == -100.0 and r["exact"] == 0 and r["price"] == 0 for r in miss)
    S = FS.stats_from_rows([{k: ("" if v is None else str(v)) for k, v in r.items()} for r in items], [{k: ("" if v is None else str(v)) for k, v in r.items()} for r in scenes], B=50)
    assert S["absolute"]["FROZEN1"]["crashed_scenes"] == 1 and S["absolute"]["BASE"]["crashed_scenes"] == 0      # infra_rerun_ok is not a crash
    assert S["contrasts"]["C1"]["crash_share"]["point"] == pytest.approx(0.5)


def _rows(arms, scenes, fn):
    items, sc = [], []
    for a in arms:
        for s in scenes:
            for g in (1, 2):
                v = fn(a, s, g)
                items.append({"arm": a, "scene": s, "gid": str(g), "ape": str(v["ape"]), "signed": str(v["ape"]), "found": "1", "exact": str(v.get("exact", 1)), "price": str(v.get("price", 1)),
                              "convex": str(v.get("convex", "")), "family_fresh": str(v.get("fresh", "")), "mesh_in_old_pool": str(v.get("old", "")), "recipe": "v1", "volume_source": ""})
            sc.append({"arm": a, "scene": s, "status": "ok", "extras": "0", "missed_share": "0", "tot_v_ape": "5", "tot_k_ape": "10", "tot_k_sgn": "-10", "kcal_pop": "1", "kcal_ok": "1", "n_scored": "2", "runtime_s": "1",
                       "extra_vol_share": ""})
    return items, sc


def test_n_of_6_4_counts_scenes_with_a_scored_item_and_holm_family_stays_four():
    arms = ("BASE", "FROZEN1", "SEG", "CAP", "GTM_T0", "GTM_T2")                       # no NAM8: H4 is untested
    items, sc = _rows(arms, [f"s{i}" for i in range(6)], lambda a, s, g: {"ape": 10 + (g if a == "BASE" else 0) + int(s[1:]), "price": 1 if a != "BASE" else 0})
    sc += [{**r, "scene": "s_empty", "n_scored": "0"} for r in [x for x in sc if x["scene"] == "s0"]]            # a scene without any scored GT item (in every arm)
    S = FS.stats_from_rows(items, sc, B=200)
    H = S["hypotheses"]
    assert H["n_scenes"] == 6 and H["H4"]["label"] == "NOT TESTED"
    ps = {h: H[h]["p"] for h in ("H2", "H3a", "H5")}
    adj = FS.holm({**ps, "H4": 1.0})                                                    # the family is always four: the untested one enters with p = 1
    assert all(H[h]["p_holm"] == pytest.approx(adj[h]) for h in ps)
    assert FS.holm({**ps})["H3a"] <= adj["H3a"] + 1e-12                                 # (a family of three would have been more lenient or equal)


def test_sensitivity_subsets_are_chosen_by_key_once_and_s4_is_scene_level():
    scenes = [f"s{i}" for i in range(8)]
    # convex flag differs between the arms for one item: the subset must still be aligned (chosen from the BASE rows, applied to every arm)
    items, sc = _rows(("BASE", "FROZEN1"), scenes, lambda a, s, g: {"ape": 10 + int(s[1:]) + (3 if a == "BASE" else 0), "convex": (g == 1) if not (a == "FROZEN1" and s == "s0" and g == 1) else False,
                                                               "old": (s == "s3" and g == 2), "fresh": (g == 1)})
    S = FS.sensitivity(FS.Rows(items, sc), 50)
    assert S["S5_convex"]["n_items"] == 8 and S["S5_concave"]["n_items"] == 8          # BASE flags decide; FROZEN1's differing flag did not misalign anything
    assert S["S4_scenes_without_an_old_pool_mesh"]["n_items"] == 14                    # scene s3 (one item with an old-pool mesh) drops BOTH its items
    assert S["S3_fresh_families"]["n_items"] == 8 and S["S3_seen_families"]["n_items"] == 8


def test_seal_problems_and_the_refusal_to_score_a_partial_arm_set(tmp_path):
    root, _ = make_root(tmp_path)
    code = tmp_path / "code"
    (code / "pipeline" / "eval").mkdir(parents=True)
    (code / "pipeline" / "eval" / "x.py").write_text("x = 1\n")
    meta = tmp_path / "META.json"
    meta.write_text(json.dumps({"scenes": {"s1": {}, "s2": {}}, "items": {}}))
    seal = {"files": {"pipeline/eval/x.py": FSEAL.sha256_file(code / "pipeline/eval/x.py")}, "meta_sha256": FSEAL.sha256_file(meta), "scene_ids": ["s1", "s2"],
            "lists": {"main": {"T0": FSEAL.sha256_file(root / "lists/T0.txt"), "T2": FSEAL.sha256_file(root / "lists/T2.txt")}}}
    sp = tmp_path / "SEAL.json"
    sp.write_text(json.dumps(seal))
    C_root = C.ROOT
    try:
        C.ROOT = code                                                                  # seal_problems verifies the files under frozen_config.ROOT
        assert FS.seal_problems(sp, root, meta, _lists(root), "iphone_v2") == []
        meta.write_text(json.dumps({"scenes": {"s1": {}}, "items": {}}))
        assert any("META.json" in p for p in FS.seal_problems(sp, root, meta, _lists(root), None))
        (code / "pipeline" / "eval" / "y.py").write_text("y = 2\n")                    # an unsealed new file
        assert any("UNSEALED FILE pipeline/eval/y.py" in p for p in FS.seal_problems(sp, root, meta, _lists(root), None))
        (code / "pipeline" / "eval" / "x.py").write_text("x = 2\n")                    # a changed sealed file
        assert any("FILE pipeline/eval/x.py" in p for p in FS.seal_problems(sp, root, meta, _lists(root), None))
        assert any("v3b_nom" in p for p in FS.seal_problems(sp, root, meta, _lists(root), "v3b_nom"))     # a root the seal does not know
    finally:
        C.ROOT = C_root


# ------------------------------------------------------------------------------------------------------------------------------ runner
def test_blind_workdir_has_no_gt_and_no_physics_bookkeeping(tmp_path):
    from eval import frozen_run as R
    sd = tmp_path / "scan"
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        (sd / sub).mkdir(parents=True)
    (sd / "gt.json").write_text("{}")
    (sd / "frames.jsonl").write_text('{"index": 0}\n')
    (sd / "meta.json").write_text(json.dumps({"scene": "s1", "savedFrames": 32, "settle_per_body": [{}, {}, {}], "settle_at_rest": True, "scanMode": "plated"}))
    cl = tmp_path / "cl"
    R.blind_workdir(sd, cl)
    assert sorted(p.name for p in cl.iterdir()) == ["conf", "depth", "frames.jsonl", "meta.json", "rgb", "smooth_depth"]
    meta = json.loads((cl / "meta.json").read_text())
    assert meta == {"scene": "s1", "savedFrames": 32, "scanMode": "plated"}


def test_stage_run_keeps_pipeline_failures_and_never_prints_a_result(tmp_path, monkeypatch, capsys):
    from eval import frozen_run as R
    (tmp_path / "lists").mkdir()
    sd = tmp_path / "scan" / "s1"
    sd.mkdir(parents=True)
    (tmp_path / "lists" / "T2.txt").write_text(f"confirm\t{sd}\n")
    calls = []

    def fake(arm, cap, sset, sd_, root, poses, masks_from=None):
        calls.append(arm)
        if len(calls) == 1:
            raise RuntimeError("boom")
        return {"status": "ok", "seconds": 1.0, "items": [{"id": 1, "volume_pipeline_ml": 123.456, "kcal": 77.7}], "totals": {"kcal": 77.7, "volume_ml": 123.456}, "name_list": ["apple"]}

    monkeypatch.setattr(R, "run_arm", fake)
    n = R.stage_run(tmp_path, ["FROZEN1"], None, "arkit", 0, 1)
    assert n["error"] == 1 and calls == ["FROZEN1"]
    f = tmp_path / "runs" / "FROZEN1" / "confirm" / "s1.json"
    assert "error" in json.loads(f.read_text())
    n = R.stage_run(tmp_path, ["FROZEN1"], None, "arkit", 0, 1)                         # second invocation: the pipeline failure is NOT silently redone
    assert n["done_before"] == 1 and calls == ["FROZEN1"]
    n = R.stage_run(tmp_path, ["FROZEN1"], None, "arkit", 0, 1, retry_errors=True)      # an infrastructure re-run is explicit
    assert n["ok"] == 1 and calls == ["FROZEN1", "FROZEN1"]
    out = capsys.readouterr().out
    assert "123.456" not in out and "77.7" not in out and "kcal" not in out and "volume" not in out.replace("volume-free", "")
    f.write_text("")                                                                    # an empty / unreadable result file is not "done"
    assert R._cell_done(f, False) is False


def test_names8b_failure_is_not_persisted_as_done(tmp_path, monkeypatch):
    from eval import frozen_gpu as G
    import foodscan.naming as naming
    (tmp_path / "lists").mkdir()
    sd = tmp_path / "scan" / "s1"
    sd.mkdir(parents=True)
    (tmp_path / "lists" / "T0.txt").write_text(f"confirm\t{sd}\n")
    (tmp_path / "prep" / "T0" / "s1").mkdir(parents=True)
    np.savez(tmp_path / "prep" / "T0" / "s1" / "crops.npz", c0=np.zeros((4, 4, 3), np.uint8))
    monkeypatch.setattr(naming, "name_scan", lambda frames, vote=True: (_ for _ in ()).throw(ConnectionError("server down")))
    G.stage_names8b(tmp_path, ["T0"])
    assert not (tmp_path / "names8b" / "T0" / "s1.json").exists()
    assert (tmp_path / "names8b_failed" / "T0" / "s1.json").exists()
    monkeypatch.setattr(naming, "name_scan", lambda frames, vote=True: [{"name": "apple"}])
    G.stage_names8b(tmp_path, ["T0"])                                                   # the resumed stage retries it
    assert json.loads((tmp_path / "names8b" / "T0" / "s1.json").read_text())["names"] == ["apple"]


# ------------------------------------------------------------------------------------------------------------------------------ config hashes and the sealing kit
def test_verify_hashes_every_path_the_seal_lists(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "f.txt").write_text("1")
    seal = tmp_path / "s.json"
    seal.write_text(json.dumps({"files": {"a/f.txt": C.sha256_file(tmp_path / "a" / "f.txt"), "a/absent.txt": None}}))
    assert C.verify(str(seal), root=tmp_path) == 0
    (tmp_path / "a" / "f.txt").write_text("2")
    assert C.verify(str(seal), root=tmp_path) == 1


def test_defining_files_cover_the_whole_pipeline_tree_and_scorer_imports():
    h = C.defining_files()
    for k in ("pipeline/synth_learn/rm_match.py", "pipeline/eval/surfbias_truth.py", "pipeline/eval/frozen_seal.py", "pipeline/foodscan/hull_excess_model.json", "scripts/bouchet/frz_all.sh"):
        assert h.get(k), k
    assert not any("__pycache__" in k for k in h)


def _fake_scan_dir(d: Path, n: int, qa_ok=True):
    for sub in FSEAL.FRAME_DIRS:
        (d / sub).mkdir(parents=True)
        for i in range(n):
            (d / sub / f"{i:06d}.x").write_text("x")
    (d / "gt").mkdir()
    (d / "gt" / "points.npz").write_text("gt")
    (d / "gt.json").write_text("{}")
    (d / "meta.json").write_text("{}")
    (d / "frames.jsonl").write_text("".join('{"index": %d}\n' % i for i in range(n)))


def _kit_tree(tmp: Path, ids, bad_t2=None, no_qa=None):
    for s in ids:
        _fake_scan_dir(tmp / "stock" / s, FSEAL.N_STOCK)
        _fake_scan_dir(tmp / "t2" / s, FSEAL.N_T2 - (1 if s == bad_t2 else 0))
        for v in FSEAL.VARIANTS:
            _fake_scan_dir(tmp / "var" / v / "stock" / s, FSEAL.N_STOCK)
            _fake_scan_dir(tmp / "var" / v / "T2" / s, FSEAL.N_T2)
    (tmp / "qa").mkdir()
    for s in ids:
        if s != no_qa:
            (tmp / "qa" / f"{s}.json").write_text(json.dumps({"ok": True, "stock_ok": True, "t2_ok": True}))
    (tmp / "ids.txt").write_text("\n".join(ids) + "\n")
    summary = {"scenes": {s: {"recipe": "v1", "family_status": "mixed", "any_mass_suspect": False, "any_mesh_in_old_pool": False, "in_both_list": True,
                              "items": [{"id": 1, "mesh": "m1", "category": "Apple", "family": "apple", "family_fresh": False, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": "mesh_weld"},
                                        {"id": 2, "mesh": "m2", "category": "Pear", "family": "pear", "family_fresh": True, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": "mesh_repaired_meshfix"}]} for s in ids},
               "failures": {}, "pending": [], "n_accepted_plate_confirm": len(ids), "inputs_digest": "abc", "by_recipe": {"v1": len(ids), "v2": 0}, "by_family_status": {"scenes": {"mixed": len(ids)}}}
    (tmp / "summary.json").write_text(json.dumps(summary))
    code = tmp / "code"
    (code / "pipeline" / "eval").mkdir(parents=True)
    (code / "pipeline" / "eval" / "m.py").write_text("m = 1\n")
    (code / "scripts" / "bouchet").mkdir(parents=True)
    (code / "scripts" / "bouchet" / "frz_all.sh").write_text("#!/bin/bash\n")
    (code / "COMMIT").write_text("deadbeef\n")
    return code


class Args:
    def __init__(self, **kw):
        self.__dict__.update(dict(ids=None, stock_root=None, t2_root=None, var_root=None, t0_list=None, t2_list=None, summary=None, qa_dir=None, sset="confirm", min_n=3, allow_underpowered=False,
                                  no_trees=False, commit=None))
        self.__dict__.update(kw)


def test_kit_seals_a_complete_list_and_verify_catches_every_kind_of_change(tmp_path, capsys):
    ids = ["s990000", "s990001", "s990002"]
    code = _kit_tree(tmp_path, ids)
    out = tmp_path / "seal"
    a = Args(code=code, out=out, ids=tmp_path / "ids.txt", stock_root=tmp_path / "stock", t2_root=tmp_path / "t2", var_root=tmp_path / "var", summary=tmp_path / "summary.json", qa_dir=tmp_path / "qa")
    s = FSEAL.seal(a)
    assert s["n_scenes"] == 3 and not s["underpowered"] and s["commit"] == "deadbeef"
    assert set(s["lists"]) == {"main", "v3b_nom", "v3b_high"} and s["lists"]["v3b_nom"]["n"] == 3
    meta = json.loads((out / "META.json").read_text())
    assert meta["scenes"]["s990000"]["volume_source"] == "mesh_repaired_meshfix" and meta["items"]["s990000:2"]["family_fresh"] is True and meta["scenes"]["s990000"]["recipe"] == "v1"
    assert (out / "lists" / "main" / "T0.txt").read_text().startswith(f"confirm\t{tmp_path / 'stock' / 's990000'}")
    assert set(s["trees"]) >= {"stock_scans", "t2_scans", "stock_gt", "t2_gt", "v3b_nom/stock", "v3b_high/T2"} and s["trees"]["stock_gt"]["n_files"] == 3
    assert "pipeline/eval/m.py" in s["files"] and "scripts/bouchet/frz_all.sh" in s["files"]
    v = Args(seal=out / "SEAL.json", code=code, lists_dir=out / "lists", meta=out / "META.json")
    assert FSEAL.verify(v) == 0
    (code / "pipeline" / "eval" / "new.py").write_text("n = 1\n")
    assert FSEAL.verify(v) == 1 and "UNSEALED FILE pipeline/eval/new.py" in capsys.readouterr().out
    (code / "pipeline" / "eval" / "new.py").unlink()
    (out / "lists" / "main" / "T2.txt").write_text("")
    assert FSEAL.verify(v) == 1
    assert "COORDINATION" not in FSEAL.coordination_entry(s) and "CONFIRM SEALED" in FSEAL.coordination_entry(s)


def test_kit_refuses_small_n_missing_captures_and_missing_qa(tmp_path):
    ids = ["s990000", "s990001", "s990002"]
    code = _kit_tree(tmp_path, ids, bad_t2="s990001", no_qa="s990002")
    base = dict(code=code, out=tmp_path / "o1", ids=tmp_path / "ids.txt", stock_root=tmp_path / "stock", t2_root=tmp_path / "t2", var_root=tmp_path / "var", summary=tmp_path / "summary.json",
                qa_dir=tmp_path / "qa", no_trees=True)
    with pytest.raises(SystemExit) as e:
        FSEAL.seal(Args(**base))
    assert e.value.code == 2
    chk = json.loads((tmp_path / "o1" / "CHECK.json").read_text())
    assert set(chk["problems"]) == {"s990001", "s990002"} and any("t2: rgb: 31 files" in p for p in chk["problems"]["s990001"]) and chk["problems"]["s990002"] == ["no QA json"]
    assert not (tmp_path / "o1" / "SEAL.json").exists()
    code2 = _kit_tree(tmp_path / "ok", ids)
    b2 = dict(code=code2, out=tmp_path / "o2", ids=tmp_path / "ok" / "ids.txt", stock_root=tmp_path / "ok" / "stock", t2_root=tmp_path / "ok" / "t2", summary=tmp_path / "ok" / "summary.json",
              qa_dir=tmp_path / "ok" / "qa", no_trees=True, min_n=100)
    with pytest.raises(SystemExit):                                                    # N = 3 < 100: UNDERPOWERED is not sealed silently
        FSEAL.seal(Args(**b2))
    s = FSEAL.seal(Args(**{**b2, "allow_underpowered": True, "out": tmp_path / "o3"}))
    assert s["underpowered"] is True


def test_kit_s9_share_and_summary_disagreement(tmp_path):
    ids = ["s990000", "s990001", "s990002"]
    code = _kit_tree(tmp_path, ids)
    sm = json.loads((tmp_path / "summary.json").read_text())
    sm["failures"] = {"s990100": ["T2: low frame dropped"], "s990101": ["T2: gt_pose_t2"]}
    sm["n_accepted_plate_confirm"] = 5
    (tmp_path / "summary.json").write_text(json.dumps(sm))
    a = Args(code=code, out=tmp_path / "o", ids=tmp_path / "ids.txt", stock_root=tmp_path / "stock", t2_root=tmp_path / "t2", summary=tmp_path / "summary.json", qa_dir=tmp_path / "qa", no_trees=True)
    s = FSEAL.seal(a)
    assert s["s9"]["triggered"] is True and s["s9"]["absent_with_t2_failure"] == 2
    sm["scenes"]["s990002"]["in_both_list"] = False                                    # the summary says a listed scene is not in the both-captures list
    (tmp_path / "summary.json").write_text(json.dumps(sm))
    with pytest.raises(SystemExit):
        FSEAL.seal(Args(**{**a.__dict__, "out": tmp_path / "o2"}))


def test_s9_report_and_s9_lists(tmp_path):
    for name, vals in (("inc", [10, 12, 30, 8, 9, 11]), ("exc", [20, 25, 22, 40])):
        d = tmp_path / name
        d.mkdir()
        rows = ["arm,scene,gid,ape"] + [f"BASE,s{i // 2},{i % 2 + 1},{v}" for i, v in enumerate(vals)]
        (d / "rows_items.csv").write_text("\n".join(rows) + "\n")
    R = FS.s9_report(tmp_path / "inc", tmp_path / "exc", 200)
    assert R["included"]["n_scenes"] == 3 and R["excluded_t2_failed"]["n_scenes"] == 2
    assert R["difference_excluded_minus_included"]["point"] == pytest.approx(np.median([20, 25, 22, 40]) - np.median([10, 12, 30, 8, 9, 11]))
    # the kit writes lists/s9 only when the share of T2-failure absentees exceeds 5 %
    ids = ["s990000", "s990001", "s990002"]
    code = _kit_tree(tmp_path / "k", ids)
    for s in ("s990100", "s990101"):
        _fake_scan_dir(tmp_path / "k" / "stock" / s, FSEAL.N_STOCK)
    sm = json.loads((tmp_path / "k" / "summary.json").read_text())
    sm["failures"] = {"s990100": ["T2: low frame dropped"], "s990101": ["t2 gt_pose"]}
    sm["n_accepted_plate_confirm"] = 5
    (tmp_path / "k" / "summary.json").write_text(json.dumps(sm))
    a = Args(code=code, out=tmp_path / "k" / "o", ids=tmp_path / "k" / "ids.txt", stock_root=tmp_path / "k" / "stock", t2_root=tmp_path / "k" / "t2", summary=tmp_path / "k" / "summary.json",
             qa_dir=tmp_path / "k" / "qa", no_trees=True)
    s = FSEAL.seal(a)
    assert s["lists"]["s9"]["n"] == 2
    t0 = (tmp_path / "k" / "o" / "lists" / "s9" / "T0.txt").read_text()
    assert t0 == (tmp_path / "k" / "o" / "lists" / "s9" / "T2.txt").read_text() and "s990100" in t0 and "s990101" in t0


def test_family_clustered_sensitivity_resamples_families_not_scenes():
    arms = ("BASE", "FROZEN1", "SEG", "CAP", "GTM_T0", "GTM_T2", "NAM8")
    scenes = [f"s{i}" for i in range(6)]
    items, sc = _rows(arms, scenes, lambda a, s, g: {"ape": 10 + 2 * g + (4 if a == "BASE" else 0) + int(s[1:]), "price": 1})
    for r in items:
        r["family"] = "pizza" if r["gid"] == "1" else f"fam{r['scene']}"          # item 1 of every scene is the same family (a repeated mesh), item 2 is a family of its own
    R = FS.Rows(items, sc)
    c = FS.contrast(R, "FROZEN1", "BASE", 300)
    x, _ = R.item_vec("FROZEN1", "ape")
    y, _ = R.item_vec("BASE", "ape")
    ref = FS.boot2(x, y, R.family_labels("FROZEN1"), np.median, 300)
    assert (c["median_ape_family_clustered"]["point"], c["median_ape_family_clustered"]["lo"], c["median_ape_family_clustered"]["hi"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"]))
    assert len(set(R.family_labels("FROZEN1").tolist())) == 7                        # 1 shared family + 6 singletons, against 6 scenes: a different clustering
    S = FS.stats_from_rows(items, sc, B=100)
    assert set(S["hypotheses"]["H1"]["family_clustered"]) == {"point", "lo", "hi"} and "median_ape_family_clustered" in S["absolute"]["FROZEN1"]


def _real_fake_scan(d: Path, n: int = 32) -> Path:
    """A scan the real foodscan loader can read: rgb jpg, depth / smooth_depth f32, conf u8, frames.jsonl, meta.json, plus per-frame ground truth dirs (gt/depth_clean, gt/masks, gt/seg_ids, gt/container)."""
    from PIL import Image
    for sub in ("rgb", "depth", "smooth_depth", "conf", "gt/depth_clean", "gt/masks", "gt/seg_ids", "gt/container"):
        (d / sub).mkdir(parents=True)
    rows = []
    for i in range(n):
        Image.fromarray(np.full((12, 16, 3), 5 * i, np.uint8)).save(d / "rgb" / f"{i:06d}.jpg")
        np.full((6, 8), 0.3 + 0.01 * i, "<f4").tofile(d / "depth" / f"{i:06d}.f32")
        np.full((6, 8), 0.3 + 0.01 * i, "<f4").tofile(d / "smooth_depth" / f"{i:06d}.f32")
        np.full((6, 8), 2, np.uint8).tofile(d / "conf" / f"{i:06d}.u8")
        for sub in ("depth_clean",):
            np.full((6, 8), 0.3 + 0.01 * i, "<f4").tofile(d / "gt" / sub / f"{i:06d}.f32")
        for sub in ("masks", "seg_ids", "container"):
            Image.fromarray(np.full((12, 16), i, np.uint8)).save(d / "gt" / sub / f"{i:06d}.png")
        T = np.eye(4)
        T[0, 3] = 0.001 * i
        rows.append(json.dumps({"index": i, "timestamp": 0.1 * i, "trackingState": "normal", "intrinsics": [[10.0, 0, 8], [0, 10.0, 6], [0, 0, 1]], "transform": T.tolist(),
                                "imageWidth": 16, "imageHeight": 12, "depthWidth": 8, "depthHeight": 6}))
    (d / "frames.jsonl").write_text("\n".join(rows) + "\n")
    (d / "meta.json").write_text(json.dumps({"savedFrames": n, "scene": d.name}))
    (d / "gt" / "masks" / "instances.json").write_text(json.dumps({"1": {"name": "apple"}}))
    (d / "gt.json").write_text(json.dumps({"items": []}))
    np.savez(d / "gt" / "points.npz", xyz=np.zeros((3, 3), np.float32), label=np.zeros(3, np.int32))
    return d


def test_derived_scan_drops_frames_renumbers_and_loads_through_the_real_loader(tmp_path):
    from foodscan.loader import Scan
    from PIL import Image
    src = _real_fake_scan(tmp_path / "src" / "s1")
    r = FSEAL.make_derived_scan(src, tmp_path / "dst" / "s1", [26, 29])
    assert r["dropped"] == [26, 29] and len(r["kept"]) == 30 and r["kept"][26] == 27 and r["kept"][27] == 28 and r["kept"][28] == 30
    assert FSEAL.check_scan(tmp_path / "dst" / "s1", 30) == []
    a, b = Scan(src, poses="arkit"), Scan(tmp_path / "dst" / "s1", poses="arkit")
    assert len(a.frames) == 32 and len(b.frames) == 30 and [f.index for f in b.frames] == list(range(30))
    for new, old in enumerate(r["kept"]):                                               # frame `new` of the derived scan IS frame `old` of the source: pose, depth, rgb, confidence
        assert np.allclose(b.frames[new].T_cw, a.frames[old].T_cw) and np.allclose(b.frames[new].depth(), a.frames[old].depth())
        assert np.array_equal(b.frames[new].rgb(), a.frames[old].rgb()) and np.array_equal(b.frames[new].confidence(), a.frames[old].confidence())
    assert json.loads((tmp_path / "dst" / "s1" / "meta.json").read_text())["savedFrames"] == 30
    g = tmp_path / "dst" / "s1" / "gt"                                                  # per-frame ground truth follows the same renumbering; scene-level files are linked unchanged
    assert len(list((g / "masks").glob("*.png"))) == 30 and (g / "masks" / "instances.json").exists() and (g / "points.npz").exists()
    assert int(np.asarray(Image.open(g / "seg_ids" / "000026.png"))[0, 0]) == 27 and int(np.asarray(Image.open(g / "seg_ids" / "000027.png"))[0, 0]) == 28
    assert (tmp_path / "dst" / "s1" / "gt.json").resolve() == (src / "gt.json").resolve()
    assert len(list((src / "rgb").glob("*.jpg"))) == 32                                  # the source is untouched
    with pytest.raises(ValueError):
        FSEAL.make_derived_scan(src, tmp_path / "dst2", [40])


def test_e2only_list_parser_and_kit_option(tmp_path):
    f = tmp_path / "e2.txt"
    f.write_text("# scene frames\ns990001\t26,29\ns990002 25 30\n")
    assert FSEAL.read_e2only(f) == {"s990001": [26, 29], "s990002": [25, 30]}
    f.write_text("s990001\n")
    with pytest.raises(ValueError, match="no frame indices"):
        FSEAL.read_e2only(f)
    f.write_text("s990001\t3\n")
    with pytest.raises(ValueError, match="outside the low frames"):
        FSEAL.read_e2only(f)
    # a whole kit run: two primary scenes + one E2-only scene (its T2 capture fails QA for the near-plane gate only)
    ids = ["s990000", "s990001"]
    code = _kit_tree(tmp_path / "k", ids)
    e2 = "s990005"
    for lab, n in (("stock", FSEAL.N_STOCK), ("t2", FSEAL.N_T2)):
        sd = _real_fake_scan(tmp_path / "k" / lab / e2, n)
        for sub in ("depth", "conf", "smooth_depth", "rgb"):
            assert len(list((sd / sub).iterdir())) == n
    (tmp_path / "k" / "qa" / f"{e2}.json").write_text(json.dumps({"ok": False, "stock_ok": True, "t2_ok": False, "reasons": ["qa_gate_t2: E2_near_plane frame 26 0.041 m"]}))
    sm = json.loads((tmp_path / "k" / "summary.json").read_text())
    sm["scenes"][e2] = {**sm["scenes"]["s990000"], "in_both_list": False}
    sm["failures"] = {e2: ["qa_gate_t2: E2_near_plane frame 26 0.041 m"], "s990077": ["gt_pose_t2 failed"]}
    sm["n_accepted_plate_confirm"] = 4
    (tmp_path / "k" / "summary.json").write_text(json.dumps(sm))
    (tmp_path / "k" / "e2.txt").write_text(f"{e2}\t26,29\n")
    a = Args(code=code, out=tmp_path / "k" / "o", ids=tmp_path / "k" / "ids.txt", stock_root=tmp_path / "k" / "stock", t2_root=tmp_path / "k" / "t2", summary=tmp_path / "k" / "summary.json",
             qa_dir=tmp_path / "k" / "qa", no_trees=True, min_n=2, e2only_list=tmp_path / "k" / "e2.txt")
    s = FSEAL.seal(a)
    assert s["e2only_ids"] == [e2] and s["lists"]["e2only"]["n"] == 1 and s["lists"]["e2only"]["dropped_frames"] == {e2: [26, 29]}
    t2l = (tmp_path / "k" / "o" / "lists" / "e2only" / "T2.txt").read_text()
    assert str(tmp_path / "k" / "o" / "derived" / "T2" / e2) in t2l and FSEAL.check_scan(tmp_path / "k" / "o" / "derived" / "T2" / e2, 30) == []
    meta = json.loads((tmp_path / "k" / "o" / "META.json").read_text())
    assert e2 in meta["scenes"] and f"{e2}:1" in meta["items"]
    assert s["scene_ids"] == ids and s["n_scenes"] == 2                                  # the E2-only scene is NOT in the primary list
    chk = json.loads((tmp_path / "k" / "o" / "CHECK.json").read_text())
    assert chk["failure_classes"]["only_E2_near_plane"] == 1 and chk["failure_classes"]["other"] == 1
    (tmp_path / "k" / "e2b.txt").write_text(f"{e2}\t26\ns990077\t27\n")                 # a list that disagrees with the summary's failure reasons is refused
    with pytest.raises(SystemExit):
        FSEAL.seal(Args(**{**a.__dict__, "out": tmp_path / "k" / "o3", "e2only_list": tmp_path / "k" / "e2b.txt"}))
    # an E2-only scene that fails for another reason is refused
    (tmp_path / "k" / "qa" / f"{e2}.json").write_text(json.dumps({"ok": False, "stock_ok": True, "reasons": ["qa_gate_t2: E2_near_plane", "gt_pose_t2 failed"]}))
    with pytest.raises(SystemExit):
        FSEAL.seal(Args(**{**a.__dict__, "out": tmp_path / "k" / "o2"}))


def test_price_stage_clears_the_down_flag_per_name_and_reports_server_failures(tmp_path, monkeypatch):
    """kcal_fallback.ask sets _DOWN after ONE failed call and then prices every later name with the generic median: the stage must not inherit that, and must say so when the server failed."""
    from eval import frozen_run as R
    from foodscan import kcal_fallback as KF
    (tmp_path / "lists").mkdir()
    sd = tmp_path / "scan" / "s1"
    sd.mkdir(parents=True)
    (tmp_path / "lists" / "T0.txt").write_text(f"confirm\t{sd}\n")
    f = tmp_path / "runs" / "BASE" / "confirm" / "s1.json"
    f.parent.mkdir(parents=True)
    items = [{"id": i, "name": n, "mass_g": 10.0, "kcal": 1.0, "nutrition_provenance": {"kind": "generic"}} for i, n in ((1, "apple pie"), (2, "pear tart"), (3, "plum cake"))]
    f.write_text(json.dumps({"status": "ok", "items": items, "totals": {}}))
    calls = []

    def fake_price(name):
        calls.append((name, KF._DOWN[0]))
        if name == "pear tart":                                     # a transient failure of one call
            KF._DOWN[0] = True
            return None, {"kind": "none", "fallback_reason": "LLM call failed: ConnectionError"}, "x"
        return {"kcal": 100.0, "source": "llm_ingredients"}, {"kind": "llm_ingredients"}, "ok"

    monkeypatch.setattr(KF, "price_per100", fake_price)
    import foodscan.main as M
    monkeypatch.setattr(M, "_set_fallback_nutrition", lambda it, per, p, w: it.update(kcal=per["kcal"], nutrition_provenance={"kind": "llm_ingredients"}))
    monkeypatch.setattr(M, "_totals", lambda its: ({"kcal": sum(i["kcal"] for i in its)}, None))
    monkeypatch.setattr(M, "_nutrition_summary", lambda its: {})
    monkeypatch.setattr(M, "_status", lambda its, s: s)
    failed = R.stage_price(tmp_path, ["BASE"], "T0")
    assert [c[1] for c in calls] == [False, False, False]                       # the flag was cleared before every name: plum cake was still asked after the failure
    assert [x[2] for x in failed] == ["pear tart"] and failed[0][3].startswith("LLM call failed")
    done = {i["name"]: i["nutrition_provenance"]["kind"] for i in json.loads(f.read_text())["items"]}
    assert done == {"apple pie": "llm_ingredients", "pear tart": "generic", "plum cake": "llm_ingredients"}


def test_keep_masks_saves_the_masks_the_run_used_without_the_raw_detections(tmp_path):
    from eval import frozen_run as R
    out = tmp_path / "out" / "masks"
    (out / "raw").mkdir(parents=True)
    (out / "raw" / "big.npz").write_bytes(b"x" * 100)
    for i in range(3):
        (out / f"{i:06d}.png").write_bytes(b"png%d" % i)
        (out / f"{i:06d}.json").write_text("{}")
    (out / "instances.json").write_text('{"1": {"name": "apple"}}')
    sd = tmp_path / "scan" / "s1"
    sd.mkdir(parents=True)
    d = R.keep_masks(tmp_path, "FROZEN1", "confirm", sd, out)
    assert d == tmp_path / "runs" / "FROZEN1" / "confirm" / "s1.masks"
    assert sorted(p.name for p in d.iterdir()) == ["000000.json", "000000.png", "000001.json", "000001.png", "000002.json", "000002.png", "instances.json"]
    (out / "000000.png").write_bytes(b"changed")
    R.keep_masks(tmp_path, "FROZEN1", "confirm", sd, out)                              # idempotent, replaces
    assert (d / "000000.png").read_bytes() == b"changed" and not (d.parent / "s1.masks.tmp").exists()
    assert R.keep_masks(tmp_path, "BASE", "confirm", sd, tmp_path / "absent") is None


def test_scene_rows_carry_the_refinement_and_carve_decisions(tmp_path, monkeypatch):
    root, sds = make_root(tmp_path)
    monkeypatch.setattr(FS, "convexity_by_gid", lambda sd: {1: 0.9, 2: 0.7})
    f = root / "runs" / "BASE" / "confirm" / "s1.json"
    j = json.loads(f.read_text())
    j["support"] = {"pose_correct": {"mode": "off", "refine": {"mode": "refused", "gain_all": 0.268, "gain_obj": 0.371, "mask_note": "no masks"}}, "carve": {"mode": "auto", "used": False, "why": "gap"}}
    f.write_text(json.dumps(j))
    _, scenes, _ = FS.build_rows(root, ["BASE"], _lists(root), {}, tmp_path / "w", log=lambda *a: None)
    r = {x["scene"]: x for x in scenes}
    assert (r["s1"]["refine_mode"], r["s1"]["refine_gain_all"], r["s1"]["refine_gain_obj"], r["s1"]["carve_used"]) == ("refused", 0.268, 0.371, False)
    assert r["s2"]["refine_mode"] is None                                            # a run without the record leaves the fields empty


# ------------------------------------------------------------------------------------------------------------------------ pre-seal fixes (2026-12-04): production reason format, dead scenes, identity flag (amendment B19)
E2_REASON = "qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane']"
E2_F3_REASON = "qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane', 'F3_depth_vs_clean']"


def test_e2_only_reason_is_the_gate_list_not_a_substring():
    assert FSEAL.e2_only_reason(E2_REASON) and not FSEAL.e2_only_reason(E2_F3_REASON)               # the production reason of a scene that also fails F3 names E2_near_plane too
    assert FSEAL.e2_only_reason("qa_gate_t2: E2_near_plane frame 26 0.041 m") and not FSEAL.e2_only_reason("gt_pose_t2 failed")
    assert not FSEAL.e2_only_reason("qa_gate_t2: synth.qa_gate on the T2 scan: ['F3_depth_vs_clean']")


def test_kit_with_the_production_summary_format(tmp_path):
    """The first version of the kit took a scene failing E2 AND F3 for an E2-only scene (substring test), so the real summary would have disagreed with the capture track's E2-only list and refused the seal;
    and S9 counted the two dead scenes (stock capture inconsistent with its manifest row) as T2 failures."""
    ids = ["s990000", "s990001"]
    code = _kit_tree(tmp_path / "k", ids)
    e2, f3, dead = "s990005", "s990006", "s990007"
    for s in (e2, f3, dead):
        _fake_scan_dir(tmp_path / "k" / "stock" / s, FSEAL.N_STOCK)                                    # the dead scene's stock scan exists on disk (seed mismatch with its manifest row)
    _real_fake_scan(tmp_path / "k" / "t2" / e2, FSEAL.N_T2)                                            # the E2-only scene needs its T2 scan (the derived scan is built from it)
    (tmp_path / "k" / "qa" / f"{e2}.json").write_text(json.dumps({"ok": False, "stock_ok": True, "t2_ok": False, "reasons": [E2_REASON]}))
    sm = json.loads((tmp_path / "k" / "summary.json").read_text())
    for s in (e2, f3, dead):
        sm["scenes"][s] = {**sm["scenes"]["s990000"], "in_both_list": False}
    sm["scenes"]["s990000"]["identity_exact"], sm["scenes"]["s990001"]["identity_exact"] = True, False
    sm["failures"] = {e2: [E2_REASON], f3: [E2_F3_REASON], dead: ["error_rows_stock: scene is marked dead", "t2_scan_present: render failed: seed mismatch", "error_rows_t2: scene is marked dead"]}
    sm["failure_detail"] = {e2: {"class": "e2_only", "stock_ok": True, "t2_ok": False, "dead": False}, f3: {"class": "e2_plus_other", "stock_ok": True, "t2_ok": False, "dead": False},
                            dead: {"class": "no_t2_scan", "stock_ok": False, "t2_ok": False, "dead": True}}
    sm["n_accepted_plate_confirm"] = 5
    (tmp_path / "k" / "summary.json").write_text(json.dumps(sm))
    (tmp_path / "k" / "e2.txt").write_text(f"{e2}\t26,29\n")
    a = Args(code=code, out=tmp_path / "k" / "o", ids=tmp_path / "k" / "ids.txt", stock_root=tmp_path / "k" / "stock", t2_root=tmp_path / "k" / "t2", summary=tmp_path / "k" / "summary.json",
             qa_dir=tmp_path / "k" / "qa", no_trees=True, min_n=2, e2only_list=tmp_path / "k" / "e2.txt")
    s = FSEAL.seal(a)
    chk = json.loads((tmp_path / "k" / "o" / "CHECK.json").read_text())
    assert chk["failure_classes"]["only_E2_near_plane_scenes"] == [e2] and chk["failure_classes"]["other"] == 2 and chk["e2only"]["problems"] == {}
    assert chk["s9"]["scenes"] == [e2, f3] and chk["s9"]["absent_with_t2_failure"] == 2 and chk["s9"]["triggered"] is True          # the dead scene is not a T2 failure
    assert s["lists"]["s9"]["n"] == 2 and dead not in (tmp_path / "k" / "o" / "lists" / "s9" / "T0.txt").read_text()
    meta = json.loads((tmp_path / "k" / "o" / "META.json").read_text())
    assert meta["scenes"]["s990000"]["identity_exact"] is True and meta["scenes"]["s990001"]["identity_exact"] is False


def test_s11_splits_the_scenes_by_bit_identical_versus_roundoff_only():
    scenes = [f"s{i}" for i in range(8)]
    items, sc = _rows(("BASE", "FROZEN1"), scenes, lambda a, s, g: {"ape": 10 + int(s[1:]) + (3 if a == "BASE" else 0)})
    for r in items:
        r["identity_exact"] = "True" if int(r["scene"][1:]) < 5 else "False"
    S = FS.sensitivity(FS.Rows(items, sc), 50)
    assert S["S11_identity_bit_exact_scenes"]["n_items"] == 10 and S["S11_identity_roundoff_only_scenes"]["n_items"] == 6
    assert S["S11_identity_bit_exact_scenes"]["paired"]["point"] == pytest.approx(-3.0)
    items0, sc0 = _rows(("BASE", "FROZEN1"), scenes, lambda a, s, g: {"ape": 10})                         # rows without the flag (DEV, old files): the rows are empty, nothing crashes
    S0 = FS.sensitivity(FS.Rows(items0, sc0), 50)
    assert S0["S11_identity_bit_exact_scenes"] == {} and S0["S11_identity_roundoff_only_scenes"] == {}
    assert "identity_exact" in FS.ITEM_FIELDS
