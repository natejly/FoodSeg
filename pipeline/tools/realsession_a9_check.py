"""realsession_a9_check: the REHEARSAL report of amendment A9 (docs/REAL_SESSION_PREREG.md; track MAIN/realsession A9) on the two weighed real scans of the development data.

Run from the repo root, after the rehearsal has been run (the commands are in the REHEARSAL.md it writes):

  PYTHONPATH=pipeline:. python3 -m tools.realsession_a9_check [--dir results/realsession/a9_rehearsal]

It reads `support_items.csv`, `support.json` and `identity.csv` of the rehearsal folder and, as references, ONLY committed files: `results/covgap/support/support_shift.csv` and `support_shift.md` (the 56
runs of the coverage study on the stored REAL_CHECK masks), `results/realcheck/tables_runs.csv` (the committed base heights of A1.w of docs/COV_GAP.md) and `results/corrfit_real/real_cells.csv`.  It writes
`agreement.csv`, `identity_independent.csv` and `REHEARSAL.md` into the folder.  Checked: (1) the base heights and the minimum flag against A1.w (plate scan 6.27 / 5.45 mm, towel scan 5.00 / 5.00 mm at the minimum); (2) the slopes per
millimetre against `support_shift.md` (that file used the stored masks, the rehearsal uses the chain's own saved masks: both are given, and the slopes of the committed stored-mask runs are recomputed with
the module's own `slope_per_mm` as a check of the code); (3) the towel scan's E1s to E4s with the base at 0 mm next to its E1 to E4 and next to the coverage study's towel runs at -5 mm (the same base).
(4) the identity gate once more, independently of `realsession_support.identity_check`: the run files at shift 0 read directly against the committed A8 rehearsal rows (`results/realsession/a8_rehearsal/three_volumes.csv`),
E1, E2 and the envelope volume of each scored item, tolerance of A9.1.  Nothing here reads a session scan (none exists), a TEST scene or anything sealed."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import realsession_support as S  # noqa: E402
from eval import realsession_threevol as TV  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
COVGAP_CSV = REPO / "results/covgap/support/support_shift.csv"
COVGAP_MD = REPO / "results/covgap/support/support_shift.md"
REALCHECK = REPO / "results/realcheck/tables_runs.csv"
A8_ROWS = REPO / "results/realsession/a8_rehearsal/three_volumes.csv"
D_SHIFT = {"kiwi": -5.894, "sweet potato": -5.452}                                  # the coverage study's equalising shifts (support_shift.md section (d), run shifts rounded to 0.001 mm)
PLATE, TOWEL = "20261017_212836", "20261017_213105"
A1W = {(PLATE, "kiwi"): 6.27, (PLATE, "sweet potato"): 5.45, (TOWEL, "kiwi"): 5.00, (TOWEL, "sweet potato"): 5.00}       # docs/COV_GAP.md A1.w2, as printed
KIND = {PLATE: "plate", TOWEL: "towel"}


def _f(x, nd=2, sign=False):
    return "n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def _flt(v):
    return None if v in ("", None) else float(v)


def covgap_rows() -> dict:
    """{(scan id of 15 characters, food, shift): row} of the committed stored-mask runs."""
    return {(r["scan"], r["food"], float(r["shift_mm"])): r for r in csv.DictReader(open(COVGAP_CSV))}


def covgap_secants() -> dict:
    """{(kind, food, estimator label): secant at 0 in mL per mm of base LOWERING} parsed from the section (c) table of support_shift.md."""
    out = {}
    for ln in COVGAP_MD.read_text().splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 10 and c[0] in ("plate", "towel") and re.match(r"^[+-]\d", c[8] or ""):
            out[(c[0], c[1], c[4])] = float(c[8])
    return out


def build(d: Path) -> dict:
    items = list(csv.DictReader(open(d / "support_items.csv")))
    ident = list(csv.DictReader(open(d / "identity.csv")))
    summ = json.loads((d / "support.json").read_text())
    cg, sec = covgap_rows(), covgap_secants()
    lifts = json.loads(json.dumps({f"{k[0]}|{k[1]}": v for k, v in __import__("eval.covgap_support", fromlist=["x"]).committed_lifts().items()}))
    checks = []
    base_rows, slope_rows, towel_rows = [], [], []
    for r in items:
        scan = r["scan_folder"][:15]
        food = r["food_name"]
        a = _flt(r["base_used_mm"])
        committed = lifts[f"{scan}|{food}"]
        stored = _flt(cg[(scan, food, 0.0)]["lift_mm"])
        base_rows.append({"scan": KIND[scan], "food": food, "pipeline_item": r["pred_name"], "base_used_mm": a, "at_min": r["at_min"], "band_median_mm": _flt(r["band_median_mm"]), "floor_active": r["floor_active"],
                          "committed_lift_mm": committed, "stored_mask_run_mm": stored, "a1w_printed_mm": A1W[(scan, food)], "diff_to_committed_mm": a - committed})
        checks.append({"check": "base height (a) vs committed lift (stored masks)", "item": f"{KIND[scan]} {food}", "rehearsal": a, "reference": committed, "diff": a - committed, "tolerance": "none (different masks)", "ok": ""})
        checks.append({"check": "committed lift rounds to the value printed in A1.w", "item": f"{KIND[scan]} {food}", "rehearsal": round(committed, 2), "reference": A1W[(scan, food)], "diff": round(committed, 2) - A1W[(scan, food)], "tolerance": 0.005, "ok": abs(round(committed, 2) - A1W[(scan, food)]) < 0.005})
        checks.append({"check": "minimum flag (b) as A1.w says (towel 5.00 = the floor; plate above it)", "item": f"{KIND[scan]} {food}", "rehearsal": r["at_min"], "reference": str(KIND[scan] == "towel"), "diff": "", "tolerance": "", "ok": (r["at_min"] == str(KIND[scan] == "towel"))})
        # slopes
        ours = {"E1": _flt(r["slope_e1_ml_per_mm"]), "E2": _flt(r["slope_e2_ml_per_mm"])}
        for est, col, label in (("E1", "plane_ml", "plane closing"), ("E2", "carve_ml", "forced carve")):
            v = S.slope_per_mm(_flt(cg[(scan, food, -1.0)][col]), _flt(cg[(scan, food, 1.0)][col]))
            md = sec[(KIND[scan], food, label)]
            slope_rows.append({"scan": KIND[scan], "food": food, "estimator": est, "rehearsal_ml_per_mm": ours[est], "rehearsal_pct_truth": _flt(r[f"slope_{est.lower()}_pct_truth_per_mm"]), "stored_ml_per_mm": v,
                               "stored_pct_truth": S.pct_of(v, _flt(r["vol_truth_ml"])), "md_secant_per_mm_lowered": md, "diff_ml_per_mm": ours[est] - v})
            checks.append({"check": f"slope {est}: the module's slope_per_mm on the committed stored-mask runs vs the secant of support_shift.md (sign flipped)", "item": f"{KIND[scan]} {food}", "rehearsal": v, "reference": -md, "diff": v + md, "tolerance": 0.006, "ok": abs(v + md) <= 0.006})
            checks.append({"check": f"slope {est}: rehearsal (chain masks) vs committed stored-mask runs", "item": f"{KIND[scan]} {food}", "rehearsal": ours[est], "reference": v, "diff": ours[est] - v, "tolerance": "none (different masks)", "ok": ""})
        if scan == TOWEL:
            tw = cg[(scan, food, -5.0)]
            td = cg[(scan, food, D_SHIFT[food])]
            e1, e2 = _flt(r["e1_ml"]), _flt(r["e2_ml"])
            arms0 = TV.arm_volumes(e2, e1)
            towel_rows.append({"food": food, "pipeline_item": r["pred_name"], "truth_ml": _flt(r["vol_truth_ml"]), "base_used_mm": a, "measured_mm": _flt(r["measured_mm"]), "shift_mm": _flt(r["shift_mm"]),
                               **{f"{k}_ml": arms0[k] for k in S.ARMS_S}, **{f"{k}s_ml": _flt(r[f"{k}s_ml"]) for k in S.ARMS_S}, **{f"err_{k}_pct": (None if arms0[k] is None else 100 * (arms0[k] / _flt(r["vol_truth_ml"]) - 1)) for k in S.ARMS_S},
                               **{f"err_{k}s_pct": _flt(r[f"err_{k}s_pct"]) for k in S.ARMS_S}, "stored_e1_at_minus5_ml": _flt(tw["plane_ml"]), "stored_e2_at_minus5_ml": _flt(tw["carve_ml"]),
                               "stored_err_e1_pct": _flt(tw["err_plane_pct"]), "stored_err_e2_pct": _flt(tw["err_carve_pct"]), "stored_e1_at_0_ml": _flt(cg[(scan, food, 0.0)]["plane_ml"]), "stored_e2_at_0_ml": _flt(cg[(scan, food, 0.0)]["carve_ml"]),
                               "d_shift_mm": D_SHIFT[food], "stored_e1_at_d_ml": _flt(td["plane_ml"]), "stored_e2_at_d_ml": _flt(td["carve_ml"]), "stored_err_e1_at_d_pct": _flt(td["err_plane_pct"]), "stored_err_e2_at_d_pct": _flt(td["err_carve_pct"])})
            checks.append({"check": "towel E1s (base at 0 mm, chain masks) vs the coverage study's towel run at -5 mm (same base, stored masks)", "item": f"towel {food}", "rehearsal": _flt(r["e1s_ml"]), "reference": _flt(tw["plane_ml"]),
                           "diff": _flt(r["e1s_ml"]) - _flt(tw["plane_ml"]), "tolerance": "none (different masks)", "ok": ""})
            checks.append({"check": "towel E2s (base at 0 mm, chain masks) vs the coverage study's towel run at -5 mm (same base, stored masks)", "item": f"towel {food}", "rehearsal": _flt(r["e2s_ml"]), "reference": _flt(tw["carve_ml"]),
                           "diff": _flt(r["e2s_ml"]) - _flt(tw["carve_ml"]), "tolerance": "none (different masks)", "ok": ""})
    res = {"items": items, "ident": ident, "summ": summ, "base": base_rows, "slopes": slope_rows, "towel": towel_rows, "checks": checks, "independent": independent_identity(d) + band_median_check(d)}
    res["how_far"] = how_far(res)
    for r in res["independent"]:
        checks.append({"check": f"identity gate, independent: {r['quantity']} at shift 0 vs the committed A8 rehearsal row", "item": f"{r['scan'][:15]} {r['food']}", "rehearsal": r["run_value"], "reference": r["committed_value"],
                       "diff": r["run_value"] - r["committed_value"], "tolerance": "rel 1e-3, abs 1e-3 mL", "ok": r["ok"]})
    return res


def independent_identity(d: Path) -> list[dict]:
    """The run files at shift 0 against the committed A8 rehearsal rows, by the item id, with nothing of `realsession_support` (its `identity_check`, `item_of`, `cell_identity`) in between: E1 = `volume_plane_ml`
    against `plane_ml`, E2 = `volume_ml` against `carve_ml`, the envelope volume against `envelope_ml`, A9.1 tolerance math.isclose(rel_tol=1e-3, abs_tol=1e-3)."""
    import math
    rows = [r for r in csv.DictReader(open(A8_ROWS)) if r["order"] == "masks-first" and r["status"] == "ok"]
    out = []
    for r in rows:
        arm = "FROZEN1" if r["mode"] == "guided" else "SEG"
        run = json.loads((d / "runs" / f"{r['scan_folder']}__{arm}" / "s+0.000.json").read_text())
        it = next(i for i in run["items"] if str(i["id"]) == r["pred_item_id"])
        for q, col, key in (("E1 plane closing", "plane_ml", "volume_plane_ml"), ("E2 forced carve", "carve_ml", "volume_ml"), ("envelope", "envelope_ml", "volume_envelope_ml")):
            a, b = float(r[col]), float(it[key])
            out.append({"scan": r["scan_folder"], "arm": arm, "item": r["item_id"], "food": r["food_name"], "pipeline_item": f"{it['id']} {it['name']}", "name_in_a8_row": r["pred_name"], "quantity": q, "committed_value": a, "run_value": b,
                        "abs_diff": abs(a - b), "rel_diff": abs(a - b) / max(abs(a), abs(b)), "tolerance": "rel 1e-3, abs 1e-3 mL", "ok": math.isclose(a, b, rel_tol=1e-3, abs_tol=1e-3) and it["name"] == r["pred_name"]})
    return out


def band_median_check(d: Path) -> list[dict]:
    """The band median `dish_surface.h_med_mm` of each cell: the local run at shift 0 against the cluster's own masks-first result file (`fetch/root_m/runs/<arm>/<set>/<scan>.json`, support.dish_surface): the fit the base heights come from."""
    fetch = REPO / "results/realsession/a3_tv_rehearsal/fetch/root_m/runs"
    out = []
    for cell in sorted((d / "runs").glob("*__*")):
        scan, arm = cell.name.split("__")
        chain = json.loads(next(fetch.glob(f"{arm}/*/{scan}.json")).read_text())
        run = json.loads((cell / "s+0.000.json").read_text())
        a, b = chain["support"]["dish_surface"]["h_med_mm"], run["dish_surface"]["h_med_mm"]
        out.append({"scan": scan, "arm": arm, "item": "(cell)", "food": "", "pipeline_item": "", "name_in_a8_row": "", "quantity": "band median of the dish fit, mm (cluster masks-first result file)", "committed_value": a, "run_value": b,
                    "abs_diff": abs(a - b), "rel_diff": abs(a - b) / max(abs(a), abs(b)), "tolerance": "abs 1e-9 mm", "ok": abs(a - b) <= 1e-9})
    return out


def how_far(res: dict) -> dict:
    """How far the chain-mask rehearsal is from the stored-mask coverage study: the base heights (mm), the slopes (mL per mm and % of the stored slope), the towel E1 / E2 at -5 mm (mL)."""
    base = [abs(b["diff_to_committed_mm"]) for b in res["base"]]
    sl = [(abs(s["diff_ml_per_mm"]), abs(s["diff_ml_per_mm"]) / abs(s["stored_ml_per_mm"]) * 100, s) for s in res["slopes"]]
    e1 = [abs(t["e1s_ml"] - t["stored_e1_at_minus5_ml"]) for t in res["towel"]]
    e2 = [abs(t["e2s_ml"] - t["stored_e2_at_minus5_ml"]) for t in res["towel"]]
    worst = max(sl, key=lambda x: x[1])
    return {"base_max_abs_mm": max(base), "slope_max_abs_ml_per_mm": max(x[0] for x in sl), "slope_max_pct_of_stored": worst[1], "slope_worst": f"{worst[2]['scan']} {worst[2]['food']} {worst[2]['estimator']}",
            "slope_e1_max_pct": max(x[1] for x in sl if x[2]["estimator"] == "E1"), "slope_e2_max_pct": max(x[1] for x in sl if x[2]["estimator"] == "E2"),
            "towel_e1s_vs_stored_max_abs_ml": max(e1), "towel_e2s_vs_stored_max_abs_ml": max(e2)}


def report(d: Path, res: dict) -> str:
    L = ["# Rehearsal of amendment A9 on the two weighed real scans (the support under the food)", "",
         "**REHEARSAL, development data, not session scans.** The two scans (`20261017_212836_scan`, kiwi and sweet potato on a plate; `20261017_213105_scan`, the same two foods on a paper towel) are the development data of "
         "`docs/REAL_CHECK.md`; their reference volumes are weighed mass over handbook density, **not water displacement**. The rehearsal is the masks-first cells of rehearsal 2 of the frozen chain "
         "(`results/realsession/a3_tv_rehearsal/`: FROZEN1 on the plate scan as the guided scan, SEG on the towel scan as the free scan) re-run locally on the saved masks and prompt names of the chain's automatic run "
         "(copied read-only from the cluster to `/home/nate/data/foodseg_main/realsession/a9_rehearsal_inputs/`), with `eval.realsession_support run`; the sheets are a copy of `data/real_session/sample2` in which the towel scan "
         "is its own plate P02 (`session/`), because `plate_floor.csv` is keyed by plate. **`session/plate_floor.csv` has ONE line, `P02,0`: a paper towel lying on the table, its thickness is neglected; the plate scan (P01) "
         "has no line.** One plate per scan mode, two items each: no interval exists anywhere in this rehearsal (a plate-clustered interval needs two plates).", "",
         "Commands (from the repo root, `PYTHONPATH=pipeline:.`, python of `/home/nate/venvs/foodseg-cls`):", "", "```",
         "python -m eval.realsession_support run --fetch results/realsession/a3_tv_rehearsal/fetch --items results/realsession/a9_rehearsal/session/items.csv --scans results/realsession/a9_rehearsal/session/scans.csv \\",
         "    --scans-root /home/nate/Thesis/lidarsim_data/real2 --masks-root /home/nate/data/foodseg_main/realsession/a9_rehearsal_inputs/root --out results/realsession/a9_rehearsal --workers 2",
         "python -m eval.realsession_support table --fetch results/realsession/a3_tv_rehearsal/fetch --items results/realsession/a9_rehearsal/session/items.csv --scans results/realsession/a9_rehearsal/session/scans.csv \\",
         "    --scans-root /home/nate/Thesis/lidarsim_data/real2 --out results/realsession/a9_rehearsal --reference density --label 'REHEARSAL: sample session, two weighed real scans'",
         "python -m tools.realsession_a9_check", "```", "",
         "Files: `SUPPORT.md` (the tool's tables), `support_items.csv`, `support.json`, `identity.csv`, `a9_measured_arms_items.csv`, `a9_measured_arms_scans.csv`, `runs/` (one JSON per run), `session/` (the sheets and "
         "`plate_floor.csv`), `agreement.csv` and this file (written by `python -m tools.realsession_a9_check`).", "",
         "## 0. The identity gate (the run at shift 0 against the readout rows of `a8_rehearsal`)", "",
         "| scan | arm | plate | scored items | identity | largest relative difference |", "|---|---|---|---|---|---|"]
    for c in res["ident"]:
        L.append(f"| {c['scan_folder']} | {c['arm']} | {c['plate_id']} | {c['items']} | {'ok' if c['identity_ok'] == 'True' else 'FAILED'} | {float(c['max_rel_diff']):.2e} |" if c["max_rel_diff"] else f"| {c['scan_folder']} | {c['arm']} | {c['plate_id']} | {c['items']} | FAILED | n/a |")
    ind = res["independent"]
    L += ["", "The local run on this machine reproduces the cluster stage's rows (E1, E2 and the envelope) to the relative difference printed (the gate is 1e-3). "
          f"The same check made once more WITHOUT the module's own gate code (`identity_independent.csv`: the run files at shift 0 read directly against the {sum(1 for r in ind if r['item'] != '(cell)') // 3} committed rows of `results/realsession/a8_rehearsal/three_volumes.csv`, "
          f"matched by the item id and name, and the band median of each cell's dish fit against the cluster's masks-first result file in `results/realsession/a3_tv_rehearsal/fetch/root_m/`): {sum(1 for r in ind if r['ok'])} of {len(ind)} comparisons within the tolerance, "
          f"largest relative difference {max(r['rel_diff'] for r in ind):.2e}. (The band medians of the masks-first cells, 12.30 and 5.43 mm, differ from the 12.19 and 5.01 mm of the automatic-order cells that the reading of A9 quoted; A9 reads the masks-first cells.)", "",
          "## 1. (a) and (b): the base heights and the minimum flag, against A1.w of `docs/COV_GAP.md`", "",
          "The chain's own saved masks (rehearsal) give the heights in the column 'base used'; A1.w quotes the heights of the stored REAL_CHECK masks with oracle names (6.27 / 5.45 mm plate scan, 5.00 / 5.00 mm towel scan at the minimum), "
          "read here from `results/realcheck/tables_runs.csv` (the coverage study's own shift-0 runs on the stored masks give the same values, column 'stored-mask run').", "",
          "| scan | food | pipeline item | (a) base used (chain masks), mm | (b) at the floor | band median, mm | floor active | committed lift (stored masks), mm | stored-mask run, mm | A1.w as printed, mm | difference to committed, mm |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in res["base"]:
        L.append(f"| {b['scan']} | {b['food']} | {b['pipeline_item']} | {_f(b['base_used_mm'], 3)} | {b['at_min']} | {_f(b['band_median_mm'])} | {b['floor_active']} | {_f(b['committed_lift_mm'], 3)} | {_f(b['stored_mask_run_mm'], 3)} | {_f(b['a1w_printed_mm'])} | {_f(b['diff_to_committed_mm'], 3, True)} |")
    L += ["", "## 2. (c): the slope per millimetre of base height, against `results/covgap/support/support_shift.md`", "",
          "Slope = (V(+1) - V(-1)) / 2, mL per mm of base height RAISED (negative: a higher base gives a smaller volume). `support_shift.md` gives the 'secant at 0' = (V(-1) - V(+1)) / 2 per mm of base LOWERING: the same quantity with the "
          "sign flipped (column 'md secant'). 'Stored' = the module's `slope_per_mm` applied to the committed stored-mask run rows (the code check: it must equal minus the md secant to the md's 2 decimals); "
          "'rehearsal' = the chain's own saved masks. The two differ because the masks differ, not because of the code.", "",
          "| scan | food | estimator | rehearsal (chain masks), mL/mm | rehearsal, % of reference/mm | stored masks, mL/mm | stored masks, % of reference/mm | md secant (per mm lowered) | rehearsal minus stored, mL/mm |", "|---|---|---|---|---|---|---|---|---|"]
    for s in res["slopes"]:
        L.append(f"| {s['scan']} | {s['food']} | {s['estimator']} | {_f(s['rehearsal_ml_per_mm'], 2, True)} | {_f(s['rehearsal_pct_truth'], 2, True)} | {_f(s['stored_ml_per_mm'], 2, True)} | {_f(s['stored_pct_truth'], 2, True)} | {_f(s['md_secant_per_mm_lowered'], 2, True)} | {_f(s['diff_ml_per_mm'], 2, True)} |")
    ok_code = all(c["ok"] is True for c in res["checks"] if c["check"].startswith("slope") and "committed stored-mask runs vs the secant" in c["check"])
    L += ["", f"Code check: {sum(1 for c in res['checks'] if 'vs the secant' in c['check'] and c['ok'] is True)} of {sum(1 for c in res['checks'] if 'vs the secant' in c['check'])} slopes recomputed from the committed stored-mask runs equal minus the md secant to within 0.006 mL/mm "
          f"({'all agree' if ok_code else 'NOT ALL AGREE'}).", "",
          "## 3. (e) to (g) on the towel scan, with the base at 0 mm (a paper towel on the table, thickness neglected)", "",
          "Plate P02 = the towel scan (SEG arm, free scan); the shift is measured - base used = 0 - 5.000 = -5.000 mm for both items (both bases sit at the 5 mm floor). E1 to E4 = the arms at the base the pipeline used (readout rows); "
          "E1s to E4s = the same arms with the base at 0 mm. The last four columns are the coverage study's towel runs (stored masks) at the shipped base (0) and at -5 mm, which is the same base height as the measured 0 mm.", "",
          "| food | pipeline item | reference mL | E1 mL (err %) | E1s mL (err %) | E2 mL (err %) | E2s mL (err %) | E3 (err %) | E3s (err %) | E4 (err %) | E4s (err %) | stored masks: E1 at 0 / at -5 mm, mL | stored masks: E2 at 0 / at -5 mm, mL |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in res["towel"]:
        cell = lambda k: f"{_f(t[f'{k}_ml'], 1)} ({_f(t[f'err_{k}_pct'], 1, True)})"            # noqa: E731
        cells = lambda k: f"{_f(t[f'{k}s_ml'], 1)} ({_f(t[f'err_{k}s_pct'], 1, True)})"          # noqa: E731
        L.append(f"| {t['food']} | {t['pipeline_item']} | {_f(t['truth_ml'], 1)} | {cell('e1')} | {cells('e1')} | {cell('e2')} | {cells('e2')} | {cell('e3')} | {cells('e3')} | {cell('e4')} | {cells('e4')} | "
                 f"{_f(t['stored_e1_at_0_ml'], 1)} / {_f(t['stored_e1_at_minus5_ml'], 1)} ({_f(t['stored_err_e1_pct'], 1, True)} %) | {_f(t['stored_e2_at_0_ml'], 1)} / {_f(t['stored_e2_at_minus5_ml'], 1)} ({_f(t['stored_err_e2_pct'], 1, True)} %) |")
    L += ["", "The coverage study's own towel runs at its **equalising shift** d (`support_shift.md` section (d): the base lowering that gives the towel scan the plate scan's envelope; its base lies 0.89 mm (kiwi) and 0.45 mm (sweet potato) "
          "BELOW the fused plane, i.e. below the measured 0 mm of this rehearsal; stored masks, plane closing E1 and forced carve E2, signed errors against the reference in brackets):", "",
          "| food | d, mm | stored masks E1 at d, mL (err %) | stored masks E2 at d, mL (err %) | rehearsal E1s at 0 mm, mL (err %) | rehearsal E2s at 0 mm, mL (err %) |", "|---|---|---|---|---|---|"]
    for t in res["towel"]:
        L.append(f"| {t['food']} | {_f(t['d_shift_mm'], 3, True)} | {_f(t['stored_e1_at_d_ml'], 1)} ({_f(t['stored_err_e1_at_d_pct'], 1, True)}) | {_f(t['stored_e2_at_d_ml'], 1)} ({_f(t['stored_err_e2_at_d_pct'], 1, True)}) | "
                 f"{_f(t['e1s_ml'], 1)} ({_f(t['err_e1s_pct'], 1, True)}) | {_f(t['e2s_ml'], 1)} ({_f(t['err_e2s_pct'], 1, True)}) |")
    hf = res["how_far"]
    L += ["", "**How far apart the two sets of numbers are** (chain masks of the rehearsal against the stored masks of the coverage study; they differ because the masks differ, equality is not expected): base heights differ by at most "
          f"{hf['base_max_abs_mm']:.3f} mm; slopes by at most {hf['slope_max_abs_ml_per_mm']:.2f} mL per mm ({hf['slope_max_pct_of_stored']:.1f} % of the stored slope, largest for {hf['slope_worst']}; E1 at most {hf['slope_e1_max_pct']:.1f} %, E2 at most {hf['slope_e2_max_pct']:.1f} %); "
          f"the towel scan's E1s and E2s at 0 mm against the stored towel runs at -5 mm (the same base height) by at most {hf['towel_e1s_vs_stored_max_abs_ml']:.2f} mL and {hf['towel_e2s_vs_stored_max_abs_ml']:.2f} mL.", ""]
    sm = res["summ"]["summary"]["a8_measured_support"]["cells"]["masks-first/free"]
    qe = sm["qe"]
    L += ["", f"Q_E for E1s against E2s on this one plate: {qe['n_items']} items, {qe['n_plates']} plate, mean of |E1s| - |E2s| = {_f(qe['abs_diff_e1_minus_e2']['est'], 1, True)} points, outcome: **{qe['outcome']}** "
          "(no interval exists with one plate; the tool prints the same line for the guided cell, which has no measured-support item: the plate scan has no line).", "",
          "## 4. What was found and what it does not show", "",
          "* Numbers of this file are in `agreement.csv`; every typed-in sentence names the file it rests on. **Nothing here is a finding about real plates:** two scans, two foods, density-derived references, one plate per mode.",
          "* The paper towel is not a dish: its measured height is entered as 0 mm by assumption (its thickness is neglected), so E1s and E2s say what the two estimators give for a base AT the table on these two scans, not for a measured surface.",
          f"* (d) is the distance from the orbit centre, the proxy for the plate centre (reading point 6 of A9): printed in `SUPPORT.md` and `support_items.csv` (column `dist_orbit_mm`); here {min(float(r['dist_orbit_mm']) for r in res['items']):.0f} to "
        f"{max(float(r['dist_orbit_mm']) for r in res['items']):.0f} mm for the four items, which says little with two foods per scan."]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=Path, default=REPO / "results/realsession/a9_rehearsal")
    a = ap.parse_args(argv)
    res = build(a.dir)
    with (a.dir / "agreement.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check", "item", "rehearsal", "reference", "diff", "tolerance", "ok"])
        w.writeheader()
        w.writerows(res["checks"])
    with (a.dir / "identity_independent.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res["independent"][0]))
        w.writeheader()
        w.writerows(res["independent"])
    (a.dir / "REHEARSAL.md").write_text(report(a.dir, res))
    bad = [c for c in res["checks"] if c["ok"] is False]
    print(f"{len(res['checks'])} comparisons written; {len(bad)} with a tolerance failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
