"""PAR/kcal K9a3: independent recomputation (standard library only) of one output directory of `par_kcal_heldout2x loo-dry` or `loo-score` (the leave-one-object-out endpoint Q2x of amendment A5.2).

It imports nothing of the project and restates the definitions on its own.
  (i)   From objects.csv alone: every object row (d_true, row status, density, absolute and signed percentage errors of mass, kcal E0 and E1 for S, F1, F2 and L, kcal = kcal per 100 g x mass / 100,
        the half-width of the 80 % range from the two half-widths files and whether the sheet value lies inside it).
  (ii)  From train.csv alone: EVERY leave-one-out prediction.  Training objects = the mass-ok rows of train.csv except the scored object; ln r = ln(d_true / d_S); the between- and within-family
        variance components of ln r (one-way random effects, method of moments, t2 not below 0, not estimable with fewer than two families or without replication: w = 0); per category of the
        object n, m = mean ln r, d_s = d_S of the first training object of the category by id, w = n t2 / (n t2 + s2), d_shrunk = d_s exp(w m); no row when the category has no training object
        (the object is then priced by S).  Compared with d_L, src_L, row_n_L, n_train_L, t2_L, s2_L and mass_L of objects.csv.
  (iii) Every row of cells.csv, paired.csv and coverage.csv (n, number of families, median / mean / 90th percentile of the absolute percentage error, median signed error, the paired medians and the
        median of the per-object differences, the covered counts and shares) from objects.csv, restricted to the objects with a leave-one-out row; no expected cell is missing and none unexpected is
        present.
  (iv)  categories.csv, no_loo_row.csv (the objects without a leave-one-out row), the scored ids of train.csv against objects.csv, and SHA256SUMS.txt.
The bootstrap intervals are not recomputed (they need the generator of the project); only lo <= point <= hi is checked for the median.
Usage:  python -I k9x_indep.py --dir DIR [--root ROOT]      Exit status 1 when anything differs.  The half-widths are read from ROOT/results/par_kcal/frozen/halfwidths.json (F1) and
ROOT/results/par_kcal/v2/halfwidths.json (F2 and L).
"""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

POP = {"mass_ok": lambda r: r["mass_ok"] == "1", "all_weighed": lambda r: True, "no_mass_suspect": lambda r: r["mass_suspect"] == "0"}
LINES = {"mass_primary": ("mass_ok", ("mass",)), "mass_all": ("all_weighed", ("mass",)), "kcal_primary": ("no_mass_suspect", ("kcal_e0", "kcal_e1")), "kcal_all": ("all_weighed", ("kcal_e0", "kcal_e1"))}
STRATA = {"all": lambda r: True, "R12": lambda r: r["status"] == "R12", "R2": lambda r: r["status"] == "R2", "R0": lambda r: r["status"] == "R0"}
FUNCS_BY = {"all": ("S", "L", "F2"), "R12": ("S", "L", "F1", "F2"), "R2": ("S", "L", "F2"), "R0": ("S", "L")}
PAIRS_BY = {"all": (("L", "S"), ("L", "F2")), "R12": (("L", "S"), ("L", "F1"), ("L", "F2")), "R2": (("L", "S"), ("L", "F2")), "R0": (("L", "S"),)}
COV_FUNCS = ("L", "F2")
KIND_LINES = ("mass_primary", "kcal_primary")
TRUTH = {"mass": "mass_g", "kcal_e0": "kcal", "kcal_e1": "kcal"}
PRED = {"mass": "mass_{f}", "kcal_e0": "kcal_e0_{f}", "kcal_e1": "kcal_e1_{f}"}
OUTPUT_FILES = ("objects.csv", "left_out.csv", "cells.csv", "paired.csv", "coverage.csv", "categories.csv", "no_loo_row.csv", "train.csv", "endpoints.json", "tables.md", "run.json")
NO_ROW_REASONS = ("single-object category", "no other mass-ok object")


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


def gmean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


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


def cov_state(p, t, h):
    """'in', 'out' or 'tie' for the sheet value t against the range [p exp(-h), p exp(h)], i.e. |ln(p / t)| against h.  'tie': |ln(p / t)| equals h within 1e-9 (scaled), which happens when the
    half-width was itself taken from this object's residual (the dry runs on the development objects): the values of the csv files carry 12 digits, rounding decides, and either flag is accepted."""
    if math.isinf(h):
        return "in"
    z = abs(math.log(p / t)) - h
    if abs(z) <= 1e-9 * max(1.0, h):
        return "tie"
    return "in" if z < 0 else "out"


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


def variance_components(groups):
    """(t2, s2) of the one-way random-effects estimate by the method of moments from {group: [values]}; t2 not below 0; None when not estimable."""
    G = len(groups)
    n = [len(v) for v in groups.values()]
    N = sum(n)
    if G < 2 or N - G <= 0:
        return None
    S = [sum(v) for v in groups.values()]
    Q = [sum(x * x for x in v) for v in groups.values()]
    tot = sum(S)
    ssw = sum(q - s * s / k for q, s, k in zip(Q, S, n))
    ssb = sum(s * s / k for s, k in zip(S, n)) - tot * tot / N
    n0 = (N - sum(k * k for k in n) / N) / (G - 1)
    msb, msw = ssb / (G - 1), ssw / (N - G)
    t2, s2 = max(0.0, (msb - msw) / n0), msw
    return (t2, s2) if (math.isfinite(t2) and math.isfinite(s2)) else None


def loo_prediction(train, o):
    """The leave-one-out table of the scored object `o` (a row of objects.csv) from `train` (the mass-ok rows of train.csv with floats, sorted by id) and the price of `o` by it."""
    tr = [t for t in train if t["id"] != o["id"]]
    groups = {}
    for t in tr:
        groups.setdefault(t["family"], []).append(t["lnr"])
    vc = variance_components(groups)
    mates = [t for t in tr if t["category"] == o["category"]]
    vol = float(o["volume_ml"])
    out = {"n_train": len(tr), "t2": None if vc is None else vc[0], "s2": None if vc is None else vc[1]}
    if not mates:
        out.update(src="shipped rule", n=None, d=float(o["d_S"]), mass=float(o["mass_S"]))
        return out
    n = len(mates)
    m = sum(t["lnr"] for t in mates) / n
    w = 0.0
    if vc is not None:
        den = n * vc[0] + vc[1]
        w = n * vc[0] / den if den > 0 else 0.0
    d_shrunk = mates[0]["d_S"] * math.exp(w * m)
    out.update(src="row", n=n, d=d_shrunk, mass=vol * d_shrunk)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    a = ap.parse_args(argv)
    d, root = Path(a.dir), Path(a.root)
    ck = Checker()
    ties = []
    rows = read_csv(d / "objects.csv")
    train_all = read_csv(d / "train.csv")
    hw2 = json.loads((root / "results/par_kcal/v2/halfwidths.json").read_text())["half_widths"]
    hw = {"F1": json.loads((root / "results/par_kcal/frozen/halfwidths.json").read_text())["half_widths"], "F2": hw2, "L": hw2}
    # (i) the object rows
    for r in rows:
        i = r["id"]
        ck.eq(f"{i}.d_true", r["d_true"], float(r["mass_g"]) / float(r["volume_ml"]))
        ck.eq(f"{i}.mass_ok", r["mass_ok"], str(1 - int(r["cat_density"])))
        s1, s2 = r["src_F1"] == "row", r["src_F2"] == "row"
        ck.eq(f"{i}.status", r["status"], "R12" if (s1 and s2) else "R2" if s2 else "R1" if s1 else "R0")
        ck.eq(f"{i}.loo_row", r["loo_row"], "1" if r["src_L"] == "row" else "0")
        if r["loo_row"] == "0":
            ck.eq(f"{i}.mass_L is mass_S", r["mass_L"], r["mass_S"])
        for f in ("S", "F1", "F2", "L"):
            ck.eq(f"{i}.d_{f}", r[f"d_{f}"], float(r[f"mass_{f}"]) / float(r["volume_ml"]))
            for m in ("mass", "kcal_e0", "kcal_e1"):
                p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                if p is None or t is None or not t > 0:
                    ck.eq(f"{i}.ape_{m}_{f}", r[f"ape_{m}_{f}"], "")
                else:
                    ck.eq(f"{i}.ape_{m}_{f}", r[f"ape_{m}_{f}"], 100 * abs(p / t - 1))
                    ck.eq(f"{i}.sgn_{m}_{f}", r[f"sgn_{m}_{f}"], 100 * (p / t - 1))
            for e in ("e0", "e1"):
                ck.eq(f"{i}.kcal_{e}_{f}", float(r[f"kcal_{e}_{f}"] or 0), float(r[f"kcal100_{e}"] or 0) * float(r[f"mass_{f}"]) / 100.0)
        for f in ("F1", "F2", "L"):
            for m in ("mass", "kcal_e0", "kcal_e1"):
                h = hw[f][f"{m}|{r['src_' + f]}"]["h"]
                p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                ck.eq(f"{i}.h_{m}_{f}", r[f"h_{m}_{f}"], h)
                if p is None or t is None or not t > 0:
                    ck.eq(f"{i}.cov_{m}_{f}", r[f"cov_{m}_{f}"], "")
                    continue
                state = cov_state(p, t, h)
                if state == "tie":
                    ties.append(f"{i}.cov_{m}_{f}")
                    ck.n += 1
                    if r[f"cov_{m}_{f}"] not in ("0", "1"):
                        ck.bad.append(f"{i}.cov_{m}_{f}: {r[f'cov_{m}_{f}']!r} is neither 0 nor 1")
                else:
                    ck.eq(f"{i}.cov_{m}_{f}", r[f"cov_{m}_{f}"], "1" if state == "in" else "0")
    # (ii) every leave-one-out prediction from train.csv alone
    ids_tr = [t["id"] for t in train_all]
    ck.n += 1
    if ids_tr != sorted(set(ids_tr)):
        ck.bad.append("train.csv: the ids are not unique and sorted")
    train = []
    for t in sorted((t for t in train_all if t["mass_ok"] == "1"), key=lambda t: t["id"]):
        dt, ds = float(t["d_true"]), float(t["d_S"])
        train.append({"id": t["id"], "category": t["category"], "family": t["family"], "d_S": ds, "lnr": math.log(dt / ds)})
    tr_by = {t["id"]: t for t in train_all}
    for r in rows:
        i = r["id"]
        p = loo_prediction(train, r)
        ck.eq(f"{i}.src_L", r["src_L"], p["src"])
        ck.eq(f"{i}.d_L (from train.csv)", r["d_L"], p["d"])
        ck.eq(f"{i}.mass_L (from train.csv)", r["mass_L"], p["mass"])
        ck.eq(f"{i}.row_n_L", r["row_n_L"], "" if p["n"] is None else str(p["n"]))
        ck.eq(f"{i}.n_train_L", r["n_train_L"], str(p["n_train"]))
        ck.eq(f"{i}.t2_L", r["t2_L"], p["t2"])
        ck.eq(f"{i}.s2_L", r["s2_L"], p["s2"])
        t = tr_by.get(i)
        ck.n += 1
        if t is None or t["scored"] != "1":
            ck.bad.append(f"{i}: not listed as scored in train.csv")
            continue
        for col_o, col_t in (("d_true", "d_true"), ("d_S", "d_S"), ("mass_ok", "mass_ok"), ("category", "category"), ("volume_ml", "volume_ml"), ("mass_g", "mass_g")):
            ck.eq(f"{i}.{col_o} vs train.csv", r[col_o], t[col_t])
    ck.n += 1
    if {t["id"] for t in train_all if t["scored"] == "1"} != {r["id"] for r in rows}:
        ck.bad.append("the scored ids of train.csv differ from the ids of objects.csv")
    # (iii) cells
    have = {key(c, ("line", "stratum", "function", "measure", "kind")): c for c in read_csv(d / "cells.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r) and r["loo_row"] == "1"]
        specs = [(sk, [r for r in prow if STRATA[sk](r)], "all") for sk in STRATA]
        if lk in KIND_LINES:
            specs += [("all", [r for r in prow if r["kind"] == kd], kd) for kd in sorted({r["kind"] for r in prow})]
        for sk, sel, kind in specs:
            for m in measures:
                for f in FUNCS_BY[sk if kind == "all" else "all"]:
                    v = valid(sel, f, m)
                    if not v:
                        continue
                    k = (lk, sk, f, m, kind)
                    expected.add(k)
                    c = have.get(k)
                    if c is None:
                        ck.bad.append(f"cell missing: {k}")
                        continue
                    st = stats(v)
                    for name, val in st.items():
                        ck.eq(f"cell {k}.{name}", c[name], val)
                    ck.eq(f"cell {k}.assessed", c["assessed"], "yes" if st["n_fam"] >= 5 else "not assessed (fewer than 5 families)")
                    ck.n += 1
                    if not (float(c["median_ape_lo"]) <= float(c["median_ape"]) + 1e-9 and float(c["median_ape"]) <= float(c["median_ape_hi"]) + 1e-9):
                        ck.bad.append(f"cell {k}: median interval does not bracket the point")
    ck.bad += [f"cell present but not expected: {k}" for k in sorted(set(have) - expected)]
    # paired
    have = {key(c, ("line", "stratum", "measure", "A", "B")): c for c in read_csv(d / "paired.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r) and r["loo_row"] == "1"]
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
    # coverage
    have = {key(c, ("line", "stratum", "function", "quantity")): c for c in read_csv(d / "coverage.csv")}
    expected = set()
    for lk, (pop, measures) in LINES.items():
        prow = [r for r in rows if POP[pop](r) and r["loo_row"] == "1"]
        for sk in STRATA:
            sel = [r for r in prow if STRATA[sk](r)]
            for m in measures:
                for f in COV_FUNCS:
                    it = []
                    for r in sel:
                        p, t = num(r[PRED[m].format(f=f)]), num(r[TRUTH[m]])
                        if p is not None and t is not None and t > 0:
                            h = hw[f][f"{m}|{r['src_' + f]}"]["h"]
                            it.append((cov_state(p, t, h), r["family"], r["src_" + f], h, r[f"cov_{m}_{f}"]))
                    if not it:
                        continue
                    k = (lk, sk, f, m)
                    expected.add(k)
                    c = have.get(k)
                    if c is None:
                        ck.bad.append(f"coverage missing: {k}")
                        continue
                    hs = {x[3] for x in it}
                    sure, ties_k = sum(1 for x in it if x[0] == "in"), sum(1 for x in it if x[0] == "tie")
                    for name, val in (("n", len(it)), ("n_fam", len({x[1] for x in it})), ("source", "+".join(sorted({x[2] for x in it}))), ("h", next(iter(hs)) if len(hs) == 1 else "")):
                        ck.eq(f"coverage {k}.{name}", c[name], val)
                    ck.n += 1
                    if not (sure <= float(c["n_covered"]) <= sure + ties_k):                      # the covered count: the objects inside, plus those that sit on the boundary (either flag)
                        ck.bad.append(f"coverage {k}.n_covered: {c['n_covered']!r} not between {sure} and {sure + ties_k}")
                    ck.eq(f"coverage {k}.n_covered vs the flags of objects.csv", c["n_covered"], sum(int(x[4]) for x in it))
                    ck.eq(f"coverage {k}.share", c["share"], float(c["n_covered"]) / len(it))
    ck.bad += [f"coverage present but not expected: {k}" for k in sorted(set(have) - expected)]
    # (iv) categories, the objects without a leave-one-out row
    have = {c["category"]: c for c in read_csv(d / "categories.csv")}
    cats = sorted({r["category"] for r in rows})
    ck.n += 1
    if set(have) != set(cats):
        ck.bad.append(f"categories.csv lists {len(have)} categories, objects.csv has {len(cats)}")
    for cat in cats:
        c = have.get(cat)
        if c is None:
            continue
        sub = [r for r in rows if r["category"] == cat]
        q = [r for r in sub if r["mass_ok"] == "1" and r["loo_row"] == "1"]
        ck.eq(f"category {cat}.n_all", c["n_all"], len(sub))
        ck.eq(f"category {cat}.n_mass_ok", c["n_mass_ok"], sum(1 for r in sub if r["mass_ok"] == "1"))
        ck.eq(f"category {cat}.n_q2x", c["n_q2x"], len(q))
        ck.eq(f"category {cat}.n_no_loo_row", c["n_no_loo_row"], sum(1 for r in sub if r["loo_row"] == "0"))
        ck.eq(f"category {cat}.d_true_gmean", c["d_true_gmean"], gmean([float(r["d_true"]) for r in q]) if q else "")
        ck.eq(f"category {cat}.d_L_gmean", c["d_L_gmean"], gmean([float(r["d_L"]) for r in q]) if q else "")
        ck.eq(f"category {cat}.bias_L_pct", c["bias_L_pct"], 100.0 * (gmean([float(r["mass_L"]) / float(r["mass_g"]) for r in q]) - 1.0) if q else "")
        ck.eq(f"category {cat}.median_ape_L", c["median_ape_L"], median([float(r["ape_mass_L"]) for r in q]) if q else "")
    have = {c["id"]: c for c in read_csv(d / "no_loo_row.csv")}
    want = {r["id"]: r for r in rows if r["loo_row"] == "0"}
    ck.n += 1
    if set(have) != set(want):
        ck.bad.append(f"no_loo_row.csv lists {len(have)} objects, objects.csv has {len(want)} without a leave-one-out row")
    for i, r in want.items():
        c = have.get(i)
        if c is None:
            continue
        for col in ("category", "status", "mass_ok", "mass_g", "mass_S", "ape_mass_S", "sgn_mass_S"):
            ck.eq(f"no_loo_row {i}.{col}", c[col], r[col])
        ck.eq(f"no_loo_row {i}.reason", c["reason"] if c["reason"] in NO_ROW_REASONS else "?", c["reason"])
    # the hash list
    sums = {ln.split()[1]: ln.split()[0] for ln in (d / "SHA256SUMS.txt").read_text().splitlines()}
    ck.eq("SHA256SUMS file list", ",".join(sorted(sums)), ",".join(sorted(OUTPUT_FILES)))
    for n, h in sums.items():
        ck.eq(f"sha256 {n}", hashlib.sha256((d / n).read_bytes()).hexdigest(), h)
    msg = f"independent check of {d}: {ck.n} checks, {len(ck.bad)} mismatches"
    print(msg)
    print(f"   coverage flags decided by rounding (the sheet value sits on the boundary of its range within 1e-9, either flag accepted): {len(ties)}" + (f" ({', '.join(ties[:6])})" if ties else ""))
    for b in ck.bad[:20]:
        print("  ", b)
    return 0 if not ck.bad else 1


if __name__ == "__main__":
    sys.exit(main())
