"""Synth error-budget tables (local). Reads results/error_budget/synth/raw/* (pulled result.json / GT decomposition / stack-oracle rows)
-> synth/items.{json,csv} + synth/tables.md

    python pipeline/eval/errbudget_synth_report.py
"""
from __future__ import annotations

import csv
import glob
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from errbudget_synth_lib import RAW, SOFT, ape, boot_diff, load_root, sgn  # noqa: E402

OUT = RAW.parent
LEAK = {(i["scene"], i["id"]): i for i in json.load(open(RAW.parents[2] / "sam3d_synth/v3/leakage/leakage.json"))["items"]}
NB = 4000


def med(x):
    return float(np.median(x))


def cell(est, gt, scenes, ref=None):
    e = np.asarray(est, float)
    ok = np.isfinite(e)
    a = ape(e[ok], np.asarray(gt)[ok])
    s = f"{ok.sum()} | {med(a):.1f} | {a.mean():.1f} | {med(sgn(e[ok], np.asarray(gt)[ok])):+.1f}"
    if ref is not None:
        r = ape(np.asarray(ref, float)[ok], np.asarray(gt)[ok])
        s += " | %+.1f [%+.1f, %+.1f]" % boot_diff(a, r, np.asarray(scenes)[ok], n=NB)
    return s


def load_so(name):
    out = {}
    for f in glob.glob(str(RAW / "SO" / name / "*.json")):
        for x in json.load(open(f)):
            out[(x["scene"], x["id"])] = x
    return out


def shell(v, margin_mm, shell_mm=0.7):
    """foodscan.volume.carve_shell_corrected_ml (CARVE_SHELL_MM 0.7, MAX_MARGIN 4.5 mm, MIN_FRAC 0.5), copied for local use."""
    if not np.isfinite(v) or margin_mm > 4.5 or v <= 0:
        return v
    area = (36 * np.pi * (v * 1e-6) ** 2) ** (1 / 3)
    return float(max(v - shell_mm * 1e-3 * area * 1e6, 0.5 * v))


def build():
    G = {}
    for f in glob.glob(str(RAW / "GT/*/*.json")):
        for x in json.load(open(f)).values():
            G[(x["scene"], x["id"])] = x
    roots = {"D": ("sam3d_synth_v3_C_off", "gate_synth_v4_off"), "Don": ("sam3d_synth_v3_C2_on", "gate_synth_v4_on"),
             "G": ("G_v3", "G_v4"), "N": ("N_v3", "N_v4"), "GN": ("GN_v3", "GN_v4"), "RM0": ("RM0_v3", "RM0_v4"), "RM1": ("RM1_v3", "RM1_v4"), "D2": ("D2_v3", "D2_v4")}
    R = {}
    for c, names in roots.items():
        R[c] = {}
        for n in names:
            if (RAW / n).exists():
                R[c].update(load_root(n))
    for k, x in load_root("sam3d_synth_v3_C2_off").items():           # C_off (first run, = the 30.7 default row) has no shell-0 field: take the re-run's
        if k in R["D"] and "ship_auto_shell0_ml" not in R["D"][k]:
            R["D"][k]["ship_auto_shell0_ml"] = x["ship_auto_shell0_ml"]
    SO = {c: {**load_so(f"SO_{c}_v3"), **load_so(f"SO_{c}_v4")} for c in ("D", "GN", "GNF")}
    items = []
    for k, r in R["D"].items():
        if not (r["gt_ml"] and r["gt_ml"] > 1 and not r["off_container"] and r.get("ship_auto_ml") is not None):
            continue
        if k not in G or k not in R["Don"]:
            continue
        g = G[k]
        sf = r.get("stack_frac_any")
        if sf is None:
            sf = LEAK[k]["stack_frac_any"] if k in LEAK else g["stack_frac"]
        sk = f"{k[0]}:{k[1]}"
        soft = bool(SOFT[sk]["soft"] or SOFT[sk]["topping"]) if sk in SOFT else r["source"] in ("procedural_piece", "procedural_topping")
        d = dict(scene=k[0], id=k[1], ds=r["ds"], name=r["name"], source=r["source"], container=r["container"], gt=r["gt_ml"], soft=soft,
                 leaf=r["source"] == "procedural_leaves",          # 13 in v3 (= posecorr_split.md), 14 in v4; nv3d 'salad' sushi / beef strip are solid scans
                 topping=r["source"] == "procedural_topping", stack=sf, stacked=sf >= 0.10, touch=g["touch_frac"], envgt=g["gt_env_ml"], vsf=g["vsf"], csf=g["csf"],
                 default=r["ship_auto_ml"], default_sh0=r["ship_auto_shell0_ml"], native=r["native_auto"], plane=r["ship_plane_ml"],
                 sigma=r["sigma_hat"], used=r["ship_auto_used"], pose_D=r["pose_err"]["D"]["al_t_mm"] if r["pose_err"] else None,
                 cells=g["cells"], thick_mm=r["gt_ml"] * 1e3 / (4.0 * max(g["cells"], 1)))
        for c in ("Don", "G", "N", "GN"):
            x = R[c].get(k)
            d[f"{c}_ship"] = x["ship_auto_ml"] if x else np.nan
            d[f"{c}_sh0"] = x["ship_auto_shell0_ml"] if x else np.nan
        x = R["GN"].get(k)
        # GN: the auto gate rejects noise-free depth (sigma_hat < 0.3 mm) and falls back to plane closing, so the GN_* columns above are a carve/plane mixture;
        # GNF_* = carve FORCED (margin = max(1 mm, sigma_hat) = 1 mm) on the same GN scans, raw (= shell 0) and shell-corrected exactly as carve_shell_corrected_ml
        raw2 = x.get("carve_vox2_forced_ml", np.nan) if x else np.nan
        raw1 = x.get("carve_vox1_forced_ml", np.nan) if x else np.nan
        d["GNF_sh0"], d["GNF_sh0_vox1"] = raw2, raw1
        d["GNF_ship"] = shell(raw2, x.get("forced_margin_mm", 1.0)) if x else np.nan
        d["GN_gate_used"] = bool(x.get("auto_gate_used")) if x and "auto_gate_used" in x else None
        for c in ("RM0", "RM1", "D2"):
            x = R[c].get(k)
            d[c] = (x["volume_ml"] if c != "D2" else x["ship_auto_ml"]) if x else np.nan
        s = g["gt_env_ml"] / g["hm"] if g["hm"] > 0 else np.nan                         # remove the max-per-cell slope bias of the cell sums
        d.update(hm_env=g["gt_env_ml"], hm_vis=g["hm_vis"] * s, hm_hid=g["hm_hid"] * s, thick=g["thick"] * s, under_nbr=g["under_nbr"] * s, under_void=g["under_void"] * s,
                 hid_frac=g["hm_hid"] / g["hm"] if g["hm"] > 0 else np.nan, thick_hid_frac=g["thick_hid"] / g["thick"] if g["thick"] > 0 else np.nan)
        d["under_nbr_frac"] = d["under_nbr"] / d["gt"]
        for c in ("D", "GN", "GNF"):
            x = SO[c].get(k)
            for v in ("base", "stacked", "edge", "cross", "all", "amodal", "amodal_p10"):
                d[f"SO{c}_{v}"] = x[v] if x else np.nan
            d[f"SO{c}_used"] = x["used"] if x else None
            for v in ("stacked", "edge", "cross", "other"):
                d[f"lost_{c}_{v}"] = x["lost_ml"][v] if x else np.nan
        items.append(d)
    json.dump(items, open(OUT / "items.json", "w"))
    with open(OUT / "items.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)
    return items


def tables(I):
    md = ["# Synth error budget: tables (auto-generated by pipeline/eval/errbudget_synth_report.py)\n"]
    q = np.quantile([i["gt"] for i in I], [1 / 3, 2 / 3])
    md.append(f"Items: {len(I)} (v3 {sum(i['ds'] == 'v3' for i in I)}, v4 {sum(i['ds'] == 'v4' for i in I)}); scenes {len({i['scene'] for i in I})}. Size terciles of GT volume (pooled): <= {q[0]:.1f} mL, <= {q[1]:.1f} mL, larger.")
    md.append("APE = 100|est/gt-1|; CI = paired scene-clustered bootstrap (%d resamples) of the change in MEDIAN APE vs the default row on the same items.\n" % NB)
    sel = {"v3": lambda i: i["ds"] == "v3", "v4": lambda i: i["ds"] == "v4", "pooled v3+v4": lambda i: True}
    # ---- A: ladder
    cols = [("DEFAULT A (shell 0.7, pose off; as 30.7/32.5)", "default"), ("shell 0 (pose off)", "default_sh0"), ("native auto k=1 (no shell, no underside corr)", "native"),
            ("shipped --volume plane", "plane"),
            ("[software, not oracle] pose_correct ON + shell 0.7", "Don_ship"), ("[software, not oracle] pose_correct ON + shell 0 (the 'D' cell)", "Don_sh0"),
            ("ORACLE 1: GT camera poses (D->G), shell 0.7", "G_ship"), ("ORACLE 2: noise-free depth only, drifted poses, shell 0.7", "N_ship"),
            ("(CUM 1+2 as the pipeline gates it: auto gate rejects sigma_hat<0.3 mm -> mostly plane closing; NOT a clean rung)", "GN_ship"),
            ("CUM 1+2: GT poses + noise-free depth, carve FORCED (margin 1 mm), shell 0.7", "GNF_ship"), ("CUM 1+2 forced, shell 0 (raw carve, 2 mm grid)", "GNF_sh0"),
            ("CUM 1+2 forced, shell 0, 1 mm carve grid (resolution probe)", "GNF_sh0_vox1"),
            ("CUM 1+2 forced + oracle stacked restore (stack_oracle, native base, no shell)", "SOGNF_stacked"), ("CUM 1+2 forced + oracle edge restore", "SOGNF_edge"),
            ("CUM 1+2 forced + oracle cross-label restore", "SOGNF_cross"), ("CUM 1+2 forced + all three hidden-volume oracles", "SOGNF_all"), ("   (same scans, same estimator, no oracle = SOGNF_base)", "SOGNF_base"),
            ("[run_meal's own fuse settings: stride 2, conf>=2; else = default row]", "D2"),
            ("[ref, not an estimator] GT ideal amodal height map (envelope, support->top)", "envgt"), ("[ref] visible-from-above columns only (hm_vis)", "hm_vis"),
            ("[ref] per-cell top-bottom thickness sum (perfect column model incl. underside)", "thick")]
    md.append("## A. Oracle ladder (one substitution at a time, then cumulative)\n")
    for nm, f in sel.items():
        S = [i for i in I if f(i)]
        gt = [i["gt"] for i in S]
        sc = [i["scene"] for i in S]
        md.append(f"\n### {nm} (n={len(S)})\n\n| variant | n | median APE % | mean APE % | median signed % | d median APE vs DEFAULT [95% CI] |\n|---|---|---|---|---|---|")
        for lab, k in cols:
            e = [i.get(k, np.nan) for i in S]
            if not np.isfinite(np.array(e, float)).any():
                continue
            md.append(f"| {lab} | {cell(e, gt, sc, [i['default'] for i in S])} |")
    md.append("\n### A2. Waterfall (pooled v3+v4, each rung vs the previous rung, paired, scene-clustered CI)\n\n| rung | median APE % | median signed % | d vs previous rung [CI] | d vs default [CI] |\n|---|---|---|---|---|")
    gtp = np.array([i["gt"] for i in I])
    scp = np.array([i["scene"] for i in I])
    prev = None
    for lab, k in (("default (shell 0.7, drifted poses, GT labels, GT dish)", "default"), ("+ GT camera poses [oracle]", "G_ship"), ("+ noise-free depth, carve forced past the sigma gate [oracle]", "GNF_ship"),
                   ("+ shell 0 instead of 0.7 [a tuning choice, not an oracle]", "GNF_sh0"), ("+ GT hidden volume restored: stacked cells [oracle]", "SOGNF_stacked"), ("+ GT hidden volume: stacked+edge+cross [oracle]", "SOGNF_all")):
        e = np.array([i[k] for i in I], float)
        a = ape(e, gtp)
        dp = "" if prev is None else "%+.1f [%+.1f, %+.1f]" % boot_diff(a, prev, scp, n=NB)
        d0 = "" if k == "default" else "%+.1f [%+.1f, %+.1f]" % boot_diff(a, ape([i["default"] for i in I], gtp), scp, n=NB)
        md.append(f"| {lab} | {med(a):.1f} | {med(sgn(e, gtp)):+.1f} | {dp} | {d0} |")
        if k != "SOGNF_stacked":
            prev = a
    # ---- B: class table
    cls = {"soft (MPM piece/topping)": lambda i: i["soft"], "rigid": lambda i: not i["soft"], "leafy (procedural_leaves)": lambda i: i["leaf"], "topping (sauce/cream)": lambda i: i["topping"],
           "stacked (>=10 % footprint under a neighbour)": lambda i: i["stacked"], "isolated (<10 %)": lambda i: not i["stacked"],
           "plate": lambda i: i["container"] == "plate", "bowl": lambda i: i["container"] == "bowl",
           "size tercile small": lambda i: i["gt"] <= q[0], "size tercile mid": lambda i: q[0] < i["gt"] <= q[1], "size tercile large": lambda i: i["gt"] > q[1],
           "touching a neighbour (>10 % footprint within 4 mm)": lambda i: i["touch"] > 0.10, "not touching": lambda i: i["touch"] <= 0.10,
           "isolated non-leaf": lambda i: (not i["stacked"]) and not i["leaf"], "non-leaf (all)": lambda i: not i["leaf"], "v3": lambda i: i["ds"] == "v3", "v4": lambda i: i["ds"] == "v4", "ALL": lambda i: True}
    md.append("\n## B. Residual by class (pooled v3+v4 unless the row says v3 / v4): median APE % / median signed %\n")
    ccols = [("default", "default"), ("GT poses", "G_ship"), ("GT poses+clean depth (forced carve)", "GNF_ship"), ("GNF + all hidden oracles", "SOGNF_all"), ("GNF native base", "SOGNF_base"),
             ("ideal height map", "envgt"), ("visible-only columns", "hm_vis"), ("column model (top-bottom)", "thick")]
    md.append("| class | n | " + " | ".join(c[0] for c in ccols) + " | hidden solid frac (median) | share with hidden < 5 % |\n|---|---|" + "---|" * (len(ccols) + 2))
    for nm, f in cls.items():
        S = [i for i in I if f(i)]
        g = np.array([i["gt"] for i in S])
        row = []
        for _, k in ccols:
            e = np.array([i.get(k, np.nan) for i in S], float)
            ok = np.isfinite(e)
            row.append("%.1f / %+.1f" % (med(ape(e[ok], g[ok])), med(sgn(e[ok], g[ok]))) if ok.sum() else "-")
        hf = np.array([i["thick_hid_frac"] for i in S])
        md.append(f"| {nm} | {len(S)} | " + " | ".join(row) + f" | {np.nanmedian(hf):.3f} | {100 * np.nanmean(hf < 0.05):.0f} % |")
    md.append("\nCI of the change default -> GT poses and default -> GNF per class (scene-clustered, median APE):\n\n| class | n | G - default [CI] | GNF - default [CI] |\n|---|---|---|---|")
    for nm, f in cls.items():
        S = [i for i in I if f(i)]
        if len({i["scene"] for i in S}) < 3:
            continue
        g = np.array([i["gt"] for i in S])
        sc = np.array([i["scene"] for i in S])
        d0 = ape([i["default"] for i in S], g)
        out = []
        for k in ("G_ship", "GNF_ship"):
            e = np.array([i[k] for i in S], float)
            ok = np.isfinite(e)
            out.append("%+.1f [%+.1f, %+.1f]" % boot_diff(ape(e[ok], g[ok]), d0[ok], sc[ok], n=NB))
        md.append(f"| {nm} | {len(S)} | {out[0]} | {out[1]} |")
    # ---- C: hidden-volume budget
    md.append("\n## C. How much of the GT volume is unobservable from above, and what a perfect visible-only estimator could reach\n")
    md.append("hidden solid fraction h = (sum over footprint cells where another item's top is >1 mm higher of the item's own column thickness) / (sum of its column thickness), from the 2 mm GT cells.\n")
    md.append("| class | n | median h | p75 h | share h<5 % | share h<10 % | share h>=25 % | share |env/gt-1|<10 % AND h<5 % |\n|---|---|---|---|---|---|---|---|")
    for nm in ("ALL", "stacked (>=10 % footprint under a neighbour)", "isolated (<10 %)", "soft (MPM piece/topping)", "rigid", "leafy (procedural_leaves)", "v3", "v4"):
        S = [i for i in I if cls[nm](i)]
        h = np.array([i["thick_hid_frac"] for i in S])
        ev = np.array([abs(i["envgt"] / i["gt"] - 1) for i in S])
        md.append(f"| {nm} | {len(S)} | {np.nanmedian(h):.3f} | {np.nanpercentile(h, 75):.3f} | {100 * np.nanmean(h < .05):.0f} % | {100 * np.nanmean(h < .10):.0f} % | {100 * np.nanmean(h >= .25):.0f} % | {100 * np.mean((h < .05) & (ev < .10)):.0f} % |")
    rng = np.random.default_rng(1)
    md.append("\nScene-clustered 95 % CI of the MEDIAN hidden solid fraction h (a perfect visible-only estimator that returns exactly the visible solid has APE = h):\n")
    for nm in ("ALL", "v3", "v4", "stacked (>=10 % footprint under a neighbour)", "isolated (<10 %)"):
        S = [i for i in I if cls[nm](i)]
        h = np.array([i["thick_hid_frac"] for i in S])
        sc = np.array([i["scene"] for i in S])
        us = np.unique(sc)
        idx = [np.nonzero(sc == s)[0] for s in us]
        bm = [np.nanmedian(h[np.concatenate([idx[j] for j in rng.integers(0, len(us), len(us))])]) for _ in range(NB)]
        md.append(f"- {nm}: median h = {100 * np.nanmedian(h):.1f} % [{100 * np.percentile(bm, 2.5):.1f}, {100 * np.percentile(bm, 97.5):.1f}], n = {len(S)}")
    # failure-mode taxonomy
    def mode(i):
        if i["leaf"]:
            return "1 leafy (solid sheets in a 20-40x envelope)"
        if i["thick_hid_frac"] >= 0.25:
            return "2 buried: >= 25 % of its solid under a neighbour"
        if i["under_nbr_frac"] >= 0.5:
            return "3 draped: >= 50 % of its column height-map is neighbour underneath"
        if i["thick_mm"] < 2 * (i["sigma"] or 4.0):
            return "4 thin film (mean thickness < 2 sigma_hat)"
        return "5 rest"
    md.append("\n### Failure-mode taxonomy (first matching rule): default, GT poses, GT poses + clean depth (forced carve)\n\n| mode | n | default med APE / signed | GT poses | GNF | items with APE>50 % (default) |\n|---|---|---|---|---|---|")
    for m in sorted({mode(i) for i in I}):
        S = [i for i in I if mode(i) == m]
        g = np.array([i["gt"] for i in S])
        row = []
        for k in ("default", "G_ship", "GNF_ship"):
            e = np.array([i[k] for i in S], float)
            row.append("%.1f / %+.1f" % (med(ape(e, g)), med(sgn(e, g))))
        md.append(f"| {m} | {len(S)} | {' | '.join(row)} | {(ape([i['default'] for i in S], g) > 50).sum()} |")
    md.append("")
    for drop in ("1", "12", "123", "1234"):
        S = [i for i in I if not any(mode(i).startswith(c) for c in drop)]
        g = np.array([i["gt"] for i in S])
        md.append(f"- drop modes {','.join(drop)}: n={len(S)}, median APE default {med(ape([i['default'] for i in S], g)):.1f}, GT poses {med(ape([i['G_ship'] for i in S], g)):.1f}, GNF {med(ape([i['GNF_ship'] for i in S], g)):.1f} (signed {med(sgn([i['GNF_ship'] for i in S], g)):+.1f}); mean APE default {ape([i['default'] for i in S], g).mean():.1f}")
    md.append("\n### Share of items within 5 % / 10 % / 20 % APE\n\n| variant | within 5 % | within 10 % | within 20 % |\n|---|---|---|---|")
    for lab, k in (("default", "default"), ("GT poses", "G_ship"), ("GT poses + clean depth (forced carve)", "GNF_ship"), ("GNF + all hidden oracles", "SOGNF_all"), ("ideal height map", "envgt"), ("column model (perfect top & bottom per cell)", "thick")):
        a = ape([i[k] for i in I], [i["gt"] for i in I])
        a = a[np.isfinite(a)]
        md.append(f"| {lab} | {100 * np.mean(a < 5):.0f} % | {100 * np.mean(a < 10):.0f} % | {100 * np.mean(a < 20):.0f} % |")
    # ---- D: real run_meal
    if any(np.isfinite(i["RM0"]) for i in I):
        md.append("\n## D. The real foodscan.run_meal (GT masks) vs the harness default, same items\n")
        md.append("| variant | n | median APE % | mean APE % | median signed % | d median APE vs DEFAULT [CI] |\n|---|---|---|---|---|---|")
        for nm, f in sel.items():
            S = [i for i in I if f(i) and np.isfinite(i["RM0"]) and np.isfinite(i["RM1"])]
            gt = [i["gt"] for i in S]
            sc = [i["scene"] for i in S]
            md.append(f"| **{nm} (n={len(S)} items matched in both run_meal runs)** | | | | | |")
            for lab, k in (("harness DEFAULT (gt_run: GT dish support, fuse stride 1, conf>=1)", "default"), ("D2: harness with run_meal's fuse settings (stride 2, conf>=2)", "D2"),
                           ("run_meal RM0 (no container: table-plane support, stride 2, auto carve)", "RM0"), ("run_meal RM1 (--container from GT dish points, ICP-registered; plane closing, no carve)", "RM1")):
                e = [i.get(k, np.nan) for i in S]
                md.append(f"| {lab} | {cell(e, gt, sc, [i['default'] for i in S])} |")
    # ---- E: worst items
    ws = sorted(I, key=lambda i: -ape(i["default"], i["gt"]))
    def row(i):
        return (f"| {i['scene']}:{i['id']} | {i['ds']} | {i['name'][:20]} | {i['container']} | {i['gt']:.1f} | {i['default']:.1f} | {ape(i['default'], i['gt']):.0f} | {sgn(i['default'], i['gt']):+.0f} | {i['stack']:.2f} | {i['thick_hid_frac']:.2f} | "
                f"{i['under_nbr_frac']:.2f} | {i['envgt'] / i['gt']:.1f} | {ape(i['G_ship'], i['gt']):.0f} | {ape(i['GNF_ship'], i['gt']):.0f} | {mode(i)[:1]} |")
    head = "| item | ds | name | dish | GT mL | default mL | APE % | signed % | stack frac | hidden frac | under-neighbour/GT | GT env / GT | APE GT poses | APE GNF | mode |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    md.append("\n## E. Worst items (default APE), mode 1 leafy 2 buried 3 draped 4 thin 5 rest\n\n### 15 worst, pooled (all leafy)\n\n" + head)
    md += [row(i) for i in ws[:15]]
    md.append("\n### 15 worst non-leaf, pooled\n\n" + head)
    md += [row(i) for i in [j for j in ws if not j["leaf"]][:15]]
    md.append("\n### 15 worst non-leaf, v4 only\n\n" + head)
    md += [row(i) for i in [j for j in ws if not j["leaf"] and j["ds"] == "v4"][:15]]
    # ---- G: decomposition of the gap between GT volume and the visible-surface height map
    md.append("\n## G. Where the GT volume is not in the visible-from-above height map (per-item medians as % of GT volume; lost_* = stack_oracle 2 mm lost-cell volumes on the default roots)\n")
    md.append("| class | n | GT/ideal-height-map (solid fraction) | hidden solid under a neighbour | held up by a neighbour (draped) | air under the item | lost: stacked | lost: edge | lost: cross-label | lost: other |\n|---|---|---|---|---|---|---|---|---|---|")
    for nm in ("ALL", "stacked (>=10 % footprint under a neighbour)", "isolated (<10 %)", "soft (MPM piece/topping)", "rigid", "leafy (procedural_leaves)", "topping (sauce/cream)", "plate", "bowl", "v3", "v4"):
        S = [i for i in I if cls[nm](i)]
        g = np.array([i["gt"] for i in S])
        f = lambda k: 100 * np.nanmedian(np.array([i[k] for i in S], float) / g)       # noqa: E731
        md.append(f"| {nm} | {len(S)} | {100 * np.nanmedian(g / np.array([i['envgt'] for i in S])):.0f} % | {100 * np.nanmedian([i['thick_hid_frac'] for i in S]):.1f} % | {f('under_nbr'):.1f} % | {f('under_void'):.1f} % | "
                  f"{f('lost_D_stacked'):.1f} % | {f('lost_D_edge'):.1f} % | {f('lost_D_cross'):.1f} % | {f('lost_D_other'):.1f} % |")
    tot = {k: np.nansum([i[k] for i in I]) for k in ("gt", "lost_D_stacked", "lost_D_edge", "lost_D_cross", "lost_D_other")}
    md.append("\nPooled volume sums (mL over all 317 items): GT %.0f; lost stacked %.0f (%.1f %%), edge %.0f (%.1f %%), cross-label %.0f (%.1f %%), other %.0f (%.1f %%)."
              % (tot["gt"], tot["lost_D_stacked"], 100 * tot["lost_D_stacked"] / tot["gt"], tot["lost_D_edge"], 100 * tot["lost_D_edge"] / tot["gt"], tot["lost_D_cross"], 100 * tot["lost_D_cross"] / tot["gt"], tot["lost_D_other"], 100 * tot["lost_D_other"] / tot["gt"]))
    amodal(md, I)
    (OUT / "tables.md").write_text("\n".join(md) + "\n")
    return md


def amodal(md, I):
    """Existing hidden-volume work, paired deltas on the same items (scene-clustered CI)."""
    A = RAW / "amodal"
    gtmap = {(i["scene"], i["id"]): i for i in I}
    so = {}
    for f in glob.glob(str(A / "amodal_v3/so_B2/*.json")):
        for x in json.load(open(f)):
            so[(x["scene"], x["id"])] = x
    l3 = {}
    for f in glob.glob(str(A / "amodal_v3/run3b/rows_*.json")):
        for x in json.load(open(f)):
            l3[(x["scene"], x["id"])] = x
    ss = {}
    for f in glob.glob(str(A / "sam3d_synth_v3_stack_sam_B2/*/*.json")):
        for x in json.load(open(f)):
            ss[(x["scene"], x["id"])] = x
    split = {k: v["split"] for k, v in so.items()}
    md.append("\n## F. Existing hidden-volume repairs: paired deltas vs their own baseline on the same items (v3 val+test; baseline = B2 auto carve, no shell, drifted poses)\n")
    md.append("The learned / p10 / SAM work was done on the repoB2 'B2 auto k=1.0' baseline (28.1 median on 142 items), not on the 30.7 default (shell 0.7); deltas are within-row. "
              "val = 30 scenes (epoch / threshold / config chosen on it), test = 20 scenes (lightly contaminated, see learned_amodal.md Caveats).\n")
    md.append("| variant | subset | n | base med APE | variant med APE | d median APE [95% CI] | base signed | variant signed |\n|---|---|---|---|---|---|---|---|")
    def pair(lab, V, key, bkey, sub, filt):
        ks = [k for k in V if k in gtmap and filt(k) and np.isfinite(V[k].get(key, np.nan) if V[k].get(key) is not None else np.nan) and V[k].get(bkey) is not None]
        if len(ks) < 5:
            return
        g = np.array([gtmap[k]["gt"] for k in ks])
        b = np.array([V[k][bkey] for k in ks], float)
        v = np.array([V[k][key] for k in ks], float)
        sc = [k[0] for k in ks]
        d = boot_diff(ape(v, g), ape(b, g), sc, n=NB)
        md.append(f"| {lab} | {sub} | {len(ks)} | {med(ape(b, g)):.1f} | {med(ape(v, g)):.1f} | {d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}] | {med(sgn(b, g)):+.1f} | {med(sgn(v, g)):+.1f} |")
    subs = {"all": lambda k: True, "stacked": lambda k: gtmap[k]["stacked"], "isolated": lambda k: not gtmap[k]["stacked"], "non-leaf": lambda k: not gtmap[k]["leaf"], "val scenes": lambda k: split.get(k, "") == "val", "test scenes": lambda k: split.get(k, "") == "test"}
    for sub, f in subs.items():
        for lab, V, key, bk in (("oracle stacked restore", so, "stacked", "base"), ("oracle edge restore", so, "edge", "base"), ("oracle cross-label restore", so, "cross", "base"), ("oracle all three", so, "all", "base"),
                                ("non-oracle amodal hull, lowest height", so, "amodal", "base"), ("p10 hull fill (non-oracle, hand rule)", so, "amodal_p10", "base"),
                                ("[on the GT-pose root] p10 fill", ss, "p10", "base"), ("[on the GT-pose root] SAM 3D stacked prior A", ss, "A", "base"), ("[on the GT-pose root] SAM 3D B = max(A, p10)", ss, "B", "base"),
                                ("learned U-Net hybrid (gated)", l3, "hybrid_ml", "auto_ml"), ("learned hybrid, un-gated", l3, "hybrid_ungated_ml", "auto_ml"), ("learned model volume alone", l3, "model_ml", "auto_ml")):
            pair(lab, V, key, bk, sub, f)
    # v4 held-out for the non-learned fills (stack_oracle on the default v4 roots)
    so4 = {k: v for k, v in {**load_so("SO_D_v4")}.items() if k in gtmap}
    md.append("\n### v4 (50 fresh scenes, never used for any selection): the hand-made / oracle repairs on the v4 default roots (stack_oracle native base; learned amodal and SAM-stacked were NOT run on v4: data/amodal_v4 is empty)\n")
    md.append("| variant | subset | n | base med APE | variant med APE | d median APE [95% CI] | base signed | variant signed |\n|---|---|---|---|---|---|---|---|")
    for sub, f in (("all", lambda k: True), ("stacked", lambda k: gtmap[k]["stacked"]), ("non-leaf", lambda k: not gtmap[k]["leaf"])):
        for lab, key in (("oracle stacked restore", "stacked"), ("oracle all three", "all"), ("p10 hull fill", "amodal_p10"), ("amodal hull, lowest height", "amodal")):
            pair(lab, so4, key, "base", sub, f)
    # same on v3 default roots for the held-out comparison (the pipeline = no learned)
    so3 = {k: v for k, v in load_so("SO_D_v3").items() if k in gtmap}
    md.append("\n### v3 re-run of the same repairs on the 30.7 default root (C_off), for the v3-vs-v4 comparison\n")
    md.append("| variant | subset | n | base med APE | variant med APE | d median APE [95% CI] | base signed | variant signed |\n|---|---|---|---|---|---|---|---|")
    for sub, f in (("all", lambda k: True), ("stacked", lambda k: gtmap[k]["stacked"]), ("non-leaf", lambda k: not gtmap[k]["leaf"])):
        for lab, key in (("oracle stacked restore", "stacked"), ("oracle all three", "all"), ("p10 hull fill", "amodal_p10"), ("amodal hull, lowest height", "amodal")):
            pair(lab, so3, key, "base", sub, f)


if __name__ == "__main__":
    items = build()
    print(len(items), "items;", sum(i["ds"] == "v3" for i in items), "v3", sum(i["ds"] == "v4" for i in items), "v4")
    tables(items)
