"""The tables of docs/SIZE_POLICY.md 0.9 (reports without a rule), A2 (2) and A3 (recipe split) as pandas frames, plus a small markdown writer.  numpy / pandas only.

Every function takes rows (a DataFrame with a RangeIndex, as eval.size_policy_study.usable returns it) and `outs` = {policy: output volumes aligned with the rows}; nothing here fits anything.

    add_groups(df)                         columns band_true, band_s (size bands of the true volume and of s = F(Vc), A1 (2)), path (carve / plane: the stock gate's path), convex (gt_convexity >= 0.8411), recipe
    error_stats(df, outs, policies, by)    n, scenes, families, median / mean APE, median / mean signed error of every policy in every group
    add_intervals(stats, df, outs, ...)    scene-clustered (or family-clustered) percentile intervals of the median APE and of its paired difference to P0 and P2, for the focus policies
    with_all(df, col)                      the rows twice, once as they are and once with `col` = "all" (the pooled table next to the split one: A3)
    three_capture(...)                     the median of the three per-capture outputs on the validation repeats
    real_table(...)                        the four real cells
    md_table(df, ...)                      markdown
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import size_policy_study as SS

CONVEX_CUT = 0.8411                                                       # the cut of the published scorer (eval.frozen_score.CONVEX_CUT): convex = gt_convexity >= cut


def add_groups(df: pd.DataFrame) -> pd.DataFrame:
    d = df.reset_index(drop=True).copy()
    d["band_true"] = [SS.BAND_LABELS[i] for i in SS.band_index(d["true_vol_ml"].to_numpy(float))]
    vs = d["geom_vol_ml"].to_numpy(float)
    vc = d["dual_v_carve"].to_numpy(float)
    s = SP.floor(np.where(np.isfinite(vc), vc, vs))                       # s = F(Vc), the size the policies read (0.5, 0.2)
    d["band_s"] = [SS.BAND_LABELS[i] for i in SS.band_index(s)]
    d["path"] = np.where(d["gate_used"].astype(bool), "carve", "plane")
    conv = pd.to_numeric(d["gt_convexity"], errors="coerce").to_numpy(float) if "gt_convexity" in d else np.full(len(d), np.nan)
    d["convex"] = np.where(~np.isfinite(conv), "unknown", np.where(conv >= CONVEX_CUT, "convex", "concave"))
    d["recipe"] = (d["recipe"] if "recipe" in d else pd.Series("unknown", index=d.index)).fillna("unknown").astype(str)
    return d


def with_all(df: pd.DataFrame, col: str = "recipe") -> pd.DataFrame:
    """The rows twice: as they are and with `col` set to "all" (rows of the pooled table); the second copy keeps the original row order so `outs` can be tiled with `tile_outs`."""
    a = df.copy()
    a[col] = "all"
    return pd.concat([df, a], ignore_index=True)


def tile_outs(outs: dict, times: int = 2) -> dict:
    return {p: np.tile(np.asarray(o, float), times) for p, o in outs.items()}


def error_stats(df: pd.DataFrame, outs: dict, policies, by) -> pd.DataFrame:
    """One row per (group, policy): n, n_scenes, n_families, median_ape, median_signed, mean_ape, mean_signed, and d_median_vs_P0 (median APE of the policy minus that of P0 in the same group)."""
    by = list(by)
    vt = df["true_vol_ml"].to_numpy(float)
    rows = []
    for key, g in df.groupby(by, sort=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        ix = g.index.to_numpy()
        med0 = float(np.median(SP.ape(outs["P0"][ix], vt[ix]))) if "P0" in outs else float("nan")
        for p in policies:
            e, sg = SP.ape(outs[p][ix], vt[ix]), SP.signed(outs[p][ix], vt[ix])
            rows.append({**dict(zip(by, key)), "policy": p, "n": int(len(ix)), "n_scenes": int(g["scene"].nunique()), "n_families": int(g["family"].nunique()) if "family" in g else 0,
                         "median_ape": float(np.median(e)), "median_signed": float(np.median(sg)), "mean_ape": float(np.mean(e)), "mean_signed": float(np.mean(sg)),
                         "d_median_vs_P0": float(np.median(e)) - med0})
    return pd.DataFrame(rows)


def add_intervals(stats: pd.DataFrame, df: pd.DataFrame, outs: dict, by, focus, draws: SS.Draws, cluster: str = "scene", refs=("P0", "P2"), min_n: int = 5) -> pd.DataFrame:
    """Add percentile intervals over the cluster draws for the policies in `focus`: ape_lo, ape_hi (median APE) and, for each reference, d_<ref>, d_<ref>_lo, d_<ref>_hi (paired difference of median APE, policy minus reference).
    Groups with fewer than `min_n` rows get no interval (blank)."""
    by = list(by)
    vt = df["true_vol_ml"].to_numpy(float)
    idx = draws.index(df[cluster].astype(str))
    out = stats.copy()
    for c in ["ape_lo", "ape_hi"] + [f"d_{r}{s}" for r in refs for s in ("", "_lo", "_hi")]:
        out[c] = np.nan
    pos = {tuple(k) if isinstance(k, tuple) else (k,): g.index.to_numpy() for k, g in df.groupby(by, sort=True, dropna=False)}
    for i, r in out.iterrows():
        if r["policy"] not in focus or r["n"] < min_n:
            continue
        ix = pos[tuple(r[b] for b in by)]
        e = SP.ape(outs[r["policy"]][ix], vt[ix])
        out.loc[i, "ape_lo"], out.loc[i, "ape_hi"] = SS.interval(draws.medians(e, idx[ix]))
        for ref in refs:
            if ref == r["policy"] or ref not in outs:
                continue
            d = SS.paired_median_diff(e, SP.ape(outs[ref][ix], vt[ix]), idx[ix], draws)
            out.loc[i, f"d_{ref}"], out.loc[i, f"d_{ref}_lo"], out.loc[i, f"d_{ref}_hi"] = d["diff"], d["lo"], d["hi"]
    return out


# ------------------------------------------------------------------ the selection tables
def params_text(policy: str, q: dict) -> str:
    if policy in ("P0", "P1"):
        return "none"
    if policy == "P2":
        return f"b = {q['b']:.4f} (factor {np.exp(q['b']):.4f})"
    if policy == "P3":
        return f"tau = {q['tau']:g} mL"
    if policy == "P4":
        return f"tau = {q['tau']:g} mL, k = {q['k']:g}"
    if policy == "P5":
        return f"h = {q['h']:g} mm"
    if policy == "P6":
        return f"tau = {q['tau']:g} mL, k = {q['k']:g}, b = {q['b']:.4f} (factor {np.exp(q['b']):.4f})"
    raise ValueError(policy)


def scores_table(ctx: dict) -> pd.DataFrame:
    """Every policy: parameters fitted on all FIT rows, the selection score (larger of the two T2 medians) with family- and scene-clustered intervals, the two table medians with intervals, and the
    paired differences of the selection score to P0 and to P2 with both interval kinds."""
    rows = []
    for p in SP.POLICIES:
        r = {"policy": p, "n_params": SP.N_PARAMS[p], "params": params_text(p, ctx["deployed_params"][p]), "score": ctx["scores"][p]}
        for k, tag in (("family", "fam"), ("scene", "scn")):
            r[f"score_{tag}_lo"], r[f"score_{tag}_hi"] = ctx["score_ci"][k][p]["lo"], ctx["score_ci"][k][p]["hi"]
            for t, v in ctx["table_ci"][k][p].items():
                r[f"{t}"] = v["median"]
                r[f"{t}_{tag}_lo"], r[f"{t}_{tag}_hi"] = v["lo"], v["hi"]
            for ref in ("P0", "P2"):
                d = ctx["score_diff"][k][p][ref]
                r[f"d_{ref}"] = d["diff"]
                r[f"d_{ref}_{tag}_lo"], r[f"d_{ref}_{tag}_hi"] = d["lo"], d["hi"]
        rows.append(r)
    return pd.DataFrame(rows)


def bb_table(ctx: dict) -> pd.DataFrame:
    """A2 (2): the band-balanced error of every policy per sensor model and the worse of the two, with family-clustered intervals, the median APE of every band, the rows per band, and the paired
    differences to P0 and P2 (point, interval)."""
    bb = ctx["bb"]
    rows = []
    for p in SP.POLICIES:
        for key in list(bb["tables"][p]) + ["worse"]:
            c = bb["worse"][p] if key == "worse" else bb["tables"][p][key]
            r = {"policy": p, "table": key, "bb": c["bb"], "lo": c["lo"], "hi": c["hi"]}
            if key != "worse":
                for k, lab in enumerate(SS.BAND_LABELS):
                    r[f"med_{lab}"], r[f"n_{lab}"] = c["bands"][k], c["n"][k]
            for ref in ("P0", "P2"):
                d = bb["diff"][p].get(ref, {}).get(key)
                if d:
                    r[f"d_{ref}"], r[f"d_{ref}_lo"], r[f"d_{ref}_hi"] = d["diff"], d["lo"], d["hi"]
            rows.append(r)
    return pd.DataFrame(rows)


def guards_table(ctx: dict) -> pd.DataFrame:
    """A2 (3): the four guards for every policy (values and pass flags)."""
    rows = []
    for p in SP.POLICIES:
        g = ctx["guards"][p]
        r = {"policy": p}
        for t, v in g["big"]["tables"].items():
            r[f"g1_{t}_n"], r[f"g1_{t}_diff"] = v["n"], v["diff"]
        r["g1_ok"] = g["big"]["ok"]
        r["g2_diff"], r["g2_n"], r["g2_ok"] = g["validation"].get("diff", np.nan), g["validation"].get("n", 0), g["validation"]["ok"]
        r["g3_max_diff"], r["g3_ok"] = g["real"].get("max_diff", np.nan), g["real"]["ok"]
        for i, x in enumerate(g["real"].get("per_cell_diff", [])):
            r[f"g3_cell{i + 1}_diff"] = x
        for t, v in g["signed"].get("signed_median", {}).items():
            r[f"g4_{t}"] = v
        r["g4_ok"], r["all_ok"] = g["signed"]["ok"], g["ok"]
        rows.append(r)
    return pd.DataFrame(rows)


def decision_text(rec: dict) -> str:
    lines = [f"reading {rec['reading']}: " + (f"selected {rec['result']}" if rec["result"] else "the stock gate stays")]
    for c in rec["examined"]:
        extra = ""
        if "vs_P0" in c:
            extra = (f"; vs P0 on the selection score {c['vs_P0']['diff']:+.2f} [{c['vs_P0']['lo']:+.2f}, {c['vs_P0']['hi']:+.2f}]; band-balanced vs P2 (worse sensor) {c['bb_vs_P2']['diff']:+.2f} "
                     f"[{c['bb_vs_P2']['lo']:+.2f}, {c['bb_vs_P2']['hi']:+.2f}]; P2 fails a guard that it passes: {c['p2_fails_guard_passed_by_candidate'] or 'none'}")
        lines.append(f"  examined {c['policy']} (score {c['score']:.2f}; guards {''.join('1' if c['guards'][k] else '0' for k in SS.GUARDS)}){extra}: {c.get('outcome', 'accepted' if c.get('accepted') else '')}")
    if rec["reason"]:
        lines.append("  reason: " + rec["reason"])
    return "\n".join(lines)


# ------------------------------------------------------------------ check sets
def three_capture(rep: pd.DataFrame, params: dict, policies, plates=None, captures=("T2", "R2", "R3")) -> pd.DataFrame:
    """The median of the three per-capture outputs on the validation repeats (docs/VAL_REPEAT.md section 8).  `rep` = the C rows of the three captures; only plates in `plates` (when given) and items found
    (scored, usable) in all three captures; the truth is the same item's true volume (checked equal).  Per policy: n items / plates, the median APE of each single capture on the same items and of the
    per-item median of the three outputs, with the signed medians."""
    d = rep[rep["capture"].isin(captures)].reset_index(drop=True)
    if plates is not None:
        d = d[d["scene"].isin(set(plates))].reset_index(drop=True)
    o = SS.outputs(d, {p: params[p] for p in policies})
    key = d["scene"].astype(str) + ":" + d["item_id"].astype(int).astype(str)
    have = d.assign(key=key).groupby("key")["capture"].agg(lambda s: set(s) >= set(captures))
    keys = have[have].index
    sel = key.isin(keys).to_numpy()
    d, key = d[sel].reset_index(drop=True), key[sel].reset_index(drop=True)
    o = {p: v[sel] for p, v in o.items()}
    vt = d.groupby(key)["true_vol_ml"].agg(["min", "max"])
    if len(vt) and float((vt["max"] - vt["min"]).max()) > 1e-6:
        raise ValueError("an item's true volume differs between the captures")
    truth = vt["min"]
    rows = []
    for p in policies:
        wide = pd.DataFrame({"key": key, "cap": d["capture"], "v": o[p]}).pivot(index="key", columns="cap", values="v").loc[truth.index]
        med3 = wide[list(captures)].median(axis=1).to_numpy(float)
        t = truth.to_numpy(float)
        r = {"policy": p, "n_items": int(len(t)), "n_plates": int(d["scene"].nunique())}
        for c in captures:
            r[f"{c}_median_ape"] = float(np.median(SP.ape(wide[c].to_numpy(float), t)))
            r[f"{c}_median_signed"] = float(np.median(SP.signed(wide[c].to_numpy(float), t)))
        r["median3_median_ape"] = float(np.median(SP.ape(med3, t)))
        r["median3_median_signed"] = float(np.median(SP.signed(med3, t)))
        rows.append(r)
    return pd.DataFrame(rows)


def real_table(real: pd.DataFrame, params: dict, policies) -> pd.DataFrame:
    """The four real cells: truth, every policy's volume, absolute and signed percentage error."""
    rows = []
    for _, c in real.iterrows():
        r = {"scan": c.get("scan", ""), "item": c.get("item", ""), "truth_ml": float(c["truth_ml"]), "vs": float(c["vs"]), "vc": float(c["vc"]), "vp": float(c["vp"]), "hmed": float(c["hmed"])}
        for p in policies:
            v = float(SP.apply(p, params[p], [c["vs"]], [c["vc"]], [c["vp"]], [c["hmed"]])[0])
            r[f"{p}_ml"], r[f"{p}_ape"], r[f"{p}_signed"] = v, float(SP.ape(v, c["truth_ml"])), float(SP.signed(v, c["truth_ml"]))
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ markdown
def _fmt(x, nd):
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, (float, np.floating)):
        return "" if not np.isfinite(x) else f"{x:.{nd}f}"
    return "" if x is None else str(x)


def md_table(df: pd.DataFrame, cols=None, nd: int = 1, rename: dict | None = None) -> str:
    cols = list(cols or df.columns)
    head = [(rename or {}).get(c, c) for c in cols]
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(_fmt(r[c], nd) for c in cols) + " |")
    return "\n".join(lines)


def interval_text(est, lo, hi, nd: int = 1, signed: bool = False) -> str:
    f = (lambda v: f"{v:+.{nd}f}") if signed else (lambda v: f"{v:.{nd}f}")
    if not np.isfinite(est):
        return ""
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return f(est)
    return f"{f(est)} [{f(lo)}, {f(hi)}]"
