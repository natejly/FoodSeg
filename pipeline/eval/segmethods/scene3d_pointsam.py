"""scene3d Track B1: Point-SAM (promptable 3D segmenter) driven by 3D point prompts taken from the
VLM-grounded lift (Track A, `<scene>.lift.npz`). No GT is used at inference.

Pipeline per scene: crop the lifted cloud to the dish -> colour the crop by multi-view projection with a
depth-consistency test -> one interior positive prompt per lifted item instance (+ farthest-sampled negatives
from the other instances / container) -> Point-SAM per instance -> overlap resolution -> `<scene>.seg.npz`.

The helpers (crop / colour / prompts / assemble) are numpy+scipy only. Only `run_pointsam` imports torch (via
ps_api, GPU nodes, env $P/envs/pointsam).

CLI (stage 1 = GPU Point-SAM + cached raw masks; stage 2 = CPU assembly of variants):
  python -m eval.segmethods.scene3d_pointsam --runs LIFT_DIR --scan-root DIR_OR_LIST --list LIST \
      --manifest M --out OUT [--kw JSON]
Writes OUT/<variant>/<scene>.seg.npz|.seg.json for variants pure / merge / mergeinst / lift; raw masks cached in
OUT/_raw/<scene>.raw.npz (kw {"assemble_only":true} re-assembles from the cache without a GPU).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

CONTAINER, CLUTTER, TABLE = 254, 253, 252
DEFAULTS = dict(
    up_axis=1,            # ARKit world: +Y is up
    radius=0.22,          # max horizontal radius around dish centre (m)
    margin=0.03,          # radius = min(radius, fg extent + margin)
    min_radius=0.10,
    table_pct=5.0,        # table height = this percentile of height within table_r of the centre
    table_r=0.30,
    table_eps=0.008,      # keep points above table height + eps
    fg_dist=0.05,         # additionally keep only points within this distance of lifted fg (items+container); 0 = off
    depth_tol=0.015,      # colour: depth agreement tolerance (m)
    npos=1, nneg=4, knn=5, min_inst_pts=40,
    neg_mode="fps",
    resolve="score",      # score | lift_dist
    restrict_r=0.0,       # keep PS mask only within this distance of its lifted instance points; 0 = off
    conf=0.5,             # merge: PS instance trusted when predicted IoU >= conf
    min_mask=30,
    refine=True,
)


# ----------------------------------------------------------------------------------------- helpers
def crop_dish(xyz, label, cfg=DEFAULTS):
    """Return (keep bool[N], centre xyz[3], table_height). Dish region above the table, near the container /
    items. Uses only the lifted labels (no GT)."""
    ua = cfg["up_axis"]; hz = [a for a in range(3) if a != ua]
    cont = label == CONTAINER
    item = (label < TABLE) & (label > 0)
    if cont.any():
        centre = xyz[cont].mean(0)
    elif item.any():
        centre = xyz[item].mean(0)
    else:
        centre = xyz.mean(0)
    d = np.linalg.norm(xyz[:, hz] - centre[hz], axis=1)
    near = d < cfg["table_r"]
    h = xyz[:, ua]
    table_h = float(np.percentile(h[near], cfg["table_pct"])) if near.any() else float(h.min())
    fg = cont | item
    r = cfg["radius"]
    if fg.any():
        r = min(r, max(cfg["min_radius"], float(np.percentile(d[fg], 98)) + cfg["margin"]))
    keep = (d < r) & (h > table_h + cfg["table_eps"])
    if cfg["fg_dist"] > 0 and fg.any():
        dd, _ = cKDTree(xyz[fg]).query(xyz[keep], k=1)
        idx = np.flatnonzero(keep)
        keep[idx[dd > cfg["fg_dist"]]] = False
    return keep, centre, table_h


def project_color(xyz, frames, tol=0.015, up_to=None):
    """Average RGB over frames in which the point is visible: its camera depth agrees with the depth map within
    `tol`. frames: iterable of dict(T_cw 4x4 cam-to-world (OpenCV), K 3x3 (for rgb image), rgb HxWx3 uint8,
    depth hxw float32 metres). Returns (rgb float32 [N,3] in 0..1, nviews int[N]). Points never seen: grey 0.5."""
    n = len(xyz)
    acc = np.zeros((n, 3), np.float64); cnt = np.zeros(n, np.int32)
    ph = np.concatenate([xyz.astype(np.float64), np.ones((n, 1))], 1)
    for f in frames:
        T_wc = np.linalg.inv(f["T_cw"])
        pc = (ph @ T_wc.T)[:, :3]
        z = pc[:, 2]
        H, W = f["rgb"].shape[:2]; h, w = f["depth"].shape
        K = f["K"]
        ok = z > 1e-3
        zs = np.where(ok, z, 1.0)
        u = K[0, 0] * pc[:, 0] / zs + K[0, 2]
        v = K[1, 1] * pc[:, 1] / zs + K[1, 2]
        ok &= (u >= 0) & (u < W - 1) & (v >= 0) & (v < H - 1)
        ui = np.clip((u * w / W).astype(int), 0, w - 1); vi = np.clip((v * h / H).astype(int), 0, h - 1)
        dm = f["depth"][vi, ui]
        ok &= (dm > 0) & (np.abs(dm - z) < tol)
        if not ok.any():
            continue
        px = f["rgb"][np.clip(v[ok].round().astype(int), 0, H - 1), np.clip(u[ok].round().astype(int), 0, W - 1)]
        acc[ok] += px; cnt[ok] += 1
    rgb = np.full((n, 3), 0.5, np.float32)
    seen = cnt > 0
    rgb[seen] = (acc[seen] / cnt[seen, None] / 255.0).astype(np.float32)
    return rgb, cnt


def interior_mask(xyz, label, knn=5):
    """True where the knn nearest neighbours (in the whole labelled cloud) all share the point's label."""
    _, nb = cKDTree(xyz).query(xyz, k=knn + 1)
    return (label[nb[:, 1:]] == label[:, None]).all(1)


def fps(pts, k, seed_idx=None):
    """Farthest point sampling indices (k <= len)."""
    n = len(pts)
    if n == 0:
        return np.zeros(0, int)
    k = min(k, n)
    first = int(seed_idx) if seed_idx is not None else int(np.argmin(np.linalg.norm(pts - pts.mean(0), axis=1)))
    sel = [first]; d = np.linalg.norm(pts - pts[first], axis=1)
    for _ in range(k - 1):
        j = int(np.argmax(d)); sel.append(j)
        d = np.minimum(d, np.linalg.norm(pts - pts[j], axis=1))
    return np.array(sel)


def select_prompts(xyz, label, ids, cfg=DEFAULTS):
    """Prompts for each instance id from the lifted labels. xyz/label are the (cropped) cloud with lift labels.
    Returns {id: (pos[P,3], neg[M,3])}; instances with < min_inst_pts points are skipped."""
    inter = interior_mask(xyz, label, cfg["knn"])
    out = {}
    for k in ids:
        m = label == k
        if m.sum() < cfg["min_inst_pts"]:
            continue
        P = xyz[m]; cand = inter[m]
        if cand.sum() == 0:
            cand = np.ones(len(P), bool)
        Pc = P[cand]
        c = P.mean(0)
        i0 = int(np.argmin(np.linalg.norm(Pc - c, axis=1)))
        pos = Pc[fps(Pc, cfg["npos"], seed_idx=i0)]
        other = ((label != k) & (label > 0) & (label < 255)) & inter
        if other.sum() == 0:
            other = (label != k) & (label > 0) & (label < 255)
        O = xyz[other]
        if len(O) == 0 or cfg["nneg"] == 0:
            neg = np.zeros((0, 3), np.float32)
        elif cfg["neg_mode"] == "near":
            order = np.argsort(np.linalg.norm(O - pos[0], axis=1))
            neg = O[fps(O[order[:max(200, 20 * cfg["nneg"])]], cfg["nneg"], seed_idx=0)] if len(O) else O[:0]
        else:
            # farthest-sampled, seeded at the other point closest to this instance (so the nearest competitor is covered)
            s = int(np.argmin(np.linalg.norm(O - pos[0], axis=1)))
            neg = O[fps(O, cfg["nneg"], seed_idx=s)]
        out[int(k)] = (pos.astype(np.float32), neg.astype(np.float32))
    return out


def assemble(n_total, crop_idx, ids, masks, scores, lift_label, xyz, cfg=DEFAULTS, merge="none"):
    """Combine per-instance PS masks (bool [K, Ncrop]) into labels over all N points.
    merge: 'none' pure PS (unlabelled -> 0); 'point' PS label where >0 else lift label; 'inst' confident
    instances use PS only, non-confident instances keep their lift points."""
    K = len(ids)
    cxyz = xyz[crop_idx]
    masks = masks.copy()
    if cfg["restrict_r"] > 0:
        for j, k in enumerate(ids):
            lp = xyz[lift_label == k]
            if len(lp) == 0:
                masks[j] = False; continue
            idx = np.flatnonzero(masks[j])
            if len(idx):
                dd, _ = cKDTree(lp).query(cxyz[idx], k=1)
                masks[j, idx[dd > cfg["restrict_r"]]] = False
    for j in range(K):
        if masks[j].sum() < cfg["min_mask"]:
            masks[j] = False
    lab = np.zeros(len(crop_idx), np.int32)
    if K:
        sc = np.where(masks, np.asarray(scores, np.float64)[:, None], -np.inf)
        if cfg["resolve"] == "lift_dist":
            dist = np.full((K, len(crop_idx)), np.inf)
            for j, k in enumerate(ids):
                lp = xyz[lift_label == k]
                if len(lp) and masks[j].any():
                    ii = np.flatnonzero(masks[j])
                    dist[j, ii] = cKDTree(lp).query(cxyz[ii], k=1)[0]
            sc = np.where(masks, -dist, -np.inf)
        best = np.argmax(sc, 0)
        any_ = masks.any(0)
        lab[any_] = np.asarray(ids, np.int32)[best[any_]]
    out = np.zeros(n_total, np.int32)
    out[crop_idx] = lab
    liftk = np.where((lift_label > 0) & (lift_label < TABLE), lift_label, 0).astype(np.int32)
    if merge == "point":
        out = np.where(out > 0, out, liftk)
    elif merge == "inst":
        conf_ids = [int(k) for j, k in enumerate(ids) if masks[j].any() and scores[j] >= cfg["conf"]]
        out = np.where(np.isin(out, conf_ids), out, 0)
        bad_lift = np.where(np.isin(liftk, conf_ids), 0, liftk)
        out = np.where(out > 0, out, bad_lift)
    return out


# ----------------------------------------------------------------------------------------- scan IO
def load_frames(scan_dir, stride=1):
    scan_dir = Path(scan_dir)
    from PIL import Image
    rows = [json.loads(l) for l in (scan_dir / "frames.jsonl").read_text().splitlines() if l.strip()]
    A2C = np.diag([1.0, -1.0, -1.0, 1.0])
    for r in rows[::stride]:
        i = r["index"]
        w, h = r["depthWidth"], r["depthHeight"]
        depth = np.fromfile(scan_dir / "depth" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
        rgb = np.asarray(Image.open(scan_dir / "rgb" / f"{i:06d}.jpg").convert("RGB"))
        yield dict(T_cw=np.array(r["transform"], np.float64) @ A2C, K=np.array(r["intrinsics"], np.float64),
                   rgb=rgb, depth=depth)


def read_list(path):
    out = {}
    for l in Path(path).read_text().splitlines():
        p = l.split("\t") if "\t" in l else l.split()
        if len(p) >= 2:
            out[Path(p[-1]).name] = p[-1]
        elif len(p) == 1 and p[0]:
            out[Path(p[0]).name] = None
    return out


def resolve_scan(scan_root, lst, scene):
    sr = Path(scan_root)
    if sr.is_dir():
        return sr / scene
    return Path(read_list(sr)[scene])


def write_seg(out_dir, scene, xyz, label, names):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_dir / f"{scene}.seg.npz", xyz=xyz.astype(np.float32), label=label.astype(np.int32))
    ks = sorted(int(k) for k in np.unique(label) if k > 0)
    (out_dir / f"{scene}.seg.json").write_text(json.dumps({"instances": {str(k): {"name": names.get(k, str(k))} for k in ks}}))


# ----------------------------------------------------------------------------------------- GPU stage
def run_pointsam(cxyz, crgb, prompts, cfg):
    sys.path.insert(0, "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/pointsam")
    from ps_api import segment_with_points
    ids, masks, scores = [], [], []
    for k, (pos, neg) in prompts.items():
        m, s = segment_with_points(cxyz, crgb, pos, neg, refine=cfg["refine"], return_scores=True)
        ids.append(k); masks.append(m); scores.append(s)
    return ids, (np.stack(masks) if masks else np.zeros((0, len(cxyz)), bool)), np.array(scores, np.float32)


def load_names(inst_json):
    d = json.loads(str(inst_json))
    return {int(k): v.get("name", str(k)) for k, v in d.items()}


def process_scene(scene, runs, scan_dir, out, cfg):
    t0 = time.time()
    raw_p = Path(out) / "_raw" / f"{scene}.raw.npz"
    L = np.load(Path(runs) / f"{scene}.lift.npz", allow_pickle=True)
    xyz = L["xyz"].astype(np.float32); lab = L["lift_label"].astype(np.int32)
    names = load_names(L["instances"])
    if cfg.get("assemble_only") and raw_p.exists():
        R = np.load(raw_p)
        crop_idx, ids, masks, scores = R["crop_idx"], list(R["ids"]), np.unpackbits(R["masks"], axis=1)[:, :len(R["crop_idx"])].astype(bool), R["scores"]
        info = dict(n_crop=len(crop_idx))
    else:
        keep, centre, table_h = crop_dish(xyz, lab, cfg)
        crop_idx = np.flatnonzero(keep)
        cxyz = xyz[crop_idx]; clab = lab[crop_idx]
        rgb, nv = project_color(cxyz, load_frames(scan_dir), cfg["depth_tol"])
        item_ids = [int(k) for k in np.unique(clab) if 0 < k < TABLE]
        prompts = select_prompts(cxyz, clab, item_ids, cfg)
        ids, masks, scores = run_pointsam(cxyz, rgb, prompts, cfg)
        (Path(out) / "_raw").mkdir(parents=True, exist_ok=True)
        np.savez_compressed(raw_p, crop_idx=crop_idx, ids=np.array(ids), scores=scores,
                            masks=np.packbits(masks, axis=1), rgb_seen=float((nv > 0).mean()))
        info = dict(n_crop=len(crop_idx), seen=float((nv > 0).mean()))
    variants = cfg.get("variants") or ["pure", "merge", "mergeinst", "lift"]
    for v in variants:
        if v == "lift":
            seg = np.where((lab > 0) & (lab < TABLE), lab, 0)
        else:
            seg = assemble(len(xyz), crop_idx, ids, masks, scores, lab, xyz, cfg,
                           merge={"pure": "none", "merge": "point", "mergeinst": "inst"}[v])
        write_seg(Path(out) / v, scene, xyz, seg, names)
    info.update(scene=scene, ids=[int(i) for i in ids], scores=[round(float(s), 3) for s in scores],
                mask_n=[int(m.sum()) for m in masks], sec=round(time.time() - t0, 1))
    return info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--scan-root", required=True)
    ap.add_argument("--list", required=True)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kw", default="{}")
    a = ap.parse_args(argv)
    cfg = dict(DEFAULTS); cfg.update(json.loads(a.kw))
    scenes = list(read_list(a.list))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    allinfo = []
    for sc in scenes:
        if not (Path(a.runs) / f"{sc}.lift.npz").exists():
            print("skip (no lift)", sc, flush=True); continue
        try:
            info = process_scene(sc, a.runs, resolve_scan(a.scan_root, a.list, sc), a.out, cfg)
        except Exception as e:  # keep going; report
            import traceback; traceback.print_exc()
            info = dict(scene=sc, error=repr(e))
        print(json.dumps(info), flush=True)
        allinfo.append(info)
    (Path(a.out) / "info.json").write_text(json.dumps(dict(cfg=cfg, scenes=allinfo), indent=1))


if __name__ == "__main__":
    main()
