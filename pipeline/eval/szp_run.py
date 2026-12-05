"""szp_run: the dual-estimator rows of the size-policy study (docs/SIZE_POLICY.md section 0.2): per item three volumes of the same run configuration (stock gate, forced carve, plane closing)
plus the item's median height above the support.  A NEW runner over the unchanged corrfit dual code; nothing under foodscan/ and no sealed file is edited.

    python -m eval.szp_run --cells FILE --out DIR [--entry meal|main|auto] [--claim] [--retry-errors] [--shuffle-seed N] [--deadline-min N] [--force-all] [--only TAG[,TAG]] [--limit N]

FILE lines: `<celltag><TAB><set><TAB><scan dir>` (the scene is the directory name; a cell = one scan directory of one capture / sensor model).  Output DIR/<celltag>/<scene>.json.
No manifest is read (the live nightgen2 manifest holds scenes that must not be read): the metadata of a row (family, recipe, mesh, ...) is joined later from the committed set summaries by (scene, item_id).

Per cell (GT instance masks, oracle names, learned correction OFF, rung B = the scan's exported poses with the shipped in-run pose refinement):
  run 1 = the stock stage (volume = auto);  run 2 = volume = carve forced, made when the stock gate chose plane closing (or for every cell with --force-all, the pre-flight check that the forced
  volume equals the stock volume on gate-on scenes);  the plane-closing volume with the underside correction is captured in every run (eval.corrfit_dual_run.install_plane_capture) and the median /
  mean height of the item's points above the support (a statistic of the same points `item_geometry` takes its p95 and max from) is captured next to it.
Entries (how run_meal is called; the identity gate of docs/SIZE_POLICY.md 0.10 decides):
  meal  eval.volseg_run.run_one, exactly as eval.corrfit_dual_run does (run_meal defaults, merge none);
  main  the call of the sealed run's GTM arms (eval.frozen_run.run_gt): foodscan.main.run with the plated stack, the sorted oracle name list, learned correction patched off; the forced carve run sets
        main.SETTINGS["volume"] = "carve" for that one call.  The raw run_meal result is taken as `meal` takes it.
The JSON of a cell: {celltag, set, scene, scan_dir, entry, commit, gate, scene_row, scene_row_carve, rows_stock, rows_carve, refine, carve_info, gt_convexity, seconds}; a row is
corrfit_run.build_rows' row plus v_final, v_plane, v_env, v_carved (eval.corrfit_dual_run._rows) and `x` carries height_med_mm / height_mean_mm.  An exception makes an error JSON of the cell
(a failed forced-carve run only loses the carve volumes of that cell: the stock rows stay, `gate.carve2_error` says why).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval import corrfit_dual_run as DR

ENTRIES = ("meal", "main")
RUNG = "B"
CAPTURE_KEYS = ("height_med_mm", "height_mean_mm")


# ------------------------------------------------------------------ captured quantities
def height_stats(item_pts, ref) -> dict:
    """Median and mean height (mm) of the item's points above its support, the same heights `volume.item_geometry` takes its p95 / max from; NaN when it cannot be computed."""
    try:
        if item_pts is None or len(item_pts) == 0:
            return {"height_med_mm": 0.0, "height_mean_mm": 0.0}
        h = ref.relative_height(item_pts) if hasattr(ref, "relative_height") else ref.height(item_pts)
        h = np.asarray(h, float)
        return {"height_med_mm": float(np.median(h) * 1e3), "height_mean_mm": float(np.mean(h) * 1e3)}
    except Exception:                                                                     # noqa: BLE001
        return {"height_med_mm": float("nan"), "height_mean_mm": float("nan")}


@contextlib.contextmanager
def captures():
    """Wrap foodscan.run_meal.item_volume_result so that every item dict also carries height_med_mm / height_mean_mm, then the plane-closing capture of eval.corrfit_dual_run on top (it wraps
    whatever is installed).  Both are pure additions to the returned dict: no volume changes.  Restored on exit."""
    import foodscan.run_meal as RM
    saved = RM.item_volume_result

    def ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        out = saved(volume_envelope_ml, item_pts, ref, name, kind, carved_ml)
        out.update(height_stats(item_pts, ref))
        return out

    RM.item_volume_result = ivr
    restore_plane = DR.install_plane_capture()
    try:
        yield
    finally:
        restore_plane()
        RM.item_volume_result = saved


def gt_convexity(sd: Path) -> dict:
    """{gt id (str): convexity} of the scan's GT items exactly as the published scorer computes it (reporting only; never an input of a policy); {"error": ...} on failure."""
    try:
        from eval.frozen_score import convexity_by_gid
        return {str(k): float(v) for k, v in convexity_by_gid(sd).items()}
    except Exception as e:                                                                # noqa: BLE001
        return {"error": repr(e)}


def _scalars(d: dict | None) -> dict:
    return {k: v for k, v in (d or {}).items() if isinstance(v, (int, float, str, bool, type(None)))}


# ------------------------------------------------------------------ the two entries
def run_meal_entry(sd: Path, celltag: str, volume: str, work: Path) -> dict:
    from eval.volseg_run import run_one
    r = run_one(sd, celltag, RUNG, "gt", None, work, celltag, {"volume": volume}, None, None, "sam", 3.0)
    r.pop("kw", None)
    return r


def run_main_entry(sd: Path, celltag: str, volume: str, work: Path) -> dict:
    from eval.errbudget_synth_runmeal import setup
    from eval.frozen_run import patched_shipped
    from foodscan import main as M
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl, out = work / "main" / celltag / sd.name, work / "main_out" / celltag / sd.name
    for d in (cl, out):
        shutil.rmtree(d, ignore_errors=True)
    t = time.time()
    setup(sd, cl)
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    saved = M.SETTINGS["volume"]
    M.SETTINGS["volume"] = volume
    try:
        with patched_shipped(None, None) as cap_:
            M.run(cl, out, names=names, masks_dir=cl / "masks", poses="arkit", plated_stack=True)
    finally:
        M.SETTINGS["volume"] = saved
    r = cap_.get("raw") or {}
    if not r:
        raise RuntimeError("entry main: foodscan.main.run returned no raw run_meal result")
    r["pipeline_version"] = pipeline_fingerprint()
    r.update(scene=sd.name, set=celltag, rung=RUNG, masks="gt", tag=celltag, kw={"volume": volume, "entry": "main"}, seconds=round(time.time() - t, 1))
    lp = cl / "lift.npz"
    if lp.exists():
        r["extras"] = {str(k): v for k, v in contact_extras(r, lp).items()}
        r["gt_match"] = match_scene(r, lp, sd, identity=True)
        r["gt_match"]["items"] = {str(k): v for k, v in r["gt_match"]["items"].items()}
    else:
        r["extras"], r["gt_match"] = {}, None
    for d in (cl, out):
        shutil.rmtree(d, ignore_errors=True)
    return r


def gate_of(r: dict) -> dict:
    cinfo = ((r.get("support") or {}).get("carve")) or {}
    return {"used": bool(cinfo.get("used")) if cinfo else False, "why": cinfo.get("why"), "sigma_mm": cinfo.get("sigma_mm"), "margin_mm": cinfo.get("margin_mm"),
            "has_carve_info": bool(cinfo), "forced_rung": False}


# ------------------------------------------------------------------ one cell
def run_cell(celltag: str, sset: str, sd: Path, out_root: Path, entry: str, force_all: bool = False, work: Path | None = None, commit: str = "") -> dict:
    from eval import corrfit_run as R
    sd, out_root = Path(sd), Path(out_root)
    scene = sd.name
    f = out_root / celltag / f"{scene}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work) if work else Path(os.environ.get("SZP_WORK") or os.environ.get("TMPDIR") or "/tmp") / f"szp_{os.getpid()}"
    meta = {"split": sset, "recipe": "", "dish": "", "layout": "", "stratum": "", "mesh_of": {}}
    head = {"scene": scene, "celltag": celltag, "set": sset, "scan_dir": str(sd), "entry": entry, "commit": commit}
    t0 = time.time()
    try:
        if entry not in ENTRIES:
            raise ValueError(f"entry must be one of {ENTRIES}, got {entry!r}")
        if not (sd / "gt/masks/instances.json").exists() or not any((sd / "gt/masks").glob("*.png")):
            raise FileNotFoundError(f"no GT masks under {sd}/gt/masks")
        one = run_meal_entry if entry == "meal" else run_main_entry
        with captures():
            r1 = one(sd, celltag, "auto", work)
            gate = gate_of(r1)
            rows1, srow1 = DR._rows(r1, scene, meta, {})
            rows2 = srow2 = None
            if force_all or not gate["used"]:
                try:
                    r2 = one(sd, celltag, "carve", work)
                    rows2, srow2 = DR._rows(r2, scene, meta, {})
                    gate["carve2_why"] = (((r2.get("support") or {}).get("carve")) or {}).get("why")
                except Exception as e:                                                    # noqa: BLE001
                    gate["carve2_error"] = repr(e)
                    gate["carve2_tb"] = traceback.format_exc()[-1200:]
        refine = _scalars(((r1.get("support") or {}).get("pose_correct") or {}).get("refine"))
        srow1.update(poses="pipeline", depth="pipeline", dish_arm="adopted", masks="gt", rung=RUNG, scan_dir=str(sd), fingerprint_ok=R.fingerprint_ok(r1.get("pipeline_version")),
                     n_frames=r1.get("frames"))
        res = {**head, "gate": gate, "scene_row": srow1, "scene_row_carve": srow2, "rows_stock": rows1, "rows_carve": rows2, "refine": refine,
               "carve_info": _scalars(((r1.get("support") or {}).get("carve"))), "gt_convexity": gt_convexity(sd), "seconds": round(time.time() - t0, 1)}
    except Exception as e:                                                                # noqa: BLE001
        res = {**head, "error": repr(e), "tb": traceback.format_exc()[-1500:], "seconds": round(time.time() - t0, 1)}
    finally:
        shutil.rmtree(work / "work" / celltag, ignore_errors=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, default=R._jd))
    os.replace(tmp, f)
    return res


# ------------------------------------------------------------------ cell lists and the driver
def read_cells(path: Path) -> list[tuple[str, str, Path]]:
    cells = []
    for ln in Path(path).read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        parts = ln.rstrip("\n").split("\t")
        if len(parts) != 3:
            raise ValueError(f"cells file line needs 3 tab-separated fields (celltag, set, scan dir): {ln!r}")
        cells.append((parts[0].strip(), parts[1].strip(), Path(parts[2].strip())))
    return cells


def cell_done(out_root: Path, celltag: str, scene: str, retry_errors: bool) -> bool:
    f = Path(out_root) / celltag / f"{scene}.json"
    if not f.exists():
        return False
    try:
        j = json.loads(f.read_text())
    except ValueError:
        return False
    return not (retry_errors and "error" in j)


def claim(out_root: Path, celltag: str, scene: str) -> bool:
    try:
        (Path(out_root) / "claims" / celltag / scene).mkdir(parents=True)
        return True
    except FileExistsError:
        return False


def resolve_entry(entry: str, out_root: Path) -> str:
    if entry != "auto":
        return entry
    p = Path(out_root) / "ENTRY"
    if not p.exists():
        raise SystemExit(f"--entry auto needs {p} (written by the identity pre-flight)")
    e = p.read_text().split()[0]
    if e not in ENTRIES:
        raise SystemExit(f"{p} holds {e!r}")
    return e


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--entry", default="auto", choices=["meal", "main", "auto"])
    ap.add_argument("--claim", action="store_true")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--shuffle-seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--force-all", action="store_true")
    ap.add_argument("--only", default=None, help="comma-separated celltags to run")
    ap.add_argument("--shard", default=None, help="i/n: this process takes cells i, i+n, ... of the (shuffled) list")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    entry = resolve_entry(a.entry, a.out)
    cells = read_cells(a.cells)
    if a.only:
        keep = set(a.only.split(","))
        cells = [c for c in cells if c[0] in keep]
    if a.shuffle_seed is not None:
        order = np.random.default_rng(a.shuffle_seed).permutation(len(cells))
        cells = [cells[i] for i in order]
    if a.shard:
        i, n = (int(x) for x in a.shard.split("/"))
        cells = cells[i::n]
    if a.limit:
        cells = cells[:a.limit]
    commit = os.environ.get("SZP_COMMIT", "")
    t0 = time.time()
    for celltag, sset, sd in cells:
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached, stopping", flush=True)
            break
        if cell_done(a.out, celltag, sd.name, a.retry_errors):
            continue
        if a.claim and not claim(a.out, celltag, sd.name):
            continue
        t = time.time()
        res = run_cell(celltag, sset, sd, a.out, entry, a.force_all, commit=commit)
        print(celltag, sd.name, entry, "ERROR " + res["error"] if "error" in res else f"ok {time.time() - t:.0f}s gate_used={res['gate']['used']} rows={len(res['rows_stock'])} carve2={res['rows_carve'] is not None}", flush=True)


if __name__ == "__main__":
    main()
