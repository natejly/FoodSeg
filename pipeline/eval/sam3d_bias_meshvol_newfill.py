"""Re-measure SAM 3D pm mesh volumes with the corrected fill (companion of sam3d_bias_meshvol.py, same views / shards / units, mL at pose scale).

    python sam3d_bias_meshvol_newfill.py ROOT OUT.json [--shard k n] [--code CODE]   (CODE/pipeline holds eval/sam3d_real/improve/common.py with the new fill)
Per view: loc = old fill (extents.max()/160, trimesh .fill(), raw count), nf = new fill_voxels + voxel_volume, ref = plain div-160 fill + voxel_volume
(same dilation correction, no closing: the unbiased reference for non-hollow meshes), wt = watertight flag.
"""
import argparse, json, sys, traceback
from pathlib import Path
import numpy as np
import trimesh

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path); ap.add_argument("out", type=Path)
ap.add_argument("--shard", type=int, nargs=2, default=(0, 1))
ap.add_argument("--code", type=Path, required=True)
A = ap.parse_args()
for p in (A.code / "pipeline/eval/sam3d_real/improve", A.code / "pipeline/eval/sam3d_test", A.code / "pipeline"):
    sys.path.insert(0, str(p))
from common import fill_voxels, voxel_volume                               # noqa: E402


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
            v0 = m.voxelized(float(m.extents.max()) / 160).fill()
            vox, mat = fill_voxels(m)
            rows.append(dict(view=vf.name.replace("__pm.npz", ""), scale=sc, wt=bool(m.is_watertight), loc=float(v0.volume) * k,
                             nf=voxel_volume(vox, mat) * k, ref=voxel_volume(v0, np.pad(v0.matrix, 3)) * k))
        except Exception:                                                  # noqa: BLE001
            print("fail", vf.name); traceback.print_exc()
    A.out.write_text(json.dumps(rows))


main()
