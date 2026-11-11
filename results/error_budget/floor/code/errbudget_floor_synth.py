"""Floor audit C: how exact is the synthetic GT volume (v3 val+test 50 scenes, v4 50 scenes)? Local, numpy only.

    python -m eval.errbudget_floor_synth OUTDIR
Reads the scenes' gt.json (results/error_budget/synth/raw/synth/*/*/scans/<scene>/gt.json) for the scene lists of
raw/sam3d_synth_v3_C_off and raw/gate_synth_v4_off, plus the synth agent's items.csv (thick = column thickness of the GT surface samples).
Per item: spec volume (gt volume_ml, what is scored) vs scene volume (closed world mesh in its final pose, after settle/MPM).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

RAW = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/synth")


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    thick = {}
    for r in csv.DictReader(open(RAW / "items.csv")):
        thick[(r["scene"], int(r["id"]))] = r
    gtpath = {p.parent.name: p for p in (RAW / "raw/synth").glob("*/*/scans/*/gt.json")}
    rows = []
    for ds, root in (("v3", "sam3d_synth_v3_C_off"), ("v4", "gate_synth_v4_off")):
        for sd in sorted((RAW / "raw" / root / "scans").iterdir()):
            g = json.loads(gtpath[sd.name].read_text())
            for it in g["items"]:
                v, sv = it["volume_ml"], it["scene_volume_ml"]
                t = thick.get((sd.name, it["id"]))
                kind = (it.get("shape") or {}).get("kind")
                rows.append(dict(ds=ds, scene=sd.name, id=it["id"], name=it["name"], source=it["source"], kind=kind, spec_ml=v, scene_ml=sv,
                                 rel=100 * (sv / v - 1), off=it["off_container"], vsf=it.get("visible_surface_frac"),
                                 csf=it.get("contact_surface_frac"), env=it.get("volume_envelope_ml"), hull=it.get("volume_ml") and it.get("hull_volume_ml"),
                                 above_table=it.get("volume_above_table_ml"), above_cont=it.get("volume_above_container_ml"),
                                 thick_ml=(float(t["thick"]) if t and t.get("thick") not in (None, "", "nan") else None),
                                 stacked=(t or {}).get("stacked"), soft=(t or {}).get("soft"), leaf=(t or {}).get("leaf")))
    cols = list(rows[0])
    with open(out / "synth_gt_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)

    def stat(sel, lab):
        x = np.array([r["rel"] for r in sel])
        if len(x) == 0:
            return
        a = np.abs(x)
        print(f"{lab:38s} n={len(x):4d} spec-vs-scene |rel| median {np.median(a):5.2f}% mean {a.mean():5.2f}% p90 {np.percentile(a, 90):5.2f}% max {a.max():6.1f}%  frac>2%: {np.mean(a > 2):.2f} >5%: {np.mean(a > 5):.2f}  signed median {np.median(x):+.2f}%")

    for ds in ("v3", "v4"):
        base = [r for r in rows if r["ds"] == ds and r["spec_ml"] > 1 and not r["off"]]
        print(f"\n== {ds}: {len(base)} items (spec > 1 mL, on container)")
        stat(base, "all")
        for k in sorted({r["kind"] for r in base if r["kind"]}):
            stat([r for r in base if r["kind"] == k], f"kind={k}")
        for s in sorted({r["source"] for r in base}):
            stat([r for r in base if r["source"] == s], f"source={s}")
        nz = [r for r in base if r["thick_ml"]]
        if nz:
            x = np.array([100 * (r["thick_ml"] / r["spec_ml"] - 1) for r in nz])
            print(f"column-thickness volume of GT surface samples (2 mm cells) vs spec: n={len(nz)} median {np.median(x):+.1f}% |.| median {np.median(abs(x)):.1f}% p90 {np.percentile(abs(x), 90):.1f}%")
        e = np.array([r["env"] / r["spec_ml"] for r in base if r["env"]])
        print(f"envelope/spec (GT envelope_ratio) quantiles 10/50/90: {np.percentile(e, [10, 50, 90]).round(2)}  frac with ratio > 1.5: {np.mean(e > 1.5):.2f}")
        h = np.array([r["hull"] / r["spec_ml"] for r in base if r["hull"]])
        print(f"hull/spec quantiles 10/50/90: {np.percentile(h, [10, 50, 90]).round(2)}")
        d = np.array([r["above_table"] / r["spec_ml"] for r in base if r["above_table"] is not None])
        print(f"volume_above_table/spec quantiles 10/50/90: {np.percentile(d, [10, 50, 90]).round(3)}")
        vs = np.array([r["vsf"] for r in base if r["vsf"] is not None])
        print(f"visible_surface_frac quantiles 10/50/90: {np.percentile(vs, [10, 50, 90]).round(2)}")
        # sinking: part of the item below the container rim line
        ac = np.array([1 - r["above_cont"] / r["spec_ml"] for r in base if r["above_cont"] is not None])
        print(f"fraction of item volume below the container rim plane: quantiles 10/50/90 {np.percentile(ac, [10, 50, 90]).round(3)}")


if __name__ == "__main__":
    main()
