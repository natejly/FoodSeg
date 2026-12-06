"""realsession_a11_check: the checks of the A11 code (amendment A11 of docs/REAL_SESSION_PREREG.md; track MAIN/realsession A11).

    PYTHONPATH=pipeline:. python -m tools.realsession_a11_check mutants  [--out results/realsession/a11_rehearsal] [--jobs 8] [--only ID ...] [--check-only]
    PYTHONPATH=pipeline:. python -m tools.realsession_a11_check identity --cluster identity_cluster.json --out results/realsession/a11_rehearsal

`mutants`: the deliberate-defect run on pipeline/eval/realsession_silsam.py and realsession_silsam_run.py.  Each mutant is ONE textual change (a constant, a sign, a key, a comparison, a swapped argument, a dropped filter).  The mutated source
is written to a temporary file and loaded in place of the module by a pytest plugin (this module, `-p tools.realsession_a11_check`, switched on by A11_MUTANT_FILE / A11_MUTANT_MODULE): the repository files are never modified.  A mutant is
CAUGHT when `pipeline/tests/test_realsession_silsam.py` fails on it.  The unmutated modules run first through the same mechanism and must pass; every `old` text must occur exactly once (a stale list is not a result).  Writes
`mutation_check.csv` and `MUTATION_CHECK.md` (caught / total, the first failing test of each mutant).  Not mutated, and why: `one_run` and `cell_task` (they call the pipeline: the rehearsal runs exercise them), `build_item_views`
(needs a scan folder with images: the rehearsal), the formatting-only strings of the tables.

`identity`: rehearsal (i): the replay of the midterm's stored inputs through the A11 code (the cluster file made by `rs_ss_identity.sh`) against the committed rows: `results/s3deasy/real/real_cells.json` (S_raw, S_ext, S_fuse, f = F_old,
S_mid = S_mid_old, f_other_tol = F, S_mid_other_tol = S_mid; tolerance 0.5 % or 0.2 mL, the one `tools.s3deasy_real_cells` uses) and `results/voldial/test/real_f7/` with the C4 and C5 volumes of `results/voldial/test/real_cells_arms.json`
(H5, H6, E5, E6; the same tolerance, the largest difference printed whatever it is).  Writes identity.csv, IDENTITY.md and identity.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODS = {"silsam": ("eval.realsession_silsam", REPO / "pipeline/eval/realsession_silsam.py"), "run": ("eval.realsession_silsam_run", REPO / "pipeline/eval/realsession_silsam_run.py")}
TESTS = REPO / "pipeline/tests/test_realsession_silsam.py"
REL_TOL, ABS_TOL = 0.005, 0.2                            # tools.s3deasy_real_cells: the identity of an arm with the midterm's row

# (id, module, area, the defect, old text (exactly once in the module), new text)
MUTANTS: list[tuple[str, str, str, str, str, str]] = [
    ("M01", "silsam", "arms", "the blend weight of C4, C5 and T1 is 0.5", "BLEND_W = 0.75", "BLEND_W = 0.5"),
    ("M02", "silsam", "arms", "H5 is read from the `only` variant", 'H_KEYS = {"h5": ("on_carve", "d8m8"), "h6": ("only", "d2m1")}', 'H_KEYS = {"h5": ("only", "d8m8"), "h6": ("only", "d2m1")}'),
    ("M03", "silsam", "arms", "H6 is read at d2m8", 'H_KEYS = {"h5": ("on_carve", "d8m8"), "h6": ("only", "d2m1")}', 'H_KEYS = {"h5": ("on_carve", "d8m8"), "h6": ("only", "d2m8")}'),
    ("M04", "silsam", "arms", "S_mid divides by 3", "return None if a is None or b is None else (a + b) / 2.0", "return None if a is None or b is None else (a + b) / 3.0"),
    ("M05", "silsam", "arms", "E5 blends H6", '"e5": TV.blend_volume(e1, h["h5"], BLEND_W)', '"e5": TV.blend_volume(e1, h["h6"], BLEND_W)'),
    ("M06", "silsam", "arms", "T1 blends S_mid_old", '"t1": TV.blend_volume(e1, s_mid, BLEND_W)}', '"t1": TV.blend_volume(e1, s_mid_old, BLEND_W)}'),
    ("M07", "silsam", "arms", "S_mid and S_mid_old swapped", "s_mid, s_mid_old = mean_volume(s_fuse, f_vol), mean_volume(s_fuse, f_old_vol)", "s_mid, s_mid_old = mean_volume(s_fuse, f_old_vol), mean_volume(s_fuse, f_vol)"),
    ("M08", "silsam", "arms", "F and F_old swapped in the arms", '"f": TV._num(f_vol), "f_old": TV._num(f_old_vol),', '"f": TV._num(f_old_vol), "f_old": TV._num(f_vol),'),
    ("M09", "silsam", "arms", "E6 with the weight 0.25 on plane closing", '"e6": TV.blend_volume(e1, h["h6"], BLEND_W)', '"e6": TV.blend_volume(e1, h["h6"], 0.25)'),
    ("M10", "silsam", "arms", "S_ext and S_fuse swapped in the arms", '"s_ext": TV._num(s_ext), "s_fuse": TV._num(s_fuse),', '"s_ext": TV._num(s_fuse), "s_fuse": TV._num(s_ext),'),
    ("M11", "silsam", "items", "the container and the clutter count as other items", "- {0, 253, 254})", "- {0})"),
    ("M12", "silsam", "neighbour filter", "a ring of 3 dilations instead of 6", "NBR_PX, NBR_RING_ITERATIONS = 20, 6", "NBR_PX, NBR_RING_ITERATIONS = 20, 3"),
    ("M13", "silsam", "neighbour filter", "a limit of 200 instead of 20", "NBR_PX, NBR_RING_ITERATIONS = 20, 6", "NBR_PX, NBR_RING_ITERATIONS = 200, 6"),
    ("M14", "silsam", "neighbour filter", "the ring includes the mask itself", "ring = ndi.binary_dilation(mask, iterations=iterations) & ~mask", "ring = ndi.binary_dilation(mask, iterations=iterations)"),
    ("M15", "silsam", "hull frames", "the floor of the valid frame is 150 px", "HULL_MIN_ABS_PX, HULL_MIN_REL = 1500, 0.2", "HULL_MIN_ABS_PX, HULL_MIN_REL = 150, 0.2"),
    ("M16", "silsam", "hull frames", "the relative part of the valid frame is 0.5", "HULL_MIN_ABS_PX, HULL_MIN_REL = 1500, 0.2", "HULL_MIN_ABS_PX, HULL_MIN_REL = 1500, 0.5"),
    ("M17", "silsam", "hull frames", "the valid frame takes the smaller of the floor and the relative part", "if a >= max(min_abs, min_rel * med)}", "if a >= min(min_abs, min_rel * med)}"),
    ("M18", "silsam", "items", "the merged raw labels of an item are not relabelled", "return np.where(np.isin(lab, np.asarray(label_ids, dtype=lab.dtype)), iid, lab)", "return lab"),
    ("M19", "silsam", "items", "the other items' points are every labelled point", "return np.asarray(xyz)[np.isin(np.asarray(lab), np.asarray(other_ids, dtype=np.asarray(lab).dtype))].astype(float)", "return np.asarray(xyz)[np.asarray(lab) > 0].astype(float)"),
    ("M20", "silsam", "hull frames", "a frame without normal tracking is a hull frame", "if normal.get(i, False) and i in table and p.exists():", "if i in table and p.exists():"),
    ("M21", "silsam", "hull views", "the other items' pixels are the item's own", "np.isin(lm, self.item_ids), np.isin(lm, self.other_ids), depth)", "np.isin(lm, self.item_ids), np.isin(lm, self.item_ids), depth)"),
    ("M22", "silsam", "hull", "F is made without the depth rule of the later rule", "v_new, d_new = FU.hull_x_heightmap(grid, item, views, excl=excl, other_tol=FU.OTHER_TOL)", "v_new, d_new = FU.hull_x_heightmap(grid, item, views, excl=excl, other_tol=None)"),
    ("M23", "silsam", "hull", "F_old excludes the voxels under the other items' top", "v_old, d_old = FU.hull_x_heightmap(grid, item, views)", "v_old, d_old = FU.hull_x_heightmap(grid, item, views, excl=FU.other_items_occ(grid, other_pts))"),
    ("M24", "silsam", "hull", "one valid frame is enough for a hull", "    if len(views) < 2:\n        return {\"f_old\": None", "    if len(views) < 1:\n        return {\"f_old\": None"),
    ("M25", "silsam", "meshes", "two usable meshes are enough (session threshold 2)", "MIN_MESHES = MIN_FUSE = 3", "MIN_MESHES = MIN_FUSE = 2"),
    ("M26", "silsam", "items", "5 item points are enough for an item", "if len(item.P) < 50:", "if len(item.P) < 5:"),
    ("M27", "silsam", "truth", "the plan is never found to carry truth", 'return not any(any(f == k or (f != "item_id" and f in k) for f in FORBIDDEN_PLAN_KEYS) for k in keys(plan))', "return True"),
    ("M28", "silsam", "plan", "the measured height is looked up by the scan, not the plate", '"measured_mm": None if not floors else floors.get(c["plate_id"])})', '"measured_mm": None if not floors else floors.get(c["scan"])})'),
    ("M29", "silsam", "s variants", "the shift is base - measured", 'return RSUP.measured_shift_mm(b["base_mm"], measured_mm)', 'return RSUP.measured_shift_mm(measured_mm, b["base_mm"])'),
    ("M30", "silsam", "s variants", "an item whose base the shift does not reach has an s variant", 'if not b.get("shiftable") or b.get("base_mm") is None:', 'if b.get("base_mm") is None:'),
    ("M31", "silsam", "s variants", "the s variant reads the run at shift 0", "run_s = run0 if shift == 0.0 else read_run(a11, scan, arm, shift)", "run_s = run0"),
    ("M32", "silsam", "s variants", "the s variant reads the fits of shift 0", 'key = f"s{tag_of(shift)}"', 'key = "s+0.000"'),
    ("M33", "silsam", "gate", "a failed identity gate does not stop the rows of the cell", '        if not ident["ok"]:\n            r["status_a11"], r["a11_why"] = "identity gate failed"', '        if False:\n            r["status_a11"], r["a11_why"] = "identity gate failed"'),
    ("M34", "silsam", "statistics", "the rows of a failed cell enter the tables", 'used = [r for r in TV._usable(rows, ORDER, mode) if r.get("status_a11") == "ok"]', "used = TV._usable(rows, ORDER, mode)"),
    ("M35", "silsam", "statistics", "the reference E3 is E1", 'refcols = {"stock": "err_stock_pct", "e1": _col("e1", suffix), "e3": _col("e3", suffix)}', 'refcols = {"stock": "err_stock_pct", "e1": _col("e1", suffix), "e3": _col("e1", suffix)}'),
    ("M36", "silsam", "statistics", "the common-items block is the all-items block", "if restrict_common and arms:", "if False:"),
    ("M37", "silsam", "statistics", "the gaps count the rows that have a value", '"gaps": {k: sum(1 for r in used if r.get(col) is None)', '"gaps": {k: sum(1 for r in used if r.get(col) is not None)'),
    ("M38", "silsam", "errors", "the signed error is against the shipped gate's volume", 'e = _err(v, row["vol_truth_ml"]) if row.get("valid_volume") else None', 'e = _err(v, row["stock_ml"]) if row.get("valid_volume") else None'),
    ("M39", "silsam", "meshes", "an item with 2 usable meshes is not reported", 'if ss and (ss.get("n_meshes") or 0) < MIN_MESHES:', 'if ss and (ss.get("n_meshes") or 0) < 1:'),
    ("M40", "silsam", "tables", "the rows file holds every stage order", '("a11_rows.csv", fields, [r for r in rows2 if r["order"] == ORDER])', '("a11_rows.csv", fields, rows2)'),
    ("M41", "silsam", "columns", "the A8 error columns are not used for the base arms", 'return BASE_COLS[k] if (k in BASE_COLS and suffix == "") else f"{k}{suffix}_err_pct"', 'return f"{k}{suffix}_err_pct"'),
    ("M42", "silsam", "statistics", "the measured-support block reads the items without an s value", 'used = [r for r in used if (r["scan_folder"], r["item_id"]) in only_rows]', 'used = [r for r in used if (r["scan_folder"], r["item_id"]) not in only_rows]'),
    ("M43", "run", "audit", "a file under a gt folder is not refused", 'return p.name in FORBIDDEN_NAMES or "gt" in p.parts or "truth" in p.name.lower()', 'return p.name in FORBIDDEN_NAMES or "truth" in p.name.lower()'),
    ("M44", "run", "audit", "a file named like a truth file is not refused", 'or "truth" in p.name.lower()', "or False"),
    ("M45", "run", "audit", "plate_floor.csv is not a refused name", '"plate_floor.csv", "regions.csv"', '"regions.csv"'),
    ("M46", "run", "run record", "the other items of an item are its own labels", '"other_ids": SS.other_label_ids(iid, raw)', '"other_ids": SS.item_label_ids(iid, raw)'),
    ("M47", "run", "run record", "the base-shift guard always passes", '"ok": calls == n_shiftable}', '"ok": True}'),
    ("M48", "run", "collect", "the lift and the poses are collected", '"cells/*/views_i*.json", "sil/*.json"', '"cells/*/views_i*.json", "cells/*/*.npz", "sil/*.json"'),
    ("M49", "run", "shifts", "an item has no run at its measured shift", "return [0.0] + ([s] if s not in (None, 0.0) else [])", "return [0.0]"),
    ("M50", "run", "replay", "the replay of the midterm uses the session's thresholds", "min_meshes=1, min_fuse=2, with_hull=True, with_sam=True)", "min_meshes=3, min_fuse=3, with_hull=True, with_sam=True)"),
    ("M51", "run", "shifts", "the plan's measured height is ignored by the cell", 'SS.item_shift(SS.item_of(run0, it["pred_item_id"]), cell.get("measured_mm"))', 'SS.item_shift(SS.item_of(run0, it["pred_item_id"]), cell.get("plate_id"))'),
    # M52 to M54: the code exemption of the audit, added after rehearsal (ii) found that a tree deployed without compiled files made the audit refuse the source of surfbias_truth.py (the three mutants are new; M01 to M51 are the list of the first run)
    ("M52", "run", "audit", "the source of a module named like a truth file is refused again (no code exemption)", "if path.endswith(CODE_SUFFIXES) or any(h in path for h in LIBRARY_HINTS):", "if any(h in path for h in LIBRARY_HINTS):"),
    ("M53", "run", "audit", "every file is exempt as code (nothing is refused)", "if path.endswith(CODE_SUFFIXES) or any(h in path for h in LIBRARY_HINTS):", "if True or any(h in path for h in LIBRARY_HINTS):"),
    ("M54", "run", "audit", "the .py suffix is not a code suffix", 'CODE_SUFFIXES = (".py", ".pyc", ".pyo",', 'CODE_SUFFIXES = (".pyc", ".pyo",'),
]


# ------------------------------------------------------------------------------------------------------------------------------ the pytest plugin (switched on by A11_MUTANT_FILE)
def _install() -> None:
    f, name = os.environ.get("A11_MUTANT_FILE"), os.environ.get("A11_MUTANT_MODULE")
    if not f or not name:
        return
    import eval                                                                  # noqa: F401  (the package; the module below replaces the named one)
    mod = types.ModuleType(name)
    mod.__file__ = str(next(p for n, p in MODS.values() if n == name))
    sys.modules[name] = mod
    exec(compile(Path(f).read_text(), f, "exec"), mod.__dict__)                  # noqa: S102
    setattr(eval, name.split(".")[-1], mod)


_install()


HEAVY = ("test_the_chain_path_of_the_hull", "test_with_three_items", "test_the_replay_of_the_midterms", "test_an_item_with_fewer", "test_the_s_variants", "test_the_hull_frames", "test_one_valid_frame",
         "test_the_replay_with_two_views", "test_make_item_collects")


def ordered_tests() -> list[str]:
    """The test functions of the file with the cheap ones first (`-x` stops at the first failure, so a mutant that a cheap test catches costs seconds), as pytest node ids."""
    names = re.findall(r"^def (test_\w+)\(", TESTS.read_text(), re.M)
    cheap = [n for n in names if not n.startswith(HEAVY)]
    heavy = [n for n in names if n.startswith(HEAVY)]
    return [f"{TESTS}::{n}" for n in cheap + heavy]


def run_tests(module_key: str | None, mutated_source: str | None, tag: str) -> tuple[bool, str, str]:
    """-> (tests passed, the first failing test or '', the last line of pytest's output)."""
    env = dict(os.environ, PYTHONPATH=f"{REPO / 'pipeline'}:{REPO}")
    tmp = None
    env.pop("A11_MUTANT_FILE", None)
    env.pop("A11_MUTANT_MODULE", None)
    if mutated_source is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=f"_{tag}.py", delete=False)
        tmp.write(mutated_source)
        tmp.close()
        env["A11_MUTANT_FILE"], env["A11_MUTANT_MODULE"] = tmp.name, MODS[module_key][0]
    try:
        cmd = [sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "tools.realsession_a11_check", "-p", "no:cacheprovider", *ordered_tests()]
        p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=3000)
    finally:
        if tmp is not None:
            os.unlink(tmp.name)
    out = p.stdout + p.stderr
    first = next((m.group(1) for m in re.finditer(r"^FAILED \S+?::(\S+)", out, re.M)), "")
    if not first and p.returncode != 0:
        first = "(collection or import error)"
    last = [ln for ln in out.strip().splitlines() if ln.strip()][-1] if out.strip() else ""
    return p.returncode == 0, first, last


def write_reports(rows: list[dict], out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=lambda r: r["id"])
    with (out / "mutation_check.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    caught = sum(1 for r in rows if r["caught"])
    L = ["# Deliberate-defect run on `pipeline/eval/realsession_silsam.py` and `realsession_silsam_run.py` (amendment A11)", "",
         f"**{caught} of {len(rows)} mutants caught** by `pipeline/tests/test_realsession_silsam.py` (a mutant is caught when a test fails on it). Written by `python -m tools.realsession_a11_check mutants`; the unmutated modules pass through the same "
         "mechanism (baseline). The repository files are never modified: each mutant is loaded in place of its module by a pytest plugin.", "", "| id | module | area | defect | caught | first failing test | run |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['module']} | {r['area']} | {r['defect']} | {'yes' if r['caught'] in (True, 'True') else '**NO**'} | {r['first_failing_test']} | {r.get('source', '')} |" for r in rows]
    L += ["", "Not mutated: `one_run` and `cell_task` (they call the pipeline: the rehearsal runs exercise them), `build_item_views` (it needs a scan folder with images: the rehearsal), the formatting-only strings of the tables."]
    (out / "MUTATION_CHECK.md").write_text("\n".join(L) + "\n")
    print(f"{caught} of {len(rows)} mutants caught; survivors: {[r['id'] for r in rows if r['caught'] not in (True, 'True')]}")
    return 0 if caught == len(rows) else 1


def cmd_mutants(a) -> int:
    if a.merge:
        by_id: dict = {}
        for d in a.merge:                                                            # a later folder replaces the row of the same mutant (a re-run after a test was added); the source folder is recorded
            for r in csv.DictReader((d / "mutation_check.csv").open()):
                by_id[r["id"]] = {**r, "caught": r["caught"] == "True", "source": d.name}
        rows = list(by_id.values())
        if sorted(by_id) != sorted(m[0] for m in MUTANTS):
            raise SystemExit(f"FATAL: the merged shards hold {len(by_id)} mutants, the list has {len(MUTANTS)}: {sorted(set(m[0] for m in MUTANTS) - set(by_id))} missing")
        return write_reports(rows, a.out)
    texts = {k: p.read_text() for k, (_, p) in MODS.items()}
    for mid, mk, _, _, old, new in MUTANTS:
        if texts[mk].count(old) != 1 or old == new:
            raise SystemExit(f"FATAL: mutant {mid}: the old text occurs {texts[mk].count(old)} times in {MODS[mk][1].name} (must be exactly once and must differ from the new text): {old[:90]!r}")
    print(f"{len(MUTANTS)} mutants, every old text occurs exactly once", flush=True)
    if a.check_only:
        return 0
    if a.no_baseline:
        print("baseline skipped (--no-baseline): the caller has run the unmutated modules through the plugin on this test file", flush=True)
    else:
        ok, _, last = run_tests("silsam", texts["silsam"], "baseline_silsam")
        ok2, _, last2 = run_tests("run", texts["run"], "baseline_run")
        print(f"baseline (unmutated, through the plugin): silsam {'pass' if ok else 'FAIL'} ({last}); run {'pass' if ok2 else 'FAIL'} ({last2})", flush=True)
        if not (ok and ok2):
            raise SystemExit("FATAL: an unmutated module does not pass the tests through the plugin")
    todo = [m for m in MUTANTS if not a.only or m[0] in a.only][a.shard::a.nshards]

    def one(m):
        mid, mk, area, what, old, new = m
        passed, first, last = run_tests(mk, texts[mk].replace(old, new), mid)
        print(f"{mid} {'CAUGHT' if not passed else 'SURVIVED'} {area}: {what}", flush=True)
        return {"id": mid, "module": MODS[mk][1].name, "area": area, "defect": what, "caught": not passed, "first_failing_test": first if not passed else "", "pytest_last_line": last}

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, todo))
    return write_reports(rows, a.out)


# ------------------------------------------------------------------------------------------------------------------------------ rehearsal (i): identity with the committed rows
def _close(v, m) -> bool:
    return v is not None and m is not None and (abs(v - m) <= ABS_TOL or abs(v - m) <= REL_TOL * abs(m))


def cmd_identity(a) -> int:
    cl = json.loads(Path(a.cluster).read_text())
    rc = json.loads((REPO / "results/s3deasy/real/real_cells.json").read_text())["datasets"]["more"]
    rows: list[dict] = []
    mapping = (("S_raw", "s_raw"), ("S_ext", "s_ext"), ("S_fuse", "s_fuse"), ("f", "f_old"), ("S_mid", "s_mid_old"), ("f_other_tol", "f"), ("S_mid_other_tol", "s_mid"))
    for key, cell in cl.get("sarms", {}).items():
        scan, item = key.split("/")
        for committed, mine in mapping:
            v = cell["s_raw"] if mine == "s_raw" else cell["arms"][mine]
            ref = rc.get(f"{committed}/{scan}/{item.replace('_', ' ')}") or {}
            m = ref.get("volume_ml")
            rows.append({"arm_of_A11": {"s_raw": "S_raw (diagnostic)", "s_ext": "S_ext", "s_fuse": "S_fuse", "f_old": "F_old", "s_mid_old": "S_mid_old", "f": "F", "s_mid": "S_mid"}[mine], "committed_row": committed, "source": "results/s3deasy/real/real_cells.json (12-frame set)",
                         "cell": key, "a11_ml": v, "committed_ml": m, "midterm_ml": ref.get("midterm_ml"), "diff_ml": None if v is None or m is None else v - m, "within_tolerance": _close(v, m)})
    arms = json.loads((REPO / "results/voldial/test/real_cells_arms.json").read_text())
    cells = arms["cells"]
    for scan, rec in cl.get("f7", {}).items():
        carve = json.loads((REPO / f"results/voldial/test/real_f7/{scan}__nall_p0_carve__stock.json").read_text())
        auto = json.loads((REPO / f"results/voldial/test/real_f7/{scan}__nall_p0_auto__stock.json").read_text())
        for name, it in rec["items"].items():
            c_it = next(i for i in carve["items"] if i["name"] == name)
            a_it = next(i for i in auto["items"] if i["name"] == name)
            k = cells.index(f"{scan.replace('_scan', '')}:{name}")
            for mine, vol, src in (("H5", c_it["f7"]["vol"]["on_carve"]["d8m8"], "real_f7 on_carve d8m8"), ("H6", c_it["f7"]["vol"]["only"]["d2m1"], "real_f7 only d2m1"),
                                   ("E5", arms["arms"]["C4"]["volume_ml"][k], "real_cells_arms C4"), ("E6", arms["arms"]["C5"]["volume_ml"][k], "real_cells_arms C5")):
                v = it[mine.lower()]
                rows.append({"arm_of_A11": mine, "committed_row": src, "source": "results/voldial/test/real_f7 and real_cells_arms.json", "cell": f"{scan}/{name}", "a11_ml": v, "committed_ml": vol, "midterm_ml": None, "diff_ml": None if v is None else v - vol,
                             "within_tolerance": _close(v, vol)})
            rows.append({"arm_of_A11": "E1 (plane closing of the auto run)", "committed_row": "real_f7 auto volume_plane_ml", "source": "results/voldial/test/real_f7", "cell": f"{scan}/{name}", "a11_ml": it["volume_plane_ml"], "committed_ml": a_it["volume_plane_ml"],
                         "midterm_ml": None, "diff_ml": it["volume_plane_ml"] - a_it["volume_plane_ml"], "within_tolerance": _close(it["volume_plane_ml"], a_it["volume_plane_ml"])})
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "identity.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by: dict = {}
    for r in rows:
        d = by.setdefault(r["arm_of_A11"], {"n": 0, "n_within": 0, "max_abs_diff_ml": 0.0})
        d["n"] += 1
        d["n_within"] += int(bool(r["within_tolerance"]))
        d["max_abs_diff_ml"] = max(d["max_abs_diff_ml"], abs(r["diff_ml"]) if r["diff_ml"] is not None else float("inf"))
    ok = all(d["n"] == d["n_within"] for d in by.values()) and bool(by)
    (a.out / "identity.json").write_text(json.dumps({"ok": ok, "tolerance": {"rel": REL_TOL, "abs_ml": ABS_TOL}, "per_arm": by, "n_rows": len(rows)}, indent=1))
    L = ["# Rehearsal (i): identity of the A11 arms with the committed rows (development scans; kiwi and sweet potato; nothing is selected from it)", "",
         f"Tolerance 0.5 % or 0.2 mL (`tools.s3deasy_real_cells`); the largest difference of every arm is printed whatever it is.  **{'ALL ROWS WITHIN THE TOLERANCE' if ok else 'A ROW IS OUTSIDE THE TOLERANCE'}** ({len(rows)} comparisons).", "",
         "| arm of A11 | comparisons | within | largest absolute difference, mL |", "|---|---|---|---|"]
    L += [f"| {k} | {d['n']} | {d['n_within']} | {d['max_abs_diff_ml']:.3g} |" for k, d in by.items()]
    L += ["", "Rows with the cell, the A11 value and the committed value are in `identity.csv`."]
    (a.out / "IDENTITY.md").write_text("\n".join(L) + "\n")
    print(json.dumps({"ok": ok, "per_arm": by}))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mutants")
    m.add_argument("--out", type=Path, default=REPO / "results/realsession/a11_rehearsal")
    m.add_argument("--jobs", type=int, default=8)
    m.add_argument("--only", nargs="*")
    m.add_argument("--check-only", action="store_true")
    m.add_argument("--no-baseline", action="store_true", help="skip the two baseline runs (a re-run of a few mutants after a test was added; the baseline of the test file was run before)")
    m.add_argument("--shard", type=int, default=0)
    m.add_argument("--nshards", type=int, default=1)
    m.add_argument("--merge", nargs="*", type=Path, help="merge the mutation_check.csv of these folders (the shards of a cluster run) into --out instead of running anything")
    i = sub.add_parser("identity")
    i.add_argument("--cluster", type=Path, required=True)
    i.add_argument("--out", type=Path, default=REPO / "results/realsession/a11_rehearsal")
    a = ap.parse_args(argv)
    return cmd_mutants(a) if a.cmd == "mutants" else cmd_identity(a)


if __name__ == "__main__":
    sys.exit(main())
