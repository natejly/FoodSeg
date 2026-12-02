"""MF3D plated pilot, step 2: asset index of the extracted objects through synth.assets (index_mesh_dir + load_metafood3d_meta).

    python mf3dplate_index.py --meshes S/mf3dplate/meshes --xlsx complete_dataset_nutrition_v2.xlsx \
        --selection P/mf3dplate/selection.json --out P/mf3dplate/assets_mf3d.jsonl [--up-axis Z]

Run from <code>/pipeline (python -m style import of synth). Adds to each record: up_axis, serve ("plated": spec_hard's
servable() lets whole fruit / veg onto a plate), density_g_ml (spreadsheet weight / mesh volume), split (crc32 of the object key
% 5 == 0 -> test), kind "mesh".  mass_g / kcal / macros come from the spreadsheet row.
"""
from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path

from synth.assets import index_mesh_dir, load_metafood3d_meta


def weld_volume(path: str, to_m: float) -> tuple[bool, float]:
    """The e2e (eval.mf3d_to_scan.mesh_volume) rule: weld vertices on a 1 um grid (OBJ duplicates every UV-seam vertex; trimesh's
    default 1e-8 tolerance leaves 25 of these 56 'open'), closed iff every edge has exactly two faces; volume = |signed tetrahedra|."""
    import numpy as np
    import trimesh
    m = trimesh.load(path, force="mesh", process=False)
    v, f0 = np.asarray(m.vertices, float) * to_m, np.asarray(m.faces)
    _, inv = np.unique(np.round(v * 1e6).astype(np.int64), axis=0, return_inverse=True)
    f = inv.reshape(-1)[f0]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    wt = bool((np.unique(e, axis=0, return_counts=True)[1] == 2).all())
    tri = v[f0]
    return wt, float(abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()) / 6 * 1e6)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meshes", required=True, help="dir that holds 3D_Mesh/")
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--selection", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--up-axis", default="Z")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    sel = {(c["category"], c["inst"]) for c in json.loads(Path(a.selection).read_text())["selected"]}
    meta = load_metafood3d_meta(Path(a.xlsx))
    recs = index_mesh_dir(Path(a.meshes) / "3D_Mesh", "metafood3d", meta, workers=a.workers)
    out = []
    for r in recs:
        if (r["category"], r["object"]) not in sel:
            continue
        wt, vol = weld_volume(r["path"], r["to_m"])
        r.update(watertight_trimesh=r["watertight"], watertight=wt, volume_source="mesh_weld" if wt else r["volume_source"],
                 volume_trimesh_ml=r["volume_ml"], volume_ok=wt or r["volume_ok"])
        if wt:
            r["volume_ml"] = vol
        r["up_axis"] = a.up_axis
        r["serve"] = "plated"
        r["kind"] = "mesh"
        r["split"] = "test" if zlib.crc32(f"{r['category']}/{r['object']}".encode()) % 5 == 0 else "train"
        r["density_g_ml"] = (r["mass_g"] / r["volume_ml"]) if r.get("mass_g") else None
        r["leakage_note"] = "object also used to tune single-item (MF3D e2e) constants"
        out.append(r)
    Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in out))
    print(f"{len(out)} of {len(sel)} selected objects indexed; watertight {sum(r['watertight'] for r in out)}; "
          f"volume_source {sorted({r['volume_source'] for r in out})}; split {sum(r['split'] == 'test' for r in out)} test")
    miss = sel - {(r["category"], r["object"]) for r in out}
    print("missing:", sorted(miss))
    for r in out:
        ref = r.get("ref_volume_ml")
        print(f"{r['id']:60s} to_m {r['to_m']:.0e} vol {r['volume_ml']:7.1f} ref {ref} mass {r.get('mass_g')} "
              f"ext_cm {[round(e * 100, 1) for e in r['extent_m']]} wt {r['watertight']} {r['volume_source']}")


if __name__ == "__main__":
    main()
