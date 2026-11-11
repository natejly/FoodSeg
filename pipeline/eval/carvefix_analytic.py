"""Carve fixes on the 18 analytic shapes (sphere / cylinder / box / torus), rendered like errbudget_floor_render.

    python -m eval.carvefix_analytic OUT [--shard K --nshards N]

Per (shape, depth sigma 1 / 2 / 5 mm; the same noise draw for every variant): run_meal (auto, GT masks, oracle name, poses=arkit) as
default / A / B / C / AC / ABC (flags as eval.carvefix_real). Truth = exact volume of the rendered tessellation. One JSON per (shape, sigma).
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

from eval.errbudget_floor_render import analytic_shapes, tess_volume_ml
from eval.mf3d_to_scan import render_scan

SIGMAS = (0.001, 0.002, 0.005)
FLAGS = {"A": {"carve_view_stride": 1}, "B": {"carve_gate_centre": "food"}, "C": {"carve_shell_model": True}}   # + carve_legacy below: pinned, predates the carve-stack default change
VARS = {"default": {"carve_legacy": True}}
for combo in ("A", "B", "C", "AC", "ABC"):
    VARS[combo] = {"carve_legacy": True, **{k: v for ch in combo for k, v in FLAGS[ch].items()}}


def main() -> None:
    from foodscan.run_meal import run
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    (a.out / "res").mkdir(parents=True, exist_ok=True)
    (a.out / "tmp").mkdir(parents=True, exist_ok=True)
    for i, (key, mesh, _) in enumerate(analytic_shapes()):
        if i % a.nshards != a.shard:
            continue
        truth = tess_volume_ml(mesh)
        for sigma in SIGMAS:
            f = a.out / "res" / f"{key}_s{sigma * 1000:g}.json"
            if f.exists():
                continue
            t0 = time.time()
            tmp = Path(tempfile.mkdtemp(dir=a.out / "tmp"))
            res = {"key": key, "sigma_mm": sigma * 1000, "truth_ml": truth}
            try:
                render_scan(mesh, tmp, key, {"source": key}, "apple", np.random.default_rng(1000 + i), 960, sigma)
                sc = tmp / "orbit" / key
                shutil.rmtree(tmp / "top1", ignore_errors=True)
                for tag, kw in VARS.items():
                    r = run(sc, masks_dir=sc / "gt/masks", names=["apple"], nutrition=False, poses="arkit", volume="auto", **kw)
                    it = r["items"][0] if r.get("items") else {}
                    res[tag] = {"vol": it.get("volume_ml"), "raw": it.get("carve_raw_ml"), "carved": it.get("volume_carved_ml"),
                                "iface_cm2": it.get("carve_interface_cm2"), "env": it.get("volume_envelope_ml"),
                                "carve": (r.get("support") or {}).get("carve")}
            except Exception as e:                            # noqa: BLE001
                res["error"] = repr(e)
                res["tb"] = traceback.format_exc()[-800:]
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            res["seconds"] = round(time.time() - t0, 1)
            f.write_text(json.dumps(res))
            print(key, sigma, res.get("error", "ok"), res["seconds"], flush=True)


if __name__ == "__main__":
    main()
