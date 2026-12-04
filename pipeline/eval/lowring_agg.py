"""Aggregate the low-ring arms (docs/LOW_RING.md section 0): paired, scene-clustered comparisons of every arm against T0 on the surfbias rows (numpy / scipy only, runs locally on copied JSONs).

    python -m eval.lowring_agg --runs ROOT --arms T0,T1,T2,T3,T4,T5 --rungs B,P,NP --out DIR [--boot 2000] [--lists-dir DIR]

ROOT/<arm>/<rung>/<arm>/<scene>.json are `eval.lowring_run` (= `eval.surfbias_run`) outputs, tag = set = arm.  Rows: one per scored item (`total_ml` = V_final - V_gt in mL, `gt_ml`, budget components in mL, `kind`,
`convexity`, `path`).  Everything below is pre-declared in section 0 of the doc; this file only implements it:

* APE_i = 100 |total_i| / gt_i, signed_i = 100 total_i / gt_i.  Primary statistic Delta = median(APE_arm) - median(APE_T0) on the matched items (scene, item id), scene-clustered bootstrap (2000 resamples,
  seed 0, scenes resampled jointly for both arms, percentile CI).  Mechanism m_i = 100 (hidden + far) / gt at rung NP (variant: + bottom_vis).
* Complete case: scenes missing in any arm / rung are dropped from every comparison.
* frac variants (section 0.7): V'(k) = V + (1 - k) f on carve-path items, f = -hidden_model; k in {1 stock, 0 off, fitted}; fitted on one half of the DEV scenes by grid, checked on the other (both directions;
  the pooled out-of-fold prediction has every item held out).
* Decision rule (section 0.9) evaluated per arm.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.surfbias_agg import load_rows

ARMS = ("T0", "T1", "T2", "T3", "T4", "T5")
RUNGS = ("B", "P", "NP")
COMPS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual")
K_GRID = np.round(np.arange(0.0, 2.0001, 0.05), 2)           # pre-declared (docs/LOW_RING.md 0.7)
K_GRID_EXT = np.round(np.arange(0.0, 4.0001, 0.05), 2)       # labelled extension: the pre-declared grid is truncated at k = 2 and T0's optimum at rung B sits on that bound
ADOPT_DELTA_PTS, ADOPT_BIAS_PTS, NULL_DELTA_PTS = 2.0, 3.0, 1.0


# ------------------------------------------------------------------------------------------------------------- basics
def scene_num(scene: str) -> int:
    return int(scene.lstrip("s"))


def half_of(scene: str) -> str:
    """Pre-declared split: A = (N // 4) % 2 == 0, B = odd (docs/LOW_RING.md section 0.7)."""
    return "A" if (scene_num(scene) // 4) % 2 == 0 else "B"


def ape(r: dict) -> float:
    return 100.0 * abs(r["total_ml"]) / r["gt_ml"]


def signed(r: dict) -> float:
    return 100.0 * r["total_ml"] / r["gt_ml"]


def mech(r: dict, with_bottom: bool = False) -> float:
    v = (r.get("hidden") or 0.0) + (r.get("far") or 0.0) + ((r.get("bottom_vis") or 0.0) if with_bottom else 0.0)
    return 100.0 * v / r["gt_ml"]


def frac_ml(r: dict) -> float:
    """The stock frac subtraction (mL) of a carve-path item; plane-closing items carry no frac (their hidden_model is the underside correction)."""
    return 0.0 if r.get("path", "carve") == "plane" else -(r.get("hidden_model") or 0.0)


def key(r: dict) -> tuple:
    return (r["scene"], r["id"])


def load_all(root: Path, arms, rungs) -> dict:
    return {a: {g: {key(r): r for r in load_rows(root, a, g)} for g in rungs} for a in arms}


def complete_scenes(R: dict, arms, rungs) -> tuple[set, set]:
    """(scenes present with at least one row in every arm and rung, all scenes seen)."""
    per = [{k[0] for k in R[a][g]} for a in arms for g in rungs]
    return (set.intersection(*per) if per else set()), (set.union(*per) if per else set())


def matched(R: dict, arm: str, rung: str, base: str, scenes: set) -> list[tuple]:
    A, B = R[arm][rung], R[base][rung]
    return sorted(k for k in A if k in B and k[0] in scenes)


def boot_stat(groups: list, stat, n: int = 2000, seed: int = 0):
    """groups: per scene a tuple of arrays (one per arm / series).  stat(list of concatenated arrays) -> float.  -> (point, lo, hi) scene-clustered percentile CI."""
    if not groups:
        return (float("nan"),) * 3
    k = len(groups[0])
    pt = stat([np.concatenate([g[i] for g in groups]) for i in range(k)])
    rng = np.random.default_rng(seed)
    est = np.empty(n)
    m = len(groups)
    for b in range(n):
        pick = rng.integers(0, m, m)
        est[b] = stat([np.concatenate([groups[j][i] for j in pick]) for i in range(k)])
    return float(pt), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def by_scene(keys: list, *series) -> list:
    """Group aligned value arrays by scene -> [(arr_1, ..., arr_k)] in scene order."""
    sc = np.array([k[0] for k in keys])
    out = []
    for s in sorted(set(sc)):
        m = sc == s
        out.append(tuple(np.asarray(v, float)[m] for v in series))
    return out


def fmt(t, d: int = 1) -> str:
    return "n/a" if t is None or not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def verdict(t) -> str:
    """Sign of a paired change (negative = better): '-' improving (CI below 0), '+' worse (CI above 0), '0' not significant."""
    if t is None or not np.isfinite(t[0]):
        return "?"
    return "-" if t[2] < 0 else ("+" if t[1] > 0 else "0")


# ------------------------------------------------------------------------------------------------------------- paired comparison
def paired_delta(R: dict, arm: str, rung: str, base: str, scenes: set, fn, stat=np.median, keys=None, n: int = 2000) -> dict:
    """stat(fn(arm rows)) - stat(fn(base rows)) over the matched items, scene-clustered bootstrap; plus both medians and the paired item differences."""
    ks = keys if keys is not None else matched(R, arm, rung, base, scenes)
    if not ks:
        return {"n": 0}
    a = np.array([fn(R[arm][rung][k]) for k in ks])
    b = np.array([fn(R[base][rung][k]) for k in ks])
    g = by_scene(ks, a, b)
    d = boot_stat(g, lambda s: float(stat(s[0]) - stat(s[1])), n)
    pa = boot_stat(g, lambda s: float(stat(s[0])), n)
    pb = boot_stat(g, lambda s: float(stat(s[1])), n)
    pd = boot_stat(by_scene(ks, a - b), lambda s: float(np.median(s[0])), n)
    return {"n": len(ks), "n_scenes": len({k[0] for k in ks}), "arm": pa, "base": pb, "delta": d, "item_median_delta": pd, "share_improved": float(np.mean(a < b)), "share_worse": float(np.mean(a > b))}


def strata_defs(R: dict, base: str, scenes: set, rungs=RUNGS) -> dict[str, set]:
    """Item sets (keys) of the pre-declared strata, defined on the T0 rows (items are the same in every arm)."""
    B0 = {k: r for k, r in R[base]["B"].items() if k[0] in scenes}
    NP0 = {k: r for k, r in R[base]["NP"].items() if k[0] in scenes}
    keys = set(B0) | set(NP0)
    ref = {k: (B0.get(k) or NP0.get(k)) for k in keys}
    gts = np.array([r["gt_ml"] for r in ref.values()])
    q1, q2 = np.percentile(gts, [100 / 3, 200 / 3])
    conv = np.array([r["convexity"] for r in ref.values() if r.get("convexity") is not None])
    cm = float(np.median(conv))
    far = sorted(((r.get("far") or 0.0, k) for k, r in B0.items()), reverse=True)
    out = {"all": set(keys), "plate": {k for k, r in ref.items() if r.get("kind") == "plate"}, "bowl": {k for k, r in ref.items() if r.get("kind") == "bowl"},
           f"convex (>= {cm:.2f})": {k for k, r in ref.items() if (r.get("convexity") or 0) >= cm}, f"concave (< {cm:.2f})": {k for k, r in ref.items() if r.get("convexity") is not None and r["convexity"] < cm},
           f"small (<= {q1:.0f} mL)": {k for k, r in ref.items() if r["gt_ml"] <= q1}, f"mid ({q1:.0f}-{q2:.0f} mL)": {k for k, r in ref.items() if q1 < r["gt_ml"] <= q2},
           f"large (> {q2:.0f} mL)": {k for k, r in ref.items() if r["gt_ml"] > q2},
           "10 heaviest far (T0, B; selected on T0)": {k for _, k in far[:10]},
           "T0 carve path (B)": {k for k, r in B0.items() if r.get("path", "carve") == "carve"}, "T0 plane path (B)": {k for k, r in B0.items() if r.get("path") == "plane"}}
    return out


def budget_row(R: dict, arm: str, rung: str, scenes: set, keys: set | None = None) -> dict:
    rows = [r for k, r in R[arm][rung].items() if k[0] in scenes and (keys is None or k in keys)]
    if not rows:
        return {"n": 0}
    gt = np.array([r["gt_ml"] for r in rows])
    out = {"n": len(rows), "ape": float(np.median([ape(r) for r in rows])), "signed": float(np.median([signed(r) for r in rows]))}
    for c in COMPS:
        out[c] = float(np.median([100 * (r.get(c) or 0.0) / g for r, g in zip(rows, gt)]))
    out["hidden+far"] = float(np.median([mech(r) for r in rows]))
    return out


# ------------------------------------------------------------------------------------------------------------- frac variants
def v_prime_err(r: dict, k: float) -> float:
    """Signed error (mL) of the item with the frac term scaled by k."""
    return r["total_ml"] + (1.0 - k) * frac_ml(r)


def fit_k(rows: list[dict], grid=None) -> float:
    """k in the grid (default K_GRID) minimising the median strict APE of `rows`; ties -> the k closest to 1."""
    grid = K_GRID if grid is None else grid
    if not rows:
        return 1.0
    sc = np.array([np.median([100 * abs(v_prime_err(r, k)) / r["gt_ml"] for r in rows]) for k in grid])
    best = np.flatnonzero(sc <= sc.min() + 1e-12)
    return float(grid[best[np.argmin(np.abs(grid[best] - 1.0))]])


def frac_study(R: dict, arms, rung: str, scenes: set, base: str = "T0", n: int = 2000, grid=None) -> dict:
    """Per arm: fit k on half A -> check on half B and on B -> A; pooled out-of-fold variant (c) vs stock (a) and off (b).  Also the T0-fitted k applied to the arm."""
    out = {}
    halves = {s: half_of(s) for s in scenes}
    keys_all = {a: sorted(k for k in R[a][rung] if k[0] in scenes) for a in arms}
    for a in arms:
        ks = keys_all[a]
        if not ks:
            continue
        rows = {k: R[a][rung][k] for k in ks}
        kfit = {h: fit_k([rows[k] for k in ks if halves[k[0]] == h], grid) for h in ("A", "B")}      # k fitted on half h
        k_oof = {k: kfit["B" if halves[k[0]] == "A" else "A"] for k in ks}                          # item checked in half X uses k fitted on the other half
        k0 = {h: fit_k([R[base][rung][k] for k in keys_all[base] if halves[k[0]] == h], grid) for h in ("A", "B")} if keys_all.get(base) else {}
        res = {"k_fit_on_A": kfit["A"], "k_fit_on_B": kfit["B"], "k_T0_fit_on_A": k0.get("A"), "k_T0_fit_on_B": k0.get("B")}

        def stats(sel: list, kfun):
            e = np.array([100 * abs(v_prime_err(rows[k], kfun(k))) / rows[k]["gt_ml"] for k in sel])
            s = np.array([100 * v_prime_err(rows[k], kfun(k)) / rows[k]["gt_ml"] for k in sel])
            g = by_scene(sel, e, s)
            return {"n": len(sel), "ape": boot_stat(g, lambda x: float(np.median(x[0])), n), "signed": boot_stat(g, lambda x: float(np.median(x[1])), n)}

        def delta(sel: list, kf1, kf2):
            e1 = np.array([100 * abs(v_prime_err(rows[k], kf1(k))) / rows[k]["gt_ml"] for k in sel])
            e2 = np.array([100 * abs(v_prime_err(rows[k], kf2(k))) / rows[k]["gt_ml"] for k in sel])
            return boot_stat(by_scene(sel, e1, e2), lambda x: float(np.median(x[0]) - np.median(x[1])), n)
        for tag, sel in (("pooled out-of-fold", ks), ("fit A -> check B", [k for k in ks if halves[k[0]] == "B"]), ("fit B -> check A", [k for k in ks if halves[k[0]] == "A"])):
            if not sel:
                continue
            kc = (lambda k: k_oof[k]) if tag == "pooled out-of-fold" else (lambda k, _h=("A" if "fit A" in tag else "B"): kfit[_h])
            res[tag] = {"a_stock": stats(sel, lambda k: 1.0), "b_off": stats(sel, lambda k: 0.0), "c_fitted": stats(sel, kc),
                        "delta_b_vs_a": delta(sel, lambda k: 0.0, lambda k: 1.0), "delta_c_vs_a": delta(sel, kc, lambda k: 1.0)}
            if k0:
                kt = (lambda k: k0["B" if halves[k[0]] == "A" else "A"]) if tag == "pooled out-of-fold" else (lambda k, _h=("A" if "fit A" in tag else "B"): k0[_h])
                res[tag]["c_T0_k_transfer"] = stats(sel, kt)
                res[tag]["delta_T0k_vs_a"] = delta(sel, kt, lambda k: 1.0)
            if a != base and keys_all.get(base) and k0:       # variant (c) of this arm against the STOCK T0 (variant a of T0: the arm's refit as a protocol change) and against T0's OWN refit (c vs c: gain not due to the refit alone)
                both = [k for k in sel if k in R[base][rung]]
                if both:
                    e1 = np.array([100 * abs(v_prime_err(rows[k], kc(k))) / rows[k]["gt_ml"] for k in both])
                    e2 = np.array([100 * abs(v_prime_err(R[base][rung][k], 1.0)) / R[base][rung][k]["gt_ml"] for k in both])
                    e3 = np.array([100 * abs(v_prime_err(R[base][rung][k], kt(k))) / R[base][rung][k]["gt_ml"] for k in both])
                    res[tag]["delta_c_vs_T0a"] = boot_stat(by_scene(both, e1, e2), lambda x: float(np.median(x[0]) - np.median(x[1])), n)
                    res[tag]["delta_c_vs_T0c"] = boot_stat(by_scene(both, e1, e3), lambda x: float(np.median(x[0]) - np.median(x[1])), n)
        out[a] = res
    return out


# ------------------------------------------------------------------------------------------------------------- the study
CONTRASTS = (("T6", "T2"), ("T6s", "T6"), ("T6x", "T6"), ("T5", "T4"), ("T4", "T0"),
             ("T0_so", "T0"), ("T2_so", "T2"), ("T6s_so", "T6s"), ("T6_so", "T6"), ("T2_so", "T0_so"), ("T6s_so", "T0_so"), ("T6_so", "T0_so"), ("T6_so", "T2_so"),
             ("T6s_v2", "T6s"), ("T6_v2", "T6"), ("T6_v2", "T2"))      # extra pairings (a vs b) next to every arm vs T0


def contrast_block(R: dict, a: str, b: str, scenes: set, rungs, boot: int) -> dict:
    blk = {g: {"ape": paired_delta(R, a, g, b, scenes, ape, n=boot), "signed": paired_delta(R, a, g, b, scenes, signed, n=boot)} for g in rungs}
    if "NP" in rungs:
        blk["NP"]["mech"] = paired_delta(R, a, "NP", b, scenes, mech, n=boot)
        blk["NP"]["mech_with_bottom_vis"] = paired_delta(R, a, "NP", b, scenes, lambda r: mech(r, True), n=boot)
    return blk


def runtime_table(root: Path, arms, rungs, scenes: set) -> dict:
    """Median pipeline seconds per scan (volseg_run `run.seconds`, one scan = one scene JSON) per arm and rung, and per frame."""
    out: dict = {}
    for a in arms:
        out[a] = {}
        for g in rungs:
            sec = []
            for f in sorted((root / a / g).glob("*/*.json")):
                if f.name.endswith(".caps.json"):
                    continue
                z = json.loads(f.read_text())
                if "error" in z or z.get("scene") not in scenes:
                    continue
                v = (z.get("run") or {}).get("seconds")
                if v is not None:
                    sec.append(float(v))
            out[a][g] = {"n": len(sec), "median_s": float(np.median(sec)) if sec else None}
    return out


def pose_error_table(gtcheck_dir: Path, arms) -> dict:
    """Exported-pose error per arm from the GT-pose gate files (gtcheck/<arm>.json: per scan drift_t_mm_med / max, drift_rot_deg_med / max, n_frames): median over scans of the per-scan median and max."""
    out = {}
    for a in arms:
        f = Path(gtcheck_dir) / f"{a}.json"
        if not f.exists():
            continue
        g = json.loads(f.read_text())
        out[a] = {"n_scans": len(g), "n_frames": sorted({x["n_frames"] for x in g}), "trans_mm_median_of_median": float(np.median([x["drift_t_mm_med"] for x in g])),
                  "trans_mm_median_of_max": float(np.median([x["drift_t_mm_max"] for x in g])), "trans_mm_max": float(max(x["drift_t_mm_max"] for x in g)),
                  "rot_deg_median_of_median": float(np.median([x["drift_rot_deg_med"] for x in g])), "rot_deg_median_of_max": float(np.median([x["drift_rot_deg_max"] for x in g])),
                  "rot_deg_max": float(max(x["drift_rot_deg_max"] for x in g)), "gate_ok": bool(all(x["ok"] for x in g))}
    return out


def oracle_tables(R: dict, oracle_dir: Path, scenes: set, base: str = "T0", boot: int = 2000) -> dict:
    """Unseeable residual (O_env, O_env15) as % of V_true per item (eval.lowring_oracle), by stratum, with scene-clustered CIs; matched to the T0 rows by (scene, item id)."""
    rows = {}
    for f in sorted(Path(oracle_dir).glob("*.json")):
        z = json.loads(f.read_text())
        if z["scene"] not in scenes:
            continue
        for it in z["items"]:
            rows[(z["scene"], int(it["id"]))] = {**it, "scene": z["scene"], "kind": z["kind"]}
    ref = R[base]["B"]
    far = sorted(((r.get("far") or 0.0, k) for k, r in ref.items() if k[0] in scenes), reverse=True)
    heavy = {k for _, k in far[:10]}
    keys = [k for k in rows if k in R[base]["NP"] or k in R[base]["B"]]
    strata = {"all": set(keys), "plate": {k for k in keys if rows[k]["kind"] == "plate"}, "bowl": {k for k in keys if rows[k]["kind"] == "bowl"},
              "isolated": {k for k in keys if rows[k]["cls"] == "isolated"}, "touching": {k for k in keys if rows[k]["cls"] == "touching"}, "stacked": {k for k in keys if rows[k]["cls"] == "stacked"},
              "10 heaviest far (T0, B)": {k for k in keys if k in heavy}}
    out = {"n_items": len(keys), "strata": {}}
    for name, ks in strata.items():
        ks = sorted(ks)
        if len(ks) < 3:
            continue
        r0 = np.array([rows[k]["residual_el0_pct"] for k in ks])
        r15 = np.array([rows[k]["residual_el15_pct"] for k in ks])
        gt = np.array([rows[k]["gt_ml"] for k in ks])
        v0 = np.array([rows[k]["env_el0_ml"] - rows[k]["gt_ml"] for k in ks])
        v15 = np.array([rows[k]["env_el15_ml"] - rows[k]["gt_ml"] for k in ks])
        g = by_scene(ks, r0, r15, gt, v0, v15)
        out["strata"][name] = {"n": len(ks), "median_el0": boot_stat(g, lambda x: float(np.median(x[0])), boot), "median_el15": boot_stat(g, lambda x: float(np.median(x[1])), boot),
                               "pooled_el0": boot_stat(g, lambda x: float(100 * x[3].sum() / x[2].sum()), boot), "pooled_el15": boot_stat(g, lambda x: float(100 * x[4].sum() / x[2].sum()), boot),
                               "seeable15_frac_mean": float(np.mean([rows[k]["seeable15_frac"] for k in ks])), "seeable0_frac_mean": float(np.mean([rows[k]["seeable0_frac"] for k in ks]))}
    # gap to the ceiling at NP: hidden + far of every arm minus the item's own residual
    out["gap_to_ceiling_np"] = {}
    for a in R:
        if "NP" not in R[a]:
            continue
        ks = sorted(k for k in keys if k in R[a]["NP"] and k[0] in scenes)
        if len(ks) < 3:
            continue
        m = np.array([mech(R[a]["NP"][k]) for k in ks])
        r15 = np.array([rows[k]["residual_el15_pct"] for k in ks])
        r0 = np.array([rows[k]["residual_el0_pct"] for k in ks])
        g = by_scene(ks, m, r15, r0)
        out["gap_to_ceiling_np"][a] = {"n": len(ks), "hidden_far_median": boot_stat(g, lambda x: float(np.median(x[0])), boot), "ceiling_el15_median": boot_stat(g, lambda x: float(np.median(x[1])), boot),
                                       "ceiling_el0_median": boot_stat(g, lambda x: float(np.median(x[2])), boot), "excess_over_el15_median": boot_stat(g, lambda x: float(np.median(x[0] - x[1])), boot)}
    return out


def coverage_tables(R: dict, cov_dir: Path, arms, scenes: set, boot: int = 2000) -> dict:
    """Coverage (observed share of the seeable samples; eval.lowring_oracle.coverage JSONs cov/<arm>/<scene>.json) per arm, and its relation to the unseen volume (hidden + far at NP) and the error."""
    from scipy.stats import spearmanr
    out: dict = {}
    for a in arms:
        d = Path(cov_dir) / a
        if not d.is_dir():
            continue
        items = {}
        pooled = []
        for f in sorted(d.glob("*.json")):
            z = json.loads(f.read_text())
            if z["scan"] not in scenes:
                continue
            pooled.append((z["scan"], z["pooled"]["see15"], z["pooled"]["see0"], z["pooled"]["all"]))
            for i, v in z["items"].items():
                items[(z["scan"], int(i))] = v
        if not items:
            continue
        ks = sorted(items)
        c15 = np.array([np.nan if items[k]["cov15"] is None else items[k]["cov15"] for k in ks])
        c0 = np.array([np.nan if items[k]["cov0"] is None else items[k]["cov0"] for k in ks])
        g = by_scene(ks, c15, c0)
        blk = {"n_items": len(ks), "n_scans": len(pooled), "cov15_median": boot_stat([(x[0][np.isfinite(x[0])], x[1][np.isfinite(x[1])]) for x in g], lambda x: float(np.median(x[0])), boot),
               "cov0_median": boot_stat([(x[0][np.isfinite(x[0])], x[1][np.isfinite(x[1])]) for x in g], lambda x: float(np.median(x[1])), boot),
               "scan_pooled_cov15_median": float(np.median([p[1] for p in pooled if p[1] is not None])), "scan_pooled_cov0_median": float(np.median([p[2] for p in pooled if p[2] is not None]))}
        if a in R and "NP" in R[a]:
            kk = [k for k in ks if k in R[a]["NP"] and np.isfinite(items[k]["cov15"] if items[k]["cov15"] is not None else np.nan)]
            if len(kk) >= 8:
                cv = np.array([items[k]["cov15"] for k in kk])
                hf = np.array([mech(R[a]["NP"][k]) for k in kk])
                ap = np.array([ape(R[a]["NP"][k]) for k in kk])
                blk["spearman_cov15_vs_hidden_far_NP"] = float(spearmanr(cv, hf).correlation)
                blk["spearman_cov15_vs_ape_NP"] = float(spearmanr(cv, ap).correlation)
                if "B" in R[a]:
                    kb = [k for k in kk if k in R[a]["B"]]
                    if len(kb) >= 8:
                        blk["spearman_cov15_vs_ape_B"] = float(spearmanr([items[k]["cov15"] for k in kb], [ape(R[a]["B"][k]) for k in kb]).correlation)
        out[a] = blk
    # pooled over arms: item-level binned curve (coverage bin -> median hidden + far at NP, median APE at NP and B)
    xs, hs, aN, aB, ar = [], [], [], [], []
    for a in out:
        d = Path(cov_dir) / a
        for f in sorted(d.glob("*.json")):
            z = json.loads(f.read_text())
            if z["scan"] not in scenes:
                continue
            for i, v in z["items"].items():
                k = (z["scan"], int(i))
                if v["cov15"] is None or k not in R[a]["NP"]:
                    continue
                xs.append(v["cov15"]); hs.append(mech(R[a]["NP"][k])); aN.append(ape(R[a]["NP"][k])); ar.append(a)
                aB.append(ape(R[a]["B"][k]) if k in R[a]["B"] else np.nan)
    if xs:
        xs, hs, aN, aB = map(np.array, (xs, hs, aN, aB))
        edges = [0.0, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 1.0001]
        out["_binned"] = [{"cov15_bin": [edges[i], edges[i + 1]], "n": int(((xs >= edges[i]) & (xs < edges[i + 1])).sum()),
                           "median_hidden_far_NP": float(np.median(hs[(xs >= edges[i]) & (xs < edges[i + 1])])) if ((xs >= edges[i]) & (xs < edges[i + 1])).any() else None,
                           "median_ape_NP": float(np.median(aN[(xs >= edges[i]) & (xs < edges[i + 1])])) if ((xs >= edges[i]) & (xs < edges[i + 1])).any() else None,
                           "median_ape_B": float(np.nanmedian(aB[(xs >= edges[i]) & (xs < edges[i + 1])])) if ((xs >= edges[i]) & (xs < edges[i + 1])).any() else None} for i in range(len(edges) - 1)]
    return out


def study(root: Path, arms, rungs, out: Path, boot: int = 2000, base: str = "T0", oracle_dir: Path | None = None, cov_dir: Path | None = None, gtcheck_dir: Path | None = None,
          dish: str | None = None) -> dict:
    R = load_all(root, arms, rungs)
    scenes, seen = complete_scenes(R, arms, rungs)
    res: dict = {"arms": list(arms), "rungs": list(rungs), "n_boot": boot, "dish_filter": dish}
    if dish:         # scope: one dish type only (project-owner scope change 2026-12-03: plates); the scene's dish kind is the container kind of its rows
        kinds: dict = {}
        for a in arms:
            for g in rungs:
                for k, r in R[a][g].items():
                    kinds.setdefault(k[0], r.get("kind"))
        res["scenes_dropped_by_dish_filter"] = sorted(s_ for s_ in scenes if kinds.get(s_) != dish)
        scenes = {s_ for s_ in scenes if kinds.get(s_) == dish}
        seen = seen & scenes | scenes
    res.update({"scenes_complete": sorted(scenes), "scenes_excluded": sorted(seen - scenes)})
    strata = strata_defs(R, base, scenes) if scenes else {}
    res["strata_sizes"] = {k: len(v) for k, v in strata.items()}
    res["budget"] = {a: {g: budget_row(R, a, g, scenes) for g in rungs} for a in arms}
    res["paired"] = {}
    for a in arms:
        if a == base:
            continue
        res["paired"][a] = {g: {"ape": paired_delta(R, a, g, base, scenes, ape, n=boot), "signed": paired_delta(R, a, g, base, scenes, signed, n=boot)} for g in rungs}
        if "NP" in rungs:
            res["paired"][a]["NP"]["mech"] = paired_delta(R, a, "NP", base, scenes, mech, n=boot)
            res["paired"][a]["NP"]["mech_with_bottom_vis"] = paired_delta(R, a, "NP", base, scenes, lambda r: mech(r, True), n=boot)
        for sname, sk in strata.items():
            if sname == "all":
                continue
            for g, fnm, fn in (("B", "ape", ape), ("NP", "mech", mech), ("NP", "ape", ape)):
                if g not in rungs:
                    continue
                ks = [k for k in matched(R, a, g, base, scenes) if k in sk]
                if len(ks) >= 4:
                    res["paired"][a].setdefault("strata", {}).setdefault(sname, {})[f"{fnm}@{g}"] = paired_delta(R, a, g, base, scenes, fn, keys=ks, n=max(boot // 2, 500))
        # path changes at B
        if "B" in rungs:
            kk = matched(R, a, "B", base, scenes)
            ch = sum(R[a]["B"][k].get("path", "carve") != R[base]["B"][k].get("path", "carve") for k in kk)
            res["paired"][a]["path_changes_B"] = {"n_items": len(kk), "n_changed": int(ch)}
    res["frac"] = {g: frac_study(R, arms, g, scenes, base, boot) for g in rungs}
    res["frac_ext"] = {g: frac_study(R, arms, g, scenes, base, boot, K_GRID_EXT) for g in rungs}
    res["decision"] = {a: decide(res, a) for a in arms if a != base}
    res["contrasts"] = {f"{a}_vs_{b}": contrast_block(R, a, b, scenes, rungs, boot) for a, b in CONTRASTS if a in arms and b in arms and not (b == base and a != base and False)}
    res["runtime"] = runtime_table(root, arms, rungs, scenes)
    if gtcheck_dir:
        res["pose_error"] = pose_error_table(gtcheck_dir, arms)
    if oracle_dir and Path(oracle_dir).is_dir():
        res["oracle"] = oracle_tables(R, Path(oracle_dir), scenes, base, boot)
    if cov_dir and Path(cov_dir).is_dir():
        res["coverage"] = coverage_tables(R, Path(cov_dir), arms, scenes, boot)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, default=float, indent=1))
    (out / "summary.md").write_text(render_md(res))
    write_items_csv(R, arms, rungs, scenes, out / "items.csv")
    return res


def decide(res: dict, arm: str) -> dict:
    """Section 0.9, per arm.  Returns the verdict and the facts behind it."""
    P = res["paired"][arm]
    v = {g: verdict(P[g]["ape"].get("delta")) for g in res["rungs"]}
    n_imp, n_bad = sum(x == "-" for x in v.values()), sum(x == "+" for x in v.values())
    rule = n_imp >= 2 and n_bad == 0
    dB = P["B"]["ape"].get("delta") if "B" in P else None
    mech_ok = "NP" in P and P["NP"].get("mech", {}).get("delta") is not None and P["NP"]["mech"]["delta"][2] < 0
    sb = P["B"]["signed"] if "B" in P else {}
    bias_move = (abs(sb["arm"][0]) - abs(sb["base"][0])) if sb.get("arm") else None
    adopt = bool(rule and dB is not None and dB[0] <= -ADOPT_DELTA_PTS and mech_ok and (bias_move is None or bias_move <= ADOPT_BIAS_PTS))
    ds = sb.get("delta")
    bias_worse = bool(bias_move is not None and bias_move > ADOPT_BIAS_PTS and ds is not None and (ds[1] > 0 or ds[2] < 0))     # |bias| up by more than 3 points and the paired change of the signed bias excludes 0
    harmful = bool((dB is not None and dB[1] > 0) or n_bad >= 2 or bias_worse)
    null = bool(n_imp == 0 or (dB is not None and abs(dB[0]) < NULL_DELTA_PTS))
    # fitted-k refit rule: pooled out-of-fold variant (c) of this arm against the STOCK T0 (variant a of T0)
    refit = None
    fr = res["frac"]
    try:
        vv = {g: verdict(fr[g][arm]["pooled out-of-fold"]["delta_c_vs_T0a"]) for g in res["rungs"]}
        vc = verdict(fr["B"][arm]["pooled out-of-fold"]["delta_c_vs_T0c"]) if "B" in res["rungs"] else "?"
        refit = {"verdicts": vv, "vs_T0_own_refit_B": vc, "rule": sum(x == "-" for x in vv.values()) >= 2 and sum(x == "+" for x in vv.values()) == 0 and vc == "-"}
    except KeyError:
        refit = None
    label = "ADOPT" if adopt else ("ADOPT WITH FRAC REFIT" if (refit and refit["rule"]) else ("HARMFUL" if harmful else ("NULL" if null else "INCONCLUSIVE")))
    return {"label": label, "rule_two_of_three": rule, "rung_verdicts": v, "delta_B": dB, "mech_ci_below_0": mech_ok, "bias_move_pts": bias_move, "refit": refit}


def write_items_csv(R: dict, arms, rungs, scenes: set, path: Path) -> None:
    import csv
    cols = ["scene", "id", "name", "kind", "path", "convexity", "gt_ml", "total_ml", "ape", "signed", "hidden", "far", "bottom_vis", "hidden_model", "shell", "top", "side", "support", "neighbour", "deep"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "rung"] + cols)
        for a in arms:
            for g in rungs:
                for k, r in sorted(R[a][g].items()):
                    if k[0] in scenes:
                        w.writerow([a, g] + [(round(ape(r), 4) if c == "ape" else round(signed(r), 4) if c == "signed" else r.get(c)) for c in cols])


def render_md(res: dict) -> str:
    L = [f"# lowring DEV summary (paired vs T0, scene-clustered bootstrap {res['n_boot']} x, seed 0)", "",
         f"Dish filter: {res.get('dish_filter') or 'none (all dishes)'}.  Complete-case scenes: {len(res['scenes_complete'])}; excluded (missing in an arm): {res['scenes_excluded'] or 'none'}; dropped by the dish filter: {len(res.get('scenes_dropped_by_dish_filter') or [])}.  Strata sizes: {res['strata_sizes']}", ""]
    L += ["## Arm x rung: strict per-item APE (median, matched items) and signed bias; paired delta vs T0 (points, negative = better)", "",
          "| arm | rung | n items | APE arm | APE T0 | Delta APE [CI] | signed arm | signed T0 | Delta signed [CI] | items improved / worse |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a, P in res["paired"].items():
        for g in res["rungs"]:
            x, s = P[g]["ape"], P[g]["signed"]
            if not x.get("n"):
                continue
            L.append(f"| {a} | {g} | {x['n']} | {fmt(x['arm'])} | {fmt(x['base'])} | **{fmt(x['delta'])}** | {fmt(s['arm'])} | {fmt(s['base'])} | {fmt(s['delta'])} | {x['share_improved']:.2f} / {x['share_worse']:.2f} |")
    L += ["", "## Mechanism: hidden + far as % of V_true at rung NP (median, matched items), paired delta vs T0", "",
          "| arm | n | arm | T0 | Delta [CI] | with bottom_vis: Delta [CI] |", "|---|---|---|---|---|---|"]
    for a, P in res["paired"].items():
        m = P.get("NP", {}).get("mech")
        if m and m.get("n"):
            mb = P["NP"]["mech_with_bottom_vis"]
            L.append(f"| {a} | {m['n']} | {fmt(m['arm'])} | {fmt(m['base'])} | **{fmt(m['delta'])}** | {fmt(mb['delta'])} |")
    L += ["", "## Budget per arm (median % of V_true over the complete-case items; ape / signed are item medians)", "",
          "| arm | rung | n | APE | signed | hidden | far | hidden+far | bottom_vis | hidden_model (-frac) | shell | top | side | support | neighbour |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in res["arms"]:
        for g in res["rungs"]:
            b = res["budget"][a][g]
            if b.get("n"):
                L.append(f"| {a} | {g} | {b['n']} | {b['ape']:.1f} | {b['signed']:.1f} | {b['hidden']:.1f} | {b['far']:.1f} | {b['hidden+far']:.1f} | {b['bottom_vis']:.1f} | {b['hidden_model']:.1f} | {b['shell']:.1f} | {b['top']:.1f} | {b['side']:.1f} | {b['support']:.1f} | {b['neighbour']:.1f} |")
    L += ["", "## Strata (paired Delta vs T0, points; negative = better)", ""]
    for a, P in res["paired"].items():
        if "strata" not in P:
            continue
        L += [f"### {a}", "", "| stratum | n | Delta APE@B [CI] | Delta APE@NP [CI] | Delta (hidden+far)@NP [CI] |", "|---|---|---|---|---|"]
        for s, d in P["strata"].items():
            n = (d.get("ape@B") or d.get("ape@NP") or d.get("mech@NP") or {}).get("n", 0)
            L.append(f"| {s} | {n} | " + " | ".join(fmt((d.get(c) or {}).get("delta")) for c in ("ape@B", "ape@NP", "mech@NP")) + " |")
        if P.get("path_changes_B"):
            L.append(f"\nB path changes vs T0: {P['path_changes_B']['n_changed']} of {P['path_changes_B']['n_items']} items.\n")
    for key_, title in (("frac", "## frac interaction (post-hoc k on carve-path items; PRE-DECLARED grid 0..2 step 0.05; split A = (N // 4) even, B = odd)"),
                        ("frac_ext", "## frac interaction, extended grid 0..4 (labelled extension: T0's optimum at B sits on the k = 2 bound of the declared grid)")):
        L += ["", title, ""]
        L += _frac_md(res[key_])
    L += _extra_md(res)
    L += ["## Decision rule (docs/LOW_RING.md section 0.9; uses the pre-declared grid)", "", "| arm | label | two-of-three rule | rung verdicts (B, P, NP; - better, + worse, 0 n.s.) | Delta B [CI] | mechanism CI < 0 | bias move (pts) |", "|---|---|---|---|---|---|---|"]
    for a, d in res["decision"].items():
        verd = ", ".join(k + ":" + v for k, v in d["rung_verdicts"].items())
        L.append(f"| {a} | **{d['label']}** | {d['rule_two_of_three']} | {verd} | {fmt(d['delta_B'])} | {d['mech_ci_below_0']} | "
                 + ("n/a" if d["bias_move_pts"] is None else "%.1f" % d["bias_move_pts"]) + " |")
    return "\n".join(L) + "\n"


def _extra_md(res: dict) -> list[str]:
    L: list[str] = []
    if res.get("contrasts"):
        L += ["", "## Extra contrasts (a vs b, paired, points; negative = a better)", "", "| contrast | rung | n | APE a | APE b | Delta APE [CI] | Delta signed [CI] | Delta (hidden+far)@NP [CI] |", "|---|---|---|---|---|---|---|---|"]
        for name, blk in res["contrasts"].items():
            for g in res["rungs"]:
                x, sg = blk[g]["ape"], blk[g]["signed"]
                if not x.get("n"):
                    continue
                mm = blk[g].get("mech")
                L.append(f"| {name} | {g} | {x['n']} | {fmt(x['arm'])} | {fmt(x['base'])} | **{fmt(x['delta'])}** | {fmt(sg['delta'])} | {fmt(mm['delta']) if mm else ''} |")
    if res.get("pose_error"):
        L += ["", "## Exported-pose error per arm (simulated drift random walk, per FRAME: longer scans drift further; GT-pose gate files)", "",
              "| arm | scans | frames | trans mm (median of scan medians / of scan maxima / max) | rot deg (median of medians / of maxima / max) | gate ok |", "|---|---|---|---|---|---|"]
        for a, v in res["pose_error"].items():
            L.append(f"| {a} | {v['n_scans']} | {v['n_frames']} | {v['trans_mm_median_of_median']:.1f} / {v['trans_mm_median_of_max']:.1f} / {v['trans_mm_max']:.1f} | {v['rot_deg_median_of_median']:.2f} / {v['rot_deg_median_of_max']:.2f} / {v['rot_deg_max']:.2f} | {v['gate_ok']} |")
    if res.get("runtime"):
        L += ["", "## Runtime of the volume stage (median seconds per scan, this machine class)", "", "| arm | " + " | ".join(res["rungs"]) + " |", "|---|" + "---|" * len(res["rungs"])]
        for a, v in res["runtime"].items():
            L.append(f"| {a} | " + " | ".join("n/a" if not v[g]["n"] else f"{v[g]['median_s']:.0f} (n={v[g]['n']})" for g in res["rungs"]) + " |")
    if res.get("oracle"):
        o = res["oracle"]
        L += ["", f"## Oracle ceiling: unseeable residual = (O_env - V_true) / V_true, per item ({o['n_items']} items; scene-clustered CI)", "",
              "| stratum | n | median el>=0 | median el>=15 | pooled el>=0 | pooled el>=15 | seeable surface share el>=15 / el>=0 |", "|---|---|---|---|---|---|---|"]
        for name, v in o["strata"].items():
            L.append(f"| {name} | {v['n']} | {fmt(v['median_el0'])} | {fmt(v['median_el15'])} | {fmt(v['pooled_el0'])} | {fmt(v['pooled_el15'])} | {v['seeable15_frac_mean']:.2f} / {v['seeable0_frac_mean']:.2f} |")
        L += ["", "Gap of every arm to the ceiling at rung NP (median % of V_true; hidden + far of the arm, the item's residual at el >= 15 / >= 0, and their per-item difference)", "",
              "| arm | n | hidden + far | ceiling el>=15 | ceiling el>=0 | excess over el>=15 |", "|---|---|---|---|---|---|"]
        for a, v in o["gap_to_ceiling_np"].items():
            L.append(f"| {a} | {v['n']} | {fmt(v['hidden_far_median'])} | {fmt(v['ceiling_el15_median'])} | {fmt(v['ceiling_el0_median'])} | {fmt(v['excess_over_el15_median'])} |")
    if res.get("coverage"):
        L += ["", "## Coverage (observed share of the seeable surface samples; clean depth, GT poses, 3 mm)", "",
              "| arm | items | scans | item median cov (el>=15) | item median cov (el>=0) | scan pooled cov15 / cov0 (median) | Spearman cov15 vs hidden+far NP | vs APE NP | vs APE B |", "|---|---|---|---|---|---|---|---|---|"]
        for a, v in res["coverage"].items():
            if a.startswith("_"):
                continue
            L.append(f"| {a} | {v['n_items']} | {v['n_scans']} | {fmt(v['cov15_median'], 3)} | {fmt(v['cov0_median'], 3)} | {v['scan_pooled_cov15_median']:.3f} / {v['scan_pooled_cov0_median']:.3f} | "
                     f"{v.get('spearman_cov15_vs_hidden_far_NP', float('nan')):.2f} | {v.get('spearman_cov15_vs_ape_NP', float('nan')):.2f} | {v.get('spearman_cov15_vs_ape_B', float('nan')):.2f} |")
        if res["coverage"].get("_binned"):
            L += ["", "Pooled over arms: item coverage (el>=15) bin -> unseen volume and error", "", "| cov15 bin | n | median hidden+far NP % | median APE NP % | median APE B % |", "|---|---|---|---|---|"]
            for b in res["coverage"]["_binned"]:
                if b["n"]:
                    L.append(f"| [{b['cov15_bin'][0]:.2f}, {min(b['cov15_bin'][1], 1.0):.2f}) | {b['n']} | {b['median_hidden_far_NP']:.1f} | {b['median_ape_NP']:.1f} | {b['median_ape_B']:.1f} |")
    return L


def _frac_md(FR: dict) -> list[str]:
    L: list[str] = []
    for g, F in FR.items():
        L += [f"### rung {g}", "", "| arm | k fit A / B | check | n | (a) stock APE / signed | (b) off APE / signed | (c) fitted APE / signed | Delta (b-a) [CI] | Delta (c-a) [CI] | T0-k transfer APE |", "|---|---|---|---|---|---|---|---|---|---|"]
        for a, r in F.items():
            for tag in ("pooled out-of-fold", "fit A -> check B", "fit B -> check A"):
                if tag not in r:
                    continue
                t = r[tag]
                L.append(f"| {a} | {r['k_fit_on_A']:.2f} / {r['k_fit_on_B']:.2f} | {tag} | {t['a_stock']['n']} | {fmt(t['a_stock']['ape'])} / {t['a_stock']['signed'][0]:.1f} | {fmt(t['b_off']['ape'])} / {t['b_off']['signed'][0]:.1f} | "
                         f"{fmt(t['c_fitted']['ape'])} / {t['c_fitted']['signed'][0]:.1f} | {fmt(t['delta_b_vs_a'])} | {fmt(t['delta_c_vs_a'])} | {fmt(t['c_T0_k_transfer']['ape']) if 'c_T0_k_transfer' in t else 'n/a'} |")
        L.append("")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--rungs", default=",".join(RUNGS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--base", default="T0", help="reference arm of the paired comparisons (T0_so for the support-oracle family)")
    ap.add_argument("--dish", default=None, choices=["plate", "bowl"], help="restrict every table to the scenes of one dish type (the study scope is plates)")
    ap.add_argument("--oracle-dir", type=Path, default=None)
    ap.add_argument("--cov-dir", type=Path, default=None)
    ap.add_argument("--gtcheck-dir", type=Path, default=None)
    a = ap.parse_args(argv)
    res = study(a.runs, tuple(a.arms.split(",")), tuple(a.rungs.split(",")), a.out, a.boot, base=a.base, oracle_dir=a.oracle_dir, cov_dir=a.cov_dir, gtcheck_dir=a.gtcheck_dir, dish=a.dish)
    print((a.out / "summary.md").read_text()[:6000])


if __name__ == "__main__":
    main()
