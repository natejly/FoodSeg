"""s3deasy_test_score: the scorer of the second TEST event (SAM 3D arms), docs/S3D_EASY.md A3 item 3, A3.w, A4, A4.w.

    python -m eval.s3deasy_test_score event     --rows results/s3deasy/test_rows.csv --truth results/voldial/test/test_arm_volumes.csv --freeze results/s3deasy/frozen_s3d.json --out results/s3deasy/test_score
    python -m eval.s3deasy_test_score gate-dev   --rows results/s3deasy/item_rows.csv --tables results/s3deasy/score/tables.csv --freeze results/s3deasy/frozen_s3d.json --out results/s3deasy/checks
    python -m eval.s3deasy_test_score gate-first --truth results/voldial/test/test_arm_volumes.csv --arms results/voldial/test/arms.csv --comparisons results/voldial/test/comparisons.csv --freeze ... --out results/s3deasy/checks

`event` is THE scoring (once): it scores the arms T1, T2, T3 of the freeze next to C1 (the owner's blend), C2 (plane closing), R0 (the shipped gate) and the four component read-outs of A4, in the contexts mask source (gt, sam) x
population (all items; true volume of 20 mL and above), T0, rung B, and per group (I, II) as descriptive rows.  `gate-dev` and `gate-first` are the identity gates of the scorer: the same code on the DEV rows must give the committed DEV numbers
of the arms (`results/s3deasy/score/tables.csv`), on the first event's file alone the committed numbers of C1, C2, R0 and three of its comparisons (`results/voldial/test/arms.csv`, `comparisons.csv`), to 1e-9.

Nothing about statistics is written here a second time: the per-sensor statistics and the paired score differences are `eval.voldial_test.sensor_stats` / `paired_scores` over `eval.voldial_stats.Boot` (category clusters, B = 10 000, seed 20261206,
one set of draws per context shared by every arm, sensor and difference), the arms' volumes are columns of the first event's file (C1, C2, R0) and of the TEST rows, and the blend is `eval.voldial_r2a.log_blend`.  The definitions of T1, T2, T3, the
groups, B, seed and the statement are READ from the freeze file; the A4 read-outs are defined in A4 (weight 0.75, V_plane = C2) and here.

Contexts and the loss rule (A4.w 1 and its clarification): inside a context (mask source x population) an item takes part only if S_fuse, f, S_hid and S_mid are finite under both sensors in that context's rows; the others are counted and
left out of every arm of that context, so every difference is paired on the same items (the DEV scorer's convention: the contexts of the two mask sources are separate analyses).  C1, C2, R0 are also scored on all items ("first_all": the first event's own numbers).  The truth enters in `event_frame` only, from `true_vol_ml` of the first event's file by the key (scene, gt_id, sensor, masks).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_r2a as R2A
from eval import voldial_r2b as R2B
from eval import voldial_stats as S
from eval import voldial_test as VT

SENSORS = ("ip", "v3b")
SMALL_ML = R2A.SMALL_ML                                   # 20 mL: the population "20 mL and above"
POPS = ("all", "ge20")
MASKS = ("gt", "sam")
KEY = ["scene", "gt_id", "sensor", "masks"]
REFS = ("C1", "C2", "R0")
T_ARMS = ("T1", "T2", "T3")
READOUTS = ("RO_f", "RO_fuse", "RO_f075", "RO_fuse075")
W_RO = 0.75                                               # A4 item 2: the weight on plane closing of RO_f075 and RO_fuse075 (the weight of T1)
NEEDED = ("S_fuse", "f", "S_hid", "S_mid")                # the S-dependent quantities an item must have under both sensors (S_mid = (S_fuse + f) / 2)
LABEL = {"C1": "BL|w0.75, the owner's blend", "C2": "plane/stock", "R0": "stock/stock, the shipped gate", "T1": "S_mid|w0.75", "T2": "S_hid", "T3": "S_mid",
         "RO_f": "f alone", "RO_fuse": "S_fuse alone", "RO_f075": "f blended with plane closing, w 0.75", "RO_fuse075": "S_fuse blended with plane closing, w 0.75"}
ROLE = {**{a: "reference" for a in REFS}, **{a: "T" for a in T_ARMS}, **{a: "readout" for a in READOUTS}}
STMT_TEXT = "T_k is better than the owner's blend on held-out foods"
LABEL_EVENT = "second TEST event (SAM 3D arms)"
SINGLE_USE_FILE = "summary.json"


# ------------------------------------------------------------------------------------------------------------------------------ the freeze
def load_freeze(path) -> dict:
    """The committed freeze (results/s3deasy/frozen_s3d.json), checked; adds its sha256."""
    raw = Path(path).read_bytes()
    j = json.loads(raw)
    if j.get("frozen") is not True or sorted(j.get("arms", {})) != sorted(T_ARMS):
        raise ValueError(f"{path}: not the freeze of the second TEST event (frozen true and arms {list(T_ARMS)})")
    for k in T_ARMS:
        a = j["arms"][k]
        if a["arm"] not in ("S_fuse", "S_mid", "S_hid"):
            raise ValueError(f"arm {k}: unknown S arm {a['arm']}")
        if a.get("blend_w_plane") is not None and not 0.0 < float(a["blend_w_plane"]) < 1.0:
            raise ValueError(f"arm {k}: weight {a['blend_w_plane']}")
    iv = j["comparisons"]["interval"]
    if int(iv["B"]) < 1000 or iv.get("clusters") != "category":
        raise ValueError("the freeze's interval is not the category-clustered bootstrap")
    j["sha256"] = hashlib.sha256(raw).hexdigest()
    return j


# ------------------------------------------------------------------------------------------------------------------------------ the frames (one row per sensor x scene x true item x mask source)
def _num(x) -> np.ndarray:
    return pd.to_numeric(pd.Series(x), errors="coerce").to_numpy(float)


def first_frame(truth: pd.DataFrame) -> pd.DataFrame:
    """The first event's per-item file alone at T0, rung B (C1, C2, R0 and the truth; no S column): the frame of the identity gate G-first."""
    t = truth[(truth["capture"] == "T0") & (truth["rung"] == "B")].copy()
    t["gt_id"], t["item_id"] = t["gt_id"].astype(float).astype(int), t["item_id"].astype(float).astype(int)
    if t.duplicated(KEY).any():
        raise ValueError("duplicate (scene, gt_id, sensor, masks) rows in the first event's file")
    return t[["scene", "gt_id", "item_id", "sensor", "masks", "category", "true_vol_ml", "C1", "C2", "R0"]].reset_index(drop=True)


def event_frame(rows: pd.DataFrame, truth: pd.DataFrame, rtol: float = 1e-12) -> pd.DataFrame:
    """The TEST rows joined to the first event's file: `true_vol_ml` (the truth) by (scene, gt_id, sensor, masks); the file's C1, C2, R0, category and item id must equal the rows' (a disagreement stops the scoring) and are the
    ones used.  Every row of the first event at T0 / rung B must be in the rows and the other way round."""
    t = first_frame(truth)
    r = rows.copy()
    r["gt_id"] = r["gt_id"].astype(int)
    if "true_vol_ml" in r.columns:
        raise ValueError("the rows file holds a true volume: it must not")
    if r.duplicated(KEY).any():
        raise ValueError("duplicate keys in the rows file")
    if set(map(tuple, r[KEY].to_numpy())) != set(map(tuple, t[KEY].to_numpy())):
        raise ValueError("the rows file and the first event's file do not cover the same (scene, gt_id, sensor, masks) rows")
    m = r.merge(t, on=KEY, how="inner", suffixes=("", "_first"), validate="one_to_one")
    for c in REFS:
        a, b = _num(m[c]), _num(m[f"{c}_first"])
        if not np.allclose(a, b, rtol=rtol, atol=0.0, equal_nan=True):
            raise ValueError(f"column {c} of the rows differs from the first event's file (max relative difference {np.nanmax(np.abs(a - b) / np.maximum(np.abs(b), 1e-300)):.3g})")
    if (m["category"].astype(str) != m["category_first"].astype(str)).any():
        raise ValueError("a category of the rows differs from the first event's file")
    if (m["item_id"].astype(int) != m["item_id_first"].astype(int)).any():
        raise ValueError("an item id of the rows differs from the first event's file")
    for c in REFS:
        m[c] = m[f"{c}_first"]
    keep = KEY + ["item_id", "category", "true_vol_ml"] + list(REFS) + [c for c in ("S_fuse", "f", "S_hid", "S_mid", "n_meshes", "has_S") if c in m.columns]
    return m[keep].reset_index(drop=True)


def dev_frame(rows: pd.DataFrame) -> pd.DataFrame:
    """The DEV item rows (results/s3deasy/item_rows.csv, long format) as the wide frame of the scorer: per (sensor, scene, gt_id, masks) at rung B: C1 = blend|w0.75, C2 = plane|stock, R0 = stock|stock formed from the row's
    v_stock, v_carve, v_plane exactly as the DEV scorer does (`voldial_r2a.gen_f2`, `gen_blend`; a missing carve / plane volume is the stock volume), S_fuse, f, S_hid, S_mid as the rows hold them."""
    d = rows[(rows["rung"] == "B") & rows["masks"].isin(MASKS)]
    meta = d[d["arm"] == "stock|stock"].drop_duplicates(["sensor", "scene", "gt_id", "masks"]).reset_index(drop=True)
    vs, vc, vp = (meta[c].to_numpy(float) for c in ("v_stock", "v_carve", "v_plane"))
    vc, vp = np.where(np.isfinite(vc), vc, vs), np.where(np.isfinite(vp), vp, vs)
    fr = meta[["scene", "gt_id", "item_id", "sensor", "masks", "category", "true_vol_ml"]].copy()
    fr["gt_id"], fr["item_id"] = fr["gt_id"].astype(int), fr["item_id"].astype(int)
    fr["C1"], fr["C2"], fr["R0"] = R2A.log_blend(vp, vc, 0.75), vp, vs
    idx = pd.MultiIndex.from_frame(meta[["sensor", "scene", "gt_id", "masks"]])
    for arm in ("S_fuse", "f", "S_hid", "S_mid"):
        g = d[d["arm"] == arm].drop_duplicates(["sensor", "scene", "gt_id", "masks"]).set_index(["sensor", "scene", "gt_id", "masks"])["volume_ml"].astype(float)
        fr[arm] = g.reindex(idx).to_numpy()
    return fr


# ------------------------------------------------------------------------------------------------------------------------------ arms
def arm_volumes(fr: pd.DataFrame, freeze: dict | None) -> dict[str, np.ndarray]:
    """The volume of every arm for every row of `fr`: C1, C2, R0 (columns), and, when the frame has the S columns, T1, T2, T3 (the freeze's definitions) and the four read-outs of A4."""
    V = {a: fr[a].to_numpy(float) for a in REFS}
    if freeze is None or "S_fuse" not in fr.columns:
        return V
    s = {a: fr[a].to_numpy(float) for a in ("S_fuse", "f", "S_hid", "S_mid")}
    for k in T_ARMS:
        arm = freeze["arms"][k]
        v = s[arm["arm"]]
        w = arm.get("blend_w_plane")
        V[k] = v if w is None else R2A.log_blend(V["C2"], v, float(w))
    V["RO_f"], V["RO_fuse"] = s["f"], s["S_fuse"]
    V["RO_f075"], V["RO_fuse075"] = R2A.log_blend(V["C2"], s["f"], W_RO), R2A.log_blend(V["C2"], s["S_fuse"], W_RO)
    return V


def comparison_pairs(arms: list[str]) -> list[tuple[str, str, str]]:
    """(kind, a, b): the paired differences a - b of a context: the first event's three (C1 - R0, C1 - C2, C2 - R0), each T arm against C1, C2, R0 and each read-out against C1, C2, T1."""
    out = [("first", "C1", "R0"), ("first", "C1", "C2"), ("first", "C2", "R0")]
    out += [("T", t, r) for t in T_ARMS for r in REFS]
    out += [("readout", ro, b) for ro in READOUTS for b in ("C1", "C2", "T1")]
    return [(k, a, b) for k, a, b in out if a in arms and b in arms]


def build_context(fr: pd.DataFrame, V: dict[str, np.ndarray], masks: str, pop: str, arms: list[str], need: tuple[str, ...]) -> tuple[R2B.FMatrix, dict] | None:
    """The matrix of one context: the rows of the mask source and population; with `need` (the S quantities every kept item must have under both sensors) the items without them leave EVERY arm of THIS context, counted
    (the DEV scorer's convention: the loss rule works inside a context, the contexts of the two mask sources are separate analyses)."""
    sel = (fr["masks"] == masks).to_numpy()
    if pop == "ge20":
        sel &= (fr["true_vol_ml"].to_numpy(float) >= SMALL_ML)
    elif pop != "all":
        raise ValueError(pop)
    sub = fr[sel]
    info = {"masks": masks, "pop": pop, "n_rows_before": int(len(sub)), "n_items_before": int(sub[["scene", "gt_id"]].drop_duplicates().shape[0]), "missing": {}}
    ok = np.ones(len(sub), bool)
    for c in need:
        fin = np.isfinite(sub[c].to_numpy(float)) if c in sub.columns else np.zeros(len(sub), bool)
        for s in SENSORS:
            n = int(((sub["sensor"] == s).to_numpy() & ~fin).sum())
            if n:
                info["missing"][f"{c}/{s}"] = n
        ok &= fin
    key = sub["scene"].astype(str) + "/" + sub["gt_id"].astype(str)
    keep = pd.Series(ok).groupby(key.to_numpy()).transform("all").to_numpy() if need else np.ones(len(sub), bool)
    if not keep.any():
        return None
    info["n_rows"] = int(keep.sum())
    info["n_items"] = int(sub[keep][["scene", "gt_id"]].drop_duplicates().shape[0])
    info["n_items_dropped"] = info["n_items_before"] - info["n_items"]
    info["n_scenes"] = int(sub[keep]["scene"].nunique())
    info["n_categories"] = int(sub[keep]["category"].nunique())
    meta = sub[keep][["scene", "gt_id", "sensor", "category", "true_vol_ml"]].reset_index(drop=True)
    M = R2B.FMatrix(meta, [{"name": a} for a in arms], np.column_stack([V[a][sel][keep] for a in arms]))
    return M, info


def arm_rows(M: R2B.FMatrix, st: VT.ArmStats, j: int) -> dict:
    per = {s: VT.sensor_stats(M, st, j, s) for s in M.sensors()}
    lo, hi = S.interval(st.rep_score(j))
    return {"score": float(max(per[s]["median_ape"] for s in per)), "score_lo": lo, "score_hi": hi, "per_sensor": per}


def score_context(fr: pd.DataFrame, V: dict, masks: str, pop: str, arms: list[str], need: tuple[str, ...], B: int, seed: int, tag: dict) -> dict | None:
    got = build_context(fr, V, masks, pop, arms, need)
    if got is None:
        return None
    M, info = got
    st = VT.ArmStats(M, B, seed)
    out = {"info": {**tag, **info}, "arms": [], "comparisons": []}
    for j, a in enumerate(M.names):
        out["arms"].append({**tag, "masks": masks, "pop": pop, "arm": a, "label": LABEL.get(a, a), "role": ROLE.get(a, "?"), "n_items": info["n_items"], **arm_rows(M, st, j)})
    for kind, a, b in comparison_pairs(M.names):
        out["comparisons"].append({**tag, "masks": masks, "pop": pop, "name": f"{a}-{b}", "a": a, "b": b, "kind": kind, **VT.paired_scores(M, st, M.name_idx[a], M.name_idx[b])})
    return out


def statement(lo: float, hi: float) -> str:
    """A4.w 3: 'holds' iff the upper end of the interval of T_k - C1 is below 0."""
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return "undefined: the interval is not finite"
    if hi < 0:
        return "holds: the interval of T_k - C1 excludes 0 on the improving side"
    if lo > 0:
        return "does not hold: the interval of T_k - C1 excludes 0 on the worsening side"
    return "does not hold: the interval of T_k - C1 includes 0"


def score_frame(fr: pd.DataFrame, freeze: dict | None, B: int | None = None, groups: bool = True, progress=None) -> dict:
    """Score a wide frame.  With the S columns and the freeze: the event (T arms, read-outs, loss rule, "first_all" rows, groups, statements); without: the first event's three references and their comparisons (gate G-first)."""
    iv = (freeze or {}).get("comparisons", {}).get("interval", {"B": 10_000, "seed": S.SEED})
    B = int(iv["B"]) if B is None else int(B)
    seed = int(iv["seed"])
    has_s = freeze is not None and "S_fuse" in fr.columns
    V = arm_volumes(fr, freeze if has_s else None)
    arms = list(V)
    need = NEEDED if has_s else ()
    res: dict = {"B": B, "seed": seed, "contexts": [], "arms": [], "comparisons": [], "statements": [], "freeze_sha256": (freeze or {}).get("sha256")}
    grp = {"all": None}
    if groups and has_s:
        grp.update({"I": freeze["groups"]["I_hollow_or_irregular"], "II": freeze["groups"]["II_compact"]})
    for g, cats in grp.items():
        sub = fr if cats is None else fr[fr["category"].isin(cats)].reset_index(drop=True)
        Vg = arm_volumes(sub, freeze if has_s else None)
        for basis, nd in (("event", need), ("first_all", ())):
            if basis == "first_all" and (not has_s or g != "all"):
                continue
            names = arms if basis == "event" else [a for a in arms if a in REFS]
            for masks in MASKS:
                for pop in POPS:
                    r = score_context(sub, Vg, masks, pop, names, nd, B, seed, {"group": g, "basis": basis, "rung": "B", "capture": "T0"})
                    if r is None:
                        res["contexts"].append({"group": g, "basis": basis, "masks": masks, "pop": pop, "n_rows": 0})
                        continue
                    if progress:
                        progress(f"{g} {basis} {masks} {pop}: {r['info']['n_items']} items")
                    res["contexts"].append(r["info"])
                    res["arms"] += r["arms"]
                    res["comparisons"] += r["comparisons"]
    if has_s:
        for c in res["comparisons"]:
            if c["group"] == "all" and c["basis"] == "event" and c["kind"] == "T" and c["b"] == "C1" and c["pop"] == "all":
                res["statements"].append({"arm": c["a"], "scorer_name": freeze["arms"][c["a"]]["scorer_name"], "masks": c["masks"], "pop": c["pop"], "decides": c["masks"] == "gt", "diff": c["diff"], "lo": c["lo"], "hi": c["hi"],
                                          "text": STMT_TEXT, "verdict": statement(c["lo"], c["hi"])})
    return res


# ------------------------------------------------------------------------------------------------------------------------------ flat tables
def arms_table(res: dict) -> pd.DataFrame:
    rows = []
    for r in res["arms"]:
        for s, p in r["per_sensor"].items():
            rows.append({"group": r["group"], "basis": r["basis"], "masks": r["masks"], "rung": r["rung"], "capture": r["capture"], "pop": r["pop"], "arm": r["arm"], "label": r["label"], "role": r["role"], "sensor": s, **p,
                         "score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"]})
    return pd.DataFrame(rows)


def comparisons_table(res: dict) -> pd.DataFrame:
    rows = []
    for r in res["comparisons"]:
        row = {k: r[k] for k in ("group", "basis", "masks", "rung", "capture", "pop", "name", "a", "b", "kind", "diff", "lo", "hi")}
        for s, p in r["per_sensor"].items():
            row.update({f"diff_{s}": p["diff"], f"diff_{s}_lo": p["lo"], f"diff_{s}_hi": p["hi"]})
        rows.append(row)
    return pd.DataFrame(rows)


PAIR_REFS = (("c1", "C1"), ("c2", "C2"), ("r0", "R0"), ("t1", "T1"))


def wide_table(res: dict) -> pd.DataFrame:
    """One row per context x arm in the layout of the DEV table (`results/s3deasy/score/tables.csv`): per sensor the median APE with its interval (`median_ip`, `lo_ip`, `hi_ip`), the signed median, p90 and mean APE with theirs,
    the score with its interval, and the paired score differences of the arm to C1, C2, R0 and T1 where the comparison exists (`d_c1`, `d_c1_lo`, `d_c1_hi`, ...; arm minus reference, negative = the arm is better)."""
    cmp_idx = {(c["group"], c["basis"], c["masks"], c["pop"], c["a"], c["b"]): c for c in res["comparisons"]}
    info = {(c["group"], c["basis"], c["masks"], c["pop"]): c for c in res["contexts"] if c.get("n_rows")}
    rows = []
    for r in res["arms"]:
        k = (r["group"], r["basis"], r["masks"], r["pop"])
        c = info[k]
        row = {"group": r["group"], "basis": r["basis"], "masks": r["masks"], "rung": r["rung"], "capture": r["capture"], "pop": r["pop"], "arm": r["arm"], "label": r["label"], "role": r["role"],
               "n_items": c["n_items"], "n_scenes": c["n_scenes"], "n_categories": c["n_categories"]}
        for s in SENSORS:
            p = r["per_sensor"][s]
            row.update({f"n_{s}": p["n"], f"median_{s}": p["median_ape"], f"lo_{s}": p["median_ape_lo"], f"hi_{s}": p["median_ape_hi"], f"signed_{s}": p["signed_median"], f"signed_{s}_lo": p["signed_median_lo"],
                        f"signed_{s}_hi": p["signed_median_hi"], f"p90_{s}": p["p90_ape"], f"p90_{s}_lo": p["p90_ape_lo"], f"p90_{s}_hi": p["p90_ape_hi"], f"mean_{s}": p["mean_ape"], f"mean_{s}_lo": p["mean_ape_lo"],
                        f"mean_{s}_hi": p["mean_ape_hi"]})
        row.update(score=r["score"], score_lo=r["score_lo"], score_hi=r["score_hi"])
        for tag, ref in PAIR_REFS:
            cm = cmp_idx.get((*k, r["arm"], ref))
            row[f"d_{tag}"], row[f"d_{tag}_lo"], row[f"d_{tag}_hi"] = (cm["diff"], cm["lo"], cm["hi"]) if cm else (float("nan"),) * 3
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------------ the identity gates
def _close(a, b, tol: float) -> bool:
    """Absolute agreement within `tol` (NaN equals NaN): the first event's files hold full-precision floats."""
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol


COMMITTED_DIGITS = 10                                     # results/s3deasy/score/tables.csv is written with float_format "%.10g"


def _close_committed(a, b, tol: float, digits: int = COMMITTED_DIGITS) -> bool:
    """Agreement with a number of a committed file written with `digits` significant digits: the scorer's value `b`, formatted the way the file was written, must EQUAL the committed value `a` exactly, and the relative difference
    |a - b| / max(1, |a|) must be within `tol` (an absolute 1e-9 is below the resolution of a value of 10 or more written with 10 significant digits, which is 1e-8)."""
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return float(f"{b:.{digits}g}") == a and abs(a - b) <= tol * max(1.0, abs(a))


def gate_first(truth: pd.DataFrame, arms_ref: pd.DataFrame, cmp_ref: pd.DataFrame, freeze: dict | None = None, tol: float = 1e-9, B: int | None = None) -> dict:
    """G-first: the scorer on the first event's file alone reproduces C1, C2, R0 of arms.csv (every statistic and interval, four contexts) and the rows C1-R0, C1-C2, C2-R0 of comparisons.csv, to `tol`."""
    res = score_frame(first_frame(truth), freeze, B=B, groups=False)
    at, ct = arms_table(res), comparisons_table(res)
    a_ref = arms_ref[(arms_ref["capture"] == "T0") & (arms_ref["rung"] == "B") & arms_ref["arm"].isin(REFS)]
    cols = ["n", "n_scenes", "n_categories"] + [f"{k}{x}" for k in ("median_ape", "signed_median", "p90_ape", "mean_ape") for x in ("", "_lo", "_hi")] + ["score", "score_lo", "score_hi"]
    checked, worst, bad = 0, 0.0, []
    for r in a_ref.itertuples(index=False):
        m = at[(at["masks"] == r.masks) & (at["pop"] == r.pop) & (at["arm"] == r.arm) & (at["sensor"] == r.sensor)]
        if len(m) != 1:
            bad.append(["missing", r.masks, r.pop, r.arm, r.sensor])
            continue
        for c in cols:
            d = abs(float(getattr(r, c)) - float(m.iloc[0][c]))
            checked += 1
            worst = max(worst, d if math.isfinite(d) else 0.0)
            if not _close(getattr(r, c), m.iloc[0][c], tol):
                bad.append([r.masks, r.pop, r.arm, r.sensor, c, float(getattr(r, c)), float(m.iloc[0][c])])
    c_ref = cmp_ref[(cmp_ref["capture"] == "T0") & (cmp_ref["rung"] == "B") & cmp_ref["name"].isin(["C1-R0", "C1-C2", "C2-R0"])]
    ccols = ["diff", "lo", "hi"] + [f"diff_{s}{x}" for s in SENSORS for x in ("", "_lo", "_hi")]
    n_cmp = 0
    for r in c_ref.itertuples(index=False):
        m = ct[(ct["masks"] == r.masks) & (ct["pop"] == r.pop) & (ct["name"] == r.name) & (ct["basis"] == "event")]
        if len(m) != 1:
            bad.append(["missing comparison", r.masks, r.pop, r.name])
            continue
        n_cmp += 1
        for c in ccols:
            d = abs(float(getattr(r, c)) - float(m.iloc[0][c]))
            checked += 1
            worst = max(worst, d if math.isfinite(d) else 0.0)
            if not _close(getattr(r, c), m.iloc[0][c], tol):
                bad.append([r.masks, r.pop, r.name, c, float(getattr(r, c)), float(m.iloc[0][c])])
    return {"gate": "G-first", "tolerance": tol, "numbers_compared": checked, "arm_rows_compared": int(len(a_ref)), "comparison_rows_compared": n_cmp, "contexts": sorted({(r["masks"], r["pop"]) for r in res["arms"]}), "max_abs_diff": worst,
            "mismatches": bad[:50], "n_mismatches": len(bad), "passed": bool(not bad and checked > 0 and len(a_ref) == 4 * 3 * 2 and n_cmp == 12)}, res


DEV_MAP = {"T1": "S_mid|w0.75", "T2": "S_hid", "T3": "S_mid", "RO_f": "f", "RO_fuse": "S_fuse", "RO_f075": "f|w0.75", "RO_fuse075": "S_fuse|w0.75", "C1": "blend|w0.75", "C2": "plane|stock", "R0": "stock|stock"}


def gate_dev(rows: pd.DataFrame, tables: pd.DataFrame, freeze: dict, tol: float = 1e-9, B: int | None = None) -> tuple[dict, dict]:
    """G-dev: the scorer on the DEV rows reproduces the committed DEV table (`tables.csv`, set all46, rung B, GT and chain masks, populations all and 20 mL and above) for T1 = S_mid|w0.75, T2 = S_hid, T3 = S_mid, the four
    read-outs (f, S_fuse, f|w0.75, S_fuse|w0.75) and C1, C2, R0 (blend|w0.75, plane|stock, stock|stock): per-sensor medians with intervals, signed medians, p90, the score with its interval, the paired differences to plane|stock
    and to blend|w0.75 with their intervals, and the counts.  The committed table has 10 significant digits (`%.10g`): a number agrees when the scorer's value written the same way EQUALS it exactly and the relative difference is
    within `tol` (`_close_committed`); `max_abs_diff` and `max_rel_diff` are the raw differences to the unrounded values."""
    res = score_frame(dev_frame(rows), freeze, B=B, groups=False)
    at, ct = arms_table(res), comparisons_table(res)
    t = tables[(tables["rung"] == "B") & (tables["set"] == "all46")]
    st = {"checked": 0, "worst": 0.0, "worst_rel": 0.0, "bad": [], "rows": 0}

    def cmp(where: list, committed, mine) -> None:
        d = abs(float(committed) - float(mine))
        st["checked"] += 1
        if math.isfinite(d):
            st["worst"] = max(st["worst"], d)
            st["worst_rel"] = max(st["worst_rel"], d / max(1.0, abs(float(committed))))
        if not _close_committed(committed, mine, tol):
            st["bad"].append(where + [float(committed), float(mine)])

    def pick(df: pd.DataFrame, **kw):
        m = df
        for k, v in kw.items():
            m = m[m[k] == v]
        return m
    for masks in MASKS:
        for pop in POPS:
            for arm, cfg in DEV_MAP.items():
                r = pick(t, masks=masks, pop=pop, config=cfg)
                if len(r) != 1:
                    st["bad"].append(["missing in tables.csv", masks, pop, cfg])
                    continue
                r = r.iloc[0]
                st["rows"] += 1
                base = dict(group="all", basis="event", masks=masks, pop=pop, arm=arm)
                for s in SENSORS:
                    m = pick(at, sensor=s, **base)
                    if len(m) != 1:
                        st["bad"].append(["missing in scorer", masks, pop, arm, s])
                        continue
                    m = m.iloc[0]
                    for col, mine in ((f"median_{s}", m["median_ape"]), (f"lo_{s}", m["median_ape_lo"]), (f"hi_{s}", m["median_ape_hi"]), (f"signed_{s}", m["signed_median"]), (f"p90_{s}", m["p90_ape"]),
                                      (f"n_{s}", m["n"]), ("n_scenes", m["n_scenes"]), ("n_categories", m["n_categories"])):
                        cmp([masks, pop, arm, s, col], r[col], mine)
                m = pick(at, **base).iloc[0]
                for col in ("score", "score_lo", "score_hi"):
                    cmp([masks, pop, arm, "both", col], r[col], m[col])
                for ref_arm, c0 in (("C2", "d_plane"), ("C1", "d_bl75")):
                    if arm == ref_arm:
                        continue
                    cm = pick(ct, a=arm, b=ref_arm, **{k: v for k, v in base.items() if k != "arm"})
                    if len(cm) != 1:
                        if arm in REFS:                                       # the references are compared with each other only as the first event's three (C1-R0, C1-C2, C2-R0)
                            continue
                        st["bad"].append(["missing comparison", masks, pop, arm, ref_arm])
                        continue
                    cm = cm.iloc[0]
                    for col, mine in ((c0, cm["diff"]), (f"{c0}_lo", cm["lo"]), (f"{c0}_hi", cm["hi"])):
                        cmp([masks, pop, f"{arm}-{ref_arm}", "both", col], r[col], mine)
    return {"gate": "G-dev", "tolerance": tol, "criterion": f"the scorer's value written with {COMMITTED_DIGITS} significant digits (the committed table's own format) equals the committed value, and |difference| <= {tol} x max(1, |value|)",
            "numbers_compared": st["checked"], "table_rows_compared": st["rows"], "max_abs_diff": st["worst"], "max_rel_diff": st["worst_rel"], "mismatches": st["bad"][:50], "n_mismatches": len(st["bad"]),
            "contexts": sorted({(c["masks"], c["pop"], c.get("n_items")) for c in res["contexts"] if c.get("group") == "all" and c.get("basis") == "event" and c.get("n_rows")}),
            "passed": bool(not st["bad"] and st["checked"] > 0 and st["rows"] == len(MASKS) * len(POPS) * len(DEV_MAP))}, res


# ------------------------------------------------------------------------------------------------------------------------------ the report
def _f(x, nd=1, sign=False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return ""
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def _ci(x, lo, hi, sign=False) -> str:
    return f"{_f(x, 1, sign)} [{_f(lo, 1, sign)}, {_f(hi, 1, sign)}]"


def to_markdown(res: dict, title: str, freeze: dict | None = None) -> str:
    out = [f"# {title}", "", f"Label: **{LABEL_EVENT}**, separate from the registered result of docs/VOL_DIAL.md A7. Bootstrap B = {res['B']}, seed {res['seed']}, the food category as cluster, one set of draws per context; every interval is a "
           "95 % percentile interval; score = the larger of the two sensors' median APE (%); `X - Y` = score(X) - score(Y) on the same items with the same draws (negative = X better); `*` marks an interval that excludes 0.", ""]
    arms: dict = {}
    for r in res["arms"]:
        arms.setdefault((r["group"], r["basis"], r["masks"], r["pop"]), []).append(r)
    info = {(c["group"], c["basis"], c["masks"], c["pop"]): c for c in res["contexts"] if c.get("n_rows")}
    cmps: dict = {}
    for r in res["comparisons"]:
        cmps.setdefault((r["group"], r["basis"], r["masks"], r["pop"]), []).append(r)
    if res.get("statements"):
        out += ["## Statements (A3 item 3, A4.w 3)", ""]
        for s in res["statements"]:
            out.append(f"* {s['arm']} ({s['scorer_name']}), {s['masks']} masks, population {s['pop']}{'' if s['decides'] else ' (read-out, does not decide)'}: \"{s['text']}\": T_k - C1 = {_ci(s['diff'], s['lo'], s['hi'], True)}: **{s['verdict']}**")
        out.append("")

    def block(key):
        g, basis, masks, pop = key
        c = info[key]
        what = "all items" if pop == "all" else f"true volume of {SMALL_ML:g} mL and above"
        gl = "" if g == "all" else f" group {g}"
        bl = "" if basis == "event" else " (first event, all items: the first event's own numbers)"
        L = [f"### {masks} masks{gl}, population {pop} ({what}){bl}: {c['n_items']} items, {c['n_scenes']} scenes, {c['n_categories']} categories", ""]
        if c.get("n_items_dropped"):
            L += [f"{c['n_items_dropped']} of {c['n_items_before']} items have no S value (left out of this context): {c['missing']}.", ""]
        L += ["| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |", "|---|---|---|---|---|---|---|---|---|"]
        for r in arms[key]:
            p = r["per_sensor"]
            ip, v3 = p.get("ip"), p.get("v3b")
            L.append(f"| {r['arm']} | {r['label'].replace('|', '/')} | {r['role']} | {_ci(r['score'], r['score_lo'], r['score_hi'])} | {_ci(ip['median_ape'], ip['median_ape_lo'], ip['median_ape_hi'])} | {_ci(v3['median_ape'], v3['median_ape_lo'], v3['median_ape_hi'])} "
                     f"| {_f(ip['signed_median'], 1, True)} / {_f(v3['signed_median'], 1, True)} | {_f(ip['p90_ape'])} / {_f(v3['p90_ape'])} | {_f(ip['mean_ape'])} / {_f(v3['mean_ape'])} |")
        cm = cmps.get(key, [])
        if cm:
            L += ["", "| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |", "|---|---|---|---|---|"]
            for r in cm:
                star = "*" if (r["hi"] < 0 or r["lo"] > 0) else ""
                ps = r["per_sensor"]
                L.append(f"| {r['name']} | {r['kind'].replace('readout', 'component read-out (A4)')} | {_ci(r['diff'], r['lo'], r['hi'], True)}{star} | {_ci(ps['ip']['diff'], ps['ip']['lo'], ps['ip']['hi'], True)} | {_ci(ps['v3b']['diff'], ps['v3b']['lo'], ps['v3b']['hi'], True)} |")
        return L + [""]
    for g, title2 in (("all", "## The event: 28 TEST objects"), ("I", "## Group I (hollow or irregular: bell pepper, cabbage, cauliflower, chicken wings, shrimp), descriptive, small n"), ("II", "## Group II (compact: avocado, bagel, baked potato, egg, lychee, tomato), descriptive, small n")):
        keys = [k for k in info if k[0] == g and k[1] == "event"]
        if not keys:
            continue
        out += [title2, ""]
        for masks in MASKS:
            for pop in POPS:
                if (g, "event", masks, pop) in info:
                    out += block((g, "event", masks, pop))
    fa = [k for k in info if k[1] == "first_all"]
    if fa:
        out += ["## The references on all items (the first event's numbers; the loss rule does not apply)", ""]
        for k in sorted(fa, key=lambda k: (k[2] != "gt", k[3])):
            out += block(k)
    return "\n".join(out) + "\n"


def write_outputs(res: dict, out: Path, title: str, freeze: dict | None, extra: dict | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    wide_table(res).to_csv(out / "tables.csv", index=False, float_format="%.10g")
    comparisons_table(res).to_csv(out / "comparisons.csv", index=False, float_format="%.10g")
    (out / "report.md").write_text(to_markdown(res, title, freeze))
    summ = {"label": LABEL_EVENT, "B": res["B"], "seed": res["seed"], "freeze_sha256": res.get("freeze_sha256"), "contexts": res["contexts"], "statements": res["statements"], **(extra or {})}
    (out / SINGLE_USE_FILE).write_text(json.dumps(summ, indent=1, default=float))
    return summ


def check_independent(path) -> dict:
    """STEP 5 gate (A4.w 7): results/s3deasy/indep_dev/freeze_check.json exists and both `t1_choice_reproduced` and `frozen_arm_point_scores_reproduced` are true."""
    p = Path(path)
    if not p.exists():
        return {"ok": False, "why": f"{path} does not exist"}
    j = json.loads(p.read_text())
    bad = [k for k in ("t1_choice_reproduced", "frozen_arm_point_scores_reproduced") if j.get(k) is not True]
    return {"ok": not bad, "why": "" if not bad else f"not true: {bad}"}


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("event", "gate-dev", "gate-first"))
    ap.add_argument("--rows", type=Path, default=None)
    ap.add_argument("--truth", type=Path, default=Path("results/voldial/test/test_arm_volumes.csv"))
    ap.add_argument("--freeze", type=Path, default=Path("results/s3deasy/frozen_s3d.json"))
    ap.add_argument("--tables", type=Path, default=Path("results/s3deasy/score/tables.csv"))
    ap.add_argument("--arms", type=Path, default=Path("results/voldial/test/arms.csv"))
    ap.add_argument("--comparisons", type=Path, default=Path("results/voldial/test/comparisons.csv"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--B", type=int, default=None)
    ap.add_argument("--require-check", type=Path, default=Path("results/s3deasy/indep_dev/freeze_check.json"))
    a = ap.parse_args(argv)
    freeze = load_freeze(a.freeze)
    log = lambda s: print(s, flush=True)                                                           # noqa: E731
    if a.cmd == "event":
        if (a.out / SINGLE_USE_FILE).exists():
            print(f"REFUSED: {a.out / SINGLE_USE_FILE} exists: the second TEST event is scored once")
            return 3
        chk = check_independent(a.require_check)
        if not chk["ok"]:
            print(f"REFUSED: the independent check of the DEV scoring and the freeze is not in place: {chk['why']}")
            return 3
        if a.rows is None:
            ap.error("event needs --rows")
        rows = pd.read_csv(a.rows, float_precision="round_trip")
        truth = pd.read_csv(a.truth)
        fr = event_frame(rows, truth)
        res = score_frame(fr, freeze, B=a.B, progress=log)
        summ = write_outputs(res, a.out, "Second TEST event (SAM 3D arms): the arms T1, T2, T3 of the freeze, the component read-outs of A4", freeze,
                             {"inputs_sha256": {"rows": sha256_file(a.rows), "truth": sha256_file(a.truth), "freeze": freeze["sha256"], "independent_check": sha256_file(a.require_check)}})
        for s in res["statements"]:
            print(f"{s['arm']} {s['masks']}/{s['pop']}: {s['verdict']} (T_k - C1 = {s['diff']:+.1f} [{s['lo']:+.1f}, {s['hi']:+.1f}])")
        print(f"written: {a.out}")
        return 0
    if a.cmd == "gate-first":
        g, res = gate_first(pd.read_csv(a.truth), pd.read_csv(a.arms), pd.read_csv(a.comparisons), freeze=None, B=a.B)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "gate_first.json").write_text(json.dumps({**g, "inputs_sha256": {"truth": sha256_file(a.truth), "arms": sha256_file(a.arms), "comparisons": sha256_file(a.comparisons)}}, indent=1, default=float))
        print(json.dumps({k: v for k, v in g.items() if k != "mismatches"}, default=float))
        return 0 if g["passed"] else 1
    rows = pd.read_csv(a.rows, low_memory=False)
    g, res = gate_dev(rows, pd.read_csv(a.tables), freeze, B=a.B)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "gate_dev.json").write_text(json.dumps({**g, "inputs_sha256": {"rows": sha256_file(a.rows), "tables": sha256_file(a.tables), "freeze": freeze["sha256"]}}, indent=1, default=float))
    wide_table(res).to_csv(a.out / "dev_tables.csv", index=False, float_format="%.10g")
    comparisons_table(res).to_csv(a.out / "dev_comparisons.csv", index=False, float_format="%.10g")
    (a.out / "dev_readouts.md").write_text(to_markdown(res, "DEV rows scored by the scorer of the second TEST event (gate G-dev): T arms and the component read-outs of A4 on the 46 DEV items", freeze))
    print(json.dumps({k: v for k, v in g.items() if k != "mismatches"}, default=float))
    return 0 if g["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
