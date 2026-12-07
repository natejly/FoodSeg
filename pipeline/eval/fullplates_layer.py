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


def load_rows3(path: Path = None, keep_hold: bool = False, repo: Path = REPO) -> FB.Rows:
    """Stage 1's loader on the rows of this stage (the two added columns ride along); the HOLD rows are dropped unless asked for."""
    return FB.load_rows(Path(path or (OUT / "rows_slim3.csv.gz")), keep_hold=keep_hold, repo=repo)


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

# ====== (end of part 4)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["rows", "identity"])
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


if __name__ == "__main__":
    main(sys.argv[1:])
