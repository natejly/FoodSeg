"""Volume ladder with perfect labels (item names + per-name counts known): the real foodscan.run_meal on MetaFood3D plated scans, one oracle swap per rung.

    python -m eval.volseg_run --list LIST --out ROOT --rungs B,N,P,NP --masks gt|sam|seg [--dump DUMP] [--seg-dir DIR] [--tag T] [--kw JSON]
        [--ckpt stack_sam_v2.pkl] [--shard i --nshards n]

LIST lines `<set>\t<scan dir>`.  Output ROOT/<tag or masks>/<rung>/<set>/<scene>.json (full run_meal result + gt_match; items carry volume_ml = the
learned-corrected volume where `learned_applied`, `volume_pipeline_ml` = the uncorrected one) and `<scene>.lift.npz` for the sam arm.

masks:
  gt   GT instance masks (item id = GT id), merge none.
  sam  SAM 3 replay of DUMP/<set>/<scene>.npz, arm C1 of eval.seg_upgrade.arms ("single food item" dump, merge none, covote, columns) = eval.samlift_run.
  seg  as sam, then the per-point labels of a segmentation method (`<scene>.seg.npz`: xyz, label; `<scene>.seg.json`: instances names) REPLACE the lift labels
       through run_meal's own `seg3d_ckpt` hook (seg3d.eval.refine(lift_path, pts) -> labels per fused point; replaced at runtime, foodscan is not edited).
  joint  as sam (or gt with --joint-base gt), but touching items (min point distance < --joint-mm) are relabelled to one body per contact component before the carve;
       the JSON records `joint_groups` {group id: [member ids]} (the scorer divides the group volume between members).
Rungs (letters): N noise-free depth (gt/depth_clean, carve forced), P GT camera poses (pose refinement off). B = shipped defaults, poses arkit, volume auto.
Learned correction: run_meal(learned_correction=CKPT) (stack_sam_v2, trained on older non-MetaFood3D renders).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
import types
from pathlib import Path

import numpy as np
from PIL import Image

SEG_KW = {"seg_mode": "image", "linker": "covote", "merge": "none", "partition": "columns"}   # arm C1


def rung_spec(name: str) -> dict:
    assert name == "B" or set(name) <= {"N", "P"}, name
    kw: dict = {}
    if "P" in name:
        kw["pose_refine"] = False
    if "N" in name:
        kw["volume"] = "carve"
    return kw


def setup(sd: Path, cl: Path, rung: str) -> None:
    from eval.sam3d_synth_drift import gt_poses, load_rows, write_frames
    shutil.rmtree(cl, ignore_errors=True)
    (cl / "masks").mkdir(parents=True)
    N = "N" in rung
    for sub in ("rgb", "gt") + (() if N else ("depth", "conf", "smooth_depth")):
        (cl / sub).symlink_to(sd / sub)
    if N:
        for sub in ("depth", "conf", "smooth_depth"):
            (cl / sub).mkdir()
        for p in sorted((sd / "gt/depth_clean").glob("*.f32")):
            for sub in ("depth", "smooth_depth"):
                (cl / sub / p.name).symlink_to(p)
            ((np.fromfile(p, dtype="<f4") > 0).astype(np.uint8) * 2).tofile(cl / "conf" / (p.stem + ".u8"))
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    if "P" in rung:
        rows = load_rows(cl)
        write_frames(cl, rows, gt_poses(sd, rows))


# ---------------------------------------------------------------- the label hook (seg3d.eval.refine replacement)
HOOK: dict = {}


def _refine(lift_path, pts, **_):
    return HOOK["fn"](str(lift_path), np.asarray(pts))


def install_hook(fn) -> None:
    """run_meal does `from pipeline.seg3d.eval import refine` then falls back to `from seg3d.eval import refine`; provide both (fake modules, no file is touched)."""
    HOOK["fn"] = fn
    import importlib
    importlib.import_module("pipeline")          # the real namespace package must stay importable (eval.sam3d_synth_drift uses pipeline.synth)
    sys.modules.setdefault("pipeline.seg3d", types.ModuleType("pipeline.seg3d"))
    m = types.ModuleType("pipeline.seg3d.eval")
    m.refine = _refine
    sys.modules["pipeline.seg3d.eval"] = m
    sys.modules["pipeline.seg3d"].eval = m


def seg_labels_fn(seg_dir: Path, scene: str, info: dict):
    """Per-fused-point labels from <scene>.seg.npz (same cloud: exact index when xyz agree, else nearest neighbour <= 3 mm)."""
    z = np.load(seg_dir / f"{scene}.seg.npz")
    sj = json.loads((seg_dir / f"{scene}.seg.json").read_text())
    info["label_names"] = {k: v.get("name") for k, v in sj["instances"].items()}

    def fn(lift_path, pts):
        xyz, lab = z["xyz"].astype(np.float64), z["label"].astype(np.int32)
        if len(xyz) == len(pts) and np.abs(xyz - pts).max() < 1e-4:
            info["map"] = "exact"
            return lab
        from scipy.spatial import cKDTree
        d, j = cKDTree(xyz).query(pts)
        out = np.where(d < 0.003, lab[j], 0).astype(np.int32)
        info["map"] = f"nn; {int((d >= 0.003).sum())} of {len(pts)} points unmatched"
        return out
    return fn


def joint_labels_fn(mm: float, info: dict):
    """Touching items (observed geometry only: min distance between two labelled point sets < mm) -> one label per contact component."""
    def fn(lift_path, pts):
        from scipy.spatial import cKDTree
        lab = np.load(lift_path)["lift_label"].astype(np.int32)
        lab = np.where(lab < 252, lab, 0)
        ids = [int(i) for i in np.unique(lab) if i > 0]
        par = {i: i for i in ids}

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        trees = {i: cKDTree(pts[lab == i]) for i in ids}
        for a in ids:
            for b in ids:
                if a < b and find(a) != find(b) and trees[a].query(pts[lab == b][::2], distance_upper_bound=mm / 1e3)[0].min() < mm / 1e3:
                    par[find(b)] = find(a)
        out = lab.copy()
        groups: dict[int, list[int]] = {}
        for i in ids:
            groups.setdefault(find(i), []).append(i)
            out[lab == i] = find(i)
        info["joint_groups"] = {str(k): v for k, v in groups.items()}
        return out
    return fn


def run_one(sd: Path, sset: str, rung: str, masks: str, dump: Path | None, root: Path, tag: str, kw_extra: dict, ckpt: str | None,
            seg_dir: Path | None, joint_base: str, joint_mm: float) -> dict:
    from foodscan.run_meal import run
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl = root / "work" / tag / rung / f"{sset}_{sd.name}"
    setup(sd, cl, rung)
    t = time.time()
    info: dict = {}
    kw = {**rung_spec(rung), **kw_extra}
    if kw.pop("pose_refine_noise_adapt", False):      # run_meal REPLACES its built-in pose-refine kwargs by a given dict: merge (as eval.runmeal_learned_run --pose-refine-kw)
        from foodscan.run_meal import POSE_REFINE_DEFAULT_KW
        kw["pose_refine_kw"] = {**POSE_REFINE_DEFAULT_KW, "noise_adapt": True}
    base = joint_base if masks == "joint" else masks
    if masks == "seg":
        install_hook(seg_labels_fn(seg_dir, sd.name, info))
        kw["seg3d_ckpt"] = Path("volseg-hook")
    elif masks == "joint":
        install_hook(joint_labels_fn(joint_mm, info))
        kw["seg3d_ckpt"] = Path("volseg-hook")
    if ckpt:
        kw["learned_correction"] = ckpt
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    if base in ("sam", "seg"):
        r = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", segment=True, sam_replay=dump / sset / f"{sd.name}.npz",
                **{"volume": "auto", **SEG_KW, **kw})
    else:
        r = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", merge="none", **{"volume": "auto", **kw})
    r["pipeline_version"] = pipeline_fingerprint()
    r.update(scene=sd.name, set=sset, rung=rung, masks=masks, tag=tag, kw=kw_extra, seconds=round(time.time() - t, 1), **info)
    lp = cl / "lift.npz"
    if lp.exists():
        r["extras"] = {str(k): v for k, v in contact_extras(r, lp).items()}
        r["gt_match"] = match_scene(r, lp, sd, identity=(base == "gt"))
        r["gt_match"]["items"] = {str(k): v for k, v in r["gt_match"]["items"].items()}
        if base in ("sam", "seg") and masks != "joint":
            z = np.load(lp)
            out = root / tag / rung / sset / f"{sd.name}.lift.npz"
            np.savez_compressed(out, lift_label=z["lift_label"], xyz=z["xyz"], instances=np.array((cl / "masks_sam/instances.json").read_text()),
                                concepts=np.array((cl / "masks_sam/concepts.json").read_text()))
    else:
        r["extras"], r["gt_match"] = {}, None
    shutil.rmtree(cl, ignore_errors=True)
    return r


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", required=True)
    ap.add_argument("--masks", default="gt", choices=["gt", "sam", "seg", "joint"])
    ap.add_argument("--dump", type=Path)
    ap.add_argument("--seg-dir", type=Path, help="dir with <scene>.seg.npz/.seg.json (masks=seg)")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--joint-base", default="sam", choices=["gt", "sam"])
    ap.add_argument("--joint-mm", type=float, default=3.0)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    tag = a.tag or a.masks
    kw = json.loads(a.kw)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        for rung in a.rungs.split(","):
            f = a.out / tag / rung / sset / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = run_one(sd, sset, rung, a.masks, a.dump, a.out, tag, kw, a.ckpt, a.seg_dir, a.joint_base, a.joint_mm)
            except Exception as e:                                                         # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "rung": rung, "masks": a.masks, "tag": tag, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(res, default=float))
            os.replace(tmp, f)
            print(sset, sd.name, tag, rung, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)


if __name__ == "__main__":
    main()
