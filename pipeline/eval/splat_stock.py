"""splatfuse: the STOCK volume stage (GT masks, oracle names, learned correction OFF) with everything stage C needs saved next to the budget rows.

    python -m eval.splat_stock --list LIST --out ROOT --rungs B,NP [--tag stock] [--shard i --nshards n] [--limit N]

It is `eval.surfbias_run` (same code, same rows: `<scene>.json` = budget rows with hidden / far / hidden_model / v_final / gt) plus, per scene and rung,
  <scene>.caps.npz    the carve survivors of every carve-path item (keep / cand / columns / plane basis / support height field),
  <scene>.lift.npz    the run's own lift (`xyz`, `lift_label`: item ids, 253 clutter / 254 container, 0 table) as `volseg_run` leaves it,
  <scene>.cloud.npz   the fused LiDAR cloud of the run (`xyz`, `label` = the lift label of every point: GT item id, 0 = none, container / clutter classes), the support plane (n, d),
which stage C uses to select the item's Gaussians, align SAM 3D shapes to the observed item points and evaluate the unseen-volume estimate on the very survivors the stock volume used.
Nothing in foodscan is edited (the capture wraps module-level names exactly as surfbias_run does).
"""
from __future__ import annotations

import argparse
import json
import os
import traceback
from pathlib import Path

import numpy as np

from eval import surfbias_run as SR

LAST: dict = {}
_orig_install = SR.install_capture


def _install(rec: dict):
    LAST["rec"] = rec
    return _orig_install(rec)


SR.install_capture = _install

# keep the run's own lift.npz (xyz, lift_label with the container / clutter classes): volseg_run.run_one deletes its work dir at the end
import shutil as _shutil                                # noqa: E402
from eval import volseg_run as _V                       # noqa: E402


class _Shim:
    def __getattr__(self, k):
        return getattr(_shutil, k)

    @staticmethod
    def rmtree(path, *a, **k):
        lp = Path(path) / "lift.npz"
        if lp.exists() and LAST.get("lift_dst") is not None:
            _shutil.copyfile(lp, LAST["lift_dst"])
        return _shutil.rmtree(path, *a, **k)


_V.shutil = _Shim()


def save_cloud(path: Path, rec: dict) -> None:
    cloud = rec.get("cloud")
    if cloud is None:
        return
    pts, labels, plane = cloud
    np.savez_compressed(path, xyz=np.asarray(pts, np.float32), label=np.asarray(labels, np.int16), n=np.asarray(plane.normal, float), d=float(plane.d))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B,NP")
    ap.add_argument("--tag", default="stock")
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    kw = json.loads(a.kw)
    jit = dict(SR.JITTER)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    lines = lines[a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        for rung in a.rungs.split(","):
            f = a.out / a.tag / rung / sset / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            LAST.clear()
            LAST["lift_dst"] = f.with_name(f"{sd.name}.lift.npz")
            try:
                res = SR.run_scene(sd, sset, rung, a.out, a.tag, kw, True, jit, "stock")
                rec = LAST.get("rec", {})
                save_cloud(f.with_name(f"{sd.name}.cloud.npz"), rec)
            except Exception as e:                                                             # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "rung": rung, "tag": a.tag, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(res, default=float))
            os.replace(tmp, f)
            print(sset, sd.name, a.tag, rung, "ERROR " + res["error"] if "error" in res else f"ok items={len(res['items'])} skipped={len(res['skipped'])}", flush=True)


if __name__ == "__main__":
    main()
