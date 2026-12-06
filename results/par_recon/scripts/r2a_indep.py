"""r2a_indep: the independent check of stage 2a of track PAR/recon (docs/RECON_ANATOMY.md).  Standard library only (no numpy, no pandas); it does not import the module or the tables script.

    python3 -I r2a_indep.py --items items.csv --tables tables.json --cells cells.csv --ref extent_rows.csv --gates gates.json --out indep_check.txt

Checks, each counted:
  1. the three-term split of every cell of the per-item file is recomputed from the primitive heights (hM - hP = T1 + T2 + T3, T1 = true top - lift maximum, T2 = lift maximum - lift 99th percentile,
     T3 = - lowest true sample height) and must add up to hM - hP and equal the stored terms (tolerance 1e-6 mm);
  2. every median of tables.json (every cell group, every measure, in mm and in percent of the item height) and every paired median of rung B minus rung NP is recomputed from the per-item file
     with `statistics.median` (non-finite values skipped) and must equal the stored value (tolerance 1e-9, relative or absolute);
  3. the identity gate is recomputed from cells.csv and MAIN's rows: hP, LP, WP of every cell against MAIN's with the relative difference, its maximum equal to gates.json's;
  4. the derived columns of the per-item file (h_base = dz - T3, bias minus null).
Exit code 0 only when there is no mismatch.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics

TOL = 1e-9
SPLIT_TOL_MM = 1e-6


def fnum(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def med(values) -> float:
    v = [x for x in values if math.isfinite(x)]
    return statistics.median(v) if v else float("nan")


def close(a: float, b: float, tol: float = TOL) -> bool:
    if math.isnan(a) and math.isnan(b):
        return True
    if math.isnan(a) or math.isnan(b):
        return False
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--tables", required=True)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--gates", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    items, tables, gates = read(a.items), json.load(open(a.tables)), json.load(open(a.gates))
    lines, n_checks, n_bad = [], 0, 0

    def check(ok: bool, msg: str) -> None:
        nonlocal n_checks, n_bad
        n_checks += 1
        if not ok:
            n_bad += 1
            if n_bad <= 40:
                lines.append("MISMATCH " + msg)

    # 1. the split, from the primitive heights
    worst = 0.0
    for r in items:
        hM, hP = fnum(r["hM"]), fnum(r["hP"])
        t1 = fnum(r["zT_max_mm"]) - fnum(r["zP_max_mm"])
        t2 = fnum(r["zP_max_mm"]) - fnum(r["zP_p99_mm"])
        t3 = -fnum(r["zT_min_mm"])
        deficit = (hM - hP) * 1000.0
        worst = max(worst, abs(deficit - (t1 + t2 + t3)))
        key = f"{r['celltag']} {r['scene']}"
        check(abs(deficit - (t1 + t2 + t3)) < SPLIT_TOL_MM, f"split of {key}: hM - hP {deficit} vs {t1 + t2 + t3}")
        for name, mine in (("T1_mm", t1), ("T2_mm", t2), ("T3_mm", t3), ("deficit_mm", deficit)):
            check(abs(fnum(r[name]) - mine) < SPLIT_TOL_MM, f"stored {name} of {key}: {r[name]} vs {mine}")
        check(abs(hP * 1000.0 - fnum(r["zP_p99_mm"])) < SPLIT_TOL_MM, f"hP is the lift 99th percentile in {key}")
        check(abs(hM * 1000.0 - (fnum(r["zT_max_mm"]) - fnum(r["zT_min_mm"]))) < SPLIT_TOL_MM, f"hM is the true range in {key}")
        check(fnum(r["T2_mm"]) >= -SPLIT_TOL_MM, f"T2 never negative in {key}")
        check(close(fnum(r["base_above_plane_mm"]), fnum(r["ctx_dz_used_mm"]) - fnum(r["T3_mm"]), 1e-9), f"h_base column of {key}")
        check(close(fnum(r["bias_cap_net_mm"]), fnum(r["bias_cap_med_mm"]) - fnum(r["null_cap_med_mm"]), 1e-9), f"bias net column of {key}")
    lines.append(f"1. split: {len(items)} cells, largest |hM - hP - (T1 + T2 + T3)| = {worst:.3e} mm")

    # 2. medians of the tables
    by_group: dict = {}
    for r in items:
        by_group.setdefault(f"{r['rung']} {r['sensor']} {r['masks']}", []).append(r)
    n_med = 0
    for label, g in tables["groups"].items():
        rows = by_group.get(label, [])
        check(len(rows) == tables["n_items"][label], f"n items of {label}: {len(rows)} vs {tables['n_items'][label]}")
        for name, v in g.items():
            if name.endswith("__pct"):
                base = name[: -len("__pct")]
                vals = [100.0 * fnum(r[base]) / fnum(r["item_height_mm"]) if fnum(r["item_height_mm"]) > 0 else float("nan") for r in rows]
            else:
                vals = [fnum(r[name]) for r in rows]
            mine = med(vals)
            n_med += 1
            check(close(mine, fnum(v["med"])), f"median {name} of {label}: {mine} vs {v['med']}")
            check(int(sum(math.isfinite(x) for x in vals)) == v["n_items_with_value"], f"items with a value, {name} of {label}")
    lines.append(f"2. medians: {n_med} group medians recomputed")
    n_pair = 0
    for sen, p in tables.get("paired", {}).items():
        rb = {r["scene"]: r for r in by_group.get(f"B {sen} gt", [])}
        rn = {r["scene"]: r for r in by_group.get(f"NP {sen} gt", [])}
        common = sorted(set(rb) & set(rn))
        check(len(common) == p["n_items"], f"paired n items {sen}: {len(common)} vs {p['n_items']}")
        for name, v in p["measures"].items():
            if name.endswith("__pct"):
                base = name[: -len("__pct")]
                d = [100.0 * fnum(rb[s][base]) / fnum(rb[s]["item_height_mm"]) - 100.0 * fnum(rn[s][base]) / fnum(rn[s]["item_height_mm"]) for s in common]
            else:
                d = [fnum(rb[s][name]) - fnum(rn[s][name]) for s in common]
            n_pair += 1
            check(close(med(d), fnum(v["med"])), f"paired median {name} ({sen}): {med(d)} vs {v['med']}")
    lines.append(f"2b. paired B - NP: {n_pair} medians recomputed")

    # 3. the identity gate
    ref = {(r["celltag"], r["scene"]): r for r in read(a.ref)}
    cells = read(a.cells)
    mx: dict = {}
    n_fail = 0
    for r in cells:
        rr = ref.get((r["celltag"], r["scene"]))
        if rr is None:
            n_fail += 1
            continue
        bad = False
        for k in ("hP", "LP", "WP"):
            for src in (k, f"main_{k}"):
                d = abs(fnum(r[src]) - fnum(rr[k])) / max(abs(fnum(rr[k])), 1e-12)
                mx[src] = max(mx.get(src, 0.0), d)
                bad = bad or not d < 1e-6
        n_fail += bad
    for src, d in mx.items():
        check(close(d, fnum(gates["max_rel"][src]), 1e-12) or (d < 1e-12 and fnum(gates["max_rel"][src]) < 1e-12), f"gate max relative difference {src}: {d} vs {gates['max_rel'][src]}")
    check(len(cells) - n_fail == gates["n_pass"], f"gate cells that pass: {len(cells) - n_fail} vs {gates['n_pass']}")
    lines.append(f"3. gate: {len(cells)} cells, {len(cells) - n_fail} pass (hP, LP, WP below 1e-6), max relative difference " + ", ".join(f"{k} {v:.2e}" for k, v in mx.items()))
    lines.append(f"checks: {n_checks}, mismatches: {n_bad}")
    text = "\n".join(lines) + "\n"
    open(a.out, "w").write(text)
    print(text)
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
