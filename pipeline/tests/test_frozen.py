"""FROZEN-1 (eval.frozen_*): constants agree with their studies, the dump / P8 / name-list plumbing, and the shipped-path kwargs (CPU, no GPU, no scan data)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from eval import frozen_config as C
from eval import frozen_gpu as G
from eval import frozen_run as R


def test_constants_match_their_studies():
    from eval import heat_field as HF
    assert C.HEAT_CFG == HF.CFG                                   # the heat field of the A1 study
    if C.A1_FROZEN_JSON.is_file():
        assert C.load_a1_cfg() == json.loads(C.A1_FROZEN_JSON.read_text())["A1"] == C.A1_CFG_DEFAULT
    assert C.P8_CFG == {"topk": "count"}                          # P8a
    assert C.A5["label"] == "C2.R.k5.K10.T0" and C.A5["shortlist_k"] == 10 and C.A5["views"] == 5 and C.A5["size_text"] is False
    from eval import name3d_embed as E
    assert C.A5["template"] == E.TEMPLATE
    from foodscan import segment
    assert set(C.AUX_PROMPTS) >= set(segment.CONTAINER_PROMPTS) | set(segment.CLUTTER_PROMPTS)
    from eval import samlift_dump as S
    assert set(C.AUX_PROMPTS) >= set(S.EXTRA_PROMPTS)
    assert (C.SAM_IMAGE_SIDE, C.SAM_MIN_THRESH, C.SAM_CAP) == (S.IMAGE_SIDE, 0.05, 60)


def test_arm_table():
    assert set(C.ARM_SPEC) == set(C.ARMS) | set(C.DIAG_ARMS) | {"STM_R"}
    assert C.ARM_SPEC["NAM8"] == ("T2", "frozen_n8b")
    assert C.ARM_SPEC["BASE"] == ("T0", "shipped") and C.ARM_SPEC["FROZEN1"] == ("T2", "frozen")
    assert C.ARM_SPEC["CAP"] == ("T2", "shipped") and C.ARM_SPEC["SEG"] == ("T0", "frozen")


def test_shipped_kw_is_the_plated_stack_without_the_learned_correction():
    kw = R.shipped_kw(True)
    assert kw["learned_correction"] is None
    assert kw["merge"] == "none" and kw["generic_prompt"] == "single food item"
    assert kw["volume"] == "auto" and kw["carve_hidden_model"] == "frac" and kw["pose_refine"] is True and kw["mass_rule"] == "envelope"
    assert "seg_mode" not in kw and "kcal_fallback" not in kw
    kw0 = R.shipped_kw(False)
    assert kw0["merge"] == "name" and "generic_prompt" not in kw0


def test_norm_and_prompts():
    assert C.norm_name("Chicken_Nugget  ") == "chicken nugget"
    p = C.sam_prompts(["Gyoza", "gyoza", "Sweet Potato"])
    assert p[:2] == ["food", "single food item"] and p.count("gyoza") == 1 and "sweet potato" in p and p[-1] == "food item"
    assert len(p) == len(set(p))


def test_defining_files_hashes():
    h = C.defining_files()
    assert "pipeline/eval/frozen_run.py" in h and h["pipeline/eval/frozen_run.py"] and len(h["pipeline/eval/frozen_run.py"]) == 64
    assert any(k.startswith("pipeline/foodscan/") for k in h)


class FakeBackend:
    """SAM 3 stand-in: prompt -> n detections with scores; masks are rectangles."""
    def __init__(self, table):
        self.table, self.calls = table, []

    def set_image(self, img):
        return img.size

    def detect(self, state, prompt):
        self.calls.append(prompt)
        w, h = state
        scores = np.array(self.table.get(prompt, []), np.float32)
        m = np.zeros((len(scores), h, w), bool)
        for i in range(len(scores)):
            m[i, 2 * i:2 * i + 3, :4] = True
        return m, scores


def _fake_scan(tmp: Path, n=3, size=(60, 40)) -> Path:
    (tmp / "rgb").mkdir(parents=True)
    for i in range(n):
        Image.fromarray(np.full((size[1], size[0], 3), 40 * i, np.uint8)).save(tmp / "rgb" / f"{i:06d}.jpg")
    return tmp


def test_dump_roundtrip_and_aliases(tmp_path):
    sd = _fake_scan(tmp_path / "scan")
    be = FakeBackend({"single food item": [0.9, 0.5], "apple": [0.8, 0.7, 0.3], "plate": [0.6]})
    prompts = C.sam_prompts(["apple"])
    out = tmp_path / "d.npz"
    G.dump_prompts(sd, prompts, out, be, {"x": 1})
    from foodscan.sam_replay import ReplayBackend
    rb = ReplayBackend(out)
    assert rb.idx["prompts"] == prompts and len(rb.idx["frames"]) == 3 and rb.idx["image_side"] == 1008
    m1, s1 = rb.detect(0, "food")
    m2, s2 = rb.detect(0, "single food item")
    assert np.array_equal(s1, s2) and np.array_equal(m1, m2) and np.allclose(s1, [0.9, 0.5])
    assert len(rb.detect(1, "apple")[1]) == 3 and len(rb.detect(2, "fork")[1]) == 0
    assert be.calls.count("single food item") == 3                # one generic call per frame for both keys; "food" itself is never sent to SAM
    assert "food" not in be.calls


def test_p8_keeps_the_top_k_per_name_and_leaves_the_rest(tmp_path):
    sd = _fake_scan(tmp_path / "scan", n=2)
    be = FakeBackend({"single food item": [0.9, 0.5], "apple": [0.8, 0.7, 0.3], "pear": [0.6, 0.55], "plate": [0.6]})
    a = tmp_path / "a.npz"
    G.dump_prompts(sd, C.sam_prompts(["apple", "pear"]), a, be)
    out = tmp_path / "p8.npz"
    info = R.build_p8_dump(a, None, out, ["apple", "pear"], {"apple": 2, "pear": 1})
    from foodscan.sam_replay import ReplayBackend
    rb = ReplayBackend(out)
    assert np.allclose(rb.detect(0, "apple")[1], [0.8, 0.7])      # k = 2
    assert np.allclose(rb.detect(0, "pear")[1], [0.6])            # k = 1
    assert np.allclose(rb.detect(1, "single food item")[1], [0.9, 0.5])   # generic untouched
    assert np.allclose(rb.detect(1, "food")[1], [0.9, 0.5]) and len(rb.detect(1, "plate")[1]) == 1
    assert info["frames"] == 2 and rb.idx["p8"] == {"topk": "count"}
    with pytest.raises(KeyError):
        R.build_p8_dump(a, None, tmp_path / "x.npz", ["apple", "kiwi"], {"apple": 1, "kiwi": 1})   # a name that no dump holds


def test_pass_b_names_are_found_in_the_second_dump(tmp_path):
    sd = _fake_scan(tmp_path / "scan", n=2)
    a, b = tmp_path / "a.npz", tmp_path / "b.npz"
    G.dump_prompts(sd, C.sam_prompts(["apple"]), a, FakeBackend({"single food item": [0.9], "apple": [0.5]}))
    G.dump_prompts(sd, ["kiwi"], b, FakeBackend({"kiwi": [0.7, 0.4]}))
    out = tmp_path / "p8.npz"
    R.build_p8_dump(a, b, out, ["apple", "kiwi"], {"apple": 1, "kiwi": 1})
    from foodscan.sam_replay import ReplayBackend
    rb = ReplayBackend(out)
    assert np.allclose(rb.detect(0, "kiwi")[1], [0.7]) and np.allclose(rb.detect(0, "apple")[1], [0.5])


def test_a5_name_list_order_counts_and_normalisation(tmp_path):
    (tmp_path / "a5" / "T2").mkdir(parents=True)
    (tmp_path / "a5" / "T2" / "names.json").write_text(json.dumps({"s1": {"3": "Gyoza", "1": "chicken nugget", "2": "gyoza", "4": None, "_errors": ["x"]}}))
    names, counts, per = R.a5_name_list(tmp_path, "T2", "s1")
    assert names == ["chicken nugget", "gyoza"] and counts == {"chicken nugget": 1, "gyoza": 2} and set(per) == {"1", "2", "3", "4"}
    assert R.a5_name_list(tmp_path, "T2", "missing") == ([], {}, {})


def test_read_units(tmp_path):
    (tmp_path / "lists").mkdir()
    (tmp_path / "lists" / "T2.txt").write_text("segbench\t/x/s1\n\nsegbench\t/x/s2\n")
    u = G.read_units(tmp_path, ["T2"])
    assert [(c, s, p.name) for c, s, p in u] == [("T2", "segbench", "s1"), ("T2", "segbench", "s2")]


def test_patched_shipped_restores_everything():
    from foodscan import main as M
    from foodscan import naming, nutrition, run_meal, segment
    before = (run_meal.run, naming.name_scan, segment.Sam3ImageBackend, M.PLATED_STACK, M._learned_record, nutrition.Nutrition.lookup)
    with R.patched_shipped(lambda frames, *a, **k: [{"name": "x"}], None):
        assert M.PLATED_STACK["learned_correction"] is None and naming.name_scan([1]) == [{"name": "x"}]
        with pytest.raises(R._Offline):
            nutrition.Nutrition.lookup(None, "x")
    after = (run_meal.run, naming.name_scan, segment.Sam3ImageBackend, M.PLATED_STACK, M._learned_record, nutrition.Nutrition.lookup)
    assert before == after


def test_scene_limit_raises_and_restores():
    import time
    with pytest.raises(C.SceneTimeout):
        with C.scene_limit(0.2):
            time.sleep(2)
    with C.scene_limit(5):
        pass            # does not fire


def test_n8b_name_list_uses_prompt_names_and_count_one(tmp_path):
    (tmp_path / "names8b" / "T2").mkdir(parents=True)
    (tmp_path / "names8b" / "T2" / "s1.json").write_text(json.dumps({"names": ["Gyoza", "food", "gyoza", "Chicken_Nugget"]}))
    names, counts = R.n8b_name_list(tmp_path, "T2", "s1")
    assert names == ["gyoza", "chicken nugget"] and counts == {"gyoza": 1, "chicken nugget": 1}
    assert R.n8b_name_list(tmp_path, "T2", "none") == ([], {})


def test_verify_detects_a_changed_file(tmp_path):
    h = C.defining_files()
    seal = tmp_path / "seal.json"
    seal.write_text(json.dumps({"files": h}))
    assert C.verify(str(seal)) == 0
    h["pipeline/eval/frozen_config.py"] = "0" * 64
    seal.write_text(json.dumps({"files": h}))
    assert C.verify(str(seal)) == 1


def test_reprice_renames_and_reprices_with_the_kind_of_the_new_name():
    from foodscan.density_table import default_table
    try:
        default_table()
    except Exception:                                                                           # noqa: BLE001
        pytest.skip("density tables (gitignored data/) not present")
    res = {"status": "ok", "items": [{"id": 1, "name": "pile of stuff", "kind": "pile", "volume_ml": 100.0, "volume_envelope_ml": 130.0, "mass_volume_ml": 100.0, "footprint_cm2": 40.0,
                                      "height_mm": 30.0, "mass_g": 50.0, "kcal": 1.0, "warnings": []}]}
    raw = {"items": [{"id": 1, "volume_carved_ml": 100.0}]}
    R._reprice(res, raw, {1: [("kiwi", 1.0)]})
    it = res["items"][0]
    assert it["name"] == "kiwi" and it["name_shipped"] == "pile of stuff" and it["name_source"] == "A1"
    assert it["kind"] == "single" and it["mass_volume_ml"] == pytest.approx(128.0)      # carved x ENVELOPE_RATIO['single'] (volume.carved_mass_volume)
    assert it["volume_ml"] == 100.0 and it["mass_g"] > 0 and it["kcal"] > 0               # the volume is untouched, mass and kcal follow the new name
    assert res["totals"]["kcal"] == pytest.approx(it["kcal"])
    R._reprice(res, raw, {})                                                              # no assignment: the item keeps its name
    assert res["items"][0]["name"] == "kiwi"
