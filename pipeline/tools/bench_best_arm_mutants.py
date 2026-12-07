"""bench_best_arm_mutants: deliberate defects (mutants) of pipeline/tools/bench_best_arm.py (the generator of docs/BENCH_BEST_ARM.md), each a one-line change that
pipeline/tests/test_bench_best_arm.py must catch, by a test or by an identity check of the declaration (the identity checks run as tests).

    PYTHONPATH=pipeline:. python3 -m tools.bench_best_arm_mutants [--out results/bench_best_arm/mutants.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` is made in a temporary directory ONCE; `results/` and `docs/` are real directories there whose entries are links to the working tree's, except the output folder
`results/bench_best_arm` and the document `docs/BENCH_BEST_ARM.md`, which are copied (so editing the document while the mutants run changes nothing).  For every mutant ONE exact source replacement is
applied to the copy of the generator (the old text must occur exactly once), the test file is run on the copy (`pytest -x`, no bytecode written) and the generator is restored.  A mutant is CAUGHT
when pytest ends with a failing test (exit code 1; an error in a fixture counts as caught and is labelled so) and names it; a mutant that makes the generator unimportable (exit code 2) is INVALID
and counts as not caught.  The unmutated copy must pass first.  The result file lists every mutant, whether it was caught, by what kind of test (an identity check or another test) and the first
failing test; a mutant that survives stays in the list.  Exit code 0 iff every mutant is caught.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.ptv_mutants import apply, fp
from tools.s3deasy_mutants import REPO, Mutant

SRC = "pipeline/tools/bench_best_arm.py"
TESTS = ["pipeline/tests/test_bench_best_arm.py"]


def M(mid: str, desc: str, old: str, new: str) -> Mutant:
    return Mutant(mid, desc, SRC, old, new, list(TESTS), 1)


MUTANTS = [
    # ---- the populations and the arms
    M("missed_items_counted_found", "the frame's found flags are all true: a missed item counts as found", '"found": f["found"].to_numpy(bool),', '"found": np.ones(len(f), bool),'),
    M("arm_class_S_not_S2", "T2(C1) is read from the arm of class S (T_C1) instead of class S2", 'arms = {a: np.asarray(cell.outs[a], float) for a in ("R0", "C2", "C1", "T2_C1")}',
      'arms = {a: np.asarray(cell.outs["T_C1" if a == "T2_C1" else a], float) for a in ("R0", "C2", "C1", "T2_C1")}'),
    M("cap_on_the_wrong_base", "T2(C1) is read from the cap on the base C2 (T2_C2) instead of C1", 'arms = {a: np.asarray(cell.outs[a], float) for a in ("R0", "C2", "C1", "T2_C1")}',
      'arms = {a: np.asarray(cell.outs["T2_C2" if a == "T2_C1" else a], float) for a in ("R0", "C2", "C1", "T2_C1")}'),
    M("carving_arm_is_plane_closing", "the context arm CV (carving) is read as C2", 'arms["CV"] = np.asarray(FC.item_arms(cell.src, arms=("CV",))["CV"], float)', 'arms["CV"] = np.asarray(cell.outs["C2"], float)'),
    M("cap_changes_every_item", "the flag 'the cap changes this item' is true for every item", '"affected": np.asarray(cell.aff["T2_C1"], bool),', '"affected": np.ones(len(f), bool),'),
    M("held_out_items_dropped", "population 1 'all' is the 695 items outside the held-out families", 'parts = {"all": chain.sealed_all, "fit": chain.fit, "hold": chain.hold}', 'parts = {"all": chain.fit, "fit": chain.fit, "hold": chain.hold}'),
    M("second_model_reads_the_first_root", "the second sensor model reads the rows of the first model's root", 'for sensor, root in (("ip", "main"), ("v3b", "v3b_nom")):', 'for sensor, root in (("ip", "main"), ("v3b", "main")):'),
    M("plate_extras_of_the_wrong_root", "the extra chain items of a plate are taken from the other root", 'non = chain.nonrow_sealed[chain.nonrow_sealed["root"] == root].reset_index(drop=True)',
      'non = chain.nonrow_sealed[chain.nonrow_sealed["root"] != root].reset_index(drop=True)'),
    # ---- the statistics
    M("clusters_are_items", "the bootstrap clusters are items instead of plates", "med, lo, hi = FS.boot1(ape, np.asarray(scene, object), np.median, B)", "med, lo, hi = FS.boot1(ape, np.arange(len(ape)).astype(object), np.median, B)"),
    M("share_within_10_exclusive", "an error of exactly 10 % is not within 10 %", '"le10": float((ape <= 10.0).mean()),', '"le10": float((ape < 10.0).mean()),'),
    M("strict_mean_capped_at_100", "the mean error is the first scorer's mean capped at 100", '"mean": float(ape.mean()),', '"mean": float(np.minimum(ape, 100.0).mean()),'),
    M("p90_is_p95", "the 90th percentile is the 95th", '"p90": float(np.percentile(ape, 90)),', '"p90": float(np.percentile(ape, 95)),'),
    M("interval_ends_swapped", "the interval's low and high ends are swapped", '"median": float(med), "lo": float(lo), "hi": float(hi),', '"median": float(med), "lo": float(hi), "hi": float(lo),'),
    M("plate_pooled_error_over_the_arm_total", "the pooled plate error is divided by the arm's total instead of the true total", '"pooled_abs_plate": float(100.0 * np.abs(v - vt).sum() / vt.sum())',
      '"pooled_abs_plate": float(100.0 * np.abs(v - vt).sum() / v.sum())'),
    M("paired_difference_sign", "the paired difference is the reference minus the arm", "d = FS.boot2(ea, eb, sc, np.median, B)", "d = FS.boot2(eb, ea, sc, np.median, B)"),
    # ---- the identity machinery and the document
    M("hash_check_vacuous", "the check of the module's registered hash is always true", 'mod == reg["module"], registered=reg["module"], found=mod)', 'True, registered=reg["module"], found=mod)'),
    M("close_is_always_true", "two numbers are always 'close'", "abs(float(a) - float(b)) <= tol)", "abs(float(a) - float(b)) <= tol or True)"),
    M("identity_check_dropped", "the check of the held-out items changed by the cap is not made", "    check_hold_affected(checks, pops)", "    pass"),
    M("identity_failure_ignored", "a failed identity check does not stop the generator", "    if failed:", "    if False:"),
    M("splice_accepts_a_missing_marker", "a block with a missing end marker is no longer refused", "if doc.count(start) != 1 or doc.count(end) != 1:", "if doc.count(start) > 1 or doc.count(end) > 1:"),
    # ---- the planner's expectations
    M("expectation_b_range_exclusive", "(b): the ends of the declared range are outside", '-6.0 <= d["diff"] <= -3.5', '-6.0 < d["diff"] < -3.5'),
    M("expectation_e_strict_mean_only", "(e): decided by the strict mean alone (the capped mean is ignored)", '"held": h_strict if h_strict == h_cap else None,', '"held": h_strict,'),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    for top, own in (("results", "bench_best_arm"), ("docs", "BENCH_BEST_ARM.md")):
        (dst / top).mkdir()
        for p in (REPO / top).iterdir():
            if p.name == own:
                (shutil.copytree if p.is_dir() else shutil.copy2)(p, dst / top / p.name)
            else:
                os.symlink(p, dst / top / p.name)


def run_pytest(root: Path, tests: list, timeout: int) -> tuple:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "-rfE", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    lines = (p.stdout + p.stderr).strip().splitlines()
    hit = [ln for ln in lines if ln.startswith(("FAILED ", "ERROR "))]
    return p.returncode, "\n".join(lines[-3:]), (hit[0].split(" - ")[0] if hit else None)


def kind_of(first: str | None) -> str | None:
    if first is None:
        return None
    if first.startswith("ERROR "):
        return "error at setup"
    return "identity check" if "test_identity_check" in first else "test"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/bench_best_arm/mutants.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs exactly once in the generator")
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
        if text.count(m.old) != 1:
            raise SystemExit(f"mutant {m.id}: the old text occurs {text.count(m.old)} times in {SRC}")
        if m.old.count("\n") != m.new.count("\n"):
            raise SystemExit(f"mutant {m.id} changes the number of lines")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs exactly once")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="bench_arm_mut_"))
    results = []
    try:
        copy_tree(tmp)
        target = tmp / SRC
        rc, tail, _ = run_pytest(tmp, TESTS, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        print("baseline: " + tail.splitlines()[-1], flush=True)
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(text)
            r = {"id": m.id, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2,
                 "caught_by": kind_of(first) if rc == 1 else None, "first_failure": first, "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id} ({r['caught_by']})" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    by = {k: sum(1 for r in results if r["caught_by"] == k) for k in ("identity check", "test", "error at setup")}
    out = {"module": SRC, "module_sha256": fp(src), "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "harness": "pipeline/tools/bench_best_arm_mutants.py", "baseline": base, "n_mutants": len(results),
           "n_caught": sum(1 for r in results if r["caught"] is True), "caught_by": by, "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None],
           "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught {by}; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
