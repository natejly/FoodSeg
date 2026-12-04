"""Realistic-pose rerun of the volume stage (posereal, track PAR): pose generator, variant builder, gate G1, pose-error QA.  Pre-declaration: docs/POSE_REALISTIC.md (sections 2, 3, 4, 7) and its
amendment A1; nothing here is tuned on any outcome.

    python -m eval.par_posereal gen   --arms T0,T2,T6s,T6 --scene SID --orig-root ARMS --out VARROOT [--tags all|RF,R1,...] [--force]
    python -m eval.par_posereal check --arms T0,T2,T6s,T6 --orig-root ARMS --scenes FILE --out REPORT.json            (gate G1 + inputs / specs / recipe pre-flight; exit 1 on failure)
    python -m eval.par_posereal plan  --tier 1|1b|2|3|smoke|cons --arms T0,T2,T6s,T6 --scene SID --orig-root ARMS --var-root VARROOT --lists DIR [--conds C0,G]
                                      one line per run: tag, list file, refinement on|off, rungs, scan dir, --kw (JSON), sigma-hook flag (1 in tier 1b: the forced-carve twins of amendment A2 item 4)
    python -m eval.par_posereal farm  --lists LISTSDIR --arms T0,T2,T6s,T6 --scenes FILE --out ORIG [--report FARM.json]
                                      amendment A5: the link farm ORIG/<arm>/{scans,specs}/<scene> (symbolic links to the true scan and spec directories named by the lowring lists
                                      LISTSDIR/<arm>.txt; idempotent; exit 1 and no link at all when any target is missing)

--orig-root of gen / check / plan is the link farm of amendment A5 ($S/par/orig on the cluster): the T0 arm is the STOCK scans listed in the lowring list T0.txt, which are not under the lowring arms directory.

What it does (section 2.2).  For one scan of one arm (its `frames.jsonl`, `gt.json`, and the generator spec found as `eval.gsr_common.spec_gt_poses` finds it) the exported poses are regenerated from the TRUE
trajectory of the spec with a copy of the loop of `synth.lidar.perturb_poses` (library draw order, library functions imported, scales applied AFTER the draws):

    per frame i > 0   3 normals (translation velocity), 3 normals (rotation velocity), u = rng.random(); if u < the recorded jump probability the 3 normals of the direction and the uniform
                      magnitude are drawn whatever the scale is, and the jump is APPLIED only if u < jump_p * lam^2 (a thinned subset of the stock jumps, so the random stream never shifts)
    scales            translation steps x tau x lam x kappa, rotation steps x rho x lam x kappa, jump magnitude x kappa (lam = growth factor: G_fix sqrt(24 / N), G_time 1)
    anchor            one global rotation about the dish-centre point on the true table taking the true up to +Y (same maths as eval.posefix_harness.gravity_anchored_exported, with the GT of the SPEC)
    export            exported_i = world_to_arkit @ (D_i @ true_i); the anchor is applied afterwards (RF, RT, tier 3)

At rho = tau = kappa = 1, G_time the output equals `perturb_poses` bit for bit (tests); kappa = 0 is exactly the spec GT.  A variant is a symlink copy of the arm's scan in which only the `transform`
of `frames.jsonl` differs (plus the sidecar `par_pose.json`).  Every GT pose of this study comes from `eval.gsr_common.spec_gt_poses`; `eval.sam3d_synth_drift.gt_poses` and
`eval.posefix_harness.scene_poses` are never called (docs/GS_RECON.md 191-223).

Layout.  Variants: <VARROOT>/<arm>__<tag>/scans/<scene> (+ <VARROOT>/<arm>__<tag>/specs -> the arm's specs dir).  C0 is the original scan; the refinement-off twins reuse the variant of their base tag.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from eval import posefix_poseerr as PE
from eval.gsr_common import spec_gt_poses

ARMS = ("T0", "T2", "T6s", "T6")
STOCK_N = 24                      # frames of the stock scan the legacy step sizes were fitted for (synth.simv2.DT_REF_S, eval.tdsim_views)
G1_TOL = 1e-9                     # threshold of eval.tdsim_views.exported_rows
QA_KEYS = ("raw_t_med", "raw_r_med", "raw_t_max", "raw_r_max", "rigid_t_med", "rigid_r_med", "rigid_t_max", "rigid_r_max", "n_jumps")
FRAME_SUBS = (("rgb", "jpg"), ("depth", "f32"), ("conf", "u8"), ("smooth_depth", "f32"), ("gt/masks", "png"), ("gt/depth_clean", "f32"))   # per-frame files checked by the pre-flight


# ------------------------------------------------------------------------------------------------------------- conditions (section 2.3)
@dataclass(frozen=True)
class Cond:
    """One row of the condition table (docs/POSE_REALISTIC.md 2.3).  kind: orig (the scan's own poses, C0), gt (spec GT poses), gen (generated), twin (the poses of `base`, run with the
    refinement OFF), ctwin (amendment A2 item 4: the poses of `base`, refinement ON, the estimator forced to carve).  rho / tau scale the rotation / translation steps, growth G_fix | G_time,
    anchor the gravity anchor, kappa scales rho, tau and the jump magnitude, rep the replicate.  tier: 1, 2, 3 or "1b" (the forced-carve twins)."""
    tag: str
    kind: str
    tier: int | str
    arms: tuple = ARMS
    rho: float = 1.0
    tau: float = 1.0
    growth: str = "time"
    anchor: bool = False
    kappa: float = 1.0
    rep: int = 0
    refine: bool = True
    base: str | None = None

    def kw(self) -> dict:
        """The `--kw` of the run (eval.surfbias_run): `pose_refine: false` for a refinement-off twin; `volume: carve` for a forced-carve twin (A2 item 4: never `volume=plane`, which also switches the
        refinement off); empty for every other condition."""
        kw: dict = {}
        if not self.refine:
            kw["pose_refine"] = False
        if self.kind == "ctwin":
            kw["volume"] = "carve"
        return kw

    @property
    def sigma_hook(self) -> bool:
        """The gate-sigma hook of A2 item 5 is armed in the tier-1b runs only (A3 item 15), so that the tier-1 runs are exactly those declared before A2."""
        return self.tier == "1b"


_NOT_T0 = ("T2", "T6s", "T6")
CONDS: dict[str, Cond] = {c.tag: c for c in (
    Cond("C0", "orig", 1),
    Cond("G", "gt", 1),
    Cond("RF", "gen", 1, rho=0.5, growth="fix", anchor=True),
    Cond("C0off", "twin", 1, refine=False, base="C0"),
    Cond("RFoff", "twin", 1, refine=False, base="RF"),
    Cond("R1", "gen", 2, rho=0.5, growth="time"),
    Cond("R2", "gen", 2, arms=_NOT_T0, rho=0.5, growth="fix"),
    Cond("RT", "gen", 2, arms=_NOT_T0, rho=0.5, growth="time", anchor=True),
    Cond("K25", "gen", 2, kappa=0.25),
    Cond("K50", "gen", 2, kappa=0.5),
    Cond("R1off", "twin", 2, refine=False, base="R1"),
    Cond("R2off", "twin", 2, arms=_NOT_T0, refine=False, base="R2"),
    Cond("RFk1", "gen", 3, rho=0.5, growth="fix", anchor=True, rep=1),
    Cond("RFk2", "gen", 3, rho=0.5, growth="fix", anchor=True, rep=2),
    Cond("RFlo", "gen", 3, rho=0.25, growth="fix", anchor=True),
    Cond("RFhi", "gen", 3, rho=1.0, growth="fix", anchor=True),
)}
# At N = 24 the two growth laws coincide (lam = 1) and the gravity anchor is the only difference between RF and R1: "T0 = R1" for R2, "T0 = RF" for RT (section 2.3)
ALIAS = {("T0", "R2"): "R1", ("T0", "RT"): "RF", ("T0", "R2off"): "R1off"}
# Amendment A2 item 4 (wave "tier 1b", after tier 1): C0, G, RF with the estimator fixed to carve (`--kw '{"volume": "carve"}'`), refinement on, rung B, every arm.  They reuse the scans / variants of their
# base condition and are NOT in CONDS: tiers 1 to 3, the reading rule and the labels do not see them (A2: "nothing below issues a label").  Tag of a run: <arm>__<cond>c.
CARVE_TWINS: dict[str, Cond] = {c.tag: c for c in (
    Cond("C0c", "ctwin", "1b", base="C0"),
    Cond("Gc", "ctwin", "1b", base="G"),
    Cond("RFc", "ctwin", "1b", base="RF"),
)}
ALL_CONDS: dict[str, Cond] = {**CONDS, **CARVE_TWINS}
STOCK = Cond("stock", "gen", 0)                    # the simulator's own law: gate G1
ZERO = Cond("zero", "gen", 0, kappa=0.0)           # kappa = 0: exactly the spec GT (gate G1)

# Amendment A2 item 5 (sigma by frame subset): the histogram of the gate's residuals, the frame subsets
SIGMA_BINS, SIGMA_BIN_MM = 200, 0.1                # per-view histogram of |observed - predicted table depth|: 200 bins of 0.1 mm over 0-20 mm (the estimator's own +-20 mm band)
SIGMA_STEEP_DEG = 35.0                             # steep = true camera elevation of at least 35 degrees (T6, T6s; the 35-degree split is reported for every arm)
SIGMA_GATE_MM = 12.0                               # the gate's upper limit of sigma (foodscan/volume.py auto_carve: sigma_range (0.0003, 0.012) m); T2's steep frames are those with index < STOCK_N


def run_tag(arm: str, cond: str) -> str:
    return f"{arm}__{cond}"


def resolve(arm: str, cond: str) -> str:
    """The condition whose runs stand for (arm, cond): T0's R2 / RT / R2off are R1 / RF / R1off (N = 24: G_fix = G_time)."""
    return ALIAS.get((arm, cond), cond)


def variants_for(arm: str) -> list[str]:
    """Tags of the variant directories generated for an arm (G and every generated condition; C0 uses the original scans, the off twins reuse their base's variant)."""
    return [t for t, c in CONDS.items() if c.kind in ("gt", "gen") and arm in c.arms]


def conds_of_tier(tier: int, arm: str) -> list[str]:
    return [t for t, c in CONDS.items() if c.tier == tier and arm in c.arms]


def growth_factor(growth: str, n: int) -> float:
    """lam_N: G_fix sqrt(24 / N) (the `_resc` rule of eval.tdsim_views, jump probability x lam^2 = 24 / N), G_time 1 (the stock law at the arm's own timestamps)."""
    if growth == "time":
        return 1.0
    if growth == "fix":
        return float(np.sqrt(STOCK_N / n))
    raise ValueError(f"unknown growth law {growth!r}")


def stream_key(seed: int, scene_num: int, rep: int = 0) -> list[int]:
    """Replicate 0 is the stock stream of the scene (synth.finalize: [seed, scene number, 7]); replicates k >= 1 append k (independent streams)."""
    return [int(seed), int(scene_num), 7] + ([int(rep)] if rep else [])


# ------------------------------------------------------------------------------------------------------------- the walk (section 2.2 step 3)
def _lidar():
    from synth import lidar          # imported unchanged; lazily, so that the aggregator can import the condition table without the renderer's dependencies
    return lidar


def drift_walk(n: int, rng: np.random.Generator, pn, rho: float = 1.0, tau: float = 1.0, lam: float = 1.0, kappa: float = 1.0) -> tuple[np.ndarray, dict]:
    """World-frame drift D_i (n, 4, 4): a copy of the loop of `synth.lidar.perturb_poses` with the draws in the library's order and the scales applied after the draws (see the module doc).
    pn: synth.lidar.PoseNoiseParams (the scan's recorded values).  Returns (D, info) with info = {stock_jump_frames, jumps: [{frame, vec_m}]}: the frames at which the stock process has a jump, and the
    jumps applied here (a subset of them; their vector is direction x magnitude x kappa)."""
    D = np.tile(np.eye(4), (n, 1, 1))
    info: dict = {"stock_jump_frames": [], "jumps": []}
    if not pn.enabled:
        return D, info
    if lam > 1.0 + 1e-12:
        raise ValueError(f"growth factor {lam} > 1 (N < {STOCK_N}): the jump process cannot be thinned upwards")
    rodrigues = _lidar()._rodrigues
    f_t, f_r = float(tau) * float(lam) * float(kappa), float(rho) * float(lam) * float(kappa)
    p_acc = pn.jump_p * lam ** 2
    R_d, t_d = np.eye(3), np.zeros(3)
    v_t, v_r = np.zeros(3), np.zeros(3)
    m = pn.momentum
    for i in range(n):
        if i > 0:
            s = np.sqrt(1 - m * m)
            w_t = rng.normal(0, pn.trans_step_m / np.sqrt(3), 3)
            w_r = rng.normal(0, np.deg2rad(pn.rot_step_deg) / np.sqrt(3), 3)
            v_t = m * v_t + s * (w_t * f_t)
            v_r = m * v_r + s * (w_r * f_r)
            t_d = t_d + v_t
            R_d = rodrigues(v_r) @ R_d
            u = rng.random()
            if u < pn.jump_p:                                    # the stock process has a jump here: its draws are consumed whatever the scale
                d = rng.normal(size=3)
                mag = rng.uniform(*pn.jump_m)
                info["stock_jump_frames"].append(i)
                if u < p_acc:
                    vec = d / np.linalg.norm(d) * (mag * kappa)
                    t_d = t_d + vec
                    info["jumps"].append({"frame": i, "vec_m": [float(x) for x in vec]})
        D[i, :3, :3], D[i, :3, 3] = R_d, t_d
    return D, info


def gravity_anchor(E: np.ndarray, G: np.ndarray, normal, point) -> tuple[np.ndarray, dict]:
    """Exported poses E (n,4,4) re-levelled by the TRUE up: ONE global rotation M about the dish-centre point on the true table taking the true up in the exported frame to +Y (the direction ARKit
    gravity gives); E'_i = M E_i, relative poses unchanged.  The true up in the exported frame comes from the rigid alignment (camera centres, no scale, posefix_resid convention) of E to the spec GT G.
    Same maths as `eval.posefix_harness.gravity_anchored_exported`, whose GT is the harness reconstruction; here it is the spec's.  normal / point: gt.json `table_plane_arkit`."""
    n_t, p_t = np.asarray(normal, float), np.asarray(point, float)
    R, t = PE.umeyama(E[:, :3, 3], G[:, :3, 3])               # exported -> GT
    u = R.T @ n_t                                             # true up in the exported frame
    p = R.T @ (p_t - t)                                       # dish-centre point on the true table, exported frame
    u = u / np.linalg.norm(u)
    y = np.array([0.0, 1.0, 0.0])
    v = np.cross(u, y)
    s_, c_ = np.linalg.norm(v), float(u @ y)
    if s_ < 1e-12:
        Rm = np.eye(3)
    else:
        K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        Rm = np.eye(3) + K + K @ K * ((1 - c_) / s_ ** 2)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = Rm, p - Rm @ p
    out = np.einsum("ij,njk->nik", M, E)
    tilt_before = float(np.degrees(np.arctan2(s_, c_)))
    ua = Rm @ u
    tilt_after = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(ua, y)), float(ua @ y))))
    return out, {"up_tilt_before_deg": tilt_before, "up_tilt_after_deg": tilt_after}


# ------------------------------------------------------------------------------------------------------------- inputs of one scan
@dataclass
class ScanInputs:
    scan: Path
    scene: str
    gt: dict
    rows: list
    spec_path: Path
    spec: dict
    true: list               # spec camera c2w, generator frame, the FULL generator frame list (N entries)
    A: np.ndarray            # gt.json world_to_arkit
    pn: object               # synth.lidar.PoseNoiseParams recorded in gt.json
    seed: int
    scene_num: int
    idx: list                # row k of frames.jsonl -> index into the generator list (gt_frame_map for subsets)
    G: np.ndarray            # (n_rows, 4, 4) spec GT poses = eval.gsr_common.spec_gt_poses
    G_full: np.ndarray       # (N, 4, 4) spec GT of the whole generator list
    subset: bool

    @property
    def n(self) -> int:
        return len(self.true)


def find_spec(scan: Path, gt: dict) -> Path:
    """The spec file, searched exactly as `eval.gsr_common.spec_gt_poses` does (GSR_GEN, depth_sensor.source_scan, views_subset.from, the scan's grand-parent)."""
    sid = gt["scene_id"]
    roots = [Path(os.environ["GSR_GEN"])] if os.environ.get("GSR_GEN") else []
    for key in (("depth_sensor", "source_scan"), ("views_subset", "from")):
        v = (gt.get(key[0]) or {}).get(key[1])
        if v:
            roots += [Path(v).parent.parent, Path(v).parent.parent.parent]
    roots.append(Path(scan).parent.parent)
    for r in roots:
        p = r / "specs" / sid / "spec.json"
        if p.exists():
            return p
    raise FileNotFoundError(f"{scan}: generator spec not found (<root>/specs/{sid}/spec.json next to scans/)")


def load_inputs(scan_dir) -> ScanInputs:
    scan = Path(scan_dir)
    gt = json.loads((scan / "gt.json").read_text())
    rows = [json.loads(ln) for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip()]
    spec_path = find_spec(scan, gt)
    spec = json.loads(spec_path.read_text())
    true = [np.array(c, float) for c in spec["camera"]["c2w"]]
    A = np.array(gt["world_to_arkit"], float)
    pn = dict(gt["pose_noise"])
    pn["jump_m"] = tuple(pn["jump_m"])
    pn = _lidar().PoseNoiseParams(**pn)
    sid = gt["scene_id"]
    idx = [int(i) for i in (gt.get("gt_frame_map") or range(len(true)))]
    if len(idx) != len(rows):
        raise RuntimeError(f"{scan}: {len(rows)} frames but {len(idx)} generator indices")
    G = spec_gt_poses(scan)
    if G is None:
        raise FileNotFoundError(f"{scan}: spec_gt_poses found no spec")
    G_full = np.array([A @ t for t in true], float)
    if G.shape != (len(rows), 4, 4) or not np.array_equal(G_full[idx], G):
        raise RuntimeError(f"{scan}: spec GT disagrees with world_to_arkit @ spec c2w[gt_frame_map] ({spec_path})")
    return ScanInputs(scan=scan, scene=sid, gt=gt, rows=rows, spec_path=spec_path, spec=spec, true=true, A=A, pn=pn, seed=int(gt["provenance"]["seed"]), scene_num=int(sid.lstrip("s") or 0), idx=idx,
                      G=G, G_full=G_full, subset=bool(gt.get("gt_frame_map")) and len(idx) != len(true))


def make_poses(inp: ScanInputs, cond: Cond) -> tuple[np.ndarray, dict]:
    """Exported poses (n_rows, 4, 4), ARKit camera-to-world, to write as the `transform` of a scan's frames.jsonl for condition `cond` (kind gt or gen), and a record of what was done.  The walk and the
    anchor are computed over the FULL generator frame list; a frame subset (T6s) takes the rows at its kept indices, so its poses equal its parent's at those indices under every condition."""
    if cond.kind == "gt":
        return inp.G.copy(), {"law": "spec GT"}
    if cond.kind != "gen":
        raise ValueError(f"{cond.tag}: kind {cond.kind!r} has no generated poses")
    n = inp.n
    lam = growth_factor(cond.growth, n)
    rng = np.random.default_rng(stream_key(inp.seed, inp.scene_num, cond.rep))
    D, winfo = drift_walk(n, rng, inp.pn, rho=cond.rho, tau=cond.tau, lam=lam, kappa=cond.kappa)
    E = np.array([inp.A @ (D[i] @ inp.true[i]) for i in range(n)])
    info = {"N": n, "lam": lam, "jump_p_scale": lam ** 2, "stream_key": stream_key(inp.seed, inp.scene_num, cond.rep), "n_stock_jumps": len(winfo["stock_jump_frames"]),
            "stock_jump_frames": winfo["stock_jump_frames"], "jumps": winfo["jumps"]}
    if cond.anchor:
        tp = inp.gt["table_plane_arkit"]
        E, ainfo = gravity_anchor(E, inp.G_full, tp["normal"], tp["point"])
        info["anchor"] = ainfo
    return E[inp.idx], info


def qa_summary(E: np.ndarray, G: np.ndarray) -> dict:
    """Pose-error QA of a pose set against the spec GT (eval.posefix_poseerr.summarize only: medians / maxima of the raw and rigid-aligned errors, mm and deg)."""
    s = PE.summarize(np.asarray(E, float), np.asarray(G, float))
    return {k: float(s[k]) for k in QA_KEYS}


def true_elevation_deg(spec: dict) -> np.ndarray:
    """Elevation (degrees above the table plane) of every TRUE camera of a generator spec about the dish centre, in the generator frame (z up, table at z = 0): arctan2(height, horizontal distance) of
    (camera centre - centre) with the centre = the spec's `camera.dof.focus` (= the orbit centre (0, 0, H / 2) of `synth.spec.orbit_poses`, where the generator defines elevation), else (0, 0, container H / 2).
    Spec GT, not the exported poses: the frames' true elevation does not move with the drift (A2 item 5).  Checked on the local pilot scans: equal to the elevation computed in the ARKit frame from
    `world_to_arkit` and the true table normal (gt.json `table_plane_arkit`, +Y) to 1e-13 degrees."""
    cam = spec["camera"]
    C = np.array([np.asarray(c, float)[:3, 3] for c in cam["c2w"]])
    focus = (cam.get("dof") or {}).get("focus")
    centre = np.asarray(focus, float) if focus is not None else np.array([0.0, 0.0, 0.5 * float((spec.get("container") or {}).get("H", 0.0))])
    rel = C - centre
    return np.degrees(np.arctan2(rel[:, 2], np.hypot(rel[:, 0], rel[:, 1])))


def true_elevation_rows(scan_dir) -> np.ndarray:
    """The true camera elevations (degrees) of the rows of a scan's frames.jsonl, from its spec: the generator list indexed by gt.json `gt_frame_map` for a frame subset (T6s), else in order."""
    scan = Path(scan_dir)
    gt = json.loads((scan / "gt.json").read_text())
    el = true_elevation_deg(json.loads(find_spec(scan, gt).read_text()))
    idx = gt.get("gt_frame_map")
    return el[np.asarray([int(i) for i in idx], int)] if idx else el


# ------------------------------------------------------------------------------------------------------------- variant builder
def _params(cond: Cond) -> dict:
    return {"tag": cond.tag, "kind": cond.kind, "rho": cond.rho, "tau": cond.tau, "growth": cond.growth, "anchor": cond.anchor, "kappa": cond.kappa, "replicate": cond.rep}


def build_variant(inp: ScanInputs, E: np.ndarray, out_dir, meta: dict) -> Path:
    """Symlink copy of inp.scan at out_dir: every entry of the scan directory except frames.jsonl is a symlink to the original, frames.jsonl is rewritten with the new `transform` of every row (all other
    fields of every row unchanged, key order kept), plus the sidecar par_pose.json (written last).  Built next to the target and renamed, so a killed task leaves no half variant."""
    out_dir = Path(out_dir)
    tmp = out_dir.with_name(out_dir.name + ".tmp")
    if tmp.exists() or tmp.is_symlink():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    for e in sorted(inp.scan.iterdir()):
        if e.name != "frames.jsonl":
            (tmp / e.name).symlink_to(e.resolve())
    rows = []
    for r, T in zip(inp.rows, E):
        r2 = dict(r)
        r2["transform"] = np.asarray(T, float).tolist()
        rows.append(r2)
    (tmp / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp / "par_pose.json").write_text(json.dumps({**meta, "complete": True}, default=float, indent=1))
    if out_dir.exists() or out_dir.is_symlink():
        shutil.rmtree(out_dir)
    os.replace(tmp, out_dir)
    return out_dir


def _link_specs(arm_root: Path, specs_dir: Path) -> None:
    """<arm__tag>/specs -> the arm's specs directory, so that spec_gt_poses finds the spec next to the variant's scans/ (safe under concurrent tasks)."""
    link = arm_root / "specs"
    target = Path(specs_dir).resolve()
    if link.is_symlink() or link.exists():
        if link.resolve() != target:
            raise RuntimeError(f"{link} exists and points to {link.resolve()}, not {target}")
        return
    try:
        link.symlink_to(target)
    except FileExistsError:
        pass


RECIPE_RESCALING = ("rot", "traj")      # synth.simv2 flags that rescale the recorded pose noise at finalize time: with them rho / G_fix would stack on an already scaled law


def g1_numbers(inp: ScanInputs, orig_root=None) -> tuple[dict, list]:
    """Gate G1 of one scan (section 2.2 step 5) and the pre-flight facts: the generator at stock parameters (rho = tau = kappa = 1, G_time, no anchor, replicate 0) reproduces the scan's own transforms to
    1e-9; kappa = 0 equals the spec GT exactly; for a frame subset (T6s) the poses equal its parent's at the kept indices (the parent scan must be found: views_subset.from, else <orig root>/T6/scans);
    a full scan has as many frames as the spec; the spec carries no recipe flag that rescales the pose noise (O14).  Returns (numbers, reasons); no reasons = pass."""
    scan = inp.scan
    reasons: list = []
    num: dict = {}
    E, _ = make_poses(inp, STOCK)
    own = np.array([r["transform"] for r in inp.rows], float)
    num["dev_stock"] = float(np.abs(E - own).max())
    if not num["dev_stock"] < G1_TOL:
        reasons.append(f"stock regeneration differs from frames.jsonl by {num['dev_stock']:.3g}")
    E0, _ = make_poses(inp, ZERO)
    num["dev_kappa0"] = float(np.abs(E0 - inp.G).max())
    if num["dev_kappa0"] != 0.0:
        reasons.append(f"kappa = 0 differs from the spec GT by {num['dev_kappa0']:.3g}")
    if not inp.subset and len(inp.rows) != inp.n:
        reasons.append(f"{len(inp.rows)} frames but {inp.n} spec frames")
    if inp.subset:
        root = Path(orig_root) if orig_root else scan.parent.parent.parent
        vs = inp.gt.get("views_subset") or {}
        par = next((c for c in ([Path(vs["from"])] if vs.get("from") else []) + [root / "T6" / "scans" / scan.name] if (c / "frames.jsonl").exists()), None)
        if par is None:
            reasons.append("frame subset: the parent scan was not found, so 'subset poses equal the parent's at the kept indices' cannot be checked")
        else:
            prow = [json.loads(ln) for ln in (par / "frames.jsonl").read_text().splitlines() if ln.strip()]
            if len(prow) != inp.n:
                reasons.append(f"parent has {len(prow)} frames, spec {inp.n}")
            else:
                num["dev_parent"] = float(np.abs(np.array([prow[i]["transform"] for i in inp.idx], float) - own).max())
                if not num["dev_parent"] < 1e-12:
                    reasons.append(f"subset poses differ from the parent's by {num['dev_parent']:.3g}")
    flags = ((inp.spec.get("recipe") or {}).get("flags")) or []
    num["recipe"] = inp.spec.get("recipe")
    num["rot_step_deg"] = float(inp.pn.rot_step_deg)
    if any(f in flags for f in RECIPE_RESCALING):
        reasons.append(f"the spec carries recipe flags {flags}: the recorded pose noise is already rescaled (the study assumes the legacy per-frame law)")
    return num, reasons


def gen_variant(inp: ScanInputs, arm: str, cond: Cond, var_root, force: bool = False, g1: tuple | None = None, orig_root=None) -> dict:
    """Generate the variant of one (arm, scene, condition) after gate G1 of its scan ("checks before a variant is used": raises when G1 fails); returns the sidecar.  A complete variant whose stored
    transforms equal the regenerated ones exactly (same parameters) is left alone, whatever code made it; --force rebuilds."""
    var_root = Path(var_root)
    arm_root = var_root / run_tag(arm, cond.tag)
    out = arm_root / "scans" / inp.scene
    side = out / "par_pose.json"
    params = _params(cond)
    g1num, why = g1 if g1 is not None else g1_numbers(inp, orig_root)
    if why:
        raise RuntimeError(f"gate G1 failed for {inp.scan}: {'; '.join(why)}")
    E, info = make_poses(inp, cond)
    if side.exists() and not force and (out / "frames.jsonl").exists():
        old = json.loads(side.read_text())
        stored = np.array([json.loads(ln)["transform"] for ln in (out / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
        if old.get("complete") and old.get("params") == params and old.get("source_scan") == str(inp.scan) and stored.shape == E.shape and np.array_equal(stored, E):
            return old
    meta = {"schema": 1, "arm": arm, "scene": inp.scene, "params": params, "source_scan": str(inp.scan), "spec": str(inp.spec_path), "n_rows": len(inp.rows), "N": inp.n,
            "frame_map": inp.idx if inp.subset else None, "pose_noise": {k: (list(v) if isinstance(v, tuple) else v) for k, v in vars(inp.pn).items()}, "walk": info, "g1": g1num,
            "qa": qa_summary(E, inp.G), "max_abs_diff_to_gt": float(np.abs(E - inp.G).max())}
    arm_root.joinpath("scans").mkdir(parents=True, exist_ok=True)
    _link_specs(arm_root, inp.spec_path.parent.parent)
    build_variant(inp, E, out, meta)
    return {**meta, "complete": True}


# ------------------------------------------------------------------------------------------------------------- gate G1 and pre-flight
def check_scan(scan_dir, orig_root=None, integrity: bool = True) -> dict:
    """Gate G1 on one scan (g1_numbers) plus the rest of the pre-flight record: frame counts, recorded pose-noise values, the spec's `recipe` (O14), and the existence of every per-frame file (O10)."""
    scan = Path(scan_dir)
    rec: dict = {"scan": str(scan), "scene": scan.name, "ok": False, "reasons": []}
    try:
        inp = load_inputs(scan)
    except Exception as e:                                                                  # noqa: BLE001
        rec["reasons"].append(f"inputs: {e!r}")
        return rec
    rec.update(n_rows=len(inp.rows), N=inp.n, subset=inp.subset, rot_step_deg=float(inp.pn.rot_step_deg), trans_step_m=float(inp.pn.trans_step_m), momentum=float(inp.pn.momentum),
               jump_p=float(inp.pn.jump_p), recipe=inp.spec.get("recipe"), spec=str(inp.spec_path))
    num, reasons = g1_numbers(inp, orig_root)
    rec.update({k: v for k, v in num.items() if k.startswith("dev_")})
    rec["reasons"] += reasons
    if integrity:
        miss = []
        for r in inp.rows:
            i = int(r["index"])
            for sub, ext in FRAME_SUBS:
                if not (scan / sub / f"{i:06d}.{ext}").exists():
                    miss.append(f"{sub}/{i:06d}.{ext}")
        for f in ("meta.json", "gt/points.npz", "gt/masks/instances.json"):
            if not (scan / f).exists():
                miss.append(f)
        rec["missing_files"] = len(miss)
        if miss:
            rec["reasons"].append(f"{len(miss)} missing files, e.g. {miss[:3]}")
    rec["ok"] = not rec["reasons"]
    return rec


def cmd_check(a) -> int:
    scenes = [ln.split()[0] for ln in Path(a.scenes).read_text().splitlines() if ln.strip()]
    recs, missing = [], []
    for arm in a.arms.split(","):
        for sc in scenes:
            d = Path(a.orig_root) / arm / "scans" / sc
            if not (d / "gt.json").exists():
                missing.append(str(d))
                continue
            r = check_scan(d, a.orig_root, integrity=not a.no_integrity)
            r["arm"] = arm
            recs.append(r)
            print(arm, sc, "ok" if r["ok"] else "FAIL " + "; ".join(r["reasons"]), flush=True)
    rot = [r["rot_step_deg"] for r in recs if "rot_step_deg" in r]
    rep = {"gate": "G1", "tol": G1_TOL, "n_scans": len(recs), "n_expected": len(a.arms.split(",")) * len(scenes), "missing_scans": missing, "n_failed": sum(not r["ok"] for r in recs),
           "ok": bool(recs) and not missing and all(r["ok"] for r in recs), "frames_per_arm": {arm: sorted({r["n_rows"] for r in recs if r["arm"] == arm and "n_rows" in r}) for arm in a.arms.split(",")},
           "N_per_arm": {arm: sorted({r["N"] for r in recs if r["arm"] == arm and "N" in r}) for arm in a.arms.split(",")},
           "rot_step_deg_range": [min(rot), max(rot)] if rot else None, "n_with_recipe": sum(1 for r in recs if r.get("recipe")),
           "max_dev_stock": max((r.get("dev_stock", 0.0) for r in recs), default=None), "max_dev_kappa0": max((r.get("dev_kappa0", 0.0) for r in recs), default=None), "scans": recs}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1, default=float))
    print(f"G1 {'PASS' if rep['ok'] else 'FAIL'}: {len(recs)} of {rep['n_expected']} scans, {rep['n_failed']} failed, {len(missing)} missing; max |stock - frames.jsonl| "
          f"{rep['max_dev_stock']}; recipe present in {rep['n_with_recipe']}; rot_step_deg range {rep['rot_step_deg_range']}", flush=True)
    return 0 if rep["ok"] else 1


def cmd_gen(a) -> int:
    arms = a.arms.split(",")
    rc = 0
    for arm in arms:
        scan = Path(a.orig_root) / arm / "scans" / a.scene
        if not (scan / "gt.json").exists():
            print(arm, a.scene, "MISSING scan", scan, flush=True)
            rc = 1
            continue
        try:
            inp = load_inputs(scan)
            g1 = g1_numbers(inp, a.orig_root)                               # gate G1 once per scan; gen_variant refuses to build when it fails
            tags = variants_for(arm) if a.tags == "all" else [t for t in a.tags.split(",") if t in variants_for(arm)]
            for t in tags:
                m = gen_variant(inp, arm, CONDS[t], a.out, a.force, g1)
                print(arm, a.scene, t, "N", m["N"], "raw_t_med %.1f mm raw_r_med %.2f deg" % (m["qa"]["raw_t_med"], m["qa"]["raw_r_med"]), flush=True)
        except Exception as e:                                                              # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(arm, a.scene, "ERROR", repr(e), flush=True)
            rc = 1
    return rc


# ------------------------------------------------------------------------------------------------------------- link farm (amendment A5)
def read_arm_list(path) -> tuple[dict, list]:
    """One list of the lowring study (`<arm>.txt`, lines `<arm><TAB><scan dir>`): ({scene id: [(tag, scan dir), ...]}, numbers of the malformed lines).  The scene id is the directory's name; a scene
    listed twice shows up with two entries."""
    by_scene: dict = {}
    bad: list = []
    for k, ln in enumerate(Path(path).read_text().splitlines(), 1):
        if not ln.strip():
            continue
        cols = ln.split("\t")
        if len(cols) != 2 or not cols[0].strip() or not cols[1].strip():
            bad.append(k)
            continue
        by_scene.setdefault(Path(cols[1].strip()).name, []).append((cols[0].strip(), cols[1].strip()))
    return by_scene, bad


def farm_plan(lists_dir, arms, scenes, farm_root) -> tuple[list, list]:
    """What the link farm has to hold and everything that is wrong with it, without touching the file system.  For every (arm, scene) the list `<lists_dir>/<arm>.txt` names the TRUE scan directory
    (T0: the stock scans, 15 plates under segbench/scans and 6 under mf3dplate/pilot_v2/scans; T2, T6s, T6: lowring/arms/<arm>/scans) and the spec directory is `<root>/specs/<scene>` next to the
    scan's `scans/` directory (where `find_spec` looks for it).  Returns (links, problems); a link is {arm, scene, kind (scans|specs), link, target}.  Problems: a list that is missing or malformed,
    a scene that is not listed exactly once, a target without `gt.json` + `frames.jsonl` (scan) or `spec.json` (spec), an existing farm entry that is not the link we would make."""
    farm_root = Path(farm_root)
    links: list = []
    problems: list = []
    for arm in arms:
        lst = Path(lists_dir) / f"{arm}.txt"
        if not lst.is_file():
            problems.append(f"{arm}: the list {lst} does not exist")
            continue
        by_scene, bad = read_arm_list(lst)
        if bad:
            problems.append(f"{arm}: line(s) {bad[:5]} of {lst} are not '<arm><TAB><scan dir>'")
        for sc in scenes:
            ent = by_scene.get(sc, [])
            if len(ent) != 1:
                problems.append(f"{arm} {sc}: " + ("not listed in " if not ent else f"listed {len(ent)} times in ") + str(lst))
                continue
            tag, scan_s = ent[0]
            if tag != arm:
                problems.append(f"{arm} {sc}: the line of {lst} is tagged {tag!r}, not {arm!r} (the wrong list?)")
                continue
            scan = Path(scan_s)
            if scan.parent.name != "scans":
                problems.append(f"{arm} {sc}: {scan} is not a <root>/scans/<scene> directory, so its spec directory <root>/specs/<scene> cannot be derived")
                continue
            spec = scan.parent.parent / "specs" / sc
            for what, path, need in (("scan", scan, ("gt.json", "frames.jsonl")), ("spec", spec, ("spec.json",))):
                for f in need:
                    if not (path / f).is_file():
                        problems.append(f"{arm} {sc}: target {what} {path} has no {f} (missing target)")
            for kind, target in (("scans", scan), ("specs", spec)):
                link = farm_root / arm / kind / sc
                if link.is_symlink():
                    if os.readlink(link) != str(target):
                        problems.append(f"{arm} {sc}: {link} already points to {os.readlink(link)}, not to {target}")
                        continue
                elif link.exists():
                    problems.append(f"{arm} {sc}: {link} exists and is not a symbolic link")
                    continue
                links.append({"arm": arm, "scene": sc, "kind": kind, "link": str(link), "target": str(target)})
    return links, problems


def build_farm(lists_dir, arms, scenes, farm_root) -> dict:
    """Amendment A5: create `<farm_root>/<arm>/{scans,specs}/<scene>` as symbolic links to the true scan and spec directories (`farm_plan`).  All or nothing: when anything is wrong no link is made.
    Idempotent: a link that already points to its target is left alone.  After the links are made every one is resolved again (a dangling link is a problem).  Returns the report that `farm` writes."""
    arms, scenes = list(arms), list(scenes)
    links, problems = farm_plan(lists_dir, arms, scenes, farm_root)
    rep = {"gate": "farm", "amendment": "A5", "lists": str(lists_dir), "farm_root": str(farm_root), "arms": arms, "n_scenes": len(scenes), "n_expected": 2 * len(arms) * len(scenes), "links": [], "problems": problems}
    if problems:
        rep["ok"] = False
        return rep
    for ln in links:
        link = Path(ln["link"])
        status = "exists"
        if not link.is_symlink():
            link.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.symlink(ln["target"], link)
                status = "created"
            except FileExistsError:                                                         # a concurrent writer: fine only if it made the same link
                if not (link.is_symlink() and os.readlink(link) == ln["target"]):
                    problems.append(f"{ln['arm']} {ln['scene']}: {link} appeared with another target")
        needs = "gt.json" if ln["kind"] == "scans" else "spec.json"
        if not (link / needs).is_file():
            problems.append(f"{ln['arm']} {ln['scene']}: the link {link} does not resolve to a directory with {needs}")
        rep["links"].append({**ln, "status": status})
    rep["ok"] = not problems
    return rep


def cmd_farm(a) -> int:
    arms = a.arms.split(",")
    scenes = [ln.split()[0] for ln in Path(a.scenes).read_text().splitlines() if ln.strip()]
    rep = build_farm(a.lists, arms, scenes, a.out)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(rep, indent=1))
    if rep["ok"]:
        for arm in arms:
            mine = [x for x in rep["links"] if x["arm"] == arm]
            print(f"{arm}: {len(mine)} links (scans and specs of {len(scenes)} scenes), {sum(x['status'] == 'created' for x in mine)} created", flush=True)
        print(f"FARM PASS: {len(rep['links'])} of {rep['n_expected']} links under {a.out}", flush=True)
        return 0
    print(f"FARM FAIL: {len(rep['problems'])} problems, no link was made" if not rep["links"] else f"FARM FAIL: {len(rep['problems'])} problems", flush=True)
    for p in rep["problems"][:60]:
        print("  " + p, flush=True)
    if len(rep["problems"]) > 60:
        print(f"  ... and {len(rep['problems']) - 60} more (all in the report)", flush=True)
    return 1


# ------------------------------------------------------------------------------------------------------------- run plan (what a vol task runs)
def scan_dir_for(arm: str, cond: str, scene: str, orig_root, var_root) -> Path:
    c = ALL_CONDS[cond]
    if c.kind == "orig":
        return Path(orig_root) / arm / "scans" / scene
    if c.kind in ("twin", "ctwin"):
        return scan_dir_for(arm, c.base, scene, orig_root, var_root)
    return Path(var_root) / run_tag(arm, cond) / "scans" / scene


def plan(tier: str, arms: list[str], scene: str, orig_root, var_root, lists_dir, conds: list[str] | None = None) -> list[dict]:
    """The runs of one scene for a wave.  tier 1 | 2 | 3: the conditions of that tier (rung B); 1b: the forced-carve twins C0c, Gc, RFc of tier 1 (A2 item 4; rung B, refinement on, the gate-sigma hook armed);
    smoke: C0 (rungs B and P: the published P re-run on the original) and G (rung B); cons: the scans of the match check (section 2.5: T0 under C0, R1, RF and T6 under C0, RF).  Each run gets a one-line
    list file `<tag>\\t<scan dir>` (tag = set, as the lowring lists) and its `--kw` (JSON, from the condition) and hook flag."""
    lists_dir = Path(lists_dir)
    out: list[dict] = []
    if tier == "cons":
        for arm, cs in (("T0", ("C0", "R1", "RF")), ("T6", ("C0", "RF"))):
            if arm in arms:
                out += [{"tag": run_tag(arm, c), "scan": str(scan_dir_for(arm, c, scene, orig_root, var_root))} for c in cs]
        return out
    for arm in arms:
        cs = (conds or (["C0", "G"] if tier == "smoke" else list(CARVE_TWINS) if tier == "1b" else conds_of_tier(int(tier), arm)))
        for c in cs:
            if c not in ALL_CONDS or arm not in ALL_CONDS[c].arms:
                continue
            cond = ALL_CONDS[c]
            lst = lists_dir / f"{run_tag(arm, c)}.{scene}.txt"
            lst.parent.mkdir(parents=True, exist_ok=True)
            scan = scan_dir_for(arm, c, scene, orig_root, var_root)
            lst.write_text(f"{run_tag(arm, c)}\t{scan}\n")
            out.append({"tag": run_tag(arm, c), "list": str(lst), "refine": "on" if cond.refine else "off", "rungs": "B,P" if (tier == "smoke" and c == "C0") else "B", "scan": str(scan),
                        "kw": json.dumps(cond.kw()), "hook": "1" if cond.sigma_hook else "0"})
    return out


def cmd_plan(a) -> int:
    runs = plan(a.tier, a.arms.split(","), a.scene, a.orig_root, a.var_root, a.lists, a.conds.split(",") if a.conds else None)
    for r in runs:
        print("\t".join([r["tag"], r["scan"]] if a.tier == "cons" else [r["tag"], r["list"], r["refine"], r["rungs"], r["scan"], r["kw"], r["hook"]]))
    return 0 if runs else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("gen")
    g.add_argument("--arms", default=",".join(ARMS))
    g.add_argument("--scene", required=True)
    g.add_argument("--orig-root", required=True, help="<root>/<arm>/{scans,specs}/<scene>: the link farm of amendment A5 (T0 = the stock scans, T2 / T6s / T6 = the lowring arms)")
    g.add_argument("--out", required=True, help="variant root: <out>/<arm>__<tag>/scans/<scene>")
    g.add_argument("--tags", default="all")
    g.add_argument("--force", action="store_true")
    c = sp.add_parser("check")
    c.add_argument("--arms", default=",".join(ARMS))
    c.add_argument("--orig-root", required=True)
    c.add_argument("--scenes", required=True, help="file, one scene id per line")
    c.add_argument("--out", required=True)
    c.add_argument("--no-integrity", action="store_true")
    p = sp.add_parser("plan")
    p.add_argument("--tier", required=True, choices=["1", "1b", "2", "3", "smoke", "cons"])
    p.add_argument("--arms", default=",".join(ARMS))
    p.add_argument("--scene", required=True)
    p.add_argument("--orig-root", required=True)
    p.add_argument("--var-root", required=True)
    p.add_argument("--lists", required=True)
    p.add_argument("--conds", default=None)
    f = sp.add_parser("farm", help="amendment A5: build the link farm <out>/<arm>/{scans,specs}/<scene> from the lowring lists")
    f.add_argument("--lists", required=True, help="directory of the lowring lists <arm>.txt (lines '<arm><TAB><scan dir>')")
    f.add_argument("--arms", default=",".join(ARMS))
    f.add_argument("--scenes", required=True, help="file, one scene id per line")
    f.add_argument("--out", required=True, help="the farm root (ORIG): <out>/<arm>/{scans,specs}/<scene>")
    f.add_argument("--report", default=None, help="JSON record of every link (written whether or not the farm passes)")
    a = ap.parse_args(argv)
    return {"gen": cmd_gen, "check": cmd_check, "plan": cmd_plan, "farm": cmd_farm}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
