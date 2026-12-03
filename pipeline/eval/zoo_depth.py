"""Model-zoo family A: alternative depth maps for the phone-orbit scans, written as scan-shaped depth directories + a direct error table against gt/depth_clean.

    python -m eval.zoo_depth --list LIST --out ROOT --methods raw,guided,promptda_l,moge2,... [--limit-frames N]

LIST lines `<set>\t<scan dir>`.  Output per method / scene:
    ROOT/<method>/<set>/<scene>/depth/NNNNNN.f32  (256x192 float32 metres, the LiDAR grid; smooth_depth is the same data)
    ROOT/<method>/<set>/<scene>/metrics.json       per-frame direct errors vs gt/depth_clean (mm)
Scans are never modified.  The downstream pipeline reads them through eval.zoo_run (conf/ is the original LiDAR confidence).

Every method returns depth on the 256x192 grid, because gt/depth_clean exists only there and the unchanged pipeline (Scan(depth="depth")) reads that grid.  A model that
outputs RGB-resolution depth is area-averaged down (valid pixels only).  Choices (all fixed before looking at any number):
  guided   guided filter (He et al.), guide = RGB gray area-downsampled to 256x192, radius 2, eps 1e-4 (gray in 0..1), normalised by the valid-LiDAR mask.
  median3  3x3 median of the valid LiDAR pixels.
  promptda_l  Prompt Depth Anything ViT-L, prompt = the raw LiDAR (invalid = 0), RGB 1008x756 (multiple of 14), output area-averaged to 256x192.
  moge2 / moge1 / da2m_*   monocular; `_raw` = the model's own metric depth (moge1 has no metric scale, so it has only the aligned form), `_al` = per-frame robust affine
       fit to the valid LiDAR (2 trimmed least-squares passes, trim 20 %), `_fz` = affine fit + a smooth LiDAR residual (gaussian sigma 8 px, valid-weighted): the
       mono model supplies the fine structure, the LiDAR the low frequencies.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

W, H = 256, 192
CONF_HIGH = 2


# ---------------------------------------------------------------- helpers
def valid_mean_down(d: np.ndarray, w: int = W, h: int = H) -> np.ndarray:
    """Area-average of the valid (>0) pixels of an HR depth map onto the w x h grid (0 where no valid pixel)."""
    v = (d > 0).astype(np.float32)
    num = cv2.resize(d * v, (w, h), interpolation=cv2.INTER_AREA)
    den = cv2.resize(v, (w, h), interpolation=cv2.INTER_AREA)
    return np.where(den > 0.5, num / np.maximum(den, 1e-6), 0).astype(np.float32)


def affine_fit(pred: np.ndarray, ref: np.ndarray, valid: np.ndarray, trim: float = 0.2) -> tuple[float, float]:
    """ref ~ a * pred + b by least squares on `valid`, re-fitted once on the (1 - trim) smallest residuals."""
    x, y = pred[valid].astype(np.float64), ref[valid].astype(np.float64)
    if len(x) < 50:
        return 1.0, 0.0
    keep = np.ones(len(x), bool)
    a, b = 1.0, 0.0
    for _ in range(2):
        A = np.stack([x[keep], np.ones(keep.sum())], 1)
        a, b = np.linalg.lstsq(A, y[keep], rcond=None)[0]
        r = np.abs(a * x + b - y)
        keep = r <= np.quantile(r, 1 - trim)
    return float(a), float(b)


def lowpass_valid(res: np.ndarray, valid: np.ndarray, sigma: float) -> np.ndarray:
    num = cv2.GaussianBlur(np.where(valid, res, 0).astype(np.float32), (0, 0), sigma)
    den = cv2.GaussianBlur(valid.astype(np.float32), (0, 0), sigma)
    return num / np.maximum(den, 1e-4)


def guided_filter(I: np.ndarray, p: np.ndarray, m: np.ndarray, r: int, eps: float) -> np.ndarray:
    """Guided filter of p (valid mask m) guided by gray I, mask-normalised box means."""
    box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1), normalize=False, borderType=cv2.BORDER_REFLECT)   # noqa: E731
    mf = m.astype(np.float32)
    n = np.maximum(box(mf), 1e-6)
    mI, mp = box(I * mf) / n, box(p * mf) / n
    cov = box(I * p * mf) / n - mI * mp
    var = box(I * I * mf) / n - mI * mI
    a = cov / (var + eps)
    b = mp - a * mI
    out = box(a) / box(np.ones_like(mf)) * I + box(b) / box(np.ones_like(mf))
    return np.where(m, out, p).astype(np.float32)


def apply_fusion(mono: np.ndarray, lidar: np.ndarray, valid: np.ndarray, how: str) -> np.ndarray:
    if how == "raw":
        return mono
    a, b = affine_fit(mono, lidar, valid)
    al = a * mono + b
    if how == "al":
        return al.astype(np.float32)
    res = lidar - al
    return (al + lowpass_valid(res, valid, 8.0)).astype(np.float32)


# ---------------------------------------------------------------- models
class Raw:
    name = "raw"

    def __call__(self, rgb, lid, valid, K, **_):
        return lid


class Guided:
    name = "guided"

    def __call__(self, rgb, lid, valid, K, **_):
        g = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        return guided_filter(g, lid, valid, 2, 1e-4)


class Median3:
    name = "median3"

    def __call__(self, rgb, lid, valid, K, **_):
        nb = np.where(valid, lid, np.nan)
        pad = np.pad(nb, 1, mode="edge")
        st = np.stack([pad[i:i + H, j:j + W] for i in range(3) for j in range(3)])
        med = np.nanmedian(st, axis=0)
        return np.where(valid & np.isfinite(med), med, lid).astype(np.float32)


class PromptDA:
    def __init__(self, ckpt: str, name: str, size: tuple[int, int] = (1008, 756), fill: bool = False):
        import torch
        from promptda.promptda import PromptDA as M
        self.torch, self.name, self.size, self.fill = torch, name, size, fill
        self.m = M.from_pretrained(ckpt).cuda().eval()

    def __call__(self, rgb, lid, valid, K, **_):
        t = self.torch
        img = cv2.resize(rgb, self.size, interpolation=cv2.INTER_AREA)
        x = t.from_numpy(img).permute(2, 0, 1)[None].float().cuda() / 255.0
        if self.fill and valid.any():     # PromptDA min-max normalises the prompt: zeros (invalid pixels) would set min = 0 -> fill them with the nearest valid value
            from scipy.ndimage import distance_transform_edt
            idx = distance_transform_edt(~valid, return_distances=False, return_indices=True)
            pd = lid[idx[0], idx[1]]
        else:
            pd = np.where(valid, lid, 0)
        p = t.from_numpy(pd.astype(np.float32))[None, None].cuda()
        with t.no_grad():
            d = self.m.predict(x, p)
        return valid_mean_down(d[0, 0].float().cpu().numpy())


class MoGe:
    def __init__(self, ckpt: str, ver: int, name: str, how: str):
        import torch
        self.torch, self.name, self.how, self.ver = torch, name, how, ver
        if ver == 2:
            from moge.model.v2 import MoGeModel
        else:
            from moge.model.v1 import MoGeModel
        self.m = MoGeModel.from_pretrained(ckpt).cuda().eval()

    def __call__(self, rgb, lid, valid, K, **_):
        t = self.torch
        img = cv2.resize(rgb, (960, 720), interpolation=cv2.INTER_AREA)
        x = t.from_numpy(img).permute(2, 0, 1).float().cuda() / 255.0
        fov_x = float(np.degrees(2 * np.arctan(rgb.shape[1] / (2 * K[0, 0]))))
        with t.no_grad():
            o = self.m.infer(x, fov_x=fov_x)
        d = o["depth"].float().cpu().numpy()
        d = np.where(np.isfinite(d) & (o["mask"].cpu().numpy() if "mask" in o else True), d, 0)
        return apply_fusion(valid_mean_down(d), lid, valid, self.how)


class DA2Metric:
    def __init__(self, ckpt: str, name: str, how: str):
        import torch
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation
        self.torch, self.name, self.how = torch, name, how
        self.proc = AutoImageProcessor.from_pretrained(ckpt)
        self.m = AutoModelForDepthEstimation.from_pretrained(ckpt).cuda().eval()

    def __call__(self, rgb, lid, valid, K, **_):
        t = self.torch
        inp = self.proc(images=Image.fromarray(rgb), return_tensors="pt").to("cuda")
        with t.no_grad():
            o = self.m(**inp).predicted_depth
        d = t.nn.functional.interpolate(o[:, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0].float().cpu().numpy()
        return apply_fusion(d, lid, valid, self.how)


def build(name: str):
    if name == "raw":
        return Raw()
    if name == "guided":
        return Guided()
    if name == "median3":
        return Median3()
    if name == "promptda_l":
        return PromptDA("depth-anything/prompt-depth-anything-vitl", name)
    if name == "promptda_lf":        # same as promptda_l with the invalid prompt pixels filled by the nearest valid value (found after promptda_l scored 16 mm: min-max normalisation bug-class)
        return PromptDA("depth-anything/prompt-depth-anything-vitl", name, fill=True)
    if name == "promptda_lf_hr":
        return PromptDA("depth-anything/prompt-depth-anything-vitl", name, (1904, 1428), fill=True)
    if name == "promptda_l_hr":      # 1904x1428 input (multiples of 14, ~RGB resolution; the default 1008x756 is the first choice)
        return PromptDA("depth-anything/prompt-depth-anything-vitl", name, (1904, 1428))
    if name == "promptda_s":
        return PromptDA("depth-anything/prompt-depth-anything-vits", name)
    base, how = name.rsplit("_", 1)
    if base == "moge2":
        return MoGe("Ruicheng/moge-2-vitl", 2, name, how)
    if base == "moge1":
        return MoGe("Ruicheng/moge-vitl", 1, name, how)
    if base == "da2m_s":
        return DA2Metric("depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf", name, how)
    if base == "da2m_l":
        return DA2Metric("depth-anything/Depth-Anything-V2-Metric-Indoor-Large-hf", name, how)
    raise SystemExit(f"unknown method {name}")


# ---------------------------------------------------------------- direct metric
def frame_metrics(est: np.ndarray, clean: np.ndarray, conf: np.ndarray, item: np.ndarray | None) -> dict:
    v = (clean > 0) & (conf >= CONF_HIGH) & (est > 0)
    out = {"n_valid": int(v.sum()), "n_gt": int(((clean > 0) & (conf >= CONF_HIGH)).sum())}

    def stats(m):
        if m.sum() == 0:
            return None
        e = (est[m] - clean[m]) * 1e3
        return {"n": int(m.sum()), "mae": float(np.abs(e).mean()), "med": float(np.median(np.abs(e))), "rmse": float(np.sqrt((e ** 2).mean())), "bias": float(e.mean())}
    out["all"] = stats(v)
    if item is not None:
        out["item"] = stats(v & item)
        # depth-edge pixels of the clean map (3x3 max-min above 5 mm): where upsampling / blending errors concentrate
        k = np.ones((3, 3), np.uint8)
        c = clean.astype(np.float32)
        edge = (cv2.dilate(c, k) - cv2.erode(np.where(c > 0, c, 9.0).astype(np.float32), k)) > 0.005
        out["edge"] = stats(v & edge)
    return out


def item_mask(sd: Path, idx: int) -> np.ndarray | None:
    p = sd / "gt/masks" / f"{idx:06d}.png"
    if not p.exists():
        return None
    m = np.asarray(Image.open(p))
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST)
    return (m > 0) & (m < 252)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", required=True)
    ap.add_argument("--limit-frames", type=int, default=None)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    names = a.methods.split(",")
    import torch
    for name in names:
        try:
            t0 = time.time()
            meth = build(name)
            print(name, "loaded", round(time.time() - t0, 1), "s", flush=True)
        except Exception as e:                                                              # noqa: BLE001
            import traceback
            print(f"METHOD {name} COULD NOT RUN: {e!r}", flush=True)
            traceback.print_exc()
            (a.out / name).mkdir(parents=True, exist_ok=True)
            (a.out / name / "ERROR.txt").write_text(repr(e))
            continue
        for sset, d in lines:
            sd = Path(d)
            od = a.out / name / sset / sd.name
            if (od / "metrics.json").exists():
                continue
            (od / "depth").mkdir(parents=True, exist_ok=True)
            frames = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()][:a.limit_frames]
            rows, t1 = [], time.time()
            for r in frames:
                i = r["index"]
                lid = np.fromfile(sd / "depth" / f"{i:06d}.f32", dtype="<f4").reshape(H, W)
                conf = np.fromfile(sd / "conf" / f"{i:06d}.u8", dtype=np.uint8).reshape(H, W)
                clean = np.fromfile(sd / "gt/depth_clean" / f"{i:06d}.f32", dtype="<f4").reshape(H, W)
                valid = (lid > 0) & (conf >= CONF_HIGH)
                rgb = np.asarray(Image.open(sd / "rgb" / f"{i:06d}.jpg").convert("RGB"))
                K = np.array(r["intrinsics"], float)
                est = np.asarray(meth(rgb, lid, valid, K), np.float32)
                est.astype("<f4").tofile(od / "depth" / f"{i:06d}.f32")
                m = frame_metrics(est, clean, conf, item_mask(sd, i))
                m["index"] = i
                rows.append(m)
            res = {"method": name, "scene": sd.name, "seconds": round(time.time() - t1, 2), "n_frames": len(rows), "frames": rows,
                   "gpu_mem_gb": round(torch.cuda.max_memory_allocated() / 2 ** 30, 2) if torch.cuda.is_available() else 0}
            (od / "metrics.json").write_text(json.dumps(res))
            print(name, sset, sd.name, f"{res['seconds']}s", flush=True)
        del meth
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
