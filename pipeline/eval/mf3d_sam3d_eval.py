"""SAM 3D-based volume on MF3D oracle-mask orbit scans vs the GT mesh volume (CPU, thesis env; after mf3d_sam3d_prep + SAM 3D).

    cd pipeline; S3D_SCANS=ROOT/scans python -m eval.mf3d_sam3d_eval --root ROOT --keys-file F --auto RAW_A_ORBIT --out ROOT/rows [--shard K --nshards N]

One ROOT/rows/<key>.json per object. Methods (all whole-object volumes, mL), reusing eval/sam3d_real/improve:
  auto   run_meal --volume auto  (volume_ml of the integrated_v1 A-orbit run)
  a      SAM 3D pm, extent-matched to the fused cloud (baseline_row 'extent_matched'), median over the views
  d      SDF fusion of the extent-scaled pm meshes on the world grid (fusion.method 'pm/ext/fused_sdf')
  f      hull(f10) x LiDAR heightmap (no SAM 3D)
  h      mean(d, f)
  plus raw pose-scale median, per-view a values (for the N-views curve) and plain hull / heightmap numbers.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE / "sam3d_real/improve", HERE / "sam3d_test"):
    sys.path.insert(0, str(p))
sys.path.insert(0, str(HERE / "sam3d_real"))
from baseline import baseline_row                                      # noqa: E402
from analyze_real import icp                                           # noqa: E402
from scale_methods import mesh_init, extent_scales                     # noqa: E402
from scipy import ndimage as ndi                                       # noqa: E402
from scipy.spatial import cKDTree                                      # noqa: E402
import trimesh                                                         # noqa: E402
from common import Frame, Item, fill_voxels, voxel_volume                                        # noqa: E402
import fusion                                                          # noqa: E402


def obb_fill(X, vol, n, d):
    """Box-fill ratio: vol / (horizontal-PCA OBB x height) of points X."""
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)
    xy = np.stack([X @ u2, X @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
    a, b, h = np.ptp(xy @ ax[0]), np.ptp(xy @ ax[1]), np.ptp(X @ n)
    return float(vol / max(a * b * h * 1e6, 1e-9))


def fitted(f, item, b):
    """The midterm fit for one view: SAM 3D pm mesh -> scan world, extent-scaled about its centroid, rigid ICP onto the item's
    fused points, clipped at the support plane, voxel-filled. Returns (clipped volume mL, outer surface above the plane, filled voxel points, ICP residual)."""
    s = f.sam("pm")
    Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
    Qw = f.sam_to_world(Qs, s, b["conv"]); c = Qw.mean(0)
    Vw = (f.sam_to_world(s.mesh.vertices, s, b["conv"]) - c) * b["ext_scale_rel"] + c
    _, Ri, ti, resid = icp((Qw - c) * b["ext_scale_rel"] + c, None, item.P, item.n, item.d)
    mesh = trimesh.Trimesh(Vw @ Ri.T + ti, s.mesh.faces, process=False)
    vox, m = fill_voxels(mesh)
    pitch = vox.pitch[0]
    idx = np.argwhere(m) - 3
    pts = vox.indices_to_points(idx)
    keep = (pts @ item.n + item.d) >= 0
    edge = m & ~ndi.binary_erosion(m)
    surf = vox.indices_to_points(np.argwhere(edge) - 3)
    surf = surf[(surf @ item.n + item.d) >= -0.001]
    return voxel_volume(vox, m, item.n, item.d) * 1e6, surf, pts[keep], resid


def shape_metrics(surf, G, H, tau=0.003):
    """Chamfer (mean of both directed means), F@3mm, GT hidden-point distance to the fitted surface (mm)."""
    tR, tG = cKDTree(surf), cKDTree(G)
    dRG, dGR = tG.query(surf)[0], tR.query(G)[0]
    dH = tR.query(H)[0] if len(H) else np.array([np.nan])
    p, r = (dRG < tau).mean(), (dGR < tau).mean()
    return dict(chamfer_mm=1e3 * .5 * (dRG.mean() + dGR.mean()), f3=2 * p * r / max(p + r, 1e-9), hid_mm=1e3 * dH.mean(), hid_med_mm=1e3 * np.median(dH))


def one(key: str, root: Path, auto_raw: Path, fuse: bool = False, gt_dir: Path | None = None) -> dict:
    t0 = time.time()
    gt = json.loads((root / "scans" / key / "gt.json").read_text())
    truth = gt["mesh_vol"] if gt["watertight"] and np.isfinite(gt.get("mesh_vol") or np.nan) else None
    row = dict(key=key, category=gt["category"], watertight=bool(gt["watertight"]), mesh_vol=truth, sheet_vol=gt["vol_gt"],
               extent_cm=gt["extent_cm"])
    truth_ml = truth if truth is not None else gt["vol_gt"]
    ar = json.loads((auto_raw / f"{key}.json").read_text())["result"]
    it0 = ar["items"][0]
    row.update(auto=ar["totals"]["volume_ml"], plane=it0["volume_ml"] if not ar["support"]["carve"]["used"] else None,
               envelope=it0["volume_envelope_ml"], kind=it0["kind"], carve_used=bool(ar["support"]["carve"]["used"]))
    sam_dir = root / "sam3d_out"
    vfs = sorted((root / "views").glob(f"{key}__i1__f*.npz"))
    row["n_views"] = len(vfs)
    frames = [Frame(v.stem.split("__f")[-1], v, sam_dir) for v in vfs if (sam_dir / f"{v.stem}__pm.npz").exists()]
    row["n_sam"] = len(frames)
    if len(frames) < 1:
        row["error"] = "no SAM 3D output"
        return row
    d0 = frames[0].d
    n, d = d0["plane_n"].astype(float), float(d0["plane_d"])
    lz = np.load(root / "scans" / key / "lift.npz")
    P = lz["xyz"][lz["lift_label"] == 1].astype(float)
    P = P[(P @ n + d) > 0.002]
    P = P[np.linalg.norm(P - np.median(P, 0), axis=1) < max(0.15, 0.6 * max(gt["extent_cm"]) / 100)]   # 15 cm in the real eval; large items (pizza, cake) are wider
    item = Item(key, "i1", truth_ml, None, n, d, P, frames)
    for f in frames:
        f.item = item
    per = {}
    for f in frames:
        r = baseline_row(f, item, "pm")
        if r:
            per[f.id] = r
    row["per_view_ext"] = {k: v["extent_matched"] for k, v in per.items()}
    row["per_view_raw"] = {k: v["raw"] for k, v in per.items()}
    row["ext_scale_med"] = float(np.median([v["ext_scale_rel"] for v in per.values()]))
    row["a"] = float(np.median(list(row["per_view_ext"].values())))
    row["a_raw"] = float(np.median(list(row["per_view_raw"].values())))
    ext3 = []                                                            # ext3 = extent of 2 horizontal axes + height (scale_methods)
    for f in frames:
        Qw, s0, lv = mesh_init(f, item, "pm")
        ext3.append(lv * (s0 * extent_scales(item, Qw)["ext3"]) ** 3)
    row["ext3"] = float(np.median(ext3))
    clip, sh, fills = [], [], []
    G = H = None
    if gt_dir is not None and (gt_dir / f"{key}.npz").exists():
        z = np.load(gt_dir / f"{key}.npz"); G, H = z["surf"].astype(float), z["surf"][z["hidden"]].astype(float)
        row["gt_fill"] = obb_fill(G, truth_ml, n, d); row["n_hidden"] = int(len(H))
    for f in frames:
        try:
            v, surf, pts, resid = fitted(f, item, per[f.id])
            clip.append(v); fills.append(obb_fill(pts, v, n, d))
            if G is not None:
                sh.append(shape_metrics(surf, G, H))
        except Exception:                                                # noqa: BLE001
            row.setdefault("fit_errors", []).append(traceback.format_exc()[-300:])
    if clip:
        row["a_clip"] = float(np.median(clip)); row["fit_fill"] = float(np.median(fills))
    for k in (sh[0] if sh else {}):
        row[f"shape_{k}"] = float(np.nanmedian([x[k] for x in sh]))
    row["sam_sec_med"] = float(np.median([f.sam("pm").sec for f in frames]))
    if not fuse:                                                         # top1: one overhead frame, no multi-view fusion / hull
        row.update(truth=truth_ml, seconds=round(time.time() - t0, 1))
        return row
    try:
        fr = fusion.method(item)
        row["d"] = fr["pm/ext/fused_sdf"]
        row["d_vote50"] = fr["pm/ext/fused_vote50"]
        row["f"] = fr["hull_f10_x_heightmap"]
        row["hull_k2"] = fr["hull/k2_d2"]
        row["hull_f10"] = fr["hull/f10_d2"]
        row["heightmap"] = fr["heightmap/lidar"]
        row["h"] = (row["d"] + row["f"]) / 2
    except Exception:                                                    # noqa: BLE001
        row["fusion_error"] = traceback.format_exc()[-800:]
    row["truth"] = truth_ml
    row["seconds"] = round(time.time() - t0, 1)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--keys-file", type=Path, required=True)
    ap.add_argument("--auto", type=Path, required=True, help="raw/A/orbit dir of the run_meal --volume auto A run")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fusion", action="store_true", help="also d / f / h (SDF fusion, hull x heightmap; mixes SAM 3D volume back in, off by default)")
    ap.add_argument("--gt", type=Path, default=None, help="dir of mf3d_sam3d_gt npz (GT surface + hidden points) for the shape metrics")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    keys = [k.strip() for k in a.keys_file.read_text().splitlines() if k.strip()]
    for i, key in enumerate(keys):
        dst = a.out / f"{key}.json"
        if i % a.nshards != a.shard or dst.exists() or not (a.root / "views" / f"{key}.done").exists():
            continue
        if (a.root / "views" / f"{key}.done").read_text() != "ok":
            continue
        try:
            row = one(key, a.root, a.auto, a.fusion, a.gt)
        except Exception:                                                # noqa: BLE001
            row = dict(key=key, error=traceback.format_exc()[-1200:])
        dst.write_text(json.dumps(row, default=float))
        print(key, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in row.items() if k in ("truth", "auto", "a", "d", "f", "h", "error", "seconds")}, flush=True)


if __name__ == "__main__":
    main()
