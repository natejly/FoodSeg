"""Summary of nv3d_mesh_audit.csv.  python -m eval.errbudget_floor_nvmesh_report CSV"""
import csv
import sys

import numpy as np

f = lambda x: float(x) if x not in ("", "None", "nan", None) else np.nan      # noqa: E731
R = [r for r in csv.DictReader(open(sys.argv[1])) if not r.get("error")]
print("meshes", len(R), "errors", sum(1 for r in csv.DictReader(open(sys.argv[1])) if r.get("error")))
C = [r for r in R if r["watertight_pipeline"] == "True"]
O = [r for r in R if r["watertight_pipeline"] != "True"]
print(f"closed after weld {len(C)}, open {len(O)}: " + ", ".join(r["name"] for r in O))
mv = np.array([f(r["mesh_vol_ml"]) / f(r["ref_ml"]) for r in C])
print(f"closed: tetra-sum |volume| / ref: min {mv.min():.6f} max {mv.max():.6f} (by construction 1)")
sg = [f(r["signed_vol_ml"]) for r in C]
print(f"  signed volume negative (inside-out) {sum(s < 0 for s in sg)}; inner shells (comp_neg>0.5% of comp_pos) {sum(f(r['comp_neg_ml']) > 0.005 * max(f(r['comp_pos_ml']), 1e-9) for r in C)};"
      f" multi-component {sum(f(r['n_components']) > 1 for r in C)}; winding-inconsistent edges>0 {sum(f(r['n_wind_inconsistent_edges']) > 0 for r in C)};"
      f" nonmanifold edges>0 {sum(f(r['n_nonmanifold_edges']) > 0 for r in C)}; duplicate faces>0 {sum(f(r['n_duplicate_faces']) > 0 for r in C)}; zero-area faces>0 {sum(f(r['n_zero_area']) > 0 for r in C)}")
print(f"  trimesh is_volume {sum(r['tm_is_volume'] == 'True' for r in C)}/{len(C)}, tm_winding {sum(r['tm_winding'] == 'True' for r in C)}/{len(C)}; Euler number != 2*n_components: {sum(f(r['euler']) != 2 * f(r['n_components']) for r in C)}")
vx = np.array([f(r["vox_fill_ml"]) / f(r["ref_ml"]) for r in C if np.isfinite(f(r["vox_fill_ml"]))])
print(f"  voxel outer fill / ref (pitch = max extent/120; MF3D watertight median 1.093 IQR [1.072,1.134]): median {np.median(vx):.3f} IQR [{np.percentile(vx, 25):.3f}, {np.percentile(vx, 75):.3f}]  frac > 1.25: {np.mean(vx > 1.25):.2f}")
hl = np.array([f(r["hull_vol_ml"]) / f(r["ref_ml"]) for r in C])
print(f"  convex hull / ref: median {np.median(hl):.2f}, p10 {np.percentile(hl, 10):.2f}, p90 {np.percentile(hl, 90):.2f}")
ex = np.array([max(f(r["ext_x_cm"]), f(r["ext_y_cm"]), f(r["ext_z_cm"])) for r in R])
print(f"  max extent cm: min {ex.min():.1f} median {np.median(ex):.1f} max {ex.max():.1f}")
print("\nopen meshes (GT = ref, set so that the CONVEX HULL volume = mass/density):")
for r in O:
    ref = f(r["ref_ml"])
    print(f"  {r['name']:22s} ref {ref:6.1f} mL  hull {f(r['hull_vol_ml']):6.1f} ({f(r['hull_vol_ml']) / ref:.2f}x)  tetra-sum {f(r['signed_vol_ml']):7.1f} / shifted {f(r['signed_shift10cm_ml']):7.1f}  "
          f"voxfill {f(r['vox_fill_ml']):6.1f} ({f(r['vox_fill_ml']) / ref:.2f}x, MF3D-bias-corrected {f(r['vox_fill_ml']) / ref / 1.093:.2f}x)  repair_closed {r['repair_watertight']} {f(r['repair_vol_ml']):.1f}"
          f"  boundary edges {f(r['n_boundary_edges']):.0f} ({100 * f(r['boundary_frac']):.2f}%) comps {f(r['n_components']):.0f} nonmanifold {f(r['n_nonmanifold_edges']):.0f}")
print("\ndet of the Y-up -> Z-up map:", {r["det_yup"] for r in R})
