"""s3dfit_mutants_ceil: light mutation testing of the stage-1a code of track MAIN/s3dfit (docs/S3D_FIT.md 0.9 (4), 0.12), the way `tools.s3deasy_mutants` does it for the earlier track (and with its machinery).

    PYTHONPATH=pipeline:. python3 -m tools.s3dfit_mutants_ceil [--out results/s3dfit/checks/mutants_ceil.json] [--only ID,ID]

For every mutant a copy of `pipeline/` is made in a temporary directory (the working tree is never touched), ONE exact source replacement is applied to the copy (the old text must occur; `nth` picks the occurrence)
and the tests that guard that code are run on the copy (`pytest -x`).  A mutant is CAUGHT when its test selection fails; a selection that already fails unmutated stops the run.  Exit code 0 iff every mutant is caught.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
from pathlib import Path

from tools.s3deasy_mutants import REPO, Mutant, copy_tree, run_tests

CEIL = ["pipeline/tests/test_s3dfit_ceil.py"]
DATA = ["pipeline/tests/test_s3dfit_data.py"]
LEAK = ["pipeline/tests/test_s3dfit_leak.py"]
PLACE = ["pipeline/tests/test_s3dfit_ceil_place.py", "-k", "decompose or up_axis or skip"]
RUN = ["pipeline/tests/test_s3dfit_ceil_run.py"]
ROWS = ["pipeline/tests/test_s3dfit_ceil_rows.py"]
SCORE = ["pipeline/tests/test_s3dfit_ceil_score.py"]
PLACE_ALL = ["pipeline/tests/test_s3dfit_ceil_place.py"]
IDENT = ["pipeline/tests/test_s3dfit_ceil_identities.py"]
DOCT = ["pipeline/tests/test_s3dfit_doc_tables.py"]
ID_ = "pipeline/tools/s3dfit_ceil_identities.py"
DT_ = "pipeline/tools/s3dfit_doc_tables.py"
E = "pipeline/eval/s3dfit_ceil.py"
D = "pipeline/eval/s3dfit_data.py"
LK = "pipeline/eval/s3dfit_leak.py"
RN = "pipeline/eval/s3dfit_ceil_run.py"
RW = "pipeline/eval/s3dfit_ceil_rows.py"
PM = "pipeline/eval/s3dfit_ceil_place.py"
SM = "pipeline/eval/s3dfit_ceil_score.py"

MUTANTS = [
    Mutant("clip_dropped", "X_M is not clipped to [0, 0.5 x survivors]", E, "x = float(np.clip(x_raw, 0.0, CLIP * surv.surv_ml))", "x = float(x_raw)", CEIL),
    Mutant("clip_full", "the clip is 1.0 x survivors instead of 0.5", E, "CLIP = 0.5 ", "CLIP = 1.0 ", CEIL),
    Mutant("reach_5mm", "the reach of the observed points is 5 mm instead of 4", E, "REACH_M = 0.004 ", "REACH_M = 0.005 ", CEIL),
    Mutant("far_inverted", "the survivors NEAR the observed points are the ones removed", E, "self.far = self.d > REACH_M", "self.far = self.d < REACH_M", CEIL),
    Mutant("outside_is_inside", "X_M sums the fraction inside M instead of outside", E, "(1.0 - m)[surv.far].sum()", "(m)[surv.far].sum()", CEIL),
    Mutant("tight_is_complement", "V_tight is the volume of the survivors OUTSIDE M", E, "tight = float(surv.cell_ml * m.sum())", "tight = float(surv.cell_ml * (1.0 - m).sum())", CEIL),
    Mutant("close_sign_flipped", "V_close adds X_M instead of subtracting it", E, '"V_close": base - x,', '"V_close": base + x,', CEIL),
    Mutant("shell_term_dropped", "V_tight+shell is V_tight", E, '"V_tight_shell": tight + (base - surv.surv_ml)', '"V_tight_shell": tight', CEIL),
    Mutant("one_subpoint", "one sub-point per voxel instead of 27", E, "SUB = 3 ", "SUB = 1 ", CEIL),
    Mutant("lookup_half_voxel_off", "the nearest-voxel lookup is shifted by half a voxel", E, "idx = np.floor(g + 0.5).astype(np.int64)", "idx = np.floor(g).astype(np.int64)", CEIL),
    Mutant("plane_sign_flipped", "V_mesh clips below the plane instead of above (sign of d)", E, "h = x @ np.asarray(n, float) + float(d)", "h = x @ np.asarray(n, float) - float(d)", CEIL),
    Mutant("volume_ignores_scale", "the volume of a placed solid ignores its scale", E, "return float(self.F.sum(dtype=np.float64)) * self.pitch ** 3 * self.det * 1e6", "return float(self.F.sum(dtype=np.float64)) * self.pitch ** 3 * 1e6", CEIL),
    Mutant("iou_union_wrong", "IoU = intersection / (V_true + V_mesh)", E, "inter / (self.va + vb - inter)", "inter / (self.va + vb)", CEIL),
    Mutant("iou_mesh_volume_unscaled", "the mesh volume in the IoU ignores the placement's scale", E, "vb = abs(float(np.linalg.det(A))) * self.vl", "vb = self.vl", CEIL),
    Mutant("icp_trim_zero", "the ICP keeps only the single best pair (trim 0 instead of 0.85)", E, "trim: float = 0.85,", "trim: float = 0.0,", CEIL),
    Mutant("icp_scale_fixed", "the ICP between the full surfaces does not fit a scale", E, "umeyama(src, dst, with_scale=True)", "umeyama(src, dst, with_scale=False)", CEIL),
    Mutant("polish_the_worst_start", "the start with the lowest IoU after the ICP is polished", E, "key=lambda i: -icp_res[i][0])[:n_top]", "key=lambda i: icp_res[i][0])[:n_top]", CEIL),
    Mutant("worst_polished_wins", "the polished start with the lowest IoU wins", E, "if best is None or ip > best[0]:", "if best is None or ip < best[0]:", CEIL),
    Mutant("chamfer_one_sided", "the Chamfer distance is one-sided", E, "return float(0.5 * (d1.mean() + d2.mean()) * 1e3)", "return float(d1.mean() * 1e3)", CEIL),
    Mutant("no_vertical_stretch", "the 8-parameter read-out has no vertical stretch", E, "k = float(np.exp(z[7] * sig[3]))", "k = 1.0", CEIL),
    Mutant("short_axis_is_long_axis", "the short extent is measured along the long axis", E, "wp = float(np.ptp(np.percentile(xy @ ay, [2, 98])) / 0.96)", "wp = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)", CEIL),
    Mutant("smallest_azimuth_gap", "the azimuth gap is the smallest instead of the largest", E, "return float(np.max(np.diff(np.concatenate([az, [az[0] + 360.0]]))))", "return float(np.min(np.diff(np.concatenate([az, [az[0] + 360.0]]))))", CEIL),
    Mutant("coverage_20mm", "the coverage tolerance is 20 mm instead of 2", E, "CELL_TOL_M = 0.002 ", "CELL_TOL_M = 0.02 ", CEIL),
    Mutant("solid_dilated_not_unbiased", "the soft occupancy of a mesh is the dilated fill, not the mean of fill and erosion", D, "Fm = (0.5 * (mat.astype(np.float32) + er.astype(np.float32))).astype(np.float32)", "Fm = mat.astype(np.float32)", DATA),
    Mutant("true_in_run_not_inverted", "the true solid is carried into the run's frame with R instead of R^T", D, "return self.solid().placed(np.asarray(R, float).T, -np.asarray(R, float).T @ np.asarray(t, float))", "return self.solid().placed(np.asarray(R, float), np.asarray(t, float))", DATA),
    Mutant("carve_run_always_run1", "the carve run is always run1", D, 'carve_dir = cap / "run2" if (cap / "run2" / "run.json").exists() else run_dir', "carve_dir = run_dir", DATA),
    Mutant("e0_scaled_about_origin", "the extent scale of E0 is about the origin, not the sample mean", D, "A0, b0 = ext * A, ext * (o - c) + c", "A0, b0 = ext * A, ext * o", DATA),
    Mutant("icp_failure_fatal", "a failure of the ICP onto P (thin items) is not caught", D, "            ok = False\n    return Placed(f.id", "            raise\n    return Placed(f.id", DATA),
    Mutant("e0i_start_without_icp", "the E0i start is offered even when the ICP failed", RN, "    if pl.icp_ok:                                                                                 # E0i exists only", "    if True:                                                                                 # E0i exists only", RUN),
    Mutant("cell_module_reads_underside", "the loaders name the hidden-underside file of the truth set", D, '"""ORACLE: the true solid of a scene', '"""ORACLE: the true solid of a scene (gt/underside.npz)', RUN),
    Mutant("gt_dir_open", "the guard lets the oracle open anything under gt/", LK, "if GT_DIR.search(p) and not ORACLE_GT_OK.search(p):", "if False and not ORACLE_GT_OK.search(p):", LEAK),
    Mutant("npz_of_gt_open", "the guard lets the oracle open any npz under gt/", LK, 'ORACLE_GT_OK = re.compile(r"/gt/points\\.npz$|/gt\\.json$")', 'ORACLE_GT_OK = re.compile(r"/gt/[^/]+\\.npz$|/gt\\.json$")', LEAK),
    Mutant("audit_ignores_listed_files", "the offline audit ignores the files a receipt lists", LK, "    if bad:\n        return {\"ok\": False, \"why\": \"listed file is forbidden\"", "    if False:\n        return {\"ok\": False, \"why\": \"listed file is forbidden\"", LEAK),
    Mutant("sealed_block_narrowed", "the sealed block of scenes is s996000-s996999 only", RN, "FORBIDDEN = range(996000, 998000)", "FORBIDDEN = range(996000, 997000)", RUN),
    Mutant("split_gate_dropped", "a non-DEV cell is accepted", RN, 'if c["split"] != "DEV":', 'if False:', RUN),
    Mutant("yaws_collapsed", "the four yaw starts are the same", RN, "YAWS = (0, 90, 180, 270)", "YAWS = (0, 0, 0, 0)", RUN),
    Mutant("flip_dropped", "no upside-down starts", RN, "for flip in (False, True):", "for flip in (False, False):", RUN),
    Mutant("identity_two_wrong", "the empty-shape identity is checked against the survivors, not the far survivors", RN, '"I2_empty_diff": c_empty["V_close_unclipped"] - (base - surv.far_ml)', '"I2_empty_diff": c_empty["V_close_unclipped"] - (base - surv.surv_ml)', RUN),
    Mutant("rows_mean_not_median", "the item value over the views is the mean, not the median", RW, "    return float(np.median(np.asarray(x, float)))", "    return float(np.mean(np.asarray(x, float)))", ROWS),
    Mutant("rows_two_views_suffice", "an item needs 2 aligned meshes, not 3", RW, "MIN_VIEWS = 3", "MIN_VIEWS = 2", ROWS),
    Mutant("rows_best_view_is_worst", "the best view is the one with the lowest IoU", RW, 'best = max(av, key=lambda fid: (av[fid]["iou"], fid))', 'best = min(av, key=lambda fid: (av[fid]["iou"], fid))', ROWS),
    Mutant("rows_spread_unscaled", "the spread over views is not divided by the median", RW, '100.0 * (max(vals) - min(vals)) / _median(vals) if _median(vals) else np.nan', '100.0 * (max(vals) - min(vals))', ROWS),
    Mutant("gates_ignore_cell_receipts", "the gates do not re-audit the receipt of a cell", RW, '            r = L.audit_receipt(rec.get("leak"))\n            if not r["ok"]:', '            r = L.audit_receipt(rec.get("leak"))\n            if False:', ROWS),
    Mutant("gates_loose_identity", "the identity tolerance is 1e-3 mL instead of 1e-9", RW, "TOL_IDENT = 1e-9", "TOL_IDENT = 1e-3", ROWS),
    Mutant("rows_o_ext_check_dropped", "the O_ext identity is not compared", RW, 'chk["max_o_ext_rel_diff"] = max(chk["max_o_ext_rel_diff"], abs(float(oe.iloc[0]["volume_ml"]) / float(meta["true_vol_ml"]) - ex["s_ext_cubed"]) / ex["s_ext_cubed"])', 'chk["max_o_ext_rel_diff"] = 0.0', ROWS),
    Mutant("rows_references_not_copied", "plane closing and the blend are not copied from the earlier track's rows", RW, 'REFS = ("plane|stock", "blend|w0.75", "stock|stock"', 'REFS = ("stock|stock"', ROWS),
    Mutant("place_up_is_frame_y", "the up axis of the placements is +y of the frame, not the plane normal", PM, "n = np.asarray(up, float) / np.linalg.norm(up)", "n = np.array([0.0, 1.0, 0.0])", PLACE),
    Mutant("place_yaw_signed_reported", "the yaw is reported signed", PM, '"yaw_deg": abs(yaw)', '"yaw_deg": yaw', PLACE),
    Mutant("place_vertical_sign", "the vertical shift is positive when the oracle is lower", PM, "vert = float(d @ n)", "vert = -float(d @ n)", PLACE),
    Mutant("place_scale_inverted", "the scale ratio is midterm / oracle", PM, '"scale_ratio": s_o / s_m', '"scale_ratio": s_m / s_o', PLACE),
    Mutant("place_p90_is_median", "the 90th percentile is the median", PM, "return float(np.percentile(np.asarray(x, float), 90))", "return float(np.percentile(np.asarray(x, float), 50))", PLACE_ALL),
    Mutant("place_failed_icp_not_skipped", "the E0i row is written although its ICP failed", PM, 'if name == "e0i" and not pls.get("icp_ok", True):', "if False:", PLACE),
    Mutant("score_kind_of_s_arm", "the S arms are labelled baselines", SM, 'return "S" if arm in ("S_hid", "S_ext") else "baseline"', 'return "baseline"', SCORE),
    Mutant("score_convex_flipped", "convex and concave are swapped", SM, '>= CONVEX_CUT, "convex", "concave"', '>= CONVEX_CUT, "concave", "convex"', SCORE),
    Mutant("score_cube_from_s_ext", "the implied volume bias is s_ext - 1 instead of s_ext^3 - 1", SM, 'd["signed_cube_pct"] = (d["s_ext_cubed"] - 1.0) * 100.0', 'd["signed_cube_pct"] = (d["s_ext"] - 1.0) * 100.0', SCORE),
    Mutant("score_long_uses_height", "the long-axis share uses the height ratio", SM, 'd["long_cube_pct"] = (d["r_L"] ** 1.5 - 1.0) * 100.0', 'd["long_cube_pct"] = (d["r_h"] ** 1.5 - 1.0) * 100.0', SCORE),
    Mutant("score_t6_minus_t0_reversed", "the paired difference is T0 minus T6", SM, 'x = (b.loc[both, q].astype(float) - a.loc[both, q].astype(float)).to_numpy()', 'x = (a.loc[both, q].astype(float) - b.loc[both, q].astype(float)).to_numpy()', SCORE),
    Mutant("score_best_view_is_worst", "the best view of an item is the one with the lowest IoU", SM, 'best = g.loc[g.groupby("scene")["iou"].idxmax()].set_index("scene")', 'best = g.loc[g.groupby("scene")["iou"].idxmin()].set_index("scene")', SCORE),
    Mutant("ident_survivors_sign", "the survivor identity adds instead of subtracting", ID_, '"surv_diff": comps["surv_ml"] - float(b["b2_survivors_ml"])', '"surv_diff": comps["surv_ml"] + float(b["b2_survivors_ml"])', IDENT),
    Mutant("ident_budget_tight_plus", "the budget's tight volume adds the fp components instead of subtracting them", ID_, 'float(b["b2_survivors_ml"]) - sum(fp.values())', 'float(b["b2_survivors_ml"]) + sum(fp.values())', IDENT),
    Mutant("ident_unseen_difference", "the signed unseen volume is hidden minus far", ID_, 'u = float(b["b2_hidden"]) + float(b["b2_far"])', 'u = float(b["b2_hidden"]) - float(b["b2_far"])', IDENT),
    Mutant("doc_tables_wrong_order", "the table rows come in the order of the file, not the requested one", DT_, 'd["_o"] = d["config"].map({c: i for i, c in enumerate(want)})', 'd["_o"] = 0', DOCT),
    Mutant("score_pairing_dropped", "the tables are not paired on the items every arm has", SM, "keep, info = SC.paired_rows(meta, piv, arms)", 'keep, info = np.ones(len(meta), bool), {"items": int(len(meta)), "items_kept": int(len(meta)), "rows_dropped": 0}', SCORE),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/s3dfit/checks/mutants_ceil.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-missing-tests", action="store_true", help="skip mutants whose test file does not exist yet")
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    if a.skip_missing_tests:
        todo = [m for m in todo if all((REPO / t).exists() for t in m.tests if t.endswith(".py"))]
    results, base_ok = [], {}
    for m in todo:
        key = " ".join(m.tests)
        if key not in base_ok:                                                                  # the unmutated selection must pass
            tmp = Path(tempfile.mkdtemp(prefix="s3f_mut_"))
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
        tmp = Path(tempfile.mkdtemp(prefix="s3f_mut_"))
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
