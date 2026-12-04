"""DEV-only numbers for docs/CONFIRM_PREREG.md (sections 5 and 6): independent recomputation of the LOW_RING plate headline numbers and a resampling power study.

    python -m eval.prereg_dev_power --items ../results/lowring/dev/items.csv --out ../results/prereg

Reads ONLY `results/lowring/dev/items.csv` (DEV, 21 plate scenes, GT masks, learned correction off; one row per scored item, arm, rung).  numpy and the csv module only: nothing is
imported from eval.lowring_agg, so the recomputation is independent of the code that produced the numbers in docs/LOW_RING.md.

Part A (recomputation).  For arms T0 and T2 and rungs B, P, NP: APE_i = 100 |total_ml| / gt_ml, signed_i = 100 total_ml / gt_ml (as in docs/LOW_RING.md 0.4), items matched on (scene, id)
between T2 and T0 at the rung, median of each arm, paired difference of medians (T2 - T0), scene-clustered percentile bootstrap (2000 resamples, seed 0, scenes resampled jointly, 2.5 / 97.5).
The result is compared with the numbers printed in `results/lowring/dev/summary.md` (hand-copied below, with the page of docs/LOW_RING.md section 1.1 that repeats them).

Part B (power).  What would the half-width of the scene-clustered 95 % CI of the paired difference of medians (T2 - T0, GT masks, rung B and rung P) be if the study had N scenes drawn
like the 21 DEV plate scenes?  For N in a grid: R replicates, each draws N scenes with replacement from the 21 (all items of a drawn scene come along, items of one scene stay one cluster),
computes the paired difference of medians and its cluster-bootstrap CI (B resamples); we report the mean half-width, its 10-90 % range over replicates, the share of replicates whose CI excludes
0 on the improving side (power if the DEV effect were the truth) and the same share with the effect shrunk by 50 % (the item differences are shifted so that the pooled paired median moves by half;
a winner's-curse scenario).  Resampling from 21 scenes carries the DEV variance structure to N; it cannot add variance that DEV does not show (new families, SAM masks, naming).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

# numbers printed in results/lowring/dev/summary.md (arm x rung table, plates), T2 vs T0: (APE arm, APE T0, d APE [lo, hi], signed arm, signed T0, d signed [lo, hi])
DOC = {
    "B": dict(ape=(11.3, 13.6), dape=(-2.3, -9.9, 2.5), sg=(2.0, 10.6), dsg=(-8.5, -16.4, -2.2), n=66),
    "P": dict(ape=(7.7, 10.3), dape=(-2.6, -6.2, -0.6), sg=(3.5, 9.3), dsg=(-5.8, -9.7, -3.1), n=66),
    "NP": dict(ape=(4.4, 5.6), dape=(-1.2, -4.4, 1.2), sg=(-2.8, 2.3), dsg=(-5.1, -7.6, -2.5), n=66),
}


def load(path: Path) -> list[dict]:
    rows = []
    for r in csv.DictReader(open(path)):
        r["id"] = int(r["id"])
        r["gt_ml"] = float(r["gt_ml"])
        r["total_ml"] = float(r["total_ml"])
        r["convexity"] = float(r["convexity"]) if r["convexity"] not in ("", "None") else None
        rows.append(r)
    return rows


def ape(r) -> float:
    return 100.0 * abs(r["total_ml"]) / r["gt_ml"]


def sgn(r) -> float:
    return 100.0 * r["total_ml"] / r["gt_ml"]


def by_scene(keys, *vals):
    sc = np.array([k[0] for k in keys])
    out = []
    for s in sorted(set(sc)):
        m = sc == s
        out.append(tuple(np.asarray(v, float)[m] for v in vals))
    return out


def boot(groups, stat, B=2000, seed=0):
    """Scene-clustered percentile bootstrap, the convention of docs/LOW_RING.md 0.4 (a fresh rng(seed) per statistic; picks = integers(0, m, m) per resample)."""
    k, m = len(groups[0]), len(groups)
    pt = stat([np.concatenate([g[i] for g in groups]) for i in range(k)])
    rng = np.random.default_rng(seed)
    est = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, m, m)
        est[b] = stat([np.concatenate([groups[j][i] for j in pick]) for i in range(k)])
    return float(pt), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def part_a(rows, B=2000):
    R = {}
    for r in rows:
        R.setdefault((r["arm"], r["rung"]), {})[(r["scene"], r["id"])] = r
    out = {}
    for rung in ("B", "P", "NP"):
        A, T = R[("T2", rung)], R[("T0", rung)]
        ks = sorted(k for k in A if k in T)
        a, b = np.array([ape(A[k]) for k in ks]), np.array([ape(T[k]) for k in ks])
        sa, sb = np.array([sgn(A[k]) for k in ks]), np.array([sgn(T[k]) for k in ks])
        gA = by_scene(ks, a, b, sa, sb)
        med = np.median
        out[rung] = dict(
            n=len(ks), n_scenes=len({k[0] for k in ks}),
            ape_T2=boot([(g[0],) for g in gA], lambda s: float(med(s[0])), B), ape_T0=boot([(g[1],) for g in gA], lambda s: float(med(s[0])), B),
            dape=boot([(g[0], g[1]) for g in gA], lambda s: float(med(s[0]) - med(s[1])), B),
            sg_T2=boot([(g[2],) for g in gA], lambda s: float(med(s[0])), B), sg_T0=boot([(g[3],) for g in gA], lambda s: float(med(s[0])), B),
            dsg=boot([(g[2], g[3]) for g in gA], lambda s: float(med(s[0]) - med(s[1])), B),
            item_median_diff=boot([(g[0] - g[1],) for g in gA], lambda s: float(med(s[0])), B),
            share_improved=float(np.mean(a < b)), share_worse=float(np.mean(a > b)),
        )
    return out


def compare(out) -> list[dict]:
    """Row per (rung, quantity): recomputed vs documented (one decimal), flag when any printed digit differs."""
    rows = []
    for rung, d in out.items():
        doc = DOC[rung]
        pairs = [
            ("n items", d["n"], doc["n"], 0),
            ("median APE T2", round(d["ape_T2"][0], 1), doc["ape"][0], 1), ("median APE T0", round(d["ape_T0"][0], 1), doc["ape"][1], 1),
            ("delta APE point", round(d["dape"][0], 1), doc["dape"][0], 1), ("delta APE lo", round(d["dape"][1], 1), doc["dape"][1], 1), ("delta APE hi", round(d["dape"][2], 1), doc["dape"][2], 1),
            ("median signed T2", round(d["sg_T2"][0], 1), doc["sg"][0], 1), ("median signed T0", round(d["sg_T0"][0], 1), doc["sg"][1], 1),
            ("delta signed point", round(d["dsg"][0], 1), doc["dsg"][0], 1), ("delta signed lo", round(d["dsg"][1], 1), doc["dsg"][1], 1), ("delta signed hi", round(d["dsg"][2], 1), doc["dsg"][2], 1),
        ]
        for name, mine, theirs, _ in pairs:
            rows.append(dict(rung=rung, quantity=name, recomputed=mine, documented=theirs, agree=bool(abs(mine - theirs) < 0.051)))
    return rows


def ci_halfwidth(groups, B, rng):
    """One cluster bootstrap of the paired difference of medians for the groups [(a, b)], returns (point, lo, hi)."""
    m = len(groups)
    est = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, m, m)
        a = np.concatenate([groups[j][0] for j in pick])
        c = np.concatenate([groups[j][1] for j in pick])
        est[b] = np.median(a) - np.median(c)
    pt = np.median(np.concatenate([g[0] for g in groups])) - np.median(np.concatenate([g[1] for g in groups]))
    return float(pt), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def part_b(rows, rung, grid=(21, 50, 100, 150, 200), R_=200, B=400, seed=1):
    Rr = {}
    for r in rows:
        Rr.setdefault((r["arm"], r["rung"]), {})[(r["scene"], r["id"])] = r
    A, T = Rr[("T2", rung)], Rr[("T0", rung)]
    ks = sorted(k for k in A if k in T)
    a, b = np.array([ape(A[k]) for k in ks]), np.array([ape(T[k]) for k in ks])
    pool = by_scene(ks, a, b)
    d0 = float(np.median(a) - np.median(b))
    res = {}
    rng = np.random.default_rng(seed)
    for N in grid:
        hw, hit, hit_half = [], [], []
        for _ in range(R_):
            pick = rng.integers(0, len(pool), N)
            g = [pool[j] for j in pick]
            pt, lo, hi = ci_halfwidth(g, B, rng)
            hw.append((hi - lo) / 2)
            hit.append(hi < 0)
            # shrunk effect: shift arm values of the T2 items so that the pooled difference of medians moves by -d0/2 toward zero (additive shift of the T2 APE values)
            shift = -d0 / 2.0
            g2 = [(x + shift, y) for x, y in g]
            pt2, lo2, hi2 = ci_halfwidth(g2, B, rng)
            hit_half.append(hi2 < 0)
        res[N] = dict(hw_mean=float(np.mean(hw)), hw_p10=float(np.percentile(hw, 10)), hw_p90=float(np.percentile(hw, 90)), power_dev_effect=float(np.mean(hit)), power_half_effect=float(np.mean(hit_half)))
    return dict(rung=rung, n_items=len(ks), n_scenes=len(pool), delta_dev=d0, grid=res)


# SEG component (P8a on SAM masks, DEV 40 scenes incl. bowls, per-item strict APE, paired vs P0): -1.6 [-3.7, +0.4]  (results/sp2/dev/report.md, row p8a, "d item" column; docs/SAM_PROMPTING.md)
SEG_CI = (-3.7, 0.4)
SEG_SCENES = 40


def phi(x: float) -> float:
    from math import erf, sqrt
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def projection(hw_cap: dict, grid=(100, 150, 200), effects=(-1.0, -2.0, -3.0, -3.9, -5.0)) -> dict:
    """Projected half-width of the H1 CI (capture part from the resampling study, segmentation part scaled by sqrt(40 / N), added in quadrature) and normal-approximation power."""
    hw_seg40 = (SEG_CI[1] - SEG_CI[0]) / 2.0
    out = {}
    for N in grid:
        hc = hw_cap[N]
        hs = hw_seg40 * (SEG_SCENES / N) ** 0.5
        hw = (hc ** 2 + hs ** 2) ** 0.5
        se = hw / 1.96
        out[N] = dict(hw_cap=hc, hw_seg=hs, hw_total=hw, mde80=2.8 * se, power={e: phi(abs(e) / se - 1.96) for e in effects})
    return out


def fmt(t):
    return f"{t[0]:.1f} [{t[1]:.1f}, {t[2]:.1f}]"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    rows = load(Path(a.items))
    plates = [r for r in rows if r["kind"] == "plate"]
    assert len(plates) == len(rows), "items.csv holds non-plate rows"
    A = part_a(rows, a.boot)
    cmp_ = compare(A)
    # the documented cut is the median over the union of T0 items of B and NP (one row per (scene, id))
    seen = {}
    for r in rows:
        if r["arm"] == "T0" and r["rung"] in ("B", "NP") and r["convexity"] is not None:
            seen[(r["scene"], r["id"])] = r["convexity"]
    conv_cut = float(np.median(list(seen.values())))
    B_ = {rg: part_b(rows, rg) for rg in ("B", "P")}
    proj = projection({N: v['hw_mean'] for N, v in B_['B']['grid'].items()})
    out = dict(source=str(a.items), n_rows=len(rows), recomputation=A, comparison=cmp_, n_disagree=sum(not c["agree"] for c in cmp_), convexity_median_T0_plates=conv_cut,
               convexity_n_items=len(seen), power=B_, projection_H1=proj)
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    (od / "dev_power.json").write_text(json.dumps(out, indent=1, default=float))
    md = ["# DEV recomputation of the LOW_RING plate headline (T2 vs T0) and resampling power (docs/CONFIRM_PREREG.md section 6)", "",
          f"Source: `{a.items}` ({len(rows)} rows, plates only, 21 scenes). Bootstrap: {a.boot} scene-clustered resamples, seed 0, percentile CI; independent code (no import of eval.lowring_agg).", "",
          "## A. Recomputed vs documented (docs/LOW_RING.md 1.1; results/lowring/dev/summary.md)", "",
          "| rung | n items / scenes | APE T2 | APE T0 | delta APE T2 - T0 | signed T2 | signed T0 | delta signed | items improved / worse |", "|---|---|---|---|---|---|---|---|---|"]
    for rg, d in A.items():
        md.append(f"| {rg} | {d['n']} / {d['n_scenes']} | {fmt(d['ape_T2'])} | {fmt(d['ape_T0'])} | **{fmt(d['dape'])}** | {fmt(d['sg_T2'])} | {fmt(d['sg_T0'])} | {fmt(d['dsg'])} | {d['share_improved']:.2f} / {d['share_worse']:.2f} |")
    md += ["", f"Quantity-by-quantity comparison with the documented one-decimal numbers: {len(cmp_)} quantities, disagreements: {out['n_disagree']}.", "",
           "| rung | quantity | recomputed | documented | agree |", "|---|---|---|---|---|"]
    for c in cmp_:
        md.append(f"| {c['rung']} | {c['quantity']} | {c['recomputed']} | {c['documented']} | {'yes' if c['agree'] else '**NO**'} |")
    md += ["", f"Convexity (V_true / hull volume) median over the T0 plate items (B and NP rows, {len(seen)} items): {conv_cut:.4f} (docs/LOW_RING.md prints 0.84).", "",
           "## B. Resampling power of the paired difference of medians (T2 - T0, GT masks, DEV plate scenes as the population)", ""]
    for rg, p in B_.items():
        md += [f"Rung {rg}: DEV point estimate {p['delta_dev']:.2f} points on {p['n_items']} items / {p['n_scenes']} scenes. Replicates 200 per N, 400 bootstrap resamples each.", "",
               "| N scenes | mean CI half-width | 10-90 % of half-width | share CI < 0 (DEV effect) | share CI < 0 (effect halved) |", "|---|---|---|---|---|"]
        for N, v in p["grid"].items():
            md.append(f"| {N} | {v['hw_mean']:.2f} | {v['hw_p10']:.2f} - {v['hw_p90']:.2f} | {v['power_dev_effect']:.2f} | {v['power_half_effect']:.2f} |")
        md.append("")
    md += ["## C. Projection for H1 (capture part: resampling study at rung B; segmentation part: P8a paired CI [-3.7, +0.4] on 40 DEV scenes scaled by sqrt(40 / N); quadrature)", "",
           "| N scenes | half-width capture | half-width segmentation | half-width H1 | minimum detectable effect (80 % power) | power at -1 / -2 / -3 / -3.9 / -5 points |", "|---|---|---|---|---|---|"]
    for N, v in proj.items():
        md.append(f"| {N} | {v['hw_cap']:.2f} | {v['hw_seg']:.2f} | {v['hw_total']:.2f} | {v['mde80']:.2f} | " + " / ".join(f"{p:.2f}" for p in v["power"].values()) + " |")
    md.append("")
    (od / "dev_power.md").write_text("\n".join(md) + "\n")
    print("disagreements:", out["n_disagree"], "of", len(cmp_), "| convexity cut", round(conv_cut, 4))
    for rg, p in B_.items():
        print(rg, {N: round(v["hw_mean"], 2) for N, v in p["grid"].items()})
    print("H1 projection", {N: (round(v["hw_total"], 2), round(v["mde80"], 2)) for N, v in proj.items()})


if __name__ == "__main__":
    main()
