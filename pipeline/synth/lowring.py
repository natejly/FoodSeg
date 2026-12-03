"""Opt-in low-elevation camera ring for the synthetic scan generator (docs/LOW_RING.md).

The stock orbit (synth.spec.orbit_poses) puts about 85 % of the frames on a 35-65 deg elevation ring plus a near-overhead pass, so nothing sees below about 28 deg: the visual
hull of a rounded item keeps its unseen underside (hidden + far budget terms, docs/SURFACE_BIAS.md, docs/FAR_FIX.md).  This module adds / swaps a LOW ring (about 20 or 30 deg)
over the same azimuth arc.  Everything here is OFF unless asked for; with the option off the generator output is bit-identical to the code before this module existed
(tests: pipeline/tests/test_lowring.py).

Arms (exact parameters; pre-declared in docs/LOW_RING.md):

  T0  stock v1 trajectory (control: no ring, no recipe flag)
  T1  swap: 24 frames; 8 evenly spaced ring frames are replaced by low-ring frames at EL 20 deg
  T2  add:  the 24 stock frames + 8 low-ring frames at EL 20 deg (32 frames)
  T3  add at EL 30 deg (32 frames; sensitivity)
  T4  recipe-v2 steep orbit (simv2 flag "traj" only, everything else v1; 24 frames)
  T5  T4 + 8 low-ring frames at EL 20 deg (32 frames)
  T6  complete coverage (project-owner direction, docs/LOW_RING.md amendment 2026-12-03 evening): the whole upper hemisphere, rings at EL 15, 30, 50, 70 deg + a near-overhead pass, full 360 deg azimuth,
      64 frames (14 + 14 + 14 + 12 + 10); the stock frames are NOT included.  T6x: the same rings with 96 frames (21 + 21 + 20 + 18 + 16).  T6s: not a camera arm, the 48-frame subset of a
      T6 scan with the fixed rule `index % 4 != 3` (eval.lowring_subset).

How it reaches the generator.  `configure(arm)` (synth.batch --lowring ARM, or env SYNTH_LOWRING) sets the process state.  `spec.orbit_poses` is called as before with the SAME
draws from the scene's main random stream (it only reports its orbit parameters through an optional `info` dict); `spec_hard._sample_scene_hard` then calls `apply(spec, info, out)`
when the option is active, which rewrites spec["camera"]["c2w" / "timestamps"] and records spec["lowring"].  All new random draws come from a SIDE stream seeded by the scene id
(never the main stream): the scene (meshes, placement, materials, lighting, intrinsics, world_to_arkit) is bit-identical to the same scene id without the option, only the camera path
changes.  The side stream does not depend on the arm, so T1 / T2 / T3 / T5 share the jitter draws of their low frames and differ only through elevation (and the clearance rules).

Low frame j (j = 0 .. n_low - 1, u = j / (n_low - 1)): azimuth a0 + sweep * u (+ N(0, 2 deg)), elevation EL + clip(N(0, 2 deg), +-4), distance dist0 * (1 + N(0, 0.05)) of the scan's own
orbit, raised if needed so that the nearest dish rim is at least RIM_CLEAR_M from the camera (the LiDAR is unusable at short range; iphone_v2 min_range 0.12 m), aimed at the dish centre
with the stock hand-held jitter (target N(0, 12 mm), roll N(0, 4 deg), framing shift of the scan plus U(-0.04, 0.04) W).  Clutter (spec["distractors"]) is bounded by cylinders: a frame
whose eye or sight line to the dish centre meets one is moved along the arc in 4 deg steps (alternating sides, up to 40 deg); if no clear azimuth exists the frame is dropped
(T2 / T3 / T5) or the stock frame is kept (T1).
"""
from __future__ import annotations

import os
import zlib
from pathlib import Path

import numpy as np

from . import simv2

SIDE_TAG = 20261204                 # side-stream key (with crc32 of the scene id)
N_LOW = 8                           # low-ring frames
EL_LOW, EL_LOW_30 = 20.0, 30.0      # deg
EL_JITTER_SD, EL_JITTER_MAX = 2.0, 4.0
AZ_JITTER_SD = 2.0                  # deg
RIM_CLEAR_M = 0.20                  # nearest dish rim point at least this far from the camera
DIST_MAX_M = 0.50                   # distance cap when raising a frame for the rim clearance (stock clip 0.45)
CAM_Z_MIN_M = 0.04                  # camera above the table by at least this
CLUTTER_EYE_MARGIN_M = 0.04         # eye keeps this far from a clutter cylinder (horizontal)
CLUTTER_SIGHT_MARGIN_M = 0.02       # sight line keeps this far from a clutter cylinder axis radius
AZ_STEP_DEG, AZ_MAX_DEG = 4.0, 40.0
FALLBACK_CYL = (0.12, 0.30)         # radius, height of a clutter piece whose mesh cannot be read

HEMI_EL = (15.0, 30.0, 50.0, 70.0)                     # ring elevations (deg); the last ring is the near-overhead pass (stock: U(76, 88) deg, distance x 0.95)
HEMI_RINGS_64 = (14, 14, 14, 12, 10)                   # frames per ring (15, 30, 50, 70, overhead)
HEMI_RINGS_96 = (21, 21, 20, 18, 16)
HEMI_TAG = 20261205                                    # side-stream key of the hemisphere arms (distinct from the low ring's)

ARMS: dict[str, dict] = {
    "T0": {"mode": None, "el": None, "recipe": None},
    "T1": {"mode": "swap", "el": EL_LOW, "recipe": None},
    "T2": {"mode": "add", "el": EL_LOW, "recipe": None},
    "T3": {"mode": "add", "el": EL_LOW_30, "recipe": None},
    "T4": {"mode": None, "el": None, "recipe": "v2:traj"},
    "T5": {"mode": "add", "el": EL_LOW, "recipe": "v2:traj"},
    "T6": {"mode": "hemi", "el": None, "recipe": None, "rings": HEMI_RINGS_64},
    "T6x": {"mode": "hemi", "el": None, "recipe": None, "rings": HEMI_RINGS_96},
}
T6S_RULE = "index % 4 != 3"        # T6s = these frames of a T6 scan (48 of 64)

_CFG: dict | None = None


def parse(arm) -> dict | None:
    """None / '' / 'none' / 'T0' / 'T4' -> None (no ring); 'T1'..'T5' -> that arm's ring; 'swap:20' / 'add:30' -> custom (mode:elevation_deg).  Returns the ring config or None."""
    if arm is None:
        return None
    s = str(arm).strip()
    if s.lower() in ("", "none", "0"):
        return None
    key = s if s in ARMS else s.upper()
    if key in ARMS:
        a = ARMS[key]
        if a["mode"] is None:
            return None
        if a["mode"] == "hemi":
            return {"arm": key, "mode": "hemi", "el": None, "n": int(sum(a["rings"])), "rings": list(a["rings"])}
        return {"arm": key, "mode": a["mode"], "el": float(a["el"]), "n": N_LOW}
    mode, _, el = s.partition(":")
    if mode in ("swap", "add") and el:
        return {"arm": s, "mode": mode, "el": float(el), "n": N_LOW}
    raise ValueError(f"unknown lowring arm {arm!r}; known {sorted(ARMS)} or swap:EL / add:EL")


def arm_recipe(arm) -> str | None:
    """simv2 recipe string of an arm (T4 / T5: 'v2:traj'), else None."""
    s = str(arm).strip() if arm is not None else ""
    s = s if s in ARMS else s.upper()
    return ARMS[s]["recipe"] if s in ARMS else None


def configure(arm=None) -> dict | None:
    global _CFG
    _CFG = parse(arm if arm is not None else os.environ.get("SYNTH_LOWRING"))
    return _CFG


def active() -> bool:
    """Is a low ring requested?  Reads the env var lazily so that SYNTH_LOWRING=T2 python -m synth.spec works without configure()."""
    global _CFG
    if _CFG is None and os.environ.get("SYNTH_LOWRING"):
        _CFG = parse(os.environ["SYNTH_LOWRING"])
    return _CFG is not None


def config() -> dict | None:
    return _CFG


def side_rng(scene_id: str) -> np.random.Generator:
    return np.random.default_rng([zlib.crc32(scene_id.encode()), SIDE_TAG])


# ------------------------------------------------------------------------------------------------------------------------ clutter
def clutter_cylinders(spec: dict, out_dir: Path | None) -> list[dict]:
    """One bounding cylinder per distractor (centre xy, radius, height) from its mesh (npz V in the spec dir), placed by spec location + yaw; unreadable meshes get FALLBACK_CYL."""
    res = []
    for d in spec.get("distractors") or []:
        loc = np.asarray(d.get("location", [0, 0, 0]), float)
        yaw = float((d.get("euler") or [0, 0, 0])[2])
        cyl = None
        mesh = d.get("mesh")
        if mesh and out_dir is not None and str(mesh).endswith(".npz") and (Path(out_dir) / mesh).exists():
            try:
                V = np.load(Path(out_dir) / mesh)["V"].astype(float)
                c, s = np.cos(yaw), np.sin(yaw)
                xy = V[:, :2] @ np.array([[c, s], [-s, c]]) + loc[:2]      # Rz(yaw) applied to row vectors
                z = V[:, 2] + loc[2]
                ctr = 0.5 * (xy.min(0) + xy.max(0))
                cyl = {"c": ctr, "r": float(np.hypot(*(xy - ctr).T).max()), "h": float(z.max()), "src": "mesh"}
            except Exception:                       # noqa: BLE001
                cyl = None
        if cyl is None:
            cyl = {"c": loc[:2].copy(), "r": FALLBACK_CYL[0], "h": FALLBACK_CYL[1], "src": "fallback"}
        cyl["name"] = d.get("name")
        res.append(cyl)
    return res


def blocked(eye: np.ndarray, target: np.ndarray, cyls: list[dict]) -> str | None:
    """Name of the first clutter piece the camera sits in / looks through, else None.  Eye: within r + margin horizontally and below h + margin.  Sight: the segment eye -> target passes
    within r + margin of the axis below the piece's height at the closest approach."""
    for c in cyls:
        dxy = eye[:2] - c["c"]
        if np.hypot(*dxy) < c["r"] + CLUTTER_EYE_MARGIN_M and eye[2] < c["h"] + 0.04:
            return str(c["name"])
        a, b = eye, target
        ab = b[:2] - a[:2]
        L2 = float(ab @ ab)
        t = float(np.clip(((c["c"] - a[:2]) @ ab) / L2, 0.0, 1.0)) if L2 > 1e-12 else 0.0
        p = a + t * (b - a)
        if np.hypot(*(p[:2] - c["c"])) < c["r"] + CLUTTER_SIGHT_MARGIN_M and p[2] < c["h"] + 0.005:
            return str(c["name"])
    return None


def _rim_slant(d: float, el: float, r: float, H: float, zc: float) -> float:
    """Distance from the camera (distance d, elevation el about the dish centre at height zc) to the nearest point of the dish rim (outline radius r, rim height H)."""
    dh, hz = d * np.cos(el), zc + d * np.sin(el)
    return float(np.hypot(max(dh - r, 0.0), hz - H))


# ------------------------------------------------------------------------------------------------------------------------ the frames
def _pose(centre, az, el, d, tg, roll_deg, sh, K_fx):
    from .spec import RGB_W, look_at
    eye = centre + d * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    tgt = centre + tg * [1, 1, 0.3]
    T = look_at(eye, tgt, roll=np.deg2rad(roll_deg))
    wd = RGB_W / K_fx * d
    T[:3, 3] += (T[:3, 0] * sh[0] + T[:3, 1] * sh[1]) * wd
    return T, eye, tgt


def sample_low_frames(cfg: dict, info: dict, scene_id: str, cont: dict, cyls: list[dict]) -> list[dict]:
    """The low-ring frames of one scene (list of dicts with the 4x4 pose and the placement record; dropped frames have pose None).  Side-stream draws only; the draw order is fixed."""
    from .spec import FX
    side = side_rng(scene_id)
    n, el0 = int(cfg["n"]), np.deg2rad(float(cfg["el"]))
    centre = np.asarray(info["centre"], float)
    a0, sweep, dist0, shift0, r_out = info["a0"], info["sweep"], info["dist0"], np.asarray(info["shift0"], float), float(info["dish_r"])
    dmin = (simv2.DIST_MIN_V2 - 0.02) if info.get("v2t") else 0.235        # the stock orbit's distance floor
    H, zc = float(cont["H"]), float(centre[2])
    fx = simv2.fx_value(FX)
    frames = []
    for j in range(n):
        u = j / max(n - 1, 1)
        az_z = np.deg2rad(side.normal(0, AZ_JITTER_SD))
        el_z = float(np.clip(side.normal(0, EL_JITTER_SD), -EL_JITTER_MAX, EL_JITTER_MAX))
        d_z = side.normal(0, 0.05)
        tg_z = side.normal(0, 0.012, 3)
        roll_z = side.normal(0, 4)
        sh_z = side.uniform(-0.04, 0.04, 2)
        el = el0 + np.deg2rad(el_z)
        d = max(dist0 * (1 + d_z), dmin)
        raised = False
        while _rim_slant(d, el, r_out, H, zc) < RIM_CLEAR_M and d < DIST_MAX_M:
            d, raised = d + 0.005, True
        sh = shift0 + sh_z * [1.0, 0.8]
        rec = {"j": j, "u": float(u), "el_deg": float(np.degrees(el)), "dist_m": float(d), "raised_for_rim": raised, "az_shift_deg": 0.0, "blocked_by": None}
        # clutter: move along the arc until the eye and the sight line are clear
        found = None
        steps = [0.0] + [s * k for k in range(1, int(AZ_MAX_DEG / AZ_STEP_DEG) + 1) for s in (1, -1)]
        for k, stp in enumerate(steps):
            az = a0 + sweep * u + az_z + np.deg2rad(stp * AZ_STEP_DEG)
            T, eye, tgt = _pose(centre, az, el, d, tg_z, roll_z, sh, fx)
            by = blocked(eye, centre, cyls)
            if k == 0:
                rec["blocked_by"] = by
            if by is None and eye[2] >= CAM_Z_MIN_M:
                found = (T, eye, az, stp * AZ_STEP_DEG)
                break
        if found is None:
            rec.update(pose=None, az_deg=None, dropped=True)
        else:
            T, eye, az, shift = found
            rec.update(pose=T, az_deg=float(np.degrees(az) % 360.0), az_shift_deg=float(shift), dropped=False, eye=[float(v) for v in eye])
        frames.append(rec)
    return frames


def sample_hemisphere_frames(cfg: dict, info: dict, scene_id: str, cont: dict, cyls: list[dict]) -> list[dict]:
    """Complete-coverage camera path (T6 / T6x): rings at HEMI_EL deg + the near-overhead pass, each over the full 360 deg, ring by ring from low to high (each ring starts where the previous one ended, the
    sweep direction alternates, the first ring starts at the scan's own start azimuth).  Per frame: elevation ring + clip(N(0, 2 deg), +-4) (overhead: U(76, 88)), azimuth + N(0, 2 deg), distance
    dist0 (1 + N(0, 0.05)) (overhead x 0.95) with the stock floor and the rim clearance of the low ring, aimed at the dish centre with the stock hand-held jitter; clutter handled as for the low ring.
    Side-stream draws only (key HEMI_TAG); the draw order is fixed per frame."""
    from .spec import FX
    side = np.random.default_rng([zlib.crc32(scene_id.encode()), HEMI_TAG])
    rings = list(cfg["rings"])
    centre = np.asarray(info["centre"], float)
    a0, sweep, dist0, shift0, r_out = info["a0"], info["sweep"], info["dist0"], np.asarray(info["shift0"], float), float(info["dish_r"])
    dmin = (simv2.DIST_MIN_V2 - 0.02) if info.get("v2t") else 0.235
    H, zc = float(cont["H"]), float(centre[2])
    fx = simv2.fx_value(FX)
    sgn = 1.0 if sweep >= 0 else -1.0
    frames, a_start, k_global = [], float(a0), 0
    for ri, n_r in enumerate(rings):
        top = ri == len(HEMI_EL)
        direction = sgn * (1.0 if ri % 2 == 0 else -1.0)
        last_az = a_start
        for k in range(n_r):
            az_z = np.deg2rad(side.normal(0, AZ_JITTER_SD))
            el_z = float(np.clip(side.normal(0, EL_JITTER_SD), -EL_JITTER_MAX, EL_JITTER_MAX))
            el_top = float(side.uniform(76, 88))
            d_z = side.normal(0, 0.05)
            tg_z = side.normal(0, 0.012, 3)
            roll_z = side.normal(0, 4)
            sh_z = side.uniform(-0.04, 0.04, 2)
            el = np.deg2rad(el_top if top else HEMI_EL[ri] + el_z)
            d = max(dist0 * (1 + d_z) * (0.95 if top else 1.0), dmin)
            raised = False
            while _rim_slant(d, el, r_out, H, zc) < RIM_CLEAR_M and d < DIST_MAX_M:
                d, raised = d + 0.005, True
            sh = shift0 + sh_z * [1.0, 0.8]
            u = k / n_r
            rec = {"j": k_global, "ring": ri, "ring_el_deg": None if top else HEMI_EL[ri], "el_deg": float(np.degrees(el)), "dist_m": float(d), "raised_for_rim": raised, "az_shift_deg": 0.0, "blocked_by": None}
            found = None
            steps = [0.0] + [s_ * k_ for k_ in range(1, int(AZ_MAX_DEG / AZ_STEP_DEG) + 1) for s_ in (1, -1)]
            for kk, stp in enumerate(steps):
                az = a_start + direction * 2 * np.pi * u + az_z + np.deg2rad(stp * AZ_STEP_DEG)
                T, eye, tgt = _pose(centre, az, el, d, tg_z, roll_z, sh, fx)
                by = blocked(eye, centre, cyls)
                if kk == 0:
                    rec["blocked_by"] = by
                if by is None and eye[2] >= CAM_Z_MIN_M:
                    found = (T, eye, az, stp * AZ_STEP_DEG)
                    break
            if found is None:
                rec.update(pose=None, az_deg=None, dropped=True)
            else:
                T, eye, az, shift = found
                last_az = float(az)
                rec.update(pose=T, az_deg=float(np.degrees(az) % 360.0), az_shift_deg=float(shift), dropped=False, eye=[float(v) for v in eye])
            frames.append(rec)
            k_global += 1
        a_start = last_az + direction * 2 * np.pi / max(n_r, 1)       # the next ring starts one step further (continuous path)
    return frames


def t6s_indices(n: int) -> list[int]:
    """T6s = the frames of a T6 scan with index % 4 != 3 (48 of 64): fixed rule, chosen before any T6 data existed."""
    return [i for i in range(n) if i % 4 != 3]


def apply(spec: dict, info: dict | None, out_dir: Path | None = None) -> dict:
    """Rewrite spec['camera'] (c2w, timestamps) for the active arm and record spec['lowring'].  `info` is what spec.orbit_poses reported.  Returns the spec."""
    cfg = _CFG
    if cfg is None:
        return spec
    if not info:
        raise RuntimeError("lowring needs the orbit parameters of the hard-preset sampler (dish_r given)")
    cam = spec["camera"]
    stock = [np.asarray(T, float) for T in cam["c2w"]]
    times = [float(t) for t in cam["timestamps"]]
    n_stock = len(stock)
    cyls = clutter_cylinders(spec, out_dir)
    if cfg["mode"] == "hemi":
        low = sample_hemisphere_frames(cfg, info, spec["scene_id"], spec["container"], cyls)
    else:
        low = sample_low_frames(cfg, info, spec["scene_id"], spec["container"], cyls)
    keep = [f for f in low if not f["dropped"]]
    rep: list[int] = []
    if cfg["mode"] == "hemi":
        poses = [f["pose"] for f in keep]
        dt = times[1] - times[0] if n_stock > 1 else 1.0
        times = [dt * i for i in range(len(poses))]
        for k, f in enumerate(keep):
            f["slot"] = k
    elif cfg["mode"] == "add":
        poses = stock + [f["pose"] for f in keep]
        dt = times[1] - times[0] if n_stock > 1 else 1.0
        times = times + [times[-1] + dt * (k + 1) for k in range(len(keep))]
        for k, f in enumerate(keep):
            f["slot"] = n_stock + k
    elif cfg["mode"] == "swap":
        n_ring = int(info["n_ring"])
        slots = np.round(np.linspace(0, n_ring - 1, int(cfg["n"]))).astype(int).tolist()
        poses = list(stock)
        for f, s in zip(low, slots):
            f["slot"] = int(s)
            if not f["dropped"]:
                poses[s] = f["pose"]
                rep.append(int(s))
    else:
        raise ValueError(cfg["mode"])
    cam["c2w"] = [np.asarray(p).tolist() for p in poses]
    cam["timestamps"] = times
    spec["lowring"] = {"arm": cfg["arm"], "mode": cfg["mode"], "el_deg": cfg["el"], "n_low": int(cfg["n"]), "n_stock": n_stock, "n_frames": len(poses), "replaced_slots": rep,
                       **({"rings": cfg["rings"], "ring_el_deg": list(HEMI_EL) + ["overhead"]} if cfg["mode"] == "hemi" else {}),
                       "n_dropped": int(sum(f["dropped"] for f in low)), "n_blocked_first_choice": int(sum(f["blocked_by"] is not None for f in low)),
                       "n_raised_for_rim": int(sum(f["raised_for_rim"] for f in low)), "rim_clear_m": RIM_CLEAR_M,
                       "clutter": [{"name": c["name"], "r": c["r"], "h": c["h"], "src": c["src"]} for c in cyls],
                       "frames": [{k: v for k, v in f.items() if k not in ("pose", "eye")} for f in low]}
    return spec


def elevations_deg(c2w, centre) -> np.ndarray:
    """Elevation (deg) of each camera centre about `centre` (QA)."""
    P = np.array([np.asarray(T, float)[:3, 3] for T in c2w]) - np.asarray(centre, float)
    return np.degrees(np.arcsin(P[:, 2] / np.linalg.norm(P, axis=1)))
