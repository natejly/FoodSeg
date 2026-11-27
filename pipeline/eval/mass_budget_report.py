"""Tables for MASS_BUDGET.md from a rows CSV written by mass_budget.py (before or after a table change).

    python mass_budget_report.py ROWS.csv [--compare OTHER_ROWS.csv] [--split all|dev|held]
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict

import numpy as np

NUM = ["w", "V", "d_true", "V_pipe", "carved", "d_o", "m_pipe_o", "m_pipe_p", "m_Vo_o", "m_Vo_p", "e_tot", "e_table", "e_name", "e_vol",
       "kcal_gt"]


def load(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in NUM:
            r[k] = float(r[k])
        for k in ("bowl", "watertight", "noise", "name_empty"):
            r[k] = int(r[k])
        for k in ("kcal_pg_o", "kcal_pg_p", "kcal_code_pg"):
            r[k] = float(r[k]) if r[k] != "" else None
    return rows


def ape(m, w):
    return np.abs(np.asarray(m) / np.asarray(w) - 1) * 100


def stat(a):
    a = np.asarray(a)
    return f"{np.median(a):.1f} / {np.mean(a):.1f} / {np.percentile(a, 90):.0f}"


def plausible(r):
    """physical filter: d_true must lie in [0.15, 1.6] g/mL (nothing edible but sugar/chocolate/salt exceeds it)."""
    return 0.15 <= r["d_true"] <= 1.6


def boot_paired(a, b, n=10000, seed=0):
    """median(a) - median(b) with a paired object bootstrap; returns (diff, lo, hi)."""
    a, b = np.asarray(a), np.asarray(b)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (n, len(a)))
    d = np.median(a[idx], 1) - np.median(b[idx], 1)
    return np.median(a) - np.median(b), np.percentile(d, 2.5), np.percentile(d, 97.5)


def ladder(rows, title):
    w = [r["w"] for r in rows]
    cfg = [("pipeline (pipeline volume, predicted name, table)", "m_pipe_p"), ("oracle name only", "m_pipe_o"),
           ("oracle volume only (pred name)", "m_Vo_p"), ("oracle volume + oracle name = density-table error", "m_Vo_o")]
    out = [f"### {title} (n={len(rows)})", "", "| configuration | median / mean / p90 APE % | median signed % |", "|---|---|---|"]
    for lab, k in cfg:
        m = [r[k] for r in rows]
        out.append(f"| {lab} | {stat(ape(m, w))} | {np.median((np.array(m) / np.array(w) - 1) * 100):+.1f} |")
    d_true_m = [r["V_pipe"] * r["d_true"] for r in rows]
    out.append(f"| oracle density only (pipeline volume x true density) = volume error | {stat(ape(d_true_m, w))} | "
               f"{np.median((np.array(d_true_m) / np.array(w) - 1) * 100):+.1f} |")
    out.append("| all three oracles | 0 | 0 |")
    return out


def shares(rows, title):
    e = np.array([r["e_tot"] for r in rows])
    comps = {k: np.array([r[k] for r in rows]) for k in ("e_vol", "e_name", "e_table")}
    v = e.var()
    out = [f"### {title}: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)", "",
           "| component | std of ln | share |", "|---|---|---|"]
    for k, lab in (("e_vol", "pipeline volume"), ("e_name", "pipeline name -> density"), ("e_table", "density table at oracle name/volume")):
        out.append(f"| {lab} | {comps[k].std():.3f} | {np.cov(comps[k], e)[0, 1] / v * 100:.0f} % |")
    out.append(f"| total | {e.std():.3f} | 100 % |")
    return out


def anova(rows):
    """Split the density-table error ln(m[V_gt, oracle name] / w) into between-category (bias, fixable) and within-category (spread)."""
    cats = defaultdict(list)
    for r in rows:
        cats[r["cat"]].append(r["e_table"])
    allv = np.array([x for v in cats.values() for x in v])
    ss_t = ((allv - allv.mean()) ** 2).sum()
    ss_w = sum(((np.array(v) - np.mean(v)) ** 2).sum() for v in cats.values())
    ss_b = ss_t - ss_w
    # also the mean-squared table error split: mean(e^2) = bias^2 (category mean) + spread
    ms = np.mean(allv ** 2)
    ms_b = np.mean(np.concatenate([[np.mean(v)] * len(v) for v in cats.values()]) ** 2)
    return dict(ss_b=ss_b / ss_t, ss_w=ss_w / ss_t, ms=ms, ms_b=ms_b / ms, ms_w=1 - ms_b / ms,
                sd_within=math.sqrt(ss_w / (len(allv) - len(cats))), n=len(allv), k=len(cats))


def floor(rows):
    """Density-lookup floor with oracle volume: predict each object's density by the mean of its OTHER category members (LOO) / all members."""
    cats = defaultdict(list)
    for r in rows:
        cats[r["cat"]].append(r)
    loo, ins = [], []
    for rs in cats.values():
        d = np.array([r["d_true"] for r in rs])
        for i in range(len(rs)):
            ins.append(abs(d.mean() / d[i] - 1) * 100)
            if len(rs) > 1:
                loo.append(abs(np.delete(d, i).mean() / d[i] - 1) * 100)
    return loo, ins


def per_category(rows):
    cats = defaultdict(list)
    for r in rows:
        cats[r["cat"]].append(r)
    out = []
    for c, rs in sorted(cats.items()):
        x = np.array([r["e_table"] for r in rs])            # ln(m_table / w)  (table error at oracle volume + name)
        dt = np.array([r["d_true"] for r in rs])
        cv = np.std(np.log(dt), ddof=1) if len(rs) > 1 else float("nan")
        out.append(dict(cat=c, n=len(rs), kind=rs[0]["kind_o"], row=rs[0]["row_o"][:24], d_table=np.mean([r["m_Vo_o"] / r["V"] for r in rs]),
                        d_true=np.exp(np.mean(np.log(dt))), cv=cv, bias=(np.exp(x.mean()) - 1) * 100, spread=(np.exp(x.std(ddof=1)) - 1) * 100 if len(rs) > 1 else float("nan"),
                        impl=int(sum(not plausible(r) for r in rs))))
    return out


def kcal_block(rows, title):
    def kc(r, which):
        pg = r["kcal_pg_p"] if which == "p" else r["kcal_pg_o"]
        return None if pg is None else r["m_pipe_p" if which == "p" else "m_pipe_o"] * pg
    out = [f"### {title}", "", "| configuration | n | median / mean / p90 kcal APE % | median signed % |", "|---|---|---|---|"]
    for lab, f in (("pipeline: predicted name, pipeline volume", lambda r: kc(r, "p")),
                   ("oracle name, pipeline volume", lambda r: kc(r, "o")),
                   ("oracle name, oracle mass (true weight x FNDDS(name)) = nutrient-lookup floor",
                    lambda r: None if r["kcal_pg_o"] is None else r["w"] * r["kcal_pg_o"]),
                   ("oracle name, density table only (oracle volume)", lambda r: None if r["kcal_pg_o"] is None else r["m_Vo_o"] * r["kcal_pg_o"])):
        v = [(f(r), r["kcal_gt"]) for r in rows]
        v = [(a, g) for a, g in v if a is not None and g > 0]
        a = np.array([x[0] for x in v])
        g = np.array([x[1] for x in v])
        out.append(f"| {lab} | {len(v)} | {stat(ape(a, g))} | {np.median((a / g - 1) * 100):+.1f} |")
    return out


def compare(before, after, split):
    """Paired object bootstrap of median-APE differences (after - before), mass and kcal, pipeline names."""
    B = {r["key"]: r for r in before if not r["bowl"]}
    out = [f"### before -> after, {split} (n objects below), median APE %, difference after - before with 95 % paired bootstrap CI", "",
           "| metric | n | before | after | diff [CI] |", "|---|---|---|---|---|"]
    A = [r for r in after if not r["bowl"] and (split == "all" or r["split"] == split)]
    for lab, mk, kc in (("mass, pipeline (pred name)", "m_pipe_p", None), ("mass, oracle name", "m_pipe_o", None),
                        ("mass, oracle volume + oracle name (table only)", "m_Vo_o", None),
                        ("kcal, pipeline (pred name)", "m_pipe_p", "kcal_pg_p"), ("kcal, oracle name", "m_pipe_o", "kcal_pg_o")):
        pa, pb, ga = [], [], []
        for r in A:
            b = B[r["key"]]
            if kc:
                if r[kc] is None or b[kc] is None or r["kcal_gt"] <= 0:
                    continue
                pa.append(abs(r[mk] * r[kc] / r["kcal_gt"] - 1) * 100)
                pb.append(abs(b[mk] * b[kc] / r["kcal_gt"] - 1) * 100)
            else:
                pa.append(abs(r[mk] / r["w"] - 1) * 100)
                pb.append(abs(b[mk] / r["w"] - 1) * 100)
        d, lo, hi = boot_paired(pa, pb)
        out.append(f"| {lab} | {len(pa)} | {np.median(pb):.1f} | {np.median(pa):.1f} | {d:+.2f} [{lo:+.2f}, {hi:+.2f}] |")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", default=None, help="BEFORE rows csv; `rows` is then the AFTER csv")
    ap.add_argument("rows")
    ap.add_argument("--split", default="all")
    ap.add_argument("--cats", action="store_true")
    a = ap.parse_args()
    if a.compare:
        before, after = load(a.compare), load(a.rows)
        for sp in ("held", "dev", "all"):
            print("\n".join(compare(before, after, sp)) + "\n")
        return
    R = [r for r in load(a.rows) if not r["bowl"]]
    S = R if a.split == "all" else [r for r in R if r["split"] == a.split]
    clean = [r for r in S if plausible(r)]
    print("\n".join(ladder(S, f"{a.split}, all non-bowl objects") + [""] + ladder(clean, f"{a.split}, GT-density-plausible objects (0.15 <= weight/volume <= 1.6)") + [""]))
    print("\n".join(shares(S, a.split) + [""] + shares(clean, a.split + " plausible") + [""]))
    for lab, rr in (("all", S), ("plausible", clean)):
        an = anova(rr)
        loo, ins = floor(rr)
        print(f"[{lab}] table error: between-category share of SS {an['ss_b'] * 100:.0f} % (bias, fixable by an entry), within {an['ss_w'] * 100:.0f} % (spread); "
              f"RMS table error {math.sqrt(an['ms']) * 100:.0f} %; pooled within-category sd(ln d_true) {an['sd_within']:.3f} (n={an['n']}, k={an['k']}); "
              f"floor LOO-category-mean density APE median/mean {np.median(loo):.1f}/{np.mean(loo):.1f}, in-sample {np.median(ins):.1f}/{np.mean(ins):.1f}")
    print()
    print("\n".join(kcal_block(S, f"kcal, {a.split}")))
    if a.cats:
        print("\n| category | n | kind | table row | d table | d true (geo mean) | within-cat sd ln d | table bias % | spread % | implausible GT |\n|---|---|---|---|---|---|---|---|---|---|")
        for c in per_category(S):
            print(f"| {c['cat']} | {c['n']} | {c['kind']} | {c['row']} | {c['d_table']:.2f} | {c['d_true']:.2f} | {c['cv']:.2f} | {c['bias']:+.0f} | {c['spread']:.0f} | {c['impl']} |")


if __name__ == "__main__":
    main()
