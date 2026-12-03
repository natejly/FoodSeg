"""madima track step C2: simulated-sensor twins of the real views.

For every registered Madima23 view the project's simulated LiDAR models (`iphone_v2`, `lidar_v3b` low / nominal / high persistent-bias level) are run on the SAME ground-truth depth and the
SAME RGB (the registered GT render of eval.madima_depth.render_gt), pushed through the dataset's own file format (3x bilinear up-sampling of the 256 x 192 output to 768 x 576 -- an ASSUMPTION,
the real native resolution is not documented -- then the affine of the real view's fit and the 8-bit PNG level grid), and analysed with EXACTLY the code that analyses the real depth
(eval.madima_depth_run.analyse: same regions, same affine fit, same statistics).  Differences between a twin and the real view are then differences of the sensor, not of the
estimator -- except that the twin's pose is exact by construction while the real view's is estimated (the real numbers carry that registration residual: an upper bound for the sensor).

    python -I -m eval.madima_twin --root DATA --reg REG --depth DEPTH_OUT --out OUT [--views Meal03:40 ...] [--seeds 2] [--shard i --nshards n]
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import madima_depth as D
from eval import madima_depth_run as DR
from eval import madima_io as IO

PRESETS = ("iphone_v2", "v3b_low", "v3b_nom", "v3b_high")
M_ROT = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # portrait camera axes -> axes of the image rotated 90 deg counter-clockwise (derived in the module notes)


def sim_inputs(ctx: DR.ViewContext):
    """(depth_hr m, rgb, K_hr, c2w_blender m) for the simulator: landscape (576 x 768) rotation of the portrait GT render and camera."""
    gt = ctx.gt
    z = gt["z_mm"] / 1000.0
    z = np.where(np.isfinite(z), z, 0.0).astype(np.float32)
    depth_hr = np.ascontiguousarray(np.rot90(z, 1))
    rgb = np.ascontiguousarray(np.rot90(ctx.v["rgb"], 1))
    Hp, Wp = z.shape
    f = float(gt["f"])
    K = np.array([[f, 0, Hp / 2.0], [0, f, Wp / 2.0], [0, 0, 1.0]])          # ARKit / simulator convention: pixel centres at index + 0.5
    R_cv = gt["R"] @ M_ROT
    c2w = np.eye(4)
    c2w[:3, :3] = R_cv @ np.diag([1.0, -1.0, -1.0])
    c2w[:3, 3] = gt["C"] / 100.0
    return depth_hr, rgb, K, c2w


def make_params(preset: str, seed: int):
    from synth.lidar import LidarParams
    rng = np.random.default_rng(1000 + seed)
    if preset == "iphone_v2":
        return LidarParams.for_profile("iphone_v2", rng)
    from synth.lidar_v3 import LidarV3Params
    return LidarV3Params.preset(preset, base=LidarV3Params.for_scan(rng))


def simulate_twin(ctx: DR.ViewContext, preset: str, seed: int, inputs=None) -> np.ndarray:
    """Simulated depth in the FILE's geometry: (768, 576) metres float32, 0 = invalid."""
    import cv2
    from synth.lidar import simulate
    depth_hr, rgb, K, c2w = inputs or sim_inputs(ctx)
    p = make_params(preset, seed)
    rng = np.random.default_rng(seed)
    out = simulate(depth_hr, rgb, K, rng, p, c2w=c2w)
    d = np.asarray(out["depth"], np.float32)                               # (192, 256) landscape
    port = np.ascontiguousarray(np.rot90(d, -1))                           # (256, 192) portrait
    up = cv2.resize(port, (D.W0, D.H0), interpolation=cv2.INTER_LINEAR)
    return up


def to_file_units(d_m: np.ndarray, a: float, b: float, s: float, valid: np.ndarray) -> np.ndarray:
    u = D.quantise_like_file(d_m * 1000.0, a, b, s)
    u = np.where((d_m > 0.02) & valid & (u > 0), u, 0.0)
    return u


def bias_factor(ctx: DR.ViewContext, seed: int = 0, n_fields: int = 3) -> dict:
    """Value of the low-frequency-bias estimator (D.bias_lowfreq) for the simulator's own persistent field at unit amplitude (1 mm rms, 30 mm scale), evaluated at the GT points of this view's
    pixels (table plane and plate): rms_real / factor = equivalent `bias_amp_m` in mm.  Mean over n_fields independent fields."""
    from synth.lidar import LidarParams, world_bias
    gt = ctx.gt
    R, C, f = gt["R"], gt["C"], gt["f"]
    dirs = D.ray_dirs_world(D.W0, D.H0, f, R)
    t = gt["z_mm"] / 10.0                                                   # cm, z-depth
    xyz = (C[None, None, :] + t[..., None] * dirs) / 100.0                  # metres, world frame
    out = {"table": [], "plate": []}
    for k in range(n_fields):
        p = LidarParams(field_seed=1234 + seed * 17 + k, bias_mix=(0.0, 1.0))
        fld = world_bias(np.nan_to_num(xyz), p).astype(np.float64) * 1.0     # unit-rms field in metres -> 1 mm rms amplitude: x 1 (value is in mm units of amplitude 1)
        err = np.where(np.isfinite(gt["z_mm"]), fld, np.nan)
        res = D.bias_lowfreq(err, ctx.regions, ctx.px_mm)
        for r in ("table", "plate"):
            out[r].append(res[r]["rms_mm"])
    return {r: float(np.nanmean(v)) for r, v in out.items()}


def run_view(root, meal, dist, reg, pose, real_json: dict, seeds: int) -> dict:
    ctx = DR.ViewContext(root, meal, dist, reg, pose).render()
    inputs = sim_inputs(ctx)
    a, b = real_json["real"]["affine"]["a"], real_json["real"]["affine"]["b_units_per_mm"]
    s = real_json["real"]["affine"]["s_quant_units"]
    valid = ctx.v["depth"] > 0
    out = {"meal": meal["meal"], "dist": dist, "twins": {}, "bias_factor": bias_factor(ctx)}
    for preset in PRESETS:
        out["twins"][preset] = []
        for sd in range(seeds):
            t0 = time.time()
            d = simulate_twin(ctx, preset, sd, inputs)
            units = to_file_units(d, a, b, s, valid)
            res, _ = DR.analyse(ctx, units, s)
            res["seed"] = sd
            res["seconds"] = round(time.time() - t0, 1)
            out["twins"][preset].append(res)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--depth", type=Path, required=True, help="output dir of madima_depth_run (pose/ and <view>.json)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", nargs="*", default=None)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
    for mid, d in views[a.shard::a.nshards]:
        f = a.out / f"{mid}_{d}.json"
        rj, pj, gj = a.depth / f"{mid}_{d}.json", a.depth / "pose" / f"{mid}_{d}.json", a.reg / f"{mid}_{d}.json"
        if f.exists() or not (rj.exists() and pj.exists() and gj.exists()):
            continue
        real = json.loads(rj.read_text())
        if "error" in real:
            continue
        t0 = time.time()
        try:
            r = run_view(a.root, meals[mid], d, json.loads(gj.read_text()), json.loads(pj.read_text()), real, a.seeds)
        except Exception as e:                                                             # noqa: BLE001
            r = {"meal": mid, "dist": d, "error": repr(e), "trace": traceback.format_exc()[-2000:]}
        r["seconds"] = round(time.time() - t0, 1)
        f.write_text(json.dumps(r, indent=1))
        print(mid, d, r.get("error") or "ok", r["seconds"], flush=True)


if __name__ == "__main__":
    main()
