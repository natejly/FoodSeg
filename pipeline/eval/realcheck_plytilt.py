"""realcheck 3(a), third real scan: tilt of the table in the stored fused cloud of 20261002_210342 (poses + fused.ply only; its rgb / depth folders are empty).  numpy only.

    python -m eval.realcheck_plytilt FUSED.ply --out OUT.json

Reads a binary little-endian or ascii PLY (x y z first), RANSAC plane on the lowest 2 cm band of the dominant near-horizontal plane (same recipe as foodscan.volume.fit_support_plane_info,
without Open3D), reports the angle between its normal and ARKit +Y and the point count.  The cloud was fused from the raw ARKit poses of that session (ARKit world frame: +Y = gravity from the IMU).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

DT = {"float": "<f4", "float32": "<f4", "double": "<f8", "float64": "<f8", "uchar": "u1", "uint8": "u1", "char": "i1", "int": "<i4", "int32": "<i4", "uint": "<u4", "uint32": "<u4", "short": "<i2", "ushort": "<u2"}


def read_ply(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    hdr_end = raw.index(b"end_header") + len(b"end_header")
    hdr_end = raw.index(b"\n", hdr_end) + 1
    hdr = raw[:hdr_end].decode("ascii", "ignore").splitlines()
    fmt = [h for h in hdr if h.startswith("format")][0].split()[1]
    nv = int([h for h in hdr if h.startswith("element vertex")][0].split()[2])
    props, in_v = [], False
    for h in hdr:
        if h.startswith("element"):
            in_v = h.startswith("element vertex")
        elif h.startswith("property") and in_v:
            t = h.split()
            props.append((t[2], DT[t[1]]))
    if fmt == "ascii":
        return np.loadtxt(path.open("rb"), skiprows=len(hdr), max_rows=nv, usecols=(0, 1, 2))
    a = np.frombuffer(raw, dtype=np.dtype(props), count=nv, offset=hdr_end)
    return np.stack([a["x"], a["y"], a["z"]], 1).astype(np.float64)


def ransac_plane(P, thr=0.002, iters=3000, seed=0, up=np.array([0.0, 1.0, 0.0]), max_deg=15):
    rng = np.random.default_rng(seed)
    sub = P[rng.choice(len(P), min(len(P), 40000), replace=False)]
    best = (None, -1)
    for _ in range(iters):
        t = sub[rng.integers(0, len(sub), 3)]
        n = np.cross(t[1] - t[0], t[2] - t[0]); ln = np.linalg.norm(n)
        if ln < 1e-12:
            continue
        n /= ln
        if n @ up < 0:
            n = -n
        if n @ up < np.cos(np.radians(max_deg)):
            continue
        c = int((np.abs((sub - t[0]) @ n) < thr).sum())
        if c > best[1]:
            best = ((n, -n @ t[0]), c)
    n, d = best[0]
    for _ in range(3):
        inl = np.abs(P @ n + d) < thr
        c = P[inl].mean(0)
        n = np.linalg.svd(P[inl] - c, full_matrices=False)[2][-1]
        n = n if n @ up >= 0 else -n
        d = -n @ c
    return n, d, int(inl.sum())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ply", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    P = read_ply(a.ply)
    n, d, k = ransac_plane(P)
    h = P @ n + d
    low = P[h < 0.02]
    n2, d2, k2 = ransac_plane(low, seed=1)
    out = {"ply": str(a.ply), "n_points": int(len(P)), "coarse": {"tilt_deg": float(np.degrees(np.arccos(np.clip(n[1], -1, 1)))), "n_inliers": k},
           "low_band": {"tilt_deg": float(np.degrees(np.arccos(np.clip(n2[1], -1, 1)))), "n_inliers": k2, "n_points": int(len(low))}}
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
