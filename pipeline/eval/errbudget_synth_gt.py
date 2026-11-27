"""GT-only per-item decomposition of the synth volume (error budget; no pipeline). One JSON per scene -> OUT/<scene>.json.

    python -m eval.errbudget_synth_gt SCENE_DIR [...] --out OUT

GT frame, table-plane up, support = GT container top envelope (prep.gt_support, reg=None), 2 mm cells, food GT surface samples of
points.npz. Per item (all volumes mL):
  gt_ml        exact solid volume (gt.json)
  hm           ideal amodal height map = sum over the item's footprint cells of (item top - support)  [= 'GT ideal height map']
  hm_vis       the same restricted to cells where this item is the topmost food (no other item's top > own + 1 mm): what a perfect
               top-down visible-only estimator that extends every visible column to the support can see
  hm_hid       hm - hm_vis   (columns buried under a neighbour)
  thick        sum of (top - bottom) of the item's own GT points per cell (solid column thickness incl. underside)
  under_nbr    sum of bot over cells where another item's top reaches >= bot - 1 mm (the item rests on / is held up by a neighbour)
  under_void   sum of bot elsewhere (air under overhangs / undercuts / lifted items)
  cells, cells_hid : footprint cells / cells under a neighbour
"""
import argparse
import json
import traceback
from pathlib import Path

import numpy as np
from scipy import ndimage

CELL = 0.002


def scene(sd: Path) -> dict:
    from eval.sam3d_synth_prep import gt_support
    from foodscan.volume import Plane
    g = json.loads((sd / "gt.json").read_text())
    n = np.array(g["table_plane_arkit"]["normal"], float)
    n /= np.linalg.norm(n)
    plane = Plane(n, -float(n @ np.array(g["table_plane_arkit"]["point"], float)))
    sup = gt_support(sd, plane, None)
    z = np.load(sd / "gt/points.npz")
    X, L = z["xyz"].astype(float), z["label"].astype(int)
    m = (L > 0) & (L < 252)
    X, L = X[m], L[m]
    H = plane.height(X) - sup.height_at(X)
    ub, vb = plane.basis()
    k = np.floor(np.c_[X @ ub, X @ vb] / CELL).astype(int)
    k -= k.min(0)
    W = k[:, 1].max() + 1
    cid = k[:, 0] * W + k[:, 1]
    ncell = (k[:, 0].max() + 1) * W
    ids = sorted(set(L.tolist()))
    TOP = {i: np.full(ncell, -np.inf) for i in ids}
    BOT = {i: np.full(ncell, np.inf) for i in ids}
    for i in ids:
        s = L == i
        np.maximum.at(TOP[i], cid[s], H[s])
        np.minimum.at(BOT[i], cid[s], H[s])
    A = CELL * CELL * 1e6                                                   # mL per m of column height per cell
    out = {}
    for it in g["items"]:
        i = int(it["id"])
        if i not in TOP:
            continue
        t, b = np.maximum(TOP[i], 0), np.maximum(BOT[i], 0)
        fp = np.isfinite(TOP[i])
        oth = np.max([TOP[j] for j in ids if j != i], axis=0) if len(ids) > 1 else np.full(ncell, -np.inf)
        vis = fp & (TOP[i] >= oth - 0.001)
        hid = fp & ~vis
        nbr = fp & (oth >= BOT[i] - 0.001) & (oth > 0.001)
        near = ndimage.binary_dilation(np.isfinite(oth).reshape(-1, W), iterations=2).ravel()        # within 2 cells (4 mm) of another food item
        touch = float((fp & near).sum() / max(fp.sum(), 1))
        out[i] = dict(scene=sd.name, id=i, name=it["name"], source=it.get("source"), off_container=bool(it.get("off_container")),
                      gt_ml=it["volume_ml"], gt_env_ml=it.get("volume_envelope_ml"), vsf=it.get("visible_surface_frac"),
                      csf=it.get("contact_surface_frac"), hull_ml=it.get("hull_volume_ml"), n_gt_points=it.get("n_gt_points"),
                      hm=float(t[fp].sum() * A), hm_vis=float(t[vis].sum() * A), hm_hid=float(t[hid].sum() * A),
                      thick=float((t - b)[fp].sum() * A), thick_vis=float((t - b)[vis].sum() * A), thick_hid=float((t - b)[hid].sum() * A),
                      under_nbr=float(b[nbr].sum() * A), under_void=float(b[fp & ~nbr].sum() * A), cells=int(fp.sum()),
                      cells_hid=int(hid.sum()), stack_frac=float(hid.sum() / max(fp.sum(), 1)), touch_frac=touch)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for sd in a.scenes:
        try:
            (a.out / f"{sd.name}.json").write_text(json.dumps(scene(sd)))
            print("ok", sd.name, flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
