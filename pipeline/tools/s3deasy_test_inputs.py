"""s3deasy_test_inputs: the input lists of the second TEST event (docs/S3D_EASY.md A3 and the worker's reading A3.w 3 / 4): the 28 TEST scenes of EASY-single, built from the split file ONLY.

    python -m tools.s3deasy_test_inputs --out results/s3deasy/test_inputs [--root REPO]

Writes
  scenes_test.txt               the 28 scene ids (split TEST in results/voldial/easy_split_v2.tsv)
  gt_list_test.tsv              `scene<TAB>scan dir` of the iphone_v2 T0 scans (the RGB frames, the depth for the SAM 3D pointmap and the ground-truth instance masks of the GT-mask views): the input of `eval.s3deasy_views gt`
  cells_stock_T0_test.tsv       the 112 stock-capture cells the fits of the next stage need: EASY_T0_{ip,v3b}_B_{gt,sam}_stock of the 28 scenes (cells-file format of eval.voldial_common; split TEST; the chain's cells replay the SAM 3 dump
                                of this morning, $S/voldial/sam_dump_tst/T0); the ip cells scan `mf3d/gen/scans/<scene>` (iphone_v2), the v3b cells `mf3d/var/v3b_nom/stock/<scene>` (lidar_v3b nominal), as the first event's and the DEV cells do;
                                the first one per scene, EASY_T0_ip_B_sam_stock, is the replay that gives the chain's per-frame masks and the item
  inputs_check.json             the dry check: 28 scenes, 11 categories, all TEST by the split file, no DEV scene, none in s996000-s997999, the categories are exactly those of the two groups of A3 item 3, 112 cells that parse
Reads results/voldial/easy_split_v2.tsv (scene, category, split) and results/voldial/round1/inputs/dev_sids.txt (the DEV scene list, to prove there is no overlap).  No row of any result, no truth, nothing under results/voldial/test.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
FORBIDDEN = range(996000, 998000)
SENSORS = ("ip", "v3b")
MASKS = ("sam", "gt")
RUNG = "B"
CAPTURE = "T0"
DUMP = f"{S}/voldial/sam_dump_tst/T0"


# The scan folder of a scene depends on the sensor: iphone_v2 = `mf3d/gen/scans/<scene>`, lidar_v3b nominal = `mf3d/var/v3b_nom/stock/<scene>` (the folders of the first event's cells, results/voldial/test/inputs/cells_tst_{gt,sam}.tsv, and
# of the DEV cells, results/s3deasy/inputs/cells_stock_T0.tsv).  There is deliberately no default sensor: the defect of stage 2b (commit 7f76d854, repaired 2026-12-06, docs/S3D_EASY.md note of 2026-12-06) was one scan folder, the
# iphone_v2 one, written into the cell lines of EVERY sensor, so that the 56 lidar_v3b stock cells ran on the iphone_v2 scans.
SCAN_ROOT = {"ip": f"{S}/mf3d/gen/scans", "v3b": f"{S}/mf3d/var/v3b_nom/stock"}


def scan_dir(scene: str, sensor: str) -> str:
    return f"{SCAN_ROOT[sensor]}/{scene}"


def celltag(sensor: str, masks: str) -> str:
    return f"EASY_{CAPTURE}_{sensor}_{RUNG}_{masks}_stock"


def cell_line(scene: str, sensor: str, masks: str) -> str:
    """One line of the cells file (eval.voldial_common.format_cell): celltag, set, scan dir, capture, sensor, rung, masks, masks_src, knob, budget, split."""
    return "\t".join([celltag(sensor, masks), "EASY", scan_dir(scene, sensor), CAPTURE, sensor, RUNG, masks, DUMP if masks == "sam" else "-", "stock", "1", "TEST"])


def read_split(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def build(root: Path, out: Path) -> dict:
    from eval import s3deasy_freeze as FZ
    rows = read_split(root / "results/voldial/easy_split_v2.tsv")
    test = [r for r in rows if r["split"] == "TEST"]
    dev = {r["scene_id"] for r in rows if r["split"] == "DEV"}
    dev |= {ln.strip() for ln in (root / "results/voldial/round1/inputs/dev_sids.txt").read_text().splitlines() if ln.strip()}
    scenes = sorted(r["scene_id"] for r in test)
    cats = sorted({r["category"] for r in test})
    nums = [int(re.fullmatch(r"s(\d+)", s).group(1)) for s in scenes]
    checks = {
        "n_scenes": len(scenes), "n_scenes_unique": len(set(scenes)), "n_categories": len(cats), "categories": cats, "scenes_per_category": {c: sum(1 for r in test if r["category"] == c) for c in cats},
        "dev_overlap": sorted(set(scenes) & dev), "n_dev_scenes_in_split_or_list": len(dev), "in_forbidden_block": sorted(s for s, n in zip(scenes, nums) if n in FORBIDDEN),
        "all_split_TEST": all(r["split"] == "TEST" for r in test), "categories_equal_groups_of_A3": cats == sorted(set(FZ.GROUP_I) | set(FZ.GROUP_II)),
    }
    assert checks["n_scenes"] == 28 and checks["n_scenes_unique"] == 28, checks
    assert checks["n_categories"] == 11 and checks["categories_equal_groups_of_A3"], checks
    assert not checks["dev_overlap"] and not checks["in_forbidden_block"] and checks["all_split_TEST"], checks
    lines = [cell_line(sc, sensor, masks) for masks in MASKS for sensor in SENSORS for sc in scenes]
    checks["n_cells"] = len(lines)
    checks["scan_dir_parents"] = {sensor: sorted({str(Path(ln.split("\t")[2]).parent) for ln in lines if ln.split("\t")[4] == sensor}) for sensor in SENSORS}
    checks["celltags"] = sorted({ln.split("\t")[0] for ln in lines})
    out.mkdir(parents=True, exist_ok=True)
    (out / "scenes_test.txt").write_text("".join(f"{s}\n" for s in scenes))
    (out / "gt_list_test.tsv").write_text("".join(f"{s}\t{scan_dir(s, 'ip')}\n" for s in scenes))
    (out / "cells_stock_T0_test.tsv").write_text("\n".join(lines) + "\n")
    (out / "inputs_check.json").write_text(json.dumps(checks, indent=1) + "\n")
    return checks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    a = ap.parse_args(argv)
    c = build(a.root, a.out)
    print(f"{c['n_scenes']} TEST scenes in {c['n_categories']} categories, {c['n_cells']} cells {c['celltags']}; DEV overlap {c['dev_overlap']}; forbidden block {c['in_forbidden_block']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
