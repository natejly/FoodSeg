"""realcheck 3(e)/(f): SAM 3 name prompts and VLM naming on the REAL scans (GPU job; one job, vLLM + SAM 3 share the GPU as scripts/bouchet/kcalgoal_gpu.sbatch).

    python -m eval.realcheck_gpu sam   --scans DIR ... --out OUT [--n 48]                    SAM 3 dump (name prompts + generic + containers) on n evenly spaced frames per scan
    python -m eval.realcheck_gpu name  --scans DIR ... --masks-from ROOT --out OUT [--reps 6]  VLM naming (needs OPENAI_BASE_URL / NAMING_MODEL, i.e. a vLLM server)
    python -m eval.realcheck_gpu heat  --scans DIR ... --masks-from ROOT --dump OUT --out F.json  (CPU, numpy+scipy+PIL) name-prompt coverage of the stored instances

sam: per scan OUT/<scan>.npz in the foodscan.sam_replay format (frame k of the dump = k-th frame of the subset; index["frame_indices"] maps it to the scan's frame index).  Prompts: food, kiwi,
sweet potato, kiwi fruit, potato, fruit, vegetable, plate, bowl.  Native resolution of the mask = image side 1008 as in samlift_dump.
name: arms per scan, all temperature 0 through foodscan.naming (the adopted namer: 'specific' prompt, generic-word retry, multi-view majority):
   N0     full frames, the scan-level namer with 2 frames (pick_views), as KCAL_E2E_BASELINE's N0
   RM     run_meal's own --vlm-names path: crops around the 3D food footprint of 3 frames, vote=True
   INST   per stored instance (stored SAM 3 masks of the original run, ids -> items): crops of the instance's mask box (25 % margin) in 4 views, one joint call, first name returned
   Repeated for `reps` different frame sets (start offsets) so the spread over views is visible.  Truth names: the weighed items (kiwi, sweet potato); exact match after lower-casing and singularising.
heat: label-free name-assignment evidence: for every stored instance (kiwi, sweet potato) and every name prompt, the share of the instance's pixels covered by that prompt's detections (score >= t),
   averaged over the frames; the cross-firing = coverage of the OTHER item by this item's name.  Assignment = argmax per instance and the optimal one-to-one assignment.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image

NAMES = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato", 3: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}
PROMPTS = ["food", "kiwi", "sweet potato", "kiwi fruit", "potato", "fruit", "vegetable", "plate", "bowl"]
TRUTH = ("kiwi", "sweet potato")
IMAGE_SIDE = 1008


def norm(n: str) -> str:
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in n.lower().replace("-", " ").split())


def positions(N, n):
    return sorted(set(np.floor(np.arange(n) * N / n).astype(int).tolist()))


def cmd_sam(a):
    from foodscan import segment
    from foodscan.sam_replay import frame_entry
    be = segment.Sam3ImageBackend(min_thresh=0.05, cap=60)
    a.out.mkdir(parents=True, exist_ok=True)
    for sc in a.scans:
        f = a.out / f"{sc.name}.npz"
        if f.exists():
            continue
        rows = [json.loads(ln) for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip()]
        pos = positions(len(rows), a.n)
        arrs, idx, t0 = {}, {"prompts": PROMPTS, "min_thresh": 0.05, "image_side": IMAGE_SIDE, "frames": {}, "frame_indices": [rows[p]["index"] for p in pos]}, time.time()
        for k, p in enumerate(pos):
            img = Image.open(sc / "rgb" / f"{rows[p]['index']:06d}.jpg").convert("RGB")
            s = IMAGE_SIDE / max(img.size)
            img = img.resize((round(img.width * s), round(img.height * s)), Image.BILINEAR)
            st = be.set_image(img)
            dets = {}
            for pr in PROMPTS:
                ms, ss = be.detect(st, pr)
                dets[pr] = (np.asarray(ms).astype(bool), np.asarray(ss, np.float32))
            idx["frames"][str(k)] = frame_entry(PROMPTS, dets, k, arrs, [img.height, img.width])
            del st
            if k % 6 == 5:
                segment._free_gpu()
        np.savez_compressed(f.with_suffix(".tmp.npz"), index=np.array(json.dumps(idx)), **arrs)
        os.replace(f.with_suffix(".tmp.npz"), f)
        print("sam ok", sc.name, len(pos), "frames", round(time.time() - t0), "s", flush=True)


def inst_box(L, ids, pad=0.25):
    m = np.isin(L, ids)
    if m.sum() < 50:
        return None, 0
    ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), int(m.sum())


def cmd_name(a):
    from foodscan import naming
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.run_meal import view_policy
    from foodscan.volume import fit_support_plane_info, points_above_plane
    a.out.mkdir(parents=True, exist_ok=True)
    res = []
    for sc in a.scans:
        m = a.masks_from / sc.name
        m = m / "masks" if (m / "masks").is_dir() else m
        scan = Scan(sc, poses="arkit")
        good = scan.good_frames()
        nm = NAMES[sc.name]
        rec = {"scan": sc.name, "N_frames": len(good), "truth": sorted(set(nm.values())), "arms": {}}
        t0 = time.time()
        # N0: scan-level, 2 frames, full images (the frame pair is fixed by pick_frames)
        rec["arms"]["N0"] = [{"names": [i["name"] for i in naming.name_scan(naming.pick_views(scan, 2), vote=False)]}]
        # RM: run_meal's path; frames = pick_frames(scan, 3) shifted by r * step so reps use different views
        _, pcd = fuse(scan, voxel=0.0015, stride=view_policy(scan)["stride"], min_conf=2)
        pts = np.asarray(pcd.points)
        plane, _ = fit_support_plane_info(pts, up_hint=np.array([0.0, 1.0, 0.0]))
        above = points_above_plane(pts, plane, min_height=0.01)
        rec["arms"]["RM"], rec["arms"]["INST"] = [], []
        base = naming.pick_frames(scan, 3)
        pos0 = [good.index(f) for f in base]
        for r in range(a.reps):
            shift = int(r * len(good) / (a.reps * 3))
            fr = [good[(p + shift) % len(good)] for p in pos0]
            rec["arms"]["RM"].append({"rep": r, "frames": [f.index for f in fr], "names": [i["name"] for i in naming.name_scan(naming.food_crops(fr, above), vote=True)]})
            # INST: for each stored item (names merged), 4 views of its 2D mask box (frames spread over the scan, offset by rep)
            for item in sorted(set(nm.values())):
                ids = [k for k, v in nm.items() if v == item]
                cand = []
                for f in good:
                    p = m / f"{f.index:06d}.png"
                    if p.exists():
                        L = np.asarray(Image.open(p))
                        box, area = inst_box(L, ids)
                        if box is not None:
                            sx = f.rgb_size[0] / L.shape[1]
                            cand.append((f, tuple(b * sx for b in box), area))
                if not cand:
                    continue
                step = max(len(cand) // 4, 1)
                sel = [cand[min(r * step // a.reps + j * step, len(cand) - 1)] for j in range(4)]
                crops = [naming.crop_view(f.rgb(), box) for f, box, _ in sel]
                names = [i["name"] for i in naming.name_scan(crops, vote=False)]
                rec["arms"]["INST"].append({"rep": r, "item_truth": item, "frames": [f.index for f, _, _ in sel], "names": names})
        # score
        for arm, rows in rec["arms"].items():
            for row in rows:
                tr = [row["item_truth"]] if arm == "INST" else list(rec["truth"])
                got = [norm(n) for n in row["names"]]
                row["exact_hits"] = [t for t in tr if norm(t) in got]
                row["n_names"] = len(got)
        rec["seconds"] = round(time.time() - t0, 1)
        res.append(rec)
        print("name", sc.name, json.dumps({k: [r["names"] for r in v] for k, v in rec["arms"].items()})[:900], flush=True)
        (a.out / "naming.json").write_text(json.dumps(res, indent=1, default=str))


def cmd_heat(a):
    from scipy.optimize import linear_sum_assignment
    out = []
    for sc in a.scans:
        m = a.masks_from / sc.name
        m = m / "masks" if (m / "masks").is_dir() else m
        z = np.load(a.dump / f"{sc.name}.npz")
        ix = json.loads(str(z["index"]))
        nm = NAMES[sc.name]
        items = sorted(set(nm.values()))
        names = [p for p in ix["prompts"] if p in ("kiwi", "sweet potato", "kiwi fruit", "potato", "fruit", "vegetable", "food")]
        pi = {p: i for i, p in enumerate(ix["prompts"])}
        rec = {"scan": sc.name, "n_frames": len(ix["frames_indices"] if "frames_indices" in ix else ix["frame_indices"]), "items": items, "per_thresh": {}}
        for thr in (0.3, 0.5):
            cov = {it: {p: [] for p in names} for it in items}
            top1 = {it: {p: 0 for p in names} for it in items}
            nfr = {it: 0 for it in items}
            fired = {p: 0 for p in names}
            for k, fi in enumerate(ix["frame_indices"]):
                L = np.asarray(Image.open(m / f"{fi:06d}.png").resize(tuple(ix["frames"][str(k)]["hw"][::-1]), Image.NEAREST))
                for p in names:
                    n_, (h, w) = ix["frames"][str(k)]["dets"][p], ix["frames"][str(k)]["hw"]
                    s = z[f"s_{k}_{pi[p]}"]
                    mk = np.unpackbits(z[f"m_{k}_{pi[p]}"], count=n_ * h * w).reshape(n_, h, w).astype(bool) if n_ else np.zeros((0, h, w), bool)
                    keep = s >= thr
                    fired[p] += int(keep.any())
                    U = mk[keep].any(0) if keep.any() else np.zeros((h, w), bool)
                    for it in items:
                        inst = np.isin(L, [kk for kk, v in nm.items() if v == it])
                        if inst.sum() < 30:
                            continue
                        cov[it][p].append(float((U & inst).sum() / inst.sum()))
                        if p == names[0]:
                            nfr[it] += 1
            M = {it: {p: (float(np.mean(v)) if v else None) for p, v in cov[it].items()} for it in items}
            A = np.array([[M[it][p] or 0 for p in ("kiwi", "sweet potato")] for it in items])
            r_, c_ = linear_sum_assignment(-A)
            rec["per_thresh"][str(thr)] = {"coverage_item_by_prompt": M, "frames_with_item": nfr, "frames_prompt_fired": fired,
                                           "argmax_name": {it: max(("kiwi", "sweet potato"), key=lambda p: M[it][p] or 0) for it in items},
                                           "hungarian": {items[i]: ("kiwi", "sweet potato")[j] for i, j in zip(r_, c_)},
                                           "cross_fire": {it: {p: M[it][p] for p in ("kiwi", "sweet potato") if p != it} for it in items}}
        out.append(rec)
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:3000])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sam", "name", "heat"])
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dump", type=Path)
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--reps", type=int, default=6)
    a = ap.parse_args(argv)
    {"sam": cmd_sam, "name": cmd_name, "heat": cmd_heat}[a.cmd](a)


if __name__ == "__main__":
    main()
