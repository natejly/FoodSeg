"""Real-scan check of the mask-evidence flags (support_local / halo_fix / mask_carve) on the two masked phone scans.

  EB_WORK=/tmp/mev/work OMP_NUM_THREADS=1 python -m eval.mask_evidence_real SCAN OUT.json [--only raw_default,ref_all]   (from pipeline/)

tag = <poses>_<variant>; poses raw = ARKit, ref = refined (the held-fixed halo_prep refinement: --pose-refine with
use_masks, raw=True, stride=2, win=5, w_sil=1, w_obj=1, rule='object'; read from /tmp/halo/<scan>/prep.npz, written once to
poses_refined.json of the scratch dir). Scratch dirs under EB_WORK hold symlinks only; masks are read from
EB_MASKS (default <main repo>/results/real_meals/<scan>/masks); nothing is written under data/.
Item GT (mass / handbook density, not measured): kiwi 90.5 mL, sweet potato 252 mL.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from foodscan import run_meal as RM  # noqa: E402

MAIN = Path("/Users/natejly/Desktop/Thesis")
WORK = Path(os.environ.get("EB_WORK", "/tmp/mev/work"))
SCANS = Path(os.environ.get("EB_SCANS", MAIN / "data/scans"))
MASKS = Path(os.environ.get("EB_MASKS", MAIN / "results/real_meals"))
PREP = Path(os.environ.get("EB_PREP", "/tmp/halo"))
GT = {"kiwi": 90.5, "sweet potato": 252.0}
IDS = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}
CV = np.diag([1.0, -1.0, -1.0, 1.0])
STACK = {"carve_shell_model": True, "carve_view_stride": 1, "carve_hidden_model": "frac",   # = the carve default stack
         "pose_refine": False, "support_local": False, "dish_surface": "off"}   # pinned off: tables predate refine/S default-on; VARIANTS override
VARIANTS = {"default": {}, "slocal": {"support_local": True}, "slocal_const": {"support_local": True, "support_local_fit": "const"},
            "halo": {"halo_fix": True}, "halo_slocal": {"halo_fix": True, "support_local": True}, "sil": {"mask_carve": True},
            "all": {"support_local": True, "halo_fix": True, "mask_carve": True}}

_fuse, _cache = RM.fuse, {}


def fuse_cached(scan, voxel=0.0015, stride=2):     # fuse is deterministic given poses + depth; key includes the halo edit
    key = (len(scan.frames), voxel, stride, tuple(round(float(f.T_cw[:3, 3].sum()), 7) for f in scan.frames[::10]),
           round(sum(float(f.depth_edit.sum()) for f in scan.frames if f.depth_edit is not None), 3))
    if key not in _cache:
        _cache[key] = _fuse(scan, voxel=voxel, stride=stride)
    return _cache[key]


RM.fuse = fuse_cached


PERTURB = {}      # mask_perturb spec set by --perturb: the masks of the scratch dir are a perturbed copy (poses stay the unperturbed refined ones)


def scan_dir(scan: str) -> Path:
    d = WORK / (scan + ("_p" + "".join(f"{k}{v}" for k, v in sorted(PERTURB.items())) if PERTURB else ""))
    d.mkdir(parents=True, exist_ok=True)
    for n in ("conf", "depth", "frames.jsonl", "meta.json", "rgb", "smooth_depth"):
        t = d / n
        if not t.exists() and not t.is_symlink():
            t.symlink_to(SCANS / scan / n)
    if not (d / "masks").exists():
        if PERTURB:
            from eval.mask_perturb import perturb_dir
            perturb_dir(MASKS / scan / "masks", d / "masks", PERTURB)
        else:
            (d / "masks").symlink_to(MASKS / scan / "masks")
    pr = PREP / scan / "prep.npz"
    if pr.exists() and not (d / "poses_refined.json").exists():
        z = np.load(pr)
        (d / "poses_refined.json").write_text(json.dumps({str(int(i)): (z["P_ref"][k] @ CV).tolist() for k, i in enumerate(z["idx"])}))
    return d


def run(scan: str, tag: str) -> dict:
    pose, var = tag.split("_", 1)
    _cache.clear() if len(_cache) > 6 else None
    r = RM._run(scan_dir(scan), nutrition=False, poses="refined" if pose == "ref" else "arkit", **{**STACK, **VARIANTS[var]})
    items = {}
    for i in r["items"]:
        nm = IDS[scan].get(i["id"], i["name"])
        sl = i.get("support_local") or {}
        items[nm] = {"vol": i["volume_ml"], "raw": i.get("carve_raw_ml"), "hidden": i.get("hidden_ml"), "fp_cm2": i["footprint_cm2"], "h_mm": i["height_mm"],
                     "err_pct": 100 * (i["volume_ml"] / GT[nm] - 1) if nm in GT else None,
                     "support": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sl.items()}}
    return {"items": items, "carve": r["support"].get("carve"), "mev": r["support"].get("mask_evidence")}


if __name__ == "__main__":
    scan, out = sys.argv[1], Path(sys.argv[2])
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    if "--perturb" in sys.argv:
        PERTURB.update(json.loads(sys.argv[sys.argv.index("--perturb") + 1]))
    tags = [f"{p}_{v}" for p in ("raw", "ref") for v in VARIANTS]
    res = json.loads(out.read_text()) if out.exists() else {}
    for tag in tags:
        if (only and tag not in only) or (tag in res and res[tag].get("items")):
            continue
        t = time.time()
        try:
            res[tag] = run(scan, tag)
        except Exception as e:                                           # noqa: BLE001
            import traceback; traceback.print_exc()
            res[tag] = {"error": repr(e)}
        res[tag]["sec"] = round(time.time() - t, 1)
        out.write_text(json.dumps(res, indent=1, default=float))
        print(tag, {k: (round(v["vol"], 1), v["support"].get("dz_mm")) for k, v in res[tag].get("items", {}).items()}, res[tag]["sec"], flush=True)
