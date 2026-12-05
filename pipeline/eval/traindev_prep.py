"""TRAIN DEV layout (track MAIN/traindev; DEVELOPMENT set, NOT sealed; docs/TRAIN_DEV.md): the scene lists and the scorer metadata of the train plate scenes for the UNCHANGED frozen runner / scorer, and the checks
the chain runs before it starts.  Nothing here runs a method; it lists, counts, hashes and compares small json files.  A thin layer over `eval.valdev_prep` (imported unchanged: the lists, the scan-layout
and truth-identity checks): only the scene-id guard and the summary's set check are the train ones.

    python -m eval.traindev_prep lists --ids train_plates_both.txt --stock-root R0 --t2-root R2 --out LISTDIR [--sset train]   LISTDIR/T0.txt, T2.txt (lines  <set><TAB><scan dir>, the frz_all.sh format)
    python -m eval.traindev_prep meta  --ids train_plates_both.txt --summary traincap_summary.json --out META.json            META.json for `frozen_score --meta` (the sealing kit's own builder, imported)
    python -m eval.traindev_prep check --ids IDS --lists LISTDIR --meta META.json [--summary S] [--out CHECK.json]             cluster side, before the chain: lists = ids, scan layouts, GT identical in the two captures,
                                                                                                                              every scored GT item has a metadata entry, summary items = gt.json items
Guards: a scene id must be a TRAIN id (s994xxx / s995xxx, `eval.traincap.TRAIN_SID_RANGE`); anything else, in particular any CONFIRM, validation or CONFIRM-2 scene, is refused before a path is built.  The summary must be
the train capture's (`"set": "train"`) and every listed scene must be marked `in_both_list`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from eval import frozen_seal as FSEAL
from eval import valdev_prep as VP

TRAIN_ID = re.compile(r"^s99[45]\d{3}$")
N_STOCK, N_T2 = VP.N_STOCK, VP.N_T2


def read_train_ids(path) -> list[str]:
    """The scene ids of a list file (first field of each line), sorted; refuses a duplicate and any id that is not a train id."""
    ids = FSEAL.read_ids(path)
    bad = [s for s in ids if not TRAIN_ID.match(s)]
    if bad:
        raise SystemExit(f"REFUSED: not train scene ids (s994xxx / s995xxx): {bad[:5]} ({len(bad)})")
    return sorted(ids)


def make_lists(ids: list[str], stock_root, t2_root, out, sset: str = "train") -> dict:
    return VP.make_lists(ids, stock_root, t2_root, out, sset)


def make_meta(ids: list[str], summary: dict) -> dict:
    """META.json of the listed scenes from traincap_summary.json by the sealing kit's own builder (`frozen_seal.build_meta`).  The summary must be the train one."""
    if summary.get("set") != "train":
        raise SystemExit(f"REFUSED: the summary is of set {summary.get('set')!r}, not 'train'")
    meta = FSEAL.build_meta(ids, summary)
    for s in ids:
        if not summary["scenes"][s].get("in_both_list", True):
            raise SystemExit(f"REFUSED: scene {s} is not marked as passing both captures in the summary")
    return meta


def check(ids: list[str], lists_dir, meta: dict, summary: dict | None = None) -> dict:
    """{scene: [problems]} (empty dict = fine) plus counts: `eval.valdev_prep.check` unchanged."""
    return VP.check(ids, lists_dir, meta, summary)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lists", "meta", "check"])
    ap.add_argument("--ids", type=Path, required=True)
    ap.add_argument("--stock-root", type=Path)
    ap.add_argument("--t2-root", type=Path)
    ap.add_argument("--sset", default="train")
    ap.add_argument("--summary", type=Path)
    ap.add_argument("--lists", type=Path)
    ap.add_argument("--meta", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    ids = read_train_ids(a.ids)
    if a.cmd == "lists":
        print(json.dumps(make_lists(ids, a.stock_root, a.t2_root, a.out, a.sset)))
    elif a.cmd == "meta":
        meta = make_meta(ids, json.loads(a.summary.read_text()))
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(meta, indent=1))
        print(f"META.json: {len(meta['scenes'])} scenes, {len(meta['items'])} items -> {a.out}")
    else:
        meta = json.loads(a.meta.read_text())
        summary = json.loads(a.summary.read_text()) if a.summary else None
        res = check(ids, a.lists, meta, summary)
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(res, indent=1))
        print(f"traindev check: {res['n_scenes']} scenes, {res['n_scored_gt_items']} scored GT items, {'OK' if res['ok'] else 'PROBLEMS'}", flush=True)
        for s, pr in list(res["scenes_with_problems"].items())[:10]:
            print(" ", s, pr[:3])
        for t in res["top_level"]:
            print(" ", t)
        sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
