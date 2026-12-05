"""szp_identity: the identity gate of the size-policy study (docs/SIZE_POLICY.md section 0.10): the stock volume of the new dual rows must reproduce the PUBLISHED volumes of the same scenes, item by item.

    python -m eval.szp_identity preflight --pre DIR --out OUT [--rows results/confirm/main/rows_items.csv --scenes results/confirm/main/rows_scenes.csv]
    python -m eval.szp_identity sealed    --items ITEMS.csv --scenes SCENES.csv [--rows ... --scenes-pub ...] --out FILE
    python -m eval.szp_identity valid     --items ITEMS.csv --rows results/frozen/val/rows_items.csv [--scenes-pub results/frozen/val/rows_scenes.csv] --out FILE
    python -m eval.szp_identity lowring   --items ITEMS.csv --lowring results/lowring/dev/items.csv --out FILE

Published sources: the GT-mask arms GTM_T0 / GTM_T2 of the sealed run (results/confirm/main/rows_items.csv, column V_hat; rows_scenes.csv carve_used / refine_*), the same arms of the validation
table (results/frozen/val), and the rung-B items of the low-ring study (results/lowring/dev/items.csv: V = gt_ml + total_ml).
Grading (the planner's rule): every published found item must exist in the new rows; the largest |V_new - V_published| <= 1e-6 mL = PASS; the largest relative difference <= 0.1 % = PASS_DRIFT (noted);
anything else = STOP.  The gate path (carve / plane closing) must agree scene by scene, the true volume must agree to 1e-9 mL, and the pose-refinement mode must agree; a disagreement is STOP.
The preflight command grades the cells of the pre-flight job for each entry of eval.szp_run (`meal`, `main`) and writes OUT/ENTRY with the first entry that passes (and OUT/preflight/identity_<entry>.json);
it also requires that the FORCED carve volume equals the stock volume on every gate-on scene of the pre-flight (run with --force-all) to 1e-6 relative.  Exit 0 when an entry passed, 1 otherwise.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import pandas as pd

TOL_ABS_ML = 1e-6
TOL_REL = 1e-3
TOL_TRUE_ML = 1e-9
ENTRY_ORDER = ("meal", "main")


# ------------------------------------------------------------------ published tables
def load_sealed(rows_csv: Path, scenes_csv: Path | None, arm: str) -> dict:
    """{(scene, gid): {v, vtrue, found, row_item, path}} of one arm of a frozen-runner rows file (rows_items.csv + rows_scenes.csv)."""
    path = {}
    refine = {}
    if scenes_csv is not None and Path(scenes_csv).exists():
        for r in csv.DictReader(open(scenes_csv)):
            if r["arm"] == arm:
                path[r["scene"]] = {"carve_used": str(r["carve_used"]).lower() == "true", "refine_mode": r.get("refine_mode") or None,
                                    "refine_gain_all": r.get("refine_gain_all"), "refine_gain_obj": r.get("refine_gain_obj")}
                refine[r["scene"]] = path[r["scene"]]
    out = {}
    for r in csv.DictReader(open(rows_csv)):
        if r["arm"] != arm:
            continue
        out[(r["scene"], int(r["gid"]))] = {"v": float(r["V_hat"]), "vtrue": float(r["V_g"]), "found": int(r["found"]), "row_item": int(r["row_item"]) if r["row_item"] not in ("", "None") else None,
                                            "scene_info": path.get(r["scene"])}
    return out


def load_lowring(items_csv: Path, arm: str, rung: str = "B") -> dict:
    out = {}
    for r in csv.DictReader(open(items_csv)):
        if r["arm"] == arm and r["rung"] == rung:
            out[(r["scene"], int(r["id"]))] = {"v": float(r["gt_ml"]) + float(r["total_ml"]), "vtrue": float(r["gt_ml"]), "found": 1, "row_item": int(r["id"]), "scene_info": {"carve_used": r["path"] == "carve"}}
    return out


# ------------------------------------------------------------------ the comparison
def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def compare(items: pd.DataFrame, scenes: pd.DataFrame | None, pub: dict, expect_scenes=None, tol_abs: float = TOL_ABS_ML, tol_rel: float = TOL_REL) -> dict:
    """Grade the new rows of ONE capture against the published items of the same capture.  `items` = eval.szp_collect items of one celltag.  Only the published scenes that have new rows are graded;
    `expect_scenes` (an iterable of scene ids that MUST have new rows: the cells that were submitted) makes a scene without new rows (failed or missing cell) a STOP."""
    have = set(items["scene"].astype(str)) if len(items) else set()
    pscenes = sorted({s for s, _ in pub})
    graded = [s for s in pscenes if s in have]
    expect = sorted(set(expect_scenes)) if expect_scenes is not None else []
    rep = {"n_scenes_published": len(pscenes), "n_scenes_graded": len(graded), "n_items": 0, "max_abs_ml": 0.0, "max_rel": 0.0, "max_true_abs_ml": 0.0, "missing": [], "path_mismatch": [], "refine_mismatch": [],
           "scenes_without_new_rows": [s for s in expect if s not in have], "expected_not_published": [s for s in expect if s not in set(pscenes)], "unpublished_new_items": []}
    idx = {(str(r.scene), int(r.item_id)): r for r in items.itertuples(index=False)} if len(items) else {}
    worst = None
    for (sc, gid), p in pub.items():
        if sc not in have or not p["found"]:
            continue
        iid = p["row_item"] if p["row_item"] is not None else gid
        r = idx.get((sc, iid))
        if r is None:
            rep["missing"].append(f"{sc}:{gid}")
            continue
        v_new = _num(r.geom_vol_ml)                                  # the stock run's item volume_ml (corrfit_run.build_rows: v_pipe)
        d = abs(v_new - p["v"])
        rel = d / max(abs(p["v"]), 1e-9)
        dt = abs(_num(r.true_vol_ml) - p["vtrue"])
        rep["n_items"] += 1
        rep["max_abs_ml"] = max(rep["max_abs_ml"], d if math.isfinite(d) else float("inf"))
        rep["max_rel"] = max(rep["max_rel"], rel if math.isfinite(rel) else float("inf"))
        rep["max_true_abs_ml"] = max(rep["max_true_abs_ml"], dt if math.isfinite(dt) else float("inf"))
        if worst is None or d > worst[0]:
            worst = (d, f"{sc}:{gid}", v_new, p["v"])
    pub_ids = {(sc, (p["row_item"] if p["row_item"] is not None else gid)) for (sc, gid), p in pub.items() if sc in have and p["found"]}
    for (sc, iid), r in idx.items():
        if sc in set(graded) and (sc, iid) not in pub_ids:
            rep["unpublished_new_items"].append(f"{sc}:{iid}")
    # gate path and refinement record, scene by scene
    if scenes is not None and len(scenes):
        by = {}
        for r in scenes.itertuples(index=False):
            by[str(r.scene)] = r
        for sc in graded:
            info = next((p["scene_info"] for (s, _), p in pub.items() if s == sc and p["scene_info"]), None)
            r = by.get(sc)
            if info is None or r is None:
                continue
            used = bool(getattr(r, "gate_used", False))
            if used != bool(info["carve_used"]):
                rep["path_mismatch"].append(f"{sc}: new carve_used {used}, published {info['carve_used']}")
            mode = getattr(r, "refine_mode", None)
            if info.get("refine_mode") not in (None, "") and mode is not None and str(mode) != str(info["refine_mode"]):
                rep["refine_mismatch"].append(f"{sc}: new refine mode {mode}, published {info['refine_mode']}")
    rep["worst_item"] = {"item": worst[1], "new_ml": worst[2], "published_ml": worst[3]} if worst else None
    ok_cover = (not rep["missing"] and not rep["path_mismatch"] and not rep["refine_mismatch"] and not rep["scenes_without_new_rows"] and not rep["expected_not_published"]
                and rep["n_items"] > 0)
    if ok_cover and rep["max_true_abs_ml"] <= TOL_TRUE_ML and rep["max_abs_ml"] <= tol_abs:
        rep["status"] = "PASS"
    elif ok_cover and rep["max_true_abs_ml"] <= TOL_TRUE_ML and rep["max_rel"] <= tol_rel:
        rep["status"] = "PASS_DRIFT"
    else:
        rep["status"] = "STOP"
    return rep


def forced_equals_stock(verify: pd.DataFrame, tol_rel: float = 1e-6) -> dict:
    """On the gate-on scenes of a --force-all run the forced-carve volume must equal the stock volume (so that a gate-on cell needs no second run)."""
    if not len(verify):
        return {"status": "NO_DATA", "n": 0}
    on = verify[verify["gate_used"].astype(bool)]
    r = ((on["v_carve"] / on["v_stock"]) - 1).abs().dropna()
    if not len(r):
        return {"status": "NO_DATA", "n": 0}
    return {"status": "PASS" if float(r.max()) <= tol_rel else "STOP", "n": int(len(r)), "max_rel": float(r.max())}


# ------------------------------------------------------------------ commands
def expected_from_cells(cells_file: Path) -> dict:
    """{celltag: {scene ids}} of a cells file (`celltag<TAB>set<TAB>scan dir`)."""
    out: dict = {}
    for ln in Path(cells_file).read_text().splitlines():
        if ln.strip() and not ln.startswith("#"):
            tag, _, d = ln.split("\t")[:3]
            out.setdefault(tag, set()).add(Path(d.strip()).name)
    return out


def preflight(pre: Path, out: Path, rows_csv: Path, scenes_csv: Path, cells_file: Path, captures=(("A_T0_ip", "GTM_T0"), ("A_T2_ip", "GTM_T2"))) -> dict:
    from eval import szp_collect as SC
    expect = expected_from_cells(cells_file)
    out = Path(out)
    (out / "preflight").mkdir(parents=True, exist_ok=True)
    res = {"entries": {}, "chosen": None}
    for entry in ENTRY_ORDER:
        root = Path(pre) / entry
        er = {"captures": {}, "status": "STOP"}
        if root.is_dir():
            it, sc, vr, rep = SC.collect_cells(root, [t for t, _ in captures if (root / t).is_dir()])
            er["n_error_cells"] = rep["n_error_cells"]
            er["errors"] = rep["errors"]
            ok = bool(len(it))
            worst = "PASS"
            for tag, arm in captures:
                sub = it[it["celltag"] == tag] if len(it) else it
                pub = load_sealed(rows_csv, scenes_csv, arm)
                ssub = sc[sc["celltag"] == tag] if len(sc) else sc
                c = compare(sub, ssub, pub, expect_scenes=expect.get(tag, set()))
                er["captures"][tag] = c
                if c["status"] == "STOP":
                    ok = False
                elif c["status"] == "PASS_DRIFT":
                    worst = "PASS_DRIFT"
            if len(vr):                                          # the --force-all cells
                er["forced_equals_stock"] = forced_equals_stock(vr)
                if er["forced_equals_stock"]["status"] == "STOP":
                    ok = False
            er["status"] = (worst if ok else "STOP")
        res["entries"][entry] = er
        (out / "preflight" / f"identity_{entry}.json").write_text(json.dumps(er, indent=1, default=float))
        if res["chosen"] is None and er["status"] in ("PASS", "PASS_DRIFT"):
            res["chosen"] = {"entry": entry, "status": er["status"]}
    (out / "preflight" / "identity_summary.json").write_text(json.dumps(res, indent=1, default=float))
    if res["chosen"]:
        (out / "ENTRY").write_text(f"{res['chosen']['entry']} {res['chosen']['status']}\n")
    return res


def _grade_full(items_csv: Path, scenes_csv: Path | None, pubs: dict, out: Path, expect: dict | None = None) -> dict:
    """pubs = {celltag: published dict}; the full gate.  expect = {celltag: scene ids that must have new rows} (default: every published scene of that celltag)."""
    it = pd.read_csv(items_csv)
    sc = pd.read_csv(scenes_csv) if scenes_csv else None
    rep = {"captures": {}, "status": "PASS"}
    for tag, pub in pubs.items():
        sub = it[it["celltag"] == tag]
        ssub = sc[sc["celltag"] == tag] if sc is not None and len(sc) else sc
        c = compare(sub, ssub, pub, expect_scenes=(expect or {}).get(tag, {sc for sc, _ in pub}))
        rep["captures"][tag] = c
        if c["status"] == "STOP":
            rep["status"] = "STOP"
        elif c["status"] == "PASS_DRIFT" and rep["status"] == "PASS":
            rep["status"] = "PASS_DRIFT"
    Path(out).write_text(json.dumps(rep, indent=1, default=float))
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    P = sp.add_parser("preflight")
    P.add_argument("--pre", type=Path, required=True)
    P.add_argument("--out", type=Path, required=True)
    P.add_argument("--rows", type=Path, default=Path("results/confirm/main/rows_items.csv"))
    P.add_argument("--scenes", type=Path, default=Path("results/confirm/main/rows_scenes.csv"))
    P.add_argument("--cells", type=Path, required=True, help="the cells file of the pre-flight (its scenes must all have new rows)")
    for name in ("sealed", "valid", "lowring"):
        q = sp.add_parser(name)
        q.add_argument("--items", type=Path, required=True)
        q.add_argument("--scenes", type=Path, default=None, help="collected scene CSV of the new rows")
        q.add_argument("--rows", type=Path, default=Path("results/confirm/main/rows_items.csv" if name == "sealed" else "results/frozen/val/rows_items.csv"))
        q.add_argument("--scenes-pub", type=Path, default=None)
        q.add_argument("--lowring", type=Path, default=Path("results/lowring/dev/items.csv"))
        q.add_argument("--expect", type=Path, default=None, help="file of scene ids that must have new rows (lowring: the 21 plates; default: every published scene)")
        q.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "preflight":
        res = preflight(a.pre, a.out, a.rows, a.scenes, a.cells)
        print(json.dumps({"chosen": res["chosen"], "entries": {e: v["status"] for e, v in res["entries"].items()}}))
        return 0 if res["chosen"] else 1
    if a.cmd == "sealed":
        sp_ = a.scenes_pub or Path("results/confirm/main/rows_scenes.csv")
        pubs = {"A_T0_ip": load_sealed(a.rows, sp_, "GTM_T0"), "A_T2_ip": load_sealed(a.rows, sp_, "GTM_T2")}
    elif a.cmd == "valid":
        sp_ = a.scenes_pub or Path("results/frozen/val/rows_scenes.csv")
        pubs = {"C_T2_ip": load_sealed(a.rows, sp_, "GTM_T2")}
    else:
        pubs = {"D_T0_ip": load_lowring(a.lowring, "T0"), "D_T2_ip": load_lowring(a.lowring, "T2")}
    expect = None
    if getattr(a, "expect", None):
        ids = set(a.expect.read_text().split())
        expect = {t: ids for t in pubs}
        pubs = {t: {k: v for k, v in p.items() if k[0] in ids} for t, p in pubs.items()}
    rep = _grade_full(a.items, a.scenes, pubs, a.out, expect)
    print(json.dumps({"status": rep["status"], **{t: {k: c[k] for k in ("status", "n_items", "max_abs_ml", "max_rel")} for t, c in rep["captures"].items()}}))
    return 0 if rep["status"] != "STOP" else 1


if __name__ == "__main__":
    raise SystemExit(main())
