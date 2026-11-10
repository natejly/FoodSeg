"""How the SAM 3D mesh volume is measured (analysis only): per pm view, volume of the same mesh by several rules, vs GT.

    python sam3d_bias_meshvol.py ROOT GT_ROOT OUT.json [--shard k n] [--repo REPO]    (ROOT = a sam3d_synth_* root or a real-scan root with views/ sam3d_out/)
Per view (pm mesh, pose scale applied, mL): loc = common.local_volume (voxel pitch extents.max()/160, scipy fill: what every row/estimator uses),
p1/p15/p3 = same fill at fixed 1 / 1.5 / 3 mm world pitch, close = fill after a 2-iteration closing of the surface voxels, signed = trimesh signed volume,
conv = convex hull, wt = watertight flag, ncomp = connected components, solid_frac_loc = loc / conv.
"""
import argparse, json, sys, traceback
from pathlib import Path
import numpy as np
import trimesh
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path); ap.add_argument("gt", type=Path); ap.add_argument("out", type=Path)
ap.add_argument("--shard", type=int, nargs=2, default=(0, 1))
ap.add_argument("--repo", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/s3d_repoA"))
A = ap.parse_args()
R_ = A.repo / "pipeline"
for p in (R_ / "eval/sam3d_real/improve", R_ / "eval/sam3d_test", R_, A.repo):
    sys.path.insert(0, str(p))
from common import local_volume                                          # noqa: E402


def fill_vol(m, pitch, close=0):
    vox = m.voxelized(pitch)
    mat = vox.matrix
    if close:
        mat = ndi.binary_closing(np.pad(mat, close + 1), iterations=close)
        mat = ndi.binary_fill_holes(mat)
        return float(mat.sum() * pitch ** 3)
    return float(vox.fill().volume)


def fill_voxels(m, divs=(100, 64, 40), pad=3):
    """Copy of improve/common.py fill_voxels (mf3d fix): close shell 2 voxels, fill, median over 3 resolutions."""
    out = []
    for div in divs:
        vox = m.voxelized(float(m.extents.max()) / div)
        mat = ndi.binary_fill_holes(ndi.binary_closing(np.pad(vox.matrix, pad), iterations=2))
        out.append(mat.sum() * vox.pitch[0] ** 3)
    return sorted(out)[len(out) // 2], out


def main():
    splits = json.loads((A.root / "split.json").read_text()) if (A.root / "split.json").exists() else {}
    keep = {s for s, sp in splits.items() if sp in ("val", "test")} if splits else None
    vfs = sorted(p for p in (A.root / "sam3d_out").glob("*__pm.npz") if keep is None or p.name.split("__")[0] in keep)
    rows = []
    for vf in vfs[A.shard[0]::A.shard[1]]:
        try:
            s = np.load(vf)
            V, F, sc = s["verts"].astype(float), s["faces"], float(np.mean(s["scale"]))
            m = trimesh.Trimesh(V, F, process=True); m.merge_vertices(); m.remove_unreferenced_vertices()
            k = sc ** 3 * 1e6
            r = dict(view=vf.name.replace("__pm.npz", ""), scale=sc, wt=bool(m.is_watertight), nv=len(m.vertices), nf=len(m.faces),
                     ncomp=len(m.split(only_watertight=False)), signed=float(m.volume) * k, conv=float(m.convex_hull.volume) * k,
                     loc=local_volume(V, F)[0] * k, ext_mm=float(m.extents.max() * sc * 1e3))
            for name, pw in (("p1", 0.001), ("p15", 0.0015), ("p3", 0.003)):
                r[name] = fill_vol(m, pw / sc) * k
            r["close"] = fill_vol(m, float(m.extents.max()) / 160, close=2) * k
            r["fv"], r["fv_res"] = [x * k for x in (fill_voxels(m)[0],)][0], [x * k for x in fill_voxels(m)[1]]
            rows.append(r)
        except Exception:                                                  # noqa: BLE001
            print("fail", vf.name); traceback.print_exc()
    A.out.write_text(json.dumps(rows))


main()
