#!/usr/bin/env python3
"""Parameter sweeps of lidar_v3 against real ARKitScenes statistics (lidarsim task, ROOM-SCALE evidence).

    python -m eval.lidarsim_fit ROOT WORK REAL_JSON CONFIGS_JSON [--frames-per-scene 2] [--jobs 8]

CONFIGS_JSON: {"name": {"param": value, ...}, ...}.  For each config: simulate on ARKit highres depth + wide RGB
(eval.lidarsim_sim_on_arkit), run eval.lidarsim_arkit_stats, extract a fixed metric vector and print it next to the real one.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def metrics(j: dict) -> dict:
    m = {}
    d = j["d_confidence"]["levels"]
    m["conf0"] = d["0"]["frac"] if "0" in d else d.get(0, {}).get("frac")
    m["conf1"] = d["1"]["frac"]
    m["mad_far_mm"] = 1e3 * j["a_error"]["overall_far_from_edges_px"]["rstd_mad"]
    m["mad_near_mm"] = 1e3 * j["a_error"]["near_range_0p3_1p0_far"]["rstd_mad"]
    m["rmse_far_mm"] = 1e3 * j["a_error"]["overall_far_from_edges_px"]["rmse"]
    e = j["b_edge_profile"]["all"]["lowres"]
    m["edge_w_px"] = e.get("width_10_90_px_median_profile")
    m["fg_bleed_px"] = e.get("fg_bleed_px")
    m["bg_bleed_px"] = e.get("bg_bleed_px")
    r = j["b_edge_profile"]["rgb_edge_following"]
    m["rgb_slope"] = r["corr_low_vs_rgb_rigid_offset_removed"]["slope"]
    m["rgb_r"] = r["corr_low_vs_rgb_rigid_offset_removed"]["r"]
    m["edge_off_px"] = r["low_edge_offset_px"]["median_abs"]
    for row in j["c_bandpass_survival"]["rows"]:
        if row["sigma_px"] in (0.75, 1.5, 3.0):
            for c in ("0-2mm", "5-10mm"):
                if c in row:
                    m[f"bp{row['sigma_px']}_{c}"] = row[c]["slope_low_on_ref"]
            m[f"res{row['sigma_px']}_mm"] = row["0-2mm"]["rms_resid_mm"]
    s = j["d_confidence"]["spearman_with_conf"]
    m["conf_vs_abserr"] = s["abs_err"]["all_px"]
    m["conf_vs_edgedist"] = s["edge_dist_px"]["all_px"]
    return m


def run(name, ov, root, work, fps, boot=20):
    w = Path(work) / name
    w.mkdir(parents=True, exist_ok=True)
    env_py = [sys.executable, "-I"]
    sets = []
    for k, v in ov.items():
        if k == "_preset":
            sets += ["--preset", v]
        else:
            sets += ["--set", f"{k}={json.dumps(v)}"]
    subprocess.run(env_py + ["-c", f"import sys;sys.path.insert(0,{str(HERE.parent)!r});from eval.lidarsim_sim_on_arkit import main;main(sys.argv[1:])",
                             str(root), str(w / "sim"), "lidar_v3", "--frames-per-scene", str(fps)] + sets, check=True, capture_output=True, env={"OMP_NUM_THREADS": "1", "PATH": "/usr/bin"})
    subprocess.run(env_py + [str(HERE / "lidarsim_arkit_stats.py"), "--root", str(w / "sim"), "--out", str(w / "out"), "--boot", str(boot)],
                   check=True, capture_output=True, env={"OMP_NUM_THREADS": "1", "PATH": "/usr/bin"})
    return metrics(json.load(open(w / "out" / "lidarsim_arkit_stats.json")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root"), ap.add_argument("work"), ap.add_argument("real_json"), ap.add_argument("configs")
    ap.add_argument("--frames-per-scene", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(argv)
    cfgs = json.load(open(a.configs))
    real = metrics(json.load(open(a.real_json)))
    with ThreadPoolExecutor(a.jobs) as ex:
        futs = {n: ex.submit(run, n, ov, a.root, a.work, a.frames_per_scene) for n, ov in cfgs.items()}
        res = {}
        for n, f in futs.items():
            try:
                res[n] = f.result()
            except Exception as e:  # noqa
                print("FAILED", n, repr(e)[:300])
    keys = list(real)
    print("%-18s" % "metric", "%10s" % "REAL", *["%10s" % n[:10] for n in res])
    for k in keys:
        print("%-18s" % k, "%10.4g" % (real[k] if real[k] is not None else float("nan")), *["%10.4g" % (res[n].get(k) if res[n].get(k) is not None else float("nan")) for n in res])
    json.dump({"real": real, "configs": cfgs, "results": res}, open(Path(a.work) / "fit_summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()
