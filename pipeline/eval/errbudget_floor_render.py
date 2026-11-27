"""Floor audit A3: what does the scan simulation + default pipeline path cost on a PERFECT-GT object?

    python -m eval.errbudget_floor_render analytic OUT [--shard K --nshards N]
    python -m eval.errbudget_floor_render mf3d TAR XLSX KEYS.txt OUT [--shard K --nshards N]

Renders analytic shapes (sphere / cylinder / box / torus, several sizes; exact volume from the tessellation) or listed MF3D
meshes with mf3d_to_scan.render_scan at depth noise 0 / 1 / 2 mm (same trajectory per object), then runs foodscan.run_meal.run
(GT masks, oracle name, poses=arkit) as: 'auto' (shipped default), 'plane' (plane closing), forced carve at margins 0.5/1/2 mm with
carve_shell_mm=0 (raw visual-hull volume; the 0.7 mm shell correction is applied offline). Also the fused-cloud-to-mesh
distance (TSDF surface fidelity) at noise 0 and 2 mm. One JSON per (object, sigma) in OUT/res/. Scans are deleted after use.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image

from eval.mf3d_to_scan import load_mesh, load_sheet, mesh_volume, render_scan, stream_objects

SIGMAS = (0.0, 0.001, 0.002)
MARGINS_MM = (0.5, 1.0, 2.0)


def tess_volume_ml(mesh) -> float:
    v, f = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
    t = v[f]
    return float(abs(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()) / 6 * 1e6)


def place(mesh):
    v = np.asarray(mesh.vertices)
    mesh.translate([-v[:, 0].mean(), -v[:, 1].mean(), -v[:, 2].min()])
    return mesh


def analytic_shapes():
    """(key, mesh, analytic_volume_ml). cm sizes; spanning ~20-1500 mL."""
    out = []
    C = o3d.geometry.TriangleMesh
    for r in (2.0, 3.0, 4.5, 7.0):
        m = place(C.create_sphere(r / 100, resolution=120))
        out.append((f"sphere_r{r:g}", m, 4 / 3 * np.pi * r ** 3))
    for r, h in ((3.0, 1.5), (4.0, 4.0), (6.0, 3.0), (8.0, 8.0), (6.0, 1.0)):
        m = place(C.create_cylinder(r / 100, h / 100, resolution=120, split=4))
        out.append((f"cyl_r{r:g}_h{h:g}", m, np.pi * r * r * h))
    for a, b, c in ((3.0, 3.0, 2.0), (6.0, 6.0, 4.0), (10.0, 8.0, 5.0), (15.0, 10.0, 2.0), (8.0, 8.0, 8.0)):
        m = place(C.create_box(a / 100, b / 100, c / 100))
        out.append((f"box_{a:g}x{b:g}x{c:g}", m, a * b * c))
    for R, r in ((4.0, 1.5), (5.0, 2.0), (7.0, 3.0), (3.0, 1.0)):
        m = place(C.create_torus(R / 100, r / 100, radial_resolution=120, tubular_resolution=60))
        out.append((f"torus_R{R:g}_r{r:g}", m, 2 * np.pi ** 2 * R * r * r))
    for _, m, _ in out:
        m.compute_vertex_normals()
    return out


def fused_distance(scan_dir: Path, mesh) -> dict:
    """Distance (mm) of fused-TSDF points more than 3 mm above the table to the true surface (world = ARKit, Y up, table at 0)."""
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    _, pcd = fuse(Scan(scan_dir, poses="arkit"))
    p = np.asarray(pcd.points)
    p = p[p[:, 1] > 0.003]
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.asarray(mesh.vertices)), o3d.utility.Vector3iVector(np.asarray(mesh.triangles)))
    M = np.eye(4)
    M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    m.transform(M)
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(m))
    if len(p) == 0:
        return {"fused_n": 0}
    q = o3d.core.Tensor(p.astype(np.float32))
    d = sc.compute_distance(q).numpy() * 1000
    sdist = sc.compute_signed_distance(q).numpy() * 1000        # < 0 inside the true solid
    return {"fused_n": int(len(p)), "fused_d_med_mm": float(np.median(d)), "fused_d_p90_mm": float(np.percentile(d, 90)),
            "fused_d_p99_mm": float(np.percentile(d, 99)), "fused_sd_med_mm": float(np.median(sdist))}


def one(key, mesh, name, true_ml, out: Path, seed: int, extra: dict, texture=None) -> None:
    from foodscan.run_meal import run
    from foodscan.volume import carve_shell_corrected_ml
    tmesh = tess_volume_ml(mesh)
    for sigma in SIGMAS:
        f = out / "res" / f"{key}_s{sigma * 1000:g}.json"
        if f.exists():
            continue
        t0 = time.time()
        tmp = Path(tempfile.mkdtemp(dir=out / "tmp" if (out / "tmp").exists() else None))
        res = {"key": key, "sigma_mm": sigma * 1000, "true_ml": true_ml, "tess_ml": tmesh, **extra}
        try:
            render_scan(mesh, tmp, key, {"source": key}, name, np.random.default_rng(seed), 960, sigma, texture=texture)
            sc = tmp / "orbit" / key
            shutil.rmtree(tmp / "top1", ignore_errors=True)
            for cfg, kw in [("auto", dict(volume="auto")), ("plane", dict(volume="plane"))] + \
                           [(f"carve{m:g}", dict(volume="carve", carve_margin_mm=m, carve_shell_mm=0.0)) for m in MARGINS_MM]:
                r = run(sc, masks_dir=sc / "gt/masks", names=[name], nutrition=False, poses="arkit", carve_legacy=True, **kw)
                it = r["items"][0] if r.get("items") else {}
                res[cfg] = {"vol": r["totals"]["volume_ml"] if "totals" in r else None, "env": it.get("volume_envelope_ml"),
                            "carved": it.get("volume_carved_ml"), "area_eq": None, "n_items": len(r.get("items", [])),
                            "carve": (r.get("support") or {}).get("carve")}
                if cfg.startswith("carve") and it.get("volume_carved_ml"):
                    c = it["volume_carved_ml"]
                    res[cfg]["shell07"] = carve_shell_corrected_ml(c, float(cfg[5:]), 0.7)
            if sigma in (0.0, 0.002):
                res.update(fused_distance(sc, mesh))
        except Exception as e:                            # noqa: BLE001
            import traceback
            res["error"] = repr(e)
            res["tb"] = traceback.format_exc()[-800:]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        res["seconds"] = round(time.time() - t0, 1)
        f.write_text(json.dumps(res))
        print(key, sigma, res.get("error", "ok"), res["seconds"], flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["analytic", "mf3d"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    if a.mode == "analytic":
        out = Path(a.args[0])
    else:
        tar, xlsx, keys, out = Path(a.args[0]), Path(a.args[1]), Path(a.args[2]), Path(a.args[3])
    (out / "res").mkdir(parents=True, exist_ok=True)
    (out / "tmp").mkdir(parents=True, exist_ok=True)
    if a.mode == "analytic":
        for i, (key, mesh, vol) in enumerate(analytic_shapes()):
            if i % a.nshards == a.shard:
                one(key, mesh, "apple", vol, out, 1000 + i, {"kind": "analytic"})
        return
    want = set(keys.read_text().splitlines())
    sheet = load_sheet(xlsx)
    n = 0
    for idx, cat, inst, files in stream_objects(tar, sheet):
        key = f"{cat}__{inst}"
        if key not in want:
            continue
        n += 1
        if (n - 1) % a.nshards != a.shard:
            continue
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = load_mesh(next(str(Path(tmp) / x) for x in files if x.lower().endswith(".obj")))
            wt, mv = mesh_volume(mesh)
            img = next((x for x in files if x.lower().endswith((".jpg", ".jpeg", ".png"))), None)
            texture = np.asarray(Image.open(Path(tmp) / img).convert("RGB")) if img else None
            name = cat.lower().replace("(bowl)", "").replace("_", " ").strip()
            one(key, mesh, name, mv if wt else sheet[(cat, inst.lower())]["vol_gt"], out, 1000 + idx,
                {"kind": "mf3d", "category": cat, "watertight": wt, "sheet_ml": sheet[(cat, inst.lower())]["vol_gt"], "mesh_ml": mv}, texture=texture)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
