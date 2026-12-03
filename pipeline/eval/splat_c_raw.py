"""splatfuse stage C, condition R: the RAW-FRAME SAM 3D input views of the plated study, built for the splatfuse DEV items.

    python -m eval.splat_c_raw --list LIST --stock ROOT --out VIEWS_DIR [--shard i --nshards n] [--limit N] [--only a,b]

`sam3d_real/build_views.py` (unchanged, called exactly as `eval.sam3d_plated_prep` of the old study called it: 3 views per item, camera elevation 15-85 deg, mask area >= 2500 px at 960 x 720,
not touching the border, neighbours allowed (`--nbr-px 1e9`), azimuth separation 40 / 25 / 12 deg, file key by item id) on a scratch scan directory with the GT instance masks (960 x 720) and the lift of the
stock rung-B run (`ROOT/stock/B/segbench/<scene>.lift.npz`, written by eval.splat_stock).  Raw ARKit poses, as the old study.  Output VIEWS_DIR/R__<scene>__i<id>__f<frame>.npz (+ picks).
Nothing is read from TEST scenes (the list is the DEV list).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def build(sd: Path, stock: Path, out: Path, work: Path, nviews: int = 3, cond: str = "R") -> dict:
    cl = work / f"{cond}_{sd.name}"
    shutil.rmtree(cl, ignore_errors=True)
    (cl / "masks").mkdir(parents=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if (sd / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    items = [{"id": int(k), "name": v["name"]} for k, v in inst.items() if int(k) < 252]
    z = np.load(stock / "stock/B/segbench" / f"{sd.name}.lift.npz")
    np.savez(cl / "lift.npz", xyz=z["xyz"], lift_label=z["lift_label"])
    rj = cl / "result_for_views.json"
    rj.write_text(json.dumps({"items": items}))
    tmp = work / f"views_{cond}_{sd.name}"
    shutil.rmtree(tmp, ignore_errors=True)
    sys.path.insert(0, str(HERE / "sam3d_real"))
    import build_views
    old = sys.argv
    sys.argv = ["build_views", str(cl), str(rj), str(tmp), "--n", str(nviews), "--elev", "15", "85", "--min-area", "2500", "--nbr-px", "1000000000", "--key-by-id"]
    try:
        build_views.main()
    finally:
        sys.argv = old
    out.mkdir(parents=True, exist_ok=True)
    got = {}
    for p in sorted(tmp.glob("*.npz")):
        i = int(p.stem.split("__i")[1].split("__f")[0])
        got.setdefault(i, []).append(p.stem.split("__f")[1])
        shutil.move(str(p), out / f"{cond}__{p.name.replace(f'{cond}_{sd.name}__', f'{sd.name}__', 1)}")
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"scene": sd.name, "n_items": len(items), "views": {str(k): v for k, v in got.items()}, "items_without_views": [it["id"] for it in items if it["id"] not in got]}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    work = a.work or (a.out / "_work")
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    lines = lines[a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        rec = a.out / f"R__{sd.name}.picks.json"
        if rec.exists():
            continue
        try:
            r = build(sd, a.stock, a.out, work)
            rec.write_text(json.dumps(r))
            print("ok", sd.name, {k: len(v) for k, v in r["views"].items()}, "no views:", r["items_without_views"], flush=True)
        except Exception:                                                                  # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
