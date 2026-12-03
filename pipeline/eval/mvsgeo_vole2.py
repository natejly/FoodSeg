"""VolE on Foodkit, adapted version (v2) after the released script proved too slow / incompatible with the installed tools (docs/VOLE_MVS.md section 2).

    python -m eval.mvsgeo_vole2 --scene apple --data DATA --work W [--frames 250] [--overlap 20]

Deviations from the released VolE_main.sh, all forced or declared:
  * frames: every k-th image (k = ceil(n / frames), default about 250 frames) instead of all 700 to 1,200 (VolE's own ablation: 201 frames lose nothing on one apple);
  * matching: sequential_matcher (overlap 20, quadratic overlap on) in frame order instead of exhaustive (>3 h per scene here);
  * features: CPU SIFT with the released settings (single SIMPLE_RADIAL camera, focal factor 4.3, max_image_size 1000, 4048 features); mapper flags as released;
  * metric scale: COLMAP 4.3 `model_aligner` failed on all scenes ("Alignment failed", ecef mode), so the SfM -> locations.txt similarity is fitted here (Umeyama on the registered camera
    centres, iterated trimming at 3 MAD); the volume is the mesh volume in SfM units times scale^3, converted to mL; the location unit (m or cm) is decided from the orbit diameter;
  * masks: the only OpenMVS in the Apptainer image (build 2019) has no --mask-path / --ignore-mask-label; the masks are therefore applied to the images before the undistorter
    (background set to 0) so that dense matching finds nothing there; DensifyPointCloud --filter-point-cloud 1 --max-resolution 512 and ReconstructMesh --close-holes 50 --smooth 5 as released (run from the dense folder: `-w <abs path>` crashes this old build).
Writes W/<scene>/result.json (registered images, models, scale, residual, unit, volume, closedness, stage seconds) and the mesh.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from eval.mvsgeo_geom import read_images_txt, umeyama_sim3

S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
CM = f"apptainer exec --bind {S}:{S} {S}/mvsgeo/containers/colmap.sif colmap"
OM = f"apptainer exec --bind {S}:{S} {S}/mvsgeo/containers/openmvs.sif"


def sh(cmd: str, log: Path, cwd: Path | None = None) -> float:
    t = time.time()
    with open(log, "w") as f:
        r = subprocess.run(shlex.split(cmd), stdout=f, stderr=subprocess.STDOUT, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"rc={r.returncode}: {cmd[:80]} (see {log})")
    return time.time() - t


def read_locations(p: Path) -> dict[str, np.ndarray]:
    return {ln.split()[0]: np.array(ln.split()[1:4], float) for ln in p.read_text().splitlines() if len(ln.split()) >= 4}


def fit_scale(cen: np.ndarray, ref: np.ndarray, iters: int = 10) -> tuple[float, float, int]:
    keep = np.ones(len(cen), bool)
    for _ in range(iters):
        s, R, t = umeyama_sim3(cen[keep], ref[keep])
        res = np.linalg.norm(s * cen @ R.T + t - ref, axis=1)
        mad = 1.4826 * np.median(np.abs(res[keep] - np.median(res[keep]))) + 1e-9
        new = res < max(3 * mad, 1e-6)
        if new.sum() < 4 or (new == keep).all():
            break
        keep = new
    s, R, t = umeyama_sim3(cen[keep], ref[keep])
    res = np.linalg.norm(s * cen[keep] @ R.T + t - ref[keep], axis=1)
    return float(s), float(np.sqrt((res ** 2).mean())), int(keep.sum())


def mesh_stats(p: Path) -> dict:
    import open3d as o3d
    m = o3d.io.read_triangle_mesh(str(p))
    V, F = np.asarray(m.vertices, float), np.asarray(m.triangles)
    v0, v1, v2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return {"n_tri": int(len(F)), "volume_units3": abs(vol), "boundary_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()), "closed": bool((cnt == 2).all())}


def run(scene: str, data: Path, work: Path, frames: int, overlap: int) -> dict:
    D = work / scene
    D.mkdir(parents=True, exist_ok=True)
    res: dict = {"scene": scene, "frames_target": frames, "overlap": overlap, "times": {}}
    src = data / scene
    mdir = src / "masks_omvs" if (src / "masks_omvs").exists() else src / "masks"
    allimgs = sorted((src / "images").iterdir(), key=lambda p: int(p.stem))
    k = max(1, math.ceil(len(allimgs) / frames))
    sel = allimgs[::k]
    res.update(n_images_total=len(allimgs), stride=k, n_images=len(sel))
    (D / "images").mkdir(exist_ok=True)
    (D / "images_masked").mkdir(exist_ok=True)
    for p in sel:
        if not (D / "images" / p.name).exists():
            (D / "images" / p.name).symlink_to(p)
        mp = mdir / f"{p.stem}.mask.png"
        out = D / "images_masked" / p.name
        if not out.exists():
            im = Image.open(p).convert("RGB")
            m = Image.open(mp).convert("L").resize(im.size, Image.NEAREST) if mp.exists() else None
            a = np.array(im)
            if m is not None:
                a[np.array(m) == 0] = 0
            Image.fromarray(a).save(out)
    T = res["times"]
    if not (D / "sfm.done").exists():
        shutil.rmtree(D / "sparse", ignore_errors=True)
        (D / "database.db").unlink(missing_ok=True)
        T["features"] = sh(f"{CM} feature_extractor --database_path {D}/database.db --image_path {D}/images --ImageReader.single_camera 1 --ImageReader.default_focal_length_factor 4.3 "
                           f"--FeatureExtraction.use_gpu 0 --FeatureExtraction.max_image_size 1000 --SiftExtraction.max_num_features 4048", D / "log_features.txt")
        T["matching"] = sh(f"{CM} sequential_matcher --database_path {D}/database.db --FeatureMatching.use_gpu 0 --SequentialMatching.overlap {overlap}", D / "log_match.txt")
        (D / "sparse").mkdir()
        T["mapper"] = sh(f"{CM} mapper --database_path {D}/database.db --image_path {D}/images --output_path {D}/sparse --Mapper.ba_global_function_tolerance=0.000000000001 --Mapper.init_min_tri_angle=8 "
                         f"--Mapper.min_focal_length_ratio=0.1 --Mapper.max_focal_length_ratio=10 --Mapper.ba_local_max_num_iterations=13 --Mapper.ba_global_max_num_iterations=25 "
                         f"--Mapper.ba_global_frames_ratio=1.4 --Mapper.ba_global_points_ratio=1.4 --Mapper.ba_global_max_refinements=2", D / "log_mapper.txt")
        (D / "sfm.done").touch()
    models = sorted(p for p in (D / "sparse").iterdir() if p.is_dir())
    best, bn = None, -1
    for m in models:
        tx = D / f"txt_{m.name}"
        if not (tx / "images.txt").exists():
            tx.mkdir(exist_ok=True)
            sh(f"{CM} model_converter --input_path {m} --output_path {tx} --output_type TXT", D / f"log_conv_{m.name}.txt")
        n = len(read_images_txt(tx / "images.txt"))
        if n > bn:
            best, bn = (m, tx), n
    res.update(n_models=len(models), n_registered=bn)
    if best is None or bn < 4:
        res["error"] = "no usable model"
        return res
    imgs = read_images_txt(best[1] / "images.txt")
    loc = read_locations(src / "locations.txt")
    names = [n for n in imgs if n in loc]
    cen = np.array([imgs[n][:3, 3] for n in names])
    ref = np.array([loc[n] for n in names])
    s, rms, nin = fit_scale(cen, ref)
    diam = float(np.ptp(ref, axis=0).max())
    unit = "m" if diam < 5 else "cm"
    res.update(scale_to_loc=s, centre_rms_loc_units=rms, n_scale_inliers=nin, orbit_diameter_loc_units=diam, location_unit=unit)
    mv = D / "mvs"
    if not (D / "mvs.done").exists():
        shutil.rmtree(mv, ignore_errors=True)
        T["undistort"] = sh(f"{CM} image_undistorter --image_path {D}/images_masked --input_path {best[0]} --output_path {mv} --output_type COLMAP", D / "log_undist.txt")
        sh(f"{CM} model_converter --input_path {mv}/sparse --output_path {mv}/sparse --output_type TXT", D / "log_conv2.txt")
        sh(f"{OM} /usr/local/bin/OpenMVS/InterfaceCOLMAP -i . -o scene.mvs", D / "log_interface.txt", cwd=mv)
        T["densify"] = sh(f"{OM} /usr/local/bin/OpenMVS/DensifyPointCloud scene.mvs --filter-point-cloud 1 --max-resolution 512", D / "log_densify.txt", cwd=mv)
        T["mesh"] = sh(f"{OM} /usr/local/bin/OpenMVS/ReconstructMesh scene_dense.mvs --close-holes 50 --smooth 5", D / "log_mesh.txt", cwd=mv)
        (D / "mvs.done").touch()
    ply = mv / "scene_dense_mesh.ply"
    if ply.exists():
        st = mesh_stats(ply)
        res.update(st)
        res["volume_ml"] = st["volume_units3"] * s ** 3 * (1e6 if unit == "m" else 1.0)
    else:
        res["error"] = "no mesh"
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--frames", type=int, default=250)
    ap.add_argument("--overlap", type=int, default=20)
    a = ap.parse_args()
    t0 = time.time()
    try:
        r = run(a.scene, a.data, a.work, a.frames, a.overlap)
    except Exception as e:                                                                       # noqa: BLE001
        r = {"scene": a.scene, "error": repr(e)}
    r["wall_s"] = time.time() - t0
    (a.work / a.scene / "result.json").write_text(json.dumps(r, default=float))
    print(json.dumps(r, default=float)[:1500])


if __name__ == "__main__":
    main()
