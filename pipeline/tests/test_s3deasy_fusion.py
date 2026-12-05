"""eval.s3deasy_fusion (docs/S3D_EASY.md 0.9.6, 0.9.7): the port of the midterm's methods d and f.

* parity: every function that was ported (grid, carve counts, hull, extrusion, voxelisation, fusion) gives the SAME arrays as the archived midterm code (`git show archive/pre-cleanup-2026-12-01:...fusion.py`) on the same inputs;
* geometry on shapes of known size: a cylinder from rendered silhouettes (hull x height map), identical meshes fused;
* the frame rules around the hull (valid frames, the cameras of a scan).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_fusion as FU  # noqa: E402
from eval.splat_s3d.s3d_common import Item  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CYL_R, CYL_H = 0.04, 0.06
V_CYL = np.pi * CYL_R ** 2 * CYL_H * 1e6


def cylinder(seed=0):
    th = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    rim = np.vstack([np.stack([CYL_R * np.cos(th), np.full(400, CYL_H), CYL_R * np.sin(th)], 1), np.stack([CYL_R * np.cos(th), np.zeros(400), CYL_R * np.sin(th)], 1)])
    rng = np.random.default_rng(seed)
    rho, a = CYL_R * np.sqrt(rng.uniform(0, 1, 3000)), rng.uniform(0, 2 * np.pi, 3000)
    top = np.stack([rho * np.cos(a), np.full(3000, CYL_H), rho * np.sin(a)], 1)
    sa, sy = rng.uniform(0, 2 * np.pi, 3000), rng.uniform(0.002, CYL_H, 3000)
    side = np.stack([CYL_R * np.cos(sa), sy, CYL_R * np.sin(sa)], 1)
    item = Item("t", "cyl", 0.0, None, np.array([0.0, 1.0, 0.0]), 0.0, np.vstack([top, side]))
    return rim, item


def midterm_module(old_carve: bool = False):
    """The archived midterm fusion.py executed with its two imports stubbed (None when the tag cannot be read); `old_carve` sets S3D_OLD_CARVE=1 while it is executed (OTHER_TOL = None: the old rule)."""
    try:
        src = subprocess.check_output(["git", "show", "archive/pre-cleanup-2026-12-01:pipeline/eval/sam3d_real/improve/fusion.py"], text=True, cwd=REPO, stderr=subprocess.DEVNULL)
    except Exception:                                                                            # noqa: BLE001
        return None
    common = types.ModuleType("common")
    common.evaluate, common.scans_dir, common.root, common.MODES = None, None, (lambda: Path("/tmp")), ("pm", "mono")
    baseline = types.ModuleType("baseline")
    baseline.baseline_row = None
    saved = {k: sys.modules.get(k) for k in ("common", "baseline")}
    sys.modules["common"], sys.modules["baseline"] = common, baseline
    old_env = os.environ.get("S3D_OLD_CARVE")
    if old_carve:
        os.environ["S3D_OLD_CARVE"] = "1"
    else:
        os.environ.pop("S3D_OLD_CARVE", None)
    try:
        mod = types.ModuleType("midterm_fusion")
        exec(compile(src, "fusion.py", "exec"), mod.__dict__)                                    # noqa: S102
    finally:
        if old_env is None:
            os.environ.pop("S3D_OLD_CARVE", None)
        else:
            os.environ["S3D_OLD_CARVE"] = old_env
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return mod


# ---------------------------------------------------------------------------------------------------------------- parity with the archived midterm code
def test_the_port_gives_the_same_arrays_as_the_archived_midterm_code():
    mid = midterm_module()
    if mid is None:
        pytest.skip("tag archive/pre-cleanup-2026-12-01 not available")
    assert (mid.PITCH, mid.DEF_D, mid.FRAC) == (FU.PITCH, FU.DEF_D, FU.FRAC)
    rim, item = cylinder()
    g1, g2 = FU.Grid(item), mid.Grid(item)
    assert g1.shape == g2.shape and np.array_equal(g1.world, g2.world) and np.array_equal(g1.o, g2.o)
    Ts = SY.ring_cameras(24, 150.0, centre=(0, CYL_H / 2, 0))
    sils = [SY.silhouette(rim, T) for T in Ts]
    viol, seen = mid.carve_counts(g2, [(k, T, SY.K960, sils[k].astype(np.uint8), None) for k, T in enumerate(Ts)], 1, set(range(24)))
    v1, s1 = FU.carve_counts(g1, [(T, SY.K960, sils[k]) for k, T in enumerate(Ts)])
    assert np.array_equal(seen, s1) and np.array_equal(viol[2], v1)
    hm, hm1 = mid.largest_cc(mid.hull_occ(g2, viol, seen, 2, frac=mid.FRAC)), FU.largest_cc(FU.hull_occ(g1, v1, s1))
    assert np.array_equal(hm, hm1)
    assert np.array_equal(mid.extrude_occ(g2, item), FU.extrude_occ(g1, item))
    assert g2.vol_ml(hm & mid.extrude_occ(g2, item)) == FU.hull_x_heightmap(g1, item, [(T, SY.K960, sils[k]) for k, T in enumerate(Ts)])[0]
    ico = trimesh.creation.icosphere(subdivisions=3, radius=0.035)
    V, Fc = ico.vertices + np.array([0.003, 0.04, -0.002]), ico.faces
    o1, o2 = FU.voxelise_mesh(g1, V, Fc), mid.voxelise_mesh(g2, V, Fc)
    assert np.array_equal(o1, o2) and o1.sum() > 1000
    occs = [o1, FU.voxelise_mesh(g1, V + 0.002, Fc), FU.voxelise_mesh(g1, V - 0.0015, Fc)]
    assert np.array_equal(FU.fuse_sdf(occs), mid.fuse(occs, "sdf"))


def test_the_running_sum_fusion_equals_the_stacked_mean_form():
    rng = np.random.default_rng(1)
    occs = [rng.random((12, 11, 9)) > 0.5 for _ in range(5)]
    from scipy import ndimage as ndi
    stacked = np.mean([ndi.distance_transform_edt(o) - ndi.distance_transform_edt(~o) for o in occs], 0) > 0
    assert np.array_equal(FU.fuse_sdf(occs), stacked)
    assert np.array_equal(FU.fuse_sdf([occs[0]] * 4), occs[0])           # identical meshes: the fusion is the mesh


# ---------------------------------------------------------------------------------------------------------------- geometry of known shapes
def test_hull_x_heightmap_of_a_cylinder_from_rendered_silhouettes_and_the_coverage_effect():
    rim, item = cylinder()
    grid = FU.Grid(item)
    ratio = {}
    for span in (360.0, 120.0):
        Ts = SY.ring_cameras(24, span, centre=(0, CYL_H / 2, 0))
        vol, diag = FU.hull_x_heightmap(grid, item, [(T, SY.K960, SY.silhouette(rim, T)) for T in Ts])
        ratio[span] = vol / V_CYL
        assert diag["n_views"] == 24 and diag["seen_max"] == 24
    # the visual hull contains the object; the method's own 2 px dilation of the silhouettes (1.1 mm here) and the half-voxel of the surface voxels add a known bias of about +11 % at this size
    assert 1.0 <= ratio[360.0] <= 1.16
    # one side of the item only (an arc of 120 degrees, like the standard capture): fewer constraints, a larger hull
    assert ratio[120.0] > ratio[360.0] + 0.03


def test_a_hull_needs_at_least_two_carving_views_and_a_tenth_of_the_seeing_views():
    rim, item = cylinder()
    grid = FU.Grid(item)
    T = SY.ring_cameras(1, 360.0, centre=(0, CYL_H / 2, 0))[0]
    one = [(T, SY.K960, SY.silhouette(rim, T))]
    viol, seen = FU.carve_counts(grid, one)
    assert viol.max() == 1 and seen.max() == 1                 # one view cannot remove a voxel (viol >= 2 is required) ...
    assert FU.hull_occ(grid, viol, seen).all()
    viol2, seen2 = FU.carve_counts(grid, one * 2)
    assert viol2.max() == 2 and not FU.hull_occ(grid, viol2, seen2).all()      # ... two views that agree remove it
    # the fraction rule: 2 carving views among 30 seeing views (2 < 0.1 x 30) keep the voxel
    viol3 = np.array([2], np.uint16)
    assert FU.hull_occ(types.SimpleNamespace(shape=(1,)), viol3, np.array([30], np.uint16))[0] and not FU.hull_occ(types.SimpleNamespace(shape=(1,)), viol3, np.array([19], np.uint16))[0]


# ---------------------------------------------------------------------------------------------------------------- frames around the hull
def test_valid_hull_frames_follow_the_area_and_tracking_rules(tmp_path):
    big, small = np.ones((720, 960), bool), np.zeros((720, 960), bool)
    small[:10, :10] = True
    sil = {0: big, 1: big, 2: small, 3: big, 4: np.zeros((720, 960), bool), 5: big}
    cams = {i: SY.K960 for i in range(6)}
    run = {"poses": {i: np.eye(4) for i in range(6)}, "normal": {0: True, 1: True, 2: True, 3: False, 4: True, 5: True}}
    views, used = F.hull_views(run, sil, cams)
    assert used == [0, 1, 5]                      # 2: area below 0.2 x median, 3: tracking not normal, 4: empty mask
    assert F.hull_views(run, {4: sil[4]}, cams) == ([], [])


def test_scan_cameras_scale_the_arkit_intrinsics_to_960(tmp_path):
    K = np.array([[1500.0, 0.0, 960.0], [0.0, 1500.0, 720.0], [0.0, 0.0, 1.0]])
    (tmp_path / "frames.jsonl").write_text("\n".join(json.dumps({"index": i, "imageWidth": 1920, "imageHeight": 1440, "intrinsics": K.tolist()}) for i in (3, 7)) + "\n")
    c = F.scan_cameras(tmp_path)
    assert sorted(c) == [3, 7] and np.allclose(c[3], [[750, 0, 480], [0, 750, 360], [0, 0, 1]])
