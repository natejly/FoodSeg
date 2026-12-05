"""voldial_real_f7: the four real item-scan cells (two weighed real scans: kiwi and sweet potato) with the F7 silhouette-vote volumes (docs/VOL_DIAL.md A7 item 8: C4 and C5 are run on the real cells for the first time).

The run is `eval.voldial_run.run_real_one` (the stored SAM 3 masks given up front, merge by name, all frames; mode auto = the stock gate, carve = forced) with the F7 hull run of `eval.voldial_hull` installed around it exactly as
`eval.voldial_run._one_run` installs it for a cell (installed, the run, restored, then `compute`).  This file is a wrapper OUTSIDE the deployed tree: no run-path file is edited.  It writes, per scan and mode, the same
JSON as `eval.voldial_run real` plus an `f7` entry per item (the raw H volumes `vol` of the settings of the spec and the carve call's own fields) and `hull_info`.

  python -u voldial_real_f7.py --scan $P/geom_real/scans/20261017_212836_scan --masks-from $P/geom_real/masks --knobs KNOBS.json --out OUT_DIR [--hull SPEC] [--knob stock]

Runs on the cluster login-free CPU node (needs open3d); `tools.voldial_test_real` turns the output into the table of every arm on the real cells.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path


def run_one(scan: Path, mode: str, masks_from: Path, knob: str, knobs_defs: dict, work_root: Path, hull_cfg: dict) -> dict:
    from eval import realcheck_run as RR
    from eval import szp_run as SZ
    from eval import voldial_hull as HU
    from eval import voldial_knobs as K
    from eval import voldial_run as VR
    from eval.corrfit_dual_real import ITEM_KEYS
    from foodscan.run_meal import run
    resolved = K.resolve(knobs_defs[knob], "real", "B")
    N = sum(1 for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip())
    pos = RR.subset_positions(N, None, 0, 4)
    work = work_root / f"{scan.name}__nall_p0_{mode}__{knob}"
    msrc = masks_from / scan.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(scan, msrc, work, pos)
    hrun = HU.HullRun(hull_cfg)
    hrestore = hrun.install()
    t0 = time.time()
    try:
        with SZ.captures(), K.applied(resolved, "real", "B", "masks_first") as kw:
            r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode, **kw)
    finally:
        hrestore()
        shutil.rmtree(work, ignore_errors=True)
    hrun.compute(r)
    c = ((r.get("support") or {}).get("carve")) or {}
    return {"scan": scan.name, "n": "all", "phase": 0, "mode": mode, "knob": knob, "knobs": resolved, "knob_hash": K.knob_hash(resolved), "harness": VR.HARNESS, "n_frames": len(idx),
            "seconds": round(time.time() - t0, 1), "hull": hull_cfg, "hull_info": {"seconds": getattr(hrun, "seconds", None), "error": getattr(hrun, "error", None)},
            "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "items": [{"name": it["name"], "id": it["id"], **{k: it.get(k) for k in ITEM_KEYS + SZ.CAPTURE_KEYS}, "f7": HU.f7_row(hrun, it["id"])} for it in r.get("items", [])], "pipeline_version": r.get("pipeline_version")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", type=Path, required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--knobs", type=Path, required=True)
    ap.add_argument("--knob", default="stock")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=Path("/tmp/vd_real_f7_work"))
    ap.add_argument("--hull", default=None, help="the F7 spec: a JSON object or the path of a JSON file (d, m, variants, free, budget); default = the restricted spec of the TEST batches")
    a = ap.parse_args(argv)
    from eval import voldial_hull as HU
    from eval import voldial_run as VR
    spec = a.hull or json.dumps({"d": [2, 8], "m": [1, 8], "variants": ["on_carve", "only"], "free": False, "budget": False})
    hull_cfg = HU.load_cfg(spec)
    knobs = VR.load_knobs(a.knobs)
    a.out.mkdir(parents=True, exist_ok=True)
    rc = 0
    for mode in ("auto", "carve"):
        f = a.out / f"{a.scan.name}__nall_p0_{mode}__{a.knob}.json"
        if f.exists():
            continue
        try:
            r = run_one(a.scan, mode, a.masks_from, a.knob, knobs, a.work, hull_cfg)
        except Exception as e:                                                                # noqa: BLE001
            r = {"scan": a.scan.name, "n": "all", "phase": 0, "mode": mode, "knob": a.knob, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
            rc = 1
        f.write_text(json.dumps(r, indent=1, default=str))
        print(a.scan.name, mode, a.knob, r.get("gate"), [(i["name"], round(i["volume_ml"], 3)) for i in r.get("items", [])], flush=True)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
