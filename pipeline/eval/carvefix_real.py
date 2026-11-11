"""Carve fixes (A all views, B food-centred gate, C derived shell model) on a real scan, plus table-plane raises.

  EB_SCANS=<dir with scans> EB_WORK=<tmp dir> python pipeline/eval/carvefix_real.py SCAN OUT.json
Reuses eval.errbudget_real_run (temp scan dirs of symlinks; masks read-only). Items are scored against GT = kiwi 90.5, sweet potato 252 mL.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import errbudget_real_run as R  # noqa: E402

FLAGS = {"A": {"carve_view_stride": 1}, "B": {"carve_gate_centre": "food"}, "C": {"carve_shell_model": True}}   # + carve_legacy below: pinned, predates the carve-stack default change
VARS = {"default": {"carve_legacy": True}}
for combo in ("A", "B", "C", "AC", "ABC"):
    VARS[combo] = {"carve_legacy": True, **{k: v for ch in combo for k, v in FLAGS[ch].items()}}


def run(scan: str, dz: float, kw: dict) -> dict:
    R.PLANE["dz"], R.PLANE["kw"] = dz, {}
    r = R.RM._run(R.scan_dir_for(scan, 0), nutrition=False, **kw)
    return {"items": [{"id": i["id"], "name": i["name"], "vol": i["volume_ml"], "env": i["volume_envelope_ml"], "raw": i.get("carve_raw_ml")}
                      for i in r["items"]], "carve": r["support"].get("carve")}


if __name__ == "__main__":
    scan, out = sys.argv[1], Path(sys.argv[2])
    res = json.loads(out.read_text()) if out.exists() else {}
    for dz in (0.0, 0.002, -0.002, 0.001):
        for tag, kw in VARS.items():
            name = f"{tag}@dz{dz * 1000:+g}"
            if name in res:
                continue
            t = time.time()
            res[name] = run(scan, dz, kw)
            res[name]["sec"] = round(time.time() - t, 1)
            out.write_text(json.dumps(res, indent=1))
            print(name, [(i["name"], round(i["vol"], 1)) for i in res[name]["items"]], (res[name]["carve"] or {}).get("why"), res[name]["sec"], flush=True)
