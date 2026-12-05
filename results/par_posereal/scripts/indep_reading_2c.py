"""Stage 2c: independent re-reading of the labels and flags from items.csv alone (an outside check of eval.par_posereal_agg).

Written from the text of docs/POSE_REALISTIC.md section 5 (reading rule, flags) and section 4 (statistic), not by calling the aggregator: strict per-item APE = 100 |total_ml| / gt_ml, median over the items
matched with C0 (pairwise), scene-clustered percentile bootstrap (2000 resamples, scenes resampled jointly, numpy default_rng(seed), pick = rng.integers(0, m, m)); seed 0 is the pre-declared one, so
the intervals of seed 0 must equal summary.json to the last digit; the other seeds only show how far the labels depend on the bootstrap noise (they never replace the label).

    python -I indep_reading_2c.py ITEMS.csv SUMMARY.json [--seeds 0,1,2,3,4,5,6,7]
"""
import argparse
import csv
import json
from collections import Counter, defaultdict

import numpy as np

ARMS = ("T0", "T2", "T6s", "T6")
CLAIM = {"T0": "A", "T2": "A", "T6s": "B", "T6": "B"}
ALIAS = {("T0", "R2"): "R1", ("T0", "RT"): "RF", ("T0", "R2off"): "R1off"}
MOST, PARTIAL, GAP_MIN, NONMONO = 0.50, 0.25, 5.0, 1.0
B = 2000


def load(path: str) -> dict:
    R: dict = defaultdict(dict)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["rung"] == "B":
                R[r["tag"]][(r["scene"], int(r["id"]))] = 100.0 * abs(float(r["total_ml"])) / float(r["gt_ml"])
    return R


def tg(arm: str, c: str) -> str:
    return f"{arm}__{ALIAS.get((arm, c), c)}"


def pool(R: dict, arm: str):
    ts = [tg(arm, c) for c in ("RF", "RFk1", "RFk2")]
    if not all(t in R for t in ts):
        return None
    ks = set.intersection(*[set(R[t]) for t in ts])
    return {k: float(np.mean([R[t][k] for t in ts])) for k in ks}


def paired(a_map: dict, b_map: dict, seed: int) -> dict:
    ks = sorted(k for k in a_map if k in b_map)
    a = np.array([a_map[k] for k in ks])
    b = np.array([b_map[k] for k in ks])
    scenes = sorted({k[0] for k in ks})
    idx = {s: np.array([i for i, k in enumerate(ks) if k[0] == s]) for s in scenes}
    rng = np.random.default_rng(seed)
    m = len(scenes)
    est = np.empty(B)
    for i in range(B):
        sel = np.concatenate([idx[scenes[j]] for j in rng.integers(0, m, m)])
        est[i] = np.median(a[sel]) - np.median(b[sel])
    lo, hi = np.percentile(est, [2.5, 97.5])
    return {"n": len(ks), "a": float(np.median(a)), "a0": float(np.median(b)), "delta": float(np.median(a) - np.median(b)), "lo": float(lo), "hi": float(hi)}


def label(claim: str, x: dict, gap: float, resolvable: bool) -> str:
    D = -x["delta"]
    ref = x["a0"] if claim == "A" else gap
    if claim == "B" and not resolvable:
        return "NOT RESOLVABLE"
    if x["hi"] < 0 and D >= MOST * ref:
        return "MOST"
    if x["hi"] < 0 and PARTIAL * ref <= D < MOST * ref:
        return "PARTIAL"
    if D < PARTIAL * ref and x["lo"] > -MOST * ref:
        return "LITTLE" + (" +WORSE" if (claim == "A" and x["lo"] > 0) else "")
    return "INCONCLUSIVE"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("items")
    ap.add_argument("summary")
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    a = ap.parse_args()
    R = load(a.items)
    S = json.load(open(a.summary))
    seeds = [int(s) for s in a.seeds.split(",")]
    worst0 = 0.0
    n_cmp = 0
    tally: dict = {arm: {"labels": Counter(), "fragile": Counter(), "nonmono": 0, "resolvable": Counter()} for arm in ARMS}
    for arm in ARMS:
        c0 = tg(arm, "C0")
        print(f"=== {arm} (claim {CLAIM[arm]}); the aggregator printed: label {S['arms'][arm]['label']}; remarks {S['arms'][arm]['remarks']}; flags {S['arms'][arm]['flags']}")
        for seed in seeds:
            res = {}
            conds = ["G", "RF", "RT", "R1", "R2", "K25", "K50", "RFk1", "RFk2", "RFlo", "RFhi"]
            for c in conds:
                if tg(arm, c) in R and c0 in R:
                    res[c] = paired(R[tg(arm, c)], R[c0], seed)
            pl = pool(R, arm)
            if pl is not None:
                res["RFpool"] = paired(pl, R[c0], seed)
            g, rf = res.get("G"), res.get("RF")
            gap, hi_g = -g["delta"], g["hi"]
            resolvable = gap >= GAP_MIN and hi_g < 0
            lab = label(CLAIM[arm], rf, gap, resolvable)
            alts = {c: label(CLAIM[arm], res[c], gap, resolvable) for c in ("RFpool", "RFlo", "RFhi") + (("RT",) if CLAIM[arm] == "B" else ()) if c in res}
            fragile = sorted(c for c, l in alts.items() if l != lab)
            seq = ["G", "K25", "K50", "C0"]
            nm = None
            if all(tg(arm, c) in R for c in seq):
                ks = set.intersection(*[set(R[tg(arm, c)]) for c in seq])
                med = [float(np.median([R[tg(arm, c)][k] for k in sorted(ks)])) for c in seq]
                nm = (any(y - x < -NONMONO for x, y in zip(med, med[1:])), [round(m, 2) for m in med])
            print(f"seed {seed}: label {lab}; resolvable {resolvable} (Gap_A {gap:.2f}, hi_G {hi_g:.2f}); a(C0) {rf['a0']:.2f}; D_RF {-rf['delta']:.2f} [Delta {rf['lo']:.2f}, {rf['hi']:.2f}]; "
                  f"alt labels {alts}; FRAGILE {fragile or 'no'}; NON-MONOTONE {nm[0] if nm else 'n/a'} {nm[1] if nm else ''}")
            tally[arm]["labels"][lab] += 1
            tally[arm]["resolvable"][resolvable] += 1
            tally[arm]["nonmono"] += bool(nm and nm[0])
            for c in fragile:
                tally[arm]["fragile"][c] += 1
            if seed == 0:
                cond = S["arms"][arm]["conditions"]
                for c, x in res.items():
                    if c == "RFpool" or c not in cond or not cond[c].get("n"):
                        continue
                    ref = cond[c]
                    d = max(abs(x["delta"] - ref["delta"][0]), abs(x["lo"] - ref["delta"][1]), abs(x["hi"] - ref["delta"][2]), abs(x["a"] - ref["ape"][0]), abs(x["a0"] - ref["ape_ref"][0]))
                    worst0 = max(worst0, d)
                    n_cmp += 1
                    if x["n"] != ref["n"] or d > 1e-9:
                        print(f"   MISMATCH {arm} {c}: n {x['n']} vs {ref['n']}, max abs difference {d:.3g}")
                al = S["arms"][arm].get("alt_labels") or {}
                for c, l in alts.items():
                    if c in al and not (l == al[c] or l.split(" ")[0] == al[c]):
                        print(f"   MISMATCH alt label {arm} {c}: mine {l}, aggregator {al[c]}")
                nmm = S["arms"][arm].get("non_monotone")
                if nm and nmm and (nm[0] != nmm["flag"]):
                    print(f"   MISMATCH NON-MONOTONE {arm}: mine {nm[0]}, aggregator {nmm['flag']}")
    lo = S.get("loss_T6_vs_T2", {})
    worst_l = 0.0
    n_loss = 0
    for c, x in lo.items():
        if not x.get("n"):
            continue
        mine = paired(R[tg("T6", c)], R[tg("T2", c)], 0)
        print(f"T6 - T2 under {c}: mine {mine['delta']:.4f} [{mine['lo']:.4f}, {mine['hi']:.4f}] n {mine['n']}; aggregator {x['delta'][0]:.4f} [{x['delta'][1]:.4f}, {x['delta'][2]:.4f}] n {x['n']}; status {x.get('status')}")
        worst_l = max(worst_l, abs(mine["delta"] - x["delta"][0]), abs(mine["lo"] - x["delta"][1]), abs(mine["hi"] - x["delta"][2]))
        n_loss += 1
    print(f"seed-0 comparison with summary.json: {n_cmp} (arm, condition) pairs against C0 and {n_loss} T6 - T2 contrasts, worst absolute difference {max(worst0, worst_l):.3g}")
    ns = len(seeds)
    print(f"summary over the {ns} bootstrap seeds ({a.seeds}); the pre-declared seed is 0, the others only show the sensitivity of a reading to the bootstrap noise:")
    for arm in ARMS:
        t = tally[arm]
        print(f"  {arm}: label " + ", ".join(f"{k} in {v} of {ns} seeds" for k, v in sorted(t["labels"].items())) + "; resolvable " + ", ".join(f"{k} in {v} of {ns}" for k, v in sorted(t["resolvable"].items(), key=str)) +
              "; FRAGILE members " + (", ".join(f"{k} in {v} of {ns}" for k, v in sorted(t["fragile"].items())) or "none") + f"; NON-MONOTONE in {t['nonmono']} of {ns}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
