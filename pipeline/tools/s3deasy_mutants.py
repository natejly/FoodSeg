"""s3deasy_mutants: light mutation testing of the S3D_EASY code (docs/S3D_EASY.md 0.10.5).

    PYTHONPATH=pipeline:. python3 -m tools.s3deasy_mutants [--out results/s3deasy/checks/mutants.json] [--only ID,ID]

For every mutant a copy of `pipeline/` is made in a temporary directory (the working tree is never touched), ONE exact source replacement is applied to the copy (the old text must occur; `nth` picks the occurrence),
and the tests that guard that code are run on the copy (`pytest -x`).  A mutant is CAUGHT when its test selection fails; a selection that already fails unmutated stops the run (a failure would prove nothing).  The mutants
cover what the planner named (two arms swapped, the blend floor dropped, a sign flipped, the better instead of the worse sensor) and the boundaries and constants of the arms, the rule, the rows and the leak guard.
Exit code 0 iff every mutant is caught.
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
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCORE = ["pipeline/tests/test_s3deasy_score.py"]
ROWS = ["pipeline/tests/test_s3deasy_rows.py"]
FUSION = ["pipeline/tests/test_s3deasy_fusion.py"]
LEAK = ["pipeline/tests/test_s3deasy_leak.py", "pipeline/tests/test_s3deasy_fit_run.py"]
HID = ["pipeline/tests/test_s3deasy_fit2.py", "-k", "hid_aggregate"]
EXT = ["pipeline/tests/test_s3deasy_fit2.py", "-k", "extent_step"]
ARMS = ["pipeline/tests/test_s3deasy_fit2.py", "-k", "every_arm"]
OEXT = ["pipeline/tests/test_s3deasy_oext.py"]


@dataclass
class Mutant:
    id: str
    desc: str
    file: str
    old: str
    new: str
    tests: list[str] = field(default_factory=list)
    nth: int = 1


MUTANTS = [
    Mutant("swap_two_arms_plan_order", "S_ext and S_fuse swapped in the candidate list", "pipeline/eval/s3deasy_score.py", 'CAND_PURE = ("S_ext", "S_fuse", "S_mid", "S_hid")', 'CAND_PURE = ("S_fuse", "S_ext", "S_mid", "S_hid")', SCORE),
    Mutant("swap_two_arms_in_rows", "the volume of S_ext is written under S_fuse and vice versa", "pipeline/eval/s3deasy_rows.py", '            vol = a.get("volume_ml")',
           '            vol = ((j["arms"].get("S_fuse") if arm == "S_ext" else j["arms"].get("S_ext") if arm == "S_fuse" else a) or {}).get("volume_ml")', ROWS),
    Mutant("drop_the_blend_floor", "log_blend without the 1 mL floor", "pipeline/eval/voldial_r2a.py", "np.exp(w * np.log(np.maximum(np.asarray(va, float), SP.FLOOR_ML)) + (1.0 - w) * np.log(np.maximum(np.asarray(vb, float), SP.FLOOR_ML)))",
           "np.exp(w * np.log(np.asarray(va, float)) + (1.0 - w) * np.log(np.asarray(vb, float)))", SCORE),
    Mutant("blend_weight_on_the_arm", "the blend weight sits on the S arm instead of on plane closing", "pipeline/eval/s3deasy_score.py", "R.log_blend(vp, piv[a], w)", "R.log_blend(piv[a], vp, w)", SCORE),
    Mutant("flip_sign_of_the_paired_difference", "the paired difference is plane minus procedure", "pipeline/eval/s3deasy_score.py", '"diff": score - ref_score', '"diff": ref_score - score', SCORE),
    Mutant("flip_sign_of_the_verdict_sides", "improving and wrong side exchanged", "pipeline/eval/s3deasy_score.py", "improves, wrong = hi < 0.0, lo > 0.0", "improves, wrong = lo > 0.0, hi < 0.0", SCORE),
    Mutant("better_instead_of_worse_sensor", "the score is the better sensor's median", "pipeline/eval/voldial_r2a.py", 'r["score"] = max(r[f"median_{s}"] for s in M.sensors())', 'r["score"] = min(r[f"median_{s}"] for s in M.sensors())', SCORE),
    Mutant("verdict_upper_end_inclusive", "an interval ending at 0 counts as excluding 0", "pipeline/eval/s3deasy_score.py", "improves, wrong = hi < 0.0, lo > 0.0", "improves, wrong = hi <= 0.0, lo > 0.0", SCORE),
    Mutant("verdict_lower_end_inclusive", "an interval starting at 0 counts as excluding 0", "pipeline/eval/s3deasy_score.py", "improves, wrong = hi < 0.0, lo > 0.0", "improves, wrong = hi < 0.0, lo >= 0.0", SCORE),
    Mutant("signed_median_bound_exclusive", "a signed median of exactly 2 % fails", "pipeline/eval/s3deasy_score.py", "abs(v) <= g1_abs", "abs(v) < g1_abs", SCORE),
    Mutant("chain_bound_exclusive", "a chain-mask difference of exactly 1.0 point fails", "pipeline/eval/s3deasy_score.py", "chain_diff <= chain_limit", "chain_diff < chain_limit", SCORE),
    Mutant("guards_off_in_the_rule", "the rule's leave-one-category-out runs without the guards", "pipeline/eval/s3deasy_score.py", "R.loco(M, cand, use_guards=True)", "R.loco(M, cand, use_guards=False)", SCORE),
    Mutant("pairing_per_row", "an item missing under one sensor stays in under the other", "pipeline/eval/s3deasy_score.py", 'item_ok = pd.Series(ok).groupby(key.to_numpy()).transform("all").to_numpy()', "item_ok = ok", SCORE),
    Mutant("category_from_the_row", "the category is the row's, not the scene's", "pipeline/eval/s3deasy_rows.py", '"category": sc["category"],', '"category": str(r.category),', ROWS),
    Mutant("no_carve_or_plane_fallback", "a missing carve / plane volume is not replaced by the stock volume", "pipeline/eval/s3deasy_rows.py", "vc, vp = (vc if np.isfinite(vc) else vs), (vp if np.isfinite(vp) else vs)", "vc, vp = vc, vp", ROWS),
    Mutant("identity_tolerance_loose", "the 1e-6 mL identity check of the fits against round 1 becomes 1e-3", "pipeline/eval/s3deasy_rows.py", "TOL_MATCH = 1e-6", "TOL_MATCH = 1e-3", ROWS),
    Mutant("leak_audit_always_ok", "every receipt of an S-arm fit counts as clean", "pipeline/eval/s3deasy_rows.py", 'checks["leak_receipts"]["ok"] += int(aud["ok"])', 'checks["leak_receipts"]["ok"] += 1', ROWS),
    Mutant("runner_ignores_the_forced_carve_run", "S_hid is always computed from run 1, even when the cell has a forced carve run 2", "pipeline/eval/s3deasy_fit_run.py", 'carve_dir = cap / "run2" if (cap / "run2" / "run.json").exists() else run_dir', "carve_dir = run_dir",
           ["pipeline/tests/test_s3deasy_fit_run.py", "-k", "forced_carve_run"]),
    Mutant("s_raw_gets_blends", "blends of S_raw with plane closing are formed (0.9.5 says none)", "pipeline/eval/s3deasy_score.py", 'for w in (WEIGHTS if a != "S_raw" else ()):', "for w in WEIGHTS:", SCORE),
    Mutant("real_cells_floor_dropped", "the 1500 px floor of the valid hull frames of the real cells is dropped", "pipeline/tools/s3deasy_real_cells.py", "a >= max(min_abs, min_rel * med)", "a >= min_rel * med",
           ["pipeline/tests/test_s3deasy_real_cells.py", "-k", "valid_frame_rule"]),
    Mutant("real_cells_other_item_rule_off", "the other item's pixels count as background in the two-item hull", "pipeline/eval/s3deasy_fusion.py", "oth = ok & np.asarray(other, bool)[vi, ui]", "oth = ok & np.zeros_like(ok)",
           ["pipeline/tests/test_s3deasy_real_cells.py", "-k", "two_item_hull"]),
    Mutant("fit_summary_ignores_hid_errors", "S_hid errors do not fail the gate before scoring", "pipeline/tools/s3deasy_fit_summary.py", 'and c["hid_errors"] == 0)', "and True)", ["pipeline/tests/test_s3deasy_fit_summary.py"]),
    Mutant("s_hid_kept_without_r1_carve", "an S_hid value stays where round 1 has no forced-carve volume", "pipeline/eval/s3deasy_rows.py", 'if arm == "S_hid" and vol is not None and not np.isfinite(c["v_carve"]):', "if False:", ROWS),
    Mutant("guard_allows_gt_on_chain_masks", "the leak guard no longer forbids ground-truth files on a chain-mask cell", "pipeline/eval/s3deasy_leak.py", 'if masks == "sam" and (GT_DIR.search(p) or GT_VIEWS.search(p)):', "if False:", LEAK),
    Mutant("s_hid_sign_of_the_model", "V_hid = v_carve - hidden_ml - X", "pipeline/eval/s3deasy_fit.py", 'float(v_carve + hid - xc)', 'float(v_carve - hid - xc)', HID),
    Mutant("s_hid_clip", "X clipped to the whole survivors instead of half", "pipeline/eval/s3deasy_fit.py", "HID_CLIP = 0.5", "HID_CLIP = 1.0", HID),
    Mutant("s_hid_fallback_threshold", "the 4 mm residual threshold becomes 40 mm", "pipeline/eval/s3deasy_fit.py", "HID_R_MAX_MM = 4.0", "HID_R_MAX_MM = 40.0", HID),
    Mutant("s_hid_fallback_boundary", "a residual of exactly 4 mm falls back", "pipeline/eval/s3deasy_fit.py", "resid > r_max", "resid >= r_max", HID),
    Mutant("extent_scale_without_sqrt", "the extent scale is the product, not its square root", "pipeline/eval/s3deasy_fit.py", "np.sqrt((hP / hM) * (LP / LM))", "((hP / hM) * (LP / LM))", EXT),
    Mutant("s_mid_is_s_fuse", "S_mid is S_fuse instead of the mean of S_fuse and f", "pipeline/eval/s3deasy_fit.py", "float((sv + f_volume) / 2.0)", "float(sv)", ARMS),
    Mutant("hull_area_rule_dropped", "frames with a tiny item mask enter the hull", "pipeline/eval/s3deasy_fit.py", "area[i] >= thr", "area[i] >= 0", FUSION),
    Mutant("hull_votes_or", "a voxel is carved when EITHER rule holds", "pipeline/eval/s3deasy_fusion.py", "bad = (viol >= MIN_VIOL) & (viol > frac * np.maximum(seen, 1))", "bad = (viol >= MIN_VIOL) | (viol > frac * np.maximum(seen, 1))", FUSION),
    Mutant("hull_dilation_constant", "the silhouette tolerance of 2 px becomes 5 px", "pipeline/eval/s3deasy_fusion.py", "DEF_D = 2 ", "DEF_D = 5 ", FUSION),
    Mutant("sdf_fusion_sign", "the fused shape is where the mean SDF is negative", "pipeline/eval/s3deasy_fusion.py", "return acc / len(occs) > 0", "return acc / len(occs) < 0", FUSION),
    Mutant("oext_cube_to_square", "the oracle scales the volume with the square of the extent scale", "pipeline/eval/s3deasy_oext.py", 'e["s_ext"] ** 3', 'e["s_ext"] ** 2', OEXT),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    if (REPO / ".git").exists():
        os.symlink(REPO / ".git", dst / ".git")


def run_tests(root: Path, tests: list[str], timeout: int = 1200) -> tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}"}
    p = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    tail = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode, "\n".join(tail[-6:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/s3deasy/checks/mutants.json")
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    results, base_ok = [], {}
    for m in todo:
        key = " ".join(m.tests)
        if key not in base_ok:                                                                  # the unmutated selection must pass
            tmp = Path(tempfile.mkdtemp(prefix="s3e_mut_"))
            try:
                copy_tree(tmp)
                rc, tail = run_tests(tmp, m.tests)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            base_ok[key] = rc == 0
            print(f"baseline [{key}]: {'pass' if rc == 0 else 'FAIL'}", flush=True)
            if rc != 0:
                print(tail)
                return 2
        tmp = Path(tempfile.mkdtemp(prefix="s3e_mut_"))
        t0 = time.time()
        try:
            copy_tree(tmp)
            f = tmp / m.file
            src = f.read_text()
            if src.count(m.old) < m.nth:
                raise RuntimeError(f"mutant {m.id}: the old text occurs {src.count(m.old)} times in {m.file}, nth = {m.nth}")
            parts = src.split(m.old)
            f.write_text(m.old.join(parts[:m.nth]) + m.new + m.old.join(parts[m.nth:]))
            rc, tail = run_tests(tmp, m.tests)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        caught = rc != 0 and rc != 5
        failed = next((ln for ln in tail.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")), tail.splitlines()[-1] if tail else "")
        results.append({"id": m.id, "desc": m.desc, "file": m.file, "tests": key, "caught": bool(caught), "returncode": rc, "first_failure": failed[:200], "seconds": round(time.time() - t0, 1)})
        print(f"{'CAUGHT ' if caught else 'MISSED '} {m.id}: {failed[:140]}", flush=True)
    n_caught = sum(r["caught"] for r in results)
    out = {"n_mutants": len(results), "n_caught": n_caught, "missed": [r["id"] for r in results if not r["caught"]], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"{n_caught} of {len(results)} mutants caught -> {a.out}")
    return 0 if n_caught == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
