"""s3dfit_ceil_run: the cluster runner of stage 1a of track MAIN/s3dfit (docs/S3D_FIT.md 0.12): the oracle ceilings and the extent diagnostics.

    python -u -m eval.s3dfit_ceil_run ceil --cells CELLS_T0.tsv --stock $S/s3deasy/stock --views $S/s3deasy/views --sam3d $S/s3deasy/sam3d_out --out $S/s3dfit/ceil --cache $S/s3dfit/solidcache [--scenes a,b] [--shard i/n]
    python -u -m eval.s3dfit_ceil_run diag --cells results/s3dfit/inputs/cells_stock_T6.tsv --stock $S/s3dfit/stock --out $S/s3dfit/diag6 [--scenes a,b] [--shard i/n]

`ceil` (T0): the unit of work is a group (scene, mask source); the cells are the GT-mask cells at rungs B and NP and the chain's-mask cells at rung B (rung P is not run), both sensors.  Per group: (1) the truth of the scene
(`s3dfit_data.true_shape`: the solid of the budget) and the oracle alignment of each of the group's SAM 3D meshes to it, in the true frame (`s3dfit_ceil.align_oracle`, 9 starts, ICP + IoU polish, the 8-parameter
read-out), written to `<out>/align/<masks>/<scene>.json`; (2) per cell the compositions of the true shape and of every aligned mesh (V_close, V_tight, V_mesh, `s3dfit_ceil.compositions`), the identity checks
(M = all of space, M = empty), the extent diagnostics, written to `<out>/cells/<celltag>/<scene>.json`.  `diag`: the extent diagnostics of every cell of a cells file (any capture; the item is the true item), written to
`<out>/diag/<celltag>/<scene>.json`.  Every phase runs inside `eval.s3dfit_leak.LeakGuard`: an oracle cell opens `gt/points.npz` and `gt.json` of its scene and nothing else of the truth set; the receipt is stored
in the JSON.  Only DEV cells are accepted; the sealed block s996000-s997999 and any non-DEV cell stop the run.  A finished output is skipped, so a job can be re-submitted.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from eval import s3deasy_fit as F
from eval import s3deasy_oext as O
from eval import s3dfit_ceil as C
from eval import s3dfit_data as D
from eval import s3dfit_leak as L

FORBIDDEN = range(996000, 998000)
YAWS = (0, 90, 180, 270)
PARAMS = {"n_icp": 40, "n_top": 3, "maxfev": 600, "with8": True}
RUNGS_OF = {"gt": ("B", "NP"), "sam": ("B",)}


def check_cell(c: dict, captures=("T0", "T6")) -> None:
    n = int(c["scene"].lstrip("s")) if c["scene"].lstrip("s").isdigit() else None
    if n is not None and n in FORBIDDEN:
        raise PermissionError(f"scene {c['scene']} belongs to the sealed block s996000-s997999")
    if c["split"] != "DEV":
        raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a DEV cell ({c['split']}): this track never runs a TEST cell")
    if c["masks"] not in ("gt", "sam") or c["capture"] not in captures:
        raise ValueError(f"unexpected cell {c['celltag']}: masks {c['masks']}, capture {c['capture']}")


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, default=float))
    os.replace(tmp, path)


def groups_of(cells: list[dict]) -> list[list[dict]]:
    g: dict = {}
    for c in cells:
        g.setdefault((c["scene"], c["masks"]), []).append(c)
    return [sorted(v, key=lambda c: c["celltag"]) for _, v in sorted(g.items())]


def t0_cells(cells: list[dict]) -> list[dict]:
    """The cells of stage 1a at T0: GT masks at rungs B and NP, the chain's masks at rung B (rung P is not run)."""
    return [c for c in cells if c["capture"] == "T0" and c["rung"] in RUNGS_OF[c["masks"]]]


# ------------------------------------------------------------------------------------------------------------------------------ the starts
def horizontal_axis(n: np.ndarray) -> np.ndarray:
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
    return u2 / np.linalg.norm(u2)


def make_starts(pl: D.Placed, n: np.ndarray, R: np.ndarray, t: np.ndarray) -> list:
    """The 9 starts (run frame -> true frame): E0 turned about the vertical (plane normal n) through its centroid by yaw 0 / 90 / 180 / 270 degrees, upright and upside down (180 degrees about a horizontal axis), and E0i
    (8 starts when the ICP onto P failed)."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    u2 = horizontal_axis(n)
    c = pl.A_e0 @ pl.ms.centroid + pl.b_e0
    out = []
    for flip in (False, True):
        for yaw in YAWS:
            Rk = Rotation.from_rotvec(n * np.radians(yaw)).as_matrix()
            if flip:
                Rk = Rk @ Rotation.from_rotvec(u2 * np.pi).as_matrix()
            A, b = Rk @ pl.A_e0, c + Rk @ (pl.b_e0 - c)
            out.append((f"e0_yaw{yaw}_{'down' if flip else 'up'}", R @ A, R @ b + t))
    if pl.icp_ok:                                                                                 # E0i exists only when the ICP onto P ran (it fails on some thin items)
        out.append(("e0i", R @ pl.A_e0i, R @ pl.b_e0i + t))
    return out


def mesh_record(pl: D.Placed) -> dict:
    import trimesh
    ms = pl.ms
    return {"F": ms.F, "c0": ms.c0, "pitch": ms.pitch, "vol_local_m3": ms.vol_local_m3, "centroid": ms.centroid,
            "Qloc": np.asarray(trimesh.sample.sample_surface(pl.mesh, D.N_MESH_ICP, seed=0)[0]), "Qchamfer": np.asarray(trimesh.sample.sample_surface(pl.mesh, D.N_MESH_CH, seed=1)[0])}


# ------------------------------------------------------------------------------------------------------------------------------ phase 1: the oracle alignment of a group's meshes
def place_record(pl: D.Placed, R: np.ndarray, t: np.ndarray, n_run: np.ndarray) -> dict:
    """The midterm placements E0 and E0i of a mesh as affine maps local -> TRUE frame (the run's registration (R, t) applied: x_true = R x_run + t), the run's item-plane normal in the true frame (`up`), and the
    extent scale / convention / ICP residual of that run (docs/S3D_FIT.md 0.12.1)."""
    n = np.asarray(n_run, float) / np.linalg.norm(n_run)
    return {"e0": {"A": (R @ pl.A_e0).tolist(), "b": (R @ pl.b_e0 + t).tolist()}, "e0i": {"A": (R @ pl.A_e0i).tolist(), "b": (R @ pl.b_e0i + t).tolist()}, "up": (R @ n).tolist(),
            "ext_scale_rel": pl.ext_scale_rel, "conv": pl.conv, "e0i_resid_mm": pl.resid_mm, "icp_ok": pl.icp_ok}


def align_group(scene: str, masks: str, iid: int, scan_dir: Path, g: list[dict], a, params: dict, true: D.TrueShape, cache: D.SolidCache) -> dict:
    """The oracle alignment of every mesh of the group (scene, masks) in the true frame; the start placements come from the (ip, B) cell of the group.  The midterm placements of every sensor's (B) run are saved
    per mesh next to the oracle placements (0.12.1)."""
    ip_cell = next(c for c in g if c["sensor"] == "ip" and c["rung"] == "B")
    cell = D.load_cell(a.stock, ip_cell["celltag"], scene, iid)
    R, t, info = registered(scan_dir, "B", cell.dirs["run1"], cell.run1["n"], cell.run1["d"])
    vfiles = D.view_files(a.views, masks, scene, iid)
    frames = F.make_frames(vfiles, Path(a.sam3d), cell.run1)
    others = {}
    for c in g:
        if c["rung"] == "B" and c["sensor"] != "ip":
            cx = D.load_cell(a.stock, c["celltag"], scene, iid)
            Rx, tx, ix = registered(scan_dir, "B", cx.dirs["run1"], cx.run1["n"], cx.run1["d"])
            others[c["sensor"]] = (cx, Rx, tx, ix, {f.id: f for f in F.make_frames(vfiles, Path(a.sam3d), cx.run1)})
    target = true.align_target()
    views: dict = {}
    for f in frames:
        t0 = time.time()
        try:
            pl = D.midterm_placement(f, cell.item, cache)
            if pl is None:
                views[f.id] = {"error": "no mesh or non-finite volume"}
                continue
            res = C.align_oracle(mesh_record(pl), target, make_starts(pl, cell.item.n, R, t), n_icp=params["n_icp"], n_top=params["n_top"], maxfev=params["maxfev"], with8=params["with8"])
            res.update(frame=f.id, mesh_key=cache.key(f.sam("pm").verts.astype(float), f.sam("pm").faces), conv=pl.conv, ext_scale_rel=pl.ext_scale_rel, e0i_resid_mm=pl.resid_mm, c_local=pl.ms.centroid.tolist(), icp_ok=pl.icp_ok)
            place = {"ip": place_record(pl, R, t, cell.item.n)}
            for sensor, (cx, Rx, tx, ix, fx) in others.items():                                  # a failure of another sensor's placement never discards the oracle alignment
                try:
                    plx = D.midterm_placement(fx[f.id], cx.item, cache)
                    place[sensor] = place_record(plx, Rx, tx, cx.item.n) if plx is not None else {"error": "no mesh"}
                except Exception as e:                                                           # noqa: BLE001
                    place[sensor] = {"error": repr(e)[:200]}
            res["placements"] = place
            res["seconds"] = round(time.time() - t0, 1)
            views[f.id] = res
        except Exception as e:                                                                   # noqa: BLE001
            views[f.id] = {"error": repr(e)[:300], "tb": traceback.format_exc()[-600:]}
        finally:
            F._release(f)
            for sensor, (cx, Rx, tx, ix, fx) in others.items():
                F._release(fx[f.id])
    return {"scene": scene, "masks": masks, "iid": int(iid), "n_views": len(frames), "n_aligned": sum(1 for v in views.values() if "iou" in v), "views": views,
            "true": {"gt_id": true.gt_id, "volume_ml": true.volume_ml, "grid_ml": true.grid_ml(), "cal": true.cal, "n_surface": int(len(true.pts))},
            "start_frame": {"celltag": ip_cell["celltag"], **info}, "registrations": {"ip": info, **{sn: v[3] for sn, v in others.items()}}}


# ------------------------------------------------------------------------------------------------------------------------------ phase 2: one cell
_REG: dict = {}


def registered(scan_dir: Path, rung: str, run_dir: str, n, d):
    """`s3dfit_data.registration` of a run, once per (scene, rung, run directory) in this process."""
    k = (str(scan_dir), rung, str(run_dir))
    if k not in _REG:
        _REG[k] = D.registration(scan_dir, rung, D.run_cloud(run_dir), n, d)
    return _REG[k]


def extent_of_cell(cell: D.Cell, true: D.TrueShape, scan_dir: Path, rung: str) -> dict:
    """The extent diagnostics of the cell in the frame of run1 (the frame of S_ext): P = the item points of run1, the true samples registered into run1's frame."""
    run = cell.run1
    R, t, info = registered(scan_dir, rung, cell.dirs["run1"], run["n"], run["d"])
    Qrun = (true.pts - t) @ R
    Pall = run["xyz"][run["lab"] == int(cell.iid)].astype(float)
    out = C.extent_diag(cell.item.P, cell.item.n, cell.item.d, Qrun, Pall, D.camera_centres(run))
    out.update(n_P=int(len(cell.item.P)), n_Pall=int(len(Pall)), registration=info)
    return out


def comps_of(surv: C.Survivors, shape, carve: dict, hid: float) -> dict:
    return C.compositions(surv, shape, float(carve["v_carve"]), hid, carve["item"].n, carve["item"].d)


def cell_record(c: dict, iid: int, scan_dir: Path, true: D.TrueShape, align: dict, a, cache: D.SolidCache) -> dict:
    cell = D.load_cell(a.stock, c["celltag"], c["scene"], iid)
    rec: dict = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "capture": c["capture"], "iid": int(iid), "dirs": cell.dirs,
                 "extent": extent_of_cell(cell, true, scan_dir, c["rung"])}
    carve = cell.carve
    why = None if carve is not None else "no carve run"
    if carve is not None and carve["cap"] is None:
        why = "no carve capture of the item"
    elif carve is not None and (carve["v_carve"] is None or not np.isfinite(carve["v_carve"])):
        why = "no forced-carve volume"
    if why:
        rec["comps"] = {"why": why}
        return rec
    hid = 0.0 if carve["hidden_ml"] is None or not np.isfinite(carve["hidden_ml"]) else float(carve["hidden_ml"])
    R, t, info = registered(scan_dir, c["rung"], carve["dir"], carve["run"]["n"], carve["run"]["d"])
    surv = C.Survivors(carve["cap"], carve["Pall"])
    base = float(carve["v_carve"]) + hid
    c_all, c_empty = comps_of(surv, C.AllSpace(), carve, hid), comps_of(surv, C.Empty(), carve, hid)
    ident = {"v_carve": float(carve["v_carve"]), "hidden_ml": hid, "I1_all_space_diff": c_all["V_close_unclipped"] - base, "I2_empty_diff": c_empty["V_close_unclipped"] - (base - surv.far_ml),
             "I1_tight_all_diff": c_all["V_tight"] - surv.surv_ml, "I2_tight_empty": c_empty["V_tight"]}
    rec["comps"] = {"registration": info, "carve_dir": carve["dir"], "surv_ml": surv.surv_ml, "far_ml": surv.far_ml, "n_surv": int(len(surv.x)), "identities": ident,
                    "TRUE": comps_of(surv, true.solid_in_run(R, t), carve, hid), "views": {}}
    for fid, v in align["views"].items():
        if "iou" not in v:
            rec["comps"]["views"][fid] = {"error": v.get("error", "not aligned")}
            continue
        ms = cache.load_key(v["mesh_key"])
        r = {}
        for tag in ("7", "8"):
            src = v if tag == "7" else v.get("8")
            if not src:
                continue
            A, b = np.asarray(src["A"], float), np.asarray(src["b"], float)
            sol = C.Solid(ms.F, ms.c0, ms.pitch, R.T @ A, R.T @ (b - t), order=1)
            r[tag] = comps_of(surv, sol, carve, hid)
            r[tag]["aligned_ml"] = sol.volume_ml()
        rec["comps"]["views"][fid] = r
    return rec


def run_group(g: list[dict], a, params: dict, cache: D.SolidCache) -> int:
    """One group (scene, masks): the alignment, then every cell of the group.  Returns the number of cells that failed."""
    scene, masks = g[0]["scene"], g[0]["masks"]
    scan_dir = Path(g[0]["scan_dir"])
    ids = D.view_item_ids(a.views, masks, scene)
    if len(ids) != 1:
        print(scene, masks, f"ITEM IDS {ids} (expected exactly one)", flush=True)
        return len(g)
    iid = ids[0]
    ip_cell = next((c for c in g if c["sensor"] == "ip" and c["rung"] == "B"), None)
    if ip_cell is None:
        print(scene, masks, "NO (ip, B) CELL for the start placements", flush=True)
        return len(g)
    out_align = Path(a.out) / "align" / masks / f"{scene}.json"
    nerr = 0
    todo = [c for c in g if not (Path(a.out) / "cells" / c["celltag"] / f"{scene}.json").exists()]
    if not todo and out_align.exists():
        return 0
    t0 = time.time()
    with D.solid_cache(cache):
        try:
            with L.LeakGuard(f"align {scene} {masks}") as gd:
                true = D.true_shape(scan_dir)
                if out_align.exists():
                    align = json.loads(out_align.read_text())
                else:
                    align = align_group(scene, masks, iid, scan_dir, g, a, params, true, cache)
                    align["leak"] = gd.receipt()
        except L.LeakError:
            raise
        except Exception:                                                                        # noqa: BLE001
            print("FAIL align", scene, masks, flush=True)
            traceback.print_exc()
            write_json(Path(a.out) / "_errors" / f"align__{masks}__{scene}.json", {"scene": scene, "masks": masks, "tb": traceback.format_exc()[-1500:]})
            return len(g)
        if not out_align.exists():
            write_json(out_align, align)
            print(scene, masks, f"aligned {align['n_aligned']}/{align['n_views']} meshes in {time.time() - t0:.0f}s", flush=True)
        for c in todo:
            t1 = time.time()
            try:
                with L.LeakGuard(f"{c['celltag']} {scene}") as gd:
                    rec = cell_record(c, iid, scan_dir, true, align, a, cache)
                rec["leak"] = gd.receipt()
                rec["seconds"] = round(time.time() - t1, 1)
                write_json(Path(a.out) / "cells" / c["celltag"] / f"{scene}.json", rec)
                print(c["celltag"], scene, f"{rec['seconds']:.0f}s", "TRUE", {k: (None if v is None else round(v, 1)) for k, v in (rec["comps"].get("TRUE") or {}).items() if k in ("V_close", "V_tight", "V_mesh")}, f"files={rec['leak']['n_files']}", flush=True)
            except L.LeakError:
                raise
            except Exception:                                                                    # noqa: BLE001
                nerr += 1
                print("FAIL", c["celltag"], scene, flush=True)
                traceback.print_exc()
                write_json(Path(a.out) / "_errors" / f"{c['celltag']}__{scene}.json", {"celltag": c["celltag"], "scene": scene, "tb": traceback.format_exc()[-1500:]})
    return nerr


def run_diag(c: dict, a) -> int:
    out = Path(a.out) / "diag" / c["celltag"] / f"{c['scene']}.json"
    if out.exists():
        return 0
    scan_dir = Path(c["scan_dir"])
    t0 = time.time()
    try:
        with L.LeakGuard(f"diag {c['celltag']} {c['scene']}") as gd:
            ti = O.true_item(scan_dir)
            true = D.true_shape(scan_dir)
            cell = D.load_cell(a.stock, c["celltag"], c["scene"], ti["id"])
            rec = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "capture": c["capture"], "iid": ti["id"], "extent": extent_of_cell(cell, true, scan_dir, c["rung"])}
        rec["leak"] = gd.receipt()
        rec["seconds"] = round(time.time() - t0, 1)
        write_json(out, rec)
        print(c["celltag"], c["scene"], f"{rec['seconds']:.0f}s", {k: round(v, 3) for k, v in rec["extent"].items() if k in ("s_ext", "r_h", "r_L", "r_W", "cover_2mm", "az_gap_deg")}, flush=True)
        return 0
    except L.LeakError:
        raise
    except Exception:                                                                            # noqa: BLE001
        print("FAIL", c["celltag"], c["scene"], flush=True)
        traceback.print_exc()
        write_json(Path(a.out) / "_errors" / f"{c['celltag']}__{c['scene']}.json", {"celltag": c["celltag"], "scene": c["scene"], "tb": traceback.format_exc()[-1500:]})
        return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("ceil", "diag"))
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--views", type=Path, default=None)
    ap.add_argument("--sam3d", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, default=None, help="directory of the solid cache of the SAM 3D meshes (ceil mode)")
    ap.add_argument("--scenes", default="", help="comma list of scenes, or a file with one scene per line")
    ap.add_argument("--only", default="", help="comma list of celltags")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--fast", action="store_true", help="tests only: few ICP iterations, a short polish, one polished start, no 8-parameter read-out")
    a = ap.parse_args(argv)
    if a.mode == "ceil" and (a.views is None or a.sam3d is None):
        ap.error("ceil mode needs --views and --sam3d")
    cells = D.read_cells(a.cells)
    for c in cells:
        check_cell(c)
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        cells = [c for c in cells if c["scene"] in keep]
    if a.only:
        cells = [c for c in cells if c["celltag"] in set(a.only.split(","))]
    i, n = (int(x) for x in a.shard.split("/"))
    params = dict(PARAMS) if not a.fast else {"n_icp": 8, "n_top": 1, "maxfev": 60, "with8": False}
    nerr = 0
    try:
        if a.mode == "ceil":
            cells = t0_cells(cells)
            mine = [g for gi, g in enumerate(groups_of(cells)) if gi % n == i]
            print(f"s3dfit_ceil_run ceil: {sum(len(g) for g in mine)} cells in {len(mine)} groups of {len(cells)} cells (shard {i}/{n})", flush=True)
            cache = D.SolidCache(a.cache)
            for g in mine:
                nerr += run_group(g, a, params, cache)
        else:
            mine = cells[i::n]
            print(f"s3dfit_ceil_run diag: {len(mine)} of {len(cells)} cells (shard {i}/{n})", flush=True)
            for c in mine:
                nerr += run_diag(c, a)
    except L.LeakError:
        print("LEAK", flush=True)
        traceback.print_exc()
        return 4
    print(f"done: {nerr} errors", flush=True)
    return 1 if nerr else 0


if __name__ == "__main__":
    sys.exit(main())
