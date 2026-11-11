"""Cross-section figures of the fusion for chosen MF3D / NV-3D items: carve hull (exposed vs unobservable), observed surface, GT, registered SAM 3D, fused.

    cd pipeline; python -m eval.s3dfuse_fig --keys A,B --scans E2E/orbit --sam-root DATA/sam3d_mf3d --gtmesh GT --out OUT --tol 1 [--rule-view best]
One PNG per key: two vertical slices through the item centre (plan axes a and b), height up. Registered mesh = the lowest-cost view.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", required=True)
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--sam-root", type=Path, required=True)
    ap.add_argument("--gtmesh", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--deep", type=float, default=None)
    ap.add_argument("--views", type=int, default=4, help="views registered (evenly picked) to find the lowest-cost one")
    a = ap.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import trimesh
    from sam3d_fuse import fuse as F
    from sam3d_fuse.hook import run_with_capture
    from sam3d_fuse.place import Frame, place_view
    from sam3d_fuse.register import register
    from sam3d_fuse.sdf import MeshSDF
    a.out.mkdir(parents=True, exist_ok=True)
    for key in a.keys.split(","):
        scan = a.scans / key
        gj = json.loads((scan / "gt.json").read_text())
        nm = gj["category"].lower().replace("(bowl)", "").replace("_", " ").strip()
        caps, res = run_with_capture(scan, masks_dir=scan / "gt/masks", names=[nm])
        cap = caps[-1]
        sg = res["support"]["carve"]["sigma_mm"] / 1000
        ctx = F.make_ctx(cap, sg)
        free = F.SurvivorDist(ctx)
        n, d = ctx.plane.normal, ctx.plane.d
        P = cap["item_pts"]
        P = P[(P @ n + d) > 0.003]
        obs = P[np.random.default_rng(0).choice(len(P), min(4000, len(P)), replace=False)]
        z = np.load(a.gtmesh / f"{key}.npz")
        gm = trimesh.Trimesh(z["verts"].astype(float), z["faces"], process=False)
        mv = gj.get("mesh_vol")
        gsdf = MeshSDF(gm, exact=True, vol_ref=float(mv) * 1e-6 if mv is not None and np.isfinite(mv) else None)
        vfs = sorted((a.sam_root / "views").glob(f"{key}__i1__f*.npz"))
        vfs = [vfs[i] for i in np.unique(np.linspace(0, len(vfs) - 1, min(a.views, len(vfs))).round().astype(int))]
        best = None
        for v in vfs:
            f = Frame(v.stem.split("__f")[-1], v, a.sam_root / "sam3d_out")
            pl = place_view(f, P, n, d)
            sd = MeshSDF(pl.mesh_w)
            reg = min((register(sd, pl.Q, obs, n, d, free, log_s_start=float(np.log(s0))) for s0 in (1.0, pl.s_ext)), key=lambda r: r.cost)
            if best is None or reg.cost < best[0].cost:
                best = (reg, sd, pl)
        reg, sd, pl = best
        idx = np.argwhere(np.ones(ctx.S.shape, bool))
        X = ctx.centres(idx)
        shp = ctx.S.shape
        g = (gsdf(X) <= 0).reshape(shp)
        m = (reg.sdf(sd, X) <= a.tol / 1e3).reshape(shp)
        inU = (reg.sdf(sd, ctx.posU) <= a.tol / 1e3)
        Sf = F.fused_set(ctx, inU, a.deep)
        cat = np.zeros(shp, np.uint8)
        cat[ctx.S & ~ctx.U] = 1
        cat[ctx.U] = 2
        cen = np.argwhere(ctx.S).mean(0).round().astype(int)
        fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))
        ij = ctx.to_index(obs)
        for ax, (axis, name) in zip(axs, ((1, "slice through item centre, plan axis a"), (0, "slice, plan axis b"))):
            sl = [slice(None)] * 3
            sl[axis] = cen[axis]
            sl = tuple(sl)
            img = cat[sl].T
            ax.imshow(img, origin="lower", cmap=matplotlib.colors.ListedColormap(["white", "#dcdcdc", "#f3c969"]), vmin=0, vmax=2, aspect="equal", interpolation="nearest")
            for arr, col, lab in ((g, "#1b9e77", "GT mesh"), (m, "#d62728", "SAM 3D registered"), (Sf, "#1f4e9c", "fused")):
                ax.contour(arr[sl].T.astype(float), levels=[0.5], colors=col, linewidths=1.6)
                ax.plot([], [], color=col, label=lab)
            near = np.abs(ij[:, axis] - cen[axis]) < 1.5
            other = 1 - axis
            ax.plot(ij[near, other], ij[near, 2], "k.", ms=2, label="observed surface")
            ax.set_title(name, fontsize=9)
            ax.set_xticks([])
            ax.set_yticks([])
        axs[0].legend(fontsize=7, loc="upper right")
        truth = float(mv) if mv is not None and np.isfinite(mv) else gj["vol_gt"]
        vs = F.shell_volume_ml(ctx, Sf)
        fig.suptitle(f"{key}: GT {truth:.0f} mL, default {res['totals']['volume_ml']:.0f}, shell-only {F.shell_volume_ml(ctx, ctx.S):.0f}, fused {vs:.0f} (grey = exposed hull, amber = unobservable)", fontsize=9)
        fig.tight_layout()
        fig.savefig(a.out / f"{key}.png", dpi=110)
        plt.close(fig)
        print("fig", key, flush=True)


if __name__ == "__main__":
    main()
