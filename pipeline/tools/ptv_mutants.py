"""ptv_mutants: hand-made mutants of pipeline/eval/plates_threevol.py (full-plates stage 2, track MAIN/fullplates), each of which must be killed by the tests of pipeline/tests/test_plates_threevol.py.

    PYTHONPATH=pipeline:. python3 -m tools.ptv_mutants [--out results/fullplates/stage2/mutants_ptv.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` is made in a temporary directory ONCE (the working tree is never touched); for every mutant ONE exact source replacement is applied to the copy of the module (the old text must occur;
`nth` picks the occurrence), the test file is run on the copy (`pytest -x`, no bytecode written) and the module is restored.  A mutant is CAUGHT when pytest ends with test failures (exit code 1) and names a failing
test; a mutant that makes the module unimportable (a collection error) is INVALID and counts as not caught; the unmutated copy must pass first.  `--check` only verifies that every old text occurs.  The result
file lists every mutant, whether it was caught and the first failing test; exit code 0 iff every mutant is caught.  The counts are reported as they are.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.s3deasy_mutants import REPO, Mutant, copy_tree

SRC = "pipeline/eval/plates_threevol.py"
TESTS = ["pipeline/tests/test_plates_threevol.py"]


def M(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, SRC, old, new, list(TESTS), nth)


MUTANTS = [
    # ---- the guard of the second sealed set
    M("guard_range_starts_one_late", "s996000 itself is not refused", "FORBIDDEN_IDS = range(996000, 998000)", "FORBIDDEN_IDS = range(996001, 998000)"),
    M("guard_range_ends_one_early", "s997999 itself is not refused", "FORBIDDEN_IDS = range(996000, 998000)", "FORBIDDEN_IDS = range(996000, 997999)"),
    M("guard_off_in_the_chain_list", "a forbidden scene in the chain's own list is accepted", '        guard_scene(sd.name, f" (in {root}/lists/{cap}.txt)")\n', "        pass\n"),
    M("guard_off_in_the_scene_list", "a forbidden id in the scene list is accepted", '        guard_scene(name, f" (in {path})")\n', "        pass\n"),
    M("guard_off_in_the_cell", "the cell runner does not refuse a forbidden scene", '    guard_scene(sd.name, f" (cell {arm} {cap})")\n', "    pass\n"),
    M("guard_off_in_the_collector", "the collector does not refuse a forbidden scene", '    guard_scene(sd.name, " (collector)")\n', "    pass\n"),
    M("guard_forgets_one_root", "the roots named confirm2cap are not refused", 'FORBIDDEN_PARTS = ("seal2", "confirm2cap")', 'FORBIDDEN_PARTS = ("seal2",)'),
    M("forbidden_scene_becomes_an_error_cell", "a forbidden scene that reaches the loop is written as an error cell and the stage goes on", "        except ForbiddenScene:\n            raise\n", ""),
    # ---- cells and shards
    M("shard_stride_off_by_one", "the shards leave cells out", "    return cells[shard::nshards]", "    return cells[shard::nshards + 1]"),
    M("shard_index_not_validated", "a negative shard index is accepted", "    if nshards < 1 or not 0 <= shard < nshards:", "    if nshards < 1:"),
    M("scene_filter_inverted", "the cells of the scene list are left out and the others run", "    return [u for u in units if u[2].name in keep]", "    return [u for u in units if u[2].name not in keep]"),
    M("missing_scene_not_an_error", "a scene of the list that the chain does not hold is ignored", "    if missing:\n        raise ValueError", "    if False and missing:\n        raise ValueError"),
    M("capture_not_tied_to_the_arm", "FROZEN1 may run on the capture T0", "    if cap != want_cap:", "    if False:"),
    # ---- the identity of a cell and of an item
    M("audit_gate_choice_swapped", "the audit ties carving to the plane-closing volume and plane closing to the carve", '        target = ci.get("carve_ml") if used else ci.get("plane_ml")', '        target = ci.get("plane_ml") if used else ci.get("carve_ml")'),
    M("audit_tolerance_loose", "the audit's identity tolerance is one per cent", "REL_TOL, ABS_TOL = 1e-6, 1e-6", "REL_TOL, ABS_TOL = 1e-2, 1e-2"),
    M("audit_envelope_not_compared", "the audit does not compare the envelope volumes", '    if not _rel_close(c.get("volume_envelope_ml"), ci.get("envelope_ml")):', "    if False:"),
    M("audit_stock_not_compared_with_the_chain_now", "the audit does not compare the cell's stored chain volume with the chain's file now", '    if not _rel_close(stock, ci.get("stock_ml")):', "    if False:"),
    M("alignment_not_checked", "the order and ids of the cell's items are not compared with the chain's", '    align = _alignment_why(chain_items, tv_items) if state == "ok" and chain_items else None', "    align = None"),
    M("pass_without_the_cell_inputs", "identity_pass ignores the cell-level input check", ' and not row["identity_conflict"] and row["inputs_ok"])', ' and not row["identity_conflict"])'),
    M("input_counts_not_compared", "the A5 name counts are not compared with the chain's", '        if chain.get("name_counts") != counts:', "        if False:"),
    M("input_scan_dir_not_compared", "the chain's scan directory is not compared with the replay's", '("scene", sd.name), ("scene_dir", str(sd))):', '("scene", sd.name)):'),
    M("input_name_list_not_compared", "the A5 name list is not compared with the chain's", '        if chain.get("name_list") != names:', "        if False:"),
    M("input_p8_not_compared", "the P8 setting is not compared with the chain's", '        if chain.get("p8") != dict(C.P8_CFG):', "        if False:"),
    M("input_chain_kind_not_compared", "the chain's kind is not compared with the arm's", '    if chain.get("chain") != kind:', "    if False:"),
    M("input_chain_ids_not_checked", "repeated chain item ids pass the input check", "    elif len(set(ids)) != len(ids):", "    elif False:"),
    M("audit_unknown_gate_accepted", "a chain file without a gate decision is audited as plane closing", "    if used is None:\n        why.append(", "    if False:\n        why.append("),
    M("audit_id_not_compared", "the audit does not compare the item ids", "    if _int_id(c.get(\"id\")) is None or _int_id(ci.get(\"id\")) != _int_id(c.get(\"id\")):", "    if False:"),
    M("audit_geometry_or", "the geometry flag is true when either the footprint or the height agrees", '    geom = _rel_close(c.get("footprint_cm2"), ci.get("footprint_cm2")) and _rel_close(c.get("height_mm"), ci.get("height_mm"))', '    geom = _rel_close(c.get("footprint_cm2"), ci.get("footprint_cm2")) or _rel_close(c.get("height_mm"), ci.get("height_mm"))'),
    M("chain_stock_ignores_the_pipeline_key", "the chain's volume is read from volume_ml only", '    return _num(c.get("volume_pipeline_ml", c.get("volume_ml")))', '    return _num(c.get("volume_ml"))'),
    M("duplicate_rerun_ids_accepted", "two re-run items with one id are joined silently (the last wins)", "        if dup:\n            raise RuntimeError(", "        if False and dup:\n            raise RuntimeError("),
    # ---- the rows
    M("rows_dropped_for_failed_cells", "cells that failed or are missing have no rows", "    if chain_items:\n        pairs = [(c, by_id.get(", '    if chain_items and state == "ok":\n        pairs = [(c, by_id.get('),
    M("carve_and_plane_swapped", "the carve volume is written as the plane volume and vice versa", 'v_carve=_num(ci.get("carve_ml")), v_plane=_num(ci.get("plane_ml"))', 'v_carve=_num(ci.get("plane_ml")), v_plane=_num(ci.get("carve_ml"))'),
    M("gate_path_swapped", "a carving scan is labelled plane closing", 'return "carve" if used is True else "plane" if used is False else ""', 'return "plane" if used is True else "carve" if used is False else ""'),
    M("variant_column_wrong", "the variant column holds the root tag", '"capture": cap, "variant": variant,', '"capture": cap, "variant": tag,'),
    M("item_not_in_rerun_is_ok", "a chain item that the re-run did not have gets row_status ok", 'row_status="ok" if ci.get("found_in_rerun") else "item_not_in_rerun")', 'row_status="ok")'),
    M("unstamped_cell_is_a_cell_in_the_collector", "the collector accepts a cell file without the stamp", 'or not isinstance(stamp, dict) or stamp.get("version") != STAMP_VERSION:', "or not isinstance(stamp, dict):"),
    M("skip_reason_misclassified", "a chain cell without items is counted as another skip", '("the chain\'s cell kept no item", "skipped_no_items")', '("the chain\'s cell kept no item", "skipped_other")'),
    # ---- the stage's bookkeeping
    M("unstamped_cell_is_done", "an interrupted cell (no stamp) is skipped on resume", '    if not isinstance(old, dict) or (old.get("plates_tv") or {}).get("version") != STAMP_VERSION:\n        return False', "    if not isinstance(old, dict):\n        return False"),
    M("retry_errors_ignored", "an error cell is never redone, whatever the option", '    return not (retry_errors and old.get("status") == "error")', "    return True"),
    M("error_cell_scratch_kept", "the scratch folder of a failed re-run is left behind", '            shutil.rmtree(tv_root / "work" / ORDER / arm / sd.name, ignore_errors=True)\n', "            pass\n"),
    M("code_marker_not_compared", "a second code state in the same output root is accepted", "    old = f.read_text().strip()\n    if old != commit:", "    old = f.read_text().strip()\n    if False:"),
    M("output_inside_the_chain_root_allowed", "the output root may be the chain's root or inside it", "    if tv_root.resolve() == root.resolve() or root.resolve() in tv_root.resolve().parents:", "    if False:"),
    # ---- the manifest
    M("manifest_identity_fail_count_inverted", "the count of cells that fail the identity is the count that pass", '"cells_identity_fail": len(ok_cells) - len(passing)', '"cells_identity_fail": len(passing)'),
    M("seal_verification_not_recorded", "the manifest does not carry the seal verification line", '"job_ids": job_ids, "seal_verify": seal_verify,', '"job_ids": job_ids, "seal_verify": "",'),
    M("seal_verification_reads_the_first_line", "the verification line is the first line of the output (a mismatch list would hide the verdict)", "    return lines[-1] if lines else \"empty\"", "    return lines[0] if lines else \"empty\""),
    M("manifest_absent_chain_file_not_flagged", "a cell whose chain file is absent does not stop ok_all", ' and not states.get("skipped_chain_absent")', ""),
    M("forced_sigma_read_from_the_chains_gate", "the forced re-run's sigma column holds the chain's own gate sigma", '"gate_forced_sigma_mm": _num(forced.get("sigma_mm"))', '"gate_forced_sigma_mm": _num(ginfo.get("sigma_mm"))'),
    M("forced_margin_column_holds_the_sigma", "the forced re-run's margin column holds its sigma", '"gate_forced_margin_mm": _num(forced.get("margin_mm"))', '"gate_forced_margin_mm": _num(forced.get("sigma_mm"))'),
]


def fp(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply(text: str, m: Mutant) -> str:
    """The text with the NTH occurrence of m.old replaced by m.new (the old text must occur at least nth times)."""
    i = -1
    for _ in range(m.nth):
        i = text.find(m.old, i + 1)
        if i < 0:
            raise ValueError(f"mutant {m.id}: the old text does not occur {m.nth} time(s) in {m.file}")
    return text[:i] + m.new + text[i + len(m.old):]


def run_pytest(root: Path, tests: list[str], timeout: int) -> tuple[int, str, str | None]:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    lines = (p.stdout + p.stderr).strip().splitlines()
    failed = [ln for ln in lines if ln.startswith("FAILED ")]
    return p.returncode, "\n".join(lines[-4:]), (failed[0][7:].split(" - ")[0] if failed else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/stage2/mutants_ptv.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the module")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    ids = [m.id for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    src = REPO / SRC
    text = src.read_text()
    for m in MUTANTS:
        apply(text, m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="ptv_mut_"))
    results = []
    try:
        copy_tree(tmp)
        target = tmp / SRC
        rc, tail, _ = run_pytest(tmp, TESTS, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(text)
            r = {"id": m.id, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2, "first_failure": first,
                 "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id}" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"module": SRC, "module_sha256": fp(src), "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
