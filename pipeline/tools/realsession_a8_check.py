"""realsession_a8_check: the REHEARSAL check of amendment A8 (docs/REAL_SESSION_PREREG.md; track MAIN/realsession A8) on the two weighed real scans of the development data.

Run from the repo root, after the readout has been written into the rehearsal folder:

  PYTHONPATH=pipeline:. python3 -m eval.realsession_threevol table --fetch results/realsession/a3_tv_rehearsal/fetch --items data/real_session/sample2/items.csv --scans data/real_session/sample2/scans.csv \\
      --scans-root /home/nate/Thesis/lidarsim_data/real2 --out results/realsession/a8_rehearsal --label sample_session2_a8 --primary-order masks-first --reference density
  PYTHONPATH=pipeline:. python3 -m tools.realsession_a8_check [--dir results/realsession/a8_rehearsal]

It writes `g3_check.csv` and `REHEARSAL.md` into the folder.  What it checks, from committed files only:

1. FORMULA CHECK.  The four item-scan cells of `results/voldial/round2a/tables/g3.csv` (A7 of docs/VOL_DIAL.md item 3) are the all-frame rows of `results/corrfit_real/real_cells.csv` (the stored SAM 3 masks of
   REAL_CHECK with oracle names).  The wrapper's own functions (`eval.realsession_threevol.arm_volumes`: E1 plane closing, E2 forced carve, E3 and E4 the blends) are applied to those cells' volumes and
   the absolute errors are compared with the g3 rows (`stock|stock` = the shipped gate R0 and, because the gate carved in all four cells, E2; `plane|stock` = E1; `blend|w0.75` = E3 = C1; `blend|w0.5` = E4 = C3).
2. THE REHEARSAL ROWS.  The arms of the readout of the same two scans run through the frozen chain (its own SAM 3 masks and its own names, both stage orders; `a3_tv_rehearsal`) are listed per item next to those
   cells.  They are NOT the same masks: the differences are reported, not hidden.
Nothing here reads a session scan (none exists), a TEST scene or anything sealed.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import realsession_score as RS  # noqa: E402
from eval import realsession_threevol as T  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
F3_CSV = "results/corrfit_real/real_cells.csv"
G3_CSV = "results/voldial/round2a/tables/g3.csv"
CELLS = [("20261017_212836", "kiwi"), ("20261017_212836", "sweet potato"), ("20261017_213105", "sweet potato"), ("20261017_213105", "kiwi")]       # the order of the ape_ columns of g3.csv
G3_CONFIG = {"R0": "stock|stock", "E1": "plane|stock", "E3": "blend|w0.75", "E4": "blend|w0.5"}                                                   # E2 = R0 on these cells (the gate carved)
ARMS = ("R0", "E1", "E2", "E3", "E4")
REH_COL = {"R0": "err_stock_pct", "E1": "err_e1_pct", "E2": "err_e2_pct", "E3": "err_e3_pct", "E4": "err_e4_pct"}


def read_f3(path: Path) -> dict:
    """{(scan, item): volumes} from the rows n = all, phase 0 of real_cells.csv (all frames)."""
    out = {}
    with Path(path).open() as f:
        for r in csv.DictReader(f):
            if r["n"] == "all" and r["phase"] == "0":
                out[(r["scan"], r["item"])] = {**{k: float(r[k]) for k in ("truth_ml", "stock_ml", "carve_ml", "plane_ml")}, "gate_used": r["gate_used"] == "True"}
    return out


def read_g3(path: Path) -> dict:
    """{config: [APE of the four cells in the order of CELLS]} for the four configs the arms map to."""
    with Path(path).open() as f:
        rows = {r["config"]: r for r in csv.DictReader(f)}
    return {cfg: [float(rows[cfg][f"ape_{s}:{i}"]) for s, i in CELLS] for cfg in set(G3_CONFIG.values())}


def g3_of(g3: dict, arm: str, n: int) -> float:
    return g3[G3_CONFIG["R0" if arm == "E2" else arm]][n]


def formula_check(f3: dict, g3: dict) -> list[dict]:
    """The wrapper's arms on the F.3 volumes against g3.csv: one row per (cell, arm)."""
    rows = []
    for n, (s, i) in enumerate(CELLS):
        c = f3[(s, i)]
        v = T.arm_volumes(c["carve_ml"], c["plane_ml"])
        vol = {"R0": c["stock_ml"], "E1": v["e1"], "E2": v["e2"], "E3": v["e3"], "E4": v["e4"]}
        for arm in ARMS:
            ape = abs(RS.pct(vol[arm], c["truth_ml"]))
            rows.append({"section": "formula", "order": "", "scan": s, "item": i, "arm": arm, "g3_ape": g3_of(g3, arm, n), "value_ape": ape, "diff_points": ape - g3_of(g3, arm, n),
                         "note": "" if c["gate_used"] and c["carve_ml"] == c["stock_ml"] else "the gate did not carve: E2 differs from R0 here"})
    return rows


def read_rows(path: Path) -> list[dict]:
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def rehearsal_check(rows: list[dict], g3: dict) -> list[dict]:
    """The rehearsal readout's arms (absolute signed error of each row) against the g3 numbers of the same cell: one row per (order, cell, arm)."""
    out = []
    for r in rows:
        cell = (r["scan_folder"].removesuffix("_scan"), r["food_name"])
        n = CELLS.index(cell)
        for arm in ARMS:
            ape = abs(float(r[REH_COL[arm]]))
            out.append({"section": "rehearsal", "order": r["order"], "scan": cell[0], "item": cell[1], "arm": arm, "g3_ape": g3_of(g3, arm, n), "value_ape": ape,
                        "diff_points": ape - g3_of(g3, arm, n), "note": ""})
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["section", "order", "scan", "item", "arm", "g3_ape", "value_ape", "diff_points", "note"])
        w.writeheader()
        w.writerows(rows)


def _f(x, d: int = 1) -> str:
    return "n/a" if x is None else f"{x:.{d}f}"


def _s(x, d: int = 1) -> str:
    return "n/a" if x is None or x == "" else f"{float(x):+.{d}f}"


def markdown(folder: Path, f3_rows: list[dict], reh_rows: list[dict], rows: list[dict], summ: dict) -> str:
    a8 = summ["a8"]
    L = ["# Rehearsal of amendment A8 on the two weighed real scans", "",
         "**REHEARSAL, development data, not session scans.** The two scans (`20261017_212836_scan`, kiwi and sweet potato on a plate; `20261017_213105_scan`, the same two foods on a towel) were the development data "
         "of `docs/REAL_CHECK.md`; their reference volumes are weighed mass over handbook density, **not water displacement**. The SAMPLE sheets (`data/real_session/sample2`) put both scans on ONE plate (P01), the "
         "plate scan as the guided scan and the towel scan as the free scan (neither used the guide), so that the frozen pipeline's two arms (FROZEN1, SEG) apply: no cell has two plates, so no plate-clustered interval "
         "exists and every Q_E outcome below is 'not estimable (fewer than 2 plates)'. Nothing here is a result of the session and no claim follows from it.", "",
         "Files in this folder: `THREE_VOLUMES.md` (the wrapper's tables, with the section 'Amendment A8'), `three_volumes.csv` (per scan and item, columns `e1_ml` to `abs_err_e4_pct` appended), "
         "`three_volumes.json`, `a8_arms_items.csv`, `a8_arms_scans.csv` (written by `python -m eval.realsession_threevol table`, command in `tools/realsession_a8_check.py`), `g3_check.csv` and this file "
         "(written by `python -m tools.realsession_a8_check` from them and from `results/corrfit_real/real_cells.csv` and `results/voldial/round2a/tables/g3.csv`).", "",
         "## 1. The arms per item (signed error in % of the reference volume; the readout of the frozen chain's own masks)", "",
         "| stage order | scan | food (reference mL) | pipeline item name | registered arm (shipped gate) | E1 plane closing | E2 forced carve | E3 blend w = 0.75 | E4 blend w = 0.5 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['order']} | {r['scan_folder']} | {r['food_name']} ({float(r['vol_truth_ml']):.1f}) | {r['pred_name']} | {_s(r['err_stock_pct'])} | {_s(r['err_e1_pct'])} | {_s(r['err_e2_pct'])} | "
                 f"{_s(r['err_e3_pct'])} | {_s(r['err_e4_pct'])} |")
    L += ["", "The kiwi is named 'mango' by the chain's own naming stage in all four cells (the pairing with the food is by the registered matcher: name, then the volume assignment of the leftover pair).", "",
          "## 2. Per scan: the mean signed error over the scan's two items, and the spread between the two scans", "",
          "| stage order | scan | mode | registered arm | E1 | E2 | E3 | E4 |", "|---|---|---|---|---|---|---|---|"]
    for s in a8["scans"]:
        L.append(f"| {s['order']} | {s['scan_folder']} | {s['mode']} | {_s(s['mean_err_stock_pct'])} | {_s(s['mean_err_e1_pct'])} | {_s(s['mean_err_e2_pct'])} | {_s(s['mean_err_e3_pct'])} | {_s(s['mean_err_e4_pct'])} |")
    L += ["", "Sample standard deviation (n - 1) of the two scan means, points (A8 item 5; here two scans on one plate, so the between-plate spread itself is not defined):", "",
          "| stage order | registered arm | E1 | E2 | E3 | E4 |", "|---|---|---|---|---|---|"]
    for order in T.ORDERS:
        sd = a8["scan_effect"][order]["sd"]["scans_all"]
        L.append(f"| {order} | {_f(sd['stock']['sd'])} | {_f(sd['e1']['sd'])} | {_f(sd['e2']['sd'])} | {_f(sd['e3']['sd'])} | {_f(sd['e4']['sd'])} |")
    L += ["", "## 3. The estimator question Q_E on these rows (A8 item 4)", "",
          "| stage order | scans | items | plates | mean of abs(E1) - abs(E2), points | outcome |", "|---|---|---|---|---|---|"]
    for order in T.ORDERS:
        for mode in ("guided", "free"):
            q = a8["cells"][f"{order}/{mode}"]["qe"]
            L.append(f"| {order} | {mode} | {q['n_items']} | {q['n_plates']} | {_s(q['abs_diff_e1_minus_e2']['est'])} | {q['outcome']} |")
    mx = {k: max(abs(r["diff_points"]) for r in f3_rows) for k in ("formula",)}
    L += ["", "## 4. Do E1 to E4 reproduce the four cells of `g3.csv`?", "",
          "**Yes where the inputs are the same, no where they are not; both are shown.**", "",
          f"**(a) Same scans, same items, same masks.** The four cells of `g3.csv` (A7 item 3 of `docs/VOL_DIAL.md`) are the all-frame rows of `{F3_CSV}`: the stored SAM 3 masks of REAL_CHECK with oracle names, the current "
          "`run_meal` defaults, ARKit poses, all frames (the same description as in `a3_tv_rehearsal/compare_f3.md`). The wrapper's own functions applied to those four cells' volumes give the absolute errors below "
          f"(`g3_check.csv`, section `formula`); the largest absolute difference to the `g3.csv` row over the 4 cells x 5 arms is **{mx['formula']:.2e} points**. E2 is compared with the `stock|stock` row because the "
          "gate carved in all four cells (carve volume = shipped volume).", "",
          "| cell | R0 shipped gate g3 / wrapper | E1 plane closing g3 / wrapper | E2 forced carve (g3 = R0) / wrapper | E3 blend w = 0.75 (C1) g3 / wrapper | E4 blend w = 0.5 (C3) g3 / wrapper |", "|---|---|---|---|---|---|"]
    for n, (s, i) in enumerate(CELLS):
        cells = {r["arm"]: r for r in f3_rows if r["scan"] == s and r["item"] == i}
        L.append(f"| {s} {i} | " + " | ".join(f"{cells[a]['g3_ape']:.3f} / {cells[a]['value_ape']:.3f}" for a in ARMS) + " |")
    L += ["", "**(b) The rehearsal's own rows are not those cells.** The readout above was produced by the frozen chain (FROZEN1 on the plate scan, SEG on the towel scan) on the same two scans with **all frames** "
          "(the same frame set as the F.3 cells: `real_cells.csv` rows n = all), but with the chain's **own SAM 3 masks and its own naming stage** instead of the stored REAL_CHECK masks with oracle names, in two stage "
          "orders (automatic; masks first, the order in which the F.3 cells were run: the stored masks are given up front, A3 reason (b)). `a3_tv_rehearsal/compare_f3.md` (committed) gives the volume differences to the F.3 cells: the shipped gate's volume "
          "differs from the F.3 cell by at most 1.85 % in the masks-first order and 12.75 % in the automatic order. Absolute errors in %, rehearsal (g3 value of the same cell and arm in brackets), difference in "
          "points = rehearsal - g3; the last column gives the closer of E1 and E2 (the sign of abs(E1) - abs(E2)) in the rehearsal and, in brackets, in g3:", "",
          "| stage order | cell | registered arm vs R0 | E1 | E2 | E3 | E4 | largest abs difference, points | closer of E1 / E2: rehearsal (g3) |", "|---|---|---|---|---|---|---|---|---|"]
    worst: dict[str, float] = {}
    agree: dict[str, int] = {}
    for order in T.ORDERS:
        for n, (s, i) in enumerate(CELLS):
            cells = {r["arm"]: r for r in reh_rows if r["order"] == order and r["scan"] == s and r["item"] == i}
            big = max(abs(c["diff_points"]) for c in cells.values())
            worst[order] = max(worst.get(order, 0.0), big)
            closer = lambda e1, e2: "E1 plane closing" if e1 < e2 else ("E2 forced carve" if e2 < e1 else "equal")      # noqa: E731
            c_reh, c_g3 = closer(cells["E1"]["value_ape"], cells["E2"]["value_ape"]), closer(cells["E1"]["g3_ape"], cells["E2"]["g3_ape"])
            agree[order] = agree.get(order, 0) + int(c_reh == c_g3)
            L.append(f"| {order} | {s} {i} | " + " | ".join(f"{cells[a]['value_ape']:.1f} ({cells[a]['g3_ape']:.1f})" for a in ARMS) + f" | {big:.1f} | {c_reh} ({c_g3}) |")
    L += ["", f"Largest absolute difference to `g3.csv` over the 4 cells x 5 arms: **{worst['masks-first']:.1f} points in the masks-first order, {worst['automatic']:.1f} points in the automatic order**; "
          f"the closer of E1 and E2 is the same as in g3 in {agree['masks-first']} of 4 cells (masks first) and {agree['automatic']} of 4 cells (automatic). So the arms are reproduced to the digit by the wrapper's "
          "formulas on the g3 cells, and by the rehearsal rows only to within the differences stated above: their item masks are the chain's own and, in the automatic order, their poses are fused and refined "
          "before any mask exists (A3 point 2). Neither rehearsal order is the g3 cell.", "",
          "## 5. E5 and E6", "", "Not computed (worker's reading, point 7, in `docs/REAL_SESSION_PREREG.md` A8): the F7 hull volumes exist only inside a run of the volume stage on a cell's inputs, and the one real-scan entry point "
          "is a cluster wrapper (`pipeline/tools/voldial_real_f7.py`) that is not a stage of the session's chain and has no test.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=Path, default=REPO / "results" / "realsession" / "a8_rehearsal")
    a = ap.parse_args(argv)
    g3 = read_g3(REPO / G3_CSV)
    f3_rows = formula_check(read_f3(REPO / F3_CSV), g3)
    rows = read_rows(a.dir / "three_volumes.csv")
    reh_rows = rehearsal_check(rows, g3)
    summ = json.loads((a.dir / "three_volumes.json").read_text())
    write_csv(a.dir / "g3_check.csv", f3_rows + reh_rows)
    (a.dir / "REHEARSAL.md").write_text(markdown(a.dir, f3_rows, reh_rows, rows, summ))
    print(f"wrote {a.dir / 'g3_check.csv'} and {a.dir / 'REHEARSAL.md'}: formula check largest |difference| {max(abs(r['diff_points']) for r in f3_rows):.2e} points")
    return 0


if __name__ == "__main__":
    sys.exit(main())
