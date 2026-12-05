"""s3deasy_inputs: the input lists of the SAM 3D runs of docs/S3D_EASY.md (DEV scenes only), built from committed round-1 files.

    python -m tools.s3deasy_inputs --out results/s3deasy/inputs

Writes (all DEV; no TEST scene, list or row is read: the sources are results/voldial/round1/inputs/{dev_sids.txt, cells.tsv}, results/voldial/round1/r1_items.csv and the five restored DEV scene ids of docs/S3D_EASY.md 0.3):
  cells_replay_T0_ip_B_sam.tsv   the round-1 cells (T0, iphone_v2, rung B, SAM masks, stock knob set) of the 46 DEV scenes: the replay of the SAM 3 dump that gives the chain's per-frame masks
  gt_list.tsv / gt_list_added.tsv `scene<TAB>scan dir` of the iphone_v2 T0 scans of the 46 DEV scenes / of the five scenes restored later (GT masks only)
  sam_items_T0.csv               scene, item_id (pipeline instance id), scan_dir of the scored SAM item of every scene (round 1's SAM rows, T0, ip, B, `scored`; the same ids at v3b: checked)
  cells_stock_T0.tsv             the round-1 cells (T0, stock knobs, both sensors) the fits need: GT masks at rungs B, P, NP and SAM masks at rung B (368 cells = 276 + 92)
  smoke_scenes.txt               the two scenes of the smoke test (s998001 apple; s998043 kiwi, whose SAM replay also has a phantom instance)
  inputs_check.json              counts and the checks
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
ADDED = ("s998044", "s998050", "s998053", "s998054", "s998064")
SMOKE = ("s998001", "s998043")
FORBIDDEN = range(996000, 998000)


def scan_dir(scene: str) -> str:
    return f"{S}/mf3d/gen/scans/{scene}"


def build(root: Path, out: Path) -> dict:
    r1 = root / "results/voldial/round1"
    dev = [ln.strip() for ln in (r1 / "inputs/dev_sids.txt").read_text().splitlines() if ln.strip()]
    assert len(dev) == 46 and len(set(dev)) == 46
    for sc in list(dev) + list(ADDED):
        assert int(sc[1:]) not in FORBIDDEN, sc
    cells = [ln for ln in (r1 / "inputs/cells.tsv").read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    keep = []
    for ln in cells:
        p = ln.split("\t")
        celltag, scan, capture, sensor, rung, masks, knob, split = p[0], p[2], p[3], p[4], p[5], p[6], p[8], p[10]
        if capture == "T0" and sensor == "ip" and rung == "B" and masks == "sam" and knob == "stock":
            assert split == "DEV", ln
            keep.append(ln)
    assert len(keep) == 46 and {Path(ln.split("\t")[2]).name for ln in keep} == set(dev)
    items = pd.read_csv(r1 / "r1_items.csv", low_memory=False)
    s = items[(items["masks"] == "sam") & (items["capture"] == "T0") & (items["rung"] == "B") & (items["knob"] == "stock") & items["scored"].astype(bool)]
    ip, v3b = s[s["sensor"] == "ip"], s[s["sensor"] == "v3b"]
    assert len(ip) == 46 and set(ip["scene"]) == set(dev) and not ip.duplicated("scene").any()
    same_ids = bool(ip.set_index("scene")["item_id"].astype(int).sort_index().equals(v3b.set_index("scene")["item_id"].astype(int).sort_index()))
    out.mkdir(parents=True, exist_ok=True)
    (out / "cells_replay_T0_ip_B_sam.tsv").write_text("\n".join(keep) + "\n")
    (out / "gt_list.tsv").write_text("".join(f"{sc}\t{scan_dir(sc)}\n" for sc in dev))
    (out / "gt_list_added.tsv").write_text("".join(f"{sc}\t{scan_dir(sc)}\n" for sc in ADDED))
    ip = ip.sort_values("scene")
    (out / "sam_items_T0.csv").write_text("scene,item_id,scan_dir\n" + "".join(f"{r.scene},{int(r.item_id)},{scan_dir(r.scene)}\n" for r in ip.itertuples()))
    (out / "smoke_scenes.txt").write_text("\n".join(SMOKE) + "\n")
    stock = []
    for ln in cells:
        q = ln.split("\t")
        capture, sensor, rung, masks, knob, split = q[3], q[4], q[5], q[6], q[8], q[10]
        if capture == "T0" and knob == "stock" and ((masks == "gt") or (masks == "sam" and rung == "B")):
            assert split == "DEV", ln
            stock.append(ln)
    assert {Path(ln.split("\t")[2]).name for ln in stock} == set(dev)
    (out / "cells_stock_T0.tsv").write_text("\n".join(stock) + "\n")
    chk = {"dev_scenes": len(dev), "added_scenes": len(ADDED), "replay_cells": len(keep), "stock_cells_T0": len(stock), "stock_cells_gt": sum(1 for ln in stock if ln.split("\t")[6] == "gt"), "stock_cells_sam": sum(1 for ln in stock if ln.split("\t")[6] == "sam"), "sam_items_ip": int(len(ip)), "sam_item_ids_equal_at_v3b": same_ids,
           "smoke": list(SMOKE), "smoke_in_dev": all(x in dev for x in SMOKE), "forbidden_block_touched": False, "test_rows_read": False}
    (out / "inputs_check.json").write_text(json.dumps(chk, indent=1))
    return chk


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("results/s3deasy/inputs"))
    ap.add_argument("--root", type=Path, default=Path("."))
    a = ap.parse_args(argv)
    print(json.dumps(build(a.root, a.out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
