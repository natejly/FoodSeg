"""Stage 2c scratch: which items does a tag lack compared with the G tag of its arm (items.csv, rung B), and what do the run jsons say about them (field `skipped`).
    python -I missing_items_2c.py ITEMS.csv RUNS_OUT_DIR"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

items = defaultdict(set)
with open(sys.argv[1], newline="") as f:
    for r in csv.DictReader(f):
        if r["rung"] == "B":
            items[r["tag"]].add((r["scene"], int(r["id"])))
runs = Path(sys.argv[2])
for arm in ("T0", "T2", "T6s", "T6"):
    ref = items[f"{arm}__G"]
    for t in sorted(t for t in items if t.startswith(arm + "__")):
        miss = sorted(ref - items[t])
        extra = sorted(items[t] - ref)
        if miss or extra:
            why = set()
            for sc in sorted({m[0] for m in miss}):
                p = runs / t / "B" / t / f"{sc}.json"
                if p.exists():
                    z = json.loads(p.read_text())
                    why.add(json.dumps(z.get("skipped"))[:200])
            print(f"{t}: {len(items[t])} items; missing vs G: {miss}; extra vs G: {extra}; run json `skipped`: {sorted(why)}")
