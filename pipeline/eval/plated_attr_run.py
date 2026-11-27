"""Attribution of the plated-scene gap between run_meal and the error-budget harness: one harness quantity at a time substituted INTO run_meal.

    python -m eval.plated_attr_run SCENE_DIR [...] --out ROOT --ckpt model.pt [--variants B,A,...]

Needs the cluster attribution copy of foodscan/run_meal.py (reads env ATTR = comma list of oracle tokens, ATTR_SD = the scene's source dir):
  gtdish  GT dish top envelope as support (prism, footprint, carve plane at the dish height under the item)  [harness]
  nomerge labels.merge_contiguous off          gtlab  per-point GT label (nearest GT surface point <= 4 mm), no merge
  sauce   topping-kind items V = observed footprint (3 mm cells) x 8.189 mm
Run kwargs: amodal_fill=ckpt (D), fuse_min_conf=1 (E: fuse + carve views confidence >= 1 as the harness), carve_hidden_model="none" (H: harness has no hidden 'frac').
Output ROOT/<variant>/<scene>.json = {scene, seconds, items:[{id,gt_id,name,volume_ml,volume_envelope_ml,n_points,kind}], dropped, merge, lift_counts}.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval.errbudget_synth_runmeal import setup

VARIANTS = {   # name: (ATTR tokens, run kwargs)
    "B": ("", {}),
    "X": ("dump", {}),    # baseline run that also writes scans/<scene>/cache.npz (fused cloud, labels, plane, GT registration) for offline dish-model development
    "A": ("gtdish", {}), "M": ("nomerge", {}), "G": ("gtlab", {}), "S": ("sauce", {}),
    "D": ("", {"amodal_fill": "CKPT"}), "E": ("", {"fuse_min_conf": 1}), "H": ("", {"carve_hidden_model": "none"}),
    "AM": ("gtdish,nomerge", {}), "AG": ("gtdish,gtlab", {}),
    "ALLM": ("gtdish,nomerge,sauce", {"amodal_fill": "CKPT", "fuse_min_conf": 1, "carve_hidden_model": "none"}),
    "ALLG": ("gtdish,gtlab,sauce", {"amodal_fill": "CKPT", "fuse_min_conf": 1, "carve_hidden_model": "none"}),
}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--variants", default=",".join(VARIANTS))
    a = ap.parse_args(argv)
    for sd in a.scenes:
        cl = a.out / "scans" / sd.name
        setup(sd, cl)
        for v in a.variants.split(","):
            f = a.out / v / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            tok, kw = VARIANTS[v]
            os.environ["ATTR"], os.environ["ATTR_SD"] = tok, str(sd)
            import importlib

            import foodscan.run_meal as RM
            importlib.reload(RM)                      # ORA is read at import
            kw = {k: (str(a.ckpt) if x == "CKPT" else x) for k, x in kw.items()}
            t = time.time()
            try:
                r = RM.run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", volume="auto", **kw)
                z = np.load(cl / "lift.npz")
                lc = {int(k): int(c) for k, c in zip(*np.unique(z["lift_label"], return_counts=True))}
                sup = r.get("support") or {}
                items = [{"id": it["id"], "gt_id": it["id"], "name": it["name"], "volume_ml": it.get("volume_ml"), "volume_envelope_ml": it.get("volume_envelope_ml"),
                          "n_points": it.get("n_points"), "kind": it.get("kind"), "height_mm": it.get("height_mm"), "footprint_cm2": it.get("footprint_cm2"),
                          "support_local": it.get("support_local")} for it in r.get("items", [])]
                res = {"scene": sd.name, "seconds": round(time.time() - t, 1), "items": items, "dropped": r.get("dropped_items"), "merge": (sup.get("merge") or {}),
                       "lift_counts": lc, "dish_surface": sup.get("dish_surface"), "refine": (sup.get("pose_correct") or {}).get("refine"), "views": sup.get("views")}
            except Exception as e:                                                         # noqa: BLE001
                res = {"scene": sd.name, "error": repr(e), "tb": traceback.format_exc()[-800:]}
            f.write_text(json.dumps(res, default=float))
            print(sd.name, v, "ERROR" if "error" in res else f"ok {res['seconds']}s", flush=True)
        shutil.rmtree(cl / "masks" / "raw", ignore_errors=True)


if __name__ == "__main__":
    main()
