"""Development comparison of the three item identities on the 95 validation plate scenes (amendment A5 of docs/REAL_SESSION_PREREG.md, point 9 (1); track MAIN/idmatch).  CPU only, files only.

    python -m eval.realsession_idmatch_dev gt-clicks --cache C --rows rows_items.csv --out regions_val_gt.csv      the clicks of the ground-truth rule (A5 point 9), one row per scored food
    python -m eval.realsession_idmatch_dev val       --cache C --runs R|runs_json.tar.gz --rows-main M --rows-m MM --kcal-inputs K --out DIR [--replay JSON]
    python -m eval.realsession_idmatch_dev fetch-list --cache C --rows rows_items.csv      what to fetch from the cluster (scripts/real_session/idmatch_fetch_dev.sh does it)

The three identities for each scored ground-truth food of a scene (FROZEN1, arm T2, both stage orders):
    R  the registered matcher, `realsession_score.match_items` mode "hybrid", exactly as the independent replay of CODEX ran it (truth = the scene's scored foods with `true_name` and `V_g`, no aliases;
       the run's items listed by decreasing volume by `realsession_driver.read_runner_results_real`);
    G  the identity from geometry: the item the frozen scorer matched by 3-D overlap (`row_item` of the published rows, `found` = 1);
    Z  region identity (A5 points 5 and 6) with the click of the ground-truth rule: the centroid of the food's ground-truth mask in the reference frame (rule REF with the ground-truth visibility test),
       moved to the nearest mask pixel when it falls outside; the label map of that frame is the saved one of the AUTOMATIC run (the masks-first run takes it as its input).
No volume, name or pipeline output is used to place a click.  `cache` = the files fetched from the cluster scratch (`scripts/real_session/idmatch_fetch_dev.sh`): `scans/valcap/T2/scans/<scene>/frames.jsonl`,
`.../gt/masks/<frame>.png` + `instances.json`, `scans/valdev/main/runs/FROZEN1/val/<scene>.masks/<frame>.png` for the candidate frames of every scene.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import realsession_idmatch as I
from eval import realsession_score as RS
from eval import realsession_sheet as sheet

ARM = "FROZEN1"
ORDERS = (("masks-first", "m"), ("automatic", "main"))                       # the order the independent replay reported first, then the automatic one
BOOT_B, BOOT_SEED = RS.BOOT_B, RS.BOOT_SEED


# ----------------------------------------------------------------------------------------------------------------------------
# The clicks of the ground-truth rule
# ----------------------------------------------------------------------------------------------------------------------------

def scan_dir(cache: Path, scene: str) -> Path:
    return Path(cache) / "scans" / "valcap" / "T2" / "scans" / scene


def label_dir(cache: Path, scene: str) -> Path:
    return Path(cache) / "scans" / "valdev" / "main" / "runs" / ARM / "val" / f"{scene}.masks"


def scene_clicks(cache: Path, scene: str, gids: list[int]) -> dict:
    """The ground-truth clicks of one scene: the first candidate of rule REF in which every scored food has at least GT_MIN_PIXELS ground-truth pixels; its centroid click for each food.
    Returns {"annotated": bool, "reason", "frame", "rank", "w", "h", "points": {gid: (x, y)}, "tried": n}."""
    sd = Path(scan_dir(cache, scene))
    cands = I.reference_candidates(sd)
    inst = json.loads((sd / "gt" / "masks" / "instances.json").read_text())
    missing_ids = [g for g in gids if str(g) not in inst]
    if missing_ids:
        return {"annotated": False, "reason": f"ground-truth id(s) {missing_ids} not in instances.json", "tried": 0}
    from PIL import Image
    for c in cands:
        arr = np.asarray(Image.open(sd / "gt" / "masks" / f"{c['index']:06d}.png"))
        masks = {g: (arr == g) for g in gids}
        if all(I.gt_visible(m) for m in masks.values()):
            # the ground-truth label map has the size of the image (a different size would be scaled)
            sx, sy = c["w"] / arr.shape[1], c["h"] / arr.shape[0]
            pts = {}
            for g, m in masks.items():
                x, y = I.gt_click_point(m)
                pts[g] = (x * sx, y * sy)
            return {"annotated": True, "reason": "", "frame": c["index"], "rank": c["rank"], "w": c["w"], "h": c["h"], "points": pts, "tried": c["rank"] + 1}
    return {"annotated": False, "reason": f"no candidate frame shows every scored food with at least {I.GT_MIN_PIXELS} ground-truth pixels", "tried": len(cands)}


# ----------------------------------------------------------------------------------------------------------------------------
# Reading the published rows and the run files
# ----------------------------------------------------------------------------------------------------------------------------

def extract_runs(tar_path: Path, dest: Path) -> Path:
    """The run files of `results/frozen/val/runs_json.tar.gz` (`main/runs/FROZEN1/val/*.json`, `m/runs/FROZEN1/val/*.json`) into `dest`: regular .json members of those two folders only, nothing else is written."""
    import tarfile
    dest = Path(dest)
    keep = (("main", "runs", ARM, "val"), ("m", "runs", ARM, "val"))
    with tarfile.open(tar_path, "r:gz") as arc:
        for m in arc:
            parts = Path(m.name).parts
            if m.isfile() and len(parts) == 5 and parts[:4] in keep and parts[4].endswith(".json") and ".." not in parts and not Path(m.name).is_absolute():
                target = dest.joinpath(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(arc.extractfile(m).read())
    return dest


def fetch_list(cache: Path, scenes: list[str]) -> list[str]:
    """Paths (relative to the cluster scratch $S) of what the validation comparison needs for the candidate frames of every scene, given the frames.jsonl files already in `cache`: the ground-truth label
    maps and instances.json of the T2 scans and the saved label maps of the automatic FROZEN1 runs."""
    out: list[str] = []
    for s in scenes:
        for c in I.reference_candidates(scan_dir(cache, s)):
            out.append(f"valcap/T2/scans/{s}/gt/masks/{c['index']:06d}.png")
            out.append(f"valdev/main/runs/{ARM}/val/{s}.masks/{c['index']:06d}.png")
        out.append(f"valcap/T2/scans/{s}/gt/masks/instances.json")
    return out


def read_rows(path: Path) -> dict[str, list[dict]]:
    """{scene: rows of the FROZEN1 arm sorted by gid} of a published rows_items.csv."""
    out: dict[str, list[dict]] = defaultdict(list)
    for r in csv.DictReader(Path(path).open()):
        if r["arm"] == ARM:
            out[r["scene"]].append(r)
    for rows in out.values():
        rows.sort(key=lambda r: int(r["gid"]))
    return dict(out)


def read_extras(kcal_inputs: Path | None) -> dict[tuple[str, str], set[int]]:
    """{(label, scene): item ids the geometry scorer listed as EXTRA items} from kcal_inputs.csv (label auto / M, arm FROZEN1 / FROZEN1_M); the other items it did not match are absorbed fragments."""
    out: dict[tuple[str, str], set[int]] = defaultdict(set)
    if kcal_inputs is None or not Path(kcal_inputs).is_file():
        return {}
    for r in csv.DictReader(Path(kcal_inputs).open()):
        if r["arm"] in (ARM, ARM + "_M") and r["role"] == "extra" and r["pred_item"] not in ("", None):
            out[(r["label"], r["scene"])].add(int(float(r["pred_item"])))
    return dict(out)


def match_detail(truth: list[dict], predicted: list[dict]) -> tuple[dict, dict, bool]:
    """(by name, hybrid, competing): the independent replay's split of the registered matcher: the name step alone, the whole matcher, and whether several leftover foods and items competed."""
    named = RS.match_items(truth, predicted, "name")
    actual = RS.match_items(truth, predicted, "hybrid")
    unmatched = sum(v is None for v in named.values())
    available = len(predicted) - (len(truth) - unmatched)
    competing = unmatched > 0 and available > 0 and max(unmatched, available) > 1
    return named, actual, competing


def _num(x):
    return None if x is None else float(x)


# ----------------------------------------------------------------------------------------------------------------------------
# One scene, one order
# ----------------------------------------------------------------------------------------------------------------------------

def scene_cells(scene: str, rows: list[dict], run: dict, run_path: Path, clicks: dict, cache: Path, extras: set[int]) -> dict:
    """Everything about one scene in one order: the three identities per scored food, the outcomes of Z, merged and extra items."""
    from eval import realsession_driver as D
    pred = run["items"]                                                         # the adapter's items (largest first), with `item_id`
    by_id = {p["item_id"]: p for p in pred}
    truth = [{"item_id": r["gid"], "food_name": r["true_name"], "vol_truth_ml": float(r["V_g"])} for r in rows]
    try:
        named, hybrid, competing = match_detail(truth, pred)
        r_error = None
    except ValueError as e:                    # the sealed matcher takes log(V_item / V_truth) of EVERY leftover item: an item of negative volume (a fragment after the underside correction) stops it
        named, hybrid, competing, r_error = {t["item_id"]: None for t in truth}, {t["item_id"]: None for t in truth}, False, str(e)
    rec = {"scene": scene, "competing": competing, "n_items_run": len(pred), "cells": [], "merged_items": [], "extra_items": [], "z_status": "no annotation", "z_reason": clicks.get("reason", ""),
           "R_error": r_error}
    z_cls = None
    if clicks.get("annotated"):
        raw = I.raw_items(run_path)
        lm = Path(label_dir(cache, scene)) / f"{clicks['frame']:06d}.png"
        if raw is None:
            rec["z_status"], rec["z_reason"] = "no label map", "run file unreadable"
        elif not lm.is_file():
            rec["z_status"], rec["z_reason"] = "no label map", f"{lm.name} not fetched"
        else:
            try:
                z_cls = I.classify_points({str(g): p for g, p in clicks["points"].items()}, raw, I.load_label_map(lm), clicks["w"], clicks["h"])
                rec["z_status"], rec["z_reason"] = "ok", ""
            except ValueError as e:
                rec["z_status"], rec["z_reason"] = "no label map", str(e)
    for r in rows:
        gid, vg = r["gid"], float(r["V_g"])
        g_id = int(r["row_item"]) if (r["found"] == "1" and r["row_item"] not in ("", None)) else None
        r_item = hybrid.get(gid)
        r_id = None if r_item is None else r_item["item_id"]
        z = None if z_cls is None else z_cls["foods"][gid]
        z_id = None if (z is None or z["outcome"] != "matched") else z["item"]
        route = None
        if r_id is not None and g_id is not None and r_id != g_id:
            route = "name" if named.get(gid) is not None else ("competing leftovers by volume" if competing else "single remaining pair")
        vol = lambda i: None if i is None or i not in by_id else by_id[i]["volume_ml"]       # noqa: E731
        rec["cells"].append({"scene": scene, "gid": int(gid), "true_name": r["true_name"], "V_g": vg, "G_item": g_id, "R_item": r_id, "Z_item": z_id,
                             "Z_outcome": None if z is None else z["outcome"], "Z_label": None if z is None else z["label"], "route_R_vs_G": route,
                             "G_err": RS.pct(vol(g_id), vg), "R_err": RS.pct(vol(r_id), vg), "Z_err": RS.pct(vol(z_id), vg)})
    if z_cls is not None:
        rec["merged_items"] = list(z_cls["merged_items"])
        g_items = {c["G_item"] for c in rec["cells"] if c["G_item"] is not None}
        for i in z_cls["extra_items"]:
            rec["extra_items"].append({"item": i, "volume_ml": by_id[i]["volume_ml"] if i in by_id else None,
                                       "G_role": "G's item of a food" if i in g_items else ("extra" if i in extras else "absorbed fragment")})
    return rec


def replay_population(scene: str, rows: list[dict], run: dict) -> str | None:
    """None when the scene is in the replay's 'all one to one' population, else why not (the same tests, in the same order)."""
    if run is None or run.get("error") or any(r["found"] != "1" for r in rows):
        return "missing or failed prediction"
    pred = run["items"]
    ids = [int(r["row_item"]) for r in rows]
    by_id = {p["item_id"]: p for p in pred}
    if len(ids) != len(set(ids)) or len(ids) != len(pred) or set(ids) != set(by_id):
        return "predictions and scored foods not one-to-one"
    if any(not math.isclose(by_id[n]["volume_ml"], float(r["V_hat"]), abs_tol=1e-8, rel_tol=1e-10) for n, r in zip(ids, rows)):
        return "published volume differs from single prediction"
    return None


# ----------------------------------------------------------------------------------------------------------------------------
# Statistics
# ----------------------------------------------------------------------------------------------------------------------------

def _stat_fn(kind: str):
    return {"median_abs": lambda e: float(np.median(np.abs(e))), "mean_signed": lambda e: float(np.mean(e))}[kind]


def paired_diff(a: list[float], b: list[float], clusters: list[str], kind: str, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """stat(a) - stat(b) over items with both values, with a 95 % percentile bootstrap interval that resamples scenes (clusters) with replacement."""
    f = _stat_fn(kind)
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) == 0:
        return {"n": 0, "est": None, "lo": None, "hi": None}
    ids = sorted(set(clusters))
    est = f(a) - f(b)
    out = {"n": int(len(a)), "est": float(est), "lo": None, "hi": None}
    if len(ids) < 2:
        return out
    cl = np.asarray(clusters)
    idx = {c: np.flatnonzero(cl == c) for c in ids}
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(ids), size=(B, len(ids)))
    vals = np.empty(B)
    for k in range(B):
        take = np.concatenate([idx[ids[j]] for j in draws[k]])
        vals[k] = f(a[take]) - f(b[take])
    out["lo"], out["hi"] = float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
    return out


def summarize_population(recs: list[dict], B: int, seed: int) -> dict:
    """The comparison of G, R and Z on the scenes `recs` (each with its cells)."""
    cells = [c for r in recs for c in r["cells"]]
    out: dict = {"scenes": len(recs), "items": len(cells), "scenes_with_competing_leftovers": sum(1 for r in recs if r["competing"])}

    def differs(a: str, b: str) -> dict:
        both = [c for c in cells if c[a + "_item"] is not None or c[b + "_item"] is not None]
        d = [c for c in both if c[a + "_item"] != c[b + "_item"]]
        return {"items": len(d), "scenes": len({c["scene"] for c in d}), "swaps": sum(1 for c in d if c[a + "_item"] is not None and c[b + "_item"] is not None),
                "one_sided": sum(1 for c in d if (c[a + "_item"] is None) != (c[b + "_item"] is None))}

    out["differ"] = {"R_vs_G": differs("R", "G"), "Z_vs_G": differs("Z", "G"), "R_vs_Z": differs("R", "Z")}
    out["R_vs_G_by_route"] = dict(Counter(c["route_R_vs_G"] for c in cells if c["route_R_vs_G"]))
    out["R_matcher_errors"] = {r["scene"]: r["R_error"] for r in recs if r.get("R_error")}
    for X in ("G", "R", "Z"):
        have = [c for c in cells if c[X + "_err"] is not None]
        e = [c[X + "_err"] for c in have]
        allabs = e + [100.0] * (len(cells) - len(have))
        allsigned = e + [-100.0] * (len(cells) - len(have))
        out[X] = {"assigned": len(have), "not_assigned": len(cells) - len(have),
                  "median_abs": None if not e else float(np.median(np.abs(e))), "mean_signed": None if not e else float(np.mean(e)),
                  "median_abs_misses_as_100": float(np.median(np.abs(allabs))) if allabs else None,
                  "mean_signed_misses_as_minus100": float(np.mean(allsigned)) if allsigned else None}
    for X in ("R", "Z"):
        common = [c for c in cells if c[X + "_err"] is not None and c["G_err"] is not None]
        cl = [c["scene"] for c in common]
        gs = [c["G_err"] for c in common]
        out["G_on_" + X + "_items"] = {"items": len(common), "median_abs": float(np.median(np.abs(gs))) if gs else None, "mean_signed": float(np.mean(gs)) if gs else None}
        out[X]["vs_G_common_items"] = len(common)
        out[X]["median_abs_minus_G"] = paired_diff([c[X + "_err"] for c in common], [c["G_err"] for c in common], cl, "median_abs", B, seed)
        out[X]["mean_signed_minus_G"] = paired_diff([c[X + "_err"] for c in common], [c["G_err"] for c in common], cl, "mean_signed", B, seed)
    common = [c for c in cells if c["Z_err"] is not None and c["R_err"] is not None]
    cl = [c["scene"] for c in common]
    out["Z_minus_R"] = {"items": len(common), "median_abs": paired_diff([c["Z_err"] for c in common], [c["R_err"] for c in common], cl, "median_abs", B, seed),
                        "mean_signed": paired_diff([c["Z_err"] for c in common], [c["R_err"] for c in common], cl, "mean_signed", B, seed)}
    z = Counter(c["Z_outcome"] for c in cells if c["Z_outcome"] is not None)
    out["Z_outcomes"] = {k: z.get(k, 0) for k in I.OUTCOMES}
    out["Z_not_evaluated_scenes"] = sorted({r["scene"] for r in recs if r["z_status"] != "ok"})
    zr = [r for r in recs if r["z_status"] == "ok"]
    out["merged_items"] = sum(len(r["merged_items"]) for r in zr)
    out["extra_items"] = sum(len(r["extra_items"]) for r in zr)
    out["extra_volume_ml"] = float(sum((e["volume_ml"] or 0.0) for r in zr for e in r["extra_items"]))
    out["extra_by_G_role"] = dict(Counter(e["G_role"] for r in zr for e in r["extra_items"]))
    g_vs_z = Counter()
    for c in cells:
        if c["G_item"] is None or c["Z_outcome"] is None:
            continue
        g_vs_z["same item" if c["Z_item"] == c["G_item"] else ("Z missing" if c["Z_outcome"] == "missing" else ("Z ambiguous" if c["Z_outcome"] == "ambiguous" else "Z another item"))] += 1
    out["Z_against_G"] = dict(g_vs_z)
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# The whole validation comparison
# ----------------------------------------------------------------------------------------------------------------------------

def run_val(cache: Path, runs: Path, rows_by_order: dict[str, Path], kcal_inputs: Path | None, out: Path, B: int = BOOT_B, seed: int = BOOT_SEED, replay_json: Path | None = None) -> dict:
    from eval import realsession_driver as D
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows_main = read_rows(rows_by_order["main"])
    scenes = sorted(rows_main)
    # the clicks: one per scored food, from the ground truth, identical for both orders (same scan, same foods)
    clicks = {s: scene_clicks(cache, s, [int(r["gid"]) for r in rows_main[s]]) for s in scenes}
    click_rows = []
    for s, c in clicks.items():
        if c["annotated"]:
            for g, (x, y) in sorted(c["points"].items()):
                click_rows.append({"scan_folder": s, "item_id": g, "frame": c["frame"], "x": x, "y": y, "image_w": c["w"], "image_h": c["h"], "rank": c["rank"], "annotated_at": "ground-truth rule"})
    I.write_regions(out / "val_gt_clicks.csv", click_rows)
    extras = read_extras(kcal_inputs)
    result: dict = {"scenes": len(scenes), "clicks": {"annotated": sum(1 for c in clicks.values() if c["annotated"]), "not_annotated": {s: c["reason"] for s, c in clicks.items() if not c["annotated"]},
                                                   "rank_used": dict(Counter(c["rank"] for c in clicks.values() if c["annotated"]))}, "orders": {}}
    cell_rows: list[dict] = []
    for order, sub in ORDERS:
        rows = read_rows(rows_by_order[sub])
        root = Path(runs) / sub
        preds = D.read_runner_results_real(root, ARM)
        recs: dict[str, dict] = {}
        excluded: Counter = Counter()
        for s in scenes:
            run = preds.get(s)
            rp = next(iter(sorted((root / "runs" / ARM).glob(f"*/{s}.json"))), None)
            if run is None or run.get("error"):
                excluded["missing or failed prediction"] += 1
                continue
            recs[s] = scene_cells(s, rows[s], run, rp, clicks[s], cache, extras.get(("auto" if sub == "main" else "M", s), set()))
            recs[s]["population_A"] = replay_population(s, rows[s], run) is None
            if not recs[s]["population_A"]:
                excluded[replay_population(s, rows[s], run)] += 1
            names = [sheet.norm_name(r["true_name"]) for r in rows[s]]
            recs[s]["population_B"] = recs[s]["population_A"] and len(set(names)) == len(names)
        A = [r for r in recs.values() if r["population_A"]]
        Bset = [r for r in recs.values() if r["population_B"]]
        res = {"input_scenes": len(scenes), "excluded_from_A": dict(excluded),
               "A_all_one_to_one": summarize_population(A, B, seed), "B_distinct": summarize_population(Bset, B, seed),
               "C_all_scenes_Z_only": summarize_population(list(recs.values()), B, seed)}
        # the replay's own definition of its statistics, for the reproduction check: changed items by route, plates with changed ids
        for key, pop in (("A_all_one_to_one", A), ("B_distinct", Bset)):
            res[key]["R_vs_G_plates_changed"] = res[key]["differ"]["R_vs_G"]["scenes"]
        result["orders"][order] = res
        for r in recs.values():
            for c in r["cells"]:
                cell_rows.append(dict(c, order=order, population_A=int(r["population_A"]), population_B=int(r["population_B"]), Z_status=r["z_status"]))
    _write_cells(out / "val_cells.csv", cell_rows)
    scene_status = [{"scene": s, "annotated": int(c["annotated"]), "rank": c.get("rank", ""), "frame": c.get("frame", ""), "reason": c["reason"]} for s, c in clicks.items()]
    _write_cells(out / "val_scene_status.csv", scene_status)
    if replay_json is not None and Path(replay_json).is_file():
        result["replay_check"] = replay_check(result, json.loads(Path(replay_json).read_text()))
    (out / "val_compare.json").write_text(json.dumps(result, indent=1, default=str))
    (out / "val_compare.md").write_text(val_markdown(result))
    return result


def _write_cells(path: Path, rows: list[dict]) -> None:
    cols = list(rows[0]) if rows else []
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def replay_check(result: dict, replay: dict) -> dict:
    """My figures against the independent replay's (item_matching_results.json): same populations, same statistics."""
    out: dict = {}
    for order, key in (("masks-first", "masks_first"), ("automatic", "automatic")):
        for pop_mine, pop_theirs in (("A_all_one_to_one", "all_one_to_one"), ("B_distinct", "distinct")):
            mine, theirs = result["orders"][order][pop_mine], replay[key][pop_theirs]
            rows = {"plates": (mine["scenes"], theirs["plates"]), "items": (mine["items"], theirs["items"]),
                    "plates_with_competing_leftovers": (mine["scenes_with_competing_leftovers"], theirs["plates_with_competing_leftovers"]),
                    "plates_with_changed_ids": (mine["differ"]["R_vs_G"]["scenes"], theirs["plates_with_changed_ids"]),
                    "changed_item_ids": (mine["differ"]["R_vs_G"]["items"], theirs["changed_item_ids"]),
                    "changed_by_route_volume": (mine["R_vs_G_by_route"].get("competing leftovers by volume", 0), theirs["changed_by_route"].get("competing leftovers by volume", 0)),
                    "changed_by_route_name": (mine["R_vs_G_by_route"].get("name", 0), theirs["changed_by_route"].get("name", 0)),
                    "geometry_median_abs_pct": (mine["G"]["median_abs"], theirs["geometry_median_abs_pct"]), "hybrid_median_abs_pct": (mine["R"]["median_abs"], theirs["hybrid_median_abs_pct"]),
                    "geometry_mean_signed_pct": (mine["G"]["mean_signed"], theirs["geometry_mean_signed_pct"]), "hybrid_mean_signed_pct": (mine["R"]["mean_signed"], theirs["hybrid_mean_signed_pct"])}
            out[f"{order} / {pop_mine}"] = {k: {"mine": v[0], "replay": v[1], "equal": (v[0] == v[1]) if isinstance(v[0], int) else (v[0] is not None and abs(v[0] - v[1]) < 1e-9)} for k, v in rows.items()}
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Text
# ----------------------------------------------------------------------------------------------------------------------------

def _f(x, d: int = 2) -> str:
    return "n/a" if x is None else f"{x:.{d}f}"


def _fd(d: dict | None) -> str:
    if not d or d.get("est") is None:
        return "n/a"
    return f"{d['est']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}]" if d.get("lo") is not None else f"{d['est']:+.2f}"


def pop_table(name: str, p: dict) -> list[str]:
    L = [f"**{name}**: {p['scenes']} scenes, {p['items']} scored foods ({p['scenes_with_competing_leftovers']} scenes with competing leftovers for the registered matcher).", "",
         "| identity | foods with an item | median abs error % | mean signed error % | difference to G: median abs, points [95 % CI] | difference to G: mean signed, points [95 % CI] | median abs, misses counted as 100 % | mean signed, misses counted as -100 % |",
         "|---|---|---|---|---|---|---|---|"]
    for X, label in (("G", "G geometry (published rows)"), ("R", "R registered matcher (hybrid)"), ("Z", "Z region identity (ground-truth clicks)")):
        s = p[X]
        L.append(f"| {label} | {s['assigned']} of {p['items']} | {_f(s['median_abs'])} | {_f(s['mean_signed'])} | {_fd(s.get('median_abs_minus_G'))} | {_fd(s.get('mean_signed_minus_G'))} | "
                 f"{_f(s['median_abs_misses_as_100'])} | {_f(s['mean_signed_misses_as_minus100'])} |")
        if X in ("R", "Z") and p["G_on_" + X + "_items"]["items"] != p["items"]:                      # like for like: G on the foods this identity gives an item
            g = p["G_on_" + X + "_items"]
            L.append(f"| G, restricted to the {g['items']} foods that {X} gives an item | {g['items']} of {p['items']} | {_f(g['median_abs'])} | {_f(g['mean_signed'])} | | | | |")
    d = p["differ"]
    L += ["", "| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |", "|---|---|---|---|---|"]
    for k, lab in (("R_vs_G", "R against G"), ("Z_vs_G", "Z against G"), ("R_vs_Z", "R against Z")):
        L.append(f"| {lab} | {d[k]['items']} | {d[k]['scenes']} | {d[k]['swaps']} | {d[k]['one_sided']} |")
    if p["R_matcher_errors"]:
        L += ["", f"The registered matcher raised an error on {len(p['R_matcher_errors'])} scene(s) (its foods have no R item): " + "; ".join(f"{k}: {v}" for k, v in p["R_matcher_errors"].items()) + "."]
    L += ["", f"R against G by route: {p['R_vs_G_by_route'] or 'none'}. Z minus R on the {p['Z_minus_R']['items']} foods both give an item: median abs {_fd(p['Z_minus_R']['median_abs'])}, mean signed {_fd(p['Z_minus_R']['mean_signed'])} points.",
          f"Z outcomes: matched {p['Z_outcomes']['matched']}, missing {p['Z_outcomes']['missing']}, ambiguous {p['Z_outcomes']['ambiguous']}; merged items {p['merged_items']}; extra items {p['extra_items']} "
          f"({p['extra_volume_ml']:.1f} mL; by what G made of them: {p['extra_by_G_role'] or 'none'}); Z against G on the foods G matched: {p['Z_against_G'] or 'none'}; scenes without a Z result: {len(p['Z_not_evaluated_scenes'])}.", ""]
    return L


def val_markdown(result: dict) -> str:
    c = result["clicks"]
    L = ["# Validation plates: registered matcher (R), geometry identity (G) and region identity (Z)", "",
         "DEVELOPMENT data (results/frozen/val, 95 plate scenes, FROZEN1 = capture T2, generator sensor, ground truth known); nothing here is a test result. Amendment A5 of `docs/REAL_SESSION_PREREG.md`, point 9 (1). "
         "Error = 100 (V_item - V_g) / V_g of the item each identity assigns to a scored food. Z uses the click of the ground-truth rule (centroid of the true mask in the reference frame) and the saved label map of the "
         "reference frame; no volume or name enters it. Differences are paired by food, the intervals resample scenes (B = 10000, seed 20261203).", "",
         f"Clicks: {c['annotated']} of {result['scenes']} scenes annotated by the ground-truth rule; rank of the frame used (0 = the most overhead candidate): {dict(sorted(c['rank_used'].items()))}; "
         f"not annotated: {len(c['not_annotated'])}" + ("" if not c["not_annotated"] else " (" + "; ".join(f"{k}: {v}" for k, v in list(c['not_annotated'].items())[:5]) + ")") + ".", ""]
    for order, res in result["orders"].items():
        L += [f"## Stage order: {order}", "", f"Scenes left out of population A: {res['excluded_from_A'] or 'none'}.", ""]
        L += pop_table("A. all one-to-one scenes (the replay's population)", res["A_all_one_to_one"])
        L += pop_table("B. distinct food names (the replay's headline population)", res["B_distinct"])
        L += pop_table("C. all scenes (Z only is meaningful here; R and G rows cover the scenes with a run)", res["C_all_scenes_Z_only"])
    if "replay_check" in result:
        L += ["## Reproduction of the independent replay (item_matching_results.json)", "", "| order / population | quantity | this code | replay | equal |", "|---|---|---|---|---|"]
        for k, d in result["replay_check"].items():
            for q, v in d.items():
                L.append(f"| {k} | {q} | {_f(v['mine'], 4) if isinstance(v['mine'], float) else v['mine']} | {_f(v['replay'], 4) if isinstance(v['replay'], float) else v['replay']} | {'yes' if v['equal'] else 'NO'} |")
        L.append("")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gt-clicks")
    g.add_argument("--cache", type=Path, required=True)
    g.add_argument("--rows", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    fl = sub.add_parser("fetch-list", help="the cluster paths (relative to $S) of the ground-truth masks and label maps of the candidate frames; needs scans/valcap/T2/scans/<scene>/frames.jsonl in --cache")
    fl.add_argument("--cache", type=Path, required=True)
    fl.add_argument("--rows", type=Path, required=True)
    v = sub.add_parser("val")
    v.add_argument("--cache", type=Path, required=True)
    v.add_argument("--runs", type=Path, required=True, help="the extracted runs_json.tar.gz (main/runs/FROZEN1/val/*.json and m/runs/FROZEN1/val/*.json), or the .tar.gz itself")
    v.add_argument("--rows-main", type=Path, required=True)
    v.add_argument("--rows-m", type=Path, required=True)
    v.add_argument("--kcal-inputs", type=Path)
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--replay", type=Path, help="the independent replay's item_matching_results.json: the reproduction check is added")
    v.add_argument("--boot", type=int, default=BOOT_B)
    v.add_argument("--seed", type=int, default=BOOT_SEED)
    a = ap.parse_args(argv)
    if a.cmd == "gt-clicks":
        rows = read_rows(a.rows)
        out = []
        for s in sorted(rows):
            c = scene_clicks(a.cache, s, [int(r["gid"]) for r in rows[s]])
            if c["annotated"]:
                out += [{"scan_folder": s, "item_id": g, "frame": c["frame"], "x": x, "y": y, "image_w": c["w"], "image_h": c["h"], "rank": c["rank"], "annotated_at": "ground-truth rule"}
                        for g, (x, y) in sorted(c["points"].items())]
            else:
                print(f"{s}: not annotated: {c['reason']}")
        I.write_regions(a.out, out)
        print(f"{len(out)} clicks written to {a.out}")
        return 0
    if a.cmd == "fetch-list":
        for line in fetch_list(a.cache, sorted(read_rows(a.rows))):
            print(line)
        return 0
    if Path(a.runs).is_file():                                                                # the archive itself: its run files are extracted into a temporary folder, nothing is left behind
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            res = run_val(a.cache, extract_runs(Path(a.runs), Path(tmp)), {"main": a.rows_main, "m": a.rows_m}, a.kcal_inputs, a.out, a.boot, a.seed, a.replay)
    else:
        res = run_val(a.cache, a.runs, {"main": a.rows_main, "m": a.rows_m}, a.kcal_inputs, a.out, a.boot, a.seed, a.replay)
    print(f"written to {a.out}: val_compare.md / .json, val_cells.csv, val_scene_status.csv, val_gt_clicks.csv; annotated {res['clicks']['annotated']} of {res['scenes']} scenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
