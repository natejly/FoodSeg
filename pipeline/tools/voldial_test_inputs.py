"""voldial_test_inputs: scans tables, plans, cells files and the dry check for the one TEST event of amendment A7 (docs/VOL_DIAL.md A7; the frozen file results/voldial/frozen.json was committed before this ran).

Run from the repo root after `bash scripts/voldial_test_inputs.sh results/voldial/test/inputs` (the lists):

  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_inputs build [--dir results/voldial/test/inputs] [--dump-tst $S/voldial/sam_dump_tst] [--dump-dev $S/voldial/sam_dump]
  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_inputs check [--dir results/voldial/test/inputs]

Groups: tst = the 28 TEST scenes; dvn = the five DEV scenes restored by the re-draw (A7 item 7); idk = three DEV scenes of rounds 1 to 2b (an identity check of the restricted F7 spec and of the budget-off cells against the
committed round-2b rows).  Cells (stock knob set only, budget flag 0, as the plan below says): GT masks at rungs B, P, NP and SAM masks at rung B, captures T0 / T2 / T6, both sensors.  The cells files:
cells_<g>_gt.tsv and cells_<g>_sam.tsv; TEST cells are built only with `--allow-test results/voldial/frozen.json`.  `check` writes inputs_check.json: counts per scene / capture / sensor / rung / masks, no DEV scene in a TEST file
and the reverse, scene category and split against results/voldial/easy_split_v2.tsv, 28 TEST scenes in 11 categories, no forbidden scene, unique cells.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from eval import voldial_cells as VC
from eval import voldial_common as C

S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
SPLIT = Path("results/voldial/easy_split_v2.tsv")
FROZEN = Path("results/voldial/frozen.json")
HULL = {"d": [2, 8], "m": [1, 8], "variants": ["on_carve", "only"], "free": False, "budget": False}
GROUPS = ("tst", "dvn", "idk")
LISTS = ("T0", "T2", "T6", "v3b_nom_T0", "v3b_nom_T2", "v3b_nom_T6")


def sids(d: Path, g: str) -> list[str]:
    return [x for x in (d / f"{g}_sids.txt").read_text().split() if x]


def plan(split: str, g: str, dump_root: str | None) -> dict:
    gs = [{"name": f"{g}_gt", "splits": [split], "captures": ["T0", "T2", "T6"], "sensors": ["ip", "v3b"], "rungs": ["B", "P", "NP"], "masks": "gt", "masks_src": "-", "knobs": ["stock"], "budget": False}]
    if dump_root:
        for cap in ("T0", "T2", "T6"):
            gs.append({"name": f"{g}_sam_{cap}", "splits": [split], "captures": [cap], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "sam", "masks_src": f"{dump_root.rstrip('/')}/{cap}", "dump_set": "EASY", "knobs": ["stock"], "budget": False})
    return {"set": "EASY", "groups": gs}


def run(*args) -> str:
    r = subprocess.run([sys.executable, "-m", *args], capture_output=True, text=True, env={"PYTHONPATH": "pipeline:.", "PATH": "/usr/bin:/bin"})
    if r.returncode:
        raise SystemExit(f"{' '.join(args)} failed:\n{r.stderr[-1500:]}")
    return r.stdout.strip()


def build(d: Path, dump_tst: str, dump_dev: str) -> dict:
    out: dict = {}
    for g in GROUPS:
        ids = set(sids(d, g))
        gd = d / f"lists_{g}"
        gd.mkdir(exist_ok=True)
        for n in LISTS:
            lines = [ln for ln in (d / "lists" / f"{n}.txt").read_text().splitlines() if ln.split("\t")[0] in ids]
            (gd / f"{n}.txt").write_text("\n".join(lines) + "\n")
            assert len(lines) == len(ids), (g, n, len(lines), len(ids))
        listarg = ",".join(f"{c}:{s}={gd}/{n}.txt" for c, s, n in (("T0", "ip", "T0"), ("T0", "v3b", "v3b_nom_T0"), ("T2", "ip", "T2"), ("T2", "v3b", "v3b_nom_T2"), ("T6", "ip", "T6"), ("T6", "v3b", "v3b_nom_T6")))
        run("tools.voldial_scans_table", "--lists", listarg, "--meta", str(SPLIT), "--scene-col", "scene_id", "--out", str(d / f"scans_{g}.tsv"))
        split = "TEST" if g == "tst" else "DEV"
        dump_root = dump_tst if g in ("tst", "dvn") else dump_dev
        (d / f"plan_{g}.json").write_text(json.dumps(plan(split, g, dump_root), indent=1))
        for kind, groups in (("gt", f"{g}_gt"), ("sam", f"{g}_sam_T0,{g}_sam_T2,{g}_sam_T6")):
            args = ["eval.voldial_cells", "build", "--scans", str(d / f"scans_{g}.tsv"), "--plan", str(d / f"plan_{g}.json"), "--knobs", "results/voldial/round1/inputs/knobs.json", "--groups", groups,
                    "--out", str(d / f"cells_{g}_{kind}.tsv"), "--summary", str(d / f"summary_{g}_{kind}.json")]
            if g == "tst":
                args += ["--allow-test", str(FROZEN)]
            out[f"{g}_{kind}"] = run(*args)
    (d / "hull_test.json").write_text(json.dumps(HULL, indent=1) + "\n")
    return out


def check(d: Path) -> dict:
    sp = pd.read_csv(SPLIT, sep="\t").set_index("scene_id")
    res: dict = {"files": {}, "problems": []}
    all_cells = {}
    for g in GROUPS:
        for kind in ("gt", "sam"):
            f = d / f"cells_{g}_{kind}.tsv"
            cells = C.read_cells(f)
            all_cells[(g, kind)] = cells
            per_scene = Counter(c.scene for c in cells)
            n_per = {"gt": 18, "sam": 6}[kind]
            rec = {"file": str(f), "cells": len(cells), "scenes": len(per_scene), "cells_per_scene": dict(Counter(per_scene.values())), "splits": dict(Counter(c.split for c in cells)),
                   "by_capture_sensor_rung_masks": {f"{cap}/{sen}/{rung}/{m}": n for (cap, sen, rung, m), n in sorted(Counter((c.capture, c.sensor, c.rung, c.masks) for c in cells).items())},
                   "knobs": dict(Counter(c.knob for c in cells)), "budget_flags": dict(Counter(int(c.budget) for c in cells)), "unique_tags_per_scene": len({(c.celltag, c.scene) for c in cells}) == len(cells)}
            ids = set(sids(d, g))
            if set(per_scene) != ids:
                res["problems"].append(f"{f.name}: scene set differs from {g}_sids.txt")
            if any(n != n_per for n in per_scene.values()):
                res["problems"].append(f"{f.name}: not {n_per} cells per scene")
            for c in cells:
                try:
                    C.check_scene(c.scene)
                except Exception as e:                                                         # noqa: BLE001
                    res["problems"].append(f"forbidden scene {c.scene}: {e}")
                want = sp.loc[c.scene, "split"]
                if c.split != want:
                    res["problems"].append(f"{f.name}: scene {c.scene} has split {c.split} in the cell, {want} in the split file")
                if not c.scan_dir.rstrip("/").endswith(c.scene):
                    res["problems"].append(f"{f.name}: scan dir {c.scan_dir} does not end with the scene {c.scene}")
                if c.knob != "stock" or c.budget:
                    res["problems"].append(f"{f.name}: cell {c.celltag}/{c.scene} is not stock / budget 0")
            if g == "tst":
                cats = {sp.loc[s, "category"] for s in per_scene}
                rec["categories"] = len(cats)
                if len(per_scene) != 28 or len(cats) != 11:
                    res["problems"].append(f"{f.name}: {len(per_scene)} scenes in {len(cats)} categories, not 28 in 11")
            if kind == "sam":
                rec["masks_src"] = sorted({c.masks_src for c in cells})
            res["files"][f"{g}_{kind}"] = rec
    tst = {c.scene for k in ("gt", "sam") for c in all_cells[("tst", k)]}
    dev = {c.scene for g in ("dvn", "idk") for k in ("gt", "sam") for c in all_cells[(g, k)]}
    res["no_dev_scene_in_a_test_file"] = bool(not (tst & dev)) and all(sp.loc[s, "split"] == "TEST" for s in tst)
    res["no_test_scene_in_a_dev_file"] = all(sp.loc[s, "split"] == "DEV" for s in dev)
    res["test_scenes"], res["test_categories"] = len(tst), len({sp.loc[s, "category"] for s in tst})
    res["dvn_scenes"] = sorted({c.scene for k in ("gt", "sam") for c in all_cells[("dvn", k)]})
    res["idk_scenes"] = sorted({c.scene for k in ("gt", "sam") for c in all_cells[("idk", k)]})
    res["tst_cells_total"] = sum(len(all_cells[("tst", k)]) for k in ("gt", "sam"))
    if not (res["no_dev_scene_in_a_test_file"] and res["no_test_scene_in_a_dev_file"]):
        res["problems"].append("a DEV scene is in a TEST file or the reverse")
    res["ok"] = not res["problems"]
    (d / "inputs_check.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp_ = ap.add_subparsers(dest="cmd", required=True)
    b = sp_.add_parser("build")
    b.add_argument("--dir", type=Path, default=Path("results/voldial/test/inputs"))
    b.add_argument("--dump-tst", default=f"{S}/voldial/sam_dump_tst")
    b.add_argument("--dump-dev", default=f"{S}/voldial/sam_dump")
    c = sp_.add_parser("check")
    c.add_argument("--dir", type=Path, default=Path("results/voldial/test/inputs"))
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build(a.dir, a.dump_tst, a.dump_dev), indent=1))
        r = check(a.dir)
    else:
        r = check(a.dir)
    print(json.dumps({k: r[k] for k in ("ok", "problems", "test_scenes", "test_categories", "tst_cells_total")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
