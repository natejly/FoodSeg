import json, glob, sys
import numpy as np
from pathlib import Path
raw = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder/raw/runs")
for b in sys.argv[1:]:
    print(b)
    for sd in sorted((raw / b).glob("*")):
        s = []
        for f in sd.glob("*.json"):
            r = json.loads(f.read_text())
            if "error" in r:
                print("ERR", f, r["error"][:100]); continue
            s.append(100 * (r["est_ml"] / r["gt_ml"] - 1))
        s = np.array(s)
        print(f"  {sd.name:10s} n={len(s)} medAPE={np.median(abs(s)):.2f} med signed={np.median(s):+.2f}")
