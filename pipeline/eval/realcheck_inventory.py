"""realcheck step 1: inventory + trajectory statistics of every real phone scan (numpy only; reads frames.jsonl, never the images).

    python -m eval.realcheck_inventory SCAN_DIR [SCAN_DIR ...] --out results/realcheck/inventory.json

Per scan: frames, tracking states, rgb/depth/conf file counts (a scan whose rgb/depth folders are empty keeps only its poses), camera-to-look-at distance,
elevation of the camera above the horizontal plane through the look-at point (ARKit +Y is gravity-aligned up), azimuth arc swept (unwrapped), azimuth
span of the largest gap, ARKit linearSpeed / angularSpeed, median step between frames about the look-at point (the view_policy statistic), and the
ARKit up vector expressed in the camera frame (camera +Y in world, tilt of the phone about gravity).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def load_frames(scan: Path, name="frames.jsonl"):
    return [json.loads(ln) for ln in (scan / name).read_text().splitlines() if ln.strip()]


def lookat(C, D):
    A, b = np.zeros((3, 3)), np.zeros(3)
    for c, d in zip(C, D):
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ c
    return np.linalg.solve(A, b)


def nfiles(d: Path) -> int:
    return len(list(d.iterdir())) if d.is_dir() else 0


def stats(scan: Path) -> dict:
    out = {"scan": scan.name, "path": str(scan)}
    if (scan / "meta.json").exists():
        m = json.loads((scan / "meta.json").read_text())
        out["device"], out["started"] = m.get("device"), m.get("startedAt")
    for k in ("rgb", "depth", "conf", "smooth_depth"):
        out[f"n_{k}"] = nfiles(scan / k)
    fr = load_frames(scan)
    out["frames"] = len(fr)
    out["tracking"] = {s: sum(f.get("trackingState") == s for f in fr) for s in sorted({f.get("trackingState") for f in fr})}
    good = [f for f in fr if f.get("trackingState") == "normal"] or fr
    T = np.array([f["transform"] for f in good], float)
    C, D = T[:, :3, 3], -T[:, :3, 2]   # ARKit camera looks along -Z
    X = lookat(C, D)
    r = C - X
    dist = np.linalg.norm(r, axis=1)
    elev = np.degrees(np.arcsin(np.clip(r[:, 1] / dist, -1, 1)))
    az = np.unwrap(np.arctan2(r[:, 2], r[:, 0]))
    ang = np.arccos(np.clip(((r[1:] / dist[1:, None]) * (r[:-1] / dist[:-1, None])).sum(1), -1, 1))
    azs = np.sort(np.mod(az, 2 * np.pi))
    gaps = np.diff(np.r_[azs, azs[0] + 2 * np.pi])
    q = lambda a: [float(np.percentile(a, p)) for p in (0, 25, 50, 75, 100)]
    out.update(
        n_good=len(good), lookat_xyz=X.tolist(), dist_m=q(dist), elev_deg=q(elev),
        arc_deg=float(np.degrees(az.max() - az.min())), arc_net_deg=float(np.degrees(az[-1] - az[0])),
        largest_azimuth_gap_deg=float(np.degrees(gaps.max())), step_deg_median=float(np.degrees(np.median(ang))),
        step_deg_p95=float(np.degrees(np.percentile(ang, 95))),
        path_len_m=float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum()),
        linear_speed_mps=q([f.get("linearSpeed", np.nan) for f in good]), angular_speed_dps=q([f.get("angularSpeed", np.nan) for f in good]),
        duration_s=float(fr[-1]["timestamp"] - fr[0]["timestamp"]),
        cam_y_range_m=[float(C[:, 1].min()), float(C[:, 1].max())],
        height_above_lookat_m=q(r[:, 1]),
        image_wh=[good[0].get("imageWidth"), good[0].get("imageHeight")], depth_wh=[good[0].get("depthWidth"), good[0].get("depthHeight")],
        fx=good[0]["intrinsics"][0][0],
    )
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = [stats(s) for s in a.scans]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    for r in res:
        print(r["scan"], r["frames"], "rgb", r["n_rgb"], "depth", r["n_depth"], "elev", [round(x, 1) for x in r["elev_deg"]], "dist", [round(x, 3) for x in r["dist_m"]], "arc", round(r["arc_deg"]), "step", round(r["step_deg_median"], 2))


if __name__ == "__main__":
    main()
