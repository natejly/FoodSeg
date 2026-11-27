"""Dump per-item plane-path geometry (points, height above support, plane, envelope volume) for the underside study.

    python -m eval.underside_dump mf3d  SCANS OUT_DIR SPLIT_JSON [--shard K --nshards N]    (MF3D orbit+top1, oracle name + GT masks, --volume plane)
    python -m eval.underside_dump synth ROOT_G SYNTH_ROOT LEAKAGE_JSON OUT_DIR              (nvpilot_v3 G scans: envelope on the GT dish support)
    python -m eval.underside_dump real  SCAN_DIR MASKS_DIR OUT_DIR                          (a real scan, forced --volume plane)
Each item -> OUT_DIR/<tag>.npz (pts, h, plane_n, plane_d, env_ml, [stack_frac]).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def save(path: Path, ip, ref, env_ml, **extra):
    plane = getattr(ref, "plane", ref)
    h = ref.relative_height(ip) if hasattr(ref, "relative_height") else ref.height(ip)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, pts=np.asarray(ip, np.float32), h=np.asarray(h, np.float32), plane_n=plane.normal, plane_d=plane.d,
                        env_ml=float(env_ml), **extra)


def capture_run(scan: Path, out_dir: Path, tag: str, **kw):
    """run_meal with item_volume_result wrapped to dump each item's points."""
    from foodscan import run_meal as RM
    orig, n = RM.item_volume_result, [0]

    def wrap(vol, ipts, ref, name, kind=None, carved_ml=None):
        save(out_dir / f"{tag}__{n[0]}.npz", ipts, ref, vol)
        n[0] += 1
        return orig(vol, ipts, ref, name, kind, carved_ml)
    RM.item_volume_result = wrap
    try:
        return RM.run(scan, nutrition=False, volume="plane", **kw)
    finally:
        RM.item_volume_result = orig


def do_mf3d(a):
    from eval.mf3d_e2e_run import make_view, oracle_name
    split = json.loads(Path(a.split).read_text())
    todo = [(v, k) for k in sorted(split) for v in ("orbit", "top1")]
    for i, (v, k) in enumerate(todo):
        if i % a.nshards != a.shard or (Path(a.out) / "items" / f"{v}__{k}__0.npz").exists():
            continue
        src = Path(a.scans) / v / k
        gt = json.loads((src / "gt.json").read_text())
        view = make_view(src, Path(a.out) / "views" / v / k)
        try:
            capture_run(view, Path(a.out) / "items", f"{v}__{k}", masks_dir=view / "gt/masks", names=[oracle_name(gt)], poses="arkit")
        except Exception as e:                      # noqa: BLE001
            print("ERR", v, k, repr(e), flush=True)
        print("ok", v, k, flush=True)


def do_synth(a):
    from eval.sam3d_synth_prep import gt_support
    from foodscan.volume import Plane
    leak = json.loads(Path(a.leak).read_text())["items"]
    root, sdroot = Path(a.root), Path(a.synth)
    for scene, split in sorted({(r["scene"], r["split"]) for r in leak}):
        cl, sd = root / "scans" / scene, sdroot / split / "scans" / scene
        if not (cl / "result.json").exists():
            print("missing", scene)
            continue
        res = json.loads((cl / "result.json").read_text())
        lz = np.load(cl / "lift.npz")
        pl = Plane(np.array(res["plane_normal"]), res["plane_d"])
        sup = gt_support(sd, pl, (np.array(res["reg_R"]), np.array(res["reg_t"])))
        xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
        food = np.where(lab >= 252, 0, lab)
        for it in res["items"]:
            ip = sup.points_above(xyz[food == it["id"]], min_height=0.001)
            r = next((r for r in leak if r["scene"] == scene and r["id"] == it["id"]), None)
            save(Path(a.out) / f"{split}__{scene}__{it['id']}.npz", ip, sup, it["volume_envelope_ml"],
                 stack_frac=-1 if r is None else r["stack_frac_any"])
        print("ok", scene, flush=True)


def do_real(a):
    capture_run(Path(a.scan), Path(a.out), Path(a.scan).name, masks_dir=Path(a.masks), names=a.names.split(","), poses="arkit")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    m = sp.add_parser("mf3d")
    for x in ("scans", "out", "split"):
        m.add_argument(x)
    m.add_argument("--shard", type=int, default=0)
    m.add_argument("--nshards", type=int, default=1)
    s = sp.add_parser("synth")
    for x in ("root", "synth", "leak", "out"):
        s.add_argument(x)
    r = sp.add_parser("real")
    for x in ("scan", "masks", "out"):
        r.add_argument(x)
    r.add_argument("--names", default="fruit")
    a = ap.parse_args()
    {"mf3d": do_mf3d, "synth": do_synth, "real": do_real}[a.cmd](a)
