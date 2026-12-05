"""voldial_r2a_sam_cells: the SAM-mask cells that part (c) of docs/VOL_DIAL.md A4 needs for the short-listed configurations that use an F5 knob set.  DEV scenes only; pure python + pandas.

    python -m tools.voldial_r2a_sam_cells --shortlist results/voldial/round2a/tables/shortlist.csv --scans results/voldial/round1/inputs/scans.tsv --knobs results/voldial/round2a/inputs/knobs_r2a.json \
        --sam-dump /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/voldial/sam_dump --out results/voldial/round2a/inputs_sam

The short list (shortlist.csv, written by tools.voldial_r2a_run) names for every capture and population the configurations to evaluate with the chain's SAM masks; a configuration whose `needs_f5_knob` is not empty
needs the SAM-mask cells of that knob set at its capture (the offline configurations are computed from the SAM rows of round 1 and need no run).  One cell per scan (scene x sensor) x knob set at rung B with the budget on
(the stored terms of the offline F3 x F4 need it), the SAM 3 dump of round 1 (`<sam-dump>/<capture>/EASY/<scene>.npz`).  Writes cells_sam.tsv, plan_sam.json, knobs_sam.json (the needed sets + stock) and sam_needed.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from eval import voldial_cells as VC
from eval import voldial_common as C
from eval import voldial_knobs as K


def needed(shortlist: pd.DataFrame) -> dict[str, set[str]]:
    """{capture: {knob set names}} of the short list (contexts T2 and T6 only: F5 was run there)."""
    out: dict[str, set[str]] = {}
    s = shortlist[shortlist["needs_f5_knob"].notna() & (shortlist["needs_f5_knob"].astype(str) != "")]
    for _, r in s.iterrows():
        if r["context"] in ("T2", "T6"):
            out.setdefault(r["context"], set()).update(str(r["needs_f5_knob"]).split(";"))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shortlist", type=Path, required=True)
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--knobs", type=Path, nargs="+", required=True, help="the knobs files of the batches that ran the F5 sets (r2a, and r2a_mk25 of amendment A6): merged")
    ap.add_argument("--sam-dump", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    need = needed(pd.read_csv(a.shortlist))
    allk: dict = {}
    for kp in a.knobs:
        for name, val in json.loads(kp.read_text()).items():
            if name in allk and allk[name] != val:
                raise SystemExit(f"knob set {name} differs between the knobs files")
            allk[name] = val
    scans = VC.read_scans(a.scans)
    if any(s["split"] != "DEV" for s in scans):
        raise SystemExit("non-DEV scan in the scans table")
    groups, used = [], {"stock": {}}
    for cap, ks in sorted(need.items()):
        for k in sorted(ks):
            if k not in allk:
                raise SystemExit(f"knob set {k} is not in {[str(p) for p in a.knobs]}")
            used[k] = allk[k]
        groups.append({"name": f"r2a_sam_{cap}", "splits": ["DEV"], "captures": [cap], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "sam", "masks_src": f"{a.sam_dump.rstrip('/')}/{cap}", "dump_set": "EASY",
                       "knobs": sorted(ks), "budget": True})
    (a.out / "sam_needed.json").write_text(json.dumps({c: sorted(k) for c, k in need.items()}, indent=1))
    if not groups:
        print(json.dumps({"cells": 0, "note": "no short-listed configuration needs an F5 knob set"}))
        return
    plan = {"set": "EASY", "groups": groups}
    cells, summary = VC.build(scans, plan, used)
    C.write_cells(a.out / "cells_sam.tsv", cells)
    (a.out / "plan_sam.json").write_text(json.dumps(plan, indent=1))
    (a.out / "knobs_sam.json").write_text(json.dumps(used, indent=1))
    (a.out / "summary_sam.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({"cells": len(cells), "needed": {c: sorted(k) for c, k in need.items()}}))


if __name__ == "__main__":
    main()
