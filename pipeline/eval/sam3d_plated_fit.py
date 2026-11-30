"""SAM 3D on plated dev scenes, stage 3 (CPU): extent-fit + clip each item's SAM 3D meshes -> per-view volumes.

    python -m eval.sam3d_plated_fit --root ROOT --masks gt|sam [--shard T --nshards N]

Needs ROOT/<masks>/{s0,views,sam3d_out}. Per scene writes ROOT/<masks>/fit/<set>/<scene>.json: {item id: {views: [{view, area, ext_scale, icp_resid_mm, flat_ml, table_ml, ext_ml, raw_ml}], dz_mm}}.
Method of the midterm (sam3d_real/improve/baseline.baseline_row extent scale, analyze_real.icp, common.fill_voxels + voxel_volume) as in eval.sam3d_synth_eval:
flat = volume above the table plane raised by run_meal's item support dz (the item's estimated dish/ring support); table = above the table plane.
Pre-registration: results/sam3d_plated/PREREG.md.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "sam3d_real"), str(HERE / "sam3d_real/improve"), str(HERE / "sam3d_test")]
from analyze_real import icp                      # noqa: E402
from baseline import baseline_row                 # noqa: E402
from common import Frame, Item, fill_voxels, voxel_volume   # noqa: E402


def dz_of(it: dict) -> float:
    sl = it.get("support_local") or {}
    for k in ("dish_dz_mm", "dz_mm"):
        if sl.get(k) is not None:
            return float(sl[k]) / 1000.0
    return 0.0


def fit_view(vf: Path, sam_dir: Path, P_all: np.ndarray, dz: float, sc: str, iid: int, name: str) -> dict | None:
    f = Frame(vf.stem.split("__f")[-1], vf, sam_dir)
    n, d = f.d["plane_n"].astype(float), float(f.d["plane_d"])
    d_flat = d - dz
    P = P_all[(P_all @ n + d_flat) > 0.002]
    if len(P) >= 50:
        P = P[np.linalg.norm(P - np.median(P, 0), axis=1) < 0.15]
    s = f.sam("pm")
    if s is None or len(P) < 50:
        return None
    item = Item(sc, name, 0.0, None, n, d_flat, P)
    f.item = item
    b = baseline_row(f, item, "pm")
    Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
    Qw = f.sam_to_world(Qs, s, b["conv"])
    c = Qw.mean(0)
    Vw = (f.sam_to_world(s.mesh.vertices, s, b["conv"]) - c) * b["ext_scale_rel"] + c
    Qx = (Qw - c) * b["ext_scale_rel"] + c
    _, Ri, ti, resid = icp(Qx, None, P, n, d_flat)
    Va = Vw @ Ri.T + ti
    vox, mat = fill_voxels(trimesh.Trimesh(Va, s.mesh.faces, process=False))
    return {"view": vf.stem, "area": int(f.mask.sum()), "ext_scale": b["ext_scale_rel"], "icp_resid_mm": float(resid * 1e3), "raw_ml": b["raw"], "ext_ml": b["extent_matched"],
            "flat_ml": voxel_volume(vox, mat, n, d_flat) * 1e6, "table_ml": voxel_volume(vox, mat, n, d) * 1e6, "full_ml": voxel_volume(vox, mat) * 1e6}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--masks", required=True, choices=["gt", "sam"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    r = a.root / a.masks
    files = sorted(r.glob("s0/*/s*.json"))[a.shard::a.nshards]
    for jf in files:
        j = json.loads(jf.read_text())
        if "error" in j:
            continue
        sc = f"{j['set']}_{j['scene']}"
        out = r / "fit" / j["set"] / f"{j['scene']}.json"
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        z = np.load(jf.with_suffix(".lift.npz"))
        xyz, lab = z["xyz"].astype(float), z["lift_label"]
        res = {}
        for it in j["items"]:
            iid = int(it["id"])
            P_all = xyz[lab == iid]
            rows = []
            for vf in sorted((r / "views").glob(f"{sc}__i{iid}__f*.npz")):
                if not (r / "sam3d_out" / f"{vf.stem}__pm.npz").exists():
                    continue
                try:
                    row = fit_view(vf, r / "sam3d_out", P_all, dz_of(it), sc, iid, it["name"])
                except Exception:                                                  # noqa: BLE001
                    print("view fail", vf.stem)
                    traceback.print_exc()
                    row = None
                if row:
                    rows.append(row)
            res[str(iid)] = {"views": rows, "dz_mm": 1e3 * dz_of(it), "n_pts": int(len(P_all))}
        out.write_text(json.dumps(res))
        print(sc, {k: len(v["views"]) for k, v in res.items()}, flush=True)


if __name__ == "__main__":
    main()
