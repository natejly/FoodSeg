"""Driver logic of the one-command real session (scripts/real_session/run_session.sh; track MAIN/realready).  New file: nothing sealed is edited.

The shell script does the transport (ssh, rsync, sbatch, waiting); everything that decides or computes is here, so that it can be unit-tested:

    gates   --prereg P --coordination C --validated V [--parts parts.csv] [--rehearsal]    the two pre-conditions of a pipeline run (below); exit 0 / 5 (marker rule) / 6 (A3 not registered)
    plan    --validated V --scans-root D --out DIR --id ID --remote-session R [--gpu-shards N]    which valid scans to run, GPU shards (one capture tag per shard and mode), lists, Slurm limits
    disk    --out DIR --scans-root D --scans-bytes N [--remote-free-kb K]                    free-disk checks (local output disk, scan disk, cluster scratch); exit 3 when one fails
    score   --items I --scans S --scans-root D --fetch DIR --out DIR ...                      every pipeline x stage order through the registered scorer, per-scan log, failed list, SUMMARY.md
    reproduce --fetch DIR --out DIR                                                          the rehearsal check: the four item measurements against results/frozen/real and results/famm/real
    adapter-check --fetch DIR --out DIR                                                      the sealed adapter against the corrected one on the fetched runner output
    cost / cost-fit / project                                                                measured per-stage costs; the cost model fitted to a finished chain; projected turnaround of a session

What the session computes.  Two PIPELINES (families) are run on every scan, each in two STAGE ORDERS (automatic; masks-first = family M), so four combinations.  An arm name labels (pipeline, capture):
a guided scan (steep orbit + low ring) is the T2 capture, a free scan (steep orbit only) the stock capture; the frozen pipeline reads FROZEN1 on guided and SEG on free scans, the shipped pipeline CAP on guided
and BASE on free scans (docs/REAL_SESSION_A3_DRAFTS.md).  Amendment A3 names the PRIMARY pipeline (the configuration docs/CONFIRM_PREREG.md section 7.4 ships: FROZEN1, CAP, SEG or BASE) and the PRIMARY order;
the primary mode is guided for FROZEN1 / CAP and free for SEG / BASE.  Every combination is scored with the same code; the others are labelled descriptive.

Gates (both are refusals, never silent):
  * amendment A2 (docs/REAL_SESSION_PREREG.md section 8, point 4): before ANY part-1 scan is run through the pipeline or scored, COORDINATION.md must hold a heading line
    containing `REALSESSION-PART2-DECISION: RUN` or `: NO`, and below it a heading containing `REALSESSION-PART1-SCORING-STARTS`.  `marker_gate` only READS the log (through
    realsession_bands.decision_state, the code that later labels the result) and says which heading is missing; it never writes one.
  * amendment A3: the registered text, a `### A3` section of the pre-registration with ONE line `Primary pipeline: FROZEN1 | CAP | SEG | BASE` and ONE line `Primary order: automatic | masks-first`,
    and no draft placeholder left in it.

The adapter: `read_runner_results_real` replaces `realsession_score.read_runner_results` for the runner layout (runs/<arm>/<set>/<scan>.json) in this process only (no sealed file is edited).  What it
changes against the sealed adapter, each point proved by a test on a file written by the real runner: (1) an ERROR ROW of the runner (`{"error": ...}`, no `status`: a crashed cell) is an error, not
an empty result, so a crashed empty-plate control is no longer counted as "0 false items"; (2) status `naming_failed` with no item on an EMPTY-PLATE CONTROL (the pipeline found no food: the
right answer) is zero items, not a runner error; on a food plate it stays an error; (3) a result file that cannot be parsed is an error row (the sealed adapter stops the whole scoring); the same scan
under two sets is an error (the sealed adapter doubles its items); (4) the items of a scan are listed by decreasing volume, so that the sealed matcher (first item of the right name) takes the largest one
when a fragment carries the same name.  For a normal result the output is identical to the sealed adapter's (test).

The tables: `score_combo` repeats the flow of `realsession_bands.main` (same functions, same order) so that the adapter can be swapped in and, when the primary mode is FREE, the two mode names can be
exchanged for the sealed scorer (which has "guided" built in as the primary mode); a banner says so in every file.  A test pins it to `realsession_bands.main` byte for byte for the normal case.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

from eval import coverage_reader as CR
from eval import realsession_bands as BANDS
from eval import realsession_guard as GD
from eval import realsession_score as RS
from eval import realsession_sheet as sheet

ARM = "FROZEN1"
FAMILIES = {"frozen": {"guided": "FROZEN1", "free": "SEG"}, "shipped": {"guided": "CAP", "free": "BASE"}}      # arm that labels (pipeline, capture) for a scan of the given mode
PIPELINES = {"FROZEN1": ("frozen", "guided"), "CAP": ("shipped", "guided"), "SEG": ("frozen", "free"), "BASE": ("shipped", "free")}   # sealed 7.4 "ships" -> (family, primary mode)
ORDERS = (("automatic", "root"), ("masks-first", "root_m"))
CAP_PREFIX = {"guided": "G", "free": "F"}
REPO = Path(__file__).resolve().parents[2]
GPU_SHARD_MAX = 12                  # QOS part_gpu: MaxJobsPerUser 12 (sacctmgr show qos, 2026-12-04)
EXIT_DISK, EXIT_MARKER, EXIT_A3 = 3, 5, 6
SWAP = {"guided": "free", "free": "guided"}

# measured on the two real scans (292 and 207 frames) in the single GPU job 35658155 (H200): seconds per frame; replaced by results/realsession/cost_model.json when it exists
DEFAULT_COST = {"prep": 0.31, "dump_a": 0.45, "lift_a": 0.43, "bundle": 0.08, "dump_b": 0.09, "run": 0.77, "run_m": 0.77, "run_shipped": 0.45, "run_shipped_m": 0.45,
                "prep_fixed_s": 0.0, "lift_a_fixed_s": 0.0, "bundle_fixed_s": 0.0, "run_fixed_s": 0.0, "run_m_fixed_s": 0.0, "run_shipped_fixed_s": 0.0, "run_shipped_m_fixed_s": 0.0,
                "cpu_mem_gb_per_frame": 0.0236, "cpu_mem_safety": 1.5, "cpu_mem_base_gb": 4.0, "cpu_mem_base_gb_measured": None,
                "gpu_a_fixed_s": 110.0, "namer_per_scan_s": 5.0, "gpu_b_fixed_s": 270.0, "a5_per_scan_s": 10.0, "kfb_s": 300.0, "queue_wait_s": 180.0,
                "source": "default: frozen real run 35658155 (H200), docs/FROZEN_CONFIG.md 8.3"}


# ----------------------------------------------------------------------------------------------------------------------------
# Gates
# ----------------------------------------------------------------------------------------------------------------------------

def marker_gate(coordination: str | Path, part1_plates: set[str] | list[str]) -> dict:
    """The marker rule of amendment A2 as a pre-condition of running the pipeline on part-1 scans.  READS the log only (never writes a heading).  `ok` is True for NOT NEEDED (no part-1 plate in
    the sheets) and OK (a RUN / NO decision heading above a SCORING-STARTS heading); every other state refuses and says what is missing."""
    st = BANDS.decision_state(coordination)
    out = {"log": st["log"], "decision": st["decision"], "decision_line": st["decision_line"], "scoring_start_line": st["scoring_start_line"],
           "late_decisions": st["late_decisions"], "ok": False, "state": "", "message": ""}
    d, m = BANDS.MARK_DECISION, BANDS.MARK_SCORING
    if not part1_plates:
        out.update(ok=True, state="NOT NEEDED", message="no part-1 plate in the sheets: the rule concerns part-1 scans only")
        return out
    if not st["log_found"]:
        out.update(state="NO LOG", message=f"the decision log {st['log']} was not found: the order of the two A2 headings cannot be verified, so no part-1 scan may be run or scored")
    elif st["decision"] is None and st["scoring_start_line"] is None:
        out.update(state="WAITING FOR THE DECISION ENTRY",
                   message=(f"no heading line of {st['log']} contains `{d} RUN` or `{d} NO`. Amendment A2 (point 4) requires that entry (dated, the reason in the body) BEFORE any part-1 scan is run "
                            f"through the pipeline or scored; then, just before the run, an entry whose heading contains `{m}`. This program never writes either heading: the owner / planner appends them, in that order, then runs the command again"))
    elif st["decision"] is None:
        out.update(state="UNSATISFIABLE",
                   message=(f"the `{m}` heading (line {st['scoring_start_line']}) has no `{d} RUN|NO` heading above it" + (f" (decision headings only below it: {st['late_decisions']})" if st["late_decisions"] else "")
                            + ". The log is append-only, so the order can no longer be right: the part-2 claim could only be a POST HOC CONTINUATION (A2 point 4; the +-5 % claim on part 1 is not affected). Ask the planner before anything is run"))
    elif st["scoring_start_line"] is None:
        out.update(state="WAITING FOR THE SCORING-START ENTRY",
                   message=(f"the part-2 decision is logged ({st['decision']}, line {st['decision_line']}). Append now, and not earlier, an entry whose heading line contains `{m}` "
                            "(it announces the first pipeline run on a part-1 scan), then run this command again. This program never writes it"))
    else:
        out.update(ok=True, state="OK", message=f"decision {st['decision']} at line {st['decision_line']} stands above the scoring-start entry at line {st['scoring_start_line']}")
    return out


def a3_gate(prereg: str | Path) -> dict:
    """Is amendment A3 registered?  A `### A3` section of the pre-registration with exactly ONE line `Primary pipeline: FROZEN1|CAP|SEG|BASE` (the configuration docs/CONFIRM_PREREG.md section 7.4 ships)
    and exactly ONE line `Primary order: automatic|masks-first`, and no draft placeholder (`<<`, `2026-12-DD`).  Returns registered, primary_pipeline, primary_order, family, mode (and `primary` = the order)."""
    p = Path(prereg)
    out = {"file": str(p), "registered": False, "primary": None, "primary_order": None, "primary_pipeline": None, "family": None, "mode": None, "frame_n": None, "message": ""}
    if not p.is_file():
        out["message"] = f"{p} not found"
        return out
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    start = next((i for i, ln in enumerate(lines) if re.match(r"^###\s+A3\b", ln)), None)
    if start is None:
        out["message"] = ("no `### A3` section in the pre-registration: neither the primary pipeline nor the primary stage order is registered "
                          "(A1 point 6: no scan is taken, no verdict is defined, before they are)")
        return out
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{2,3}\s", lines[i])), len(lines))
    sec = "\n".join(lines[start:end])
    if "<<" in sec or "2026-12-DD" in sec:
        out["message"] = "the `### A3` section still holds draft placeholders (`<<...>>` or `2026-12-DD`): it is an unfinished draft, not a registered amendment"
        return out
    orders = re.findall(r"Primary order:?\*{0,2}\s*(automatic|masks-first)\b", sec, re.I)
    pipes = re.findall(r"Primary pipeline:?\*{0,2}\s*(FROZEN1|CAP|SEG|BASE)\b", sec)
    if len(orders) != 1 or len(pipes) != 1:
        out["message"] = (f"the `### A3` section must hold exactly one line `Primary pipeline: FROZEN1|CAP|SEG|BASE` and exactly one line `Primary order: automatic|masks-first` "
                          f"(found {len(pipes)} and {len(orders)}: delete the alternatives that were not chosen)")
        return out
    frames = re.findall(r"Frame handling:?\*{0,2}\s*N\s*=\s*(\d+|all)\b", sec, re.I)           # optional (track MAIN/realsub, docs/REAL_SUBSAMPLE.md): the frames per scan the pipeline is run on
    if len({f.lower() for f in frames}) > 1:
        out["message"] = (f"the `### A3` section holds several different `Frame handling: N = ...` lines ({sorted(set(frames))}): delete the alternatives that were not chosen")
        return out
    fam, mode = PIPELINES[pipes[0]]
    out.update(registered=True, primary=orders[0].lower(), primary_order=orders[0].lower(), primary_pipeline=pipes[0], family=fam, mode=mode,
               frame_n=(None if not frames else "all" if frames[0].lower() == "all" else int(frames[0])),
               message=f"A3 registered: primary pipeline = {pipes[0]} ({fam} pipeline, read on the {mode} scans), primary order = {orders[0].lower()}"
                       + ("" if not frames else f", frame handling N = {frames[0].lower()}"))
    return out


def frame_handling(a3: dict, arg: str = "auto", check_run: bool = False, rehearsal: bool = False) -> dict:
    """The frames per scan this run uses: `n` (int, or None = all frames), where it came from, and whether the command may go on.  `arg` is the --subsample value: `auto` (the registered A3
    clause `Frame handling: N = ...` when A3 holds one, else all frames), `all` or a number.  An explicit value that differs from the registered clause is refused, except in a rehearsal and in
    the all-frame check of the first plate (`--allframe-check`), which the clause itself prescribes."""
    reg = a3.get("frame_n") if a3.get("registered") else None
    want = None if reg in (None, "all") else int(reg)
    if arg == "auto":
        if reg is None:
            return {"ok": True, "n": None, "source": "default", "registered": None,
                    "message": "frame handling: all frames (no registered A3 clause `Frame handling: N = ...`: nothing is subsampled; the 46 GB session would take about 17 h to upload)"}
        return {"ok": True, "n": want, "source": "A3", "registered": reg, "message": f"frame handling: N = {reg} from the registered amendment A3"}
    try:
        n = None if arg.lower() == "all" else int(arg)
    except ValueError:
        return {"ok": False, "n": None, "source": "command line", "registered": reg, "message": f"--subsample must be auto, all or a number >= 2 (got {arg!r})"}
    if n is not None and n < 2:
        return {"ok": False, "n": None, "source": "command line", "registered": reg, "message": f"--subsample must be at least 2 (the first and last frame are kept), got {n}"}
    if reg is not None and n != want and not (check_run or rehearsal):
        return {"ok": False, "n": n, "source": "command line", "registered": reg,
                "message": (f"--subsample {arg} conflicts with the registered amendment A3 (Frame handling: N = {reg}). The frame handling of the session is fixed before any processing; "
                            "the registered N is what this run must use (leave --subsample out)")}
    note = ("" if reg is not None else " (the pre-registration does not fix the frame handling here)") if not rehearsal else " (rehearsal)"
    return {"ok": True, "n": n, "source": "command line", "registered": reg,
            "message": f"frame handling: {'all frames' if n is None else f'N = {n}'} from the command line" + (" (the all-frame check of the first plate)" if check_run else note)}


def read_part1_plates(validated: dict, parts_csv: str | Path | None) -> set[str]:
    plates = set(validated["summary"]["plate_kinds"])
    if not parts_csv:
        return plates
    parts = BANDS.read_parts(parts_csv, plates)
    return {p for p, k in parts.items() if k == 1}


# ----------------------------------------------------------------------------------------------------------------------------
# The corrected adapter
# ----------------------------------------------------------------------------------------------------------------------------

def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _error(msg: str, arm: str, status: str | None = None) -> dict:
    return {"items": [], "error": msg, "n_frames": None, "names_given": False, "source": f"frozen:{arm}", "status": status}


def read_runner_results_real(path: str | Path, arm: str = ARM, control_scans=frozenset()) -> dict[str, dict]:
    """The runner layout `path/runs/<arm>/<set>/<scan>.json` -> {scan: {"items": [...], "error": str | None, ...}} for realsession_score (format of `RS.read_runner_results`)."""
    out: dict[str, dict] = {}
    seen: dict[str, Path] = {}
    for f in sorted(Path(path).glob(f"runs/{arm}/*/*.json")):
        if f.name.endswith(".lift.json"):
            continue
        scan = f.name[:-len(".json")]
        if scan in seen:
            out[scan] = _error(f"result found under two sets ({seen[scan].parent.name}, {f.parent.name})", arm)
            continue
        seen[scan] = f
        try:
            r = json.loads(f.read_text())
        except ValueError as e:
            out[scan] = _error(f"unreadable result file ({str(e)[:80]})", arm)
            continue
        items_raw = r.get("items") or []
        status = r.get("status")
        if "error" in r and not items_raw:
            out[scan] = _error(f"pipeline error: {str(r['error'])[:140]}", arm, "error")
            continue
        if not items_raw and str(status) in ("failed", "naming_failed"):
            if str(status) == "naming_failed" and scan in control_scans:
                out[scan] = {"items": [], "error": None, "n_frames": None, "names_given": False, "source": f"frozen:{arm}", "status": status,
                             "note": "naming_failed on an empty-plate control: the pipeline found no food (counted as 0 false items)"}
            else:
                out[scan] = _error(f"status {status}: {'; '.join(map(str, r.get('warnings', [])))[:120]}", arm, str(status))
            continue
        items = []
        for it in items_raw:
            vol = _num(it.get("volume_pipeline_ml", it.get("volume_ml")))
            items.append({"name": str(it.get("name", "")), "volume_ml": vol, "mass_g": _num(it.get("mass_g")), "kcal": _num(it.get("kcal")),
                          "volume_on_ml": None, "mass_on_g": None, "kcal_on": None,
                          "item_id": it.get("id"), "kind": it.get("kind"), "name_source": it.get("name_source")})
        items.sort(key=lambda x: -(x["volume_ml"] or 0.0))
        out[scan] = {"items": items, "error": None, "n_frames": None, "names_given": False, "source": f"frozen:{arm}", "status": status}
    return out


def read_session_results_real(path, session: dict, tag: str = "base", arm_guided: str | None = None, arm_free: str | None = None) -> dict[str, dict]:
    """Drop-in for `RS.read_session_results` (same signature): guided scans from `arm_guided`, free scans from `arm_free` (default: the same arm), control plates told to the adapter."""
    controls = {s["scan_folder"] for s in session["scans"] if session["summary"]["plate_kinds"].get(s["plate_id"]) == "control"}
    ag, af = arm_guided or arm_free or ARM, arm_free or arm_guided or ARM
    g = read_runner_results_real(path, ag, controls)
    f = g if af == ag else read_runner_results_real(path, af, controls)
    out: dict[str, dict] = {}
    for sc in session["scans"]:
        src = g if sc["mode"] == "guided" else f
        if sc["scan_folder"] in src:
            out[sc["scan_folder"]] = src[sc["scan_folder"]]
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Plan: which scans, which shards, which limits
# ----------------------------------------------------------------------------------------------------------------------------

def load_cost(path: str | Path | None) -> dict:
    p = Path(path) if path else REPO / "results" / "realsession" / "cost_model.json"
    if p.is_file():
        return {**DEFAULT_COST, **json.loads(p.read_text())}
    return dict(DEFAULT_COST)


def scan_size(folder: Path) -> tuple[int, int]:
    """(frames, bytes) of the files the pipeline reads: meta.json, frames.jsonl, rgb/, depth/, conf/ (smooth_depth/ and coverage_voxels.bin are not read and not uploaded)."""
    meta = {}
    try:
        meta = json.loads((folder / "meta.json").read_text())
    except (OSError, ValueError):
        pass
    nrgb = 0
    tot = 0
    for sub in ("rgb", "depth", "conf"):
        d = folder / sub
        if d.is_dir():
            with os.scandir(d) as it:
                for e in it:
                    if e.is_file():
                        tot += e.stat().st_size
                        nrgb += 1 if sub == "rgb" else 0
    for fn in ("meta.json", "frames.jsonl"):
        if (folder / fn).is_file():
            tot += (folder / fn).stat().st_size
    sf = meta.get("savedFrames")
    return (int(sf) if isinstance(sf, int) else nrgb), tot


def balance(units: list[dict], k: int) -> list[list[dict]]:
    """Longest-processing-time assignment of scans (by frames) to k shards; deterministic."""
    shards: list[list[dict]] = [[] for _ in range(k)]
    load = [0] * k
    for u in sorted(units, key=lambda u: (-u["frames"], u["folder"])):
        j = min(range(k), key=lambda i: (load[i], i))
        shards[j].append(u)
        load[j] += u["frames"]
    return shards


def stage_s(cost: dict, stage: str, frames: float) -> float:
    """Seconds of one CPU stage for a scan of `frames` frames: a fixed part (the pose refinement works on at most 36 views whatever the frame count, plus start-up) and a per-frame part;
    `<stage>_fixed_s` is 0 in the default cost model (then the stage is proportional to the frames) and fitted from the scale test in results/realsession/cost_model.json."""
    return cost.get(f"{stage}_fixed_s", 0.0) + cost[stage] * frames


def hms(seconds: float) -> str:
    s = int(math.ceil(seconds / 60.0)) * 60
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:00"


def plan_session(validated: dict, scans_root: Path, session_id: str, remote_session: str, gpu_shards: int | None = None, cost: dict | None = None,
                 target_gpu_s: float = 2700.0, only_plates: set[str] | list[str] | None = None) -> dict:
    """The scans to run (valid ones with a folder under scans_root), their shards, the CPU array size and the Slurm limits (3 x the cost-model estimate, at least 45 min).  A shard (capture tag) holds
    scans of ONE mode, because the arms of a scan follow its mode: tags G00, G01, ... for guided scans, F00, F01, ... for free scans."""
    cost = cost or DEFAULT_COST
    units, skipped = [], []
    keep = {p.upper() for p in only_plates} if only_plates else None            # --only-plates: the all-frame check of the first plate runs that plate's scans only
    for s in validated["scans"]:
        if keep is not None and str(s["plate_id"]).upper() not in keep:
            continue
        folder = Path(scans_root) / s["scan_folder"]
        if not s["valid"]:
            skipped.append({"folder": s["scan_folder"], "reason": "not run: marked invalid (" + "; ".join(s["invalid_reasons"]) + ")"})
        elif not (folder / "meta.json").is_file():
            skipped.append({"folder": s["scan_folder"], "reason": f"not run: folder or meta.json not found under {scans_root}"})
        else:
            frames, nbytes = scan_size(folder)
            units.append({"folder": s["scan_folder"], "plate": s["plate_id"], "mode": s["mode"], "frames": frames, "bytes": nbytes})
    total_frames = sum(u["frames"] for u in units)
    gpu_per_frame = cost["dump_a"] + cost["dump_b"]
    by_mode = {m: [u for u in units if u["mode"] == m] for m in ("guided", "free")}
    modes = [m for m in ("guided", "free") if by_mode[m]]
    k = gpu_shards if gpu_shards else max(1, min(GPU_SHARD_MAX, math.ceil(total_frames * gpu_per_frame / target_gpu_s)))
    k = max(len(modes), min(k, GPU_SHARD_MAX, max(1, len(units))))
    alloc: dict[str, int] = {}
    if len(modes) == 1:
        alloc[modes[0]] = k
    elif len(modes) == 2:
        fg = sum(u["frames"] for u in by_mode["guided"])
        ff = sum(u["frames"] for u in by_mode["free"])
        kg = min(max(1, round(k * fg / max(1, fg + ff))), k - 1)
        alloc = {"guided": kg, "free": k - kg}
    caps: list[str] = []
    shards: list[list[dict]] = []
    for m in modes:
        n = max(1, min(alloc[m], len(by_mode[m])))
        for j, sh in enumerate(balance(by_mode[m], n)):
            cap = f"{CAP_PREFIX[m]}{j:02d}"
            for u in sh:
                u["cap"] = cap
            caps.append(cap)
            shards.append(sh)
    nsh = max(1, min(len(units), 56))
    mx = max((sum(u["frames"] for u in sh) for sh in shards), default=0)
    mxn = max((len(sh) for sh in shards), default=0)
    est_a = cost["gpu_a_fixed_s"] + mxn * cost["namer_per_scan_s"] + mx * cost["dump_a"]
    est_b = cost["gpu_b_fixed_s"] + mxn * cost["a5_per_scan_s"] + mx * cost["dump_b"]
    big = max((u["frames"] for u in units), default=0)
    est_cpu = max(stage_s(cost, "prep", big), stage_s(cost, "lift_a", big) + stage_s(cost, "bundle", big), stage_s(cost, "run", big) + stage_s(cost, "run_shipped", big),
                  stage_s(cost, "run_m", big) + stage_s(cost, "run_shipped_m", big))
    lim = lambda est, lo=2700.0: hms(min(12 * 3600.0, max(lo, 3.0 * est)))      # noqa: E731   GPU stages and the kcal fallback: 3 x the estimate
    # CPU stages: 4 x the estimate and at least 2 h: the whole-chain scale test ran the same stage (k = 4, 1168 frames) in 2616 s where the single cells summed to 1450 s (1.8 x, other jobs on the node), and a
    # Slurm time-out kills every cell of the task that has not finished, which the analysis counts as a pipeline failure; a generous limit costs nothing
    mem_gb = max(32, int(math.ceil(cost["cpu_mem_base_gb"] + cost["cpu_mem_safety"] * cost["cpu_mem_gb_per_frame"] * big)))      # a cell's peak RSS grows with its frames (rehearsal: 22.6 MB per frame)
    plan = {"session_id": session_id, "remote_session": remote_session, "scans_root": str(scans_root), "n_scans": len(units), "total_frames": total_frames, "total_bytes": sum(u["bytes"] for u in units),
            "n_guided": len(by_mode["guided"]), "n_free": len(by_mode["free"]), "caps": caps, "nsh": nsh, "units": units, "skipped": skipped,
            "estimate_s": {"gpu_a_per_shard": est_a, "gpu_b_per_shard": est_b, "cpu_largest_scan_stage": est_cpu, "kfb": cost["kfb_s"]},
            "limits": {"GPUA_TIME": lim(est_a), "GPUB_TIME": lim(est_b), "KFB_TIME": lim(cost["kfb_s"] + 120.0 * len(units) / 10), "CPU_TIME": hms(min(12 * 3600.0, max(7200.0, 4.0 * est_cpu))), "CPU_MEM": f"{mem_gb}G"},
            "cost_model": cost.get("source")}
    return plan


def write_plan(plan: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "plan.json").write_text(json.dumps(plan, indent=1))
    ld = out / "lists"
    shutil.rmtree(ld, ignore_errors=True)
    ld.mkdir()
    for cap in plan["caps"]:
        lines = [f"real\t{plan['remote_session']}/scans/{u['folder']}\n" for u in plan["units"] if u["cap"] == cap]
        (ld / f"{cap}.txt").write_text("".join(sorted(lines)))
    (out / "upload_list.txt").write_text("".join(u["folder"] + "\n" for u in plan["units"]))
    env = {"CAPS": ",".join(plan["caps"]), "NSH": plan["nsh"], "N_SCANS": plan["n_scans"], "TOTAL_BYTES": plan["total_bytes"], "TOTAL_FRAMES": plan["total_frames"], **plan["limits"]}
    (out / "plan.env").write_text("".join(f"{k}={v}\n" for k, v in env.items()))


# ----------------------------------------------------------------------------------------------------------------------------
# Disk
# ----------------------------------------------------------------------------------------------------------------------------

def disk_checks(out_dir: Path, scans_root: Path, scans_bytes: int, remote_free_kb: int | None, min_out_gb: float = 5.0, remote_factor: float = 2.0, remote_extra_gb: float = 20.0) -> list[dict]:
    """[{name, ok, free_gb, need_gb, note}]: the output disk, the scan disk (informational), the cluster scratch (scans x factor + extra for the stage outputs)."""
    gb = 1024.0 ** 3
    out = []
    f_out = shutil.disk_usage(out_dir).free / gb
    out.append({"name": "local output disk", "ok": f_out >= min_out_gb, "free_gb": round(f_out, 1), "need_gb": min_out_gb, "path": str(out_dir)})
    f_sc = shutil.disk_usage(scans_root).free / gb
    out.append({"name": "scan disk (information: part 2 and later sessions need 70 GB free, REAL_SESSION.md section 0)", "ok": True, "free_gb": round(f_sc, 1), "need_gb": None, "path": str(scans_root)})
    if remote_free_kb is not None:
        need = scans_bytes / gb * remote_factor + remote_extra_gb
        out.append({"name": "cluster scratch", "ok": remote_free_kb / (1024.0 ** 2) >= need, "free_gb": round(remote_free_kb / (1024.0 ** 2), 1), "need_gb": round(need, 1), "path": "$S"})
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Scoring: one (pipeline, order) combination through the registered scorer
# ----------------------------------------------------------------------------------------------------------------------------

def swap_modes(session: dict) -> dict:
    """The validated session with the two mode names exchanged: for a primary mode of FREE (A3: SEG or BASE ships), because `realsession_score.tables` has "guided" built in as the primary mode."""
    s = dict(session)
    s["scans"] = [dict(x, mode=SWAP.get(x["mode"], x["mode"])) for x in session["scans"]]
    return s


def swap_banner(primary_pipeline: str | None) -> str:
    return (f"> **MODE SWAP (amendment A3: primary pipeline {primary_pipeline} is read on the FREE scans).** The sealed scorer has \"guided\" built in as its primary mode, so in this file the word "
            "\"guided\" stands for the **FREE** scans (the primary mode, one scan per item) and the word \"free\" for the **GUIDED** scans (steep orbit + low ring); \"S1 free minus guided\" is "
            "therefore the guided-scan error minus the free-scan error.\n\n")


def score_combo(session: dict, fetch_root: Path, arm_guided: str, arm_free: str, primary_mode: str, parts: dict | None, coordination: Path, label: str, boot: int, seed: int,
                out: Path, primary_pipeline: str | None = None, primary_band: float = BANDS.PRIMARY_BAND_PCT, secondary_band: float = BANDS.SECONDARY_BAND_PCT) -> dict:
    """The flow of `realsession_bands.main` (validate -> results -> rows -> tables -> bands / two-part -> markdown) for one set of run files, with the adapter of this module and, for a primary mode of
    FREE, the two mode names exchanged.  Writes tables.json / tables.md (and tables_all.* with parts) under `out`; returns {"T", "T_all", "plan"}."""
    results = read_session_results_real(fetch_root, session, arm_guided=arm_guided, arm_free=arm_free)     # read under the TRUE modes
    eff = swap_modes(session) if primary_mode == "free" else session
    names_given = all(v.get("names_given", True) for v in results.values()) if results else True
    how = "name" if names_given else "hybrid"
    with GD.installed():                                         # amendment A6: an item of non-positive volume takes no part in the volume pairing of the registered matcher (it no longer raises)
        rows = RS.build_rows(eff, results, how)
    nonpositive = GD.session_report(session, results, how, arm_guided, arm_free)
    meta = {"names_given": names_given, "match": how}
    T_all, plan = None, None
    if parts is None:
        T = RS.tables(eff, rows, boot, seed, meta)
        BANDS.apply_bands(T, primary_band, secondary_band)
    else:
        T, T_all, plan = BANDS.two_part_analysis(eff, rows, parts, boot, seed, meta, primary_band, secondary_band, BANDS.decision_state(coordination))
    out.mkdir(parents=True, exist_ok=True)
    (out / "tables.json").write_text(json.dumps(T, indent=1, default=str))
    md = BANDS.write_markdown(T, BANDS.subset_session(eff, {p for p, k in parts.items() if k == 1}) if parts else eff, label)
    if parts is not None:
        md += "\n" + BANDS.two_part_section(T, T_all, plan)
    if primary_mode == "free":
        md = md.replace("\n", "\n\n" + swap_banner(primary_pipeline), 1)
    (out / "tables.md").write_text(md)
    if T_all is not None:
        (out / "tables_all.json").write_text(json.dumps(T_all, indent=1, default=str))
        md_all = BANDS.write_markdown(T_all, eff, label + ", all plates")
        md_all = (md_all.replace("\n", "\n\n> **All plates of both parts: this file decides the SECONDARY claim only (the PRIMARY claim is decided on part 1 alone, "
                                 "tables.md); every other number here is descriptive.**\n", 1)
                  .replace("## P1. PRIMARY:", "## P1 on all plates (the PRIMARY claim is not decided here):").replace("## P2. PRIMARY:", "## P2 on all plates (descriptive):"))
        md_all = md_all + "\n" + BANDS.two_part_section(T, T_all, plan)
        if primary_mode == "free":
            md_all = md_all.replace("\n", "\n\n" + swap_banner(primary_pipeline), 1)
        (out / "tables_all.md").write_text(md_all)
    return {"T": T, "T_all": T_all, "plan": plan, "results": results, "nonpositive": nonpositive, "how": how}


# ----------------------------------------------------------------------------------------------------------------------------
# Per-scan log, failed list, summary
# ----------------------------------------------------------------------------------------------------------------------------

def _run_files(fetch: Path, root_name: str, arm: str = ARM) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted((fetch / root_name).glob(f"runs/{arm}/*/*.json")):
        try:
            out[f.name[:-5]] = json.loads(f.read_text())
        except ValueError:
            out[f.name[:-5]] = {"error": "unreadable result file"}
    return out


def refine_info(r: dict) -> dict:
    rf = (((r.get("support") or {}).get("pose_correct") or {}).get("refine")) or {}
    car = (r.get("support") or {}).get("carve") or {}
    mode = rf.get("mode")
    return {"refine": {"refine": "accepted", "refused": "refused"}.get(mode, mode), "gain_all": rf.get("gain_all"), "gain_obj": rf.get("gain_obj"), "mask_note": rf.get("mask_note"),
            "estimator": None if "used" not in car else ("carve" if car.get("used") else "plane closing"), "carve_why": car.get("why")}


def fail_reason(res: dict | None, st: dict | None, family: str = "frozen") -> str | None:
    """Why a scan has no usable result in one combination (None when it has one)."""
    if res is None:
        miss = (st or {}).get(f"first_missing_{family}", (st or {}).get("first_missing"))
        return "no result file" + (f"; first missing stage: {miss}" if miss else "") + (f"; {st.get('names8b_failed')}" if st and st.get("names8b_failed") else "")
    if "error" in res and not res.get("items"):
        return "pipeline error: " + str(res["error"])[:160]
    if not res.get("items"):
        why = "; ".join(map(str, res.get("warnings", [])))[:120]
        miss = (st or {}).get(f"first_missing_{family}", (st or {}).get("first_missing"))
        return f"status {res.get('status')}: no item" + (f" ({why})" if why else "") + (f"; first missing stage: {miss}" if miss else "")
    return None


def item_text(res: dict | None) -> str:
    if not res or not res.get("items"):
        return ""
    its = sorted(res["items"], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0))
    f = lambda x, d=1: "n/a" if x is None else f"{x:.{d}f}"          # noqa: E731
    return "; ".join(f"{i.get('name')}: {f(i.get('volume_pipeline_ml', i.get('volume_ml')))} mL, {f(i.get('mass_g'))} g, {f(i.get('kcal'))} kcal" for i in its)         # no "|": it is a markdown cell


def _tag(family: str, order: str) -> str:
    return f"{'fz' if family == 'frozen' else 'sh'}_{'auto' if order == 'automatic' else 'm'}"


def scan_log(validated: dict, scans_root: Path, fetch: Path, plan: dict | None, primary_family: str = "frozen", derived_root: Path | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    """(per-scan rows, per-item rows of every pipeline x order, failed rows).  A scan is read under the arm of its mode in each pipeline (guided: FROZEN1 / CAP, free: SEG / BASE)."""
    status = json.loads((fetch / "stage_status.json").read_text()) if (fetch / "stage_status.json").is_file() else {}
    cache: dict[tuple[str, str, str], dict[str, dict]] = {}

    def runs(root: str, arm: str) -> dict[str, dict]:
        if (root, arm, "") not in cache:
            cache[(root, arm, "")] = _run_files(fetch, root, arm)
        return cache[(root, arm, "")]

    skipped = {s["folder"]: s["reason"] for s in (plan or {}).get("skipped", [])}
    rows, items, failed = [], [], []
    seen_fail: set = set()
    for sc in validated["scans"]:
        folder = sc["scan_folder"]
        meta: dict = {}
        try:
            meta = json.loads((Path(scans_root) / folder / "meta.json").read_text())
        except (OSError, ValueError):
            pass
        cov = None
        try:
            c = meta.get("coverage")
            cov = CR.summary_row(c) if c else None
        except (KeyError, TypeError):
            cov = None
        row = {"scan_folder": folder, "plate_id": sc["plate_id"], "mode_sheet": sc["mode"], "guide_mode_meta": meta.get("guideMode"), "stop_reason": sc.get("stop_reason"),
               "scan_valid": sc["valid"], "invalid_reasons": "; ".join(sc["invalid_reasons"]), "frames": meta.get("savedFrames") if isinstance(meta.get("savedFrames"), int) else sc.get("saved_frames"),
               "cov_completion_pct": None if cov is None else cov["completion_pct"], "cov_complete_at_end": None if cov is None else cov["complete_at_end"],
               "cov_scan_seconds": None if cov is None else cov["scan_seconds"], "cov_complete_reached_s": None if cov is None else cov["complete_reached_s"],
               "cov_ring_pct": None if cov is None else cov["ring_pct"], "cov_min_item_pct": None if cov is None else cov["min_item_pct"],
               "cov_sectors_low_seen": None if cov is None else cov["sectors_low_seen"], "cov_cap_hit": None if cov is None else cov["cap_hit"],
               "cov_frames_dropped": None if cov is None else cov["frames_dropped"]}
        if derived_root is not None:                       # frame subsampling: `frames` is the full scan (meta.json of the full scan, with its coverage summary), `frames_used` what the pipeline ran on
            try:
                dm = json.loads((Path(derived_root) / folder / "meta.json").read_text())
            except (OSError, ValueError):
                dm = {}
            row["frames_used"] = dm.get("savedFrames") if isinstance(dm.get("savedFrames"), int) else None
        names: dict = {}
        for family, arms in FAMILIES.items():
            arm = arms[sc["mode"]] if sc["mode"] in arms else arms["guided"]
            for order, root in ORDERS:
                res = runs(root, arm).get(folder)
                tg = _tag(family, order)
                info = refine_info(res) if res and "error" not in res else {"refine": None, "gain_all": None, "gain_obj": None, "estimator": None, "mask_note": None, "carve_why": None}
                row.update({f"arm_{tg}": arm, f"status_{tg}": None if res is None else ("error" if "error" in res else res.get("status")), f"refine_{tg}": info["refine"],
                            f"refine_gain_{tg}": None if info["gain_all"] is None else round(info["gain_all"], 3), f"estimator_{tg}": info["estimator"],
                            f"n_items_{tg}": None if res is None else len(res.get("items") or []), f"items_{tg}": item_text(res), f"seconds_{tg}": None if res is None else res.get("seconds")})
                names[(family, order)] = sorted(str(i.get("name")) for i in (res or {}).get("items") or [])
                for rank, it in enumerate(sorted((res or {}).get("items") or [], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0)), 1):
                    items.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "pipeline": family, "arm": arm, "order": order, "rank_by_volume": rank, "item_id": it.get("id"),
                                  "name": it.get("name"), "name_source": it.get("name_source"), "kind": it.get("kind"), "volume_ml": it.get("volume_pipeline_ml", it.get("volume_ml")),
                                  "mass_g": it.get("mass_g"), "kcal": it.get("kcal"), "nutrition_kind": (it.get("nutrition_provenance") or {}).get("kind")})
                if folder in skipped:
                    reason, who = skipped[folder], ("both", "both")
                elif not sc["valid"]:
                    reason, who = "not run: marked invalid", ("both", "both")
                else:
                    reason, who = fail_reason(res, status.get(folder), family), (family, order)
                if reason:
                    key = (folder, who, reason)
                    if key not in seen_fail:
                        seen_fail.add(key)
                        failed.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "pipeline": who[0], "order": who[1], "arm": arm if who[0] != "both" else "", "reason": reason})
        flags = []
        for family in FAMILIES:
            if names[(family, "automatic")] != names[(family, "masks-first")]:
                flags.append(f"{family}: names differ between the orders")
            if row[f"n_items_{_tag(family, 'automatic')}"] != row[f"n_items_{_tag(family, 'masks-first')}"]:
                flags.append(f"{family}: item count differs between the orders")
        row["flags"] = "; ".join(flags)
        rows.append(row)
    return rows, items, failed


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    fields = fields or (list(rows[0].keys()) if rows else [])
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def scan_log_md(rows: list[dict], primary_family: str = "frozen") -> str:
    f1 = lambda x, d=0: "" if x is None else (f"{x:.{d}f}" if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x))   # noqa: E731
    p, q = ("fz", "sh") if primary_family == "frozen" else ("sh", "fz")
    pn, qn = ("frozen", "shipped") if primary_family == "frozen" else ("shipped", "frozen")
    arms = lambda fam: f"{FAMILIES[fam]['guided']} on guided scans, {FAMILIES[fam]['free']} on free scans"      # noqa: E731
    kept = lambda r: f" (kept {r['frames_used']})" if r.get("frames_used") else ""                                  # noqa: E731   frame subsampling: the frames the pipeline ran on
    L = [f"Columns after `valid`: for the {pn} pipeline ({arms(pn)}) the pose-refinement decision and the estimator of the automatic order / the masks-first order, "
         f"then the items (name: volume, mass, kcal) of both orders; then the items of the {qn} pipeline ({arms(qn)}).", "",
         f"| scan | plate | mode (sheet / meta) | stop | frames | covered % (end) | valid | refinement auto / M | estimator auto / M | status auto / M | {pn}: items, automatic | {pn}: items, masks-first | {qn}: items, automatic | {qn}: items, masks-first | flags |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scan_folder']} | {r['plate_id']} | {r['mode_sheet']} / {r['guide_mode_meta'] or '-'} | {r['stop_reason'] or ''} | {f1(r['frames'])}{kept(r)} | {f1(r['cov_completion_pct'], 0)} ({f1(r['cov_complete_at_end'])}) | "
                 f"{'yes' if r['scan_valid'] else 'no'} | {r[f'refine_{p}_auto'] or '-'} / {r[f'refine_{p}_m'] or '-'} | {r[f'estimator_{p}_auto'] or '-'} / {r[f'estimator_{p}_m'] or '-'} | "
                 f"{r[f'status_{p}_auto'] or '-'} / {r[f'status_{p}_m'] or '-'} | {r[f'items_{p}_auto']} | {r[f'items_{p}_m']} | {r[f'items_{q}_auto']} | {r[f'items_{q}_m']} | {r['flags']} |")
    return "\n".join(L) + "\n"


def failed_md(failed: list[dict]) -> str:
    if not failed:
        return "No scan failed: every valid scan has a usable result in every pipeline and stage order.\n"
    L = ["| scan | plate | mode | pipeline | order | arm | reason |", "|---|---|---|---|---|---|---|"]
    for r in failed:
        L.append(f"| {r['scan_folder']} | {r['plate_id']} | {r['mode']} | {r['pipeline']} | {r['order']} | {r['arm']} | {str(r['reason']).replace('|', '/').replace(chr(10), ' ')} |")
    return "\n".join(L) + "\n"


def run_scoring(session_dir: Path, out: Path, fetch: Path, scans_root: Path, coordination: Path, label: str, boot: int, seed: int, a3: dict, plan: dict | None,
                items_csv: Path, scans_csv: Path, plates_csv: Path | None, parts_csv: Path | None, rehearsal: bool = False, derived_root: Path | None = None,
                regions_csv: Path | None = None, refmasks: Path | None = None, submitted_dir: Path | None = None) -> dict:
    """Every pipeline x stage order through the registered scorer (`score_combo`), then the per-scan log, the failed list and SUMMARY.md.  With `regions_csv` the added sensitivity row of amendment A5
    (region identity, `eval.realsession_idmatch`) is computed AFTER all of the above and appended to SUMMARY.md; the registered files are written first and are identical with and without it."""
    out.mkdir(parents=True, exist_ok=True)
    validated = sheet.validate_session(items_csv, scans_csv, plates_csv, scans_root)
    if validated["errors"]:
        raise SystemExit(f"{len(validated['errors'])} sheet errors: fix them first")
    parts = BANDS.read_parts(parts_csv, validated["summary"]["plate_kinds"]) if parts_csv else None
    pfam, pmode = (a3["family"], a3["mode"]) if a3.get("registered") else (None, "guided")
    tabs: dict[tuple[str, str], dict] = {}
    nonpositive: list[dict] = []                                                                  # amendment A6: the items whose volume is not a positive finite number, every combination
    for family, arms in FAMILIES.items():
        for order, root in ORDERS:
            res = score_combo(validated, fetch / root, arms["guided"], arms["free"], pmode, parts, coordination, f"{label}, {family} pipeline, {order} order", boot, seed,
                              out / "tables" / family / order, a3.get("primary_pipeline"))
            tabs[(family, order)] = res["T"]
            nonpositive += [dict(r, combination=f"{family} / {order}", pipeline=family, order=order) for r in res["nonpositive"]]
    rows, items, failed = scan_log(validated, scans_root, fetch, plan, pfam or "frozen", derived_root)
    write_csv(out / "per_scan_log.csv", rows)
    (out / "per_scan_log.md").write_text("# Per-scan log (every pipeline and stage order)\n\n" + scan_log_md(rows, pfam or "frozen"))
    write_csv(out / "per_item_all.csv", items)
    write_csv(out / "failed_scans.csv", failed, ["scan_folder", "plate_id", "mode", "pipeline", "order", "arm", "reason"])
    (out / "failed_scans.md").write_text("# Scans that failed, and why\n\n" + failed_md(failed))
    summary = summary_md(tabs, a3, label, validated, rows, failed, rehearsal, coordination, pmode)
    write_csv(out / "nonpositive_items.csv", nonpositive, GD.COLUMNS)
    summary += GD.section_markdown(nonpositive)
    summary += readout_note(validated, fetch, out, label, a3, boot, seed, "density" if rehearsal else "displacement")
    (out / "SUMMARY.md").write_text(summary)                                                   # the registered part is on disk BEFORE the added row is computed, whatever happens to it
    if regions_csv is not None:
        try:
            summary += region_note(validated, fetch, out, label, a3, boot, seed, regions_csv, scans_root, refmasks, submitted_dir, parts, coordination, pmode, tabs, derived_root)
        except Exception as e:                                                                   # noqa: BLE001  (the import of the module included: nothing in the added row may stop the registered tables)
            summary += "\n## P1 under region identity (amendment A5; sensitivity, no claim)\n\n" + f"**NOT PRODUCED:** {e!r}. The registered tables are not affected.\n"
        (out / "SUMMARY.md").write_text(summary)
    return {"tables": tabs, "rows": rows, "failed": failed}


def region_note(validated: dict, fetch: Path, out: Path, label: str, a3: dict, boot: int, seed: int, regions_csv: Path, scans_root: Path, refmasks: Path | None, submitted_dir: Path | None,
                parts: dict | None, coordination: Path, pmode: str, tabs: dict, derived_root: Path | None = None) -> str:
    """The added sensitivity row of amendment A5 (`eval.realsession_idmatch`): P1 and P2 with the physical identity of every item fixed by an annotated image region, next to the registered matcher
    on the same scans, with the counts of missing, extra and ambiguous items.  Secondary and descriptive like the readout: whatever goes wrong there is said in SUMMARY.md and never stops the registered tables."""
    from eval import realsession_idmatch as ID
    return ID.idmatch_note(validated, fetch, out, label, a3, boot, seed, regions_csv, scans_root, refmasks, submitted_dir, parts, coordination, pmode, tabs, derived_root)


def readout_note(validated: dict, fetch: Path, out: Path, label: str, a3: dict, boot: int, seed: int, reference: str = "displacement") -> str:
    """The three-volume readout of amendment A3 point 6 (`eval.realsession_threevol`, stage rs_tv of the chain): written next to the tables when the fetched folder holds its files.  It is secondary and
    descriptive, so whatever goes wrong here is said in SUMMARY.md and never stops the registered tables."""
    head = "\n## Three-volume readout (amendment A3 point 6; secondary, descriptive, no claim)\n\n"
    if not (Path(fetch) / "tv").is_dir():
        return head + "**NOT PRODUCED:** the fetched folder has no `tv/` (stage `rs_tv` of the chain did not run or left no file). Nothing else of the session depends on it; the report says so.\n"
    try:
        from eval import realsession_threevol as TV
        res = TV.write_readout(validated, fetch, out, label, boot, seed, a3.get("primary_order") if a3.get("registered") else None, reference)
    except Exception as e:                                                                   # noqa: BLE001
        (out / "THREE_VOLUMES.md").write_text(f"# Three-volume readout: NOT PRODUCED\n\n{e!r}\n")
        return head + f"**NOT PRODUCED:** {e!r} (see `THREE_VOLUMES.md`).\n"
    n_ok = sum(1 for r in res["rows"] if r["status"] == "ok" and r["identity_ok"])
    return head + (f"`THREE_VOLUMES.md` and `three_volumes.csv`: shipped gate, forced carving and plane closing for every item of the frozen pipeline in both stage orders ({len(res['rows'])} rows, {n_ok} with all three "
                   "volumes and the identity check passed); every row that has not says why in its `status`. The two policy arms of amendment A7 (P3 and P5 of the size study; descriptive, no claim, no band) are columns "
                   "and rows of the same files. The arms E1 to E4 of amendment A8 (plane closing, the forced carve and two blends of the two; the estimator question Q_E and the scan-level effect; descriptive, no claim, "
                   "no band) are further columns of `three_volumes.csv`, the section \"Amendment A8\" of `THREE_VOLUMES.md` and the files `a8_arms_items.csv` and `a8_arms_scans.csv`.\n")


def summary_md(tabs: dict, a3: dict, label: str, validated: dict, rows: list[dict], failed: list[dict], rehearsal: bool, coordination: Path, pmode: str) -> str:
    s = validated["summary"]
    L = [f"# Real session: {label}", ""]
    if rehearsal:
        L += ["**REHEARSAL: not the registered session.** The sheets are the SAMPLE sheets (handbook-density volumes, not displacement; neither scan used the guide); the A2 / A3 gates were not applied; "
              "no verdict below is a result.", ""]
    L += [f"Sheets: {s['food_items']} food items on {len({i['plate_id'] for i in validated['items'] if i['kind'] == 'food'})} plates, {s['valid_volume_food_items']} valid for volume; "
          f"{s['scans']} scans ({s['valid_scans']} valid); sheet warnings {s['warnings']}, errors {s['errors']}.",
          ("Amendment A3: " + (f"**primary pipeline = {a3['primary_pipeline']}** ({a3['family']} pipeline, P1 read on the **{pmode}** scans), **primary order = {a3['primary_order']}**; the same pipeline in the other order is the registered sensitivity analysis (no claim), every other row is descriptive."
                               if a3.get("registered") else "**NOT REGISTERED**: no combination is labelled primary; all four are computed with the same code and shown side by side (P1 read on the guided scans).")), ""]
    if pmode == "free":
        L += [swap_banner(a3.get("primary_pipeline")).strip(), ""]
    L += ["## P1 by pipeline and stage order (cluster-robust t decision interval, plates as clusters; amendment A1 bands)", "",
          "| pipeline (arm on guided / free scans) | order | role | items | plates | mean signed volume error, % [95 % CI] | PRIMARY (+-5 %) | SECONDARY (+-3 %) | procedure check |", "|---|---|---|---|---|---|---|---|---|"]
    for family, arms in FAMILIES.items():
        for order, _ in ORDERS:
            p1 = tabs[(family, order)]["P1"]
            primary = a3.get("registered") and a3["family"] == family and a3["primary_order"] == order
            sens = a3.get("registered") and a3["family"] == family and a3["primary_order"] != order              # amendment A3 point 2: the primary pipeline in the other order is a registered sensitivity analysis
            role = "**PRIMARY**" if primary else ("sensitivity (A3)" if sens else ("descriptive" if a3.get("registered") else "-"))
            L.append(f"| {family} ({arms['guided']} / {arms['free']}) | {order} | {role} | {p1['n_items']} | {p1['n_plates']} | {RS.fmt_ci(p1['ci'])} | {p1['bands'][0]['verdict']} | {p1['bands'][1]['verdict']} | {p1['procedure_gate']} |")
    L += ["", "Full tables (S0-S5, P2, controls, calibration) of every combination: `tables/<pipeline>/<order>/tables.md` (and `tables_all.md` when `parts.csv` was given).", ""]
    L += ["## Per scan and item, every combination (volumes in mL, pipeline items as found)", "", "| scan | mode | frozen, automatic | frozen, masks-first | shipped, automatic | shipped, masks-first |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scan_folder']} | {r['mode_sheet']} | {r['items_fz_auto']} | {r['items_fz_m']} | {r['items_sh_auto']} | {r['items_sh_m']} |")
    L += ["", f"## Failed scans: {len(failed)} row(s)", "", failed_md(failed), f"Decision log read: `{coordination}`.", "",
          "Per-scan log: `per_scan_log.md` / `.csv` (frames, coverage summary, guided or free, refinement accepted or refused, estimator, names, volume, mass, kcal in every combination); "
          "items of every combination: `per_item_all.csv`.", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------------------------------------
# Rehearsal check against the existing real tables
# ----------------------------------------------------------------------------------------------------------------------------

def _find_run(fetch: Path, root: str, arms: tuple[str, ...], scan: str) -> dict:
    """The result of `scan` under the first of `arms` that has one (the arm follows the scan's mode, which this check does not need to know)."""
    for arm in arms:
        j = _run_files(fetch, root, arm).get(scan)
        if j is not None:
            return j
    return {}


def reproduce(fetch: Path, frozen_json: Path, famm_json: Path, tol_ml: float = 1e-6) -> dict:
    """The rehearsal's four item measurements (2 scans x 2 items) in each pipeline and order against the existing real tables: the frozen pipeline (arms FROZEN1 / SEG) against the FROZEN1 rows of
    results/frozen/real/real_table.json (automatic) and results/famm/real/famm_real.json (masks-first); the shipped pipeline (arms CAP / BASE) against their BASE rows (same instances, names from the
    shipped 8B namer).  Items are paired with the reference rows by volume rank within a scan, as those tables pair them; volume, mass and kcal are compared."""
    ft = json.loads(frozen_json.read_text())["rows"]
    fm = json.loads(famm_json.read_text())["rows"]
    out: dict = {"combos": {}, "pass": True, "reference_kcal": reference_kcal_check(ft)}
    for family, ref_arm in (("frozen", "FROZEN1"), ("shipped", "BASE")):
        arms = tuple(FAMILIES[family].values())
        for order, root, ref, vkey, mkey, kkey, nkey in (("automatic", "root", [r for r in ft if r["arm"] == ref_arm and "vol" in r and r.get("true")], "vol", "mass", "kcal", "pred"),
                                                         ("masks-first", "root_m", [r for r in fm if r["arm"] == ref_arm and r.get("true")], "vol_m", "mass_m", "kcal_m", "name_m")):
            rows = []
            for scan in sorted({r["scan"] for r in ref}):
                res = _find_run(fetch, root, arms, scan)
                its = sorted(res.get("items") or [], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0))
                rr = sorted([r for r in ref if r["scan"] == scan], key=lambda r: -r[vkey])
                for i, r in enumerate(rr):
                    it = its[i] if i < len(its) else None
                    v = None if it is None else it.get("volume_pipeline_ml", it.get("volume_ml"))
                    rows.append({"scan": scan, "true": r["true"], "ref_name": r.get(nkey), "name": None if it is None else it.get("name"), "ref_vol_ml": r[vkey], "vol_ml": v,
                                 "d_vol_ml": None if v is None else v - r[vkey], "ref_mass_g": r[mkey], "mass_g": None if it is None else it.get("mass_g"),
                                 "d_mass_g": None if it is None or it.get("mass_g") is None else it["mass_g"] - r[mkey], "ref_kcal": r.get(kkey), "kcal": None if it is None else it.get("kcal")})
            ok = bool(rows) and all(r["vol_ml"] is not None and abs(r["d_vol_ml"]) <= tol_ml * max(1.0, abs(r["ref_vol_ml"])) for r in rows)
            out["combos"][f"{family} / {order}"] = {"rows": rows, "n": len(rows), "reference_arm": ref_arm, "pass": ok,
                                                    "max_abs_dvol_ml": max((abs(r["d_vol_ml"]) for r in rows if r["d_vol_ml"] is not None), default=None)}
            out["pass"] = out["pass"] and ok
    return out


def reference_kcal_check(real_table_rows: list[dict]) -> list[dict]:
    """The reference kcal of results/frozen/real/real_table.json (table kcal per 100 g of the TRUE name x the weighed mass, computed by the sealed `frozen_score.real_table`, whose level depends on call
    order) recomputed with `eval.realsession_kcal.reference_kcal` (explicit level L1b, order independent): they must agree for the two existing scans (kiwi and sweet potato are exact table rows).  []
    when the nutrition tables are not available on this machine."""
    try:
        from eval import realsession_kcal as K
        import foodscan.nutrition  # noqa: F401
    except Exception:                                                                     # noqa: BLE001
        return []
    seen, out = set(), []
    for r in real_table_rows:
        key = (r.get("true"), r.get("mass_true"))
        if r.get("kcal_ref") is None or not r.get("true") or key in seen:
            continue
        seen.add(key)
        mine = K.reference_kcal(r["true"], float(r["mass_true"]))
        out.append({"true": r["true"], "mass_g": r["mass_true"], "sealed_reference_kcal": r["kcal_ref"], "explicit_level_reference_kcal": mine,
                    "diff": None if mine is None else mine - r["kcal_ref"], "exact_local_row": K.exact_local_row(r["true"])})
    return out


def reproduce_md(res: dict) -> str:
    f = lambda x, d=3: "n/a" if x is None else f"{x:.{d}f}"           # noqa: E731
    L = ["# Rehearsal against the existing real tables", ""]
    for name, o in res["combos"].items():
        L += [f"## {name}: {'PASS' if o['pass'] else 'FAIL'} ({o['n']} item measurements against the {o['reference_arm']} rows, max |d volume| {f(o['max_abs_dvol_ml'], 6)} mL)", "",
              "| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |", "|---|---|---|---|---|---|---|---|---|"]
        for r in o["rows"]:
            L.append(f"| {r['scan']} | {r['true']} | {r['ref_name']} | {r['name']} | {f(r['ref_vol_ml'])} | {f(r['vol_ml'])} | {f(r['d_vol_ml'], 6)} | {f(r['ref_mass_g'], 2)} / {f(r['mass_g'], 2)} | {f(r['ref_kcal'], 2)} / {f(r['kcal'], 2)} |")
        L.append("")
    if res.get("reference_kcal"):
        L += ["## Reference kcal (table kcal per 100 g of the true name x weighed mass), sealed `real_table` against `realsession_kcal` at the explicit level L1b", "",
              "| true item | weighed mass g | sealed reference kcal | explicit-level reference kcal | difference | exact table row |", "|---|---|---|---|---|---|"]
        for r in res["reference_kcal"]:
            L.append(f"| {r['true']} | {r['mass_g']} | {f(r['sealed_reference_kcal'], 2)} | {f(r['explicit_level_reference_kcal'], 2)} | {f(r['diff'], 4)} | {r['exact_local_row']} |")
        L.append("")
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------------------------------------
# The sealed adapter against the corrected one on real runner output
# ----------------------------------------------------------------------------------------------------------------------------

def adapter_check(fetch: Path) -> dict:
    """`realsession_score.read_runner_results` (sealed) and `read_runner_results_real` on every arm directory of the fetched roots.  For a normal result they must give the same items; every scan
    where they differ (an error row, a `naming_failed` control, an unreadable file, a scan under two sets) is listed with both readings."""
    out: dict = {"cells": 0, "identical": 0, "differ": [], "sealed_failed": []}
    for root in ("root", "root_m"):
        base = fetch / root
        for armdir in sorted((base / "runs").glob("*")) if (base / "runs").exists() else []:
            arm = armdir.name
            try:
                old = RS.read_runner_results(base, arm=arm)
            except Exception as e:                                                       # noqa: BLE001
                old = None
                out["sealed_failed"].append({"root": root, "arm": arm, "error": f"{type(e).__name__}: {str(e)[:100]}"})
            new = read_runner_results_real(base, arm)
            for scan in sorted(new):
                out["cells"] += 1
                n = new[scan]
                o = None if old is None else old.get(scan)
                key = lambda i: (i["name"], round(i["volume_ml"] or 0, 9), round(i["mass_g"] or 0, 9), round(i["kcal"] or 0, 9))     # noqa: E731
                same = o is not None and o["error"] == n["error"] and sorted(map(key, o["items"])) == sorted(map(key, n["items"]))
                if same:
                    out["identical"] += 1
                else:
                    out["differ"].append({"root": root, "arm": arm, "scan": scan, "sealed": None if o is None else {"error": o["error"], "n_items": len(o["items"])},
                                          "corrected": {"error": n["error"], "n_items": len(n["items"])}})
    return out


def adapter_check_md(res: dict) -> str:
    L = ["# Sealed adapter (`realsession_score.read_runner_results`) against the corrected adapter (`realsession_driver.read_runner_results_real`), on the fetched runner output", "",
         f"{res['cells']} result files (every arm of both stage orders): **{res['identical']} read identically**, {len(res['differ'])} differ, the sealed adapter raised on {len(res['sealed_failed'])} arm directories.", ""]
    if res["differ"]:
        L += ["| root | arm | scan | sealed reading | corrected reading |", "|---|---|---|---|---|"]
        for d in res["differ"]:
            L.append(f"| {d['root']} | {d['arm']} | {d['scan']} | {d['sealed']} | {d['corrected']} |")
        L.append("")
    for f in res["sealed_failed"]:
        L.append(f"- the sealed adapter stopped on {f['root']} / {f['arm']}: {f['error']}")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# Cost report and projection
# ----------------------------------------------------------------------------------------------------------------------------

def cost_report(fetch: Path, plan: dict | None) -> dict:
    """Per-stage seconds per scan and per frame from stage_times.csv, GPU job accounting from accounting.psv."""
    rows = []
    p = fetch / "stage_times.csv"
    if p.is_file():
        rows = list(csv.DictReader(p.open()))
    frames = {u["folder"]: u["frames"] for u in (plan or {}).get("units", [])}
    by: dict[str, list[tuple[float, int]]] = {}
    for r in rows:
        key = r["stage"] + (f" {r['arm']}" if r.get("arm") else "")
        by.setdefault(key, []).append((float(r["seconds"]), frames.get(r["scan"], 0)))
    stages = {}
    for st, v in sorted(by.items()):
        sec = sum(x for x, _ in v)
        fr = sum(n for _, n in v)
        stages[st] = {"scans": len(v), "seconds_total": round(sec, 1), "seconds_per_scan_mean": round(sec / len(v), 1), "frames": fr, "seconds_per_frame": None if not fr else round(sec / fr, 4)}
    acc = []
    ap = fetch / "accounting.psv"
    if ap.is_file():
        for ln in ap.read_text().splitlines():
            c = ln.split("|")
            if len(c) >= 12:
                acc.append({"job": c[0], "name": c[1], "partition": c[2], "alloc": c[3], "elapsed_s": int(c[4]) if c[4].isdigit() else None, "totalcpu": c[5], "maxrss": c[6], "state": c[7], "exit": c[8],
                            "start": c[9], "end": c[10], "node": c[11]})
    gpu = [a for a in acc if "gres/gpu" in a["alloc"] and "." not in a["job"] and a["elapsed_s"] is not None]
    return {"stages": stages, "gpu_jobs": [{k: a[k] for k in ("job", "name", "partition", "elapsed_s", "state", "node")} for a in gpu], "gpu_seconds": sum(a["elapsed_s"] for a in gpu),
            "accounting_rows": len(acc), "accounting": acc}


def fit_cost(fetch: Path, plan: dict) -> dict:
    """Measured per-frame and fixed costs of one finished chain, in the keys of DEFAULT_COST: seconds per frame of prep, SAM 3 pass A (dump_a) and pass B (dump_b), lift-a, bundle, and of the runs of
    both pipelines in both orders (frozen = FROZEN1 / SEG, shipped = CAP / BASE); the fixed seconds of a GPU job of stage a (server start, model loads) and of stage b (A5 retrieval, server start,
    A5 answers, model loads), the namer seconds per scan, the elapsed seconds of the kcal-fallback job.  Frames per scan come from the plan; GPU elapsed seconds from the accounting."""
    rows = list(csv.DictReader((fetch / "stage_times.csv").open())) if (fetch / "stage_times.csv").is_file() else []
    frames = {u["folder"]: u["frames"] for u in plan["units"]}
    ratio: dict[str, list[float]] = {}
    for r in rows:
        fr = frames.get(r["scan"])
        if not fr:
            continue
        arm, st = r.get("arm", ""), r["stage"]
        key = {"prep": "prep", "dump": "dump_a", "lift-a": "lift_a", "bundle": "bundle", "dumpb": "dump_b"}.get(st)
        if st == "run":
            key = "run" if arm in ("FROZEN1", "SEG") else "run_shipped"
        elif st == "run-M":
            key = "run_m" if arm in ("FROZEN1", "SEG") else "run_shipped_m"
        if key:
            ratio.setdefault(key, []).append((float(r["seconds"]), fr))
    out = dict(DEFAULT_COST)
    for k, v in ratio.items():
        out[k] = round(sum(a for a, _ in v) / sum(b for _, b in v), 4)
    acc = cost_report(fetch, plan)["accounting"]
    by_job = {a["job"]: a for a in acc if "." not in a["job"]}
    names = [float(r["seconds"]) for r in rows if r["stage"] == "names8b"]
    if names:
        out["namer_per_scan_s"] = round(sum(names) / len(names), 2)
    fixed_a, fixed_b = [], []
    for job, a in by_job.items():
        if a["elapsed_s"] is None or "gres/gpu" not in a["alloc"]:
            continue
        name = re.sub(r"^rsub_", "rs_", a["name"])                                          # the frame-subsampling measurement runs the same chain under the job prefix rsub_
        logs = lambda r: re.sub(r"^rsub_", "rs_", r["log"])                                  # noqa: E731
        if name == "rs_gpu_a":
            mine = [r for r in rows if r["stage"] == "dump" and logs(r).startswith(f"rs_gpu_a-{job}")]
            caps = {r["cap"] for r in mine}
            nm = [float(r["seconds"]) for r in rows if r["stage"] == "names8b" and r["cap"] in caps]
            fixed_a.append(a["elapsed_s"] - sum(float(r["seconds"]) for r in mine) - sum(nm))
        elif name == "rs_gpu_b":
            mine = [r for r in rows if r["stage"] == "dumpb" and logs(r).startswith(f"rs_gpu_b-{job}")]
            fixed_b.append(a["elapsed_s"] - sum(float(r["seconds"]) for r in mine))
        elif name == "rs_kfb":
            out["kfb_s"] = float(a["elapsed_s"])
    if fixed_a:
        out["gpu_a_fixed_s"] = round(sum(fixed_a) / len(fixed_a), 1)
    if fixed_b:
        out["gpu_b_fixed_s"] = round(sum(fixed_b) / len(fixed_b), 1)
        out["a5_per_scan_s"] = 0.0                                                      # inside the fixed seconds of the stage-b job
    gpu = sorted({a["alloc"].split("gres/gpu:")[1].split("=")[0] for a in by_job.values() if "gres/gpu:" in a["alloc"]})
    out["source"] = f"measured: {len(plan['units'])} scans, {plan['total_frames']} frames, GPU types {gpu}, session {plan['session_id']}"
    return out


def project(cost: dict, n_guided: int = 41, n_free: int = 15, frames_guided: float = 1125.0, frames_free: float = 450.0, gpu_jobs: int = 12, cpu_tasks: int = 56,
            queue_wait_s: float | None = None, upload_gb: float = 0.0, upload_mb_s: float = 50.0) -> dict:
    """Hours from 'the last scan is on this machine' to 'the tables exist' for a session, from per-frame costs (critical path through the chain's stages; concurrency = what the account allows:
    12 GPU jobs (QOS part_gpu MaxJobsPerUser) and a CPU array of up to 56 tasks, with the largest scan setting the CPU stage length).  Both pipelines in both orders are included."""
    n = n_guided + n_free
    queue_wait_s = cost.get("queue_wait_s", 0.0) if queue_wait_s is None else queue_wait_s
    frames_total = n_guided * frames_guided + n_free * frames_free
    big = max(frames_guided, frames_free)
    shards = max(1, min(gpu_jobs, n))
    per_shard_frames = frames_total / shards
    per_shard_scans = n / shards
    cpu_waves = math.ceil(n / cpu_tasks)
    t = {"upload": upload_gb * 1024.0 / upload_mb_s,
         "prep": cpu_waves * stage_s(cost, "prep", big),
         "gpu_a": cost["gpu_a_fixed_s"] + per_shard_scans * cost["namer_per_scan_s"] + per_shard_frames * cost["dump_a"],
         "mid": cpu_waves * (stage_s(cost, "lift_a", big) + stage_s(cost, "bundle", big)),
         "gpu_b": cost["gpu_b_fixed_s"] + per_shard_scans * cost["a5_per_scan_s"] + per_shard_frames * cost["dump_b"],
         "run": cpu_waves * (stage_s(cost, "run", big) + stage_s(cost, "run_shipped", big)), "run_m": cpu_waves * (stage_s(cost, "run_m", big) + stage_s(cost, "run_shipped_m", big)), "kfb": cost["kfb_s"],
         "collect_and_fetch": 120.0}
    total = sum(t.values()) + 6 * queue_wait_s
    return {"inputs": {"n_guided": n_guided, "n_free": n_free, "frames_guided": frames_guided, "frames_free": frames_free, "frames_total": frames_total, "gpu_jobs": shards, "cpu_tasks": cpu_tasks,
                       "queue_wait_s_per_stage": queue_wait_s, "queued_stages": 6},
            "seconds": {k: round(v, 0) for k, v in t.items()}, "total_hours": round(total / 3600.0, 2),
            "gpu_hours": round((shards * (cost["gpu_a_fixed_s"] + cost["gpu_b_fixed_s"]) + frames_total * (cost["dump_a"] + cost["dump_b"]) + n * (cost["namer_per_scan_s"] + cost["a5_per_scan_s"]) + cost["kfb_s"]) / 3600.0, 2)}


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gates")
    g.add_argument("--prereg", type=Path, default=REPO / "docs" / "REAL_SESSION_PREREG.md")
    g.add_argument("--coordination", type=Path, default=BANDS.DEFAULT_COORDINATION)
    g.add_argument("--validated", type=Path, required=True)
    g.add_argument("--parts", type=Path)
    g.add_argument("--rehearsal", action="store_true", help="REHEARSAL: report both gates but do not refuse")
    g.add_argument("--out", type=Path)
    p = sub.add_parser("plan")
    p.add_argument("--validated", type=Path, required=True)
    p.add_argument("--scans-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--remote-session", required=True)
    p.add_argument("--gpu-shards", type=int)
    p.add_argument("--cost-model", type=Path)
    p.add_argument("--only-plates", help="comma list of plate ids: only the scans of these plates are planned (the all-frame check of the first plate)")
    fn = sub.add_parser("frame-n")
    fn.add_argument("--prereg", type=Path, default=REPO / "docs" / "REAL_SESSION_PREREG.md")
    fn.add_argument("--subsample", default="auto", help="auto | all | N")
    fn.add_argument("--check-run", action="store_true", help="the all-frame check of the first plate: an explicit value may differ from the registered N")
    fn.add_argument("--rehearsal", action="store_true")
    fn.add_argument("--out", type=Path, help="write FRAME_N=<N|all> here (sourced by run_session.sh)")
    d = sub.add_parser("disk")
    d.add_argument("--out", type=Path, required=True)
    d.add_argument("--scans-root", type=Path, required=True)
    d.add_argument("--scans-bytes", type=int, required=True)
    d.add_argument("--remote-free-kb", type=int)
    d.add_argument("--min-out-gb", type=float, default=5.0)
    s = sub.add_parser("score")
    s.add_argument("--items", type=Path, required=True)
    s.add_argument("--scans", type=Path, required=True)
    s.add_argument("--plates", type=Path)
    s.add_argument("--parts", type=Path)
    s.add_argument("--scans-root", type=Path, required=True)
    s.add_argument("--fetch", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--plan", type=Path)
    s.add_argument("--coordination", type=Path, default=BANDS.DEFAULT_COORDINATION)
    s.add_argument("--prereg", type=Path, default=REPO / "docs" / "REAL_SESSION_PREREG.md")
    s.add_argument("--label", default="session")
    s.add_argument("--boot", type=int, default=RS.BOOT_B)
    s.add_argument("--seed", type=int, default=RS.BOOT_SEED)
    s.add_argument("--rehearsal", action="store_true")
    s.add_argument("--derived-root", type=Path, help="frame subsampling: the folder of derived scan folders the pipeline ran on (the scans root stays the full scans)")
    s.add_argument("--regions", type=Path, help="amendment A5: the annotation file regions.csv (one point per food and scan); the added sensitivity row is computed when it is given (a missing file says so in SUMMARY.md)")
    s.add_argument("--refmasks", type=Path, help="amendment A5: the fetched reference-frame label maps (default: refmasks/ next to --fetch)")
    s.add_argument("--submitted-dir", type=Path, help="amendment A5: the sheets as copied at submission (chain/submitted_sheets); regions.csv is compared with its copy there")
    r = sub.add_parser("reproduce")
    r.add_argument("--fetch", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--frozen", type=Path, default=REPO / "results" / "frozen" / "real" / "real_table.json")
    r.add_argument("--famm", type=Path, default=REPO / "results" / "famm" / "real" / "famm_real.json")
    ac = sub.add_parser("adapter-check")
    ac.add_argument("--fetch", type=Path, required=True)
    ac.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("cost")
    c.add_argument("--fetch", type=Path, required=True)
    c.add_argument("--plan", type=Path)
    c.add_argument("--out", type=Path, required=True)
    cf = sub.add_parser("cost-fit")
    cf.add_argument("--fetch", type=Path, required=True)
    cf.add_argument("--plan", type=Path, required=True)
    cf.add_argument("--out", type=Path, required=True)
    q = sub.add_parser("project")
    q.add_argument("--cost-model", type=Path)
    q.add_argument("--gpu-jobs", type=int, default=12)
    q.add_argument("--queue-wait-s", type=float, default=None)
    q.add_argument("--upload-gb", type=float, default=0.0)
    q.add_argument("--upload-mb-s", type=float, default=50.0)
    a = ap.parse_args(argv)

    if a.cmd == "gates":
        v = json.loads(a.validated.read_text())
        part1 = read_part1_plates(v, a.parts)
        mk, a3 = marker_gate(a.coordination, part1), a3_gate(a.prereg)
        res = {"marker": mk, "a3": a3, "rehearsal": a.rehearsal}
        if a.out:
            a.out.write_text(json.dumps(res, indent=1))
        print(f"A2 marker rule: {mk['state']}: {mk['message']}")
        print(f"A3 primary pipeline and stage order: {a3['message']}")
        if a.rehearsal:
            print("REHEARSAL: the gates are reported, not enforced")
            return 0
        if not mk["ok"]:
            return EXIT_MARKER
        if not a3["registered"]:
            return EXIT_A3
        return 0
    if a.cmd == "frame-n":
        res = frame_handling(a3_gate(a.prereg), a.subsample, a.check_run, a.rehearsal)
        print(res["message"])
        if not res["ok"]:
            return EXIT_A3
        if a.out:
            a.out.write_text(f"FRAME_N={'all' if res['n'] is None else res['n']}\n")
        return 0
    if a.cmd == "plan":
        v = json.loads(a.validated.read_text())
        plan = plan_session(v, a.scans_root, a.id, a.remote_session, a.gpu_shards, load_cost(a.cost_model), only_plates=[x for x in (a.only_plates or "").split(",") if x] or None)
        write_plan(plan, a.out)
        print(f"plan: {plan['n_scans']} scans to run ({plan['n_guided']} guided, {plan['n_free']} free; {plan['total_frames']} frames, {plan['total_bytes'] / 1024 ** 3:.2f} GB), "
              f"{len(plan['caps'])} GPU shard(s) {plan['caps']}, CPU arrays of {plan['nsh']}, {len(plan['skipped'])} skipped, limits {plan['limits']}")
        return 0
    if a.cmd == "disk":
        res = disk_checks(a.out, a.scans_root, a.scans_bytes, a.remote_free_kb, a.min_out_gb)
        for x in res:
            print(f"{'ok  ' if x['ok'] else 'FAIL'} {x['name']}: {x['free_gb']} GB free" + ("" if x["need_gb"] is None else f", needs {x['need_gb']} GB"))
        return 0 if all(x["ok"] for x in res) else EXIT_DISK
    if a.cmd == "score":
        a3 = a3_gate(a.prereg)
        plan = json.loads(a.plan.read_text()) if a.plan and a.plan.is_file() else None
        run_scoring(Path("."), a.out, a.fetch, a.scans_root, a.coordination, a.label, a.boot, a.seed, a3, plan, a.items, a.scans, a.plates, a.parts, a.rehearsal, a.derived_root,
                    a.regions, a.refmasks, a.submitted_dir)
        print(f"tables, per-scan log, failed list and SUMMARY.md written to {a.out}")
        return 0
    if a.cmd == "reproduce":
        res = reproduce(a.fetch, a.frozen, a.famm)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "reproduce.json").write_text(json.dumps(res, indent=1))
        (a.out / "reproduce.md").write_text(reproduce_md(res))
        print(reproduce_md(res))
        return 0 if res["pass"] else 1
    if a.cmd == "adapter-check":
        res = adapter_check(a.fetch)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "adapter_check.json").write_text(json.dumps(res, indent=1))
        (a.out / "adapter_check.md").write_text(adapter_check_md(res))
        print(adapter_check_md(res))
        return 0
    if a.cmd == "cost":
        plan = json.loads(a.plan.read_text()) if a.plan and a.plan.is_file() else None
        res = cost_report(a.fetch, plan)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "accounting"}, indent=1))
        return 0
    if a.cmd == "cost-fit":
        res = fit_cost(a.fetch, json.loads(a.plan.read_text()))
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
        return 0
    if a.cmd == "project":
        res = project(load_cost(a.cost_model), gpu_jobs=a.gpu_jobs, queue_wait_s=a.queue_wait_s, upload_gb=a.upload_gb, upload_mb_s=a.upload_mb_s)
        print(json.dumps(res, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
