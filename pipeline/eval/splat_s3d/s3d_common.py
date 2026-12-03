"""VERBATIM copy of pipeline/eval/sam3d_real/improve/common.py at git 28a5d322^ (the SAM 3D plated study recipe: Sam / Frame / Item, fill_voxels, voxel_volume), with ONLY these changes for splatfuse:
(1) the import-time `scans.json` TRUTH table and the sys.path insertion are removed (not needed), `pytorch3d_free` is imported from this package;  everything else is unchanged.
"""
"""Shared harness for SAM 3D real-scan volume experiments.

    from common import load_items, evaluate
    def my_method(item):                      # item: Item
        return {"myvar": {f.id: volume_ml(f) for f in item.frames}}   # variant -> {frame_id: mL} (or a single float)
    evaluate(my_method, "my_method")          # -> results/sam3d_real_improve/my_method/{results.json,results.md}

Data layout (auto-detected; override with env S3D_ROOT / S3D_SCANS):
  <root>/data/<dataset>/views/<scan>__<item>__f<idx>.npz   rgb(720x960) mask depth(z, NaN invalid) K T_cw plane_n plane_d item_id name
  <root>/data/<dataset>/sam3d_out/<view>__{pm,mono}.npz    verts faces quat(wxyz) trans scale sec     (SAM 3D, PyTorch3D cam frame)
  <scans>/<scan>/lift.npz                                   xyz, lift_label (fused LiDAR points of each item, world frame)
datasets: "base" = data/sam3d_real (3 frames/item), "more" = data/sam3d_real_more (many frames/item).
root = the cluster project dir if it exists, else this repo. Needs numpy scipy trimesh.
"""
import json, os, sys
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CLUSTER = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
from eval.splat_s3d.pytorch3d_free import quat_to_R, CV2P3D       # noqa: E402

DATASETS = {"base": "sam3d_real", "more": "sam3d_real_more"}
TRUTH = {}   # (removed: scans.json is not part of splatfuse)
MODES = ("pm", "mono")


def root() -> Path:
    return Path(os.environ.get("S3D_ROOT") or (CLUSTER if CLUSTER.exists() else REPO))


def scans_dir() -> Path:
    if os.environ.get("S3D_SCANS"):
        return Path(os.environ["S3D_SCANS"])
    cl = Path.home() / "scratch_cpsc4900/cpsc4900_njl36/real_alt/scans"
    return cl if cl.exists() else root() / "data/sam3d_real/scans"


def voxel_volume(vox, mat, n=None, d=0.0, pad=3):
    """Unbiased solid volume (m^3) of a fill_voxels result. A filled surface voxelisation is dilated by about half a voxel
    (+2-4 % at div 100-160); the same count after one 18-connected erosion is low by about as much, so the mean of the two is ~0 % biased
    (sphere, cylinder, ellipsoid, box all within 0.2 % at div 100-160). With a plane (n, d) only voxels with centre .n + d >= 0 count (the support-plane clip)."""
    from scipy import ndimage as ndi
    tot = 0.0
    for mm in (mat, ndi.binary_erosion(mat, ndi.generate_binary_structure(3, 2))):
        if n is None:
            tot += mm.sum()
        else:
            tot += ((vox.indices_to_points(np.argwhere(mm) - pad) @ n + d) >= 0).sum()
    return float(tot / 2 * vox.pitch[0] ** 3)


def fill_voxels(m, divs=(64, 56, 48), fine=160, pad=3, minres=10):
    """Voxelise a SAM 3D mesh and fill it. trimesh's .fill() leaves the solid hollow when the voxel shell leaks (SAM 3D meshes on MF3D:
    volume 3-6x too small in about half the views). The leaks are gaps of ~1.5-6 % of the object extent, so a fixed 2-voxel closing only
    seals them at COARSE pitch: on MF3D meshes divs 160/120/100 stayed hollow (potato, brownie, pineapple 0.15-0.3 x hull; div <= 64 gives
    0.8-0.93 x hull). So the fill is done at three coarse resolutions after a 2-voxel closing and the median volume wins (a leak at one
    resolution does not matter). The +5-8 % bias of coarse fills was the dilation of the raw voxel count, which voxel_volume() removes; what is
    left is lattice quantisation (up to ~1.5 % on a box). So when a `fine` (div 160) fill is within 5 % of the coarse median, it is returned
    instead (a leak only ever loses volume, so a fine fill that agrees with the coarse one did not leak; sphere/box/cyl within 0.3 %).
    Pitch is also capped at min extent / `minres` so thin slabs keep >= 10 voxels across. Count volumes with voxel_volume(), not
    mat.sum() (the raw fill is ~+2-8 % dilated). Returns (VoxelGrid, filled bool matrix padded by `pad`);
    voxel (i, j, k) of the matrix is vox.indices_to_points([i - pad, j - pad, k - pad])."""
    from scipy import ndimage as ndi
    def one(div):
        vox = m.voxelized(min(float(m.extents.max()) / div, float(m.extents.min()) / minres), max_iter=30)
        mat = ndi.binary_fill_holes(ndi.binary_closing(np.pad(vox.matrix, pad), iterations=2))
        return voxel_volume(vox, mat, pad=pad), vox, mat
    out = sorted((one(div) for div in divs), key=lambda t: t[0])
    coarse = out[len(out) // 2]
    if fine:
        f = one(fine)
        if f[0] >= 0.95 * coarse[0]:
            return f[1:]
    return coarse[1:]


def local_volume(V, F):
    """mL-free solid volume (m^3) of a SAM 3D mesh: closed but with inner shells, so fill a fine voxelisation.
    Returns (volume, how, trimesh). Same as analyze_real.local_volume."""
    import trimesh
    m = trimesh.Trimesh(V, F, process=True)
    m.merge_vertices(); m.remove_unreferenced_vertices()
    how = "watertight" if m.is_watertight else "not-watertight"
    vox, mat = fill_voxels(m)
    return voxel_volume(vox, mat), how + "+voxfill", m


@dataclass
class Sam:
    """SAM 3D output for one view+mode. Mesh is in its local object frame; pose (scale, quat wxyz, trans) maps it to the
    PyTorch3D camera frame:  x_p3d = scale * R(quat) @ x_local + trans  (R or its transpose, see best_conv)."""
    verts: np.ndarray
    faces: np.ndarray
    quat: np.ndarray
    trans: np.ndarray
    scale: float
    sec: float

    @cached_property
    def _vol(self):
        return local_volume(self.verts.astype(float), self.faces)

    @property
    def local_vol(self) -> float:          # m^3 in the local frame (multiply by scale^3 for the raw SAM 3D volume)
        return self._vol[0]

    @property
    def mesh(self):                        # cleaned trimesh (local frame)
        return self._vol[2]

    @property
    def R(self) -> np.ndarray:
        return quat_to_R(self.quat.reshape(-1))

    @property
    def raw_ml(self) -> float:
        return self.scale ** 3 * self.local_vol * 1e6


@dataclass
class Frame:
    id: str                 # frame index string, e.g. "000184"
    path: Path
    sam_dir: Path
    item: "Item" = None
    d: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        z = np.load(self.path, allow_pickle=True)
        self.d = {k: z[k] for k in z.files}

    rgb = property(lambda s: s.d["rgb"])          # uint8 720x960x3
    mask = property(lambda s: s.d["mask"])        # bool 720x960 (SAM 3 mask of this item)
    depth = property(lambda s: s.d["depth"])      # float32 720x960 z-depth in m, NaN where LiDAR conf<1
    K = property(lambda s: s.d["K"])              # 3x3 for 960x720
    T_cw = property(lambda s: s.d["T_cw"])        # 4x4 OpenCV cam->world (ARKit pose)

    @cached_property
    def _sam(self):
        out = {}
        for mode in MODES:
            f = self.sam_dir / f"{self.path.stem}__{mode}.npz"
            if f.exists():
                s = np.load(f)
                out[mode] = Sam(s["verts"].astype(np.float32), s["faces"], s["quat"].reshape(-1), s["trans"].reshape(3),
                                float(np.mean(s["scale"])), float(s["sec"]))
        return out

    def sam(self, mode: str):
        """Sam for mode in {'pm','mono'}, or None if SAM 3D was not run / failed for this frame."""
        return self._sam.get(mode)

    def cam_points(self, erode: int = 0) -> np.ndarray:
        """(N,3) masked depth back-projected into the OpenCV camera frame (x right, y down, z fwd), metres."""
        m = self.mask
        if erode:
            from scipy import ndimage as ndi
            m = ndi.binary_erosion(m, iterations=erode)
        v, u = np.nonzero(m & np.isfinite(self.depth) & (self.depth > 0))
        z = self.depth[v, u].astype(float); K = self.K
        return np.stack([(u + .5 - K[0, 2]) / K[0, 0] * z, (v + .5 - K[1, 2]) / K[1, 1] * z, z], 1)

    def world_points(self, erode: int = 0) -> np.ndarray:
        """Same, in the world frame (ARKit session frame, y up)."""
        return self.cam_points(erode) @ self.T_cw[:3, :3].T + self.T_cw[:3, 3]

    def sam_to_world(self, X, sam: Sam, conv: str = "R") -> np.ndarray:
        """Local-frame points -> world: P3D cam -> OpenCV cam -> world. conv 'R' uses R(quat), 'Rt' its transpose."""
        Rl = sam.R if conv == "R" else sam.R.T
        pc = (sam.scale * X @ Rl.T + sam.trans) @ CV2P3D
        return pc @ self.T_cw[:3, :3].T + self.T_cw[:3, 3]

    def best_conv(self, sam: Sam, X, P) -> str:
        """Which quaternion convention ('R' or 'Rt') puts X closest to the item LiDAR points P (baseline picks per frame)."""
        from scipy.spatial import cKDTree
        t = cKDTree(P)
        return min(("R", "Rt"), key=lambda c: np.median(t.query(self.sam_to_world(X, sam, c))[0]))


@dataclass
class Item:
    scan: str
    name: str
    truth_ml: float
    truth_g: float | None
    n: np.ndarray           # table plane normal (world, unit); height above table = x @ n + d
    d: float
    P: np.ndarray           # (M,3) fused LiDAR points of this item (world), >2mm above table and within 15 cm of median
    frames: list = field(default_factory=list)

    @property
    def key(self):
        return f"{self.scan}/{self.name}"


def load_items(dataset: str = "base", scans=None, items=None, frames=None) -> list:
    """All Items for the dataset ('base'|'more'), in TRUTH. Filters: scans=[ids], items=[names], frames=[frame ids]."""
    ddir = root() / "data" / DATASETS.get(dataset, dataset)
    views, sam = ddir / "views", ddir / "sam3d_out"
    out = []
    for scan, its in TRUTH.items():
        if scans and scan not in scans:
            continue
        lift = None
        for name, tr in its.items():
            if items and name not in items:
                continue
            vfs = sorted(views.glob(f"{scan}__{name.replace(' ', '_')}__f*.npz"))
            if not vfs:
                continue
            if lift is None:
                lz = np.load(scans_dir() / scan / "lift.npz"); lift = (lz["xyz"], lz["lift_label"])
            fr = [Frame(v.stem.split("__f")[-1], v, sam) for v in vfs if not frames or v.stem.split("__f")[-1] in frames]
            if not fr:
                continue
            d0 = fr[0].d; n, dd = d0["plane_n"].astype(float), float(d0["plane_d"])
            P = lift[0][lift[1] == int(d0["item_id"])].astype(float)
            P = P[(P @ n + dd) > 0.002]
            P = P[np.linalg.norm(P - np.median(P, 0), axis=1) < 0.15]
            it = Item(scan, name, tr["truth_ml"], tr.get("truth_g"), n, dd, P, fr)
            for f in fr:
                f.item = it
            out.append(it)
    return out


def _stats(vals: dict, truth: float) -> dict:
    v = np.array(list(vals.values()), float); med = float(np.median(v))
    return dict(median=med, err_pct=(med - truth) / truth * 100, spread_pct=float((v.max() - v.min()) / med * 100),
                n=len(v), per_frame={k: round(float(x), 2) for k, x in vals.items()})


def evaluate(method_fn, name: str, dataset: str = "base", out_dir=None, **load_kw) -> dict:
    """Run method_fn(item) over every Item. It returns {variant: {frame_id: mL}} or {variant: float} (one whole-item estimate,
    spread n/a). Writes <out_dir or results/sam3d_real_improve/<name>>/{results.json,results.md}; returns the results dict:
      {"rows": {variant: {item_key: stats}}, "mape": {variant: %}, "truth": {item_key: mL}}"""
    rows, truth = {}, {}
    for it in load_items(dataset, **load_kw):
        truth[it.key] = it.truth_ml
        for var, v in method_fn(it).items():
            vals = v if isinstance(v, dict) else {"-": float(v)}
            vals = {k: x for k, x in vals.items() if x is not None and np.isfinite(x)}
            if vals:
                rows.setdefault(var, {})[it.key] = _stats(vals, it.truth_ml)
    mape = {var: float(np.mean([abs(s["err_pct"]) for s in r.values()])) for var, r in rows.items()}
    res = dict(method=name, dataset=dataset, rows=rows, mape=mape, truth=truth)
    out = Path(out_dir) if out_dir else root() / "results" / "sam3d_real_improve" / name
    out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out / "results.json", "w"), indent=1)
    lines = [f"# {name} ({dataset})", "", "| variant | scan / item | truth mL | median mL | err % | spread % | n |", "|---|---|---|---|---|---|---|"]
    for var, r in rows.items():
        for k, s in r.items():
            lines.append(f"| {var} | {k} | {truth[k]:.1f} | {s['median']:.1f} | {s['err_pct']:+.1f} | "
                         f"{'-' if s['n'] < 2 else format(s['spread_pct'], '.0f')} | {s['n']} |")
    lines += ["", "| variant | MAPE % (items) |", "|---|---|"] + [f"| {v} | {m:.1f} |" for v, m in sorted(mape.items(), key=lambda x: x[1])]
    (out / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return res
