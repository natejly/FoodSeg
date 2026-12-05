"""The leak guard of docs/S3D_EASY.md 0.7 check (2) (eval.s3deasy_leak): what is classified as truth for which mask source, that a forbidden open stops the computation, the receipts and their offline audit, and a
source-level scan of the modules on the path of the S arms."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_leak as L  # noqa: E402

EVAL = Path(__file__).resolve().parents[1] / "eval"


@pytest.mark.parametrize("path,masks,forbidden", [
    # chain masks: nothing of the ground truth
    ("/x/scans/s998001/gt/masks/000001.png", "sam", True),
    ("/x/scans/s998001/gt/points.npz", "sam", True),
    ("/x/scans/s998001/gt.json", "sam", True),
    ("/x/views/gt__s998001__i1__f000001.npz", "sam", True),
    ("/x/views/zadd_gt__s998044__i1__f000001.npz", "sam", True),
    ("/x/views/sam__s998001__i1__f000001.npz", "sam", False),
    ("/x/s3deasy/sam3d_out/sam__s998001__i1__f000001__pm.npz", "sam", False),
    ("/x/s3deasy/stock/captures/EASY_T0_ip_B_sam_stock/s998001/run1/lift.npz", "sam", False),
    ("/x/s3deasy/stock/captures/EASY_T0_ip_B_sam_stock/s998001/run1/masks_sam/000001.png", "sam", False),
    ("/x/s3deasy/stock/captures/EASY_T0_ip_B_gt_stock/s998001/run1/lift.npz", "sam", False),           # a directory name with 'gt' in it is not a gt directory
    ("/x/scans/s998001/frames.jsonl", "sam", False),
    # GT masks: their own masks are the input; the rest of the truth is not
    ("/x/scans/s998001/gt/masks/000001.png", "gt", False),
    ("/x/scans/s998001/gt/masks/instances.json", "gt", False),
    ("/x/scans/s998001/gt/points.npz", "gt", True),
    ("/x/scans/s998001/gt/underside.npz", "gt", True),
    ("/x/scans/s998001/gt/seg_ids/000001.png", "gt", True),
    ("/x/scans/s998001/gt.json", "gt", True),
    ("/x/views/gt__s998001__i1__f000001.npz", "gt", False),
    # the truth set on every path
    ("/x/results/voldial/round1/r1_items.csv", "gt", True),
    ("/x/results/voldial/round1/r1_items.csv", "sam", True),
    ("/x/results/mf3d/easy_objects.tsv", "sam", True),
    ("/x/results/voldial/easy_split_v2.tsv", "gt", True),
    ("/x/s3deasy/stock/cells/EASY_T0_ip_B_gt_stock/s998001.json", "gt", True),
    ("/x/data/metafood3d/Apple/apple_5/model.obj", "gt", True),
    ("/x/anything/truth_table.json", "sam", True),
    # the oracle: the true samples and the true volume of the scene, nothing else of the truth set
    ("/x/scans/s998001/gt/points.npz", "oracle", False),
    ("/x/scans/s998001/gt.json", "oracle", False),
    ("/x/results/voldial/round1/r1_items.csv", "oracle", True),
    # code and libraries are not data
    ("/x/pipeline/eval/gt/foo.py", "sam", False),
    ("/usr/lib/python3/dist-packages/foo/gt.json", "sam", False),
])
def test_classification(path, masks, forbidden):
    assert (L.classify(path, masks) is not None) is forbidden


def test_an_unknown_mask_source_is_an_error():
    with pytest.raises(ValueError):
        L.classify("/x/y.npz", "other")


def test_the_guard_records_every_data_file_and_stops_on_a_forbidden_one(tmp_path):
    (tmp_path / "a.npz").write_bytes(b"x")
    (tmp_path / "gt").mkdir()
    (tmp_path / "gt" / "points.npz").write_bytes(b"x")
    with L.LeakGuard("sam") as g:
        open(tmp_path / "a.npz", "rb").close()
        with pytest.raises(L.LeakError):
            open(tmp_path / "gt" / "points.npz", "rb")
        with pytest.raises(L.LeakError):
            np.load(tmp_path / "gt" / "points.npz")
    assert [v[0] for v in g.violations] == [str(tmp_path / "gt" / "points.npz")] * 2 and str(tmp_path / "a.npz") in g.files
    r = g.receipt()
    assert r["guard"] == "on" and r["violations"] == 2 and not L.audit_receipt(r, "sam")["ok"]
    open(tmp_path / "gt" / "points.npz", "rb").close()                                  # outside a guard nothing is checked
    with L.LeakGuard("sam", strict=False) as g2:                                          # an observing guard records without raising
        open(tmp_path / "gt" / "points.npz", "rb").close()
    assert len(g2.violations) == 1


def test_guards_nest_and_the_innermost_decides(tmp_path):
    (tmp_path / "gt").mkdir()
    (tmp_path / "gt" / "points.npz").write_bytes(b"x")
    with L.LeakGuard("oracle"):
        with L.LeakGuard("sam"):
            with pytest.raises(L.LeakError):
                open(tmp_path / "gt" / "points.npz", "rb")
        open(tmp_path / "gt" / "points.npz", "rb").close()


def test_the_offline_audit_of_a_receipt_repeats_the_classification():
    ok = {"guard": "on", "masks": "sam", "violations": 0, "files_read": ["/x/views/sam__s1__i1__f000001.npz", "/x/stock/captures/c/s1/run1/lift.npz"]}
    assert L.audit_receipt(ok, "sam") == {"ok": True, "n_files": 2}
    assert not L.audit_receipt({**ok, "files_read": ok["files_read"] + ["/x/scans/s1/gt/masks/000001.png"]}, "sam")["ok"]       # a listed file is forbidden although no violation was recorded
    assert not L.audit_receipt({**ok, "violations": 1}, "sam")["ok"]
    assert not L.audit_receipt({**ok, "guard": "off"}, "sam")["ok"] and not L.audit_receipt(None, "sam")["ok"]
    assert not L.audit_receipt(ok, "gt")["ok"]                                                                                    # the receipt of another mask source


FORBIDDEN_TOKENS = ("gt_ml", "true_vol", "r1_items", "gt.json", "points.npz", "gt_match", "easy_objects", "easy_split", "underside", "truth_g")


@pytest.mark.parametrize("module", ["s3deasy_fit.py", "s3deasy_fusion.py"])
def test_the_modules_on_the_path_of_an_s_arm_name_no_truth_source(module):
    """No identifier, attribute or string constant (docstrings and comments excluded) of the S-arm modules names a truth file or column."""
    tree = ast.parse((EVAL / module).read_text())
    docs = {id(n.body[0]) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    names = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            names.append(n.id)
        elif isinstance(n, ast.Attribute):
            names.append(n.attr)
        elif isinstance(n, (ast.FunctionDef, ast.arg)):
            names.append(n.name if isinstance(n, ast.FunctionDef) else n.arg)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            names.append(n.value)
        elif isinstance(n, ast.alias):
            names.append(n.name)
    # drop the docstrings (module / function / class level string expressions)
    doc_values = {n.body[0].value.value for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    names = [x for x in names if x not in doc_values]
    bad = [(t, x) for x in names for t in FORBIDDEN_TOKENS if t in x]
    assert not bad, bad
    assert docs                                                                                  # the scan did see the docstrings it skips
