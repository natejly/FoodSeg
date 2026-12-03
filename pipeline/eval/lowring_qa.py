"""Frame-level QA of low-ring scans (docs/LOW_RING.md section 0.6): elevations / distances, per-item visibility, depth validity, T0 reproduction, contact sheet.  No volume numbers.

    python -m eval.lowring_qa --scan SCAN_DIR [--stock STOCK_SCAN_DIR] [--sheet OUT.jpg] [--json OUT.json]

SCAN_DIR = <arm root>/scans/<sid> with <arm root>/specs/<sid>/spec.json next to it.  --stock: the original scan of the same scene (T0 reproduction gate: depth_clean and mask equality of the
shared frames).  The contact sheet shows every frame (rgb, thumbnail) with its index, kind (stock / low) and elevation about the dish centre.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def spec_of(sd: Path) -> dict:
    return json.loads((sd.parent.parent / "specs" / sd.name / "spec.json").read_text())


def frame_geometry(spec: dict) -> dict:
    c = spec["container"]
    ctr = np.array([0.0, 0.0, c["H"] * 0.5])
    P = np.array([np.asarray(T)[:3, 3] for T in spec["camera"]["c2w"]])
    v = P - ctr
    d = np.linalg.norm(v, axis=1)
    el = np.degrees(np.arcsin(v[:, 2] / d))
    az = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360.0
    lr = spec.get("lowring") or {}
    low_slots = set()
    if lr:
        n_stock = lr["n_stock"]
        if lr["mode"] == "add":
            low_slots = set(range(n_stock, lr["n_frames"]))
        else:
            low_slots = set(lr.get("replaced_slots") or [])
    r_out = c["R"] + c["rim_w"]
    rim = np.hypot(np.maximum(d * np.cos(np.radians(el)) - r_out, 0.0), (ctr[2] + d * np.sin(np.radians(el))) - c["H"])
    return {"el": el, "az": az, "dist": d, "cam_z": P[:, 2], "low": [i in low_slots for i in range(len(P))], "rim_clear": rim}


def scan_qa(sd: Path) -> dict:
    sd = Path(sd)
    spec = spec_of(sd)
    gt = json.loads((sd / "gt.json").read_text())
    g = frame_geometry(spec)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    n = len(rows)
    low = np.array(g["low"])
    conf_hi, valid = [], []
    for r in rows:
        i = int(r["index"])
        c = np.fromfile(sd / "conf" / f"{i:06d}.u8", dtype=np.uint8)
        d = np.fromfile(sd / "gt" / "depth_clean" / f"{i:06d}.f32", dtype="<f4")
        conf_hi.append(float((c == 2).mean()))
        valid.append(float((d > 0).mean()))
    items = [{"id": it["id"], "name": it["name"], "frames_visible": it["frames_visible"], "visible_surface_frac": it.get("visible_surface_frac"), "contact_surface_frac": it.get("contact_surface_frac"),
              "volume_ml": it["volume_ml"]} for it in gt["items"]]
    stats = lambda x: {"min": float(np.min(x)), "p50": float(np.median(x)), "max": float(np.max(x))}     # noqa: E731
    return {"scan": sd.name, "kind": gt["container"].get("kind"), "n_frames": n, "n_low_frames": int(low.sum()), "lowring": {k: v for k, v in (spec.get("lowring") or {}).items() if k not in ("frames", "clutter")},
            "elev_stock": stats(g["el"][~low]), "elev_low": stats(g["el"][low]) if low.any() else None, "dist_stock": stats(g["dist"][~low]), "dist_low": stats(g["dist"][low]) if low.any() else None,
            "cam_z_min_m": float(g["cam_z"].min()), "rim_clear_min_low_m": float(g["rim_clear"][low].min()) if low.any() else None,
            "conf2_share_stock": stats(np.array(conf_hi)[~low]), "conf2_share_low": stats(np.array(conf_hi)[low]) if low.any() else None,
            "depth_valid_share_low": stats(np.array(valid)[low]) if low.any() else None,
            "items": items, "min_frames_visible": min(it["frames_visible"] for it in items),
            "mean_visible_surface_frac": float(np.mean([it["visible_surface_frac"] for it in items if it["visible_surface_frac"] is not None])),
            "mean_contact_surface_frac": float(np.mean([it["contact_surface_frac"] for it in items if it["contact_surface_frac"] is not None])),
            "noise_profile": (gt.get("provenance") or {}).get("noise_profile"), "frames_per_arm_provenance": (gt.get("provenance") or {}).get("lowring")}


def compare_stock(sd: Path, stock: Path) -> dict:
    """T0 reproduction gate: shared frames' depth_clean and food masks of the re-render vs the stock scan."""
    sd, stock = Path(sd), Path(stock)
    n = min(len(list((sd / "rgb").glob("*.jpg"))), len(list((stock / "rgb").glob("*.jpg"))))
    dmax, dmed, mism, mpix = 0.0, [], 0, 0
    for i in range(n):
        a = np.fromfile(sd / "gt" / "depth_clean" / f"{i:06d}.f32", dtype="<f4")
        b = np.fromfile(stock / "gt" / "depth_clean" / f"{i:06d}.f32", dtype="<f4")
        diff = np.abs(a - b)
        dmax = max(dmax, float(diff.max()))
        dmed.append(float(np.median(diff)))
        ma = np.array(Image.open(sd / "gt" / "masks" / f"{i:06d}.png"))
        mb = np.array(Image.open(stock / "gt" / "masks" / f"{i:06d}.png"))
        k = int((ma != mb).sum())
        mism += int(k > 0)
        mpix += k
    ra = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()][:n]
    rb = [json.loads(ln) for ln in (stock / "frames.jsonl").read_text().splitlines() if ln.strip()][:n]
    texp = max(float(np.abs(np.array(x["transform"]) - np.array(y["transform"])).max()) for x, y in zip(ra, rb))
    ga, gb = json.loads((sd / "gt.json").read_text()), json.loads((stock / "gt.json").read_text())
    vol = max(abs(x["volume_ml"] - y["volume_ml"]) for x, y in zip(ga["items"], gb["items"]))
    return {"frames_compared": n, "depth_clean_max_abs_diff_m": dmax, "depth_clean_median_abs_diff_m": float(np.median(dmed)), "frames_with_mask_diff": mism, "mask_diff_pixels": mpix,
            "exported_pose_max_abs_diff": texp, "item_volume_max_abs_diff_ml": float(vol), "reproduces": bool(dmax <= 1e-4 and mpix == 0)}


def contact_sheet(sd: Path, out: Path, cols: int = 8, thumb=(320, 240)) -> None:
    sd = Path(sd)
    spec = spec_of(sd)
    g = frame_geometry(spec)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    n = len(rows)
    nr = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb[0], nr * thumb[1]), (20, 20, 20))
    dr = ImageDraw.Draw(sheet)
    for k, r in enumerate(rows):
        im = Image.open(sd / "rgb" / f"{int(r['index']):06d}.jpg").convert("RGB").resize(thumb)
        x, y = (k % cols) * thumb[0], (k // cols) * thumb[1]
        sheet.paste(im, (x, y))
        kind = (spec.get("lowring") or {}).get("mode")
        lab = f"ring{(spec['lowring']['frames'][k]['ring'] if k < len(spec['lowring']['frames']) else '?')}" if kind == "hemi" else ("LOW" if g["low"][k] else "stock")
        tag = f"{k} {lab} el {g['el'][k]:.0f} d {g['dist'][k]:.2f}"
        dr.rectangle([x, y, x + thumb[0], y + 14], fill=(0, 0, 0))
        dr.text((x + 3, y + 1), tag, fill=(255, 220, 80) if g["low"][k] else (200, 200, 200))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)


def dry_summary(root: Path, arms=("T0", "T1", "T2", "T3", "T4", "T5")) -> dict:
    """Camera-path summary of the composed specs of a dry run (ROOT/<arm>/specs/<sid>/spec.json): frames, low-ring elevations / distances, dropped / moved / raised counts, stock vs arm elevation."""
    out = {}
    for a in arms:
        rows = []
        for f in sorted((Path(root) / a / "specs").glob("*/spec.json")):
            sp = json.loads(f.read_text())
            g = frame_geometry(sp)
            lr = sp.get("lowring") or {}
            low = np.array(g["low"])
            rows.append({"scene": sp["scene_id"], "kind": sp["container"]["kind"], "n_frames": len(g["el"]), "n_low": int(low.sum()), "dropped": lr.get("n_dropped", 0), "blocked_first": lr.get("n_blocked_first_choice", 0),
                         "raised": lr.get("n_raised_for_rim", 0), "el_min": float(g["el"].min()), "el_med": float(np.median(g["el"])), "el_low_med": float(np.median(g["el"][low])) if low.any() else None,
                         "dist_low_med": float(np.median(g["dist"][low])) if low.any() else None, "dist_med": float(np.median(g["dist"])), "dist_max": float(g["dist"].max()), "cam_z_min": float(g["cam_z"].min()),
                         "rim_clear_min_low": float(g["rim_clear"][low].min()) if low.any() else None, "clutter": [c["name"] for c in lr.get("clutter", [])]})
        out[a] = rows
    return out


def repro_summary(arm_root: Path, stock_list: Path, noisy: bool = True) -> list[dict]:
    """T0 reproduction gate for every scene of an arm that shares the stock frames (T1 outside the replaced slots, T2 / T3 the first 24 frames): clean depth and mask difference of the shared frames
    against the stock scan (`stock_list` lines `<set><TAB><stock scan dir>`), plus the share of pixels whose NOISY depth differs (the per-frame noise stream shifts when frames are added: not expected to be 0)."""
    out = []
    for ln in Path(stock_list).read_text().splitlines():
        if not ln.strip():
            continue
        stock = Path(ln.split("\t")[1])
        sd = Path(arm_root) / "scans" / stock.name
        if not (sd / "gt.json").exists():
            continue
        r = compare_stock(sd, stock)
        r["scene"] = stock.name
        if noisy:
            n = r["frames_compared"]
            diff = [float((np.abs(np.fromfile(sd / "depth" / f"{i:06d}.f32", "<f4") - np.fromfile(stock / "depth" / f"{i:06d}.f32", "<f4")) > 1e-4).mean()) for i in range(n)]
            r["noisy_depth_px_diff_share_mean"], r["noisy_depth_px_diff_share_first4"] = float(np.mean(diff)), float(np.mean(diff[:4]))
        out.append(r)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repro", nargs=2, metavar=("ARM_ROOT", "STOCK_LIST"), default=None, help="reproduction gate of all scenes of an arm root against the stock scans; prints / writes (--json) the per-scene records")
    ap.add_argument("--dry", type=Path, default=None, help="dry-run root: print the camera-path summary of every arm and exit")
    ap.add_argument("--scan", type=Path, required=False)
    ap.add_argument("--stock", type=Path, default=None)
    ap.add_argument("--sheet", type=Path, default=None)
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.repro:
        res = repro_summary(Path(a.repro[0]), Path(a.repro[1]))
        if a.json:
            a.json.parent.mkdir(parents=True, exist_ok=True)
            a.json.write_text(json.dumps(res, indent=1, default=float))
        print(len(res), "scenes; max clean-depth diff", max(r["depth_clean_max_abs_diff_m"] for r in res), "m; scenes with mask diff pixels", sum(r["mask_diff_pixels"] > 0 for r in res),
              "(max", max(r["mask_diff_pixels"] for r in res), "px); exported pose diff", max(r["exported_pose_max_abs_diff"] for r in res), "; item volume diff", max(r["item_volume_max_abs_diff_ml"] for r in res))
        return
    if a.dry:
        d = dry_summary(a.dry)
        if a.json:
            a.json.parent.mkdir(parents=True, exist_ok=True)
            a.json.write_text(json.dumps(d, indent=1, default=float))
        for arm, rows in d.items():
            if not rows:
                continue
            n = len(rows)
            low = [r for r in rows if r["n_low"]]
            print(f"{arm}: {n} scenes, frames {sorted({r['n_frames'] for r in rows})}, dropped {sum(r['dropped'] for r in rows)}, blocked-first-choice {sum(r['blocked_first'] for r in rows)}, raised {sum(r['raised'] for r in rows)}, "
                  f"scene el_min {min(r['el_min'] for r in rows):.1f} med {np.median([r['el_med'] for r in rows]):.1f}, cam_z_min {min(r['cam_z_min'] for r in rows):.3f}"
                  + (f", low el med {np.median([r['el_low_med'] for r in low]):.1f}, low dist med {np.median([r['dist_low_med'] for r in low]):.2f}, rim clear min {min(r['rim_clear_min_low'] for r in low):.3f}" if low else ""))
        return
    res = scan_qa(a.scan)
    if a.stock:
        res["vs_stock"] = compare_stock(a.scan, a.stock)
    if a.sheet:
        contact_sheet(a.scan, a.sheet)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
