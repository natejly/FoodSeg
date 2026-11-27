"""Tables for the two real scans from eval.hull_real JSONs (items: 0 = kiwi, 1 = sweet potato; GT 90.5 / 252 mL = mass / handbook density, NOT measured).

    python -m eval.hull_real_table DIR_WITH_JSONS > real_tables.md
"""
import json
import sys
from pathlib import Path

import numpy as np

GT = (90.5, 252.0)


def main() -> None:
    D = Path(sys.argv[1])
    scans = sorted(D.glob("*_scan.json"))
    R = {s.stem: json.loads(s.read_text()) for s in scans}
    for r in R.values():            # item order differs between scans: the smaller envelope is the kiwi
        for v in r.values():
            if "items" in v:
                v["items"] = sorted(v["items"], key=lambda x: x["env"])
    tags = []
    for r in R.values():
        tags += [t for t in r if t not in tags]
    print("# Real scans (signed error % per item: kiwi / sweet potato; mean abs error over the 2 items of the scan)\n")
    print("| variant | " + " | ".join(f"{s[:15]} kiwi / sp / mean|e|" for s in R) + " | mean |e| over both scans |")
    print("|---|" + "---|" * (len(R) + 1))
    for t in tags:
        cells, m = [], []
        for s, r in R.items():
            it = r.get(t, {}).get("items")
            if not it or len(it) != 2 or r[t].get("error"):
                cells.append("-")
                continue
            e = [100 * (it[i]["vol"] / GT[i] - 1) for i in range(2)]
            cells.append(f"{e[0]:+.1f} / {e[1]:+.1f} / {np.mean(np.abs(e)):.1f}")
            m.append(np.mean(np.abs(e)))
        print(f"| {t} | " + " | ".join(cells) + f" | {np.mean(m):.1f} |" if len(m) == len(R) else f"| {t} | " + " | ".join(cells) + " | - |")
    print("\n## Decomposition of the volume over-count (mL; GT in brackets). hull = raw carve with no shell correction; model = hull minus the derived margin shell;\n"
          "## hidden = what geom / frac / reg subtract from `model`; remainder = model - GT\n")
    print("| scan | poses | item | GT | hull (raw) | margin shell removed (raw - model) | model | remainder = model - GT | hidden geom | hidden frac | hidden reg | fU_b2 | fU_b3 | fp_mm (footprint cm2 x 0.1 / V) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s, r in R.items():
        for pre in ("", "pr_"):
            d = r.get(pre + "dAC")
            if not d or "items" not in d:
                continue
            for i, nm in enumerate(("kiwi", "sweet potato")):
                it = d["items"][i]
                f = it["feat"]
                hid = []
                for k in ("g", "f", "r"):
                    o = r.get(f"{pre}{k}AC", {}).get("items")
                    hid.append(f"{it['model'] - o[i]['vol']:.1f}" if o else "-")
                print(f"| {s[:15]} | {'refined' if pre else 'ARKit'} | {nm} | {GT[i]} | {it['raw']:.1f} | {it['raw'] - it['model']:.1f} | {it['model']:.1f} | {it['model'] - GT[i]:+.1f} | "
                      f"{hid[0]} | {hid[1]} | {hid[2]} | {f['fU_b2']:.2f} | {f['fU_b3']:.2f} | {f['footprint_cm2'] * 0.1 / f['V_ml']:.3f} |")


if __name__ == "__main__":
    main()
