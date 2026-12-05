"""Region identity of the real-session items: amendment A5 of docs/REAL_SESSION_PREREG.md (track MAIN/idmatch).  New file: nothing sealed is edited.

The registered matcher (`realsession_score.match_items`, mode "hybrid" in an end-to-end run) pairs pipeline items with weighed foods by name and pairs the leftovers by comparing their volumes
with the TRUE volumes.  The added sensitivity row of A5 fixes the identity of every item without a name and without a volume: a person clicks once on every weighed food in ONE reference frame of
the scan (images only), and a pipeline item is the food whose click falls inside the item's saved per-frame mask in that frame.  Everything below is the rule of A5, point by point:

    reference frame (A5 point 3, rule REF)     read_frames, ranked_candidates, reference_candidates
    annotation file `regions.csv` (point 4)    read_regions, write_regions, validate_scan_rows, merge_scan_rows
    region of an item, claims, outcomes (5, 6) load_label_map, map_pixel, classify_points
    click taken from the ground truth (9)      gt_click_point, gt_visible
    fallback for a click without a mask (A5.2) read_frame_camera, read_lift, project_points, projection_counts, projection_winner, apply_fallback, scan_fallback
    the rows of the session (point 7, 8)       session_region_row (the registered flow `realsession_driver.score_combo` with the assignment replaced), idmatch_note (hook of the driver)

CLI (from `pipeline/`):
    python -m eval.realsession_idmatch check        --items I --scans S --scans-root D --regions R              which scans have a valid annotation (exit 1 if one has not)
    python -m eval.realsession_idmatch refmask-list --fetch F --regions R --items I --scans S                   remote paths (relative to the session root) of the label maps to fetch

The registered tables are not touched: the added row is computed after them, by calling the registered flow once more with the matcher replaced for that call only, and it is written next to them.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import realsession_guard as GD
from eval import realsession_score as RS
from eval import realsession_sheet as sheet

# ---- the constants of rule REF and of the development click (A5 points 3 and 9)
REF_MIN_CANDIDATES = 10               # K = min(n, max(10, ceil(n / 5)))
REF_FRACTION_DENOM = 5
U_TIE = 1e-9                          # frames whose overhead score differs by less are ranked by the smaller index
GT_MIN_PIXELS = 500                   # a ground-truth food is visible in a frame when its label map has at least this many pixels (full resolution)
CLUTTER_LABEL, CONTAINER_LABEL = 253, 254
NON_FOOD_LABELS = (0, CLUTTER_LABEL, CONTAINER_LABEL)   # background, clutter, container: never part of an item (an item that lists one of them does not claim the points that lie on it)
REGION_COLUMNS = ["scan_folder", "item_id", "frame", "x", "y"]
REGION_OPTIONAL = ["image_w", "image_h", "rank", "annotated_at"]
OUTCOMES = ("matched", "missing", "ambiguous")
FALLBACK_COLUMNS = ["combination", "scan_folder", "plate_id", "mode", "arm", "food", "food_name", "reference_frame", "click_x", "click_y", "top_points", "second_points", "winner_item", "outcome", "status"]
# ---- the constants of the fallback of A5.2 (from the geometry, written down before any lift file was opened; docs/REAL_SESSION_PREREG.md A5.2)
FALLBACK_RADIUS_FRAC = 0.05           # r = 0.05 w (w = the image width of the reference frame; 96 px for 1920)
FALLBACK_MIN_POINTS = 50              # n: the winner needs at least this many projected points within r of the click
FALLBACK_RATIO = 2.0                  # ... and at least this factor times the points of the runner-up
_ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])      # right-multiplied to an ARKit camera-to-world matrix it gives the OpenCV one (foodscan.loader)


# ----------------------------------------------------------------------------------------------------------------------------
# A5 point 3: the reference frame
# ----------------------------------------------------------------------------------------------------------------------------

def read_frames(path: str | Path) -> list[dict]:
    """Rows of `frames.jsonl` in file order: {index, tracking, u, w, h}.  u = transform[1][2] is the cosine between the optical axis and straight down (ARKit camera-to-world, +Y up, camera looks along -Z)."""
    rows: list[dict] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows.append({"index": int(r["index"]), "tracking": str(r.get("trackingState", "")), "u": float(r["transform"][1][2]),
                         "w": int(r["imageWidth"]), "h": int(r["imageHeight"])})
    return rows


def n_candidates(n: int) -> int:
    """K of rule REF: the first fifth of the scan, at least 10 frames, at most all of them."""
    return min(n, max(REF_MIN_CANDIDATES, math.ceil(n / REF_FRACTION_DENOM)))


def ranked_candidates(frames: list[dict]) -> list[dict]:
    """The candidates of rule REF ranked: the first K rows in file order, restricted to trackingState "normal" (all K when none is), largest u first; rows whose u differ by less than 1e-9 by the
    smaller `index`.  Returns copies with `rank` (0 = the reference frame when every food is visible in it)."""
    first = frames[:n_candidates(len(frames))]
    pool = [f for f in first if f["tracking"] == "normal"] or list(first)
    out: list[dict] = []
    while pool:
        umax = max(f["u"] for f in pool)
        pick = min((f for f in pool if umax - f["u"] < U_TIE), key=lambda f: f["index"])
        out.append(dict(pick, rank=len(out)))
        pool = [f for f in pool if f is not pick]
    return out


def reference_candidates(scan_dir: str | Path) -> list[dict]:
    return ranked_candidates(read_frames(Path(scan_dir) / "frames.jsonl"))


# ----------------------------------------------------------------------------------------------------------------------------
# A5 point 4: the annotation file
# ----------------------------------------------------------------------------------------------------------------------------

def _num(s, name: str, line: int, problems: list[str], integer: bool = False):
    try:
        v = float(str(s).strip())
    except (TypeError, ValueError):
        problems.append(f"line {line}: {name} {s!r} is not a number")
        return None
    if not math.isfinite(v) or (integer and not float(v).is_integer()):
        problems.append(f"line {line}: {name} {s!r} is not {'an integer' if integer else 'a finite number'}")
        return None
    return int(v) if integer else v


def read_regions(path: str | Path) -> tuple[list[dict], list[str]]:
    """(rows, problems).  A line starting with # is a comment.  Rows: scan_folder, item_id, frame (int), x, y (float) and the optional columns when present."""
    rows: list[dict] = []
    problems: list[str] = []
    p = Path(path)
    if not p.is_file():
        return rows, [f"{p} not found"]
    with p.open(newline="", encoding="utf-8-sig") as f:                                   # utf-8-sig: a file saved by a spreadsheet program may start with a byte order mark
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return rows, [f"{p} is empty"]
    rd = csv.DictReader(lines)
    cols = [c.strip() for c in (rd.fieldnames or [])]
    absent = [c for c in REGION_COLUMNS if c not in cols]
    if absent:
        return rows, [f"{p}: missing column(s) {absent} (the columns are {REGION_COLUMNS}, optionally {REGION_OPTIONAL})"]
    for k, r in enumerate(rd, start=2):
        r = {c.strip(): (v or "").strip() for c, v in r.items() if c is not None}               # a cell beyond the header (a trailing comma) has the key None and is dropped, as the sheet reader does
        fr = _num(r["frame"], "frame", k, problems, integer=True)
        x, y = _num(r["x"], "x", k, problems), _num(r["y"], "y", k, problems)
        if not r["scan_folder"] or not r["item_id"] or fr is None or x is None or y is None:
            if not r["scan_folder"] or not r["item_id"]:
                problems.append(f"line {k}: scan_folder and item_id are required")
            continue
        row = {"scan_folder": r["scan_folder"], "item_id": r["item_id"], "frame": fr, "x": x, "y": y, "line": k}
        for c in REGION_OPTIONAL:
            row[c] = r.get(c, "")
        rows.append(row)
    return rows, problems


def write_regions(path: str | Path, rows: list[dict]) -> Path:
    """The whole file, atomically (temporary file in the same folder, then replace), sorted by scan and item id; optional columns are written when any row has one."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    opt = [c for c in REGION_OPTIONAL if any(str(r.get(c, "")) != "" for r in rows)]
    tmp = p.with_name(p.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REGION_COLUMNS + opt, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["scan_folder"], str(r["item_id"]))):
            w.writerow({c: (repr(float(r[c])) if c in ("x", "y") else r.get(c, "")) for c in REGION_COLUMNS + opt})
    os.replace(tmp, p)
    return p


def merge_scan_rows(path: str | Path, scan_folder: str, new_rows: list[dict]) -> Path:
    """Replace the rows of one scan in the file (the other scans' rows are kept as they are) and write it atomically."""
    p = Path(path)
    old, _ = read_regions(p) if p.is_file() else ([], [])
    keep = [r for r in old if r["scan_folder"] != scan_folder]
    return write_regions(p, keep + [dict(r, scan_folder=scan_folder) for r in new_rows])


def regions_hash(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_scan_rows(scan: str, foods: list[str], rows: list[dict], cands: list[dict] | None) -> tuple[list[str], dict | None]:
    """(problems, info) for the rows of ONE scan against the foods of its plate and the candidates of rule REF.  Valid iff: one frame, a candidate of REF; exactly one row per food and no other food;
    points inside the image; no two foods in the same pixel; the image size columns, when given, equal the frame's.  info = {frame, rank, w, h, points {food: (x, y)}}."""
    if not rows:
        return ["no annotation"], None
    problems: list[str] = []
    frames = sorted({r["frame"] for r in rows})
    if len(frames) != 1:
        problems.append(f"the rows name several frames {frames} (one reference frame per scan)")
    frame = rows[0]["frame"]
    cand = None
    if cands is None:
        problems.append("frames.jsonl of the scan not found or unreadable")
    else:
        cand = next((c for c in cands if c["index"] == frame), None)
        if cand is None:
            problems.append(f"frame {frame} is not a candidate of rule REF (candidates in rank order: {[c['index'] for c in cands][:10]}...)")
    ids = [str(r["item_id"]) for r in rows]
    for i, k in Counter(ids).items():
        if k > 1:
            problems.append(f"food {i} has {k} rows (one point per food)")
    miss = [f for f in foods if f not in ids]
    extra = [i for i in dict.fromkeys(ids) if i not in foods]
    if miss:
        problems.append(f"no point for food(s) {miss}")
    if extra:
        problems.append(f"row(s) for {extra}, which are not foods of this scan's plate")
    pixels: dict[tuple[int, int], str] = {}
    pts: dict[str, tuple[float, float]] = {}
    for r in rows:
        food = str(r["item_id"])
        x, y = float(r["x"]), float(r["y"])
        if cand is not None:
            if not (0.0 <= x < cand["w"] and 0.0 <= y < cand["h"]):
                problems.append(f"food {food}: point ({x:g}, {y:g}) lies outside the {cand['w']} x {cand['h']} image")
            for col, val in (("image_w", cand["w"]), ("image_h", cand["h"])):
                got = str(r.get(col, "")).strip()
                try:
                    if got != "" and float(got) != float(val):
                        problems.append(f"food {food}: {col} {got} differs from the frame's {val}")
                except ValueError:
                    problems.append(f"food {food}: {col} {got!r} is not a number")
        pix = (int(math.floor(x)), int(math.floor(y)))
        if pix in pixels and pixels[pix] != food:
            problems.append(f"foods {pixels[pix]} and {food} are in the same pixel {pix}")
        pixels.setdefault(pix, food)
        pts[food] = (x, y)
    if problems or cand is None:
        return problems, None
    return [], {"frame": frame, "rank": cand["rank"], "w": cand["w"], "h": cand["h"], "points": pts}


# ----------------------------------------------------------------------------------------------------------------------------
# A5 points 5 and 6: the region of an item, who claims a point, the outcomes
# ----------------------------------------------------------------------------------------------------------------------------

def load_label_map(path: str | Path) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.open(path))


def map_pixel(x: float, y: float, img_w: int, img_h: int, map_w: int, map_h: int) -> tuple[int, int] | None:
    """(row, col) in the label map of the point (x, y) of the full-resolution image: (floor(y h_map / h_img), floor(x w_map / w_img)); None when it falls outside the map."""
    c, r = int(math.floor(x * map_w / img_w)), int(math.floor(y * map_h / img_h))
    return (r, c) if (0 <= r < map_h and 0 <= c < map_w) else None


def classify_points(points: dict[str, tuple[float, float]], items: list[dict], label_map: np.ndarray, img_w: int, img_h: int) -> dict:
    """The outcomes of A5 point 6 for one scan and one run.  points: {food id: (x, y)}; items: [{"item_id", "mask_ids"}]; label_map: the run's label map of the reference frame.
    Returns {"foods": {food: {"outcome": matched | missing | ambiguous, "item": item id or None, "label": label under the point}}, "merged_items": [...], "extra_items": [...]}.
    A pixel has one label and a label belongs to one item, so a point is claimed by at most one item; a label shared by two items is an error (ValueError)."""
    owner: dict[int, object] = {}
    for it in items:
        for m in it.get("mask_ids") or []:
            m = int(m)
            if m in NON_FOOD_LABELS:
                continue
            if m in owner and owner[m] != it["item_id"]:
                raise ValueError(f"label {m} belongs to items {owner[m]} and {it['item_id']}")
            owner[m] = it["item_id"]
    mh, mw = label_map.shape[:2]
    claim: dict[str, dict] = {}
    for food, (x, y) in points.items():
        px = map_pixel(x, y, img_w, img_h, mw, mh)
        lab = None if px is None else int(label_map[px])
        claim[food] = {"label": lab, "item": None if lab is None else owner.get(lab)}
    by_item: dict[object, list[str]] = defaultdict(list)
    for food, c in claim.items():
        if c["item"] is not None:
            by_item[c["item"]].append(food)
    foods: dict[str, dict] = {}
    for food, c in claim.items():
        i = c["item"]
        outcome = "missing" if i is None else ("matched" if len(by_item[i]) == 1 else "ambiguous")
        foods[food] = {"outcome": outcome, "item": i, "label": c["label"]}
    return {"foods": foods, "merged_items": [i for i, fs in by_item.items() if len(fs) >= 2],
            "extra_items": [it["item_id"] for it in items if it["item_id"] not in by_item]}


# ----------------------------------------------------------------------------------------------------------------------------
# A5.2: the fallback for a click that no item mask contains
# ----------------------------------------------------------------------------------------------------------------------------

def read_frame_camera(path: str | Path, index: int) -> dict:
    """The camera of the frame row `index` of a `frames.jsonl`: {T_cw (4 x 4, camera-to-world in the OpenCV convention, `transform @ diag(1, -1, -1, 1)` as foodscan.loader reads it), K (3 x 3, the
    intrinsics of the full-resolution image), w, h}.  ValueError when the row is absent or its pose or intrinsics are not finite 4 x 4 / 3 x 3 numbers."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if int(r["index"]) != int(index):
                continue
            T = np.array(r["transform"], float).reshape(4, 4)
            K = np.array(r["intrinsics"], float).reshape(3, 3)
            if not (np.isfinite(T).all() and np.isfinite(K).all()):
                raise ValueError(f"frame {index}: pose or intrinsics are not finite")
            if abs(float(np.linalg.det(T[:3, :3]))) < 1e-6:
                raise ValueError(f"frame {index}: the rotation of the pose is singular")
            return {"T_cw": T @ _ARKIT_TO_CV, "K": K, "w": int(r["imageWidth"]), "h": int(r["imageHeight"])}
    raise ValueError(f"frame {index} is not in {path}")


def read_lift(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """(xyz (N, 3) float64, lift_label (N,) int64) of a run's `<scan>.lift.npz` (`eval.frozen_run._save_run`).  ValueError when an array is absent or the shapes do not fit."""
    with np.load(path, allow_pickle=False) as z:
        if "xyz" not in z.files or "lift_label" not in z.files:
            raise ValueError(f"{Path(path).name} has no xyz / lift_label array")
        xyz, lab = np.asarray(z["xyz"], float), np.asarray(z["lift_label"]).astype(np.int64)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or lab.shape != (len(xyz),):
        raise ValueError(f"{Path(path).name}: xyz {xyz.shape} and lift_label {lab.shape} do not fit")
    return xyz, lab


def project_points(xyz: np.ndarray, cam: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(u, v, ok) of world points in the frame `cam`: pixel = K (T_wc X) divided by the depth, as `foodscan.labels.project` (u = fx x / z + cx, v = fy y / z + cy); `ok` = in front of the camera (z > 0) and finite."""
    T_wc = np.linalg.inv(cam["T_cw"])
    K = cam["K"]
    pc = xyz @ T_wc[:3, :3].T + T_wc[:3, 3]
    z = pc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = K[0, 0] * pc[:, 0] / z + K[0, 2]
        v = K[1, 1] * pc[:, 1] / z + K[1, 2]
    return u, v, np.isfinite(u) & np.isfinite(v) & (z > 0)


def item_labels(items: list[dict]) -> dict:
    """{item id: set of the labels of its points}: its `mask_ids` without the labels 0, 253 and 254 (A5.1 point 1); an item without `mask_ids` has [id]."""
    out = {}
    for it in items:
        ids = it["mask_ids"] if it.get("mask_ids") is not None else [it["item_id"]]
        out[it["item_id"]] = {int(m) for m in ids if int(m) not in NON_FOOD_LABELS}
    return out


def projection_counts(click: tuple[float, float], labels_of: dict, u: np.ndarray, v: np.ndarray, ok: np.ndarray, lift_label: np.ndarray, r: float) -> dict:
    """{item id: number of the item's points that project within r pixels (inclusive) of the click}."""
    near = ok & ((u - click[0]) ** 2 + (v - click[1]) ** 2 <= r * r)
    lab = lift_label[near]
    return {i: (int(np.isin(lab, sorted(ls)).sum()) if len(ls) else 0) for i, ls in labels_of.items()}


def projection_winner(counts: dict, n: int = FALLBACK_MIN_POINTS, ratio: float = FALLBACK_RATIO) -> tuple[object, int, int]:
    """(winner item or None, its count, the runner-up's count): the item with the most points wins iff it has at least `n` and at least `ratio` times the runner-up's (0 when there is one item); a tie fails."""
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0])))
    if not ranked:
        return None, 0, 0
    top_item, top = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0
    return (top_item if (top >= n and top >= ratio * second) else None), top, second


def apply_fallback(cls: dict, items: list[dict], counts_by_food: dict, n: int = FALLBACK_MIN_POINTS, ratio: float = FALLBACK_RATIO) -> tuple[dict, dict]:
    """A5.2 rules 4 to 6 on the outcomes of `classify_points`.  `counts_by_food` = {missing food: {item id: count}}.  Foods that A5 calls matched or ambiguous keep outcome and item (`via` = "mask").  For a missing
    food the winner (`projection_winner`) is assigned unless it already holds another food's click by its mask (the food stays missing); two missing foods with the same winner are both ambiguous and the item
    is a merged item.  Returns (the new classification, with `via` on every food and the recomputed merged and extra items; {food: diagnostics})."""
    foods = {f: dict(c, via=("mask" if c["outcome"] != "missing" else None)) for f, c in cls["foods"].items()}
    mask_holders = {c["item"] for c in cls["foods"].values() if c["outcome"] != "missing" and c["item"] is not None}
    detail: dict = {}
    claims: dict[object, list[str]] = defaultdict(list)
    for food, c in cls["foods"].items():
        if c["outcome"] != "missing":
            continue
        counts = counts_by_food.get(food) or {}
        winner, top, second = projection_winner(counts, n, ratio)
        d = {"top": top, "second": second, "winner": winner, "counts": {str(k): v for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:3]}}
        if winner is None:
            d["status"] = "stays missing: " + ("no point of any item near the click" if top == 0 else (f"the best item has {top} points, fewer than {n}" if top < n else f"the best item has {top} points, less than {ratio:g} times the runner-up's {second}"))
        elif winner in mask_holders:
            d["status"] = "stays missing: the winner holds another food's click by its mask"
            d["winner"] = None
            d["blocked_by_mask_claim"] = winner
        else:
            claims[winner].append(food)
            d["status"] = "assigned"
        detail[food] = d
    for item, fs in claims.items():
        for food in fs:
            foods[food] = {"outcome": "matched" if len(fs) == 1 else "ambiguous", "item": item, "label": cls["foods"][food]["label"], "via": "projection"}
            detail[food]["status"] = "assigned" if len(fs) == 1 else "ambiguous: another missing food has the same winner"
    held = defaultdict(list)
    for food, c in foods.items():
        if c["item"] is not None:
            held[c["item"]].append(food)
    merged = [i for i, fs in held.items() if len(fs) >= 2]
    extra = [i for i in cls["extra_items"] if i not in held]                                 # the items that held no click by their mask and are now a food's item are no longer extra
    return {"foods": foods, "merged_items": merged, "extra_items": extra}, detail


def scan_fallback(cls: dict, items: list[dict], points: dict, frames_path: str | Path, frame: int, lift_path: str | Path | None,
                  r_frac: float = FALLBACK_RADIUS_FRAC, n: int = FALLBACK_MIN_POINTS, ratio: float = FALLBACK_RATIO) -> tuple[dict, dict]:
    """A5.2 for one scan and one run.  Returns (classification, record): the classification of A5 with `via` on every food and the fallback applied to the missing foods; the record says whether the fallback
    ran (`applied`), why not (`reason`: no missing food, no readable lift file or frame row), and for each missing food the counts and the status.  Never raises on unreadable input."""
    missing = [f for f, c in cls["foods"].items() if c["outcome"] == "missing"]
    plain = {"foods": {f: dict(c, via=("mask" if c["outcome"] != "missing" else None)) for f, c in cls["foods"].items()}, "merged_items": list(cls["merged_items"]), "extra_items": list(cls["extra_items"])}
    if not missing:
        return plain, {"applied": False, "reason": "no missing food", "foods": {}}
    try:
        if lift_path is None or not Path(lift_path).is_file():
            raise ValueError("no lift file")
        cam = read_frame_camera(frames_path, frame)
        xyz, lab = read_lift(lift_path)
        u, v, ok = project_points(xyz, cam)
        labels_of = item_labels(items)
        r = r_frac * cam["w"]
        counts = {f: projection_counts(points[f], labels_of, u, v, ok, lab, r) for f in missing}
    except Exception as e:                                                                   # noqa: BLE001  (a corrupt archive, a broken array, a malformed or singular pose: this scan has no fallback, the row goes on)
        return plain, {"applied": False, "reason": f"the fallback could not be applied: {str(e)[:100]}", "foods": {}}
    new, detail = apply_fallback(cls, items, counts, n, ratio)
    return new, {"applied": True, "reason": "", "radius_px": r, "foods": detail}


def projection_only(points: dict, items: list[dict], frames_path: str | Path, frame: int, lift_path: str | Path | None,
                    r_frac: float = FALLBACK_RADIUS_FRAC, n: int = FALLBACK_MIN_POINTS, ratio: float = FALLBACK_RATIO) -> tuple[dict | None, str]:
    """DESCRIPTIVE (A5.2 'Reported'): rule 4 of the fallback applied to EVERY food, whether or not a mask claims its click, to show how far the projection alone reproduces the masks.  Returns ({food: {"winner",
    "top", "second"}}, "") or (None, why) when the input cannot be read.  Not a part of the row."""
    try:
        if lift_path is None or not Path(lift_path).is_file():
            raise ValueError("no lift file")
        cam = read_frame_camera(frames_path, frame)
        xyz, lab = read_lift(lift_path)
        u, v, ok = project_points(xyz, cam)
        labels_of = item_labels(items)
        out = {}
        for f, pt in points.items():
            win, top, second = projection_winner(projection_counts(pt, labels_of, u, v, ok, lab, r_frac * cam["w"]), n, ratio)
            out[f] = {"winner": win, "top": top, "second": second}
    except Exception as e:                                                                   # noqa: BLE001
        return None, str(e)[:100]
    return out, ""


def projection_label_agreement(items: list[dict], frames_path: str | Path, frame: int, lift_path: str | Path | None, label_map: np.ndarray) -> tuple[dict | None, str]:
    """DESCRIPTIVE (A5.2 'Reported'; uses no click): for every item, the share of its projected points (in front of the camera and inside the image) that fall on a pixel of the reference frame's label map
    that carries one of the item's own labels, the share on the background (label 0) and the number of points.  A check of the projection and of the offset between the recorded and the fused pose; points
    hidden behind another item count against the item.  Returns ({item id: {"n", "own", "background"}}, "") or (None, why)."""
    try:
        if lift_path is None or not Path(lift_path).is_file():
            raise ValueError("no lift file")
        cam = read_frame_camera(frames_path, frame)
        xyz, lab = read_lift(lift_path)
        u, v, ok = project_points(xyz, cam)
        mh, mw = label_map.shape[:2]
        inside = ok & (u >= 0) & (u < cam["w"]) & (v >= 0) & (v < cam["h"])
        cols = np.clip(np.floor(np.where(inside, u, 0) * mw / cam["w"]).astype(int), 0, mw - 1)
        rows = np.clip(np.floor(np.where(inside, v, 0) * mh / cam["h"]).astype(int), 0, mh - 1)
        on = label_map[rows, cols].astype(np.int64)
        out = {}
        for i, ls in item_labels(items).items():
            sel = inside & np.isin(lab, sorted(ls)) if ls else np.zeros(len(lab), bool)
            k = int(sel.sum())
            out[i] = {"n": k, "own": (float(np.isin(on[sel], sorted(ls)).mean()) if k else None), "background": (float((on[sel] == 0).mean()) if k else None)}
    except Exception as e:                                                                   # noqa: BLE001
        return None, str(e)[:100]
    return out, ""


# ----------------------------------------------------------------------------------------------------------------------------
# A5 point 9: the click taken from the ground truth (development data)
# ----------------------------------------------------------------------------------------------------------------------------

def gt_visible(mask: np.ndarray, min_pixels: int = GT_MIN_PIXELS) -> bool:
    return int(np.count_nonzero(mask)) >= min_pixels


def gt_click_point(mask: np.ndarray) -> tuple[float, float]:
    """The click of a ground-truth food: the centroid (mean of the pixel-centre coordinates) of its mask in the pixel (floor cx, floor cy); if that pixel is not in the mask, the mask pixel whose centre is
    nearest to the centroid (Euclidean; ties: smallest y, then smallest x).  Returns the centre of the chosen pixel, (i + 0.5, j + 0.5)."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        raise ValueError("empty mask")
    cx, cy = float(xs.mean() + 0.5), float(ys.mean() + 0.5)
    i, j = int(math.floor(cx)), int(math.floor(cy))
    if 0 <= j < mask.shape[0] and 0 <= i < mask.shape[1] and bool(mask[j, i]):
        return i + 0.5, j + 0.5
    d2 = (xs + 0.5 - cx) ** 2 + (ys + 0.5 - cy) ** 2
    near = np.flatnonzero(d2 <= d2.min() + 1e-9)
    k = min(near.tolist(), key=lambda t: (int(ys[t]), int(xs[t])))
    return float(xs[k]) + 0.5, float(ys[k]) + 0.5


# ----------------------------------------------------------------------------------------------------------------------------
# The sheets and the fetched run files
# ----------------------------------------------------------------------------------------------------------------------------

def foods_by_scan(validated: dict) -> dict[str, list[dict]]:
    """{scan folder: [{"item_id", "food_name"}]} for the scans of plates that hold food items (A5 point 2: every food row of the plate, whether or not its volume is valid)."""
    plate_foods: dict[str, list[dict]] = defaultdict(list)
    for it in validated["items"]:
        if it["kind"] == "food":
            plate_foods[it["plate_id"]].append({"item_id": it["item_id"], "food_name": it["food_name"]})
    return {sc["scan_folder"]: plate_foods[sc["plate_id"]] for sc in validated["scans"] if plate_foods.get(sc["plate_id"])}


def arm_of(arms: dict[str, str], mode: str) -> str:
    return arms["guided"] if mode == "guided" else arms["free"]


def find_run_file(fetch_root: Path, arm: str, scan: str) -> Path | None:
    files = sorted(Path(fetch_root).glob(f"runs/{arm}/*/{scan}.json"))
    return files[0] if len(files) == 1 else None


def raw_items(path: Path | None) -> list[dict] | None:
    """[{"item_id", "mask_ids", "volume_ml"}] of a run file: `id` and `mask_ids` as the runner wrote them (an item without `mask_ids` has [id], as in foodscan.main.render_overlay)."""
    if path is None:
        return None
    try:
        r = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    out = []
    for it in r.get("items") or []:
        i = it.get("id")
        out.append({"item_id": i, "mask_ids": [int(m) for m in (it["mask_ids"] if it.get("mask_ids") is not None else [i])],
                    "volume_ml": it.get("volume_pipeline_ml", it.get("volume_ml"))})
    return out


def masks_source(path: Path | None) -> str | None:
    """`masks_source` of a masks-first result file: the saved masks of the automatic run that it was given (None when the file has none or cannot be read)."""
    try:
        v = json.loads(Path(path).read_text()).get("masks_source")
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    return v if isinstance(v, str) else None


def label_map_path(refmasks: Path, arm: str, sset: str, scan: str, frame: int) -> Path:
    """Where the fetched label map of the reference frame lies: the AUTOMATIC root's saved masks (the masks-first run takes them as its input, `masks_source` of its result file)."""
    return Path(refmasks) / "root" / "runs" / arm / sset / f"{scan}.masks" / f"{frame:06d}.png"


def lift_path(refmasks: Path, root: str, arm: str, sset: str, scan: str) -> Path:
    """Where the fetched lift file of a run lies (A5.2): `<refmasks>/<root>/runs/<arm>/<set>/<scan>.lift.npz`, `root` = "root" (automatic order) or "root_m" (masks-first order)."""
    return Path(refmasks) / root / "runs" / arm / sset / f"{scan}.lift.npz"


def refmask_paths(validated: dict, fetch: Path, annotations: dict[str, dict], families: dict, kind: str = "masks", refmasks: Path | None = None) -> list[str]:
    """Relative paths (to the remote session root) of what to fetch for the annotated scans, for each pipeline's arm of the scan's mode: kind "masks" = the reference-frame label map in the automatic root (A5),
    "lifts" = the run's lift file in the automatic root and in the masks-first root (A5.2: about 1 MB each, at most four per scan), "all" = both.  With `refmasks` (the folder of the fetched label maps) the
    lift files are restricted to the runs in which some food is missing under A5 (masks only), which is where the fallback of A5.2 can act: 3 % of the foods on the validation plates."""
    sc_mode = {sc["scan_folder"]: sc["mode"] for sc in validated["scans"]}
    out: list[str] = []
    for scan, info in sorted(annotations.items()):
        for arms in families.values():
            arm = arm_of(arms, sc_mode[scan])
            f = find_run_file(Path(fetch) / "root", arm, scan)
            if f is not None and kind in ("masks", "all"):
                out.append(f"root/runs/{arm}/{f.parent.name}/{scan}.masks/{info['frame']:06d}.png")
            if kind in ("lifts", "all"):
                for root in ("root", "root_m"):
                    g = find_run_file(Path(fetch) / root, arm, scan)
                    if g is None:
                        continue
                    if refmasks is not None and not _has_missing_food(Path(fetch), root, arm, scan, f or g, g, info, Path(refmasks)):
                        continue
                    out.append(f"{root}/runs/{arm}/{(f or g).parent.name}/{scan}.lift.npz")                  # the set folder of the automatic run, as `session_region_row` reads it
    return out


def _has_missing_food(fetch: Path, root: str, arm: str, scan: str, auto_file: Path, run_file: Path, info: dict, refmasks: Path) -> bool:
    """Is some food missing under A5 (masks only) in this run?  Judged like the row judges it, from the run's items and the fetched label map of the reference frame; a run whose label map is absent or
    unreadable has no region result (the scan is left out), so no lift file is needed for it; any other trouble says yes (a lift file is cheap)."""
    raw = raw_items(run_file)
    if raw is None:
        return False
    lm = label_map_path(refmasks, arm, auto_file.parent.name, scan, info["frame"])
    if not lm.is_file():
        return False
    try:
        cls = classify_points(info["points"], raw, load_label_map(lm), info["w"], info["h"])
    except (ValueError, OSError):
        return False
    return any(c["outcome"] == "missing" for c in cls["foods"].values())


def registered_how(results: dict) -> str:
    """The matching mode `score_combo` passes to `build_rows`: name when the runner was given the true names, else hybrid."""
    names_given = all(v.get("names_given", True) for v in results.values()) if results else True
    return "name" if names_given else "hybrid"


@contextlib.contextmanager
def patched_match(fn):
    """`realsession_score.build_rows` looks `match_items` up in its module at call time: replace it for the duration of one call (no file is edited) and always restore it."""
    saved = RS.match_items
    RS.match_items = fn
    try:
        yield
    finally:
        RS.match_items = saved


# ----------------------------------------------------------------------------------------------------------------------------
# The session row (A5 points 7 and 8)
# ----------------------------------------------------------------------------------------------------------------------------

def clear_outputs(out: Path) -> None:
    """Remove what an earlier call wrote (`idmatch/`, `tables_region/`, `tables_registered_same_scans/`): a call that refuses or fails must not leave the files of a call that did not."""
    import shutil
    for d in ("idmatch", "tables_region", "tables_registered_same_scans"):
        shutil.rmtree(Path(out) / d, ignore_errors=True)


def annotation_state(regions_csv: Path | None, submitted_dir: Path | None) -> dict:
    """Was the annotation made before the chain was submitted?  `run_session.sh` copies regions.csv next to the sheets at submission.  ok: the same bytes; post_hoc: no copy (the file did not exist at
    submission); changed: a copy that differs (refuse); none: no regions file."""
    if regions_csv is None or not Path(regions_csv).is_file():
        return {"state": "none", "message": "no regions.csv"}
    h = regions_hash(regions_csv)
    if submitted_dir is None:
        return {"state": "unknown", "hash": h, "message": "the submission copy is not available: the order of annotation and pipeline run cannot be verified"}
    cp = Path(submitted_dir) / "regions.csv"
    if not cp.is_file():
        return {"state": "post_hoc", "hash": h, "message": "POST HOC: regions.csv did not exist when the chain was submitted (A5 point 4)"}
    if regions_hash(cp) != h:
        return {"state": "changed", "hash": h, "submitted_hash": regions_hash(cp), "message": "regions.csv differs from the copy taken at submission (A5 point 4): the row is refused"}
    return {"state": "ok", "hash": h, "message": "regions.csv is identical to the copy taken when the chain was submitted"}


def annotation_status(validated: dict, regions_csv: Path, scans_root: Path) -> tuple[dict[str, dict], dict[str, list[str]], list[str]]:
    """(annotations {scan: info}, refused {scan: problems}, file problems) for the VALID scans on food plates."""
    rows, file_problems = read_regions(regions_csv)
    by_scan: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_scan[r["scan_folder"]].append(r)
    foods = foods_by_scan(validated)
    ann: dict[str, dict] = {}
    refused: dict[str, list[str]] = {}
    for sc in validated["scans"]:
        scan = sc["scan_folder"]
        if scan not in foods or not sc["valid"]:
            continue
        try:
            cands = reference_candidates(Path(scans_root) / scan)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):       # unreadable, not JSON, a missing key, a null pose, a line that is not an object: this scan has no candidates
            cands = None
        problems, info = validate_scan_rows(scan, [f["item_id"] for f in foods[scan]], by_scan.get(scan, []), cands)
        if info is None:
            refused[scan] = problems or ["no annotation"]
        else:
            ann[scan] = info
    return ann, refused, file_problems


def _items_for(results_scan: dict, raw: list[dict]) -> list[dict]:
    """The adapter's item dicts of a scan joined with the runner's mask ids by item id."""
    by_id = {r["item_id"]: r for r in raw}
    return [dict(it, mask_ids=by_id[it["item_id"]]["mask_ids"]) for it in results_scan["items"] if it.get("item_id") in by_id]


def _flip_invalid(sess: dict, scans: dict[str, str]) -> dict:
    """A copy of the validated session in which the given scans are marked not valid for this call (a registered exclusion class: they are neither failures nor results)."""
    s = copy.deepcopy(sess)
    for sc in s["scans"]:
        if sc["scan_folder"] in scans:
            sc["valid"] = False
            sc["invalid_reasons"] = list(sc.get("invalid_reasons", [])) + [scans[sc["scan_folder"]]]
    for p in s["pairs"]:
        if p["scan_folder"] in scans:
            p["scan_valid"] = False
    return s


def _pct(v, t):
    return RS.pct(v, t)


def combination_role(a3: dict, family: str, order: str) -> str:
    if not a3.get("registered"):
        return "-"
    if a3["family"] == family:
        return "PRIMARY" if a3["primary_order"] == order else "sensitivity (A3)"
    return "descriptive"


def _stat_row(T: dict) -> dict:
    p1, p2 = T["P1"], T["P2"]
    ci = p1["ci"]
    return {"n_items": p1["n_items"], "n_plates": p1["n_plates"], "est": ci["est"], "lo": ci["lo"], "hi": ci["hi"], "reliable": ci["reliable"],
            "verdicts": [b["verdict"] for b in p1.get("bands", [])], "procedure_gate": p1.get("procedure_gate"),
            "scan_abs_median": p2["scan_level_abs_median"]["est"], "scan_abs_mean": p2["scan_level_abs_mean"]["est"], "item_abs_median": p2["item_level_abs_median"]["est"],
            "share_within": p2["share_within_pct"], "n_scans": p2["n_scans"], "p1_missing_as_minus100": T["P1_missing_as_minus100"]["est"]}


def _diff(a, b):
    return None if (a is None or b is None) else a - b


def session_region_row(validated: dict, fetch: Path, regions_csv: Path, scans_root: Path, refmasks: Path, out: Path, coordination: Path, label: str, boot: int, seed: int,
                       a3: dict, parts: dict | None, pmode: str, submitted_dir: Path | None = None, registered_tabs: dict | None = None) -> dict:
    """A5 points 7 and 8 for the four combinations of the session.  Writes under `out`: `tables_region/<family>/<order>/tables.*` (the registered flow with the assignment of A5), the like-for-like
    registered tables on the compared scans when a scan had to be left out, `idmatch/cells.csv`, `idmatch/summary.json`, `idmatch/IDMATCH.md`.  Returns the summary dict (also `markdown`, the
    section of SUMMARY.md).  `registered_tabs` = the registered tables {(family, order): T} to reuse when no scan is left out of a combination."""
    from eval import realsession_driver as D                                                         # lazy: the driver imports this module lazily too

    out = Path(out)
    clear_outputs(out)
    state = annotation_state(regions_csv, submitted_dir)
    summary: dict = {"regions_csv": str(regions_csv), "annotation_state": state, "combinations": {}, "amendment": "A5"}
    if state["state"] in ("none", "changed"):
        summary["markdown"] = section_markdown(summary)
        return summary
    ann, refused, file_problems = annotation_status(validated, Path(regions_csv), Path(scans_root))
    summary.update(n_annotated=len(ann), refused={k: v for k, v in refused.items()}, file_problems=file_problems)
    foods = foods_by_scan(validated)
    sc_by = {sc["scan_folder"]: sc for sc in validated["scans"]}
    pairs_by: dict[str, list[dict]] = defaultdict(list)
    for p in validated["pairs"]:
        pairs_by[p["scan_folder"]].append(p)
    idm = out / "idmatch"
    idm.mkdir(parents=True, exist_ok=True)
    cell_rows: list[dict] = []
    fallback_rows: list[dict] = []                                                                 # amendment A5.2: one row per food that is missing under A5, with what the projection said
    np_rows: list[dict] = []                                                                       # amendment A6: items of non-positive volume of the evaluated scans, with their role under region identity
    for family, arms in D.FAMILIES.items():
        for order, root in D.ORDERS:
            comb = f"{family} / {order}"
            fetch_root = Path(fetch) / root
            results = D.read_session_results_real(fetch_root, validated, arm_guided=arms["guided"], arm_free=arms["free"])
            how = registered_how(results)
            excluded: dict[str, str] = {s: "no valid region annotation (A5)" for s in refused if s in foods}
            matches: dict[str, dict] = {}
            scan_info: dict[str, dict] = {}
            for scan, info in ann.items():
                if any(p["kind"] != "food" for p in pairs_by.get(scan, [])):
                    excluded[scan] = "the plate holds a non-food item together with foods: outside A5 (point 2), left out"       # a mixed plate would be assigned by the registered matcher without anyone saying so
                    continue
                res = results.get(scan)
                if res is None or res.get("error") or not res.get("items"):
                    continue                                                                          # a failure of the combination in both matchers: it stays in both rows with its registered status
                arm = arm_of(arms, sc_by[scan]["mode"])
                rf = find_run_file(fetch_root, arm, scan)
                raw = raw_items(rf)
                if raw is None:
                    excluded[scan] = "no label map result: the run file of the scan is unreadable"
                    continue
                rf_auto = find_run_file(Path(fetch) / "root", arm, scan)
                sset = (rf_auto or rf).parent.name
                if root == "root_m":
                    ms = masks_source(rf)
                    if ms is not None and tuple(Path(ms).parts[-5:]) != ("root", "runs", arm, sset, f"{scan}.masks"):
                        excluded[scan] = f"the masks-first run's masks_source ({Path(ms).name}) is not the automatic run's saved masks of this arm and scan"
                        continue
                lm_path = label_map_path(Path(refmasks), arm, sset, scan, info["frame"])
                if not lm_path.is_file():
                    excluded[scan] = f"no label map of the reference frame ({lm_path.name}) for {arm}"
                    continue
                try:
                    cls_masks = classify_points(info["points"], raw, load_label_map(lm_path), info["w"], info["h"])
                except (ValueError, OSError) as e:                                                   # a label shared by two items, or a label map that cannot be read: A5 point 5, "no label map"
                    excluded[scan] = f"no label map result: {str(e)[:100]}"
                    continue
                cls, fb = scan_fallback(cls_masks, raw, info["points"], Path(scans_root) / scan / "frames.jsonl", info["frame"], lift_path(Path(refmasks), root, arm, sset, scan))      # A5.2
                items = _items_for(res, raw)
                by_id = {it["item_id"]: it for it in items}
                matches[scan] = {food: (by_id.get(c["item"]) if c["outcome"] == "matched" else None) for food, c in cls["foods"].items()}
                scan_info[scan] = {"cls": cls, "cls_masks": cls_masks, "fallback": fb, "items": items, "raw": raw, "frame": info["frame"], "arm": arm, "points": info["points"]}
            sess_c = _flip_invalid(validated, excluded) if excluded else validated
            orig = RS.match_items

            def fn(truth, pred, how_, _m=matches, _o=orig):
                scan = truth[0]["scan_folder"] if truth else None
                if scan in _m and truth and all(t["kind"] == "food" for t in truth):
                    return {t["item_id"]: _m[scan].get(t["item_id"]) for t in truth}
                return _o(truth, pred, how_)

            sub_reg = out / "tables_region" / family / order
            with patched_match(fn):
                reg = D.score_combo(sess_c, fetch_root, arms["guided"], arms["free"], pmode, parts, coordination, f"{label}, {family} pipeline, {order} order, REGION IDENTITY (A5)", boot, seed,
                                    sub_reg, a3.get("primary_pipeline"))
            if excluded or registered_tabs is None or (family, order) not in registered_tabs:
                same = D.score_combo(sess_c, fetch_root, arms["guided"], arms["free"], pmode, parts, coordination, f"{label}, {family} pipeline, {order} order, registered matcher on the compared scans", boot,
                                     seed, out / "tables_registered_same_scans" / family / order, a3.get("primary_pipeline"))["T"]
            else:
                same = registered_tabs[(family, order)]
            comp = {"role": combination_role(a3, family, order), "excluded": excluded, "registered_same_scans": _stat_row(same), "region": _stat_row(reg["T"]),
                    "registered_matching_mode": how}
            comp["difference"] = {k: _diff(comp["region"][k], comp["registered_same_scans"][k]) for k in ("est", "scan_abs_median", "scan_abs_mean", "item_abs_median", "p1_missing_as_minus100")}
            counts = {m: {"scans": 0, "foods": 0, "matched": 0, "missing": 0, "ambiguous": 0, "merged_items": 0, "merged_volume_ml": 0.0, "extra_items": 0, "extra_volume_ml": 0.0,
                          "cells_differ": 0, "swaps": 0, "one_sided": 0, "foods_affected": 0, "mask_missing": 0, "by_projection": 0, "projection_ambiguous": 0} for m in ("guided", "free")}
            fb_rows: list[dict] = []
            fb_unavailable: dict[str, str] = {}
            affected: dict[str, set] = {"guided": set(), "free": set()}
            for scan, si in scan_info.items():
                sc = sc_by[scan]
                if not sc["valid"] or scan in excluded:
                    continue
                mode = sc["mode"]
                truths = [dict(p, vol_truth_ml=p["vol_truth_ml"]) for p in pairs_by.get(scan, [])]
                reg_m = GD.match_items(truths, results[scan]["items"], how)                     # amendment A6: the registered matcher with the guard
                c = counts[mode]
                c["scans"] += 1
                c["merged_items"] += len(si["cls"]["merged_items"])
                by_id = {it["item_id"]: it for it in si["items"]}
                c["merged_volume_ml"] += sum((by_id[i].get("volume_ml") or 0.0) for i in si["cls"]["merged_items"] if i in by_id)
                c["extra_items"] += len(si["cls"]["extra_items"])
                c["extra_volume_ml"] += sum((by_id[i].get("volume_ml") or 0.0) for i in si["cls"]["extra_items"] if i in by_id)
                claimed = {cl_["item"] for cl_ in si["cls"]["foods"].values() if cl_["outcome"] == "matched"}
                for it in si["items"]:
                    if GD.flagged(it):
                        role = "merged" if it["item_id"] in si["cls"]["merged_items"] else ("matched by region" if it["item_id"] in claimed else "extra")
                        np_rows.append({"combination": comb, "pipeline": family, "order": order, "scan_folder": scan, "plate_id": sc["plate_id"], "mode": mode, "arm": si["arm"], "item_id": it["item_id"],
                                        "name": it.get("name"), "volume_ml": it.get("volume_ml"), "role": role, "flag": GD.FLAG})
                for t in truths:
                    if t["kind"] != "food":
                        continue
                    food = t["item_id"]
                    cl = si["cls"]["foods"][food]
                    c["foods"] += 1
                    c[cl["outcome"]] += 1
                    clm = si["cls_masks"]["foods"][food]
                    c["mask_missing"] += int(clm["outcome"] == "missing")
                    if cl["via"] == "projection":
                        c["by_projection" if cl["outcome"] == "matched" else "projection_ambiguous"] += 1
                    if clm["outcome"] == "missing":
                        d = si["fallback"]["foods"].get(food, {})
                        fb_rows.append({"combination": comb, "scan_folder": scan, "plate_id": sc["plate_id"], "mode": mode, "arm": si["arm"], "food": food, "food_name": t["food_name"], "reference_frame": si["frame"],
                                        "click_x": si["points"][food][0], "click_y": si["points"][food][1], "top_points": d.get("top"), "second_points": d.get("second"), "winner_item": d.get("winner"),
                                        "outcome": cl["outcome"], "status": d.get("status", si["fallback"]["reason"])})
                    r_item = reg_m.get(food)
                    z_item = matches[scan].get(food)
                    r_id = None if r_item is None else r_item.get("item_id")
                    z_id = None if z_item is None else z_item.get("item_id")
                    differs = r_id != z_id
                    if differs:
                        c["cells_differ"] += 1
                        c["swaps" if (r_id is not None and z_id is not None) else "one_sided"] += 1
                        affected[mode].add(food)
                    cell_rows.append({"combination": comb, "role": comp["role"], "scan_folder": scan, "plate_id": sc["plate_id"], "mode": mode, "food": food, "food_name": t["food_name"],
                                      "truth_volume_ml": t["vol_truth_ml"], "reference_frame": si["frame"], "region_outcome": cl["outcome"], "region_label": cl["label"],
                                      "region_via": cl["via"], "region_item": z_id, "region_item_name": None if z_item is None else z_item.get("name"), "region_volume_ml": None if z_item is None else z_item.get("volume_ml"),
                                      "registered_item": r_id, "registered_item_name": None if r_item is None else r_item.get("name"),
                                      "registered_volume_ml": None if r_item is None else r_item.get("volume_ml"), "differs": int(differs),
                                      "region_err_pct": _pct(None if z_item is None else z_item.get("volume_ml"), t["vol_truth_ml"]),
                                      "registered_err_pct": _pct(None if r_item is None else r_item.get("volume_ml"), t["vol_truth_ml"])})
            for m in counts:
                counts[m]["foods_affected"] = len(affected[m])
                counts[m]["extra_volume_ml"] = round(counts[m]["extra_volume_ml"], 3)
                counts[m]["merged_volume_ml"] = round(counts[m]["merged_volume_ml"], 3)
            for scan, si in scan_info.items():
                if scan not in excluded and sc_by[scan]["valid"] and si["fallback"]["reason"] and si["fallback"]["reason"] != "no missing food":
                    fb_unavailable[scan] = si["fallback"]["reason"]
            comp["fallback"] = {"foods_missing_under_a5": sum(k["mask_missing"] for k in counts.values()), "assigned": sum(k["by_projection"] for k in counts.values()),
                                "ambiguous": sum(k["projection_ambiguous"] for k in counts.values()), "not_applicable_scans": fb_unavailable}
            comp["fallback"]["stays_missing"] = comp["fallback"]["foods_missing_under_a5"] - comp["fallback"]["assigned"] - comp["fallback"]["ambiguous"]
            fallback_rows += fb_rows
            comp["counts"] = counts
            comp["scans_without_result"] = sorted(s for s in ann if s not in scan_info and s not in excluded)
            summary["combinations"][comb] = comp
    _write_csv(idm / "cells.csv", cell_rows)
    _write_csv(idm / "nonpositive_items.csv", np_rows, GD.COLUMNS)
    _write_csv(idm / "fallback.csv", fallback_rows, FALLBACK_COLUMNS)
    summary["nonpositive"] = np_rows
    (idm / "summary.json").write_text(json.dumps({k: v for k, v in summary.items() if k != "markdown"}, indent=1, default=str))
    summary["markdown"] = section_markdown(summary)
    (idm / "IDMATCH.md").write_text(full_markdown(summary, label))
    return summary


def _write_csv(path: Path, rows: list[dict], cols: list[str] | None = None) -> None:
    cols = cols or (list(rows[0]) if rows else ["combination", "role", "scan_folder", "plate_id", "mode", "food"])
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ----------------------------------------------------------------------------------------------------------------------------
# The text
# ----------------------------------------------------------------------------------------------------------------------------

def _f(x, d: int = 2) -> str:
    """a signed number (a mean signed error, a difference)"""
    return "n/a" if x is None else f"{x:+.{d}f}"


def _fa(x, d: int = 2) -> str:
    """an absolute error: no sign"""
    return "n/a" if x is None else f"{x:.{d}f}"


def _ci(s: dict) -> str:
    if s["est"] is None:
        return "n/a"
    if s["lo"] is None:
        return f"{s['est']:+.2f} [CI withheld]"
    return f"{s['est']:+.2f} [{s['lo']:+.2f}, {s['hi']:+.2f}]" + ("" if s["reliable"] else " (unreliable: < 8 plates)")


SECTION_HEAD = "\n## P1 under region identity (amendment A5; sensitivity, no claim)\n\n"


def section_markdown(summary: dict) -> str:
    """The section of SUMMARY.md: P1 / P2 under both matchers, the counts and the labels.  Never raises on a missing piece: it says why the row is not produced."""
    return SECTION_HEAD + section_body(summary)


def section_body(summary: dict) -> str:
    st = summary["annotation_state"]
    L: list[str] = []
    if st["state"] == "none":
        return "\n".join(L + ["**NOT PRODUCED:** no `regions.csv` in the session folder (the annotation of one point per food and scan, `scripts/real_session/annotate_regions.py`; A5 point 4). Nothing else of the session depends on it.", ""])
    if st["state"] == "changed":
        return "\n".join(L + [f"**REFUSED:** {st['message']}.", ""])
    L += ["Physical identity of every item fixed by an annotated image region (one click per food in one reference frame of the scan; no name, no volume), the registered flow otherwise unchanged. **Sensitivity (A5): "
          "no claim is attached; it neither rescues nor vetoes the primary verdict.** The registered numbers are in the table above and in `tables/`; here the registered matcher is recomputed on exactly the compared scans.", ""]
    if st["state"] == "post_hoc":
        L += [f"> **{st['message']}.**", ""]
    elif st["state"] == "unknown":
        L += [f"> **ORDER NOT VERIFIABLE:** {st['message']}.", ""]
    L += [f"Annotation file `{summary['regions_csv']}`, sha256 `{st.get('hash', '')[:16]}`: {summary.get('n_annotated', 0)} scan(s) with a valid annotation, {len(summary.get('refused', {}))} refused"
          + ("" if not summary.get("refused") else " (" + "; ".join(f"{k}: {'; '.join(v)[:90]}" for k, v in list(summary["refused"].items())[:6]) + (" ..." if len(summary["refused"]) > 6 else "") + ")") + ".", ""]
    if summary.get("file_problems"):
        L += ["File problems: " + "; ".join(summary["file_problems"][:6]) + ".", ""]
    L += ["| pipeline / order | role | scans left out | items (plates) | P1 registered, compared scans: mean signed %, [95 % CI] | P1 region identity | difference (region - registered) | PRIMARY (+-5 %), registered / region | SECONDARY (+-3 %), registered / region |",
          "|---|---|---|---|---|---|---|---|---|"]
    for comb, c in summary["combinations"].items():
        a, b = c["registered_same_scans"], c["region"]
        vr, vg = a["verdicts"] + ["-", "-"], b["verdicts"] + ["-", "-"]
        L.append(f"| {comb} | {c['role']} | {len(c['excluded'])} | {a['n_items']} ({a['n_plates']}) / {b['n_items']} ({b['n_plates']}) | {_ci(a)} | {_ci(b)} | {_f(c['difference']['est'])} | {vr[0]} / {vg[0]} | {vr[1]} / {vg[1]} |")
    L += ["", "| pipeline / order | P2 scan rows | scan median abs %: registered / region (difference) | scan mean abs %: registered / region (difference) | item median abs %: registered / region (difference) | "
          "P1 with misses as -100 %: registered / region (difference) |", "|---|---|---|---|---|---|"]
    for comb, c in summary["combinations"].items():
        a, b, d = c["registered_same_scans"], c["region"], c["difference"]
        L.append(f"| {comb} | {a['n_scans']} / {b['n_scans']} | {_fa(a['scan_abs_median'])} / {_fa(b['scan_abs_median'])} ({_f(d['scan_abs_median'])}) | {_fa(a['scan_abs_mean'])} / {_fa(b['scan_abs_mean'])} ({_f(d['scan_abs_mean'])}) | "
                 f"{_fa(a['item_abs_median'])} / {_fa(b['item_abs_median'])} ({_f(d['item_abs_median'])}) | {_f(a['p1_missing_as_minus100'])} / {_f(b['p1_missing_as_minus100'])} ({_f(d['p1_missing_as_minus100'])}) |")
    L += ["", "| pipeline / order | mode | scans | foods | matched (by projection, A5.2) | missing (under A5, masks only) | still missing / ambiguous (A5.2) | merged items (mL) | extra items (mL) | cells whose item differs (swap / one-sided) | foods affected |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for comb, c in summary["combinations"].items():
        for mode, k in c["counts"].items():
            if k["scans"]:
                L.append(f"| {comb} | {mode} | {k['scans']} | {k['foods']} | {k['matched']} ({k.get('by_projection', 0)}) | {k.get('mask_missing', k['missing'])} | {k['missing']} / {k['ambiguous']} | {k['merged_items']} ({k['merged_volume_ml']:.1f}) | {k['extra_items']} ({k['extra_volume_ml']:.1f}) | "
                         f"{k['cells_differ']} ({k['swaps']} / {k['one_sided']}) | {k['foods_affected']} |")
    fb_lines = []
    for comb, c in summary["combinations"].items():
        f = c.get("fallback") or {}
        if f.get("foods_missing_under_a5") or f.get("not_applicable_scans"):
            na = f.get("not_applicable_scans") or {}
            fb_lines.append(f"* {comb}: {f.get('foods_missing_under_a5', 0)} food(s) missing under A5 (masks only): {f.get('assigned', 0)} assigned by projection, {f.get('ambiguous', 0)} ambiguous, {f.get('stays_missing', 0)} stay missing"
                            + ("" if not na else f"; fallback not applicable on {len(na)} scan(s) ({'; '.join(f'{k}: {v}' for k, v in list(na.items())[:3])}{' ...' if len(na) > 3 else ''})"))
    if fb_lines:
        L += ["", f"Fallback for a click that no item mask contains (amendment A5.2: the item's 3-D points projected into the reference frame, r = {100 * FALLBACK_RADIUS_FRAC:g} % of the image width, at least {FALLBACK_MIN_POINTS} points and "
                  f"{FALLBACK_RATIO:g} times the runner-up's; no name, no volume; one row per food in `idmatch/fallback.csv`):"] + fb_lines
    np_rows = summary.get("nonpositive") or []
    if np_rows:
        roles = Counter(r["role"] for r in np_rows)
        L += ["", f"Items of non-positive volume (amendment A6): {len(np_rows)} in the evaluated scans ({', '.join(f'{k} {v}' for k, v in sorted(roles.items()))}); each is an extra item with the flag "
                  f"\"{GD.FLAG}\" unless it claims a click (then it stays matched, as A5 says); listed in `idmatch/nonpositive_items.csv`."]
    L += ["", "Cells, tables of every combination and the full report: `idmatch/cells.csv`, `idmatch/IDMATCH.md`, `tables_region/<pipeline>/<order>/tables.md`.", ""]
    return "\n".join(L)


def shares_table(summary: dict) -> list[str]:
    """P2's shares of scan rows within 3, 5 and 10 % under the registered matcher (compared scans) and under region identity (A5 point 8 (a))."""
    L = ["", "### Share of the scan rows within 3, 5 and 10 % (P2), registered matcher on the compared scans / region identity (difference: region minus registered, in percentage points)", "", "| pipeline / order | scan rows | within 3 % | within 5 % | within 10 % |", "|---|---|---|---|---|"]
    pct = lambda d, k: "n/a" if not d or d.get(k) is None else f"{100 * d[k]:.0f} %"                    # noqa: E731
    dpp = lambda a, b, k: "n/a" if not a or not b or a.get(k) is None or b.get(k) is None else f"{100 * (b[k] - a[k]):+.0f}"      # noqa: E731
    for comb, c in summary["combinations"].items():
        a, b = c["registered_same_scans"], c["region"]
        L.append(f"| {comb} | {a['n_scans']} / {b['n_scans']} | " + " | ".join(f"{pct(a['share_within'], k)} / {pct(b['share_within'], k)} ({dpp(a['share_within'], b['share_within'], k)} points)" for k in ("3", "5", "10")) + " |")
    return L


def nonpositive_section(summary: dict) -> list[str]:
    """Amendment A6, in the report of the sensitivity row: the items whose volume is not a positive finite number, with their role under region identity (extra, matched by region, merged)."""
    rows = summary.get("nonpositive") or []
    if not rows:
        return []
    L = ["", "### Items of non-positive volume (amendment A6)", "",
         f"Each takes no part in the pairing by volume of the registered matcher, which is run on the compared scans with the guard of A6; under region identity an item that claims a click stays matched with its volume as it is "
         f"(A5 point 6), one that claims none is an extra item with the flag \"{GD.FLAG}\", one that claims several is a merged item. `idmatch/nonpositive_items.csv`.", "",
         "| pipeline / order | scan | plate | mode | arm | item id | name | volume mL | role |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        v = r["volume_ml"]
        L.append(f"| {r['combination']} | {r['scan_folder']} | {r['plate_id']} | {r['mode']} | {r['arm']} | {r['item_id']} | {str(r['name']).replace('|', '/')} | {'none' if v is None else v} | {r['role']} |")
    return L


def full_markdown(summary: dict, label: str) -> str:
    L = [f"# Region identity (amendment A5): {label}", "", section_body(summary)]
    L += nonpositive_section(summary)
    if summary["annotation_state"]["state"] not in ("none", "changed") and summary["combinations"]:
        L += shares_table(summary)
    for comb, c in summary["combinations"].items():
        if c["excluded"]:
            L += ["", f"### Scans left out of the compared set, {comb}", ""] + [f"* `{s}`: {why}" for s, why in sorted(c["excluded"].items())]
        if c["scans_without_result"]:
            L += ["", f"Scans with a registered failure (no usable result; the same in both matchers), {comb}: " + ", ".join(c["scans_without_result"])]
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# The hook of the driver
# ----------------------------------------------------------------------------------------------------------------------------

def idmatch_note(validated: dict, fetch: Path, out: Path, label: str, a3: dict, boot: int, seed: int, regions_csv: Path | None, scans_root: Path, refmasks: Path | None,
                 submitted_dir: Path | None, parts: dict | None, coordination: Path, pmode: str, tabs: dict, derived_root: Path | None = None) -> str:
    """The section of SUMMARY.md for the added row.  Whatever goes wrong here is said in the section and never stops the registered tables, which are already written."""
    head = SECTION_HEAD
    clear_outputs(out)                                                                       # whatever an earlier call left (a file that is no longer there, a refused row) must not stand next to this call's text
    if derived_root is not None:
        return head + ("**NOT PRODUCED:** the pipeline ran on frames subsampled to N (derived scan folders): their frame indices are renumbered, while the reference frame of rule REF is chosen on the "
                       "full scan, so the saved label maps cannot be matched to it. The row is defined for all frames (A3: N = all). The registered tables are not affected.\n")
    if regions_csv is None or not Path(regions_csv).is_file():
        return head + ("**NOT PRODUCED:** no `regions.csv` in the session folder (one point per food and scan, made with `scripts/real_session/annotate_regions.py` BEFORE the chain is submitted; A5 point 4). "
                       "Nothing else of the session depends on it.\n")
    try:
        res = session_region_row(validated, fetch, Path(regions_csv), scans_root, Path(refmasks) if refmasks else Path(fetch).parent / "refmasks", out, coordination, label, boot, seed, a3, parts, pmode,
                                 submitted_dir, tabs)
    except Exception as e:                                                                   # noqa: BLE001
        clear_outputs(out)
        (Path(out) / "idmatch").mkdir(parents=True, exist_ok=True)
        (Path(out) / "idmatch" / "IDMATCH.md").write_text(f"# Region identity (A5): NOT PRODUCED\n\n{e!r}\n")
        return head + f"**NOT PRODUCED:** {e!r} (see `idmatch/IDMATCH.md`). The registered tables are not affected.\n"
    return res["markdown"]


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="which scans have a valid annotation (exit 1 when one has not)")
    c.add_argument("--items", type=Path, required=True)
    c.add_argument("--scans", type=Path, required=True)
    c.add_argument("--plates", type=Path)
    c.add_argument("--scans-root", type=Path, required=True)
    c.add_argument("--regions", type=Path, required=True)
    r = sub.add_parser("refmask-list", help="remote paths (relative to the session root) of the reference-frame label maps of the annotated scans (--kind lifts: of their lift files, A5.2)")
    r.add_argument("--kind", choices=["masks", "lifts", "all"], default="masks")
    r.add_argument("--refmasks", type=Path, help="with --kind lifts: only the runs in which a food is missing under A5, judged from the label maps already fetched into this folder")
    r.add_argument("--fetch", type=Path, required=True)
    r.add_argument("--items", type=Path, required=True)
    r.add_argument("--scans", type=Path, required=True)
    r.add_argument("--plates", type=Path)
    r.add_argument("--scans-root", type=Path, required=True)
    r.add_argument("--regions", type=Path, required=True)
    a = ap.parse_args(argv)
    validated = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    ann, refused, file_problems = annotation_status(validated, a.regions, a.scans_root)
    if a.cmd == "check":
        for p in file_problems:
            print(f"FILE: {p}")
        print(f"{len(ann)} valid scan(s) with a valid annotation, {len(refused)} without")
        for s, pr in sorted(refused.items()):
            print(f"  {s}: {'; '.join(pr)}")
        return 0 if not refused and not file_problems else 1
    from eval import realsession_driver as D
    for line in refmask_paths(validated, a.fetch, ann, D.FAMILIES, a.kind, getattr(a, "refmasks", None)):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
