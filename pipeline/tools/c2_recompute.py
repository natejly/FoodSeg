#!/usr/bin/env python3
"""Independent recomputation of the second sealed plate test (CONFIRM-2): every published quantity of sections 2 to 5 and 7 of
/home/nate/data/foodseg_main/confirm2/CONFIRM2_PREREG_V3.md (with the planner's changes of 2026-12-07 for version 4, below) that can be computed from the PUBLISHED ROWS, computed from
the words of that text alone, and a comparison with what the arm scorer printed.

Written by a worker who has not read the arm scorer (`eval.c2_arms`) or its tests.  This program imports no scorer of the project (not `eval.frozen_score`, not `eval.c2_arms`) and no
module that the precedence paragraph of 1.2 names: numpy and pandas only.  Those modules are MIRRORED (written out again from the text and from their docstrings) and every quantity
says which mirror it depends on (field `mirrors` of recompute.json: boot = the draws of frozen_score.boot1/boot2, thin = eval.fullplates_thin, blend = eval.voldial_r2a.log_blend,
replay = the replay's rows).  The tests import the thin module and the blend and require bit equality with the mirrors.  A difference from the scorer in a quantity that carries a mirror is
a deviation of the recomputation, not a scorer bug (planner, 2026-12-07; `compare` prints the mirrors of every difference).  Where the text allows two readings this program implements one;
the other one is in /home/nate/data/foodseg_main/confirm2/RECOMPUTE_FINDINGS.md (READING R1, R2, ... below).

    python3 pipeline/tools/c2_recompute.py compute --roots roots.json --out DIR [--B 10000] [--B-family 1000000]
    python3 pipeline/tools/c2_recompute.py compare --recompute DIR/recompute.json --scorer summary_arms.json --mapping map.json --report report.json
    python3 pipeline/tools/c2_recompute.py names   --recompute DIR/recompute.json

ROOTS FILE (JSON): {"prior_table": ".../prior_table.csv", "roots": {"main": {"rows_items": ..., "rows_scenes": ..., "summary": ... (optional: the first scorer's summary.json, for the
stage-1 median check), "replay_rows": ... (optional), "replay_manifest": ... (optional, hashed only), "replay_root_tag": ... (optional filter)}, ...}}.  Relative paths are relative to
the roots file.

OUTPUT `recompute.json`: {"meta", "mirror_legend", "quantities": {NAME: {"value", "kind", "mirrors"}}, "unavailable"} plus `joined_<root>.csv` (one row per scored item with the volume and
error under every arithmetic arm) and `plates_<root>.csv` (one row per plate).

NAMES (stable).  NAME = `<scope>.<group>.<field>`; scope is a root (`main`, `rep2`, `rep3`, `v3b_nom`, `v3b_high`) or `test` (quantities that read several roots).
Arms: R0 (= FROZEN-1's published volume V_hat), CV, C2, C1, T2R0, T2C1 (= FROZEN-2), T2C2; chain arms keep their names (BASE, CAP, SEG, FROZEN1, NAM8, GTM_T0, ...).
  <root>.n.plates | scored_items | found_items | crash_plates | kept_items | kept_non_row_items | name_mismatch_items   counts
  <root>.s1.failed_plates | failed_plate_ids | fallback_items | fallback_item_ids | fallback_reasons | a1_rows | cv_fallback_rows | cv_equals_plane_rows |
            median_r0_recomputed | median_r0_published | median_r0_absdiff | verdict | words | limit_pass | limit_proceed | names_outside_table |
            alt_literal_flag_failed_plates | alt_cell_flag_failed_plates      (alt_*: the other readings R1, R2, counts only; words: "with k plates on the fallback" if the root PROCEEDS)
  <root>.abs.<arm>.<stat>   stat = n_items | median_ape.{point,lo,hi} | signed_found.{point,lo,hi} | missed_share | le10 | le20 | mean_ape | mean_ape_cap100 | p90 |
                            plate_median.{point,lo,hi} | plate_mean | plate_p90
  <root>.D1 .. D5, D7 .{n, n_scenes, point, lo, hi, p, B_eff, skipped}   (D4: the changed found items; n_scenes_part = scenes that hold one)
  <root>.S3.D2 | S3.D3 .{...}   family-clustered (n_scenes = number of family clusters), B as 3.5
  <root>.changed.n_items | n_scenes | ids
  <root>.F1.<X> | F3.<X> | F4.<X> .{n, point, lo, hi, p, status}   X in T2C1, C1, C2 (F1 and F4 on any root; F2 is F1 on v3b_nom: <root>=v3b_nom, F1)
  main.flag5.T2C1.{n_changed, n_worse, share_worse, applies, raised}
  test.H1.{point, lo, hi, label, below_1pt}   test.H1F.{lo, hi, label, n_families, B}
  test.HA1 .. HA5.{p_raw, p_adj, holm_rank, holm_threshold, label}   (HA5 needs the three captures: not in M1, marked)
  test.holm.{complete, order}     test.F2.<X>.status     test.words.<root>
  test.ship.{decision, route, blocked_by, admitted_C1, admitted_C2}
KINDS and the tolerances of `compare` (planner, 2026-12-07): count, label, text, bool, list, dict (counts, labels, flags, the ship decision): exact; point, share, p, interval_end:
relative 1e-9 (`--interval-rel` changes the interval ends only).  The draws are reproduced exactly (default_rng(0) afresh per statistic, `rng.integers(0, G, G)` once per replicate,
groups in sorted label order, np.median, np.percentile); on the development anchors 79 of the 90 numbers of the first sealed run's summary are bit-equal and 11 differ in the last bit
(at most 2.4e-16 relative; numpy 2.2.6 here, 2.5.3 on the cluster: not established as the cause), which is why numbers are compared at 1e-9 and not exactly.

Planner's changes of 2026-12-07 (version 4), all implemented: (1) R0 is the published volume (V_hat of a row item; a kept item that is no row: the replay's v_stock stands in for the
chain's run file, which is not among the published rows); an item on the fallback takes R0's value in every arm; the median of R0 is recomputed before any fallback.  (2) changed items
never include a fallback item; HA3 needs 20 changed found items from 8 scenes, flag 5 20 items and no scene minimum.  (3) stage-1 bands, with the words "with k plates on the fallback".
(4) family-clustered intervals (H1-F, B = 1e6; S3 for D2 and D3) use boot2's draws with the `family` of each scored item as the cluster label; H1-F is NOT TESTED when H1 is.
(5) capture rule and ship table: `capture_recommendation`; HA3 NOT TESTED and NOT SHOWN count as not REVERSED.  (6) mirrors per quantity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROGRAM = "c2_recompute"
VERSION = "M1 2026-12-07"
PRIOR_TABLE_SHA256 = "2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468"
THIN_MODULE_SHA256 = "f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd"
S2_NAMES = ("crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips")  # 2.2: the five names of class S2
W_PLANE = 0.75   # 2.2: C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve))
FLOOR_ML = 1.0   # F(v) = max(v, 1 mL)
SEED = 0
B_DEFAULT = 10_000
B_FAMILY = 1_000_000
CHUNK = 2000
S1_REL = 1e-6          # 3.7 stage 1: v_stock vs V_hat, the per-plate total
S1_MEDIAN_ABS = 1e-9   # 3.7 stage 1: median error of R0, percentage points, absolute
OK_STATUS = ("ok", "infra_rerun_ok")   # a cell is a crash row unless its status is one of these
ARMS = ("R0", "CV", "C2", "C1", "T2R0", "T2C1", "T2C2")
FLAG_ARMS = ("T2C1", "C1", "C2")
HA_NAMES = ("HA1", "HA2", "HA3", "HA4", "HA5")
MIN_CHANGED, MIN_CHANGED_SCENES = 20, 8   # 4.1 HA3 (20 items, 8 scenes), 7.3 flag 5 (20 items, no scene minimum)
VOL_BIG_ML = 80.0                          # 7.3 F3: 80 mL and above by true volume
ALPHA = 0.05
KINDS = ("count", "label", "text", "bool", "list", "point", "share", "p", "interval_end", "dict")
MIRROR_LEGEND = {"boot": "draws and order of frozen_score.boot1/boot2 (mirrored, not imported)", "thin": "eval.fullplates_thin: class S2, the cap T2 (mirrored, not imported; the tests import it and require bit equality)",
                 "blend": "eval.voldial_r2a.log_blend (mirrored, not imported; the tests require bit equality)", "replay": "the replay's rows (eval.plates_threevol), read as inputs"}
D_ARMS = {"D1": ("T2C1", "R0"), "D2": ("C1", "R0"), "D3": ("C2", "R0"), "D4": ("T2C1", "C1"), "D5": ("T2C1", "R0"), "D7": ("T2C2", "T2C1")}
HA_D = {"HA1": "D2", "HA2": "D3", "HA3": "D4", "HA4": "D5"}


# ------------------------------------------------------------------------------------------------------------------------------------ small helpers
def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def rel_close(a, b, rel) -> bool:
    """|a - b| <= rel * max(|a|, |b|); equal values (also 0 and 0) are close; NaN or infinity is never close unless equal."""
    a, b = float(a), float(b)
    if a == b:
        return True
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= rel * max(abs(a), abs(b))


def rel_close_arr(a, b, rel):
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return (a == b) | (np.isfinite(a) & np.isfinite(b) & (np.abs(a - b) <= rel * np.maximum(np.abs(a), np.abs(b))))


def as_bool(x):
    """A column of True/False (bool, 'True', 'true', 1) as a bool array; a missing value is False (a missing flag does not pass)."""
    s = pd.Series(x)
    if s.dtype == bool:
        return s.to_numpy()
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"]).to_numpy()


def norm_name(x) -> str:
    """The module's own match (eval.fullplates_thin.norm_name): as written, surrounding white space stripped, nothing else (no case folding, no plural folding)."""
    return x.strip() if isinstance(x, str) else ""


def mirrors_of(name, kind):
    """The mirrored modules a quantity depends on (planner, 2026-12-07, item 6): boot (the draws), thin (class S2 and the cap), blend (C1), replay (the replay's rows)."""
    parts = name.split(".")
    m = set()
    if kind in ("interval_end", "p") or parts[-1] in ("B_eff", "skipped", "status", "raised") or parts[0] == "test":
        m.add("boot")
    arms = set(a for a in ARMS if a in parts)
    for tok in parts:
        if tok in D_ARMS:
            arms |= set(D_ARMS[tok])
    if parts[0] == "test":
        tok = parts[1]
        if tok in ("H1", "H1F"):
            arms |= set(D_ARMS["D1"])
        elif tok in HA_D:
            arms |= set(D_ARMS[HA_D[tok]])
            if parts[-1] in ("p_adj", "holm_rank", "holm_threshold", "label"):
                for d in HA_D.values():
                    arms |= set(D_ARMS[d])
        elif tok in ("ship", "words", "holm"):
            for d in D_ARMS.values():
                arms |= set(d)
            arms |= {"T2C1", "C1", "C2"}
        elif tok == "F2" and len(parts) > 2:
            arms.add(parts[2])
    if parts[0] != "test" and len(parts) > 1 and parts[1] in ("changed", "flag5"):
        arms |= {"T2C1", "C1"}
    if parts[0] != "test" and len(parts) > 1 and parts[1] in ("F1", "F3", "F4", "S3") and len(parts) > 2:
        arms |= set(D_ARMS.get(parts[2], ())) if parts[1] == "S3" else {parts[2]}
    if any(a.startswith("T2") for a in arms):
        m.add("thin")
    if arms & {"C1", "T2C1", "T2C2"}:
        m.add("blend")
    no_replay = {"n.plates", "n.scored_items", "n.found_items", "n.crash_plates", "s1.limit_pass", "s1.limit_proceed", "s1.median_r0_recomputed", "s1.median_r0_published",
                 "s1.median_r0_absdiff"}       # published rows only: no replay row enters
    stage = parts[0] != "test" and len(parts) > 2 and parts[1] in ("s1", "n") and ".".join(parts[1:3]) not in no_replay
    if arms - {"R0"} or stage or ("R0" in arms and any(t.startswith("plate") for t in parts)):
        m.add("replay")
    if len(parts) > 2 and parts[1] == "s1" and parts[2] == "names_outside_table":
        m.add("thin")
    return m


# ------------------------------------------------------------------------------------------------------------------------------------ the arms (2.2)
def blend(v_plane, v_carve):
    """C1 (2.2): exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve)), F(v) = max(v, 1 mL)."""
    vp, vc = np.asarray(v_plane, float), np.asarray(v_carve, float)
    return np.exp(W_PLANE * np.log(np.maximum(vp, FLOOR_ML)) + (1.0 - W_PLANE) * np.log(np.maximum(vc, FLOOR_ML)))


def t2_cap(vx, area, height, in_class, t, H, L):
    """T2(X) (2.2): min(V_X, A t / 10) if the name is in S2 and h <= H and A <= L^2 / 100, else V_X (A cm^2; t, H, L, h mm).  Returns (volume, changed) with
    changed = the cap binds (A t / 10 < V_X, all three conditions holding).  A missing footprint or height leaves the item on V_X."""
    vx, area, height = np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float)
    with np.errstate(invalid="ignore"):
        cap = area * np.asarray(t, float) / 10.0
        size_ok = (height <= np.asarray(H, float)) & (area <= np.asarray(L, float) ** 2 / 100.0)
        use = np.asarray(in_class, bool) & size_ok & np.isfinite(cap)
        v = np.where(use, np.minimum(vx, cap), vx)
        changed = use & (cap < vx)
    return v, changed


def load_s2_class(path, check_sha=True):
    """(members, known): members = {name: (t, H, L)} of the five names of S2 with t, H, L the geometric means of the two models' typical thickness, piece height and
    piece length (the table's j1_/j2_ columns); known = every name of the table (a name outside it is counted and listed, 2.2)."""
    if check_sha and sha256_file(path) != PRIOR_TABLE_SHA256:
        raise SystemExit("REFUSED: the prior table is not the frozen one (sha256 differs from 1.2 item 3)")
    tab = pd.read_csv(path, dtype=str, keep_default_na=False)
    tab["_k"] = tab["name"].map(lambda x: x.strip())
    members = {}
    for nm in S2_NAMES:
        rows = tab[tab["_k"] == nm]
        if len(rows) != 1:
            raise SystemExit(f"REFUSED: name '{nm}' of class S2 is not exactly once in the prior table")
        r = rows.iloc[0]
        geo = lambda a, b: math.sqrt(float(a) * float(b))  # noqa: E731
        members[nm] = (geo(r["j1_thk_typ"], r["j2_thk_typ"]), geo(r["j1_height_mm"], r["j2_height_mm"]), geo(r["j1_dim_mm"], r["j2_dim_mm"]))
    return members, set(tab["_k"])


def lookup(names, members):
    """(in_class, t, H, L) arrays for the names (NaN where the name is in no class)."""
    n = len(names)
    cls, t, H, L = np.zeros(n, bool), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i, x in enumerate(names):
        hit = members.get(norm_name(x))
        if hit is not None:
            cls[i], t[i], H[i], L[i] = True, hit[0], hit[1], hit[2]
    return cls, t, H, L


def r0_volume(v_hat, v_stock):
    """R0 of a kept item that is a scored item's row (planner, item 1): the scorer's PUBLISHED volume V_hat; the replay's v_stock is only compared with it (stage 1)."""
    return v_hat


# ------------------------------------------------------------------------------------------------------------------------------------ metrics (M5, M7)
def item_error(vol, vg, found):
    """M5 strict error, percent: 100 |V / V_g - 1| for a found item; a missed item has volume 0 and error 100 (M2)."""
    vol, vg, found = np.asarray(vol, float), np.asarray(vg, float), np.asarray(found, bool)
    return np.where(found, 100.0 * np.abs(vol / vg - 1.0), 100.0)


def plate_total_error(total_vol, vg_total, crash):
    """M7: 100 |sum of volume over every kept item / sum of V_g over scored items - 1|; a failed run has total 0, error 100."""
    return 100.0 if crash else 100.0 * abs(total_vol / vg_total - 1.0)


# ------------------------------------------------------------------------------------------------------------------------------------ bootstrap (3.5)
def groups_of(labels):
    """Group ids in the sorted order of the distinct labels (as `sorted(set(labels))` of the first scorer), and their number."""
    lab = np.asarray(labels, dtype=object).tolist()
    uniq = sorted(set(lab))
    index = {u: i for i, u in enumerate(uniq)}
    return np.fromiter((index[x] for x in lab), dtype=np.int64, count=len(lab)), len(uniq)


def _counts_chunk(rng, G, m):
    """m replicates: row k = how often each group is drawn; the draws are m successive calls `rng.integers(0, G, G)` (one per replicate)."""
    draws = np.empty((m, G), dtype=np.int64)
    for k in range(m):
        draws[k] = rng.integers(0, G, G)
    flat = (draws + (np.arange(m, dtype=np.int64) * G)[:, None]).ravel()
    return np.bincount(flat, minlength=m * G).reshape(m, G)


def _sorted_by_value(vals, gid):
    order = np.argsort(vals, kind="stable")
    return vals[order], gid[order]


def _wmedian(sv, sg, C):
    """np.median of the multiset in which item i (sorted ascending by value) appears C[row, group of i] times; also the size of the multiset."""
    cum = np.cumsum(C[:, sg], axis=1)
    tot = cum[:, -1]
    k1, k2 = (tot - 1) // 2, tot // 2
    i1 = (cum > k1[:, None]).argmax(axis=1)
    i2 = (cum > k2[:, None]).argmax(axis=1)
    return (sv[i1] + sv[i2]) / 2.0, tot


def _finite(x, what):
    x = np.asarray(x, float)
    if not np.isfinite(x).all():
        raise ValueError(f"non-finite value in {what}")
    return x


def p_value(d, B_eff):
    """3.5: p = min(1, 2 (1 + min(#{d* <= 0}, #{d* >= 0})) / (B' + 1))."""
    return float(min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B_eff + 1)))


def boot_single(vals, labels, B=B_DEFAULT, chunk=CHUNK):
    """Scene-clustered percentile bootstrap of the median (3.5): (point, 2.5 and 97.5 percentiles)."""
    vals = _finite(vals, "boot_single")
    n = len(vals)
    if n == 0:
        return {"n": 0, "n_scenes": 0, "point": float("nan"), "lo": float("nan"), "hi": float("nan")}
    gid, G = groups_of(labels)
    sv, sg = _sorted_by_value(vals, gid)
    rng = np.random.default_rng(SEED)
    d = np.empty(B)
    for s in range(0, B, chunk):
        m = min(chunk, B - s)
        d[s:s + m] = _wmedian(sv, sg, _counts_chunk(rng, G, m))[0]
    return {"n": int(n), "n_scenes": int(G), "point": float(np.median(vals)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5))}


def boot_paired(a, b, labels, B=B_DEFAULT, mask=None, chunk=CHUNK):
    """Paired difference of medians a - b, both arms resampled jointly by label (3.5).  With `mask` (D4, F3): ALL labels are resampled, the two medians are taken over the masked items that
    the resample holds, a resample that holds none is skipped and counted, and the interval and the p-value use the draws that were not skipped (B')."""
    a, b = _finite(a, "boot_paired a"), _finite(b, "boot_paired b")
    gid, G = groups_of(labels)
    part = np.ones(len(a), bool) if mask is None else np.asarray(mask, bool)
    n = int(part.sum())
    nan = float("nan")
    res = {"n": n, "n_scenes": int(G), "n_scenes_part": int(len(set(gid[part].tolist()))), "point": nan, "lo": nan, "hi": nan, "p": nan, "B": int(B), "B_eff": 0, "skipped": int(B)}
    if n == 0:
        return res
    ap, bp, gp = a[part], b[part], gid[part]
    sa, ga = _sorted_by_value(ap, gp)
    sb, gb = _sorted_by_value(bp, gp)
    rng = np.random.default_rng(SEED)
    d, ok = np.empty(B), np.zeros(B, bool)
    for s in range(0, B, chunk):
        m = min(chunk, B - s)
        C = _counts_chunk(rng, G, m)
        ma, tot = _wmedian(sa, ga, C)
        mb, _ = _wmedian(sb, gb, C)
        d[s:s + m], ok[s:s + m] = ma - mb, tot > 0
    d = d[ok]
    res.update({"point": float(np.median(ap) - np.median(bp)), "B_eff": int(len(d)), "skipped": int(B - len(d))})
    if len(d):
        res.update({"lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": p_value(d, len(d))})
    return res


def naive_boot1(vals, labels, B):
    """The first scorer's boot1 written out (the reference for the tests): concatenate the drawn scenes, np.median."""
    vals = np.asarray(vals, float)
    lab = np.asarray(labels, object)
    g = [np.flatnonzero(lab == s) for s in sorted(set(lab.tolist()))]
    rng = np.random.default_rng(SEED)
    d = np.array([np.median(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)])
    return float(np.median(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def naive_boot2(a, b, labels, B, mask=None):
    """The first scorer's boot2 written out, with the skip convention of D4 and F3 when `mask` is given; returns (point, lo, hi, p, B_eff)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    lab = np.asarray(labels, object)
    part = np.ones(len(a), bool) if mask is None else np.asarray(mask, bool)
    g = [np.flatnonzero(lab == s) for s in sorted(set(lab.tolist()))]
    rng = np.random.default_rng(SEED)
    d = []
    for _ in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        idx = idx[part[idx]]
        if len(idx):
            d.append(np.median(a[idx]) - np.median(b[idx]))
    d = np.array(d)
    point = float(np.median(a[part]) - np.median(b[part]))
    if not len(d):
        return point, float("nan"), float("nan"), float("nan"), 0
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), p_value(d, len(d)), int(len(d))


# ------------------------------------------------------------------------------------------------------------------------------------ labels, Holm, flags, ship (4, 7)
def holm_adjust(ps):
    """4.1/3.5: Holm step-down on [(name, p), ...] in increasing order of p (equal p keep the listing order): p_adj(k) = min(1, max over j <= k of (m - j + 1) p_(j)).
    Returns {name: (p_adj, rank (1-based), threshold alpha / (m - rank + 1))}."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: (ps[i][1], i))
    run, out = 0.0, {}
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i][1]))
        out[ps[i][0]] = (run, r + 1, ALPHA / (m - r))
    return out


def label_h1(lo, hi):
    """7.1: SUPPORTED if U < 0; otherwise NOT SUPPORTED if L > -2.0; otherwise INCONCLUSIVE (applied in this order, on unrounded values)."""
    if hi < 0:
        return "SUPPORTED"
    if lo > -2.0:
        return "NOT SUPPORTED"
    return "INCONCLUSIVE"


def label_h1f(hi_f):
    """7.1b: SUPPORTED-F if U_F < 0, otherwise NOT SHOWN-F."""
    return "SUPPORTED-F" if hi_f < 0 else "NOT SHOWN-F"


def label_ha(point, p_adj, tested=True):
    """7.2: SUPPORTED if the adjusted p < 0.05 and the point estimate < 0; REVERSED if the adjusted p < 0.05 with the opposite sign; NOT SHOWN otherwise (an adjusted p of
    0.05 or more included); NOT TESTED when the hypothesis is not tested (HA3 below 20 changed found items or below 8 scenes that hold one)."""
    if not tested:
        return "NOT TESTED"
    if p_adj < ALPHA and point < 0:
        return "SUPPORTED"
    if p_adj < ALPHA and point > 0:
        return "REVERSED"
    return "NOT SHOWN"


def ha3_testable(n_changed, n_scenes_with_changed):
    """4.1 HA3: needs at least 20 changed found items from at least 8 scenes, otherwise NOT TESTED (it then enters Holm with p = 1)."""
    return bool(n_changed >= MIN_CHANGED and n_scenes_with_changed >= MIN_CHANGED_SCENES)


def label_r6(hi):
    """7.2: R6 SUPPORTED if U < 0, NOT SHOWN otherwise."""
    return "SUPPORTED" if hi < 0 else "NOT SHOWN"


def flag_status(lo):
    """7.3 flags 1 to 4: raised iff L > 0 on the paired comparison; a flag that cannot be evaluated (no interval) is 'not_evaluated' and counts as raised in 7.4."""
    if lo is None or not math.isfinite(lo):
        return "not_evaluated"
    return "raised" if lo > 0 else "ok"


def flag5(err_cap, err_nocap):
    """7.3 flag 5 on the changed found items: applies with at least 20 of them (no minimum number of scenes); raised if for MORE than 25 % of them the strict error under the arm
    exceeds that under the same arm without the cap by MORE than 10 percent points.  Returns n, n_worse, share_worse, applies, raised."""
    e1, e0 = np.asarray(err_cap, float), np.asarray(err_nocap, float)
    n = int(len(e1))
    n_worse = int(((e1 - e0) > 10.0).sum())
    share = n_worse / n if n else float("nan")
    applies = n >= MIN_CHANGED
    return {"n": n, "n_worse": n_worse, "share_worse": share, "applies": applies, "raised": bool(applies and share > 0.25)}


def ship_decision(h1_label, flags, ha1, ha2, ha3, point_c1, point_c2):
    """7.4.  `flags`: {X: {"F1": status, "F2": status, "F3": status, "F4": status, "F5": 'ok'|'raised'|'not_applicable'|'not_evaluated'}} for X in T2C1, C1, C2 (statuses as
    flag_status; a flag that is not evaluated counts as raised).  HA3 blocks only when REVERSED (NOT TESTED and NOT SHOWN are not REVERSED).
    Returns {decision, route, blocked_by, admitted_C1, admitted_C2}."""
    def bad(x, which):
        return [f for f in which if flags[x].get(f, "not_evaluated") in ("raised", "not_evaluated")]
    out = {"decision": None, "route": None, "blocked_by": [], "admitted_C1": False, "admitted_C2": False}
    if h1_label == "NOT TESTED":
        out.update(decision="NOT DECIDED (FROZEN-1 stays)", route="not tested")
        return out
    blockers = [f"{f} of T2C1" for f in bad("T2C1", ("F1", "F2", "F3", "F4", "F5"))]
    if ha3 == "REVERSED":
        blockers.append("HA3 REVERSED")
    if h1_label == "SUPPORTED" and not blockers:
        out.update(decision="FROZEN-2", route="H1")
        return out
    if h1_label == "SUPPORTED":
        out["blocked_by"] = blockers
    else:
        out["blocked_by"] = [f"H1 {h1_label}"]
    out["admitted_C1"] = bool(ha1 == "SUPPORTED" and not bad("C1", ("F1", "F2", "F3", "F4")))
    out["admitted_C2"] = bool(ha2 == "SUPPORTED" and not bad("C2", ("F1", "F2", "F3", "F4")))
    out["route"] = "component rule"
    if out["admitted_C1"] and out["admitted_C2"]:
        out["decision"] = "C2" if point_c2 < point_c1 else "C1"   # exact tie: C1
    elif out["admitted_C1"]:
        out["decision"] = "C1"
    elif out["admitted_C2"]:
        out["decision"] = "C2"
    else:
        out["decision"] = "FROZEN-1"
    return out


def capture_recommendation(decision, ha5_label, r6_label, d6t_lo_t2c1, d6t_lo_r0):
    """7.4 in the planner's wording of 2026-12-07: three captures are recommended iff HA5 is SUPPORTED when FROZEN-2 ships, or R6 is SUPPORTED when FROZEN-1 ships or H1 is NOT TESTED,
    and the interval of D6t of that arm (T2C1 resp. R0) does not lie wholly above 0 (not L > 0).  C1 and C2: no test is registered, none is recommended.
    Returns True, False, or None when a number that the rule needs is not evaluated."""
    if decision == "FROZEN-2":
        label, lo = ha5_label, d6t_lo_t2c1
    elif decision == "FROZEN-1" or str(decision).startswith("NOT DECIDED"):
        label, lo = r6_label, d6t_lo_r0
    else:
        return False
    if label is None or lo is None or not math.isfinite(lo):
        return None
    return bool(label == "SUPPORTED" and not lo > 0)


def stage1_verdict(n, failed, median_absdiff):
    """3.7: at most floor(0.02 n) failed plates and a median of R0 that agrees (<= 1e-9 absolute): PASS; from there to floor(0.10 n) with an agreeing median: PROCEEDS;
    more failed plates or a median that differs: NOT TESTED."""
    if median_absdiff is not None and median_absdiff > S1_MEDIAN_ABS:
        return "NOT TESTED"
    if failed > n // 10:
        return "NOT TESTED"
    if failed > (2 * n) // 100:
        return "PROCEEDS"
    return "PASS"


def fallback_words(verdict, k):
    """3.7: every label, flag and ship decision computed from an arithmetic arm of a root that PROCEEDS carries the words 'with k plates on the fallback'."""
    return f"with {k} plates on the fallback" if verdict == "PROCEEDS" else ""


# ------------------------------------------------------------------------------------------------------------------------------------ the root: join, stage 1, fallback, arms
def prepare_replay(tv, members):
    """The replay rows with amendment A1 applied (empty v_plane, finite envelope not above 0: v_plane := v_env, counted), the forced-carve fallback (CV := v_plane), the row flags and the
    volume of every arm that does not depend on R0 (R0 and T2(R0) are set in build_root, where the published V_hat is known)."""
    k = tv.copy().reset_index(drop=True)
    for c in ("v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm"):
        k[c] = pd.to_numeric(k[c], errors="coerce")
    k["chain_item_id"] = k["chain_item_id"].astype(int)
    k["scene"] = k["scene"].astype(str)
    a1 = (k["v_plane"].isna() & np.isfinite(k["v_env"]) & (k["v_env"] <= 0)).to_numpy()
    k.loc[a1, "v_plane"] = k.loc[a1, "v_env"]
    k["a1"] = a1
    cv_fb = (~as_bool(k["carve_available"])) | ~np.isfinite(k["v_carve"].to_numpy(float))
    k["cv_fallback"] = cv_fb
    k["v_carve_eff"] = np.where(cv_fb, k["v_plane"], k["v_carve"])
    ok_status = ((k["row_status"].astype(str) == "ok") & (k["cell_status"].astype(str) == "ok")).to_numpy()
    idp = as_bool(k["identity_pass"])
    other = as_bool(k["inputs_ok"]) & as_bool(k["geom_equal"]) & ~as_bool(k["identity_conflict"])
    ref = np.where((k["gate_path"].astype(str) == "plane").to_numpy(), k["v_plane"].to_numpy(float), k["v_carve"].to_numpy(float))
    chain_ok = rel_close_arr(k["v_stock"], ref, S1_REL)
    finite = np.isfinite(k["v_stock"].to_numpy(float)) & np.isfinite(k["v_plane"].to_numpy(float)) & np.isfinite(k["v_carve_eff"].to_numpy(float))
    k["row_pass"] = ok_status & finite & (idp | (a1 & other & chain_ok))         # READING R2 (A1 rows pass on their other flags)
    k["row_pass_literal"] = ok_status & finite & idp                              # READING R2, other: the row's identity_pass as written
    k["row_pass_cell"] = k["row_pass"].to_numpy() & as_bool(k["cell_identity_ok"])  # READING R1, other: the cell's flag as well
    names = [norm_name(x) for x in k["item_name"]]
    k["name"] = names
    cls, t, H, L = lookup(names, members)
    k["cls"], k["t_mm"], k["H_mm"], k["L_mm"] = cls, t, H, L
    area, hgt = k["footprint_cm2"].to_numpy(float), k["height_med_mm"].to_numpy(float)   # READING R4: height_med_mm
    vc, vp = k["v_carve_eff"].to_numpy(float), k["v_plane"].to_numpy(float)
    vol = {"CV": vc, "C2": vp, "C1": blend(vp, vc)}
    changed = {}
    for x in ("C2", "C1"):
        vol["T2" + x], changed[x] = t2_cap(vol[x], area, hgt, cls, t, H, L)
    for a, v in vol.items():
        k["vol_" + a] = v
    k["changed_C1"], k["changed_C2"] = changed["C1"], changed["C2"]
    return k


def build_root(items_all, scenes_all, tv, members, known, published_median=None):
    """Join the first scorer's rows of arm FROZEN1 with the replay rows and apply stage 1 (3.7) and the fallback (2.2).  Returns a dict with the scored-item table `items`
    (volume and error under every arm), the plate table `plates` and the stage-1 numbers `s1`."""
    it = items_all[items_all["arm"] == "FROZEN1"].copy()
    it["gid"] = it["gid"].astype(int)
    it["scene"] = it["scene"].astype(str)
    it = it.sort_values(["scene", "gid"]).reset_index(drop=True)
    sc = scenes_all[scenes_all["arm"] == "FROZEN1"].copy()
    sc["scene"] = sc["scene"].astype(str)
    sc = sc[sc["scene"].isin(set(it["scene"]))].sort_values("scene").reset_index(drop=True)   # N: plates with at least one scored item (6.4 of the first text)
    sc["crash"] = ~sc["status"].astype(str).isin(OK_STATUS)
    k = prepare_replay(tv, members)
    if k.duplicated(["scene", "chain_item_id"]).any():
        raise ValueError("duplicate (scene, chain_item_id) in the replay rows")
    nk, ni = len(k), len(it)
    vg, vhat, found = it["V_g"].to_numpy(float), it["V_hat"].to_numpy(float), (it["found"].to_numpy(int) == 1)
    row_item = pd.to_numeric(it["row_item"], errors="coerce").fillna(-1).astype(int).to_numpy()
    key_index = {(s, i): j for j, (s, i) in enumerate(zip(k["scene"], k["chain_item_id"]))}
    kidx, iidx = k.groupby("scene").indices, it.groupby("scene").indices
    v_stock, row_pass = k["v_stock"].to_numpy(float), k["row_pass"].to_numpy(bool)
    fb_row, reason_row = np.zeros(nk, bool), np.array([""] * nk, dtype=object)
    r0 = v_stock.copy()    # R0 of the kept items: V_hat for a row item (set below); the replay's v_stock for a kept item that is no row (the chain's run file is not among the published rows)
    item_row, item_fb, reason_item = np.full(ni, -1), np.zeros(ni, bool), np.array([""] * ni, dtype=object)
    plate_rec = []
    for _, p in sc.iterrows():
        s, ii = p["scene"], iidx[p["scene"]]
        kk = kidx.get(s, np.array([], dtype=int))
        vg_tot = float(vg[ii].sum())
        rec = {"scene": s, "crash": bool(p["crash"]), "vg_total": vg_tot, "tot_pub": float(p["tot_v_ape"]), "n_tv": int(len(kk)), "n_items": int(p["n_items"]),
               "state": "crash", "failed": False, "full_fb": False, "unseen": 0.0}
        if p["crash"]:
            plate_rec.append(rec)
            continue
        vs_sum = float(v_stock[kk].sum()) if len(kk) else 0.0
        total_fail = not rel_close(plate_total_error(vs_sum, vg_tot, False), rec["tot_pub"], S1_REL)
        too_many = len(kk) > rec["n_items"]
        full = bool(total_fail or too_many)
        why = "extra_rows" if too_many else "plate_total"
        for j in kk:
            if full:
                fb_row[j], reason_row[j] = True, why
            elif not row_pass[j]:
                fb_row[j], reason_row[j] = True, "replay_flag"
        for i in ii:
            if not found[i]:
                continue
            j = key_index.get((s, int(row_item[i])))
            if j is None:
                item_fb[i], reason_item[i] = True, "no_replay_row"
                continue
            item_row[i] = j
            r0[j] = r0_volume(vhat[i], v_stock[j])               # READING R3 (confirmed by the planner): R0 = published V_hat; the fallback takes R0's value in every arm
            if not full and row_pass[j] and not rel_close(v_stock[j], vhat[i], S1_REL):
                fb_row[j], reason_row[j] = True, "compare"
            item_fb[i], reason_item[i] = bool(fb_row[j]), str(reason_row[j])
        rec["full_fb"] = full
        rec["state"] = "full_fallback" if full else "ok"
        rec["failed"] = bool(full or fb_row[kk].any() or item_fb[ii].any() or len(kk) < rec["n_items"])
        if len(kk) < rec["n_items"] and not full:               # READING R8: the volume of kept items without a replay row is the published chain total minus the replay rows
            rec["unseen"] = vg_tot * (1.0 + float(p["tot_v_sgn"]) / 100.0) - vs_sum
        plate_rec.append(rec)
    plates = pd.DataFrame(plate_rec)
    area, hgt = k["footprint_cm2"].to_numpy(float), k["height_med_mm"].to_numpy(float)
    vol = {a: k["vol_" + a].to_numpy(float) for a in ("CV", "C2", "C1", "T2C1", "T2C2")}
    vol["R0"] = r0
    vol["T2R0"], _chg_r0 = t2_cap(r0, area, hgt, k["cls"].to_numpy(bool), k["t_mm"].to_numpy(float), k["H_mm"].to_numpy(float), k["L_mm"].to_numpy(float))
    vol_eff = {a: np.where(fb_row, r0, vol[a]) for a in ARMS}
    changed_row = {x: k["changed_" + x].to_numpy(bool) & ~fb_row for x in ("C2", "C1")}      # planner, item 2: a fallback item is never a changed item
    out = it[["scene", "gid", "family", "V_g", "found", "row_item", "V_hat"]].copy()
    out["name"] = ""
    has = item_row >= 0
    out.loc[has, "name"] = k["name"].to_numpy(object)[item_row[has]]
    out["fb"], out["fb_reason"] = item_fb, reason_item
    for a in ARMS:
        v = np.zeros(ni)
        v[has] = vol_eff[a][item_row[has]]
        v[found & ~has] = vhat[found & ~has]
        out["vol_" + a] = v
        out["err_" + a] = item_error(v, vg, found)
    out["found"] = found
    out["changed"] = False
    out.loc[has, "changed"] = changed_row["C1"][item_row[has]] & found[has]
    out["changed_C2"] = False
    out.loc[has, "changed_C2"] = changed_row["C2"][item_row[has]] & found[has]
    for a in ARMS:
        tot = np.empty(len(plates))
        for q, rec in enumerate(plate_rec):
            kk = kidx.get(rec["scene"], np.array([], dtype=int))
            if rec["crash"]:
                tot[q] = 100.0
            elif rec["full_fb"]:
                tot[q] = rec["tot_pub"]                           # every kept item takes R0's value: the chain's own total
            else:
                tot[q] = plate_total_error(float(vol_eff[a][kk].sum()) + rec["unseen"], rec["vg_total"], False)
        plates["tot_err_" + a] = tot
    # stage 1 numbers
    n_pl = len(plates)
    failed = plates["failed"].to_numpy(bool)
    fb_ids = [f"{out['scene'][i]}/g{int(out['gid'][i])}" for i in np.flatnonzero(item_fb)]
    nonrow = np.ones(nk, bool)
    nonrow[item_row[has]] = False
    fb_ids += [f"{k['scene'][j]}/k{int(k['chain_item_id'][j])}" for j in np.flatnonzero(fb_row & nonrow)]
    reasons = pd.Series(list(reason_item[item_fb]) + list(reason_row[fb_row & nonrow]), dtype=object).value_counts().to_dict()
    med = float(np.median(out["err_R0"]))          # R0 = published volumes: the median is the same before and after any fallback (planner, item 1)
    absdiff = None if published_median is None else abs(med - float(published_median))
    cv_equal = int(((k["v_carve_eff"] == k["v_plane"]) & ~k["cv_fallback"]).sum())
    alt_lit = alt_cell = 0
    for rec in plate_rec:
        if rec["crash"]:
            continue
        kk = kidx.get(rec["scene"], np.array([], dtype=int))
        if rec["failed"] or (len(kk) and not k["row_pass_literal"].to_numpy(bool)[kk].all()):
            alt_lit += 1
        if rec["failed"] or (len(kk) and not k["row_pass_cell"].to_numpy(bool)[kk].all()):
            alt_cell += 1
    unknown = {}
    for nm in k["name"]:
        if nm not in known:
            unknown[nm] = unknown.get(nm, 0) + 1
    pn = it["pred_name"].to_numpy(object) if "pred_name" in it.columns else None
    mism = 0 if pn is None else int(sum(1 for i in np.flatnonzero(has) if norm_name(pn[i]) != k["name"].iloc[item_row[i]]))
    verdict = stage1_verdict(n_pl, int(failed.sum()), absdiff)
    s1 = {"n_plates": int(n_pl), "failed_plates": int(failed.sum()), "failed_plate_ids": sorted(plates.loc[failed, "scene"].tolist()), "fallback_items": len(fb_ids),
          "fallback_item_ids": sorted(fb_ids), "fallback_reasons": {str(a): int(b) for a, b in reasons.items()}, "a1_rows": int(k["a1"].sum()),
          "cv_fallback_rows": int(k["cv_fallback"].sum()), "cv_equals_plane_rows": cv_equal, "median_r0_recomputed": med, "median_r0_published": published_median,
          "median_r0_absdiff": absdiff, "limit_pass": (2 * n_pl) // 100, "limit_proceed": n_pl // 10, "verdict": verdict, "words": fallback_words(verdict, int(failed.sum())),
          "names_outside_table": sorted(unknown.items()), "alt_literal_flag_failed_plates": int(alt_lit), "alt_cell_flag_failed_plates": int(alt_cell),
          "n_kept": int(nk), "n_kept_non_row": int(nonrow.sum()), "name_mismatch_items": mism}
    return {"items": out, "plates": plates, "s1": s1, "kept": k}


# ------------------------------------------------------------------------------------------------------------------------------------ absolute estimates (3.6)
def abs_estimates(err, signed, found, scenes, plate_err, plate_scenes, B):
    """3.6 for one arm: median strict error with interval, median signed error of found items with interval (READING R6: scenes drawn among those that hold a found item),
    missed share, share within 10 % and 20 %, mean error (READING R5: uncapped, and capped at 100), 90th percentile, per-plate total volume error."""
    err, found = np.asarray(err, float), np.asarray(found, bool)
    signed = np.asarray(signed, float)
    scenes = np.asarray(scenes, object)
    o = {"n_items": int(len(err)), "median_ape": boot_single(err, scenes, B), "signed_found": boot_single(signed[found], scenes[found], B),
         "missed_share": float(1 - found.mean()) if len(found) else float("nan"), "le10": float((err <= 10).mean()), "le20": float((err <= 20).mean()),
         "mean_ape": float(err.mean()), "mean_ape_cap100": float(np.minimum(err, 100).mean()), "p90": float(np.percentile(err, 90))}
    if plate_err is not None and len(plate_err):
        pe = np.asarray(plate_err, float)
        o["plate_median"] = boot_single(pe, np.asarray(plate_scenes, object), B)
        o["plate_mean"], o["plate_p90"] = float(pe.mean()), float(np.percentile(pe, 90))
    return o


# ------------------------------------------------------------------------------------------------------------------------------------ quantities
class Quantities:
    def __init__(self):
        self.q = {}

    def put(self, name, value, kind):
        if kind not in KINDS:
            raise ValueError(kind)
        if isinstance(value, (np.floating, float)):
            value = None if not math.isfinite(float(value)) else float(value)
        elif isinstance(value, (np.integer,)):
            value = int(value)
        elif isinstance(value, (np.bool_,)):
            value = bool(value)
        if name in self.q:
            raise ValueError(f"duplicate quantity name {name}")
        self.q[name] = {"value": value, "kind": kind, "mirrors": sorted(mirrors_of(name, kind))}

    def interval(self, prefix, r, keys=("point", "lo", "hi")):
        for kx in keys:
            self.put(f"{prefix}.{kx}", r[kx], "point" if kx == "point" else "interval_end")

    def contrast(self, prefix, r):
        for kx in ("n", "n_scenes", "B_eff", "skipped"):
            self.put(f"{prefix}.{kx}", r[kx], "count")
        if "n_scenes_part" in r:
            self.put(f"{prefix}.n_scenes_part", r["n_scenes_part"], "count")
        self.put(f"{prefix}.point", r["point"], "point")
        self.put(f"{prefix}.lo", r["lo"], "interval_end")
        self.put(f"{prefix}.hi", r["hi"], "interval_end")
        self.put(f"{prefix}.p", r["p"], "p")


def put_abs(Q, prefix, o):
    Q.put(f"{prefix}.n_items", o["n_items"], "count")
    Q.interval(f"{prefix}.median_ape", o["median_ape"])
    Q.interval(f"{prefix}.signed_found", o["signed_found"])
    for kx in ("missed_share", "le10", "le20"):
        Q.put(f"{prefix}.{kx}", o[kx], "share")
    for kx in ("mean_ape", "mean_ape_cap100", "p90"):
        Q.put(f"{prefix}.{kx}", o[kx], "point")
    if "plate_median" in o:
        Q.interval(f"{prefix}.plate_median", o["plate_median"])
        Q.put(f"{prefix}.plate_mean", o["plate_mean"], "point")
        Q.put(f"{prefix}.plate_p90", o["plate_p90"], "point")


def signed_error(vol, vg):
    return 100.0 * (np.asarray(vol, float) / np.asarray(vg, float) - 1.0)


def root_statistics(Q, root, R, B, family_clusters=False):
    """Absolute estimates of every arm, D1 to D5, D7, the changed items and the flag contrasts of one root (and S3 for D2 and D3 with family clusters); returns the statistics the
    decision reads."""
    it, pl = R["items"], R["plates"]
    sc_items = it["scene"].to_numpy(object)
    found = it["found"].to_numpy(bool)
    vg = it["V_g"].to_numpy(float)
    S = {}
    for a in ARMS:
        o = abs_estimates(it["err_" + a], np.where(found, signed_error(it["vol_" + a], vg), np.nan), found, sc_items, pl["tot_err_" + a], pl["scene"], B)
        put_abs(Q, f"{root}.abs.{a}", o)
    err = {a: it["err_" + a].to_numpy(float) for a in ARMS}
    pe = {a: pl["tot_err_" + a].to_numpy(float) for a in ARMS}
    pls = pl["scene"].to_numpy(object)
    for name in ("D1", "D2", "D3", "D7"):
        x, y = D_ARMS[name]
        S[name] = boot_paired(err[x], err[y], sc_items, B)
        Q.contrast(f"{root}.{name}", S[name])
    chg = it["changed"].to_numpy(bool)
    S["D4"] = boot_paired(err["T2C1"], err["C1"], sc_items, B, mask=chg)
    Q.contrast(f"{root}.D4", S["D4"])
    S["D5"] = boot_paired(pe["T2C1"], pe["R0"], pls, B)
    Q.contrast(f"{root}.D5", S["D5"])
    Q.put(f"{root}.changed.n_items", int(chg.sum()), "count")
    Q.put(f"{root}.changed.n_scenes", int(len(set(sc_items[chg].tolist()))), "count")
    Q.put(f"{root}.changed.ids", sorted(f"{s}/g{int(g)}" for s, g in zip(it["scene"][chg], it["gid"][chg])), "list")
    if family_clusters:
        fam = it["family"].astype(str).to_numpy(object)       # planner, item 4: the family of each scored item is the cluster label; clusters = families with a scored item
        for name in ("D2", "D3"):
            x, y = D_ARMS[name]
            S[("S3", name)] = boot_paired(err[x], err[y], fam, B)
            Q.contrast(f"{root}.S3.{name}", S[("S3", name)])
    big = vg >= VOL_BIG_ML
    for x in FLAG_ARMS:
        S[("F1", x)] = boot_paired(err[x], err["R0"], sc_items, B)
        S[("F3", x)] = boot_paired(err[x], err["R0"], sc_items, B, mask=big)
        S[("F4", x)] = boot_paired(pe[x], pe["R0"], pls, B)
        for f in ("F1", "F3", "F4"):
            r = S[(f, x)]
            Q.contrast(f"{root}.{f}.{x}", r)
            Q.put(f"{root}.{f}.{x}.status", flag_status(r["lo"]), "label")
    f5 = flag5(err["T2C1"][chg], err["C1"][chg])
    S["flag5"] = f5
    Q.put(f"{root}.flag5.T2C1.n_changed", f5["n"], "count")
    Q.put(f"{root}.flag5.T2C1.n_worse", f5["n_worse"], "count")
    Q.put(f"{root}.flag5.T2C1.share_worse", f5["share_worse"], "share")
    Q.put(f"{root}.flag5.T2C1.applies", f5["applies"], "bool")
    Q.put(f"{root}.flag5.T2C1.raised", f5["raised"], "bool")
    return S


def put_root_basics(Q, root, R):
    s1, it = R["s1"], R["items"]
    Q.put(f"{root}.n.plates", s1["n_plates"], "count")
    Q.put(f"{root}.n.scored_items", len(it), "count")
    Q.put(f"{root}.n.found_items", int(it["found"].sum()), "count")
    Q.put(f"{root}.n.crash_plates", int(R["plates"]["crash"].sum()), "count")
    Q.put(f"{root}.n.kept_items", s1["n_kept"], "count")
    Q.put(f"{root}.n.kept_non_row_items", s1["n_kept_non_row"], "count")
    Q.put(f"{root}.n.name_mismatch_items", s1["name_mismatch_items"], "count")
    kinds = {"failed_plates": "count", "failed_plate_ids": "list", "fallback_items": "count", "fallback_item_ids": "list", "fallback_reasons": "dict", "a1_rows": "count",
             "cv_fallback_rows": "count", "cv_equals_plane_rows": "count", "median_r0_recomputed": "point", "median_r0_published": "point", "median_r0_absdiff": "point",
             "verdict": "label", "words": "text", "limit_pass": "count", "limit_proceed": "count", "names_outside_table": "list", "alt_literal_flag_failed_plates": "count",
             "alt_cell_flag_failed_plates": "count"}
    for kx, kind in kinds.items():
        Q.put(f"{root}.s1.{kx}", s1[kx], kind)


def put_chain_abs(Q, root, items_all, scenes_all, B):
    """3.6 for the chain arms of a root from the first scorer's rows (the published `ape`, `signed`, `found`, `tot_v_ape`)."""
    for arm in sorted(items_all["arm"].unique()):
        ia = items_all[items_all["arm"] == arm].copy()
        ia["gid"] = ia["gid"].astype(int)
        ia = ia.sort_values(["scene", "gid"])
        sa = scenes_all[(scenes_all["arm"] == arm) & scenes_all["scene"].isin(set(ia["scene"]))].sort_values("scene")
        o = abs_estimates(ia["ape"], ia["signed"], ia["found"].to_numpy(int) == 1, ia["scene"].astype(str), sa["tot_v_ape"], sa["scene"].astype(str), B)
        put_abs(Q, f"{root}.abs.{arm}", o)


def decide_not_tested(Q):
    """Root `main` is NOT TESTED (stage 1): H1, H1-F, HA1 to HA5 and the ship decision are not decided (7.4)."""
    for h in ("H1", "H1F") + HA_NAMES:
        Q.put(f"test.{h}.label", "NOT TESTED", "label")
    for kx, v, kind in (("decision", "NOT DECIDED (FROZEN-1 stays)", "label"), ("route", "not tested", "label"), ("blocked_by", [], "list"), ("admitted_C1", False, "bool"),
                        ("admitted_C2", False, "bool")):
        Q.put(f"test.ship.{kx}", v, kind)


def decide(Q, roots_stats, roots_s1, B_family, fam_inputs):
    """H1, H1-F, HA1 to HA5 with Holm, the flags and the ship decision (4, 7) from the statistics of root `main` (and v3b_nom for F2)."""
    S = roots_stats["main"]
    d1 = S["D1"]
    h1 = label_h1(d1["lo"], d1["hi"])
    Q.interval("test.H1", d1)
    Q.put("test.H1.label", h1, "label")
    Q.put("test.H1.below_1pt", bool(h1 == "SUPPORTED" and abs(d1["point"]) < 1.0), "bool")
    if fam_inputs is not None:
        a, b, fam = fam_inputs
        rf = boot_paired(a, b, fam, B=B_family)          # planner, item 4: boot2's draws, the family of each scored item as the cluster label
        Q.put("test.H1F.lo", rf["lo"], "interval_end")
        Q.put("test.H1F.hi", rf["hi"], "interval_end")
        Q.put("test.H1F.n_families", rf["n_scenes"], "count")
        Q.put("test.H1F.B", B_family, "count")
        Q.put("test.H1F.label", label_h1f(rf["hi"]), "label")
    d4 = S["D4"]
    ha3_tested = ha3_testable(d4["n"], d4["n_scenes_part"])
    raw = {"HA1": S["D2"], "HA2": S["D3"], "HA3": S["D4"], "HA4": S["D5"], "HA5": None}
    ps = []
    for h in HA_NAMES:
        r = raw[h]
        p = 1.0 if (r is None or (h == "HA3" and not ha3_tested) or not math.isfinite(r["p"])) else r["p"]
        ps.append((h, p))
    adj = holm_adjust(ps)
    labels = {}
    for (h, p) in ps:
        r = raw[h]
        padj, rank, thr = adj[h]
        if r is None:
            labels[h] = "NOT COMPUTED (M1: needs the three captures)"
        else:
            labels[h] = label_ha(r["point"], padj, tested=(h != "HA3" or ha3_tested))
        Q.put(f"test.{h}.p_raw", p, "p")
        Q.put(f"test.{h}.p_adj", padj, "p")
        Q.put(f"test.{h}.holm_rank", rank, "count")
        Q.put(f"test.{h}.holm_threshold", thr, "point")
        Q.put(f"test.{h}.label", labels[h], "label")
    Q.put("test.holm.complete", False, "bool")
    Q.put("test.holm.order", [h for h, _ in sorted(ps, key=lambda t: (t[1], HA_NAMES.index(t[0])))], "list")
    for root, s1 in roots_s1.items():
        Q.put(f"test.words.{root}", s1["words"], "text")
    flags = {}
    v3 = roots_stats.get("v3b_nom")
    for x in FLAG_ARMS:
        f2 = flag_status(v3[("F1", x)]["lo"]) if v3 is not None else "not_evaluated"
        Q.put(f"test.F2.{x}.status", f2, "label")
        f5s = "not_applicable"
        if x == "T2C1":
            f5s = "not_applicable" if not S["flag5"]["applies"] else ("raised" if S["flag5"]["raised"] else "ok")
        flags[x] = {"F1": flag_status(S[("F1", x)]["lo"]), "F2": f2, "F3": flag_status(S[("F3", x)]["lo"]), "F4": flag_status(S[("F4", x)]["lo"]), "F5": f5s}
    ship = ship_decision(h1, flags, labels["HA1"], labels["HA2"], labels["HA3"], roots_stats["main_abs_point"]["C1"], roots_stats["main_abs_point"]["C2"])
    for kx, kind in (("decision", "label"), ("route", "label"), ("blocked_by", "list"), ("admitted_C1", "bool"), ("admitted_C2", "bool")):
        Q.put(f"test.ship.{kx}", ship[kx], kind)


# ------------------------------------------------------------------------------------------------------------------------------------ compute command
def _p(base: Path, x):
    x = Path(x)
    return x if x.is_absolute() else base / x


def compute(roots_file, out, B=B_DEFAULT, B_family=B_FAMILY, only=None):
    roots_file = Path(roots_file)
    Path(out).mkdir(parents=True, exist_ok=True)
    spec = json.loads(roots_file.read_text())
    base = roots_file.parent
    members, known = load_s2_class(_p(base, spec["prior_table"]), check_sha=spec.get("check_prior_sha", True))
    Q = Quantities()
    inputs, built, stats, s1s = {}, {}, {}, {}
    unavailable = {
        "calories (D8, D8e, S17, S18)": "need the chain's calories per item, path K and E inputs (true kcal and mass of the scored items, kcal cache): files beyond the published volume rows",
        "R0 of a kept item that is no row": "the chain's final run file is not among the published rows: the replay's v_stock stands in (checked only through the per-plate total of stage 1)",
        "consensus (D6, D6t, D9, HA5, R6, S12, S12b) and the capture recommendation": "need the rows of the repeat roots rep2 and rep3 (not in M1; capture_recommendation() exists and is tested)",
        "S3 for D6 and D9, S4 to S8, S11, S13 to S16, S19": "not in M1",
        "R1 to R5 (replication rows)": "need the first test's published hypothesis rows and the chain arms' rows (not in M1)",
    }
    for name, rs in spec["roots"].items():
        if only and name not in only:
            continue
        paths = {kx: _p(base, v) for kx, v in rs.items() if kx in ("rows_items", "rows_scenes", "summary", "replay_rows", "replay_manifest")}
        inputs[name] = {kx: sha256_file(v) for kx, v in paths.items()}
        items_all, scenes_all = pd.read_csv(paths["rows_items"]), pd.read_csv(paths["rows_scenes"])
        put_chain_abs(Q, name, items_all, scenes_all, B)
        if "replay_rows" not in paths:
            continue
        tv = pd.read_csv(paths["replay_rows"])
        if rs.get("replay_root_tag"):
            tv = tv[tv["root_tag"] == rs["replay_root_tag"]]
        pub = None
        if "summary" in paths:
            pub = json.loads(Path(paths["summary"]).read_text())["absolute"]["FROZEN1"]["median_ape"][0]
        R = build_root(items_all, scenes_all, tv, members, known, pub)
        built[name], s1s[name] = R, R["s1"]
        put_root_basics(Q, name, R)
        if R["s1"]["verdict"] == "NOT TESTED":
            continue
        stats[name] = root_statistics(Q, name, R, B, family_clusters=(name == "main"))
        R["items"].to_csv(Path(out) / f"joined_{name}.csv", index=False)
        R["plates"].to_csv(Path(out) / f"plates_{name}.csv", index=False)
    if "main" in stats:
        stats["main_abs_point"] = {a: float(np.median(built["main"]["items"]["err_" + a])) for a in ("C1", "C2")}
        it = built["main"]["items"]
        fam = (it["err_T2C1"].to_numpy(float), it["err_R0"].to_numpy(float), it["family"].astype(str).to_numpy(object))
        decide(Q, stats, s1s, B_family, fam if B_family else None)
    elif "main" in s1s:
        decide_not_tested(Q)
    meta = {"program": PROGRAM, "version": VERSION, "date": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "numpy": np.__version__, "pandas": pd.__version__, "B": B,
            "B_family": B_family, "seed": SEED, "prior_table_sha256": PRIOR_TABLE_SHA256, "program_sha256": sha256_file(__file__), "inputs_sha256": inputs,
            "roots_file": str(roots_file)}
    doc = {"meta": meta, "mirror_legend": MIRROR_LEGEND, "quantities": Q.q, "unavailable": unavailable}
    (Path(out) / "recompute.json").write_text(json.dumps(doc, indent=1, allow_nan=False))
    return doc


# ------------------------------------------------------------------------------------------------------------------------------------ compare command
def get_path(obj, path):
    """A dotted path (or a list of segments) into the scorer's JSON; integer segments index lists."""
    cur = obj
    for seg in (path.split(".") if isinstance(path, str) else path):
        if isinstance(cur, list):
            cur = cur[int(seg)]
        elif isinstance(cur, dict):
            cur = cur[seg]
        else:
            raise KeyError(path)
    return cur


def equal_value(kind, a, b, interval_rel=1e-9):
    if a is None or b is None:
        return a is None and b is None
    if kind in ("point", "share", "p"):
        return rel_close(a, b, 1e-9)       # planner, 2026-12-07: a number differs above 1e-9 relative; a count, label, flag or the ship decision at all
    if kind == "interval_end":
        return rel_close(a, b, interval_rel)
    return a == b


def compare(recompute, scorer, mapping, interval_rel=1e-9):
    """For EVERY quantity of the recomputation that the mapping places in the scorer's JSON: equal or different with both values; never stops at the first difference.
    Statuses: equal, different, missing_in_scorer (the mapped path does not exist), unmapped (no entry in the mapping: informational).  Every row carries the mirrors of the
    quantity: a difference in a quantity that carries a mirror is a deviation of the recomputation (listed as `class` deviation_candidate), not a scorer bug (planner, item 6)."""
    rows, counts = [], {"equal": 0, "different": 0, "missing_in_scorer": 0, "unmapped": 0}
    for name, rec in recompute["quantities"].items():
        mir = rec.get("mirrors", [])
        if not mapping.get(name):                 # a name that is not in the mapping, or mapped to null (an unfilled template), is unmapped
            counts["unmapped"] += 1
            rows.append({"name": name, "status": "unmapped", "mine": rec["value"], "mirrors": mir})
            continue
        try:
            theirs = get_path(scorer, mapping[name])
        except (KeyError, IndexError, ValueError, TypeError):
            counts["missing_in_scorer"] += 1
            rows.append({"name": name, "status": "missing_in_scorer", "mine": rec["value"], "path": mapping[name], "mirrors": mir})
            continue
        same = equal_value(rec["kind"], rec["value"], theirs, interval_rel)
        counts["equal" if same else "different"] += 1
        row = {"name": name, "status": "equal" if same else "different", "kind": rec["kind"], "mine": rec["value"], "scorer": theirs, "path": mapping[name], "mirrors": mir}
        if not same:
            row["class"] = "deviation_candidate" if mir else "scorer_bug_candidate"
        rows.append(row)
    unknown_map = sorted(set(mapping) - set(recompute["quantities"]))
    return {"counts": counts, "mapping_names_without_quantity": unknown_map, "rows": rows,
            "exit_code": 0 if counts["different"] == 0 and counts["missing_in_scorer"] == 0 and not unknown_map else 1}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compute")
    c.add_argument("--roots", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--B", type=int, default=B_DEFAULT)
    c.add_argument("--B-family", type=int, default=B_FAMILY)
    c.add_argument("--only", nargs="*")
    d = sub.add_parser("compare")
    d.add_argument("--recompute", required=True)
    d.add_argument("--scorer", required=True)
    d.add_argument("--mapping", required=True)
    d.add_argument("--report", required=True)
    d.add_argument("--interval-rel", type=float, default=1e-9)
    n = sub.add_parser("names")
    n.add_argument("--recompute", required=True)
    n.add_argument("--template", help="write a mapping template {name: null} to this file, to be filled in with the paths into the scorer's JSON")
    a = ap.parse_args(argv)
    if a.cmd == "compute":
        doc = compute(a.roots, a.out, a.B, a.B_family, a.only)
        q = doc["quantities"]
        print(f"{len(q)} quantities written to {a.out}/recompute.json")
        for nm in sorted(q):
            if nm.endswith(".verdict") or nm.startswith("test.") and nm.endswith((".label", ".decision")):
                print(f"  {nm} = {q[nm]['value']}")
        return 0
    if a.cmd == "names":
        qs = json.loads(Path(a.recompute).read_text())["quantities"]
        for nm, rec in qs.items():
            print(f"{nm}\t{rec['kind']}\t{','.join(rec.get('mirrors', []))}")
        if a.template:
            Path(a.template).write_text(json.dumps({nm: None for nm in qs}, indent=1))
        return 0
    rep = compare(json.loads(Path(a.recompute).read_text()), json.loads(Path(a.scorer).read_text()), json.loads(Path(a.mapping).read_text()), a.interval_rel)
    Path(a.report).write_text(json.dumps(rep, indent=1, allow_nan=False))
    print("compare:", rep["counts"], "mapping names without a quantity:", len(rep["mapping_names_without_quantity"]), "exit", rep["exit_code"])
    for r in [r for r in rep["rows"] if r["status"] in ("different", "missing_in_scorer")][:20]:
        print("  ", r["status"], r["name"], "mine", r["mine"], "scorer", r.get("scorer"), "mirrors", r["mirrors"])
    return rep["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
