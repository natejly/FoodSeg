"""voldial_r2a_inputs: the cell lists of the new runs of round 2a (docs/VOL_DIAL.md A4 (b) and the readings of A4, item 8).  DEV scenes only; pure python + pandas (no foodscan).

    python -m tools.voldial_r2a_inputs --items results/voldial/round1/r1_items.csv --scans results/voldial/round1/inputs/scans.tsv --out results/voldial/round2a/inputs

Writes into --out:
  knobs_r2a.json      stock + the eight non-stock F5 sets (margin factor 1.0 / 0.75 / 0.5 x vote fraction 0 / 0.05 / 0.10) + the five verification sets (F3 x F4, one combined F5 + F3 x F4)
  plan_r2a.json       two groups: r2a_f5 (46 DEV scenes, T2 and T6, both sensors, rung B, GT masks, budget on, the eight F5 sets) and r2a_verify (the verification sample, same captures / sensors, stock + the verification sets)
  verify_scenes.txt   the verification sample (scene ids, one per line) and the reason each scene is in it
  scans_verify.tsv    the scans table rows of the sample (what the builder reads for r2a_verify)
  cells_r2a.tsv       the cells file of the batch (F5 grid + verification cells)
  cells_f9_k2.tsv, cells_f9_k0.5.tsv   the verification sample at the stock knob set (run by the F9 wrapper with the scale of UNDERSIDE_K in the file name)
  cells_f9_k0.75.tsv  the cells of the floored plane-closing rows (docs/VOL_DIAL.md A4 readings, item 2)
  summary.json        counts
With --a6 (amendment A6: F5 gains the margin factor 0.25 at the three vote levels, T2 and T6): writes instead, into --out (results/voldial/round2a/inputs_a6), knobs_r2a_a6.json (stock + the three sets
mk0.25_vf0, mk0.25, mk0.25_vf0.1), plan_r2a_a6.json (one group r2a_f5_a6: 46 DEV scenes, T2 and T6, both sensors, rung B, GT masks, budget on), cells_r2a_a6.tsv (three sets x scans x 2 captures x 2 sensors) and
summary_a6.json; nothing of the files of the first batch is touched.
The sample: the two floored cells' scenes, scenes where the shipped gate chose plane closing in some capture, scenes with the largest shell and hidden terms (the cap of the hidden model), filled up by true volume to 16 scenes.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_cells as VC
from eval import voldial_common as C
from eval import voldial_knobs as K

N_SAMPLE = 16
F5_MARGINS = (1.0, 0.75, 0.5)
F5_VOTES = (0.0, 0.05, 0.10)
A6_MARGINS = (0.25,)
VERIFY_SETS = ({"hidden_scale": 0.0, "shell_scale": 2.0}, {"hidden_scale": 1.5, "shell_scale": 0.0}, {"hidden_scale": 0.5, "shell_scale": 1.5}, {"hidden_scale": 0.25, "shell_scale": 0.5},
               {"margin_k": 0.75, "vote_frac": 0.0, "hidden_scale": 0.5, "shell_scale": 1.5})


def f5_sets() -> dict[str, dict]:
    out = {}
    for m in F5_MARGINS:
        for v in F5_VOTES:
            over = {k: x for k, x in (("margin_k", m), ("vote_frac", v)) if x != K.STOCK[k]}
            if over:
                out[K.knob_name(over)] = K.validate(over)
    return out


def a6_sets() -> dict[str, dict]:
    """Amendment A6: the margin factor 0.25 at the three vote levels (three non-stock knob sets)."""
    out = {}
    for m in A6_MARGINS:
        for v in F5_VOTES:
            over = {k: x for k, x in (("margin_k", m), ("vote_frac", v)) if x != K.STOCK[k]}
            if over:
                out[K.knob_name(over)] = K.validate(over)
    return out


def main_a6(a) -> None:
    scans = VC.read_scans(a.scans)
    if any(s["split"] != "DEV" for s in scans):
        raise SystemExit("the scans table holds a non-DEV scan: round 2a is DEV only")
    sets = a6_sets()
    knobs = {"stock": {}, **sets}
    (a.out / "knobs_r2a_a6.json").write_text(json.dumps(knobs, indent=1))
    grp = {"splits": ["DEV"], "captures": ["T2", "T6"], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "budget": True}
    plan = {"set": "EASY", "groups": [{"name": "r2a_f5_a6", **grp, "knobs": list(sets)}]}
    (a.out / "plan_r2a_a6.json").write_text(json.dumps(plan, indent=1))
    cells, summ = VC.build(scans, plan, knobs)
    C.write_cells(a.out / "cells_r2a_a6.tsv", cells)
    summary = {"a6_sets": list(sets), "cells": len(cells), "scenes": len({c.scene for c in cells}), "groups": summ["groups"]}
    (a.out / "summary_a6.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({"cells_r2a_a6": len(cells), "knob_sets": list(sets), "scenes": summary["scenes"]}))


def verify_sets() -> dict[str, dict]:
    return {K.knob_name(o): K.validate(o) for o in VERIFY_SETS}


def pick_sample(items: pd.DataFrame, n: int = N_SAMPLE) -> list[tuple[str, str]]:
    """[(scene, reason)]: DEV, ground-truth masks, rung B, scored single-owner rows of round 1 only."""
    g = items[(items["masks"] == "gt") & (items["rung"] == "B") & (items["split"] == "DEV") & items["scored"].astype(bool) & (items["n_gt"] == 1)].copy()
    chosen: list[tuple[str, str]] = []

    def add(scenes, why):
        for s in sorted(set(scenes)):
            if s not in {c[0] for c in chosen} and len(chosen) < n:
                chosen.append((s, why))
    ratio = g["v_plane"] / g["v_env"]
    add(g[np.abs(ratio - 0.5) < 1e-9]["scene"], "plane volume at the floor of the underside correction")
    pp = g[~g["gate_used"].astype(bool)]
    for cap in ("T6", "T0", "T2"):
        sc = sorted(set(pp[pp["capture"] == cap]["scene"]))
        add(sc[:4] if cap == "T6" else sc[:1], f"shipped gate chose plane closing at {cap}")
    q = g["b2_hidden_model"].abs() / (g["b2_carve_raw_ml"] + g["b2_shell"])
    big = g.assign(q=q, shell_frac=g["b2_shell"] / g["b2_carve_raw_ml"]).sort_values(["q", "shell_frac"], ascending=False)
    add(big["scene"].head(40).drop_duplicates().head(3), "largest hidden / shell terms")
    vols = g.drop_duplicates("scene").sort_values("true_vol_ml")
    rest = [s for s in vols["scene"] if s not in {c[0] for c in chosen}]
    k = max(n - len(chosen), 0)
    if k and rest:
        pos = np.linspace(0, len(rest) - 1, k).round().astype(int)
        add([rest[i] for i in pos], "filled by true volume")
    return chosen


def write_scans(path: Path, rows: list[dict]) -> None:
    cols = ["scene", "scan_dir", "capture", "sensor", "split", "category", "object"]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", type=Path, default=None)
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--a6", action="store_true", help="write the inputs of amendment A6 (margin factor 0.25) instead of the first batch")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.a6:
        main_a6(a)
        return
    if a.items is None:
        raise SystemExit("--items is required (except with --a6)")
    items = pd.read_csv(a.items, low_memory=False)
    scans = VC.read_scans(a.scans)
    if any(s["split"] != "DEV" for s in scans):
        raise SystemExit("the scans table holds a non-DEV scan: round 2a is DEV only")
    sample = pick_sample(items)
    sample_ids = [s for s, _ in sample]
    (a.out / "verify_scenes.txt").write_text("".join(f"{s}\t{why}\n" for s, why in sample))
    f5, ver = f5_sets(), verify_sets()
    knobs = {"stock": {}, **f5, **ver}
    (a.out / "knobs_r2a.json").write_text(json.dumps(knobs, indent=1))
    grp = {"splits": ["DEV"], "captures": ["T2", "T6"], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "budget": True}
    plan = {"set": "EASY", "groups": [{"name": "r2a_f5", **grp, "knobs": list(f5)}, {"name": "r2a_verify", **grp, "knobs": ["stock", *ver]}]}
    (a.out / "plan_r2a.json").write_text(json.dumps(plan, indent=1))
    vscans = [s for s in scans if s["scene"] in set(sample_ids) and s["capture"] in ("T2", "T6")]
    write_scans(a.out / "scans_verify.tsv", vscans)
    c1, s1 = VC.build(scans, {"set": "EASY", "groups": [plan["groups"][0]]}, knobs)
    c2, s2 = VC.build(vscans, {"set": "EASY", "groups": [plan["groups"][1]]}, knobs)
    C.write_cells(a.out / "cells_r2a.tsv", c1 + c2)
    f9 = {"groups": [{"name": "f9", **grp, "knobs": ["stock"], "budget": False}], "set": "EASY"}
    c3, _ = VC.build(vscans, f9, knobs)
    for tag in ("k2", "k0.5"):
        C.write_cells(a.out / f"cells_f9_{tag}.tsv", c3)
    floored = items[(items["masks"] == "gt") & (items["rung"] == "B") & items["scored"].astype(bool) & ((items["v_plane"] / items["v_env"] - 0.5).abs() < 1e-9)]
    fl = {(r.scene, r.capture, r.sensor) for r in floored.itertuples()}
    c4 = [c for c in c3 if (c.scene, c.capture, c.sensor) in fl]
    C.write_cells(a.out / "cells_f9_k0.75.tsv", c4)
    summary = {"f5_sets": list(f5), "verify_sets": list(ver), "sample_scenes": sample, "cells_f5": len(c1), "cells_verify": len(c2), "cells_f9_each": len(c3), "cells_f9_floored": len(c4), "floored": sorted(fl),
               "groups": {**s1["groups"], **s2["groups"]}}
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({"cells_r2a": len(c1) + len(c2), "f5": len(c1), "verify": len(c2), "f9_each": len(c3), "f9_floored": len(c4), "sample": len(sample)}))


if __name__ == "__main__":
    main()
