"""voldial_run: the cell runner of the volume-dial study (docs/VOL_DIAL.md section 0.3).  One cell = scan x rung x mask source x knob set -> one row per item with the three volumes (stock gate, forced
carve, plane closing), the component budget, the knob set and its hash.  Built on the existing tools (eval.szp_run for the three volumes, eval.surfbias_run for the budget, eval.volseg_run for the call
of run_meal); constants of the shipped code are overridden at run time by eval.voldial_knobs; nothing under pipeline/foodscan/ is edited.

    python -m eval.voldial_run cells --cells FILE --knobs FILE --out DIR [--claim] [--retry-errors] [--shuffle-seed N] [--deadline-min N] [--shard i/n] [--limit N]
                                     [--force-all] [--only TAG[,TAG]] [--allow-test FROZEN.json] [--hull [SPEC]]
    python -m eval.voldial_run real  --scan DIR --masks-from ROOT --knobs FILE --knob NAME --out DIR [--work DIR]

cells: see eval.voldial_common for the cells file; output DIR/<celltag>/<scene>.json
  {celltag, set, scene, scan_dir, capture, sensor, rung, masks, masks_src, knob, knobs (resolved), knob_hash, split, budget_on, commit, entry, gate, rows, scene_info, budget_scene, seconds}
  rows[i] = {item_id, name, true_vol_ml, n_gt, gt_ids, scored, touch, v_stock, v_final, v_carve, v_carve_final, v_plane, v_env, x, x2, budget, budget_carve, ...}.
Per cell (GT instance masks or the SAM 3 replay or saved chain masks; learned correction OFF): run 1 = volume auto (the stock gate); run 2 = volume carve forced, made when the stock gate chose plane closing
(or always with --force-all, the identity pre-flight); the plane-closing volume with the underside correction and the item's median / mean height are captured in every run (eval.szp_run.captures).
The budget (eval.surfbias_run.score_scene) is scored for run 1 and, when run 2 exists, for run 2; it needs gt/points.npz and gt.json (an error is recorded, the volumes stay).
v_stock = the item volume of run 1; v_carve = the forced-carve volume (run 2's volume_carved_ml; run 1's on gate-on scans), the definitions of eval.corrfit_dual_collect.  Rungs P and NP take their GT poses from
the generator spec (eval.lowring_run.install_spec_gt, per-scan gate).  One BLAS thread (set before numpy is imported).
--hull [SPEC]: family F7 (eval.voldial_hull, docs/VOL_DIAL.md section 3): every row of the cell gets an extra `f7` entry (silhouette-vote carving of the item's candidate voxels: H_on_carve, H_only, H_deep for nine (d, m)
settings, raw voxel volumes, the views used and, with the budget on, the component budget of each); SPEC = a JSON object or file with d, m, variants, free, budget.  Without --hull nothing of eval.voldial_hull is imported or run and
no key is added: the cell JSON is bit-identical to the one without this option existing.
real: the four real item-scan cells of eval.szp_real under a knob set (stored SAM 3 masks up front, merge by name): runs auto and carve, JSON OUT/<scan>__nall_p0_<auto|carve>__<knob>.json.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):    # bit-reproducibility condition (docs/SURFACE_BIAS.md section 8)
    os.environ.setdefault(_v, "1")

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval import voldial_common as C
from eval import voldial_knobs as K

HARNESS = "voldial-1"
FORCE_SPEC_GT = ("P", "NP")
KEEP_FP_FN = True


# ------------------------------------------------------------------------------------------------------------------------------ helpers
def load_knobs(path) -> dict:
    """knobs file: {name: {knob: value}}; every set is validated; 'stock' must exist and be empty."""
    j = json.loads(Path(path).read_text())
    for name, over in j.items():
        K.validate(over)
    if "stock" not in j or j["stock"]:
        raise ValueError(f"{path}: the knob set 'stock' must exist and be empty")
    return j


def flat_budget(row: dict | None) -> dict | None:
    """The scalar fields of a surfbias budget row (arrays and dicts dropped, except the fp / fn parts of the components, flattened)."""
    if row is None:
        return None
    out = {k: v for k, v in row.items() if isinstance(v, (int, float, str, bool, type(None)))}
    for part in ("fp", "fn"):
        for c, v in (row.get(part) or {}).items():
            out[f"{part}_{c}"] = float(v)
    return out


def _num(v):
    try:
        return None if v is None else float(v)
    except (TypeError, ValueError):
        return None


def entry_order(masks: str) -> str:
    """The order of pose refinement the entry gives by itself: masks supplied up front (GT, saved chain masks) = masks first; the SAM 3 replay produces its masks after the refinement = automatic."""
    return "automatic" if masks == "sam" else "masks_first"


def source_of(masks: str) -> str:
    return "gt" if masks == "gt" else "sam"


# ------------------------------------------------------------------------------------------------------------------------------ the entries (how run_meal is called)
def run_gt(sd: Path, cell: C.Cell, kw: dict, work: Path) -> dict:
    from eval.volseg_run import run_one
    r = run_one(sd, cell.celltag, cell.rung, "gt", None, work, cell.celltag, kw, None, None, "sam", 3.0)
    r.pop("kw", None)
    return r


def run_sam(sd: Path, cell: C.Cell, kw: dict, work: Path) -> dict:
    """The SAM 3 'single food item' dump replayed through run_meal (eval.volseg_run masks 'sam', arm C1: covote linker, merge none): masks_src = the dump root, `set` = its sub-directory."""
    from eval.volseg_run import run_one
    (Path(work) / cell.celltag / cell.rung / cell.set).mkdir(parents=True, exist_ok=True)       # run_one writes <root>/<tag>/<rung>/<set>/<scene>.lift.npz and leaves the directory to its caller
    r = run_one(sd, cell.set, cell.rung, "sam", Path(cell.masks_src), work, cell.celltag, kw, None, None, "sam", 3.0)
    r.pop("kw", None)
    return r


def run_samdir(sd: Path, cell: C.Cell, kw: dict, work: Path) -> dict:
    """Saved chain masks (label PNGs, instances.json, concepts.json: the keep_masks layout) given to run_meal up front; the item match is by the lifted points (identity False)."""
    from eval import volseg_run as V
    from foodscan.run_meal import run
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    msrc = Path(cell.masks_src.format(scene=sd.name))
    if not (msrc / "instances.json").exists() or not any(msrc.glob("*.png")):
        raise FileNotFoundError(f"no saved masks at {msrc}")
    cl = work / "work" / cell.celltag / cell.rung / f"{cell.set}_{sd.name}"
    V.setup(sd, cl, cell.rung)
    shutil.rmtree(cl / "masks")
    shutil.copytree(msrc, cl / "masks", ignore=shutil.ignore_patterns("raw"))
    t = time.time()
    r = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", merge="none", **{"volume": "auto", **kw})
    r["pipeline_version"] = pipeline_fingerprint()
    r.update(scene=sd.name, set=cell.set, rung=cell.rung, masks="samdir", tag=cell.celltag, seconds=round(time.time() - t, 1))
    lp = cl / "lift.npz"
    if lp.exists():
        r["extras"] = {str(k): v for k, v in contact_extras(r, lp).items()}
        r["gt_match"] = match_scene(r, lp, sd, identity=False)
        r["gt_match"]["items"] = {str(k): v for k, v in r["gt_match"]["items"].items()}
    else:
        r["extras"], r["gt_match"] = {}, None
    shutil.rmtree(cl, ignore_errors=True)
    return r


ENTRIES = {"gt": run_gt, "sam": run_sam, "samdir": run_samdir}


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def _one_run(cell: C.Cell, sd: Path, kw: dict, work: Path, want_budget: bool, entry=None, hull: dict | None = None):
    from eval import surfbias_run as SB
    rec: dict = {}
    restore = SB.install_capture(rec) if want_budget else (lambda: None)
    hrun = hrestore = None
    if hull is not None:                                                                  # F7: installed OVER the budget capture, restored first; the wrappers return exactly what they wrap
        try:
            from eval import voldial_hull as HU
            hrun = HU.HullRun(hull)
            hrestore = hrun.install()
        except Exception as e:                                                            # noqa: BLE001  F7 must never stop the cell: no F7 entries, the reason in hull_info
            hrun = hrestore = None
            rec["hull_install_error"] = repr(e)
    try:
        r = (entry or ENTRIES[cell.masks])(sd, cell, kw, work)
    finally:
        if hrestore is not None:
            hrestore()
        restore()
    if hrun is not None:
        hrun.compute(r)                                                                   # never raises: errors are recorded per item and for the run
        rec["hull"] = hrun
    return r, rec


def _score_budget(sd: Path, cell: C.Cell, r: dict, rec: dict) -> tuple[dict, dict]:
    """({pipeline item id: flat budget row}, scene-level budget info) of one run; an error is recorded, never raised.  `surfbias_run.score_scene` labels a budget row with the GROUND-TRUTH id of the item (`id`, kept as `b_id`),
    which equals the pipeline item id only for GT masks; it appends one row per item of `run["items"]` in order, except the items it lists in `skipped` (by pipeline id): the rows are therefore re-keyed by that order, and the
    row's own `v_final_ml` is later compared with the item's volume (assemble_rows)."""
    from eval import surfbias_run as SB
    try:
        hull = rec.get("hull")
        if hull is not None and hull.cfg.get("budget"):
            from eval import voldial_hull as HU
            with HU.budget_patch(hull, hull.budget):                                      # the stock rows are returned unchanged; the extra rows of the H volumes go to hull.budget
                sc = SB.score_scene(sd, cell.rung, r, rec)
        else:
            sc = SB.score_scene(sd, cell.rung, r, rec)
        skipped = {int(x["id"]) for x in sc.get("skipped", [])}
        kept = [it for it in r.get("items", []) if int(it["id"]) not in skipped]
        if len(kept) != len(sc.get("items", [])):
            raise RuntimeError(f"{len(sc.get('items', []))} budget rows for {len(kept)} kept items")
    except Exception as e:                                                                # noqa: BLE001
        return {}, {"budget_error": repr(e), "budget_tb": traceback.format_exc()[-1000:]}
    rows = {int(it["id"]): flat_budget(b) for it, b in zip(kept, sc["items"])}
    info = {k: v for k, v in sc.items() if k not in ("items",) and isinstance(v, (int, float, str, bool, type(None)))}
    info["skipped"] = sc.get("skipped", [])
    return rows, info


def assemble_rows(cell: C.Cell, rows1: list[dict], rows2: list[dict] | None, gate_used: bool, bud1: dict, bud2: dict, mismatch: dict | None = None, hull1=None, hull2=None) -> list[dict]:
    """The item rows of a cell from the run-1 rows (corrfit rows), the run-2 rows (forced carve, or None) and the budgets.  v_carve follows eval.corrfit_dual_collect: the forced run's volume_carved_ml, the stock row's
    on gate-on scans.  A budget row whose own `v_final_ml` differs from the item's volume by more than 1e-9 mL is dropped and counted in `mismatch` (a safeguard: it can only be the wrong item's row)."""
    by2 = {int(r["item_id"]): r for r in (rows2 or [])}
    out = []
    mism = mismatch if mismatch is not None else {"run1": 0, "run2": 0}
    for r in rows1:
        iid = int(r["item_id"])
        c = by2.get(iid) if rows2 is not None else (r if gate_used else None)
        b1, b2 = bud1.get(iid), (bud2.get(iid) if rows2 is not None else None)
        v_run, v_run2 = _num(r.get("v_final")), (_num(c.get("v_final")) if c is not None else None)
        if b1 is not None and (v_run is None or abs(float(b1.get("v_final_ml", np.nan)) - v_run) > 1e-9):
            b1 = None                                                                      # a budget row that is not this item's own volume is never attached (see _score_budget)
            mism["run1"] += 1
        if b2 is not None and (v_run2 is None or abs(float(b2.get("v_final_ml", np.nan)) - v_run2) > 1e-9):
            b2 = None
            mism["run2"] += 1
        out.append({
            "item_id": iid, "name": r.get("name"), "rm_kind": r.get("rm_kind"), "asset": r.get("asset"), "true_vol_ml": _num(r.get("true_vol_ml")), "n_gt": r.get("n_gt"), "gt_ids": r.get("gt_ids"),
            "gt_names": r.get("gt_names"), "scored": bool(r.get("scored")), "touch": _num(r.get("touch")), "n_kept": r.get("n_kept"),
            "v_stock": _num(r.get("geom_vol_ml")), "v_final": _num(r.get("v_final")), "v_plane": _num(r.get("v_plane")), "v_env": _num(r.get("v_env")),
            "v_carve": _num(c.get("v_carved")) if c is not None else None, "v_carve_final": _num(c.get("v_final")) if c is not None else None,
            "x": r.get("x") or {}, "x2": (c.get("x") or {}) if c is not None else {},
            "budget": b1, "budget_carve": b2,
        })
        if hull1 is not None or hull2 is not None:                                        # F7 only: the `f7` entry follows the carve run (the forced run when there is one, else the stock run on gate-on scans)
            from eval import voldial_hull as HU
            out[-1]["f7"] = HU.f7_row(hull2, iid) if rows2 is not None else (HU.f7_row(hull1, iid) if gate_used else None)
    return out


def run_cell(cell: C.Cell, knobs_defs: dict, out_root: Path, work: Path | None = None, commit: str = "", frozen_sha: str = "", force_all: bool = False, hull: dict | None = None) -> dict:
    from eval import corrfit_dual_run as DR
    from eval import corrfit_run as R
    from eval import szp_run as SZ
    out_root = Path(out_root)
    sd = Path(cell.scan_dir)
    scene = sd.name
    f = out_root / cell.celltag / f"{scene}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work) if work else Path(os.environ.get("VD_WORK") or os.environ.get("TMPDIR") or "/tmp") / f"vd_{os.getpid()}"
    head = {"celltag": cell.celltag, "set": cell.set, "scene": scene, "scan_dir": cell.scan_dir, "capture": cell.capture, "sensor": cell.sensor, "rung": cell.rung, "masks": cell.masks, "masks_src": cell.masks_src,
            "knob": cell.knob, "split": cell.split, "budget_on": cell.budget, "commit": commit, "entry": "meal", "harness": HARNESS, "frozen_sha256": frozen_sha}
    if hull is not None:
        head["hull"] = hull
    t0 = time.time()
    try:
        C.check_scene(scene)
        if cell.knob not in knobs_defs:
            raise KeyError(f"knob set {cell.knob!r} is not in the knobs file")
        if cell.masks == "gt" and (not (sd / "gt/masks/instances.json").exists() or not any((sd / "gt/masks").glob("*.png"))):
            raise FileNotFoundError(f"no GT masks under {sd}/gt/masks")
        source = source_of(cell.masks)
        resolved = K.resolve(knobs_defs[cell.knob], source, cell.rung)
        head.update(knobs=resolved, knob_hash=K.knob_hash(resolved), knob_stock=K.is_stock(resolved, source, cell.rung))
        if cell.rung in FORCE_SPEC_GT:
            from eval.lowring_run import install_spec_gt
            install_spec_gt()
        meta = {"split": cell.split, "recipe": "", "dish": "", "layout": "", "stratum": "", "mesh_of": {}}
        forced_rung = "N" in cell.rung                      # NP: volseg_run's rung_spec forces volume = carve (clean depth), so stock = carve and there is no second run
        with SZ.captures(), K.applied(resolved, source, cell.rung, entry_order(cell.masks)) as kw:
            r1, rec1 = _one_run(cell, sd, ({} if forced_rung else {"volume": "auto"}) | kw, work, cell.budget, hull=hull)
            gate = SZ.gate_of(r1)
            gate["forced_rung"] = forced_rung
            rows1, srow1 = DR._rows(r1, scene, meta, {})
            r2 = rows2 = rec2 = None
            if not forced_rung and (force_all or not gate["used"]):
                try:
                    r2, rec2 = _one_run(cell, sd, {"volume": "carve", **kw}, work, cell.budget, hull=hull)
                    rows2, _ = DR._rows(r2, scene, meta, {})
                    gate["carve2_why"] = (((r2.get("support") or {}).get("carve")) or {}).get("why")
                except Exception as e:                                                        # noqa: BLE001
                    gate["carve2_error"] = repr(e)
                    gate["carve2_tb"] = traceback.format_exc()[-1200:]
                    r2 = rec2 = rows2 = None
        bud1, binfo1 = ({}, {})
        bud2, binfo2 = ({}, {})
        if cell.budget:
            bud1, binfo1 = _score_budget(sd, cell, r1, rec1)
            if r2 is not None and rec2 is not None:
                bud2, binfo2 = _score_budget(sd, cell, r2, rec2)
        refine = SZ._scalars(((r1.get("support") or {}).get("pose_correct") or {}).get("refine"))
        mism = {"run1": 0, "run2": 0}
        rows_out = assemble_rows(cell, rows1, rows2, bool(gate["used"]), bud1, bud2, mism, rec1.get("hull"), rec2.get("hull") if rec2 else None) if hull is not None else assemble_rows(cell, rows1, rows2, bool(gate["used"]), bud1, bud2, mism)
        if mism["run1"] or mism["run2"]:
            binfo1 = {**binfo1, "budget_item_mismatch": mism["run1"]}
            binfo2 = {**binfo2, "budget_item_mismatch": mism["run2"]}
        res = {**head, "gate": gate, "rows": rows_out, "has_run2": rows2 is not None,
               "scene_info": {"frames": r1.get("frames"), "n_kept": srow1.get("n_items_kept"), "n_gt_items": srow1.get("n_gt_items"), "n_orphans": srow1.get("n_orphans"), "n_unmatched": srow1.get("n_unmatched"),
                              "refine": refine, "carve_info": SZ._scalars((r1.get("support") or {}).get("carve")), "fingerprint_ok": R.fingerprint_ok(r1.get("pipeline_version")),
                              "gt_convexity": SZ.gt_convexity(sd)},
               "budget_scene": binfo1, "budget_scene_carve": binfo2, "seconds": round(time.time() - t0, 1)}
        if hull is not None:
            h1, h2 = rec1.get("hull"), (rec2 or {}).get("hull")
            res["hull_info"] = {"install_error_run1": rec1.get("hull_install_error"), "install_error_run2": (rec2 or {}).get("hull_install_error"), "seconds_run1": getattr(h1, "seconds", None), "budget_seconds_run1": round(getattr(h1, "budget_seconds", 0.0), 1), "error_run1": getattr(h1, "error", None), "budget_error_run1": (getattr(h1, "budget", None) or {}).get("error"),
                                "seconds_run2": getattr(h2, "seconds", None), "budget_seconds_run2": round(getattr(h2, "budget_seconds", 0.0), 1), "error_run2": getattr(h2, "error", None), "budget_error_run2": (getattr(h2, "budget", None) or {}).get("error")}
    except Exception as e:                                                                    # noqa: BLE001
        res = {**head, "error": repr(e), "tb": traceback.format_exc()[-1500:], "seconds": round(time.time() - t0, 1)}
    finally:
        shutil.rmtree(work / "work" / cell.celltag, ignore_errors=True)
        shutil.rmtree(work / cell.celltag, ignore_errors=True)                                    # the SAM-replay entry's lift file
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, default=R._jd))
    os.replace(tmp, f)
    return res


# ------------------------------------------------------------------------------------------------------------------------------ real scans
def run_real_one(scan: Path, mode: str, masks_from: Path, knob: str, knobs_defs: dict, work_root: Path) -> dict:
    """eval.szp_real.run_one under a knob set (the stored SAM 3 masks given up front, merge by name, all frames); mode auto = the stock gate, carve = forced."""
    from eval import realcheck_run as RR
    from eval import szp_run as SZ
    from eval.corrfit_dual_real import ITEM_KEYS
    from foodscan.run_meal import run
    resolved = K.resolve(knobs_defs[knob], "real", "B")
    N = sum(1 for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip())
    pos = RR.subset_positions(N, None, 0, 4)
    work = work_root / f"{scan.name}__nall_p0_{mode}__{knob}"
    msrc = masks_from / scan.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(scan, msrc, work, pos)
    t0 = time.time()
    try:
        with SZ.captures(), K.applied(resolved, "real", "B", "masks_first") as kw:
            r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode, **kw)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    c = ((r.get("support") or {}).get("carve")) or {}
    return {"scan": scan.name, "n": "all", "phase": 0, "mode": mode, "knob": knob, "knobs": resolved, "knob_hash": K.knob_hash(resolved), "harness": HARNESS, "n_frames": len(idx),
            "seconds": round(time.time() - t0, 1), "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "items": [{"name": it["name"], **{k: it.get(k) for k in ITEM_KEYS + SZ.CAPTURE_KEYS}} for it in r.get("items", [])], "pipeline_version": r.get("pipeline_version")}


def cmd_real(a) -> None:
    knobs = load_knobs(a.knobs)
    a.out.mkdir(parents=True, exist_ok=True)
    for mode in ("auto", "carve"):
        f = a.out / f"{a.scan.name}__nall_p0_{mode}__{a.knob}.json"
        if f.exists():
            continue
        try:
            r = run_real_one(a.scan, mode, a.masks_from, a.knob, knobs, a.work)
        except Exception as e:                                                                # noqa: BLE001
            r = {"scan": a.scan.name, "n": "all", "phase": 0, "mode": mode, "knob": a.knob, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        f.write_text(json.dumps(r, indent=1, default=str))
        print(a.scan.name, mode, a.knob, r.get("gate"), [(i["name"], round(i["volume_ml"], 3)) for i in r.get("items", [])], flush=True)


# ------------------------------------------------------------------------------------------------------------------------------ the cell driver
def cmd_cells(a) -> None:
    from eval import szp_run as SZ
    cells = C.read_cells(a.cells)
    if a.only:
        keep = set(a.only.split(","))
        cells = [c for c in cells if c.celltag in keep]
    fz = C.check_test_gate(cells, a.allow_test)
    for c in cells:
        C.check_scene(c.scene)
    knobs = load_knobs(a.knobs)
    C.check_test_knobs(cells, knobs, fz)
    unknown = sorted({c.knob for c in cells} - set(knobs))
    if unknown:
        raise SystemExit(f"knob sets {unknown} are not in {a.knobs}")
    if a.shuffle_seed is not None:
        order = np.random.default_rng(a.shuffle_seed).permutation(len(cells))
        cells = [cells[i] for i in order]
    if a.shard:
        i, n = (int(x) for x in a.shard.split("/"))
        cells = cells[i::n]
    if a.limit:
        cells = cells[:a.limit]
    commit = os.environ.get("VD_COMMIT", "")
    hull = None
    if getattr(a, "hull", None) is not None:
        from eval import voldial_hull as HU
        hull = HU.load_cfg(a.hull)
    t0 = time.time()
    for c in cells:
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached, stopping", flush=True)
            break
        if SZ.cell_done(a.out, c.celltag, c.scene, a.retry_errors):
            continue
        if a.claim and not SZ.claim(a.out, c.celltag, c.scene):
            continue
        t = time.time()
        res = run_cell(c, knobs, a.out, commit=commit, frozen_sha=(fz or {}).get("sha256", ""), force_all=a.force_all, **({"hull": hull} if hull is not None else {}))
        print(c.celltag, c.scene, "ERROR " + res["error"] if "error" in res else f"ok {time.time() - t:.0f}s gate_used={res['gate']['used']} rows={len(res['rows'])} run2={res['has_run2']}", flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("cells")
    c.add_argument("--cells", type=Path, required=True)
    c.add_argument("--knobs", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--claim", action="store_true")
    c.add_argument("--retry-errors", action="store_true")
    c.add_argument("--shuffle-seed", type=int, default=None)
    c.add_argument("--deadline-min", type=float, default=None)
    c.add_argument("--force-all", action="store_true")
    c.add_argument("--only", default=None)
    c.add_argument("--shard", default=None, help="i/n: this process takes cells i, i+n, ... of the (shuffled) list")
    c.add_argument("--limit", type=int, default=None)
    c.add_argument("--allow-test", type=Path, default=None, help="the committed frozen-choice file that opens the TEST gate (docs/VOL_DIAL.md 0.7)")
    c.add_argument("--hull", nargs="?", const="default", default=None, metavar="SPEC", help="family F7: add the silhouette-vote columns (eval.voldial_hull) to every row; SPEC = a JSON object or file with d, m, variants, free, budget")
    r = sp.add_parser("real")
    r.add_argument("--scan", type=Path, required=True)
    r.add_argument("--masks-from", type=Path, required=True)
    r.add_argument("--knobs", type=Path, required=True)
    r.add_argument("--knob", default="stock")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--work", type=Path, default=Path("/tmp/vd_real_work"))
    a = ap.parse_args(argv)
    cmd_cells(a) if a.cmd == "cells" else cmd_real(a)


if __name__ == "__main__":
    main()
