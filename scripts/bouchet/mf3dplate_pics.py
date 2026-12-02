"""MF3D plated pilot step 6 (cluster side): pick 2 RGB frames per scene (oblique ~40 deg, most top-down), and for a few
scenes a depth visualisation and the ground-truth mask overlay; write labels.json for the local contact sheets.

    python mf3dplate_pics.py --root S/mf3dplate/pilot --out S/mf3dplate/pilot/pics [--extra-scenes s900000 s900003 s900007]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def elevations(spec: dict) -> np.ndarray:
    P = np.array([np.array(c)[:3, 3] for c in spec["camera"]["c2w"]])
    return np.degrees(np.arcsin(P[:, 2] / np.linalg.norm(P, axis=1)))


def depth_vis(path: Path, size: tuple[int, int]) -> Image.Image:
    d = np.fromfile(path, "<f4").reshape(192, 256)
    ok = d > 0
    lo, hi = np.percentile(d[ok], [2, 98]) if ok.any() else (0, 1)
    t = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
    # simple turbo-like ramp (no matplotlib on the node): blue near, red far
    r = np.clip(1.5 - np.abs(4 * t - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * t - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * t - 1), 0, 1)
    img = (np.stack([r, g, b], -1) * 255).astype(np.uint8)
    img[~ok] = 0
    return Image.fromarray(img).resize(size, Image.NEAREST)


PAL = np.array([[230, 25, 75], [60, 180, 75], [255, 225, 25], [0, 130, 200], [245, 130, 48], [145, 30, 180]], np.uint8)


def mask_overlay(rgb: Image.Image, mask_path: Path) -> Image.Image:
    m = np.asarray(Image.open(mask_path))
    base = np.asarray(rgb).astype(float)
    out = base.copy()
    for k in np.unique(m):
        if k == 0:
            continue
        sel = m == k
        out[sel] = 0.45 * base[sel] + 0.55 * PAL[(int(k) - 1) % len(PAL)]
    return Image.fromarray(out.astype(np.uint8))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--extra-scenes", nargs="*", default=[])
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    labels = []
    for sd in sorted((root / "scans").iterdir()):
        if not (sd / "gt.json").exists():
            continue
        sid = sd.name
        spec = json.loads((root / "specs" / sid / "spec.json").read_text())
        gt = json.loads((sd / "gt.json").read_text())
        el = elevations(spec)
        orbit = [i for i in range(len(el)) if i < len(el) - 2] or list(range(len(el)))
        f_obl = min(orbit, key=lambda i: (abs(el[i] - 38), i))
        f_top = int(np.argmax(el))
        for f in (f_obl, f_top):
            Image.open(sd / "rgb" / f"{f:06d}.jpg").convert("RGB").save(out / f"{sid}_{f:06d}.jpg", quality=92)
        if sid in a.extra_scenes:
            f = f_obl
            rgb = Image.open(sd / "rgb" / f"{f:06d}.jpg").convert("RGB")
            depth_vis(sd / "depth" / f"{f:06d}.f32", rgb.size).save(out / f"{sid}_{f:06d}_depth.jpg", quality=92)
            mask_overlay(rgb, sd / "gt" / "masks" / f"{f:06d}.png").save(out / f"{sid}_{f:06d}_mask.jpg", quality=92)
        labels.append({"scene": sid, "kind": gt["container"]["kind"], "frames": {"oblique": f_obl, "top": f_top},
                       "elev_deg": {"oblique": float(el[f_obl]), "top": float(el[f_top])},
                       "items": [{"id": it["id"], "name": it["name"], "ml": it["volume_ml"], "g": it.get("mass_g")} for it in gt["items"]]})
    (out / "labels.json").write_text(json.dumps(labels, indent=1))
    print(f"{len(labels)} scenes -> {out}")


if __name__ == "__main__":
    main()
