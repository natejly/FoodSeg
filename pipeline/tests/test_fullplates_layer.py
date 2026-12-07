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
    with pytest.raises(ValueError, match="duplicate"):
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
    assert c("L8", (2.0, 0.75)) == pytest.approx(_blend(80.0, 94.0, 0.75), rel=1e-14) and c("L8", (2.0, 0.75)) != pytest.approx(_blend(94.0, 80.0, 0.75), rel=1e-6)   # w = 0.5 is symmetric: 0.75 on the plane term
    assert c("L5", (2.0, 1.0, 0.1, 0.25)) != pytest.approx(_blend(92.0, 1.1 * 76.0, 0.25), rel=1e-6)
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


# ------------------------------------------------------------------ the four real cells
def write_runs(tmp_path, sigma_carve=None, area_carve=None, vc_shift=0.0, drop=None):
    runs = tmp_path / "real"
    runs.mkdir()
    cells = []
    spec = {"20261017_000001": {"sigma": 2.0, "items": {"kiwi": (100.0, 90.0, 95.0, 30.0, 90.0), "yam": (260.0, 250.0, 240.0, 60.0, 250.0)}},
            "20261017_000002": {"sigma": 4.0, "items": {"kiwi": (80.0, 80.0, 70.0, 32.0, 90.0)}}}
    for scan, sp in spec.items():
        for mode in ("auto", "carve"):
            items = []
            for name, (vs, vc, vp, area, truth) in sp["items"].items():
                items.append({"name": name, "volume_ml": vs if mode == "auto" else vc + (vc_shift if mode == "carve" else 0.0), "volume_plane_ml": vp, "footprint_cm2": area if (mode == "auto" or area_carve is None) else area_carve})
            j = {"scan": scan, "mode": mode, "gate": {"sigma_mm": sp["sigma"] if (mode == "auto" or sigma_carve is None) else sigma_carve}, "items": items}
            if drop != (scan, mode):
                (runs / f"{scan}_scan__nall_p0_{mode}.json").write_text(json.dumps(j))
        for name, (vs, vc, vp, area, truth) in sp["items"].items():
            cells.append({"scan": scan, "item": name, "truth_ml": truth, "vs": vs, "vc": vc, "vp": vp})
    csv = tmp_path / "real_cells.csv"
    pd.DataFrame(cells).to_csv(csv, index=False)
    return runs, csv


def test_unit_the_real_cells_are_built_from_the_runs_and_checked_against_the_published_cells(tmp_path):
    runs, csv = write_runs(tmp_path)
    df, src = FL.build_real_cells(runs, csv)
    assert list(df.columns) == list(FL.REAL_COLS) and len(df) == 3
    k = df[(df["scan"] == "20261017_000001") & (df["item"] == "kiwi")].iloc[0]
    assert (k["vs"], k["vc"], k["vp"], k["area_cm2"], k["sigma_mm"], k["truth_ml"]) == (100.0, 90.0, 95.0, 30.0, 2.0, 90.0)           # Vs and Vp from the auto run, Vc from the carve run
    assert df[df["scan"] == "20261017_000002"]["sigma_mm"].tolist() == [4.0] and len(src) == 5 and all(len(v) == 64 for v in src.values())
    for kw, msg in (({"sigma_carve": 3.0}, "sigma differs"), ({"area_carve": 31.0}, "footprint differs"), ({"vc_shift": 1e-3}, "differs from real_cells.csv")):
        d = tmp_path / msg.split()[0]
        d.mkdir()
        r2, c2 = write_runs(d, **kw)
        with pytest.raises(ValueError) as e:
            FL.build_real_cells(r2, c2)
        assert msg in str(e.value)
    d = tmp_path / "missing"
    d.mkdir()
    r3, c3 = write_runs(d, drop=("20261017_000002", "carve"))
    with pytest.raises(FileNotFoundError):
        FL.build_real_cells(r3, c3)


def test_unit_the_real_readout_by_hand_d_of_carve_and_plane_ape_of_every_arm_and_the_l1_share():
    cells = pd.DataFrame({"scan": ["s1", "s1"], "item": ["a", "b"], "truth_ml": [100.0, 200.0], "vs": [110.0, 190.0], "vc": [110.0, 190.0], "vp": [95.0, 180.0], "area_cm2": [40.0, 50.0], "sigma_mm": [2.0, 2.0]})
    dep = {"L1": (2.5,), "L2": (0.5,), "L3": (1.0, 0.1), "L4": (2.5, 0.75), "L5": (2.0, 1.0, 0.1, 0.25), "L6": (1.0,), "P2": (-0.1,)}
    sim = {"carve": {"ip": 2.0, "v3b": 2.0}, "plane": {"ip": -1.5, "v3b": -1.5}}
    r = FL.real_readout(cells, dep, sim)
    p0, p1 = r["per_cell"]
    assert p0["d_carve_mm"] == pytest.approx(10 * 10.0 / 40.0) and p1["d_carve_mm"] == pytest.approx(10 * -10.0 / 50.0)             # d = 10 (V - Vt) / A: +2.5 and -2.0 mm
    assert p0["d_plane_mm"] == pytest.approx(-1.25) and p1["d_plane_mm"] == pytest.approx(-4.0)
    assert r["median_d_carve_mm"] == pytest.approx(0.25) and r["median_d_plane_mm"] == pytest.approx(-2.625)
    assert p0["R0_ape"] == pytest.approx(10.0) and p0["C2_ape"] == pytest.approx(5.0) and p0["L1_ml"] == pytest.approx(110.0 - 10.0) and p0["L1_ape"] == pytest.approx(0.0)
    assert p0["l1_removed_pct_of_truth"] == pytest.approx(10.0) and p1["L1_ml"] == pytest.approx(190.0 - 12.5)
    assert p0["L2_ml"] == pytest.approx(110.0 - 1.0 * 40.0 / 10.0)                                                                  # t = k s = 1 mm
    assert p0["C1_ml"] == pytest.approx(_blend(95.0, 110.0, 0.75)) and p0["P2_ml"] == pytest.approx(110.0 * np.exp(-0.1))
    assert p0["L3_ml"] == pytest.approx(1.1 * (95.0 - 4.0)) and p0["L5_ml"] == pytest.approx(_blend(1.1 * (95.0 - 4.0), 110.0 - 8.0, 0.25))
    assert "L6_ml" not in p0 and set(r["not_computed"]) == {"L6", "L7", "L8"} and r["n_cells"] == 2
    assert r["arms"]["R0"]["median_ape"] == pytest.approx(7.5) and r["arms"]["L1"]["median_signed"] == pytest.approx(np.median([0.0, 100 * (177.5 - 200.0) / 200.0]))
    assert r["seen"] is False and r["median_l1_removed_pct"] == pytest.approx(np.median([10.0, 100 * 12.5 / 200.0]))                 # 0.25 mm is below half of 2.0 mm
    assert FL.seen_on_real(1.0, 2.0) is True and FL.seen_on_real(1.0 - 1e-6, 2.0) is False and FL.seen_on_real(0.999999999999, 2.0) is True and FL.seen_on_real(-1.0, 2.0) is False


def test_unit_the_simulated_d_at_80_ml_and_above_is_read_from_the_thickness_table():
    th = pd.DataFrame([{"sensor": s, "band": b, "dish": dsh, "arm": a, "d_median_mm": v} for s, v0 in (("ip", 1.0), ("v3b", 5.0)) for b in (">=80", "40-80") for dsh in ("all", "at floor") for a, v in (("CV", v0 + (b == ">=80") + (dsh == "all") / 10), ("C2", -v0))])
    out = FL.sim_d_from_thickness(th)
    assert out["carve"] == {"ip": pytest.approx(2.1), "v3b": pytest.approx(6.1)} and out["plane"] == {"ip": -1.0, "v3b": -5.0}


# ------------------------------------------------------------------ expectations, judged mechanically
def facts(**kw):
    f = {"l1_fold_t": [2.0, 2.5, 3.0], "scores": {c: 14.0 for c in FL.CAND_ORDER} | {"L1": 10.0, "L2": 10.5, "C2": 12.7, "L4": 9.5, "L5": 9.9}, "first_selected": "L1",
         "band_medians": {s: {"<10": {"L1": 50.0, "L6": 40.0, "L7": 45.0}, "10-20": {"L1": 30.0, "L6": 25.0, "L7": 35.0}} for s in FL.SENSORS},
         "sa": {s: {"median_below": 1.5, "median_rest": 1.0} for s in FL.SENSORS}, "real": {"median_d_carve": 1.0, "sim_d_carve_ge80_ip": 2.1, "median_l1_signed": -4.0}}
    f.update(kw)
    return f


def verdicts(**kw):
    return {r["id"]: r["verdict"] for r in FL.judge_expectations(facts(**kw))}


def test_unit_the_expectations_a_to_d_at_their_limits():
    v = verdicts()
    assert list(v) == list(FL.EXPECT_IDS) and v["a"] == "held" and v["b"] == "held" and v["c"] == "held" and v["d"] == "held"
    assert verdicts(l1_fold_t=[2.0, 3.0])["a"] == "held" and verdicts(l1_fold_t=[2.0, 3.0 + 1e-6])["a"] == "failed" and verdicts(l1_fold_t=[1.5, 2.5])["a"] == "failed"
    sc = lambda l1, c2=12.7, l2=10.5: {c: 14.0 for c in FL.CAND_ORDER} | {"L1": l1, "L2": l2, "C2": c2, "L4": 9.5}                           # noqa: E731
    assert verdicts(scores=sc(9.0))["b"] == "held" and verdicts(scores=sc(12.0))["b"] == "held" and verdicts(scores=sc(8.99))["b"] == "failed" and verdicts(scores=sc(12.01))["b"] == "failed"
    assert verdicts(scores=sc(11.0, c2=11.0))["b"] == "failed" and verdicts(scores=sc(11.0, c2=11.0 + 1e-6))["b"] == "held"                      # strictly below C2
    assert verdicts(scores=sc(10.0, l2=10.0))["d"] == "held" and verdicts(scores=sc(10.0, l2=9.9))["d"] == "failed" and verdicts(scores=sc(10.0, l2=10.0 - 5e-10))["d"] == "held"
    bm = lambda ip, v3b: {"ip": {"<10": {"L1": ip}}, "v3b": {"<10": {"L1": v3b}}}                                                             # noqa: E731
    base = facts()["band_medians"]
    for ip, v3b, want in ((30.0, 80.0, "held"), (29.9, 50.0, "failed"), (50.0, 80.1, "failed"), (157.0, 50.0, "failed")):
        b = {s: {**base[s], "<10": {**base[s]["<10"], "L1": x}} for s, x in (("ip", ip), ("v3b", v3b))}
        assert verdicts(band_medians=b)["c"] == want, (ip, v3b)


def test_unit_the_expectation_e_is_three_statements_judged_each_on_its_own():
    sc = {c: 14.0 for c in FL.CAND_ORDER} | {"L1": 10.0, "L2": 11.0, "C2": 12.7}
    v = verdicts(scores=sc | {"L4": 9.5, "L5": 9.9}, first_selected="L1")
    assert (v["e1"], v["e2"], v["e3"]) == ("held", "held", "held")                       # L4 best by 0.4 points, the rule returns L1
    v = verdicts(scores=sc | {"L8": 9.0, "L4": 9.9}, first_selected="L4")
    assert (v["e1"], v["e2"], v["e3"]) == ("held", "held", "held")                       # L8 counts as a best candidate, margin 0.9
    v = verdicts(scores=sc | {"L4": 9.0, "L5": 10.0}, first_selected="L6")
    assert (v["e1"], v["e2"], v["e3"]) == ("held", "failed", "failed")                   # the margin to L1 (10.0) is exactly 1.0: not below 1.0
    v = verdicts(scores=sc | {"L4": 9.0, "L5": 9.9999999}, first_selected="L4")
    assert v["e2"] == "held" and v["e3"] == "held"
    v = verdicts(scores=sc | {"L1": 8.0}, first_selected="L1")
    assert (v["e1"], v["e3"]) == ("failed", "held") and v["e2"] == "failed"              # L1 best (8.0), next 14.0 or lower: margin large
    v = verdicts(scores=sc | {"L7": 9.0, "L4": 9.2}, first_selected="L7")
    assert (v["e1"], v["e2"], v["e3"]) == ("failed", "held", "failed")                   # L7 is not among L4, L5, L8
    r = {x["id"]: x["came_out"] for x in FL.judge_expectations(facts(scores=sc | {"L4": 9.5}, first_selected="L1"))}
    assert "L4" in r["e1"] and "margin 0.50" in r["e2"] and "L1" in r["e3"]


def test_unit_the_expectation_f_on_the_real_cells_and_not_judged_without_them():
    assert verdicts()["f1"] == "held" and verdicts()["f2"] == "held"
    real = lambda d, s, sim=2.1: {"median_d_carve": d, "sim_d_carve_ge80_ip": sim, "median_l1_signed": s}                                      # noqa: E731
    assert verdicts(real=real(0.5, -4.0))["f1"] == "held" and verdicts(real=real(1.5, -4.0))["f1"] == "held" and verdicts(real=real(0.49, -4.0))["f1"] == "failed" and verdicts(real=real(1.51, -4.0))["f1"] == "failed"
    assert verdicts(real=real(1.4, -4.0, sim=1.4))["f1"] == "failed" and verdicts(real=real(1.4, -4.0, sim=1.41))["f1"] == "held"            # below the simulated d: strict
    assert verdicts(real=real(1.0, -10.0))["f2"] == "held" and verdicts(real=real(1.0, -1.0))["f2"] == "held" and verdicts(real=real(1.0, -10.5))["f2"] == "failed" and verdicts(real=real(1.0, -0.5))["f2"] == "failed"
    assert verdicts(real=real(1.0, 2.0))["f2"] == "failed"
    n = verdicts(real=None)
    assert n["f1"] == "not judged" and n["f2"] == "not judged"


def test_unit_the_expectation_g_is_conditional_on_the_carve_boundary_of_the_small_items():
    sa = lambda b, r: {s: {"median_below": b, "median_rest": r} for s in FL.SENSORS}                                                          # noqa: E731
    assert verdicts(sa=sa(1.0, 1.0))["g"] == "condition not met" and verdicts(sa=sa(0.9, 1.0))["g"] == "condition not met"                    # not above: strict
    one = {"ip": {"median_below": 2.0, "median_rest": 1.0}, "v3b": {"median_below": 1.0, "median_rest": 1.0}}
    assert verdicts(sa=one)["g"] == "condition not met"                                                                                       # both sensor models must show it
    assert verdicts(sa=sa(1.5, 1.0))["g"] == "held"                                                                                           # L6 or L7 lower than L1 in all four cells
    bm = facts()["band_medians"]
    worse = {s: {b: dict(bm[s][b]) for b in bm[s]} for s in bm}
    worse["v3b"]["10-20"]["L6"], worse["v3b"]["10-20"]["L7"] = 30.0, 31.0                                                                      # best of L6 and L7 equals L1 in one cell
    assert verdicts(sa=sa(1.5, 1.0), band_medians=worse)["g"] == "failed"
    ok = {s: {b: dict(bm[s][b]) for b in bm[s]} for s in bm}
    ok["ip"]["<10"]["L6"], ok["ip"]["<10"]["L7"] = 60.0, 49.9                                                                                   # L7 is the lower one: that is enough
    assert verdicts(sa=sa(1.5, 1.0), band_medians=ok)["g"] == "held"
    r = {x["id"]: x["came_out"] for x in FL.judge_expectations(facts(sa=sa(0.5, 1.0)))}
    assert r["g"].startswith("condition not met") and "iphone_v2" in r["g"] and "lidar_v3b" in r["g"]
    t = FL.reading_texts()
    assert set(t) == {"a", "b", "c", "d", "e1", "e2", "e3", "f1", "f2", "g"} and "2.0, 3.0" in t["a"] and "30, 80" in t["c"] and "strict" in t["g"]
    assert set(FL.EXPECT_TEXT) == set(FL.EXPECT_IDS)


def test_unit_the_declared_expectation_sentences_are_in_the_planners_text():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    sec = doc[doc.index("## 7. Stage 3, declaration"):]
    for i in ("a", "b", "c", "d", "f1", "g"):
        text = FL.EXPECT_TEXT[i]
        assert text in sec, i
    assert "(e) L4 or L5 is the best candidate by a small margin, and the selection rule returns L1 or L4" in sec


# ------------------------------------------------------------------ read-out tables
def test_unit_ranks_and_spearman_use_average_ranks_for_ties():
    assert FL.ranks([10, 20, 20, 30]).tolist() == [1.0, 2.5, 2.5, 4.0] and FL.ranks([3.0, 1.0, 2.0]).tolist() == [3.0, 1.0, 2.0] and FL.ranks([5, 5, 5]).tolist() == [2.0, 2.0, 2.0]
    assert FL.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0) and FL.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert FL.spearman([1, 2, 3, 4, 5], [1, 100, 3, 4, 5]) == pytest.approx(np.corrcoef(FL.ranks([1, 2, 3, 4, 5]), FL.ranks([1, 100, 3, 4, 5]))[0, 1])
    assert FL.spearman([1, 2, 2, 3], [1, 2, 3, 3]) == pytest.approx(np.corrcoef([1, 2.5, 2.5, 4], [1, 2, 3.5, 3.5])[0, 1]) and np.isnan(FL.spearman([1, 1, 1], [1, 2, 3]))
    assert FL.spearman([1, 2, 3, 4], [1, 4, 9, 16]) == pytest.approx(1.0)                          # monotone, not linear


def test_unit_quartile_bins_edges_go_to_the_upper_bin_and_non_finite_values_have_their_own_group():
    b, e = FL.quartile_bins([1, 2, 3, 4, 5])
    assert e.tolist() == [2.0, 3.0, 4.0] and b.tolist() == [0, 1, 2, 3, 3]
    b, e = FL.quartile_bins([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, np.nan])
    assert e.tolist() == [2.75, 4.5, 6.25] and b.tolist() == [0, 0, 1, 1, 2, 2, 3, 3, -1]


def test_unit_the_layer_table_bins_the_quantities_and_counts_items_and_plates():
    n = 8
    df = pd.DataFrame({"true_vol_ml": [100.0] * n, "f_footprint_cm2": [10.0] * n, "dual_sigma_mm": np.arange(1.0, 9.0), "height_med_mm": [10, 20, 30, 40, 50, 60, 70, np.nan],
                       "dual_interface_cm2": [10.0] * n, "scene": ["a", "a", "b", "b", "c", "c", "d", "d"], "dish": ["at floor"] * 4 + ["above floor"] * 3 + ["missing"], "nbr": ["alone"] * 8})
    v = 100.0 + np.arange(1.0, 9.0)                                                                  # d = 10 (V - Vt) / A = 1, 2, ..., 8 mm
    t = FL.layer_table(df, v, "ip")
    s = t[t["quantity"] == "s (mm)"].set_index("bin")
    assert s.loc["all", "spearman_rho"] == pytest.approx(1.0) and s.loc["all", "n_items"] == 8 and s.loc["Q1", "n_items"] == 2 and s.loc["Q1", "n_plates"] == 1
    assert s.loc["Q1", "d_median_mm"] == pytest.approx(1.5) and s.loc["Q4", "d_median_mm"] == pytest.approx(7.5) and s.loc["Q4", "q_min"] == 7.0 and s.loc["Q4", "q_max"] == 8.0
    h = t[t["quantity"] == "height (mm)"].set_index("bin")
    assert h.loc["missing", "n_items"] == 1 and h.loc["all", "n_items"] == 7 and h.loc["all", "spearman_rho"] == pytest.approx(1.0)       # the missing height is left out of the correlation
    sa = t[t["quantity"] == "S / A"].set_index("bin")
    assert np.isnan(sa.loc["all", "spearman_rho"]) and sa.loc["all", "n_items"] == 8                    # S / A is constant: no correlation
    dish = t[t["quantity"] == "dish offset"].set_index("bin")
    assert dish.loc["at floor", "n_items"] == 4 and dish.loc["at floor", "d_median_mm"] == pytest.approx(2.5) and dish.loc["missing", "n_plates"] == 1
    assert set(t[t["quantity"] == "neighbour"]["bin"]) == {"alone"} and set(t["sensor"]) == {"ip"}


def test_unit_the_strata_and_plate_tables_by_hand():
    d = pd.DataFrame({"scene": ["a", "a", "b", "b"], "family": ["x", "x", "y", "y"], "true_vol_ml": [5.0, 50.0, 8.0, 100.0], "dual_path_plane": [0, 0, 1, 1],
                      "band": pd.Categorical(["<10", "40-80", "<10", ">=80"], categories=list(SS.BAND_LABELS), ordered=True), "path": ["carve", "carve", "plane", "plane"], "nbr": ["alone"] * 4})
    outs = {"R0": np.array([10.0, 50.0, 8.0, 100.0]), "L1": np.array([5.0, 55.0, 8.0, 90.0])}
    t = FL.strata_tables({"U": (d, outs)}, arms=("R0", "L1"))
    x = t[(t["by"] == "band") & (t["group"] == "<10") & (t["arm"] == "R0")].iloc[0]
    assert x["n"] == 2 and x["median_ape"] == pytest.approx(50.0) and x["n_scenes"] == 2 and x["n_families"] == 2
    y = t[(t["by"] == "path") & (t["group"] == "carve") & (t["arm"] == "L1")].iloc[0]
    assert y["median_ape"] == pytest.approx(5.0) and y["median_signed"] == pytest.approx(5.0) and y["d_median_vs_R0"] == pytest.approx(5.0 - 50.0)      # R0 on the two carve items: APE 100 and 0
    assert set(t["by"]) == {"all", "band", "path", "nbr"} and t[(t["by"] == "all")]["n"].iloc[0] == 4
    p = FL.plates_tables({"U": (d, outs)}, arms=("R0", "L1"))
    a_all = p[(p["group"] == "all") & (p["arm"] == "L1")].iloc[0]
    assert a_all["n_plates"] == 2 and a_all["n_items"] == 4
    assert a_all["median_ape"] == pytest.approx(np.median([100 * abs(60.0 / 55.0 - 1.0), 100 * abs(98.0 / 108.0 - 1.0)]))
    assert p[(p["group"] == "carve plates") & (p["arm"] == "R0")]["n_plates"].iloc[0] == 1 and p[(p["group"] == "plane plates") & (p["arm"] == "R0")]["median_ape"].iloc[0] == 0.0
    d2 = d.assign(dual_path_plane=[0, 1, 1, 1])
    with pytest.raises(ValueError):
        FL.plates_tables({"U": (d2, outs)}, arms=("R0",))


# ------------------------------------------------------------------ the stages on hand-made rows: units, scores, guards, the chain, the generated blocks
def toy_rows() -> FB.Rows:
    """FIT rows (set A, three cells), validation plates (C_T2_ip) and older plates (D_T0_ip, D_T2_ip) of hand-made values with the strata columns of stage 1."""
    fit = toy_plates()
    sub = fit[fit["family"].isin(["f2", "f3"]) & (fit["celltag"] == "A_T2_ip")]
    val = sub.assign(celltag="C_T2_ip", set="C", scene=sub["scene"].str.replace("s_", "c_"), family=sub["family"] + "c").reset_index(drop=True)
    old0 = fit[fit["family"].isin(["f4"]) & (fit["celltag"] == "A_T0_ip")].assign(celltag="D_T0_ip", set="D", scene=lambda d: d["scene"].str.replace("s_", "d_"))
    old2 = fit[fit["family"].isin(["f4"]) & (fit["celltag"] == "A_T2_ip")].assign(celltag="D_T2_ip", set="D", scene=lambda d: d["scene"].str.replace("s_", "d_"))
    df = pd.concat([fit, val, old0, old2], ignore_index=True)
    df["dual_path_plane"] = df["scene"].map(lambda s: sum(map(ord, s)) % 2)
    df["f_x_n_nbr"] = (df["item_id"] % 3).astype(float)
    df["f_sl_dish_dz_mm"] = np.where(df["item_id"] % 4 == 0, 7.0, 5.0)
    df["name"], df["hold"], df["scored"], df["n_gt"], df["recipe"] = "x", 0, True, 1, "v1"
    return FB.Rows(FB.add_strata(df), None, {"rows_usable": int(len(df))})


def toy_fits(rows):
    return FL.fit_candidates(rows.fit, SS.scene_family_map(rows.fit[["family", "scene"]]))


def test_unit_the_units_hold_the_fit_rows_out_of_fold_and_the_other_plates_with_the_numbers_of_the_all_rows_fit():
    rows = toy_rows()
    fits = toy_fits(rows)
    units = FL.unit_data(rows, fits)
    assert list(units) == list(FL.UNITS3)
    for unit, (cap, sen) in FL.FIT_UNITS3.items():
        d, o = units[unit]
        m = SS.table_mask(rows.fit.reset_index(drop=True), cap, sen)
        assert len(d) == int(m.sum()) and set(o) == set(FL.CAND_ORDER) | {"P2", "R0", "C2", "C1", "CV"}
        for cid in FL.CAND_ORDER:
            assert np.array_equal(o[cid], np.asarray(fits[cid]["oof"])[m])                                 # out of fold, sliced by cell
        assert np.array_equal(o["P2"], np.asarray(fits["P2"]["oof"])[m]) and np.array_equal(o["CV"], d["dual_v_carve"].to_numpy())
    d, o = units["C_T2_ip"]
    assert set(d["celltag"]) == {"C_T2_ip"} and np.array_equal(o["L4"], FL.candidate("L4", fits["L4"]["deployed"]["params"], FL.inputs(d)))
    assert np.array_equal(o["P2"], FL.p2_volumes(d, fits["P2"]["deployed"]["params"][0])) and set(units["D_T0_ip"][0]["celltag"]) == {"D_T0_ip"}
    assert FL.oof_outputs(rows.fit.reset_index(drop=True), fits)["L5"] is not None


def test_unit_the_core_numbers_have_the_score_the_guards_and_the_success_numbers_of_every_candidate():
    rows = toy_rows()
    fits = toy_fits(rows)
    core = FL.core_numbers(rows, fits, B=60)
    fit = rows.fit.reset_index(drop=True)
    outs = FL.oof_outputs(fit, fits)
    vt = fit["true_vol_ml"].to_numpy(float)
    for a in FL.ARMS_ALL:
        meds = [float(np.median(SP.ape(outs[a][SS.table_mask(fit, "T2", s)], vt[SS.table_mask(fit, "T2", s)]))) for s in FL.SENSORS]
        assert core["score"]["score"][a] == max(meds)                                                      # the larger of the two T2 medians
    for c in FL.CAND_ORDER:
        sf = core["success_family"][c]
        assert sf["C2"]["hi"] == core["score"]["diff"]["family"][f"{c}-C2"]["hi"] and sf["P2"]["pass"] == (core["score"]["diff"]["family"][f"{c}-P2"]["hi"] < 0)
        assert set(core["guards"][c]) == {"g1", "g2", "g3", "g4", "ok"} and set(core["guard3_shares"][c]) == {"family", "scene"}
        assert core["success_scene"][c]["C2"]["hi"] == core["score"]["diff"]["scene"][f"{c}-C2"]["hi"]
    assert core["first_selected"] == FL.select_candidate(core["score"]["score"])["selected"] and core["n_fit_rows"] == len(fit) and core["n_validation_rows"] == 18
    assert core["deployed"]["L1"] == list(fits["L1"]["deployed"]["params"]) and core["B"] == 60 and core["seeds"] == {"family": 20261204, "scene": 20261205}
    ch = FL.chain_of(json.loads(json.dumps(core, default=float)))                                          # the chain is a pure function of the numbers read back from JSON
    assert 1 <= len(ch["examined"]) <= 3 and (ch["result"] is None) == all(not e["passes"] for e in ch["examined"])
    g = core["guards"]["L1"]
    assert g["g2"]["n"] == 18 and g["g1"]["cells"]["ip"]["n"] >= 0
    # guard 2 uses the validation rows with the all-rows numbers against C1
    val = rows.units["C_T2_ip"].reset_index(drop=True)
    v = FL.deployed_volumes(val, fits)
    assert g["g2"]["cand"] == float(np.median(SP.ape(v["L1"], val["true_vol_ml"].to_numpy(float)))) and g["g2"]["c1"] == float(np.median(SP.ape(v["C1"], val["true_vol_ml"].to_numpy(float))))


def test_unit_the_seed_readout_pairs_share_one_set_of_draws_per_seed_and_cluster():
    rows = toy_rows()
    fits = toy_fits(rows)
    fit = rows.fit.reset_index(drop=True)
    outs = FL.oof_outputs(fit, fits)
    df = FL.seed_readout3(fit, outs, "family", (20270001, 20270002), 40, [("L1", "C2"), ("L1", "P2"), ("L4", "C2")])
    assert list(df["pair"]) == ["L1-C2", "L1-P2", "L4-C2"] * 2 and list(df["seed"]) == [20270001] * 3 + [20270002] * 3 and set(df["cluster"]) == {"family"}
    for s in (20270001, 20270002):
        d = SS.Draws(fit["family"].astype(str), 40, s)
        tb = SS.TableBoot(fit, {a: outs[a] for a in ("L1", "L4", "C2", "P2")}, d, "family", SS.SCORE_TABLES, policies=["L1", "L4", "C2", "P2"])
        want = tb.score_diff("L1", "P2")
        got = df[(df["seed"] == s) & (df["pair"] == "L1-P2")].iloc[0]
        assert (got["diff"], got["lo"], got["hi"]) == (want["diff"], want["lo"], want["hi"]) and bool(got["upper_below_0"]) == bool(want["hi"] < 0)
    cnt = FL.seed_counts3(df)
    assert cnt["L1-C2"]["n_seeds"] == 2 and cnt["L1-C2"]["upper_below_0"] == int(df[df["pair"] == "L1-C2"]["upper_below_0"].sum()) and set(cnt) == {"L1-C2", "L1-P2", "L4-C2"}


def test_unit_the_generated_blocks_state_the_numbers_of_their_inputs_and_the_transfer_sentence_follows_the_reading():
    real = {"seen": False, "seen_fraction": 0.5, "median_d_carve_mm": 0.37, "median_d_plane_mm": -2.0, "sim_d_carve_ge80_mm": {"ip": 2.13, "v3b": 2.0}, "sim_d_plane_ge80_mm": {"ip": -1.59, "v3b": -1.0},
            "per_cell": [{"scan": "s1", "item": "kiwi", "truth_ml": 90.5, "area_cm2": 33.0, "sigma_mm": 2.3, "d_carve_mm": 2.5, "d_plane_mm": 1.4, "l1_removed_pct_of_truth": 9.0, **{f"{a}_{k}": 1.0 for a in FL.REAL_ARMS for k in ("ml", "ape", "signed")}}],
            "arms": {a: {"median_ape": 3.0, "median_signed": -2.0, "mean_ape": 3.0} for a in FL.REAL_ARMS}, "deployed": {c: [1.0] * FL.N_FITTED.get(c, 1) for c in FL.REAL_CANDS + ("P2",)}}
    txt = FL.render_transfer3(real, [{"candidate": "L1"}])
    assert txt.startswith("**The layer may belong to the simulator") and "0.37 mm" in txt and "2.13 mm" in txt and "no read-out on the real cells" in txt and "have no real-cell read-out at all" not in txt
    real["seen"] = True
    txt = FL.render_transfer3(real, [{"candidate": "L7"}, {"candidate": "L2"}])
    assert txt.startswith("**The four real item-scan cells show the simulated layer") and "may belong to the simulator" not in txt and "L7 of 7.5 have no real-cell read-out at all" in txt
    b = FL.block3("x", "body\n")
    assert b == "<!-- block3: x -->\nbody\n<!-- end3: x -->\n" and FL.parse_blocks3("a\n" + b + "z") == {"x": b}
    doc = "t\n<!-- block3: x -->\nold\n<!-- end3: x -->\nu\n"
    assert FL.paste_blocks3(doc, {"x": b}) == "t\n" + b + "u\n"
    with pytest.raises(KeyError):
        FL.paste_blocks3(doc, {"y": b})
    assert FL.BLOCK3_RE.search("<!-- block: x -->\n<!-- end: x -->\n") is None and FB.BLOCK_RE.search(b) is None                 # the markers of stage 1 and of stage 3 do not see each other
    dec = {"sentence": "No layer arm: x.", "chain": {"examined": [{"candidate": "L1"}, {"candidate": "L4"}], "max_examined": 3}, "hold_target": {"candidate": "L4", "label": "not selected"},
           "expectations": [{"id": "a", "verdict": "held", "came_out": "c"}, {"id": "g", "verdict": "condition not met", "came_out": "d"}]}
    r = FL.render_result3(dec)
    assert "No layer arm: x." in r and "L1, L4" in r and "L4 (not selected)" in r
    e = FL.render_expect3(dec)
    assert "held: 1; failed: 0; condition not met: 1; not judged: 0." in e and FL.EXPECT_TEXT["a"] in e
    assert "third use of the HOLD rows" == FL.HOLD_LABEL


def test_unit_the_rows_identity_and_readings_blocks_come_from_the_records_and_the_constants():
    src = json.loads((OUT / "SOURCES.json").read_text()) if (OUT / "SOURCES.json").exists() else None
    t = FL.render_readings3()
    for word in ("significant", "proves", "proven"):
        assert word not in t.lower()
    assert "list order is L1, L2, L6, L7, L3, L4, L8, L5" in t and f"seed {FL.SEED_FAMILY}" in t and "strictly below 0" in t and "P2 is added" in t
    for i in FL.EXPECT_IDS:
        assert FL.EXPECT_TEXT[i] in t
    if src is not None:
        r = FL.render_rows3(src)
        assert str(src["slim3"]["rows"]) in r and "`dual_interface_cm2`: rows at zero" in r


# ------------------------------------------------------------------ the HOLD read-out
def test_unit_the_hold_stage_refuses_when_it_has_run_when_the_record_is_missing_or_uncommitted_or_without_section_10(tmp_path):
    out = tmp_path / "o"
    out.mkdir()
    doc = tmp_path / "d.md"
    doc.write_text("## 10. Decision record\nx\n")
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)
    assert "missing" in str(e.value)
    for f in ("decision3.json", "core3.json", "TABLES3.md"):
        (out / f).write_text(json.dumps({"chain": {}}) if f.endswith(".json") else "x")
    FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)                              # everything there: no refusal when the commit check is off
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=False)                         # not a committed record
    assert "not committed" in str(e.value)
    doc.write_text("## 9. Results\nx\n")
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)
    assert "no section 10" in str(e.value)
    doc.write_text("## 10. Decision record\nx\n")
    (out / "decision3.json").write_text(json.dumps({"result": None}))
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)
    assert "no verdict" in str(e.value)
    (out / "decision3.json").write_text(json.dumps({"chain": {}}))
    (out / "hold3_cells.csv").write_text("x")
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)                          # the output of a first run exists: it runs once
    assert "runs once" in str(e.value)
    (out / "hold3_cells.csv").unlink()
    (out / "hold3.json").write_text("{}")
    with pytest.raises(SystemExit) as e:
        FL.hold_preconditions(out, tmp_path, doc, allow_dirty=True)
    assert "runs once" in str(e.value)


def toy_hold(rows: FB.Rows) -> pd.DataFrame:
    base = toy_plates(seed=11)
    h = base[base["family"].isin(["f0", "f1"]) & base["celltag"].isin(["A_T0_ip", "A_T2_ip", "A_T2_v3b"])].copy()
    h["family"] = h["family"].str.replace("f", "H")
    h["scene"] = h["scene"].str.replace("s_f", "h_H")
    d = base[base["family"].isin(["f2"]) & (base["celltag"] == "A_T2_ip")].head(2).copy()
    d = d.assign(celltag="D_T2_ip", set="D", family="Hd", scene="d_H0")
    df = pd.concat([h, d], ignore_index=True)
    df["dual_path_plane"] = df["scene"].map(lambda s: sum(map(ord, s)) % 2)
    df["f_x_n_nbr"], df["f_sl_dish_dz_mm"] = (df["item_id"] % 3).astype(float), 5.0
    df["name"], df["hold"], df["scored"], df["n_gt"], df["recipe"] = "h", 1, True, 1, "v1"
    return FB.add_strata(df)


def test_unit_the_hold_tables_apply_the_all_rows_numbers_of_the_target_next_to_r0_c2_c1_and_p2():
    rows = toy_rows()
    fits = toy_fits(rows)
    hold = toy_hold(rows)
    res = FL.hold_compute(hold, rows.df, fits, "L4", B=40)
    assert res["arms"] == ["L4", "R0", "C2", "C1", "P2"] and res["n_hold_items_D"] == 2 and set(res["n_hold_items_by_cell"]) == set(FL.HOLD_CELLS)
    c = res["cells"]
    x = c[(c["unit"] == "A_T2_ip") & (c["arm"] == "L4")].iloc[0]
    d = hold[hold["celltag"] == "A_T2_ip"].reset_index(drop=True)
    v = FL.candidate("L4", fits["L4"]["deployed"]["params"], FL.inputs(d))                    # the all-rows numbers, not an out-of-fold fold's
    assert x["n"] == len(d) and x["median_ape"] == float(np.median(SP.ape(v, d["true_vol_ml"].to_numpy(float)))) and np.isfinite(x["ape_fam_lo"]) and np.isfinite(x["d_R0_fam_lo"])
    r = c[(c["unit"] == "A_T2_ip") & (c["arm"] == "P2")].iloc[0]
    assert r["median_ape"] == float(np.median(SP.ape(FL.p2_volumes(d, fits["P2"]["deployed"]["params"][0]), d["true_vol_ml"].to_numpy(float))))
    assert set(res["thickness"]["unit"]) == {"A_T2_ip", "A_T2_v3b"} and set(res["thickness"]["arm"]) == {"CV", "C2", "L4"}
    sc = res["score"]
    assert set(sc["score"]) == set(res["arms"]) and sc["score"]["L4"] == max(sc["table_medians"]["L4"].values()) and "L4-P2" in sc["diff"]["family"] and "C1-R0" in sc["diff"]["scene"]
    assert set(res["plates"]["unit"]) == set(FL.HOLD_CELLS) and set(res["plates_all_items"]["unit"]) == set(FL.HOLD_CELLS)
    pa, pf = res["plates"], res["plates_all_items"]
    assert (pf[(pf["unit"] == "A_T2_ip") & (pf["group"] == "all") & (pf["arm"] == "R0")]["n_items"].iloc[0] > pa[(pa["unit"] == "A_T2_ip") & (pa["group"] == "all") & (pa["arm"] == "R0")]["n_items"].iloc[0])
    assert list(res["D_items"]["name"]) == ["h", "h"] and {"L4", "ape_L4", "ape_P2"} <= set(res["D_items"].columns)


def test_unit_the_hold_blocks_are_labelled_and_name_the_target(tmp_path):
    rows = toy_rows()
    fits = toy_fits(rows)
    res = FL.hold_compute(toy_hold(rows), rows.df, fits, "L2", B=40)
    for k in ("cells", "band", "path", "plates", "plates_all_items", "D_items"):
        res[k].to_csv(tmp_path / f"hold3_{k}.csv", index=False)
    res["thickness"].to_csv(tmp_path / "hold3_thickness.csv", index=False)
    rec = {"target": {"candidate": "L2", "label": "not selected"}, "arms": res["arms"], "n_hold_items_by_cell": res["n_hold_items_by_cell"], "n_hold_items_D": res["n_hold_items_D"], "score": res["score"]}
    (tmp_path / "hold3.json").write_text(json.dumps(rec, default=float))
    b = FL.hold_blocks(tmp_path)
    assert set(b) == {"hold3_rows", "hold3_cells", "hold3_score", "hold3_band", "hold3_path", "hold3_plates", "hold3_plates_all_items", "hold3_thickness", "hold3_D_items"}
    assert "third use of the HOLD rows" in b["hold3_rows"] and "L2 (not selected)" in b["hold3_rows"] and "A_T0_ip" in b["hold3_cells"]
    assert all(FL.parse_blocks3(v) == {k: v} for k, v in b.items())


# ------------------------------------------------------------------ data tests: the committed record of the stage
def _git_added(path):
    r = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=%H", "--", str(path)], capture_output=True, text=True)
    hs = r.stdout.split()
    return hs[-1] if r.returncode == 0 and hs else None


def _is_ancestor(a, b):
    return subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", a, b], capture_output=True).returncode == 0


def _need(*names):
    missing = [n for n in names if not (OUT / n).exists()]
    if missing:
        pytest.skip(f"not produced yet: {missing}")


def test_data_the_identity_record_passes_with_the_published_numbers_and_names_the_certified_loop():
    j = json.loads((OUT / "identity.json").read_text())
    assert j["all_equal"] is True and j["n_numbers_required"] == j["n_equal_required"] == 50 and j["folds"]["n_folds"] == 45 == j["folds"]["n_folds_published"]
    assert j["folds"]["equal"] and j["folds"]["study_record_equal"] and j["oof"]["P2"]["n_unequal"] == 0 == j["oof"]["P4"]["n_unequal"] and j["control_without_the_scene_rule"]["has_teeth"]
    assert j["n_fit_rows"] == 3673 == j["n_fit_rows_published"] and j["fit_rows_sha256"]["equal"] and j["B"] == 10000
    assert j["loop_sha256"] == FL.loop_sha256()                                           # the fold builder and the fit loop are the ones the gate certified
    pub = FL.load_published()                                                             # the numbers in the record are the files' numbers
    assert j["fit_rows_sha256"]["published"] == pub["fit_rows_sha256"] and j["published_files_sha256"] == pub["files"]
    ps = pub["scores"].set_index("policy")
    for arm in ("P2", "P4"):
        for c, v in j["scores"][arm]["columns"].items():
            assert v["published"] == float(ps.loc[arm, c]) and v["equal"] and v["abs_diff"] <= 1e-9 * max(1.0, abs(v["published"])), (arm, c)
        assert j["scores"][arm]["n_equal"] == j["scores"][arm]["n_columns"] == 25
    assert j["deployed"]["P2"]["b_published"] == pub["deployed"]["P2"]["b"] and j["deployed"]["P4"]["tau_published"] == pub["deployed"]["P4"]["tau"]
    assert len(j["per_fold_parameters"]["P4"]) == 45 and j["code"]["code_dirty"] is False and j["declaration_sha256"] == FL.DECL3_SHA256
    assert j["rows_slim3_sha256"] == FB.sha256_file(OUT / "rows_slim3.csv.gz")


def test_data_no_hold_row_is_in_a_fit_and_every_fold_excludes_the_family_and_every_scene_that_holds_it():
    rows = FL.load_rows3()
    allr = FL.read_slim3()
    names = set(__import__("eval.szp_meta", fromlist=["x"]).hold_list(REPO))
    fit = rows.fit.reset_index(drop=True)
    assert not (set(fit["family"]) & names) and set(fit["set"]) <= {"A", "B"} and (fit["hold"] == 0).all()                  # no HOLD item in any fit
    smap = SS.scene_family_map(allr)
    masks = FL.fold_train_masks(fit, smap)
    fam, scene = fit["family"].to_numpy(), fit["scene"].to_numpy()
    by_scene = allr.groupby("scene")["family"].agg(lambda s: set(map(str, s)))
    j = json.loads((OUT / "identity.json").read_text())
    assert len(masks) == 45
    for f, train in masks.items():
        assert not (train & (fam == f)).any(), f
        holding = {s for s, fams in by_scene.items() if f in fams}
        assert not np.isin(scene[train], list(holding)).any(), f                              # no scene that holds an item of the family, in ANY collected row
        assert not np.isin(scene[train], np.unique(scene[fam == f])).any(), f
    assert [(r["family"], r["n_train"], r["n_test"]) for r in FL.lofo_study_policies(fit, smap)["P4"]["folds"]] == [(f, int(masks[f].sum()), int((fam == f).sum())) for f in sorted(masks)]
    assert j["folds"]["differences"] == []


def test_data_the_fit_record_is_what_the_certified_loop_recomputes_from_the_rows():
    _need("fit3.json")
    rows = FL.load_rows3()
    fits = FL.load_fits(OUT, rows)                                                         # refuses unless every fold and every out-of-fold output equals fit3.json
    rec = json.loads((OUT / "fit3.json").read_text())
    assert list(rec["candidates"]) == list(FL.CAND_ORDER) + ["P2"] and rec["n_fit_rows"] == 3673
    for cid in FL.CAND_ORDER:
        r = rec["candidates"][cid]
        assert len(r["folds"]) == 45 and tuple(r["deployed"]["params"]) in FL.cand_grid(cid) and all(tuple(f["params"]) in FL.cand_grid(cid) for f in r["folds"])
        assert r["n_fitted"] == FL.N_FITTED[cid] and not np.isnan(fits[cid]["oof"]).any()
    oof = pd.read_csv(OUT / "oof3.csv.gz", float_precision="round_trip")
    assert len(oof) == 3673 and all(np.array_equal(oof[c].to_numpy(), FL.oof_outputs(rows.fit.reset_index(drop=True), fits)[c]) for c in FL.CAND_ORDER)


def test_data_the_document_contains_every_generated_block_of_tables3_byte_for_byte():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    blocks = FL.parse_blocks3((OUT / "TABLES3.md").read_text())
    assert {"rows3", "identity3", "readings3"} <= set(blocks)
    for name, b in blocks.items():
        assert b in doc, name
    assert set(FL.parse_blocks3(doc)) == set(blocks)
    assert FL.paste_blocks3(doc, blocks) == doc                                            # the document is exactly what the paste stage makes of it
    assert FL.render_all(OUT) == blocks                                                    # and the blocks are what the generator makes of the committed files, byte for byte
    assert set(FB.parse_blocks(doc)).isdisjoint(blocks)                                    # the stage-1 markers do not see these blocks


# Section 14 of docs/FULL_PLATES.md is the planner's reading of stage 3, pasted from a file of the planner that lives outside the repository (PLANNER_DIR): the sha256 of the file is pinned here and the block of the
# document, cut from the line break before its heading up to (not including) the line break before section 15, has to hash to it, so it is the file byte for byte and cannot change silently.
# Section 15 is the worker's note on the readings the text left open: its counts are checked against the report of the independent check (the second test below).
# Neither section is read by the number check of sections 8 to 13 (the planner's section carries numbers of its own); anything after section 15 is.
PLANNER_DIR = Path("/home/nate/data/foodseg_main/fullplates")
PLANNER_READING3 = ("READING_STAGE3.md", "f98711c81543e46cd63424ccd2cbab26b8e006eebc62cb6871eb12de833c4e52", "\n## 14. Planner's reading of stage 3", "\n## 15. ")
NOTE3_START = "\n## 15. Notes of the worker on readings the text left open"


def _section_span(doc: str, marker: str) -> tuple:
    """(a, b) of the section whose heading line starts with `marker` (a marker starts with the line break before the heading): from a to the line break before the next level-2 heading, or to the end of `doc`."""
    a = doc.index(marker)
    b = doc.find("\n## ", a + 1)
    return a, (len(doc) if b < 0 else b)


def _planner_block(doc: str, start: str, end: str) -> bytes:
    """The bytes of the document from `start` up to the first `end` after it (the line break that `end` starts with belongs to the next part); a missing `end` is an error, not a cut to the end."""
    a = doc.index(start)
    return doc[a:doc.index(end, a + 1)].encode("utf-8")


def test_data_the_document_has_no_hand_typed_numbers_in_sections_8_to_13_and_no_forbidden_word():
    import re
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    if "\n## 8. " not in doc:
        pytest.skip("section 8 is not written yet")
    rest = doc[doc.index("\n## 8. "):]
    for marker in ("\n## 14. ", NOTE3_START):                                              # the planner's section 14 (pinned by sha256) and the worker's section 15 (counts checked against the report) are not read here
        if marker in rest:
            a, b = _section_span(rest, marker)
            rest = rest[:a] + rest[b:]                                                     # what follows them stays under this check
    rest = FL.BLOCK3_RE.sub("", rest)
    rest = re.sub(r"```.*?```", "", rest, flags=re.S)
    rest = re.sub(r"`[^`\n]*`", "", rest)
    text = "\n".join(line for line in rest.splitlines() if not line.startswith("#"))
    assert re.findall(r"(?<![\w.])\d+(?:[.,]\d+)+(?![\w])|(?<![\w.])\d{2,}(?![\w])", text) == []
    for word in ("significant", "proves", "proven"):
        assert word not in doc[doc.index("\n## 1. "):].lower()
    heads = [h for h in ("## 7. Stage 3, declaration", "## 8. Identity gate and rows", "## 9. Results", "## 10. Decision record", "## 11. HOLD families", "## 12. Reproduce", "## 13. Not verified / limits", "## 14. Planner's reading of stage 3", "## 15. Notes of the worker") if h in doc]
    pos = [doc.index(h) for h in heads]
    assert pos == sorted(pos) and heads[:2] == ["## 7. Stage 3, declaration", "## 8. Identity gate and rows"]


def test_data_the_planners_reading_of_stage_3_is_pinned_byte_for_byte():
    fname, sha, start, end = PLANNER_READING3
    toy = "text\n\n## 14. Planner's reading of stage 3 (x)\n\nbody\n\n## 15. Notes of the worker\nz\n"
    assert _planner_block(toy, start, end) == b"\n## 14. Planner's reading of stage 3 (x)\n\nbody\n"        # the cut itself
    with pytest.raises(ValueError):
        _planner_block("text\n\n## 14. Planner's reading of stage 3 (x)\n\nbody\n", start, end)         # no section 15 after it: no silent cut to the end
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    block = _planner_block(doc, start, end)
    assert hashlib.sha256(block).hexdigest() == sha, f"the block of the document is not {fname} (sha256 {sha[:16]}); do not edit either side, report it"
    if (PLANNER_DIR / fname).exists():                                                      # the file is outside the repository: compared when this machine has it, the pin is checked anyway
        raw = (PLANNER_DIR / fname).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha, f"{fname} on this machine is not the file that was pinned"
        assert block == raw
    pos = [doc.index(h) for h in ("\n## 13. Not verified / limits", start, NOTE3_START)]
    assert pos == sorted(pos) and len(set(pos)) == 3                                        # sections 13, 14 and 15, in this order


def test_data_the_workers_note_on_stage_3_has_the_counts_of_the_independent_report_and_quotes_section_13_exactly():
    import re
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    a, b = _section_span(doc, NOTE3_START)
    head, _, body = doc[a:b].lstrip("\n").partition("\n")
    assert re.fullmatch(r"## 15\. Notes of the worker on readings the text left open and on two lines of section 13 that are out of date \(2026-12-06 \d\d:\d\d CST; from the independent check 52140fbe\)", head), head
    ind = REPO / "results/fullplates/indep_stage3"
    rep = json.loads((ind / "report.json").read_text())

    def one(entries, prefix):
        hit = [x for x in entries if x["file"].startswith(prefix)]
        assert len(hit) == 1, prefix
        return hit[0]
    up = one(rep["alternative_readings_of_committed_tables"], "ALT layer3.csv with a value equal to a quartile cut point put in the upper bin")
    allrows = one(rep["alternative_readings_of_committed_tables"], "ALT hold3_plates_all_items.csv with the all-rows numbers")
    lay, hol = one(rep["per_file"], "layer3.csv"), one(rep["per_file"], "hold3_plates_all_items.csv")
    assert up["disagree"] == 0 == allrows["disagree"] and up["compared"] == lay["compared"] and allrows["compared"] == hol["compared"]
    first = {x["file"]: x["n_disagree"] for x in json.loads((ind / "compare_first_run.json").read_text())["files"]}
    final = {x["file"]: x["n_disagree"] for x in json.loads((ind / "compare.json").read_text())["files"]}
    assert first.keys() == final.keys() and all(first[k] >= final[k] for k in first)
    p2_floor = sum(first[k] - final[k] for k in first)                                      # the differences of the first comparison that the final one no longer has: P2 without its floor
    assert p2_floor == rep["totals_first_run"]["disagree"] - rep["totals"]["disagree"] > 0
    expected = [[lay["disagree"], lay["agree"], lay["compared"], up["agree"], up["compared"]],
                [hol["disagree"], hol["agree"], hol["compared"], allrows["agree"], allrows["compared"]],
                [p2_floor, rep["totals_first_run"]["disagree"]],
                []]

    def counts(text):
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"`[^`\n]*`", "", text)
        return sorted(re.findall(r"(?<![\w.])\d+(?:[.,]\d+)+(?![\w])|(?<![\w.])\d{2,}(?![\w])", text))
    parts = re.split(r"\n- (?=\((?:i|ii|iii|iv)\) )", body)
    assert len(parts) == 5 and [re.match(r"\((i|ii|iii|iv)\)", p).group(0) for p in parts[1:]] == ["(i)", "(ii)", "(iii)", "(iv)"]
    assert counts(parts[0]) == []                                                           # the introduction has no count
    for label, part, exp in zip(("(i)", "(ii)", "(iii)", "(iv)"), parts[1:], expected):
        assert counts(part) == sorted(str(x) for x in exp), label                           # every count of the item is the report's, no other count is there
    quotes = re.findall(r'"(- [^"\n]+)"', parts[4])
    c, d = _section_span(doc, "\n## 13. ")
    assert len(quotes) == 2 and all(q in doc[c:d].splitlines() for q in quotes)             # the two lines are quoted exactly, so a reader can find them in section 13
    assert quotes[0] == "- This stage has not yet been re-derived by an independent worker."
    assert quotes[1].startswith("- The stage-1 test `test_data_the_document_has_no_hand_typed_numbers_outside_section_zero` fails since")
    ids = re.findall(r"\b[0-9a-f]{8}\b", doc[a:b])
    assert ids == ["52140fbe", "fecb5778"]
    have = [subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{i}^{{commit}}"], capture_output=True).returncode == 0 for i in ids]
    if not any(have):
        pytest.skip("the commits named in the note are not in this checkout")
    assert all(have)


def test_data_the_commits_follow_the_order_of_the_brief():
    names = ["SOURCES.json", "identity.json", "fit3.json", "core3.json", "real3.json", "decision3.json", "hold3.json"]
    added = {n: _git_added(OUT / n) for n in names if (OUT / n).exists()}
    if "identity.json" not in added or not added["identity.json"]:
        pytest.skip("the files are not committed with history in this checkout")
    chain = [n for n in names if n in added and added[n]]
    for a, b in zip(chain, chain[1:]):
        assert _is_ancestor(added[a], added[b]), (a, b)                                    # rows, identity gate, fits, scores, real cells, decision record, HOLD
    if "hold3.json" in added and "decision3.json" in added and added["hold3.json"]:
        assert added["decision3.json"] != added["hold3.json"]                              # the HOLD items are scored after the decision record is committed, in a later commit


def test_unit_a_hold_family_among_the_fit_rows_is_refused():
    fit = pd.DataFrame({"family": ["a", "b", "c"], "hold": [0, 0, 0]})
    FL.check_no_hold(fit, ["x", "y"])
    with pytest.raises(ValueError):
        FL.check_no_hold(fit, ["b", "y"])
    with pytest.raises(ValueError):
        FL.check_no_hold(fit.assign(hold=[0, 1, 0]), ["x"])
    FL.check_no_hold(fit.drop(columns="hold"), ["x"])


def test_unit_the_scenes_of_the_left_out_rows_are_excluded_even_if_the_scene_map_lacks_them():
    fit = toy_fit()
    empty = {f: set() for f in D_FAMILY}
    masks = FL.fold_train_masks(fit, empty)
    for f, train in masks.items():
        assert not fit.loc[train, "scene"].isin(set(fit.loc[fit["family"] == f, "scene"])).any(), f
        assert not (train & (fit["family"] == f).to_numpy()).any()


# ------------------------------------------------------------------ the generated blocks of the results and of the decision record, on hand-made rows
def test_unit_the_result_blocks_name_every_candidate_every_guard_and_the_replicate_shares():
    rows = toy_rows()
    fits = toy_fits(rows)
    core = json.loads(json.dumps(FL.core_numbers(rows, fits, B=40), default=float))
    chain = FL.chain_of(core)
    dec = {"chain": chain, "sentence": chain["sentence"], "result": chain["result"], "hold_target": FL.hold_target(chain["result"], core["score"]["score"])}
    seeds = {cl: {f"{e['candidate']}-{r}": {"n_seeds": 100, "upper_below_0": 7, "hi_max": 1.0, "hi_min": -1.0, "lo_max": 0.0} for e in chain["examined"] for r in ("C2", "P2")} for cl in ("family", "scene")}
    txt = FL.render_chain3(dec, core, seeds)
    for e in chain["examined"]:
        assert f"| {e['candidate']} |" in txt
    assert txt.count("| 1 items of 80 mL and above |") == 2 * len(chain["examined"]) and txt.count("| 2 validation plates |") == len(chain["examined"])
    assert txt.count("| 3 bias, signed medians |") == 2 * len(chain["examined"]) and txt.count("| 4 small items |") == 4 * len(chain["examined"])
    assert "Read-out next to guard 3" in txt and "7 of 100" in txt and "family clusters" in txt and "scene clusters" in txt and "window of 0.5 points" in txt
    sc = FL.render_score3(core)
    assert all(f"| {a} |" in sc for a in FL.ARMS_ALL) and "minus C2, family clusters" in sc and "B = 40" in sc
    fit_rec = FL.fit_record(rows.fit.reset_index(drop=True), fits, {})
    ft = FL.render_fitted3(fit_rec)
    assert "| L5 | tp |" in ft and "all-rows value at an edge of the grid" in ft and "Folds per fitted value of L7" in ft and "| P2 | b |" in ft
    units = FL.unit_data(rows, fits)
    st = pd.concat([FL.strata_tables(units)])
    for u in [u for u in FL.UNITS3 if u in set(st["unit"])]:
        t = FL.render_strata3(st, u)
        assert t.startswith(f"**{u}: median APE") and "gate path of the plate" in t and "neighbour" in t and (("signed median" in t) == u.startswith("FIT_T2"))
    assert "Per-plate totals" in FL.render_plates3(FL.plates_tables(units))
    th = pd.concat([FB.thickness_table(units[f"FIT_T2_{s}"][0], units[f"FIT_T2_{s}"][1], arms=("CV", "C2", "L1", "L2", "L6", "L4")).assign(sensor=s) for s in FL.SENSORS])
    lay = pd.concat([FL.layer_table(units[f"FIT_T2_{s}"][0], units[f"FIT_T2_{s}"][1]["CV"], s) for s in FL.SENSORS])
    lt = FL.render_layer3(lay, th)
    assert "iphone_v2" in lt and "lidar_v3b" in lt and "Spearman rho" in lt and "L1: d median [q25, q75]" in lt


def test_unit_the_file_hash_block_lists_the_files_that_exist_and_the_code_of_the_decision(tmp_path):
    (tmp_path / "rows_slim3.csv.gz").write_bytes(b"abc")
    (tmp_path / "core3.json").write_text("{}")
    t = FL.render_repro3(tmp_path)
    assert "rows_slim3.csv.gz" in t and hashlib.sha256(b"abc").hexdigest()[:16] in t and "| 3 |" in t and "decision3.json" not in t and "git head" not in t
    (tmp_path / "decision3.json").write_text(json.dumps({"code": {"code_sha256": {"pipeline/eval/x.py": "ab" * 32}, "git_head": "cd" * 20}}))
    t = FL.render_repro3(tmp_path)
    assert "decision3.json" in t and "pipeline/eval/x.py" in t and "abababababababab" in t and "cdcdcdcdcdcdcdcd" in t and "hold3.json" not in t


def test_unit_the_blocks_follow_the_files_that_exist_and_the_paste_stage_needs_a_region_for_every_block(tmp_path):
    import shutil
    for f in ("SOURCES.json", "identity.json"):
        shutil.copy(OUT / f, tmp_path / f)
    b = FL.render_all(tmp_path)
    assert list(b) == ["rows3", "identity3", "readings3"]                                        # nothing else without the later files; no hash block before the HOLD stage
    FL.stage_blocks(tmp_path)
    assert FL.parse_blocks3((tmp_path / "TABLES3.md").read_text()) == b and (tmp_path / "TABLES3.md").read_text().startswith("# Generated tables of docs/FULL_PLATES.md")
    doc = tmp_path / "d.md"
    doc.write_text("intro 12345\n" + FL.block3("rows3", "stale") + "mid\n" + FL.block3("identity3", "stale") + FL.block3("readings3", "stale") + "end\n")
    FL.stage_doc(tmp_path, doc)
    t = doc.read_text()
    assert t.startswith("intro 12345\n") and t.endswith("end\n") and "mid\n" in t and "stale" not in t and all(v in t for v in b.values())          # hand-written text is not touched
    doc.write_text("only\n" + FL.block3("rows3", "stale"))
    with pytest.raises(ValueError):
        FL.stage_doc(tmp_path, doc)                                                              # TABLES3.md has blocks that this document has no region for
    doc.write_text(doc.read_text() + FL.block3("unknown", "x"))
    with pytest.raises(KeyError):
        FL.stage_doc(tmp_path, doc)                                                              # a region that no block fills


def test_data_a_brute_force_fit_with_explicit_loops_reproduces_the_committed_out_of_fold_outputs():
    _need("fit3.json", "oof3.csv.gz")
    rows = FL.load_rows3()
    fit = rows.fit.reset_index(drop=True)
    all_rows = FL.read_slim3()[["family", "scene"]]
    rec = json.loads((OUT / "fit3.json").read_text())
    oof = pd.read_csv(OUT / "oof3.csv.gz", float_precision="round_trip")
    for cid in ("L1", "L2", "L6", "L7", "L3"):
        oof_b, params_b, dep_b = brute_lofo(fit, all_rows, cid)                               # explicit loops over the grid, medians over the rows the rule allows, written independently of the module
        assert np.array_equal(oof_b, oof[cid].to_numpy()), cid
        assert {f["family"]: tuple(f["params"]) for f in rec["candidates"][cid]["folds"]} == params_b, cid
        assert tuple(rec["candidates"][cid]["deployed"]["params"]) == dep_b, cid


def test_unit_the_plain_readings_are_generated_from_the_numbers():
    core = {"score": {"score": {c: 20.0 for c in FL.SHOW_ORDER} | {"L3": 12.0, "L5": 12.5, "C2": 12.7, "P2": 15.0, "C1": 14.1, "R0": 16.9},
                      "table_medians": {c: {"T2/ip": 11.0 if c == "L3" else 20.0, "T2/v3b": 12.0 if c == "L5" else 20.0} for c in FL.SHOW_ORDER + ("C1", "C2", "R0", "P2")}}}
    rows = []
    for sen in FL.SENSORS:
        for b in (">=80", "<10"):
            for a in FL.SHOWN:
                rows.append({"unit": f"FIT_T2_{sen}", "by": "band", "group": b, "arm": a, "median_ape": 5.0 if (a == "L8" and b == "<10") else 50.0 + FL.SHOWN.index(a)})
    t = FL.render_facts3(core, pd.DataFrame(rows))
    assert "1. Candidates with a score below that of C2 (12.70): L3 (12.00), L5 (12.50)." in t and "2. Candidates with a score below that of P2 (15.00): L3 (12.00), L5 (12.50)." in t
    assert "4. Candidates with a score below that of R0 (16.90): L3 (12.00), L5 (12.50)." in t and "5. Lowest candidate median under iphone_v2: L3 (11.00)" in t and "6. Lowest candidate median under lidar_v3b: L5 (12.00)" in t
    assert "Items below 10 mL, iphone_v2, median APE out of fold: lowest candidate L8 (5.0)" in t and "Items 80 mL and above, lidar_v3b" in t and "lowest candidate L1 (50.0)" in t
    none = FL.render_facts3({"score": {"score": {c: 30.0 for c in FL.SHOW_ORDER} | {"C2": 12.7, "P2": 15.0, "C1": 14.1, "R0": 16.9}, "table_medians": core["score"]["table_medians"]}}, pd.DataFrame(rows))
    assert "below that of C2 (12.70): none." in none


# ------------------------------------------------------------------ data tests: scores, guards, decision, real cells, HOLD recomputed with plain pandas / numpy
def _ape(v, vt):
    return 100.0 * np.abs(np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(vt, float)


def _signed(v, vt):
    return 100.0 * (np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(vt, float)


def test_data_scores_and_guards_of_core3_are_recomputed_from_the_out_of_fold_file_with_plain_numpy():
    _need("core3.json", "oof3.csv.gz", "fit3.json")
    core = json.loads((OUT / "core3.json").read_text())
    oof = pd.read_csv(OUT / "oof3.csv.gz", float_precision="round_trip")
    rows = FL.load_rows3()
    fit = rows.fit.reset_index(drop=True)
    assert (oof[["celltag", "scene", "item_id"]].astype(str).to_numpy() == fit[["celltag", "scene", "item_id"]].astype(str).to_numpy()).all()      # the file is aligned with the FIT rows
    vt = fit["true_vol_ml"].to_numpy(float)
    t2 = {s: ((fit["capture"] == "T2") & (fit["sensor"] == s)).to_numpy() for s in ("ip", "v3b")}
    for a in FL.ARMS_ALL:
        meds = [float(np.median(_ape(oof[a].to_numpy()[t2[s]], vt[t2[s]]))) for s in ("ip", "v3b")]
        assert core["score"]["score"][a] == pytest.approx(max(meds), abs=1e-12) and core["score"]["table_medians"][a]["T2/ip"] == pytest.approx(meds[0], abs=1e-12)
    val = rows.units["C_T2_ip"].reset_index(drop=True)
    vv = FL.deployed_volumes(val, FL.load_fits(OUT, rows))
    for c in FL.CAND_ORDER:
        g, v = core["guards"][c], oof[c].to_numpy()
        for s in ("ip", "v3b"):
            big = t2[s] & (vt >= 80.0)
            assert g["g1"]["cells"][s]["cand"] == pytest.approx(np.median(_ape(v[big], vt[big])), abs=1e-12) and g["g1"]["cells"][s]["n"] == int(big.sum())
            assert g["g1"]["cells"][s]["r0"] == pytest.approx(np.median(_ape(oof["R0"].to_numpy()[big], vt[big])), abs=1e-12)
            assert g["g3"]["cells"][s]["cand_signed"] == pytest.approx(np.median(_signed(v[t2[s]], vt[t2[s]])), abs=1e-12)
            assert g["g3"]["cells"][s]["c2_signed"] == pytest.approx(np.median(_signed(oof["C2"].to_numpy()[t2[s]], vt[t2[s]])), abs=1e-12)
            for lab, m in (("<10", vt < 10.0), ("10-20", (vt >= 10.0) & (vt < 20.0))):
                mm = t2[s] & m
                assert g["g4"]["cells"][f"{lab}/{s}"]["cand"] == pytest.approx(np.median(_ape(v[mm], vt[mm])), abs=1e-12) and g["g4"]["cells"][f"{lab}/{s}"]["n"] == int(mm.sum())
                assert g["g4"]["cells"][f"{lab}/{s}"]["c2"] == pytest.approx(np.median(_ape(oof["C2"].to_numpy()[mm], vt[mm])), abs=1e-12)
        vtv = val["true_vol_ml"].to_numpy(float)
        assert g["g2"]["cand"] == pytest.approx(np.median(_ape(vv[c], vtv)), abs=1e-12) and g["g2"]["c1"] == pytest.approx(np.median(_ape(vv["C1"], vtv)), abs=1e-12) and g["g2"]["n"] == len(val)
        assert g["g1"]["ok"] == all(g["g1"]["cells"][s]["cand"] - g["g1"]["cells"][s]["r0"] <= 1.0 + 1e-9 for s in ("ip", "v3b"))
        assert g["g2"]["ok"] == (g["g2"]["cand"] - g["g2"]["c1"] <= 1.0 + 1e-9)
        assert g["g3"]["ok"] == all(abs(g["g3"]["cells"][s]["cand_signed"]) <= abs(g["g3"]["cells"][s]["c2_signed"]) + 1e-9 for s in ("ip", "v3b"))
        assert g["g4"]["ok"] == all(x["cand"] < x["c2"] for x in g["g4"]["cells"].values())


def test_data_the_decision_record_is_the_rule_of_7_5_applied_to_the_numbers_by_an_independent_few_lines():
    _need("decision3.json", "core3.json", "fit3.json", "seeds3.json")
    core = json.loads((OUT / "core3.json").read_text())
    dec = json.loads((OUT / "decision3.json").read_text())
    sc = {c: core["score"]["score"][c] for c in FL.CAND_ORDER}
    nfit = {"L1": 1, "L2": 1, "L6": 1, "L7": 1, "L3": 2, "L4": 2, "L8": 2, "L5": 4}
    order = ["L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5"]
    rem, examined, result = list(order), [], None
    while rem and len(examined) < 3:
        best = min(sc[c] for c in rem)
        near = [c for c in rem if sc[c] <= best + 0.5 + 1e-9]
        sel = min(near, key=lambda c: (nfit[c], order.index(c)))
        s_ok = all(core["score"]["diff"]["family"][f"{sel}-{r}"]["hi"] < 0 for r in ("C2", "P2"))
        g_ok = all(core["guards"][sel][k]["ok"] for k in ("g1", "g2", "g3", "g4"))
        examined.append((sel, near, s_ok, g_ok))
        if s_ok and g_ok:
            result = sel
            break
        rem.remove(sel)
    assert [e["candidate"] for e in dec["chain"]["examined"]] == [e[0] for e in examined] and [e["window"] for e in dec["chain"]["examined"]] == [e[1] for e in examined]
    assert [e["passes"] for e in dec["chain"]["examined"]] == [e[2] and e[3] for e in examined] and dec["result"] == result
    assert dec["hold_target"] == ({"candidate": result, "label": "selected"} if result else {"candidate": min(order, key=lambda c: (sc[c], order.index(c))), "label": "not selected"})
    assert dec["B"] == 10000 and dec["declaration_sha256"] == FL.DECL3_SHA256 and dec["code"]["code_dirty"] is False
    for f, sha in dec["inputs_sha256"].items():
        assert hashlib.sha256((OUT / f).read_bytes()).hexdigest() == sha, f                       # the decision names the files it read, and they are unchanged (the HOLD stage changed none of them)
    assert dec["facts_for_expectations"] == FL.decision_facts(OUT, core) and [e["id"] for e in dec["expectations"]] == list(FL.EXPECT_IDS)
    assert [e["verdict"] for e in FL.judge_expectations(dec["facts_for_expectations"])] == [e["verdict"] for e in dec["expectations"]]
    sd = json.loads((OUT / "seeds3.json").read_text())
    assert sd["seeds"] == list(range(20270001, 20270101)) and sd["candidates"] == [e["candidate"] for e in dec["chain"]["examined"]]
    for cl in ("family", "scene"):
        df = pd.read_csv(OUT / f"seeds3_{cl}.csv", float_precision="round_trip")
        assert len(df) == 100 * len(sd["pairs"]) and set(df["pair"]) == set(sd["pairs"]) and sorted(set(df["seed"])) == list(range(20270001, 20270101))
        assert (df["upper_below_0"] == (df["hi"] < 0)).all()
        assert dec["seeds_100"][cl] == json.loads(json.dumps(FL.seed_counts3(df)))


def test_data_one_seed_of_the_read_out_is_recomputed_with_the_study_functions():
    _need("seeds3_family.csv", "seeds3_scene.csv", "decision3.json")
    rows = FL.load_rows3()
    fit = rows.fit.reset_index(drop=True)
    fits = FL.load_fits(OUT, rows)
    outs = FL.oof_outputs(fit, fits)
    for cl in ("family", "scene"):
        df = pd.read_csv(OUT / f"seeds3_{cl}.csv", float_precision="round_trip")
        d = SS.Draws(fit[cl].astype(str), 10000, 20270042)
        tb = SS.TableBoot(fit, {a: outs[a] for a in ("L3", "C2")}, d, cl, SS.SCORE_TABLES, policies=["L3", "C2"])
        want = tb.score_diff("L3", "C2")
        got = df[(df["seed"] == 20270042) & (df["pair"] == "L3-C2")].iloc[0]
        assert (got["diff"], got["lo"], got["hi"]) == (want["diff"], want["lo"], want["hi"])


def test_data_the_real_cells_are_recomputed_from_the_committed_cell_file():
    _need("real3.json", "real_cells3.csv", "fit3.json")
    cells = pd.read_csv(OUT / "real_cells3.csv", float_precision="round_trip")
    real = json.loads((OUT / "real3.json").read_text())
    fit = json.loads((OUT / "fit3.json").read_text())
    assert len(cells) == 4 and real["real_cells3_sha256"] == FB.sha256_file(OUT / "real_cells3.csv") and list(cells.columns) == list(FL.REAL_COLS)
    d_carve = 10.0 * (cells["vc"] - cells["truth_ml"]) / cells["area_cm2"]
    d_plane = 10.0 * (cells["vp"] - cells["truth_ml"]) / cells["area_cm2"]
    assert real["median_d_carve_mm"] == pytest.approx(float(np.median(d_carve)), abs=1e-12) and real["median_d_plane_mm"] == pytest.approx(float(np.median(d_plane)), abs=1e-12)
    t = fit["candidates"]["L1"]["deployed"]["params"][0]
    l1 = np.maximum(cells["vc"] - t * cells["area_cm2"] / 10.0, 0.2 * cells["vc"])
    assert real["arms"]["L1"]["median_ape"] == pytest.approx(float(np.median(_ape(l1, cells["truth_ml"]))), abs=1e-12)
    k = fit["candidates"]["L2"]["deployed"]["params"][0]
    l2 = np.maximum(cells["vc"] - k * cells["sigma_mm"] * cells["area_cm2"] / 10.0, 0.2 * cells["vc"])
    assert real["arms"]["L2"]["median_signed"] == pytest.approx(float(np.median(_signed(l2, cells["truth_ml"]))), abs=1e-12)
    assert real["arms"]["R0"]["median_ape"] == pytest.approx(float(np.median(_ape(cells["vs"], cells["truth_ml"]))), abs=1e-12)
    assert real["seen"] == bool(float(np.median(d_carve)) >= 0.5 * real["sim_d_carve_ge80_mm"]["ip"]) and set(real["not_computed"]) == {"L6", "L7", "L8"}
    th = pd.read_csv(OUT / "thickness3.csv")
    for s in ("ip", "v3b"):
        x = th[(th["sensor"] == s) & (th["band"] == ">=80") & (th["dish"] == "all") & (th["arm"] == "CV")]
        assert real["sim_d_carve_ge80_mm"][s] == float(x["d_median_mm"].iloc[0])
    assert (cells["sigma_mm"] > 0).all() and (cells["area_cm2"] > 0).all()


def test_data_the_hold_record_is_recomputed_from_the_hold_rows_with_the_numbers_of_the_all_rows_fit():
    _need("hold3.json", "hold3_cells.csv", "decision3.json")
    hold_rec = json.loads((OUT / "hold3.json").read_text())
    dec = json.loads((OUT / "decision3.json").read_text())
    fit = json.loads((OUT / "fit3.json").read_text())
    assert hold_rec["target"] == dec["hold_target"] and hold_rec["label"] == "third use of the HOLD rows" and hold_rec["decision3_sha256"] == FB.sha256_file(OUT / "decision3.json")
    assert hold_rec["deployed"] == {c: fit["candidates"][c]["deployed"]["params"] for c in list(FL.CAND_ORDER) + ["P2"]}                      # the numbers fitted on the FIT rows, nothing refitted
    rows = FL.load_rows3(keep_hold=True)
    from eval import szp_meta
    names = set(szp_meta.hold_list(REPO))
    hold = rows.hold
    assert set(hold["family"]) <= names and not (set(rows.fit["family"]) & names) and hold_rec["n_hold_items_by_cell"] == {c: int((hold["celltag"] == c).sum()) for c in FL.HOLD_CELLS}
    tg = hold_rec["target"]["candidate"]
    cells = pd.read_csv(OUT / "hold3_cells.csv", float_precision="round_trip")
    for c in FL.HOLD_CELLS:
        d = hold[hold["celltag"] == c]
        vt = d["true_vol_ml"].to_numpy(float)
        vs, vc, vp = d["geom_vol_ml"].to_numpy(float), d["dual_v_carve"].to_numpy(float), d["dual_v_plane"].to_numpy(float)
        want = {"R0": vs, "C2": vp, "C1": np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0))), tg: FL.candidate(tg, tuple(fit["candidates"][tg]["deployed"]["params"]), FL.inputs(d)),
                "P2": np.maximum(np.maximum(vs, 1.0) * np.exp(fit["candidates"]["P2"]["deployed"]["params"][0]), 1.0)}
        for a, v in want.items():
            r = cells[(cells["unit"] == c) & (cells["arm"] == a)].iloc[0]
            assert int(r["n"]) == len(d) and r["median_ape"] == pytest.approx(float(np.median(_ape(v, vt))), abs=1e-12), (c, a)
