"""Compare the MF3D run-A geometry before / after the plane-offset fix and the carving path.

    python -m eval.mf3d_geom_compare BASE_RAW FIX_RAW CARVE_RAW GT_ROOT XLSX --out results/metafood3d/e2e/runs/geom_compare

BASE_RAW  results/metafood3d/e2e/raw        (A/<variant>/<key>.json; original code, plane closing)
FIX_RAW   runs/geom_fix/raw                 (support-plane fix in fuse._K, run_meal --volume plane)
CARVE_RAW runs/geom_carve/raw               (same code, run_meal --volume carve: volume_ml = carved, mass from carved)
Metrics per object come from mf3d_e2e_report.run_row (same definitions as tables.md); signed bias = 100 (est - ref) / ref.
vol_mesh = watertight meshes only (exact ground truth), vol_sheet = sheet Volume. No constant is fitted here.
Writes OUT/per_object.csv and OUT/tables.md. Numpy only.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval.mf3d_e2e_report import Kcal, ape, load_sheet, run_row


def carved_sum(raw: dict) -> float | None:
    res = raw.get("result")
    if not res or not res["items"]:
        return None
    items = [i for i in res["items"] if i["volume_envelope_ml"] > 0] or res["items"]
    return sum(i["volume_carved_ml"] for i in items) if all("volume_carved_ml" in i for i in items) else None


def load(raw_dir: Path, gt_root: Path, kc: Kcal, config: str) -> list[dict]:
    rows = []
    for f in sorted((raw_dir / "A").glob("*/*.json")):
        raw = json.loads(f.read_text())
        gt = json.loads((gt_root / raw["key"] / "gt.json").read_text())
        r = run_row("A", raw["variant"], raw["key"], gt, raw, None, kc)
        r["config"] = config
        if not r["error"]:
            c = carved_sum(raw)
            r["vol_carved_ml"] = c
            # the volume the config reports as THE volume: carved (carve) else the plane-closed envelope
            r["vol_used_ml"] = c if c is not None else r["vol_env_ml"]
            r["vol_solid_used_ml"] = r["vol_solid_ml"]
            for ref, col in ((gt["mesh_vol"], "mesh"), (gt["vol_gt"], "sheet")):
                for nm in ("env", "used", "solid_used"):
                    v = r[{"env": "vol_env_ml", "used": "vol_used_ml", "solid_used": "vol_solid_used_ml"}[nm]]
                    r[f"bias_{nm}_{col}"] = 100 * (v - ref) / ref if ref and np.isfinite(ref) and ref > 0 else None
                    r[f"ape_{nm}_{col}"] = ape(v, ref)
            r["bias_mass"] = 100 * (r["mass_pipe_g"] - gt["weight_g"]) / gt["weight_g"]
        rows.append(r)
    return rows


def st(rows, col, signed=False):
    v = np.array([r[col] for r in rows if r.get(col) is not None and np.isfinite(r[col])], float)
    if not len(v):
        return "-"
    return f"{np.median(v):+.1f}" if signed else f"{np.median(v):.1f} / {v.mean():.1f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    for a in ("base", "fix", "carve", "gt_root", "xlsx"):
        ap.add_argument(a, type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    kc = Kcal(load_sheet(a.xlsx))
    rows = load(a.base, a.gt_root, kc, "baseline") + load(a.fix, a.gt_root, kc, "plane_fix") + load(a.carve, a.gt_root, kc, "plane_fix+carve")
    a.out.mkdir(parents=True, exist_ok=True)
    cols = sorted({k for r in rows for k in r})
    with open(a.out / "per_object.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    md = ["Run A (oracle name + GT masks), MF3D e2e. Medians of the signed bias (%) and median / mean APE (%).", ""]
    for scope, pred in (("non-bowl", lambda r: not r["bowl"]), ("all 299", lambda r: True)):
        for variant in ("orbit", "top1"):
            md += [f"### {variant}, {scope}", "",
                   "| config | volume | n mesh / sheet | bias vs mesh | APE vs mesh | bias vs sheet | APE vs sheet |", "|---|---|---|---|---|---|---|"]
            for cfg in ("baseline", "plane_fix", "plane_fix+carve"):
                g = [r for r in rows if r["config"] == cfg and r["variant"] == variant and not r["error"] and pred(r)]
                nm = sum(1 for r in g if r.get("ape_env_mesh") is not None)
                for label, key in (("envelope (plane closing)", "env"), ("solid est (env / ratio)", "solid_used"),
                                   ("carved = volume_ml", "used")):
                    if key == "used" and cfg != "plane_fix+carve":
                        continue
                    if key == "solid_used" and cfg == "plane_fix+carve":
                        label = "solid est of carved"
                    md.append(f"| {cfg} | {label} | {nm} / {len(g)} | {st(g, f'bias_{key}_mesh', True)} | {st(g, f'ape_{key}_mesh')} | "
                              f"{st(g, f'bias_{key}_sheet', True)} | {st(g, f'ape_{key}_sheet')} |")
            md += ["", "| config | n | mass_pipe bias | mass_pipe APE | kcal APE (oracle name) | kcal APE (true density x vol_env) |", "|---|---|---|---|---|---|"]
            for cfg in ("baseline", "plane_fix", "plane_fix+carve"):
                g = [r for r in rows if r["config"] == cfg and r["variant"] == variant and not r["error"] and pred(r)]
                md.append(f"| {cfg} | {len(g)} | {st(g, 'bias_mass', True)} | {st(g, 'ape_mass_pipe')} | {st(g, 'ape_kcal_oraclename')} | {st(g, 'ape_kcal_orcmass')} |")
            md.append("")
    (a.out / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
