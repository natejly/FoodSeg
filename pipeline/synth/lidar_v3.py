"""Opt-in sensor profile "lidar_v3": the real iPad / iPhone LiDAR as a SPARSE dToF sensor plus an RGB-guided depth upsampler.

The existing profiles (lidar.py: legacy / iphone_v1 / iphone_v2) degrade a dense 256x192 area-averaged depth map. The real ARKit sceneDepth map is
not a dense measurement: the dToF emitter returns ~576 points per frame (a 24x24 dot pattern) and the OS densifies them to 256x192 guided by the RGB
image (depth edges snap to RGB edges, thin structures between dots are lost or hallucinated, RGB texture leaks into depth). This module models that:

  1. ANCHORS. A grid of grid_nx x grid_ny dots over the 256x192 frame (24 x 24 = 576; spacing 10.67 x 8 px; the 4:3 frame makes the dot pitch
     anisotropic, ASSUMPTION: the real array geometry is not documented). Each frame gets a random phase (the whole grid shifts by up to
     phase_range cells) and every dot a sub-cell jitter. Each dot returns the beam-weighted (gaussian, inverse-square, albedo-weighted) cluster of the clean
     render-resolution depth inside its circular footprint: one dominant depth cluster, except where the footprint straddles a depth edge, where with
     probability blend_prob the return is pulled toward the footprint mean (multipath / edge mixing). Dots drop out when the return signal
     albedo * cos(incidence) / z^2 is low (RGB albedo proxy: linear luminance; dark and grazing surfaces), on specular highlights, outside the range window,
     or when the footprint is mostly empty. Each surviving anchor gets its own noise sigma = a + b z^2, a persistent world-frame bias and the translucent-food delay.
  2. DENSIFIER. Guided interpolation = a colourisation-style edge-aware least-squares solve (the fast-bilateral-solver family): minimise
     sum_pixels c (d - anchor)^2 + sum_neighbours w_pq (d_p - d_q)^2 with w_pq = max(exp(-|G_p - G_q|^2 / 2 sigma_r^2), w_floor) from the area-downsampled RGB G,
     solved exactly with a sparse LU (deterministic). Depth is therefore piecewise-smooth with discontinuities where the RGB has edges, whatever the true depth edge
     is. Then a light blur (edge_blur_px) and an RGB texture leak: leak_strength_m x (high-pass of the RGB luminance), growing with the distance to the nearest anchor.
  3. NOISE + CONFIDENCE. Dense noise sigma(z, inc) = dense_sigma_m (z/z0)^dense_z_exp sqrt(1 + ((inc - thr)+/k)^2), lightly correlated; boosted on low-confidence pixels.
     Confidence 2/1/0 from a score = distance to the nearest valid anchor, spread of the 4 nearest anchors and disagreement of the dense map with the nearest anchor.
     Either fixed thresholds (default) or per-frame quantiles hitting target_conf0_frac / target_conf1_frac (conf_mode = "quantile");
     calibrate_conf_thresholds() fits the fixed thresholds to the targets on reference frames.

Interface: simulate_v3(depth_hr, rgb, K_hr, rng, p, c2w, seg, translucent) -> {"depth", "smooth_depth", "conf", "clean"} (256x192 float32 / uint8) exactly as lidar.simulate; extra
keys "anchors" (n, 3: x px, y px, measured z; valid anchors only). lidar.simulate / LidarParams.for_profile dispatch here for profile "lidar_v3" (see the hook in lidar.py), so
`finalize(..., noise_profile="lidar_v3")` and `python -m synth.finalize ... --noise-profile lidar_v3` work. rgb: uint8 = sRGB (as finalize passes), float = LINEAR RGB (preferred when available).

PROVENANCE: every field of LidarV3Params carries a tag in its metadata: "ASSUMPTION" (no measurement behind it yet) or "FIT-FROM-<step>" (to be overwritten by the sensor fit on
measurements; the tags below name the intended step). Override at run time with a JSON file: env LIDAR_V3_PARAMS=/path/overrides.json (applied by for_profile("lidar_v3")),
or LidarV3Params.from_json(path) / .with_overrides(dict). Unknown keys raise. record() goes into gt.json["lidar_params"].
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields, replace

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from scipy.special import expit

from .lidar import D_H, D_W, _area_resize, downsample_depth, incidence_deg, world_bias

PROFILE = "lidar_v3"
ENV_OVERRIDES = "LIDAR_V3_PARAMS"


def _f(default, prov: str, doc: str = ""):
    return field(default=default, metadata={"prov": prov, "doc": doc})


@dataclass(frozen=True)
class LidarV3Params:
    """All numbers of the lidar_v3 sensor. Provenance tag per field in metadata["prov"] (see provenance()). Units: metres, depth-grid pixels (256x192), degrees."""
    profile: str = _f(PROFILE, "n/a", "profile name (dispatch key)")
    # ---- 1. anchors: dToF dot pattern
    grid_nx: int = _f(24, "ASSUMPTION", "dots across the frame; 24 x 24 = 576 points per frame (ARKit dToF is quoted at ~576 points)")
    grid_ny: int = _f(24, "ASSUMPTION", "dots down the frame")
    phase_range: float = _f(1.0, "FIT-FROM-real_anchor_pattern", "per-frame grid shift, uniform in +-phase_range/2 cells (1.0 = any phase)")
    jitter_frac: float = _f(0.15, "FIT-FROM-real_anchor_pattern", "per-dot jitter, gaussian sd in cells")
    footprint_px: float = _f(1.5, "ASSUMPTION", "dot footprint radius in depth pixels (circular)")
    n_footprint: int = _f(48, "ASSUMPTION", "samples of the render-resolution depth per footprint (Vogel spiral)")
    beam_sigma_frac: float = _f(0.6, "ASSUMPTION", "gaussian beam profile sd as a fraction of the footprint radius")
    albedo_floor: float = _f(0.02, "ASSUMPTION", "return weight is (linear luminance + albedo_floor) / z^2")
    cluster_m: float = _f(0.01, "ASSUMPTION", "depths within this of each other count as one surface in the return histogram")
    edge_jump_m: float = _f(0.01, "ASSUMPTION", "footprint depth range above which it counts as straddling an edge (iphone_v2 value)")
    blend_prob: float = _f(0.5, "FIT-FROM-real_edge_profile", "straddling dots: probability that the return is pulled toward the footprint mean (multipath mix)")
    min_valid_frac: float = _f(0.5, "ASSUMPTION", "beam share on rendered surface below which the dot returns nothing")
    # ---- anchor noise and bias
    anchor_sigma_a_m: float = _f(0.0003, "FIT-FROM-anchor_noise", "anchor axial sd = a + b z^2 ... (a)")
    anchor_sigma_b: float = _f(0.002, "FIT-FROM-anchor_noise", "... (b, m per m^2: 0.18 mm at 0.3 m, 0.5 mm at 0.5 m)")
    bias_amp_m: float = _f(0.0005, "FIT-FROM-iphone_v2_bias", "persistent world-frame smooth bias on the anchors (rms)")
    bias_amp_per_m: float = _f(0.0, "ASSUMPTION", "extra persistent-bias rms per metre of range (0 = none; room-scale preset only, reference-contaminated)")
    bias_mix: tuple = _f((0.2, 0.8), "ASSUMPTION", "variance shares of the ~6 mm and ~30 mm bias scales (iphone_v1 value)")
    field_seed: int = _f(0, "n/a", "per-scan draw: seed of the persistent bias field")
    translucent_bias_m: float = _f(0.002, "ASSUMPTION", "+ depth on translucent foods (per-scan draw 1-3 mm, as iphone_v1)")
    anchor_sigma_scale: float = _f(1.0, "ASSUMPTION", "per-scan multiplier of the anchor sd (per-scan draw)")
    # ---- anchor dropout (signal = linear luminance x cos(incidence) / (z / signal_z0)^2)
    signal_z0_m: float = _f(0.30, "ASSUMPTION", "reference range of the signal model")
    signal_z_exp: float = _f(2.0, "ASSUMPTION", "signal ~ (z / signal_z0_m)^-exp (2 = inverse-square; the ARKitScenes room-scale preset lowers it because inverse-square gives ~4x too many low-confidence pixels at 1-3 m)")
    signal_thr: float = _f(0.004, "FIT-FROM-real_dropout", "signal at which dropout probability is p_drop_max / 2")
    signal_width: float = _f(0.7, "FIT-FROM-real_dropout", "logistic width in ln(signal)")
    p_drop_max: float = _f(0.5, "FIT-FROM-real_dropout", "dropout probability for a vanishing signal")
    spec_lum: float = _f(0.85, "ASSUMPTION", "LINEAR luminance above which a dot may drop (specular / wet)")
    p_drop_spec: float = _f(0.1, "ASSUMPTION", "... with this probability (iphone_v2 value)")
    drop_mult: float = _f(1.0, "ASSUMPTION", "per-scan multiplier of every dropout probability (per-scan draw 0.5-1.5)")
    min_range_m: float = _f(0.12, "ASSUMPTION", "returns closer than this drop (iphone_v2 value)")
    max_range_m: float = _f(5.0, "ASSUMPTION", "returns farther than this drop")
    # ---- 2. densifier
    densify_inverse: bool = _f(False, "ASSUMPTION", "interpolate the anchors in inverse depth (planes are linear in 1/z, so oblique planes are reproduced exactly; plain depth interpolation leaves ~0.3-0.5 mm bumps at the anchor pitch on 60-degree tilted planes at 0.4 m)")
    data_bilinear: bool = _f(False, "ASSUMPTION", "anchors enter the densifier as sub-pixel bilinear data rows (False: a disc around the floored pixel, which puts the anchor depth up to 0.5 px off its true position: 0.4 mm of bump on a 30-degree plane at 0.4 m)")
    guide_sigma: float = _f(0.10, "FIT-FROM-real_edge_profile", "range sigma of the RGB edge weights (sRGB units, euclidean over channels)")
    w_floor: float = _f(1e-3, "FIT-FROM-real_edge_profile", "minimum neighbour weight (how much depth leaks across a strong RGB edge)")
    anchor_weight: float = _f(20.0, "ASSUMPTION", "data weight per anchor pixel against smoothness weights <= 1 (higher = anchors are followed exactly)")
    data_radius_px: float = _f(1.5, "ASSUMPTION", "an anchor constrains the pixels within this radius (the dot is not a point)")
    edge_blur_px: float = _f(0.5, "FIT-FROM-real_edge_profile", "gaussian blur of the densified map (iphone_v2 edge ramp is 1.2 px sd)")
    leak_strength_m: float = _f(0.0004, "FIT-FROM-real_texture_leak", "metres of depth per unit of RGB luminance high-pass (0 = no leak)")
    leak_scale_px: float = _f(3.0, "ASSUMPTION", "gaussian scale of the luminance high-pass")
    leak_dist0_px: float = _f(3.0, "ASSUMPTION", "leak grows as 1 - exp(-dist_to_anchor / leak_dist0_px)")
    # ---- 3. dense noise
    z0_m: float = _f(0.30, "ASSUMPTION", "reference range of the dense noise")
    dense_sigma_m: float = _f(0.000333, "FIT-FROM-flat_patch_noise", "dense per-pixel noise sd at z0, normal incidence; with the default anchor noise the TOTAL random flat-patch RMS at 0.3 m is 0.44 mm (calibrate_dense_sigma(0.00044, ...); the 0.44 mm target itself is an unsourced assumption)")
    dense_z_exp: float = _f(1.5, "ASSUMPTION", "noise ~ (z / z0)^exp")
    dense_blur_px: float = _f(0.7, "ASSUMPTION", "spatial correlation of the dense noise (sd renormalised afterwards)")
    inc_thr_deg: float = _f(45.0, "ASSUMPTION", "incidence beyond which dense noise grows (iphone_v1 value)")
    inc_k_deg: float = _f(15.7, "ASSUMPTION", "... x sqrt(1 + ((inc - thr)+ / k)^2) (iphone_v1 value)")
    lowconf_mult: float = _f(2.0, "ASSUMPTION", "dense noise multiplier on confidence < 2 pixels (iphone_v1: 3.1)")
    smooth_factor: float = _f(0.4, "ASSUMPTION", "smooth_depth keeps this fraction of the dense noise (as lidar.py)")
    # ---- confidence
    conf_mode: str = _f("fixed", "ASSUMPTION", '"fixed": score thresholds below; "quantile": per-frame quantiles hit the target fractions')
    conf_dist_ref_px: float = _f(8.0, "ASSUMPTION", "support distance (px) that scores 1")
    conf_spread_tol_m: float = _f(0.03, "ASSUMPTION", "spread of the 4 nearest anchors that scores 1 (grows 5 % with z)")
    conf_cons_tol_m: float = _f(0.01, "ASSUMPTION", "|dense - nearest anchor| that scores 1")
    conf_w: tuple = _f((1.0, 0.5, 0.5), "ASSUMPTION", "score weights: support distance, anchor spread, dense-vs-anchor disagreement")
    conf_thr: tuple = _f((4.50, 5.38), "FIT-FROM-real_confidence", "fixed mode: score >= thr[0] -> conf 1, >= thr[1] -> conf 0 (currently calibrate_conf_thresholds on 12 frames of the analytic plate scene to the target fractions)")
    target_conf1_frac: float = _f(0.005, "FIT-FROM-real_confidence", "target share of conf 1 pixels (iphone_v2 on the analytic plate scene: 2.1 % conf 1 + 0.5 % conf 0; targets are ~4x lower in total)")
    target_conf0_frac: float = _f(0.0015, "FIT-FROM-real_confidence", "target share of conf 0 pixels")

    def __post_init__(self):
        if self.grid_nx < 1 or self.grid_ny < 1 or self.n_footprint < 1:
            raise ValueError("grid and footprint sizes must be >= 1")
        if self.conf_mode not in ("fixed", "quantile"):
            raise ValueError(f"conf_mode {self.conf_mode!r}")

    # ---- bookkeeping
    @classmethod
    def provenance(cls) -> dict:
        return {f.name: f.metadata.get("prov", "ASSUMPTION") for f in fields(cls)}

    def record(self) -> dict:
        """for gt.json (tuples become lists)."""
        return asdict(self)

    def with_overrides(self, ov: dict) -> "LidarV3Params":
        names = {f.name: f for f in fields(self)}
        kw = {}
        for k, v in (ov or {}).items():
            if k not in names:
                raise KeyError(f"unknown lidar_v3 parameter {k!r}")
            kw[k] = tuple(v) if isinstance(getattr(self, k), tuple) else v
        return replace(self, **kw)

    @classmethod
    def from_json(cls, path_or_dict, base: "LidarV3Params | None" = None) -> "LidarV3Params":
        """Overrides from a JSON file ({field: value}, optionally nested under "lidar_v3" or "params") or a dict."""
        ov = path_or_dict
        if not isinstance(ov, dict):
            with open(os.fspath(path_or_dict)) as fh:
                ov = json.load(fh)
        for key in ("lidar_v3", "params"):
            if key in ov and isinstance(ov[key], dict):
                ov = ov[key]
        return (base or cls()).with_overrides(ov)

    @classmethod
    def preset(cls, name: str, base: "LidarV3Params | None" = None) -> "LidarV3Params":
        """Named override set from lidar_v3_presets.json ("arkit_room", "plate"); see the file's _doc."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lidar_v3_presets.json")) as fh:
            ov = json.load(fh)[name]
        return (base or cls()).with_overrides(ov)

    @classmethod
    def for_scan(cls, rng: np.random.Generator | None = None) -> "LidarV3Params":
        """Per-scan sensor: 5 fixed draws from rng (none when rng is None = median sensor), then overrides from env LIDAR_V3_PARAMS if set."""
        p = cls()
        if rng is not None:
            p = replace(p, field_seed=int(rng.integers(1 << 30)), translucent_bias_m=float(rng.uniform(0.001, 0.003)),
                        drop_mult=float(rng.uniform(0.5, 1.5)), anchor_sigma_scale=float(np.exp(rng.normal(0, 0.2))))
            rng.random()      # spare draw: keeps the stream length stable if a draw is added later
        pre = os.environ.get("LIDAR_V3_PRESET")
        if pre:
            p = cls.preset(pre, base=p)
        path = os.environ.get(ENV_OVERRIDES)
        return cls.from_json(path, base=p) if path else p


# ---- colour helpers -------------------------------------------------------------------------------------------------
def _srgb_to_lin(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def _lin_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def _lum_lin(rgb_lin: np.ndarray) -> np.ndarray:
    return 0.2126 * rgb_lin[..., 0] + 0.7152 * rgb_lin[..., 1] + 0.0722 * rgb_lin[..., 2]


def _is_srgb(rgb: np.ndarray) -> bool:
    return rgb.dtype == np.uint8


def guide_image(rgb: np.ndarray, w: int = D_W, h: int = D_H) -> np.ndarray:
    """(h, w, 3) float32 sRGB-encoded guide: area downsample of the render-resolution RGB (uint8 = sRGB, float = linear)."""
    a = rgb.astype(np.float32) / 255.0 if _is_srgb(rgb) else rgb.astype(np.float32)
    g = np.stack([_area_resize(a[..., c], w, h) for c in range(3)], -1)
    return (g if _is_srgb(rgb) else _lin_to_srgb(g)).astype(np.float32)


# ---- 1. anchors -----------------------------------------------------------------------------------------------------
def _vogel(n: int) -> np.ndarray:
    """n points in the unit disc, equal-area spiral: (n, 2) as (x, y), plus their radius."""
    k = np.arange(n) + 0.5
    r = np.sqrt(k / n)
    th = k * np.pi * (3 - np.sqrt(5))
    return np.stack([r * np.cos(th), r * np.sin(th)], 1)


def anchor_positions(rng: np.random.Generator, p: LidarV3Params) -> tuple[np.ndarray, np.ndarray]:
    """Dot centres (x, y) in depth-grid pixel coordinates (continuous, pixel centres at +0.5). Draws a per-frame phase and a jitter per dot."""
    cx, cy = D_W / p.grid_nx, D_H / p.grid_ny
    ph = rng.uniform(-0.5, 0.5, 2) * p.phase_range
    jit = rng.normal(0, p.jitter_frac, (2, p.grid_ny, p.grid_nx))
    ii, jj = np.meshgrid(np.arange(p.grid_nx), np.arange(p.grid_ny))
    ax = (ii + 0.5 + ph[0] + jit[0]) * cx
    ay = (jj + 0.5 + ph[1] + jit[1]) * cy
    return np.clip(ax, 0, D_W - 1e-3).ravel(), np.clip(ay, 0, D_H - 1e-3).ravel()


def sample_anchors(depth_hr, rgb, K, inc, rng, p, seg=None, translucent=(), c2w=None):
    """Anchor measurements. Returns (ax, ay, z, ok): positions (px), measured depths (nan where no return) and the boolean mask of anchors that returned."""
    H, W = depth_hr.shape
    sx, sy = W / D_W, H / D_H
    ax, ay = anchor_positions(rng, p)
    n = ax.size
    off = _vogel(p.n_footprint) * p.footprint_px                  # depth px
    beam = np.exp(-0.5 * (np.hypot(off[:, 0], off[:, 1]) / (p.beam_sigma_frac * p.footprint_px)) ** 2)
    px = np.clip(np.floor((ax[:, None] + off[None, :, 0]) * sx), 0, W - 1).astype(np.int64)
    py = np.clip(np.floor((ay[:, None] + off[None, :, 1]) * sy), 0, H - 1).astype(np.int64)
    z = depth_hr[py, px].astype(np.float64)                       # (n, m)
    ok_s = z > 0
    lum = _lum_lin(_srgb_to_lin(rgb[py, px].astype(np.float64) / 255.0) if _is_srgb(rgb) else rgb[py, px].astype(np.float64))
    bw = beam[None, :] * ok_s
    zs = np.where(ok_s, z, 1.0)
    w = bw * (lum + p.albedo_floor) / zs ** 2                     # return strength
    # dominant cluster: the sample whose +-cluster_m neighbourhood carries the most strength
    close = np.abs(zs[:, :, None] - zs[:, None, :]) <= p.cluster_m
    score = (close * w[:, None, :]).sum(2)
    best = np.argmax(np.where(ok_s, score, -1.0), 1)
    zb = zs[np.arange(n), best]
    inmode = (np.abs(zs - zb[:, None]) <= p.cluster_m) & ok_s
    wm = w * inmode
    z_mode = (wm * zs).sum(1) / np.maximum(wm.sum(1), 1e-30)
    z_mean = (w * zs).sum(1) / np.maximum(w.sum(1), 1e-30)
    zmax = np.where(ok_s, z, -np.inf).max(1)
    zmin = np.where(ok_s, z, np.inf).min(1)
    straddle = ok_s.any(1) & (zmax - zmin > p.edge_jump_m)
    mixes = rng.random(n) < p.blend_prob
    lam = np.where(straddle & mixes, rng.uniform(0.3, 1.0, n), 0.0)
    zr = z_mode + lam * (z_mean - z_mode)
    # dropout
    valid_frac = bw.sum(1) / beam.sum()
    Y = (bw * lum).sum(1) / np.maximum(bw.sum(1), 1e-30)
    ix, iy = np.clip(ax.astype(int), 0, D_W - 1), np.clip(ay.astype(int), 0, D_H - 1)
    cosi = np.cos(np.radians(np.clip(np.nan_to_num(inc[iy, ix], nan=0.0), 0, 89.5)))
    sig = np.maximum(Y, 1e-6) * cosi / (np.maximum(zr, 1e-3) / p.signal_z0_m) ** p.signal_z_exp
    pdrop = np.minimum(1.0, p.drop_mult * p.p_drop_max * expit((np.log(p.signal_thr) - np.log(sig + 1e-9)) / p.signal_width))
    pspec = np.where(Y > p.spec_lum, min(1.0, p.drop_mult * p.p_drop_spec), 0.0)
    u1, u2 = rng.random(n), rng.random(n)
    ok = (valid_frac >= p.min_valid_frac) & (u1 >= pdrop) & (u2 >= pspec) & (zr >= p.min_range_m) & (zr <= p.max_range_m) & ok_s.any(1)
    # noise, bias, translucency
    sigma = p.anchor_sigma_scale * (p.anchor_sigma_a_m + p.anchor_sigma_b * zr ** 2)
    zm = zr + rng.normal(0, 1, n) * sigma
    if (p.bias_amp_m or p.bias_amp_per_m) and c2w is not None:
        fx, fy, cx_, cy_ = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        cam = np.stack([(ax - cx_) / fx * zr, -(ay - cy_) / fy * zr, -zr], -1)
        c2w = np.asarray(c2w, float)
        xyz = cam @ c2w[:3, :3].T + c2w[:3, 3]
        zm = zm + (p.bias_amp_m + p.bias_amp_per_m * zr) * world_bias(xyz, p)
    if seg is not None and len(translucent) and p.translucent_bias_m:
        lab = np.asarray(seg)[np.clip(np.floor(ay * sy), 0, H - 1).astype(int), np.clip(np.floor(ax * sx), 0, W - 1).astype(int)]
        zm = zm + p.translucent_bias_m * np.isin(lab, list(translucent))
    zm = np.where(ok, zm, np.nan)
    return ax, ay, zm, ok


# ---- 2. densifier ---------------------------------------------------------------------------------------------------
def _disc_offsets(r: float) -> np.ndarray:
    k = int(np.floor(r))
    dy, dx = np.mgrid[-k:k + 1, -k:k + 1]
    m = dy ** 2 + dx ** 2 <= r * r + 1e-9
    return np.stack([dy[m], dx[m]], 1)


def densify(ax, ay, z, guide: np.ndarray, p: LidarV3Params, fallback: float = 0.4) -> np.ndarray:
    """Edge-aware least-squares interpolation of the anchors (z finite) over the (D_H, D_W) grid, guided by `guide` ((D_H, D_W, 3) sRGB-like)."""
    H, W = guide.shape[:2]
    n = H * W
    ok = np.isfinite(z)
    if not ok.any():
        return np.full((H, W), fallback, np.float32)
    g = guide.astype(np.float64)
    inv = 1.0 / (2 * p.guide_sigma ** 2)
    wh = np.maximum(np.exp(-((g[:, 1:] - g[:, :-1]) ** 2).sum(-1) * inv), p.w_floor)       # (H, W-1)
    wv = np.maximum(np.exp(-((g[1:] - g[:-1]) ** 2).sum(-1) * inv), p.w_floor)             # (H-1, W)
    idx = np.arange(n).reshape(H, W)
    r = np.concatenate([idx[:, :-1].ravel(), idx[:-1].ravel()])
    c = np.concatenate([idx[:, 1:].ravel(), idx[1:].ravel()])
    w = np.concatenate([wh.ravel(), wv.ravel()])
    deg = np.bincount(r, w, n) + np.bincount(c, w, n)
    if p.data_bilinear:
        # sub-pixel data: each anchor constrains the bilinear interpolation of its 4 neighbouring unknowns (pixel centres at i + 0.5)
        gx, gy = ax[ok] - 0.5, ay[ok] - 0.5
        x0, y0 = np.clip(np.floor(gx).astype(int), 0, W - 2), np.clip(np.floor(gy).astype(int), 0, H - 2)
        fx, fy = np.clip(gx - x0, 0.0, 1.0), np.clip(gy - y0, 0.0, 1.0)
        cols = np.stack([y0 * W + x0, y0 * W + x0 + 1, (y0 + 1) * W + x0, (y0 + 1) * W + x0 + 1], 1)
        bw = np.stack([(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy], 1)
        na = int(ok.sum())
        B = sparse.coo_matrix((bw.ravel(), (np.repeat(np.arange(na), 4), cols.ravel())), shape=(na, n)).tocsr()
        zz = z[ok].astype(np.float64)
        Dm = (B.T @ B) * p.anchor_weight
        rhs = (B.T @ zz) * p.anchor_weight
        A = (sparse.coo_matrix((np.concatenate([-w, -w, deg]), (np.concatenate([r, c, np.arange(n)]), np.concatenate([c, r, np.arange(n)]))), shape=(n, n)).tocsr() + Dm).tocsc()
    else:
        # data term: each anchor constrains the pixels of its (discretised) footprint
        off = _disc_offsets(p.data_radius_px)
        cxp, cyp = np.floor(ax[ok]).astype(int), np.floor(ay[ok]).astype(int)
        py = np.clip(cyp[:, None] + off[None, :, 0], 0, H - 1)
        pxx = np.clip(cxp[:, None] + off[None, :, 1], 0, W - 1)
        pix = (py * W + pxx).ravel()
        zz = np.repeat(z[ok], off.shape[0])
        cs = np.bincount(pix, minlength=n) * p.anchor_weight
        rhs = np.bincount(pix, zz, n) * p.anchor_weight
        A = sparse.coo_matrix((np.concatenate([-w, -w, deg + cs]), (np.concatenate([r, c, np.arange(n)]), np.concatenate([c, r, np.arange(n)]))), shape=(n, n)).tocsc()
    d = splu(A).solve(rhs).reshape(H, W)
    return d.astype(np.float32)


# ---- 3. confidence --------------------------------------------------------------------------------------------------
def confidence_score(ax, ay, z, d_up: np.ndarray, p: LidarV3Params) -> np.ndarray:
    """Per-pixel score (higher = less trustworthy) from the anchor support. Monotone in the distance to the nearest valid anchor."""
    H, W = d_up.shape
    ok = np.isfinite(z)
    if not ok.any():
        return np.full((H, W), np.inf)
    k = int(min(4, ok.sum()))
    tree = cKDTree(np.stack([ax[ok], ay[ok]], 1))
    yy, xx = np.mgrid[0:H, 0:W]
    dist, nn = tree.query(np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1), k=k)
    dist, nn = dist.reshape(H * W, k), nn.reshape(H * W, k)
    zk = z[ok][nn]
    spread = zk.max(1) - zk.min(1)
    zref = np.maximum(d_up.ravel(), 0.05)
    cons = np.abs(d_up.ravel() - zk[:, 0])
    a, b, c = p.conf_w
    s = a * dist[:, 0] / p.conf_dist_ref_px + b * spread / (p.conf_spread_tol_m * (1 + 0.05 * zref / 0.3)) + c * cons / p.conf_cons_tol_m
    return s.reshape(H, W)


def confidence_from_score(s: np.ndarray, p: LidarV3Params) -> np.ndarray:
    if p.conf_mode == "quantile":
        t1 = float(np.quantile(s, 1 - p.target_conf1_frac - p.target_conf0_frac))
        t0 = float(np.quantile(s, 1 - p.target_conf0_frac))
    else:
        t1, t0 = p.conf_thr
    conf = np.full(s.shape, 2, np.uint8)
    conf[s >= t1] = 1
    conf[s >= t0] = 0
    return conf


def calibrate_conf_thresholds(frames, p: LidarV3Params, seed: int = 0) -> LidarV3Params:
    """Fit conf_thr so the share of conf 1 / conf 0 pixels over reference `frames` (list of (depth_hr, rgb, K_hr)) equals target_conf1_frac / target_conf0_frac."""
    ss = []
    for i, (dep, rgb, K_hr) in enumerate(frames):
        out = simulate_v3(dep, rgb, K_hr, np.random.default_rng([seed, i]), replace(p, conf_mode="fixed", conf_thr=(np.inf, np.inf)), want_score=True)
        ss.append(out["score"][out["clean"] > 0])
    s = np.concatenate(ss)
    t1 = float(np.quantile(s, 1 - p.target_conf1_frac - p.target_conf0_frac))
    t0 = float(np.quantile(s, 1 - p.target_conf0_frac))
    return replace(p, conf_thr=(t1, t0))


# ---- the sensor -----------------------------------------------------------------------------------------------------
def simulate_v3(depth_hr: np.ndarray, rgb: np.ndarray, K_hr: np.ndarray, rng: np.random.Generator, p: LidarV3Params = LidarV3Params(),
                c2w: np.ndarray | None = None, seg: np.ndarray | None = None, translucent: tuple | list = (), want_score: bool = False) -> dict[str, np.ndarray]:
    """Same contract as lidar.simulate. depth_hr: render-res z-depth (m, 0 = none); rgb: render-res (uint8 sRGB or float linear); K_hr render-res K;
    c2w true camera-to-world (Blender axes) for the persistent bias; seg + translucent as lidar.simulate. Deterministic given rng state and inputs.
    Returns depth, smooth_depth, conf, clean (+ anchors; + score when want_score)."""
    H, W = depth_hr.shape
    clean = downsample_depth(depth_hr)
    K = np.diag([D_W / W, D_H / H, 1.0]) @ K_hr
    valid = clean > 0
    with np.errstate(invalid="ignore", divide="ignore"):
        inc = np.nan_to_num(incidence_deg(clean, K), nan=0.0)

    ax, ay, zm, ok = sample_anchors(depth_hr, rgb, K, inc, rng, p, seg=seg, translucent=translucent, c2w=c2w)
    guide = guide_image(rgb)
    fallback = float(np.median(clean[valid])) if valid.any() else 0.4
    if p.densify_inverse:
        with np.errstate(divide="ignore", invalid="ignore"):
            w_up = densify(ax, ay, np.where(np.isfinite(zm) & (zm > 0), 1.0 / zm, np.nan), guide, p, 1.0 / max(fallback, 1e-3))
        d_up = (1.0 / np.maximum(w_up.astype(np.float64), 1e-3)).astype(np.float32)
    else:
        d_up = densify(ax, ay, zm, guide, p, fallback)
    if p.edge_blur_px > 0:
        d_up = ndimage.gaussian_filter(d_up, p.edge_blur_px).astype(np.float32)

    # support distance (px) to the nearest valid anchor, for the leak and the confidence
    okm = np.isfinite(zm)
    if okm.any():
        yy, xx = np.mgrid[0:D_H, 0:D_W]
        dist = cKDTree(np.stack([ax[okm], ay[okm]], 1)).query(np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1))[0].reshape(D_H, D_W)
    else:
        dist = np.full((D_H, D_W), 1e3)
    # RGB texture leak
    if p.leak_strength_m:
        lum = guide.astype(np.float64) @ np.array([0.2126, 0.7152, 0.0722])
        hp = lum - ndimage.gaussian_filter(lum, p.leak_scale_px)
        d_up = (d_up + p.leak_strength_m * hp * (1 - np.exp(-dist / p.leak_dist0_px))).astype(np.float32)

    score = confidence_score(ax, ay, zm, d_up, p)
    conf = confidence_from_score(score, p)
    conf[~valid] = 0

    # dense noise
    z = np.maximum(d_up, 0.02)
    wn = ndimage.gaussian_filter(rng.normal(0, 1, (D_H, D_W)), p.dense_blur_px) if p.dense_blur_px > 0 else rng.normal(0, 1, (D_H, D_W))
    wn /= wn.std() + 1e-12
    sig = p.dense_sigma_m * (z / p.z0_m) ** p.dense_z_exp * np.sqrt(1 + (np.maximum(inc - p.inc_thr_deg, 0) / p.inc_k_deg) ** 2)
    sig = sig * np.where(conf < 2, p.lowconf_mult, 1.0)
    noise = wn * sig
    depth = np.maximum(d_up + noise, 0.01)
    smooth = np.maximum(d_up + p.smooth_factor * noise, 0.01)
    out = {"depth": depth.astype(np.float32), "smooth_depth": smooth.astype(np.float32), "conf": conf, "clean": clean,
           "anchors": np.stack([ax[okm], ay[okm], zm[okm]], 1).astype(np.float32)}
    if want_score:
        out["score"] = score
    return out


def calibrate_dense_sigma(target_rms_m: float, p: LidarV3Params, z: float = 0.3, n_frames: int = 6, seed: int = 0) -> LidarV3Params:
    """Set dense_sigma_m so that the TOTAL random residual (output - clean) RMS on a flat, fronto-parallel, uniform-colour patch at range z equals target_rms_m, given the
    anchor noise already in p (the persistent bias is a per-scan error, not noise: it is switched off for the measurement). Quadrature solve from a measurement with dense noise off (exact: the two parts are independent)."""
    H, W = 192, 256
    K = np.array([[214.0, 0, W / 2], [0, 214.0, H / 2], [0, 0, 1.0]])
    dep = np.full((H, W), z, np.float32)
    rgb = np.full((H, W, 3), 128, np.uint8)
    p0 = replace(p, dense_sigma_m=0.0, bias_amp_m=0.0)
    res = np.concatenate([(lambda s: (s["depth"] - s["clean"])[8:-8, 8:-8].ravel())(simulate_v3(dep, rgb, K, np.random.default_rng([seed, i]), p0, c2w=np.eye(4))) for i in range(n_frames)])
    rest = float(np.sqrt(np.mean(res ** 2)))
    if rest >= target_rms_m:
        raise ValueError(f"anchor part alone is {rest * 1e3:.3f} mm RMS >= target {target_rms_m * 1e3:.3f} mm")
    return replace(p, dense_sigma_m=float(np.sqrt(target_rms_m ** 2 - rest ** 2)))
