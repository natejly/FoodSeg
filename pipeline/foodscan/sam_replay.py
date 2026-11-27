"""Replay of cached SAM 3 image-mode detections (written by eval.samlift_dump) through segment_scan.

Dump = one npz per scene: `index` (json: {"prompts": [...], "frames": {fi: {"hw": [H, W], "dets": {prompt: n}}}}),
`s_<fi>_<pi>` (float32 scores, descending) and `m_<fi>_<pi>` (np.packbits of the (n, H, W) bool masks).
ReplayBackend has the set_image / detect interface of segment.Sam3ImageBackend; segment_scan visits frames in
sorted order, so the k-th set_image call is frame k.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def frame_entry(prompts: list[str], dets: dict, fi: int, arrs: dict, hw_hint=None) -> dict:
    """Store one frame's {prompt: (masks (N,H,W) bool, scores (N,))} into `arrs`; returns its index entry."""
    hw, cnt = hw_hint, {}
    for pi, p in enumerate(prompts):
        m, s = dets[p]
        m = np.asarray(m, bool)
        hw = hw or list(m.shape[-2:])
        arrs[f"s_{fi}_{pi}"] = np.asarray(s, np.float32)
        arrs[f"m_{fi}_{pi}"] = np.packbits(m.reshape(-1))
        cnt[p] = len(s)
    return {"hw": hw, "dets": cnt}


def save_dump(path: Path, prompts: list[str], frames: list[dict], extra: dict | None = None) -> None:
    arrs, idx = {}, {"prompts": list(prompts), "frames": {}, **(extra or {})}
    for fi, dets in enumerate(frames):
        idx["frames"][str(fi)] = frame_entry(prompts, dets, fi, arrs)
    np.savez_compressed(path, index=np.array(json.dumps(idx)), **arrs)


class ReplayBackend:
    def __init__(self, dump: Path):
        self.z = np.load(dump, allow_pickle=False)
        self.idx = json.loads(str(self.z["index"]))
        self.pi = {p: i for i, p in enumerate(self.idx["prompts"])}
        self.calls = 0

    def set_image(self, img):
        fi, self.calls = self.calls, self.calls + 1
        f = self.idx["frames"].get(str(fi))
        if f is None:
            raise IndexError(f"replay dump has {len(self.idx['frames'])} frames, frame {fi} requested")
        if f["hw"] is not None and (img.height, img.width) != tuple(f["hw"]):
            raise ValueError(f"frame {fi}: image is {(img.height, img.width)}, dump was made at {tuple(f['hw'])}")
        return fi

    def detect(self, state: int, prompt: str):
        if prompt not in self.pi:
            raise KeyError(f"prompt {prompt!r} not in the SAM dump (has {self.idx['prompts']})")
        f, k = self.idx["frames"][str(state)], self.pi[prompt]
        n, (h, w) = f["dets"][prompt], f["hw"]
        s = self.z[f"s_{state}_{k}"].astype(np.float32)
        m = np.unpackbits(self.z[f"m_{state}_{k}"], count=n * h * w).reshape(n, h, w).astype(bool)
        return m, s
