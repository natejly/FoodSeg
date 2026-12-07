"""docs/FULL_PLATES.md, stage 3: does removing a LAYER, estimated without labels from the item's own footprint (or carve boundary), beat the best arms of stage 1 on plates?  Arithmetic over item rows
that exist (the rows of stage 1 plus two label-free columns of the same source files); no scan is run, no cluster and no GPU are used.  numpy / pandas only.

    python -m eval.fullplates_layer rows       the only stage that reads the two source files: results/fullplates/stage3/rows_slim3.csv.gz and SOURCES.json (stage 1's slim rows + dual_sigma_mm + dual_interface_cm2)
    python -m eval.fullplates_layer identity   the size-policy study's leave-one-family-out results for P2 and P4 reproduced with THIS module's fold builder and fit loop -> identity.json (no candidate is computed)
    python -m eval.fullplates_layer fit        the eight candidates L1..L8 and P2: out-of-fold outputs, fitted numbers per fold, the fit on all FIT rows -> fit3.json, oof3.csv.gz
    python -m eval.fullplates_layer score      scores, intervals, guards, success numbers of every candidate -> core3.json
    python -m eval.fullplates_layer real       the four real item-scan cells (footprint and sigma from the stored runs) -> real_cells3.csv, real3.json
    python -m eval.fullplates_layer tables     read-out tables (bands, gate path, neighbours, plates, the layer itself) -> *.csv
    python -m eval.fullplates_layer seeds      the 100-seed read-out of the success differences of the examined candidates
    python -m eval.fullplates_layer decide     7.5 applied mechanically -> decision3.json, TABLES3.md
    python -m eval.fullplates_layer doc        pastes the blocks of TABLES3.md into docs/FULL_PLATES.md (between the <!-- block: NAME --> markers)
    python -m eval.fullplates_layer hold       the one scoring of the HOLD items (refuses unless the decision record is committed; runs once)
Run from `pipeline/` (or with PYTHONPATH=pipeline).

Inputs of a correction (label-free, 7.2 and 7.9): Vc = dual_v_carve, Vp = dual_v_plane, A = f_footprint_cm2, s = dual_sigma_mm (one value per plate and cell), S = dual_interface_cm2.  The stock volume Vs
(geom_vol_ml) is read by R0 and P2 only.  No truth, name, family or size band enters a correction: `inputs` hands the candidate functions these five columns and nothing else.
Reused, not re-implemented: eval.fullplates_blend (rows, strata, the paired score block, the stage-1 arms), eval.voldial_r2a.log_blend (the blend), eval.size_policy (the references' floor, apply),
eval.size_policy_study (bands, cluster draws, the paired medians).  The fold builder and the grid fit of this module are its own code; the identity gate compares them with the size-policy study's.
"""
from __future__ import annotations

import argparse
import gzip
import io
import itertools
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import fullplates_blend as FB
from eval import size_policy as SP
from eval import size_policy_study as SS
from eval.voldial_r2a import log_blend

REPO = Path(__file__).resolve().parents[2]
SRC = FB.SRC
ITEM_FILES = FB.ITEM_FILES
OUT = REPO / "results/fullplates/stage3"
STAGE1 = REPO / "results/fullplates/stage1"
DOC = REPO / "docs/FULL_PLATES.md"
CODE_FILES = ("pipeline/eval/fullplates_layer.py", "pipeline/tests/test_fullplates_layer.py")
DECL3_SHA256 = "6b50e725432f57e64099377273a560ba5cc03a888dcc73d271a7f31657f86193"       # section 7 of the document (7.1 to 7.10), from its heading to the end of 7.10
DECL3_PARTS = {"7.1-7.8": "ea8479f8caca37a18ef5a591814aa3100fab915449cfcf6d56ecee155b85c9d5", "7.9": "555c62f8dcc301872df0a7f468a819abde20e74f3d709a1386365d8c863fbaf4",
               "7.10": "8837129675da3e166cdab755e6400e73e7ee2f8444a65e209815e4229f900e40"}   # DECL_STAGE3.md, AMEND_STAGE3_A1.md, NOTE_STAGE3_READINGS.md of the planner (their texts, as files)

# ------------------------------------------------------------------ declared constants (docs/FULL_PLATES.md 7.3 to 7.10)
FLOOR_FRAC = 0.2                                              # 7.3: a layer never removes more than four fifths of the volume; fixed, not fitted
CAND_ORDER = ("L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5")  # 7.9: the list order used for ties
N_FITTED = {"L1": 1, "L2": 1, "L6": 1, "L7": 1, "L3": 2, "L4": 2, "L8": 2, "L5": 4}
PARAM_NAMES = {"L1": ("t",), "L2": ("k",), "L6": ("t",), "L7": ("k",), "L3": ("t", "g"), "L4": ("t", "w"), "L8": ("t", "w"), "L5": ("t", "tp", "g", "w")}
T_LAYER = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)             # L1, L4: t in mm
K_SIGMA = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)                       # L2: t = k s
T_SHELL = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)                # L6, L8: t in mm
K_SHELL = (0.025, 0.05, 0.1, 0.15, 0.2, 0.3)                   # L7: t = k s
T_L3 = (0.0,) + T_LAYER                                        # L3: t as L1 and 0
G_L3 = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25)
W_BLEND = (0.25, 0.5, 0.75)                                    # L4, L5, L8: weight on the PLANE term (as C1 = log_blend(Vp, Vc, 0.75))
T_L5 = (1.0, 2.0, 3.0)
G_L5 = (0.0, 0.10, 0.20)
REFS_ALL = ("R0", "C2", "C1", "P2")                            # the references (7.3): no parameter except P2
ARMS_ALL = CAND_ORDER + REFS_ALL
SHOW_ORDER = ("L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8")  # the order of the tables (the id order; the list order of 7.9 is for ties only)
INPUT_COLS = {"vc": "dual_v_carve", "vp": "dual_v_plane", "area": "f_footprint_cm2", "sigma": "dual_sigma_mm", "iface": "dual_interface_cm2"}   # the ONLY columns a correction reads
NEW_COLS = ("dual_sigma_mm", "dual_interface_cm2")
SLIM3_COLS = tuple(FB.SLIM_COLS) + NEW_COLS
TOL = FB.TOL                                                   # 1e-9: a comparison at a limit is inclusive (7.10 item 2)
WINDOW_PP = 0.5                                                # 7.5: the selection window in points
G1_PP, G2_PP = 1.0, 1.0                                        # guards 1 and 2
BIG_ML = FB.BIG_ML                                             # 80 mL
SMALL_BANDS = ("<10", "10-20")                                 # guard 4
MAX_EXAMINED = 3                                               # 7.5
B_DEFAULT = FB.B_DEFAULT
SEED_FAMILY, SEED_SCENE = FB.SEED_FAMILY, FB.SEED_SCENE
SEEDS_100 = FB.SEEDS_100
SENSORS = FB.SENSORS
SCORE_TABLES = SS.SCORE_TABLES
G_BELOW_ML = 20.0                                              # expectation (g): "small" items are those below 20 mL (true volume)
SIM_FRACTION_SEEN = 0.5                                        # reading W8 (section 8): the simulated layer is "seen" on the real cells if their median d of the carve is at least this fraction of the simulated one
STATUS_FILE = Path("/home/nate/data/foodseg_main/fullplates/STATUS_stage3.md")


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


# ------------------------------------------------------------------ git, code state, refusals
def code_state(repo: Path = REPO) -> dict:
    head = FB._git("rev-parse", "HEAD", repo=repo)
    dirty = FB._git("status", "--porcelain", "--", *CODE_FILES, repo=repo)
    return {"git_head": head.stdout.strip() if head.returncode == 0 else None, "code_sha256": {f: FB.sha256_file(repo / f) for f in CODE_FILES if (repo / f).exists()},
            "code_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}


def require_clean_code(allow_dirty: bool, repo: Path = REPO) -> dict:
    st = code_state(repo)
    if st["code_dirty"] is not False and not allow_dirty:
        _fail("the stage code differs from the committed state (or git cannot tell): commit it first, so that the output names the code that ran (--allow-dirty for a dry run)")
    return st


def declaration_block(doc: str) -> str:
    """The text of section 7 of the document: from its heading to the line before section 8 (or to the end)."""
    start = doc.index("## 7. Stage 3, declaration")
    end = doc.find("\n## 8. ", start)
    return doc[start:] if end < 0 else doc[start:end]


def declaration_ok(doc: str) -> bool:
    try:
        return FB.sha256_bytes(declaration_block(doc).encode()) == DECL3_SHA256
    except ValueError:
        return False


def require_declaration(repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """Every stage that computes a corrected volume starts only when section 7 (7.1 to 7.10) is in the committed document, byte for byte (allow_dirty: a dry run or an independent re-derivation skips the commit check)."""
    if not Path(doc).exists() or not declaration_ok(Path(doc).read_text()):
        _fail("section 7 of docs/FULL_PLATES.md is missing or differs from the planner's text (sha256 " + DECL3_SHA256[:16] + ")")
    bad = [] if allow_dirty else FB.uncommitted([doc], repo)
    if bad and any("not tracked" in b for b in bad):
        _fail("docs/FULL_PLATES.md is not committed: " + "; ".join(bad))


def loop_sha256() -> str:
    """Hash of the source of the fold builder and the fit loop: the identity gate certifies THIS text, and every later stage refuses if it has changed since."""
    import inspect
    return FB.sha256_bytes("".join(inspect.getsource(f) for f in (scene_holders, fold_train_masks, pick_index, fit_grid_point, lofo_grid, lofo_bias)).encode())


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """7.10 item 6: no candidate number before the identity gate has passed and its record is committed; the fold builder and the fit loop must be the ones it certified."""
    p = Path(out) / "identity.json"
    if not p.exists():
        _fail("identity.json is missing: the identity gate comes before any candidate number")
    j = json.loads(p.read_text())
    if not j.get("all_equal"):
        _fail("the identity gate did not pass (identity.json: all_equal is false)")
    if j.get("loop_sha256") != loop_sha256():
        _fail("the fold builder or the fit loop differs from the one the identity gate certified (identity.json: loop_sha256)")
    bad = [] if allow_dirty else FB.uncommitted([p], repo)
    if bad:
        _fail("identity.json is not committed: " + "; ".join(bad))
    return j


# ------------------------------------------------------------------ stage rows: stage 1's slim rows + dual_sigma_mm + dual_interface_cm2
def frames_equal(a: pd.DataFrame, b: pd.DataFrame, cols) -> list[str]:
    """The columns of `cols` in which `a` and `b` differ in dtype or value (NaN equals NaN, floats compared bit for bit); [] when they are identical."""
    bad = []
    if len(a) != len(b):
        return ["length"]
    for c in cols:
        if a[c].dtype != b[c].dtype:
            bad.append(f"{c} (dtype {a[c].dtype} against {b[c].dtype})")
            continue
        x, y = a[c].to_numpy(), b[c].to_numpy()
        same = np.array_equal(x, y, equal_nan=True) if x.dtype.kind == "f" else bool((x == y).all())
        if not same:
            bad.append(c)
    return bad


def gz_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(text.encode())
    return buf.getvalue()


def new_column_checks(new: pd.DataFrame) -> dict:
    """Label-free checks of the two added columns on the merged rows; a failure is an error (nothing is imputed).  Returns the facts for SOURCES.json."""
    s, S = new["dual_sigma_mm"].to_numpy(float), new["dual_interface_cm2"].to_numpy(float)
    if not np.isfinite(s).all() or not (s > 0).all():
        raise ValueError("dual_sigma_mm is not finite and positive in every row")
    if not np.isfinite(S).all() or not (S >= 0).all():
        raise ValueError("dual_interface_cm2 is not finite and non-negative in every row")
    g = new.groupby(["celltag", "scene"], sort=True)["dual_sigma_mm"].agg(["min", "max", "size"])
    if (g["min"] != g["max"]).any():
        raise ValueError("dual_sigma_mm differs between the items of one (cell, plate): it is one value per plate and cell")
    return {"sigma_finite_positive": int(len(s)), "sigma_groups_celltag_scene": int(len(g)), "sigma_constant_in_every_group": True,
            "sigma_min": float(s.min()), "sigma_median": float(np.median(s)), "sigma_max": float(s.max()),
            "interface_finite_nonnegative": int(len(S)), "interface_zero_rows": int((S == 0).sum()), "interface_min": float(S.min()), "interface_median": float(np.median(S)), "interface_max": float(S.max())}


def merge_new_columns(s1: pd.DataFrame, src: pd.DataFrame) -> pd.DataFrame:
    """Stage 1's rows with the two source columns appended after `touch`; the key is (celltag, scene as text, item_id); every stage-1 row must find exactly one source row, the order of stage 1 is kept."""
    key = ["celltag", "scene", "item_id"]
    if src.duplicated(key).any():
        raise ValueError("duplicate (cell, scene, item) keys in the source rows")
    m = s1[key].merge(src[key + list(NEW_COLS)], on=key, how="left", validate="one_to_one")
    if len(m) != len(s1) or m[list(NEW_COLS)].isna().any().any():
        raise ValueError("a row of stage 1 has no source row (or a missing value in an added column)")
    if (m[key].astype(str).to_numpy() != s1[key].astype(str).to_numpy()).any():
        raise ValueError("the merge changed the row order")
    out = s1.copy()
    for c in NEW_COLS:
        out[c] = m[c].to_numpy(float)
    return out[list(SLIM3_COLS)]


def read_slim3(path: Path = None) -> pd.DataFrame:
    path = Path(path or (OUT / "rows_slim3.csv.gz"))
    df = FB.read_slim(path)
    missing = [c for c in NEW_COLS if c not in df.columns]
    if missing:
        raise KeyError(f"{path.name} lacks the columns {missing}")
    return df


def build_rows3(stage1_dir: Path = STAGE1, item_paths=ITEM_FILES, out: Path = OUT, repo: Path = REPO) -> dict:
    """The only reader of the two source files in this stage: stage 1's rows_slim.csv.gz (read as stage 1 reads it) get `dual_sigma_mm` and `dual_interface_cm2` from the source files by key, and nothing else
    changes.  Checks: stage 1's file and its re-serialisation have the hashes stage 1 recorded; every stage-1 column of the new file equals stage 1's (values and dtypes); the added columns are finite
    (sigma positive and constant inside every (cell, plate), the interface area non-negative).  Stage 1's file is not touched."""
    stage1_dir, out = Path(stage1_dir), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    s1_path = stage1_dir / "rows_slim.csv.gz"
    s1 = FB.read_slim(s1_path)
    s1_src = json.loads((stage1_dir / "SOURCES.json").read_text())["slim"]
    s1_sha = FB.sha256_file(s1_path)
    s1_csv = FB.sha256_bytes(s1[list(FB.SLIM_COLS)].to_csv(index=False).encode())
    if s1_sha != s1_src["sha256"] or s1_csv != s1_src["csv_sha256"]:
        raise ValueError("stage 1's slim file (or its re-serialisation) does not have the hash that stage 1 recorded")
    key = ["celltag", "scene", "item_id"]
    frames = [pd.read_csv(p, usecols=key + list(NEW_COLS), low_memory=False, float_precision="round_trip", dtype={"celltag": str, "scene": str}) for p in item_paths]
    ncols = [int(len(pd.read_csv(p, nrows=0).columns)) for p in item_paths]
    src = pd.concat(frames, ignore_index=True)
    new = merge_new_columns(s1, src)
    facts = new_column_checks(new)
    text = new.to_csv(index=False)
    path = out / "rows_slim3.csv.gz"
    path.write_bytes(gz_bytes(text))
    back = read_slim3(path)
    differ = frames_equal(back, s1, list(FB.SLIM_COLS))
    if differ:
        raise ValueError(f"a stage-1 column of the new file differs from stage 1's: {differ}")
    again = frames_equal(back, new, list(SLIM3_COLS))
    if again or list(back.columns) != list(SLIM3_COLS):
        raise ValueError(f"the new file does not round-trip: {again}")
    rec = {"stage": "rows", "stage1": {"file": "results/fullplates/stage1/rows_slim.csv.gz", "sha256": s1_sha, "csv_sha256_recomputed": s1_csv, "csv_sha256_recorded_by_stage1": s1_src["csv_sha256"],
                                       "rows": int(len(s1)), "columns": list(FB.SLIM_COLS)},
           "sources": {Path(p).name: {"path": str(p), "sha256": FB.sha256_file(p), "rows": int(len(f)), "columns": n} for p, f, n in zip(item_paths, frames, ncols)},
           "key": key, "added_columns": list(NEW_COLS), "added_column_facts": facts, "every_stage1_column_equal": True,
           "slim3": {"file": "rows_slim3.csv.gz", "sha256": FB.sha256_file(path), "csv_sha256": FB.sha256_bytes(text.encode()), "rows": int(len(new)), "columns": list(SLIM3_COLS)},
           "builder": code_state(repo)}
    FB.dump(rec, out / "SOURCES.json")
    return rec


# ------------------------------------------------------------------ the layer and the shell (7.3, 7.9); units: t in mm, areas in cm^2, volumes in mL, t * area / 10 in mL
def layer(v, t_mm, area_cm2):
    """layer(V, t) = max(V - t A / 10, 0.2 V): a layer of thickness t over the footprint A is removed from V, and never more than four fifths of V (the floor 0.2 is fixed, 7.3)."""
    v = np.asarray(v, float)
    return np.maximum(v - np.asarray(t_mm, float) * np.asarray(area_cm2, float) / 10.0, FLOOR_FRAC * v)


def shell(v, t_mm, iface_cm2):
    """shell(V, t) = max(V - t S / 10, 0.2 V): the same over the area S of the carve boundary (`dual_interface_cm2`, 7.9)."""
    v = np.asarray(v, float)
    return np.maximum(v - np.asarray(t_mm, float) * np.asarray(iface_cm2, float) / 10.0, FLOOR_FRAC * v)


def inputs(df: pd.DataFrame) -> dict:
    """The five label-free inputs of a correction as float arrays (vc, vp, area, sigma, iface).  Every other column of `df` (truth, family, name, size band, the stock volume) is not read; a
    non-finite input is an error (nothing is imputed)."""
    out = {}
    for k, c in INPUT_COLS.items():
        x = df[c].to_numpy(float)
        if not np.isfinite(x).all():
            raise ValueError(f"non-finite {c}: the corrections impute nothing")
        out[k] = x
    return out


def cand_grid(cid: str) -> list:
    """The grid of candidate `cid` as a list of parameter tuples in the declared loop order (the first listed parameter outermost, each ascending), 7.3 and 7.9."""
    axes = {"L1": (T_LAYER,), "L2": (K_SIGMA,), "L6": (T_SHELL,), "L7": (K_SHELL,), "L3": (T_L3, G_L3), "L4": (T_LAYER, W_BLEND), "L8": (T_SHELL, W_BLEND), "L5": (T_L5, T_L5, G_L5, W_BLEND)}
    if cid not in axes:
        raise ValueError(f"unknown candidate {cid!r}")
    return list(itertools.product(*axes[cid]))


def candidate(cid: str, params: tuple, X: dict) -> np.ndarray:
    """The volume of candidate `cid` with the fitted numbers `params` (the order of PARAM_NAMES) for the inputs X of `inputs`.  The outputs of L1, L2, L3, L6, L7 are not floored at 1 mL; F(v) = max(v, 1 mL)
    is applied inside the blends only (log_blend: weight w on the PLANE term)."""
    vc, vp, A, s, S = X["vc"], X["vp"], X["area"], X["sigma"], X["iface"]
    if cid == "L1":
        (t,) = params
        return layer(vc, t, A)
    if cid == "L2":
        (k,) = params
        return layer(vc, k * s, A)
    if cid == "L6":
        (t,) = params
        return shell(vc, t, S)
    if cid == "L7":
        (k,) = params
        return shell(vc, k * s, S)
    if cid == "L3":
        t, g = params
        return (1.0 + g) * layer(vp, t, A)
    if cid == "L4":
        t, w = params
        return log_blend(vp, layer(vc, t, A), w)
    if cid == "L8":
        t, w = params
        return log_blend(vp, shell(vc, t, S), w)
    if cid == "L5":
        t, tp, g, w = params
        return log_blend((1.0 + g) * layer(vp, tp, A), layer(vc, t, A), w)
    raise ValueError(f"unknown candidate {cid!r}")


def candidate_volumes(df: pd.DataFrame, cid: str, params: tuple) -> np.ndarray:
    return candidate(cid, params, inputs(df))


def reference_volumes(df: pd.DataFrame) -> dict:
    """R0 = Vs, C2 = Vp (both unfloored) and C1 = log_blend(Vp, Vc, 0.75) of stage 1 (0.3); P2 is fitted, see `p2_volumes`."""
    arms = FB.frame_arms(df)
    return {"R0": arms["R0"], "C2": arms["C2"], "C1": arms["C1"]}


def p2_volumes(df: pd.DataFrame, b: float) -> np.ndarray:
    """P2 of the size-policy study: V = F(Vs) exp(b), floored (eval.size_policy.apply)."""
    vs = df["geom_vol_ml"].to_numpy(float)
    return SP.apply("P2", {"b": float(b)}, vs, vs, vs)


# ------------------------------------------------------------------ the folds and the fit (7.4): this module's own code; the identity gate compares it with the size-policy study's
def scene_holders(scene_map: dict) -> dict:
    """{scene: set of families that hold an item in it} from {family: scenes}: the same map read the other way round."""
    out: dict = {}
    for f, scenes in scene_map.items():
        for s in scenes:
            out.setdefault(str(s), set()).add(str(f))
    return out


def fold_train_masks(fit: pd.DataFrame, scene_map: dict) -> dict:
    """{family: boolean mask over the rows of `fit`}: the training rows of the fold that leaves `family` out = the rows of every OTHER family that lie in no scene which holds an item of `family`
    (the scene map is built from ALL collected rows) and in no scene of the left-out rows themselves.  A family that is not in the map, or a fold without training rows, is an error."""
    fam = fit["family"].astype(str).to_numpy()
    scene = fit["scene"].astype(str).to_numpy()
    holders = scene_holders(scene_map)
    held_by = np.array([holders.get(s, set()) for s in scene], dtype=object)
    masks = {}
    for f in sorted(set(fam)):
        if f not in scene_map:
            raise ValueError(f"family {f} is not in the scene map: the map must be built from all collected rows")
        test = fam == f
        test_scenes = np.isin(scene, np.unique(scene[test]))
        shares_scene = np.array([f in h for h in held_by], dtype=bool)
        train = (~test) & (~shares_scene) & (~test_scenes)
        if not train.any():
            raise ValueError(f"family {f}: no training row left after the leakage rule")
        masks[f] = train
    return masks


def pick_index(objs, tol: float = TOL) -> int:
    """The EARLIEST grid point whose objective is within `tol` of the minimum (not a chain of comparisons with the running best); the same rule as eval.size_policy._pick."""
    objs = np.asarray(objs, float)
    return int(np.flatnonzero(objs <= objs.min() + tol)[0])


def fit_grid_point(apes: np.ndarray, train: np.ndarray) -> tuple:
    """(index, objective) of the grid point with the smallest median APE over the training rows; `apes` = (grid points, rows)."""
    objs = np.median(apes[:, train], axis=1)
    g = pick_index(objs)
    return g, float(objs[g])


def lofo_grid(grid: list, outputs_fn, vt: np.ndarray, fam: np.ndarray, masks: dict) -> dict:
    """Leave-one-family-out fit of one grid policy.  `outputs_fn(params)` -> the policy's volumes for ALL rows; `masks` = fold_train_masks.  Per fold the grid point of the training rows is taken
    (`fit_grid_point`), and the out-of-fold output of every row of the left-out family is the output at THAT fold's parameters.  `deployed` = the fit on all rows (what would be used afterwards).
    Returns {"oof": array, "folds": [{family, params, objective, n_train, n_test}], "deployed": {params, objective, n}}."""
    vt = np.asarray(vt, float)
    outs = np.vstack([np.asarray(outputs_fn(p), float) for p in grid])
    apes = SP.ape(outs, vt[None, :])
    oof = np.full(len(vt), np.nan)
    folds = []
    for f, train in masks.items():
        g, obj = fit_grid_point(apes, train)
        test = fam == f
        oof[test] = outs[g, test]
        folds.append({"family": f, "params": tuple(grid[g]), "objective": obj, "n_train": int(train.sum()), "n_test": int(test.sum())})
    g, obj = fit_grid_point(apes, np.ones(len(vt), bool))
    return {"oof": oof, "folds": folds, "deployed": {"params": tuple(grid[g]), "objective": obj, "n": int(len(vt))}}


def lofo_bias(df: pd.DataFrame, fam: np.ndarray, masks: dict) -> dict:
    """P2 in the same folds: b = median over the training rows of log(Vt / F(Vs)); the out-of-fold output of a row is F(Vs) exp(b) of ITS fold, floored."""
    vs, vt = df["geom_vol_ml"].to_numpy(float), df["true_vol_ml"].to_numpy(float)
    oof = np.full(len(vt), np.nan)
    folds = []
    for f, train in masks.items():
        b = float(np.median(np.log(vt[train] / SP.floor(vs[train]))))
        test = fam == f
        oof[test] = p2_volumes(df[test], b)
        folds.append({"family": f, "params": (b,), "objective": float(np.median(SP.ape(p2_volumes(df[train], b), vt[train]))), "n_train": int(train.sum()), "n_test": int(test.sum())})
    b = float(np.median(np.log(vt / SP.floor(vs))))
    return {"oof": oof, "folds": folds, "deployed": {"params": (b,), "objective": float(np.median(SP.ape(p2_volumes(df, b), vt))), "n": int(len(vt))}}


def fit_candidates(fit: pd.DataFrame, scene_map: dict, cands=CAND_ORDER) -> dict:
    """{cid: lofo_grid result} for the candidates and "P2" (lofo_bias): the out-of-fold outputs of every FIT row, the fitted numbers per fold and the fit on all FIT rows."""
    fit = fit.reset_index(drop=True)
    X = inputs(fit)
    vt = fit["true_vol_ml"].to_numpy(float)
    fam = fit["family"].astype(str).to_numpy()
    masks = fold_train_masks(fit, scene_map)
    res = {cid: lofo_grid(cand_grid(cid), (lambda p, cid=cid: candidate(cid, p, X)), vt, fam, masks) for cid in cands}
    res["P2"] = lofo_bias(fit, fam, masks)
    return res


def deployed_volumes(df: pd.DataFrame, fits: dict) -> dict:
    """The eight candidates and P2 with the parameters fitted on all FIT rows, applied to the rows of `df`, plus R0, C2, C1."""
    X = inputs(df)
    out = {cid: candidate(cid, fits[cid]["deployed"]["params"], X) for cid in CAND_ORDER if cid in fits}
    out["P2"] = p2_volumes(df, fits["P2"]["deployed"]["params"][0])
    out.update(reference_volumes(df))
    return out


# ------------------------------------------------------------------ score, selection, success, guards (7.5 with the readings of 7.10)
def _med_ape(v, vt) -> float:
    return float(np.median(SP.ape(v, vt)))


def _med_signed(v, vt) -> float:
    return float(np.median(SP.signed(v, vt)))


def score_all(fit: pd.DataFrame, outs: dict, B: int = B_DEFAULT) -> dict:
    """FB.score_block over every arm of `outs`: the score (the larger of the two T2 out-of-fold medians), its family- and scene-clustered intervals (one set of paired draws for every arm and both
    tables, labels over ALL FIT rows, seeds 20261204 / 20261205) and the paired differences of every candidate to C2, P2, C1 and R0."""
    pairs = [(c, r) for c in CAND_ORDER if c in outs for r in ("C2", "P2", "C1", "R0")]
    return FB.score_block(fit, outs, pairs, B, (SEED_FAMILY, SEED_SCENE))


def select_candidate(scores: dict, remaining=None, window: float = WINDOW_PP) -> dict:
    """7.5 selection: among the candidates of `remaining` (all eight when None) whose score is within `window` points of the best of THEM (inclusive, tolerance 1e-9; references are never in the list), the
    one with the fewest fitted numbers; ties go to the earlier in the list order L1, L2, L6, L7, L3, L4, L8, L5."""
    pool = [c for c in CAND_ORDER if (remaining is None or c in remaining) and c in scores]
    if not pool:
        raise ValueError("no candidate left to select from")
    best = min(pool, key=lambda c: (scores[c], CAND_ORDER.index(c)))
    near = [c for c in pool if scores[c] <= scores[best] + window + TOL]
    sel = min(near, key=lambda c: (N_FITTED[c], CAND_ORDER.index(c)))
    return {"selected": sel, "best": best, "best_score": float(scores[best]), "window": near, "pool": pool}


def success_of(diff_family: dict, cid: str, refs=("C2", "P2")) -> dict:
    """7.5 success: score(cid) - score(ref) has a family-clustered interval whose upper end is BELOW 0 (strict), for C2 and for P2; `diff_family` = score_block()["diff"]["family"]."""
    out = {}
    for r in refs:
        d = diff_family[f"{cid}-{r}"]
        out[r] = {"diff": d["diff"], "lo": d["lo"], "hi": d["hi"], "pass": bool(d["hi"] < 0)}
    out["pass"] = all(out[r]["pass"] for r in refs)
    return out


def guard_big(fit: pd.DataFrame, outs: dict, cid: str, big: float = BIG_ML, limit: float = G1_PP) -> dict:
    """Guard 1: items of `big` mL and above (true volume), T2 FIT rows, out of fold: the median APE of `cid` is not worse than R0's by more than `limit` points under either sensor model (inclusive)."""
    vt = fit["true_vol_ml"].to_numpy(float)
    cells, ok = {}, True
    for sen in SENSORS:
        m = SS.table_mask(fit, "T2", sen) & (vt >= big)
        if not m.any():
            cells[sen] = {"n": 0, "cand": float("nan"), "r0": float("nan"), "diff": float("nan"), "ok": False}
        else:
            c, r = _med_ape(outs[cid][m], vt[m]), _med_ape(outs["R0"][m], vt[m])
            cells[sen] = {"n": int(m.sum()), "cand": c, "r0": r, "diff": c - r, "ok": bool(c - r <= limit + TOL)}
        ok = ok and cells[sen]["ok"]
    return {"ok": bool(ok), "limit": limit, "cells": cells}


def guard_validation(val: pd.DataFrame, vols: dict, cid: str, limit: float = G2_PP) -> dict:
    """Guard 2: the validation plates (C_T2_ip), the parameters fitted on all FIT rows (`vols` = deployed_volumes of `val`): the median APE of `cid` is not worse than C1's by more than `limit` points."""
    vt = val["true_vol_ml"].to_numpy(float)
    c, r = _med_ape(vols[cid], vt), _med_ape(vols["C1"], vt)
    return {"ok": bool(c - r <= limit + TOL), "limit": limit, "n": int(len(val)), "cand": c, "c1": r, "diff": c - r}


def guard_bias(fit: pd.DataFrame, outs: dict, cid: str) -> dict:
    """Guard 3: |signed median| of `cid` on the T2 FIT rows (out of fold) is not larger than C2's under either sensor model (inclusive)."""
    vt = fit["true_vol_ml"].to_numpy(float)
    cells, ok = {}, True
    for sen in SENSORS:
        m = SS.table_mask(fit, "T2", sen)
        sc, s2 = _med_signed(outs[cid][m], vt[m]), _med_signed(outs["C2"][m], vt[m])
        cells[sen] = {"n": int(m.sum()), "cand_signed": sc, "c2_signed": s2, "ok": bool(abs(sc) <= abs(s2) + TOL)}
        ok = ok and cells[sen]["ok"]
    return {"ok": bool(ok), "cells": cells}


def guard_small(fit: pd.DataFrame, outs: dict, cid: str, bands=SMALL_BANDS) -> dict:
    """Guard 4: in each band of `bands` (true volume below 10 mL, 10 to 20 mL), T2 FIT rows, out of fold, the median APE of `cid` is LOWER than C2's (strict) under both sensor models: four comparisons."""
    vt = fit["true_vol_ml"].to_numpy(float)
    band = FB.band_labels(vt)
    cells, ok = {}, True
    for b in bands:
        for sen in SENSORS:
            m = SS.table_mask(fit, "T2", sen) & (band == b)
            if not m.any():
                cells[f"{b}/{sen}"] = {"n": 0, "cand": float("nan"), "c2": float("nan"), "ok": False}
            else:
                c, r = _med_ape(outs[cid][m], vt[m]), _med_ape(outs["C2"][m], vt[m])
                cells[f"{b}/{sen}"] = {"n": int(m.sum()), "cand": c, "c2": r, "ok": bool(c < r)}
            ok = ok and cells[f"{b}/{sen}"]["ok"]
    return {"ok": bool(ok), "cells": cells}


def guards_of(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, val_vols: dict, cid: str) -> dict:
    g = {"g1": guard_big(fit, outs, cid), "g2": guard_validation(val, val_vols, cid), "g3": guard_bias(fit, outs, cid), "g4": guard_small(fit, outs, cid)}
    g["ok"] = all(g[k]["ok"] for k in ("g1", "g2", "g3", "g4"))
    return g


def examine_chain(scores: dict, success: dict, guards: dict, max_examined: int = MAX_EXAMINED) -> dict:
    """7.5 applied mechanically.  The selection rule returns a candidate; if its success condition (both differences) or a guard fails it is reported and removed, the window of 0.5 points is formed again
    from the best score among the candidates that remain (7.10 item 1), and the rule returns the next; at most `max_examined` are examined.  `success[cid]` = success_of(...), `guards[cid]` = guards_of(...).
    The result is the first candidate that passes both, else None ("no layer arm; C1 and C2 stand as stage 1 left them")."""
    remaining = list(CAND_ORDER)
    examined, result = [], None
    while remaining and len(examined) < max_examined:
        sel = select_candidate(scores, remaining)
        c = sel["selected"]
        rec = {"candidate": c, "score": float(scores[c]), "n_fitted": N_FITTED[c], "best_remaining": sel["best"], "best_remaining_score": sel["best_score"], "window": sel["window"],
               "remaining_before": list(remaining), "success": success[c], "success_pass": bool(success[c]["pass"]), "guards_pass": {k: bool(guards[c][k]["ok"]) for k in ("g1", "g2", "g3", "g4")}}
        rec["all_guards_pass"] = all(rec["guards_pass"].values())
        rec["passes"] = bool(rec["success_pass"] and rec["all_guards_pass"])
        failed = ([] if rec["success_pass"] else ["success"]) + [k for k, v in rec["guards_pass"].items() if not v]
        rec["outcome"] = "passes the success condition and every guard" if rec["passes"] else "fails: " + ", ".join(failed)
        examined.append(rec)
        if rec["passes"]:
            result = c
            break
        remaining.remove(c)
    if result is not None:
        sentence = f"{result} passes: it is the layer arm L* of 7.5."
    else:
        sentence = f"No layer arm: {len(examined)} candidates were examined by the selection rule ({', '.join(e['candidate'] for e in examined)}) and none passed; C1 and C2 stand as stage 1 left them."
    return {"examined": examined, "result": result, "sentence": sentence, "max_examined": max_examined}


def best_candidate(scores: dict) -> str:
    """The best-scoring candidate (lowest score; an exact tie goes to the earlier in the list): the one the HOLD read-out takes, labelled "not selected", when no candidate passes (7.6)."""
    return min((c for c in CAND_ORDER if c in scores), key=lambda c: (scores[c], CAND_ORDER.index(c)))


def hold_target(result, scores: dict) -> dict:
    return {"candidate": result, "label": "selected"} if result else {"candidate": best_candidate(scores), "label": "not selected"}


def guard3_shares(fit: pd.DataFrame, outs: dict, cids, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """Read-out next to guard 3 (the planner's note after the independent check of stage 1: a point comparison can be thin).  Guard 3 itself stays the point comparison of `guard_bias`.  Here: in the
    paired cluster bootstrap of the score block (the same draws: labels over ALL FIT rows, B replicates, seeds 20261204 for family clusters and 20261205 for scene clusters, one set of draws for the
    candidate and for C2), the share of replicates in which |signed median| of the candidate exceeds that of C2 on the T2 FIT rows (the guard fails), per sensor model and under either; the
    replicates in which a table has no drawn row are left out of that share (`n_valid` says how many were used).  {cid: {cluster: {sensor | "either": {share_fail, n_valid}}}}."""
    vt = fit["true_vol_ml"].to_numpy(float)
    res = {c: {} for c in cids}
    for cluster, seed in zip(("family", "scene"), seeds):
        lab = fit[cluster].astype(str)
        draws = SS.Draws(lab, B, seed)
        idx = draws.index(lab)
        masks = {sen: SS.table_mask(fit, "T2", sen) for sen in SENSORS}
        c2 = {sen: draws.medians(SP.signed(outs["C2"][m], vt[m]), idx[m]) for sen, m in masks.items()}
        for cid in cids:
            fail, valid, cell = {}, {}, {}
            for sen, m in masks.items():
                sc = draws.medians(SP.signed(outs[cid][m], vt[m]), idx[m])
                valid[sen] = np.isfinite(sc) & np.isfinite(c2[sen])
                fail[sen] = valid[sen] & (np.abs(sc) > np.abs(c2[sen]) + TOL)
                cell[sen] = {"share_fail": float(fail[sen].sum() / valid[sen].sum()) if valid[sen].any() else float("nan"), "n_valid": int(valid[sen].sum())}
            both = np.logical_and.reduce([valid[s] for s in SENSORS])
            either = np.logical_or.reduce([fail[s] for s in SENSORS]) & both
            cell["either"] = {"share_fail": float(either.sum() / both.sum()) if both.any() else float("nan"), "n_valid": int(both.sum())}
            res[cid][cluster] = cell
    return res


# ------------------------------------------------------------------ stage identity (7.10 item 6): the size-policy study's leave-one-family-out results for P2 and P4, reproduced with THIS module's folds and fit loop
PUB = FB.PUB                                                   # results/sizepolicy: the published tables of the size-policy study
RTOL_IDENTITY = 1e-9
IDENT_ARMS = ("P0", "P2", "P4")
IDENT_PAIRS = tuple((a, b) for a in IDENT_ARMS for b in ("P0", "P2"))


def p4_grid() -> list:
    """The grid of P4 in the study's loop order (tau outermost, then k, both ascending): eval.size_policy.fit."""
    return list(itertools.product(SP.TAUS, SP.KS))


def lofo_study_policies(fit: pd.DataFrame, scene_map: dict) -> dict:
    """P0, P2 and P4 of the size-policy study in the folds and with the fit loop of THIS module: {"P0": outputs (no fit), "P2": lofo_bias result, "P4": lofo_grid result}."""
    fit = fit.reset_index(drop=True)
    vs, vc, vp = fit["geom_vol_ml"].to_numpy(float), fit["dual_v_carve"].to_numpy(float), fit["dual_v_plane"].to_numpy(float)
    vt = fit["true_vol_ml"].to_numpy(float)
    fam = fit["family"].astype(str).to_numpy()
    masks = fold_train_masks(fit, scene_map)
    return {"P0": SP.apply("P0", {}, vs, vc, vp), "P2": lofo_bias(fit, fam, masks),
            "P4": lofo_grid(p4_grid(), lambda p: SP.apply("P4", {"tau": p[0], "k": p[1]}, vs, vc, vp), vt, fam, masks)}


def scores_row(sb: dict, arm: str) -> dict:
    """The numeric columns of results/sizepolicy/scores.csv for one arm, from a score block (FB.score_block over the arms P0, P2, P4 with the pairs of IDENT_PAIRS)."""
    r = {"score": sb["score"][arm]}
    for kind, tag in (("family", "fam"), ("scene", "scn")):
        c = sb["score_ci"][kind][arm]
        r[f"score_{tag}_lo"], r[f"score_{tag}_hi"] = c["lo"], c["hi"]
        for t, v in sb["table_ci"][kind][arm].items():
            r[t] = v["median"]
            r[f"{t}_{tag}_lo"], r[f"{t}_{tag}_hi"] = v["lo"], v["hi"]
        for ref in ("P0", "P2"):
            d = sb["diff"][kind][f"{arm}-{ref}"]
            r[f"d_{ref}"] = d["diff"]
            r[f"d_{ref}_{tag}_lo"], r[f"d_{ref}_{tag}_hi"] = d["lo"], d["hi"]
    return r


def same_number(mine, pub, rtol: float = RTOL_IDENTITY) -> bool:
    mine, pub = float(mine), float(pub)
    if np.isnan(mine) or np.isnan(pub):
        return bool(np.isnan(mine) and np.isnan(pub))
    return bool(abs(mine - pub) <= rtol * max(1.0, abs(pub)))


def load_published(pub_dir: Path = PUB) -> dict:
    """The targets of the identity gate, as published by the size-policy study (read-only)."""
    pub_dir = Path(pub_dir)
    sel = json.loads((pub_dir / "selection.json").read_text())["provenance"]
    return {"folds": pd.read_csv(pub_dir / "lofo_folds.csv"), "scores": pd.read_csv(pub_dir / "scores.csv", float_precision="round_trip"),
            "deployed": json.loads((pub_dir / "deployed_params.json").read_text()), "fit_rows_sha256": sel["fit_rows_sha256"], "n_fit_rows": int(sel["n_fit_rows"]),
            "files": {f: FB.sha256_file(pub_dir / f) for f in ("lofo_folds.csv", "scores.csv", "deployed_params.json", "selection.json")}}


def identity_record(fit: pd.DataFrame, scene_map: dict, pub: dict, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """Reproduce the published numbers of P2 and P4 (and P0 as an extra) from `fit` with this module's folds and fit loop, and compare: the number of folds and (family, n_train, n_test) of each fold;
    the out-of-fold outputs element by element against eval.size_policy_study.lofo_outputs on the same rows; the all-rows parameters; the hash of the FIT rows; every score and interval column of
    results/sizepolicy/scores.csv.  The per-fold parameters of the study were never published: this record holds those of THIS loop for the record.  `all_equal` is the verdict."""
    from eval import size_policy_run as RUN
    fit = fit.reset_index(drop=True)
    mine = lofo_study_policies(fit, scene_map)
    rec_ref = []
    ref = SS.lofo_outputs(fit, scene_map, policies=("P2", "P4"), record=rec_ref)
    out = {"B": int(B), "seeds": {"family": seeds[0], "scene": seeds[1]}, "loop_sha256": loop_sha256(), "n_fit_rows": int(len(fit)), "n_fit_rows_published": int(pub["n_fit_rows"]),
           "fit_rows_sha256": {"recomputed": RUN.fit_rows_sha256(fit), "published": pub["fit_rows_sha256"]}}
    out["fit_rows_sha256"]["equal"] = out["fit_rows_sha256"]["recomputed"] == out["fit_rows_sha256"]["published"]
    pf = pub["folds"]
    got = [(r["family"], r["n_train"], r["n_test"]) for r in mine["P4"]["folds"]]
    want = list(zip(pf["family"].astype(str), pf["n_train_rows"].astype(int), pf["n_test_rows"].astype(int)))
    bad = [{"mine": g, "published": w} for g, w in zip(got, want) if g != w]
    out["folds"] = {"n_folds": len(got), "n_folds_published": len(want), "families_in_the_same_order": [g[0] for g in got] == [w[0] for w in want], "differences": bad,
                    "equal": bool(len(got) == len(want) and not bad), "study_record_equal": bool(got == [tuple(x) for x in rec_ref])}
    ctl = fit["family"].astype(str).to_numpy()
    n_all = len(ctl)
    without = {f: int(n_all - (ctl == f).sum()) for f in sorted(set(ctl))}                   # a fold that leaves the family out but keeps every scene
    out["control_without_the_scene_rule"] = {"folds_whose_size_differs_from_the_published": int(sum(without[w[0]] != w[1] for w in want if w[0] in without)),
                                             "note": "fold sizes if only the family were left out: the gate would see a missing scene rule"}
    out["control_without_the_scene_rule"]["has_teeth"] = bool(out["control_without_the_scene_rule"]["folds_whose_size_differs_from_the_published"] > 0)
    out["oof"] = {}
    for p in ("P2", "P4"):
        a, b = mine[p]["oof"], ref[p]
        out["oof"][p] = {"n": int(len(a)), "n_unequal": int((a != b).sum()), "max_abs_diff": float(np.max(np.abs(a - b))), "equal": bool(np.array_equal(a, b))}
    dep = pub["deployed"]
    out["deployed"] = {"P2": {"b": mine["P2"]["deployed"]["params"][0], "b_published": dep["P2"]["b"], "n": mine["P2"]["deployed"]["n"], "n_published": dep["P2"]["n"],
                              "objective": mine["P2"]["deployed"]["objective"], "objective_published": dep["P2"]["objective"]},
                       "P4": {"tau": mine["P4"]["deployed"]["params"][0], "k": mine["P4"]["deployed"]["params"][1], "tau_published": dep["P4"]["tau"], "k_published": dep["P4"]["k"],
                              "n": mine["P4"]["deployed"]["n"], "n_published": dep["P4"]["n"], "objective": mine["P4"]["deployed"]["objective"], "objective_published": dep["P4"]["objective"]}}
    d2, d4 = out["deployed"]["P2"], out["deployed"]["P4"]
    d2["equal"] = bool(same_number(d2["b"], d2["b_published"]) and d2["n"] == d2["n_published"] and same_number(d2["objective"], d2["objective_published"]))
    d4["equal"] = bool(same_number(d4["tau"], d4["tau_published"]) and same_number(d4["k"], d4["k_published"]) and d4["n"] == d4["n_published"] and same_number(d4["objective"], d4["objective_published"]))
    outs = {"P0": mine["P0"], "P2": mine["P2"]["oof"], "P4": mine["P4"]["oof"]}
    sb = FB.score_block(fit, outs, IDENT_PAIRS, B, seeds)
    ps = pub["scores"].set_index("policy")
    out["scores"], n_req, n_eq = {}, 0, 0
    for arm in IDENT_ARMS:
        row, cols = scores_row(sb, arm), {}
        for c, v in row.items():
            p = float(ps.loc[arm, c])
            cols[c] = {"mine": v, "published": p, "abs_diff": abs(v - p), "equal": same_number(v, p), "bitwise_equal": bool(v == p)}
        txt = {"mine": FB.RP.params_text(arm, {"P0": {}, "P2": {"b": d2["b"]}, "P4": {"tau": d4["tau"], "k": d4["k"]}}[arm]), "published": str(ps.loc[arm, "params"])}
        txt["equal"] = txt["mine"] == txt["published"]
        out["scores"][arm] = {"columns": cols, "params_text": txt, "required": arm != "P0", "n_equal": int(sum(c["equal"] for c in cols.values())), "n_columns": len(cols),
                              "n_bitwise_equal": int(sum(c["bitwise_equal"] for c in cols.values()))}
        if arm != "P0":
            n_req += len(cols)
            n_eq += out["scores"][arm]["n_equal"]
    out["per_fold_parameters"] = {"note": "the size-policy study never published its per-fold parameters (lofo_folds.csv has family, n_train_rows, n_test_rows only); these are the ones of this module's loop, for the record",
                                  "P2": [{"family": r["family"], "b": r["params"][0]} for r in mine["P2"]["folds"]],
                                  "P4": [{"family": r["family"], "tau": r["params"][0], "k": r["params"][1], "objective": r["objective"]} for r in mine["P4"]["folds"]]}
    out["n_numbers_required"], out["n_equal_required"] = int(n_req), int(n_eq)
    out["all_equal"] = bool(out["fit_rows_sha256"]["equal"] and out["n_fit_rows"] == out["n_fit_rows_published"] and out["folds"]["equal"] and out["folds"]["study_record_equal"]
                            and all(v["equal"] for v in out["oof"].values()) and d2["equal"] and d4["equal"] and n_eq == n_req
                            and all(out["scores"][a]["params_text"]["equal"] for a in ("P2", "P4")) and out["control_without_the_scene_rule"]["has_teeth"])
    return out


def check_no_hold(fit: pd.DataFrame, names) -> None:
    """No row of a HOLD family (and no row flagged HOLD) may be among the rows that a fit sees."""
    bad = sorted(set(fit["family"].astype(str)) & set(map(str, names)))
    if bad:
        raise ValueError(f"HOLD families among the FIT rows: {bad}")
    if "hold" in fit and (fit["hold"].astype(int) != 0).any():
        raise ValueError("a row flagged HOLD is among the FIT rows")


def load_rows3(path: Path = None, keep_hold: bool = False, repo: Path = REPO) -> FB.Rows:
    """Stage 1's loader on the rows of this stage (the two added columns ride along); the HOLD rows are dropped unless asked for, and checked to be out of the FIT rows."""
    from eval import szp_meta as META
    rows = FB.load_rows(Path(path or (OUT / "rows_slim3.csv.gz")), keep_hold=keep_hold, repo=repo)
    check_no_hold(rows.fit, META.hold_list(repo))
    return rows


def stage_identity(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC, pub_dir: Path = PUB) -> dict:
    require_declaration(repo, doc, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    bad = [] if allow_dirty else FB.uncommitted([out / "rows_slim3.csv.gz", out / "SOURCES.json"], repo)
    if bad:
        _fail("the rows of this stage are not committed: " + "; ".join(bad))
    rows = load_rows3(out / "rows_slim3.csv.gz", repo=repo)
    scene_map = SS.scene_family_map(read_slim3(out / "rows_slim3.csv.gz"))
    t0 = time.time()
    rec = identity_record(rows.fit, scene_map, load_published(pub_dir), B)
    rec.update({"stage": "identity", "code": code, "declaration_sha256": DECL3_SHA256, "rows_slim3_sha256": FB.sha256_file(out / "rows_slim3.csv.gz"), "published_files_sha256": load_published(pub_dir)["files"],
                "rows_summary": rows.summary, "seconds": round(time.time() - t0, 1)})
    FB.dump(rec, out / "identity.json")
    return rec


# ------------------------------------------------------------------ fit stage and the units of the read-outs
UNITS3 = ("FIT_T2_ip", "FIT_T2_v3b", "FIT_T0_ip", "FIT_T0_v3b", "C_T2_ip", "D_T0_ip", "D_T2_ip")
FIT_UNITS3 = {"FIT_T2_ip": ("T2", "ip"), "FIT_T2_v3b": ("T2", "v3b"), "FIT_T0_ip": ("T0", "ip"), "FIT_T0_v3b": ("T0", "v3b")}
STRAT_BY = ("all", "band", "path", "nbr")
SHOWN = SHOW_ORDER + ("C1", "C2", "R0", "P2")
SENSOR_NAMES = {"ip": "iphone_v2", "v3b": "lidar_v3b"}


def oof_outputs(fit: pd.DataFrame, fits: dict) -> dict:
    """{arm: volumes of the FIT rows}: the out-of-fold outputs of the eight candidates and P2, and R0, C2, C1 (no fit)."""
    out = {cid: np.asarray(fits[cid]["oof"], float) for cid in CAND_ORDER}
    out["P2"] = np.asarray(fits["P2"]["oof"], float)
    out.update(reference_volumes(fit))
    return out


def unit_data(rows: FB.Rows, fits: dict) -> dict:
    """{unit: (frame, {arm: volumes})}: the FIT units out of fold; the validation plates C_T2_ip and the older plates D (without the HOLD-family item) with the numbers fitted on all FIT rows.  `CV` (the
    carve, unfloored) is added to every unit for the read-outs of d."""
    fit = rows.fit.reset_index(drop=True)
    oof = oof_outputs(fit, fits)
    out = {}
    for unit, (cap, sen) in FIT_UNITS3.items():
        m = SS.table_mask(fit, cap, sen)
        d = fit[m].reset_index(drop=True)
        o = {a: np.asarray(v)[m] for a, v in oof.items()}
        o["CV"] = d["dual_v_carve"].to_numpy(float)
        out[unit] = (d, o)
    for unit in ("C_T2_ip", "D_T0_ip", "D_T2_ip"):
        d = rows.units[unit].reset_index(drop=True)
        o = deployed_volumes(d, fits)
        o["CV"] = d["dual_v_carve"].to_numpy(float)
        out[unit] = (d, o)
    return out


def _tup(x):
    return [float(v) for v in x]


def fit_record(fit: pd.DataFrame, fits: dict, sources: dict) -> dict:
    """The fitted numbers of every candidate and P2: per fold (family, numbers, training objective, fold sizes) and on all FIT rows, with the hash of the out-of-fold outputs."""
    rec = {"n_fit_rows": int(len(fit)), "fit_rows_sha256": None, "sources": sources, "candidates": {}}
    from eval import size_policy_run as RUN
    rec["fit_rows_sha256"] = RUN.fit_rows_sha256(fit)
    for cid in list(CAND_ORDER) + ["P2"]:
        r = fits[cid]
        rec["candidates"][cid] = {"param_names": list(PARAM_NAMES.get(cid, ("b",))), "n_fitted": N_FITTED.get(cid, 1),
                                  "folds": [{"family": f["family"], "params": _tup(f["params"]), "objective": float(f["objective"]), "n_train": f["n_train"], "n_test": f["n_test"]} for f in r["folds"]],
                                  "deployed": {"params": _tup(r["deployed"]["params"]), "objective": float(r["deployed"]["objective"]), "n": r["deployed"]["n"]},
                                  "oof_sha256": FB.sha256_bytes(np.asarray(r["oof"], float).tobytes())}
    return rec


def oof_frame(fit: pd.DataFrame, fits: dict) -> pd.DataFrame:
    d = fit[["celltag", "scene", "item_id", "family", "capture", "sensor"]].copy()
    for a, v in oof_outputs(fit, fits).items():
        d[a] = v
    return d


def stage_fit(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    rows = load_rows3(out / "rows_slim3.csv.gz", repo=repo)
    scene_map = SS.scene_family_map(read_slim3(out / "rows_slim3.csv.gz"))
    fits = fit_candidates(rows.fit, scene_map)
    rec = fit_record(rows.fit, fits, {"rows_slim3_sha256": FB.sha256_file(out / "rows_slim3.csv.gz")})
    rec["code"] = code
    FB.dump(rec, out / "fit3.json")
    text = oof_frame(rows.fit, fits).to_csv(index=False)
    (out / "oof3.csv.gz").write_bytes(gz_bytes(text))
    return rec


def load_fits(out: Path, rows: FB.Rows, repo: Path = REPO) -> dict:
    """The fits of the stage, recomputed from the rows with the certified fold builder and fit loop and checked against fit3.json (hash of every out-of-fold output, every fold's numbers)."""
    scene_map = SS.scene_family_map(read_slim3(Path(out) / "rows_slim3.csv.gz"))
    fits = fit_candidates(rows.fit, scene_map)
    rec = json.loads((Path(out) / "fit3.json").read_text())
    now = fit_record(rows.fit, fits, rec["sources"])
    if now["fit_rows_sha256"] != rec["fit_rows_sha256"] or now["n_fit_rows"] != rec["n_fit_rows"]:
        _fail("fit3.json was made on other FIT rows")
    for cid in list(CAND_ORDER) + ["P2"]:
        if now["candidates"][cid] != rec["candidates"][cid]:
            _fail(f"the fit of {cid} recomputed from the rows differs from fit3.json")
    return fits


# ------------------------------------------------------------------ read-out tables (7.6, 7.9, 7.10 item 4)
def strata_tables(units: dict, arms=SHOWN) -> pd.DataFrame:
    """Per unit, per stratum (all, size band of the true volume, gate path, neighbour) and arm: n, n_scenes, n_families, median APE, signed median, mean APE, mean signed, p90, share with APE up to 10
    percent and the difference of the median APE to R0 (FB.stats_table)."""
    parts = []
    for unit, (d, outs) in units.items():
        if len(d) == 0:
            continue
        d = d.assign(all="all")
        for by in STRAT_BY:
            t = FB.stats_table(d, {a: outs[a] for a in arms}, arms, [by])
            t = t.rename(columns={by: "group", "policy": "arm"})
            t["group"] = t["group"].astype(str)
            t.insert(0, "unit", unit)
            t.insert(1, "by", by)
            parts.append(t)
    return pd.concat(parts, ignore_index=True)


def plates_tables(units: dict, arms=SHOWN) -> pd.DataFrame:
    """Per-plate totals per unit, group of plates (all, carve plates, plane plates) and arm: plates, items, median total APE, signed median, mean total APE (no intervals: a read-out)."""
    rows = []
    for unit, (d, outs) in units.items():
        if len(d) == 0:
            continue
        pt = {a: FB.plate_totals(d["scene"], outs[a], d["true_vol_ml"]) for a in arms}
        scenes = pt[arms[0]]["scene"].to_numpy()
        path = d.groupby(d["scene"].astype(str))["dual_path_plane"].agg(["min", "max"]).loc[scenes]
        if (path["min"] != path["max"]).any():
            raise ValueError("a plate has items on both gate paths")
        p = path["min"].to_numpy(int)
        for gname, m in (("all", np.ones(len(scenes), bool)), ("carve plates", p == 0), ("plane plates", p == 1)):
            if not m.any():
                continue
            for a in arms:
                e, s = pt[a]["ape"].to_numpy()[m], pt[a]["signed"].to_numpy()[m]
                rows.append({"unit": unit, "group": gname, "arm": a, "n_plates": int(m.sum()), "n_items": int(pt[a]["n_items"].to_numpy()[m].sum()), "median_ape": float(np.median(e)),
                             "median_signed": float(np.median(s)), "mean_ape": float(np.mean(e))})
    return pd.DataFrame(rows)


def ranks(x) -> np.ndarray:
    """Average ranks (1 = smallest; ties share the mean of their positions), numpy only."""
    x = np.asarray(x, float)
    order = np.argsort(x, kind="mergesort")
    uniq, start, counts = np.unique(x[order], return_index=True, return_counts=True)
    r = np.empty(len(x))
    r[order] = np.repeat(start + (counts + 1) / 2.0, counts)
    return r


def spearman(x, y) -> float:
    """Spearman rank correlation = Pearson correlation of the average ranks; NaN when either side is constant."""
    rx, ry = ranks(x), ranks(y)
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def quartile_bins(q) -> tuple:
    """(bin index 0..3 per value, -1 for a non-finite value; the three edges): quartile edges of the finite values (numpy percentiles), an edge value goes to the upper bin."""
    q = np.asarray(q, float)
    fin = np.isfinite(q)
    edges = np.percentile(q[fin], [25, 50, 75])
    b = np.searchsorted(edges, q, side="right")
    b = np.where(fin, b, -1)
    return b, edges


def layer_table(df: pd.DataFrame, v, sensor: str) -> pd.DataFrame:
    """The layer itself on the rows of one table (T2 FIT rows of a sensor model): d = 10 (V - Vt) / A in mm of the volumes `v` (the carve) against the carve consistency s, the median height of the item,
    S / A, the dish-offset flag and the neighbour flag.  s, height and S / A in quartile bins of the rows of the table (7.10 item 4) with n items, n plates and median [q25, q75] of d, and the Spearman
    rank correlation of d with the quantity (row `all`); the flags by category."""
    df = df.reset_index(drop=True)
    d = FB.equivalent_thickness(v, df["true_vol_ml"].to_numpy(float), df["f_footprint_cm2"].to_numpy(float))
    scene = df["scene"].astype(str).to_numpy()
    quantities = {"s (mm)": df["dual_sigma_mm"].to_numpy(float), "height (mm)": df["height_med_mm"].to_numpy(float),
                  "S / A": df["dual_interface_cm2"].to_numpy(float) / df["f_footprint_cm2"].to_numpy(float)}
    rows = []

    def row(quantity, label, m, lo=float("nan"), hi=float("nan"), rho=float("nan")):
        r = {"sensor": sensor, "quantity": quantity, "bin": label, "q_min": lo, "q_max": hi, "n_items": int(m.sum()), "n_plates": int(len(set(scene[m]))), "spearman_rho": rho}
        if m.any():
            q = np.percentile(d[m], [25, 50, 75])
            r.update({"d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2])})
        rows.append(r)
    for name, q in quantities.items():
        b, edges = quartile_bins(q)
        fin = np.isfinite(q)
        row(name, "all", fin, float(q[fin].min()), float(q[fin].max()), spearman(q[fin], d[fin]))
        for k in range(4):
            m = b == k
            row(name, f"Q{k + 1}", m, float(q[m].min()) if m.any() else float("nan"), float(q[m].max()) if m.any() else float("nan"))
        if (~fin).any():
            row(name, "missing", ~fin)
    for name, col in (("dish offset", "dish"), ("neighbour", "nbr")):
        cat = df[col].astype(str).to_numpy()
        for c in sorted(set(cat)):
            row(name, c, cat == c)
    return pd.DataFrame(rows)


def facts_sa(units: dict) -> dict:
    """Facts for expectation (g): per sensor model, the median S / A of the T2 FIT items below 20 mL and of those of 20 mL and above (true volume)."""
    out = {}
    for sen in SENSORS:
        d = units[f"FIT_T2_{sen}"][0]
        sa = d["dual_interface_cm2"].to_numpy(float) / d["f_footprint_cm2"].to_numpy(float)
        small = d["true_vol_ml"].to_numpy(float) < G_BELOW_ML
        out[sen] = {"median_below": float(np.median(sa[small])), "median_rest": float(np.median(sa[~small])), "n_below": int(small.sum()), "n_rest": int((~small).sum())}
    return out


def stage_tables(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> None:
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    out = Path(out)
    rows = load_rows3(out / "rows_slim3.csv.gz", repo=repo)
    fits = load_fits(out, rows, repo)
    units = unit_data(rows, fits)
    strata_tables(units).to_csv(out / "strata3.csv", index=False)
    plates_tables(units).to_csv(out / "plates3.csv", index=False)
    parts, th = [], []
    for sen in SENSORS:
        d, o = units[f"FIT_T2_{sen}"]
        parts.append(layer_table(d, o["CV"], sen))
        t = FB.thickness_table(d, o, arms=("CV", "C2", "L1", "L2", "L6", "L4"))
        t.insert(0, "sensor", sen)
        th.append(t)
    pd.concat(parts, ignore_index=True).to_csv(out / "layer3.csv", index=False)
    pd.concat(th, ignore_index=True).to_csv(out / "thickness3.csv", index=False)
    FB.dump({"sa": facts_sa(units), "units": {u: int(len(units[u][0])) for u in units}}, out / "readout3.json")


# ------------------------------------------------------------------ transfer check (7.7, 7.10 item 5): the four real item-scan cells
REAL_RUNS = Path("/home/nate/data/foodseg_main/sizepolicy/real")
REAL_CELLS_PUB = REPO / "results/sizepolicy/real_cells.csv"
REAL_CANDS = ("L1", "L2", "L3", "L4", "L5")                    # L6 to L8 need the carve-boundary area, which the stored real runs do not hold: no read-out
REAL_ARMS = ("R0", "C2", "C1", "P2") + REAL_CANDS
REAL_COLS = ("scan", "item", "truth_ml", "vs", "vc", "vp", "area_cm2", "sigma_mm")


def build_real_cells(runs: Path = REAL_RUNS, cells_csv: Path = REAL_CELLS_PUB, tol_ml: float = 1e-9) -> tuple:
    """The four real item-scan cells with the label-free inputs of the corrections: Vs and Vp from the stock (auto) run, Vc from the forced-carve run, the footprint `footprint_cm2` of the item and the gate's
    depth-noise estimate `gate.sigma_mm` (the quantity that `dual_sigma_mm` holds per plate) of the run; the truth (weighed mass over handbook density) from the committed real_cells.csv.  The three volumes
    must equal those of real_cells.csv, the footprint and sigma must agree between the two runs of a scan.  Returns (DataFrame with REAL_COLS, {file: sha256})."""
    runs = Path(runs)
    pub = pd.read_csv(cells_csv, float_precision="round_trip")
    rows, src = [], {"results/sizepolicy/real_cells.csv": FB.sha256_file(cells_csv)}
    for scan in sorted(set(pub["scan"].astype(str))):
        got = {}
        for mode in ("auto", "carve"):
            fs = sorted(runs.glob(f"{scan}*__nall_p0_{mode}.json"))
            if len(fs) != 1:
                raise FileNotFoundError(f"{len(fs)} run files of {scan} ({mode}) under {runs}; exactly one is needed")
            j = json.loads(fs[0].read_text())
            if "error" in j:
                raise RuntimeError(f"{fs[0].name}: {j['error']}")
            got[mode] = j
            src[fs[0].name] = FB.sha256_file(fs[0])
        if got["auto"]["gate"]["sigma_mm"] != got["carve"]["gate"]["sigma_mm"]:
            raise ValueError(f"{scan}: sigma differs between the auto and the carve run")
        for _, c in pub[pub["scan"].astype(str) == scan].iterrows():
            a = {i["name"]: i for i in got["auto"]["items"]}[c["item"]]
            f = {i["name"]: i for i in got["carve"]["items"]}[c["item"]]
            if a["footprint_cm2"] != f["footprint_cm2"]:
                raise ValueError(f"{scan} {c['item']}: footprint differs between the runs")
            r = {"scan": scan, "item": str(c["item"]), "truth_ml": float(c["truth_ml"]), "vs": float(a["volume_ml"]), "vc": float(f["volume_ml"]), "vp": float(a["volume_plane_ml"]),
                 "area_cm2": float(a["footprint_cm2"]), "sigma_mm": float(got["auto"]["gate"]["sigma_mm"])}
            for k_run, k_pub in (("vs", "vs"), ("vc", "vc"), ("vp", "vp")):
                if abs(r[k_run] - float(c[k_pub])) > tol_ml:
                    raise ValueError(f"{scan} {c['item']}: {k_run} of the run differs from real_cells.csv by more than {tol_ml}")
            rows.append(r)
    chk = runs / "check.json"
    if chk.exists():
        src["check.json"] = FB.sha256_file(chk)
    return pd.DataFrame(rows)[list(REAL_COLS)], src


def seen_on_real(median_d_real: float, d_sim: float, fraction: float = SIM_FRACTION_SEEN) -> bool:
    """Reading W8: the simulated layer is seen on the real cells if their median d of the carve is at least `fraction` of the simulated median d of the carve at 80 mL and above (iphone_v2)."""
    return bool(median_d_real >= fraction * d_sim - TOL)


def real_readout(cells: pd.DataFrame, deployed: dict, sim: dict) -> dict:
    """The transfer check on the four cells.  `deployed` = {candidate: numbers fitted on all FIT rows, "P2": (b,)}; `sim` = {"carve": {sensor: median d, T2 FIT, 80 mL and above}, "plane": {...}}.  d = 10 (V - Vt) / A
    in mm of the carve and of plane closing; the APE and signed error of R0, C2, C1, P2 and L1 to L5 (L6 to L8: no read-out, the boundary area is not stored); the share of the true volume that L1 removes."""
    vt, vs, vc, vp = (cells[c].to_numpy(float) for c in ("truth_ml", "vs", "vc", "vp"))
    A, s = cells["area_cm2"].to_numpy(float), cells["sigma_mm"].to_numpy(float)
    X = {"vc": vc, "vp": vp, "area": A, "sigma": s, "iface": np.full(len(vc), np.nan)}
    vols = {"R0": vs, "C2": vp, "C1": log_blend(vp, vc, FB.W_C1), "P2": SP.apply("P2", {"b": float(deployed["P2"][0])}, vs, vs, vs)}
    for cid in REAL_CANDS:
        vols[cid] = candidate(cid, tuple(deployed[cid]), X)
    d_carve, d_plane = FB.equivalent_thickness(vc, vt, A), FB.equivalent_thickness(vp, vt, A)
    per = []
    for i in range(len(cells)):
        r = {"scan": cells["scan"].iloc[i], "item": cells["item"].iloc[i], "truth_ml": float(vt[i]), "area_cm2": float(A[i]), "sigma_mm": float(s[i]), "d_carve_mm": float(d_carve[i]), "d_plane_mm": float(d_plane[i]),
             "l1_removed_pct_of_truth": float(100.0 * (vc[i] - vols["L1"][i]) / vt[i])}
        for a in REAL_ARMS:
            r[f"{a}_ml"], r[f"{a}_ape"], r[f"{a}_signed"] = float(vols[a][i]), float(SP.ape(vols[a][i], vt[i])), float(SP.signed(vols[a][i], vt[i]))
        per.append(r)
    arms = {a: {"median_ape": _med_ape(vols[a], vt), "median_signed": _med_signed(vols[a], vt), "mean_ape": float(np.mean(SP.ape(vols[a], vt)))} for a in REAL_ARMS}
    med_d = float(np.median(d_carve))
    return {"n_cells": int(len(cells)), "per_cell": per, "median_d_carve_mm": med_d, "median_d_plane_mm": float(np.median(d_plane)), "arms": arms,
            "sim_d_carve_ge80_mm": dict(sim["carve"]), "sim_d_plane_ge80_mm": dict(sim["plane"]), "median_l1_removed_pct": float(np.median([r["l1_removed_pct_of_truth"] for r in per])),
            "seen": seen_on_real(med_d, sim["carve"]["ip"]), "seen_fraction": SIM_FRACTION_SEEN, "deployed": {k: list(map(float, v)) for k, v in deployed.items() if k in REAL_CANDS or k == "P2"},
            "not_computed": {"L6": "no carve-boundary area", "L7": "no carve-boundary area", "L8": "no carve-boundary area"}}


def sim_d_from_thickness(th: pd.DataFrame) -> dict:
    """The simulated medians of d at 80 mL and above (T2 FIT, all dish-offset flags) of the carve (arm CV) and of plane closing (arm C2), per sensor model, from the thickness table of this stage."""
    out = {"carve": {}, "plane": {}}
    for sen in SENSORS:
        for key, arm in (("carve", "CV"), ("plane", "C2")):
            x = th[(th["sensor"] == sen) & (th["band"] == SS.BAND_LABELS[-1]) & (th["dish"] == "all") & (th["arm"] == arm)]
            out[key][sen] = float(x["d_median_mm"].iloc[0])
    return out


def stage_real(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC, runs: Path = REAL_RUNS) -> dict:
    """real_cells3.csv (the label-free inputs and the truth of the four cells, committed so that the transfer check can be re-derived from the repository) and real3.json."""
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    cells, src = build_real_cells(runs)
    cells.to_csv(out / "real_cells3.csv", index=False)
    fit = json.loads((out / "fit3.json").read_text())
    sim = sim_d_from_thickness(pd.read_csv(out / "thickness3.csv"))
    deployed = {cid: fit["candidates"][cid]["deployed"]["params"] for cid in list(CAND_ORDER) + ["P2"]}
    rec = real_readout(pd.read_csv(out / "real_cells3.csv", float_precision="round_trip"), deployed, sim)
    rec.update({"stage": "real", "code": code, "sources_sha256": src, "real_cells3_sha256": FB.sha256_file(out / "real_cells3.csv")})
    FB.dump(rec, out / "real3.json")
    return rec


# ------------------------------------------------------------------ expectations of 7.8 and 7.9, judged mechanically (7.10 item 3)
A_T_LO, A_T_HI = 2.0, 3.0
B_SCORE_LO, B_SCORE_HI = 9.0, 12.0
C_LO, C_HI = 30.0, 80.0
E_BEST = ("L4", "L5", "L8")
E_MARGIN_PP = 1.0
E_SELECTED = ("L1", "L4")
F_D_LO, F_D_HI = 0.5, 1.5
F_SIGNED_LO, F_SIGNED_HI = -10.0, -1.0
EXPECT_IDS = ("a", "b", "c", "d", "e1", "e2", "e3", "f1", "f2", "g")
EXPECT_TEXT = {"a": "L1 fits t between 2.0 and 3.0 mm in every fold", "b": "L1's score is below C2's 12.70, between 9 and 12",
               "c": "below 10 mL L1's median APE is between 30 and 80 % (against about 157)", "d": "L2 is not better than L1",
               "e1": "L4 or L5 is the best candidate (planner's reading, 7.10: L4, L5 or L8)", "e2": "the best candidate leads by a small margin (planner's reading, 7.10: below 1.0 point)",
               "e3": "the selection rule returns L1 or L4",
               "f1": "on the real cells the carve's d is about 1 mm, below the simulated 2.1 mm", "f2": "a layer fitted here over-corrects the real cells by a few per cent",
               "g": "L6 or L7 fits better than L1 below 20 mL only if small items have a large carve boundary for their footprint"}


def reading_texts() -> dict:
    """The mechanical reading of every expectation, built from the constants above (the document block `readings3` prints these)."""
    return {
        "a": f"all fold values of t of L1 (one t per fold) lie in [{A_T_LO}, {A_T_HI}] mm, inclusive",
        "b": f"{B_SCORE_LO:g} <= score(L1) <= {B_SCORE_HI:g} (inclusive) and score(L1) < score(C2) (strict); scores out of fold",
        "c": f"the median APE of L1 on the T2 FIT items below 10 mL (out of fold) lies in [{C_LO:g}, {C_HI:g}] percent under both sensor models, inclusive",
        "d": "score(L2) >= score(L1): L2 is not lower than L1",
        "e1": f"the lowest candidate score belongs to {', '.join(E_BEST)} (ties: the earlier in the list)",
        "e2": f"the second-lowest candidate score minus the lowest is below {E_MARGIN_PP:g} point (strict)",
        "e3": f"the selection rule of 7.5 applied once to all eight candidates, before any guard, returns {' or '.join(E_SELECTED)}",
        "f1": f"the median d of the carve over the four real cells lies in [{F_D_LO}, {F_D_HI}] mm (inclusive) and below the simulated median d of the carve at 80 mL and above under iphone_v2 (strict)",
        "f2": f"the median signed error of L1 (numbers fitted on all FIT rows) over the four real cells lies in [{F_SIGNED_LO:g}, {F_SIGNED_HI:g}] percent (inclusive); not judged when the real inputs are missing",
        "g": (f"condition: under both sensor models the median S / A of the T2 FIT items below {G_BELOW_ML:g} mL is above that of the items of {G_BELOW_ML:g} mL and above (strict); if it is not, 'condition not met' "
              f"and nothing is judged; if it is, judged: for each of the bands below 10 mL and 10 to 20 mL and each sensor model, the lower median APE of L6 and L7 is below that of L1 (strict, four comparisons, all must hold)"),
    }


def judge_expectations(f: dict) -> list:
    """The expectations as rows {id, verdict (held / failed / condition not met / not judged), came_out}.  `f` = {l1_fold_t, scores, band_medians {sensor: {band: {arm: median APE}}}, first_selected, sa {sensor:
    {median_below, median_rest}}, real {median_d_carve, sim_d_carve_ge80_ip, median_l1_signed} or None}."""
    rows = []

    def add(i, ok, text, verdict=None):
        rows.append({"id": i, "verdict": verdict or ("held" if ok else "failed"), "came_out": text})
    t = np.asarray(f["l1_fold_t"], float)
    inside = (t >= A_T_LO - TOL) & (t <= A_T_HI + TOL)
    add("a", bool(inside.all()), f"t of L1 over {len(t)} folds: smallest {t.min():g}, largest {t.max():g}, {int((~inside).sum())} folds outside")
    sc = f["scores"]
    add("b", bool(B_SCORE_LO - TOL <= sc["L1"] <= B_SCORE_HI + TOL and sc["L1"] < sc["C2"]), f"score(L1) {sc['L1']:.2f}, score(C2) {sc['C2']:.2f}")
    small = {sen: f["band_medians"][sen][SS.BAND_LABELS[0]]["L1"] for sen in SENSORS}
    add("c", all(C_LO - TOL <= v <= C_HI + TOL for v in small.values()), "median APE of L1 below 10 mL: " + ", ".join(f"{SENSOR_NAMES[s]} {v:.1f}" for s, v in small.items()))
    add("d", bool(sc["L2"] >= sc["L1"] - TOL), f"score(L2) {sc['L2']:.2f}, score(L1) {sc['L1']:.2f}")
    order = sorted(CAND_ORDER, key=lambda c: (sc[c], CAND_ORDER.index(c)))
    best, margin = order[0], sc[order[1]] - sc[order[0]]
    add("e1", best in E_BEST, f"the lowest candidate score is {best} ({sc[best]:.2f})")
    add("e2", bool(margin < E_MARGIN_PP), f"{order[1]} ({sc[order[1]]:.2f}) follows {best} ({sc[best]:.2f}): margin {margin:.2f}")
    add("e3", f["first_selected"] in E_SELECTED, f"the selection rule returns {f['first_selected']}")
    r = f.get("real")
    if r is None:
        add("f1", False, "the real inputs are missing", "not judged")
        add("f2", False, "the real inputs are missing", "not judged")
    else:
        d = r["median_d_carve"]
        add("f1", bool(F_D_LO - TOL <= d <= F_D_HI + TOL and d < r["sim_d_carve_ge80_ip"]), f"median d of the carve on the four real cells {d:.2f} mm; simulated, 80 mL and above, iphone_v2: {r['sim_d_carve_ge80_ip']:.2f} mm")
        s1 = r["median_l1_signed"]
        add("f2", bool(F_SIGNED_LO - TOL <= s1 <= F_SIGNED_HI + TOL), f"median signed error of L1 on the four real cells {s1:+.1f} percent")
    sa = f["sa"]
    cond = all(sa[s]["median_below"] > sa[s]["median_rest"] for s in SENSORS)
    cond_txt = "; ".join(f"{SENSOR_NAMES[s]}: median S / A {sa[s]['median_below']:.2f} below {G_BELOW_ML:g} mL against {sa[s]['median_rest']:.2f} above" for s in SENSORS)
    if not cond:
        add("g", False, "condition not met: " + cond_txt, "condition not met")
    else:
        cmp = {f"{b}/{s}": (min(f["band_medians"][s][b]["L6"], f["band_medians"][s][b]["L7"]), f["band_medians"][s][b]["L1"]) for b in SMALL_BANDS for s in SENSORS}
        ok = all(a < b for a, b in cmp.values())
        add("g", ok, cond_txt + "; best of L6 and L7 against L1: " + ", ".join(f"{k} {a:.1f} against {b:.1f}" for k, (a, b) in cmp.items()))
    return rows


# ------------------------------------------------------------------ stage score: scores, intervals, guards, success numbers of every candidate
def core_numbers(rows: FB.Rows, fits: dict, B: int = B_DEFAULT) -> dict:
    """Everything 7.5 reads, for all eight candidates (the examined ones are picked from it by `examine_chain`): the score block (scores, table medians, family and scene intervals, paired differences to C2, P2,
    C1, R0), the four guards with their numbers, the success numbers under family clusters (they decide) and scene clusters (a read-out), the replicate shares of guard 3, the all-rows numbers."""
    from eval import size_policy_run as RUN
    fit = rows.fit.reset_index(drop=True)
    outs = oof_outputs(fit, fits)
    sb = score_all(fit, outs, B)
    val = rows.units["C_T2_ip"].reset_index(drop=True)
    val_vols = deployed_volumes(val, fits)
    return {"B": int(B), "seeds": {"family": SEED_FAMILY, "scene": SEED_SCENE}, "n_fit_rows": int(len(fit)), "fit_rows_sha256": RUN.fit_rows_sha256(fit), "n_validation_rows": int(len(val)),
            "score": sb, "guards": {c: guards_of(fit, outs, val, val_vols, c) for c in CAND_ORDER},
            "success_family": {c: success_of(sb["diff"]["family"], c) for c in CAND_ORDER}, "success_scene": {c: success_of(sb["diff"]["scene"], c) for c in CAND_ORDER},
            "guard3_shares": guard3_shares(fit, outs, CAND_ORDER, B), "first_selected": select_candidate(sb["score"])["selected"],
            "deployed": {cid: list(map(float, fits[cid]["deployed"]["params"])) for cid in list(CAND_ORDER) + ["P2"]}}


def stage_score(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    rows = load_rows3(out / "rows_slim3.csv.gz", repo=repo)
    fits = load_fits(out, rows, repo)
    t0 = time.time()
    core = core_numbers(rows, fits, B)
    core.update({"stage": "score", "code": code, "rows_slim3_sha256": FB.sha256_file(out / "rows_slim3.csv.gz"), "seconds": round(time.time() - t0, 1)})
    FB.dump(core, out / "core3.json")
    return core


def chain_of(core: dict) -> dict:
    """7.5 applied to the numbers of core3.json (a pure function of them)."""
    return examine_chain(core["score"]["score"], core["success_family"], core["guards"])


def seed_readout3(fit: pd.DataFrame, outs: dict, cluster: str, seeds, B: int, pairs) -> pd.DataFrame:
    """The 100-seed read-out of the success differences: at every seed one set of paired cluster draws (labels over ALL FIT rows) serves every arm of `pairs`; per seed and pair the point difference of the
    scores, the interval, and whether its upper end is below 0."""
    arms = sorted({x for p in pairs for x in p})
    rows = []
    for s in seeds:
        draws = SS.Draws(fit[cluster].astype(str), B, s)
        tb = SS.TableBoot(fit, {a: outs[a] for a in arms}, draws, cluster, SCORE_TABLES, policies=arms)
        for a, b in pairs:
            d = tb.score_diff(a, b)
            rows.append({"seed": int(s), "cluster": cluster, "pair": f"{a}-{b}", "diff": d["diff"], "lo": d["lo"], "hi": d["hi"]})
    df = pd.DataFrame(rows)
    df["upper_below_0"] = df["hi"] < 0
    return df


def seed_counts3(df: pd.DataFrame) -> dict:
    """Per pair: seeds, seeds whose upper end is below 0, the largest upper end and the smallest lower end."""
    return {p: {"n_seeds": int(len(g)), "upper_below_0": int(g["upper_below_0"].sum()), "hi_max": float(g["hi"].max()), "hi_min": float(g["hi"].min()), "lo_max": float(g["lo"].max())} for p, g in df.groupby("pair", sort=False)}


def stage_seeds(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC, seeds=SEEDS_100) -> dict:
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    core = json.loads((out / "core3.json").read_text())
    cands = [e["candidate"] for e in chain_of(core)["examined"]]
    rows = load_rows3(out / "rows_slim3.csv.gz", repo=repo)
    fits = load_fits(out, rows, repo)
    fit = rows.fit.reset_index(drop=True)
    outs = oof_outputs(fit, fits)
    pairs = [(c, r) for c in cands for r in ("C2", "P2")]
    rec = {"stage": "seeds", "code": code, "candidates": cands, "pairs": [f"{a}-{b}" for a, b in pairs], "B": int(B), "seeds": [int(s) for s in seeds]}
    for cluster in ("family", "scene"):
        df = seed_readout3(fit, outs, cluster, seeds, B, pairs)
        df.to_csv(out / f"seeds3_{cluster}.csv", index=False)
        rec[cluster] = seed_counts3(df)
    FB.dump(rec, out / "seeds3.json")
    return rec


# ------------------------------------------------------------------ rendering: every number of sections 8 to 13 sits in a generated block (markers `block3` / `end3`, so that the checks of stage 1 do not see them)
BLOCK3_RE = re.compile(r"<!-- block3: (\S+) -->\n.*?<!-- end3: \1 -->\n", re.S)


def block3(name: str, body: str) -> str:
    return f"<!-- block3: {name} -->\n{body.rstrip()}\n<!-- end3: {name} -->\n"


def parse_blocks3(text: str) -> dict:
    return {m.group(1): m.group(0) for m in BLOCK3_RE.finditer(text)}


def paste_blocks3(doc: str, blocks: dict) -> str:
    """Replace every <!-- block3: NAME --> ... <!-- end3: NAME --> region of the document by the generated block of that name; a region without a generated block is an error."""
    def sub(m):
        if m.group(1) not in blocks:
            raise KeyError(f"the document has a block region {m.group(1)!r} that TABLES3.md does not generate")
        return blocks[m.group(1)]
    return BLOCK3_RE.sub(sub, doc)


def tables_md3(blocks: dict) -> str:
    head = "# Generated tables of docs/FULL_PLATES.md, sections 8 to 13 (eval.fullplates_layer; every number of those sections is in one of these blocks)\n"
    return head + "\n" + "\n".join(blocks.values())


def md(df: pd.DataFrame, nd: int = 1) -> str:
    return FB.md(df, nd)


def ci_text(d: dict, nd: int = 2, signed: bool = False) -> str:
    return FB._ci(d["diff"] if "diff" in d else d["score"], d["lo"], d["hi"], nd, signed)


def short(h: str, n: int = 16) -> str:
    return str(h)[:n]


def render_rows3(src: dict) -> str:
    f = src["added_column_facts"]
    t = [("rows (every collected row, HOLD and unusable included)", src["slim3"]["rows"]), ("columns of stage 1's file", len(src["stage1"]["columns"])), ("columns of this file", len(src["slim3"]["columns"])),
         ("columns of stage 1 equal to stage 1's file in value and dtype", "yes" if src["every_stage1_column_equal"] else "no"),
         ("`dual_sigma_mm`: rows finite and positive", f["sigma_finite_positive"]), ("`dual_sigma_mm`: (cell, plate) groups, constant inside every group", f["sigma_groups_celltag_scene"]),
         ("`dual_sigma_mm` in mm: smallest, median, largest", f"{f['sigma_min']:.2f}, {f['sigma_median']:.2f}, {f['sigma_max']:.2f}"),
         ("`dual_interface_cm2`: rows finite and not negative", f["interface_finite_nonnegative"]), ("`dual_interface_cm2`: rows at zero", f["interface_zero_rows"]),
         ("`dual_interface_cm2` in cm^2: smallest, median, largest", f"{f['interface_min']:.2f}, {f['interface_median']:.2f}, {f['interface_max']:.2f}"),
         ("sha256 of rows_slim3.csv.gz (first 16)", short(src["slim3"]["sha256"])), ("sha256 of stage 1's rows_slim.csv.gz (first 16)", short(src["stage1"]["sha256"]))]
    t += [(f"sha256 of {k} (first 16); rows, columns", f"{short(v['sha256'])}; {v['rows']}, {v['columns']}") for k, v in src["sources"].items()]
    return "**Rows of stage 3 (`results/fullplates/stage3/rows_slim3.csv.gz`, `SOURCES.json`)**\n\n" + md(pd.DataFrame(t, columns=["item", "value"]), 0)


def render_identity3(ident: dict) -> str:
    fo, d2, d4 = ident["folds"], ident["deployed"]["P2"], ident["deployed"]["P4"]
    yn = lambda b: "yes" if b else "no"                                                      # noqa: E731
    t = [("folds (leave-one-family-out over the FIT rows)", ident["folds"]["n_folds_published"], fo["n_folds"], yn(fo["n_folds"] == fo["n_folds_published"])),
         ("(family, rows in training, rows in test) of every fold", "lofo_folds.csv", f"{len(fo['differences'])} folds differ", yn(fo["equal"])),
         ("FIT rows", ident["n_fit_rows_published"], ident["n_fit_rows"], yn(ident["n_fit_rows"] == ident["n_fit_rows_published"])),
         ("hash of the FIT rows (first 16)", short(ident["fit_rows_sha256"]["published"]), short(ident["fit_rows_sha256"]["recomputed"]), yn(ident["fit_rows_sha256"]["equal"])),
         ("P2, out-of-fold outputs against `lofo_outputs` of the study, element by element", "", f"{ident['oof']['P2']['n_unequal']} of {ident['oof']['P2']['n']} unequal", yn(ident["oof"]["P2"]["equal"])),
         ("P4, out-of-fold outputs against `lofo_outputs` of the study, element by element", "", f"{ident['oof']['P4']['n_unequal']} of {ident['oof']['P4']['n']} unequal", yn(ident["oof"]["P4"]["equal"])),
         ("P2, b fitted on all FIT rows", f"{d2['b_published']:.17g}", f"{d2['b']:.17g}", yn(d2["equal"])),
         ("P4, tau and k fitted on all FIT rows", f"{d4['tau_published']:g}, {d4['k_published']:g}", f"{d4['tau']:g}, {d4['k']:g}", yn(d4["equal"]))]
    for arm in ("P2", "P4", "P0"):
        s = ident["scores"][arm]
        t.append((f"{arm}, score and interval columns of scores.csv" + ("" if s["required"] else " (extra, not required)"), s["n_columns"], f"{s['n_equal']} equal, {s['n_bitwise_equal']} bit for bit", yn(s["n_equal"] == s["n_columns"])))
    t.append(("control: folds whose size would differ from the published one if only the family were left out", "", f"{ident['control_without_the_scene_rule']['folds_whose_size_differs_from_the_published']} of {fo['n_folds']}", yn(ident["control_without_the_scene_rule"]["has_teeth"])))
    head = (f"**Identity gate (7.10 item 6): the size-policy study's leave-one-family-out results for P2 and P4 with this module's fold builder and fit loop (B = {ident['B']})**\n\n"
            + md(pd.DataFrame(t, columns=["check", "published", "this module", "equal"]), 0))
    return head + f"\n\nRequired numbers equal: {ident['n_equal_required']} of {ident['n_numbers_required']}. Verdict of the gate: {'passed' if ident['all_equal'] else 'NOT passed'}."


def render_readings3() -> str:
    tx = reading_texts()
    lines = [
        "**Readings fixed before any number of this stage existed**",
        "",
        "The planner fixed six readings in `7.10`. The worker fixed the following before the first candidate number existed (the planner may veto them); they are in the module's constants and functions, committed before the numbers.",
        "",
        f"1. Grids, loops and ties as in `7.3`, `7.9` and `7.4`: the grids are used as listed (first listed parameter outermost, each ascending); the grid point with the smallest median APE over the fit rows of the fold is taken, the earliest one within {TOL:g} of the minimum.",
        "2. The fit rows of a fold are all FIT rows (sets A and B outside the HOLD families, both sensor models, T0 and T2) except the rows of the left-out family and of every scene that holds an item of it; the scene map is built from all collected rows before any filter.",
        "3. The out-of-fold output of a FIT row is the output at the numbers fitted in the fold that leaves out its family. The validation plates, the older plates, the real cells and the HOLD rows use one fit on all FIT rows.",
        f"4. Score, window and ties as `7.5`: the larger of the two T2 out-of-fold medians; the window is {WINDOW_PP:g} points, inclusive; the references are never in the list; the list order is {', '.join(CAND_ORDER)}.",
        f"5. Success reads the family-clustered interval at seed {SEED_FAMILY} (B = {B_DEFAULT}, one set of paired draws for every arm and both tables, labels over all FIT rows), the upper end strictly below 0, for C2 and for P2. The scene-clustered interval and the {len(SEEDS_100)} seeds are read-outs.",
        f"6. Guard 1: true volume of {BIG_ML:g} mL and above (the edge goes to the upper band), T2 FIT rows, out of fold, not worse than R0 by more than {G1_PP:g} point under either sensor model. Guard 2: C_T2_ip with the numbers fitted on all FIT rows, not worse than C1 by more than {G2_PP:g} point. Guard 3: |signed median| of the candidate not above that of C2 under each sensor model. Guard 4: bands below 10 mL and 10 to 20 mL, T2 FIT rows, lower than C2 (strict) in four cells.",
        "7. Guard 3 stays the point comparison of `7.5`. Next to it the document reports the share of family and of scene replicates in which it fails, per sensor model (the planner's request after the independent check of stage 1).",
        f"8. The simulated layer is read as seen on the four real cells if their median d of the carve is at least {SIM_FRACTION_SEEN:g} of the simulated median d of the carve at 80 mL and above under iphone_v2. The worker had read the four volumes and footprints of the real cells in the hand-off before it fixed this reading.",
        "9. Read-outs of d: quartile bins of the T2 FIT rows of one sensor model, Spearman rank correlation with average ranks, S / A = `dual_interface_cm2` / `f_footprint_cm2`; the dish-offset flag and the neighbour flag by category.",
        "10. HOLD read-out: L* or the best-scoring candidate labelled not selected, next to R0, C2, C1 and P2 (P2 is added to the references named in the brief because success is judged against it), numbers fitted on all FIT rows, no refit, labelled third use of the HOLD rows.",
        "",
        "Mechanical reading of each expectation of `7.8` and `7.9` (the planner's `7.10` item 3 for e1 to e3 and g):",
        "",
        md(pd.DataFrame([{"id": i, "expectation": EXPECT_TEXT[i], "reading": tx[i]} for i in EXPECT_IDS]), 0),
    ]
    return "\n".join(lines)


def render_fitted3(fit: dict) -> str:
    a, b, c = [], [], []
    for cid in SHOW_ORDER + ("P2",):
        r = fit["candidates"][cid]
        names, dep = r["param_names"], r["deployed"]["params"]
        a.append({"candidate": cid, "fitted numbers on all FIT rows": ", ".join(f"{n} = {v:g}" if cid != "P2" else f"{n} = {v:.4f}" for n, v in zip(names, dep)), "median APE of that fit on the FIT rows (in sample)": r["deployed"]["objective"]})
        arr = np.array([f["params"] for f in r["folds"]], float)
        for j, n in enumerate(names):
            row = {"candidate": cid, "number": n, "smallest": arr[:, j].min(), "median": float(np.median(arr[:, j])), "largest": arr[:, j].max(), "distinct values over the folds": int(len(set(arr[:, j]))),
                   "folds at the all-rows value": int((arr[:, j] == dep[j]).sum()), "folds": len(arr)}
            if cid != "P2":
                gv = [g[j] for g in cand_grid(cid)]
                row.update({"grid smallest": min(gv), "grid largest": max(gv), "all-rows value at an edge of the grid": "yes" if dep[j] in (min(gv), max(gv)) else "no",
                            "folds at an edge of the grid": str(int(((arr[:, j] == min(gv)) | (arr[:, j] == max(gv))).sum()))})
            b.append(row)
        if r["n_fitted"] == 1 and cid != "P2":
            vals = arr[:, 0]
            c.append({"candidate": cid, **{f"{v:g}": int((vals == v).sum()) for v in sorted({q[0] for q in cand_grid(cid)})}})
    parts = ["**Fitted numbers: on all FIT rows, and their spread over the folds**", "", md(pd.DataFrame(a), 2), "", md(pd.DataFrame(b), 3), ""]
    for row in c:
        cid = row.pop("candidate")
        parts += [f"Folds per fitted value of {cid} (number of folds that chose that grid point)", "", md(pd.DataFrame([row]), 0), ""]
    return "\n".join(parts)


def render_score3(core: dict) -> str:
    sb = core["score"]
    arms = list(SHOW_ORDER) + ["C1", "C2", "R0", "P2"]
    rows = []
    for a in arms:
        r = {"arm": a}
        for t, lab in (("T2/ip", "T2 iphone_v2"), ("T2/v3b", "T2 lidar_v3b")):
            c = sb["table_ci"]["family"][a][t]
            r[lab] = FB._ci(c["median"], c["lo"], c["hi"], 2)
        r["score"] = sb["score"][a]
        for k in ("family", "scene"):
            c = sb["score_ci"][k][a]
            r[f"score, {k} clusters"] = FB._ci(c["score"], c["lo"], c["hi"], 2)
        rows.append(r)
    d = []
    for c in SHOW_ORDER:
        r = {"candidate": c}
        for ref in ("C2", "P2", "C1", "R0"):
            for k in ("family", "scene"):
                if ref in ("C1", "R0") and k == "scene":
                    continue
                r[f"minus {ref}, {k} clusters"] = ci_text(sb["diff"][k][f"{c}-{ref}"], 2, True)
        d.append(r)
    return (f"**Score of every arm on the T2 FIT rows, out of fold (the larger of the two T2 medians; 95 % intervals, B = {core['B']}, paired draws)**\n\n" + md(pd.DataFrame(rows), 2)
            + "\n\n**Differences of scores of each candidate to the references (points; interval over the paired draws)**\n\n" + md(pd.DataFrame(d), 2))


def render_facts3(core: dict, st: pd.DataFrame) -> str:
    """Plain readings of the score table and of the extreme size bands, generated from the same files (no judgement)."""
    sc, tm = core["score"]["score"], core["score"]["table_medians"]
    lst = lambda ids: ", ".join(f"{c} ({sc[c]:.2f})" for c in ids) or "none"                # noqa: E731
    lines = ["**Plain readings of the tables above (generated from the same files)**", ""]
    for i, ref in enumerate(("C2", "P2", "C1", "R0"), 1):
        lines.append(f"{i}. Candidates with a score below that of {ref} ({sc[ref]:.2f}): {lst([c for c in SHOW_ORDER if sc[c] < sc[ref]])}.")
    for sen in SENSORS:
        t = {c: tm[c][f"T2/{sen}"] for c in SHOW_ORDER}
        best = min(SHOW_ORDER, key=lambda c: (t[c], CAND_ORDER.index(c)))
        lines.append(f"{len(lines) - 1}. Lowest candidate median under {SENSOR_NAMES[sen]}: {best} ({t[best]:.2f}); C2 {tm['C2'][f'T2/{sen}']:.2f}, C1 {tm['C1'][f'T2/{sen}']:.2f}, R0 {tm['R0'][f'T2/{sen}']:.2f}, P2 {tm['P2'][f'T2/{sen}']:.2f}.")
    for band, label in ((SS.BAND_LABELS[0], "below 10 mL"), (SS.BAND_LABELS[-1], "80 mL and above")):
        for sen in SENSORS:
            x = st[(st["unit"] == f"FIT_T2_{sen}") & (st["by"] == "band") & (st["group"].astype(str) == band)].set_index("arm")["median_ape"]
            best = min(SHOW_ORDER, key=lambda c: (x[c], CAND_ORDER.index(c)))
            lines.append(f"{len(lines) - 1}. Items {label}, {SENSOR_NAMES[sen]}, median APE out of fold: lowest candidate {best} ({x[best]:.1f}); C2 {x['C2']:.1f}, C1 {x['C1']:.1f}, R0 {x['R0']:.1f}, P2 {x['P2']:.1f}.")
    return "\n".join(lines)


def render_strata3(st: pd.DataFrame, unit: str) -> str:
    arms = list(SHOWN)
    s = st[st["unit"] == unit]
    parts = [f"**{unit}: median APE (percent) of every arm by stratum**" + ("" if unit.startswith(("FIT_", )) else " (numbers fitted on all FIT rows)") + (", out of fold" if unit.startswith("FIT_") else ""), ""]
    for by, title in (("all", "all items"), ("band", "true-volume band (mL)"), ("path", "gate path of the plate"), ("nbr", "neighbour")):
        w = FB.wide(s[s["by"] == by], ["group"], "median_ape", arms).rename(columns={"group": title})
        parts += [md(w, 1), ""]
    if unit.startswith("FIT_T2"):
        w = FB.wide(s[s["by"] == "band"], ["group"], "median_signed", arms).rename(columns={"group": "true-volume band (mL), signed median (percent)"})
        parts += [md(w, 1), ""]
    return "\n".join(parts)


def render_plates3(pl: pd.DataFrame) -> str:
    arms = list(SHOWN)
    parts = ["**Per-plate totals: median total-volume APE (percent) of every arm, by unit and group of plates**", ""]
    for unit in UNITS3:
        x = pl[pl["unit"] == unit].rename(columns={"n_plates": "n"})
        w = FB.wide(x, ["group"], "median_ape", arms).rename(columns={"group": unit})
        parts += [md(w, 1), ""]
    return "\n".join(parts)


def render_layer3(lay: pd.DataFrame, th: pd.DataFrame) -> str:
    parts = ["**The layer itself: d = 10 (Vc - Vt) / A of the carve in mm on the T2 FIT rows, against s, the height, S / A, the dish-offset flag and the neighbour flag**", ""]
    for sen in SENSORS:
        x = lay[lay["sensor"] == sen]
        rows = []
        for _, r in x.iterrows():
            rng = "" if not np.isfinite(r["q_min"]) else f"{r['q_min']:.2f} to {r['q_max']:.2f}"
            rows.append({"quantity": r["quantity"], "bin": r["bin"], "range": rng, "items": int(r["n_items"]), "plates": int(r["n_plates"]),
                         "d median [q25, q75] mm": FB._ci(r["d_median_mm"], r["d_q25_mm"], r["d_q75_mm"], 2) if r["n_items"] else "", "Spearman rho": r["spearman_rho"]})
        parts += [f"{SENSOR_NAMES[sen]}", "", md(pd.DataFrame(rows), 2), ""]
    parts += ["**Equivalent thickness d in mm by true-volume band (dish-offset flag: all): the carve (CV), plane closing (C2), and what remains after L1, L2, L6 and L4 (out of fold)**", ""]
    for sen in SENSORS:
        t = th[(th["sensor"] == sen) & (th["dish"] == "all")]
        rows = []
        for b in list(SS.BAND_LABELS) + ["all"]:
            r = {"band (mL)": b}
            for a in ("CV", "C2", "L1", "L2", "L6", "L4"):
                x = t[(t["band"] == b) & (t["arm"] == a)].iloc[0]
                r["items"] = int(x["n"])
                r[f"{a}: d median [q25, q75]"] = FB._ci(x["d_median_mm"], x["d_q25_mm"], x["d_q75_mm"], 2) if x["n"] else ""
            rows.append(r)
        parts += [f"{SENSOR_NAMES[sen]}", "", md(pd.DataFrame(rows), 2), ""]
    return "\n".join(parts)


def param_text(cid: str, params) -> str:
    names = PARAM_NAMES.get(cid, ("b",))
    return ", ".join(f"{n} = {v:.4f}" if cid == "P2" else f"{n} = {v:g}" for n, v in zip(names, params))


def render_transfer3(real: dict, examined: list) -> str:
    """The first block of the result section: the transfer check (7.7) with the outcome in its first sentence."""
    sim, d = real["sim_d_carve_ge80_mm"], real["median_d_carve_mm"]
    if real["seen"]:
        first = (f"**The four real item-scan cells show the simulated layer by the reading of section 8:** the median d of the carve over the four cells is {d:.2f} mm, the simulated median at 80 mL and above "
                 f"under iphone_v2 is {sim['ip']:.2f} mm, and the reading asks for at least {real['seen_fraction']:g} times the simulated median.")
    else:
        first = (f"**The layer may belong to the simulator: the four real item-scan cells do not show it by the reading of section 8.** The median d of the carve over the four cells is {d:.2f} mm, the simulated "
                 f"median at 80 mL and above under iphone_v2 is {sim['ip']:.2f} mm, and the reading asks for at least {real['seen_fraction']:g} times the simulated median.")
    cells = [{"scan": r["scan"], "item": r["item"], "truth mL": r["truth_ml"], "footprint cm^2": r["area_cm2"], "sigma mm": r["sigma_mm"], "d of the carve mm": r["d_carve_mm"], "d of plane closing mm": r["d_plane_mm"],
              "L1 removes, percent of the truth": r["l1_removed_pct_of_truth"]} for r in real["per_cell"]]
    summ = [{"": "four real cells, median", "d of the carve mm": real["median_d_carve_mm"], "d of plane closing mm": real["median_d_plane_mm"]}] + [
        {"": f"simulated, T2 FIT, 80 mL and above, {SENSOR_NAMES[s]}", "d of the carve mm": real["sim_d_carve_ge80_mm"][s], "d of plane closing mm": real["sim_d_plane_ge80_mm"][s]} for s in SENSORS]
    ape = []
    for r in real["per_cell"]:
        ape.append({"cell": f"{r['scan']} {r['item']}", **{a: r[f"{a}_ape"] for a in REAL_ARMS}})
    ape.append({"cell": "median of the four cells", **{a: real["arms"][a]["median_ape"] for a in REAL_ARMS}})
    sg = {"cell": "median signed error, percent", **{a: real["arms"][a]["median_signed"] for a in REAL_ARMS}}
    used = ", ".join(f"{c}: {param_text(c, real['deployed'][c])}" for c in REAL_CANDS + ("P2",))
    lines = [first, "",
             "**Transfer check on the four real item-scan cells (7.7, 7.10 item 5): kiwi and sweet potato in two scans, truth = weighed mass over handbook density**", "",
             md(pd.DataFrame(cells), 2), "", md(pd.DataFrame(summ), 2), "", "APE in percent of every arm on the four cells (numbers fitted on all FIT rows next to R0)", "",
             md(pd.DataFrame(ape + [sg]), 1), "", f"Numbers used: {used}.", "",
             "L6, L7 and L8 have no read-out on the real cells: the stored real runs hold no carve-boundary area and no scan is re-run (7.10 item 5)."]
    far = [e["candidate"] for e in examined if e["candidate"] in ("L6", "L7", "L8")]
    if far:
        lines += ["", f"The examined candidate(s) {', '.join(far)} of 7.5 have no real-cell read-out at all; the read-outs of L1 and L2 stand next to them in the tables above."]
    return "\n".join(lines)


def render_seeds3(rec: dict) -> str:
    parts = [f"**The {len(rec['seeds'])} seeds {rec['seeds'][0]} to {rec['seeds'][-1]}: score differences of the examined candidates to C2 and P2 (B = {rec['B']}; a read-out, the family clusters at the declared seed decide)**", ""]
    for cluster in ("family", "scene"):
        rows = [{"difference": p, "seeds": c["n_seeds"], "seeds with the upper end below 0": c["upper_below_0"], "largest upper end": c["hi_max"], "smallest upper end": c["hi_min"]} for p, c in rec[cluster].items()]
        parts += [f"{cluster} clusters", "", md(pd.DataFrame(rows), 2), ""]
    return "\n".join(parts)


def render_chain3(dec: dict, core: dict, seeds: dict | None = None) -> str:
    ch = dec["chain"]
    steps, succ, guard = [], [], []
    for i, e in enumerate(ch["examined"], 1):
        c = e["candidate"]
        steps.append({"step": i, "candidates left": ", ".join(e["remaining_before"]), "best of them": f"{e['best_remaining']} ({e['best_remaining_score']:.2f})", f"window of {WINDOW_PP:g} points": ", ".join(e["window"]),
                      "returned (fewest numbers, list order)": c, "score": e["score"], "numbers fitted on all FIT rows": param_text(c, core["deployed"][c]), "outcome": e["outcome"]})
        sf, ss = core["success_family"][c], core["success_scene"][c]
        r = {"candidate": c, "score": e["score"]}
        for ref in ("C2", "P2"):
            r[f"minus {ref}, family clusters"] = ci_text(sf[ref], 2, True)
            r[f"upper end below 0 ({ref})"] = "yes" if sf[ref]["pass"] else "no"
        for ref in ("C2", "P2"):
            r[f"minus {ref}, scene clusters (read-out)"] = ci_text(ss[ref], 2, True)
        if seeds:
            for cl in ("family", "scene"):
                for ref in ("C2", "P2"):
                    k = seeds[cl][f"{c}-{ref}"]
                    r[f"seeds with upper end below 0, {cl}, {ref}"] = f"{k['upper_below_0']} of {k['n_seeds']}"
        succ.append(r)
        g = core["guards"][c]
        for sen, x in g["g1"]["cells"].items():
            guard.append({"candidate": c, "guard": "1 items of 80 mL and above", "cell": SENSOR_NAMES[sen], "items": x["n"], "candidate value": x["cand"], "reference value": x["r0"], "difference": x["diff"],
                          "limit": f"not above {g['g1']['limit']:g} (R0)", "holds": "yes" if x["ok"] else "no"})
        x = g["g2"]
        guard.append({"candidate": c, "guard": "2 validation plates", "cell": "C_T2_ip", "items": x["n"], "candidate value": x["cand"], "reference value": x["c1"], "difference": x["diff"], "limit": f"not above {x['limit']:g} (C1)", "holds": "yes" if x["ok"] else "no"})
        for sen, x in g["g3"]["cells"].items():
            guard.append({"candidate": c, "guard": "3 bias, signed medians", "cell": SENSOR_NAMES[sen], "items": x["n"], "candidate value": x["cand_signed"], "reference value": x["c2_signed"], "difference": abs(x["cand_signed"]) - abs(x["c2_signed"]),
                          "limit": "not above 0 (absolute value of the candidate minus that of C2)", "holds": "yes" if x["ok"] else "no"})
        for cell, x in g["g4"]["cells"].items():
            guard.append({"candidate": c, "guard": "4 small items", "cell": cell.replace("/ip", ", iphone_v2").replace("/v3b", ", lidar_v3b"), "items": x["n"], "candidate value": x["cand"], "reference value": x["c2"],
                          "difference": x["cand"] - x["c2"], "limit": "below 0 (C2)", "holds": "yes" if x["ok"] else "no"})
    shares = []
    for e in ch["examined"]:
        c = e["candidate"]
        for cl in ("family", "scene"):
            x = core["guard3_shares"][c][cl]
            shares.append({"candidate": c, "replicates": f"{cl} clusters", **{f"fails under {SENSOR_NAMES[s]}": 100.0 * x[s]["share_fail"] for s in SENSORS}, "fails under either": 100.0 * x["either"]["share_fail"], "replicates used": x["either"]["n_valid"]})
    return "\n".join([f"**7.5 applied mechanically (B = {core['B']}, seeds {SEED_FAMILY} and {SEED_SCENE})**", "", "Selection steps: the window is formed again from the best remaining score after each failure (7.10 item 1)", "", md(pd.DataFrame(steps), 2), "",
                      "Success condition of each examined candidate: score minus the score of C2 and of P2, 95 % interval, family clusters decide", "", md(pd.DataFrame(succ), 2), "",
                      "Guards of each examined candidate with their numbers (medians in percent, differences in points)", "", md(pd.DataFrame(guard), 2), "",
                      "Read-out next to guard 3 (point comparison as declared): percent of the bootstrap replicates in which |signed median| of the candidate exceeds that of C2 on the T2 FIT rows", "",
                      md(pd.DataFrame(shares), 1)])


def render_expect3(dec: dict) -> str:
    rows = [{"id": e["id"], "expectation of 7.8 / 7.9": EXPECT_TEXT[e["id"]], "what came out": e["came_out"], "verdict": e["verdict"]} for e in dec["expectations"]]
    cnt = {v: sum(e["verdict"] == v for e in dec["expectations"]) for v in ("held", "failed", "condition not met", "not judged")}
    return "**Expectations of 7.8 and 7.9, judged mechanically (readings in section 8)**\n\n" + md(pd.DataFrame(rows), 2) + "\n\n" + "; ".join(f"{k}: {v}" for k, v in cnt.items()) + "."


def render_result3(dec: dict) -> str:
    ht = dec["hold_target"]
    lines = [f"**Result of 7.5: {dec['sentence']}**", "", f"Candidates examined, in order: {', '.join(e['candidate'] for e in dec['chain']['examined'])}. At most {dec['chain']['max_examined']} are examined.",
             f"The HOLD read-out of 7.6 takes {ht['candidate']} ({ht['label']})."]
    return "\n".join(lines)


def decision_facts(out: Path, core: dict) -> dict:
    out = Path(out)
    st = pd.read_csv(out / "strata3.csv")
    bm = {}
    for sen in SENSORS:
        s = st[(st["unit"] == f"FIT_T2_{sen}") & (st["by"] == "band")]
        bm[sen] = {b: {a: float(s[(s["group"].astype(str) == b) & (s["arm"] == a)]["median_ape"].iloc[0]) for a in SHOWN} for b in SS.BAND_LABELS}
    fit = json.loads((out / "fit3.json").read_text())
    ro = json.loads((out / "readout3.json").read_text())
    real = None
    if (out / "real3.json").exists():
        r = json.loads((out / "real3.json").read_text())
        real = {"median_d_carve": r["median_d_carve_mm"], "sim_d_carve_ge80_ip": r["sim_d_carve_ge80_mm"]["ip"], "median_l1_signed": r["arms"]["L1"]["median_signed"]}
    return {"l1_fold_t": [f["params"][0] for f in fit["candidates"]["L1"]["folds"]], "scores": core["score"]["score"], "band_medians": bm, "first_selected": core["first_selected"], "sa": ro["sa"], "real": real}


REPRO_FILES = ("rows_slim3.csv.gz", "SOURCES.json", "identity.json", "fit3.json", "oof3.csv.gz", "core3.json", "strata3.csv", "plates3.csv", "layer3.csv", "thickness3.csv", "readout3.json", "real_cells3.csv", "real3.json",
               "seeds3.json", "seeds3_family.csv", "seeds3_scene.csv", "decision3.json", "hold3.json", "hold3_cells.csv", "hold3_band.csv", "hold3_path.csv", "hold3_plates.csv", "hold3_plates_all_items.csv",
               "hold3_thickness.csv", "hold3_D_items.csv", "mutants.json")


def render_repro3(out: Path) -> str:
    """The files of the stage with their hashes, for the independent re-derivation (the document and TABLES3.md are made from these and are not listed)."""
    out = Path(out)
    rows = [{"file": f"results/fullplates/stage3/{f}", "sha256 (first 16)": short(FB.sha256_file(out / f)), "bytes": (out / f).stat().st_size} for f in REPRO_FILES if (out / f).exists()]
    parts = ["**Files of stage 3 and their hashes**", "", md(pd.DataFrame(rows), 0), ""]
    if (out / "decision3.json").exists():
        code = json.loads((out / "decision3.json").read_text())["code"]
        parts += ["Code that made the decision record", "", md(pd.DataFrame([{"file": f, "sha256 (first 16)": short(h)} for f, h in code["code_sha256"].items()] + [{"file": "git head", "sha256 (first 16)": short(code["git_head"])}]), 0)]
    return "\n".join(parts)


def render_all(out: Path = OUT) -> dict:
    """Every generated block that the files of `out` support, in document order."""
    out = Path(out)
    blocks = {}
    rd = lambda f: json.loads((out / f).read_text())                                       # noqa: E731
    if (out / "SOURCES.json").exists():
        blocks["rows3"] = block3("rows3", render_rows3(rd("SOURCES.json")))
    if (out / "identity.json").exists():
        blocks["identity3"] = block3("identity3", render_identity3(rd("identity.json")))
    blocks["readings3"] = block3("readings3", render_readings3())
    if (out / "core3.json").exists() and (out / "real3.json").exists():
        core = rd("core3.json")
        blocks["transfer3"] = block3("transfer3", render_transfer3(rd("real3.json"), chain_of(core)["examined"]))
    if (out / "fit3.json").exists():
        blocks["fitted3"] = block3("fitted3", render_fitted3(rd("fit3.json")))
    if (out / "core3.json").exists():
        blocks["score3"] = block3("score3", render_score3(rd("core3.json")))
    if (out / "strata3.csv").exists():
        st = pd.read_csv(out / "strata3.csv")
        if (out / "core3.json").exists():
            blocks["facts3"] = block3("facts3", render_facts3(rd("core3.json"), st))
        for unit in UNITS3:
            blocks[f"strata3_{unit}"] = block3(f"strata3_{unit}", render_strata3(st, unit))
        blocks["plates3"] = block3("plates3", render_plates3(pd.read_csv(out / "plates3.csv")))
        blocks["layer3"] = block3("layer3", render_layer3(pd.read_csv(out / "layer3.csv"), pd.read_csv(out / "thickness3.csv")))
    if (out / "seeds3.json").exists():
        blocks["seeds3"] = block3("seeds3", render_seeds3(rd("seeds3.json")))
    if (out / "decision3.json").exists():
        dec = rd("decision3.json")
        sd = rd("seeds3.json") if (out / "seeds3.json").exists() else None
        blocks["chain3"] = block3("chain3", render_chain3(dec, rd("core3.json"), sd))
        blocks["expect3"] = block3("expect3", render_expect3(dec))
        blocks["result3"] = block3("result3", render_result3(dec))
    if (out / "hold3.json").exists():
        blocks.update(hold_blocks(out))
    if (out / "hold3.json").exists():
        blocks["repro3"] = block3("repro3", render_repro3(out))
    return blocks


def stage_blocks(out: Path = OUT) -> dict:
    out = Path(out)
    blocks = render_all(out)
    old = out / "TABLES3.md"
    if old.exists():                                                                       # blocks already generated stay byte for byte unless their inputs changed: report what moved
        have = parse_blocks3(old.read_text())
        moved = sorted(k for k in have if k in blocks and have[k] != blocks[k])
        if moved:
            print("blocks that changed against the existing TABLES3.md:", moved)
    old.write_text(tables_md3(blocks))
    return blocks


def stage_doc(out: Path = OUT, doc: Path = DOC) -> None:
    """Paste the generated blocks into the document (the regions between the markers of each block); the hand-written text is not touched."""
    tables = parse_blocks3(Path(out, "TABLES3.md").read_text())
    text = Path(doc).read_text()
    new = paste_blocks3(text, tables)
    missing = [k for k in tables if tables[k] not in new]
    if missing:
        raise ValueError(f"blocks of TABLES3.md that the document has no region for: {missing}")
    Path(doc).write_text(new)


def stage_decide(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """7.5 applied mechanically to core3.json (chain, success, guards), the expectations judged, the HOLD target named -> decision3.json and TABLES3.md."""
    require_declaration(repo, doc, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold3.json").exists():
        _fail("the HOLD stage has run: the decision record is final")
    core = json.loads((out / "core3.json").read_text())
    if int(core["B"]) != B_DEFAULT or core["seeds"] != {"family": SEED_FAMILY, "scene": SEED_SCENE}:
        _fail("core3.json was not made with B = 10000 and the declared seeds")
    if core["fit_rows_sha256"] != ident["fit_rows_sha256"]["recomputed"]:
        _fail("core3.json and identity.json name different FIT rows")
    chain = chain_of(core)
    sd = json.loads((out / "seeds3.json").read_text())
    if sd["candidates"] != [e["candidate"] for e in chain["examined"]] or sd["seeds"] != list(SEEDS_100):
        _fail("seeds3.json does not hold the examined candidates and exactly the seeds 20270001 to 20270100")
    facts = decision_facts(out, core)
    dec = {"stage": "decide", "declaration_sha256": DECL3_SHA256, "code": code, "B": core["B"], "fit_rows_sha256": core["fit_rows_sha256"], "chain": chain, "result": chain["result"], "sentence": chain["sentence"],
           "hold_target": hold_target(chain["result"], core["score"]["score"]), "seeds_100": {k: sd[k] for k in ("family", "scene")}, "expectations": judge_expectations(facts), "facts_for_expectations": facts,
           "inputs_sha256": {f: FB.sha256_file(out / f) for f in ("rows_slim3.csv.gz", "SOURCES.json", "identity.json", "fit3.json", "core3.json", "strata3.csv", "plates3.csv", "layer3.csv", "thickness3.csv", "readout3.json",
                                                                  "real_cells3.csv", "real3.json", "seeds3.json", "seeds3_family.csv", "seeds3_scene.csv") if (out / f).exists()}}
    FB.dump(dec, out / "decision3.json")
    stage_blocks(out)
    return dec


# ------------------------------------------------------------------ the HOLD families (7.6): once, after the decision record is committed; the third use of the HOLD rows
HOLD_LABEL = "third use of the HOLD rows"
HOLD_CELLS = FB.HOLD_CELLS


def hold_preconditions(out: Path, repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """The HOLD items are scored once, after the decision record is committed: refuse when the output exists, when the decision files or the document are not committed unchanged, or when the document has
    no decision record."""
    out = Path(out)
    if (out / "hold3.json").exists() or list(out.glob("hold3_*.csv")):
        _fail("the HOLD stage has run (its output exists): it runs once")
    need = [out / "decision3.json", out / "core3.json", out / "TABLES3.md", Path(doc)]
    missing = [str(p) for p in need if not Path(p).exists()]
    if missing:
        _fail("files of the decision record are missing: " + ", ".join(missing))
    bad = [] if allow_dirty else FB.uncommitted(need, repo)
    if bad:
        _fail("the decision record is not committed (the HOLD stage runs after it): " + "; ".join(bad))
    if "## 10. Decision record" not in Path(doc).read_text():
        _fail("the document has no section 10 (decision record)")
    if "chain" not in json.loads((out / "decision3.json").read_text()):
        _fail("decision3.json holds no verdict")


def hold_outputs(d: pd.DataFrame, fits: dict, target: str) -> dict:
    """The target candidate (numbers fitted on all FIT rows), R0, C2, C1 and P2 on the rows `d`, plus CV (the carve) for the read-out of d."""
    v = deployed_volumes(d, fits)
    out = {a: v[a] for a in (target, "R0", "C2", "C1", "P2")}
    out["CV"] = d["dual_v_carve"].to_numpy(float)
    return out


def hold_compute(hold: pd.DataFrame, rows_df: pd.DataFrame, fits: dict, target: str, B: int = B_DEFAULT) -> dict:
    """The tables of the HOLD read-out: `hold` = the usable HOLD rows, `rows_df` = the usable rows outside the HOLD families (for the plate totals over all items of a plate), `fits` = the fits on the FIT rows
    (the numbers fitted on all FIT rows are applied, nothing is refitted), `target` = the candidate; the arms are the target, R0, C2, C1 and P2."""
    arms = [target, "R0", "C2", "C1", "P2"]
    units = {c: hold[hold["celltag"] == c].assign(unit=c).reset_index(drop=True) for c in HOLD_CELLS}
    outs = {c: hold_outputs(d, fits, target) for c, d in units.items()}
    res = {"arms": arms, "cells": [], "band": [], "path": [], "thickness": []}
    for c, d in units.items():
        oo = {a: outs[c][a] for a in arms}
        res["cells"].append(FB.interval_table(d, oo, ["unit"], B, focus=tuple(arms), refs=("R0", "C2")))
        res["band"].append(FB.interval_table(d, oo, ["unit", "band"], B, focus=tuple(arms), refs=("R0", "C2")))
        res["path"].append(FB.interval_table(d, oo, ["unit", "path"], B, focus=tuple(arms), refs=("R0", "C2")))
        if c.startswith("A_T2"):
            t = FB.thickness_table(d, outs[c], arms=("CV", "C2", target))
            t.insert(0, "unit", c)
            res["thickness"].append(t)
    for k in ("cells", "band", "path"):
        res[k] = pd.concat(res[k], ignore_index=True)
    res["thickness"] = pd.concat(res["thickness"], ignore_index=True) if res["thickness"] else None
    hold_a = hold[hold["set"] == "A"].reset_index(drop=True)
    oa = hold_outputs(hold_a, fits, target)
    pairs = [(target, r) for r in ("R0", "C2", "C1", "P2")] + [("C1", "R0"), ("C2", "R0")]
    res["score"] = FB.score_block(hold_a, {a: oa[a] for a in arms}, pairs, B)
    res["plates"] = plates_tables({c: (d, {a: outs[c][a] for a in arms}) for c, d in units.items()}, arms=tuple(arms))
    full = {}
    for c in HOLD_CELLS:
        d = pd.concat([rows_df[rows_df["celltag"] == c], hold[hold["celltag"] == c]], ignore_index=True)
        o = hold_outputs(d, fits, target)
        full[c] = (d, {a: o[a] for a in arms})
    res["plates_all_items"] = plates_tables(full, arms=tuple(arms))
    dh = hold[hold["set"] == "D"].reset_index(drop=True)
    od = hold_outputs(dh, fits, target)
    items = dh[["celltag", "scene", "item_id", "name", "family", "true_vol_ml"]].copy()
    for a in arms:
        items[a] = od[a]
        items[f"ape_{a}"] = SP.ape(od[a], dh["true_vol_ml"].to_numpy(float))
    res["D_items"] = items
    res["n_hold_items_by_cell"] = {c: int(len(d)) for c, d in units.items()}
    res["n_hold_items_D"] = int(len(dh))
    return res


def stage_hold(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """The target of 7.6 (L* or the best-scoring candidate, labelled not selected) next to R0, C2, C1 and P2 on the HOLD items of A_T0_ip, A_T2_ip and A_T2_v3b, once; nothing is chosen or changed after it."""
    from eval import szp_meta as META
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    hold_preconditions(out, repo, doc, allow_dirty)
    dec = json.loads((out / "decision3.json").read_text())
    target = dec["hold_target"]
    rows = load_rows3(out / "rows_slim3.csv.gz", keep_hold=True, repo=repo)
    fits = load_fits(out, rows, repo)
    hold = rows.hold
    names = set(META.hold_list(repo))
    if hold is None or len(hold) == 0 or not set(hold["family"]) <= names:
        raise ValueError("the HOLD rows are not the items of the HOLD families")
    if set(rows.fit["family"]) & names:
        raise ValueError("a HOLD family is among the FIT rows")
    t0 = time.time()
    res = hold_compute(hold, rows.df, fits, target["candidate"], B)
    for k in ("cells", "band", "path", "plates", "plates_all_items", "D_items"):
        res[k].to_csv(out / f"hold3_{k}.csv", index=False)
    if res["thickness"] is not None:
        res["thickness"].to_csv(out / "hold3_thickness.csv", index=False)
    rec = {"stage": "hold", "label": HOLD_LABEL, "target": target, "arms": res["arms"], "B": int(B), "code": code, "n_hold_items_by_cell": res["n_hold_items_by_cell"], "n_hold_items_D": res["n_hold_items_D"],
           "deployed": {cid: list(map(float, fits[cid]["deployed"]["params"])) for cid in list(CAND_ORDER) + ["P2"]}, "score": res["score"], "hold_families": sorted(set(hold["family"])),
           "seconds": round(time.time() - t0, 1), "decision3_sha256": FB.sha256_file(out / "decision3.json")}
    FB.dump(rec, out / "hold3.json")
    stage_blocks(out)
    return rec


def hold_blocks(out: Path) -> dict:
    out = Path(out)
    rec = json.loads((out / "hold3.json").read_text())
    tg, arms, lab = rec["target"]["candidate"], rec["arms"], HOLD_LABEL
    cc = {k: pd.read_csv(out / f"hold3_{k}.csv") for k in ("cells", "band", "path", "plates", "plates_all_items", "D_items")}
    blocks = {}
    n = pd.DataFrame([{"cell": c, "HOLD items": v} for c, v in rec["n_hold_items_by_cell"].items()])
    blocks["hold3_rows"] = block3("hold3_rows", f"**HOLD items scored once, after the decision record was committed ({lab})**\n\nThe candidate is {tg} ({rec['target']['label']}), with the numbers fitted on all FIT rows, next to "
                                  f"{', '.join(a for a in arms if a != tg)}.\n\n" + md(n, 0) + f"\n\nHOLD items of the older plates (set D): {rec['n_hold_items_D']} per cell, listed below, not scored as a cell.")
    parts = []
    for c in HOLD_CELLS:
        x = cc["cells"][cc["cells"]["unit"] == c]
        rows = []
        for a in arms:
            r = x[x["arm"] == a].iloc[0]
            row = {"arm": a, "items": int(r["n"]), "plates": int(r["n_scenes"]), "median APE [family 95 %]": FB._ci(r["median_ape"], r["ape_fam_lo"], r["ape_fam_hi"], 1), "median APE [scene 95 %]": FB._ci(r["median_ape"], r["ape_scn_lo"], r["ape_scn_hi"], 1),
                   "signed median": r["median_signed"]}
            for ref in ("R0", "C2"):
                row[f"minus {ref} [family 95 %]"] = FB._ci(r[f"d_{ref}"], r[f"d_{ref}_fam_lo"], r[f"d_{ref}_fam_hi"], 1, True) if np.isfinite(r[f"d_{ref}"]) else ""
            rows.append(row)
        parts += [f"{c}, HOLD items ({lab})", "", md(pd.DataFrame(rows), 1), ""]
    blocks["hold3_cells"] = block3("hold3_cells", "\n".join(parts))
    sc = rec["score"]
    rows = []
    for a in arms:
        r = {"arm": a, "T2 iphone_v2": sc["table_medians"][a]["T2/ip"], "T2 lidar_v3b": sc["table_medians"][a]["T2/v3b"], "score": sc["score"][a]}
        for cl in ("family", "scene"):
            c = sc["score_ci"][cl][a]
            r[f"score, {cl} clusters"] = FB._ci(c["score"], c["lo"], c["hi"], 2)
        rows.append(r)
    dr = []
    for key in sc["diff"]["family"]:
        r = {"difference of scores": key.replace("-", " minus ")}
        for cl in ("family", "scene"):
            r[f"{cl} clusters"] = ci_text(sc["diff"][cl][key], 2, True)
        dr.append(r)
    blocks["hold3_score"] = block3("hold3_score", f"**Score of the HOLD items of set A (the larger of the two T2 medians), {lab}**\n\n" + md(pd.DataFrame(rows), 2) + "\n\n" + md(pd.DataFrame(dr), 2))
    for tag, col, what in (("band", "band", "true-volume band"), ("path", "path", "gate path of the plate")):
        parts = []
        for c in HOLD_CELLS:
            x = cc[tag][cc[tag]["unit"] == c]
            w = FB.wide(x, [col], "median_ape", arms).rename(columns={col: f"{c}, by {what}"})
            parts += [md(w, 1), ""]
        blocks[f"hold3_{tag}"] = block3(f"hold3_{tag}", f"**Median APE (percent) of the HOLD items by {what} ({lab})**\n\n" + "\n".join(parts))
    for tag, title in (("plates", "per-plate totals of the HOLD items"), ("plates_all_items", "per-plate totals over all items of the plate (the usable items outside the HOLD families and the HOLD items)")):
        parts = []
        for c in HOLD_CELLS:
            x = cc[tag][cc[tag]["unit"] == c].rename(columns={"n_plates": "n"})
            w = FB.wide(x, ["group"], "median_ape", arms).rename(columns={"group": c})
            parts += [md(w, 1), ""]
        blocks[f"hold3_{tag}"] = block3(f"hold3_{tag}", f"**Median total-volume APE (percent), {title} ({lab})**\n\n" + "\n".join(parts))
    if (out / "hold3_thickness.csv").exists():
        th = pd.read_csv(out / "hold3_thickness.csv")
        parts = []
        for c in th["unit"].unique():
            t = th[(th["unit"] == c) & (th["dish"] == "all")]
            rows = []
            for b in list(SS.BAND_LABELS) + ["all"]:
                r = {"band (mL)": b}
                for a in ("CV", "C2", tg):
                    x = t[(t["band"] == b) & (t["arm"] == a)].iloc[0]
                    r["items"] = int(x["n"])
                    r[f"{a}: d median [q25, q75] mm"] = FB._ci(x["d_median_mm"], x["d_q25_mm"], x["d_q75_mm"], 2) if x["n"] else ""
                rows.append(r)
            parts += [f"{c}, HOLD items", "", md(pd.DataFrame(rows), 2), ""]
        blocks["hold3_thickness"] = block3("hold3_thickness", f"**Equivalent thickness d of the HOLD items, read-out ({lab})**\n\n" + "\n".join(parts))
    di = cc["D_items"]
    cols = ["celltag", "scene", "item_id", "name", "true_vol_ml"] + arms + [f"ape_{a}" for a in arms]
    blocks["hold3_D_items"] = block3("hold3_D_items", f"**HOLD items of the older plates (set D), per item ({lab})**\n\n" + md(di[cols], 2))
    return blocks

# ====== (end of part 6c)


STAGES = ["rows", "identity", "fit", "score", "tables", "real", "seeds", "blocks", "decide", "doc", "hold"]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--allow-dirty", action="store_true", help="dry runs only: run although the stage code differs from HEAD")
    return ap


def main(argv=None) -> None:
    a = build_parser().parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == "rows":
        rec = build_rows3(out=out)
        print("rows3 written:", rec["slim3"]["rows"], "rows", rec["slim3"]["sha256"][:16], "; sigma groups", rec["added_column_facts"]["sigma_groups_celltag_scene"])
    elif a.stage == "identity":
        rec = stage_identity(out, a.B, a.allow_dirty, doc=a.doc)
        print("identity: required", rec["n_equal_required"], "of", rec["n_numbers_required"], "equal; folds equal", rec["folds"]["equal"], "; all_equal", rec["all_equal"], "; seconds", rec["seconds"])
    elif a.stage == "fit":
        rec = stage_fit(out, a.allow_dirty, doc=a.doc)
        print("fit: candidates", [c for c in rec["candidates"]], "; fit rows", rec["n_fit_rows"])
    elif a.stage == "score":
        rec = stage_score(out, a.B, a.allow_dirty, doc=a.doc)
        print("score: seconds", rec["seconds"], "; first selected", rec["first_selected"])
    elif a.stage == "tables":
        stage_tables(out, a.allow_dirty, doc=a.doc)
    elif a.stage == "real":
        rec = stage_real(out, a.allow_dirty, doc=a.doc)
        print("real: median d of the carve", round(rec["median_d_carve_mm"], 3), "; seen", rec["seen"])
    elif a.stage == "seeds":
        rec = stage_seeds(out, a.B, a.allow_dirty, doc=a.doc)
        print("seeds:", rec["pairs"])
    elif a.stage == "blocks":
        print("blocks:", list(stage_blocks(out)))
    elif a.stage == "decide":
        dec = stage_decide(out, a.allow_dirty, doc=a.doc)
        print(dec["sentence"])
    elif a.stage == "doc":
        stage_doc(out, a.doc)
    elif a.stage == "hold":
        rec = stage_hold(out, a.B, a.allow_dirty, doc=a.doc)
        print("hold: target", rec["target"], "; seconds", rec["seconds"])


if __name__ == "__main__":
    main(sys.argv[1:])
