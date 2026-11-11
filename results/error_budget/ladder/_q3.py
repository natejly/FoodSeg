import json, glob
import numpy as np
for b in ("mf3d", "nv3d_c", "nv3d_d"):
    o, sg, mg = [], [], []
    for f in glob.glob(f"/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder/raw/runs/{b}/default/*.json"):
        r = json.load(open(f))
        o.append(r["plane_off_mm"])
        c = r.get("carve") or {}
        sg.append(c.get("sigma_mm") or np.nan)
        mg.append(c.get("margin_mm") or np.nan)
    print(b, len(o), "plane_off_mm median %.2f p10 %.2f p90 %.2f" % (np.median(o), *np.percentile(o, [10, 90])), "sigma med %.2f margin med %.2f" % (np.nanmedian(sg), np.nanmedian(mg)))
