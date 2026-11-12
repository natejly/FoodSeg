"""The two real phone scans through run_meal with merge=name (default) and merge=instance (scratch dirs of symlinks under /tmp, read-only on data/ and results/).

    cd pipeline && OMP_NUM_THREADS=1 python -m eval.merge_real OUT.json
GT (mass / handbook density): kiwi 90.5 mL, sweet potato 252 mL. Item ids: 212836 {1: kiwi, 2: sweet potato}, 213105 {1: sweet potato, 2: kiwi}.
The stored instances.json names every item "fruit" (the item names are applied by this harness only for the report).
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan import run_meal as RM  # noqa: E402

MAIN = Path("/Users/natejly/Desktop/Thesis")
SCANS, MASKS, WORK = MAIN / "data/scans", MAIN / "results/real_meals", Path("/tmp/p3real")
GT = {"kiwi": 90.5, "sweet potato": 252.0}
IDS = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}
CFG = {"name": {}, "instance": {"merge": "instance"}, "instance0": {"merge": "instance", "merge_co_min": 0.0}}


def main() -> None:
    out = Path(sys.argv[1])
    res = json.loads(out.read_text()) if out.exists() else {}
    for scan in IDS:
        for c, kw in CFG.items():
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
            r = RM._run(d, nutrition=False, poses="arkit", **kw)
            items = {IDS[scan].get(i["id"], i["name"]): i["volume_ml"] for i in r["items"]}
            res[tag] = {"sec": time.time() - t, "vol": items, "signed_pct": {k: 100 * (v / GT[k] - 1) for k, v in items.items() if k in GT},
                        "merge": (r["support"].get("merge") or {}), "n_items": len(r["items"])}
            out.write_text(json.dumps(res, indent=1))
            print(tag, f"{res[tag]['sec']:.0f}s", res[tag]["signed_pct"], res[tag]["merge"], flush=True)


if __name__ == "__main__":
    main()
