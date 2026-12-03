"""Untidy plating for the `--mesh-only` generator (opt-in; `--plating natural`), exact ground truth kept.

Tidy scenes (synth.mesh_place) set every scan down upright in its capture pose, yaw only, 0.1-7 mm from its
neighbours: nothing tilts, leans, stacks or overlaps. Real plates are not like that. This module re-plates the
items of an already sampled mesh-only spec with true rigid-body contact and writes their final poses
(`matrix_world`) into the spec, so synth.mpm is skipped for such scenes (MPM rigid bodies exchange momentum
only through shared grid nodes: there is no contact force between two scans, so stacks and leaning cannot be
simulated with it; it stays the default settle of tidy scenes).

Physics: pybullet (Bullet, the same engine as Blender's rigid bodies, but drivable from Python and headless).
Each scan is one multibody: a dummy root at its centre of mass plus one fixed link per CoACD convex part
(synth.collision cache, the parts the Blender fallback also uses). The dish is the scene's own container mesh
as a static concave triangle mesh, and the table a plane. The world is scaled x WORLD_SCALE (Bullet's convex
margin leaves a ~1 mm gap per contact at 1:1 and ~0.05 mm at x20). Volumes are untouched (rigid motion).

Modes (flags of `--plating`, `natural` = all of them with the mixture in NATURAL):
    orient   random 3D orientation restricted to the stable resting poses of the scan's convex hull
             (trimesh stable poses, probabilities from the quasi-static toppling model), else the capture pose
    contact  items are slid together on the dish to a gap drawn from CONTACT_GAP (0 = touching, 0.3-1 mm, tail to 6 mm)
    lean     a tilted item (25-60 deg) is slid against a neighbour and released: it may keep leaning or fall flat
    stack    an item is dropped on a neighbour so that a bounded share of its footprint lies on it (STACK_OVERLAP)
    pile     the copies of a small food are dropped one after another at one spot with random orientations
    rim      an item is dropped on the dish wall / plate rim
Nothing is forced to a final state: every item is simulated to rest and what it ends up doing is measured
afterwards (synth.plating_metrics). Items go in largest first; a failed mode falls back to a free spot.

    plan_items      the items of a spec -> geometry (parts, samples, centre of mass, stable poses)
    settle_scene    spec in, spec out (matrix_world, spec["plating"], spec["physics"] with the rest check)
"""
from __future__ import annotations

import json
import math
import os
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .mesh_place import REST_META_KEYS, rest_report, surface_samples  # noqa: F401  (REST_META_KEYS re-exported)

WORLD_SCALE = 20.0
GRID_MM = 1.5                           # height-map cell
HF_STRIDE = 4                           # the physics height field is every 4th cell (6 mm): Bullet cost grows with triangles per part box
SAMPLE_MM = 2.0                         # surface sample spacing of the convex parts
FRICTION = 0.78                         # per body; Bullet multiplies the two -> 0.6, the MPM dish friction
HULL_DIRS = 150                         # vertices kept per convex part (extreme points in this many directions; ~0.3 mm radius error, 3x faster than 400)
MODES = ("orient", "contact", "lean", "stack", "pile", "rim")
DT = 1.0 / 480.0

# mixture of `--plating natural`
NATURAL = {
    "p_capture": 0.30,                  # P(an item keeps its capture pose, yaw only) when `orient` is on
    "mode_p": {"free": 0.20, "contact": 0.30, "lean": 0.15, "stack": 0.15, "rim": 0.20},
    "pile_p": 0.50,                     # P(a group of >= 2 small copies is poured as a pile)
    "max_flip_deg": 105.0,              # the scan's up axis may not point further than this from world up (None: any): scan undersides are dark / unseen (docs/PLATING.md)
}
HEAPED = {                              # `--plating heaped`: a dose-response arm, piled and stacked much more than NATURAL
    "p_capture": 0.15,
    "mode_p": {"free": 0.05, "contact": 0.20, "lean": 0.15, "stack": 0.45, "rim": 0.15},
    "pile_p": 0.90,
    "max_flip_deg": 105.0,
}
CONTACT_GAP = {"p0": 0.40, "p_sub": 0.30, "exp_mean_mm": 2.0, "max_mm": 6.0}   # 0 / U(0.3, 1) / exponential tail, mm
LEAN_DEG = (25.0, 60.0)
STACK_OVERLAP = (0.25, 0.80)            # share of the item's footprint that lies over its support
FREE_MARGIN_MM = (3.0, 10.0)
MAX_OVER_RIM_MM = 10.0                  # an item may stand this far above a bowl's rim
PROBE_DRIFT_MM, PROBE_ROT_DEG = 0.5, 1.0     # the final probe's rest thresholds over its 0.5 s window (net): a creeping item (a few mm over seconds) must not pass
RESIM_S, RESIM_MM, RESIM_DEG = 3.0, 2.0, 5.0     # gate: a fresh rebuild of the written poses (dt/2, no damping) may not move any item more than this in RESIM_S seconds
PROBE_ROUNDS = 3                        # final rest probes of 2 s (0.5 s measurement window); the scene is flagged not-at-rest when the last one still moves
MAX_ATTEMPTS = 4                        # whole-scene re-draws when an item leaves the dish / does not rest
PILE_MAX_SIZE_M = 0.075                 # a food is poured only when its longest side is below this


@dataclass
class PlatingConfig:
    flags: tuple = ()                   # subset of MODES
    p_scene: float = 1.0                # share of scenes that are plated (the rest stay tidy / MPM): decided per scene id
    mixture: dict = field(default_factory=lambda: json.loads(json.dumps(NATURAL)))

    @property
    def on(self) -> bool:
        return bool(self.flags)

    def to_json(self) -> dict:
        return {"flags": list(self.flags), "p_scene": self.p_scene, "mixture": self.mixture}


def parse(spec: str | None) -> PlatingConfig:
    """'' / 'none' / None -> off; 'natural' -> all modes; 'heaped' -> all modes with the HEAPED mixture (more stacking and piling); 'orient,contact' or 'natural:-rim,-pile' -> a subset; a trailing '@0.5' plates only that
    share of the scenes (decided from the scene id: `selected`)."""
    if not spec or spec.lower() in ("none", "off", "0"):
        return PlatingConfig(())
    s = spec.lower().strip()
    p = 1.0
    if "@" in s:
        s, _, ps = s.rpartition("@")
        p = float(ps)
        if not 0.0 < p <= 1.0:
            raise ValueError(f"plating share must be in (0, 1], got {ps!r}")
    base, _, rest = s.partition(":")
    if base in ("natural", "heaped"):
        flags = list(MODES)
        for tok in [t.strip() for t in rest.split(",") if t.strip()]:
            if tok.startswith("-"):
                if tok[1:] not in MODES:
                    raise ValueError(f"unknown plating mode {tok[1:]!r}; known: {', '.join(MODES)}")
                flags = [f for f in flags if f != tok[1:]]
        return PlatingConfig(tuple(flags), p_scene=p, mixture=json.loads(json.dumps(HEAPED if base == "heaped" else NATURAL)))
    flags = [t.strip() for t in s.split(",") if t.strip()]
    bad = [f for f in flags if f not in MODES]
    if bad:
        raise ValueError(f"unknown plating mode {bad[0]!r}; known: {', '.join(MODES)} (or 'natural')")
    return PlatingConfig(tuple(f for f in MODES if f in flags), p_scene=p)


def selected(cfg: PlatingConfig, scene_id: str) -> bool:
    """Is this scene plated? Always when p_scene = 1; else a fixed coin per scene id (so a re-run or the second arm of a pair agrees)."""
    return cfg.on and (cfg.p_scene >= 1.0 or float(np.random.default_rng([zlib.crc32(scene_id.encode()), 17]).random()) < cfg.p_scene)


# ---- small geometry helpers ---------------------------------------------------------------------------

def euler_xyz(e) -> np.ndarray:
    cx, cy, cz = np.cos(e)
    sx, sy, sz = np.sin(e)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def rot_axis(axis, ang: float) -> np.ndarray:
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def rot_z(yaw: float) -> np.ndarray:
    return rot_axis([0, 0, 1], yaw)


def _fib_dirs(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


_DIRS = _fib_dirs(HULL_DIRS)


def reduce_part(V: np.ndarray, n_dirs: int = HULL_DIRS) -> np.ndarray | None:
    """Hull vertices of one convex part, thinned to the extreme points of n_dirs directions (< 0.3 % of the radius error)."""
    from scipy.spatial import ConvexHull
    V = np.asarray(V, float)
    if len(V) < 4:
        return None
    try:
        hv = V[ConvexHull(V).vertices]
    except Exception:  # noqa: BLE001  flat / degenerate part
        return None
    if len(hv) > n_dirs:
        D = _DIRS if n_dirs == HULL_DIRS else _fib_dirs(n_dirs)
        hv = hv[np.unique(np.argmax(hv @ D.T, axis=0))]
        if len(hv) < 4:
            return None
    return hv


def load_parts(path: str | Path) -> list[np.ndarray]:
    z = np.load(path)
    parts = np.split(z["V"].astype(np.float64), np.cumsum(z["n"])[:-1])
    out = [reduce_part(q) for q in parts]
    return [q for q in out if q is not None]


@dataclass
class ItemGeom:
    """One scan at its serving scale. Local frame: the collision cache's (= Blender import, capture pose), origin at the
    centre of mass `com` (unscaled coordinates of the cache). Everything below is scaled and centred on the CoM."""
    parts: list            # convex vertex sets (n_i, 3), scaled, CoM-centred
    vols: np.ndarray       # hull volume of each part (m^3)
    cents: np.ndarray      # centroid of each part, CoM-centred
    com_local: np.ndarray  # CoM in the unscaled cache frame
    scale: float           # to_m * scale
    samples: np.ndarray    # surface samples of the part hulls, scaled, CoM-centred
    mass_kg: float
    poses: list = field(default_factory=list)   # [(R 3x3, probability)] stable resting poses
    radius: float = 0.0    # max |sample|
    flip_ok: bool = False  # the scan's underside is as presentable as its top (eval.plating_underside): this item may rest upside down


def _hull_vol_centroid(V: np.ndarray) -> tuple[float, np.ndarray]:
    from scipy.spatial import ConvexHull
    h = ConvexHull(V)
    c0 = V.mean(0)
    A, B, C = V[h.simplices[:, 0]], V[h.simplices[:, 1]], V[h.simplices[:, 2]]
    v = np.abs(np.einsum("ij,ij->i", A - c0, np.cross(B - c0, C - c0))) / 6.0
    cen = ((A + B + C + c0) / 4.0 * v[:, None]).sum(0) / max(v.sum(), 1e-30)
    return float(v.sum()), cen


def stable_poses(parts_local: list[np.ndarray], com: np.ndarray, min_prob: float = 0.02) -> list[tuple[np.ndarray, float]]:
    """Stable resting poses of the convex hull of the parts about `com` (same frame): [(R, p)], p summing to 1.
    R maps cache-frame vectors to world (z up); trimesh's quasi-static toppling model gives p."""
    import trimesh
    V = np.concatenate(parts_local)
    hv = reduce_part(V, 600)
    if hv is None:
        return [(np.eye(3), 1.0)]
    hull = trimesh.convex.convex_hull(hv)
    T, p = trimesh.poses.compute_stable_poses(hull, center_mass=np.asarray(com, float), sigma=0.0, n_samples=1, threshold=0.0)
    keep = [(np.asarray(t[:3, :3], float), float(q)) for t, q in zip(T, p) if q >= min_prob]
    if not keep:
        return [(np.eye(3), 1.0)]
    s = sum(q for _, q in keep)
    return [(R, q / s) for R, q in keep]


_GEOM_CACHE: dict = {}
_FLIP_OK: set | None = None


def _flip_ok_ids() -> set:
    """Asset ids whose underside may face up: json list in $PLATING_FLIP_OK (written by eval.plating_underside --flip-ok-dE); none when unset."""
    global _FLIP_OK
    if _FLIP_OK is None:
        p = os.environ.get("PLATING_FLIP_OK")
        _FLIP_OK = set(json.loads(Path(p).read_text())) if p and Path(p).exists() else set()
    return _FLIP_OK




def item_geom(it: dict, spacing: float = SAMPLE_MM * 1e-3, rng=None, pose_cache: Path | None = None) -> ItemGeom:
    """Geometry of a spec item from its CoACD parts (it['collision']); cached per (asset, scale)."""
    key = (it.get("asset_id"), float(it["scale"]), it.get("collision"))
    if key in _GEOM_CACHE:
        return _GEOM_CACHE[key]
    parts = load_parts(it["collision"])
    vc = [_hull_vol_centroid(q) for q in parts]
    vols = np.array([v for v, _ in vc])
    cents = np.array([c for _, c in vc])
    com = (cents * vols[:, None]).sum(0) / vols.sum()
    s = float(it["to_m"]) * float(it["scale"])
    rng = rng or np.random.default_rng(0)
    pts = []
    from scipy.spatial import ConvexHull
    for q in parts:
        qs = (q - com) * s
        F = ConvexHull(qs).simplices
        pts.append(surface_samples(qs, F, rng, spacing))
    samples = np.concatenate(pts)
    poses = None
    pc = None
    if pose_cache is not None and it.get("asset_id"):
        pc = Path(pose_cache) / f"{it['asset_id']}.poses.npz"
        if pc.exists():
            z = np.load(pc)
            poses = [(R, float(p)) for R, p in zip(z["R"], z["p"])]
    if poses is None:
        poses = stable_poses([q - 0 for q in parts], com)
        if pc is not None:
            try:
                pc.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(pc, R=np.array([R for R, _ in poses]), p=np.array([p for _, p in poses]))
            except OSError:
                pass
    mass_g = float(it.get("mass_g") or it["volume_ml"])
    g = ItemGeom(parts=[(q - com) * s for q in parts], vols=vols * s ** 3, cents=(cents - com) * s, com_local=com, scale=s,
                 samples=samples, mass_kg=mass_g / 1000.0, poses=poses, radius=float(np.linalg.norm(samples, axis=1).max()),
                 flip_ok=it.get("asset_id") in _flip_ok_ids())
    _GEOM_CACHE[key] = g
    return g


# ---- height maps -----------------------------------------------------------------------------------------

class Grid:
    def __init__(self, half: float, g: float = GRID_MM * 1e-3):
        self.g = g
        self.n = int(math.ceil(2 * half / g)) + 1
        self.o = -half

    def ij(self, xy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        i = np.clip(np.round((xy[:, 0] - self.o) / self.g).astype(int), 0, self.n - 1)
        j = np.clip(np.round((xy[:, 1] - self.o) / self.g).astype(int), 0, self.n - 1)
        return i, j

    def coords(self) -> np.ndarray:
        x = self.o + np.arange(self.n) * self.g
        X, Y = np.meshgrid(x, x, indexing="ij")
        return np.stack([X.ravel(), Y.ravel()], 1)

    def splat_max(self, H: np.ndarray, P: np.ndarray) -> None:
        i, j = self.ij(P[:, :2])
        np.maximum.at(H, (i, j), P[:, 2])

    def lookup(self, H: np.ndarray, xy: np.ndarray) -> np.ndarray:
        i, j = self.ij(xy)
        return H[i, j]


# ---- the physics world --------------------------------------------------------------------------------

class World:
    """pybullet DIRECT world, lengths x WORLD_SCALE. Bodies are ItemGeom multibodies at CoM poses (world metres)."""

    def __init__(self, dish_V: np.ndarray, dish_F: np.ndarray, rng: np.random.Generator, half: float):
        from pybullet_utils import bullet_client
        import pybullet as p
        self.p = p
        self.b = bullet_client.BulletClient(connection_mode=p.DIRECT)
        W = WORLD_SCALE
        self.W = W
        self.rng = rng
        self.b.setGravity(0, 0, -9.81 * W)
        self.b.setPhysicsEngineParameter(fixedTimeStep=DT, numSolverIterations=120, numSubSteps=0, erp=0.2, contactERP=0.2)
        plane = self.b.createMultiBody(0, self.b.createCollisionShape(p.GEOM_PLANE))
        self.b.changeDynamics(plane, -1, lateralFriction=FRICTION)
        sh = self.b.createCollisionShape(p.GEOM_MESH, vertices=(dish_V * W).tolist(), indices=dish_F.ravel().tolist(),
                                         flags=p.GEOM_FORCE_CONCAVE_TRIMESH)
        self.dish = self.b.createMultiBody(0, sh)
        self.ids: list[int] = []
        self.geoms: list[ItemGeom] = []
        self.grid = Grid(half)
        self.H_dish = self._dish_heights()          # exact ray-cast heights of the container mesh ...
        self.b.removeBody(self.dish)                # ... then a height field of them: ~20x faster than the concave mesh
        Hc = self.H_dish[::HF_STRIDE, ::HF_STRIDE]
        n, g = Hc.shape[0], self.grid.g * HF_STRIDE
        hf = self.b.createCollisionShape(p.GEOM_HEIGHTFIELD, meshScale=[g * W, g * W, 1], heightfieldTextureScaling=n / 2,
                                         heightfieldData=(Hc * W).ravel().tolist(), numHeightfieldRows=n, numHeightfieldColumns=n)
        self.dish = self.b.createMultiBody(0, hf, basePosition=[0, 0, 0.5 * (Hc.min() + Hc.max()) * W])
        self.b.changeDynamics(self.dish, -1, lateralFriction=FRICTION)
        self.pose: list[tuple[np.ndarray, np.ndarray]] = []     # settled (centre, R) per body

    def close(self) -> None:
        try:
            self.b.disconnect()
        except Exception:  # noqa: BLE001
            pass

    def _dish_heights(self) -> np.ndarray:
        pts = self.grid.coords()
        W = self.W
        top = 0.5 * W
        out = np.zeros(len(pts))
        for k in range(0, len(pts), 15000):
            ch = pts[k:k + 15000]
            frm = np.c_[ch * W, np.full(len(ch), top)]
            to = np.c_[ch * W, np.full(len(ch), -0.01)]
            r = self.b.rayTestBatch(frm.tolist(), to.tolist())
            out[k:k + len(ch)] = [max(h[3][2] / W, 0.0) if h[0] >= 0 else 0.0 for h in r]
        return out.reshape(self.grid.n, self.grid.n)

    def add(self, geom: ItemGeom, centre: np.ndarray, R: np.ndarray, damping: float = 0.5) -> int:
        p, b, W = self.p, self.b, self.W
        shapes, pos = [], []
        for q, c in zip(geom.parts, geom.cents):
            shapes.append(b.createCollisionShape(p.GEOM_MESH, vertices=((q - c) * W).tolist()))
            pos.append((c * W).tolist())
        n = len(shapes)
        base = b.createCollisionShape(p.GEOM_SPHERE, radius=1e-3 * W)
        m = geom.mass_kg * geom.vols / geom.vols.sum()
        quat = _quat(R)
        uid = b.createMultiBody(
            baseMass=1e-6, baseCollisionShapeIndex=base, basePosition=(np.asarray(centre) * W).tolist(), baseOrientation=quat,
            linkMasses=m.tolist(), linkCollisionShapeIndices=shapes, linkVisualShapeIndices=[-1] * n, linkPositions=pos,
            linkOrientations=[[0, 0, 0, 1]] * n, linkInertialFramePositions=[[0, 0, 0]] * n,
            linkInertialFrameOrientations=[[0, 0, 0, 1]] * n, linkParentIndices=[0] * n, linkJointTypes=[p.JOINT_FIXED] * n,
            linkJointAxis=[[0, 0, 1]] * n)
        b.changeDynamics(uid, -1, lateralFriction=FRICTION, linearDamping=damping, angularDamping=damping, restitution=0.0,
                         rollingFriction=0.002, spinningFriction=0.004)
        for k in range(n):
            b.changeDynamics(uid, k, lateralFriction=FRICTION, restitution=0.0, rollingFriction=0.002, spinningFriction=0.004)
        self.ids.append(uid)
        self.geoms.append(geom)
        self.pose.append((np.asarray(centre, float), np.asarray(R, float)))
        return len(self.ids) - 1

    def set_pose(self, k: int, centre: np.ndarray, R: np.ndarray) -> None:
        self.b.resetBasePositionAndOrientation(self.ids[k], (np.asarray(centre) * self.W).tolist(), _quat(R))
        self.b.resetBaseVelocity(self.ids[k], [0, 0, 0], [0, 0, 0])
        self.pose[k] = (np.asarray(centre, float), np.asarray(R, float))

    def read(self, k: int) -> tuple[np.ndarray, np.ndarray]:
        pos, q = self.b.getBasePositionAndOrientation(self.ids[k])
        return np.array(pos) / self.W, np.array(self.b.getMatrixFromQuaternion(q)).reshape(3, 3)

    def velocities(self, k: int) -> tuple[np.ndarray, np.ndarray]:
        v, w = self.b.getBaseVelocity(self.ids[k])
        return np.array(v) / self.W, np.array(w)

    def damping(self, k: int, d: float) -> None:
        self.b.changeDynamics(self.ids[k], -1, linearDamping=d, angularDamping=d)

    def step(self, n: int = 1) -> None:
        for _ in range(n):
            self.b.stepSimulation()

    def sync(self) -> None:
        self.pose = [self.read(k) for k in range(len(self.ids))]

    def world_samples(self, k: int, pose=None) -> np.ndarray:
        c, R = pose if pose is not None else self.pose[k]
        return self.geoms[k].samples @ R.T + c

    def items_top(self, exclude: int | None = None) -> np.ndarray:
        H = np.full((self.grid.n, self.grid.n), -np.inf)
        for k in range(len(self.ids)):
            if k != exclude:
                self.grid.splat_max(H, self.world_samples(k))
        return H

    def settle(self, k: int, max_s: float = 2.5, quiet_s: float = 0.15, v_tol: float = 0.003, w_tol: float = 0.25) -> float:
        """Step until body k and everything else is quiet for quiet_s (or max_s). Returns the simulated seconds."""
        t = quiet = 0.0
        n_chunk = 12
        while t < max_s:
            self.step(n_chunk)
            t += n_chunk * DT
            vmax = wmax = 0.0
            for j in range(len(self.ids)):
                v, w = self.velocities(j)
                vmax, wmax = max(vmax, float(np.linalg.norm(v))), max(wmax, float(np.linalg.norm(w)))
            quiet = quiet + n_chunk * DT if (vmax < v_tol and wmax < w_tol) else 0.0
            if quiet >= quiet_s:
                break
        self.sync()
        return t


def _quat(R: np.ndarray) -> list:
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(R).as_quat().tolist()


# ---- placement geometry ------------------------------------------------------------------------------

def lowered_z(geom: ItemGeom, R: np.ndarray, xy: np.ndarray, grid: Grid, H: np.ndarray) -> float:
    """CoM height at which the item (pose R) rests on height map H at xy: max over its samples of H - z_sample."""
    rel = geom.samples @ R.T
    h = grid.lookup(H, rel[:, :2] + xy)
    ok = np.isfinite(h)
    return float(np.max(h[ok] - rel[ok, 2])) if ok.any() else 0.0


def gap_draw(rng: np.random.Generator, cfg: dict = CONTACT_GAP) -> float:
    """Contact gap target (m): 0 (touching) with p0, U(0.3, 1) mm with p_sub, else exponential tail capped at max_mm."""
    u = rng.random()
    if u < cfg["p0"]:
        return 0.0
    if u < cfg["p0"] + cfg["p_sub"]:
        return float(rng.uniform(0.3, 1.0)) * 1e-3
    return float(min(1.0 + rng.exponential(cfg["exp_mean_mm"]), cfg["max_mm"])) * 1e-3


class Placer:
    def __init__(self, world: World, cfg: PlatingConfig, rng: np.random.Generator, container: dict, log=print):
        self.w, self.cfg, self.rng, self.log = world, cfg, rng, log
        self.cont = container
        mf = cfg.mixture.get("max_flip_deg")
        self.cos_flip = math.cos(math.radians(mf)) if mf is not None else -2.0       # scan-up z of a pose must be >= this
        self.R_out = float(container["R"]) + float(container.get("rim_w", 0.0))
        self.kind = container["kind"]
        gr, Hd = world.grid, world.H_dish
        rr = np.hypot(*gr.coords().T).reshape(gr.n, gr.n)
        c0 = gr.n // 2
        self.z0 = float(Hd[c0, c0])
        self.rr = rr
        self.rim_h = float(container.get("H", 0.0))
        self.lim_r = self.R_out * (0.98 if self.kind == "plate" else 0.9)
        # radius where the dish wall starts to rise: first radius whose (angle-averaged) height is clearly above the floor
        th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        rs = np.arange(0.0, self.R_out, 0.002)
        prof = np.array([[Hd[np.clip(c0 + int(round(r * np.cos(t) / gr.g)), 0, gr.n - 1), np.clip(c0 + int(round(r * np.sin(t) / gr.g)), 0, gr.n - 1)]
                          for r in rs] for t in th]).mean(0)
        thr = self.z0 + (0.008 if self.kind == "plate" else 0.020)
        above = np.flatnonzero(prof > thr)
        self.wall_r = float(rs[above[0]]) if len(above) else self.lim_r

    def _cos(self, geom: ItemGeom) -> float:
        return -2.0 if geom.flip_ok else self.cos_flip

    # -- pieces
    def pose_for(self, geom: ItemGeom, capture_p: float, yaw: float | None = None, random3d: bool = False) -> tuple[np.ndarray, int]:
        rng = self.rng
        yaw = float(rng.uniform(0, 2 * np.pi)) if yaw is None else yaw
        if random3d:
            from scipy.spatial.transform import Rotation
            for _ in range(50):
                R = Rotation.random(random_state=int(rng.integers(2 ** 31))).as_matrix()
                if R[2, 2] >= self._cos(geom):
                    return R, -2
            return rot_z(yaw), -1
        if "orient" in self.cfg.flags and rng.random() >= capture_p:
            ok = [k for k, (R, _) in enumerate(geom.poses) if R[2, 2] >= self._cos(geom)]
            if ok:
                ps = np.array([geom.poses[k][1] for k in ok])
                k = ok[int(rng.choice(len(ok), p=ps / ps.sum()))]
                return rot_z(yaw) @ geom.poses[k][0], k
        return rot_z(yaw), -1

    def dist_to_items(self, pts: np.ndarray, exclude: int | None = None) -> float:
        from scipy.spatial import cKDTree
        P = [self.w.world_samples(k) for k in range(len(self.w.ids)) if k != exclude]
        if not P:
            return np.inf
        return float(cKDTree(np.concatenate(P)).query(pts, k=1)[0].min())

    def _valid_site(self, geom, R, xy, H, slope_tol: float) -> float | None:
        """CoM z when the item stands at xy on H within the dish rules, else None."""
        rel = geom.samples @ R.T
        P = rel[:, :2] + xy
        rho = np.hypot(P[:, 0], P[:, 1])
        if rho.max() > self.lim_r:
            return None
        z = lowered_z(geom, R, xy, self.w.grid, H)
        under = self.w.grid.lookup(self.w.H_dish, P)
        if under.max() - self.z0 > slope_tol:
            return None
        if self.kind == "bowl" and z + rel[:, 2].max() > self.rim_h + MAX_OVER_RIM_MM * 1e-3:
            return None
        return z

    # -- modes
    def free(self, geom, R, tries: int = 150, margin: float | None = None, sigma: float | None = None) -> tuple[np.ndarray, float] | None:
        """A free spot: uniform over the dish, or Gaussian round the dish centre with spread `sigma` (a crowded layout's seed item)."""
        rng = self.rng
        margin = float(rng.uniform(*FREE_MARGIN_MM)) * 1e-3 if margin is None else margin
        rad = float(np.linalg.norm((geom.samples @ R.T)[:, :2], axis=1).max())
        for _ in range(tries):
            if sigma is not None:
                xy = rng.normal(0.0, sigma, 2)
            else:
                r = max(self.lim_r - rad, 0.0) * math.sqrt(rng.random())
                a = rng.uniform(0, 2 * np.pi)
                xy = np.array([r * math.cos(a), r * math.sin(a)])
            z = self._valid_site(geom, R, xy, self.w.H_dish, 0.018 if self.kind == "plate" else 0.035)
            if z is None:
                continue
            if self.dist_to_items(geom.samples @ R.T + np.r_[xy, z]) < margin:
                continue
            return xy, z
        return None

    def _approach(self, geom, R, aim: np.ndarray, u: np.ndarray, gap: float, slope: float) -> tuple[np.ndarray, float] | None:
        """Slide the item along the dish from far away on the side u (unit xy) towards `aim` (an xy on a settled item) until
        its nearest surface sample is `gap` from the settled items' samples. Coarse march (every 5th sample, 4 mm steps), then
        a 1 mm march and a bisection on all samples. Returns (xy, z) or None."""
        from scipy.spatial import cKDTree
        S = np.concatenate([self.w.world_samples(k) for k in range(len(self.w.ids))])
        tree = cKDTree(S)
        rel = geom.samples @ R.T
        relc = rel[::5]
        rad = float(np.linalg.norm(rel[:, :2], axis=1).max())

        def at(t, coarse=False):
            xy = aim + u * t
            z = lowered_z(geom, R, xy, self.w.grid, self.w.H_dish)
            X = (relc if coarse else rel) + np.r_[xy, z]
            return float(tree.query(X, k=1)[0].min())

        r_j = float(np.linalg.norm(S[:, :2] - aim, axis=1).max())          # the farthest settled sample from the aim point
        t_far = rad + r_j + 0.02
        t = t_far
        if at(t, True) <= gap + 0.006:
            return None
        while t > 0 and at(t, True) > 0.008:
            t -= 0.004
        t = min(t + 0.004, t_far)
        hit = None
        while t > 0:
            if at(max(t - 0.001, 0.0)) <= gap:
                hit = (max(t - 0.001, 0.0), t)
                break
            t -= 0.001
        if hit is None:
            return None
        lo, hi = hit                                       # d(lo) <= gap < d(hi)
        for _ in range(8):
            mid = 0.5 * (lo + hi)
            if at(mid) <= gap:
                lo = mid
            else:
                hi = mid
        xy = aim + u * hi
        z = self._valid_site(geom, R, xy, self.w.H_dish, slope)
        return (xy, z) if z is not None else None

    def _slide(self, geom, R, aim: np.ndarray, gap: float, tries: int = 8) -> tuple[np.ndarray, float] | None:
        slope = 0.018 if self.kind == "plate" else 0.035
        rad = float(np.linalg.norm((geom.samples @ R.T)[:, :2], axis=1).max())
        for _ in range(tries * 6):                         # cheap pre-filter: the contact site (~one item radius off) must lie on the dish
            a = self.rng.uniform(0, 2 * np.pi)
            u = np.array([math.cos(a), math.sin(a)])
            if np.hypot(*(aim + u * rad)) > self.lim_r - 0.4 * rad:
                continue
            r = self._approach(geom, R, aim, u, gap, slope)
            tries -= 1
            if r is not None:
                return r
            if tries <= 0:
                break
        return None

    def contact(self, geom, R, gap: float) -> tuple[np.ndarray, float] | None:
        rng = self.rng
        j = int(rng.integers(len(self.w.ids)))
        S = self.w.world_samples(j)
        low = S[S[:, 2] < S[:, 2].min() + 0.02]
        q = low[int(rng.integers(len(low)))] if len(low) else S[int(rng.integers(len(S)))]
        return self._slide(geom, R, q[:2], gap)

    def lean(self, geom, R0) -> tuple[np.ndarray, np.ndarray, float] | None:
        """Tilted item slid against a tall-ish neighbour. Returns (xy, z, R) (R tilted)."""
        rng = self.rng
        tall = [k for k in range(len(self.w.ids)) if np.ptp(self.w.world_samples(k)[:, 2]) > 0.015]
        if not tall:
            return None
        for _ in range(12):
            j = int(rng.choice(tall))
            S = self.w.world_samples(j)
            q = S[int(rng.integers(len(S)))]
            ang = math.radians(float(rng.uniform(*LEAN_DEG)))
            a = rng.uniform(0, 2 * np.pi)
            v = np.array([math.cos(a), math.sin(a), 0.0])          # direction the top leans to = towards the neighbour
            R = rot_axis(np.cross([0, 0, 1], v), ang) @ R0
            if R[2, 2] < self._cos(geom):
                continue
            # slide along -v... the item approaches from the side opposite to v
            xy_z = self._approach(geom, R, q[:2], -v[:2], 0.0003, 0.035)
            if xy_z is not None:
                return xy_z[0], xy_z[1], R, math.degrees(ang)
        return None

    def stack(self, geom, R, tries: int = 60) -> tuple[np.ndarray, float, float] | None:
        """Drop spot such that a share of the footprint in STACK_OVERLAP lies over a settled item. (xy, z, share)."""
        rng = self.rng
        gr = self.w.grid
        n = len(self.w.ids)
        rel = geom.samples @ R.T
        fp_i, fp_j = gr.ij(rel[:, :2] + 0.0)
        # footprint mask relative to the grid centre
        mask_rel = np.stack([fp_i - gr.ij(np.zeros((1, 2)))[0][0], fp_j - gr.ij(np.zeros((1, 2)))[1][0]], 1)
        mask_rel = np.unique(mask_rel, axis=0)
        for _ in range(tries):
            j = int(rng.integers(n))
            Sj = self.w.world_samples(j)
            if np.ptp(Sj[:, :2], axis=0).max() < 0.5 * float(np.ptp(rel[:, :2], axis=0).max()):
                continue                                   # a support much smaller than the item is not a support
            ci, cj = gr.ij(Sj[:, :2])
            occ = np.zeros((gr.n, gr.n), bool)
            occ[ci, cj] = True
            from scipy import ndimage as ndi
            occ = ndi.binary_closing(occ, np.ones((5, 5), bool))
            target = float(rng.uniform(*STACK_OVERLAP))
            cen = Sj[:, :2].mean(0)
            a = rng.uniform(0, 2 * np.pi)
            u = np.array([math.cos(a), math.sin(a)])
            best = None
            for dlt in np.arange(0.0, 0.12, 0.004):
                xy = cen + u * dlt
                i0, j0 = gr.ij(xy[None])
                idx = mask_rel + np.array([i0[0], j0[0]])
                idx = np.clip(idx, 0, gr.n - 1)
                share = float(occ[idx[:, 0], idx[:, 1]].mean())
                err = abs(share - target)
                if best is None or err < best[0]:
                    best = (err, xy, share)
            if best is None or best[0] > 0.12:
                continue
            xy, share = best[1], best[2]
            H = np.maximum(self.w.H_dish, self.w.items_top())
            z = self._valid_site(geom, R, xy, H, 0.06)
            if z is None:
                continue
            return xy, z, share
        return None

    def rim(self, geom, R, tries: int = 80) -> tuple[np.ndarray, float] | None:
        rng = self.rng
        rad = float(np.linalg.norm((geom.samples @ R.T)[:, :2], axis=1).max())
        for _ in range(tries):
            a = rng.uniform(0, 2 * np.pi)
            rho = self.wall_r - rng.uniform(-0.2, 0.7) * rad
            xy = rho * np.array([math.cos(a), math.sin(a)])
            H = np.maximum(self.w.H_dish, self.w.items_top())
            z = self._valid_site(geom, R, xy, H, 0.035 if self.kind == "plate" else 0.05)
            if z is None:
                continue
            if self.dist_to_items(geom.samples @ R.T + np.r_[xy, z]) < 0.002:
                continue
            return xy, z
        return None

    def pile_spot(self, geom_r: float, n: int) -> np.ndarray | None:
        rng = self.rng
        for _ in range(60):
            r = max(self.lim_r - 2.2 * geom_r * math.sqrt(n), 0.0) * math.sqrt(rng.random())
            a = rng.uniform(0, 2 * np.pi)
            xy = np.array([r * math.cos(a), r * math.sin(a)])
            if self.dist_to_items(np.c_[xy[None], [[self.z0 + 0.01]]]) > 2.5 * geom_r or not self.w.ids:
                return xy
        return None


# ---- the scene ------------------------------------------------------------------------------------------

def _order(items: list[dict], geoms: list[ItemGeom]) -> list[int]:
    return sorted(range(len(items)), key=lambda i: -float(items[i]["volume_ml"]))


def _contacts(world: World) -> dict:
    """Per item: dish contact force and item contacts from Bullet (the parts' contact manifold)."""
    out = {}
    b = world.b
    for k, uid in enumerate(world.ids):
        d = {"dish_fz": 0.0, "dish_f": 0.0, "items": {}}
        for cp in b.getContactPoints(bodyA=uid):
            other, f, n = cp[2], cp[9], np.array(cp[7])
            F = f * n                                  # force on A (normalOnB points B -> A)
            if other == world.dish or other == 0:
                d["dish_fz"] += float(F[2])
                d["dish_f"] += float(f)
            elif other in world.ids:
                j = world.ids.index(other)
                e = d["items"].setdefault(j, {"f": 0.0, "fz": 0.0})
                e["f"] += float(f)
                e["fz"] += float(F[2])
        out[k] = d
    return out


def _side_rng(scene_id: str, attempt: int, extra: int = 11) -> np.random.Generator:
    return np.random.default_rng([zlib.crc32(scene_id.encode()), extra, attempt])


def _dish_arrays(spec: dict, scene_dir: Path) -> tuple[np.ndarray, np.ndarray]:
    c = spec["container"]
    if c.get("asset"):
        raise NotImplementedError("plating needs a procedural dish (container.npz); scanned dishes are not supported")
    z = np.load(Path(scene_dir) / c["mesh"])
    return z["V"].astype(np.float64), z["F"].astype(np.int64)


def settle_scene(spec: dict, scene_dir: Path, cfg: PlatingConfig, scene_id: str | None = None, log=print,
                 pose_cache: Path | None = None) -> dict:
    """Re-plate the mesh-only spec's items and write their rest poses (`matrix_world`, dynamic False) and
    `spec["plating"]`, `spec["physics"]` (engine bullet_plating, with the rest check in mesh_place.rest_report form).
    Raises RuntimeError when no attempt gives a valid scene (batch re-draws)."""
    sid = scene_id or spec.get("scene_id", "s0")
    scene_dir = Path(scene_dir)
    if pose_cache is None and os.environ.get("PLATING_POSE_CACHE"):        # per-asset stable poses cached by eval.plating_prep
        pose_cache = Path(os.environ["PLATING_POSE_CACHE"])
    items = [it for it in spec["items"] if it["dynamic"]]
    assert items and all(it.get("collision") for it in items), "plating needs the CoACD parts of every item (it['collision'])"
    dish_V, dish_F = _dish_arrays(spec, scene_dir)
    last_err = "no attempt"
    for attempt in range(MAX_ATTEMPTS):
        rng = _side_rng(sid, attempt)
        geoms = [item_geom(it, rng=np.random.default_rng(0), pose_cache=pose_cache) for it in items]
        half = float(spec["container"]["R"] + spec["container"].get("rim_w", 0.0)) + 0.05
        world = World(dish_V, dish_F, rng, half)
        try:
            rec = _place_all(spec, items, geoms, world, cfg, rng, log)
            ok, why = _validate(spec, items, geoms, world, rec, cfg.mixture.get("max_flip_deg"))
            if ok:
                _write(spec, items, geoms, world, cfg, rec, attempt, log)
                chk = verify_rest(spec, scene_dir, seconds=RESIM_S)        # fresh world from the written poses, halved time step, no damping
                moved_mm, moved_deg = max(chk["from_stored_mm"]), max(chk["from_stored_deg"])
                spec["plating"]["resim"] = {"seconds": RESIM_S, "max_move_mm": moved_mm, "max_rot_deg": moved_deg}
                if moved_mm <= RESIM_MM and moved_deg <= RESIM_DEG:
                    return spec
                why = f"pose not an equilibrium: an item moved {moved_mm:.1f} mm / {moved_deg:.1f} deg in a fresh {RESIM_S:.0f} s re-simulation"
            last_err = why
            log(f"[plating] {sid} attempt {attempt}: {why}")
        except _Unplaced as e:
            last_err = f"unplaced {e}"
            log(f"[plating] {sid} attempt {attempt}: {last_err}")
        finally:
            world.close()
    raise RuntimeError(f"plating failed after {MAX_ATTEMPTS} attempts: {last_err}")


class _Unplaced(Exception):
    pass


def _place_all(spec, items, geoms, world: World, cfg: PlatingConfig, rng, log) -> dict:
    pl = Placer(world, cfg, rng, spec["container"], log)
    order = _order(items, geoms)
    mix = cfg.mixture
    # piles: categories with >= 2 small copies
    cats: dict[str, list[int]] = {}
    for i in order:
        cats.setdefault(items[i]["category"], []).append(i)
    pile_of: dict[int, int] = {}
    if "pile" in cfg.flags:
        for cat, idx in cats.items():
            small = all(geoms[i].radius * 2 < PILE_MAX_SIZE_M for i in idx)
            if len(idx) >= 2 and small and rng.random() < mix["pile_p"]:
                for i in idx:
                    pile_of[i] = idx[0]
    modes = [m for m in ("free", "contact", "lean", "stack", "rim") if m == "free" or m in cfg.flags]
    pm = np.array([mix["mode_p"][m] for m in modes], float)
    crowded = ((spec.get("mesh_only") or {}).get("layout") == "crowded")
    if crowded and "contact" in modes:                  # a crowded stratum is a compact cluster by design: free spots become contacts (and the first item stays near the centre)
        pm[modes.index("contact")] += pm[modes.index("free")]
        pm[modes.index("free")] = 0.0
    pm = pm / pm.sum()
    rec: dict = {"items": {}, "order": order}
    body_of: dict[int, int] = {}
    pile_xy: dict[int, np.ndarray] = {}
    for n_done, i in enumerate(order):
        g = geoms[i]
        info = {"mode": None, "pose": None, "pose_prob": None, "gap_target_mm": None, "lean_deg": None, "stack_share": None}
        placed = None
        in_pile = i in pile_of
        if in_pile:
            lead = pile_of[i]
            if lead not in pile_xy:
                xy0 = pl.pile_spot(g.radius, len(cats[items[i]["category"]]))
                if xy0 is None:
                    xy0 = np.zeros(2)
                pile_xy[lead] = xy0
            R, pk = pl.pose_for(g, 0.0, random3d=True)
            xy = pile_xy[lead] + rng.normal(0, 0.55 * g.radius, 2)
            for _ in range(8):
                if np.hypot(*xy) + g.radius < pl.lim_r:
                    break
                xy *= 0.8
            H = np.maximum(world.H_dish, world.items_top())
            z = lowered_z(g, R, xy, world.grid, H) + rng.uniform(0.002, 0.012)
            placed = (xy, z, R)
            info.update(mode="pile", pose="random3d")
        elif n_done == 0:
            for _ in range(10):
                R, pk = pl.pose_for(g, mix["p_capture"])
                site = pl.free(g, R, margin=0.0, tries=600, sigma=0.012 if crowded else None) if not world.ids else None
                if site is not None:
                    break
            if site is None:                                  # the capture pose is what the tidy layout fitted
                R, pk = rot_z(float(rng.uniform(0, 2 * np.pi))), -1
                for _ in range(10):
                    site = pl.free(g, R, margin=0.0, tries=600, sigma=0.012 if crowded else None)
                    if site is not None:
                        break
                    R = rot_z(float(rng.uniform(0, 2 * np.pi)))
            if site is None:
                raise _Unplaced(items[i]["name"])
            placed = (site[0], site[1], R)
            info.update(mode="first", pose=pk, pose_prob=(g.poses[pk][1] if pk >= 0 else None))
        else:
            mode = str(rng.choice(modes, p=pm))
            for tries in range(3):
                R, pk = pl.pose_for(g, mix["p_capture"])
                site = None
                if mode == "contact":
                    gp = gap_draw(rng)
                    site = pl.contact(g, R, gp)
                    if site:
                        info.update(gap_target_mm=gp * 1e3)
                elif mode == "lean":
                    r_ = pl.lean(g, R)
                    if r_:
                        site = (r_[0], r_[1])
                        R = r_[2]
                        info.update(lean_deg=r_[3])
                elif mode == "stack":
                    r_ = pl.stack(g, R)
                    if r_:
                        site = (r_[0], r_[1])
                        info.update(stack_share=r_[2])
                elif mode == "rim":
                    site = pl.rim(g, R)
                else:
                    site = pl.free(g, R)
                if site is not None:
                    break
            if site is None:                                  # fall back: a free spot, the dish wall, the top of an item, the capture pose
                mode_fb = mode
                for fb in ("free", "rim", "stack", "capture"):
                    if fb == mode_fb:
                        continue
                    for _ in range(3):
                        R, pk = pl.pose_for(g, 1.0 if fb == "capture" else mix["p_capture"])
                        if fb == "free":
                            site = pl.free(g, R, margin=0.002)
                        elif fb == "rim":
                            site = pl.rim(g, R)
                        elif fb == "stack":
                            r_ = pl.stack(g, R)
                            site = (r_[0], r_[1]) if r_ else None
                            if r_:
                                info.update(stack_share=r_[2])
                        else:
                            site = pl.free(g, rot_z(float(rng.uniform(0, 2 * np.pi))), margin=0.001)
                            if site is not None:
                                R, pk = rot_z(float(rng.uniform(0, 2 * np.pi))), -1
                                site = pl.free(g, R, margin=0.001)
                        if site is not None:
                            break
                    if site is not None:
                        info["fell_back_from"] = mode_fb
                        mode = fb if fb in ("rim", "stack") else "free"
                        break
            if site is None:
                raise _Unplaced(items[i]["name"])
            placed = (site[0], site[1], R)
            info.update(mode=mode, pose=pk, pose_prob=(g.poses[pk][1] if pk >= 0 else None))
        xy, z, R = placed
        k = world.add(g, np.r_[xy, z + 0.0006], R, damping=0.5)
        body_of[i] = k
        t = world.settle(k)                                              # phase 1: damped (0.5), quiet at 3 mm/s
        for j in range(len(world.ids)):
            world.damping(j, 0.1)
        t += world.settle(k, max_s=1.5, quiet_s=0.2, v_tol=0.0015, w_tol=0.15)   # phase 2: light damping, quiet at 1.5 mm/s: a heavily damped state can be a creeping one
        info["settle_s"] = t
        rec["items"][i] = info
    rec["body_of"] = body_of
    return rec


def _validate(spec, items, geoms, world: World, rec: dict, flip_deg: float | None = None) -> tuple[bool, str]:
    cj = spec["container"]
    R_out = cj["R"] + cj.get("rim_w", 0.0)
    for i, it in enumerate(items):
        c, R = world.read(rec["body_of"][i])
        if math.hypot(c[0], c[1]) > R_out:
            return False, f"item {it['name']} off the dish (rho {math.hypot(c[0], c[1]) * 1e3:.0f} mm)"
        if cj["kind"] == "bowl":
            top = world.world_samples(rec["body_of"][i])[:, 2].max()
            if top > cj["H"] + MAX_OVER_RIM_MM * 1e-3:
                return False, f"item {it['name']} {1e3 * (top - cj['H']):.0f} mm over the bowl rim"
        if world.world_samples(rec["body_of"][i])[:, 2].min() < -0.001:
            return False, f"item {it['name']} below the table"
        if flip_deg is not None and not geoms[i].flip_ok and R[2, 2] < math.cos(math.radians(flip_deg + 45.0)):
            return False, f"item {it['name']} ended upside down ({math.degrees(math.acos(float(np.clip(R[2, 2], -1, 1)))):.0f} deg)"
    return True, ""


def rest_from_poses(t, pos, R, vel, angv, drift_mm: float = 1.5, rot_deg: float = 2.0) -> dict:
    """Rest check over a window from sampled body poses: NET displacement and NET rotation from the window's first
    sample (the integrated |angular velocity| of mesh_place.rest_report counts solver chatter as rotation).
    t (T,), pos (T, B, 3), R (T, B, 3, 3), vel / angv (T, B, 3). Same keys as mesh_place.rest_report."""
    drift = np.linalg.norm(pos - pos[0], axis=2).max(0) * 1e3
    rel = np.einsum("bij,tbkj->tbik", R[0], R)                  # R_t R_0^T per sample and body
    cosang = np.clip((np.trace(rel, axis1=2, axis2=3) - 1) / 2, -1, 1)
    rot = np.degrees(np.arccos(cosang)).max(0)
    speed = np.linalg.norm(vel, axis=2).max(0)
    w = np.linalg.norm(angv, axis=2).max(0)
    ok = (drift <= drift_mm) & (rot <= rot_deg)
    return {"settle_at_rest": bool(ok.all()), "settle_max_speed_mps": float(speed.max()), "settle_mean_speed_mps": float(np.linalg.norm(vel.mean(0), axis=1).max()),
            "settle_max_ang_speed_rad_s": float(w.max()), "settle_max_drift_mm": float(drift.max()), "settle_max_rot_deg": float(rot.max()),
            "settle_window_s": float(t[-1] - t[0]),
            "per_body": [{"speed_mps": float(a), "ang_rad_s": float(b), "drift_mm": float(c), "rot_deg": float(d), "at_rest": bool(e)}
                         for a, b, c, d, e in zip(speed, w, drift, rot, ok)],
            "thresholds": {"drift_mm": drift_mm, "rot_deg": rot_deg, "window_s": float(t[-1] - t[0]), "net": True}}


def _write(spec, items, geoms, world: World, cfg, rec, attempt, log) -> None:
    """Final stability probe (low damping, window rest check), poses -> spec."""
    n = len(items)
    ids = [rec["body_of"][i] for i in range(n)]
    for k in ids:
        world.damping(k, 0.02)
    T_probe, win = 2.0, 0.5
    steps = int(T_probe / DT)
    every = 24
    rest, rounds = None, 0
    for rounds in range(1, PROBE_ROUNDS + 1):                          # keep simulating while something still moves: the recorded pose is the one after the last round
        ts, pos, vel, angv, rots = [], [], [], [], []
        for s in range(steps):
            world.step(1)
            if s * DT >= T_probe - win and s % every == 0:
                ts.append(s * DT)
                pp, vv, ww, rr = [], [], [], []
                for k in ids:
                    c, R_ = world.read(k)
                    v, w = world.velocities(k)
                    pp.append(c), vv.append(v), ww.append(w), rr.append(R_)
                pos.append(pp), vel.append(vv), angv.append(ww), rots.append(rr)
        world.sync()
        rest = rest_from_poses(np.array(ts), np.array(pos), np.array(rots), np.array(vel), np.array(angv), drift_mm=PROBE_DRIFT_MM, rot_deg=PROBE_ROT_DEG)
        if rest["settle_at_rest"]:
            break
    rest["probe_rounds"] = rounds
    cont = _contacts(world)
    rec_items = []
    for i, it in enumerate(items):
        k = ids[i]
        c, R = world.read(k)
        g = geoms[i]
        M = np.eye(4)
        M[:3, :3] = R * g.scale
        M[:3, 3] = c - R @ (g.com_local * g.scale)
        it.update(matrix_world=M.tolist(), dynamic=False, plating=True, init_location=[float(v) for v in c],
                  init_euler=[0.0, 0.0, 0.0])
        it["rest"] = rest["per_body"][i]
        it.pop("footprint_xy", None)                       # the tidy layout's footprint no longer describes the item
        info = rec["items"][i]
        tilt = math.degrees(math.acos(float(np.clip(R[2, 2], -1, 1))))
        d = cont[k]
        up_items = sum(max(e["fz"], 0.0) for e in d["items"].values())
        up_dish = max(d["dish_fz"], 0.0)
        tot = up_items + up_dish
        info.update(tilt_deg=tilt, com=[float(v) for v in c], support_item_frac=(up_items / tot if tot > 0 else 0.0),
                    bullet_contacts=[{"item": int(items[ids.index(j)]["id"]), "force": e["f"]} for j, e in d["items"].items() if j in ids])
        rec_items.append({"id": int(it["id"]), **{kk: vv for kk, vv in info.items() if kk != "settle_s"}})
    spec["physics"] = {"engine": "bullet_plating", "world_scale": WORLD_SCALE, "dt": DT, "attempt": attempt,
                       "sim_time_s": T_probe * rest["probe_rounds"], "rest": rest}
    if isinstance(spec.get("mesh_only"), dict):
        spec["mesh_only"]["plated"] = True                 # min_gap_mm / placed_list / footprints below describe the TIDY layout the draws came from
    spec["plating"] = {"cfg": cfg.to_json(), "attempt": attempt, "items": rec_items,
                       "order": [int(items[i]["id"]) for i in rec["order"]]}
    log(f"[plating] {spec.get('scene_id')}: modes {[r['mode'] for r in rec_items]}, tilts "
        f"{[round(r['tilt_deg']) for r in rec_items]}, at_rest={rest['settle_at_rest']} drift {rest['settle_max_drift_mm']:.2f} mm")


def verify_rest(spec: dict, scene_dir: Path, seconds: float = 4.0, dt: float = 1.0 / 960.0, damping: float = 0.0, window_s: float = 1.0) -> dict:
    """Independent stability probe of a settled plated spec: rebuild the world from the stored poses, simulate `seconds` more with a halved time step and
    NO damping, and report the net displacement / rotation of every item over the last `window_s` (rest_from_poses form) plus the displacement from the stored pose.
    A scene that only looked quiet because of the settle's damping would drift here."""
    scene_dir = Path(scene_dir)
    items = [it for it in spec["items"] if it.get("plating")]
    dish_V, dish_F = _dish_arrays(spec, scene_dir)
    half = float(spec["container"]["R"] + spec["container"].get("rim_w", 0.0)) + 0.05
    world = World(dish_V, dish_F, np.random.default_rng(0), half)
    try:
        world.b.setPhysicsEngineParameter(fixedTimeStep=dt)
        start = []
        for it in items:
            g = item_geom(it)
            M = np.asarray(it["matrix_world"], float)
            R = M[:3, :3] / g.scale
            c = M[:3, 3] + R @ (g.com_local * g.scale)
            k = world.add(g, c, R, damping=damping)
            start.append((c, R))
        steps = int(seconds / dt)
        every = max(1, int(0.02 / dt))
        ts, pos, vel, ang, rots = [], [], [], [], []
        for s in range(steps):
            world.step(1)
            if s * dt >= seconds - window_s and s % every == 0:
                ts.append(s * dt)
                pp, vv, ww, rr = [], [], [], []
                for k in range(len(items)):
                    c_, R_ = world.read(k)
                    v_, w_ = world.velocities(k)
                    pp.append(c_), vv.append(v_), ww.append(w_), rr.append(R_)
                pos.append(pp), vel.append(vv), ang.append(ww), rots.append(rr)
        rep = rest_from_poses(np.array(ts), np.array(pos), np.array(rots), np.array(vel), np.array(ang))
        end = [world.read(k) for k in range(len(items))]
        rep["from_stored_mm"] = [float(np.linalg.norm(e[0] - s_[0]) * 1e3) for e, s_ in zip(end, start)]
        rep["from_stored_deg"] = [float(np.degrees(np.arccos(np.clip((np.trace(e[1] @ s_[1].T) - 1) / 2, -1, 1)))) for e, s_ in zip(end, start)]
        return rep
    finally:
        world.close()
