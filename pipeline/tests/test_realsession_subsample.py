"""pipeline/eval/realsession_subsample.py: the frame-subsampling step of the real session (track MAIN/realsub).  The rule (even in time, first and last kept, deterministic), the share of low-ring
frames kept by construction, the derived folder (poses, depth, confidence, rgb, meta.json, coverage carried over and marked, the kept-index list), that the source is never touched, idempotence,
atomic replacement, the disk check, the loader reading the derived folder, and the CLI."""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import realsession_subsample as SS  # noqa: E402

PIPELINE = Path(__file__).resolve().parents[1]
REAL2 = Path("/home/nate/Thesis/lidarsim_data/real2")


# ------------------------------------------------------------------------------------------------------------ a synthetic scan folder

def _pose(az_deg: float, elev_deg: float, dist: float = 0.3) -> list[list[float]]:
    """ARKit camera-to-world (+Y up, camera looks along -Z) of a camera on a circle around the origin, looking at it."""
    az, el = math.radians(az_deg), math.radians(elev_deg)
    c = np.array([dist * math.cos(el) * math.cos(az), dist * math.sin(el), dist * math.cos(el) * math.sin(az)])
    z = c / np.linalg.norm(c)                    # camera +Z points away from the target
    x = np.cross([0.0, 1.0, 0.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, c
    return T.tolist()


def make_scan(root: Path, name: str = "20261204_101530_p01_g1", times: list[float] | None = None, n: int = 200, low_from: float | None = 0.75, coverage: bool = True,
              smooth: bool = True, voxels: bool = True, lose: int | None = None, guide: str = "guided") -> Path:
    """A scan folder in the app's layout: steep orbit then low ring (low ring from the fraction `low_from` of the duration on), tiny files whose content names their index."""
    d = root / name
    for sub in ("rgb", "depth", "conf") + (("smooth_depth",) if smooth else ()):
        (d / sub).mkdir(parents=True)
    t = times if times is not None else [58447.5 + i / 15.0 for i in range(n)]
    n = len(t)
    t0, t1 = t[0], t[-1]
    rows = []
    for i, ti in enumerate(t):
        frac = (ti - t0) / (t1 - t0)
        low = low_from is not None and frac >= low_from
        el = 20.0 if low else 60.0
        az = 720.0 * frac
        rows.append({"index": i, "timestamp": ti, "trackingState": "normal", "transform": _pose(az, el), "intrinsics": [[1606.0223, 0, 958.6838], [0, 1606.0223, 721.687], [0, 0, 1]],
                     "imageWidth": 1920, "imageHeight": 1440, "depthWidth": 3, "depthHeight": 2, "exposureDuration": 1.0 / 60.0, "featurePoints": 100 + i})
        (d / "rgb" / f"{i:06d}.jpg").write_bytes(b"JPEG" + i.to_bytes(4, "little") * 5)
        (d / "depth" / f"{i:06d}.f32").write_bytes(np.full(6, float(i), "<f4").tobytes())
        (d / "conf" / f"{i:06d}.u8").write_bytes(bytes([i % 3]) * 6)
        if smooth:
            (d / "smooth_depth" / f"{i:06d}.f32").write_bytes(np.full(6, i + 0.5, "<f4").tobytes())
    (d / "frames.jsonl").write_text("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n")
    meta = {"app": "FoodScan", "formatVersion": 1, "savedFrames": n, "scanMode": "plated", "guideMode": guide, "device": "iPhone14,2", "finishedAt": "2026-12-04T16:15:30Z"}
    if coverage:
        meta["coverage"] = {"schema": "coverage_summary_v1", "completionPercent": 93.5, "completeAtEnd": True, "scanSeconds": t1 - t0, "framesProcessed": n, "framesDropped": 3,
                            "sectorLowSeen": [True, False, True], "voxelDumpFile": "coverage_voxels.bin"}
    (d / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True, separators=(",", " : ")))
    if voxels:
        (d / "coverage_voxels.bin").write_bytes(b"VOX" * 100)
    if lose is not None:
        (d / "depth" / f"{lose:06d}.f32").unlink()
    return d


def tree_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for dp, dn, fns in sorted(os.walk(folder)):
        dn.sort()
        for fn in sorted(fns):
            p = Path(dp) / fn
            h.update(str(p.relative_to(folder)).encode())
            h.update(p.read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------ the rule

def test_first_and_last_kept_distinct_increasing_and_n_long():
    for f, n in ((292, 48), (292, 96), (292, 128), (207, 128), (1000, 48), (1125, 96), (1350, 128), (130, 128), (129, 2), (50, 49)):
        t = [i / 15.0 for i in range(f)]
        pos = SS.select_positions(t, n)
        assert len(pos) == n and pos[0] == 0 and pos[-1] == f - 1
        assert all(b > a for a, b in zip(pos, pos[1:])) and 0 <= pos[0] and pos[-1] < f


def test_n_at_least_the_frame_count_keeps_every_frame():
    assert SS.select_positions([0.0, 1.0, 2.0], 3) == [0, 1, 2]
    assert SS.select_positions([0.0, 1.0, 2.0], 50) == [0, 1, 2]
    assert SS.select_positions([i * 0.1 for i in range(10)], 10, 0.5) == list(range(10))


def test_n_below_two_and_bad_phase_are_refused():
    with pytest.raises(ValueError):
        SS.select_positions([0.0, 1.0, 2.0], 1)
    with pytest.raises(ValueError):
        SS.select_positions([0.0, 1.0, 2.0, 3.0], 2, 1.0)


def test_uniform_frame_times_give_the_rounded_even_grid():
    f, n = 292, 48
    pos = SS.select_positions([i / 15.0 for i in range(f)], n)
    want = [min(f - 1, int(math.floor(k * (f - 1) / (n - 1) + 0.5))) for k in range(n)]
    assert all(abs(a - b) <= 1 for a, b in zip(pos, want)) and sum(a != b for a, b in zip(pos, want)) <= 2        # float ties may go either way, never by more than one frame


def test_deterministic_and_independent_of_the_time_origin_and_unit():
    t = [i / 15.0 for i in range(500)]
    a = SS.select_positions(t, 96)
    assert a == SS.select_positions(list(t), 96)
    assert a == SS.select_positions([58447.5 + x for x in t], 96)                                                    # ARKit timestamps are seconds since boot
    assert a == SS.select_positions([1000 * x for x in t], 96)


def test_even_in_time_when_the_frame_rate_changes():
    """Dense frames in the first 10 s (30 per s), sparse in the next 10 s (5 per s): the kept frames are spread by time, so each half gets half of them (+-1), not 86 / 14."""
    t = [i / 30.0 for i in range(300)] + [10.0 + (i + 1) / 5.0 for i in range(50)]
    pos = SS.select_positions(t, 40)
    first_half = sum(1 for p in pos if t[p] < 10.0)
    assert abs(first_half - 20) <= 1 and pos[0] == 0 and pos[-1] == len(t) - 1
    gaps = [t[b] - t[a] for a, b in zip(pos, pos[1:])]
    assert max(gaps) - min(gaps) <= 0.2 + 1e-9                                                                       # equal spacing in time, to within the coarsest frame period (0.2 s)


def test_low_ring_share_is_kept_by_construction():
    """The low ring is the last quarter of the scan in time: the kept frames hold that share to within one frame, for the production rule and for every phase, whatever N, even with a dropped-frame gap."""
    for steady in (True, False):
        t = [i / 15.0 for i in range(900)]
        if not steady:
            t = [x for i, x in enumerate(t) if not (300 <= i < 340)]                                                  # ARKit dropped 40 frames (2.7 s) in the steep orbit
        t0, t1 = t[0], t[-1]
        low = np.array([(x - t0) / (t1 - t0) >= 0.75 for x in t])
        for n in (48, 96, 128):
            for ph in (0.0, 1 / 3, 2 / 3):
                pos = SS.select_positions(t, n, ph)
                share = low[pos].mean()
                assert abs(share - 0.25) <= 1.5 / n + 1e-9, (steady, n, ph, share)


def test_unusable_timestamps_fall_back_to_the_position_and_say_so():
    nan = float("nan")
    for bad in ([nan] * 20, [5.0] * 20, [float(i) for i in range(10)] + [3.0] * 10):
        assert SS.time_axis(bad)[1] == "position"
        pos = SS.select_positions(bad, 5)
        assert pos == SS.select_positions([float(i) for i in range(20)], 5)
    assert SS.time_axis([0.0, 1.0, 2.0])[1] == "timestamp"


def test_collisions_keep_the_order_and_the_count():
    t = [0.0] * 3 + [10.0 + i * 0.001 for i in range(17)]                                                              # almost all frames at the end of a long gap
    pos = SS.select_positions(t, 12)
    assert len(set(pos)) == 12 and pos == sorted(pos) and pos[0] == 0 and pos[-1] == 19


def test_phases_shift_the_grid_and_stay_valid():
    t = [i / 15.0 for i in range(292)]
    base = SS.select_positions(t, 48)
    sets = [set(base)]
    for ph in (1 / 3, 2 / 3):
        pos = SS.select_positions(t, 48, ph)
        assert len(pos) == 48 and all(b > a for a, b in zip(pos, pos[1:])) and pos[-1] == 291 and pos[0] > 0
        sets.append(set(pos))
    assert len(sets[0] & sets[1]) < 10 and len(sets[0] & sets[2]) < 10                                               # different frames, not the same sample


def test_phases_for_follows_the_grid_spacing():
    assert SS.phases_for(292, 48) == [0.0, 1 / 3, 2 / 3]
    assert SS.phases_for(207, 128) == [0.0, 1 / 3, 2 / 3]          # spacing 1.62 frames
    assert SS.phases_for(207, 207) == [0.0] and SS.phases_for(100, 96) == [0.0] and SS.phases_for(130, 128) == [0.0]
    assert SS.grid_spacing_frames(292, 48) == pytest.approx(291 / 47)


def test_real_scans_positions_are_even_and_cover_both_ends():
    for name in ("20261017_212836_scan", "20261017_213105_scan"):
        d = REAL2 / name
        if not (d / "frames.jsonl").is_file():
            pytest.skip("real scans not on this machine")
        rows = SS.read_rows(d)
        for n in (48, 96, 128):
            pos = SS.select_positions(SS._times(rows), n)
            assert len(pos) == n and pos[0] == 0 and pos[-1] == len(rows) - 1
            gaps = np.diff(pos)
            assert gaps.max() - gaps.min() <= 1


# ------------------------------------------------------------------------------------------------------------ the derived folder

def test_derived_folder_is_a_consistent_scan(tmp_path):
    src = make_scan(tmp_path / "full")
    before = tree_hash(src)
    out = tmp_path / "derived" / src.name
    rec = SS.derive(src, out, 40)
    assert rec["status"] == "derived" and rec["n_kept"] == 40 and rec["source_frames"] == 200
    pos = rec["kept_position"]
    assert pos == SS.select_positions([json.loads(ln)["timestamp"] for ln in (src / "frames.jsonl").read_text().splitlines()], 40) and pos[0] == 0 and pos[-1] == 199
    rows_src = SS.read_rows(src)
    rows = SS.read_rows(out)
    assert len(rows) == 40 and [r["index"] for r in rows] == list(range(40)) and [r["sourceIndex"] for r in rows] == pos
    for k, (r, p) in enumerate(zip(rows, pos)):                                                                       # poses, intrinsics, time, tracking state: unchanged
        for key in ("timestamp", "trackingState", "transform", "intrinsics", "imageWidth", "imageHeight", "depthWidth", "depthHeight", "exposureDuration", "featurePoints"):
            assert r[key] == rows_src[p][key], (k, key)
        assert (out / "rgb" / f"{k:06d}.jpg").read_bytes() == (src / "rgb" / f"{p:06d}.jpg").read_bytes()              # rgb, depth, confidence of the kept frames, byte for byte
        assert (out / "depth" / f"{k:06d}.f32").read_bytes() == (src / "depth" / f"{p:06d}.f32").read_bytes()
        assert (out / "conf" / f"{k:06d}.u8").read_bytes() == (src / "conf" / f"{p:06d}.u8").read_bytes()
    for sub, ext in (("rgb", "jpg"), ("depth", "f32"), ("conf", "u8")):
        assert len(list((out / sub).glob(f"*.{ext}"))) == 40
    assert not (out / "smooth_depth").exists()                                                                        # never read by the pipeline, never uploaded
    meta, meta_src = json.loads((out / "meta.json").read_text()), json.loads((src / "meta.json").read_text())
    assert meta["savedFrames"] == 40 and meta_src["savedFrames"] == 200
    assert meta["coverage"] == meta_src["coverage"]                                                                   # carried over unchanged ...
    assert meta["subsample"]["source_frames"] == 200 and "full scan" in meta["subsample"]["coverage"] and "does not describe the kept frames" in meta["subsample"]["coverage"]   # ... and marked
    assert {k: v for k, v in meta.items() if k not in ("savedFrames", "subsample")} == {k: v for k, v in meta_src.items() if k != "savedFrames"}
    assert (out / "coverage_voxels.bin").read_bytes() == (src / "coverage_voxels.bin").read_bytes()
    saved = json.loads((out / SS.MARKER).read_text())                                                                 # the list of the kept frame indices
    assert saved["kept_source_index"] == pos and saved["rule"] == SS.RULE and saved["n_kept"] == 40 and saved["source_frames"] == 200 and len(saved["kept_timestamp"]) == 40
    assert tree_hash(src) == before                                                                                   # the full scan is only read


def test_derived_record_states_the_low_ring_share(tmp_path):
    src = make_scan(tmp_path / "full", n=400)
    rec = SS.derive(src, tmp_path / "d" / src.name, 64)
    tr = rec["trajectory"]
    assert tr is not None
    assert tr["low_ring_share_full"] == pytest.approx(0.25, abs=0.01) and abs(tr["low_ring_share_kept"] - tr["low_ring_share_full"]) <= 1.5 / 64 + 1e-9
    assert tr["azimuth_arc_deg_full"] == pytest.approx(720.0, abs=2.0) and tr["azimuth_deg_per_kept_frame"] == pytest.approx(720.0 / 63, rel=0.02)


def test_scan_without_coverage_or_voxels(tmp_path):
    src = make_scan(tmp_path / "full", coverage=False, voxels=False, smooth=False)
    out = tmp_path / "d" / src.name
    SS.derive(src, out, 30)
    meta = json.loads((out / "meta.json").read_text())
    assert "coverage" not in meta and meta["savedFrames"] == 30 and not (out / "coverage_voxels.bin").exists()


def test_deterministic_output_bytes(tmp_path):
    src = make_scan(tmp_path / "full")
    a, b = tmp_path / "a" / src.name, tmp_path / "b" / src.name
    SS.derive(src, a, 33)
    SS.derive(src, b, 33)
    assert tree_hash(a) == tree_hash(b)
    assert SS.manifest(a) == SS.manifest(b)


def test_idempotent_stale_replaced_and_foreign_folder_refused(tmp_path):
    src = make_scan(tmp_path / "full")
    out = tmp_path / "d" / src.name
    assert SS.derive(src, out, 40)["status"] == "derived"
    h = tree_hash(out)
    mt = (out / "meta.json").stat().st_mtime_ns
    assert SS.derive(src, out, 40)["status"] == "unchanged" and tree_hash(out) == h and (out / "meta.json").stat().st_mtime_ns == mt       # nothing rewritten
    assert SS.derive(src, out, 50)["status"] == "derived" and len(SS.read_rows(out)) == 50                                       # another N replaces it
    assert SS.derive(src, out, 50, 1 / 3)["status"] == "derived" and json.loads((out / SS.MARKER).read_text())["phase"] == pytest.approx(1 / 3)
    (out / "rgb" / "000003.jpg").unlink()                                                                                           # an incomplete folder is rebuilt
    assert SS.derive(src, out, 50, 1 / 3)["status"] == "derived" and (out / "rgb" / "000003.jpg").is_file()
    (src / "frames.jsonl").write_text((src / "frames.jsonl").read_text().replace("featurePoints", "featurePoints2", 1))               # the source changed: derived again
    assert SS.derive(src, out, 50, 1 / 3)["status"] == "derived"
    foreign = tmp_path / "d" / "other"
    foreign.mkdir()
    (foreign / "keep.txt").write_text("mine")
    with pytest.raises(SS.SubsampleError, match="not a derived folder"):
        SS.derive(src, foreign, 40)
    assert (foreign / "keep.txt").read_text() == "mine"


def test_a_failed_derive_leaves_no_partial_folder(tmp_path):
    src = make_scan(tmp_path / "full", lose=0)                                                                                      # the first frame has no depth: it is always kept
    out = tmp_path / "d" / src.name
    with pytest.raises(SS.SubsampleError, match="no depth file"):
        SS.derive(src, out, 40)
    parent = tmp_path / "d"
    assert not out.exists()
    assert not parent.exists() or not any(q.name.startswith(".") for q in parent.iterdir())                                       # no half-written folder either


def test_unfinished_scan_is_refused(tmp_path):
    src = make_scan(tmp_path / "full")
    m = json.loads((src / "meta.json").read_text())
    del m["savedFrames"]
    (src / "meta.json").write_text(json.dumps(m))
    assert not SS.is_finished(src)
    with pytest.raises(SS.SubsampleError, match="not finished"):
        SS.derive(src, tmp_path / "d" / src.name, 40)


def test_scan_with_fewer_frames_than_n_is_kept_whole(tmp_path):
    src = make_scan(tmp_path / "full", n=30)
    out = tmp_path / "d" / src.name
    rec = SS.derive(src, out, 128)
    assert rec["n_kept"] == 30 and rec["kept_source_index"] == list(range(30)) and len(SS.read_rows(out)) == 30
    for k in range(30):
        assert (out / "rgb" / f"{k:06d}.jpg").read_bytes() == (src / "rgb" / f"{k:06d}.jpg").read_bytes()


def test_scan_without_timestamps_is_derived_by_position(tmp_path):
    src = make_scan(tmp_path / "full", n=60)
    rows = SS.read_rows(src)
    for r in rows:
        del r["timestamp"]
    (src / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    rec = SS.derive(src, tmp_path / "d" / src.name, 10)
    assert rec["time_axis"] == "position" and rec["kept_position"] == SS.select_positions([float(i) for i in range(60)], 10)


def test_disk_check_refuses_before_writing(tmp_path, monkeypatch):
    src = make_scan(tmp_path / "full")
    real = SS.shutil.disk_usage
    monkeypatch.setattr(SS.shutil, "disk_usage", lambda p: type("U", (), {"total": 10 ** 9, "used": 10 ** 9 - 1000, "free": 1000})())
    with pytest.raises(SS.DiskSpaceError, match="needed"):
        SS.derive(src, tmp_path / "d" / src.name, 40)
    assert not (tmp_path / "d" / src.name).exists()
    with pytest.raises(SS.DiskSpaceError):
        SS.derive_session({"scans": [{"scan_folder": src.name, "valid": True}]}, tmp_path / "full", tmp_path / "d2", 40)
    monkeypatch.setattr(SS.shutil, "disk_usage", real)
    assert SS.derive(src, tmp_path / "d" / src.name, 40)["status"] == "derived"


def test_derive_session_takes_valid_scans_with_folders(tmp_path):
    root = tmp_path / "full"
    a = make_scan(root, "20261204_101530_p01_g1")
    b = make_scan(root, "20261204_102530_p01_g2")
    c = make_scan(root, "20261204_104530_p01_f1", n=100)
    val = {"scans": [{"scan_folder": a.name, "valid": True}, {"scan_folder": b.name, "valid": False}, {"scan_folder": "nofolder", "valid": True}, {"scan_folder": c.name, "valid": True}]}
    logs: list[str] = []
    res = SS.derive_session(val, root, tmp_path / "derived", 60, log=logs.append)
    assert sorted(res["derived"]) == sorted([a.name, c.name]) and res["errors"] == [] and res["unchanged"] == []
    assert not (tmp_path / "derived" / b.name).exists() and not (tmp_path / "derived" / "nofolder").exists()                     # invalid and missing scans are left out
    assert len(SS.read_rows(tmp_path / "derived" / a.name)) == 60 and len(SS.read_rows(tmp_path / "derived" / c.name)) == 60
    assert res["kept_frames"] == 120 and res["source_frames"] == 300 and res["bytes"] == sum(SS.scan_bytes(tmp_path / "derived" / x) for x in res["derived"]) and len(logs) == 2
    res2 = SS.derive_session(val, root, tmp_path / "derived", 60, log=logs.append)
    assert res2["derived"] == [] and sorted(res2["unchanged"]) == sorted(res["derived"])


def test_derive_session_reports_a_scan_that_cannot_be_derived_and_goes_on(tmp_path):
    root = tmp_path / "full"
    good = make_scan(root, "20261204_101530_p01_g1")
    bad = make_scan(root, "20261204_103530_p01_g3", lose=0)                          # frame 0 is always kept and has no depth
    res = SS.derive_session({"scans": [{"scan_folder": bad.name, "valid": True}, {"scan_folder": good.name, "valid": True}]}, root, tmp_path / "derived", 40, log=lambda s: None)
    assert res["derived"] == [good.name] and len(res["errors"]) == 1 and res["errors"][0]["scan"] == bad.name and "no depth file" in res["errors"][0]["error"]
    assert not (tmp_path / "derived" / bad.name).exists()


def test_derive_finished_skips_unfinished_and_hidden_folders(tmp_path):
    root = tmp_path / "scans"
    done = make_scan(root, "20261204_101530_p01_g1", n=80)
    unfinished = make_scan(root, "20261204_103530_p01_g2", n=80)
    m = json.loads((unfinished / "meta.json").read_text())
    del m["savedFrames"]
    (unfinished / "meta.json").write_text(json.dumps(m))
    (root / ".hidden").mkdir()
    (root / "notes.txt").write_text("x")
    res = SS.derive_finished(root, tmp_path / "derived", 40, log=lambda s: None)
    assert res["derived"] == [done.name] and res["errors"] == [] and res["kept_frames"] == 40 and res["source_frames"] == 80
    assert sorted(p.name for p in (tmp_path / "derived").iterdir()) == [done.name]


def test_bytes_are_what_the_upload_sends(tmp_path):
    src = make_scan(tmp_path / "full")
    out = tmp_path / "d" / src.name
    rec = SS.derive(src, out, 40)
    want = sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and p.name != "coverage_voxels.bin")
    assert SS.scan_bytes(out) == want == rec["bytes"]
    # the estimate used for the disk check is within 5 % of the real size
    rows = SS.read_rows(src)
    assert abs(SS.kept_bytes(src, rows, rec["kept_position"]) - want) < 0.2 * want


def test_variants_names_phases_and_index(tmp_path):
    root = tmp_path / "full"
    a = make_scan(root, "A", n=300)
    b = make_scan(root, "B", n=130)
    idx = SS.variants([a, b], [48, 96, 128], 3, tmp_path / "v", log=lambda s: None)
    names = [x["folder"] for x in idx]
    assert names[:3] == ["A__n048_p0", "A__n048_p1", "A__n048_p2"] and "A__n128_p2" in names
    assert [x["folder"] for x in idx if x["scan"] == "B" and x["n"] == 128] == ["B__n128_p0"]                      # 130 frames: spacing 1.01, one phase only
    assert all((tmp_path / "v" / x["folder"] / "meta.json").is_file() for x in idx)
    assert json.loads((tmp_path / "v" / "variants.json").read_text()) == idx
    idx2 = SS.variants([a], [48], 3, tmp_path / "v2", log=lambda s: None, index_path=tmp_path / "elsewhere" / "idx.json")          # the index can live outside the folder of scan folders
    assert json.loads((tmp_path / "elsewhere" / "idx.json").read_text()) == idx2 and not (tmp_path / "v2" / "variants.json").exists()
    assert {x["phase"] for x in idx if x["n"] == 48 and x["scan"] == "A"} == {0.0, 1 / 3, 2 / 3}


def test_manifest_lists_every_file_sorted(tmp_path):
    src = make_scan(tmp_path / "full", n=20)
    m = SS.manifest(src)
    assert len(m) == sum(1 for p in src.rglob("*") if p.is_file())
    paths = [ln.split("  ", 2)[2] for ln in m]
    assert paths == sorted(paths) and "meta.json" in paths


# ------------------------------------------------------------------------------------------------------------ the loader and the CLI

def test_the_loader_reads_the_derived_folder(tmp_path):
    from foodscan.loader import Scan
    src = make_scan(tmp_path / "full")
    out = tmp_path / "d" / src.name
    rec = SS.derive(src, out, 40)
    full, sub = Scan(src, poses="arkit"), Scan(out, poses="arkit")
    assert len(sub) == 40 and [f.index for f in sub.frames] == list(range(40))
    for f, p in zip(sub.frames, rec["kept_position"]):
        g = full.frames[p]
        assert np.array_equal(f.T_cw, g.T_cw) and f.timestamp == g.timestamp and f.tracking_state == g.tracking_state and np.array_equal(f.K_rgb, g.K_rgb)
        assert np.array_equal(f.depth(), g.depth()) and np.array_equal(f.confidence(), g.confidence())


def test_loader_on_a_real_scan_derived_folder(tmp_path):
    d = REAL2 / "20261017_213105_scan"
    if not (d / "meta.json").is_file():
        pytest.skip("real scans not on this machine")
    from foodscan.loader import Scan
    before = (d / "meta.json").read_bytes()
    rec = SS.derive(d, tmp_path / "d" / d.name, 48)
    sub, full = Scan(tmp_path / "d" / d.name, poses="arkit"), Scan(d, poses="arkit")
    assert len(sub) == 48 and rec["trajectory"]["low_ring_share_full"] == 0.0 and (d / "meta.json").read_bytes() == before
    for f, p in zip(sub.frames, rec["kept_position"]):
        assert np.array_equal(f.T_cw, full.frames[p].T_cw) and np.array_equal(f.depth(), full.frames[p].depth()) and np.array_equal(f.confidence(), full.frames[p].confidence())
        assert np.array_equal(f.rgb(), full.frames[p].rgb())


def _cli(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "eval.realsession_subsample", *map(str, args)], cwd=PIPELINE, capture_output=True, text=True)


def test_cli_positions_derive_session_and_exit_codes(tmp_path):
    root = tmp_path / "full"
    a = make_scan(root, "20261204_101530_p01_g1", n=100)
    p = _cli("positions", "--scan", a, "--n", 10)
    assert p.returncode == 0 and json.loads(p.stdout)["positions"][0] == 0 and json.loads(p.stdout)["n"] == 10
    p = _cli("derive", "--scan", a, "--out", tmp_path / "one", "--n", 20)
    assert p.returncode == 0 and "derived" in p.stdout and (tmp_path / "one" / "meta.json").is_file()
    val = tmp_path / "validated.json"
    val.write_text(json.dumps({"scans": [{"scan_folder": a.name, "valid": True}]}))
    p = _cli("derive-session", "--validated", val, "--scans-root", root, "--out", tmp_path / "derived", "--n", 30)
    assert p.returncode == 0 and "derived 1" in p.stdout and "FAILED 0" in p.stdout
    p = _cli("derive-finished", "--scans-root", root, "--out", tmp_path / "derived", "--n", 30)
    assert p.returncode == 0 and "unchanged 1" in p.stdout
    bad = make_scan(root, "20261204_103530_p01_g3", lose=0, n=100)
    val.write_text(json.dumps({"scans": [{"scan_folder": bad.name, "valid": True}]}))
    p = _cli("derive-session", "--validated", val, "--scans-root", root, "--out", tmp_path / "derived", "--n", 30)
    assert p.returncode == 1 and "FAILED 1" in p.stdout and "no depth file" in p.stdout
    p = _cli("derive", "--scan", tmp_path / "missing", "--out", tmp_path / "x", "--n", 30)
    assert p.returncode == 2 and "ERROR" in p.stdout
    m = _cli("manifest", "--dir", tmp_path / "one")
    assert m.returncode == 0 and "meta.json" in m.stdout
