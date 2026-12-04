"""Compact arm x model table from a score file (nightgen-val check, Madima23 report-only run).  CPU, json only.

    python -m eval.name3d_small_report --score score_X.json --out FILE.md --title TEXT [--src gt] [--arms a,b,...]

Rows = arms, columns = models: `price / exact` and the paired price difference vs the same model's B0 (`c4.T0.Cj`) with its scene-clustered 95 % CI; plus the retrieval-only rows
(SigLIP 2 So400m pooled retrieval top-1 / hit@10) and the shortlist recall of the frozen builder vs the retrieval list when the cands were scored.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DEF = "c4.T0.Cj,n1.T0.Cj,n5.T0.Cj,c4.T1.Cj,c4.T0.Oj,n5.T0.Oj,C2.R.k5.K10.T0,C2.U.k5.K10.T0,C2.R.k5.K30.T0,S0.open,S1.open,F3.n5.T0"
NAMES = {"q8": "Qwen3-VL-8B", "q4": "Qwen3-VL-4B", "q2": "Qwen3-VL-2B", "q35": "Qwen3.5-2B", "mcpm": "MiniCPM-V 4.6"}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--src", default="gt")
    ap.add_argument("--arms", default=DEF)
    a = ap.parse_args(argv)
    S = json.loads(a.score.read_text())
    A = S["arms"].get(a.src, {})
    models = [m for m in NAMES if m in A]
    f = lambda t: f"{t[0] * 100:.1f}"
    fc = lambda t: f"{t[0] * 100:+.1f} [{t[1] * 100:+.1f}, {t[2] * 100:+.1f}]"
    L = [f"# {a.title}", "", f"{S['n_scenes']} scenes, {a.src} instances; cell = price / exact (%); d = paired price difference vs the same model's B0 (points [95 % scene-clustered CI]).", "",
         "| arm | " + " | ".join(NAMES[m] for m in models) + " |", "|---|" + "---|" * len(models)]
    for arm in a.arms.split(","):
        row, any_ = [], False
        for m in models:
            r = A[m].get(arm)
            if r is None:
                row.append("-")
                continue
            any_ = True
            d = f" (d {fc(r['d_price'])})" if "d_price" in r else ""
            row.append(f"{f(r['price'])} / {f(r['exact'])}{d}")
        if any_:
            L.append(f"| `{arm}` | " + " | ".join(row) + " |")
    ret = A.get("retrieval", {})
    if ret:
        L += ["", "Retrieval only (no VLM), price / exact:", ""]
        for k in sorted(ret):
            if any(k.endswith(x) for x in (".n5.V1.top1", ".n5.V1.hit10", ".n5.V1.hit30", ".c4.V1.top1", ".n1.V1.top1")) and "siglip2_so400m" in k:
                L.append(f"- `{k}`: {f(ret[k]['price'])} / {f(ret[k]['exact'])}")
        for k in sorted(ret):
            if k.startswith("R.uni3d.") and (k.endswith("b_swapyz.V1.top1") or k.endswith("b_swapyz.V1.hit10")):
                L.append(f"- `{k}`: {f(ret[k]['price'])} / {f(ret[k]['exact'])}")
    lists = {m: A[m] for m in A if m.startswith("lists:")}
    if lists:
        L += ["", "Shortlist recall (price-equivalent label on the list @10 / @30; exact @10 / @30):", ""]
        for m, st in lists.items():
            for lab in ("L.c4.T0", "L.C2.U.k5.K10.T0.list", "L.C2.R.k5.K30.T0.list"):
                try:
                    L.append(f"- {NAMES.get(m.split(':')[1], m)} `{lab}`: price {f(st[lab + '.hit10']['price'])} / {f(st[lab + '.hit30']['price'])}, exact {f(st[lab + '.hit10']['exact'])} / {f(st[lab + '.hit30']['exact'])}")
                except KeyError:
                    pass
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(L) + "\n")
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
