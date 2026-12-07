"""bench_best_arm_gs_mutants: deliberate defects (mutants) of pipeline/tools/bench_best_arm_s.py and pipeline/tools/bench_best_arm_g.py, each a one-line change that
pipeline/tests/test_bench_best_arm_gs.py must catch, by a test or by an identity check run as a test.  Same method and helpers as pipeline/tools/bench_best_arm_mutants.py (a copy of pipeline/ in a temporary
directory; one exact source replacement per mutant, applied to the copy and restored; the tests run with `pytest -x`; the unmutated copy must pass first); the result is written to results/bench_best_arm/mutants_gs.json.

    PYTHONPATH=pipeline:. python3 -m tools.bench_best_arm_gs_mutants [--out results/bench_best_arm/mutants_gs.json] [--only ID,ID] [--check] [--timeout S]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from tools.bench_best_arm_mutants import copy_tree, kind_of, run_pytest
from tools.ptv_mutants import apply, fp
from tools.s3deasy_mutants import REPO, Mutant

S, G = "pipeline/tools/bench_best_arm_s.py", "pipeline/tools/bench_best_arm_g.py"
TESTS = ["pipeline/tests/test_bench_best_arm_gs.py"]


def M(mid: str, desc: str, src: str, old: str, new: str) -> Mutant:
    return Mutant(mid, desc, src, old, new, list(TESTS), 1)


MUTANTS = [
    # ---- population 4 with the true masks and the expectations (s)
    M("true_carve_is_the_stock_volume", "the true-mask rows' carve volume is read as the stock volume (the blend then mixes plane closing with the stock volume)", S,
      '"dual_v_carve": VS.est_volume(g, "carve"), "dual_v_plane": VS.est_volume(g, "plane")})', '"dual_v_carve": VS.est_volume(g, "stock"), "dual_v_plane": VS.est_volume(g, "plane")})'),
    M("true_cell_reads_the_other_sensor", "each true-mask cell reads the rows of the other sensor model", S,
      '(d["knob"] == "stock") & (d["capture"] == cap) & (d["sensor"] == sensor)]', '(d["knob"] == "stock") & (d["capture"] == cap) & (d["sensor"] != sensor)]'),
    M("score_is_the_smaller_model", "expectation (g) takes the smaller of the two sensor models' medians instead of the larger", S,
      'mine = {a: max(tr[("T0", s)]["arms"]["scene"][a]["median"] for s in ("ip", "v3b")) for a in SCORE_ROWS}', 'mine = {a: min(tr[("T0", s)]["arms"]["scene"][a]["median"] for s in ("ip", "v3b")) for a in SCORE_ROWS}'),
    M("h_second_half_needs_only_one_condition", "the second half of (h) holds when the blend is inside the range OR below R0 (instead of both)", S,
      "half2 = bool(7.0 <= c1_low <= 10.0 and c1_low < r0_low)", "half2 = bool(7.0 <= c1_low <= 10.0 or c1_low < r0_low)"),
    M("fact_sentence_captures_swapped", "the sentence under the population-4 tables names the low-ring median at the standard capture and the reverse", S,
      "{fmt(b['all']['arms']['scene']['C1']['median'])} % and at the low-ring capture {fmt(lo['all']['arms']['scene']['C1']['median'])} %", "{fmt(lo['all']['arms']['scene']['C1']['median'])} % and at the low-ring capture {fmt(b['all']['arms']['scene']['C1']['median'])} %"),
    M("true_category_clusters_are_scenes", "the category-clustered intervals of the true-mask cells use the scenes as clusters", S,
      'for lab, labels in (("scene", scene), ("category", cat)):', 'for lab, labels in (("scene", scene), ("category", scene)):'),
    M("dial_part_is_the_complement", "the in-sample part (46 scenes) and the other part (5 scenes) are swapped", S,
      "    inn = np.isin(scene.astype(str), list(dial))", "    inn = ~np.isin(scene.astype(str), list(dial))"),
    M("prose_numbers_at_two_decimals", "the means written for the number check carry two decimals instead of the printed one", S, "{m:.1f},{md:.1f}", "{m:.2f},{md:.1f}"),
    # ---- the S18 calorie quote (section 7) and the verdict of (h)
    M("s18_row_d_priced_on_r0_volume", "row (d) of the S18 tables reads the line on R0's volume instead of T2(C1)'s", S,
      '("(d) `v2` line on T2(C1)\'s volume", "v2", "T2C1", "line")', '("(d) `v2` line on T2(C1)\'s volume", "v2", "R0", "line")'),
    M("s18_path_e_of_step_2_from_the_step_1_file", "row (f) of the step 2 tables reads path E from the step 1 read-out", S,
      '"all": "results/fullplates/kcal/readout5_all.json"}', '"all": "results/fullplates/kcal/readout5.json"}'),
    M("s18_extra_row_dropped", "the table of the quote leaves out the row '(extra) loo line on R0's volume'", S,
      '    rows.append((S18_ROW_X, cell(g("loo", "R0", "line")), int(g("loo", "R0", "line")["n_scenes"])))', '    None if True else rows.append((S18_ROW_X, cell(g("loo", "R0", "line")), int(g("loo", "R0", "line")["n_scenes"])))'),
    M("s18_excluding_zero_needs_both_ends", "an interval excludes 0 only when both of its ends lie on the same side (and instead of or)", S,
      'return bool(float(r["lo"]) > 0 or float(r["hi"]) < 0)', 'return bool(float(r["lo"]) > 0 and float(r["hi"]) < 0)'),
    M("s18_sentence_says_none_whatever_the_count", "the sentence under the S18 tables says 'none' even when an interval excludes 0", S,
      'lead = f"none of the {m} paired plate-level differences" if k == 0 else', 'lead = f"none of the {m} paired plate-level differences" if True else'),
    M("h_first_half_holds_if_any_reading_holds", "the first half of (h) is judged held when one reading holds (instead of all three)", S,
      "half1 = True if all(rd.values()) else (False if not any(rd.values()) else None)", "half1 = True if any(rd.values()) else (False if not any(rd.values()) else None)"),
    M("h_failures_counted_at_the_other_capture", "the readings that fail are counted at the standard capture where the low-ring capture is meant, and the reverse", S,
      'sum(not v["T2"] for v in rd_cap.values()), sum(not v["T0"] for v in rd_cap.values())', 'sum(not v["T0"] for v in rd_cap.values()), sum(not v["T2"] for v in rd_cap.values())'),
    # ---- sections 5 and 6 (g)
    M("hold_rows_dropped_from_the_first_set", "the first sealed set's true-mask populations leave out the held-out rows", G,
      'parts = [rows.df[rows.df["celltag"] == tag]] + ([rows.hold[rows.hold["celltag"] == tag]] if rows.hold is not None else [])', 'parts = [rows.df[rows.df["celltag"] == tag]] + ([rows.hold[rows.hold["celltag"] == tag]] if False else [])'),
    M("second_model_reads_the_first_models_tag", "the second sensor model's true-mask population reads the first model's cell tag", G,
      '("G_A_v3b", "first sealed set, second sensor model", "v3b", "all", "A_T2_v3b")', '("G_A_v3b", "first sealed set, second sensor model", "v3b", "all", "A_T2_ip")'),
    M("plate_error_and_signed_swapped", "the plate frame stores the signed total error where the absolute one belongs and the reverse", G,
      'pf[f"{a}_v"], pf[f"{a}_ape"], pf[f"{a}_signed"] = t["v_sum"], t["ape"], t["signed"]', 'pf[f"{a}_v"], pf[f"{a}_ape"], pf[f"{a}_signed"] = t["v_sum"], t["signed"], t["ape"]'),
    M("cap_flag_never_set", "the flag 'the cap changes this item' is false for every item of every population", G,
      '"affected": np.asarray(cell.aff["T2_C1"], bool), "pf": pf}', '"affected": np.zeros(len(f), bool), "pf": pf}'),
    M("item_clusters_instead_of_plates", "the bootstrap clusters of the item statistics are items instead of plates", G,
      '"arms": {a: BB.item_stats(p["arms"][a], p["vt"], p["found"], p["scene"], B) for a in ARMS}, "paired": {}', '"arms": {a: BB.item_stats(p["arms"][a], p["vt"], p["found"], np.arange(len(p["vt"])).astype(object), B) for a in ARMS}, "paired": {}'),
    M("block_inserted_far_from_its_heading", "a block is accepted even when the placeholder is not right after the heading", G, "if j - i > len(heading) + 6:", "if False:"),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/bench_best_arm/mutants_gs.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs exactly once in its source")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    ids = [m.id for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    texts = {s: (REPO / s).read_text() for s in (S, G)}
    for m in MUTANTS:
        apply(texts[m.file], m)
        if m.new == m.old or texts[m.file].count(m.old) != 1 or m.old.count("\n") != m.new.count("\n"):
            raise SystemExit(f"mutant {m.id}: the old text must occur exactly once in {m.file}, differ from the new one and keep the number of lines")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs exactly once")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="bench_gs_mut_"))
    results = []
    try:
        copy_tree(tmp)
        rc, tail, _ = run_pytest(tmp, TESTS, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        print("baseline: " + tail.splitlines()[-1], flush=True)
        n_tests = int(re.search(r"(\d+) passed", tail).group(1))
        for m in todo:
            t0, target = time.time(), tmp / m.file
            target.write_text(apply(texts[m.file], m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS, a.timeout)
            except Exception as e:                                     # a timeout is undecided, never caught
                rc, tail, first = None, f"{type(e).__name__}: {e}"[:200], None
            finally:
                target.write_text(texts[m.file])
            r = {"id": m.id, "desc": m.desc, "module": m.file, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2,
                 "caught_by": kind_of(first) if rc == 1 else None, "first_failure": first, "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id} ({r['caught_by']})" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    by = {k: sum(1 for r in results if r["caught_by"] == k) for k in ("identity check", "test", "error at setup")}
    out = {"modules": {s: fp(REPO / s) for s in (S, G)}, "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "harness": "pipeline/tools/bench_best_arm_gs_mutants.py", "baseline": base, "n_tests": n_tests,
           "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True), "caught_by": by, "missed": [r["id"] for r in results if r["caught"] is False],
           "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught {by}; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
