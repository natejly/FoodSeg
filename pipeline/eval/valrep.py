"""VAL repeat captures (docs/VAL_REPEAT.md): two more low-ring (T2) captures of each of the 95 validation plate scenes, a "repeat scan" = the same settled scene scanned again by the same person.

NOTHING IN THE SEALED TREE IS EDITED.  The generator (`synth.batch --lowring T2 --from-settled`, `synth.spec.orbit_poses`, `synth.lowring`, `synth.lowring_batch`, `synth.finalize`) and `eval.confirmcap` / `eval.valcap` run UNCHANGED; this
module installs four small, process-local replacements for the duration of one command (`patched_generator`, restored afterwards: importing this module changes nothing), exactly as `eval.valcap.patched` does for the scene selection:

  spec_hard.orbit_poses     the orbit of the repeat: the real function is run on a RNG proxy (`SplitRng`) whose scan-wide draws (ring elevation, framing distance, arc extent and direction, framing shift, duration) come
                            from a clone of the scene's main stream (= the existing scan's values) and whose per-frame hand-held jitter comes from a fresh stream; the whole path is then rotated about the plate axis by a fresh start
                            azimuth offset.  The real function is also run once on the scene's own main stream, so that every later draw of the sampler (distractors, table, lighting, ...) is exactly the stock one.
  lowring.side_rng          the 8 low-ring frames draw their jitter from a fresh stream (the clutter / rim rules are the unchanged code)
  lowring_batch.compose     as the original, minus the "first 24 poses equal the stock poses" check (they differ by design); records the repeat in spec["lowring"]["valrep"]
  finalize.finalize         finalize with a fresh seed (exported drift realisation, per-frame LiDAR and phone noise, exposure metadata) but with the existing scan's DEVICE parameters: LiDAR parameters (persistent bias field,
                            amplitude, mix, dropout), pose-drift process parameters and phone ISP parameters are replayed from the existing scan's finalize stream; only the phases of the slow exposure / white-balance wander are redrawn

Commands (all CPU except the render itself, which `batch` runs through synth.batch):

  rows    --manifest M --ids L [--out F]      job table rows of the scenes of the list L (the 95 of results/valcap/val_plates_both.txt)
  claim   --manifest M --ids L --out OUT --arms "rep2 rep3" --job ID        one claimable (arm, scene) (exit 1: nothing left); atomic claim dirs under OUT/state, as eval.confirmcap
  cmd     --row ROW --arm rep2 --out OUT --code CODE                        the synth.batch arguments (NUL separated); the worker runs `python -m eval.valrep batch --rep 2 -- ARGS`
  batch   --rep K -- <synth.batch args>     the render of repeat K through synth.batch with the replacements above installed
  finish  --sid S --arm rep2 --out OUT --rc N                               after a render (done / retry / dead), as eval.confirmcap
  qa      --manifest M --ids L --out OUT --rep K [--qa-dir D --gate-dir G]   automatic QA of the repeat scans of the listed scenes -> OUT/qa/repK/<sid>.json
  lists   --manifest M --ids L --out OUT --dest DIR                          val_plates_rep{2,3}_ok.txt, val_plates_3valid.txt, val_plates_ge2valid.txt, val_plates_rep_failed.tsv, valrep_summary.{json,md},
                                                                             val_plates_rep{2,3}_e2only.{txt,json} (scenes whose repeat fails only E2: offending low frames)
  drycheck --manifest M --ids L --dry DRY --dest DIR                         the camera-path gates of the composed specs of the CPU replays (nothing rendered) -> DIR/drycheck.json
  e2cause --manifest M --ids L --out OUT --dest DIR                          what the camera of a repeat that fails E2_near_plane came close to (the analysis of tools.valcap_e2cause) -> val_plates_rep_e2_causes.{json,md}
  readiness --manifest M --ids L --out OUT --dest DIR                        can the unchanged frozen runner / scorer read the repeat scans (layout, counts, scored GT items equal the stock's) -> DIR/readiness.json
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import math
import os
import sys
import types
import zlib
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

from eval import confirmcap as cc
from eval import valcap as vc

S = cc.S
OUT_DEFAULT = f"{S}/valrep"
STOCK_ROOT = f"{cc.NG2}/gen"                       # the settled stock scenes (read-only)
T2_ROOT = f"{S}/valcap/T2"                         # the existing T2 captures (read-only): capture 1 of every scene
LIST_DEFAULT = f"{S}/valcap/lists/val_plates_both.txt"
REPS = (2, 3)
N_STOCK, N_LOW, N_FRAMES = cc.N_STOCK, cc.N_LOW, cc.N_STOCK + cc.N_LOW

REP_TAG = 202612041                                # key of every random stream of this module (distinct from lowring.SIDE_TAG 20261204, HEMI_TAG 20261205, simv2's 20261203)
STREAMS = {"orbit": 0, "azimuth": 1, "side": 2, "phase": 3}
FIN_STRIDE = 1_000_003                             # finalize seed of repeat k = the scene's own seed + FIN_STRIDE * k
CONTROL_REP = 9                                    # validation only (valrep_compare): an independent realisation on the SAME raw frames
N_MACRO_DRAWS, N_FRAME_DRAWS = 9, 5                # draws of synth.spec.orbit_poses (hard preset): 9 scan-wide, then 5 per frame (checked at run time)
AE_PHASE_HI = 6.28                                 # synth.camera.PhoneCamera.sample draws ae_phase as uniform(0, 6.28, 4)
LOWRING_ARM = "T2"
ID_TOL_REL, ID_TOL_ABS = cc.IDENTITY_TOL_REL, cc.IDENTITY_TOL_ABS

# the repeat's scan-wide parameters that are kept from the existing scan (docs/VAL_REPEAT.md section 1) and the ones that are redrawn
HELD_ORBIT = ("ring elevation (and the recipe-v2 elevation profile)", "framing distance", "arc extent and direction", "scan-wide framing shift", "scan duration")
REDRAWN_ORBIT = ("start azimuth", "per-frame hand-held jitter of the 24 orbit frames", "the 8 low-ring frames' jitter")


# ------------------------------------------------------------------------------------------------------------------------ seeds
def sid_key(sid: str) -> int:
    return zlib.crc32(str(sid).encode())


def rep_key(sid: str, rep: int, stream: str) -> list[int]:
    """Seed sequence of one random stream of repeat `rep` of scene `sid` (never shared with the stock generator's streams: another tag and the repeat index are part of the key)."""
    return [sid_key(sid), REP_TAG, int(rep), STREAMS[stream]]


def rep_seed(scene_seed: int, rep: int) -> int:
    """The finalize seed of repeat `rep`: drives `default_rng([seed, scene])` (per-frame noise) and `default_rng([seed, scene, 7])` (drift walk) and `frame_meta`; recorded as gt.json provenance.seed so that the harness
    reconstruction of the true poses (eval.sam3d_synth_drift.gt_poses re-creates the drift walk from provenance.seed) stays exact."""
    return int(scene_seed) + FIN_STRIDE * int(rep)


def rep_arm(rep: int) -> str:
    return f"rep{int(rep)}"


def rep_of_arm(arm: str) -> int:
    if not (arm.startswith("rep") and arm[3:].isdigit()):
        raise ValueError(f"not a repeat arm: {arm!r}")
    return int(arm[3:])


def rot_z(phi: float) -> np.ndarray:
    c, s = math.cos(phi), math.sin(phi)
    R = np.eye(4)
    R[:2, :2] = [[c, -s], [s, c]]
    return R


def wrap_deg(a: float) -> float:
    return float((a + 180.0) % 360.0 - 180.0)


# ------------------------------------------------------------------------------------------------------------------------ the replacements of the generator (process-local)
class SplitRng:
    """Stands in for the Generator that `synth.spec.orbit_poses` draws from.  The first `n_macro` draws (the scan-wide ones, in the function's own order) are served by `macro`, every later one (the per-frame hand-held
    jitter) by `fresh`; the method set is the one the function uses (uniform, normal, choice): any other call is an error, so a change of the sealed function cannot go unnoticed."""

    def __init__(self, macro: np.random.Generator, fresh: np.random.Generator, n_macro: int = N_MACRO_DRAWS):
        self._macro, self._fresh, self._n_macro, self.k = macro, fresh, int(n_macro), 0

    def _src(self):
        self.k += 1
        return self._macro if self.k <= self._n_macro else self._fresh

    def uniform(self, *a, **kw):
        return self._src().uniform(*a, **kw)

    def normal(self, *a, **kw):
        return self._src().normal(*a, **kw)

    def choice(self, *a, **kw):
        return self._src().choice(*a, **kw)

    def __getattr__(self, name):          # only reached for an attribute that does not exist
        raise AttributeError(f"SplitRng: orbit_poses called rng.{name}(), which the repeat orbit does not model")


def clone_rng(rng: np.random.Generator) -> np.random.Generator:
    g = np.random.Generator(type(rng.bit_generator)())
    g.bit_generator.state = copy.deepcopy(rng.bit_generator.state)
    return g


def make_orbit_wrapper(real, sid: str, rep: int, ctx: dict):
    """Replacement for `spec_hard.orbit_poses` (same signature and return value).  Order matters: (1) a clone of the main stream is taken, (2) the REAL function runs on the main stream itself (its result is discarded; this advances the
    scene's main stream exactly as the stock sampler did, so everything drawn after the orbit is the stock scene), (3) the real function runs again on a `SplitRng` (scan-wide draws from the clone = the existing scan's values,
    per-frame jitter from the repeat's own stream), (4) the path is rotated about the plate axis by the repeat's start azimuth offset."""
    def orbit_poses(rng, n, centre, dish_r=None, info=None):
        if dish_r is None:
            raise RuntimeError("valrep: the repeat orbit needs the hard-preset orbit (dish_r given)")
        macro = clone_rng(rng)
        real(rng, n, centre, dish_r=dish_r, info=None)
        split = SplitRng(macro, np.random.default_rng(rep_key(sid, rep, "orbit")))
        inf: dict = {}
        poses, times = real(split, n, centre, dish_r=dish_r, info=inf)
        if split.k != N_MACRO_DRAWS + N_FRAME_DRAWS * int(n):
            raise RuntimeError(f"valrep: orbit_poses made {split.k} draws, expected {N_MACRO_DRAWS + N_FRAME_DRAWS * int(n)} (the sealed function changed?)")
        dphi = float(np.random.default_rng(rep_key(sid, rep, "azimuth")).uniform(0.0, 2.0 * math.pi))
        Rz = rot_z(dphi)
        poses = [Rz @ np.asarray(T, float) for T in poses]
        a0_stock = float(inf["a0"])
        inf.update(a0=a0_stock + dphi, a0_stock=a0_stock, az_offset_rad=dphi)
        ctx["orbit"] = {k: inf[k] for k in ("a0_stock", "az_offset_rad", "sweep", "dist0", "shift0", "duration", "n_ring", "n_top", "v2t")}
        if info is not None:
            info.update(inf)
        return poses, times
    return orbit_poses


def make_side_rng(sid: str, rep: int):
    def side_rng(scene_id):
        if scene_id != sid:
            raise RuntimeError(f"valrep: the side stream was asked for {scene_id}, this process renders {sid}")
        return np.random.default_rng(rep_key(sid, rep, "side"))
    return side_rng


def _same(a, b) -> bool:
    return cc._same(a, b)


def make_compose(sid: str, rep: int, ctx: dict):
    """Replacement for `lowring_batch.compose`: the settled spec with the replay's camera path and lowring / recipe records, as the original, but the replay's first 24 poses are NOT the stock poses (a repeat has its own path).
    What must still hold is checked: arm T2 in add mode with 24 + 8 frames, the recipe of the replay equals the settled scene's, the timestamps of the 24 orbit frames equal the settled ones (the scan duration is a scan-wide
    draw kept from the existing scan).  Returns (spec, record for provenance.lowring)."""
    def compose(settled: dict, replay: dict):
        lr = replay.get("lowring") or {}
        if lr.get("arm") != LOWRING_ARM or lr.get("mode") != "add" or int(lr.get("n_stock", -1)) != N_STOCK:
            raise RuntimeError(f"valrep: the replay's lowring record is not the T2 add record: {({k: lr.get(k) for k in ('arm', 'mode', 'n_stock')})}")
        if ("recipe" in replay or "recipe" in settled) and not _same(replay.get("recipe"), settled.get("recipe")):
            raise RuntimeError("valrep: the recipe of the replay differs from the settled scene's")
        st, rt = np.asarray(settled["camera"]["timestamps"], float), np.asarray(replay["camera"]["timestamps"], float)
        if len(rt) < len(st) or not np.array_equal(rt[: len(st)], st):
            raise RuntimeError("valrep: the timestamps of the orbit frames differ from the settled scene's (the scan duration must be the existing scan's)")
        o = ctx.get("orbit")
        if not o:
            raise RuntimeError("valrep: the repeat orbit was not drawn in this process")
        out = json.loads(json.dumps(settled))
        out["camera"]["c2w"] = replay["camera"]["c2w"]
        out["camera"]["timestamps"] = replay["camera"]["timestamps"]
        for k in ("lowring", "recipe"):
            if k in replay:
                out[k] = replay[k]
            else:
                out.pop(k, None)
        rec_v = {"rep": int(rep), "az_offset_deg": math.degrees(o["az_offset_rad"]), "a0_stock_rad": o["a0_stock"], "a0_rad": o["a0_stock"] + o["az_offset_rad"], "sweep_rad": o["sweep"],
                 "dist0_m": o["dist0"], "duration_s": o["duration"], "held_from_the_existing_scan": list(HELD_ORBIT), "redrawn": list(REDRAWN_ORBIT),
                 "streams": {k: rep_key(sid, rep, k) for k in ("orbit", "azimuth", "side")}}
        out["lowring"]["valrep"] = rec_v
        ctx["compose"] = rec_v
        return out, {"stock_frames_equal": False, "repeat": int(rep), "recipe_equals_settled": "recipe" in replay}
    return compose


def stock_sensor(scene_seed: int, sid: str, noise_profile: str) -> dict:
    """The existing scan's device parameters, replayed from its finalize stream exactly as `synth.finalize._finalize` draws them (LiDAR parameters, then pose-drift process parameters, then the phone camera, all from
    `default_rng([seed, scene number])`, before any per-frame draw)."""
    from synth.camera import PhoneCamera
    from synth.lidar import LidarParams, PoseNoiseParams
    rng = np.random.default_rng([int(scene_seed), int(str(sid).lstrip("s") or 0)])
    lidar = LidarParams.for_profile(noise_profile, rng)
    pn = PoseNoiseParams.sample(rng, noise_profile)
    phone = PhoneCamera.sample(rng)
    return {"lidar": lidar, "pose": {"trans_step_m": pn.trans_step_m, "rot_step_deg": pn.rot_step_deg, "momentum": pn.momentum}, "phone": phone}


def redrawn_phases(sid: str, rep: int) -> tuple:
    return tuple(float(v) for v in np.random.default_rng(rep_key(sid, rep, "phase")).uniform(0.0, AE_PHASE_HI, 4))


def make_finalize(real, sid: str, rep: int, ctx: dict):
    """Replacement for `synth.finalize.finalize` (same signature): fresh seed, the existing scan's device parameters (see the module docstring).  provenance.seed becomes the finalize seed (the harness rebuilds the drift
    from it); provenance.valrep records the scene's own seed and everything that was held or redrawn."""
    def finalize(scene_dir, raw_dir, out, seed=0, keep_hr=False, params=None, provenance=None, pose_noise=True, noise_profile="legacy", overrides=None, recipe=None):
        from synth import finalize as F
        if params is not None:
            raise RuntimeError("valrep: finalize was given explicit LiDAR parameters")
        spec = json.loads((Path(scene_dir) / "spec.json").read_text())
        if spec["scene_id"] != sid:
            raise RuntimeError(f"valrep: finalize of {spec['scene_id']} in the process of {sid}")
        stock = stock_sensor(int(seed), sid, noise_profile)
        rseed = rep_seed(int(seed), rep)
        phases = redrawn_phases(sid, rep)
        phone = replace(stock["phone"], ae_phase=phases)
        prov = dict(provenance or {})
        prov["seed"] = rseed
        prov["valrep"] = {"rep": int(rep), "scene_seed": int(seed), "finalize_seed": rseed, "fin_stride": FIN_STRIDE, "rep_tag": REP_TAG, "held_from_the_existing_scan": ["lidar_params (persistent bias field seed, amplitude, mix, dropout)", "pose_noise (drift process parameters)",
                          "phone_camera (ISP / AE / white-balance parameters except ae_phase)", "scene, camera intrinsics, depth of field"],
                          "redrawn": ["exported pose drift walk and jumps", "per-frame LiDAR noise and dropout draws", "per-frame phone sensor / ISP draws and metering jitter", "ae_phase (slow exposure / white-balance wander)", "recipe-v2 exposure metadata"],
                          "ae_phase": list(phases), "streams": {k: rep_key(sid, rep, k) for k in STREAMS}, "compose": ctx.get("compose")}
        ov = {"lidar": dict((overrides or {}).get("lidar") or {}), "pose": {**stock["pose"], **dict((overrides or {}).get("pose") or {})}}
        old = F.PhoneCamera
        F.PhoneCamera = types.SimpleNamespace(sample=lambda rng, p_degraded=0.2: phone)
        try:
            return real(scene_dir, raw_dir, out, seed=rseed, keep_hr=keep_hr, params=stock["lidar"], provenance=prov, pose_noise=pose_noise, noise_profile=noise_profile, overrides=ov, recipe=recipe)
        finally:
            F.PhoneCamera = old
    return finalize


@contextlib.contextmanager
def patched_generator(sid: str, rep: int, ctx: dict | None = None):
    """Install the four replacements for scene `sid`, repeat `rep`; restore the originals on exit (also after an error)."""
    from synth import finalize as F
    from synth import lowring, lowring_batch, spec_hard
    ctx = {} if ctx is None else ctx
    saved = [(spec_hard, "orbit_poses"), (lowring, "side_rng"), (lowring_batch, "compose"), (F, "finalize")]
    orig = {(m.__name__, a): getattr(m, a) for m, a in saved}
    spec_hard.orbit_poses = make_orbit_wrapper(orig[(spec_hard.__name__, "orbit_poses")], sid, rep, ctx)
    lowring.side_rng = make_side_rng(sid, rep)
    lowring_batch.compose = make_compose(sid, rep, ctx)
    F.finalize = make_finalize(orig[(F.__name__, "finalize")], sid, rep, ctx)
    try:
        yield ctx
    finally:
        for m, a in saved:
            setattr(m, a, orig[(m.__name__, a)])


# ------------------------------------------------------------------------------------------------------------------------ which scenes, commands
def read_ids(path) -> list[str]:
    ids = [ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    bad = [s for s in ids if cc.is_confirm_sid(s) or not vc.is_val_sid(s)]
    if bad:
        raise SystemExit(f"REFUSED: {bad[:3]} are not validation scene ids (CONFIRM and train ids are never touched)")
    return ids


def rows_for(manifest, ids: list[str]) -> list[dict]:
    """Job table rows (eval.confirmcap format) of the listed scenes: the val selection of eval.valcap (accepted PLATE scenes of set val) restricted to `ids`; a listed id the manifest does not select is an error."""
    with vc.patched():
        rows = {r["sid"]: r for r in cc.rows_from_manifest(cc.read_jsonl(manifest))}
    miss = [s for s in ids if s not in rows]
    if miss:
        raise SystemExit(f"REFUSED: scenes of the list that are not accepted validation plate scenes of the manifest: {miss[:5]}")
    return [rows[s] for s in sorted(ids)]


def ref_paths(row: dict, t2_root=T2_ROOT) -> dict:
    sid = row["sid"]
    return {"stock_scan": Path(row["stock_root"]) / "scans" / sid, "settled": Path(row["stock_root"]) / "specs" / sid / "spec.json",
            "t2_scan": Path(t2_root) / "scans" / sid, "t2_spec": Path(t2_root) / "specs" / sid / "spec.json"}


def check_sensor_replay(stock_gt: dict, sid: str, scene_seed: int, noise_profile: str, flags, timestamps, tol=None) -> str | None:
    """Pre-render check (CPU, a second): the replay of the existing scan's finalize stream reproduces the device parameters recorded in the existing T2 / stock gt.json (after the same recipe scalings the finalizer applies)."""
    from synth import simv2
    from synth.lidar import PoseNoiseParams
    st = stock_sensor(scene_seed, sid, noise_profile)
    pn = simv2.scale_pose_noise(PoseNoiseParams(**{**{"enabled": True}, **st["pose"]}), flags, timestamps)
    lid = simv2.tune_lidar(st["lidar"], flags)
    from dataclasses import asdict
    tol = tol or cc.make_tol(ID_TOL_REL, ID_TOL_ABS)
    if not cc._close(lid.record(), stock_gt.get("lidar_params"), tol):
        return "replayed LiDAR parameters differ from the recorded ones"
    if not cc._close(asdict(pn), stock_gt.get("pose_noise"), tol):
        return "replayed pose-noise parameters differ from the recorded ones"
    if not cc._close(st["phone"].to_json(), stock_gt.get("phone_camera"), tol):
        return "replayed phone camera differs from the recorded one"
    return None


def check_row_for_repeat(row: dict, t2_root=T2_ROOT) -> str | None:
    """Cheap pre-render check of one row: the validation / stock checks of eval.valcap, the existing T2 capture is present (the reference every repeat is compared with), and the replay of the existing scan's sensor stream
    reproduces the recorded device parameters (so that no render is spent on a repeat that cannot be made with the same device).  Returns a reason or None."""
    why = vc.check_row_vs_stock_val(row)
    if why:
        return why
    p = ref_paths(row, t2_root)
    for k in ("t2_scan", "t2_spec"):
        f = p[k] / "gt.json" if k == "t2_scan" else p[k]
        if not f.exists():
            return f"the existing T2 capture is missing ({f})"
    try:
        t2gt = cc.read_json(p["t2_scan"] / "gt.json")
        spec = cc.read_json(p["t2_spec"])
        from synth import simv2
        pv = t2gt.get("provenance") or {}
        why = check_sensor_replay(t2gt, row["sid"], int(row["seed"]), pv.get("noise_profile") or "iphone_v2", simv2.flags_of_spec(spec), spec["camera"]["timestamps"])
    except Exception as e:      # noqa: BLE001
        return f"sensor replay check crashed: {type(e).__name__}: {e}"
    return why


def render_args_rep(row: dict, rep: int, out_root, code_dir, blender: str, online_dir: str | None = None, keep_raw: bool = True, settle_only: bool = False) -> list[str]:
    """The synth.batch arguments of the existing T2 capture of the scene (eval.confirmcap.render_args, unchanged) with the output root of repeat `rep`: OUT/repK/{specs,scans,raw}/<sid>."""
    a = cc.render_args(row, LOWRING_ARM, out_root, code_dir, blender, online_dir=online_dir, keep_raw=keep_raw, settle_only=settle_only)
    i = a.index("--root")
    a[i + 1] = f"{out_root}/{rep_arm(rep)}"
    return a


def _opt(args: list[str], name: str) -> str | None:
    return args[args.index(name) + 1] if name in args else None


def batch_main(rep: int, rest: list[str]) -> int:
    """Run `synth.batch` with the replacements installed (one scene per process, as the render worker does)."""
    if rep not in REPS and rep != CONTROL_REP:
        raise SystemExit(f"REFUSED: repeat index {rep} (allowed {REPS})")
    if _opt(rest, "--n") != "1" or _opt(rest, "--start") is None:
        raise SystemExit("REFUSED: one scene per process (--n 1 --start N)")
    sid = f"s{int(_opt(rest, '--start')):06d}"
    if cc.is_confirm_sid(sid) or not vc.is_val_sid(sid):
        raise SystemExit(f"REFUSED: {sid} is not a validation scene id")
    root = _opt(rest, "--root") or ""
    if not os.path.realpath(root).startswith(os.path.realpath(OUT_DEFAULT) + os.sep) and not os.environ.get("VALREP_TEST_ROOT"):
        raise SystemExit(f"REFUSED: --root must be under {OUT_DEFAULT} (got {root})")
    if _opt(rest, "--lowring") != LOWRING_ARM or not _opt(rest, "--from-settled"):
        raise SystemExit("REFUSED: a repeat is a --lowring T2 --from-settled render")
    from synth import batch as B
    with patched_generator(sid, rep):
        sys.argv = ["synth.batch"] + list(rest)
        B.main()
    return 0


# ------------------------------------------------------------------------------------------------------------------------ QA
def _strip_camera(spec: dict) -> dict:
    s = json.loads(json.dumps(spec))
    s["camera"].pop("c2w", None)
    s.pop("lowring", None)
    return s


def check_scene_identity(rep_spec: dict, ref_spec: dict, rep_scan, ref_scan) -> dict:
    """The scene of the repeat is the existing capture's scene: the composed spec equals the existing T2 spec in everything but the camera path (c2w) and the lowring record; the labelled ground-truth surface samples
    (gt/points.npz: xyz and label of every object in its final pose) and the container samples are identical."""
    probs: list[str] = []
    if not _same(_strip_camera(rep_spec), _strip_camera(ref_spec)):
        a, b = _strip_camera(rep_spec), _strip_camera(ref_spec)
        diff = sorted(k for k in set(a) | set(b) if not _same(a.get(k), b.get(k)))
        probs.append(f"spec differs from the existing T2 spec beyond the camera path: {diff}")
    for name in ("points.npz", "container.npz"):
        fa, fb = Path(rep_scan) / "gt" / name, Path(ref_scan) / "gt" / name
        if fa.exists() != fb.exists():
            probs.append(f"gt/{name}: present in only one capture")
            continue
        if fa.exists():
            za, zb = np.load(fa), np.load(fb)
            if sorted(za.files) != sorted(zb.files) or any(not np.array_equal(za[k], zb[k]) for k in za.files):
                probs.append(f"gt/{name} differs from the existing T2 capture")
    return {"ok": not probs, "problems": probs}


PHONE_HELD_EXCEPT = ("ae_phase",)


def check_repeat_sensor(ref_gt: dict, rep_gt: dict, stock_gt: dict, rep: int, tol: dict | None) -> dict:
    """The device is the existing capture's: gt.json scene / container / table / total volume / items / LiDAR parameters / pose-noise parameters equal the existing T2's (round-off tolerance as the sealed list: relative 1e-12,
    absolute 1e-12), the phone camera equals it except the redrawn ae_phase (which must differ), the LiDAR parameters also equal the stock capture's.  The provenance fields that define the scene equal the existing ones; provenance.seed is
    the finalize seed of the repeat (scene seed + FIN_STRIDE * rep) and must differ from the existing one."""
    probs: list[str] = []

    def same(x, y):
        return cc._same(x, y) or (tol is not None and cc._close(x, y, tol))
    for k in cc.GT_SAME_KEYS:
        if k == "phone_camera":
            continue
        if not same(ref_gt.get(k), rep_gt.get(k)):
            probs.append(f"gt.json '{k}' differs from the existing T2 capture")
    pa, pb = dict(ref_gt.get("phone_camera") or {}), dict(rep_gt.get("phone_camera") or {})
    for k in PHONE_HELD_EXCEPT:
        if same(pa.get(k), pb.get(k)):
            probs.append(f"phone_camera.{k} was not redrawn")
        pa.pop(k, None), pb.pop(k, None)
    if not same(pa, pb):
        probs.append("phone_camera differs from the existing T2 capture beyond ae_phase")
    if not same(stock_gt.get("lidar_params"), rep_gt.get("lidar_params")):
        probs.append("lidar_params differ from the stock capture's")
    si, ai = ref_gt.get("items") or [], rep_gt.get("items") or []
    if len(si) != len(ai):
        probs.append("different number of items")
    for x, y in zip(si, ai):
        d = sorted(k for k in set(x) | set(y) if k not in cc.ITEM_VOLATILE and not same(x.get(k), y.get(k)))
        if d:
            probs.append(f"item {x.get('id')}: fields differ from the existing T2 capture: {d}")
    sp, ap = ref_gt.get("provenance") or {}, rep_gt.get("provenance") or {}
    for k in cc.PROV_SAME_KEYS:
        if k != "seed" and not same(sp.get(k), ap.get(k)):
            probs.append(f"provenance '{k}' differs from the existing T2 capture")
    for k in sorted(k for k in sp if k.startswith("settle_")):
        if not same(sp.get(k), ap.get(k)):
            probs.append(f"provenance '{k}' differs from the existing T2 capture")
    scene_seed = ((ap.get("valrep") or {}).get("scene_seed"))
    if scene_seed is None or int(ap.get("seed", -1)) != rep_seed(scene_seed, rep) or ap.get("seed") == sp.get("seed"):
        probs.append(f"provenance.seed {ap.get('seed')} is not the repeat's finalize seed")
    if scene_seed is not None and sp.get("seed") is not None and int(scene_seed) != int(sp["seed"]):
        probs.append("valrep.scene_seed differs from the existing capture's seed")
    lp = rep_gt.get("lidar_params") or {}
    return {"ok": not probs, "problems": probs[:14], "tolerance": tol, "field_seed": lp.get("field_seed"), "bias_amp_m": lp.get("bias_amp_m"), "lo_sigma_m": lp.get("lo_sigma_m"),
            "lidar_params_equal_existing_t2": cc._close(ref_gt.get("lidar_params"), rep_gt.get("lidar_params"), tol), "pose_noise_equal_existing_t2": cc._close(ref_gt.get("pose_noise"), rep_gt.get("pose_noise"), tol)}


def check_repeat_provenance(rep_gt: dict, rep: int) -> dict:
    pr = rep_gt.get("provenance") or {}
    lr = pr.get("lowring") or {}
    v = pr.get("valrep") or {}
    probs = []
    if pr.get("physics") != "reused_settled":
        probs.append(f"physics is {pr.get('physics')!r}, expected 'reused_settled'")
    if lr.get("arm") != LOWRING_ARM:
        probs.append(f"provenance arm {lr.get('arm')!r}")
    if lr.get("stock_frames_equal") is not False or lr.get("repeat") != rep:
        probs.append("the replay did not record the repeat composition")
    if int(lr.get("n_frames", -1)) != N_FRAMES:
        probs.append(f"provenance n_frames {lr.get('n_frames')}")
    if pr.get("noise_profile") != "iphone_v2":
        probs.append(f"noise profile {pr.get('noise_profile')!r}")
    if int(v.get("rep", -1)) != rep:
        probs.append(f"valrep.rep {v.get('rep')!r}, expected {rep}")
    if (rep_gt.get("container") or {}).get("kind") != "plate":
        probs.append("not a plate scene")
    return {"ok": not probs, "problems": probs}


def check_repeat_camera(rep_spec: dict, ref_spec: dict) -> dict:
    """Camera path gates of the existing low-ring capture applied to the repeat (elevation 10-30 deg, recorded 16-24 deg, rim clearance >= 0.19 m, distance <= 0.52 m, camera height >= 0.04 m, 32 frames, 0 dropped), plus the
    numbers that say how the path differs from the existing T2 path: start azimuth offset, and the per-frame camera-centre / viewing-direction difference after undoing that rotation (= the difference of the hand-held jitter)."""
    probs: list[str] = []
    a_c = np.array(rep_spec["camera"]["c2w"], float)
    r_c = np.array(ref_spec["camera"]["c2w"], float)
    lr = rep_spec.get("lowring") or {}
    if a_c.shape[0] != N_FRAMES:
        probs.append(f"repeat spec has {a_c.shape[0]} frames, expected {N_FRAMES}")
    if lr.get("arm") != LOWRING_ARM or lr.get("mode") != "add" or lr.get("n_stock") != N_STOCK or lr.get("n_dropped"):
        probs.append(f"spec['lowring'] is not an intact T2 add record: {({k: lr.get(k) for k in ('arm', 'mode', 'n_stock', 'n_dropped')})}")
    geo = cc.low_frame_geometry(rep_spec) if a_c.shape[0] > N_STOCK else {}
    if geo:
        if geo["el_min"] < cc.LOW_EL_RANGE_DEG[0] or geo["el_max"] > cc.LOW_EL_RANGE_DEG[1]:
            probs.append(f"low frame elevation {geo['el_min']:.1f}..{geo['el_max']:.1f} deg outside {cc.LOW_EL_RANGE_DEG}")
        if geo["records_el"] and (min(geo["records_el"]) < cc.LOW_EL_REC_RANGE_DEG[0] or max(geo["records_el"]) > cc.LOW_EL_REC_RANGE_DEG[1]):
            probs.append(f"recorded low elevation {min(geo['records_el']):.1f}..{max(geo['records_el']):.1f} deg outside {cc.LOW_EL_REC_RANGE_DEG}")
        if geo["pose_vs_record_max_deg"] > cc.LOW_EL_POSE_VS_REC_DEG:
            probs.append(f"pose-derived low elevation differs from the generator record by {geo['pose_vs_record_max_deg']:.1f} deg")
        if geo["rim_clear_min"] < cc.RIM_CLEAR_MIN_M:
            probs.append(f"nearest dish rim {geo['rim_clear_min']:.3f} m from a low camera (< {cc.RIM_CLEAR_MIN_M})")
        if geo["dist_max"] > cc.DIST_MAX_M:
            probs.append(f"low camera distance {geo['dist_max']:.3f} m > {cc.DIST_MAX_M}")
        if geo["cam_z_min"] < cc.CAM_Z_MIN_M:
            probs.append(f"camera height {geo['cam_z_min']:.3f} m < {cc.CAM_Z_MIN_M}")
    out = {"ok": not probs, "problems": probs, "geometry": {k: v for k, v in geo.items() if k != "records_el"}, "n_moved": sum(1 for f in (lr.get("frames") or []) if f.get("az_shift_deg")),
           "n_raised_for_rim": lr.get("n_raised_for_rim"), "n_blocked_first_choice": lr.get("n_blocked_first_choice")}
    v = lr.get("valrep") or {}
    if "az_offset_deg" in v:
        out["az_offset_deg"] = wrap_deg(float(v["az_offset_deg"]))
    if a_c.shape == r_c.shape and "az_offset_deg" in v:
        Rinv = rot_z(-math.radians(float(v["az_offset_deg"])))
        d_pos, d_ang = [], []
        for Ta, Tr in zip(a_c, r_c):
            Tb = Rinv @ Ta
            d_pos.append(float(np.linalg.norm(Tb[:3, 3] - Tr[:3, 3]) * 1e3))
            c = float(np.clip(Tb[:3, 2] @ Tr[:3, 2], -1.0, 1.0))
            d_ang.append(math.degrees(math.acos(c)))
        d_pos, d_ang = np.array(d_pos), np.array(d_ang)
        out["path_diff_after_derotation"] = {"pos_mm_median": float(np.median(d_pos)), "pos_mm_max": float(d_pos.max()), "view_dir_deg_median": float(np.median(d_ang)), "view_dir_deg_max": float(d_ang.max()),
                                             "pos_mm_median_orbit": float(np.median(d_pos[:N_STOCK])), "pos_mm_median_low": float(np.median(d_pos[N_STOCK:]))}
    return out


def drift_series(scan) -> dict:
    """Exported-pose drift of a scan in the world (Blender) frame: D_i = W2A^-1 (E_i G_i^-1) W2A per frame (translation, rotation matrix); E exported (frames.jsonl), G true (spec)."""
    from eval.gsr_common import spec_gt_poses
    scan = Path(scan)
    g = json.loads((scan / "gt.json").read_text())
    W = np.array(g["world_to_arkit"], float)
    G = spec_gt_poses(scan)
    E = np.array([json.loads(ln)["transform"] for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
    Wi = np.linalg.inv(W)
    D = np.array([Wi @ e @ np.linalg.inv(gg) @ W for e, gg in zip(E, G)])
    return {"t": D[:, :3, 3], "R": D[:, :3, :3]}


def rot_angle_deg(Ra: np.ndarray, Rb: np.ndarray) -> float:
    return math.degrees(math.acos(float(np.clip((np.trace(Ra.T @ Rb) - 1.0) / 2.0, -1.0, 1.0))))


def drift_pair(a: dict, b: dict) -> dict:
    """How different two drift realisations are, frame by frame (same time stamps): translation difference (mm) and rotation difference (deg) of the drift transforms, over the first 24 (orbit) and the last 8 (low) frames;
    next to the size of each drift (translation norm, rotation angle)."""
    n = min(len(a["t"]), len(b["t"]))
    dt = np.linalg.norm(a["t"][:n] - b["t"][:n], axis=1) * 1e3
    dr = np.array([rot_angle_deg(a["R"][i], b["R"][i]) for i in range(n)])
    ta, tb = np.linalg.norm(a["t"][:n], axis=1) * 1e3, np.linalg.norm(b["t"][:n], axis=1) * 1e3
    ra = np.array([rot_angle_deg(np.eye(3), a["R"][i]) for i in range(n)])
    rb = np.array([rot_angle_deg(np.eye(3), b["R"][i]) for i in range(n)])
    m = lambda x: float(np.median(x)) if len(x) else None      # noqa: E731
    return {"n": n, "trans_diff_mm_median": m(dt), "trans_diff_mm_max": float(dt.max()), "rot_diff_deg_median": m(dr), "rot_diff_deg_max": float(dr.max()),
            "trans_diff_mm_median_orbit": m(dt[:N_STOCK]), "rot_diff_deg_median_orbit": m(dr[:N_STOCK]), "trans_a_mm_median": m(ta), "trans_b_mm_median": m(tb), "rot_a_deg_median": m(ra), "rot_b_deg_median": m(rb)}


def mean_luminance(scan, n: int = N_FRAMES) -> float:
    from PIL import Image
    v = []
    for i in range(n):
        with Image.open(Path(scan) / "rgb" / f"{i:06d}.jpg") as im:
            v.append(float(np.asarray(im.convert("L"), np.float32).mean()))
    return float(np.mean(v))


def noise_stats(scan, n: int = N_FRAMES) -> dict:
    """Marginal statistics of the simulated depth error of a capture (noisy minus noise-free depth over the pixels that have a noise-free depth): std of the confidence-2 pixels, share of confidence < 2 pixels."""
    sd, lo, nz = [], [], []
    for i in range(n):
        fp = cc.frame_paths(Path(scan), i)
        d, c, z = (np.fromfile(fp["depth"], "<f4"), np.fromfile(fp["conf"], np.uint8), np.fromfile(fp["depth_clean"], "<f4"))
        ok = z > 0
        hi = ok & (c == 2)
        if hi.any():
            sd.append(float(np.std(d[hi] - z[hi])))
        lo.append(float((c[ok] < 2).mean()) if ok.any() else 0.0)
        nz.append(float(np.mean(np.abs(d[ok] - z[ok]))) if ok.any() else 0.0)
    return {"resid_std_conf2_mm_median": float(np.median(sd) * 1e3) if sd else None, "low_conf_share_mean": float(np.mean(lo)), "abs_resid_mm_mean": float(np.mean(nz) * 1e3)}


def capture_pair_rep(rep_scan, ref_scan, with_images: bool = True) -> dict:
    """Informational numbers of one repeat against the existing T2 capture (not gates): drift realisations, exposure (scene-mean luminance ratio) and the marginal depth-noise statistics of both."""
    out: dict = {}
    da, db = drift_series(rep_scan), drift_series(ref_scan)
    out["drift"] = drift_pair(da, db)
    if with_images:
        la, lb = mean_luminance(rep_scan), mean_luminance(ref_scan)
        out["luminance_ratio_rep_over_t2"] = la / max(lb, 1e-6)
        out["noise_rep"], out["noise_t2"] = noise_stats(rep_scan), noise_stats(ref_scan)
    return out


def qa_rep(row: dict, out_root, rep: int, manifest_row: dict | None = None, gt_pose: bool = True, qa_gate_dir=None, identity_tol: dict | None = None, t2_root=T2_ROOT, pair: bool = True) -> dict:
    """Automatic QA of ONE repeat capture (scene, rep): `ok` iff every gate passed; `reasons` lists every failure (nothing is dropped silently).  The existing T2 / stock captures of the scene are already valid (they are the 95 of
    val_plates_both.txt) and are only read as the reference.  Gates: scan present, error rows, files (32 frames, every per-frame file present, JPEG / PNG decode), scene identity, device identity (sensor / provenance), camera path
    gates, GT-pose gate, synth.qa_gate.  Informational: how the repeat differs from the existing T2 (`capture_pair`)."""
    import traceback
    sid, arm = row["sid"], rep_arm(rep)
    p = ref_paths(row, t2_root)
    scan = Path(out_root) / arm / "scans" / sid
    res: dict = {"sid": sid, "rep": rep, "arm": arm, "recipe": row.get("recipe") or "v1", "checks": {}, "identity_tolerance": identity_tol}
    ch = res["checks"]

    def run(name, fn):
        try:
            ch[name] = fn()
        except Exception as e:      # noqa: BLE001
            ch[name] = {"ok": False, "problems": [f"check crashed: {type(e).__name__}: {e}"], "trace": traceback.format_exc()[-600:]}
    ch["error_rows"] = cc.check_error_rows(out_root, arm, sid)
    if not (scan / "gt.json").exists():
        ch["scan_present"] = {"ok": False, "problems": [cc.dead_reason(out_root, arm, sid) or "no scan"]}
    else:
        ch["scan_present"] = {"ok": True, "problems": []}
        run("files", lambda: cc.check_files(scan, N_FRAMES))
        rg, tg, sg = cc.read_json(scan / "gt.json"), cc.read_json(p["t2_scan"] / "gt.json"), cc.read_json(p["stock_scan"] / "gt.json")
        rs, ts = cc.read_json(Path(out_root) / arm / "specs" / sid / "spec.json"), cc.read_json(p["t2_spec"])
        run("scene_identity", lambda: check_scene_identity(rs, ts, scan, p["t2_scan"]))
        run("sensor_identity", lambda: check_repeat_sensor(tg, rg, sg, rep, identity_tol))
        run("provenance", lambda: check_repeat_provenance(rg, rep))
        run("camera_path", lambda: check_repeat_camera(rs, ts))
        if gt_pose:
            run("gt_pose", lambda: cc.check_gt_pose(scan))
        if qa_gate_dir is not None:
            def gate():
                f = next((q for q in (Path(qa_gate_dir) / f"{sid}.json", Path(qa_gate_dir) / f"qa_{sid}.json") if q.exists()), Path(qa_gate_dir) / f"{sid}.json")
                if not f.exists():
                    return {"ok": False, "problems": ["synth.qa_gate has not run on the scan"]}
                q = cc.read_json(f)
                st = q.get("status") or q.get("verdict")
                return {"ok": st != "fail", "status": st, "failed": q.get("failed") or [], "problems": [] if st != "fail" else [f"synth.qa_gate on the repeat scan: {q.get('failed')}"], "warned": q.get("warned")}
            run("qa_gate", gate)
        if pair and ch["files"]["ok"]:
            try:
                res["capture_pair"] = capture_pair_rep(scan, p["t2_scan"])
            except Exception as e:      # noqa: BLE001
                res["capture_pair"] = {"error": f"{type(e).__name__}: {e}"}
    res["reasons"] = [f"{k}: {pr}" for k, v in ch.items() if not v.get("ok") for pr in (v.get("problems") or ["failed"])]
    res["ok"] = all(v.get("ok") for v in ch.values())
    return res


def failed_gates_rep(q: dict) -> list[str]:
    return sorted(set(((q.get("checks") or {}).get("qa_gate") or {}).get("failed") or []))


def failure_class_rep(q: dict | None, dead: bool = False) -> str:
    """pass | e2_only (the ONLY failed gate is synth.qa_gate E2_near_plane: the only reason in the record) | e2_plus_other | no_scan (render failed / dead) | other | pending (no QA record, not dead)."""
    if q is None:
        return "no_scan" if dead else "pending"
    if q.get("ok"):
        return "pass"
    if ((q.get("checks") or {}).get("scan_present") or {}).get("ok") is False:
        return "no_scan"
    gates, reasons = failed_gates_rep(q), q.get("reasons") or []
    if cc.E2_GATE in gates:
        return "e2_only" if gates == [cc.E2_GATE] and len(reasons) == 1 else "e2_plus_other"
    return "other"


# ------------------------------------------------------------------------------------------------------------------------ lists
def _quant(v):
    return cc._quant([float(x) for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))])


def capture_pair_summary(qas: list[dict]) -> dict:
    cp = [q["capture_pair"] for q in qas if isinstance(q.get("capture_pair"), dict) and "drift" in q["capture_pair"]]
    cam = [q["checks"]["camera_path"] for q in qas if "camera_path" in q.get("checks", {})]
    pd = [c["path_diff_after_derotation"] for c in cam if "path_diff_after_derotation" in c]
    return {"n_repeats": len(cp),
            "start_azimuth_offset_abs_deg": _quant([abs(c["az_offset_deg"]) for c in cam if "az_offset_deg" in c]),
            "path_diff_after_derotation_pos_mm_median": _quant([d["pos_mm_median"] for d in pd]), "path_diff_after_derotation_view_dir_deg_median": _quant([d["view_dir_deg_median"] for d in pd]),
            "drift_trans_diff_mm_median": _quant([c["drift"]["trans_diff_mm_median"] for c in cp]), "drift_rot_diff_deg_median": _quant([c["drift"]["rot_diff_deg_median"] for c in cp]),
            "drift_trans_mm_median_repeat": _quant([c["drift"]["trans_a_mm_median"] for c in cp]), "drift_trans_mm_median_existing_t2": _quant([c["drift"]["trans_b_mm_median"] for c in cp]),
            "drift_rot_deg_median_repeat": _quant([c["drift"]["rot_a_deg_median"] for c in cp]), "drift_rot_deg_median_existing_t2": _quant([c["drift"]["rot_b_deg_median"] for c in cp]),
            "luminance_ratio_rep_over_t2": _quant([c.get("luminance_ratio_rep_over_t2") for c in cp]),
            "resid_std_conf2_mm_median_repeat": _quant([c["noise_rep"]["resid_std_conf2_mm_median"] for c in cp if "noise_rep" in c]),
            "resid_std_conf2_mm_median_existing_t2": _quant([c["noise_t2"]["resid_std_conf2_mm_median"] for c in cp if "noise_t2" in c]),
            "low_conf_share_repeat": _quant([c["noise_rep"]["low_conf_share_mean"] for c in cp if "noise_rep" in c]),
            "low_conf_share_existing_t2": _quant([c["noise_t2"]["low_conf_share_mean"] for c in cp if "noise_t2" in c])}


def build_lists(ids: list[str], mrows: dict, qa_root, out_root, reps=REPS, identity_tol: dict | None = None) -> tuple[dict, dict]:
    """Lists and summary: a pure function of the ids, the manifest rows and the per-scene QA JSONs (OUT/qa/repK/<sid>.json) and dead markers.  The existing T2 capture of every listed scene is valid by construction
    (val_plates_both.txt), so a scene has 1 + (number of passing repeats) valid T2 captures."""
    qa_root = Path(qa_root)
    per: dict = {}
    qas: list[dict] = []
    digest = []
    for sid in sorted(ids):
        r = mrows.get(sid) or {}
        v: dict = {"recipe": r.get("recipe_requested") or r.get("recipe") or "v1", "layout": r.get("layout"), "stratum": r.get("stratum"), "n_items": len(r.get("items") or [])}
        n_ok = 0
        for k in reps:
            f = qa_root / rep_arm(k) / f"{sid}.json"
            dead = cc.dead_path(out_root, rep_arm(k), sid).exists()
            q = json.loads(f.read_text()) if f.exists() else None
            if q is not None:
                cc.check_qa_tolerance(q, identity_tol)
                digest.append(cc.sha256_text(f.read_text()))
                qas.append(q)
            cls = failure_class_rep(q, dead)
            v[rep_arm(k)] = {"class": cls, "ok": bool(q and q.get("ok")), "reasons": (q or {}).get("reasons") or ([cc.dead_reason(out_root, rep_arm(k), sid)] if dead else [])}
            n_ok += int(v[rep_arm(k)]["ok"])
        v["n_valid_t2_captures"] = 1 + n_ok
        per[sid] = v
    lists = {f"val_plates_{rep_arm(k)}_ok.txt": [s for s in sorted(per) if per[s][rep_arm(k)]["ok"]] for k in reps}
    lists["val_plates_3valid.txt"] = [s for s in sorted(per) if per[s]["n_valid_t2_captures"] == 1 + len(reps)]
    lists["val_plates_ge2valid.txt"] = [s for s in sorted(per) if per[s]["n_valid_t2_captures"] >= 2]
    fails = [{"scene": s, "rep": k, "class": per[s][rep_arm(k)]["class"], "reasons": per[s][rep_arm(k)]["reasons"]} for s in sorted(per) for k in reps if not per[s][rep_arm(k)]["ok"]]
    by_rep = {rep_arm(k): {"classes": dict(sorted(Counter(per[s][rep_arm(k)]["class"] for s in per).items())), "n_pass": sum(per[s][rep_arm(k)]["ok"] for s in per)} for k in reps}
    byn = Counter(per[s]["n_valid_t2_captures"] for s in per)
    summary = {"definition": "scene = one of the listed validation plate scenes (existing T2 capture valid); repeat k passes iff every gate of eval.valrep.qa_rep passes; valid T2 captures of a scene = 1 (the existing one) + passing repeats",
               "identity_tolerance": identity_tol, "n_scenes": len(per), "by_rep": by_rep, "n_valid_t2_captures_distribution": {str(k): byn[k] for k in sorted(byn)}, "n_3valid": len(lists["val_plates_3valid.txt"]),
               "n_ge2valid": len(lists["val_plates_ge2valid.txt"]), "n_failed_repeats": len(fails), "failures": fails,
               "failure_classes": dict(sorted(Counter(f["class"] for f in fails).items())),
               "by_recipe": {rec: {"n": sum(per[s]["recipe"] == rec for s in per), "repeats_failed": sum(not per[s][rep_arm(k)]["ok"] for s in per if per[s]["recipe"] == rec for k in reps)} for rec in sorted({per[s]["recipe"] for s in per})},
               "capture_pair": capture_pair_summary(qas), "inputs_digest": cc.sha256_text("\n".join(sorted(digest))), "scenes": per}
    return lists, summary


def failed_tsv(summary: dict) -> str:
    return "scene\trep\tclass\treason\n" + "".join(f"{f['scene']}\t{f['rep']}\t{f['class']}\t{'; '.join(f['reasons'])[:300]}\n" for f in summary["failures"])


def summary_markdown(sm: dict) -> str:
    L = ["# VAL repeat captures: lists and counts", "", sm["definition"], "",
         f"* scenes: {sm['n_scenes']}; repeats rendered per scene: {len(sm['by_rep'])} (rep2, rep3); failed repeats: {sm['n_failed_repeats']} ({sm['failure_classes']})",
         f"* scenes with 3 valid T2 captures (the existing one + both repeats): **{sm['n_3valid']}**; with at least 2: **{sm['n_ge2valid']}**; distribution of the number of valid captures: {sm['n_valid_t2_captures_distribution']}", ""]
    for arm, v in sm["by_rep"].items():
        L.append(f"* {arm}: {v['n_pass']} pass; classes {v['classes']}")
    L += ["", "## Failures (repeat, class, reason)", ""]
    L += [f"* {f['scene']} {rep_arm(f['rep'])}: {f['class']}: {'; '.join(f['reasons'])[:240]}" for f in sm["failures"]] or ["* none"]
    L += ["", "## How the repeats differ from the existing T2 captures (per-repeat quantiles over the scenes)", ""]
    for k, v in sm["capture_pair"].items():
        L.append(f"* {k}: {v if not isinstance(v, dict) else {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()}}")
    return "\n".join(L) + "\n"


SCENE_TABLE_COLS = ("scene", "rep", "recipe", "layout", "stratum", "n_items", "class", "ok", "az_offset_deg", "e2_min_clean_depth_m", "n_moved_low", "n_raised_low", "path_pos_diff_mm_median", "path_view_dir_diff_deg_median",
                    "drift_trans_diff_mm_median", "drift_rot_diff_deg_median", "drift_trans_mm_median", "luminance_ratio_rep_over_t2", "reasons")


def scene_table(ids: list[str], mrows: dict, qa_root, gate_root=None, reps=REPS) -> str:
    """One line per (scene, repeat): class, start azimuth offset, the smallest noise-free depth of the repeat (synth.qa_gate E2, when the gate JSON exists), the numbers of how the repeat differs from the existing T2."""
    def f(x, nd=4):
        return "" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))
    L = ["\t".join(SCENE_TABLE_COLS)]
    for sid in sorted(ids):
        m = mrows.get(sid) or {}
        for k in reps:
            fq = Path(qa_root) / rep_arm(k) / f"{sid}.json"
            q = json.loads(fq.read_text()) if fq.exists() else None
            cam = ((q or {}).get("checks") or {}).get("camera_path") or {}
            cp = (q or {}).get("capture_pair") or {}
            dr = cp.get("drift") or {}
            pd = cam.get("path_diff_after_derotation") or {}
            e2 = None
            if gate_root and (Path(gate_root) / rep_arm(k) / f"{sid}.json").exists():
                e2 = (((json.loads((Path(gate_root) / rep_arm(k) / f"{sid}.json").read_text()).get("checks") or {}).get(cc.E2_GATE)) or {}).get("depth_clean_min_m")
            dead = cc.dead_path(Path(qa_root).parent, rep_arm(k), sid).exists()
            L.append("\t".join([sid, rep_arm(k), str(m.get("recipe_requested") or m.get("recipe") or "v1"), str(m.get("layout") or ""), str(m.get("stratum") or ""), str(len(m.get("items") or [])), failure_class_rep(q, dead), "1" if q and q.get("ok") else "0",
                                f(cam.get("az_offset_deg"), 2), f(e2), f(cam.get("n_moved"), 0), f(cam.get("n_raised_for_rim"), 0), f(pd.get("pos_mm_median"), 2), f(pd.get("view_dir_deg_median"), 3), f(dr.get("trans_diff_mm_median"), 2),
                                f(dr.get("rot_diff_deg_median"), 3), f(dr.get("trans_a_mm_median"), 2), f(cp.get("luminance_ratio_rep_over_t2"), 4), "; ".join((q or {}).get("reasons") or [])[:200]]))
    return "\n".join(L) + "\n"


def e2_causes_rep(ids: list[str], mrows: dict, qa_root, out_root, reps=REPS) -> dict:
    """WHAT did the camera of a failing repeat come close to?  For every repeat whose gate verdict includes E2_near_plane, the frames below the fail threshold are classified with the scene's labelled ground-truth samples
    (the unchanged analysis of tools.valcap_e2cause: food item, dish rim / well, table object, table, mat), and the object and the camera geometry of the deciding frame are recorded.  Numbers only."""
    from tools import valcap_e2cause as E
    scenes: dict = {}
    for k in reps:
        for sid in sorted(ids):
            f = Path(qa_root) / rep_arm(k) / f"{sid}.json"
            if not f.exists():
                continue
            q = json.loads(f.read_text())
            cls = failure_class_rep(q)
            if cls not in ("e2_only", "e2_plus_other"):
                continue
            scan = Path(out_root) / rep_arm(k) / "scans" / sid
            try:
                rec = E.scene_record(sid, scan, cc.read_json(Path(out_root) / rep_arm(k) / "specs" / sid / "spec.json"), E.FAIL_M)
            except Exception as e:      # noqa: BLE001
                scenes[f"{rep_arm(k)}/{sid}"] = {"class": cls, "error": f"{type(e).__name__}: {e}"}
                continue
            pf = E.primary(rec)
            r = mrows.get(sid) or {}
            scenes[f"{rep_arm(k)}/{sid}"] = {
                "class": cls, "recipe": r.get("recipe_requested") or r.get("recipe") or "v1", "primary_cause": pf["cause"] if pf else None, "n_offending_frames": len(rec["frames"]), "n_distractors": rec["n_distractors"],
                "distractors": [{"name": d["name"], "top_m": d["top_m"], "radius_m": d["radius_m"]} for d in rec["distractors"]],
                "frames": [{"frame": x["frame"], "kind": x["kind"], "min_depth_m": x["min_depth_m"], "cause": x["cause"], "majority_cause": x["majority_cause"], "object": (x["object"] or {}).get("name") or (x["object"] or {}).get("kind"),
                            "object_top_m": (x["object"] or {}).get("top_m"), "camera_height_m": x["camera"]["height_m"], "camera_radius_m": x["camera"]["radius_m"], "radial_gap_m": x["radial_gap_camera_minus_point_m"]} for x in rec["frames"]]}
    ok = {k: v for k, v in scenes.items() if "error" not in v}
    fr = [f for v in ok.values() for f in v["frames"]]
    return {"threshold_m": E.FAIL_M, "n_failing_repeats": len(scenes), "n_analysed": len(ok), "errors": {k: v["error"] for k, v in scenes.items() if "error" in v},
            "primary_cause_counts": dict(sorted(Counter(v["primary_cause"] for v in ok.values()).items(), key=lambda kv: (-kv[1], str(kv[0])))),
            "frame_cause_counts": dict(sorted(Counter(f["cause"] for f in fr).items(), key=lambda kv: (-kv[1], kv[0]))), "frame_kind_counts": dict(sorted(Counter(f["kind"] for f in fr).items())),
            "table_object_counts": dict(sorted(Counter(f["object"] for f in fr if f["cause"] == "table_object").items(), key=lambda kv: (-kv[1], str(kv[0])))), "scenes": scenes}


def e2_causes_markdown(res: dict) -> str:
    L = ["# E2_near_plane in the repeat captures: what did the camera come close to?", "",
         f"* failing repeats with an E2 verdict: {res['n_failing_repeats']} (analysed {res['n_analysed']}); deciding cause per repeat: {res['primary_cause_counts']}; per offending frame: {res['frame_cause_counts']}; frame kinds: {res['frame_kind_counts']}",
         f"* table objects behind the offending frames: {res['table_object_counts']}", "", "| repeat / scene | class | frame | min depth (m) | cause | object | object top (m) | camera height (m) | camera radius (m) |", "|---|---|---|---|---|---|---|---|---|"]
    for k, v in res["scenes"].items():
        for f in v.get("frames", []):
            L.append(f"| {k} | {v['class']} | {f['frame']} ({f['kind'].replace('_frame', '')}) | {f['min_depth_m']:.4f} | {f['cause']} | {f['object'] or ''} | {('%.3f' % f['object_top_m']) if f['object_top_m'] is not None else ''} | {f['camera_height_m']:.3f} | {f['camera_radius_m']:.3f} |")
    return "\n".join(L) + "\n"


def readiness(rows: list[dict], out_root, reps=REPS) -> dict:
    """Can the UNCHANGED frozen runner / scorer read the repeat scans?  The checks of `eval.valdev_prep.check` applied to (stock capture, repeat) of every listed scene and every repeat that has a scan: the scan layout and frame
    counts (`eval.frozen_seal.check_scan`, 32 frames), the per-frame GT masks and `instances.json`, `gt/points.npz`, and the scored ground-truth items identical to the stock capture's (`eval.frozen_score.check_truth_equal`, the
    scorer's M0).  Existence, counts and small json comparisons only; nothing is run on the scans."""
    from eval import frozen_score as FS
    from eval import frozen_seal as FSEAL
    probs: dict = {}
    n = 0
    for r in rows:
        sid = r["sid"]
        st = Path(r["stock_root"]) / "scans" / sid
        for k in reps:
            d = Path(out_root) / rep_arm(k) / "scans" / sid
            if not (d / "gt.json").exists():
                continue
            n += 1
            pr = [f"repeat: {p}" for p in FSEAL.check_scan(d, N_FRAMES)]
            if FSEAL.n_files(d / "gt" / "masks", ".png") != N_FRAMES:
                pr.append(f"gt/masks holds {FSEAL.n_files(d / 'gt' / 'masks', '.png')} png files, expected {N_FRAMES}")
            for f in ("gt/masks/instances.json", "gt/points.npz"):
                if not (d / f).is_file():
                    pr.append(f"{f} missing")
            if not pr:
                try:
                    FS.check_truth_equal(FS.load_gt(st), FS.load_gt(d), sid)
                except Exception as e:      # noqa: BLE001
                    pr.append("gt check: " + repr(e)[:200])
            if pr:
                probs[f"{rep_arm(k)}/{sid}"] = pr
    return {"n_scans_checked": n, "n_with_problems": len(probs), "ok": not probs, "problems": probs}


def drycheck(rows: list[dict], dry_root, reps=REPS, t2_root=T2_ROOT, row_check: bool = False) -> dict:
    """What the CPU replay (`batch --settle-only`, nothing rendered) says about every (scene, repeat): the composed spec exists, equals the existing T2 spec beyond the camera path, and passes the camera-path gates
    (the low frames' elevation / rim clearance / distance / height; 32 frames, none dropped).  Numbers about the planned camera path only; E2 (a frame too close to an object) needs the render."""
    out: dict = {}
    row_problems: dict = {}
    for r in rows:
        sid = r["sid"]
        t2 = ref_paths(r, t2_root)["t2_spec"]
        if row_check:                       # the claim-time check (stock scan, existing T2 capture present, sensor replay equals the recorded device): a scene that fails it would be marked dead at claim time
            why = check_row_for_repeat(r, t2_root)
            if why:
                row_problems[sid] = why
        for k in reps:
            f = Path(dry_root) / rep_arm(k) / "specs" / sid / "spec.json"
            e: dict = {"composed": f.exists()}
            if f.exists() and t2.exists():
                rs, ts = cc.read_json(f), cc.read_json(t2)
                cam = check_repeat_camera(rs, ts)
                e.update(camera_ok=cam["ok"], problems=cam["problems"], az_offset_deg=cam.get("az_offset_deg"), geometry=cam["geometry"], n_moved=cam["n_moved"], n_raised_for_rim=cam["n_raised_for_rim"],
                         n_blocked_first_choice=cam["n_blocked_first_choice"], path_diff=cam.get("path_diff_after_derotation"), spec_equal_beyond_camera=_same(_strip_camera(rs), _strip_camera(ts)))
            out[f"{rep_arm(k)}/{sid}"] = e
    n = len(out)
    return {"n": n, "composed": sum(v["composed"] for v in out.values()), "camera_ok": sum(bool(v.get("camera_ok")) for v in out.values()), "spec_equal_beyond_camera": sum(bool(v.get("spec_equal_beyond_camera")) for v in out.values()),
            "problems": {k: v["problems"] for k, v in out.items() if v.get("problems")}, "not_composed": sorted(k for k, v in out.items() if not v["composed"]), "row_check_run": bool(row_check), "row_check_problems": row_problems,
            "az_offset_abs_deg": _quant([abs(v["az_offset_deg"]) for v in out.values() if v.get("az_offset_deg") is not None]), "scenes": out}


def e2only_rep(ids: list[str], qa_root, out_root, rep: int, n_stock: int = N_STOCK) -> tuple[str, dict]:
    """For one repeat: the scenes whose repeat fails ONLY synth.qa_gate E2_near_plane, with the offending frames (smallest noise-free depth below the gate's fail threshold) and each frame's minimum depth; `scene<TAB>frame,frame`
    for the offending LOW frames (24-31, the format of the sealed run's E2-only list: a later analysis can drop those frames), orbit frames (0-23) listed in the JSON only.  Numbers only."""
    scenes: dict = {}
    for sid in sorted(ids):
        f = Path(qa_root) / rep_arm(rep) / f"{sid}.json"
        if not f.exists():
            continue
        q = json.loads(f.read_text())
        if failure_class_rep(q) != "e2_only":
            continue
        mins = cc.per_frame_clean_min(Path(out_root) / rep_arm(rep) / "scans" / sid)
        off = [{"frame": i, "kind": "orbit_frame" if i < n_stock else "low_frame", "min_clean_depth_m": m} for i, m in enumerate(mins) if m is not None and m < cc.E2_FAIL_M]
        valid = [m for m in mins if m is not None]
        scenes[sid] = {"n_frames": len(mins), "scene_min_clean_depth_m": min(valid) if valid else None, "n_offending_frames": len(off), "n_offending_low_frames": sum(o["kind"] == "low_frame" for o in off), "offending_frames": off}
    txt = "".join(f"{s}\t{','.join(str(o['frame']) for o in v['offending_frames'] if o['kind'] == 'low_frame')}\n" for s, v in scenes.items() if v["n_offending_low_frames"])
    return txt, {"rep": rep, "threshold_m": cc.E2_FAIL_M, "n_scenes": len(scenes), "scenes_without_offending_low_frame": [s for s, v in scenes.items() if not v["n_offending_low_frames"]],
                 "scenes_with_offending_orbit_frame": [s for s, v in scenes.items() if v["n_offending_frames"] > v["n_offending_low_frames"]], "scenes": scenes}


# ------------------------------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "batch":
        cut = argv.index("--") if "--" in argv else len(argv)
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--rep", type=int, required=True)
        a = ap.parse_args(argv[:cut])
        return batch_main(a.rep, argv[cut + 1:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("batch")
    for name in ("rows", "claim", "qa", "lists", "drycheck", "readiness", "e2cause"):
        p = sp.add_parser(name)
        p.add_argument("--manifest", default=f"{S}/valcap/manifest_val.jsonl")
        p.add_argument("--ids", default=LIST_DEFAULT)
    sp.choices["rows"].add_argument("--out", default=None)
    p = sp.choices["claim"]
    p.add_argument("--out", required=True)
    p.add_argument("--arms", default="rep2 rep3")
    p.add_argument("--job", default="manual")
    p = sp.add_parser("cmd")
    p.add_argument("--row", required=True)
    p.add_argument("--arm", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--code", required=True)
    p.add_argument("--blender", default=f"{cc.P}/blender/blender-4.2.1-linux-x64")
    p.add_argument("--no-keep-raw", action="store_true")
    p.add_argument("--settle-only", action="store_true")
    p = sp.add_parser("finish")
    p.add_argument("--sid", required=True)
    p.add_argument("--arm", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--rc", type=int, required=True)
    p.add_argument("--max-fails", type=int, default=cc.MAX_FAILS)
    p = sp.choices["qa"]
    p.add_argument("--out", default=OUT_DEFAULT)
    p.add_argument("--rep", type=int, action="append", default=[])
    p.add_argument("--qa-dir", default=None)
    p.add_argument("--gate-dir", default=None, help="synth.qa_gate output root; repK's JSONs are in GATE/repK")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--no-gt-pose", action="store_true")
    p.add_argument("--no-pair", action="store_true")
    p.add_argument("--sid", action="append", default=[])
    p = sp.choices["e2cause"]
    p.add_argument("--out", default=OUT_DEFAULT)
    p.add_argument("--qa-dir", default=None)
    p.add_argument("--dest", required=True)
    p = sp.choices["readiness"]
    p.add_argument("--out", default=OUT_DEFAULT)
    p.add_argument("--dest", required=True)
    p = sp.choices["drycheck"]
    p.add_argument("--dry", required=True, help="root of the CPU replays: DRY/repK/specs/<sid>/spec.json")
    p.add_argument("--dest", required=True)
    p = sp.choices["lists"]
    p.add_argument("--out", default=OUT_DEFAULT)
    p.add_argument("--qa-dir", default=None)
    p.add_argument("--gate-dir", default=None, help="synth.qa_gate output root (repK's JSONs in GATE/repK): the smallest noise-free depth of each repeat goes to scene_table.tsv")
    p.add_argument("--dest", required=True)
    for q in (sp.choices["qa"], sp.choices["lists"]):
        q.add_argument("--identity-tol-rel", type=float, default=ID_TOL_REL)
        q.add_argument("--identity-tol-abs", type=float, default=ID_TOL_ABS)
    a = ap.parse_args(argv)

    if a.cmd == "rows":
        txt = "".join(cc.format_row(r) + "\n" for r in rows_for(a.manifest, read_ids(a.ids)))
        Path(a.out).write_text(txt) if a.out else sys.stdout.write(txt)
        return 0
    if a.cmd == "claim":
        arms = a.arms.split()
        for arm in arms:
            rep_of_arm(arm)
        got = cc.claim_next(rows_for(a.manifest, read_ids(a.ids)), a.out, arms, a.job, validate=check_row_for_repeat)
        if got is None:
            return 1
        print(cc.format_row(got[0]) + "\t" + got[1])
        return 0
    if a.cmd == "cmd":
        row = cc.parse_row(a.row)
        if cc.is_confirm_sid(row["sid"]) or not vc.is_val_sid(row["sid"]):
            raise SystemExit(f"REFUSED: {row['sid']} is not a validation scene id")
        sys.stdout.write("\0".join(render_args_rep(row, rep_of_arm(a.arm), a.out, a.code, a.blender, keep_raw=not a.no_keep_raw, settle_only=a.settle_only)) + "\0")
        return 0
    if a.cmd == "finish":
        print(cc.finish(a.out, a.arm, a.sid, a.rc, a.max_fails))
        return 0
    ids = read_ids(a.ids)
    rows = rows_for(a.manifest, ids)
    if a.cmd == "drycheck":
        res = drycheck(rows, a.dry, row_check=True)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "drycheck.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
        print(f"{res['composed']} of {res['n']} (scene, repeat) composed; camera gates ok {res['camera_ok']}; spec equal beyond the camera {res['spec_equal_beyond_camera']}; camera problems {len(res['problems'])}; claim-time row problems {len(res['row_check_problems'])}; |az offset| {res['az_offset_abs_deg']}")
        return 0
    if a.cmd == "e2cause":
        mrows = {r["scene"]: r for r in vc.accepted_plate_val(cc.read_jsonl(a.manifest))}
        res = e2_causes_rep(ids, mrows, Path(a.qa_dir or f"{a.out}/qa"), a.out)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "val_plates_rep_e2_causes.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
        (d / "val_plates_rep_e2_causes.md").write_text(e2_causes_markdown(res))
        print(f"{res['n_failing_repeats']} failing repeats with an E2 verdict; causes {res['primary_cause_counts']}; table objects {res['table_object_counts']}")
        return 0
    if a.cmd == "readiness":
        res = readiness(rows, a.out)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "readiness.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        print(f"{res['n_scans_checked']} repeat scans checked against the frozen runner's layout and truth checks; with problems {res['n_with_problems']}")
        return 0 if res["ok"] else 1
    itol = cc.make_tol(a.identity_tol_rel, a.identity_tol_abs)
    qa_root = Path(a.qa_dir or f"{a.out}/qa")
    if a.cmd == "qa":
        reps = a.rep or list(REPS)
        for k in reps:
            qd = qa_root / rep_arm(k)
            qd.mkdir(parents=True, exist_ok=True)
            todo = [r for r in rows if (not a.sid or r["sid"] in set(a.sid)) and ((Path(a.out) / rep_arm(k) / "scans" / r["sid"] / "gt.json").exists() or cc.dead_path(a.out, rep_arm(k), r["sid"]).exists())]

            def one(r, k=k, qd=qd):
                q = qa_rep(r, a.out, k, gt_pose=not a.no_gt_pose, qa_gate_dir=(f"{a.gate_dir}/{rep_arm(k)}" if a.gate_dir else None), identity_tol=itol, pair=not a.no_pair)
                (qd / f"{r['sid']}.json").write_text(json.dumps(q, indent=1, sort_keys=True, default=float))
                return r["sid"], q["ok"], q["reasons"][:2]
            if a.workers > 1:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(a.workers) as ex:
                    res = list(ex.map(one, todo))
            else:
                res = [one(r) for r in todo]
            for sid, ok, why in res:
                print(rep_arm(k), sid, "PASS" if ok else "FAIL " + " | ".join(why))
            print(f"{rep_arm(k)}: {len(res)} scans checked, {sum(1 for _, ok, _ in res if ok)} pass")
        return 0
    if a.cmd == "lists":
        mrows = {r["scene"]: r for r in vc.accepted_plate_val(cc.read_jsonl(a.manifest))}
        lists, summary = build_lists(ids, mrows, qa_root, a.out, identity_tol=itol)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        for name, v in lists.items():
            (d / name).write_text("".join(s + "\n" for s in v))
        (d / "val_plates_rep_failed.tsv").write_text(failed_tsv(summary))
        (d / "scene_table.tsv").write_text(scene_table(ids, mrows, qa_root, a.gate_dir))
        for k in REPS:
            txt, sm_e = e2only_rep(ids, qa_root, a.out, k)
            (d / f"val_plates_{rep_arm(k)}_e2only.txt").write_text(txt)
            (d / f"val_plates_{rep_arm(k)}_e2only.json").write_text(json.dumps(sm_e, indent=1, sort_keys=True, default=float) + "\n")
        (d / "valrep_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
        (d / "valrep_summary.md").write_text(summary_markdown(summary))
        print(f"{summary['n_3valid']} scenes with 3 valid T2 captures, {summary['n_ge2valid']} with at least 2; failed repeats {summary['n_failed_repeats']} {summary['failure_classes']}; "
              f"pending {sum(1 for s in summary['scenes'].values() for k in REPS if s[rep_arm(k)]['class'] == 'pending')}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
