"""voldial_r2a_md: render the tables of round 2a (the CSVs written by tools.voldial_r2a_run) as one markdown report.  pandas only.

    python -m tools.voldial_r2a_md results/voldial/round2a/tables results/voldial/round2a/round2a_report.md [--title TEXT]

Every number in the report is copied from a CSV of the tables directory (named under each table).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval.voldial_score import md_table

CTX_ORDER = ["T0", "T2", "T6", "T0plane+T6carve", "T0plane+T6gate", "T0plane+T2plane"]
FAM_ORDER = ["F2", "F9", "BL", "TS", "F34", "P3", "P5", "F5", "F5F34"]
FAM_TEXT = {"F2": "F2 estimator", "F9": "F9 underside k", "BL": "blend plane + carve", "TS": "two-scan blend", "F34": "F3 x F4 (offline)", "P3": "P3 tau", "P5": "P5 h", "F5": "F5 margin x votes", "F5F34": "F5 x F3 x F4"}


def f1(x) -> str:
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.1f}"


def ci(x, lo, hi) -> str:
    return "" if pd.isna(x) else f"{x:.1f} [{lo:.1f}, {hi:.1f}]"


def sd(x, lo, hi) -> str:
    """A paired difference with its interval; '*' when the interval excludes 0."""
    if pd.isna(x):
        return ""
    star = "" if lo <= 0 <= hi else " *"
    return f"{x:+.1f} [{lo:+.1f}, {hi:+.1f}]{star}"


def yn(x) -> str:
    return "" if pd.isna(x) else ("yes" if bool(x) else "no")


def families_table(f: pd.DataFrame, g3: pd.DataFrame | None, masks: str, pop: str, ctxs=None) -> pd.DataFrame:
    d = f[(f["masks"] == masks) & (f["pop"] == pop)]
    rows = []
    g3m = {} if g3 is None or not len(g3) else g3.set_index("config")["g3"].to_dict()
    for ctx in (ctxs or CTX_ORDER):
        for fam in FAM_ORDER:
            r = d[(d["context"] == ctx) & (d["family"] == fam)]
            if not len(r):
                continue
            r = r.iloc[0]
            if "+" in ctx:
                vs_plane = "first: " + sd(r["d_plane_first"], r["d_plane_first_lo"], r["d_plane_first_hi"]) + " / later: " + sd(r["d_plane_later"], r["d_plane_later_lo"], r["d_plane_later_hi"])
            else:
                vs_plane = sd(r["d_plane"], r["d_plane_lo"], r["d_plane_hi"])
            rows.append({"context": ctx, "family": FAM_TEXT[fam], "best (in-sample, rule of 0.7)": r["best"], "const": int(r["changes"]), "score [95 %]": ci(r["score"], r["score_lo"], r["score_hi"]),
                         "ip / v3b": f"{r['median_ip']:.1f} / {r['median_v3b']:.1f}", "signed ip / v3b": f"{r['signed_ip']:+.1f} / {r['signed_v3b']:+.1f}",
                         "vs gate": sd(r["d_gate"], r["d_gate_lo"], r["d_gate_hi"]), "vs plane": vs_plane,
                         "LOCO [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "LOCO vs gate": sd(r["loco_d_gate"], r["loco_d_gate_lo"], r["loco_d_gate_hi"]),
                         "G1 / G2 (in-sample)": f"{yn(r['g1'])} / {yn(r['g2'])}", "G1 / G2 (LOCO)": f"{yn(r['loco_g1'])} / {yn(r['loco_g2'])}", "G3 (real)": ("" if r["best"] not in g3m or pd.isna(g3m[r["best"]]) else yn(g3m[r["best"]])),
                         "grid edge": "" if pd.isna(r["edges"]) else str(r["edges"]), "folds at stock / 21": f"{int(r['folds_stock'])}"})
    return pd.DataFrame(rows).fillna("")


def ranked_all_table(ra: pd.DataFrame, pop: str, compact: bool = False) -> pd.DataFrame:
    """ONE ranked list of a population (`ranked_all.csv`): the best setting of every family and the references of every capture, ranked by the leave-one-category-out score.  Rows that are the same configuration
    with the same numbers (for example plain plane closing as the best setting of three families and as the reference) are one row that names all of them."""
    d = ra[ra["pop"] == pop].sort_values("rank")
    key = ["context", "config", "loco_score", "loco_lo", "loco_hi", "loco_signed_ip", "loco_signed_v3b", "g1_loco", "g2_loco"]
    rows = []
    for _, g in d.groupby(key, sort=False, dropna=False):
        r = g.iloc[0]
        pair = "+" in r["context"]
        if pair:
            vs_plane = "first: " + sd(r.get("d_plane_first"), r.get("d_plane_first_lo"), r.get("d_plane_first_hi")) + " / later: " + sd(r.get("d_plane_later"), r.get("d_plane_later_lo"), r.get("d_plane_later_hi"))
        else:
            vs_plane = sd(r.get("d_plane"), r.get("d_plane_lo"), r.get("d_plane_hi"))
        sam = ci(r.get("sam_score"), r.get("sam_lo"), r.get("sam_hi")) if pd.notna(r.get("sam_score")) else ""
        sam_sg = f"{r['sam_signed_ip']:+.1f} / {r['sam_signed_v3b']:+.1f}" if pd.notna(r.get("sam_score")) else ""
        names = [FAM_TEXT.get(x.family, x.family) if x.kind == "family best" else f"reference ({x.family})" for x in g.itertuples()]
        label = (f"{r['config']} ({', '.join(names)})").replace("|", "\\|")
        rows.append({"rank": int(g["rank"].min()), "capture": r["context"], "configuration": label, "const": int(r["changes"]), "score [95 %] (LOCO)": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]),
                     "ip / v3b": f"{r['loco_median_ip']:.1f} / {r['loco_median_v3b']:.1f}", "signed ip / v3b": f"{r['loco_signed_ip']:+.1f} / {r['loco_signed_v3b']:+.1f}", "vs plane": vs_plane,
                     "vs gate": sd(r.get("d_gate"), r.get("d_gate_lo"), r.get("d_gate_hi")), "G1 / G2": f"{yn(r['g1_loco'])} / {yn(r['g2_loco'])}", "G3 (real)": yn(r.get("g3_real")),
                     "grid edge (best / folds)": "; ".join(x for x in (str(r["edges_best"]) if pd.notna(r["edges_best"]) else "", str(r["edges_folds"]) if pd.notna(r["edges_folds"]) else "") if x),
                     "SAM masks score [95 %]": sam, "SAM signed ip / v3b": sam_sg})
    t = pd.DataFrame(rows).sort_values("rank", kind="stable").fillna("")
    if compact:                       # the table of docs/VOL_DIAL.md section 4: no paired difference to the gate, no SAM signed medians, the grid edges of the best setting only
        t = t.drop(columns=["vs gate", "SAM signed ip / v3b"])
        t["grid edge (best / folds)"] = [x.split("; ")[0] for x in t["grid edge (best / folds)"]]
        t = t.rename(columns={"grid edge (best / folds)": "grid edge of the best setting"})
    return t


def g3_f5_table(g: pd.DataFrame) -> pd.DataFrame:
    """G3 of every F5 knob set (`g3_f5_sets.csv`): the absolute error of each of the four real cells under the set against the weighed truth, with the stock gate's error in the last row; passes when no cell is worse than stock by more than 2 points."""
    cells = [c[len("ape_"):] for c in g.columns if c.startswith("ape_")]

    def lab(c: str) -> str:
        scan, item = c.split(":", 1)
        return f"{item} ({'A' if '212836' in scan else 'B'})"
    rows = []
    for _, r in g.iterrows():
        if pd.isna(r.get("g3")):
            continue
        row = {"configuration": str(r["config"]).replace("|", "\\|"), "G3": yn(r["g3"]), "worst excess over stock (points)": f"{r['worst_excess_points']:.2f}"}
        for c in cells:
            row[lab(c)] = f"{r['ape_' + c]:.1f}"
        rows.append(row)
    if len(g):
        r0 = g.iloc[0]
        row = {"configuration": "shipped gate (stock)", "G3": "", "worst excess over stock (points)": ""}
        for c in cells:
            row[lab(c)] = f"{r0['stock_' + c]:.1f}"
        rows.append(row)
    return pd.DataFrame(rows).fillna("")


def rank_tables(rk: pd.DataFrame, masks: str, pop: str, top: int = 8) -> dict[str, pd.DataFrame]:
    out = {}
    d = rk[(rk["masks"] == masks) & (rk["pop"] == pop)]
    for ctx in CTX_ORDER:
        r = d[d["context"] == ctx].sort_values("rank", key=lambda s: s.replace(0, 10 ** 6)).head(top + 3)
        if not len(r):
            continue
        out[ctx] = pd.DataFrame({"rank": r["rank"], "configuration": r["config"], "families": r["family"], "const": r["changes"], "score [95 %]": [ci(a, b, c) for a, b, c in zip(r["score"], r["score_lo"], r["score_hi"])],
                                 "ip / v3b": [f"{a:.1f} / {b:.1f}" for a, b in zip(r["median_ip"], r["median_v3b"])], "signed ip / v3b": [f"{a:+.1f} / {b:+.1f}" for a, b in zip(r["signed_ip"], r["signed_v3b"])],
                                 "p90 ip / v3b": [f"{a:.0f} / {b:.0f}" for a, b in zip(r["p90_ip"], r["p90_v3b"])], "G1": [yn(x) for x in r["g1"]], "G2": [yn(x) for x in r["g2"]],
                                 "rule (guarded / not)": [f"{int(a)} / {int(b)}" for a, b in zip(r["rule_guarded"], r["rule_unguarded"])]})
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tables", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--title", default="Round 2a: tuning the existing estimators on DEV (docs/VOL_DIAL.md A4)")
    a = ap.parse_args(argv)
    T = a.tables
    f = pd.read_csv(T / "families_best.csv")
    rk = pd.read_csv(T / "ranked.csv")
    g3 = pd.read_csv(T / "g3.csv") if (T / "g3.csv").exists() and (T / "g3.csv").stat().st_size > 5 else None
    ident = json.loads((T / "identity.json").read_text()) if (T / "identity.json").exists() else {}
    meta = json.loads((T / "meta.json").read_text()) if (T / "meta.json").exists() else {}
    out = [f"# {a.title}\n", "Scores are the worse of the two sensors' median APE in % (rung B); intervals are 95 % category-cluster bootstrap (B = 10 000, the same draws for every configuration); `*` = the paired interval excludes 0; "
          "LOCO = leave-one-category-out score of the rule applied inside the family; `const` = changed constants (docs/VOL_DIAL.md A4 readings item 6).\n"]
    out.append("## 0. Identity and verification gates (`identity.json`)\n\n```json\n" + json.dumps({k: v for k, v in ident.items() if k != "offline_identity_at_stock"}, indent=1, default=float)[:6000] + "\n```\n")
    if "offline_identity_at_stock" in ident:
        out.append(f"Offline identity at stock on every row (GT and SAM, three captures): ok = {ident.get('offline_identity_ok')}.\n")
    out.append("Contexts built: " + json.dumps({k: v for k, v in meta.get("contexts_gt", {}).items()}, default=str)[:1500] + "\n")
    n = 1
    ra = pd.read_csv(T / "ranked_all.csv") if (T / "ranked_all.csv").exists() else None
    if ra is not None and len(ra):
        for pop, ptxt in (("all", "all items"), ("ge20", "items of 20 mL and above")):
            n += 1
            out.append(f"## {n}. ONE ranked list, {ptxt} (`ranked_all.csv`): the best setting of every family (rule of 0.7 in-sample) and the references of every capture, ranked by the leave-one-category-out score "
                       "(the worse sensor's median APE of the held-out predictions; a reference has no fitted constant); `vs plane` = the paired difference of the LOCO score to plain plane closing at the same capture "
                       "(two-scan blends: to plane closing of the first and of the later capture), `*` = interval excludes 0; guards on the LOCO predictions; SAM masks = the same configuration scored on the SAM-mask rows where they exist\n\n"
                       + md_table(ranked_all_table(ra, pop)))
    for masks in ("gt", "sam"):
        if not len(f[f["masks"] == masks]):
            continue
        for pop, ptxt in (("all", "all items"), ("ge20", "items of 20 mL and above")):
            n += 1
            out.append(f"## {n}. Best setting per family, masks {masks}, {ptxt} (`families_best.csv`)\n\n" + md_table(families_table(f, g3, masks, pop)))
    for pop, ptxt in (("all", "all items"), ("ge20", "items of 20 mL and above")):
        n += 1
        out.append(f"## {n}. Ranked list, ground-truth masks, {ptxt} (`ranked.csv`; `rule` = position among the first three candidates of the rule of 0.7 with / without G1 and G2)\n")
        for ctx, t in rank_tables(rk, "gt", pop).items():
            out.append(f"**{ctx}**\n\n" + md_table(t))
    g3f = pd.read_csv(T / "g3_f5_sets.csv") if (T / "g3_f5_sets.csv").exists() and (T / "g3_f5_sets.csv").stat().st_size > 5 else None
    if g3f is not None and len(g3f):
        n += 1
        out.append(f"## {n}. Guard G3 on the four real cells for every F5 knob set (hidden = shell = 1; `g3_f5_sets.csv`; error in % against the weighed truth, A = scan 20261017_212836, B = scan 20261017_213105)\n\n" + md_table(g3_f5_table(g3f)))
    u = pd.read_csv(T / "union_loco.csv") if (T / "union_loco.csv").exists() else None
    if u is not None and len(u):
        n += 1
        t = pd.DataFrame({"masks": u["masks"], "context": u["context"], "pop": u["pop"], "configs": u["configs"], "LOCO without guards": [ci(a, b, c) for a, b, c in zip(u["unguarded_score"], u["unguarded_lo"], u["unguarded_hi"])],
                          "vs gate": [sd(a, b, c) for a, b, c in zip(u["unguarded_d_gate"], u["unguarded_d_gate_lo"], u["unguarded_d_gate_hi"])], "LOCO with G1 / G2": u["guarded_score"].map(f1),
                          "folds not stock (guarded)": u["guarded_folds_not_stock"]})
        out.append(f"## {n}. The whole procedure over every configuration of a context (information, nothing is chosen; `union_loco.csv`)\n\n" + md_table(t))
    s = pd.read_csv(T / "sam_shortlist.csv") if (T / "sam_shortlist.csv").exists() else None
    if s is not None and len(s):
        n += 1
        cols = [c for c in ("context", "pop", "config", "rule", "changes", "gt_masks_score", "score", "score_lo", "score_hi", "median_ip", "median_v3b", "signed_ip", "signed_v3b", "d_gate", "d_gate_lo", "d_gate_hi", "note") if c in s.columns]
        t = s[cols].copy()
        out.append(f"## {n}. The short list with the chain's SAM masks (`sam_shortlist.csv`)\n\n" + md_table(t, "{:.2f}"))
    e = T / "extended_f34.csv"
    if e.exists():
        n += 1
        out.append(f"## {n}. Descriptive only, NOT part of A4: the best (h, s) over a wider grid (`extended_f34.csv`)\n\n" + md_table(pd.read_csv(e), "{:.2f}"))
    a.out.write_text("\n".join(out))
    print(f"wrote {a.out} ({a.out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
