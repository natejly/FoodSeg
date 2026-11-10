"""Per-item porosity features from a fused scan (no GT, no names).

    python -m eval.leafy_feats SCANS_DIR OUT.json     SCANS_DIR = sam3d_synth_prep --carve output (scans/<scene>/{lift.npz,result.json})

Per item (lift_label == item id), on a 4 mm in-plane grid over the table plane:
  rough   mean |top height - median of 8 neighbour cells' top height| (mm), over cells with >=3 neighbours
  ml_spread  fraction of cells whose point heights span > 10 mm (multi-layer returns: leaf over leaf over gap)
  hstd    std of cell top heights (mm); hmean mean top height (mm)
  fill    footprint cells / convex-bbox cells (holes in the footprint)
  carve_plane  carve volume (margin 3 mm) / plane envelope volume
  occ     carve volume / (footprint area x max top height): how much of the height-map prism the carve keeps
"""
import json
import sys
from pathlib import Path

import numpy as np

CELL = 4.0  # mm


def feats(xyz, n, d, pid):
    h = xyz @ n - d
    if np.median(h) < 0:
        h = -h
    h = h * 1000.0
    a = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
    ij = np.floor(np.c_[xyz @ a, xyz @ b] * 1000.0 / CELL).astype(int); ij -= ij.min(0)
    shape = ij.max(0) + 1; key = ij[:, 0] * shape[1] + ij[:, 1]
    order = np.argsort(key); key, hh = key[order], h[order]
    u, st = np.unique(key, return_index=True)
    top = np.maximum.reduceat(hh, st); lo = np.minimum.reduceat(hh, st)
    cnt = np.diff(np.r_[st, len(hh)])
    G = np.full(shape, np.nan); G[u // shape[1], u % shape[1]] = top
    P = np.pad(G, 1, constant_values=np.nan)
    nb = np.stack([P[i:i + shape[0], j:j + shape[1]] for i in range(3) for j in range(3) if (i, j) != (1, 1)])
    nn = np.isfinite(nb).sum(0); med = np.nanmedian(np.where(np.isfinite(nb), nb, np.nan), 0)
    ok = np.isfinite(G) & (nn >= 3)
    rough = float(np.nanmean(np.abs(G - med)[ok])) if ok.any() else np.nan
    return dict(n=int(len(h)), cells=int(len(u)), area_cm2=len(u) * CELL ** 2 / 100.0, hmean=float(top.mean()), hmax=float(top.max()),
                hstd=float(top.std()), rough=rough, ml_spread=float(((top - lo) > 10).mean()), pts_per_cell=float(cnt.mean()),
                fill=float(len(u) / (shape[0] * shape[1])))


def main(root, out):
    res = {}
    for sd in sorted(Path(root, "scans").iterdir()):
        try:
            r = json.loads((sd / "result.json").read_text()); L = np.load(sd / "lift.npz")
        except Exception as e:
            print("skip", sd.name, e); continue
        n = np.array(r["plane_normal"]); n /= np.linalg.norm(n)
        for it in r["items"]:
            m = L["lift_label"] == it["id"]
            if m.sum() < 50:
                continue
            f = feats(L["xyz"][m], n, r["plane_d"], it["id"])
            cb = it.get("carve_ml_by_margin_mm", {}).get("3"); env = it.get("volume_envelope_ml")
            f["carve_plane"] = cb / env if cb and env else np.nan
            f["occ"] = cb / (f["area_cm2"] * f["hmax"] / 10.0) if cb else np.nan
            res[f"{sd.name}:{it['id']}"] = f
    Path(out).write_text(json.dumps(res)); print(len(res), "items")


if __name__ == "__main__":
    main(*sys.argv[1:3])
