"""Three-volume readout of the real session (amendment A3 point 6 of docs/REAL_SESSION_PREREG.md; track MAIN/a3).  New file: nothing sealed and nothing under foodscan/ is edited.

For every item of every scan of the FROZEN pipeline (FROZEN1 on guided scans, SEG on free scans), in both stage orders (automatic, masks-first), three volumes of the SAME run are published next
to the sheets' reference volume (the water-displacement volume in the session; in the REHEARSAL on the two real scans the weighed mass over the handbook density, which is NOT a displacement measurement), whatever the numbers look like: (i) the SHIPPED GATE's volume (what the chain reported; the gate chooses per scan between space carving and plane closing), (ii) the FORCED
space-carving volume, (iii) the PLANE-closing volume with the underside correction: the three estimators of `eval.corrfit_dual_real` (docs/CORRECTION_REFIT.md F.3).  Descriptive, no claim.

The chain's result files hold only (i): `volume_ml`, the envelope volume and the gate's decision (`support.carve`).  So the cluster stage `rs_tv` RE-RUNS the volume stage of each cell once with
`foodscan.main.SETTINGS["volume"] = "carve"` (the forced carve; the plane-closing volume with the underside correction is captured in the same run by `eval.szp_run.captures`, the wrapper of the
size-policy study, so that the rows here and the simulated rows of that study have one definition) on EXACTLY the inputs of the chain's cell (the stored names, the stored SAM 3 dump, or the saved masks
of the automatic run for the masks-first order), and writes `TV/<order>/<arm>/<set>/<scan>.json`.  Per item an IDENTITY CHECK ties the re-run to the chain's own number: the envelope volume is equal, and
the chain's volume equals the forced carve where the gate chose carving, the plane-closing volume where it chose plane closing (1e-6 relative); a cell that fails it is flagged and left out of every
summary (never repaired).  Nothing is chosen between estimators here.

    python -m eval.realsession_threevol run   --root ROOT --m-root M_ROOT --tv-root TV --arms FROZEN1 --cap G00 [--poses arkit] [--shard i --nshards n] [--retry-errors]     # cluster, CPU stage rs_tv
    python -m eval.realsession_threevol table --fetch DIR --items I --scans S [--plates P] --scans-root D --out DIR [--boot B]                                               # local, from the fetched folder

`table` joins the matched item of the registered scorer (the hybrid / name matching of `realsession_score.match_items`, on the corrected adapter) with the tv row of its id, and writes
`three_volumes.csv` (one row per scan, truth item and stage order), `three_volumes.json` and `THREE_VOLUMES.md`.  The summary per estimator is the item mean over the valid guided scans (the free
scans: one scan per item), signed and absolute, with plate-clustered intervals; no test and no decision interval.  Any split of these rows by item size made after the session numbers are seen is
exploratory (docs/REAL_SESSION_PREREG.md A3 point 6).

Amendment A8 (docs/REAL_SESSION_PREREG.md; descriptive secondary arms, no claim): the arms E1 = plane closing, E2 = the forced carve, E3 = the blend with weight 0.75 on plane closing and E4 = the blend with
weight 0.5 are columns of every row (`arm_volumes`, `blend_volume`), and `summarize_a8` gives per stage order and scan mode the arms' mean signed and median absolute item errors, their paired difference of
absolute errors against the registered shipped gate, the estimator question Q_E (|E1| - |E2|, `qe_outcome`) and the scan-level effect (section "Amendment A8" of THREE_VOLUMES.md, key `a8` of the json,
`a8_arms_items.csv`, `a8_arms_scans.csv`).  The blends with the silhouette-vote carve (E5, E6) are not computed.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

ORDERS = ("automatic", "masks-first")
ARM_OF_MODE = {"guided": "FROZEN1", "free": "SEG"}               # the frozen pipeline: the arm that labels (pipeline, capture) of a scan of the mode (eval.realsession_driver.FAMILIES)
# the keys of a raw run_meal item the readout reads: eval.corrfit_dual_real.ITEM_KEYS + eval.szp_run.CAPTURE_KEYS (a test pins the equality)
RAW_KEYS = ("volume_ml", "volume_plane_ml", "volume_envelope_ml", "volume_carved_ml", "carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2", "height_mm", "kind", "height_med_mm", "height_mean_mm")
REL_TOL, ABS_TOL = 1e-6, 1e-6                                    # the identity of the re-run with the chain's cell (docs/SIZE_POLICY.md 0.10 uses 1e-6 relative as well)


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------------------------------------ the two policy arms of amendment A7
# P3 and P5 of the size study (docs/SIZE_POLICY.md 0.5), frozen in docs/REAL_SESSION_PREREG.md A7 with the values the study fitted on all FIT rows (results/sizepolicy/deployed_params.json: tau 80.0, h 20.0; a test
# pins them).  They are applied by the study's own function, `eval.size_policy.apply`; nothing of them is re-implemented here.
POLICY_PARAMS = {"P3": {"tau": 80.0}, "P5": {"h": 20.0}}


def policy_volumes(stock, carve, plane, hmed) -> tuple[float, float]:
    """(P3, P5) volumes in mL of one item from its shipped gate's volume `stock`, its forced-carve volume `carve`, its plane-closing volume `plane` and the median height of its points above the support `hmed`
    (mm).  A missing value (None) is a non-finite one: `size_policy.apply` replaces a non-finite carve or plane volume by the stock volume and keeps the stock volume for a non-finite height; every output is floored
    at 1 mL (the study's rules)."""
    from eval import size_policy as SP
    nan = float("nan")
    num = lambda v: nan if v is None else float(v)                    # noqa: E731
    vs, vc, vp = [num(stock)], [num(carve)], [num(plane)]
    return (float(SP.apply("P3", POLICY_PARAMS["P3"], vs, vc, vp)[0]), float(SP.apply("P5", POLICY_PARAMS["P5"], vs, vc, vp, hmed=[num(hmed)])[0]))


# ------------------------------------------------------------------------------------------------------------------------------ the descriptive arms of amendment A8
# E1 = plane closing, E2 = the forced carve, E3 = BL|w0.75, E4 = BL|w0.5 (docs/REAL_SESSION_PREREG.md A8; the blends are C1 and C3 of docs/VOL_DIAL.md A7).  They are functions of the three volumes of one
# row (`plane_ml`, `carve_ml`): nothing is re-run and nothing sealed is touched.  The registered primary arm, the reference of every comparison, is the shipped gate (`stock_ml`).
E_KEYS = ("e1", "e2", "e3", "e4")
E_LABELS = {"e1": "E1 plane closing", "e2": "E2 forced carve", "e3": "E3 blend, w = 0.75", "e4": "E4 blend, w = 0.5"}          # no "|" in a label: it would split a markdown table cell
E_WEIGHT = {"e3": 0.75, "e4": 0.5}                                # the weight w on plane closing: log V = w log F(V_plane) + (1 - w) log F(V_carve)
E_FLOOR_ML = 1.0                                                  # F(v) = max(v, 1 mL), inside the blends only (the plain E1 and E2 are not floored)
A8_REGISTERED = ("stock", "registered arm: shipped gate", "err_stock_pct")
A8_ARMS = (A8_REGISTERED,) + tuple((k, E_LABELS[k], f"err_{k}_pct") for k in E_KEYS)
QE_OUTCOMES = {"carve": "the carve is closer", "plane": "plane closing is closer", "tie": "not separable in this session",
               "one_plate": "not estimable (fewer than 2 plates)", "none": "no scored items"}


def blend_volume(plane, carve, w: float):
    """E3 / E4 of amendment A8: exp(w ln F(plane) + (1 - w) ln F(carve)), F(v) = max(v, 1 mL), the weight w on plane closing (the formula of `eval.voldial_r2a.log_blend`; a test pins the equality).  None when
    the plane or the carve volume is missing or not finite: a gap is not filled with the shipped gate's volume."""
    p, c = _num(plane), _num(carve)
    if p is None or c is None:
        return None
    return math.exp(w * math.log(max(p, E_FLOOR_ML)) + (1.0 - w) * math.log(max(c, E_FLOOR_ML)))


def arm_volumes(carve, plane) -> dict:
    """{"e1", "e2", "e3", "e4"} in mL of one item from its forced-carve and plane-closing volumes; None where an input is missing or not finite (E1 needs the plane volume, E2 the carve, E3 and E4 both)."""
    return {"e1": _num(plane), "e2": _num(carve), "e3": blend_volume(plane, carve, E_WEIGHT["e3"]), "e4": blend_volume(plane, carve, E_WEIGHT["e4"])}


def _close(a, b) -> bool:
    a, b = _num(a), _num(b)
    return a is not None and b is not None and math.isclose(a, b, rel_tol=REL_TOL, abs_tol=ABS_TOL)


def _atomic_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float))
    os.replace(tmp, path)


def _read_json(p: Path):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def tv_path(tv_root: Path, order: str, arm: str, sset: str, scan: str) -> Path:
    return Path(tv_root) / order / arm / sset / f"{scan}.json"


# ------------------------------------------------------------------------------------------------------------------------------ the forced-carve re-run
@contextlib.contextmanager
def forced_carve():
    """`foodscan.main.SETTINGS["volume"] = "carve"` for the calls inside (the run_meal volume mode of the chain is `auto`), with the plane-closing and height captures of the size-policy study on top
    (`eval.szp_run.captures`: pure additions to the item dicts, no volume changes).  Restored on exit, also after an exception."""
    from foodscan import main as M
    from eval.szp_run import captures
    saved = M.SETTINGS["volume"]
    M.SETTINGS["volume"] = "carve"
    try:
        with captures():
            yield
    finally:
        M.SETTINGS["volume"] = saved


def rerun_automatic(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str, work: Path) -> dict:
    """The raw run_meal result of the automatic-order cell (arm, scan) re-run under the forced carve, from the inputs the chain's own `eval.frozen_run.run_arm` uses: the A5 name set and counts and the
    two SAM 3 dumps (frozen chain) or the stored 8B names and the dump (shipped chain).  Nothing is written under `root`; A1 and the pricing are skipped (they do not touch a volume)."""
    from eval import frozen_config as C
    from eval import frozen_run as FR
    chain = C.ARM_SPEC[arm][1]
    cl, out = work / "scan", work / "out"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    if chain == "shipped":
        names_rec = json.loads((root / "names8b" / cap / f"{sd.name}.json").read_text())
        names_fn, dump = FR._names_fn(names_rec["items"]), root / "dump" / cap / f"{sd.name}.npz"
    elif chain == "frozen":
        names, counts, _ = FR.a5_name_list(root, cap, sd.name)
        if not names:
            raise RuntimeError("the chain's cell had no A5 names (naming failed)")
        dump = work / "dump_p8.npz"
        FR.build_p8_dump(root / "dump" / cap / f"{sd.name}.npz", root / "dumpb" / cap / f"{sd.name}.npz", dump, names, counts)
        names_fn = FR._names_fn([{"name": n} for n in names])
    else:
        raise ValueError(f"the readout covers the frozen and the shipped chain, not {arm} ({chain})")
    with forced_carve():
        _, raw = FR._run_main(sd, cl, out, poses, names_fn, dump)
    shutil.rmtree(work, ignore_errors=True)
    return raw


def rerun_masks_first(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str, work: Path) -> dict:
    """The raw run_meal result of the masks-first cell (family M, `eval.famm_run.run_main_masks`) re-run under the forced carve: the masks the automatic run of the same cell saved are given first, with
    the prompt names of that run.  The saved masks are copied by `run_main_masks`; nothing under `root` is opened for writing."""
    from eval import famm_run as FAMM
    auto, msrc, why = FAMM.load_auto(root, arm, sset, sd)
    if why is not None:
        raise RuntimeError(why)
    cl, out = work / "scan", work / "out"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    with forced_carve():
        _, raw = FAMM.run_main_masks(sd, cl, out, poses, msrc, auto.get("prompt_names"))
    shutil.rmtree(work, ignore_errors=True)
    return raw


RERUN = {"automatic": rerun_automatic, "masks-first": rerun_masks_first}


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def gate_info(res: dict | None) -> dict:
    c = ((res or {}).get("support") or {}).get("carve") or {}
    return {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")}


def cell_items(chain_res: dict, raw: dict) -> tuple[list[dict], dict]:
    """Per item of the CHAIN's result: its three volumes (stock = the chain's, carve = the forced re-run's `volume_ml`, plane = the captured plane-closing volume), the captured quantities and the
    identity checks.  Returns (items, {"n_chain", "n_rerun", "identity_ok"})."""
    rerun = {}
    for it in (raw or {}).get("items") or []:
        try:
            rerun[int(it["id"])] = it
        except (KeyError, TypeError, ValueError):
            continue
    used = gate_info(chain_res)["used"]
    out, ok_all = [], True
    for c in chain_res.get("items") or []:
        try:
            iid = int(c["id"])
        except (KeyError, TypeError, ValueError):
            iid = None
        r = rerun.get(iid)
        stock = _num(c.get("volume_pipeline_ml", c.get("volume_ml")))
        row = {"id": iid, "name": c.get("name"), "stock_ml": stock, "carve_ml": None, "plane_ml": None, "carve_available": None, "found_in_rerun": r is not None}
        if r is None:
            row.update(identity_ok=False, identity_why="the item id is not in the re-run")
        else:
            f = {k: r.get(k) for k in RAW_KEYS}
            carve, plane, env_c, env_r = _num(f["volume_ml"]), _num(f["volume_plane_ml"]), _num(c.get("volume_envelope_ml")), _num(f["volume_envelope_ml"])
            row.update(carve_ml=carve, plane_ml=plane, carve_available=f["volume_carved_ml"] is not None, envelope_ml=env_r, carved_ml=_num(f["volume_carved_ml"]), kind=f["kind"],
                       **{k: _num(f[k]) for k in ("carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2", "height_mm", "height_med_mm", "height_mean_mm")})
            why = []
            if not _close(env_c, env_r):
                why.append(f"envelope volume differs (chain {env_c}, re-run {env_r})")
            expect = "carve" if used else "plane"
            tgt = carve if used else plane
            if used is None:
                why.append("the chain's result has no gate decision")
            elif not _close(stock, tgt):
                why.append(f"the chain's volume {stock} is not the {'forced carve' if used else 'plane-closing'} volume {tgt} (gate chose {expect})")
            row.update(identity_ok=not why, identity_why="; ".join(why) or None)
        ok_all = ok_all and row["identity_ok"]
        out.append(row)
    return out, {"n_chain": len(out), "n_rerun": len(rerun), "identity_ok": ok_all and bool(out)}


def run_cell(order: str, arm: str, cap: str, sset: str, sd: Path, root: Path, m_root: Path, tv_root: Path, poses: str, rerun=None) -> dict:
    """One (order, arm, scan) cell: read the chain's result, re-run under the forced carve, join per item, write the tv file.  `status`: ok | skipped (the chain's cell has nothing to read: an error
    row, no item, no result: the reason is kept) ; an exception of the re-run is raised to the caller (stage_tv writes an error row and goes on)."""
    t0 = time.time()
    chain_path = (root if order == "automatic" else m_root) / "runs" / arm / sset / f"{sd.name}.json"
    chain = _read_json(chain_path)
    rec = {"scan": sd.name, "set": sset, "arm": arm, "cap": cap, "order": order, "chain_result": str(chain_path)}
    if chain is None:
        rec.update(status="skipped", reason="the chain's result file is absent or unreadable")
    elif "error" in chain:
        rec.update(status="skipped", reason="the chain's cell is an error row: " + str(chain["error"])[:160])
    elif not chain.get("items"):
        rec.update(status="skipped", reason=f"the chain's cell kept no item (status {chain.get('status')})")
    else:
        work = Path(tv_root) / "work" / order / arm / sd.name
        raw = (rerun or RERUN[order])(arm, cap, sset, sd, root, poses, work)
        items, chk = cell_items(chain, raw)
        rec.update(status="ok", gate_stock=gate_info(chain), gate_forced=gate_info(raw), items=items, **chk)
    rec["seconds"] = round(time.time() - t0, 1)
    _atomic_json(tv_path(tv_root, order, arm, sset, sd.name), rec)
    return rec


def stage_tv(root: Path, m_root: Path, tv_root: Path, arms: list[str], cap: str, poses: str, shard: int, nshards: int, retry_errors: bool = False) -> dict:
    """The cells of `arms` x both orders for every scan of ROOT/lists/<cap>.txt, a shard of them (a stride, like `frozen_run.stage_run`); resumable (a parsable tv file is done; an error row stays unless
    retry_errors); a failing cell is an error row of the readout, never a stop of the chain."""
    from eval import frozen_config as C
    from eval.frozen_gpu import read_units
    units = read_units(root, [cap])
    jobs = [(order, arm, c, sset, sd) for order in ORDERS for arm in arms for c, sset, sd in units]
    n = {"cells": 0, "done_before": 0, "ok": 0, "skipped": 0, "error": 0, "identity_failed": 0}
    for order, arm, c, sset, sd in jobs[shard::nshards]:
        f = tv_path(tv_root, order, arm, sset, sd.name)
        n["cells"] += 1
        old = _read_json(f)
        if old is not None and not (retry_errors and old.get("status") == "error"):
            n["done_before"] += 1
            continue
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                rec = run_cell(order, arm, c, sset, sd, root, m_root, tv_root, poses)
            n[rec["status"]] += 1
            if rec["status"] == "ok" and not rec.get("identity_ok"):
                n["identity_failed"] += 1
            print("tv", order, arm, c, sd.name, rec["status"], f"{rec['seconds']}s", "items", len(rec.get("items", [])), "identity", "ok" if rec.get("identity_ok") else "NOT-OK" if rec["status"] == "ok" else "-", flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            n["error"] += 1
            _atomic_json(f, {"scan": sd.name, "set": sset, "arm": arm, "cap": c, "order": order, "status": "error", "error": repr(e), "tb": traceback.format_exc()[-2000:]})
            print("ERROR tv", order, arm, c, sd.name, repr(e), flush=True)
    print("stage tv:", arms, f"cap {cap} shard {shard}/{nshards}", n, flush=True)
    return n


# ------------------------------------------------------------------------------------------------------------------------------ the local table
def read_tv(fetch: Path, order: str, arm: str, scan: str) -> dict | None:
    for f in sorted((Path(fetch) / "tv" / order / arm).glob(f"*/{scan}.json")):
        return _read_json(f)
    return None


def readout_rows(session: dict, fetch: Path) -> list[dict]:
    """One row per (stage order, scan, truth item) of the frozen pipeline: the truth, the matched item, the three volumes and their signed errors, the gate's decision, the identity flag and the
    captured quantities.  `status` says why a volume is missing (no result, item not found, readout missing / skipped / error)."""
    from collections import defaultdict
    from eval import realsession_driver as D
    from eval import realsession_guard as GD
    from eval import realsession_score as RS
    pairs: dict[str, list[dict]] = defaultdict(list)
    for p in session["pairs"]:
        pairs[p["scan_folder"]].append(p)
    rows: list[dict] = []
    for order, root_name in (("automatic", "root"), ("masks-first", "root_m")):
        results = D.read_session_results_real(Path(fetch) / root_name, session, arm_guided=ARM_OF_MODE["guided"], arm_free=ARM_OF_MODE["free"])
        how = "name" if (all(v.get("names_given", True) for v in results.values()) if results else True) else "hybrid"
        for sc in session["scans"]:
            truths = pairs.get(sc["scan_folder"], [])
            if not truths:
                continue
            arm = ARM_OF_MODE.get(sc["mode"], "FROZEN1")
            res = results.get(sc["scan_folder"])
            tv = read_tv(fetch, order, arm, sc["scan_folder"])
            tv_items = {}
            if tv and tv.get("status") == "ok":
                tv_items = {it["id"]: it for it in tv.get("items", []) if it.get("id") is not None}
            matched = GD.match_items(truths, res["items"], how) if (res is not None and not res.get("error")) else {}          # amendment A6: the registered matcher with the guard, the same identity as the registered tables
            for t in truths:
                p = matched.get(t["item_id"])
                row = {"order": order, "scan_folder": sc["scan_folder"], "plate_id": sc["plate_id"], "mode": sc["mode"], "repeat": sc["repeat"], "scan_valid": sc["valid"],
                       "item_id": t["item_id"], "food_name": t["food_name"], "shape_class": t["shape_class"], "vol_truth_ml": t["vol_truth_ml"], "valid_volume": t["valid_volume"],
                       "pred_name": None, "pred_item_id": None, "stock_ml": None, "carve_ml": None, "plane_ml": None, "p3_ml": None, "p5_ml": None,
                       "err_stock_pct": None, "err_carve_pct": None, "err_plane_pct": None, "err_p3_pct": None, "err_p5_pct": None, "gate_estimator": None, "sigma_mm": None, "carve_available": None, "identity_ok": None, "status": "ok",
                       **{f"{k}_ml": None for k in E_KEYS}, **{f"err_{k}_pct": None for k in E_KEYS}}
                if res is None or res.get("error"):
                    row["status"] = "no result" if res is None else f"runner error: {str(res['error'])[:80]}"
                elif p is None:
                    row["status"] = "item not found"
                else:
                    row.update(pred_name=p["name"], pred_item_id=p.get("item_id"), stock_ml=p["volume_ml"])
                    ti = tv_items.get(p.get("item_id"))
                    if tv is None:
                        row["status"] = "readout missing (no tv file)"
                    elif tv.get("status") == "error":
                        row["status"] = "readout error: " + str(tv.get("error"))[:80]
                    elif tv.get("status") != "ok":
                        row["status"] = "readout skipped: " + str(tv.get("reason"))[:80]
                    elif ti is None:
                        row["status"] = "readout missing (item id not in the tv file)"
                    else:
                        gs = tv.get("gate_stock") or {}
                        row.update(carve_ml=ti.get("carve_ml"), plane_ml=ti.get("plane_ml"), carve_available=ti.get("carve_available"), identity_ok=bool(ti.get("identity_ok")),
                                   gate_estimator=None if gs.get("used") is None else ("carve" if gs["used"] else "plane closing"), sigma_mm=gs.get("sigma_mm"))
                        for k in ("envelope_ml", "footprint_cm2", "height_mm", "height_med_mm", "kind"):
                            row[k] = ti.get(k)
                        if not row["identity_ok"]:
                            row["status"] = "identity check failed: " + str(ti.get("identity_why"))[:100]
                        elif p["volume_ml"] is not None and ti.get("stock_ml") is not None and not _close(p["volume_ml"], ti["stock_ml"]):
                            row["status"] = "readout row does not belong to the matched item (stock volume differs)"
                            row["identity_ok"] = False
                if row["status"] == "ok" and row["stock_ml"] is not None:                                   # amendment A7: the two policy arms, from the row's own three volumes and height
                    row["p3_ml"], row["p5_ml"] = policy_volumes(row["stock_ml"], row["carve_ml"], row["plane_ml"], row.get("height_med_mm"))
                if row["status"] == "ok":                                                                   # amendment A8: E1 to E4, from the row's own forced-carve and plane-closing volumes
                    row.update({f"{k}_ml": v for k, v in arm_volumes(row["carve_ml"], row["plane_ml"]).items()})
                if row["valid_volume"]:
                    for k, v in (("err_stock_pct", row["stock_ml"]), ("err_carve_pct", row["carve_ml"]), ("err_plane_pct", row["plane_ml"]), ("err_p3_pct", row["p3_ml"]), ("err_p5_pct", row["p5_ml"]),
                                 *((f"err_{e}_pct", row[f"{e}_ml"]) for e in E_KEYS)):
                        row[k] = RS.pct(v, row["vol_truth_ml"])
                for k in ("stock", "carve", "plane", "p3", "p5", *E_KEYS):
                    row[f"abs_err_{k}_pct"] = None if row[f"err_{k}_pct"] is None else abs(row[f"err_{k}_pct"])
                rows.append(row)
    return rows


ESTIMATORS = (("stock", "shipped gate", "err_stock_pct"), ("carve", "forced carving", "err_carve_pct"), ("plane", "plane closing", "err_plane_pct"),
              ("p3", "P3 size switch, tau = 80 mL (A7)", "err_p3_pct"), ("p5", "P5 height switch, h = 20 mm (A7)", "err_p5_pct"),
              ("e3", E_LABELS["e3"] + " (A8)", "err_e3_pct"), ("e4", E_LABELS["e4"] + " (A8)", "err_e4_pct"))          # E1 and E2 are the rows "plane closing" and "forced carving"


def _usable(rows: list[dict], order: str, mode: str | None = None) -> list[dict]:
    """The rows of a stage order (and scan mode) that enter the summaries: valid scan, valid truth volume, status ok, identity check passed."""
    return [r for r in rows if r["order"] == order and (mode is None or r["mode"] == mode) and r["scan_valid"] and r["valid_volume"] and r["status"] == "ok" and r["identity_ok"]]


def _item_means(used: list[dict], col: str) -> dict[tuple, float]:
    """Item error: {(plate_id, item_id): mean of `col` over the item's used scans}, the unit of the registered P1 and P2 (the free scans: one scan per item); rows without a value are skipped."""
    import numpy as np
    by_item: dict[tuple, list] = {}
    for r in used:
        if r[col] is not None:
            by_item.setdefault((r["plate_id"], r["item_id"]), []).append(r[col])
    return {k: float(np.mean(v)) for k, v in by_item.items()}


def summarize(rows: list[dict], boot: int, seed: int) -> dict:
    """Descriptive summary per (stage order, scan mode, estimator): the item error (mean over the item's valid guided scans; the free scans: one scan per item), mean signed and median absolute, with
    plate-clustered percentile intervals (the registered bootstrap).  Rows with a missing volume, an invalid scan, an invalid truth or a failed identity check are left out and counted."""
    import numpy as np
    from eval import realsession_score as RS
    out: dict = {"cells": {}, "counts": {}}
    for order in ORDERS:
        for mode in ("guided", "free"):
            sub = [r for r in rows if r["order"] == order and r["mode"] == mode]
            used = _usable(rows, order, mode)
            out["counts"][f"{order}/{mode}"] = {"rows": len(sub), "used": len(used), "no_result_or_not_found": sum(1 for r in sub if r["status"] in ("no result", "item not found") or r["status"].startswith("runner error")),
                                              "readout_missing_or_skipped_or_error": sum(1 for r in sub if r["status"].startswith(("readout missing", "readout skipped", "readout error"))),
                                              "identity_failed": sum(1 for r in sub if r["status"].startswith(("identity check failed", "readout row does not belong"))),
                                              "gate_carve": sum(1 for r in used if r["gate_estimator"] == "carve"), "gate_plane_closing": sum(1 for r in used if r["gate_estimator"] == "plane closing")}
            for est, label, col in ESTIMATORS:
                e = _item_means(used, col)
                vals, clusters = list(e.values()), [k[0] for k in e]
                cell = {"label": label, "n_items": len(vals), "n_plates": len(set(clusters)), "signed_mean": None, "abs_median": None}
                if vals:
                    cell["signed_mean"] = RS.cluster_bootstrap(vals, clusters, np.mean, boot, seed)
                    cell["abs_median"] = RS.cluster_bootstrap([abs(v) for v in vals], clusters, np.median, boot, seed)
                out["cells"][f"{order}/{mode}/{est}"] = cell
    return out


# ------------------------------------------------------------------------------------------------------------------------------ amendment A8: the read-outs of E1 to E4 and Q_E
def qe_outcome(ci: dict | None) -> str:
    """The label of the estimator question Q_E (A8 item 4) from the plate-clustered interval of the mean of |E1| - |E2| over the items: lower bound above 0 (E1's error is the larger): "the carve is closer";
    upper bound below 0: "plane closing is closer"; otherwise "not separable in this session" (a bound exactly at 0 includes 0).  No interval (fewer than 2 plates): "not estimable"; no item: "no scored items"."""
    if not ci or ci.get("est") is None:
        return QE_OUTCOMES["none"]
    lo, hi = ci.get("lo"), ci.get("hi")
    if lo is None or hi is None:
        return QE_OUTCOMES["one_plate"]
    if lo > 0:
        return QE_OUTCOMES["carve"]
    if hi < 0:
        return QE_OUTCOMES["plane"]
    return QE_OUTCOMES["tie"]


def paired_abs_diff(ea: dict, eb: dict, boot: int, seed: int) -> dict:
    """Mean over the items that have both an item error in `ea` and in `eb` of |ea| - |eb| (negative: a is closer to the measured volume than b), with the plate-clustered percentile bootstrap of the registered
    scorer (`realsession_score.cluster_bootstrap`: n = items, n_clusters = plates, lo / hi None below 2 plates, est None without an item)."""
    import numpy as np
    from eval import realsession_score as RS
    keys = sorted(set(ea) & set(eb))
    return RS.cluster_bootstrap([abs(ea[k]) - abs(eb[k]) for k in keys], [k[0] for k in keys], np.mean, boot, seed)


def _sd_entry(values: list[float]) -> dict:
    """Sample standard deviation (n - 1) of `values`; None below two values."""
    import numpy as np
    return {"n": len(values), "sd": float(np.std(values, ddof=1)) if len(values) >= 2 else None}


def _plate_means(e: dict) -> dict[str, float]:
    """{plate: mean over the plate's items of the item error} from {(plate, item): item error}."""
    import numpy as np
    by: dict[str, list] = {}
    for (plate, _item), v in e.items():
        by.setdefault(plate, []).append(v)
    return {p: float(np.mean(v)) for p, v in by.items()}


def scan_means(used: list[dict]) -> list[dict]:
    """One row per used scan: plate, mode, number of used items and, per arm of A8 (the registered arm included), the mean over the scan's items of the signed error (None for an arm without a value there)."""
    import numpy as np
    by: dict[str, dict] = {}
    for r in used:
        s = by.setdefault(r["scan_folder"], {"scan_folder": r["scan_folder"], "plate_id": r["plate_id"], "mode": r["mode"], "n_items": 0, "vals": {a: [] for a, _, _ in A8_ARMS}})
        s["n_items"] += 1
        for a, _, col in A8_ARMS:
            if r[col] is not None:
                s["vals"][a].append(r[col])
    return [{"scan_folder": s["scan_folder"], "plate_id": s["plate_id"], "mode": s["mode"], "n_items": s["n_items"],
             **{f"mean_err_{a}_pct": (float(np.mean(v)) if v else None) for a, v in s["vals"].items()}} for s in by.values()]


def item_table(used: list[dict], order: str, mode: str) -> list[dict]:
    """The rows of `a8_arms_items.csv` for one (stage order, scan mode): one per (plate, item), with the number of its used scans and its item error (mean over those scans) of the registered arm and of E1 to E4."""
    means = {a: _item_means(used, col) for a, _, col in A8_ARMS}
    names: dict[tuple, str] = {}
    nscans: dict[tuple, int] = {}
    for r in used:
        k = (r["plate_id"], r["item_id"])
        names.setdefault(k, r.get("food_name"))
        nscans[k] = nscans.get(k, 0) + 1
    keys = sorted({k for m in means.values() for k in m})
    return [{"order": order, "mode": mode, "plate_id": k[0], "item_id": k[1], "food_name": names[k], "n_scans": nscans[k], **{f"item_err_{a}_pct": means[a].get(k) for a, _, _ in A8_ARMS}} for k in keys]


def summarize_a8(rows: list[dict], boot: int, seed: int) -> dict:
    """The read-outs of amendment A8 (docs/REAL_SESSION_PREREG.md A8, descriptive, no claim): per (stage order, scan mode) and per arm (the registered shipped gate, E1 to E4) the item count, the mean signed
    error and the median absolute error of the item errors with plate-clustered percentile intervals, and the paired difference of the absolute item errors against the registered arm (arm minus registered);
    the estimator question Q_E (mean of |E1| - |E2| with its interval and the label `qe_outcome`); per stage order the scan-level means and the standard deviations between scans and between plates.  The rows
    that enter are those of `summarize` (valid scan, valid truth, status ok, identity ok)."""
    import numpy as np
    from eval import realsession_score as RS
    ref = A8_REGISTERED[0]
    out: dict = {"registered_arm": A8_REGISTERED[1], "arms": [a for a, _, _ in A8_ARMS], "cells": {}, "scan_effect": {}, "items": [], "scans": []}
    for order in ORDERS:
        plate_means: dict[str, dict] = {}
        for mode in ("guided", "free"):
            used = _usable(rows, order, mode)
            e = {a: _item_means(used, col) for a, _, col in A8_ARMS}
            plate_means[mode] = {a: _plate_means(e[a]) for a, _, _ in A8_ARMS}
            cell: dict = {"n_rows_used": len(used), "gaps": {a: sum(1 for r in used if r[col] is None) for a, _, col in A8_ARMS}, "arms": {}}      # gaps: used rows without a value for the arm, left out and counted
            for a, label, _ in A8_ARMS:
                vals, clusters = list(e[a].values()), [k[0] for k in e[a]]
                c = {"label": label, "n_items": len(vals), "n_plates": len(set(clusters)), "signed_mean": None, "abs_median": None, "paired_abs_diff_vs_registered": None}
                if vals:
                    c["signed_mean"] = RS.cluster_bootstrap(vals, clusters, np.mean, boot, seed)
                    c["abs_median"] = RS.cluster_bootstrap([abs(v) for v in vals], clusters, np.median, boot, seed)
                    if a != ref:
                        c["paired_abs_diff_vs_registered"] = paired_abs_diff(e[a], e[ref], boot, seed)
                cell["arms"][a] = c
            d = paired_abs_diff(e["e1"], e["e2"], boot, seed)
            cell["qe"] = {"n_items": d["n"], "n_plates": d["n_clusters"], "abs_diff_e1_minus_e2": d, "outcome": qe_outcome(d)}
            out["cells"][f"{order}/{mode}"] = cell
            out["items"] += item_table(used, order, mode)
        sc = scan_means(_usable(rows, order))
        vals_of = lambda a, scans: [s[f"mean_err_{a}_pct"] for s in scans if s[f"mean_err_{a}_pct"] is not None]      # noqa: E731
        sd = {"scans_all": {a: _sd_entry(vals_of(a, sc)) for a in out["arms"]},
              "scans_guided": {a: _sd_entry(vals_of(a, [s for s in sc if s["mode"] == "guided"])) for a in out["arms"]},
              "scans_free": {a: _sd_entry(vals_of(a, [s for s in sc if s["mode"] == "free"])) for a in out["arms"]},
              "plates_guided": {a: _sd_entry(list(plate_means["guided"][a].values())) for a in out["arms"]},
              "plates_free": {a: _sd_entry(list(plate_means["free"][a].values())) for a in out["arms"]}}
        out["scan_effect"][order] = {"scans": sc, "sd": sd, "plate_means": plate_means}
        out["scans"] += [{"order": order, **s} for s in sc]
    return out


def _fmt(d: dict | None) -> str:
    if not d or d.get("est") is None:
        return "n/a"
    lo, hi = d.get("lo"), d.get("hi")
    return f"{d['est']:+.1f}" + ("" if lo is None else f" [{lo:+.1f}, {hi:+.1f}]")


def _fmt_abs(d: dict | None) -> str:
    if not d or d.get("est") is None:
        return "n/a"
    lo, hi = d.get("lo"), d.get("hi")
    return f"{d['est']:.1f}" + ("" if lo is None else f" [{lo:.1f}, {hi:.1f}]")


def _fmt1(x) -> str:
    return "n/a" if x is None else f"{x:+.1f}"


def a8_markdown(a8: dict, primary_order: str | None) -> list[str]:
    """The section "Amendment A8" of THREE_VOLUMES.md (lines): the arms and what they are, per stage order the arm table and the Q_E table, then the scan-level effect.  Descriptive, no claim."""
    arms = a8["arms"]
    lab = {k: l for k, l, _ in A8_ARMS}
    L = ["## Amendment A8: descriptive secondary arms E1 to E4 and the estimator question Q_E", "",
         "`docs/REAL_SESSION_PREREG.md` A8 (the planner's text and the worker's reading): **secondary and descriptive; no claim, no band, no verdict; nothing here rescues or vetoes a registered claim.** "
         "Four arms are computed from the volumes of the same row (same scan, same matched item, same identity check) next to the registered primary arm, the shipped gate: **E1** plane closing (`plane_ml`), "
         "**E2** the forced carve (`carve_ml`), **E3** the blend log V = 0.75 log F(V_plane) + 0.25 log F(V_carve) and **E4** the blend with weight 0.5 (the geometric mean), F(v) = max(v, 1 mL). "
         "**E5 and E6 (blends with the silhouette-vote carve) are not computed** (worker's reading, point 7). Item error = mean over the item's valid guided scans (free scans: one scan per item); the intervals resample plates "
         "(the registered percentile bootstrap: a companion interval, not the t interval that decides the claims). Paired difference = abs(item error of the arm) - abs(item error of the registered arm) over the items "
         "that have both: **negative = the arm is closer to the measured volume than the registered arm**. Q_E: mean of abs(E1) - abs(E2) over the items: interval above 0 = \"the carve is closer\", below 0 = "
         "\"plane closing is closer\", else \"not separable in this session\"; a row is the **Q_E read-out** only for the guided scans in the primary order (A3), every other row is descriptive.", ""]
    for order in ORDERS:
        role = "primary order (A3)" if order == primary_order else ("sensitivity order (A3)" if primary_order else "")
        L += [f"### A8, {order} order" + (f" ({role})" if role else ""), "",
              "| scans | arm | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] | paired difference of absolute errors, arm minus registered arm, points [95 % CI] |", "|---|---|---|---|---|---|---|"]
        for mode in ("guided", "free"):
            for a in arms:
                c = a8["cells"][f"{order}/{mode}"]["arms"][a]
                diff = "reference" if a == A8_REGISTERED[0] else _fmt(c["paired_abs_diff_vs_registered"])
                L.append(f"| {mode} | {c['label']} | {c['n_items']} | {c['n_plates']} | {_fmt(c['signed_mean'])} | {_fmt_abs(c['abs_median'])} | {diff} |")
        L += ["", "Used rows without a value for the arm (a missing forced-carve or plane-closing volume: left out of the arms that need it, never filled in): " + "; ".join(
              f"{mode}: " + ", ".join(f"{lab[a].split(' ')[0] if a != A8_REGISTERED[0] else 'registered'} {a8['cells'][f'{order}/{mode}']['gaps'][a]}" for a in arms) for mode in ("guided", "free")) + ".", "",
              "Estimator question Q_E (plane closing E1 against the forced carve E2; the mean signed errors are those of the arm table):", "",
              "| scans | items | plates | mean signed error E1, % [95 % CI] | mean signed error E2, % [95 % CI] | mean of abs(E1) - abs(E2), points [95 % CI] | outcome |", "|---|---|---|---|---|---|---|"]
        for mode in ("guided", "free"):
            cell = a8["cells"][f"{order}/{mode}"]
            readout = order == primary_order and mode == "guided"
            L.append(f"| {mode}{' (**Q_E read-out**)' if readout else ' (descriptive)'} | {cell['qe']['n_items']} | {cell['qe']['n_plates']} | {_fmt(cell['arms']['e1']['signed_mean'])} | "
                     f"{_fmt(cell['arms']['e2']['signed_mean'])} | {_fmt(cell['qe']['abs_diff_e1_minus_e2'])} | {cell['qe']['outcome']} |")
        eff = a8["scan_effect"][order]
        L += ["", f"Scan-level effect, {order} order: the mean over each scan's items of the signed error, %", "",
              "| scan | plate | mode | items | " + " | ".join(lab[a] for a in arms) + " |", "|---|---|---|---|" + "---|" * len(arms)]
        for sc in eff["scans"]:
            L.append(f"| {sc['scan_folder']} | {sc['plate_id']} | {sc['mode']} | {sc['n_items']} | " + " | ".join(_fmt1(sc[f"mean_err_{a}_pct"]) for a in arms) + " |")
        L += ["", "Spread of those means (sample standard deviation, points; n/a below two units):", "",
              "| spread | units | " + " | ".join(lab[a] for a in arms) + " |", "|---|---|" + "---|" * len(arms)]
        for key, text in (("scans_all", "between scans, all used scans"), ("scans_guided", "between scans, guided"), ("scans_free", "between scans, free"),
                          ("plates_guided", "between plates, guided (plate mean of the item errors)"), ("plates_free", "between plates, free (plate mean of the item errors)")):
            ent = eff["sd"][key]
            L.append(f"| {text} | {ent[A8_REGISTERED[0]]['n']} | " + " | ".join("n/a" if ent[a]["sd"] is None else f"{ent[a]['sd']:.1f}" for a in arms) + " |")
        L.append("")
    L += ["Per-item values (item error of the registered arm and of E1 to E4): `a8_arms_items.csv`; per-scan means: `a8_arms_scans.csv`; per-row values (the arms' volumes and signed errors of every scan and item): the columns `e1_ml` to "
          "`abs_err_e4_pct` of `three_volumes.csv`.", ""]
    return L


REFERENCE_WORDING = {
    "displacement": "the displacement truth",
    "density": "the reference volume of the SAMPLE sheets (weighed mass over handbook density, **not** a displacement measurement: the two real scans have no displacement volume)",
}


def markdown(rows: list[dict], summ: dict, label: str, primary_order: str | None, reference: str = "displacement") -> str:
    """`reference`: how the sheets' volume was obtained: "displacement" (the session: the registered truth) or "density" (the rehearsal's SAMPLE sheets: weighed mass over handbook density).  The wording of the
    file follows it; for "displacement" the text is the one this function always wrote."""
    if reference not in REFERENCE_WORDING:
        raise ValueError(f"reference must be one of {sorted(REFERENCE_WORDING)}, got {reference!r}")
    L = [f"# Three-volume readout: {label}", ""]
    if reference == "density":
        L += ["**REHEARSAL: the reference volumes below are density-derived** (weighed mass over the handbook density of the food), **not water-displacement volumes**; `vol_truth_ml` in `three_volumes.csv` is that reference. "
              "Errors against it are errors against a quotient of two other numbers, not against a measured volume.", ""]
    L += ["Amendment A3 point 6 (`docs/REAL_SESSION_PREREG.md`): **secondary, descriptive, no claim attached.** Three volumes of the SAME run of the frozen pipeline (FROZEN1 on guided, SEG on free scans) next to "
         f"{REFERENCE_WORDING[reference]}: the **shipped gate's** volume (what the chain reported), the **forced space-carving** volume and the **plane-closing** volume with the underside correction "
         "(`eval.realsession_threevol`; every row is tied to the chain's own number by an identity check, a failing cell is flagged and left out of the summaries). "
         "Signed error = 100 (V - V_truth) / V_truth; item error = mean over the item's valid guided scans (free scans: one scan per item); the intervals resample plates "
         "(the registered percentile bootstrap) and are descriptive, not a decision interval. **Any split of these rows by item size made after the session numbers are seen is exploratory; a volume policy "
         "counts as a pre-registered secondary arm only if it was frozen and listed in a dated addendum before the first session scan (A3 point 6).** Two policies are such arms, frozen in amendment A7: "
         "**P3** (the plane-closing volume if the item's forced-carve volume is below 80 mL, otherwise the shipped gate's volume) and **P5** (the plane-closing volume if the median height of the item's points above the "
         "support is below 20 mm, otherwise the shipped gate's volume), applied by `eval.size_policy.apply` with the values the size study fitted (`results/sizepolicy/deployed_params.json`). **Status: not adopted by the "
         "development study (`docs/SIZE_POLICY.md` section 3); exploratory candidates; on the session they are descriptive secondary arms: signed and absolute error per item next to the shipped volume, no claim, no band.**", ""]
    for order in ORDERS:
        role = "primary order (A3)" if order == primary_order else ("sensitivity order (A3)" if primary_order else "")
        L += [f"## {order} order" + (f" ({role})" if role else ""), "",
              "| scans | estimator | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] |", "|---|---|---|---|---|---|"]
        for mode in ("guided", "free"):
            for est, lab, _ in ESTIMATORS:
                c = summ["cells"][f"{order}/{mode}/{est}"]
                L.append(f"| {mode} | {lab} | {c['n_items']} | {c['n_plates']} | {_fmt(c['signed_mean'])} | {_fmt_abs(c['abs_median'])} |")
        L.append("")
        for mode in ("guided", "free"):
            k = summ["counts"][f"{order}/{mode}"]
            L.append(f"* {mode}: {k['rows']} (scan, item) rows, {k['used']} used; gate chose carving in {k['gate_carve']} and plane closing in {k['gate_plane_closing']} of the used rows; "
                     f"{k['no_result_or_not_found']} without a result or item, {k['readout_missing_or_skipped_or_error']} with the readout missing, skipped or failed, {k['identity_failed']} failing the identity check.")
        L.append("")
    if summ.get("a8"):
        L += a8_markdown(summ["a8"], primary_order)
    L += ["Per-row values (the three volumes, the three signed errors, the gate's decision and depth-noise estimate, the captured item quantities): `three_volumes.csv`; every row that is not `ok` says why in its `status`.", ""]
    return "\n".join(L)


ROW_FIELDS = ["order", "scan_folder", "plate_id", "mode", "repeat", "scan_valid", "item_id", "food_name", "shape_class", "vol_truth_ml", "valid_volume", "pred_name", "pred_item_id", "stock_ml", "carve_ml",
              "plane_ml", "p3_ml", "p5_ml", "err_stock_pct", "err_carve_pct", "err_plane_pct", "err_p3_pct", "err_p5_pct", "abs_err_stock_pct", "abs_err_carve_pct", "abs_err_plane_pct", "abs_err_p3_pct", "abs_err_p5_pct",
              "gate_estimator", "sigma_mm", "carve_available", "identity_ok", "envelope_ml", "footprint_cm2", "height_mm", "height_med_mm", "kind", "status",
              *(f"{k}_ml" for k in E_KEYS), *(f"err_{k}_pct" for k in E_KEYS), *(f"abs_err_{k}_pct" for k in E_KEYS)]                          # amendment A8: appended, so every older column keeps its position
A8_ITEM_FIELDS = ["order", "mode", "plate_id", "item_id", "food_name", "n_scans", *(f"item_err_{a}_pct" for a, _, _ in A8_ARMS)]
A8_SCAN_FIELDS = ["order", "scan_folder", "plate_id", "mode", "n_items", *(f"mean_err_{a}_pct" for a, _, _ in A8_ARMS)]


def write_readout(session: dict, fetch: Path, out: Path, label: str = "session", boot: int | None = None, seed: int | None = None, primary_order: str | None = None,
                  reference: str = "displacement") -> dict:
    """rows -> three_volumes.csv / .json / THREE_VOLUMES.md under `out`, and (amendment A8) a8_arms_items.csv / a8_arms_scans.csv.  Returns {"rows", "summary"}; the A8 read-outs are `summary["a8"]`.
    `reference` = how the sheets' volumes were obtained (see `markdown`)."""
    from eval import realsession_score as RS
    boot = RS.BOOT_B if boot is None else boot
    seed = RS.BOOT_SEED if seed is None else seed
    rows = readout_rows(session, fetch)
    summ = summarize(rows, boot, seed)
    summ["a8"] = summarize_a8(rows, boot, seed)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "three_volumes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ROW_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    for name, fields, key in (("a8_arms_items.csv", A8_ITEM_FIELDS, "items"), ("a8_arms_scans.csv", A8_SCAN_FIELDS, "scans")):
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(summ["a8"][key])
    (out / "three_volumes.json").write_text(json.dumps(summ, indent=1, default=float))
    (out / "THREE_VOLUMES.md").write_text(markdown(rows, summ, label, primary_order, reference))
    return {"rows": rows, "summary": summ}


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--root", type=Path, required=True)
    r.add_argument("--m-root", type=Path, required=True)
    r.add_argument("--tv-root", type=Path, required=True)
    r.add_argument("--arms", required=True)
    r.add_argument("--cap", required=True)
    r.add_argument("--poses", default="arkit")
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    r.add_argument("--retry-errors", action="store_true")
    t = sub.add_parser("table")
    t.add_argument("--fetch", type=Path, required=True)
    t.add_argument("--items", type=Path, required=True)
    t.add_argument("--scans", type=Path, required=True)
    t.add_argument("--plates", type=Path)
    t.add_argument("--scans-root", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--label", default="session")
    t.add_argument("--boot", type=int)
    t.add_argument("--primary-order", choices=ORDERS)
    t.add_argument("--reference", choices=sorted(REFERENCE_WORDING), default="displacement", help="how the sheets' volumes were obtained: displacement (the session) or density (the rehearsal's SAMPLE sheets)")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        if a.root.resolve() == a.tv_root.resolve() or a.m_root.resolve() == a.tv_root.resolve():
            raise SystemExit("FATAL: the readout root must not be the chain's own root (the chain's results are only read)")
        stage_tv(a.root, a.m_root, a.tv_root, [x for x in a.arms.split(",") if x], a.cap, a.poses, a.shard, a.nshards, a.retry_errors)
        return 0
    from eval import realsession_sheet as sheet
    session = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    res = write_readout(session, a.fetch, a.out, a.label, a.boot, None, a.primary_order, a.reference)
    print(f"three-volume readout: {len(res['rows'])} rows written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
