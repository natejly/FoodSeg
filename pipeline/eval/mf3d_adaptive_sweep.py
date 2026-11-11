"""Adaptive carving-margin sweep on the noise-condition scans (eval.mf3d_noise_render): one fuse per scan, carved volume
for a grid of fixed margins and of adaptive rules margin = max(floor, c x sigma_hat).

    python -m eval.mf3d_adaptive_sweep SCANS OUT [--shard K --nshards N]       SCANS/<cond>/orbit/<key>

OUT/<cond>/orbit/<key>.json: {sigma_mm (per-ray table residual), sigma_cloud_mm (fused-cloud plane residual), envelope: [mL per
item], carved: {cfg: [mL per item]}, margin_mm: {cfg: mm}}. Analysis: eval.mf3d_adaptive_report (dev categories pick, held-out report).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CS = (1.0, 1.25, 1.5, 1.75, 2.0)
FLOORS = (1.0, 2.0)
KMIN = (1, 2)
VFS = (0.0, 0.05, 0.1)
FIXED = (1.0, 2.0, 3.0, 4.0, 6.0, 8.0)
# a neighbourhood test (nbhd) was swept in sweep_v1_nbhd and dropped: it fattens the hull by ~1 px, +25 % bias at every sigma


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--conds", default="s1,s2,s3,s4,ipad,arc90,arc150,arc210")
    a = ap.parse_args()
    from eval.mf3d_e2e_run import oracle_name
    from foodscan import run_meal as RM
    from foodscan import volume as V
    orig, orig_plan, orig_fit = RM.carve_item_volume, RM.carve_plan, RM.fit_support_plane_info
    cap: dict = {}
    calls: list[dict] = []

    def fit(pts, *args, **kw):
        plane, info = orig_fit(pts, *args, **kw)
        h = plane.height(pts)
        h = h[np.abs(h) < 0.01]
        cap["sigma_cloud_mm"] = float(1.4826 * np.median(np.abs(h)) * 1000)
        return plane, info

    def plan(mode, views, *args, **kw):
        out = orig_plan(mode, views, *args, **kw)
        cap["sigma_mm"] = out[2]["sigma_mm"]
        cap["n_views"] = len(views)
        return out

    def rec(item_pts, plane, views, owner=None, item_id=None, **kw):
        sig = None if cap["sigma_mm"] is None else cap["sigma_mm"] / 1000
        cache, row, marg = {}, {}, {}

        def vol(m, k):
            if (round(m, 6), k) not in cache:
                cache[(round(m, 6), k)] = orig(item_pts, plane, views, owner, item_id, margin=m, min_votes=k, vote_frac=0.0)[0]
            return cache[(round(m, 6), k)]
        for m in FIXED:
            for k in (1, 2):
                row[f"fix_m{m:g}_k{k}"] = vol(m / 1000, k)
        for c in CS:
            for fl in FLOORS:
                m = V.carve_margin(sig, c, fl)
                for km in KMIN:
                    for vf in VFS:
                        name = f"ad_c{c:g}_f{fl:g}_k{km}_v{vf:g}"
                        row[name], marg[name] = vol(m, max(km, int(np.ceil(vf * len(views))))), m * 1000
        calls.append({"row": row, "margin": marg})
        return orig(item_pts, plane, views, owner, item_id, **kw)
    RM.carve_item_volume, RM.carve_plan, RM.fit_support_plane_info = rec, plan, fit
    todo = []
    for cond in a.conds.split(","):
        for p in sorted((a.scans / cond / "orbit").glob("*/gt.json")):
            todo.append((cond, p.parent.name))
    for i, (cond, key) in enumerate(todo):
        dst = a.out / cond / "orbit" / f"{key}.json"
        if i % a.nshards != a.shard or dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        scan = a.scans / cond / "orbit" / key
        gt = json.loads((scan / "gt.json").read_text())
        calls.clear()
        cap.clear()
        try:
            r = RM.run(scan, masks_dir=scan / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume="carve", carve_legacy=True)
            out = {"key": key, "cond": cond, "sigma_mm": cap.get("sigma_mm"), "sigma_cloud_mm": cap.get("sigma_cloud_mm"),
                   "envelope": [it["volume_envelope_ml"] for it in r["items"]],
                   "carved": {k: [c["row"][k] for c in calls] for k in (calls[0]["row"] if calls else {})},
                   "margin_mm": calls[0]["margin"] if calls else {}}
        except Exception as e:                      # noqa: BLE001
            out = {"key": key, "cond": cond, "error": repr(e)}
        dst.write_text(json.dumps(out))
        print(f"{cond}/{key}: {'ERR ' + out['error'] if 'error' in out else 'sigma %.2f mm' % (out['sigma_mm'] or -1)}", flush=True)


if __name__ == "__main__":
    main()
