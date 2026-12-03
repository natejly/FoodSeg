"""Recipe v2: opt-in realism fixes of the synthetic scan generator (docs/SIM_V2.md).

Everything here is OFF unless asked for; with no flag active the generator, the finalizer and every re-finalizer produce bit-identical output to the code before this module
existed (tests: pipeline/tests/test_simv2_regression.py).  Flags (any subset; `v2` = BUNDLE):

  fx       camera focal length 1607 px at 1920 px width (v1 1440: ~11 % too wide against the 2 real scans, fx 1606-1609)
  traj     real-scan-like orbit: elevation centred near 68 deg (p5-p95 about 53-82, some low views), partial arc; drift expressed per unit time (finalize)
  rot      pose rotation random-walk step x 0.5 (translation unchanged): finalize-time, also available as a re-finalize variant on existing scenes
  colour   conservative per-item colour correction: bounded de-saturation of chroma outliers + mild hue pull toward the item's own median, no global shift
           (render time on the texture, and finalize time on the kept linear frames)
  clutter  no crumbs, scratches / smudges at 25 %, bowl enlargement capped (spec time)
  conf     ARKit low-confidence share moved toward the 2 real scans (finalize time; weakly supported)
  meta     frames.jsonl exposureDuration 1/60 s and a slowly varying exposureOffset (finalize time; nothing downstream reads them)

How a flag reaches each stage: `configure()` (synth.batch --recipe, or env SYNTH_RECIPE) sets the process state used by the spec samplers; the spec records
`spec["recipe"] = {"name", "flags"}`; render.py and finalize read the recipe from the spec, so a re-finalize / re-render of a recorded scene never depends on the environment.
No flag changes the number of draws taken from the scene's main random stream: a v2 scene differs from its v1 twin (same seed, same id) only through the flagged effects.
"""
from __future__ import annotations

import os
from dataclasses import replace

import numpy as np

FLAGS = ("fx", "traj", "rot", "colour", "colour_tex", "clutter", "conf", "meta")
# the validated set (docs/SIM_V2.md).  Colour correction is left OUT: bounded, but not clearly more natural.  "colour_tex" is its render-time alternative (never both).
BUNDLE = tuple(f for f in FLAGS if f not in ("colour", "colour_tex"))

FX_V2 = 1607.0                      # real scans: 1606.0 and 1609.2 px
ELEV_MU, ELEV_SD, ELEV_LO, ELEV_HI = 68.0, 8.0, 52.0, 82.0     # per-scan orbit elevation centre (deg); real scans: median 62 and 77
ELEV_SLOPE_DEG = 12.0               # linear elevation change along the arc, U(-s, s)
LOW_VIEW_P, LOW_DIP_DEG = 0.35, (8.0, 18.0)   # a scan has a low-view dip in the ring with this probability; its depth
DIST_MIN_V2 = 0.28                  # orbit distance floor (v1 0.25: most plates sit on it, median centre depth 0.26 m vs 0.29 and 0.33 m in the 2 real scans)
TOP_SHARE = 0.08                    # share of near-overhead frames (v1 0.15)
SWEEP_DEG = (200.0, 370.0)          # arc of the ring pass, deg (the 2 real scans: 228 and 370; v1 288-360)
ROT_SCALE = 0.5                     # rotation step scale (real ICP rotation correction 0.22 deg vs 0.46 simulated)
DT_REF_S = 30.0 / 23.0              # frame spacing at which the legacy per-frame step sizes were fitted (24 frames over the mean 30 s capture)
CONF_LOGIT_SHIFT = -1.3             # added to the low-confidence logit constant (P(low) x 0.27 at small angle / range)
CRUMBS_OFF, SCRATCH_SMUDGE_SCALE = True, 0.25
BOWL_K_MAX = 1.3                    # bowl enlargement cap (v1 1.2-1.5): mesh-only bowls are enlarged by U(1.2, 1.3) instead
EXPOSURE_S = 1.0 / 60.0             # real scans: 0.016667 in every frame
EXPOSURE_OFFSET_EV = 0.2            # real offsets: slow drift within about +-0.2 EV

# colour correction constants (texture-space Lab; pixel-space cap = RENDER_C x texture cap, tex_grade.RENDER_C = 0.58 measured on rendered vs texture chroma)
COL_KNEE_REL = 1.3                  # chroma above 1.3 x the item's median is compressed ...
COL_TAIL_SLOPE = 0.35               # ... to this slope
COL_CAP_TEX = 62.0                  # median chroma cap of a texture (tex_grade.GENERIC_C): an item above it is scaled down, at most to COL_MIN_SCALE
COL_MIN_SCALE = 0.75
COL_HUE_PULL = 0.25                 # share of the hue offset to the item's own median hue removed (offsets < 60 deg only)
RENDER_C = 0.58

_ACTIVE: frozenset = frozenset()


def parse(recipe) -> frozenset:
    """None / '' / 'none' -> {}; 'v2' -> BUNDLE; 'v2:fx,traj' or 'fx,rot' -> that subset; a list/tuple/set of flags."""
    if recipe is None:
        return frozenset()
    if isinstance(recipe, (list, tuple, set, frozenset)):
        fl = set(recipe)
    else:
        s = str(recipe).strip().lower()
        if s in ("", "none", "v1", "0"):
            return frozenset()
        if s == "v2":
            return frozenset(BUNDLE)
        fl = {f for f in s.removeprefix("v2:").split(",") if f}
    bad = fl - set(FLAGS)
    if bad:
        raise ValueError(f"unknown recipe flags {sorted(bad)}; known {FLAGS}")
    return frozenset(fl)


def configure(recipe=None) -> frozenset:
    global _ACTIVE
    _ACTIVE = parse(recipe if recipe is not None else os.environ.get("SYNTH_RECIPE"))
    return _ACTIVE


def active(flag: str | None = None) -> bool:
    """Is `flag` on (flag None: any)?  Reads the env var lazily so that `SYNTH_RECIPE=v2 python -m synth.spec` works without calling configure()."""
    global _ACTIVE
    if not _ACTIVE and os.environ.get("SYNTH_RECIPE"):
        _ACTIVE = parse(os.environ["SYNTH_RECIPE"])
    return bool(_ACTIVE) if flag is None else flag in _ACTIVE


def spec_record() -> dict | None:
    """The record written to spec['recipe'] (None when nothing is active: the v1 spec has no such key)."""
    if not active():
        return None
    return {"name": "v2" if set(_ACTIVE) == set(BUNDLE) else "custom", "flags": sorted(_ACTIVE)}


def flags_of_spec(spec: dict) -> frozenset:
    return frozenset(((spec or {}).get("recipe") or {}).get("flags") or [])


# ---------------------------------------------------------------------------------------------------------- A / B: camera
def fx_value(default: float) -> float:
    return FX_V2 if active("fx") else default


def traj_params(rng_seedvals: tuple, n: int, base_el0_deg: float):
    """Side-stream draws of the v2 orbit (never touches the scene's main stream): elevation centre / slope / low dip and the ring arc.
    -> dict(el0 (rad), slope (deg), dip (deg), dip_c, sweep_frac)"""
    side = np.random.default_rng([int(abs(v) * 1e6) % (2 ** 31) for v in rng_seedvals] + [20261203])
    el0 = float(np.clip(side.normal(ELEV_MU, ELEV_SD), ELEV_LO, ELEV_HI))
    slope = float(side.uniform(-ELEV_SLOPE_DEG, ELEV_SLOPE_DEG))
    dip = float(side.uniform(*LOW_DIP_DEG)) if side.random() < LOW_VIEW_P else 0.0
    return {"el0_deg": el0, "slope_deg": slope, "dip_deg": dip, "dip_c": float(side.uniform(0.2, 0.8)),
            "sweep_deg": float(side.uniform(*SWEEP_DEG))}


def v2_elevation_deg(tp: dict, u: float, jitter_deg: float) -> float:
    el = tp["el0_deg"] + tp["slope_deg"] * (u - 0.5) + jitter_deg - tp["dip_deg"] * np.exp(-((u - tp["dip_c"]) / 0.15) ** 2)
    return float(np.clip(el, 45.0, 84.0))


# ---------------------------------------------------------------------------------------------------------- C / B: pose noise
def scale_pose_noise(pn, flags: frozenset, timestamps=None):
    """PoseNoiseParams after the v2 scalings (rng draws already taken: the stream is untouched).  rot: rotation step x ROT_SCALE.  traj: the steps
    are per frame in the legacy model; with `timestamps` they are rescaled to the frame spacing (random walk: step ~ sqrt(dt / DT_REF_S), jump rate ~ dt)
    so the total drift over a capture does not depend on the frame count."""
    if pn is None or not flags:
        return pn
    rot, trans, jump = pn.rot_step_deg, pn.trans_step_m, pn.jump_p
    if "traj" in flags and timestamps is not None and len(timestamps) > 1:
        dt = float(np.mean(np.diff(np.asarray(timestamps, float))))
        r = dt / DT_REF_S
        rot, trans, jump = rot * np.sqrt(r), trans * np.sqrt(r), min(1.0, jump * r)
    if "rot" in flags:
        rot = rot * ROT_SCALE
    return replace(pn, rot_step_deg=float(rot), trans_step_m=float(trans), jump_p=float(jump))


# ---------------------------------------------------------------------------------------------------------- F: confidence
def tune_lidar(params, flags: frozenset):
    if "conf" in flags and getattr(params, "profile", "legacy") in ("iphone_v1", "iphone_v2"):
        a, b, c = params.conf_logit
        return replace(params, conf_logit=(a, b, c + CONF_LOGIT_SHIFT))
    return params


# ---------------------------------------------------------------------------------------------------------- G: metadata
def frame_meta(flags: frozenset, seed: int, sid_n: int, n: int) -> list[tuple[float, float]]:
    """(exposureDuration, exposureOffset) per frame.  v1: 0.01 / 0.0.  v2: 1/60 s and a slow AR(1) offset (own random stream)."""
    if "meta" not in flags:
        return [(0.01, 0.0)] * n
    r = np.random.default_rng([seed, sid_n, 99])
    off, x = np.zeros(n), r.uniform(-EXPOSURE_OFFSET_EV, EXPOSURE_OFFSET_EV)
    for i in range(n):
        x = 0.92 * x + r.normal(0, 0.03)                                 # stationary sd 0.077 EV (real scans 0.076 and 0.081)
        off[i] = np.clip(x, -EXPOSURE_OFFSET_EV, EXPOSURE_OFFSET_EV)
    return [(EXPOSURE_S, float(o)) for o in off]


# ---------------------------------------------------------------------------------------------------------- E: clutter (spec)
def apply_spec(spec: dict) -> dict:
    """Post-process a finished hard-preset spec: crumbs off, scratches / smudges weakened (table wear and dish glaze).  Draw-neutral.  Records spec['recipe']."""
    rec = spec_record()
    if rec is None:
        return spec
    spec["recipe"] = rec
    if "clutter" in _ACTIVE:
        wears = [((spec.get(k) or {}).get("wear") or {}) for k in ("table", "mat", "rig")]
        for W in wears:
            if W:
                if CRUMBS_OFF:
                    W["crumbs"] = None
                W["scratch"] = float(W.get("scratch", 0.0)) * SCRATCH_SMUDGE_SCALE
                W["smudge"] = float(W.get("smudge", 0.0)) * SCRATCH_SMUDGE_SCALE
        g = (spec.get("container") or {}).get("glaze")
        if isinstance(g, dict):
            if CRUMBS_OFF:
                g["crumbs"] = None
            if g.get("smudge"):
                g["smudge"] = float(g["smudge"]) * SCRATCH_SMUDGE_SCALE
                g["prints"] = []
            if g.get("wear"):
                g["wear"] = float(g["wear"]) * 0.6
    return spec


def bowl_scale(k_drawn: float, lo: float, hi: float) -> float:
    """Enlargement of a mesh-only bowl: v1 = the drawn k in [lo, hi]; v2 maps it linearly into [lo, min(hi, BOWL_K_MAX)] (same draw, smaller bowl: small items are not dwarfed)."""
    if not active("clutter"):
        return k_drawn
    return lo + (k_drawn - lo) * (min(hi, BOWL_K_MAX) - lo) / max(hi - lo, 1e-9)


# ---------------------------------------------------------------------------------------------------------- D: colour (numpy only)
def _lab_correct(lab: np.ndarray, c_med: float, h_med_deg: float, cap: float) -> np.ndarray:
    """Chroma / hue correction of Lab rows (N, 3) of one item; lightness untouched.
    1. item scale s = clip(cap / c_med, COL_MIN_SCALE, 1): only items whose OWN median chroma exceeds the cap are scaled (bounded);
    2. tail: chroma above the knee COL_KNEE_REL x c_med' is compressed to slope COL_TAIL_SLOPE;
    3. hue: offsets under 60 deg from the item's median hue are pulled COL_HUE_PULL of the way back."""
    out = lab.copy()
    s = float(np.clip(cap / max(c_med, 1e-6), COL_MIN_SCALE, 1.0)) if c_med > cap else 1.0
    c = np.hypot(lab[:, 1], lab[:, 2]) * s
    knee = COL_KNEE_REL * c_med * s
    c = np.where(c > knee, knee + COL_TAIL_SLOPE * (c - knee), c)
    h = np.arctan2(lab[:, 2], lab[:, 1])
    d = (h - np.radians(h_med_deg) + np.pi) % (2 * np.pi) - np.pi
    d = np.where(np.abs(d) < np.radians(60.0), d * (1.0 - COL_HUE_PULL), d)
    h = np.radians(h_med_deg) + d
    out[:, 1], out[:, 2] = c * np.cos(h), c * np.sin(h)
    return out


def correct_texture_lab(lab: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Render-time variant: Lab texels (N, 3) of a scan's atlas, statistics over the valid texels (the texture's own median chroma / hue), cap COL_CAP_TEX."""
    from synth.colour_audit import chroma
    v = lab[valid][::5]
    if len(v) < 100:
        return lab
    c = chroma(v)
    w = c + 1e-3
    hm = np.degrees(np.arctan2((np.sin(np.arctan2(v[:, 2], v[:, 1])) * w).sum(), (np.cos(np.arctan2(v[:, 2], v[:, 1])) * w).sum()))
    return _lab_correct(lab, float(np.median(c)), float(hm), COL_CAP_TEX)


class FrameColour:
    """Finalize-time variant: per-item chroma / hue statistics over a few frames, then `apply(rgb_linear, seg)` per frame.  Works on the exposed linear image
    (linear x 0.18 / key, the phone's metering), Lab of its sRGB encoding; pixels that clip at 1 after exposure are left alone.  Items with fewer than 300 sampled
    pixels are not touched."""

    def __init__(self, key: float):
        self.gain = 0.18 / max(key, 1e-6)
        self.stats: dict[int, tuple[float, float]] = {}
        self._acc: dict[int, list] = {}

    def _lab(self, lin_exposed: np.ndarray) -> np.ndarray:
        from synth.colour_audit import linear_to_srgb, srgb_to_lab
        return srgb_to_lab(linear_to_srgb(lin_exposed))

    def observe(self, rgb_linear: np.ndarray, seg: np.ndarray, ids: list[int]) -> None:
        for k in ids:
            m = seg == k
            if m.sum() < 50:
                continue
            x = rgb_linear[m].astype(np.float64) * self.gain
            ok = x.max(1) <= 1.0
            if ok.any():
                self._acc.setdefault(k, []).append(self._lab(x[ok][::3]))

    def finish(self) -> dict:
        for k, chunks in self._acc.items():
            lab = np.concatenate(chunks)
            if len(lab) < 300:
                continue
            c = np.hypot(lab[:, 1], lab[:, 2])
            w = c + 1e-3
            h = np.arctan2(lab[:, 2], lab[:, 1])
            self.stats[k] = (float(np.median(c)), float(np.degrees(np.arctan2((np.sin(h) * w).sum(), (np.cos(h) * w).sum()))))
        return self.stats

    def apply(self, rgb_linear: np.ndarray, seg: np.ndarray) -> np.ndarray:
        from synth.colour_audit import lab_to_srgb
        out = rgb_linear
        cap = COL_CAP_TEX * RENDER_C
        for k, (c_med, h_med) in self.stats.items():
            m = seg == k
            if not m.any():
                continue
            x = rgb_linear[m].astype(np.float64) * self.gain
            ok = x.max(1) <= 1.0
            if not ok.any():
                continue
            lab = self._lab(x[ok])
            new = lab_to_srgb(_lab_correct(lab, c_med, h_med, cap))
            lin = np.where(new <= 0.04045, new / 12.92, ((new + 0.055) / 1.055) ** 2.4) / self.gain
            if out is rgb_linear:
                out = rgb_linear.copy()
            sub = out[m]
            sub[ok] = lin.astype(out.dtype)
            out[m] = sub
        return out
