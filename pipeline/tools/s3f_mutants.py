"""s3f_mutants: light mutation testing of the stage-2a code of track MAIN/s3dfit (docs/S3D_FIT.md 0.9 (4), 0.13), the way `tools.s3dfit_mutants_ceil` does it for stage 1a (and with its machinery).

    PYTHONPATH=pipeline:. python3 -m tools.s3f_mutants [--out results/s3dfit/checks/mutants_s3f.json] [--only ID,ID] [--timeout S] [--check]
    PYTHONPATH=pipeline:. python3 -m tools.s3f_mutants --merge PART.json [PART.json ...] --out results/s3dfit/checks/mutants_s3f.json

For every mutant a copy of `pipeline/` is made in a temporary directory (the working tree is never touched), ONE exact source replacement is applied to the copy (the old text must occur; `nth` picks the occurrence) and the
tests that guard that code are run on the copy (`pytest -x`, a `-k` selection where the whole file is slow).  A mutant is CAUGHT when its test selection fails; a selection that already fails unmutated stops the run.  `--check`
only verifies that every old text occurs in its file.  Exit code 0 iff every mutant is caught.  The machine is heavily loaded by other work (a mutant of the core takes minutes), so the run is built to be split and to
survive: the result file is rewritten after every mutant and a rerun on the SAME source text (a fingerprint of every s3f file but this one) skips what it decided; a selection that exceeds `--timeout` is recorded as UNDECIDED
(never as caught) and a failing unmutated selection leaves its mutants undecided without stopping the others; several processes can take disjoint `--only` lists with their own `--out` files, and `--merge` joins the parts
(every mutant exactly once, exit 0 iff all are caught).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.s3deasy_mutants import REPO, Mutant, copy_tree

T = "pipeline/tests/"
CORE = lambda k: [T + "test_s3f_core.py", "-k", k]                      # noqa: E731
FITRUN = lambda k: [T + "test_s3f_fitrun.py", "-k", k]                  # noqa: E731
VSIL = lambda k: [T + "test_s3f_vsil.py", "-k", k]                      # noqa: E731
SCORE = lambda k: [T + "test_s3f_score.py", "-k", k]                    # noqa: E731
SM_ = "pipeline/tools/s3f_smoke.py"
SMOKE = lambda k: [T + "test_s3f_smoke.py", "-k", k]                  # noqa: E731
SHAPE = lambda k: [T + "test_s3f_shapeinput.py", "-k", k]               # noqa: E731  (stage 2d: the corrected shape input of the fits on SAM 3D's meshes, run 2)
GATES = lambda k: [T + "test_s3f_gates2b.py", "-k", k]                  # noqa: E731
K_, V_, S_, R_, F_, Q_, G_ = ("pipeline/eval/s3f_core.py", "pipeline/eval/s3f_vsil.py", "pipeline/eval/s3f_score.py", "pipeline/eval/s3f_rows.py", "pipeline/eval/s3f_fitrun.py", "pipeline/eval/s3f_q6.py", "pipeline/eval/s3f_gates2b.py")
LIB = "library_is_handed_the_raw_mesh or every_cell_file or e0_is_exactly or every_fitted_placement or not_those_of_the_raw_mesh"          # the tests that run the corrected shape input on the synthetic cell

MUTANTS = [
    # ---- the mirror root and the guards
    Mutant("localise_keeps_the_cluster_path", "the cluster prefix is not replaced by the mirror root", K_, 'return Path(root) / p[len(S_CLUSTER):].lstrip("/")', 'return Path(root) / p', CORE("mirror_root")),
    Mutant("truth_dir_is_the_cells_own_scan", "the truth of a v3b cell is read from the v3b scan folder", K_, 'if c["capture"] == "T0":\n        return Path(root) / "mf3d" / "gen" / "scans" / c["scene"]', 'if c["capture"] == "T6":\n        return Path(root) / "mf3d" / "gen" / "scans" / c["scene"]', CORE("mirror_root")),
    Mutant("sealed_block_open", "scenes of the sealed block are accepted", K_, "FORBIDDEN = range(996000, 998000)", "FORBIDDEN = range(997000, 998000)", CORE("mirror_root")),
    Mutant("test_cells_accepted", "a TEST cell is accepted", K_, 'if c["split"] != "DEV":', 'if c["split"] == "XXX":', CORE("mirror_root")),
    Mutant("no_truth_misses_true_shape", "the true shape may be built on the fit path", K_, 'TARGETS = (("eval.s3dfit_data", "true_shape"), ', "TARGETS = (", CORE("planted")),
    Mutant("oracle_scope_is_the_s_arm_guard", "the oracle scope uses the S-arm guard (GT masks open)", K_, 'return OL.LeakGuard(label) if masks == "oracle" else GL.LeakGuard(masks, label)', 'return GL.LeakGuard(masks, label) if masks == "oracle" else OL.LeakGuard(label)', CORE("planted")),
    # ---- C on the regular grid, F, V_sil
    Mutant("unknown_is_seen_empty", "voxels that are not candidates are False (seen empty) instead of True (unknown)", K_, "Cg = np.ones((ni, nj, nk), bool)", "Cg = np.zeros((ni, nj, nk), bool)", CORE("capture_grid_reproduces")),
    Mutant("subvoxel_lattice_shifted", "the in-plane sub-voxels are shifted by one", K_, "Cg[(ii - i0) * div + si, (jj - j0) * div + sj, K] = Sc", "Cg[(ii - i0) * div + si, (jj - j0) * div + sj + 1, K] = Sc", CORE("capture_grid_reproduces")),
    Mutant("no_margin_below", "the grid has no layer below the lowest capture voxel", K_, "H0 = float(h.min()) - vox", "H0 = float(h.min())", CORE("capture_grid_reproduces")),
    Mutant("grid_affine_half_voxel", "the affine of the capture grid is off by half a voxel in u", K_, "M[:3, 3] = (uv0[0] + i0 * vox + 0.5 * p) * u", "M[:3, 3] = (uv0[0] + i0 * vox) * u", CORE("capture_grid_reproduces")),
    Mutant("height_sign_of_d", "the capture plane's offset d enters the heights with the wrong sign", K_, "    h = Xc @ n + d\n    i0, j0", "    h = Xc @ n - d\n    i0, j0", CORE("capture_grid_reproduces")),
    Mutant("f_affine_half_voxel", "the affine of F is off by half a voxel in u", K_, "grid.u2 * (grid.o[0] + 0.5 * grid.p)", "grid.u2 * grid.o[0]", CORE("f_is_the_body")),
    Mutant("v_sil_without_voxel_volume", "V_sil is a count of voxels", K_, "* fg.vox_ml if len(c) else 0.0", "* 1.0 if len(c) else 0.0", CORE("v_sil_identities")),
    Mutant("f_drops_the_height_map", "F is the hull alone", K_, "fg = FGrid(hull & ext, f_affine(grid), grid.p)", "fg = FGrid(hull, f_affine(grid), grid.p)", CORE("f_is_the_body")),
    # ---- Q6
    Mutant("silhouette_not_closed", "the rendered silhouette is not closed", K_, "img = ndi.binary_closing(img, structure=np.ones((3, 3), bool))", "img = img", CORE("silhouette_renderer")),
    Mutant("shift_sign_flipped", "the shift search returns the shift of the mask onto the silhouette", K_, "cc = sfft.irfft2(sfft.rfft2(B.astype(float), shp) * np.conj(sfft.rfft2(A.astype(float), shp)), shp)", "cc = sfft.irfft2(sfft.rfft2(A.astype(float), shp) * np.conj(sfft.rfft2(B.astype(float), shp)), shp)", CORE("shift_search")),
    Mutant("subpixel_sign_flipped", "the sub-pixel vertex has the wrong sign", K_, "float(np.clip(0.5 * (fm - fp) / den, -1.0, 1.0))", "float(np.clip(0.5 * (fp - fm) / den, -1.0, 1.0))", CORE("shift_search")),
    Mutant("window_edge_not_flagged", "a best shift at the window's edge is not flagged", K_, '"at_limit": bool(max(abs(ix - window), abs(iy - window)) >= window - 1)}', '"at_limit": False}', CORE("shift_search")),
    Mutant("iou_without_union", "the IoU is the overlap over the sum of the areas", K_, "iou = ov / (sa + sb - ov)", "iou = ov / (sa + sb)", CORE("shift_search")),
    Mutant("boundary_distance_one_sided", "the boundary distance is one-sided", K_, "return float(0.5 * (dB[bA].mean() + dA[bB].mean()))", "return float(dB[bA].mean())", CORE("boundary_distance")),
    Mutant("after_distance_without_shift", "the boundary distance after the shift is measured without the shift", K_, 'shift_image(sil, s["dx_int"], s["dy_int"])', "shift_image(sil, 0, 0)", CORE("shift_search")),
    Mutant("border_misses_the_right_side", "the right image border is not tested", K_, "m[:, :px].any() or m[:, -px:].any()", "m[:, :px].any()", CORE("boundary_distance")),
    Mutant("common_offset_wrong_rotation", "the common offset uses the camera rotation, not its transpose", K_, "J.append(P @ Rc.T)", "J.append(P @ Rc)", CORE("q6_on_the_synthetic")),
    # ---- TRUE x FIT
    Mutant("true_mesh_not_rescaled", "the true mesh keeps its marching-cubes volume", K_, "k = (true.volume_ml * 1e-6 / vm) ** (1.0 / 3.0)", "k = 1.0", CORE("true_mesh")),
    Mutant("scale_range_widened", "the start scale reaches 1.3", K_, "rng.uniform(np.log(0.8), np.log(1.25))", "rng.uniform(np.log(0.8), np.log(1.3))", CORE("perturbed_starts")),
    Mutant("rotation_range_widened", "the start rotation reaches 45 degrees", K_, "rng.uniform(0.0, 30.0)", "rng.uniform(0.0, 45.0)", CORE("perturbed_starts")),
    Mutant("shift_range_widened", "the start shift reaches 3 cm", K_, "rng.uniform(0.0, 0.02)", "rng.uniform(0.0, 0.03)", CORE("perturbed_starts")),
    Mutant("perturbation_without_centre", "the scale is applied about the origin, not the centroid", K_, 'return pert["scale"] * Q @ A, c + pert["scale"] * Q @ (t - c) + np.asarray(pert["shift"], float)', 'return pert["scale"] * Q @ A, pert["scale"] * Q @ t + np.asarray(pert["shift"], float)', CORE("perturbed_starts")),
    # ---- decomposition, aggregates, runner
    Mutant("scale_from_the_trace_over_three", "the horizontal scale divides the trace by 3", K_, "s2 = (float(np.trace(AA)) - nAn) / 2.0", "s2 = (float(np.trace(AA)) - nAn) / 3.0", CORE("scale_and_kappa")),
    Mutant("sil_takes_the_floor_of_half", "SIL takes n // 2 views", K_, "int(math.ceil(n / 2))", "n // 2", CORE("aggregates_med_sil")),
    Mutant("sil_takes_the_worse_half", "SIL takes the half with the lowest S_sil", K_, "key=lambda i: (-(s[i] if np.isfinite(s[i]) else -np.inf), frame_key(ids[i])))", "key=lambda i: ((s[i] if np.isfinite(s[i]) else -np.inf), frame_key(ids[i])))", CORE("aggregates_med_sil")),
    Mutant("sil_ties_to_the_higher_frame", "ties of S_sil go to the higher frame id", K_, "key=lambda i: (-(s[i] if np.isfinite(s[i]) else -np.inf), frame_key(ids[i])))", "key=lambda i: (-(s[i] if np.isfinite(s[i]) else -np.inf), -frame_key(ids[i])))", CORE("aggregates_med_sil")),
    Mutant("best_view_inverted", "the best view is the one with the lowest key when the highest is asked", K_, "((-k[i] if highest else k[i]) if np.isfinite(k[i]) else np.inf, frame_key(ids[i]))", "((k[i] if highest else -k[i]) if np.isfinite(k[i]) else np.inf, frame_key(ids[i]))", CORE("aggregates_med_sil")),
    Mutant("runner_does_not_count_done", "the single-process runner does not count finished units", K_, 'note(f"done {name}: {work(pl)}")\n                    done += 1', 'note(f"done {name}: {work(pl)}")\n                    pass', CORE("runner")),
    # ---- the wiring of the fit runner
    Mutant("pixel_centre_convention_dropped", "the silhouette's intrinsics keep the pipeline's pixel convention", K_, "K2[0, 2] -= 0.5", "K2[0, 2] += 0.5", FITRUN("library_is_handed")),
    Mutant("sam_start_transposed", "the SAM 3D start is the transpose of the affine of sam_to_world", F_, "for i in range(3)], 1)\n    return FIT.Placement(A, base)", "for i in range(3)], 0)\n    return FIT.Placement(A, base)", FITRUN("library_is_handed")),
    Mutant("e0i_flagged_by_residual", "E0i is flagged by the do-no-harm rule (it has no residual)", F_, 'dnh_rule=name in specs["fits"],', "dnh_rule=True,", FITRUN("cells_are_written")),
    Mutant("dnh_without_s_sil", "the flag of a fit is the two-condition rule: S_sil is not passed (stage 2b: the wiring change after the freeze)", F_, "FIT.do_no_harm(res.res_med_mm, res.frac_out, s_sil=res.s_sil)", "FIT.do_no_harm(res.res_med_mm, res.frac_out)", FITRUN("do_no_harm_flag")),
    Mutant("dnh_ignores_failed", "a failed fit is not flagged by its failure (stage 2b)", F_, "return bool(res.failed or (FIT.do_no_harm(", "return bool(False or (FIT.do_no_harm(", FITRUN("do_no_harm_flag")),
    # ---- rows
    Mutant("plane_fallback_dropped", "a flagged view keeps its own value under the plane fallback", R_, "            x = plane_ml\n", "            x = x\n", FITRUN("fallback_modes")),
    Mutant("drop_never_falls_back", "the drop fallback never returns to plane closing", R_, "if mode == \"drop\" and len(keep) < K.MIN_VIEWS and plane_ml is not None:", "if mode == \"drop\" and len(keep) < 0 and plane_ml is not None:", FITRUN("fallback_modes")),
    Mutant("one_view_is_enough", "an aggregate needs one view, not three", R_, "    if n < K.MIN_VIEWS:\n        return {}", "    if n < 1:\n        return {}", FITRUN("fallback_modes")),
    Mutant("e0_identity_tolerance_open", "the identity of E0 with S_ext is checked to 0.1 mL", R_, "TOL_E0, TOL_ID, TOL_ROW = 1e-6, 1e-9, 1e-6", "TOL_E0, TOL_ID, TOL_ROW = 1e-1, 1e-9, 1e-6", FITRUN("gates_hold")),
    # ---- V_sil, the pruning rule
    Mutant("pruning_not_strict", "a composition equal to plane closing is pruned", V_, '"pruned": bool(sc > sp)}', '"pruned": bool(sc >= sp)}', VSIL("pruning")),
    Mutant("best_view_by_the_lowest_iou", "SAMbest|V_sil takes the view with the lowest IoU", V_, 'best = max(views, key=lambda f: (views[f]["iou"], f))', 'best = min(views, key=lambda f: (views[f]["iou"], f))', VSIL("rows_the_arms")),
    Mutant("f_identity_tolerance_open", "the recomputed F is compared to the committed `f` to 1 mL", V_, "TOL_F = 1e-6", "TOL_F = 1.0", VSIL("rows_the_arms")),
    # ---- the scorer
    Mutant("bias_limit_two_percent", "the bias condition is +-2 % (the earlier track's guard)", S_, "BIAS_ABS = 3.0", "BIAS_ABS = 2.0", SCORE("verdict")),
    Mutant("chain_limit_half_a_point", "the chain-mask condition allows half a point", S_, "CHAIN_LIMIT = 1.0", "CHAIN_LIMIT = 0.5", SCORE("verdict")),
    Mutant("improves_on_the_lower_end", "an improvement is declared when the lower end is below 0", S_, "improves, wrong = hi < 0.0, lo > 0.0", "improves, wrong = lo < 0.0, lo > 0.0", SCORE("verdict")),
    Mutant("the_reference_is_plane_closing", "the verdict is against plane closing, not C1", S_, 'C1, C2 = "blend|w0.75", "plane|stock"', 'C1, C2 = "plane|stock", "plane|stock"', SCORE("pick_rule or clear_improvement")),
    Mutant("guards_on_in_the_rule", "the rule runs with the guards on", S_, "lo = R.loco(M, cand, use_guards=False)", "lo = R.loco(M, cand, use_guards=True)", SCORE("pick_rule")),
    Mutant("the_owners_arm_dropped", "E0i x V_close x MED is not in the list", S_, 'out = ["E0i|V_close|MED"]', "out = []", SCORE("candidate_list")),
    Mutant("plan_order_r8_before_r7", "R8 stands before R7 in the plan order", S_, 'PLAN_FITS = ("R7", "R8")', 'PLAN_FITS = ("R8", "R7")', SCORE("candidate_list or pick_rule")),
    Mutant("blends_count_one_constant", "a blend counts one changed constant", S_, '"changes": 1 if pure else 2', '"changes": 1', SCORE("candidate_list")),
    # ---- A3: the calibration read-out, the height read-out, the environment gate
    Mutant("calibration_includes_the_held_out_category", "the calibration factor is taken over all categories, the held-out one included", S_, "Vc[held] = M.V[held] / np.median(ratio[train], axis=0)", "Vc[held] = M.V[held] / np.median(ratio[ms], axis=0)", SCORE("calibration or read_out")),
    Mutant("calibration_pools_the_sensors", "one calibration factor for both sensors", S_, "held, train = ms & (M.cat == c), ms & (M.cat != c)", "held, train = ms & (M.cat == c), (M.cat != c)", SCORE("calibration or read_out")),
    Mutant("height_percent_without_the_one", "the height difference in per cent is the ratio in per cent", S_, 'it["diff_pct"] = 100.0 * (it["ratio"] - 1.0)', 'it["diff_pct"] = 100.0 * it["ratio"]', SCORE("height_readout")),
    Mutant("e0i_on_every_second_cell", "E0i is recomputed for every second cell instead of every eighth", SM_, 'c["e0i_check"] = bool(i % 8 == 0)', 'c["e0i_check"] = bool(i % 2 == 0)', SMOKE("environment_gate")),
    Mutant("gate_ten_times_too_loose", "the stop rule of A3.1 (a) allows ten times the limit", SM_, "ok = True if limit_rel is None else bool(rel_max <= limit_rel and mism == 0.0)", "ok = True if limit_rel is None else bool(rel_max <= 10.0 * limit_rel and mism == 0.0)", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("gate_counts_only_the_volumes", "the stop rule covers the three volumes only (not hP, LP, ext_scale_rel, the E0i residual)", SM_, 'stop_names = [k for k in q if k != "e0i_icp_ok_mismatches"]', "stop_names = [k for k in q if k in VOLUME_QUANTITIES]", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("gate_ignores_the_icp_flags", "a different ICP success flag of E0i does not close the gate", SM_, "bool(rel_max <= limit_rel and mism == 0.0)", "bool(rel_max <= limit_rel and True)", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("read_out_mode_stops", "without a limit the gate is closed (the read-out of A3.1 (b) stops)", SM_, "ok = True if limit_rel is None else", "ok = False if limit_rel is None else", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("fresh_fill_not_compared", "the freshly recomputed voxel fill is not compared with the cached solid", SM_, "        if r.get(\"fill\"):\n            upd(", "        if False and r.get(\"fill\"):\n            upd(", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("per_mesh_values_compared_at_every_rung", "the per-mesh values are compared with the saved rung-B placements at every rung (the NP cells close the gate)", SM_, 'if align_dir is not None and c["rung"] == "B":', "if align_dir is not None:", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    Mutant("versions_from_the_summarising_interpreter", "the summary reports the versions of the interpreter that summarises, not those of the cells", SM_, "    if len(vers) == 1:\n", "    if False:\n", SMOKE("gate_compares or stop_rule or fresh_fill or rung_b_cells or versions_are")),
    # ---- stage 2d: the corrected shape input of the fits on SAM 3D's meshes (docs/S3D_FIT.md A4 items 3 and 4), in the fit runner
    Mutant("corrected_input_not_used", "the corrected shape is built but E0i, R7 and R8 are given the raw mesh", F_, 'fit_shape=None if cand is None else cand["shape"], shape_tag=', "fit_shape=None, shape_tag=", SHAPE(LIB)),
    Mutant("r7_r8_on_the_raw_mesh", "R7 and R8 are given the raw mesh (E0i the corrected shape)", F_, "call_fit(FIT, n, sp, fs, e0.placement, scan, res)", "call_fit(FIT, n, sp, shape, e0.placement, scan, res)", SHAPE(LIB)),
    Mutant("e0i_on_the_raw_mesh", "E0i is given the raw mesh", F_, "FIT.fit_e0i(fs, start, scan)", "FIT.fit_e0i(shape, start, scan)", SHAPE(LIB)),
    Mutant("e0_on_the_corrected_shape", "E0 (the start of R7 and R8) is computed on the corrected shape: E0 changed", F_, 'e0, out["E0"] = e0_record(FIT, shape, start, scan)', 'e0, out["E0"] = e0_record(FIT, fs, start, scan)', SHAPE(LIB)),
    Mutant("library_volumes_from_the_raw_shape", "the library's own volumes of E0i, R7 and R8 are read from the raw shape", F_, "fit_record(FIT, res[name], fs, scan,", "fit_record(FIT, res[name], shape, scan,", SHAPE(LIB)),
    Mutant("validity_rule_skipped", "every corrected shape is valid", F_, "ok = bool(np.isfinite(ratio) and lo <= ratio <= hi)", "ok = True", SHAPE("closed_interval")),
    Mutant("validity_upper_bound_open", "a ratio of exactly 1.05 is not valid", F_, "lo <= ratio <= hi)", "lo <= ratio < hi)", SHAPE("closed_interval")),
    Mutant("validity_lower_bound_open", "a ratio of exactly 0.95 is not valid", F_, "lo <= ratio <= hi)", "lo < ratio <= hi)", SHAPE("closed_interval")),
    Mutant("validity_bounds_widened", "the validity bounds are 0.9 and 1.1", F_, "lo <= ratio <= hi)", "0.9 <= ratio <= 1.1)", SHAPE("closed_interval")),
    Mutant("construction_failure_raises", "a corrected shape that cannot be built stops the cell instead of being a view that is not valid", F_, '        rec["reason"] = f"construction failed: {e!r}"[:200]\n        return {"shape": None, "valid": False, "record": rec}', "        raise", SHAPE("construction_that_fails")),
    Mutant("ratio_without_u_cubed", "the validity ratio ignores the canonical unit u (volume of the library's shape in canonical units)", F_, "ratio = float(shape.vol_c * shape.u ** 3 / float(ms.vol_local_m3))", "ratio = float(shape.vol_c / float(ms.vol_local_m3))", SHAPE("ratio_is_the_librarys")),
    Mutant("construction_uses_the_plain_rescale", "the corrected shape is built with match rescale instead of auto", F_, 'level=c["level"], match=c["match"], iters=c["iters"])', 'level=c["level"], match="rescale", iters=c["iters"])', SHAPE("ratio_is_the_librarys")),
    Mutant("construction_smoothing_changed", "the corrected shape is built with a smoothing of 1.0 voxel", F_, 'smooth=c["smooth"], binary=c["binary"]', 'smooth=1.0, binary=c["binary"]', SHAPE("ratio_is_the_librarys")),
    Mutant("invalid_view_is_still_fitted", "a view whose corrected shape is not valid is fitted all the same", F_, 'if cand is not None and not cand["valid"]:', "if False:", SHAPE("not_valid_is_not_fitted or rows_on_cells_with_an_invalid_view")),
    Mutant("cell_without_the_tag", "the cell file carries no shape-input tag", F_, '"shape_input": shape_record(si), "truefit_run"', '"truefit_run"', SHAPE("every_cell_file or folder_with_a_cell or command_runs_one_cell")),
    Mutant("fit_records_not_tagged", "the fit records of a SAM 3D view do not name their shape", F_, '    if shape_tag is not None:\n        rec["shape_input"] = shape_tag\n', '    if False:\n        rec["shape_input"] = shape_tag\n', SHAPE(LIB)),
    Mutant("view_shape_record_not_stored", "the view's construction record (ratio, branch, flag) is not stored", F_, '                if cand is not None:\n                    v["shape_input"] = dict(cand["record"])', '                if False:\n                    v["shape_input"] = dict(cand["record"])', SHAPE(LIB)),
    Mutant("written_epoch_not_stored", "the cell file does not say when it was written", F_, '    rec["written_epoch"] = time.time()', "    pass", SHAPE("every_cell_file")),
    Mutant("guard_missing_in_work_group", "a finished cell of another run is skipped as finished", F_, "    check_cell_tags(done, si)", "    pass", SHAPE("work_group_and_the_command_refuse")),
    Mutant("guard_missing_in_the_command", "the command does not look at the cells already in the output folder", F_, '    check_cell_tags(sorted((a.out / "cells").glob("*/*.json")) if (a.out / "cells").is_dir() else [], si)', "    pass", SHAPE("work_group_and_the_command_refuse")),
    Mutant("guard_compares_the_tag_only", "the guard compares the tag and not the sha256 of the shape-input file", F_, 'if r.get("tag") != want["tag"] or r.get("sha256") != want["sha256"]:', 'if r.get("tag") != want["tag"]:', SHAPE("folder_with_a_cell_of_another_run")),
    Mutant("guard_compares_the_sha_only", "the guard compares the sha256 and not the tag (a raw-mesh run accepts untagged cells)", F_, 'if r.get("tag") != want["tag"] or r.get("sha256") != want["sha256"]:', 'if r.get("sha256") != want["sha256"]:', SHAPE("folder_with_a_cell_of_another_run")),
    Mutant("sam_only_mode_runs_true_x_fit", "the SAM x FIT only mode still runs TRUE x FIT", F_, '    if a.get("truefit", True):\n        tdir', "    if True:\n        tdir", SHAPE("sam_x_fit_only")),
    Mutant("true_x_fit_tagged_as_corrected", "TRUE x FIT is touched: its records are given the corrected tag", F_, 'lambda pl: sol_true.placed(pl.A, pl.t), {**ctx, "solid_centroid": None})', 'lambda pl: sol_true.placed(pl.A, pl.t), {**ctx, "solid_centroid": None}, shape_tag="candidate")', SHAPE("e0_is_exactly or every_cell_file")),
    Mutant("module_hash_not_checked", "the shape-input file is accepted with another sha256 of the module than the loaded one", F_, 'if c.get("module_sha256") != module_sha256():', "if False:", SHAPE("deliberate_change")),
    Mutant("applies_to_not_checked", "the shape-input file may name the raw mesh for R7 (or E0i, or the corrected shape for E0)", F_, 'if si.get("applies_to") != SHAPE_APPLIES_TO:', "if False:", SHAPE("deliberate_change")),
    Mutant("validity_of_the_file_not_checked", "the shape-input file may name other validity bounds or a fallback to the raw mesh", F_, 'if (v.get("lo"), v.get("hi")) != VALID_RATIO or v.get("invalid") != "skip":', "if False:", SHAPE("deliberate_change")),
    Mutant("construction_of_the_file_not_checked", "the shape-input file may name another match, smoothing, level, K_MAX or bracket", F_, '        if c.get(k) != want:\n            raise ValueError(f"shape input: candidate.{k}', '        if False:\n            raise ValueError(f"shape input: candidate.{k}', SHAPE("deliberate_change")),
    Mutant("valid_ratio_constant_widened", "the validity bounds pinned in the runner are 0.9 and 1.1", F_, "VALID_RATIO = (0.95, 1.05)", "VALID_RATIO = (0.9, 1.1)", SHAPE("committed_file_equals or deliberate_change")),
    # ---- the rows and the base gates for run 2 (A4 item 5 (c)): identity I1 relative, over every view with an E0 record
    Mutant("i1_of_run_2_absolute", "run 2's identity I1 is checked with the absolute tolerance of run 1", R_, '(g["i1_e0_max_rel"] <= TOL_E0_REL if run2 else g["i1_e0_max_abs_ml"] <= TOL_E0)', '(g["i1_e0_max_abs_ml"] <= TOL_E0 if run2 else g["i1_e0_max_abs_ml"] <= TOL_E0)', SHAPE("identity_i1_of_run_2")),
    Mutant("i1_of_run_1_relative", "run 1's gate is changed to the relative tolerance", R_, '(g["i1_e0_max_rel"] <= TOL_E0_REL if run2 else g["i1_e0_max_abs_ml"] <= TOL_E0)', '(g["i1_e0_max_rel"] <= TOL_E0_REL if run2 else g["i1_e0_max_rel"] <= TOL_E0_REL)', SHAPE("identity_i1_of_run_2")),
    Mutant("i1_relative_tolerance_loose", "the relative tolerance of I1 is 1e-4", R_, "TOL_E0_REL = 1e-6", "TOL_E0_REL = 1e-4", SHAPE("identity_i1_of_run_2")),
    Mutant("i1_over_the_fitted_views_only", "run 2's I1 takes E0 over the views that have an E0i fit (not S_ext's views)", R_, 'ids = e0_views(rec) if run2 else usable_views(rec, "E0i")', 'ids = usable_views(rec, "E0i")', SHAPE("identity_i1_of_run_2")),
    Mutant("few_meshes_counts_the_usable_views", "a cell of run 2 with fewer than 3 valid views passes the count of meshes", R_, 'n_fit = rec.get("n_valid", rec["n_usable"]) if run2 else rec["n_usable"]', 'n_fit = rec["n_usable"]', SHAPE("identity_i1_of_run_2")),
    Mutant("e0_row_over_the_fitted_views_only", "the E0 row of a corrected cell is the median over the valid views only", R_, 'for f in (e0_views(rec) if is_candidate_cell(rec) else usable_views(rec, "E0i"))]', 'for f in usable_views(rec, "E0i")]', SHAPE("rows_on_cells_with_an_invalid_view")),
    Mutant("shape_input_is_taken_for_a_fit", "the shape-input record of a view is read as a fit", R_, 'NONFIT_VIEW = ("E0", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml", "shape_input")', 'NONFIT_VIEW = ("E0", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml")', SHAPE("fitted_aggregates or rows_on_cells_with_an_invalid_view")),
    # ---- the gates of run 2 (A4 item 5 (a) to (e), item 4, item 7)
    Mutant("run2_median_limits_widened", "gate (a) accepts a median ratio within [0.95, 1.05]", G_, "RUN2_MEDIAN_RATIO = (0.99, 1.01)", "RUN2_MEDIAN_RATIO = (0.95, 1.05)", GATES("gate_a or run2_constants")),
    Mutant("run2_band_widened", "gate (a) counts the views within [0.95, 1.05] as in the band", G_, "RUN2_BAND = (0.97, 1.03)", "RUN2_BAND = (0.95, 1.05)", GATES("gate_a or run2_constants")),
    Mutant("run2_band_share_loose", "gate (a) needs 90 % of the views in the band", G_, "RUN2_MIN_SHARE_IN_BAND = 0.98", "RUN2_MIN_SHARE_IN_BAND = 0.9", GATES("gate_a or run2_constants")),
    Mutant("run2_below_half_share_loose", "gate (b) allows 5 % of the views below 0.5", G_, "RUN2_MAX_SHARE_BELOW_HALF = 0.005", "RUN2_MAX_SHARE_BELOW_HALF = 0.05", GATES("gate_a or run2_constants")),
    Mutant("run2_invalid_share_loose", "item 4 allows 5 % of the views not valid", G_, "RUN2_MAX_INVALID_SHARE = 0.01", "RUN2_MAX_INVALID_SHARE = 0.05", GATES("item_4 or run2_constants")),
    Mutant("run2_missing_ratio_counts_as_in_band", "a view without a ratio counts as within the band", G_, "lambda x: x is not None and RUN2_BAND[0] <= x <= RUN2_BAND[1])", "lambda x: x is None or RUN2_BAND[0] <= x <= RUN2_BAND[1])", GATES("gate_a")),
    Mutant("run2_pooled_views_not_judged_for_a", "gate (a) judges the distinct meshes only", G_, 'out["gate_a_ok"] = bool(not inconsistent and all(out[n]["median_ok"] and out[n]["in_band_ok"] for n in ("per_mesh", "pooled")))', 'out["gate_a_ok"] = bool(not inconsistent and all(out[n]["median_ok"] and out[n]["in_band_ok"] for n in ("per_mesh",)))', GATES("gate_a")),
    Mutant("run2_pooled_views_not_judged_for_b", "gate (b) judges the distinct meshes only", G_, 'out["gate_b_ok"] = bool(all(out[n]["below_half_ok"] for n in ("per_mesh", "pooled")))', 'out["gate_b_ok"] = bool(all(out[n]["below_half_ok"] for n in ("per_mesh",)))', GATES("gate_a")),
    Mutant("run2_validity_flag_not_recomputed", "the stored validity flag is not compared with the rule", G_, '"valid_rule": bool(fin and lo <= ratio <= hi)', '"valid_rule": bool(fin)', GATES("item_4")),
    Mutant("run2_validity_bounds_of_the_band", "the validity rule is recomputed with the band of gate (a) instead of the bounds of the file", G_, 'lo, hi = shape_input["validity"]["lo"], shape_input["validity"]["hi"]\n    rows = []', 'lo, hi = RUN2_BAND\n    rows = []', GATES("item_4")),
    Mutant("run2_invalid_share_not_checked", "item 4: the share of views not valid is not checked", G_, "and not fitted_invalid and share <= RUN2_MAX_INVALID_SHARE)", "and not fitted_invalid)", GATES("item_4")),
    Mutant("run2_cells_below_three_not_checked", "item 4: a cell with fewer than 3 valid views passes", G_, '"ok": bool(rows and not mism and not below3 and not fitted_invalid', '"ok": bool(rows and not mism and not fitted_invalid', GATES("item_4")),
    Mutant("run2_invalid_view_with_fits_accepted", "item 4: an invalid view that has fit records passes", G_, "and not below3 and not fitted_invalid and share", "and not below3 and share", GATES("item_4")),
    Mutant("run2_fit_ratio_tolerance_loose", "the identity of the fit's library ratio with the construction's is checked to 10 %", G_, "RUN2_FIT_RATIO_TOL = 1e-9", "RUN2_FIT_RATIO_TOL = 1e-1", GATES("fit_level_ratio")),
    Mutant("run2_fit_tags_not_checked", "the shape named by a fit record is not checked", G_, 'if isinstance(r, dict) and r.get("shape_input") != want_tag[name]:', "if False:", GATES("fit_level_ratio")),
    Mutant("run2_completeness_allows_a_true_x_fit", "a cell of run 2 may hold a TRUE x FIT", G_, ' and not g["cells_with_truefit"]', "", GATES("completeness_of_run_2")),
    Mutant("run2_completeness_counts_not_checked", "the counts n_usable, n_valid, n_invalid of a cell file are not checked against its views", G_, '\n                   and not g["count_mismatch"])', ")", GATES("completeness_of_run_2")),
    Mutant("run2_submission_not_strict", "a cell file written at the second of the submission counts as newer", G_, "if submitted_epoch is not None and w is not None and w > submitted_epoch:", "if submitted_epoch is not None and w is not None and w >= submitted_epoch:", GATES("gate_d")),
    Mutant("run2_tag_not_checked", "gate (d) does not look at the tag and the hashes of the cell files", G_, "if all(si.get(k) == v for k, v in want.items()):", "if True:", GATES("gate_d")),
    Mutant("run2_environment_gate_absent_passes", "gate (e) passes without a summary of the gate array of run 2", G_, '"ok": False, "reason": "no gate summary given or found"', '"ok": True, "reason": "no gate summary given or found"', GATES("gate_e")),
    Mutant("run2_stop_ignores_the_identity", "the stop rule of run 2 does not look at identity I1", G_, 'if not x["gate_c"]["ok"]:', "if False:", GATES("stop_rule")),
    Mutant("run2_readout_ratio_inverted", "run 2 over run 1 is computed as run 1 over run 2", G_, "return float(np.median(a) / np.median(b))", "return float(np.median(b) / np.median(a))", GATES("readouts")),
    Mutant("run2_flag_rate_inverted", "the do-no-harm rate of a run counts the views that are not flagged", G_, '                        d["flagged"] += int(bool(r["dnh"]))', '                        d["flagged"] += int(not r["dnh"])', GATES("readouts")),
    Mutant("run2_placed_solid_without_the_determinant", "the placed solid's volume ignores the placement's scale", G_, 'return None if vl is None else vl * abs(float(np.linalg.det(np.asarray(x["A"], float)))) * 1e6', "return None if vl is None else vl * 1e6", GATES("readouts")),
    Mutant("run2_record_has_run_1s_name", "the record of run 2 is written under the name of run 1's", G_, '(a.gates_name or "fit_gates_run2.json")', '(a.gates_name or "fit_gates.json")', SHAPE("run2_command")),
    Mutant("run2_stop_returns_zero", "the exit code of a closed gate of run 2 is 0", G_, '            print("RUN 2 STOP: tell the planner before anything is committed", file=sys.stderr)\n            return 6', '            print("RUN 2 STOP: tell the planner before anything is committed", file=sys.stderr)\n            return 0', SHAPE("run2_command")),
    Mutant("run2_gate_c_absolute", "gate (c) of the record uses the absolute tolerance", G_, '"ok": bool(base["i1_e0_max_rel"] <= RW.TOL_E0_REL),', '"ok": bool(base["i1_e0_max_abs_ml"] <= RW.TOL_E0),', SHAPE("run2_command")),
    Mutant("run2_foreign_files_ignored", "a cell file of another run in the folder does not close gate (d)", G_, 'x["freshness"]["ok"] = bool(x["freshness"]["ok"] and not foreign)', 'x["freshness"]["ok"] = bool(x["freshness"]["ok"])', SHAPE("run2_command")),
    # ---- the shards of the cluster arrays
    Mutant("shard_takes_every_second_item", "a shard takes every second item instead of every n-th", K_, "return list(items)[i::n]", "return list(items)[i::2]", ["pipeline/tests/test_s3f_shard.py", "-k", "take_shard"]),
]


def run_tests(root: Path, tests: list[str], timeout: int = 1200) -> tuple[int, str]:
    """`tools.s3deasy_mutants.run_tests` (pytest -x on the copy), but the entries of the caller's PYTHONPATH that are not the original tree stay on the path after the copy's own: the cluster job's overlay with scikit-image
    (the thesis environment has none; the first mutant run there had five baselines fail on 'No module named skimage' because the helper replaced the whole path)."""
    keep = []
    for e in os.environ.get("PYTHONPATH", "").split(":"):
        if e and Path(e).resolve() not in (REPO.resolve(), (REPO / "pipeline").resolve()) and e not in keep:
            keep.append(e)
    env = {**os.environ, "PYTHONPATH": ":".join([str(root / "pipeline"), str(root), *keep])}
    p = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    tail = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode, "\n".join(tail[-6:])


def fingerprint() -> str:
    """sha256 over the text of every file of this stage (code, tools, tests) except this tool: a rerun only skips what was decided on the same text."""
    h = hashlib.sha256()
    files = [*REPO.glob("pipeline/eval/s3f_*.py"), *REPO.glob("pipeline/tools/s3f_*.py"), *REPO.glob("pipeline/tests/*s3f*.py")]
    for p in sorted(files, key=lambda q: q.name):
        if p.name != Path(__file__).name:
            h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def try_tests(root: Path, tests: list[str], timeout: int) -> tuple[int | None, str]:
    """`run_tests`, but a selection that exceeds the timeout returns (None, ...): undecided, never caught."""
    try:
        return run_tests(root, tests, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"TIMEOUT after {timeout} s"


def summarise(state: dict) -> dict:
    ms = state["mutants"]
    state.update(n_mutants=len(ms), n_caught=sum(1 for r in ms if r["caught"] is True), missed=[r["id"] for r in ms if r["caught"] is False], undecided=[r["id"] for r in ms if r["caught"] is None])
    return state


def save(state: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(summarise(state), indent=1))
    tmp.replace(path)


def load_state(path: Path, fp: str) -> dict:
    if path.exists():
        s = json.loads(path.read_text())
        if s.get("fingerprint") == fp and isinstance(s.get("mutants"), list) and isinstance(s.get("baselines"), dict):
            return s
        print(f"{path}: written for other source text or in another format: started afresh", flush=True)
    return {"fingerprint": fp, "baselines": {}, "mutants": []}


def run_mutant(m: Mutant, timeout: int) -> dict:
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
        rc, tail = try_tests(tmp, m.tests, timeout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    caught = None if rc is None else bool(rc != 0 and rc != 5)                                   # rc 5: the selection collected no test (not a catch)
    failed = next((ln for ln in tail.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")), tail.splitlines()[-1] if tail else "")
    return {"id": m.id, "desc": m.desc, "file": m.file, "tests": " ".join(m.tests), "caught": caught, "returncode": rc, "first_failure": failed[:200], "seconds": round(time.time() - t0, 1)}


def merge(parts: list[Path], out: Path) -> int:
    """Join the result files of parallel runs: every mutant of MUTANTS exactly once, in the order of the list; exit 0 iff all are caught."""
    by_id: dict = {}
    fps, dup = set(), []
    for p in parts:
        s = json.loads(Path(p).read_text())
        fps.add(s.get("fingerprint"))
        for r in s["mutants"]:
            if r["id"] in by_id:
                dup.append(r["id"])
            by_id[r["id"]] = r
    ids = [m.id for m in MUTANTS]
    missing = [i for i in ids if i not in by_id]
    unknown = [i for i in by_id if i not in set(ids)]
    state = {"fingerprint": sorted(fps, key=str)[0] if len(fps) == 1 else sorted(map(str, fps)), "parts": [str(p) for p in parts], "duplicates": dup, "missing": missing, "unknown": unknown,
             "seconds_total": round(sum(r["seconds"] for r in by_id.values()), 1), "mutants": [by_id[i] for i in ids if i in by_id]}
    summarise(state)
    state["complete"] = bool(not missing and not unknown and not dup and len(fps) == 1)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(state, indent=1))
    ok = bool(state["complete"] and state["n_caught"] == len(ids))
    print(f"{state['n_caught']} of {len(ids)} mutants caught; missed {state['missed']}; undecided {state['undecided']}; missing {missing}; duplicates {dup}; unknown {unknown}; one source text: {len(fps) == 1} -> {out}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/s3dfit/checks/mutants_s3f.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only check that every old text occurs in its file")
    ap.add_argument("--timeout", type=int, default=14400, help="seconds per test selection (a selection that exceeds it is undecided)")
    ap.add_argument("--merge", nargs="+", type=Path, default=None, help="result files of parallel runs to join into --out")
    a = ap.parse_args(argv)
    if a.merge:
        return merge(a.merge, a.out)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    if a.check:
        bad = [m.id for m in todo if (REPO / m.file).read_text().count(m.old) < m.nth]
        print(f"{len(todo) - len(bad)} of {len(todo)} old texts found" + (f"; MISSING: {bad}" if bad else ""))
        return 1 if bad else 0
    state = load_state(a.out, fingerprint())
    done = {r["id"]: r for r in state["mutants"]}
    for m in todo:
        if done.get(m.id, {}).get("caught") is not None:
            print(f"SKIP {m.id}: decided in an earlier run on the same source text", flush=True)
            continue
        key = " ".join(m.tests)
        if state["baselines"].get(key) != "pass":                                                # the unmutated selection must pass
            tmp = Path(tempfile.mkdtemp(prefix="s3f_mut_"))
            try:
                copy_tree(tmp)
                rc, tail = try_tests(tmp, m.tests, a.timeout)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            state["baselines"][key] = "pass" if rc == 0 else ("timeout" if rc is None else "FAIL")
            print(f"baseline [{key}]: {state['baselines'][key]}", flush=True)
            if rc != 0:
                print(tail, flush=True)
        if state["baselines"][key] != "pass":                                                    # its mutants cannot be judged; the others go on
            done[m.id] = {"id": m.id, "desc": m.desc, "file": m.file, "tests": key, "caught": None, "returncode": None, "first_failure": f"baseline {state['baselines'][key]}", "seconds": 0.0}
        else:
            done[m.id] = run_mutant(m, a.timeout)
            r = done[m.id]
            print(f"{'CAUGHT ' if r['caught'] else 'UNDECIDED ' if r['caught'] is None else 'MISSED '} {m.id}: {r['first_failure'][:140]}", flush=True)
        state["mutants"] = [done[k] for k in done]
        save(state, a.out)
    state["mutants"] = [done[k] for k in done]
    save(state, a.out)
    mine = [done[m.id] for m in todo]
    n_ok = sum(1 for r in mine if r["caught"] is True)
    print(f"{n_ok} of {len(todo)} mutants caught; missed {[r['id'] for r in mine if r['caught'] is False]}; undecided {[r['id'] for r in mine if r['caught'] is None]} -> {a.out}")
    return 0 if n_ok == len(todo) else 1


if __name__ == "__main__":
    raise SystemExit(main())
