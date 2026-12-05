"""voldial_cells: build the cells file of a round of the volume-dial study from a scans table and a plan (docs/VOL_DIAL.md sections 0.2, 0.5, 0.6).  Pure python (no foodscan, no open3d): run it anywhere.

    python -m eval.voldial_cells build --scans SCANS.tsv --plan PLAN.json --out CELLS.tsv [--knobs KNOBS.json] [--groups NAME[,NAME]] [--allow-test FROZEN.json] [--summary SUMMARY.json]
    python -m eval.voldial_cells default-plan --round 1|2a|val --set NAME [--sam-dump ROOT] --out PLAN.json      (--sam-dump: the SAM cells read <ROOT>/<capture>/<set>/<scene>.npz, groups r1_sam_T0 / r1_sam_T2 / r1_sam_T6)
    python -m eval.voldial_cells knobs --round 2a --out KNOBS.json

SCANS.tsv: tab separated WITH a header line; required columns  scene  scan_dir  capture  sensor  split  category  object   (optional: set).  One line per scan directory (one capture x sensor of one object):
    capture T0 / T2 / T6, sensor ip / v3b, split DEV / TEST (the split of the OBJECTS, as MAIN/mf3d's hand-off gives it) / VAL / REAL, category = the food category (the bootstrap cluster).
PLAN.json: {"set": "EASY", "groups": [{"name": ..., "splits": ["DEV"], "captures": [...], "sensors": [...], "rungs": ["B", "P", "NP"], "masks": "gt|sam|samdir", "masks_src": "-" | dump root | template with {scene},
            "dump_set": (sam only: sub-directory of the dump, default the plan's set), "knobs": ["stock", ...], "budget": true,
            "skip_inapplicable": (optional: drop, and list in the summary, the (knob set, rung) pairs that cannot be resolved, e.g. a refine order at P / NP; default: such a pair is an error)}]}
The builder refuses (never silently drops) a scene of the forbidden range s996000-s997999, a TEST cell without --allow-test FROZEN.json (and any knob set outside that file's), an unknown knob set, a knob set that cannot
be resolved at the rung (refine_order other than source at P / NP), and a group that selects no scan.  Output: the cells file of eval.voldial_common and a summary JSON (cells per group, scenes, categories).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from eval import voldial_common as C
from eval import voldial_knobs as K

REQUIRED = ("scene", "scan_dir", "capture", "sensor", "split", "category", "object")


def read_scans(path) -> list[dict]:
    with open(path, newline="") as fh:
        rd = csv.DictReader(fh, delimiter="\t")
        miss = [c for c in REQUIRED if c not in (rd.fieldnames or [])]
        if miss:
            raise ValueError(f"{path}: missing columns {miss}; need {REQUIRED}")
        rows = [{k: (v or "").strip() for k, v in r.items()} for r in rd]
    seen = set()
    for r in rows:
        key = (r["scene"], r["capture"], r["sensor"])
        if key in seen:
            raise ValueError(f"{path}: duplicate scan {key}")
        seen.add(key)
        if r["scene"] != Path(r["scan_dir"]).name:
            raise ValueError(f"{path}: scene {r['scene']} is not the directory name of {r['scan_dir']}")
        C.check_scene(r["scene"])
    by_obj: dict = {}
    for r in rows:
        by_obj.setdefault(r["object"], set()).add(r["split"])
    both = sorted(o for o, sp in by_obj.items() if {"DEV", "TEST"} <= sp)
    if both:                                                                       # an object (asset) is on one side of the DEV / TEST split only
        raise ValueError(f"{path}: objects in both DEV and TEST: {both[:5]}{' ...' if len(both) > 5 else ''} (the split is of objects; asset groups stay together)")
    return rows


def build(scans: list[dict], plan: dict, knobs: dict, allow_test=None) -> tuple[list[C.Cell], dict]:
    set_ = plan.get("set", "EASY")
    cells: list[C.Cell] = []
    seen: set = set()
    summary: dict = {"set": set_, "groups": {}}
    for g in plan["groups"]:
        sel = [s for s in scans if s["split"] in g["splits"] and s["capture"] in g["captures"] and s["sensor"] in g["sensors"]]
        if not sel:
            raise ValueError(f"group {g['name']!r} selects no scan (splits {g['splits']}, captures {g['captures']}, sensors {g['sensors']})")
        masks = g.get("masks", "gt")
        skipped: list = []
        for name in g["knobs"]:
            if name not in knobs:
                raise ValueError(f"group {g['name']!r}: knob set {name!r} is not defined")
            for rung in g["rungs"]:
                try:
                    K.resolve(knobs[name], "gt" if masks == "gt" else "sam", rung)
                except ValueError:
                    if not g.get("skip_inapplicable"):
                        raise                                                            # a set that cannot be resolved at this rung (refine order at P / NP) is an error unless the group says to skip it
                    skipped.append(f"{name}@{rung}")
        n0 = len(cells)
        for s in sel:
            for rung in g["rungs"]:
                for name in g["knobs"]:
                    if f"{name}@{rung}" in skipped:
                        continue
                    src = g.get("masks_src", "-")
                    cset = (g.get("dump_set") or set_) if masks == "sam" else set_
                    c = C.Cell(C.celltag_of(cset, s["capture"], s["sensor"], rung, masks, name), cset, s["scan_dir"], s["capture"], s["sensor"], rung, masks, src, name, bool(g.get("budget", False)), s["split"])
                    if (c.celltag, c.scene) in seen:
                        prev = next(x for x in cells if x.celltag == c.celltag and x.scene == c.scene)
                        if prev != c:                                                      # the same cell asked for twice with different settings (e.g. the budget flag): never merged silently
                            raise ValueError(f"group {g['name']!r}: cell {c.celltag}/{c.scene} is already in the plan with different settings ({prev} vs {c}); the budget flag is not part of the cell tag")
                        continue
                    seen.add((c.celltag, c.scene))
                    cells.append(c)
        summary["groups"][g["name"]] = {"skipped_inapplicable": skipped, "cells": len(cells) - n0, "scans": len(sel), "scenes": len({s["scene"] for s in sel}), "categories": len({s["category"] for s in sel}),
                                        "objects": len({s["object"] for s in sel}), "rungs": g["rungs"], "knobs": g["knobs"], "masks": masks}
    fz = C.check_test_gate(cells, allow_test)
    C.check_test_knobs(cells, knobs, fz)
    summary["n_cells"] = len(cells)
    summary["test_gate"] = {"frozen_sha256": fz["sha256"], "allowed_knobs": fz["allowed_knobs"]} if fz else None
    return cells, summary


def default_plan(round_: str, set_: str, sam_dump: str | None = None) -> dict:
    """The cells declared in docs/VOL_DIAL.md: round 1 (every capture x sensor x rung with GT masks, plus the SAM cells at rung B, stock knobs, budget on), round 2a (DEV, GT masks, rung B, T2 and T6, both sensors, every
    single-family knob set, budget off), val (the validation plates for guard G4: GT masks, T2, iphone_v2, rung B, budget off; the `knobs` list is to be filled with the shortlist)."""
    if round_ == "1":
        gs = [{"name": "r1_gt", "splits": ["DEV"], "captures": ["T0", "T2", "T6"], "sensors": ["ip", "v3b"], "rungs": ["B", "P", "NP"], "masks": "gt", "masks_src": "-", "knobs": ["stock"], "budget": True}]
        if sam_dump:
            # one group and one dump root PER CAPTURE: a dump file is keyed by the scene id only (<root>/<set>/<scene>.npz), and the three captures of a scene have different frames; the two sensors of a capture share
            # the RGB frames (the lidar_v3b scan links the base scan's RGB), so they share the dump of that capture
            for cap in ("T0", "T2", "T6"):
                gs.append({"name": f"r1_sam_{cap}", "splits": ["DEV"], "captures": [cap], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "sam", "masks_src": f"{sam_dump.rstrip('/')}/{cap}", "dump_set": set_, "knobs": ["stock"],
                           "budget": True})
        return {"set": set_, "groups": gs}
    if round_ == "2a":
        return {"set": set_, "groups": [{"name": "r2a_gt", "splits": ["DEV"], "captures": ["T2", "T6"], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "gt", "masks_src": "-",
                                         "knobs": list(K.round2a_knobsets()), "budget": False}]}
    if round_ == "val":
        return {"set": set_, "groups": [{"name": "val_gt", "splits": ["VAL"], "captures": ["T2"], "sensors": ["ip"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "knobs": ["stock"], "budget": False}]}
    raise ValueError(f"unknown round {round_!r}")


def cmd_build(a) -> None:
    scans = read_scans(a.scans)
    plan = json.loads(Path(a.plan).read_text())
    if a.groups:
        want = set(a.groups.split(","))
        have = {g["name"] for g in plan["groups"]}
        if want - have:
            raise ValueError(f"groups {sorted(want - have)} are not in the plan (it has {sorted(have)})")
        plan = {**plan, "groups": [g for g in plan["groups"] if g["name"] in want]}
    knobs = json.loads(Path(a.knobs).read_text()) if a.knobs else {"stock": {}, **K.round2a_knobsets()}
    for name, over in knobs.items():
        K.validate(over)
    cells, summary = build(scans, plan, knobs, a.allow_test)
    C.write_cells(a.out, cells)
    if a.summary:
        Path(a.summary).write_text(json.dumps(summary, indent=1))
    print(json.dumps({"cells": len(cells), **{k: v["cells"] for k, v in summary["groups"].items()}}))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--scans", type=Path, required=True)
    b.add_argument("--plan", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--knobs", type=Path, default=None, help="knobs file {name: overrides}; default: stock + the declared round-2a sets")
    b.add_argument("--allow-test", type=Path, default=None)
    b.add_argument("--groups", default=None, help="only these groups of the plan (e.g. r1_sam_T0,r1_sam_T2,r1_sam_T6 for the SAM-mask batch of round 1)")
    b.add_argument("--summary", type=Path, default=None)
    d = sp.add_parser("default-plan")
    d.add_argument("--round", required=True, choices=["1", "2a", "val"])
    d.add_argument("--set", required=True)
    d.add_argument("--sam-dump", default=None)
    d.add_argument("--out", type=Path, required=True)
    k = sp.add_parser("knobs")
    k.add_argument("--round", required=True, choices=["2a"])
    k.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        cmd_build(a)
    elif a.cmd == "default-plan":
        a.out.write_text(json.dumps(default_plan(a.round, a.set, a.sam_dump), indent=1))
    else:
        a.out.write_text(json.dumps({"stock": {}, **{k: v for k, v in K.round2a_knobsets().items() if k != "stock"}}, indent=1))


if __name__ == "__main__":
    main()
