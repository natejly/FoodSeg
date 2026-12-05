#!/usr/bin/env python3
"""Stage K6 of track PAR/kcal: shared helpers of the three analyses AFTER THE LOOK (docs/KCAL_STAGE.md amendment A3 and section 6).

Nothing frozen is changed and nothing is tuned: the statistics are the frozen scorer's own functions (pipeline/eval/par_kcal_heldout.py: cell_stats, paired_cell, share_draws,
coverage_stats, h1_cells, h3_cells, h4_true_volume), imported, not copied.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, a fresh
numpy.random.default_rng(20261205) per cell, the draws of a whole cell shared by every line and both arms of a pair (the convention of stages K3 and K4).
Run through the wrapper (PYTHONPATH = worktree and worktree/pipeline); the scripts k6_a.py, k6_c.py, k6_b.py import this module from their own directory.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

from eval import par_kcal_heldout as H
from eval import par_kcal_truth as T

ROOT = T.ROOT
RES = ROOT / "results" / "par_kcal"
HELD = RES / "heldout"
OUT = RES / "k6"
SCRATCH = Path("/home/nate/data/foodseg_par/kcal/k6")
B, SEED = H.B_BOOT, H.SEED
MIN_FAM = H.MIN_FAM
LOOK = "after the look"
STATS = H.STATS
CELL_COLS = H.CELL_COLS                       # n, n_fam, n_fam_draw, assessed, the four statistics each with _lo and _hi
PAIR_COLS = ["n", "n_fam", "n_fam_draw", "assessed", "median_ape_A", "median_ape_B", "diff_of_medians", "diff_of_medians_lo", "diff_of_medians_hi", "median_of_diffs",
             "median_of_diffs_lo", "median_of_diffs_hi", "rule_word", "word", "n_same_value"]
STAT_HDR = ["n", "n fam", "median APE [95% CI]", "mean APE [95% CI]", "p90 APE [95% CI]", "median signed [95% CI]"]


def sha256_file(p) -> str:
    return H.sha256_file(p)


def read_csv(path):
    with open(path, newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def num(s):
    if s is None:
        return None
    s = str(s).strip()
    return float(s) if s != "" else None


def write_csv(path, rows, cols):
    H.write_csv(path, rows, cols)


def _full(x) -> str:
    """CSV number format of the ITEM files of this stage: 17 significant digits (the round trip of a double), so that the independent check recomputes the cells from the files to rounding."""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "1" if x else "0"
    if isinstance(x, int):
        return str(x)
    x = float(x)
    return repr(x) if math.isfinite(x) else ""


def write_csv_full(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c) if isinstance(r.get(c), str) else _full(r.get(c)) for c in cols])


def update_gates(part: str, d: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "gates.json"
    g = json.loads(p.read_text()) if p.exists() else {}
    g[part] = d
    p.write_text(H.jdump(g))


def scaled_diff(a, b) -> float:
    return abs(a - b) / max(1.0, abs(b))


def compare_rows(mine, theirs, key_fields, num_fields, exact_fields=("n", "n_fam"), word_field=None):
    """mine: list of dicts (floats); theirs: list of csv dict rows (strings).  Matches by the key fields, compares the numeric fields at the scaled difference, the exact fields
    for equality, and (optionally) a word.  Returns a summary with every unmatched key."""
    idx = {tuple(str(r[k]) for k in key_fields): r for r in theirs}
    out = {"compared": 0, "not_in_file": [], "max_scaled_diff": 0.0, "exact_mismatches": 0, "word_mismatches": 0}
    for m in mine:
        key = tuple(str(m[k]) for k in key_fields)
        r = idx.get(key)
        if r is None:
            out["not_in_file"].append("|".join(key))
            continue
        out["compared"] += 1
        for f in exact_fields:
            if int(float(r[f])) != int(m[f]):
                out["exact_mismatches"] += 1
        for f in num_fields:
            a, b = m.get(f), num(r.get(f))
            if a is None or b is None:
                out["exact_mismatches"] += int((a is None) != (b is None))
                continue
            out["max_scaled_diff"] = max(out["max_scaled_diff"], scaled_diff(float(a), b))
        if word_field and str(m[word_field]) != str(r[word_field]):
            out["word_mismatches"] += 1
    out["n_not_in_file"] = len(out["not_in_file"])
    out["not_in_file"] = out["not_in_file"][:5]
    out["pass"] = bool(out["compared"] > 0 and out["n_not_in_file"] == 0 and out["max_scaled_diff"] <= 1e-9 and out["exact_mismatches"] == 0 and out["word_mismatches"] == 0)
    return out


def cells_for_items(items, series, meta):
    """items: list of dicts with 'family'; series: [(name, pred key, truth key)].  The draws of the whole cell (the families of every item) are shared by every series."""
    labels = [it["family"] for it in items]
    if not labels:
        return []
    draws = H.share_draws(labels, B)
    out = []
    for name, pk, tk in series:
        c = H.cell_stats([it.get(pk) for it in items], [it.get(tk) for it in items], labels, B, draws)
        if c is not None:
            out.append({**meta, "series": name, "pred_col": pk, "truth_col": tk, **c})
    return out


def pairs_for_items(items, pairs, meta):
    """pairs: [(id, text, quantity, A pred key, B pred key, truth key)]: A minus B on the items where both are valid, same family draws for both arms."""
    labels = [it["family"] for it in items]
    if not labels:
        return []
    draws = H.share_draws(labels, B)
    out = []
    for pid, text, qty, ka, kb, kt in pairs:
        c = H.paired_cell([it.get(ka) for it in items], [it.get(kb) for it in items], [it.get(kt) for it in items], labels, draws)
        if c is not None:
            out.append({**meta, "pair": pid, "comparison": text, "quantity": qty, "A_col": ka, "B_col": kb, "truth_col": kt, **c})
    return out


def f1(x) -> str:
    return H.fmt(x, 1)


def one(c, k="median_ape") -> str:
    return H._one(c, k)


def nf(c) -> str:
    return H._nf(c)


def stat_cells(c) -> str:
    return f"{c['n']} | {nf(c)} | {one(c, 'median_ape')} | {one(c, 'mean_ape')} | {one(c, 'p90_ape')} | {one(c, 'median_signed')}"


def md_table(head, rows):
    """head: list of column titles; rows: list of lists of strings."""
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]


def pair_row_cells(c) -> list:
    return [str(c["n"]), nf(c), f1(c["median_ape_A"]), f1(c["median_ape_B"]), f"{f1(c['diff_of_medians'])} [{f1(c['diff_of_medians_lo'])}, {f1(c['diff_of_medians_hi'])}]",
            f"{f1(c['median_of_diffs'])} [{f1(c['median_of_diffs_lo'])}, {f1(c['median_of_diffs_hi'])}]", c["word"]]


PAIR_HDR = ["n", "n fam", "median APE A", "median APE B", "diff of medians [CI]", "median of diffs [CI]", "word"]
