"""Simulated iPhone FRONT TrueDepth (structured-light) depth sensor, profile "truedepth_v1".

Separate from synth/lidar.py (the rear-LiDAR model, untouched: the iphone_v2 profile must stay bit-identical). The only things taken from lidar.py
are generic helpers (area downsampling, incidence angle, world-frame bias field, edge ramp). Every parameter and its provenance is in
docs/TRUEDEPTH_SIM.md; the short version, per field of TruedepthParams below (S = sourced, A = assumed / sensitivity parameter).

Pipeline per frame (all at the output grid, default 640x480, fed from the render-resolution clean depth):
  1. area-downsample the clean depth (mixed pixels at depth edges, i.e. flying pixels);
  2. edge blending: gaussian blend across depth discontinuities (newer iPhones show smoothed edges; forum evidence only);
  3. axial noise sigma(z) = sigma0 * (z / z0)^p (white, lightly correlated) x (1 + sat_gain * colour saturation), plus a small smooth bias field that is
     persistent in the world frame (so multi-view fusion cannot average it away) with the same z law;
  4. holes (value 0, NOT smeared like ARKit LiDAR): dark / specular / grazing surfaces, random speckle, outside [min_range, max_range],
     and projector shadows: the dot projector sits `baseline_m` to the +x side of the IR camera; a pixel the projector cannot see is a hole;
  5. optional Apple-style spatial filter -> smooth_depth (depth-aware gaussian, small-hole fill).
No confidence map: real TrueDepth (AVDepthData) has none, the scan writer omits conf/ (the loader then skips confidence masking).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from types import SimpleNamespace

import numpy as np
from PIL import Image
from scipy import ndimage

from .lidar import _area_resize, _edge_ramp, _unit, downsample_depth, incidence_deg, translucent_ids, world_bias

TD_W, TD_H = 640, 480        # S: TrueDepth depth map (AVDepthData / ARKit front camera) is 640x480


@dataclass
class TruedepthParams:
    profile: str = "truedepth_v1"
    width: int = TD_W
    height: int = TD_H
    # --- axial noise
    sigma0_m: float = 0.0010        # A (sweep 0.3 / 1.0 / 1.5 mm): SD at z0; sourced range: run-to-run SD ~1-1.5 mm, small-object form error SD 0.05-0.27 mm at 300 mm
    z0_m: float = 0.30              # S: the sourced accuracy numbers are at 300 mm
    sigma_exp: float = 1.5          # A (sweep 1..2): "grows faster than linearly with distance", no published law
    white_blur_px: float = 0.8      # A: spatial correlation of the white noise (std is renormalised afterwards)
    bias_m: float = 0.0005          # A: amplitude of the persistent smooth error at z0 (sourced: form errors 0.16-1.2 mm at 300 mm), same z law
    bias_mix: tuple = (0.3, 0.7)    # A: variance share of the ~6 mm and ~30 mm scale parts of the world bias field
    field_seed: int = 0
    # --- error STRUCTURE. "independent": white + small persistent bias (v1 default). "matched": the LiDAR iphone_v1/v2 error structure (smooth error split
    # sensor-fixed / world-persistent / per-frame, incidence growth, low-confidence-style boosted pixels, per-scan drawn magnitude and shares), magnitude
    # sigma0_m (z law applied) and grid 640x480 (spatial scales scaled x2.5 from the 256x192 depth px so the physical correlation lengths match).
    structure: str = "independent"
    lo_mix: tuple = (0.3, 0.4, 0.3)        # matched: fixed / persistent / per-frame variance shares (LiDAR fit medians; drawn per scan when an rng is given)
    scan_scale: float = 1.0                # matched: per-scan magnitude factor (LiDAR: lognormal sd 0.28, clipped)
    fixed_scale_px: float = 30.0           # matched: LiDAR 12 px at 256 wide x 2.5
    frame_scale_px: float = 20.0           # matched: LiDAR 8 px x 2.5
    hp_sigma_m: float = 0.0001
    lo_thr_deg: float = 45.0
    lo_kth_deg: float = 15.7
    lowconf_mult: float = 3.1
    conf_logit: tuple = (0.594, -0.216, -3.92)
    # --- sampling of the clean depth onto the output grid: "median" = median of the valid render pixels in each output footprint (no mixing of depths across
    # a discontinuity: structured light does not average across edges), "area" = area mean (mixed pixels), "nearest" = centre sample
    downsample: str = "median"
    sat_gain: float = 0.3           # A: "saturated colours slightly worse": sigma x (1 + sat_gain * saturation)
    translucent_bias_m: float = 0.0015   # A: structured light also reads deep on translucent food (parity with the LiDAR model, 1-3 mm there)
    # --- structured-light geometry
    shadows: bool = True            # A (on / off): projector-camera occlusion shadows
    baseline_m: float = 0.025       # A (sweep): projector-camera baseline; unsourced, ~2.5 cm is a plausible notch-scale value
    shadow_tol_m: float = 0.003     # numerical: depth difference below which two pixels in one projector bin are the same surface
    # --- edges
    edge_blend: bool = True         # A (on / off)
    edge_sigma_px: float = 1.0      # A: gaussian blend width across depth jumps (output pixels)
    edge_shift_px: float = 0.0
    edge_jump_m: float = 0.01       # depth step in a 3x3 window that counts as a discontinuity
    # --- dropout (value 0)
    dark_lum: float = 0.06          # luminance below which the IR return is weak (S: black surfaces fail; threshold A)
    p_drop_dark: float = 0.7        # A
    spec_lum: float = 0.95          # A: specular highlights
    p_drop_spec: float = 0.3        # A
    grazing_deg: float = 78.0       # A: incidence beyond which the dot pattern is lost
    p_drop_grazing: float = 0.5     # A
    p_speckle: float = 0.003        # A: random single-pixel dropouts
    drop_mult: float = 1.0
    min_range_m: float = 0.14       # S: specified range 140-1000 mm
    max_range_m: float = 1.0        # S
    # --- Apple-style spatial filter (smooth_depth/), A
    filter_sigma_px: float = 1.5
    filter_tol_m: float = 0.004
    fill_min_neighbours: int = 8    # holes with at least this many valid 5x5 neighbours (and a tight spread) are filled in smooth_depth

    def record(self) -> dict:
        return asdict(self)

    @classmethod
    def for_profile(cls, profile: str = "truedepth_v1", rng: np.random.Generator | None = None, **over) -> "TruedepthParams":
        if profile != "truedepth_v1":
            raise ValueError(f"unknown profile {profile!r}")
        p = cls(field_seed=int(rng.integers(1 << 30)) if rng is not None else 0)
        p = replace(p, **over) if over else p
        if p.structure == "matched" and rng is not None:       # per-scan draws, same distributions as LiDAR iphone_v1
            a, b = float(rng.uniform(0.2, 0.4)), float(rng.uniform(0.3, 0.5))
            p = replace(p, lo_mix=(a, b, 1 - a - b), scan_scale=float(np.clip(np.exp(rng.normal(0, 0.28)), 0.6, 1.9)))
        return p


def sample_depth(depth_hr: np.ndarray, w: int, h: int, mode: str) -> np.ndarray:
    """Render-resolution clean depth -> (h, w) grid. 'area': area mean of valid pixels; 'median': median of the valid pixels in the footprint (needs an integer
    factor, else falls back to nearest of the footprint centre); 'nearest': centre pixel. 0 = no depth."""
    H, W = depth_hr.shape
    if mode == "area":
        return downsample_depth(depth_hr, w, h)
    if mode == "median" and H % h == 0 and W % w == 0:
        fy, fx = H // h, W // w
        blk = depth_hr.reshape(h, fy, w, fx).transpose(0, 2, 1, 3).reshape(h, w, fy * fx).astype(np.float32)
        blk = np.where(blk > 0, blk, np.nan)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(blk, axis=2)
            n = np.isfinite(blk).sum(2)
        return np.where(n * 2 > fy * fx, med, 0.0).astype(np.float32)
    if mode in ("nearest", "median"):
        ys = ((np.arange(h) + 0.5) * H / h).astype(int)
        xs = ((np.arange(w) + 0.5) * W / w).astype(int)
        return depth_hr[np.ix_(ys, xs)].astype(np.float32)
    raise ValueError(mode)


def projector_shadow(depth: np.ndarray, K: np.ndarray, baseline_m: float, tol_m: float = 0.003) -> np.ndarray:
    """True where a valid camera pixel cannot be lit by the projector.

    The projector is at camera-frame +x by `baseline_m` (same orientation and focal length). A surface point at pixel column u, depth z projects to the
    projector column u - fx*b/z; per row, points sharing a projector pixel compete and only the nearest is lit (depth within tol_m counts as the same
    surface). For a step from a near surface z_f onto a far one z_b the shadow is fx*b*(1/z_f - 1/z_b) pixels wide, on the -x side of the near object.
    """
    h, w = depth.shape
    valid = depth > 0
    z = np.where(valid, depth, np.inf).astype(np.float64)
    up = np.arange(w)[None, :] - K[0, 0] * baseline_m / z
    bins = np.rint(up).astype(np.int64)
    ok = valid & (bins >= 0) & (bins < w)
    rows = np.broadcast_to(np.arange(h)[:, None], (h, w))
    flat = rows * w + np.where(ok, bins, 0)
    zmin = np.full(h * w, np.inf)
    np.minimum.at(zmin, flat[ok], z[ok])
    return ok & (z > zmin[flat] + tol_m)


def spatial_filter(d: np.ndarray, sigma_px: float, tol_m: float, fill_min: int = 8) -> np.ndarray:
    """Depth-aware gaussian smoothing over valid pixels (neighbours within tol_m of the centre) + fill of small holes; 0 stays 0 elsewhere."""
    r = max(1, int(np.ceil(2 * sigma_px)))
    h, w = d.shape
    pad = np.pad(d, r, mode="constant", constant_values=0.0)
    num = np.zeros_like(d, np.float64)
    den = np.zeros_like(d, np.float64)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            wgt = np.exp(-(dx * dx + dy * dy) / (2 * sigma_px ** 2))
            s = pad[r + dy:r + dy + h, r + dx:r + dx + w]
            m = (s > 0) & ((d <= 0) | (np.abs(s - d) <= tol_m))
            num += np.where(m, wgt * s, 0.0)
            den += np.where(m, wgt, 0.0)
    out = np.where((d > 0) & (den > 0), num / np.maximum(den, 1e-12), 0.0)
    holes = d <= 0
    if holes.any():        # fill: median of a 5x5 neighbourhood when it is mostly valid and tight
        nb = np.stack([np.pad(d, 2)[2 + dy:2 + dy + h, 2 + dx:2 + dx + w] for dy in range(-2, 3) for dx in range(-2, 3)])
        cnt = (nb > 0).sum(0)
        nbn = np.where(nb > 0, nb, np.nan)
        import warnings
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(nbn, 0)
            spread = np.nanmax(nbn, 0) - np.nanmin(nbn, 0)
        fill = holes & (cnt >= fill_min) & (spread <= 3 * tol_m)
        out = np.where(fill, med, out)
    return out.astype(np.float32)


def _bias_shim(p: TruedepthParams) -> SimpleNamespace:
    return SimpleNamespace(field_seed=p.field_seed, bias_mix=p.bias_mix)


def _matched_noise(d, valid, inc, zlaw, K, xx, yy, rng, p, c2w):
    """LiDAR iphone_v1/v2 error structure (synth.lidar.simulate, v1 branch) at TrueDepth magnitude and grid."""
    from scipy.special import expit
    a_, b_, c_ = p.conf_logit
    p_low = expit(a_ * np.maximum(inc - 45, 0) / 10 + b_ * np.maximum(d - 0.4, 0) / 0.1 + c_)
    low = (rng.random(d.shape) < p_low) & valid
    amp = (p.sigma0_m * p.scan_scale * zlaw * np.sqrt(1 + (np.maximum(inc - p.lo_thr_deg, 0) / p.lo_kth_deg) ** 2)
           * np.where(low, p.lowconf_mult, 1.0))
    fa, fw, ff = p.lo_mix
    f_fix = _unit(ndimage.gaussian_filter(np.random.default_rng([p.field_seed, 77]).normal(size=d.shape), p.fixed_scale_px))
    f_frm = _unit(ndimage.gaussian_filter(rng.normal(0, 1, d.shape), p.frame_scale_px))
    if c2w is not None:
        fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        cam = np.stack([(xx + 0.5 - cx) / fx * d, -(yy + 0.5 - cy) / fy * d, -d], -1)
        c2w = np.asarray(c2w, float)
        f_wld = _unit(world_bias(cam @ c2w[:3, :3].T + c2w[:3, 3], _bias_shim(p)))
    else:
        f_wld = _unit(ndimage.gaussian_filter(rng.normal(0, 1, d.shape), p.fixed_scale_px))
    hp = ndimage.gaussian_filter(rng.normal(0, 1, d.shape), 1.0)
    return amp * (np.sqrt(fa) * f_fix + np.sqrt(fw) * f_wld + np.sqrt(ff) * f_frm) + p.hp_sigma_m * hp / (hp.std() + 1e-12)


def simulate_truedepth(depth_hr: np.ndarray, rgb: np.ndarray, K_hr: np.ndarray, rng: np.random.Generator, p: TruedepthParams = TruedepthParams(),
                       c2w: np.ndarray | None = None, seg: np.ndarray | None = None, translucent: tuple | list = (),
                       clean: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """depth_hr: render-res z-depth (m, 0 = none); rgb: render-res uint8 (luminance / saturation for dropout); K_hr: render-res intrinsics (ARKit,
    pixel centres at +0.5); c2w: TRUE camera-to-world (Blender axes) for the persistent bias field; seg / translucent as in lidar.simulate.
    clean: optional precomputed clean grid depth. Returns depth, smooth_depth (float32, 0 = hole), clean (noise-free area-downsampled), K (output-grid intrinsics)."""
    H, W = depth_hr.shape
    ow, oh = p.width, p.height
    if clean is None:
        clean = sample_depth(depth_hr, ow, oh, p.downsample)
    K = np.diag([ow / W, oh / H, 1.0]) @ K_hr
    valid = clean > 0
    inc = incidence_deg(clean, K)
    yy, xx = np.mgrid[0:oh, 0:ow].astype(np.float32)

    d = _edge_ramp(clean, p) if p.edge_blend else clean

    # axial noise
    rgbf = rgb.astype(np.float32) / 255.0
    lum = _area_resize(rgbf.mean(-1), ow, oh)
    sat = _area_resize((rgbf.max(-1) - rgbf.min(-1)) / np.maximum(rgbf.max(-1), 1e-3), ow, oh)
    zlaw = (np.maximum(d, 1e-3) / p.z0_m) ** p.sigma_exp
    wn = rng.normal(0, 1, d.shape)
    if p.white_blur_px > 0:
        wn = ndimage.gaussian_filter(wn, p.white_blur_px)
        wn /= wn.std() + 1e-12
    noise = wn * p.sigma0_m * zlaw * (1 + p.sat_gain * sat)
    if p.structure == "matched":
        noise = _matched_noise(d, valid, inc, zlaw, K, xx, yy, rng, p, c2w)
    elif p.structure != "independent":
        raise ValueError(p.structure)
    if p.bias_m > 0 and p.structure == "independent":
        if c2w is not None:
            fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
            cam = np.stack([(xx + 0.5 - cx) / fx * d, -(yy + 0.5 - cy) / fy * d, -d], -1)
            c2w = np.asarray(c2w, float)
            f = _unit(world_bias(cam @ c2w[:3, :3].T + c2w[:3, 3], _bias_shim(p)))
        else:
            f = _unit(ndimage.gaussian_filter(rng.normal(0, 1, d.shape), 12.0))
        noise = noise + p.bias_m * zlaw * f
    if seg is not None and len(translucent) and p.translucent_bias_m:
        sd_ = np.asarray(Image.fromarray(seg.astype(np.uint8)).resize((ow, oh), Image.NEAREST))
        noise = noise + p.translucent_bias_m * np.isin(sd_, list(translucent))
    noisy = d + noise

    # holes
    m_ = p.drop_mult
    holes = (~valid) | (clean < p.min_range_m) | (clean > p.max_range_m)
    holes |= (lum < p.dark_lum) & (rng.random(d.shape) < min(1.0, m_ * p.p_drop_dark))
    holes |= (lum > p.spec_lum) & (rng.random(d.shape) < min(1.0, m_ * p.p_drop_spec))
    holes |= (inc > p.grazing_deg) & (rng.random(d.shape) < min(1.0, m_ * p.p_drop_grazing))
    holes |= rng.random(d.shape) < p.p_speckle
    if p.shadows and p.baseline_m > 0:
        holes |= projector_shadow(clean, K, p.baseline_m, p.shadow_tol_m)
    noisy = np.where(holes, 0.0, noisy).astype(np.float32)
    noisy[(noisy < p.min_range_m) | (noisy > p.max_range_m)] = 0.0
    smooth = spatial_filter(noisy, p.filter_sigma_px, p.filter_tol_m, p.fill_min_neighbours)
    return {"depth": noisy, "smooth_depth": smooth, "clean": clean.astype(np.float32), "K": K}
