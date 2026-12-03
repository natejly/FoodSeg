"""Runtime, memory and pose-error table of the number-of-views study (reads eval.tdsim_run JSONs; medians over scenes, with scene counts).

    python -m eval.tdsim_views_report --runs RUNS_VIEWS --out OUT.md
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np


def med(x):
    x = [v for v in x if v is not None and np.isfinite(v)]
    return float(np.median(x)) if x else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    lines = ["| variant | scenes | median seconds | median peak RSS MB | exported pose RMSE mm | refined pose RMSE mm | no-pose odometry RMSE mm | no-pose frames flagged bad % |", "|---|---|---|---|---|---|---|---|"]
    def key(p):
        m = re.match(r"(\w+?)_n(\d+)(?:_(\w+))?_gt", p.name)
        return (m.group(1), m.group(3) or "", int(m.group(2))) if m else (p.name, "", 0)
    for d in sorted(a.runs.glob("*_gt"), key=key):
        js = [json.loads(f.read_text()) for f in sorted((d / "tdsim").glob("*.json"))]
        js = [j for j in js if "error" not in j]
        if not js:
            continue
        pe = [j.get("pose_eval_arkit") or {} for j in js]
        po = [j.get("pose_eval") or {} for j in js]
        lines.append(f"| {d.name[:-3]} | {len(js)} | {med([j.get('seconds') for j in js]):.0f} | {med([j.get('max_rss_mb') for j in js]):.0f} | "
                     f"{med([(p.get('exported') or {}).get('trans_rmse_mm') for p in pe]):.1f} | {med([(p.get('refined') or {}).get('trans_rmse_mm') for p in pe]):.1f} | "
                     f"{med([p.get('trans_rmse_mm') for p in po]):.1f} | {med([100 * p['n_bad'] / p['n_frames'] for p in po if p.get('n_frames')]):.0f} |")
    a.out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
