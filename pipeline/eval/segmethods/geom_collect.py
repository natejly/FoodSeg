"""Collect geom ablation scores: python -m eval.segmethods.geom_collect ROOT [--groups overall,kind=plate,...]
Prints a markdown table: per config absolute mIoU/PQ/clean/extras/pair_separated and paired diff vs baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ABS = ["mIoU", "PQ", "clean_rate", "extras_per_scene", "pair_separated"]
DIF = ["mIoU", "PQ", "clean_rate", "extras_per_scene"]


def f(d, k):
    v = d.get(k)
    return "n/a" if not v or v.get("est") is None else f"{v['est']:.3f} [{v['lo']:.3f},{v['hi']:.3f}]"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--groups", default="overall")
    ap.add_argument("--sub", default="score", help="score dir under each config, e.g. aligned/score")
    a = ap.parse_args(argv)
    root = Path(a.root)
    cfgs = sorted(p.parts[len(root.parts)] for p in root.glob(f"*/{a.sub}/summary.json"))
    for g in a.groups.split(","):
        print(f"\n### group = {g}\n")
        print("| config | " + " | ".join(ABS) + " | " + " | ".join("d" + k for k in DIF) + " |")
        print("|" + "---|" * (1 + len(ABS) + len(DIF)))
        for c in cfgs:
            s = json.loads((root / c / a.sub / "summary.json").read_text())
            gr = s["arm"]["groups"].get(g, {})
            pd = s.get("paired_vs_baseline", {}).get("diff", {}) if g == "overall" else {}
            print(f"| {c} | " + " | ".join(f(gr, k) for k in ABS) + " | " + " | ".join(f(pd, k) for k in DIF) + " |")
        if g == "overall":
            c = cfgs[0]
            s = json.loads((root / c / a.sub / "summary.json").read_text())
            print("| baseline | " + " | ".join(f(s["baseline"]["groups"].get("overall", {}), k) for k in ABS) + " |" + " |" * len(DIF))


if __name__ == "__main__":
    main()
