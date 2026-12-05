"""A3 basis numbers (track MAIN/a3, 2026-12-04): the between-scan spread of the same item's volume on the two existing real scans, by stage order.

Amendment A3 of docs/REAL_SESSION_PREREG.md cites, as one reason for the primary stage order, the between-scan spread that the session's sample size was derived from.  That spread was
measured once (docs/REAL_CHECK.md T4, `results/realcheck/sizing.json`: 5.0 %) on cells that gave the stored masks to `run_meal` first; the two orders of the plated chain were run on the same two
scans later (`results/famm/real/{auto,m}/runs/FROZEN1/real/*.json`, docs/FAMILY_M.md section 4).  This tool applies the SAME formula as `eval.realcheck_sizing` to those run files, so that every
number the amendment cites is in a file:

    d_i  = 100 |v_plate - v_towel| / mean(v_plate, v_towel)      per item (the two items of a scan are paired by volume rank, never by name; FROZEN1 names the kiwi "mango")
    SD   = sqrt(mean_i(d_i^2 / 2))                               the per-scan SD of one item's volume, from N = 2 differences (itself very uncertain)

    python3 -I pipeline/tools/a3_basis.py --famm results/famm/real --sizing results/realcheck/sizing.json --out results/realsession/a3_basis [--power results/realsession/power_grid.json]

Writes OUT/between_scan_sd.json and OUT/between_scan_sd.md.  Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

SCANS = ("20261017_212836_scan", "20261017_213105_scan")           # plate scan, paper-towel scan (docs/REAL_CHECK.md)
ORDERS = (("automatic", "auto"), ("masks-first", "m"))


def spread(v_a: list[float], v_b: list[float]) -> dict:
    """{diffs, sd}: the formula of eval.realcheck_sizing on two lists of item volumes (paired by volume rank)."""
    if len(v_a) != len(v_b) or not v_a:
        raise ValueError(f"the two scans must hold the same number of items (got {len(v_a)} and {len(v_b)})")
    a, b = sorted(v_a), sorted(v_b)
    d = [100.0 * abs(x - y) / ((x + y) / 2.0) for x, y in zip(a, b)]
    return {"diffs_pct": d, "sd_pct": math.sqrt(sum(x * x / 2.0 for x in d) / len(d))}


def sd_from_diffs(d: list[float]) -> float:
    return math.sqrt(sum(x * x / 2.0 for x in d) / len(d))


def read_run(path: Path) -> dict:
    j = json.loads(Path(path).read_text())
    items = [it.get("volume_pipeline_ml", it.get("volume_ml")) for it in j.get("items", [])]
    rf = (((j.get("support") or {}).get("pose_correct") or {}).get("refine")) or {}
    return {"volumes_ml": sorted(float(x) for x in items), "refine": rf.get("mode"), "gain_all": rf.get("gain_all"), "gain_obj": rf.get("gain_obj")}


def compute(famm: Path, sizing: Path, power: Path | None = None) -> dict:
    sz = json.loads(Path(sizing).read_text())
    out: dict = {"formula": "d_i = 100 |v_plate - v_towel| / mean(v_plate, v_towel); SD = sqrt(mean_i(d_i^2 / 2)); items paired by volume rank; N = 2 differences",
                 "sources": {"sizing": str(sizing), "famm": str(famm), "scans": list(SCANS)}}
    out["realcheck"] = {"note": "docs/REAL_CHECK.md T4: stored SAM 3 masks given to run_meal first, all frames (the cells the session's sample size was derived from)",
                        "diffs_pct": sz["between_scan_diff_pct"], "sd_pct": sd_from_diffs(sz["between_scan_diff_pct"]), "sd_pct_in_sizing_json": sz["between_scan_sd_pct"]}
    for name, sub in ORDERS:
        runs = {sc: read_run(Path(famm) / sub / "runs" / "FROZEN1" / "real" / f"{sc}.json") for sc in SCANS}
        s = spread(runs[SCANS[0]]["volumes_ml"], runs[SCANS[1]]["volumes_ml"])
        out[name] = {"volumes_ml": {sc: runs[sc]["volumes_ml"] for sc in SCANS}, "refine": {sc: runs[sc]["refine"] for sc in SCANS},
                     "gain_all": {sc: runs[sc]["gain_all"] for sc in SCANS}, **s, "sd_of_three_scan_mean_pct": s["sd_pct"] / math.sqrt(3.0)}
    out["realcheck"]["sd_of_three_scan_mean_pct"] = out["realcheck"]["sd_pct"] / math.sqrt(3.0)
    if power:
        sc = json.loads(Path(power).read_text())["scenarios"]
        out["power_cells_item_mean_sd_pct"] = [x["sd"] for x in sc]
        out["power_source"] = str(power)
    return out


def markdown(r: dict) -> str:
    L = ["# A3 basis: between-scan spread of the same item's volume on the two existing real scans, by stage order", "",
         f"Tool `pipeline/tools/a3_basis.py`; formula: {r['formula']}.  Sources: `{r['sources']['sizing']}` (REAL_CHECK T4), the FROZEN1 run files under `{r['sources']['famm']}/{{auto,m}}/runs/FROZEN1/real/`.", "",
         "| cells | pose refinement on plate scan / towel scan | item differences between the scans, % | between-scan SD, % (N = 2 differences) | SD of the mean of three scans, % |", "|---|---|---|---|---|"]
    rc = r["realcheck"]
    L.append(f"| REAL_CHECK T4 (stored masks first, `sizing.json`) | not recorded here | {', '.join(f'{x:.2f}' for x in rc['diffs_pct'])} | **{rc['sd_pct']:.2f}** (sizing.json: {rc['sd_pct_in_sizing_json']:.2f}) | {rc['sd_of_three_scan_mean_pct']:.2f} |")
    for name, _ in ORDERS:
        o = r[name]
        rf = " / ".join(f"{o['refine'][sc]} ({o['gain_all'][sc]:.3f})" for sc in SCANS)
        L.append(f"| FROZEN1, {name} order (family-M run files) | {rf} | {', '.join(f'{x:.2f}' for x in o['diffs_pct'])} | **{o['sd_pct']:.2f}** | {o['sd_of_three_scan_mean_pct']:.2f} |")
    if "power_cells_item_mean_sd_pct" in r:
        L += ["", "Error SD of the item mean (three scans averaged) in the power cells of the registered design (`" + r["power_source"] + "`, `scenarios`): "
              + ", ".join(f"{x:.2f}" for x in r["power_cells_item_mean_sd_pct"]) + " %."]
    L += ["", "Volumes (mL) behind the rows, smaller item first (plate scan; towel scan): " + "; ".join(
        f"{name}: " + ", ".join(f"{sc[9:15]} {[round(v, 3) for v in r[name]['volumes_ml'][sc]]}" for sc in SCANS) for name, _ in ORDERS) + ".", "",
        "Caveat: two scans, two items, N = 2 differences; the spread is itself very uncertain (docs/REAL_CHECK.md T4).  The truth of the two real items is a handbook-density quotient, not a measured volume, "
        "but the between-scan spread does not use any truth.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--famm", type=Path, required=True)
    ap.add_argument("--sizing", type=Path, required=True)
    ap.add_argument("--power", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    r = compute(a.famm, a.sizing, a.power)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "between_scan_sd.json").write_text(json.dumps(r, indent=1))
    md = markdown(r)
    (a.out / "between_scan_sd.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
