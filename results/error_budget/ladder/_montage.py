"""stack the diag PNGs of the worst 15 (order of worst15_<bench>.csv) into 3 sheets of 5 rows: python _montage.py BENCH"""
import csv
import sys
from pathlib import Path

from PIL import Image

L = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder")
b = sys.argv[1]
keys = [r["key"] for r in csv.DictReader(open(L / "out" / f"worst15_{b}.csv"))]
(L / "sheets").mkdir(exist_ok=True)
for s in range(3):
    ims = [Image.open(L / "diag" / b / f"{k}.png") for k in keys[5 * s:5 * s + 5] if (L / "diag" / b / f"{k}.png").exists()]
    if not ims:
        continue
    W, H = ims[0].size
    sheet = Image.new("RGB", (W, H * len(ims)), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, (0, i * H))
    sheet.save(L / "sheets" / f"{b}_{s + 1}.png")
    print(L / "sheets" / f"{b}_{s + 1}.png", sheet.size)
