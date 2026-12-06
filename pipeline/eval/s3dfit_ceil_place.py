"""s3dfit_ceil_place: how far the midterm placement of a SAM 3D mesh is from its oracle placement (docs/S3D_FIT.md 0.12.1, the planner's request): what a fit has to correct.

    python -m eval.s3dfit_ceil_place --ceil DIR --s3deasy-rows results/s3deasy/item_rows.csv --out results/s3dfit/ceil [--B 10000]

For every aligned mesh of the alignment JSONs (`views[frame]`): the oracle placement (A_o, b_o: local -> true frame; the 7-parameter one) against the midterm placement E0 (SAM 3D's pose, extent scaled; A_m, b_m, of each sensor's
own (B) run carried into the true frame) and E0i (E0 + `s3d_icp.icp`, S_hid's), in
    scale ratio = s_o / s_m (s = |det A|^(1/3));  scale ratio to the pose scale = s_o / s_pose = (s_o / s_m) x `ext_scale_rel`;  k = the vertical / horizontal scale ratio of the 8-parameter read-out;
    tilt = the angle between n and R_rel n, R_rel = R_o R_m^T, n = the item-plane normal of the run in the true frame ("up" of the mesh = the local axis that E0 stands along n);
    yaw = |angle| of the rotation about n left when the minimal rotation taking n to R_rel n is removed (R_rel = R_t R_y);
    shift = the placed centroid of the oracle minus that of the midterm placement: vertical (along n, mm, positive when the oracle is higher) and in-plane (mm).
Yaw is undefined for a body of revolution and reported as it comes.  The summary: medians and 90th percentiles over meshes by (placement, mask source, sensor), over items (an item's median over its views first), and per category,
with category-clustered intervals of the item medians (eval.voldial_stats, B = 10 000, seed 20261206).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation

QUANTS = ("scale_ratio", "scale_ratio_pose", "tilt_deg", "yaw_deg", "shift_inplane_mm", "shift_vertical_mm")


def scale_of(A: np.ndarray) -> float:
    return abs(float(np.linalg.det(np.asarray(A, float)))) ** (1.0 / 3.0)


def decompose(A_m, b_m, A_o, b_o, up, c_local) -> dict:
    """The difference of two similarity placements local -> true frame (see the module docstring)."""
    A_m, A_o, b_m, b_o = (np.asarray(x, float) for x in (A_m, A_o, b_m, b_o))
    n = np.asarray(up, float) / np.linalg.norm(up)
    s_m, s_o = scale_of(A_m), scale_of(A_o)
    Rrel = (A_o / s_o) @ (A_m / s_m).T
    m = Rrel @ n
    ax = np.cross(n, m)
    tilt = float(np.degrees(np.arctan2(np.linalg.norm(ax), n @ m)))                          # atan2, not arccos: exact at small angles
    if np.linalg.norm(ax) < 1e-12:
        Rt = np.eye(3) if n @ m > 0 else Rotation.from_rotvec(np.pi * _perp(n)).as_matrix()
    else:
        Rt = Rotation.from_rotvec(ax / np.linalg.norm(ax) * np.radians(tilt)).as_matrix()
    yaw = float(np.degrees(Rotation.from_matrix(Rt.T @ Rrel).as_rotvec() @ n))
    c = np.asarray(c_local, float)
    d = (A_o @ c + b_o) - (A_m @ c + b_m)
    vert = float(d @ n)
    return {"scale_ratio": s_o / s_m, "tilt_deg": tilt, "yaw_signed_deg": yaw, "yaw_deg": abs(yaw), "shift_inplane_mm": float(np.linalg.norm(d - vert * n) * 1e3), "shift_vertical_mm": vert * 1e3}


def _perp(n: np.ndarray) -> np.ndarray:
    u = np.cross(n, [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0])
    return u / np.linalg.norm(u)


def placement_rows(ceil: Path, meta: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per (mesh, sensor, midterm placement e0 / e0i) of every alignment JSON that saved the placements."""
    rows = []
    cat = {} if meta is None else meta.drop_duplicates("scene").set_index("scene")["category"].to_dict()
    for p in sorted((Path(ceil) / "align").glob("*/*.json")):
        al = json.loads(p.read_text())
        for fid, v in sorted(al["views"].items()):
            if "iou" not in v or "placements" not in v:
                continue
            for sensor, pls in v["placements"].items():
                if "error" in pls:
                    continue
                for name in ("e0", "e0i"):
                    if name == "e0i" and not pls.get("icp_ok", True):
                        continue
                    q = decompose(pls[name]["A"], pls[name]["b"], v["A"], v["b"], pls["up"], v["c_local"])
                    r = {"scene": al["scene"], "masks": al["masks"], "frame": fid, "sensor": sensor, "placement": name, "category": cat.get(al["scene"]), "iou": v["iou"], **q,
                         "scale_ratio_pose": q["scale_ratio"] * pls["ext_scale_rel"] if name == "e0" else np.nan, "k8": v["8"]["k"] if "8" in v else np.nan}
                    rows.append(r)
    return pd.DataFrame(rows)


def p90(x) -> float:
    return float(np.percentile(np.asarray(x, float), 90))


def summary(rows: pd.DataFrame, B: int = 10_000) -> pd.DataFrame:
    """Medians and 90th percentiles over meshes and over items by (placement, masks, sensor), and per category over items, with category-clustered intervals of the item medians."""
    from eval import voldial_stats as S
    out = []
    qs = [q for q in (*QUANTS, "k8") if q in rows.columns]
    for (pl, masks, sensor), g in rows.groupby(["placement", "masks", "sensor"]):
        it = g.groupby(["scene"])[qs].median().reset_index().merge(g[["scene", "category"]].drop_duplicates("scene"), on="scene")
        boot = S.Boot(sorted(set(it["category"].astype(str))), B=B)
        ci = boot.index(it["category"].astype(str).to_numpy())
        for q in qs:
            m, it_q = g[q].dropna(), it[q].dropna()
            if len(m) == 0:
                continue
            lo, hi = S.interval(boot.median(it[q].to_numpy(float), ci))
            out.append({"level": "mesh", "placement": pl, "masks": masks, "sensor": sensor, "category": "", "quantity": q, "n": len(m), "median": float(m.median()), "p90": p90(m), "lo": np.nan, "hi": np.nan})
            out.append({"level": "item", "placement": pl, "masks": masks, "sensor": sensor, "category": "", "quantity": q, "n": len(it_q), "median": float(it_q.median()), "p90": p90(it_q), "lo": lo, "hi": hi})
            for cat, gc in it.groupby("category"):
                vals = gc[q].dropna()
                if len(vals):
                    out.append({"level": "category", "placement": pl, "masks": masks, "sensor": sensor, "category": cat, "quantity": q, "n": len(vals), "median": float(vals.median()), "p90": p90(vals), "lo": np.nan, "hi": np.nan})
    return pd.DataFrame(out).rename(columns={"lo": "median_lo", "hi": "median_hi"})          # <base>_lo / <base>_hi: the naming the number check recognises


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ceil", type=Path, required=True)
    ap.add_argument("--s3deasy-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    meta = pd.read_csv(a.s3deasy_rows, usecols=["scene", "category"], low_memory=False)
    rows = placement_rows(a.ceil, meta)
    a.out.mkdir(parents=True, exist_ok=True)
    rows.to_csv(a.out / "placement_rows.csv", index=False)
    summary(rows, a.B).to_csv(a.out / "placement_summary.csv", index=False)
    print(f"{len(rows)} placement rows -> {a.out}")
    return 0 if len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
