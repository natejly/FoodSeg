"""Halo decomposition of the real-scan volume over-count: default new carve stack (--carve-shell-model --carve-all-views --carve-hidden-model frac)
with raw ARKit poses and with the refined poses held FIXED (from eval.halo_prep), with the depth halo treated as table.

  OMP_NUM_THREADS=1 python -m eval.halo_carve SCAN OUT.json [--only tag,tag]        (from pipeline/; EB_WORK=/tmp/halo/work)

tag = <poses>_<edit>[_dz<mm>]   (dz: support plane raised by dz mm, see run())   poses: raw | ref;   edit: base | omt<k> | omtc<k> | erode<k> | omtfar
  omt<k>   every depth pixel 1..k native px outside the union of food masks (and not food / clutter) that reads > 3 mm ABOVE the fitted table plane is
           replaced by the predicted table depth (the carve then sees table there, the TSDF no halo); pixels inside masks untouched
  omtc<k>  as omt<k> but only the pixels with conf < 2 are LEFT alone (i.e. only conf-2 pixels are replaced): tests whether the confidence mask already did the work
  omtall   omt12 (everything within 12 px)
  erode<k> the food masks eroded by k mask px (960 px grid) before the omt6 rule (does a tighter mask change anything: mask-error sensitivity)
Never writes under data/: scan dirs are symlink copies under EB_WORK, masks read-only.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

os.environ.setdefault("EB_WORK", "/tmp/halo/work")
from eval import errbudget_real_run as R  # noqa: E402
from eval.halo_diag import frame_geom  # noqa: E402
from foodscan.loader import Scan  # noqa: E402

GT = {"kiwi": 90.5, "sweet potato": 252.0}
IDS = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}
STACK = {"carve_shell_model": True, "carve_view_stride": 1, "carve_hidden_model": "frac"}
OUTD = Path(__file__).resolve().parents[2] / "results/error_budget/halo_diag"


def edit_dir(scan: str, pose: str, edit: str, dz: float = 0.0) -> Path:
    base = R.scan_dir_for(scan, 0)                       # symlinks + (for ref) poses_refined.json written by halo_prep
    if edit == "base":
        return base
    d = R.WORK / (f"{scan}_{pose}_{edit}" + (f"_dz{dz * 1e3:g}" if dz else ""))
    d.mkdir(parents=True, exist_ok=True)
    for n in ("conf", "frames.jsonl", "meta.json", "rgb", "smooth_depth", "masks", "poses_refined.json"):
        t = d / n
        if not t.exists() and not t.is_symlink():
            t.symlink_to(base / n)
    if (d / "depth").exists() and len(list((d / "depth").glob("*.f32"))) == len(list((base / "depth").glob("*.f32"))):
        return d
    (d / "depth").mkdir(exist_ok=True)
    prep = np.load(Path("/tmp/halo") / scan / "prep.npz")
    P = {int(i): prep["P_" + pose][k] for k, i in enumerate(prep["idx"])}
    n, dd = prep["n_" + pose], float(prep["d_" + pose]) - dz       # dz > 0: the support plane (plate / towel top) is dz above the fitted table plane
    sc = Scan(base, poses="arkit")
    k = {"omtall": 12}.get(edit)
    er = 0
    if edit.startswith("erode"):
        er, k = int(edit[5:]), 6
    elif edit.startswith("omtc"):
        k = int(edit[4:])
    elif edit.startswith("omt") and k is None:
        k = int(edit[3:])
    only_c2 = edit.startswith("omtc")
    for f in sc.frames:
        f.T_cw = P[f.index]
        dep, h, zp, valid, h0, wray = frame_geom(f, n, dd)
        m = np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.index:06d}.png"))
        food = (m > 0) & (m < 253)
        if er:
            food = ndimage.binary_erosion(food, iterations=er)
        foodn = np.asarray(Image.fromarray(food.astype(np.uint8) * 255).resize((256, 192), Image.BOX), float) >= 127
        clutter = np.asarray(Image.fromarray(((m == 253)).astype(np.uint8) * 255).resize((256, 192), Image.BOX), float) >= 127
        D = ndimage.distance_transform_edt(~foodn)
        sel = (~foodn) & (~clutter) & (D <= k) & (h > 0.003) & np.isfinite(zp) & (dep > 0)
        if only_c2:
            sel &= f.confidence() >= 2
        z = dep.copy()
        z[sel] = zp[sel]
        z.astype("<f4").tofile(d / "depth" / f"{f.index:06d}.f32")
    return d


_cp = R.RM.carve_plan


def _carve_plan(mode, views, plane, centre, *a, **k):
    """sigma_hat / margin from the TABLE residual even when the support plane is raised (otherwise the raise itself inflates the margin)."""
    return _cp(mode, views, R.V.Plane(plane.normal, plane.d + R.PLANE["dz"]), centre, *a, **k)


R.RM.carve_plan = _carve_plan


def run(scan: str, tag: str) -> dict:
    """tag = <pose>_<edit>[_dz<mm>]: dz raises the support plane that carries the volume (R.PLANE patch of errbudget_real_run) and the omt target."""
    pose, edit = tag.split("_", 1)
    dz = 0.0
    if "_dz" in edit:
        edit, z = edit.split("_dz")
        dz = float(z) / 1000
    R.PLANE["dz"], R.PLANE["kw"] = dz, {}
    sd = edit_dir(scan, pose, edit, dz)
    r = R.RM._run(sd, nutrition=False, poses="refined" if pose == "ref" else "arkit", **STACK)
    items = {}
    for i in r["items"]:
        nm = IDS[scan].get(i["id"], i["name"])
        items[nm] = {"vol": i["volume_ml"], "raw": i.get("carve_raw_ml"), "model": i.get("carve_model_ml"), "hidden": i.get("hidden_ml"),
                     "fp_cm2": i["footprint_cm2"], "h_mm": i["height_mm"], "env": i["volume_envelope_ml"], "n_points": i["n_points"],
                     "err_pct": 100 * (i["volume_ml"] / GT[nm] - 1) if nm in GT else None}
    return {"items": items, "carve": r["support"].get("carve")}


if __name__ == "__main__":
    scan, out = sys.argv[1], Path(sys.argv[2])
    tags = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else [f"{p}_{e}" for p in ("raw", "ref") for e in ("base", "omt1", "omt2", "omt3", "omt4", "omt6", "omtall", "omtc3", "erode2")]
    res = json.loads(out.read_text()) if out.exists() else {}
    for tag in tags:
        if tag in res and "error" not in res[tag] and res[tag].get("items"):
            continue
        t = time.time()
        try:
            res[tag] = run(scan, tag)
        except Exception as e:                                           # noqa: BLE001
            import traceback; traceback.print_exc()
            res[tag] = {"error": repr(e)}
        res[tag]["sec"] = round(time.time() - t, 1)
        out.write_text(json.dumps(res, indent=1, default=float))
        print(tag, {k: round(v["vol"], 1) for k, v in res[tag].get("items", {}).items()}, (res[tag].get("carve") or {}).get("sigma_mm"), res[tag]["sec"], flush=True)
