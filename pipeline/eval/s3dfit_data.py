"""s3dfit_data: the loaders of track MAIN/s3dfit (docs/S3D_FIT.md 0.12): the inputs of a cell exactly as S_hid takes them, the SAM 3D meshes with the midterm's placement, the truth in the frame of a run.  Everything
here reuses the s3deasy / splat functions by import; nothing of them is edited.  Units: metres, mL.  Frames: "run" = the frame of a stock run (rung B: the in-run refined poses; P, NP: the ground-truth poses);
"true" = the ARKit frame of `gt/points.npz`; x_true = R x_run + t, with (R, t) = `registration` (rung B: `dishfit_gt.register`, the one the budget and O_ext use; P and NP: the identity).

The interface the fits of the next stage use (a fit never reads the truth; only the oracle code paths call `true_shape` and `registration`):

    read_cells(path)                             -> [dict(celltag, scan_dir, capture, sensor, rung, masks, split, scene)]       the cells file of a stock run
    load_cell(stock_root, celltag, scene, iid)   -> Cell: run1 (load_run), item (make_item of run1, the S_ext frame), carve (load_hid_ctx of the carve run: run, item, Pall, cap, v_carve, hidden_ml, dir)
    view_files(views_dir, masks, scene, iid)     -> the view files of the group's meshes;   view_item_ids(views_dir, masks, scene) -> [item ids]
    group_frames(vfiles, sam_dir, run)           -> [Frame] with the run's poses (s3deasy_fit.make_frames)
    SolidCache(dir).solid(V, F)                  -> MeshSolid (soft occupancy of the filled mesh in its local frame; cached on disk by the content of the mesh);  solid_cache(cache) patches s3d_common.local_volume
    midterm_placement(f, item, cache)            -> Placed: the midterm's placement E0 (SAM 3D pose, extent scale) and E0i (E0 + s3d_icp.icp onto P) as affine maps local -> run frame
    true_shape(scan_dir)                         -> TrueShape (ORACLE: the true solid of the budget, `gt/points.npz` + `gt.json` only);  registration(scan_dir, rung, cloud_xyz, n, d) -> (R, t, info)
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy import ndimage

from eval import s3deasy_fit as F
from eval import s3deasy_oext as O
from eval.splat_s3d import s3d_common as SC
from eval.splat_s3d.s3d_baseline import baseline_row
from eval.splat_s3d.s3d_icp import icp

PAD = 3                                      # the padding of s3d_common.fill_voxels
N_SEARCH, N_FINAL, N_SURF_ICP, N_SURF_CH, N_MESH_ICP, N_MESH_CH = 40_000, 400_000, 12_000, 20_000, 6_000, 20_000


# ------------------------------------------------------------------------------------------------------------------------------ cells
def read_cells(path: Path) -> list[dict]:
    """The cells file of a stock run (eval.voldial_common format): celltag, set, scan_dir, capture, sensor, rung, masks, ..., split."""
    cells = []
    for ln in Path(path).read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.split("\t")
        cells.append({"celltag": p[0], "scan_dir": p[2], "capture": p[3], "sensor": p[4], "rung": p[5], "masks": p[6], "split": p[-1], "scene": Path(p[2]).name})
    return cells


def view_item_ids(views_dir: Path, masks: str, scene: str) -> list[int]:
    return sorted({int(p.name.split("__i")[1].split("__f")[0]) for p in Path(views_dir).glob(f"{masks}__{scene}__i*__f*.npz")})


def view_files(views_dir: Path, masks: str, scene: str, iid: int) -> list[Path]:
    return sorted(Path(views_dir).glob(f"{masks}__{scene}__i{iid}__f*.npz"))


@dataclass
class Cell:
    celltag: str
    scene: str
    iid: int
    run1: dict                      # s3deasy_fit.load_run of the stock run
    item: object                    # s3d_common.Item of run1 (the frame and plane of S_ext, the extent diagnostics)
    carve: dict | None              # s3deasy_fit.load_hid_ctx of the carve run (run2 if it exists, else run1): run, item, Pall, cap, v_carve, hidden_ml, dir
    dirs: dict = field(default_factory=dict)


def load_cell(stock_root: Path, celltag: str, scene: str, iid: int) -> Cell:
    """The inputs of a cell exactly as `s3deasy_fit.fit_cell` takes them: run1 = the stock run, the carve run = run2 (the forced carve) when the stock gate chose plane closing, else run1."""
    cap = Path(stock_root) / "captures" / celltag / scene
    if not (cap / "DONE").exists():
        raise FileNotFoundError(f"no capture (no DONE): {cap}")
    run_dir = cap / "run1"
    carve_dir = cap / "run2" if (cap / "run2" / "run.json").exists() else run_dir
    run1 = F.load_run(run_dir)
    return Cell(celltag, scene, int(iid), run1, F.make_item(run1, iid, scene), F.load_hid_ctx(carve_dir, iid), {"run1": str(run_dir), "carve": str(carve_dir)})


def camera_centres(run: dict) -> np.ndarray:
    """Camera centres (world) of the run's frames with normal tracking (poses.npz)."""
    return np.array([np.asarray(T, float)[:3, 3] for i, T in sorted(run["poses"].items()) if run["normal"].get(i, True)])


# ------------------------------------------------------------------------------------------------------------------------------ the solid of a SAM 3D mesh
@dataclass
class MeshSolid:
    F: np.ndarray                   # soft occupancy 0.5 (filled + 18-connected erosion), padded like fill_voxels' matrix
    c0: np.ndarray                  # local coordinates of the centre of array index (0, 0, 0)
    pitch: float
    vol_local_m3: float             # sum(F) pitch^3 == s3d_common.voxel_volume(vox, mat)
    centroid: np.ndarray            # F-weighted centroid, local coordinates


def solid_from_fill(vox, mat) -> MeshSolid:
    er = ndimage.binary_erosion(mat, ndimage.generate_binary_structure(3, 2))
    Fm = (0.5 * (mat.astype(np.float32) + er.astype(np.float32))).astype(np.float32)
    T = np.asarray(vox.transform, float)
    pitch = float(np.asarray(vox.pitch).ravel()[0])
    if not np.allclose(T[:3, :3], np.eye(3) * pitch, atol=1e-9 * max(pitch, 1e-12) + 1e-12):
        raise ValueError("fill_voxels returned a rotated voxel grid")
    c0 = T[:3, :3] @ np.full(3, -float(PAD)) + T[:3, 3]
    w = Fm.astype(np.float64)
    idx = np.argwhere(w > 0)
    cen = c0 + (idx * w[w > 0][:, None]).sum(0) / w.sum() * pitch
    return MeshSolid(Fm, c0, pitch, float(w.sum()) * pitch ** 3, cen)


class SolidCache:
    """The filled solid of every SAM 3D mesh (the midterm's `fill_voxels`, 8 s per mesh), cached in memory and on disk by the content of the mesh (md5 of vertices and faces, as the volume cache of the earlier track)."""

    def __init__(self, cache_dir: Path | None):
        self.dir = Path(cache_dir) if cache_dir else None
        self.mem: dict[str, MeshSolid] = {}
        if self.dir:
            self.dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key(V, Fc) -> str:
        return hashlib.md5(np.ascontiguousarray(V, np.float64).tobytes() + np.ascontiguousarray(Fc, np.int64).tobytes()).hexdigest()

    def load_key(self, k: str) -> MeshSolid:
        """The cached solid of the mesh with content key `k` (memory, else disk); KeyError when it is in neither."""
        if k in self.mem:
            return self.mem[k]
        p = self.dir / f"{k}.npz" if self.dir else None
        if p is None or not p.exists():
            raise KeyError(f"no cached solid for mesh {k}")
        z = np.load(p)
        ms = MeshSolid(z["F2"].astype(np.float32) / 2.0, z["c0"], float(z["pitch"]), float(z["vol"]), z["centroid"])
        self.mem[k] = ms
        return ms

    def solid(self, V, Fc) -> MeshSolid:
        import trimesh
        k = self.key(V, Fc)
        try:
            return self.load_key(k)
        except KeyError:
            pass
        except Exception:                                                                        # noqa: BLE001  a torn file: recompute
            pass
        p = self.dir / f"{k}.npz" if self.dir else None
        m = trimesh.Trimesh(np.asarray(V, float), Fc, process=True)
        m.merge_vertices()
        m.remove_unreferenced_vertices()
        ms = solid_from_fill(*SC.fill_voxels(m))
        if p is not None:
            tmp = self.dir / f".{k}.{os.getpid()}.tmp.npz"
            np.savez_compressed(tmp, F2=np.rint(ms.F * 2).astype(np.uint8), c0=ms.c0, pitch=ms.pitch, vol=ms.vol_local_m3, centroid=ms.centroid)
            os.replace(tmp, p)
        self.mem[k] = ms
        return ms


class solid_cache:
    """While active, `Sam.local_vol` (hence `baseline_row`'s volumes) comes from the solid cache (`vol_local_m3`, the same number as `s3d_common.local_volume`'s: the mean of the filled and eroded counts)."""

    def __init__(self, cache: SolidCache):
        self.cache = cache

    def __enter__(self):
        import trimesh
        self.orig = SC.local_volume
        cache = self.cache

        def local_volume(V, Fc):
            ms = cache.solid(V, Fc)
            m = trimesh.Trimesh(np.asarray(V, float), Fc, process=True)
            m.merge_vertices()
            m.remove_unreferenced_vertices()
            return ms.vol_local_m3, ("watertight" if m.is_watertight else "not-watertight") + "+voxfill", m
        SC.local_volume = local_volume
        return self

    def __exit__(self, *exc):
        SC.local_volume = self.orig
        return False


# ------------------------------------------------------------------------------------------------------------------------------ the midterm's placement of a mesh
@dataclass
class Placed:
    frame: str
    ms: MeshSolid
    mesh: object                    # cleaned trimesh in the local frame
    conv: str
    ext_scale_rel: float
    A_e0: np.ndarray                # local -> run frame: the midterm's placement (SAM 3D pose, extent scale about the sample mean): x = A x_l + b
    b_e0: np.ndarray
    A_e0i: np.ndarray               # E0 followed by s3d_icp.icp onto P (rigid, scale fixed): S_hid's placement
    b_e0i: np.ndarray
    resid_mm: float
    icp_ok: bool = True             # False: the vendored ICP failed (thin items: no mesh sample more than 6 mm above the plane); E0i is then E0 and `resid_mm` is NaN


def midterm_placement(f, item, cache: SolidCache, with_icp: bool = True) -> Placed | None:
    """E0 and E0i of one view as affine maps local -> run frame, with the arithmetic of `s3deasy_fit.hid_view` (6000 surface samples with seed 0, conv and ext scale of `baseline_row`, extent scale about the mean of the
    placed samples, `icp(Qx, None, P, n, d)`).  None when the view has no mesh."""
    import trimesh
    row = baseline_row(f, item, "pm")
    if row is None or not all(np.isfinite(row[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
        return None
    s = f.sam("pm")
    conv, ext = row["conv"], float(row["ext_scale_rel"])
    Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
    o = f.sam_to_world(np.zeros((1, 3)), s, conv)[0]
    A = (f.sam_to_world(np.eye(3), s, conv) - o).T
    c = A @ Qs.mean(0) + o
    A0, b0 = ext * A, ext * (o - c) + c
    A1, b1, resid, ok = A0, b0, float("nan"), True
    if with_icp:
        try:
            _, Ri, ti, r = icp(Qs @ A0.T + b0, None, item.P, item.n, item.d)
            A1, b1, resid = Ri @ A0, Ri @ b0 + ti, float(r * 1e3)
        except Exception:                                                                        # noqa: BLE001  the vendored ICP fails on thin items (IndexError of an empty above-table set), as in S_hid of the earlier track
            ok = False
    return Placed(f.id, cache.solid(s.verts.astype(float), s.faces), s.mesh, conv, ext, A0, b0, A1, b1, resid, ok)


# ------------------------------------------------------------------------------------------------------------------------------ the truth (ORACLE code paths only)
@dataclass
class TrueShape:
    scene: str
    gt_id: int
    volume_ml: float                # gt.json
    occ: np.ndarray                 # bool grid of surfbias_truth.build_solid (volume calibrated to volume_ml)
    lo: np.ndarray                  # true-frame corner of voxel (0, 0, 0)
    pitch: float
    cal: dict
    pts: np.ndarray                 # the true surface samples gt/points.npz of the item, true frame

    def grid_ml(self) -> float:
        return float(self.occ.sum()) * self.pitch ** 3 * 1e6

    def solid(self):
        """The true solid as a `s3dfit_ceil.Solid` in the TRUE frame (binary, nearest-voxel lookup: the budget's `inside`)."""
        from eval.s3dfit_ceil import Solid
        return Solid(self.occ.astype(np.float32), self.lo + 0.5 * self.pitch, self.pitch, order=0)

    def solid_in_run(self, R: np.ndarray, t: np.ndarray):
        """The same solid in the frame of a run: x_run = R^T (x_true - t)."""
        return self.solid().placed(np.asarray(R, float).T, -np.asarray(R, float).T @ np.asarray(t, float))

    def voxel_points(self, n: int, seed: int = 0) -> np.ndarray:
        idx = np.argwhere(self.occ)
        if len(idx) > n:
            idx = idx[np.random.default_rng(seed).choice(len(idx), n, replace=False)]
        return self.lo + (idx + 0.5) * self.pitch

    def surface(self, n: int, seed: int = 0) -> np.ndarray:
        if len(self.pts) <= n:
            return self.pts
        return self.pts[np.random.default_rng(seed).choice(len(self.pts), n, replace=False)]

    def align_target(self) -> dict:
        return {"pts_search": self.voxel_points(N_SEARCH, 0), "pts_final": self.voxel_points(N_FINAL, 1), "v_true_m3": self.grid_ml() * 1e-6,
                "surf_icp": self.surface(N_SURF_ICP, 2), "surf_chamfer": self.surface(N_SURF_CH, 3)}


def true_shape(scan_dir: Path, pitch: float | None = None) -> TrueShape:
    """ORACLE: the true solid of a scene (one item): `surfbias_truth.build_solid` of its samples in `gt/points.npz`, thresholded to the volume of `gt.json`; opens those two files and nothing else of the truth set."""
    from eval import surfbias_truth as T
    ti = O.true_item(scan_dir)
    z = np.load(Path(scan_dir) / "gt/points.npz")
    pts = z["xyz"][z["label"] == ti["id"]].astype(float)
    kw = {} if pitch is None else {"pitch": pitch}
    occ, lo, cal, _ = T.build_solid(pts, ti["volume_ml"], **kw)
    return TrueShape(Path(scan_dir).name, ti["id"], ti["volume_ml"], occ, np.asarray(lo, float), float(kw.get("pitch", T.PITCH)), cal, pts)


def registration(scan_dir: Path, rung: str, cloud_xyz: np.ndarray, n: np.ndarray, d: float) -> tuple[np.ndarray, np.ndarray, dict]:
    """(R, t, info) with x_true = R x_run + t: rung B = the rigid trimmed ICP of the run's fused cloud onto the true samples (`eval.dishfit_gt.register`, as O_ext and the budget); P / NP = the identity."""
    if rung != "B":
        return np.eye(3), np.zeros(3), {"frame": "ground-truth poses (identity)"}
    from eval import dishfit_gt as G

    pn, pd = np.asarray(n, float), float(d)

    class _P:
        normal, d = pn, pd

        def height(self, P):
            return np.asarray(P) @ self.normal + self.d
    R, t, resid = G.register(np.asarray(cloud_xyz, float), _P(), Path(scan_dir))
    return R, t, {"frame": "registered", "register_resid_mm": float(resid), "register_rot_deg": float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))), "register_shift_mm": float(1e3 * np.linalg.norm(t))}


def run_cloud(run_dir: str) -> np.ndarray:
    return np.load(Path(run_dir) / "cloud.npz")["xyz"]
