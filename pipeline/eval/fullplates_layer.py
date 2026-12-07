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


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """7.10 item 6: no candidate number before the identity gate has passed and its record is committed."""
    p = Path(out) / "identity.json"
    if not p.exists():
        _fail("identity.json is missing: the identity gate comes before any candidate number")
    j = json.loads(p.read_text())
    if not j.get("all_equal"):
        _fail("the identity gate did not pass (identity.json: all_equal is false)")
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

# ====== (end of part 1)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["rows"])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--allow-dirty", action="store_true", help="dry runs only: run although the stage code differs from HEAD")
    return ap


def main(argv=None) -> None:
    a = build_parser().parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == "rows":
        rec = build_rows3(out=out)
        print("rows3 written:", rec["slim3"]["rows"], "rows", rec["slim3"]["sha256"][:16], "; sigma groups", rec["added_column_facts"]["sigma_groups_celltag_scene"])


if __name__ == "__main__":
    main(sys.argv[1:])
