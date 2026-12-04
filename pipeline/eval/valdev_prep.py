"""VAL DEV layout (track MAIN/valdev; DEVELOPMENT set, NOT sealed): the scene lists and the scorer metadata of the validation plate scenes for the UNCHANGED frozen runner / scorer, and the
checks the chain runs before it starts.  Nothing here runs a method; it lists, counts, hashes and compares small json files.

    python -m eval.valdev_prep lists --ids val_plates_both.txt --stock-root R0 --t2-root R2 --out LISTDIR [--sset val]     LISTDIR/T0.txt, T2.txt (lines  <set><TAB><scan dir>, the frz_all.sh format)
    python -m eval.valdev_prep meta  --ids val_plates_both.txt --summary valcap_summary.json --out META.json               META.json for `frozen_score --meta` (the sealing kit's own builder, imported)
    python -m eval.valdev_prep check --ids IDS --lists LISTDIR --meta META.json [--summary S] [--out CHECK.json]            cluster side, before the chain: lists = ids, scan layouts, GT identical in the two captures,
                                                                                                                             every scored GT item has a metadata entry
Guards: a scene id must be a VALIDATION id (s992xxx / s993xxx; the scenes of docs/VAL_CAPTURE.md); anything else, in particular any CONFIRM scene, is refused before a path is built.
`frozen_seal.build_meta`, `check_scan`, `read_ids` and `frozen_score.check_truth_equal` / `load_gt` are imported unchanged.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from eval import frozen_score as FS
from eval import frozen_seal as FSEAL
from eval import kcal_e2e_plated as KP

VAL_ID = re.compile(r"^s99[23]\d{3}$")
N_STOCK, N_T2 = FSEAL.N_STOCK, FSEAL.N_T2                     # 24 stock frames, 32 frames with the 8 low frames


def read_val_ids(path) -> list[str]:
    """The scene ids of a list file (first field of each line), sorted; refuses a duplicate and any id that is not a validation id."""
    ids = FSEAL.read_ids(path)
    bad = [s for s in ids if not VAL_ID.match(s)]
    if bad:
        raise SystemExit(f"REFUSED: not validation scene ids (s992xxx / s993xxx): {bad[:5]} ({len(bad)})")
    return sorted(ids)


def make_lists(ids: list[str], stock_root, t2_root, out, sset: str = "val") -> dict:
    """LISTDIR/T0.txt (stock scans) and T2.txt (low-ring scans), the same scenes in the same order."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "T0.txt").write_text("".join(f"{sset}\t{Path(stock_root) / s}\n" for s in ids))
    (out / "T2.txt").write_text("".join(f"{sset}\t{Path(t2_root) / s}\n" for s in ids))
    return {"n": len(ids), "T0": FSEAL.sha256_file(out / "T0.txt"), "T2": FSEAL.sha256_file(out / "T2.txt")}


def make_meta(ids: list[str], summary: dict) -> dict:
    """META.json of the listed scenes from valcap_summary.json (the validation set's capture summary), by the sealing kit's own builder (`frozen_seal.build_meta`).  The summary must be the val one."""
    if summary.get("set") != "val":
        raise SystemExit(f"REFUSED: the summary is of set {summary.get('set')!r}, not 'val'")
    meta = FSEAL.build_meta(ids, summary)
    for s in ids:
        if not summary["scenes"][s].get("in_both_list", True):
            raise SystemExit(f"REFUSED: scene {s} is not marked as passing both captures in the summary")
    return meta


def read_two_col(path) -> dict[str, tuple[str, str]]:
    return FSEAL.read_two_col(path)


def check(ids: list[str], lists_dir, meta: dict, summary: dict | None = None) -> dict:
    """{scene: [problems]} (empty dict = fine) plus counts.  Lists = ids, both scan dirs exist with 24 / 32 frames, per-frame GT masks and instances.json exist, the scored GT items are identical in the two
    captures (the scorer's M0), each scored GT item has a metadata entry, and (with the summary) the item lists of summary and gt.json agree."""
    lists_dir = Path(lists_dir)
    t0, t2 = read_two_col(lists_dir / "T0.txt"), read_two_col(lists_dir / "T2.txt")
    probs: dict[str, list[str]] = {}
    top: list[str] = []
    if set(t0) != set(ids) or set(t2) != set(ids):
        top.append(f"lists differ from the ids: T0 only {sorted(set(t0) - set(ids))[:3]}, ids only {sorted(set(ids) - set(t0))[:3]}, T2 only {sorted(set(t2) - set(ids))[:3]}")
    if list(t0) != list(t2):
        top.append("T0 and T2 do not list the scenes in the same order")
    n_items = 0
    for s in ids:
        pr: list[str] = []
        if s not in t0 or s not in t2:
            probs[s] = ["not in the lists"]
            continue
        d0, d2 = Path(t0[s][1]), Path(t2[s][1])
        pr += [f"stock: {p}" for p in FSEAL.check_scan(d0, N_STOCK)] + [f"t2: {p}" for p in FSEAL.check_scan(d2, N_T2)]
        for tag, d, n in (("stock", d0, N_STOCK), ("t2", d2, N_T2)):
            k = FSEAL.n_files(d / "gt" / "masks", ".png")
            if k != n:
                pr.append(f"{tag}: gt/masks holds {k} png files, expected {n}")
            if not (d / "gt" / "masks" / "instances.json").is_file():
                pr.append(f"{tag}: gt/masks/instances.json missing")
            if not (d / "gt" / "points.npz").is_file():
                pr.append(f"{tag}: gt/points.npz missing")
        if not pr:
            try:
                g0, g2 = FS.load_gt(d0), FS.load_gt(d2)
                FS.check_truth_equal(g0, g2, s)
                truth, _ = KP.gt_rows(g0)
                n_items += len(truth)
                for gid in truth:
                    if f"{s}:{gid}" not in meta.get("items", {}):
                        pr.append(f"scored GT item {s}:{gid} has no metadata entry")
                if s not in meta.get("scenes", {}):
                    pr.append("scene not in META.json")
                if summary is not None:
                    sm = {int(i["id"]) for i in summary["scenes"][s].get("items", [])}
                    gi = {int(i["id"]) for i in g0["items"]}
                    if sm != gi:
                        pr.append(f"summary items {sorted(sm)} != gt.json items {sorted(gi)}")
            except Exception as e:                                                                    # noqa: BLE001
                pr.append("gt check: " + repr(e)[:200])
        if pr:
            probs[s] = pr
    return {"n_scenes": len(ids), "n_scored_gt_items": n_items, "top_level": top, "scenes_with_problems": probs, "ok": not top and not probs}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lists", "meta", "check"])
    ap.add_argument("--ids", type=Path, required=True)
    ap.add_argument("--stock-root", type=Path)
    ap.add_argument("--t2-root", type=Path)
    ap.add_argument("--sset", default="val")
    ap.add_argument("--summary", type=Path)
    ap.add_argument("--lists", type=Path)
    ap.add_argument("--meta", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    ids = read_val_ids(a.ids)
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
        print(f"valdev check: {res['n_scenes']} scenes, {res['n_scored_gt_items']} scored GT items, {'OK' if res['ok'] else 'PROBLEMS'}", flush=True)
        for s, pr in list(res["scenes_with_problems"].items())[:10]:
            print(" ", s, pr[:3])
        for t in res["top_level"]:
            print(" ", t)
        sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
