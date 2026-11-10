"""Score the MF3D SAM 3D shape-fit rows (eval.mf3d_sam3d_eval) -> tables.md, per_object.csv, figures (numpy + matplotlib; runs on the Mac).

    python -m eval.mf3d_sam3d_report ROWS_DIR SPLIT_JSON OUT_DIR [--views VIEWS_DIR]

SAM 3D supplies SHAPE only. Methods (whole-object volume, mL; signed error = (est - truth) / truth, truth = GT mesh volume, else sheet volume):
  auto    run_meal --volume auto (working tree, CARVE_SHELL_MM = 0.7)
  fit     the midterm fit: SAM 3D pm mesh, extent-matched, ICP to the item's fused points, clipped at the support plane, voxel-filled, median of the views
  fit_nc  same, volume of the extent-matched mesh without the plane clip (improve/baseline.py 'a pm/ext median')
  ext3    extent (2 horizontal axes + height) variant
Optional d / f / h columns (--fusion rows) are ignored. dev / test = alphabetical category split (even index = dev, as eval.mf3d_geom_select).
Shape type (from the GT): pile = kind pile/topping/leaves; flat = height / length < 0.3; irregular = GT box-fill < 0.45; else rounded single.
Shape quality: chamfer, F@3mm, and the distance of the GT hidden points (not seen from any camera) to the fitted surface, median over views.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

M = ["auto", "fit", "fit_nc", "ext3"]
LABEL = {"auto": "auto (carve + shell 0.7)", "fit": "SAM3D shape fit (ICP, ext, clip, fill)", "fit_nc": "SAM3D pm/ext median (no clip)", "ext3": "SAM3D ext3"}
TYPES = ["rounded single", "flat", "pile", "irregular"]


def shape_type(r):
    e = sorted(r["extent_cm"])
    if r["kind"] in ("pile", "topping", "leaves"):
        return "pile"
    if e[0] / e[-1] < 0.3:
        return "flat"
    if r.get("gt_fill", 1) < 0.45:
        return "irregular"
    return "rounded single"


def load(rows_dir: Path, split: dict):
    out = []
    for f in sorted(rows_dir.glob("*.json")):
        r = json.loads(f.read_text())
        if "error" in r or "a_clip" not in r or not r.get("truth"):
            continue
        r["split"] = split.get(r["key"], "?")
        r["est"] = {"auto": r["auto"], "fit": r["a_clip"], "fit_nc": r["a"], "ext3": r["ext3"]}
        r["err"] = {m: 100 * (v - r["truth"]) / r["truth"] for m, v in r["est"].items()}
        r["type"] = shape_type(r)
        out.append(r)
    return out


def boot(a, B=2000):
    rng = np.random.default_rng(0)
    b = [rng.choice(a, len(a)).mean() for _ in range(B)]
    return np.percentile(b, 2.5), np.percentile(b, 97.5)


def table(rows):
    L = ["| method | n | median signed % | mean signed % | median APE % | MAPE % (95% CI) | p90 APE % | max APE % |", "|---|---|---|---|---|---|---|---|"]
    for m in M:
        e = np.array([r["err"][m] for r in rows])
        if len(e):
            a = np.abs(e); lo, hi = boot(a)
            L.append(f"| {LABEL[m]} | {len(e)} | {np.median(e):+.1f} | {e.mean():+.1f} | {np.median(a):.1f} | {a.mean():.1f} ({lo:.1f}-{hi:.1f}) | {np.percentile(a, 90):.1f} | {a.max():.0f} |")
    return "\n".join(L)


def shape_table(rows):
    ks = ["shape_chamfer_mm", "shape_f3", "shape_hid_mm", "shape_hid_med_mm"]
    R = [r for r in rows if all(k in r for k in ks)]
    L = ["| group | n | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |", "|---|---|---|---|---|---|---|"]
    for g, rs in [("all", R)] + [(t, [r for r in R if r["type"] == t]) for t in TYPES]:
        if rs:
            c = lambda k: np.nanmedian([r[k] for r in rs])
            L.append(f"| {g} | {len(rs)} | {c('shape_chamfer_mm'):.2f} | {c('shape_f3'):.2f} | {c('shape_hid_mm'):.2f} / {c('shape_hid_med_mm'):.2f} | {c('gt_fill'):.2f} | {c('fit_fill'):.2f} |")
    return "\n".join(L)


def figures(rows, out: Path, views):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    te = [r for r in rows if r["split"] == "test"] or rows
    col = dict(zip(TYPES, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd"]))
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.8), sharex=True, sharey=True)
    for a_, m in zip(ax, ["auto", "fit", "ext3"]):
        for t, c in col.items():
            R = [r for r in te if r["type"] == t]
            a_.scatter([r["truth"] for r in R], [r["est"][m] for r in R], s=14, c=c, alpha=.75, label=t)
        lim = [min(r["truth"] for r in te) * .6, max(r["truth"] for r in te) * 1.6]
        a_.plot(lim, lim, "k-", lw=.7); a_.plot(lim, [x * 1.25 for x in lim], "k:", lw=.5); a_.plot(lim, [x * .75 for x in lim], "k:", lw=.5)
        a_.set_xscale("log"); a_.set_yscale("log"); a_.set_title(LABEL[m], fontsize=8); a_.set_xlabel("GT mesh volume (mL)")
    ax[0].set_ylabel("estimate (mL)"); ax[0].legend(fontsize=6)
    fig.suptitle(f"MF3D held-out, oracle masks (n={len(te)}); dotted +/-25 %", fontsize=9); fig.tight_layout(); fig.savefig(out / "fig_scatter_test.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    pos = 0; ticks = []
    for t in TYPES:
        for m in ("auto", "fit", "ext3"):
            e = [r["err"][m] for r in rows if r["type"] == t]
            if e:
                ax[0].boxplot(e, positions=[pos], widths=.7, flierprops=dict(markersize=3)); ticks.append((pos, f"{m}\n{t.split()[0]}"))
            pos += 1
        pos += .7
    ax[0].axhline(0, c="k", lw=.6); ax[0].set_xticks([t[0] for t in ticks]); ax[0].set_xticklabels([t[1] for t in ticks], fontsize=6); ax[0].set_ylabel("signed error %"); ax[0].set_ylim(-90, 120)
    R = [r for r in rows if "gt_fill" in r]
    for t, c in col.items():
        Q = [r for r in R if r["type"] == t]
        ax[1].scatter([r["gt_fill"] for r in Q], [r["fit_fill"] for r in Q], s=14, c=c, label=t)
    ax[1].plot([0, 1], [0, 1], "k-", lw=.6); ax[1].set_xlabel("GT box-fill ratio"); ax[1].set_ylabel("fitted mesh box-fill"); ax[1].legend(fontsize=6)
    fig.tight_layout(); fig.savefig(out / "fig_type_fill.png", dpi=130); plt.close(fig)
    S = [r for r in rows if "shape_hid_mm" in r]
    if S:
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.boxplot([[r["shape_hid_mm"] for r in S if r["type"] == t] for t in TYPES], labels=TYPES); ax.set_ylabel("GT hidden-point distance to fitted surface (mm)")
        fig.tight_layout(); fig.savefig(out / "fig_hidden_dist.png", dpi=130); plt.close(fig)
    if views:
        worst = sorted(te, key=lambda r: -abs(r["err"]["fit"]))[:6]
        fig, ax = plt.subplots(2, 3, figsize=(11, 7.4))
        for a_, r in zip(ax.ravel(), worst):
            vf = sorted(views.glob(f"{r['key']}__i1__f*.npz")); a_.axis("off")
            if vf:
                z = np.load(vf[len(vf) // 2]); ys, xs = np.nonzero(z["mask"]); pad = 40
                a_.imshow(z["rgb"][max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad])
            a_.set_title(f"{r['key'].replace('__', ' / ')} [{r['type']}]\nGT {r['truth']:.0f} mL | " + " ".join(f"{m} {r['err'][m]:+.0f}%" for m in ("auto", "fit", "ext3")), fontsize=7)
        fig.suptitle("Worst held-out cases of the shape fit (signed error vs GT)", fontsize=10); fig.tight_layout(); fig.savefig(out / "fig_worst.png", dpi=120); plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rows", type=Path); ap.add_argument("split", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--views", type=Path, default=None)
    ap.add_argument("--wt-only", action="store_true", help="watertight objects only (exact mesh volume)")
    a = ap.parse_args()
    rows = load(a.rows, json.loads(a.split.read_text()))
    if a.wt_only:
        rows = [r for r in rows if r["watertight"]]
    a.out.mkdir(parents=True, exist_ok=True)
    dev, test = [r for r in rows if r["split"] == "dev"], [r for r in rows if r["split"] == "test"]
    md = [f"n scored = {len(rows)} (dev {len(dev)}, test {len(test)}), watertight {sum(r['watertight'] for r in rows)}", ""]
    for name, rs in (("dev", dev), ("test (held out)", test), ("all", rows)):
        if rs:
            md += [f"### volume, {name} (n={len(rs)})", "", table(rs), ""]
    for t in TYPES:
        for name, rs in (("dev", dev), ("test", test)):
            R = [r for r in rs if r["type"] == t]
            if R:
                md += [f"### shape type: {t}, {name} (n={len(R)})", "", table(R), ""]
    md += ["### shape fit quality vs GT mesh (dev + test; median over objects of the per-object median over views)", "", shape_table(rows), ""]
    for name, rs in (("dev", dev), ("test", test)):
        if rs:
            md += [f"shape quality, {name}:", "", shape_table(rs), ""]
    R = [r for r in rows if "gt_fill" in r]
    if len(R) > 5:
        from scipy.stats import spearmanr
        md += [f"Spearman(signed error of fit, GT box-fill) = {spearmanr([r['err']['fit'] for r in R], [r['gt_fill'] for r in R])[0]:+.2f} (n={len(R)}); "
               f"Spearman(error, fitted fill - GT fill) = {spearmanr([r['err']['fit'] for r in R], [r['fit_fill'] - r['gt_fill'] for r in R])[0]:+.2f}", ""]
    md += ["### worst 10 held-out for the fit", "", "| object | type | truth mL | auto % | fit % | ext3 % | GT fill | fit fill | hidden mm |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(test, key=lambda r: -abs(r["err"]["fit"]))[:10]:
        md.append(f"| {r['key']} | {r['type']} | {r['truth']:.0f} | {r['err']['auto']:+.0f} | {r['err']['fit']:+.0f} | {r['err']['ext3']:+.0f} | {r.get('gt_fill', float('nan')):.2f} | {r.get('fit_fill', float('nan')):.2f} | {r.get('shape_hid_mm', float('nan')):.1f} |")
    md += ["", "### views per object (pm/ext median over n evenly spaced views, unclipped): n, median APE, MAPE, median signed", ""]
    for n in (1, 3, 5, 8):
        e = []
        for r in rows:
            ids = sorted(r["per_view_ext"])
            if len(ids) >= n:
                v = np.median([r["per_view_ext"][ids[int(round(i))]] for i in np.linspace(0, len(ids) - 1, n)]); e.append(100 * (v - r["truth"]) / r["truth"])
        md.append(f"- N={n}: n={len(e)}, {np.median(np.abs(e)):.1f}, {np.mean(np.abs(e)):.1f}, {np.median(e):+.1f}")
    (a.out / "tables.md").write_text("\n".join(md)); print("\n".join(md))
    figures(rows, a.out, a.views)
    with open(a.out / "per_object.csv", "w") as fh:
        fh.write("key,split,type,kind,truth_ml,auto,fit,fit_nc,ext3,gt_fill,fit_fill,chamfer_mm,hid_mm,f3\n")
        for r in rows:
            fh.write(f"{r['key']},{r['split']},{r['type']},{r['kind']},{r['truth']:.2f}," + ",".join(f"{r['est'][m]:.2f}" for m in M) + "," + ",".join(f"{r.get(k, float('nan')):.3f}" for k in ("gt_fill", "fit_fill", "shape_chamfer_mm", "shape_hid_mm", "shape_f3")) + "\n")


if __name__ == "__main__":
    main()
