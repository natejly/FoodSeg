"""Self-check of the visual-hull code: a 6 cm sphere (113.1 mL) and a 10x8x5 box (400 mL) on the table, ideal views -> exact-ray VH must be >= GT, within ~1-2 %.
Also shows why the depth-image carve (carve_survivors on 256x192 depth, margin 0) is NOT an ideal hull (under-counts 3-6 %)."""
import numpy as np
import open3d as o3d

from eval.errbudget_ladder import extra_cams, vh_exact
from eval.mf3d_to_scan import DH, DW, K1920

Kd = np.diag([DW / 960, DH / 720, 1.0]) @ np.array([[K1920[0] / 2, 0, K1920[1] / 2], [0, K1920[0] / 2, K1920[2] / 2], [0, 0, 1.0]])
for name, mesh, gt in (("sphere r3", o3d.geometry.TriangleMesh.create_sphere(0.03, 60), 4 / 3 * np.pi * 27e-6 * 1e6),
                       ("box 10x8x5", o3d.geometry.TriangleMesh.create_box(0.10, 0.08, 0.05), 400.0)):
    v = np.asarray(mesh.vertices)
    mesh.translate([-v[:, 0].mean(), -v[:, 1].mean(), -v[:, 2].min()])
    v = np.asarray(mesh.vertices)
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    lo, hi = np.r_[v[:, :2].min(0) - 0.01, 0.0], np.r_[v[:, :2].max(0) + 0.01, v[:, 2].max() + 0.01]
    centre = np.array([0, 0, v[:, 2].max() / 2])
    dist = max(0.35, 2.7 * np.linalg.norm(v.max(0) - v.min(0)) / 2)
    for kind, n in (("orbit", 24), ("sphere", 100)):
        cams = extra_cams(centre, dist, n, kind)
        print(name, kind, n, "GT %.1f" % gt, "exact VH 0.5mm %.1f" % vh_exact(scene, cams, Kd, DW, DH, lo, hi, 0.0005),
              "1mm %.1f" % vh_exact(scene, cams, Kd, DW, DH, lo, hi, 0.001), "sil 1mm %.1f" % vh_exact(scene, cams, Kd, DW, DH, lo, hi, 0.001, sil=True), flush=True)
