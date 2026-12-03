"""The 4 real item cells (2 iPad scans x kiwi, sweet potato) for every model and arm (docs/NAME_3D.md; N = 4 items, an anecdote, not an estimate).  CPU (needs foodscan for the L1b price match).

    python -m eval.name3d_real_report --data DATA --truth truth_real.json --grid out/real_grid --embed out/embed_real --pllm out/pllm_real --out OUT

For every arm label the predicted name of each cell and its match level to the truth (E exact, R same table row, P price-equivalent, - wrong); the last column counts the cells matched at
price level.  Retrieval-only rows (SigLIP 2 top-1 / hit@10, Uni3D) and PointLLM answers are listed with the same marks.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import cropname_core as C

MODELS = {"q8": "Qwen3-VL-8B", "q4": "Qwen3-VL-4B", "q2": "Qwen3-VL-2B", "q35": "Qwen3.5-2B", "mcpm": "MiniCPM-V 4.6"}
ARMS = ["c4.T0.Cj", "n1.T0.Cj", "n5.T0.Cj", "n5.T0.Cmaj", "c4.T1.Cj", "n5.T1.Cj", "c4.T0.Oj", "n5.T0.Oj", "C2.R.k5.K10.T0", "C2.R.k5.K30.T0", "C2.Q.k5.K10.T0", "C2.U.k5.K10.T0", "C2.U.k5.K30.T1", "S0.open", "S1.open", "S1.closed", "F3.n5.T0"]


def mark(pred, true):
    if not pred:
        return "-"
    m = C.match_level(pred, true)
    return "E" if m["exact"] else "R" if m["row"] else "P" if m["price"] else "-"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--grid", type=Path, required=True)
    ap.add_argument("--embed", type=Path, default=None)
    ap.add_argument("--pllm", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    T = json.loads(a.truth.read_text())["sam"]
    cells = [(s, k) for s in sorted(T) for k in sorted(T[s])]
    L = ["# Real-scan cells (N = 4 items: kiwi and sweet potato in each of the 2 iPad scans)", "", "Each entry: predicted name and match mark (E exact, R same table row, P price-equivalent, - wrong). Cells: " + ", ".join(f"{s}/{T[s][k]}" for s, k in cells), "",
         "| model | arm | " + " | ".join(f"{s}/{T[s][k]}" for s, k in cells) + " | price-level matches |", "|---|---|" + "---|" * (len(cells) + 1)]
    for m, nm in MODELS.items():
        f = a.grid / m / "real" / "names.json"
        if not f.exists():
            continue
        N = json.loads(f.read_text()).get("sam", {})
        for arm in ARMS:
            if arm not in N:
                continue
            row, hit = [], 0
            for s, k in cells:
                p = N[arm].get(s, {}).get(k)
                mk = mark(p, T[s][k])
                hit += mk != "-"
                row.append(f"{p} ({mk})")
            L.append(f"| {nm} | `{arm}` | " + " | ".join(row) + f" | {hit}/4 |")
    if a.embed and (a.embed / "retrieval_siglip2_so400m.json").exists():
        R = json.loads((a.embed / "retrieval_siglip2_so400m.json").read_text()).get("sam", {})
        for st in ("c4", "n5"):
            row, hit, hit10 = [], 0, 0
            for s, k in cells:
                lst = R.get(s, {}).get(k, {}).get(st, {}).get("V1", [])
                mk = mark(lst[0] if lst else None, T[s][k])
                hit += mk != "-"
                hit10 += any(mark(x, T[s][k]) != "-" for x in lst[:10])
                row.append(f"{lst[0] if lst else None} ({mk})")
            L.append(f"| SigLIP 2 So400m retrieval | top-1, {st} | " + " | ".join(row) + f" | {hit}/4 (any of top-10: {hit10}/4) |")
    if a.embed and (a.embed / "retrieval_uni3d.json").exists():
        R = json.loads((a.embed / "retrieval_uni3d.json").read_text()).get("sam", {})
        for st in ("b_swapyz", "b_asis", "ti_swapyz", "l_swapyz"):
            row, hit, hit10 = [], 0, 0
            for s, k in cells:
                lst = R.get(s, {}).get(k, {}).get(st, {}).get("V1", [])
                mk = mark(lst[0] if lst else None, T[s][k])
                hit += mk != "-"
                hit10 += any(mark(x, T[s][k]) != "-" for x in lst[:10])
                row.append(f"{lst[0] if lst else None} ({mk})")
            L.append(f"| Uni3D point-cloud retrieval | top-1, {st} | " + " | ".join(row) + f" | {hit}/4 (any of top-10: {hit10}/4) |")
    if a.pllm and (a.pllm / "real" / "names.json").exists():
        P = json.loads((a.pllm / "real" / "names.json").read_text()).get("sam", {})
        Raw = json.loads((a.pllm / "real" / "answers.json").read_text()).get("sam", {})
        for arm in sorted(P):
            row, hit = [], 0
            for s, k in cells:
                p = P[arm].get(s, {}).get(k)
                mk = mark(p, T[s][k])
                hit += mk != "-"
                row.append(f"{p} ({mk})")
            L.append(f"| PointLLM 7B | `{arm}` | " + " | ".join(row) + f" | {hit}/4 |")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "real_cells.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
