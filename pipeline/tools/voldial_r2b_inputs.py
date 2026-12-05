"""voldial_r2b_inputs: the cell lists of round 2b (docs/VOL_DIAL.md amendment A5, docs/VOL_DIAL_F7.md): the round-1 cells of the 46 DEV scenes, split by mask source, with the DEV-only checks.

    python -m tools.voldial_r2b_inputs --cells results/voldial/round1/inputs/cells.tsv --split results/voldial/easy_split_v2.tsv \
        --dev-sids results/voldial/round1/inputs/dev_sids.txt --out-dir results/voldial/round2b/inputs

Writes cells_2b_gt.tsv (ground-truth masks, rungs B / P / NP) and cells_2b_sam.tsv (the chain's SAM masks, rung B) with the lines of the round-1 cells file unchanged (same cell tags, same scan
directories, same SAM dump roots), and inputs_check.json.  Refuses (exit 1, nothing written) when a cell is not DEV, when its scene is not one of the DEV scene ids, when its scene is TEST in the
split file or absent from it, or when its scene is in the forbidden range of the new sealed set.  Only DEV rows of the split file are ever read into the check.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from eval import voldial_common as C


def build(cells_path, split_path, dev_sids_path, out_dir) -> dict:
    cells = C.read_cells(cells_path)
    sp = pd.read_csv(split_path, sep="\t", dtype=str)
    dev_split = set(sp.loc[sp["split"] == "DEV", "scene_id"])
    test_split = set(sp.loc[sp["split"] == "TEST", "scene_id"])
    dev_sids = {ln.strip() for ln in Path(dev_sids_path).read_text().splitlines() if ln.strip()}
    problems = []
    for c in cells:
        if c.split != "DEV":
            problems.append(f"{c.celltag}/{c.scene}: split {c.split}")
        if C.forbidden_scene(c.scene):
            problems.append(f"{c.celltag}/{c.scene}: forbidden range")
        if c.scene in test_split or c.scene not in dev_split:
            problems.append(f"{c.celltag}/{c.scene}: not a DEV scene of the split file")
        if c.scene not in dev_sids:
            problems.append(f"{c.celltag}/{c.scene}: not in the DEV scene list")
    if problems:
        raise PermissionError("; ".join(problems[:10]) + (f" ... ({len(problems)} problems)" if len(problems) > 10 else ""))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict = {"source_cells": str(cells_path), "source_cells_sha256": hashlib.sha256(Path(cells_path).read_bytes()).hexdigest(), "n_source_cells": len(cells)}
    for masks, name in (("gt", "cells_2b_gt.tsv"), ("sam", "cells_2b_sam.tsv")):
        sel = [c for c in cells if c.masks == masks]
        C.write_cells(out_dir / name, sel)
        summary[name] = {"cells": len(sel), "scenes": len({c.scene for c in sel}), "by_rung": dict(Counter(c.rung for c in sel)), "by_capture": dict(Counter(c.capture for c in sel)),
                         "by_sensor": dict(Counter(c.sensor for c in sel)), "knobs": sorted({c.knob for c in sel}), "budget_flags": sorted({int(c.budget) for c in sel}), "sha256": hashlib.sha256((out_dir / name).read_bytes()).hexdigest()}
    summary["n_written"] = sum(summary[n]["cells"] for n in ("cells_2b_gt.tsv", "cells_2b_sam.tsv"))
    summary["dev_checks"] = {"all_cells_split_DEV": True, "all_scenes_in_dev_list": True, "no_scene_is_TEST_in_split_file": True, "no_forbidden_scene": True, "dev_scenes_in_cells": len({c.scene for c in cells})}
    (out_dir / "inputs_check.json").write_text(json.dumps(summary, indent=1))
    return summary


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--split", type=Path, required=True)
    ap.add_argument("--dev-sids", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args(argv)
    try:
        s = build(a.cells, a.split, a.dev_sids, a.out_dir)
    except PermissionError as e:
        print(f"REFUSED: {e}")
        raise SystemExit(1)
    print(json.dumps({k: v for k, v in s.items() if k.startswith(("n_", "cells_2b"))}, default=str)[:900])


if __name__ == "__main__":
    main()
