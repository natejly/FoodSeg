"""pipeline/eval/coverage_reader.py against files written by the Swift coverage core (capture-app/CoverageCore tests,
SerializationTests.testWriteFixtureForPythonReaderWhenAsked): the summary in meta.json and the binary voxel dump."""
from __future__ import annotations

import base64
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import coverage_reader as cr  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "coverage"


@pytest.fixture
def dump_path(tmp_path):
    """The Swift-written voxel dump (committed as base64 text) decoded to a .bin file."""
    p = tmp_path / "coverage_voxels.bin"
    p.write_bytes(base64.b64decode((FIX / "coverage_voxels.bin.b64").read_text()))
    return p


def test_summary_from_swift_meta():
    cov = cr.load_summary(FIX)
    assert cov is not None and cov["schema"] == "coverage_summary_v1"
    assert cov["config"]["voxelSize"] == pytest.approx(0.004)
    assert cov["config"]["maxVoxels"] == 1000 and cov["capHit"] is True and cov["voxelCount"] == 1000
    assert len(cov["sectorLowSeen"]) == 8 and len(cov["cameraBinFrames"]) == 8
    row = cr.summary_row(cov)
    assert row["voxels"] == 1000 and row["cap_hit"] is True
    assert cov["guideMode"] == "guided" and row["guide_mode"] == "guided" and cr.load_guide_mode(FIX) == "guided"
    assert row["n_items"] == len(cov["itemFoodVoxels"]) and len(cov["itemCoveredPercent"]) == row["n_items"]
    assert row["min_item_pct"] == pytest.approx(min(cov["itemCoveredPercent"]) if cov["itemCoveredPercent"] else cov["densityFullPercent"])
    assert row["sectors_low_seen"] <= row["sectors_occupied"] <= 8


def test_voxel_dump_from_swift(dump_path):
    cov = cr.load_summary(FIX)
    header, arr = cr.load_voxels(dump_path)
    assert header["count"] == len(arr) == cov["voxelCount"]
    assert header["azimuth_bins"] == 8 and header["voxel_size"] == pytest.approx(0.004)
    assert header["centre"] is not None and header["table_y"] is not None
    assert header["table_y"] == pytest.approx(cov["tableHeightM"], abs=1e-6)
    assert header["centre"][0] == pytest.approx(cov["roiCentre"][0], abs=1e-5)
    xyz = cr.voxel_centres(header, arr)
    c = np.array(header["centre"])
    # every stored voxel lies inside the ROI cylinder (radius 0.2 m, one voxel of slack)
    assert (np.hypot(xyz[:, 0] - c[0], xyz[:, 2] - c[2]) <= 0.2 + 0.004).all()
    assert arr["count"].min() >= 1 and arr["count"].max() <= 255
    assert (arr["mask"] < (1 << 24)).all() and (arr["mask"] > 0).all()
    s = cr.voxel_scores(arr)
    assert s.shape == (1000,) and s.min() > 0 and s.max() <= 1.0


def test_no_coverage_key_and_bad_files(tmp_path, dump_path):
    (tmp_path / "meta.json").write_text('{"formatVersion": 1}')
    assert cr.load_summary(tmp_path) is None
    assert cr.load_guide_mode(tmp_path) is None
    (tmp_path / "meta.json").write_text('{"guideMode": "free"}')
    assert cr.load_guide_mode(tmp_path) == "free" and cr.load_summary(tmp_path) is None
    (tmp_path / "meta.json").write_text('{"guideMode": "weird"}')
    with pytest.raises(ValueError):
        cr.load_guide_mode(tmp_path)
    (tmp_path / "meta.json").write_text('{"coverage": {"schema": "other"}}')
    with pytest.raises(ValueError):
        cr.load_summary(tmp_path)
    good = dump_path.read_bytes()
    for name, blob in {"short": b"abc", "magic": b"XXXX" + good[4:], "trunc": good[:-3]}.items():
        p = tmp_path / f"{name}.bin"
        p.write_bytes(blob)
        with pytest.raises(ValueError):
            cr.load_voxels(p)
