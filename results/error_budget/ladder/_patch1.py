import pathlib
p = pathlib.Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/pipeline/eval/errbudget_ladder.py")
s = p.read_text()
a = s.index("# ---------------------------------------------------------------------------------------------------- hulls")
b = s.index("def main():")
new = '''# ---------------------------------------------------------------------------------------------------- hulls
# Ideal visual hull by EXACT ray tests against the GT mesh (no depth-image quantisation: carve_survivors on a 256x192 depth image under-counts
# 3-6 % even with margin 0 because every view erodes +-slope*pixel at the surface and carving is a union; vh_selftest.py shows it on a sphere/box).
def vh_exact(scene, cams, K, w, h, lo, hi, vox, sil=False, eps=1e-5, chunk=2_000_000) -> float:
    """Volume (mL) of the vox-grid voxels (Z-up box lo..hi, z > 0 = above the table) that no camera sees past.

    cams = [(R rows = camera axes in the Z-up world, eye)]; K render intrinsics (continuous pixel coords). A voxel is carved by a view when it projects
    inside the image and lies strictly in front of the first mesh hit (or the mesh is missed: the table is behind it) along ITS OWN ray; sil=True
    keeps the silhouette-only hull instead (carved iff the ray misses the mesh)."""
    import open3d as o3d
    ax = [np.arange(lo[k] + vox / 2, hi[k], vox) for k in range(3)]
    n = max(int(np.ceil(len(ax[0]) * len(ax[1]) * len(ax[2]) / chunk)), 1)
    tot = 0
    for xs in np.array_split(ax[0], n):
        X = np.stack(np.meshgrid(xs, ax[1], ax[2], indexing="ij"), -1).reshape(-1, 3)
        for R, eye in cams:
            if len(X) == 0:
                break
            c = (X - eye) @ R.T
            z = np.where(c[:, 2] > 1e-6, c[:, 2], 1.0)
            u, v = K[0, 0] * c[:, 0] / z + K[0, 2], K[1, 1] * c[:, 1] / z + K[1, 2]
            ins = (c[:, 2] > 1e-6) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
            if not ins.any():
                continue
            d = X[ins] - eye
            dist = np.linalg.norm(d, axis=1)
            r = np.concatenate([np.broadcast_to(eye, d.shape), d / dist[:, None]], 1).astype(np.float32)
            t = scene.cast_rays(o3d.core.Tensor(r))["t_hit"].numpy()
            carved = ~np.isfinite(t) if sil else dist < t - eps
            keep = np.ones(len(X), bool)
            keep[np.nonzero(ins)[0][carved]] = False
            X = X[keep]
        tot += len(X)
    return tot * vox ** 3 * 1e6


def extra_cams(centre, dist, n, kind):
    from eval.mf3d_to_scan import camera
    out = []
    for k in range(n):
        if kind == "orbit":      # the benchmark's elevation law, n evenly spaced azimuths
            az, el = 2 * np.pi * k / n, np.radians(40 + 10 * np.sin(4 * np.pi * k / n + 1.0))
        else:                    # fibonacci hemisphere, elevation 12..90 deg
            u = (k + 0.5) / n
            el, az = np.arcsin(np.sin(np.radians(12)) + u * (1 - np.sin(np.radians(12)))), k * np.pi * (3 - np.sqrt(5))
        eye = centre + dist * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        out.append((camera(eye, centre, None), eye))
    return out


def scan_cams(sc):
    """(R, eye) in the Z-up table frame of every frame of a Scan, and the render intrinsics (K_depth + 0.5 px)."""
    from eval.mf3d_to_scan import M
    Mi = np.linalg.inv(M)
    f0 = sc.frames[0]
    K = f0.K_depth.copy()
    K[0, 2] += 0.5
    K[1, 2] += 0.5
    return [((Mi @ f.T_cw)[:3, :3].T, (Mi @ f.T_cw)[:3, 3]) for f in sc.frames], K, f0.depth_size


def cmd_hull(a):
    import open3d as o3d
    from eval.mf3d_e2e_diag import gt_topmap
    from foodscan.loader import Scan
    fam = "mf3d" if a.fam == "mf3d" else "nv3d"
    bench = "mf3d" if fam == "mf3d" else "nv3d_c"
    for i, key in enumerate(keys_of(bench)):
        if i % a.nshards != a.shard:
            continue
        dst = a.out / "hull" / fam / f"{key}.json"
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        mesh = load_mesh_npz(a.out, fam, key)
        v = np.asarray(mesh.vertices)
        gt = gt_of(bench, key)
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        cams, K, (w, h) = scan_cams(Scan(a.out / "nf" / fam / "true" / "orbit" / key, poses="arkit"))
        lo = np.r_[v[:, :2].min(0) - 0.01, 0.0]
        hi = np.r_[v[:, :2].max(0) + 0.01, v[:, 2].max() + 0.01]
        xy = v[:, :2] - v[:, :2].mean(0)
        ax = np.linalg.svd(xy, full_matrices=False)[2]
        obb = np.ptp(xy @ ax[0]) * np.ptp(xy @ ax[1]) * np.ptp(v[:, 2]) * 1e6
        rec = {"key": key, "bench_fam": fam, "gt_ml": gt["gt_ml"], "extent_cm": (100 * np.ptp(v, 0)).round(2).tolist(), "gt_fill": float(gt["gt_ml"] / obb),
               "gt_topmap_ml": gt_topmap(mesh), "n_frames": len(cams)}
        vh = lambda cs, vox=0.0005, **kw: vh_exact(scene, cs, K, w, h, lo, hi, vox, **kw)   # noqa: E731
        rec["vh05_n13"] = vh(cams[::2])                  # the 13 frames run_meal.depth_views (stride 2) keeps
        rec["vh05_n26"] = vh(cams)                       # VH_ideal
        for nm, cs in (("n12", cams[:24:2]), ("n24", cams[:24]), ("n26", cams)):
            rec[f"vh1_{nm}"] = vh(cs, 0.001)
        rec["vh1_sil26"] = vh(cams, 0.001, sil=True)     # silhouette-only hull (no depth carving)
        dist = float(gt["scan"]["dist_m"])
        centre = np.array([0, 0, v[:, 2].max() / 2])
        for kind in ("orbit", "sphere"):
            rec[f"vh1_{kind}100"] = vh(extra_cams(centre, dist, 100, kind), 0.001)
        rec["seconds"] = round(time.time() - t0, 1)
        dst.write_text(json.dumps(rec))
        print(key, {k: round(x, 1) for k, x in rec.items() if isinstance(x, float)}, flush=True)


'''
p.write_text(s[:a] + new + s[b:])
