"""madima track step B/E: converters for other tracks.  Output holds research-only data (CC BY-NC 4.0): write it to the cluster scratch / the local data dir, never into git.

    python -I -m eval.madima_convert scans   --root DATA --adapter results/madima/adapter_constants.json --reg REG_DIR --out OUT [--views Meal10:40 ...] [--truth]
    python -I -m eval.madima_convert bundle  --root DATA --adapter ... --reg REG_DIR --out OUT --meals Meal10 ... [--sam-masks DIR] [--side 896]

scans  -> OUT/<Meal>_<dist>_scan/{meta.json, frames.jsonl, rgb/000000.jpg, depth/000000.f32, masks/{000000.png, 000000.json, instances.json}, [gt/volumes.json]}: the layout of foodscan.loader.Scan
         (realcheck's), ONE frame.  Load it with `Scan(dir, poses="arkit")` (poses="auto" calls arkit_runaway, which needs >= 2 frames).  The frame is an ARKit-convention camera-to-world pose of a camera
         looking straight down from the rig height above the table plane y = 0 (a CONVENTION, not a measurement: Madima23 has no poses); intrinsics = the rig constants of the adapter; depth = metres by the
         declared format adapter (table-anchored: z = h_d + (real - median table level) / gain_d, 0 where real = 0), i.e. NOT metric ground truth: the encoding of real_depth.npy is undocumented (docs/MADIMA23.md 1.4).
         Masks = the dataset masks with the registration-corrected names; no confidence map exists (none is written).  `--truth` adds gt/volumes.json (the xlsx volumes: report-only, keep private).
bundle -> the name3d bundle layout (docs/NAME_3D.md): OUT/<mask_src>/madima_<Meal>_<dist>/{<key>_0_dim.jpg, pts_<key>.npz, meta.json} for the real-food meals, plus OUT/truth_madima.json
         {mask_src: {scene: {key: truth name}}}.  mask_src "gt" = the dataset masks, "sam" = the SAM 3 instances matched to the items (eval.madima_sam).  One view per instance (rank 0).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from eval import madima_depth as D
from eval import madima_io as IO
from eval import madima_register as RG
from eval import madima_volume as V

# ARKit camera-to-world of a camera at (0, h, 0) looking along -Y (down): columns = camera x (right), y (up in the image) and z (backward) in world axes
R_DOWN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])


def table_level(real: np.ndarray, rgb: np.ndarray, items_union: np.ndarray, card: np.ndarray | None) -> float | None:
    tab = D.table_from_rgb(rgb) & (real > 0) & ~ndimage.binary_dilation(items_union, iterations=40)
    if card is not None:
        tab &= ~ndimage.binary_dilation(card, iterations=12)
    return float(np.median(real[tab])) if tab.sum() >= 5000 else None


def depth_metres(real: np.ndarray, level: float | None, dist: str, adapter: V.Adapter, items_union: np.ndarray) -> tuple[np.ndarray, str]:
    """float32 range in metres; table-anchored when a table level exists, else anchored at the median of the ring around the items (z = h_d - c_ring there)."""
    if level is not None:
        return V.range_m(real, level, adapter.h_mm[dist], adapter.gain[dist]).astype(np.float32), "table"
    ring = V.ring_mask(items_union, real > 0)
    lvl = float(np.median(real[ring])) if ring.sum() else float(np.median(real[real > 0]))
    return V.range_m(real, lvl, adapter.h_mm[dist] - adapter.c_ring_mm, adapter.gain[dist]).astype(np.float32), "ring"


def view_masks(meal: dict, dist: str, v: dict, reg_dir: Path | None):
    masks = IO.item_masks(v)
    if reg_dir is not None and (reg_dir / f"{meal['meal']}_{dist}.json").exists():
        reg = json.loads((reg_dir / f"{meal['meal']}_{dist}.json").read_text())
        if "error" not in reg:
            eff = RG.effective_names(reg, list(IO.meal_meshes(meal["dir"])["items"]))
            masks = {eff.get(n, n): m for n, m in masks.items()}
    return masks


def card_mask(meal: dict, dist: str, shape) -> np.ndarray | None:
    zc = IO._find_ci(IO.zoe_dir(meal["dir"], dist), "mask.png")
    if not zc:
        return None
    zm = np.asarray(Image.open(zc))
    return IO._resize_label((zm[..., 0] if zm.ndim == 3 else zm).astype(np.uint8), shape) == 255


def convert_view(meal: dict, dist: str, out_dir: Path, adapter: V.Adapter, reg_dir: Path | None = None, truth: dict | None = None) -> Path:
    v = IO.load_lidar(meal["dir"], dist)
    masks = view_masks(meal, dist, v, reg_dir)
    real = v["depth"]
    H, W = real.shape
    union = np.any(list(masks.values()), 0) if masks else np.zeros(real.shape, bool)
    card = card_mask(meal, dist, real.shape)
    level = table_level(real, v["rgb"], union, card)
    z, anchor = depth_metres(real, level, dist, adapter, union)
    sd = Path(out_dir) / f"{meal['meal']}_{dist}_scan"
    for sub in ("rgb", "depth", "masks"):
        (sd / sub).mkdir(parents=True, exist_ok=True)
    Image.fromarray(v["rgb"]).save(sd / "rgb" / "000000.jpg", quality=95)
    z.astype("<f4").tofile(sd / "depth" / "000000.f32")
    f = adapter.f_px
    T = np.eye(4)
    T[:3, :3] = R_DOWN
    T[:3, 3] = [0.0, adapter.h_mm[dist] / 1000.0, 0.0]
    row = {"index": 0, "timestamp": 0.0, "trackingState": "normal", "intrinsics": [[f, 0.0, W / 2.0], [0.0, f, H / 2.0], [0.0, 0.0, 1.0]], "transform": T.tolist(),
           "imageWidth": W, "imageHeight": H, "depthWidth": W, "depthHeight": H}
    (sd / "frames.jsonl").write_text(json.dumps(row) + "\n")
    lab = np.zeros((H, W), np.uint8)
    inst = {}
    for k, (name, m) in enumerate(sorted(masks.items()), 1):
        lab[m] = k
        inst[str(k)] = {"name": name, "concept_index": 0, "mean_score": 1.0, "kind": "food"}
    Image.fromarray(lab).save(sd / "masks" / "000000.png")
    (sd / "masks" / "000000.json").write_text(json.dumps({str(k): 1.0 for k in range(1, len(inst) + 1)}))
    (sd / "masks" / "instances.json").write_text(json.dumps(inst, indent=1))
    meta = {"app": "madima23-converter", "device": "iPhone 14 Pro (Madima23 LIDAR folder)", "poseSource": "convention: camera straight above the table plane (no pose exists in the dataset)",
            "source": {"meal": meal["meal"], "group": meal["group"], "distance_cm": int(dist), "rgb": v["files"]["rgb"] and Path(v["files"]["rgb"]).name, "labels_source": v["labels_source"]},
            "depth": {"unit": "m (range along the optical axis)", "by": "declared format adapter (docs/MADIMA23.md 6.1), NOT metric ground truth: real_depth.npy is an undocumented encoding", "anchor": anchor,
                      "table_level_units": level, "gain_units_per_mm": adapter.gain[dist], "rig_height_mm": adapter.h_mm[dist]},
            "intrinsics": "rig constant f of the adapter (silhouette-registered on the debug half), principal point at the image centre", "confidence": "none in the dataset",
            "licence": "CC BY-NC 4.0 (University of Bern), research only, report-only set, do not redistribute"}
    (sd / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    if truth is not None:
        (sd / "gt").mkdir(exist_ok=True)
        vol = {n: truth[(meal["meal"], IO.norm_name(n))] for n in masks if (meal["meal"], IO.norm_name(n)) in truth}
        (sd / "gt" / "volumes.json").write_text(json.dumps(vol, indent=1))
    return sd


def build_bundle(meal: dict, dist: str, out: Path, adapter: V.Adapter, reg_dir: Path | None, sam_masks: Path | None, mask_src: str, side: int = 896) -> dict | None:
    """One name3d scene (crop + points per item).  Returns {key: truth name} or None when nothing was written."""
    from foodscan.volume import Plane
    from eval import cropname_crops as CC
    from eval import madima_sam as S
    from eval import name3d_geom as G
    from eval import name3d_prep as NP
    v = IO.load_lidar(meal["dir"], dist)
    masks = view_masks(meal, dist, v, reg_dir)
    if mask_src == "sam":
        sm, _miss, _orph, _ious, _n = S.sam_masks_for_view(sam_masks, f"{meal['meal']}_{dist}", masks, merge=False, size_hw=v["depth"].shape)
        masks = sm
    if not masks:
        return None
    real = v["depth"]
    union = np.any(list(masks.values()), 0)
    K = V.intrinsics(adapter)
    valid = real > 0
    ring = V.ring_mask(union, valid)
    level = float(np.median(real[ring])) if ring.sum() else float(np.median(real[valid]))
    z_m = V.range_m(real, level, adapter.h_mm[dist] - adapter.c_ring_mm, adapter.gain[dist])
    plane = V.fit_ring_plane(V.backproject(z_m, ring, K))
    scene = f"madima_{meal['meal']}_{dist}"
    od = Path(out) / mask_src / scene
    od.mkdir(parents=True, exist_ok=True)
    rgb_img = Image.fromarray(v["rgb"])
    blur = NP.blur_frame(rgb_img)
    names, meta = {}, {"scene": scene, "mask_src": mask_src, "side": side, "k": 1, "instances": {}, "single_view": True,
                       "plane": None if plane is None else {"n": plane.normal.tolist(), "p0": (-plane.d * plane.normal).tolist(), "inlier_frac": None, "frame": "camera (OpenCV axes), metres"}}
    bgm = ring & ~union
    bg_uv = bg_h = None
    if plane is not None:
        pts_bg = V.backproject(z_m, bgm, K)
        bg_uv, bg_h = G.plane_coords(pts_bg, plane.normal, -plane.d * plane.normal)
    for k, (name, m) in enumerate(sorted(masks.items()), 1):
        st = CC.view_stats(None, m)
        P = V.backproject(z_m, m & valid, K)
        rec = {"ids": [k], "n_visible_frames": 1, "views": [], "geom": None, "frame_note": "single view"}
        if st is not None and len(P) > 12:
            C = v["rgb"][np.nonzero(m & valid)[0], np.nonzero(m & valid)[1]]
            if plane is not None:
                rec["geom"] = G.instance_geometry(P, plane.normal, -plane.d * plane.normal, bg_uv=bg_uv, bg_h=bg_h)
            rec["centroid"] = P.mean(0).tolist()
            sel = np.random.default_rng(0).permutation(len(P))[:NP.MAXPTS]
            np.savez_compressed(od / f"pts_{k}.npz", xyz=P[sel].astype(np.float32), rgb=C[sel].astype(np.uint8))
            im = NP.render_dim(rgb_img, blur, m, st["box"], side)
            im.save(od / f"{k}_0_dim.jpg", quality=92)
            rec["views"].append({"frame": 0, "area": int(st["area"]), "vf": 1.0, "border": bool(st["border"]), "score": float(st["area"]), "az": 0.0})
            rec["all_views"] = {"0": [int(st["area"]), 1.0, bool(st["border"])]}
        meta["instances"][str(k)] = rec
        names[str(k)] = name
    (od / "meta.json").write_text(json.dumps(meta, default=float))
    return names


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for nm in ("scans", "bundle"):
        p = sp.add_parser(nm)
        p.add_argument("--root", type=Path, required=True)
        p.add_argument("--adapter", type=Path, required=True)
        p.add_argument("--reg", type=Path, default=None)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--views", nargs="*", default=None)
        if nm == "scans":
            p.add_argument("--truth", action="store_true")
        else:
            p.add_argument("--meals", nargs="*", default=[f"Meal{i}" for i in range(10, 20)])
            p.add_argument("--sam-masks", type=Path, default=None)
            p.add_argument("--side", type=int, default=896)
    a = ap.parse_args(argv)
    adapter = V.Adapter.load(a.adapter)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    if a.cmd == "scans":
        truth = None
        if a.truth:
            from eval.madima_volume_run import truth_lookup
            truth = truth_lookup(a.root)
        views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
        for mid, d in views:
            print(convert_view(meals[mid], d, a.out, adapter, a.reg, truth), flush=True)
    else:
        a.out.mkdir(parents=True, exist_ok=True)
        truth_names = {}
        for src in (["gt", "sam"] if a.sam_masks else ["gt"]):
            truth_names[src] = {}
            for mid in a.meals:
                for d in IO.DISTANCES:
                    n = build_bundle(meals[mid], d, a.out, adapter, a.reg, a.sam_masks, src, a.side)
                    if n:
                        truth_names[src][f"madima_{mid}_{d}"] = n
                        print(src, mid, d, n, flush=True)
        (a.out / "truth_madima.json").write_text(json.dumps(truth_names, indent=1))


if __name__ == "__main__":
    main()
