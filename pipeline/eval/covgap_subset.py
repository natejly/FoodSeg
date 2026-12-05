"""covgap_subset: the frame-subset layer of the coverage-gap track (docs/COV_GAP.md 0.8): "all frames except those whose azimuth lies in a given sector", for a real scan and for a simulated scan.

numpy / json only (it is also run on the cluster by the subset-directory builder `eval.covgap_sim_prep`); nothing of `foodscan` is imported or changed.

Definitions (docs/COV_GAP.md 0.8.1 to 0.8.4):
  centre o         REAL scans: the least-squares point closest to the optical axes of all frames of the FULL scan with tracking state normal (the formula of `foodscan.run_meal.look_at`).  SIMULATED scans: the
                   centre of the ground-truth item's bounding box (`item_centre_from_gt`; docs/COV_GAP.md 0.8.11 amendment).  Fixed for every subset of the scan.
  azimuth          direction of a frame's camera centre about the vertical axis through o: atan2(rel . v0, rel . u0), rel = c - o, up = ARKit +Y, u0 = +X, v0 = up x u0 (= -Z); degrees in [0, 360);
                   increasing azimuth = counter-clockwise seen from above (the construction of `foodscan.volume.auto_carve` with the horizontal world basis).
  placement j      missing sector = the arc [s_j, s_j + G), s_j = a_0 + j x step, a_0 = azimuth of row 0 of frames.jsonl; step 60 degrees (real scans, j = 0..5) or 90 degrees (simulated, j = 0..3).
  boundary         half-open: a frame is dropped iff (az - s_j) mod 360 < G (exactly at s_j: dropped; exactly at s_j + G: kept); no tolerance.  Evaluated on the azimuth RELATIVE to the first frame
                   (rel = (az - a_0) mod 360, rel[0] = 0.0 exactly, sector start 60 j or 90 j exactly), which is the same rule but makes the frames at a_0 exact when an edge coincides with them.
  gaps             nominal = G; actual = largest circular difference between consecutive KEPT azimuths (the `auto_carve` formula on the kept frames about the same o); reported = the integer the shipped
                   gate prints in the `why` of the stock run (`parse_reported_gap`).
Real scans: `subset(...)["kept"]` are the positions of the kept rows of frames.jsonl (given to `eval.realcheck_run.make_work`).  Simulated scans: `make_subset_dir` writes a scan directory of links.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import numpy as np

ARKIT_UP = (0.0, 1.0, 0.0)
GAPS_DEG = (60, 90, 120, 150, 180)                   # the grid of docs/COV_GAP.md 0.3 (0 = the full scan)
STEP_DEG = {"real": 60.0, "sim": 90.0}               # placements: every 60 degrees (E-real, 6 of them), every 90 degrees (E-sim, 4 of them)
LINK_DIRS = ("rgb", "depth", "conf", "smooth_depth", "gt")
MARK = "covgap_subset.json"                          # written into every subset directory: only a directory that holds it is ever rebuilt or removed


# ------------------------------------------------------------------------------------------------------------------------------ poses
def read_lines(path) -> list[str]:
    """The non-empty lines of a frames.jsonl, exactly as written."""
    return [ln for ln in Path(path).read_text().splitlines() if ln.strip()]


def read_rows(path) -> list[dict]:
    return [json.loads(ln) for ln in read_lines(path)]


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def camera_centres(rows) -> np.ndarray:
    """(n, 3) camera centres (the translation of the ARKit camera-to-world transform)."""
    return np.array([np.array(r["transform"], float)[:3, 3] for r in rows], float).reshape(-1, 3)


def optical_axes(rows) -> np.ndarray:
    """(n, 3) unit optical axes in the world frame: ARKit looks along -Z of the camera, which is +Z of the OpenCV camera-to-world of `foodscan.loader` (T @ diag(1, -1, -1))."""
    return np.array([-np.array(r["transform"], float)[:3, 2] for r in rows], float).reshape(-1, 3)


def look_at_point(rows) -> np.ndarray:
    """Least-squares point closest to the optical axes of the frames with tracking state normal (`foodscan.run_meal.look_at`: it uses `scan.good_frames()`)."""
    good = [r for r in rows if r.get("trackingState", "normal") == "normal"]
    if not good:
        raise ValueError("no frame with tracking state normal")
    A, b = np.zeros((3, 3)), np.zeros(3)
    for c, d in zip(camera_centres(good), optical_axes(good)):
        d = d / np.linalg.norm(d)
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ c
    return np.linalg.solve(A, b)


def item_centre_from_gt(gt: dict) -> np.ndarray:
    """Centre of the union of the axis-aligned bounding boxes (`items[*].bbox_arkit` = [min corner, max corner] in the ARKit frame) of the ground-truth items of a simulated scan: the item the azimuth is measured about."""
    bb = np.array([it["bbox_arkit"] for it in gt["items"]], float)
    return (bb.min(axis=(0, 1)) + bb.max(axis=(0, 1))) / 2


def horizontal_basis(up=ARKIT_UP) -> tuple[np.ndarray, np.ndarray]:
    """(u0, v0) of the horizontal plane: u0 = world +X made horizontal, v0 = up x u0 (a right-handed rotation about `up`)."""
    up = np.asarray(up, float)
    up = up / np.linalg.norm(up)
    x = np.array([1.0, 0.0, 0.0])
    u0 = x - up * (x @ up)
    if np.linalg.norm(u0) < 1e-9:
        u0 = np.array([0.0, 0.0, 1.0]) - up * (up[2])
    u0 = u0 / np.linalg.norm(u0)
    return u0, np.cross(up, u0)


def azimuths_deg(centres, o, up=ARKIT_UP) -> np.ndarray:
    """Azimuth in degrees, [0, 360), of each camera centre about the vertical axis through `o`."""
    u0, v0 = horizontal_basis(up)
    rel = np.asarray(centres, float).reshape(-1, 3) - np.asarray(o, float)
    az = np.mod(np.degrees(np.arctan2(rel @ v0, rel @ u0)), 360.0)
    az[az >= 360.0] = 0.0                              # -1e-17 mod 360 rounds to 360.0
    return az


def largest_gap_deg(az) -> float:
    """Largest circular difference between consecutive azimuths (degrees); 360 for fewer than two."""
    s = np.sort(np.asarray(az, float))
    if len(s) < 2:
        return 360.0
    return float(np.max(np.diff(np.r_[s, s[0] + 360.0])))


# ------------------------------------------------------------------------------------------------------------------------------ the sector
def sector_start_deg(a0: float, placement: int, step: float) -> float:
    return float(np.mod(a0 + placement * step, 360.0))


def drop_mask(az, start: float, gap: float) -> np.ndarray:
    """True for the frames inside the half-open sector [start, start + gap) (degrees, increasing direction)."""
    return np.mod(np.asarray(az, float) - start, 360.0) < gap


def _circ(x: np.ndarray) -> np.ndarray:
    x = np.mod(x, 360.0)
    return np.minimum(x, 360.0 - x)


def subset(rows, gap: float, placement: int, step: float, o=None) -> dict:
    """The kept / dropped frame positions (rows of frames.jsonl) of one (gap, placement) of a scan, with the record of docs/COV_GAP.md 0.8.

    gap 0 keeps every frame (placement must be 0).  `o` = the orbit centre; None = computed from `rows` (pass the full scan's value when `rows` is already a subset)."""
    n = len(rows)
    if not 0 <= gap < 360:
        raise ValueError(f"gap {gap} outside [0, 360)")
    n_place = int(round(360.0 / step))
    if not 0 <= placement < n_place:
        raise ValueError(f"placement {placement} outside 0..{n_place - 1} for step {step}")
    if gap == 0 and placement != 0:
        raise ValueError("gap 0 has a single placement (0)")
    o = look_at_point(rows) if o is None else np.asarray(o, float)
    az = azimuths_deg(camera_centres(rows), o)
    a0 = float(az[0])
    rel = np.mod(az - a0, 360.0)                       # azimuth relative to the first frame: rel[0] == 0.0 exactly, so an edge that falls on frame 0 (G a multiple of the step) is decided exactly
    s_rel = placement * step                           # exact (60 j, 90 j); the absolute start is s = a_0 + s_rel
    s = sector_start_deg(a0, placement, step)
    drop = drop_mask(rel, s_rel, gap) if gap > 0 else np.zeros(n, bool)
    kept = [int(i) for i in np.nonzero(~drop)[0]]
    dropped = [int(i) for i in np.nonzero(drop)[0]]
    margin = None
    if gap > 0 and n:
        d = np.mod(rel - s_rel, 360.0)
        margin = float(min(_circ(d).min(), _circ(d - gap).min()))      # angular distance of the closest frame to either edge of the sector
    return {"n_frames": n, "gap_deg": float(gap), "placement": int(placement), "step_deg": float(step), "centre": [float(x) for x in o], "a0_deg": a0,
            "sector_start_deg": None if gap == 0 else s, "sector_end_deg": None if gap == 0 else float(np.mod(s + gap, 360.0)),
            "kept": kept, "dropped": dropped, "n_kept": len(kept), "n_dropped": len(dropped),
            "full_gap_deg": largest_gap_deg(az), "actual_gap_deg": largest_gap_deg(az[kept]) if kept else 360.0,
            "edge_margin_deg": margin, "n_not_normal": int(sum(1 for r in rows if r.get("trackingState", "normal") != "normal"))}


def placements(kind: str) -> range:
    return range(int(round(360.0 / STEP_DEG[kind])))


def grid(kind: str):
    """The (gap, placement) pairs of an experiment: (0, 0) then every gap of the grid with every placement."""
    yield 0, 0
    for g in GAPS_DEG:
        for j in placements(kind):
            yield g, j


_GAP_RE = re.compile(r"azimuth gap (\d+) deg")


def parse_reported_gap(why) -> int | None:
    """The integer of the shipped gate's `why` ('<n> views, azimuth gap <X> deg, sigma <s> mm' or 'largest azimuth gap <X> deg > 210'); None when the string carries none
    ('forced', '<n> views < 8', 'depth noise estimate ... outside ...')."""
    m = _GAP_RE.search(str(why or ""))
    return int(m.group(1)) if m else None


# ------------------------------------------------------------------------------------------------------------------------------ simulated scans: a scan directory of links
def gt_with_subset(gt: dict, src: Path, kept: list[int], record: dict) -> dict:
    """The parent's gt.json with `gt_frame_map` (position of each kept frame in the generator's spec: the parent's own map composed with the kept positions) and `views_subset`, the layout of
    `eval.lowring_subset` / `eval.tdsim_views.make_subset`; `depth_sensor.source_scan` is set (to the parent) when the parent has none, so that `eval.gsr_common.spec_gt_poses` finds the spec."""
    gt = json.loads(json.dumps(gt))
    base = gt.get("gt_frame_map") or list(range(record["n_frames"]))
    ds = dict(gt.get("depth_sensor") or {})
    ds.setdefault("source_scan", str(src))
    gt["depth_sensor"] = ds
    gt["gt_frame_map"] = [int(base[i]) for i in kept]
    gt["views_subset"] = {"n": len(kept), "from": str(src), "indices": [int(i) for i in kept], "kind": "covgap", "gap_deg": record["gap_deg"], "placement": record["placement"],
                          "sector_start_deg": record["sector_start_deg"], "nopose": False}
    return gt


def make_subset_dir(src, dst, record: dict, src_lines: list[str] | None = None) -> bool:
    """Write the subset scan directory `dst` of the scan `src` for `record["kept"]` (per-frame directories linked whole, the kept rows of frames.jsonl unchanged, meta.json, gt.json with the
    subset fields).  Idempotent: an existing directory with the same record is left alone (returns False); a directory without our marker is never touched (RuntimeError)."""
    src, dst = Path(os.path.abspath(src)), Path(os.path.abspath(dst))     # absolute: a relative link target would be resolved against the link's own directory and dangle
    lines = src_lines if src_lines is not None else read_lines(src / "frames.jsonl")
    kept = record["kept"]
    if record["n_frames"] != len(lines):
        raise ValueError(f"{src}: the record is for {record['n_frames']} frames, the scan has {len(lines)}")
    if dst.exists() or dst.is_symlink():
        mark = dst / MARK
        if not mark.is_file():
            raise RuntimeError(f"{dst} exists and is not a covgap subset directory: not touched")
        if json.loads(mark.read_text()) == record:
            return False
    tmp = dst.parent / (dst.name + ".covgaptmp")             # built aside and renamed: a crashed run leaves no half-built `dst`
    dst.parent.mkdir(parents=True, exist_ok=True)
    if tmp.exists() or tmp.is_symlink():
        shutil.rmtree(tmp)                                   # rmtree unlinks links, it never follows them
    tmp.mkdir()
    for sub in LINK_DIRS:
        if (src / sub).exists():
            os.symlink(src / sub, tmp / sub)
    (tmp / "frames.jsonl").write_text("".join(lines[i] + "\n" for i in kept))
    meta = json.loads((src / "meta.json").read_text())
    meta["savedFrames"] = len(kept)
    (tmp / "meta.json").write_text(json.dumps(meta, indent=2))
    gt = json.loads((src / "gt.json").read_text())
    (tmp / "gt.json").write_text(json.dumps(gt_with_subset(gt, src, kept, record), indent=1))
    (tmp / MARK).write_text(json.dumps(record))
    if dst.exists():
        shutil.rmtree(dst)                                   # ours (marker checked above), record differs: replaced
    os.rename(tmp, dst)
    return True
