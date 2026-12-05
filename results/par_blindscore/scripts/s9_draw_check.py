"""S9 (5, row S9): which draw convention of the two disjoint scene sets reproduces the published interval of
'excluded minus included'?  The text (CONFIRM_PREREG 5, S9) says only "compared (median APE, CI)"; section 3.5 says that the
generator is "created afresh for each statistic" and that scenes are drawn with replacement.  Register entry A13 fixes
"unpaired, independent resampling"; the order of the draws of the two sets is not fixed by the text.

Candidate readings, all with B = 10 000 and seed 0 (numpy default_rng):
  R1  one generator, first the S9 set (n1 = excluded scenes), then the included set (n2): the committed default (two_sample_counts)
  R2  one generator, first the included set, then the S9 set
  R3  a fresh generator for each set (each set gets the draw of its own single-arm interval): d* = d1* - d2* replicate by replicate
usage (from the work directory): python results/par_blindscore/scripts/s9_draw_check.py --rows <main rows> --s9-rows <s9 rows> \
    --published <s9.json of the official report> [--out <file>]
Reads only the row files and the published S9 table; the scorer module is imported, not changed.
"""
import argparse
import json
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "pipeline", "eval"))
import par_blindscore as pb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rows", required=True)
ap.add_argument("--s9-rows", required=True)
ap.add_argument("--published", required=True, help="s9.json of the official S9 report")
ap.add_argument("--out", default=None)
a = ap.parse_args()

cfg = pb.Cfg()
T = pb.build_tables(pb.Root(a.rows), cfg)
s9 = pb.build_tables(pb.Root(a.s9_rows), cfg, restrict_arms=("BASE",))
B = pb.BOOT_B
eng = pb.Engine(B, 0)
x1, x2 = s9.I["BASE"]["ape"], T.I["BASE"]["ape"]
n1, n2 = s9.S, T.S
m1, m2 = float(np.median(x1)), float(np.median(x2))
with open(a.published) as fh:
    pub = json.load(fh)["difference_excluded_minus_included"]


def counts_one_generator(first_n, second_n):
    rng = np.random.default_rng(0)
    i_first = rng.integers(0, first_n, size=(B, first_n))
    i_second = rng.integers(0, second_n, size=(B, second_n))
    return eng._to_counts(i_first, first_n), eng._to_counts(i_second, second_n)


readings = {}
c1, c2 = counts_one_generator(n1, n2)                                  # R1: S9 set first
readings["R1 one generator, S9 set first, then included (committed default)"] = (
    eng.dist_order(x1, s9.item_scene, n1, counts=c1) - eng.dist_order(x2, T.item_scene, n2, counts=c2))
c2b, c1b = counts_one_generator(n2, n1)                                # R2: included first
readings["R2 one generator, included first, then S9 set"] = (
    eng.dist_order(x1, s9.item_scene, n1, counts=c1b) - eng.dist_order(x2, T.item_scene, n2, counts=c2b))
readings["R3 a fresh generator for each set (the draws of the two single-arm intervals)"] = (
    eng.dist_order(x1, s9.item_scene, n1) - eng.dist_order(x2, T.item_scene, n2))


def counts_interleaved(first_n, second_n):
    """replicate by replicate: first the draw of the first set, then that of the second set, from one generator"""
    rng = np.random.default_rng(0)
    i_first = np.empty((B, first_n), dtype=np.int64)
    i_second = np.empty((B, second_n), dtype=np.int64)
    for b in range(B):
        i_first[b] = rng.integers(0, first_n, size=first_n)
        i_second[b] = rng.integers(0, second_n, size=second_n)
    return eng._to_counts(i_first, first_n), eng._to_counts(i_second, second_n)


c1, c2 = counts_interleaved(n1, n2)
readings["R4 one generator, per replicate: S9 set, then included set"] = (
    eng.dist_order(x1, s9.item_scene, n1, counts=c1) - eng.dist_order(x2, T.item_scene, n2, counts=c2))
c2, c1 = counts_interleaved(n2, n1)
readings["R5 one generator, per replicate: included set, then S9 set"] = (
    eng.dist_order(x1, s9.item_scene, n1, counts=c1) - eng.dist_order(x2, T.item_scene, n2, counts=c2))


def counts_seeds(n, seed):
    return eng._to_counts(np.random.default_rng(seed).integers(0, n, size=(B, n)), n)


for sa, sb in ((0, 1), (1, 0)):
    readings[f"R{6 + sa} generators seeded {sa} (S9 set) and {sb} (included set)"] = (
        eng.dist_order(x1, s9.item_scene, n1, counts=counts_seeds(n1, sa))
        - eng.dist_order(x2, T.item_scene, n2, counts=counts_seeds(n2, sb)))

# bootstrap noise of the committed reading R1: the same two-set draw for seeds 0..20
spread_lo, spread_hi = [], []
for sd in range(21):
    rng = np.random.default_rng(sd)
    ia = rng.integers(0, n1, size=(B, n1))
    ib = rng.integers(0, n2, size=(B, n2))
    dd = (eng.dist_order(x1, s9.item_scene, n1, counts=eng._to_counts(ia, n1))
          - eng.dist_order(x2, T.item_scene, n2, counts=eng._to_counts(ib, n2)))
    lo_s, hi_s = pb.percentile_ci(dd)
    spread_lo.append(lo_s)
    spread_hi.append(hi_s)
spread_lo, spread_hi = np.array(spread_lo), np.array(spread_hi)

L = [f"S9 draw check: n1 (S9 scenes) = {n1}, n2 (included scenes) = {n2}, items {x1.size} / {x2.size}, B = {B}, seed 0",
     f"published difference: point {pub['point']!r}, lo {pub['lo']!r}, hi {pub['hi']!r}",
     f"point estimate of the readings (the same for all): {m1 - m2!r}; |point - published point| = {abs(m1 - m2 - pub['point']):.3g}", "",
     "| reading | lo | hi | |lo - published lo| | |hi - published hi| | p (bootstrap) |", "|---|---|---|---|---|---|"]
for name, dd in readings.items():
    lo, hi = pb.percentile_ci(dd)
    L.append(f"| {name} | {lo!r} | {hi!r} | {abs(lo - pub['lo']):.3g} | {abs(hi - pub['hi']):.3g} | {pb.boot_pvalue(dd):.6g} |")
L += ["", "Bootstrap noise of reading R1 (the two-set draw of one generator, seeds 0..20, B = 10 000):", "",
      "| end | min | max | range | sd | published | published inside [min, max] | |published - mean| / sd |", "|---|---|---|---|---|---|---|---|"]
for nm, v, pv in (("lo", spread_lo, pub["lo"]), ("hi", spread_hi, pub["hi"])):
    L.append(f"| {nm} | {v.min():.6g} | {v.max():.6g} | {v.max() - v.min():.3g} | {v.std(ddof=1):.3g} | {pv:.10g} | "
             f"{'yes' if v.min() <= pv <= v.max() else 'no'} | {abs(pv - v.mean()) / v.std(ddof=1):.2f} |")
text = "\n".join(L)
print(text)
if a.out:
    with open(a.out, "w") as fh:
        fh.write(text + "\n")
