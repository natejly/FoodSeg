"""Carving parameter sweep on the MF3D run-A scans: one fuse per scan, carved volume for a grid of (margin, min_votes).

    python -m eval.mf3d_geom_sweep SCANS OUT [--shard K --nshards N]

OUT/<variant>/<key>.json: {envelope: [mL per item], carved: {"m4_k2": [mL per item], ...}, nocap_m4_k2: ...}. The analysis
(mf3d_geom_select.py) picks the setting on a dev half of the CATEGORIES and reports the other half, so the 299 objects are
never both the tuning and the reporting set.
"""
from __future__ import annotations

import argparse
import functools
import json
from pathlib import Path

GRID = [(m, k) for m in (0.002, 0.003, 0.004, 0.006) for k in (1, 2, 3)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    from eval.mf3d_e2e_run import oracle_name
    from foodscan import run_meal as RM
    orig = RM.carve_item_volume
    calls: list[dict] = []

    def rec(*args, **kw):
        row = {f"m{m * 1000:.0f}_k{k}": orig(*args, margin=m, min_votes=k, **kw)[0] for m, k in GRID}
        row["nocap_m4_k2"] = orig(*args, cap_to_surface=False, **kw)[0]
        calls.append(row)
        return orig(*args, **kw)
    RM.carve_item_volume = rec
    keys = sorted(p.parent.name for p in (a.scans / "orbit").glob("*/gt.json"))
    todo = [(v, k) for k in keys for v in ("orbit", "top1")]
    for i, (variant, key) in enumerate(todo):
        dst = a.out / variant / f"{key}.json"
        if i % a.nshards != a.shard or dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        scan = a.scans / variant / key
        gt = json.loads((scan / "gt.json").read_text())
        calls.clear()
        try:
            r = RM.run(scan, masks_dir=scan / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume="carve", carve_legacy=True)
            out = {"key": key, "variant": variant, "envelope": [i["volume_envelope_ml"] for i in r["items"]],
                   "carved": {k: [c[k] for c in calls] for k in (calls[0] if calls else {})}}
        except Exception as e:  # noqa: BLE001
            out = {"key": key, "variant": variant, "error": repr(e)}
        dst.write_text(json.dumps(out))
        print(variant, key, "err" if "error" in out else "ok", flush=True)


if __name__ == "__main__":
    main()
