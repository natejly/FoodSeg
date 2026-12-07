"""Data tests of docs/FULL_PLATES_THIN.md (stage 4B, the thin-sheet volume arm scored on full plates): the headline numbers of the committed files of results/fullplates/thin/ re-derived with plain
numpy / pandas.  Nothing of `eval` is imported (no module of this project's pipeline): the files are read with pandas and json only, and every formula is written here from the text of the document
(0.2 with A1, 0.3, 0.6, A2, A3 and section 2).

What is recomputed (sections 0.2 to 0.6, A1 to A3 and 2.1 to 2.5 of the document are the specification):
  * the classes S (A1) and S2 (A3) from the per-model columns of the frozen prior table (test 1);
  * the arms T(C1), T(C2), T2(C1), T2(C2) on the four cells G/ip, G/v3b, K/ip, K/v3b and on the validation cells G/val and K/val: affected counts, medians, means, the chips' median APE (tests 2, 3);
  * the three conditions of 0.6 with the scene-clustered percentile interval of condition 1, replicate by replicate on the shared draws, B = 10000 (test 4).  The validation part of condition 2
    is rebuilt in full for G (the per-plate total over the scored items of the plate) AND for K: the per-plate total over ALL kept chain items of the validation plates (the rows of the found items
    plus the kept chain items that are no row, `rows_chain_nonrow.csv.gz`, root val, an extra capped by its own name), as section 2.4 reads;
  * stage 2's five conditions (A2) for the four arms and for C1 and C2, written from docs/FULL_PLATES_CHAIN.md 0.6, with their family-clustered interval (B = 10000, seed 20261204): every number and margin of
    the A2 block of the decision record, and the committed decision of stage 2 for C1 and C2 (test 5, beyond the headline pin);
  * the per-row volumes of the four arms against the committed `rows_thin.csv.gz`, the committed tables (cells, affected items by family and by name, per-plate totals of the validation plates, how often
    each size condition binds) and the base arms against the committed scores of stages 1 and 2 (a stronger check than the medians);
  * the pins of the decision record, the identity record, the mutation record, the absence of HOLD families from the pre-HOLD outputs, the commit order, and (skipping while the files are absent)
    the HOLD stage, which is read only through its committed aggregate files.

Rows read by this file: G = `results/fullplates/stage3/rows_slim3.csv.gz`, K = `results/fullplates/stage2/rows_chain.csv.gz` joined to the three `tv_rows_*.csv` files, the kept chain items of the
validation root.  HOLD rows are dropped in the very expression that reads the file (`hold == 0`), and nothing in this file prints, counts, describes or computes on a HOLD row.  No cluster call, no
language-model call, no network: the files of the repository and `git` only.  The unit tests of the module and its mutation check are in test_fullplates_thin.py.
"""
from __future__ import annotations

import functools
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
THIN = REPO / "results/fullplates/thin"
S2 = REPO / "results/fullplates/stage2"
S3 = REPO / "results/fullplates/stage3"
DOC_REL = "docs/FULL_PLATES_THIN.md"
MODULE_REL = "pipeline/eval/fullplates_thin.py"
THIN_REL = "results/fullplates/thin"
HOLD_FILE = REPO / "results/frozen2/hold_families.txt"

CHIPS = "tortilla chips"
B = 10000
SEED_SCENE, SEED_FAMILY = 20261205, 20261204
TOL = 1e-9
CELLS4 = ("G/ip", "G/v3b", "K/ip", "K/v3b")
VAL_CELLS = ("G/val", "K/val")
ARMS4 = ("T_C1", "T_C2", "T2_C1", "T2_C2")
BASES = ("R0", "C2", "C1")
K_ROOT = {"K/ip": "main", "K/v3b": "v3b_nom", "K/val": "val"}
TV_FILE = {"main": "tv_rows_s1_main.csv", "v3b_nom": "tv_rows_s1_v3b.csv", "val": "tv_rows_val.csv"}
S_NAMES = {"crisps", "potato chips", "potato crisps", "taco shell"}


# ------------------------------------------------------------------ small helpers
def need(*paths):
    """Skip the test when a file it reads is absent (the HOLD files do not exist before the HOLD stage)."""
    miss = [str(Path(p).relative_to(REPO)) if Path(p).is_absolute() and REPO in Path(p).parents else str(p) for p in paths if not Path(p).exists()]
    if miss:
        pytest.skip("not produced yet: " + ", ".join(miss))


def load_json(path):
    need(path)
    with open(path) as fh:
        return json.load(fh)                                                  # python's json reads the NaN of the records


def same(a, b, tol=TOL):
    """Equal to a tolerance; two NaN are equal, a NaN and a number are not."""
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def as_bool(s: pd.Series) -> np.ndarray:
    """A boolean column that was read either as bool or as the words true / false."""
    if s.dtype == bool:
        return s.to_numpy()
    return s.astype(str).str.strip().str.lower().isin(["true", "1"]).to_numpy()


def ape(v, vg):
    """The strict per-item APE, 100 |V / V_g - 1|; a missed item has V = 0 and so APE 100."""
    return 100.0 * np.abs(np.asarray(v, float) / np.asarray(vg, float) - 1.0)


def median_or_nan(x):
    return float(np.median(x)) if len(x) else float("nan")


def mean_or_nan(x):
    return float(np.mean(x)) if len(x) else float("nan")


def hold_units() -> list:
    need(HOLD_FILE)
    return [ln.strip() for ln in HOLD_FILE.read_text().splitlines() if ln.strip()]


def norm_family(x) -> str:
    """A family label as it is compared with the HOLD list: white space and underscores are one blank, no case."""
    return re.sub(r"[\s_]+", " ", str(x).strip().lower())


def hold_tokens() -> set:
    """The HOLD units, normalised, and the parts of the merged units ('A+B' also as A and as B)."""
    out = set()
    for u in hold_units():
        out.add(norm_family(u))
        out.update(norm_family(p) for p in u.split("+"))
    return out


# ------------------------------------------------------------------ git
def git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    except OSError:
        pytest.skip("git is not available")
    return r.returncode, r.stdout.strip()


def first_commit(rel: str) -> str:
    """The oldest commit that adds the file; the test skips when the checkout has no history for it."""
    rc, out = git("log", "--diff-filter=A", "--format=%H", "--", rel)
    lines = [x for x in out.splitlines() if x.strip()]
    if rc != 0 or not lines:
        pytest.skip("no git history for " + rel)
    return lines[-1]


def oldest_commit_with_text(text: str, rel: str) -> str:
    rc, out = git("log", "-S" + text, "--format=%H", "--", rel)
    lines = [x for x in out.splitlines() if x.strip()]
    if rc != 0 or not lines:
        pytest.skip("no git history that introduces the text " + repr(text) + " into " + rel)
    return lines[-1]


def is_ancestor(a: str, b: str) -> bool:
    """a is an ancestor of b (or the same commit)."""
    return git("merge-base", "--is-ancestor", a, b)[0] == 0


def before(a: str, b: str) -> bool:
    """a is a strict ancestor of b."""
    return a != b and is_ancestor(a, b)


# ------------------------------------------------------------------ the prior table and the classes S, S2 (0.2 with A1, A3)
@functools.lru_cache(maxsize=None)
def table() -> pd.DataFrame:
    need(THIN / "prior_table.csv")
    return pd.read_csv(THIN / "prior_table.csv", float_precision="round_trip", keep_default_na=False, na_values=[""],
                       dtype={"name": str, "sources": str, "j1_parse": str, "j2_parse": str, "reason": str, "reason_any": str})


def per_model(tab: pd.DataFrame, j: str) -> dict:
    """One model's answers as arrays; an answer that could not be parsed counts as `sheet` false, a missing confidence counts as 0."""
    parsed = ~tab[j + "_parse"].astype(str).str.strip().eq("unparsable").to_numpy()
    return {"sheet": as_bool(tab[j + "_sheet"]) & parsed, "air": as_bool(tab[j + "_air_under"]) & parsed, "typ": tab[j + "_thk_typ"].to_numpy(float),
            "high": tab[j + "_thk_high"].to_numpy(float), "dim": tab[j + "_dim_mm"].to_numpy(float), "hgt": tab[j + "_height_mm"].to_numpy(float),
            "conf": np.nan_to_num(tab[j + "_confidence"].to_numpy(float), nan=0.0)}


def classify(tab: pd.DataFrame, flat: bool = False, confidence: bool = True, ratio_as_quotient: bool = False):
    """(in the class, t, H, L) per row of the table.  Both models: `sheet` true; air: `air_under` true by both (class S) or, with flat=True (class S2 of A3), `air_under` true by both OR
    thickness_mm.high at most 4 mm by both (a missing high does not satisfy it); the three numbers (typical thickness, piece length, piece height) finite and above 0 in both; both typical
    thicknesses at most 8 mm; the two typical thicknesses less than a factor of 2 apart; with `confidence` (A1) both confidences at least 0.8.  t, H, L = geometric means of the two models."""
    a, b = per_model(tab, "j1"), per_model(tab, "j2")
    with np.errstate(invalid="ignore", divide="ignore"):
        ok = a["sheet"] & b["sheet"]
        both_air = a["air"] & b["air"]
        ok = ok & ((both_air | ((a["high"] <= 4.0) & (b["high"] <= 4.0))) if flat else both_air)
        for m in (a, b):
            for k in ("typ", "dim", "hgt"):
                ok = ok & np.isfinite(m[k]) & (m[k] > 0)
            ok = ok & (m["typ"] <= 8.0)
        lo, hi = np.minimum(a["typ"], b["typ"]), np.maximum(a["typ"], b["typ"])
        ok = ok & ((hi / lo < 2.0) if ratio_as_quotient else (hi < 2.0 * lo))
        if confidence:
            ok = ok & (a["conf"] >= 0.8) & (b["conf"] >= 0.8)
        t, H, L = np.sqrt(a["typ"] * b["typ"]), np.sqrt(a["hgt"] * b["hgt"]), np.sqrt(a["dim"] * b["dim"])
    return ok, t, H, L


@functools.lru_cache(maxsize=None)
def members(flat: bool) -> dict:
    """{name: (t, H, L)} of the names in S (flat False) or S2 (flat True); the name is matched as written, white space stripped."""
    tab = table()
    ok, t, H, L = classify(tab, flat=flat)
    return {str(n).strip(): (float(t[i]), float(H[i]), float(L[i])) for i, n in enumerate(tab["name"]) if ok[i]}


# ------------------------------------------------------------------ the rows: G (true masks, true names)
@functools.lru_cache(maxsize=None)
def g_all() -> pd.DataFrame:
    """The usable rows of stage 1's loader outside HOLD: scored, one ground-truth owner (n_gt = 1), finite stock and true volume, true volume above 1 mL; the HOLD rows are dropped in the read."""
    need(S3 / "rows_slim3.csv.gz")
    d = (pd.read_csv(S3 / "rows_slim3.csv.gz", low_memory=False, float_precision="round_trip", keep_default_na=False, na_values=[""],
                     dtype={"scene": str, "family": str, "category": str, "name": str, "recipe": str, "celltag": str, "set": str, "capture": str, "sensor": str})
         .pipe(lambda x: x[x["hold"].astype(int) == 0]))
    ok = (as_bool(d["scored"]) & np.isfinite(d["geom_vol_ml"].astype(float)) & np.isfinite(d["true_vol_ml"].astype(float)) & (d["true_vol_ml"].astype(float) > 1.0)
          & (pd.to_numeric(d["n_gt"], errors="coerce") == 1).to_numpy())
    return d[ok].reset_index(drop=True)


def blend_c1(vp, vc):
    """C1 = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(V_carve, 1))."""
    with np.errstate(invalid="ignore"):
        return np.exp(0.75 * np.log(np.maximum(np.asarray(vp, float), 1.0)) + 0.25 * np.log(np.maximum(np.asarray(vc, float), 1.0)))


def make_frame(df: pd.DataFrame, **cols) -> pd.DataFrame:
    return pd.DataFrame({k: np.asarray(v) for k, v in cols.items()}, index=range(len(df)))


@functools.lru_cache(maxsize=None)
def g_cell(key: str) -> pd.DataFrame:
    d = g_all()
    if key == "G/val":
        m = (d["celltag"] == "C_T2_ip").to_numpy()
    else:
        sensor = key.split("/")[1]
        m = (d["set"].isin(["A", "B"]) & (d["capture"] == "T2") & (d["sensor"] == sensor)).to_numpy()
    d = d[m].reset_index(drop=True)
    vp, vc = d["dual_v_plane"].to_numpy(float), d["dual_v_carve"].to_numpy(float)
    names = [str(x).strip() for x in d["name"]]
    return make_frame(d, scene=d["scene"].astype(str), family=d["family"].astype(str), name=names, true_name=names, area=d["f_footprint_cm2"].astype(float), height=d["height_med_mm"].astype(float),
                      vg=d["true_vol_ml"].astype(float), found=np.ones(len(d), bool), R0=d["geom_vol_ml"].astype(float), C2=vp, C1=blend_c1(vp, vc))


# ------------------------------------------------------------------ the rows: K (the chain's masks and names)
@functools.lru_cache(maxsize=None)
def k_rows() -> pd.DataFrame:
    """The scored items outside HOLD of the three roots (HOLD dropped in the read), each found item joined by (root, scene, chain item) to the chain row of its tv file for the chain's name."""
    need(S2 / "rows_chain.csv.gz", *[S2 / f for f in TV_FILE.values()])
    rows = (pd.read_csv(S2 / "rows_chain.csv.gz", low_memory=False, float_precision="round_trip", keep_default_na=False, na_values=[""],
                        dtype={"scene": str, "family": str, "root": str, "true_name": str, "gate_path": str, "id_why": str})
            .pipe(lambda x: x[x["hold"].astype(int) == 0]).reset_index(drop=True))
    rows["true_name"] = rows["true_name"].fillna("")
    rows["row_item_key"] = rows["row_item"].astype("Int64")
    wanted = {(str(r), str(sc), int(i)) for r, sc, i in zip(rows["root"], rows["scene"], rows["row_item_key"]) if pd.notna(i)}           # the chain items of the rows kept above, nothing else
    cols = ["scene", "chain_item_id", "item_name", "footprint_cm2", "height_med_mm", "v_stock", "v_carve", "v_plane"]
    tv = pd.concat([pd.read_csv(S2 / f, low_memory=False, float_precision="round_trip", keep_default_na=False, na_values=[""], dtype={"scene": str, "item_name": str})[cols].assign(root=root)
                    .pipe(lambda x, r=root: x[[(r, str(sc), int(c)) in wanted for sc, c in zip(x["scene"], x["chain_item_id"])]]) for root, f in TV_FILE.items()], ignore_index=True)
    tv = tv.rename(columns={"footprint_cm2": "tv_footprint_cm2", "height_med_mm": "tv_height_med_mm", "v_stock": "tv_v_stock", "v_carve": "tv_v_carve", "v_plane": "tv_v_plane"})
    tv["chain_item_id"] = tv["chain_item_id"].astype("Int64")
    out = rows.merge(tv, how="left", left_on=["root", "scene", "row_item_key"], right_on=["root", "scene", "chain_item_id"], validate="many_to_one")
    assert len(out) == len(rows)
    found = (out["found"].astype(int) == 1).to_numpy()
    assert out.loc[found, "item_name"].notna().all(), "a found item has no chain row"
    return out


@functools.lru_cache(maxsize=None)
def k_cell(key: str) -> pd.DataFrame:
    r = k_rows()
    d = r[r["root"] == K_ROOT[key]].reset_index(drop=True)
    found = (d["found"].astype(int) == 1).to_numpy()
    vs, vc, vp = d["v_stock"].to_numpy(float), d["v_carve"].to_numpy(float), d["v_plane"].to_numpy(float)
    zero = np.zeros(len(d))                                                    # a missed item has volume 0 in every arm
    names = np.where(found, d["item_name"].fillna("").astype(str).str.strip(), "")
    return make_frame(d, scene=d["scene"].astype(str), family=d["family"].astype(str), name=names, true_name=d["true_name"].astype(str).str.strip(),
                      area=np.where(found, d["tv_footprint_cm2"].astype(float), np.nan), height=np.where(found, d["tv_height_med_mm"].astype(float), np.nan), vg=d["V_g"].astype(float),
                      found=found, R0=np.where(found, vs, zero), C2=np.where(found, vp, zero), C1=np.where(found, blend_c1(vp, vc), zero))


@functools.lru_cache(maxsize=None)
def k_nonrow_val() -> pd.DataFrame:
    """The kept chain items of the validation plates that are no row (only the validation root is read)."""
    need(S2 / "rows_chain_nonrow.csv.gz")
    return (pd.read_csv(S2 / "rows_chain_nonrow.csv.gz", low_memory=False, float_precision="round_trip", keep_default_na=False, na_values=[""], dtype={"scene": str, "root": str, "item_name": str})
            .pipe(lambda x: x[x["root"] == "val"]).reset_index(drop=True))


def cell_frame(cell: str) -> pd.DataFrame:
    return g_cell(cell) if cell.startswith("G/") else k_cell(cell)


# ------------------------------------------------------------------ the arm T(X) = min(V_X, A t / 10) (0.3)
def lookup(names, mem: dict):
    """(t, H, L) per name: the class numbers of a name in the class, NaN for a name that is in no class (a name that is not in the table included)."""
    n = len(names)
    t, H, L = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i, nm in enumerate(names):
        hit = mem.get(str(nm).strip())
        if hit is not None:
            t[i], H[i], L[i] = hit
    return t, H, L


def thin_volumes(vx, area, height, names, mem: dict) -> np.ndarray:
    """min(V_X, A t / 10) for an item whose name is in the class, h <= H and A <= L^2 / 100 (A in cm^2, t, h, H, L in mm; plain <=); every other item, and an item with no footprint or height, keeps V_X."""
    vx, area, height = np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float)
    t, H, L = lookup(names, mem)
    with np.errstate(invalid="ignore"):
        cap = area * t / 10.0
        use = np.isfinite(t) & np.isfinite(cap) & (height <= H) & (area <= L ** 2 / 100.0)
    return np.where(use, np.minimum(vx, cap), vx)


@functools.lru_cache(maxsize=None)
def cell_arms(cell: str) -> dict:
    fr = cell_frame(cell)
    out = {a: fr[a].to_numpy(float) for a in BASES}
    for spec, flat in (("T", False), ("T2", True)):
        for x in ("C1", "C2"):
            out[spec + "_" + x] = thin_volumes(fr[x].to_numpy(float), fr["area"], fr["height"], fr["name"], members(flat))
    return out


def base_of(arm: str) -> str:
    return arm.rsplit("_", 1)[1]


@functools.lru_cache(maxsize=None)
def stats(arm: str, cell: str) -> dict:
    """The comparison of the arm with its base arm on one cell: all items (found and missed) and the affected items (the volume differs from the base arm's)."""
    fr, v = cell_frame(cell), cell_arms(cell)
    vx, vt = v[base_of(arm)], v[arm]
    vg = fr["vg"].to_numpy(float)
    ex, et = ape(vx, vg), ape(vt, vg)
    aff = vt != vx
    n = len(fr)
    r = {"n": n, "n_found": int(fr["found"].sum()), "n_affected": int(aff.sum()), "share_affected": float(aff.sum()) / n, "med_x": float(np.median(ex)), "med_t": float(np.median(et)),
         "mean_x": float(np.mean(ex)), "mean_t": float(np.mean(et)), "aff_med_x": median_or_nan(ex[aff]), "aff_med_t": median_or_nan(et[aff]), "aff_mean_x": mean_or_nan(ex[aff]),
         "aff_mean_t": mean_or_nan(et[aff]), "n_worse10": int(((et - ex)[aff] > 10.0 + TOL).sum())}
    r["aff_diff"] = r["aff_med_t"] - r["aff_med_x"] if aff.any() else float("nan")
    return r


# ------------------------------------------------------------------ the cluster draws and the interval of condition 1 (2.4)
def fit_labels(set_key: str, kind: str) -> np.ndarray:
    """The cluster labels of ALL FIT rows of the set: G = every usable row of the sets A and B (captures T0 and T2, both sensors); K = every scored item outside HOLD of the roots main and v3b_nom."""
    if set_key == "G":
        d = g_all()
        d = d[d["set"].isin(["A", "B"])]
        return d["scene" if kind == "scene" else "family"].astype(str).to_numpy()
    r = k_rows()
    r = r[r["root"].isin(["main", "v3b_nom"])]
    return r["scene" if kind == "scene" else "family"].astype(str).to_numpy()


@functools.lru_cache(maxsize=None)
def draws(set_key: str, kind: str):
    """(sorted distinct labels, weights): picks = default_rng(seed).integers(0, n, (B, n)) over the n labels, the weight of cluster j in replicate b = bincount(picks[b], minlength=n)[j]; ONE draw per set and kind."""
    labels = sorted(set(map(str, fit_labels(set_key, kind))))
    n = len(labels)
    picks = np.random.default_rng(SEED_SCENE if kind == "scene" else SEED_FAMILY).integers(0, n, (B, n))
    w = np.empty((B, n), dtype=np.int32)
    for b in range(B):
        w[b] = np.bincount(picks[b], minlength=n)
    return {lab: i for i, lab in enumerate(labels)}, w


@functools.lru_cache(maxsize=None)
def interval(arm: str, cell: str, kind: str) -> tuple:
    """(lo, hi, number of replicates without an affected item): the 2.5 and 97.5 percentiles of (median APE of the arm - median APE of the base arm) over the affected items of the cell, replicate
    by replicate, an affected item repeated by the weight of its cluster; a replicate without an affected item has no median and is left out."""
    fr, v = cell_frame(cell), cell_arms(cell)
    vx, vt = v[base_of(arm)], v[arm]
    aff = vt != vx
    if not aff.any():
        return float("nan"), float("nan"), 0
    vg = fr["vg"].to_numpy(float)[aff]
    ax, at = ape(vx[aff], vg), ape(vt[aff], vg)
    pos, w = draws(cell[0], kind)
    idx = np.array([pos[str(s)] for s in fr["scene" if kind == "scene" else "family"].to_numpy()[aff]], int)
    wa = w[:, idx]
    d = np.full(wa.shape[0], np.nan)
    for b in range(wa.shape[0]):
        if wa[b].any():
            d[b] = np.median(np.repeat(at, wa[b])) - np.median(np.repeat(ax, wa[b]))
    n_nan = int(np.isnan(d).sum())
    d = d[np.isfinite(d)]
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(lo), float(hi), n_nan


# ------------------------------------------------------------------ per-plate totals of the validation plates (0.5, 2.4)
def plate_stats(scene, v, vg) -> dict:
    """Per plate (scene) the total APE 100 |sum V / sum V_g - 1| and the signed total error 100 (sum V / sum V_g - 1); over the plates: median APE, mean APE, median signed, number of plates."""
    g = pd.DataFrame({"s": np.asarray(scene).astype(str), "v": np.asarray(v, float), "g": np.asarray(vg, float)}).groupby("s", sort=True)[["v", "g"]].sum()
    ratio = g["v"].to_numpy() / g["g"].to_numpy() - 1.0
    return {"med": float(np.median(100.0 * np.abs(ratio))), "mean": float(np.mean(100.0 * np.abs(ratio))), "signed": float(np.median(100.0 * ratio)), "n": int(len(g))}


@functools.lru_cache(maxsize=None)
def val_numbers(side: str) -> dict:
    """{arm: numbers} for the base arms and the four arms on the validation plates: median item APE, and the per-plate totals (median APE, mean APE, median signed, number of plates), the number of
    affected items and, for K, of affected extras.  G: the plate total over the scored items of the plate.  K: over ALL kept chain items of the plate: the rows of the found items (a missed one adds 0)
    and the kept chain items that are no row, each extra with its own volume under the arm (capped by its own name, footprint and height), against the sum of the true volumes of the plate's scored items."""
    cell = side + "/val"
    fr, v = cell_frame(cell), cell_arms(cell)
    vg = fr["vg"].to_numpy(float)
    out = {}
    if side == "G":
        for a, x in v.items():
            ps = plate_stats(fr["scene"], x, vg)
            out[a] = {"med_item": float(np.median(ape(x, vg))), "med_plate": ps["med"], "mean_plate": ps["mean"], "signed_plate": ps["signed"], "n_plates": ps["n"], "n_extras_affected": 0}
        return out
    non = k_nonrow_val()
    assert non["scene"].astype(str).isin(set(fr["scene"])).all()
    nv = {"R0": non["v_stock"].to_numpy(float), "C2": non["v_plane"].to_numpy(float), "C1": blend_c1(non["v_plane"], non["v_carve"])}
    scenes = np.concatenate([fr["scene"].to_numpy(), non["scene"].astype(str).to_numpy()])
    truth = np.concatenate([vg, np.zeros(len(non))])
    for a, x in v.items():
        if a in nv:
            ex, n_aff = nv[a], 0
        else:
            spec, base = a.rsplit("_", 1)
            ex = thin_volumes(nv[base], non["footprint_cm2"], non["height_med_mm"], non["item_name"].fillna("").astype(str).tolist(), members(spec == "T2"))
            n_aff = int(len(set(non["scene"].astype(str).to_numpy()[ex != nv[base]])))                # the record counts the plates that hold an affected extra
        ps = plate_stats(scenes, np.concatenate([x, ex]), truth)
        out[a] = {"med_item": float(np.median(ape(x, vg))), "med_plate": ps["med"], "mean_plate": ps["mean"], "signed_plate": ps["signed"], "n_plates": ps["n"], "n_extras_affected": n_aff}
    return out


# ------------------------------------------------------------------ 1. the classes
def test_data_class_S_and_S2_from_the_per_model_columns_of_the_frozen_table():
    tab = table()
    assert tab["name"].is_unique and (tab["name"] == tab["name"].str.strip()).all()                  # "as written, white space stripped" is unambiguous
    s_ok, t, H, L = classify(tab, flat=False)
    s2_ok, t2, H2, L2 = classify(tab, flat=True)
    assert set(tab["name"][s_ok]) == S_NAMES                                                       # S (0.2 with A1): exactly four names, all given by the chain only
    assert set(tab["name"][s2_ok]) == S_NAMES | {CHIPS}                                            # S2 (A3): S plus tortilla chips
    assert np.array_equal(s_ok, as_bool(tab["in_S"]))                                              # S equals the table's in_S column on every one of the names
    assert len(tab) == 271
    # the factor-of-2 condition does not sit on a rounding edge: written as a quotient it gives the same classes
    assert np.array_equal(s_ok, classify(tab, flat=False, ratio_as_quotient=True)[0]) and np.array_equal(s2_ok, classify(tab, flat=True, ratio_as_quotient=True)[0])
    # the class of 0.2 without the confidence condition (the read-out T_any) equals the table's in_S_any column
    assert np.array_equal(classify(tab, flat=False, confidence=False)[0], as_bool(tab["in_S_any"]))
    for col, mine in (("t_mm", t), ("H_mm", H), ("L_mm", L)):
        for i in np.flatnonzero(s_ok):
            assert abs(mine[i] - tab[col].iloc[i]) <= 1e-8 * abs(tab[col].iloc[i]), (tab["name"].iloc[i], col)
    # tortilla chips: the table's own t, H, L are empty (not in S); the numbers of the class S2 are computed from the two models' answers
    i = int(np.flatnonzero((tab["name"] == CHIPS).to_numpy())[0])
    assert tab[["t_mm", "H_mm", "L_mm"]].iloc[i].isna().all() and not as_bool(tab["in_S"])[i] and s2_ok[i]
    assert (tab["j1_thk_typ"].iloc[i], tab["j2_thk_typ"].iloc[i], tab["j1_height_mm"].iloc[i], tab["j2_height_mm"].iloc[i]) == (1.5, 1.4, 8.0, 15.0)     # section A3: 1.5 and 1.4 mm, 8 and 15 mm
    assert (as_bool(tab["j1_air_under"])[i], as_bool(tab["j2_air_under"])[i]) == (False, True) and tab["j1_confidence"].iloc[i] >= 0.8 and tab["j2_confidence"].iloc[i] >= 0.8
    assert tab["j1_thk_high"].iloc[i] <= 4.0 and tab["j2_thk_high"].iloc[i] <= 4.0                  # the flat clause of S2 is what admits it
    assert abs(t2[i] - math.sqrt(1.5 * 1.4)) <= 1e-12 and abs(H2[i] - math.sqrt(8.0 * 15.0)) <= 1e-12 and abs(L2[i] - math.sqrt(tab["j1_dim_mm"].iloc[i] * tab["j2_dim_mm"].iloc[i])) <= 1e-12
    for name, (tt, hh, ll) in members(True).items():                                                # S2's numbers for the S names are S's numbers
        if name in S_NAMES:
            assert members(False)[name] == (tt, hh, ll)


# ------------------------------------------------------------------ 2. arms and affected counts
PINS_AFFECTED = {"T": (0, 0, 5, 3), "T2": (73, 72, 52, 47)}                                         # G/ip, G/v3b, K/ip, K/v3b


def test_data_affected_counts_of_the_four_arms_equal_the_record_and_the_pins():
    score = load_json(THIN / "score4.json")
    for arm in ARMS4:
        for cell in CELLS4 + VAL_CELLS:
            assert stats(arm, cell)["n_affected"] == score["cmp"][arm][cell]["n_affected"], (arm, cell)
        spec = arm.rsplit("_", 1)[0]
        assert tuple(stats(arm, c)["n_affected"] for c in CELLS4) == PINS_AFFECTED[spec], arm
        assert all(stats(arm, c)["n_affected"] == 0 for c in VAL_CELLS), arm                       # no thin sheet is plated on the validation plates
    for arm in ("T2_C1", "T2_C2"):                                                                  # affected items that are chips by truth, K
        fr = {c: cell_frame(c) for c in ("K/ip", "K/v3b")}
        got = []
        for c in ("K/ip", "K/v3b"):
            v = cell_arms(c)
            aff = v[arm] != v[base_of(arm)]
            got.append((int((fr[c]["true_name"].to_numpy()[aff] == CHIPS).sum()), int(aff.sum())))
            assert score["cmp"][arm][c]["n_affected_chips_by_truth"] == got[-1][0], (arm, c)
            assert score["cmp"][arm][c]["n_affected_not_chips"] == got[-1][1] - got[-1][0], (arm, c)
        assert got == [(50, 52), (46, 47)], arm


# ------------------------------------------------------------------ 3. medians and means
CMP_KEYS = ("n", "n_found", "n_affected", "share_affected", "med_x", "med_t", "mean_x", "mean_t", "aff_med_x", "aff_med_t", "aff_mean_x", "aff_mean_t", "aff_diff", "n_worse10")


def test_data_medians_and_means_over_all_items_and_over_the_affected_items_equal_the_record():
    score = load_json(THIN / "score4.json")
    for arm in ARMS4:
        for cell in CELLS4 + VAL_CELLS:
            mine, rec = stats(arm, cell), score["cmp"][arm][cell]
            for k in CMP_KEYS:
                assert same(mine[k], rec[k]), (arm, cell, k, mine[k], rec[k])
    for cell in CELLS4 + VAL_CELLS:                                                                 # the cells' sizes
        rec = score["cells"][cell]
        fr = cell_frame(cell)
        assert (rec["n"], rec["n_found"], rec["plates"], rec["families"]) == (len(fr), int(fr["found"].sum()), fr["scene"].nunique(), fr["family"].nunique()), cell


def test_data_median_ape_of_the_chips_equals_the_record():
    score = load_json(THIN / "score4.json")
    for cell in CELLS4:
        fr, v = cell_frame(cell), cell_arms(cell)
        chips = (fr["true_name"] == CHIPS).to_numpy()
        rec = score["chips"][cell]
        assert (rec["n_chips"], rec["n_found"]) == (int(chips.sum()), int(fr["found"].to_numpy()[chips].sum())), cell
        for arm in BASES + ARMS4:
            mine = float(np.median(ape(v[arm][chips], fr["vg"].to_numpy(float)[chips])))
            assert same(mine, rec["median_ape"][arm]), (cell, arm, mine, rec["median_ape"][arm])
    # with the true names (G) the chips keep their volume under T (no true name is in S) and change it under T2
    for cell in ("G/ip", "G/v3b"):
        fr, v = cell_frame(cell), cell_arms(cell)
        chips = (fr["true_name"] == CHIPS).to_numpy()
        assert (v["T_C2"][chips] == v["C2"][chips]).all() and (v["T2_C2"][chips] != v["C2"][chips]).any()


def test_data_cells_table_equals_the_recomputation_and_the_score_record():
    need(THIN / "cells4.csv")
    score = load_json(THIN / "score4.json")
    csv = pd.read_csv(THIN / "cells4.csv", dtype={"arm": str, "base": str, "cell": str})
    assert len(csv) == sum(len(per) for per in score["cmp"].values()) and not csv.duplicated(["arm", "cell"]).any()
    for arm in ARMS4:
        for cell in CELLS4 + VAL_CELLS:
            row = csv[(csv["arm"] == arm) & (csv["cell"] == cell)]
            assert len(row) == 1 and row["base"].iloc[0] == base_of(arm), (arm, cell)
            for k in CMP_KEYS:
                assert same(row[k].iloc[0], stats(arm, cell)[k]) and same(row[k].iloc[0], score["cmp"][arm][cell][k]), (arm, cell, k)


def test_data_validation_per_plate_totals_equal_the_record_and_the_plate_table():
    score = load_json(THIN / "score4.json")
    need(THIN / "plates4_K_val.csv")
    csv = pd.read_csv(THIN / "plates4_K_val.csv", dtype={"group": str, "arm": str, "cell": str})
    allg = csv[(csv["group"] == "all") & (csv["cell"] == "K/val")]
    assert len(k_nonrow_val()) == score["counts"]["nonrow_val"] == 10                                    # the kept chain items of the validation plates that are no row
    for arm in BASES + ARMS4:
        g, rec = val_numbers("G")[arm], score["plates"]["G/val"][arm]
        assert rec["n_plates"] == g["n_plates"] == 95, arm
        assert same(rec["med_plate"], g["med_plate"]) and same(rec["mean_plate"], g["mean_plate"]) and same(rec["signed_plate"], g["signed_plate"]), arm
        k, row = val_numbers("K")[arm], allg[allg["arm"] == arm]
        assert len(row) == 1 and int(row["n_plates"].iloc[0]) == k["n_plates"] == 95, arm
        assert same(row["median_ape"].iloc[0], k["med_plate"]) and same(row["mean_ape"].iloc[0], k["mean_plate"]) and same(row["median_signed"].iloc[0], k["signed_plate"]), arm


def binding_counts(arm: str, cell: str) -> dict:
    """How often each size condition keeps an item whose name is in the class on the measured volume (0.7): in the class and failing only the height condition, only the area condition, both, passing both
    (then capped when A t / 10 is below V_X, else unchanged)."""
    fr, v = cell_frame(cell), cell_arms(cell)
    t, H, L = lookup(fr["name"].tolist(), members(arm.startswith("T2")))
    vx, area, height = v[base_of(arm)], fr["area"].to_numpy(float), fr["height"].to_numpy(float)
    with np.errstate(invalid="ignore"):
        cls, h_ok, a_ok, cap = np.isfinite(t), height <= H, area <= L ** 2 / 100.0, area * t / 10.0
        both = cls & h_ok & a_ok
        return {"in_class": int(cls.sum()), "fail_height_only": int((cls & ~h_ok & a_ok).sum()), "fail_area_only": int((cls & h_ok & ~a_ok).sum()), "fail_both": int((cls & ~h_ok & ~a_ok).sum()),
                "pass_both": int(both.sum()), "pass_both_capped": int((both & (cap < vx)).sum()), "pass_both_cap_not_below_v": int((both & ~(cap < vx)).sum())}


def test_data_size_conditions_bind_as_the_record_says():
    score = load_json(THIN / "score4.json")
    for arm in ARMS4:
        for cell in CELLS4 + VAL_CELLS:
            assert binding_counts(arm, cell) == score["binds"][arm][cell], (arm, cell)
    # what the data show (so that a reading of a condition that the data cannot check is known): T2 on G/ip has 75 chips in the class, two of them taller than the class height, none too wide
    b = binding_counts("T2_C1", "G/ip")
    assert (b["in_class"], b["fail_height_only"], b["fail_area_only"], b["fail_both"], b["pass_both"]) == (75, 2, 0, 0, 73)
    assert all(binding_counts(a, c)["fail_area_only"] + binding_counts(a, c)["fail_both"] == 0 for a in ARMS4 for c in CELLS4 + VAL_CELLS)      # the area condition never binds on these cells


def test_data_affected_tables_by_family_and_by_name_equal_the_recomputation():
    need(THIN / "affected4_family.csv", THIN / "affected4_names_K.csv")
    fam = pd.read_csv(THIN / "affected4_family.csv", dtype={"arm": str, "cell": str, "family": str}, keep_default_na=False, na_values=[""])
    nam = pd.read_csv(THIN / "affected4_names_K.csv", dtype={"arm": str, "cell": str, "name": str, "true_name": str}, keep_default_na=False, na_values=[""])
    for arm in ARMS4:
        for cell in CELLS4 + VAL_CELLS:
            fr, v = cell_frame(cell), cell_arms(cell)
            aff = v[arm] != v[base_of(arm)]
            got_f, got_n = fam[(fam["arm"] == arm) & (fam["cell"] == cell)], nam[(nam["arm"] == arm) & (nam["cell"] == cell)]
            if not aff.any():
                assert got_f.empty and got_n.empty, (arm, cell)
                continue
            vg = fr["vg"].to_numpy(float)[aff]
            sub = pd.DataFrame({"family": fr["family"].to_numpy()[aff], "name": fr["name"].to_numpy()[aff], "true_name": fr["true_name"].to_numpy()[aff],
                                "ex": ape(v[base_of(arm)][aff], vg), "et": ape(v[arm][aff], vg)})
            g = sub.groupby("family").agg(n=("ex", "size"), mx=("ex", "median"), mt=("et", "median"), ax=("ex", "mean"), at=("et", "mean"))
            assert set(got_f["family"]) == set(g.index) and len(got_f) == len(g), (arm, cell)
            for _, r in got_f.iterrows():
                m = g.loc[r["family"]]
                assert int(r["n_affected"]) == int(m["n"]) and same(r["med_ape_x"], m["mx"]) and same(r["med_ape_t"], m["mt"]) and same(r["mean_ape_x"], m["ax"]) and same(r["mean_ape_t"], m["at"]), (arm, cell, "family")
            if cell.startswith("K"):                                                                                   # by the chain's name and the matched truth's name
                in_true = np.isfinite(lookup(sub["true_name"].tolist(), members(arm.startswith("T2")))[0])
                gn = sub.assign(true_in_class=in_true).groupby(["name", "true_name", "true_in_class"]).agg(n=("ex", "size"), mx=("ex", "median"), mt=("et", "median"))
                assert len(got_n) == len(gn), (arm, cell)
                for _, r in got_n.iterrows():
                    m = gn.loc[(r["name"], r["true_name"], as_bool(pd.Series([r["true_in_class"]]))[0])]
                    assert int(r["n_affected"]) == int(m["n"]) and same(r["med_ape_x"], m["mx"]) and same(r["med_ape_t"], m["mt"]), (arm, cell, "name")


def test_data_arm_volumes_equal_the_committed_rows_item_by_item():
    need(THIN / "rows_thin.csv.gz")
    tokens = hold_tokens()
    rt = (pd.read_csv(THIN / "rows_thin.csv.gz", low_memory=False, float_precision="round_trip", keep_default_na=False, na_values=[""], dtype={"scene": str, "family": str, "name": str, "true_name": str, "cell": str})
          .pipe(lambda x: x[~x["family"].map(norm_family).isin(tokens)]))
    for cell in CELLS4 + VAL_CELLS:
        sub = rt[rt["cell"] == cell].reset_index(drop=True)
        fr, v = cell_frame(cell), cell_arms(cell)
        assert len(sub) == len(fr), cell
        assert (sub["scene"].to_numpy() == fr["scene"].to_numpy()).all() and (sub["name"].fillna("").to_numpy() == fr["name"].to_numpy()).all(), cell
        assert np.allclose(sub["vt"].to_numpy(float), fr["vg"].to_numpy(float), rtol=1e-12, atol=0), cell
        for col, mine in (("area", fr["area"]), ("height", fr["height"])):                                          # the footprint and height of the chain row (K: taken here from the tv file)
            assert np.allclose(sub[col].to_numpy(float), mine.to_numpy(float), rtol=1e-12, atol=0, equal_nan=True), (cell, col)
        for arm in BASES + ARMS4:
            assert np.allclose(sub[arm].to_numpy(float), v[arm], rtol=1e-9, atol=1e-12), (cell, arm)
        for arm in ARMS4:
            assert np.array_equal(sub["aff_" + arm].astype(bool).to_numpy(), v[arm] != v[base_of(arm)]), (cell, arm)


# ------------------------------------------------------------------ 4. the three conditions of 0.6
def rederive_rule(arm: str) -> dict:
    """The rule of 0.6 for one arm from this file's own numbers.  Cond. 1: in each of the four cells at least 20 affected items, the arm's median APE on them lower than the base's, and the upper end of the
    scene-clustered interval of the difference below 0 (strict).  Cond. 2: all FIT items of each cell, median and mean not larger (tolerance 1e-9); validation G and K: the median item APE and the median
    per-plate total APE not worse than the base's by more than 0.25 point.  Cond. 3: on the affected items of K/ip and K/v3b the share more than 10 points worse is at most 0.25 + 1e-9."""
    x = base_of(arm)
    c1, c2, c3 = {}, {"cells": {}, "val": {}}, {}
    for cell in CELLS4:
        s = stats(arm, cell)
        hi = interval(arm, cell, "scene")[1]
        c1[cell] = bool(s["n_affected"] >= 20 and s["aff_med_t"] < s["aff_med_x"] and hi < 0)
        c2["cells"][cell] = bool(s["med_t"] <= s["med_x"] + TOL and s["mean_t"] <= s["mean_x"] + TOL)
    for side in ("G", "K"):
        vn = val_numbers(side)
        c2["val"][side] = bool(vn[arm]["med_item"] - vn[x]["med_item"] <= 0.25 + TOL and vn[arm]["med_plate"] - vn[x]["med_plate"] <= 0.25 + TOL)
    for cell in ("K/ip", "K/v3b"):
        s = stats(arm, cell)
        share = s["n_worse10"] / s["n_affected"] if s["n_affected"] else 0.0                       # no affected item: the share is 0 and the condition passes vacuously
        c3[cell] = bool(share <= 0.25 + TOL)
    p1, p2, p3 = all(c1.values()), all(c2["cells"].values()) and all(c2["val"].values()), all(c3.values())
    return {"c1": c1, "c2": c2, "c3": c3, "pass": {"1": p1, "2": p2, "3": p3}, "failing": [k for k, p in (("1", p1), ("2", p2), ("3", p3)) if not p], "holds": p1 and p2 and p3}


def test_data_the_three_conditions_of_the_rule_and_the_intervals_equal_the_record():
    score, dec = load_json(THIN / "score4.json"), load_json(THIN / "decision4.json")
    for arm in ARMS4:
        for cell in CELLS4:                                                                         # the percentile intervals, scene clusters (decide) and family clusters (read-out)
            rec = score["cmp"][arm][cell]
            for kind in ("scene", "family"):
                lo, hi, n_nan = interval(arm, cell, kind)
                assert same(lo, rec["aff_diff_%s_lo" % kind]) and same(hi, rec["aff_diff_%s_hi" % kind]), (arm, cell, kind, lo, hi)
                assert n_nan == rec["nan_draws_%s" % kind], (arm, cell, kind)
        mine, rec = rederive_rule(arm), dec["rules"][arm]
        for cell in CELLS4:
            assert mine["c1"][cell] == rec["cond1"][cell]["pass"], (arm, "cond1", cell)
            assert mine["c2"]["cells"][cell] == rec["cond2"]["cells"][cell]["pass"], (arm, "cond2", cell)
        for side in ("G", "K"):
            assert mine["c2"]["val"][side] == rec["cond2"]["val"][side]["pass"], (arm, "cond2 validation", side)
        for cell in ("K/ip", "K/v3b"):
            assert mine["c3"][cell] == rec["cond3"][cell]["pass"], (arm, "cond3", cell)
        assert (mine["pass"]["1"], mine["pass"]["2"], mine["pass"]["3"]) == (rec["cond1"]["pass"], rec["cond2"]["pass"], rec["cond3"]["pass"]), arm
        assert mine["holds"] == rec["holds"] and mine["failing"] == rec["failing"], (arm, mine["failing"], rec["failing"])
    # the verdicts themselves, as the record reads them: the arms with the class as first declared fail conditions 1 and 3 of 0.6, the arms with the class of A3 meet all three
    assert {a: rederive_rule(a)["failing"] for a in ARMS4} == {"T_C1": ["1", "3"], "T_C2": ["1", "3"], "T2_C1": [], "T2_C2": []}


def test_data_the_numbers_inside_the_decision_record_equal_the_recomputation():
    dec = load_json(THIN / "decision4.json")
    for arm in ARMS4:
        r = dec["rules"][arm]
        for cell in CELLS4:
            s, c = stats(arm, cell), r["cond1"][cell]
            assert (c["n_affected"], same(c["med_x"], s["aff_med_x"]), same(c["med_t"], s["aff_med_t"]), same(c["diff"], s["aff_diff"]), same(c["hi"], interval(arm, cell, "scene")[1])) == (s["n_affected"], True, True, True, True), (arm, cell)
            c = r["cond2"]["cells"][cell]
            assert all(same(c[k], s[k]) for k in ("med_x", "med_t", "mean_x", "mean_t")), (arm, cell)
        for cell in ("K/ip", "K/v3b"):
            s, c = stats(arm, cell), r["cond3"][cell]
            assert (c["n_affected"], c["n_worse"]) == (s["n_affected"], s["n_worse10"]) and same(c["share"], s["n_worse10"] / s["n_affected"] if s["n_affected"] else 0.0), (arm, cell)
        for side in ("G", "K"):
            vn, c = val_numbers(side), r["cond2"]["val"][side]
            x = base_of(arm)
            assert same(c["med_x"], vn[x]["med_item"]) and same(c["med_t"], vn[arm]["med_item"]) and same(c["plate_med_x"], vn[x]["med_plate"]) and same(c["plate_med_t"], vn[arm]["med_plate"]), (arm, side)
    score = load_json(THIN / "score4.json")                                                         # the validation block of the score: item and plate medians, affected counts and extras
    for side in ("G", "K"):
        vn = val_numbers(side)
        for arm in BASES + ARMS4:
            rec = score["val"][arm][side]
            assert same(vn[arm]["med_item"], rec["med_item"]) and same(vn[arm]["med_plate"], rec["med_plate"]), (arm, side, vn[arm], rec["med_item"], rec["med_plate"])
            assert rec["n_items"] == len(cell_frame(side + "/val")) and rec["n_plates"] == vn[arm]["n_plates"], (arm, side)
            assert rec["n_affected"] == (0 if arm in BASES else stats(arm, side + "/val")["n_affected"]), (arm, side)
            if side == "K":
                assert rec["n_affected_extras"] == vn[arm]["n_extras_affected"], arm


# ------------------------------------------------------------------ 5. stage 2's five conditions (A2): the headline pin
def test_data_stage2_conditions_headline_pin_of_the_decision_record():
    dec = load_json(THIN / "decision4.json")
    sc = dec["stage2_conditions"]
    c1 = sc["T2_C1"]["cond1"]
    assert round(c1["hi"], 3) == -0.048 and round(c1["margin"], 3) == 0.048 and c1["pass"] and c1["hi"] < 0              # the family-clustered upper end, 0.048 point below 0
    assert abs(c1["margin"] + c1["hi"]) <= 1e-12                                                                         # the margin is the distance of the upper end below 0
    passed = [sc["T2_C1"]["cond%d" % i]["pass"] if isinstance(sc["T2_C1"]["cond%d" % i], dict) else sc["T2_C1"]["cond%d" % i] for i in range(1, 6)]
    assert sc["T2_C1"]["holds"] is True and sc["T2_C1"]["failing"] == [] and passed == [True] * 5                       # all five conditions of stage 2
    assert sc["T_C1"]["failing"] == [1] and sc["T_C1"]["holds"] is False
    assert sc["T_C2"]["failing"] == [3, 5] and sc["T2_C2"]["failing"] == [3, 5]
    assert sc["T_C2"]["holds"] is False and sc["T2_C2"]["holds"] is False
    for arm in ARMS4:                                                                                                    # the offer: holds by 0.6 AND meets the five conditions
        a = dec["arms"][arm]
        assert a["meets_stage2_five"] == sc[arm]["holds"] and a["failing_stage2"] == sc[arm]["failing"] and a["holds_0_6"] == dec["rules"][arm]["holds"], arm
        assert a["offered_as_primary_before_hold"] == (a["holds_0_6"] and a["meets_stage2_five"]), arm
    assert [a for a in ARMS4 if dec["arms"][a]["offered_as_primary_before_hold"]] == ["T2_C1"]


@functools.lru_cache(maxsize=None)
def family_boot_medians(arm: str, cell: str) -> np.ndarray:
    """Per replicate of K's family draws (seed 20261204, over all FIT rows of both roots): the median APE of the arm over ALL items of the cell, found and missed, each item repeated by the weight of its family."""
    fr, v = cell_frame(cell), cell_arms(cell)
    pos, w = draws("K", "family")
    wc = w[:, np.array([pos[str(f)] for f in fr["family"].to_numpy()], int)]
    e = ape(v[arm], fr["vg"].to_numpy(float))
    return np.array([np.median(np.repeat(e, wc[b])) for b in range(wc.shape[0])])


def stage2_conditions(arm: str) -> dict:
    """The five conditions of stage 2 (docs/FULL_PLATES_CHAIN.md 0.6) for an arm with R0 as the reference, written from that text.  Score of an arm = the larger of its median APEs over the FIT items of K/ip
    and K/v3b (all items, found and missed).  1: score(arm) - score(R0) has a family-clustered percentile interval (B = 10000) with upper end below 0 (strict), the draws shared by the two columns.
    2: validation plates, median item APE of the arm not worse than R0's by more than 1.0 (inclusive, 1e-9).  3: FIT items of 80 mL and above (true volume), median APE not worse by more than 1.0 under
    either sensor model.  4: bias: under each sensor model |signed median| (found items) of the arm not larger than R0's.  5: validation plates, median per-plate total APE over all kept items not worse by more than 1.0."""
    roots = (("main", "K/ip"), ("v3b_nom", "K/v3b"))

    def med(a, cell, mask=None):
        e = ape(cell_arms(cell)[a], cell_frame(cell)["vg"].to_numpy(float))
        return float(np.median(e if mask is None else e[mask]))

    diff = max(med(arm, c) for _, c in roots) - max(med("R0", c) for _, c in roots)
    boot = np.maximum(family_boot_medians(arm, "K/ip"), family_boot_medians(arm, "K/v3b")) - np.maximum(family_boot_medians("R0", "K/ip"), family_boot_medians("R0", "K/v3b"))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    out = {"cond1": {"diff": diff, "lo": float(lo), "hi": float(hi), "pass": bool(hi < 0), "margin": float(-hi)}}
    x, r0 = med(arm, "K/val"), med("R0", "K/val")
    out["cond2"] = {"x": x, "r0": r0, "diff": x - r0, "limit": 1.0, "pass": bool(x - r0 <= 1.0 + TOL), "margin": 1.0 - (x - r0)}
    c3, c4 = {}, {}
    for root, cell in roots:
        fr = cell_frame(cell)
        big = fr["vg"].to_numpy(float) >= 80.0
        x, r0 = med(arm, cell, big), med("R0", cell, big)
        c3[root] = {"x": x, "r0": r0, "diff": x - r0, "limit": 1.0, "pass": bool(x - r0 <= 1.0 + TOL), "margin": 1.0 - (x - r0)}
        found, vg = fr["found"].to_numpy(), fr["vg"].to_numpy(float)
        sx = float(np.median(100.0 * (cell_arms(cell)[arm][found] / vg[found] - 1.0)))
        sr = float(np.median(100.0 * (cell_arms(cell)["R0"][found] / vg[found] - 1.0)))
        c4[root] = {"signed_x": sx, "signed_r0": sr, "abs_x": abs(sx), "abs_r0": abs(sr), "pass": bool(abs(sx) <= abs(sr) + TOL), "margin": abs(sr) - abs(sx)}
    c3["pass"], c3["margin"] = all(c3[r]["pass"] for r, _ in roots), min(c3[r]["margin"] for r, _ in roots)
    c4["pass"], c4["margin"] = all(c4[r]["pass"] for r, _ in roots), min(c4[r]["margin"] for r, _ in roots)
    out["cond3"], out["cond4"] = c3, c4
    vn = val_numbers("K")
    d5 = vn[arm]["med_plate"] - vn["R0"]["med_plate"]
    out["cond5"] = {"x": vn[arm]["med_plate"], "r0": vn["R0"]["med_plate"], "diff": d5, "limit": 1.0, "pass": bool(d5 <= 1.0 + TOL), "margin": 1.0 - d5}
    out["failing"] = [i for i in range(1, 6) if not out["cond%d" % i]["pass"]]
    out["holds"] = not out["failing"]
    return out


def deep_same(mine, rec, ctx):
    """Every key of `mine` is in `rec` with the same value: numbers to 1e-9, booleans and lists exactly."""
    if isinstance(mine, dict):
        for k, v in mine.items():
            assert k in rec, (ctx, k)
            deep_same(v, rec[k], ctx + "/" + str(k))
    elif isinstance(mine, bool) or isinstance(mine, list):
        assert mine == rec, (ctx, mine, rec)
    else:
        assert same(mine, rec), (ctx, mine, rec)


def test_data_stage2_five_conditions_rederived_for_the_four_arms_and_the_base_arms():
    dec, d2 = load_json(THIN / "decision4.json"), load_json(S2 / "decision2.json")
    for arm in ARMS4 + ("C1", "C2"):
        mine = stage2_conditions(arm)
        rec = dec["stage2_conditions"][arm] if arm in ARMS4 else dec["stage2_base_arms"][arm]
        deep_same(mine, rec, arm)                                                                                      # every number, margin and verdict of the A2 block of the decision record
        if arm in ("C1", "C2"):
            deep_same(mine, d2["rules"][arm], "stage2/" + arm)                                                          # and the committed decision of stage 2 itself
    assert {a: stage2_conditions(a)["failing"] for a in ARMS4} == {"T_C1": [1], "T_C2": [3, 5], "T2_C1": [], "T2_C2": [3, 5]}


# ------------------------------------------------------------------ 6. the identity record and the module hash
def test_data_identity_record_passed_on_clean_code_and_precedes_the_score():
    ident = load_json(THIN / "identity4.json")
    assert ident["passed"] is True and ident["code"]["code_dirty"] is False and all(v is True for v in ident["checks"].values())
    rc, out = git("cat-file", "-t", ident["code"]["git_head"])
    if rc != 0:
        pytest.skip("the checkout has no history that holds the commit named by the identity record")
    score_commit = first_commit(THIN_REL + "/score4.json")
    assert is_ancestor(ident["code"]["git_head"], score_commit)                                                         # the code the gate ran on is part of the history of the score


def test_data_records_name_the_sha256_of_the_committed_module():
    need(REPO / MODULE_REL)
    mod = sha256_of(REPO / MODULE_REL)
    for name in ("identity4.json", "score4.json", "decision4.json"):
        rec = load_json(THIN / name)
        keys = [k for k in ("code", "score_code", "identity_code") if k in rec]
        assert keys, name
        for k in keys:
            assert rec[k]["code_sha256"][MODULE_REL] == mod, (name, k)
            assert rec[k]["code_dirty"] is False, (name, k)


# ------------------------------------------------------------------ 7. HOLD absent from the pre-HOLD outputs
def test_data_hold_families_are_absent_from_the_pre_hold_outputs():
    need(THIN / "rows_thin.csv.gz", THIN / "affected4_family.csv", THIN / "cells4.csv", THIN / "affected4_names_K.csv", THIN / "plates4_affected.csv", THIN / "chips4_K.csv")
    names, tokens = hold_units(), hold_tokens()
    assert len(names) == 11 and len(set(names)) == 11
    score = load_json(THIN / "score4.json")
    assert score["counts"]["hold_families"] == names                                                                    # the record names the same eleven units, in the same order
    fam = pd.read_csv(THIN / "rows_thin.csv.gz", usecols=["family"], dtype=str, keep_default_na=False)["family"]
    assert not set(fam.map(norm_family)) & tokens, "a HOLD family occurs in the family column of rows_thin.csv.gz"
    fam2 = pd.read_csv(THIN / "affected4_family.csv", dtype=str, keep_default_na=False)["family"]
    assert not set(fam2.map(norm_family)) & tokens, "a HOLD family occurs in affected4_family.csv"
    for f in ("cells4.csv", "affected4_names_K.csv", "plates4_affected.csv", "chips4_K.csv"):                          # every cell of every file, as a whole label
        d = pd.read_csv(THIN / f, dtype=str, keep_default_na=False)
        cells = set(d.to_numpy().ravel().tolist())
        assert not {norm_family(c) for c in cells} & tokens, "a HOLD family occurs in " + f
    # counts only: the HOLD items of the record are numbers, and the rows add up (every item of the three roots is a FIT item, a HOLD item or a validation item)
    c = score["counts"]
    assert set(c["hold_items"]) == {"main", "v3b_nom"} and all(isinstance(v, int) for v in c["hold_items"].values())
    assert c["rows_all"] == sum(c["fit_items"].values()) + sum(c["hold_items"].values()) + c["val_items"]
    # the cells of rows_thin hold as many items as the record says
    cnt = pd.read_csv(THIN / "rows_thin.csv.gz", usecols=["cell"], dtype=str, keep_default_na=False)["cell"].value_counts()
    for cell, rec in score["cells"].items():
        assert int(cnt[cell]) == rec["n"], cell
    assert set(cnt.index) == set(score["cells"])
    for c in CELLS4 + VAL_CELLS:
        assert score["cells"][c]["n"] == len(cell_frame(c)), c


def test_data_rows_read_here_are_outside_the_sealed_range_and_the_hold_families_and_match_the_record_counts():
    tokens = hold_tokens()
    for name, d in (("G", g_all()), ("K", k_rows())):
        ids = {int(re.fullmatch(r"s?(\d+)", s).group(1)) for s in d["scene"].astype(str)}
        assert not any(996000 <= i <= 997999 for i in ids), name                                          # no scene of the second sealed set
        assert not set(d["family"].map(norm_family)) & tokens, name                                       # the rows kept by hold == 0 hold no family of the HOLD list
    score = load_json(THIN / "score4.json")
    c, k = score["counts"], k_rows()
    for root in ("main", "v3b_nom"):
        d = k[k["root"] == root]
        assert (len(d), d["scene"].nunique()) == (c["fit_items"][root], c["fit_plates"][root]), root
    d = k[k["root"] == "val"]
    assert (len(d), d["scene"].nunique(), d["family"].nunique()) == (c["val_items"], c["val_plates"], c["val_families"])
    assert k[k["root"].isin(["main", "v3b_nom"])]["family"].nunique() == c["fit_families"]
    assert all(v == 0 for v in c["plates_left_out"].values())                                              # no plate left out by stage 2's identity gate: every row of the file is read


def test_data_k_join_returns_the_chain_row_of_each_found_item():
    r = k_rows()
    found = r["found"].astype(int) == 1
    f, m = r[found], r[~found]
    for a, b in (("v_stock", "tv_v_stock"), ("v_carve", "tv_v_carve"), ("footprint_cm2", "tv_footprint_cm2"), ("height_med_mm", "tv_height_med_mm")):
        assert np.array_equal(f[a].to_numpy(float), f[b].to_numpy(float)), a                              # the volumes, footprint and height of the joined chain row are those of the row
    assert np.allclose(f["v_plane"].to_numpy(float), f["tv_v_plane"].to_numpy(float), rtol=1e-9, atol=0)
    assert m["row_item"].isna().all() and m["item_name"].isna().all() and not f["row_item"].isna().any()  # a missed item has no chain item, a found one has


def test_data_missed_items_have_volume_zero_and_ape_100_in_every_arm_and_are_never_affected():
    score = load_json(THIN / "score4.json")
    for cell in CELLS4 + VAL_CELLS:
        fr, v = cell_frame(cell), cell_arms(cell)
        miss = ~fr["found"].to_numpy()
        assert int(miss.sum()) == score["cells"][cell]["n"] - score["cells"][cell]["n_found"] == {"K/ip": 1, "K/v3b": 4}.get(cell, 0), cell
        assert (fr["name"].to_numpy()[miss] == "").all(), cell
        for arm, vol in v.items():
            assert (vol[miss] == 0.0).all(), (cell, arm)
            assert np.array_equal(ape(vol[miss], fr["vg"].to_numpy(float)[miss]), np.full(int(miss.sum()), 100.0)), (cell, arm)
        for arm in ARMS4:
            assert not (v[arm][miss] != v[base_of(arm)][miss]).any(), (cell, arm)


def test_data_base_arms_equal_the_committed_scores_of_stages_1_and_2():
    cells1 = REPO / "results/fullplates/stage1/cells.csv"
    need(cells1, S2 / "score2.json")
    c1 = pd.read_csv(cells1, dtype={"unit": str, "arm": str})
    for unit, cell in (("FIT_T2_ip", "G/ip"), ("FIT_T2_v3b", "G/v3b"), ("C_T2_ip", "G/val")):                  # stage 1's table of the true masks
        for arm in BASES:
            row = c1[(c1["unit"] == unit) & (c1["arm"] == arm)]
            e = ape(cell_arms(cell)[arm], cell_frame(cell)["vg"].to_numpy(float))
            assert len(row) == 1 and int(row["n"].iloc[0]) == len(e), (unit, arm)
            assert same(row["median_ape"].iloc[0], np.median(e)) and same(row["mean_ape"].iloc[0], np.mean(e)), (unit, arm)
    s2 = json.load(open(S2 / "score2.json"))                                                                  # stage 2's score of the chain's masks
    for root, cell in (("main", "K/ip"), ("v3b_nom", "K/v3b")):
        fr, r = cell_frame(cell), s2["roots"][root]
        assert (r["n"], r["n_found"], r["n_missed"]) == (len(fr), int(fr["found"].sum()), int((~fr["found"]).sum())), root
        for arm in BASES:
            assert same(r["median_ape"][arm], np.median(ape(cell_arms(cell)[arm], fr["vg"].to_numpy(float)))), (root, arm)
    fr = cell_frame("K/val")
    for arm in BASES:
        st, e = s2["val"]["stats"][arm], ape(cell_arms("K/val")[arm], fr["vg"].to_numpy(float))
        assert (st["n"], st["n_found"]) == (len(fr), int(fr["found"].sum())) and same(st["median_ape"], np.median(e)) and same(st["mean_ape"], np.mean(e)), arm


# ------------------------------------------------------------------ 8. the HOLD stage, only through its committed aggregates
HOLD_LABEL = "families not used for the design; fifth use of these rows"
HOLD_CELLS = ("G/ip", "G/v3b", "K/ip", "K/v3b")


def test_data_hold_stage_label():
    hold = load_json(THIN / "hold4.json")
    assert hold["label"] == HOLD_LABEL


def test_data_hold_stage_csv_agrees_with_the_json():
    hold = load_json(THIN / "hold4.json")
    need(THIN / "hold4_cells.csv")
    csv = pd.read_csv(THIN / "hold4_cells.csv", keep_default_na=True, dtype={"arm": str, "cell": str, "base": str})
    n_rows = 0
    for arm, per in hold["cmp"].items():
        if arm in ARMS4:
            assert set(per) >= set(HOLD_CELLS), arm                                                                      # the four decision arms have all four cells
        for cell, rec in per.items():                                                                                    # (a read-out arm with the true name exists on K only)
            row = csv[(csv["arm"] == arm) & (csv["cell"] == cell)]
            assert len(row) == 1, (arm, cell)
            n_rows += 1
            for k in ("n", "n_affected", "med_x", "med_t", "mean_x", "mean_t"):
                assert same(row[k].iloc[0], rec[k]), (arm, cell, k)
    assert n_rows == len(csv)
    assert set(ARMS4) <= set(hold["cmp"])


def test_data_hold_stage_second_gate_rederived():
    hold = load_json(THIN / "hold4.json")
    for arm in ARMS4:
        triggered = any(hold["cmp"][arm][c]["mean_t"] > hold["cmp"][arm][c]["mean_x"] + TOL for c in ("K/ip", "K/v3b"))
        assert hold["gate"][arm]["triggered"] is triggered, arm


def test_data_hold_stage_expectation_g_and_the_final_offer():
    hold, dec = load_json(THIN / "hold4.json"), load_json(THIN / "decision4.json")
    for arm in ARMS4:
        gate = hold["gate"][arm]["triggered"]
        shares = [hold["cmp"][arm][c]["n_affected"] / hold["cmp"][arm][c]["n"] for c in ("K/ip", "K/v3b")]
        assert hold["g"][arm]["held"] is bool(all(s < 0.05 for s in shares) and not gate), arm
        a = dec["arms"][arm]
        assert hold["g"][arm]["offered_as_primary_final"] is bool(a["holds_0_6"] and a["meets_stage2_five"] and not gate), arm


def test_data_hold_stage_ran_on_the_committed_decision_record():
    hold = load_json(THIN / "hold4.json")
    assert hold["decision_sha256"] == sha256_of(THIN / "decision4.json")                                                 # decision4.json is unchanged since the HOLD stage


def test_data_hold_stage_commit_follows_the_commit_of_the_decision_record():
    need(THIN / "hold4.json")
    d, h = first_commit(THIN_REL + "/decision4.json"), first_commit(THIN_REL + "/hold4.json")
    assert before(d, h)                                                                                                  # a descendant of the decision record and a different commit


# ------------------------------------------------------------------ 9. the order of the commits
def test_data_commit_order_amendments_module_identity_score_decision():
    a2 = oldest_commit_with_text("### A2. Planner's amendment", DOC_REL)
    a3 = oldest_commit_with_text("### A3. Planner's amendment", DOC_REL)
    mod = first_commit(MODULE_REL)
    ident = first_commit(THIN_REL + "/identity4.json")
    score = first_commit(THIN_REL + "/score4.json")
    dec = first_commit(THIN_REL + "/decision4.json")
    assert before(a2, a3) and before(a3, mod)                                                                            # the amendments were written before the code that implements them
    assert before(mod, ident) and before(ident, score)                                                                   # code, then the identity gate, then the score
    assert is_ancestor(score, dec)                                                                                       # the decision in the same commit as the score or a later one


def test_data_commit_order_tables_after_the_decision_record():
    dec = first_commit(THIN_REL + "/decision4.json")
    tables = first_commit(THIN_REL + "/TABLES_THIN.md")
    assert is_ancestor(dec, tables)


def test_data_commit_order_hold_after_the_tables():
    tables = first_commit(THIN_REL + "/TABLES_THIN.md")
    hold = first_commit(THIN_REL + "/hold4.json")
    assert before(tables, hold)


# ------------------------------------------------------------------ 10. the mutation record
def test_data_mutation_record_covers_the_committed_module_and_catches_every_mutant():
    need(REPO / MODULE_REL)
    m = load_json(THIN / "mutants_arm.json")
    assert m["module"] == MODULE_REL and m["module_sha256"] == sha256_of(REPO / MODULE_REL)
    assert m["n_mutants"] >= 80 and m["n_caught"] == m["n_mutants"] and len(m["mutants"]) == m["n_mutants"]
    assert m["missed"] == [] and m["undecided"] == []
