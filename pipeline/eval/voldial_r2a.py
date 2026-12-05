"""voldial_r2a: the offline analysis of round 2a of the volume-dial study (docs/VOL_DIAL.md amendment A4 and the worker's readings under it).  numpy / pandas only; nothing of foodscan runs here.

Everything is computed from the stored terms of the collected item rows (eval.voldial_collect): per item the three volumes (stock gate `v_stock`, forced carve `v_carve`, plane closing `v_plane`), the plane-closing envelope
`v_env`, the carve terms of the forced-carve run (`b2_carve_raw_ml`, `b2_shell`, `b2_hidden_model`, mL) and the median height `x_height_med_mm`.

  F9    plane closing with the underside correction scaled: V(k) = max(v_env - k (v_env - v_plane), 0.5 v_env), k = factor on foodscan.volume.UNDERSIDE_K (exact where the stock waste is not at the 0.5 floor; the floored
        rows are taken from run-time re-runs for k < 1)
  blend log V = w log F(plane) + (1 - w) log F(other), F(v) = max(v, 1 mL); w = 0 and w = 1 are the plain estimators
  F3/F4 V(h, s) = max(raw + s shell, 0.5 raw) (1 - min(h q, 0.5)), q = -hidden_model / (raw + shell)  (the shipped order: shell term first, the hidden subtraction on the shell-corrected volume)
  P3/P5 eval.size_policy.apply
  two-scan blends of the same item and sensor in two captures

A configuration is a named column of per-item volumes; `Matrix2` holds the errors of all configurations of one context (a capture, or a two-scan pair) on the same rows and is accepted by the functions of
eval.voldial_score (scores, guards, the rule of 0.7, leave-one-category-out).  Counting of changed constants: docs/VOL_DIAL.md A4 readings item 6.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import voldial_knobs as K
from eval import voldial_score as VS
from eval import voldial_stats as S

CAPTURES = ("T0", "T2", "T6")
SENSORS = ("ip", "v3b")
F9_K = (0.0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
W_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
HS_GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5)
SS_GRID = (0.0, 0.5, 1.0, 1.5, 2.0)
MK_GRID = (1.0, 0.75, 0.5, 0.25)                          # A4 (b) {1.0, 0.75, 0.5} plus 0.25 (amendment A6, the planner, after part (a) was read)
VF_GRID = (0.0, 0.05, 0.10)
TAU_GRID = (10.0, 15.0, 20.0, 30.0, 40.0, 60.0, 80.0)
H_GRID = (4.0, 6.0, 8.0, 10.0, 15.0, 20.0)
assert tuple(SP.TAUS) == TAU_GRID and tuple(SP.HS) == H_GRID
UNDERSIDE_MIN_FRAC = 0.5                                  # foodscan.volume.UNDERSIDE_MIN_FRAC
HIDDEN_CAP = 0.5                                          # hull_excess.excess_ml never subtracts more than half of the volume
SHELL_FLOOR = 0.5                                         # carve_shell_model_ml never goes below half of the raw carve
VOTE_STOCK = 0.05
SMALL_ML = 20.0
STOCK_NAME = "stock|stock"
FAMILIES = ("F2", "F9", "BL", "F34", "P3", "P5", "F5", "F5F34")
FAMILY_RANK = {"F2": 0, "F34": 1, "F5": 2, "F5F34": 3, "F9": 4, "BL": 5, "TS": 6, "P3": 7, "P5": 8}      # plan order of the rule of 0.7 (last tie-break only)
GRID_AXES = {"uk": F9_K, "w": W_GRID, "hs": HS_GRID, "ss": SS_GRID, "mk": MK_GRID, "vf": VF_GRID, "tau": TAU_GRID, "hh": H_GRID}
TERM_COLS = ("scene", "item_id", "gt_id", "sensor", "capture", "category", "object", "true_vol_ml", "gate_used", "v_stock", "v_carve", "v_plane", "v_env", "x_height_med_mm", "b2_carve_raw_ml", "b2_shell",
             "b2_hidden_model")
KEY = ["sensor", "scene", "gt_id"]


# ------------------------------------------------------------------------------------------------------------------------------ the formulas
def plane_k(T: pd.DataFrame, k: float, rerun: dict | None = None) -> np.ndarray:
    """Plane-closing volume with the underside correction at k x the stock constant.  `rerun` = {(sensor, scene, gt_id): volume} of the run-time re-runs at this k, used for the rows whose stock volume sits at the
    floor (v_plane = 0.5 v_env, the unfloored waste is not stored) when 0 < k < 1; such a row without a re-run is NaN."""
    env, vp = T["v_env"].to_numpy(float), T["v_plane"].to_numpy(float)
    waste = env - vp
    out = np.maximum(env - k * waste, UNDERSIDE_MIN_FRAC * env)
    if k < 1.0 and k > 0.0:
        floored = np.abs(vp - UNDERSIDE_MIN_FRAC * env) <= 1e-9 * np.maximum(env, 1.0)
        for i in np.nonzero(floored)[0]:
            key = (T["sensor"].iat[i], T["scene"].iat[i], int(T["gt_id"].iat[i]))
            out[i] = (rerun or {}).get(key, np.nan)
    return out


def floored_rows(T: pd.DataFrame) -> np.ndarray:
    env, vp = T["v_env"].to_numpy(float), T["v_plane"].to_numpy(float)
    return np.abs(vp - UNDERSIDE_MIN_FRAC * env) <= 1e-9 * np.maximum(env, 1.0)


def carve_f34(T: pd.DataFrame, h: float, s: float) -> np.ndarray:
    """Forced-carve volume with the hidden scale h and the shell scale s from the stored terms (the order of run_meal.carved: shell term first, then the hidden subtraction on the shell-corrected volume)."""
    raw, sh, hm = (T[c].to_numpy(float) for c in ("b2_carve_raw_ml", "b2_shell", "b2_hidden_model"))
    out = np.maximum(raw + s * sh, SHELL_FLOOR * raw)
    q = -hm / (raw + sh)
    res = out - np.clip(h * q, 0.0, HIDDEN_CAP) * out
    # A carve that removed the whole item (raw carved volume 0, which the small margins of F5 can do) has no budget row, so its terms are NaN; there is nothing to scale: foodscan.volume.carve_shell_model_ml returns a
    # non-positive carved volume unchanged and the hidden excess is a share of the volume, so the shipped volume is the stored one for every hidden and shell scale.
    vc = T["v_carve"].to_numpy(float) if "v_carve" in T.columns else np.full(len(res), np.nan)
    return np.where(~np.isfinite(res) & np.isfinite(vc) & (vc <= 0.0), vc, res)


def log_blend(va, vb, w: float) -> np.ndarray:
    if w >= 1.0:
        return np.asarray(va, float)
    if w <= 0.0:
        return np.asarray(vb, float)
    return np.exp(w * np.log(np.maximum(np.asarray(va, float), SP.FLOOR_ML)) + (1.0 - w) * np.log(np.maximum(np.asarray(vb, float), SP.FLOOR_ML)))


def gate_with(T: pd.DataFrame, v_carve_path: np.ndarray, v_plane_path: np.ndarray | None = None) -> np.ndarray:
    """The shipped gate's volume with a replaced carve volume (carve-path items) and / or plane volume (plane-path items)."""
    g = T["gate_used"].to_numpy(bool)
    stock = T["v_stock"].to_numpy(float)
    return np.where(g, v_carve_path, stock if v_plane_path is None else v_plane_path)


# ------------------------------------------------------------------------------------------------------------------------------ rows
def term_frame(items: pd.DataFrame, capture: str, masks: str = "gt", knob: str = "stock") -> pd.DataFrame:
    """The scored single-owner DEV rows of one capture, rung B, one knob set, sorted by (sensor, scene, gt_id), with the term columns only."""
    d = items[(items["masks"] == masks) & (items["rung"] == "B") & (items["knob"] == knob) & (items["capture"] == capture)]
    d, _ = VS.prepare(d, "DEV")
    d = d.copy()
    for c in TERM_COLS:
        if c not in d.columns:                           # cells run without the budget carry no carve terms (the F9 check cells): NaN, not used there
            d[c] = np.nan
    d = d[list(TERM_COLS)].copy()
    d["gate_used"] = d["gate_used"].astype(bool)
    d["gt_id"] = d["gt_id"].astype(float).astype(int)
    if d.duplicated(KEY).any():
        raise ValueError(f"duplicate rows for {capture} {masks} {knob}")
    return d.sort_values(KEY).reset_index(drop=True)


def align(frames: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], int]:
    """Restrict every frame to the keys present in all of them (same order); returns the frames and the number of rows dropped from the largest."""
    keys = None
    for f in frames.values():
        ks = set(map(tuple, f[KEY].itertuples(index=False, name=None)))
        keys = ks if keys is None else keys & ks
    n0 = max(len(f) for f in frames.values())
    out = {}
    for n, f in frames.items():
        m = [tuple(r) in keys for r in f[KEY].itertuples(index=False, name=None)]
        out[n] = f[np.array(m)].reset_index(drop=True)
    return out, n0 - len(next(iter(out.values())))


# ------------------------------------------------------------------------------------------------------------------------------ configurations
def fmt(x: float) -> str:
    return f"{x:g}"


def count_changes(p: dict) -> tuple[int, float]:
    """(changed constants, distance from stock) of a configuration's parameters (docs/VOL_DIAL.md A4 readings item 6)."""
    n, dist = 0, 0.0
    if p.get("est", "stock") != "stock":
        n += 1
    for key, stock in (("uk", 1.0), ("hs", 1.0), ("ss", 1.0), ("mk", 1.0), ("vf", VOTE_STOCK)):
        v = p.get(key)
        if v is not None and abs(v - stock) > 1e-12:
            n += 1
            dist += abs(v - stock) / stock
    w = p.get("w")
    if w is not None and 0.0 < w < 1.0:
        n += 1
    if p.get("tau") is not None:
        n += 1
    if p.get("hh") is not None:
        n += 1
    return n, dist


class Cfgs:
    """Named configurations of one context: volumes per name and their info; a name added twice must carry the same volumes (an internal consistency check) and gets the union of the families."""

    def __init__(self):
        self.vols: dict[str, np.ndarray] = {}
        self.info: dict[str, dict] = {}

    def add(self, name: str, vol, family: str, est: str, params: dict, scans: str = "", tol: float = 1e-9) -> None:
        vol = np.asarray(vol, float)
        if name in self.vols:
            d = float(np.nanmax(np.abs(self.vols[name] - vol)))
            if not d <= tol * max(1.0, float(np.nanmax(np.abs(vol)))):
                raise AssertionError(f"configuration {name} added twice with different volumes (max difference {d})")
            self.info[name]["families"].add(family)
            return
        p = {"est": est, **params}
        ch, dist = count_changes(p)
        self.vols[name] = vol
        self.info[name] = {"name": name, "est": est, "knob": name.split("|", 1)[1] if "|" in name else name, "families": {family}, "primary": family, "params": p, "changes": ch, "dist": dist, "scans": scans}

    def share(self, name: str, families) -> None:
        self.info[name]["families"] |= set(families)


def knob_label(mk=None, vf=None, hs=None, ss=None) -> str:
    over = {}
    for k, v, st in (("hidden_scale", hs, 1.0), ("shell_scale", ss, 1.0), ("margin_k", mk, 1.0), ("vote_frac", vf, VOTE_STOCK)):
        if v is not None and abs(v - st) > 1e-12:
            over[k] = float(v)
    return K.knob_name(over)


def gen_f2(C: Cfgs, T: pd.DataFrame) -> None:
    C.add(STOCK_NAME, T["v_stock"], "F2", "stock", {})
    vs = T["v_stock"].to_numpy(float)
    vc = T["v_carve"].to_numpy(float)
    vp = T["v_plane"].to_numpy(float)
    C.add("carve|stock", np.where(np.isfinite(vc), vc, vs), "F2", "carve", {})
    C.add("plane|stock", np.where(np.isfinite(vp), vp, vs), "F2", "plane", {})


def gen_f9(C: Cfgs, T: pd.DataFrame, rerun: dict[float, dict] | None = None) -> list[str]:
    """F9: plane closing (and the plane-path items of the shipped gate) at k x the stock underside constant.  Returns the k values that could not be computed (floored rows without a re-run)."""
    skipped = []
    for k in F9_K:
        vp = plane_k(T, k, (rerun or {}).get(k))
        if not np.isfinite(vp).all():
            skipped.append(k)
            continue
        C.add("plane|stock" if k == 1.0 else f"plane|uk{fmt(k)}", vp, "F9", "plane", {"uk": k})
        C.add(STOCK_NAME if k == 1.0 else f"stock|uk{fmt(k)}", gate_with(T, T["v_stock"].to_numpy(float), vp), "F9", "stock", {"uk": k})
    return skipped


def gen_blend(C: Cfgs, T: pd.DataFrame) -> None:
    vp, vc = C.vols["plane|stock"], C.vols["carve|stock"]
    for w in W_GRID:
        if w == 1.0:
            C.share("plane|stock", {"BL"})
        elif w == 0.0:
            C.share("carve|stock", {"BL"})
        else:
            C.add(f"blend|w{fmt(w)}", log_blend(vp, vc, w), "BL", "blend", {"w": w})


def gen_f34(C: Cfgs, T: pd.DataFrame, family: str = "F34", mk=None, vf=None, tag: str = "") -> None:
    """F3 x F4 on the carve terms of T: the forced-carve estimator ('carve') and the shipped gate with the replaced carve volume ('stock')."""
    for h, s in itertools.product(HS_GRID, SS_GRID):
        lab = knob_label(mk, vf, h, s)
        vcar = carve_f34(T, h, s)
        C.add(f"carve|{lab}", vcar, family, "carve", {"hs": h, "ss": s, "mk": mk, "vf": vf})
        C.add(STOCK_NAME if lab == "stock" else f"stock|{lab}", gate_with(T, vcar), family, "stock", {"hs": h, "ss": s, "mk": mk, "vf": vf})


def gen_policies(C: Cfgs, T: pd.DataFrame) -> None:
    vs, vc, vp = (T[c].to_numpy(float) for c in ("v_stock", "v_carve", "v_plane"))
    hm = T["x_height_med_mm"].to_numpy(float)
    for t in TAU_GRID:
        C.add(f"P3|tau{fmt(t)}", SP.apply("P3", {"tau": t}, vs, vc, vp, hm), "P3", "P3", {"tau": t})
    for hh in H_GRID:
        C.add(f"P5|h{fmt(hh)}", SP.apply("P5", {"h": hh}, vs, vc, vp, hm), "P5", "P5", {"hh": hh})


def gen_f5(C: Cfgs, knob_frames: dict[tuple[float, float], pd.DataFrame]) -> None:
    """F5 alone (h = s = 1) and F5 x F3 x F4: knob_frames[(mk, vf)] = the term frame of that knob set (the stock set (1.0, 0.05) included), aligned with the others."""
    for (mk, vf), Tk in knob_frames.items():
        stock_set = abs(mk - 1.0) < 1e-12 and abs(vf - VOTE_STOCK) < 1e-12
        for h, s in itertools.product(HS_GRID, SS_GRID):
            lab = knob_label(mk, vf, h, s)
            vcar = carve_f34(Tk, h, s)
            fam = "F5" if (h == 1.0 and s == 1.0) else "F5F34"
            fams = {"F5", "F5F34"} if (h == 1.0 and s == 1.0) else {"F5F34"}
            for est, vol in (("carve", vcar), ("stock", gate_with(Tk, vcar))):
                name = STOCK_NAME if (est == "stock" and lab == "stock") else f"{est}|{lab}"
                C.add(name, vol, fam, est, {"hs": h, "ss": s, "mk": mk, "vf": vf})
                C.share(name, fams)


def build_single(T: pd.DataFrame, f5_frames: dict[tuple[float, float], pd.DataFrame] | None = None, rerun: dict[float, dict] | None = None) -> tuple[Cfgs, dict]:
    """All offline configurations of one capture on the rows of T (the stock frame); f5_frames = the term frames of the F5 knob sets of that capture (T2 and T6 only)."""
    C = Cfgs()
    gen_f2(C, T)
    skipped = gen_f9(C, T, rerun)
    gen_blend(C, T)
    gen_f34(C, T)
    gen_policies(C, T)
    if f5_frames:
        gen_f5(C, f5_frames)
    return C, {"f9_skipped_k": skipped}


PAIRS = (("T0", "T6", "c"), ("T0", "T6", "g"), ("T0", "T2", "p"))


PAIR_KIND = {"c": "carve", "g": "gate", "p": "plane"}


def pair_name(a: str, b: str, x: str) -> str:
    return f"{a}plane+{b}{PAIR_KIND[x]}"


def build_pair(Ta: pd.DataFrame, Tb: pd.DataFrame, x: str) -> tuple[Cfgs, pd.DataFrame]:
    """Two-scan blends of plane closing of Ta's capture with the forced carve (c), the shipped gate (g) or plane closing (p) of Tb's capture; rows = the items present in both.  The stock of the context is the shipped
    gate of the later capture; plane closing of the first capture, and the later capture's plane / carve are added as references."""
    (fr, _) = align({"a": Ta, "b": Tb})
    A, B = fr["a"], fr["b"]
    C = Cfgs()
    vb = {"c": np.where(np.isfinite(B["v_carve"]), B["v_carve"], B["v_stock"]).astype(float), "g": B["v_stock"].to_numpy(float),
          "p": np.where(np.isfinite(B["v_plane"]), B["v_plane"], B["v_stock"]).astype(float)}[x]
    va = np.where(np.isfinite(A["v_plane"]), A["v_plane"], A["v_stock"]).astype(float)
    ca, cb = A["capture"].iat[0], B["capture"].iat[0]
    C.add(STOCK_NAME, B["v_stock"], "TS", "stock", {})
    C.add(f"{ca}plane|ref", va, "REF", "plane", {})
    C.add(f"{cb}plane|ref", np.where(np.isfinite(B["v_plane"]), B["v_plane"], B["v_stock"]), "REF", "plane", {})
    C.add(f"{cb}carve|ref", np.where(np.isfinite(B["v_carve"]), B["v_carve"], B["v_stock"]), "REF", "carve", {})
    for w in W_GRID:
        C.add(f"{pair_name(ca, cb, x)}|w{fmt(w)}", log_blend(va, vb, w), "TS", "pair", {"w": w}, scans=f"{ca}+{cb}")
    for n, i in C.info.items():
        if n.endswith("|ref"):
            i["changes"], i["dist"] = 1, 0.0
    return C, A


# ------------------------------------------------------------------------------------------------------------------------------ matrix and rule
class Matrix2:
    """Per-item errors of the configurations of one context on the same rows.  Compatible with eval.voldial_score.scores / guard_g1_g2 / pick / rank_candidates."""

    def __init__(self, meta: pd.DataFrame, cfgs: Cfgs):
        names = list(cfgs.vols)
        for n in names:
            if not np.isfinite(cfgs.vols[n]).all():
                raise ValueError(f"non-finite volumes in {n}")
        infos = [cfgs.info[n] for n in names]
        infos.sort(key=lambda i: (-1 if i["name"] == STOCK_NAME else FAMILY_RANK.get(i["primary"], 9), i["dist"], i["name"]))
        for o, i in enumerate(infos):
            i["order"] = o
            i["family"] = i["primary"]
        names = [i["name"] for i in infos]
        self.cfgs = infos
        self.names = names
        self.name_idx = {n: j for j, n in enumerate(names)}
        self.stock_idx = self.name_idx[STOCK_NAME]
        self.meta = meta.reset_index(drop=True)
        self.true = self.meta["true_vol_ml"].to_numpy(float)
        self.cat = self.meta["category"].astype(str).to_numpy()
        self.sensor = self.meta["sensor"].astype(str).to_numpy()
        self.V = np.column_stack([cfgs.vols[n] for n in names])
        self.ape = 100.0 * np.abs(self.V - self.true[:, None]) / self.true[:, None]
        self.sg = 100.0 * (self.V - self.true[:, None]) / self.true[:, None]

    def sensors(self) -> list[str]:
        return [s for s in SENSORS if (self.sensor == s).any()]

    def subset(self, mask: np.ndarray) -> "Matrix2":
        m = object.__new__(Matrix2)
        m.cfgs, m.names, m.name_idx, m.stock_idx = self.cfgs, self.names, self.name_idx, self.stock_idx
        m.meta = self.meta[mask].reset_index(drop=True)
        m.true, m.cat, m.sensor = self.true[mask], self.cat[mask], self.sensor[mask]
        m.V, m.ape, m.sg = self.V[mask], self.ape[mask], self.sg[mask]
        return m

    def family_mask(self, fam: str) -> np.ndarray:
        return np.array([(fam in c["families"]) or c["name"] == STOCK_NAME for c in self.cfgs])

    def candidate_mask(self) -> np.ndarray:
        """Every configuration except the pure references of a two-scan context (the single-scan estimators it is compared with)."""
        return np.array([c["families"] != {"REF"} for c in self.cfgs])


def population(M: Matrix2, pop: str) -> Matrix2:
    if pop == "all":
        return M
    if pop == "ge20":
        return M.subset(M.true >= SMALL_ML)
    raise ValueError(pop)


class Stats:
    """Category-cluster bootstrap replicates of the configurations of a matrix, the same draws for everything (eval.voldial_stats.Boot over the categories of the matrix)."""

    def __init__(self, M: Matrix2, B: int = S.B_DEFAULT):
        self.M = M
        self.boot = S.Boot(sorted(set(M.cat)), B=B)
        self.ci = self.boot.index(M.cat)
        self._cache: dict = {}

    def rep(self, j: int, sensor: str) -> np.ndarray:
        key = (j, sensor)
        if key not in self._cache:
            m = self.M.sensor == sensor
            self._cache[key] = self.boot.median(self.M.ape[m, j], self.ci[m])
        return self._cache[key]

    def rep_score(self, j: int) -> np.ndarray:
        return np.max(np.stack([self.rep(j, s) for s in self.M.sensors()]), axis=0)

    def rep_pred(self, ape: dict[str, np.ndarray], cats: dict[str, np.ndarray]) -> np.ndarray:
        """Replicates of the score of a set of pooled predictions (per sensor: APE vector and its categories)."""
        return np.max(np.stack([self.boot.median(ape[s], self.boot.index(cats[s])) for s in ape]), axis=0)


def loco(M: Matrix2, subset: np.ndarray, use_guards: bool = False) -> dict:
    """The leave-one-category-out procedure of the rule of 0.7 over the candidates `subset` (a boolean over configurations): for every held-out category the rule is applied to the other categories and its winner
    is applied to the held-out items.  Returns the pooled held-out rows, the winner per row and per fold."""
    chosen, rows, cfg = {}, [], []
    for c in sorted(set(M.cat)):
        train = M.cat != c
        sc, sg, catmed = VS.scores(M, train)
        allowed = subset & (VS.guard_g1_g2(M, sg, catmed) if use_guards else True)
        j = VS.pick(sc, M, allowed) if allowed.any() else M.stock_idx
        chosen[c] = int(j)
        r = np.nonzero(M.cat == c)[0]
        rows.append(r)
        cfg.append(np.full(len(r), j))
    rows, cfg = np.concatenate(rows), np.concatenate(cfg)
    out = {"rows": rows, "cfg": cfg, "chosen": chosen, "ape": M.ape[rows, cfg], "sg": M.sg[rows, cfg]}
    out["sensor"] = M.sensor[rows]
    out["cat"] = M.cat[rows]
    return out


def pooled(M: Matrix2, lo: dict, ref: int | None = None) -> dict:
    """Per sensor: the pooled held-out APE (of the procedure, or of the fixed configuration `ref` on the same rows), signed errors and categories."""
    ape, sg, cats = {}, {}, {}
    for s in M.sensors():
        m = lo["sensor"] == s
        rows = lo["rows"][m]
        if ref is None:
            ape[s], sg[s] = lo["ape"][m], lo["sg"][m]
        else:
            ape[s], sg[s] = M.ape[rows, ref], M.sg[rows, ref]
        cats[s] = lo["cat"][m]
    return {"ape": ape, "sg": sg, "cat": cats}


def guards_in_sample(M: Matrix2, j: int) -> dict:
    """G1 and G2 of configuration j on all rows of the matrix: the signed medians per sensor and the categories whose stock median APE was below 10 % and whose median ends above 15 %."""
    sg = {s: float(np.median(M.sg[M.sensor == s, j])) for s in M.sensors()}
    viol = []
    for s in M.sensors():
        for c in sorted(set(M.cat)):
            m = (M.sensor == s) & (M.cat == c)
            if not m.any():
                continue
            base, got = float(np.median(M.ape[m, M.stock_idx])), float(np.median(M.ape[m, j]))
            if base < VS.G2_LOW and got > VS.G2_HIGH:
                viol.append({"sensor": s, "category": c, "stock_median": base, "median": got})
    return {"g1": all(abs(v) <= VS.G1_ABS for v in sg.values()), "signed": sg, "g2": not viol, "g2_violations": viol}


def guards_pooled(M: Matrix2, pl: dict) -> dict:
    sg = {s: float(np.median(pl["sg"][s])) for s in pl["sg"]}
    viol = []
    for s in pl["ape"]:
        for c in sorted(set(pl["cat"][s])):
            base = float(np.median(M.ape[(M.sensor == s) & (M.cat == c), M.stock_idx]))
            got = float(np.median(pl["ape"][s][pl["cat"][s] == c]))
            if base < VS.G2_LOW and got > VS.G2_HIGH:
                viol.append({"sensor": s, "category": c, "stock_median": base, "median": got})
    return {"g1": all(abs(v) <= VS.G1_ABS for v in sg.values()), "signed": sg, "g2": not viol, "g2_violations": viol}


FAMILY_AXES = {"F2": (), "F9": ("uk",), "BL": ("w",), "TS": ("w",), "F34": ("hs", "ss"), "F5": ("mk", "vf"), "F5F34": ("mk", "vf", "hs", "ss"), "P3": ("tau",), "P5": ("hh",)}
AXIS_STOCK = {"uk": 1.0, "hs": 1.0, "ss": 1.0, "mk": 1.0, "vf": VOTE_STOCK}


def edge_report(info: dict, fam: str | None = None) -> list[str]:
    """Which constants of a configuration sit at the first or last level of their A4 grid (stock levels included: a stock level that is the end of the grid counts).  `fam` = the family whose axes are read; a missing
    knob value is the stock level."""
    out = []
    for key in FAMILY_AXES.get(fam, tuple(GRID_AXES)):
        v = info["params"].get(key)
        if v is None:
            v = AXIS_STOCK.get(key)
        if v is None:
            continue
        g = sorted(GRID_AXES[key])
        if abs(v - g[0]) < 1e-12:
            out.append(f"{key}={fmt(v)} (lowest)")
        elif abs(v - g[-1]) < 1e-12:
            out.append(f"{key}={fmt(v)} (highest)")
    return out


def score_summary(M: Matrix2, st: Stats, j: int) -> dict:
    """Per-sensor medians with intervals, signed medians, p90, and the score (worse sensor) with its interval, for configuration j on all rows of the matrix."""
    r: dict = {}
    for s in M.sensors():
        m = M.sensor == s
        a = M.ape[m, j]
        lo, hi = S.interval(st.rep(j, s))
        r[f"median_{s}"], r[f"lo_{s}"], r[f"hi_{s}"] = float(np.median(a)), lo, hi
        r[f"signed_{s}"] = float(np.median(M.sg[m, j]))
        r[f"p90_{s}"] = S.pct(a, 90)
    r["score"] = max(r[f"median_{s}"] for s in M.sensors())
    r["score_lo"], r["score_hi"] = S.interval(st.rep_score(j))
    return r


def delta(st: Stats, j: int, ref: int) -> tuple[float, float, float]:
    """Paired difference of the score (configuration - reference), same draws."""
    rj, rr = st.rep_score(j), st.rep_score(ref)
    base = float(max(np.median(st.M.ape[st.M.sensor == s, j]) for s in st.M.sensors()) - max(np.median(st.M.ape[st.M.sensor == s, ref]) for s in st.M.sensors()))
    lo, hi = S.interval(rj - rr)
    return base, lo, hi


def family_result(M: Matrix2, st: Stats, fam: str, refs: dict[str, int]) -> dict:
    """The best setting of a family (rule of 0.7 in-sample, without G1 / G2: A1 item 1), its score and interval, the paired differences to the references, the guards, the leave-one-category-out score of the
    procedure with its interval and its differences to the references on the same held-out items, the folds' choices, the edge flags, and the best setting of each sensor alone."""
    sub = M.family_mask(fam)
    all_rows = np.ones(len(M.true), bool)
    sc, sg, catmed = VS.scores(M, all_rows)
    j = VS.pick(sc, M, sub)
    info = M.cfgs[j]
    res = {"family": fam, "best": info["name"], "changes": info["changes"], "candidates": int(sub.sum()), **score_summary(M, st, j)}
    for rn, ri in refs.items():
        d, lo, hi = delta(st, j, ri)
        res[f"d_{rn}"], res[f"d_{rn}_lo"], res[f"d_{rn}_hi"] = d, lo, hi
        res[f"ref_{rn}_score"] = float(max(np.median(M.ape[M.sensor == s, ri]) for s in M.sensors()))
    gi = guards_in_sample(M, j)
    res.update(g1=gi["g1"], g2=gi["g2"], g2_violations=";".join(f"{v['sensor']}:{v['category']}" for v in gi["g2_violations"]))
    res["edges"] = ", ".join(edge_report(info, fam))
    lo_ = loco(M, sub)
    pl = pooled(M, lo_)
    sc_l = max(float(np.median(pl["ape"][s])) for s in pl["ape"])
    rep = st.rep_pred(pl["ape"], pl["cat"])
    res["loco_score"] = sc_l
    res["loco_lo"], res["loco_hi"] = S.interval(rep)
    for s in pl["ape"]:
        res[f"loco_median_{s}"] = float(np.median(pl["ape"][s]))
        res[f"loco_signed_{s}"] = float(np.median(pl["sg"][s]))
    for rn, ri in refs.items():
        pr = pooled(M, lo_, ri)
        base = max(float(np.median(pl["ape"][s])) for s in pl["ape"]) - max(float(np.median(pr["ape"][s])) for s in pr["ape"])
        lo2, hi2 = S.interval(rep - st.rep_pred(pr["ape"], pr["cat"]))
        res[f"loco_d_{rn}"], res[f"loco_d_{rn}_lo"], res[f"loco_d_{rn}_hi"] = base, lo2, hi2
    gp = guards_pooled(M, pl)
    res.update(loco_g1=gp["g1"], loco_g2=gp["g2"], loco_g2_violations=";".join(f"{v['sensor']}:{v['category']}" for v in gp["g2_violations"]))
    folds = pd.Series([M.names[v] for v in lo_["chosen"].values()]).value_counts()
    res["folds"] = len(lo_["chosen"])
    res["folds_stock"] = int(folds.get(STOCK_NAME, 0))
    res["folds_top"] = "; ".join(f"{n} x{c}" for n, c in folds.head(3).items())
    third = len(lo_["chosen"]) / 3.0
    fold_edges = sorted({e for n, c in folds.items() if c >= third for e in edge_report(M.cfgs[M.name_idx[n]], fam)})
    res["fold_edges"] = ", ".join(fold_edges)
    for s in M.sensors():                                  # the best setting of one sensor alone (the rule applied to that sensor's median)
        msk = M.sensor == s
        scs = np.median(M.ape[msk], axis=0)
        js = VS.pick(scs, M, sub)
        res[f"best_{s}"] = M.names[js]
        res[f"best_{s}_median"] = float(scs[js])
    return res


def rank_table(M: Matrix2, st: Stats, refs: dict[str, int], top: int = 12) -> pd.DataFrame:
    """Configurations ordered by the in-sample score (worse sensor's median APE), the top rows plus the references, with changed constants, per-sensor medians, signed medians, p90 and the guards G1 / G2 on all rows."""
    all_rows = np.ones(len(M.true), bool)
    sc, sg, catmed = VS.scores(M, all_rows)
    cand = M.candidate_mask()
    order = np.array([j for j in np.argsort(sc, kind="stable") if cand[j]])
    keep = list(order[:top]) + [r for r in refs.values() if r not in set(order[:top])]
    rule_g = [c["config"] for c in VS.rank_candidates(M, all_rows, 3, use_guards=True, subset=cand)]
    rule_n = [c["config"] for c in VS.rank_candidates(M, all_rows, 3, use_guards=False, subset=cand)]
    rows = []
    for j in keep:
        i = M.cfgs[j]
        gi = guards_in_sample(M, j)
        pos = np.nonzero(order == j)[0]
        r = {"rank": int(pos[0]) + 1 if len(pos) else 0, "config": i["name"], "family": ",".join(sorted(i["families"])), "changes": i["changes"], "scans": i.get("scans", ""), **score_summary(M, st, j),
             "g1": gi["g1"], "g2": gi["g2"], "rule_guarded": (rule_g.index(i["name"]) + 1) if i["name"] in rule_g else 0, "rule_unguarded": (rule_n.index(i["name"]) + 1) if i["name"] in rule_n else 0}
        rows.append(r)
    return pd.DataFrame(rows)


def grid_table(M: Matrix2, st: Stats, fam: str) -> pd.DataFrame:
    """Every configuration of a family with its score, per-sensor medians, signed medians, p90 and the score interval (for the grid tables of the results directory)."""
    sub = np.nonzero(M.family_mask(fam))[0]
    rows = []
    for j in sub:
        i = M.cfgs[j]
        rows.append({"config": i["name"], "changes": i["changes"], **score_summary(M, st, j)})
    return pd.DataFrame(rows).sort_values("score", kind="stable").reset_index(drop=True)


def references(M: Matrix2, plane_name: str = "plane|stock") -> dict[str, int]:
    refs = {"gate": M.stock_idx}
    if plane_name in M.name_idx:
        refs["plane"] = M.name_idx[plane_name]
    return refs
