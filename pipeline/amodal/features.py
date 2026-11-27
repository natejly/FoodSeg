"""Per-item table-plane height-map crops for the learned amodal model (needs foodscan on PYTHONPATH: the pinned repoB2 / pipeline copy).

Plane frame: 3 mm cells (u, v) = (x . ub, x . vb) of foodscan.volume.Plane, height = plane.height (m above the fitted table plane).
Input channels (W x W crop centred on the item's observed centroid, heights / HS):
  0 top_all   max fused height of any point        1 valid   cell has a fused point
  2 item_obs  cell has a point labelled this item (h > 2 mm)     3 item_top  max height of those
  4 nbr_obs   cell has a point of another food label              5 nbr_top   max height of those
  6 sup       dish/table height: max height of background-labelled points (lift label >= 252) per cell, nearest-filled (0 if none)
Targets (synthetic only; GT points registered into the pipeline frame with reg_R/reg_t as sam3d_synth_stack_oracle): fp = cells with a GT
point of the item (amodal footprint), top / bot = per-cell max / min GT height, stk = share of fp cells where another item's GT top is
>1 mm higher (the oracle's stacked definition).

    python -m amodal.features synth ROOT SYNTH_SPLIT_DIR OUT.npz          ROOT = a prep root (lift.npz + result.json per scene)
    python -m amodal.features mf3d  VIEWS_DIR RAW_DIR OUT.npz             MF3D orbit views from amodal/mf3d_run.sbatch
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

CELL, W, HS = 0.003, 128, 0.05
NCH = 7


def crop_inputs(xyz, lab, plane, i, org=None):
    """(7, W, W) float32 input crop + org (cell index of the crop corner) for item i; None if the item has < 30 observed points."""
    ub, vb = plane.basis()
    uv = np.c_[xyz @ ub, xyz @ vb]; h = plane.height(xyz)
    food = (lab > 0) & (lab < 252); m = (lab == i) & (h > 0.002)
    if m.sum() < 30:
        return None, None
    if org is None:
        org = np.floor(uv[m].mean(0) / CELL).astype(int) - W // 2
    ij = np.floor(uv / CELL).astype(int) - org
    inw = (ij >= 0).all(1) & (ij < W).all(1) & (h < 0.25) & (h > -0.03)
    x = np.zeros((NCH, W, W), np.float32)

    def top(sel, ch_top, ch_obs=None):
        s = sel & inw
        g = np.full((W, W), -np.inf, np.float32); np.maximum.at(g, (ij[s, 0], ij[s, 1]), h[s].astype(np.float32))
        ok = np.isfinite(g)
        if ch_top is not None:
            x[ch_top][ok] = g[ok] / HS
        if ch_obs is not None:
            x[ch_obs][ok] = 1
        return g, ok
    top(np.ones(len(h), bool), 0, 1); top(m, 3, 2); top(food & (lab != i), 5, 4)
    g, ok = top(lab >= 252, None)
    if ok.any():
        idx = distance_transform_edt(~ok, return_distances=False, return_indices=True)
        x[6] = np.where(np.isfinite(g[idx[0], idx[1]]), g[idx[0], idx[1]], 0) / HS
    return x, org


def gt_targets(Xg, Lg, plane, i, org):
    """fp (W,W) u8, top, bot (W,W) f32 (m, 0 outside fp), stacked share, GT footprint cell count for item i."""
    ub, vb = plane.basis()
    ij = np.floor(np.c_[Xg @ ub, Xg @ vb] / CELL).astype(int) - org; h = plane.height(Xg)
    inw = (ij >= 0).all(1) & (ij < W).all(1)
    s = (Lg == i) & inw
    mx = np.full((W, W), -np.inf, np.float32); mn = np.full((W, W), np.inf, np.float32)
    np.maximum.at(mx, (ij[s, 0], ij[s, 1]), h[s].astype(np.float32)); np.minimum.at(mn, (ij[s, 0], ij[s, 1]), h[s].astype(np.float32))
    fp = np.isfinite(mx)
    o = (Lg != i) & (Lg > 0) & (Lg < 252) & inw
    om = np.full((W, W), -np.inf, np.float32); np.maximum.at(om, (ij[o, 0], ij[o, 1]), h[o].astype(np.float32))
    stk = fp & (om > mx + 0.001)
    return fp.astype(np.uint8), np.where(fp, mx, 0), np.where(fp, mn, 0), float(stk.sum() / max(fp.sum(), 1)), int(fp.sum())


def synth_scene(root, sdroot, split, sc, min_gt_ml=1.0):
    from foodscan.volume import Plane
    cl, sd = root / "scans" / sc, sdroot / split / "scans" / sc
    res = json.loads((cl / "result.json").read_text()); lz = np.load(cl / "lift.npz")
    xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"]); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    z = np.load(sd / "gt/points.npz"); Xg, Lg = (z["xyz"].astype(float) - t) @ R, z["label"].astype(int)
    gt = {int(g["id"]): g for g in json.loads((sd / "gt.json").read_text())["items"]}
    auto = {it["id"]: it for it in res["items"]}
    out = []
    for i, g in gt.items():
        if g["volume_ml"] <= min_gt_ml or g["off_container"]:
            continue
        x, org = crop_inputs(xyz, lab, pl, i)
        if x is None:
            continue
        fp, tp, bt, sf, nfp = gt_targets(Xg, Lg, pl, i, org)
        a = auto.get(i, {})
        out.append(dict(x=x.astype(np.float16), fp=fp, top=tp.astype(np.float16), bot=bt.astype(np.float16), stk=sf, nfp=nfp, gt_ml=g["volume_ml"],
                        auto_ml=a.get("auto", {}).get("1.0", {}).get("ml", np.nan), env_ml=a.get("volume_envelope_ml", np.nan),
                        scene=sc, split=split, id=i, name=g["name"], kind=g.get("shape", {}).get("kind", ""), source=g["source"]))
    return out


def save(items, path):
    d = {k: np.array([it[k] for it in items]) for k in items[0]}
    np.savez_compressed(path, **d)


def main():
    mode, a, b, out = sys.argv[1:5]
    items = []
    if mode == "synth":
        root, sdr = Path(a), Path(b); split = sdr.name
        for sc in sorted(p.name for p in (root / "scans").iterdir() if (p / "lift.npz").exists() and (p / "result.json").exists()):
            if not (sdr / "scans" / sc).exists():
                continue
            try:
                items += synth_scene(root, sdr.parent, split, sc)
            except Exception as e:                       # noqa: BLE001
                print("skip", sc, repr(e), flush=True)
    else:
        from foodscan.volume import fit_support_plane_info
        views, raw = Path(a), Path(b)
        for f in sorted(raw.glob("A/orbit/*.json")):
            d = json.loads(f.read_text()); r = d.get("result")
            if not r or not r["items"]:
                continue
            key = d["key"]; lz = np.load(views / "orbit" / key / "lift.npz"); xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
            gt = json.loads((views / "orbit" / key / "gt.json").read_text())
            pl, _ = fit_support_plane_info(xyz, up_hint=np.array([0.0, 1.0, 0.0]))
            for it in r["items"]:
                x, org = crop_inputs(xyz, lab, pl, it["id"])
                if x is None:
                    continue
                items.append(dict(x=x.astype(np.float16), fp=np.zeros((W, W), np.uint8), top=np.zeros((W, W), np.float16), bot=np.zeros((W, W), np.float16),
                                  stk=0.0, nfp=0, gt_ml=float(gt["vol_gt"]), auto_ml=it.get("volume_ml", np.nan), env_ml=it.get("volume_envelope_ml", np.nan),
                                  scene=key, split="mf3d", id=it["id"], name=it["name"], kind=it.get("kind", ""), source="mf3d"))
    save(items, out); print(len(items), "items ->", out)


if __name__ == "__main__":
    main()
