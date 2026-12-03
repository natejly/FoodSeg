"""Pose error of the exported (ARKit-sim) camera poses, before / after the pipeline's own refinement, and how it relates to volume error.

    python -m eval.posefix_poseerr refit    --list LIST --dump DUMP --out ROOT [--shard i --nshards n]      (cluster CPU: re-run only the pose_refine step of run_meal)
    python -m eval.posefix_poseerr cf       --list LIST --dump DUMP --out ROOT --variant V [--shard ..]      (cluster CPU: run_meal with refinement OFF on modified poses)
    python -m eval.posefix_poseerr analyze  --scans DIR --list LIST --runs ROOT_OF_RUN_JSONS --gtinfo F --refit DIR [--cf ROOT] --out DIR [--boot N]

Conventions.  E = exported poses (frames.jsonl `transform`, camera-to-world, ARKit frame), G = GT poses (eval.sam3d_synth_drift.gt_poses; E_i = A D_i A^-1 G_i with the simulator's
drift D_i and A = gt.json world_to_arkit).  Error of a pose set P against G, three alignments:
  raw      frame-0 anchored as exported (the simulator keeps D_0 = I)
  rigid    Umeyama (no scale) over camera centres, the same rigid motion applied to the rotations  (primary: volume is invariant to a global rigid motion of all poses)
  rotonly  global rotation from the chordal mean of G_i E_i^T (orientations only), centres rotated by it and centroid-matched
Components.  (1) model-free: per-step residual of camera-centre motion against GT motion; steps above a robust threshold are "jumps" (detect_jumps; scored against the simulator's
recorded jumps).  (2) oracle replay of the simulator noise (decompose_drift, instrumented copy of synth.lidar.perturb_poses, checked equal in tests): rotation drift R_d, smooth translation
drift, jumps; counterfactual pose sets for the volume driver (variant_poses).
Volume side reuses eval.volseg_score loaders and honest_metric strict per-item APE.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])
VARIANTS = ("exp", "gtrot", "gttrans", "nojump", "jumponly", "rotonly", "smoothonly")


# ------------------------------------------------------------------ geometry
def rot_angle_deg(Ra: np.ndarray, Rb: np.ndarray) -> np.ndarray:
    """Angle of Ra^T Rb for stacks (n,3,3)."""
    M = np.einsum("nji,njk->nik", Ra, Rb)
    c = (np.trace(M, axis1=1, axis2=2) - 1) / 2
    sn = 0.5 * np.linalg.norm(np.stack([M[:, 2, 1] - M[:, 1, 2], M[:, 0, 2] - M[:, 2, 0], M[:, 1, 0] - M[:, 0, 1]], 1), axis=1)
    return np.degrees(np.arctan2(sn, c))          # atan2 form: accurate near 0 (arccos loses ~1e-6 deg there)


def umeyama(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rigid (R, t) minimising |R a + t - b| over rows of a, b (n,3); no scale."""
    ma, mb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
    S = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
    R = vt.T @ S @ u.T
    return R, mb - R @ ma


def chordal_rotation(RE: np.ndarray, RG: np.ndarray) -> np.ndarray:
    """Global R minimising sum |R RE_i - RG_i|_F (orientations only)."""
    M = np.einsum("nij,nkj->ik", RG, RE)
    u, _, vt = np.linalg.svd(M)
    return u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt


def aligned_error(P: np.ndarray, G: np.ndarray, mode: str = "rigid") -> dict:
    """Per-frame translation error (mm), rotation error (deg), and the residual vectors (m) of P (n,4,4) against G."""
    P, G = np.asarray(P, float), np.asarray(G, float)
    a, b = P[:, :3, 3], G[:, :3, 3]
    RP, RG = P[:, :3, :3], G[:, :3, :3]
    if mode == "raw":
        R, c = np.eye(3), np.zeros(3)
        res = a - b
    elif mode == "rigid":
        R, t = umeyama(a, b)
        res = a @ R.T + t - b
    elif mode == "rotonly":
        R = chordal_rotation(RP, RG)
        res = (a - a.mean(0)) @ R.T + b.mean(0) - b
    else:
        raise ValueError(mode)
    rot = rot_angle_deg(np.einsum("ij,njk->nik", R, RP), RG)
    return {"t_mm": np.linalg.norm(res, axis=1) * 1e3, "r_deg": rot, "res": res}


def drift_stats(err: dict, gt_c: np.ndarray) -> dict:
    """Drift along the orbit from the residual vectors: slope (mm/frame), first-vs-last (mean of 3 frames), loop-closure gap of the residual, orbit closure of the GT path."""
    t, res = err["t_mm"], err["res"]
    n = len(t)
    k = min(3, max(1, n // 4))
    idx = np.arange(n)
    slope = float(np.polyfit(idx, t, 1)[0]) if n > 2 else 0.0
    gap_gt = float(np.linalg.norm(gt_c[-1] - gt_c[0]))
    diam = float(np.linalg.norm(gt_c - gt_c.mean(0), axis=1).max() * 2) or 1.0
    return {"slope_mm_per_frame": slope, "first_mm": float(t[:k].mean()), "last_mm": float(t[-k:].mean()), "last_minus_first_mm": float(t[-k:].mean() - t[:k].mean()),
            "end_err_mm": float(t[-1]), "loop_gap_mm": float(np.linalg.norm(res[-1] - res[0]) * 1e3), "gt_gap_over_diam": gap_gt / diam, "orbit_closes": bool(gap_gt / diam < 0.15)}


def detect_jumps(E: np.ndarray, G: np.ndarray, k_mad: float = 2.0, floor_mm: float = 4.0, half_win: int = 2) -> dict:
    """Step outliers of E's camera-centre motion against GT's: r_i = (E_i - E_{i-1}) - (G_i - G_{i-1}), minus the median of the neighbouring steps (+-half_win, removes the smooth
    drift velocity, which is autocorrelated while jumps are isolated); jump where |.| > max(floor, median + k 1.4826 MAD).  k and floor were picked by pooled F1 against the
    simulator's recorded jumps on the 25 DEV scenes (k 2..5, floor 2..4): detection is inherently soft (smooth steps reach 3-5 mm, jumps are 5-10 mm), see the precision / recall in the report."""
    E, G = np.asarray(E, float), np.asarray(G, float)
    r = np.diff(E[:, :3, 3], axis=0) - np.diff(G[:, :3, 3], axis=0)
    n = len(r)
    sm = np.zeros_like(r)
    for i in range(n):
        nb = [j for j in range(max(0, i - half_win), min(n, i + half_win + 1)) if j != i]
        sm[i] = np.median(r[nb], axis=0) if nb else 0.0
    m = np.linalg.norm(r - sm, axis=1) * 1e3
    med = float(np.median(m))
    thr = max(floor_mm, med + k_mad * 1.4826 * float(np.median(np.abs(m - med))))
    idx = np.flatnonzero(m > thr) + 1                          # frame index at which the step lands
    return {"idx": idx.tolist(), "mag_mm": m[m > thr].tolist(), "thr_mm": thr, "step_mm": (np.linalg.norm(r, axis=1) * 1e3).tolist()}


def score_jumps(det_idx: list[int], true_idx: list[int]) -> dict:
    d, t = set(det_idx), set(true_idx)
    tp = len(d & t)
    return {"tp": tp, "fp": len(d - t), "fn": len(t - d), "precision": tp / len(d) if d else float("nan"), "recall": tp / len(t) if t else float("nan")}


# ------------------------------------------------------------------ simulator replay (oracle decomposition)
def decompose_drift(n: int, rng: np.random.Generator, params) -> dict:
    """Instrumented copy of synth.lidar.perturb_poses on identity poses: per-frame R_d, t_d (full), the cumulative jump translation, and the jump events (frame index, magnitude m)."""
    from pipeline.synth.lidar import _rodrigues
    R_d, t_d = np.eye(3), np.zeros(3)
    v_t, v_r = np.zeros(3), np.zeros(3)
    m = params.momentum
    Rs, ts, jc, events = [], [], [], []
    cum = np.zeros(3)
    for i in range(n):
        if i > 0:
            s = np.sqrt(1 - m * m)
            v_t = m * v_t + s * rng.normal(0, params.trans_step_m / np.sqrt(3), 3)
            v_r = m * v_r + s * rng.normal(0, np.deg2rad(params.rot_step_deg) / np.sqrt(3), 3)
            t_d = t_d + v_t
            R_d = _rodrigues(v_r) @ R_d
            if rng.random() < params.jump_p:
                d = rng.normal(size=3)
                step = d / np.linalg.norm(d) * rng.uniform(*params.jump_m)
                t_d = t_d + step
                cum = cum + step
                events.append((i, float(np.linalg.norm(step))))
        Rs.append(R_d.copy()); ts.append(t_d.copy()); jc.append(cum.copy())
    return {"R": np.array(Rs), "t": np.array(ts), "jump_cum": np.array(jc), "events": events}


def scene_drift(sd: Path, n: int) -> tuple[dict, np.ndarray]:
    """Drift components of a scan (spec frame) and A = world_to_arkit (4x4)."""
    from pipeline.synth.lidar import PoseNoiseParams
    g = json.loads((sd / "gt.json").read_text())
    pn = dict(g["pose_noise"]); pn["jump_m"] = tuple(pn["jump_m"])
    scene_idx = int(g["scene_id"].lstrip("s") or 0)
    comp = decompose_drift(n, np.random.default_rng([g["provenance"]["seed"], scene_idx, 7]), PoseNoiseParams(**pn))
    return comp, np.array(g["world_to_arkit"])


def _D(R: np.ndarray, t: np.ndarray) -> np.ndarray:
    D = np.tile(np.eye(4), (len(R), 1, 1))
    D[:, :3, :3], D[:, :3, 3] = R, t
    return D


def variant_poses(E: np.ndarray, G: np.ndarray, comp: dict, A: np.ndarray, variant: str) -> np.ndarray:
    """Counterfactual pose set built from the exported poses E and GT G.
    exp E itself; gtrot GT rotation, exported centres; gttrans GT centres, exported rotation (gtrot / gttrans are HYBRIDS: the rotation drift also displaces the centres, so the
    kept part is inconsistent with the replaced part); the consistent ones are drift-only sets E_i = A D' A^-1 G_i with D' = nojump (rotation + smooth translation), jumponly (jump
    translations only), rotonly (rotation drift only, centres displaced only through it), smoothonly (smooth translation drift only); gt G."""
    E, G = np.asarray(E, float), np.asarray(G, float)
    if variant == "exp":
        return E.copy()
    if variant == "gt":
        return G.copy()
    if variant == "gtrot":
        out = E.copy(); out[:, :3, :3] = G[:, :3, :3]; return out
    if variant == "gttrans":
        out = E.copy(); out[:, :3, 3] = G[:, :3, 3]; return out
    Ai = np.linalg.inv(A)
    if variant == "nojump":
        D = _D(comp["R"], comp["t"] - comp["jump_cum"])
    elif variant == "jumponly":
        D = _D(np.tile(np.eye(3), (len(G), 1, 1)), comp["jump_cum"])
    elif variant == "rotonly":
        D = _D(comp["R"], np.zeros_like(comp["t"]))
    elif variant == "smoothonly":
        D = _D(np.tile(np.eye(3), (len(G), 1, 1)), comp["t"] - comp["jump_cum"])
    else:
        raise ValueError(variant)
    return np.einsum("ij,njk,kl,nlm->nim", A, D, Ai, G)


def exported_from_drift(G: np.ndarray, comp: dict, A: np.ndarray) -> np.ndarray:
    """E_i = A D_i A^-1 G_i with the full drift (inverse of synth.sam3d_synth_drift.gt_poses)."""
    return np.einsum("ij,njk,kl,nlm->nim", A, _D(comp["R"], comp["t"]), np.linalg.inv(A), np.asarray(G, float))


# ------------------------------------------------------------------ per-scene analysis
def load_scene(sd: Path) -> dict:
    from eval.sam3d_synth_drift import gt_poses, load_rows
    rows = load_rows(sd)
    E = np.array([r["transform"] for r in rows], float)
    G = np.array(gt_poses(sd, rows), float)
    return {"rows": rows, "E": E, "G": G}


def summarize(P: np.ndarray, G: np.ndarray) -> dict:
    """Per-scene summary of one pose set: median / mean / p90 / max of per-frame errors for the three alignments, drift, jump detection."""
    out: dict = {}
    for mode in ("raw", "rigid", "rotonly"):
        e = aligned_error(P, G, mode)
        for key, nm in (("t_mm", "t"), ("r_deg", "r")):
            v = e[key]
            out[f"{mode}_{nm}_med"], out[f"{mode}_{nm}_mean"] = float(np.median(v)), float(v.mean())
            out[f"{mode}_{nm}_p90"], out[f"{mode}_{nm}_max"] = float(np.percentile(v, 90)), float(v.max())
        if mode == "rigid":
            out.update({f"rigid_{k}": v for k, v in drift_stats(e, G[:, :3, 3]).items()})
            out["rigid_t_by_frame"], out["rigid_r_by_frame"] = e["t_mm"].tolist(), e["r_deg"].tolist()
    det = detect_jumps(P, G)
    out.update(n_jumps=len(det["idx"]), jump_total_mm=float(sum(det["mag_mm"])), jump_max_mm=float(max(det["mag_mm"], default=0.0)), jump_thr_mm=det["thr_mm"], jump_idx=det["idx"],
               step_resid_med_mm=float(np.median(det["step_mm"])), step_resid_p90_mm=float(np.percentile(det["step_mm"], 90)))
    return out


def oracle_components(E: np.ndarray, G: np.ndarray, comp: dict, A: np.ndarray) -> dict:
    """Rigid-aligned error of the drift components alone (rotation drift, smooth translation drift, jumps) plus the jump-detection score on the exported poses."""
    out = {}
    for v in ("rotonly", "smoothonly", "jumponly"):
        e = aligned_error(variant_poses(E, G, comp, A, v), G, "rigid")
        out[f"comp_{v}_t_med"], out[f"comp_{v}_t_rms"] = float(np.median(e["t_mm"])), float(np.sqrt((e["t_mm"] ** 2).mean()))
        out[f"comp_{v}_r_med"] = float(np.median(e["r_deg"]))
    det = detect_jumps(E, G)
    tj = [i for i, _ in comp["events"]]
    out.update(true_jumps=len(tj), true_jump_total_mm=float(sum(m for _, m in comp["events"]) * 1e3), **{f"jumpdet_{k}": v for k, v in score_jumps(det["idx"], tj).items()})
    out["recon_err_mm"] = float(np.abs(exported_from_drift(G, comp, A) - E).max() * 1e3)        # replay sanity: should be ~0
    return out


# ------------------------------------------------------------------ statistics
def boot_median(per_scene: np.ndarray, B: int = 5000, seed: int = 0) -> tuple[float, float, float, int]:
    x = np.asarray(per_scene, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = np.median(x[rng.integers(0, len(x), (B, len(x)))], axis=1)
    return float(np.median(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), len(x)


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    from scipy.stats import rankdata
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return float("nan")
    rx, ry = rankdata(x), rankdata(y)
    if np.ptp(rx) == 0 or np.ptp(ry) == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def clustered_spearman(x: dict[str, np.ndarray], y: dict[str, np.ndarray], B: int = 5000, seed: int = 0) -> tuple[float, float, float, int, int]:
    """Spearman of pooled (x, y) rows; x[s], y[s] are aligned arrays per scene (a scene-level feature is repeated per item). CI: bootstrap over scenes. -> rho, lo, hi, n rows, n scenes."""
    sc = [s for s in x if s in y and len(x[s]) == len(y[s]) and len(x[s])]
    X = [np.asarray(x[s], float) for s in sc]
    Y = [np.asarray(y[s], float) for s in sc]
    rho = spearman(np.concatenate(X), np.concatenate(Y))
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        r = spearman(np.concatenate([X[i] for i in ix]), np.concatenate([Y[i] for i in ix]))
        if np.isfinite(r):
            d.append(r)
    lo, hi = (np.percentile(d, [2.5, 97.5]) if d else (float("nan"),) * 2)
    return rho, float(lo), float(hi), int(sum(len(a) for a in X)), len(sc)


def paired_median_diff(a: dict[str, np.ndarray], b: dict[str, np.ndarray], B: int = 5000, seed: int = 0) -> tuple[float, float, float, int]:
    from eval.volseg_score import paired
    sc = [s for s in a if s in b]
    return paired(a, b, sc, B, seed)


def fmt(t, d=2) -> str:
    return "n/a" if not t or t[-1] == 0 or not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


# ------------------------------------------------------------------ cluster steps (need the pipeline env)
def _read_list(path: Path, shard: int, nshards: int) -> list[tuple[str, Path]]:
    return [(a, Path(b)) for a, b in (ln.split("\t") for ln in path.read_text().splitlines() if ln.strip())][shard::nshards]


class _Stop(Exception):
    pass


def refit_one(sd: Path, sset: str, root: Path, dump: Path) -> dict:
    """Re-run run_meal of rung B (SAM replay, shipped defaults) up to and including pose_refine; capture the poses and info, abort before fusion."""
    from eval import volseg_run as VR
    from foodscan.run_meal import run
    import foodscan.pose_refine as PR
    cl = root / "work" / "refit" / f"{sset}_{sd.name}"
    VR.setup(sd, cl, "B")
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    box: dict = {}
    orig = PR.pose_refine

    def cap(scan, **kw):
        t = time.time()
        out, info = orig(scan, **kw)
        box.update(out=out, info=info, secs=time.time() - t, idx=[f.index for f in scan.frames], kw={k: str(v)[:60] for k, v in kw.items() if k != "masks"}, has_masks="masks" in kw)
        raise _Stop

    PR.pose_refine = cap
    try:
        run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", segment=True, sam_replay=dump / sset / f"{sd.name}.npz", volume="auto", **VR.SEG_KW)
    except _Stop:
        pass
    finally:
        PR.pose_refine = orig
    import shutil
    shutil.rmtree(cl, ignore_errors=True)
    if "out" not in box:
        raise RuntimeError("pose_refine was never called")
    inv = np.linalg.inv(ARKIT_TO_CV)
    refined = np.array([box["out"][i] @ inv for i in box["idx"]])
    return {"refined": refined, "idx": np.array(box["idx"]), "info": box["info"], "secs": box["secs"], "kw": box["kw"], "has_masks": box["has_masks"]}


def cmd_refit(a) -> None:
    out = a.out / "refit"
    out.mkdir(parents=True, exist_ok=True)
    for sset, sd in _read_list(a.list, a.shard, a.nshards):
        f = out / f"{sd.name}.npz"
        if f.exists():
            continue
        try:
            r = refit_one(sd, sset, a.out, a.dump)
            np.savez_compressed(f.with_suffix(".tmp.npz"), refined=r["refined"], idx=r["idx"], info=np.array(json.dumps(r["info"], default=float)), secs=r["secs"],
                                kw=np.array(json.dumps(r["kw"])), has_masks=r["has_masks"])
            os.replace(f.with_suffix(".tmp.npz"), f)
            print(sset, sd.name, "refit", r["info"].get("mode"), f"{r['secs']:.0f}s", flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            print(sset, sd.name, "ERROR", repr(e), traceback.format_exc()[-800:], flush=True)


def cmd_cf(a) -> None:
    """volseg_run machinery (rung B, SAM replay) with pose refinement OFF on counterfactual poses: volseg_run.setup is wrapped to rewrite frames.jsonl of the work copy."""
    from eval import volseg_run as VR
    from eval.sam3d_synth_drift import load_rows, write_frames
    setup0 = VR.setup
    variant = a.variant

    def setup(sd, cl, rung):
        setup0(sd, cl, rung)
        sc = load_scene(sd)
        comp, A = scene_drift(sd, len(sc["E"]))
        write_frames(cl, load_rows(cl), variant_poses(sc["E"], sc["G"], comp, A, variant))

    VR.setup = setup
    argv = ["--list", str(a.list), "--out", str(a.out / "cf"), "--rungs", "B", "--masks", "sam", "--dump", str(a.dump), "--tag", f"cf_{variant}", "--kw", '{"pose_refine": false}',
            "--shard", str(a.shard), "--nshards", str(a.nshards)]
    VR.main(argv)


# ------------------------------------------------------------------ analysis
def cmd_analyze(a) -> None:
    from eval import volseg_score as VS
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip())]
    a.out.mkdir(parents=True, exist_ok=True)
    gtinfo = json.loads(a.gtinfo.read_text())
    rows, per_frame = [], {}
    for sset, sc in scenes:
        sd = a.scans / sc
        s = load_scene(sd)
        E, G = s["E"], s["G"]
        comp, A = scene_drift(sd, len(E))
        exp = summarize(E, G)
        r = {"scene": sc, "set": sset, "n_frames": len(E), **{f"exp_{k}": v for k, v in exp.items()}}
        r.update({f"exp_{k}": v for k, v in oracle_components(E, G, comp, A).items()})
        rf = a.refit / f"{sc}.npz"
        info = {}
        if rf.exists():
            z = np.load(rf, allow_pickle=False)
            info = json.loads(str(z["info"]))
            Pr = z["refined"]
            if len(Pr) == len(E):
                ref = summarize(Pr, G)
                r.update({f"ref_{k}": v for k, v in ref.items()})
                r["refine_mode"], r["refine_accepted"] = info.get("mode"), info.get("mode") == "refine"
                r["refine_secs"] = float(z["secs"])
                r["refine_has_masks"] = bool(z["has_masks"])
                Pu = Pr if r["refine_accepted"] else E            # what the shipped pipeline used
                r.update({f"used_{k}": v for k, v in summarize(Pu, G).items()})
        # consistency with the stored rung-B run (same gate decision, same numbers)
        jb = a.runs / "sam_B" / f"{sc}.json"
        if jb.exists():
            ri = (json.loads(jb.read_text())["support"].get("pose_correct") or {}).get("refine") or {}
            r["stored_mode"], r["stored_gain_obj"], r["stored_move_rel_mm_med"] = ri.get("mode"), ri.get("gain_obj"), ri.get("move_rel_mm_med")
            r["refit_gain_obj"], r["refit_move_rel_mm_med"] = info.get("gain_obj"), info.get("move_rel_mm_med")
        rows.append(r)
        per_frame[sc] = {k: v for k, v in r.items() if k.endswith("_by_frame")}
    # ---- aggregate pose error, before / after (median over scenes with scene-bootstrap CI)
    B = a.boot
    agg = {}
    conds = [("exported", "exp"), ("refined (all scenes; refused = exported)", "used")]
    for label, p in conds:
        if not any(f"{p}_rigid_t_med" in r for r in rows):
            continue
        sub = [r for r in rows if f"{p}_rigid_t_med" in r]
        agg[label] = {"n_scenes": len(sub)}
        for m in ("raw", "rigid", "rotonly"):
            for q in ("t", "r"):
                for st in ("med", "p90", "max"):
                    agg[label][f"{m}_{q}_{st}"] = boot_median(np.array([r[f"{p}_{m}_{q}_{st}"] for r in sub]), B)
        for k in ("rigid_slope_mm_per_frame", "rigid_first_mm", "rigid_last_mm", "rigid_last_minus_first_mm", "rigid_loop_gap_mm", "rigid_end_err_mm", "n_jumps", "jump_total_mm", "jump_max_mm"):
            agg[label][k] = boot_median(np.array([r[f"{p}_{k}"] for r in sub]), B)
    acc = [r for r in rows if r.get("refine_accepted")]
    agg["refined (accepted scenes only)"] = {"n_scenes": len(acc)}
    for m in ("raw", "rigid", "rotonly"):
        for q in ("t", "r"):
            agg["refined (accepted scenes only)"][f"{m}_{q}_med"] = boot_median(np.array([r[f"ref_{m}_{q}_med"] for r in acc]), B)
            agg["refined (accepted scenes only)"][f"{m}_{q}_med_exported_same_scenes"] = boot_median(np.array([r[f"exp_{m}_{q}_med"] for r in acc]), B)
    # paired change of per-scene median error (rigid) refined - exported
    ch = {}
    for q in ("t", "r"):
        sub = [r for r in rows if f"used_rigid_{q}_med" in r]
        d = np.array([r[f"used_rigid_{q}_med"] - r[f"exp_rigid_{q}_med"] for r in sub])
        ch[f"rigid_{q}_med_change"] = boot_median(d, B)
        ch[f"rigid_{q}_med_frac_scenes_improved"] = float((d < 0).mean()) if len(d) else float("nan")
    agg["paired_change_refined_minus_exported"] = ch
    agg["oracle_components_exported"] = {k: boot_median(np.array([r[f"exp_{k}"] for r in rows]), B) for k in
                                         ("comp_rotonly_t_med", "comp_rotonly_r_med", "comp_smoothonly_t_med", "comp_smoothonly_r_med", "comp_jumponly_t_med", "comp_jumponly_r_med", "true_jumps",
                                          "true_jump_total_mm", "jumpdet_precision", "jumpdet_recall", "recon_err_mm")}
    agg["jumpdet_pooled"] = {k: int(sum(r[f"exp_jumpdet_{k}"] for r in rows)) for k in ("tp", "fp", "fn")}
    agg["orbit_closes_scenes"] = int(sum(bool(r["exp_rigid_orbit_closes"]) for r in rows))

    # ---- volume side
    def arm(tag_dir, rung="B"):
        # load_arm reads runs/TAG/RUNG/<set>/<scene>.json; our local copies are flat dirs, so build the arm from a tiny adapter
        out = {"scenes": {}, "errors": [], "missing": []}
        for sset, sc in scenes:
            f = a.runs / tag_dir / f"{sc}.json"
            if not f.exists():
                out["missing"].append(sc); continue
            j = json.loads(f.read_text())
            if "error" in j or not j.get("gt_match"):
                out["errors"].append(sc); continue
            out["scenes"][sc] = VS.scene_arm(j, f"{sset}:{sc}", "raw", "none", gtinfo[f"{sset}:{sc}"], None)
        return out

    arms = {"B": arm("sam_B"), "noref": arm("sam_noref_B"), "GT": arm("sam_P")}
    for v in VARIANTS:
        d = a.cf / f"cf_{v}" / "B" / "segbench" if a.cf else None
        if d is not None and d.exists():
            arms[f"cf_{v}"] = arm_flat(d, scenes, gtinfo, VS)
    item = {k: VS.units(v, "item") for k, v in arms.items()}
    scan_ = {k: VS.units(v, "scan") for k, v in arms.items()}
    vol = {"n_items": {k: int(sum(len(x) for x in item[k].values())) for k in item},
           "item_ape_median": {k: VS.boot_stat(item[k], list(item[k]), B)[:3] for k in item},
           "scan_ape_median": {k: VS.boot_stat(scan_[k], list(scan_[k]), B)[:3] for k in scan_}}
    base = "noref"
    vol["paired_vs_noref"] = {k: paired_median_diff(item[k], item[base], B) for k in item if k != base}
    vol["paired_vs_B"] = {k: paired_median_diff(item[k], item["B"], B) for k in item if k != "B"}
    vol["runtime_s_median"] = {k: float(np.median([json.loads((_flat(a, k, sc)).read_text())["seconds"] for _, sc in scenes if _flat(a, k, sc).exists()] or [float("nan")])) for k in arms}
    agg["volume"] = vol

    # ---- correlations: pose error (used by the run) vs per-item strict APE
    feats_exp = ["rigid_t_med", "rigid_r_med", "rigid_t_p90", "rigid_t_max", "rigid_end_err_mm", "rigid_slope_mm_per_frame", "rigid_loop_gap_mm", "rotonly_r_med", "rotonly_t_med", "raw_t_med",
                 "raw_r_med", "n_jumps", "jump_total_mm", "jump_max_mm", "step_resid_med_mm",
                 "comp_rotonly_t_med", "comp_smoothonly_t_med", "comp_jumponly_t_med", "comp_rotonly_r_med", "true_jump_total_mm"]
    corr = {}
    for cond, pfx, tag in (("noref run vs exported-pose error", "exp", "noref"), ("B run (pipeline refinement) vs poses it used", "used", "B")):
        corr[cond] = {}
        for feat in feats_exp:
            key = f"{pfx}_{feat}"
            if feat.startswith("comp_") or feat == "true_jump_total_mm":
                key = f"exp_{feat}"
            if not all(key in r for r in rows):
                continue
            fv = {r["scene"]: r[key] for r in rows}
            xi = {s: np.full(len(item[tag][s]), fv[s]) for s in item[tag]}
            xs = {s: np.array([fv[s]]) for s in item[tag]}
            sm = {s: np.array([np.median(item[tag][s])]) for s in item[tag] if len(item[tag][s])}
            st = {s: scan_[tag][s] for s in scan_[tag]}
            corr[cond][feat] = {"item_level": clustered_spearman(xi, item[tag], B), "scene_median_item_ape": clustered_spearman(xs, sm, B), "scene_scan_total_ape": clustered_spearman(xs, st, B)}
    agg["spearman"] = corr
    # pose-error change (refinement) vs volume-APE change (B - noref) per scene
    sub = [r for r in rows if "used_rigid_t_med" in r and r["scene"] in item["B"] and r["scene"] in item["noref"]]
    if len(sub) > 3:
        dp = {r["scene"]: np.array([r["used_rigid_t_med"] - r["exp_rigid_t_med"]]) for r in sub}
        dr = {r["scene"]: np.array([r["used_rigid_r_med"] - r["exp_rigid_r_med"]]) for r in sub}
        dv = {r["scene"]: np.array([np.median(item["B"][r["scene"]]) - np.median(item["noref"][r["scene"]])]) for r in sub}
        agg["spearman_change"] = {"d_trans_vs_d_scene_median_ape": clustered_spearman(dp, dv, B), "d_rot_vs_d_scene_median_ape": clustered_spearman(dr, dv, B)}
    (a.out / "posefix_poseerr.json").write_text(json.dumps({"scenes": [{k: v for k, v in r.items() if not k.endswith("_by_frame")} for r in rows], "aggregate": agg}, default=float, indent=1))
    (a.out / "per_frame_errors.json").write_text(json.dumps(per_frame, default=float))
    flat = [{k: v for k, v in r.items() if not k.endswith("_by_frame") and not isinstance(v, list)} for r in rows]
    for r in flat:
        for tag in ("B", "noref", "GT"):
            u = item[tag].get(r["scene"])
            r[f"item_ape_median_{tag}"] = float(np.median(u)) if u is not None and len(u) else float("nan")
            s_ = scan_[tag].get(r["scene"])
            r[f"scan_ape_{tag}"] = float(s_[0]) if s_ is not None and len(s_) else float("nan")
    with open(a.out / "scene_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for r in flat for k in r}, key=lambda k: (k != "scene", k)))
        w.writeheader(); w.writerows(flat)
    with open(a.out / "item_scatter.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scene", "item_rank", "ape_B", "ape_noref", "ape_GTposes", "exp_rigid_t_med_mm", "exp_rigid_r_med_deg", "used_rigid_t_med_mm", "used_rigid_r_med_deg", "n_jumps", "jump_total_mm"])
        for r in rows:
            sc = r["scene"]
            for i in range(len(item["B"].get(sc, []))):
                g = lambda t: float(item[t][sc][i]) if sc in item[t] and i < len(item[t][sc]) else float("nan")      # noqa: E731
                w.writerow([sc, i, g("B"), g("noref"), g("GT"), r["exp_rigid_t_med"], r["exp_rigid_r_med"], r.get("used_rigid_t_med", ""), r.get("used_rigid_r_med", ""), r["exp_n_jumps"], r["exp_jump_total_mm"]])
    (a.out / "report.md").write_text(render_md(agg, rows))
    print((a.out / "report.md").read_text())


def _flat(a, k, sc) -> Path:
    return a.runs / {"B": "sam_B", "noref": "sam_noref_B", "GT": "sam_P"}[k] / f"{sc}.json" if k in ("B", "noref", "GT") else a.cf / k / "B" / "segbench" / f"{sc}.json"


def arm_flat(d: Path, scenes, gtinfo, VS) -> dict:
    out = {"scenes": {}, "errors": [], "missing": []}
    for sset, sc in scenes:
        f = d / f"{sc}.json"
        if not f.exists():
            out["missing"].append(sc); continue
        j = json.loads(f.read_text())
        if "error" in j or not j.get("gt_match"):
            out["errors"].append(sc); continue
        out["scenes"][sc] = VS.scene_arm(j, f"{sset}:{sc}", "raw", "none", gtinfo[f"{sset}:{sc}"], None)
    return out


def render_md(agg: dict, rows: list[dict]) -> str:
    L = ["# Step 1: pose error of the exported poses, before / after the pipeline refinement, and relation to volume error\n",
         f"Scenes: {len(rows)} DEV scenes (c1 list, 79 items). Medians over scenes with 95 % scene-bootstrap CI. Pose error is per-frame, summarised per scene, then median over scenes.\n"]
    L.append("## Pose error (rigid alignment over camera centres unless stated)\n")
    L.append("| quantity | exported | refined (shipped: refused scenes keep exported) | refined, accepted scenes only | exported, same scenes |\n|---|---|---|---|---|")
    e, u, ac = agg.get("exported", {}), agg.get("refined (all scenes; refused = exported)", {}), agg.get("refined (accepted scenes only)", {})
    for m in ("raw", "rigid", "rotonly"):
        for q, un in (("t", "mm"), ("r", "deg")):
            for st in ("med", "p90", "max"):
                k = f"{m}_{q}_{st}"
                L.append(f"| {m} {'translation' if q == 't' else 'rotation'} {st} ({un}) | {fmt(e.get(k))} | {fmt(u.get(k))} | {fmt(ac.get(k)) if st == 'med' else ''} | {fmt(ac.get(k + '_exported_same_scenes')) if st == 'med' else ''} |")
    for k in ("rigid_slope_mm_per_frame", "rigid_first_mm", "rigid_last_mm", "rigid_last_minus_first_mm", "rigid_loop_gap_mm", "n_jumps", "jump_total_mm"):
        L.append(f"| {k} | {fmt(e.get(k))} | {fmt(u.get(k))} | | |")
    L.append(f"\nAccepted by the gate: {sum(bool(r.get('refine_accepted')) for r in rows)} of {len(rows)} scenes. Orbit closes (GT first-last gap < 0.15 of orbit diameter): {agg.get('orbit_closes_scenes')} scenes.\n")
    L.append("Paired change (refined - exported) of the per-scene median error, rigid: " + "; ".join(f"{k} {fmt(v) if isinstance(v, (list, tuple)) else f'{v:.2f}'}" for k, v in agg["paired_change_refined_minus_exported"].items()) + "\n")
    L.append("## Oracle decomposition of the exported error (replay of the simulator noise; component alone, rigid-aligned)\n")
    for k, v in agg["oracle_components_exported"].items():
        L.append(f"* {k}: {fmt(v)}")
    L.append(f"* jump detection pooled (step-outlier rule vs recorded jumps): {agg['jumpdet_pooled']}\n")
    v = agg["volume"]
    L.append("## Volume arms (per-item strict APE %, raw volume)\n\nB = shipped (refinement on); noref = exported poses, refinement off (stored volseg run); GT = GT poses, refinement off (stored); cf_* = rerun of rung B with refinement OFF on counterfactual poses: exp (exported, determinism check), gtrot / gttrans (hybrids, see variant_poses), nojump (rotation + smooth drift only), jumponly, rotonly (rotation drift only), smoothonly (smooth translation drift only).\n\n| arm | items | median item APE | median scan-total APE | vs noref (paired) | vs B (paired) | median seconds/scene |\n|---|---|---|---|---|---|---|")
    for k in v["item_ape_median"]:
        L.append(f"| {k} | {v['n_items'][k]} | {fmt(v['item_ape_median'][k], 1)} | {fmt(v['scan_ape_median'][k], 1)} | {fmt(v['paired_vs_noref'].get(k), 1)} | {fmt(v['paired_vs_B'].get(k), 1)} | {v['runtime_s_median'].get(k, float('nan')):.0f} |")
    L.append("\n## Spearman rank correlation of pose error with volume APE (scene-clustered bootstrap CI)\n")
    for cond, d in agg["spearman"].items():
        L.append(f"### {cond}\n\n| feature | item level (rho [CI], n items/scenes) | scene median item APE (rho [CI], n scenes) | scan-total APE (rho [CI]) |\n|---|---|---|---|")
        for f, t in d.items():
            a_, b_, c_ = t["item_level"], t["scene_median_item_ape"], t["scene_scan_total_ape"]
            L.append(f"| {f} | {fmt(a_[:3])} (n={a_[3]}/{a_[4]}) | {fmt(b_[:3])} (n={b_[4]}) | {fmt(c_[:3])} |")
        L.append("")
    if "spearman_change" in agg:
        L.append("Per-scene change by refinement vs change in scene median item APE (B - noref): " + "; ".join(f"{k} {fmt(t[:3])} (n={t[4]})" for k, t in agg["spearman_change"].items()) + "\n")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("refit", "cf"):
        p = sp.add_parser(name)
        p.add_argument("--list", type=Path, required=True); p.add_argument("--dump", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
        p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1)
        if name == "cf":
            p.add_argument("--variant", required=True, choices=VARIANTS)
    p = sp.add_parser("analyze")
    p.add_argument("--scans", type=Path, required=True, help="dir with <scene>/frames.jsonl, gt.json")
    p.add_argument("--list", type=Path, required=True); p.add_argument("--runs", type=Path, required=True, help="dir with sam_B/, sam_noref_B/, sam_P/ flat run JSONs")
    p.add_argument("--gtinfo", type=Path, required=True); p.add_argument("--refit", type=Path, required=True); p.add_argument("--cf", type=Path, default=None)
    p.add_argument("--out", type=Path, required=True); p.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    {"refit": cmd_refit, "cf": cmd_cf, "analyze": cmd_analyze}[a.cmd](a)


if __name__ == "__main__":
    main()
