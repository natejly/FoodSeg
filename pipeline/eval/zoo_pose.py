"""Model-zoo family B: feed-forward multi-view geometry as pose refinement (VGGT), compared with the ARKit-drift poses and with the true poses.

    python -m eval.zoo_pose --list LIST --out ROOT --methods vggt [--sim3 arkit]

Per scene: run the model on the 24 RGB frames (RGB only, resized to 518x392), take its camera-to-world poses (OpenCV convention), fit ONE similarity transform to the ARKit camera
centres (Umeyama, trimmed 20 %) so the result lives in the scan's world frame and metric scale, and write ROOT/<method>/<set>/<scene>/poses_refined.json
({frame index: 4x4 camera-to-world, ARKit convention}; `Scan(dir, poses="refined")` format).  metrics.json: rotation / translation error of
  arkit   the exported drifting poses,
  model   the Sim3-aligned model poses,
against the true render poses (eval.sam3d_synth_drift.gt_poses, same world frame, no alignment) and `model_gtfit` = the model poses after a Sim3 fit to the TRUE centres
(intrinsic accuracy of the model, an oracle bound, not usable at run time).  Translation = RMS camera-centre error in mm, rotation = mean geodesic angle in degrees.
Choice fixed in advance: one global Sim3 only (no per-frame blending with ARKit).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from foodscan.loader import _ARKIT_TO_CV


def umeyama(src: np.ndarray, dst: np.ndarray, trim: float = 0.2):
    """dst ~ s R src + t, trimmed re-fit; returns s, R, t."""
    keep = np.ones(len(src), bool)
    for _ in range(2):
        a, b = src[keep], dst[keep]
        ma, mb = a.mean(0), b.mean(0)
        C = (b - mb).T @ (a - ma) / len(a)
        U, D, Vt = np.linalg.svd(C)
        S = np.eye(3)
        if np.linalg.det(U) * np.linalg.det(Vt) < 0:
            S[2, 2] = -1
        R = U @ S @ Vt
        s = np.trace(np.diag(D) @ S) / ((a - ma) ** 2).sum(1).mean()
        t = mb - s * R @ ma
        r = np.linalg.norm(s * (src @ R.T) + t - dst, axis=1)
        keep = r <= np.quantile(r, 1 - trim)
    return float(s), R, t


def apply_sim3(Tc2w: np.ndarray, s: float, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    out = np.tile(np.eye(4), (len(Tc2w), 1, 1))
    for i, T in enumerate(Tc2w):
        out[i, :3, :3] = R @ T[:3, :3]
        out[i, :3, 3] = s * R @ T[:3, 3] + t
    return out


def pose_err(A: np.ndarray, B: np.ndarray) -> dict:
    """A, B: n x 4 x 4 camera-to-world (any common convention)."""
    dt = np.linalg.norm(A[:, :3, 3] - B[:, :3, 3], axis=1) * 1e3
    cosv = np.clip((np.trace(np.einsum("nij,nkj->nik", A[:, :3, :3], B[:, :3, :3]), axis1=1, axis2=2) - 1) / 2, -1, 1)
    return {"t_rms_mm": float(np.sqrt((dt ** 2).mean())), "t_max_mm": float(dt.max()), "rot_deg": float(np.degrees(np.arccos(cosv)).mean())}


class VGGTModel:
    name = "vggt"

    def __init__(self):
        import torch
        from vggt.models.vggt import VGGT
        self.torch = torch
        self.m = VGGT.from_pretrained("facebook/VGGT-1B").cuda().eval()

    def __call__(self, rgbs: list[np.ndarray], **_) -> np.ndarray:
        """-> n x 4 x 4 camera-to-world, OpenCV convention, model's own (unit-ish) scale."""
        t = self.torch
        from vggt.utils.pose_enc import pose_encoding_to_extri_intri
        x = np.stack([np.asarray(Image.fromarray(r).resize((518, 392), Image.BICUBIC)) for r in rgbs])
        x = t.from_numpy(x).permute(0, 3, 1, 2).float().cuda() / 255.0
        dt = t.bfloat16 if t.cuda.get_device_capability()[0] >= 8 else t.float16
        with t.no_grad(), t.autocast("cuda", dtype=dt):
            agg, ps = self.m.aggregator(x[None])
            pose_enc = self.m.camera_head(agg)[-1]
        ext, _ = pose_encoding_to_extri_intri(pose_enc.float(), (392, 518))
        w2c = np.tile(np.eye(4), (len(rgbs), 1, 1))
        w2c[:, :3, :] = ext[0].cpu().numpy()
        return np.linalg.inv(w2c)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", default="vggt")
    a = ap.parse_args(argv)
    import sys
    import types
    import torch
    try:
        import pipeline.synth.lidar  # noqa: F401
    except ImportError:                       # another `pipeline` package shadows the namespace on this env: alias pipeline/synth (on sys.path as `synth`)
        import synth.lidar as _lidar
        pk = types.ModuleType("pipeline"); pk.__path__ = []
        sys.modules["pipeline"], sys.modules["pipeline.synth"], sys.modules["pipeline.synth.lidar"] = pk, types.ModuleType("pipeline.synth"), _lidar
    from eval.sam3d_synth_drift import gt_poses
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    for name in a.methods.split(","):
        try:
            meth = {"vggt": VGGTModel}[name]()
        except Exception as e:                                                            # noqa: BLE001
            import traceback
            traceback.print_exc()
            (a.out / name).mkdir(parents=True, exist_ok=True)
            (a.out / name / "ERROR.txt").write_text(repr(e))
            continue
        for sset, d in lines:
            sd = Path(d)
            od = a.out / name / sset / sd.name
            if (od / "metrics.json").exists():
                continue
            od.mkdir(parents=True, exist_ok=True)
            rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
            ark = np.array([r["transform"] for r in rows], float)                         # ARKit camera-to-world
            gt = np.array(gt_poses(sd, rows), float)
            cv = lambda T: T @ _ARKIT_TO_CV                                               # noqa: E731
            ark_cv, gt_cv = cv(ark), cv(gt)
            rgbs = [np.asarray(Image.open(sd / "rgb" / f"{r['index']:06d}.jpg").convert("RGB")) for r in rows]
            t0 = time.time()
            c2w = meth(rgbs)
            sec = time.time() - t0
            s, R, t = umeyama(c2w[:, :3, 3], ark_cv[:, :3, 3])
            al = apply_sim3(c2w, s, R, t)
            sg, Rg, tg = umeyama(c2w[:, :3, 3], gt_cv[:, :3, 3])
            alg = apply_sim3(c2w, sg, Rg, tg)
            res = {"method": name, "scene": sd.name, "seconds": round(sec, 2), "scale_to_arkit": s, "scale_to_gt": sg,
                   "arkit": pose_err(ark_cv, gt_cv), "model": pose_err(al, gt_cv), "model_gtfit": pose_err(alg, gt_cv),
                   "model_vs_arkit": pose_err(al, ark_cv), "gpu_mem_gb": round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)}
            (od / "metrics.json").write_text(json.dumps(res))
            out = {str(r["index"]): (T @ np.linalg.inv(_ARKIT_TO_CV)).tolist() for r, T in zip(rows, al)}
            (od / "poses_refined.json").write_text(json.dumps(out))
            print(name, sset, sd.name, f"{sec:.1f}s", {k: res[k] for k in ("arkit", "model", "model_gtfit")}, flush=True)


if __name__ == "__main__":
    main()
