"""Tests of eval.s3dfit_leak (docs/S3D_FIT.md 0.12 (f)): an oracle cell of this track may open `gt/points.npz` and `gt.json` of its scene and nothing else of the truth set; the audit of a stored receipt."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_leak as L  # noqa: E402

S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
ALLOWED = [f"{S}/mf3d/gen/scans/s998001/gt/points.npz", f"{S}/mf3d/gen/scans/s998001/gt.json", f"{S}/s3deasy/views/gt__s998001__i1__f000000.npz", f"{S}/s3deasy/views/sam__s998001__i1__f000000.npz",
           f"{S}/s3deasy/sam3d_out/gt__s998001__i1__f000000__pm.npz", f"{S}/s3deasy/stock/captures/EASY_T0_ip_B_gt_stock/s998001/run1/lift.npz", f"{S}/s3deasy/stock/captures/EASY_T0_ip_B_gt_stock/s998001/run1/run.json",
           f"{S}/s3dfit/solidcache/abc.npz", f"{S}/mf3d/gen/scans/s998001/frames.jsonl"]
FORBIDDEN = {f"{S}/mf3d/gen/scans/s998001/gt/underside.npz": "ground-truth file other than",
             f"{S}/mf3d/gen/scans/s998001/gt/masks/000000.png": "ground-truth file other than",
             f"{S}/mf3d/gen/scans/s998001/gt/masks/instances.json": "ground-truth file other than",
             f"{S}/mf3d/gen/scans/s998001/gt/container.npz": "ground-truth file other than",
             f"{S}/s3deasy/stock/cells/EASY_T0_ip_B_gt_stock/s998001.json": "harness cell json",
             "/home/nate/Thesis/results/voldial/round1/r1_items.csv": "round-1 item rows",
             "/home/nate/Thesis/results/voldial/round1/inputs/cells.tsv": "results/voldial",
             "/home/nate/Thesis/results/voldial/test/test_arm_volumes.csv": "TEST",
             f"{S}/s3deasy/test/stock/cells/x.json": "TEST harness cell json",
             "/x/data/metafood3d/apple.obj": "dataset mesh",
             "/x/anything_truth_table.csv": "file named truth",
             "/x/easy_objects.tsv": "object table"}


@pytest.mark.parametrize("p", ALLOWED)
def test_allowed(p):
    assert L.classify(p) is None


@pytest.mark.parametrize("p,why", list(FORBIDDEN.items()))
def test_forbidden(p, why):
    got = L.classify(p)
    assert got is not None and why.lower() in got.lower()


def test_the_guard_raises_on_a_forbidden_open_and_records_the_receipt(tmp_path):
    (tmp_path / "gt" / "masks").mkdir(parents=True)
    np.savez(tmp_path / "gt" / "points.npz", xyz=np.zeros((2, 3)))
    (tmp_path / "gt" / "masks" / "000000.png").write_bytes(b"x")
    (tmp_path / "gt.json").write_text("{}")
    with L.LeakGuard("t") as g:
        np.load(tmp_path / "gt" / "points.npz")
        (tmp_path / "gt.json").read_text()
    rec = g.receipt()
    assert rec["violations"] == 0 and rec["masks"] == "oracle" and L.audit_receipt(rec)["ok"]
    assert any(f.endswith("gt/points.npz") for f in rec["files_read"]) and any(f.endswith("gt.json") for f in rec["files_read"])
    with pytest.raises(L.LeakError):
        with L.LeakGuard("t"):
            (tmp_path / "gt" / "masks" / "000000.png").read_bytes()
    gs = L.LeakGuard("t", strict=False)                                                       # non-strict: records, never raises
    with gs:
        (tmp_path / "gt" / "masks" / "000000.png").read_bytes()
    assert gs.receipt()["violations"] == 1 and not L.audit_receipt(gs.receipt())["ok"]


def test_the_audit_refuses_a_missing_dirty_or_foreign_receipt():
    assert not L.audit_receipt(None)["ok"] and not L.audit_receipt({"guard": "off"})["ok"]
    good = {"guard": "on", "masks": "oracle", "violations": 0, "files_read": [f"{S}/mf3d/gen/scans/s998001/gt/points.npz"]}
    assert L.audit_receipt(good)["ok"]
    assert not L.audit_receipt({**good, "files_read": good["files_read"] + [f"{S}/mf3d/gen/scans/s998001/gt/underside.npz"]})["ok"]       # listed file forbidden although no violation recorded
    assert not L.audit_receipt({**good, "violations": 1})["ok"]
    assert not L.audit_receipt({**good, "masks": "sam"})["ok"]
