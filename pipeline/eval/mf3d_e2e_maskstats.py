"""Per scan: pooled GT food area vs SAM 3 foreground area, SAM precision / GT recall (B scans' masks/ vs gt/masks).
    python -m eval.mf3d_e2e_maskstats SCANS OUT.csv"""
import csv, sys
from pathlib import Path
import numpy as np
from PIL import Image
root, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []
for var in ("orbit", "top1"):
    for d in sorted((root / var).glob("*")):
        if not (d / "masks").exists():
            continue
        g_a = p_a = i_a = 0
        for g in sorted((d / "gt/masks").glob("*.png"))[::3]:
            p = d / "masks" / g.name
            if not p.exists():
                continue
            gt = np.asarray(Image.open(g)) > 0
            pr = np.asarray(Image.open(p).resize(gt.shape[::-1], Image.NEAREST))
            pr = (pr > 0) & (pr < 253)
            g_a, p_a, i_a = g_a + gt.sum(), p_a + pr.sum(), i_a + (gt & pr).sum()
        rows.append({"key": d.name, "variant": var, "gt_px": int(g_a), "sam_px": int(p_a), "inter_px": int(i_a)})
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print(len(rows))
