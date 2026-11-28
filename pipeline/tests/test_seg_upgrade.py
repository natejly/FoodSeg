"""Seg-upgrade Task 1: arms vs main.SETTINGS, the split combiner, lora_mode, and the new scorer metrics."""
import json
import sys
import types

import numpy as np
import pytest

from foodscan import main as fm
from foodscan import segment
from eval.seg_upgrade import arms

H, W = 40, 60
KW = dict(min_frac=0.25, min_px=20, iou_same=0.7)


def inst(x0, x1, y0=5, y1=25, score=0.9, prompt="food"):
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    return {"mask": m, "score": score, "prompt": prompt}


# ---------------------------------------------------------------- C0 is the main path
def test_c0_matches_main_settings(monkeypatch, tmp_path):
    c0 = arms.ARMS["C0"]
    for k in arms.SEG_FIELDS:
        assert c0[k] == fm.SETTINGS[k], k
    assert c0["generic"] == segment.FOOD and c0["adapter"] == "none"
    # what main.run really hands to run_meal.run (non-oracle path)
    from foodscan import run_meal
    seen = {}

    class Stop(Exception):
        pass

    def fake(scan, **kw):
        seen.update(kw)
        raise Stop

    monkeypatch.setattr(run_meal, "run", fake)
    (tmp_path / "meta.json").write_text("{}")
    with pytest.raises(Stop):
        fm.run(tmp_path, tmp_path / "out")
    for k in ("seg_mode", "linker", "merge", "partition"):
        assert seen[k] == c0[k], k
    assert seen["segment"] is True and seen["vlm_names"] is True


def test_arm_table_shape():
    assert list(arms.ARMS) == ["C0", "C1", "C2", "C3", "C4", "C4m"]
    assert arms.ARMS["C1"]["generic"] == "single food item" and arms.ARMS["C1"]["merge"] == "none"
    assert arms.ARMS["C2"]["merge"] == "name" and arms.ARMS["C3"]["adapter"] == "all"
    assert arms.ARMS["C4"]["adapter"] == "split" and arms.ARMS["C4m"]["merge"] == "name"
    assert arms.dump_key("C0") == ("food", "stock") and arms.dump_key("C3") == ("single", "lora") and arms.dump_key("C4m") == ("single", "split")


# ---------------------------------------------------------------- combiner
def test_combine_keeps_clean_stock_mask():
    s = inst(10, 40)                                   # 30 x 20 = 600 px
    frags = [inst(10, 18, prompt="a"), inst(30, 38, prompt="a")]      # 160 px each = 0.27... shrink below
    frags = [inst(10, 14), inst(30, 34)]               # 80 px each = 0.13 of 600
    out = segment.combine_split([s], frags, **KW)
    assert len(out) == 1 and out[0] is s


def test_combine_splits_multi_item_mask():
    s = inst(10, 50)                                   # 800 px
    a, b = inst(10, 28, score=0.8), inst(32, 50, score=0.7)            # 360 px each = 0.45
    out = segment.combine_split([s], [a, b], **KW)
    assert len(out) == 2 and all(o is not s for o in out) and {id(o) for o in out} == {id(a), id(b)}
    assert [o["score"] for o in out] == [0.8, 0.7]


def test_combine_adds_missed_instance():
    s = inst(2, 12)
    extra = inst(40, 55)
    out = segment.combine_split([s], [extra], **KW)
    assert len(out) == 2 and {id(o) for o in out} == {id(s), id(extra)}
    tiny = inst(40, 42, y0=5, y1=7)                    # 4 px < min_px: not added
    out = segment.combine_split([s], [tiny], **KW)
    assert len(out) == 1 and out[0] is s


def test_combine_no_duplicates():
    s1, s2 = inst(2, 20), inst(30, 50)
    c1, c2 = inst(2, 19, score=0.95), inst(31, 50, score=0.92)         # near copies of s1, s2 (IoU ~0.9), scored higher
    new = inst(21, 29, y0=30, y1=38, score=0.5)                      # a genuinely missed object
    out = segment.combine_split([s1, s2], [c1, c2, new], **KW)
    assert {id(o) for o in out} == {id(s1), id(s2), id(new)}          # stock kept, copies dropped, new one added
    ms = [o["mask"] for o in out]
    for i in range(3):
        for j in range(i + 1, 3):
            assert (ms[i] & ms[j]).sum() / (ms[i] | ms[j]).sum() < KW["iou_same"]
    # without the same-object rule c1 alone would be a lone fragment: still no extra instance
    assert len(segment.combine_split([s1], [c1], min_frac=0.25, min_px=20, iou_same=0.99)) == 1


def test_combine_order_independent_with_home_tie():
    s1, s2 = inst(10, 20, score=0.9), inst(20, 30, score=0.8)         # equal area
    a1 = inst(15, 25, score=0.7)                                       # overlaps both stock masks equally -> home = higher stock score (s1)
    a2 = inst(10, 15, score=0.6)
    stats = {}
    ref = segment.combine_split([s1, s2], [a1, a2], stats=stats, **KW)
    assert stats["home_ties"] == 1 and {id(o) for o in ref} == {id(a1), id(a2), id(s2)}
    import itertools
    for ps in itertools.permutations([s1, s2]):
        for pl in itertools.permutations([a1, a2]):
            out = segment.combine_split(list(ps), list(pl), **KW)
            assert [id(o) for o in out] == [id(o) for o in ref]


def test_live_backend_applies_score_floor(monkeypatch):
    built = []
    _fake_sam3(monkeypatch, built)
    monkeypatch.setattr(segment, "load_adapter", lambda m, c: 1)
    assert segment.SPLIT_DEFAULT["min_score"] == segment.NAME_THRESH
    b = segment.Sam3ImageBackend(device="cpu", lora_ckpt="a.pt", lora_mode="split", split_kw=KW)    # KW has no min_score: the default floor must apply
    s, a1, a2 = inst(10, 50), inst(10, 28, score=0.8), inst(32, 50, score=0.1)    # a2 would complete a split but is below the floor
    st = lambda *xs: (np.stack([x["mask"] for x in xs]), np.array([x["score"] for x in xs], np.float32))   # noqa: E731
    b.stock = types.SimpleNamespace(set_image=lambda img: "S", detect=lambda state, p: st(s))
    b.lora = types.SimpleNamespace(set_image=lambda img: "L", detect=lambda state, p: st(a1, a2))
    m, sc = b.detect(b.set_image(object()), "food")
    assert len(sc) == 1 and np.array_equal(m[0], s["mask"])
    from eval.seg_upgrade import combine_dump
    import inspect
    assert inspect.signature(combine_dump.combine_scene).parameters["min_score"].default == segment.SPLIT_DEFAULT["min_score"]


def test_combine_same_object_blocks_split():
    s = inst(10, 50)
    big, piece = inst(10, 48), inst(20, 40, y0=5, y1=15)     # big is the same object, piece is sizeable
    out = segment.combine_split([s], [big, piece], **KW)
    assert len(out) == 1 and out[0] is s


def test_combine_empty_lists_and_order():
    s1, s2 = inst(2, 10, score=0.4), inst(20, 30, score=0.9)
    out = segment.combine_split([s1, s2], [], **KW)
    assert out[0] is s2 and out[1] is s1       # highest score first, like the backend
    assert segment.combine_split([], [], **KW) == []


def test_combine_arrays_roundtrip_and_aux_passthrough():
    s, a, b = inst(10, 50), inst(10, 28), inst(32, 50)
    st = lambda *xs: (np.stack([x["mask"] for x in xs]), np.array([x["score"] for x in xs], np.float32))   # noqa: E731
    m, sc = segment.combine_split_arrays(*st(s), *st(a, b), prompt="food", **KW)
    assert m.shape == (2, H, W) and m.dtype == bool and sc.dtype == np.float32
    m2, sc2 = segment.combine_split_arrays(*st(s), *st(a, b), prompt="plate", **KW)    # aux prompts: stock only
    assert m2.shape[0] == 1 and np.array_equal(m2[0], s["mask"])
    e = segment.combine_split_arrays(np.zeros((0, H, W), bool), np.zeros(0, np.float32), np.zeros((0, H, W), bool), np.zeros(0, np.float32), prompt="food", **KW)
    assert e[0].shape == (0, H, W)


# ---------------------------------------------------------------- lora_mode
def _fake_sam3(monkeypatch, built):
    model = types.SimpleNamespace(backbone=types.SimpleNamespace(half=lambda: None), to=lambda d: model)

    def build(**kw):
        built.append(kw)
        return model

    sm = types.ModuleType("sam3.model_builder")
    sm.build_sam3_image_model = build
    sp = types.ModuleType("sam3.model.sam3_image_processor")
    sp.Sam3Processor = lambda m, device, confidence_threshold: types.SimpleNamespace()
    for n, mod in [("sam3", types.ModuleType("sam3")), ("sam3.model", types.ModuleType("sam3.model")),
                   ("sam3.model_builder", sm), ("sam3.model.sam3_image_processor", sp)]:
        monkeypatch.setitem(sys.modules, n, mod)


def test_lora_mode_all_unchanged(monkeypatch):
    built, merged = [], []
    _fake_sam3(monkeypatch, built)
    monkeypatch.setattr(segment, "load_adapter", lambda m, c: merged.append(c) or 7)
    b = segment.Sam3ImageBackend(device="cpu")
    assert built == [{"device": "cpu"}] and merged == [] and b.lora_modules == 0 and b.lora_mode == "all" and not hasattr(b, "stock")
    b = segment.Sam3ImageBackend(device="cpu", lora_ckpt="a.pt", lora_mode="all")
    assert merged == ["a.pt"] and b.lora_modules == 7 and len(built) == 2


def test_lora_mode_split_builds_two_models_and_combines(monkeypatch):
    built, merged = [], []
    _fake_sam3(monkeypatch, built)
    monkeypatch.setattr(segment, "load_adapter", lambda m, c: merged.append(c) or 3)
    with pytest.raises(ValueError):
        segment.Sam3ImageBackend(device="cpu", lora_mode="split")                   # needs an adapter
    with pytest.raises(ValueError):
        segment.Sam3ImageBackend(device="cpu", lora_mode="nope")
    b = segment.Sam3ImageBackend(device="cpu", lora_ckpt="a.pt", lora_mode="split", split_kw=KW)
    assert len(built) == 2 and merged == ["a.pt"] and b.lora_modules == 3
    s, a1, a2 = inst(10, 50), inst(10, 28), inst(32, 50)
    st = lambda *xs: (np.stack([x["mask"] for x in xs]), np.array([x["score"] for x in xs], np.float32))   # noqa: E731
    b.stock = types.SimpleNamespace(set_image=lambda img: "S", detect=lambda state, p: st(s))
    b.lora = types.SimpleNamespace(set_image=lambda img: "L", detect=lambda state, p: st(a1, a2))
    state = b.set_image(object())
    assert state == ("S", "L")
    m, sc = b.detect(state, "food")
    em, es = segment.combine_split_arrays(*st(s), *st(a1, a2), prompt="food", **KW)
    assert np.array_equal(m, em) and np.array_equal(sc, es) and len(sc) == 2
    pm, _ = b.detect(state, "plate")
    assert len(pm) == 1                                                             # aux prompt stays stock


# ---------------------------------------------------------------- scorer metrics
def test_extra_items_counts_orphans():
    from eval.sam3_lora.score import extra_items
    from tests.test_sam3_lora_score import run_json
    j = run_json("a")
    assert extra_items(j) == 0
    j["items"].append({"id": 9, "volume_ml": 5.0})
    j["gt_match"]["items"]["9"] = {"n_gt": 0, "gt_ids": [], "target_ml": 0.0}
    assert extra_items(j) == 1
    j["items"].append({"id": 10, "volume_ml": 5.0})                                  # kept item the matcher never saw: still an orphan
    assert extra_items(j) == 2


def test_extra_items_per_scene_in_score(tmp_path, monkeypatch):
    from tests.test_sam3_lora_score import build
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"), scenes=("a",))
    f = runs / "lora/dev/a.json"
    j = json.loads(f.read_text())
    j["items"].append({"id": 9, "volume_ml": 5.0})
    j["gt_match"]["items"]["9"] = {"n_gt": 0, "gt_ids": [], "target_ml": 0.0}
    f.write_text(json.dumps(j))
    r = score(runs, ov, lst, ["dev"], "stock", "lora")
    assert r["stock"]["extra_items_per_scene"] == 0.0 and r["lora"]["extra_items_per_scene"] == 1.0
    assert r["paired_extra_items_lora_minus_stock"][0] == 1.0


def test_mean_capped_diff_caps_at_100():
    from eval.sam3_lora.score import boot_mean
    sc = np.array(["a", "a", "b"], object)
    arm = np.array([250.0, 10.0, 30.0])
    ref = np.array([20.0, 10.0, 30.0])
    d, lo, hi = boot_mean(sc, arm, ref, n=50, seed=0, cap=100.0)
    assert d == pytest.approx(((100 - 20) + 0 + 0) / 3)


def test_mean_capped_diff_in_score_json(tmp_path, monkeypatch):
    from tests.test_sam3_lora_score import build
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"))
    r = score(runs, ov, lst, ["dev"], "stock", "lora")
    assert r["paired_mean_capped_lora_minus_stock"] == [0.0, 0.0, 0.0] and r["paired_own_item_rate_lora_minus_stock"][0] == 0.0
    assert r["stock"]["own_item_rate"] == pytest.approx(1 / 3)          # per scene: GT 3 is own, GT 1 and 2 share a kept item


GOLDEN = {"bootstrap": {"n_boot": 20, "seed": 0}, "expected_scenes": 3, "merged_share_delta_pp": 0.0, "paired_group_lora_minus_stock": [0.0, 0.0, 0.0],
          "paired_items": 9, "paired_strict_lora_minus_stock": [0.0, 0.0, 0.0]}
GOLDEN_ARM = {"dish_total_median_ape": [3.3333333333333437] * 3, "errors": 0, "group": [5.000000000000004] * 3, "merged_share_pct": 66.66666666666667,
              "missed_pct": 33.333333333333336, "n_gt": 9, "n_gt_scored": 9, "prop": [0.0] * 3, "scenes": 3, "strict": [66.66666666666667] * 3,
              "strict_pred": [38.33333333333334] * 3}


def test_existing_strict_outputs_unchanged(tmp_path, monkeypatch):
    from tests.test_sam3_lora_score import build
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"))
    r = score(runs, ov, lst, ["dev"], "stock", "lora")
    for k, v in GOLDEN.items():
        assert r[k] == v, k
    for a in ("stock", "lora"):
        for k, v in GOLDEN_ARM.items():
            assert r[a][k] == v, (a, k)


# ---------------------------------------------------------------- compare + CPU combine
def test_compare_keys_and_generic_guard(tmp_path, monkeypatch):
    from tests.test_sam3_lora_score import build
    from eval.seg_upgrade.compare import compare
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = build(tmp_path, arms=("A", "B"))
    r = compare(runs, ov, lst, ["dev"], "A", "B")
    for k in ("own_item_rate_diff", "paired_median_diff", "mean_capped_diff", "extra_items_per_scene", "dish_total_median"):
        assert k in r
    assert len(r["mean_capped_diff"]) == 3 and set(r["extra_items_per_scene"]) == {"A", "B", "diff"}
    meta = {"C0": {"generic_prompt": "single food item"}, "C1": {"generic_prompt": "single food item"}}
    runs, ov, lst = build(tmp_path / "x", arms=("C0", "C1"), meta=meta)
    with pytest.raises(ValueError, match="generic prompt"):
        compare(runs, ov, lst, ["dev"], "C0", "C1")


def test_combine_dump_matches_combine_split(tmp_path):
    from eval.seg_upgrade.combine_dump import combine_scene
    from foodscan.sam_replay import ReplayBackend, save_dump
    s, a, b, tiny = inst(10, 50), inst(10, 28, score=0.8), inst(32, 50, score=0.7), inst(2, 4, y0=30, y1=32)
    st = lambda *xs: (np.stack([x["mask"] for x in xs]), np.array([x["score"] for x in xs], np.float32))   # noqa: E731
    none = (np.zeros((0, H, W), bool), np.zeros(0, np.float32))
    meta = {"git_commit": "c", "numerics": {"t": 1}, "weights_sha256": "w", "generic_prompt": "single food item"}
    save_dump(tmp_path / "s.npz", ["food", "plate"], [{"food": st(s), "plate": st(s)}], {**meta, "mask_source": "sam3", "arm": "stock"})
    save_dump(tmp_path / "l.npz", ["food", "plate"], [{"food": st(a, b, tiny), "plate": st(a, b)}], {**meta, "mask_source": "sam3_lora", "arm": "lora", "adapter_sha256": "ad", "lora_modules": 3, "adapter": "x"})
    params = {"min_frac": 0.25, "min_px": 20, "iou_same": 0.7}
    cnt = combine_scene(tmp_path / "s.npz", tmp_path / "l.npz", tmp_path / "o.npz", params)
    rb = ReplayBackend(tmp_path / "o.npz")
    m, sc = rb.detect(0, "food")
    assert len(sc) == 2 and np.allclose(sc, [0.8, 0.7]) and cnt == {"stock_kept": 0, "stock_split": 1, "lora_out": 2, "home_ties": 0}   # tiny (4 px) is not added; a, b replace s
    assert len(rb.detect(0, "plate")[1]) == 1                                  # aux prompt untouched
    assert rb.idx["mask_source"] == "sam3_lora" and rb.idx["adapter_sha256"] == "ad" and rb.idx["arm"] == "split" and rb.idx["git_commit"] == "c"
    save_dump(tmp_path / "bad.npz", ["food", "plate"], [{"food": st(s), "plate": st(s)}], {**meta, "git_commit": "other", "mask_source": "sam3", "arm": "stock"})
    with pytest.raises(ValueError, match="git_commit"):
        combine_scene(tmp_path / "bad.npz", tmp_path / "l.npz", tmp_path / "o2.npz", params)


# ---------------------------------------------------------------- freeze rule
def test_freeze_rule():
    from eval.seg_upgrade.freeze_cand import freeze, grid_pick
    s = lambda own, extra, mcd, strict: {"own": own, "extra": extra, "mcd_c1": mcd, "strict": strict}   # noqa: E731
    summ = {"C1": s(0.80, 1.0, 0.0, 30), "C2": s(0.795, 1.0, 0.2, 29), "C3": s(0.90, 1.1, 0.5, 28), "C4": s(0.88, 1.0, 1.01, 27), "C4m": s(0.86, 2.0, 0.0, 26)}
    pick, ok, _ = freeze(summ, 1.0)
    assert ok == ["C1", "C2", "C3"] and pick == "C3"                      # C4 fails guard 1 (+1.01), C4m fails guard 2 (extra 2.0 > 1.25)
    summ["C3"] = s(0.803, 1.0, 0.5, 28); summ["C2"] = s(0.799, 1.0, 0.2, 29)                                   # now C1 / C2 / C3 within 0.5 pt: adapter-free preferred, lower strict median
    assert freeze(summ, 1.0)[0] == "C2"
    assert freeze({"C1": s(0.8, 5.0, 0.0, 30)}, 1.0)[0] == "C1" and freeze({"C1": s(0.8, 5.0, 0.0, 30)}, 1.0)[1] == []      # none survive -> C1
    g = {"g1": s(0.90, 1.0, 0.9, 0), "g2": s(0.897, 1.0, -0.3, 0), "g3": s(0.95, 1.0, 1.2, 0), "g4": s(0.95, 9.0, 0.0, 0)}
    assert grid_pick(g, 1.0)[0] == "g2"                                   # g3, g4 fail guards; g1 and g2 within 0.5 pt, lower mcd wins


# ---------------------------------------------------------------- pinned signs, extras on several scenes
def _asym(tmp_path):
    from tests.test_sam3_lora_score import META
    runs, ovr = tmp_path / "runs", tmp_path / "ov"
    g = lambda i, v, o, sc=True: {"id": i, "name": "x", "scored": sc, "volume_ml": v, "status": "matched", "owner": o, "touch": 0.0}   # noqa: E731
    extra = {"a": [7, 8], "b": [9], "c": []}
    for sc_name in "abc":
        # arm A: kept item 1 swallows GT 1 and 2 (merged blob), item 2 = GT 3          -> strict APE 66.7 / 100 / 10, own 1/3
        ja = {"scene": sc_name, "items": [{"id": 1, "volume_ml": 100.0}, {"id": 2, "volume_ml": 55.0}], "gt_match": {
            "gt_items": [g(1, 60, 1), g(2, 40, 1), g(3, 50, 2)], "scored_total_ml": 150.0,
            "items": {"1": {"n_gt": 2, "gt_ids": [1, 2], "target_ml": 100.0}, "2": {"n_gt": 1, "gt_ids": [3], "target_ml": 50.0}}}}
        # arm B: three clean items, exact volumes                                         -> APE 0 / 0 / 0, own 1; extra kept items per scene a:2 b:1 c:0
        gts = [g(1, 60, 1), g(2, 40, 2), g(3, 50, 3)]
        items = [{"id": 1, "volume_ml": 60.0}, {"id": 2, "volume_ml": 40.0}, {"id": 3, "volume_ml": 50.0}]
        gm = {"1": {"n_gt": 1, "gt_ids": [1], "target_ml": 60.0}, "2": {"n_gt": 1, "gt_ids": [2], "target_ml": 40.0}, "3": {"n_gt": 1, "gt_ids": [3], "target_ml": 50.0}}
        for e in extra[sc_name]:
            items.append({"id": e, "volume_ml": 5.0})
            gm[str(e)] = {"n_gt": 0, "gt_ids": [], "target_ml": 0.0}
        if sc_name == "b":       # kept item 9 owns only an UNSCORED GT item: an extra for the harness, not for the no-owner count
            gts.append(g(4, 1, 9, sc=False))
        jb = {"scene": sc_name, "items": items, "gt_match": {"gt_items": gts, "scored_total_ml": 150.0, "items": gm}}
        for arm, j, cnt in (("A", ja, {"1,1": 50, "2,1": 50, "3,2": 40}), ("B", jb, {"1,1": 50, "2,2": 40, "3,3": 40})):
            for root, body in ((runs, {**j, **META, "arm": arm}), (ovr, {"cnt": cnt})):
                f = root / arm / "dev" / f"{sc_name}.json"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(body))
    lst = tmp_path / "list.txt"
    lst.write_text("".join(f"dev\t/x/{c}\n" for c in "abc"))
    return runs, ovr, lst


def test_compare_signs_and_extras_pinned(tmp_path, monkeypatch):
    from eval.seg_upgrade.compare import compare
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = _asym(tmp_path)
    r = compare(runs, ov, lst, ["dev"], "A", "B")                      # differences are B - A
    assert r["paired_median_diff"][0] == pytest.approx(0.0 - 66.6667, abs=1e-3)
    assert r["mean_capped_diff"][0] == pytest.approx(-(66.6667 + 100 + 10) / 3, abs=1e-3)
    assert r["own_item_rate_diff"][0] == pytest.approx(1.0 - 1 / 3)
    assert r["own_item_rate"] == {"A": pytest.approx(1 / 3), "B": 1.0}
    assert r["extra_items_per_scene"]["B"] == pytest.approx(1.0)        # (2 + 1 + 0) / 3 scenes: a sum would give 3
    assert r["extra_items_per_scene"]["A"] == 0.0 and r["extra_items_per_scene"]["diff"][0] == pytest.approx(1.0)
    assert r["extra_items_no_owner_per_scene"]["B"] == pytest.approx(2 / 3)      # item 9 owns an unscored GT item: not counted
    rr = compare(runs, ov, lst, ["dev"], "B", "A")
    assert rr["mean_capped_diff"][0] == pytest.approx(+(66.6667 + 100 + 10) / 3, abs=1e-3) and rr["own_item_rate_diff"][0] < 0


def test_freeze_cand_missing_compare_file_is_error(tmp_path):
    from eval.seg_upgrade.freeze_cand import load
    base = {"own_item_rate": {"C1": 0.8, "C0": 0.7, "C2": 0.8}, "extra_items_per_scene": {"C1": 1.0, "C0": 1.0, "C2": 1.0}, "strict_median": {"C1": [30], "C2": [29]},
            "mean_capped_diff": [0.1]}
    (tmp_path / "cmp_C1_vs_C0.json").write_text(json.dumps(base))
    (tmp_path / "cmp_C2_vs_C1.json").write_text(json.dumps(base))
    with pytest.raises(FileNotFoundError, match="C2"):
        load(tmp_path, ["C2"])                                          # vs_C0 missing
    (tmp_path / "cmp_C2_vs_C0.json").write_text(json.dumps(base))
    assert load(tmp_path, ["C2"])[0]["C2"]["own"] == 0.8
    with pytest.raises(FileNotFoundError, match="C3"):
        load(tmp_path, ["C3"], need_c0=False)


# ---------------------------------------------------------------- fix round 2: provenance, freeze call-site, dump_diff
def _prov_build(tmp_path, arms, metas):
    from tests.test_sam3_lora_score import build
    return build(tmp_path, arms=arms, meta=metas)


def test_arms_with_different_replay_commit_raise(tmp_path, monkeypatch):
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = _prov_build(tmp_path, ("A", "B"), {"B": {"replay_commit": "other"}})
    with pytest.raises(ValueError, match="replay_commit"):
        score(runs, ov, lst, ["dev"], "A", "B")


def test_split_arm_needs_combine_commit(tmp_path, monkeypatch):
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = _prov_build(tmp_path, ("A", "B"), {"B": {"arm_override": 1}})
    # rows of arm B claim to be a combined arm (set after build: build() overwrites "arm" with the variant name)
    for f in (runs / "B/dev").glob("*.json"):
        j = json.loads(f.read_text())
        j["arm"] = "split"
        f.write_text(json.dumps(j))
    with pytest.raises(ValueError, match="combine_commit"):
        score(runs, ov, lst, ["dev"], "A", "B")
    for f in (runs / "B/dev").glob("*.json"):
        j = json.loads(f.read_text())
        j["combine_commit"] = "cc"
        f.write_text(json.dumps(j))
    r = score(runs, ov, lst, ["dev"], "A", "B")
    assert r["B"]["meta"]["combine_commit"] == "cc" and r["A"]["meta"]["replay_commit"] == "rc0ffee"


def test_legacy_row_without_replay_commit_raises(tmp_path, monkeypatch):
    from eval.sam3_lora.score import score
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)
    runs, ov, lst = _prov_build(tmp_path, ("A",), {})
    for f in (runs / "A/dev").glob("*.json"):
        j = json.loads(f.read_text())
        del j["replay_commit"]
        f.write_text(json.dumps(j))
    with pytest.raises(ValueError, match="replay_commit"):
        score(runs, ov, lst, ["dev"], "A")


def test_combine_commit_never_none(monkeypatch):
    from eval.seg_upgrade import combine_dump
    from eval import samlift_run
    monkeypatch.setattr(samlift_run, "replay_commit", lambda: None)
    with pytest.raises(RuntimeError, match="commit"):
        combine_dump.combine_commit()
    monkeypatch.setenv("SAM3_LORA_COMMIT", "abc")
    monkeypatch.undo()
    monkeypatch.setenv("SAM3_LORA_COMMIT", "abc")
    assert combine_dump.combine_commit() == "abc"


def test_score_passes_set_name_to_freeze(tmp_path):
    from eval.sam3_lora.score import score
    from tests.test_sam3_lora_score import build
    runs, ov, lst = build(tmp_path, sets=("v6h",))
    v5 = tmp_path / "v5.json"
    v5.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa"}))            # legacy marker, no "set" = v5h
    with pytest.raises(ValueError, match="not 'v6h'"):
        score(runs, ov, lst, ["v6h"], "stock", freeze=v5)
    runs, ov, lst = build(tmp_path / "x", sets=("v5h",))
    v6 = tmp_path / "v6.json"
    v6.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa", "set": "v6h"}))
    with pytest.raises(ValueError, match="not 'v5h'"):
        score(runs, ov, lst, ["v5h"], "stock", freeze=v6)


def test_dump_diff(tmp_path):
    from eval.seg_upgrade.dump_diff import diff
    from foodscan.sam_replay import save_dump
    s = inst(10, 30)
    st = lambda *xs: (np.stack([x["mask"] for x in xs]), np.array([x["score"] for x in xs], np.float32))   # noqa: E731
    for d in ("a", "b"):
        (tmp_path / d / "g").mkdir(parents=True)
        save_dump(tmp_path / d / "g/s1.npz", ["food"], [{"food": st(s)}])
    assert diff(tmp_path / "a", tmp_path / "b") == []
    save_dump(tmp_path / "b/g/s1.npz", ["food"], [{"food": st(inst(10, 31))}])
    assert len(diff(tmp_path / "a", tmp_path / "b")) == 1
    save_dump(tmp_path / "a/g/s2.npz", ["food"], [{"food": st(s)}])                  # missing on one side: a difference, not a crash
    save_dump(tmp_path / "b/g/s3.npz", ["food"], [{"food": st(s)}])
    out = diff(tmp_path / "a", tmp_path / "b")
    assert len(out) == 3 and any("only in A" in o for o in out) and any("only in B" in o for o in out)
