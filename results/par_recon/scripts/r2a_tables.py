"""r2a_tables: the identity gate and the tables of stage 2a of track PAR/recon (docs/RECON_ANATOMY.md 0.4 and 0.6).

    gate   --cells cells.csv --ref extent_rows.csv [--json-dir DIR] --out gates.json          the identity gate against MAIN's rows, the split check, the leak receipts
    tables --cells cells.csv --ref extent_rows.csv --out-dir DIR [--json-dir DIR]             items.csv (the per-item file), tables.json, tables.md, gates.json

`cells.csv` is the output of `par_rc_anatomy collect`; `extent_rows.csv` is MAIN's results/s3dfit/ceil/extent_rows.csv at commit 505ec6de (exported locally, never committed; it supplies the reference
extents for the gate and each scene's category).  Statistics: medians over the items of a cell group (capture, rung, sensor, mask source), category-clustered 95 % percentile intervals (10 000 resamples of the
categories with replacement, seed 20261206; the draws are made once over the categories of all 46 scenes and reused for every group, so every table sees the same draws).  A length measure is given in mm and in
percent of the item height of the same item (the median of the per-item percentages).  Run with the wrapper of this session (`run_py.sh script <file> ...`): numpy and scipy only.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

B_DRAWS, SEED = int(__import__("os").environ.get("R2A_DRAWS", "10000")), 20261206      # the declared 10 000 resamples; the environment variable only shortens a rehearsal
GROUPS = [("B", "ip", "gt"), ("B", "v3b", "gt"), ("NP", "ip", "gt"), ("NP", "v3b", "gt"), ("B", "ip", "sam"), ("B", "v3b", "sam")]
SENSOR = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
GATE_DECLARED = ("hP", "LP", "WP")
GATE_EXTRA = ("hM", "LM", "WM", "r_h", "r_L", "r_W", "s_ext", "cover_2mm")
GATE_INT = ("n_P", "n_Pall")
GATE_TOL = 1e-6
SPLIT_TOL_MM = 1e-6
STAT = ("p10", "q25", "med", "q75", "p90")


def label(g) -> str:
    return f"{g[0]} {g[1]} {g[2]}"


def read_csv(path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


# ------------------------------------------------------------------------------------------------------------------------------ the gate
def reldiff(a: float, b: float) -> float:
    return abs(a - b) / max(abs(b), 1e-12)


def audit_receipts(json_dir: Path) -> dict:
    """The leak receipts of every cell JSON: the guard was on, no violation, and the roots of the files read (nothing outside the stock captures and the DEV scene folders' gt/points.npz and gt.json)."""
    n, bad, roots = 0, [], {}
    forbidden = re.compile(r"/test|/s3dfit|/stock/cells/|/gt/masks|/gt/underside|/s99[67]\d{3}|/c2_|results/voldial")
    for p in sorted(Path(json_dir).glob("cells/*/*.json")):
        rec = json.loads(p.read_text())
        lk = rec.get("leak") or {}
        n += 1
        if lk.get("guard") != "on" or lk.get("violations", 1) != 0:
            bad.append((p.name, "guard off or violations"))
        for f in lk.get("files_read", []):
            if re.search(r"/s3deasy/stock/captures/EASY_T0_[A-Za-z0-9_]+/s\d+/run[12]/[a-z_]+\.(npz|json)$", f):
                key = "s3deasy/stock/captures (run files)"
            elif re.search(r"/mf3d/(gen/scans|var/[a-z0-9_]+/stock)/s\d+/gt/points\.npz$", f):
                key = "scene folder gt/points.npz"
            elif re.search(r"/mf3d/(gen/scans|var/[a-z0-9_]+/stock)/s\d+/gt\.json$", f):
                key = "scene folder gt.json"
            else:
                key = "OTHER: " + f
            roots[key] = roots.get(key, 0) + 1
            if forbidden.search(f):
                bad.append((p.name, f))
    return {"n_receipts": n, "n_bad": len(bad), "bad": bad[:10], "file_opens_by_root": roots}


def gate(rows: list[dict], ref: list[dict], json_dir=None, expected_cells: int | None = None) -> dict:
    refk = {(r["celltag"], r["scene"]): r for r in ref}
    out = {"n_cells": len(rows), "tol": GATE_TOL, "failed": [], "extra_failed": [], "missing_in_ref": [], "max_rel": {}, "internal_mismatch": [], "split_max_abs_mm": 0.0, "leak_not_ok": []}
    ok = set()
    for r in rows:
        key = (r["celltag"], r["scene"])
        ref_r = refk.get(key)
        if ref_r is None:
            out["missing_in_ref"].append(list(key))
            continue
        bad, xbad = [], []
        for k in GATE_DECLARED:
            for src in (k, f"main_{k}"):                                                      # this module's recomputation and MAIN's own function on the same arrays
                d = reldiff(num(r[src]), num(ref_r[k]))
                out["max_rel"][src] = max(out["max_rel"].get(src, 0.0), d) if math.isfinite(d) else float("inf")
                if not d < GATE_TOL:
                    bad.append(src)
        for k in GATE_EXTRA:
            for src in (k, f"main_{k}"):
                if src in r:
                    d = reldiff(num(r[src]), num(ref_r[k]))
                    out["max_rel"][src] = max(out["max_rel"].get(src, 0.0), d) if math.isfinite(d) else float("inf")
                    if not d < GATE_TOL:
                        xbad.append(src)
        for k in GATE_INT:
            if int(float(r[k])) != int(float(ref_r[k])):
                bad.append(k)
        if bad:
            out["failed"].append({"cell": list(key), "quantities": bad})
        else:
            ok.add(key)
        if xbad:
            out["extra_failed"].append({"cell": list(key), "quantities": xbad})
        if r.get("internal_mismatch"):
            out["internal_mismatch"].append(list(key))
        if str(r.get("leak_ok")) != "1":
            out["leak_not_ok"].append(list(key))
        res = abs(num(r["split_resid_mm"]))
        sums = abs(num(r["deficit_mm"]) - num(r["T1_mm"]) - num(r["T2_mm"]) - num(r["T3_mm"]))
        out["split_max_abs_mm"] = max(out["split_max_abs_mm"], res, sums)
    out["n_pass"] = len(ok)
    out["n_extra_failed"] = len(out["extra_failed"])
    out["pass_keys"] = sorted(f"{a}|{b}" for a, b in ok)
    out["split_ok"] = bool(out["split_max_abs_mm"] < SPLIT_TOL_MM)
    out["expected_cells"] = expected_cells
    if expected_cells is not None:
        got = {(r["celltag"], r["scene"]) for r in rows}
        refset = {k for k in refk if k[0].startswith("EASY_T0_") and not k[0].endswith("_P_gt_stock")}
        out["missing_cells"] = sorted(f"{a}|{b}" for a, b in refset - got)[:50]
        out["n_missing_cells"] = len(refset - got)
    if json_dir:
        out["receipts"] = audit_receipts(Path(json_dir))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the statistics
def make_draws(categories: list[str]) -> tuple[list[str], np.ndarray]:
    cats = sorted(set(categories))
    return cats, np.random.default_rng(SEED).integers(0, len(cats), size=(B_DRAWS, len(cats)))


class Group:
    """The items of one cell group: a matrix of measures (items x measures) with the bootstrap index lists of the category-clustered resampling."""

    def __init__(self, scenes: list[str], cat_of: dict, cats: list[str], draws: np.ndarray):
        self.scenes = scenes
        by = {c: np.array([i for i, s in enumerate(scenes) if cat_of[s] == c], dtype=int) for c in cats}
        self.idx = []
        for row in draws:
            parts = [by[cats[j]] for j in row if len(by[cats[j]])]
            self.idx.append(np.concatenate(parts) if parts else np.zeros(0, int))


def boot_median(M: np.ndarray, grp: Group) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(median, lo, hi) of every column over the items, the interval from the clustered resamples; NaN-aware."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        est = col_median(M)
        boot = np.stack([col_median(M[ix]) for ix in grp.idx])
        lo, hi = np.nanpercentile(boot, [2.5, 97.5], axis=0)
    return est, lo, hi


def col_median(X: np.ndarray) -> np.ndarray:
    """The median of every column ignoring NaN (the value `np.nanmedian` gives: the mean of the two middle values), by sorting: about ten times faster for the 10 000 resamples."""
    S = np.sort(X, axis=0)                                       # NaN sorts last
    cnt = (~np.isnan(X)).sum(0)
    j = np.arange(X.shape[1])
    out = (S[np.maximum(cnt - 1, 0) // 2, j] + S[cnt // 2, j]) / 2.0
    out[cnt == 0] = np.nan
    return out


def boot_multi(fn, x: np.ndarray, y: np.ndarray, grp: Group) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Estimate and clustered percentile interval of a function returning several numbers (one pass over the resamples)."""
    est = np.array(fn(x, y), float)
    vals = np.array([fn(x[ix], y[ix]) for ix in grp.idx], float)
    lo, hi = np.nanpercentile(vals, [2.5, 97.5], axis=0)
    return est, lo, hi


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3:
        return float("nan")
    rx, ry = rankdata(x[ok]), rankdata(y[ok])
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def theil_sen(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    dx = x[:, None] - x[None, :]
    iu = np.triu_indices(len(x), 1)
    dxv, dyv = dx[iu], (y[:, None] - y[None, :])[iu]
    m = dxv != 0
    if m.sum() == 0:
        return float("nan"), float("nan")
    s = float(np.median(dyv[m] / dxv[m]))
    return s, float(np.median(y - s * x))


def boot_stat(fn, x: np.ndarray, y: np.ndarray, grp: Group) -> tuple[float, float, float]:
    est = fn(x, y)
    vals = np.array([fn(x[ix], y[ix]) for ix in grp.idx])
    return est, float(np.nanpercentile(vals, 2.5)), float(np.nanpercentile(vals, 97.5))


# ------------------------------------------------------------------------------------------------------------------------------ the measures
def length_measures(cols: list[str]) -> list[str]:
    return [c for c in cols if c.endswith("_mm") and c not in ("item_height_mm",) and not c.startswith("ctx_") and not c.startswith("reg_") and c != "split_resid_mm"]


def build_matrix(items: list[dict], measures: list[str], pct: list[str]) -> tuple[np.ndarray, list[str]]:
    names = measures + [f"{m}__pct" for m in pct]
    M = np.full((len(items), len(names)), np.nan)
    for i, r in enumerate(items):
        h = num(r["item_height_mm"])
        for j, m in enumerate(measures):
            M[i, j] = num(r.get(m))
        for j, m in enumerate(pct):
            M[i, len(measures) + j] = 100.0 * num(r.get(m)) / h if h > 0 else float("nan")
    return M, names


def fmt(e: float, lo: float, hi: float, nd: int = 2) -> str:
    if not math.isfinite(e):
        return "n/a"
    if not math.isfinite(lo):
        return f"{e:.{nd}f}"
    return f"{e:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


def md_table(title: str, header: list[str], rows: list[list[str]]) -> str:
    out = [f"**{title}**", "", "| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def main_tables(a) -> int:
    rows = read_csv(a.cells)
    ref = read_csv(a.ref)
    cat_of = {r["scene"]: r["category"] for r in ref}
    ref_ctx = {r["scene"]: r for r in ref}
    g = gate(rows, ref, a.json_dir, expected_cells=276)
    ok = set(g["pass_keys"])
    items_all = [r for r in rows if f"{r['celltag']}|{r['scene']}" in ok]
    for r in items_all:
        rc = ref_ctx[r["scene"]]
        r["category"], r["flagged"], r["main_gt_convexity"] = rc["category"], rc["flagged"], rc["gt_convexity"]
        r["base_above_plane_mm"] = num(r["ctx_dz_used_mm"]) - num(r["T3_mm"])                    # T3 = dz_used - h_base: the lowest true sample's height above the run's own, unraised plane
        r["bias_cap_net_mm"] = num(r["bias_cap_med_mm"]) - num(r["null_cap_med_mm"])              # the per-item median bias net of the null control
        r["bias_flat_net_mm"] = num(r["bias_flat_med_mm"]) - num(r["null_flat_med_mm"])
    cols = list(items_all[0].keys())
    LEN = length_measures(cols)
    CNT = [c for c in cols if re.search(r"_n$|^n_|cap_cover|^cover|^r_[hLW]$|^s_ext$|^sd_share|_share$", c)]
    EXTRA = ["item_height_mm", "zT_min_mm", "ctx_dz_used_mm", "ctx_carve_sigma_mm", "ctx_sigma_hat_mm", "ctx_dish_dz_mm", "ctx_true_vol_ml", "ctx_convexity", "reg_register_resid_mm"]
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # the per-item file
    with open(out_dir / "items.csv", "w", newline="") as f:
        keep = ["category", "flagged", "scene", "celltag", "sensor", "masks", "rung", "capture"] + [c for c in cols if c not in ("category", "flagged", "scene", "celltag", "sensor", "masks", "rung", "capture", "iid", "main_gt_convexity")] + ["main_gt_convexity"]
        w = csv.DictWriter(f, fieldnames=keep, extrasaction="ignore")
        w.writeheader()
        w.writerows(items_all)
    cats, draws = make_draws(list(cat_of.values()))
    res: dict = {"groups": {}, "paired": {}, "scaling": {}, "n_items": {}, "categories": len(cats), "B": B_DRAWS, "seed": SEED}
    groups: dict = {}
    for gk in GROUPS:
        its = sorted([r for r in items_all if (r["rung"], r["sensor"], r["masks"]) == gk], key=lambda r: r["scene"])
        if not its:
            continue
        grp = Group([r["scene"] for r in its], cat_of, cats, draws)
        M, names = build_matrix(its, list(dict.fromkeys(LEN + CNT + EXTRA)), LEN)
        est, lo, hi = boot_median(M, grp)
        groups[gk] = (its, grp, M, names)
        res["n_items"][label(gk)] = len(its)
        res["groups"][label(gk)] = {n: {"med": float(est[j]), "lo": float(lo[j]), "hi": float(hi[j]), "n_items_with_value": int(np.isfinite(M[:, j]).sum())} for j, n in enumerate(names)}
    # B against NP on the same items (GT masks): what sensing adds to each term
    for sen in ("ip", "v3b"):
        if ("B", sen, "gt") in groups and ("NP", sen, "gt") in groups:
            ib, ip = groups[("B", sen, "gt")], groups[("NP", sen, "gt")]
            common = sorted(set(r["scene"] for r in ib[0]) & set(r["scene"] for r in ip[0]))
            pick = lambda grp_t: [r for r in grp_t[0] if r["scene"] in common]
            rb, rn = pick(ib), pick(ip)
            Mb, names = build_matrix(rb, LEN + CNT, LEN)
            Mn, _ = build_matrix(rn, LEN + CNT, LEN)
            grp = Group([r["scene"] for r in rb], cat_of, cats, draws)
            est, lo, hi = boot_median(Mb - Mn, grp)
            res["paired"][sen] = {"n_items": len(common), "measures": {n: {"med": float(est[j]), "lo": float(lo[j]), "hi": float(hi[j])} for j, n in enumerate(names)}}
    # how each term scales with the item height (Spearman, Theil-Sen line: term = a + b x height, both in mm)
    for gk, (its, grp, M, names) in groups.items():
        h = np.array([num(r["item_height_mm"]) for r in its])
        sc = {}
        for term in ("deficit_mm", "T1_mm", "T2_mm", "T3_mm", "bias_cap_med_mm", "bias_flat_med_mm", "L_short_mm", "W_short_mm"):
            y = np.array([num(r[term]) for r in its])
            rho = (spearman(h, y), float("nan"), float("nan"))                 # point estimates only: this table is an extra (not in 0.6) and its bootstrap cost 40 ms per resample, too slow on the shared machine
            slope_, icpt_ = theil_sen(h, y)
            slope, icpt = (slope_, float("nan"), float("nan")), (icpt_, float("nan"), float("nan"))
            sc[term] = {"spearman": rho, "slope": slope, "intercept_mm": icpt}
        res["scaling"][label(gk)] = sc
    (out_dir / "tables.json").write_text(json.dumps(res, indent=1, default=float))
    g2 = dict(g)
    (out_dir / "gates.json").write_text(json.dumps(g2, indent=1, default=float))
    (out_dir / "tables.md").write_text(render(res, g2, groups))
    print(f"tables: {len(items_all)} cells of {len(rows)} pass the identity gate; groups {[label(k) for k in groups]}; split max |resid| {g['split_max_abs_mm']:.2e} mm; extra-gate failures {g['n_extra_failed']}")
    return 0


def render(res: dict, g: dict, groups: dict) -> str:
    lab = [label(k) for k in GROUPS if label(k) in res["groups"]]
    n_items = " | ".join(str(res["n_items"][l]) for l in lab)
    parts = [f"Cell groups (rung, sensor, mask source) of capture T0; items per group: {n_items}.  Entries: the median over the items, with the category-clustered 95 % percentile interval "
             f"({res['B']} resamples of {res['categories']} categories, seed {res['seed']}).  Sensors: ip = iphone_v2, v3b = lidar_v3b.  Negative bias = the lift point lies below the true top surface.\n"]

    def block(title, items, unit="", nd=2):
        rows = []
        for key, name in items:
            rows.append([name] + [fmt(res["groups"][l][key]["med"], res["groups"][l][key]["lo"], res["groups"][l][key]["hi"], nd) if key in res["groups"][l] else "n/a" for l in lab])
        return md_table(title + (f" ({unit})" if unit else ""), ["measure"] + lab, rows)

    def pair(title, keys, sen, nd=2):
        p = res["paired"].get(sen)
        if not p:
            return ""
        rows = [[name, fmt(p["measures"][k]["med"], p["measures"][k]["lo"], p["measures"][k]["hi"], nd)] for k, name in keys if k in p["measures"]]
        return md_table(title.format(sen=SENSOR[sen]) + f", {p['n_items']} items", ["measure", "B minus NP"], rows)

    split = [("item_height_mm", "item height"), ("deficit_mm", "deficit hM - hP"), ("T1_mm", "T1 top: true top - lift maximum"), ("T2_mm", "T2 percentile: lift maximum - lift p99"), ("T3_mm", "T3 base: - lowest true sample height")]
    parts.append(block("Table 1a. The three-term split of the height deficit hM - hP, in mm", split, "mm"))
    parts.append(block("Table 1b. The same, in percent of the item height", [(k + "__pct", n) for k, n in split[1:]], "percent of the item height"))
    top = [("zT_min_mm", "lowest true sample above the raised plane"), ("dtop_max_mm", "true top max - lift max"), ("dtop_p999_mm", "true top max - lift p99.9"), ("dtop_p99_mm", "true top max - lift p99"), ("dtop99_p99_mm", "true p99 - lift p99"),
           ("T1a_mm", "extra T1a: true top - top height under the highest lift point"), ("T1b_mm", "extra T1b: top height under the highest lift point - lift max"), ("E2_positions_mm", "extra: hM - hP_surf (where the points are)"), ("E2_depth_mm", "extra: hP_surf - hP (how deep they sit)")]
    parts.append(block("Table 2a. Top and base, in mm", top, "mm"))
    parts.append(block("Table 2b. The same, in percent of the item height", [(k + "__pct", n) for k, n in top], "percent of the item height"))
    base = [("ctx_dz_used_mm", "dish offset dz the item plane was raised by"), ("base_above_plane_mm", "h_base: lowest true sample above the run's unraised plane (= dz - T3)"), ("T3_mm", "T3 = dz - h_base")]
    parts.append(block("Table 2c. The base term: the dish offset against the true height of the base, in mm", base, "mm"))
    for s, name in (("cap", "upper cap"), ("flat", "near-horizontal true surface"), ("capflat", "extra: cap and near-horizontal"), ("capenv", "extra: cap by envelope height"), ("all", "extra: all lift points")):
        items = [(f"bias_{s}_{t}_mm", f"bias {name}: {t}") for t in STAT] + [(f"bias_{s}_n", f"points per item ({name})")]
        if s in ("cap", "flat"):
            items += [(f"null_{s}_med_mm", f"null control (true samples against their own envelope): median"), (f"bias_{s}_net_mm", f"bias median minus null")]
        parts.append(block(f"Table 3. Depth bias of the lift points, {name}: the per-item percentile, then the median over the items, in mm", items, "mm"))
    parts.append(block("Table 3x. Depth bias in percent of the item height (median of the per-item medians)", [(f"bias_{s}_med_mm__pct", f"bias {s}: median") for s in ("cap", "flat", "capflat", "capenv", "all")] + [("bias_cap_net_mm__pct", "cap: median minus null"), ("bias_flat_net_mm__pct", "flat: median minus null")], "percent of the item height"))
    parts.append(block("Table 3h. Depth bias by height of the true surface (top-facing points, bins of 20 % of the item height from the base), median per bin, in mm", [(f"bias_hq{k}_med_mm", f"height bin {k * 20}-{k * 20 + 20} %") for k in range(5)], "mm"))
    for reg, rname in (("top", "top-facing (normal within 30 degrees of the plane normal)"), ("side", "side-facing (above 60 degrees)"), ("mid", "between (30 to 60 degrees)"), ("all", "all oriented points")):
        items = [(f"sd_{reg}_{t}_mm", f"signed distance, {rname}: {t}") for t in STAT] + [(f"sd_{reg}_n", f"points per item ({reg})")]
        parts.append(block(f"Table 10. A1.1 Signed distance of the lift points to the true surface, {rname}; negative = inside the object; the per-item percentile, then the median over the items, in mm", items, "mm"))
    parts.append(block("Table 10x. The signed distance in percent of the item height (median of the per-item medians)", [(f"sd_{r}_med_mm__pct", f"signed distance {r}: median") for r in ("top", "side", "mid", "all")], "percent of the item height"))
    parts.append(block("Table 10s. Shares of the lift points: of the oriented points by region, and the points left out (uncertain orientation or unreliable normal)",
                       [("sd_share_top", "share top-facing"), ("sd_share_mid", "share between"), ("sd_share_side", "share side-facing (above 60 degrees)"), ("sd_share_down", "of which down-facing (normal below the horizontal by more than 30 degrees)"),
                        ("sd_uncertain_share", "uncertain share (left out)"), ("sd_ambiguous_share", "  of which orientation ambiguous (ray test)"), ("sd_unreliable_share", "  of which normal unreliable (surface variation >= 0.03)")], "", 3))
    dist = [(f"dist_all_{t}_mm", f"nearest distance, all lift points: {t}") for t in STAT] + [(f"dist_cap_{t}_mm", f"nearest distance, cap points: {t}") for t in STAT]
    parts.append(block("Table 4a. Unsigned nearest distance of the lift points to the true samples, in mm", dist, "mm"))
    parts.append(block("Table 4b. The same, in percent of the item height", [(f"dist_all_med_mm__pct", "all: median"), ("dist_cap_med_mm__pct", "cap: median")], "percent of the item height"))
    outl = [("LP_mm", "LP (MAIN's)"), ("LM_mm", "LM (true)"), ("L_short_mm", "LM - LP"), ("WP_mm", "WP (MAIN's)"), ("WM_mm", "WM (true)"), ("W_short_mm", "WM - WP")]
    for pre, nm in (("", "MAIN's footprint"), ("t", "extra, trimmed footprint (0.5-99.5 %)"), ("r", "extra, raw footprint (min to max)")):
        for ax_, an in (("L", "long"), ("W", "short")):
            outl += [(f"{ax_}{pre}_end_mean_mm", f"{an} axis, {nm}: end shortfall, mean of the two ends"), (f"{ax_}{pre}_end_min_mm", f"{an} axis, {nm}: smaller end"), (f"{ax_}{pre}_end_max_mm", f"{an} axis, {nm}: larger end")]
    parts.append(block("Table 5a. Outline: the horizontal extents and the shortfall of the lift footprint at the ends of the long and of the short axis (positive = the lift footprint falls short), in mm", outl, "mm"))
    parts.append(block("Table 5b. The same shortfalls in percent of the item height", [(k + "__pct", n) for k, n in outl if "short" in k or "end" in k], "percent of the item height"))
    parts.append(block("Table 5c. Extent ratios of MAIN's rows (point extent / true extent) and s_ext", [("r_h", "r_h"), ("r_L", "r_L"), ("r_W", "r_W"), ("s_ext", "s_ext")], "", 3))
    samp = [("n_P", "lift points per item (P)"), ("n_Pall", "all lift points of the item"), ("nn_med_mm", "median nearest-neighbour spacing of P (mm)"), ("cap_cover_2mm", "share of the true upper cap with a lift point within 2 mm"), ("cover_2mm", "share of all true samples with a lift point within 2 mm (MAIN's)")]
    parts.append(block("Table 6. Sampling", samp, "", 3))
    ctxt = [("item_height_mm", "item height (mm)"), ("ctx_convexity", "convexity of the true samples (own)"), ("ctx_carve_sigma_mm", "run's carve sigma (mm)"), ("ctx_sigma_hat_mm", "run's pose-refinement sigma_hat (mm; rung B)"), ("ctx_dish_dz_mm", "dish offset dz (mm)")]
    parts.append(block("Table 7. Context", ctxt, "", 2))
    for sen in ("ip", "v3b"):
        keys = [("deficit_mm", "deficit"), ("T1_mm", "T1"), ("T2_mm", "T2"), ("T3_mm", "T3"), ("bias_cap_med_mm", "bias cap median"), ("bias_flat_med_mm", "bias flat median"), ("dist_all_med_mm", "nearest distance median"),
                ("sd_top_med_mm", "signed distance top-facing median"), ("sd_side_med_mm", "signed distance side-facing median"), ("sd_all_med_mm", "signed distance all median"),
                ("L_short_mm", "LM - LP"), ("W_short_mm", "WM - WP"), ("L_end_mean_mm", "long-axis end shortfall (mean)"), ("W_end_mean_mm", "short-axis end shortfall (mean)")]
        parts.append(pair("Table 8a. Rung B minus rung NP on the same items ({sen}, GT masks), in mm: what sensing adds to each term", keys, sen))
        parts.append(pair("Table 8b. The same in percent of the item height ({sen}, GT masks)", [(k + "__pct", n) for k, n in keys if k not in ("dist_all_med_mm",)] + [("dist_all_med_mm__pct", "nearest distance median")], sen))
        parts.append(pair("Table 8c. Rung B minus rung NP ({sen}, GT masks): sampling", [("n_P", "lift points"), ("nn_med_mm", "nn spacing (mm)"), ("cap_cover_2mm", "upper-cap coverage"), ("cover_2mm", "coverage (MAIN's)")], sen, 3))
    sc_rows = []
    for l in lab:
        for term, v in res["scaling"][l].items():
            sc_rows.append([l, term, fmt(*v["spearman"], nd=2), fmt(*v["slope"], nd=3), fmt(*v["intercept_mm"], nd=2)])
    parts.append(md_table("Table 9 (extra, point estimates without an interval). How each term scales with the item height (items of a group; Spearman rank correlation; Theil-Sen line term = a + b x height with both in mm)", ["group", "term", "Spearman rho", "slope b", "intercept a (mm)"], sc_rows))
    return "\n".join(parts)


def main_gate(a) -> int:
    rows, ref = read_csv(a.cells), read_csv(a.ref)
    g = gate(rows, ref, a.json_dir, expected_cells=a.expected)
    Path(a.out).write_text(json.dumps(g, indent=1, default=float))
    print(json.dumps({k: g[k] for k in ("n_cells", "n_pass", "n_extra_failed", "split_ok", "split_max_abs_mm", "max_rel", "failed", "internal_mismatch", "leak_not_ok", "missing_in_ref") if k in g}, default=float)[:3000])
    if "receipts" in g:
        print("receipts:", json.dumps(g["receipts"], default=float)[:800])
    return 0 if g["n_pass"] == g["n_cells"] else 3


def main_compare(a) -> int:
    """Run 2 repeats every measure of run 1: the columns the two collected CSV files have in common are compared cell by cell (the timing, the code commit and the file count are not)."""
    ra = {(r["celltag"], r["scene"]): r for r in read_csv(a.a)}
    rb = {(r["celltag"], r["scene"]): r for r in read_csv(a.b)}
    common = sorted(set(ra) & set(rb))
    ca, cb = list(next(iter(ra.values())).keys()), set(next(iter(rb.values())).keys())
    cols = [c for c in ca if c in cb and c not in ("seconds", "code_commit", "leak_n_files")]
    diff: dict = {}
    for c in cols:
        mx, nd = 0.0, 0
        for k in common:
            x, y = ra[k][c], rb[k][c]
            if x == y:
                continue
            fx, fy = num(x), num(y)
            if math.isnan(fx) and math.isnan(fy):
                if x != y and not (x in ("", "nan") and y in ("", "nan")):
                    nd += 1
                continue
            d = float("inf") if math.isnan(fx) != math.isnan(fy) else abs(fx - fy)
            if d > 1e-12 * max(1.0, abs(fx) if math.isfinite(fx) else 1.0):
                nd += 1
                mx = max(mx, d)
        if nd:
            diff[c] = {"n_differing_cells": nd, "max_abs_diff": mx}
    out = {"n_cells_a": len(ra), "n_cells_b": len(rb), "n_common": len(common), "columns_compared": len(cols), "columns_only_in_b": sorted(cb - set(ca))[:200], "n_columns_only_in_b": len(cb - set(ca)), "columns_with_differences": diff}
    Path(a.out).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "columns_only_in_b"}, default=float)[:1500])
    return 0 if not diff else 3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--a", required=True)
    c.add_argument("--b", required=True)
    c.add_argument("--out", required=True)
    g = sub.add_parser("gate")
    g.add_argument("--cells", required=True)
    g.add_argument("--ref", required=True)
    g.add_argument("--json-dir", default="")
    g.add_argument("--out", required=True)
    g.add_argument("--expected", type=int, default=None)
    t = sub.add_parser("tables")
    t.add_argument("--cells", required=True)
    t.add_argument("--ref", required=True)
    t.add_argument("--out-dir", required=True)
    t.add_argument("--json-dir", default="")
    a = ap.parse_args(argv)
    return main_gate(a) if a.mode == "gate" else (main_compare(a) if a.mode == "compare" else main_tables(a))


if __name__ == "__main__":
    raise SystemExit(main())
