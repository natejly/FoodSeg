"""Per-item volume + lift confusion on touching multi-item scans (eval.mf3d_touch_scan), GT masks in.

    python -m eval.lift_touch_eval run SCANS RES [--volume plane|auto] [--shard K --nshards N] [--view-root DIR]
    python -m eval.lift_touch_eval report RES [RES2 ...]            # tables, one column set per RES

run: foodscan.run_meal.run with the GT masks (names from instances.json) on a symlink view of each scan; per GT item:
reported volume (volume_ml, envelope), mesh volume, and the point-level confusion of the saved lift (lift.npz labels vs the
nearest GT surface point, fused points >= 3 mm above the plane): share of the item's points that got another item / background,
and share of the item's label that is foreign. Items merged away by merge_contiguous are scored on the merged item.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

import numpy as np


def register_gt(gt_xyz: np.ndarray, fused: np.ndarray, iters: int = 30, trim: float = 0.7) -> np.ndarray:
    """GT surface points -> the fused cloud's frame (drifting poses make the two differ by ~1 cm): one trimmed rigid ICP, GT -> fused."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(0)
    src = gt_xyz[rng.permutation(len(gt_xyz))[:20000]].astype(float)
    dst = fused[rng.permutation(len(fused))[:60000]].astype(float)
    tree = cKDTree(dst)
    R, t = np.eye(3), np.zeros(3)
    for _ in range(iters):
        x = src @ R.T + t
        d, j = tree.query(x)
        k = d <= np.quantile(d, trim)
        a, b = x[k], dst[j[k]]
        ma, mb = a.mean(0), b.mean(0)
        u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
        dR = vt.T @ u.T
        if np.linalg.det(dR) < 0:
            vt[-1] *= -1
            dR = vt.T @ u.T
        R, t = dR @ R, dR @ (t - ma) + mb
    return gt_xyz @ R.T + t


def confusion(scan: Path, n_items: int, up=np.array([0.0, 1.0, 0.0])) -> dict:
    from scipy.spatial import cKDTree
    lz = np.load(scan / "lift.npz")
    g = np.load(scan / "gt/points.npz")
    xyz, lab = lz["xyz"], lz["lift_label"]
    d, j = cKDTree(register_gt(g["xyz"], xyz)).query(xyz)
    gl = np.where(d < 0.006, g["label"][j], 0)
    h = xyz @ up - np.percentile(xyz @ up, 5)
    keep = h > 0.003
    out = {}
    for k in range(1, n_items + 1):
        m = keep & (gl == k)
        mp = keep & (lab == k)
        out[k] = {"n_gt_pts": int(m.sum()), "recall": float((lab[m] == k).mean()) if m.any() else None,
                  "lost_to": {int(o): float((lab[m] == o).mean()) for o in range(0, n_items + 1) if o != k and (lab[m] == o).any()},
                  "precision": float((gl[mp] == k).mean()) if mp.any() else None}
    return out


def oracle_lift(gt_points: Path):
    """lift_for_meal stand-in: every fused point takes the label of the nearest GT surface point (< 6 mm), else 0."""
    from scipy.spatial import cKDTree

    from foodscan.labels import LiftResult
    g = np.load(gt_points)

    def fake(scan, masks, points, normals=None, meta=None, save_to=None, **kw):
        d, j = cKDTree(register_gt(g["xyz"], points)).query(points)
        lab = np.where(d < 0.006, g["label"][j], 0).astype(np.int32)
        one = np.ones(len(points))
        res = LiftResult(lab, one.astype(np.float32), one.astype(np.int16), one.astype(np.uint8), np.zeros((len(points), 1), np.float32),
                         np.array([0]), {}, {"n_frames": 0})
        if save_to is not None:
            res.save(save_to, points=points, normals=normals, meta=meta)
        return res
    return fake


def run_scan(scan: Path, view: Path, volume: str, oracle: bool = False) -> dict:
    from eval.mf3d_e2e_run import make_view
    import foodscan.run_meal as RM
    from foodscan.run_meal import run
    if oracle:
        RM.lift_for_meal = oracle_lift(scan / "gt/points.npz")
    gt = json.loads((scan / "gt.json").read_text())
    v = make_view(scan, view)
    names = [i["name"] for i in gt["items"]]
    r = run(v, masks_dir=scan / "gt/masks", names=names, nutrition=False, poses="arkit", volume=volume, pose_refine=False, support_local=False, dish_surface="off", fuse_stride=2, fuse_min_conf=2)
    merged = {int(k): int(x) for k, x in r["support"].get("merge", {}).get("merged", {}).items()}
    its = {it["id"]: it for it in r["items"]}
    conf = confusion(v, len(gt["items"])) if (scan / "gt/points.npz").exists() else {i["id"]: {} for i in gt["items"]}
    rows = []
    for gi in gt["items"]:
        k = gi["id"]
        it = its.get(merged.get(k, k))
        rows.append({**gi, "pred_id": merged.get(k, k), "merged": k in merged or k in merged.values(),
                     "vol_ml": it["volume_ml"] if it else 0.0, "env_ml": it["volume_envelope_ml"] if it else 0.0,
                     "mass_g": (it.get("mass_g") or 0.0) if it else 0.0, **conf[k]})
    return {"key": gt["key"], "same_name": gt["same_name"], "items": rows, "n_pred_items": len(r["items"]),
            "total_vol_ml": r["totals"]["volume_ml"], "total_env_ml": r["totals"]["volume_envelope_ml"],
            "total_mass_g": r["totals"]["mass_g"], "gt_total_ml": sum(i["mesh_vol_ml"] for i in gt["items"]),
            "merge": r["support"].get("merge")}


def label_effect(d: Path, oracle: Path) -> str:
    """Volume error attributable to the labels: sum |vol - vol with oracle labels| / sum oracle vol, per group (same scans, same items)."""
    A = {p.stem: json.loads(p.read_text()) for p in (d / "raw").glob("*.json")}
    B = {p.stem: json.loads(p.read_text()) for p in (oracle / "raw").glob("*.json")}
    acc: dict[str, list] = {"touching": [[], []], "isolated": [[], []]}
    for k in A.keys() & B.keys():
        if "error" in A[k] or "error" in B[k]:
            continue
        for a, b in zip(A[k]["items"], B[k]["items"]):
            g = acc["touching" if a["touching"] else "isolated"]
            g[0].append(a["vol_ml"] - b["vol_ml"])
            g[1].append(b["vol_ml"])
    return " | ".join(f"{n}: label-attributable |dV| = {100 * np.abs(v[0]).sum() / max(np.sum(v[1]), 1e-9):.1f} % of oracle volume, signed {100 * np.sum(v[0]) / max(np.sum(v[1]), 1e-9):+.1f} % (n={len(v[0])})"
                      for n, v in acc.items())


def report(dirs: list[Path], oracle: Path | None = None) -> str:
    out = []
    for d in dirs:
        R = [json.loads(p.read_text()) for p in sorted((d / "raw").glob("*.json"))]
        R = [r for r in R if "error" not in r]
        rows = []
        for r in R:       # items merged into one predicted item (merge_contiguous) are scored as a group: summed volume vs summed mesh volume
            grp: dict[int, list] = {}
            for i in r["items"]:
                grp.setdefault(i["pred_id"], []).append(i)
            for g in grp.values():
                rows.append(({**g[0], "mesh_vol_ml": sum(x["mesh_vol_ml"] for x in g), "touching": any(x["touching"] for x in g),
                              "n_group": len(g), "merged": len(g) > 1}, r))

        def stat(sel, field="vol_ml"):
            e = np.array([100 * (i[field] - i["mesh_vol_ml"]) / i["mesh_vol_ml"] for i, r in rows if sel(i, r)])
            return (f"{len(e)} | {np.median(np.abs(e)):.1f} / {np.abs(e).mean():.1f} | {np.median(e):+.1f} / {e.mean():+.1f}" if len(e) else "0 | - | -")
        out.append(f"### {d.name}  ({len(R)} scans)\n\n| group | n items | APE % med / mean | signed bias % med / mean |\n|---|---|---|---|")
        for nm, sel in (("touching, different names", lambda i, r: i["touching"] and not r["same_name"]),
                        ("touching, same name", lambda i, r: i["touching"] and r["same_name"]),
                        ("isolated", lambda i, r: not i["touching"]), ("all", lambda i, r: True)):
            out.append(f"| {nm} (volume_ml) | {stat(sel)} |")
        out.append(f"| touching (envelope) | {stat(lambda i, r: i['touching'], 'env_ml')} |")
        tot = np.array([100 * (r["total_vol_ml"] - r["gt_total_ml"]) / r["gt_total_ml"] for r in R])
        out.append(f"\nMeal total volume_ml vs sum of mesh volumes: median bias {np.median(tot):+.1f} %, mean {tot.mean():+.1f} %, "
                   f"median |err| {np.median(np.abs(tot)):.1f} %, scans {len(R)}")
        rec = [(i["recall"], i["touching"]) for i, r in rows if i.get("recall") is not None]
        lost = [sum(i["lost_to"].get(str(o), i["lost_to"].get(o, 0)) for o in range(1, 4)) for i, r in rows if i.get("recall") is not None]
        out.append(f"Lift point recall (fused pts of the item labelled as it): touching {np.mean([x for x, t in rec if t]):.3f}, isolated "
                   f"{np.mean([x for x, t in rec if not t]):.3f}; share lost to ANOTHER item: touching "
                   f"{np.mean([l for l, (x, t) in zip(lost, rec) if t]):.3f}, isolated {np.mean([l for l, (x, t) in zip(lost, rec) if not t]):.3f}")
        if oracle is not None:
            out.append(label_effect(d, oracle))
        out.append(f"Item groups collapsed by merge_contiguous: {sum(1 for i, r in rows if i['merged'])}; scans with fewer predicted items than GT: "
                   f"{sum(1 for r in R if r['n_pred_items'] < len(r['items']))}\n")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--volume", default="plane")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--view-root", type=Path, default=None)
    ap.add_argument("--keys", default="")
    ap.add_argument("--oracle-dir", type=Path, default=None, help="report: RES dir of the --oracle run for the label-attributable error")
    ap.add_argument("--oracle", action="store_true", help="GT point labels instead of the lift (upper bound for any lift fix)")
    args = ap.parse_args()
    if args.cmd == "report":
        print(report(args.paths, args.oracle_dir))
        return
    scans, res = args.paths
    keys = sorted(p.parent.name for p in (scans / "orbit").glob("*/gt.json"))
    if args.keys:
        keys = [k for k in keys if k in args.keys.split(",")]
    (res / "raw").mkdir(parents=True, exist_ok=True)
    vroot = args.view_root or res / "views"
    for n, k in enumerate(keys):
        dst = res / "raw" / f"{k}.json"
        if n % args.nshards != args.shard or dst.exists():
            continue
        try:
            out = run_scan(scans / "orbit" / k, vroot / k, args.volume, args.oracle)
        except Exception as e:                      # noqa: BLE001
            out = {"key": k, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        dst.write_text(json.dumps(out, default=float))
        print(k, "ERR " + out["error"] if "error" in out else "ok", flush=True)


if __name__ == "__main__":
    main()
