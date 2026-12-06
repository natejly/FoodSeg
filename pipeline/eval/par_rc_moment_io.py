"""par_rc_moment_io: the DATA LOADERS of stage 3 of track PAR/recon (docs/RECON_MOMENT.md) and its identity gate G1 (note A3.2).

It reads MAIN's local read-only copy of the development inputs (`/home/nate/data/foodseg_main/mirror`, DEV scenes only) through MAIN's own code at the pinned commit 505ec6de (a deployed copy of the
archive, imported and never edited): `load_run`, `make_item`, `make_frames`, `Frame.sam`, `baseline_row`, `s3deasy_fusion.Grid / place_mesh / voxelise_mesh / fuse_sdf` and the per-mesh volume cache.  It
computes no arm of stage 3.  The pure core of the stage is `par_rc_moment`; this module does not import it.

    python par_rc_moment_io.py g1      --out DIR [--cells TSV] [--scenes a,b] [--fuse all|none|a,b] [--shard i/n] [--deadline-min M] [--order stride|sorted] [--mesh-facts]
    python par_rc_moment_io.py facts   --out FILE [--scenes a,b]
    python par_rc_moment_io.py collect --out DIR [--out DIR2] --committed CSV --csv FILE --md FILE [--scenes a,b] [--title T]

Importing MAIN's tree.  MAIN's package is called `eval`, like this worktree's.  `load_main()` puts MAIN's tree FIRST on `sys.path`, imports MAIN's `eval` and `foodscan` (and checks that both come from the tree),
then APPENDS this worktree's `pipeline/eval` directory to `eval.__path__`, so that `from eval import par_rc_anatomy` (a module that exists only here) still works and MAIN's own modules win every name clash.
It must be called before anything else imports `eval` (it raises otherwise); the simplest way is to run this module as a script, or to load it by path:
    spec = importlib.util.spec_from_file_location("par_rc_moment_io", WT / "pipeline/eval/par_rc_moment_io.py"); io = importlib.util.module_from_spec(spec)
    sys.modules["par_rc_moment_io"] = io; spec.loader.exec_module(io); main = io.load_main()          # (the module must be in sys.modules before it runs: its dataclasses look themselves up there)
    from eval import par_rc_moment as M        # afterwards, this worktree's own modules and MAIN's both import under the name `eval` (MAIN's first)

Readings (L1 to L9).
L1  Paths.  The cells file names the cluster (`/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/...`); `map_path` maps that prefix to the mirror root and refuses anything that is not below it, and any path that lies in a
    TEST tree.  A cell is read only if it is a DEV cell of capture T0 and its scene is outside the sealed block s996000 to s997999; `select_cells` keeps the 276 cells of the stage (rung B and NP with gt masks, rung B
    with the chain's masks; rung P is not used).
L2  The cell.  `load_cell` = MAIN's `load_run(captures/<celltag>/<scene>/run1)`, the item id of the views of the cell's mask source (exactly one), `make_item(run, iid, scene)` (n, d = d_item, P), the view files
    `<masks>__<scene>__i<iid>__f*.npz` (sorted), and the cameras of the capture the run used.
L3  Cameras.  `poses.npz` of the run gives the frame indices, `T_cw` (OpenCV CAMERA-TO-WORLD, as in MAIN's `Frame.sam_to_world`: `x_w = x_c R^T + t`; rung B: the in-run refined poses; rungs P and NP: the true poses) and
    the tracking flag; the intrinsics and the size of the DEPTH images come from the sensor's own `frames.jsonl` as MAIN's `foodscan.loader.Scan._parse` forms them: `K_depth = diag(depthWidth / imageWidth, depthHeight /
    imageHeight, 1) K`, then the principal point shifted by -0.5 (pixel centres on integer indices); the depth size is (depthWidth, depthHeight).  A pixel is `floor(f x / z + c + 0.5)`.
L4  Views.  `load_views` = MAIN's `make_frames` (the run's pose replaces the view file's own), then per view `baseline_row(f, item, "pm")` (raw, extent_matched, ext_scale_rel, conv, ...), the cleaned mesh of `Sam`
    (`Sam.mesh`, the one MAIN voxelises) and `place_mesh` (vertices seated at the extent-matched scale, faces).  `shared` (a dict) lets the cells of one (scene, mask source) reuse the Sam objects: the meshes are the
    same for every sensor and rung, only the item, the plane and the poses differ.
L5  Committed per-view rows: `fits/<celltag>/<scene>.json` of the mirror, whitelisted keys only (raw, extent_matched, ext_scale_rel, conv, placed_ml, pose_scale, error); the arms of that file are the full-precision
    values of MAIN's rows.  MAIN's committed ROWS are `results/s3deasy/item_rows.csv` at 505ec6de exported by `git show`; `read_committed` keeps the key columns and the volumes of the three arms and drops every other
    column (the truth columns included) as it reads.
L6  Mesh volume cache.  `mesh_volume_cache` wraps MAIN's `_cached_local_volume`: a mesh whose md5 file (`md5(float64 vertices || int64 faces)`) is in the mirror's `meshvol` is a HIT (MAIN's function reads it); any other
    mesh is a MISS, computed by MAIN's function and stored in a scratch directory (never in the mirror, which is read-only).  Hits and misses are counted.
L7  Truth.  Only the functions whose name starts with `oracle_` open `gt.json` or `gt/points.npz` (a test checks the source).  `oracle_true_samples` returns the true samples of the item in the TRUE frame, the true
    camera poses (those of the scene's rung-NP capture of the same sensor, whose frame is the true frame: MAIN's `true_points_in_frame` uses the identity there), their intrinsics and the NP run's item plane.  No
    true volume is returned: for scoring it is the column `true_vol_ml` of MAIN's committed rows (`results/s3deasy/item_rows.csv`), a column this module never reads.
L8  Identity gate.  Per cell, the recomputed S_raw, S_ext (median over the usable views of `raw`, `extent_matched`; MAIN's `sam_arms` on the per-view records exactly as `mesh_pass` builds them) and, with `--fuse`,
    S_fuse (`Grid(item)`, `voxelise_mesh` of every placed mesh, `fuse_sdf`, volume = count x p^3).  The comparison with the committed rows (absolute difference in mL, relative difference) and with the committed
    per-view rows is done by `collect`; the verdict follows note A3.2 (case 1 passed as declared; case 2 checks (a) to (c) here, (d) the redraw of the samples is not implemented because case 1 held; else failed).
L9  Facts for the next worker (`facts`): item points, spacing, the pose convention (item points projected with the run's poses against the sensor's depth image, both conventions), pixel size, meshes.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import hashlib
import json
import sys
import time
import traceback
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

MAIN_COMMIT = "505ec6de7e247c18739272a5e4af80783d57dbc4"
CLUSTER_S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
MIRROR = Path("/home/nate/data/foodseg_main/mirror")
MAIN_TREE = Path("/home/nate/data/foodseg_par/recon/main_code_505ec6de/pipeline")
CELLS_TSV = Path("/home/nate/data/foodseg_par/recon/r2a/cells_stock_T0.tsv")
MISS_CACHE = Path("/home/nate/data/foodseg_par/recon/r3/meshvol_miss")
FORBIDDEN = range(996000, 998000)                       # the sealed block of scenes
FORBIDDEN_PARTS = ("mirror_test_sealed", "/s3deasy/test", "/voldial/sam_dump_tst", "/s3dfit/", "/mf3d/T6", "/mf3d/T2")
RUNGS_OF = {"gt": ("B", "NP"), "sam": ("B",)}           # as MAIN's `t0_cells`
ARMS = ("S_raw", "S_ext", "S_fuse")
COMMITTED_COLS = ("scene", "item_id", "sensor", "masks", "rung", "arm", "volume_ml", "n_meshes", "celltag")   # the only columns of MAIN's committed rows that are ever kept
PER_VIEW_KEYS = ("raw", "extent_matched", "ext_scale_rel", "conv", "placed_ml", "pose_scale", "error", "fuse_error")
TOL_ML = 1e-6                                           # the gate of the declaration
ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])           # foodscan/loader.py:21
MIN_AVAIL_GB = 4.0


# ------------------------------------------------------------------------------------------------------------------------------ MAIN's tree
def load_main(main_tree: Path | str = MAIN_TREE) -> SimpleNamespace:
    """Import MAIN's modules from the pinned tree (see the docstring); returns a namespace with `fit`, `fu`, `sc`, `baseline_row`, `loader`."""
    import importlib
    tree = Path(main_tree).resolve()
    if not (tree / "eval" / "s3deasy_fit.py").is_file():
        raise FileNotFoundError(f"{tree} is not MAIN's pipeline tree (no eval/s3deasy_fit.py)")
    ev = sys.modules.get("eval")
    if ev is not None and not str(getattr(ev, "__file__", None) or "").startswith(str(tree)):
        raise RuntimeError(f"the name `eval` is already bound to {getattr(ev, '__file__', None) or getattr(ev, '__path__', '?')}: call load_main() before any `from eval import ...` (run this module as a script, or load it by path)")
    for p in [str(tree)]:
        while p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    importlib.invalidate_caches()
    fit = importlib.import_module("eval.s3deasy_fit")
    fu = importlib.import_module("eval.s3deasy_fusion")
    sc = importlib.import_module("eval.splat_s3d.s3d_common")
    base = importlib.import_module("eval.splat_s3d.s3d_baseline")
    loader = importlib.import_module("foodscan.loader")
    import eval as ev_pkg
    import foodscan
    for mod in (ev_pkg, foodscan, fit, sc, loader):
        if not str(mod.__file__).startswith(str(tree)):
            raise RuntimeError(f"{mod.__name__} was imported from {mod.__file__}, not from MAIN's tree {tree}")
    mine = str(Path(__file__).resolve().parent)
    if mine != str(tree / "eval") and mine not in list(ev_pkg.__path__):
        ev_pkg.__path__.append(mine)                     # this worktree's own modules (par_*), after MAIN's: MAIN's names win
    return SimpleNamespace(fit=fit, fu=fu, sc=sc, baseline_row=base.baseline_row, loader=loader, tree=tree)


# ------------------------------------------------------------------------------------------------------------------------------ paths and cells (L1)
def guard_path(p) -> Path:
    s = str(p)
    for bad in FORBIDDEN_PARTS:
        if bad in s:
            raise PermissionError(f"{s} lies in a tree this stage never opens ({bad})")
    return Path(s)


def map_path(p, root: Path | str = MIRROR, prefix: str = CLUSTER_S) -> Path:
    """The cluster path `prefix/...` of the cells file -> `root/...`; a path already below `root` is kept; anything else is refused."""
    s = str(p)
    if s == prefix or s.startswith(prefix + "/"):
        out = Path(root) / s[len(prefix):].lstrip("/")
    elif s == str(root) or s.startswith(str(root).rstrip("/") + "/"):
        out = Path(s)
    else:
        raise ValueError(f"{s} is neither below {prefix} nor below {root}")
    return guard_path(out)


def read_cells(path) -> list[dict]:
    """The cells file of a stock run (MAIN's `read_cells`): celltag, scan_dir (cluster path), capture, sensor, rung, masks, split, scene."""
    cells = []
    for ln in Path(path).read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.split("\t")
        cells.append({"celltag": p[0], "scan_dir": p[2], "capture": p[3], "sensor": p[4], "rung": p[5], "masks": p[6], "split": p[-1], "scene": Path(p[2]).name})
    return cells


def check_cell(c: dict) -> None:
    """DEV, T0, gt or chain masks, a scene outside the sealed block, a scan folder that is in no forbidden tree; anything else stops the run."""
    s = c["scene"].lstrip("s")
    if s.isdigit() and int(s) in FORBIDDEN:
        raise PermissionError(f"scene {c['scene']} belongs to the sealed block s996000-s997999")
    if c["split"] != "DEV":
        raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a DEV cell ({c['split']})")
    if c["capture"] != "T0":
        raise ValueError(f"cell {c['celltag']}: capture {c['capture']} (this stage reads T0 only)")
    if c["masks"] not in RUNGS_OF:
        raise ValueError(f"unexpected mask source of {c['celltag']}: {c['masks']}")
    guard_path(c["scan_dir"])


def select_cells(cells: list[dict]) -> list[dict]:
    """The cells of the stage: gt masks at rungs B and NP, the chain's masks at rung B (rung P is not used)."""
    return [c for c in cells if c["capture"] == "T0" and c["rung"] in RUNGS_OF[c["masks"]]]


def view_item_ids(views_dir, masks: str, scene: str) -> list[int]:
    return sorted({int(p.name.split("__i")[1].split("__f")[0]) for p in Path(views_dir).glob(f"{masks}__{scene}__i*__f*.npz")})


def view_files(views_dir, masks: str, scene: str, iid: int) -> list[Path]:
    return sorted(Path(views_dir).glob(f"{masks}__{scene}__i{iid}__f*.npz"))


def frame_index_of(view_file) -> int:
    return int(Path(view_file).stem.split("__f")[-1])


# ------------------------------------------------------------------------------------------------------------------------------ committed rows (L5)
def read_committed(path, arms=ARMS) -> dict:
    """MAIN's committed rows (long format, one row per arm): {(celltag, scene, arm): {volume_ml, n_meshes, sensor, masks, rung, item_id}} for the given arms.  Every column outside COMMITTED_COLS is dropped
    as the row is read (the file carries truth columns)."""
    out: dict = {}
    with open(path, newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd)
        idx = {k: head.index(k) for k in COMMITTED_COLS}
        for r in rd:
            if r[idx["arm"]] not in arms:
                continue
            row = {k: r[i] for k, i in idx.items()}
            key = (row["celltag"], row["scene"], row["arm"])
            if key in out:
                raise ValueError(f"duplicate committed row {key}")
            out[key] = {"volume_ml": float(row["volume_ml"]) if row["volume_ml"] != "" else None, "n_meshes": int(row["n_meshes"]) if row["n_meshes"] not in ("", None) else None,
                        "sensor": row["sensor"], "masks": row["masks"], "rung": row["rung"], "item_id": int(row["item_id"]) if row["item_id"] != "" else None}
    return out


def read_fit_json(mirror, celltag: str, scene: str) -> dict | None:
    """The committed per-view rows and arms of MAIN's fit of one cell (`fits/<celltag>/<scene>.json`), whitelisted keys only."""
    p = Path(mirror) / "s3deasy/fits" / celltag / f"{scene}.json"
    if not p.is_file():
        return None
    j = json.loads(p.read_text())
    arms = {a: {"volume_ml": (j.get("arms", {}).get(a) or {}).get("volume_ml"), "n": (j.get("arms", {}).get(a) or {}).get("n")} for a in ARMS}
    pv = {str(vid): {k: r[k] for k in PER_VIEW_KEYS if k in r} for vid, r in (j.get("per_view") or {}).items()}
    return {"iid": j.get("iid"), "arms": arms, "per_view": pv, "frames_picked": j.get("frames_picked"), "n_views": j.get("n_views"), "n_meshes": j.get("n_meshes")}


# ------------------------------------------------------------------------------------------------------------------------------ cameras (L3)
def parse_frames(text: str) -> dict:
    """`frames.jsonl` of a scan -> {frame index: {K_rgb, K_depth, size (depthWidth, depthHeight), rgb_size, T_scan (camera-to-world, OpenCV), tracking}} as MAIN's `Scan._parse` forms them."""
    out = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        K = np.array(r["intrinsics"], float)
        rw, rh, dw, dh = int(r["imageWidth"]), int(r["imageHeight"]), int(r["depthWidth"]), int(r["depthHeight"])
        Kd = np.diag([dw / rw, dh / rh, 1.0]) @ K
        Kd[0, 2] -= 0.5
        Kd[1, 2] -= 0.5
        out[int(r["index"])] = {"K_rgb": K, "K_depth": Kd, "size": (dw, dh), "rgb_size": (rw, rh), "T_scan": np.array(r["transform"], float) @ ARKIT_TO_CV, "tracking": r.get("trackingState", "")}
    return out


@dataclass
class Cameras:
    """The cameras of the capture a run used: `T_cw` (m, 4, 4) OpenCV camera-to-world (rung B: refined poses; P, NP: true poses), `K_depth` (m, 3, 3), `size` = (width, height) of the depth images."""
    index: np.ndarray
    T_cw: np.ndarray
    K_depth: np.ndarray
    size: tuple
    normal: np.ndarray
    depth_dir: Path


def load_cameras(run_dir, scan_dir) -> Cameras:
    p = np.load(Path(run_dir) / "poses.npz")
    fr = parse_frames((Path(scan_dir) / "frames.jsonl").read_text())
    index = np.asarray(p["index"], int)
    missing = [int(i) for i in index if int(i) not in fr]
    if missing:
        raise KeyError(f"frames {missing} of the run's poses are not in {scan_dir}/frames.jsonl")
    sizes = {fr[int(i)]["size"] for i in index}
    if len(sizes) != 1:
        raise ValueError(f"the depth images of {scan_dir} have several sizes: {sizes}")
    normal = np.asarray(p["normal"], bool) if "normal" in p.files else np.ones(len(index), bool)
    return Cameras(index, np.asarray(p["T_cw"], float), np.stack([fr[int(i)]["K_depth"] for i in index]), sizes.pop(), normal, Path(scan_dir) / "depth")


# ------------------------------------------------------------------------------------------------------------------------------ the cell (L2) and its views (L4)
@dataclass
class CellData:
    cell: dict
    iid: int
    run_dir: Path
    scan_dir: Path
    run: dict                                   # MAIN's load_run
    item: object                                # MAIN's Item: .n (unit normal), .d (d_item: height = x.n + d), .P (lift points of the item)
    view_files: list
    sam_dir: Path
    cameras: Cameras
    mirror: Path


def load_cell(main, cell: dict, mirror: Path | str = MIRROR) -> CellData:
    """The inputs of a cell exactly as MAIN's `fit_cell` takes them (run1, the item of the views of the mask source), from the mirror."""
    check_cell(cell)
    mirror = Path(mirror)
    cap = mirror / "s3deasy/stock/captures" / cell["celltag"] / cell["scene"]
    if not (cap / "DONE").exists():
        raise FileNotFoundError(f"no capture (no DONE): {cap}")
    views = mirror / "s3deasy/views"
    ids = view_item_ids(views, cell["masks"], cell["scene"])
    if len(ids) != 1:
        raise ValueError(f"item ids {ids} in the views of {cell['masks']} {cell['scene']} (expected exactly one)")
    iid = ids[0]
    run_dir = cap / "run1"
    scan_dir = map_path(cell["scan_dir"], mirror)
    run = main.fit.load_run(run_dir)
    item = main.fit.make_item(run, iid, cell["scene"])
    return CellData(cell, iid, run_dir, scan_dir, run, item, view_files(views, cell["masks"], cell["scene"], iid), mirror / "s3deasy/sam3d_out", load_cameras(run_dir, scan_dir), mirror)


@dataclass
class ViewData:
    id: str                                     # frame id string, e.g. "000000"
    frame: int
    path: Path
    T_cw: np.ndarray                            # the pose MAIN uses for this frame (the run's)
    K_view: np.ndarray                          # K of the view file (for 960 x 720)
    row: dict | None                            # MAIN's baseline_row (raw, extent_matched, ext_scale_rel, conv, pose_scale, ...), None when the view has no mesh
    error: str | None
    sam: object | None                          # MAIN's Sam (scale, quat, trans, local_vol, mesh)
    verts: np.ndarray | None                    # vertices of the cleaned mesh, local frame, float64
    faces: np.ndarray | None                    # faces of the cleaned mesh
    placed: tuple | None                        # MAIN's place_mesh: (vertices in the run's frame at the extent-matched scale, faces)
    committed: dict | None                      # the committed per-view row of the mirror's fit file
    mesh_facts: dict | None = None


def load_views(main, cd: CellData, shared: dict | None = None, committed: dict | None = None, placed: bool = False, want_mesh_facts: bool = False) -> list[ViewData]:
    """The views of the cell's mask source with MAIN's own rows and meshes.  `shared` (a dict, may be passed to the next cell of the same scene and mask source) keeps the Sam objects."""
    frames = main.fit.make_frames(cd.view_files, cd.sam_dir, cd.run)
    out = []
    for f in frames:
        stem = f.path.stem
        if shared is not None and stem in shared:
            f.__dict__["_sam"] = shared[stem]
        row, err = None, None
        try:
            row = main.baseline_row(f, cd.item, "pm")
        except Exception as e:                                                                  # noqa: BLE001
            err = repr(e)[:200]
        if shared is not None and stem not in shared and "_sam" in f.__dict__:
            shared[stem] = f.__dict__["_sam"]
        if row is None and err is None:
            err = "no mesh"
        if row is not None and not all(np.isfinite(row[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
            err, row = "non-finite volume", None
        s = f.sam("pm") if err != "no mesh" else None
        verts = faces = pl = facts = None
        if row is not None and s is not None:
            m = s.mesh
            verts, faces = np.asarray(m.vertices, float), np.asarray(m.faces)
            if want_mesh_facts:
                facts = {**mesh_facts(verts, faces), "n_verts_raw": int(len(s.verts)), "n_faces_raw": int(len(s.faces)), "local_vol_m3": float(s.local_vol)}
            if placed:
                try:
                    pl = main.fu.place_mesh(f, row)
                except Exception as e:                                                          # noqa: BLE001
                    err = "fuse_error " + repr(e)[:180]
        out.append(ViewData(f.id, int(f.d["frame"]) if "frame" in f.d else int(f.id), Path(f.path), np.asarray(f.d["T_cw"], float), np.asarray(f.d["K"], float), row, err, s, verts, faces, pl,
                            (committed or {}).get(f.id), facts))
        if s is not None and "_vol" in s.__dict__:                       # the cleaned mesh keeps its vertices and faces; its cached face properties (triangles, normals, areas) are dropped (memory: 250 MB a mesh)
            s.mesh._cache.clear()
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the mesh volume cache (L6)
def mesh_key(V, F) -> str:
    return hashlib.md5(np.ascontiguousarray(V, np.float64).tobytes() + np.ascontiguousarray(F, np.int64).tobytes()).hexdigest()


@contextmanager
def mesh_volume_cache(main, mirror_cache: Path | str, miss_cache: Path | str, stats: dict):
    """While active, `Sam.local_vol` goes through MAIN's `_cached_local_volume`: a HIT reads `mirror_cache/<md5>.json` (read-only), a MISS is computed by MAIN's function and stored in `miss_cache`.  Counted in `stats`."""
    SC = main.sc
    orig = SC.local_volume
    Path(miss_cache).mkdir(parents=True, exist_ok=True)
    hit_fn = main.fit._cached_local_volume(Path(mirror_cache), orig)
    miss_fn = main.fit._cached_local_volume(Path(miss_cache), orig)
    stats.setdefault("hits", 0)
    stats.setdefault("misses", 0)
    stats.setdefault("miss_keys", [])

    def local_volume(V, F):
        key = mesh_key(V, F)
        if (Path(mirror_cache) / f"{key}.json").is_file():
            stats["hits"] += 1
            return hit_fn(V, F)
        stats["misses"] += 1
        stats["miss_keys"].append(key)
        return miss_fn(V, F)
    SC.local_volume = local_volume
    try:
        yield stats
    finally:
        SC.local_volume = orig


# ------------------------------------------------------------------------------------------------------------------------------ truth (L7): the only functions that open gt.json or gt/points.npz
def oracle_true_samples(main, cell: dict, mirror: Path | str = MIRROR) -> dict:
    """ORACLE (truth).  The true surface samples of the item in the TRUE frame (`gt/points.npz`, label = the one id below 252 of `gt.json`), the true camera poses and their intrinsics (the poses.npz of the scene's
    rung-NP capture of the same sensor: its frame is the true frame), the NP run's item plane (n, d_item) and the members of the npz (to see whether normals exist).  No true volume is returned."""
    check_cell(cell)
    mirror = Path(mirror)
    scan = map_path(cell["scan_dir"], mirror)
    gt = json.loads((scan / "gt.json").read_text())
    ids = [int(it["id"]) for it in gt["items"] if int(it["id"]) < 252]
    if len(ids) != 1:
        raise ValueError(f"{scan}: {len(ids)} true items, the study has one per scene")
    z = np.load(scan / "gt/points.npz")
    Q = z["xyz"][z["label"] == ids[0]].astype(float)
    run_np = mirror / "s3deasy/stock/captures" / f"EASY_T0_{cell['sensor']}_NP_gt_stock" / cell["scene"] / "run1"
    cams = load_cameras(run_np, scan)
    r = main.fit.load_run(run_np)
    n, d_item, dz = main.fit.item_plane(r, ids[0])
    return {"Q": Q, "gt_id": ids[0], "members": list(z.files), "cameras": cams, "plane_n": np.asarray(n, float), "plane_d_item": float(d_item), "dz": float(dz)}


# ------------------------------------------------------------------------------------------------------------------------------ facts (L9): plain numpy
def mesh_facts(V, F) -> dict:
    """Closed and outward-wound? `closed` = every undirected edge in exactly two faces and no directed edge twice; the signed volume (divergence theorem) is positive for an outward winding."""
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    nv, nf = len(V), len(F)
    he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    kd = he[:, 0] * nv + he[:, 1]
    und = np.sort(he, axis=1)
    ku = und[:, 0] * nv + und[:, 1]
    _, cu = np.unique(ku, return_counts=True)
    _, cdir = np.unique(kd, return_counts=True)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    signed = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
    return {"n_verts": int(nv), "n_faces": int(nf), "closed": bool((cu == 2).all() and (cdir == 1).all()), "n_open_edges": int((cu == 1).sum()), "n_nonmanifold_edges": int((cu > 2).sum()),
            "n_repeated_directed": int((cdir > 1).sum()), "signed_volume_m3": signed, "outward": bool(signed > 0)}


def nn_spacing(P) -> dict:
    """Nearest-neighbour distance quantiles (mm) and the share of 1.5 mm lattice cells that hold exactly one point (1.0 for a voxel-downsampled cloud on that lattice)."""
    from scipy.spatial import cKDTree
    P = np.asarray(P, float)
    d = cKDTree(P).query(P, k=2)[0][:, 1] * 1e3
    q = np.percentile(d, [1, 5, 25, 50, 75, 95, 99])
    vox = np.floor(P / 0.0015).astype(np.int64)
    _, cnt = np.unique(vox, axis=0, return_counts=True)
    return {"n": int(len(P)), "nn_mm": {k: float(v) for k, v in zip(("p1", "p5", "p25", "p50", "p75", "p95", "p99"), q)}, "share_single_voxel": float((cnt == 1).sum() / len(cnt)),
            "share_nn_below_0p75mm": float((d < 0.75).mean())}


def read_depth(depth_dir, conf_dir, idx: int, size, min_conf: int = 2, max_depth: float = 0.8) -> np.ndarray:
    """A depth image as MAIN's `masked_depth(min_conf=2, max_depth=0.8)` gives it (0 = no return)."""
    w, h = size
    d = np.fromfile(Path(depth_dir) / f"{idx:06d}.f32", dtype="<f4").reshape(h, w).astype(float)
    cp = Path(conf_dir) / f"{idx:06d}.u8"
    if cp.exists():
        d[np.fromfile(cp, np.uint8).reshape(h, w) < min_conf] = 0.0
    d[d > max_depth] = 0.0
    d[~np.isfinite(d)] = 0.0
    return d


def project_check(P, T_cw, K, depth, convention: str = "c2w", tol_m: float = 0.01) -> dict:
    """Project world points through a pose read as camera-to-world ("c2w": x_c = (x - t) R) or world-to-camera ("w2c": x_c = x R^T + t); shares: inside the image, with a depth return, agreeing within `tol_m`."""
    P = np.asarray(P, float)
    R, t = np.asarray(T_cw, float)[:3, :3], np.asarray(T_cw, float)[:3, 3]
    c = (P - t) @ R if convention == "c2w" else P @ R.T + t
    z = c[:, 2]
    zs = np.where(z > 1e-6, z, 1.0)
    u = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2] + 0.5).astype(int)
    v = np.floor(K[1, 1] * c[:, 1] / zs + K[1, 2] + 0.5).astype(int)
    h, w = depth.shape
    ins = (z > 1e-6) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
    d = np.zeros(len(P))
    d[ins] = depth[v[ins], u[ins]]
    has = ins & (d > 0)
    agree = has & (np.abs(z - d) < tol_m)
    dz = (z - d)[agree]
    return {"inside": float(ins.mean()), "with_depth": float(has.sum() / max(int(ins.sum()), 1)), "agree": float(agree.sum() / max(int(has.sum()), 1)), "n_agree": int(agree.sum()),
            "median_dz_mm": float(np.median(dz) * 1e3) if len(dz) else float("nan")}


def cell_facts(cd: CellData) -> dict:
    """The facts of one cell: item points, spacing, cameras, pixel size at the item's distance, the pose convention check (both conventions, every frame of the run)."""
    P = np.asarray(cd.item.P, float)
    cam = cd.cameras
    out = {"n_P": int(len(P)), "spacing": nn_spacing(P) if len(P) >= 3 else None, "n_frames": int(len(cam.index)), "n_normal": int(cam.normal.sum()), "depth_size": [int(cam.size[0]), int(cam.size[1])],
           "K_depth0": [float(cam.K_depth[0][0, 0]), float(cam.K_depth[0][1, 1]), float(cam.K_depth[0][0, 2]), float(cam.K_depth[0][1, 2])], "plane_n": [float(x) for x in cd.item.n],
           "d_item": float(cd.item.d), "item_height_mm": float(np.ptp(P @ np.asarray(cd.item.n)) * 1e3) if len(P) else None}
    ctr = np.median(P, axis=0)
    dist = np.linalg.norm(cam.T_cw[:, :3, 3] - ctr, axis=1)
    out["cam_distance_m_median"] = float(np.median(dist))
    out["pixel_mm_at_item"] = float(np.median(dist) / cam.K_depth[0][0, 0] * 1e3)
    conf_dir = Path(cd.scan_dir) / "conf"
    for conv in ("c2w", "w2c"):
        rows = []
        for i, idx in enumerate(cam.index):
            dep = read_depth(cam.depth_dir, conf_dir, int(idx), cam.size)
            rows.append(project_check(P, cam.T_cw[i], cam.K_depth[i], dep, conv))
        out["pose_" + conv] = {k: float(np.nanmedian([r[k] for r in rows])) for k in ("inside", "with_depth", "agree", "median_dz_mm")} | {"frames_with_agree_ge_half": int(sum(r["agree"] >= 0.5 for r in rows))}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the identity gate (L8)
def meminfo_available_gb() -> float:
    for ln in Path("/proc/meminfo").read_text().splitlines():
        if ln.startswith("MemAvailable:"):
            return int(ln.split()[1]) / 1048576.0
    return float("inf")


def _plain(v):
    return float(v) if isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, bool) else v


def recompute_arms(main, cd: CellData, vd: list[ViewData], fuse: bool) -> tuple[dict, dict, dict]:
    """S_raw, S_ext and (with `fuse`) S_fuse by MAIN's own functions: the per-view records as `mesh_pass` builds them, `sam_arms` on them.  Returns (per-view records, arms, timings)."""
    t0 = time.time()
    per: dict = {}
    for v in vd:
        rec: dict = {}
        per[v.id] = rec
        if v.row is None:
            rec["error"] = v.error or "no mesh"
            continue
        rec.update({k: _plain(x) for k, x in v.row.items()})
    occs: list = []
    grid = None
    tg = 0.0
    if fuse and len(cd.item.P) >= 50 and vd:
        grid = main.fu.Grid(cd.item)
        for v in vd:
            if v.placed is None:
                continue
            try:
                occ = main.fu.voxelise_mesh(grid, v.placed[0], v.placed[1])
                occs.append(occ)
                per[v.id]["placed_ml"] = grid.vol_ml(occ)
            except Exception as e:                                                               # noqa: BLE001
                per[v.id]["fuse_error"] = repr(e)[:200]
        tg = time.time() - t0
    arms = main.fit.sam_arms(per, occs, grid, None)
    if not fuse:
        arms["S_fuse"] = {"volume_ml": None, "n": 0, "why": "not requested"}
    return per, arms, {"fuse_s": round(tg, 1), "arms_s": round(time.time() - t0, 1)}


def g1_cell(main, cell: dict, mirror: Path, shared: dict, stats: dict, fuse: bool, want_mesh_facts: bool = False) -> dict:
    import resource
    t0 = time.time()
    cd = load_cell(main, cell, mirror)
    t1 = time.time()
    h0, m0 = stats["hits"], stats["misses"]
    vd = load_views(main, cd, shared=shared, placed=fuse, want_mesh_facts=want_mesh_facts)
    t2 = time.time()
    per, arms, tm = recompute_arms(main, cd, vd, fuse)
    rec = {"celltag": cell["celltag"], "scene": cell["scene"], "sensor": cell["sensor"], "rung": cell["rung"], "masks": cell["masks"], "iid": cd.iid, "n_P": int(len(cd.item.P)), "n_view_files": len(cd.view_files),
           "fuse": bool(fuse), "arms": {a: {"volume_ml": (arms.get(a) or {}).get("volume_ml"), "n": (arms.get(a) or {}).get("n")} for a in ARMS}, "per_view": per,
           "cache": {"hits": stats["hits"] - h0, "misses": stats["misses"] - m0}, "seconds": {"load_cell": round(t1 - t0, 1), "load_views": round(t2 - t1, 1), **tm, "total": round(time.time() - t0, 1)},
           "maxrss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576.0, 2), "main_commit": MAIN_COMMIT}
    if want_mesh_facts:
        rec["mesh_facts"] = {v.id: v.mesh_facts for v in vd if v.mesh_facts}
    return rec


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, default=float))
    os.replace(tmp, path)


def stride_order(scenes: list[str], k: int = 5) -> list[str]:
    """Scenes in the order of index mod k, so that a partial run spreads over the whole sorted list."""
    return [s for _, s in sorted(((i % k, i), s) for i, s in enumerate(sorted(scenes)))]


def run_g1(a) -> int:
    main = load_main(a.main_tree)
    mirror = Path(a.mirror)
    cells = read_cells(a.cells)
    for c in cells:
        check_cell(c)
    cells = select_cells(cells)
    scenes = sorted({c["scene"] for c in cells})
    if a.scenes:
        keep = set(a.scenes.split(","))
        scenes = [s for s in scenes if s in keep]
    if a.skip_scenes:
        skip = set(a.skip_scenes.split(","))
        scenes = [s for s in scenes if s not in skip]
    if a.order == "stride":
        scenes = stride_order(scenes)
    fuse_all, fuse_scenes = a.fuse == "all", (set() if a.fuse in ("all", "none") else set(a.fuse.split(",")))
    groups = [(s, m) for s in scenes for m in ("gt", "sam")]
    i, n = (int(x) for x in a.shard.split("/"))
    groups = groups[i::n]
    t_start = time.time()
    stats: dict = {}
    print(f"par_rc_moment_io g1: {len(groups)} groups of shard {i}/{n}, fuse={a.fuse}, out {a.out}", flush=True)
    nerr = 0
    with mesh_volume_cache(main, mirror / "s3deasy/meshvol", a.miss_cache, stats):
        for scene, masks in groups:
            if a.deadline_min and (time.time() - t_start) > a.deadline_min * 60:
                print("deadline reached: no new group", flush=True)
                break
            if meminfo_available_gb() < MIN_AVAIL_GB:
                print(f"LOW MEMORY ({meminfo_available_gb():.1f} GB available): stop", flush=True)
                return 5
            shared: dict = {}
            first = True
            for c in sorted((x for x in cells if x["scene"] == scene and x["masks"] == masks), key=lambda x: x["celltag"]):
                out = Path(a.out) / "cells" / c["celltag"] / f"{scene}.json"
                if out.exists():
                    continue
                fuse = fuse_all or scene in fuse_scenes
                try:
                    rec = g1_cell(main, c, mirror, shared, stats, fuse, want_mesh_facts=bool(a.mesh_facts) and first)
                    first = False
                    write_json(out, rec)
                    sm = {k: (None if v["volume_ml"] is None else round(v["volume_ml"], 3)) for k, v in rec["arms"].items()}
                    print(c["celltag"], scene, f"{rec['seconds']['total']:.0f}s rss {rec['maxrss_gb']} GB", sm, "cache", rec["cache"], flush=True)
                except Exception:                                                                # noqa: BLE001
                    nerr += 1
                    print("FAIL", c["celltag"], scene, flush=True)
                    traceback.print_exc()
                    write_json(Path(a.out) / "_errors" / f"{c['celltag']}__{scene}.json", {"celltag": c["celltag"], "scene": scene, "tb": traceback.format_exc()[-1500:]})
            shared.clear()
    print(f"done: {nerr} errors; cache hits {stats['hits']} misses {stats['misses']}", flush=True)
    return 1 if nerr else 0


def run_facts(a) -> int:
    main = load_main(a.main_tree)
    mirror = Path(a.mirror)
    cells = select_cells([c for c in read_cells(a.cells) if (not a.scenes) or c["scene"] in set(a.scenes.split(","))])
    for c in cells:
        check_cell(c)
    out: dict = {"cells": {}, "oracle": {}}
    for c in cells:
        t0 = time.time()
        cd = load_cell(main, c, mirror)
        f = cell_facts(cd)
        f["seconds"] = round(time.time() - t0, 1)
        f["n_view_files"] = len(cd.view_files)
        out["cells"][c["celltag"] + "|" + c["scene"]] = f
        print(c["celltag"], c["scene"], f["n_P"], f"{f['seconds']}s", flush=True)
    for c in cells:
        if c["rung"] == "B" and c["masks"] == "gt":
            o = oracle_true_samples(main, c, mirror)
            out["oracle"][c["celltag"] + "|" + c["scene"]] = {"n_true": int(len(o["Q"])), "members": o["members"], "spacing": nn_spacing(o["Q"]), "n_frames_true_poses": int(len(o["cameras"].index)), "plane_n": [float(x) for x in o["plane_n"]],
                                                           "plane_d_item": o["plane_d_item"], "dz_mm": o["dz"] * 1e3}
    write_json(Path(a.out), out)
    return 0


# ------------------------------------------------------------------------------------------------------------------------------ collect: the tables of the gate
def load_records(out_dirs) -> dict:
    """{(celltag, scene): record}; a record with fusion replaces one without."""
    recs: dict = {}
    for d in out_dirs:
        for p in sorted(Path(d).glob("cells/*/*.json")):
            r = json.loads(p.read_text())
            k = (r["celltag"], r["scene"])
            if k not in recs or (r["fuse"] and not recs[k]["fuse"]):
                recs[k] = r
    return recs


def _quant(x: list[float], q: float) -> float:
    return float(np.percentile(np.asarray(x, float), q)) if len(x) else float("nan")


def compare(recs: dict, committed: dict, mirror: Path, scenes=None) -> tuple[list[dict], list[dict]]:
    """Per-cell rows (keys, local and committed volumes, differences) and per-view rows (local against the committed per-view row of the mirror's fit file)."""
    rows, pviews = [], []
    for (celltag, scene), r in sorted(recs.items()):
        if scenes and scene not in scenes:
            continue
        fit = read_fit_json(mirror, celltag, scene)
        row = {"celltag": celltag, "scene": scene, "sensor": r["sensor"], "rung": r["rung"], "masks": r["masks"], "iid": r["iid"], "n_P": r["n_P"], "fuse": r["fuse"]}
        for arm in ARMS:
            loc = r["arms"][arm]["volume_ml"]
            com = committed.get((celltag, scene, arm), {}).get("volume_ml")
            js = (fit or {}).get("arms", {}).get(arm, {}).get("volume_ml") if fit else None
            row[arm + "_local"], row[arm + "_main"], row[arm + "_main_json"] = loc, com, js
            ok = loc is not None and com is not None
            row[arm + "_diff"] = (loc - com) if ok else None
            row[arm + "_rel"] = abs(loc - com) / abs(com) if ok and com else None
        row["n_main"] = committed.get((celltag, scene, "S_raw"), {}).get("n_meshes")
        row["n_local"] = r["arms"]["S_raw"]["n"]
        rows.append(row)
        for vid, lv in r["per_view"].items():
            cv = ((fit or {}).get("per_view") or {}).get(vid)
            if cv is None or "raw" not in lv or "raw" not in cv:
                pviews.append({"celltag": celltag, "scene": scene, "view": vid, "missing": True})
                continue
            pv = {"celltag": celltag, "scene": scene, "view": vid, "missing": False, "raw_abs_ml": abs(lv["raw"] - cv["raw"]), "conv_equal": lv["conv"] == cv["conv"],
                  "ext_rel": abs(lv["ext_scale_rel"] - cv["ext_scale_rel"]) / abs(cv["ext_scale_rel"]), "extm_rel": abs(lv["extent_matched"] - cv["extent_matched"]) / abs(cv["extent_matched"])}
            if "placed_ml" in lv and "placed_ml" in cv:
                pv["placed_abs_ml"] = abs(lv["placed_ml"] - cv["placed_ml"])
            pviews.append(pv)
    return rows, pviews


def arm_table(rows: list[dict], arm: str, group=None) -> list[str]:
    sel = [r for r in rows if r[arm + "_diff"] is not None and (group is None or group(r))]
    if not sel:
        return ["n/a"]
    ad = [abs(r[arm + "_diff"]) for r in sel]
    rl = [r[arm + "_rel"] for r in sel]
    return [str(len(sel)), f"{max(ad):.3e}", f"{max(rl):.3e}", f"{float(np.median(rl)):.3e}", str(sum(a <= TOL_ML for a in ad))]


def verdict(rows: list[dict], pviews: list[dict], cache: dict) -> tuple[str, list[str]]:
    """Note A3.2: case 1 (every compared cell and arm within 1e-6 mL) = passed as declared; case 2 needs (a) to (d), (d) being a separate experiment; else failed."""
    notes: list[str] = []
    case1 = True
    for arm in ARMS:
        sel = [r for r in rows if r[arm + "_diff"] is not None]
        bad = [r for r in sel if abs(r[arm + "_diff"]) > TOL_ML]
        notes.append(f"{arm}: {len(sel)} cells compared, {len(bad)} above {TOL_ML:g} mL")
        case1 &= not bad and bool(sel)
    if case1:
        return "passed as declared", notes
    raw_ok = all(abs(r["S_raw_diff"]) <= TOL_ML for r in rows if r["S_raw_diff"] is not None)
    pv = [p for p in pviews if not p["missing"]]
    a_ok = cache.get("misses", 1) == 0 and raw_ok
    b_ok = bool(pv) and all(p["conv_equal"] and p["raw_abs_ml"] <= TOL_ML for p in pv)
    c_ok, c_seen = True, 0
    for arm in ("S_ext", "S_fuse"):
        rels = [r[arm + "_rel"] for r in rows if r[arm + "_rel"] is not None]
        if rels:
            c_seen += 1
            c_ok &= max(rels) <= 0.01 and float(np.median(rels)) <= 0.002
    c_ok = c_ok and c_seen > 0
    notes += [f"case 2 (a) cache all hits and S_raw within tolerance: {a_ok}", f"case 2 (b) conv and raw per view: {b_ok}", f"case 2 (c) relative differences at most 1 % and median at most 0.2 %: {c_ok}",
              "case 2 (d) (the redraw of the 6000 samples with other seeds) is a separate experiment, needed only when case 1 fails; it is not part of this verdict"]
    return ("case 2 pending (d)" if (a_ok and b_ok and c_ok) else "failed"), notes


def json_lines(rows: list[dict]) -> list[str]:
    """The recomputed arms against the full-precision arms of MAIN's fit files (the committed rows are these values rounded to 7 decimals)."""
    L = ["", "## Against the full-precision arms of MAIN's fit files (the committed rows are these values rounded to 7 decimals)", "",
         "| arm | cells | largest absolute difference local - fit file (mL) | largest relative | largest absolute difference committed row - fit file (mL) |", "|---|---|---|---|---|"]
    for arm in ARMS:
        sel = [r for r in rows if r[arm + "_local"] is not None and r[arm + "_main_json"] is not None]
        if not sel:
            L.append(f"| {arm} | 0 | n/a | n/a | n/a |")
            continue
        d = [abs(r[arm + "_local"] - r[arm + "_main_json"]) for r in sel]
        rel = [x / abs(r[arm + "_main_json"]) for x, r in zip(d, sel)]
        c = [abs(r[arm + "_main"] - r[arm + "_main_json"]) for r in sel if r[arm + "_main"] is not None]
        L.append(f"| {arm} | {len(sel)} | {max(d):.3e} | {max(rel):.3e} | {(max(c) if c else float('nan')):.3e} |")
    return L


def mesh_lines(recs: dict, keep: set) -> list[str]:
    """Facts on the SAM 3D meshes of the records that carry `mesh_facts` (cleaned mesh: counts, closed, winding, signed volume against the voxel-filled local volume)."""
    fl = [f for k, r in recs.items() if k in keep for f in (r.get("mesh_facts") or {}).values()]
    if not fl:
        return []
    med = lambda x: float(np.median(x))                                                                  # noqa: E731
    ratio = [f["signed_volume_m3"] / f["local_vol_m3"] for f in fl]
    return ["", "## SAM 3D meshes (first cell of each group; the cleaned mesh is the one MAIN voxelises)", "",
            f"- meshes: {len(fl)}; vertices of the file median {med([f['n_verts_raw'] for f in fl]):.0f} max {max(f['n_verts_raw'] for f in fl)}; faces of the file median {med([f['n_faces_raw'] for f in fl]):.0f} max {max(f['n_faces_raw'] for f in fl)}",
            f"- cleaned mesh: vertices median {med([f['n_verts'] for f in fl]):.0f} max {max(f['n_verts'] for f in fl)}; faces median {med([f['n_faces'] for f in fl]):.0f} max {max(f['n_faces'] for f in fl)}",
            f"- closed (every edge in two faces, no directed edge twice): {sum(f['closed'] for f in fl)} of {len(fl)}; largest number of open edges {max(f['n_open_edges'] for f in fl)}, of non-manifold edges {max(f['n_nonmanifold_edges'] for f in fl)}",
            f"- wound outward (signed volume > 0): {sum(f['outward'] for f in fl)} of {len(fl)}; signed volume / voxel-filled local volume: median {med(ratio):.3f}, min {min(ratio):.3f}, max {max(ratio):.3f}"]


def write_tables(rows: list[dict], pviews: list[dict], cache: dict, csv_path: Path | None, md_path: Path | None, title: str, seconds: list[dict], extra: list[str] | None = None) -> str:
    cols = ["celltag", "scene", "sensor", "rung", "masks", "iid", "n_P", "n_local", "n_main"]
    for arm in ARMS:
        cols += [arm + "_local", arm + "_main", arm + "_diff", arm + "_rel"]
    if csv_path:
        Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
        with open(csv_path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(cols)
            for r in rows:
                w.writerow(["" if r[c] is None else (repr(float(r[c])) if isinstance(r[c], float) else r[c]) for c in cols])
    v, notes = verdict(rows, pviews, cache)
    L = [f"# {title}", "", f"Verdict (note A3.2): **{v}**", ""] + [f"- {n}" for n in notes] + ["", "## Per arm (volumes in mL; difference = local minus committed row)", "",
         "| arm | cells | largest absolute difference | largest relative | median relative | cells within 1e-6 mL |", "|---|---|---|---|---|---|"]
    for arm in ARMS:
        L.append("| " + arm + " | " + " | ".join(arm_table(rows, arm)) + " |")
    L += ["", "## Per arm by sensor, rung and mask source", "", "| arm | sensor | rung | masks | cells | largest absolute | largest relative | median relative | within 1e-6 |", "|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for sen in sorted({r["sensor"] for r in rows}):
            for rung, masks in sorted({(r["rung"], r["masks"]) for r in rows}):
                t = arm_table(rows, arm, lambda r, sen=sen, rung=rung, masks=masks: (r["sensor"], r["rung"], r["masks"]) == (sen, rung, masks))
                if t != ["n/a"]:
                    L.append(f"| {arm} | {sen} | {rung} | {masks} | " + " | ".join(t) + " |")
    pv = [p for p in pviews if not p["missing"]]
    L += ["", "## Per view (local against the committed per-view row of the mirror's fit file)", "", f"- views compared: {len(pv)}; without a committed or local row: {len(pviews) - len(pv)}",
          f"- `raw` within 1e-6 mL: {sum(p['raw_abs_ml'] <= TOL_ML for p in pv)} of {len(pv)} (largest {max([p['raw_abs_ml'] for p in pv] or [float('nan')]):.3e} mL)",
          f"- `conv` equal: {sum(p['conv_equal'] for p in pv)} of {len(pv)}",
          f"- `ext_scale_rel` within 1e-12 relative: {sum(p['ext_rel'] <= 1e-12 for p in pv)} of {len(pv)} (largest {max([p['ext_rel'] for p in pv] or [float('nan')]):.3e}, median {_quant([p['ext_rel'] for p in pv], 50):.3e})",
          f"- `extent_matched` within 1e-12 relative: {sum(p['extm_rel'] <= 1e-12 for p in pv)} of {len(pv)} (largest {max([p['extm_rel'] for p in pv] or [float('nan')]):.3e})"]
    pp = [p for p in pv if "placed_abs_ml" in p]
    if pp:
        L.append(f"- `placed_ml` equal to 1e-6 mL: {sum(p['placed_abs_ml'] <= TOL_ML for p in pp)} of {len(pp)} (largest {max(p['placed_abs_ml'] for p in pp):.3e} mL)")
    L += ["", "## Mesh volume cache (md5 of the mesh against the mirror's `meshvol`)", "", f"- hits {cache.get('hits')}, misses {cache.get('misses')}"]
    if seconds:
        tot = [s["total"] for s in seconds]
        L += ["", "## Seconds per cell (under the machine's present load)", "", f"- cells {len(tot)}: total median {_quant(tot, 50):.0f} s, max {max(tot):.0f} s; fusion (voxelise and fuse) median {_quant([s['fuse_s'] for s in seconds if s['fuse_s']], 50):.0f} s",
              f"- loading the run and the item: median {_quant([s['load_cell'] for s in seconds], 50):.1f} s; views (meshes, baseline rows): median {_quant([s['load_views'] for s in seconds], 50):.1f} s"]
    txt = "\n".join(L + list(extra or [])) + "\n"
    if md_path:
        Path(md_path).parent.mkdir(parents=True, exist_ok=True)
        Path(md_path).write_text(txt)
    return txt


def run_collect(a) -> int:
    recs = load_records(a.out)
    committed = read_committed(a.committed)
    rows, pviews = compare(recs, committed, Path(a.mirror), set(a.scenes.split(",")) if a.scenes else None)
    keep = {(r["celltag"], r["scene"]) for r in rows}
    cache = {"hits": sum(r["cache"]["hits"] for k, r in recs.items() if k in keep), "misses": sum(r["cache"]["misses"] for k, r in recs.items() if k in keep)}
    seconds = [r["seconds"] for k, r in recs.items() if k in keep]
    txt = write_tables(rows, pviews, cache, Path(a.csv) if a.csv else None, Path(a.md) if a.md else None, a.title, seconds, json_lines(rows) + mesh_lines(recs, keep))
    print(txt.split("## Per arm by sensor")[0])
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    for name in ("g1", "facts", "collect"):
        p = sub.add_parser(name)
        p.add_argument("--mirror", default=str(MIRROR))
        p.add_argument("--main-tree", default=str(MAIN_TREE))
        p.add_argument("--cells", type=Path, default=CELLS_TSV)
        p.add_argument("--scenes", default="")
        p.add_argument("--miss-cache", default=str(MISS_CACHE))
        if name == "g1":
            p.add_argument("--out", required=True)
            p.add_argument("--fuse", default="none", help="all | none | comma list of scenes")
            p.add_argument("--shard", default="0/1")
            p.add_argument("--deadline-min", type=float, default=0.0)
            p.add_argument("--order", choices=("stride", "sorted"), default="sorted")
            p.add_argument("--mesh-facts", action="store_true")
            p.add_argument("--skip-scenes", default="", help="comma list of scenes to leave out (already done elsewhere)")
        elif name == "facts":
            p.add_argument("--out", required=True)
        else:
            p.add_argument("--out", action="append", required=True)
            p.add_argument("--committed", required=True)
            p.add_argument("--csv", default="")
            p.add_argument("--md", default="")
            p.add_argument("--title", default="G1 identity of S_raw, S_ext, S_fuse with MAIN's committed rows")
    a = ap.parse_args(argv)
    return {"g1": run_g1, "facts": run_facts, "collect": run_collect}[a.mode](a)


if __name__ == "__main__":
    sys.exit(main())
