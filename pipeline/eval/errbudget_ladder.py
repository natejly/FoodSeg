"""Oracle-substitution ladder for the single-item rendered volume benchmarks (error-budget diagnosis; changes NO pipeline code).

    python -m eval.errbudget_ladder meshes  {mf3d|nv3d} OUT [--tar T --xlsx X --keys K | --assets A]   # GT meshes (table frame) -> OUT/meshes
    python -m eval.errbudget_ladder nf      {mf3d|nv3d} OUT --shard K --nshards N                      # noise-free-depth scan dirs -> OUT/nf
    python -m eval.errbudget_ladder runs    {mf3d|nv3d_c|nv3d_d} OUT --shard K --nshards N [--settings a,b]   # run_meal._run per setting
    python -m eval.errbudget_ladder hull    {mf3d|nv3d} OUT --shard K --nshards N                      # ideal visual hulls + view sweep + GT top-map

Benchmarks (all on the cluster; PROJ = ~/project_cpsc4900/cpsc4900_njl36):
    mf3d    data/metafood3d/e2e_scans (sigma 2.0 mm, true poses), 125 keys of pipeline_posecorr/out/keys.txt, GT = gt.json mesh_vol
    nv3d_c  data/nv3d_e2e/scans   (sigma 2.0 mm, true poses), 99 closed meshes (gt.json truth_src != ref), GT = vol_gt
    nv3d_d  data/nv3d_e2e/scans_dd (sigma 2.8 mm, DRIFTED poses); scans_d = same renders with the TRUE poses (the GT-pose pair)

`runs` calls foodscan.run_meal._run (so the default setting IS the recorded benchmark path) and swaps oracles by rebinding names inside
the run_meal module namespace (fit_support_plane_info -> GT plane) or by pointing it at another scan dir (true poses / noise-free depth).
Settings: see SETTINGS.  Plane oracle: the table is z = 0 of the mesh frame = y = 0 of the ARKit world frame (mf3d_to_scan.M).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

PROJ = Path(os.environ.get("PROJ", Path.home() / "project_cpsc4900/cpsc4900_njl36"))
D = {"mf3d": PROJ / "data/metafood3d/e2e_scans", "nv3d_c": PROJ / "data/nv3d_e2e/scans", "nv3d_d": PROJ / "data/nv3d_e2e/scans_dd"}
D_TRUE = {"mf3d": D["mf3d"], "nv3d_c": D["nv3d_c"], "nv3d_d": PROJ / "data/nv3d_e2e/scans_d"}
KEYS_MF3D = PROJ / "pipeline_posecorr/out/keys.txt"
M3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # mf3d_to_scan.M[:3,:3]: Z-up table world -> ARKit world

# setting -> dict(root: base|true|nf_base|nf_true, plane: GT plane, volume, shell, margin_mm)
#   root base = the benchmark's own scans; true = true-pose twin (drifted set only); nf_* = noise-free depth re-render
#   (nf_base keeps the benchmark's poses, nf_true uses the true ones)
SETTINGS = {
    "default": dict(root="base"),
    "a": dict(root="base", plane=True),
    "b": dict(root="true"),
    "ab": dict(root="true", plane=True),
    "c07": dict(root="nf_base", volume="carve", shell=0.7),
    "c0": dict(root="nf_base", volume="carve", shell=0.0),
    "ac07": dict(root="nf_base", plane=True, volume="carve", shell=0.7),
    "ac0": dict(root="nf_base", plane=True, volume="carve", shell=0.0),
    "ac_m025": dict(root="nf_base", plane=True, volume="carve", shell=0.0, margin_mm=0.25),
    "abc07": dict(root="nf_true", plane=True, volume="carve", shell=0.7),
    "abc0": dict(root="nf_true", plane=True, volume="carve", shell=0.0),
    "abc_m025": dict(root="nf_true", plane=True, volume="carve", shell=0.0, margin_mm=0.25),
}
BENCH_SETTINGS = {"mf3d": ["default", "a", "c07", "c0", "ac07", "ac0", "ac_m025"],
                  "nv3d_c": ["default", "a", "c07", "c0", "ac07", "ac0", "ac_m025"],
                  "nv3d_d": ["default", "a", "b", "ab", "c07", "c0", "abc07", "abc0", "abc_m025"]}


def keys_of(bench: str) -> list[str]:
    if bench == "mf3d":
        return sorted(KEYS_MF3D.read_text().strip().split(","))
    out = []
    for p in sorted((D["nv3d_c"] / "orbit").glob("*/gt.json")):
        if json.loads(p.read_text())["truth_src"] != "ref":
            out.append(p.parent.name)
    return out


def gt_of(bench: str, key: str) -> dict:
    g = json.loads((D[bench if bench in D else "nv3d_c"] / "orbit" / key / "gt.json").read_text())
    g["gt_ml"] = g["mesh_vol"] if bench == "mf3d" else g["vol_gt"]
    return g


def load_mesh_npz(out: Path, fam: str, key: str):
    import open3d as o3d
    z = np.load(out / "meshes" / fam / f"{key}.npz")
    return o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(z["v"]), o3d.utility.Vector3iVector(z["f"]))


# ---------------------------------------------------------------------------------------------------- meshes
def cmd_meshes(a):
    from eval.mf3d_to_scan import load_mesh, load_sheet, stream_objects
    dst = a.out / "meshes" / a.fam
    dst.mkdir(parents=True, exist_ok=True)
    if a.fam == "mf3d":
        keys = set(KEYS_MF3D.read_text().strip().split(","))
        for idx, cat, inst, files in stream_objects(a.tar, load_sheet(a.xlsx)):
            key = f"{cat}__{inst}"
            if key not in keys or (dst / f"{key}.npz").exists():
                continue
            tmp = tempfile.mkdtemp()
            try:
                for fn, b in files.items():
                    (Path(tmp) / fn).write_bytes(b)
                m = load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
                np.savez_compressed(dst / f"{key}.npz", v=np.asarray(m.vertices), f=np.asarray(m.triangles))
                print(key, flush=True)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    else:
        for l in a.assets.read_text().splitlines():
            r = json.loads(l) if l.strip() else None
            if not r or r["source"] != "nv3d":
                continue
            key = Path(r["path"]).parent.name
            if (dst / f"{key}.npz").exists():
                continue
            m = load_mesh(r["path"], to_m=r["to_m"], yup=True)
            np.savez_compressed(dst / f"{key}.npz", v=np.asarray(m.vertices), f=np.asarray(m.triangles))
            print(key, flush=True)


# ---------------------------------------------------------------------------------------------------- noise-free scans
def _link_scan(src: Path, dst: Path, frames_from: Path | None = None, depth_from: Path | None = None):
    dst.mkdir(parents=True, exist_ok=True)
    for n in ("rgb", "conf", "gt", "gt.json", "meta.json"):
        if (src / n).exists() and not (dst / n).exists():
            os.symlink((src / n).resolve(), dst / n)
    for n, s in (("frames.jsonl", frames_from or src), ("depth", depth_from)):
        if s is not None and not (dst / n).exists() and (s / n).exists():
            os.symlink((s / n).resolve(), dst / n)


def cmd_nf(a):
    """Re-render depth with sigma 0 at the scan's TRUE poses (same camera, mesh, ray-caster and conf as mf3d_to_scan.Renderer.depth with
    --depth-noise 0; the trajectory and the 26 frames are read from the existing scan, so poses/masks/rgb are identical)."""
    from eval.mf3d_to_scan import M, Renderer
    from foodscan.loader import Scan
    fam = "mf3d" if a.fam == "mf3d" else "nv3d"
    true_src = D["mf3d"] if fam == "mf3d" else D["nv3d_c"]
    for i, key in enumerate(keys_of("mf3d" if fam == "mf3d" else "nv3d_c")):
        if i % a.nshards != a.shard:
            continue
        dtrue = a.out / "nf" / fam / "true" / "orbit" / key
        if (dtrue / "done").exists():
            continue
        src = true_src / "orbit" / key
        mesh = load_mesh_npz(a.out, fam, key)
        sc = Scan(src, poses="arkit")
        R_ = Renderer(mesh, 960, np.random.default_rng(0))
        _link_scan(src, dtrue)
        (dtrue / "depth").mkdir(exist_ok=True)
        ds, okm = [], []
        for f in sc.frames:
            Tz = np.linalg.inv(M) @ f.T_cw          # OpenCV c2w in the Z-up table frame
            depth, ok = R_.depth(Tz[:3, :3].T, Tz[:3, 3], 0.0)
            depth.astype("<f4").tofile(dtrue / "depth" / f"{f.index:06d}.f32")
            old = f.depth()
            conf = f.confidence()
            m = (depth > 0) & (old > 0)
            ds.append(float(1.4826 * np.median(np.abs((old - depth)[m]))) * 1000)
            okm.append(bool(((conf == 2) == ok).all()))
        info = {"noise_mad_mm_median": float(np.median(ds)), "conf_matches_ok": all(okm), "n_frames": len(sc.frames)}
        if fam == "nv3d":     # the drifted scan: same noise-free depth, drifted frames.jsonl; also check scans_d has the same true poses
            dd = D["nv3d_d"] / "orbit" / key
            _link_scan(dd, a.out / "nf" / fam / "drift" / "orbit" / key, depth_from=dtrue)
            Td = np.array([json.loads(l)["transform"] for l in (D_TRUE["nv3d_d"] / "orbit" / key / "frames.jsonl").read_text().splitlines() if l.strip()])
            Tc = np.array([json.loads(l)["transform"] for l in (src / "frames.jsonl").read_text().splitlines() if l.strip()])
            info["pose_diff_scans_vs_scans_d_max"] = float(np.abs(Td - Tc).max())
        (dtrue / "done").write_text(json.dumps(info))
        print(key, info, flush=True)


# ---------------------------------------------------------------------------------------------------- runs
def one_run(bench: str, key: str, name: str, out: Path) -> dict:
    from foodscan import run_meal as RM
    from foodscan.volume import Plane
    from eval.mf3d_e2e_run import make_view, oracle_name
    st = SETTINGS[name]
    fam = "mf3d" if bench == "mf3d" else "nv3d"
    sub = {"base": D[bench], "true": D_TRUE[bench]}
    root = st["root"]
    if root in sub:
        src = sub[root] / "orbit" / key
    elif root == "nf_base":
        src = out / "nf" / fam / ("drift" if bench == "nv3d_d" else "true") / "orbit" / key
    else:
        src = out / "nf" / fam / "true" / "orbit" / key
    gt = gt_of(bench, key)
    view = make_view(src, out / "views" / f"{bench}_{name}" / key)
    rec: dict = {}
    orig = RM.fit_support_plane_info

    def fsp(pts, **kw):
        p, info = orig(pts, **kw)
        rec["fit_normal"], rec["fit_d"] = p.normal.tolist(), float(p.d)
        tab = np.array([[0.03, 0, 0.03], [-0.03, 0, -0.03], [0.03, 0, -0.03], [-0.03, 0, 0.03]])   # table points next to the object (ARKit frame)
        rec["plane_off_mm"] = float(1000 * p.height(tab).mean())
        if st.get("plane"):
            return Plane(np.array([0.0, 1.0, 0.0]), 0.0), {**info, "oracle_plane": True}
        return p, info

    RM.fit_support_plane_info = fsp
    kw = {}
    if st.get("shell") is not None:
        kw["carve_shell_mm"] = st["shell"]
    if st.get("margin_mm") is not None:
        kw["carve_margin_mm"] = st["margin_mm"]
    t = time.time()
    try:
        r = RM.run(view, masks_dir=view / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume=st.get("volume", "auto"), carve_legacy=True, **kw)
    finally:
        RM.fit_support_plane_info = orig
        shutil.rmtree(view, ignore_errors=True)
    items = [{k: it.get(k) for k in ("id", "name", "kind", "volume_ml", "volume_carved_ml", "volume_envelope_ml", "n_points", "footprint_cm2", "height_mm")}
             for it in r["items"]]
    est = sum((i["volume_ml"] or 0.0) for i in items if (i["volume_envelope_ml"] or 0) > 0)
    return {"bench": bench, "key": key, "setting": name, "est_ml": est, "gt_ml": gt["gt_ml"], "items": items, "carve": r["support"].get("carve"),
            "n_dropped": len(r["dropped_items"]), "status": r["status"], "seconds": round(time.time() - t, 1), **rec}


def cmd_runs(a):
    names = a.settings.split(",") if a.settings else BENCH_SETTINGS[a.bench]
    keys = keys_of(a.bench)
    for i, key in enumerate(keys):
        if i % a.nshards != a.shard:
            continue
        for name in names:
            dst = a.out / "runs" / a.bench / name / f"{key}.json"
            if dst.exists():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = one_run(a.bench, key, name, a.out)
            except Exception as e:      # noqa: BLE001
                res = {"bench": a.bench, "key": key, "setting": name, "error": repr(e), "trace": traceback.format_exc()[-1200:]}
            dst.write_text(json.dumps(res, default=float))
            print(a.bench, key, name, "ERR" if "error" in res else f"{res['est_ml']:.2f}/{res['gt_ml']:.2f}", flush=True)


# ---------------------------------------------------------------------------------------------------- hulls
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


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("meshes", "nf", "runs", "hull"):
        p = sp.add_parser(c)
        p.add_argument("fam" if c != "runs" else "bench")
        p.add_argument("out", type=Path)
        p.add_argument("--shard", type=int, default=0)
        p.add_argument("--nshards", type=int, default=1)
        p.add_argument("--tar", type=Path, default=PROJ / "data/metafood3d/3D_Mesh.tar.gz")
        p.add_argument("--xlsx", type=Path, default=PROJ / "data/metafood3d/complete_dataset_nutrition_v2.xlsx")
        p.add_argument("--assets", type=Path, default=PROJ / "data/synth/assets_nv.jsonl")
        p.add_argument("--settings", default="")
    a = ap.parse_args()
    {"meshes": cmd_meshes, "nf": cmd_nf, "runs": cmd_runs, "hull": cmd_hull}[a.cmd](a)


if __name__ == "__main__":
    main()
