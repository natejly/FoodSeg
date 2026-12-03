"""realcheck aggregation (local, numpy only): tables from the run JSONs of eval.realcheck_run.

    python -m eval.realcheck_agg ROOT --truth /home/nate/Thesis/data/demo_truth.json --out results/realcheck/agg [--tags base,norefine,...]

ROOT/<tag>/<scan>__n<n>_p<phase>.json.  Per (tag, scan, item name, n): values over the frame-grid phases (N printed); both volume conditions: raw = `volume_pipeline_ml`
(learned correction OFF; equals volume_ml when the correction did not apply) and corr = `volume_ml`.  Truth: data/demo_truth.json (volume = mass / handbook density, NOT a measured volume;
mass = weighed).  No confidence intervals are formed from N = 2 scans / 4 items: ranges and SDs over phases only.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def load(root: Path, tags=None):
    rows = []
    for tdir in sorted(p for p in root.iterdir() if p.is_dir()):
        if tags and tdir.name not in tags:
            continue
        for f in sorted(tdir.glob("*.json")):
            if ".lift" in f.name:
                continue
            r = json.loads(f.read_text())
            if "error" in r:
                rows.append({"tag": tdir.name, "scan": r["scan"], "n": r["n"], "phase": r["phase"], "error": r["error"]})
                continue
            sup = r.get("support", {})
            rf = (sup.get("pose_correct") or {}).get("refine") or {}
            pl = sup.get("plane") or {}
            for it in r["items"]:
                rows.append({"tag": tdir.name, "scan": r["scan"], "n": r["n"], "phase": r["phase"], "n_frames": r["n_frames"], "name": it["name"],
                             "raw": it.get("volume_pipeline_ml", it["volume_ml"]), "corr": it["volume_ml"], "env": it["volume_envelope_ml"],
                             "mass_corr": it.get("mass_g"), "mass_raw": (it.get("mass_g") or 0) * (it.get("volume_pipeline_ml", it["volume_ml"]) / it["volume_ml"]) if it["volume_ml"] else None,
                             "height_mm": it.get("height_mm"), "footprint_cm2": it.get("footprint_cm2"), "dish_dz_mm": (it.get("support_local") or {}).get("dish_dz_mm"),
                             "kcal_corr": it.get("kcal"), "density": it.get("density_used_g_ml"), "kind": it.get("kind"),
                             "refine_mode": rf.get("mode"), "tilt_deg": pl.get("tilt_deg"), "fallback": pl.get("gravity_fallback"),
                             "dish_mode": (sup.get("dish_surface") or {}).get("mode"), "dish_status": (sup.get("dish_surface") or {}).get("status"),
                             "n_items": len(r["items"]), "seconds": r.get("seconds"), "arm_info": r.get("arm_info")})
    return rows


def S(x):
    x = np.asarray([v for v in x if v is not None], float)
    if not len(x):
        return None
    return {"n": int(len(x)), "mean": float(x.mean()), "sd": float(x.std(ddof=1)) if len(x) > 1 else 0.0, "min": float(x.min()), "max": float(x.max()), "cv_pct": float(100 * x.std(ddof=1) / x.mean()) if len(x) > 1 and x.mean() else 0.0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tags", default=None)
    a = ap.parse_args(argv)
    truth = json.loads(a.truth.read_text())
    rows = load(a.root, a.tags.split(",") if a.tags else None)
    ok = [r for r in rows if "error" not in r]
    errs = [r for r in rows if "error" in r]
    g = defaultdict(list)
    for r in ok:
        g[(r["tag"], r["scan"], r["name"], str(r["n"]))].append(r)
    out = {"n_rows": len(ok), "n_errors": len(errs), "errors": errs[:5], "cells": {}}
    for (tag, scan, name, n), rs in sorted(g.items()):
        t = truth.get(scan, {}).get(name, {})
        c = {"tag": tag, "scan": scan, "item": name, "n_frames_req": n, "N_runs": len(rs), "frames_used": sorted({r["n_frames"] for r in rs})}
        for cond in ("raw", "corr"):
            s = S([r[cond] for r in rs]); c[cond] = s
            if s and t:
                c[cond]["err_pct_mean"] = 100 * (s["mean"] - t["volume_ml"]) / t["volume_ml"]
                c[cond]["err_pct_each"] = [100 * (r[cond] - t["volume_ml"]) / t["volume_ml"] for r in rs]
        for k in ("mass_raw", "mass_corr", "height_mm", "footprint_cm2", "dish_dz_mm", "kcal_corr"):
            c[k] = S([r[k] for r in rs])
        if t:
            c["truth"] = t
            for k in ("mass_raw", "mass_corr"):
                if c[k]:
                    c[k]["err_pct_mean"] = 100 * (c[k]["mean"] - t["mass_g"]) / t["mass_g"]
        c["refine_mode"] = sorted({str(r["refine_mode"]) for r in rs}); c["fallback_fires"] = int(sum(bool(r["fallback"]) for r in rs)); c["tilt_deg"] = S([r["tilt_deg"] for r in rs])
        c["dish_mode"] = sorted({str(r["dish_mode"]) + ":" + str(r["dish_status"]) for r in rs})
        out["cells"][f"{tag}|{scan}|{name}|{n}"] = c
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.with_suffix(".json").write_text(json.dumps(out, indent=1, default=float))
    # markdown
    L = [f"N runs (item rows) = {len(ok)}, run errors = {len(errs)}", ""]
    L += ["| tag | scan | item | frames | N runs | raw mean (SD) mL [min,max] | raw err % | corr mean (SD) mL | corr err % | raw CV % | truth mL |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    def key(c):
        return (c["tag"], c["scan"], c["item"], 10**6 if c["n_frames_req"] == "all" else int(c["n_frames_req"]))
    for c in sorted(out["cells"].values(), key=key):
        r, k = c["raw"], c["corr"]
        L.append(f"| {c['tag']} | {c['scan'][9:15]} | {c['item']} | {c['n_frames_req']} | {c['N_runs']} | {r['mean']:.1f} ({r['sd']:.1f}) [{r['min']:.1f}, {r['max']:.1f}] | {r.get('err_pct_mean', float('nan')):+.1f} | {k['mean']:.1f} ({k['sd']:.1f}) | {k.get('err_pct_mean', float('nan')):+.1f} | {r['cv_pct']:.1f} | {c.get('truth', {}).get('volume_ml', '')} |")
    a.out.with_suffix(".md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
