#!/usr/bin/env python3
"""mf3_estimate: GPU-hour estimate of the EASY-single renders from MEASURED tables only (docs/MF3D_SINGLE.md section 0.9).

Per scene: the stock generation (T0), the T2 replay (32 frames) and the T6 replay (64 frames).  Inputs, all committed:
  results/confirm2cap/sizing.json   generation seconds of the accepted attempt of the first sealed set's plate scenes (mean, median, n = 311; scenes of 2-7 items)
  results/valcap/render_times.tsv   T2 render seconds of the validation scenes, per GPU model (first attempts)
T6 renders twice the frames of T2: its cost is taken as TWICE the T2 seconds of the same GPU (an upper bound: the fixed start-up cost is counted twice).
A retry allowance of 20 % of the scenes covers the scenes that fail a gate and are regenerated once (the T2 gate failure rate of the earlier sets was 7-11 %).
    python -m tools.mf3_estimate --objects results/mf3d/easy_objects.tsv --out results/mf3d/easy_estimate.json
"""
import argparse
import collections
import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RETRY_ALLOWANCE = 0.20


def estimate(n_scenes: int, sizing: dict, t2_rows: list[list[str]]) -> dict:
    gen_mean = float(sizing["generation_first_set"]["gen_secs_mean"])
    gen_median = float(sizing["generation_first_set"]["gen_secs_median"])
    by = collections.defaultdict(list)
    for r in t2_rows:
        if len(r) >= 6 and r[1] == "T2" and r[2] == "0":
            by[r[5]].append(float(r[3]))
    out = {"n_scenes": n_scenes, "retry_allowance": RETRY_ALLOWANCE, "generation_secs_mean": gen_mean, "generation_secs_median": gen_median,
           "generation_n": sizing["generation_first_set"]["n_gen_secs"], "per_gpu": {}}
    for gpu, v in sorted(by.items()):
        t2_mean = statistics.mean(v)
        per_scene_s = gen_mean + t2_mean + 2.0 * t2_mean
        out["per_gpu"][gpu] = {"t2_n": len(v), "t2_secs_mean": round(t2_mean, 1), "t2_secs_median": statistics.median(v), "t6_secs_assumed": round(2.0 * t2_mean, 1),
                               "per_scene_secs": round(per_scene_s, 1), "per_scene_gpu_h": round(per_scene_s / 3600, 3),
                               "total_gpu_h_with_retries": round(n_scenes * (1 + RETRY_ALLOWANCE) * per_scene_s / 3600, 1)}
    out["total_gpu_h_range"] = [min(g["total_gpu_h_with_retries"] for g in out["per_gpu"].values()), max(g["total_gpu_h_with_retries"] for g in out["per_gpu"].values())]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--objects", default=str(ROOT / "results/mf3d/easy_objects.tsv"))
    ap.add_argument("--out", default=str(ROOT / "results/mf3d/easy_estimate.json"))
    a = ap.parse_args(argv)
    n = sum(1 for _ in csv.DictReader(open(a.objects), delimiter="\t"))
    sizing = json.loads((ROOT / "results/confirm2cap/sizing.json").read_text())
    t2 = [ln.split("\t") for ln in (ROOT / "results/valcap/render_times.tsv").read_text().splitlines() if ln.strip()]
    res = estimate(n, sizing, t2)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps(res["total_gpu_h_range"]), "GPU-h for", n, "scenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
