"""samprompt2 P5: SAM 3 on 3D-RENDERED views of the fused coloured cloud, masks lifted back to the points.

    python -m eval.sp2_p5 --base-dump DIR --lift-root RUNS --cloud-dir DIR --list LIST --out SEGDIR [--views 90:0,45:0,45:180]

Per scene: the fused cloud (cached heat cloud, refined poses) inside a cylinder around the dish is rendered orthographically from each view (elevation:azimuth degrees; 90 = top-down),
z-buffered 3 x 3 splats (nearest point wins), holes <= 4 px filled from the nearest splat, 1008 x 1008 px.  SAM 3 runs on every render with the generic prompt "single food item" and
every oracle name; a generic mask (score >= 0.3) lifts to the points of its pixels; masks of different views whose point sets overlap (IoU > 0.5) are united (union-find), a point in
two clusters goes to the cluster with the higher mask score; clusters < 30 points are dropped.  Cluster name = argmax over oracle names of sum_over_masks score_d * |mask & det_d| / |mask|.
Output SEGDIR/<scene>.seg.npz (xyz = the baseline lift cloud, label int32, 0 = background) + .seg.json (instances -> name): the contract of volseg_run --masks seg / segbench_score.
GT-free; oracle names only.  Masks that overlap a plate / bowl detection of the render (IoU > 0.5, score >= 0.5) are dropped.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval import sp2_dump as D

W = H = 1008
SPLAT = 1
HOLE_PX = 4


def view_basis(elev: float, az: float):
    e, a = np.deg2rad(elev), np.deg2rad(az)
    c = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    if elev >= 89:
        right = np.array([1.0, 0.0, 0.0])
    else:
        right = np.cross([0.0, 1.0, 0.0], c)
        right /= np.linalg.norm(right)
    upc = np.cross(c, right)
    return right, upc, c


def render(pts: np.ndarray, rgb: np.ndarray, centre: np.ndarray, half: float, elev: float, az: float):
    """-> image (H, W, 3) uint8, idxmap (H, W) int32 (-1 = empty)."""
    from scipy.ndimage import distance_transform_edt
    right, upc, c = view_basis(elev, az)
    q = pts - centre
    u, v, dep = q @ right, q @ upc, q @ c
    px = np.round((u / (2 * half) + 0.5) * (W - 1)).astype(int)
    py = np.round((0.5 - v / (2 * half)) * (H - 1)).astype(int)
    pix_all, dep_all, id_all = [], [], []
    for dy in range(-SPLAT, SPLAT + 1):
        for dx in range(-SPLAT, SPLAT + 1):
            x, y = px + dx, py + dy
            ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            pix_all.append(y[ok] * W + x[ok])
            dep_all.append(dep[ok])
            id_all.append(np.nonzero(ok)[0])
    pix, dp, ids = np.concatenate(pix_all), np.concatenate(dep_all), np.concatenate(id_all)
    order = np.lexsort((-dp, pix))
    pix, ids = pix[order], ids[order]
    first = np.r_[True, pix[1:] != pix[:-1]]
    idm = np.full(H * W, -1, np.int32)
    idm[pix[first]] = ids[first]
    idm = idm.reshape(H, W)
    empty = idm < 0
    if empty.any() and (~empty).any():
        d, (iy, ix) = distance_transform_edt(empty, return_indices=True)
        fill = empty & (d <= HOLE_PX)
        idm[fill] = idm[iy[fill], ix[fill]]
    img = np.full((H, W, 3), 255, np.uint8)
    ok = idm >= 0
    img[ok] = rgb[idm[ok]]
    return img, idm


def cluster_masks(sets: list, scores: list, views: list, thr: float = 0.5) -> list:
    """sets: boolean (n_pts,) per mask; union-find over masks of different views with point IoU > thr.  -> list of cluster lists."""
    n = len(sets)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(n):
        for j in range(i):
            if views[i] != views[j]:
                u = (sets[i] | sets[j]).sum()
                if u and (sets[i] & sets[j]).sum() / u > thr:
                    par[find(i)] = find(j)
    g: dict = {}
    for i in range(n):
        g.setdefault(find(i), []).append(i)
    return list(g.values())


def lift_labels(n_pts: int, sets: list, scores: list, clusters: list, min_pts: int = 30):
    """-> (label (n_pts,) int32 with 1..K, [cluster member lists of kept clusters])."""
    cl_set = [np.any([sets[i] for i in c], axis=0) for c in clusters]
    cl_score = [max(scores[i] for i in c) for c in clusters]
    label = np.zeros(n_pts, np.int32)
    best = np.full(n_pts, -1.0)
    for k in range(len(clusters)):
        upd = cl_set[k] & (cl_score[k] > best)
        label[upd] = k + 1
        best[upd] = cl_score[k]
    keep, out = [], np.zeros(n_pts, np.int32)
    for k in range(len(clusters)):
        if (label == k + 1).sum() >= min_pts:
            keep.append(clusters[k])
            out[label == k + 1] = len(keep)
    return out, keep


def run_scene(sd: Path, base_path: Path, lift_path: Path, cloud_cache: Path, out: Path, sam: D.Sam, views: list) -> dict:
    from eval.heat_field import load_cloud
    from foodscan import segment
    from foodscan.sam_replay import ReplayBackend
    _, pts, _, rgb, _ = load_cloud(sd, cloud_cache)
    lz = np.load(lift_path, allow_pickle=True)
    lab0, xyz = lz["lift_label"], lz["xyz"].astype(np.float32)
    assert len(lab0) == len(pts)
    sel = (lab0 > 0) & (lab0 < 253)
    cen = pts[lab0 > 0][:, [0, 2]].mean(0)
    r95 = np.percentile(np.linalg.norm(pts[lab0 > 0][:, [0, 2]] - cen, axis=1), 95)
    half = float(np.clip(r95 * 1.15, 0.12, 0.25))
    ytab = np.percentile(pts[sel][:, 1], 2) - 0.012
    roi = (np.linalg.norm(pts[:, [0, 2]] - cen, axis=1) < half) & (pts[:, 1] > ytab) & (pts[:, 1] < ytab + 0.16)
    ridx = np.nonzero(roi)[0]
    centre = np.array([cen[0], np.median(pts[ridx][:, 1]), cen[1]])
    rb = ReplayBackend(base_path)
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    names_p = segment.prompt_names(names, 0, False)
    sets, scores, vws, mdets, mmasks = [], [], [], [], []
    for vi, (el, az) in enumerate(views):
        img, idm = render(pts[ridx], rgb[ridx], centre, half, el, az)
        st = sam.set_image(Image.fromarray(img))
        gm, gs = sam.text(st, D.GENERIC, (H, W))
        pm, ps = sam.text(st, "plate", (H, W))
        bm, bs = sam.text(st, "bowl", (H, W))
        nd = {n: sam.text(st, n, (H, W)) for n in names_p}
        sam.b.proc.reset_all_prompts(st)
        del st
        cont = []
        for cm, cs in ((pm, ps), (bm, bs)):
            if len(cs) and cs.max() >= 0.5:
                cont.append(cm[int(np.argmax(cs))])
        for k in range(len(gs)):
            if gs[k] < 0.3:
                continue
            m = gm[k]
            if any(D.iou(m, c) > 0.5 for c in cont):
                continue
            pid = np.unique(idm[m & (idm >= 0)])
            s = np.zeros(len(ridx), bool)
            s[pid] = True
            if s.sum() < 5:
                continue
            ns = {}
            a = float(m.sum())
            for n in names_p:
                dm, ds = nd[n]
                ns[n] = float(sum(ds[j] * (m & dm[j]).sum() / a for j in range(len(ds)) if ds[j] >= 0.2)) if a else 0.0
            sets.append(s)
            scores.append(float(gs[k]))
            vws.append(vi)
            mdets.append(ns)
    t_cl = cluster_masks(sets, scores, vws) if sets else []
    lab_roi, keep = lift_labels(len(ridx), sets, scores, t_cl) if sets else (np.zeros(len(ridx), np.int32), [])
    full = np.zeros(len(xyz), np.int32)
    full[ridx] = lab_roi
    inst = {}
    for k, cl in enumerate(keep):
        tot = {n: sum(mdets[i][n] for i in cl) for n in names_p}
        best = max(tot, key=tot.get) if tot and max(tot.values()) > 0 else ""
        inst[str(k + 1)] = {"name": best, "n_masks": len(cl), "views": sorted({vws[i] for i in cl})}
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{sd.name}.seg.tmp.npz", xyz=xyz, label=full)
    (out / f"{sd.name}.seg.tmp.npz").replace(out / f"{sd.name}.seg.npz")
    (out / f"{sd.name}.seg.json").write_text(json.dumps({"instances": inst, "views": views, "half": half}))
    return {"n_inst": len(keep), "n_masks": len(sets)}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dump", type=Path, required=True)
    ap.add_argument("--lift-root", type=Path, required=True)
    ap.add_argument("--cloud-dir", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", default="90:0,45:0,45:180")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    views = [tuple(float(x) for x in v.split(":")) for v in a.views.split(",")]
    scenes = [(ln.split("\t")[0], Path(ln.split("\t")[1].strip())) for ln in a.list.read_text().splitlines() if ln.strip()][:a.limit]
    sam = None
    for sset, sd in scenes:
        lift = a.lift_root / f"{sd.name}.lift.npz"
        base = a.base_dump / sset / f"{sd.name}.npz"
        if (a.out / f"{sd.name}.seg.npz").exists() or not lift.exists() or not base.exists():
            continue
        try:
            if sam is None:
                sam = D.Sam()
            t = time.time()
            print("ok", sd.name, run_scene(sd, base, lift, a.cloud_dir / f"{sd.name}.npz", a.out, sam, views), f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                     # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
