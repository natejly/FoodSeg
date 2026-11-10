"""Pick the carving (margin, min_votes) on a dev half of the categories, report the held-out half.

    python -m eval.mf3d_geom_select SWEEP_DIR GT_ROOT --out results/metafood3d/e2e/runs/geom_compare/sweep.md

Categories (bowl and non-bowl pooled by base name) sorted alphabetically: even index = dev, odd = test. Criterion
(fixed in advance): lowest median APE of the carved volume vs the exact mesh volume, watertight non-bowl OBJECTS of the
orbit scans in dev. The table lists every setting for both halves so the choice can be checked; numpy only.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep", type=Path)
    ap.add_argument("gt_root", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = []
    for f in sorted(a.sweep.glob("*/*.json")):
        r = json.loads(f.read_text())
        if "error" in r or not r["envelope"]:
            continue
        gt = json.loads((a.gt_root / r["key"] / "gt.json").read_text())
        if gt["bowl"] or not gt["watertight"]:
            continue
        sel = [i for i, e in enumerate(r["envelope"]) if e > 0] or list(range(len(r["envelope"])))
        rows.append(dict(variant=r["variant"], cat=re.sub(r"\(bowl\)", "", gt["category"]).strip().lower(), mesh=gt["mesh_vol"],
                         env=sum(r["envelope"][i] for i in sel), **{k: sum(v[i] for i in sel) for k, v in r["carved"].items()}))
    cats = sorted({r["cat"] for r in rows})
    dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    settings = ["env"] + [k for k in rows[0] if k not in ("variant", "cat", "mesh", "env")]
    def st(g, k):
        b = np.array([100 * (r[k] - r["mesh"]) / r["mesh"] for r in g])
        return f"{np.median(b):+.1f} | {np.median(np.abs(b)):.1f} / {np.abs(b).mean():.1f}"
    md = [f"watertight non-bowl objects; categories {len(cats)} (dev {len(dev)}, test {len(cats) - len(dev)}). bias median | APE median / mean (%)", ""]
    best = None
    for variant in ("orbit", "top1"):
        md += [f"### {variant}", "", "| setting | dev n | dev | test n | test |", "|---|---|---|---|---|"]
        d = [r for r in rows if r["variant"] == variant and r["cat"] in dev]
        t = [r for r in rows if r["variant"] == variant and r["cat"] not in dev]
        for k in settings:
            md.append(f"| {k} | {len(d)} | {st(d, k)} | {len(t)} | {st(t, k)} |")
            if variant == "orbit" and k.startswith("m"):
                score = np.median([abs(r[k] - r["mesh"]) / r["mesh"] for r in d])
                best = (score, k) if best is None or score < best[0] else best
        md.append("")
    md.append(f"Chosen on dev (orbit, lowest median APE): **{best[1]}** (dev median APE {100 * best[0]:.1f} %)")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
