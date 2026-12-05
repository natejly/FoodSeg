"""Development comparison of the three item identities on the 95 validation plate scenes (amendment A5 of docs/REAL_SESSION_PREREG.md, point 9 (1); track MAIN/idmatch).  CPU only, files only.

    python -m eval.realsession_idmatch_dev gt-clicks --cache C --rows rows_items.csv --out regions_val_gt.csv      the clicks of the ground-truth rule (A5 point 9), one row per scored food
    python -m eval.realsession_idmatch_dev val       --cache C --runs R|runs_json.tar.gz --rows-main M --rows-m MM --kcal-inputs K --out DIR [--replay JSON]
    python -m eval.realsession_idmatch_dev fetch-list --cache C --rows rows_items.csv [--lifts]      what to fetch from the cluster (scripts/real_session/idmatch_fetch_dev.sh does it)
    python -m eval.realsession_idmatch_dev guard-check --old DIR --new DIR --out DIR                amendment A6: the guarded matcher against the unguarded one (cells, populations A and B)
    python -m eval.realsession_idmatch_dev rehearsal-check --items I --scans S --scans-root D --fetch F --regions R --refmasks M --out DIR      amendment A5.2 on the two real rehearsal scans

The three identities for each scored ground-truth food of a scene (FROZEN1, arm T2, both stage orders):
    R  the registered matcher, `realsession_score.match_items` mode "hybrid", exactly as the independent replay of CODEX ran it (truth = the scene's scored foods with `true_name` and `V_g`, no aliases;
       the run's items listed by decreasing volume by `realsession_driver.read_runner_results_real`);
    G  the identity from geometry: the item the frozen scorer matched by 3-D overlap (`row_item` of the published rows, `found` = 1);
    Z  region identity (A5 points 5 and 6) with the click of the ground-truth rule: the centroid of the food's ground-truth mask in the reference frame (rule REF with the ground-truth visibility test),
       moved to the nearest mask pixel when it falls outside; the label map of that frame is the saved one of the AUTOMATIC run (the masks-first run takes it as its input).
    ZF region identity with the fallback of amendment A5.2 (a click that no item mask contains: the item's 3-D points projected into the reference frame, r = 5 % of the width, n = 50 points, twice the
       runner-up); `cache/scans/valdev/<main|m>/runs/FROZEN1/val/<scene>.lift.npz` is the run's lift file (xyz, lift_label) and the frame's pose and intrinsics are those of its frames.jsonl.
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

from eval import realsession_guard as GD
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


def lift_file(cache: Path, sub: str, scene: str) -> Path:
    """The run's lift file in the cache: `scans/valdev/<main|m>/runs/FROZEN1/val/<scene>.lift.npz` (main = automatic order, m = masks first)."""
    return Path(cache) / "scans" / "valdev" / sub / "runs" / ARM / "val" / f"{scene}.lift.npz"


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


def fetch_list(cache: Path, scenes: list[str], lifts: bool = False) -> list[str]:
    """Paths (relative to the cluster scratch $S) of what the validation comparison needs for the candidate frames of every scene, given the frames.jsonl files already in `cache`: the ground-truth label
    maps and instances.json of the T2 scans and the saved label maps of the automatic FROZEN1 runs; with `lifts` (amendment A5.2) also the lift file of the FROZEN1 run of every scene in both orders
    (`valdev/main` = automatic, `valdev/m` = masks first; about 1.3 MB each)."""
    out: list[str] = []
    for s in scenes:
        for c in I.reference_candidates(scan_dir(cache, s)):
            out.append(f"valcap/T2/scans/{s}/gt/masks/{c['index']:06d}.png")
            out.append(f"valdev/main/runs/{ARM}/val/{s}.masks/{c['index']:06d}.png")
        out.append(f"valcap/T2/scans/{s}/gt/masks/instances.json")
        if lifts:
            out.append(f"valdev/main/runs/{ARM}/val/{s}.lift.npz")
            out.append(f"valdev/m/runs/{ARM}/val/{s}.lift.npz")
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
    named = GD.match_items(truth, predicted, "name")                            # amendment A6: the registered matcher with the guard (an item of non-positive volume takes no part in the volume pairing)
    actual = GD.match_items(truth, predicted, "hybrid")
    unmatched = sum(v is None for v in named.values())
    taken = {id(v) for v in named.values() if v is not None}
    available = sum(1 for p in predicted if id(p) not in taken and not GD.flagged(p))             # the leftover items that the volume pairing can use (a flagged item cannot compete)
    competing = unmatched > 0 and available > 0 and max(unmatched, available) > 1
    return named, actual, competing


def _num(x):
    return None if x is None else float(x)


# ----------------------------------------------------------------------------------------------------------------------------
# One scene, one order
# ----------------------------------------------------------------------------------------------------------------------------

def scene_cells(scene: str, rows: list[dict], run: dict, run_path: Path, clicks: dict, cache: Path, extras: set[int], sub: str = "main") -> dict:
    """Everything about one scene in one order: the three identities per scored food, the outcomes of Z, merged and extra items."""
    from eval import realsession_driver as D
    pred = run["items"]                                                         # the adapter's items (largest first), with `item_id`
    by_id = {p["item_id"]: p for p in pred}
    truth = [{"item_id": r["gid"], "food_name": r["true_name"], "vol_truth_ml": float(r["V_g"])} for r in rows]
    try:
        named, hybrid, competing = match_detail(truth, pred)
        r_error = None
    except ValueError as e:                    # before amendment A6 the sealed matcher took log(V_item / V_truth) of EVERY leftover item: an item of negative volume stopped it; the guard removes that case, anything else is still recorded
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
    zf_cls, zf_rec, proj_only, agree = None, {"applied": False, "reason": "no Z result", "foods": {}}, None, None
    rec["projection_note"] = "no Z result"
    if z_cls is not None:                                                                   # amendment A5.2: the fallback, the projection alone, and the label agreement of the projection
        pts = {str(g): pt for g, pt in clicks["points"].items()}
        frames_p, lift_p = Path(scan_dir(cache, scene)) / "frames.jsonl", lift_file(cache, sub, scene)
        zf_cls, zf_rec = I.scan_fallback(z_cls, raw, pts, frames_p, clicks["frame"], lift_p)
        proj_only, rec["projection_note"] = I.projection_only(pts, raw, frames_p, clicks["frame"], lift_p)
        agree, _ = I.projection_label_agreement(raw, frames_p, clicks["frame"], lift_p, I.load_label_map(lm))
    rec["fallback"] = {"applied": zf_rec["applied"], "reason": zf_rec["reason"], "foods": zf_rec["foods"]}
    rec["label_agreement"] = agree
    for r in rows:
        gid, vg = r["gid"], float(r["V_g"])
        g_id = int(r["row_item"]) if (r["found"] == "1" and r["row_item"] not in ("", None)) else None
        r_item = hybrid.get(gid)
        r_id = None if r_item is None else r_item["item_id"]
        z = None if z_cls is None else z_cls["foods"][gid]
        z_id = None if (z is None or z["outcome"] != "matched") else z["item"]
        zf = None if zf_cls is None else zf_cls["foods"][gid]
        zf_id = None if (zf is None or zf["outcome"] != "matched") else zf["item"]
        po = None if proj_only is None else proj_only.get(gid)
        route = None
        if r_id is not None and g_id is not None and r_id != g_id:
            route = "name" if named.get(gid) is not None else ("competing leftovers by volume" if competing else "single remaining pair")
        vol = lambda i: None if i is None or i not in by_id else by_id[i]["volume_ml"]       # noqa: E731
        rec["cells"].append({"scene": scene, "gid": int(gid), "true_name": r["true_name"], "V_g": vg, "G_item": g_id, "R_item": r_id, "Z_item": z_id,
                             "Z_outcome": None if z is None else z["outcome"], "Z_label": None if z is None else z["label"], "route_R_vs_G": route,
                             "G_err": RS.pct(vol(g_id), vg), "R_err": RS.pct(vol(r_id), vg), "Z_err": RS.pct(vol(z_id), vg),
                             "ZF_item": zf_id, "ZF_outcome": None if zf is None else zf["outcome"], "ZF_via": None if zf is None else zf["via"], "ZF_err": RS.pct(vol(zf_id), vg),
                             "P_item": None if po is None else po["winner"], "P_top": None if po is None else po["top"], "P_second": None if po is None else po["second"]})
    g_items = {c["G_item"] for c in rec["cells"] if c["G_item"] is not None}
    rec["zf_merged_items"] = [] if zf_cls is None else list(zf_cls["merged_items"])
    rec["zf_extra_items"] = [] if zf_cls is None else list(zf_cls["extra_items"])
    if z_cls is not None:
        rec["merged_items"] = list(z_cls["merged_items"])
        for i in z_cls["extra_items"]:
            rec["extra_items"].append({"item": i, "volume_ml": by_id[i]["volume_ml"] if i in by_id else None,
                                       "G_role": "G's item of a food" if i in g_items else ("extra" if i in extras else "absorbed fragment")})
    rec["flagged"] = []                                                                     # amendment A6: the items whose volume is not a positive finite number, with their role under each identity
    by_name = {id(v) for v in named.values() if v is not None}
    claimed = set() if z_cls is None else {f["item"] for f in z_cls["foods"].values() if f["outcome"] == "matched"}
    for p in pred:
        if GD.flagged(p):
            i = p["item_id"]
            rec["flagged"].append({"scene": scene, "item": i, "name": p.get("name"), "volume_ml": p.get("volume_ml"), "G_role": "G's item of a food" if i in g_items else ("extra" if i in extras else "absorbed fragment"),
                                   "R_role": "matched by name" if id(p) in by_name else "extra", "Z_role": None if z_cls is None else ("merged" if i in z_cls["merged_items"] else ("matched by region" if i in claimed else "extra"))})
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

    out["differ"] = {"R_vs_G": differs("R", "G"), "Z_vs_G": differs("Z", "G"), "R_vs_Z": differs("R", "Z"), "ZF_vs_G": differs("ZF", "G")}
    out["R_vs_G_by_route"] = dict(Counter(c["route_R_vs_G"] for c in cells if c["route_R_vs_G"]))
    out["R_matcher_errors"] = {r["scene"]: r["R_error"] for r in recs if r.get("R_error")}
    for X in ("G", "R", "Z", "ZF"):
        have = [c for c in cells if c[X + "_err"] is not None]
        e = [c[X + "_err"] for c in have]
        allabs = e + [100.0] * (len(cells) - len(have))
        allsigned = e + [-100.0] * (len(cells) - len(have))
        out[X] = {"assigned": len(have), "not_assigned": len(cells) - len(have),
                  "median_abs": None if not e else float(np.median(np.abs(e))), "mean_signed": None if not e else float(np.mean(e)),
                  "median_abs_misses_as_100": float(np.median(np.abs(allabs))) if allabs else None,
                  "mean_signed_misses_as_minus100": float(np.mean(allsigned)) if allsigned else None}
    for X in ("R", "Z", "ZF"):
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
    # ---- amendment A5.2: Z with the fallback (ZF)
    zf = Counter(c["ZF_outcome"] for c in cells if c["ZF_outcome"] is not None)
    out["ZF_outcomes"] = {k: zf.get(k, 0) for k in I.OUTCOMES}
    g_vs_zf = Counter()
    for c in cells:
        if c["G_item"] is None or c["ZF_outcome"] is None:
            continue
        g_vs_zf["same item" if c["ZF_item"] == c["G_item"] else ("ZF missing" if c["ZF_outcome"] == "missing" else ("ZF ambiguous" if c["ZF_outcome"] == "ambiguous" else "ZF another item"))] += 1
    out["ZF_against_G"] = dict(g_vs_zf)
    missing = [c for c in cells if c["Z_outcome"] == "missing"]
    assigned = [c for c in missing if c["ZF_via"] == "projection" and c["ZF_outcome"] == "matched"]
    amb = [c for c in missing if c["ZF_via"] == "projection" and c["ZF_outcome"] == "ambiguous"]
    earlier = [c for c in cells if c["Z_outcome"] in ("matched", "ambiguous") and (c["ZF_outcome"] != c["Z_outcome"] or c["ZF_item"] != c["Z_item"])]
    out["fallback"] = {"foods": len(cells), "missing_under_A5": len(missing), "assigned": len(assigned), "ambiguous": len(amb), "still_missing": len(missing) - len(assigned) - len(amb),
                       "assigned_agree_with_G": sum(1 for c in assigned if c["G_item"] is not None and c["ZF_item"] == c["G_item"]),
                       "assigned_differ_from_G": sum(1 for c in assigned if c["G_item"] is not None and c["ZF_item"] != c["G_item"]),
                       "assigned_G_has_no_item": sum(1 for c in assigned if c["G_item"] is None),
                       "earlier_assignments_changed": len(earlier),
                       "scenes_with_a_missing_food": sorted({c["scene"] for c in missing}),
                       "scenes_where_the_fallback_was_not_applied": sorted({r["scene"] for r in recs if any(c["Z_outcome"] == "missing" for c in r["cells"]) and not r["fallback"]["applied"]})}
    claimed = [c for c in cells if c["Z_outcome"] == "matched"]
    out["projection_only"] = {"foods_with_a_mask_claim": len(claimed), "no_readable_input": sum(1 for c in claimed if c["P_top"] is None),
                              "agree_with_mask_claim": sum(1 for c in claimed if c["P_item"] is not None and c["P_item"] == c["Z_item"]),
                              "differ_from_mask_claim": sum(1 for c in claimed if c["P_item"] is not None and c["P_item"] != c["Z_item"]),
                              "no_assignment": sum(1 for c in claimed if c["P_item"] is None and c["P_top"] is not None),
                              "agree_with_G": sum(1 for c in claimed if c["P_item"] is not None and c["P_item"] == c["G_item"]),
                              "differ_from_G": sum(1 for c in claimed if c["P_item"] is not None and c["G_item"] is not None and c["P_item"] != c["G_item"])}
    zr2 = [r for r in recs if r["z_status"] == "ok"]
    out["zf_merged_items"] = sum(len(r["zf_merged_items"]) for r in zr2)
    out["zf_extra_items"] = sum(len(r["zf_extra_items"]) for r in zr2)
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
    flagged_all: list[dict] = []
    fallback_all: list[dict] = []
    agreement_all: list[dict] = []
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
            recs[s] = scene_cells(s, rows[s], run, rp, clicks[s], cache, extras.get(("auto" if sub == "main" else "M", s), set()), sub)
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
        res["flagged"] = [dict(f, order=order, population_A=int(r["population_A"]), population_B=int(r["population_B"]), n_items_run=r["n_items_run"], R_status=("matcher raised: " + r["R_error"]) if r["R_error"] else "scored")
                          for r in recs.values() for f in r["flagged"]]
        flagged_all += res["flagged"]
        for r in recs.values():
            for c in r["cells"]:
                if c["Z_outcome"] == "missing":                                                 # A5.2: every food that A5 leaves missing, with what the projection said
                    d = r["fallback"]["foods"].get(str(c["gid"]), {})
                    fallback_all.append({"order": order, "scene": r["scene"], "gid": c["gid"], "true_name": c["true_name"], "G_item": c["G_item"], "ZF_outcome": c["ZF_outcome"], "ZF_item": c["ZF_item"],
                                         "agrees_with_G": (None if c["ZF_item"] is None else int(c["ZF_item"] == c["G_item"])), "top_points": d.get("top"), "second_points": d.get("second"),
                                         "status": d.get("status", r["fallback"]["reason"])})
            for i, a_ in sorted((r.get("label_agreement") or {}).items()):
                agreement_all.append({"order": order, "scene": r["scene"], "item": i, "n_points": a_["n"], "share_on_own_label": a_["own"], "share_on_background": a_["background"]})
        res["projection_check"] = projection_check_summary([x for x in agreement_all if x["order"] == order])
        result["orders"][order] = res
        for r in recs.values():
            for c in r["cells"]:
                cell_rows.append(dict(c, order=order, population_A=int(r["population_A"]), population_B=int(r["population_B"]), Z_status=r["z_status"]))
    _write_cells(out / "val_cells.csv", cell_rows)
    _write_cells(out / "val_flagged.csv", flagged_all, FLAGGED_COLUMNS)
    _write_cells(out / "val_fallback.csv", fallback_all, FALLBACK_COLUMNS)
    _write_cells(out / "val_projection_check.csv", agreement_all, AGREEMENT_COLUMNS)
    scene_status = [{"scene": s, "annotated": int(c["annotated"]), "rank": c.get("rank", ""), "frame": c.get("frame", ""), "reason": c["reason"]} for s, c in clicks.items()]
    _write_cells(out / "val_scene_status.csv", scene_status)
    if replay_json is not None and Path(replay_json).is_file():
        result["replay_check"] = replay_check(result, json.loads(Path(replay_json).read_text()))
    (out / "val_compare.json").write_text(json.dumps(result, indent=1, default=str))
    (out / "val_compare.md").write_text(val_markdown(result))
    return result


FLAGGED_COLUMNS = ["order", "scene", "population_A", "population_B", "n_items_run", "item", "name", "volume_ml", "R_status", "R_role", "G_role", "Z_role"]
FALLBACK_COLUMNS = ["order", "scene", "gid", "true_name", "G_item", "ZF_outcome", "ZF_item", "agrees_with_G", "top_points", "second_points", "status"]
AGREEMENT_COLUMNS = ["order", "scene", "item", "n_points", "share_on_own_label", "share_on_background"]


def projection_check_summary(rows: list[dict]) -> dict:
    """DESCRIPTIVE (A5.2): the share of an item's projected points that fall on a label-map pixel with the item's own label, over the items that have projected points (no click is used)."""
    have = [r for r in rows if r["n_points"]]
    own = np.array([r["share_on_own_label"] for r in have], float)
    bg = np.array([r["share_on_background"] for r in have], float)
    out = {"items": len(rows), "items_with_points": len(have)}
    if len(have):
        q = lambda a, p: float(np.percentile(a, p))                                         # noqa: E731
        out.update(own_share_median=q(own, 50), own_share_p10=q(own, 10), own_share_p90=q(own, 90), own_share_min=float(own.min()), background_share_median=q(bg, 50),
                   items_with_own_share_at_least_half=int((own >= 0.5).sum()))
    return out


def _write_cells(path: Path, rows: list[dict], cols: list[str] | None = None) -> None:
    cols = cols or (list(rows[0]) if rows else [])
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
    for X, label in (("G", "G geometry (published rows)"), ("R", "R registered matcher (hybrid)"), ("Z", "Z region identity (ground-truth clicks)"), ("ZF", "ZF region identity + projection fallback (A5.2)")):
        s = p[X]
        L.append(f"| {label} | {s['assigned']} of {p['items']} | {_f(s['median_abs'])} | {_f(s['mean_signed'])} | {_fd(s.get('median_abs_minus_G'))} | {_fd(s.get('mean_signed_minus_G'))} | "
                 f"{_f(s['median_abs_misses_as_100'])} | {_f(s['mean_signed_misses_as_minus100'])} |")
        if X in ("R", "Z", "ZF") and p["G_on_" + X + "_items"]["items"] != p["items"]:                      # like for like: G on the foods this identity gives an item
            g = p["G_on_" + X + "_items"]
            L.append(f"| G, restricted to the {g['items']} foods that {X} gives an item | {g['items']} of {p['items']} | {_f(g['median_abs'])} | {_f(g['mean_signed'])} | | | | |")
    d = p["differ"]
    L += ["", "| comparison | foods whose assigned item differs | scenes affected | swaps (both give an item) | one-sided (one gives none) |", "|---|---|---|---|---|"]
    for k, lab in (("R_vs_G", "R against G"), ("Z_vs_G", "Z against G"), ("ZF_vs_G", "ZF against G"), ("R_vs_Z", "R against Z")):
        L.append(f"| {lab} | {d[k]['items']} | {d[k]['scenes']} | {d[k]['swaps']} | {d[k]['one_sided']} |")
    if p["R_matcher_errors"]:
        L += ["", f"The registered matcher raised an error on {len(p['R_matcher_errors'])} scene(s) (its foods have no R item): " + "; ".join(f"{k}: {v}" for k, v in p["R_matcher_errors"].items()) + "."]
    L += ["", f"R against G by route: {p['R_vs_G_by_route'] or 'none'}. Z minus R on the {p['Z_minus_R']['items']} foods both give an item: median abs {_fd(p['Z_minus_R']['median_abs'])}, mean signed {_fd(p['Z_minus_R']['mean_signed'])} points.",
          f"Z outcomes: matched {p['Z_outcomes']['matched']}, missing {p['Z_outcomes']['missing']}, ambiguous {p['Z_outcomes']['ambiguous']}; merged items {p['merged_items']}; extra items {p['extra_items']} "
          f"({p['extra_volume_ml']:.1f} mL; by what G made of them: {p['extra_by_G_role'] or 'none'}); Z against G on the foods G matched: {p['Z_against_G'] or 'none'}; scenes without a Z result: {len(p['Z_not_evaluated_scenes'])}.", ""]
    f, po = p["fallback"], p["projection_only"]
    L += [f"**Fallback of amendment A5.2** (ZF; r = 5 % of the width, n = 50, twice the runner-up): of {f['foods']} foods {f['missing_under_A5']} are missing under A5 (Z); the fallback assigns {f['assigned']} by projection "
          f"(the item is G's item for {f['assigned_agree_with_G']}, another item for {f['assigned_differ_from_G']}, G has no item for {f['assigned_G_has_no_item']}), {f['ambiguous']} become ambiguous, {f['still_missing']} stay missing. "
          f"Foods that A5 calls matched or ambiguous with another outcome or item under A5.2: {f['earlier_assignments_changed']}. ZF outcomes: matched {p['ZF_outcomes']['matched']}, missing {p['ZF_outcomes']['missing']}, "
          f"ambiguous {p['ZF_outcomes']['ambiguous']}; merged items {p['zf_merged_items']}, extra items {p['zf_extra_items']}; ZF against G on the foods G matched: {p['ZF_against_G'] or 'none'}.",
          f"Descriptive, not a part of the rule: the projection alone on the {po['foods_with_a_mask_claim']} foods that have a mask claim: the same item as the mask in {po['agree_with_mask_claim']}, another item in {po['differ_from_mask_claim']}, "
          f"no assignment in {po['no_assignment']}" + (f", no readable input in {po['no_readable_input']}" if po["no_readable_input"] else "") + f"; the same item as G in {po['agree_with_G']}, another item than G in {po['differ_from_G']}.", ""]
    return L


def flagged_table(rows: list[dict]) -> list[str]:
    """Amendment A6: the items of the run files whose volume is not a positive finite number, and what each identity does with them (`val_flagged.csv`)."""
    if not rows:
        return ["Items of non-positive volume (amendment A6): none.", ""]
    scenes = sorted({r["scene"] for r in rows})
    L = [f"**Items of non-positive volume (amendment A6): {len(rows)} item(s) in {len(scenes)} scene(s).** Each takes no part in the volume pairing of the registered matcher (R, with the guard); `val_flagged.csv`.", "",
         "| scene | in A / B | items in the run | item | name | volume mL | R (registered matcher) | G (geometry) | Z (region) | the registered matcher on the scene |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        v = r["volume_ml"]
        L.append(f"| {r['scene']} | {'yes' if r['population_A'] else 'no'} / {'yes' if r['population_B'] else 'no'} | {r['n_items_run']} | {r['item']} | {str(r['name']).replace('|', '/')} | {'none' if v is None else v} | "
                 f"{r['R_role']} | {r['G_role']} | {r['Z_role'] or 'no label map'} | {r['R_status']} |")
    return L + [""]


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
        L += flagged_table(res.get("flagged") or [])
        pc = res.get("projection_check") or {}
        if pc.get("items_with_points"):
            L += [f"Descriptive check of the projection (A5.2; no click is used): of the {pc['items_with_points']} items with projected points, the median share of an item's points that fall on a label-map pixel with the item's own label "
                  f"is {pc['own_share_median']:.2f} (10th percentile {pc['own_share_p10']:.2f}, 90th {pc['own_share_p90']:.2f}, minimum {pc['own_share_min']:.2f}; {pc['items_with_own_share_at_least_half']} items at 0.5 or above); "
                  f"median share on the background {pc['background_share_median']:.2f}. Points hidden behind another item count against the item. `val_projection_check.csv`.", ""]
    if "replay_check" in result:
        L += ["## Reproduction of the independent replay (item_matching_results.json)", "", "| order / population | quantity | this code | replay | equal |", "|---|---|---|---|---|"]
        for k, d in result["replay_check"].items():
            for q, v in d.items():
                L.append(f"| {k} | {q} | {_f(v['mine'], 4) if isinstance(v['mine'], float) else v['mine']} | {_f(v['replay'], 4) if isinstance(v['replay'], float) else v['replay']} | {'yes' if v['equal'] else 'NO'} |")
        L.append("")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# The two real rehearsal scans under amendment A5.2 (development data)
# ----------------------------------------------------------------------------------------------------------------------------

REHEARSAL_COLUMNS = ["combination", "scan_folder", "food", "food_name", "reference_frame", "mask_outcome", "mask_item", "zf_outcome", "zf_item", "zf_via", "registered_item",
                     "projection_item", "projection_top", "projection_second"]


def rehearsal_check(items_csv: Path, scans_csv: Path, scans_root: Path, fetch: Path, regions_csv: Path, refmasks: Path, out: Path, plates_csv: Path | None = None) -> dict:
    """Amendment A5.2 on the two real rehearsal scans, in all four combinations: how many foods are missing under A5 and what the fallback does with them, whether any food that A5 matched changes under A5.2 (it
    must not), the registered matcher's item for every food next to the region item, the projection alone on every food (descriptive) and the label agreement of each item's projected points.  Writes
    `rehearsal_fallback.csv` and `rehearsal_fallback.md` to `out`."""
    from eval import realsession_driver as D
    validated = sheet.validate_session(items_csv, scans_csv, plates_csv, scans_root)
    ann, refused, file_problems = I.annotation_status(validated, Path(regions_csv), Path(scans_root))
    sc_by = {sc["scan_folder"]: sc for sc in validated["scans"]}
    pairs_by: dict[str, list[dict]] = defaultdict(list)
    for q in validated["pairs"]:
        pairs_by[q["scan_folder"]].append(q)
    rows: list[dict] = []
    shares: list[dict] = []
    stats = Counter()
    for family, arms in D.FAMILIES.items():
        for order, root in D.ORDERS:
            comb = f"{family} / {order}"
            fetch_root = Path(fetch) / root
            results = D.read_session_results_real(fetch_root, validated, arm_guided=arms["guided"], arm_free=arms["free"])
            how = I.registered_how(results)
            for scan, info in sorted(ann.items()):
                arm = I.arm_of(arms, sc_by[scan]["mode"])
                rf, rf_auto = I.find_run_file(fetch_root, arm, scan), I.find_run_file(Path(fetch) / "root", arm, scan)
                raw = I.raw_items(rf)
                lm_path = I.label_map_path(Path(refmasks), arm, (rf_auto or rf).parent.name, scan, info["frame"])
                if raw is None or not lm_path.is_file() or not results.get(scan) or results[scan].get("error"):
                    continue
                lm = I.load_label_map(lm_path)
                cls_m = I.classify_points(info["points"], raw, lm, info["w"], info["h"])
                frames_p, lift_p = Path(scans_root) / scan / "frames.jsonl", I.lift_path(Path(refmasks), root, arm, (rf_auto or rf).parent.name, scan)
                cls, fb = I.scan_fallback(cls_m, raw, info["points"], frames_p, info["frame"], lift_p)
                po, note = I.projection_only(info["points"], raw, frames_p, info["frame"], lift_p)
                agree, _ = I.projection_label_agreement(raw, frames_p, info["frame"], lift_p, lm)
                truths = [dict(q, vol_truth_ml=q["vol_truth_ml"]) for q in pairs_by.get(scan, [])]
                reg = GD.match_items(truths, results[scan]["items"], how)
                names = {t["item_id"]: t["food_name"] for t in truths}
                for food, c in cls["foods"].items():
                    cm = cls_m["foods"][food]
                    p_ = (po or {}).get(food) or {}
                    r_item = reg.get(food)
                    rows.append({"combination": comb, "scan_folder": scan, "food": food, "food_name": names.get(food), "reference_frame": info["frame"], "mask_outcome": cm["outcome"], "mask_item": cm["item"],
                                 "zf_outcome": c["outcome"], "zf_item": c["item"], "zf_via": c["via"], "registered_item": None if r_item is None else r_item.get("item_id"),
                                 "projection_item": p_.get("winner"), "projection_top": p_.get("top"), "projection_second": p_.get("second")})
                    stats["foods"] += 1
                    stats["missing_under_a5"] += cm["outcome"] == "missing"
                    stats["assigned_by_projection"] += c["via"] == "projection" and c["outcome"] == "matched"
                    stats["earlier_changed"] += cm["outcome"] != "missing" and (c["outcome"] != cm["outcome"] or c["item"] != cm["item"])
                    if cm["outcome"] == "matched":
                        stats["mask_claims"] += 1
                        stats["projection_agrees_with_mask"] += p_.get("winner") is not None and p_.get("winner") == cm["item"]
                        stats["projection_differs_from_mask"] += p_.get("winner") is not None and p_.get("winner") != cm["item"]
                        stats["projection_no_assignment"] += po is not None and p_.get("winner") is None
                        stats["registered_agrees_with_region"] += r_item is not None and r_item.get("item_id") == cm["item"]
                for i, a_ in sorted((agree or {}).items()):
                    shares.append({"combination": comb, "scan_folder": scan, "item": i, "n_points": a_["n"], "own": a_["own"], "background": a_["background"]})
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    _write_cells(out / "rehearsal_fallback.csv", rows, REHEARSAL_COLUMNS)
    res = {"cells": len(rows), "stats": dict(stats), "label_agreement": shares, "file_problems": file_problems}
    own = [x["own"] for x in shares if x["n_points"]]
    L = ["# Amendment A5.2 on the two real rehearsal scans (development data; references are weighed mass over handbook density, not displacement)", "",
         f"Four combinations x {len(ann)} scans: {stats['foods']} (scan, food) cells; reference frames {sorted({r['reference_frame'] for r in rows})}.", "",
         f"* Foods missing under A5 (masks only): {stats['missing_under_a5']}; assigned by the fallback: {stats['assigned_by_projection']}. Foods that A5 matched with another outcome or item under A5.2: {stats['earlier_changed']} (must be 0).",
         f"* The registered matcher's item equals the region item for {stats['registered_agrees_with_region']} of the {stats['mask_claims']} foods with a mask claim (each scan has a single leftover pair, 12.4).",
         f"* Descriptive, the projection alone on the {stats['mask_claims']} foods with a mask claim: the same item as the mask in {stats['projection_agrees_with_mask']}, another item in {stats['projection_differs_from_mask']}, no assignment in {stats['projection_no_assignment']}.",
         f"* Descriptive, label agreement: the share of an item's projected points on a pixel with the item's own label, per item and combination: " + (f"median {float(np.median(own)):.2f}, minimum {min(own):.2f}, maximum {max(own):.2f} over {len(own)} item rows." if own else "no item has projected points."), "",
         "| combination | scan | food | name | mask outcome / item | ZF outcome / item / via | registered item | projection item (top / second) |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['combination']} | {r['scan_folder']} | {r['food']} | {r['food_name']} | {r['mask_outcome']} / {r['mask_item']} | {r['zf_outcome']} / {r['zf_item']} / {r['zf_via']} | {r['registered_item']} | {r['projection_item']} ({r['projection_top']} / {r['projection_second']}) |")
    L += ["", "| combination | scan | item | projected points | on its own label | on the background |", "|---|---|---|---|---|---|"]
    two = lambda v: "n/a" if v is None else f"{v:.2f}"                                                      # noqa: E731
    for x in shares:
        L.append(f"| {x['combination']} | {x['scan_folder']} | {x['item']} | {x['n_points']} | {two(x['own'])} | {two(x['background'])} |")
    (out / "rehearsal_fallback.md").write_text("\n".join(L) + "\n")
    (out / "rehearsal_fallback.json").write_text(json.dumps(res, indent=1, default=str))
    return res


# ----------------------------------------------------------------------------------------------------------------------------
# What an added column or an added block must not change
# ----------------------------------------------------------------------------------------------------------------------------

def unchanged_check(old: Path, new: Path) -> dict:
    """`old` and `new` = two output folders of `val`.  Every column that `old/val_cells.csv` has is identical (as text) in every cell of `new/val_cells.csv`, and no quantity of `old/val_compare.json` is changed
    or missing in `new/val_compare.json` (a key only in `new` is an addition); `val_scene_status.csv` and `val_gt_clicks.csv` are byte-identical.  Used for amendment A5.2: Z, R and G must not move."""
    old, new = Path(old), Path(new)
    ro = {(r["order"], r["scene"], r["gid"]): r for r in csv.DictReader((old / "val_cells.csv").open())}
    rn = {(r["order"], r["scene"], r["gid"]): r for r in csv.DictReader((new / "val_cells.csv").open())}
    oc = list(next(iter(ro.values()))) if ro else []
    nc = list(next(iter(rn.values()))) if rn else []
    diff_cells = [k for k in ro if k not in rn or any(ro[k][c] != rn[k].get(c) for c in oc)]
    jd = _json_diff(json.loads((old / "val_compare.json").read_text()), json.loads((new / "val_compare.json").read_text()))
    bad = [d for d in jd if not d.endswith("(new only)")]
    out = {"cells_old": len(ro), "cells_new": len(rn), "keys_equal": set(ro) == set(rn), "old_columns": len(oc), "new_columns_added": [c for c in nc if c not in oc],
           "old_columns_in_the_same_order": [c for c in nc if c in oc] == oc, "cells_with_a_changed_old_column": len(diff_cells),
           "summary_quantities_added": len(jd) - len(bad), "summary_quantities_changed_or_removed": bad,
           "files_identical": {f: (old / f).read_bytes() == (new / f).read_bytes() for f in ("val_scene_status.csv", "val_gt_clicks.csv") if (old / f).is_file() and (new / f).is_file()}}
    out["files_present"] = all((d / f).is_file() for d in (old, new) for f in ("val_scene_status.csv", "val_gt_clicks.csv"))
    out["pass"] = bool(ro and out["keys_equal"] and out["old_columns_in_the_same_order"] and not diff_cells and not bad and out["files_present"] and all(out["files_identical"].values()))
    return out


def unchanged_check_markdown(c: dict, title: str) -> str:
    return "\n".join([f"# {title}", "",
                      f"* cells: {c['cells_old']} before, {c['cells_new']} now; same keys: {c['keys_equal']}; the {c['old_columns']} old columns are all there, in the same order: {c['old_columns_in_the_same_order']}; "
                      f"columns added: {c['new_columns_added']}.",
                      f"* cells with any changed old column: {c['cells_with_a_changed_old_column']} (compared as text, so a number is identical only if its exact representation is).",
                      f"* quantities of `val_compare.json`: {c['summary_quantities_added']} added, {len(c['summary_quantities_changed_or_removed'])} changed or removed"
                      + ("" if not c["summary_quantities_changed_or_removed"] else ": " + "; ".join(c["summary_quantities_changed_or_removed"][:10])) + f"; other files identical: {c['files_identical']}.", "",
                      f"**Result: {'PASS' if c['pass'] else 'FAIL'}.**", ""])


# ----------------------------------------------------------------------------------------------------------------------------
# The development check of amendment A6
# ----------------------------------------------------------------------------------------------------------------------------

def _json_diff(a, b, path: str = "") -> list[str]:
    """Paths at which two parsed JSON documents differ (a key on one side only is a difference)."""
    out: list[str] = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"{path}/{k} (new only)")
            elif k not in b:
                out.append(f"{path}/{k} (old only)")
            else:
                out += _json_diff(a[k], b[k], f"{path}/{k}")
    elif a != b:
        out.append(path)
    return out


def _vol(v, unit: bool = True) -> str:
    """a volume read from a CSV cell for the text of the check: four decimals, or `none` when the cell is empty (an item without a volume)."""
    try:
        x = f"{float(v):.4f}"
    except (TypeError, ValueError):
        x = "none"
    return x + (" mL" if unit and x != "none" else "")


def guard_check(old: Path, new: Path) -> dict:
    """Amendment A6, development check.  `old` = the output folder of `val` made with the unguarded matcher, `new` = the one made with the guard.  (i) Every scene that the unguarded matcher scored gives
    bit-identical cells (all columns of `val_cells.csv`, compared as text, so a float is compared by its exact representation) and the statistics of populations A and B are identical; (ii) the scenes on which
    the unguarded matcher raised (`R_matcher_errors` of the old summary) now have a registered assignment: their item counts, the flagged items and the cells that changed are listed."""
    old, new = Path(old), Path(new)

    def cells(d: Path) -> dict[tuple, dict]:
        return {(r["order"], r["scene"], r["gid"]): r for r in csv.DictReader((d / "val_cells.csv").open())}

    co, cn = cells(old), cells(new)
    jo, jn = json.loads((old / "val_compare.json").read_text()), json.loads((new / "val_compare.json").read_text())
    raised = {(order, scene): msg for order, o in jo["orders"].items() for pop in ("A_all_one_to_one", "B_distinct", "C_all_scenes_Z_only") for scene, msg in o[pop].get("R_matcher_errors", {}).items()}
    scenes_o = sorted({(k[0], k[1]) for k in co})
    oc, nc = (list(next(iter(d.values()))) if d else [] for d in (co, cn))
    out: dict = {"keys_equal": set(co) == set(cn), "columns_equal": bool(oc) and [c for c in nc if c in oc] == oc,        # new columns may be added (A5.2); the old ones stay, in the same order
                 "scenes_per_order": {order: sum(1 for o, _ in scenes_o if o == order) for order in sorted({o for o, _ in scenes_o})},
                 "raised_before": {f"{o} / {s}": m for (o, s), m in sorted(raised.items())}}
    same_cols = lambda k: {c: cn[k].get(c) for c in oc} == co[k]                                                                 # noqa: E731  the old columns of a cell, compared as text
    changed = [k for k in co if k in cn and not same_cols(k)]
    changed_scenes = sorted({(k[0], k[1]) for k in changed})
    changed_cols = sorted({c for k in changed for c in co[k] if co[k][c] != cn[k].get(c)})
    ok_scenes = [sc for sc in scenes_o if sc not in raised]
    out.update(previously_scored_scenes=len(ok_scenes), previously_scored_cells=sum(1 for k in co if (k[0], k[1]) not in raised),
               previously_scored_cells_identical=sum(1 for k in co if (k[0], k[1]) not in raised and k in cn and same_cols(k)),
               scenes_with_a_changed_cell=[f"{o} / {s}" for o, s in changed_scenes], columns_changed=changed_cols,
               changed_scenes_are_exactly_the_raised_ones=set(changed_scenes) <= set(raised))
    diffs = [d for d in _json_diff(jo, jn) if "/flagged" not in d]
    out["summary_paths_changed_outside_population_C"] = [d for d in diffs if "/C_all_scenes_Z_only/" not in d]
    out["summary_paths_changed_in_population_C"] = len([d for d in diffs if "/C_all_scenes_Z_only/" in d])
    out["files_identical"] = {f: (old / f).read_bytes() == (new / f).read_bytes() for f in ("val_scene_status.csv", "val_gt_clicks.csv") if (old / f).is_file() and (new / f).is_file()}
    flagged = list(csv.DictReader((new / "val_flagged.csv").open())) if (new / "val_flagged.csv").is_file() else []
    out["flagged_items"] = flagged
    now = {}
    for (o, s) in sorted(raised):
        cs = [r for k, r in cn.items() if (k[0], k[1]) == (o, s)]
        run_items = sorted({r["n_items_run"] for r in flagged if (r["order"], r["scene"]) == (o, s)})
        now[f"{o} / {s}"] = {"scored_foods": len(cs), "foods_with_a_registered_item_now": sum(1 for r in cs if r["R_item"] not in ("", None)),
                             "foods_with_a_registered_item_before": sum(1 for k, r in co.items() if (k[0], k[1]) == (o, s) and r["R_item"] not in ("", None)),
                             "items_in_the_run": run_items[0] if run_items else None, "flagged_items": [f"{r['item']} ({r['name']}, {_vol(r['volume_ml'])}, {r['R_role']})" for r in flagged if (r["order"], r["scene"]) == (o, s)]}
    out["raised_scenes_now"] = now
    out["files_present"] = all((d / f).is_file() for d in (old, new) for f in ("val_scene_status.csv", "val_gt_clicks.csv"))
    out["pass"] = bool(co and out["keys_equal"] and out["columns_equal"] and out["changed_scenes_are_exactly_the_raised_ones"] and not out["summary_paths_changed_outside_population_C"]
                       and out["files_present"] and all(out["files_identical"].values()) and out["previously_scored_cells"] > 0
                       and out["previously_scored_cells"] == out["previously_scored_cells_identical"] and raised and all(v["foods_with_a_registered_item_now"] > 0 for v in now.values()))
    return out


def guard_check_markdown(c: dict) -> str:
    L = ["# Amendment A6, development check: the registered matcher with the guard against the unguarded matcher", "",
         "Old = the development comparison made with the unguarded matcher (the committed files), new = the same comparison with the guard of A6 (`realsession_guard`). Compared as text, so a number is "
         "identical only if its exact representation is.", "",
         f"* Scenes per order: {c['scenes_per_order']}; the unguarded matcher raised on {len(c['raised_before'])}: " + "; ".join(f"{k} ({v})" for k, v in c["raised_before"].items()) + ".",
         f"* **(i)** previously scoring scenes: {c['previously_scored_scenes']} (scene x order); their cells: {c['previously_scored_cells_identical']} of {c['previously_scored_cells']} identical in every column. "
         f"Scenes with any changed cell: {c['scenes_with_a_changed_cell']}; columns that changed: {c['columns_changed']}; the changed scenes are exactly the ones that raised: {c['changed_scenes_are_exactly_the_raised_ones']}.",
         f"* Statistics of populations A and B and every other summary quantity outside population C: {len(c['summary_paths_changed_outside_population_C'])} difference(s)" + ("" if not c["summary_paths_changed_outside_population_C"] else ": " + "; ".join(c["summary_paths_changed_outside_population_C"][:10]))
         + f"; population C (all scenes): {c['summary_paths_changed_in_population_C']} quantities changed (R gives items on the scenes that raised). Files identical: {c['files_identical']}.",
         "* **(ii)** the scenes that raised now score:", ""]
    for k, v in c["raised_scenes_now"].items():
        L.append(f"  * {k}: {v['items_in_the_run']} items in the run; registered item for {v['foods_with_a_registered_item_now']} of {v['scored_foods']} scored foods now (before: {v['foods_with_a_registered_item_before']}); "
                 f"flagged items: {'; '.join(v['flagged_items']) or 'none'}.")
    L += ["", f"All flagged items of the run files (both orders): {len(c['flagged_items'])}.", "", "| order | scene | in A / B | items in the run | item | name | volume mL | R | G | Z |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in c["flagged_items"]:
        L.append(f"| {r['order']} | {r['scene']} | {'yes' if r['population_A'] == '1' else 'no'} / {'yes' if r['population_B'] == '1' else 'no'} | {r['n_items_run']} | {r['item']} | {r['name']} | {_vol(r['volume_ml'], False)} | {r['R_role']} | {r['G_role']} | {r['Z_role'] or 'no label map'} |")
    L += ["", f"**Result: {'PASS' if c['pass'] else 'FAIL'}.**", ""]
    return "\n".join(L)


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
    fl.add_argument("--lifts", action="store_true", help="also the lift files of the FROZEN1 runs of both orders (amendment A5.2)")
    uc = sub.add_parser("unchanged-check", help="two output folders of `val`: every old column of every cell and every old summary quantity is unchanged in the new one (amendment A5.2: Z, R and G must not move)")
    uc.add_argument("--old", type=Path, required=True)
    uc.add_argument("--new", type=Path, required=True)
    uc.add_argument("--out", type=Path, required=True)
    uc.add_argument("--title", default="Development comparison: what an addition must not change")
    rc = sub.add_parser("rehearsal-check", help="amendment A5.2 on the two real rehearsal scans: writes rehearsal_fallback.csv / .md / .json to --out")
    for opt in ("--items", "--scans", "--scans-root", "--fetch", "--regions", "--refmasks", "--out"):
        rc.add_argument(opt, type=Path, required=True)
    rc.add_argument("--plates", type=Path)
    gc = sub.add_parser("guard-check", help="amendment A6: compare the output folder of `val` made with the unguarded matcher (--old) and with the guard (--new); writes a6_guard_check.md / .json to --out")
    gc.add_argument("--old", type=Path, required=True)
    gc.add_argument("--new", type=Path, required=True)
    gc.add_argument("--out", type=Path, required=True)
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
    if a.cmd == "unchanged-check":
        chk = unchanged_check(a.old, a.new)
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "a52_unchanged_check.json").write_text(json.dumps(chk, indent=1, default=str))
        (Path(a.out) / "a52_unchanged_check.md").write_text(unchanged_check_markdown(chk, a.title))
        print(f"unchanged check: {'PASS' if chk['pass'] else 'FAIL'}; written to {a.out}/a52_unchanged_check.md")
        return 0 if chk["pass"] else 1
    if a.cmd == "rehearsal-check":
        res = rehearsal_check(a.items, a.scans, a.scans_root, a.fetch, a.regions, a.refmasks, a.out, a.plates)
        print(f"rehearsal check: {res['cells']} cells; {res['stats']}; written to {a.out}")
        return 0
    if a.cmd == "guard-check":
        chk = guard_check(a.old, a.new)
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "a6_guard_check.json").write_text(json.dumps(chk, indent=1, default=str))
        (Path(a.out) / "a6_guard_check.md").write_text(guard_check_markdown(chk))
        print(f"guard check: {'PASS' if chk['pass'] else 'FAIL'}; written to {a.out}/a6_guard_check.md")
        return 0 if chk["pass"] else 1
    if a.cmd == "fetch-list":
        for line in fetch_list(a.cache, sorted(read_rows(a.rows)), a.lifts):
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
