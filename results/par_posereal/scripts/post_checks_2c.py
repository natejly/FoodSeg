"""Stage 2c: checks after the final aggregation (read-only).

    python -I post_checks_2c.py OLD_RESULTS_DIR NEW_RESULTS_DIR

1. every file that depends on tier 1 / 1b only (twins.md, twins.json, sigma.md, sigma.json, dual.md, dual.json) is byte-identical to the Look-1 copy (summary.json: compared as parsed JSON, the key order of a counter may differ);
2. every row of the old items.csv is in the new items.csv (the tier-1 and tier-1b tags are unchanged), and the new tags are listed with their item and scene counts;
3. summary.json: missing_or_errors, gates, g1, expected scenes; per arm the conditions present, the scenes dropped from a comparison."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def main() -> int:
    old, new = Path(sys.argv[1]), Path(sys.argv[2])
    bad = 0
    for name in ("twins.md", "twins.json", "sigma.md", "sigma.json", "dual.md", "dual.json"):
        same = (old / name).read_bytes() == (new / name).read_bytes()
        print(f"{name}: {'byte-identical' if same else 'DIFFERENT'}")
        bad += not same
    so, sn = json.loads((old / "summary.json").read_text()), json.loads((new / "summary.json").read_text())
    print("summary.json: gates equal:", so["gates"] == sn["gates"], "; g1 equal:", so["g1"] == sn["g1"], "; expected scenes equal:", so["expected_scenes"] == sn["expected_scenes"])
    for a in so["arms"]:
        for c, x in so["arms"][a]["conditions"].items():                    # a tier-1 condition must read the same in the final summary
            y = sn["arms"][a]["conditions"].get(c)
            if y != x:
                print(f"  tier-1 condition {a} {c}: summary.json entry DIFFERS")
                bad += 1
    rows_old = {tuple(r) for r in csv.reader(open(old / "items.csv", newline=""))}
    rows_new = [tuple(r) for r in csv.reader(open(new / "items.csv", newline=""))]
    missing = rows_old - set(rows_new)
    print(f"items.csv: old rows {len(rows_old)}, new rows {len(rows_new)}, old rows missing in the new file: {len(missing)}")
    bad += bool(missing)
    cnt: dict = defaultdict(Counter)
    scenes: dict = defaultdict(set)
    for r in rows_new[1:]:
        cnt[r[0]][r[1]] += 1
        scenes[r[0]].add(r[2])
    new_tags = sorted({r[0] for r in rows_new[1:]} - {r[0] for r in rows_old if r[0] != "tag"})
    print("new tags (items / scenes at rung B):", ", ".join(f"{t} {cnt[t]['B']}/{len(scenes[t])}" for t in new_tags))
    print("missing_or_errors:", sn.get("missing_or_errors"))
    for a, r in sn["arms"].items():
        drop = {c: len(x.get("dropped_scenes", [])) for c, x in r["conditions"].items() if x.get("dropped_scenes")}
        print(f"{a}: label {r['label']}; conditions present {r['conditions_present']}; missing scenes {r['missing_scenes']}; scenes dropped from a comparison {drop or 'none'}")
        print(f"   flags {r['flags']}; alt labels {r.get('alt_labels')}; non_monotone {r.get('non_monotone')}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
