#!/usr/bin/env python3
"""par_blindscore: an independent second implementation of the scoring of the
pre-registered CONFIRM experiment (docs/CONFIRM_PREREG.md, "the specification").

BLIND.  This file was written from the registered text only (sections 2, 3, 4,
5, 6.4, 7, 8.4 and appendix B) and from the column layout of the published row
files.  It imports nothing from this repository (numpy, pandas and the standard
library only) and shares no code, no constant table and no helper with the
official scorer.  Where the text is ambiguous or silent the most literal reading
is the default, the alternative is a named command-line switch, and the
ambiguity is listed in AMBIGUITIES (written into every output file).

Input: a row directory holding rows_items.csv (fallback items.csv),
rows_scenes.csv and optionally crash_rows.csv, as published by the scorer
(section 3.8).  Output: one JSON (a flat list of records) and a markdown table.

    python pipeline/eval/par_blindscore.py --rows <dir> --out <dir> [--seed N] [switches]

Derived per-item values are recomputed from primitive columns wherever the rows
hold the primitives (V_hat, V_g, found, names, true / predicted kcal,
convexity); the published derived columns are only cross-checked and every
disagreement is listed under "checks".  Numbers are parsed exactly (Python
float; the default pandas parser misreads the last bit of one number in five).
Columns that cannot be recomputed from
the rows and are therefore trusted: the per-scan totals (tot_v_*, tot_k_*; they
contain extras and absorbed fragments whose volumes are not in the rows), the
extras / absorbed counts, the `price` flag (needs the density / nutrition
tables), status, runtime, kcal_ok, any_mass_suspect, mass_suspect and the
manifest columns (family, family_fresh, mesh_in_old_pool, recipe,
volume_source, identity_exact), and the convexity value itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import string
import sys

import numpy as np
import pandas as pd

# ======================================================================
# 0. Constants fixed by the registration (the section is given next to each)
# ======================================================================
BOOT_B = 10_000                    # 3.5  B = 10 000 resamples
CI_PCT = (2.5, 97.5)               # 3.5  2.5 / 97.5 percentiles
CONVEX_CUT = 0.8411                # 3.2 M8  convex iff convexity >= 0.8411
APE_LE_THRESHOLD = 10.0            # 3.6  share of items with APE <= 10 %
APE_CAP = 100.0                    # 3.6  mean APE capped at 100
ADOPT_DELTA_PTS = 2.0              # 7.1  NOT SUPPORTED iff L > -2.0
SMALL_EFFECT_PTS = 1.0             # 7.1  "below the 1-point threshold"
H3B_GUARD_PTS = 2.0                # 4.1 / 7.2  H3b: NO HARM iff U < +2.0
ALPHA = 0.05                       # 4.1  Holm-adjusted p < 0.05
MIN_N = 100                        # 6.4  UNDERPOWERED iff N < 100
HARM_MISSED_PP = 2.0               # 7.3 (4)  +2 percentage points
HARM_EXTRAS_PER_SCENE = 0.25       # 7.3 (5)
HARM_CRASH_PP = 2.0                # 7.3 (6)
SEG_KCAL_TOL_PTS = 3.0             # 7.4  SEG admitted iff C3 kcal U < +3.0
HOLM_FAMILY = ("H2", "H3a", "H4", "H5")   # 4.2 / B9.3
FLOAT_TOL = 1e-9                   # the value of --tie-tolerance that treats floating point noise as a tie (default 0: strict)

SPEC_ARMS = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8",
             "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]           # 2.1

# 2.2: id, arm B, arm A (difference = B - A), the question
CONTRASTS = [
    ("C1", "FROZEN1", "BASE", "full effect"),
    ("C2", "CAP", "BASE", "capture effect, shipped segmentation and naming"),
    ("C3", "SEG", "BASE", "segmentation and naming package, stock capture"),
    ("C4", "FROZEN1", "CAP", "package effect at the T2 capture"),
    ("C5", "FROZEN1", "SEG", "capture effect with the new package"),
    ("C6", "GTM_T2", "GTM_T0", "capture effect with GT masks and GT names"),
    ("C7", "FROZEN1", "NAM8", "A5 against the shipped 8B namer in the same chain"),
]
INTERACTION = ("C8", ("FROZEN1", "SEG"), ("CAP", "BASE"),
               "(FROZEN1 - SEG) - (CAP - BASE), interaction")

PRESENT_STATUS = {"ok", "pipeline_failure", "infra_rerun_ok"}      # 3.8 / B9.3
DIAGNOSTIC_ARMS = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")         # 2.1: use GT information by construction

# --- ambiguity register -------------------------------------------------
# Every place where the registered text is ambiguous or silent and a choice had
# to be made.  "default" is the most literal reading, "switch" the named
# command-line option that selects the alternative ("-" = both always reported
# or no switch needed).
AMBIGUITIES = [
    dict(id="A01", section="3.1 M2 / 3.6 / 7.3(4)",
         quote="the extras per scene (mean over scenes) and the missed share are reported for every arm and are harm criteria (7.3)",
         readings=["(a) mean over scenes of the per-scene missed share (the wording of 7.3 item 4: 'missed share (mean over scenes)')",
                   "(b) pooled share of missed items among all scored items"],
         default="(a)", switch="--missed-share-basis scenes|items (both are always reported; the switch picks the one that feeds harm criterion 4)"),
    dict(id="A02", section="3.6 / M7 / M10",
         quote="per-scan volume APE (M7); per-plate kcal APE and signed (M10)",
         readings=["(a) median over scenes (H5 is stated on medians)", "(b) mean over scenes"],
         default="(a) for every label and contrast; (b) is reported as a separate statistic", switch="-"),
    dict(id="A03", section="3.6",
         quote="90th percentile",
         readings=["(a) linear interpolation (numpy default)", "(b) another empirical-quantile definition"],
         default="(a)", switch="--pct-method linear|lower|higher|nearest|midpoint"),
    dict(id="A04", section="3.3 M9 / 3.5",
         quote="RNRI-exact and RNRI-price are shares of ALL scored GT items (missed = wrong) ... Paired difference of rates or means (RNRI, missed share, extras per scene, crash share)",
         readings=["(a) pooled share over items, scenes resampled with all their items",
                   "(b) mean over scenes of the per-scene share"],
         default="(a)", switch="--rnri-basis items|scenes"),
    dict(id="A05", section="3.3 M9",
         quote="norm_name(pred) == norm_name(true) (lower case, _ and - to space, punctuation dropped, trailing plural s dropped except ss)",
         readings=["(a) exactly these four steps, punctuation = ASCII string.punctuation, no whitespace collapsing, plural rule on the whole string",
                   "(b) as (a) plus collapsing runs of blanks and stripping before the plural rule"],
         default="(a); the exact flag is recomputed from true_name / pred_name", switch="--name-norm literal|collapse ; --exact-source recomputed|published"),
    dict(id="A06", section="7.1",
         quote="SUPPORTED: U < 0 | NOT SUPPORTED: L > -2.0 ... A statistically SUPPORTED change smaller than 1 point is labelled SUPPORTED",
         readings=["(a) SUPPORTED wins when U < 0 and L > -2.0 hold together (table order, last sentence)",
                   "(b) NOT SUPPORTED wins"],
         default="(a)", switch="--label-precedence supported|not_supported"),
    dict(id="A07", section="7.2 (H4)",
         quote="if the exact level shows the opposite sign with an interval excluding 0 the label is SUPPORTED WITH CAVEAT (exact reverses)",
         readings=["(a) the caveat is added to a price-level SUPPORTED label; 'interval' = unadjusted 95 % CI of RNRI-exact(FROZEN1) - RNRI-exact(NAM8) with U < 0",
                   "(b) any other use of the caveat (judged nonsensical: a label that is not SUPPORTED has no caveat)"],
         default="(a)", switch="-"),
    dict(id="A08", section="3.5 / M6",
         quote="median over the common units of arm B - median of arm A; headline signed error = the median over FOUND items only",
         readings=["(a) signed error, found-only: common units = items found in BOTH arms",
                   "(b) signed error over all items with missed = -100 (the 'secondary' of M6)",
                   "(c) found-only, each arm keeping its OWN found items (no common-unit restriction)"],
         default="(a); (b) and (c) are reported as signed_all_median_delta and signed_found_median_delta_ownset", switch="-"),
    dict(id="A09", section="3.5",
         quote="scenes drawn with replacement with all their items",
         readings=["(a) every scene of the view is a cluster, also for statistics that skip some of its items (found-only signed error, name accuracy among found)",
                   "(b) only scenes holding at least one unit of that statistic are clusters"],
         default="(a)", switch="--found-only-clusters all|nonempty"),
    dict(id="A10", section="3.4",
         quote="Per-item kcal APE (k_ape) is secondary, on items not flagged mass_suspect",
         readings=["(a) every item with mass_suspect false, in all scenes", "(b) additionally restricted to the kcal-population scenes"],
         default="(a); median and mean are both reported", switch="--item-kcal-scope items|kcal_pop"),
    dict(id="A11", section="3.4",
         quote="AND the manifest says any_mass_suspect is false",
         readings=["(a) the published scene column any_mass_suspect", "(b) OR over the item column mass_suspect of the scene"],
         default="(a)", switch="--mass-suspect-source published|items"),
    dict(id="A12", section="3.6",
         quote="crashed-scene count and runtime per scene",
         readings=["(a) mean runtime over cells", "(b) median runtime over cells"],
         default="both are reported", switch="-"),
    dict(id="A13", section="5 S9",
         quote="BASE alone is run on those scenes after the primary scoring and compared (median APE, CI) with BASE on the included scenes",
         readings=["(a) unpaired difference of medians (excluded - included), the two disjoint scene sets resampled independently (one generator: first the excluded group, then the included group)",
                   "(b) any other interval for two disjoint scene sets"],
         default="(a)", switch="-"),
    dict(id="A14", section="5 S1 / S2",
         quote="only those where both exist and carry identical lidar_params",
         readings=["(a) the variant row directory is taken to hold only qualifying scenes; the scorer keeps the scenes where BASE and FROZEN1 both have a cell (the identity of lidar_params is not in the rows)",
                   "(b) a scene missing in one arm is a crash row (not used: section 5 says the row is computed on the scenes that have both)"],
         default="(a)", switch="-"),
    dict(id="A15", section="6.4 / 7.1",
         quote="a result that would be NOT SUPPORTED is reported as INCONCLUSIVE",
         readings=["(a) applied to H1 (the only hypothesis with a NOT SUPPORTED label)", "(b) also to the secondaries (they have no such label)"],
         default="(a)", switch="-"),
    dict(id="A16", section="3.6 / 3.5",
         quote="share of items with APE <= 10 %; the shares of items improved / worse",
         readings=["(a) strict floating point comparisons: improved = APE(B) < APE(A), worse = APE(B) > APE(A), '<= 10' inclusive (the literal reading)",
                   "(b) 'tied' = |difference| <= 1e-9 (percent scale), so floating point noise (10.000000000000009 against 9.999999999999998) is a tie and counts for neither improved nor worse"],
         default="(a)  [changed after the freeze: the frozen default was (b); the official DEV summary counts a 6.4e-13 difference as 'worse', which is the literal reading]",
         switch="--tie-tolerance X (1e-9 selects (b))"),
    dict(id="A17", section="7.4",
         quote="Ship the admitted non-BASE candidate with the lower point estimate of median strict APE (exact tie: CAP)",
         readings=["(a) the absolute median strict APE of the two arms", "(b) the C2 / C3 deltas (same order, same tie)"],
         default="(a)", switch="-"),
    dict(id="A18", section="3.5 / B2",
         quote="np.random.default_rng(0) created afresh for each statistic, scenes drawn with replacement",
         readings=["(a) one integer draw rng.integers(0, n, size=(B, n)) of a fresh generator, clusters in sorted order (scenes by string, families by string), the same draw for both arms of a paired statistic",
                   "(b) any other draw order (changes interval ends only, not point estimates)"],
         default="(a)", switch="--seed"),
    dict(id="A19", section="3.1 M2 / 8.4",
         quote="A failed run has total 0, APE 100 ... a crashed scene is never dropped from the denominator",
         readings=["(a) a crash cell has extras 0, per-scan volume / kcal APE 100 and signed -100, every scored item missed; an (arm, scene) cell absent from the rows is a crash cell",
                   "(b) drop it (forbidden by 8.4)"],
         default="(a)", switch="-"),
    dict(id="A21", section="B15",
         quote="how often the refinement decision differs from the automatic order (per arm and capture: scenes with refine_mode accepted in one order and refused / none in the other, the share, the items whose volume changes by more than 2 %, and the carve-gate agreement carve_used)",
         readings=["(a) generic equality of the published refine_mode / carve_used strings between the two roots, 'accepted' = a refine_mode containing the word accept (case-insensitive) or beginning with 'refine' (the validation rows publish 'refine' and 'refused'), items = found in both runs with |V_hat(M) / V_hat(primary) - 1| > 2 %",
                   "(b) any other vocabulary of refine_mode"],
         default="(a); needs --m-rows, only the decision-agreement rows are computed (the family-M root itself is scored by a separate run)", switch="--m-rows DIR"),
    dict(id="A24", section="3.1 M0 / M2",
         quote="A scored GT item with a row is FOUND; one without a row is MISSED ... the scorer asserts equal ids, names and volumes for both captures",
         readings=["(a) a scored GT item with no CSV row in an arm whose cell is not a crash cell is a MISSED item (APE 100, wrong name, kcal 0); the count of such rows is a data check (item_rows_absent)",
                   "(b) it is an assertion failure (the item set of a scene is a property of the scene)"],
         default="(a)", switch="-"),
    dict(id="A25", section="3.5 / 5",
         quote="scenes drawn with replacement with all their items; subsets are fixed by files written before scoring",
         readings=["(a) the clusters of an item-level subset row (S3, S5) are the scenes holding at least one item of the subset",
                   "(b) every scene of the list is a cluster (scenes without a subset item then draw nothing)"],
         default="(a)", switch="--subset-clusters scenes_with_items|all_scenes"),
    dict(id="A26", section="3.5 / 3.6",
         quote="median",
         readings=["(a) the median of an even number of units is the mean of the two middle values (numpy)", "(b) the lower middle value"],
         default="(a)", switch="-"),
    dict(id="A27", section="B2 / B9.2",
         quote="the cluster = the food FAMILY of the item; ... not defined for a cell without kept items",
         readings=["(a) items with an empty family form one extra cluster named ''; the extra volume share of a crash cell is undefined",
                   "(b) such items are dropped; a crash cell has share 0"],
         default="(a)", switch="-"),
    dict(id="A28", section="5 S4 / B9.5",
         quote="scenes with no item whose manifest mesh_in_old_pool is true",
         readings=["(a) an unset (empty) flag is not true: a scene qualifies unless one of its items carries the flag true (the literal reading); with no flag in the rows every scene qualifies and S4 equals the primary rows",
                   "(b) a scene qualifies only if all its items carry the flag false; scenes with an unset flag are left out (S4 is then not computable without a manifest)"],
         default="(a)  [changed after the freeze: the frozen default was (b); the official DEV summary computes S4 with every scene]",
         switch="--s4-unknown not_true|exclude"),
    dict(id="A23", section="3.7 (4)",
         quote="Compute statistics only from those CSVs",
         readings=["(a) the per-item values are recomputed from the primitive columns of the CSV with exact (round-trip) float parsing",
                   "(b) the published ape / signed / k_ape columns are read as they are (they can differ from (a) in the last bits, which only matters for the tie counts of the bootstrap p-values)"],
         default="(a)", switch="--item-values recomputed|published (diagnostic)"),
    dict(id="A22", section="B9.2",
         quote="extra_vol_share: the volume of the extras divided by the volume of every kept item ... reported as the mean over the scenes where it is defined",
         readings=["(a) the published column when the rows carry it; otherwise derived from the rows where no fragment was absorbed (kept volume K = (1 + tot_v_sgn / 100) sum V_g, extras = K - sum of row volumes)",
                   "(b) not reported when the column is absent"],
         default="(a)", switch="-"),
    dict(id="A20", section="3.3 M9",
         quote="price: exact, or the same FNDDS / table row, or kcal per gram within 15 % AND density within 15 %",
         readings=["(a) the published price flag is trusted (the tables are not in the rows) and closed under 'exact implies price'",
                   "(b) the published flag as it is"],
         default="(a); the number of rows changed by the closure is listed under checks", switch="-"),
]


AMBIGUITIES.sort(key=lambda a: a["id"])


class ScoreError(Exception):
    """A fatal assertion (the official scorer exits without printing a metric)."""


# ======================================================================
# 1. Small registered helpers
# ======================================================================
def norm_name(s, mode="literal"):
    """3.3 M9: lower case, '_' and '-' to space, punctuation dropped, trailing
    plural 's' dropped except 'ss'."""
    if s is None:
        return ""
    if isinstance(s, float) and math.isnan(s):
        return ""
    s = str(s).lower().replace("_", " ").replace("-", " ")
    s = "".join(ch for ch in s if ch not in string.punctuation)
    if mode == "collapse":
        s = " ".join(s.split())
    if s.endswith("s") and not s.endswith("ss"):
        s = s[:-1]
    return s


def percentile_ci(d, pct=CI_PCT):
    """3.5: 2.5 / 97.5 percentiles of the resampled statistic."""
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    if d.size == 0:
        return float("nan"), float("nan")
    lo, hi = np.percentile(d, list(pct))
    return float(lo), float(hi)


def boot_pvalue(d):
    """3.5: p = min(1, 2 (1 + min(#{d* <= 0}, #{d* >= 0})) / (B + 1))."""
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    b = d.size
    if b == 0:
        return float("nan")
    le = int(np.sum(d <= 0))
    ge = int(np.sum(d >= 0))
    return float(min(1.0, 2.0 * (1 + min(le, ge)) / (b + 1)))


def holm_adjust(pvals):
    """4.2: Holm step-down over the family; p_adj(i) = min(1, max_{j<=i} (m-j+1) p_(j))."""
    order = sorted(range(len(pvals)), key=lambda i: (pvals[i], i))
    m = len(pvals)
    adj = [None] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


def label_h1(lo, hi, n_scenes, precedence="supported"):
    """7.1."""
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return "NOT COMPUTABLE"
    supported = hi < 0
    not_supported = lo > -ADOPT_DELTA_PTS
    under = n_scenes < MIN_N

    def _ns():
        return "INCONCLUSIVE" if under else "NOT SUPPORTED"

    if precedence == "supported":
        if supported:
            return "SUPPORTED"
        if not_supported:
            return _ns()
        return "INCONCLUSIVE"
    if not_supported:
        return _ns()
    if supported:
        return "SUPPORTED"
    return "INCONCLUSIVE"


def label_h3b(hi):
    """7.2: NO HARM if U < +2.0, otherwise HARM POSSIBLE."""
    if not np.isfinite(hi):
        return "NOT COMPUTABLE"
    return "NO HARM" if hi < H3B_GUARD_PTS else "HARM POSSIBLE"


def sign_class(lo, hi):
    """The sign an interval establishes: 'negative' (U < 0), 'positive' (L > 0) or 'undetermined' (3.5: a CI excludes
    0 when its two bounds are on the same side of 0)."""
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return "n/a"
    if hi < 0:
        return "negative"
    if lo > 0:
        return "positive"
    return "undetermined"


def label_secondary(est, p_adj, direction, tested=True):
    """7.2: SUPPORTED / REVERSED / NOT SHOWN (+ NOT TESTED for an absent arm)."""
    if not tested:
        return "NOT TESTED"
    if not (np.isfinite(p_adj) and p_adj < ALPHA) or not np.isfinite(est):
        return "NOT SHOWN"
    s = est * direction
    if s > 0:
        return "SUPPORTED"
    if s < 0:
        return "REVERSED"
    return "NOT SHOWN"


def harm_flags(c):
    """7.3.  c: dict with the paired results of an arm against BASE:
    vol=(est, lo, hi), kcal=(est, lo, hi), rnri=(est, lo, hi), missed=(est, lo, hi),
    extras=(est, lo, hi), crash=est (shares, so +2 percentage points = 0.02)."""
    out = []

    def ok(*v):
        return all(x is not None and np.isfinite(x) for x in v)

    v = c.get("vol")
    if v and ok(v[1]) and v[1] > 0:
        out.append("1 median strict volume APE: L > 0")
    k = c.get("kcal")
    if k and ok(k[1]) and k[1] > 0:
        out.append("2 per-plate kcal APE: L > 0")
    r = c.get("rnri")
    if r and ok(r[2]) and r[2] < 0:
        out.append("3 RNRI-price: U < 0")
    m = c.get("missed")
    if m and ok(m[0], m[1]) and m[1] > 0 and m[0] > HARM_MISSED_PP / 100.0:
        out.append("4 missed share: L > 0 and estimate > +2 pp")
    e = c.get("extras")
    if e and ok(e[0], e[1]) and e[1] > 0 and e[0] > HARM_EXTRAS_PER_SCENE:
        out.append("5 extras per scene: L > 0 and estimate > +0.25")
    cr = c.get("crash")
    if cr is not None and ok(cr) and cr > HARM_CRASH_PP / 100.0:
        out.append("6 crashed scenes: share higher than BASE by more than 2 pp")
    return out


def admit_cap(c2_hi, cap_harm):
    """7.4: CAP is admitted iff the paired C2 interval of median strict APE has U < 0 and CAP has no harm flag."""
    return bool(c2_hi is not None and np.isfinite(c2_hi) and c2_hi < 0 and not cap_harm)


def admit_seg(h3a_label, h3b_label, c3_kcal_hi, seg_harm):
    """7.4: SEG is admitted iff H3a is SUPPORTED, H3b is NO HARM, the C3 per-plate kcal difference has U < +3.0
    points, and SEG has no harm flag."""
    return bool(h3a_label == "SUPPORTED" and h3b_label == "NO HARM" and c3_kcal_hi is not None
                and np.isfinite(c3_kcal_hi) and c3_kcal_hi < SEG_KCAL_TOL_PTS and not seg_harm)


def ship_decision(h1_label, frozen_harm, cands):
    """7.4.  cands: dict arm -> dict(admitted(bool), median(float)) for CAP and SEG."""
    if h1_label == "SUPPORTED" and not frozen_harm:
        return "FROZEN1", "H1 SUPPORTED and no harm flag"
    adm = [(a, c["median"]) for a, c in cands.items() if c.get("admitted") and np.isfinite(c.get("median", np.nan))]
    if not adm:
        return "BASE", "component rule: no candidate admitted"
    best = min(m for _, m in adm)
    tied = [a for a, m in adm if m == best]
    pick = "CAP" if "CAP" in tied else tied[0]
    return pick, "component rule: lowest median strict APE among admitted candidates"


# ======================================================================
# 2. The bootstrap engine (3.5), vectorised over the B resamples
# ======================================================================
class Engine:
    """Scene-clustered percentile bootstrap.

    One resample = the cluster draws idx = default_rng(seed).integers(0, n, (B, n))
    of a FRESH generator (3.5: "created afresh for each statistic").  A fresh
    generator's draws depend on n only, so the multiplicity matrix of the
    clusters is cached per n.  Units (items or scenes) enter a resample with
    the multiplicity of their cluster.
    """

    def __init__(self, B=BOOT_B, seed=0, chunk=500):
        self.B = int(B)
        self.seed = int(seed)
        self.chunk = int(chunk)
        self._counts = {}
        self._countsf = {}

    # -- draws
    def draws(self, n):
        rng = np.random.default_rng(self.seed)
        return rng.integers(0, n, size=(self.B, n))

    @staticmethod
    def _to_counts(idx, n):
        b = idx.shape[0]
        flat = (idx + (np.arange(b, dtype=np.int64) * n)[:, None]).ravel()
        return np.bincount(flat, minlength=b * n).reshape(b, n).astype(np.int32)

    def counts(self, n):
        if n not in self._counts:
            self._counts[n] = self._to_counts(self.draws(n), n)
        return self._counts[n]

    def countsf(self, n):
        if n not in self._countsf:
            self._countsf[n] = self.counts(n).astype(np.float64)
        return self._countsf[n]

    def two_sample_counts(self, n1, n2):
        """Independent resampling of two disjoint scene sets by one generator
        (first group, then second group)."""
        rng = np.random.default_rng(self.seed)
        i1 = rng.integers(0, n1, size=(self.B, n1))
        i2 = rng.integers(0, n2, size=(self.B, n2))
        return self._to_counts(i1, n1), self._to_counts(i2, n2)

    # -- distributions of a statistic over the B resamples
    def dist_mean(self, x, cl, n, den=None, counts=None):
        x = np.asarray(x, float)
        cl = np.asarray(cl, np.int64)
        out = np.full(self.B, np.nan)
        if x.size == 0 or n == 0:
            return out
        d = np.ones_like(x) if den is None else np.asarray(den, float)
        num_c = np.bincount(cl, weights=x, minlength=n)
        den_c = np.bincount(cl, weights=d, minlength=n)
        cf = self.countsf(n) if counts is None else counts.astype(np.float64)
        num = cf @ num_c
        dn = cf @ den_c
        ok = dn > 0
        out[ok] = num[ok] / dn[ok]
        return out

    @staticmethod
    def _pick(xs, cum, r):
        pos = (cum > r[:, None]).argmax(axis=1)
        return xs[pos]

    def dist_order(self, x, cl, n, q=None, counts=None):
        """Median (q None) or linear-interpolation q-quantile of the multiset of
        the units of a resample (the median of an even count is the mean of the
        two middle values)."""
        x = np.asarray(x, float)
        cl = np.asarray(cl, np.int64)
        out = np.full(self.B, np.nan)
        if x.size == 0 or n == 0:
            return out
        order = np.argsort(x, kind="stable")
        xs = x[order]
        cls = cl[order]
        cnt = self.counts(n) if counts is None else counts
        for i0 in range(0, self.B, self.chunk):
            i1 = min(self.B, i0 + self.chunk)
            w = cnt[i0:i1][:, cls]
            cum = np.cumsum(w, axis=1, dtype=np.int64)
            t = cum[:, -1]
            good = t > 0
            if q is None:
                lo = (t - 1) // 2
                hi = t // 2
                v = (self._pick(xs, cum, lo) + self._pick(xs, cum, hi)) / 2.0
            else:
                h = (t - 1) * q
                fl = np.floor(h)
                lo = fl.astype(np.int64)
                hi = np.minimum(lo + 1, t - 1)
                g = h - fl
                a = self._pick(xs, cum, lo)
                b = self._pick(xs, cum, hi)
                diff = b - a
                v = np.where(g >= 0.5, b - diff * (1.0 - g), a + diff * g)
            v = np.where(good, v, np.nan)
            out[i0:i1] = v
        return out

    def dist_quantile_naive(self, x, cl, n, q, method):
        """Reference path for the empirical-quantile switches (slow)."""
        x = np.asarray(x, float)
        cl = np.asarray(cl, np.int64)
        out = np.full(self.B, np.nan)
        if x.size == 0 or n == 0:
            return out
        cnt = self.counts(n)
        for b in range(self.B):
            rep = np.repeat(x, cnt[b][cl])
            if rep.size:
                out[b] = np.percentile(rep, q * 100.0, method=method)
        return out

    def dist(self, kind, x, cl, n, den=None, q=None, method="linear"):
        if kind == "median":
            return self.dist_order(x, cl, n)
        if kind == "mean":
            return self.dist_mean(x, cl, n)
        if kind == "ratio":
            return self.dist_mean(x, cl, n, den=den)
        if kind == "quantile":
            if method == "linear":
                return self.dist_order(x, cl, n, q=q)
            return self.dist_quantile_naive(x, cl, n, q, method)
        raise ValueError(kind)


def point_stat(kind, x, den=None, q=None, method="linear"):
    """The statistic on the data themselves (plain numpy, independent of Engine)."""
    x = np.asarray(x, float)
    if x.size == 0:
        return float("nan")
    if kind == "median":
        return float(np.median(x))
    if kind == "mean":
        return float(np.mean(x))
    if kind == "ratio":
        d = float(np.sum(den))
        return float(np.sum(x) / d) if d > 0 else float("nan")
    if kind == "quantile":
        return float(np.percentile(x, q * 100.0, method=method))
    raise ValueError(kind)


# ======================================================================
# 3. Reading a row directory (3.8) and recomputing the derived columns
# ======================================================================
def _read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _str(df, name):
    if name not in df.columns:
        return np.full(len(df), "", dtype=object)
    return df[name].astype(str).str.strip().to_numpy(dtype=object)


def _to_float(x):
    x = x.strip()
    if x == "":
        return float("nan")
    try:
        return float(x)
    except ValueError:
        return float("nan")


def _num(df, name):
    """Exact (correctly rounded) float parsing: the default parser of pandas (read_csv, to_numeric) misreads the
    last bit of about one 17-digit number in five, which would turn mathematically equal medians into
    unequal ones and change the tie counts of the bootstrap p-values."""
    if name not in df.columns:
        return np.full(len(df), np.nan)
    return np.array([_to_float(v) for v in df[name].astype(str).to_numpy()], dtype=float)


_TRUE = {"1", "1.0", "true", "t", "yes", "y"}
_FALSE = {"0", "0.0", "false", "f", "no", "n"}


def _bool(df, name):
    """1.0 / 0.0 / nan (unknown or empty)."""
    out = np.full(len(df), np.nan)
    if name not in df.columns:
        return out
    s = df[name].astype(str).str.strip().str.lower()
    out[s.isin(_TRUE).to_numpy()] = 1.0
    out[s.isin(_FALSE).to_numpy()] = 0.0
    return out


def _gid(df):
    out = []
    for v in _str(df, "gid"):
        try:
            f = float(v)
            if f == int(f):
                v = str(int(f))
        except (ValueError, OverflowError):
            pass
        out.append(v)
    return np.array(out, dtype=object)


def order_arms(names):
    names = set(names)
    return [a for a in SPEC_ARMS if a in names] + sorted(a for a in names if a not in SPEC_ARMS)


class Root:
    """One row directory: rows_items.csv (or items.csv), rows_scenes.csv, crash_rows.csv."""

    def __init__(self, path, variant=None):
        self.path = os.path.abspath(path)
        ip = None
        for nm in ("rows_items.csv", "items.csv"):
            p = os.path.join(self.path, nm)
            if os.path.exists(p):
                ip = p
                break
        sp = os.path.join(self.path, "rows_scenes.csv")
        if ip is None or not os.path.exists(sp):
            raise ScoreError(f"{self.path}: rows_items.csv (or items.csv) and rows_scenes.csv are required")
        cp = os.path.join(self.path, "crash_rows.csv")
        cp = cp if os.path.exists(cp) else None
        self.items = _read_csv(ip)
        self.scenes = _read_csv(sp)
        self.crash = _read_csv(cp) if cp else None
        self.files = {os.path.basename(p): _sha256(p) for p in (ip, sp, cp) if p}
        vs = {v for v in _str(self.items, "variant") if v}
        if len(vs) > 1:
            raise ScoreError(f"{self.path}: rows of several variants {sorted(vs)}; one root = one variant (pass separate directories)")
        self.variant = variant or (vs.pop() if vs else os.path.basename(self.path.rstrip("/")))


class Cfg:
    """Switches (named alternatives of the ambiguity register) and run options."""

    def __init__(self, **kw):
        self.seed = 0
        self.boot = BOOT_B
        self.exact_source = "recomputed"
        self.name_norm = "literal"
        self.rnri_basis = "items"
        self.missed_share_basis = "scenes"
        self.pct_method = "linear"
        self.label_precedence = "supported"
        self.mass_suspect_source = "published"
        self.item_kcal_scope = "items"
        self.found_only_clusters = "all"
        self.item_values = "recomputed"
        self.subset_clusters = "scenes_with_items"
        self.tie_tol = 0.0
        self.s4_unknown = "not_true"
        self.exploratory = False
        self.family = True
        self.sensitivity = True
        self.force = False
        for k, v in kw.items():
            if not hasattr(self, k):
                raise TypeError(k)
            setattr(self, k, v)

    def as_dict(self):
        return dict(self.__dict__)


TRUTH_NUM = ["V_g", "convexity", "true_kcal"]
TRUTH_STR = ["true_name", "family", "recipe", "volume_source"]
TRUTH_BOOL = ["family_fresh", "mesh_in_old_pool", "mass_suspect", "identity_exact"]


def _chk(checks, cid, desc, n, n_bad, maxdiff=None, examples=None):
    checks.append(dict(id=cid, description=desc, n_checked=int(n), n_disagree=int(n_bad),
                       max_abs_diff=None if maxdiff is None or not np.isfinite(maxdiff) else float(maxdiff),
                       examples=list(examples or [])[:8]))


class Tables:
    """Every (arm, scored GT item) and (arm, scene) cell of one root, aligned.

    master   one row per scored GT item (the union over arms; truth fields taken
             from the first arm that has them), sorted by (scene, gid)
    I[arm]   per-item arrays aligned with master
    C[arm]   per-scene arrays aligned with scenes (sorted scene ids)
    """

    def arr(self, level, arm, field):
        return (self.I if level == "item" else self.C)[arm][field]


def build_tables(root, cfg, restrict_arms=None):
    errors, warns, checks = [], [], []
    it0, sc0 = root.items, root.scenes
    for need in ("arm", "scene", "gid", "V_g"):
        if need not in it0.columns:
            raise ScoreError(f"{root.path}: rows_items lacks the column {need!r}")
    for need in ("arm", "scene"):
        if need not in sc0.columns:
            raise ScoreError(f"{root.path}: rows_scenes lacks the column {need!r}")

    found_col = _bool(it0, "found")
    if "found" not in it0.columns:
        found_col = np.where(np.isfinite(_num(it0, "V_hat")), 1.0, 0.0)
        warns.append("rows_items has no 'found' column: found = V_hat present")
    it = pd.DataFrame({
        "arm": _str(it0, "arm"), "scene": _str(it0, "scene"), "gid": _gid(it0),
        "true_name": _str(it0, "true_name"), "V_g": _num(it0, "V_g"),
        "convexity": _num(it0, "convexity"), "convex_pub": _bool(it0, "convex"),
        "family": _str(it0, "family"), "family_fresh": _bool(it0, "family_fresh"),
        "mesh_in_old_pool": _bool(it0, "mesh_in_old_pool"), "recipe": _str(it0, "recipe"),
        "found": found_col, "row_item": _str(it0, "row_item"),
        "V_hat": _num(it0, "V_hat"), "ape_pub": _num(it0, "ape"), "signed_pub": _num(it0, "signed"),
        "pred_name": _str(it0, "pred_name"), "exact_pub": _bool(it0, "exact"),
        "price_pub": _bool(it0, "price"), "true_kcal": _num(it0, "true_kcal"),
        "pred_kcal": _num(it0, "pred_kcal"), "k_ape_pub": _num(it0, "k_ape"),
        "mass_suspect": _bool(it0, "mass_suspect"), "volume_source": _str(it0, "volume_source"),
        "identity_exact": _bool(it0, "identity_exact"),
    })
    st0 = _str(sc0, "status")
    if "status" not in sc0.columns:
        st0 = np.full(len(sc0), "ok", dtype=object)
        warns.append("rows_scenes has no 'status' column: every cell is read as ok")
    sc = pd.DataFrame({
        "arm": _str(sc0, "arm"), "scene": _str(sc0, "scene"), "status": st0,
        "failure_reason": _str(sc0, "failure_reason"), "n_items": _num(sc0, "n_items"),
        "extras": _num(sc0, "extras"), "absorbed": _num(sc0, "absorbed"),
        "tot_v_ape": _num(sc0, "tot_v_ape"), "tot_v_sgn": _num(sc0, "tot_v_sgn"),
        "tot_k_ape": _num(sc0, "tot_k_ape"), "tot_k_sgn": _num(sc0, "tot_k_sgn"),
        "kcal_ok": _bool(sc0, "kcal_ok"), "any_mass_suspect": _bool(sc0, "any_mass_suspect"),
        "kcal_pop_pub": _bool(sc0, "kcal_pop"), "missed_share_pub": _num(sc0, "missed_share"),
        "runtime_s": _num(sc0, "runtime_s"), "n_scored_pub": _num(sc0, "n_scored"),
        "recipe": _str(sc0, "recipe"), "extra_vol_share": _num(sc0, "extra_vol_share"),
        "refine_mode": _str(sc0, "refine_mode"), "carve_used": _str(sc0, "carve_used"),
        "refine_gain_all": _num(sc0, "refine_gain_all"), "refine_gain_obj": _num(sc0, "refine_gain_obj"),
    })
    has_extra_vol_share = "extra_vol_share" in sc0.columns

    if restrict_arms is not None:
        keep = set(restrict_arms)
        it = it[it.arm.isin(keep)].reset_index(drop=True)
        sc = sc[sc.arm.isin(keep)].reset_index(drop=True)
        miss_arms = sorted(keep - (set(it.arm) | set(sc.arm)))
        if miss_arms:
            raise ScoreError(f"{root.path}: arm(s) {miss_arms} absent")
    arms = order_arms(set(it.arm) | set(sc.arm))
    ordr = {a: i for i, a in enumerate(arms)}

    for name, keys in (("rows_items", ["arm", "scene", "gid"]), ("rows_scenes", ["arm", "scene"])):
        df = it if name == "rows_items" else sc
        dup = df.duplicated(keys, keep=False)
        if dup.any():
            errors.append(f"{name}: {int(dup.sum())} rows repeat an {tuple(keys)} key, e.g. {df[dup][keys].head(3).values.tolist()}")
            df = df.drop_duplicates(keys, keep="first").reset_index(drop=True)
            if name == "rows_items":
                it = df
            else:
                sc = df

    cells_items = set(zip(it.arm, it.scene))
    cells_rows = set(zip(sc.arm, sc.scene))
    all_scenes = sorted(set(it.scene) | set(sc.scene))
    dropped_variant = []
    if restrict_arms is not None:
        keep_sc = [s for s in all_scenes if all(((a, s) in cells_items) or ((a, s) in cells_rows) for a in arms)]
        dropped_variant = sorted(set(all_scenes) - set(keep_sc))
        all_scenes = keep_sc
        it = it[it.scene.isin(all_scenes)].reset_index(drop=True)
        sc = sc[sc.scene.isin(all_scenes)].reset_index(drop=True)

    # ---- master table of scored GT items (3.1 M0): one row per (scene, gid)
    itn = it.copy()
    itn["_ord"] = itn.arm.map(ordr)
    itn = itn.sort_values(["_ord", "scene", "gid"], kind="stable")
    g = itn.copy()
    for c in TRUTH_STR:
        g[c] = g[c].where(g[c] != "", np.nan)
    grp = g.groupby(["scene", "gid"], sort=False)
    master = grp[TRUTH_NUM + TRUTH_STR + TRUTH_BOOL].first()
    conflicts = {}
    for c in TRUTH_NUM:
        mx, mn = grp[c].max(), grp[c].min()
        scale = np.maximum(np.maximum(mx.abs(), mn.abs()), 1e-300)
        bad = ((mx - mn).abs() > 1e-9 * scale)
        if bad.any():
            conflicts[c] = [list(k) for k in bad[bad].index[:5]]
    for c in TRUTH_STR + TRUTH_BOOL:
        bad = grp[c].nunique() > 1
        if bad.any():
            conflicts[c] = [list(k) for k in bad[bad].index[:5]]
    master = master.reset_index()
    gnum = pd.to_numeric(master.gid, errors="coerce")
    master["_gk"] = np.where(gnum.isna(), np.inf, gnum)
    master = master.sort_values(["scene", "_gk", "gid"], kind="stable").drop(columns="_gk").reset_index(drop=True)
    _chk(checks, "M0_truth_agrees_across_arms",
         "truth fields (V_g, true_name, convexity, true_kcal, family, manifest columns) agree for the same (scene, gid) in every arm (3.1 M0: stock and T2 gt.json equal)",
         len(master) * len(TRUTH_NUM + TRUTH_STR + TRUTH_BOOL), sum(len(v) for v in conflicts.values()),
         examples=[f"{c}: {v}" for c, v in conflicts.items()])
    for c in ("V_g", "true_name"):
        if c in conflicts:
            errors.append(f"M0: the truth field {c} differs between arms for {conflicts[c]} (a scene-list error, not a scoring choice)")

    scenes = sorted(set(master.scene))
    S = len(scenes)
    pos = {s: i for i, s in enumerate(scenes)}
    item_scene = master.scene.map(pos).to_numpy(dtype=np.int64)
    m = len(master)
    n_scored = np.bincount(item_scene, minlength=S).astype(float)
    no_item_scenes = sorted(set(all_scenes) - set(scenes))
    Vg = master.V_g.to_numpy(float)
    if not np.all(Vg > 0):
        errors.append(f"V_g is not positive for {int((~(Vg > 0)).sum())} scored items")
    tk = master.true_kcal.to_numpy(float)
    ms_item = np.nan_to_num(master.mass_suspect.to_numpy(float), nan=0.0) == 1.0
    convexity = master.convexity.to_numpy(float)
    convex = np.where(np.isfinite(convexity), convexity >= CONVEX_CUT, False)

    # ---- scene table: scene-level properties of the list (identical in every arm)
    scs = sc.copy()
    scs["_ord"] = scs.arm.map(ordr)
    scs = scs.sort_values(["_ord", "scene"], kind="stable")
    sg = scs.copy()
    sg["recipe"] = sg["recipe"].where(sg["recipe"] != "", np.nan)
    sprops = sg.groupby("scene", sort=True)[["kcal_ok", "any_mass_suspect", "recipe"]].first().reindex(scenes)
    mrec = master.assign(_r=master.recipe).groupby("scene", sort=True)["_r"].first().reindex(scenes)
    recipe = sprops["recipe"].where(sprops["recipe"].notna(), mrec).fillna("").to_numpy(object)
    kcal_ok = sprops["kcal_ok"].to_numpy(float)
    if np.isnan(kcal_ok).any():
        tk_ok = np.bincount(item_scene, weights=(~(np.isfinite(tk) & (tk > 0))).astype(float), minlength=S) == 0
        kcal_ok = np.where(np.isnan(kcal_ok), tk_ok.astype(float), kcal_ok)
        warns.append("kcal_ok missing for some scenes: derived as 'every scored item has a positive true kcal'")
    ams_items = np.bincount(item_scene, weights=ms_item.astype(float), minlength=S) > 0
    ams_pub = sprops["any_mass_suspect"].to_numpy(float)
    if cfg.mass_suspect_source == "items":
        ams = ams_items.copy()
    else:
        ams = np.where(np.isnan(ams_pub), ams_items, ams_pub == 1.0).astype(bool)
    kcal_pop = (kcal_ok == 1.0) & ~ams
    fr = master.family_fresh.to_numpy(float)
    n_fresh = np.bincount(item_scene, weights=(fr == 1.0).astype(float), minlength=S)
    n_seen = np.bincount(item_scene, weights=(fr == 0.0).astype(float), minlength=S)
    n_unk = np.bincount(item_scene, weights=np.isnan(fr).astype(float), minlength=S)
    fam_status = np.where(n_unk > 0, "unknown", np.where(n_seen == 0, "fresh_only", np.where(n_fresh == 0, "seen_only", "mixed")))
    old = master.mesh_in_old_pool.to_numpy(float)
    any_old = np.bincount(item_scene, weights=(old == 1.0).astype(float), minlength=S) > 0
    old_unk = np.bincount(item_scene, weights=np.isnan(old).astype(float), minlength=S) > 0
    vs = master.volume_source.fillna("").to_numpy(object)
    has_repaired = np.bincount(item_scene, weights=(vs == "mesh_repaired_meshfix").astype(float), minlength=S) > 0
    vs_unk = np.bincount(item_scene, weights=(vs == "").astype(float), minlength=S) > 0
    idn = master.identity_exact.to_numpy(float)
    idn_s = pd.Series(idn).groupby(item_scene).first().reindex(range(S)).to_numpy(float)
    scene_tab = dict(scene=np.array(scenes, dtype=object), recipe=recipe, n_scored=n_scored, kcal_ok=kcal_ok == 1.0,
                     any_mass_suspect=ams, kcal_pop=kcal_pop, family_status=fam_status, any_old_mesh=any_old,
                     old_unknown=old_unk, has_repaired=has_repaired, vs_unknown=vs_unk, identity_exact=idn_s)

    # ---- per-arm arrays
    midx = pd.MultiIndex.from_arrays([master.scene.to_numpy(), master.gid.to_numpy()])
    tn = master.true_name.fillna("").to_numpy(object)
    cache = {}

    def _n(s):
        v = cache.get(s)
        if v is None:
            v = norm_name(s, cfg.name_norm)
            cache[s] = v
        return v

    have_names = "pred_name" in it0.columns and "true_name" in it0.columns
    exact_source = cfg.exact_source
    if exact_source == "recomputed" and not have_names:
        exact_source = "published"
        warns.append("pred_name / true_name columns absent: the published exact flag is used")
    have_price = "price" in it0.columns
    if not have_price:
        errors.append("rows_items has no 'price' column: the price level of M9 (primary level of H3 and H4) cannot be scored")
    if "mass_suspect" not in it0.columns and "any_mass_suspect" not in sc0.columns:
        errors.append("neither rows_items.mass_suspect nor rows_scenes.any_mass_suspect is present: the kcal population (3.4) is undefined")
    I, C = {}, {}
    synth_cells, crash_cells = [], []
    chk_acc = {k: [0, 0, 0.0, []] for k in ("ape", "signed", "exact", "k_ape", "missed_share", "kcal_pop", "n_scored",
                                           "tot_v_sgn", "tot_k_sgn", "leftover_v", "leftover_k", "n_items", "abs_v", "abs_k",
                                           "row_item_unique", "price_ge_exact", "crash_published", "crash_found_rows",
                                           "extra_vol_share", "kcal_pop_finite", "item_rows_absent")}

    def _acc(key, n, bad_mask, diff=None, ex=None):
        a = chk_acc[key]
        a[0] += int(n)
        a[1] += int(np.sum(bad_mask))
        if diff is not None and np.size(diff):
            d = np.asarray(diff, float)
            d = d[np.isfinite(d)]
            if d.size:
                a[2] = max(a[2], float(np.max(np.abs(d))))
        if ex:
            a[3].extend(ex[: max(0, 6 - len(a[3]))])

    kcal_pop_by_item = kcal_pop[item_scene]
    n_closed = 0
    for arm in arms:
        sub = it[it.arm == arm].set_index(["scene", "gid"])
        al = sub.reindex(midx) if len(sub) else pd.DataFrame(index=range(m), columns=sub.columns)
        present = np.asarray(midx.isin(sub.index)) if len(sub) else np.zeros(m, bool)
        ssub = sc[sc.arm == arm].set_index("scene")
        rows_present = np.array([s in ssub.index for s in scenes], dtype=bool)
        sal = ssub.reindex(scenes)
        items_scenes = set(sub.reset_index()["scene"]) if len(sub) else set()
        has_items = np.array([s in items_scenes for s in scenes], dtype=bool)
        synthetic = ~rows_present & ~has_items
        missing_row = ~rows_present & has_items
        if missing_row.any():
            errors.append(f"arm {arm}: {int(missing_row.sum())} scenes have item rows but no rows_scenes row")
        status = np.where(rows_present, sal["status"].fillna("").to_numpy(object), "pipeline_failure")
        bad_status = rows_present & ~np.isin(status, sorted(PRESENT_STATUS))
        if bad_status.any():
            errors.append(f"arm {arm}: unknown status {sorted(set(status[bad_status]))}")
        crash = (status == "pipeline_failure") | synthetic
        for i in np.flatnonzero(synthetic):
            synth_cells.append((arm, scenes[i]))
        for i in np.flatnonzero(crash):
            crash_cells.append((arm, scenes[i], str(status[i]), bool(synthetic[i])))
        crash_item = crash[item_scene]
        _acc("item_rows_absent", int((~crash_item).sum()), ~present & ~crash_item,
             ex=[f"{arm} {master.scene[i]}/{master.gid[i]}: no item row in a cell that is not a crash cell (scored as missed)"
                 for i in np.flatnonzero(~present & ~crash_item)])

        fpub = al["found"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        found = (np.nan_to_num(fpub, nan=0.0) == 1.0) & present & ~crash_item
        _acc("crash_found_rows", int(crash_item.sum()), crash_item & (np.nan_to_num(fpub, nan=0.0) == 1.0) & present)
        vhat_pub = al["V_hat"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        vh = np.where(found, vhat_pub, 0.0)
        badv = found & ~(np.isfinite(vh) & (vh >= 0))
        if badv.any():
            errors.append(f"arm {arm}: {int(badv.sum())} found rows without a usable V_hat")
        vh = np.where(np.isfinite(vh), vh, 0.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = vh / Vg
        ape = 100.0 * np.abs(ratio - 1.0)
        signed_all = 100.0 * (ratio - 1.0)
        ap = al["ape_pub"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        sp = al["signed_pub"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        kp = al["k_ape_pub"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        ape_rec, signed_rec = ape.copy(), signed_all.copy()
        if cfg.item_values == "published":          # diagnostic switch: the statistics read the published columns
            ape = np.where(found & np.isfinite(ap), ap, ape)
            signed_all = np.where(found & np.isfinite(sp), sp, signed_all)
        signed = np.where(found, signed_all, np.nan)
        pn = (al["pred_name"].fillna("").to_numpy(object) if len(sub) else np.full(m, "", dtype=object))
        exact_rec = np.array([bool(f) and p != "" and _n(p) == _n(t) for f, p, t in zip(found, pn, tn)], dtype=bool)
        ex_pub_raw = al["exact_pub"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        exact_pub = (np.nan_to_num(ex_pub_raw, nan=0.0) == 1.0) & found
        exact = exact_rec if exact_source == "recomputed" else exact_pub
        px_raw = al["price_pub"].to_numpy(float) if len(sub) else np.full(m, np.nan)
        price_pub = (np.nan_to_num(px_raw, nan=0.0) == 1.0) & found
        price = (price_pub | exact) & found if have_price else exact.copy()
        if have_price:
            n_closed += int((price & ~price_pub).sum())
        pk = np.where(found, np.nan_to_num(al["pred_kcal"].to_numpy(float) if len(sub) else np.full(m, np.nan), nan=0.0), 0.0)
        k_ape = np.full(m, np.nan)
        okt = np.isfinite(tk) & (tk > 0)
        k_ape[okt] = 100.0 * np.abs(pk[okt] / tk[okt] - 1.0)
        k_rec = k_ape.copy()
        if cfg.item_values == "published":
            k_ape = np.where(found & np.isfinite(kp) & np.isfinite(k_ape), kp, k_ape)
        kape_ok = ~ms_item & np.isfinite(k_ape)
        if cfg.item_kcal_scope == "kcal_pop":
            kape_ok &= kcal_pop_by_item
        k_ape_m = np.where(kape_ok, k_ape, np.nan)
        I[arm] = dict(
            found=found, found_f=found.astype(float), miss=(~found).astype(float), V_hat=vh, ape=ape,
            signed=signed, signed_all=signed_all, exact=exact.astype(float), price=price.astype(float),
            exact_rec=exact_rec.astype(float), exact_pub=exact_pub.astype(float),
            pred_kcal=pk, k_ape=k_ape_m, ape_le10=(ape <= APE_LE_THRESHOLD + cfg.tie_tol).astype(float),
            ape_cap=np.minimum(ape, APE_CAP), present=present)

        # -- published vs recomputed per-item columns (checks)
        msk = found & np.isfinite(ap)
        _acc("ape", msk.sum(), msk & (np.abs(ap - ape_rec) > 1e-6 * np.maximum(1.0, np.abs(ape_rec))), (ap - ape_rec)[msk],
             [f"{arm} {master.scene[i]}/{master.gid[i]}: pub {ap[i]:.6g} vs {ape_rec[i]:.6g}" for i in np.flatnonzero(msk & (np.abs(ap - ape_rec) > 1e-6 * np.maximum(1.0, np.abs(ape_rec))))])
        msk = found & np.isfinite(sp)
        badm = msk & (np.abs(sp - signed_rec) > 1e-6 * np.maximum(1.0, np.abs(signed_rec)))
        _acc("signed", msk.sum(), badm, (sp - signed_rec)[msk], [f"{arm} {master.scene[i]}/{master.gid[i]}" for i in np.flatnonzero(badm)])
        if have_names:
            msk = present & found & np.isfinite(ex_pub_raw)
            badm = msk & ((ex_pub_raw == 1.0) != exact_rec)
            _acc("exact", msk.sum(), badm,
                 ex=[f"{arm} {master.scene[i]}/{master.gid[i]}: true '{tn[i]}' pred '{pn[i]}' published {int(ex_pub_raw[i])} recomputed {int(exact_rec[i])}" for i in np.flatnonzero(badm)])
        msk = found & np.isfinite(kp) & np.isfinite(k_rec)
        badm = msk & (np.abs(kp - k_rec) > 1e-6 * np.maximum(1.0, np.abs(k_rec)))
        _acc("k_ape", msk.sum(), badm, (kp - k_rec)[msk], [f"{arm} {master.scene[i]}/{master.gid[i]}" for i in np.flatnonzero(badm)])
        if have_price:
            msk = found & np.isfinite(px_raw) & (exact_pub | exact)
            _acc("price_ge_exact", msk.sum(), msk & (px_raw != 1.0),
                 ex=[f"{arm} {master.scene[i]}/{master.gid[i]}: exact but price flag 0" for i in np.flatnonzero(msk & (px_raw != 1.0))])
        ri = al["row_item"].fillna("").to_numpy(object) if len(sub) else np.full(m, "", dtype=object)
        dfri = pd.DataFrame({"s": item_scene, "r": ri, "f": found})
        dfri = dfri[dfri.f & (dfri.r != "")]
        if len(dfri):
            dup = dfri.duplicated(["s", "r"], keep=False)
            _acc("row_item_unique", len(dfri), dup.to_numpy(), ex=[f"{arm} {scenes[s]} row_item {r}" for s, r in dfri[dup][["s", "r"]].values[:4]])

        # -- scene cells
        def _pub(col):
            return sal[col].to_numpy(float)
        extras = np.where(rows_present, _pub("extras"), np.nan)
        absorbed = np.where(rows_present, _pub("absorbed"), np.nan)
        n_items_pub = np.where(rows_present, _pub("n_items"), np.nan)
        tvape = np.where(rows_present, _pub("tot_v_ape"), np.nan)
        tvsgn = np.where(rows_present, _pub("tot_v_sgn"), np.nan)
        tkape = np.where(rows_present, _pub("tot_k_ape"), np.nan)
        tksgn = np.where(rows_present, _pub("tot_k_sgn"), np.nan)
        # 8.4 / 3.1 M2: a crash cell has total 0 -> APE 100, signed -100, kcal 0, no extras
        pub_ok = rows_present & crash
        _acc("crash_published", int(pub_ok.sum()),
             pub_ok & ~(np.isclose(np.nan_to_num(tvape, nan=100.0), 100.0) & np.isclose(np.nan_to_num(tkape, nan=100.0), 100.0)),
             ex=[f"{arm} {scenes[i]}: published tot_v_ape {tvape[i]} tot_k_ape {tkape[i]}" for i in np.flatnonzero(pub_ok)])
        extras = np.where(crash, 0.0, extras)
        absorbed = np.where(crash, 0.0, absorbed)
        tvape = np.where(crash, 100.0, tvape)
        tvsgn = np.where(crash, -100.0, tvsgn)
        tkape = np.where(crash, 100.0, tkape)
        tksgn = np.where(crash, -100.0, tksgn)
        kp_cells = kcal_pop & ~crash
        _acc("kcal_pop_finite", int(kp_cells.sum()), kp_cells & ~np.isfinite(tkape),
             ex=[f"{arm} {scenes[i]}: no per-plate kcal APE" for i in np.flatnonzero(kp_cells & ~np.isfinite(tkape))])
        # 8.4: a scene is never dropped from a denominator, so a cell that is not a crash cell must carry its numbers
        okc = ~crash & rows_present
        for what, bad_c in (("per-scan volume APE (tot_v_ape)", okc & ~np.isfinite(tvape)),
                            ("per-scan volume signed error (tot_v_sgn)", okc & ~np.isfinite(tvsgn)),
                            ("extras", okc & ~np.isfinite(extras)),
                            ("per-plate kcal APE (tot_k_ape) in a kcal_ok scene", okc & (kcal_ok == 1.0) & ~np.isfinite(tkape))):
            if bad_c.any():
                errors.append(f"arm {arm}: {int(bad_c.sum())} cells that are not crash cells lack the {what}, e.g. "
                              f"{[scenes[i] for i in np.flatnonzero(bad_c)[:3]]}")
        n_found = np.bincount(item_scene, weights=found.astype(float), minlength=S)
        n_missed = n_scored - n_found
        missed_share = np.divide(n_missed, n_scored, out=np.full(S, np.nan), where=n_scored > 0)
        msp = np.where(rows_present, _pub("missed_share_pub"), np.nan)
        msk = np.isfinite(msp) & ~crash
        _acc("missed_share", msk.sum(), msk & (np.abs(msp - missed_share) > 1e-9), (msp - missed_share)[msk])
        nsp = np.where(rows_present, _pub("n_scored_pub"), np.nan)
        msk = np.isfinite(nsp)
        _acc("n_scored", msk.sum(), msk & (nsp != n_scored), (nsp - n_scored)[msk])
        kpp = np.where(rows_present, _pub("kcal_pop_pub"), np.nan)
        msk = np.isfinite(kpp)
        _acc("kcal_pop", msk.sum(), msk & ((kpp == 1.0) != kcal_pop),
             ex=[f"{arm} {scenes[i]}: published {int(kpp[i])} recomputed {int(kcal_pop[i])}" for i in np.flatnonzero(msk & ((kpp == 1.0) != kcal_pop))])
        ok_cell = ~crash & rows_present
        msk = ok_cell & np.isfinite(tvape) & np.isfinite(tvsgn)
        _acc("abs_v", msk.sum(), msk & (np.abs(np.abs(tvsgn) - tvape) > 1e-6), (np.abs(tvsgn) - tvape)[msk])
        msk = ok_cell & np.isfinite(tkape) & np.isfinite(tksgn)
        _acc("abs_k", msk.sum(), msk & (np.abs(np.abs(tksgn) - tkape) > 1e-6), (np.abs(tksgn) - tkape)[msk])
        sum_vh = np.bincount(item_scene, weights=vh, minlength=S)
        sum_vg = np.bincount(item_scene, weights=Vg, minlength=S)
        noext = ok_cell & (extras == 0) & (absorbed == 0) & np.isfinite(tvsgn)
        with np.errstate(divide="ignore", invalid="ignore"):
            sgn_v = 100.0 * (sum_vh / sum_vg - 1.0)
        _acc("tot_v_sgn", noext.sum(), noext & (np.abs(sgn_v - tvsgn) > 1e-6 * np.maximum(1.0, np.abs(sgn_v))), (sgn_v - tvsgn)[noext],
             [f"{arm} {scenes[i]}: published {tvsgn[i]:.6g} vs rows {sgn_v[i]:.6g}" for i in np.flatnonzero(noext & (np.abs(sgn_v - tvsgn) > 1e-6 * np.maximum(1.0, np.abs(sgn_v))))])
        left_v = (1.0 + tvsgn / 100.0) * sum_vg - sum_vh
        msk = ok_cell & np.isfinite(left_v)
        _acc("leftover_v", msk.sum(), msk & (left_v < -1e-6 * np.maximum(1.0, sum_vg)), np.minimum(left_v[msk], 0.0),
             [f"{arm} {scenes[i]}: implied extras volume {left_v[i]:.6g}" for i in np.flatnonzero(msk & (left_v < -1e-6 * np.maximum(1.0, sum_vg)))])
        sum_pk = np.bincount(item_scene, weights=pk, minlength=S)
        sum_tk = np.bincount(item_scene, weights=np.where(np.isfinite(tk), tk, np.nan), minlength=S)
        noext_k = noext & np.isfinite(tksgn) & np.isfinite(sum_tk) & (sum_tk > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            sgn_k = 100.0 * (sum_pk / sum_tk - 1.0)
        _acc("tot_k_sgn", noext_k.sum(), noext_k & (np.abs(sgn_k - tksgn) > 1e-6 * np.maximum(1.0, np.abs(sgn_k))), (sgn_k - tksgn)[noext_k],
             [f"{arm} {scenes[i]}: published {tksgn[i]:.6g} vs rows {sgn_k[i]:.6g}" for i in np.flatnonzero(noext_k & (np.abs(sgn_k - tksgn) > 1e-6 * np.maximum(1.0, np.abs(sgn_k))))])
        left_k = (1.0 + tksgn / 100.0) * sum_tk - sum_pk
        msk = ok_cell & np.isfinite(left_k) & np.isfinite(sum_tk)
        _acc("leftover_k", msk.sum(), msk & (left_k < -1e-6 * np.maximum(1.0, sum_tk)), np.minimum(left_k[msk], 0.0),
             [f"{arm} {scenes[i]}: implied extras kcal {left_k[i]:.6g}" for i in np.flatnonzero(msk & (left_k < -1e-6 * np.maximum(1.0, sum_tk)))])
        msk = ok_cell & np.isfinite(n_items_pub) & np.isfinite(extras) & np.isfinite(absorbed)
        _acc("n_items", msk.sum(), msk & (np.abs(n_found + absorbed + extras - n_items_pub) > 0.5), (n_found + absorbed + extras - n_items_pub)[msk],
             [f"{arm} {scenes[i]}: n_items {n_items_pub[i]:.0f} vs found {n_found[i]:.0f} + absorbed {absorbed[i]:.0f} + extras {extras[i]:.0f}" for i in np.flatnonzero(msk & (np.abs(n_found + absorbed + extras - n_items_pub) > 0.5))])
        rate_e = np.divide(np.bincount(item_scene, weights=exact.astype(float), minlength=S), n_scored, out=np.full(S, np.nan), where=n_scored > 0)
        rate_p = np.divide(np.bincount(item_scene, weights=price.astype(float), minlength=S), n_scored, out=np.full(S, np.nan), where=n_scored > 0)
        # B9.2: extra_vol_share = volume of the extras / volume of every kept item.  Where no fragment was absorbed the
        # rows determine it: kept volume K = (1 + tot_v_sgn / 100) sum V_g, extras = K - sum of the row volumes.
        with np.errstate(divide="ignore", invalid="ignore"):
            kvol = (1.0 + tvsgn / 100.0) * sum_vg
            ev_der = np.where(ok_cell & np.isfinite(kvol) & (kvol > 0) & (absorbed == 0) & np.isfinite(extras),
                              np.where(extras == 0, 0.0, np.clip((kvol - sum_vh) / kvol, 0.0, 1.0)), np.nan)
        evs_pub = np.where(rows_present & ~crash, _pub("extra_vol_share"), np.nan)
        if has_extra_vol_share:
            msk = np.isfinite(evs_pub) & np.isfinite(ev_der)
            _acc("extra_vol_share", msk.sum(), msk & (np.abs(evs_pub - ev_der) > 1e-6), (evs_pub - ev_der)[msk],
                 [f"{arm} {scenes[i]}: published {evs_pub[i]:.6g} vs rows {ev_der[i]:.6g}" for i in np.flatnonzero(msk & (np.abs(evs_pub - ev_der) > 1e-6))])
            evs = evs_pub
        else:
            evs = ev_der
        C[arm] = dict(status=status, crash=crash, crash_f=crash.astype(float), synthetic=synthetic, extras=extras,
                      absorbed=absorbed, n_items_pub=n_items_pub, tot_v_ape=tvape, tot_v_sgn=tvsgn, tot_k_ape=tkape,
                      tot_k_sgn=tksgn, missed_share=missed_share, n_missed=n_missed, n_found=n_found,
                      runtime_s=np.where(rows_present, _pub("runtime_s"), np.nan),
                      rate_exact=rate_e, rate_price=rate_p, extra_vol_share=evs,
                      infra_rerun=(status == "infra_rerun_ok"),
                      refine_mode=np.where(rows_present, sal["refine_mode"].fillna("").to_numpy(object), ""),
                      carve_used=np.where(rows_present, sal["carve_used"].fillna("").to_numpy(object), ""),
                      refine_gain_all=np.where(rows_present, _pub("refine_gain_all"), np.nan),
                      refine_gain_obj=np.where(rows_present, _pub("refine_gain_obj"), np.nan))

    desc = {
        "ape": "published ape vs 100 abs(V_hat/V_g - 1) (found rows)",
        "signed": "published signed vs 100(V_hat/V_g - 1) (found rows)",
        "exact": "published exact flag vs norm_name(pred) == norm_name(true) recomputed from the names (found rows)",
        "k_ape": "published k_ape vs 100 abs(pred_kcal/true_kcal - 1) (found rows)",
        "price_ge_exact": "an item that is exact also carries price = 1 (3.3 M9: price = exact or ...)",
        "row_item_unique": "a kept item is the row of at most one GT item (row_item unique within arm and scene)",
        "missed_share": "published per-scene missed_share vs missed items / scored items",
        "kcal_pop": "published kcal_pop vs kcal_ok and not any_mass_suspect (3.4)",
        "n_scored": "published n_scored vs number of scored GT items of the scene",
        "tot_v_sgn": "published tot_v_sgn vs the rows (cells with no extras and no absorbed fragments only)",
        "tot_k_sgn": "published tot_k_sgn vs the rows (cells with no extras and no absorbed fragments only)",
        "leftover_v": "volume implied for extras + absorbed fragments by tot_v_sgn is not negative",
        "leftover_k": "kcal implied for extras + absorbed fragments by tot_k_sgn is not negative",
        "n_items": "n_items = found rows + absorbed fragments + extras",
        "abs_v": "tot_v_ape = abs(tot_v_sgn)", "abs_k": "tot_k_ape = abs(tot_k_sgn)",
        "crash_published": "published per-scan APE of a crash cell is 100 (8.4)",
        "crash_found_rows": "a crash cell has no found item rows (8.4)",
        "extra_vol_share": "published extra_vol_share vs the share implied by tot_v_sgn and the row volumes (cells without absorbed fragments)",
        "kcal_pop_finite": "every (arm, scene) cell of the kcal population has a per-plate kcal APE (3.4)",
        "item_rows_absent": "every scored GT item has a row in every arm that is not a crash cell (an absent row is scored as MISSED, 3.1 M2)",
    }
    for k, (n, bad, mx, ex) in chk_acc.items():
        if n == 0 and k in ("exact", "price_ge_exact", "extra_vol_share"):
            continue
        _chk(checks, k, desc[k], n, bad, maxdiff=mx, examples=ex)
    if have_price:
        _chk(checks, "price_closure", "rows whose price flag was set to 1 only because the exact flag is 1 (closure 'exact implies price')", int(m * len(arms)), n_closed)
    # convexity flag
    cp = master.convexity.to_numpy(float)
    cpub = it.groupby(["scene", "gid"], sort=False)["convex_pub"].first().reindex(midx).to_numpy(float)
    msk = np.isfinite(cp) & np.isfinite(cpub)
    _chk(checks, "convex", "published convex flag vs convexity >= 0.8411 (3.2 M8)", int(msk.sum()), int((msk & ((cpub == 1.0) != convex)).sum()))
    # scenes of rows_scenes with no scored items
    if no_item_scenes:
        warns.append(f"{len(no_item_scenes)} scenes have no scored GT item and are left out of every analysis: {no_item_scenes[:5]}")
    # crash_rows.csv vs rows_scenes
    if root.crash is not None and len(root.crash):
        cr_cells = set(zip(_str(root.crash, "arm"), _str(root.crash, "scene")))
        nonok = {(a, scenes[i]) for a in arms for i in range(S) if C[a]["status"][i] != "ok" and not C[a]["synthetic"][i]}
        bad_cr = sorted(nonok ^ cr_cells)
        if restrict_arms is None:
            _chk(checks, "crash_rows_csv", "cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8)",
                 len(nonok | cr_cells), len(bad_cr), examples=[f"{a} {s}" for a, s in bad_cr])
    elif root.crash is not None:
        nonok = [(a, scenes[i]) for a in arms for i in range(S) if C[a]["status"][i] != "ok"]
        _chk(checks, "crash_rows_csv", "cells with status != ok in rows_scenes equal the cells listed in crash_rows.csv (3.8)",
             len(nonok), len(nonok), examples=[f"{a} {s}" for a, s in nonok])

    T = Tables()
    T.root = root
    T.arms = arms
    T.scenes = scenes
    T.S = S
    T.m = m
    T.master = master
    T.item_scene = item_scene
    T.n_scored = n_scored
    T.scene_tab = scene_tab
    T.kcal_pop = kcal_pop
    T.kcal_ok = kcal_ok == 1.0
    T.convex = convex
    T.I, T.C = I, C
    T.errors, T.warns, T.checks = errors, warns, checks
    T.synth_cells = synth_cells
    T.crash_cells = crash_cells
    T.no_item_scenes = no_item_scenes
    T.dropped_variant = dropped_variant
    T.has_extra_vol_share = True
    T.extra_vol_share_source = "published" if has_extra_vol_share else "derived from the rows (cells without absorbed fragments)"
    T.exact_source = exact_source
    T.has_family = bool((master.family.fillna("") != "").any())
    T.has_fresh = bool(np.isfinite(fr).any())
    T.has_old = bool(np.isfinite(old).any())
    T.has_vsrc = bool((vs != "").any())
    T.has_identity = bool(np.isfinite(idn).any())
    T.has_recipe = bool((recipe != "").any())
    return T


# ======================================================================
# 4. Views (sets of clusters), the metric registry, paired contrasts
# ======================================================================
class View:
    """A set of scene clusters and the units (items / scenes) they hold."""

    def __init__(self, name, scene_idx, items, item_cl, n):
        self.name = name
        self.scene_idx = scene_idx      # indices into Tables.scenes (None for a family view)
        self.items = items              # indices into the master item table
        self.item_cl = item_cl          # cluster index (0..n-1) of every item of the view
        self.n = int(n)


def make_view(T, name, scene_mask=None, item_mask=None, drop_empty=True):
    """Clusters = the scenes of scene_mask (all scenes by default); with an item_mask the units are the items of
    the mask and, if drop_empty, only scenes holding at least one of them are clusters."""
    S = T.S
    smask = np.ones(S, bool) if scene_mask is None else np.asarray(scene_mask, bool).copy()
    if item_mask is not None and drop_empty:
        has = np.zeros(S, bool)
        sel = np.asarray(item_mask, bool)
        if sel.any():
            has[np.unique(T.item_scene[sel])] = True
        smask &= has
    sel_scenes = np.flatnonzero(smask)
    remap = np.full(S, -1, dtype=np.int64)
    remap[sel_scenes] = np.arange(len(sel_scenes))
    imask = smask[T.item_scene]
    if item_mask is not None:
        imask &= np.asarray(item_mask, bool)
    items = np.flatnonzero(imask)
    return View(name, sel_scenes, items, remap[T.item_scene[items]], len(sel_scenes))


def make_family_view(T, base):
    """B2: cluster = the food family of the item; the clusters hold the scored items of
    the view in every scene (the arms of a paired comparison are resampled jointly)."""
    fam = T.master.family.fillna("").to_numpy(object)[base.items]
    if len(fam) == 0 or (fam == "").all():
        return None
    uniq = sorted(set(fam))
    code = {f: i for i, f in enumerate(uniq)}
    cl = np.array([code[f] for f in fam], dtype=np.int64)
    return View(base.name + "/family-clustered", None, base.items, cl, len(uniq))


def metric_table(cfg):
    A, K = "all", "kcal_pop"
    M = {
        "vol_ape_median": dict(level="item", kind="median", f="ape", view=A, section="3.2 M5 / 3.6"),
        "signed_found_median": dict(level="item", kind="median", f="signed", view=A, section="3.2 M6 / 3.6"),
        "signed_all_median": dict(level="item", kind="median", f="signed_all", view=A, section="3.2 M6 (secondary)"),
        "ape_le10_share": dict(level="item", kind="mean", f="ape_le10", view=A, section="3.6"),
        "ape_capped_mean": dict(level="item", kind="mean", f="ape_cap", view=A, section="3.6"),
        "ape_p90": dict(level="item", kind="quantile", f="ape", q=0.9, view=A, section="3.6"),
        "missed_share_items": dict(level="item", kind="mean", f="miss", view=A, section="3.1 M2 / 3.6"),
        "rnri_exact": dict(level="item", kind="mean", f="exact", view=A, section="3.3 M9"),
        "rnri_price": dict(level="item", kind="mean", f="price", view=A, section="3.3 M9"),
        "name_acc_found_exact": dict(level="item", kind="ratio", f="exact", den="found_f", view=A, section="3.3 M9"),
        "name_acc_found_price": dict(level="item", kind="ratio", f="price", den="found_f", view=A, section="3.3 M9"),
        "kcal_item_ape_median": dict(level="item", kind="median", f="k_ape", view=A, section="3.4 (secondary)"),
        "kcal_item_ape_mean": dict(level="item", kind="mean", f="k_ape", view=A, section="3.4 (secondary)"),
        "scan_vol_ape_median": dict(level="scene", kind="median", f="tot_v_ape", view=A, section="3.2 M7 / 3.6"),
        "scan_vol_ape_mean": dict(level="scene", kind="mean", f="tot_v_ape", view=A, section="3.2 M7 / 3.6"),
        "kcal_scan_ape_median": dict(level="scene", kind="median", f="tot_k_ape", view=K, section="3.4 M10 / 3.6"),
        "kcal_scan_ape_mean": dict(level="scene", kind="mean", f="tot_k_ape", view=K, section="3.4 M10 / 3.6"),
        "kcal_scan_sgn_median": dict(level="scene", kind="median", f="tot_k_sgn", view=K, section="3.4 M10 / 3.6"),
        "extras_per_scene": dict(level="scene", kind="mean", f="extras", view=A, section="3.1 M2 / 3.6"),
        "missed_share_scenes": dict(level="scene", kind="mean", f="missed_share", view=A, section="3.1 M2 / 3.6"),
        "crash_share": dict(level="scene", kind="mean", f="crash_f", view=A, section="8.4 / 3.6"),
        "extra_volume_share_mean": dict(level="scene", kind="mean", f="extra_vol_share", view=A, section="B9.2"),
    }
    if cfg.rnri_basis == "scenes":
        M["rnri_exact"] = dict(level="scene", kind="mean", f="rate_exact", view=A, section="3.3 M9")
        M["rnri_price"] = dict(level="scene", kind="mean", f="rate_price", view=A, section="3.3 M9")
    return M


CONTRAST_METRICS = ["vol_ape_median", "signed_found_median", "signed_all_median", "rnri_exact", "rnri_price",
                    "missed_share_scenes", "missed_share_items", "extras_per_scene", "crash_share",
                    "scan_vol_ape_median", "kcal_scan_ape_median", "kcal_scan_sgn_median"]
INTERACTION_METRICS = ["vol_ape_median", "rnri_price", "rnri_exact", "scan_vol_ape_median", "kcal_scan_ape_median"]
FAMILY_METRICS = ["vol_ape_median", "rnri_price", "rnri_exact"]


class Res:
    __slots__ = ("point", "lo", "hi", "p", "n_units", "n_clusters")

    def __init__(self, point, lo, hi, p, n_units, n_clusters):
        self.point, self.lo, self.hi, self.p = point, lo, hi, p
        self.n_units, self.n_clusters = n_units, n_clusters


def compute(eng, T, view, mname, arms, cfg, M, common=True):
    """Point estimate and bootstrap distribution of one metric for each arm in `arms`,
    on the units common to all of them (3.5: 'median over the common units').  With
    common=False every arm keeps its own valid units (for example its own found items)."""
    spec = M[mname]
    lvl = spec["level"]
    if lvl == "item":
        idx, cl = view.items, view.item_cl
    else:
        if view.scene_idx is None:
            raise ValueError(f"{mname} is a scene-level metric; a family view holds items only")
        idx, cl = view.scene_idx, np.arange(view.n)
    x = {a: T.arr(lvl, a, spec["f"])[idx] for a in arms}
    den = {a: T.arr(lvl, a, spec["den"])[idx] for a in arms} if "den" in spec else None
    fin = {a: np.isfinite(x[a]) & (np.isfinite(den[a]) if den else True) for a in arms}
    if common:
        v = np.logical_and.reduce([fin[a] for a in arms])
        valid = {a: v for a in arms}
    else:
        valid = fin
    out = {}
    n_units, n_clusters = None, None
    # A09(b): only scenes holding a unit of the statistic are clusters; the cluster set is the union over the arms, so
    # that the arms of a paired statistic are always resampled jointly.  The unit of a ratio statistic is an item of its
    # denominator (a found item): a missed item (denominator 0) is no unit of it (sealed rows, S10 NAM8, after the freeze)
    if cfg.found_only_clusters == "nonempty":
        held = [valid[a] & (den[a] > 0) if den else valid[a] for a in arms]
        keep = np.unique(cl[np.logical_or.reduce(held)])
    else:
        keep = None
    for a in arms:
        va = valid[a]
        n = view.n
        cl_v = cl[va]
        if keep is not None:
            cl_v, n = np.searchsorted(keep, cl_v), len(keep)
        xa = x[a][va]
        da = den[a][va] if den else None
        pt = point_stat(spec["kind"], xa, da, spec.get("q"), cfg.pct_method)
        ds = eng.dist(spec["kind"], xa, cl_v, n, da, spec.get("q"), cfg.pct_method)
        out[a] = (pt, ds)
        if n_units is None:
            n_units, n_clusters = int(va.sum()), n
    return out, n_units, n_clusters


def single(eng, T, view, mname, arm, cfg, M):
    out, nu, nc = compute(eng, T, view, mname, [arm], cfg, M)
    pt, d = out[arm]
    lo, hi = percentile_ci(d)
    return Res(pt, lo, hi, float("nan"), nu, nc)


def contrast(eng, T, view, mname, arm_b, arm_a, cfg, M, common=True):
    """B - A on the common units; both arms resampled jointly by cluster (3.5)."""
    out, nu, nc = compute(eng, T, view, mname, [arm_b, arm_a], cfg, M, common=common)
    d = out[arm_b][1] - out[arm_a][1]
    lo, hi = percentile_ci(d)
    return Res(out[arm_b][0] - out[arm_a][0], lo, hi, boot_pvalue(d), nu, nc)


def interaction(eng, T, view, mname, pair1, pair2, cfg, M):
    """C8: (F - S) - (C - B) on the common units, all four arms resampled jointly."""
    (f, s), (c, b) = pair1, pair2
    out, nu, nc = compute(eng, T, view, mname, [f, s, c, b], cfg, M)
    pt = (out[f][0] - out[s][0]) - (out[c][0] - out[b][0])
    d = (out[f][1] - out[s][1]) - (out[c][1] - out[b][1])
    lo, hi = percentile_ci(d)
    return Res(pt, lo, hi, boot_pvalue(d), nu, nc)


# ======================================================================
# 5. The scoring: records for every registered quantity
# ======================================================================
class Recorder:
    def __init__(self):
        self.recs = []
        self._seen = {}

    def add(self, section, arm, subset, stat, value, lo=None, hi=None, n_scenes=None, n_items=None, note=None, **extra):
        qid = f"{section}|{arm}|{subset}|{stat}"
        k = self._seen.get(qid, 0)
        self._seen[qid] = k + 1
        if k:
            qid = f"{qid}#{k + 1}"
        r = dict(quantity_id=qid, section=section, arm_or_contrast=arm, subset=subset, statistic=stat,
                 value=value, ci_low=lo, ci_high=hi, n_scenes=n_scenes, n_items=n_items)
        if note:
            r["note"] = note
        if any(a in str(arm) for a in DIAGNOSTIC_ARMS):     # 2.1: GTM and ORN rows are diagnostics, labelled so in every table
            r["diagnostic"] = True
        r.update(extra)
        self.recs.append(r)
        return r


def _share(d, test):
    d = d[np.isfinite(d)]
    return float(np.mean(test(d))) if d.size else float("nan")


def refine_accepted(v):
    """B15 'refine_mode accepted': the text names no vocabulary.  Read as accepted: a value containing the word
    'accept' (case-insensitive) or beginning with 'refine'.  The validation rows (2026-12-04) publish exactly two
    values, 'refine' (the refinement was applied) and 'refused'; 'refused', 'none', 'skipped' and an empty value
    are not accepted."""
    s = str(v).strip().lower()
    return "accept" in s or s.startswith("refine")


def compare_decisions(rec, T, TM, notes, volume_tol_pct=2.0):
    """B15: how often the refinement / carve decisions and the item volumes of the masks-first run (family M)
    differ from the automatic order of the primary run.  Both roots are matched by (arm, scene) and (arm,
    scene, gid); only generic equality of the published decision columns is used."""
    arms = [a for a in T.arms if a in TM.arms]
    scenes = sorted(set(T.scenes) & set(TM.scenes))
    if not arms or not scenes:
        notes.append("B15 decision comparison not computed: no common arm / scene")
        return
    ip = {s: i for i, s in enumerate(T.scenes)}
    im = {s: i for i, s in enumerate(TM.scenes)}
    kp = {k: i for i, k in enumerate(zip(T.master.scene, T.master.gid))}
    km = {k: i for i, k in enumerate(zip(TM.master.scene, TM.master.gid))}
    sub = "primary vs masks-first (family M)"
    for arm in arms:
        a_rm = np.array([T.C[arm]["refine_mode"][ip[s]] for s in scenes], dtype=object)
        b_rm = np.array([TM.C[arm]["refine_mode"][im[s]] for s in scenes], dtype=object)
        a_cu = np.array([T.C[arm]["carve_used"][ip[s]] for s in scenes], dtype=object)
        b_cu = np.array([TM.C[arm]["carve_used"][im[s]] for s in scenes], dtype=object)
        have = (a_rm != "") & (b_rm != "")
        n = int(have.sum())
        if n == 0:
            notes.append(f"B15 {arm}: refine_mode is absent from the rows of one root")
        else:
            diff = have & (a_rm != b_rm)
            rec.add("B15", arm, sub, "refine_mode_differs_share", float(diff.sum()) / n, n_scenes=n,
                    note="scenes whose refine_mode differs between the automatic order and the masks-first order")
            rec.add("B15", arm, sub, "refine_mode_differs_count", float(diff.sum()), n_scenes=n)
            acc = lambda arr: np.array([refine_accepted(v) for v in arr])
            one = have & (acc(a_rm) != acc(b_rm))
            rec.add("B15", arm, sub, "refine_accepted_in_one_order_only_share", float(one.sum()) / n, n_scenes=n,
                    note="a refine_mode that counts as accepted ('accept' in it, or 'refine...') in exactly one of the two orders")
            trans = {}
            for x, y in zip(a_rm[have], b_rm[have]):
                trans[(x, y)] = trans.get((x, y), 0) + 1
            for (x, y), k in sorted(trans.items()):
                rec.add("B15", arm, "transition primary -> M", f"refine_mode {x} -> {y}", float(k), n_scenes=int(k))
        hv = (a_cu != "") & (b_cu != "")
        if hv.any():
            dc = hv & (a_cu != b_cu)
            rec.add("B15", arm, sub, "carve_used_differs_share", float(dc.sum()) / int(hv.sum()), n_scenes=int(hv.sum()),
                    note="carve-gate disagreement between the two orders")
        pairs = [(kp[k], km[k]) for k in kp if k in km]
        ia = np.array([p[0] for p in pairs], dtype=np.int64)
        ib = np.array([p[1] for p in pairs], dtype=np.int64)
        fa = T.I[arm]["found"][ia] & TM.I[arm]["found"][ib]
        if fa.any():
            va, vb = T.I[arm]["V_hat"][ia][fa], TM.I[arm]["V_hat"][ib][fa]
            with np.errstate(divide="ignore", invalid="ignore"):
                ch = np.abs(vb / va - 1.0) * 100.0 > volume_tol_pct
            rec.add("B15", arm, sub, "items_volume_changed_gt_2pct_share", float(np.mean(ch)), n_items=int(fa.sum()),
                    note="items found in both runs whose V_hat differs by more than 2 %")
            rec.add("B15", arm, sub, "items_volume_changed_gt_2pct_count", float(np.sum(ch)), n_items=int(fa.sum()))


def score_root(T, cfg, eng, variants=(), s9=None, extra_notes=None, mroot=None):
    """All registered quantities of one root.  Returns (records, summary)."""
    M = metric_table(cfg)
    MI = metric_table(Cfg(rnri_basis="items"))     # family clustering is item level
    rec = Recorder()
    arms = T.arms
    N = T.S
    under = N < MIN_N
    notes = list(extra_notes or [])
    V_all = make_view(T, "all")
    V_kcal = make_view(T, "kcal_pop", scene_mask=T.kcal_pop)
    views = {"all": V_all, "kcal_pop": V_kcal}
    fam_all = make_family_view(T, V_all) if (cfg.family and T.has_family) else None
    if cfg.family and fam_all is None:
        notes.append("family column empty: no family-clustered (B2) intervals")

    def vscene_items(view):
        return int(view.items.size)

    # ---------------------------------------------------------- 3.6 absolute
    ABS = {}
    for arm in arms:
        for mname, spec in M.items():
            if mname == "extra_volume_share_mean" and not T.has_extra_vol_share:
                continue
            view = views[spec["view"]]
            r = single(eng, T, view, mname, arm, cfg, M)
            ABS[(arm, mname)] = r
            n_items = r.n_units if spec["level"] == "item" else vscene_items(view)
            n_scenes = r.n_clusters if spec["level"] == "item" else r.n_units
            rec.add(spec["section"], arm, view.name, mname, r.point, r.lo, r.hi, n_scenes, n_items,
                    note=("source: " + T.extra_vol_share_source) if mname == "extra_volume_share_mean" else None)
        if fam_all is not None:
            r = single(eng, T, fam_all, "vol_ape_median", arm, cfg, MI)
            ABS[(arm, "vol_ape_median__family")] = r
            rec.add("B2", arm, fam_all.name, "vol_ape_median__family_clustered", r.point, r.lo, r.hi, r.n_clusters, r.n_units,
                    note="clusters = food families (B2); sensitivity, decides no label")
        C = T.C[arm]
        I = T.I[arm]
        rec.add("3.6", arm, "all", "n_scored_items", float(T.m), n_scenes=N, n_items=T.m)
        rec.add("3.6", arm, "all", "n_found_items", float(I["found"].sum()), n_scenes=N, n_items=T.m)
        rec.add("3.6", arm, "all", "n_missed_items", float(T.m - I["found"].sum()), n_scenes=N, n_items=T.m)
        ncrash = int(np.sum(C["crash"] & ~C["infra_rerun"]))
        rec.add("8.4 / 3.6", arm, "all", "crashed_scenes", float(ncrash), n_scenes=N, n_items=T.m,
                note="cells with status pipeline_failure plus cells absent from the rows (8.4, B9.3); infra_rerun_ok is not a crash")
        rec.add("8.4", arm, "all", "infra_rerun_ok_cells", float(np.sum(C["infra_rerun"])), n_scenes=N)
        rec.add("8.4", arm, "all", "cells_absent_from_rows", float(np.sum(C["synthetic"])), n_scenes=N,
                note="(arm, scene) cells with no rows at all, scored as crash cells")
        rt = C["runtime_s"][np.isfinite(C["runtime_s"])]
        rec.add("3.6", arm, "all", "runtime_mean_s", float(np.mean(rt)) if rt.size else float("nan"), n_scenes=int(rt.size))
        rec.add("3.6", arm, "all", "runtime_median_s", float(np.median(rt)) if rt.size else float("nan"), n_scenes=int(rt.size))
    rec.add("6.4", "list", "all", "N_scenes", float(N), n_scenes=N, n_items=T.m,
            note="scenes of the list with at least one scored GT item (B9.3)")
    rec.add("6.4", "list", "all", "UNDERPOWERED", "UNDERPOWERED" if under else "N >= 100", n_scenes=N)
    rec.add("6.4", "list", "kcal_pop", "N_scenes_kcal_population", float(V_kcal.n), n_scenes=V_kcal.n,
            note="kcal_ok and not any_mass_suspect (3.4)")
    rec.add("5 S7", "list", "kcal_ok", "N_scenes_kcal_ok", float(T.kcal_ok.sum()), n_scenes=int(T.kcal_ok.sum()))

    # ---------------------------------------------------------- 2.2 contrasts
    R, RF, PAIR = {}, {}, {}
    for cname, ab, aa, question in CONTRASTS:
        if ab not in arms or aa not in arms:
            notes.append(f"{cname} ({ab} - {aa}) not computed: arm absent")
            continue
        for mname in CONTRAST_METRICS:
            spec = M[mname]
            view = views[spec["view"]]
            r = contrast(eng, T, view, mname, ab, aa, cfg, M)
            R[(cname, mname)] = r
            n_items = r.n_units if spec["level"] == "item" else vscene_items(view)
            n_scenes = r.n_clusters if spec["level"] == "item" else r.n_units
            rec.add("2.2 / 3.5 " + cname, f"{cname}: {ab} - {aa}", view.name, mname + "_delta", r.point, r.lo, r.hi, n_scenes, n_items,
                    p_boot=r.p)
        r = contrast(eng, T, V_all, "signed_found_median", ab, aa, cfg, M, common=False)
        rec.add("2.2 / 3.5 " + cname, f"{cname}: {ab} - {aa}", "all", "signed_found_median_delta_ownset", r.point, r.lo, r.hi,
                r.n_clusters, r.n_units, p_boot=r.p,
                note="difference of each arm's OWN found-item median (alternative reading A08(b'): common units not required)")
        # paired item differences next to the difference of medians (3.5)
        d = T.I[ab]["ape"][V_all.items] - T.I[aa]["ape"][V_all.items]
        PAIR[cname] = dict(median=float(np.median(d)) if d.size else float("nan"),
                           improved=_share(d, lambda z: z < -cfg.tie_tol), worse=_share(d, lambda z: z > cfg.tie_tol),
                           tied=_share(d, lambda z: np.abs(z) <= cfg.tie_tol))
        lab = f"{cname}: {ab} - {aa}"
        rec.add("3.5 " + cname, lab, "all", "vol_ape_paired_item_diff_median", PAIR[cname]["median"], n_scenes=V_all.n, n_items=int(d.size),
                note="median of the paired item differences (not the difference of medians)")
        rec.add("3.5 " + cname, lab, "all", "share_items_improved", PAIR[cname]["improved"], n_scenes=V_all.n, n_items=int(d.size),
                note="share of items with APE(B) < APE(A)")
        rec.add("3.5 " + cname, lab, "all", "share_items_worse", PAIR[cname]["worse"], n_scenes=V_all.n, n_items=int(d.size),
                note="share of items with APE(B) > APE(A)")
        rec.add("3.5 " + cname, lab, "all", "share_items_tied", PAIR[cname]["tied"], n_scenes=V_all.n, n_items=int(d.size))
        if V_kcal.n:
            ds = T.C[ab]["tot_k_ape"][V_kcal.scene_idx] - T.C[aa]["tot_k_ape"][V_kcal.scene_idx]
            rec.add("3.5 " + cname, lab, "kcal_pop", "kcal_scan_ape_paired_diff_median", float(np.median(ds[np.isfinite(ds)])) if np.isfinite(ds).any() else float("nan"),
                    n_scenes=V_kcal.n, n_items=int(np.isfinite(ds).sum()))
            rec.add("3.5 " + cname, lab, "kcal_pop", "kcal_scan_share_scenes_improved", _share(ds, lambda z: z < -cfg.tie_tol), n_scenes=V_kcal.n)
            rec.add("3.5 " + cname, lab, "kcal_pop", "kcal_scan_share_scenes_worse", _share(ds, lambda z: z > cfg.tie_tol), n_scenes=V_kcal.n)
        if fam_all is not None:
            for mname in FAMILY_METRICS:
                r = contrast(eng, T, fam_all, mname, ab, aa, cfg, MI)
                RF[(cname, mname)] = r
                rec.add("B2 " + cname, lab, fam_all.name, mname + "_delta__family_clustered", r.point, r.lo, r.hi, r.n_clusters, r.n_units,
                        p_boot=r.p, note="clusters = food families (B2); sensitivity, decides no label")
    c8, p1, p2, q8 = INTERACTION
    if all(a in arms for a in p1 + p2):
        for mname in INTERACTION_METRICS:
            spec = M[mname]
            view = views[spec["view"]]
            r = interaction(eng, T, view, mname, p1, p2, cfg, M)
            R[(c8, mname)] = r
            n_items = r.n_units if spec["level"] == "item" else vscene_items(view)
            n_scenes = r.n_clusters if spec["level"] == "item" else r.n_units
            rec.add("2.2 / 3.5 C8", f"C8: ({p1[0]} - {p1[1]}) - ({p2[0]} - {p2[1]})", view.name, mname + "_interaction", r.point, r.lo, r.hi,
                    n_scenes, n_items, p_boot=r.p)
    else:
        notes.append("C8 (interaction) not computed: an arm is absent")

    # ---------------------------------------------------------- 4 hypotheses, 7 labels
    def got(c, m):
        return R.get((c, m))

    H = {}
    r1 = got("C1", "vol_ape_median")
    if r1 is not None:
        lab = label_h1(r1.lo, r1.hi, N, cfg.label_precedence)
        note = "below the 1-point threshold of docs/LOW_RING.md 0.9" if (lab == "SUPPORTED" and abs(r1.point) < SMALL_EFFECT_PTS) else None
        H["H1"] = dict(est=r1.point, lo=r1.lo, hi=r1.hi, label=lab, note=note, n_scenes=N, underpowered=under)
        rf1 = RF.get(("C1", "vol_ape_median"))
        if rf1 is not None:
            H["H1"]["family_lo"], H["H1"]["family_hi"] = rf1.lo, rf1.hi
            H["H1"]["family_label"] = label_h1(rf1.lo, rf1.hi, N, cfg.label_precedence)
            H["H1"]["sign_class"], H["H1"]["family_sign_class"] = sign_class(r1.lo, r1.hi), sign_class(rf1.lo, rf1.hi)
            H["H1"]["family_sign_disagrees"] = H["H1"]["sign_class"] != H["H1"]["family_sign_class"]
    else:
        H["H1"] = dict(label="NOT TESTED")

    sec_def = {  # id: (contrast, metric, direction, source label)
        "H2": ("C6", "vol_ape_median", -1),
        "H3a": ("C3", "rnri_price", +1),
        "H4": ("C7", "rnri_price", +1),
        "H5": ("C1", "kcal_scan_ape_median", -1),
    }
    pvals, tested = [], {}
    for hid in HOLM_FAMILY:
        c, mname, _ = sec_def[hid]
        r = got(c, mname)
        tested[hid] = r is not None
        pvals.append(r.p if (r is not None and np.isfinite(r.p)) else 1.0)
    adj = holm_adjust(pvals)
    for hid, p, pa in zip(HOLM_FAMILY, pvals, adj):
        c, mname, direction = sec_def[hid]
        r = got(c, mname)
        if r is None:
            H[hid] = dict(label="NOT TESTED", p_boot=1.0, p_holm=pa)
            continue
        lab = label_secondary(r.point, pa, direction, True)
        H[hid] = dict(est=r.point, lo=r.lo, hi=r.hi, p_boot=p, p_holm=pa, label=lab, contrast=c, metric=mname)
    for hid, c in (("H3a", "C3"), ("H4", "C7")):          # 3.3: exact is reported with equal prominence
        rx = got(c, "rnri_exact")
        if rx is not None and tested[hid]:
            H[hid]["exact_est"], H[hid]["exact_lo"], H[hid]["exact_hi"] = rx.point, rx.lo, rx.hi
    if tested["H4"]:
        rx = got("C7", "rnri_exact")
        if H["H4"]["label"] == "SUPPORTED" and np.isfinite(rx.hi) and rx.hi < 0:
            H["H4"]["label"] = "SUPPORTED WITH CAVEAT (exact reverses)"
    r3b = got("C3", "vol_ape_median")
    if r3b is not None:
        H["H3b"] = dict(est=r3b.point, lo=r3b.lo, hi=r3b.hi, label=label_h3b(r3b.hi))
    else:
        H["H3b"] = dict(label="NOT TESTED")

    def add_h(hid, stat, val, lo=None, hi=None, **kw):
        if hid == "H2":
            kw.setdefault("diagnostic", True)            # H2 reads the GTM diagnostic arms (2.1)
        if cfg.exploratory and "label" in stat:
            kw["note"] = ((kw.get("note") or "") + " [exploratory root: no label, B12]").strip()
        rec.add("4 / 7", hid, "all", stat, val, lo, hi, n_scenes=N, **kw)

    if "est" in H["H1"]:
        add_h("H1", "estimate_median_ape_diff", H["H1"]["est"], H["H1"]["lo"], H["H1"]["hi"], n_items=r1.n_units)
        add_h("H1", "ci_half_width", (H["H1"]["hi"] - H["H1"]["lo"]) / 2.0, note="(U - L) / 2, as quoted in appendix B6")
        if "family_lo" in H["H1"]:
            add_h("H1", "estimate_median_ape_diff__family_clustered", H["H1"]["est"], H["H1"]["family_lo"], H["H1"]["family_hi"])
            add_h("H1", "label__family_clustered", H["H1"]["family_label"])
    add_h("H1", "label", H["H1"]["label"], note=H["H1"].get("note"))
    for hid in HOLM_FAMILY:
        h = H[hid]
        if "est" in h:
            add_h(hid, "estimate", h["est"], h["lo"], h["hi"], note=f"{h['contrast']} {h['metric']}; unadjusted interval next to the adjusted p")
        add_h(hid, "p_boot", h["p_boot"])
        add_h(hid, "p_holm", h["p_holm"])
        add_h(hid, "label", h["label"])
    for hid in ("H3a", "H4"):
        if "exact_est" in H[hid]:
            add_h(hid, "estimate_exact_level", H[hid]["exact_est"], H[hid]["exact_lo"], H[hid]["exact_hi"],
                  note="RNRI-exact difference of the same contrast, unadjusted interval (exact is reported with equal prominence, 3.3)")
    if "est" in H["H3b"]:
        add_h("H3b", "estimate", H["H3b"]["est"], H["H3b"]["lo"], H["H3b"]["hi"], note="C3 median strict APE; upper bound vs +2.0")
    add_h("H3b", "label", H["H3b"]["label"])

    # ---------------------------------------------------------- 7.3 harm, 7.4 ships
    HARM = {}
    arm_c = {"FROZEN1": "C1", "CAP": "C2", "SEG": "C3"}
    for arm, c in arm_c.items():
        if (c, "vol_ape_median") not in R:
            continue
        mbasis = "missed_share_scenes" if cfg.missed_share_basis == "scenes" else "missed_share_items"

        def tri(m):
            r = R.get((c, m))
            return None if r is None else (r.point, r.lo, r.hi)

        cr = R.get((c, "crash_share"))
        flags = harm_flags(dict(vol=tri("vol_ape_median"), kcal=tri("kcal_scan_ape_median"), rnri=tri("rnri_price"),
                                missed=tri(mbasis), extras=tri("extras_per_scene"), crash=None if cr is None else cr.point))
        HARM[arm] = flags
        rec.add("7.3", arm, "all", "harm_flag_count", float(len(flags)), n_scenes=N,
                note="; ".join(flags) if flags else "none")
        rec.add("7.3", arm, "all", "harmful", "HARMFUL" if flags else "no harm flag", n_scenes=N)
    cands = {}
    if "CAP" in arms and "BASE" in arms and ("C2", "vol_ape_median") in R:
        r = R[("C2", "vol_ape_median")]
        cands["CAP"] = dict(admitted=admit_cap(r.hi, HARM.get("CAP")), median=ABS[("CAP", "vol_ape_median")].point)
    if "SEG" in arms and "BASE" in arms and ("C3", "vol_ape_median") in R:
        rk = R.get(("C3", "kcal_scan_ape_median"))
        cands["SEG"] = dict(admitted=admit_seg(H["H3a"]["label"], H["H3b"]["label"], None if rk is None else rk.hi, HARM.get("SEG")),
                            median=ABS[("SEG", "vol_ape_median")].point)
    ship, why = ship_decision(H["H1"]["label"], HARM.get("FROZEN1", []), cands)
    for arm, cdt in cands.items():
        rec.add("7.4", arm, "all", "admitted_by_component_rule", "admitted" if cdt["admitted"] else "not admitted", n_scenes=N)
    rec.add("7.4", "ship", "all", "ships", ship, n_scenes=N, note=why)

    # ---------------------------------------------------------- 5 sensitivity rows
    SENS = {}
    if cfg.sensitivity:
        try:
            _sensitivity(rec, eng, T, cfg, M, N, variants, s9, notes, SENS)
        except Exception as e:     # secondary rows must not cost the primary results of a run
            notes.append(f"section 5 rows FAILED: {type(e).__name__}: {e}")
            print(f"par_blindscore: section 5 rows FAILED: {type(e).__name__}: {e}", file=sys.stderr)
    if mroot is not None:
        try:
            compare_decisions(rec, T, mroot, notes)
        except Exception as e:
            notes.append(f"B15 decision comparison FAILED: {type(e).__name__}: {e}")
            print(f"par_blindscore: B15 decision comparison FAILED: {type(e).__name__}: {e}", file=sys.stderr)

    # B19.7: S11 (the bit-exact scenes) is the same single run; the report says so when its H1 contrast disagrees in sign
    s11_note = None
    s11 = SENS.get(("5 S11", "S11_identity_bit_exact_scenes", "vol_ape_median"))
    if s11 is not None and "est" in H["H1"] and np.isfinite(s11.point):
        s11_dis = bool(np.sign(s11.point) != np.sign(H["H1"]["est"]))
        H["H1"]["s11_est"], H["H1"]["s11_lo"], H["H1"]["s11_hi"] = s11.point, s11.lo, s11.hi
        H["H1"]["s11_sign_disagrees"] = s11_dis
        if s11_dis:
            s11_note = (f"the H1 contrast on the S11 bit-exact scenes ({s11.point:+.2f} [{s11.lo:+.2f}, {s11.hi:+.2f}]) "
                        f"disagrees in sign with the primary ({H['H1']['est']:+.2f})")
    summary = dict(H=H, harm=HARM, ship=ship, ship_reason=why, N=N, underpowered=under, notes=notes,
                   candidates={k: dict(v) for k, v in cands.items()}, pair=PAIR, exploratory=bool(cfg.exploratory),
                   s11_sign_note=s11_note)
    return rec.recs, summary


def _sensitivity(rec, eng, T, cfg, M, N, variants, s9, notes, SENS):
    base, froz = "BASE", "FROZEN1"
    if base not in T.arms or froz not in T.arms:
        notes.append("section 5 rows not computed: BASE or FROZEN1 absent")
        return
    master = T.master
    de = cfg.subset_clusters == "scenes_with_items"      # A25: clusters of an item-level subset

    def row(sec, subset, view, metric="vol_ape_median", tables=None, tag=""):
        tb = T if tables is None else tables
        if view.n == 0:
            notes.append(f"{sec} {subset}: empty subset")
            return
        spec = M[metric]
        lvl = spec["level"]
        for arm in (base, froz):
            r = single(eng, tb, view, metric, arm, cfg, M)
            n_items = r.n_units if lvl == "item" else int(view.items.size)
            n_sc = r.n_clusters if lvl == "item" else r.n_units
            rec.add(sec, arm + tag, subset, metric, r.point, r.lo, r.hi, n_sc, n_items)
        r = contrast(eng, tb, view, metric, froz, base, cfg, M)
        n_items = r.n_units if lvl == "item" else int(view.items.size)
        n_sc = r.n_clusters if lvl == "item" else r.n_units
        rec.add(sec, "C1: FROZEN1 - BASE" + tag, subset, metric + "_delta", r.point, r.lo, r.hi, n_sc, n_items, p_boot=r.p)
        SENS[(sec, subset, metric)] = r

    if T.has_fresh:
        fr = master.family_fresh.to_numpy(float)
        row("5 S3", "S3_fresh_families", make_view(T, "S3_fresh_families", item_mask=(fr == 1.0), drop_empty=de))
        row("5 S3", "S3_seen_families", make_view(T, "S3_seen_families", item_mask=(fr == 0.0), drop_empty=de))
        fs = T.scene_tab["family_status"]
        for st in ("fresh_only", "mixed", "seen_only", "unknown"):
            k = int(np.sum(fs == st))
            if k or st != "unknown":
                rec.add("5 S3", "list", "family_status=" + st, "n_scenes", float(k), n_scenes=k, note="counts only")
    else:
        notes.append("S3 not computed: family_fresh is empty in the rows")
    if cfg.s4_unknown == "exclude":
        if T.has_old:
            sm = (~T.scene_tab["any_old_mesh"]) & (~T.scene_tab["old_unknown"])
            row("5 S4", "S4_scenes_without_old_pool_mesh", make_view(T, "S4_scenes_without_old_pool_mesh", scene_mask=sm))
        else:
            notes.append("S4 not computed: mesh_in_old_pool is empty in the rows")
    else:
        # "scenes with no item whose manifest mesh_in_old_pool is true": an unset flag is not true (A28)
        sm = ~T.scene_tab["any_old_mesh"]
        row("5 S4", "S4_scenes_without_old_pool_mesh", make_view(T, "S4_scenes_without_old_pool_mesh", scene_mask=sm))
        if not T.has_old:
            notes.append("S4: mesh_in_old_pool is empty in the rows, so no scene has an item with the flag true and the row equals the primary rows")
    cv = master.convexity.to_numpy(float)
    fin = np.isfinite(cv)
    if fin.any():
        row("5 S5", "S5_convex_items", make_view(T, "S5_convex_items", item_mask=fin & (cv >= CONVEX_CUT), drop_empty=de))
        row("5 S5", "S5_concave_items", make_view(T, "S5_concave_items", item_mask=fin & (cv < CONVEX_CUT), drop_empty=de))
    rc = T.scene_tab["recipe"]
    for rv in sorted(set(rc) - {""}):
        row("5 S6", f"S6_recipe_{rv}", make_view(T, f"S6_recipe_{rv}", scene_mask=(rc == rv)))
    if T.kcal_ok.any():
        # 3.4: "the same metrics on all kcal_ok scenes are reported as a sensitivity row" (median per-plate APE is the
        # S7 statistic of section 5; the signed median and the mean are the other M10 summaries)
        v7 = make_view(T, "S7_kcal_ok_scenes_incl_mass_suspect", scene_mask=T.kcal_ok)
        for mt in ("kcal_scan_ape_median", "kcal_scan_sgn_median", "kcal_scan_ape_mean"):
            row("5 S7", "S7_kcal_ok_scenes_incl_mass_suspect", v7, metric=mt)
    if T.has_vsrc:
        hr = T.scene_tab["has_repaired"]
        ok = ~T.scene_tab["vs_unknown"]
        row("5 S8", "S8_scenes_with_repaired_mesh_item", make_view(T, "S8_scenes_with_repaired_mesh_item", scene_mask=hr & ok))
        row("5 S8", "S8_welded_only_scenes", make_view(T, "S8_welded_only_scenes", scene_mask=(~hr) & ok))
    else:
        notes.append("S8 not computed: volume_source is empty in the rows")
    if T.has_identity:
        ie = T.scene_tab["identity_exact"]
        row("5 S11", "S11_identity_bit_exact_scenes", make_view(T, "S11_identity_bit_exact_scenes", scene_mask=(ie == 1.0)))
        row("5 S11", "S11_identity_roundoff_only_scenes", make_view(T, "S11_identity_roundoff_only_scenes", scene_mask=(ie == 0.0)))
    else:
        notes.append("S11 not computed: identity_exact is empty / absent in the rows")
    # S1 / S2: sensor variants (extra roots)
    for vt in variants:
        sec = {"v3b_nom": "S1", "v3b_high": "S2"}.get(vt.root.variant, "S?")
        sec_l = f"5 {sec}"
        if vt.S == 0:
            notes.append(f"{sec} ({vt.root.variant}): no scene holds both BASE and FROZEN1")
            continue
        if vt.dropped_variant:
            notes.append(f"{sec} ({vt.root.variant}): {len(vt.dropped_variant)} scenes lack BASE or FROZEN1 and are left out")
        row(sec_l, f"{sec}_{vt.root.variant}_scenes_with_both_arms", make_view(vt, "all"), tables=vt, tag=f" [{vt.root.variant}]")
        same = np.isin(np.array(T.scenes, dtype=object), np.array(vt.scenes, dtype=object))
        row(sec_l, f"{sec}_iphone_v2_numbers_of_the_same_scenes", make_view(T, "same_scenes", scene_mask=same), tag=f" [{T.root.variant}]")
    # S9: BASE on the scenes left out only because of the T2 capture
    if s9 is not None:
        if base not in s9.arms or s9.S == 0:
            notes.append("S9 not computed: BASE absent from the S9 rows")
        else:
            x1 = s9.I[base]["ape"]
            x2 = T.I[base]["ape"]
            n1, n2 = s9.S, T.S
            c1, c2 = eng.two_sample_counts(n1, n2)
            d1 = eng.dist_order(x1, s9.item_scene, n1, counts=c1)
            d2 = eng.dist_order(x2, T.item_scene, n2, counts=c2)
            m1, m2 = float(np.median(x1)), float(np.median(x2))
            lo1, hi1 = percentile_ci(eng.dist_order(x1, s9.item_scene, n1))
            lo2, hi2 = percentile_ci(eng.dist_order(x2, T.item_scene, n2))
            rec.add("5 S9", base, "S9_excluded_scenes", "vol_ape_median", m1, lo1, hi1, n1, int(x1.size))
            rec.add("5 S9", base, "included_scenes", "vol_ape_median", m2, lo2, hi2, n2, int(x2.size))
            dd = d1 - d2
            lo, hi = percentile_ci(dd)
            rec.add("5 S9", "S9 - included: BASE", "S9_excluded_vs_included", "vol_ape_median_delta", m1 - m2, lo, hi, n1 + n2, int(x1.size + x2.size),
                    p_boot=boot_pvalue(dd), note="unpaired difference of medians, the two scene sets resampled independently")


# ======================================================================
# 6. Output: one JSON (flat list of records) and a markdown table
# ======================================================================
def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (int, np.integer)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        f = float(o)
        return None if (math.isnan(f) or math.isinf(f)) else f
    return o


def _fmt(stat, v, nd=None):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    f = float(v)
    if math.isnan(f):
        return "nan"
    if nd is None:
        small = any(k in stat for k in ("share", "rnri", "name_acc", "p_boot", "p_holm", "crash"))
        nd = 3 if small else 2
        if stat.startswith("p_") or stat.endswith("_p"):
            nd = 4
    return f"{f:.{nd}f}"


def _ci(stat, r):
    lo, hi = r.get("ci_low"), r.get("ci_high")
    if lo is None and hi is None:
        return ""
    return f"[{_fmt(stat, lo)}, {_fmt(stat, hi)}]"


def _esc(s):
    """A markdown table cell: no pipe, no line break."""
    return str(s).replace("|", "\\|").replace("\n", " ")


def build_markdown(meta, recs, summary):
    L = []
    w = L.append
    w("# par_blindscore: independent recomputation of the CONFIRM scoring")
    w("")
    w(f"Rows: `{meta['rows']}` (variant `{meta['variant']}`), label `{meta['label'] or '-'}`; seed {meta['seed']}, B = {meta['B']}; "
      f"N = {summary['N']} scenes, {meta['n_items']} scored GT items; "
      f"{'**UNDERPOWERED (N < 100, 6.4)**' if summary['underpowered'] else 'N >= 100'}.")
    w(f"Script sha256 `{meta['script_sha256'][:16]}`; switches in force: "
      + ", ".join(f"{k}={v}" for k, v in meta["switches"].items() if k not in ("seed", "boot")) + ".")
    w("")
    H = summary["H"]
    h1 = H.get("H1", {})
    if summary.get("exploratory"):
        w("**EXPLORATORY ROOT (B12 / B15 / S9): the labels below are not decisions, no label of section 7 is "
          "attached to this root and nothing in it changes a verdict.**")
        w("")
    if h1.get("family_sign_disagrees"):
        w(f"**The scene-clustered ({h1.get('sign_class')}) and the family-clustered ({h1.get('family_sign_class')}) "
          "interval of H1 disagree about its sign (B2).**")
        w("")
    if summary.get("s11_sign_note"):
        w("**" + summary["s11_sign_note"][0].upper() + summary["s11_sign_note"][1:] + " (B19.7).**")
        w("")
    w("## Hypotheses (section 4, labels of section 7)")
    w("")
    w("| id | estimate | 95 % CI (scene-clustered) | p boot | p Holm | exact-level estimate [CI] | label |")
    w("|---|---|---|---|---|---|---|")
    for hid in ("H1", "H2", "H3a", "H3b", "H4", "H5"):
        h = H.get(hid, {})
        est = _fmt("est", h.get("est")) if h.get("est") is not None else ""
        if hid in ("H3a", "H4") and h.get("est") is not None:
            est = _fmt("rnri", h["est"])
        ci = f"[{_fmt('est', h['lo'])}, {_fmt('est', h['hi'])}]" if h.get("lo") is not None else ""
        if hid in ("H3a", "H4") and h.get("lo") is not None:
            ci = f"[{_fmt('rnri', h['lo'])}, {_fmt('rnri', h['hi'])}]"
        ex = (f"{_fmt('rnri', h['exact_est'])} [{_fmt('rnri', h['exact_lo'])}, {_fmt('rnri', h['exact_hi'])}]"
              if h.get("exact_est") is not None else "")
        lab = h.get("label", "")
        if hid == "H1" and h.get("note"):
            lab += f" ({h['note']})"
        if hid == "H2":
            lab += " (GTM diagnostic arms)"
        if summary.get("exploratory"):
            lab = "no label (exploratory): " + lab
        w(f"| {hid} | {est} | {ci} | {_fmt('p_boot', h.get('p_boot'))} | {_fmt('p_holm', h.get('p_holm'))} | {ex} | {lab} |")
    if h1.get("family_lo") is not None:
        w("")
        w(f"H1 family-clustered interval (B2, sensitivity): [{_fmt('est', h1['family_lo'])}, {_fmt('est', h1['family_hi'])}] -> {h1['family_label']}.")
    w("")
    w("## Harm criteria (7.3) and what ships (7.4)")
    w("")
    for arm, fl in summary["harm"].items():
        w(f"* {arm} against BASE: {'HARMFUL: ' + '; '.join(fl) if fl else 'no harm flag'}")
    w(f"* Ships: **{summary['ship']}** ({summary['ship_reason']}).")
    for arm, c in summary.get("candidates", {}).items():
        w(f"* {arm}: {'admitted' if c['admitted'] else 'not admitted'} by the component rule (median strict APE {_fmt('x', c['median'])}).")
    w("")
    if summary["notes"]:
        w("## Notes")
        w("")
        for n in summary["notes"]:
            w(f"* {n}")
        w("")
    w("## Data checks (published derived columns against the recomputation)")
    w("")
    w("| check | description | n checked | n disagree | max abs diff |")
    w("|---|---|---|---|---|")
    for c in meta["checks"]:
        w(f"| {_esc(c['id'])} | {_esc(c['description'])} | {c['n_checked']} | {c['n_disagree']} | "
          f"{'' if c['max_abs_diff'] is None else format(c['max_abs_diff'], '.3g')} |")
    w("")
    if meta["cells_absent"]:
        w(f"Cells absent from the rows, scored as crash cells: {meta['cells_absent']}")
        w("")
    w("## All quantities")
    w("")
    w("| section | arm / contrast | subset | statistic | value | 95 % CI | n scenes | n items | note |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in recs:
        note = r.get("note", "") or ""
        if "p_boot" in r and r["p_boot"] is not None:
            note = (note + f" p_boot={_fmt('p_boot', r['p_boot'])}").strip()
        w(f"| {_esc(r['section'])} | {_esc(r['arm_or_contrast'])}{' (diagnostic)' if r.get('diagnostic') else ''} | "
          f"{_esc(r['subset'])} | {_esc(r['statistic'])} | "
          f"{_esc(_fmt(r['statistic'], r['value']))} | {_ci(r['statistic'], r)} | "
          f"{'' if r['n_scenes'] is None else int(r['n_scenes'])} | "
          f"{'' if r['n_items'] is None else int(r['n_items'])} | {_esc(note)} |")
    w("")
    w("## Ambiguities of the registered text and the switch that selects the alternative")
    w("")
    for a in AMBIGUITIES:
        w(f"* **{a['id']}** ({a['section']}): \"{a['quote']}\" -- readings: " + " / ".join(a["readings"])
          + f". Default: {a['default']}. Switch: {a['switch']}.")
    w("")
    return "\n".join(L)


def write_outputs(out_dir, meta, recs, summary, json_name="blind.json", md_name="blind.md"):
    os.makedirs(out_dir, exist_ok=True)
    payload = _clean(dict(meta=meta, summary=summary, records=recs))
    with open(os.path.join(out_dir, json_name), "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=False, allow_nan=False)
        fh.write("\n")
    with open(os.path.join(out_dir, md_name), "w") as fh:
        fh.write(build_markdown(_clean(meta), _clean(recs), _clean(summary)))
    return os.path.join(out_dir, json_name), os.path.join(out_dir, md_name)


def make_meta(a, cfg, root, T, label):
    here = os.path.abspath(__file__)
    return dict(
        tool="par_blindscore", spec="docs/CONFIRM_PREREG.md (sections 2-5, 6.4, 7, 8.4, appendix B)",
        script_sha256=_sha256(here), rows=a.rows, variant=root.variant, label=label,
        input_files=root.files, seed=cfg.seed, B=cfg.boot, switches=cfg.as_dict(),
        arms=T.arms, n_scenes=T.S, n_items=T.m, numpy=np.__version__, pandas=pd.__version__,
        checks=T.checks, warnings=T.warns,
        cells_absent=[f"{a_} {s}" for a_, s in T.synth_cells],
        crash_cells=[dict(arm=a_, scene=s, status=st, absent=ab) for a_, s, st, ab in T.crash_cells],
        scenes_without_scored_items=T.no_item_scenes,
        exact_source_used=T.exact_source, ambiguities=AMBIGUITIES)


# ======================================================================
# 7. Command line
# ======================================================================
def build_parser():
    ap = argparse.ArgumentParser(description="Blind second implementation of the CONFIRM scoring (docs/CONFIRM_PREREG.md).")
    ap.add_argument("--rows", required=True, help="row directory (rows_items.csv or items.csv, rows_scenes.csv, crash_rows.csv)")
    ap.add_argument("--out", required=True, help="output directory (blind.json, blind.md)")
    ap.add_argument("--seed", type=int, default=0, help="bootstrap seed (default 0, 3.5)")
    ap.add_argument("--boot", type=int, default=BOOT_B, help="bootstrap resamples (default 10000, 3.5)")
    ap.add_argument("--variant-rows", action="append", default=[], metavar="[NAME=]DIR",
                    help="row directory of a sensor-variant root (S1 / S2); repeatable; NAME overrides the variant column")
    ap.add_argument("--s9-rows", default=None, help="row directory of the S9 root (BASE alone on the scenes left out for the T2 capture)")
    ap.add_argument("--m-rows", default=None, help="row directory of the masks-first root (family M, B15): adds the decision-agreement rows")
    ap.add_argument("--label", default="", help="free label of the run (for example e2only, S10)")
    ap.add_argument("--exact-source", choices=["recomputed", "published"], default="recomputed")
    ap.add_argument("--name-norm", choices=["literal", "collapse"], default="literal")
    ap.add_argument("--rnri-basis", choices=["items", "scenes"], default="items")
    ap.add_argument("--missed-share-basis", choices=["scenes", "items"], default="scenes")
    ap.add_argument("--pct-method", choices=["linear", "lower", "higher", "nearest", "midpoint"], default="linear")
    ap.add_argument("--label-precedence", choices=["supported", "not_supported"], default="supported")
    ap.add_argument("--mass-suspect-source", choices=["published", "items"], default="published")
    ap.add_argument("--item-kcal-scope", choices=["items", "kcal_pop"], default="items")
    ap.add_argument("--found-only-clusters", choices=["all", "nonempty"], default="all")
    ap.add_argument("--item-values", choices=["recomputed", "published"], default="recomputed",
                    help="diagnostic: statistics read the published ape / signed / k_ape instead of the recomputed values")
    ap.add_argument("--subset-clusters", choices=["scenes_with_items", "all_scenes"], default="scenes_with_items",
                    help="clusters of an item-level subset row (S3, S5): scenes holding a subset item (default) or every scene of the list")
    ap.add_argument("--tie-tolerance", type=float, default=0.0, dest="tie_tol",
                    help="absolute tolerance (percent points) under which two APE values are tied and an APE counts as <= 10 "
                         "(default 0: strict floating point comparison; 1e-9 treats float noise as a tie)")
    ap.add_argument("--s4-unknown", choices=["not_true", "exclude"], default="not_true",
                    help="S4: a scene whose items carry no mesh_in_old_pool flag counts as 'no item with the flag true' (default) or is left out")
    ap.add_argument("--exploratory", action="store_true",
                    help="mark the run as an exploratory root (S10 e2only, family M, S9, a variant): labels are printed as 'no label' (B12)")
    ap.add_argument("--no-family", action="store_true", help="skip the family-clustered intervals (B2)")
    ap.add_argument("--no-sensitivity", action="store_true", help="skip the section 5 rows")
    ap.add_argument("--force", action="store_true", help="continue although a data assertion failed (the failures are listed in the output)")
    ap.add_argument("--json-name", default="blind.json")
    ap.add_argument("--md-name", default="blind.md")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    cfg = Cfg(seed=a.seed, boot=a.boot, exact_source=a.exact_source, name_norm=a.name_norm, rnri_basis=a.rnri_basis,
              missed_share_basis=a.missed_share_basis, pct_method=a.pct_method, label_precedence=a.label_precedence,
              mass_suspect_source=a.mass_suspect_source, item_kcal_scope=a.item_kcal_scope,
              found_only_clusters=a.found_only_clusters, item_values=a.item_values, subset_clusters=a.subset_clusters,
              tie_tol=a.tie_tol, s4_unknown=a.s4_unknown, exploratory=a.exploratory, family=not a.no_family,
              sensitivity=not a.no_sensitivity, force=a.force)
    try:
        root = Root(a.rows)
        T = build_tables(root, cfg)
        variants, s9 = [], None
        for spec in a.variant_rows:
            name, _, d = spec.partition("=") if "=" in spec else ("", "", spec)
            vroot = Root(d, variant=name or None)
            try:
                variants.append(build_tables(vroot, cfg, restrict_arms=("BASE", "FROZEN1")))
            except ScoreError as e:
                T.warns.append(f"variant root {d} skipped: {e}")
        if a.s9_rows:
            try:
                s9 = build_tables(Root(a.s9_rows), cfg, restrict_arms=("BASE",))
            except ScoreError as e:
                T.warns.append(f"S9 root {a.s9_rows} skipped: {e}")
        mroot = None
        if a.m_rows:
            try:
                mroot = build_tables(Root(a.m_rows), cfg)
            except ScoreError as e:
                T.warns.append(f"family M root {a.m_rows} skipped: {e}")
        errs = (list(T.errors) + [e for v in variants for e in v.errors] + (list(s9.errors) if s9 else [])
                + (list(mroot.errors) if mroot else []))
    except ScoreError as e:
        print(f"ASSERTION FAILED: {e}", file=sys.stderr)
        return 2
    if errs and not cfg.force:
        print("ASSERTION FAILED (nothing scored, no metric printed):", file=sys.stderr)
        for e in errs:
            print("  - " + e, file=sys.stderr)
        return 2
    eng = Engine(cfg.boot, cfg.seed)
    notes = [f"data assertion overridden by --force: {e}" for e in errs] + list(T.warns)
    recs, summary = score_root(T, cfg, eng, variants=variants, s9=s9, extra_notes=notes, mroot=mroot)
    meta = make_meta(a, cfg, root, T, a.label)
    jp, mp = write_outputs(a.out, meta, recs, summary, a.json_name, a.md_name)
    print(f"par_blindscore: {len(recs)} records -> {jp} , {mp}")
    if cfg.exploratory:
        print("  exploratory root (B12): no label is printed, none enters section 7")
    else:
        for hid in ("H1", "H2", "H3a", "H3b", "H4", "H5"):
            print(f"  {hid}: {summary['H'].get(hid, {}).get('label')}")
        print(f"  ships: {summary['ship']}  (N = {summary['N']}{', UNDERPOWERED' if summary['underpowered'] else ''})")
    failed = [n for n in summary["notes"] if n.startswith(("section 5 rows FAILED", "B15 decision comparison FAILED"))]
    if failed:
        print("par_blindscore: SECONDARY ROWS FAILED (outputs written, exit status 3):", file=sys.stderr)
        for n in failed:
            print("  - " + n, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
