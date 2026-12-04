"""FROZEN-1: the one frozen, plate-only, fully automatic end-to-end configuration (docs/FROZEN_CONFIG.md).

NOTHING IN THIS FILE IS TUNED.  Every value is the setting its own study chose; the source (doc and section) is written next to it.  The runner
(`eval.frozen_run`) and the scorer (`eval.frozen_score`) read their constants from here so that the documentation, the code and the sealing hash agree.

Components (decided by the planner, 2026-12-03):
  1 capture        T2 = the stock ring + 8 low frames at 20 deg elevation (docs/LOW_RING.md 0.3 / 1.9)            -> a property of the scan directory
  2 poses / depth  exported poses + the shipped pose refinement, run_meal defaults ("rung B")                      -> run_meal defaults (main.SETTINGS)
  3 segmentation   SAM 3 + P8a (top-k name detections, k = count) + A1 heatmap name assignment                     -> P8_CFG, A1_CFG
  4 volume         the shipped estimator through run_meal, learned correction OFF (volume_pipeline_ml)             -> main.SETTINGS minus PLATED_STACK["learned_correction"]
  5 naming         A5 of docs/NAME_3D.md: MiniCPM-V 4.6 + SigLIP 2 So400m pooled top-10 shortlist (C2.R.k5.K10.T0)  -> A5
  6 density / kcal the adopted rule of the shipped pipeline (density_table.estimate_mass, nutrition table, kcal fallback)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]            # repo (or deployed code dir) root

ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")      # the 2 x 2 {stock, T2} x {shipped segmentation + naming, P8 + A1 + A5} + NAM8 (FROZEN1 with the shipped 8B namer; docs/CONFIRM_PREREG.md H4)
DIAG_ARMS = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")  # diagnostics: GT masks + GT names (volume ceiling) / oracle names through the FROZEN-1 segmentation chain
ARM_SPEC = {                                          # arm -> (capture tag, chain)
    "BASE": ("T0", "shipped"), "CAP": ("T2", "shipped"), "SEG": ("T0", "frozen"), "FROZEN1": ("T2", "frozen"), "NAM8": ("T2", "frozen_n8b"),
    "GTM_T0": ("T0", "gt"), "GTM_T2": ("T2", "gt"), "ORN_T0": ("T0", "oracle_names"), "ORN_T2": ("T2", "oracle_names"),
    "STM_R": ("R", "stored"),                         # gate g1 only: stored real SAM 3 masks + oracle names through run_meal defaults (docs/REAL_CHECK.md T2)
}
SCENE_LIMIT_S = {"cpu": 3600, "gpu": 7200}            # per (arm, scene) cell of a CPU stage / per scan of a GPU stage; a time-out is a PIPELINE FAILURE (crash row, docs/CONFIRM_PREREG.md 8.4)

# ---- 3. segmentation ------------------------------------------------------------------------------------------------------------------
# SAM 3 image mode, the dump format of eval.samlift_dump: score floor 0.05, <= 60 detections per prompt, frames resized to image side 1008 exactly as segment_scan does.
SAM_MIN_THRESH, SAM_CAP, SAM_IMAGE_SIDE = 0.05, 60, 1008
GENERIC_PHRASE = "single food item"                   # shipped plated stack (main.PLATED_STACK["generic_prompt"]) and the generic key of every dump of the P8 / A1 studies
AUX_PROMPTS = ("plate", "bowl", "cup", "fork", "knife", "spoon", "napkin", "phone", "sauce", "food item")   # segment.CONTAINER / CLUTTER prompts + eval.samlift_dump.EXTRA_PROMPTS
# P8 = "top-detection filter" of docs/SAM_PROMPTING.md Addendum 1 (P8a: k = the count of the name; P8b k = 1; P8c count and >= 0.5 x best).  eval.sp2_filter.filter_dets cfg.
P8_CFG = {"topk": "count"}                            # P8a.  NOTE: the sp2 "FROZEN configuration" (Addendum 3) is Ca = P8a o P3fg; P3fg is NOT part of FROZEN-1 (see docs/FROZEN_CONFIG.md).
# A1 = heatmap evidence + count-constrained Hungarian assignment of the name set to the kept instances (docs/HEATMAP_CONSENSUS.md Part A); frozen config file:
A1_FROZEN_JSON = ROOT / "results" / "heat" / "names" / "frozen.json"
A1_CFG_DEFAULT = {"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": None, "tau_bg": None}          # == frozen.json["A1"] (checked by a test)
HEAT_CFG = dict(depth_tol=0.01, dist_ref=0.35, floor=0.05, beta=1.0, eps=0.02, c_t=0.3, tau=(0.3, 0.5, 0.7), roi_r=0.18, h_lo=-0.01, h_hi=0.15, pose_refine=True,
                min_item_points=50)                   # == eval.heat_field.CFG (the field of the A1 study; checked by a test)

# ---- 5. naming: A5 --------------------------------------------------------------------------------------------------------------------
A5 = {
    "label": "C2.R.k5.K10.T0",                        # docs/NAME_3D.md amendment A5, results/name3d/dev/freeze_A5.md (commit 61566951)
    "vlm_hf_id": "openbmb/MiniCPM-V-4_6", "vlm_served_name": "mcpm", "vlm_dir": "name3d/models/minicpmv46",   # under $S
    "embedder": "siglip2_so400m", "embedder_dir": "name3d/models/siglip2_so400m", "template": "a photo of {}, a type of food.",
    "vocab": "V1 = vocab.json['table'] of the crop-naming bundle ($S/name3d/b0/vocab.json)", "vocab_dir": "name3d/b0/vocab.json",
    "views": 5, "view_side": 896, "shortlist_k": 10, "size_text": False, "temperature": 0.0, "extra_body": None,
}
B0_8B = {"vlm_hf_id": "Qwen/Qwen3-VL-8B-Instruct", "note": "shipped namer (foodscan.naming.name_scan, 3 food-footprint crops, vote=True); BASE / CAP"}

# ---- capture ---------------------------------------------------------------------------------------------------------------------------
T2_SPEC = {"frames": 32, "low_frames": 8, "elevation_deg": 20, "source": "docs/LOW_RING.md 0.3 arm T2, section 1.9"}

# ---- files that define FROZEN-1 (re-hashed at sealing) ---------------------------------------------------------------------------------
CODE_FILES = [
    "pipeline/eval/frozen_config.py", "pipeline/eval/frozen_run.py", "pipeline/eval/frozen_gpu.py", "pipeline/eval/frozen_a1.py", "pipeline/eval/frozen_score.py",
    "pipeline/eval/sp2_filter.py", "pipeline/eval/sp2_metrics2d.py", "pipeline/eval/heat_field.py", "pipeline/eval/heat_core.py", "pipeline/eval/heat_volume.py",
    "pipeline/eval/heat_name.py", "pipeline/eval/name3d_prep.py", "pipeline/eval/name3d_geom.py", "pipeline/eval/name3d_embed.py", "pipeline/eval/name3d_arms.py",
    "pipeline/eval/name3d_run.py", "pipeline/eval/cropname_run.py", "pipeline/eval/cropname_arms.py", "pipeline/eval/cropname_crops.py", "pipeline/eval/cropname_core.py",
    "pipeline/eval/kcal_e2e_plated.py", "pipeline/eval/honest_metric.py", "pipeline/eval/samlift_freed.py", "pipeline/eval/volseg_run.py", "pipeline/eval/surfbias_run.py",
    "pipeline/eval/lowring_run.py", "pipeline/eval/realcheck_run.py",
]
CONFIG_FILES = ["results/heat/names/frozen.json", "data/density/bulk_density.csv", "data/density/bulk_density_fao.csv", "data/nutrition_local.csv",
                "data/fndds/fndds_2019_2020_per100g.csv", "data/densities.csv", "data/name_overrides.csv"]   # gitignored data files: hashed when present, listed as absent otherwise
FOODSCAN_GLOB = "pipeline/foodscan/*.py"             # every file of the (fingerprinted) shipped pipeline; pipeline_fingerprint() is the hash the learned checkpoint guards


def sha256_file(p: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


# Everything that is hashed at sealing (audit, docs/FROZEN_AUDIT.md): the whole pipeline/ tree (code and the json it loads, not caches), the frz_* job scripts, the A1 configuration, the two documents
# that define the study, and (cluster deployment only, `data_tree=True`) every file under data/.  The older CODE_FILES / CONFIG_FILES lists above stay as the documented core.
HASH_TREES = ("pipeline", "scripts/bouchet")
HASH_TREE_EXT = (".py", ".json", ".sh", ".sbatch", ".csv", ".md")
HASH_SINGLE = ("results/heat/names/frozen.json", "results/frozen/model_hashes.txt", "docs/CONFIRM_PREREG.md", "docs/FROZEN_CONFIG.md")
SKIP_PARTS = ("__pycache__", ".pytest_cache", ".git")


def tree_hashes(root: Path, subdir: str, exts: tuple | None = None, prefix_filter=None) -> dict[str, str]:
    """{relative path: sha256} of every file under root/subdir (sorted; caches skipped; `exts` None = every file)."""
    out: dict[str, str] = {}
    base = Path(root) / subdir
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*")):
        if not p.is_file() or any(x in p.parts for x in SKIP_PARTS) or p.name.endswith(".pyc"):
            continue
        if exts is not None and p.suffix not in exts:
            continue
        rel = str(p.relative_to(root))
        if prefix_filter is not None and not prefix_filter(rel):
            continue
        out[rel] = sha256_file(p)
    return out


def defining_files(root: Path = ROOT, data_tree: bool = False) -> dict[str, str | None]:
    """{relative path: sha256 or None when absent} for everything that defines FROZEN-1 and its scorer: the documented core lists (CODE_FILES, CONFIG_FILES, every pipeline/foodscan/*.py), the whole
    pipeline/ tree, the scripts/bouchet job scripts that start with frz_, the single files of HASH_SINGLE and, with data_tree, every file under data/ (the deployed copy on the cluster is small; a developer
    checkout holds multi-GB datasets there, so it is opt-in)."""
    root = Path(root)
    names = list(CODE_FILES) + list(CONFIG_FILES) + sorted(str(p.relative_to(root)) for p in root.glob(FOODSCAN_GLOB)) + list(HASH_SINGLE)
    out: dict[str, str | None] = {n: (sha256_file(root / n) if (root / n).is_file() else None) for n in names}
    out.update(tree_hashes(root, "pipeline", HASH_TREE_EXT))
    out.update(tree_hashes(root, "scripts/bouchet", HASH_TREE_EXT, prefix_filter=lambda r: Path(r).name.startswith("frz_")))
    if data_tree:
        out.update(tree_hashes(root, "data", None))
    return out


class SceneTimeout(RuntimeError):
    """The per-scene limit of SCENE_LIMIT_S was exceeded (a pipeline failure, never an infrastructure failure)."""


import contextlib   # noqa: E402
import signal       # noqa: E402


@contextlib.contextmanager
def scene_limit(seconds: float):
    """Raise SceneTimeout in the main thread after `seconds` (SIGALRM; no-op when not in the main thread or on a platform without SIGALRM)."""
    if not hasattr(signal, "SIGALRM") or seconds is None or seconds <= 0:
        yield
        return

    def handler(signum, frame):
        raise SceneTimeout(f"per-scene limit of {seconds:.0f} s exceeded")

    try:
        old = signal.signal(signal.SIGALRM, handler)
    except ValueError:                                                                          # not the main thread
        yield
        return
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def verify(seal_json: str, root: Path = ROOT) -> int:
    """Compare the files of a seal ({"files": {path: sha256 | null}}) with the tree under `root`: every listed path is hashed (absent = null) and every mismatch is printed; 0 when all agree
    (the confirm command refuses to start otherwise).  Files that exist now but are not in the seal are not an error here (the seal is the list of what defines the study); `frozen_seal verify`
    additionally compares the file SET of pipeline/ and the frz_ scripts."""
    seal = json.loads(Path(seal_json).read_text())["files"]
    root = Path(root)
    bad = []
    for k, v in seal.items():
        f = root / k
        now = sha256_file(f) if f.is_file() else None
        if now != v:
            bad.append((k, v, now))
    for k, want, got in bad:
        print(f"HASH MISMATCH {k}: sealed {want} now {got}")
    print(f"seal verified ({len(seal)} files)" if not bad else f"{len(bad)} mismatches")
    return 1 if bad else 0


def load_a1_cfg() -> dict:
    """The frozen A1 configuration from results/heat/names/frozen.json (falls back to A1_CFG_DEFAULT when the file is absent, e.g. in a deploy without results/)."""
    if A1_FROZEN_JSON.is_file():
        return dict(json.loads(A1_FROZEN_JSON.read_text())["A1"])
    return dict(A1_CFG_DEFAULT)


def norm_name(s) -> str:
    """The single normalisation of food names used for SAM prompts, the heat field and A1 (lower case, single spaces, underscores to spaces)."""
    return " ".join(str(s).replace("_", " ").lower().split())


def sam_prompts(names: list[str]) -> list[str]:
    """Prompt list of one dump: the generic key, the generic phrase (both answered by GENERIC_PHRASE), the names, the aux prompts; no duplicates, order fixed."""
    out: list[str] = []
    for p in ["food", GENERIC_PHRASE, *[norm_name(n) for n in names], *AUX_PROMPTS]:
        if p not in out:
            out.append(p)
    return out


if __name__ == "__main__":                              # python -m eval.frozen_config hashes [--data-tree] | verify SEAL.json
    import sys
    if len(sys.argv) >= 2 and sys.argv[1] == "hashes":
        print(json.dumps({"files": defining_files(data_tree="--data-tree" in sys.argv)}, indent=1))
    elif len(sys.argv) >= 3 and sys.argv[1] == "verify":
        sys.exit(verify(sys.argv[2]))
    else:
        print(__doc__)
