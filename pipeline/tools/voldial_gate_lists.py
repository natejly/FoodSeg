"""voldial_gate_lists: the cells of the identity gate of the volume-dial harness (docs/VOL_DIAL.md 0.8), chosen from the published rows of MAIN/sizepolicy by a fixed rule (no volume enters the choice except the gate path).

    python -m tools.voldial_gate_lists --sizepolicy DIR --out DIR

DIR = /home/nate/data/foodseg_main/sizepolicy (collect/ACD_items.csv, lists/cells_ACD.tsv).  Rule: older development plates (set D, 24 / 32 frames, `iphone_v2`): the 8 scenes below (carve path in both captures: s901000,
s901002, s902004, s902012; plane path in both: s901004, s902000; carve at T0 and plane at T2: s902008, s902040), captures T0 and T2, rungs B, P and NP (budget on; the batch runs with --force-all); validation plates (set C,
T2): the first 4 scenes by id whose stock gate chose carving and the first 4 whose gate chose plane closing (rung B, budget on); knob-direction sanity: 4 of the D scenes (s901000, s901004, s902004, s902008) at T2, rung B,
the stock knob set and 7 non-stock sets (hs0, hs1.5, ss0, ss2, mk0.5, vf0.1, ro-other).  Scan directories: exactly those of the sizepolicy cells (D_T0: $S/mf3dplate/pilot_v2/scans and $S/segbench/scans, the stock scans the lowring T0 lists use; D_T2: $S/lowring/arms/T2/scans; C_T2: $S/valcap/T2/scans).  Writes cells_gate_a.tsv (D, --force-all), cells_gate_b.tsv (C and the knob sanity), cells_gate_c.tsv (the SAM source: the same 8 D scenes at rung B with masks "samdir" = the saved masks of the frozen arms' automatic runs, T0 <- BASE and
T2 <- CAP, `$S/famm/dev_auto/runs/<arm>/segbench/<scene>.masks`), knobs_gate.json.
Added later: cells_gate_d.tsv (the T6 capture of 4 of the D scenes at rungs B, P, NP, scans $S/lowring/arms/T6/scans, against the lowring T6 rows) and cells_gate_e.tsv (the SAM-replay entry at T0, masks "sam": the 8 D scenes with the
dumps $S/lowring/sam_dump/T0 and set "segbench", against the published replay runs $S/lowring/vol_sam/sam_T0/B/segbench/<scene>.json).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from eval import voldial_common as C
from eval import voldial_knobs as K

D_SCENES = ["s901000", "s901002", "s902004", "s902012", "s901004", "s902000", "s902008", "s902040"]
D_KNOB_SCENES = ["s901000", "s901004", "s902004", "s902008"]
GATE_KNOBS = {"hs0": {"hidden_scale": 0.0}, "hs1.5": {"hidden_scale": 1.5}, "ss0": {"shell_scale": 0.0}, "ss2": {"shell_scale": 2.0}, "mk0.5": {"margin_k": 0.5}, "vf0.1": {"vote_frac": 0.1},
              "ro-other": {"refine_order": "other"}}
S_ROOT = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"


def cell(set_, cap, sen, rung, knob, sd, split, budget=True) -> C.Cell:
    return C.Cell(C.celltag_of(set_, cap, sen, rung, "gt", knob), set_, sd, cap, sen, rung, "gt", "-", knob, budget, split)


def build(sp: Path) -> tuple[list[C.Cell], list[C.Cell], list[C.Cell], list[C.Cell], list[C.Cell], dict]:
    items = pd.read_csv(sp / "collect/ACD_items.csv", low_memory=False)
    dirs = {}
    for ln in (sp / "lists/cells_ACD.tsv").read_text().splitlines():
        tag, _, d = ln.split("\t")[:3]
        dirs[(tag, Path(d).name)] = d
    a: list[C.Cell] = []
    for scene in D_SCENES:
        for cap in ("T0", "T2"):
            sd = dirs[(f"D_{cap}_ip", scene)]
            for rung in ("B", "P", "NP"):
                a.append(cell("D", cap, "ip", rung, "stock", sd, "DEV"))
    b: list[C.Cell] = []
    c = items[items["celltag"] == "C_T2_ip"].groupby("scene")["dual_path_plane"].max().sort_index()
    carve, plane = [s for s, p in c.items() if p == 0][:4], [s for s, p in c.items() if p == 1][:4]
    for scene in carve + plane:
        b.append(cell("C", "T2", "ip", "B", "stock", dirs[("C_T2_ip", scene)], "VAL"))
    for scene in D_KNOB_SCENES:
        for knob in ["stock"] + list(GATE_KNOBS):
            b.append(cell("D", "T2", "ip", "B", knob, dirs[("D_T2_ip", scene)], "DEV"))
    c3: list[C.Cell] = []
    for scene in D_SCENES:
        for cap, arm in (("T0", "BASE"), ("T2", "CAP")):
            sd = dirs[(f"D_{cap}_ip", scene)]
            src = f"{S_ROOT}/famm/dev_auto/runs/{arm}/segbench/{{scene}}.masks"
            c3.append(C.Cell(C.celltag_of("D", cap, "ip", "B", "samdir", "stock"), "D", sd, cap, "ip", "B", "samdir", src, "stock", True, "DEV"))
    c4: list[C.Cell] = []                                  # gate d: the T6 capture (64 frames, spec-based GT poses at P / NP) against the published lowring T6 rows
    for scene in D_KNOB_SCENES:
        sd = f"{S_ROOT}/lowring/arms/T6/scans/{scene}"
        for rung in ("B", "P", "NP"):
            c4.append(cell("D", "T6", "ip", rung, "stock", sd, "DEV"))
    c5: list[C.Cell] = []                                  # gate e: the SAM-replay entry (masks "sam", arm C1) at T0 against the published low-ring replay runs ($S/lowring/vol_sam/sam_T0)
    for scene in D_SCENES:
        c5.append(C.Cell(C.celltag_of("segbench", "T0", "ip", "B", "sam", "stock"), "segbench", dirs[("D_T0_ip", scene)], "T0", "ip", "B", "sam", f"{S_ROOT}/lowring/sam_dump/T0", "stock", True, "DEV"))
    info = {"D_scenes": D_SCENES, "C_carve": carve, "C_plane": plane, "knob_scenes": D_KNOB_SCENES, "knobs": GATE_KNOBS}
    return a, b, c3, c4, c5, info


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sizepolicy", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a_ = ap.parse_args(argv)
    ca, cb, cc, cd, ce, info = build(a_.sizepolicy)
    a_.out.mkdir(parents=True, exist_ok=True)
    C.write_cells(a_.out / "cells_gate_a.tsv", ca)
    C.write_cells(a_.out / "cells_gate_b.tsv", cb)
    C.write_cells(a_.out / "cells_gate_c.tsv", cc)
    C.write_cells(a_.out / "cells_gate_d.tsv", cd)
    C.write_cells(a_.out / "cells_gate_e.tsv", ce)
    knobs = {"stock": {}, **{k: K.validate(v) for k, v in GATE_KNOBS.items()}}
    (a_.out / "knobs_gate.json").write_text(json.dumps(knobs, indent=1))
    (a_.out / "gate_selection.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({"cells_a": len(ca), "cells_b": len(cb), "cells_c": len(cc), "cells_d": len(cd), "cells_e": len(ce), **{k: v for k, v in info.items() if k.startswith("C_")}}))


if __name__ == "__main__":
    main()
