"""NV-3D end-to-end benchmark tables (numpy only; runs on the Mac on rsynced JSONs).

    python -m eval.nv3d_report RAW OUT_MD

RAW = results/nv3d/e2e/raw with  gt/<key>.json (the scans' gt.json), runs/<name>/A/<variant>/<key>.json (mf3d_e2e_run A),
sam3d_<variant>/<key>.json (eval.mf3d_sam3d_eval rows). Volume = reported item volume_ml (carved or plane + underside correction).
Truth: closed-mesh volume (= weighed mass / synth density table by construction, see README) where the mesh is closed (after weld /
trimesh hole fill), else the ref volume (flagged, reported separately). Mass: pipeline mass_g vs the weighed mass_g.
Shape type (same rule as eval.mf3d_sam3d_report): pile = kind pile/topping/leaves, flat = min/max extent < 0.3, irregular = box-fill < 0.45.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

TYPES = ["rounded single", "flat", "pile", "irregular"]
# (label, run dir, variants)
METHODS = [("1 auto (carve, shell 0.7)", "auto", ("orbit", "top1")), ("2 auto, shell off", "auto_s0", ("orbit", "top1")),
           ("3 auto + pose-correct", "auto_pc", ("orbit",)), ("4 plane + underside", "plane", ("orbit", "top1")),
           ("5 SAM 3D shape fit", "sam3d", ("orbit", "top1"))]
DRIFT = [("auto (shell 0.7)", "d_s07"), ("auto, shell off", "d_s0"), ("auto + pose-correct (shell 0.7)", "d_s07_pc"), ("auto + pose-correct, shell off", "d_s0_pc")]


def shape_type(kind, extent_cm, fill):
    e = sorted(extent_cm)
    if kind in ("pile", "topping", "leaves"):
        return "pile"
    if e[0] / e[-1] < 0.3:
        return "flat"
    return "irregular" if fill < 0.45 else "rounded single"


def load(raw: Path):
    gt = {f.stem: json.loads(f.read_text()) for f in sorted((raw / "gt").glob("*.json"))}
    kind = {}
    est, mass = {}, {}                                   # (method, variant) -> key -> value
    for d in sorted((raw / "runs").glob("*")):
        for v in ("orbit", "top1"):
            for f in sorted((d / "A" / v).glob("*.json")):
                r = json.loads(f.read_text())
                if "error" in r or not r["result"]["items"]:
                    est.setdefault((d.name, v), {})[r["key"]] = None
                    continue
                it = r["result"]["items"][0]
                est.setdefault((d.name, v), {})[r["key"]] = r["result"]["totals"]["volume_ml"]
                mass.setdefault((d.name, v), {})[r["key"]] = r["result"]["totals"]["mass_g"]
                if d.name == "auto":
                    kind[r["key"]] = it["kind"]
    for v in ("orbit", "top1"):
        for f in sorted((raw / f"sam3d_{v}").glob("*.json")):
            r = json.loads(f.read_text())
            est.setdefault(("sam3d", v), {})[r["key"]] = r.get("a_clip")
    for k, g in gt.items():
        g["type"] = shape_type(kind.get(k, "single"), g["extent_cm"], g["gt_fill"])
    return gt, est, mass


def stats(keys, gt, e, field="vol_gt"):
    err = [100 * (e[k] - gt[k][field]) / gt[k][field] for k in keys if e.get(k) is not None]
    if not err:
        return None
    a = np.abs(err)
    return len(err), np.median(err), np.mean(err), np.median(a), a.mean(), np.percentile(a, 90)


def row(label, s, extra=""):
    return f"| {label} | " + (" | ".join(["-"] * 6) if s is None else f"{s[0]} | {s[1]:+.1f} | {s[2]:+.1f} | {s[3]:.1f} | {s[4]:.1f} | {s[5]:.1f}") + f"{extra} |"


HDR = "| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |\n|---|---|---|---|---|---|---|"


def main(raw: Path, out: Path):
    gt, est, mass = load(raw)
    closed = [k for k, g in gt.items() if g["truth_src"] != "ref"]
    refk = [k for k, g in gt.items() if g["truth_src"] == "ref"]
    L = [f"objects: {len(gt)} rendered; closed-mesh truth n={len(closed)}, ref-volume truth n={len(refk)} (flagged); types: " +
         ", ".join(f"{t} {sum(g['type'] == t for g in gt.values())}" for t in TYPES), ""]
    for v in ("orbit", "top1"):
        L += [f"### Volume vs closed-mesh truth, {v}", HDR]
        for lab, name, vs in METHODS:
            if v in vs:
                L.append(row(lab, stats(closed, gt, est.get((name, v), {}))))
        L += ["", f"### Volume vs ref volume (open meshes, flagged, n={len(refk)}), {v}", HDR]
        for lab, name, vs in METHODS:
            if v in vs:
                L.append(row(lab, stats(refk, gt, est.get((name, v), {}))))
        L.append("")
    for v in ("orbit", "top1"):
        L += [f"### Shape-type breakdown (closed-mesh truth), {v}: median signed % / median APE % (n)",
              "| method | " + " | ".join(TYPES) + " |", "|---|" + "---|" * len(TYPES)]
        for lab, name, vs in METHODS:
            if v in vs:
                cells = []
                for t in TYPES:
                    s = stats([k for k in closed if gt[k]["type"] == t], gt, est.get((name, v), {}))
                    cells.append("-" if s is None else f"{s[1]:+.1f} / {s[3]:.1f} ({s[0]})")
                L.append(f"| {lab} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["### Secondary: pipeline mass (oracle name, foodscan density table) vs weighed mass_g, all objects (volume methods 1, 2, 4)", HDR]
    for lab, name, vs in METHODS:
        for v in vs:
            if name in ("auto", "auto_s0", "plane"):
                L.append(row(f"{lab} / {v}", stats(list(gt), {k: {"m": g["mass_g"]} for k, g in gt.items()}, mass.get((name, v), {}), "m")))
    L += ["", "### Drifted orbit scans (depth sigma 2.8 mm, perturb_poses drift, translation RMS 4-21 mm): 2x2 shell x pose-correct, closed-mesh truth", HDR]
    for lab, name in DRIFT:
        L.append(row(lab, stats(closed, gt, est.get((name, "orbit"), {}))))
    L += ["", "per type (median signed / median APE, n):", "| method | " + " | ".join(TYPES) + " |", "|---|" + "---|" * len(TYPES)]
    for lab, name in DRIFT:
        cells = []
        for t in TYPES:
            s = stats([k for k in closed if gt[k]["type"] == t], gt, est.get((name, "orbit"), {}))
            cells.append("-" if s is None else f"{s[1]:+.1f} / {s[3]:.1f} ({s[0]})")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    out.write_text("\n".join(L) + "\n")
    with open(out.with_name("per_object.csv"), "w", newline="") as f:
        w = csv.writer(f)
        meths = [(n, v) for _, n, vs in METHODS for v in vs] + [(n, "orbit") for _, n in DRIFT]
        w.writerow(["key", "category", "type", "truth_src", "truth_ml", "ref_ml", "mass_g"] + [f"{n}/{v}" for n, v in meths])
        for k, g in gt.items():
            w.writerow([k, g["category"], g["type"], g["truth_src"], f"{g['vol_gt']:.2f}", f"{g['ref_vol']:.2f}", g["mass_g"]] +
                       [("" if est.get((n, v), {}).get(k) is None else f"{est[(n, v)][k]:.2f}") for n, v in meths])
    print(out.read_text())


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
