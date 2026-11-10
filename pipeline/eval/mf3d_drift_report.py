"""Score drift-benchmark runs (run A, oracle names + GT masks) against the exact mesh volume, dev / held-out split.

    python -m eval.mf3d_drift_report GT_ROOT SPLIT.json LABEL=RAW_DIR [LABEL=RAW_DIR ...] [--out table.md] [--csv per_object.csv]

RAW_DIR holds A/orbit/<key>.json (mf3d_e2e_run). Per object: volume_ml = what the pipeline reports (carved when the gate
carved, else plane closing), plane = volume_envelope_ml (plane closing), carve = volume_carved_ml (when carved). Items summed
like geom_select (items with envelope > 0). bias = median signed %, APE = median / mean |%| vs the mesh volume.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def load(raw: Path, gt_root: Path) -> dict:
    out = {}
    for f in sorted((raw / "A" / "orbit").glob("*.json")):
        r = json.loads(f.read_text())
        if "error" in r or not r["result"]["items"]:
            out[r["key"]] = {"error": r.get("error", "no items")}
            continue
        res = r["result"]
        it = [i for i in res["items"] if i["volume_envelope_ml"] > 0] or res["items"]
        gt = json.loads((gt_root / r["key"] / "gt.json").read_text())
        c = res["support"].get("carve") or {}
        out[r["key"]] = dict(mesh=gt["mesh_vol"], vol=sum(i["volume_ml"] for i in it), plane=sum(i["volume_envelope_ml"] for i in it),
                             carve=sum(i["volume_carved_ml"] for i in it) if all(i.get("volume_carved_ml") is not None for i in it) else None,
                             used=c.get("used"), why=c.get("why", ""), sigma=c.get("sigma_mm"), tilt=res["support"]["plane"].get("tilt_deg"))
    return out


def st(rows, k):
    v = [r for r in rows if "error" not in r and r.get(k) is not None]
    if not v:
        return "-"
    b = np.array([100 * (r[k] - r["mesh"]) / r["mesh"] for r in v])
    return f"{np.median(b):+.1f} / {np.median(np.abs(b)):.1f} / {np.abs(b).mean():.1f} (n={len(v)})"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("gt_root", type=Path)
    ap.add_argument("split", type=Path)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args()
    split = json.loads(a.split.read_text())
    md = ["bias median / APE median / APE mean (%) vs exact mesh volume (watertight non-bowl, oracle name + GT masks)", "",
          "| run | split | reported vol | plane closing | carved | gate carved | gate sigma mm (median) | errors |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for spec in a.runs:
        label, d = spec.split("=", 1)
        data = load(Path(d), a.gt_root)
        for sp in ("dev", "test"):
            g = [v for k, v in data.items() if split.get(k) == sp]
            ok = [v for v in g if "error" not in v]
            carved = [v["used"] for v in ok if v["used"] is not None]
            sg = [v["sigma"] for v in ok if v["sigma"] is not None]
            md.append(f"| {label} | {sp} | {st(g, 'vol')} | {st(g, 'plane')} | {st(g, 'carve')} | {sum(carved)}/{len(carved)} | "
                      f"{np.median(sg) if sg else float('nan'):.1f} | {len(g) - len(ok)} |")
        rows += [dict(run=label, key=k, split=split.get(k), **v) for k, v in data.items()]
    txt = "\n".join(md) + "\n"
    print(txt)
    if a.out:
        a.out.write_text(txt)
    if a.csv and rows:
        keys = sorted({c for r in rows for c in r})
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
