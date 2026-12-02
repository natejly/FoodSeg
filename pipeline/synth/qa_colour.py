"""Colour fidelity of scanned items: the item's rendered colour versus its texture.

    python -m synth.qa_colour SCENE_DIR... --assets INDEX.jsonl --out report.json [--top-frames N]

Per item with a scanned OBJ texture: mean Lab of the item inside its visible mask in the rendered frames (the
`rgb/*.jpg` + `gt/masks/*.png` the scene dir carries) against the mean Lab of its texture over the texels the mesh UVs
reference (every UV triangle is rasterised; atlas gutters and the unused part of the atlas do not count).

Lighting changes L* (and scales chroma with it), so the verdict does not use dE: it compares the *direction* of the mean
(a*, b*) vector, i.e. the chroma-weighted hue angle, plus the chroma-normalised vector (a*, b*) / L*.  A hue shift of
~60+ degrees (brownie lavender, kiwi yellow, chocolate green) is what the warn-level QA check `H1_item_colour` flags;
shading-only changes move it by a few degrees.  Importable without Blender / torch (numpy, PIL, scipy only).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

try:
    from . import qa_image
    from .qa_common import SceneData, res
except ImportError:     # pragma: no cover  (run as a script / other package root)
    from synth import qa_image                     # noqa: F811
    from synth.qa_common import SceneData, res     # noqa: F811

COLOUR_THRESH: dict = {
    "colour_hue_shift_deg": 30.0,       # warn above: chroma-weighted hue angle render vs texture (shading alone: < ~15 deg,
                                        # a warm light adds ~10; corrupted items are 60+)
    "colour_min_chroma_tex": 8.0,       # items whose texture chroma (|mean a*b*|) is below this have no stable hue: skipped
    "colour_min_chroma_render": 3.0,    # render chroma below this (grey render of a coloured texture) counts as a 90 deg shift
    "colour_top_frames": 4,             # frames with the most visible pixels of the item that are pooled
    "colour_min_px": 400,               # pooled item pixels (1/4-scale image) needed to judge an item
    "colour_erode_px": 2,
    "colour_l_range": (10.0, 95.0),     # percentile band of L* kept (drops specular highlights and deep shadow)
}

_WP = np.array([0.95047, 1.0, 1.08883])
_M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """uint8 or float [0,1] sRGB (..., 3) -> CIELAB D65 (..., 3) float64 (no skimage needed)."""
    a = rgb.astype(np.float64) / 255.0 if rgb.dtype == np.uint8 else rgb.astype(np.float64)
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    t = (lin @ _M.T) / _WP
    f = np.where(t > 216 / 24389, np.cbrt(t), (24389 / 27 * t + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    """CIELAB D65 (..., 3) -> float [0,1] sRGB (clipped)."""
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    t = np.where(f ** 3 > 216 / 24389, f ** 3, (116 * f - 16) / (24389 / 27))
    lin = np.clip((t * _WP) @ np.linalg.inv(_M).T, 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


# ------------------------------------------------------------------------------------------------ texture side
def _mtl_texture(obj_path: str) -> str | None:
    d = os.path.dirname(obj_path)
    try:
        mtls = sorted(f for f in os.listdir(d) if f.endswith(".mtl"))
    except OSError:
        return None
    for mt in mtls:
        for line in open(os.path.join(d, mt), errors="ignore"):
            m = re.match(r"\s*map_Kd\s+(.*)", line)
            if m:
                return os.path.join(d, m.group(1).strip().split()[-1])
    return None


def read_obj_uv_faces(path: str) -> np.ndarray | None:
    """UV triangles of an OBJ: (F, 3, 2) float32 (polygons fan-triangulated); None if it has no vt / faces."""
    vt, tris = [], []
    with open(path, errors="ignore") as f:
        for line in f:
            if line.startswith("vt "):
                p = line.split()
                vt.append((float(p[1]), float(p[2])))
            elif line.startswith("f "):
                idx = []
                for tok in line.split()[1:]:
                    q = tok.split("/")
                    if len(q) > 1 and q[1]:
                        k = int(q[1])
                        idx.append(k - 1 if k > 0 else len(vt) + k)
                for j in range(1, len(idx) - 1):
                    tris.append((idx[0], idx[j], idx[j + 1]))
    if not vt or not tris:
        return None
    vt = np.asarray(vt, np.float32)
    t = np.asarray(tris)
    if t.max() >= len(vt) or t.min() < 0:
        return None
    return vt[t]


def used_texel_mask(uv_tris: np.ndarray, size: int = 512, max_faces: int = 200000) -> np.ndarray:
    """(size, size) bool: texels covered by UV triangles (v up in OBJ, so image row = (1 - v) * size)."""
    if len(uv_tris) > max_faces:
        uv_tris = uv_tris[np.random.default_rng(0).choice(len(uv_tris), max_faces, replace=False)]
    im = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(im)
    uv_tris = np.clip(uv_tris, 0.0, 1.0)
    px = np.stack([uv_tris[..., 0] * size, (1.0 - uv_tris[..., 1]) * size], -1)
    for t in px:
        dr.polygon([tuple(p) for p in t.tolist()], fill=1)
    return np.asarray(im, bool)


def texture_mean_lab(obj_path: str, texture: str | None = None, size: int = 512) -> dict | None:
    """Mean Lab of the texture over the used texels. None if there is no OBJ / texture / UV."""
    if not obj_path or not str(obj_path).lower().endswith(".obj") or not os.path.exists(obj_path):
        return None
    tex = texture or _mtl_texture(obj_path)
    if not tex or not os.path.exists(tex):
        return None
    uv = read_obj_uv_faces(obj_path)
    if uv is None:
        return None
    with Image.open(tex) as im:
        img = np.asarray(im.convert("RGB").resize((size, size), Image.BILINEAR))
    m = used_texel_mask(uv, size)
    if m.sum() < 16:
        return None
    lab = rgb_to_lab(img[m])
    return {"lab": lab.mean(0).tolist(), "n_texels": int(m.sum()), "uv_cov": float(m.mean())}


# ------------------------------------------------------------------------------------------------ render side
def render_mean_lab(scene: SceneData, item_id: int, thresh: dict | None = None) -> dict | None:
    """Mean Lab of the item's visible pixels pooled over its best frames (1/4-scale images, eroded mask, L* percentile
    band). None if the item is never visible enough."""
    from scipy import ndimage
    t = {**COLOUR_THRESH, **(thresh or {})}
    mi = qa_image.mask_info(scene)
    order = np.argsort(-mi["cnt"][:, item_id])[:int(t["colour_top_frames"])]
    pix = []
    for f in order:
        if mi["cnt"][f, item_id] == 0 or mi["m2"][f] is None:
            continue
        a = qa_image._rgb4(scene, int(f))
        if a is None:
            continue
        m = qa_image._mask_at(mi["m2"][f], a.shape[:2]) == item_id
        if t["colour_erode_px"]:
            m = ndimage.binary_erosion(m, iterations=int(t["colour_erode_px"]))
        if m.any():
            pix.append(a[m])
    if not pix:
        return None
    px = np.concatenate(pix)
    if len(px) < t["colour_min_px"]:
        return None
    lab = rgb_to_lab(px)
    lo, hi = np.percentile(lab[:, 0], t["colour_l_range"])
    lab = lab[(lab[:, 0] >= lo) & (lab[:, 0] <= hi)]
    return {"lab": lab.mean(0).tolist(), "n_px": int(len(px)), "frames": [int(f) for f in order]}


def compare(lab_render, lab_tex) -> dict:
    """Numbers for one item. hue_shift_deg in [0, 180]; dE76 raw; dE_chroma_norm: distance of (a*, b*) / L* (x50)."""
    r, t = np.asarray(lab_render, float), np.asarray(lab_tex, float)
    hr, ht = math.degrees(math.atan2(r[2], r[1])), math.degrees(math.atan2(t[2], t[1]))
    shift = abs((hr - ht + 180.0) % 360.0 - 180.0)
    cr, ct = float(np.hypot(r[1], r[2])), float(np.hypot(t[1], t[2]))
    nr, nt = r[1:] / max(r[0], 10.0), t[1:] / max(t[0], 10.0)
    return {"lab_render": r.round(2).tolist(), "lab_texture": t.round(2).tolist(),
            "hue_render_deg": round(hr, 1), "hue_texture_deg": round(ht, 1), "hue_shift_deg": round(shift, 1),
            "chroma_render": round(cr, 2), "chroma_texture": round(ct, 2), "dL": round(float(r[0] - t[0]), 2),
            "dE76": round(float(np.linalg.norm(r - t)), 2),
            "dE_chroma_norm": round(float(50.0 * np.linalg.norm(nr - nt)), 2)}


def item_colour(scene: SceneData, item: dict, assets: dict | None, thresh: dict | None = None) -> dict:
    """Per-item record: {"id","name","asset_id", "status": "ok"|reason, ...compare()}."""
    t = {**COLOUR_THRESH, **(thresh or {})}
    out = {"id": item.get("id"), "name": item.get("name"), "asset_id": item.get("asset_id")}
    rec = (assets or {}).get(item.get("asset_id"))
    if rec is None:
        return {**out, "status": "no_asset_record"}
    tx = texture_mean_lab(rec.get("path") or "", rec.get("texture"))
    if tx is None:
        return {**out, "status": "no_texture"}
    rn = render_mean_lab(scene, int(item["id"]), t)
    if rn is None:
        return {**out, "status": "not_visible"}
    c = compare(rn["lab"], tx["lab"])
    status = "ok" if c["chroma_texture"] >= t["colour_min_chroma_tex"] else "low_chroma_texture"
    if status == "ok" and c["chroma_render"] < t["colour_min_chroma_render"]:
        c["hue_shift_deg"] = max(c["hue_shift_deg"], 90.0)       # a coloured texture rendered grey
    return {**out, "status": status, **c, "uv_cov": round(tx["uv_cov"], 3), "n_px": rn["n_px"]}


# ------------------------------------------------------------------------------------------------ QA gate check
@qa_image.check("H1_item_colour")
def h1_item_colour(scene, assets=None, thresh=None):
    """warn (never fail): an item's rendered hue is rotated more than colour_hue_shift_deg from its texture's."""
    t = {**COLOUR_THRESH, **{k: v for k, v in (thresh or {}).items() if k in COLOUR_THRESH}}
    if not assets:
        return {"H1_item_colour": res("na", None, None, "no assets index: texture colour unknown")}
    recs = [item_colour(scene, it, assets, t) for it in scene.items if isinstance(it.get("id"), (int, np.integer))]
    ok = [r for r in recs if r["status"] == "ok"]
    if not ok:
        return {"H1_item_colour": res("na", None, None, "no scanned item with a texture colour and a visible mask",
                                      per_item={r["id"]: r["status"] for r in recs})}
    worst = max(ok, key=lambda r: r["hue_shift_deg"])
    bad = sorted(r["id"] for r in ok if r["hue_shift_deg"] > t["colour_hue_shift_deg"])
    st = "warn" if bad else "pass"
    r = res(st, worst["hue_shift_deg"], t["colour_hue_shift_deg"],
            f"largest hue shift {worst['hue_shift_deg']:.0f} deg ({worst['name']}, item {worst['id']}); per item "
            + ", ".join(f"{x['id']}:{x['hue_shift_deg']:.0f}" for x in ok))
    r["per_item"] = {x["id"]: x["hue_shift_deg"] for x in ok}
    if bad:
        r["items"] = bad
    return {"H1_item_colour": r}


CHECKS = [h1_item_colour]


# ------------------------------------------------------------------------------------------------ CLI
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenes", nargs="+", help="scene dirs (or dirs of scene dirs)")
    ap.add_argument("--assets", required=True, help="assets index jsonl (one JSON per line with id + path)")
    ap.add_argument("--out", default=None, help="write the per-item report here (JSON)")
    ap.add_argument("--top-frames", type=int, default=COLOUR_THRESH["colour_top_frames"])
    a = ap.parse_args()
    assets = {}
    for ln in Path(a.assets).read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            assets[r["id"]] = r
    dirs: list[Path] = []
    for s in a.scenes:
        p = Path(s)
        if (p / "gt.json").exists():
            dirs.append(p)
        else:
            base = p / "scans" if (p / "scans").is_dir() else p
            dirs += sorted(d for d in base.iterdir() if (d / "gt.json").exists())
    rows = []
    for d in dirs:
        sc = SceneData(d)
        for it in sc.items:
            if not isinstance(it.get("id"), (int, np.integer)):
                continue
            r = {"scene": sc.id, **item_colour(sc, it, assets, {"colour_top_frames": a.top_frames})}
            rows.append(r)
            if r["status"] == "ok":
                print(f"{sc.id} item {r['id']:>3} {str(r['name'])[:24]:24} hue {r['hue_texture_deg']:7.1f} -> "
                      f"{r['hue_render_deg']:7.1f} (shift {r['hue_shift_deg']:5.1f})  C {r['chroma_texture']:5.1f} -> "
                      f"{r['chroma_render']:5.1f}  dL {r['dL']:6.1f}  dE76 {r['dE76']:5.1f}  dEn {r['dE_chroma_norm']:5.1f}")
            else:
                print(f"{sc.id} item {r['id']:>3} {str(r['name'])[:24]:24} {r['status']}")
    ok = [r for r in rows if r["status"] == "ok"]
    flagged = [r for r in ok if r["hue_shift_deg"] > COLOUR_THRESH["colour_hue_shift_deg"]]
    print(f"{len(ok)} items measured, {len(flagged)} with hue shift > {COLOUR_THRESH['colour_hue_shift_deg']:.0f} deg")
    if a.out:
        Path(a.out).write_text(json.dumps({"n_items": len(rows), "n_measured": len(ok), "n_flagged": len(flagged),
                                           "items": rows}, indent=1))


if __name__ == "__main__":
    main()
