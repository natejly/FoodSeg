"""realsession_a9_mutants: the deliberate-defect run on pipeline/eval/realsession_support.py (amendment A9 of docs/REAL_SESSION_PREREG.md; track MAIN/realsession A9, stage 2).

    PYTHONPATH=pipeline:. python -m tools.realsession_a9_mutants [--out results/realsession/a9_rehearsal] [--only ID ...]

Each mutant is ONE textual change of the module (a sign, a denominator, mm for m, a comparison, a column, a plate lookup, E1s and E2s swapped, ...).  The mutated source is written to a temporary file and
loaded in place of `eval.realsession_support` by a pytest plugin (this module, `-p tools.realsession_a9_mutants`, switched on by the environment variable A9_MUTANT_FILE): the repository file is never
modified.  A mutant is CAUGHT when `pipeline/tests/test_realsession_support.py` fails on it.  The unmutated module is run first through the same mechanism and must pass, and every `old` text must occur
exactly once in the module, else the run stops (a stale mutant list is not a result).  Writes `mutation_check.csv` and `MUTATION_CHECK.md` (caught / total, the first failing test of each mutant) into --out.

Not mutated, and why: `rerun_masks_first_shifted` (it calls the pipeline: it is exercised by the rehearsal runs, whose shift-0 results the identity gate compares with the committed readout) and the
formatting-only strings of the tables.  Equivalent mutants (no observable change) are not listed: the order of the arguments of the distance (centroid - centre or centre - centroid has the same length).
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "pipeline/eval/realsession_support.py"
TESTS = REPO / "pipeline/tests/test_realsession_support.py"

# (id, area, what the defect is, old text (must occur exactly once), new text)
MUTANTS: list[tuple[str, str, str, str, str]] = [
    ("M01", "units", "the fit's floor in metres instead of millimetres", "return 1e3 * DISH_MIN_M", "return DISH_MIN_M"),
    ("M02", "units", "the fit's floor with the wrong factor (1e2)", "return 1e3 * DISH_MIN_M", "return 1e2 * DISH_MIN_M"),
    ("M03", "minimum test", "the minimum flag inverted", "return b is not None and abs(b - floor_mm()) <= tol_mm", "return b is not None and abs(b - floor_mm()) >= tol_mm"),
    ("M04", "minimum test", "one-sided: every base at or below the floor is flagged", "return b is not None and abs(b - floor_mm()) <= tol_mm", "return b is not None and b - floor_mm() <= tol_mm"),
    ("M05", "minimum test", "tolerance of 0.1 mm instead of 1e-6", "return b is not None and abs(b - floor_mm()) <= tol_mm", "return b is not None and abs(b - floor_mm()) <= 0.1"),
    ("M06", "minimum test", "no base counts as at the minimum", "return b is not None and abs(b - floor_mm()) <= tol_mm", "return b is None or abs(b - floor_mm()) <= tol_mm"),
    ("M07", "kinds of base", "a dish lift of exactly 1 mm builds a flat base", "if dz is not None and dz > FLAT_MIN_MM:", "if dz is not None and dz >= FLAT_MIN_MM:"),
    ("M08", "kinds of base", "a ring lift of 0 builds a ring plane", "elif ring is not None and ring > 0.0:", "elif ring is not None and ring >= 0.0:"),
    ("M09", "kinds of base", "curved and flat swapped", 'kind, base = ("curved surface", None) if curved else ("flat", dz)', 'kind, base = ("flat", dz) if curved else ("curved surface", None)'),
    ("M10", "kinds of base", "a curved surface counts as reached by the shift", '"shiftable": kind in SHIFTABLE', '"shiftable": kind != "fused plane"'),
    ("M11", "kinds of base", "a fused plane counts as reached by the shift", '"shiftable": kind in SHIFTABLE', '"shiftable": kind != "curved surface"'),
    ("M12", "slope", "sign of the slope (per mm lowered instead of raised)", "else (b - a) / (2.0 * h_mm)", "else (a - b) / (2.0 * h_mm)"),
    ("M13", "slope", "denominator h instead of 2h", "else (b - a) / (2.0 * h_mm)", "else (b - a) / h_mm"),
    ("M14", "slope", "denominator 2 whatever h", "else (b - a) / (2.0 * h_mm)", "else (b - a) / 2.0"),
    ("M15", "slope", "percent without the factor 100", "else 100.0 * x / ref", "else x / ref"),
    ("M16", "support error", "support error with the sign of the shift", "else a - b\n", "else b - a\n"),
    ("M17", "measured shift", "shift = base - measured (the wrong direction)", "else round(-e, SHIFT_DECIMALS) + 0.0", "else round(e, SHIFT_DECIMALS) + 0.0"),
    ("M18", "measured shift", "shift rounded to 0.1 mm", "else round(-e, SHIFT_DECIMALS) + 0.0", "else round(-e, 1) + 0.0"),
    ("M19", "measured shift", "a shift of -0.0 is not normalised", "else round(-e, SHIFT_DECIMALS) + 0.0", "else round(-e, SHIFT_DECIMALS)"),
    ("M20", "distance", "distance in metres instead of millimetres", "return 1e3 * float(np.linalg.norm(v - (v @ n) * n))", "return float(np.linalg.norm(v - (v @ n) * n))"),
    ("M21", "distance", "the part along the normal is not removed", "return 1e3 * float(np.linalg.norm(v - (v @ n) * n))", "return 1e3 * float(np.linalg.norm(v))"),
    ("M22", "distance", "the normal is not normalised", "n = n / np.linalg.norm(n)", "n = n"),
    ("M23", "file name", "a shift tag without its sign", 'return f"{round(float(shift_mm), SHIFT_DECIMALS) + 0.0:+.3f}"', 'return f"{round(float(shift_mm), SHIFT_DECIMALS) + 0.0:.3f}"'),
    ("M24", "file name", "a shift tag of -0.000", 'return f"{round(float(shift_mm), SHIFT_DECIMALS) + 0.0:+.3f}"', 'return f"{float(shift_mm):+.3f}"'),
    ("M25", "identity gate", "relative tolerance 1e-2", "math.isclose(a, b, rel_tol=IDENTITY_REL_TOL, abs_tol=IDENTITY_ABS_TOL)", "math.isclose(a, b, rel_tol=1e-2, abs_tol=IDENTITY_ABS_TOL)"),
    ("M26", "identity gate", "E1 of the row against the carve of the re-run", '("E1 plane closing", row.get("plane_ml"), run_item.get("volume_plane_ml"))', '("E1 plane closing", row.get("plane_ml"), run_item.get("volume_ml"))'),
    ("M27", "identity gate", "the envelope of the row against the carve of the re-run", 'row.get("envelope_ml"), run_item.get("volume_envelope_ml"))', 'row.get("envelope_ml"), run_item.get("volume_ml"))'),
    ("M28", "identity gate", "a cell passes when ANY item reproduces its row", 'return {"ok": all(x["ok"] for x in res), "max_rel"', 'return {"ok": any(x["ok"] for x in res), "max_rel"'),
    ("M29", "identity gate", "a failing gate does not stop the cell", '    if ident["ok"]:\n        for s in plan_shifts(cell, run0, floors):', '    if True:\n        for s in plan_shifts(cell, run0, floors):'),
    ("M30", "item lookup", "an item is looked up by an id that differs", 'and int(it["id"]) == int(item_id):', 'and int(it["id"]) != int(item_id):'),
    ("M31", "plate_floor.csv", "100 mm is rejected", "if not math.isfinite(mm) or mm < 0 or mm > PLATE_FLOOR_MAX_MM:", "if not math.isfinite(mm) or mm < 0 or mm >= PLATE_FLOOR_MAX_MM:"),
    ("M32", "plate_floor.csv", "0 mm is rejected", "if not math.isfinite(mm) or mm < 0 or mm > PLATE_FLOOR_MAX_MM:", "if not math.isfinite(mm) or mm <= 0 or mm > PLATE_FLOOR_MAX_MM:"),
    ("M33", "plate_floor.csv", "no upper limit", "if not math.isfinite(mm) or mm < 0 or mm > PLATE_FLOOR_MAX_MM:", "if not math.isfinite(mm) or mm < 0:"),
    ("M34", "plate_floor.csv", "a negative value is accepted", "if not math.isfinite(mm) or mm < 0 or mm > PLATE_FLOOR_MAX_MM:", "if not math.isfinite(mm) or mm > PLATE_FLOOR_MAX_MM:"),
    ("M35", "plate_floor.csv", "an exponent is accepted as a number", r'_NUM_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")', r'_NUM_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")'),
    ("M36", "plate_floor.csv", "an unknown plate id is accepted", "elif pid not in known:", "elif False:"),
    ("M37", "plate_floor.csv", "the plate id is matched without regard to case", "elif pid not in known:", "elif pid.lower() not in by_lower:"),
    ("M38", "plate_floor.csv", "a duplicate plate id is accepted", "if pid in seen and not bad:", "if False:"),
    ("M39", "plate_floor.csv", "any two-field first line is a header", 'if fields != ["plate_id", "mm"]:', "if len(fields) != 2:"),
    ("M40", "plate_floor.csv", "a line with more than two fields is accepted", "if len(fields) != 2:\n            problems.append", "if len(fields) < 2:\n            problems.append"),
    ("M41", "plate_floor.csv", "the plates without a line are the plates with a line", "return floors, [p for p in known if p not in floors]", "return floors, [p for p in known if p in floors]"),
    ("M42", "plate_floor.csv", "a missing file is an error of the command", "return read_plate_floor(path, plates) if path is not None and Path(path).is_file() else None", "return read_plate_floor(path, plates)"),
    ("M43", "plate_floor.csv", "a byte-order mark is not skipped", 'text = path.read_text(encoding="utf-8-sig")', 'text = path.read_text(encoding="utf-8")'),
    ("M44", "plate_floor.csv", "a comment line is read as data", 'if not line or line.startswith("#"):', "if not line:"),
    ("M45", "shifts of a cell", "measured shift computed as base - measured", 'out.append(measured_shift_mm(b["base_mm"], measured))', 'out.append(measured_shift_mm(measured, b["base_mm"]))'),
    ("M46", "shifts of a cell", "no run at +1 mm", "out += [-PM_MM, PM_MM]", "out += [-PM_MM]"),
    ("M47", "shifts of a cell", "the plate lookup uses the scan folder", 'measured = (floors or {}).get(cell["plate_id"])\n    for r in cell["rows"]:', 'measured = (floors or {}).get(cell["scan"])\n    for r in cell["rows"]:'),
    ("M48", "resume", "a finished run is run again", "if old is not None and not (retry_errors and \"error\" in old):", "if False:"),
    ("M49", "resume", "an error record is always run again", "if old is not None and not (retry_errors and \"error\" in old):", "if old is not None and not (retry_errors or \"error\" in old):"),
    ("M50", "guard", "the guard accepts fewer planes than items", '"ok": calls == n_shiftable}', '"ok": calls <= n_shiftable}'),
    ("M51", "guard", "the guard accepts more planes than items", '"ok": calls == n_shiftable}', '"ok": calls >= n_shiftable}'),
    ("M52", "table", "the slope of E1 from the carve volumes and of E2 from the plane volumes", 's1, s2 = slope_per_mm(im.get("volume_plane_ml"), ip.get("volume_plane_ml")), slope_per_mm(im.get("volume_ml"), ip.get("volume_ml"))',
     's1, s2 = slope_per_mm(im.get("volume_ml"), ip.get("volume_ml")), slope_per_mm(im.get("volume_plane_ml"), ip.get("volume_plane_ml"))'),
    ("M53", "table", "the runs at -1 and +1 mm swapped", 'rm, rp = load_run(out, cell["scan"], cell["arm"], -PM_MM), load_run(out, cell["scan"], cell["arm"], PM_MM)', 'rm, rp = load_run(out, cell["scan"], cell["arm"], PM_MM), load_run(out, cell["scan"], cell["arm"], -PM_MM)'),
    ("M54", "table", "E1s and E2s swapped", 'arms = TV.arm_volumes(its.get("volume_ml"), its.get("volume_plane_ml"))', 'arms = TV.arm_volumes(its.get("volume_plane_ml"), its.get("volume_ml"))'),
    ("M55", "table", "the plate lookup of the table uses the scan folder", 'measured = (floors or {}).get(r["plate_id"])\n            if floors is None:', 'measured = (floors or {}).get(r["scan_folder"])\n            if floors is None:'),
    ("M56", "table", "the measured shift computed as base - measured", "s = measured_shift_mm(b[\"base_mm\"], measured)\n            rec.update(", "s = measured_shift_mm(measured, b[\"base_mm\"])\n            rec.update("),
    ("M57", "table", "the support error with the wrong sign", "support_error_mm=support_error_mm(b[\"base_mm\"], measured)", "support_error_mm=support_error_mm(measured, b[\"base_mm\"])"),
    ("M58", "table", "the minimum flag inverted in the table", "at_min=at_minimum(b[\"base_mm\"])", "at_min=not at_minimum(b[\"base_mm\"])"),
    ("M59", "table", "the floor is active only above 5 mm", "else run0[\"dish_surface\"][\"h_med_mm\"] >= floor_mm())", "else run0[\"dish_surface\"][\"h_med_mm\"] > floor_mm())"),
    ("M60", "table", "the slope in % of the truth taken against E1", 'slope_e1_pct_truth_per_mm=pct_of(s1, r["vol_truth_ml"])', 'slope_e1_pct_truth_per_mm=pct_of(s1, r["plane_ml"])'),
    ("M61", "table", "the slope of E2 in % of its own volume taken against E1", 'slope_e2_pct_own_per_mm=pct_of(s2, r["carve_ml"])', 'slope_e2_pct_own_per_mm=pct_of(s2, r["plane_ml"])'),
    ("M62", "table", "the errors of E1s to E4s against the shipped volume instead of the truth", 'rec.update({f"err_{k}s_pct": RS.pct(arms[k], r["vol_truth_ml"]) for k in ARMS_S})', 'rec.update({f"err_{k}s_pct": RS.pct(arms[k], r["stock_ml"]) for k in ARMS_S})'),
    ("M63", "table", "the A8 tables of the two row sets exchanged", 'a8_used, a8_meas = TV.summarize_a8(used, boot, seed), TV.summarize_a8(meas, boot, seed)', 'a8_used, a8_meas = TV.summarize_a8(meas, boot, seed), TV.summarize_a8(used, boot, seed)'),
    ("M64", "table", "the substituted rows keep the old E1 error", 'sub[f"err_{k}_pct"] = RS.pct(arms[k], r["vol_truth_ml"])', 'sub[f"err_{k}_pct"] = r[f"err_{k}_pct"]'),
    ("M65", "expectation", "E1s within 50 % instead of 5 %", 'abs(e1["est"]) <= 5.0', 'abs(e1["est"]) <= 50.0'),
    ("M66", "expectation", "E2s 'high' means below 0", 'e2["est"] > 0.0', 'e2["est"] < 0.0'),
    ("M67", "expectation", "E1 'low' means above 0", 'm["est"] < 0.0', 'm["est"] > 0.0'),
    ("M68", "expectation", "the 'at the floor' group takes the rows that are not at the floor", '("at_min", lambda x: x["at_min"] is True)', '("at_min", lambda x: x["at_min"] is False)'),
    ("M69", "table", "the median of the slope range is the upper middle element", "(median {_fmt(statistics.median(v), 2, True)}", "(median {_fmt(v[len(v) // 2], 2, True)}"),
    ("M70", "cells", "every cell is a guided (FROZEN1) cell", 'arm = TV.ARM_OF_MODE.get(r["mode"], "FROZEN1")', 'arm = "FROZEN1"'),
    ("M71", "cells", "the automatic order is read", "return TV._usable(rows, ORDER)", 'return TV._usable(rows, "automatic")'),
    ("M72", "command line", "the session's default reference is the density", 'default="displacement")\n    a = ap.parse_args(argv)', 'default="density")\n    a = ap.parse_args(argv)'),
    ("M73", "command line", "a shard takes the cells from its number on, not every nth", "cells = cells_of(rows)[a.shard::a.nshards]", "cells = cells_of(rows)[a.shard:]"),
    ("M74", "command line", "the default plate_floor.csv is looked for next to scans.csv", "path = a.plate_floor if a.plate_floor else Path(a.items).parent / PLATE_FLOOR_FILE", "path = a.plate_floor if a.plate_floor else Path(a.items).parent.parent / PLATE_FLOOR_FILE"),
    ("M75", "command line", "a faulty plate_floor.csv does not stop the command", "except PlateFloorError as e:", "except ZeroDivisionError as e:"),
    ("M76", "command line", "masks-list names the folder without the root/ prefix", 'print(f"root/runs/{c[\'arm\']}/{sset}/{c[\'scan\']}.masks")', 'print(f"runs/{c[\'arm\']}/{sset}/{c[\'scan\']}.masks")'),
    ("M77", "staging", "the staged masks are linked from the wrong arm folder", 'src_masks = Path(masks_root) / "runs" / arm / sset / f"{scan}.masks"', 'src_masks = Path(masks_root) / "runs" / sset / arm / f"{scan}.masks"'),
    ("M78", "captures", "the orbit centre is not restored after the run", "    finally:\n        RM.view_policy, RM.item_volume_result = saved_vp, saved_ivr", "    finally:\n        pass"),
    ("M79", "captures", "the centroid is the maximum of the points", 'out["centroid_xyz"] = [float(x) for x in np.asarray(item_pts, float).mean(0)]', 'out["centroid_xyz"] = [float(x) for x in np.asarray(item_pts, float).max(0)]'),
    ("M80", "captures", "the orbit centre is the camera aim of the wrong call", 'rec["orbit_centre"] = [float(x) for x in RM.look_at(scan)]', 'rec["orbit_centre"] = [0.0, 0.0, 0.0]'),
]


# ------------------------------------------------------------------------------------------------------------------------------ the pytest plugin (switched on by A9_MUTANT_FILE)
def _install() -> None:
    f = os.environ.get("A9_MUTANT_FILE")
    if not f:
        return
    import eval                                                                  # noqa: F401  (the package; the module below replaces eval.realsession_support)
    src = Path(f).read_text()
    mod = types.ModuleType("eval.realsession_support")
    mod.__file__ = str(MODULE)
    sys.modules["eval.realsession_support"] = mod
    exec(compile(src, f, "exec"), mod.__dict__)                                  # noqa: S102
    eval.realsession_support = mod


_install()


# ------------------------------------------------------------------------------------------------------------------------------ the runner
def run_tests(mutated_source: str | None, tag: str) -> tuple[bool, str, str]:
    """-> (tests passed, the first failing test or '', the last line of pytest's output)."""
    env = dict(os.environ, PYTHONPATH=f"{REPO / 'pipeline'}:{REPO}")
    tmp = None
    if mutated_source is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=f"_{tag}.py", delete=False)
        tmp.write(mutated_source)
        tmp.close()
        env["A9_MUTANT_FILE"] = tmp.name
    else:
        env.pop("A9_MUTANT_FILE", None)
    try:
        cmd = [sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "tools.realsession_a9_mutants", "-p", "no:cacheprovider", str(TESTS)]
        p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=600)
    finally:
        if tmp is not None:
            os.unlink(tmp.name)
    out = p.stdout + p.stderr
    first = next((m.group(1) for m in re.finditer(r"^FAILED \S+?::(\S+)", out, re.M)), "")
    if not first and p.returncode != 0:
        first = "(collection or import error)"
    last = [ln for ln in out.strip().splitlines() if ln.strip()][-1] if out.strip() else ""
    return p.returncode == 0, first, last


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/realsession/a9_rehearsal")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    text = MODULE.read_text()
    for mid, _, _, old, new in MUTANTS:
        if text.count(old) != 1 or old == new:
            raise SystemExit(f"FATAL: mutant {mid}: the old text occurs {text.count(old)} times in {MODULE.name} (must be exactly once and must differ from the new text): {old[:90]!r}")
    ok, _, last = run_tests(text, "baseline")                                    # the unmutated module through the same plugin
    print(f"baseline (unmutated, through the plugin): {'pass' if ok else 'FAIL'}: {last}", flush=True)
    if not ok:
        raise SystemExit("FATAL: the unmutated module does not pass the tests through the plugin")
    rows = []
    for mid, area, what, old, new in MUTANTS:
        if a.only and mid not in a.only:
            continue
        passed, first, last = run_tests(text.replace(old, new), mid)
        rows.append({"id": mid, "area": area, "defect": what, "caught": not passed, "first_failing_test": first if not passed else "", "pytest_last_line": last})
        print(f"{mid} {'CAUGHT' if not passed else 'SURVIVED'} {area}: {what}", flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "mutation_check.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    caught = sum(1 for r in rows if r["caught"])
    L = ["# Deliberate-defect run on `pipeline/eval/realsession_support.py` (amendment A9)", "",
         f"**{caught} of {len(rows)} mutants caught** by `pipeline/tests/test_realsession_support.py` (a mutant is caught when a test fails on it). Written by `python -m tools.realsession_a9_mutants`; "
         "the unmutated module passes through the same mechanism (baseline: " + last_baseline(rows, ok) + "). The repository file is never modified: each mutant is loaded in place of the module by a pytest plugin.", "",
         "| id | area | defect | caught | first failing test |", "|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['area']} | {r['defect']} | {'yes' if r['caught'] else '**NO**'} | {r['first_failing_test']} |" for r in rows]
    L += ["", "Not mutated: `rerun_masks_first_shifted` (it calls the pipeline; the rehearsal runs exercise it and the identity gate compares their shift-0 results with the committed readout) and the formatting-only strings of the tables."]
    (a.out / "MUTATION_CHECK.md").write_text("\n".join(L) + "\n")
    print(f"{caught} of {len(rows)} mutants caught; survivors: {[r['id'] for r in rows if not r['caught']]}")
    return 0 if caught == len(rows) else 1


def last_baseline(rows, ok) -> str:
    return "pass" if ok else "FAIL"


if __name__ == "__main__":
    sys.exit(main())
