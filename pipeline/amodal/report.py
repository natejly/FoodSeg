"""Tables for results/sam3d_synth/v3/learned_amodal.md (numpy only, runs locally on pulled files).

    python -m amodal.report RUN_DIR ORACLE_DIR ORACLE_NOVEL_DIR SOFT_JSON OUT_TABLES.md
RUN_DIR = amodal/train.py output (rows_{val,test,novel,mf3d}.json); ORACLE_* = eval.sam3d_synth_stack_oracle run output on the drifted roots.
"""
import json
import sys
from pathlib import Path

import numpy as np

LEAFY = ("lettuce", "greens", "spinach", "kale", "arugula", "radicchio", "chard", "cabbage", "romaine", "leaf", "leaves", "salad", "endive", "watercress", "bok choy", "collard")
COLS = [("B2 auto k=1.0", "auto_ml"), ("p10 hull fill", "p10"), ("oracle stacked restore", "orc"), ("learned (model volume)", "model_ml"), ("learned hybrid (auto + hidden columns next to neighbours)", "hybrid_ml"), ("learned hybrid, occluded cells only (neighbour above predicted top)", "hybrid_occl_ml"), ("ablation: hybrid without neighbour gate", "hybrid_ungated_ml")]


def st(sel, k):
    gt = np.array([r["gt_ml"] for r in sel]); s = 100 * (np.array([r[k] for r in sel]) / gt - 1)
    return f"{np.median(abs(s)):.1f} | {np.mean(abs(s)):.1f} | {np.mean(s):+.1f} / {np.median(s):+.1f}"


def join(rows, orc_dir):
    o = {}
    for p in sorted(Path(orc_dir).glob("s*.json")):
        for r in json.loads(p.read_text()):
            o[(r["scene"], r["id"])] = r
    out = []
    for r in rows:
        q = o.get((r["scene"], r["id"]))
        if q is None or not np.isfinite(r["auto_ml"]) or r["gt_ml"] <= 1:
            continue
        r = dict(r, p10=q["amodal_p10"], orc=q["stacked"], base_chk=q["base"]); out.append(r)
    return out


def tables(title, rows, soft, c=1.0):
    for r in rows:
        r["soft"] = r["source"] == "procedural_piece"; r["leafy"] = any(w in r["name"].lower() for w in LEAFY); r["stacked"] = r["stk"] >= 0.10
    L = [f"### {title}", "", f"n = {len(rows)} items ({sum(r['soft'] for r in rows)} soft, {sum(not r['soft'] for r in rows)} rigid, {sum(r['stacked'] for r in rows)} stacked >= 10%, "
         f"{sum(r['leafy'] for r in rows)} leafy). Baseline reproduction max |oracle-script base - feature auto| = {max(abs(r['base_chk'] - r['auto_ml']) for r in rows):.3f} mL.", ""]
    subs = [("all", rows), ("soft", [r for r in rows if r["soft"]]), ("rigid", [r for r in rows if not r["soft"]]), ("stacked (>= 10% footprint)", [r for r in rows if r["stacked"]]),
            ("not stacked (< 10%)", [r for r in rows if not r["stacked"]]), ("all, leafy excluded", [r for r in rows if not r["leafy"]]),
            ("stacked, leafy excluded", [r for r in rows if r["stacked"] and not r["leafy"]]), ("not stacked, leafy excluded", [r for r in rows if not r["stacked"] and not r["leafy"]])]
    for nm, sel in subs:
        if not sel:
            continue
        L += [f"**{nm}** (n={len(sel)})", "", "| variant | median APE % | mean APE % | signed bias % (mean / median) |", "|---|---|---|---|"]
        L += [f"| {c} | {st(sel, k)} |" for c, k in COLS] + [""]
    for r in rows:
        r["scaled"] = c * r["auto_ml"]
    L += [f"Control (not learned): B2 auto x {c:.2f}, the single scalar that minimises val median APE; all items: {st(rows, 'scaled')} (APE median | mean | signed mean / median); "
          f"not stacked: {st([r for r in rows if not r['stacked']], 'scaled')}; stacked: {st([r for r in rows if r['stacked']], 'scaled')}.", ""]
    iso = [r for r in rows if not r["stacked"]]; stk = [r for r in rows if r["stacked"]]
    f = lambda sel, k: (np.mean([r[k] - r["auto_ml"] for r in sel]) if sel else float("nan"))                 # noqa: E731
    L += [f"Mean mL added vs B2 auto: isolated (n={len(iso)}): hybrid {f(iso, 'hybrid_ml'):+.2f}, occluded-only hybrid {f(iso, 'hybrid_occl_ml'):+.2f}, ungated hybrid {f(iso, 'hybrid_ungated_ml'):+.2f}, model volume {f(iso, 'model_ml'):+.2f}, p10 hull {f(iso, 'p10'):+.2f}, oracle stacked restore {f(iso, 'orc'):+.2f}; mean GT volume of isolated items {np.mean([r['gt_ml'] for r in iso]):.0f} mL; stacked (n={len(stk)}): hybrid {f(stk, 'hybrid_ml'):+.2f}, "
          f"model volume {f(stk, 'model_ml'):+.2f}, p10 hull {f(stk, 'p10'):+.2f}, oracle {f(stk, 'orc'):+.2f}. Isolated: items with added > 0.5 mL (hybrid): {sum(r['hybrid_ml'] - r['auto_ml'] > 0.5 for r in iso)} of {len(iso)} (occluded-only: {sum(r['hybrid_occl_ml'] - r['auto_ml'] > 0.5 for r in iso)}; ungated: {sum(r['hybrid_ungated_ml'] - r['auto_ml'] > 0.5 for r in iso)}).", ""]
    return L


def main():
    run, od, odn, soft, out = sys.argv[1:6]; run = Path(run); L = []
    R = {n: json.loads((run / f"rows_{n}.json").read_text()) for n in ("val", "test", "novel", "mf3d", "train") if (run / f"rows_{n}.json").exists()}
    J = {"val": join(R["val"], od), "test": join(R["test"], od), "novel": join(R["novel"], odn)}
    J["val+test"] = J["val"] + J["test"]
    gt = np.array([r["gt_ml"] for r in J["val"]]); au = np.array([r["auto_ml"] for r in J["val"]])
    c = min(np.arange(0.8, 1.6, 0.01), key=lambda k: np.median(abs(k * au / gt - 1)))
    for n in ("val", "test", "novel", "val+test"):
        L += tables(f"{n}", J[n], soft, c)
    m = R["mf3d"]
    L += ["### MF3D orbit (mode A, oracle names + GT masks, --volume auto; read-only; GT = mesh volume)", ""]
    sel = [r for r in m if r["gt_ml"] > 0]
    L += [f"n = {len(sel)} items.", "", "| variant | median APE % | mean APE % | signed bias % (mean / median) |", "|---|---|---|---|"]
    L += [f"| {c} | {st(sel, k)} |" for c, k in [COLS[0], COLS[3], COLS[4], COLS[5], COLS[6]]]
    ad = np.array([r["hybrid_ml"] - r["auto_ml"] for r in sel]); am = np.array([r["model_ml"] - r["auto_ml"] for r in sel])
    gt = np.array([r["gt_ml"] for r in sel]); d_ape = 100 * (np.abs(np.array([r["hybrid_ml"] for r in sel]) / gt - 1) - np.abs(np.array([r["auto_ml"] for r in sel]) / gt - 1))
    L += ["", f"Hybrid: mean added {ad.mean():+.2f} mL (median {np.median(ad):+.2f}, p95 {np.percentile(ad, 95):+.2f}, max {ad.max():+.2f}); items with added > 0.5 mL: {(ad > 0.5).sum()} of {len(ad)}; "
          f"paired APE change median {np.median(d_ape):+.2f} pp, mean {d_ape.mean():+.2f} pp. Model volume vs auto: mean {am.mean():+.2f} mL.", ""]
    Path(out).write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
