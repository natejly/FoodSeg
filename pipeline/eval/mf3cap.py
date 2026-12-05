"""MF3D EASY-single capture (set `easy`, scenes s998000-s998999 of which s998000-s998299 are used): ONE scanned food object alone on a plate at serving scale 1.0, made with the current generator
(synth.batch, hard preset, mesh-only, MPM physics, recipe `v2:rot,traj`, iphone_v2) and captured three ways from the SAME settled scene:

  T0  the stock generation render (24 frames) into ROOT/gen          (arm label `stock`)
  T2  stock + 8 low-ring frames (32 frames), `--lowring T2 --from-settled` into ROOT/T2
  T6  complete coverage (64 frames on rings at EL 15, 30, 50, 70 deg + near-overhead), `--lowring T6 --from-settled` into ROOT/T6

each as ROOT/<dir>/{specs,raw,scans}/<sid> with the raw frames kept (new sensor variants stay possible), plus the sensor variant lidar_v3b NOMINAL (`v3b_nom`) of all three as a CPU step from the kept raw
frames: ROOT/var/v3b_nom/<stock|T2|T6>/<sid>.  A thin layer over `eval.confirmcap` (sealed; imported, never copied): the T2 / T6 arguments are `confirmcap.render_args`, the T2 identity checks are its
functions, the variants are `confirmcap.make_variants`.  Differences from the CONFIRM kit, on purpose: the recipe is the custom flag set `v2:rot,traj` (confirmcap.check_row_vs_stock would reject it by
NAME: not used, `check_stock` below does the equivalent), the stock root of a replay is always ROOT/gen, and a scene is accepted only when ALL THREE captures pass every gate.

Commands (all but the renders are CPU; `--out` defaults to $MF3_ROOT):
  cmd         --row ROWS_TSV --sid S --arm T0|T2|T6 --attempt K --out ROOT --code CODE [--settle-only] [--spp N]    synth.batch arguments, NUL separated (the sbatch does `mapfile -d ''`)
  check-stock --sid S --attempt K --out ROOT [--rows F] [--no-physics-check]       the stock scene right after generation: exactly one item, plate, seed, recipe flags, scale 1.0, planned item
  plan-step   --sid S --out ROOT                                                    prints `done` | `dead` | `run K` (the next attempt to run)
  begin       --sid S --attempt K --out ROOT [--job J]                              opens / resumes the attempt marker
  stage-ok    --sid S --attempt K --stage gen|T2|T6 --out ROOT                      exit 0 when the marker says the stage finished and its scan exists
  record      --sid S --attempt K --stage gen|T2|T6|qa|variants --rc N --secs N --host H --gpu G --job J --out ROOT     marker + render_times.tsv; prints `ok` or the reason (exit 1)
  qa          --sid S --attempt K --out ROOT [--rows F] [--arms T0,T2,T6]           capture QA of the scans of the chosen arms (default: all three; `--arms T0` = the stock scan right after generation, before
                                                                                    any replay is rendered, with the same checks and gate as the full QA, which later overwrites its record) -> ROOT/qa/<stock|T2|T6>/<sid>.json.
                                                                                    Exit 0 = every chosen capture passes, 1 = a VERDICT failed, 3 = a check CRASHED (an exception, also one that synth.qa_gate or
                                                                                    confirmcap turned into a failed check: a bug, never a verdict: the caller must not reject the scene)
  variants    --sid S --out ROOT                                                    v3b_nom of the three captures (never deletes raw frames) + frame-count check; exit 0 = ok, 1 = a frame-count problem,
                                                                                    3 = a variant builder CRASHED (an exception)
  finish      --sid S --attempt K --out ROOT                                        done marker (re-verifies QA records and variants)
  reject      --sid S --attempt K --reason TEXT --out ROOT                          moves the attempt's outputs to ROOT/rejected/<sid>.a<K>/ with reason.txt
  dead        --sid S --out ROOT                                                    dead marker after MAX_ATTEMPTS failed attempts (2 unless MF3_MAX_ATTEMPTS says more)
  reopen      --sid S --out ROOT                                                    stage 2a: a DEAD scene gets further attempts (needs MF3_MAX_ATTEMPTS > 2): the dead marker moves to state/dead_first_pass/, state/reopened/<sid>.json
                                                                                    is written, `plan-step` gives `run 2` (seed row seed + 1000 x attempt); a scene that is not dead is left alone
  lists       --out ROOT --plan PLAN_JSON                                           lists/<all|dev|test>/<capture>.txt, lists/summary.json, lists/FINAL_OK
  status      --out ROOT [--plan PLAN_JSON] [--sids "a b"] [--check]                counts of done / dead / in progress / pending (--check: exit 1 unless every scene has a done or dead marker)
  smoke-line  --sid S --out DIR [--gate-dir D] [--gate-warn-only]                   one line per smoke scene (items, scale, plate, recipe flags, replays, T6 camera-path verdict `hemi=` (informational), gate), exit 1 on a failure

State: ROOT/state/{done/<sid>.json, dead/<sid>.json, attempts/<sid>.<k>.json, render_times.tsv (sid, stage, seconds, host, gpu, attempt, rc; no header), dead_first_pass/, reopened/}.
Environment: MF3_MAX_ATTEMPTS (default 2 = the first pass of the set; 2 to 9; stage 2a uses 6: attempts 2 to 5 are the re-draws with seeds 2999, 3999, 4999, 5999).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

from eval import confirmcap as cc

SET = "easy"
SID_RANGE = (998000, 999000)
ROOT = os.environ.get("MF3_ROOT", f"{cc.S}/mf3d")
ARMS = ("T0", "T2", "T6")
LABEL = {"T0": "stock", "T2": "T2", "T6": "T6"}
LABELS = tuple(LABEL[a] for a in ARMS)
ARM_DIR = {"T0": "gen", "T2": "T2", "T6": "T6"}                      # capture root of each arm: ROOT/<dir>/{specs,raw,scans}/<sid>
N_FRAMES = {"T0": 24, "T2": 32, "T6": 64}
STAGES = ("gen", "T2", "T6", "qa", "variants")
STAGE_ARM = {"gen": "T0", "T2": "T2", "T6": "T6"}
RECIPE = "v2:rot,traj"
RECIPE_FLAGS = ["rot", "traj"]
VARIANTS = ("v3b_nom",)
CAPTURES = ("T0", "T2", "T6", "v3b_nom_T0", "v3b_nom_T2", "v3b_nom_T6")
SUBSETS = ("all", "dev", "test")
RETRY_SEED_STEP = 1000                                                # ng2_worker.sbatch: seed = queue seed + 1000 x attempt
ORIGINAL_ATTEMPTS = 2                                                 # the first pass of the set: attempts 0 and 1 (seeds 999, 1999), then dead
MAX_ATTEMPTS_LIMIT = 9                                                # the seed rule keeps the attempt number to one digit
IDENTITY_TOL = cc.make_tol(1e-12, 1e-12)                              # float64 round-off, as the sealed list's identity checks (amendment B19 of docs/CONFIRM_PREREG.md)
BLENDER = f"{cc.P}/blender/blender-4.2.1-linux-x64"
SCALE = 1.0
HEMI_RINGS = [14, 14, 14, 12, 10]
# T6 camera-path SANITY gates (the generator itself enforces camera z >= 0.04 m and raises a frame to a 0.20 m rim clearance; the framing shift of the hand-held jitter moves the eye by up to ~3 cm, so the
# clearance gate sits well below the design value).  The 23 composed T6 specs of the DEV dry runs (64 frames, 0 dropped) have camera z >= 0.067 m, rim clearance >= 0.1946 m, distance <= 0.417 m.
HEMI_CAM_Z_MIN_M, HEMI_RIM_CLEAR_MIN_M, HEMI_DIST_MAX_M = cc.CAM_Z_MIN_M, 0.15, 0.60


class Refused(Exception):
    """A request that breaks the fixed design of the set (reported as REFUSED, exit 2)."""


def attempts_from_env(env=None) -> int:
    """How many attempts a scene may use: ORIGINAL_ATTEMPTS (the first pass of the set), or the value of the environment variable MF3_MAX_ATTEMPTS (stage 2a of the set re-draws the scenes that failed
    their first two attempts with further seeds, the chain's own rule seed + 1000 x attempt: MF3_MAX_ATTEMPTS=6 gives the attempts 2 to 5, seeds 2999, 3999, 4999, 5999).  Never below
    ORIGINAL_ATTEMPTS, at most MAX_ATTEMPTS_LIMIT; anything else is refused (never silently another value)."""
    raw = str((os.environ if env is None else env).get("MF3_MAX_ATTEMPTS", "")).strip()
    if not raw:
        return ORIGINAL_ATTEMPTS
    try:
        v = int(raw)
    except ValueError:
        raise Refused(f"MF3_MAX_ATTEMPTS={raw!r} is not an integer") from None
    if not ORIGINAL_ATTEMPTS <= v <= MAX_ATTEMPTS_LIMIT:
        raise Refused(f"MF3_MAX_ATTEMPTS={v}: must be between {ORIGINAL_ATTEMPTS} and {MAX_ATTEMPTS_LIMIT}")
    return v


MAX_ATTEMPTS = attempts_from_env()


# ------------------------------------------------------------------------------------------------------------------------ small helpers
def _jd(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def write_json(path, obj) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.tmp{os.getpid()}")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True, default=_jd) + "\n")
    os.replace(tmp, p)


def write_text(path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.tmp{os.getpid()}")
    tmp.write_text(text)
    os.replace(tmp, p)


def read_json_or_none(p):
    try:
        return cc.read_json(p)
    except Exception:      # noqa: BLE001
        return None


def sid_ok(sid: str) -> str:
    try:
        n = cc.sid_num(sid)
    except ValueError:
        raise Refused(f"{sid!r} is not a scene id")
    if not (SID_RANGE[0] <= n < SID_RANGE[1]) or sid != f"s{n:06d}":
        raise Refused(f"{sid} is outside the EASY id range s{SID_RANGE[0]}-s{SID_RANGE[1] - 1}")
    return sid


def scan_dir(root, arm: str, sid: str) -> Path:
    return Path(root) / ARM_DIR[arm] / "scans" / sid


def spec_file(root, arm: str, sid: str) -> Path:
    return Path(root) / ARM_DIR[arm] / "specs" / sid / "spec.json"


def var_dir(root, variant: str, arm: str, sid: str) -> Path:
    return cc.variant_dir(Path(root) / "var", variant, LABEL[arm], sid)


def qa_file(root, label: str, sid: str) -> Path:
    return Path(root) / "qa" / label / f"{sid}.json"


def gate_dir(root, label: str) -> Path:
    return Path(root) / "qa_gate" / label


def state_dir(root) -> Path:
    return Path(root) / "state"


def done_file(root, sid: str) -> Path:
    return state_dir(root) / "done" / f"{sid}.json"


def dead_file(root, sid: str) -> Path:
    return state_dir(root) / "dead" / f"{sid}.json"


def attempt_file(root, sid: str, k: int) -> Path:
    return state_dir(root) / "attempts" / f"{sid}.{int(k)}.json"


def rows_default(root) -> Path:
    return Path(root) / "plan" / "rows.tsv"


def recipe_flags(gt: dict | None):
    return (((gt or {}).get("provenance") or {}).get("recipe") or {}).get("flags")


def failure_reason_of(root, arm: str, sid: str) -> str:
    """Last error line of the batch's own failure log of this capture root (`failed/<sid>.log`), else the empty string."""
    f = Path(root) / ARM_DIR[arm] / "failed" / f"{sid}.log"
    if not f.exists():
        return ""
    lines = [ln for ln in f.read_text(errors="replace").splitlines() if ln.strip()]
    errs = [ln for ln in lines if ("Error" in ln or "Exception" in ln) and not ln.startswith(" ")]
    return (errs[0] if errs else (lines[0] if lines else ""))[:400]


# ------------------------------------------------------------------------------------------------------------------------ rows and commands
def check_row(row: dict) -> dict:
    """The fixed design of the set: an EASY id, set easy, crowded layout, the recipe v2:rot,traj (never silently another one)."""
    sid_ok(row["sid"])
    for key, want in (("set", SET), ("layout", "crowded"), ("recipe", RECIPE)):
        if row.get(key) != want:
            raise Refused(f"row of {row['sid']}: {key} is {row.get(key)!r}, the EASY design needs {want!r}")
    for key in ("assets", "plan", "collision", "rejects", "seed"):
        if not row.get(key):
            raise Refused(f"row of {row['sid']}: empty column {key}")
    return row


def load_row(rows_path, sid: str) -> dict:
    rows = [r for r in cc.read_rows(rows_path) if r["sid"] == sid]
    if len(rows) != 1:
        raise Refused(f"{len(rows)} rows for {sid} in {rows_path}")
    return check_row(rows[0])


def attempt_seed(row: dict, attempt: int) -> int:
    return int(row["seed"]) + RETRY_SEED_STEP * int(attempt)


def gen_args(row: dict, attempt: int, root, code_dir="", blender: str = BLENDER, online_dir: str | None = None, spp: int = 128) -> list[str]:
    """`synth.batch` arguments of the stock generation of the scene: scripts/bouchet/ng2_worker.sbatch gen_one for a crowded plan scene (seed = row seed + 1000 x attempt), without the open-pool flags
    (open foods are rows of the assets file), `--keep-raw --no-amodal`, `--recipe` from the row.  Written into ROOT/gen."""
    online_dir = online_dir or f"{cc.P}/data/datasets/online"
    return ["--assets", row["assets"], "--root", f"{root}/gen", "--n", "1", "--start", str(cc.sid_num(row["sid"])), "--seed", str(attempt_seed(row, attempt)), "--spp", str(int(spp)), "--views", "24",
            "--preset", "hard", "--physics", "mpm", "--mpm-time", "2.0", "--collision-cache", row["collision"], "--online-dir", online_dir, "--noise-profile", "iphone_v2", "--mesh-only",
            "--mesh-dish", "alternate", "--mesh-scale", "0.95", "1.05", "--asset-rejects", row["rejects"], "--mesh-plan", str(row["plan"]).replace("{CODE}", str(code_dir)),
            "--mesh-layout", "crowded", "--mesh-gap-mm"] + (row.get("gap") or cc.GAP_DEFAULT).split() + ["--keep-raw", "--no-amodal", "--blender", blender, "--recipe", row["recipe"]]


def replay_args(row: dict, arm: str, attempt: int, root, code_dir, blender: str = BLENDER, online_dir: str | None = None, settle_only: bool = False) -> list[str]:
    """`confirmcap.render_args` of the replay of the settled ROOT/gen scene with the camera path of `arm` (T2 | T6) and the seed of the attempt, into ROOT/<arm>."""
    if arm not in ("T2", "T6"):
        raise Refused(f"replay arm must be T2 or T6, not {arm!r}")
    r = dict(row, seed=str(attempt_seed(row, attempt)), stock_root=f"{root}/gen")
    return cc.render_args(r, arm, root, code_dir, blender, online_dir=online_dir, keep_raw=True, settle_only=settle_only)


def command_args(row: dict, arm: str, attempt: int, root, code_dir, blender: str = BLENDER, online_dir: str | None = None, settle_only: bool = False, spp: int = 128) -> list[str]:
    check_row(row)
    if arm == "T0":
        if settle_only:
            raise Refused("--settle-only is for the replays (T2, T6)")
        return gen_args(row, attempt, root, code_dir, blender, online_dir, spp)
    return replay_args(row, arm, attempt, root, code_dir, blender, online_dir, settle_only)


# ------------------------------------------------------------------------------------------------------------------------ the stock scene right after generation
def planned_items(row: dict, sid: str):
    """The planned items of the scene (plan.json of the row), or None when the plan cannot be read."""
    p = str(row.get("plan") or "")
    if not p or "{CODE}" in p:
        return None
    d = read_json_or_none(p)
    try:
        return list(d["scenes"][sid]["items"])
    except Exception:      # noqa: BLE001
        return None


def check_stock(row: dict, attempt: int, root, physics: bool = True) -> dict:
    """Checks the stock scan of ROOT/gen right after generation, before any replay is started.  The generator treats a planned item that cannot be placed as MISSING (a scene with zero items that would be
    rendered and rejected at full cost twice): exactly one item, a plate, the seed of the attempt, the scene index, the recipe flags rot + traj, serving scale 1.0, the planned asset, MPM physics."""
    sid = row["sid"]
    probs: list[str] = []
    gp = scan_dir(root, "T0", sid) / "gt.json"
    gt = read_json_or_none(gp)
    if gt is None:
        return {"ok": False, "problems": [f"no readable gt.json: {gp}"], "n_items": None}
    prov = gt.get("provenance") or {}
    items = gt.get("items") or []
    if len(items) != 1:
        probs.append(f"{len(items)} items, expected exactly 1" + (" (the planned item was not placed)" if not items else ""))
    kind = (gt.get("container") or {}).get("kind")
    if kind != "plate":
        probs.append(f"container is {kind!r}, expected a plate")
    if str(prov.get("seed")) != str(attempt_seed(row, attempt)):
        probs.append(f"provenance seed {prov.get('seed')} != {attempt_seed(row, attempt)}")
    if str(prov.get("scene_index")) != str(cc.sid_num(sid)):
        probs.append(f"provenance scene_index {prov.get('scene_index')} != {cc.sid_num(sid)}")
    if recipe_flags(gt) != RECIPE_FLAGS:
        probs.append(f"recipe flags {recipe_flags(gt)} != {RECIPE_FLAGS}")
    if physics and prov.get("physics") != "mpm":
        probs.append(f"physics is {prov.get('physics')!r}, expected 'mpm' (a Bullet fallback is not the generator's MPM settle)")
    plan = planned_items(row, sid)
    if plan is not None:
        if len(plan) != 1:
            probs.append(f"the plan holds {len(plan)} items for {sid}, expected exactly 1")
        elif items and items[0].get("asset_id") != plan[0].get("id"):
            probs.append(f"item {items[0].get('asset_id')!r} is not the planned {plan[0].get('id')!r}")
    spec = read_json_or_none(spec_file(root, "T0", sid))
    if spec is None:
        probs.append("no readable stock spec.json")
    else:
        if (spec.get("mesh_only") or {}).get("unplaced"):
            probs.append(f"the sampler left planned items unplaced: {(spec.get('mesh_only') or {}).get('unplaced')}")
        sc = [it.get("scale") for it in spec.get("items") or []]
        if len(sc) != 1 or sc[0] is None or abs(float(sc[0]) - SCALE) > 1e-9:
            probs.append(f"spec item scales {sc}, expected [{SCALE}]")
    return {"ok": not probs, "problems": probs, "n_items": len(items), "recipe_flags": recipe_flags(gt), "physics": prov.get("physics")}


# ------------------------------------------------------------------------------------------------------------------------ state: attempts, stages, done / dead
def read_attempt(root, sid: str, k: int) -> dict | None:
    return read_json_or_none(attempt_file(root, sid, k))


def update_attempt(root, sid: str, k: int, stage: dict | None = None, stage_name: str | None = None, **fields) -> dict:
    m = read_attempt(root, sid, k) or {"sid": sid, "attempt": int(k), "stages": {}, "status": "running", "t_begin": time.time()}
    if stage_name is not None:
        m.setdefault("stages", {})[stage_name] = stage
    m.update(fields)
    write_json(attempt_file(root, sid, k), m)
    return m


def plan_step(root, sid: str) -> str:
    """`done` | `dead` | `run K`: what the worker does next for this scene (an attempt with a `failed` marker is never run again; MAX_ATTEMPTS failed attempts without a dead marker give `dead`)."""
    if done_file(root, sid).exists():
        return "done"
    if dead_file(root, sid).exists():
        return "dead"
    for k in range(MAX_ATTEMPTS):
        m = read_attempt(root, sid, k)
        if m is None or m.get("status") != "failed":
            return f"run {k}"
    return "dead"


def begin(root, sid: str, k: int, row: dict | None = None, job: str = "") -> dict:
    sid_ok(sid)
    m = read_attempt(root, sid, k)
    if m is None:
        m = update_attempt(root, sid, k, status="running", seed=(attempt_seed(row, k) if row else None), job=job, t_begin=time.time(), stages={})
    elif m.get("status") != "running":
        raise Refused(f"attempt {k} of {sid} has status {m.get('status')!r}")
    return m


def stage_ok(root, sid: str, k: int, stage: str) -> bool:
    m = read_attempt(root, sid, k) or {}
    st = (m.get("stages") or {}).get(stage) or {}
    if not st.get("ok"):
        return False
    return (scan_dir(root, STAGE_ARM[stage], sid) / "gt.json").exists() if stage in STAGE_ARM else True


def record_stage(root, row: dict | None, sid: str, k: int, stage: str, rc: int, secs: float, host: str = "", gpu: str = "", job: str = "") -> tuple[bool, str]:
    """Records one finished stage (marker + render_times.tsv line) and judges it: gen = generation rc 0, a scan and the stock checks; T2 / T6 = rc 0 and a scan; qa / variants = rc 0."""
    if stage not in STAGES:
        raise Refused(f"unknown stage {stage!r}")
    ok, why = int(rc) == 0, ""
    if stage in STAGE_ARM:
        arm = STAGE_ARM[stage]
        has_scan = (scan_dir(root, arm, sid) / "gt.json").exists()
        if not has_scan:
            ok = False
            why = failure_reason_of(root, arm, sid) or f"{stage}: no scan (exit {rc})"
        elif int(rc) != 0:
            why = f"{stage}: exit {rc}"
        elif stage == "gen":
            if row is None:
                raise Refused("record --stage gen needs the row (--rows)")
            chk = check_stock(row, k, root)
            if not chk["ok"]:
                ok, why = False, "stock check: " + "; ".join(chk["problems"])
    elif not ok:
        why = f"{stage}: exit {rc}"
    gpu_s = (gpu or "-").replace(" ", "_")
    update_attempt(root, sid, k, stage=dict(ok=bool(ok), rc=int(rc), secs=float(secs), host=host, gpu=gpu_s, job=job, t_end=time.time(), reason=why), stage_name=stage)
    line = "\t".join(str(x) for x in (sid, stage, int(round(float(secs))), host or "-", gpu_s, k, int(rc))) + "\n"
    p = state_dir(root) / "render_times.tsv"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(line)
    return bool(ok), why


# ------------------------------------------------------------------------------------------------------------------------ QA
def run_gate(scan, assets_path, out_dir) -> dict:
    """synth.qa_gate on one scan (the same call as the CLI `python -m synth.qa_gate SCAN --out DIR --assets FILE`; per-scene JSON `<sid>.json` in DIR, no set summary: parallel tasks cannot race)."""
    from synth import qa_gate
    assets = qa_gate.load_assets(assets_path) if assets_path else None
    r = qa_gate.run_scene(scan, assets)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / f"{Path(scan).name}.json", r)
    return r


def gate_crashes(r: dict) -> dict[str, str]:
    """The synth.qa_gate checks that CRASHED, name -> message.  `qa_gate.run_scene` never raises: an exception inside one of its checks is recorded as a FAIL named `<fn>_crashed` (message `check crashed: ...`).
    That is a bug in a check (or an input the gate was not written for), never a verdict on the capture: it is reported as a crash (exit 3), not as a failed gate."""
    ch = r.get("checks") or {}
    out: dict[str, str] = {}
    for k in r.get("failed") or []:
        msg = str((ch.get(k) or {}).get("msg") or "")
        if str(k).endswith("_crashed") or msg.startswith("check crashed"):
            out[str(k)] = msg or "check crashed"
    return out


def check_gate(scan, assets_path, out_dir, gate_fn=None) -> dict:
    r = (gate_fn or run_gate)(scan, assets_path, out_dir)
    st = r.get("status") or r.get("verdict")
    cr = gate_crashes(r)
    return {"ok": st != "fail", "status": st, "failed": list(r.get("failed") or []), "warned": list(r.get("warned") or []), "crashed": sorted(cr), "crash_msgs": {k: m[:300] for k, m in cr.items()},
            "problems": [] if st != "fail" else [f"synth.qa_gate: {r.get('failed')}"]}


def mark_gt_pose_crash(r: dict) -> dict:
    """`confirmcap.check_gt_pose` turns an exception (an import error of the harness, a malformed frame table) into a failed check whose problem starts with `GT pose gate crashed`: that is a crash, not a verdict."""
    bad = [p for p in r.get("problems") or [] if str(p).startswith("GT pose gate crashed")]
    return dict(r, crashed=True, error="; ".join(bad)[:400]) if bad else r


def check_recipe(gt: dict) -> dict:
    fl = recipe_flags(gt)
    return {"ok": fl == RECIPE_FLAGS, "flags": fl, "problems": [] if fl == RECIPE_FLAGS else [f"gt.json provenance.recipe flags {fl}, expected {RECIPE_FLAGS}"]}


def check_seed(gt: dict, row: dict, attempt: int) -> dict:
    prov = gt.get("provenance") or {}
    probs = []
    if str(prov.get("seed")) != str(attempt_seed(row, attempt)):
        probs.append(f"provenance seed {prov.get('seed')} != {attempt_seed(row, attempt)} (a scan of another attempt?)")
    if str(prov.get("scene_index")) != str(cc.sid_num(row["sid"])):
        probs.append(f"provenance scene_index {prov.get('scene_index')}")
    return {"ok": not probs, "problems": probs}


SAME_SPEC_KEYS = ("container", "distractors", "table", "mat", "rig", "lighting", "look", "style", "preset", "world_to_arkit")


def check_same_scene_spec(stock_spec: dict, arm_spec: dict) -> dict:
    """The composed spec of a replay holds the stock scene: same container, clutter, table, lighting, look, style, intrinsics and the same items (id, name, asset, scale)."""
    probs = [f"spec['{k}'] differs from the stock spec" for k in SAME_SPEC_KEYS if not cc._same(stock_spec.get(k), arm_spec.get(k))]
    sc, ac = stock_spec.get("camera") or {}, arm_spec.get("camera") or {}
    probs += [f"spec camera.{k} differs from the stock spec" for k in ("K", "width", "height", "res_scale", "dof") if not cc._same(sc.get(k), ac.get(k))]
    key = lambda s: [(it.get("id"), it.get("name"), it.get("asset_id"), it.get("scale")) for it in s.get("items") or []]      # noqa: E731
    if key(stock_spec) != key(arm_spec):
        probs.append("items (id, name, asset, scale) differ from the stock spec")
    return {"ok": not probs, "problems": probs}


def check_hemi_path(spec: dict, n_expected: int = N_FRAMES["T6"]) -> dict:
    """The T6 record of the composed spec: arm T6 / mode hemi, 64 frames, no frame dropped for clutter, the ring layout, camera above the table, nearest rim >= 0.15 m, distance <= 0.60 m (sanity gates)."""
    from eval.lowring_qa import frame_geometry
    lr = spec.get("lowring") or {}
    n = len((spec.get("camera") or {}).get("c2w") or [])
    probs = []
    if lr.get("arm") != "T6" or lr.get("mode") != "hemi":
        probs.append(f"spec['lowring'] is not the T6 hemisphere record: {({k: lr.get(k) for k in ('arm', 'mode')})}")
    if n != n_expected or lr.get("n_frames") != n_expected:
        probs.append(f"{n} camera poses / record n_frames {lr.get('n_frames')}, expected {n_expected}")
    if lr.get("n_dropped"):
        probs.append(f"{lr.get('n_dropped')} frames dropped (no clear azimuth: clutter)")
    if list(lr.get("rings") or []) != HEMI_RINGS:
        probs.append(f"ring layout {lr.get('rings')} != {HEMI_RINGS}")
    geo: dict = {}
    if n:
        g = frame_geometry(spec)
        geo = {"cam_z_min_m": float(g["cam_z"].min()), "rim_clear_min_m": float(g["rim_clear"].min()), "dist_max_m": float(g["dist"].max()), "el_min_deg": float(g["el"].min()), "el_max_deg": float(g["el"].max())}
        if geo["cam_z_min_m"] < HEMI_CAM_Z_MIN_M:
            probs.append(f"camera height {geo['cam_z_min_m']:.3f} m < {HEMI_CAM_Z_MIN_M}")
        if geo["rim_clear_min_m"] < HEMI_RIM_CLEAR_MIN_M:
            probs.append(f"nearest dish rim {geo['rim_clear_min_m']:.3f} m from a camera (< {HEMI_RIM_CLEAR_MIN_M})")
        if geo["dist_max_m"] > HEMI_DIST_MAX_M:
            probs.append(f"camera distance {geo['dist_max_m']:.3f} m > {HEMI_DIST_MAX_M}")
    return {"ok": not probs, "problems": probs, "n_frames": n, "n_dropped": lr.get("n_dropped"), "n_raised_for_rim": lr.get("n_raised_for_rim"), **geo}


def check_provenance_hemi(arm_gt: dict, stock_gt: dict, n_expected: int = N_FRAMES["T6"]) -> dict:
    """The T6 scan says what it is: a replay of the settled scene (physics not re-run), arm T6 hemisphere path, 64 frames, iphone_v2, the stock scan's recipe record."""
    pr = arm_gt.get("provenance") or {}
    lr = pr.get("lowring") or {}
    probs = []
    if pr.get("physics") != "reused_settled":
        probs.append(f"physics is {pr.get('physics')!r}, expected 'reused_settled'")
    if lr.get("arm") != "T6" or not lr.get("hemi"):
        probs.append(f"provenance arm {lr.get('arm')!r}, hemi {lr.get('hemi')!r}")
    if not lr.get("recipe_equals_settled"):
        probs.append("the replay did not record recipe_equals_settled")
    if int(lr.get("n_frames", -1)) != n_expected:
        probs.append(f"provenance n_frames {lr.get('n_frames')}")
    if pr.get("noise_profile") != "iphone_v2":
        probs.append(f"noise profile {pr.get('noise_profile')!r}")
    if (stock_gt.get("provenance") or {}).get("recipe") != pr.get("recipe"):
        probs.append("recipe record differs from the stock capture")
    if (arm_gt.get("container") or {}).get("kind") != "plate":
        probs.append("not a plate scene")
    return {"ok": not probs, "problems": probs}


def qa_capture(row: dict, root, arm: str, attempt: int, tol=IDENTITY_TOL, gate_fn=None, gt_pose_fn=None) -> dict:
    """QA record of ONE capture (arm T0 = `stock`, T2, T6).  status pass iff no check failed; a synth.qa_gate `warn` passes (recorded under `warned`).
    `failed` lists check names (a gate failure as `gate:<check>`), `reasons` the problems, `recipe_flags` the flags of gt.json.
    A check that CRASHED (an exception: here, or inside synth.qa_gate / confirmcap.check_gt_pose, which turn it into a failed check) is a BUG, not a verdict: the record gets status `crash` (never `fail`),
    `crashed` lists those checks (`gate:<fn>_crashed` for the gate) and `crash_errors` their exception texts; the CLI then exits 3 and the sbatch rejects nothing."""
    sid, label = row["sid"], LABEL[arm]
    scan, stock_scan = scan_dir(root, arm, sid), scan_dir(root, "T0", sid)
    gt_pose_fn = gt_pose_fn or cc.check_gt_pose
    rec: dict = {"sid": sid, "label": label, "arm": arm, "attempt": int(attempt), "seed": attempt_seed(row, attempt), "identity_tolerance": tol, "n_frames_expected": N_FRAMES[arm], "t": time.time()}
    checks: dict = {}

    def run(name, fn):
        try:
            checks[name] = fn()
        except Exception as e:      # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
            checks[name] = {"ok": False, "crashed": True, "error": err, "problems": [f"check crashed: {err}"], "trace": traceback.format_exc()[-600:]}

    gtp = scan / "gt.json"
    gt = read_json_or_none(gtp)
    if gt is None:
        checks["scan_present"] = {"ok": False, "problems": [f"no readable gt.json in {scan}"]}
        rec["recipe_flags"] = None
    else:
        rec["recipe_flags"] = recipe_flags(gt)
        run("files", lambda: cc.check_files(scan, N_FRAMES[arm]))
        run("seed", lambda: check_seed(gt, row, attempt))
        run("recipe_flags", lambda: check_recipe(gt))
        sg = read_json_or_none(stock_scan / "gt.json")
        ss = read_json_or_none(spec_file(root, "T0", sid))
        at = read_json_or_none(spec_file(root, arm, sid))
        if arm == "T0":
            run("stock_gen", lambda: check_stock(row, attempt, root))
        elif sg is None or ss is None or at is None:
            checks["stock_pair"] = {"ok": False, "problems": ["the stock gt.json / spec.json or this capture's spec.json is missing"]}
        elif arm == "T2":
            run("pose_identity", lambda: cc.check_pose_identity(stock_scan, scan, ss, at, tol=tol))
            run("sensor_identity", lambda: cc.check_sensor_identity(sg, gt, tol=tol))
            run("provenance", lambda: cc.check_provenance(gt, sg, N_FRAMES["T2"]))
            if checks.get("files", {}).get("ok") and cc.check_files(stock_scan, N_FRAMES["T0"], decode=False)["ok"]:
                run("shared_frames", lambda: cc.shared_frame_stats(stock_scan, scan))
        else:
            run("sensor_identity", lambda: cc.check_sensor_identity(sg, gt, tol=tol))
            run("provenance", lambda: check_provenance_hemi(gt, sg))
            run("same_scene", lambda: check_same_scene_spec(ss, at))
            run("hemi_path", lambda: check_hemi_path(at))
        run("gt_pose", lambda: mark_gt_pose_crash(gt_pose_fn(scan)))
        assets = row.get("assets")
        run("gate", lambda: check_gate(scan, assets, gate_dir(root, label), gate_fn))
    failed: list[str] = []
    warned: list[str] = []
    reasons: list[str] = []
    crashed: list[str] = []
    crash_errors: dict[str, str] = {}
    for name, c in checks.items():
        if name == "gate" and "failed" in c:
            warned += [f"gate:{w}" for w in c.get("warned") or []]
            for g in c.get("crashed") or []:
                crashed.append(f"gate:{g}")
                crash_errors[f"gate:{g}"] = (c.get("crash_msgs") or {}).get(g) or "check crashed"
            if not c.get("ok"):
                failed += [f"gate:{g}" for g in c.get("failed") or []] or ["gate"]
                reasons += [f"gate: {p}" for p in c.get("problems") or []]
        else:
            if c.get("crashed"):
                crashed.append(name)
                crash_errors[name] = c.get("error") or "; ".join(c.get("problems") or ["crashed"])
            if not c.get("ok"):
                failed.append(name)
                reasons += [f"{name}: {p}" for p in (c.get("problems") or ["failed"])]
    rec.update(status="crash" if crashed else "fail" if failed else "pass", failed=sorted(set(failed)), warned=sorted(set(warned)), crashed=sorted(set(crashed)), crash_errors=crash_errors,
               reasons=reasons, checks=checks)
    return rec


def parse_arms(arms) -> tuple[str, ...]:
    """`T0` | `T0,T2,T6` (commas or spaces, any order) or a sequence of arm names -> the arms in the fixed order of ARMS; anything else is refused."""
    want = [t for t in arms.replace(",", " ").split() if t] if isinstance(arms, str) else list(arms)
    if not want or [t for t in want if t not in ARMS]:
        raise Refused(f"--arms must be a non-empty subset of {','.join(ARMS)} (got {arms!r})")
    return tuple(a for a in ARMS if a in want)


def qa_scene(row: dict, root, attempt: int, tol=IDENTITY_TOL, gate_fn=None, gt_pose_fn=None, arms=ARMS) -> dict:
    """Capture QA of the scans of the chosen `arms` of one scene (default all three; `("T0",)` = the stock scan alone, right after generation); writes ROOT/qa/<stock|T2|T6>/<sid>.json for those arms only
    (a later call with all three overwrites).  `ok` iff every chosen capture passes; `crashed` lists `<label>/<check>` of the checks that CRASHED (the caller exits 3, never treats it as a verdict)."""
    arms = parse_arms(arms)
    recs = {}
    for arm in arms:
        r = qa_capture(row, root, arm, attempt, tol, gate_fn, gt_pose_fn)
        write_json(qa_file(root, LABEL[arm], row["sid"]), r)
        recs[LABEL[arm]] = r
    crashed = [f"{lab}/{n}" for lab, r in recs.items() for n in r.get("crashed") or []]
    return {"sid": row["sid"], "ok": all(r["status"] == "pass" for r in recs.values()), "arms": list(arms), "crashed": crashed, "records": recs}


def qa_summary_line(res: dict) -> str:
    only = "" if tuple(res.get("arms") or ARMS) == ARMS else f" ({'+'.join(LABEL[a] for a in res['arms'])} only)"
    if res.get("crashed"):
        return f"qa CRASHED {res['sid']}{only}: {', '.join(res['crashed'])}"
    if res["ok"]:
        return f"qa pass {res['sid']}{only}"
    bad = "; ".join(f"{lab}: {','.join(r['failed'])}" for lab, r in res["records"].items() if r["status"] != "pass")
    return f"qa FAIL {res['sid']}{only}: {bad}"


def crash_line(res: dict) -> str:
    """The single stderr line of a crashed QA (the sbatch logs the last line of the error output): `QA CRASHED <sid>: <label>/<check>: <exception>; ...`."""
    parts = [f"{lab}/{n}: {(r.get('crash_errors') or {}).get(n, '?')}" for lab, r in res["records"].items() for n in r.get("crashed") or []]
    return f"QA CRASHED {res['sid']}: " + "; ".join(parts)[:600]


# ------------------------------------------------------------------------------------------------------------------------ variants
def n_frames_of(scan) -> int:
    f = Path(scan) / "frames.jsonl"
    return sum(1 for ln in f.read_text().splitlines() if ln.strip()) if f.exists() else 0


def verify_variants(root, sid: str, variants=VARIANTS) -> list[str]:
    """Problems of the sensor variants of one scene: a variant dir per capture with gt.json and the same number of depth / smooth_depth / conf frames as its base scan."""
    probs = []
    for arm in ARMS:
        base = scan_dir(root, arm, sid)
        n = n_frames_of(base)
        for v in variants:
            d = var_dir(root, v, arm, sid)
            if not (d / "gt.json").exists():
                probs.append(f"{v}/{LABEL[arm]}: no variant scan")
                continue
            for sub, ext in (("depth", "f32"), ("smooth_depth", "f32"), ("conf", "u8")):
                k = len(list((d / sub).glob(f"*.{ext}")))
                if k != n:
                    probs.append(f"{v}/{LABEL[arm]}: {k} {sub} frames, the base scan has {n}")
    return probs


def build_variants(root, sid: str, variants=VARIANTS, make=None, log=print) -> dict:
    """v3b_nom of the stock, T2 and T6 scans (confirmcap.make_variants from the kept raw frames; existing variants are skipped; raw frames are never deleted), then the frame-count check."""
    make = make or cc.make_variants
    out = {"sid": sid, "made": [], "skipped": [], "failed": {}}
    for arm in ARMS:
        r = make(Path(root) / ARM_DIR[arm], LABEL[arm], [sid], Path(root) / "var", list(variants), delete_raw=False, log=log)
        out["made"] += [list(x) for x in r["made"]]
        out["skipped"] += [list(x) for x in r["skipped"]]
        out["failed"].update(r["failed"])
    out["problems"] = verify_variants(root, sid, variants)
    out["ok"] = not out["failed"] and not out["problems"]
    return out


# ------------------------------------------------------------------------------------------------------------------------ finish, reject, dead
def check_done_scene(root, sid: str, attempt: int | None = None) -> list[str]:
    """Problems that keep a scene out of the lists: a QA record that is missing / not pass / of another attempt, a missing or incomplete variant."""
    probs = []
    for label in LABELS:
        q = read_json_or_none(qa_file(root, label, sid))
        if q is None:
            probs.append(f"no QA record {label}")
        elif q.get("status") != "pass":
            probs.append(f"QA {label}: {q.get('status')} {q.get('failed')}")
        elif attempt is not None and q.get("attempt") != attempt:
            probs.append(f"QA {label} is of attempt {q.get('attempt')}, not {attempt}")
    return probs + verify_variants(root, sid)


def finish_scene(root, sid: str, attempt: int) -> tuple[bool, list[str]]:
    probs = check_done_scene(root, sid, attempt)
    if probs:
        return False, probs
    m = read_attempt(root, sid, attempt) or {}
    gen = (m.get("stages") or {}).get("gen") or {}
    earlier = []
    for k in range(int(attempt)):                      # what the earlier attempts of this scene were (a re-draw keeps the record of the draws it replaced)
        mk = read_attempt(root, sid, k) or {}
        earlier.append({"attempt": k, "seed": mk.get("seed"), "status": mk.get("status"), "reason": str(mk.get("reason") or "")[:300],
                        "failed_gates": {lab: v.get("failed") for lab, v in (mk.get("qa") or {}).items()}})
    done = {"sid": sid, "attempt": int(attempt), "seed": m.get("seed"), "t_done": time.time(), "job": m.get("job"), "host": gen.get("host"), "gpu": gen.get("gpu"), "stages": m.get("stages"),
            "recipe_flags": {lab: (read_json_or_none(qa_file(root, lab, sid)) or {}).get("recipe_flags") for lab in LABELS},
            "redraw": int(attempt) >= ORIGINAL_ATTEMPTS, "earlier_attempts": earlier}
    write_json(done_file(root, sid), done)
    update_attempt(root, sid, attempt, status="done")
    return True, []


def qa_snapshot(root, sid: str) -> dict:
    out = {}
    for label in LABELS:
        q = read_json_or_none(qa_file(root, label, sid))
        if q:
            out[label] = {"status": q.get("status"), "failed": q.get("failed"), "warned": q.get("warned"), "recipe_flags": q.get("recipe_flags"), "n_frames_expected": q.get("n_frames_expected")}
    return out


def rejectable(root, sid: str) -> list[Path]:
    """Every path of this scene's outputs (generation, both replays, variants, QA records, failure logs)."""
    r = Path(root)
    ps: list[Path] = []
    for arm in ARMS:
        d = r / ARM_DIR[arm]
        ps += [d / "specs" / sid, d / "raw" / sid, d / "scans" / sid, d / "scans" / f"{sid}.tmp", d / "failed" / f"{sid}.log"]
        ps += [var_dir(root, v, arm, sid) for v in VARIANTS]
    for label in LABELS:
        ps += [qa_file(root, label, sid), gate_dir(root, label) / f"{sid}.json"]
    return [p for p in ps if p.exists() or p.is_symlink()]


def reject_attempt(root, sid: str, attempt: int, reason: str) -> Path:
    """Moves the attempt's outputs to ROOT/rejected/<sid>.a<K>/ (same relative paths) with reason.txt and marks the attempt failed (the QA verdicts are kept in the marker)."""
    root = Path(root)
    dest = root / "rejected" / f"{sid}.a{int(attempt)}"
    if dest.exists():                       # a second rejection of the same attempt (should not happen): keep both
        dest = root / "rejected" / f"{sid}.a{int(attempt)}.{int(time.time())}"
    dest.mkdir(parents=True)
    snap = qa_snapshot(root, sid)
    moved = []
    for p in rejectable(root, sid):
        t = dest / p.relative_to(root)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(t))
        moved.append(str(p.relative_to(root)))
    write_text(dest / "reason.txt", f"{reason}\n\nscene {sid} attempt {attempt}\nmoved: {' '.join(moved)}\n")
    update_attempt(root, sid, attempt, status="failed", reason=reason, qa=snap, t_failed=time.time(), rejected_to=str(dest))
    return dest


def mark_dead(root, sid: str) -> dict:
    if done_file(root, sid).exists():
        raise Refused(f"{sid} has a done marker")
    atts = []
    for k in range(MAX_ATTEMPTS):
        m = read_attempt(root, sid, k)
        if m is None or m.get("status") != "failed":
            raise Refused(f"{sid}: attempt {k} has not failed ({(m or {}).get('status')}); not dead")
        atts.append({"attempt": k, "seed": m.get("seed"), "reason": m.get("reason"), "qa": m.get("qa")})
    d = {"sid": sid, "attempts": atts, "reason": atts[-1]["reason"], "t_dead": time.time()}
    write_json(dead_file(root, sid), d)
    return d


def reopen_scene(root, sid: str) -> dict:
    """Stage 2a: re-draw a DEAD scene with further seeds through the chain's own retry path.  Needs MF3_MAX_ATTEMPTS above the attempts the scene has used (default: refused).  The dead marker (the scene
    failed its first ORIGINAL_ATTEMPTS attempts) is MOVED to state/dead_first_pass/<sid>.json (kept as the record) and state/reopened/<sid>.json is written; `plan-step` then gives `run K` for the first
    attempt that has not failed (K = 2 for the first re-draw, seed row seed + 1000 x K).  A scene that is not dead is left alone (`not_dead`: a resumed task calls this again).  Refused: a done scene, a
    first pass that did not fail, no attempt left."""
    root = Path(root)
    if done_file(root, sid).exists():
        raise Refused(f"{sid} has a done marker: nothing to reopen")
    if not dead_file(root, sid).exists():
        return {"sid": sid, "action": "not_dead", "next": plan_step(root, sid)}
    if MAX_ATTEMPTS <= ORIGINAL_ATTEMPTS:
        raise Refused(f"MF3_MAX_ATTEMPTS is {MAX_ATTEMPTS}: a re-draw needs more than the first {ORIGINAL_ATTEMPTS} attempts")
    for k in range(ORIGINAL_ATTEMPTS):
        m = read_attempt(root, sid, k)
        if m is None or m.get("status") != "failed":
            raise Refused(f"{sid}: attempt {k} has not failed ({(m or {}).get('status')}); not reopened")
    free = [k for k in range(MAX_ATTEMPTS) if (read_attempt(root, sid, k) or {}).get("status") != "failed"]
    if not free:
        raise Refused(f"{sid}: every one of the {MAX_ATTEMPTS} attempts has failed: no attempt left")
    sd = state_dir(root)
    (sd / "dead_first_pass").mkdir(parents=True, exist_ok=True)
    dest = sd / "dead_first_pass" / f"{sid}.json"
    if dest.exists():                       # a second reopening: keep both records
        dest = sd / "dead_first_pass" / f"{sid}.{int(time.time())}.json"
    shutil.move(str(dead_file(root, sid)), str(dest))
    rec = {"sid": sid, "t": time.time(), "max_attempts": MAX_ATTEMPTS, "original_attempts": ORIGINAL_ATTEMPTS, "dead_marker_moved_to": str(dest), "next_attempt": free[0], "next_seed_rule": f"row seed + {RETRY_SEED_STEP} x attempt"}
    write_json(sd / "reopened" / f"{sid}.json", rec)
    return dict(rec, action="reopened")


# ------------------------------------------------------------------------------------------------------------------------ lists, summary, status
def load_plan(plan_path) -> dict:
    d = cc.read_json(plan_path)
    sc = d.get("scenes")
    if not isinstance(sc, dict) or not sc:
        raise Refused(f"{plan_path}: no scenes")
    for sid in sc:
        sid_ok(sid)
    return d


def scene_state(root, sid: str) -> str:
    if done_file(root, sid).exists():
        return "done"
    if dead_file(root, sid).exists():
        return "dead"
    if any(attempt_file(root, sid, k).exists() for k in range(MAX_ATTEMPTS)):
        return "in_progress"
    return "pending"


def status_counts(root, sids: list[str]) -> dict:
    c = {"done": 0, "dead": 0, "in_progress": 0, "pending": 0}
    for s in sids:
        c[scene_state(root, s)] += 1
    c["total"] = len(sids)
    return c


def status_line(c: dict) -> str:
    return " ".join(f"{k}={c[k]}" for k in ("done", "dead", "in_progress", "pending", "total"))


def read_render_times(root) -> list[dict]:
    p = state_dir(root) / "render_times.tsv"
    rows = []
    if p.exists():
        for ln in p.read_text().splitlines():
            f = ln.split("\t")
            if len(f) >= 7:
                try:
                    rows.append({"sid": f[0], "stage": f[1], "secs": float(f[2]), "host": f[3], "gpu": f[4], "attempt": int(f[5]), "rc": int(f[6])})
                except ValueError:
                    continue
    return rows


def scan_lines(root, sid: str) -> dict:
    """capture -> scan dir of one scene (the lines of lists/<subset>/<capture>.txt)."""
    r = os.path.abspath(root)
    d = {a: f"{r}/{ARM_DIR[a]}/scans/{sid}" for a in ARMS}
    for v in VARIANTS:
        for a in ARMS:
            d[f"{v}_{a}"] = f"{r}/var/{v}/{LABEL[a]}/{sid}"
    return d


def build_lists(root, plan_path, now: float | None = None) -> tuple[dict, list[str]]:
    """lists/<all|dev|test>/<capture>.txt (`<sid><TAB><scan dir>`, paired: the same scenes in every file of a subset), lists/summary.json, lists/FINAL_OK.  Only scenes with a done marker whose three QA
    records pass (attempt of the marker) and whose variants are complete are listed.  FINAL_OK only when every scene of the plan has a done or dead marker and nothing is inconsistent.
    -> (summary, problems); problems (a done scene that fails the re-check, ids that differ from plan/ids.txt) make the caller exit nonzero."""
    root = Path(root)
    plan = load_plan(plan_path)
    sids = sorted(plan["scenes"])
    problems: list[str] = []
    ids_txt = root / "plan" / "ids.txt"
    if ids_txt.exists():
        ids = sorted(ln.strip() for ln in ids_txt.read_text().splitlines() if ln.strip())
        if ids != sids:
            problems.append(f"plan/ids.txt ({len(ids)} ids) differs from the scenes of plan.json ({len(sids)})")
    lists_dir = root / "lists"
    (lists_dir / "FINAL_OK").unlink(missing_ok=True)
    times = read_render_times(root)
    per: dict = {}
    listed: list[str] = []
    for sid in sids:
        st = scene_state(root, sid)
        split = str((plan["scenes"][sid] or {}).get("obj_split") or "").upper()
        e: dict = {"status": st, "obj_split": split or None, "listed": False, "redraw": False, "reopened": (root / "state" / "reopened" / f"{sid}.json").exists(), "attempts": {}}
        for k in range(MAX_ATTEMPTS):
            m = read_attempt(root, sid, k)
            if m:
                e["attempts"][str(k)] = {"status": m.get("status"), "seed": m.get("seed"), "reason": m.get("reason"), "failed_gates": {lab: v.get("failed") for lab, v in (m.get("qa") or {}).items()},
                                        "warned_gates": {lab: v.get("warned") for lab, v in (m.get("qa") or {}).items()},
                                        "recipe_flags": {lab: v.get("recipe_flags") for lab, v in (m.get("qa") or {}).items()}}
        used = None
        if st == "done":
            dn = cc.read_json(done_file(root, sid))
            used = int(dn["attempt"])
            e.update(attempt_used=used, seed_used=dn.get("seed"), gpu_host=dn.get("host"), gpu=dn.get("gpu"), recipe_flags=dn.get("recipe_flags"), redraw=used >= ORIGINAL_ATTEMPTS)
            probs = check_done_scene(root, sid, used)
            if probs:
                e["inconsistent"] = probs
                problems.append(f"{sid}: done marker but {'; '.join(probs)}")
            else:
                e["listed"] = True
                listed.append(sid)
                e["failed_gates"] = {lab: (read_json_or_none(qa_file(root, lab, sid)) or {}).get("failed") for lab in LABELS}
                e["warned_gates"] = {lab: (read_json_or_none(qa_file(root, lab, sid)) or {}).get("warned") for lab in LABELS}
        elif st == "dead":
            dd = cc.read_json(dead_file(root, sid))
            e["dead_reason"] = dd.get("reason")
        e["seconds"] = {}
        if used is not None:
            for t in times:
                if t["sid"] == sid and t["attempt"] == used:
                    e["seconds"][t["stage"]] = t["secs"]
        e["seconds_all_attempts"] = {}
        for t in times:
            if t["sid"] == sid:
                e["seconds_all_attempts"][t["stage"]] = e["seconds_all_attempts"].get(t["stage"], 0.0) + t["secs"]
        per[sid] = e
    written: dict = {}
    for subset in SUBSETS:
        sel = [s for s in listed if subset == "all" or per[s]["obj_split"] == subset.upper()]
        for cap in CAPTURES:
            text = "".join(f"{s}\t{scan_lines(root, s)[cap]}\n" for s in sel)
            p = lists_dir / subset / f"{cap}.txt"
            write_text(p, text)
            written[f"{subset}/{cap}.txt"] = hashlib.sha256(text.encode()).hexdigest()
    counts = status_counts(root, sids)
    unknown = [s for s in sids if per[s]["obj_split"] not in ("DEV", "TEST")]
    redrawn = [s for s in sids if per[s].get("redraw")]
    summary = {"set": SET, "recipe": RECIPE, "n_scenes": len(sids), "counts": counts, "n_listed": len(listed), "max_attempts": MAX_ATTEMPTS, "original_attempts": ORIGINAL_ATTEMPTS,
               "n_redrawn": len(redrawn), "redrawn_scenes": redrawn, "redraw_rule": f"a scene whose first {ORIGINAL_ATTEMPTS} attempts failed a capture QA gate is re-drawn with further seeds (row seed + {RETRY_SEED_STEP} x attempt): the same "
                                                                                    f"object, scale 1.0, the same captures and the same gates; `redraw` marks a scene whose accepted attempt is {ORIGINAL_ATTEMPTS} or later; the DEV / TEST fields "
                                                                                    f"here (`obj_split`, lists/dev, lists/test) follow the VOID object-level split: use lists/all and results/voldial/easy_split_v2.tsv",
               "n_dev": sum(1 for s in listed if per[s]["obj_split"] == "DEV"),
               "n_test": sum(1 for s in listed if per[s]["obj_split"] == "TEST"), "scenes_with_unknown_split": unknown, "problems": problems, "attempt_used_counts": {},
               "failed_gate_counts_rejected_attempts": {}, "list_sha256": written, "t": now if now is not None else time.time(), "scenes": per}
    for s in sids:
        if per[s].get("attempt_used") is not None:
            k = str(per[s]["attempt_used"])
            summary["attempt_used_counts"][k] = summary["attempt_used_counts"].get(k, 0) + 1
        for k, a in per[s]["attempts"].items():
            if a["status"] == "failed":
                for lab, gl in (a.get("failed_gates") or {}).items():
                    for g in gl or []:
                        key = f"{lab}:{g}"
                        summary["failed_gate_counts_rejected_attempts"][key] = summary["failed_gate_counts_rejected_attempts"].get(key, 0) + 1
    write_json(lists_dir / "summary.json", summary)
    complete = counts["done"] + counts["dead"] == len(sids) and not problems
    if complete:
        write_json(lists_dir / "FINAL_OK", {"n_scenes": len(sids), "n_done": counts["done"], "n_dead": counts["dead"], "n_listed": len(listed), "list_sha256": written, "t": summary["t"]})
    return summary, problems


# ------------------------------------------------------------------------------------------------------------------------ smoke
def hemi_verdict(spec: dict) -> str:
    """The T6 camera-path sanity gates (`check_hemi_path`) on a composed spec, as text for the smoke line: `ok(<numbers>)`, `FAIL(<problems>)` or `CRASH(<exception>)`; informational only."""
    try:
        h = check_hemi_path(spec)
    except Exception as e:      # noqa: BLE001
        return f"CRASH({type(e).__name__}: {e})"[:200]
    if h["ok"]:
        return f"ok(camera z>={h['cam_z_min_m']:.3f} m, rim clearance>={h['rim_clear_min_m']:.3f} m, distance<={h['dist_max_m']:.3f} m)"
    return f"FAIL({'; '.join(h['problems'])[:240]})"


def smoke_scene(root, sid: str, gate_dir_=None, gate_strict: bool = True) -> tuple[bool, str]:
    """One line of the CPU smoke: what the stock generation produced (items, scale, plate, recipe flags) and whether the T2 / T6 `--settle-only` replays passed (composed spec written, no failure log,
    frame counts, nothing dropped); with `gate_dir_` also the verdict of `python -m synth.qa_gate` on the stock scan (its per-scene JSON `<gate_dir_>/<sid>.json`; missing = the gate did not run).
    When the composed `--settle-only` T6 spec exists its camera-path sanity gates (`check_hemi_path`) are run and the verdict is printed as `hemi=` in the line; it is INFORMATIONAL and never fails the line.
    Bullet physics (no CUDA) is expected here: the physics is not checked."""
    gt = read_json_or_none(scan_dir(root, "T0", sid) / "gt.json")
    spec = read_json_or_none(spec_file(root, "T0", sid))
    bad: list[str] = []
    if gt is None or spec is None:
        return False, f"{sid} FAIL: no stock scan (gt.json / spec.json)"
    items = gt.get("items") or []
    scales = [it.get("scale") for it in spec.get("items") or []]
    c = gt.get("container") or {}
    sq = c.get("square") or 0
    r_out = (c.get("R", 0) + c.get("rim_w", 0)) * ((2 ** (0.5 - 1 / sq)) if sq > 0 else 1.0)
    flags = recipe_flags(gt)
    if len(items) != 1:
        bad.append(f"{len(items)} items")
    if len(scales) != 1 or scales[0] is None or abs(float(scales[0]) - SCALE) > 1e-9:
        bad.append(f"scales {scales}")
    if c.get("kind") != "plate":
        bad.append(f"container {c.get('kind')}")
    if flags != RECIPE_FLAGS:
        bad.append(f"recipe flags {flags}")
    rep, specs = {}, {}
    for arm in ("T2", "T6"):
        sp, why = read_json_or_none(spec_file(root, arm, sid)), failure_reason_of(root, arm, sid)
        specs[arm] = sp
        lr = (sp or {}).get("lowring") or {}
        if why:
            rep[arm] = f"FAIL({why[:160]})"
        elif sp is None:
            rep[arm] = "FAIL(no composed spec)"
        elif lr.get("n_frames") != N_FRAMES[arm] or lr.get("n_dropped"):
            rep[arm] = f"FAIL({lr.get('n_frames')} frames, {lr.get('n_dropped')} dropped)"
        else:
            rep[arm] = f"ok({lr.get('n_frames')} frames, {lr.get('n_dropped')} dropped)"
        if rep[arm].startswith("FAIL"):
            bad.append(f"{arm} replay")
    htxt = f" hemi={hemi_verdict(specs['T6'])}" if specs.get("T6") is not None else ""
    gtxt = ""
    if gate_dir_ is not None:
        g = read_json_or_none(Path(gate_dir_) / f"{sid}.json")
        if g is None:
            gtxt = " gate=missing"
            bad.append("synth.qa_gate did not run")
        else:
            gtxt = f" gate={g.get('status')}{g.get('failed') or ''}" + (f" warned={g.get('warned')}" if g.get("warned") else "")
            if g.get("status") == "fail" and gate_strict:
                bad.append(f"gate {g.get('failed')}")
    line = (f"{sid} items={len(items)} scale={scales[0] if len(scales) == 1 else scales} plate={c.get('kind')} outline_radius_cm={100 * r_out:.1f} square={c.get('square')} "
            f"recipe_flags={','.join(flags or [])} T2={rep['T2']} T6={rep['T6']}{htxt}{gtxt} => {'OK' if not bad else 'FAIL ' + '; '.join(bad)}")
    return not bad, line


# ------------------------------------------------------------------------------------------------------------------------ CLI
def _rows_arg(a):
    return a.rows or str(rows_default(a.out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def add(name, *, sid=True, attempt=False, rows=False):
        p = sp.add_parser(name)
        p.add_argument("--out", default=ROOT)
        if sid:
            p.add_argument("--sid", required=True)
        if attempt:
            p.add_argument("--attempt", type=int, required=True)
        if rows:
            p.add_argument("--rows", default=None, help="job table (default OUT/plan/rows.tsv)")
        return p

    p = add("cmd", attempt=True)
    p.add_argument("--row", required=True, help="the job table (rows.tsv; the row is picked by --sid)")
    p.add_argument("--arm", required=True, choices=ARMS)
    p.add_argument("--code", required=True)
    p.add_argument("--blender", default=BLENDER)
    p.add_argument("--settle-only", action="store_true")
    p.add_argument("--spp", type=int, default=128, help="T0 only (the CPU smoke uses a low value)")
    p = add("check-stock", attempt=True, rows=True)
    p.add_argument("--no-physics-check", action="store_true")
    add("plan-step")
    p = add("begin", attempt=True, rows=True)
    p.add_argument("--job", default="")
    p = add("stage-ok", attempt=True)
    p.add_argument("--stage", required=True, choices=STAGES)
    p = add("record", attempt=True, rows=True)
    p.add_argument("--stage", required=True, choices=STAGES)
    p.add_argument("--rc", type=int, required=True)
    p.add_argument("--secs", type=float, required=True)
    p.add_argument("--host", default="")
    p.add_argument("--gpu", default="")
    p.add_argument("--job", default="")
    p = add("qa", attempt=True, rows=True)
    p.add_argument("--arms", default=",".join(ARMS), help="the captures to check: T0 (the stock scan alone, right after generation) | T0,T2,T6 (default)")
    add("variants")
    add("finish", attempt=True)
    p = add("reject", attempt=True)
    p.add_argument("--reason", required=True)
    add("dead")
    add("reopen")
    p = add("lists", sid=False)
    p.add_argument("--plan", default=None)
    p = add("status", sid=False)
    p.add_argument("--plan", default=None)
    p.add_argument("--sids", default="")
    p.add_argument("--check", action="store_true")
    p = add("smoke-line")
    p.add_argument("--gate-dir", default=None, help="the per-scene JSON of `python -m synth.qa_gate` on the stock scans")
    p.add_argument("--gate-warn-only", action="store_true", help="report a failed gate without failing the line")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "cmd":
            row = load_row(a.row, a.sid)
            sys.stdout.write("\0".join(command_args(row, a.arm, a.attempt, a.out, a.code, a.blender, settle_only=a.settle_only, spp=a.spp)) + "\0")
            return 0
        if a.cmd == "check-stock":
            r = check_stock(load_row(_rows_arg(a), a.sid), a.attempt, a.out, physics=not a.no_physics_check)
            print("ok" if r["ok"] else "FAIL: " + "; ".join(r["problems"]))
            return 0 if r["ok"] else 1
        if a.cmd == "plan-step":
            print(plan_step(a.out, sid_ok(a.sid)))
            return 0
        if a.cmd == "begin":
            begin(a.out, a.sid, a.attempt, load_row(_rows_arg(a), a.sid), a.job)
            return 0
        if a.cmd == "stage-ok":
            return 0 if stage_ok(a.out, a.sid, a.attempt, a.stage) else 1
        if a.cmd == "record":
            row = load_row(_rows_arg(a), a.sid) if a.stage == "gen" else None
            ok, why = record_stage(a.out, row, a.sid, a.attempt, a.stage, a.rc, a.secs, a.host, a.gpu, a.job)
            print("ok" if ok else why)
            return 0 if ok else 1
        if a.cmd == "qa":
            res = qa_scene(load_row(_rows_arg(a), a.sid), a.out, a.attempt, arms=parse_arms(a.arms))
            for lab, r in res["records"].items():
                print(f"{lab} {r['status'].upper()}" + (f": {', '.join(r['failed'])}" if r["failed"] else "") + (f" (warned: {', '.join(r['warned'])})" if r["warned"] else ""))
            print(qa_summary_line(res))
            if res["crashed"]:                  # an exception inside a check is a bug, not a verdict: exit 3 (the sbatch stops and rejects nothing)
                print(crash_line(res), file=sys.stderr)
                return 3
            return 0 if res["ok"] else 1
        if a.cmd == "variants":
            r = build_variants(a.out, sid_ok(a.sid), log=lambda *x: print(*x, flush=True))
            print(f"variants {a.sid}: made {len(r['made'])}, skipped {len(r['skipped'])}, failed {len(r['failed'])}, problems {len(r['problems'])}")
            for k, v in r["failed"].items():
                print(f"variant FAILED {k}: {v}")
            for p_ in r["problems"]:
                print(f"variant problem: {p_}")
            if r["failed"]:                     # `failed` = an exception inside the variant builder (confirmcap.make_variants catches it per variant): a crash, not a verdict -> exit 3
                print(f"VARIANTS CRASHED {a.sid}: " + "; ".join(f"{k}: {v}" for k, v in r["failed"].items())[:600], file=sys.stderr)
                return 3
            return 0 if r["ok"] else 1
        if a.cmd == "finish":
            ok, probs = finish_scene(a.out, sid_ok(a.sid), a.attempt)
            print("done" if ok else "FAIL: " + "; ".join(probs))
            return 0 if ok else 1
        if a.cmd == "reject":
            print(reject_attempt(a.out, sid_ok(a.sid), a.attempt, a.reason))
            return 0
        if a.cmd == "dead":
            d = mark_dead(a.out, sid_ok(a.sid))
            print(f"dead {a.sid}: {d['reason']}")
            return 0
        if a.cmd == "reopen":
            r = reopen_scene(a.out, sid_ok(a.sid))
            print(f"reopened {a.sid}: next attempt {r['next_attempt']} (max attempts {r['max_attempts']}), the dead marker is kept in {r['dead_marker_moved_to']}" if r["action"] == "reopened"
                  else f"{a.sid} is not dead: nothing to reopen (next step: {r['next']})")
            return 0
        if a.cmd == "lists":
            plan = a.plan or str(Path(a.out) / "plan" / "plan.json")
            summary, problems = build_lists(a.out, plan)
            print(f"lists: {summary['n_listed']} scenes listed ({summary['n_dev']} dev, {summary['n_test']} test); {status_line(summary['counts'])}; problems {len(problems)}"
                  + ("; FINAL_OK written" if (Path(a.out) / "lists" / "FINAL_OK").exists() else "; no FINAL_OK"))
            for p_ in problems:
                print(f"problem: {p_}")
            return 1 if problems else 0
        if a.cmd == "status":
            if a.sids.split():
                sids = [sid_ok(s) for s in a.sids.split()]
            else:
                sids = sorted(load_plan(a.plan or str(Path(a.out) / "plan" / "plan.json"))["scenes"])
            c = status_counts(a.out, sids)
            print(status_line(c))
            if a.check and c["done"] + c["dead"] != c["total"]:
                print(f"INCOMPLETE: {c['total'] - c['done'] - c['dead']} scenes without a done or dead marker")
                return 1
            return 0
        if a.cmd == "smoke-line":
            ok, line = smoke_scene(a.out, sid_ok(a.sid), a.gate_dir, gate_strict=not a.gate_warn_only)
            print(line)
            return 0 if ok else 1
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except Exception as e:      # noqa: BLE001
        if a.cmd not in ("qa", "variants"):
            raise
        # an uncaught exception would exit 1 = the code of a failed verdict: make it a crash (3) instead, with the one-line summary as the LAST line of stderr (the sbatch logs it)
        traceback.print_exc(file=sys.stderr)
        print(f"{a.cmd.upper()} CRASHED {a.sid}: {type(e).__name__}: {e}"[:600], file=sys.stderr)
        return 3
    return 2


if __name__ == "__main__":
    sys.exit(main())
