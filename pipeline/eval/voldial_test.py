"""voldial_test: the scorer of the one TEST event of amendment A7 of docs/VOL_DIAL.md (the freeze: the owner's choice C1 = BL|w0.75 at T0, the arms C1 to C5, R0, R1, the read-outs, the endpoints and the statements).

numpy / pandas only.  The arms, the populations, the endpoints, the comparisons and the statements are READ from the committed frozen file (`results/voldial/frozen.json`, `load_frozen`); nothing about an arm is written a second time here.
The functions reused from the analysis of rounds 2a and 2b (nothing re-implemented): the category-cluster bootstrap `eval.voldial_stats.Boot` (B = 10 000, seed 20261206, the draws made once per set of categories and shared by every
arm, sensor and statistic), the log-space blend `eval.voldial_r2b.log_blend` (F(v) = max(v, 1 mL)), the per-item error matrix `eval.voldial_r2b.FMatrix`, the population rules of `eval.voldial_score.prepare` and
`eval.voldial_r2b.context_frame`.  New here: the weighted bootstrap of the 90th percentile (same draws as `Boot.median`), the per-arm tables, the paired differences of the six comparisons, G1 / G2 read-outs, the statements (a) to (c).

An item row is one row of the collected items file of `eval.voldial_collect` (one per cell x item).  A context = capture x rung x mask source x population (stock knob set).  The volume of an arm is a function of the columns of ONE row;
a missing carve or plane volume is replaced by the stock volume and counted; an item without a finite F7 volume that an arm of the context needs is dropped from ALL arms of the context and counted (the loss rule of A7 item 6).
Score = the larger of the two sensors' median APE.  The TEST gate: rows of split TEST are read only with the committed frozen file (`eval.voldial_score.load_items`).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import voldial_r2b as R
from eval import voldial_score as VS
from eval import voldial_stats as S

CLUSTER_COL = "category"                                   # the cluster of every interval (0.4): the food category
SENSORS = ("ip", "v3b")
CAPTURES = ("T0", "T2", "T6")
AGG = max                                                  # the score of an arm: the WORSE (larger) of the two sensors' median APE
AGG_REPS = np.max                                          # the same for the bootstrap replicates
P_HIGH = 90.0                                              # p90


class FrozenError(ValueError):
    pass


# ------------------------------------------------------------------------------------------------------------------------------ the frozen file
def load_frozen(path) -> dict:
    """The committed frozen file (results/voldial/frozen.json), validated; adds its sha256."""
    from eval import voldial_common as C
    j = json.loads(Path(path).read_text())
    if j.get("frozen") is not True or not isinstance(j.get("arms"), dict) or not j["arms"]:
        raise FrozenError(f"{path}: not a frozen file of A7 (needs frozen: true and arms)")
    for aid, a in j["arms"].items():
        caps = a.get("captures")
        if not caps or not set(caps) <= set(CAPTURES):
            raise FrozenError(f"arm {aid}: captures {caps}")
        e = a.get("estimator") or {}
        if e.get("kind") == "plain":
            _check_term(aid, e)
        elif e.get("kind") == "log_blend":
            _check_term(aid, e["a"])
            _check_term(aid, e["b"])
            w = float(e["w_a"])
            if not 0.0 <= w <= 1.0:
                raise FrozenError(f"arm {aid}: w_a = {w}")
            if float(e.get("floor_ml", SP.FLOOR_ML)) != SP.FLOOR_ML:
                raise FrozenError(f"arm {aid}: floor {e.get('floor_ml')} is not the floor of eval.voldial_r2b.log_blend ({SP.FLOOR_ML})")
            if a.get("f7") and a["f7"]["column"] != e["b"]["column"]:
                raise FrozenError(f"arm {aid}: the F7 column {a['f7']['column']} is not the blend partner column {e['b']['column']}")
        else:
            raise FrozenError(f"arm {aid}: estimator kind {e.get('kind')}")
    for c in j.get("comparisons", []):
        for k in ("a", "b"):
            if c[k] not in j["arms"] or c["capture"] not in j["arms"][c[k]]["captures"]:
                raise FrozenError(f"comparison {c['name']}: arm {c[k]} is not scored at {c['capture']}")
    iv = j["endpoints"]["intervals"]
    if int(iv["B"]) < 1000:
        raise FrozenError(f"B = {iv['B']}")
    j["sha256"] = C.sha256_file(path)
    return j


def _check_term(aid: str, t: dict) -> None:
    if not isinstance(t.get("column"), str):
        raise FrozenError(f"arm {aid}: a term needs a column: {t}")


# ------------------------------------------------------------------------------------------------------------------------------ arm volumes
def _term(fr: pd.DataFrame, t: dict, counts: dict, key: str) -> np.ndarray:
    col = t["column"]
    if col not in fr.columns:
        raise KeyError(f"column {col} (arm term {key}) is not in the item rows")
    v = pd.to_numeric(fr[col], errors="coerce").to_numpy(float)
    fb = t.get("fallback")
    if fb is not None:
        bad = ~np.isfinite(v)
        if bad.any():
            v = np.where(bad, pd.to_numeric(fr[fb], errors="coerce").to_numpy(float), v)
            counts[f"imputed_with_{fb}:{col}"] = counts.get(f"imputed_with_{fb}:{col}", 0) + int(bad.sum())
    return v


def arm_volume(fr: pd.DataFrame, arm: dict, counts: dict | None = None) -> np.ndarray:
    """The volume of an arm for every row of `fr` (a function of the columns of the row only), from its frozen definition."""
    counts = {} if counts is None else counts
    e = arm["estimator"]
    if e["kind"] == "plain":
        return _term(fr, e, counts, e["column"])
    a = _term(fr, e["a"], counts, e["a"]["column"])
    b = _term(fr, e["b"], counts, e["b"]["column"])
    return R.log_blend(a, b, float(e["w_a"]))


def f7_columns(arms: dict) -> list[str]:
    return sorted({a["f7"]["column"] for a in arms.values() if a.get("f7")})


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def percentile_reps(boot: S.Boot, x, ci, q: float) -> np.ndarray:
    """Per bootstrap replicate: the q-th percentile (numpy's linear interpolation) of the pooled resampled sample, from the category multiplicities of `boot` (the same draws as `Boot.median`)."""
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    xs, cs = x[order], np.asarray(ci)[order]
    out = np.full(boot.B, np.nan)
    for s in range(0, boot.B, S.CHUNK):
        cum = np.cumsum(boot.M[s:s + S.CHUNK][:, cs], axis=1)
        tot = cum[:, -1]
        pos = (q / 100.0) * np.maximum(tot - 1, 0)
        lo = np.floor(pos).astype(np.int64)
        hi = np.minimum(lo + 1, np.maximum(tot - 1, 0))
        frac = pos - lo
        i_lo = (cum >= (lo + 1)[:, None]).argmax(axis=1)
        i_hi = (cum >= (hi + 1)[:, None]).argmax(axis=1)
        r = xs[i_lo] * (1.0 - frac) + xs[i_hi] * frac
        r[tot == 0] = np.nan
        out[s:s + S.CHUNK] = r
    return out


class ArmStats:
    """The bootstrap draws of a context: one `Boot` over the categories of the matrix (seed and B from the frozen file); replicates of the per-sensor median APE of every arm are cached."""

    def __init__(self, M: R.FMatrix, B: int, seed: int):
        self.M = M
        self.boot = S.Boot(sorted(set(M.cat)), B=B, seed=seed)
        self.ci = self.boot.index(M.cat)
        self._med: dict = {}

    def rep_median(self, j: int, s: str) -> np.ndarray:
        if (j, s) not in self._med:
            m = self.M.sensor == s
            self._med[(j, s)] = self.boot.median(self.M.ape[m, j], self.ci[m])
        return self._med[(j, s)]

    def rep_score(self, j: int) -> np.ndarray:
        return AGG_REPS(np.stack([self.rep_median(j, s) for s in self.M.sensors()]), axis=0)


def sensor_stats(M: R.FMatrix, st: ArmStats, j: int, s: str) -> dict:
    """n, median APE, signed median, p90, mean APE of arm j under sensor s, each with the 95 % category-cluster interval (B and seed of the frozen file)."""
    m = M.sensor == s
    a, g = M.ape[m, j], M.sg[m, j]
    ci = st.ci[m]
    out = {"n": int(m.sum()), "n_scenes": int(M.meta["scene"][m].nunique()), "n_categories": int(len(set(M.cat[m])))}
    stats = (("median_ape", S.median(a), st.rep_median(j, s)), ("signed_median", S.median(g), st.boot.median(g, ci)),
             ("p90_ape", S.pct(a, P_HIGH), percentile_reps(st.boot, a, ci, P_HIGH)), ("mean_ape", float(np.mean(a)), st.boot.mean(a, ci)))
    for key, val, reps in stats:
        lo, hi = S.interval(reps)
        out[key], out[f"{key}_lo"], out[f"{key}_hi"] = float(val), lo, hi
    return out


def arm_row(M: R.FMatrix, st: ArmStats, j: int, guards: dict, ref_j: int | None) -> dict:
    per = {s: sensor_stats(M, st, j, s) for s in M.sensors()}
    score = AGG([per[s]["median_ape"] for s in per])
    lo, hi = S.interval(st.rep_score(j))
    sg = {s: per[s]["signed_median"] for s in per}
    row = {"score": float(score), "score_lo": lo, "score_hi": hi, "per_sensor": per, "g1": g1_flag(sg, guards), "g2_violations": g2_violations(M, j, ref_j, guards)}
    return row


def g1_flag(signed_by_sensor: dict, guards: dict) -> bool:
    """G1: the signed median within +-2 % under both sensors."""
    lim = float(guards["G1"]["signed_median_abs_max_pct"])
    return bool(all(abs(v) <= lim for v in signed_by_sensor.values()))


def g2_violations(M: R.FMatrix, j: int, ref_j: int | None, guards: dict) -> int | None:
    """G2: the number of (sensor, category) pairs whose median APE under the reference (R0, same context) was below 10 % and ends above 15 % under arm j (printed; overridden by A7 item 3).  None without a reference."""
    if ref_j is None:
        return None
    lowc, highc = float(guards["G2"]["below_pct"]), float(guards["G2"]["above_pct"])
    n = 0
    for s in M.sensors():
        for c in sorted(set(M.cat[M.sensor == s])):
            m = (M.sensor == s) & (M.cat == c)
            if float(np.median(M.ape[m, ref_j])) < lowc and float(np.median(M.ape[m, j])) > highc:
                n += 1
    return int(n)


def paired_scores(M: R.FMatrix, st: ArmStats, ja: int, jb: int) -> dict:
    """score(a) - score(b) on the same rows with the same draws (point, 95 % interval), and per sensor the paired difference of the median APE."""
    sa = AGG([float(np.median(M.ape[M.sensor == s, ja])) for s in M.sensors()])
    sb = AGG([float(np.median(M.ape[M.sensor == s, jb])) for s in M.sensors()])
    lo, hi = S.interval(st.rep_score(ja) - st.rep_score(jb))
    out = {"diff": float(sa - sb), "lo": lo, "hi": hi, "per_sensor": {}}
    for s in M.sensors():
        m = M.sensor == s
        d, l, h = S.diff_median_ci(st.boot, M.ape[m, ja], M.ape[m, jb], st.ci[m])
        out["per_sensor"][s] = {"diff": float(d), "lo": l, "hi": h}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ statements (A7 item 5)
def statement_a(score: float, score_hi: float, signed_by_sensor: dict, spec: dict) -> str:
    """(a) the target of 0.1: "met" when the score (the larger median) is at most 5 % and the signed median within +-2 % under both sensors; "met with confidence" when the upper end of the interval of the score is also at most 5 %; else "not met"."""
    lim_m, lim_s = float(spec["median_max_pct"]), float(spec["signed_median_abs_max_pct"])
    met = bool(score <= lim_m and all(abs(v) <= lim_s for v in signed_by_sensor.values()))
    if met and score_hi <= lim_m:
        return "met with confidence"
    return "met" if met else "not met"


def statement_b(lo: float, hi: float) -> str:
    """(b) "C1 is better than the shipped gate ..." when the interval of score(C1) - score(R0) excludes 0 on the improving (negative) side."""
    if hi < 0:
        return "holds: the interval of the score difference excludes 0 on the improving side"
    if lo > 0:
        return "does not hold: the interval excludes 0 on the worsening side"
    return "does not hold: the interval includes 0"


def statement_c(lo: float, hi: float) -> str:
    """(c) no "better" statement between C1 and C2 unless the interval of their difference excludes 0."""
    if hi < 0:
        return "C1 is better than C2 (interval of C1 - C2 excludes 0)"
    if lo > 0:
        return "C2 is better than C1 (interval of C1 - C2 excludes 0)"
    return "no statement (the interval of C1 - C2 includes 0)"


# ------------------------------------------------------------------------------------------------------------------------------ contexts
def prepare_rows(rows: pd.DataFrame, split: str) -> tuple[pd.DataFrame, dict]:
    """The scored single-owner rows of the split with a finite stock volume (`eval.voldial_score.prepare`), the ground-truth item id as an integer key."""
    d, cnt = VS.prepare(rows, split)
    d = d.copy()
    d["gt_id"] = d["gt_id"].astype(float).astype(int) if "gt_id" in d.columns else d["item_id"].astype(int)
    return d, cnt


def load_split_table(path) -> pd.DataFrame:
    """The committed split file (results/voldial/easy_split_v2.tsv: category, object, scene_id, split): scene -> object -> category and split."""
    t = pd.read_csv(path, sep="\t")
    miss = [c for c in ("scene_id", "category", "split") if c not in t.columns]
    if miss or t["scene_id"].duplicated().any():
        raise ValueError(f"{path}: not a split table (missing {miss} or a scene twice)")
    return t


def check_scene_categories(d: pd.DataFrame, split_table: pd.DataFrame, split: str) -> dict:
    """The cluster of every interval, the populations and G2 use the row's `category`, which must be its SCENE's category in the committed split file (scene -> object -> category), never the row's `name` (the pipeline's item name: the
    chain names some SAM-mask items "food").  Raises when a scene is not in the table, a row's category differs from its scene's, or a scene's split differs from `split`.  Returns the counts."""
    sp = split_table.set_index("scene_id")
    unknown = sorted(set(d["scene"].astype(str)) - set(sp.index))
    if unknown:
        raise ValueError(f"scenes that are not in the split file: {unknown[:5]}{' ...' if len(unknown) > 5 else ''}")
    want = d["scene"].astype(str).map(sp["category"]).astype(str)
    bad = d[(d["category"].astype(str) != want).to_numpy()]
    if len(bad):
        raise ValueError(f"{len(bad)} rows whose category is not their scene's category in the split file, e.g. {sorted(set(zip(bad['scene'].astype(str), bad['category'].astype(str))))[:5]}")
    wrong_split = sorted(set(d["scene"].astype(str)[(d["scene"].astype(str).map(sp["split"]) != split).to_numpy()]))
    if wrong_split:
        raise ValueError(f"scenes of another split than {split}: {wrong_split[:5]}")
    return {"rows": int(len(d)), "scenes": int(d["scene"].nunique()), "categories": int(d["category"].nunique()), "rows_named_food": int((d["name"].astype(str) == "food").sum()) if "name" in d.columns else None}


def build_context(d: pd.DataFrame, frozen: dict, capture: str, rung: str, masks: str, pop: str) -> tuple[R.FMatrix, dict] | None:
    """The matrix of the arms scored at `capture` on the rows of one capture x rung x mask source x population, or None when there is no row.  Items without a finite F7 volume are dropped from ALL arms."""
    fr = R.context_frame(d, capture, rung, masks, "all")
    thr = frozen["populations"][pop].get("min_true_vol_ml")
    if thr is not None:
        fr = fr[fr["true_vol_ml"].astype(float) >= float(thr)]
    if not len(fr):
        return None
    arms = {aid: a for aid, a in frozen["arms"].items() if capture in a["captures"]}
    info = {"capture": capture, "rung": rung, "masks": masks, "pop": pop, "arms": list(arms), "n_rows_before": int(len(fr)), "counts": {}}
    need = f7_columns(arms)
    ok = np.ones(len(fr), bool)
    for c in need:
        if c not in fr.columns:
            raise KeyError(f"F7 column {c} is not in the item rows (run the cells with --hull)")
        ok &= np.isfinite(pd.to_numeric(fr[c], errors="coerce").to_numpy(float))
    info["n_dropped_missing_f7"] = int((~ok).sum())
    fr = fr[ok].copy()
    if not len(fr):
        return None
    info["n_categories"] = int(fr["category"].nunique())
    fr["category"] = fr[CLUSTER_COL].astype(str)                                          # the cluster of every interval (0.4): the food category
    V = np.column_stack([arm_volume(fr, a, info["counts"]) for a in arms.values()])
    cfgs = [{"name": aid, "fam": "ARM", "var": aid, "d": None, "m": None, "w": None, "changes": 0, "dist": 0.0, "order_key": (i,), "order": i} for i, aid in enumerate(arms)]
    M = R.FMatrix(fr, cfgs, V)
    M.stock_idx = M.name_idx.get("R0")
    info["n_rows"] = int(len(fr))
    info["n_items"] = int(fr[["scene", "gt_id"]].drop_duplicates().shape[0])
    info["n_scenes"] = int(fr["scene"].nunique())
    return M, info


def score_items(rows: pd.DataFrame, frozen: dict, split: str, B: int | None = None, pops=None, progress=None, split_table: pd.DataFrame | None = None) -> dict:
    """Score every arm of the frozen file on the item rows of `split`: per capture x rung x mask source x population the table of the arms, the six paired comparisons at their capture, G1 / G2 and the statements.
    Returns {"counts", "contexts", "arms", "comparisons", "statements", "per_item"} (lists of dicts)."""
    iv = frozen["endpoints"]["intervals"]
    B = int(iv["B"]) if B is None else int(B)
    seed = int(iv["seed"])
    d, cnt = prepare_rows(rows, split)
    if split_table is not None:                                            # the scene-level category check (the CLI always passes the committed split file)
        cnt = {**cnt, "category_check": check_scene_categories(d, split_table, split)}
    pops = list(frozen["populations"]) if pops is None else list(pops)
    res = {"split": split, "frozen_sha256": frozen.get("sha256"), "B": B, "seed": seed, "counts": cnt, "contexts": [], "arms": [], "comparisons": [], "statements": [], "per_item": []}
    cmp_by_cap: dict = {}
    for c in frozen.get("comparisons", []):
        cmp_by_cap.setdefault(c["capture"], []).append(c)
    for masks, ms in frozen["mask_sources"].items():
        for rung in ms["rungs"]:
            for capture in CAPTURES:
                for pop in pops:
                    got = build_context(d, frozen, capture, rung, masks, pop)
                    key = {"masks": masks, "rung": rung, "capture": capture, "pop": pop}
                    if got is None:
                        res["contexts"].append({**key, "n_rows": 0})
                        continue
                    M, info = got
                    if progress:
                        progress(f"{masks} {rung} {capture} {pop}: {info['n_rows']} rows")
                    st = ArmStats(M, B, seed)
                    res["contexts"].append({k: v for k, v in info.items()})
                    ref_j = M.stock_idx
                    for j, aid in enumerate(M.names):
                        arm = frozen["arms"][aid]
                        row = arm_row(M, st, j, frozen["guards"], ref_j)
                        res["arms"].append({**key, "arm": aid, "label": arm["label"], "role": arm["role"], "n_items": info["n_items"], **row})
                    for c in cmp_by_cap.get(capture, []):
                        if c["a"] in M.name_idx and c["b"] in M.name_idx:
                            pr = paired_scores(M, st, M.name_idx[c["a"]], M.name_idx[c["b"]])
                            res["comparisons"].append({**key, "name": c["name"], "a": c["a"], "b": c["b"], "primary": bool(c.get("primary")), **pr})
                    for i in range(len(M.meta)):
                        m = M.meta.iloc[i]
                        res["per_item"].append({**key, "sensor": m["sensor"], "scene": m["scene"], "gt_id": int(m["gt_id"]), "category": m["category"], "true_vol_ml": float(m["true_vol_ml"]),
                                                **{f"v_{aid}": float(M.V[i, j]) for j, aid in enumerate(M.names)}, **{f"ape_{aid}": float(M.ape[i, j]) for j, aid in enumerate(M.names)},
                                                **{f"sg_{aid}": float(M.sg[i, j]) for j, aid in enumerate(M.names)}})
    res["statements"] = statements(res, frozen)
    return res


def statements(res: dict, frozen: dict) -> list[dict]:
    """The printed verdicts (a), (b), (c) of A7 item 5 for every mask source and population, from the arm and comparison tables."""
    out = []
    st = frozen["statements"]
    arms = {(r["masks"], r["rung"], r["capture"], r["pop"], r["arm"]): r for r in res["arms"]}
    cmps = {(r["masks"], r["rung"], r["capture"], r["pop"], r["name"]): r for r in res["comparisons"]}
    a = st["a"]
    for masks, label in a["mask_sources"].items():
        for pop in a["populations"]:
            r = arms.get((masks, a["rung"], a["capture"], pop, a["arm"]))
            if r is None:
                continue
            sg = {s: r["per_sensor"][s]["signed_median"] for s in r["per_sensor"]}
            out.append({"statement": "a", "masks": masks, "label": label, "pop": pop, "arm": a["arm"], "score": r["score"], "score_hi": r["score_hi"], "signed_median": sg, "verdict": statement_a(r["score"], r["score_hi"], sg, a)})
    b = st["b"]
    for masks in b["mask_sources"]:
        for pop in b["populations"]:
            r = cmps.get((masks, b["rung"], b["capture"], pop, f"{b['a']}-{b['b']}"))
            if r is None:
                continue
            out.append({"statement": "b", "masks": masks, "pop": pop, "primary": masks == b.get("primary_mask_source"), "diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "verdict": statement_b(r["lo"], r["hi"])})
    c = st["c"]
    for masks in frozen["mask_sources"]:
        for pop in frozen["populations"]:
            r = cmps.get((masks, c["rung"], c["capture"], pop, f"{c['a']}-{c['b']}"))
            if r is None:
                continue
            out.append({"statement": "c", "masks": masks, "pop": pop, "diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "verdict": statement_c(r["lo"], r["hi"])})
    return out


# ------------------------------------------------------------------------------------------------------------------------------ flat tables and the markdown report
def arms_table(res: dict) -> pd.DataFrame:
    """One row per context x arm x sensor with every statistic and its interval, plus the score of the arm."""
    rows = []
    for r in res["arms"]:
        for s, p in r["per_sensor"].items():
            rows.append({"masks": r["masks"], "rung": r["rung"], "capture": r["capture"], "pop": r["pop"], "arm": r["arm"], "label": r["label"], "role": r["role"], "sensor": s, **p,
                         "score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"], "g1": r["g1"], "g2_violations": r["g2_violations"]})
    return pd.DataFrame(rows)


def comparisons_table(res: dict) -> pd.DataFrame:
    rows = []
    for r in res["comparisons"]:
        row = {k: r[k] for k in ("masks", "rung", "capture", "pop", "name", "a", "b", "primary", "diff", "lo", "hi")}
        for s, p in r["per_sensor"].items():
            row.update({f"diff_{s}": p["diff"], f"diff_{s}_lo": p["lo"], f"diff_{s}_hi": p["hi"]})
        rows.append(row)
    return pd.DataFrame(rows)


def _f(x, nd=1, sign=False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return ""
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def to_markdown(res: dict, frozen: dict, title: str) -> str:
    out = [f"# {title}", "", f"Split {res['split']}; frozen file sha256 {res['frozen_sha256']}; bootstrap B = {res['B']}, seed {res['seed']}, categories as clusters; score = the larger of the two sensors' median APE; every interval is a 95 % percentile interval.",
           f"Population counts of `prepare` (rows of the split / all rows / unscored or dropped): {res['counts']}.", ""]
    ctx_ok = [c for c in res["contexts"] if c.get("n_rows")]
    ctx_empty = [c for c in res["contexts"] if not c.get("n_rows")]
    if ctx_empty:
        out += ["Empty contexts (no row): " + ", ".join(f"{c['masks']}/{c['rung']}/{c['capture']}/{c['pop']}" for c in ctx_empty), ""]
    arms = {}
    for r in res["arms"]:
        arms.setdefault((r["masks"], r["rung"], r["capture"], r["pop"]), []).append(r)
    info = {(c["masks"], c["rung"], c["capture"], c["pop"]): c for c in ctx_ok}
    for key in sorted(arms, key=lambda k: (k[0] != "gt", k[1] != "B", k[3] != "all", k[2], k)):
        masks, rung, capture, pop = key
        c = info[key]
        out += [f"## {masks} masks, rung {rung}, capture {capture}, population {pop} ({'all items' if pop == 'all' else 'true volume at least ' + str(frozen['populations'][pop].get('min_true_vol_ml')) + ' mL'}): {c['n_items']} items, {c['n_scenes']} scenes, {c['n_categories']} categories",
                "", f"Dropped for a missing F7 volume: {c['n_dropped_missing_f7']}; imputed with the stock volume: {c['counts'] or 'none'}.", "",
                "| arm | label | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in arms[key]:
            p = r["per_sensor"]
            ip, v3 = p.get("ip"), p.get("v3b")
            lab = r["label"].replace("|", "/")
            out.append(f"| {r['arm']} | {lab} | {_f(r['score'])} [{_f(r['score_lo'])}, {_f(r['score_hi'])}] | {_f(ip['median_ape'])} [{_f(ip['median_ape_lo'])}, {_f(ip['median_ape_hi'])}] | {_f(v3['median_ape'])} [{_f(v3['median_ape_lo'])}, {_f(v3['median_ape_hi'])}] "
                       f"| {_f(ip['signed_median'], 1, True)} / {_f(v3['signed_median'], 1, True)} | {_f(ip['p90_ape'])} / {_f(v3['p90_ape'])} | {_f(ip['mean_ape'])} / {_f(v3['mean_ape'])} | {'yes' if r['g1'] else 'no'} | {r['g2_violations'] if r['g2_violations'] is not None else ''} |")
        cm = [r for r in res["comparisons"] if (r["masks"], r["rung"], r["capture"], r["pop"]) == key]
        if cm:
            out += ["", "Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):", "", "| comparison | diff [95 %] | ip / v3b median difference |", "|---|---|---|"]
            for r in cm:
                star = "*" if (r["hi"] < 0 or r["lo"] > 0) else ""
                ps = r["per_sensor"]
                out.append(f"| {r['name']}{' (primary)' if r['primary'] else ''} | {_f(r['diff'], 1, True)} [{_f(r['lo'], 1, True)}, {_f(r['hi'], 1, True)}]{star} | {_f(ps['ip']['diff'], 1, True)} [{_f(ps['ip']['lo'], 1, True)}, {_f(ps['ip']['hi'], 1, True)}] / {_f(ps['v3b']['diff'], 1, True)} [{_f(ps['v3b']['lo'], 1, True)}, {_f(ps['v3b']['hi'], 1, True)}] |")
        out.append("")
    out += ["## Statements (A7 item 5)", ""]
    for s in res["statements"]:
        if s["statement"] == "a":
            out.append(f"* (a) {s['arm']}, {s['masks']} masks ({s['label']}), population {s['pop']}: score {_f(s['score'])}, upper end {_f(s['score_hi'])}, signed median {_f(s['signed_median']['ip'], 1, True)} / {_f(s['signed_median']['v3b'], 1, True)}: **{s['verdict']}**")
        elif s["statement"] == "b":
            out.append(f"* (b) C1 against the shipped gate, {s['masks']} masks, population {s['pop']}{' (the primary statement)' if s['primary'] else ''}: C1 - R0 = {_f(s['diff'], 1, True)} [{_f(s['lo'], 1, True)}, {_f(s['hi'], 1, True)}]: **{s['verdict']}**")
        else:
            out.append(f"* (c) C1 against C2, {s['masks']} masks, population {s['pop']}: C1 - C2 = {_f(s['diff'], 1, True)} [{_f(s['lo'], 1, True)}, {_f(s['hi'], 1, True)}]: **{s['verdict']}**")
    out.append("")
    return "\n".join(out)
