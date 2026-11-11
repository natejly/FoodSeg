"""Markdown table of eval/carvefix_real.py output: per scan, variant, plane offset: gate, margin, kiwi / sweet potato volume and error.

    python pipeline/eval/carvefix_real_table.py OUT1.json [OUT2.json ...]
"""
import json
import sys
from pathlib import Path

GT = (90.5, 252.0)          # kiwi, sweet potato (mass / handbook density; not measured)

print("| scan | plane raise | variant | gate | sigma / margin mm | kiwi mL (err %) | sweet potato mL (err %) | mean abs err % |\n|---|---|---|---|---|---|---|---|")
for p in sys.argv[1:]:
    R = json.loads(Path(p).read_text())
    for name, r in R.items():
        tag, dz = name.split("@dz")
        its = sorted(r["items"], key=lambda i: i["vol"])
        if len(its) != 2:
            continue
        e = [100 * (i["vol"] / g - 1) for i, g in zip(its, GT)]
        c = r["carve"] or {}
        gate = ("carve" if c.get("used") else "PLANE") + f" ({c.get('why', '')[:34]})"
        print(f"| {Path(p).stem[:15]} | {float(dz):+g} mm | {tag} | {gate} | {c.get('sigma_mm', 0):.1f} / {c.get('margin_mm', 0):.1f} | "
              f"{its[0]['vol']:.1f} ({e[0]:+.1f}) | {its[1]['vol']:.1f} ({e[1]:+.1f}) | {sum(map(abs, e)) / 2:.1f} |")
