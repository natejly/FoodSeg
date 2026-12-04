"""PAR/claims audit of docs/SURFACE_BIAS.md (study `surfbias`): recomputation of the claims that need a plate-only value or a statistic the document does not give.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/surfbias_recompute.py [--boot 2000]

Reads (read-only): the per-item rows of the study, /home/nate/data/foodseg_main/surfbias/{out,jit} (the other session's data tree, not in git; the committed summaries in
results/surfbias/ are produced from exactly these rows), and the frozen constants results/surfbias/{fix/frozen.json,joint/joint_cv.json}.
Writes: results/par_claims/surfbias_recompute/{recompute.json,summary.txt}.
The study's own code (pipeline/eval/surfbias_agg.py, surfbias_hfix.py, surfbias_joint.py, surfbias_jit_agg.py) is imported UNCHANGED; the only additions are the plate filter
(row["kind"] == "plate", the dish type of gt.json that the study's own strata use) and the extra statistics named below.  Scene-clustered bootstrap, seed 0, as in the study.
Plate rows are the plate stratum of the 40 DEV scenes (66 items in 21 scenes at B, P and NP) or of the 29 tdsim DEV scenes (jitter arms).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

WT = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(WT / "pipeline"))
from eval import surfbias_agg as AG          # noqa: E402
from eval import surfbias_hfix as H          # noqa: E402
from eval import surfbias_joint as J         # noqa: E402
from eval import surfbias_jit_agg as JA      # noqa: E402

DATA = Path("/home/nate/data/foodseg_main/surfbias")
OUT_ROOT = DATA / "out"
JIT_ROOT = DATA / "jit"
RES = WT / "results" / "par_claims" / "surfbias_recompute"
LINES: list[str] = []
RESULT: dict = {}


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


def ci(t, d=1):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def plate(r):
    return r.get("kind") == "plate"


def pair(rows_a, rows_b):
    ka = {(r["scene"], r["id"]): r for r in rows_a}
    return [(ka[(r["scene"], r["id"])], r) for r in rows_b if (r["scene"], r["id"]) in ka]


def ape_delta(rows_a, rows_b, boot):
    """median over paired items of (APE_b - APE_a), scene-clustered CI; items matched on (scene, id)."""
    pr = pair(rows_a, rows_b)
    d = np.array([100 * abs(b["total_ml"]) / b["gt_ml"] - 100 * abs(a["total_ml"]) / a["gt_ml"] for a, b in pr])
    return AG.boot_ci(d, [b["scene"] for a, b in pr], np.median, boot), len(pr)


def boot_diff_median(vals, scenes, ma, mb, n=2000, seed=0):
    vals, scenes, ma, mb = np.asarray(vals, float), np.asarray(scenes), np.asarray(ma, bool), np.asarray(mb, bool)
    us = np.unique(scenes)
    idx = [np.nonzero(scenes == s)[0] for s in us]
    rng = np.random.default_rng(seed)
    est = []
    for _ in range(n):
        pick = np.concatenate([idx[i] for i in rng.integers(0, len(us), len(us))])
        va, vb = vals[pick][ma[pick]], vals[pick][mb[pick]]
        if len(va) and len(vb):
            est.append(np.median(va) - np.median(vb))
    return float(np.median(vals[ma]) - np.median(vals[mb])), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def load(tag, rung, root=OUT_ROOT):
    return AG.load_rows(root, tag, rung)


# --------------------------------------------------------------------------------------------------------------------------------------------------------------
def s1_headline(boot):
    """C01 / C03: reproduction of the stored APE, the Table-2 headline for all items and plates; exact reproduction of the committed budget.json."""
    say("\n## S1 headline: all items and plates, rungs B / P / NP (stock tag, DEV-40)")
    committed = json.load(open(WT / "results/surfbias/dev/budget.json"))
    res = {}
    for rg in ("B", "P", "NP"):
        rows = load("stock", rg)
        pl = [r for r in rows if plate(r)]
        bw = [r for r in rows if r.get("kind") == "bowl"]
        t_all, t_pl = AG.table(rows, boot), AG.table(pl, boot)
        c_all = committed[rg]["all"]
        c_pl = committed[rg]["strata"]["plate"]
        diffs = {k: abs(t_all[k][0] - c_all[k][0]) for k in ("signed_pct", "ape_pct")}
        diffs.update({f"{c}_pct": abs(t_all[c]["pct"][0] - c_all[c]["pct"][0]) for c in AG.ORDER})
        diffs_pl = {k: abs(t_pl[k][0] - c_pl[k][0]) for k in ("signed_pct", "ape_pct")}
        diffs_pl.update({f"{c}_pct": abs(t_pl[c]["pct"][0] - c_pl[c]["pct"][0]) for c in AG.ORDER})
        res[rg] = {"n_all": len(rows), "n_scenes_all": len({r['scene'] for r in rows}), "n_plate": len(pl), "n_plate_scenes": len({r['scene'] for r in pl}), "n_bowl": len(bw),
                   "all": {"signed": t_all["signed_pct"], "ape": t_all["ape_pct"]}, "plate": {"signed": t_pl["signed_pct"], "ape": t_pl["ape_pct"]},
                   "max_abs_point_diff_vs_committed_all": max(diffs.values()), "max_abs_point_diff_vs_committed_plate": max(diffs_pl.values()),
                   "plate_components_pct": {c: t_pl[c]["pct"] for c in ("support", "top", "side", "bottom_vis", "hidden", "far", "shell", "hidden_model")},
                   "plate_groups": t_pl["groups"], "plate_offsets_mm": {k: t_pl[k] for k in ("offset_top_mm", "offset_side_mm", "offset_hidden_mm", "support_err_mm")}}
        say(f"{rg}: all n={len(rows)}: signed {ci(t_all['signed_pct'])}, APE {ci(t_all['ape_pct'])} | plate n={len(pl)} ({res[rg]['n_plate_scenes']} scenes): signed {ci(t_pl['signed_pct'])}, APE {ci(t_pl['ape_pct'])}"
            f" | max |point diff| vs committed budget.json: all {res[rg]['max_abs_point_diff_vs_committed_all']:.2e}, plate {res[rg]['max_abs_point_diff_vs_committed_plate']:.2e}")
    RESULT["headline"] = res


def s2_surface_offsets(boot):
    """C04: offsets by path at B (carve path vs plane-closing path), plates."""
    say("\n## S2 surface offsets (mm) and component % by path")
    res = {}
    for rg in ("B", "P", "NP"):
        rows = load("stock", rg)
        for lab, sel in (("all", lambda r: True), ("plate", plate), ("plate_carve", lambda r: plate(r) and r.get("path", "carve") == "carve"), ("all_carve", lambda r: r.get("path", "carve") == "carve"),
                         ("plate_plane", lambda r: plate(r) and r.get("path", "carve") == "plane"), ("all_plane", lambda r: r.get("path", "carve") == "plane")):
            sub = [r for r in rows if sel(r)]
            if len(sub) < 3:
                continue
            t = AG.table(sub, boot)
            res[f"{rg}/{lab}"] = {"n": len(sub), "signed": t["signed_pct"], "ape": t["ape_pct"], "offset_top_mm": t["offset_top_mm"], "offset_side_mm": t["offset_side_mm"], "offset_hidden_mm": t["offset_hidden_mm"],
                                  "top_pct": t["top"]["pct"], "side_pct": t["side"]["pct"], "hidden_pct": t["hidden"]["pct"], "hidden_model_pct": t["hidden_model"]["pct"], "shell_pct": t["shell"]["pct"],
                                  "far_pct": t["far"]["pct"], "groups": t["groups"]}
            say(f"{rg} {lab:12s} n={len(sub):3d} signed {ci(t['signed_pct'])} APE {ci(t['ape_pct'])} | top {ci(t['offset_top_mm'], 2)} mm, side {ci(t['offset_side_mm'], 2)} mm, hidden {ci(t['offset_hidden_mm'], 2)} mm"
                f" | top% {t['top']['pct'][0]:.1f} side% {t['side']['pct'][0]:.1f} hidden% {t['hidden']['pct'][0]:.1f} hmodel% {t['hidden_model']['pct'][0]:.1f} shell% {t['shell']['pct'][0]:.1f} far% {t['far']['pct'][0]:.1f}")
    RESULT["offsets_by_path"] = res


def s3_hidden_is_the_error(boot):
    """C05 / C06: which component carries the total (Spearman with TOTAL, per rung), variance ratio, hidden group, convex / concave at NP; all items and plates."""
    say("\n## S3 hidden vs total: Spearman, variance ratio, hidden group, convex / concave")
    res = {}
    for rg in ("B", "P", "NP"):
        rows = load("stock", rg)
        for lab, sub in (("all", rows), ("plate", [r for r in rows if plate(r)])):
            names, rho = AG.spearman(sub)
            tot = names.index("TOTAL")
            rt = {n: float(rho[i, tot]) for i, n in enumerate(names) if n != "TOTAL"}
            rank = sorted(rt, key=lambda k: -abs(rt[k]))
            canc = AG.cancellation(sub)
            i_h, i_hm = names.index("hidden"), names.index("hidden_model")
            res[f"{rg}/{lab}"] = {"n": len(sub), "rho_with_total": rt, "ranking": rank, "rho_hidden_total": rt["hidden"], "rho_hidden_hiddenmodel": float(rho[i_h, i_hm]), "var_ratio": canc["ratio"]}
            say(f"{rg} {lab:5s} n={len(sub):3d}: var(total)/sum var(components) {canc['ratio']:.2f}; rho(hidden,total) {rt['hidden']:.2f}, rho(hidden,hidden_model) {rho[i_h, i_hm]:.2f}; "
                f"rho with total, top 4: " + ", ".join(f"{k} {rt[k]:.2f}" for k in rank[:4]))
    # hidden group, convex / concave (cut = median convexity of ALL items of the rung, as the document's strata)
    for rg in ("B", "NP"):
        rows = load("stock", rg)
        conv_all = np.array([np.nan if r.get("convexity") is None else r["convexity"] for r in rows])
        cut = float(np.nanmedian(conv_all))
        for lab, sub in (("all", rows), ("plate", [r for r in rows if plate(r)])):
            cv = np.array([np.nan if r.get("convexity") is None else r["convexity"] for r in sub])
            sc = [r["scene"] for r in sub]
            gt = np.array([r["gt_ml"] for r in sub])
            grp = AG.group_vals(sub, ("hidden", "hidden_model"))
            hid = np.array([100 * (r.get("hidden") or 0.0) / r["gt_ml"] for r in sub])
            hm = np.array([100 * (r.get("hidden_model") or 0.0) / r["gt_ml"] for r in sub])
            sg = np.array([100 * r["total_ml"] / r["gt_ml"] for r in sub])
            ape = np.abs(sg)
            cx, cc = cv >= cut, cv < cut
            out = {"cut": cut, "n_convex": int(cx.sum()), "n_concave": int(cc.sum())}
            for nm, m in (("convex", cx), ("concave", cc)):
                idx = np.nonzero(m)[0]
                out[nm] = {"hidden_group": AG.boot_ci(grp[idx], [sc[i] for i in idx], np.median, boot), "hidden": AG.boot_ci(hid[idx], [sc[i] for i in idx], np.median, boot),
                           "hidden_model": AG.boot_ci(hm[idx], [sc[i] for i in idx], np.median, boot), "signed": AG.boot_ci(sg[idx], [sc[i] for i in idx], np.median, boot),
                           "ape": AG.boot_ci(ape[idx], [sc[i] for i in idx], np.median, boot)}
            out["diff_concave_minus_convex_hidden_group"] = boot_diff_median(grp, sc, cc, cx, boot)
            out["diff_concave_minus_convex_signed"] = boot_diff_median(sg, sc, cc, cx, boot)
            res[f"{rg}/{lab}/convexity"] = out
            say(f"{rg} {lab:5s} convexity cut {cut:.4f}: convex n={cx.sum()}: hidden group {ci(out['convex']['hidden_group'])} (hidden {out['convex']['hidden'][0]:.1f}, hidden_model {out['convex']['hidden_model'][0]:.1f}), signed {ci(out['convex']['signed'])}"
                f" | concave n={cc.sum()}: hidden group {ci(out['concave']['hidden_group'])} (hidden {out['concave']['hidden'][0]:.1f}, hidden_model {out['concave']['hidden_model'][0]:.1f}), signed {ci(out['concave']['signed'])}"
                f" | concave - convex hidden group {ci(out['diff_concave_minus_convex_hidden_group'])}")
    RESULT["hidden_vs_total"] = res


def s4_path_split(boot):
    """C07: carve vs plane-closing at B (all and plates) and the same items at P / NP."""
    say("\n## S4 B path split (all items and plates), same items at every rung")
    res = {}
    B = load("stock", "B")
    for lab, selp in (("all", lambda r: True), ("plate", plate)):
        for path in ("carve", "plane"):
            keys = {(r["scene"], r["id"]) for r in B if r.get("path", "carve") == path and selp(r)}
            for rg in ("B", "P", "NP"):
                sub = [r for r in load("stock", rg) if (r["scene"], r["id"]) in keys]
                if len(sub) < 3:
                    continue
                t = AG.table(sub, boot)
                res[f"{lab}/{path}/{rg}"] = {"n": len(sub), "n_scenes": len({r["scene"] for r in sub}), "signed": t["signed_pct"], "ape": t["ape_pct"], "hidden_model_pct": t["hidden_model"]["pct"],
                                             "side_pct": t["side"]["pct"], "top_pct": t["top"]["pct"], "mesh_closing_mean_pct": t["mesh_closing"]["mean_pct"]}
                say(f"{lab:5s} {path:5s} items at {rg:2s}: n={len(sub):3d} ({res[f'{lab}/{path}/{rg}']['n_scenes']} scenes) signed {ci(t['signed_pct'])} APE {ci(t['ape_pct'])} side {t['side']['pct'][0]:.1f} hidden_model {t['hidden_model']['pct'][0]:.1f}")
    nB = {lab: (sum(1 for r in B if selp(r) and r.get("path", "carve") == "plane"), sum(1 for r in B if selp(r))) for lab, selp in (("all", lambda r: True), ("plate", plate))}
    res["plane_share_at_B"] = nB
    say("plane-closing items / items at B:", nB)
    # paired carve-vs-plane difference of signed error on plates (unpaired: different items): difference of medians, scene-clustered
    pl = [r for r in B if plate(r)]
    sg = np.array([100 * r["total_ml"] / r["gt_ml"] for r in pl])
    pa = np.array([r.get("path", "carve") for r in pl])
    res["plate_carve_minus_plane_signed"] = boot_diff_median(sg, [r["scene"] for r in pl], pa == "carve", pa == "plane", boot)
    say("plates: carve minus plane signed (difference of medians, scene-clustered CI):", ci(res["plate_carve_minus_plane_signed"]))
    RESULT["path_split"] = res


def s5_rung_gaps_and_jitter(boot):
    """C08: paired rung changes (all items and plates): B->P, P->NP, P->PJ, NP->NPJ; surface / hidden / far / support groups, signed total and the paired APE change."""
    say("\n## S5 paired rung changes and the jitter cost (all items and plates)")
    R = {rg: load("stock", rg) for rg in ("B", "P", "NP", "PJ", "NPJ")}
    res = {}
    for lab, sel in (("all", lambda r: True), ("plate", plate)):
        S = {rg: [r for r in rows if sel(r)] for rg, rows in R.items()}
        for a, b in (("B", "P"), ("P", "NP"), ("P", "PJ"), ("NP", "NPJ")):
            p = AG.paired(S[a], S[b], boot)
            d_ape, n = ape_delta(S[a], S[b], boot)
            ape_a = AG.boot_ci(H.ape(S[a], np.array([r["gt_ml"] + r["total_ml"] for r in S[a]])), [r["scene"] for r in S[a]], np.median, boot)
            ape_b = AG.boot_ci(H.ape(S[b], np.array([r["gt_ml"] + r["total_ml"] for r in S[b]])), [r["scene"] for r in S[b]], np.median, boot)
            res[f"{lab}/{a}->{b}"] = {"n_pairs": p["n_items"], "groups": p["groups"], "total_pct": p["total_ml"]["pct"], "top_pct": p["top"]["pct"], "side_pct": p["side"]["pct"], "shell_pct": p["shell"]["pct"],
                                      "support_pct": p["support"]["pct"], "ape_median_a": ape_a, "ape_median_b": ape_b, "paired_ape_change": d_ape}
            g = p["groups"]
            say(f"{lab:5s} {a}->{b}: n={p['n_items']} surface {ci(g['surface (top+side+bottom_vis+shell)'])} hidden {ci(g['hidden (hidden+hidden_model)'])} contamination {ci(g['contamination (far+neighbour+deep)'])} "
                f"support {ci(g['support'])} total(signed change) {ci(p['total_ml']['pct'])} | top {p['top']['pct'][0]:.1f} side {p['side']['pct'][0]:.1f} shell {p['shell']['pct'][0]:.1f} | "
                f"APE median {ape_a[0]:.1f} [{ape_a[1]:.1f}, {ape_a[2]:.1f}] -> {ape_b[0]:.1f} [{ape_b[1]:.1f}, {ape_b[2]:.1f}]; paired APE change {ci(d_ape)}")
    RESULT["rung_gaps"] = res


def s6_hb_fix(boot):
    """C13: reproduce dev_check (all items), then the frozen Hb arm on plates only, paired per rung, and the 0.4 rule."""
    say("\n## S6 Hb arm (frozen hidden-volume model) on f1 rows: all items and plates")
    fz = json.load(open(WT / "results/surfbias/fix/frozen.json"))
    th = np.array(fz["theta_h"])
    committed = json.load(open(WT / "results/surfbias/fix/dev_check.json"))
    res = {"theta_h": th.tolist(), "shell": fz["shell_model"]}
    for lab, sel in (("all", lambda r: True), ("plate", plate)):
        verdict = {}
        for rg in ("B", "P", "NP"):
            rows = [r for r in load("f1", rg) if sel(r)]
            v = H.v_after(rows, th, fz["H_model"], None)
            ev = H.evaluate(rows, v, boot)
            v0 = np.array([r["v_final_ml"] for r in rows])
            gt = np.array([r["gt_ml"] for r in rows])
            sc = [r["scene"] for r in rows]
            stock_ape = AG.boot_ci(H.ape(rows, v0), sc, np.median, boot)
            stock_signed = AG.boot_ci(100 * (v0 - gt) / gt, sc, np.median, boot)
            res[f"{lab}/{rg}"] = {"n": len(rows), "stock_ape": stock_ape, "fixed_ape": ev["ape"], "paired_change": ev["delta_ape"], "stock_signed": stock_signed, "fixed_signed": ev["signed"],
                                  "per_scan_stock": H_per_scan(rows, v0), "per_scan_fixed": H_per_scan(rows, v)}
            if lab == "all":
                res[f"{lab}/{rg}"]["committed_paired_change"] = committed[rg]["all"]["delta_ape"]
                res[f"{lab}/{rg}"]["committed_fixed_ape"] = committed[rg]["all"]["ape"]
            verdict[rg] = "better" if ev["delta_ape"][2] < 0 else "worse" if ev["delta_ape"][1] > 0 else "ns"
            say(f"{lab:5s} {rg:2s} n={len(rows)}: stock APE {ci(stock_ape)} -> fixed {ci(ev['ape'])}; paired change {ci(ev['delta_ape'])}; signed {ci(stock_signed)} -> {ci(ev['signed'])}; per-scan APE {H_per_scan(rows, v0):.1f} -> {H_per_scan(rows, v):.1f}"
                + (f" | committed paired {ci(committed[rg]['all']['delta_ape'])}" if lab == "all" else ""))
        better = sum(1 for x in verdict.values() if x == "better")
        worse = sum(1 for x in verdict.values() if x == "worse")
        res[f"{lab}/rule_0.4"] = {"per_rung": verdict, "is_FIX": bool(better >= 2 and worse == 0)}
        say(f"{lab}: 0.4 rule per rung {verdict} -> FIX = {better >= 2 and worse == 0}")
    RESULT["hb_fix"] = res


def H_per_scan(rows, v):
    grp: dict = {}
    for r, vv in zip(rows, v):
        a = grp.setdefault(r["scene"], [0.0, 0.0])
        a[0] += vv
        a[1] += r["gt_ml"]
    return float(np.median([100 * abs(a - b) / b for a, b in grp.values() if b > 0]))


def s7_joint(boot):
    """C14: the frozen joint `view` model and the global scale on f2 rows: all items and plates; stock under-prediction of the unseen volume; the 0.4 rule."""
    say("\n## S7 joint target: frozen `view` model, global `scale` (fit on ng2 train, 319 carve items); DEV f2 rows; all items and plates")
    jc = json.load(open(WT / "results/surfbias/joint/joint_cv.json"))
    tr = [x for rg in ("B", "P", "NP") for x in load("ng2", rg) if H.is_carve(x)]
    models = {m: J.Model(m).fit(tr) for m in ("scale", "view")}
    th = models["view"].dump()["theta"]
    res = {"n_train": len(tr), "theta_refit": th, "theta_frozen": jc["model"]["theta"], "theta_max_abs_diff": max(abs(th[k] - jc["model"]["theta"][k]) for k in th)}
    say(f"refit of `view` on ng2: theta {th} vs frozen {jc['model']['theta']} (max abs diff {res['theta_max_abs_diff']:.2e}); n_train {len(tr)}")
    for lab, sel in (("all", lambda r: True), ("plate", plate)):
        verdict: dict = {"scale": {}, "view": {}}
        for rg in ("B", "P", "NP"):
            rows = [r for r in load("f2", rg) if sel(r)]
            carve_idx = [i for i, r in enumerate(rows) if H.is_carve(r)]
            carve = [rows[i] for i in carve_idx]
            st = J.metrics(carve, np.array([J.hid_stock(r) for r in carve]))
            res[f"{lab}/{rg}/stock_T1"] = st
            say(f"{lab:5s} {rg:2s} T1 stock (n={st['n']} carve items): median |err| {st['median']:.1f}, p90 {st['p90']:.1f}, mean {st['mean']:.1f}, signed median {st['signed']:+.1f}, rho {st['spearman']:.2f}")
            for m in ("scale", "view"):
                X = np.zeros(len(rows))
                X[carve_idx] = models[m].predict(carve)
                v = J.v_with(rows, X)
                ev = H.evaluate(rows, v, boot)
                v0 = np.array([r["v_final_ml"] for r in rows])
                gt = np.array([r["gt_ml"] for r in rows])
                mt = J.metrics(carve, models[m].predict(carve))
                verdict[m][rg] = "better" if ev["delta_ape"][2] < 0 else "worse" if ev["delta_ape"][1] > 0 else "ns"
                res[f"{lab}/{rg}/{m}"] = {"n_items": len(rows), "n_carve": len(carve), "ape": ev["ape"], "paired_change": ev["delta_ape"], "signed": ev["signed"], "stock_ape_median": float(np.median(H.ape(rows, v0))),
                                          "stock_signed_median": float(np.median(100 * (v0 - gt) / gt)), "T1": mt, "per_scan": H_per_scan(rows, v)}
                say(f"{lab:5s} {rg:2s} {m:5s}: APE {np.median(H.ape(rows, v0)):.1f} -> {ev['ape'][0]:.1f} [{ev['ape'][1]:.1f}, {ev['ape'][2]:.1f}]; paired change {ci(ev['delta_ape'])}; signed {np.median(100 * (v0 - gt) / gt):.1f} -> {ev['signed'][0]:.1f};"
                    f" T1 median/p90/mean {mt['median']:.1f}/{mt['p90']:.1f}/{mt['mean']:.1f}, signed {mt['signed']:+.1f}")
        for m in ("scale", "view"):
            b = sum(1 for x in verdict[m].values() if x == "better")
            w = sum(1 for x in verdict[m].values() if x == "worse")
            res[f"{lab}/rule_0.4/{m}"] = {"per_rung": verdict[m], "is_FIX": bool(b >= 2 and w == 0)}
            say(f"{lab}: 0.4 rule {m}: {verdict[m]} -> FIX = {b >= 2 and w == 0}")
    RESULT["joint"] = res


def s8_jitter_plates(boot):
    """C10 / C11: jitter-arm tables restricted to plate items (monkey-patched loader around the study's own aggregation)."""
    say("\n## S8 jitter arms on the 29 tdsim DEV scenes: all items vs plate items only")
    orig = JA.load
    res = {}
    try:
        for lab, flt in (("all", lambda r: True), ("plate", plate)):
            def load_f(root, tag, rung, flt=flt):
                rows, info = orig(root, tag, rung)
                return [r for r in rows if flt(r)], info
            JA.load = load_f
            for sensor in ("v3b_nom", "lidar"):
                md, js = JA.sensor_report(JIT_ROOT, sensor, boot)
                if not js:
                    continue
                res[f"{lab}/{sensor}"] = {k: v for k, v in js.items()}
                first = next(iter(js.values()))
                say(f"\n### {lab} / {sensor}: n items = {first['n']}")
                for label, v in js.items():
                    if label == "paired":
                        continue
                    say(f"  {label[:44]:44s} n={v['n']:3d} signed {ci(v['signed'])} APE {ci(v['ape'])} margin {v['margin_mm']:.2f} carve/plane {v['carve_items']}/{v['plane_items']}")
                for label, v in js["paired"].items():
                    c = v["ci"]
                    say(f"  paired vs P: {label[:40]:40s} signed {ci(c['signed'])} APE {ci(c['ape'])} top {c['top'][0]:+.1f} side {c['side'][0]:+.1f} shell {c['shell'][0]:+.1f} hidden {ci(c['hidden'])} far {ci(c['far'])} "
                        f"gap closed {v['gap_closed'][0]:.2f} [{v['gap_closed'][1]:.2f}, {v['gap_closed'][2]:.2f}] margin {c['margin_mm'][0]:+.2f}")
    finally:
        JA.load = orig
    # item composition of the 93 tdsim items
    rows, _ = orig(JIT_ROOT, "v3b_nom", "P")
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    res["kinds_in_P_v3b_nom"] = kinds
    say("dish kinds among the tdsim DEV P rows:", kinds)
    RESULT["jitter_plates"] = res


def s9_audit_scan():
    """C15: scan every stored run JSON of the study for a learned correction (kw key, volume_pipeline_ml non-null, learned_applied) and count files / rows per tag."""
    say("\n## S9 audit scan of the stored run files (section 8 table)")
    res = {}
    for base, label in ((OUT_ROOT, "out"), (JIT_ROOT, "jit")):
        for tagdir in sorted(base.iterdir()):
            if not tagdir.is_dir() or tagdir.name == "work":
                continue
            nf = nr = nkw = nvp = nla = nerr = 0
            kwkeys = set()
            fields = {}
            for f in sorted(tagdir.glob("*/*/*.json")):
                if f.name.endswith(".caps.json"):
                    continue
                z = json.loads(f.read_text())
                if "error" in z:
                    nerr += 1
                    continue
                nf += 1
                nr += len(z.get("items", []))
                kw = z.get("kw") or {}
                kwkeys |= set(kw)
                if "learned_correction" in kw:
                    nkw += 1
                for it in (z.get("run") or {}).get("items_run", []):
                    if it.get("volume_pipeline_ml") is not None:
                        nvp += 1
                for r in z.get("items", []):
                    if r.get("learned_applied"):
                        nla += 1
                    sf = r.get("scored_volume_field", "absent")
                    fields[sf] = fields.get(sf, 0) + 1
            res[f"{label}/{tagdir.name}"] = {"files": nf, "rows": nr, "error_files": nerr, "files_with_learned_correction_kw": nkw, "kw_keys_seen": sorted(kwkeys), "run_items_with_volume_pipeline_ml": nvp,
                                             "rows_learned_applied": nla, "scored_volume_field": fields}
            say(f"{label}/{tagdir.name:14s} files {nf:4d} rows {nr:5d} error-files {nerr} | kw with learned_correction: {nkw} | run items with volume_pipeline_ml: {nvp} | rows learned_applied: {nla} | kw keys {sorted(kwkeys)} | scored_volume_field {fields}")
    RESULT["audit_scan"] = res


NUM = r"([+-]?\d+(?:\.\d+)?)"


def s10_doc_vs_files(boot):
    """Trace: every number of the section-2 table and of the section-3b table of the document against the committed budget.json / jitter.json; exact reproduction of the committed CIs from the rows
    (budget.json was produced with --boot 1000, strata with 250; jitter.json with 2000)."""
    import re
    say("\n## S10 document tables vs committed files; committed CIs reproduced from the rows")
    doc = (WT / "docs/SURFACE_BIAS.md").read_text().splitlines()
    committed = json.load(open(WT / "results/surfbias/dev/budget.json"))
    res = {}
    # (a) CIs of budget.json reproduced from the rows
    worst = {}
    for rg in ("B", "P", "NP"):
        rows = load("stock", rg)
        t = AG.table(rows, 1000)
        c = committed[rg]["all"]
        d = max(max(abs(a - b) for a, b in zip(t[k], c[k])) for k in ("signed_pct", "ape_pct"))
        d = max([d] + [max(abs(a - b) for a, b in zip(t[x]["pct"], c[x]["pct"])) for x in AG.ORDER])
        pl = [r for r in rows if plate(r)]
        tp = AG.table(pl, 250)
        cp = committed[rg]["strata"]["plate"]
        dp = max(max(abs(a - b) for a, b in zip(tp[k], cp[k])) for k in ("signed_pct", "ape_pct"))
        dp = max([dp] + [max(abs(a - b) for a, b in zip(tp[x]["pct"], cp[x]["pct"])) for x in AG.ORDER])
        worst[rg] = {"all_boot1000_max_abs_diff_point_and_CI": d, "plate_boot250_max_abs_diff_point_and_CI": dp}
        say(f"{rg}: committed budget.json reproduced from the rows: all items (1000 resamples) max |diff| {d:.2e}; plate stratum (250 resamples) max |diff| {dp:.2e}")
    res["ci_reproduction"] = worst
    # (b) section-2 table of the document
    keymap = [("signed error, median", lambda t: t["signed_pct"]), ("strict per-item APE", lambda t: t["ape_pct"]), ("top (visible", lambda t: t["top"]["pct"]),
              ("side (visible", lambda t: t["side"]["pct"]), ("bottom_vis", lambda t: t["bottom_vis"]["pct"]), ("hidden (unseen", lambda t: t["hidden"]["pct"]), ("far (survivors", lambda t: t["far"]["pct"]),
              ("shell (derived", lambda t: t["shell"]["pct"]), ("hidden_model (", lambda t: t["hidden_model"]["pct"]),
              ("groups: surface", lambda t: t["groups"]["surface (top+side+bottom_vis+shell)"]), ("groups: hidden", lambda t: t["groups"]["hidden (hidden+hidden_model)"]),
              ("groups: contamination", lambda t: t["groups"]["contamination (far+neighbour+deep)"]), ("support error", lambda t: t["support_err_mm"])]
    start = next(i for i, l in enumerate(doc) if l.startswith("| component | rung B"))
    ncmp, bad = 0, []
    for l in doc[start + 2:start + 20]:
        if not l.startswith("|"):
            break
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        label = cells[0]
        for rg, cell in zip(("B", "P", "NP"), cells[1:4]):
            t = committed[rg]["all"]
            if label.startswith("mean normal offset"):
                m = re.match(NUM + r" / " + NUM + r" / " + NUM, cell)
                got = [float(x) for x in m.groups()]
                ref = [t["offset_top_mm"][0], t["offset_side_mm"][0], t["offset_hidden_mm"][0]]
                for g, r_ in zip(got, ref):
                    ncmp += 1
                    if abs(g - r_) > 0.0051:
                        bad.append((label, rg, g, r_))
                continue
            fn = (lambda t: t["support"]["pct"]) if label == "support" else next((f for k, f in keymap if label.replace("`", "").startswith(k.replace("`", ""))), None)
            m = re.match(NUM + r"\s*\[" + NUM + r",\s*" + NUM + r"\]", cell)
            if fn is None or m is None:
                continue
            got = [float(x) for x in m.groups()]
            ref = fn(t)
            for g, r_ in zip(got, ref):
                ncmp += 1
                if abs(g - r_) > 0.0501:
                    bad.append((label, rg, g, round(r_, 3)))
    res["table2"] = {"numbers_compared": ncmp, "mismatches": bad}
    say(f"section-2 table: {ncmp} numbers compared with results/surfbias/dev/budget.json, {len(bad)} differ by more than the rounding: {bad}")
    # (c) section-3b table of the document vs jitter.json
    jj = json.load(open(WT / "results/surfbias/jitter/jitter.json"))
    lab = [("B (shipped poses)", "B"), ("P (GT poses)", "P"), ("PJ(a)", "PJ(a) 1.3 mm / 0.41 deg"), ("PJ(b)", "PJ(b) 1.9 mm / 0.64 deg"), ("PJ(c)", "PJ(c) 1.9 mm / 0.32 deg"),
           ("PS(full)", "PS(full) smooth 1.9 mm / 0.64 deg (post hoc)"), ("PS(part)", "PS(part) smooth 1.06 mm / 0.43 deg (post hoc)"), ("PSJ", "PSJ smooth 1.06 / 0.43 + jitter 1.54 mm / 0.47 deg (post hoc)"),
           ("**PA: shipped", "PA shipped residual aligned to GT (post hoc)"), ("PA + margin pinned", "PA + margin pinned to P (post hoc)"), ("PA + margin and sigma", "PA + margin and sigma pinned to P (post hoc)")]
    start = next(i for i, l in enumerate(doc) if l.startswith("| arm | v3b_nom signed"))
    n2, bad2 = 0, []
    for l in doc[start + 2:start + 16]:
        if not l.startswith("|"):
            break
        cells = [c.strip().replace("**", "") for c in l.strip().strip("|").split("|")]
        key = next((v for k, v in lab if l.replace("**", "").startswith("| " + k.replace("**", ""))), None)
        if key is None:
            continue
        for sensor, off in (("v3b_nom", 1), ("lidar", 5)):
            j = jj[sensor]
            if key not in j or off + 2 >= len(cells):
                continue
            m = re.match(NUM + r"\s*\[" + NUM + r",\s*" + NUM + r"\]", cells[off])
            if m:
                for g, r_ in zip([float(x) for x in m.groups()], j[key]["signed"]):
                    n2 += 1
                    if abs(g - r_) > 0.0501:
                        bad2.append((key, sensor, "signed", g, round(r_, 3)))
            if key in j.get("paired", {}):
                m = re.match(NUM + r"\s*\[" + NUM + r",\s*" + NUM + r"\]", cells[off + 1])
                if m:
                    for g, r_ in zip([float(x) for x in m.groups()], j["paired"][key]["ci"]["signed"]):
                        n2 += 1
                        if abs(g - r_) > 0.0501:
                            bad2.append((key, sensor, "paired signed", g, round(r_, 3)))
                m = re.match(NUM + r"\s*\[" + NUM + r",\s*" + NUM + r"\]", cells[off + 2])
                if m:
                    for g, r_ in zip([float(x) for x in m.groups()], j["paired"][key]["gap_closed"]):
                        n2 += 1
                        if abs(g - r_) > 0.0051:
                            bad2.append((key, sensor, "gap closed", g, round(r_, 3)))
    res["table3b"] = {"numbers_compared": n2, "mismatches": bad2}
    say(f"section-3b table: {n2} numbers compared with results/surfbias/jitter/jitter.json, {len(bad2)} differ by more than the rounding: {bad2}")
    # (d) section-3 paired table vs committed paired JSON (point estimates)
    rows_cmp = {}
    for (a, b, f_, key) in (("B", "P", "dev", "B->P"), ("P", "NP", "dev", "P->NP"), ("P", "PJ", "dev_PJ", "P->PJ"), ("NP", "NPJ", "dev_NPJ", "NP->NPJ")):
        cj = json.load(open(WT / f"results/surfbias/{f_}/budget.json"))[key]
        p = AG.paired(load("stock", a), load("stock", b), 200)
        rows_cmp[key] = {"max_abs_point_diff_groups_and_total": max([abs(p["groups"][g][0] - cj["groups"][g][0]) for g in AG.GROUPS] + [abs(p["total_ml"]["pct"][0] - cj["total_ml"]["pct"][0])]),
                         "committed_groups": {g: cj["groups"][g] for g in AG.GROUPS}, "committed_total_pct": cj["total_ml"]["pct"]}
        say(f"{key}: paired groups / total point estimates vs committed {f_}/budget.json: max |diff| {rows_cmp[key]['max_abs_point_diff_groups_and_total']:.2e}")
    res["paired_vs_committed"] = rows_cmp
    # (e) the exactness claim: components sum to the item's signed error
    mx, mx2, n = 0.0, 0.0, 0
    for tag, rg in (("stock", "B"), ("stock", "P"), ("stock", "NP"), ("stock", "PJ"), ("stock", "NPJ")):
        for r in load(tag, rg):
            n += 1
            s = sum((r.get(c) or 0.0) for c in AG.ORDER)
            mx = max(mx, abs(s - r["total_ml"]))
            mx2 = max(mx2, abs(r.get("check_sum") or 0.0))
    res["check_sum"] = {"rows": n, "max_abs_sum_components_minus_total_ml": mx, "max_abs_check_sum_field": mx2}
    say(f"exactness: {n} stock rows (B, P, NP, PJ, NPJ): max |sum of the components - total_ml| = {mx:.2e} mL; max |check_sum| field = {mx2:.2e}")
    RESULT["doc_vs_files"] = res


def s11_variance_and_support(boot):
    """C04 / C07 and the support tail: variance shares (Cov(component, total) / Var(total)), the cancellation index with a scene-clustered CI, the support component by dish, all items and plates."""
    say("\n## S11 variance shares, cancellation index with CI, support tail")
    res = {}
    for rg in ("B", "P", "NP"):
        rows = load("stock", rg)
        for lab, sub in (("all", rows), ("plate", [r for r in rows if plate(r)])):
            comps = np.array([[100 * (r.get(c) or 0.0) / r["gt_ml"] for c in AG.ORDER] for r in sub])
            T = comps.sum(1)
            cov = np.array([np.mean((comps[:, k] - comps[:, k].mean()) * (T - T.mean())) for k in range(comps.shape[1])])
            share = dict(zip(AG.ORDER, (cov / T.var()).tolist()))
            sc = np.array([r["scene"] for r in sub])
            us = np.unique(sc)
            idx = [np.nonzero(sc == s)[0] for s in us]
            rng = np.random.default_rng(0)
            est = []
            for _ in range(boot):
                pick = np.concatenate([idx[i] for i in rng.integers(0, len(us), len(us))])
                cc = comps[pick]
                est.append(cc.sum(1).var() / max(cc.var(0).sum(), 1e-12))
            ratio = AG.cancellation(sub)["ratio"]
            res[f"{rg}/{lab}"] = {"n": len(sub), "ratio": ratio, "ratio_ci": [float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))], "share": share,
                                  "share_hidden_group": share["hidden"] + share["hidden_model"]}
            top = sorted(share, key=lambda k: -share[k])[:5]
            say(f"{rg} {lab:5s} n={len(sub):3d}: var ratio {ratio:.2f} [{np.percentile(est, 2.5):.2f}, {np.percentile(est, 97.5):.2f}]; share of Var(total): " + ", ".join(f"{k} {share[k]:.2f}" for k in top)
                + f" | hidden {share['hidden']:.2f}, hidden_model {share['hidden_model']:.2f}, hidden group {share['hidden'] + share['hidden_model']:.2f}, far {share['far']:.2f}, surface (top+side+bottom_vis+shell) "
                + f"{share['top'] + share['side'] + share['bottom_vis'] + share['shell']:.2f}, support {share['support']:.2f}")
        # support tail by dish
        for dish in ("plate", "bowl"):
            sub = [r for r in rows if r.get("kind") == dish]
            sup = np.array([100 * (r.get("support") or 0.0) / r["gt_ml"] for r in sub])
            res[f"{rg}/support_{dish}"] = {"n": len(sub), "median": float(np.median(sup)), "mean": float(sup.mean()), "p90": float(np.percentile(sup, 90)), "max": float(sup.max())}
            say(f"{rg} support component {dish:5s} n={len(sub)}: median {np.median(sup):.2f} %, mean {sup.mean():.2f} %, p90 {np.percentile(sup, 90):.2f} %, max {sup.max():.1f} %")
    rows = load("stock", "NP")
    big = sorted(rows, key=lambda r: -abs(r.get("support") or 0.0))[:4]
    res["largest_support_items_NP"] = [{"scene": r["scene"], "id": r["id"], "kind": r.get("kind"), "support_ml": r.get("support"), "support_pct": 100 * (r.get("support") or 0) / r["gt_ml"]} for r in big]
    say("largest |support| items at NP:", [(r["scene"], r["id"], r.get("kind"), round(r.get("support") or 0.0, 1)) for r in big])
    s5 = [r for r in rows if r["scene"] == "s902005"]
    say("scene s902005 at NP:", [(r["id"], r.get("kind"), round(r.get("support") or 0.0, 1), round(r.get("support_err_mm") or 0.0, 1)) for r in s5])
    res["s902005_NP"] = [(r["id"], r.get("kind"), r.get("support"), r.get("support_err_mm")) for r in s5]
    rowsB = load("stock", "B")
    s5b = [r for r in rowsB if r["scene"] == "s902005"]
    res["s902005_B"] = [(r["id"], r.get("kind"), r.get("path"), r.get("support"), r.get("support_err_mm"), r["gt_ml"]) for r in s5b]
    say("scene s902005 at B (id, kind, path, support mL, support_err mm, gt mL):", [(r["id"], r.get("kind"), r.get("path"), round(r.get("support") or 0.0, 1), round(r.get("support_err_mm") or 0.0, 1), round(r["gt_ml"], 1)) for r in s5b])
    for rg in ("PJ", "NPJ"):
        rr = load("stock", rg)
        sup = np.array([100 * (r.get("support") or 0.0) / r["gt_ml"] for r in rr])
        res[f"support_mean_{rg}"] = float(sup.mean())
        say(f"support component mean at {rg}: {sup.mean():.2f} % (all items)")
    for rg in ("B", "P", "NP"):
        rr = [r for r in load("stock", rg) if plate(r)]
        sup = np.array([100 * (r.get("support") or 0.0) / r["gt_ml"] for r in rr])
        big = sorted(rr, key=lambda r: -abs(r.get("support") or 0.0))[:3]
        res[f"plate_largest_support_{rg}"] = [(r["scene"], r["id"], r.get("support"), 100 * (r.get("support") or 0.0) / r["gt_ml"]) for r in big]
        say(f"plates {rg}: support mean {sup.mean():.2f} %; largest |support|:", [(r["scene"], r["id"], round(r.get("support") or 0.0, 1)) for r in big])
    RESULT["variance_support"] = res


def s12_pin_diff(boot):
    """C11: is the margin / sigma pin resolved from the unpinned PA arm?  Paired signed difference (PA - pinned) with a scene-clustered CI; plates and all items; plate scene count."""
    say("\n## S12 pinned-PA minus PA, signed (v3b_nom), all items and plates")
    res = {}
    rowsd = {}
    for tag in ("v3b_nom_pa", "v3b_nom_pa_pinM", "v3b_nom_pa_pinMS"):
        r, _ = JA.load(JIT_ROOT, tag, "PA")
        rowsd[tag] = {(x["scene"], x["id"]): x for x in r}
    base, _ = JA.load(JIT_ROOT, "v3b_nom", "P")
    scenes_pl = sorted({x["scene"] for x in base if plate(x)})
    res["plate_scenes_in_tdsim_DEV"] = len(scenes_pl)
    res["plate_items"] = sum(1 for x in base if plate(x))
    say(f"tdsim DEV: {len(scenes_pl)} scenes hold plate items ({res['plate_items']} items); all {len({x['scene'] for x in base})} scenes, {len(base)} items")
    for lab, flt in (("all", lambda x: True), ("plate", plate)):
        keys = sorted(k for k, x in rowsd["v3b_nom_pa"].items() if flt(x) and k in rowsd["v3b_nom_pa_pinM"] and k in rowsd["v3b_nom_pa_pinMS"])
        sc = [k[0] for k in keys]
        for tag in ("v3b_nom_pa_pinM", "v3b_nom_pa_pinMS"):
            d = np.array([100 * (rowsd["v3b_nom_pa"][k]["total_ml"] - rowsd[tag][k]["total_ml"]) / rowsd["v3b_nom_pa"][k]["gt_ml"] for k in keys])
            res[f"{lab}/PA_minus_{tag}"] = {"n": len(keys), "signed_diff": AG.boot_ci(d, sc, np.median, boot)}
            say(f"{lab:5s} n={len(keys)}: PA - {tag}: signed difference {ci(res[f'{lab}/PA_minus_{tag}']['signed_diff'])} points of V_true")
    RESULT["pin_diff"] = res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    RES.mkdir(parents=True, exist_ok=True)
    steps = [("s1", s1_headline), ("s2", s2_surface_offsets), ("s3", s3_hidden_is_the_error), ("s4", s4_path_split), ("s5", s5_rung_gaps_and_jitter), ("s6", s6_hb_fix), ("s7", s7_joint),
             ("s8", s8_jitter_plates), ("s10", s10_doc_vs_files), ("s11", s11_variance_and_support), ("s12", s12_pin_diff)]
    for nm, fn in steps:
        if a.only and nm not in a.only.split(","):
            continue
        fn(a.boot)
    if not a.only or "s9" in a.only.split(","):
        s9_audit_scan()
    suffix = f"_{a.only.replace(',', '_')}" if a.only else ""
    (RES / f"recompute{suffix}.json").write_text(json.dumps(RESULT, indent=1, default=float))
    (RES / f"summary{suffix}.txt").write_text("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
