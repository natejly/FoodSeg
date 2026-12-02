"""Shared pieces of the synthetic-scene QA gate (see synth.qa_gate): result records and the scene loader.

Importable without Blender / torch (numpy, PIL, scipy only; open3d is never required).

A check returns a dict  {name: result}  where result = res(status, value, threshold, msg, **extra).
status is "pass" | "warn" | "fail" | "na" (not applicable / data missing, never fails a scene).
Frames used throughout: WORLD = Blender world (z up, table plane z = 0, metres), obtained from the ARKit
frame of points.npz / frames.jsonl / gt.json with A2W = inv(gt["world_to_arkit"]).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

CONTAINER_ID, DISTRACTOR_ID, TABLE_ID = 254, 253, 252      # labels in points.npz / seg_ids
STATUS_ORDER = {"pass": 0, "na": 0, "warn": 1, "fail": 2}


def res(status: str, value=None, threshold=None, msg: str = "", **extra) -> dict:
    """One check result: measured `value`, the `threshold` it was compared with, a one-line message."""
    assert status in STATUS_ORDER, status
    if isinstance(value, (np.floating, np.integer)):
        value = value.item()
    return {"status": status, "value": value, "threshold": threshold, "msg": msg, **extra}


def grade(value: float, warn: float, fail: float, *, higher_is_worse: bool = True, msg: str = "", **extra) -> dict:
    """pass / warn / fail by comparing `value` with the warn and fail thresholds (value NaN -> fail)."""
    v = float(value)
    if not np.isfinite(v):
        return res("fail", v, [warn, fail], msg or "non-finite", **extra)
    bad = (lambda t: v > t) if higher_is_worse else (lambda t: v < t)
    st = "fail" if bad(fail) else "warn" if bad(warn) else "pass"
    return res(st, v, {"warn": warn, "fail": fail}, msg, **extra)


class SceneData:
    """One scene directory, lazily loaded. Every accessor tolerates missing files (returns None / empty)."""

    def __init__(self, path):
        self.dir = Path(path)
        self.id = self.dir.name
        self._cache: dict = {}

    def _memo(self, key, fn):
        if key not in self._cache:
            try:
                self._cache[key] = fn()
            except Exception as e:      # noqa: BLE001  (a malformed file is reported by the structure check)
                self._cache[key] = None
                self._cache[key + "_err"] = f"{type(e).__name__}: {e}"
        return self._cache[key]

    def err(self, key: str) -> str | None:
        return self._cache.get(key + "_err")

    # ---- json -----------------------------------------------------------------------------------------
    @property
    def gt(self) -> dict | None:
        return self._memo("gt", lambda: json.loads((self.dir / "gt.json").read_text()))

    @property
    def meta(self) -> dict | None:
        return self._memo("meta", lambda: json.loads((self.dir / "meta.json").read_text()))

    @property
    def frames(self) -> list[dict] | None:
        """frames.jsonl records (one JSON per line; ARKit camera-to-world `transform`, `intrinsics`, sizes)."""
        return self._memo("frames", lambda: [json.loads(l) for l in (self.dir / "frames.jsonl").read_text().splitlines() if l.strip()])

    @property
    def items(self) -> list[dict]:
        return (self.gt or {}).get("items", []) or []

    # ---- frames ---------------------------------------------------------------------------------------------
    @property
    def W2A(self) -> np.ndarray | None:
        gt = self.gt
        return np.array(gt["world_to_arkit"], float) if gt and "world_to_arkit" in gt else None

    @property
    def A2W(self) -> np.ndarray | None:
        W = self.W2A
        return np.linalg.inv(W) if W is not None else None

    def cam_to_world(self, i: int) -> np.ndarray:
        """4x4 camera-to-world of frame i in the WORLD (z up) frame; camera axes +X right, +Y up, -Z forward."""
        return self.A2W @ np.array(self.frames[i]["transform"], float)

    def K(self, i: int = 0) -> np.ndarray:
        return np.array(self.frames[i]["intrinsics"], float)

    def image_size(self, i: int = 0) -> tuple[int, int]:
        f = self.frames[i]
        return int(f["imageWidth"]), int(f["imageHeight"])

    def project(self, P_world: np.ndarray, i: int) -> tuple[np.ndarray, np.ndarray]:
        """Pixel coordinates (u, v) of world points in frame i (as synth.finalize.mark_visible: +0.5 pixel centres,
        v down) and the z-depth (> 0 in front of the camera)."""
        T = self.cam_to_world(i)
        c = (np.asarray(P_world, float) - T[:3, 3]) @ T[:3, :3]
        z = -c[:, 2]
        zs = np.where(z > 1e-9, z, np.inf)
        K = self.K(i)
        return np.stack([K[0, 0] * c[:, 0] / zs + K[0, 2], K[1, 1] * -c[:, 1] / zs + K[1, 2]], 1), z

    # ---- ground-truth geometry (WORLD frame) --------------------------------------------------------
    def _points(self):
        z = np.load(self.dir / "gt" / "points.npz")
        xyz = z["xyz"].astype(np.float64)
        A2W = self.A2W
        return xyz @ A2W[:3, :3].T + A2W[:3, 3], z["label"]

    def points(self) -> tuple[np.ndarray, np.ndarray] | None:
        """(xyz (N,3) float64 WORLD, label (N,) uint8): surface samples of every item (label = item id), container
        254, clutter 253, table 252. None if gt/points.npz is missing."""
        return self._memo("points", self._points)

    def item_points(self, item_id: int) -> np.ndarray | None:
        p = self.points()
        return None if p is None else p[0][p[1] == item_id]

    def container_points(self) -> np.ndarray | None:
        p = self.points()
        return None if p is None else p[0][p[1] == CONTAINER_ID]

    # ---- per-frame files ----------------------------------------------------------------------------
    def files(self, sub: str, ext: str) -> list[Path]:
        d = self.dir / sub
        return sorted(d.glob(f"*.{ext}")) if d.is_dir() else []
