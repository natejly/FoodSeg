"""corrfit follow-up 1: the three geometric estimators (stock gate, forced carve, plane closing) on the REAL weighed scans of the realcheck track.

    python -m eval.corrfit_dual_real run --scans DIR [DIR ...] --masks-from ROOT --out OUT [--n all,48] [--phases 4] [--work DIR]
    python -m eval.corrfit_dual_real table --runs OUT --truth demo_truth.json [--out PREFIX]

Reuses eval.realcheck_run read-only (NAMES, make_work, subset_positions: the stored SAM 3 masks with the oracle names kiwi / sweet potato, the symlink work copy, the frame subsets); the run_meal
call is the one of realcheck step 2 (shipped defaults, ARKit poses, merge by name, no VLM, learned correction OFF) with volume=auto (stock) and volume=carve (forced).  `item_volume_result` is
wrapped (as in eval.corrfit_dual_run) so every item records volume_plane_ml, the plane-closing volume with the underside correction, whichever path the scan took.
Per run the JSON keeps the gate (used, why, sigma_mm, margin_mm) and per item: volume_ml, volume_plane_ml, volume_envelope_ml, volume_carved_ml, carve_raw_ml, carve_model_ml, hidden_ml.
Truth = mass / handbook density (NOT a measured volume), N = 2 scans x 2 items.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import realcheck_run as RR
from eval.corrfit_dual_run import install_plane_capture

ITEM_KEYS = ("volume_ml", "volume_plane_ml", "volume_envelope_ml", "volume_carved_ml", "carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2", "height_mm", "kind")


def run_one(sc: Path, n, p: int, phases: int, mode: str, masks_from: Path, work_root: Path) -> dict:
    from foodscan.run_meal import run
    N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
    pos = RR.subset_positions(N, n, p, phases)
    work = work_root / f"{sc.name}__n{n or 'all'}_p{p}_{mode}"
    msrc = masks_from / sc.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(sc, msrc, work, pos)
    restore = install_plane_capture()
    t0 = time.time()
    try:
        r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode)
    finally:
        restore()
    import shutil
    shutil.rmtree(work, ignore_errors=True)
    c = ((r.get("support") or {}).get("carve")) or {}
    return {"scan": sc.name, "n": n or "all", "phase": p, "mode": mode, "n_frames": len(idx), "seconds": round(time.time() - t0, 1),
            "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "items": [{"name": it["name"], **{k: it.get(k) for k in ITEM_KEYS}} for it in r.get("items", [])],
            "pipeline_version": r.get("pipeline_version")}


def cmd_run(a):
    ns = [None if x == "all" else int(x) for x in a.n.split(",")]
    a.out.mkdir(parents=True, exist_ok=True)
    for sc, n, p in RR.jobs(a.scans, ns, a.phases):
        for mode in ("auto", "carve"):
            f = a.out / f"{sc.name}__n{n or 'all'}_p{p}_{mode}.json"
            if f.exists():
                continue
            try:
                r = run_one(sc, n, p, a.phases, mode, a.masks_from, a.work)
            except Exception as e:                                                           # noqa: BLE001
                r = {"scan": sc.name, "n": n or "all", "phase": p, "mode": mode, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
            f.write_text(json.dumps(r, indent=1, default=str))
            print(sc.name, n or "all", p, mode, r.get("gate"), [(i["name"], round(i["volume_ml"], 1)) for i in r.get("items", [])], flush=True)


def cmd_table(a):
    truth = json.loads(Path(a.truth).read_text())
    rows = []
    for f in sorted(Path(a.runs).glob("*_auto.json")):
        ra = json.loads(f.read_text())
        rc_f = f.with_name(f.name.replace("_auto.json", "_carve.json"))
        rc = json.loads(rc_f.read_text()) if rc_f.exists() else None
        if "error" in ra or rc is None or "error" in rc:
            continue
        cv = {i["name"]: i for i in rc["items"]}
        for it in ra["items"]:
            t = truth[ra["scan"]][it["name"]]["volume_ml"]
            c = cv.get(it["name"], {})
            env, plane = it["volume_envelope_ml"], it["volume_plane_ml"]
            rows.append({"scan": ra["scan"][:15], "n": ra["n"], "phase": ra["phase"], "item": it["name"], "truth_ml": t, "stock_ml": it["volume_ml"], "carve_ml": c.get("volume_ml"), "plane_ml": plane,
                         "envelope_ml": env, "gate_used": ra["gate"]["used"], "sigma_mm": ra["gate"]["sigma_mm"], "why": ra["gate"]["why"], "carve_raw_ml": c.get("carve_raw_ml"),
                         "carve_shell_ml": (c.get("carve_raw_ml") - c.get("carve_model_ml")) if c.get("carve_raw_ml") is not None and c.get("carve_model_ml") is not None else None,
                         "carve_hidden_ml": c.get("hidden_ml"), "plane_underside_ml": (env - plane) if env is not None and plane is not None else None,
                         "forced_carve_gate_why": rc["gate"]["why"]})
    import pandas as pd
    df = pd.DataFrame(rows)
    for k in ("stock", "carve", "plane"):
        df[f"{k}_err_pct"] = 100 * (df[f"{k}_ml"] / df["truth_ml"] - 1)
    out = Path(a.out) if a.out else None
    if out:
        df.to_csv(f"{out}_cells.csv", index=False)
    full = df[df["n"].astype(str) == "all"]
    L = ["| scan | item | truth mL | stock mL (err %) | carve forced mL (err %) | plane closing mL (err %) | stock gate | sigma mm (limit 12) | carve: shell / frac(hidden) mL | plane: underside mL |", "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in full.iterrows():
        L.append(f"| {r['scan']} | {r['item']} | {r['truth_ml']:.1f} | {r['stock_ml']:.1f} ({r['stock_err_pct']:+.1f}) | {r['carve_ml']:.1f} ({r['carve_err_pct']:+.1f}) | {r['plane_ml']:.1f} ({r['plane_err_pct']:+.1f}) | "
                 f"{'carve' if r['gate_used'] else 'plane closing'} | {r['sigma_mm']:.2f} | {r['carve_shell_ml']:.1f} / {r['carve_hidden_ml']:.1f} | {r['plane_underside_ml']:.1f} |")
    sub = df[df["n"].astype(str) != "all"]
    if len(sub):
        L += ["", "Frame subsets (n = 48, 4 phases): per scan-item cell, mean / range of the three volumes and of the gate's sigma:", "",
              "| scan | item | n runs | stock mL mean [min, max] | carve mL | plane mL | sigma mm [min, max] | runs on carve branch |", "|---|---|---|---|---|---|---|---|"]
        for (s, i), g in sub.groupby(["scan", "item"]):
            f3 = lambda c: f"{g[c].mean():.1f} [{g[c].min():.1f}, {g[c].max():.1f}]"            # noqa: E731
            L.append(f"| {s} | {i} | {len(g)} | {f3('stock_ml')} | {f3('carve_ml')} | {f3('plane_ml')} | {f3('sigma_mm')} | {int(g['gate_used'].sum())} / {len(g)} |")
    L.append("")
    L.append("Median absolute error over the four all-frame cells (N = 4, anecdote): " + ", ".join(f"{k} {full[f'{k}_err_pct'].abs().median():.1f} %" for k in ("stock", "carve", "plane")))
    txt = "\n".join(L)
    print(txt)
    if out:
        Path(f"{out}_table.md").write_text(txt + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--scans", type=Path, nargs="+", required=True)
    r.add_argument("--masks-from", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--work", type=Path, default=Path("/tmp/corrfit_real_work"))
    r.add_argument("--n", default="all,48")
    r.add_argument("--phases", type=int, default=4)
    t = sp.add_parser("table")
    t.add_argument("--runs", type=Path, required=True)
    t.add_argument("--truth", type=Path, required=True)
    t.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    (cmd_run if a.cmd == "run" else cmd_table)(a)


if __name__ == "__main__":
    main()
