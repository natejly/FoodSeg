"""Aggregate surfbias_run outputs into the budget tables of docs/SURFACE_BIAS.md (numpy only, runs locally on copied JSONs).

    python -m eval.surfbias_agg --runs ROOT --tag stock --rungs B,P,NP --out DIR [--boot 2000] [--list LIST]

Rows = one per scored item (single-GT items only).  Per rung: the budget table (median [scene-clustered 95 % bootstrap CI] of every component in mL and in % of the item's true
volume, mean, share of items with the component > 0), by stratum (plate / bowl, size tertile of the true volume, thin = true p95 height <= 15 mm, convex = convexity >= its median),
the Spearman correlation structure of the components (which cancel), the surface offsets in mm, and the paired component change between rungs (same items).
Writes DIR/budget.md and DIR/budget.json.  `strict per-item APE` = median |V_final - V_gt| / V_gt (the volseg_score convention; cross-checks the stored rungs).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.surfbias_budget import COMPONENTS

ORDER = list(COMPONENTS) + ["shell", "mesh_closing", "hidden_model", "residual"]
THIN_MM = 15.0
GROUPS = {"surface (top+side+bottom_vis+shell)": ("top", "side", "bottom_vis", "shell"), "hidden (hidden+hidden_model)": ("hidden", "hidden_model"),
          "contamination (far+neighbour+deep)": ("far", "neighbour", "deep"), "support": ("support",), "mesh_closing+residual": ("mesh_closing", "residual")}


def group_vals(rows: list[dict], comps) -> np.ndarray:
    return np.array([100 * sum(r.get(c, 0.0) or 0.0 for c in comps) / r["gt_ml"] for r in rows])


def load_rows(root: Path, tag: str, rung: str, scenes: set[str] | None = None) -> list[dict]:
    rows = []
    for f in sorted((root / tag / rung).glob("*/*.json")):
        if f.name.endswith(".caps.json"):
            continue
        z = json.loads(f.read_text())
        if "error" in z or (scenes is not None and z["scene"] not in scenes):
            continue
        for r in z.get("items", []):
            rows.append({**r, "scene": z["scene"], "rung": rung, "set": z.get("set")})
    return rows


def boot_ci(vals, scenes, stat=np.median, n: int = 2000, seed: int = 0):
    """(point, lo, hi): scene-clustered bootstrap (resample scenes, pool their items)."""
    vals, scenes = np.asarray(vals, float), np.asarray(scenes)
    ok = np.isfinite(vals)
    vals, scenes = vals[ok], scenes[ok]
    if len(vals) == 0:
        return (float("nan"),) * 3
    us = np.unique(scenes)
    groups = [vals[scenes == s] for s in us]
    rng = np.random.default_rng(seed)
    est = np.empty(n)
    for b in range(n):
        pick = rng.integers(0, len(us), len(us))
        est[b] = stat(np.concatenate([groups[i] for i in pick]))
    return float(stat(vals)), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def fmt(t, d=1):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def strata(rows: list[dict]) -> dict[str, np.ndarray]:
    g = np.array([r["gt_ml"] for r in rows])
    q1, q2 = np.percentile(g, [100 / 3, 200 / 3]) if len(g) else (0, 0)
    conv = np.array([np.nan if r.get("convexity") is None else r["convexity"] for r in rows])
    cm = np.nanmedian(conv) if np.isfinite(conv).any() else np.nan
    thin = np.array([r.get("true_height_p95_mm", 99) <= THIN_MM for r in rows])
    path = np.array([r.get("path", "carve") for r in rows])
    kind = np.array([r.get("kind") for r in rows])
    return {"all": np.ones(len(rows), bool), "plate": kind == "plate", "bowl": kind == "bowl", "other container": ~np.isin(kind, ["plate", "bowl"]), "carve path": path == "carve", "plane-closing path (carve gate off)": path == "plane",
            f"small (<= {q1:.0f} mL)": g <= q1, f"mid ({q1:.0f}-{q2:.0f} mL)": (g > q1) & (g <= q2), f"large (> {q2:.0f} mL)": g > q2,
            f"thin (p95 height <= {THIN_MM:.0f} mm)": thin, "thick": ~thin,
            f"convex (convexity >= {cm:.2f})": conv >= cm, "concave / irregular": conv < cm}


def table(rows: list[dict], boot: int) -> dict:
    sc = [r["scene"] for r in rows]
    gt = np.array([r["gt_ml"] for r in rows])
    out = {"n_items": len(rows), "n_scenes": len(set(sc))}
    tot = np.array([r["total_ml"] for r in rows])
    out["signed_pct"] = boot_ci(100 * tot / gt, sc, np.median, boot)
    out["ape_pct"] = boot_ci(100 * np.abs(tot) / gt, sc, np.median, boot)
    out["total_ml"] = boot_ci(tot, sc, np.median, boot)
    for c in ORDER:
        v = np.array([r.get(c, 0.0) or 0.0 for r in rows])
        out[c] = {"ml": boot_ci(v, sc, np.median, boot), "pct": boot_ci(100 * v / gt, sc, np.median, boot), "mean_pct": float(np.mean(100 * v / gt)),
                  "frac_pos": float(np.mean(v > 0))}
    out["groups"] = {g: boot_ci(group_vals(rows, c), sc, np.median, boot) for g, c in GROUPS.items()}
    for k in ("offset_top_mm", "offset_side_mm", "offset_hidden_mm", "support_err_mm"):
        v = np.array([np.nan if r.get(k) is None else r[k] for r in rows])
        out[k] = boot_ci(v, sc, np.median, boot)
    ft = np.array([r.get("footprint_true_cm2", np.nan) for r in rows], float)
    for k in ("footprint_cand_cm2", "footprint_surv_cm2"):
        v = np.array([r.get(k, np.nan) for r in rows], float)
        out[k + "_minus_true_pct"] = boot_ci(100 * (v - ft) / ft, sc, np.median, boot)
    return out


def spearman(rows: list[dict]) -> tuple[list[str], np.ndarray]:
    from scipy.stats import spearmanr
    names = [c for c in ORDER if np.std([r.get(c, 0.0) or 0.0 for r in rows]) > 0]
    X = np.array([[100 * (r.get(c, 0.0) or 0.0) / r["gt_ml"] for c in names] + [100 * r["total_ml"] / r["gt_ml"]] for r in rows])
    rho = spearmanr(X).correlation
    return names + ["TOTAL"], np.atleast_2d(rho)


def cancellation(rows: list[dict]) -> dict:
    """Variance of the total vs the sum of the component variances: < 1 means the components cancel (negatively correlated)."""
    gt = np.array([r["gt_ml"] for r in rows])
    comps = np.array([[100 * (r.get(c, 0.0) or 0.0) / g for c in ORDER] for r, g in zip(rows, gt)])
    tot = comps.sum(1)
    return {"var_total": float(tot.var()), "sum_var_components": float(comps.var(0).sum()), "ratio": float(tot.var() / max(comps.var(0).sum(), 1e-12))}


def paired(rows_a: list[dict], rows_b: list[dict], boot: int) -> dict:
    """Component change b - a over the items present in both (scene, id)."""
    ka = {(r["scene"], r["id"]): r for r in rows_a}
    pairs = [(ka[(r["scene"], r["id"])], r) for r in rows_b if (r["scene"], r["id"]) in ka]
    sc = [b["scene"] for a, b in pairs]
    gt = np.array([b["gt_ml"] for a, b in pairs])
    out = {"n_items": len(pairs), "groups": {g: boot_ci(np.array([group_vals([b], c)[0] - group_vals([a], c)[0] for a, b in pairs]), sc, np.median, boot) for g, c in GROUPS.items()}}
    for c in ORDER + ["total_ml"]:
        d = np.array([(b.get(c, 0.0) or 0.0) - (a.get(c, 0.0) or 0.0) for a, b in pairs])
        out[c] = {"ml": boot_ci(d, sc, np.median, boot), "pct": boot_ci(100 * d / gt, sc, np.median, boot), "mean_pct": float(np.mean(100 * d / gt))}
    return out


def md_budget(rung: str, t: dict) -> str:
    L = [f"#### rung {rung}: {t['n_items']} items, {t['n_scenes']} scenes. Signed volume error median {fmt(t['signed_pct'])} %, strict per-item APE {fmt(t['ape_pct'])} %",
         "| component | median mL [CI] | median % of V_true [CI] | mean % | share of items > 0 |", "|---|---|---|---|---|"]
    for c in ORDER:
        x = t[c]
        L.append(f"| {c} | {fmt(x['ml'], 2)} | {fmt(x['pct'])} | {x['mean_pct']:.1f} | {x['frac_pos']:.2f} |")
    L.append(f"| TOTAL | {fmt(t['total_ml'], 2)} | {fmt(t['signed_pct'])} | | |")
    L.append("\ncomponent groups (median % of V_true [CI]): " + "; ".join(f"{g} {fmt(v)}" for g, v in t["groups"].items()))
    L.append("")
    L.append("surface offsets (mm, median [CI]): top " + fmt(t["offset_top_mm"], 2) + ", side " + fmt(t["offset_side_mm"], 2) + ", hidden " + fmt(t["offset_hidden_mm"], 2)
             + ", support (pipeline floor minus true dish, > 0 = too high) " + fmt(t["support_err_mm"], 2))
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--tag", default="stock")
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--list", type=Path, default=None, help="restrict to the scenes of this list file (<set>\\t<dir> lines)")
    a = ap.parse_args(argv)
    scenes = None if a.list is None else {Path(ln.split("\t")[1]).name for ln in a.list.read_text().splitlines() if ln.strip()}
    a.out.mkdir(parents=True, exist_ok=True)
    rungs = a.rungs.split(",")
    R = {r: load_rows(a.runs, a.tag, r, scenes) for r in rungs}
    md, js = [], {}
    for r in rungs:
        if not R[r]:
            continue
        js[r] = {"all": table(R[r], a.boot), "strata": {}}
        md.append(md_budget(r, js[r]["all"]))
        st = strata(R[r])
        for name, m in st.items():
            if name == "all" or m.sum() < 5:
                continue
            sub = [x for x, k in zip(R[r], m) if k]
            js[r]["strata"][name] = table(sub, max(a.boot // 4, 200))
        md.append(f"\nstrata (rung {r}): median signed % / APE % / top / side / support / hidden / hidden_model / shell, n\n")
        md.append("| stratum | n | signed % | APE % | top | side | support | hidden | hidden_model | shell |\n|---|---|---|---|---|---|---|---|---|---|")
        for name, t in js[r]["strata"].items():
            md.append(f"| {name} | {t['n_items']} | {t['signed_pct'][0]:.1f} | {t['ape_pct'][0]:.1f} | " + " | ".join(f"{t[c]['pct'][0]:.1f}" for c in ("top", "side", "support", "hidden", "hidden_model", "shell")) + " |")
        names, rho = spearman(R[r])
        md.append(f"\nSpearman correlation of the components (% of V_true) and the total, rung {r}\n")
        md.append("| | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
        for i, nm in enumerate(names):
            md.append(f"| {nm} | " + " | ".join(f"{rho[i, j]:.2f}" for j in range(len(names))) + " |")
        js[r]["cancellation"] = cancellation(R[r])
        md.append(f"\nvariance ratio var(total) / sum var(components) = {js[r]['cancellation']['ratio']:.2f} (< 1: components cancel)\n")
    if R.get("B"):    # rung B mixes two estimators (carve / plane closing when the auto gate is off): the same items at every rung, per path
        for path in ("carve", "plane"):
            keys = {(r["scene"], r["id"]) for r in R["B"] if r.get("path", "carve") == path}
            md.append(f"\n#### B items that took the {path} path ({len(keys)} items, {len({k[0] for k in keys})} scenes): the same items at every rung\n")
            md.append("| rung | n | signed % | APE % | top | side | support | hidden | hidden_model | shell | far |\n|---|---|---|---|---|---|---|---|---|---|---|")
            js[f"B_path_{path}"] = {}
            for r in rungs:
                sub = [x for x in R[r] if (x["scene"], x["id"]) in keys]
                if len(sub) < 3:
                    continue
                t = table(sub, max(a.boot // 2, 200))
                js[f"B_path_{path}"][r] = t
                md.append(f"| {r} | {t['n_items']} | {fmt(t['signed_pct'])} | {fmt(t['ape_pct'])} | " + " | ".join(f"{t[c]['pct'][0]:.1f}" for c in ("top", "side", "support", "hidden", "hidden_model", "shell", "far")) + " |")
    for ra, rb in zip(rungs[:-1], rungs[1:]):
        if R.get(ra) and R.get(rb):
            p = paired(R[ra], R[rb], a.boot)
            js[f"{ra}->{rb}"] = p
            md.append(f"\n#### paired component change {ra} -> {rb} ({p['n_items']} items; median % of V_true [CI])\n")
            md.append("| component | median mL [CI] | median % [CI] | mean % |\n|---|---|---|---|")
            md.append("groups: " + "; ".join(f"{g} {fmt(v)}" for g, v in p["groups"].items()) + "\n")
            for c in ORDER + ["total_ml"]:
                md.append(f"| {c} | {fmt(p[c]['ml'], 2)} | {fmt(p[c]['pct'])} | {p[c]['mean_pct']:.1f} |")
    (a.out / "budget.md").write_text("\n".join(md) + "\n")
    (a.out / "budget.json").write_text(json.dumps(js, default=float))
    print("\n".join(md[:30]))


if __name__ == "__main__":
    main()
