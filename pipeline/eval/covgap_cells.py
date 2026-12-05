"""covgap_cells: the inputs of E-sim of the coverage-gap track (docs/COV_GAP.md 0.3 and 0.8): the subset manifest, the cells files and their dry check.  DEV scenes of EASY-single only.

    python -m eval.covgap_cells build --mirror DIR [--out DIR] [--sub-root PATH] [--scans-table FILE] [--dev-sids FILE] [--split-table FILE]
    python -m eval.covgap_cells check [--out DIR] [--sub-root PATH]
    python -m eval.covgap_cells t0gaps [--out DIR] [--r1-items FILE] [--mirror DIR]

`--mirror` = a local read-only copy of `frames.jsonl`, `gt.json`, `meta.json` of the 92 T0 scans of round 1 (same relative paths below `$S/mf3d/`), which `tools`-free `ssh tar` makes; nothing else of a scan is needed to decide
which frames are kept.  Outputs (default results/covgap/sim/inputs/):
  subsets.tsv      one row per (sensor, scene, gap, placement): subset_dir, src_dir, src_frames_sha256, n_frames, n_kept, kept (comma list of frame positions), nominal / actual / full gap, a0, sector start, edge margin, centre
  cells_esim.tsv   2392 cells in the format of eval.voldial_common: rung B for every subset (46 x 2 x 21 = 1932), rung NP for gap 0 and gap 150 (46 x 2 x 5 = 460); GT masks, T0, knob stock, budget 0, split DEV
  cells_gate.tsv   identity gate (b): the gap-0 cells (rungs B and NP, both sensors) of four DEV scenes (GATE_SCENES); cells_smoke.tsv: subset smoke cells of the same batch (see `smoke_cells`)
  summary.json     counts; dry_check.json (`check`): counts, DEV only, categories from the split table, forbidden range, sealed names, the subsets re-derived from the mirror
The category of a scene is read from results/voldial/easy_split_v2.tsv (scene -> object -> category); only its DEV rows are kept in memory, the TEST rows are skipped at read time and never printed.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from eval import covgap_subset as CS
from eval import voldial_common as VC

S_ROOT = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
SUB_ROOT = f"{S_ROOT}/covgap/sub"
SCAN_PREFIX = f"{S_ROOT}/mf3d/"
OUT_DIR = Path("results/covgap/sim/inputs")
SCANS_TABLE = Path("results/voldial/round1/inputs/scans.tsv")
DEV_SIDS = Path("results/voldial/round1/inputs/dev_sids.txt")
SPLIT_TABLE = Path("results/voldial/easy_split_v2.tsv")
R1_ITEMS = Path("results/voldial/round1/r1_items.csv")
GATE_SCENES = ("s998000", "s998015", "s998046", "s998055")        # s998046: the one T0 scan whose stock gate falls back to plane closing in round 1 (gap > 210), so the second run is exercised
NP_GAPS = (0, 150)
SENSORS = ("ip", "v3b")
CAPTURE = "T0"
MANIFEST_COLS = ("sensor", "scene", "gap_deg", "placement", "subset_dir", "src_dir", "src_frames_sha256", "n_frames", "n_kept", "nominal_gap_deg", "actual_gap_deg", "full_gap_deg", "a0_deg",
                 "sector_start_deg", "edge_margin_deg", "centre_x", "centre_y", "centre_z", "n_not_normal", "kept")


def subset_dir(sub_root: str, sensor: str, scene: str, gap: int, placement: int) -> str:
    return f"{sub_root}/g{int(gap):03d}_p{int(placement)}/{sensor}/{scene}"


def celltag(sensor: str, rung: str, gap: int, placement: int) -> str:
    return f"COV_{CAPTURE}_{sensor}_{rung}_gt_stock_g{int(gap):03d}_p{int(placement)}"


def dev_split(path: Path = SPLIT_TABLE) -> dict:
    """{scene: (category, object)} of the DEV rows of the committed split file; the other rows are skipped while reading (counted, never kept or printed)."""
    dev, skipped = {}, 0
    for r in csv.DictReader(open(path), delimiter="\t"):
        if r["split"] == "DEV":
            dev[r["scene_id"]] = (r["category"], r["object"])
        else:
            skipped += 1
    return {"dev": dev, "n_other_rows_skipped": skipped}


def read_scans(path: Path = SCANS_TABLE) -> list[dict]:
    return [r for r in csv.DictReader(open(path), delimiter="\t") if r["capture"] == CAPTURE]


def mirror_dir(mirror: Path, scan_dir: str) -> Path:
    if not scan_dir.startswith(SCAN_PREFIX):
        raise ValueError(f"{scan_dir} is not below {SCAN_PREFIX}")
    return Path(mirror) / scan_dir[len(SCAN_PREFIX):]


# ------------------------------------------------------------------------------------------------------------------------------ build
def manifest_rows(mirror: Path, scans: list[dict], dev_sids: list[str], sub_root: str) -> list[dict]:
    rows = []
    want = set(dev_sids)
    for sc in sorted(scans, key=lambda r: (r["scene"], r["sensor"])):
        if sc["scene"] not in want:
            continue
        VC.check_scene(sc["scene"])
        md = mirror_dir(mirror, sc["scan_dir"])
        frames = CS.read_rows(md / "frames.jsonl")
        sha = CS.sha256_file(md / "frames.jsonl")
        o = CS.item_centre_from_gt(json.loads((md / "gt.json").read_text()))        # simulated scans: about the ground-truth item (docs/COV_GAP.md 0.8.11)
        for g, j in CS.grid("sim"):
            rec = CS.subset(frames, g, j, CS.STEP_DEG["sim"], o)
            rows.append({"sensor": sc["sensor"], "scene": sc["scene"], "gap_deg": g, "placement": j, "subset_dir": subset_dir(sub_root, sc["sensor"], sc["scene"], g, j), "src_dir": sc["scan_dir"],
                         "src_frames_sha256": sha, "n_frames": rec["n_frames"], "n_kept": rec["n_kept"], "nominal_gap_deg": g, "actual_gap_deg": rec["actual_gap_deg"], "full_gap_deg": rec["full_gap_deg"],
                         "a0_deg": rec["a0_deg"], "sector_start_deg": "" if rec["sector_start_deg"] is None else rec["sector_start_deg"],
                         "edge_margin_deg": "" if rec["edge_margin_deg"] is None else rec["edge_margin_deg"], "centre_x": rec["centre"][0], "centre_y": rec["centre"][1], "centre_z": rec["centre"][2],
                         "n_not_normal": rec["n_not_normal"], "kept": ",".join(str(i) for i in rec["kept"])})
    return rows


def cells_from(rows: list[dict], gate: bool = False) -> list[VC.Cell]:
    out = []
    for r in rows:
        g, j = int(r["gap_deg"]), int(r["placement"])
        if gate and (g != 0 or r["scene"] not in GATE_SCENES):
            continue
        rungs = ["B"] + (["NP"] if g in NP_GAPS else [])
        if gate:
            rungs = ["B", "NP"]
        for rung in rungs:
            out.append(VC.Cell(celltag(r["sensor"], rung, g, j), "COV", r["subset_dir"], CAPTURE, r["sensor"], rung, "gt", "-", "stock", False, "DEV"))
    return out


def smoke_cells(rows: list[dict]) -> list[VC.Cell]:
    """Subset smoke cells of the gate batch (docs/COV_GAP.md 0.8.9 is about gap 0; these check the machinery where frames are really dropped): for every gate scene the placement of gap 150 that keeps the fewest
    frames, rungs B and NP, both sensors (NP needs `eval.lowring_run.check_scan` to pass on a non-trivial `gt_frame_map`; at 4 to 13 kept frames these cells also exercise the `<n> views < 8` and the `gap > 210`
    branches of the gate); plus, at rung B, the two (scene, placement) of gap 180 that keep the fewest frames (1 to 3 frames: expected error cells, `ValueError('high <= 0')`), both sensors."""
    out = []
    ip = [r for r in rows if r["sensor"] == "ip"]
    for sc in GATE_SCENES:
        r = min((r for r in ip if r["scene"] == sc and int(r["gap_deg"]) == 150), key=lambda r: (int(r["n_kept"]), int(r["placement"])))
        for sensor in SENSORS:
            for rung in ("B", "NP"):
                out.append(VC.Cell(celltag(sensor, rung, 150, int(r["placement"])), "COV", subset_dir(r["subset_dir"].rsplit("/g", 1)[0], sensor, sc, 150, int(r["placement"])), CAPTURE, sensor, rung, "gt", "-", "stock", False, "DEV"))
    few = sorted((r for r in ip if int(r["gap_deg"]) == 180), key=lambda r: (int(r["n_kept"]), r["scene"], int(r["placement"])))[:2]
    for r in few:
        for sensor in SENSORS:
            out.append(VC.Cell(celltag(sensor, "B", 180, int(r["placement"])), "COV", subset_dir(r["subset_dir"].rsplit("/g", 1)[0], sensor, r["scene"], 180, int(r["placement"])), CAPTURE, sensor, "B", "gt", "-", "stock", False, "DEV"))
    return out


def write_tsv(path: Path, rows: list[dict], cols) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cols), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_manifest(path: Path) -> list[dict]:
    return list(csv.DictReader(open(path), delimiter="\t"))


def cmd_build(a) -> None:
    sids = [ln.strip() for ln in Path(a.dev_sids).read_text().splitlines() if ln.strip()]
    split = dev_split(a.split_table)["dev"]
    not_dev = [s for s in sids if s not in split]
    if not_dev:
        raise SystemExit(f"scenes that are not DEV in the split table: {not_dev[:5]}")
    scans = read_scans(a.scans_table)
    rows = manifest_rows(a.mirror, scans, sids, a.sub_root)
    a.out.mkdir(parents=True, exist_ok=True)
    write_tsv(a.out / "subsets.tsv", rows, MANIFEST_COLS)
    cells = cells_from(rows)
    VC.write_cells(a.out / "cells_esim.tsv", cells)
    VC.write_cells(a.out / "cells_gate.tsv", cells_from(rows, gate=True))
    VC.write_cells(a.out / "cells_smoke.tsv", smoke_cells(rows))
    VC.write_cells(a.out / "cells_gate_batch.tsv", cells_from(rows, gate=True) + smoke_cells(rows))          # the file of the gate batch cvg_gate: identity cells + smoke cells
    summ = {"scenes": len(sids), "sensors": list(SENSORS), "subsets": len(rows), "cells_esim": len(cells), "cells_gate": len(cells_from(rows, gate=True)), "cells_smoke": len(smoke_cells(rows)), "gate_scenes": list(GATE_SCENES),
            "cells_by_rung": {r: sum(1 for c in cells if c.rung == r) for r in ("B", "NP")}, "sub_root": a.sub_root}
    (a.out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ))


# ------------------------------------------------------------------------------------------------------------------------------ dry check
def cmd_check(a) -> int:
    rows = read_manifest(a.out / "subsets.tsv")
    cells = VC.read_cells(a.out / "cells_esim.tsv")
    gate = VC.read_cells(a.out / "cells_gate.tsv")
    smoke = VC.read_cells(a.out / "cells_smoke.tsv")
    sp = dev_split()
    dev = sp["dev"]
    sids = [ln.strip() for ln in DEV_SIDS.read_text().splitlines() if ln.strip()]
    chk: dict = {"counts": {"scenes": len(sids), "subsets": len(rows), "cells_esim": len(cells), "cells_gate": len(gate), "cells_smoke": len(smoke),
                            "expected_subsets": len(sids) * 2 * 21, "expected_cells": len(sids) * 2 * (21 + 5)},
                 "split_rows_not_dev_skipped_while_reading": sp["n_other_rows_skipped"]}
    scenes = sorted({c.scene for c in cells} | {c.scene for c in gate} | {c.scene for c in smoke})
    chk["all_cell_scenes_are_dev"] = all(s in dev for s in scenes)
    chk["all_scenes_are_the_46_of_round_1"] = scenes == sorted(sids)
    chk["categories_of_the_cell_scenes"] = sorted({dev[s][0] for s in scenes if s in dev})
    chk["n_categories"] = len(chk["categories_of_the_cell_scenes"])
    chk["forbidden_scenes"] = [s for s in scenes if VC.forbidden_scene(s)]
    chk["splits_in_cells"] = sorted({c.split for c in cells + gate + smoke})
    chk["masks_in_cells"] = sorted({c.masks for c in cells + gate + smoke})
    chk["rungs_x_gap"] = {}
    for c in cells:
        g = int(c.celltag.split("_g")[-1].split("_p")[0])
        chk["rungs_x_gap"][f"{c.rung}|g{g}"] = chk["rungs_x_gap"].get(f"{c.rung}|g{g}", 0) + 1
    chk["unique_cell_keys"] = len({(c.celltag, c.scene) for c in cells}) == len(cells)
    chk["subset_dirs_unique"] = len({r["subset_dir"] for r in rows}) == len(rows)
    chk["every_cell_scan_dir_in_manifest"] = all(c.scan_dir in {r["subset_dir"] for r in rows} for c in cells + gate + smoke)
    chk["cell_name_is_scene"] = all(Path(c.scan_dir).name == c.scene for c in cells)
    kept_n = [int(r["n_kept"]) for r in rows if int(r["gap_deg"]) > 0]
    chk["kept_frames_gap_gt_0"] = {"min": min(kept_n), "max": max(kept_n)}
    chk["rows_with_fewer_than_8_kept"] = sum(1 for n in kept_n if n < 8)
    for g in CS.GAPS_DEG:
        k = [int(r["n_kept"]) for r in rows if int(r["gap_deg"]) == g]
        ag = [float(r["actual_gap_deg"]) for r in rows if int(r["gap_deg"]) == g]
        chk.setdefault("per_gap", {})[str(g)] = {"n_kept_min": min(k), "n_kept_median": sorted(k)[len(k) // 2], "n_kept_max": max(k), "actual_gap_min": min(ag), "actual_gap_max": max(ag)}
    chk["kept_frame_bins_per_sensor_ip"] = {}
    for g in CS.GAPS_DEG:
        ns = [int(r["n_kept"]) for r in rows if r["sensor"] == "ip" and int(r["gap_deg"]) == g]
        chk["kept_frame_bins_per_sensor_ip"][str(g)] = {"subsets": len(ns), "nothing_dropped": sum(1 for n in ns if n == int(rows[0]["n_frames"])), "kept_1_to_3": sum(1 for n in ns if n <= 3),
                                                       "kept_4_to_7": sum(1 for n in ns if 4 <= n <= 7), "kept_8_or_more": sum(1 for n in ns if n >= 8)}
    chk["all_tracking_normal"] = all(int(r["n_not_normal"]) == 0 for r in rows)
    chk["ip_and_v3b_keep_the_same_frames"] = all(
        [r["kept"] for r in rows if r["sensor"] == "ip" and r["scene"] == s and r["gap_deg"] == g and r["placement"] == p] == [r["kept"] for r in rows if r["sensor"] == "v3b" and r["scene"] == s and r["gap_deg"] == g and r["placement"] == p]
        for s in sids for g, p in {(r["gap_deg"], r["placement"]) for r in rows})
    chk["ok"] = bool(chk["all_cell_scenes_are_dev"] and chk["all_scenes_are_the_46_of_round_1"] and not chk["forbidden_scenes"] and chk["splits_in_cells"] == ["DEV"] and chk["unique_cell_keys"]
                     and chk["subset_dirs_unique"] and chk["every_cell_scan_dir_in_manifest"] and chk["cell_name_is_scene"] and chk["counts"]["subsets"] == chk["counts"]["expected_subsets"]
                     and chk["counts"]["cells_esim"] == 2392 and chk["counts"]["cells_gate"] == 16 and len(smoke) == 20 and chk["counts"]["cells_esim"] == chk["counts"]["expected_cells"])
    (a.out / "dry_check.json").write_text(json.dumps(chk, indent=1))
    print(json.dumps({k: v for k, v in chk.items() if k not in ("categories_of_the_cell_scenes", "rungs_x_gap", "per_gap")}))
    return 0 if chk["ok"] else 1


def cmd_t0gaps(a) -> None:
    """The check of docs/COV_GAP.md 0.6 that can be made from round 1 alone: the gap the stock gate reported on the T0 scans of the 46 DEV scenes (rung B, GT masks, stock knob set), next to the pose-only gap of the full scan."""
    import pandas as pd
    d = pd.read_csv(a.r1_items, usecols=["scene", "capture", "sensor", "rung", "masks", "knob", "gate_used", "gate_why", "n_frames", "category"])
    t = d[(d.capture == CAPTURE) & (d.rung == "B") & (d.masks == "gt") & (d.knob == "stock")].drop_duplicates(["scene", "sensor"])
    man = {(r["sensor"], r["scene"]): r for r in read_manifest(a.out / "subsets.tsv") if int(r["gap_deg"]) == 0}
    split = dev_split()["dev"]
    t = t[t.scene.isin(split.keys())].copy()
    t["category_from_scene"] = t.scene.map(lambda s: split[s][0])
    t["reported_gap_deg"] = [CS.parse_reported_gap(w) for w in t.gate_why]
    t["pose_only_full_gap_deg"] = [float(man[(s, c)]["full_gap_deg"]) for s, c in zip(t.sensor, t.scene)]               # about the item (the centre of the subsets)
    if a.mirror is not None:                                                                                                  # for the record: the same gap about the look-at point of the cameras
        scans = {(r["sensor"], r["scene"]): r for r in read_scans()}
        t["pose_only_look_at_gap_deg"] = [CS.largest_gap_deg(CS.azimuths_deg(CS.camera_centres(rows), CS.look_at_point(rows)))
                                          for rows in (CS.read_rows(mirror_dir(a.mirror, scans[(s, c)]["scan_dir"]) / "frames.jsonl") for s, c in zip(t.sensor, t.scene))]
    t = t.sort_values(["scene", "sensor"])
    t[["scene", "sensor", "category_from_scene", "n_frames", "gate_used", "gate_why", "reported_gap_deg", "pose_only_full_gap_deg"] + (["pose_only_look_at_gap_deg"] if "pose_only_look_at_gap_deg" in t.columns else [])].to_csv(a.out / "t0_reported_gaps.csv", index=False)
    rg = t.reported_gap_deg.dropna()
    summ = {"rows": int(len(t)), "scenes": int(t.scene.nunique()), "reported_gap_min": float(rg.min()), "reported_gap_median": float(rg.median()), "reported_gap_max": float(rg.max()), "n_without_reported_gap": int(t.reported_gap_deg.isna().sum()),
            "n_stock_gate_on_plane_closing": int((~t.gate_used.astype(bool)).sum()), "n_reported_gap_above": {str(g): int((rg > g).sum()) for g in (0,) + CS.GAPS_DEG},
            "median_abs_diff_pose_only_vs_reported_deg": float((t.pose_only_full_gap_deg - t.reported_gap_deg).abs().median()), "max_abs_diff_pose_only_vs_reported_deg": float((t.pose_only_full_gap_deg - t.reported_gap_deg).abs().max())}
    if "pose_only_look_at_gap_deg" in t.columns:
        d = (t.pose_only_look_at_gap_deg - t.reported_gap_deg).abs()
        summ.update(look_at_median_abs_diff_vs_reported_deg=float(d.median()), look_at_p90_abs_diff_vs_reported_deg=float(d.quantile(0.9)), look_at_max_abs_diff_vs_reported_deg=float(d.max()),
                    item_centre_p90_abs_diff_vs_reported_deg=float((t.pose_only_full_gap_deg - t.reported_gap_deg).abs().quantile(0.9)))
    (a.out / "t0_reported_gaps_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--mirror", type=Path, required=True)
    b.add_argument("--out", type=Path, default=OUT_DIR)
    b.add_argument("--sub-root", default=SUB_ROOT)
    b.add_argument("--scans-table", type=Path, default=SCANS_TABLE)
    b.add_argument("--dev-sids", type=Path, default=DEV_SIDS)
    b.add_argument("--split-table", type=Path, default=SPLIT_TABLE)
    c = sp.add_parser("check")
    c.add_argument("--out", type=Path, default=OUT_DIR)
    c.add_argument("--sub-root", default=SUB_ROOT)
    t = sp.add_parser("t0gaps")
    t.add_argument("--out", type=Path, default=OUT_DIR)
    t.add_argument("--r1-items", type=Path, default=R1_ITEMS)
    t.add_argument("--mirror", type=Path, default=None, help="also record the gap about the look-at point (needs the local copy of the frames)")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        cmd_build(a)
    elif a.cmd == "check":
        raise SystemExit(cmd_check(a))
    else:
        cmd_t0gaps(a)


if __name__ == "__main__":
    main()
