"""Feature extraction on SINGLE-ITEM scans (MF3D / NV-3D e2e orbit scans), same code path as eval.synthlearn_extract.

The synth harness (posecorr_split_run.run_scene) needs a rendered synth scene (gt/points.npz, clean depth, GT dish container).  This wrapper does the
same steps for a scan that has only gt/masks: fuse (voxel 1.5 mm, stride 1, conf >= 1) -> fit_support_plane_info (up +Y) -> stock lift on the masks ->
items (>= 50 points above the support) -> the harness chain P.shipped (carvefix + synthstack hooks) -> synth_learn.features.extract_scene.
Oracles: GT masks + names (instances.json), masks resized to 960x720 like the harness; the support is the FITTED TABLE PLANE (no GT dish: `prep.gt_support`
and `stack_fracs` are patched to a flat support / {}), so sup_gt_* columns are 0 and support_gt grid channel is 0; the amodal model is applied as in the
harness (adds ~0 on isolated items).  GT volume (lbl_gt_ml) = mesh_vol (MF3D, watertight non-bowl) / vol_gt (NV-3D, truth_src != ref).
Extra columns: chk_runmeal_new_ml / chk_runmeal_legacy_ml = frozen foodscan.run_meal (mode A of eval.mf3d_e2e_run: all views + shell model + hidden frac,
resp. --carve-legacy), the numbers behind 3.18 % / 1.98 % (resp. 4.86 % / 4.38 %).  v_geo_ml = v_r2_ml - hidden_frac_excess_ml = the default estimate in this path.

    python -m eval.synthlearn_single_extract --kind mf3d|nv --scans .../e2e_scans/orbit --out FEATS --work WORK --ckpt amodal.pt [--keys FILE] [--shard K --nshards N]
    python -m eval.synthlearn_single_extract --merge FEATS
Scene ids are 's_<key>' (eval.synthlearn_extract.merge globs s*.csv).  Restartable: a scene whose csv exists is skipped.  Never writes into the scans.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

UP = np.array([0.0, 1.0, 0.0])
RM_NEW = dict(volume="auto", carve_view_stride=1, carve_shell_model=True, carve_hidden_model="frac")      # == new run_meal default (HULL_EXCESS AC + frac)
RM_LEGACY = dict(volume="auto", carve_view_stride=2)                                                      # == --carve-legacy (4.86 / 4.38)


class FlatSupport:
    """The fitted table plane as a container.Support stand-in (what run_meal uses without a container)."""

    def __init__(self, plane):
        self.plane = plane

    def height_at(self, pts):
        return np.zeros(len(np.atleast_2d(pts)))

    def relative_height(self, pts):
        return self.plane.height(pts)

    def points_above(self, pts, min_height=0.002, max_height=0.25):
        h = self.plane.height(pts)
        return pts[(h > min_height) & (h < max_height)]

    def mesh_prism_volume(self, sub):
        from foodscan.volume import mesh_prism_volume
        return mesh_prism_volume(sub, self.plane)


def gt_of(kind: str, g: dict):
    """(volume mL or None, include?) per the earlier benchmark: MF3D watertight non-bowl mesh volume, NV-3D clean (truth_src != ref) vol_gt."""
    if kind == "mf3d":
        ok = (not g.get("bowl")) and bool(g.get("watertight"))
        return (g.get("mesh_vol") if ok else None), ok
    ok = g.get("truth_src") != "ref"
    return (g.get("vol_gt") if ok else None), ok


def prepare(scan: Path, masks_dir: Path, work: Path, key: str, gt_ml, source: str, category=None) -> tuple[Path, Path]:
    """-> (cl, sd): harness-style scene dir (symlinks + masks resized to the RGB size) and a synthetic harness gt.json dir (gt_ml None = no label)."""
    cl, sd = work / "scans" / f"s_{key}", work / "sd" / f"s_{key}"
    shutil.rmtree(cl, ignore_errors=True)
    (cl / "masks").mkdir(parents=True)
    sd.mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if (scan / sub).exists():
            os.symlink((scan / sub).resolve(), cl / sub)
    for f in ("frames.jsonl", "meta.json"):
        shutil.copy(scan / f, cl / f)
    f0 = json.loads((scan / "frames.jsonl").read_text().splitlines()[0])
    for p in masks_dir.glob("*.png"):
        Image.open(p).resize((f0["imageWidth"], f0["imageHeight"]), Image.NEAREST).save(cl / "masks" / p.name)      # harness: 960x720
    inst = json.loads((masks_dir / "instances.json").read_text())
    (cl / "masks/instances.json").write_text(json.dumps(inst))
    items = [{"id": int(i), "name": v["name"], "volume_ml": gt_ml, "volume_envelope_ml": None, "source": source, "asset_id": key,
              "category": category, "off_container": False} for i, v in inst.items()]
    for d in (sd, cl):
        (d / "gt.json").write_text(json.dumps({"items": items, "container": {}}))
    return cl, sd


def harness_res(cl: Path) -> dict:
    """The gt_run steps that matter (stock lift on the masks, plane, items with envelope volume); writes cl/lift.npz."""
    from foodscan.fuse import fuse
    from foodscan.labels import estimate_normals, lift_for_meal
    from foodscan.loader import Scan
    from foodscan.segment import load_masks
    from foodscan.volume import crop_mesh_by_label, fit_support_plane_info, label_mesh_vertices
    scan = Scan(cl, poses="arkit")
    mesh, pcd = fuse(scan, voxel=0.0015, stride=1, min_conf=1)
    pts = np.asarray(pcd.points)
    plane, _ = fit_support_plane_info(pts, up_hint=UP)
    masks, meta = load_masks(cl)
    lab = np.asarray(lift_for_meal(scan, masks, pts, normals=estimate_normals(pts), meta=meta, repair=True, weighting="cos").lift_label, np.int32)
    np.savez_compressed(cl / "lift.npz", xyz=pts, lift_label=lab)
    food = np.where(lab >= 252, 0, lab)
    sup = FlatSupport(plane)
    vl = label_mesh_vertices(mesh, pts, food, radius=0.003)
    items, dropped = [], []
    for i in sorted(set(food[food > 0].tolist())):
        ip = sup.points_above(pts[food == i], min_height=0.001)
        if len(ip) < 50:
            dropped.append({"id": i, "n_points": int(len(ip))})
            continue
        sub, crop = crop_mesh_by_label(mesh, vl, i, ip)
        items.append({"id": i, "name": meta.get(i, {}).get("name", f"item_{i}"), "n_points": int(len(ip)), "crop": crop["crop"],
                      "volume_envelope_ml": float(sup.mesh_prism_volume(sub))})
    return {"scan": cl.name, "plane_normal": plane.normal.tolist(), "plane_d": float(plane.d), "reg_R": None, "reg_t": None, "dropped_items": dropped, "items": items}


def install(amodal_ckpt: Path) -> None:
    """Harness hooks (carvefix + synthstack + features) with the flat support instead of the GT dish."""
    from eval import posecorr_split_run as P
    from eval import sam3d_synth_prep as prep
    from eval import synthlearn_extract as X
    from eval import synthstack_run as S
    X._install_hook()
    S._MODEL["ckpt"] = amodal_ckpt
    prep.gt_support = lambda sd, plane, reg: FlatSupport(plane)
    P.stack_fracs = lambda *a, **k: {}


def runmeal_check(scan: Path, work: Path, key: str) -> dict:
    """The frozen run_meal numbers (mode A: GT masks, arkit poses, nutrition off) for the geometric-default check."""
    from eval.mf3d_e2e_run import make_view, oracle_name
    from foodscan.run_meal import run
    g = json.loads((scan / "gt.json").read_text())
    out = {}
    for tag, kw in (("new", RM_NEW), ("legacy", RM_LEGACY)):
        view = make_view(scan, work / "views" / tag / key)
        r = run(view, masks_dir=scan / "gt/masks", names=[oracle_name(g)], nutrition=False, poses="arkit", **kw)
        its = [i for i in r.get("items", []) if i.get("volume_envelope_ml", 0) > 0]
        out[f"chk_runmeal_{tag}_ml"] = float(sum(i["volume_ml"] for i in its)) if its else None
        shutil.rmtree(work / "views" / tag / key, ignore_errors=True)
    return out


def add_geo(rows: list) -> None:
    """v_geo_ml = the run_meal-default estimate of this path: shell-model carve minus the hidden-frac excess (plane fallback when the carve gate declined)."""
    for r in rows:
        if r.get("harness_ok"):
            x = r.get("hidden_frac_excess_ml")
            r["v_geo_ml"] = r["v_r2_ml"] - (x if (r.get("carve_used") and x is not None and x == x) else 0.0)


def extract_one(scan: Path, work: Path, key: str, kind: str, rm_check: bool = True):
    from eval import posecorr_split_run as P
    from eval import synthlearn_extract as X
    g = json.loads((scan / "gt.json").read_text())
    gt_ml, _ = gt_of(kind, g)
    cl, sd = prepare(scan, scan / "gt/masks", work, key, gt_ml, f"{kind}_single", g.get("category"))
    X._HOLD["split"] = f"single_{kind}"
    res = harness_res(cl)
    P.shipped(cl, sd, res)
    rows, grids = X._HOLD["rows"], X._HOLD["grids"]
    chk = runmeal_check(scan, work, key) if rm_check else {}
    extra = {"lbl_key": key, "lbl_truth_src": g.get("truth_src"), "lbl_watertight": int(bool(g.get("watertight"))), "lbl_bowl": int(bool(g.get("bowl"))),
             "lbl_vol_gt_sheet": g.get("vol_gt"), "lbl_mesh_vol": g.get("mesh_vol"), "lbl_category": g.get("category")}
    for r in rows:
        r.update(extra)
        if r.get("harness_ok"):
            r.update(chk)
    add_geo(rows)
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(sd, ignore_errors=True)
    return rows, grids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", type=Path)
    ap.add_argument("--kind", choices=["mf3d", "nv"])
    ap.add_argument("--scans", type=Path, help=".../e2e_scans/orbit")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--work", type=Path)
    ap.add_argument("--ckpt", type=Path, help="frozen amodal U-Net (harness hook)")
    ap.add_argument("--keys", help="comma-separated key file (MF3D held-out 63)")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-runmeal-check", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    from eval import synthlearn_extract as X
    if a.merge:
        return X.merge(a.merge)
    keys = sorted(p.parent.name for p in a.scans.glob("*/gt.json"))
    if a.keys:
        want = set(Path(a.keys).read_text().strip().split(","))
        keys = [k for k in keys if k in want]
    if a.only:
        keys = [k for k in keys if k in set(a.only)]
    keys = [k for k in keys if gt_of(a.kind, json.loads((a.scans / k / "gt.json").read_text()))[1]]
    print(len(keys), "scans after the benchmark filter", flush=True)
    keys = [k for i, k in enumerate(keys) if i % a.nshards == a.shard]
    install(a.ckpt)
    a.out.mkdir(parents=True, exist_ok=True)
    a.work.mkdir(parents=True, exist_ok=True)
    for k in keys:
        if (a.out / f"s_{k}.csv").exists():
            continue
        t = time.time()
        try:
            rows, grids = extract_one(a.scans / k, a.work, k, a.kind, not a.no_runmeal_check)
            X.write_scene(a.out, f"s_{k}", rows, grids)
            print("ok", k, f"{time.time() - t:.0f}s", len(rows), "items", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", k, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
