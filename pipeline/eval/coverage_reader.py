"""Reader for the coverage guide output of the iOS capture app (docs/COVERAGE_UI.md).

A scan recorded with the coverage guide on carries, next to the usual files,

* ``meta.json`` key ``"coverage"``: the summary (config used, completion %, per-sector low-band flags, voxel / count histograms,
  whether the voxel cap was hit, seconds of scanning), schema ``coverage_summary_v1``;
* optionally ``coverage_voxels.bin`` (Settings, "Save voxel map with the scan"): the compact voxel map, format below.

* ``meta.json`` key ``"guideMode"`` (additive): ``"guided"`` | ``"free"`` | ``"off"`` for rear-LiDAR scans, absent for front TrueDepth scans and
  scans recorded before the key existed. ``"free"`` = a free scan: the guide was hidden from the user, the engine still ran silently and
  the ``coverage`` summary is what the guide would have shown. Read it with `load_guide_mode`.

The percentage the app shows is labelled "surface covered", never "complete" (docs/BAYES_FUSION.md, App constants); the JSON key names
``completionPercent`` / ``completeAtEnd`` / ``completionReachedSeconds`` of schema v1 keep their old names.

Scans without the engine (older scans, front TrueDepth mode, mode "off") have no summary; `load_summary` returns None.

Voxel dump format (little endian): 40-byte header (magic ``CVX1``, u32 version = 1, u32 voxel count, u32 azimuth bins, f32 voxel size,
f32 centre x, y, z, f32 table height (NaN = unknown), u32 reserved), then ``count`` records of 17 bytes: i32 ix, iy, iz (world grid
index, voxel centre = (i + 0.5) * voxel size, ARKit world frame with +Y up), u32 direction mask (bit = band * azimuth_bins + azimuth bin;
band 0 = camera below 30 deg as seen from the voxel, 1 = 30-55, 2 = above 55; azimuth bin b covers [-pi + b 2pi/n, -pi + (b+1) 2pi/n) of
atan2(z, x) of the direction voxel -> camera), u8 observation count (saturates at 255).
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

HEADER = struct.Struct("<4sIIIfffffI")        # 40 bytes
RECORD_DTYPE = np.dtype([("ix", "<i4"), ("iy", "<i4"), ("iz", "<i4"), ("mask", "<u4"), ("count", "u1")])
assert HEADER.size == 40 and RECORD_DTYPE.itemsize == 17


def load_summary(scan_dir: str | Path) -> dict | None:
    """The ``coverage`` object of ``<scan_dir>/meta.json`` or None if the scan has none."""
    meta = json.loads((Path(scan_dir) / "meta.json").read_text())
    cov = meta.get("coverage")
    if cov is not None and cov.get("schema") != "coverage_summary_v1":
        raise ValueError(f"unknown coverage schema {cov.get('schema')!r}")
    return cov


def load_guide_mode(scan_dir: str | Path) -> str | None:
    """Top-level ``guideMode`` of ``<scan_dir>/meta.json`` ("guided" | "free" | "off") or None (older scan / TrueDepth scan)."""
    meta = json.loads((Path(scan_dir) / "meta.json").read_text())
    gm = meta.get("guideMode")
    if gm is not None and gm not in ("guided", "free", "off"):
        raise ValueError(f"unknown guideMode {gm!r}")
    return gm


def load_voxels(path: str | Path) -> tuple[dict, np.ndarray]:
    """(header dict, structured array with fields ix, iy, iz, mask, count). Raises ValueError on a bad file."""
    raw = Path(path).read_bytes()
    if len(raw) < HEADER.size:
        raise ValueError("coverage dump too short")
    magic, version, n, bins, vsize, cx, cy, cz, table_y, _ = HEADER.unpack_from(raw)
    if magic != b"CVX1" or version != 1:
        raise ValueError(f"not a coverage dump (magic {magic!r}, version {version})")
    if len(raw) != HEADER.size + n * RECORD_DTYPE.itemsize:
        raise ValueError("coverage dump size does not match its voxel count")
    arr = np.frombuffer(raw, dtype=RECORD_DTYPE, count=n, offset=HEADER.size)
    header = {
        "count": n, "azimuth_bins": bins, "voxel_size": vsize,
        "centre": None if not np.isfinite([cx, cy, cz]).all() else (cx, cy, cz),
        "table_y": None if not np.isfinite(table_y) else table_y,
    }
    return header, arr


def voxel_centres(header: dict, arr: np.ndarray) -> np.ndarray:
    """(n, 3) float64 voxel centres in the ARKit world frame (metres)."""
    ijk = np.stack([arr["ix"], arr["iy"], arr["iz"]], axis=1).astype(np.float64)
    return (ijk + 0.5) * header["voxel_size"]


def voxel_scores(arr: np.ndarray, full_count: int = 10, full_bins: int = 3) -> np.ndarray:
    """Per-voxel score = min(1, count / full_count, distinct direction bins / full_bins), as in the app (CoverageEngine.score)."""
    bins = np.array([bin(int(m)).count("1") for m in arr["mask"]], dtype=np.float64) if len(arr) else np.zeros(0)
    return np.minimum(1.0, np.minimum(arr["count"] / full_count, bins / full_bins))


def summary_row(cov: dict) -> dict:
    """Flat per-scan row for joining coverage with the volume error (one scan per row)."""
    low = cov.get("sectorLowSeen", [])
    occ = cov.get("sectorOccupied", [])
    return {
        "completion_pct": cov["completionPercent"],
        "density_full_pct": cov["densityFullPercent"],
        "sector_pct": cov["sectorPercent"],
        "ring_pct": cov.get("ringPercent"),
        "complete_at_end": cov["completeAtEnd"],
        "complete_reached_s": cov.get("completionReachedSeconds"),
        "sectors_occupied": int(sum(occ)),
        "sectors_low_seen": int(sum(bool(a and b) for a, b in zip(occ, low))),
        "food_voxels": cov["foodVoxelCount"],
        "voxels": cov["voxelCount"],
        "cap_hit": cov["capHit"],
        "scan_seconds": cov["scanSeconds"],
        "frames": cov["framesProcessed"],
        "frames_dropped": cov["framesDropped"],
        "table_height_m": cov.get("tableHeightM"),
        "dish_height_m": cov.get("dishHeightM"),
        "food_low_band_share": (cov["bandFoodVoxels"][0] / cov["foodVoxelCount"]) if cov["foodVoxelCount"] else None,
        "guide_mode": cov.get("guideMode"),
        "n_items": len(cov.get("itemFoodVoxels", [])) if "itemFoodVoxels" in cov else None,
        "min_item_pct": cov.get("minItemPercent"),
    }
