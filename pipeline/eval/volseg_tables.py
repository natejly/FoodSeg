"""Compact markdown tables from the report.json files of eval.volseg_score (used to write docs/VOLUME_ORACLE_LABELS.md).

    python -m eval.volseg_tables REPORT_DIR ARM[=label] ...      e.g. rep/R1_ladder_sam sam_B_raw=B gt_B_raw="GT masks"
A label may contain ~ for a space. Columns: n items, per-item strict median APE [CI], delta vs the report's reference arm [CI], per-NAME (owner-named) and delta, per-scan, signed item bias.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def f(t, d=1):
    return "n/a" if not t or t[3] == 0 else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def table(rep: Path, arms: list[str], nameP: bool = False) -> str:
    r = json.loads((rep / "report.json").read_text())["arms"]
    h = "| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |"
    out = [h, "|---|---|---|---|---|---|---|---|---|"]
    if nameP:
        out[0] = h[:-1] + " per-name, pipeline's own item names |"
        out[1] += "---|"
    for a in arms:
        k, _, lab = a.partition("=")
        x = r[k]
        row = f"| {(lab or k).replace(chr(126), chr(32))} | {x['item'][3]} | {f(x['item'])} | {f(x['d_item'])} | {f(x['name'])} | {f(x['d_name'])} | {f(x['scan'])} | {f(x['d_scan'])} | {f(x['bias_item'])} |"
        if nameP:
            row += f" {f(x['nameP'])} |"
        out.append(row)
    return "\n".join(out)


if __name__ == "__main__":
    print(table(Path(sys.argv[1]), sys.argv[2:]))
