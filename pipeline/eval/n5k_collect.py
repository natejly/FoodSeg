"""Table val % MAE across runs, mean +- sd over seeds (runs are <config>_s<seed>/summary.json).
Value = summary.json["val"]: best-epoch weights (picked by non-TTA mass+kcal val %), scored with 4-flip TTA.

    python -m eval.n5k_collect ../results/n5k/phase1 [../results/n5k/phase1b ...]
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

TARGETS = ("mass", "kcal", "fat", "carb", "protein")   # not imported from n5k_train: that pulls in torch

roots = [Path(a) for a in sys.argv[1:]] or [Path("../results/n5k/phase1")]
runs = defaultdict(list)
for r in roots:
    if not r.is_dir():
        print(f"warning: {r.resolve()} not found (paths are relative to the cwd; run from pipeline/)", file=sys.stderr)
for f in sorted(f for r in roots for f in r.glob("*/summary.json")):
    s = json.load(open(f))
    if "val" in s:
        runs[re.sub(r"_s\d+$", "", f.parent.name)].append([s["val"][t][1] for t in TARGETS])
print(f"{'config':<16}{'n':>2}" + "".join(f"{t:>14}" for t in TARGETS) + f"{'mass+kcal':>14}{'mean5':>14}")
for name, v in sorted(runs.items(), key=lambda kv: np.mean(kv[1])):
    v = np.array(v)
    sd = v.std(0, ddof=1) if len(v) > 1 else np.zeros(len(TARGETS))
    mk, m5 = v[:, :2].mean(1), v.mean(1)
    sdf = lambda a: a.std(ddof=1) if len(a) > 1 else 0   # noqa: E731
    print(f"{name:<16}{len(v):>2}" + "".join(f"{m:>8.2f}±{d:<5.2f}" for m, d in zip(v.mean(0), sd))
          + f"{mk.mean():>8.2f}±{sdf(mk):<5.2f}{m5.mean():>8.2f}±{sdf(m5):<5.2f}")
