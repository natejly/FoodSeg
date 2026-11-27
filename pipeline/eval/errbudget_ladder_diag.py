"""Per-item diagnostics + overlay for the worst items of the ladder (cluster).

    python -m eval.errbudget_ladder_diag OUT BENCH KEY[,KEY...]       # BENCH mf3d|nv3d_c|nv3d_d ;  writes OUT/diag/<bench>/<key>.{png,json}

Panels (Z-up table frame, mm): A side view x-z: GT mesh (grey) vs the fused default cloud (red), table z = 0 (black) vs the fitted support plane (blue);
B slice y = 0 (x-z): GT cross-section (grey) vs the voxels the pipeline's carve (default depth, margin, votes) keeps (blue), fused points within 2 mm of the slice (red);
C top view footprint: GT (grey) vs cloud above the plane (red).  JSON: plane offset, GT thin-part fraction (volume removed by a 2 mm morphological opening),
undercut (GT plane-closing map / GT - 1), hull excess, point counts.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from eval.errbudget_ladder import D, gt_of, load_mesh_npz, M3
from foodscan.fuse import fuse
from foodscan.loader import Scan
from foodscan.volume import carve_survivors, depth_views, fit_support_plane_info, points_above_plane


def slice_grid(lo, hi, vox, axis_pair):
    a = np.arange(lo[axis_pair[0]], hi[axis_pair[0]], vox)
    b = np.arange(lo[axis_pair[1]], hi[axis_pair[1]], vox)
    return a, b


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import open3d as o3d
    from scipy import ndimage
    out, bench, keys = Path(sys.argv[1]), sys.argv[2], sys.argv[3].split(",")
    fam = "mf3d" if bench == "mf3d" else "nv3d"
    (out / "diag" / bench).mkdir(parents=True, exist_ok=True)
    for key in keys:
        mesh = load_mesh_npz(out, fam, key)
        v = np.asarray(mesh.vertices)
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        scan = Scan(D[bench] / "orbit" / key, poses="arkit")
        mf, pcd = fuse(scan, voxel=0.0015, stride=2)
        pts = np.asarray(pcd.points)
        plane, info = fit_support_plane_info(pts, up_hint=np.array([0, 1.0, 0]))
        run = json.loads((out / "runs" / bench / "default" / f"{key}.json").read_text())
        margin = (run.get("carve") or {}).get("margin_mm", 2.0) / 1000
        views = depth_views(scan)
        above = points_above_plane(pts, plane, min_height=0.003)
        ctr = np.r_[v[:, :2].mean(0), 0]
        near = above[np.linalg.norm((above @ M3 - ctr)[:, :2], axis=1) < 0.15] @ M3     # ARKit -> Z-up
        allz = pts @ M3
        lo, hi = v.min(0) - 0.01, v.max(0) + 0.01
        lo[2] = 0
        # GT thin-part fraction: 1.5 mm occupancy, opening with a 2 mm radius ball
        vox = 0.0015
        ax = [np.arange(lo[k] + vox / 2, hi[k], vox) for k in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        occ = scene.compute_occupancy(o3d.core.Tensor(G.astype(np.float32))).numpy().reshape(len(ax[0]), len(ax[1]), len(ax[2])) > 0.5
        r = 2
        zz, yy, xx = np.ogrid[-r:r + 1, -r:r + 1, -r:r + 1]
        opened = ndimage.binary_opening(occ, structure=(zz ** 2 + yy ** 2 + xx ** 2) <= r * r)
        thin = 1 - opened.sum() / max(occ.sum(), 1)
        hull = json.loads((out / "hull" / fam / f"{key}.json").read_text())
        diag = {"key": key, "bench": bench, "plane_off_mm": float(plane.height(np.zeros((1, 3)))[0] * 1000), "plane_info": {k: (v_ if not isinstance(v_, np.generic) else float(v_)) for k, v_ in info.items()},
                "thin_frac_open2mm": float(thin), "undercut_topmap_over_gt": hull["gt_topmap_ml"] / hull["gt_ml"] - 1, "hull26_over_gt": hull["vh05_n26"] / hull["gt_ml"] - 1,
                "hull13_over_gt": hull["vh05_n13"] / hull["gt_ml"] - 1, "n_cloud_pts": int(len(near)), "extent_cm": hull["extent_cm"], "margin_mm": margin * 1000,
                "default_signed": 100 * (run["est_ml"] / run["gt_ml"] - 1), "gt_ml": run["gt_ml"]}
        # carve survivors on the y = 0 slice (x-z), 1 mm grid, default views/margin/votes
        gx, gz = np.arange(lo[0], hi[0], 0.001), np.arange(0.0005, hi[2], 0.001)
        S = np.stack([np.repeat(gx, len(gz)), np.zeros(len(gx) * len(gz)), np.tile(gz, len(gx))], 1)
        keep = carve_survivors(S @ M3.T, views, margin=margin, min_votes=max(2, int(np.ceil(0.05 * len(views))))).reshape(len(gx), len(gz))
        inside = scene.compute_occupancy(o3d.core.Tensor(S.astype(np.float32))).numpy().reshape(len(gx), len(gz)) > 0.5
        fig, ax_ = plt.subplots(1, 3, figsize=(7.2, 2.4), dpi=80)
        ax_[0].scatter(v[::5, 0] * 1e3, v[::5, 2] * 1e3, s=0.3, c="0.6")
        m = np.abs(near[:, 1] - ctr[1]) < 0.4
        ax_[0].scatter(near[m, 0][::3] * 1e3, near[m, 2][::3] * 1e3, s=0.3, c="r")
        ax_[0].axhline(0, c="k", lw=0.6)
        ax_[0].axhline(diag["plane_off_mm"], c="b", lw=0.6)
        ax_[0].set_title(f"{key[:28]}  {diag['default_signed']:+.0f}%", fontsize=6)
        ax_[1].imshow((inside.T * 1.0 + keep.T * 2.0)[::-1], extent=[lo[0] * 1e3, hi[0] * 1e3, 0, hi[2] * 1e3], cmap=matplotlib.colors.ListedColormap(["white", "tab:blue", "tab:red", "0.7"]), vmin=-0.5, vmax=3.5, aspect="equal", interpolation="nearest")
        sl = np.abs(allz[:, 1] - 0) < 0.002
        ax_[1].scatter(allz[sl, 0] * 1e3, allz[sl, 2] * 1e3, s=0.5, c="k")
        ax_[1].set_xlim(lo[0] * 1e3, hi[0] * 1e3)
        ax_[1].set_ylim(0, hi[2] * 1e3)
        ax_[1].set_title("slice y=0: grey both, blue GT only, red carve only", fontsize=6)
        ax_[2].scatter(v[::5, 0] * 1e3, v[::5, 1] * 1e3, s=0.3, c="0.6")
        ax_[2].scatter(near[::3, 0] * 1e3, near[::3, 1] * 1e3, s=0.3, c="r")
        ax_[2].set_aspect("equal")
        ax_[2].set_title(f"plane {diag['plane_off_mm']:+.2f} mm thin {thin:.2f}", fontsize=6)
        for a_ in ax_:
            a_.tick_params(labelsize=5)
        ax_[0].set_aspect("equal")
        fig.tight_layout()
        fig.savefig(out / "diag" / bench / f"{key}.png")
        plt.close(fig)
        (out / "diag" / bench / f"{key}.json").write_text(json.dumps(diag))
        print(key, {k: round(x, 3) for k, x in diag.items() if isinstance(x, float)}, flush=True)


if __name__ == "__main__":
    main()
