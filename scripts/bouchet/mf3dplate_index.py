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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meshes", required=True, help="dir that holds 3D_Mesh/")
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--selection", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--up-axis", default="Z")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    sel = {(c["category"], c["food_type"]) for c in json.loads(Path(a.selection).read_text())["selected"]}
    meta = load_metafood3d_meta(Path(a.xlsx))
    recs = index_mesh_dir(Path(a.meshes) / "3D_Mesh", "metafood3d", meta, workers=a.workers)
    out = []
    for r in recs:
        if (r["category"], r["object"]) not in sel:
            continue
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
