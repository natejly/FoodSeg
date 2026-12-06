"""s3f_core: geometry, wiring and guards of stage 2a of track MAIN/s3dfit (docs/S3D_FIT.md 0.13).  Pure functions on arrays plus the small amount of glue that the Q6, V_sil and fit runners share.  Nothing here edits an earlier
module; the loaders of `eval.s3dfit_data`, the compositions of `eval.s3dfit_ceil` and the hull x height map of `eval.s3deasy_fusion` are imported and called.

    mirror_root / localise / read_cells      every cluster input is read below ONE root (`--root`, `S3F_ROOT`, default /home/nate/data/foodseg_main/mirror): `$S/<p>` is `<root>/<p>` (the cells file keeps its cluster paths)
    NoTruth, scope                           the guards: no truth entry point on a SAM x FIT path (a second wall next to `eval.s3deasy_leak`), the right file guard for a scope
    capture_grid, build_scan                 the carve capture (column lattice with a per-column floor) -> the library's regular boolean grid of C; the Scan of a cell
    FGrid, f_occupancy, v_sil                the hull x height-map occupancy F of a cell recomputed (exactly the body of `s3deasy_fusion.hull_x_heightmap`, returning the voxels) and V_sil of a placed shape
    render_silhouette, best_shift, ...       Q6: the silhouette of the true solid in a frame, the shift that maximises its overlap with an item mask, the boundary distance, the common 3-D offset
    true_mesh, draw_perturbation, perturb    TRUE x FIT: the true solid as a watertight mesh, the three seeded perturbed starts
    scale_kappa, aggregate_*                 the horizontal scale / vertical stretch of a placement, the aggregates MED and SIL and the read-out views
    run_units                                the local runner: workers, nice, resume, one progress line per finished unit
Units: metres, mL, pixels of 960 x 720.  Frames: "run" = the frame of a stock run, "true" = the ARKit frame of gt/points.npz (x_true = R x_run + t).
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import math
import multiprocessing as mp
import os
import time
import traceback
from pathlib import Path

import numpy as np
import scipy.fft as sfft
from scipy import ndimage as ndi
from scipy.spatial.transform import Rotation

from eval import s3deasy_fit as F
from eval import s3deasy_fusion as FU
from eval import s3deasy_leak as GL
from eval import s3deasy_oext as O
from eval import s3dfit_data as D
from eval import s3dfit_leak as OL
from eval.splat_c_fit import survivor_cells

S_CLUSTER = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
DEFAULT_ROOT = "/home/nate/data/foodseg_main/mirror"
FORBIDDEN = range(996000, 998000)
W, H = FU.W, FU.H
SHIFT_WINDOW = 40                    # Q6: integer shifts in [-40, 40]^2 px of 960
BORDER_PX = 2                        # Q6: a frame whose mask or silhouette has a pixel within 2 px of the border is left out of the summaries
MIN_FRAMES = 6                       # Q6: summarised frames needed by a cell
SEED = 20261206
MIN_VIEWS = 3
LeakError = GL.LeakError


# ------------------------------------------------------------------------------------------------------------------------------ the root of the mirror
def mirror_root(root=None) -> Path:
    return Path(root or os.environ.get("S3F_ROOT") or DEFAULT_ROOT)


def localise(path, root) -> Path:
    """`$S/<p>` -> `<root>/<p>`; any other path is returned unchanged."""
    p = str(path)
    if p.startswith(S_CLUSTER):
        return Path(root) / p[len(S_CLUSTER):].lstrip("/")
    return Path(p)


def read_cells(cells_tsv, root) -> list[dict]:
    cells = D.read_cells(Path(cells_tsv))
    for c in cells:
        c["scan_dir"] = str(localise(c["scan_dir"], root))
    return cells


def truth_dir(c: dict, root) -> Path:
    """The scan folder whose `gt/points.npz` and `gt.json` are the truth of the cell's scene: at T0 the ip scan of the scene for both sensors (as stage 1a: the first cell of a group), else the cell's own."""
    if c["capture"] == "T0":
        return Path(root) / "mf3d" / "gen" / "scans" / c["scene"]
    return Path(c["scan_dir"])


def scene_number(scene: str) -> int:
    d = "".join(ch for ch in scene if ch.isdigit())
    return int(d) if d else 0


def check_dev(c: dict) -> None:
    n = scene_number(c["scene"])
    if n in FORBIDDEN:
        raise PermissionError(f"scene {c['scene']} belongs to the sealed block s996000-s997999")
    if c["split"] != "DEV":
        raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a DEV cell ({c['split']}): this track never runs a TEST cell")


# ------------------------------------------------------------------------------------------------------------------------------ guards
class NoTruth:
    """While active, every entry point that reads the truth raises LeakError: the SAM x FIT path may not call them (the file guard of `eval.s3deasy_leak` is the first wall, this the second: a truth value cannot enter
    through a function either).  The runners and `eval.s3dfit_*` call these functions through their module (`D.true_shape`), so the replacement is seen."""

    TARGETS = (("eval.s3dfit_data", "true_shape"), ("eval.s3dfit_data", "registration"), ("eval.s3deasy_oext", "true_item"), ("eval.surfbias_truth", "build_solid"))

    def __enter__(self):
        import importlib
        self._saved = []
        for mod, name in self.TARGETS:
            m = importlib.import_module(mod)
            self._saved.append((m, name, getattr(m, name)))

            def boom(*a, _n=f"{mod}.{name}", **k):
                raise LeakError(f"truth entry point {_n} called on a path that must not use the truth")
            setattr(m, name, boom)
        return self

    def __exit__(self, *exc):
        for m, name, fn in self._saved:
            setattr(m, name, fn)
        return False


def scope(masks: str, label: str = ""):
    """The file guard of a scope: 'oracle' = `eval.s3dfit_leak.LeakGuard` (gt/points.npz and gt.json only of the truth set), 'gt' / 'sam' = `eval.s3deasy_leak.LeakGuard` (the S-arm rules)."""
    return OL.LeakGuard(label) if masks == "oracle" else GL.LeakGuard(masks, label)


# ------------------------------------------------------------------------------------------------------------------------------ files
def _jd(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def write_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, default=_jd))
    os.replace(tmp, path)


def jload(p) -> dict:
    return json.loads(Path(p).read_text())


# ------------------------------------------------------------------------------------------------------------------------------ the local runner
def _init_worker(nice: int) -> None:
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[v] = "1"
    try:
        os.nice(nice)
    except OSError:
        pass


def _selftest_unit(pl) -> str:
    """A unit of work for the tests of `run_units` (a module-level function, so that worker processes can import it)."""
    if pl == "boom":
        raise RuntimeError("boom")
    if pl == "leak":
        raise LeakError("planted")
    return f"ok {pl}"


def take_shard(items: list, spec: str | None) -> list:
    """`--shard i/n`: the items i, i + n, i + 2n, ... of a list in its fixed order (an array of cluster tasks takes one shard per task, as `s3dfit_ceil_run --shard`); None or 0/1 = all of them."""
    if not spec:
        return list(items)
    i, n = (int(x) for x in str(spec).split("/"))
    if not (n >= 1 and 0 <= i < n):
        raise ValueError(f"shard {spec!r}: need 0 <= i < n")
    return list(items)[i::n]


def run_units(units: list, work, workers: int, log_path: Path, nice: int = 10) -> tuple[int, int]:
    """Run `work(payload) -> str` (a module-level function) over `units` = [(name, payload)] in `workers` processes under `nice`; one line per finished unit is appended to `log_path`.  A unit that raises is logged
    and counted (the batch goes on); a LeakError stops the batch.  Returns (done, failed).  workers <= 1 runs in this process."""
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    done = failed = 0
    t0 = time.time()
    with open(log_path, "a") as log:
        def note(msg: str) -> None:
            log.write(f"{time.strftime('%F %T')} {msg}\n")
            log.flush()
        note(f"START {len(units)} units, workers {workers}, nice {nice}")
        if workers <= 1:
            for name, pl in units:
                try:
                    note(f"done {name}: {work(pl)}")
                    done += 1
                except LeakError:
                    note(f"LEAK {name}")
                    raise
                except Exception:                                                                            # noqa: BLE001
                    failed += 1
                    note(f"FAIL {name}: {traceback.format_exc()[-400:]!r}")
        else:
            ex = cf.ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn"), initializer=_init_worker, initargs=(nice,))
            try:
                futs = {ex.submit(work, pl): name for name, pl in units}
                for fut in cf.as_completed(futs):
                    name = futs[fut]
                    try:
                        note(f"done {name}: {fut.result()} [{done + failed + 1}/{len(units)}]")
                        done += 1
                    except LeakError:
                        note(f"LEAK {name}")
                        ex.shutdown(cancel_futures=True)
                        raise
                    except Exception as e:                                                                   # noqa: BLE001
                        if "LeakError" in type(e).__name__ or "leak guard" in str(e):
                            note(f"LEAK {name}: {e}")
                            ex.shutdown(cancel_futures=True)
                            raise LeakError(str(e)) from e
                        failed += 1
                        note(f"FAIL {name}: {repr(e)[:400]}")
            finally:
                ex.shutdown(wait=True, cancel_futures=True)
        note(f"END done {done} failed {failed} in {time.time() - t0:.0f}s")
    return done, failed


# ------------------------------------------------------------------------------------------------------------------------------ C: the carve capture on the library's regular grid
def capture_grid(cap: dict, div: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """The survivors of a carve capture as a regular boolean grid (the library's `Scan.C`, `Scan.C_affine`): axes cap u, v, n, isotropic voxels of pitch vox / div whose in-plane lattice is nested in the capture's.
    The div^3 sub-voxels of every candidate voxel take its survivor flag; a sub-voxel sits on the layer nearest to the capture voxel's height (the column's floor + (k + 1/2) vox) +- vox / (2 div).  Voxels that are not
    candidates are True (unknown: never penalised), so 'seen empty' = candidate and carved out.  The grid spans the candidate columns and layers plus one capture voxel on each side.  Returns (C, 4 x 4 affine: the world
    position of the centre of voxel (i, j, k))."""
    X, S = survivor_cells(cap)
    cand = np.asarray(cap["cand"], bool)
    vox = float(cap["vox"])
    p = vox / div
    u, v, n = (np.asarray(cap[k], float) for k in ("u", "v", "n"))
    d = float(cap["d"])
    if max(abs(u @ v), abs(u @ n), abs(v @ n)) > 1e-4:
        raise ValueError("the axes of the capture are not orthogonal")
    u = u / np.linalg.norm(u)                                      # Gram-Schmidt: the library's Scan wants an exactly orthogonal, isotropic affine (the capture's axes may be stored with float32 rounding)
    v = v - (v @ u) * u
    v = v / np.linalg.norm(v)
    n = n - (n @ u) * u - (n @ v) * v
    n = n / np.linalg.norm(n)
    col, lay = np.nonzero(cand)
    ii, jj = np.asarray(cap["ii"]).astype(int)[col], np.asarray(cap["jj"]).astype(int)[col]
    Xc, Sc = X[col, lay], np.asarray(S)[col, lay]
    h = Xc @ n + d
    i0, j0 = int(ii.min()) - 1, int(jj.min()) - 1
    uv0 = np.asarray(cap["uv0"], float)
    H0 = float(h.min()) - vox
    ni, nj = div * (int(ii.max()) - i0 + 2), div * (int(jj.max()) - j0 + 2)
    nk = int(math.ceil((float(h.max()) + vox - H0) / p)) + 1
    Cg = np.ones((ni, nj, nk), bool)
    for si in range(div):
        for sj in range(div):
            for sk in range(div):
                K = np.rint((h + ((sk + 0.5) / div - 0.5) * vox - H0) / p - 0.5).astype(int)
                Cg[(ii - i0) * div + si, (jj - j0) * div + sj, K] = Sc
    M = np.eye(4)
    M[:3, :3] = p * np.stack([u, v, n], 1)
    M[:3, 3] = (uv0[0] + i0 * vox + 0.5 * p) * u + (uv0[1] + j0 * vox + 0.5 * p) * v + (H0 + 0.5 * p - d) * n
    return Cg, M


def carve_sigma(run_dir) -> float | None:
    """The carve's own noise estimate of a run (m): `support.carve.sigma_mm` of its run.json, None when absent (the library then takes its floor).  Only that field is kept (the file's `gt_match` is not)."""
    j = json.loads((Path(run_dir) / "run.json").read_text())
    s = ((j.get("support") or {}).get("carve") or {}).get("sigma_mm")
    return None if s is None else float(s) / 1000.0


# ------------------------------------------------------------------------------------------------------------------------------ frames of a cell
def cell_views(run: dict, masks: str, scan_dir, iid: int) -> tuple[list, list[int]]:
    """The valid frames of a cell as `s3deasy_fit.hull_views` takes them: [(T_cw, K for 960 x 720, item mask)], frame indices."""
    cams = F.scan_cameras(Path(scan_dir))
    sil = F.item_masks(masks, Path(scan_dir), run["dir"], iid, sorted(run["poses"]))
    return F.hull_views(run, sil, cams)


def lib_silhouette(FIT, views: list):
    """The library's `Silhouette` of the valid frames: intrinsics in the library's convention (pixel centres at integer coordinates: cx - 0.5, cy - 0.5, as `s3deasy_fusion.project`), camera-to-world poses, every frame
    kept for the silhouette agreement (S_sil uses all valid frames, at most 24)."""
    Ks = []
    for _, K, _ in views:
        K2 = np.array(K, float)
        K2[0, 2] -= 0.5
        K2[1, 2] -= 0.5
        Ks.append(K2)
    return FIT.make_silhouette([v[2] for v in views], Ks, [np.asarray(v[0], float) for v in views], iou_frames=24)


def build_scan(FIT, cell: D.Cell, masks: str, scan_dir, with_sil: bool = True):
    """The `Scan` a fit gets from a cell (docs/S3D_FIT.md 0.13 (a)); no truth.  Returns (scan, diagnostics)."""
    carve = cell.carve
    if carve is None or carve["cap"] is None:
        raise ValueError("no carve capture for the item")
    Cg, aff = capture_grid(carve["cap"])
    sigma = carve_sigma(carve["dir"])
    views, used = cell_views(cell.run1, masks, scan_dir, cell.iid) if with_sil else ([], [])
    sil = lib_silhouette(FIT, views) if len(views) >= 2 else None
    scan = FIT.Scan(cell.item.P, cell.item.n, cell.item.d, Cg, aff, sigma=sigma, sil=sil)
    return scan, {"n_P": int(len(cell.item.P)), "sigma_mm": None if sigma is None else sigma * 1e3, "grid_shape": [int(s) for s in Cg.shape], "n_C_voxels": int(Cg.sum()), "frames": used}


def same_frame(cell: D.Cell) -> dict:
    """run1 and the carve run share one frame: the poses of every common frame, the lift and label arrays and the item plane are equal."""
    c = cell.carve
    if c is None or Path(c["dir"]).resolve() == Path(cell.dirs["run1"]).resolve():
        return {"same": True, "carve_is_run1": True}
    r1, r2 = cell.run1, c["run"]
    common = sorted(set(r1["poses"]) & set(r2["poses"]))
    pose = max((float(np.abs(np.asarray(r1["poses"][i]) - np.asarray(r2["poses"][i])).max()) for i in common), default=0.0)
    lift = bool(r1["xyz"].shape == r2["xyz"].shape and np.array_equal(r1["xyz"], r2["xyz"]) and np.array_equal(r1["lab"], r2["lab"]))
    plane = bool(np.allclose(cell.item.n, c["item"].n, atol=0, rtol=0) and cell.item.d == c["item"].d)
    return {"same": bool(pose == 0.0 and lift and plane and set(r1["poses"]) == set(r2["poses"])), "carve_is_run1": False, "pose_maxdiff": pose, "lift_equal": lift, "plane_equal": plane}


# ------------------------------------------------------------------------------------------------------------------------------ F and V_sil
class FGrid:
    """A boolean occupancy on a regular grid with its voxel-to-world affine (the world position of the CENTRE of voxel (i, j, k)); isotropic voxels of pitch `p`."""

    def __init__(self, occ: np.ndarray, affine: np.ndarray, p: float):
        self.occ, self.affine, self.p = np.asarray(occ, bool), np.asarray(affine, float), float(p)
        self._c = None

    @property
    def vox_ml(self) -> float:
        return self.p ** 3 * 1e6

    def volume_ml(self) -> float:
        return float(self.occ.sum()) * self.vox_ml

    def centres(self) -> np.ndarray:
        if self._c is None:
            self._c = np.argwhere(self.occ) @ self.affine[:3, :3].T + self.affine[:3, 3]
        return self._c

    def whole(self) -> "FGrid":
        return FGrid(np.ones_like(self.occ), self.affine, self.p)

    def empty(self) -> "FGrid":
        return FGrid(np.zeros_like(self.occ), self.affine, self.p)


def f_affine(grid) -> np.ndarray:
    """The voxel-to-world affine of an `s3deasy_fusion.Grid`: the centre of voxel idx is at uvh = o + (idx + 1/2) p, world = u . u2 + v . v2 + (h - d) n."""
    M = np.eye(4)
    M[:3, :3] = grid.p * np.stack([grid.u2, grid.v2, grid.n], 1)
    M[:3, 3] = grid.u2 * (grid.o[0] + 0.5 * grid.p) + grid.v2 * (grid.o[1] + 0.5 * grid.p) + grid.n * (grid.o[2] + 0.5 * grid.p - grid.d)
    return M


def f_occupancy(run: dict, item, masks: str, scan_dir, iid: int) -> tuple[FGrid | None, dict]:
    """F of a cell: the body of `s3deasy_fusion.hull_x_heightmap` (constants unchanged) returning the voxels: the largest connected component of the f10 hull AND the extrusion of the LiDAR height map.  None with
    the reason when the cell has no `f` (fewer than 50 item points or fewer than 2 valid frames), as `s3deasy_fit.fit_cell`."""
    if len(item.P) < 50:
        return None, {"why": "fewer than 50 item points"}
    views, used = cell_views(run, masks, scan_dir, iid)
    if len(views) < 2:
        return None, {"why": "fewer than 2 valid frames", "frames": used}
    grid = FU.Grid(item)
    viol, seen = FU.carve_counts(grid, views)
    hull = FU.largest_cc(FU.hull_occ(grid, viol, seen))
    ext = FU.extrude_occ(grid, item)
    fg = FGrid(hull & ext, f_affine(grid), grid.p)
    return fg, {"frames": used, "grid_shape": [int(s) for s in grid.shape], "hull_ml": grid.vol_ml(hull), "extrusion_ml": grid.vol_ml(ext), "f_ml": fg.volume_ml()}


def v_sil(shape, fg: FGrid) -> float:
    """V_sil of a placed shape (`s3dfit_ceil.Solid` / AllSpace / Empty): the volume of the shape intersected with F = (voxel volume) x the sum of occ_M over the voxel centres of F."""
    c = fg.centres()
    return float(np.asarray(shape.occ(c), float).sum()) * fg.vox_ml if len(c) else 0.0


# ------------------------------------------------------------------------------------------------------------------------------ Q6: silhouettes, shifts, boundary distances
def render_silhouette(X: np.ndarray, T: np.ndarray, K: np.ndarray, shape: tuple = (H, W)) -> np.ndarray:
    """The silhouette (bool) of a solid given by points X (surface voxel centres, run frame) in the frame with camera-to-world pose T and intrinsics K (960 x 720; pixel centres at integers via `project`): the nearest
    pixel of every projected point, one binary closing with a 3 x 3 element, holes filled."""
    u, v, z = FU.project(np.asarray(X, float), np.asarray(T, float), np.asarray(K, float))
    with np.errstate(invalid="ignore"):
        ok = (z > FU.MIN_Z) & np.isfinite(u) & np.isfinite(v)
        ui, vi = np.rint(np.where(ok, u, -1)).astype(int), np.rint(np.where(ok, v, -1)).astype(int)
    ok &= (ui >= 0) & (ui < shape[1]) & (vi >= 0) & (vi < shape[0])
    img = np.zeros(shape, bool)
    img[vi[ok], ui[ok]] = True
    img = ndi.binary_closing(img, structure=np.ones((3, 3), bool))
    return ndi.binary_fill_holes(img)


def surface_voxel_points(occ: np.ndarray, lo: np.ndarray, pitch: float) -> np.ndarray:
    """Centres (true frame) of the occupied voxels that have an empty 6-neighbour."""
    surf = occ & ~ndi.binary_erosion(occ)
    return np.asarray(lo, float) + (np.argwhere(surf) + 0.5) * float(pitch)


def shift_image(A: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """A moved by (dx, dy) pixels (out[y + dy, x + dx] = A[y, x]), zero fill."""
    out = np.zeros_like(A)
    Hh, Ww = A.shape
    ys, yd = (slice(0, Hh - dy), slice(dy, Hh)) if dy >= 0 else (slice(-dy, Hh), slice(0, Hh + dy))
    xs, xd = (slice(0, Ww - dx), slice(dx, Ww)) if dx >= 0 else (slice(-dx, Ww), slice(0, Ww + dx))
    if ys.stop - ys.start > 0 and xs.stop - xs.start > 0:
        out[yd, xd] = A[ys, xs]
    return out


def best_shift(A: np.ndarray, B: np.ndarray, window: int = SHIFT_WINDOW) -> dict:
    """The shift (dx, dy) in px that, applied to the bool image A, maximises its overlap with the bool image B (= the IoU: a shift keeps the areas), over integer shifts in [-window, window]^2 by FFT
    cross-correlation; ties go to the smaller |shift|.  The sub-pixel value is the vertex of a parabola through the three IoU values around the best on each axis.  `at_limit` = the best integer shift lies within 1 px
    of the window.  Returns dx, dy (sub-pixel), dx_int, dy_int, iou0 (no shift), iou1 (the best integer shift), at_limit."""
    A, B = np.asarray(A, bool), np.asarray(B, bool)
    sa, sb = int(A.sum()), int(B.sum())
    if sa == 0 or sb == 0:
        return {"dx": np.nan, "dy": np.nan, "dx_int": 0, "dy_int": 0, "iou0": np.nan, "iou1": np.nan, "at_limit": False}
    shp = (sfft.next_fast_len(A.shape[0] + window), sfft.next_fast_len(A.shape[1] + window))
    cc = sfft.irfft2(sfft.rfft2(B.astype(float), shp) * np.conj(sfft.rfft2(A.astype(float), shp)), shp)          # cc[dy, dx] = sum_y A(y) B(y + d): the overlap of A moved by d with B
    lags = np.arange(-window, window + 1)
    ov = np.rint(cc[np.ix_(lags % shp[0], lags % shp[1])])
    iou = ov / (sa + sb - ov)
    mx = iou.max()
    cand = np.argwhere(iou >= mx - 1e-12)
    dyy, dxx = cand[:, 0] - window, cand[:, 1] - window
    k = int(np.argmin(dyy ** 2 + dxx ** 2 + 1e-6 * (dyy * 1000 + dxx)))
    iy, ix = int(cand[k, 0]), int(cand[k, 1])

    def vertex(fm, f0, fp):
        den = fm - 2 * f0 + fp
        return 0.0 if den >= 0 else float(np.clip(0.5 * (fm - fp) / den, -1.0, 1.0))
    sx = vertex(iou[iy, ix - 1], iou[iy, ix], iou[iy, ix + 1]) if 0 < ix < 2 * window else 0.0
    sy = vertex(iou[iy - 1, ix], iou[iy, ix], iou[iy + 1, ix]) if 0 < iy < 2 * window else 0.0
    return {"dx": float(ix - window + sx), "dy": float(iy - window + sy), "dx_int": int(ix - window), "dy_int": int(iy - window), "iou0": float(iou[window, window]), "iou1": float(mx),
            "at_limit": bool(max(abs(ix - window), abs(iy - window)) >= window - 1)}


def boundary(m: np.ndarray) -> np.ndarray:
    return m & ~ndi.binary_erosion(m)


def mean_boundary_distance(A: np.ndarray, B: np.ndarray) -> float:
    """Px: the mean over the boundary pixels of A of the distance to the boundary of B and the mean over the boundary pixels of B of the distance to the boundary of A, averaged (boundary pixel = in the set with a
    4-neighbour outside it; Euclidean distance transform)."""
    bA, bB = boundary(np.asarray(A, bool)), boundary(np.asarray(B, bool))
    if not bA.any() or not bB.any():
        return float("nan")
    dA, dB = ndi.distance_transform_edt(~bA), ndi.distance_transform_edt(~bB)
    return float(0.5 * (dB[bA].mean() + dA[bB].mean()))


def touches_border(m: np.ndarray, px: int = BORDER_PX) -> bool:
    return bool(m[:px].any() or m[-px:].any() or m[:, :px].any() or m[:, -px:].any())


def frame_measures(sil: np.ndarray, mask: np.ndarray) -> dict:
    """Q6 for one frame: the shift that moves the true silhouette onto the item mask and what remains."""
    s = best_shift(sil, mask)
    out = {**s, "mag": float(math.hypot(s["dx"], s["dy"])) if np.isfinite(s["dx"]) else float("nan"), "border": bool(touches_border(mask) or touches_border(sil)),
           "area_mask": int(mask.sum()), "area_sil": int(sil.sum())}
    out["bd0"] = mean_boundary_distance(sil, mask)
    out["bd1"] = mean_boundary_distance(shift_image(sil, s["dx_int"], s["dy_int"]), mask) if np.isfinite(s["dx"]) else float("nan")
    return out


def common_translation(shifts: np.ndarray, poses: list, Ks: list, X0: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Q6b: the common 3-D translation tau (run frame, m) of the shape that best explains the per-frame image shifts (n, 2) of its centroid X0 through the first-order pinhole model (camera-to-world poses, K for 960 x 720):
    d(u, v) = [[fx / z, 0, -fx x / z^2], [0, fy / z, -fy y / z^2]] R_c^T tau.  Returns (tau, per-frame residual |shift - model| in px)."""
    J, y = [], []
    for T, K, s in zip(poses, Ks, shifts):
        T, K = np.asarray(T, float), np.asarray(K, float)
        Rc = T[:3, :3]
        Xc = Rc.T @ (np.asarray(X0, float) - T[:3, 3])
        z = Xc[2]
        P = np.array([[K[0, 0] / z, 0.0, -K[0, 0] * Xc[0] / z ** 2], [0.0, K[1, 1] / z, -K[1, 1] * Xc[1] / z ** 2]])
        J.append(P @ Rc.T)
        y.append(np.asarray(s, float))
    J, y = np.vstack(J), np.concatenate(y)
    tau = np.linalg.lstsq(J, y, rcond=None)[0]
    r = (y - J @ tau).reshape(-1, 2)
    return tau, np.hypot(r[:, 0], r[:, 1])


# ------------------------------------------------------------------------------------------------------------------------------ TRUE x FIT: the true shape as a mesh and the perturbed starts
def true_mesh(true: D.TrueShape, smooth: float = 0.7) -> tuple[np.ndarray, np.ndarray, dict]:
    """The true solid as a watertight mesh in the TRUE frame: marching cubes (level 0.5) of the Gaussian-smoothed (sigma 0.7 voxel) occupancy, rescaled uniformly about its volume centroid so that its volume equals the true
    volume of gt.json.  Returns (verts, faces, info with the rescale factor)."""
    import trimesh
    from skimage import measure
    pad = 3
    vol = ndi.gaussian_filter(np.pad(true.occ.astype(float), pad), smooth)
    v, f, _, _ = measure.marching_cubes(vol, 0.5, spacing=(true.pitch,) * 3)
    V = np.asarray(true.lo, float) + 0.5 * true.pitch + (v - pad * true.pitch)
    m = trimesh.Trimesh(V, f, process=False)
    if m.volume < 0:
        m.invert()
    vm = float(m.volume)
    cen = m.center_mass
    k = (true.volume_ml * 1e-6 / vm) ** (1.0 / 3.0)
    Vs = cen + k * (np.asarray(m.vertices) - cen)
    return Vs, np.asarray(m.faces), {"mesh_volume_ml": vm * 1e6, "rescale": float(k), "watertight": bool(m.is_watertight)}


def draw_perturbation(scene: str, seed: int) -> dict:
    """A perturbed start of TRUE x FIT (A2 item 6): scale log-uniform in [0.8, 1.25], a rotation about a uniformly random axis by an angle uniform in [0, 30] degrees, a shift of uniformly random direction and length
    uniform in [0, 2] cm; `default_rng([20261206, scene number, seed])`."""
    rng = np.random.default_rng([SEED, scene_number(scene), int(seed)])
    s = float(np.exp(rng.uniform(np.log(0.8), np.log(1.25))))
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    ang = float(np.radians(rng.uniform(0.0, 30.0)))
    dr = rng.normal(size=3)
    dr /= np.linalg.norm(dr)
    return {"scale": s, "axis": ax, "angle": ang, "shift": dr * float(rng.uniform(0.0, 0.02))}


def perturb(A: np.ndarray, t: np.ndarray, centre: np.ndarray, pert: dict) -> tuple[np.ndarray, np.ndarray]:
    """The placement x -> A x + t changed about `centre` (a point in the target frame) by `pert`: scale, rotation, then the shift."""
    Q = Rotation.from_rotvec(np.asarray(pert["axis"], float) * pert["angle"]).as_matrix()
    A, t, c = np.asarray(A, float), np.asarray(t, float), np.asarray(centre, float)
    return pert["scale"] * Q @ A, c + pert["scale"] * Q @ (t - c) + np.asarray(pert["shift"], float)


# ------------------------------------------------------------------------------------------------------------------------------ placements and aggregates
def scale_kappa(A: np.ndarray, n: np.ndarray) -> tuple[float, float]:
    """The horizontal scale s_h and the vertical stretch kappa of a placement A = (I + (kappa - 1) n n^T) s_h R (n = the plane normal in A's target frame): s_h^2 = (tr(A A^T) - n^T A A^T n) / 2,
    kappa^2 = n^T A A^T n / s_h^2.  A similarity gives kappa = 1."""
    A, n = np.asarray(A, float), np.asarray(n, float) / np.linalg.norm(n)
    AA = A @ A.T
    nAn = float(n @ AA @ n)
    s2 = (float(np.trace(AA)) - nAn) / 2.0
    return float(math.sqrt(s2)), float(math.sqrt(nAn / s2))


def frame_key(fid) -> int:
    return int(str(fid))


def aggregate_med(values) -> float:
    v = np.asarray(values, float)
    return float(np.median(v)) if len(v) else float("nan")


def aggregate_sil(values, ssil, ids) -> float:
    """SIL: the median over the better half of the views by S_sil: n views, k = ceil(n / 2) (12 -> 6, 11 -> 6, 9 -> 5), sorted by S_sil descending with ties to the lower frame id, the median (numpy) of the k values."""
    v, s = np.asarray(values, float), np.asarray(ssil, float)
    n = len(v)
    if n == 0:
        return float("nan")
    order = sorted(range(n), key=lambda i: (-(s[i] if np.isfinite(s[i]) else -np.inf), frame_key(ids[i])))
    return float(np.median(v[order[: int(math.ceil(n / 2))]]))


def best_view(values, key, ids, highest: bool = True) -> tuple[float, str]:
    """The value and frame id of the view with the highest (or lowest) `key`, ties to the lower frame id."""
    k = np.asarray(key, float)
    order = sorted(range(len(k)), key=lambda i: ((-k[i] if highest else k[i]) if np.isfinite(k[i]) else np.inf, frame_key(ids[i])))
    i = order[0]
    return float(np.asarray(values, float)[i]), str(ids[i])


# ------------------------------------------------------------------------------------------------------------------------------ where a cell's files are, the item id, the registration
def stock_root(c: dict, root) -> Path:
    """The stock captures of a cell's capture: T0 = the earlier track's, T6 = this track's stage-1a runs."""
    return Path(root) / ("s3deasy" if c["capture"] == "T0" else "s3dfit") / "stock"


def item_id_of(c: dict, root, tdir: Path | None = None) -> int:
    """The item id of a cell: the one id of the group's view files at T0 (the true item with GT masks, the scored SAM instance with the chain's); at T6 (no views) the true item of the scene (oracle scope only)."""
    if c["capture"] == "T0":
        ids = D.view_item_ids(Path(root) / "s3deasy" / "views", c["masks"], c["scene"])
        if len(ids) != 1:
            raise ValueError(f"{c['masks']} {c['scene']}: item ids {ids} (expected exactly one)")
        return ids[0]
    return int(O.true_item(tdir or truth_dir(c, root))["id"])



class LayeredCache(D.SolidCache):
    """The solid cache of a run on a READ-ONLY mirror: reads the local directory `dir` and then `ro_dir` (the mirror's solid cache), writes only to `dir` (a solid that is in neither is computed once and stored locally)."""

    def __init__(self, cache_dir, ro_dir=None):
        super().__init__(cache_dir)
        self.ro = Path(ro_dir) if ro_dir else None

    def load_key(self, k: str):
        try:
            return super().load_key(k)
        except KeyError:
            if self.ro is not None and (self.ro / f"{k}.npz").exists():
                z = np.load(self.ro / f"{k}.npz")
                ms = D.MeshSolid(z["F2"].astype(np.float32) / 2.0, z["c0"], float(z["pitch"]), float(z["vol"]), z["centroid"])
                self.mem[k] = ms
                return ms
            raise

_REG: dict = {}


def registered(tdir, rung: str, run_dir, n, d):
    """`s3dfit_data.registration` of a run, once per (truth folder, rung, run directory) in this process (ORACLE: call inside an oracle scope)."""
    k = (str(tdir), rung, str(run_dir))
    if k not in _REG:
        _REG[k] = D.registration(Path(tdir), rung, D.run_cloud(run_dir), n, d)
    return _REG[k]
