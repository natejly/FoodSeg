"""lidar_v3b calibration driver (docs/LIDAR_SIM_V3.md section 8): simulate a parameter set on the DEV tdsim scenes, run the label-free tool, compare with the real plate scans.

    python -m eval.lidarsim_calib sim   --gen GEN --scenes DEVLIST --out ROOT --name N --cfg CONFIGS.json [--n-scenes 12] [--jobs 4] [--real-dir results/lidarsim/labelfree]
    python -m eval.lidarsim_calib report --root ROOT --real-dir DIR [--names a,b,...] [--md OUT.md]
    python -m eval.lidarsim_calib terr  SCAN_DIR [...]            (temporal error correlation of simulated scans, indicative: sim frames are ~26 deg apart)

CONFIGS.json: {name: {"preset": "plate" | null, "set": {param: value, ...}}}.  `sim` writes ROOT/scans/<name>/<scene> (eval.lidarsim_refinalize.build, same inputs as the volume runs would see)
and ROOT/lf/<name>__<scene>.json (eval.lidarsim_labelfree run, group <name>), `report` reads the real plate scans' per-scan JSONs and prints every target of section 8.1
with its pass flag.  Only label-free statistics are computed: no mask, no volume.  Only DEV scenes may be listed (assert).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

TARGETS = [   # (id, label, key(s) in the label-free scalars, real-vs-sim pass rule: ("ratio", lo, hi) | ("abs", tol) | ("max", v) | ("min", v) | ("range", lo, hi))
    ("P1", "flat 9x9 patch RMS median (mm)", "patch_rms_med_mm", ("range", 0.105, 0.21)),
    ("P1a", "patch RMS 0.2-0.3 m (mm)", "patch_rms_z0.2-0.3_mm", ("info",)),
    ("P1b", "patch RMS 0.3-0.4 m (mm)", "patch_rms_z0.3-0.4_mm", ("info",)),
    ("P1c", "patch RMS 0.4-0.5 m (mm)", "patch_rms_z0.4-0.5_mm", ("info",)),
    ("P2", "3 px high-pass sigma (mm)", "acc_sigma_hp_mm", ("range", 0.16, 0.32)),
    ("P3a", "PSD slope 0.2-0.5 c/px", "psd_slope_high", ("abs", 0.5)),
    ("P3b", "PSD at 0.3 c/px (mm^2)", "psd_level_0p3_mm2", ("ratio", 0.5, 2.0)),
    ("P4a", "edge width median (px)", "edge_width_med_px", ("abs", 0.5)),
    ("P4b", "share of edges <= 1.5 px", "edge_frac_le_1p5", ("max", 0.01)),
    ("P5a", "edge RGB-gradient rank", "edge_rgb_rank_mean", ("min", 0.90)),
    ("P5b", "corr(log depth grad, RGB grad)", "corr_gd_gi", ("abs", 0.08)),
    ("P6a", "conf 2 share", "conf2_frac", ("ratio", 1 / 1.5, 1.5)),
    ("P6b", "conf 1 share", "conf1_frac", ("ratio", 1 / 1.5, 1.5)),
    ("P6c", "conf 0 share", "conf0_frac", ("ratio", 1 / 1.5, 1.5)),
    ("P7a", "low-conf px touching low-conf px", "lowconf_clustered_frac", ("min", 0.97)),
    ("P7b", "abs residual vs 7x7 median, low-conf non-edge (mm)", "lowconf_abs_res_mm", ("range", 0.35, 0.8)),
    ("P8", "temporal sigma 3-6 cm baseline, conf 2 (mm)", "tmp_c2_b3-6cm_sigma_mm", ("range", 1.3, 2.6)),
]


def _mean_group(files: list[str]) -> dict:
    vals: dict[str, list] = {}
    for f in files:
        sc = json.load(open(f))["scalars"]
        for k, v in sc.items():
            if isinstance(v, (int, float)) and np.isfinite(v):
                vals.setdefault(k, []).append(float(v))
    return {k: float(np.mean(v)) for k, v in vals.items()}


def _passes(rule, real, sim) -> str:
    if sim is None or not np.isfinite(sim):
        return "n/a"
    t = rule[0]
    if t == "info":
        return "-"
    ok = {"range": lambda: rule[1] <= sim <= rule[2], "abs": lambda: abs(sim - real) <= rule[1], "ratio": lambda: rule[1] <= sim / real <= rule[2],
          "max": lambda: sim <= rule[1], "min": lambda: sim >= rule[1]}[t]()
    return "PASS" if ok else "FAIL"


def _one(args):
    name, ov, gen, sid, out = args
    if ov.get("preset"):
        os.environ["LIDAR_V3_PRESET"] = ov["preset"]
    else:
        os.environ.pop("LIDAR_V3_PRESET", None)
    from eval.lidarsim_refinalize import build
    d = Path(out) / "scans" / name / sid
    if not (d / "gt.json").exists():
        build(Path(gen) / "scans" / sid, Path(gen) / "raw" / sid, d, seed=0, sets=[f"{k}={json.dumps(v)}" for k, v in (ov.get("set") or {}).items()])
    return str(d)


def cmd_sim(a):
    cfg = json.load(open(a.cfg))[a.name]
    ids = [s.strip() for s in open(a.scenes) if s.strip()]
    assert all(int(s[1:]) % 4 in (0, 1) for s in ids), "calibration inputs must be DEV scenes (scene number % 4 in 0,1)"
    ids = ids[: a.n_scenes]
    with ProcessPoolExecutor(a.jobs) as ex:
        dirs = list(ex.map(_one, [(a.name, cfg, a.gen, s, a.out) for s in ids]))
    lf = Path(a.out) / "lf"
    lf.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-u", "-m", "eval.lidarsim_labelfree", "run", "--group", a.name, "--out-dir", str(lf), "--max-frames", "24", "--jobs", str(a.jobs)] + dirs, check=True)


def cmd_report(a):
    real = _mean_group(sorted(glob.glob(os.path.join(a.real_dir, "real_ipad__*.json"))))
    lf = Path(a.root) / "lf"
    names = a.names.split(",") if a.names else sorted({Path(f).name.split("__")[0] for f in lf.glob("*__*.json")})
    sims = {n: _mean_group(sorted(glob.glob(str(lf / f"{n}__*.json")))) for n in names}
    keep = None
    if a.scene_filter:
        keep = {s.strip() for s in open(a.scene_filter) if s.strip()}
        keep = set(sorted(keep)[: a.n_scenes])
    for extra in a.extra or []:           # NAME=DIR of per-scan label-free JSONs (e.g. iphone_v2 / v3 groups from the earlier runs); filtered to the calibration scenes
        n, d = extra.split("=", 1)
        fs = sorted(glob.glob(os.path.join(d, f"{n}__*.json")))
        if keep is not None:
            fs = [f for f in fs if Path(f).stem.split("__")[1] in keep]
        sims[n] = _mean_group(fs)
        names.append(n)
    rows = ["| id | statistic | real | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
    npass = {n: 0 for n in names}
    nrule = 0
    for tid, label, key, rule in TARGETS:
        r = real.get(key)
        cells = []
        for n in names:
            s = sims[n].get(key)
            p = _passes(rule, r, s) if r is not None else "n/a"
            npass[n] += p == "PASS"
            cells.append("n/a" if s is None else f"{s:.4g} {p if p not in ('-',) else ''}".strip())
        nrule += rule[0] != "info"
        rows.append(f"| {tid} | {label} | {'n/a' if r is None else f'{r:.4g}'} | " + " | ".join(cells) + " |")
    rows.append("| | targets passed | | " + " | ".join(f"{npass[n]}/{nrule}" for n in names) + " |")
    out = "\n".join(rows)
    print(out)
    if a.md:
        Path(a.md).write_text(out + "\n")
    json.dump({"real": real, "sims": sims}, open(str(a.md or Path(a.root) / "report").replace(".md", "") + ".json", "w"), indent=1)


def terr_one(scan: Path, lags=(1, 2, 3)) -> dict:
    """Correlation of the pose-warped depth error (depth - gt/depth_clean) between frames i and i+lag using the TRUE poses (spec).  Indicative only: the simulated frames are ~26 deg apart
    (real ARKit frames 0.1 s apart move ~7 px), so this is NOT lag-matched to the real 0.55 / 0.39 / 0.30 / 0.22."""
    gt = json.loads((scan / "gt.json").read_text())
    src = Path(gt["depth_sensor"]["source_scan"]) if gt.get("depth_sensor") else scan
    spec = json.loads((src.parent.parent / "specs" / gt["scene_id"] / "spec.json").read_text())
    W2A = np.array(gt["world_to_arkit"])
    idx = gt.get("gt_frame_map") or list(range(len(spec["camera"]["c2w"])))
    G = [W2A @ np.array(spec["camera"]["c2w"][i]) for i in idx]
    K = np.array(spec["camera"]["K"])
    # render-res K -> 256x192
    Wh, Hh = 1920, 1440                                                       # tdsim render resolution (res_scale 1.0)
    fx, fy, cx, cy = K[0, 0] * 256 / Wh, K[1, 1] * 192 / Hh, K[0, 2] * 256 / Wh, K[1, 2] * 192 / Hh
    n = len(G)
    rd = lambda sub, k: np.fromfile(scan / sub / f"{k:06d}.f32", "<f4").reshape(192, 256)           # noqa: E731
    E = [np.where((rd("depth", k) > 0) & (rd("gt/depth_clean", k) > 0), rd("depth", k) - rd("gt/depth_clean", k), np.nan) for k in range(n)]
    C = [rd("gt/depth_clean", k) for k in range(n)]
    uu, vv = np.meshgrid(np.arange(256) + 0.5, np.arange(192) + 0.5)
    out = {}
    for lag in lags:
        xs, ys = [], []
        for i in range(0, n - lag):
            j = i + lag
            d = C[i]
            ok = d > 0
            cam = np.stack([(uu - cx) / fx * d, -(vv - cy) / fy * d, -d, np.ones_like(d)], -1)[ok]
            w = cam @ G[i].T
            cj = w @ np.linalg.inv(G[j]).T
            z = -cj[:, 2]
            good = z > 0.05
            u = cj[:, 0] / np.where(good, z, 1) * fx + cx
            v = -cj[:, 1] / np.where(good, z, 1) * fy + cy
            ui, vi = np.floor(u).astype(int), np.floor(v).astype(int)
            good &= (ui >= 0) & (ui < 256) & (vi >= 0) & (vi < 192)
            ei = E[i][ok][good]
            ej = E[j][vi[good], ui[good]]
            dj = C[j][vi[good], ui[good]]
            m = np.isfinite(ei) & np.isfinite(ej) & (np.abs(dj - z[good]) < 0.003) & (np.abs(ei) < 0.03) & (np.abs(ej) < 0.03)
            xs.append(ei[m]); ys.append(ej[m])
        x, y = np.concatenate(xs), np.concatenate(ys)
        out[lag] = {"n": int(x.size), "r": float(np.corrcoef(x, y)[0, 1]) if x.size > 100 else None, "std_mm": float(1e3 * np.std(x)) if x.size else None}
    return out


def cmd_terr(a):
    res = {s: terr_one(Path(s)) for s in a.scans}
    for s, r in res.items():
        print(s, json.dumps(r))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sim")
    s.add_argument("--gen", required=True), s.add_argument("--scenes", required=True), s.add_argument("--out", required=True), s.add_argument("--name", required=True), s.add_argument("--cfg", required=True)
    s.add_argument("--n-scenes", type=int, default=12), s.add_argument("--jobs", type=int, default=4)
    r = sp.add_parser("report")
    r.add_argument("--root", required=True), r.add_argument("--real-dir", required=True), r.add_argument("--names", default=""), r.add_argument("--md"), r.add_argument("--extra", nargs="*"), r.add_argument("--scene-filter"), r.add_argument("--n-scenes", type=int, default=12)
    t = sp.add_parser("terr")
    t.add_argument("scans", nargs="+"), t.add_argument("--json")
    a = ap.parse_args(argv)
    {"sim": cmd_sim, "report": cmd_report, "terr": cmd_terr}[a.cmd](a)


if __name__ == "__main__":
    main()
