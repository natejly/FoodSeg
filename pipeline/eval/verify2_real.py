"""Verifier-2: the two real phone scans (4 items) through run_meal with F / P / L from the clean export, scratch dirs of symlinks under /tmp (read-only on data/).

    cd <export>/pipeline && OMP_NUM_THREADS=1 python -m eval.verify2_real OUT.json [--cfgs F,P,L]
GT (mass / handbook density, not measured volume): kiwi 90.5 mL, sweet potato 252 mL.  Item ids: 212836 {1: kiwi, 2: sweet potato}, 213105 {1: sweet potato, 2: kiwi}.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan import run_meal as RM  # noqa: E402

MAIN = Path("/Users/natejly/Desktop/Thesis")
SCANS, MASKS, WORK = MAIN / "data/scans", MAIN / "results/real_meals", Path("/tmp/v2/real")
GT = {"kiwi": 90.5, "sweet potato": 252.0}
IDS = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}
CFG = {"F": {}, "P": {"pose_refine": False, "support_local": False, "dish_surface": "off", "fuse_stride": 2, "fuse_min_conf": 2}, "L": {"carve_legacy": True}}


def main() -> None:
    out = Path(sys.argv[1])
    cfgs = (sys.argv[sys.argv.index("--cfgs") + 1] if "--cfgs" in sys.argv else "F,P,L").split(",")
    res = json.loads(out.read_text()) if out.exists() else {}
    for scan in IDS:
        for c in cfgs:
            tag = f"{c}_{scan}"
            if tag in res:
                continue
            d = WORK / tag
            d.mkdir(parents=True, exist_ok=True)
            for n in ("conf", "depth", "frames.jsonl", "meta.json", "rgb", "smooth_depth"):
                if not (d / n).is_symlink() and not (d / n).exists():
                    (d / n).symlink_to(SCANS / scan / n)
            if not (d / "masks").exists():
                (d / "masks").symlink_to(MASKS / scan / "masks")
            t = time.time()
            r = RM._run(d, nutrition=False, poses="arkit", **CFG[c])
            sec = time.time() - t
            items = {IDS[scan].get(i["id"], i["name"]): i["volume_ml"] for i in r["items"]}
            sup = r["support"]
            res[tag] = {"sec": sec, "vol": items, "signed_pct": {k: 100 * (v / GT[k] - 1) for k, v in items.items()},
                        "refine": ((sup.get("pose_correct") or {}).get("refine") or {}).get("mode"), "dish": (sup.get("dish_surface") or {}).get("status"),
                        "sl": [(i.get("support_local") or {}).get("status") for i in r["items"]], "stride": (sup.get("views") or {}).get("fuse_stride")}
            out.write_text(json.dumps(res, indent=1))
            print(tag, f"{sec:.0f}s", res[tag]["signed_pct"], flush=True)
    for c in cfgs:
        e = [abs(v) for s in IDS for v in res[f"{c}_{s}"]["signed_pct"].values()]
        print(c, "median APE over", len(e), "items:", round(float(np.median(e)), 2))


if __name__ == "__main__":
    main()
