#!/usr/bin/env python3
"""Stage K6: independent check of the three analyses after the look.  Standard library only; no import of any module of the pipeline.

Recomputes, from the ITEM FILES alone, every n, number of families, median, mean, 90th percentile and signed median of the cells of
  results/par_kcal/k6/a_cells.csv  (items: results/par_kcal/heldout/h1_objects.csv and h3_items.csv, flags: a_flags.csv; coverage from the frozen half-width),
  results/par_kcal/k6/b_cells.csv  (items: b_items.csv),
  results/par_kcal/k6/c_cells.csv  (items: c_items.csv),
the points of the paired lines of b_paired.csv and c_paired.csv (median APE of both arms, difference of the medians, median of the per-object differences; the word is re-derived from the
interval ends printed in the file by the rule of stage K1; the bootstrap interval ends themselves are not recomputed: they need numpy's generator), and relations inside the item files
(volume error, identity of the function in mode s with the chain's mass on the carve path, counts, flags against the union rule).  Tolerance 1e-9 (scaled by max(1, |value|)); n and the number
of families exactly.

Run:  run_py.sh scripti results/par_kcal/scripts/k6_indep.py        (exit status 0 when there are no mismatches)
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
K6 = ROOT / "results" / "par_kcal" / "k6"
HELD = ROOT / "results" / "par_kcal" / "heldout"
FROZEN = ROOT / "results" / "par_kcal" / "frozen"
TOL = 1e-9
MIN_FAM = 5
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
GROUP_MEMBERS = {"W46": {"DEV27", "G2"}, "DEV27": {"DEV27"}, "G2": {"G2"}}


class Counter:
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
    return {"n": len(pairs), "n_fam": len({f for _, _, f in pairs}), "median_ape": statistics.median(a), "mean_ape": math.fsum(a) / len(a), "p90_ape": pct(a, 0.9),
            "median_signed": statistics.median(s)}


def check_cell(C, tag, c, pairs):
    if not pairs:
        C.checks += 1
        C.bad.append(f"{tag}: the file has a cell but no valid item remains")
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
    """trip: [(pred A, pred B, truth, family)] of the items; both valid."""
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


# ---------------------------------------------------------------------------------------------------------------------------------------- part (a)
def part_a(C):
    a_cells = read_csv(K6 / "a_cells.csv")
    flags = {r["id"]: r for r in read_csv(K6 / "a_flags.csv")}
    h1 = [r for r in read_csv(HELD / "h1_objects.csv") if r["group"] in ("G1", "G2")]
    h3 = [r for r in read_csv(HELD / "h3_items.csv") if r["group"] in ("G1", "G2")]
    hw = json.loads((FROZEN / "halfwidths.json").read_text())
    h_mass = hw["half_widths"]["mass|shipped rule"]["h"]
    # the flags against the union rule and against the objects of the scoring
    C.eq("a_flags rows", len(flags), 46, 0)
    for i, f in flags.items():
        C.eq(f"a_flags {i} mass_suspect = atwater or cat_density", int(f["mass_suspect"]), int(f["atwater"] == "1" or f["cat_density"] == "1"), 0)
    susp = [f for f in flags.values() if f["mass_suspect"] == "1"]
    C.eq("a_flags suspect only atwater", sum(f["atwater"] == "1" and f["cat_density"] == "0" for f in susp), 12, 0)
    C.eq("a_flags suspect both", sum(f["atwater"] == "1" and f["cat_density"] == "1" for f in susp), 2, 0)
    C.eq("a_flags suspect only cat_density", sum(f["atwater"] == "0" and f["cat_density"] == "1" for f in susp), 1, 0)
    for r in h1:
        C.eq(f"a h1 object {r['id']} mass_suspect equals a_flags", int(float(r["mass_suspect"])), int(flags[r["id"]]["mass_suspect"]), 0)

    def pop_ok(r, pop, idcol):
        if pop == "all_weighed":
            return True
        if pop == "primary":
            return str(r["mass_suspect"]) in ("0", "0.0")
        return flags[r[idcol]]["cat_density"] == "0"

    edge = 0
    for c in a_cells:
        members = set(c["group"].split("+"))
        tag = f"a {c['part']}|{c['population']}|{c['group']}|{c['kind']}|{c['masks']}|{c['sensor']}"
        if c["part"] == "H1":
            pairs = []
            for r in h1:
                if r["group"] in members and pop_ok(r, c["population"], "id") and (c["kind"] == "all" or r["kind"] == c["kind"]):
                    p, t = num(r["mass_fn"]), num(r["mass_g"])
                    if valid(p, t):
                        pairs.append((p, t, r["family"]))
            check_cell(C, tag, c, pairs)
        elif c["part"] == "H3":
            pairs = []
            for r in h3:
                if r["group"] in members and r["arm"] == "C1" and r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and pop_ok(r, c["population"], "object"):
                    p, t = num(r["mass_g"]), num(r["mass_true"])
                    if valid(p, t):
                        pairs.append((p, t, r["family"]))
            check_cell(C, tag, c, pairs)
        else:
            pairs = []
            for r in h1:
                if r["group"] in members and pop_ok(r, c["population"], "id"):
                    p, t = num(r["mass_fn"]), num(r["mass_g"])
                    if valid(p, t):
                        pairs.append((p, t, r["family"]))
            C.eq(tag + " h against halfwidths.json", num(c["h"]), h_mass)
            dist = [abs(math.log(p / t)) - h_mass for p, t, _ in pairs]
            sure, e = sum(d < -1e-9 for d in dist), sum(abs(d) <= 1e-9 for d in dist)
            edge += e
            C.eq(tag + " n", int(float(c["n"])), len(pairs), 0)
            C.eq(tag + " n_fam", int(float(c["n_fam"])), len({f for _, _, f in pairs}), 0)
            n_cov = int(float(c["n_covered"]))
            C.checks += 1
            if not sure <= n_cov <= sure + e:
                C.bad.append(f"{tag} n_covered: file {n_cov} outside the recomputed range [{sure}, {sure + e}]")
            C.eq(tag + " share", num(c["share"]), n_cov / len(pairs))
    return len(a_cells), edge


# ---------------------------------------------------------------------------------------------------------------------------------------- part (b)
def part_b(C):
    items = read_csv(K6 / "b_items.csv")
    cells, paired = read_csv(K6 / "b_cells.csv"), read_csv(K6 / "b_paired.csv")

    def line_ok(r, line):
        return (line == "all_weighed" or (line == "primary" and r["mass_suspect"] == "0") or (line == "k3_prim" and r["in_k3_prim"] == "1") or (line == "k3_incl" and r["in_k3_incl"] == "1"))

    for c in cells:
        sel = [r for r in items if r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and line_ok(r, c["line"])]
        pairs = [(num(r[c["pred_col"]]), num(r[c["truth_col"]]), r["family"]) for r in sel if valid(num(r[c["pred_col"]]), num(r[c["truth_col"]]))]
        check_cell(C, f"b {c['line']}|{c['masks']}|{c['sensor']}|{c['series']}", c, pairs)
    for c in paired:
        sel = [r for r in items if r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and line_ok(r, c["line"])]
        check_pair(C, f"b paired {c['line']}|{c['masks']}|{c['sensor']}|{c['pair']}", c, [(num(r[c["A_col"]]), num(r[c["B_col"]]), num(r[c["truth_col"]]), r["family"]) for r in sel])
    # relations: one row per (object, masks, sensor); the object counts
    C.eq("b items rows", len(items), 108, 0)
    C.eq("b objects", len({r["object"] for r in items}), 27, 0)
    C.eq("b primary objects", len({r["object"] for r in items if r["mass_suspect"] == "0"}), 24, 0)
    for r in items:
        if num(r["vol_R0"]) is not None and num(r["true_vol"]):
            C.eq(f"b {r['scene']} {r['masks']} {r['sensor']} volume truth positive", int(num(r["true_vol"]) > 0), 1, 0)
    return len(cells), len(paired)


# ---------------------------------------------------------------------------------------------------------------------------------------- part (c)
def part_c(C):
    items = read_csv(K6 / "c_items.csv")
    cells, paired = read_csv(K6 / "c_cells.csv"), read_csv(K6 / "c_paired.csv")

    def sel_items(c):
        out = []
        for r in items:
            if r["arm"] != c["arm"] or r["group"] not in GROUP_MEMBERS[c["group"]]:
                continue
            if c["line"] == "primary" and r["mass_suspect"] != "0":
                continue
            s = c["subset"]
            if (s == "exact" and r["exact"] != "1") or (s == "not_exact" and r["exact"] != "0") or (s == "price_wrong" and r["price"] != "0"):
                continue
            out.append(r)
        return out

    for c in cells:
        sel = sel_items(c)
        pairs = [(num(r[c["pred_col"]]), num(r[c["truth_col"]]), r["family"]) for r in sel if valid(num(r[c["pred_col"]]), num(r[c["truth_col"]]))]
        check_cell(C, f"c {c['group']}|{c['line']}|{c['arm']}|{c['subset']}|{c['series']}", c, pairs)
    for c in paired:
        sel = sel_items(c)
        check_pair(C, f"c paired {c['group']}|{c['line']}|{c['arm']}|{c['subset']}|{c['pair']}", c,
                   [(num(r[c["A_col"]]), num(r[c["B_col"]]), num(r[c["truth_col"]]), r["family"]) for r in sel])
    # relations inside the item file
    C.eq("c items rows", len(items), 459, 0)
    C.eq("c items weighed rows", sum(r["group"] in ("DEV27", "G2") for r in items), 414, 0)
    C.eq("c items DEV27 objects", len({r["object"] for r in items if r["group"] == "DEV27"}), 27, 0)
    C.eq("c items G2 objects", len({r["object"] for r in items if r["group"] == "G2"}), 19, 0)
    for r in items:
        tag = f"c item {r['arm']} {r['scene']}"
        if r["group"] == "OL":
            C.eq(tag + " open-licence row carries no truth mass", r["mass_true"], "")
            C.eq(tag + " open-licence row carries no truth kcal", r["kcal_true"], "")
            continue
        C.eq(tag + " chain volume APE", num(r["chain_vol_ape"]), ape(num(r["chain_vol"]), num(r["true_vol"])))
        C.eq(tag + " vol_ape of the reference-arm table", num(r["vol_ape_file"]), ape(num(r["chain_vol"]), num(r["true_vol"])), 1e-6)
        if r["gate_used"] == "carve" and r["derive_ok"] == "1" and num(r["f_chain_own_s_mass"]) is not None:
            same = abs(num(r["f_chain_own_s_mass"]) / num(r["chain_mass"]) - 1.0) <= 1e-6
            C.eq(tag + " mode s equals the chain's mass (flag)", int(r["mass_s_equals_chain_mass"]), int(same), 0)
        if r["arm"] in ("BASE", "SEG", "GTM_T0", "ORN_T0"):
            C.eq(tag + " C1 joined", r["c1_joined"], "1")
        else:
            C.eq(tag + " no C1 volume on a T2 arm", r["c1_vol"], "")
        if r["group"] == "G2":
            C.eq(tag + " the true name has no row for a held-out object", r["row_used_true"], "0")
            C.eq(tag + " G2 priced in modes dsh and s alike for the true name", int(abs(num(r["f_true_own_dsh_mass"]) - num(r["f_true_own_s_mass"])) <= 1e-9 * max(1.0, abs(num(r["f_true_own_s_mass"])))), 1, 0)
    return len(cells), len(paired)


def main() -> int:
    global K6
    if "--k6" in sys.argv:                                  # a copy of the result folder (used for the tamper test)
        K6 = Path(sys.argv[sys.argv.index("--k6") + 1])
    C = Counter()
    na, edge = part_a(C)
    nb, npb = part_b(C)
    nc, npc = part_c(C)
    print(f"independent check of results/par_kcal/k6: {C.checks} checks, {len(C.bad)} mismatches "
          f"(cells recomputed: a {na}, b {nb}, c {nc}; paired lines: b {npb}, c {npc}; {edge} coverage item(s) on the range boundary to 1e-9, either outcome accepted)")
    for b in C.bad[:40]:
        print("MISMATCH", b)
    return 0 if not C.bad else 1


if __name__ == "__main__":
    sys.exit(main())
