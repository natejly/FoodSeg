"""Verifier-2 (cluster, stdlib): median APE of the scan jsons in each given run dir (<dir>/A/orbit/*.json) on the MF3D held-out watertight keys, truth mesh_vol and vol_gt.

    python3 verify2_dirmedian.py SCANROOT HELD_KEYS_FILE DIR [DIR ...]
"""
import json
import statistics
import sys
from pathlib import Path

root = Path(sys.argv[1])
held = set(open(sys.argv[2]).read().strip().split(","))
for d in sys.argv[3:]:
    e = {"mesh_vol": [], "vol_gt": []}
    n = 0
    for k in sorted(held):
        f = Path(d) / "A/orbit" / f"{k}.json"
        g = root / "orbit" / k / "gt.json"
        if not f.exists() or not g.exists():
            continue
        j = json.loads(f.read_text())
        its = [i for i in (j.get("result") or {}).get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
        gt = json.loads(g.read_text())
        if not its or "error" in j or not gt.get("watertight") or gt.get("bowl"):
            continue
        est = sum(i["volume_ml"] for i in its)
        n += 1
        for t in e:
            e[t].append(abs(100 * (est / gt[t] - 1)))
    print(d.split("cpsc4900_njl36/")[-1], "n", n, {t: round(statistics.median(v), 2) if v else None for t, v in e.items()})
