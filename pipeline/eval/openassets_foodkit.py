"""Foodkit / VolE inventory and the measured-vs-table density check (CPU, no evaluation of any volume method).

    cd pipeline && python -I -m eval.openassets_foodkit --root $S/realval/foodkit [--zip-listing listing.txt]

Reads ROOT/extracted/FoodKit_dataset/<item>/ (standard readers only: text parsing, PNG headers, PIL for a few masks) and
writes ROOT/inventory.json, ROOT/INVENTORY.md and ROOT/density_check.json / .md.

Ground truth is NOT in the zip (it holds only images, masks and locations.txt per item). The 21 volumes (water
displacement, mean of 5, +-5 mL) and masses (scale) come from Table I of the dataset paper (arXiv 2505.10205, v1), which
is transcribed in GT below; the per-item image counts of its Table II are transcribed in PAPER_IMAGES and checked against
the folders, which is the check that the transcription is attached to the right item.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import struct
from pathlib import Path

import numpy as np

# folder -> (paper name, mass g, volume mL, images in the paper's Table II, name the project's density tables would see)
GT = {
    "apple": ("Apple", 150, 175, 1005, "apple"),
    "orange": ("Orange", 250, 200, 1001, "orange"),
    "aguacate": ("Aguacate", 125, 85, 1078, "avocado"),
    "lemon": ("Lemon", 22.5, 140, 887, "lemon"),
    "donut": ("Donut", 175, 245, 780, "doughnut"),
    "durum": ("Durum", 200, 200, 1006, "wrap"),
    "pear": ("Pear", 250, 170, 849, "pear"),
    "chocolate_cake": ("Chocolate Cake", 175, 195, 781, "chocolate cake"),
    "chocolate_croissant": ("Chocolate Croissant", 150, 275, 1122, "croissant"),
    "samosa": ("Samosa", 150, 145, 848, "samosa"),
    "apple_pie": ("Apple Pie", 100, 135, 1201, "apple pie"),
    "chocolate_bomb": ("Chocolate Bomb", 90, 200, 1111, "pastry"),
    "empanadilla": ("Empanadilla", 110, 95, 926, "empanada"),
    "falafel": ("Falafel", 75, 48, 929, "falafel"),
    "french_bread": ("French Bread", 75, 163, 1139, "baguette"),
    "paxoco_mini": ("Paxoco Mini", 75, 150, 911, "pastry"),
    "napolitanas": ("Napolitanas", 175, 233, 1071, "pastry"),
    "capsicum": ("Capsicum", 250, 320, 881, "bell pepper"),
    "mini_chocolate_panettone": ("Mini Chocolate Panettone", 150, 293, 1209, "panettone"),
    "banana": ("Banana", 250, 150, 1156, "banana"),
    "yellow_cane": ("Beer Yellow Cane", 375, 350, 715, "beer"),
}
PLAUSIBLE_DENSITY = (0.3, 1.3)       # g/mL of a solid food item (project convention: nv3d density_outlier)


def png_size(p: Path) -> tuple[int, int, int, int] | None:
    with open(p, "rb") as f:
        h = f.read(26)
    if h[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, hh, depth, ctype = struct.unpack(">IIBB", h[16:26])
    return w, hh, depth, ctype


def read_locations(p: Path) -> tuple[list[str], np.ndarray, list[str]]:
    names, xyz, bad = [], [], []
    for ln in p.read_text().splitlines():
        t = ln.split()
        if len(t) == 4:
            try:
                xyz.append([float(t[1]), float(t[2]), float(t[3])])
                names.append(t[0])
                continue
            except ValueError:
                pass
        if ln.strip():
            bad.append(ln[:80])
    return names, np.asarray(xyz, float).reshape(-1, 3), bad


def scene_inventory(d: Path) -> dict:
    imgs = sorted(d.glob("images/*.png"))
    mdir = next((x for x in ("masks_omvs", "masks") if (d / x).is_dir()), None)
    masks = sorted((d / mdir).glob("*.mask.png")) if mdir else []
    out = {"images": len(imgs), "mask_dir": mdir, "masks": len(masks)}
    sizes = {}
    for p in imgs:
        s = png_size(p)
        sizes[str(s)] = sizes.get(str(s), 0) + 1
    out["image_size_wh_depth_ctype"] = sizes
    msz = {}
    for p in masks:
        s = png_size(p)
        msz[str(s)] = msz.get(str(s), 0) + 1
    out["mask_size_wh_depth_ctype"] = msz
    istem = {p.stem for p in imgs}
    mstem = {p.name[: -len(".mask.png")] for p in masks}
    out["images_without_mask"], out["masks_without_image"] = len(istem - mstem), len(mstem - istem)
    # a few masks: values and foreground share
    from PIL import Image
    fg, vals = [], set()
    for p in masks[:: max(1, len(masks) // 8)][:8]:
        a = np.asarray(Image.open(p))
        vals |= set(np.unique(a).tolist())
        fg.append(float((a > 0).mean()))
    out["mask_values_seen"] = sorted(vals)[:6]
    out["mask_foreground_share_mean"] = round(float(np.mean(fg)), 3) if fg else None
    # camera positions
    lf = d / "locations.txt"
    names, xyz, bad = read_locations(lf)
    out["locations_lines"], out["locations_unparsed"] = len(names), len(bad)
    stems = {n[: -len(".png")] if n.endswith(".png") else n for n in names}
    out["images_without_location"], out["locations_without_image"] = len(istem - stems), len(stems - istem)
    if len(xyz) > 2:
        step = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
        c = xyz.mean(0)
        rad = np.linalg.norm(xyz - c, axis=1)
        out["camera_centre"] = {"extent": (xyz.max(0) - xyz.min(0)).round(3).tolist(),
                                "mean": c.round(3).tolist(), "radius_from_mean_p50": round(float(np.median(rad)), 3),
                                "radius_from_mean_max": round(float(rad.max()), 3),
                                "median_step": round(float(np.median(step)), 4), "p99_step": round(float(np.percentile(step, 99)), 4),
                                "path_length": round(float(step.sum()), 2)}
    out["other_files"] = sorted(x.name for x in d.iterdir() if x.is_file() and x.name != "locations.txt")
    return out


def density_rows() -> list[dict]:
    from synth.density import density_for
    try:
        from foodscan.density_table import lookup
    except Exception:       # noqa: BLE001
        lookup = None
    rows = []
    for k, (nm, m, v, _, name) in GT.items():
        r = {"item": k, "paper_name": nm, "table_name": name, "mass_g": m, "volume_ml": v,
             "measured_density": round(m / v, 3), "synth_density": round(float(density_for(name)), 3)}
        r["measured_plausible"] = PLAUSIBLE_DENSITY[0] <= r["measured_density"] <= PLAUSIBLE_DENSITY[1]
        if lookup:
            for kind in (None, "solid", "pieces"):
                d, src, conf = lookup(name, kind)
                r[f"foodscan_{kind or 'any'}"] = round(float(d), 3)
                r[f"foodscan_{kind or 'any'}_conf"] = round(float(conf), 2)
            r["foodscan_src_any"] = str(lookup(name)[1])[:60]
        rows.append(r)
    return rows


def md_table(rows: list[dict], cols: list[str]) -> str:
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
                     + ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    args = ap.parse_args()
    root = Path(args.root)
    base = root / "extracted" / "FoodKit_dataset"
    inv = {}
    for k in GT:
        inv[k] = scene_inventory(base / k)
        inv[k]["paper_images"] = GT[k][3]
        inv[k]["images_match_paper"] = inv[k]["images"] == GT[k][3]
    extra = sorted(p.name for p in base.iterdir() if p.name not in GT)
    ext_census: dict[str, int] = {}
    for p in base.rglob("*"):
        if p.is_file():
            ext_census[p.suffix.lower()] = ext_census.get(p.suffix.lower(), 0) + 1
    rows = density_rows()
    (root / "inventory.json").write_text(json.dumps({"scenes": inv, "extra_dirs": extra, "file_extensions": ext_census}, indent=1))
    (root / "density_check.json").write_text(json.dumps(rows, indent=1))

    sc = [dict(item=k, images=v["images"], match_paper=v["images_match_paper"],
               size=",".join(f"{a}x{b}" for a, b in (ast.literal_eval(s)[:2] for s in v["image_size_wh_depth_ctype"])),
               masks=f'{v["masks"]} ({v["mask_dir"]})', mask_fg=v["mask_foreground_share_mean"],
               loc_lines=v["locations_lines"], unmatched=f'{v["images_without_location"]}/{v["images_without_mask"]}',
               cam_extent_m=(v.get("camera_centre") or {}).get("extent"),
               cam_r_p50=(v.get("camera_centre") or {}).get("radius_from_mean_p50"),
               step=(v.get("camera_centre") or {}).get("median_step")) for k, v in inv.items()]
    n_quant = sum(1 for r in rows if (r["mass_g"] % 25) == 0)
    dcols = ["item", "table_name", "mass_g", "volume_ml", "measured_density", "measured_plausible", "synth_density"]
    if "foodscan_any" in rows[0]:
        dcols += ["foodscan_any", "foodscan_any_conf", "foodscan_solid", "foodscan_pieces"]
    cams = [v["camera_centre"] for v in inv.values() if v.get("camera_centre")]
    rmin, rmax = min(c["radius_from_mean_p50"] for c in cams), max(c["radius_from_mean_p50"] for c in cams)
    smin, smax = min(c["median_step"] for c in cams), max(c["median_step"] for c in cams)
    ok = [r for r in rows if r["measured_plausible"]]
    rng = np.random.default_rng(0)

    def boot(vals):
        v = np.asarray(vals, float)
        m = [np.median(rng.choice(v, len(v))) for _ in range(4000)]
        return round(float(np.median(v)), 3), [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]
    summ = {"n_items": len(rows), "n_plausible_measured": len(ok), "excluded": [r["item"] for r in rows if not r["measured_plausible"]],
            "median_ratio_synth_over_measured": boot([r["synth_density"] / r["measured_density"] for r in ok])}
    if "foodscan_any" in rows[0]:
        summ["median_ratio_foodscan_any_over_measured"] = boot([r["foodscan_any"] / r["measured_density"] for r in ok])
        summ["median_ratio_foodscan_solid_over_measured"] = boot([r["foodscan_solid"] / r["measured_density"] for r in ok])
        summ["median_abs_pct_err_foodscan_any"] = round(float(np.median([abs(r["foodscan_any"] / r["measured_density"] - 1) * 100 for r in ok])), 1)
    summ["median_abs_pct_err_synth"] = round(float(np.median([abs(r["synth_density"] / r["measured_density"] - 1) * 100 for r in ok])), 1)
    summ["note"] = "items are the units (21 whole items = 21 scenes); bootstrap over items (4000 resamples, seed 0), percentile 95 % interval of the median ratio"
    (root / "density_summary.json").write_text(json.dumps(summ, indent=1))
    md = f"""# Foodkit (VolE) inventory

Source: figshare DOI 10.6084/m9.figshare.31158847 (CC BY 4.0), `FoodKit_dataset.zip`, 9,401,102,652 bytes, md5
a1b3bdc6f24c39df459b45c9dc8f2c49 (matches figshare's), sha256 6a9067bee9f1e3dbe870b3f741f20d4b302a1e7faeb94492f8fb3654b727cf7d.
Extracted (untrusted data, nothing executed) to `{root}/extracted/FoodKit_dataset/`. Generated by
`pipeline/eval/openassets_foodkit.py`; machine-readable copy: `inventory.json`.

## What the zip contains
21 item folders, nothing else at the top level ({'none extra' if not extra else extra}). Files by extension: {ext_census}.
Per item: `images/<N>.png` (video frames), `masks_omvs/<N>.mask.png` (`masks/` for napolitanas), `locations.txt`.
**No ground-truth file, no depth, no intrinsics, no orientation, no readme** are in the archive.

## Per scene
{md_table(sc, ["item", "images", "match_paper", "size", "masks", "mask_fg", "loc_lines", "unmatched", "cam_extent_m", "cam_r_p50", "step"])}

`match_paper`: image count equals the per-item count in the paper's Table II (this ties each folder to its Table I row).
`size` is width x height of the PNGs (8-bit RGB images; masks are 8-bit single channel, values {sorted({x for v in inv.values() for x in v["mask_values_seen"]})}).
`unmatched` = images without a location line / images without a mask. `cam_*`: spread of the camera positions in
locations.txt (units unconfirmed, see below).

## Pose format and convention
`locations.txt`: one line per image, `<N>.png<TAB>x<TAB>y<TAB>z` (three floats). This is **camera position only** (the paper:
"ARKit-estimated 3D coordinates of the camera's optical center"), no rotation / quaternion, no intrinsics, no timestamps.
Axes and units are not stated in the archive or the paper. Inferred (not verified) from the numbers above: the camera path of
a scene has a median distance of {rmin:.0f}-{rmax:.0f} units from its own centroid and moves {smin:.2f}-{smax:.2f} units between consecutive
frames; read as metres that would be a 25-40 m orbit around a hand-held food item, so the unit is most probably **centimetres**
(an orbit of 0.25-0.42 m, steps of 0.4-1 cm), with an arbitrary world origin (positions are offset by tens of units). Axis
convention (ARKit is right-handed, Y up) is likewise unverified. Settling both needs a reconstruction (SfM gives orientation and
intrinsics; the supplied centres then fix scale; compare the scaled mesh volume with Table I).
Images are portrait video frames at the sizes listed (downscaled; the capture resolution and device are not documented).
Some images have no location line (see `unmatched`: aguacate 50, lemon 80, pear 43, capsicum 75, panettone 50) and apple has two
location lines without an image; napolitanas has one image without a mask.

## Ground truth (paper Table I; not in the archive)
Volume: water displacement, mean of 5 repeats, stated error +-5 mL. Mass: weighing scale, no uncertainty stated. The mass
column looks coarsely quantised ({n_quant} of 21 are multiples of 25 g), so treat it as +-12 g or worse.
Depth: none. The paper describes the method as depth-free; no LiDAR files exist.

## Measured density vs what the project's tables would assign by name
`measured_density` = Table I mass / volume. `synth_density` = `synth.density.density_for(name)` (generator table; unmatched names
fall to its 0.8 default). `foodscan_*` = `foodscan.density_table.lookup(name, kind)` (the real-meal bulk table; `any` = no kind
given, conf in the next column). The name column is my choice of what a naming stage would say for the item; it is the weak link
for the foreign items (durum, paxoco, napolitanas, chocolate bomb), where the table can only fall back to a kind median.
`measured_plausible` flags densities outside {PLAUSIBLE_DENSITY} g/mL: those rows (lemon 22.5 g for 140 mL, banana 250 g for
150 mL, pear 250 g / 170 mL) are almost certainly a mass or volume transcription / measurement problem (a whole banana with peel
does not weigh 1.67 g/mL) and must not be used as density truth until checked against the published article.

{md_table(rows, dcols)}

Summary over the {len(ok)} items with a plausible measured density (`density_summary.json`; ratios are table / measured, 1.0 = agreement):
```
{json.dumps(summ, indent=1)}
```

## What a depth-free volume check or a bulk-density check would need
* Bulk-density check (done above, needs only Table I and the project's table): decide first which rows are trustworthy
  (drop the implausible ones or re-verify the masses), report per-item and median ratio table/measured with a scene-clustered
  bootstrap CI over the 21 items. Caveat: these are single whole items; the table's bulk rows are as-served / envelope
  densities of piles and pieces, so the matching row kind (`solid` or `pieces`) matters more than the name.
* Depth-free volume check (not built): RGB + masks are present; missing are camera orientation and intrinsics (run SfM, e.g.
  COLMAP, on the frames with the supplied positions used to set metric scale and to resolve the gauge), then masked
  multi-view reconstruction (VolE's own pipeline, or visual hull / MVS), mesh volume vs Table I volume (+-5 mL). The
  project's depth-carving pipeline cannot run on this data as is (no depth).
* Licence: dataset CC BY 4.0 (attribution: VolE / Foodkit authors, figshare DOI above). The paper itself is CC BY-NC-ND 4.0
  (do not copy text beyond Table I numbers cited with source).
"""
    (root / "INVENTORY.md").write_text(md)
    print(md[:3000])


if __name__ == "__main__":
    main()
