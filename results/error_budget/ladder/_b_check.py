import json
import numpy as np
from pathlib import Path
R = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/metafood3d/e2e/runs")
keys = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder/keys_mf3d.txt")
k = "Apple__apple_2"
for p in (f"integrated_v1/auto/raw/A/orbit/{k}.json", f"integrated_v1/auto/raw/B/orbit/{k}.json", f"gate_validation/raw/off/A/orbit/{k}.json"):
    j = json.loads((R / p).read_text())
    r = j["result"]
    print(p, [(i["name"], round(i["volume_ml"], 2), round(i.get("volume_carved_ml", -1), 2)) for i in r["items"]], r["support"].get("carve"),
          {x: j.get(x) for x in ("mask_iou_mean", "mask_iou_pooled", "vlm_empty", "prompts")})
