"""SfM pose refinement and MVS depth with COLMAP for the synthetic plated scans (docs/VOLE_MVS.md, section 3).

    python -m eval.mvsgeo_sfm --list LIST --out OUT [--shard I --nshards N] [--mvs-from prior|gt|none] [--arms prior,free] [--mvs-size 960]

LIST lines `<set>\t<scan dir>` (scan dirs from eval.tdsim_views: <sensor>_n<N>_resc/<scene>, frames = a stride subset of the 96 renders; RGB 1920x1440, exported = drifting ARKit poses,
gt.json = truth).  Per scan, under OUT/<variant>/<scene>/ (variant = parent directory name):
  features (SIFT, known PINHOLE intrinsics, one camera), exhaustive matching                                   -> database.db, stats.json (features / pairs / inliers per image)
  arm prior: point_triangulator with the exported (ARKit) poses and the fixed intrinsics, then bundle_adjuster with the poses free and the intrinsics fixed, similarity-aligned back to
             the exported frame ("centres" = Umeyama of the camera centres; "rotations" = chordal mean of the per-frame prior rotations)       -> poses_prior_centres.npy, poses_prior_rotations.npy
  arm free : mapper from scratch (VolE's way) with fixed intrinsics, the largest model, same alignment                                         -> poses_free_centres.npy (NaN rows = not registered)
  MVS      : image_undistorter + patch_match_stereo (geometric consistency + the built-in filter) on the model chosen by --mvs-from (prior = BA model of the arm prior; gt = triangulation
             with the GT poses, no BA), depth maps resampled (nearest) to the RGB grid, metric scale from the alignment -> depth_mvs_<from>/NNNNNN.f32 (1920x1440, 0 = hole)
Poses are ARKit camera-to-world 4x4 in frames.jsonl order.  COLMAP runs through the container given by MVSGEO_COLMAP (e.g. "apptainer exec --nv /path/colmap.sif colmap").
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import time
import traceback
from pathlib import Path

import numpy as np

from eval import mvsgeo_geom as G

COLMAP = os.environ.get("MVSGEO_COLMAP", "colmap")
USE_GPU = 0 if os.environ.get("MVSGEO_CPU") == "1" else 1       # MVSGEO_CPU=1: SIFT extraction / matching on the CPU (debugging on a node without GPU; PatchMatch always needs CUDA)


def run(args: list[str], log: Path, env_extra: dict | None = None) -> float:
    t = time.time()
    with open(log, "w") as f:
        r = subprocess.run(shlex.split(COLMAP) + [str(a) for a in args], stdout=f, stderr=subprocess.STDOUT, env={**os.environ, **(env_extra or {})})
    if r.returncode != 0:
        raise RuntimeError(f"colmap {args[0]} rc={r.returncode}, see {log}")
    return time.time() - t


def db_stats(db: Path) -> dict:
    """Keypoints per image, verified pairs and inlier matches from the COLMAP database (two_view_geometries rows with >= 15 inliers)."""
    c = sqlite3.connect(str(db))
    kp = np.array([r[0] for r in c.execute("select rows from keypoints order by image_id")], float)
    tv = np.array([r[0] for r in c.execute("select rows from two_view_geometries")], float)
    names = [r[0] for r in c.execute("select name from images order by image_id")]
    ids = [r[0] for r in c.execute("select image_id from images order by image_id")]
    c.close()
    id_of = dict(zip(names, ids))
    n = len(names)
    ver = tv[tv >= 15]
    return {"n_images": n, "kp_mean": float(kp.mean()) if len(kp) else 0.0, "kp_min": float(kp.min()) if len(kp) else 0.0, "pairs_possible": n * (n - 1) // 2, "pairs_verified": int(len(ver)),
            "inliers_median": float(np.median(ver)) if len(ver) else 0.0, "names_sorted_ok": names == sorted(names) and ids == list(range(1, n + 1)), "id_of": id_of}


def read_model_txt(d: Path) -> tuple[dict[str, np.ndarray], dict, np.ndarray]:
    imgs = G.read_images_txt(d / "images.txt")
    xyz, track, err = [], [], []
    p = d / "points3D.txt"
    if p.exists():
        for ln in p.read_text().splitlines():
            if ln.startswith("#") or not ln.strip():
                continue
            f = ln.split()
            xyz.append([float(f[1]), float(f[2]), float(f[3])])
            err.append(float(f[7]))
            track.append((len(f) - 8) // 2)
    return imgs, {"n_registered": len(imgs), "n_points3d": len(xyz), "mean_track": float(np.mean(track)) if track else 0.0, "mean_reproj_px": float(np.mean(err)) if err else float("nan")}, np.array(xyz, float).reshape(-1, 3)


def convert_txt(model: Path, out: Path, log: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    run(["model_converter", "--input_path", model, "--output_path", out, "--output_type", "TXT"], log)


def largest_model(sparse: Path, tmp: Path) -> Path | None:
    best, bn = None, -1
    for m in sorted(sparse.iterdir()) if sparse.exists() else []:
        if not m.is_dir():
            continue
        out = tmp / f"txt_{m.name}"
        convert_txt(m, out, tmp / f"conv_{m.name}.log")
        n = len(G.read_images_txt(out / "images.txt"))
        if n > bn:
            best, bn = out, n
    return best


def scan_rows(sd: Path) -> list[dict]:
    return [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]


def gt_poses(sd: Path) -> np.ndarray:
    """True camera-to-world (ARKit axes, ARKit world frame of the scan) of the frames of this scan, via the generator's spec and gt_frame_map (valid for the stride subsets of eval.tdsim_views,
    unlike eval.sam3d_synth_drift.gt_poses which re-derives the truth from the exported poses and the per-frame noise stream of the FULL scan)."""
    from eval.tdsim_run import gt_cameras
    return np.asarray(gt_cameras(sd)[0], float)


def to_array(imgs: dict[str, np.ndarray], names: list[str]) -> np.ndarray:
    return np.array([imgs.get(n, np.full((4, 4), np.nan)) for n in names])


def stage_model(ws: Path, rows: list[dict], P: np.ndarray, names: list[str], tag: str, ba: bool, times: dict, ids: list[int]) -> tuple[Path, dict]:
    """Triangulate from fixed poses P (ARKit c2w) with the database matches, optionally bundle-adjust the poses (intrinsics fixed). -> (txt model dir, model stats)."""
    inp, tri, bout, txt = ws / f"{tag}_in", ws / f"{tag}_tri", ws / f"{tag}_ba", ws / f"{tag}_txt"
    for d in (inp, tri, bout, txt):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    G.write_text_model(inp, rows, P, names, ids)
    times[f"{tag}_triangulate"] = run(["point_triangulator", "--database_path", ws / "database.db", "--image_path", ws / "images", "--input_path", inp, "--output_path", tri,
                                       "--Mapper.ba_refine_focal_length", 0, "--Mapper.ba_refine_principal_point", 0, "--Mapper.ba_refine_extra_params", 0], ws / f"{tag}_tri.log")
    src = tri
    if ba:
        times[f"{tag}_ba"] = run(["bundle_adjuster", "--input_path", tri, "--output_path", bout, "--BundleAdjustment.refine_focal_length", 0, "--BundleAdjustment.refine_principal_point", 0,
                                  "--BundleAdjustment.refine_extra_params", 0], ws / f"{tag}_ba.log")
        src = bout
    convert_txt(src, txt, ws / f"{tag}_conv.log")
    _, st, _ = read_model_txt(txt)
    return src, st


def run_mvs(ws: Path, model: Path, tag: str, size: int, times: dict) -> Path:
    mv = ws / f"mvs_{tag}"
    shutil.rmtree(mv, ignore_errors=True)
    times[f"mvs_{tag}_undistort"] = run(["image_undistorter", "--image_path", ws / "images", "--input_path", model, "--output_path", mv, "--output_type", "COLMAP"], ws / f"mvs_{tag}_undist.log")
    times[f"mvs_{tag}_patchmatch"] = run(["patch_match_stereo", "--workspace_path", mv, "--workspace_format", "COLMAP", "--PatchMatchStereo.max_image_size", size,
                                          "--PatchMatchStereo.geom_consistency", 1], ws / f"mvs_{tag}_pm.log")
    return mv


def depth_to_hr(mv: Path, names: list[str], out: Path, scale: float, size: tuple[int, int]) -> dict:
    """geometric depth maps of the undistorted workspace -> OUT/NNNNNN.f32 on the RGB grid (nearest), metres * scale; returns coverage stats (valid fraction of the RGB grid)."""
    out.mkdir(parents=True, exist_ok=True)
    frac = []
    for i, nm in enumerate(names):
        p = mv / "stereo" / "depth_maps" / f"{nm}.geometric.bin"
        if not p.exists():
            d = np.zeros((size[1], size[0]), np.float32)
        else:
            d0 = G.read_colmap_array(p).astype(np.float32)
            d0[~np.isfinite(d0) | (d0 <= 0)] = 0
            d = G.resize_depth_nearest(d0, size) * np.float32(scale)
        G.write_depth_f32(out / f"{i:06d}.f32", d)
        frac.append(float((d > 0).mean()))
    return {"valid_frac_mean": float(np.mean(frac)), "valid_frac_by_frame": frac}


def pose_variants(tag: str, imgs: dict, X: np.ndarray, names: list[str], E: np.ndarray, rows: list[dict], sd: Path, ws: Path, align: dict) -> float | None:
    """Aligned pose sets of one SfM model -> ws/poses_<tag>_<variant>.npy (NaN rows = unregistered); variants (declared in docs/VOLE_MVS.md):
    centres   Umeyama similarity of the camera centres onto the exported (ARKit) centres (requested primary: scale, gravity and frame from the priors)
    rotations same with the rotation = chordal mean of the per-frame prior rotations
    ls        scale from LiDAR (median lidar depth / model depth of the sparse points), rotation and translation as `centres`
    lsl       ls + level-table prior: the dominant near-horizontal plane of the sparse points is rotated to horizontal (+y)
    Returns the `centres` scale (model units -> metres)."""
    from eval.mvsgeo_run import lidar_valid
    Pb = to_array(imgs, names)
    ok = np.isfinite(Pb[:, 0, 0])
    if ok.sum() < 4:
        return None

    def save(variant, Pa):
        full = np.full_like(Pb, np.nan)
        full[ok] = Pa
        np.save(ws / f"poses_{tag}_{variant}.npy", full)

    Pc, ic = G.align_to_prior(Pb[ok], E[ok], "centres")
    save("centres", Pc)
    Pr, ir = G.align_to_prior(Pb[ok], E[ok], "rotations")
    save("rotations", Pr)
    align[f"{tag}_centres"], align[f"{tag}_rotations"] = {"scale": ic["scale"], "n_ok": int(ok.sum())}, {"scale": ir["scale"], "n_ok": int(ok.sum())}
    K = np.array(rows[0]["intrinsics"], float)
    size = (int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"]))
    lh, lw = int(rows[0]["depthHeight"]), int(rows[0]["depthWidth"])
    lid = [lidar_valid(sd, int(r["index"]), lh, lw) for r, k in zip(rows, ok) if k]
    ratio, nr = G.lidar_scale_ratio(X, Pb[ok], K, lid, size) if len(X) else (float("nan"), 0)
    align[f"{tag}_lidar_ratio"] = {"scale_to_metric": ratio, "n_pairs": nr, "centres_over_lidar": (ic["scale"] / ratio) if np.isfinite(ratio) else None}
    if np.isfinite(ratio):
        Pl, il = G.align_to_prior(Pb[ok], E[ok], "centres", scale=ratio)
        save("ls", Pl)
        Xa = ratio * X @ np.array(il["R"]).T + np.array(il["t"])
        pl = G.fit_level_plane(Xa)
        if pl is not None:
            Pv, _ = G.level_poses(Pl, pl["normal"], pl["point"])
            save("lsl", Pv)
            align[f"{tag}_level"] = {"n_inliers": pl["n_inliers"], "n_points": int(len(X)), "tilt_before_deg": float(np.degrees(np.arccos(np.clip(pl["normal"][1], -1, 1))))}
    return ic["scale"]


def process(sd: Path, out: Path, arms: list[str], mvs_from: str, mvs_size: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    f_res = out / "result.json"
    res = json.loads(f_res.read_text()) if f_res.exists() else {}
    times: dict = res.get("times", {})
    rows = scan_rows(sd)
    n = len(rows)
    names = [f"{int(r['index']):06d}.jpg" for r in rows]
    assert names == sorted(names)
    ws = out
    if not (ws / "images").exists():
        (ws / "images").symlink_to((sd / "rgb").resolve())
    E = np.array([r["transform"] for r in rows], float)
    K = np.array(rows[0]["intrinsics"], float)
    size = (int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"]))
    if not (ws / "matches.done").exists():
        (ws / "database.db").unlink(missing_ok=True)
        times["features"] = run(["feature_extractor", "--database_path", ws / "database.db", "--image_path", ws / "images", "--ImageReader.camera_model", "PINHOLE",
                                 "--ImageReader.single_camera", 1, "--ImageReader.camera_params", f"{K[0, 0]},{K[1, 1]},{K[0, 2]},{K[1, 2]}", "--FeatureExtraction.max_image_size", max(size),
                                 "--SiftExtraction.max_num_features", 8192, "--FeatureExtraction.use_gpu", USE_GPU], ws / "features.log")
        times["matching"] = run(["exhaustive_matcher", "--database_path", ws / "database.db", "--FeatureMatching.use_gpu", USE_GPU], ws / "matching.log")
        (ws / "matches.done").touch()
    res["db"] = db_stats(ws / "database.db")
    ids = [res["db"]["id_of"][n_] for n_ in names]
    assert len(ids) == n and len(set(ids)) == n, "database image names differ from the scan's rgb files"
    res["db"]["id_of"] = None
    res.update(scene=sd.name, variant=sd.parent.name, n_frames=n, mvs_size=mvs_size)
    models: dict = res.get("models", {})
    align: dict = res.get("align", {})
    scale_for: dict[str, float] = {}
    if "prior" in arms or mvs_from == "prior":
        src, st = stage_model(ws, rows, E, names, "prior", True, times, ids)
        imgs, _, X = read_model_txt(ws / "prior_txt")
        models["prior"] = st
        sc = pose_variants("prior", imgs, X, names, E, rows, sd, ws, align)
        if sc is not None:
            scale_for["prior"] = sc
        prior_model = src
    if "free" in arms:
        sp = ws / "free_sparse"
        shutil.rmtree(sp, ignore_errors=True)
        sp.mkdir()
        try:
            times["free_mapper"] = run(["mapper", "--database_path", ws / "database.db", "--image_path", ws / "images", "--output_path", sp, "--Mapper.ba_refine_focal_length", 0,
                                        "--Mapper.ba_refine_principal_point", 0, "--Mapper.ba_refine_extra_params", 0], ws / "free_mapper.log")
            best = largest_model(sp, ws)
            if best is not None:
                imgs, st, X = read_model_txt(best)
                models["free"] = st
                pose_variants("free", imgs, X, names, E, rows, sd, ws, align)
            else:
                models["free"] = {"n_registered": 0}
        except Exception as e:                                                                  # noqa: BLE001
            models["free"] = {"error": repr(e)}
    if mvs_from != "none":
        if mvs_from == "gt":
            Gp = gt_poses(sd)
            src, st = stage_model(ws, rows, Gp, names, "gt", False, times, ids)
            models["gt"] = st
            scale = 1.0
        else:
            src, scale = prior_model, scale_for.get("prior", 1.0)
        mv = run_mvs(ws, src, mvs_from, mvs_size, times)
        res["mvs"] = {"from": mvs_from, "scale_applied": scale, **depth_to_hr(mv, names, ws / f"depth_mvs_{mvs_from}", scale, size)}
        shutil.rmtree(mv / "images", ignore_errors=True)                  # undistorted copies of the RGB are bulky and not needed afterwards
        shutil.rmtree(mv / "stereo" / "normal_maps", ignore_errors=True)
    res.update(models=models, align=align, times=times)
    f_res.write_text(json.dumps(res, default=float))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default="prior")
    ap.add_argument("--mvs-from", default="prior", choices=["prior", "gt", "none"])
    ap.add_argument("--mvs-size", type=int, default=960)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]
    for sset, d in lines:
        sd = Path(d)
        out = a.out / sd.parent.name / sd.name
        if (out / "done").exists():
            continue
        t = time.time()
        try:
            r = process(sd, out, [x for x in a.arms.split(",") if x], a.mvs_from, a.mvs_size)
            (out / "done").touch()
            print(sd.parent.name, sd.name, f"ok {time.time() - t:.0f}s", json.dumps(r.get("models")), flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            print(sd.parent.name, sd.name, "ERROR", repr(e), traceback.format_exc()[-1200:], flush=True)


if __name__ == "__main__":
    main()
