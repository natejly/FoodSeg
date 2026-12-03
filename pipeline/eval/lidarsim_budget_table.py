"""One component-budget table across sensor models (lidarsim follow-up, docs/LIDAR_SIM_V3.md section 10).  Reads eval.surfbias_run outputs (used as is) and aggregates with the
unchanged eval.surfbias_agg functions; own file, nothing of the surfbias agent edited.

    python -m eval.lidarsim_budget_table --runs ROOT --tags lidar,v3b_nom,lidclean --rungs B,P --list DEVLIST --out OUT_DIR [--boot 2000] [--base lidar]

Per rung: (1) components (support, top, side, bottom_vis, hidden, hidden_model, far, shell, + neighbour / deep / mesh_closing / residual) x sensor, median % of V_true with scene-clustered
95 % bootstrap CI over the items every sensor has (same (scene, item) rows for all sensors), TOTAL signed % and strict APE; (2) the same split by pipeline path (`path`: carve vs plane-closing);
(3) paired per-item difference of each component vs the base sensor (median of differences, same items) so a component that moves with the sensor model is visible.
Writes OUT_DIR/table.md and table.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.surfbias_agg import GROUPS, boot_ci, fmt, group_vals, load_rows

COMPS = ["support", "top", "side", "bottom_vis", "hidden", "hidden_model", "far", "shell", "neighbour", "deep", "mesh_closing", "residual"]


def pct(rows, c):
    return np.array([100 * (r.get(c, 0.0) or 0.0) / r["gt_ml"] for r in rows])


def block(R: dict, tags: list[str], boot: int, title: str, md: list, js: dict, base: str):
    md += [f"#### {title}", "", "| component | " + " | ".join(f"{t} (n={len(R[t])})" for t in tags) + " |", "|---|" + "---|" * len(tags)]
    sc = {t: [r["scene"] for r in R[t]] for t in tags}
    for c in COMPS + ["TOTAL (signed %)", "strict APE %"]:
        cells = []
        for t in tags:
            rows = R[t]
            if not rows:
                cells.append("n/a"); continue
            if c == "TOTAL (signed %)":
                v = np.array([100 * r["total_ml"] / r["gt_ml"] for r in rows])
            elif c == "strict APE %":
                v = np.array([100 * abs(r["total_ml"]) / r["gt_ml"] for r in rows])
            else:
                v = pct(rows, c)
            ci = boot_ci(v, sc[t], np.median, boot)
            js.setdefault(title, {}).setdefault(c, {})[t] = {"median": ci[0], "lo": ci[1], "hi": ci[2], "n": len(rows)}
            cells.append(fmt(ci))
        md.append(f"| {c} | " + " | ".join(cells) + " |")
    for g, comps in GROUPS.items():
        cells = []
        for t in tags:
            ci = boot_ci(group_vals(R[t], comps), sc[t], np.median, boot) if R[t] else (float("nan"),) * 3
            js.setdefault(title, {}).setdefault("group: " + g, {})[t] = {"median": ci[0], "lo": ci[1], "hi": ci[2], "n": len(R[t])}
            cells.append(fmt(ci))
        md.append(f"| *group: {g}* | " + " | ".join(cells) + " |")
    md.append("")


def paired_block(R: dict, tags: list[str], base: str, boot: int, title: str, md: list, js: dict):
    md += [f"#### {title}: paired per-item component difference vs {base} (median of per-item differences, % of V_true, same items)", "", "| component | " + " | ".join(t for t in tags if t != base) + " |", "|---|" + "---|" * (len(tags) - 1)]
    kb = {(r["scene"], r["id"]): r for r in R[base]}
    for c in COMPS + ["TOTAL (signed %)"]:
        cells = []
        for t in tags:
            if t == base:
                continue
            kt = {(r["scene"], r["id"]): r for r in R[t]}
            keys = sorted(set(kb) & set(kt))
            if not keys:
                cells.append("n/a"); continue
            if c == "TOTAL (signed %)":
                d = np.array([100 * (kt[k]["total_ml"] - kb[k]["total_ml"]) / kb[k]["gt_ml"] for k in keys])
            else:
                d = np.array([100 * ((kt[k].get(c, 0) or 0) - (kb[k].get(c, 0) or 0)) / kb[k]["gt_ml"] for k in keys])
            ci = boot_ci(d, [k[0] for k in keys], np.median, boot)
            js.setdefault(title + " paired", {}).setdefault(c, {})[t] = {"median": ci[0], "lo": ci[1], "hi": ci[2], "n": len(keys)}
            cells.append(fmt(ci, 2))
        md.append(f"| {c} | " + " | ".join(cells) + " |")
    md.append("")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--tags", required=True)
    ap.add_argument("--rungs", default="B,P")
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--base", default="lidar")
    a = ap.parse_args(argv)
    tags = a.tags.split(",")
    scenes = {Path(ln.split("\t")[1]).name for ln in a.list.read_text().splitlines() if ln.strip()}
    md, js = [f"Component budget per sensor model, DEV tdsim scenes (scene number % 4 in 0,1); sensors: {', '.join(tags)}. Median % of V_true [scene-clustered 95 % CI]; rows = items present under every sensor.", ""], {}
    for rung in a.rungs.split(","):
        R = {t: load_rows(a.runs, t, rung, scenes) for t in tags}
        common = set.intersection(*[{(r["scene"], r["id"]) for r in R[t]} for t in tags])
        R = {t: [r for r in R[t] if (r["scene"], r["id"]) in common] for t in tags}
        n_sc = len({k[0] for k in common})
        md += [f"### rung {rung}: {len(common)} items / {n_sc} scenes common to all sensors", "",
               "pipeline path of the same items (`path`: carve = volume carved from the fused surface, plane = carve gate off, items closed against the support plane): " + "; ".join(
                   f"{t}: {sum(r.get('path', 'carve') == 'carve' for r in R[t])} carve / {sum(r.get('path', 'carve') == 'plane' for r in R[t])} plane" for t in tags), ""]
        js.setdefault("path_counts", {})[rung] = {t: {"carve": sum(r.get("path", "carve") == "carve" for r in R[t]), "plane": sum(r.get("path", "carve") == "plane" for r in R[t])} for t in tags}
        block(R, tags, a.boot, f"rung {rung}, all items", md, js, a.base)
        for path in ("carve", "plane"):
            Rp = {t: [r for r in R[t] if r.get("path", "carve") == path] for t in tags}
            if all(len(Rp[t]) >= 5 for t in tags):
                block(Rp, tags, a.boot, f"rung {rung}, path = {path} (each sensor's own items on that path; n differs)", md, js, a.base)
        if a.base in tags:
            paired_block(R, tags, a.base, a.boot, f"rung {rung}", md, js)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "table.md").write_text("\n".join(md))
    (a.out / "table.json").write_text(json.dumps(js, indent=1, default=float))
    print("\n".join(md))


if __name__ == "__main__":
    main()
