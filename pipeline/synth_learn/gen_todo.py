"""List finished, leakage-clean generated scenes not yet extracted.
    python gen_todo.py SCRATCH_MAIN FEATS_ROOT FOLD      (needs synth_learn on PYTHONPATH)
Finished = scans/<sid>/gt.json exists in a non-.tmp dir (batch.py writes gt.json last).  Scenes with any item asset outside the fold's pool are
excluded (listed in FEATS_ROOT/gen_<fold>/excluded.txt, same rule as synth_learn.check_scenes).  Prints scene ids, one per line."""
import json
import sys
from pathlib import Path

from synth_learn.assets import TRAIN_ASSETS, VAL_ASSETS

main, feats, fold = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
allowed = {"train": TRAIN_ASSETS, "val": VAL_ASSETS}[fold]
out = feats / f"gen_{fold}"
out.mkdir(parents=True, exist_ok=True)
bad = []
for g in sorted((main / fold / "scans").glob("s*/gt.json")):
    sid = g.parent.name
    if sid.endswith(".tmp") or (out / f"{sid}.csv").exists():
        continue
    if any(it.get("asset_id") is not None and it["asset_id"] not in allowed for it in json.loads(g.read_text())["items"]):
        bad.append(sid)
        continue
    print(sid)
if bad:
    ex = out / "excluded.txt"
    old = set(ex.read_text().split()) if ex.exists() else set()
    ex.write_text("\n".join(sorted(old | set(bad))) + "\n")
