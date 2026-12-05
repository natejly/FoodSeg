"""szp_real: the four real item-scan cells of the size-policy study (docs/SIZE_POLICY.md section 0.8, guard 3) with the same captured quantities as the simulated rows.

    python -m eval.szp_real run --scan DIR --masks-from ROOT --out OUT [--work DIR]

The two weighed real scans of the realcheck track (20261017_212836 white plate, 20261017_213105 paper towel; items kiwi 90.5 mL and sweet potato 252 mL by weight / handbook density, NOT measured
volumes), ALL frames, the stored SAM 3 masks with the oracle names of `eval.realcheck_run.NAMES`, the realcheck run_meal call (shipped defaults, ARKit poses, merge by name, no VLM, learned correction
OFF).  Per scan two runs: volume = auto (stock) and volume = carve (forced).  This is `eval.corrfit_dual_real.run_one` for n = all, with the median / mean item height above the support captured
next to the plane-closing volume (as `eval.szp_run.captures`), because the committed real cells (results/corrfit_real/real_cells.csv) hold no such column.  The stock cells must reproduce the
committed cells (`check` below: 1e-6 mL = PASS).
Output OUT/<scan>__nall_p0_<auto|carve>.json (same keys as eval.corrfit_dual_real plus height_med_mm / height_mean_mm per item).

    python -m eval.szp_real check --runs OUT --cells results/corrfit_real/real_cells.csv      compare the stock / carve / plane volumes of the all-frame cells with the committed ones
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

from eval import realcheck_run as RR
from eval.corrfit_dual_real import ITEM_KEYS
from eval.szp_run import CAPTURE_KEYS, captures


def run_one(sc: Path, mode: str, masks_from: Path, work_root: Path) -> dict:
    from foodscan.run_meal import run
    N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
    pos = RR.subset_positions(N, None, 0, 4)
    work = work_root / f"{sc.name}__nall_p0_{mode}"
    msrc = masks_from / sc.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(sc, msrc, work, pos)
    t0 = time.time()
    try:
        with captures():
            r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    c = ((r.get("support") or {}).get("carve")) or {}
    return {"scan": sc.name, "n": "all", "phase": 0, "mode": mode, "n_frames": len(idx), "seconds": round(time.time() - t0, 1),
            "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "items": [{"name": it["name"], **{k: it.get(k) for k in ITEM_KEYS + CAPTURE_KEYS}} for it in r.get("items", [])],
            "pipeline_version": r.get("pipeline_version")}


def cmd_run(a) -> None:
    a.out.mkdir(parents=True, exist_ok=True)
    for mode in ("auto", "carve"):
        f = a.out / f"{a.scan.name}__nall_p0_{mode}.json"
        if f.exists():
            continue
        try:
            r = run_one(a.scan, mode, a.masks_from, a.work)
        except Exception as e:                                                                # noqa: BLE001
            r = {"scan": a.scan.name, "n": "all", "phase": 0, "mode": mode, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        f.write_text(json.dumps(r, indent=1, default=str))
        print(a.scan.name, mode, r.get("gate"), [(i["name"], round(i["volume_ml"], 3)) for i in r.get("items", [])], flush=True)


def check(runs: Path, cells_csv: Path, tol_ml: float = 1e-6) -> dict:
    """Stock (auto), forced carve and plane volumes of every all-frame cell against the committed cells (matched by scan and item name)."""
    import csv
    pub = {(r["scan"], r["item"]): r for r in csv.DictReader(open(cells_csv)) if r["n"] == "all"}
    out = {"cells": 0, "max_abs_ml": 0.0, "bad": [], "missing": []}
    for (scan, item), r in pub.items():
        got = {}
        for mode in ("auto", "carve"):
            fs = sorted(Path(runs).glob(f"{scan}*__nall_p0_{mode}.json"))
            if not fs:
                out["missing"].append(f"{scan} {mode}")
                continue
            j = json.loads(fs[0].read_text())
            if "error" in j:
                out["missing"].append(f"{scan} {mode}: {j['error'][:80]}")
                continue
            got[mode] = {i["name"]: i for i in j["items"]}
        if "auto" not in got or "carve" not in got or item not in got["auto"] or item not in got["carve"]:
            continue
        pairs = {"stock_ml": got["auto"][item]["volume_ml"], "carve_ml": got["carve"][item]["volume_ml"], "plane_ml": got["auto"][item]["volume_plane_ml"]}
        out["cells"] += 1
        for k, v in pairs.items():
            d = abs(float(v) - float(r[k]))
            out["max_abs_ml"] = max(out["max_abs_ml"], d)
            if d > tol_ml:
                out["bad"].append(f"{scan} {item} {k}: now {float(v):.9f} committed {float(r[k]):.9f}")
    out["status"] = "PASS" if out["cells"] == len(pub) and not out["bad"] and not out["missing"] else "STOP"
    return out


def real_cells(runs: Path, cells_csv: Path):
    """The four all-frame real cells as a DataFrame for guard 3 of docs/SIZE_POLICY.md 0.8: scan, item, vs (stock volume), vc (forced-carve volume), vp (plane closing), hmed (median item height
    above the support, mm; from the stock run) and truth_ml (weighed mass over handbook density; read from the committed cells)."""
    import csv

    import pandas as pd
    pub = {(r["scan"], r["item"]): float(r["truth_ml"]) for r in csv.DictReader(open(cells_csv)) if r["n"] == "all"}
    rows = []
    for (scan, item), truth in sorted(pub.items()):
        got = {}
        for mode in ("auto", "carve"):
            fs = sorted(Path(runs).glob(f"{scan}*__nall_p0_{mode}.json"))
            if not fs:
                raise FileNotFoundError(f"no {mode} run of {scan} under {runs}")
            j = json.loads(fs[0].read_text())
            if "error" in j:
                raise RuntimeError(f"{scan} {mode}: {j['error']}")
            got[mode] = {i["name"]: i for i in j["items"]}
        a, c = got["auto"][item], got["carve"][item]
        rows.append({"scan": scan, "item": item, "vs": a["volume_ml"], "vc": c["volume_ml"], "vp": a["volume_plane_ml"], "hmed": a.get("height_med_mm"), "truth_ml": truth})
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--scan", type=Path, required=True)
    r.add_argument("--masks-from", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--work", type=Path, default=Path("/tmp/szp_real_work"))
    c = sp.add_parser("check")
    c.add_argument("--runs", type=Path, required=True)
    c.add_argument("--cells", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cmd_run(a)
    else:
        res = check(a.runs, a.cells)
        print(json.dumps(res, indent=1))
        raise SystemExit(0 if res["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
