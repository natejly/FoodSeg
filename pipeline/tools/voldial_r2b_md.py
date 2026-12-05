"""voldial_r2b_md: the markdown tables of round 2b (docs/VOL_DIAL_F7.md) rendered from the csv files of `tools.voldial_r2b_run tables` / `sam` (no number is typed by hand).

    python -m tools.voldial_r2b_md --tables results/voldial/round2b/tables [--sam results/voldial/round2b/tables_sam] --out results/voldial/round2b/round2b_report.md
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from eval.voldial_score import md_table as _md_table

VAR_LABEL = {"on_carve": "H_on_carve", "only": "H_only", "deep": "H_deep", "free": "H_free"}
CAPS = ("T0", "T2", "T6")


def md_table(df: pd.DataFrame, fmt: str = "{:.2f}") -> str:
    """eval.voldial_score.md_table with the pipes of configuration names turned into blanks (a pipe would split a markdown cell)."""
    if df is not None and len(df):
        df = df.copy()
        for c in df.columns:
            if df[c].dtype == object:
                df[c] = df[c].map(lambda x: x.replace("|", " ") if isinstance(x, str) else x)
    return _md_table(df, fmt)


def edges(a, b) -> str:
    parts = [x for x in (a, b) if isinstance(x, str) and x]
    return "; ".join(parts) if parts else "-"


def f(x, nd: int = 1) -> str:
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


def ci(x, lo, hi, nd: int = 1) -> str:
    return "" if x is None or not np.isfinite(x) else f"{x:.{nd}f} [{f(lo, nd)}, {f(hi, nd)}]"


def diff(x, lo, hi, flag, nd: int = 1) -> str:
    s = ci(x, lo, hi, nd)
    return s + (" *" if flag in ("below", "above") else "") if s else ""


def two(a, b, nd: int = 1) -> str:
    return f"{f(a, nd)} / {f(b, nd)}"


def _sel(df: pd.DataFrame, **kw) -> pd.DataFrame:
    for k, v in kw.items():
        df = df[df[k] == v]
    return df


def best_table(hv: pd.DataFrame, pop: str, rung: str) -> pd.DataFrame:
    rows = []
    for cap in CAPS:
        g = _sel(hv, population=pop, rung=rung, capture=cap)
        if not len(g):
            continue
        for var in ("on_carve", "only", "deep", "free"):
            r = g[g["variant"] == var]
            if not len(r):
                continue
            r = r.iloc[0]
            rows.append({"capture": cap, "variant": VAR_LABEL[var], "rule pick (in-sample)": f"{r['pick_setting']}: {ci(r['pick_score'], r['pick_lo'], r['pick_hi'])}", "strict pick": f"{r['strict_setting']}: {f(r['strict_score'])}",
                         "LOCO rule: median APE [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "signed ip / v3b": two(r["loco_signed_ip"], r["loco_signed_v3b"]), "p90 ip / v3b": two(r["loco_p90_ip"], r["loco_p90_v3b"]),
                         "minus plane [95 %]": diff(r["loco_minus_plane"], r["loco_minus_plane_lo"], r["loco_minus_plane_hi"], r["loco_minus_plane_excl0"]),
                         "minus gate [95 %]": diff(r["loco_minus_gate"], r["loco_minus_gate_lo"], r["loco_minus_gate_hi"], r["loco_minus_gate_excl0"]),
                         "LOCO strict": ci(r["loco_strict_score"], r["loco_strict_lo"], r["loco_strict_hi"]), "fold choices (top 3)": f"{r['loco_folds']} ({int(r['loco_n_distinct'])} distinct)", "edge (pick; folds)": edges(r["pick_edge"], r["loco_fold_edges"])})
        r0 = g.iloc[0]
        rows.append({"capture": cap, "variant": "(plane closing)", "rule pick (in-sample)": "", "strict pick": "", "LOCO rule: median APE [95 %]": ci(r0["ref_plane_score"], r0["ref_plane_lo"], r0["ref_plane_hi"]),
                     "signed ip / v3b": two(r0["ref_plane_signed_ip"], r0["ref_plane_signed_v3b"]), "p90 ip / v3b": two(r0["ref_plane_p90_ip"], r0["ref_plane_p90_v3b"])})
        rows.append({"capture": cap, "variant": "(shipped gate)", "LOCO rule: median APE [95 %]": ci(r0["ref_gate_score"], r0["ref_gate_lo"], r0["ref_gate_hi"]), "signed ip / v3b": two(r0["ref_gate_signed_ip"], r0["ref_gate_signed_v3b"]),
                     "p90 ip / v3b": two(r0["ref_gate_p90_ip"], r0["ref_gate_p90_v3b"])})
    return pd.DataFrame(rows).fillna("")


def compact_table(hv: pd.DataFrame, pop: str, rung: str) -> pd.DataFrame:
    """The columns of the P and NP tables: LOCO score, minus plane and gate, the pick."""
    rows = []
    for cap in CAPS:
        for var in ("on_carve", "only", "deep", "free"):
            g = _sel(hv, population=pop, rung=rung, capture=cap, variant=var)
            if not len(g):
                continue
            r = g.iloc[0]
            rows.append({"capture": cap, "variant": VAR_LABEL[var], "rule pick (in-sample)": f"{r['pick_setting']}: {f(r['pick_score'])}", "LOCO rule [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "signed ip / v3b": two(r["loco_signed_ip"], r["loco_signed_v3b"]),
                         "p90 ip / v3b": two(r["loco_p90_ip"], r["loco_p90_v3b"]), "plane": ci(r["ref_plane_score"], r["ref_plane_lo"], r["ref_plane_hi"]), "gate": ci(r["ref_gate_score"], r["ref_gate_lo"], r["ref_gate_hi"]),
                         "minus plane": diff(r["loco_minus_plane"], r["loco_minus_plane_lo"], r["loco_minus_plane_hi"], r["loco_minus_plane_excl0"])})
    return pd.DataFrame(rows)


def blend_table(bl: pd.DataFrame, pop: str, rung: str, two_scan: bool) -> pd.DataFrame:
    rows = []
    for cap in CAPS:
        for var in ("on_carve", "only", "deep", "free"):
            g = _sel(bl, population=pop, rung=rung, capture=cap, variant=var)
            if not len(g):
                continue
            r = g.iloc[0]
            row = {"capture": cap, "variant": VAR_LABEL[var], "rule pick (in-sample)": f"{r['pick_setting']}: {ci(r['pick_score'], r['pick_lo'], r['pick_hi'])}", "strict pick": f"{r['strict_setting']}: {f(r['strict_score'])}",
                   "LOCO rule [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "signed ip / v3b": two(r["loco_signed_ip"], r["loco_signed_v3b"]), "p90 ip / v3b": two(r["loco_p90_ip"], r["loco_p90_v3b"]),
                   "minus plane": diff(r["loco_minus_plane"], r["loco_minus_plane_lo"], r["loco_minus_plane_hi"], r["loco_minus_plane_excl0"]), "minus gate": diff(r["loco_minus_gate"], r["loco_minus_gate_lo"], r["loco_minus_gate_hi"], r["loco_minus_gate_excl0"])}
            if two_scan:
                row["minus plane at T0"] = diff(r["loco_minus_plane_T0"], r["loco_minus_plane_T0_lo"], r["loco_minus_plane_T0_hi"], r["loco_minus_plane_T0_excl0"])
            row["fold choices"] = f"{r['loco_folds']} ({int(r['loco_n_distinct'])} distinct)"
            row["edge (pick; folds)"] = edges(r["pick_edge"], r["loco_fold_edges"])
            rows.append(row)
    return pd.DataFrame(rows)


def robust_table(rb: pd.DataFrame, pop: str, rung: str) -> pd.DataFrame:
    g = _sel(rb, population=pop, rung=rung).copy()
    g["variant"] = g["variant"].map(VAR_LABEL)
    g = g[["capture", "variant", "best_setting", "best", "n_within_0.3", "n_within_1", "n_within_2", "spread", "worst_neighbour_excess"]]
    return g.sort_values(["capture", "variant"]).reset_index(drop=True)


def grid_matrix(gr: pd.DataFrame, pop: str, rung: str, cap: str, var: str) -> pd.DataFrame:
    g = _sel(gr, population=pop, rung=rung, capture=cap, variant=var)
    if not len(g):
        return pd.DataFrame()
    t = g.pivot(index="d", columns="m", values="score")
    t.index = [f"d={d:g}" for d in t.index]
    t.columns = [f"m={m}" for m in t.columns]
    return t.round(1).reset_index().rename(columns={"index": "score (worse sensor's median APE)"})


def conv_table(cv: pd.DataFrame, rung: str, pop: str = "all") -> pd.DataFrame:
    g = _sel(cv, population=pop, rung=rung)
    rows = []
    for cap in CAPS:
        for var in ("on_carve", "only", "deep", "free"):
            for cls in ("convex", "concave"):
                r = g[(g["capture"] == cap) & (g["variant"] == var) & (g["class"] == cls)]
                if not len(r):
                    continue
                r = r.iloc[0]
                rows.append({"capture": cap, "variant": VAR_LABEL[var], "class": cls, "items": int(r["n_items"]), "cat": int(r["n_cat"]), "LOCO rule [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "signed ip / v3b": two(r["loco_signed_ip"], r["loco_signed_v3b"]),
                             "plane": ci(r["ref_plane_score"], r["ref_plane_lo"], r["ref_plane_hi"]), "gate": ci(r["ref_gate_score"], r["ref_gate_lo"], r["ref_gate_hi"]),
                             "minus plane": diff(r["loco_minus_plane"], r["loco_minus_plane_lo"], r["loco_minus_plane_hi"], r["loco_minus_plane_excl0"]),
                             "class-specific LOCO": ci(r.get("class_specific_loco_score", np.nan), r.get("class_specific_lo", np.nan), r.get("class_specific_hi", np.nan))})
    return pd.DataFrame(rows)


def fixed_table(fx: pd.DataFrame, pop: str = "all") -> pd.DataFrame:
    g = _sel(fx, population=pop)
    rows = []
    for cap in CAPS:
        for var in ("on_carve", "only", "deep", "free"):
            r3 = g[(g["capture"] == cap) & (g["variant"] == var)]
            if not len(r3):
                continue
            row = {"capture": cap, "variant": VAR_LABEL[var], "setting chosen at B": r3.iloc[0]["setting_chosen_at_B"]}
            for rung in ("B", "P", "NP"):
                r = r3[r3["rung"] == rung]
                if len(r):
                    r = r.iloc[0]
                    row[f"{rung}: score [95 %]"] = ci(r["score"], r["lo"], r["hi"])
                    row[f"{rung}: minus plane"] = diff(r["minus_plane"], r["minus_plane_lo"], r["minus_plane_hi"], r["minus_plane_excl0"])
            rows.append(row)
    return pd.DataFrame(rows)


def gap_table(gp: pd.DataFrame, pop: str = "all") -> pd.DataFrame:
    g = _sel(gp, population=pop)
    rows = []
    for cap in CAPS:
        for var in ("on_carve", "only", "deep", "free"):
            for est in ("H", "plane closing", "shipped gate"):
                r = g[(g["capture"] == cap) & (g["variant"] == var) & (g["estimator"].str.startswith(est))]
                if not len(r):
                    continue
                r = r.iloc[0]
                if est != "H" and var != "only":
                    continue
                rows.append({"capture": cap, "variant": VAR_LABEL[var] if est == "H" else "", "estimator": r["estimator"], "items": int(r["n_items"]), "score B / P / NP": f"{f(r['score_B'])} / {f(r['score_P'])} / {f(r['score_NP'])}",
                             "pose error cost (B - P) [95 %]": diff(r["B_minus_P"], r["B_minus_P_lo"], r["B_minus_P_hi"], r["B_minus_P_excl0"]), "depth noise cost (P - NP) [95 %]": diff(r["P_minus_NP"], r["P_minus_NP_lo"], r["P_minus_NP_hi"], r["P_minus_NP_excl0"])})
    return pd.DataFrame(rows)


def nosil_table(hv: pd.DataFrame, pop: str, rung: str) -> pd.DataFrame:
    """What the silhouette test adds: H_on_carve against the pipeline's raw carve, H_only against the candidate set (the same volumes with the test off), in-sample pick and LOCO procedure."""
    rows = []
    for cap in CAPS:
        for var, lab in (("on_carve", "H_on_carve minus the raw carve"), ("only", "H_only minus the candidate set")):
            g = _sel(hv, population=pop, rung=rung, capture=cap, variant=var)
            if not len(g) or "loco_minus_nosil" not in g.columns:
                continue
            r = g.iloc[0]
            rows.append({"capture": cap, "comparison": lab, "no silhouette: score [95 %]": ci(r["ref_nosil_score"], r["ref_nosil_lo"], r["ref_nosil_hi"]), "no silhouette: signed ip / v3b": two(r["ref_nosil_signed_ip"], r["ref_nosil_signed_v3b"]),
                         "LOCO rule [95 %]": ci(r["loco_score"], r["loco_lo"], r["loco_hi"]), "LOCO rule minus no silhouette": diff(r["loco_minus_nosil"], r["loco_minus_nosil_lo"], r["loco_minus_nosil_hi"], r["loco_minus_nosil_excl0"])})
    return pd.DataFrame(rows)


def category_table(cg: pd.DataFrame, cap: str, var: str, top: int = 6) -> pd.DataFrame:
    g = cg[(cg["capture"] == cap) & (cg["variant"] == var)].copy()
    if not len(g):
        return pd.DataFrame()
    g["pick minus plane"] = g["pick_median_ape"] - g["plane_median_ape"]
    g = g.sort_values("pick minus plane", ascending=False)
    sel = pd.concat([g.head(top), g.tail(top)]).drop_duplicates("category")
    return pd.DataFrame({"category": sel["category"], "items": sel["items"], "share concave": sel["share_concave"].map(lambda x: f(x, 2)), "pick (" + str(g["setting"].iloc[0]) + ")": sel["pick_median_ape"].map(f),
                         "plane": sel["plane_median_ape"].map(f), "gate": sel["gate_median_ape"].map(f), "pick minus plane": sel["pick minus plane"].map(f)})


def ranked_table(rk: pd.DataFrame, pop: str, rung: str, cap: str, top: int = 14) -> pd.DataFrame:
    g = _sel(rk, population=pop, rung=rung, capture=cap).sort_values("rank")
    keep = g.head(top)
    base = g[g["kind"] == "round-1 baseline"]
    g = pd.concat([keep, base[~base["rank"].isin(keep["rank"])]]).sort_values("rank")
    rows = [{"rank": int(r["rank"]), "entry": r["entry"], "score [95 %]": ci(r["score"], r["lo"], r["hi"]), "signed ip / v3b": two(r["signed_ip"], r["signed_v3b"]), "minus plane [95 %]": diff(r["minus_plane"], r["minus_plane_lo"], r["minus_plane_hi"], r["excl0"]),
             "folds / note": r["folds"] if isinstance(r.get("folds"), str) else ""} for _, r in g.iterrows()]
    return pd.DataFrame(rows)


def component_table(cp: pd.DataFrame, rung: str, cap: str, sensor: str, knobs=None) -> pd.DataFrame:
    g = cp[(cp["rung"] == rung) & (cp["capture"] == cap) & (cp["sensor"] == sensor)]
    if knobs is not None:
        g = g[g["knob"].isin(knobs)]
    t = g.pivot(index="component", columns="knob", values="median_pct")
    order = [c for c in ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual", "total") if c in t.index]
    return t.loc[order].round(1).reset_index()


def sam_table(sm: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in sm.iterrows():
        rows.append({"capture": r["capture"], "entry": f"{r['variant']} {r['config']}" if r["why"] != "reference" else f"(reference) {r['variant']}", "why": r["why"], "n": int(r["n_items"]), "SAM masks [95 %]": ci(r["sam_score"], r["sam_lo"], r["sam_hi"]),
                     "GT masks [95 %]": ci(r["gt_score"], r["gt_lo"], r["gt_hi"]), "mask cost (SAM - GT) [95 %]": diff(r["mask_cost"], r["mask_cost_lo"], r["mask_cost_hi"], r["mask_cost_excl0"]),
                     "SAM minus SAM plane": diff(r["sam_minus_plane_sam"], r["sam_minus_plane_lo"], r["sam_minus_plane_hi"], r["sam_minus_plane_excl0"]), "SAM signed ip / v3b": two(r["sam_signed_ip"], r["sam_signed_v3b"]),
                     "SAM p90 ip / v3b": two(r["sam_p90_ip"], r["sam_p90_v3b"])})
    return pd.DataFrame(rows)


def count_excl(tdir: Path) -> pd.DataFrame:
    """How many of the paired comparisons against plane closing have an interval that excludes 0, below (F7 better) and above (F7 worse), per family and rung and population (the multiplicity the reader must weigh)."""
    rows = []
    for fam, name in (("HV", "hv"), ("BS", "bs"), ("BT", "bt")):
        p = tdir / f"f7_{name}_best.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p)
        for (pop, rung), g in d.groupby(["population", "rung"]):
            for tag in ("loco", "loco_strict"):
                col = f"{tag}_minus_plane_excl0"
                rows.append({"family": fam, "population": pop, "rung": rung, "procedure": "rule" if tag == "loco" else "strict", "comparisons": int(len(g)), "interval below 0 (better than plane)": int((g[col] == "below").sum()),
                             "interval above 0 (worse than plane)": int((g[col] == "above").sum())})
    return pd.DataFrame(rows)


def gates_table(checks: dict, label: str) -> pd.DataFrame:
    i, w, b, s = checks["identity_vs_round1"], checks["wiring"], checks.get("budget_closure", {}), checks.get("sanity_agreement", {})
    rows = [{"gate": "0 error cells, 0 missing cells (collector)", "value": f"{w['cells']} cells, {w['cell_errors']} error cells", "pass": w["cell_errors"] == 0},
            {"gate": "every shared column equals round 1's value (atol 1e-6 mL; h_* and wall-clock readings excluded)", "value": f"{i['n_rows_compared']} rows, {i['n_shared_columns']} columns, largest difference {i['largest_difference_in_shared_numeric_columns']:.1e}, rows only on one side {i['n_rows_only_a']} / {i['n_rows_only_b']}", "pass": i["pass"]},
            {"gate": "an F7 entry for every item, none with an error, the rebuilt candidate set / grid / survivor count equal the pipeline's", "value": f"{w['rows_with_f7']} of {w['rows']} rows with an entry, {w['f7_error_rows']} errors, {w['mismatch_rows']} mismatches, {w['hull_run_errors']} run errors, {w['budget_errors']} budget errors", "pass": w["pass"]}]
    if b:
        rows.append({"gate": "H component budgets close to V_H - V_true and carry their own volume", "value": f"{b['rows']} rows, largest abs(check_sum) {b['max_abs_check_sum']:.1e} mL, largest abs(volume - H column) {b['max_abs_volume_vs_h_column']:.1e} mL", "pass": b["pass"]})
    if s and "not_applicable" in s:
        rows.append({"gate": "the H values of the three-scene wiring check are reproduced", "value": "not applicable (that check used ground-truth masks)", "pass": s["pass"]})
    elif s:
        rows.append({"gate": "the H values of the three-scene wiring check are reproduced", "value": f"{s['n_rows_compared']} cells, {s['n_settings_compared']} settings, largest difference {s['max_abs_diff_ml']:.1e} mL", "pass": s["pass"]})
    d = pd.DataFrame(rows)
    d.insert(0, "batch", label)
    d["pass"] = d["pass"].map(lambda x: "PASS" if x else "FAIL")
    return d


def cost_table(cost: dict, label: str) -> pd.DataFrame:
    rows = []
    for k, nm in (("cell_seconds", "cell wall time (s)"), ("f7_seconds_per_carve_run", "F7 silhouette part per carve run (s)"), ("budget_seconds_per_carve_run", "component budget of the H volumes per carve run (s)"),
                  ("task_elapsed_seconds", "worker task elapsed (s)"), ("batch_maxrss_mb", "peak memory of a task (MB, batch step)")):
        v = cost.get(k)
        if v:
            rows.append({"batch": label, "quantity": nm, "n": v["n"], "median": f(v["median"], 1), "p90": f(v["p90"], 1), "max": f(v["max"], 1), "sum": f(v["sum"], 0)})
    return pd.DataFrame(rows)


def edge_summary(tdir: Path, rung: str = "B") -> pd.DataFrame:
    """Per family and population: of the (variant x capture) rows, how many in-sample rule picks sit at the first or last level of each grid (d: 2 / 8, m: 1 / 8, w: 0 / 1; w = 0 and w = 1 are the plain estimators) and how many have no constant at an edge."""
    rows = []
    for fam, name in (("HV", "hv"), ("BS", "bs"), ("BT", "bt")):
        d = pd.read_csv(tdir / f"f7_{name}_best.csv")
        d = d[d["rung"] == rung]
        for pop, g in d.groupby("population"):
            edges = g["pick_edge"].fillna("").astype(str)
            fe = g["loco_fold_edges"].fillna("").astype(str)
            row = {"family": fam, "population": pop, "rows": int(len(g))}
            for k in ("d=2", "d=8", "m=1", "m=8") + (("w=0", "w=1") if fam != "HV" else ()):
                row[f"pick at {k}"] = int(edges.map(lambda s, k=k: k in s.split(",")).sum())
            row["pick with no edge"] = int((edges == "").sum())
            row["rows with a fold-choice edge"] = int((fe != "").sum())
            rows.append(row)
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tables", type=Path, required=True)
    ap.add_argument("--sam", type=Path, default=None)
    ap.add_argument("--checks", nargs="*", default=[], help="LABEL=checks.json [LABEL=checks.json ...]")
    ap.add_argument("--cost", nargs="*", default=[], help="LABEL=cost.json [LABEL=cost.json ...]")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    t = a.tables
    hv, bs, bt = (pd.read_csv(t / f"f7_{n}_best.csv") for n in ("hv", "bs", "bt"))
    out = ["# Round 2b report (rendered by tools/voldial_r2b_md.py from the csv files next to it; every number is from them)\n",
           "Scores = median APE (%) of the worse sensor; intervals = 95 % category-cluster bootstrap (B = 10 000, seed 20261206); `*` = a paired interval that excludes 0. LOCO = leave-one-category-out; `rule` = tolerance 0.3, `strict` = tolerance 0.\n"]
    n = 1
    if a.checks or a.cost:
        import json
        out.append(f"\n## {n}. Gates and cost\n")
        gt = [gates_table(json.loads(Path(x.split("=", 1)[1]).read_text()), x.split("=", 1)[0]) for x in a.checks]
        if gt:
            out.append(md_table(pd.concat(gt, ignore_index=True), "{:.2f}"))
        ct = [cost_table(json.loads(Path(x.split("=", 1)[1]).read_text()), x.split("=", 1)[0]) for x in a.cost]
        if ct:
            out.append(md_table(pd.concat(ct, ignore_index=True), "{:.2f}"))
        n += 1
    for pop, ptxt in (("all", "all scored items"), ("ge20", "items of 20 mL and above")):
        for rung in ("B", "P", "NP"):
            out.append(f"\n## {n}. Family HV (raw H volumes), rung {rung}, ground-truth masks, {ptxt}\n")
            out.append(md_table(best_table(hv, pop, rung) if rung == "B" else compact_table(hv, pop, rung), "{:.2f}"))
            n += 1
    for rung in ("B",):
        for pop in ("all", "ge20"):
            out.append(f"\n## {n}. Blends of H with plane closing of the same scan (BS), rung {rung}, population {pop}\n")
            out.append(md_table(blend_table(bs, pop, rung, False), "{:.2f}"))
            n += 1
            out.append(f"\n## {n}. Blends of H at T2 / T6 with plane closing of the T0 scan (BT), rung {rung}, population {pop}\n")
            out.append(md_table(blend_table(bt, pop, rung, True), "{:.2f}"))
            n += 1
    for rung in ("B",):
        out.append(f"\n## {n}. Convex against concave (the held-out predictions of the rule's procedure split by class), rung {rung}, all items\n")
        out.append(md_table(conv_table(pd.read_csv(t / "f7_convexity.csv"), rung), "{:.2f}"))
        n += 1
    out.append(f"\n## {n}. What the silhouette test adds (the same volume with the test off), rung B and NP, all items\n")
    for rung in ("B", "NP"):
        out.append(f"\n*Rung {rung}*\n")
        out.append(md_table(nosil_table(hv, "all", rung), "{:.2f}"))
    n += 1
    if (t / "f7_categories.csv").exists():
        cg = pd.read_csv(t / "f7_categories.csv")
        out.append(f"\n## {n}. Where H_only loses and wins against plane closing: categories at the two ends (rung B, all items, the in-sample rule pick)\n")
        for cap in CAPS:
            out.append(f"\n*{cap}*\n")
            out.append(md_table(category_table(cg, cap, "only"), "{:.1f}"))
        n += 1
    out.append(f"\n## {n}. The setting chosen at B evaluated at B, P and NP (fixed setting, all items)\n")
    out.append(md_table(fixed_table(pd.read_csv(t / "f7_fixed_at_rungs.csv")), "{:.2f}"))
    n += 1
    out.append(f"\n## {n}. Cost of the pose error (B - P) and of the depth noise (P - NP): the setting chosen at B, plane closing and the gate on the items present at all three rungs\n")
    out.append(md_table(gap_table(pd.read_csv(t / "f7_rung_gaps.csv")), "{:.2f}"))
    n += 1
    rb, gr = pd.read_csv(t / "f7_robustness.csv"), pd.read_csv(t / "f7_grid.csv")
    for pop in ("all",):
        out.append(f"\n## {n}. How sharply the score depends on d and m (in-sample, rung B, {pop}); the grids follow\n")
        out.append(md_table(robust_table(rb, pop, "B"), "{:.2f}"))
        n += 1
        for cap in CAPS:
            for var in ("on_carve", "only", "deep", "free"):
                m = grid_matrix(gr, pop, "B", cap, var)
                if len(m):
                    out.append(f"\n*Grid of {VAR_LABEL[var]} at {cap}, rung B, {pop}*\n")
                    out.append(md_table(m, "{:.1f}"))
    rk = pd.read_csv(t / "f7_ranked.csv")
    for pop in ("all", "ge20"):
        for cap in CAPS:
            out.append(f"\n## {n}. Ranked list at {cap}, rung B, ground-truth masks, population {pop}\n")
            out.append(md_table(ranked_table(rk, pop, "B", cap), "{:.2f}"))
            n += 1
    out.append(f"\n## {n}. Grid edges: in-sample rule picks at the first or last level of a grid (rung B, ground-truth masks)\n")
    out.append(md_table(edge_summary(t), "{:.0f}"))
    n += 1
    out.append(f"\n## {n}. How many comparisons exclude zero (against plane closing)\n")
    out.append(md_table(count_excl(t), "{:.0f}"))
    n += 1
    for nm in ("all", "without_flagged"):
        p = t / f"f7_components_{nm}.csv"
        if p.exists():
            cp = pd.read_csv(p)
            for cap in CAPS:
                knobs = [k for k in sorted(set(cp["knob"])) if k in ("gate (stock)", "forced carve") or k.startswith("H_")]
                ct = component_table(cp, "B", cap, "ip", knobs)
                out.append(f"\n## {n}. Components (median % of V_true), rung B, ip, {cap}, scenes: {nm} (flagged scenes in the 'all' table: s998000, s998025, s998048, s998057, s998059, s998061)\n")
                out.append(md_table(ct, "{:.1f}"))
                n += 1
    if a.sam and (a.sam / "f7_sam.csv").exists():
        out.append(f"\n## {n}. SAM masks: the short-listed settings, rung B\n")
        out.append(md_table(sam_table(pd.read_csv(a.sam / "f7_sam.csv")), "{:.2f}"))
        n += 1
        out.append(md_table(pd.read_csv(a.sam / "f7_sam_usage.csv"), "{:.3f}"))
    a.out.write_text("\n".join(out))
    print(f"wrote {a.out} ({n - 1} sections)")


if __name__ == "__main__":
    main()
