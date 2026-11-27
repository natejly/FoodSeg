"""Full-stack variants on the two real scans with ground truth (kiwi 90.5 mL, sweet potato 252 mL: mass / handbook density, NOT measured volume).

  EB_SCANS=<data/scans> EB_WORK=<tmp dir> python -m eval.hull_real SCAN OUT.json [--only tag,tag] [--edge]
  python -m eval.hull_real SCAN OUT.json --edge-diag      # depth residual vs distance from the food-mask boundary (table pixels)

Variants (tag = [pr_][edge_]<carve>): pr_ = the final pose-refine setting (results/nv3d/e2e/POSE_REFINE.md s.9), edge_ = depth pixels within 3 px of any
food-mask boundary (either side) set to 'no return' before fusion and carving. carve: default | C | AC | dAC/dC (features) | g/f/r + AC/C.
Reuses eval.errbudget_real_run (temp scan dirs of symlinks; masks read-only). One process per scan, fuse memoised.
"""
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from eval import errbudget_real_run as R

GT = {"kiwi": 90.5, "sweet potato": 252.0}
REFINE = {"pose_refine": True, "pose_refine_kw": {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}}
L = {"carve_legacy": True}   # pinned: these tables predate the carve-stack default change
CARVE = {"default": {**L}, "C": {**L, "carve_shell_model": True}, "AC": {**L, "carve_view_stride": 1, "carve_shell_model": True}}
for a, base in (("AC", CARVE["AC"]), ("C", CARVE["C"])):
    for p, k in (("d", "dump"), ("g", "geom"), ("f", "frac"), ("r", "reg")):
        CARVE[p + a] = {**base, "carve_hidden_model": k}
VARIANTS = {}
for pre, kw0 in (("", {}), ("pr_", REFINE)):
    for edge in ("", "edge_"):
        for c, kw in CARVE.items():
            VARIANTS[f"{pre}{edge}{c}"] = {**kw0, **kw}


def edge_copy(scan: str, px: int = 3) -> Path:
    """Scan dir whose depth has the food-mask boundary band (px each side) removed; everything else symlinked."""
    d = R.WORK / f"{scan}_edge{px}"
    d.mkdir(parents=True, exist_ok=True)
    for n in ("conf", "frames.jsonl", "meta.json", "rgb", "smooth_depth"):
        t = d / n
        if not t.exists() and not t.is_symlink():
            t.symlink_to(R.SCANS / scan / n)
    if not (d / "masks").exists():
        (d / "masks").symlink_to(R.MASKS / scan / "masks")
    if not (d / "depth").exists():
        (d / "depth").mkdir()
        for f in sorted((R.SCANS / scan / "depth").glob("*.f32")):
            m = np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.stem}.png"))
            food = np.asarray(Image.fromarray(((m > 0) & (m < 253)).astype(np.uint8)).resize((256, 192), Image.NEAREST)) > 0
            band = ndimage.binary_dilation(food, iterations=px) & ~ndimage.binary_erosion(food, iterations=px)
            z = np.fromfile(f, "<f4").reshape(192, 256).copy()
            z[band] = 0.0
            z.astype("<f4").tofile(d / "depth" / f.name)
    return d


def run(scan: str, tag: str) -> dict:
    kw = VARIANTS[tag]
    R.PLANE["dz"], R.PLANE["kw"] = 0.0, {}
    sd = edge_copy(scan) if "edge_" in tag else R.scan_dir_for(scan, 0)
    r = R.RM._run(sd, nutrition=False, **kw)
    return {"items": [{"id": i["id"], "name": i["name"], "vol": i["volume_ml"], "env": i["volume_envelope_ml"], "raw": i.get("carve_raw_ml"),
                       "model": i.get("carve_model_ml"), "hidden": i.get("hidden_ml"), "feat": i.get("hull_feat"), "fp_cm2": i["footprint_cm2"]}
                      for i in r["items"]], "carve": r["support"].get("carve"), "pose": r["support"].get("pose_refine") or r["support"].get("pose_correct")}


def edge_diag(scan: str) -> dict:
    """Median (observed - table-plane-predicted) depth in mm for background pixels at k px outside the food-mask boundary, ARKit poses."""
    from foodscan.loader import Scan
    from foodscan.volume import Plane

    R.PLANE["dz"] = 0.0
    r = R.RM._run(R.scan_dir_for(scan, 0), nutrition=False, carve_legacy=True)
    pl = Plane(np.array(r["plane_normal"]), float(r["support"]["plane"]["fit_d"]))
    sc = Scan(R.scan_dir_for(scan, 0), poses="arkit")
    ring = {k: [] for k in range(1, 9)}
    inside = {k: [] for k in range(1, 5)}
    for f in sc.good_frames(4):
        m = np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.index:06d}.png")) if hasattr(f, "index") else None
        if m is None:
            continue
        lab = np.asarray(Image.fromarray(m).resize((256, 192), Image.NEAREST))
        food = (lab > 0) & (lab < 253)
        other = lab > 0
        d = f.masked_depth(min_conf=2, max_depth=0.8)
        K = f.K_depth
        v, u = np.mgrid[0:192, 0:256]
        dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
        slope = (dc @ f.T_cw[:3, :3].T) @ pl.normal
        h0 = pl.height(f.T_cw[:3, 3][None])[0]
        ok = (d > 0) & (slope < -1e-3)
        zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
        res_mm = 1000 * (d - zp)
        dist_out = ndimage.distance_transform_cdt(~food, metric="taxicab")
        dist_in = ndimage.distance_transform_cdt(food, metric="taxicab")
        dist_other = ndimage.distance_transform_cdt(~other, metric="taxicab")
        for k in ring:
            sel = ok & (dist_out == k) & ~other & (dist_other > 0) & (np.abs(res_mm) < 60)
            ring[k].extend(res_mm[sel].tolist())
        for k in inside:
            sel = ok & (dist_in == k)
            inside[k].extend(res_mm[sel].tolist())
    med = lambda a: (round(float(np.median(a)), 2), len(a)) if len(a) else None
    return {"outside_px": {k: med(v) for k, v in ring.items()}, "inside_px": {k: med(v) for k, v in inside.items()},
            "note": "table pixels: (obs - table plane) mm, negative = in front of the table (bleed toward the object); inside = food pixels, vs table plane (large positive = above table)"}


if __name__ == "__main__":
    scan, out = sys.argv[1], Path(sys.argv[2])
    if "--edge-diag" in sys.argv:
        out.write_text(json.dumps(edge_diag(scan), indent=1))
        sys.exit()
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else [t for t in VARIANTS if "edge_" not in t]
    res = json.loads(out.read_text()) if out.exists() else {}
    for tag in only:
        if tag in res:
            continue
        t = time.time()
        try:
            res[tag] = run(scan, tag)
        except Exception as e:                                           # noqa: BLE001
            res[tag] = {"error": repr(e)}
        res[tag]["sec"] = round(time.time() - t, 1)
        out.write_text(json.dumps(res, indent=1, default=float))
        print(tag, [(i["name"], round(i["vol"], 1)) for i in res[tag].get("items", [])], res[tag]["sec"], flush=True)
