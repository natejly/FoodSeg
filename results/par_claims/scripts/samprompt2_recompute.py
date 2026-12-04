"""PAR/claims audit of samprompt2 (docs/SAM_PROMPTING.md): recompute from row-level files, plate-only split, doc-vs-file checks.

Run:  /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/samprompt2_recompute.py --sp2 DIR/results/sp2 --repo . --out results/par_claims/samprompt2_recompute

Inputs (all committed):
  --sp2   results/sp2 as committed on branch worktree-state-of-work-and-fixes, commit 71dfb72e (not on branch par-tracks).  Re-create with
          `git archive -o X.tar 71dfb72e results/sp2` then `tar -xf X.tar -C DIR` (DIR must be a new empty directory).
  --repo  work tree root: results/lowring/aside_all_dishes/items.csv (DEV scene -> dish kind), results/corrfit/test_scenes.csv (TEST scene -> dish),
          docs/LOW_RING.md (the 21 DEV plate scenes), scripts/bouchet/segbench/plan.json (dish of s902000..s902044).
Outputs (in --out): recompute.json (every number below), plate_only.md, checks.md.

What it does
  1. dish map for the 40 DEV and 29 TEST scenes (three sources must agree).
  2. reproduces the all-scene numbers of results/sp2/{dev,test}/report.md from the per-scene rows (names.json, m2d.json) with the same bootstrap code as
     eval.sp2_names / eval.sp2_metrics2d (scene-clustered, seed 0, B = 5000 for deltas, 2000 for the 2D summaries).
  3. the same metrics for plates only and bowls only (scene subsets), paired against P0 / P0T.
  4. 3D: the committed segbench summaries hold kind=plate / kind=bowl groups (point estimate + own CI, no per-scene rows): read, not recomputed.
  5. checks of the document's table cells, of the adoption rule (literal reading), of the P7 sweep and of P3 round 1 vs 2.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

BOOT = 5000
BOOT_DOC = 2000          # the document's CIs reproduce at B = 2000, seed 0 (report.md at B = 5000)


# ----------------------------------------------------------------------------- bootstrap code (same procedure as eval.sp2_names / eval.sp2_metrics2d)
def nm_stat(U: dict, scenes, B: int, fn, seed: int = 0):
    arr = [np.array(U[s]) for s in scenes if s in U]
    allv = np.concatenate(arr) if arr else np.zeros(0)
    if not len(allv):
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        x = np.concatenate([arr[i] for i in rng.integers(0, len(arr), len(arr))])
        if len(x):
            d.append(fn(x))
    return float(fn(allv)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), len(allv)


def nm_pstat(A: dict, Bd: dict, scenes, B: int, fn, seed: int = 0):
    sc = [s for s in scenes if s in A and s in Bd and len(A[s]) == len(Bd[s])]
    a_, b_ = [np.array(A[s]) for s in sc], [np.array(Bd[s]) for s in sc]
    if not sc:
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        xa, xb = np.concatenate([a_[i] for i in ix]), np.concatenate([b_[i] for i in ix])
        if len(xa):
            d.append(fn(xb) - fn(xa))
    return float(fn(np.concatenate(b_)) - fn(np.concatenate(a_))), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), sum(len(x) for x in a_)


RATIOS = {
    "merged_item_share": ("merged", "items"), "clean_share": ("clean", "items"), "mean_best_iou": ("iou_sum", "items"),
    "name_wrong_area_share": ("n_wrong", ("n_right", "n_wrong")),
    "top1_wrong_major_share": ("top1_wrong", "top1"), "top1_right_major_share": ("top1_right", "top1"),
    "fp_per_item": ("masks_fp", "items"),
}


def ratio(sc: dict, scenes, num: str, den) -> float:
    dens = (den,) if isinstance(den, str) else den
    n = sum(sc[s].get(num, 0.0) for s in scenes)
    d = sum(sc[s].get(k, 0.0) for s in scenes for k in dens)
    return n / d if d else float("nan")


def m2d_summary(sc: dict, scenes, boot: int = 2000, seed: int = 0) -> dict:
    scenes = sorted(scenes)
    rng = np.random.default_rng(seed)
    draws = [list(rng.choice(scenes, len(scenes))) for _ in range(boot)]
    out = {"n_scenes": len(scenes), "n_items": sum(sc[s]["items"] for s in scenes)}
    for k, (a, b) in RATIOS.items():
        v = ratio(sc, scenes, a, b)
        bs = [ratio(sc, d, a, b) for d in draws]
        out[k] = [v, float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    return out


def m2d_paired(a: dict, b: dict, scenes, keys, boot: int = 5000, seed: int = 0) -> dict:
    scenes = sorted(set(scenes) & set(a) & set(b))
    rng = np.random.default_rng(seed)
    draws = [list(rng.choice(scenes, len(scenes))) for _ in range(boot)]
    out = {}
    for k in keys:
        n, d = RATIOS[k]
        v = ratio(b, scenes, n, d) - ratio(a, scenes, n, d)
        bs = [ratio(b, x, n, d) - ratio(a, x, n, d) for x in draws]
        out[k] = [v, float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    return out


# ----------------------------------------------------------------------------- loading
def jl(p: Path):
    return json.loads(p.read_text())


def load_dish_maps(repo: Path, dev_ids, test_ids):
    kind = {}
    for r in csv.DictReader((repo / "results/lowring/aside_all_dishes/items.csv").open()):
        kind.setdefault(r["scene"], set()).add(r["kind"])
    assert all(len(v) == 1 for v in kind.values())
    dev = {s: next(iter(kind[s])) for s in dev_ids}
    cf = {r["scene"]: r["dish"] for r in csv.DictReader((repo / "results/corrfit/test_scenes.csv").open())}
    test = {s: cf[s] for s in test_ids}
    plan = jl(repo / "scripts/bouchet/segbench/plan.json")["scenes"]
    doc = (repo / "docs/LOW_RING.md").read_text()
    m = re.search(r"the 21 plate scenes of the DEV-40 list \(([^)]*)\)", doc)
    txt = m.group(1)
    # the doc writes "s901000/002/004/006/008/010 + s902000/004/008/..." (prefix + 3-digit tokens): expand
    pilot = ["s901" + x for x in re.search(r"s901(\d{3}(?:/\d{3})*)", txt).group(1).split("/")]
    segb = ["s902" + x for x in re.search(r"s902(\d{3}(?:/\d{3})*)", txt).group(1).split("/")]
    doc_plates = sorted(pilot + segb)
    chk = {
        "dev_counts": {k: sum(1 for v in dev.values() if v == k) for k in ("plate", "bowl")},
        "test_counts": {k: sum(1 for v in test.values() if v == k) for k in ("plate", "bowl")},
        "dev_matches_LOW_RING_list": doc_plates == sorted(s for s, v in dev.items() if v == "plate"),
        "dev_parity_rule_mismatches": [s for s in dev_ids if dev[s] != ("plate" if int(s[1:]) % 2 == 0 else "bowl")],
        "test_parity_rule_mismatches": [s for s in test_ids if test[s] != ("plate" if int(s[1:]) % 2 == 0 else "bowl")],
        "plan_json_mismatches": [s for s in list(dev_ids) + list(test_ids) if s in plan and plan[s]["dish"] != {**dev, **test}[s]],
        "plan_json_covers": sum(1 for s in list(dev_ids) + list(test_ids) if s in plan),
    }
    return dev, test, chk


def parse_md(text: str):
    """-> list of tables; table = list of (cells) rows without the separator row."""
    tabs, cur = [], []
    for ln in text.splitlines():
        if ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            cur.append(cells)
        elif cur:
            tabs.append(cur)
            cur = []
    if cur:
        tabs.append(cur)
    return tabs


def f1(t, pct=False):
    k = 100.0 if pct else 1.0
    return f"{t[0] * k:.1f} [{t[1] * k:.1f}, {t[2] * k:.1f}]"


def f3(t):
    return f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"


def sgn(t):
    return f"{t[0]:+.1f} [{t[1]:+.1f}, {t[2]:+.1f}]"


# ----------------------------------------------------------------------------- per-arm metric blocks
UNITS = ("own", "A1", "oracle")


def names_block(N: dict, Nref: dict | None, scenes, B: int) -> dict:
    """accuracy and APE medians (+ paired deltas vs the ref arm) on a scene subset."""
    u = N["units"]
    sc = sorted(s for s in scenes if s in u["own"]["acc"])
    o = {"n_scenes": len(sc), "n_items": int(sum(len(u["own"]["acc"][s]) for s in sc))}
    for k in UNITS:
        o[f"{k}_acc"] = nm_stat(u[k]["acc"], sc, B, np.mean)[:3]
    o["own_name_ape_med"] = nm_stat(u["own"]["name"], sc, B, np.median)[:3]
    o["A1_name_ape_med"] = nm_stat(u["A1"]["name"], sc, B, np.median)[:3]
    o["owner_named_name_ape_med"] = nm_stat(u["oracle"]["name"], sc, B, np.median)[:3]     # = report 'per-name (owner-named)'
    o["item_strict_ape_med"] = nm_stat(u["oracle"]["item_named"], sc, B, np.median)[:3]     # = report 'per-item strict' (reproduces to 0.1)
    o["scan_ape_med"] = nm_stat(u["oracle"]["scan"], sc, B, np.median)[:3]                  # = report 'per-scan'
    if Nref is not None:
        r = Nref["units"]
        scc = [s for s in sc if s in r["own"]["acc"]]
        o["d_own_acc"] = nm_pstat(r["own"]["acc"], u["own"]["acc"], scc, B, np.mean)[:3]
        o["d_A1_acc"] = nm_pstat(r["A1"]["acc"], u["A1"]["acc"], scc, B, np.mean)[:3]
        o["d_own_name_ape"] = nm_pstat(r["own"]["name"], u["own"]["name"], scc, B, np.median)[:3]
        o["d_A1_name_ape"] = nm_pstat(r["A1"]["name"], u["A1"]["name"], scc, B, np.median)[:3]
        o["d_item_strict_ape"] = nm_pstat(r["oracle"]["item_named"], u["oracle"]["item_named"], scc, B, np.median)[:3]
        o["d_scan_ape"] = nm_pstat(r["oracle"]["scan"], u["oracle"]["scan"], scc, B, np.median)[:3]
    return o


def m2d_block(M: dict, Mref: dict | None, scenes, B: int) -> dict:
    sc = sorted(s for s in scenes if s in M["per_scene"])
    o = m2d_summary(M["per_scene"], sc, BOOT_DOC)
    o["fp_per_item"] = o["fp_per_item"][0]
    if Mref is not None:
        o["d"] = m2d_paired(Mref["per_scene"], M["per_scene"], sc, ["name_wrong_area_share", "clean_share", "merged_item_share"], B)
    return o


def seg_block(S: dict) -> dict:
    g = S["arm"]["groups"]
    o = {}
    for nm, key in (("all", "overall"), ("plate", "kind=plate"), ("bowl", "kind=bowl")):
        d = g[key]
        o[nm] = {m: [d[m]["est"], d[m]["lo"], d[m]["hi"], d[m].get("n")] for m in ("mIoU", "clean_rate", "split_rate", "pair_separated", "name_acc", "extras_per_scene") if m in d}
    pd = (S.get("paired_vs_baseline") or {}).get("diff", {})
    o["paired_all"] = {m: [pd[m]["est"], pd[m]["lo"], pd[m]["hi"]] for m in ("mIoU", "clean_rate", "extras_per_scene", "split_rate") if m in pd}
    o["n_scenes"] = S["arm"]["n_scenes"]
    o["n_items"] = S["arm"]["n_items"]
    return o


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sp2", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    R, out = a.sp2, a.out
    out.mkdir(parents=True, exist_ok=True)

    dev_ids = [s for s in (R / "dev/ca.ids.txt").read_text().split() if s]
    test_ids = [s for s in (R / "test/caT.ids.txt").read_text().split() if s]
    dev_dish, test_dish, dish_chk = load_dish_maps(a.repo, dev_ids, test_ids)
    plate = {"dev": [s for s in dev_ids if dev_dish[s] == "plate"], "test": [s for s in test_ids if test_dish[s] == "plate"]}
    bowl = {"dev": [s for s in dev_ids if dev_dish[s] == "bowl"], "test": [s for s in test_ids if test_dish[s] == "bowl"]}
    subsets = {"dev": {"all": dev_ids, "plate": plate["dev"], "bowl": bowl["dev"]}, "test": {"all": test_ids, "plate": plate["test"], "bowl": bowl["test"]}}

    dev_arms = ["P0", "p0r", "p8a", "p8b", "p8c", "ca", "cb", "p3", "p3p", "p3r1", "p3g", "p3f", "p3fg", "p7a", "p7b", "p7x3", "p7x4", "p1", "p2", "p4", "p4c", "p4b", "p5", "p6", "p6p"]
    test_arms = ["P0T", "p8aT", "caT"]
    res: dict = {"dish_checks": dish_chk, "scenes": {"dev_plate": plate["dev"], "dev_bowl": bowl["dev"], "test_plate": plate["test"], "test_bowl": bowl["test"]},
                 "boot": {"names_and_paired": BOOT, "m2d_summary": BOOT_DOC, "seed": 0}, "arms": {}}

    # ---- load everything
    D = {}
    for split, arms, ref in (("dev", dev_arms, "P0"), ("test", test_arms, "P0T")):
        for t in arms:
            d = {}
            for key, p in (("m2d", f"{t}.m2d.json"), ("names", f"{t}.names.json"), ("segb", f"{t}.segb/summary.json"), ("vol", f"{t}.vol.md/report.json")):
                f = R / split / p
                d[key] = jl(f) if f.exists() else None
            D[(split, t)] = d
    # extra: p5seg 3D
    p5seg = jl(R / "dev/p5seg.segb/summary.json")

    # ---- reproduce report.md (all scenes) and compute subsets
    repro = {"cells": 0, "match": 0, "mismatch": []}
    for split, arms, ref in (("dev", dev_arms, "P0"), ("test", test_arms, "P0T")):
        Nref, Mref = D[(split, ref)]["names"], D[(split, ref)]["m2d"]
        for t in arms:
            d = D[(split, t)]
            blk = {}
            for sub, sc in subsets[split].items():
                b = {}
                if d["names"] is not None:
                    b["names"] = names_block(d["names"], Nref if t != ref else None, sc, BOOT)
                if d["m2d"] is not None:
                    b["m2d"] = m2d_block(d["m2d"], Mref if t != ref else None, sc, BOOT)
                blk[sub] = b
            if d["segb"] is not None:
                blk["seg3d"] = seg_block(d["segb"])
            if d["vol"] is not None:
                v = d["vol"]["arms"].get(t) or next(iter(d["vol"]["arms"].values()))
                blk["vol_report"] = {k: v[k] for k in ("item", "name", "nameP", "scan", "d_item", "d_name", "d_nameP", "d_scan") if k in v}
            res["arms"][f"{split}:{t}"] = blk

    # ---- compare with committed report.md rows (all scenes)
    for split, ref in (("dev", "P0"), ("test", "P0T")):
        rep = parse_md((R / split / "report.md").read_text())
        t2d, tnm, t3d, tvol = rep[0], rep[1], rep[2], rep[3]
        for row in t2d[1:]:
            t = row[0]
            if (split, t) not in D:
                continue
            blk = res["arms"][f"{split}:{t}"]["all"]
            m = blk["m2d"]
            exp = [f1(m["merged_item_share"], True), f1(m["clean_share"], True), f3(m["mean_best_iou"]), f"{m['fp_per_item']:.3f}", f1(m["name_wrong_area_share"], True),
                   "ref" if t == ref else sgn([x * 100 for x in m["d"]["name_wrong_area_share"]]), f1(m["top1_wrong_major_share"], True), str(int(m["n_items"]))]
            for c, (x, y) in enumerate(zip(exp, row[1:])):
                repro["cells"] += 1
                if x == y:
                    repro["match"] += 1
                else:
                    repro["mismatch"].append({"split": split, "table": "2D", "arm": t, "col": t2d[0][c + 1], "recomputed": x, "report": y})
        for row in tnm[1:]:
            t = row[0]
            if (split, t) not in D:
                continue
            n = res["arms"][f"{split}:{t}"]["all"]["names"]
            exp = [f1(n["own_acc"]), "ref" if t == ref else sgn(n["d_own_acc"]), f1(n["A1_acc"]), "ref" if t == ref else sgn(n["d_A1_acc"]),
                   f"{n['own_name_ape_med'][0]:.1f}", f1(n["A1_name_ape_med"]), "ref" if t == ref else sgn(n["d_A1_name_ape"]), f"{n['oracle_acc'][0]:.1f}", str(n["n_scenes"])]
            for c, (x, y) in enumerate(zip(exp, row[1:])):
                repro["cells"] += 1
                if x == y:
                    repro["match"] += 1
                else:
                    repro["mismatch"].append({"split": split, "table": "names", "arm": t, "col": tnm[0][c + 1], "recomputed": x, "report": y})
        for row in t3d[1:]:
            t = row[0]
            if (split, t) not in D:
                continue
            s = res["arms"][f"{split}:{t}"]["seg3d"]["all"]
            exp = f3(s["mIoU"][:3])
            repro["cells"] += 1
            if exp == row[1]:
                repro["match"] += 1
            else:
                repro["mismatch"].append({"split": split, "table": "3D", "arm": t, "col": "mIoU", "recomputed": exp, "report": row[1]})
        for row in tvol[1:]:
            t = row[0]
            if (split, t) not in D:
                continue
            n = res["arms"][f"{split}:{t}"]["all"]["names"]
            vr = res["arms"][f"{split}:{t}"]["vol_report"]
            pairs = [("item", n["item_strict_ape_med"][0], vr["item"][0], row[1]), ("name", n["owner_named_name_ape_med"][0], vr["name"][0], row[3]),
                     ("nameP", n["own_name_ape_med"][0], vr["nameP"][0], row[5]), ("scan", n["scan_ape_med"][0], vr["scan"][0], row[7])]
            for nm_, mine, filev, txt in pairs:
                repro["cells"] += 1
                if f"{mine:.1f}" == f"{filev:.1f}" == txt.split(" ")[0]:
                    repro["match"] += 1
                else:
                    repro["mismatch"].append({"split": split, "table": "vol", "arm": t, "col": nm_, "recomputed": f"{mine:.1f}", "vol_json": f"{filev:.1f}", "report": txt})
            if t != ref:
                for nm_, mine, filev, txt in [("d_item", res["arms"][f"{split}:{t}"]["all"]["names"]["d_item_strict_ape"][0], vr["d_item"][0], row[2]),
                                              ("d_nameP", res["arms"][f"{split}:{t}"]["all"]["names"]["d_own_name_ape"][0], vr["d_nameP"][0], row[6])]:
                    repro["cells"] += 1
                    if f"{mine:+.1f}" == f"{filev:+.1f}" == txt.split(" ")[0]:
                        repro["match"] += 1
                    else:
                        repro["mismatch"].append({"split": split, "table": "vol", "arm": t, "col": nm_, "recomputed": f"{mine:+.1f}", "vol_json": f"{filev:+.1f}", "report": txt})
    res["reproduce_report_md"] = repro

    # ---- 2D summary stored in m2d.json vs recomputed (all scenes, B = 2000)
    st = []
    for (split, t), d in D.items():
        if d["m2d"] is None:
            continue
        sub = subsets[split]["all"]
        mine = m2d_summary(d["m2d"]["per_scene"], sub, 2000)
        for k in ("merged_item_share", "clean_share", "mean_best_iou", "name_wrong_area_share", "top1_wrong_major_share", "top1_right_major_share"):
            f = d["m2d"]["summary"][k]
            st.append(max(abs(mine[k][i] - f[i]) for i in range(3)))
    res["m2d_summary_recompute_max_abs_diff"] = float(max(st))

    # ---- doc table cells (lines 65-75) at B = 2000 vs the document's numbers
    doc_cells = {   # arm -> col -> (est, lo, hi) or est ; transcribed from docs/SAM_PROMPTING.md lines 65-75 (None = not given)
        "p1": {"wrong": (-0.2, -1.4, 1.2), "own": (-0.8, -2.6, 0.0), "A1": (-2.5, -6.5, 0.0), "miou": (0.007, 0.000, 0.016), "item": (-0.6, -2.8, 2.1)},
        "p2": {"wrong": (10.5, 7.7, 14.2), "own": (5.7, 0.8, 11.6), "A1": (0.8, -2.7, 5.3), "miou": (-0.044, -0.067, -0.023), "item": (1.2, -0.8, 4.3)},
        "p3": {"wrong": (-9.4, -13.9, -5.8), "own": (3.3, -3.4, 9.8), "A1": (2.5, 0.0, 6.5), "miou": (0.017, 0.008, 0.028), "item": (-1.2, -3.2, 1.9)},
        "p3p": {"wrong": (-5.7, -8.2, -3.4), "own": (-0.8, -8.0, 5.9), "A1": (0.0,), "miou": (0.017, 0.008, 0.028), "item": (-1.2,)},
        "p3g": {"wrong": (-9.4,), "own": (7.4, 0.8, 14.8), "A1": (2.5,), "miou": (0.018,), "item": (-1.1,)},
        "p3fg": {"wrong": (-9.8,), "own": (7.4, 0.0, 14.9), "A1": (2.5,), "miou": (0.019, 0.009, 0.030), "item": (-1.5,)},
        "p4": {"wrong": (0.0,), "own": (3.3,), "A1": (-3.3,), "miou": (-0.053, -0.095, -0.021), "item": (0.6,)},
        "p4c": {"wrong": (-0.2,), "own": (-3.3,), "A1": (-8.2, -14.8, -3.1), "miou": (-0.044,), "item": (-0.1,)},
        "p4b": {"wrong": (0.0,), "own": (0.0,), "A1": (0.0,), "miou": (0.000,), "item": (0.0,)},
        "p5": {"own": (-21.3, -33.8, -9.2), "A1": (-10.7, -18.1, -3.9), "item": (26.0, 9.3, 37.2)},
        "p6": {"wrong": (0.0,), "own": (7.4, 0.8, 14.3), "A1": (-3.3,), "miou": (-0.076, -0.098, -0.059), "item": (-1.3,)},
        "p6p": {"wrong": (0.0,), "own": (5.7,), "A1": (-0.8,), "miou": (-0.063,), "item": (-0.9,)},
        "p7b": {"wrong": (-15.0, -20.4, -10.5), "A1": (-1.6,), "miou": (0.019, 0.010, 0.030), "item": (-1.6,)},
        "p8a": {"wrong": (-32.7, -38.0, -25.6), "own": (17.2, 9.6, 25.9), "A1": (3.3, 0.0, 7.4), "miou": (0.019, 0.010, 0.030), "item": (-1.6, -3.7, 0.4)},
        "p8b": {"own": (15.6,)},
        "p8c": {"own": (17.2,)},
    }
    cmp_rows, bad = [], []
    for t, cols in doc_cells.items():
        d = D[("dev", t)]
        mine = {}
        mine["wrong"] = [x * 100 for x in m2d_paired(D[("dev", "P0")]["m2d"]["per_scene"], d["m2d"]["per_scene"], dev_ids, ["name_wrong_area_share"], BOOT_DOC)["name_wrong_area_share"]]
        u0, u1 = D[("dev", "P0")]["names"]["units"], d["names"]["units"]
        mine["own"] = nm_pstat(u0["own"]["acc"], u1["own"]["acc"], dev_ids, BOOT_DOC, np.mean)[:3]
        mine["A1"] = nm_pstat(u0["A1"]["acc"], u1["A1"]["acc"], dev_ids, BOOT_DOC, np.mean)[:3]
        mine["item"] = nm_pstat(u0["oracle"]["item_named"], u1["oracle"]["item_named"], dev_ids, BOOT_DOC, np.median)[:3]
        sg = res["arms"][f"dev:{t}"].get("seg3d")
        mine["miou"] = sg["paired_all"]["mIoU"] if sg else None
        for c, doc in cols.items():
            m = mine.get(c)
            if m is None:
                continue
            tol = 0.0015 if c == "miou" else 0.15
            ok = all(abs(doc[i] - m[i]) <= tol + (0.0005 if c == "miou" else 0.05) for i in range(len(doc)))
            row = {"arm": t, "col": c, "doc": list(doc), "recomputed_B2000": [round(x, 4 if c == "miou" else 2) for x in m], "ok": ok}
            cmp_rows.append(row)
            if not ok:
                bad.append(row)
    res["doc_table_vs_files"] = {"n_cells": len(cmp_rows), "n_off": len(bad), "off": bad, "all": cmp_rows}

    # ---- P5 seg.npz value in the document ("0.697 vs 0.846")
    res["p5seg"] = {"mIoU": [p5seg["arm"]["groups"]["overall"]["mIoU"][k] for k in ("est", "lo", "hi")], "paired": [(p5seg["paired_vs_baseline"]["diff"]["mIoU"])[k] for k in ("est", "lo", "hi")],
                    "plate_mIoU": [p5seg["arm"]["groups"]["kind=plate"]["mIoU"][k] for k in ("est", "lo", "hi")]}

    # ---- adoption rule, literal reading: winner iff a primary metric improves with the scene-clustered CI excluding 0 in the good direction AND guards hold
    ar = {}
    for t in dev_arms:
        if t == "P0" or D[("dev", t)]["names"] is None:
            continue
        d = D[("dev", t)]
        row = {}
        for sub in ("all", "plate"):
            b = res["arms"][f"dev:{t}"][sub]
            n, m = b["names"], b["m2d"]
            prim = {
                "2D clean share up": m["d"]["clean_share"][1] > 0,
                "2D merged share down": m["d"]["merged_item_share"][2] < 0,
                "2D name wrong-area down": m["d"]["name_wrong_area_share"][2] < 0,
                "own-name acc up": n["d_own_acc"][1] > 0,
                "A1 acc up": n["d_A1_acc"][1] > 0,
                "per-name volume APE (A1 names) down": n["d_A1_name_ape"][2] < 0,
            }
            if sub == "all":
                sg = res["arms"][f"dev:{t}"]["seg3d"]
                prim["aligned mIoU up"] = sg["paired_all"]["mIoU"][1] > 0
                guard_extras = sg["paired_all"]["extras_per_scene"][0] <= 0.25
            else:
                guard_extras = None
            guard_item = n["d_item_strict_ape"][0] <= 2.0
            row[sub] = {"primary_met": [k for k, v in prim.items() if v], "guard_item_ok": bool(guard_item), "guard_extras_ok": guard_extras,
                        "winner_literal": bool(any(prim.values()) and guard_item and (guard_extras is not False)),
                        "d_own_acc": n["d_own_acc"], "d_A1_acc": n["d_A1_acc"], "d_item_strict_ape": n["d_item_strict_ape"]}
            if sub == "all":
                row[sub]["d_mIoU_paired"] = res["arms"][f"dev:{t}"]["seg3d"]["paired_all"]["mIoU"]
        ar[t] = row
    res["adoption_rule_literal"] = ar

    # ---- Ca vs P8a: how many items differ (own-name correctness), DEV and TEST, all / plates
    def ndiff(x, y, scenes):
        return sum(1 for s in scenes if s in x for u, v in zip(x[s], y[s]) if u != v)
    cva = {}
    for split, pa, ca_ in (("dev", "p8a", "ca"), ("test", "p8aT", "caT")):
        ua, uc = D[(split, pa)]["names"]["units"], D[(split, ca_)]["names"]["units"]
        for sub in ("all", "plate"):
            sc = subsets[split][sub]
            cva[f"{split}_{sub}"] = {"own_acc_items_differing": ndiff(ua["own"]["acc"], uc["own"]["acc"], sc), "A1_acc_items_differing": ndiff(ua["A1"]["acc"], uc["A1"]["acc"], sc),
                                     "items": int(sum(len(ua["own"]["acc"][s]) for s in sc)),
                                     "d_own_acc_Ca_minus_P8a": nm_pstat(ua["own"]["acc"], uc["own"]["acc"], sc, BOOT, np.mean)[:3],
                                     "d_item_strict_Ca_minus_P8a": nm_pstat(ua["oracle"]["item_named"], uc["oracle"]["item_named"], sc, BOOT, np.median)[:3]}
    res["ca_vs_p8a"] = cva

    # ---- TEST-arm files exist twice (dev/ and test/): byte-identical?
    import hashlib
    same_files, tot_files = 0, 0
    for t in ("P0T", "p8aT", "caT"):
        for p in sorted((R / "test").glob(f"{t}.*")):
            if p.is_file():
                files = [p]
            else:
                files = [q for q in p.rglob("*") if q.is_file()]
            for q in files:
                rel = q.relative_to(R / "test")
                other = R / "dev" / rel
                tot_files += 1
                if other.exists() and hashlib.sha256(q.read_bytes()).hexdigest() == hashlib.sha256(other.read_bytes()).hexdigest():
                    same_files += 1
    res["test_arm_files_dev_vs_test_identical"] = {"identical": same_files, "of": tot_files}

    # ---- P7 sweep (criterion saturated?)
    cfgs: dict = {}
    for i in range(8):
        sw = jl(R / f"dev/sweep_{i}.json")
        for c, per in sw.items():
            cfgs.setdefault(c, {}).update(per)
    crit = []
    for c, per in cfgs.items():
        sc = sorted(per)
        cl = ratio(per, sc, "clean", "items")
        fp = ratio(per, sc, "masks_fp", "items")
        crit.append((cl - 0.5 * fp, c, len(sc), cl, fp, ratio(per, sc, "n_wrong", ("n_right", "n_wrong"))))
    crit.sort(key=lambda x: -x[0])
    top2 = crit[1][0]
    res["p7_sweep"] = {"n_configs": len(crit), "criterion_max": crit[0][0], "criterion_min": crit[-1][0], "scenes_per_config": sorted(set(c[2] for c in crit)),
                       "top5": [{"cfg": c[1], "criterion": round(c[0], 4), "clean": round(c[3], 4), "fp": round(c[4], 4), "wrong_area": round(c[5], 3)} for c in crit[:5]],
                       "n_configs_above_0.998": sum(1 for c in crit if c[0] >= 0.998),
                       "n_configs_tied_with_rank2_exactly": sum(1 for c in crit if abs(c[0] - top2) < 1e-12),
                       "note": "eval.sp2_sweep_report sorts (criterion, config string) in reverse: among exactly tied configs the lexicographically largest string ranks first"}

    # ---- P3 round 1 vs round 2 identical?
    same = {}
    for kind in ("names", "m2d"):
        a_, b_ = D[("dev", "p3")][kind], D[("dev", "p3r1")][kind]
        if kind == "names":
            same[kind] = all(a_["units"][k][w] == b_["units"][k][w] for k in UNITS for w in ("acc", "name", "item_named", "scan"))
        else:
            same[kind] = a_["per_scene"] == b_["per_scene"]
    same["segb_overall_equal_to_3dp"] = (res["arms"]["dev:p3"]["seg3d"]["all"]["mIoU"][0] - res["arms"]["dev:p3r1"]["seg3d"]["all"]["mIoU"][0])
    res["p3_round1_vs_round2"] = same

    # ---- P0r vs P0 (determinism)
    def maxdiff(x, y):
        return max(abs(a1 - a2) for s in x for a1, a2 in zip(x[s], y[s]))
    u0, ur = D[("dev", "P0")]["names"]["units"], D[("dev", "p0r")]["names"]["units"]
    res["p0r_vs_P0"] = {"max_abs_diff_acc_rows": maxdiff(u0["own"]["acc"], ur["own"]["acc"]), "max_abs_diff_oracle_item_rows": maxdiff(u0["oracle"]["item_named"], ur["oracle"]["item_named"]),
                        "m2d_per_scene_equal": D[("dev", "P0")]["m2d"]["per_scene"] == D[("dev", "p0r")]["m2d"]["per_scene"],
                        "mIoU": [res["arms"]["dev:P0"]["seg3d"]["all"]["mIoU"][0], res["arms"]["dev:p0r"]["seg3d"]["all"]["mIoU"][0]]}

    # ---- TEST vs the Part A baseline ('H0 own names' 60.4) is read from docs/HEATMAP_CONSENSUS.md by the audit text, not here.

    (out / "recompute.json").write_text(json.dumps(res, indent=1, default=float))

    # ---- markdown summaries
    L = ["# samprompt2: plate-only recomputation (scene-clustered bootstrap, seed 0, B = %d; paired against P0 / P0T)" % BOOT, "",
         f"DEV scenes: {len(dev_ids)} = {len(plate['dev'])} plates + {len(bowl['dev'])} bowls; TEST scenes: {len(test_ids)} = {len(plate['test'])} plates + {len(bowl['test'])} bowls.", "",
         "| split | arm | subset | scenes | items | own acc % | d own acc (pp) | A1 acc % | d A1 acc (pp) | own per-name APE med % | per-item strict APE med % | d per-item (pts) | per-scan APE med % | 2D name wrong-area % | d wrong-area (pp) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for split, arms in (("dev", ["P0", "p8a", "p8b", "p8c", "ca", "p3fg", "p7b", "p1", "p2", "p4", "p5", "p6"]), ("test", ["P0T", "p8aT", "caT"])):
        for t in arms:
            for sub in ("all", "plate", "bowl"):
                b = res["arms"][f"{split}:{t}"][sub]
                n, m = b["names"], b["m2d"]
                ref = t in ("P0", "P0T")
                L.append(f"| {split} | {t} | {sub} | {n['n_scenes']} | {n['n_items']} | {f1(n['own_acc'])} | {'ref' if ref else sgn(n['d_own_acc'])} | {f1(n['A1_acc'])} | {'ref' if ref else sgn(n['d_A1_acc'])} | "
                         f"{n['own_name_ape_med'][0]:.1f} | {f1(n['item_strict_ape_med'])} | {'ref' if ref else sgn(n['d_item_strict_ape'])} | {n['scan_ape_med'][0]:.1f} | {f1(m['name_wrong_area_share'], True)} | "
                         f"{'ref' if ref else sgn([x * 100 for x in m['d']['name_wrong_area_share']])} |")
    L += ["", "## 3D aligned mIoU from the committed segbench summaries (kind groups: point estimate and the arm's own CI; no paired plate CI is computable)", "",
          "| split | arm | all | plate | bowl | paired all (file) | plate minus P0 plate (point) | pair_separated all / plate (n pairs) |", "|---|---|---|---|---|---|---|---|"]
    for split, arms, ref in (("dev", ["P0", "p8a", "p8b", "ca", "p3fg", "p7b", "p1", "p2", "p4", "p4c", "p5", "p6", "p6p"], "P0"), ("test", ["P0T", "p8aT", "caT"], "P0T")):
        r0 = res["arms"][f"{split}:{ref}"]["seg3d"]
        for t in arms:
            s = res["arms"][f"{split}:{t}"]["seg3d"]
            ps = s["all"].get("pair_separated", [float("nan")] * 4)
            pp = s["plate"].get("pair_separated", [float("nan")] * 4)
            if t == ref:
                dall, dpl = "ref", "ref"
            else:
                q = s["paired_all"]["mIoU"]
                dall = "%+.3f [%+.3f, %+.3f]" % (q[0], q[1], q[2])
                dpl = "%+.3f" % (s["plate"]["mIoU"][0] - r0["plate"]["mIoU"][0])
            L.append("| %s | %s | %s | %s | %s | %s | %s | %.3f (n %s) / %.3f (n %s) |" % (split, t, f3(s["all"]["mIoU"][:3]), f3(s["plate"]["mIoU"][:3]), f3(s["bowl"]["mIoU"][:3]),
                                                                                         dall, dpl, ps[0], ps[3], pp[0], pp[3]))
    (out / "plate_only.md").write_text("\n".join(L) + "\n")

    C = ["# samprompt2 checks", "", f"dish checks: {json.dumps(dish_chk)}", "",
         f"report.md reproduction (all scenes, committed branch files): {repro['match']} of {repro['cells']} cells identical; mismatches: {json.dumps(repro['mismatch'])}",
         "(the one mismatch is the p6 per-scan cell: this script proxies per-scan by the oracle unit of names.json, which leaves unassigned items out of the total; the report's 8.9 counts every kept item; no claim uses it)", "",
         f"TEST-arm files in dev/ vs test/: {json.dumps(res['test_arm_files_dev_vs_test_identical'])}", "",
         f"Ca vs P8a (own-name correctness rows differ in how many items): {json.dumps(res['ca_vs_p8a'])}", "",
         f"m2d.json summary vs recompute: max abs diff {res['m2d_summary_recompute_max_abs_diff']:.2e}", "",
         f"doc table cells (docs/SAM_PROMPTING.md lines 65-75) vs recompute at B = 2000: {res['doc_table_vs_files']['n_cells']} cells, {res['doc_table_vs_files']['n_off']} off: {json.dumps(res['doc_table_vs_files']['off'])}", "",
         f"p5seg: {json.dumps(res['p5seg'])}", "", f"p7 sweep: {json.dumps(res['p7_sweep'])}", "", f"p3 round1 vs round2: {json.dumps(res['p3_round1_vs_round2'])}", "",
         f"p0r vs P0: {json.dumps(res['p0r_vs_P0'])}", "", "adoption rule, literal reading:", ""]
    for t, r in res["adoption_rule_literal"].items():
        q = r["all"]["d_mIoU_paired"]
        C.append(f"- {t}: all {r['all']['winner_literal']} ({', '.join(r['all']['primary_met']) or 'none'}; guards item {r['all']['guard_item_ok']}, extras {r['all']['guard_extras_ok']}; "
                 f"paired mIoU {q[0]:+.4f} [{q[1]:+.4f}, {q[2]:+.4f}]; own acc {sgn(r['all']['d_own_acc'])}; item volume {sgn(r['all']['d_item_strict_ape'])}) | "
                 f"plates {r['plate']['winner_literal']} ({', '.join(r['plate']['primary_met']) or 'none'}; own acc {sgn(r['plate']['d_own_acc'])})")
    (out / "checks.md").write_text("\n".join(C) + "\n")
    print("wrote", out)
    print("reproduction", repro["match"], "of", repro["cells"], "mismatches", len(repro["mismatch"]))
    print("doc cells", res["doc_table_vs_files"]["n_cells"], "off", res["doc_table_vs_files"]["n_off"])


if __name__ == "__main__":
    main()
