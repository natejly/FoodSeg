"""MF3D EASY-single planner: the table of category NAMES for the labelling step, then the object selection, the DEV / TEST split and the generator input files of
the EASY-single scenes (one food object alone on a plate, serving scale exactly 1.0).  Stdlib only (the pipeline modules it consults are imported lazily).

Run from the worktree root with the pipeline on the path (paths are relative to the working directory: from pipeline/ pass ../results/mf3d, and a --out or --plan-dir inside
pipeline/ is refused):

    PYTHONPATH=pipeline python3 -m tools.mf3_plan names --out results/mf3d
    PYTHONPATH=pipeline python3 -m tools.mf3_plan plan --easy results/mf3d/easy_categories.tsv --out results/mf3d --plan-dir DIR \\
        --cluster-root /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d --first-sid 998000 [--exclude preflight_failed.txt]

Inputs (defaults are inside the worktree, whatever the working directory): results/poolwide/v2/pool_v2_index.jsonl (345 MetaFood3D generator rows),
results/mf3d/mesh_plate_eligibility.tsv, results/mf3d/mesh_exposure.tsv, results/openassets/assets_open.jsonl, results/confirm2cap/inputs/ids_in_use_scratch.txt.

OBJECT FILTERS (fixed by the planner, every step is counted in easy_funnel.json)
  * MetaFood3D candidate: a row of the pool index with status == "usable" AND plate_eligible_hull == 1 in the eligibility table (the plate rule `mesh_place.eligible(a, "plate")` on the real
    mesh footprint: volume <= 250 mL and footprint radius x 1.05 <= 0.099 m).  The `usable_downranked` rows are left out.
  * open-licence candidate: a row of assets_open.jsonl with role "food" and open_ok true and volume_ml <= 250.  Its mesh footprint cannot be tested locally: the cluster pre-flight does it
    (preflight_needed.tsv lists the selected ones, easy_funnel.json all of them; `--exclude` re-plans without the ones that fail).
  * NAME of an object: MetaFood3D = pool field `name`; open = its `category` (lower-case).  The same name in both sources is ONE category.

`names` writes easy_names.tsv (name, n_metafood3d, n_open, sources = metafood3d | polyhaven | metafood3d+polyhaven) and easy_funnel.json into --out and prints the number of names.
`plan` (needs easy_categories.tsv: category, verdict_*, final = EASY | NOT) writes into --out: easy_objects.tsv, easy_split.tsv, easy_ids_check.json, easy_plan_meta.json, and into --plan-dir the cluster
files plan.json, assets_easy.jsonl, rows.tsv (no header: the job table of eval.confirmcap), ids.txt, collision_links.tsv, preflight_needed.tsv (the last two have a header line).  Output is
deterministic (no times, no local paths).  A scene id that is outside s998000-s998299, inside the CONFIRM-2 range s996000-s997999 or already in use stops `plan` before any generator file is written.
Nothing here reads an image, a scene or a method output: committed planning metadata only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# ---- fixed by the planner ------------------------------------------------------------------------------------------------------------------------------------------------------------
SET = "easy"
SEED = 999                                  # render seed; a retried scene uses SEED + 1000 (ng2_worker.sbatch: seed = queue seed + 1000 x attempt)
RETRY_SEED_STEP = 1000
FIRST_SID = 998000
ID_RANGE = (998000, 998300)                 # EASY-single: s998000-s998299 (EASY-plates s998300-s998399, the broad single-object set s998400-s998899)
CONFIRM2_RANGE = (996000, 998000)           # CONFIRM-2: sealed, never touched
MAX_PER_CATEGORY = 3
OPEN_MAX_VOLUME_ML = 250.0                  # mesh_place.MAX_VOL_ML["plate"]
DISH, LAYOUT, GAP, RECIPE, STRATUM, SCALE = "plate", "crowded", "0.1 0.4", "v2:rot,traj", "single", 1.0
SELECT_SALT, SPLIT_SALT = "easy-select-v1", "easy-split-v1"
SCRATCH = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
CLUSTER_ROOT = SCRATCH + "/mf3d"
REJECTS = SCRATCH + "/poolwide/v2/asset_rejects_v2.json"
COLLISION_SRC = {"mf3d": SCRATCH + "/poolwide/collision_v2", "open": SCRATCH + "/openassets/collision"}
COLLISION_SUFFIX = ".v2.npz"                # synth.collision.ensure: cache / f"{asset['id']}.{CACHE_VERSION}.npz" (a unit test pins the equality)
POOL_LABEL = "mf3"                          # `pool` column of the job table
JOB_COLS = ("sid", "pool", "stock_root", "assets", "plan", "collision", "rejects", "seed", "layout", "gap", "recipe", "set")      # eval.confirmcap.COLS (checked at run time)

SELECT_RULE = ('Per category, up to 3 objects by the seeded rule: rank key = (closure_class, sha256(f"easy-select-v1|{object id}").hexdigest()); closure_class 0 for natively closed '
               'meshes (MetaFood3D volume_source == "mesh_weld"; open closure in {"closed", "closed_after_weld"}), 1 otherwise (MetaFood3D "mesh_repaired_meshfix"; open "closed_after_fill" '
               'or other); take the first 3 in ascending key order.')
SPLIT_RULE = ('Within each category sort the selected objects by sha256(object_id + "easy-split-v1") hex digest ascending (concatenate the id and the salt with no separator); with 3 objects '
              'the first two are DEV and the third TEST; with 2 objects the first is DEV and the second TEST; with 1 object it is DEV if the first hex digit of its hash is even '
              '(0,2,4,6,8,a,c,e), else TEST.')
FILTER_MF3D = ('MetaFood3D candidate: pool index row with status == "usable" AND plate_eligible_hull == 1 in results/mf3d/mesh_plate_eligibility.tsv (mesh_place.eligible(a, "plate") on the real '
               'mesh footprint: volume <= 250 mL and footprint radius x 1.05 <= 0.099 m); the usable_downranked rows are left out.')
FILTER_OPEN = ('Open-licence candidate: assets_open.jsonl row with role "food" and open_ok true and volume_ml <= 250; the footprint test needs the real mesh and is run by the cluster '
               'pre-flight (preflight_needed.tsv).')
NAME_RULE = 'NAME: MetaFood3D = pool field `name`; open = its `category` (lower-case); the same name in both sources is ONE category.'
SID_RULE = ('Scene ids: objects sorted by (category name, object id), scene k gets f"s{first_sid + k}" (one scene per object); every sid must lie in s998000-s998299, outside s996000-s997999 '
            'and in no id list of ids_in_use_scratch.txt or of a committed plan / queue / manifest / list file under results/.')

# Keys every pool row has and an open row lacks may be filled with None ONLY where the generator, QA gate and capture code tolerate it.  Checked by reading the code (synth/spec_hard.py,
# mesh_place.py, batch.py, finalize.py, qa_gate.py, qa_geom.py, qa_colour.py, eval/confirmcap.py); an unknown missing key makes `plan` refuse until someone has looked.
NONE_TOLERATED = {
    "kcal": "spec_hard.add copies NUTRITION keys only `if a.get(k) is not None`; the manifest then has kcal null (no kcal truth for open foods)",
    "carb_g": "not read by the generator (NUTRITION is kcal/carb/fat/protein, not the *_g names)",
    "fat_g": "not read by the generator (see carb_g)",
    "protein_g": "not read by the generator (see carb_g)",
    "ref_volume_ml": "read only by synth.asset_qa (offline, guarded by source == metafood3d) and eval.mf3d_to_scan (MetaFood3D import)",
    "fndds_code": "not read by the generator, QA gate or capture code",
    "mass_suspect": "read only through .get / bool() (poolwide_ng2_manifest.augment, confirmcap.join_check)",
    "status": "not read from asset rows by the plan branch of spec_hard or the QA gate",
    "split": "stale v1 split field, never read",
    "kind": "not read from asset rows (container / surface `kind` only)",
    "audit_flags": "not read by the generator, QA gate or capture code",
    "leakage_note": "not read by the generator, QA gate or capture code",
    "volume_trimesh_ml": "not read by the generator, QA gate or capture code",
    "watertight_trimesh": "not read by the generator, QA gate or capture code",
}

OBJECT_COLS = ("sid", "object", "category", "raw_category", "source", "split", "volume_ml", "sheet_volume_ml", "mass_g_sheet", "kcal_sheet", "truth_mass_source", "mass_suspect", "volume_source",
               "closure", "pool_status", "circ_cm", "in_dev21", "in_val95", "in_train150_plan", "in_sealed285", "in_e2e299", "in_early_sets", "n_in_category", "rank",
               "mass_g_truth", "closure_class", "n_selected_in_category")
EXPOSURE_COLS = ("in_dev21", "in_val95", "in_train150_plan", "in_sealed285", "in_e2e299", "in_early_sets")
SCAN_HINTS = ("plan", "queue", "manifest", "list", "ids", "scenes", "selection", "summary")      # file-name parts of the id lists searched under results/
SCAN_EXTS = (".json", ".jsonl", ".txt", ".tsv", ".csv", ".lst")
OWN_DIR = "mf3d"                            # results/mf3d: this track's own outputs (the files this tool writes carry the new ids); not part of the scan
INLINE_MAX = 240                            # a JSON container of scalars up to this many characters stays on one line

DEFAULTS = {"pool": REPO / "results/poolwide/v2/pool_v2_index.jsonl", "eligibility": REPO / "results/mf3d/mesh_plate_eligibility.tsv",
            "exposure": REPO / "results/mf3d/mesh_exposure.tsv", "open": REPO / "results/openassets/assets_open.jsonl",
            "ids_in_use": REPO / "results/confirm2cap/inputs/ids_in_use_scratch.txt", "results_root": REPO / "results"}


class IdCollisionError(ValueError):
    """A new scene id is outside its range, inside the CONFIRM-2 range or already in use (or the render seed is)."""

    def __init__(self, message: str, report: dict | None = None):
        super().__init__(message)
        self.report = report or {}


# ---- small helpers -------------------------------------------------------------------------------------------------------------------------------------------------------------------
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    return sha256_bytes(Path(p).read_bytes())


def norm_name(s) -> str:
    """lower-case, single spaces; a no-op on every pool `name` (listed in the funnel when it is not)."""
    return " ".join(str(s).lower().split())


def fixed(v: float, nd: int = 6) -> str:
    """Fixed-point text with the trailing zeros trimmed: deterministic and exact to 1e-6."""
    if not math.isfinite(v):
        raise ValueError(f"non-finite number {v!r}")
    s = f"{v:.{nd}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float):
        return fixed(v)
    s = str(v)
    if "\t" in s or "\n" in s or "\r" in s:
        raise ValueError(f"tab or newline inside a table cell: {s!r}")
    return s


def tsv_text(cols, rows) -> str:
    return "\n".join(["\t".join(cols)] + ["\t".join(cell(r.get(c)) for c in cols) for r in rows]) + "\n"


def dumps(obj, _lvl: int = 0) -> str:
    """Deterministic JSON text: sorted keys, 1-space indent, a container of scalars stays on one line when it is short."""
    def scalar(v) -> bool:
        return not isinstance(v, (dict, list, tuple))
    ind, end = " " * (_lvl + 1), " " * _lvl
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        if not all(isinstance(k, str) for k in obj):
            raise TypeError("JSON object keys must be strings")
        items = sorted(obj.items(), key=lambda kv: kv[0])
        if all(scalar(v) for _, v in items):
            line = "{" + ", ".join(f"{json.dumps(k)}: {json.dumps(v, allow_nan=False)}" for k, v in items) + "}"
            if len(line) <= INLINE_MAX:
                return line
        return "{\n" + ",\n".join(f"{ind}{json.dumps(k)}: {dumps(v, _lvl + 1)}" for k, v in items) + "\n" + end + "}"
    if isinstance(obj, (list, tuple)):
        if not obj:
            return "[]"
        if all(scalar(v) for v in obj):
            line = "[" + ", ".join(json.dumps(v, allow_nan=False) for v in obj) + "]"
            if len(line) <= INLINE_MAX:
                return line
        return "[\n" + ",\n".join(f"{ind}{dumps(v, _lvl + 1)}" for v in obj) + "\n" + end + "]"
    return json.dumps(obj, allow_nan=False)


def read_jsonl(path) -> list[dict]:
    rows = []
    for n, ln in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError as e:
                raise ValueError(f"{path}:{n}: not JSON ({e})") from e
    return rows


def read_tsv(path, required=()) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        miss = [c for c in required if c not in (rd.fieldnames or [])]
        if miss:
            raise ValueError(f"{path}: missing column(s) {miss}; header is {rd.fieldnames}")
        return [r for r in rd if any((v or "").strip() for v in r.values() if isinstance(v, str))]


def write_text(path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def _pipeline_import(module: str):
    """Import a pipeline module (eval.*, synth.*) whatever the working directory (python -m tools.mf3_plan from pipeline/ already has it on the path)."""
    import importlib
    try:
        return importlib.import_module(module)
    except ImportError:
        for p in (str(REPO / "pipeline"), str(REPO)):
            if p not in sys.path:
                sys.path.insert(0, p)
        return importlib.import_module(module)


def sid_num(sid: str) -> int:
    return int(str(sid).lstrip("s"))


def fmt_sid(n: int) -> str:
    return f"s{n:06d}"


# ---- the two seeded rules --------------------------------------------------------------------------------------------------------------------------------------------------------
def select_hash(oid: str) -> str:
    return sha256_bytes(f"{SELECT_SALT}|{oid}".encode("utf-8"))


def split_hash(oid: str) -> str:
    return sha256_bytes((oid + SPLIT_SALT).encode("utf-8"))


def closure_class(obj: dict) -> int:
    """0 = natively closed mesh, 1 = repaired / filled (or unknown)."""
    row = obj["row"]
    if obj["kind"] == "mf3d":
        return 0 if row.get("volume_source") == "mesh_weld" else 1
    return 0 if row.get("closure") in ("closed", "closed_after_weld") else 1


def rank_category(cands: list[dict]) -> list[dict]:
    """The candidates of ONE category in ascending (closure_class, select_hash) order; the first MAX_PER_CATEGORY are selected."""
    return sorted(cands, key=lambda o: (o["closure_class"], select_hash(o["object"])))


def split_category(selected: list[dict]) -> dict[str, str]:
    """object id -> DEV | TEST for the selected objects of ONE category (the owner's rule, SPLIT_RULE)."""
    n = len(selected)
    if n > MAX_PER_CATEGORY:
        raise ValueError(f"{n} selected objects in one category; the split rule is defined for at most {MAX_PER_CATEGORY}")
    ordered = sorted(selected, key=lambda o: split_hash(o["object"]))
    if n == 3:
        labels = ["DEV", "DEV", "TEST"]
    elif n == 2:
        labels = ["DEV", "TEST"]
    elif n == 1:
        labels = ["DEV" if split_hash(ordered[0]["object"])[0] in "02468ace" else "TEST"]
    else:
        labels = []
    return {o["object"]: lab for o, lab in zip(ordered, labels)}


# ---- the universe of candidate objects -------------------------------------------------------------------------------------------------------------------------------------------
def _hull_flag(v) -> bool:
    if str(v).strip() not in ("0", "1"):
        raise ValueError(f"plate_eligible_hull must be 0 or 1, got {v!r}")
    return str(v).strip() == "1"


def _index_by_id(rows: list[dict], what: str) -> dict:
    out = {}
    for r in rows:
        if r["id"] in out:
            raise ValueError(f"{what}: duplicate id {r['id']}")
        out[r["id"]] = r
    return out


def build_universe(pool_path, eligibility_path, exposure_path, open_path, exclude=frozenset()) -> dict:
    """Candidate objects of both sources, the funnel numbers (every step counted) and the rows needed later.  `exclude`: object ids removed after the filters (cluster pre-flight failures)."""
    pool = read_jsonl(pool_path)
    pool_by_id = _index_by_id(pool, "pool index")
    elig = _index_by_id(read_tsv(eligibility_path, ("id", "plate_eligible_hull", "circ_cm", "pool_status")), "eligibility table")
    expo = _index_by_id(read_tsv(exposure_path, ("id",) + EXPOSURE_COLS), "exposure table")
    for what, tab in (("eligibility table", elig), ("exposure table", expo)):
        miss, extra = sorted(set(pool_by_id) - set(tab)), sorted(set(tab) - set(pool_by_id))
        if miss or extra:
            raise ValueError(f"{what} and pool index differ: {len(miss)} index ids missing from the table (e.g. {miss[:2]}), {len(extra)} table ids not in the index (e.g. {extra[:2]})")
    open_rows = read_jsonl(open_path)
    open_by_id = _index_by_id(open_rows, "open assets")

    status_counts = Counter(r.get("status") for r in pool)
    usable = [r for r in pool if r.get("status") == "usable"]
    hull_any = [r for r in pool if _hull_flag(elig[r["id"]]["plate_eligible_hull"])]
    mf_cands = [r for r in usable if _hull_flag(elig[r["id"]]["plate_eligible_hull"])]
    status_mismatch = sorted(r["id"] for r in pool if elig[r["id"]]["pool_status"] != r.get("status"))
    food_ok = [r for r in open_rows if r.get("role") == "food" and r.get("open_ok") is True]
    open_cands = [r for r in food_ok if float(r["volume_ml"]) <= OPEN_MAX_VOLUME_ML]
    renamed = sorted({str(r["name"]) for r in pool if norm_name(r["name"]) != r["name"]} | {str(r["category"]) for r in food_ok if norm_name(r["category"]) != r["category"]})

    objects = [{"object": r["id"], "name": norm_name(r["name"]), "raw_category": r["category"], "source": r.get("source", "metafood3d"), "kind": "mf3d", "row": r,
                "elig": elig[r["id"]], "exposure": expo[r["id"]]} for r in mf_cands]
    objects += [{"object": r["id"], "name": norm_name(r["category"]), "raw_category": r["category"], "source": r.get("source", "open"), "kind": "open", "row": r,
                 "elig": None, "exposure": None} for r in open_cands]
    if len({o["object"] for o in objects}) != len(objects):
        raise ValueError("an object id occurs in both sources")
    for o in objects:
        o["closure_class"] = closure_class(o)
    excl = set(exclude)
    unknown = sorted(excl - set(pool_by_id) - set(open_by_id))
    if unknown:
        raise ValueError(f"--exclude: {len(unknown)} id(s) are no object of the pool index or the open assets (e.g. {unknown[:3]})")
    excluded_cands = sorted(o["object"] for o in objects if o["object"] in excl)
    objects = sorted((o for o in objects if o["object"] not in excl), key=lambda o: (o["name"], o["object"]))

    names = sorted({norm_name(r["name"]) for r in pool} | {norm_name(r["category"]) for r in food_ok})
    per_name = {}
    for nm in names:
        mf_all = [r for r in pool if norm_name(r["name"]) == nm]
        mf_usable = [r for r in mf_all if r.get("status") == "usable"]
        ok_all = [r for r in food_ok if norm_name(r["category"]) == nm]
        n_mf = sum(o["kind"] == "mf3d" and o["name"] == nm for o in objects)
        n_op = sum(o["kind"] == "open" and o["name"] == nm for o in objects)
        per_name[nm] = {"mf3d_index_rows": len(mf_all), "mf3d_usable": len(mf_usable), "mf3d_usable_plate_eligible_hull": sum(_hull_flag(elig[r["id"]]["plate_eligible_hull"]) for r in mf_usable),
                        "open_ok": len(ok_all), "open_volume_le_250": sum(float(r["volume_ml"]) <= OPEN_MAX_VOLUME_ML for r in ok_all),
                        "n_metafood3d": n_mf, "n_open": n_op, "n_candidates": n_mf + n_op}
    cand_names = sorted(nm for nm, c in per_name.items() if c["n_candidates"] > 0)
    funnel = {
        "rules": {"metafood3d": FILTER_MF3D, "open": FILTER_OPEN, "name": NAME_RULE},
        "metafood3d": {"index_rows": len(pool), "by_status": dict(sorted(status_counts.items(), key=lambda kv: str(kv[0]))), "categories_in_index": len({r["category"] for r in pool}),
                       "step1_status_usable": len(usable), "step2_plate_eligible_hull_of_usable": len(mf_cands),
                       "cross_check_plate_eligible_hull_any_status": len(hull_any), "cross_check_downranked_plate_eligible_left_out": len(hull_any) - len(mf_cands),
                       "status_differs_between_index_and_eligibility_table": status_mismatch, "names_with_candidates": len({o["name"] for o in objects if o["kind"] == "mf3d"})},
        "open": {"rows_total": len(open_rows), "food_rows": sum(r.get("role") == "food" for r in open_rows), "step1_food_open_ok": len(food_ok),
                 "step2_volume_le_250": len(open_cands), "volume_over_250": sorted(r["id"] for r in food_ok if float(r["volume_ml"]) > OPEN_MAX_VOLUME_ML),
                 "footprint_test_pending_on_cluster": sorted(r["id"] for r in open_cands),
                 "names_with_candidates": len({o["name"] for o in objects if o["kind"] == "open"})},
        "excluded_after_filters": {"n": len(excluded_cands), "objects": excluded_cands},
        "candidates": {"objects": len(objects), "metafood3d": sum(o["kind"] == "mf3d" for o in objects), "open": sum(o["kind"] == "open" for o in objects), "names": len(cand_names),
                       "names_in_both_sources": [nm for nm in cand_names if per_name[nm]["n_metafood3d"] and per_name[nm]["n_open"]],
                       "names_in_both_sources_before_the_filters": [nm for nm in names if per_name[nm]["mf3d_index_rows"] and per_name[nm]["open_ok"]],
                       "names_open_only": [nm for nm in cand_names if per_name[nm]["n_open"] and not per_name[nm]["n_metafood3d"]]},
        "names_changed_by_normalisation": renamed,
        "per_name": per_name,
    }
    return {"objects": objects, "funnel": funnel, "pool_rows": pool, "open_rows": open_rows,
            "inputs_sha256": {Path(p).name: sha256_file(p) for p in (pool_path, eligibility_path, exposure_path, open_path)}}


def names_table(objects: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for o in objects:
        by[o["name"]].append(o)
    return [{"name": nm, "n_metafood3d": sum(o["kind"] == "mf3d" for o in g), "n_open": sum(o["kind"] == "open" for o in g), "sources": "+".join(sorted({o["source"] for o in g}))}
            for nm, g in sorted(by.items())]


def run_names(inp: dict, out_dir) -> dict:
    uni = build_universe(inp["pool"], inp["eligibility"], inp["exposure"], inp["open"])
    rows = names_table(uni["objects"])
    write_text(Path(out_dir) / "easy_names.tsv", tsv_text(("name", "n_metafood3d", "n_open", "sources"), rows))
    write_text(Path(out_dir) / "easy_funnel.json", dumps(uni["funnel"]) + "\n")
    return {"names": len(rows), "universe": uni}


# ---- EASY labels, selection, split -----------------------------------------------------------------------------------------------------------------------------------------------
def read_easy(path) -> dict[str, str]:
    """name -> EASY | NOT from easy_categories.tsv (column `category` = the NAME shown to the labelling model, column `final`)."""
    out: dict[str, str] = {}
    for r in read_tsv(path, ("category", "final")):
        nm, fin = norm_name(r["category"]), (r["final"] or "").strip().upper()
        if fin not in ("EASY", "NOT"):
            raise ValueError(f"{path}: category {nm!r} has final {r['final']!r}; expected EASY or NOT")
        if nm in out:
            raise ValueError(f"{path}: category {nm!r} appears twice")
        out[nm] = fin
    return out


def select_and_split(objects: list[dict], easy: dict[str, str]) -> tuple[list[dict], dict]:
    """The EASY objects -> (the selected objects sorted by (name, object id), per-category counts).  Sets `rank` (1-based in the category's key order) and `split` on every selected object."""
    unlabelled = sorted({o["name"] for o in objects} - set(easy))
    if unlabelled:
        raise ValueError(f"{len(unlabelled)} candidate name(s) have no verdict in the EASY table, e.g. {unlabelled[:5]}")
    by_name: dict[str, list[dict]] = defaultdict(list)
    for o in objects:
        if easy[o["name"]] == "EASY":
            by_name[o["name"]].append(o)
    selected, info = [], {}
    for nm in sorted(by_name):
        ranked = rank_category(by_name[nm])
        for i, o in enumerate(ranked, 1):
            o["rank"] = i
        chosen = ranked[:MAX_PER_CATEGORY]
        sp = split_category(chosen)
        for o in chosen:
            o["split"] = sp[o["object"]]
        selected += chosen
        info[nm] = {"n_candidates": len(ranked), "n_selected": len(chosen), "n_dev": sum(v == "DEV" for v in sp.values()), "n_test": sum(v == "TEST" for v in sp.values()),
                    "n_metafood3d_selected": sum(o["kind"] == "mf3d" for o in chosen), "n_open_selected": sum(o["kind"] == "open" for o in chosen)}
    return sorted(selected, key=lambda o: (o["name"], o["object"])), info


# ---- scene ids -----------------------------------------------------------------------------------------------------------------------------------------------------------------------
_SID_RE = re.compile(r"\bs\d{6}\b")


def ids_in_text(text: str) -> set[str]:
    return set(_SID_RE.findall(text))


def seeds_in_jsonl_text(text: str) -> set[int]:
    out = set()
    for ln in text.splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            for k in ("seed", "seed_arg"):
                if isinstance(r.get(k), int) and not isinstance(r.get(k), bool):
                    out.add(int(r[k]))
    return out


def _under(p: Path, dirs) -> bool:
    return any(d == p or d in p.parents for d in dirs)


def check_ids(sids, seed: int, ids_in_use_file, scan_root, exclude_dirs=(), id_range=ID_RANGE, reserved=(CONFIRM2_RANGE,)) -> dict:
    """The new scene ids (and the render seed with its retry seed) against the allowed range, the reserved CONFIRM-2 range, `ids_in_use_file` (required) and every plan / queue / manifest / list
    file under `scan_root` (the pattern of tools.seal2_plan.disjointness; a missing source is an error, never "no clash").  `exclude_dirs` and <scan_root>/mf3d, the files this tool writes, are
    not read.  Returns the report; `ok` is False on any problem."""
    sids = list(sids)
    new = set(sids)
    if len(new) != len(sids):
        raise ValueError("duplicate scene ids")
    ids_file, root = Path(ids_in_use_file), Path(scan_root)
    if not ids_file.is_file():
        raise FileNotFoundError(f"ids-in-use file {ids_file} is missing: the disjointness check needs it")
    if not root.is_dir():
        raise FileNotFoundError(f"results root {root} is missing: the disjointness check needs it")
    excl = [Path(d).resolve() for d in exclude_dirs] + [(root / OWN_DIR).resolve()]
    file_ids = ids_in_text(ids_file.read_text(errors="replace"))
    hits: dict[str, set[str]] = defaultdict(set)
    seen: set[str] = set()
    seeds_used: set[int] = set()
    sources: dict[str, dict] = {}
    n_scanned = 0
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in SCAN_EXTS or not any(h in p.name.lower() for h in SCAN_HINTS):
            continue
        if p.resolve() == ids_file.resolve() or _under(p.resolve(), excl):
            continue
        n_scanned += 1
        text = p.read_text(errors="replace")
        ids = ids_in_text(text)
        sd = seeds_in_jsonl_text(text) if p.suffix.lower() == ".jsonl" else set()
        seen |= ids
        seeds_used |= sd
        if ids or sd:
            rel = p.relative_to(root).as_posix()
            sources[rel] = {"ids": len(ids), "seeds": len(sd)}
            for i in ids & new:
                hits[i].add(rel)
    for i in new & file_ids:
        hits[i].add("ids_in_use_file")
    outside = sorted(s for s in new if not id_range[0] <= sid_num(s) < id_range[1])
    in_reserved = sorted(s for s in new if any(a <= sid_num(s) < b for a, b in reserved))
    clashes = {s: sorted(v) for s, v in sorted(hits.items())}
    mine = {seed, seed + RETRY_SEED_STEP}
    clash_seeds = sorted(mine & (seeds_used | {s + RETRY_SEED_STEP for s in seeds_used}))
    return {"ok": not (outside or in_reserved or clashes or clash_seeds), "n_sids": len(sids), "first_sid": min(new) if new else None, "last_sid": max(new) if new else None,
            "id_range": f"{fmt_sid(id_range[0])}-{fmt_sid(id_range[1] - 1)}", "reserved_ranges": [f"{fmt_sid(a)}-{fmt_sid(b - 1)}" for a, b in reserved],
            "ids_outside_allowed_range": outside, "ids_inside_reserved_range": in_reserved, "clashing_ids": clashes,
            "ids_in_use_file": {"n_ids": len(file_ids), "max": max(file_ids) if file_ids else None, "n_clashes": len(new & file_ids)},
            "scan": {"files_scanned": n_scanned, "files_with_ids_or_seeds": len(sources), "n_ids_in_scanned_files": len(seen), "max_id_in_scanned_files": max(seen) if seen else None,
                     "name_hints": list(SCAN_HINTS), "extensions": list(SCAN_EXTS), "not_read": ["--out", "--plan-dir", f"<results root>/{OWN_DIR}", "the ids-in-use file (read on its own)"]},
            "seeds": {"render_seed": seed, "retry_seed": seed + RETRY_SEED_STEP, "seeds_in_use_checked": sorted(seeds_used), "clashing_seeds": clash_seeds},
            "sources": sources}


def require_ids_ok(report: dict) -> None:
    if report["ok"]:
        return
    why = []
    if report["ids_outside_allowed_range"]:
        why.append(f"outside {report['id_range']}: {report['ids_outside_allowed_range'][:5]}")
    if report["ids_inside_reserved_range"]:
        why.append(f"inside the reserved range {report['reserved_ranges']}: {report['ids_inside_reserved_range'][:5]}")
    if report["clashing_ids"]:
        why.append(f"already in use: {dict(list(report['clashing_ids'].items())[:5])}")
    if report["seeds"]["clashing_seeds"]:
        why.append(f"render seed in use: {report['seeds']['clashing_seeds']}")
    raise IdCollisionError("scene id check failed: " + "; ".join(why), report)


# ---- generator files -----------------------------------------------------------------------------------------------------------------------------------------------------------------
def open_density(category: str) -> float:
    """Bulk density the generator multiplies the volume of an unweighed asset by: synth.density.density_for(category, "piece") (spec_hard.add: mass_g null -> volume x s^3 x density)."""
    return float(_pipeline_import("synth.density").density_for(category, "piece"))


def easy_open_row(row: dict, pool_always: set[str]) -> dict:
    """The open catalog row as the EASY assets file needs it: `serve` "plated" (data-only fix of the whole_produce trap of spec_hard.servable) and every key the pool rows always have
    (None where the generator tolerates it; an unknown missing key raises)."""
    out = dict(row)
    out["serve"] = "plated"
    missing = sorted(pool_always - set(out))
    unknown = [k for k in missing if k not in NONE_TOLERATED]
    if unknown:
        raise ValueError(f"pool key(s) {unknown} are missing from open row {row['id']} and are not in NONE_TOLERATED: check that the generator tolerates None, then add them")
    for k in missing:
        out[k] = None
    return out


def object_row(o: dict, sid: str, info: dict) -> dict:
    r = o["row"]
    base = {"sid": sid, "object": o["object"], "category": o["name"], "raw_category": o["raw_category"], "source": o["source"], "split": o["split"], "volume_ml": float(r["volume_ml"]),
            "volume_source": r.get("volume_source"), "n_in_category": info["n_candidates"], "rank": o["rank"], "closure_class": o["closure_class"], "n_selected_in_category": info["n_selected"]}
    if o["kind"] == "mf3d":
        circ = str(o["elig"].get("circ_cm") or "").strip()
        base.update(sheet_volume_ml=r.get("ref_volume_ml"), mass_g_sheet=r.get("mass_g"), kcal_sheet=r.get("kcal"), truth_mass_source="sheet weight", mass_suspect=r.get("mass_suspect"),
                    closure=None, pool_status=r.get("status"), circ_cm=float(circ) if circ else None, mass_g_truth=r.get("mass_g"))
        base.update({c: o["exposure"].get(c) for c in EXPOSURE_COLS})
    else:
        dens = open_density(o["name"])
        base.update(sheet_volume_ml=None, mass_g_sheet=None, kcal_sheet=None, truth_mass_source=f"generator density table, volume x {dens:g}", mass_suspect=None, closure=r.get("closure"),
                    pool_status=None, circ_cm=None, mass_g_truth=float(r["volume_ml"]) * dens)
        base.update({c: None for c in EXPOSURE_COLS})
    return base


def _extent_cm(row: dict) -> str:
    return "x".join(fixed(100 * float(v), 1) for v in row["extent_m"])


def run_plan(inp: dict, easy_path, out_dir, plan_dir, cluster_root: str = CLUSTER_ROOT, first_sid: int = FIRST_SID, seed: int = SEED, exclude_path=None, ids_in_use=None,
             results_root=None) -> dict:
    ids_in_use = ids_in_use or DEFAULTS["ids_in_use"]
    results_root = results_root or DEFAULTS["results_root"]
    cluster_root = str(cluster_root).rstrip("/")
    if not cluster_root.startswith("/"):
        raise ValueError(f"--cluster-root must be an absolute cluster path, got {cluster_root!r}")
    exclude: set[str] = set()
    if exclude_path:
        exclude = {ln.split("\t")[0].strip() for ln in Path(exclude_path).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.lstrip().startswith("#")}
    uni = build_universe(inp["pool"], inp["eligibility"], inp["exposure"], inp["open"], exclude)
    easy = read_easy(easy_path)
    selected, cat_info = select_and_split(uni["objects"], easy)
    if not selected:
        raise ValueError("no EASY object: nothing to plan")
    sids = [fmt_sid(first_sid + k) for k in range(len(selected))]
    out, pdir = Path(out_dir), Path(plan_dir)
    rep = check_ids(sids, seed, ids_in_use, results_root, exclude_dirs=(out, pdir))
    ids_check_text = dumps(rep) + "\n"
    write_text(out / "easy_ids_check.json", ids_check_text)
    require_ids_ok(rep)                                                                      # a clash writes the report above and nothing else

    pool_always = set.intersection(*[set(r) for r in uni["pool_rows"]]) if uni["pool_rows"] else set()
    pool_optional = Counter(k for r in uni["pool_rows"] for k in r if k not in pool_always)
    assets, scenes, rows, links, pre, objrows = [], {}, [], [], [], []
    filled: set[str] = set()
    open_only: set[str] = set()
    serve_changed: dict[str, str] = {}
    for sid, o in zip(sids, selected):
        r = o["row"]
        link = o["object"] + COLLISION_SUFFIX
        if o["kind"] == "open":
            new = easy_open_row(r, pool_always)
            filled |= set(new) - set(r)
            open_only |= set(r) - pool_always - set(pool_optional)
            if r.get("serve") != "plated":
                serve_changed[o["object"]] = r.get("serve")
            if (r.get("collision") or {}).get("file") not in (None, link):
                raise ValueError(f"open row {o['object']}: collision file {r['collision']['file']!r} is not {link!r}")
            assets.append(new)
            pre.append({"object": o["object"], "name": o["name"], "source": o["source"], "volume_ml": float(r["volume_ml"]), "extent_cm_xyz": _extent_cm(r), "path": r["path"],
                        "test": "plate footprint on the real mesh: mesh_place.eligible(a, 'plate'), hull radius x 1.05 <= 0.099 m (the volume test passed locally)"})
            src_dir = COLLISION_SRC["open"]
        else:
            assets.append(r)
            src_dir = COLLISION_SRC["mf3d"]
        links.append({"object": o["object"], "source": f"{src_dir}/{link}", "link": link})
        scenes[sid] = {"dish": DISH, "items": [{"id": o["object"], "name": o["name"], "category": o["raw_category"], "family": o["raw_category"], "scale": SCALE}],
                       "split": SET, "set": SET, "recipe": RECIPE, "stratum": STRATUM, "planned_stratum": STRATUM, "layout": LAYOUT, "seed": seed, "obj_split": o["split"]}
        rows.append({"sid": sid, "pool": POOL_LABEL, "stock_root": f"{cluster_root}/gen", "assets": f"{cluster_root}/plan/assets_{SET}.jsonl", "plan": f"{cluster_root}/plan/plan.json",
                     "collision": f"{cluster_root}/collision", "rejects": REJECTS, "seed": str(seed), "layout": LAYOUT, "gap": GAP, "recipe": RECIPE, "set": SET})
        objrows.append(object_row(o, sid, cat_info[o["name"]]))
    cc = _pipeline_import("eval.confirmcap")
    if tuple(cc.COLS) != JOB_COLS:
        raise RuntimeError(f"eval.confirmcap.COLS changed: {cc.COLS}")
    files = {
        "plan.json": dumps({"seed": seed, "set": SET, "scenes": scenes}) + "\n",
        "assets_easy.jsonl": "".join(json.dumps(a) + "\n" for a in assets),
        "rows.tsv": "".join(cc.format_row(r) + "\n" for r in rows),
        "ids.txt": "".join(s + "\n" for s in sids),
        "collision_links.tsv": tsv_text(("object", "source", "link"), links),
        "preflight_needed.tsv": tsv_text(("object", "name", "source", "volume_ml", "extent_cm_xyz", "path", "test"), pre),
        "easy_objects.tsv": tsv_text(OBJECT_COLS, objrows),
        "easy_split.tsv": tsv_text(("object", "category", "split"), [{"object": o["object"], "category": o["name"], "split": o["split"]} for o in selected]),
        "easy_ids_check.json": ids_check_text,
    }
    easy_bytes = Path(easy_path).read_bytes()
    easy_names = [nm for nm, fin in easy.items() if fin == "EASY"]
    cand_names = {o["name"] for o in uni["objects"]}
    meta = {
        "set": SET, "seed": seed, "retry_seed": seed + RETRY_SEED_STEP, "first_sid": sids[0], "last_sid": sids[-1], "id_range": rep["id_range"], "dish": DISH, "scale": SCALE, "layout": LAYOUT,
        "gap": GAP, "recipe": RECIPE, "stratum": STRATUM, "max_per_category": MAX_PER_CATEGORY,
        "rules": {"select": SELECT_RULE, "split": SPLIT_RULE, "candidates_metafood3d": FILTER_MF3D, "candidates_open": FILTER_OPEN, "name": NAME_RULE, "scene_ids": SID_RULE},
        "counts": {"objects": len(selected), "scenes": len(selected), "categories": len(cat_info), "by_source": dict(sorted(Counter(o["source"] for o in selected).items())),
                   "by_split": dict(sorted(Counter(o["split"] for o in selected).items())),
                   "by_source_x_split": {f"{k[0]}/{k[1]}": v for k, v in sorted(Counter((o["source"], o["split"]) for o in selected).items())},
                   "categories_by_n_selected": {str(k): v for k, v in sorted(Counter(c["n_selected"] for c in cat_info.values()).items())}, "by_category": cat_info,
                   "sid_mod4_by_split": {f"{m}/{s}": n for (m, s), n in sorted(Counter((sid_num(sid) % 4, o["split"]) for sid, o in zip(sids, selected)).items())}},
        "easy_categories": {"sha256": sha256_bytes(easy_bytes), "n_names_labelled": len(easy), "n_easy": len(easy_names), "n_not": len(easy) - len(easy_names),
                            "easy_names_without_candidates": sorted(nm for nm in easy_names if nm not in cat_info), "labelled_names_that_are_no_candidate_name": sorted(set(easy) - cand_names)},
        "exclusions": {"file_sha256": sha256_bytes(Path(exclude_path).read_bytes()) if exclude_path else None, "ids": sorted(exclude)},
        "funnel": {k: uni["funnel"][k] for k in ("metafood3d", "open", "excluded_after_filters", "candidates")},
        "asset_rows": {"pool_keys_in_every_row": sorted(pool_always), "pool_keys_in_some_rows_only": dict(sorted(pool_optional.items())),
                       "pool_keys_missing_from_open_rows_filled_with_none": sorted(filled), "none_tolerated_because": {k: NONE_TOLERATED[k] for k in sorted(filled)},
                       "open_only_keys_kept": sorted(open_only), "optional_pool_keys_not_added_to_open_rows": sorted(pool_optional),
                       "open_serve_changed_to_plated": dict(sorted(serve_changed.items())), "metafood3d_rows": "unchanged (json.dumps of the index row)"},
        "ids_check_ok": rep["ok"], "inputs_sha256": dict(uni["inputs_sha256"], **{Path(easy_path).name: sha256_bytes(easy_bytes)}),
        "outputs_sha256": {n: sha256_bytes(t.encode("utf-8")) for n, t in sorted(files.items())},
        "columns": {"rows.tsv": list(JOB_COLS), "easy_objects.tsv": list(OBJECT_COLS), "collision_links.tsv": ["object", "source", "link"]},
    }
    for name in ("plan.json", "assets_easy.jsonl", "rows.tsv", "ids.txt", "collision_links.tsv", "preflight_needed.tsv"):
        write_text(pdir / name, files[name])
    for name in ("easy_objects.tsv", "easy_split.tsv"):
        write_text(out / name, files[name])
    write_text(out / "easy_plan_meta.json", dumps(meta) + "\n")
    return {"objects": len(selected), "categories": len(cat_info), "by_source": meta["counts"]["by_source"], "by_split": meta["counts"]["by_split"], "first_sid": sids[0], "last_sid": sids[-1],
            "ids_ok": rep["ok"], "open_preflight": len(pre), "meta": meta}


# ---- command line ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def _refuse_inside_pipeline(*paths) -> None:
    """`--out results/mf3d` run from pipeline/ would write pipeline/results/mf3d: refuse any output directory inside pipeline/."""
    pl = (REPO / "pipeline").resolve()
    for p in paths:
        q = Path(p).resolve()
        if q == pl or pl in q.parents:
            raise SystemExit(f"{p} resolves to {q}, inside pipeline/: paths are relative to the working directory (from pipeline/ pass ../results/mf3d)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("names", "plan"):
        p = sub.add_parser(name)
        p.add_argument("--out", required=True, help="directory of the committed tables (results/mf3d)")
        p.add_argument("--pool", default=str(DEFAULTS["pool"]))
        p.add_argument("--eligibility", default=str(DEFAULTS["eligibility"]))
        p.add_argument("--exposure", default=str(DEFAULTS["exposure"]))
        p.add_argument("--open", default=str(DEFAULTS["open"]), help="results/openassets/assets_open.jsonl")
        if name == "plan":
            p.add_argument("--easy", required=True, help="easy_categories.tsv: category, verdict_*, final (EASY | NOT)")
            p.add_argument("--plan-dir", required=True, help="directory of the files that go to the cluster (plan.json, assets_easy.jsonl, rows.tsv, ...)")
            p.add_argument("--cluster-root", default=CLUSTER_ROOT)
            p.add_argument("--first-sid", type=int, default=FIRST_SID)
            p.add_argument("--seed", type=int, default=SEED)
            p.add_argument("--exclude", default=None, help="object ids (first column, # comments) that failed the cluster pre-flight: removed after the filters")
            p.add_argument("--ids-in-use", default=str(DEFAULTS["ids_in_use"]))
            p.add_argument("--results-root", default=str(DEFAULTS["results_root"]), help="searched for plan / queue / manifest / list files (the ids and seeds in use)")
    a = ap.parse_args(argv)
    _refuse_inside_pipeline(a.out, getattr(a, "plan_dir", a.out))
    inp = {"pool": a.pool, "eligibility": a.eligibility, "exposure": a.exposure, "open": a.open}
    if a.cmd == "names":
        res = run_names(inp, a.out)
        f = res["universe"]["funnel"]["candidates"]
        print(f"{res['names']} names ({f['objects']} candidate objects: {f['metafood3d']} MetaFood3D + {f['open']} open; {len(f['names_open_only'])} names open-only, "
              f"{len(f['names_in_both_sources'])} in both sources)")
        return 0
    try:
        res = run_plan(inp, a.easy, a.out, a.plan_dir, a.cluster_root, a.first_sid, a.seed, a.exclude, a.ids_in_use, a.results_root)
    except IdCollisionError as e:
        print(f"REFUSED: {e} (report: {Path(a.out) / 'easy_ids_check.json'}; no generator file written)", file=sys.stderr)
        return 1
    print(f"{res['objects']} objects in {res['categories']} categories {res['by_source']} {res['by_split']}; scenes {res['first_sid']}-{res['last_sid']}; ids check ok {res['ids_ok']}; "
          f"{res['open_preflight']} open object(s) need the cluster footprint pre-flight")
    return 0


if __name__ == "__main__":
    sys.exit(main())
