"""Tables + figures for the SAM 3D synthetic eval (local, numpy/scipy/matplotlib).

    python pipeline/eval/sam3d_synth_report.py results/sam3d_synth [--eval val test] [--n-fig 6]

Reads results/sam3d_synth/{rows_*.json, refit_train.json, fig/*.npz} (copied from $ROOT of sam3d_synth_eval) and writes tables.md and
fig_*.png there. Items evaluated: split(s) in --eval (default val test; falls back to train, flagged, when empty).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

TABLE_RATIO = {"pieces": 1.08, "pile": 1.18, "single": 1.28, "solid": 1.08, "puree": 1.0, "liquid": 1.0, "topping": 3.5, "leaf": 15.0}


def f(r, k):
    v = r.get(k)
    return float(v) if isinstance(v, (int, float)) and np.isfinite(v) else np.nan


def stat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return x


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def fit_ratios(rows):
    """envelope_refit.refit on rows: weighted GT envelope / GT volume, global and per shape kind (off-container items excluded)."""
    g = {}
    for r in rows:
        if f(r, "gt_env_ml") > 0 and f(r, "gt_ml") > 0 and not r["off_container"]:
            for k in ("all", r.get("kind") or "v0", "on_" + r["container"]):
                g.setdefault(k, []).append((r["gt_env_ml"], r["gt_ml"]))
    return {k: {"n": len(v), "weighted": float(sum(x[0] for x in v) / sum(x[1] for x in v)), "median": float(np.median([x[0] / x[1] for x in v]))} for k, v in g.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path, help="results/sam3d_synth (rows_A_*.json, rows_B_*.json, fig/)")
    ap.add_argument("--n-fig", type=int, default=6)
    a = ap.parse_args()
    d = a.dir
    load = lambda tag: [r for p in sorted(d.glob(f"rows_{tag}_*.json")) for r in json.loads(p.read_text())]    # noqa: E731
    A, B0, B1, B1tr = load("A"), load("B0"), load("B1"), load("B1tr")
    ev_splits = [sp for sp in ("val", "test") if any(r["split"] == sp for r in A)]
    fit_rows = [r for r in B1tr if r["split"] == "train"] or [r for r in A if r["split"] == "train"]
    rows = [r for r in A if r["split"] in ev_splits]
    note = f"fit on train ({len({r['scene'] for r in fit_rows})} scenes), evaluated on {'+'.join(ev_splits)} ({len({r['scene'] for r in rows})} scenes)"
    B = B1
    refit = fit_ratios(fit_rows)
    (d / "refit_used.json").write_text(json.dumps(refit, indent=1))
    out = [f"# Tables ({note})\n"]
    g_all = refit["all"]["weighted"]
    kind_f = lambda r: refit.get(r.get("kind") or "", refit["all"])["weighted"]       # noqa: E731
    out.append(f"Refit (train, weighted envelope/volume from gt.json): all {g_all:.3f} (n={refit['all']['n']}), plate {refit.get('on_plate', {}).get('weighted', np.nan):.3f}, "
               f"bowl {refit.get('on_bowl', {}).get('weighted', np.nan):.3f}; per kind: "
               + ", ".join(f"{k} {v['weighted']:.2f} (n={v['n']})" for k, v in refit.items() if not k.startswith("on_") and k != "all") + "\n")

    # ---------- T1 volume
    def est(r):
        e = f(r, "env_ml")
        return {"GT ideal height map (gt envelope)": f(r, "gt_env_ml"), "env raw (mesh_prism closing)": e, "env / 1.28": e / 1.28, "env / table ratio (by name)": e / TABLE_RATIO.get(r["pipe_kind"], 1.28),
                f"env / refit all ({g_all:.2f})": e / g_all, "env / refit by kind": e / kind_f(r),
                "ellipsoid completion": f(r, "ellip_ml"), "space carving (12 views)": f(r, "carve_ml"), "SAM 3D raw (pose scale)": f(r, "raw_ml"), "SAM 3D extent-scaled": f(r, "ext_ml"),
                "hybrid (TSDF top + SAM underside)": f(r, "hyb_ml")}
    common = [r for r in rows if np.isfinite(f(r, "ext_ml")) and np.isfinite(f(r, "env_ml")) and f(r, "gt_ml") > 1 and not r["off_container"]]
    out.append(f"## Volume error vs true volume, n = {len(common)} items (items with a SAM 3D result, a TSDF envelope, true volume > 1 mL, on the dish), {len({r['scene'] for r in common})} scenes\n")
    tab = []
    for name in est(common[0]) if common else []:
        se = np.array([100 * (est(r)[name] / f(r, "gt_ml") - 1) for r in common]); se = stat(se)
        tab.append([name, f"{np.median(abs(se)):.1f}", f"{np.mean(abs(se)):.1f}", f"{np.median(se):+.1f}", f"{np.mean(se):+.1f}", len(se)])
    out.append(md_table(["estimator", "median APE %", "mean APE %", "median signed %", "mean signed %", "n"], tab))
    tab = []
    for name in est(common[0]) if common else []:
        T = sum(est(r)[name] for r in common if np.isfinite(est(r)[name])); Gt = sum(f(r, "gt_ml") for r in common if np.isfinite(est(r)[name]))
        tab.append([name, f"{100 * (T / Gt - 1):+.1f}"])
    out.append("\nTotal-volume bias (sum of estimates / sum of true - 1, %):\n\n" + md_table(["estimator", "total bias %"], tab))
    # GT-above-container as target
    c2 = [r for r in common if r.get("gt_above_cont_ml") is not None and r["gt_above_cont_ml"] > 1]
    se = {k: stat([100 * (est(r)[k] / r["gt_above_cont_ml"] - 1) for r in c2]) for k in ("env / 1.28", "SAM 3D extent-scaled")}
    out.append("\nTarget = GT volume above the container surface (what a top-surface method can see at most), n = %d: " % len(c2) +
               "; ".join(f"{k} median APE {np.median(abs(v)):.1f} %, median signed {np.median(v):+.1f} %" for k, v in se.items()) + "\n")
    # ---------- T2 decomposition
    dec = [(100 * (f(r, "env_ml") - f(r, "gt_env_ml")) / f(r, "gt_ml"), 100 * (f(r, "gt_env_ml") - f(r, "gt_ml")) / f(r, "gt_ml")) for r in common]
    top, clos = stat([x[0] for x in dec]), stat([x[1] for x in dec])
    out.append("## Envelope error decomposition (% of true volume; signed)\n\nenvelope - gt_envelope = what the TSDF/top surface/labels get wrong (visible side); gt_envelope - true = the closing of the hidden underside straight down (the 1.28 term).\n")
    out.append(md_table(["term", "median %", "mean %", "n"], [["TSDF top surface (env - gt_env)", f"{np.median(top):+.1f}", f"{np.mean(top):+.1f}", len(top)],
                                                              ["underside closing (gt_env - true)", f"{np.median(clos):+.1f}", f"{np.mean(clos):+.1f}", len(clos)]]))
    # ---------- T3 geometry
    gm = [r for r in rows if np.isfinite(f(r, "sam_chamfer_mm")) and np.isfinite(f(r, "env_chamfer_mm")) and np.isfinite(f(r, "ellip_chamfer_mm")) and np.isfinite(f(r, "hyb_chamfer_mm"))]
    out.append(f"\n## Geometry vs GT surface (median over items [mean]), n = {len(gm)}\n")
    tab = []
    for lab, p in (("TSDF envelope (no completion)", "env"), ("envelope + ellipsoid underside completion", "ellip"), ("SAM 3D (extent-scaled, ICP-aligned)", "sam"), ("hybrid: TSDF top + SAM 3D underside", "hyb")):
        row = [lab]
        for k in ("chamfer_mm", "f3", "hid_mm", "hid_in3", "con_mm", "vis_mm"):
            v = stat([f(r, f"{p}_{k}") for r in gm]); row.append(f"{np.median(v):.2f} [{np.mean(v):.2f}]")
        tab.append(row)
    out.append(md_table(["reconstruction", "Chamfer mm", "F@3mm", "hidden-pt dist mm", "hidden within 3 mm", "contact-pt dist mm", "visible-rest dist mm"], tab))
    # ---------- T4 splits
    def split_tab(key_fn, keys):
        tab = []
        for k in keys:
            sel = [r for r in common if key_fn(r) == k]
            if len(sel) < 2:
                continue
            e1 = stat([100 * (est(r)["env / 1.28"] / f(r, "gt_ml") - 1) for r in sel]); e2 = stat([100 * (f(r, "ext_ml") / f(r, "gt_ml") - 1) for r in sel])
            e3 = stat([100 * (est(r)["env / refit all (%.2f)" % g_all] / f(r, "gt_ml") - 1) if False else 100 * (f(r, "env_ml") / g_all / f(r, "gt_ml") - 1) for r in sel])
            gs = [r for r in sel if np.isfinite(f(r, "sam_hid_mm")) and np.isfinite(f(r, "env_hid_mm"))]
            tab.append([k, len(sel), f"{np.median(abs(e1)):.0f} / {np.median(e1):+.0f}", f"{np.median(abs(e3)):.0f} / {np.median(e3):+.0f}", f"{np.median(abs(e2)):.0f} / {np.median(e2):+.0f}",
                        f"{np.median([f(r, 'env_hid_mm') for r in gs]):.1f}" if gs else "-", f"{np.median([f(r, 'ellip_hid_mm') for r in gs]):.1f}" if gs else "-",
                        f"{np.median([f(r, 'sam_hid_mm') for r in gs]):.1f}" if gs else "-"])
        return md_table(["group", "n", "env/1.28 APE / signed %", "env/refit APE / signed %", "SAM ext APE / signed %", "hidden dist env mm", "ellip mm", "SAM mm"], tab)
    out.append("\n## By container\n\n" + split_tab(lambda r: r["container"], ["plate", "bowl"]))
    vs = stat([f(r, "vsf") for r in common]); q = np.quantile(vs, [1 / 3, 2 / 3]) if len(vs) > 5 else [0.5, 0.6]
    out.append("\n\n## By visible_surface_frac (terciles: <%.2f, <%.2f, rest)\n\n" % tuple(q) +
               split_tab(lambda r: "low" if f(r, "vsf") < q[0] else "mid" if f(r, "vsf") < q[1] else "high", ["low", "mid", "high"]))
    out.append("\n\n## By item source / kind\n\n" + split_tab(lambda r: r["source"], sorted({r["source"] for r in common})))
    rho = lambda k1, k2: spearmanr(stat([f(r, k1) for r in common if np.isfinite(f(r, k2))]), stat([f(r, k2) for r in common if np.isfinite(f(r, k1))]))
    cr = []
    for lab, fn in (("env/1.28 |err|", lambda r: abs(est(r)["env / 1.28"] / f(r, "gt_ml") - 1)), ("SAM ext |err|", lambda r: abs(f(r, "ext_ml") / f(r, "gt_ml") - 1)),
                    ("env hidden dist", lambda r: f(r, "env_hid_mm")), ("SAM hidden dist", lambda r: f(r, "sam_hid_mm"))):
        xs = [(f(r, "vsf"), fn(r)) for r in common]; xs = [x for x in xs if np.isfinite(x[0]) and np.isfinite(x[1])]
        if len(xs) > 5:
            s = spearmanr(*zip(*xs)); cr.append([lab, f"{s.statistic:+.2f}", f"{s.pvalue:.3f}", len(xs)])
    out.append("\n\nSpearman of visible_surface_frac vs error:\n\n" + md_table(["quantity", "rho", "p", "n"], cr))
    # ---------- views
    vt = []
    for k, lab in (("env_n1_ml", "1 (most top-down)"), ("env_n4_ml", "4"), ("env_ml", "12")):
        sel = [r for r in common if np.isfinite(f(r, k))]
        e = stat([100 * (f(r, k) / 1.28 / f(r, "gt_ml") - 1) for r in sel]); er = stat([100 * (f(r, k) / f(r, "gt_ml") - 1) for r in sel])
        vt.append([lab, len(sel), f"{np.median(abs(er)):.0f} / {np.median(er):+.0f}", f"{np.median(abs(e)):.0f} / {np.median(e):+.0f}"])
    out.append("\n\n## Envelope vs number of views (GT-labelled points, same items per row only if they survive)\n\n" + md_table(["views", "n", "raw APE / signed %", "/1.28 APE / signed %"], vt))
    out.append(ab_tables(A, B0, B1, B1tr, rows, refit))
    (d / "tables.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    figs(d, rows, a.n_fig)


def ab_tables(A, B0, B1, B1tr, rows, refit):
    """HEAD foodscan (A) vs the pinned working-tree foodscan (B0 = first pin, fixed-margin carve with min_votes 1; B1 = adaptive carve pin)."""
    keyf = lambda r: (r["scene"], r["item"])                                    # noqa: E731
    B1d, B0d = {keyf(r): r for r in B1}, {keyf(r): r for r in B0}
    g_all = refit["all"]["weighted"]
    base = [r for r in rows if keyf(r) in B1d and np.isfinite(f(r, "env_ml")) and np.isfinite(f(B1d[keyf(r)], "env_ml")) and f(r, "gt_ml") > 1 and not r["off_container"]]
    o = [f"\n## Estimator comparison on the held-out items (A = HEAD foodscan, B1 = pinned adaptive-carve foodscan), n = {len(base)} items, {len({r['scene'] for r in base})} scenes\n"]
    if not base:
        return "\n".join(o + ["(no B rows yet)"])
    def get(r, name):
        b1, b0 = B1d[keyf(r)], B0d.get(keyf(r), {})
        return {"plane envelope (A, HEAD)": f(r, "env_ml"), "plane / 1.28 (A)": f(r, "env_ml") / 1.28, f"plane / refit {g_all:.2f} (A)": f(r, "env_ml") / g_all,
                "plane envelope (B1 fuse, half-pixel fix)": f(b1, "env_ml"), "plane / 1.28 (B1 fuse)": f(b1, "env_ml") / 1.28,
                **{f"auto k={k} (B1)": f(b1, f"auto{k}_ml") for k in ("0.5", "0.75", "1.0", "1.5")},
                **{f"carve fixed {m} mm (B1, min_votes 2)": f(b1, f"pcarve{m}_ml") for m in (1, 2, 3, 4, 6)},
                **{f"carve fixed {m} mm (B0, min_votes 1)": f(b0, f"pcarve{m}_ml") for m in (1, 2, 3, 4, 6)},
                "own carving (hull + free space, 12 views)": f(r, "carve_ml"), "SAM 3D extent-scaled (A)": f(r, "ext_ml"), "hybrid TSDF top + SAM underside (A)": f(r, "hyb_ml"),
                "GT ideal height map": f(r, "gt_env_ml")}[name]
    names = list(["plane envelope (A, HEAD)", "plane / 1.28 (A)", f"plane / refit {g_all:.2f} (A)", "plane envelope (B1 fuse, half-pixel fix)", "plane / 1.28 (B1 fuse)",
             "auto k=0.5 (B1)", "auto k=0.75 (B1)", "auto k=1.0 (B1)", "auto k=1.5 (B1)"] + [f"carve fixed {m} mm (B1, min_votes 2)" for m in (1, 2, 3, 4, 6)] +
             [f"carve fixed {m} mm (B0, min_votes 1)" for m in (1, 2, 3, 4, 6)] + ["own carving (hull + free space, 12 views)", "SAM 3D extent-scaled (A)", "hybrid TSDF top + SAM underside (A)", "GT ideal height map"])
    def table(items, label=""):
        tab = []
        for nm in names:
            v = [(get(r, nm), f(r, "gt_ml"), f(r, "gt_env_ml")) for r in items]
            v = [x for x in v if np.isfinite(x[0])]
            if len(v) < 3:
                continue
            e = np.array([100 * (x[0] / x[1] - 1) for x in v]); ee = np.array([100 * (x[0] / x[2] - 1) for x in v if x[2] > 0])
            T = sum(x[0] for x in v) / sum(x[1] for x in v)
            tab.append([nm, f"{np.median(abs(e)):.1f}", f"{np.mean(abs(e)):.1f}", f"{np.median(e):+.1f}", f"{np.mean(e):+.1f}", f"{100 * (T - 1):+.1f}", f"{np.median(ee):+.1f}", len(v)])
        return md_table(["estimator", "median APE %", "mean APE %", "median signed %", "mean signed %", "total bias %", "median signed vs GT height map %", "n"], tab)
    o.append("Signed error vs true volume; last-but-one column is the error against the exact GT height map of the same item (the visible-top part of the error: an estimator that matches 0 there has the closing overshoot removed or reproduced, see the decomposition table). Total bias = sum of estimates / sum of truths.\n")
    o.append(table(base))
    for sp in ("val", "test"):
        sub = [r for r in base if r["split"] == sp]
        if sub:
            o.append(f"\n### {sp} only (n = {len(sub)})\n\n" + table(sub))
    sub = [r for r in base if r.get("kind") not in ("leaves", "topping")]
    o.append(f"\n### excluding the leaves and topping kinds (their envelope ratios are 15 and 3.5, so a 1.28 or refit division is meaningless there), n = {len(sub)}\n\n" + table(sub))
    for cont in ("plate", "bowl"):
        sub = [r for r in base if r["container"] == cont]
        if len(sub) > 3:
            o.append(f"\n### on a {cont} (n = {len(sub)})\n\n" + table(sub))
    # train sanity (B1 root only: plane envelope = B1 fuse)
    tr = [r for r in B1tr if r["split"] == "train" and np.isfinite(f(r, "env_ml")) and f(r, "gt_ml") > 1 and not r["off_container"]]
    if tr:
        tab = []
        for lab, fn in (("plane envelope (B1 fuse)", lambda r: f(r, "env_ml")), ("plane / 1.28", lambda r: f(r, "env_ml") / 1.28), (f"plane / refit {refit['all']['weighted']:.2f}", lambda r: f(r, "env_ml") / refit["all"]["weighted"])) + \
                tuple((f"auto k={k}", (lambda k: lambda r: f(r, f"auto{k}_ml"))(k)) for k in ("0.5", "0.75", "1.0", "1.5")) + (("own carving", lambda r: f(r, "carve_ml")),):
            e = stat([100 * (fn(r) / f(r, "gt_ml") - 1) for r in tr])
            tab.append([lab, f"{np.median(abs(e)):.1f}", f"{np.mean(abs(e)):.1f}", f"{np.median(e):+.1f}", f"{np.mean(e):+.1f}", len(e)])
        o.append(f"\n### Train sanity check (all train scenes, n = {len(tr)})\n\n" + md_table(["estimator", "median APE %", "mean APE %", "median signed %", "mean signed %", "n"], tab))
    # gate + sigma
    allb = [r for r in (list(B1) + list(B1tr)) if f(r, "gt_ml") > 1]
    gate = stat([f(r, "auto1.0_used") for r in allb])
    scn = {}
    for r in allb:
        scn.setdefault(r["scene"], []).append(f(r, "auto1.0_used"))
    o.append(f"\n### auto gate\n\nitems that fell back to plane: {100 * (1 - gate.mean()):.0f} % of {len(gate)}; scenes where any item fell back: {100 * np.mean([min(v) < 1 for v in scn.values()]):.0f} % of {len(scn)}.\n")
    sc = {}
    for r in allb:
        if np.isfinite(f(r, "pipe_sigma_mm")) and np.isfinite(f(r, "sigma_true_mm")):
            sc[r["scene"]] = (f(r, "pipe_sigma_mm"), f(r, "sigma_true_mm"), f(r, "sigma_bias_mm"))
    if sc:
        x = np.array(list(sc.values()))
        o.append(f"sigma_hat (plane residuals, foodscan.volume.depth_noise_sigma) vs the true per-ray noise (observed - clean render, conf >= 1, MAD) over {len(x)} scenes: median sigma_hat {np.median(x[:, 0]):.2f} mm, median true {np.median(x[:, 1]):.2f} mm, median ratio {np.median(x[:, 0] / x[:, 1]):.2f}, Spearman {spearmanr(x[:, 0], x[:, 1]).statistic:+.2f}; median depth bias {np.median(x[:, 2]):+.2f} mm.\n")
    # plane offset
    pc = {}
    for tag, rr in (("A (HEAD fuse)", A), ("B1 (half-pixel fuse)", list(B1) + list(B1tr))):
        for r in rr:
            if r.get("plane_off_mm") is not None:
                pc.setdefault(tag, {})[r["scene"]] = (r["plane_off_mm"], r["plane_tilt_deg"])
    o.append("\nFitted table plane vs the exact gt.json plane (offset = GT table height above the fitted plane, mm; positive = fitted plane too low):\n\n" +
             md_table(["variant", "scenes", "median offset mm", "mean offset mm", "median |offset| mm", "median tilt deg"],
                      [[t, len(v), f"{np.median([x[0] for x in v.values()]):+.2f}", f"{np.mean([x[0] for x in v.values()]):+.2f}", f"{np.median([abs(x[0]) for x in v.values()]):.2f}", f"{np.median([x[1] for x in v.values()]):.2f}"] for t, v in pc.items()]))
    return "\n".join(o)


def figs(d, rows, n_fig):
    pick = []
    rows = [r for r in rows if (d / "fig" / f"{r['scene']}_i{r['item']}.npz").exists() and np.isfinite(f(r, "ext_ml")) and f(r, "gt_ml") > 5 and f(r, "gt_hidden_pts") > 500]
    for cont in ("plate", "bowl"):
        rr = sorted([r for r in rows if r["container"] == cont], key=lambda r: r["gt_ml"], reverse=True)
        pick += rr[: max(n_fig // 2, 1)]
    cols = [("gt", "GT surface", "#888"), ("sam", "SAM 3D (ext, ICP)", "#d62728"), ("env", "TSDF envelope", "#1f77b4"), ("ellip", "envelope + ellipsoid", "#2ca02c"), ("hyb", "hybrid", "#9467bd")]
    for r in pick:
        z = np.load(d / "fig" / f"{r['scene']}_i{r['item']}.npz")
        if "sam" not in z.files:
            continue
        G = z["gt"].astype(float); c = G.mean(0)
        w, V = np.linalg.eigh(np.cov(G[:, [0, 2]].T)); ax_ = np.array([V[0, 1], V[1, 1]])        # long horizontal axis (ARKit x, z; y is up)
        ay = np.array([-ax_[1], ax_[0]])
        proj = lambda P: np.c_[(P[:, [0, 2]] - c[[0, 2]]) @ ax_, P[:, 1] - c[1], (P[:, [0, 2]] - c[[0, 2]]) @ ay]     # noqa: E731  (long, up, short)
        g = proj(G); R = np.ptp(g, 0).max() * 0.6
        fig, axs = plt.subplots(2, len(cols) - 1, figsize=(3.4 * (len(cols) - 1), 6.4))
        for j, (k, t, col) in enumerate(cols[1:]):
            P = proj(z[k].astype(float)) if k in z.files else None
            a1, a2 = axs[0, j], axs[1, j]
            sl = lambda X: X[abs(X[:, 2]) < 0.004]                                           # noqa: E731  slab through the item's long axis
            a1.scatter(*sl(g)[:, :2].T, s=2, c="#bbb", label="GT")
            if P is not None:
                a1.scatter(*sl(P)[:, :2].T, s=2, c=col, alpha=.7, label=t)
            a1.set_aspect("equal"); a1.set_xlim(-R, R); a1.set_ylim(-R * .8, R * .8); a1.set_title(t, fontsize=9); a1.set_xticks([]); a1.set_yticks([])
            h = proj(z["hid"].astype(float))
            if P is not None:
                dist = cKDTree(z[k]).query(z["hid"])[0] * 1e3
                sc = a2.scatter(h[:, 0], h[:, 2], s=3, c=dist, cmap="magma_r", vmin=0, vmax=10)
                a2.set_title(f"hidden err mean {dist.mean():.1f} mm", fontsize=8)
            a2.set_aspect("equal"); a2.set_xlim(-R, R); a2.set_ylim(-R, R); a2.set_xticks([]); a2.set_yticks([])
        axs[0, 0].legend(fontsize=7, loc="lower left")
        cb = fig.colorbar(sc, ax=axs[1].tolist(), shrink=.7, pad=.01); cb.set_label("distance GT hidden point -> reconstruction (mm)")
        fig.suptitle(f"{r['scene']} item {r['item']} {r['name']} ({r['container']}); true {r['gt_ml']:.0f} mL, envelope {r['env_ml']:.0f}, "
                     f"SAM ext {r['ext_ml']:.0f}, visible frac {r['vsf']:.2f}.  Top: side slice through the long axis (4 mm slab), GT grey.", fontsize=9)
        fig.savefig(d / f"fig_{r['scene']}_i{r['item']}_{r['container']}.png", dpi=110, bbox_inches="tight"); plt.close(fig)
    # summary scatter: volume error vs visible_surface_frac and underside error per reconstruction
    c = [r for r in rows if np.isfinite(f(r, "env_ml")) and f(r, "gt_ml") > 5]
    if len(c) > 5:
        fig, ax = plt.subplots(1, 2, figsize=(11, 4))
        for key, lab, col in (("env_ml", "env/1.28", "#1f77b4"), ("ext_ml", "SAM 3D ext", "#d62728")):
            xs = [(f(r, "vsf"), 100 * (f(r, key) / (1.28 if key == "env_ml" else 1) / f(r, "gt_ml") - 1)) for r in c if np.isfinite(f(r, key))]
            ax[0].scatter(*zip(*xs), s=12, c=col, alpha=.6, label=lab)
        ax[0].axhline(0, c="k", lw=.5); ax[0].set_xlabel("visible_surface_frac"); ax[0].set_ylabel("signed volume error %"); ax[0].legend(); ax[0].set_ylim(-100, 200)
        for k, lab, col in (("env_hid_mm", "envelope", "#1f77b4"), ("ellip_hid_mm", "ellipsoid", "#2ca02c"), ("sam_hid_mm", "SAM 3D", "#d62728"), ("hyb_hid_mm", "hybrid", "#9467bd")):
            v = stat([f(r, k) for r in c]); ax[1].hist(np.clip(v, 0, 30), bins=30, histtype="step", color=col, label=f"{lab} (median {np.median(v):.1f})")
        ax[1].set_xlabel("mean distance of GT hidden points to reconstruction (mm, per item)"); ax[1].legend()
        fig.tight_layout(); fig.savefig(d / "fig_summary.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    main()
