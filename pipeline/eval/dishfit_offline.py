"""Offline dish-surface height error of arms against the true dish, on the stock dumps (the exact inputs run_meal hands to `dish_fn`), no pipeline run.

    python -m eval.dishfit_offline --dump DIR --rung B --lists LIST --scan-root DIR --arms stock,a,b,c,... --out rows.json [--nproc 8]

Per scene and arm: the support under every item footprint as run_meal would integrate against it (`effective_support`: curved arms pointwise, the stock plate fit as the
flat median under the item) minus the true inner dish (mm; > 0 = support too high), mean signed / mean abs per item.  `stock` = foodscan's own `dish_surface`
(+ the per-item ring dz of the run when the dish fit declines is NOT modelled here: no run JSON is read, the decline reads as the table plane).  Arms are
eval.dishfit_arms names; `oracle_s` is not available offline.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from eval import dishfit_gt as G


def one(args):
    dump, rung, masks, sset, sd, arms = args
    sd = Path(sd)
    sc = sd.name
    out = {"scene": sc, "set": sset, "rows": []}
    try:
        import foodscan.dish_surface as DSU
        from eval import dishfit_arms as A
        from foodscan.volume import Plane
        z = np.load(Path(dump) / "dump" / masks / rung / f"{sc}.npz")
        pts, lab = z["pts"].astype(float), z["labels"].astype(int)
        plane, reg = Plane(z["normal"], float(z["d"])), (z["R"], z["t"])
        gt = G.GtDish(sd, plane, reg)
        gj = json.loads((sd / "gt.json").read_text())
        out["kind"] = gj["container"]["kind"]
        uv, h = plane.project_2d(pts), plane.height(pts)
        ids = [int(i) for i in np.unique(lab[(lab > 0) & (lab < 252)]) if (lab == i).sum() >= 50]
        fps = {i: G.footprint(uv[lab == i][h[lab == i] > 0.001])[0] for i in ids}
        gts = {i: gt(q) for i, q in fps.items()}
        for arm in arms:
            if arm == "stock":
                fs, info = DSU.dish_surface(pts, lab, plane)
                curved = bool(fs is not None and info.get("curved"))
                f = fs if fs is not None else (lambda q: np.zeros(len(q)))
                ainfo = {"model": info.get("model", info.get("status"))}
            else:
                rec: dict = {}
                f, info = A.make_arm(arm, rec)(pts, lab, plane)
                curved = True
                ainfo = {k: v for k, v in info.items() if k in ("model", "fallback", "floor_mm", "q", "rim_r_mm", "arc")}
            for i in ids:
                es = G.effective_support(f, curved, fps[i])
                e = 1e3 * (es - gts[i])
                out["rows"].append({"arm": arm, "id": i, "err_mean_mm": float(e.mean()), "err_abs_mm": float(np.abs(e).mean()), "n": int(len(e)), "info": ainfo})
    except Exception as ex:                                                              # noqa: BLE001
        import traceback
        out["error"] = repr(ex) + traceback.format_exc()[-600:]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True, help="run root holding dump/<masks>/<rung>/<scene>.npz")
    ap.add_argument("--rung", default="B")
    ap.add_argument("--masks", default="gt")
    ap.add_argument("--lists", type=Path, required=True)
    ap.add_argument("--scan-root", type=Path, required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--nproc", type=int, default=6)
    a = ap.parse_args(argv)
    L = [ln.split("\t") for ln in a.lists.read_text().splitlines() if ln.strip()]
    jobs = [(a.dump, a.rung, a.masks, s, a.scan_root / Path(d).name, a.arms.split(",")) for s, d in L]
    with ProcessPoolExecutor(a.nproc) as ex:
        res = list(ex.map(one, jobs))
    a.out.write_text(json.dumps(res, default=float))
    print(sum("error" not in r for r in res), "scenes ok;", [(r["scene"], r["error"][:100]) for r in res if "error" in r][:3])


if __name__ == "__main__":
    main()
