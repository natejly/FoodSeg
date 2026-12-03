"""splatfuse stage B: SAM 3 on NOVEL-view splat renders, masks lifted to the baseline lift cloud (the P5 arm redone with a real splat; docs/SPLAT_FUSION.md section 3).

    python -m eval.splat_b_novel --splats DIR --lift-root RUNS --list LIST --refit-dir DIR --out SEGDIR --views n3|n13 [--save-renders DIR] [--limit N]

Per scene: the production splat is rendered at native 1920 x 1440 (the scan's intrinsics) from the declared novel views around the dish; each render is resized to 1008 x 756 exactly like the baseline dump
frames; SAM 3 runs the generic prompt "single food item", plate, bowl and every oracle name (as eval.sp2_p5); a generic mask (score >= 0.3, not a plate / bowl detection) is lifted through the SPLAT depth
(pixel -> 3D point -> nearest point of the baseline lift cloud within 4 mm) and merged across views with the P5 code path (`sp2_p5.cluster_masks / lift_labels`, point-set IoU > 0.5, clusters < 30 points dropped);
cluster name = argmax over oracle names of sum over masks of score x overlap.  Output SEGDIR/<scene>.seg.npz (xyz = the baseline lift cloud, label int32) + .seg.json: the contract of `volseg_run --masks seg`
and `segbench_score`.  GT-free; oracle names only.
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
from eval import sp2_p5 as P5
from eval import splat_core as S
from eval import splat_views as V

W_S, H_S = 1008, 756
TOL = 0.004


def lift_mask(mask: np.ndarray, depth: np.ndarray, K: np.ndarray, T_cv: np.ndarray, tree, n_pts: int, full=(1920, 1440)) -> np.ndarray:
    """Boolean (n_pts,) set of lift-cloud points hit by the pixels of `mask` (1008 x 756) through the full-resolution splat depth."""
    v, u = np.nonzero(mask)
    uf = np.clip(((u + 0.5) * full[0] / W_S).astype(int), 0, full[0] - 1)
    vf = np.clip(((v + 0.5) * full[1] / H_S).astype(int), 0, full[1] - 1)
    z = depth[vf, uf].astype(np.float64)
    ok = z > 0.05
    if ok.sum() < 5:
        return np.zeros(n_pts, bool)
    x = (uf[ok] + 0.5 - K[0, 2]) * z[ok] / K[0, 0]
    y = (vf[ok] + 0.5 - K[1, 2]) * z[ok] / K[1, 1]
    P = np.stack([x, y, z[ok]], 1) @ T_cv[:3, :3].T + T_cv[:3, 3]
    d, j = tree.query(P)
    s = np.zeros(n_pts, bool)
    s[j[d <= TOL]] = True
    return s


def run_scene(sd: Path, splat_dir: Path, lift_path: Path, poses: np.ndarray, out: Path, sam: D.Sam, which: str, save_renders: Path | None) -> dict:
    from scipy.spatial import cKDTree

    from foodscan import segment
    spl, meta = V.load_production(splat_dir, sd.name)
    lz = np.load(lift_path, allow_pickle=True)
    lab0, xyz = lz["lift_label"], lz["xyz"].astype(np.float32)
    food = (lab0 > 0) & (lab0 < 253)
    centre = np.array([xyz[food][:, 0].mean(), float(meta["box"]["y_table"]) + 0.02, xyz[food][:, 2].mean()])
    views = V.novel_views(centre, which)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    K0 = np.array(rows[0]["intrinsics"], float)
    size = (int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"]))
    T = np.stack([v["T_cv"] for v in views])
    r = V.render_native(spl, T, np.repeat(K0[None], len(views), 0), size)
    tree = cKDTree(xyz.astype(np.float64))
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    names_p = segment.prompt_names(names, 0, False)
    sets, scores, vws, mdets = [], [], [], []
    for vi, v in enumerate(views):
        img = Image.fromarray(r["rgb"][vi]).resize((W_S, H_S), Image.BILINEAR)
        if save_renders is not None:
            V.save_jpg(save_renders / sd.name / f"{v['name']}.jpg", np.asarray(img), 90)
        st = sam.set_image(img)
        hw = (H_S, W_S)
        gm, gs = sam.text(st, D.GENERIC, hw)
        pm, ps = sam.text(st, "plate", hw)
        bm, bs = sam.text(st, "bowl", hw)
        nd = {n: sam.text(st, n, hw) for n in names_p}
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
            s = lift_mask(m, r["depth"][vi], K0, v["T_cv"], tree, len(xyz), size)
            if s.sum() < 5:
                continue
            a = float(m.sum())
            ns = {}
            for n in names_p:
                dm, ds = nd[n]
                ns[n] = float(sum(ds[j] * (m & dm[j]).sum() / a for j in range(len(ds)) if ds[j] >= 0.2)) if a else 0.0
            sets.append(s), scores.append(float(gs[k])), vws.append(vi), mdets.append(ns)
    cl = P5.cluster_masks(sets, scores, vws) if sets else []
    lab, keep = P5.lift_labels(len(xyz), sets, scores, cl) if sets else (np.zeros(len(xyz), np.int32), [])
    inst = {}
    for k, c in enumerate(keep):
        tot = {n: sum(mdets[i][n] for i in c) for n in names_p}
        best = max(tot, key=tot.get) if tot and max(tot.values()) > 0 else ""
        inst[str(k + 1)] = {"name": best, "n_masks": len(c), "views": sorted({vws[i] for i in c})}
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{sd.name}.seg.tmp.npz", xyz=xyz, label=lab)
    (out / f"{sd.name}.seg.tmp.npz").replace(out / f"{sd.name}.seg.npz")
    (out / f"{sd.name}.seg.json").write_text(json.dumps({"instances": inst, "views": [{k: x[k] for k in ("name", "elev", "az", "dist")} for x in views], "centre": centre.tolist()}))
    return {"n_inst": len(keep), "n_masks": len(sets), "alpha_mean": float(r["alpha"].mean())}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--splats", type=Path, required=True)
    ap.add_argument("--lift-root", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", default="n13")
    ap.add_argument("--save-renders", type=Path, default=None)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    scenes = [Path(ln.split("\t")[1].strip()) for ln in a.list.read_text().splitlines() if ln.strip()][:a.limit]
    sam = None
    for sd in scenes:
        lift = a.lift_root / f"{sd.name}.lift.npz"
        if (a.out / f"{sd.name}.seg.npz").exists() or not lift.exists() or not (a.splats / f"{sd.name}.splat.npz").exists():
            continue
        try:
            if sam is None:
                sam = D.Sam()
            t = time.time()
            poses = S.shipped_poses(sd, a.refit_dir)
            print("ok", sd.name, run_scene(sd, a.splats, lift, poses, a.out, sam, a.views, a.save_renders), f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                    # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
