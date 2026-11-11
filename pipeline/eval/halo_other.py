"""Other real captures in data/scans (no masks, no volume GT): default new carve stack, no-mask fallback (cluster nearest the orbit look-at point).

  OMP_NUM_THREADS=1 python -m eval.halo_other SCAN NAMES OUT.json        e.g. 20261017_202343_scan kiwi    (from pipeline/; EB_WORK=/tmp/halo/work)

These are kiwis (maybe the same fruit as the GT scans, UNVERIFIED) on the bare table or a plate. Reference value only: the 20261017_2128/2131 kiwi is 90.5 mL (mass 95 g / 1.05).
Variants: arkit (auto poses = the pipeline default: ARKit, or the depth-odometry refinement when the scan is a runaway) and pose-refine (no masks -> depth-only refinement).
Scratch dirs under EB_WORK, symlinks only; the odometry cache is written into the scratch dir, never under data/.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("EB_WORK", "/tmp/halo/work")
from eval import errbudget_real_run as R  # noqa: E402

STACK = {"carve_shell_model": True, "carve_view_stride": 1, "carve_hidden_model": "frac"}
VARS = {"default": {}, "stack": STACK,
        "stack_refine": {**STACK, "pose_refine": True, "pose_refine_kw": {"raw": True, "stride": 2, "win": 5, "w_obj": 1.0}}}


def scratch(scan: str) -> Path:
    d = R.WORK / f"{scan}_nomask"
    d.mkdir(parents=True, exist_ok=True)
    for n in ("conf", "depth", "frames.jsonl", "meta.json", "rgb", "smooth_depth"):
        t = d / n
        if not t.exists() and not t.is_symlink():
            t.symlink_to(R.SCANS / scan / n)
    return d


if __name__ == "__main__":
    scan, names, out = sys.argv[1], sys.argv[2].split(","), Path(sys.argv[3])
    res = json.loads(out.read_text()) if out.exists() else {}
    for tag, kw in VARS.items():
        if tag in res and res[tag].get("items"):
            continue
        t = time.time()
        R.PLANE["dz"], R.PLANE["kw"] = 0.0, {}
        try:
            r = R.RM._run(scratch(scan), nutrition=False, names=names, **kw)
            res[tag] = {"items": [{"name": i["name"], "vol": i["volume_ml"], "raw": i.get("carve_raw_ml"), "env": i["volume_envelope_ml"], "fp_cm2": i["footprint_cm2"],
                                   "h_mm": i["height_mm"], "n_points": i["n_points"]} for i in r["items"]],
                        "carve": r["support"].get("carve"), "pose": r["support"].get("pose_correct"), "poses": r.get("frames")}
        except Exception as e:                                           # noqa: BLE001
            import traceback; traceback.print_exc()
            res[tag] = {"error": repr(e)}
        res[tag]["sec"] = round(time.time() - t, 1)
        out.write_text(json.dumps(res, indent=1, default=float))
        print(scan, tag, [(i["name"], round(i["vol"], 1), i["fp_cm2"], i["h_mm"]) for i in res[tag].get("items", [])], (res[tag].get("carve") or {}).get("why"), res[tag]["sec"], flush=True)
