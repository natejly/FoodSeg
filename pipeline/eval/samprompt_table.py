"""Markdown table of samprompt_score JSONs with scene-clustered paired bootstrap on the own share vs the first file.

    python -m eval.samprompt_table A.json B.json ...    (A = reference)
"""
import json
import sys
from pathlib import Path

from eval.samprompt_score import compare


def main(paths: list[str]) -> None:
    runs = [(Path(p).stem, json.loads(Path(p).read_text())) for p in paths]
    print("| variant | pairs | own | multi | missed | IoU | split | own - ref [95% CI] | items clean_2d | merged_2d | no_mask |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for n, r in runs:
        s = r["summary"]
        d = compare(runs[0][1]["scenes"], r["scenes"]) if r is not runs[0][1] else None
        ci = f"{100 * d[0]:+.1f} [{100 * d[1]:+.1f}, {100 * d[2]:+.1f}]" if d else "-"
        print(f"| {n} | {s['pairs']} | {100 * s['own']:.1f} | {100 * s['multi']:.1f} | {100 * s['missed']:.1f} | {s['iou']:.3f} | {100 * s['split']:.1f} | {ci} | "
              f"{100 * s['clean_2d']:.1f} | {100 * s['merged_2d']:.1f} | {100 * s['no_mask']:.1f} |")


if __name__ == "__main__":
    main(sys.argv[1:])
