"""(poolwide copy: tolerates missing / mis-cased textures)
CPU: texture stats per asset + labelled contact sheets from Blender thumbs.

    python mf3dplate_assets_sheet.py INDEX.jsonl THUMB_DIR OUT_DIR
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
index, thumbs, out = map(Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
assets = [json.loads(l) for l in index.read_text().splitlines() if l.strip()]


def rgb2lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def uv_coverage(obj, n=512):
    vts, tris = [], []
    for line in open(obj, errors="ignore"):
        if line.startswith("vt "):
            p = line.split()
            vts.append((float(p[1]), float(p[2])))
        elif line.startswith("f "):
            idx = [int(t.split("/")[1]) - 1 for t in line.split()[1:] if "/" in t and t.split("/")[1]]
            for k in range(1, len(idx) - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
    if not vts or not tris:
        return None
    uv = np.array(vts)
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    for t in tris:
        d.polygon([(uv[i][0] % 1.0 * (n - 1), (1 - uv[i][1] % 1.0) * (n - 1)) for i in t], fill=255)
    return float((np.asarray(m) > 0).mean())


stats = {}
for a in assets:
    obj = Path(a["path"])
    mtl = obj.with_suffix(".mtl")
    tex = re.findall(r"map_Kd\s+(.+)", mtl.read_text(errors="ignore")) if mtl.exists() else []
    s = {"textures": tex}
    if tex:
        tp = obj.parent / tex[0].strip().replace("\\", "/")
        if not tp.exists():          # case / name mismatch: match case-insensitively, else record the texture as missing
            alt = {q.name.lower(): q for q in obj.parent.iterdir()}
            tp = alt.get(Path(tex[0].strip().replace("\\", "/")).name.lower(), tp)
        if not tp.exists():
            s["texture_missing"] = tex[0].strip()
            stats[a["id"]] = s
            print(a["id"], "TEXTURE MISSING", tex[0].strip(), flush=True)
            continue
        im = Image.open(tp).convert("RGB")
        s["tex_res"] = list(im.size)
        sm = im.resize((min(im.width, 1024), min(im.height, 1024)))
        arr = np.asarray(sm).astype(np.float32)
        lab = rgb2lab(arr)
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        s["mean_lab"] = [round(float(x), 1) for x in lab.reshape(-1, 3).mean(0)]
        s["mean_chroma"] = round(float(chroma.mean()), 1)
        s["frac_grey"] = round(float((chroma < 8).mean()), 3)
        hsv = np.asarray(sm.convert("HSV")).astype(np.float32) / 255
        bg = (hsv[..., 0] > 0.40) & (hsv[..., 0] < 0.72) & (hsv[..., 1] > 0.2) & (hsv[..., 2] > 0.15)
        s["frac_bluegreen"] = round(float(bg.mean()), 3)
        L = lab[..., 0]
        hp = L - (np.roll(L, 1, 0) + np.roll(L, -1, 0) + np.roll(L, 1, 1) + np.roll(L, -1, 1)) / 4
        s["hf_std"] = round(float(hp.std()), 2)
        s["lum_std"] = round(float(L.std()), 1)
        try:
            s["uv_cov"] = round(uv_coverage(obj), 3)
        except Exception:
            s["uv_cov"] = None
    stats[a["id"]] = s
    print(a["id"], {k: v for k, v in s.items() if k != "textures"}, flush=True)
json.dump(stats, open(out / "texture_stats.json", "w"), indent=1)

try:
    font = ImageFont.truetype("/usr/share/fonts/dejavu/DejaVuSans.ttf", 13)
except Exception:
    font = ImageFont.load_default()
T = 384
H = 62
cols = 8
for part, chunk in enumerate([assets[i:i + 28] for i in range(0, len(assets), 28)]):
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * T, rows * (T + H)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, a in enumerate(chunk):
        x, y = (i % cols) * T, (i // cols) * (T + H)
        p = thumbs / f"{a['id']}.png"
        if p.exists():
            sheet.paste(Image.open(p).convert("RGB"), (x, y))
        e = max(a["extent_m"]) * 100
        s = stats[a["id"]]
        dr.text((x + 4, y + T + 2), f"{i + part * 28} {a['id'].replace('metafood3d_', '')}", fill="black", font=font)
        dr.text((x + 4, y + T + 18), f"{a['volume_ml']:.0f} mL  ext {e:.1f} cm (h {a['extent_m'][2]*100:.1f})", fill="black", font=font)
        dr.text((x + 4, y + T + 34), f"chroma {s.get('mean_chroma')} grey {s.get('frac_grey')} bg {s.get('frac_bluegreen')}", fill="black", font=font)
    sheet.save(out / f"sheet_{part}.jpg", quality=88)
