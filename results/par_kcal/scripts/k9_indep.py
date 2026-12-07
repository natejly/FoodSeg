"""PAR/kcal K9a: independent recomputation (standard library only) of the point statistics of one output directory of pipeline/eval/par_kcal_heldout2.py.

It restates the definitions of amendment A5 on its own (it imports nothing of the project) and recomputes, from objects.csv alone (plus the two half-widths files for the ranges), every
row of cells.csv, paired.csv and coverage.csv: n, number of families, median / mean / 90th percentile of the absolute percentage error, median signed error, the paired medians and the
median of the per-object differences, the covered counts and shares.  It also checks that no expected cell is missing, that no unexpected cell is present, the object rows themselves
(errors, densities, row status, populations) and SHA256SUMS.txt.  The bootstrap intervals are not recomputed (they need the generator of the project); only lo <= point <= hi is checked
for the medians.   Usage:  python -I k9_indep.py --dir DIR [--root ROOT]      Exit status 1 when anything differs.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

POP = {"mass_ok": lambda r: r["mass_ok"] == "1", "all_weighed": lambda r: True, "no_mass_suspect": lambda r: r["mass_suspect"] == "0",
       "flag_cat_density": lambda r: r["cat_density"] == "1", "flag_mass_suspect": lambda r: r["mass_suspect"] == "1"}
LINES = {"mass_primary": ("mass_ok", ("mass",)), "mass_all": ("all_weighed", ("mass",)), "mass_v1def": ("no_mass_suspect", ("mass",)), "mass_flagged": ("flag_cat_density", ("mass",)),
         "kcal_primary": ("no_mass_suspect", ("kcal_e0", "kcal_e1")), "kcal_all": ("all_weighed", ("kcal_e0", "kcal_e1")), "kcal_flagged": ("flag_mass_suspect", ("kcal_e0", "kcal_e1"))}
STRATA = {"all": lambda r: True, "seen": lambda r: r["status"] in ("R12", "R2"), "R12": lambda r: r["status"] == "R12", "R2": lambda r: r["status"] == "R2", "R0": lambda r: r["status"] == "R0"}
FUNCS_BY = {"all": ("S", "F1", "F2"), "seen": ("S", "F1", "F2"), "R12": ("S", "F1", "F2"), "R2": ("S", "F2"), "R0": ("S",)}
PAIRS_BY = {"all": (("F2", "S"), ("F1", "S"), ("F2", "F1")), "seen": (("F2", "S"), ("F1", "S"), ("F2", "F1")), "R12": (("F2", "S"), ("F1", "S"), ("F2", "F1")), "R2": (("F2", "S"),)}
TRUTH = {"mass": "mass_g", "kcal_e0": "kcal", "kcal_e1": "kcal"}
PRED = {"mass": "mass_{f}", "kcal_e0": "kcal_e0_{f}", "kcal_e1": "kcal_e1_{f}"}
OUTPUT_FILES = ("objects.csv", "left_out.csv", "cells.csv", "paired.csv", "coverage.csv", "categories.csv", "endpoints.json", "tables.md", "run.json")


def read_csv(path):
    text = Path(path).read_bytes().decode("utf-8")
    return list(csv.DictReader(io.StringIO("".join(ln for ln in text.splitlines(keepends=True) if not ln.startswith("#")), newline="")))


def num(x):
    return None if x in ("", None) else float(x)


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def pct(xs, q):
    s = sorted(xs)
    k = (len(s) - 1) * q / 100.0
    f, c = math.floor(k), math.ceil(k)
    return s[f] if f == c else s[f] * (c - k) + s[c] * (k - f)


class Checker:
    def __init__(self):
        self.n, self.bad = 0, []

    def eq(self, tag, a, b, tol=1e-9):
        self.n += 1
        if a in ("", None) or b in ("", None):
            ok = a in ("", None) and b in ("", None)
        else:
            try:
                ok = abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))
            except ValueError:
                ok = a == b
        if not ok:
            self.bad.append(f"{tag}: {a!r} vs {b!r}")


def valid(sel, f, m):
    out = []
    for r in sel:
        p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
        if p is not None and t is not None and t > 0:
            out.append((p, t, r["family"], r))
    return out


def stats(v):
    ape = [100 * abs(p / t - 1) for p, t, _, _ in v]
    sg = [100 * (p / t - 1) for p, t, _, _ in v]
    return {"n": len(v), "n_fam": len({x[2] for x in v}), "median_ape": median(ape), "mean_ape": sum(ape) / len(ape), "p90_ape": pct(ape, 90), "median_signed": median(sg)}


def key(r, names):
    return tuple(r[k] for k in names)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    a = ap.parse_args(argv)
    d, root = Path(a.dir), Path(a.root)
    ck = Checker()
    rows = read_csv(d / "objects.csv")
    hw = {"F1": json.loads((root / "results/par_kcal/frozen/halfwidths.json").read_text())["half_widths"], "F2": json.loads((root / "results/par_kcal/v2/halfwidths.json").read_text())["half_widths"]}
    # 1. the object rows
    for r in rows:
        i = r["id"]
        ck.eq(f"{i}.d_true", r["d_true"], float(r["mass_g"]) / float(r["volume_ml"]))
        ck.eq(f"{i}.mass_ok", r["mass_ok"], str(1 - int(r["cat_density"])))
        s1, s2 = r["src_F1"] == "row", r["src_F2"] == "row"
        ck.eq(f"{i}.status", r["status"], "R12" if (s1 and s2) else "R2" if s2 else "R1" if s1 else "R0")
        for f in ("S", "F1", "F2"):
            ck.eq(f"{i}.d_{f}", r[f"d_{f}"], float(r[f"mass_{f}"]) / float(r["volume_ml"]))
            for m in ("mass", "kcal_e0", "kcal_e1"):
                p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                if p is None or t is None or not t > 0:
                    ck.eq(f"{i}.ape_{m}_{f}", r[f"ape_{m}_{f}"], "")
                else:
                    ck.eq(f"{i}.ape_{m}_{f}", r[f"ape_{m}_{f}"], 100 * abs(p / t - 1))
                    ck.eq(f"{i}.sgn_{m}_{f}", r[f"sgn_{m}_{f}"], 100 * (p / t - 1))
        for f in ("F1", "F2"):
            ck.eq(f"{i}.kcal_e0_{f}", float(r[f"kcal_e0_{f}"] or 0), float(r["kcal100_e0"] or 0) * float(r[f"mass_{f}"]) / 100.0)
            for m in ("mass", "kcal_e0", "kcal_e1"):
                h = hw[f][f"{m}|{r['src_' + f]}"]["h"]
                p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                ck.eq(f"{i}.h_{m}_{f}", r[f"h_{m}_{f}"], h)
                ck.eq(f"{i}.cov_{m}_{f}", r[f"cov_{m}_{f}"], "" if (p is None or t is None or not t > 0) else str(int(p * math.exp(-h) <= t <= p * math.exp(h))))
    # 2. cells
    have = {key(c, ("line", "stratum", "function", "measure", "kind")): c for c in read_csv(d / "cells.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r)]
        specs = [(sk, [r for r in prow if STRATA[sk](r)], "all") for sk in STRATA]
        if lk in ("mass_primary", "kcal_primary"):
            specs += [("all", [r for r in prow if r["kind"] == kd], kd) for kd in sorted({r["kind"] for r in prow})]
        for sk, sel, kind in specs:
            for m in measures:
                for f in (FUNCS_BY[sk] if kind == "all" else ("S", "F1", "F2")):
                    v = valid(sel, f, m)
                    if not v:
                        continue
                    k = (lk, sk, f, m, kind)
                    expected.add(k)
                    c = have.get(k)
                    if c is None:
                        ck.bad.append(f"cell missing: {k}")
                        continue
                    for name, val in stats(v).items():
                        ck.eq(f"cell {k}.{name}", c[name], val)
                    ck.eq(f"cell {k}.assessed", c["assessed"], "yes" if stats(v)["n_fam"] >= 5 else "not assessed (fewer than 5 families)")
                    for name in ("median_ape", "mean_ape", "p90_ape", "median_signed"):
                        ck.n += 1
                        if not (float(c[name + "_lo"]) <= float(c[name]) + 1e-9 and float(c[name]) <= float(c[name + "_hi"]) + 1e-9) and name == "median_ape":
                            ck.bad.append(f"cell {k}: median interval does not bracket the point")
    ck.bad += [f"cell present but not expected: {k}" for k in sorted(set(have) - expected)]
    # 3. paired
    have = {key(c, ("line", "stratum", "measure", "A", "B")): c for c in read_csv(d / "paired.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r)]
        for sk, pairs in PAIRS_BY.items():
            sel = [r for r in prow if STRATA[sk](r)]
            for m in measures:
                for fa, fb in pairs:
                    both = [(num(r[PRED[m].format(f=fa)]), num(r[PRED[m].format(f=fb)]), num(r[TRUTH[m]]), r["family"]) for r in sel]
                    both = [x for x in both if x[0] is not None and x[1] is not None and x[2] is not None and x[2] > 0]
                    if not both:
                        continue
                    k = (lk, sk, m, fa, fb)
                    expected.add(k)
                    c = have.get(k)
                    if c is None:
                        ck.bad.append(f"paired missing: {k}")
                        continue
                    ea = [100 * abs(p / t - 1) for p, _, t, _ in both]
                    eb = [100 * abs(q / t - 1) for _, q, t, _ in both]
                    for name, val in (("n", len(both)), ("n_fam", len({x[3] for x in both})), ("median_ape_A", median(ea)), ("median_ape_B", median(eb)), ("diff_of_medians", median(ea) - median(eb)),
                                      ("median_of_diffs", median([x - y for x, y in zip(ea, eb)])), ("n_same_value", sum(1 for p, q, _, _ in both if p == q))):
                        ck.eq(f"paired {k}.{name}", c[name], val)
    ck.bad += [f"paired present but not expected: {k}" for k in sorted(set(have) - expected)]
    # 4. coverage
    have = {key(c, ("line", "stratum", "function", "quantity")): c for c in read_csv(d / "coverage.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r)]
        for sk in STRATA:
            sel = [r for r in prow if STRATA[sk](r)]
            for m in measures:
                for f in ("F1", "F2"):
                    it = []
                    for r in sel:
                        p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                        if p is not None and t is not None and t > 0:
                            h = hw[f][f"{m}|{r['src_' + f]}"]["h"]
                            it.append((p * math.exp(-h) <= t <= p * math.exp(h), r["family"]))
                    if not it:
                        continue
                    k = (lk, sk, f, m)
                    expected.add(k)
                    c = have.get(k)
                    if c is None:
                        ck.bad.append(f"coverage missing: {k}")
                        continue
                    for name, val in (("n", len(it)), ("n_covered", sum(x for x, _ in it)), ("share", sum(x for x, _ in it) / len(it)), ("n_fam", len({fa for _, fa in it}))):
                        ck.eq(f"coverage {k}.{name}", c[name], val)
    ck.bad += [f"coverage present but not expected: {k}" for k in sorted(set(have) - expected)]
    # 5. the hash list
    sums = {ln.split()[1]: ln.split()[0] for ln in (d / "SHA256SUMS.txt").read_text().splitlines()}
    ck.eq("SHA256SUMS file list", ",".join(sorted(sums)), ",".join(sorted(OUTPUT_FILES)))
    for n, h in sums.items():
        ck.eq(f"sha256 {n}", hashlib.sha256((d / n).read_bytes()).hexdigest(), h)
    msg = f"independent check of {d}: {ck.n} checks, {len(ck.bad)} mismatches"
    print(msg)
    for b in ck.bad[:20]:
        print("  ", b)
    return 0 if not ck.bad else 1


if __name__ == "__main__":
    sys.exit(main())
