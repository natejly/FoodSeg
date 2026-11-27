"""Stack tables (numpy only, runs locally on pulled rows).

    python -m eval.synthstack_report ROWS_DIR OUT.md
ROWS_DIR holds {drift,refine}_{v3,v4}.json from eval.synthstack_collect.  Items = results/error_budget/synth/items.csv (v3 val+test 142, v4 175), GT flags from
the same file (source: nv3d = rigid, procedural_piece = soft/pile, procedural_topping = sauce/topping, procedural_leaves = leaf), envelope GT from gt_items.csv.
Rungs (declared in synth_stack/DECLARED.txt BEFORE looking at any combined result): R0 shipped, R1 +pose refine, R2 +derived shell model, R3 +amodal fill
(class gate), R4 +sauce thin layer, R5 = R4 estimates scored with leafy items against the generator envelope (reporting only).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "results/error_budget"
T_CM = 8.189281643514171 / 10.0      # sauce layer thickness (cm), median over the 40 v3-TRAIN topping-kind items (synth_hidden/sauce_layer.json)
SKIP = ("leaf", "topping")           # foodscan.amodal_fill.SKIP_KINDS
N_BOOT = 10000


def load(rows_dir):
    I = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(W / "synth/items.csv"))}
    G = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(W / "synth/gt_items.csv"))}
    S = {}
    for c in ("drift", "refine"):
        for ds in ("v3", "v4"):
            f = Path(rows_dir) / f"{c}_{ds}.json"
            S[c, ds] = {(r["scene"], r["id"]): r for r in json.load(open(f))["rows"]}
    keep, miss = [], []
    for k, it in I.items():
        a, b = S["drift", it["ds"]].get(k), S["refine", it["ds"]].get(k)
        if a is None or b is None or not all(x and np.isfinite(x) and x > 0 for x in (a["ship_auto_ml"], b["ship_auto_ml"])):
            miss.append(k)
            continue
        keep.append((k, it, a, b, G[k]))
    return keep, miss


def build(keep):
    f = lambda g: np.array([g(x) for x in keep], float)                                                  # noqa: E731
    d = {"scene": np.array([k[0] for k, *_ in keep]), "ds": np.array([it["ds"] for _, it, *_ in keep]),
         "gt": f(lambda x: float(x[1]["gt"])), "env": f(lambda x: float(x[4]["volume_envelope_ml"])),
         "src": np.array([it["source"] for _, it, *_ in keep]), "bowl": np.array([it["container"] == "bowl" for _, it, *_ in keep]),
         "stk": np.array([it["stacked"] == "True" for _, it, *_ in keep]), "hid": f(lambda x: float(x[1]["thick_hid_frac"])),
         "unb": f(lambda x: float(x[1]["under_nbr_frac"])), "th": f(lambda x: float(x[1]["thick_mm"])), "default_csv": f(lambda x: float(x[1]["default"])),
         "kind": np.array([a["kind"] for _, _, a, _, _ in keep]),
         "GN": f(lambda x: float(x[1]["GNF_sh0"])), "ALL": f(lambda x: float(x[1]["SOGNF_stacked"]))}
    kind = d["kind"]
    gate = np.where(np.isin(kind, SKIP), 0.0, 1.0)
    for c, j in (("d", 2), ("r", 3)):
        d[c + "_auto"] = f(lambda x: x[j]["ship_auto_ml"])
        d[c + "_model"] = f(lambda x: x[j]["ship_model_ml"] if x[j]["ship_model_ml"] is not None else x[j]["ship_auto_ml"])
        d[c + "_add"] = f(lambda x: x[j]["amodal_add_ml"]) * gate
        d[c + "_layer"] = f(lambda x: np.nan if x[j]["a_obs_cm2"] is None else x[j]["a_obs_cm2"] * T_CM)
    lay = (kind == "topping")
    sauce = lambda base, c: np.where(lay & np.isfinite(d[c + "_layer"]), d[c + "_layer"], base)         # noqa: E731
    d["R0"], d["R1"], d["R2"] = d["d_auto"], d["r_auto"], d["r_model"]
    d["R3"] = d["R2"] + d["r_add"]
    d["R4"] = sauce(d["R3"], "r")
    # single components on the shipped base, and leave-one-out from the full stack (diagnostics, not part of the declared chain)
    d["X_refine"], d["X_model"], d["X_add"] = d["R1"], d["d_model"], d["R0"] + d["d_add"]
    d["X_sauce"] = sauce(d["R0"], "d")
    d["X_noRefine"] = sauce(d["d_model"] + d["d_add"], "d")
    d["X_noModel"] = sauce(d["r_auto"] + d["r_add"], "r")
    d["X_noAdd"] = sauce(d["R2"], "r")
    d["X_noSauce"] = d["R3"]
    d["O_GNadd"] = d["GN"] + d["d_add"]                       # GT poses + clean depth + learned add (class gate)
    d["O_GNaddsauce"] = sauce(d["GN"] + d["d_add"], "d")      # same + sauce thin layer
    d["gt_alt"] = np.where(d["src"] == "procedural_leaves", d["env"], d["gt"])
    return d


def ape(e, g):
    return np.abs(e / g - 1) * 100


def boot(sc, a, b, n=N_BOOT, seed=0):
    """paired scene-cluster bootstrap CI of median APE(a) - median APE(b), pp."""
    us = np.unique(sc)
    idx = {s: np.where(sc == s)[0] for s in us}
    rng = np.random.default_rng(seed)
    dd = []
    for _ in range(n):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))])
        dd.append(np.median(a[i]) - np.median(b[i]))
    return float(np.median(a) - np.median(b)), np.percentile(dd, [2.5, 97.5])


def row(e, g, m):
    a = ape(e[m], g[m])
    return (f"{m.sum()} | {np.median(a):.1f} | {np.median((e[m] / g[m] - 1) * 100):+.1f} | {np.mean(a):.1f} | {np.percentile(a, 90):.1f} | "
            f"{100 * np.mean(a < 5):.0f} / {100 * np.mean(a < 10):.0f} / {100 * np.mean(a < 20):.0f}")


def delta(d, e, ref, g, m):
    dl, ci = boot(d["scene"][m], ape(e[m], g[m]), ape(ref[m], g[m]))
    a0, a1 = ape(ref[m], g[m]), ape(e[m], g[m])
    return f"{dl:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | {int((a1 > a0 + 0.5).sum())} / {int((a1 < a0 - 0.5).sum())}"


RUNGS = [("R0 shipped (drifted poses, 0.7 mm shell)", "R0"), ("R1 + pose refinement", "R1"), ("R2 + derived shell model", "R2"),
         ("R3 + amodal fill (class gate)", "R3"), ("R4 + sauce thin layer", "R4")]


def main():
    rows_dir, out = sys.argv[1:3]
    keep, miss = load(rows_dir)
    d = build(keep)
    L = [f"# Stack tables (generated by pipeline/eval/synthstack_report.py): n kept = {len(keep)}, dropped (missing in any run) = {len(miss)}", ""]
    L.append(f"Sanity: max |R0 - items.csv default| = {np.nanmax(np.abs(d['R0'] - d['default_csv'])):.3f} mL, items differing by > 0.5 mL: {int((np.abs(d['R0'] - d['default_csv']) > 0.5).sum())}")
    sets = [("v4 (50 fresh scenes)", d["ds"] == "v4"), ("v3 val+test (in-sample for the amodal gate and sauce t)", d["ds"] == "v3"), ("pooled", np.ones(len(d["gt"]), bool))]
    for sn, m in sets:
        L += ["", f"## Rungs, {sn}: solid GT (shipped definition)", "",
              "| rung | n | median APE | median signed | mean APE | p90 | < 5 / 10 / 20 % | d vs R0 [95 % CI] | worse / better | d vs previous [95 % CI] | worse / better |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        prev = None
        for rn, k in RUNGS:
            e = d[k]
            c0 = " |  " if k == "R0" else " | " + delta(d, e, d["R0"], d["gt"], m)
            c1 = " |  " if prev is None else " | " + delta(d, e, d[prev], d["gt"], m)
            L.append(f"| {rn} | {row(e, d['gt'], m)}{c0}{c1} |")
            prev = k
        L.append(f"| R5 (reporting): R4 vs envelope GT for leafy; delta vs R0 also vs envelope GT | {row(d['R4'], d['gt_alt'], m)} | " + delta(d, d["R4"], d["R0"], d["gt_alt"], m) + " |  |  |")
        L.append(f"| R0 vs envelope GT for leafy (reference) | {row(d['R0'], d['gt_alt'], m)} |  |  |  |  |")
        nl = m & (d["src"] != "procedural_leaves")
        L.append(f"| R4, leafy dropped (delta vs R0 leafy dropped) | {row(d['R4'], d['gt'], nl)} | " + delta(d, d["R4"], d["R0"], d["gt"], nl) + " |  |  |")
        L.append(f"| R0, leafy dropped | {row(d['R0'], d['gt'], nl)} |  |  |  |  |")
    L += ["", "## Components alone and leave-one-out (diagnostics; v4 | v3 | pooled; median APE solid GT, [delta vs R0 or vs full stack R4])", "",
          "| variant | v4 | v3 | pooled |", "|---|---|---|---|"]
    for nm, k, ref in (("shipped R0", "R0", None), ("pose refine alone", "X_refine", "R0"), ("shell model alone", "X_model", "R0"), ("amodal add alone", "X_add", "R0"),
                       ("sauce layer alone", "X_sauce", "R0"), ("full stack R4", "R4", None), ("R4 without refinement", "X_noRefine", "R4"), ("R4 without shell model", "X_noModel", "R4"),
                       ("R4 without amodal add", "X_noAdd", "R4"), ("R4 without sauce layer", "X_noSauce", "R4")):
        cells = []
        for _, m in sets:
            a = ape(d[k][m], d["gt"][m])
            s = f"{np.median(a):.1f}"
            if ref:
                dl, ci = boot(d["scene"][m], a, ape(d[ref][m], d["gt"][m]))
                s += f" ({dl:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}])"
            cells.append(s)
        L.append(f"| {nm} | " + " | ".join(cells) + " |")
    # subsets at the final rung
    leaf, top = d["src"] == "procedural_leaves", d["src"] == "procedural_topping"
    causes = [("leafy greens", leaf), ("draped (>= 50 % of column is a neighbour)", ~leaf & (d["unb"] >= 0.5)),
              ("buried (>= 25 % of solid hidden)", ~leaf & (d["unb"] < 0.5) & (d["hid"] >= 0.25)),
              ("thin (< 5 mm)", ~leaf & (d["unb"] < 0.5) & (d["hid"] < 0.25) & (d["th"] < 5)),
              ("rest (thick, mostly visible)", ~leaf & (d["unb"] < 0.5) & (d["hid"] < 0.25) & (d["th"] >= 5))]
    terc = np.percentile(d["gt"], [100 / 3, 200 / 3])
    subs = [("all", np.ones(len(leaf), bool)), ("isolated", ~d["stk"]), ("stacked (>= 10 % footprint under a neighbour)", d["stk"]),
            ("rigid (nv3d meshes)", d["src"] == "nv3d"), ("soft / pile (procedural_piece)", d["src"] == "procedural_piece"), ("leaf (procedural_leaves)", leaf),
            ("topping / sauce (procedural_topping)", top), ("in a bowl", d["bowl"]), ("on a plate", ~d["bowl"]),
            (f"size small (GT <= {terc[0]:.1f} mL)", d["gt"] <= terc[0]), (f"size mid (<= {terc[1]:.1f} mL)", (d["gt"] > terc[0]) & (d["gt"] <= terc[1])),
            ("size large", d["gt"] > terc[1]), ("non-leaf", ~leaf)] + [("cause: " + n, mm) for n, mm in causes]
    for sn, m0 in sets:
        L += ["", f"## Subsets at the final rung R4 (and R0 for reference), {sn}", "",
              "| subset | n | R0 median APE | R4 median APE (solid GT) | R4 signed | R4 mean | R4 p90 | R4 < 5 / 10 / 20 % | R4 median APE (leafy vs envelope GT) | under 5 % ? | under 10 % ? |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for nm, m1 in subs:
            m = m0 & m1
            if m.sum() < 3:
                continue
            a4, aa, a0 = ape(d["R4"][m], d["gt"][m]), ape(d["R4"][m], d["gt_alt"][m]), ape(d["R0"][m], d["gt"][m])
            L.append(f"| {nm} | {m.sum()} | {np.median(a0):.1f} | {np.median(a4):.1f} | {np.median((d['R4'][m] / d['gt'][m] - 1) * 100):+.1f} | {np.mean(a4):.1f} | {np.percentile(a4, 90):.1f} | "
                     f"{100 * np.mean(a4 < 5):.0f} / {100 * np.mean(a4 < 10):.0f} / {100 * np.mean(a4 < 20):.0f} | {np.median(aa):.1f} | {'yes' if np.median(a4) < 5 else 'no'} | {'yes' if np.median(a4) < 10 else 'no'} |")
    # per-cause table at the final rung, with the oracle rows of SYNTH_HIDDEN s.2
    for sn, m0 in sets:
        L += ["", f"## Residual by cause at the final rung (as SYNTH_HIDDEN s.2, exclusive first-match groups), {sn}", "",
              "| cause | n | R0 med APE | R4 med APE / signed | GT poses + clean depth | GT poses + clean + add + sauce layer | ALL oracles (GT hidden restored) |", "|---|---|---|---|---|---|---|"]
        for nm, mm in causes:
            m = m0 & mm
            if not m.any():
                continue
            md = lambda e: np.median(ape(e[m], d["gt"][m]))                                                  # noqa: E731
            L.append(f"| {nm} | {m.sum()} | {md(d['R0']):.1f} | {md(d['R4']):.1f} / {np.median((d['R4'][m] / d['gt'][m] - 1) * 100):+.1f} | {md(d['GN']):.1f} | {md(d['O_GNaddsauce']):.1f} | {md(d['ALL']):.1f} |")
        m = m0
        L.append(f"| ALL items | {m.sum()} | {np.median(ape(d['R0'][m], d['gt'][m])):.1f} | {np.median(ape(d['R4'][m], d['gt'][m])):.1f} / {np.median((d['R4'][m] / d['gt'][m] - 1) * 100):+.1f} | "
                 f"{np.median(ape(d['GN'][m], d['gt'][m])):.1f} | {np.median(ape(d['O_GNaddsauce'][m], d['gt'][m])):.1f} | {np.median(ape(d['ALL'][m], d['gt'][m])):.1f} |")
    # headroom: R4 with one group made perfect (APE 0), median over all items
    L += ["", "## Headroom: median APE of R4 if one group were estimated perfectly (estimate := GT), all items kept, solid GT", "", "| group made perfect | n in group | v4 | v3 | pooled |", "|---|---|---|---|---|"]
    groups = [("none (R4)", np.zeros(len(leaf), bool))] + [(n, mm) for n, mm in causes[:4]] + [("all topping/sauce (GT source)", top)]
    for gn, gm in groups:
        cells = []
        for _, m in sets:
            e = np.where(gm, d["gt"], d["R4"])
            cells.append(f"{np.median(ape(e[m], d['gt'][m])):.1f}")
        L.append(f"| {gn} | {int(gm.sum())} | " + " | ".join(cells) + " |")
    pe = {}
    for ds_ in ("v3", "v4"):
        for c in ("drift", "refine"):
            for sc, v in json.load(open(Path(rows_dir) / f"{c}_{ds_}.json"))["pose_err"].items():
                for kk in ("D", "PR"):
                    if kk in v and not (kk == "D" and c == "refine"):
                        pe.setdefault((ds_, kk), []).append((np.median(v[kk]["al_t_mm"]), np.median(v[kk]["al_r_deg"])))
    L += ["", "## Pose error vs GT after rigid alignment (median over scenes of the per-scene median over frames): translation mm / rotation deg. Groups of more than half of the items are not shown in the headroom table (median of a perfect majority is 0)", ""]
    for (ds_, kk), v in sorted(pe.items()):
        v = np.array(v)
        L.append(f"- {ds_} {'exported (drifted) poses' if kk == 'D' else 'after pose_refine'}: {np.median(v[:, 0]):.2f} mm / {np.median(v[:, 1]):.2f} deg ({len(v)} scenes)")
    Path(out).write_text("\n".join(L) + "\n")
    np.savez(Path(out).with_suffix(".npz"), **{k: v for k, v in d.items()})
    print("\n".join(L))


if __name__ == "__main__":
    main()
