#!/usr/bin/env python3
"""Independent re-derivation of the scoring event of the SAM 3D fit track (docs/S3D_FIT.md 0.9 item 5).

Written from the declaration (S3D_FIT.md 0.7, 0.8, A1 to A4.2, VOL_DIAL.md 0.4 and 0.7, S3D_EASY.md 0.5) before any
output of the event was opened; numpy, pandas and the standard library only; it imports NOTHING from pipeline/eval.
The readings it had to choose are in results/s3dfit/indep_score/own_readings.md (committed before the first number).

Commands (worktree root; plain python3):
    python3 pipeline/tools/s3f_indep_score.py selftest
    python3 pipeline/tools/s3f_indep_score.py run --out results/s3dfit/indep_score [--B 10000] [--cells DIR]
The engine functions (load_inputs, matrices, add_candidates, verdict_run, make_table, ...) are imported by the
knife-edge driver and the comparison script of this re-derivation.
"""
import argparse
import hashlib
import io
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
S2 = os.path.join(ROOT, "results", "s3dfit", "stage2")
CELLS_DEFAULT = "/home/nate/data/foodseg_main/s3dfit/stage2/fits_run2/cells"
STAGED_DIR = "/home/nate/data/foodseg_main/s3dfit/stage2/score_in_run2"
SENS = ["ip", "v3b"]
SEED = 20261206
B_DEFAULT = 10000
TOL = 0.3
INFL = ["green bean", "yeast bread", "asparagus", "melons", "edamame"]
COMPS = ["V_close", "V_close_unclipped", "V_mesh", "V_sil", "V_tight"]
FITS = ["E0i", "R7", "R8"]
EXPECTED = {
    "fit_rows_run2.csv": "011126f79875f3541de84fbab542aca0b5699bb46992979f884545bbe594ed0e",
    "fit_rows_run1.csv": "216e65e31d25d853f98b9c63c5bc611a9a4ec74507f5a9034cf3d57d30698960",
    "candidates.json": "e352970fb72a742c2e34ccfecec56c320f00a02b61409dd4e1d07b11e6e50175",
    "truefit_rows_run1.csv": "87ce1654a3da9e01fc4b1f33ea34566f909c437861869949363416ed27690975",
    "run2_cells_manifest.csv": "e7b6adf1cd45c3ee07e04a3eadec234250533196eca8d60ba0493c65488c4388",
    "STAGED": "11855fbbc2e39abc17821e9f48a4d9cdd80a652fd931d17a4c8e09f4db582afe",
}


# ----------------------------------------------------------------------------------------------- io
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    with open(p, "rb") as f:
        return sha256_bytes(f.read())


def jdump(obj, path):
    def conv(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=conv, allow_nan=True)


def load_inputs():
    """Rows of run 2 + the TRUEfit lines of run 1 (the staged input of the candidates' run), rebuilt from the two
    committed files; returns (comb, d2, d1_without_truefit, candidates, info)."""
    p2 = os.path.join(S2, "fit_rows_run2.csv")
    p1 = os.path.join(S2, "fit_rows_run1.csv")
    raw2 = open(p2, "rb").read()
    raw1 = open(p1, "rb").read()
    assert raw2.endswith(b"\n") and raw1.endswith(b"\n")
    d1 = pd.read_csv(io.BytesIO(raw1), low_memory=False)
    lines1 = raw1.split(b"\n")[:-1]
    assert len(lines1) == len(d1) + 1, "a csv row spans several lines"
    is_true = d1["arm"].str.startswith("TRUEfit-").to_numpy()
    true_lines = [ln + b"\n" for ln, m in zip(lines1[1:], is_true) if m]
    staged = raw2 + b"".join(true_lines)
    d2 = pd.read_csv(io.BytesIO(raw2), low_memory=False)
    comb = pd.read_csv(io.BytesIO(staged), low_memory=False)
    cands = json.load(open(os.path.join(S2, "candidates.json")))
    info = {
        "sha256_fit_rows_run2": sha256_bytes(raw2),
        "sha256_fit_rows_run1": sha256_bytes(raw1),
        "sha256_candidates": sha256_file(os.path.join(S2, "candidates.json")),
        "sha256_truefit_rows_run1": sha256_file(os.path.join(S2, "truefit_rows_run1.csv")),
        "sha256_manifest": sha256_file(os.path.join(S2, "run2_cells_manifest.csv")),
        "sha256_staged_rebuilt": sha256_bytes(staged),
        "n_rows_run2": int(len(d2)),
        "n_truefit_lines_run1": int(len(true_lines)),
        "n_rows_combined": int(len(comb)),
    }
    sp = os.path.join(STAGED_DIR, "fit_rows.csv")
    if os.path.exists(sp):
        info["staged_file_on_disk_equals_rebuilt"] = bool(open(sp, "rb").read() == staged)
    info["hash_ok"] = {
        "fit_rows_run2.csv": info["sha256_fit_rows_run2"] == EXPECTED["fit_rows_run2.csv"],
        "fit_rows_run1.csv": info["sha256_fit_rows_run1"] == EXPECTED["fit_rows_run1.csv"],
        "candidates.json": info["sha256_candidates"] == EXPECTED["candidates.json"],
        "truefit_rows_run1.csv": info["sha256_truefit_rows_run1"] == EXPECTED["truefit_rows_run1.csv"],
        "run2_cells_manifest.csv": info["sha256_manifest"] == EXPECTED["run2_cells_manifest.csv"],
        "STAGED": info["sha256_staged_rebuilt"] == EXPECTED["STAGED"],
    }
    d1nt = d1[~is_true].reset_index(drop=True)
    return comb, d2, d1nt, cands, info


# ------------------------------------------------------------------------------------- matrices
def matrices(df, masks, rung):
    """Per (masks, rung): scenes sorted, category and true volume per scene, volumes (n, 2) per arm (sensor order
    ip, v3b)."""
    sub = df[(df["masks"] == masks) & (df["rung"] == rung)]
    scenes = sorted(sub["scene"].unique())
    pos = {s: i for i, s in enumerate(scenes)}
    n = len(scenes)
    first = sub.drop_duplicates("scene").set_index("scene").loc[scenes]
    assert (sub.groupby("scene")["true_vol_ml"].nunique() == 1).all(), "true volume differs inside a scene"
    assert (sub.groupby("scene")["category"].nunique() == 1).all()
    isf = sub["flagged"].astype(str).str.lower().isin(["true", "1", "1.0"])
    fa = isf.groupby(sub["scene"]).all().loc[scenes].to_numpy()
    fy = isf.groupby(sub["scene"]).any().loc[scenes].to_numpy()
    assert (fa == fy).all(), "flagged differs inside a scene"
    vols, kinds = {}, {}
    for arm, g in sub.groupby("arm", sort=False):
        a = np.full((n, 2), np.nan)
        for j, s in enumerate(SENS):
            gg = g[g["sensor"] == s]
            assert gg["scene"].is_unique, (arm, s)
            a[[pos[x] for x in gg["scene"]], j] = gg["volume_ml"].to_numpy(float)
        vols[arm] = a
        kinds[arm] = g["kind"].iloc[0]
    return {"masks": masks, "rung": rung, "scenes": scenes, "n": n,
            "cat": first["category"].to_numpy(), "truth": first["true_vol_ml"].to_numpy(float),
            "flagged": fa, "vols": vols, "kinds": kinds}


def log_blend(plane, other, w):
    """exp(w ln F(plane) + (1 - w) ln F(other)), F(v) = max(v, 1 mL) (S3D_EASY.md 0.9; w on plane closing)."""
    return np.exp(w * np.log(np.maximum(plane, 1.0)) + (1.0 - w) * np.log(np.maximum(other, 1.0)))


def add_candidates(mat, cands):
    """Adds the 18 candidates to mat['vols'] under their names (pure from the rows, blended computed here)."""
    for c in cands["candidates"]:
        pure = "%s|%s|%s" % (c["fit"], c["composition"], c["aggregate"])
        v = mat["vols"][pure]
        if c["blend_weight"] is not None:
            assert c["name"] == pure + "|w%s" % ("%g" % c["blend_weight"])
            v = log_blend(mat["vols"]["plane|stock"], v, c["blend_weight"])
        else:
            assert c["name"] == pure
        mat["vols"][c["name"]] = v
        mat["kinds"][c["name"]] = "candidate"
    return mat


# ------------------------------------------------------------------------------------- metrics
def ape(v, t):
    return 100.0 * np.abs(v - t[:, None]) / t[:, None]


def sgn(v, t):
    return 100.0 * (v - t[:, None]) / t[:, None]


def agg_score(x, mode="worse"):
    med = np.median(x, axis=0)
    return float(med.max() if mode == "worse" else med.mean())


# ------------------------------------------------------------------------------------ bootstrap
def draws(C, B, seed):
    return np.random.default_rng(seed).integers(0, C, size=(B, C))


def counts_from_draws(idx, C):
    B, m = idx.shape
    cnt = np.zeros((B, C), dtype=np.int64)
    np.add.at(cnt, (np.repeat(np.arange(B), m), idx.ravel()), 1)
    return cnt


def wmedian(x, w):
    """Median of the multiset (x_i repeated w[b, i] times) for every row b of w; the same value as np.median of the
    expanded sample (the two middle elements are averaged as 0.5 * (a + b))."""
    order = np.argsort(x, kind="stable")
    xs = x[order]
    cw = np.cumsum(w[:, order], axis=1)
    tot = cw[:, -1]
    lo = (tot - 1) // 2
    hi = tot // 2
    jlo = (cw > lo[:, None]).argmax(axis=1)
    jhi = (cw > hi[:, None]).argmax(axis=1)
    return 0.5 * (xs[jlo] + xs[jhi])


def rep_meds(x2, w):
    return np.stack([wmedian(x2[:, j], w) for j in range(x2.shape[1])], axis=1)


def rep_score_from_meds(m, mode="worse"):
    return m.max(axis=1) if mode == "worse" else m.mean(axis=1)


def interval(vec, method="linear", kind="percentile", point=None):
    if kind == "percentile":
        lo, hi = np.percentile(vec, [2.5, 97.5], method=method)
    elif kind == "basic":
        a, b = np.percentile(vec, [2.5, 97.5], method=method)
        lo, hi = 2.0 * point - b, 2.0 * point - a
    else:
        raise ValueError(kind)
    return float(lo), float(hi)


def cluster_index(cat, cluster="category"):
    if cluster == "category":
        u = sorted(set(cat.tolist()))
        m = {k: i for i, k in enumerate(u)}
        return np.array([m[x] for x in cat]), len(u)
    if cluster == "scene":
        return np.arange(len(cat)), len(cat)
    raise ValueError(cluster)


# ---------------------------------------------------------------------------------------- pick
def choose(scores, meta, tol=TOL, strict=False, tiebreak="declared"):
    scores = np.asarray(scores, float)
    best = float(scores.min())
    thr = best + tol
    if tiebreak == "best_only":
        k = int(np.argmin(scores))
        within = np.zeros(len(scores), bool)
        within[k] = True
        return k, within, thr
    within = (scores < thr) if strict else (scores <= thr)
    ids = np.flatnonzero(within)
    if tiebreak == "declared":
        key = lambda k: (meta[k]["changes"], meta[k]["distance"], meta[k]["plan_order"])
    elif tiebreak == "changes_then_score":
        key = lambda k: (meta[k]["changes"], scores[k], meta[k]["plan_order"])
    elif tiebreak == "changes_reverse_plan":
        key = lambda k: (meta[k]["changes"], meta[k]["distance"], -meta[k]["plan_order"])
    elif tiebreak == "plan_only":
        key = lambda k: meta[k]["plan_order"]
    else:
        raise ValueError(tiebreak)
    return int(min(ids, key=key)), within, thr


def loco(V, cats, names, meta, tol=TOL, strict=False, tiebreak="declared", mode="worse", t=None):
    """V (K, n, 2) volumes of the K candidates, cats (n,), t (n,) true volumes. Returns folds, pooled volumes (n, 2),
    the pick on all items."""
    K, n, _ = V.shape
    A = 100.0 * np.abs(V - t[None, :, None]) / t[None, :, None]
    folds, pred = [], np.full((n, 2), np.nan)
    winner_of_item = np.full(n, -1)
    for c in sorted(set(cats.tolist())):
        tr = cats != c
        med = np.median(A[:, tr, :], axis=1)
        sc = med.max(axis=1) if mode == "worse" else med.mean(axis=1)
        k, within, thr = choose(sc, meta, tol, strict, tiebreak)
        te = cats == c
        pred[te] = V[k][te]
        winner_of_item[te] = k
        gap = np.abs(sc - thr)
        folds.append({"held_out": c, "n_train": int(tr.sum()), "best_in_sample": float(sc.min()),
                      "best_name": names[int(np.argmin(sc))], "threshold": float(thr),
                      "n_within": int(within.sum()), "within": [names[i] for i in np.flatnonzero(within)],
                      "winner": names[k], "winner_score": float(sc[k]),
                      "margin_to_threshold": float(gap.min()),
                      "margin_candidate": names[int(np.argmin(gap))],
                      "scores": [float(x) for x in sc]})
    med = np.median(A, axis=1)
    sc = med.max(axis=1) if mode == "worse" else med.mean(axis=1)
    k, within, thr = choose(sc, meta, tol, strict, tiebreak)
    gap = np.abs(sc - thr)
    final = {"pick": names[k], "pick_index": k, "best_in_sample": float(sc.min()), "best_name": names[int(np.argmin(sc))],
             "threshold": float(thr), "within": [names[i] for i in np.flatnonzero(within)],
             "pick_score": float(sc[k]), "margin_to_threshold": float(gap.min()),
             "margin_candidate": names[int(np.argmin(gap))], "scores": [float(x) for x in sc]}
    return {"folds": folds, "pred": pred, "winner_of_item": winner_of_item, "final": final}


# ---------------------------------------------------------------------------------------- verdict
def verdict_run(gt, sam, cands, B=B_DEFAULT, seed=SEED, tol=TOL, strict=False, tiebreak="declared", mode="worse",
                cluster="category", method="linear", ikind="percentile", drop=None, bias_lim=3.0, chain_lim=1.0,
                restrict=None):
    """The verdict of 0.8 under one set of readings. gt and sam: matrices with the candidates added.
    drop: a category left out of everything (whole procedure re-run); restrict: boolean item mask."""
    meta = cands["candidates"]
    names = [c["name"] for c in meta]
    keep = np.ones(gt["n"], bool)
    if drop is not None:
        keep &= gt["cat"] != drop
    if restrict is not None:
        keep &= restrict
    t = gt["truth"][keep]
    cat = gt["cat"][keep]
    V = np.stack([gt["vols"][nm][keep] for nm in names])
    res = loco(V, cat, names, meta, tol, strict, tiebreak, mode, t)
    pred = res["pred"]
    proc_ape = ape(pred, t)
    proc_score = agg_score(proc_ape, mode)
    c1 = gt["vols"]["blend|w0.75"][keep]
    c2 = gt["vols"]["plane|stock"][keep]
    c1_ape, c2_ape = ape(c1, t), ape(c2, t)
    c1_score, c2_score = agg_score(c1_ape, mode), agg_score(c2_ape, mode)
    cidx, C = cluster_index(cat, cluster)
    cnt = counts_from_draws(draws(C, B, seed), C)
    w = cnt[:, cidx]
    m_proc, m_c1, m_c2 = rep_meds(proc_ape, w), rep_meds(c1_ape, w), rep_meds(c2_ape, w)
    r_proc, r_c1, r_c2 = (rep_score_from_meds(m, mode) for m in (m_proc, m_c1, m_c2))
    d1 = r_proc - r_c1
    d2 = r_proc - r_c2
    diff1, diff2 = proc_score - c1_score, proc_score - c2_score
    lo1, hi1 = interval(d1, method, ikind, diff1)
    lo2, hi2 = interval(d2, method, ikind, diff2)
    sp = np.median(sgn(pred, t), axis=0)
    bias_ok = bool(np.all(np.abs(sp) <= bias_lim))
    pk = res["final"]["pick"]
    out = {"options": {"B": B, "seed": seed, "tol": tol, "strict": strict, "tiebreak": tiebreak, "mode": mode,
                       "cluster": cluster, "method": method, "ikind": ikind, "drop": drop,
                       "n_items": int(keep.sum()), "n_clusters": int(C)},
           "pick": pk, "pick_score_in_sample": res["final"]["pick_score"],
           "pick_margin_to_threshold": res["final"]["margin_to_threshold"],
           "procedure_loco_score": proc_score,
           "procedure_median_ape": [float(x) for x in np.median(proc_ape, axis=0)],
           "procedure_p90_ape": [float(x) for x in np.percentile(proc_ape, 90, axis=0)],
           "c1_score": c1_score, "c1_median_ape": [float(x) for x in np.median(c1_ape, axis=0)],
           "c2_score": c2_score,
           "diff_to_c1": diff1, "diff_to_c1_lo": lo1, "diff_to_c1_hi": hi1,
           "diff_to_c2": diff2, "diff_to_c2_lo": lo2, "diff_to_c2_hi": hi2,
           "procedure_score_interval": interval(r_proc, method, ikind, proc_score),
           "c1_score_interval": interval(r_c1, method, ikind, c1_score),
           "signed_median_pooled": [float(x) for x in sp], "bias_ok": bias_ok,
           "loco": {k: v for k, v in res.items() if k in ("folds", "final")},
           "winner_counts": {}}
    for f in res["folds"]:
        out["winner_counts"][f["winner"]] = out["winner_counts"].get(f["winner"], 0) + 1
    # chain's masks
    if sam is not None:
        ts = sam["truth"][keep]
        ci = names.index(pk)
        pk_sam = ape(sam["vols"][pk][keep], ts)
        c1_sam = ape(sam["vols"]["blend|w0.75"][keep], ts)
        c2_sam = ape(sam["vols"]["plane|stock"][keep], ts)
        v1 = agg_score(pk_sam, mode) - agg_score(c1_sam, mode)
        chain = {"pick_score_sam": agg_score(pk_sam, mode), "c1_score_sam": agg_score(c1_sam, mode),
                 "c2_score_sam": agg_score(c2_sam, mode), "diff_pick_minus_c1": v1, "limit": chain_lim,
                 "ok": bool(v1 <= chain_lim)}
        # variant 2: the LOCO procedure's folds (picked on GT) applied to the sam volumes
        Vs = np.stack([sam["vols"][nm][keep] for nm in names])
        pred2 = np.empty_like(pred)
        for j in range(len(t)):
            pred2[j] = Vs[res["winner_of_item"][j]][j]
        v2 = agg_score(ape(pred2, ts), mode) - agg_score(c1_sam, mode)
        chain["variant2_loco_procedure_with_gt_picks_minus_c1"] = v2
        chain["variant2_ok"] = bool(v2 <= chain_lim)
        # variant 3: the whole procedure re-run on the sam rows
        res3 = loco(Vs, cat, names, meta, tol, strict, tiebreak, mode, ts)
        v3 = agg_score(ape(res3["pred"], ts), mode) - agg_score(c1_sam, mode)
        chain["variant3_procedure_rerun_on_sam_minus_c1"] = v3
        chain["variant3_ok"] = bool(v3 <= chain_lim)
        chain["variant3_pick"] = res3["final"]["pick"]
        out["chain"] = chain
        chain_ok = chain["ok"]
    else:
        chain_ok = True
    improving = hi1 < 0
    worse = lo1 > 0
    out["excludes_zero_improving"] = bool(improving)
    out["excludes_zero_worse"] = bool(worse)
    out["chain_ok"] = bool(chain_ok)
    out["label"] = "CANDIDATE" if (improving and bias_ok and chain_ok) else ("WORSE" if worse else "NULL")
    return out


# --------------------------------------------------------------------------------------- tables
def make_table(mat, item_mask, arms, B=B_DEFAULT, seed=SEED, mode="worse", method="linear", ref1="blend|w0.75",
               ref2="plane|stock", cluster="category"):
    idx = np.flatnonzero(item_mask)
    t = mat["truth"][idx]
    cidx, C = cluster_index(mat["cat"][idx], cluster)
    cnt = counts_from_draws(draws(C, B, seed), C)
    w = cnt[:, cidx]
    arms_all = list(dict.fromkeys(list(arms) + [ref1, ref2]))
    A = {a: ape(mat["vols"][a][idx], t) for a in arms_all}
    S = {a: sgn(mat["vols"][a][idx], t) for a in arms_all}
    repm = {a: rep_meds(A[a], w) for a in arms_all}
    reps = {a: rep_score_from_meds(repm[a], mode) for a in arms_all}
    pt = {a: agg_score(A[a], mode) for a in arms_all}
    rows = []
    for a in arms:
        med = np.median(A[a], axis=0)
        r = {"arm": a, "kind": mat["kinds"].get(a, ""), "n_items": int(len(idx)), "n_cat": int(C),
             "med_ip": med[0], "med_v3b": med[1], "score": pt[a],
             "mean_ip": A[a][:, 0].mean(), "mean_v3b": A[a][:, 1].mean(),
             "p90_ip": np.percentile(A[a][:, 0], 90), "p90_v3b": np.percentile(A[a][:, 1], 90),
             "signed_ip": np.median(S[a][:, 0]), "signed_v3b": np.median(S[a][:, 1])}
        for nm, vec in (("med_ip", repm[a][:, 0]), ("med_v3b", repm[a][:, 1]), ("score", reps[a])):
            lo, hi = interval(vec, method)
            r[nm + "_lo"], r[nm + "_hi"] = lo, hi
        for rn, rf in (("C1", ref1), ("C2", ref2)):
            d = reps[a] - reps[rf]
            lo, hi = interval(d, method)
            r["d_" + rn], r["d_" + rn + "_lo"], r["d_" + rn + "_hi"] = pt[a] - pt[rf], lo, hi
        rows.append(r)
    return pd.DataFrame(rows)


def pair_table(matA, matB, item_mask, pairs, B=B_DEFAULT, seed=SEED, mode="worse", method="linear", cluster="category"):
    """pairs: list of (label, armA, armB); volumes of armA from matA, of armB from matB (same scenes and items).
    Paired difference score(A) - score(B) with the clustered interval."""
    idx = np.flatnonzero(item_mask)
    t = matA["truth"][idx]
    assert np.array_equal(matA["truth"], matB["truth"]) and matA["scenes"] == matB["scenes"]
    cidx, C = cluster_index(matA["cat"][idx], cluster)
    w = counts_from_draws(draws(C, B, seed), C)[:, cidx]
    rows = []
    cache = {}

    def side(tag, mat, arm):
        key = (tag, arm)
        if key not in cache:
            Ax = ape(mat["vols"][arm][idx], t)
            cache[key] = (agg_score(Ax, mode), rep_score_from_meds(rep_meds(Ax, w), mode))
        return cache[key]
    for label, a, b in pairs:
        sa, ra = side("A", matA, a)
        sb, rb = side("B", matB, b)
        lo, hi = interval(ra - rb, method)
        rows.append({"label": label, "arm_a": a, "arm_b": b, "n_items": int(len(idx)), "n_cat": int(C),
                     "score_a": sa, "score_b": sb, "diff_a_minus_b": sa - sb, "lo": lo, "hi": hi,
                     "excludes_0": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(rows)


# -------------------------------------------------------------------------------------------- cells
def parse_cell(d):
    views = d["views"]
    keys = [k for k, v in views.items() if v.get("shape_input", {}).get("valid")]

    def det(a):
        return abs(float(np.linalg.det(np.array(a, float))))

    out = {"celltag": d["celltag"], "scene": d["scene"], "sensor": d["sensor"], "rung": d["rung"], "masks": d["masks"],
           "n_valid_field": int(d["n_valid"]), "n_invalid_field": int(d["n_invalid"]), "n_usable_field": int(d["n_usable"]),
           "n_views_in_file": len(views), "keys": keys, "fits": {}}
    e0 = [views[k]["E0"] for k in keys]
    out["E0"] = {"det": np.array([det(r["A"]) for r in e0]),
                 "v_ext": np.array([r["info"]["v_ext_ml"] for r in e0], float)}
    for fit in FITS:
        rr = [views[k][fit] for k in keys]
        out["fits"][fit] = {
            "comps": {c: np.array([r["comps"][c] for r in rr], float) for c in COMPS},
            "s_sil": np.array([r["s_sil"] for r in rr], float),
            "det": np.array([det(r["A"]) for r in rr]),
            "v_shape": np.array([r["lib"]["v_shape_ml"] for r in rr], float),
            "dnh": np.array([bool(r["dnh"]) for r in rr]),
            "res_med": np.array([r["res_med_mm"] for r in rr], float),
            "objective": np.array([r["objective"] for r in rr], float),
            "resid_info": np.array([r.get("info", {}).get("resid_mm", np.nan) for r in rr], float)}
    return out


def load_cells(cells_dir, manifest_path):
    man = pd.read_csv(manifest_path)
    recs, bad = {}, []
    for r in man.itertuples():
        p = os.path.join(cells_dir, r.celltag, "%s.json" % r.scene)
        raw = open(p, "rb").read()
        if len(raw) != r.bytes or sha256_bytes(raw) != r.sha256:
            bad.append("%s/%s" % (r.celltag, r.scene))
        recs[(r.celltag, r.scene)] = parse_cell(json.loads(raw))
    return recs, bad


def aggregate(vals, ssil, which, half="floor", res=None):
    k = len(vals)
    if which == "MED":
        return float(np.median(vals))
    order = np.argsort(-ssil, kind="stable")
    if which == "SIL":
        h = k // 2 if half == "floor" else (k + 1) // 2
        return float(np.median(vals[order[:max(h, 1)]]))
    if which == "BESTSIL":
        return float(vals[order[0]])
    if which == "BESTRES":
        # nan-aware: a view without a fit residual (E0i's, or a view replaced by E0i's) is never the best one,
        # unless every residual is missing (then the first view)
        return float(vals[0 if np.isnan(res).all() else int(np.nanargmin(res))])
    raise ValueError(which)


def ratio_of(rec, fit, kind="detE0"):
    f = rec["fits"][fit]
    if kind == "detE0":
        return f["det"] / rec["E0"]["det"]
    if kind == "detE0i":
        return f["det"] / rec["fits"]["E0i"]["det"]
    if kind == "volE0":
        return f["v_shape"] / rec["E0"]["v_ext"]
    if kind == "volE0i":
        return f["v_shape"] / rec["fits"]["E0i"]["v_shape"]
    raise ValueError(kind)


def guarded_value(rec, fit, comp, which, half, variant="P1", ratio_kind="detE0", thr=3.0):
    f, e = rec["fits"][fit], rec["fits"]["E0i"]
    rep = ratio_of(rec, fit, ratio_kind) > thr
    vals = np.where(rep, e["comps"][comp], f["comps"][comp])
    ss = np.where(rep, e["s_sil"], f["s_sil"]) if variant == "P1" else f["s_sil"]
    rs = np.where(rep, e["res_med"], f["res_med"]) if variant == "P1" else f["res_med"]
    return aggregate(vals, ss, which, half, res=rs), int(rep.sum())


def guard_check(recs, lookup, half_options=("floor", "ceil")):
    """Recompute the UNGUARDED aggregates from the cell files and compare with the rows of fit_rows_run2.csv."""
    stats = {}

    def add(key, a, b):
        s = stats.setdefault(key, {"n": 0, "n_bad_1e9": 0, "max_rel": 0.0})
        rel = abs(a - b) / max(abs(b), 1e-12)
        s["n"] += 1
        s["max_rel"] = max(s["max_rel"], rel)
        if not rel <= 1e-9:
            s["n_bad_1e9"] += 1
    for (ct, sc), rec in recs.items():
        for fit in FITS:
            f = rec["fits"][fit]
            for comp in COMPS:
                vals = f["comps"][comp]
                add("MED", aggregate(vals, f["s_sil"], "MED"), lookup[(ct, sc, "%s|%s|MED" % (fit, comp))])
                for h in half_options:
                    add("SIL_" + h, aggregate(vals, f["s_sil"], "SIL", h), lookup[(ct, sc, "%s|%s|SIL" % (fit, comp))])
                add("BESTSIL", aggregate(vals, f["s_sil"], "BESTSIL"), lookup[(ct, sc, "%s|%s|BESTSIL" % (fit, comp))])
                tgt = lookup[(ct, sc, "%s|%s|BESTRES" % (fit, comp))]
                for rn in ("res_med", "objective", "resid_info"):
                    if np.isnan(f[rn]).all():
                        continue
                    add("BESTRES_%s_%s" % (fit if rn == "resid_info" else "R", rn), aggregate(vals, f["s_sil"], "BESTRES", res=f[rn]), tgt)
    return stats


def guard_rows(recs, half, variants):
    """Guarded values per cell, fit, composition, aggregate (MED, SIL) for every variant."""
    out = []
    for (ct, sc), rec in recs.items():
        for fit in ("R7", "R8"):
            for comp in COMPS:
                f = rec["fits"][fit]
                for which in ("MED", "SIL", "BESTSIL", "BESTRES"):
                    unguarded = aggregate(f["comps"][comp], f["s_sil"], which, half, res=f["res_med"])
                    row = {"celltag": ct, "scene": sc, "sensor": rec["sensor"], "rung": rec["rung"], "masks": rec["masks"],
                           "fit": fit, "comp": comp, "agg": which, "n_valid": len(rec["keys"]), "unguarded": unguarded}
                    for vname, (variant, rk) in variants.items():
                        val, nrep = guarded_value(rec, fit, comp, which, half, variant, rk)
                        row["guarded" + vname] = val
                        row["n_replaced" + vname] = nrep
                    out.append(row)
    return pd.DataFrame(out)


def add_guard_arms(mat, grows, vname, cands_blend=0.75):
    """Adds arms '<fit>|<comp>|<agg>|guarded<vname>' (and the blended version) to mat from the guard rows of its
    masks and rung."""
    g = grows[(grows["masks"] == mat["masks"]) & (grows["rung"] == mat["rung"])]
    pos = {s: i for i, s in enumerate(mat["scenes"])}
    for (fit, comp, which), gg in g.groupby(["fit", "comp", "agg"]):
        a = np.full((mat["n"], 2), np.nan)
        for j, s in enumerate(SENS):
            q = gg[gg["sensor"] == s]
            a[[pos[x] for x in q["scene"]], j] = q["guarded" + vname].to_numpy(float)
        nm = "%s|%s|%s|guarded%s" % (fit, comp, which, vname)
        mat["vols"][nm] = a
        mat["kinds"][nm] = "guarded"
        mat["vols"][nm + "|w0.75"] = log_blend(mat["vols"]["plane|stock"], a, cands_blend)
        mat["kinds"][nm + "|w0.75"] = "guarded"
        base = "%s|%s|%s" % (fit, comp, which)
        if base + "|w0.75" not in mat["vols"]:
            mat["vols"][base + "|w0.75"] = log_blend(mat["vols"]["plane|stock"], mat["vols"][base], cands_blend)
            mat["kinds"][base + "|w0.75"] = "blend_of_row"


# ------------------------------------------------------------------------------------------- run
def table_families(comb, cands, B):
    fams = {}
    for masks, rung in (("gt", "B"), ("gt", "NP"), ("sam", "B")):
        m = add_candidates(matrices(comb, masks, rung), cands)
        fams[(masks, rung)] = m
    return fams


def run(out_dir, cells_dir, B):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    comb, d2, d1nt, cands, info = load_inputs()
    checks = {"inputs": info}
    fams = table_families(comb, cands, B)
    gt, sam = fams[("gt", "B")], fams[("sam", "B")]
    meta = cands["candidates"]
    checks["n_items"] = gt["n"]
    checks["n_categories"] = len(set(gt["cat"].tolist()))
    checks["candidates_in_plan_order"] = [c["plan_order"] for c in meta] == list(range(len(meta)))
    checks["all_distances_zero"] = all(c["distance"] == 0.0 for c in meta)
    checks["n_candidates"] = len(meta)
    checks["nan_in_arm_volumes"] = int(sum(int(np.isnan(v).sum()) for v in gt["vols"].values()))
    # the owner's blend and plane closing against my own formula
    rel_c1 = np.abs(log_blend(gt["vols"]["plane|stock"], gt["vols"]["carve|stock"], 0.75) - gt["vols"]["blend|w0.75"]) / gt["vols"]["blend|w0.75"]
    checks["c1_rows_vs_my_logblend_plane_carve"] = {"max_rel": float(rel_c1.max()), "n_over_1e9": int((rel_c1 > 1e-9).sum())}
    pv = comb[(comb["arm"] == "plane|stock")].set_index(["celltag", "scene"])["volume_ml"]
    pc = comb.drop_duplicates(["celltag", "scene"]).set_index(["celltag", "scene"])["v_plane"]
    checks["plane_arm_equals_v_plane_column"] = float(np.abs(pv - pc.loc[pv.index]).max())
    # engine self-check on the bootstrap median
    rng = np.random.default_rng(7)
    x = rng.random(46) * 20
    w = rng.integers(0, 4, size=(300, 46))
    w[w.sum(1) == 0, 0] = 1
    ref = np.array([np.median(np.repeat(x, w[b])) for b in range(300)])
    checks["wmedian_vs_np_median_max_abs"] = float(np.abs(wmedian(x, w) - ref).max())
    # --- the verdict
    verdict = verdict_run(gt, sam, cands, B=B)
    checks["naive"] = naive_checks(gt, sam, cands, verdict, B, d2_only=d2)
    jdump(verdict, os.path.join(out_dir, "own_verdict.json"))
    jdump({"folds": verdict["loco"]["folds"], "final": verdict["loco"]["final"]}, os.path.join(out_dir, "own_loco_gt_B.json"))
    # --- tables
    tabs = {}
    for (masks, rung), m in fams.items():
        for pop, mask in (("all46", np.ones(m["n"], bool)), ("ge20", m["truth"] >= 20.0)):
            nm = "own_table_%s_%s_%s.csv" % (masks, rung, pop)
            arms = list(m["vols"].keys())
            tabs[nm] = make_table(m, mask, arms, B=B)
            tabs[nm].to_csv(os.path.join(out_dir, nm), index=False, float_format="%.12g")
        print("tables", masks, rung, "%.0fs" % (time.time() - t0), flush=True)
    # --- group tables
    is_a = np.isin(gt["cat"], INFL)
    checks["group_A_items"] = int(is_a.sum())
    checks["group_A_categories_found"] = sorted(set(gt["cat"][is_a].tolist()))
    for (masks, rung), m in fams.items():
        ia = np.isin(m["cat"], INFL)
        for gname, gm in (("inflating5", ia), ("other16", ~ia)):
            for pop, pm in (("all", np.ones(m["n"], bool)), ("ge20", m["truth"] >= 20.0)):
                nm = "own_group_%s_%s_%s_%s.csv" % (gname, masks, rung, pop)
                make_table(m, gm & pm, list(m["vols"].keys()), B=B).to_csv(os.path.join(out_dir, nm), index=False, float_format="%.12g")
    print("group tables %.0fs" % (time.time() - t0), flush=True)
    # --- the guard
    recs, bad = load_cells(cells_dir, os.path.join(S2, "run2_cells_manifest.csv"))
    lookup = dict(zip(zip(comb["celltag"], comb["scene"], comb["arm"]), comb["volume_ml"]))
    checks["cells"] = {"n_cells": len(recs), "n_bad_hash_or_bytes": len(bad), "bad": bad[:5]}
    gstats = guard_check(recs, lookup)
    checks["guard_check_unguarded_vs_rows"] = gstats
    half = "floor" if gstats["SIL_floor"]["n_bad_1e9"] <= gstats["SIL_ceil"]["n_bad_1e9"] else "ceil"
    checks["half_rule_used"] = half
    # anchors quoted in A4.2 (truth-free counts)
    nv = sum(len(r["keys"]) for r in recs.values())
    anchors = {"n_valid_views_all_cells": nv}
    cat_of = dict(zip(comb["scene"], comb["category"]))
    for fit in ("R7", "R8"):
        for rk in ("detE0", "detE0i", "volE0", "volE0i"):
            n_over = 0
            n_in5 = 0
            for (ct, sc), r in recs.items():
                over = ratio_of(r, fit, rk) > 3.0
                n_over += int(over.sum())
                if cat_of[sc] in INFL:
                    n_in5 += int(over.sum())
            anchors["%s_over3_%s" % (fit, rk)] = {"n": n_over, "share_in_five_categories": n_in5 / n_over if n_over else None}
        allss = np.concatenate([r["fits"][fit]["s_sil"] for r in recs.values()])
        anchors["%s_median_s_sil" % fit] = float(np.median(allss))
        anchors["%s_dnh_share" % fit] = float(np.mean(np.concatenate([r["fits"][fit]["dnh"] for r in recs.values()])))
    checks["anchors_A42"] = anchors
    variants = {"": ("P1", "detE0"), "P2": ("P2", "detE0"), "DetE0i": ("P1", "detE0i"), "Vol": ("P1", "volE0")}
    grows = guard_rows(recs, half, variants)
    grows.to_csv(os.path.join(out_dir, "own_guard_rows.csv"), index=False, float_format="%.12g")
    vrows = []
    for (ct, sc), r in recs.items():
        for j, k in enumerate(r["keys"]):
            vrows.append({"celltag": ct, "scene": sc, "view": k, "ratio_R7": float(ratio_of(r, "R7")[j]),
                          "ratio_R8": float(ratio_of(r, "R8")[j]), "s_sil_R7": float(r["fits"]["R7"]["s_sil"][j]),
                          "s_sil_R8": float(r["fits"]["R8"]["s_sil"][j])})
    pd.DataFrame(vrows).to_csv(os.path.join(out_dir, "own_guard_views.csv"), index=False, float_format="%.12g")
    gtabs = []
    for (masks, rung), m in fams.items():
        for vname in variants:
            add_guard_arms(m, grows, vname)
    for (masks, rung), m in fams.items():
        for pop, pm in (("all46", np.ones(m["n"], bool)), ("ge20", m["truth"] >= 20.0)):
            for gname, gm in (("allitems", np.ones(m["n"], bool)), ("inflating5", np.isin(m["cat"], INFL)),
                              ("other16", ~np.isin(m["cat"], INFL))):
                mask = pm & gm
                if mask.sum() == 0:
                    continue
                gar = [a for a in m["vols"] if "|guarded" in a]
                ung = []
                pairs = []
                for a in gar:
                    base = a.split("|guarded")[0]
                    suffix = "|w0.75" if a.endswith("|w0.75") else ""
                    pairs.append(("guarded_minus_unguarded", a, base + suffix))
                tb = pair_table(m, m, mask, pairs, B=B)
                tb.insert(0, "masks", masks)
                tb.insert(1, "rung", rung)
                tb.insert(2, "population", pop)
                tb.insert(3, "group", gname)
                gtabs.append(tb)
        print("guard tables", masks, rung, "%.0fs" % (time.time() - t0), flush=True)
    pd.concat(gtabs).to_csv(os.path.join(out_dir, "own_guard_tables.csv"), index=False, float_format="%.12g")
    # score tables of the guarded arms (all items, gt B) with the paired difference to C1 and C2
    mgb = fams[("gt", "B")]
    make_table(mgb, np.ones(mgb["n"], bool), [a for a in mgb["vols"] if "|guarded" in a or a in ("blend|w0.75", "plane|stock")], B=B).to_csv(
        os.path.join(out_dir, "own_guard_scores_gt_B_all46.csv"), index=False, float_format="%.12g")
    # --- E0i on the two shape inputs
    erows = []
    for masks, rung in (("gt", "B"), ("gt", "NP"), ("sam", "B")):
        m2 = add_candidates(matrices(comb, masks, rung), cands)
        m1 = matrices(d1nt, masks, rung)
        for m in (m1,):
            m["vols"]["E0i|V_close|MED|w0.75"] = log_blend(m["vols"]["plane|stock"], m["vols"]["E0i|V_close|MED"], 0.75)
        arms = ["E0i|%s|%s" % (c, a) for c in COMPS for a in ("MED", "SIL", "BESTSIL", "BESTRES")] + ["E0i|V_close|MED|w0.75"]
        for pop, pm in (("all46", np.ones(m2["n"], bool)), ("ge20", m2["truth"] >= 20.0)):
            pairs = [("E0i_run2_minus_run1", a, a) for a in arms]
            tb = pair_table(m2, m1, pm, pairs, B=B)
            tb.insert(0, "masks", masks)
            tb.insert(1, "rung", rung)
            tb.insert(2, "population", pop)
            erows.append(tb)
        # truth-free per item ratio of E0i volumes
        r = m2["vols"]["E0i|V_close|MED"] / m1["vols"]["E0i|V_close|MED"]
        checks.setdefault("e0i_ratio_run2_over_run1_V_close_MED_median", {})["%s_%s" % (masks, rung)] = [float(x) for x in np.median(r, axis=0)]
    pd.concat(erows).to_csv(os.path.join(out_dir, "own_e0i_runs.csv"), index=False, float_format="%.12g")
    # --- the judgement lines (my rules, own_readings.md R15)
    jl = judgement(tabs, verdict, mgb, fams, gtabs, B)
    jdump(jl, os.path.join(out_dir, "own_judgement.json"))
    checks["seconds"] = round(time.time() - t0, 1)
    jdump(checks, os.path.join(out_dir, "own_checks.json"))
    print("done %.0fs" % (time.time() - t0), flush=True)


def naive_checks(gt, sam, cands, verdict, B, d2_only=None):
    """Cross-checks of the engine by plain loops (no vectorised medians): the clustered bootstrap difference, the
    leave-one-category-out picks, and the effect of the TRUEfit rows (none: arms are selected by name)."""
    import statistics
    out = {}
    names = [c["name"] for c in cands["candidates"]]
    meta = cands["candidates"]
    t, cat, n = gt["truth"], gt["cat"], gt["n"]
    # (1) bootstrap difference by explicit expansion of the drawn categories
    pred = np.empty((n, 2))
    fold_winner = {f["held_out"]: f["winner"] for f in verdict["loco"]["folds"]}
    for i in range(n):
        pred[i] = gt["vols"][fold_winner[cat[i]]][i]
    pa, ca = ape(pred, t), ape(gt["vols"]["blend|w0.75"], t)
    u = sorted(set(cat.tolist()))
    members = [np.flatnonzero(cat == k) for k in u]
    idx = np.random.default_rng(SEED).integers(0, len(u), size=(B, len(u)))
    nd = np.empty(B)
    for b in range(B):
        sel = np.concatenate([members[j] for j in idx[b]])
        nd[b] = np.median(pa[sel], axis=0).max() - np.median(ca[sel], axis=0).max()
    lo, hi = np.percentile(nd, [2.5, 97.5])
    out["naive_bootstrap_interval"] = [float(lo), float(hi)]
    out["naive_vs_engine_interval_max_abs"] = float(max(abs(lo - verdict["diff_to_c1_lo"]), abs(hi - verdict["diff_to_c1_hi"])))
    # (2) pick rule by plain loops with statistics.median
    def score_on(nm, items):
        v = gt["vols"][nm]
        return max(statistics.median([100 * abs(v[i][j] - t[i]) / t[i] for i in items]) for j in (0, 1))
    bad = []
    for c in u:
        train = [i for i in range(n) if cat[i] != c]
        sc = [score_on(nm, train) for nm in names]
        best = min(sc)
        within = sorted([k for k in range(len(names)) if sc[k] - best <= TOL],
                        key=lambda k: (meta[k]["changes"], meta[k]["distance"], meta[k]["plan_order"]))
        if names[within[0]] != fold_winner[c]:
            bad.append(c)
    sc = [score_on(nm, list(range(n))) for nm in names]
    best = min(sc)
    within = sorted([k for k in range(len(names)) if sc[k] - best <= TOL],
                    key=lambda k: (meta[k]["changes"], meta[k]["distance"], meta[k]["plan_order"]))
    out["naive_loco_folds_disagreeing"] = bad
    out["naive_final_pick"] = names[within[0]]
    out["naive_final_pick_equals_engine"] = names[within[0]] == verdict["pick"]
    # (3) the TRUEfit lines cannot change a candidate's row, the pick or the verdict: re-run on run 2's rows alone
    if d2_only is not None:
        g2 = add_candidates(matrices(d2_only, "gt", "B"), cands)
        s2 = add_candidates(matrices(d2_only, "sam", "B"), cands)
        v2 = verdict_run(g2, s2, cands, B=B)
        keys = ("pick", "procedure_loco_score", "c1_score", "diff_to_c1", "diff_to_c1_lo", "diff_to_c1_hi", "label")
        out["run2_rows_alone_same_verdict"] = all(v2[k] == verdict[k] for k in keys)
        out["candidate_volumes_identical_without_truefit_rows"] = all(
            np.array_equal(g2["vols"][nm], gt["vols"][nm]) for nm in names)
    return out


def judgement(tabs, verdict, mgb, fams, gtabs, B):
    T = tabs["own_table_gt_B_all46.csv"].set_index("arm")
    out = {}
    out["1_verdict_null_or_worse"] = {"label": verdict["label"], "holds": verdict["label"] in ("NULL", "WORSE")}
    mesh = ["R7|V_mesh|MED", "R7|V_mesh|SIL", "R8|V_mesh|MED", "R8|V_mesh|SIL"]
    out["2_pure_vmesh_score_above_15"] = {"scores": {a: float(T.loc[a, "score"]) for a in mesh},
                                          "holds": bool(all(T.loc[a, "score"] > 15.0 for a in mesh))}
    cl = ["E0i|V_close|MED", "R7|V_close|MED", "R8|V_close|MED"]
    c1 = float(T.loc["blend|w0.75", "score"])
    out["3_vclose_within_1p5_of_C1"] = {"c1_score": c1, "diffs": {a: float(T.loc[a, "score"] - c1) for a in cl},
                                        "holds": bool(all(abs(T.loc[a, "score"] - c1) <= 1.5 for a in cl))}
    c2 = float(T.loc["plane|stock", "score"])
    bl = [a for a in T.index if a.endswith("|w0.75") and T.loc[a, "kind"] == "candidate"]
    out["4_blended_within_1_of_plane"] = {"c2_score": c2, "diffs": {a: float(T.loc[a, "score"] - c2) for a in bl},
                                          "holds": bool(all(abs(T.loc[a, "score"] - c2) <= 1.0 for a in bl)), "n": len(bl)}
    g = pd.concat(gtabs)
    g = g[(g["masks"] == "gt") & (g["rung"] == "B") & (g["population"] == "all46") & (g["group"] == "allitems")]
    g = g.set_index("arm_a")
    # the guarded minus unguarded difference is in g['diff_a_minus_b'] (negative = the guard improves)
    gm = ["R7|V_mesh|MED|guarded", "R7|V_mesh|SIL|guarded", "R8|V_mesh|MED|guarded", "R8|V_mesh|SIL|guarded"]
    out["5a_guard_improves_vmesh_by_more_than_2"] = {"improvement_points": {a: float(-g.loc[a, "diff_a_minus_b"]) for a in gm},
                                                     "holds": bool(all(-g.loc[a, "diff_a_minus_b"] > 2.0 for a in gm))}
    gc = ["R7|V_close|MED|guarded", "R8|V_close|MED|guarded"]
    gc2 = ["R7|V_close|SIL|guarded", "R8|V_close|SIL|guarded"]
    out["5b_guard_leaves_vclose_within_0p5"] = {"change_points_MED": {a: float(g.loc[a, "diff_a_minus_b"]) for a in gc},
                                                "change_points_SIL": {a: float(g.loc[a, "diff_a_minus_b"]) for a in gc2},
                                                "holds": bool(all(abs(g.loc[a, "diff_a_minus_b"]) <= 0.5 for a in gc)),
                                                "holds_incl_SIL": bool(all(abs(g.loc[a, "diff_a_minus_b"]) <= 0.5 for a in gc + gc2))}
    GA = make_table(fams[("gt", "B")], np.isin(fams[("gt", "B")]["cat"], INFL), list(fams[("gt", "B")]["vols"].keys()), B=B).set_index("arm")
    return_pure = [a for a in GA.index if GA.loc[a, "kind"] == "candidate" and not a.endswith("|w0.75")]
    p2 = float(GA.loc["plane|stock", "score"])
    out["6_five_categories_pure_worse_than_plane"] = {
        "plane_score_group": p2, "n_items_group": int(GA["n_items"].iloc[0]),
        "diffs_candidates": {a: float(GA.loc[a, "score"] - p2) for a in return_pure},
        "holds": bool(all(GA.loc[a, "score"] > p2 for a in return_pure))}
    allpure = [a for a in GA.index if len(a.split("|")) == 3 and a.split("|")[0] in FITS and a.split("|")[2] in ("MED", "SIL")
               and a.split("|")[1] != "V_close_unclipped"]
    out["6b_all_pure_arms_MED_SIL"] = {"n_arms": len(allpure),
                                       "n_not_worse_than_plane": [a for a in allpure if not GA.loc[a, "score"] > p2],
                                       "holds": bool(all(GA.loc[a, "score"] > p2 for a in allpure))}
    return out


# ------------------------------------------------------------------------- the extended (second, labelled) run
CONTEXTS = (("gt", "B"), ("gt", "NP"), ("sam", "B"))


def recompute_c1(mat):
    """Reading correction of the second run: C1 = the log-blend of plane closing and the forced carve formed from the
    two volumes (to full precision), not the rounded `blend|w0.75` row (ten significant digits)."""
    mat["vols"]["blend|w0.75"] = log_blend(mat["vols"]["plane|stock"], mat["vols"]["carve|stock"], 0.75)


def set_pop_masks(mat):
    out = {}
    for sname in ("all46", "without6"):
        sm = np.ones(mat["n"], bool) if sname == "all46" else ~mat["flagged"]
        for pop in ("all", "ge20"):
            out[(sname, pop)] = sm & ((mat["truth"] >= 20.0) if pop == "ge20" else True)
    return out


def proc_row(mat, mask, cands, B, **kw):
    r = verdict_run(mat, None, cands, B=B, restrict=mask, **kw)
    sp = r["signed_median_pooled"]
    return {"n_scenes": r["options"]["n_items"], "n_categories": r["options"]["n_clusters"],
            "score": r["procedure_loco_score"], "score_lo": r["procedure_score_interval"][0],
            "score_hi": r["procedure_score_interval"][1], "ref_score": r["c1_score"], "diff_c1": r["diff_to_c1"],
            "diff_c1_lo": r["diff_to_c1_lo"], "diff_c1_hi": r["diff_to_c1_hi"], "signed_ip": sp[0], "signed_v3b": sp[1],
            "insample_choice": r["pick"], "folds": len(r["loco"]["folds"]),
            "median_ip": r["procedure_median_ape"][0], "median_v3b": r["procedure_median_ape"][1]}


def contexts_outputs(comb, cands, B, out_dir, prefix, c1_mode, grows=None, groups=True, d1nt=None):
    """Tables, procedures and (for the primary context) the verdict of the three row families for the sets all46 and
    without6 and the populations all and ge20; the group tables and group procedures; written as <prefix>_*."""
    t0 = time.time()
    fams = {}
    for masks, rung in CONTEXTS:
        m = add_candidates(matrices(comb, masks, rung), cands)
        if c1_mode == "recomputed":
            recompute_c1(m)
            for wq in (0.25, 0.5):          # the two other blends of plane closing and the forced carve (baselines of the committed tables)
                m["vols"]["blend|w%g" % wq] = log_blend(m["vols"]["plane|stock"], m["vols"]["carve|stock"], wq)
                m["kinds"]["blend|w%g" % wq] = "baseline"
        if grows is not None:
            add_guard_arms(m, grows, "")
        fams[(masks, rung)] = m
    verdict = verdict_run(fams[("gt", "B")], fams[("sam", "B")], cands, B=B)
    jdump(verdict, os.path.join(out_dir, "%s_verdict.json" % prefix))
    jdump({"folds": verdict["loco"]["folds"], "final": verdict["loco"]["final"]}, os.path.join(out_dir, "%s_loco_gt_B.json" % prefix))
    procs, gprocs, gtabs = [], [], []
    for (masks, rung), m in fams.items():
        arms = list(m["vols"].keys())
        sp = set_pop_masks(m)
        for (sname, pop), mask in sp.items():
            tb = make_table(m, mask, arms, B=B)
            tb.to_csv(os.path.join(out_dir, "%s_table_%s_%s_%s_%s.csv" % (prefix, masks, rung, sname, pop)), index=False, float_format="%.17g")
            r = proc_row(m, mask, cands, B)
            procs.append({"masks": masks, "rung": rung, "set": sname, "pop": pop, **r})
        if groups:
            ia = np.isin(m["cat"], INFL)
            for gname, gm in (("inflating5", ia), ("others", ~ia)):
                for sname, pop in (("all_in_group", "all"), ("all_in_group", "ge20"), ("without6_in_group", "all"), ("without6_in_group", "ge20")):
                    mask = gm & (~m["flagged"] if sname.startswith("without6") else True) & ((m["truth"] >= 20.0) if pop == "ge20" else True)
                    tb = make_table(m, mask, arms, B=B)
                    tb.insert(0, "group", gname)
                    tb.insert(1, "masks", masks)
                    tb.insert(2, "rung", rung)
                    tb.insert(3, "set", sname)
                    tb.insert(4, "pop", pop)
                    gtabs.append(tb)
                    r = proc_row(m, mask, cands, B)
                    gprocs.append({"group": gname, "masks": masks, "rung": rung, "set": sname, "pop": pop, **r})
        print(prefix, "context", masks, rung, "%.0fs" % (time.time() - t0), flush=True)
    pd.DataFrame(procs).to_csv(os.path.join(out_dir, "%s_procedures.csv" % prefix), index=False, float_format="%.17g")
    if groups:
        pd.DataFrame(gprocs).to_csv(os.path.join(out_dir, "%s_group_procedures.csv" % prefix), index=False, float_format="%.17g")
        pd.concat(gtabs).to_csv(os.path.join(out_dir, "%s_group_tables.csv" % prefix), index=False, float_format="%.17g")
    return fams, verdict


def run_extended(out_dir, cells_dir, B, prefix="own2", c1_mode="recomputed"):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    comb, d2, d1nt, cands, info = load_inputs()
    d1whole = pd.read_csv(os.path.join(S2, "fit_rows_run1.csv"), low_memory=False)
    checks = {"inputs": info, "c1_mode": c1_mode, "prefix": prefix}
    # guard rows from the cell files (MED, SIL, BESTSIL; variants P1 detE0 primary, P2, detE0i, vol)
    recs, bad = load_cells(cells_dir, os.path.join(S2, "run2_cells_manifest.csv"))
    checks["cells_bad_hash_or_bytes"] = len(bad)
    lookup = dict(zip(zip(comb["celltag"], comb["scene"], comb["arm"]), comb["volume_ml"]))
    gstats = guard_check(recs, lookup)
    half = "floor" if gstats["SIL_floor"]["n_bad_1e9"] <= gstats["SIL_ceil"]["n_bad_1e9"] else "ceil"
    checks["half_rule_used"] = half
    variants = {"": ("P1", "detE0"), "P2": ("P2", "detE0"), "DetE0i": ("P1", "detE0i"), "Vol": ("P1", "volE0")}
    grows = guard_rows(recs, half, variants)
    grows.to_csv(os.path.join(out_dir, "%s_guard_rows.csv" % prefix), index=False, float_format="%.17g")
    fams, verdict = contexts_outputs(comb, cands, B, out_dir, prefix, c1_mode, grows=grows, groups=True)
    # variants of the guard on the primary context
    mg = fams[("gt", "B")]
    for vname in ("P2", "DetE0i", "Vol"):
        add_guard_arms(mg, grows, vname)
    gv = [a for a in mg["vols"] if "|guarded" in a and ("|guardedP2" in a or "|guardedDetE0i" in a or "|guardedVol" in a)]
    make_table(mg, np.ones(mg["n"], bool), gv + ["blend|w0.75", "plane|stock"], B=B).to_csv(
        os.path.join(out_dir, "%s_guard_variants_gt_B_all46_all.csv" % prefix), index=False, float_format="%.17g")
    # E0i on the two shape inputs: per context, set, population; run 1 = fit_rows_run1.csv without the TRUEfit lines
    arms = ["E0i|%s|%s" % (c, a) for c in COMPS for a in ("MED", "SIL", "BESTSIL", "BESTRES")]
    erows = []
    percell = []
    for masks, rung in CONTEXTS:
        m2 = fams[(masks, rung)]
        m1 = matrices(d1nt, masks, rung)
        if c1_mode == "recomputed":
            recompute_c1(m1)
        for (sname, pop), mask in set_pop_masks(m2).items():
            t2 = make_table(m2, mask, arms, B=B).set_index("arm")
            t1 = make_table(m1, mask, arms, B=B).set_index("arm")
            pt = pair_table(m2, m1, mask, [("E0i_run2_minus_run1", a, a) for a in arms], B=B).set_index("arm_a")
            for a in arms:
                r = {"masks": masks, "rung": rung, "set": sname, "pop": pop, "arm": a, "n_rows": 2 * int(mask.sum())}
                for k in ("med_ip", "med_ip_lo", "med_ip_hi", "signed_ip", "p90_ip", "med_v3b", "med_v3b_lo", "med_v3b_hi",
                          "signed_v3b", "p90_v3b", "score", "score_lo", "score_hi"):
                    r["run2_" + k] = t2.loc[a, k]
                    r["run1_" + k] = t1.loc[a, k]
                r["d_run2_minus_run1"], r["d_lo"], r["d_hi"] = pt.loc[a, "diff_a_minus_b"], pt.loc[a, "lo"], pt.loc[a, "hi"]
                erows.append(r)
        # per cell (item x sensor) volumes of E0i|V_close|MED in the two runs
        a = "E0i|V_close|MED"
        for j, sname in enumerate(SENS):
            for i, sc in enumerate(m2["scenes"]):
                v2, v1, tv = m2["vols"][a][i, j], m1["vols"][a][i, j], m2["truth"][i]
                percell.append({"celltag": "EASY_T0_%s_%s_%s_stock" % (sname, rung, masks), "scene": sc,
                                "volume_ml_run2": v2, "ape_run2": 100 * abs(v2 - tv) / tv, "signed_run2": 100 * (v2 - tv) / tv,
                                "volume_ml_run1": v1, "ape_run1": 100 * abs(v1 - tv) / tv, "signed_run1": 100 * (v1 - tv) / tv,
                                "ape_run2_minus_run1": 100 * abs(v2 - tv) / tv - 100 * abs(v1 - tv) / tv, "ratio_run2_over_run1": v2 / v1})
    pd.DataFrame(erows).to_csv(os.path.join(out_dir, "%s_e0i_two_inputs.csv" % prefix), index=False, float_format="%.17g")
    pd.DataFrame(percell).to_csv(os.path.join(out_dir, "%s_e0i_per_cell.csv" % prefix), index=False, float_format="%.17g")
    # judgement lines (R15) from the all46/all tables of this run
    tabs = {"own_table_gt_B_all46.csv": pd.read_csv(os.path.join(out_dir, "%s_table_gt_B_all46_all.csv" % prefix))}
    gt_ = fams[("gt", "B")]
    gtab = []
    for (masks, rung), m in fams.items():
        for pop, pm in (("all46", np.ones(m["n"], bool)),):
            for gname, gm in (("allitems", np.ones(m["n"], bool)),):
                pairs = []
                for a in [x for x in m["vols"] if "|guarded" in x]:
                    base = a.split("|guarded")[0]
                    suffix = "|w0.75" if a.endswith("|w0.75") else ""
                    pairs.append(("guarded_minus_unguarded", a, base + suffix))
                for pr in pairs:
                    for key in (pr[1], pr[2]):
                        if key not in m["vols"]:
                            m["vols"][key] = log_blend(m["vols"]["plane|stock"], m["vols"][key.replace("|w0.75", "")], 0.75)
                tb = pair_table(m, m, pm & gm, pairs, B=B)
                tb.insert(0, "masks", masks)
                tb.insert(1, "rung", rung)
                tb.insert(2, "population", pop)
                tb.insert(3, "group", gname)
                gtab.append(tb)
    tb_all = pd.concat(gtab)
    tb_all.to_csv(os.path.join(out_dir, "%s_guard_pairs.csv" % prefix), index=False, float_format="%.17g")
    jl = judgement(tabs, verdict, gt_, fams, gtab, B)
    jdump(jl, os.path.join(out_dir, "%s_judgement.json" % prefix))
    checks["seconds_run2"] = round(time.time() - t0, 1)
    # run 1 whole (first run, double-wall input): tables, procedures, verdict
    contexts_outputs(d1whole, cands, B, out_dir, prefix + "_run1", c1_mode, grows=None, groups=False)
    checks["seconds"] = round(time.time() - t0, 1)
    jdump(checks, os.path.join(out_dir, "%s_checks.json" % prefix))
    print("done %.0fs" % (time.time() - t0), flush=True)


def guard_fix(out_dir, cells_dir, B, prefix="own3"):
    """Third, labelled run (corrected implementation of my own reading P1): a replaced view takes E0i's value, E0i's S_sil
    AND E0i's residual (missing, so the view is never the best-residual view), as R12 of own_readings.md says ('the whole
    view is replaced'); the second run (own2) replaced the S_sil but kept the fit's residual for the BESTRES aggregate.
    Writes the guarded BESTRES rows and the tables of the guarded BESTRES arms for every context."""
    os.makedirs(out_dir, exist_ok=True)
    comb, d2, d1nt, cands, info = load_inputs()
    recs, bad = load_cells(cells_dir, os.path.join(S2, "run2_cells_manifest.csv"))
    lookup = dict(zip(zip(comb["celltag"], comb["scene"], comb["arm"]), comb["volume_ml"]))
    gstats = guard_check(recs, lookup)
    half = "floor" if gstats["SIL_floor"]["n_bad_1e9"] <= gstats["SIL_ceil"]["n_bad_1e9"] else "ceil"
    grows = guard_rows(recs, half, {"": ("P1", "detE0"), "P2": ("P2", "detE0")})
    grows.to_csv(os.path.join(out_dir, "%s_guard_rows.csv" % prefix), index=False, float_format="%.17g")
    tabs = []
    for masks, rung in CONTEXTS:
        m = add_candidates(matrices(comb, masks, rung), cands)
        recompute_c1(m)
        add_guard_arms(m, grows, "")
        arms = [a for a in m["vols"] if "|BESTRES|guarded" in a]
        for (sname, pop), mask in set_pop_masks(m).items():
            tb = make_table(m, mask, arms, B=B)
            tb.insert(0, "masks", masks)
            tb.insert(1, "rung", rung)
            tb.insert(2, "set", sname)
            tb.insert(3, "pop", pop)
            tabs.append(tb)
    pd.concat(tabs).to_csv(os.path.join(out_dir, "%s_guard_bestres_tables.csv" % prefix), index=False, float_format="%.17g")
    jdump({"unguarded_vs_rows": gstats, "half_rule": half}, os.path.join(out_dir, "%s_checks.json" % prefix))
    print("guard-fix done")


def pruning_check(out_dir):
    """Re-derives the pruning decision of A2 item 4 (the candidate list is an input of the verdict): the TRUE x ORACLE score
    (GT masks, rung B, T0, all 46 items; worse sensor's median APE) of each composition against plane closing's score."""
    ceil = pd.read_csv(os.path.join(ROOT, "results", "s3dfit", "ceil", "item_rows.csv"), low_memory=False)
    vs = pd.read_csv(os.path.join(S2, "vsil_rows.csv"), low_memory=False)
    out = {"rule": "A2 item 4: a composition whose TRUE x ORACLE score is above plane closing's score on the same rows is not a candidate"}
    comb, d2, d1nt, cands, info = load_inputs()
    gt = matrices(comb, "gt", "B")
    plane = agg_score(ape(gt["vols"]["plane|stock"], gt["truth"]))
    out["plane_score"] = plane
    for comp, src in (("V_close", ceil), ("V_tight", ceil), ("V_mesh", ceil), ("V_sil", vs)):
        m = matrices(src, "gt", "B")
        arm = "TRUE|" + comp
        if arm not in m["vols"]:
            out[comp] = {"status": "arm not found"}
            continue
        sc = agg_score(ape(m["vols"][arm], m["truth"]))
        out[comp] = {"true_oracle_score": sc, "n_items": int(m["n"]), "pruned_by_the_rule": bool(sc > plane)}
    out["candidate_compositions_in_candidates_json"] = sorted({c["composition"] for c in cands["candidates"]})
    out["consistent_with_candidates_json"] = bool(
        set(out["candidate_compositions_in_candidates_json"]) == {c for c in ("V_close", "V_tight", "V_mesh", "V_sil") if not out[c].get("pruned_by_the_rule", True)} | {"V_close"} - ({"V_tight"} if out["V_tight"].get("pruned_by_the_rule") else set()))
    jdump(out, os.path.join(out_dir, "own_pruning_check.json"))
    print(json.dumps(out)[:800])


def selftest():
    """Small deliberate-defect self-tests of the engine (no input file needed)."""
    rng = np.random.default_rng(11)
    ok = []
    # 1 weighted median = np.median of the expanded sample
    for trial in range(50):
        n = int(rng.integers(3, 30))
        x = rng.random(n)
        w = rng.integers(0, 4, size=(40, n))
        w[w.sum(1) == 0, 0] = 1
        ref = np.array([np.median(np.repeat(x, w[b])) for b in range(40)])
        assert np.max(np.abs(wmedian(x, w) - ref)) == 0.0, "wmedian"
    ok.append("wmedian")
    # 2 pick rule on a toy: scores 5.0 (2 changes), 5.2 (1 change), 5.4 (1 change), 4.9 (2 changes)
    meta = [{"changes": 2, "distance": 0.0, "plan_order": 0}, {"changes": 1, "distance": 0.0, "plan_order": 1},
            {"changes": 1, "distance": 0.0, "plan_order": 2}, {"changes": 2, "distance": 0.0, "plan_order": 3}]
    k, within, thr = choose([5.0, 5.15, 5.4, 4.9], meta)
    assert k == 1 and list(within) == [True, True, False, True], (k, within)
    k, _, _ = choose([5.0, 5.15, 5.4, 4.9], meta, strict=True)
    assert k == 1
    k, _, _ = choose([5.0, 5.31, 5.4, 4.9], meta)  # 5.31 is outside 4.9 + 0.3
    assert k == 0, k
    k, _, _ = choose([5.0, 5.15, 5.4, 4.9], meta, tiebreak="best_only")
    assert k == 3
    k, _, _ = choose([5.0, 5.15, 5.1, 4.9], meta, tiebreak="changes_then_score")
    assert k == 2
    ok.append("choose")
    # 3 deliberate defect: a pick rule that ignores the constants would pick differently
    k_bad = int(np.argmin([5.0, 5.15, 5.4, 4.9]))
    assert k_bad == 3 and k_bad != 1
    ok.append("defect_detected")
    # 4 log blend
    a, b = np.array([100.0, 0.5]), np.array([200.0, 300.0])
    assert np.allclose(log_blend(a, b, 1.0), [100.0, 1.0]) and np.allclose(log_blend(a, b, 0.0), [200.0, 300.0])
    assert abs(log_blend(np.array([100.0]), np.array([400.0]), 0.5)[0] - 200.0) < 1e-9
    ok.append("log_blend")
    # 5 the bootstrap draws: shape, reproducibility, counts add to C
    d = draws(21, 100, SEED)
    assert d.shape == (100, 21) and np.array_equal(d, draws(21, 100, SEED))
    assert (counts_from_draws(d, 21).sum(1) == 21).all()
    ok.append("draws")
    # 6 a toy verdict: a candidate identical to C1 gives difference 0 and label NULL
    n = 12
    cat = np.array(["c%d" % (i % 4) for i in range(n)])
    truth = np.linspace(20, 120, n)
    base = truth[:, None] * (1 + 0.05 * rng.standard_normal((n, 2)))
    gt = {"n": n, "cat": cat, "truth": truth, "vols": {"blend|w0.75": base, "plane|stock": base * 1.01}, "kinds": {}, "scenes": list(range(n))}
    cands = {"candidates": [{"name": "X", "changes": 1, "distance": 0.0, "plan_order": 0},
                            {"name": "Y", "changes": 1, "distance": 0.0, "plan_order": 1}]}
    gt["vols"]["X"] = base.copy()
    gt["vols"]["Y"] = base * 1.5
    r = verdict_run(gt, None, cands, B=2000)
    assert r["pick"] == "X" and abs(r["diff_to_c1"]) < 1e-12 and r["label"] == "NULL", r["label"]
    gt["vols"]["X"] = base * 1.6
    gt["vols"]["Y"] = base * 1.7
    r = verdict_run(gt, None, cands, B=2000)
    assert r["label"] == "WORSE", r["label"]
    ok.append("toy_verdict")
    print("selftest ok:", ", ".join(ok))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", default=os.path.join(ROOT, "results", "s3dfit", "indep_score"))
    r.add_argument("--cells", default=CELLS_DEFAULT)
    r.add_argument("--B", type=int, default=B_DEFAULT)
    x = sub.add_parser("run-extended")
    x.add_argument("--out", default=os.path.join(ROOT, "results", "s3dfit", "indep_score"))
    x.add_argument("--cells", default=CELLS_DEFAULT)
    x.add_argument("--B", type=int, default=B_DEFAULT)
    x.add_argument("--prefix", default="own2")
    x.add_argument("--c1", default="recomputed", choices=("recomputed", "row"))
    g = sub.add_parser("guard-fix")
    g.add_argument("--out", default=os.path.join(ROOT, "results", "s3dfit", "indep_score"))
    g.add_argument("--cells", default=CELLS_DEFAULT)
    g.add_argument("--B", type=int, default=B_DEFAULT)
    sub.add_parser("pruning-check").add_argument("--out", default=os.path.join(ROOT, "results", "s3dfit", "indep_score"))
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        selftest()
    elif a.cmd == "pruning-check":
        pruning_check(a.out)
    elif a.cmd == "guard-fix":
        guard_fix(a.out, a.cells, a.B)
    elif a.cmd == "run-extended":
        run_extended(a.out, a.cells, a.B, a.prefix, a.c1)
    else:
        run(a.out, a.cells, a.B)


if __name__ == "__main__":
    main()
