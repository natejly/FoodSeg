"""Driver: the unchanged foodscan volume stage with an alternative dish (support) surface, through run_meal's own `dish_fn` hook (foodscan is not edited).

    python -m eval.dishfit_run --list LIST --out ROOT --rungs B,P,NP --masks gt|sam [--dump SAMDUMP] --arm ARM[,ARM...] [--shard i --nshards n] [--limit k]

LIST lines `<set>\t<scan dir>` (as eval.volseg_run).  Output ROOT/<masks>_<arm>/<rung>/<set>/<scene>.json = eval.volseg_run.run_one result (same schema, so
eval.volseg_score reads it with `LABEL=<masks>_<arm>:<rung>:raw`), plus `dishfit`: {arm, dish info}.  Rungs as volseg_run: B shipped sensing, P GT poses, N clean depth, NP both.

arms (eval.dishfit_arms.ARMS):
  stock    the shipped dish handling (dish_surface 'flat' + revolution bowl); nothing changed, but the call is recorded: ROOT/dump/<masks>/<rung>/<scene>.npz holds the fused
           cloud, the lift labels, the table plane and the GT registration, which the diagnosis and the offline arm fits use (same inputs run_meal gives dish_fn)
  oracle   the TRUE inner dish surface (GT label 254, registered to the fused cloud) as the curved support under every item   [ceiling; analysis only]
  stockc   the stock fit, but handed over through dish_fn (always used as the curved surface; plates get no flat-median plane): control for the hook itself
  other    names in eval.dishfit_arms.ARMS (pre-declared in docs/DISH_SURFACE.md)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np


def dump_state(path: Path, pts, labels, plane, sd: Path) -> dict:
    from eval.dishfit_gt import register
    R, t, resid = register(pts, plane, sd)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, pts=pts.astype(np.float32), labels=labels.astype(np.int16), normal=plane.normal, d=np.array(plane.d), R=R, t=t, resid_mm=np.array(resid))
    return {"reg_resid_mm": resid, "n_pts": int(len(pts))}


def make_hook(arm: str, sd: Path, dump_path: Path, rec: dict):
    """-> (dish_fn or None, patcher or None).  dish_fn(pts, labels, plane) -> (f, info) is run_meal's python-only hook."""
    import foodscan.dish_surface as DSU

    if arm == "stock":
        orig = DSU.dish_surface

        def patched(pts, labels, plane, *a, **k):
            rec["dump"] = dump_state(dump_path, pts, labels, plane, sd)
            f, info = orig(pts, labels, plane, *a, **k)
            rec["stock_info"] = {k_: v for k_, v in info.items() if k_ != "f"}
            rec["stock_curved"] = bool(f is not None and info.get("curved"))
            return f, info
        DSU.dish_surface = patched
        return None, lambda: setattr(DSU, "dish_surface", orig)

    if arm == "oracle":
        def fn(pts, labels, plane):
            from eval.dishfit_gt import GtDish, register
            reg = register(pts, plane, sd)
            g = GtDish(sd, plane, reg)
            rec["dump"] = {"reg_resid_mm": reg[2]}
            return g, {"status": "ok", "curved": True, "model": "gt-envelope"}
        return fn, None

    if arm == "oracle_s":        # true dish SHAPE, vertically matched to the cloud's own dish surface (median offset over visible non-food dish points): removes registration / sensor offset
        def fn(pts, labels, plane):
            from scipy.spatial import cKDTree
            from eval.dishfit_gt import GtDish, register
            reg = register(pts, plane, sd)
            g = GtDish(sd, plane, reg)
            uv, h = plane.project_2d(pts), plane.height(pts)
            food = (labels > 0) & (labels < 252)
            ft = cKDTree(uv[food][:: max(int(food.sum()) // 4000, 1)])
            m = np.nonzero((~food) & (np.linalg.norm(uv - g.centre, axis=1) < 0.9 * g.r_rim) & (h > 0.002))[0]
            m = m[ft.query(uv[m])[0] > 0.006]
            e = h[m] - g(uv[m])
            e = e[np.abs(e) < 0.015]
            off = float(np.median(e)) if len(e) > 200 else 0.0
            rec["dump"] = {"reg_resid_mm": reg[2], "sensed_offset_mm": 1e3 * off, "n_off": int(len(e))}
            return (lambda q: g(q) + off), {"status": "ok", "curved": True, "model": "gt-envelope+sensed-offset"}
        return fn, None

    if arm == "stockc":
        def fn(pts, labels, plane):
            f, info = DSU.dish_surface(pts, labels, plane)
            rec["stock_info"] = {k_: v for k_, v in info.items() if k_ != "f"}
            if f is None:
                return (lambda q: np.zeros(len(q))), {**info, "curved": True}
            return f, {**info, "curved": True}
        return fn, None

    from eval.dishfit_arms import make_arm
    return make_arm(arm, rec), None


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B")
    ap.add_argument("--masks", default="gt", choices=["gt", "sam"])
    ap.add_argument("--dump", type=Path, help="SAM 3 dump dir (masks=sam)")
    ap.add_argument("--arm", required=True)
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    from eval import volseg_run as V
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for arm in a.arm.split(","):
        tag = f"{a.masks}_{arm}"
        for sset, d in lines:
            sd = Path(d)
            for rung in a.rungs.split(","):
                f = a.out / tag / rung / sset / f"{sd.name}.json"
                if f.exists() and "error" not in json.loads(f.read_text()):
                    continue
                f.parent.mkdir(parents=True, exist_ok=True)
                rec: dict = {}
                restore = None
                try:
                    fn, restore = make_hook(arm, sd, a.out / "dump" / a.masks / rung / f"{sd.name}.npz", rec)
                    kw = {"dish_fn": fn} if fn is not None else {}
                    if a.masks == "sam" and a.dump is None:
                        raise SystemExit("--dump needed for masks=sam")
                    res = V.run_one(sd, sset, rung, a.masks, a.dump, a.out, tag, kw, a.ckpt, None, "sam", 3.0)
                    res["kw"] = {"arm": arm}
                    res["dishfit"] = {"arm": arm, **rec}
                except Exception as e:                                                         # noqa: BLE001
                    res = {"scene": sd.name, "set": sset, "rung": rung, "masks": a.masks, "tag": tag, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
                finally:
                    if restore:
                        restore()
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps(res, default=float))
                os.replace(tmp, f)
                print(sset, sd.name, tag, rung, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)


if __name__ == "__main__":
    main()
