"""s3dfit_mutants_fit: deliberate-defect run on pipeline/eval/s3dfit_fit.py (docs/S3D_FIT_METHODS.md 3.5).

    PYTHONPATH=pipeline python3 -m tools.s3dfit_mutants_fit [--out results/s3dfit/checks/mutants_fit.json] [--only ID,ID] [--workers N]

For every mutant a copy of `pipeline/` is made in a temporary directory (the working tree is never touched), ONE exact source replacement is applied to the copy (the old text must occur; `nth` picks the
occurrence) and the fit tests (`pipeline/tests/test_s3dfit_fit.py`, `pytest -x`) are run on the copy.  A mutant is CAUGHT when they fail; the unmutated copy must pass first.  Exit code 0 iff every mutant is caught.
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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FILE = "pipeline/eval/s3dfit_fit.py"
TESTS = ["pipeline/tests/test_s3dfit_fit.py"]


@dataclass
class Mutant:
    id: str
    desc: str
    old: str
    new: str
    nth: int = 1


MUTANTS = [
    Mutant("sdf_sign", "the signed distance is negative outside and positive inside", "phi = (U * sgn).reshape(shp)", "phi = (-U * sgn).reshape(shp)"),
    Mutant("no_free_space_in_the_solver", "the free-space residuals are not in the stacked residual vector", "parts = [self.seen_r(A_, t_, Pin) * sw, self.free_e(A_, t_) * sf]", "parts = [self.seen_r(A_, t_, Pin) * sw]"),
    Mutant("no_free_space_in_the_objective", "the free-space term is missing from the objective that ranks the starts", "return j_seen + self.lam * j_free + self.lam_sil * j_sil + j_prior, j_seen, j_free, j_sil, j_prior", "return j_seen + self.lam_sil * j_sil + j_prior, j_seen, j_free, j_sil, j_prior"),
    Mutant("reach_in_mm", "the 4 mm reach written in mm", "REACH_M = 0.004", "REACH_M = 4.0"),
    Mutant("reach_ten_times", "the reach of 4 cm", "REACH_M = 0.004", "REACH_M = 0.04"),
    Mutant("huber_threshold_in_mm", "the Huber threshold in mm against metres", "self.delta, self.tau = huber_k * sg, sg", "self.delta, self.tau = huber_k * sg * 1000.0, sg"),
    Mutant("sigma_floor_in_mm", "the noise floor of 1 mm written as 1", "SIGMA_FLOOR_M = 0.001", "SIGMA_FLOOR_M = 1.0"),
    Mutant("trim_zero", "no trimming by default", "TRIM = 0.15", "TRIM = 0.0"),
    Mutant("trim_keeps_the_worst", "the trimmed set is the worst 85 % instead of the best", "best = np.partition(ar, k - 1)[:k]", "best = np.partition(ar, -k)[-k:]"),
    Mutant("support_lifted", "the shape floats 1 cm above the plane", "return A, th + (-self.d - hmin) * n", "return A, th + (-self.d - hmin + 0.01) * n"),
    Mutant("support_highest_vertex", "the highest vertex is put on the plane", "hmin = float(((self.shape.hull @ A.T) @ n).min())", "hmin = float(((self.shape.hull @ A.T) @ n).max())"),
    Mutant("clip_dropped", "X_M is not clipped", "x = min(max(x_unc, 0.0), clip * v_surv)", "x = x_unc"),
    Mutant("clip_at_one", "X_M is clipped at the whole survivors volume", "X_CLIP = 0.5", "X_CLIP = 1.0"),
    Mutant("far_mask_wrong_side", "the far survivors are those within the reach", "self._cache[key] = (Xs, dist > reach)", "self._cache[key] = (Xs, dist < reach)"),
    Mutant("v_tight_complement", "V_tight is the survivors outside the shape", '"v_tight_ml": float(inside.sum() * vox3)', '"v_tight_ml": float((~inside).sum() * vox3)'),
    Mutant("v_close_sign", "V_close adds X_M", '"v_close_ml": float(v_base_ml - x)', '"v_close_ml": float(v_base_ml + x)'),
    Mutant("v_mesh_without_the_plane_clip", "V_mesh is the whole shape volume", '"v_mesh_ml": v_full * float((h >= 0.0).mean())', '"v_mesh_ml": v_full'),
    Mutant("v_sil_outside", "V_sil counts the grid F outside the shape", "out[\"v_sil_ml\"] = float((shape.lookup((Xf - t_c) @ Ai.T) < 0.0).sum() * vf * 1e6)", "out[\"v_sil_ml\"] = float((shape.lookup((Xf - t_c) @ Ai.T) >= 0.0).sum() * vf * 1e6)"),
    Mutant("no_half_voxel_in_the_distance_to_C", "the distance into the seen-empty region is measured from the voxel centre", "self.scan.dist_to_C(X) - 0.5 * self.scan.vox - self.tau", "self.scan.dist_to_C(X) - self.tau"),
    Mutant("silhouette_deepest_instead_of_nearest", "the ray's distance is taken at the deepest sample", "k = phi.argmin(1)", "k = phi.argmax(1)"),
    Mutant("silhouette_no_parabola", "the minimum along the ray is the coarse sample minimum", "pm = np.where(ok, b - (c - a) ** 2 / (8.0 * np.where(ok, curv, 1.0)), phi[ar, k])", "pm = phi[ar, k]"),
    Mutant("iou_is_one", "the IoU divides the union by itself", 'out.append((S & M).sum() / union if union else float("nan"))', 'out.append((S | M).sum() / union if union else float("nan"))'),
    Mutant("no_gradient_normalisation", "the metric of an anisotropic placement uses the raw gradient", "g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)", "g = g * 1.0"),
    Mutant("guard_ignored", "the scale guard is not applied to the bounds", "lb[0], ub[0] = float(np.log(self.guard[0] * self.s0 / ref.s)), float(np.log(self.guard[1] * self.s0 / ref.s))", "pass"),
    Mutant("e0_scales_about_the_origin", "E0 scales the placement about the origin, not about the mean of the samples", "pl = Placement(s_ext * start.A, s_ext * (start.t - c) + c)", "pl = Placement(s_ext * start.A, start.t)"),
    Mutant("e0i_forgets_the_icp_shift", "E0i's placement drops the rotation of the ICP from the translation", "pl = Placement(Ri @ E0.A, Ri @ E0.t + ti)", "pl = Placement(Ri @ E0.A, E0.t + ti)"),
    Mutant("dnh_ignores_s_sil", "the do-no-harm rule has no S_sil condition (stage 1d: S_sil entered the rule, section 5)", "return bool(s_sil is not None and np.isfinite(s_sil) and s_sil < min_s_sil)", "return False"),
    Mutant("dnh_s_sil_wrong_side", "the do-no-harm rule falls back when S_sil is ABOVE its threshold", "return bool(s_sil is not None and np.isfinite(s_sil) and s_sil < min_s_sil)", "return bool(s_sil is not None and np.isfinite(s_sil) and s_sil > min_s_sil)"),
    Mutant("dnh_residual_wrong_side", "the do-no-harm rule falls back when the residual is BELOW its threshold", "or res_med_mm > max_res_mm or frac_out > max_out:", "or res_med_mm < max_res_mm or frac_out > max_out:"),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    os.symlink(REPO / "docs", dst / "docs")
    if (REPO / ".git").exists():
        os.symlink(REPO / ".git", dst / ".git")


def run_tests(root: Path, timeout: int = 1800) -> tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    p = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *TESTS], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    return p.returncode, "\n".join((p.stdout + p.stderr).strip().splitlines()[-6:])


def one(m: Mutant) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="s3dfit_mut_"))
    t0 = time.time()
    try:
        copy_tree(tmp)
        f = tmp / FILE
        src = f.read_text()
        if src.count(m.old) < m.nth:
            raise RuntimeError(f"mutant {m.id}: the old text occurs {src.count(m.old)} times, nth = {m.nth}")
        parts = src.split(m.old)
        f.write_text(m.old.join(parts[:m.nth]) + m.new + m.old.join(parts[m.nth:]))
        rc, tail = run_tests(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = next((ln for ln in tail.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")), tail.splitlines()[-1] if tail else "")
    caught = rc != 0 and rc != 5
    print(f"{'CAUGHT' if caught else 'MISSED'} {m.id}: {failed[:150]}", flush=True)
    return {"id": m.id, "desc": m.desc, "caught": bool(caught), "returncode": rc, "first_failure": failed[:200], "seconds": round(time.time() - t0, 1)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/s3dfit/checks/mutants_fit.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    tmp = Path(tempfile.mkdtemp(prefix="s3dfit_base_"))
    try:
        copy_tree(tmp)
        rc, tail = run_tests(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("baseline:", "pass" if rc == 0 else "FAIL", flush=True)
    if rc != 0:
        print(tail)
        return 2
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, todo))
    out = {"file": FILE, "tests": TESTS, "total": len(res), "caught": sum(r["caught"] for r in res), "mutants": res, "date": time.strftime("%Y-%m-%d %H:%M CST")}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"caught {out['caught']} / {out['total']}")
    return 0 if out["caught"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
