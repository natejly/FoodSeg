"""Global-plane depth statistics (sigma_hat, per-frame offset SD, tilt) per scan and medians, for real / legacy v4 / v5 smoke.

    python -m eval.global_plane_stats OUT.json --real SCAN_DIR [...] --json LABEL=existing_depthstats.json [...]

--real: recomputed here with eval.errbudget_floor_depthstats.scan_stats (stride 6). --json: per-scan outputs of that same function
(errbudget_floor_depthstats) computed earlier (e.g. on the cluster, where the v4 / v5 scans live).
"""
import argparse
import json
from pathlib import Path

import numpy as np

from eval.errbudget_floor_depthstats import scan_stats

KEYS = ("sigma_hat_mm", "res_frame_offset_sd_mm", "res_tilt_deg_median")


def summarize(rows):
    rows = [r for r in rows if "error" not in r and r.get("sigma_hat_mm") is not None]
    return {"n": len(rows), "per_scan": {r["scan"]: {k: r[k] for k in KEYS} for r in rows},
            "median": {k: float(np.median([r[k] for r in rows])) for k in KEYS}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--real", nargs="*", type=Path, default=[])
    ap.add_argument("--json", nargs="*", default=[])
    a = ap.parse_args()
    res = {}
    if a.real:
        res["real (recomputed)"] = summarize([scan_stats(p, 6) for p in a.real])
    for s in a.json:
        label, f = s.split("=", 1)
        res[label] = summarize(json.loads(Path(f).read_text()))
    a.out.write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, v["n"], {m: round(x, 2) for m, x in v["median"].items()})


if __name__ == "__main__":
    main()
