"""Score the VolE reproduction on Foodkit: mesh volume of each scene against the water-displacement volume.

    python -m eval.mvsgeo_foodkit --work $S/mvsgeo/foodkit --gt results/mvsgeo/foodkit_gt.csv --out results/mvsgeo/foodkit [--mesh scene_dense_mesh.ply] [--boot 10000]

Ground truth: results/mvsgeo/foodkit_gt.csv (21 items, water displacement, +-5 mL, copied from Table 4 of the VolE paper; the Foodkit archive carries no volume file).  Volume of
the PLY mesh = divergence theorem over all triangles (identical to pymeshlab get_geometric_measures / open3d get_volume on a closed mesh), reported with the closedness flag
(boundary edges); metres -> mL (x 1e6) because model_aligner gives metric units (checked: camera centres vs locations.txt).  Per scene: signed and absolute error, SfM facts
(registered images, models, scale and rms of the camera centres against locations.txt before alignment), stage times from stages.log.  Item-level bootstrap CI (21 independent items).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np


def mesh_volume_ml(path: Path) -> dict:
    import open3d as o3d
    m = o3d.io.read_triangle_mesh(str(path))
    V, F = np.asarray(m.vertices, float), np.asarray(m.triangles)
    if len(F) == 0:
        return {"n_tri": 0}
    v0, v1, v2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    ext = V.max(0) - V.min(0)
    return {"n_tri": int(len(F)), "volume_ml": abs(vol) * 1e6, "signed_volume_ml": vol * 1e6, "boundary_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
            "closed": bool((cnt == 2).all()), "bbox_cm": (ext * 100).tolist(), "n_vert": int(len(V))}


def read_locations(path: Path) -> dict[str, np.ndarray]:
    out = {}
    for ln in path.read_text().splitlines():
        p = ln.split()
        if len(p) >= 4:
            out[p[0]] = np.array(p[1:4], float)
    return out


def sfm_facts(d: Path) -> dict:
    """Registered images, scale of the unaligned model against locations.txt (Umeyama on camera centres), residual rms after that fit, count of disjoint models."""
    from eval.mvsgeo_geom import umeyama_sim3
    out: dict = {}
    sp = d / "sparse"
    out["n_models"] = len([x for x in sp.iterdir() if x.is_dir() and x.name.isdigit()]) if sp.exists() else 0
    loc = read_locations(d / "locations.txt")
    out["n_images_total"] = len(list((d / "images").iterdir())) if (d / "images").exists() else None
    txt = d / "mvs/dense/sparse/images.txt"
    if not txt.exists():
        return out
    lines = [ln for ln in txt.read_text().splitlines() if not ln.startswith("#")]
    cen, ref = [], []
    for ln in lines[0::2]:
        p = ln.split()
        if len(p) < 10 or p[9] not in loc:
            continue
        from scipy.spatial.transform import Rotation as Rot
        q = np.array(p[1:5], float)
        R = Rot.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()
        cen.append(-R.T @ np.array(p[5:8], float))
        ref.append(loc[p[9]])
    out["n_registered"] = len(cen)
    if len(cen) >= 4:
        cen, ref = np.array(cen), np.array(ref)
        s, R, t = umeyama_sim3(cen, ref)
        out["residual_scale_after_align"] = float(s)               # 1.0 = the aligned model already matches locations.txt in scale
        out["centre_rms_mm"] = float(1e3 * np.sqrt(((s * cen @ R.T + t - ref) ** 2).sum(1).mean()))
        out["orbit_diameter_m"] = float(np.ptp(ref, axis=0).max())
    return out


def stage_times(d: Path) -> dict:
    t = {}
    f = d / "stages.log"
    if f.exists():
        for ln in f.read_text().splitlines():
            m = re.search(r"\[(\S+?)/(\S+?)\] (features|matching|mapper|sfm total|densify done|mvs total) (\d+) s", ln)
            if m:
                t[m.group(3).replace(" ", "_")] = int(m.group(4))
    return t


def boot_ci(x: np.ndarray, fn, B: int, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    v = np.array([fn(x[rng.integers(0, len(x), len(x))]) for _ in range(B)])
    return float(fn(x)), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mesh", default="mvs/dense/scene_dense_mesh.ply")
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args(argv)
    gt = list(csv.DictReader(a.gt.open()))
    rows = []
    for g in gt:
        d = a.work / g["scene_dir"]
        r = {"scene": g["scene_dir"], "item": g["item"], "gt_ml": float(g["gt_ml"]), "paper_est_ml": float(g["paper_est_ml"]), "paper_abs_err_pct": float(g["paper_abs_err_pct"])}
        if d.exists():
            r.update(sfm_facts(d), times=stage_times(d))
            mp = d / a.mesh
            if mp.exists():
                r.update(mesh_volume_ml(mp))
                if "volume_ml" in r:
                    r["err_pct"] = 100 * (r["volume_ml"] / r["gt_ml"] - 1)
        rows.append(r)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "per_scene.json").write_text(json.dumps(rows, indent=1, default=float))
    ok = [r for r in rows if "err_pct" in r]
    ae = np.array([abs(r["err_pct"]) for r in ok])
    se = np.array([r["err_pct"] for r in ok])
    paper = np.array([r["paper_abs_err_pct"] for r in rows])
    lines = ["# VolE released code on Foodkit (mesh volume vs water displacement)", "",
             f"scenes with a mesh: {len(ok)} of {len(rows)}; closed meshes: {sum(bool(r.get('closed')) for r in ok)}", ""]
    if len(ok):
        m = boot_ci(ae, np.mean, a.boot), boot_ci(ae, np.median, a.boot), boot_ci(se, np.median, a.boot)
        lines += [f"MAPE {m[0][0]:.2f} % [{m[0][1]:.2f}, {m[0][2]:.2f}] (item bootstrap, N={len(ok)}); median APE {m[1][0]:.2f} [{m[1][1]:.2f}, {m[1][2]:.2f}]; median signed error {m[2][0]:+.2f} [{m[2][1]:+.2f}, {m[2][2]:+.2f}] %",
                  f"paper (Table 4, 21 items): MAPE {paper.mean():.2f} %, median {np.median(paper):.2f} %", ""]
    lines += ["| scene | GT mL | VolE mL (ours) | err % | paper err % | closed | boundary edges | registered / images | models | s: feat / match / mapper / mvs |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        t = r.get("times", {})
        lines.append(f"| {r['scene']} | {r['gt_ml']:.0f} | {r.get('volume_ml', float('nan')):.1f} | {r.get('err_pct', float('nan')):+.2f} | {r['paper_abs_err_pct']:.2f} | {r.get('closed')} | {r.get('boundary_edges')} | "
                     f"{r.get('n_registered')} / {r.get('n_images_total')} | {r.get('n_models')} | {t.get('features')} / {t.get('matching')} / {t.get('mapper')} / {t.get('mvs_total')} |")
    (a.out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
