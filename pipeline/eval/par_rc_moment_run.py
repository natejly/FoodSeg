"""par_rc_moment_run: stage 3b2 of track PAR/recon (docs/RECON_MOMENT.md, notes A3.1 to A3.5): the PER-CELL RUN of the ladder statistics and the fusion variants on the development scenes.

It composes the loaders (`par_rc_moment_io`: MAIN's own functions on the local read-only copy) and the pure core (`par_rc_moment`).  It defines no statistic of its own: every number is a function of the
core or of MAIN; this file feeds them, once per mesh whatever does not depend on the cell, and writes ONE JSON file per cell.

    python par_rc_moment_run.py run  --out DIR [--scenes a,b] [--skip-scenes a,b] [--masks gt,sam] [--no-claim]       (one process; the work queue is shared through claim files)
    python par_rc_moment_run.py done --out DIR                                                                         (writes DIR/_DONE when every cell of the stage has its file)

Work unit = (scene, mask source): gt units first (all scenes), then the chain's (sam) units.  A unit loads the 12 SAM 3D meshes of its mask source ONCE (`shared`), computes ONCE per mesh in its own frame the
200 000 area-weighted samples with their face normals (seed 0) and the convex hull (memoised for the core's `level`), then handles the cells of the unit: gt: sensors ip and v3b at rung B, then rung NP;
sam: ip and v3b at rung B.  The two NP cells (ip, v3b) are compared by a fingerprint of their inputs (item points, plane, cameras, the per-view rows and placed vertices): equal, then the second is a copy of the
first with its own keys, identity block and receipts (`receipts.same_as`); different, then both are computed.  Rung P is not used.  Output: DIR/cells/<celltag>/<scene>.json, errors DIR/_errors/, claims
DIR/_claims/ (a claim whose process is dead is taken over), marker DIR/_DONE.

READINGS (what the declaration leaves to the data stage).
 W1  Placement.  A SAM 3D mesh is placed by MAIN's `place_mesh`, an AFFINE map of the mesh's own frame (scale s0 = ext_scale_rel x pose_scale, rotation from SAM 3D's quaternion, translation).  The driver fits that
     map to the local and the placed vertices by least squares (asserted: residual < 1e-9 m, det > 0, |det|^(1/3) = s0 within 1e-6 relative: MAIN's rotation comes from a float32 quaternion, so it is a rotation times
     s0 only to about 4e-8; a similarity fit was refused by the first smoke at 1e-9), samples the pool in the LOCAL frame once, and places samples (B x + t) and normals (B^-T n, unit) with it.  The per-view
     statistics equal the core's `view_stats` on the placed mesh (tested on a made-up mesh and checked on real views in the smoke); the pool of a placed mesh differs from a fresh draw on it only by floating-point
     ties of the area CDF.  V(M) uses s0 as MAIN's `extent_matched` does (W6), not the fitted scale.
 W2  Levelling.  The resting facet is chosen by the core's `level(local vertices, faces, down_local = R^T (-n))` on the mesh's own frame (R = the orthogonal factor of the placement; the hull is the same for every
     cell and memoised); the rotation in the run's frame turns the facet's normal there (B^-T n_local, unit) onto -n, and the angle removed is measured there: what the core's `level` gives on the placed mesh when it
     picks the same facet (checked on real views).  Rule "largest" is the primary; rule "nearest" is computed for pair a only (a labelled sensitivity) and reuses the largest's statistics when it picks the same
     facet.  A view whose levelling has no resting facet is levelled by the identity, so its "largest" statistics are those of "raw" (`reused`).
 W3  Seat.  Samples are seated by the core's `seat_translation` of the (levelled) vertices onto the mean plan position of ALL item points P (MAIN's `Grid.item_xy`) with the lowest vertex on the item plane.
 W4  Cameras.  The run's frames and poses (camera-to-world), the sensor's depth size and `K_depth` of each frame.  `K_depth` has MAIN's convention (principal point shifted by -0.5: pixel = floor(u + 0.5)); the
     core's z-buffer reads pixel i as [i, i + 1), so cx and cy are raised by 0.5 (PIXEL_SHIFT).  Frames are grouped by identical K (normally one group); all frames of `poses.npz` are used.
 W5  Visibility.  The core's `visible_mask` at its defaults (tau 8 mm, 4 times refined buffer, 3 x 3 splat); for a MESH pool with the facing test (`normals=`, note A3.5 point 2), for the true shape's pool
     (bare samples) without.
 W6  Volume.  V(M) = `Sam.local_vol` x s0^3 (m^3), asserted equal to MAIN's per-view `extent_matched` (x 1e-6) and to the committed per-view value within 1e-9 relative.
 W7  Fusion (D7).  PF0 = MAIN's S_fuse as `fuse_sdf` and `Grid.vol_ml` give it (asserted against `results/par_recon/r3/g1_identity.csv`, 1e-6 mL); PF1 = the same fused set with V1; PF_med, PF_maj by the core's
     `fuse` on the stack of signed distances.  At rung B only (a cost decision of the planner, made before any number): PF_lev|a and PF_lev|b (views levelled by "largest", scaled in plan and height by the
     core's `plan_height_scales` from the scan's envelope and the levelled mesh's density-matched envelope of pair a, respectively b, seated by MAIN's `voxelise_mesh`, mean rule `fuse_sdf`, V1) and the column
     envelope (`column_envelope`) of every fused set.
 W8  Truth.  Only `oracle_block` calls the loaders' `oracle_true_samples` (inside `OpenLog.oracle()`), after every other block; its result enters only the `oracle_true` block; no true volume is ever read;
     `rho` is not written for the true shape (the volume is a dummy 1.0 there).  The audit hook records every file opened below the mirror, the worktree's results and data, and the miss cache.

JSON SCHEMA (units: metres, m^2, m^3, mL where the key says so, degrees; `stats` of a pair = {rho, V_env, A, h99, L, W, n_cells, n_empty, m, n_pool, n_vis, n_draws}: means over the draws).
 schema "par_rc_moment_run/1"
 cell         celltag, scene, sensor, rung, masks, iid, n_P, n_views_files, n_views_usable, view_ids, unusable {id: reason}, n_frames, n_frames_normal, depth_size, K_depth0, plane_n, d_item, item_xy
 scan         n_P; for the item points P (scan side of the pairs): bmax_2 (pairs a, b), max_2 (c), mean_2 (d), bmax_1.5, bmax_3 = {A, V_env, h99, L, W, n_cells, n_empty}
 views        {view id: {frame, n_verts, n_faces, conv, pose_scale, ext_scale_rel, s0, local_vol_m3, vol_m3, extent_matched_ml, fit {residual_m, det_scale},
                 raw|largest|nearest: {angle_deg, level {levelled, rule, centre, n_hull_tri, n_facets, n_candidates, n_resting, facet_area_frac, reason, facet_normal_run}, vis_share, stats {a,b,c,d}, sens {1.5, 3}, reused}}}
              (nearest: stats {a} only, no sens; a view that is not usable: {error})
 oracle_true  n_true_samples, members, gt_id, vis_share, plane_n, plane_d_item, dz, n_frames, stats {a,b,c,d}, sens {1.5, 3}  (no rho, no true volume)
 fusion       p_m, grid_shape, n_occ, PF0 {ml, count}, PF1 / PF_med / PF_maj {count, v1_ml, column (B only)}, PF_lev {a, b} (B only: n_views, n_skipped, s_xy, s_z, count, v1_ml, column), checks, why
 identity     S_raw_ml, S_ext_ml, S_fuse_ml, n_raw, n_ext, n_fuse, committed_ml, diff_ml, tol_ml, ok
 receipts     code {blobs, dirty, commit_files}, versions, files [{path, bytes, opened, oracle, outside_oracle, write}], leak, checks, readings, fingerprint, same_as, cache {hits, misses}, memo
 clock        seconds {load, scan, views, fusion, oracle, total}, started, finished, maxrss_gb, pid, host_load, commit_head   (the only key that differs between two runs)
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import contextlib
import copy
import csv
import gc
import hashlib
import importlib.util
import json
import math
import resource
import subprocess
import sys
import time
import traceback
import weakref
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]


def _sibling(name: str):
    """A module of this directory: the one already imported (pytest: `eval.<name>`), else loaded by path under its bare name (a script must not import the package `eval` before MAIN's tree is on the path)."""
    for key in (f"eval.{name}", name):
        if key in sys.modules:
            return sys.modules[key]
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


IO = _sibling("par_rc_moment_io")
M = _sibling("par_rc_moment")

SCHEMA = "par_rc_moment_run/1"
PAIRS = tuple(M.PAIRS)
SENS_C = {"1.5": 0.0015, "3": 0.003}                                                    # pair a at these cell sides (the sensitivity lines of the declaration)
SCAN_KEYS = {"bmax_2": ("a", 0.002), "max_2": ("c", 0.002), "mean_2": ("d", 0.002), "bmax_1.5": ("a", 0.0015), "bmax_3": ("a", 0.003)}
PIXEL_SHIFT = 0.5                                                                       # W4
TRUTH_PARTS = ("/gt.json", "/gt/")
TRACKED_ROOTS = (str(IO.MIRROR), str(WT / "results"), str(WT / "data"), str(IO.MISS_CACHE))
IDENTITY_CSV = WT / "results/par_recon/r3/g1_identity.csv"
TOL_ML = 1e-6
REL_TOL = 1e-9
SCALE_TOL = 1e-6                                                                        # |det B|^(1/3) of the placement against ext_scale_rel x pose_scale (MAIN's rotation comes from a float32 quaternion: 4e-8 seen)
CODE_FILES = ("par_rc_moment.py", "par_rc_moment_io.py", "par_rc_moment_run.py")
READINGS = {
    "W1": "pool sampled once per mesh in its own frame (seed 0, 200000), placed by the similarity fitted to MAIN's place_mesh",
    "W2": "level() on the mesh's own frame with down = R^T(-n), hull memoised per mesh; rule nearest for pair a only",
    "W3": "samples seated by the core's seat_translation on the mean plan position of all item points",
    "W4": "run's frames and poses (camera-to-world), depth size and K_depth with cx, cy raised by 0.5 (MAIN's pixel centre convention to the core's pixel corner convention)",
    "W5": "visible_mask defaults (tau 8 mm); facing test with the face normals for a mesh pool, none for the true pool",
    "W6": "V(M) = local_vol x s0^3, asserted against extent_matched",
    "W7": "PF_lev and column envelopes at rung B only",
    "W8": "truth only in oracle_block, after every other block",
}


# ------------------------------------------------------------------------------------------------------------------------------ small things
def _plain(o):
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"not serialisable: {type(o).__name__}")


def dumps(obj) -> str:
    """Canonical JSON: sorted keys, numpy scalars as plain numbers, NaN as NaN."""
    return json.dumps(obj, sort_keys=True, default=_plain)


def write_json(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(dumps(obj) + "\n")
    os.replace(tmp, path)


def _num(x):
    return float(x) if isinstance(x, (int, float, np.floating, np.integer)) and not isinstance(x, bool) else x


def iso(t: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(t))


def blob_sha(path) -> str:
    """The git blob id of a file (what `git rev-parse HEAD:<path>` prints when the file is committed unchanged)."""
    b = Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def _git(*args) -> tuple[int, str]:
    r = subprocess.run(["git", *args], cwd=str(WT), capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout.strip()


def code_receipt() -> dict:
    out = {"blobs": {}, "dirty": [], "commit_files": None, "commit_head": None}
    try:
        rel = [str((HERE / nm).relative_to(WT)) for nm in CODE_FILES]
        for nm, r in zip(CODE_FILES, rel):
            out["blobs"][nm] = blob_sha(HERE / nm)
            rc, sha = _git("rev-parse", f"HEAD:{r}")
            if rc != 0 or sha != out["blobs"][nm]:
                out["dirty"].append(nm)
        out["commit_files"] = _git("log", "-1", "--format=%H", "--", *rel)[1] or None
        out["commit_head"] = _git("rev-parse", "HEAD")[1] or None
    except Exception as e:                                                               # noqa: BLE001
        out["git_error"] = repr(e)[:200]
    return out


def versions() -> dict:
    import scipy
    out = {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__}
    try:
        import trimesh
        out["trimesh"] = trimesh.__version__
    except Exception:                                                                    # noqa: BLE001
        out["trimesh"] = None
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the audit log of opened files (leak receipt)
class OpenLog:
    """`sys.addaudithook` record of every file opened below the tracked roots, with the oracle flag of the context it was opened in (W8)."""

    def __init__(self, roots=TRACKED_ROOTS, truth_parts=TRUTH_PARTS):
        self.roots = tuple(roots)
        self.truth_parts = tuple(truth_parts)
        self.events: list = []                                                           # [path, mode, in_oracle]
        self.depth = 0
        self.installed = False

    def install(self) -> None:
        if not self.installed:
            sys.addaudithook(self._hook)                                                 # a hook cannot be removed: it stays for the life of the process
            self.installed = True

    def _hook(self, event, args) -> None:
        if event != "open" or not args:
            return
        p = args[0]
        if not isinstance(p, (str, bytes, os.PathLike)):
            return
        s = os.fsdecode(p)
        if s.startswith(self.roots):
            self.events.append([s, str(args[1]) if len(args) > 1 and args[1] is not None else "", self.depth > 0])

    @contextlib.contextmanager
    def oracle(self):
        self.depth += 1
        try:
            yield
        finally:
            self.depth -= 1

    def files(self, k0: int, extra=(), mirror=IO.MIRROR) -> list:
        seen: dict = {}
        for p, mode, orc in self.events[k0:]:
            e = seen.setdefault(p, {"opened": True, "oracle": False, "outside_oracle": False, "write": False})
            e["oracle"] = e["oracle"] or bool(orc)
            e["outside_oracle"] = e["outside_oracle"] or not orc
            e["write"] = e["write"] or any(ch in mode for ch in "wax+")
        for p in extra:
            seen.setdefault(str(p), {"opened": False, "oracle": False, "outside_oracle": False, "write": False})
        out = []
        for p in sorted(seen):
            try:
                size = os.stat(p).st_size
            except OSError:
                size = None
            q = p
            for root, tag in ((str(mirror), "mirror:"), (str(WT), "worktree:")):
                if p.startswith(root + "/"):
                    q = tag + p[len(root) + 1:]
                    break
            out.append({"path": q, "bytes": size, "truth_path": any(t in p for t in self.truth_parts), **seen[p]})
        return out

    def leak(self, files: list) -> dict:
        bad = sorted(f["path"] for f in files if f["outside_oracle"] and f["truth_path"])
        return {"truth_parts": list(self.truth_parts), "oracle_files": sorted(f["path"] for f in files if f["oracle"]), "truth_outside_oracle": bad, "ok": not bad}


@contextlib.contextmanager
def hull_memo():
    """While active, the core's convex hull of a vertex array is computed once per array OBJECT: the mesh's own frame is one object for every cell and both levelling rules (a cache hit needs the same object)."""
    orig = getattr(M, "_hull", None)
    stats = {"active": orig is not None, "calls": 0, "hits": 0}
    if orig is None:
        yield stats
        return
    cache: dict = {}

    def memo(V):
        stats["calls"] += 1
        hit = cache.get(id(V))
        if hit is not None and hit[0]() is V:
            stats["hits"] += 1
            return hit[1]
        res = orig(V)
        cache[id(V)] = (weakref.ref(V), res)
        return res

    M._hull = memo
    try:
        yield stats
    finally:
        M._hull = orig
        cache.clear()


# ------------------------------------------------------------------------------------------------------------------------------ geometry
class Place:
    """MAIN's `place_mesh` as the AFFINE map of the mesh's own frame onto the run's frame (W1): placed = B x + t, fitted by least squares on the vertices (exact to rounding: MAIN's map is affine).  B is
    a rotation times the scale s0 only to about 1e-7 (MAIN builds the rotation from a float32 quaternion): `s` = |det B|^(1/3), `R` = the orthogonal factor of B, `det` > 0 for a proper placement."""

    def __init__(self, V_local, V_placed):
        X = np.asarray(V_local, float)
        Y = np.asarray(V_placed, float)
        mx, my = X.mean(0), Y.mean(0)
        Xc, Yc = X - mx, Y - my
        self.B = np.linalg.solve(Xc.T @ Xc, Xc.T @ Yc).T
        self.t = my - self.B @ mx
        self.res = float(np.abs(X @ self.B.T + self.t - Y).max())
        U, _, Vt = np.linalg.svd(self.B)
        self.R = U @ Vt
        self.det = float(np.linalg.det(self.B))
        self.s = abs(self.det) ** (1.0 / 3.0)
        self.Binv = np.linalg.inv(self.B)

    def points(self, X):
        return np.asarray(X, float) @ self.B.T + self.t

    def normals(self, N):
        """Unit normals of the placed surface: n_placed is proportional to B^-T n (exact for an affine map)."""
        out = np.asarray(N, float) @ self.Binv
        return out / np.linalg.norm(out, axis=1, keepdims=True)


def camera_groups(cams, shift: float = PIXEL_SHIFT) -> list:
    """[(T_cw stack, K, size)] of a capture, frames grouped by identical K; K_depth with the principal point raised by `shift` (W4)."""
    groups: dict = {}
    size = tuple(int(x) for x in cams.size)
    for i in range(len(cams.index)):
        K = np.array(cams.K_depth[i], dtype=float)
        K[0, 2] += shift
        K[1, 2] += shift
        key = tuple(round(float(x), 9) for x in (K[0, 0], K[1, 1], K[0, 2], K[1, 2]))
        groups.setdefault(key, (K, []))[1].append(np.asarray(cams.T_cw[i], float))
    return [(np.stack(Ts), K, size) for K, Ts in groups.values()]


def visibility(P, groups, normals=None) -> np.ndarray:
    """W5: the samples visible in at least one frame; with `normals` (a mesh pool) the facing test of note A3.5 point 2 as well."""
    vis = np.zeros(len(P), dtype=bool)
    for Ts, K, size in groups:
        vis |= M.visible_mask(P, Ts, K, size, normals=normals) if normals is not None else M.visible_mask(P, Ts, K, size)
    return vis


def fdict(f, rho: bool = True) -> dict:
    d = {"rho": f.rho, "V_env": f.V_env, "A": f.A, "h99": f.h99, "L": f.L, "W": f.W, "n_cells": f.n_cells, "n_empty": f.n_empty,
         "m": int(f.m), "n_pool": int(f.n_pool), "n_vis": int(f.n_vis), "n_draws": int(f.n_draws)}
    if not rho:
        d.pop("rho")
    return d


class MeshCache:
    """What does not depend on the cell, once per mesh (W1): the cleaned mesh in its own frame, 200 000 area-weighted samples with their face normals (seed 0).  The hull is memoised by `hull_memo`."""

    def __init__(self, v):
        self.sam = v.sam                                                                 # keeps the Sam alive: the cache is keyed by its id
        self.V = np.asarray(v.verts, dtype=np.float64)
        self.F = np.asarray(v.faces, dtype=np.int64)
        t = time.perf_counter()
        self.P, self.N = M.sample_surface(self.V, self.F, M.N_SAMPLES, 0)
        self.seconds = time.perf_counter() - t


# ------------------------------------------------------------------------------------------------------------------------------ blocks
def scan_block(P, n, d) -> dict:
    """The envelope statistics of the item points under every scan-side statistic at 2 mm and under bmax at 1.5 and 3 mm."""
    out = {"n_P": int(len(P))}
    for key, (pair, c) in SCAN_KEYS.items():
        out[key] = dict(M.scan_envelope(P, n, d, pair, c)._asdict())
    return out


def clean_info(info: dict, f_p) -> dict:
    out = dict(info)
    out.pop("facet_normal", None)                                                        # the facet normal in the mesh's own frame; the run's frame one is `facet_normal_run`
    out["facet_normal_run"] = None if f_p is None else [float(x) for x in f_p]
    return out


def view_block(mc: MeshCache, v, n, d, item_xy, n_P: int, groups: list) -> tuple[dict, dict]:
    """The mesh-side statistics of one view (W1 to W6).  Returns (the JSON block, internals for the fusion block)."""
    row = v.row
    place = Place(mc.V, v.placed[0])
    s_exp = float(row["ext_scale_rel"]) * float(row["pose_scale"])                       # s0 as MAIN's `extent_matched` has it: (ext_scale_rel x scale)^3 x local volume
    if not place.res < 1e-9:
        raise AssertionError(f"view {v.id}: the placed mesh is not an affine image of the local vertices (residual {place.res:.3e} m)")
    if not place.det > 0.0:
        raise AssertionError(f"view {v.id}: the placement is a reflection (det {place.det!r})")
    if abs(place.s - s_exp) > SCALE_TOL * s_exp:
        raise AssertionError(f"view {v.id}: the placement's scale {place.s!r} differs from ext_scale_rel x pose_scale {s_exp!r} by more than {SCALE_TOL}")
    vol = float(v.sam.local_vol) * s_exp ** 3
    em = float(row["extent_matched"])
    rel = abs(vol * 1e6 - em) / em
    if not rel <= REL_TOL:
        raise AssertionError(f"view {v.id}: V(M) = local_vol x s0^3 differs from extent_matched by {rel:.3e} relative")
    rel_c = 0.0
    if v.committed and v.committed.get("extent_matched") is not None:
        rel_c = abs(vol * 1e6 - float(v.committed["extent_matched"])) / float(v.committed["extent_matched"])
        if not rel_c <= REL_TOL:
            raise AssertionError(f"view {v.id}: V(M) differs from the committed per-view extent_matched by {rel_c:.3e} relative")
    Vp = np.asarray(v.placed[0], float)                                                  # MAIN's placed vertices (the raw tag's mesh, and the base of the levelled ones)
    Pp, Np = place.points(mc.P), place.normals(mc.N)                                     # the pool placed once: raw, in the run's frame
    down = -np.asarray(n, float)
    down_local = place.R.T @ down                                                        # the facet is chosen on the mesh's own frame (orthogonal part of the placement)
    cache: dict = {}

    def levelled(rule):
        """W2: the facet by the core's `level` on the mesh's own frame (hull memoised); the rotation in the run's frame from the facet's normal there, n_placed ~ B^-T n_local, onto `down`: the rotation the
        core's `level` gives on the placed mesh (same facet), and the angle removed in the run's frame."""
        Rl, ang_l, info = M.level(mc.V, mc.F, down_local, rule=rule)
        if not info["levelled"]:
            return np.eye(3), 0.0, info, None
        f_p = np.asarray(info["facet_normal"], float) @ place.Binv
        f_p = f_p / np.linalg.norm(f_p)
        return M.rotation_between(f_p, down), math.degrees(math.acos(min(1.0, float(f_p @ down)))), info, f_p

    def compute(Rp, pairs, sens):
        Vw = Vp @ Rp.T
        seat = M.seat_translation(Vw, n, d, item_xy)
        Pw = Pp @ Rp.T + seat
        Nw = Np @ Rp.T
        vis = visibility(Pw, groups, Nw)
        res = {p: M.fullness(Pw, vol, n, p, vis=vis, n_P=n_P) for p in pairs}
        sres = {k: M.fullness(Pw, vol, n, "a", vis=vis, c=c, n_P=n_P) for k, c in SENS_C.items()} if sens else {}
        return {"res": res, "sens": sres, "share": float(vis.mean())}

    def tagged(tag, Rp, ang, info, f_p, pairs, sens):
        key = np.ascontiguousarray(Rp).tobytes()
        reused = None
        if key in cache and all(p in cache[key]["res"] for p in pairs) and (not sens or cache[key]["sens"]):
            reused, got = cache[key]["tag"], cache[key]
        else:
            got = compute(Rp, pairs, sens)
            got["tag"] = tag
            cache[key] = got
        blk = {"angle_deg": float(ang), "vis_share": got["share"], "stats": {p: fdict(got["res"][p]) for p in pairs}, "sens": {k: fdict(f) for k, f in got["sens"].items()} if sens else {}, "reused": reused}
        if info is not None:
            blk["level"] = clean_info(info, f_p)
        return blk, got

    raw, got_raw = tagged("raw", np.eye(3), 0.0, None, None, PAIRS, True)
    Rp, ang, info, f_p = levelled("largest")
    largest, got_lg = tagged("largest", Rp, ang, info, f_p, PAIRS, True)
    R2, ang2, info2, f2 = levelled("nearest")
    nearest, _ = tagged("nearest", R2, ang2, info2, f2, ("a",), False)
    blk = {"frame": int(v.frame), "n_verts": int(len(mc.V)), "n_faces": int(len(mc.F)), "conv": row["conv"], "pose_scale": float(row["pose_scale"]), "ext_scale_rel": float(row["ext_scale_rel"]),
           "s0": s_exp, "local_vol_m3": float(v.sam.local_vol), "vol_m3": vol, "extent_matched_ml": em, "fit": {"residual_m": float(place.res), "det_scale": float(place.s)},
           "raw": raw, "largest": largest, "nearest": nearest}
    internals = {"place": place, "mc": mc, "Rp_largest": Rp, "largest": got_lg["res"], "raw": got_raw["res"], "rel_vol": rel, "rel_committed": rel_c, "scale_rel_diff": abs(place.s - s_exp) / s_exp}
    return blk, internals


def oracle_block(env, cell: dict, n_P: int, true_cache: dict) -> dict:
    """W8: the statistics of the TRUE shape (the pool of `gt/points.npz` in the true frame, the true poses) at this cell's scan density.  The only place where truth is opened; no volume, no rho."""
    key = (cell["scene"], cell["sensor"])
    if key not in true_cache:
        with env.log.oracle():
            o = env.io.oracle_true_samples(env.main, cell, env.mirror)
        groups = camera_groups(o["cameras"])
        true_cache[key] = (o, groups, visibility(o["Q"], groups, None))
    o, groups, vis = true_cache[key]
    Q = np.asarray(o["Q"], float)
    up = np.asarray(o["plane_n"], float)
    stats = {p: fdict(M.fullness(Q, 1.0, up, p, vis=vis, n_P=n_P), rho=False) for p in PAIRS}
    sens = {k: fdict(M.fullness(Q, 1.0, up, "a", vis=vis, c=c, n_P=n_P), rho=False) for k, c in SENS_C.items()}
    return {"n_true_samples": int(len(Q)), "members": list(o["members"]), "gt_id": int(o["gt_id"]), "vis_share": float(vis.mean()), "plane_n": up, "plane_d_item": float(o["plane_d_item"]), "dz": float(o["dz"]),
            "n_frames": int(len(o["cameras"].index)), "stats": stats, "sens": sens}


def set_info(occ, p: float, column: bool) -> dict:
    out = {"count": int(occ.sum()), "v1_ml": M.v1_volume(occ, p) * 1e6}
    if column:
        ce = M.column_envelope(occ, p)
        out["column"] = {"V_env_m3": ce.V_env, "A_m2": ce.A, "n_cols": int(ce.n_cols)}
    return out


def fusion_block(env, cd, vd: list, usable: list, internals: dict, scan_envs: dict, rung_b: bool, per: dict) -> tuple[dict, dict]:
    """W7: the occupancy stack of MAIN's fusion and the variants of D7.  Returns (the JSON block, MAIN's arms S_raw, S_ext and S_fuse as `sam_arms` gives them)."""
    fu, fit = env.main.fu, env.main.fit
    n = np.asarray(cd.item.n, float)
    out: dict = {"n_occ": 0}
    if len(cd.item.P) < 50 or not usable:
        out["why"] = "fewer than 50 item points or no usable view"
        return out, fit.sam_arms(per, [], None, None)
    grid = fu.Grid(cd.item)
    p = float(grid.p)
    out.update(p_m=p, grid_shape=[int(s) for s in grid.shape])
    occs, occ_views = [], []
    for v in usable:
        try:
            occ = fu.voxelise_mesh(grid, v.placed[0], v.placed[1])
        except Exception as e:                                                           # noqa: BLE001
            per[v.id]["fuse_error"] = repr(e)[:200]
            continue
        occs.append(occ)
        occ_views.append(v)
        per[v.id]["placed_ml"] = grid.vol_ml(occ)
    out["n_occ"] = len(occs)
    arms = fit.sam_arms(per, [], grid, None)                                             # S_raw and S_ext (medians); S_fuse below by MAIN's own fuse_sdf and Grid.vol_ml
    if len(occs) < 3:
        out["why"] = "fewer than 3 voxelised meshes"
        arms["S_fuse"] = {"volume_ml": None, "n": len(occs)}
        return out, arms
    fused = fu.fuse_sdf(occs)
    arms["S_fuse"] = {"volume_ml": float(grid.vol_ml(fused)), "n": len(occs)}
    out["PF0"] = {"ml": arms["S_fuse"]["volume_ml"], "count": int(fused.sum())}
    sdfs = np.empty((len(occs),) + tuple(occs[0].shape), dtype=np.float64)
    for i, o in enumerate(occs):
        sdfs[i] = fu.sdf(o)
    out["checks"] = {"mean_rule_core_equals_main": bool(np.array_equal(M.fuse(sdfs, "mean"), fused))}
    out["PF1"] = set_info(fused, p, rung_b)
    out["PF_med"] = set_info(M.fuse(sdfs, "median"), p, rung_b)
    out["PF_maj"] = set_info(M.fuse(sdfs, "majority"), p, rung_b)
    del sdfs
    if rung_b:
        out["PF_lev"] = {}
        for pair in ("a", "b"):
            occs_l, sxy, sz, skipped = [], [], [], 0
            for v in occ_views:
                it = internals[v.id]
                try:
                    s_xy, s_z = M.plan_height_scales(scan_envs[pair], it["largest"][pair])
                except Exception:                                                        # noqa: BLE001
                    s_xy = s_z = float("nan")
                if not (np.isfinite(s_xy) and np.isfinite(s_z) and s_xy > 0.0 and s_z > 0.0):
                    skipped += 1
                    continue
                Vs = M.scale_plan_height(np.asarray(v.placed[0], float) @ it["Rp_largest"].T, n, s_xy, s_z)
                occs_l.append(fu.voxelise_mesh(grid, Vs, v.placed[1]))
                sxy.append(float(s_xy))
                sz.append(float(s_z))
            blk = {"n_views": len(occs_l), "n_skipped": skipped, "s_xy": sxy, "s_z": sz}
            if len(occs_l) >= 3:
                blk.update(set_info(fu.fuse_sdf(occs_l), p, True))
            out["PF_lev"][pair] = blk
    return out, arms


def identity_block(env, cell: dict, arms: dict) -> dict:
    """S_raw, S_ext, S_fuse as MAIN's functions give them against the committed rows (the table of the identity gate G1); a difference above 1e-6 mL stops the cell."""
    vals = {k: (arms.get(k) or {}).get("volume_ml") for k in ("S_raw", "S_ext", "S_fuse")}
    rec = {"S_raw_ml": vals["S_raw"], "S_ext_ml": vals["S_ext"], "S_fuse_ml": vals["S_fuse"], "n_raw": (arms.get("S_raw") or {}).get("n"), "n_ext": (arms.get("S_ext") or {}).get("n"),
           "n_fuse": (arms.get("S_fuse") or {}).get("n"), "tol_ml": TOL_ML}
    if env.ident is None:
        rec.update(committed_ml=None, diff_ml=None, ok=None)
        return rec
    com = env.ident[(cell["celltag"], cell["scene"])]
    diff = {k: (None if vals[k] is None else float(vals[k]) - com[k]) for k in vals}
    ok = all(diff[k] is not None and abs(diff[k]) <= TOL_ML for k in vals)
    rec.update(committed_ml={k: com[k] for k in vals}, diff_ml=diff, ok=bool(ok))
    if not ok:
        raise AssertionError(f"identity gate failed for {cell['celltag']} {cell['scene']}: differences {diff}")
    return rec


def read_identity(path) -> dict:
    out = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            out[(r["celltag"], r["scene"])] = {"S_raw": float(r["S_raw_main"]), "S_ext": float(r["S_ext_main"]), "S_fuse": float(r["S_fuse_main"]), "n_P": int(r["n_P"]), "n_local": int(r["n_local"])}
    return out


def fingerprint(cd, vd: list) -> str:
    """A hash of everything a cell's blocks are computed from (item points, plane, cameras, the per-view rows, a sample of the placed vertices): equal fingerprints, equal blocks."""
    h = hashlib.sha256()
    cams = cd.cameras
    for a in (cd.item.P, cd.item.n, np.array([cd.item.d]), cams.T_cw, cams.K_depth, np.array(cams.size, float), np.asarray(cams.normal, float)):
        h.update(np.ascontiguousarray(a, dtype=np.float64).tobytes())
    for v in vd:
        h.update(str(v.id).encode())
        if v.row is not None:
            h.update(repr([(k, v.row[k] if k == "conv" else float(v.row[k])) for k in ("raw", "extent_matched", "ext_scale_rel", "pose_scale", "conv")]).encode())
        if v.placed is not None:
            h.update(np.ascontiguousarray(v.placed[0][::997], dtype=np.float64).tobytes())
    return h.hexdigest()


def find_duplicate(env, cell: dict, fp: str) -> dict | None:
    """The record of another NP cell of the same scene and mask source that is already on disk with this fingerprint (the NP cells of ip and v3b), or None."""
    if cell["rung"] != "NP":
        return None
    for c in env.unit_cells:
        if c["celltag"] == cell["celltag"] or c["rung"] != "NP":
            continue
        p = env.out / "cells" / c["celltag"] / f"{cell['scene']}.json"
        if p.is_file():
            other = json.loads(p.read_text())
            if other.get("receipts", {}).get("fingerprint") == fp:
                return other
    return None


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def process_cell(env, unit, cell: dict) -> dict:
    t_start = time.time()
    k0 = len(env.log.events)
    tm: dict = {}
    t = time.perf_counter()
    cd = env.io.load_cell(env.main, cell, env.mirror)
    fj = env.io.read_fit_json(env.mirror, cell["celltag"], cell["scene"])
    h0, m0 = env.cache_stats["hits"], env.cache_stats["misses"]
    vd = env.io.load_views(env.main, cd, shared=unit.shared, committed=(fj or {}).get("per_view"), placed=True)
    tm["load"] = round(time.perf_counter() - t, 2)
    P = np.asarray(cd.item.P, float)
    n = np.asarray(cd.item.n, float)
    d = float(cd.item.d)
    n_P = int(len(P))
    usable = [v for v in vd if v.row is not None and v.placed is not None]
    usable_ids = {v.id for v in usable}                                                  # (never `v in usable`: a ViewData compares its arrays)
    u2, v2 = M.horizontal_basis(n)
    item_xy = np.array([float((P @ u2).mean()), float((P @ v2).mean())])
    groups = camera_groups(cd.cameras)
    cam = cd.cameras
    cellblock = {"celltag": cell["celltag"], "scene": cell["scene"], "sensor": cell["sensor"], "rung": cell["rung"], "masks": cell["masks"], "iid": int(cd.iid), "n_P": n_P,
                 "n_views_files": len(cd.view_files), "n_views_usable": len(usable), "view_ids": [v.id for v in usable],
                 "unusable": {v.id: (v.error or "no placed mesh") for v in vd if v.id not in usable_ids}, "n_frames": int(len(cam.index)), "n_frames_normal": int(np.asarray(cam.normal).sum()),
                 "depth_size": [int(cam.size[0]), int(cam.size[1])], "K_depth0": [float(x) for x in np.asarray(cam.K_depth[0]).ravel()], "plane_n": n, "d_item": d, "item_xy": item_xy}
    fp = fingerprint(cd, vd)
    other = find_duplicate(env, cell, fp)
    checks = {}
    if other is not None:
        rec = copy.deepcopy(other)
        rec["cell"] = cellblock
        arms = {"S_raw": {"volume_ml": rec["identity"]["S_raw_ml"], "n": rec["identity"]["n_raw"]}, "S_ext": {"volume_ml": rec["identity"]["S_ext_ml"], "n": rec["identity"]["n_ext"]},
                "S_fuse": {"volume_ml": rec["identity"]["S_fuse_ml"], "n": rec["identity"]["n_fuse"]}}
        rec["identity"] = identity_block(env, cell, arms)
        same_as = other["cell"]["celltag"]
        checks = other["receipts"].get("checks", {})
    else:
        same_as = None
        t = time.perf_counter()
        scan = scan_block(P, n, d)
        tm["scan"] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        views, internals = {}, {}
        for v in vd:
            if v.id not in usable_ids:
                views[v.id] = {"error": v.error or "no placed mesh"}
                continue
            key = id(v.sam)
            if key not in unit.meshes:
                unit.meshes[key] = MeshCache(v)
            views[v.id], internals[v.id] = view_block(unit.meshes[key], v, n, d, item_xy, n_P, groups)
        tm["views"] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        per = {v.id: ({k: _num(x) for k, x in v.row.items()} if v.row is not None else {"error": v.error or "no mesh"}) for v in vd}
        scan_envs = {pair: M.scan_envelope(P, n, d, pair) for pair in ("a", "b")}
        fusion, arms = fusion_block(env, cd, vd, usable, internals, scan_envs, cell["rung"] == "B", per)
        tm["fusion"] = round(time.perf_counter() - t, 2)
        checks = {"place_residual_max_m": max([internals[i]["place"].res for i in internals], default=0.0), "vol_vs_extent_matched_max_rel": max([internals[i]["rel_vol"] for i in internals], default=0.0),
                  "vol_vs_committed_max_rel": max([internals[i]["rel_committed"] for i in internals], default=0.0),
                  "placement_scale_vs_s0_max_rel": max([internals[i]["scale_rel_diff"] for i in internals], default=0.0), **{f"fusion_{k}": x for k, x in (fusion.get("checks") or {}).items()}}
        if env.ident is not None and n_P != env.ident[(cell["celltag"], cell["scene"])]["n_P"]:
            raise AssertionError(f"n_P {n_P} differs from the identity table's {env.ident[(cell['celltag'], cell['scene'])]['n_P']}")
        rec = {"cell": cellblock, "scan": scan, "views": views, "fusion": fusion, "identity": identity_block(env, cell, arms)}
        t = time.perf_counter()
        rec["oracle_true"] = oracle_block(env, cell, n_P, unit.true)                      # W8: the last block, truth enters nowhere else
        tm["oracle"] = round(time.perf_counter() - t, 2)
    extra = [Path(f) for f in cd.view_files] + [Path(cd.sam_dir) / f"{Path(f).stem}__pm.npz" for f in cd.view_files]
    files = env.log.files(k0, extra, env.mirror)
    leak = env.log.leak(files)
    if not leak["ok"]:
        raise PermissionError(f"truth files opened outside an oracle function: {leak['truth_outside_oracle']}")
    tm["total"] = round(time.time() - t_start, 2)
    rec["schema"] = SCHEMA
    rec["receipts"] = {"code": {k: env.code[k] for k in ("blobs", "dirty", "commit_files")}, "versions": env.versions, "files": files, "leak": leak, "checks": checks, "readings": READINGS,
                       "fingerprint": fp, "same_as": same_as, "cache": {"hits": env.cache_stats["hits"] - h0, "misses": env.cache_stats["misses"] - m0},
                       "memo": {"hull": env.memo["active"]}, "admissible_pairs": list(M.ADMISSIBLE_PAIRS), "tau_m": float(M.TAU), "pixel_shift": PIXEL_SHIFT}
    rec["clock"] = {"seconds": tm, "started": iso(t_start), "finished": iso(time.time()), "maxrss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576.0, 2), "pid": os.getpid(),
                    "host_load": round(os.getloadavg()[0], 2), "commit_head": env.code.get("commit_head")}
    del cd, vd
    gc.collect()
    return rec


# ------------------------------------------------------------------------------------------------------------------------------ the queue
def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def claim(out: Path, name: str, reclaim_dead: bool = True) -> bool:
    d = Path(out) / "_claims"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if reclaim_dead:
                try:
                    pid = int(p.read_text().split()[0])
                except Exception:                                                        # noqa: BLE001
                    pid = None
                if pid is not None and not pid_alive(pid):
                    p.unlink(missing_ok=True)
                    continue
            return False
        os.write(fd, f"{os.getpid()} {int(time.time())}\n".encode())
        os.close(fd)
        return True
    return False


def cell_path(out, celltag: str, scene: str) -> Path:
    return Path(out) / "cells" / celltag / f"{scene}.json"


def write_done_if_complete(out, expected: list) -> bool:
    n = sum(cell_path(out, t, s).is_file() for t, s in expected)
    if n and n == len(expected):
        Path(out, "_DONE").write_text(f"{n} cells\n")
        return True
    return False


def run_unit(env, scene: str, masks: str, cells: list) -> int:
    """One (scene, mask source): meshes loaded once, cells in the order ip B, v3b B, NP (the NP cells compare their inputs)."""
    unit = SimpleNamespace(shared={}, meshes={}, true={})
    env.unit_cells = cells
    nerr = 0
    for c in sorted(cells, key=lambda x: (x["rung"] == "NP", x["sensor"])):
        path = cell_path(env.out, c["celltag"], scene)
        if path.exists():
            continue
        try:
            rec = process_cell(env, unit, c)
            write_json(path, rec)
            sec = rec["clock"]["seconds"]
            print(f"{time.strftime('%H:%M:%S')} {c['celltag']} {scene} total {sec.get('total')}s load {sec.get('load')} views {sec.get('views')} fusion {sec.get('fusion')} oracle {sec.get('oracle')} "
                  f"rss {rec['clock']['maxrss_gb']} GB same_as {rec['receipts']['same_as']}", flush=True)
        except Exception:                                                                # noqa: BLE001
            nerr += 1
            tb = traceback.format_exc()
            print("FAIL", c["celltag"], scene, tb[-600:], flush=True)
            ep = Path(env.out) / "_errors" / f"{c['celltag']}__{scene}.txt"
            ep.parent.mkdir(parents=True, exist_ok=True)
            ep.write_text(tb[-4000:])
    unit.shared.clear()
    unit.meshes.clear()
    unit.true.clear()
    gc.collect()
    return nerr


def run(a) -> int:
    if not M.ADMISSIBLE_PAIRS:
        print("no admissible operator pair (note A3.5): stop and report to the planner", flush=True)
        return 6
    log = OpenLog()
    log.install()
    main = IO.load_main(a.main_tree)
    cells = IO.select_cells(IO.read_cells(a.cells))
    for c in cells:
        IO.check_cell(c)
    scenes = sorted({c["scene"] for c in cells})
    expected = [(c["celltag"], c["scene"]) for c in cells]
    if a.scenes:
        scenes = [s for s in scenes if s in set(a.scenes.split(","))]
    if a.skip_scenes:
        scenes = [s for s in scenes if s not in set(a.skip_scenes.split(","))]
    out = Path(a.out)
    units = [(s, m) for m in a.masks.split(",") for s in scenes]
    ident = read_identity(a.identity)
    stats: dict = {}
    nerr = 0
    t0 = time.time()
    with hull_memo() as memo, IO.mesh_volume_cache(main, Path(a.mirror) / "s3deasy/meshvol", a.miss_cache, stats):
        env = SimpleNamespace(main=main, io=IO, mirror=Path(a.mirror), log=log, ident=ident, out=out, code=code_receipt(), versions=versions(), cache_stats=stats, memo=memo, unit_cells=[])
        print(f"par_rc_moment_run: {len(units)} units, out {out}, code dirty {env.code['dirty']}, memo {memo}", flush=True)
        for k, (scene, masks) in enumerate(units):
            if a.max_units and k >= a.max_units:
                break
            cs = [c for c in cells if c["scene"] == scene and c["masks"] == masks]
            if all(cell_path(out, c["celltag"], scene).exists() for c in cs):
                continue
            if IO.meminfo_available_gb() < a.min_avail_gb:
                print(f"LOW MEMORY ({IO.meminfo_available_gb():.1f} GB available): stop", flush=True)
                return 5
            if not a.no_claim and not claim(out, f"{scene}__{masks}"):
                continue
            print(f"{time.strftime('%H:%M:%S')} unit {scene} {masks} ({len(cs)} cells)", flush=True)
            nerr += run_unit(env, scene, masks, cs)
    done = write_done_if_complete(out, expected) if not (a.scenes or a.skip_scenes) or a.write_done else False
    print(f"done in {time.time() - t0:.0f} s: {nerr} errors, hull memo {memo}, mesh volume cache {stats.get('hits')} hits {stats.get('misses')} misses, _DONE {done}", flush=True)
    return 1 if nerr else 0


def cmd_done(a) -> int:
    cells = IO.select_cells(IO.read_cells(a.cells))
    ok = write_done_if_complete(a.out, [(c["celltag"], c["scene"]) for c in cells])
    print("_DONE written" if ok else "not complete", flush=True)
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--cells", default=str(IO.CELLS_TSV))
    r.add_argument("--mirror", default=str(IO.MIRROR))
    r.add_argument("--main-tree", default=str(IO.MAIN_TREE))
    r.add_argument("--identity", default=str(IDENTITY_CSV))
    r.add_argument("--miss-cache", default=str(IO.MISS_CACHE))
    r.add_argument("--scenes", default="")
    r.add_argument("--skip-scenes", default="")
    r.add_argument("--masks", default="gt,sam")
    r.add_argument("--no-claim", action="store_true")
    r.add_argument("--write-done", action="store_true", help="write _DONE when the whole stage is complete even when --scenes or --skip-scenes is given")
    r.add_argument("--min-avail-gb", type=float, default=8.0)
    r.add_argument("--max-units", type=int, default=0)
    d = sub.add_parser("done")
    d.add_argument("--out", required=True)
    d.add_argument("--cells", default=str(IO.CELLS_TSV))
    a = ap.parse_args(argv)
    return run(a) if a.cmd == "run" else cmd_done(a)


if __name__ == "__main__":
    sys.exit(main())
