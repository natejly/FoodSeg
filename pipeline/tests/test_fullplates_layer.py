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
