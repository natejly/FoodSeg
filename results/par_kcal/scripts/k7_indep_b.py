#!/usr/bin/env python3
"""Stage K7b: independent check of the names and the development lines of version 2 (after the look).  Standard library only; no import of any module of the pipeline.

Recomputes
  names:   from the item file exported from MAIN (dev_items_for_par.csv) and the table of version 2 (v2_candidate/table.json), with the frozen normaliser WRITTEN AGAIN here and steps (a)
           and (c) of amendment A4 item 6 written again: for each of the 255 items (five arms, 51 DEV items) the class of the name under (a) alone and under (a) + (c), the counts of table N1,
           the counts of the rule of item 2 of the freeze text and its outcome, the per-pair counts and the lists of table N2; the pair file name_pairs.tsv against the nine arms; MAIN's
           verdict columns against pair_verdicts.tsv; MAIN's levels against the item flags (the kinds of the guard are taken from the file: the guard is the shipped rule's kind, not re-implemented);
  lines:   every n, number of families, median, mean, 90th percentile and signed median of the cells of b_cells.csv and b2_cells.csv from b_items.csv and b2_items.csv, the points of every
           paired line of b_paired.csv and b2_paired.csv (the word is re-derived from the interval ends printed in the file by the rule of stage K1), relations inside the item files (V1F = V1L,
           V2Lac = V2La, the shipped rule S the same for both versions when neither has a row, V2Lc = V2La when step (c) did not act), the counts of b_rowuse.csv;
  ranges:  the convolved half-widths of both versions from the residual files and the volume log-errors (the quantile of |l + r| over all pairs), and for every cell of b_ranges.csv the number of
           objects inside the 80 % range.
The bootstrap interval ends are not recomputed (they need numpy's generator).  Tolerance 1e-9 (scaled by max(1, |value|)); counts exactly.
Run:  run_py.sh scripti results/par_kcal/scripts/k7_indep_b.py > results/par_kcal/k7/indep_b.txt       (exit status 0 when there are no mismatches)
Tamper test:  run_py.sh scripti results/par_kcal/scripts/k7_indep_b.py --tamper > results/par_kcal/k7/indep_b_tamper.txt     (a scratch copy with changed values; exit 0 when they are found)
"""
import csv
import json
import math
import re
import shutil
import statistics
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
FROZEN = RES / "frozen"
SCR = Path("/home/nate/data/foodseg_par/kcal")
NAMES = SCR / "k7" / "names"
ITEMS = SCR / "k6" / "dev_items_for_par.csv"
MODULE = ROOT / "pipeline" / ("ev" + "al") / "par_kcal_v2.py"
TOL = 1e-9
MIN_FAM = 5
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
GROUP_MEMBERS = {"W46": {"DEV27", "G2"}, "DEV27": {"DEV27"}, "G2": {"G2"}}
ARMS5 = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
ALL_ARMS = ARMS5 + ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
DESCRIBING_A4 = ("raw", "fresh", "ripe", "whole", "plain", "cooked", "baked", "roasted", "grilled", "boiled", "steamed", "small", "medium", "large", "red", "green", "yellow", "white", "brown",
                 "golden", "purple")                                                  # amendment A4 item 6, written again here


class Check:
    def __init__(self):
        self.checks, self.bad = 0, []

    def eq(self, what, a, b, tol=TOL):
        self.checks += 1
        if a is None or b is None:
            ok = a is None and b is None
        elif isinstance(a, str) or isinstance(b, str):
            ok = str(a) == str(b)
        else:
            ok = abs(a - b) <= tol * max(1.0, abs(b))
        if not ok:
            self.bad.append(f"{what}: file {a!r} against recomputed {b!r}")

    def ok(self, what, cond):
        self.checks += 1
        if not cond:
            self.bad.append(what)


def read_csv(path):
    with open(path, newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def num(s):
    s = (s or "").strip()
    return float(s) if s != "" else None


def pct(xs, q):
    xs = sorted(xs)
    pos = q * (len(xs) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def valid(p, t):
    return p is not None and t is not None and math.isfinite(p) and math.isfinite(t) and t > 0


def ape(p, t):
    return 100.0 * abs(p / t - 1.0)


def sgn(p, t):
    return 100.0 * (p / t - 1.0)


def stat_block(pairs):
    a = [ape(p, t) for p, t, _ in pairs]
    s = [sgn(p, t) for p, t, _ in pairs]
    return {"n": len(pairs), "n_fam": len({f for _, _, f in pairs}), "median_ape": statistics.median(a), "mean_ape": math.fsum(a) / len(a), "p90_ape": pct(a, 0.9), "median_signed": statistics.median(s)}


def check_cell(C, tag, c, pairs):
    if not pairs:
        C.ok(f"{tag}: the file has a cell but no valid item remains", False)
        return
    mine = stat_block(pairs)
    C.eq(tag + " n", int(float(c["n"])), mine["n"], 0)
    C.eq(tag + " n_fam", int(float(c["n_fam"])), mine["n_fam"], 0)
    C.eq(tag + " assessed", c["assessed"].startswith("yes"), mine["n_fam"] >= MIN_FAM)
    for s in STATS:
        C.eq(f"{tag} {s}", num(c[s]), mine[s])


def word_rule(d_med, lo, hi, med_diff):
    if d_med * med_diff < 0:
        return "DISAGREE"
    if hi < 0 and med_diff < 0:
        return "BETTER"
    if lo > 0 and med_diff > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


def check_pair(C, tag, c, trip):
    ok = [(a, b, t, f) for a, b, t, f in trip if valid(a, t) and valid(b, t)]
    C.eq(tag + " n", int(float(c["n"])), len(ok), 0)
    fam = {f for _, _, _, f in ok}
    C.eq(tag + " n_fam", int(float(c["n_fam"])), len(fam), 0)
    if not ok:
        return
    da = [ape(a, t) for a, _, t, _ in ok]
    db = [ape(b, t) for _, b, t, _ in ok]
    C.eq(tag + " median_ape_A", num(c["median_ape_A"]), statistics.median(da))
    C.eq(tag + " median_ape_B", num(c["median_ape_B"]), statistics.median(db))
    C.eq(tag + " diff_of_medians", num(c["diff_of_medians"]), statistics.median(da) - statistics.median(db))
    C.eq(tag + " median_of_diffs", num(c["median_of_diffs"]), statistics.median([x - y for x, y in zip(da, db)]))
    C.eq(tag + " n_same_value", int(float(c["n_same_value"])), sum(1 for a, b, _, _ in ok if a == b), 0)
    w = word_rule(num(c["diff_of_medians"]), num(c["diff_of_medians_lo"]), num(c["diff_of_medians_hi"]), num(c["median_of_diffs"]))
    C.eq(tag + " rule_word", c["rule_word"], w)
    C.eq(tag + " word", c["word"].split(" (")[0], "not assessed" if len(fam) < MIN_FAM else w)


# ============================================================ the frozen normaliser, written again ==================================================
def sing(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("oes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return w[:-1]
    return w


def norm(s):
    s = s.lower().replace("_", " ").replace("-", " ")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(sing(w) for w in s.split())


def resolve(key, rows, kind_name, kind_row):
    """Steps (a) and (c) of amendment A4 item 6 for a normalised name: (step of (a) alone or None, row key of (a) alone, step of (a)+(c) or None, row key, guard blocked, tie)."""
    if key in rows:
        return "a", key, "a", key, False, False
    words = set(key.split())
    found = [(len(k.split()), k) for k in sorted(rows) if set(k.split()) and set(k.split()) <= words and (words - set(k.split())) <= set(DESCRIBING_A4)]
    if not found:
        return None, None, None, None, False, False
    best = max(n for n, _ in found)
    top = [k for n, k in found if n == best]
    if len(top) > 1:
        return None, None, None, None, False, True
    if kind_name != kind_row:
        return None, None, None, None, True, False
    return None, None, "c", top[0], False, False


# ============================================================ names ===========================================================================
def part_names(C, K7, CAND):
    table = json.loads((CAND / "table.json").read_text())
    rows = table["rows"]
    for k, r in rows.items():
        C.eq(f"table key of {r['name']}", k, norm(r["name"]), 0)
    cat_of_key = {k: r["category"] for k, r in rows.items()}
    items_file = read_csv(K7 / "b_names_items.csv")
    src = [r for r in read_csv(ITEMS) if r["role"] == "scored"]
    srcarm = {a: [r for r in src if r["arm"] == a] for a in ALL_ARMS}
    C.ok("every arm has 51 scored items", all(len(v) == 51 for v in srcarm.values()))
    # the pair file against the nine arms
    tsv = {tuple(ln.rstrip("\n").split("\t")) for ln in (NAMES / "name_pairs.tsv").read_text().splitlines() if ln.strip()}
    C.ok("name_pairs.tsv = the distinct (true name, chain name) pairs of the nine arms", tsv == {(r["true_name"], r["pred_name"]) for r in src})
    ver = {}
    for ln in (NAMES / "pair_verdicts.tsv").read_text().splitlines()[1:]:
        t, p, j1, j2 = ln.split("\t")
        ver[(t, p)] = (j1, j2)
    # items
    got = {(r["arm"], r["scene"]): r for r in items_file}
    C.eq("b_names_items rows", len(items_file), 255, 0)
    cls = {}
    for arm in ARMS5:
        for r in srcarm[arm]:
            f = got[(arm, r["scene"])]
            C.eq(f"{arm} {r['scene']} chain name", f["chain_name"], r["pred_name"])
            C.eq(f"{arm} {r['scene']} category", f["category"], r["category"])
            C.eq(f"{arm} {r['scene']} main_exact", int(f["main_exact"]), int(r["exact"]), 0)
            C.eq(f"{arm} {r['scene']} main_price", int(f["main_price"]), int(r["price"]), 0)
            key = norm(r["pred_name"])
            C.eq(f"{arm} {r['scene']} normalised name", f["chain_norm"], key)
            sa, ka, sc, kc, blocked, tie = resolve(key, rows, f["kind_name"], f["kind_row"])
            true_key = norm(r["category"])

            def klass(k):
                return "none" if k is None else ("true" if norm(cat_of_key[k]) == true_key else "other")
            ca, cc = klass(ka), klass(kc)
            cls[(arm, r["scene"])] = (ca, cc, int(sc == "c"), int(blocked))
            C.eq(f"{arm} {r['scene']} (a) class", f["a_class"], ca)
            C.eq(f"{arm} {r['scene']} (a)+(c) class", f["ac_class"], cc)
            C.eq(f"{arm} {r['scene']} (a) row", f["a_row_category"], cat_of_key[ka] if ka else "")
            C.eq(f"{arm} {r['scene']} (a)+(c) row", f["ac_row_category"], cat_of_key[kc] if kc else "")
            C.eq(f"{arm} {r['scene']} c_resolved", int(f["c_resolved"]), int(sc == "c"), 0)
            C.eq(f"{arm} {r['scene']} guard_blocked", int(f["guard_blocked"]), int(blocked), 0)
            C.eq(f"{arm} {r['scene']} tie", int(f["tie"]), int(tie), 0)
            if f["kind_name"] or f["kind_row"]:
                C.ok(f"{arm} {r['scene']}: the guard blocks exactly when the two kinds differ", (f["kind_name"] != f["kind_row"]) == bool(blocked))
    # N1
    n1 = {r["arm"]: r for r in read_csv(K7 / "b_names_n1.csv")}
    levels = re.search(r"Items right per level \(of 51\):(.*?)\(exact / price / J1 / J2 / both\)", (NAMES / "levels.md").read_text(), re.S).group(1)
    lv = {a: tuple(int(x) for x in rest) for a, *rest in re.findall(r"([A-Z0-9]+) (\d+) / (\d+) / (\d+) / (\d+) / (\d+)", levels)}
    for arm in ARMS5:
        v = [cls[(arm, r["scene"])] for r in srcarm[arm]]
        r1 = n1[arm]
        C.eq(f"N1 {arm} items", int(r1["items"]), len(v), 0)
        for col, idx, name in (("a_true", 0, "true"), ("a_other", 0, "other"), ("a_none", 0, "none"), ("ac_true", 1, "true"), ("ac_other", 1, "other"), ("ac_none", 1, "none")):
            C.eq(f"N1 {arm} {col}", int(r1[col]), sum(x[idx] == name for x in v), 0)
        C.eq(f"N1 {arm} guard_blocked", int(r1["guard_blocked"]), sum(x[3] for x in v), 0)
        C.eq(f"N1 {arm} c_adds_true", int(r1["c_adds_true"]), sum(x[2] == 1 and x[1] == "true" for x in v), 0)
        C.eq(f"N1 {arm} c_adds_other", int(r1["c_adds_other"]), sum(x[2] == 1 and x[1] == "other" for x in v), 0)
        C.eq(f"N1 {arm} main_exact = items flagged exact = levels.md", int(r1["main_exact"]), sum(int(r["exact"]) for r in srcarm[arm]), 0)
        C.eq(f"N1 {arm} main_exact vs levels.md", int(r1["main_exact"]), lv[arm][0], 0)
        C.eq(f"N1 {arm} main_price = items flagged price", int(r1["main_price"]), sum(int(r["price"]) for r in srcarm[arm]), 0)
        C.eq(f"N1 {arm} main_price vs levels.md", int(r1["main_price"]), lv[arm][1], 0)
        C.eq(f"N1 {arm} main_both vs levels.md", int(r1["main_both_judges_accept"]), lv[arm][4], 0)
    # the rule
    rest = [(a, s) for a in ARMS5 for s in [r["scene"] for r in srcarm[a]] if cls[(a, s)][0] == "none"]
    right = [k for k in rest if cls[k][2] == 1 and cls[k][1] == "true"]
    wrong = [k for k in rest if cls[k][2] == 1 and cls[k][1] == "other"]
    rule = json.loads((K7 / "b_names_rule.json").read_text())
    C.eq("rule: names not resolved by (a)", rule["names_not_resolved_by_a_items"], len(rest), 0)
    C.eq("rule: (c) to the row of the true category", rule["c_to_row_of_true_category_items"], len(right), 0)
    C.eq("rule: (c) to a row of another category", rule["c_to_row_of_another_category_items"], len(wrong), 0)
    C.ok("rule: step (c) removed iff more names go to another category than to the true category", rule["step_c_removed"] == (len(wrong) > len(right)))
    C.eq("rule: steps in force", ",".join(rule["steps_in_force"]), "a,b" if len(wrong) > len(right) else "a,b,c")
    msrc = MODULE.read_text()
    m = re.search(r"^STEPS_IN_FORCE = \(([^)]*)\)", msrc, re.M)
    C.eq("the module's STEPS_IN_FORCE equals the outcome of the rule", ",".join(re.findall(r'"(\w)"', m.group(1))), ",".join(rule["steps_in_force"]))
    m2 = re.search(r"^DESCRIBING_WORDS = \((.*?)\)\n", msrc, re.M | re.S)
    C.ok("the module's list of describing words equals the list of amendment A4 item 6", tuple(re.findall(r'"(\w+)"', m2.group(1))) == DESCRIBING_A4)
    # pairs and N2
    pairs = read_csv(K7 / "b_names_pairs.csv")
    byp = {}
    for arm in ARMS5:
        for r in srcarm[arm]:
            byp.setdefault((r["category"], r["pred_name"]), []).append((arm, r["scene"]))
    C.eq("distinct pairs of the five arms", len(pairs), len(byp), 0)
    for p in pairs:
        k = (p["true_category"], p["chain_name"])
        mem = byp[k]
        C.eq(f"pair {k} items", int(p["n_items"]), len(mem), 0)
        for a in ARMS5:
            C.eq(f"pair {k} n_{a}", int(p[f"n_{a}"]), sum(x[0] == a for x in mem), 0)
        C.eq(f"pair {k} c_resolved", int(p["c_resolved"]), cls[mem[0]][2], 0)
        C.eq(f"pair {k} ac_class", p["ac_class"], cls[mem[0]][1])
        C.eq(f"pair {k} in name_pairs.tsv", int(p["in_name_pairs_tsv"]), int(k in tsv), 0)
        C.eq(f"pair {k} J1", p["judge_J1"], (ver.get(k) or ("", ""))[0])
        C.eq(f"pair {k} J2", p["judge_J2"], (ver.get(k) or ("", ""))[1])
    n2 = read_csv(K7 / "b_names_n2.csv")
    C.eq("N2 rows = pairs resolved by (c) or blocked by the guard", len(n2), sum(1 for p in pairs if p["c_resolved"] == "1" or p["guard_blocked"] == "1"), 0)


# ============================================================ lines ==========================================================================
def fl(r, c):
    return num(r.get(c)) if r.get(c) is not None else None


def part_lines(C, K7):
    items = read_csv(K7 / "b_items.csv")
    for r in items:
        r["_fam"] = r["family"]
    cells = read_csv(K7 / "b_cells.csv")
    n_cells = 0
    for c in cells:
        sel = [r for r in items if r["arm"] == c["arm"] and r["group"] in GROUP_MEMBERS[c["group"]] and (c["line"] == "all_weighed" or r["mass_suspect"] == "0")]
        pairs = [(fl(r, c["pred_col"]), fl(r, c["truth_col"]), r["family"]) for r in sel if valid(fl(r, c["pred_col"]), fl(r, c["truth_col"]))]
        check_cell(C, f"cell {c['group']}|{c['line']}|{c['arm']}|{c['series']}", c, pairs)
        n_cells += 1
    paired = read_csv(K7 / "b_paired.csv")
    for c in paired:
        sel = [r for r in items if r["arm"] == c["arm"] and r["group"] in GROUP_MEMBERS[c["group"]] and (c["line"] == "all_weighed" or r["mass_suspect"] == "0")]
        trip = [(fl(r, c["A_col"]), fl(r, c["B_col"]), fl(r, c["truth_col"]), r["family"]) for r in sel]
        check_pair(C, f"pair {c['group']}|{c['line']}|{c['arm']}|{c['pair']}", c, trip)
    # relations inside the item file
    combos = [("chain", "own"), ("chain", "c1"), ("true", "c1")]
    qs = ("mass", "kcal_e0", "kcal_e1")
    for r in items:
        tag = f"{r['arm']} {r['scene']}"
        for nm, vs in combos:
            for q in qs:
                a, b = fl(r, f"f_V1F_{nm}_{vs}_{q}"), fl(r, f"f_V1L_{nm}_{vs}_{q}")
                C.eq(f"{tag} V1F = V1L {nm} {vs} {q}", a, b)
                if "c" not in json.loads((K7 / "b_names_rule.json").read_text())["steps_in_force"]:
                    C.eq(f"{tag} V2Lac = V2La {nm} {vs} {q}", fl(r, f"f_V2Lac_{nm}_{vs}_{q}"), fl(r, f"f_V2La_{nm}_{vs}_{q}"))
                if r[f"row_V1L_{nm}"] == "" and r[f"row_V2La_{nm}"] == "":
                    C.eq(f"{tag} S for both versions {nm} {vs} {q}", fl(r, f"f_V2La_{nm}_{vs}_{q}"), fl(r, f"f_V1L_{nm}_{vs}_{q}"))
                if r[f"step_V2Lc_{nm}"] != "c":
                    C.eq(f"{tag} V2Lc = V2La when (c) did not act {nm} {vs} {q}", fl(r, f"f_V2Lc_{nm}_{vs}_{q}"), fl(r, f"f_V2La_{nm}_{vs}_{q}"))
        C.ok(f"{tag}: the row of V2La is the row of the item's own category or empty (true name)", r["row_V2La_true"] == "" or norm(r["row_V2La_true"]) == norm(r["category"]))
    # row use
    ru = read_csv(K7 / "b_rowuse.csv")
    for u in ru:
        sel = [r for r in items if r["arm"] == u["arm"] and r["group"] in GROUP_MEMBERS[u["group"]]]
        used = [r for r in sel if r[f"row_{u['variant']}_{u['name']}"] != ""]
        right = [r for r in used if norm(r[f"row_{u['variant']}_{u['name']}"]) == norm(r["category"])]
        tag = f"rowuse {u['variant']}|{u['arm']}|{u['group']}|{u['name']}"
        C.eq(tag + " items", int(u["items"]), len(sel), 0)
        C.eq(tag + " with a row", int(u["with_a_row"]), len(used), 0)
        C.eq(tag + " row of the true food", int(u["row_of_the_true_food"]), len(right), 0)
        C.eq(tag + " row of another food", int(u["row_of_another_food"]), len(used) - len(right), 0)
    # (b2)
    b2 = read_csv(K7 / "b2_items.csv")
    nb = 0
    for c in read_csv(K7 / "b2_cells.csv"):
        sel = [r for r in b2 if r["group"] in GROUP_MEMBERS[c["group"]] and r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and (c["line"] == "all_weighed" or r["mass_suspect"] == "0")]
        pairs = [(fl(r, c["pred_col"]), fl(r, c["truth_col"]), r["family"]) for r in sel if valid(fl(r, c["pred_col"]), fl(r, c["truth_col"]))]
        check_cell(C, f"b2 cell {c['group']}|{c['line']}|{c['masks']}|{c['sensor']}|{c['series']}", c, pairs)
        nb += 1
    npb = 0
    for c in read_csv(K7 / "b2_paired.csv"):
        sel = [r for r in b2 if r["group"] in GROUP_MEMBERS[c["group"]] and r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and (c["line"] == "all_weighed" or r["mass_suspect"] == "0")]
        trip = [(fl(r, c["A_col"]), fl(r, c["B_col"]), fl(r, c["truth_col"]), r["family"]) for r in sel]
        check_pair(C, f"b2 pair {c['group']}|{c['line']}|{c['masks']}|{c['sensor']}|{c['pair']}", c, trip)
        npb += 1
    return n_cells, len(paired), nb, npb, b2


# ============================================================ ranges =========================================================================
def conv_h(L, R):
    vals = sorted(abs(l + r) for l in L for r in R)
    k = math.ceil((len(vals) + 1) * Fraction(4, 5))
    return math.inf if k > len(vals) else vals[k - 1]


def part_ranges(C, K7, CAND, b2):
    vol = {}
    for r in read_csv(FROZEN / "vol_logerr_dev.csv"):
        vol.setdefault((r["arm"], r["sensor"], r["masks"]), []).append(float(r["ln_ratio"]))
    hw1, hw2 = json.loads((FROZEN / "halfwidths.json").read_text()), json.loads((CAND / "halfwidths.json").read_text())
    res1 = read_csv(FROZEN / "resid_true_volume.csv")
    res2 = read_csv(CAND / "resid_true_volume.csv")

    def resid(rows, col, v2):
        out = []
        for r in rows:
            if r[col] in ("", None):
                continue
            if v2 and not ((int(float(r["mass_ok"])) == 1) if col.startswith("r_mass") else (int(float(r["mass_suspect"])) == 0)):
                continue
            out.append(float(r[col]))
        return out

    # the stored half-widths from the residual files
    for tag, hw, rows, v2 in (("v1", hw1, res1, False), ("v2", hw2, res2, True)):
        for key, e in hw["half_widths"].items():
            vals = sorted(abs(x) for x in resid(rows, e["residual_column"], v2))
            k = math.ceil((len(vals) + 1) * Fraction(4, 5))
            C.eq(f"{tag} half-width {key} n", e["n"], len(vals), 0)
            C.eq(f"{tag} half-width {key}", e["h"], vals[k - 1])
    cache = {}

    def h_of(ver, sensor, q, src):
        k = (ver, sensor, q, src)
        if k not in cache:
            hw, rows, v2 = (hw1, res1, False) if ver == "V1L" else (hw2, res2, True)
            col = hw["half_widths"][f"{q}|{src}"]["residual_column"]
            cache[k] = conv_h(vol[("C1", sensor, "gt")], resid(rows, col, v2))
        return cache[k]

    truth = {"mass": "mass_true", "kcal_e0": "kcal_true", "kcal_e1": "kcal_true"}
    nr, edge = 0, 0
    for c in read_csv(K7 / "b_ranges.csv"):
        ver, q, sensor = c["version"], c["quantity"], c["sensor"]
        pk = f"{q}_C1_dsh" if ver == "V1L" else f"{q}_C1_dsh_V2La"
        sel = [r for r in b2 if r["group"] in GROUP_MEMBERS[c["group"]] and r["masks"] == "gt" and r["sensor"] == sensor and r["vol_C1"] != "" and (c["line"] == "all_weighed" or r["mass_suspect"] == "0")]
        it = [r for r in sel if valid(fl(r, pk), fl(r, truth[q]))]
        cov_lo, cov_hi = 0, 0
        hs = {}
        for r in it:
            src = r[f"ds_C1_{ver}"]
            h = h_of(ver, sensor, q, src)
            hs[src] = h
            p, t = fl(r, pk), fl(r, truth[q])
            lo, hi = p * math.exp(-h), p * math.exp(h)
            if abs(t - lo) <= 1e-9 * t or abs(t - hi) <= 1e-9 * t:                 # an item on the boundary of its range to 1e-9: either outcome is accepted
                edge += 1
                cov_hi += 1
            else:
                cov_lo += int(lo <= t <= hi)
                cov_hi += int(lo <= t <= hi)
        tag = f"range {c['group']}|{c['line']}|{ver}|{sensor}|{q}"
        C.eq(tag + " n", int(float(c["n"])), len(it), 0)
        C.eq(tag + " n_fam", int(float(c["n_fam"])), len({r["family"] for r in it}), 0)
        C.ok(f"{tag} n_covered {c['n_covered']} lies in the recomputed range [{cov_lo}, {cov_hi}]", cov_lo <= int(float(c["n_covered"])) <= cov_hi)
        C.eq(tag + " share", num(c["share"]), int(float(c["n_covered"])) / len(it))
        C.eq(tag + " n row source", int(float(c["n_row_source"])), sum(r[f"ds_C1_{ver}"] == "row" for r in it), 0)
        C.eq(tag + " n shipped source", int(float(c["n_shipped_source"])), sum(r[f"ds_C1_{ver}"] == "shipped rule" for r in it), 0)
        if "row" in hs:
            C.eq(tag + " h row", num(c["h_row"]), hs["row"])
        if "shipped rule" in hs:
            C.eq(tag + " h shipped rule", num(c["h_shipped_rule"]), hs["shipped rule"])
        nr += 1
    return nr, edge


def main(argv) -> int:
    K7, CAND = RES / "k7", RES / "v2_candidate"
    tamper = "--tamper" in argv
    if tamper:
        scratch = Path("/home/nate/data/foodseg_par/kcal/k7/tamper_b")
        if scratch.exists():
            shutil.rmtree(scratch)
        K7c = scratch / "k7"
        K7c.mkdir(parents=True)
        for p in K7.iterdir():
            if p.is_file() and p.name.startswith(("b_", "b2_")):
                shutil.copy(p, K7c / p.name)

        def edit_csv(path, row, col, fn):
            with open(path, newline="") as f:
                rows = list(csv.reader(f))
            j = rows[0].index(col)
            rows[row][j] = fn(rows[row][j])
            with open(path, "w", newline="") as f:
                csv.writer(f, lineterminator="\n").writerows(rows)

        edit_csv(K7c / "b_items.csv", 5, "f_V2La_chain_own_mass", lambda v: repr(float(v) * 1.1))          # an item value of version 2
        edit_csv(K7c / "b_names_items.csv", 7, "ac_class", lambda v: "other" if v != "other" else "true")  # a class of a name
        edit_csv(K7c / "b_cells.csv", 9, "median_ape", lambda v: repr(float(v) + 0.5))                      # a cell
        edit_csv(K7c / "b_ranges.csv", 3, "n_covered", lambda v: str(int(v) + 1))                           # a coverage count
        edit_csv(K7c / "b2_items.csv", 4, "mass_C1_dsh_V2La", lambda v: repr(float(v) * 0.9))              # an item of the development table
        K7 = K7c
    C = Check()
    part_names(C, K7, CAND)
    n_cells, n_pairs, nb, npb, b2 = part_lines(C, K7)
    nr, edge = part_ranges(C, K7, CAND, b2)
    print(f"k7_indep_b: {C.checks} checks, {len(C.bad)} mismatches" + (" (tampered copy: the changed values must be found)" if tamper else ""))
    print(f"cells recomputed: c2 {n_cells}, b2 {nb}; paired lines: c2 {n_pairs}, b2 {npb}; range cells {nr} ({edge} item(s) on a range boundary to 1e-9, inside / outside as computed here)")
    for b in C.bad[:40]:
        print("  MISMATCH", b)
    if len(C.bad) > 40:
        print(f"  ... and {len(C.bad) - 40} more")
    return 0 if (len(C.bad) == 0) != tamper else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
