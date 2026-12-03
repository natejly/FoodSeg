"""Shared harness of the pose + depth refinement study (arms are added in eval/posefix_arm_*.py; they only register a function in ARMS).

    python -m eval.posefix_harness run   --arm NAME --list LIST --out ROOT --dump DUMP [--ckpt CKPT] [--rot-scale X] [--half-root DIR] [--shard i --nshards n] [--keep]
    python -m eval.posefix_harness half  --list LIST --out DIR [--rot-scale 0.5] [--shard i --nshards n]          (create the rotation-scaled scan copies only)
    python -m eval.posefix_harness score --arm LABEL=DIR[:RUNG[:VAR]] ... --gtinfo F --scenes LIST --out DIR [--stored $S/volseg/out] [--boot N]
    python -m eval.posefix_harness list                                                                          (registered arms)

Pieces
  make_variant(scan_dir, out_dir, poses=None, depth_dir=None, exported_poses=None)   a COPY of a scan (symlinks rgb / gt / depth / conf / smooth_depth, copies of the small files) carrying
        `poses_refined.json` ({index: 4x4 camera-to-world, ARKit convention}: the file `Scan(dir, poses="refined")` reads) and / or alternative depth (`depth/`, `conf/`, `smooth_depth/` in the
        standard layout, so unchanged pipeline code reads them).  `exported_poses` replaces the `transform` of frames.jsonl (used for the rotation-scaled sensitivity scans).
  run_volume(variant_dir, ...)   eval.volseg_run.run_one (rung B, SAM C1 replay, oracle names, shipped defaults) on a variant, with Scan(poses="refined") when the variant holds poses_refined.json,
        with pose_refine on / off, and the captured poses of the pipeline's own refinement.  The learned correction is computed in the same run (volume_ml = corrected, volume_pipeline_ml = raw);
        `learned_correction=False` skips the checkpoint.
  score(arms, ...)   per-item strict / per-name / per-scan medians, scene-clustered bootstrap CIs, paired deltas against the shipped baseline B and the ceiling NP, gap closed.
  pose_metrics / depth_metrics   pose error against GT (eval.posefix_poseerr) and depth error against gt/depth_clean.

An arm is a function  fn(scan_dir: Path, work: Path, ctx: dict) -> ArmOut  registered with  @register("name")  (see `ident`, `oracle_pose` below).  It builds its variant under `work` with make_variant
and returns ArmOut(variant_dir, pose_refine=..., kw=..., info=...).  `ctx` holds set, scene, source (the unperturbed scan dir: GT poses and depth_clean live there), shard info.  Arm modules named
eval/posefix_arm_*.py are imported automatically by the CLI.  Output layout (volseg_score compatible):  OUT/<tag>/B/<set>/<scene>.json (+ .lift.npz), OUT/<tag>/metrics/<set>/<scene>.json.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import os
import pkgutil
import shutil
import sys
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])
RUNG = "B"
DEFAULT_CKPT = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volseg/frozen/stack_sam_v2.pkl"
ARMS: dict[str, Callable] = {}


# ------------------------------------------------------------------ registry
@dataclass
class ArmOut:
    variant_dir: Path
    pose_refine: bool = True                 # shipped refinement inside run_meal on top of the variant poses
    kw: dict = field(default_factory=dict)   # extra run_meal kwargs
    info: dict = field(default_factory=dict) # arm-specific diagnostics (stored in the result json)


def register(name: str):
    def deco(fn):
        if name in ARMS and ARMS[name] is not fn:
            raise ValueError(f"arm {name!r} registered twice")
        ARMS[name] = fn
        return fn
    return deco


def load_arm_modules() -> list[str]:
    """Import every eval.posefix_arm_* module (they register themselves)."""
    import eval as pkg
    got = []
    for m in pkgutil.iter_modules(pkg.__path__):
        if m.name.startswith("posefix_arm_"):
            importlib.import_module(f"eval.{m.name}")
            got.append(m.name)
    return got


# ------------------------------------------------------------------ scan variants
def read_list(path: Path, shard: int = 0, nshards: int = 1) -> list[tuple[str, Path]]:
    return [(a, Path(b)) for a, b in (ln.split("\t") for ln in Path(path).read_text().splitlines() if ln.strip())][shard::nshards]


def source_of(scan_dir: Path) -> Path:
    """The unperturbed scan a (possibly nested) variant was made from (its gt/, gt.json, frames.jsonl give GT poses and clean depth)."""
    d = Path(scan_dir)
    for _ in range(8):
        m = d / "variant_meta.json"
        if not m.exists():
            return d
        d = Path(json.loads(m.read_text())["source"])
    return d


def _replace(link: Path, target: Path) -> None:
    if link.is_symlink() or link.exists():
        link.unlink() if (link.is_symlink() or link.is_file()) else shutil.rmtree(link)
    link.symlink_to(Path(target).resolve())


def make_variant(scan_dir, out_dir, poses=None, depth_dir=None, exported_poses=None, meta: dict | None = None, rot_scale: float | None = None, sync_frames: bool = True) -> Path:
    """Copy of scan_dir at out_dir.  poses: None | {index: 4x4} | array (n,4,4) aligned with frames.jsonl, ARKit camera-to-world -> poses_refined.json.  exported_poses: array (n,4,4) written
    into frames.jsonl `transform`.  depth_dir: a directory holding any of depth/, conf/, smooth_depth/ (standard layout, each *.f32 / *.u8 per frame) or directly *.f32 files (then depth and
    smooth_depth both use them, conf is the scan's).  Missing parts fall back to the scan's own.
    sync_frames (default True): `poses` are ALSO written into frames.jsonl.  Needed because foodscan.segment.make_linker (the instance linker of the SAM replay) builds its own Scan(dir) with the default
    poses = the frames.jsonl transforms: without the sync the linker sees the exported poses while fusion sees the new ones (this is the shipped B convention, kept by sync_frames=False so that
    `shipped_poses` reproduces B; the stored rung P rewrote frames.jsonl, so `oracle_pose` needs the sync to reproduce it)."""
    scan_dir, out_dir = Path(scan_dir), Path(out_dir)
    if out_dir.exists() or out_dir.is_symlink():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    for sub in ("rgb", "gt", "depth", "conf", "smooth_depth"):
        if (scan_dir / sub).exists():
            (out_dir / sub).symlink_to((scan_dir / sub).resolve())
    for f in ("meta.json", "gt.json"):
        if (scan_dir / f).exists():
            (out_dir / f).write_bytes((scan_dir / f).read_bytes())
    rows = [json.loads(ln) for ln in (scan_dir / "frames.jsonl").read_text().splitlines() if ln.strip()]
    if exported_poses is None and poses is not None and sync_frames:
        exported_poses = [np.asarray(poses[int(r["index"])] if isinstance(poses, dict) else poses[k], float) for k, r in enumerate(rows)]
    if exported_poses is not None:
        assert len(exported_poses) == len(rows)
        for r, T in zip(rows, exported_poses):
            r["transform"] = np.asarray(T, float).tolist()
    (out_dir / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    if poses is not None:
        if not isinstance(poses, dict):
            assert len(poses) == len(rows)
            poses = {int(r["index"]): T for r, T in zip(rows, poses)}
        (out_dir / "poses_refined.json").write_text(json.dumps({str(int(k)): np.asarray(v, float).tolist() for k, v in poses.items()}))
    if depth_dir is not None:
        dd = Path(depth_dir)
        if any(dd.glob("*.f32")):
            _replace(out_dir / "depth", dd)
            _replace(out_dir / "smooth_depth", dd)
        for sub in ("depth", "conf", "smooth_depth"):
            if (dd / sub).is_dir():
                _replace(out_dir / sub, dd / sub)
    (out_dir / "variant_meta.json").write_text(json.dumps({"source": str(source_of(scan_dir)), "parent": str(scan_dir), "poses": poses is not None, "depth_dir": str(depth_dir) if depth_dir else None,
                                                           "exported_poses": exported_poses is not None, "sync_frames": bool(sync_frames), "rot_scale": rot_scale, **(meta or {})}))
    return out_dir


def scene_poses(scan_dir) -> dict:
    """E (exported), G (GT) camera-to-world ARKit poses of the SOURCE scan of scan_dir (the unperturbed one)."""
    from eval import posefix_poseerr as PE
    sc = PE.load_scene(source_of(scan_dir))
    return {"rows": sc["rows"], "E": sc["E"], "G": sc["G"]}


REFIT_DIR = os.environ.get("POSEFIX_REFIT", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/posefix/refit")


def shipped_refined_poses(scan_dir, refit_dir=None) -> np.ndarray:
    """R0: the poses the shipped pipeline fuses for this scan, from the stored step-1 refit (eval.posefix_poseerr refit npz: the pose_refine output, ARKit c2w in frames.jsonl order) when the gate
    accepted, else the exported poses E.  Starting point of the pose arms and of the depth arms (their input is the shipped result, the study targets its residual)."""
    d = Path(refit_dir or REFIT_DIR)
    sd = Path(scan_dir)
    vm = json.loads((sd / "variant_meta.json").read_text()) if (sd / "variant_meta.json").exists() else {}
    if vm.get("rot_scale") not in (None, 1.0):
        raise ValueError("the stored refit belongs to the unscaled scan; re-run the refinement for rotation-scaled scans")
    E = scene_poses(sd)["E"]
    if vm.get("gravity_anchor"):
        E = variant_input_poses(sd)           # the re-levelled exported poses; point POSEFIX_REFIT at a refit made on the gravity-anchored scans
    f = d / f"{source_of(sd).name}.npz"
    if not f.exists():
        raise FileNotFoundError(f)
    z = np.load(f, allow_pickle=False)
    if json.loads(str(z["info"])).get("mode") == "refine" and len(z["refined"]) == len(E):
        return np.asarray(z["refined"], float)
    return np.asarray(E, float)


def variant_input_poses(variant_dir) -> np.ndarray:
    """The poses a variant hands to the pipeline: poses_refined.json when present, else the frames.jsonl transforms (ARKit c2w, frames.jsonl order)."""
    d = Path(variant_dir)
    rows = [json.loads(ln) for ln in (d / "frames.jsonl").read_text().splitlines() if ln.strip()]
    if (d / "poses_refined.json").exists():
        pr = json.loads((d / "poses_refined.json").read_text())
        return np.array([pr[str(r["index"])] for r in rows], float)
    return np.array([r["transform"] for r in rows], float)


def rot_scaled_exported(scan_dir, x: float) -> np.ndarray:
    """Exported poses with the simulated rotation drift scaled by x about the GT: E_i = A D_i(x) A^-1 G_i, D_i(x) = (R_d,i^x, t_d,i) (rotation vector times x, translation drift and jumps unchanged).
    x = 1 reproduces the exported poses (checked in the tests, error ~1e-12)."""
    from scipy.spatial.transform import Rotation as Rot
    from eval import posefix_poseerr as PE
    src = source_of(scan_dir)
    sc = PE.load_scene(src)
    comp, A = PE.scene_drift(src, len(sc["E"]))
    R = Rot.from_rotvec(Rot.from_matrix(comp["R"]).as_rotvec() * x).as_matrix()
    return PE.exported_from_drift(sc["G"], dict(comp, R=R), A)


def gravity_anchored_exported(scan_dir) -> np.ndarray:
    """Exported poses re-levelled by the TRUE up: ONE global rotation M about the dish-centre point on the true table (taking the exported frame's true up to +Y, the direction ARKit gravity
    would give), E'_i = M E_i; nothing else changes (the relative poses, drift and jumps are kept).  The true up in the exported frame comes from the rigid alignment (camera centres, no scale,
    posefix_resid convention) of the exported poses to GT.  Needs the GT of the source scan (a simulation-only condition: real ARKit takes gravity from the IMU)."""
    from eval import posefix_poseerr as PE
    src = source_of(scan_dir)
    sc = PE.load_scene(src)
    E, G = sc["E"], sc["G"]
    gt = json.loads((src / "gt.json").read_text())
    n_t = np.array(gt["table_plane_arkit"]["normal"], float)
    p_t = np.array(gt["table_plane_arkit"]["point"], float)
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
    return np.einsum("ij,njk->nik", M, E)


def make_gravity_anchored_scan(scan_dir, out_dir) -> Path:
    """Scan copy whose exported poses are gravity-anchored (see gravity_anchored_exported); frames.jsonl carries them, the pipeline runs on it unchanged."""
    return make_variant(scan_dir, out_dir, exported_poses=gravity_anchored_exported(scan_dir), meta={"gravity_anchor": True})


def make_rot_scaled_scan(scan_dir, out_dir, x: float) -> Path:
    """Scan copy whose exported poses carry rotation drift x * the recorded one (the pipeline then runs on it unchanged: poses arkit, shipped refinement)."""
    return make_variant(scan_dir, out_dir, exported_poses=rot_scaled_exported(scan_dir, x), rot_scale=x)


# ------------------------------------------------------------------ metrics
def pose_metrics(P, G) -> dict:
    """Pose error of P against G (eval.posefix_poseerr.summarize: raw / rigid / rotonly, per-frame lists for rigid, drift, jump detection)."""
    from eval import posefix_poseerr as PE
    return PE.summarize(np.asarray(P, float), np.asarray(G, float))


def depth_metrics(variant_dir, min_conf: int = 1, which=("depth", "smooth_depth")) -> dict:
    """Depth error against gt/depth_clean of the source scan, over pixels valid in both (depth > 0, finite, clean > 0, conf >= min_conf): per frame median |err| (mm), median signed error (mm), valid
    pixel count; summary = median over frames."""
    d = Path(variant_dir)
    src = source_of(d)
    rows = [json.loads(ln) for ln in (d / "frames.jsonl").read_text().splitlines() if ln.strip()]
    out: dict = {}
    for sub in which:
        if not (d / sub).exists():
            continue
        med_abs, bias, nv, frac = [], [], [], []
        for r in rows:
            i, h, w = int(r["index"]), int(r["depthHeight"]), int(r["depthWidth"])
            dep = np.fromfile(d / sub / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
            clean = np.fromfile(src / "gt/depth_clean" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
            cp = d / "conf" / f"{i:06d}.u8"
            conf = np.fromfile(cp, dtype=np.uint8).reshape(h, w) if cp.exists() else np.full((h, w), 255, np.uint8)
            ok = np.isfinite(dep) & (dep > 0) & np.isfinite(clean) & (clean > 0) & (conf >= min_conf)
            e = (dep[ok].astype(np.float64) - clean[ok]) * 1e3
            nv.append(int(ok.sum()))
            frac.append(float(ok.sum() / max((np.isfinite(clean) & (clean > 0)).sum(), 1)))
            med_abs.append(float(np.median(np.abs(e))) if len(e) else float("nan"))
            bias.append(float(np.median(e)) if len(e) else float("nan"))
        out[sub] = {"med_abs_mm_by_frame": med_abs, "bias_mm_by_frame": bias, "n_valid_by_frame": nv, "valid_frac_by_frame": frac,
                    "med_abs_mm": float(np.nanmedian(med_abs)), "bias_mm": float(np.nanmedian(bias)), "valid_frac": float(np.mean(frac))}
    return out


# ------------------------------------------------------------------ volume run (thin wrapper over eval.volseg_run)
@contextlib.contextmanager
def _patched(variant_dir: Path, box: dict):
    """Patches (restored on exit): volseg_run.setup also copies poses_refined.json into the work copy; foodscan.run_meal.run is called with poses='refined' when the variant has them (volseg_run
    hard-codes 'arkit'); foodscan.pose_refine.pose_refine records its output.  No file of foodscan/ is touched."""
    from eval import volseg_run as VR
    import foodscan.run_meal as RM
    import foodscan.pose_refine as PR
    setup0, run0, pr0 = VR.setup, RM.run, PR.pose_refine
    mode = "refined" if (variant_dir / "poses_refined.json").exists() else "arkit"

    def setup(sd, cl, rung):
        setup0(sd, cl, rung)
        if (Path(sd) / "poses_refined.json").exists():
            shutil.copy(Path(sd) / "poses_refined.json", Path(cl) / "poses_refined.json")

    def run(*a, **k):
        k["poses"] = mode
        return run0(*a, **k)

    def cap(scan, **kw):
        out, info = pr0(scan, **kw)
        box.update(out=out, info=info, idx=[f.index for f in scan.frames], inp=[f.T_cw.copy() for f in scan.frames])
        return out, info

    VR.setup, RM.run, PR.pose_refine = setup, run, cap
    try:
        yield mode
    finally:
        VR.setup, RM.run, PR.pose_refine = setup0, run0, pr0


def run_volume(variant_dir, sset: str, root: Path, tag: str, dump: Path, pose_refine: bool = True, learned_correction: bool = True, ckpt: str | None = None, kw: dict | None = None) -> dict:
    """Run rung B (SAM C1 replay of DUMP/<set>/<scene>.npz, oracle names) on a variant dir, whose directory name must be the scene name.  Result json as volseg_run plus
    `final_poses` (ARKit c2w, frames.jsonl order; the poses the fusion used: the pipeline refinement's output when it ran and was accepted, else the variant's input poses), `refine_mode`."""
    from eval import volseg_run as VR
    variant_dir = Path(variant_dir)
    kw_extra = {"pose_refine": bool(pose_refine), **(kw or {})}
    (Path(root) / tag / RUNG / sset).mkdir(parents=True, exist_ok=True)
    box: dict = {}
    with _patched(variant_dir, box) as mode:
        r = VR.run_one(variant_dir, sset, RUNG, "sam", Path(dump), Path(root), tag, kw_extra, (ckpt or DEFAULT_CKPT) if learned_correction else None, None, "sam", 3.0)
    rows = [json.loads(ln) for ln in (variant_dir / "frames.jsonl").read_text().splitlines() if ln.strip()]
    inp = variant_input_poses(variant_dir)
    final, rmode = inp, "off"
    if box:
        rmode = (box["info"] or {}).get("mode", "?")
        if rmode == "refine":
            inv = np.linalg.inv(ARKIT_TO_CV)
            final = np.array([box["out"][r_["index"]] @ inv for r_ in rows])
    r.update(poses_mode=mode, refine_mode=rmode, input_poses=inp.tolist(), final_poses=np.asarray(final).tolist())
    return r


# ------------------------------------------------------------------ built-in arms
@register("ident")
def arm_ident(scan_dir: Path, work: Path, ctx: dict) -> ArmOut:
    """Identity: the exported poses and depth untouched, shipped refinement on = baseline B (reproduces the stored rung B)."""
    return ArmOut(make_variant(scan_dir, work), pose_refine=True)


@register("oracle_pose")
def arm_oracle_pose(scan_dir: Path, work: Path, ctx: dict) -> ArmOut:
    """GT camera poses (poses_refined.json), shipped refinement off = the stored rung P of volseg_run (validation arm / pose ceiling)."""
    return ArmOut(make_variant(scan_dir, work, poses=scene_poses(scan_dir)["G"]), pose_refine=False)


@register("shipped_poses")
def arm_shipped_poses(scan_dir: Path, work: Path, ctx: dict) -> ArmOut:
    """The poses the shipped refinement produced (stored refit), handed over as poses_refined.json with the in-run refinement OFF and frames.jsonl left exported (the linker keeps the exported
    poses, as in B): must reproduce B (validation of the refined-poses path)."""
    return ArmOut(make_variant(scan_dir, work, poses=shipped_refined_poses(scan_dir), sync_frames=False), pose_refine=False)


@register("shipped_poses_sync")
def arm_shipped_poses_sync(scan_dir: Path, work: Path, ctx: dict) -> ArmOut:
    """As shipped_poses but the shipped-refined poses also reach the instance linker (frames.jsonl synced): isolates the effect of linking with refined poses."""
    return ArmOut(make_variant(scan_dir, work, poses=shipped_refined_poses(scan_dir)), pose_refine=False)


# ------------------------------------------------------------------ CLI: run
def run_arm(arm: str, sset: str, scan_dir: Path, out: Path, dump: Path, tag: str, ckpt: str | None, rot_scale: float | None, half_root: Path | None, keep: bool = False,
            learned_correction: bool = True, gravity_anchor: bool = False) -> dict:
    fn = ARMS[arm]
    t0 = time.time()
    sd = Path(scan_dir)
    scene = sd.name
    if rot_scale is not None and rot_scale != 1.0:
        hd = Path(half_root) / scene
        if not (hd / "variant_meta.json").exists():
            make_rot_scaled_scan(sd, hd, rot_scale)
        sd = hd
    if gravity_anchor:
        hd = Path(half_root) / scene
        if not (hd / "variant_meta.json").exists():
            make_gravity_anchored_scan(sd, hd)
        sd = hd
    work = Path(out) / tag / "variants" / f"{sset}_{scene}" / scene          # directory name = scene name (the SAM dump is looked up by it)
    work.parent.mkdir(parents=True, exist_ok=True)
    ctx = {"set": sset, "scene": scene, "source": source_of(sd), "arm": arm, "rot_scale": rot_scale, "gravity_anchor": gravity_anchor}
    ao = fn(sd, work, ctx)
    t_arm = time.time() - t0
    res = run_volume(ao.variant_dir, sset, out, tag, dump, ao.pose_refine, learned_correction, ckpt, ao.kw)
    G = scene_poses(sd)["G"]
    met = {"scene": scene, "arm": arm, "tag": tag, "rot_scale": rot_scale, "pose_in": pose_metrics(res["input_poses"], G), "pose_final": pose_metrics(res["final_poses"], G),
           "depth": depth_metrics(ao.variant_dir), "refine_mode": res["refine_mode"], "arm_seconds": t_arm, "info": ao.info}
    res.update(arm=arm, arm_seconds=round(t_arm, 1), arm_info=ao.info, total_seconds=round(time.time() - t0, 1))
    res.pop("input_poses"), res.pop("final_poses")
    res["pose_err"] = {k: met["pose_final"][k] for k in ("rigid_t_med", "rigid_r_med", "raw_t_med", "raw_r_med")}
    mp = Path(out) / tag / "metrics" / sset / f"{scene}.json"
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(met, default=float))
    if not keep:
        shutil.rmtree(work.parent, ignore_errors=True)
    return res


def cmd_run(a) -> None:
    load_arm_modules()
    if a.arm not in ARMS:
        raise SystemExit(f"unknown arm {a.arm!r}; registered: {sorted(ARMS)}")
    if a.gravity_anchor and a.rot_scale:
        raise SystemExit("--gravity-anchor and --rot-scale are exclusive")
    tag = a.tag or (a.arm if not a.rot_scale else f"{a.arm}_rot{a.rot_scale:g}")
    if a.gravity_anchor and not a.tag:
        tag = f"{a.arm}_grav"
    half_root = a.half_root or (a.out / "half" if a.rot_scale else a.out / "grav" if a.gravity_anchor else None)
    for sset, sd in read_list(a.list, a.shard, a.nshards):
        f = a.out / tag / RUNG / sset / f"{sd.name}.json"
        if f.exists() and "error" not in json.loads(f.read_text()):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            res = run_arm(a.arm, sset, sd, a.out, a.dump, tag, a.ckpt, a.rot_scale, half_root, a.keep, not a.no_learned, a.gravity_anchor)
        except Exception as e:                                                                  # noqa: BLE001
            res = {"scene": sd.name, "set": sset, "rung": RUNG, "tag": tag, "arm": a.arm, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        print(sset, sd.name, tag, "ERROR " + res["error"] if "error" in res else f"ok {res['total_seconds']}s items={len(res['items'])} refine={res['refine_mode']}", flush=True)


def cmd_half(a) -> None:
    for sset, sd in read_list(a.list, a.shard, a.nshards):
        d = a.out / sd.name
        if (d / "variant_meta.json").exists():
            continue
        if a.gravity_anchor:
            make_gravity_anchored_scan(sd, d)
        else:
            make_rot_scaled_scan(sd, d, a.rot_scale)
        print("grav" if a.gravity_anchor else "half", sd.name, flush=True)


# ------------------------------------------------------------------ scoring
def _spec(spec: str) -> tuple[Path, str, str]:
    p = spec.split(":")
    return Path(p[0]), (p[1] if len(p) > 1 and p[1] else RUNG), (p[2] if len(p) > 2 else "raw")


def load_runs(spec: str, scenes, gtinfo) -> dict:
    """volseg_score.load_arm for a DIR[:RUNG[:VAR]] spec, DIR = ROOT/TAG."""
    from eval import volseg_score as VS
    d, rung, var = _spec(spec)
    return VS.load_arm(d.parent, f"{d.name}:{rung}:{var}", scenes, gtinfo)


def boot_gap(item: dict[str, dict[str, np.ndarray]], arm: str, base: str, ceil: str, scenes: list[str], B: int, seed: int = 0) -> tuple[float, float, float]:
    """gap closed = (median_B - median_arm) / (median_B - median_NP) of the per-item strict APE, scene-clustered bootstrap (all three on the same resample)."""
    def med(k, ix):
        x = np.concatenate([item[k][scenes[i]] for i in ix])
        return float(np.median(x))
    full = np.arange(len(scenes))
    g0 = (med(base, full) - med(arm, full)) / (med(base, full) - med(ceil, full))
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(scenes), len(scenes))
        den = med(base, ix) - med(ceil, ix)
        if abs(den) > 1e-9:
            d.append((med(base, ix) - med(arm, ix)) / den)
    return g0, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def score(arms: dict[str, str], scenes: list[tuple[str, str]], gtinfo: dict, stored: str | Path | None = None, boot: int = 2000, var: str = "raw") -> dict:
    """arms: label -> 'DIR[:RUNG[:VAR]]' (DIR = ROOT/TAG written by `run`).  The shipped baseline 'B' and the ceiling 'NP' come from STORED/sam (rung B / NP) unless given in arms.  Common scenes across all
    arms.  Returns {'scenes', 'arms': {label: {item, name, scan: (med, lo, hi, n), d_item_vs_B, d_item_vs_NP, ... gap_closed, runtime}}}."""
    from eval import volseg_score as VS
    specs = dict(arms)
    if stored is not None:
        specs.setdefault("B", f"{Path(stored) / 'sam'}:B:{var}")
        specs.setdefault("NP", f"{Path(stored) / 'sam'}:NP:{var}")
    loaded = {k: load_runs(s, scenes, gtinfo) for k, s in specs.items()}
    common = sorted(set.intersection(*[set(v["scenes"]) for v in loaded.values()]))
    sub = {k: {"scenes": {s: v["scenes"][s] for s in common}} for k, v in loaded.items()}
    U = {(k, kind): VS.units(sub[k], kind) for k in sub for kind in ("item", "name", "scan")}
    out: dict = {"scenes": common, "n_scenes": len(common), "missing_errors": {k: {"missing": v["missing"], "errors": v["errors"]} for k, v in loaded.items()}, "arms": {}}
    for k in sub:
        r: dict = {}
        for kind in ("item", "name", "scan"):
            r[kind] = VS.boot_stat(U[(k, kind)], common, boot)
            for ref in ("B", "NP"):
                r[f"d_{kind}_vs_{ref}"] = None if k == ref or ref not in sub else VS.paired(U[(k, kind)], U[(ref, kind)], common, boot)
        r["bias_item"] = VS.boot_stat(VS.units(sub[k], "item", signed=True), common, boot)
        if k not in ("B", "NP") and "B" in sub and "NP" in sub and len(common):
            r["gap_closed_item"] = boot_gap({kk: U[(kk, "item")] for kk in sub}, k, "B", "NP", common, boot)
        d, rung, _ = _spec(specs[k])
        secs = []
        for sset, sc in scenes:
            f = d / rung / sset / f"{sc}.json"
            if sc in common and f.exists():
                j = json.loads(f.read_text())
                secs.append(float(j.get("total_seconds", j.get("seconds", float("nan")))))
        r["runtime_s_median"] = float(np.median(secs)) if secs else float("nan")
        mdir = d / "metrics"
        if mdir.exists():
            ms = [json.loads(p.read_text()) for p in sorted(mdir.glob("*/*.json")) if p.stem in common]
            r["pose_depth"] = metric_summary(ms, boot) if ms else None
        out["arms"][k] = r
    return out


def metric_summary(ms: list[dict], boot: int = 2000) -> dict:
    """Median over scenes (scene bootstrap CI) of pose-error and depth-error summaries from the metrics jsons."""
    from eval import posefix_poseerr as PE
    o: dict = {"n": len(ms)}
    for which in ("pose_in", "pose_final"):
        for key in ("rigid_t_med", "rigid_r_med", "raw_t_med", "raw_r_med"):
            o[f"{which}_{key}"] = PE.boot_median(np.array([m[which][key] for m in ms]), boot)
    for sub in ("depth", "smooth_depth"):
        for key in ("med_abs_mm", "bias_mm"):
            v = [m["depth"][sub][key] for m in ms if sub in m["depth"]]
            if v:
                o[f"{sub}_{key}"] = PE.boot_median(np.array(v), boot)
    return o


def _f(t, d=1) -> str:
    return "n/a" if t is None or t[-1] == 0 or not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def render_md(res: dict, title: str = "posefix arms") -> str:
    L = [f"# {title}\n", f"Scenes with every arm: {res['n_scenes']} (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. "
         "d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.\n",
         "| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in res["arms"].items():
        gc = r.get("gap_closed_item")
        L.append(f"| {k} | {_f(r['item'])} | {_f(r['d_item_vs_B'])} | {_f(r['d_item_vs_NP'])} | {'' if gc is None else f'{gc[0]:.2f} [{gc[1]:.2f}, {gc[2]:.2f}]'} | {_f(r['name'])} | {_f(r['d_name_vs_B'])} | "
                 f"{_f(r['scan'])} | {_f(r['d_scan_vs_B'])} | {_f(r['bias_item'])} | {r['runtime_s_median']:.0f} |")
    pd = {k: r["pose_depth"] for k, r in res["arms"].items() if r.get("pose_depth")}
    if pd:
        L += ["\n## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean\n",
              "| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |", "|---|---|---|---|---|---|---|---|"]
        for k, m in pd.items():
            L.append(f"| {k} | {_f(m.get('pose_in_rigid_t_med'), 2)} | {_f(m.get('pose_in_rigid_r_med'), 2)} | {_f(m.get('pose_final_rigid_t_med'), 2)} | {_f(m.get('pose_final_rigid_r_med'), 2)} | "
                     f"{_f(m.get('depth_med_abs_mm'), 2)} | {_f(m.get('depth_bias_mm'), 2)} | {_f(m.get('smooth_depth_med_abs_mm'), 2)} |")
    bad = {k: v for k, v in res["missing_errors"].items() if v["missing"] or v["errors"]}
    if bad:
        L.append("\nMissing / errored scenes: " + "; ".join(f"{k}: missing {v['missing']}, errors {v['errors']}" for k, v in bad.items()))
    return "\n".join(L) + "\n"


def cmd_score(a) -> None:
    gtinfo = json.loads(a.gtinfo.read_text())
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.scenes.read_text().splitlines() if ln.strip())]
    arms = dict(sp.split("=", 1) for sp in a.arm)
    res = score(arms, scenes, gtinfo, a.stored, a.boot, a.var)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "score.json").write_text(json.dumps(res, default=float, indent=1))
    (a.out / "score.md").write_text(render_md(res, a.title))
    print((a.out / "score.md").read_text())


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("run")
    p.add_argument("--arm", required=True); p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--dump", type=Path, required=True)
    p.add_argument("--ckpt", default=None); p.add_argument("--no-learned", action="store_true"); p.add_argument("--tag", default=None)
    p.add_argument("--rot-scale", type=float, default=None); p.add_argument("--half-root", type=Path, default=None)
    p.add_argument("--gravity-anchor", action="store_true", help="run on scan copies whose exported poses are re-levelled by the true up (root: --half-root, default OUT/grav; tag ARM_grav)")
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1); p.add_argument("--keep", action="store_true")
    p = sp.add_parser("half")
    p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--rot-scale", type=float, default=0.5)
    p.add_argument("--gravity-anchor", action="store_true", help="make gravity-anchored scan copies instead of rotation-scaled ones")
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1)
    p = sp.add_parser("score")
    p.add_argument("--arm", action="append", default=[], help="LABEL=DIR[:RUNG[:VAR]]  (DIR = ROOT/TAG)"); p.add_argument("--gtinfo", type=Path, required=True)
    p.add_argument("--scenes", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--stored", default=None, help="volseg out dir holding sam/B and sam/NP")
    p.add_argument("--boot", type=int, default=2000); p.add_argument("--var", default="raw"); p.add_argument("--title", default="posefix arms")
    sp.add_parser("list")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        load_arm_modules()
        print("\n".join(sorted(ARMS)))
        return
    {"run": cmd_run, "half": cmd_half, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
