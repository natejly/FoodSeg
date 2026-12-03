"""madima track step A: inventory of the Madima23 download (all numbers of docs/MADIMA23.md section 1-2 come from this script's output).

    python -I -m eval.madima_inventory --root /home/nate/data/realval/madima23 --out /path/outside/git/inventory --public ../results/madima/inventory

Writes OUT.json (full: includes the xlsx truth rows, keep it OUTSIDE git) and PUBLIC.md / PUBLIC.json (committable: no truth volumes, no xlsx rows; item names, file counts and derived statistics only).  Per meal: group, xlsx truth rows, item meshes (units / bbox / open edges / volume checks), per distance
the LiDAR view (files, RGB provenance and size, real_depth statistics, mask labels vs details.txt, agreement with the ZOE mask on the same RGB), and the other sensors' file counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from eval import madima_io as IO


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def _img_info(p: Path) -> dict:
    im = Image.open(p)
    return {"size_wh": list(im.size), "mode": im.mode}


def key(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


def lidar_view_info(meal_dir: Path, dist: str) -> dict:
    d = IO.lidar_dir(meal_dir, dist)
    files = sorted(p.name for p in d.iterdir()) if d.is_dir() else []
    out = {"dist_cm": int(dist), "files": files}
    if not (d / "real_depth.npy").exists():
        return out
    v = IO.load_lidar(meal_dir, dist)
    depth, gray = v["depth"], v["gray"]
    nz = depth[depth > 0]
    lev = np.unique(depth)
    out.update({"depth_shape": list(depth.shape), "depth_dtype": "float64", "channels_equal": v["channels_equal"], "depth_max": float(depth.max()), "depth_min_nonzero": float(nz.min()) if nz.size else None,
                "zero_frac": float((depth == 0).mean()), "n_levels": int(len(lev)), "all_integer": bool(np.all(depth == np.round(depth))), "scale_max_over_255": float(depth.max() / 255.0),
                "mask_native_shape_hw": list(v["mask_native_shape"]), "mask_labels_present": [int(x) for x in np.unique(v["mask"])], "details_labels": {str(k): n for k, n in v["labels"].items()}})
    out["labels_consistent"] = sorted(set(int(x) for x in np.unique(v["mask"]) if x != 0)) == sorted(k for k in v["labels"] if k != 0 and k != 255)
    rp = IO.rgb_path(meal_dir, dist)
    zp = IO._find_ci(IO.zoe_dir(meal_dir, dist), "image_1_original.png")
    out["rgb_file"] = str(rp.relative_to(meal_dir)) if rp else None
    out["rgb_size_wh"] = list(Image.open(rp).size) if rp else None
    out["rgb_identical_to_zoe"] = (_sha(rp) == _sha(zp)) if (rp and zp) else None
    if gray is not None:
        g = gray.astype(float)
        sel = depth > 0
        out["png_gray_present"] = True
        out["real_over_png_median"] = float(np.median(depth[sel] / np.maximum(g[sel], 1)))
        out["real_zero_where_png_nonzero_frac"] = float(((depth == 0) & (gray > 0)).mean())
        out["png_levels"] = int(len(np.unique(gray)))
        # is real_depth a deterministic function of the png level?
        pairs = {}
        for lv in np.unique(gray):
            vals = np.unique(depth[gray == lv])
            pairs[int(lv)] = len(vals)
        out["real_is_function_of_png"] = bool(all(n == 1 for n in pairs.values()))
    else:
        out["png_gray_present"] = False
    # ZOE mask agreement (same RGB): IoU per item name present in both
    zmask_p = IO._find_ci(IO.zoe_dir(meal_dir, dist), "mask.png")
    zdet = IO._find_ci(IO.zoe_dir(meal_dir, dist), "details.txt")
    if zmask_p and zdet:
        zm = np.asarray(Image.open(zmask_p))
        zm = zm[..., 0] if zm.ndim == 3 else zm
        zm = IO._resize_label(zm.astype(np.uint8), depth.shape)
        zl = IO.parse_details(zdet.read_text(errors="replace"))
        ious = {}
        for lab, nm in v["labels"].items():
            if lab in (0, 255):
                continue
            zlab = [k for k, n in zl.items() if key(n) == key(nm)]
            if not zlab:
                ious[nm] = None
                continue
            a = v["mask"] == lab
            b = zm == zlab[0]
            ious[nm] = float(np.logical_and(a, b).sum() / max(np.logical_or(a, b).sum(), 1))
        out["zoe_mask_iou_by_item"] = ious
        out["card_px_in_zoe_mask"] = int((zm == 255).sum())
    items = IO.item_masks(v)
    out["item_pixels"] = {n: int(m.sum()) for n, m in items.items()}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--public", type=Path, default=None, help="prefix for the committable md / json without truth volumes")
    a = ap.parse_args(argv)
    pub = IO.published_dir(a.root)
    allf = [p for p in a.root.rglob("*") if p.is_file() and ".cache" not in p.parts]
    ext = Counter(p.suffix.lower() for p in allf)
    xl = IO.read_volume_gt(next(pub.glob("Volume GT*.xlsx")))
    res = {"n_files": len(allf), "bytes": int(sum(p.stat().st_size for p in allf)), "extensions": dict(ext), "xlsx_rows": xl, "meals": {}}
    readme = (a.root / "README.md")
    res["readme_licence_line"] = next((ln for ln in readme.read_text().splitlines() if "licen" in ln.lower()), None) if readme.exists() else None
    gc = pub / "gocarb.jpg"
    if gc.exists():
        res["gocarb"] = _img_info(gc)
    for m in IO.list_meals(a.root):
        md = m["dir"]
        meshes = IO.meal_meshes(md)
        info = {"group": m["group"], "xlsx": [r for r in xl if r["meal"] == m["meal"]], "meshes": {}, "lidar": {}, "other": {}}
        if meshes["scaled"]:
            o = IO.parse_obj(meshes["scaled"])
            info["meshes"]["scaled"] = {"file": meshes["scaled"].name, "bytes": meshes["scaled"].stat().st_size, **IO.mesh_stats(o["v"], o["f"]), "has_uv": o["vt"] is not None}
        for nm, p in meshes["items"].items():
            o = IO.parse_obj(p)
            st = IO.mesh_stats(o["v"], o["f"])
            st["cap_volume_zmin"] = IO.cap_volume(o["v"], o["f"], float(o["v"][:, 2].min()))
            info["meshes"][nm] = {"file": p.name, **st}
        for dist in IO.DISTANCES:
            info["lidar"][dist] = lidar_view_info(md, dist)
        for sub in ("INTELRS", "ZOE", "STEREO"):
            for dist in IO.DISTANCES:
                d = md / f"{md.name.upper()}_{sub}" / dist
                info["other"][f"{sub}/{dist}"] = sorted(p.name for p in d.iterdir()) if d.is_dir() else None
        rcm = sorted(md.rglob("*.rcm"))
        info["rcm"] = {}
        for p in rcm:
            try:
                with zipfile.ZipFile(p) as z:
                    info["rcm"][str(p.relative_to(md))] = {"bytes": p.stat().st_size, "members": z.namelist()[:12]}
            except zipfile.BadZipFile:
                info["rcm"][str(p.relative_to(md))] = {"bytes": p.stat().st_size, "members": "not a zip"}
        res["meals"][m["meal"]] = info
    a.out.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{a.out}.json").write_text(json.dumps(res, indent=1, default=str))
    L = ["| meal | group | xlsx rows (food) | meshes (items; scaled bbox cm) | LiDAR 40: labels / levels / max / zero | LiDAR 60: labels / levels / max / zero | notes |", "|---|---|---|---|---|---|---|"]
    for k, i in res["meals"].items():
        x = "; ".join(r["food"] for r in i["xlsx"])
        sc = i["meshes"].get("scaled")
        bb = "-" if not sc else f"{np.round(np.array(sc['bbox_hi']) - np.array(sc['bbox_lo']), 1).tolist()}"
        its = ", ".join(n for n in i["meshes"] if n != "scaled")

        def lv(d):
            e = i["lidar"][d]
            if "depth_max" not in e:
                return "no depth"
            return f"{e.get('details_labels')} / {e['n_levels']} / {e['depth_max']:.0f} / {e['zero_frac']:.2f}"
        notes = []
        for d in IO.DISTANCES:
            e = i["lidar"][d]
            if e.get("rgb_file") and Path(e["rgb_file"]).name != "image_1_original.png":
                notes.append(f"{d}: RGB = {e['rgb_file']}")
            if e.get("labels_consistent") is False:
                notes.append(f"{d}: mask labels {e['mask_labels_present']} != details {list(e['details_labels'])}")
            if e.get("mask_native_shape_hw") and e["mask_native_shape_hw"] != [768, 576]:
                notes.append(f"{d}: mask {e['mask_native_shape_hw']}")
            if not e.get("png_gray_present", True):
                notes.append(f"{d}: no depth png")
        L.append(f"| {k} | {i['group']} | {x} | {its}; {bb} | {lv('40')} | {lv('60')} | {'; '.join(notes)} |")
    Path(f"{a.out}.md").write_text("\n".join(L) + "\n")
    if a.public:
        a.public.parent.mkdir(parents=True, exist_ok=True)
        pub = json.loads(json.dumps(res, default=str))
        pub.pop("xlsx_rows", None)
        for mi in pub["meals"].values():
            mi["xlsx"] = [{"food": r["food"], "group": r["group"]} for r in mi["xlsx"]]
            for ms in mi["meshes"].values():
                ms.pop("cap_volume_zmin", None)
                ms.pop("signed_volume", None)
        Path(f"{a.public}.json").write_text(json.dumps(pub, indent=1))
        Path(f"{a.public}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print("files", len(allf), "bytes", res["bytes"], dict(ext))


if __name__ == "__main__":
    main()
