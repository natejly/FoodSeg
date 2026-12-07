"""eval.fullplates_layer (docs/FULL_PLATES.md, stage 3): the rows of the stage, the layer and shell functions, the grids and the tie order, the fold builder and the fit loop, the selection rule, the success
condition and the four guards, the transfer check, and, on the committed rows and outputs, the identity gate, the row counts and the number check of the document.

`test_unit_*` run on hand-made numbers only (the mutation check of results/fullplates/stage3/mutants.json runs these); `test_data_*` read the committed files of results/fullplates/stage3/.
`FULLPLATES_LAYER_FILE=<path>` loads that file instead of the module (the mutation harness, pipeline/tools/fullplates_layer_mutants.py).
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import fullplates_blend as FB  # noqa: E402
from eval import size_policy as SP  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402


def _load_module():
    p = os.environ.get("FULLPLATES_LAYER_FILE")
    if p:
        spec = importlib.util.spec_from_file_location("eval.fullplates_layer", p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["eval.fullplates_layer"] = mod
        spec.loader.exec_module(mod)
        return mod
    from eval import fullplates_layer
    return fullplates_layer


FL = _load_module()
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/stage3"
PLANNER = Path("/home/nate/data/foodseg_main/fullplates")


# ------------------------------------------------------------------ helpers
def slim_toy(n: int = 6) -> pd.DataFrame:
    """A frame with every column of stage 1's slim file (the values are placeholders, not used by the rows stage), in the order of SLIM_COLS."""
    d = {}
    for c in FB.SLIM_COLS:
        d[c] = np.arange(n, dtype=float) + 1.0
    d["celltag"] = ["A_T2_ip"] * 3 + ["B_T2_ip"] * 3
    d["scene"] = ["s1", "s1", "s2", "s3", "s3", "s3"]
    d["item_id"] = [1, 2, 1, 1, 2, 3]
    for c in ("set", "capture", "sensor", "family", "category", "name", "recipe"):
        d[c] = ["x"] * n
    d["hold"] = [0] * n
    d["scored"] = [True] * n
    d["n_gt"] = [1] * n
    d["dual_path_plane"] = [0] * n
    return pd.DataFrame(d)[list(FB.SLIM_COLS)]


def src_toy() -> pd.DataFrame:
    """Source rows in another order than the slim rows, with one extra row that no slim row asks for."""
    return pd.DataFrame({"celltag": ["B_T2_ip", "A_T2_ip", "B_T2_ip", "B_T2_ip", "A_T2_ip", "A_T2_ip", "A_T2_ip"], "scene": ["s3", "s1", "s3", "s3", "s2", "s1", "s9"],
                         "item_id": [3, 2, 1, 2, 1, 1, 1], "dual_sigma_mm": [7.0, 4.0, 7.0, 7.0, 5.0, 4.0, 9.0], "dual_interface_cm2": [30.0, 20.0, 10.0, 25.0, 15.0, 12.0, 1.0]})


def write_slim(df: pd.DataFrame, path: Path) -> str:
    text = df.to_csv(index=False)
    path.write_bytes(FL.gz_bytes(text))
    return text


# ------------------------------------------------------------------ rows stage
def test_unit_merge_appends_the_two_columns_after_touch_by_key_and_keeps_the_order():
    s1 = slim_toy()
    out = FL.merge_new_columns(s1, src_toy())
    assert list(out.columns) == list(FB.SLIM_COLS) + ["dual_sigma_mm", "dual_interface_cm2"] and FB.SLIM_COLS[-1] == "touch"
    assert out["item_id"].tolist() == s1["item_id"].tolist() and out["scene"].tolist() == s1["scene"].tolist()
    assert out["dual_sigma_mm"].tolist() == [4.0, 4.0, 5.0, 7.0, 7.0, 7.0]              # found by key, not by position
    assert out["dual_interface_cm2"].tolist() == [12.0, 20.0, 15.0, 10.0, 25.0, 30.0]
    assert FL.frames_equal(out, s1, list(FB.SLIM_COLS)) == []                          # nothing else changed


def test_unit_merge_refuses_a_missing_key_a_duplicate_key_and_a_missing_value():
    s1, src = slim_toy(), src_toy()
    with pytest.raises(ValueError):
        FL.merge_new_columns(s1, src[~((src["celltag"] == "A_T2_ip") & (src["scene"] == "s2"))])
    with pytest.raises(ValueError):
        FL.merge_new_columns(s1, pd.concat([src, src.iloc[[0]]], ignore_index=True))
    bad = src.copy()
    bad.loc[1, "dual_sigma_mm"] = np.nan
    with pytest.raises(ValueError):
        FL.merge_new_columns(s1, bad)


def test_unit_the_new_columns_are_checked_finite_positive_sigma_constant_per_plate_and_nonnegative_area():
    new = FL.merge_new_columns(slim_toy(), src_toy())
    facts = FL.new_column_checks(new)
    assert facts["sigma_groups_celltag_scene"] == 3 and facts["sigma_constant_in_every_group"] is True
    assert facts["sigma_min"] == 4.0 and facts["sigma_max"] == 7.0 and facts["interface_zero_rows"] == 0
    v = new.copy()
    v.loc[0, "dual_sigma_mm"] = 4.5                                                    # sigma differs between two items of the plate (A_T2_ip, s1)
    with pytest.raises(ValueError):
        FL.new_column_checks(v)
    for val in (0.0, -1.0, np.nan, np.inf):                                            # a bad sigma anywhere
        v = new.copy()
        v["dual_sigma_mm"] = val
        with pytest.raises(ValueError):
            FL.new_column_checks(v)
    for val in (-0.1, np.nan, np.inf):                                                 # a bad interface area in one row
        v = new.copy()
        v.loc[2, "dual_interface_cm2"] = val
        with pytest.raises(ValueError):
            FL.new_column_checks(v)
    z = new.copy()
    z.loc[2, "dual_interface_cm2"] = 0.0                                               # a zero area is allowed (and counted)
    assert FL.new_column_checks(z)["interface_zero_rows"] == 1


def test_unit_frames_equal_sees_values_dtypes_and_nan():
    a = pd.DataFrame({"x": [1.0, np.nan, 3.0], "n": [1, 2, 3], "s": ["a", "b", "c"]})
    assert FL.frames_equal(a, a.copy(), ["x", "n", "s"]) == []
    b = a.copy()
    b.loc[2, "x"] = 3.0000000000000004
    assert FL.frames_equal(a, b, ["x", "n", "s"]) == ["x"]                             # bit for bit
    c = a.copy()
    c["n"] = c["n"].astype(float)
    assert FL.frames_equal(a, c, ["n"])[0].startswith("n (dtype")
    d = a.copy()
    d.loc[1, "s"] = "z"
    assert FL.frames_equal(a, d, ["s"]) == ["s"]
    assert FL.frames_equal(a, a.iloc[:2], ["x"]) == ["length"]


def test_unit_build_rows3_on_toy_files_writes_the_file_the_hashes_and_refuses_a_changed_stage1(tmp_path):
    s1 = slim_toy()
    d1 = tmp_path / "stage1"
    d1.mkdir()
    text = write_slim(s1, d1 / "rows_slim.csv.gz")
    (d1 / "SOURCES.json").write_text(json.dumps({"slim": {"sha256": FB.sha256_file(d1 / "rows_slim.csv.gz"), "csv_sha256": FB.sha256_bytes(text.encode())}}))
    src = src_toy()
    p1, p2 = tmp_path / "ACD_items.csv", tmp_path / "B_items.csv"
    a_part, b_part = src.iloc[[1, 4, 5, 6]].assign(extra=1), src.iloc[[0, 2, 3]].assign(extra=2)
    a_part.to_csv(p1, index=False)
    b_part.to_csv(p2, index=False)
    out = tmp_path / "stage3"
    rec = FL.build_rows3(d1, (p1, p2), out, repo=REPO)
    back = FL.read_slim3(out / "rows_slim3.csv.gz")
    assert len(back) == 6 and list(back.columns) == list(FL.SLIM3_COLS) and rec["every_stage1_column_equal"] is True
    assert FL.frames_equal(back, s1, list(FB.SLIM_COLS)) == []
    assert rec["slim3"]["sha256"] == FB.sha256_file(out / "rows_slim3.csv.gz") and rec["sources"]["ACD_items.csv"]["rows"] == 4 and rec["sources"]["B_items.csv"]["columns"] == 6
    assert json.loads((out / "SOURCES.json").read_text())["slim3"]["rows"] == 6
    assert (out / "rows_slim3.csv.gz").read_bytes()[4:8] == b"\x00\x00\x00\x00"       # gzip mtime 0: the file does not depend on the clock
    (d1 / "SOURCES.json").write_text(json.dumps({"slim": {"sha256": "0" * 64, "csv_sha256": FB.sha256_bytes(text.encode())}}))
    with pytest.raises(ValueError):
        FL.build_rows3(d1, (p1, p2), tmp_path / "again", repo=REPO)


def test_unit_the_declaration_block_is_section_7_up_to_section_8():
    doc = "x\n## 6. a\nt\n\n## 7. Stage 3, declaration: the layer (x)\nbody\n\n### 7.10 note\nend\n\n## 8. Identity gate\nz\n"
    assert FL.declaration_block(doc) == "## 7. Stage 3, declaration: the layer (x)\nbody\n\n### 7.10 note\nend\n"
    assert FL.declaration_block(doc.split("\n## 8.")[0]) == FL.declaration_block(doc)           # the block does not change when section 8 is appended
    assert FL.declaration_ok(doc) is False


# ------------------------------------------------------------------ data tests: the committed rows
def test_data_the_document_carries_section_7_byte_for_byte_with_the_planners_files():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    assert FL.declaration_ok(doc)
    head, i9, i10 = doc.index("## 7. Stage 3, declaration"), doc.index("### 7.9 "), doc.index("### 7.10 ")
    end = doc.index("\n## 8. ") + 1 if "\n## 8. " in doc else len(doc)
    if not all((PLANNER / f).exists() for f in ("DECL_STAGE3.md", "AMEND_STAGE3_A1.md", "NOTE_STAGE3_READINGS.md")):
        pytest.skip("the planner's files are not on this machine")
    for tag, f, a, b in (("7.1-7.8", "DECL_STAGE3.md", head, i9), ("7.9", "AMEND_STAGE3_A1.md", i9, i10), ("7.10", "NOTE_STAGE3_READINGS.md", i10, end)):
        text = (PLANNER / f).read_bytes()
        assert hashlib.sha256(text).hexdigest() == FL.DECL3_PARTS[tag]
        assert doc[a:b].rstrip("\n") == text.decode().rstrip("\n"), tag


def test_data_the_rows_of_stage_3_are_stage_1s_rows_plus_the_two_columns():
    s1, s3 = FB.read_slim(), FL.read_slim3()
    assert len(s3) == len(s1) == 6468 and list(s3.columns) == list(FL.SLIM3_COLS)
    assert FL.frames_equal(s3, s1, list(FB.SLIM_COLS)) == []
    src = json.loads((OUT / "SOURCES.json").read_text())
    assert src["slim3"]["sha256"] == FB.sha256_file(OUT / "rows_slim3.csv.gz") and src["stage1"]["sha256"] == FB.sha256_file(REPO / "results/fullplates/stage1/rows_slim.csv.gz")
    assert src["every_stage1_column_equal"] is True and src["added_column_facts"]["sigma_groups_celltag_scene"] == 1650
    assert FB.sha256_bytes(s3.to_csv(index=False).encode()) == src["slim3"]["csv_sha256"]
    assert FL.new_column_checks(s3)["sigma_constant_in_every_group"] is True


def test_data_the_two_columns_are_the_sources_columns_by_key():
    paths = [Path(p) for p in FL.ITEM_FILES]
    if not all(p.exists() for p in paths):
        pytest.skip("the source files are not on this machine")
    key = ["celltag", "scene", "item_id"]
    src = pd.concat([pd.read_csv(p, usecols=key + list(FL.NEW_COLS), low_memory=False, float_precision="round_trip", dtype={"celltag": str, "scene": str}) for p in paths], ignore_index=True)
    s3 = FL.read_slim3()
    m = s3[key].merge(src, on=key, how="left", validate="one_to_one")
    for c in FL.NEW_COLS:
        assert np.array_equal(m[c].to_numpy(float), s3[c].to_numpy(float))


# ------------------------------------------------------------------ the layer and the shell functions (units: mm x cm^2 / 10 = mL)
def test_unit_layer_removes_t_times_area_over_ten_ml_and_never_more_than_four_fifths():
    assert FL.layer(100.0, 2.5, 40.0) == 90.0                                          # 2.5 mm over 40 cm^2 = 10 mL
    assert FL.layer(5.0, 1.0, 10.0) == 4.0                                             # 1 mm over 10 cm^2 = 1 mL (the unit factor is 1/10)
    assert FL.layer(10.0, 2.5, 40.0) == 2.0                                            # V - 10 = 0 < 0.2 V: the floor is active
    assert FL.layer(12.5, 2.5, 40.0) == 2.5                                            # at the floor exactly: both branches give 2.5
    assert FL.layer(20.0, 2.5, 40.0) == 10.0                                           # 20 - 10 = 10 > 4: the floor is inactive
    assert FL.layer(100.0, 0.0, 40.0) == 100.0 and FL.FLOOR_FRAC == 0.2
    assert FL.layer(0.0, 3.0, 10.0) == 0.0                                             # a zero volume stays zero (0.2 x 0)
    v = FL.layer(np.array([100.0, 10.0, 20.0]), np.array([2.5, 2.5, 2.5]), np.array([40.0, 40.0, 40.0]))
    assert v.tolist() == [90.0, 2.0, 10.0]


def test_unit_shell_removes_t_times_the_boundary_area_not_the_footprint():
    assert FL.shell(100.0, 2.0, 30.0) == 94.0                                          # 2 mm over a 30 cm^2 boundary = 6 mL
    assert FL.shell(100.0, 2.0, 30.0) != FL.shell(100.0, 2.0, 40.0)
    assert FL.shell(10.0, 2.0, 60.0) == 2.0                                            # floor active: 10 - 12 < 2
    assert FL.shell(100.0, 2.0, 0.0) == 100.0                                          # a boundary of zero area removes nothing


X0 = {"vc": np.array([100.0]), "vp": np.array([80.0]), "area": np.array([40.0]), "sigma": np.array([5.0]), "iface": np.array([30.0])}


def _blend(a, b, w):
    return float(np.exp(w * np.log(a) + (1 - w) * np.log(b)))


def test_unit_every_candidate_by_hand():
    c = lambda cid, p: float(FL.candidate(cid, p, X0)[0])                              # noqa: E731
    assert c("L1", (2.5,)) == 90.0
    assert c("L2", (0.5,)) == 90.0                                                      # t = k s = 0.5 x 5 = 2.5 mm over the footprint 40
    assert c("L2", (0.1,)) == 98.0                                                      # t = 0.5 mm: 100 - 2
    assert c("L6", (2.0,)) == 94.0                                                      # over the boundary 30
    assert c("L7", (0.2,)) == 97.0                                                      # t = 0.2 x 5 = 1 mm over the boundary 30: 100 - 3
    assert c("L3", (1.0, 0.1)) == pytest.approx(1.1 * 76.0, rel=1e-15)                  # (1 + g) layer(Vp, t): 80 - 4 = 76
    assert c("L3", (0.0, 0.0)) == 80.0                                                  # t = 0 and g = 0 is plane closing
    assert c("L4", (2.5, 0.75)) == pytest.approx(_blend(80.0, 90.0, 0.75), rel=1e-14)   # weight on the plane term, layer of the carve
    assert c("L8", (2.0, 0.5)) == pytest.approx(_blend(80.0, 94.0, 0.5), rel=1e-14)     # shell of the carve over S
    assert c("L5", (2.0, 1.0, 0.1, 0.25)) == pytest.approx(_blend(1.1 * 76.0, 92.0, 0.25), rel=1e-14)   # t = 2 on the carve, tp = 1 and g = 0.1 on the plane


def test_unit_the_blend_weight_sits_on_the_plane_term_and_the_floor_of_1_ml_is_inside_the_blends_only():
    X = {"vc": np.array([10.0]), "vp": np.array([100.0]), "area": np.array([0.0]), "sigma": np.array([5.0]), "iface": np.array([0.0])}
    assert float(FL.candidate("L4", (0.5, 0.75), X)[0]) == pytest.approx(10 ** 1.75, rel=1e-12)       # 0.75 on Vp = 100, 0.25 on 10
    assert float(FL.candidate("L4", (0.5, 0.25), X)[0]) == pytest.approx(10 ** 1.25, rel=1e-12)
    small = {"vc": np.array([0.5]), "vp": np.array([0.5]), "area": np.array([1.0]), "sigma": np.array([1.0]), "iface": np.array([1.0])}
    assert float(FL.candidate("L1", (0.5,), small)[0]) == pytest.approx(0.45)                          # L1 is not floored at 1 mL
    assert float(FL.candidate("L6", (0.5,), small)[0]) == pytest.approx(0.45)
    assert float(FL.candidate("L3", (1.0, 0.0), small)[0]) == pytest.approx(0.4)
    assert float(FL.candidate("L4", (0.5, 0.5), small)[0]) == pytest.approx(1.0)                       # inside the blend both terms are floored at 1 mL
    assert float(FL.candidate("L5", (1.0, 1.0, 0.0, 0.5), small)[0]) == pytest.approx(1.0)
    assert float(FL.candidate("L8", (0.5, 0.5), small)[0]) == pytest.approx(1.0)


def test_unit_the_grids_have_the_declared_size_order_and_loop_nesting():
    n = {cid: len(FL.cand_grid(cid)) for cid in FL.CAND_ORDER}
    assert n == {"L1": 8, "L2": 6, "L6": 7, "L7": 6, "L3": 54, "L4": 24, "L8": 21, "L5": 81}
    assert FL.cand_grid("L1") == [(t,) for t in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)]
    assert FL.cand_grid("L2") == [(k,) for k in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
    assert FL.cand_grid("L6") == [(t,) for t in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)]
    assert FL.cand_grid("L7") == [(k,) for k in (0.025, 0.05, 0.1, 0.15, 0.2, 0.3)]
    g3 = FL.cand_grid("L3")
    assert g3[:3] == [(0.0, 0.0), (0.0, 0.05), (0.0, 0.1)] and g3[6] == (0.5, 0.0) and g3[-1] == (4.0, 0.25)       # t outermost, t starts at 0
    assert FL.cand_grid("L4")[:4] == [(0.5, 0.25), (0.5, 0.5), (0.5, 0.75), (1.0, 0.25)] and FL.cand_grid("L4")[-1] == (4.0, 0.75)
    assert FL.cand_grid("L8")[:4] == [(0.25, 0.25), (0.25, 0.5), (0.25, 0.75), (0.5, 0.25)] and FL.cand_grid("L8")[-1] == (3.0, 0.75)
    g5 = FL.cand_grid("L5")
    assert g5[:5] == [(1.0, 1.0, 0.0, 0.25), (1.0, 1.0, 0.0, 0.5), (1.0, 1.0, 0.0, 0.75), (1.0, 1.0, 0.1, 0.25), (1.0, 1.0, 0.1, 0.5)]
    assert g5[9] == (1.0, 2.0, 0.0, 0.25) and g5[27] == (2.0, 1.0, 0.0, 0.25) and g5[-1] == (3.0, 3.0, 0.2, 0.75)    # t outermost, then tp, g, w
    assert len(set(g5)) == 81
    with pytest.raises(ValueError):
        FL.cand_grid("L9")


def test_unit_the_list_order_and_the_number_of_fitted_numbers_are_those_of_7_9():
    assert FL.CAND_ORDER == ("L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5")           # the order of 7.9, not the id order and not the order of 7.3
    assert FL.N_FITTED == {"L1": 1, "L2": 1, "L6": 1, "L7": 1, "L3": 2, "L4": 2, "L8": 2, "L5": 4}
    for cid in FL.CAND_ORDER:
        assert len(FL.PARAM_NAMES[cid]) == FL.N_FITTED[cid] == len(FL.cand_grid(cid)[0])
    assert FL.PARAM_NAMES["L5"] == ("t", "tp", "g", "w") and FL.REFS_ALL == ("R0", "C2", "C1", "P2")


def five_columns(n: int = 7, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"dual_v_carve": rng.uniform(5, 200, n), "dual_v_plane": rng.uniform(3, 150, n), "f_footprint_cm2": rng.uniform(5, 60, n), "dual_sigma_mm": rng.uniform(2, 12, n),
                         "dual_interface_cm2": rng.uniform(0, 90, n)})


def test_unit_the_candidates_read_only_the_five_label_free_columns():
    five = five_columns()
    poisoned = five.assign(true_vol_ml=np.nan, family="Poison", name="poison", band="<10", category="x", geom_vol_ml=-1.0, set="A", hold=1, scored=False, n_gt=0, item_id=-5, scene="s0")
    shuffled = five.assign(true_vol_ml=np.arange(len(five))[::-1] * 7.0 + 1.0, family=list("abcdefg"), name=list("gfedcba"), band="x", geom_vol_ml=3.0)
    for cid in FL.CAND_ORDER:
        for p in FL.cand_grid(cid):
            ref = FL.candidate_volumes(five, cid, p)
            assert np.array_equal(ref, FL.candidate_volumes(poisoned, cid, p), equal_nan=True), (cid, p)
            assert np.array_equal(ref, FL.candidate_volumes(shuffled, cid, p), equal_nan=True), (cid, p)
            assert np.isfinite(ref).all()
    assert set(FL.INPUT_COLS) == {"vc", "vp", "area", "sigma", "iface"}
    assert set(FL.INPUT_COLS.values()) == {"dual_v_carve", "dual_v_plane", "f_footprint_cm2", "dual_sigma_mm", "dual_interface_cm2"}
    assert set(FL.inputs(poisoned)) == {"vc", "vp", "area", "sigma", "iface"}
    for col in five.columns:                                                            # a missing input is an error, never a default
        with pytest.raises(KeyError):
            FL.inputs(five.drop(columns=[col]))
    with pytest.raises(ValueError):
        FL.inputs(five.assign(dual_sigma_mm=np.nan))
    ref = FL.reference_volumes(five.assign(geom_vol_ml=[10.0] * 7))
    assert set(ref) == {"R0", "C2", "C1"} and (ref["R0"] == 10.0).all() and np.array_equal(ref["C2"], five["dual_v_plane"].to_numpy())


def test_unit_pick_index_is_the_earliest_point_within_1e_9_of_the_minimum():
    assert FL.pick_index([10.0, 10.0 - 6e-10, 10.0 - 1.2e-9]) == 1                     # not a chain: the third is the minimum, the second is within 1e-9 of it, the first is not
    assert FL.pick_index([5.0, 5.0, 5.0]) == 0
    assert FL.pick_index([5.0, 4.0, 4.0]) == 1                                          # an exact tie goes to the earlier grid point
    assert FL.pick_index([4.0 + 0.9e-9, 5.0, 4.0]) == 0
    assert FL.pick_index([4.0 + 1.1e-9, 5.0, 4.0]) == 2
    assert FL.pick_index([3.0, 2.0, 1.0]) == 2


def test_unit_fit_grid_point_uses_the_median_over_the_training_rows_only():
    apes = np.array([[1.0, 1.0, 9.0, 9.0, 9.0], [5.0, 5.0, 5.0, 0.0, 0.0]])             # two grid points, five rows
    train = np.array([True, True, True, False, False])
    assert FL.fit_grid_point(apes, train) == (0, 1.0)                                   # medians over rows 0 to 2: 1 and 5
    assert FL.fit_grid_point(apes, np.ones(5, bool)) == (1, 5.0)                        # over all five rows: 9 and 5
    assert FL.fit_grid_point(apes, np.array([False, False, True, True, True])) == (1, 0.0)


# ------------------------------------------------------------------ the folds (7.4): the family out, and every scene that holds it
D_FAMILY = {"f0": 0.5, "f1": 0.5, "f2": 0.5, "f3": 3.0, "f4": 3.0, "f5": 4.0}              # the hidden layer (mm) of each toy family: leaving a thin family out flips the best t


def toy_fit(seed: int = 0) -> pd.DataFrame:
    """Six families with three one-family scenes of four items each, plus one scene (s_mix) that holds two items of f0 and two of f1; Vc = Vt + d A / 10 + noise with a family-specific d."""
    rng = np.random.default_rng(seed)
    rows = []

    def add(f, scene, i):
        vt, A = float(rng.uniform(10, 120)), float(rng.uniform(8, 30))
        rows.append({"celltag": "A_T2_ip", "set": "A", "capture": "T2", "sensor": "ip", "scene": scene, "item_id": i, "family": f, "true_vol_ml": vt, "geom_vol_ml": vt * float(rng.uniform(0.9, 1.4)),
                     "dual_v_carve": vt + D_FAMILY[f] * A / 10.0 + float(rng.normal(0, 1.0)), "dual_v_plane": vt * float(rng.uniform(0.8, 1.1)), "f_footprint_cm2": A,
                     "dual_sigma_mm": float(rng.uniform(2, 10)), "dual_interface_cm2": float(rng.uniform(5, 60))})
    for f in D_FAMILY:
        for k in range(3):
            for i in range(4):
                add(f, f"s_{f}_{k}", i)
    for f in ("f0", "f1"):
        for i in range(2):
            add(f, "s_mix", 10 + i)
    return pd.DataFrame(rows)


def toy_all_rows(fit: pd.DataFrame) -> pd.DataFrame:
    """ALL collected rows: the FIT rows plus rows that are not FIT rows (an item of f2 in the scene s_f3_0, an item of a family fZ in the scene s_f4_0): they only carry family and scene."""
    extra = pd.DataFrame({"family": ["f2", "fZ"], "scene": ["s_f3_0", "s_f4_0"]})
    return pd.concat([fit[["family", "scene"]], extra], ignore_index=True)


def brute_allowed(fit: pd.DataFrame, all_rows: pd.DataFrame, f: str) -> np.ndarray:
    scenes_all = set(all_rows.loc[all_rows["family"] == f, "scene"])
    scenes_fit = set(fit.loc[fit["family"] == f, "scene"])
    return np.array([(r.family != f) and (r.scene not in scenes_all) and (r.scene not in scenes_fit) for r in fit.itertuples()])


def test_unit_the_training_rows_of_a_fold_exclude_the_family_and_every_scene_that_holds_it():
    fit = toy_fit()
    all_rows = toy_all_rows(fit)
    smap = SS.scene_family_map(all_rows)
    masks = FL.fold_train_masks(fit, smap)
    assert sorted(masks) == sorted(D_FAMILY) and list(masks) == sorted(masks)
    for f, train in masks.items():
        assert np.array_equal(train, brute_allowed(fit, all_rows, f)), f
        assert not (train & (fit["family"] == f).to_numpy()).any()
        holding = {s for s, g in all_rows.groupby("scene") if f in set(g["family"])}
        assert not fit.loc[train, "scene"].isin(holding).any()
    # f0 and f1 share the scene s_mix, so each fold of one of them also loses the other's s_mix rows and the other family's own rows only if they sit in a shared scene
    assert not masks["f0"][(fit["scene"] == "s_mix").to_numpy()].any() and not masks["f1"][(fit["scene"] == "s_mix").to_numpy()].any()
    assert masks["f2"][(fit["scene"] == "s_mix").to_numpy()].all()
    # the item of f2 that sits in a scene of f3 (a row that is not a FIT row) removes the FIT rows of that scene from the fold of f2
    in_scene = (fit["scene"] == "s_f3_0").to_numpy()
    assert in_scene.sum() == 4 and not masks["f2"][in_scene].any() and masks["f3"][in_scene].sum() == 0 and masks["f4"][in_scene].all()
    only_fit = FL.fold_train_masks(fit, SS.scene_family_map(fit))                       # a map from the FIT rows alone would leak
    assert only_fit["f2"][in_scene].all() and not np.array_equal(only_fit["f2"], masks["f2"])
    assert np.array_equal(only_fit["f4"], masks["f4"])                                  # fZ's item sits in a scene that holds f4 already: f4's own fold is the same either way


def test_unit_the_fold_builder_refuses_a_family_outside_the_map_and_an_empty_fold():
    fit = toy_fit()
    smap = SS.scene_family_map(toy_all_rows(fit))
    short = {k: v for k, v in smap.items() if k != "f3"}
    with pytest.raises(ValueError):
        FL.fold_train_masks(fit, short)
    one = fit[fit["family"].isin(["f0"])].reset_index(drop=True)                        # a single family: no training row can remain
    with pytest.raises(ValueError):
        FL.fold_train_masks(one, SS.scene_family_map(one))
    assert FL.scene_holders({"a": {"s1", "s2"}, "b": {"s2"}}) == {"s1": {"a"}, "s2": {"a", "b"}}


def brute_lofo(fit: pd.DataFrame, all_rows: pd.DataFrame, cid: str):
    """Independent fit of one candidate: loops over the grid, medians over the allowed rows only, the earliest point within 1e-9 of the minimum."""
    X = FL.inputs(fit)
    vt = fit["true_vol_ml"].to_numpy(float)
    grid = FL.cand_grid(cid)
    outs = [FL.candidate(cid, p, X) for p in grid]

    def best(mask):
        objs = [float(np.median(SP.ape(o[mask], vt[mask]))) for o in outs]
        low = min(objs)
        return next(i for i, v in enumerate(objs) if v <= low + 1e-9)
    oof = np.full(len(fit), np.nan)
    params = {}
    for f in sorted(set(fit["family"])):
        i = best(brute_allowed(fit, all_rows, f))
        params[f] = grid[i]
        te = (fit["family"] == f).to_numpy()
        oof[te] = outs[i][te]
    return oof, params, grid[best(np.ones(len(fit), bool))]


def test_unit_every_out_of_fold_output_comes_from_a_fold_that_excludes_the_rows_family_and_scenes():
    fit = toy_fit()
    all_rows = toy_all_rows(fit)
    masks = FL.fold_train_masks(fit, SS.scene_family_map(all_rows))
    fam = fit["family"].to_numpy()
    for cid in ("L1", "L4", "L6"):
        oof_b, params_b, dep_b = brute_lofo(fit, all_rows, cid)
        res = FL.lofo_grid(FL.cand_grid(cid), lambda p, cid=cid: FL.candidate(cid, p, FL.inputs(fit)), fit["true_vol_ml"].to_numpy(float), fam, masks)
        assert np.array_equal(res["oof"], oof_b), cid
        assert {r["family"]: r["params"] for r in res["folds"]} == params_b, cid
        assert res["deployed"]["params"] == dep_b and res["deployed"]["n"] == len(fit)
        assert [r["family"] for r in res["folds"]] == sorted(D_FAMILY)
        assert [r["n_train"] for r in res["folds"]] == [int(masks[f].sum()) for f in sorted(D_FAMILY)]
        assert [r["n_test"] for r in res["folds"]] == [int((fam == f).sum()) for f in sorted(D_FAMILY)]
        assert not np.isnan(res["oof"]).any()
    # the test is sensitive: for L1 some folds do not choose the all-rows t, and their out-of-fold rows differ from the in-sample output
    res = FL.lofo_grid(FL.cand_grid("L1"), lambda p: FL.candidate("L1", p, FL.inputs(fit)), fit["true_vol_ml"].to_numpy(float), fam, masks)
    folds = {r["family"]: r["params"] for r in res["folds"]}
    other = [f for f in sorted(folds) if folds[f] != res["deployed"]["params"]]
    assert len(other) >= 2 and len(set(folds.values())) >= 2
    ins = FL.candidate("L1", res["deployed"]["params"], FL.inputs(fit))
    for f in other:
        assert not np.array_equal(res["oof"][fam == f], ins[fam == f])
        assert np.array_equal(res["oof"][fam == f], FL.candidate("L1", folds[f], FL.inputs(fit))[fam == f])


def test_unit_the_scene_rule_changes_the_fold_fit_when_a_scene_holds_two_families():
    fit = toy_fit()
    all_rows = toy_all_rows(fit)
    vt = fit["true_vol_ml"].to_numpy(float)
    fam = fit["family"].to_numpy()
    f = lambda masks: FL.lofo_grid(FL.cand_grid("L1"), lambda p: FL.candidate("L1", p, FL.inputs(fit)), vt, fam, masks)    # noqa: E731
    right = f(FL.fold_train_masks(fit, SS.scene_family_map(all_rows)))
    wrong = f({k: (fam != k) for k in sorted(D_FAMILY)})                                  # leave the family out but keep every scene
    assert [r["n_train"] for r in right["folds"]] != [r["n_train"] for r in wrong["folds"]]
    assert all(a <= b for a, b in zip([r["n_train"] for r in right["folds"]], [r["n_train"] for r in wrong["folds"]]))


def test_unit_p2_in_the_same_folds_is_the_median_log_ratio_of_the_training_rows():
    fit = toy_fit()
    all_rows = toy_all_rows(fit)
    masks = FL.fold_train_masks(fit, SS.scene_family_map(all_rows))
    fam = fit["family"].to_numpy()
    res = FL.lofo_bias(fit, fam, masks)
    vs, vt = fit["geom_vol_ml"].to_numpy(float), fit["true_vol_ml"].to_numpy(float)
    for r in res["folds"]:
        tr = brute_allowed(fit, all_rows, r["family"])
        b = float(np.median(np.log(vt[tr] / np.maximum(vs[tr], 1.0))))
        assert r["params"] == (b,)
        te = fam == r["family"]
        assert np.array_equal(res["oof"][te], np.maximum(np.maximum(vs[te], 1.0) * np.exp(b), 1.0))
    b_all = float(np.median(np.log(vt / np.maximum(vs, 1.0))))
    assert res["deployed"]["params"] == (b_all,) and res["deployed"]["objective"] == pytest.approx(float(np.median(SP.ape(np.maximum(np.maximum(vs, 1.0) * np.exp(b_all), 1.0), vt))))
    assert len({r["params"] for r in res["folds"]}) >= 4 and sum(r["params"][0] != b_all for r in res["folds"]) >= 4      # the folds' numbers are not the all-rows number


def test_unit_fit_candidates_returns_the_eight_candidates_and_p2_and_deployed_volumes_apply_the_all_rows_numbers():
    fit = toy_fit()
    smap = SS.scene_family_map(toy_all_rows(fit))
    res = FL.fit_candidates(fit, smap)
    assert list(res) == list(FL.CAND_ORDER) + ["P2"]
    for cid in FL.CAND_ORDER:
        assert len(res[cid]["deployed"]["params"]) == FL.N_FITTED[cid] and res[cid]["deployed"]["params"] in FL.cand_grid(cid)
        assert all(r["params"] in FL.cand_grid(cid) for r in res[cid]["folds"])
    dv = FL.deployed_volumes(fit, res)
    assert set(dv) == set(FL.ARMS_ALL)
    assert np.array_equal(dv["L1"], FL.candidate("L1", res["L1"]["deployed"]["params"], FL.inputs(fit)))
    assert np.array_equal(dv["R0"], fit["geom_vol_ml"].to_numpy()) and np.array_equal(dv["C2"], fit["dual_v_plane"].to_numpy())
    assert np.array_equal(dv["P2"], FL.p2_volumes(fit, res["P2"]["deployed"]["params"][0]))


# ------------------------------------------------------------------ selection (7.5, 7.10 item 1)
def scores_of(**kw) -> dict:
    base = {c: 30.0 for c in FL.CAND_ORDER}
    base.update(kw)
    return base


def test_unit_selection_takes_the_fewest_numbers_within_half_a_point_of_the_best_candidate():
    sc = scores_of(L1=12.0, L2=12.4, L6=13.0, L7=13.5, L3=11.9, L4=11.6, L8=14.0, L5=11.5)
    r = FL.select_candidate(sc)
    assert r["selected"] == "L1" and r["best"] == "L5" and r["window"] == ["L1", "L3", "L4", "L5"]     # 12.0 = 11.5 + 0.5: inclusive; the window is in list order
    assert FL.select_candidate(scores_of(L1=12.0 + 0.9e-9, L3=11.9, L4=11.6, L5=11.5))["selected"] == "L1"    # inclusive with the tolerance of 1e-9
    r = FL.select_candidate(scores_of(L1=12.0 + 2e-9, L3=11.9, L4=11.6, L5=11.5))
    assert r["selected"] == "L3" and r["window"] == ["L3", "L4", "L5"]                                # L1 is out: two numbers beat four numbers, the list order breaks the tie L3 / L4
    assert FL.select_candidate(scores_of(L5=10.0, L4=10.6, L3=10.7))["selected"] == "L5"              # nothing but the best within 0.5
    assert FL.select_candidate(scores_of(L5=10.0, L8=10.2, L4=10.3))["selected"] == "L4"              # L4 and L8 tie at two numbers: L4 is earlier in the list


def test_unit_ties_between_equal_numbers_go_to_the_earlier_in_the_list_order():
    assert FL.select_candidate(scores_of(L2=11.6, L6=11.6, L7=11.55))["selected"] == "L2"             # three one-number candidates in the window: L2, L6, L7 in list order
    assert FL.select_candidate(scores_of(L6=11.6, L7=11.55))["selected"] == "L6"
    assert FL.select_candidate(scores_of(L7=11.0, L2=11.5))["selected"] == "L2"
    assert FL.select_candidate(scores_of(L1=11.6, L2=11.6, L6=11.6, L7=11.6))["selected"] == "L1"
    assert FL.select_candidate(scores_of(L3=11.0, L4=11.0, L8=11.0))["selected"] == "L3"
    assert FL.select_candidate(scores_of(L4=11.0, L8=11.0))["selected"] == "L4"
    assert FL.select_candidate(scores_of(L8=11.0, L5=11.0))["selected"] == "L8"                      # two numbers beat four
    assert FL.select_candidate(scores_of(L5=9.0))["selected"] == "L5"


def test_unit_the_references_are_never_in_the_selection():
    sc = scores_of(L1=12.0, L4=11.9, R0=1.0, C2=1.0, C1=1.0, P2=1.0)
    r = FL.select_candidate(sc)
    assert r["selected"] == "L1" and r["best"] == "L4" and set(r["pool"]) == set(FL.CAND_ORDER)
    assert FL.best_candidate(sc) == "L4" and FL.best_candidate(scores_of(L7=5.0, L2=5.0)) == "L2"   # an exact tie: the earlier in the list


def ok_guards(**kw):
    g = {k: {"ok": True} for k in ("g1", "g2", "g3", "g4")}
    g["ok"] = True
    for k, v in kw.items():
        g[k] = {"ok": v}
        g["ok"] = all(g[x]["ok"] for x in ("g1", "g2", "g3", "g4"))
    return g


def succ(c2=True, p2=True):
    d = {"C2": {"diff": -1.0, "lo": -2.0, "hi": -0.5 if c2 else 0.5, "pass": c2}, "P2": {"diff": -1.0, "lo": -2.0, "hi": -0.5 if p2 else 0.5, "pass": p2}}
    d["pass"] = c2 and p2
    return d


def chain_inputs(fail_success=(), fail_guard=None):
    s = {c: succ(c not in fail_success, True) for c in FL.CAND_ORDER}
    g = {c: ok_guards(**({fail_guard[c]: False} if fail_guard and c in fail_guard else {})) for c in FL.CAND_ORDER}
    return s, g


def test_unit_the_window_is_formed_again_from_the_best_remaining_candidate_after_a_failure():
    sc = scores_of(L4=10.0, L5=10.3, L3=10.8, L1=10.9)
    s, g = chain_inputs(fail_success=("L3",), fail_guard={"L4": "g2"})
    r = FL.examine_chain(sc, s, g)
    assert [e["candidate"] for e in r["examined"]] == ["L4", "L3", "L5"] and r["result"] == "L5"
    e1, e2, e3 = r["examined"]
    assert e1["window"] == ["L4", "L5"] and e1["outcome"] == "fails: g2" and e1["guards_pass"] == {"g1": True, "g2": False, "g3": True, "g4": True}
    assert e2["window"] == ["L3", "L5"] and e2["best_remaining"] == "L5" and e2["best_remaining_score"] == 10.3     # L3 at 10.8 is inside the window of the best REMAINING (10.3 + 0.5)
    assert e2["outcome"] == "fails: success" and e2["remaining_before"] == [c for c in FL.CAND_ORDER if c != "L4"]
    assert e3["window"] == ["L5"] and e3["passes"] and r["sentence"].startswith("L5 passes")


def test_unit_the_first_candidate_that_passes_is_the_result_and_the_rest_are_not_examined():
    sc = scores_of(L1=11.0, L2=11.1)
    s, g = chain_inputs()
    r = FL.examine_chain(sc, s, g)
    assert r["result"] == "L1" and len(r["examined"]) == 1 and r["examined"][0]["all_guards_pass"] and r["examined"][0]["success_pass"]
    s, g = chain_inputs(fail_success=("L1",))
    r = FL.examine_chain(sc, s, g)
    assert [e["candidate"] for e in r["examined"]] == ["L1", "L2"] and r["result"] == "L2"


def test_unit_at_most_three_candidates_are_examined_and_none_passing_is_no_layer_arm():
    sc = scores_of(L1=10.0, L2=10.1, L6=10.2, L7=10.3, L3=10.4)
    s, g = chain_inputs(fail_success=("L1", "L2", "L6"))                                     # L7 would pass, but it is the fourth
    r = FL.examine_chain(sc, s, g)
    assert [e["candidate"] for e in r["examined"]] == ["L1", "L2", "L6"] and r["result"] is None and len(r["examined"]) == 3
    assert r["sentence"].startswith("No layer arm") and "C1 and C2 stand as stage 1 left them" in r["sentence"]
    r4 = FL.examine_chain(sc, s, g, max_examined=4)
    assert r4["result"] == "L7"
    for k in ("g1", "g2", "g3", "g4"):                                                        # each guard alone can fail a candidate
        s, g = chain_inputs(fail_guard={"L1": k})
        e = FL.examine_chain(scores_of(L1=10.0), s, g)["examined"][0]
        assert not e["passes"] and e["guards_pass"][k] is False and e["success_pass"] and e["outcome"] == f"fails: {k}"
    assert FL.hold_target("L2", sc) == {"candidate": "L2", "label": "selected"}
    assert FL.hold_target(None, sc) == {"candidate": "L1", "label": "not selected"}


def test_unit_success_needs_an_upper_end_strictly_below_zero_against_both_c2_and_p2():
    d = {"L1-C2": {"diff": -1.0, "lo": -2.0, "hi": -0.001}, "L1-P2": {"diff": -1.0, "lo": -2.0, "hi": -0.001}}
    assert FL.success_of(d, "L1")["pass"] is True
    d["L1-P2"]["hi"] = 0.0
    r = FL.success_of(d, "L1")
    assert r["pass"] is False and r["C2"]["pass"] is True and r["P2"]["pass"] is False             # an upper end AT zero is not below zero
    d["L1-P2"]["hi"] = float("nan")
    assert FL.success_of(d, "L1")["P2"]["pass"] is False
    d["L1-P2"]["hi"], d["L1-C2"]["hi"] = -1.0, 0.1
    assert FL.success_of(d, "L1")["pass"] is False and FL.success_of(d, "L1")["C2"]["pass"] is False
    d["L1-C2"]["lo"], d["L1-C2"]["hi"] = -3.0, -2.0
    assert FL.success_of(d, "L1")["pass"] is True


# ------------------------------------------------------------------ the four guards at and around their limits
def mini(rows):
    return pd.DataFrame([{"capture": c, "sensor": s, "true_vol_ml": vt, "scene": f"s{i}", "family": f"f{i}"} for i, (c, s, vt) in enumerate(rows)])


def test_unit_guard_1_items_of_80_ml_and_above_median_ape_not_worse_than_r0_by_more_than_one_point():
    fit = mini([("T2", "ip", 100.0), ("T2", "v3b", 200.0), ("T0", "ip", 100.0), ("T2", "ip", 50.0), ("T2", "ip", 80.0)])
    r0 = np.array([110.0, 210.0, 500.0, 1000.0, 88.0])                                      # APE 10, 5, (T0, ignored), (below 80, ignored), 10
    def g(cand_ip, cand_v3b=211.0):                                                          # noqa: E306
        return FL.guard_big(fit, {"L1": np.array([cand_ip, cand_v3b, 0.0, 0.0, 188.0 / 2.0 + 8.0]), "R0": r0}, "L1")
    # rows of T2 / ip at or above 80: 100 (APE r0 10) and 80 (r0 10); the candidate's APE on 80 is |92 - 80| / 80 = 15 -> median of (x, 15) is their mean
    assert g(105.0)["cells"]["ip"]["n"] == 2 and g(105.0)["cells"]["v3b"]["n"] == 1             # 80 mL counts (a band edge goes up), 50 mL and the T0 row do not
    fit2 = mini([("T2", "ip", 100.0), ("T2", "v3b", 200.0)])
    def g2(cip, cv3b):                                                                       # noqa: E306
        return FL.guard_big(fit2, {"L1": np.array([cip, cv3b]), "R0": np.array([110.0, 210.0])}, "L1")
    assert g2(111.0, 211.0)["ok"] is True and g2(111.0, 211.0)["cells"]["ip"]["diff"] == 1.0   # exactly 1.0 worse: holds (inclusive)
    assert g2(111.0 + 5e-11, 211.0)["ok"] is True                                              # 5e-11 points above the limit: inside the 1e-9 tolerance
    assert g2(111.0 + 1e-6, 211.0)["ok"] is False                                              # 1e-4 points above: fails
    assert g2(111.0, 212.0)["ok"] is True                                                      # v3b: 6.0 against 5.0 = 1.0 worse
    assert g2(111.0, 212.02)["ok"] is False and g2(111.0, 212.02)["cells"]["ip"]["ok"] is True  # either sensor model fails the guard
    assert g2(100.0, 200.0)["ok"] is True                                                      # better than R0
    assert FL.guard_big(mini([("T2", "ip", 50.0), ("T2", "v3b", 200.0)]), {"L1": np.array([50.0, 200.0]), "R0": np.array([50.0, 200.0])}, "L1")["ok"] is False   # no item at 80 mL or above under ip


def test_unit_guard_2_validation_plates_median_ape_not_worse_than_c1_by_more_than_one_point():
    val = mini([("T2", "ip", 100.0)] * 3)
    c1 = np.array([110.0, 110.0, 110.0])
    for cand, ok in ((111.0, True), (111.0 + 5e-11, True), (111.0 + 1e-6, False), (95.0, True), (150.0, False)):
        r = FL.guard_validation(val, {"L1": np.array([cand] * 3), "C1": c1}, "L1")
        assert r["ok"] is ok and r["n"] == 3 and r["c1"] == 10.0
    assert FL.guard_validation(val, {"L1": np.array([111.0] * 3), "C1": c1}, "L1")["diff"] == 1.0
    mixed = FL.guard_validation(val, {"L1": np.array([100.0, 111.5, 130.0]), "C1": np.array([110.0, 110.0, 110.0])}, "L1")      # medians: APE 0, 11.5, 30 -> 11.5; C1 10
    assert mixed["cand"] == 11.5 and mixed["diff"] == 1.5 and mixed["ok"] is False


def test_unit_guard_3_absolute_signed_median_not_larger_than_c2s_under_either_sensor():
    fit = mini([("T2", "ip", 100.0), ("T2", "v3b", 100.0), ("T0", "ip", 100.0)])
    c2 = np.array([95.0, 95.0, 50.0])                                                        # signed -5 under both sensors
    for ip, v3b, ok in ((95.0, 95.0, True), (105.0, 95.0, True), (95.0 - 1e-11, 95.0, True), (94.0, 95.0, False), (95.0, 105.01, False), (100.0, 100.0, True)):
        r = FL.guard_bias(fit, {"L1": np.array([ip, v3b, 0.0]), "C2": c2}, "L1")
        assert r["ok"] is ok, (ip, v3b)
    assert FL.guard_bias(fit, {"L1": np.array([105.0, 95.0, 0.0]), "C2": c2}, "L1")["cells"]["ip"] == {"n": 1, "cand_signed": 5.0, "c2_signed": -5.0, "ok": True}


def test_unit_guard_4_small_bands_median_ape_strictly_lower_than_c2s_in_four_cells():
    rows = [("T2", s, vt) for vt in (5.0, 15.0) for s in ("ip", "v3b")] + [("T2", "ip", 50.0), ("T0", "ip", 5.0)]
    fit = mini(rows)                                                                         # order: 5 ip, 5 v3b, 15 ip, 15 v3b, 50 ip (ignored), T0 5 (ignored)
    c2 = np.array([10.0, 10.0, 30.0, 30.0, 50.0, 5.0])
    good = np.array([9.0, 9.0, 29.0, 29.0, 500.0, 500.0])
    assert FL.guard_small(fit, {"L1": good, "C2": c2}, "L1")["ok"] is True
    assert sorted(FL.guard_small(fit, {"L1": good, "C2": c2}, "L1")["cells"]) == ["10-20/ip", "10-20/v3b", "<10/ip", "<10/v3b"]
    for i in range(4):                                                                       # each of the four comparisons can fail alone; equality fails (strict)
        worse = good.copy()
        worse[i] = c2[i]
        r = FL.guard_small(fit, {"L1": worse, "C2": c2}, "L1")
        assert r["ok"] is False and sum(c["ok"] for c in r["cells"].values()) == 3, i
    worse = good.copy()
    worse[0] = c2[0] - 1e-12                                                                 # lower by a hair: strict comparison, no tolerance
    assert FL.guard_small(fit, {"L1": worse, "C2": c2}, "L1")["ok"] is True
    assert FL.guard_small(fit, {"L1": np.array([9.0, 9.0, 29.0, 29.0, 1.0, 1.0]), "C2": np.array([10.0, 10.0, 30.0, 30.0, 0.0, 0.0])}, "L1")["ok"] is True      # the 20 mL and above rows and T0 are not read


def brute_shares(fit, cand, c2, B, seed, cluster):
    """Share of replicates in which |median signed(cand)| > |median signed(C2)| + 1e-9, per sensor and under either, by explicit loops over the draws (no Draws.medians)."""
    lab = fit[cluster].astype(str).to_numpy()
    d = SS.Draws(lab, B, seed)
    pos = {l: i for i, l in enumerate(d.labels)}
    vt = fit["true_vol_ml"].to_numpy(float)
    fails = {s: [] for s in FL.SENSORS}
    for b in range(B):
        count = np.bincount(d.picks[b], minlength=d.n)
        row = {}
        for sen in FL.SENSORS:
            vals_c, vals_2 = [], []
            for i in range(len(fit)):
                if fit["capture"].iloc[i] == "T2" and fit["sensor"].iloc[i] == sen:
                    k = count[pos[lab[i]]]
                    vals_c += [100.0 * (cand[i] - vt[i]) / vt[i]] * k
                    vals_2 += [100.0 * (c2[i] - vt[i]) / vt[i]] * k
            row[sen] = None if not vals_c else abs(np.median(vals_c)) > abs(np.median(vals_2)) + 1e-9
        for sen in FL.SENSORS:
            fails[sen].append(row[sen])
        fails.setdefault("both", []).append(None if None in row.values() else (row["ip"] or row["v3b"]))
    out = {}
    for k, v in fails.items():
        ok = [x for x in v if x is not None]
        out[k] = (sum(ok) / len(ok) if ok else float("nan"), len(ok))
    return out


def test_unit_guard_3_replicate_shares_per_sensor_for_family_and_scene_clusters_by_hand():
    rows = []
    for i in range(6):
        for rep in range(2):
            rows.append({"capture": "T2", "sensor": "ip", "true_vol_ml": 100.0, "family": f"f{i}", "scene": f"s{2 * i + rep}"})
    for rep in range(2):
        rows.append({"capture": "T2", "sensor": "v3b", "true_vol_ml": 100.0, "family": "f0", "scene": f"s{rep}"})          # the v3b table has rows in one family only: most replicates have no row
    rows.append({"capture": "T0", "sensor": "ip", "true_vol_ml": 100.0, "family": "f1", "scene": "s2"})                    # a T0 row is never read
    fit = pd.DataFrame(rows)
    err = {0: 0.02, 1: 0.02, 2: 0.10, 3: 0.10, 4: 0.10, 5: 0.02}
    cand = np.array([100.0 * (1 + err[int(r["family"][1:])]) for r in rows[:12]] + [103.0, 103.0, 1000.0])
    c2 = np.array([95.0] * 14 + [1.0])
    B = 300
    r = FL.guard3_shares(fit, {"L1": cand, "C2": c2}, ["L1"], B)
    for cluster, seed in (("family", FL.SEED_FAMILY), ("scene", FL.SEED_SCENE)):
        want = brute_shares(fit, cand, c2, B, seed, cluster)
        got = r["L1"][cluster]
        assert got["ip"]["share_fail"] == pytest.approx(want["ip"][0], abs=1e-12) and got["ip"]["n_valid"] == want["ip"][1], cluster
        assert got["v3b"]["n_valid"] == want["v3b"][1] and got["either"]["n_valid"] == want["both"][1] and got["either"]["share_fail"] == pytest.approx(want["both"][0], abs=1e-12)
        assert got["v3b"]["share_fail"] == 0.0                                           # |+3| never exceeds |-5|
        assert 0.0 < got["ip"]["share_fail"] < 1.0 and got["v3b"]["n_valid"] < B         # replicates without a drawn v3b row are left out
    assert r["L1"]["family"]["ip"]["share_fail"] != r["L1"]["scene"]["ip"]["share_fail"]     # different cluster kinds, different seeds, different draws
    same = FL.guard3_shares(fit, {"L1": c2, "C2": c2}, ["L1"], 50)                         # a candidate equal to C2 never fails (inclusive)
    assert same["L1"]["family"]["ip"]["share_fail"] == 0.0 and same["L1"]["scene"]["either"]["share_fail"] == 0.0


# ------------------------------------------------------------------ the identity gate on hand-made plates: this module's folds and fit loop against the study's own functions
def toy_plates(n_fam: int = 8, seed: int = 5) -> pd.DataFrame:
    """Eight families, three plates each (a plate holds one family, except `s_mix` with two items of f0 and two of f1), every plate in three cells (T2 / ip, T2 / v3b, T0 / ip), three items per cell."""
    rng = np.random.default_rng(seed)
    rows = []

    def add(f, scene, cap, sen, i):
        vt, A = float(rng.uniform(4, 150)), float(rng.uniform(6, 40))
        rows.append({"celltag": f"A_{cap}_{sen}", "set": "A", "capture": cap, "sensor": sen, "scene": scene, "item_id": i, "family": f, "true_vol_ml": vt, "geom_vol_ml": vt * float(rng.uniform(0.7, 1.6)),
                     "dual_v_carve": vt + float(rng.uniform(0.2, 3.5)) * A / 10.0, "dual_v_plane": vt * float(rng.uniform(0.6, 1.2)), "f_footprint_cm2": A, "height_med_mm": float(rng.uniform(5, 60)),
                     "dual_sigma_mm": float(rng.uniform(2, 12)), "dual_interface_cm2": float(rng.uniform(0, 80))})
    for fi in range(n_fam):
        for k in range(3):
            for cap, sen in (("T2", "ip"), ("T2", "v3b"), ("T0", "ip")):
                for i in range(3):
                    add(f"f{fi}", f"s_f{fi}_{k}", cap, sen, i)
    for cap, sen in (("T2", "ip"), ("T2", "v3b"), ("T0", "ip")):
        for f in ("f0", "f1"):
            for i in range(2):
                add(f, "s_mix", cap, sen, 10 + i)
    return pd.DataFrame(rows)


def study_published(fit: pd.DataFrame, smap: dict, B: int) -> dict:
    """What the size-policy study's own code publishes for these rows (selection_context pieces, RP.scores_table, lofo_folds, deployed_params), so that the gate compares against that code."""
    from eval import size_policy_run as RUN
    rec = []
    outs = SS.lofo_outputs(fit, smap, record=rec)
    fam, scn = SS.Draws(fit["family"].astype(str), B, SS.SEED_FAMILY), SS.Draws(fit["scene"].astype(str), B, SS.SEED_SCENE)
    boot = {"family": SS.TableBoot(fit, outs, fam, "family"), "scene": SS.TableBoot(fit, outs, scn, "scene")}
    dep = SS.fit_params(fit)
    ctx = {"scores": SS.scores(fit, outs), "deployed_params": dep, "score_ci": {k: {p: boot[k].score_ci(p) for p in outs} for k in boot},
           "table_ci": {k: {p: {f"{c}/{s}": boot[k].table_ci(p, c, s) for c, s in SS.SCORE_TABLES} for p in outs} for k in boot},
           "score_diff": {k: {p: {ref: boot[k].score_diff(p, ref) for ref in ("P0", "P2")} for p in outs} for k in boot}}
    return {"folds": pd.DataFrame(rec, columns=["family", "n_train_rows", "n_test_rows"]), "scores": FB.RP.scores_table(ctx), "deployed": json.loads(json.dumps(dep, default=float)),
            "fit_rows_sha256": RUN.fit_rows_sha256(fit), "n_fit_rows": int(len(fit)), "files": {}}


def test_unit_this_modules_folds_and_fit_loop_reproduce_the_studys_out_of_fold_outputs_for_p2_and_p4():
    fit = toy_plates()
    smap = SS.scene_family_map(fit[["family", "scene"]])
    mine = FL.lofo_study_policies(fit, smap)
    rec = []
    ref = SS.lofo_outputs(fit, smap, policies=("P2", "P4"), record=rec)
    assert np.array_equal(mine["P2"]["oof"], ref["P2"]) and np.array_equal(mine["P4"]["oof"], ref["P4"])
    assert [(r["family"], r["n_train"], r["n_test"]) for r in mine["P4"]["folds"]] == [tuple(x) for x in rec]
    assert len({r["params"] for r in mine["P4"]["folds"]}) >= 2                          # the folds do choose different numbers
    dep = SS.fit_params(fit, ("P2", "P4"))
    assert mine["P2"]["deployed"]["params"][0] == dep["P2"]["b"] and mine["P4"]["deployed"]["params"] == (dep["P4"]["tau"], dep["P4"]["k"])
    assert mine["P4"]["deployed"]["objective"] == dep["P4"]["objective"] and np.array_equal(mine["P0"], SP.apply("P0", {}, fit["geom_vol_ml"], fit["dual_v_carve"], fit["dual_v_plane"]))
    assert FL.p4_grid()[:5] == [(10.0, 1), (10.0, 2), (10.0, 4), (10.0, 8), (15.0, 1)] and len(FL.p4_grid()) == 28


def test_unit_the_identity_record_passes_on_the_studys_own_numbers_and_fails_on_a_changed_number_fold_hash_or_parameter():
    B = 120
    fit = toy_plates()
    smap = SS.scene_family_map(fit[["family", "scene"]])
    pub = study_published(fit, smap, B)
    rec = FL.identity_record(fit, smap, pub, B)
    assert rec["all_equal"] is True and rec["n_numbers_required"] == rec["n_equal_required"] == 50 and rec["folds"]["n_folds"] == 8 == rec["folds"]["n_folds_published"]
    assert rec["oof"]["P2"]["n_unequal"] == 0 == rec["oof"]["P4"]["n_unequal"] and rec["scores"]["P4"]["n_columns"] == 25 and rec["control_without_the_scene_rule"]["has_teeth"] is True
    assert rec["scores"]["P2"]["params_text"]["equal"] and rec["scores"]["P4"]["params_text"]["equal"] and rec["per_fold_parameters"]["note"]
    assert rec["scores"]["P0"]["required"] is False and rec["scores"]["P4"]["required"] is True

    def changed(fn):
        p = {k: (v.copy() if hasattr(v, "copy") else json.loads(json.dumps(v)) if isinstance(v, dict) else v) for k, v in pub.items()}
        fn(p)
        return FL.identity_record(fit, smap, p, B)

    def bump(col, arm, delta):
        def f(p):
            p["scores"].loc[p["scores"]["policy"] == arm, col] += delta
        return f

    def fold_size(p):
        p["folds"].loc[3, "n_train_rows"] += 1

    def set_key(*path_and_value):
        *path, value = path_and_value

        def f(p):
            d = p
            for k in path[:-1]:
                d = d[k]
            d[path[-1]] = value if not callable(value) else value(d[path[-1]])
        return f
    r = changed(bump("score_scn_hi", "P4", 1e-6))
    assert r["all_equal"] is False and r["n_equal_required"] == 49 and r["scores"]["P4"]["columns"]["score_scn_hi"]["equal"] is False
    r = changed(bump("d_P0", "P2", 5e-10))
    assert r["all_equal"] is True and r["scores"]["P2"]["columns"]["d_P0"]["bitwise_equal"] is False       # inside the 1e-9 tolerance
    r = changed(bump("d_P0", "P2", 2e-8))
    assert r["all_equal"] is False and r["scores"]["P2"]["columns"]["d_P0"]["equal"] is False
    r = changed(bump("score", "P0", 1.0))                                                                  # P0 is an extra: its columns are reported, the verdict does not need them
    assert r["all_equal"] is True and r["scores"]["P0"]["n_equal"] == 24
    r = changed(fold_size)
    assert r["all_equal"] is False and r["folds"]["equal"] is False and len(r["folds"]["differences"]) == 1
    r = changed(set_key("fit_rows_sha256", "0" * 64))
    assert r["all_equal"] is False and r["fit_rows_sha256"]["equal"] is False
    r = changed(set_key("deployed", "P4", "tau", 999.0))
    assert r["all_equal"] is False and r["deployed"]["P4"]["equal"] is False
    r = changed(set_key("deployed", "P2", "b", lambda b: b + 1e-6))
    assert r["all_equal"] is False and r["deployed"]["P2"]["equal"] is False
    r = changed(set_key("n_fit_rows", lambda n: n + 1))
    assert r["all_equal"] is False
    r = changed(lambda p: p["scores"].__setitem__("params", p["scores"]["params"].str.replace("tau", "TAU")))
    assert r["all_equal"] is False and r["scores"]["P4"]["params_text"]["equal"] is False
    assert FL.same_number(1.0, 1.0 + 5e-10) and not FL.same_number(1.0, 1.0 + 2e-9) and FL.same_number(float("nan"), float("nan")) and not FL.same_number(float("nan"), 1.0)


def test_unit_later_stages_refuse_without_a_passed_committed_identity_record_and_when_the_loop_changed(tmp_path):
    with pytest.raises(SystemExit) as e:
        FL.require_identity(tmp_path, REPO, allow_dirty=True)
    assert "identity.json is missing" in str(e.value)
    (tmp_path / "identity.json").write_text(json.dumps({"all_equal": False, "loop_sha256": FL.loop_sha256()}))
    with pytest.raises(SystemExit) as e:
        FL.require_identity(tmp_path, REPO, allow_dirty=True)
    assert "did not pass" in str(e.value)
    (tmp_path / "identity.json").write_text(json.dumps({"all_equal": True, "loop_sha256": "0" * 64}))
    with pytest.raises(SystemExit) as e:
        FL.require_identity(tmp_path, REPO, allow_dirty=True)
    assert "differs from the one the identity gate certified" in str(e.value)
    (tmp_path / "identity.json").write_text(json.dumps({"all_equal": True, "loop_sha256": FL.loop_sha256()}))
    assert FL.require_identity(tmp_path, REPO, allow_dirty=True)["all_equal"] is True
    with pytest.raises(SystemExit) as e:
        FL.require_identity(tmp_path, tmp_path, allow_dirty=False)                          # a file outside the repository (or untracked) is not a committed record
    assert "not committed" in str(e.value)
    assert len(FL.loop_sha256()) == 64


def test_unit_the_declaration_and_clean_code_refusals(tmp_path):
    doc = tmp_path / "d.md"
    doc.write_text("## 7. Stage 3, declaration: x\nchanged\n")
    with pytest.raises(SystemExit) as e:
        FL.require_declaration(REPO, doc, allow_dirty=True)
    assert "differs from the planner's text" in str(e.value)
    with pytest.raises(SystemExit) as e:
        FL.require_declaration(REPO, tmp_path / "missing.md", allow_dirty=True)
    assert "missing or differs" in str(e.value)
    st = FL.code_state(tmp_path)                                                           # not a git repository: the state cannot be told, so a normal run refuses
    assert st["code_dirty"] is None
    with pytest.raises(SystemExit):
        FL.require_clean_code(False, tmp_path)
    assert FL.require_clean_code(True, tmp_path)["code_dirty"] is None
