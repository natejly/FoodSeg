"""Driver logic of the one-command real session (scripts/real_session/run_session.sh; track MAIN/realready).  New file: nothing sealed is edited.

The shell script does the transport (ssh, rsync, sbatch, waiting); everything that decides or computes is here, so that it can be unit-tested:

    gates   --prereg P --coordination C --validated V [--parts parts.csv] [--rehearsal]    the two pre-conditions of a pipeline run (below); exit 0 / 5 (marker rule) / 6 (A3 not registered)
    plan    --validated V --scans-root D --out DIR --id ID --remote-session R [--gpu-shards N]    which valid scans to run, GPU shards, shard lists, Slurm limits  ->  DIR/plan.json, plan.env, lists/
    disk    --out DIR --scans-bytes N [--remote-free-kb K] ...                              free-disk checks (local output disk, scan disk, cluster scratch); exit 3 when one fails
    score   --session DIR --fetch DIR --out DIR ...                                         both orders: realsession_bands tables with the corrected adapter, per-scan log, failed list, summary
    reproduce --fetch DIR --out DIR                                                         the rehearsal check: the four item measurements against results/frozen/real and results/famm/real
    project --cost COST.json ...                                                            projected turnaround of a 56-scan session from measured per-frame costs

Gates (both are refusals, never silent):
  * amendment A2 (docs/REAL_SESSION_PREREG.md section 8, point 4): before ANY part-1 scan is run through the pipeline or scored, COORDINATION.md must hold a heading line
    containing `REALSESSION-PART2-DECISION: RUN` or `: NO`, and below it a heading containing `REALSESSION-PART1-SCORING-STARTS`.  `marker_gate` only READS the log (through
    realsession_bands.decision_state, the code that later labels the result) and says which heading is missing; it never writes one.
  * amendment A3 (which stage order is primary): the registered text, a `### A3` section of the pre-registration with a line `Primary order: automatic | masks-first`.

The adapter: `read_runner_results_real` replaces `realsession_score.read_runner_results` for the FROZEN-1 layout (runs/<arm>/<set>/<scan>.json) at run time (no sealed file is edited).  What it
changes against the sealed adapter, each point proved by a test on a file written by the real runner: (1) an ERROR ROW of the runner (`{"error": ...}`, no `status`: a crashed cell) is an error, not
an empty result, so a crashed empty-plate control is no longer counted as "0 false items"; (2) status `naming_failed` with no item on an EMPTY-PLATE CONTROL (the pipeline found no food: the
right answer) is zero items, not a runner error; on a food plate it stays an error; (3) a result file that cannot be parsed is an error row; the same scan under two sets is an error; (4) the
items of a scan are listed by decreasing volume, so that the sealed matcher (first item of the right name) takes the largest one when a fragment carries the same name.  For a normal result
the output is identical to the sealed adapter's (test).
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
from eval import realsession_score as RS
from eval import realsession_sheet as sheet

ARM = "FROZEN1"
ORDERS = (("automatic", "root"), ("masks-first", "root_m"))
REPO = Path(__file__).resolve().parents[2]
GPU_SHARD_MAX = 12                  # QOS part_gpu: MaxJobsPerUser 12 (sacctmgr show qos, 2026-12-04)
EXIT_DISK, EXIT_MARKER, EXIT_A3 = 3, 5, 6

# measured on the two real scans (292 and 207 frames) in the single GPU job 35658155 (H200): seconds per frame; replaced by results/realsession/cost_model.json when it exists
DEFAULT_COST = {"prep": 0.31, "dump_a": 0.45, "lift_a": 0.43, "bundle": 0.08, "dump_b": 0.09, "run": 0.77, "run_m": 0.77,
                "namer_per_scan_s": 5.0, "a5_per_scan_s": 20.0, "gpu_start_overhead_s": 300.0, "kfb_s": 600.0, "source": "default: frozen real run 35658155 (H200), docs/FROZEN_CONFIG.md 8.3"}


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
    """Is the stage-order amendment A3 registered?  A `### A3` section of the pre-registration with a line `Primary order: automatic` or `Primary order: masks-first`."""
    p = Path(prereg)
    out = {"file": str(p), "registered": False, "primary": None, "message": ""}
    if not p.is_file():
        out["message"] = f"{p} not found"
        return out
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    start = next((i for i, ln in enumerate(lines) if re.match(r"^###\s+A3\b", ln)), None)
    if start is None:
        out["message"] = "no `### A3` section in the pre-registration: the primary stage order is not registered (A1 point 6: no scan is taken, no verdict is defined, before it is)"
        return out
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{2,3}\s", lines[i])), len(lines))
    m = re.search(r"Primary order:?\*{0,2}\s*(automatic|masks-first)", "\n".join(lines[start:end]), re.I)
    if not m:
        out["message"] = "the `### A3` section has no line `Primary order: automatic` or `Primary order: masks-first`"
        return out
    out.update(registered=True, primary=m.group(1).lower(), message=f"A3 registered: primary order = {m.group(1).lower()}")
    return out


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
    """The FROZEN-1 layout `path/runs/<arm>/<set>/<scan>.json` -> {scan: {"items": [...], "error": str | None, ...}} for realsession_score (format of `RS.read_runner_results`)."""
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


def hms(seconds: float) -> str:
    s = int(math.ceil(seconds / 60.0)) * 60
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:00"


def plan_session(validated: dict, scans_root: Path, session_id: str, remote_session: str, gpu_shards: int | None = None, cost: dict | None = None,
                 target_gpu_s: float = 2700.0) -> dict:
    """The scans to run (valid ones with a folder under scans_root), their shards, the CPU array size and the Slurm limits (3 x the cost-model estimate, at least 45 min)."""
    cost = cost or DEFAULT_COST
    units, skipped = [], []
    for s in validated["scans"]:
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
    k = gpu_shards if gpu_shards else max(1, min(GPU_SHARD_MAX, math.ceil(total_frames * gpu_per_frame / target_gpu_s)))
    k = max(1, min(k, GPU_SHARD_MAX, max(1, len(units))))
    shards = balance(units, k)
    caps = [f"R{j:02d}" for j in range(k)]
    for cap, sh in zip(caps, shards):
        for u in sh:
            u["cap"] = cap
    nsh = max(1, min(len(units), 56))
    mx = max((sum(u["frames"] for u in sh) for sh in shards), default=0)
    mxn = max((len(sh) for sh in shards), default=0)
    est_a = cost["gpu_start_overhead_s"] + mxn * cost["namer_per_scan_s"] + mx * cost["dump_a"]
    est_b = cost["gpu_start_overhead_s"] + mxn * cost["a5_per_scan_s"] + mx * cost["dump_b"]
    big = max((u["frames"] for u in units), default=0)
    est_cpu = big * max(cost["prep"], cost["lift_a"] + cost["bundle"], cost["run"], cost["run_m"])
    lim = lambda est, lo=2700.0: hms(min(12 * 3600.0, max(lo, 3.0 * est)))      # noqa: E731
    plan = {"session_id": session_id, "remote_session": remote_session, "scans_root": str(scans_root), "n_scans": len(units), "total_frames": total_frames, "total_bytes": sum(u["bytes"] for u in units),
            "caps": caps, "nsh": nsh, "units": units, "skipped": skipped,
            "estimate_s": {"gpu_a_per_shard": est_a, "gpu_b_per_shard": est_b, "cpu_largest_scan_stage": est_cpu, "kfb": cost["kfb_s"]},
            "limits": {"GPUA_TIME": lim(est_a), "GPUB_TIME": lim(est_b), "KFB_TIME": lim(cost["kfb_s"] + 120.0 * len(units) / 10), "CPU_TIME": lim(est_cpu, 3600.0)},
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
    out.append({"name": "scan disk (information: part 2 and later sessions need 40-60 GB free, REAL_SESSION.md section 0)", "ok": True, "free_gb": round(f_sc, 1), "need_gb": None, "path": str(scans_root)})
    if remote_free_kb is not None:
        need = scans_bytes / gb * remote_factor + remote_extra_gb
        out.append({"name": "cluster scratch", "ok": remote_free_kb / (1024.0 ** 2) >= need, "free_gb": round(remote_free_kb / (1024.0 ** 2), 1), "need_gb": round(need, 1), "path": "$S"})
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Scoring, per-scan log, failed list, summary
# ----------------------------------------------------------------------------------------------------------------------------

def _run_files(fetch: Path, root_name: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted((fetch / root_name).glob(f"runs/{ARM}/*/*.json")):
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


def fail_reason(res: dict | None, st: dict | None, which: str) -> str | None:
    """Why a scan has no usable result in one order (None when it has one)."""
    if res is None:
        miss = (st or {}).get("first_missing")
        return "no result file" + (f"; first missing stage: {miss}" if miss else "") + (f"; {st.get('names8b_failed')}" if st and st.get("names8b_failed") else "")
    if "error" in res and not res.get("items"):
        return "pipeline error: " + str(res["error"])[:160]
    if not res.get("items"):
        why = "; ".join(map(str, res.get("warnings", [])))[:120]
        return f"status {res.get('status')}: no item" + (f" ({why})" if why else "") + (f"; first missing stage: {(st or {}).get('first_missing')}" if st and st.get("first_missing") else "")
    return None


def item_text(res: dict | None) -> str:
    if not res or not res.get("items"):
        return ""
    its = sorted(res["items"], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0))
    f = lambda x, d=1: "n/a" if x is None else f"{x:.{d}f}"          # noqa: E731
    return " | ".join(f"{i.get('name')}: {f(i.get('volume_pipeline_ml', i.get('volume_ml')))} mL, {f(i.get('mass_g'))} g, {f(i.get('kcal'))} kcal" for i in its)


def scan_log(validated: dict, scans_root: Path, fetch: Path, plan: dict | None) -> tuple[list[dict], list[dict], list[dict]]:
    """(per-scan rows, per-item rows of both orders, failed rows)."""
    status = json.loads((fetch / "stage_status.json").read_text()) if (fetch / "stage_status.json").is_file() else {}
    run = {name: _run_files(fetch, root) for name, root in ORDERS}
    skipped = {s["folder"]: s["reason"] for s in (plan or {}).get("skipped", [])}
    rows, items, failed = [], [], []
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
        names_by_order = {}
        for name, _ in ORDERS:
            res = run[name].get(folder)
            tag = "auto" if name == "automatic" else "m"
            info = refine_info(res) if res and "error" not in res else {"refine": None, "gain_all": None, "gain_obj": None, "estimator": None, "mask_note": None, "carve_why": None}
            row.update({f"status_{tag}": None if res is None else ("error" if "error" in res else res.get("status")), f"refine_{tag}": info["refine"],
                        f"refine_gain_{tag}": None if info["gain_all"] is None else round(info["gain_all"], 3), f"estimator_{tag}": info["estimator"],
                        f"n_items_{tag}": None if res is None else len(res.get("items") or []), f"items_{tag}": item_text(res), f"seconds_{tag}": None if res is None else res.get("seconds")})
            names_by_order[name] = sorted(str(i.get("name")) for i in (res or {}).get("items") or [])
            for rank, it in enumerate(sorted((res or {}).get("items") or [], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0)), 1):
                items.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "order": name, "rank_by_volume": rank, "item_id": it.get("id"), "name": it.get("name"),
                              "name_source": it.get("name_source"), "kind": it.get("kind"), "volume_ml": it.get("volume_pipeline_ml", it.get("volume_ml")), "mass_g": it.get("mass_g"), "kcal": it.get("kcal"),
                              "nutrition_kind": (it.get("nutrition_provenance") or {}).get("kind")})
            reason = None
            if folder in skipped:
                reason = skipped[folder]
            elif not sc["valid"]:
                reason = "not run: marked invalid"
            else:
                reason = fail_reason(res, status.get(folder), name)
            if reason:
                failed.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "order": name if folder not in skipped and sc["valid"] else "both", "reason": reason})
        # one "not run" row, not two
        seen, dedup = set(), []
        for f in failed:
            k = (f["scan_folder"], f["order"], f["reason"])
            if k not in seen:
                seen.add(k)
                dedup.append(f)
        failed[:] = dedup
        flags = []
        if names_by_order["automatic"] != names_by_order["masks-first"]:
            flags.append("names differ between the orders")
        if row["n_items_auto"] != row["n_items_m"]:
            flags.append("item count differs between the orders")
        row["flags"] = "; ".join(flags)
        rows.append(row)
    return rows, items, failed


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    fields = fields or (list(rows[0].keys()) if rows else [])
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def scan_log_md(rows: list[dict]) -> str:
    f1 = lambda x, d=0: "" if x is None else (f"{x:.{d}f}" if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x))   # noqa: E731
    L = ["| scan | plate | mode (sheet / meta) | stop | frames | covered % (end) | valid | refinement auto / M | estimator auto / M | status auto / M | items, automatic order | items, masks-first order | flags |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scan_folder']} | {r['plate_id']} | {r['mode_sheet']} / {r['guide_mode_meta'] or '-'} | {r['stop_reason'] or ''} | {f1(r['frames'])} | {f1(r['cov_completion_pct'], 0)} ({f1(r['cov_complete_at_end'])}) | "
                 f"{'yes' if r['scan_valid'] else 'no'} | {r['refine_auto'] or '-'} / {r['refine_m'] or '-'} | {r['estimator_auto'] or '-'} / {r['estimator_m'] or '-'} | "
                 f"{r['status_auto'] or '-'} / {r['status_m'] or '-'} | {r['items_auto']} | {r['items_m']} | {r['flags']} |")
    return "\n".join(L) + "\n"


def failed_md(failed: list[dict]) -> str:
    if not failed:
        return "No scan failed: every valid scan has a usable result in both orders.\n"
    L = ["| scan | plate | mode | order | reason |", "|---|---|---|---|---|"]
    for r in failed:
        L.append(f"| {r['scan_folder']} | {r['plate_id']} | {r['mode']} | {r['order']} | {r['reason']} |")
    return "\n".join(L) + "\n"


def run_scoring(session_dir: Path, out: Path, fetch: Path, scans_root: Path, coordination: Path, label: str, boot: int, seed: int, a3: dict, plan: dict | None,
                items_csv: Path, scans_csv: Path, plates_csv: Path | None, parts_csv: Path | None, rehearsal: bool = False) -> dict:
    """Both orders through realsession_bands (the registered scorer) with the corrected adapter, then the per-scan log, the failed list and SUMMARY.md."""
    out.mkdir(parents=True, exist_ok=True)
    validated = sheet.validate_session(items_csv, scans_csv, plates_csv, scans_root)
    if validated["errors"]:
        raise SystemExit(f"{len(validated['errors'])} sheet errors: fix them first")
    old = RS.read_session_results
    RS.read_session_results = read_session_results_real            # the corrected adapter, in place of the sealed one, for this process only
    tabs: dict[str, dict] = {}
    try:
        for name, root in ORDERS:
            argv = ["score", "--items", str(items_csv), "--scans", str(scans_csv), "--scans-root", str(scans_root), "--results", str(fetch / root), "--arm-guided", ARM, "--arm-free", ARM,
                    "--out", str(out / "tables" / name), "--label", f"{label}, {name} order", "--boot", str(boot), "--seed", str(seed)]
            if plates_csv:
                argv += ["--plates", str(plates_csv)]
            if parts_csv:
                argv += ["--parts", str(parts_csv), "--coordination", str(coordination)]
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = BANDS.main(argv)
            if rc != 0:
                raise SystemExit(f"realsession_bands failed for the {name} order (rc {rc})")
            tabs[name] = json.loads((out / "tables" / name / "tables.json").read_text())
    finally:
        RS.read_session_results = old
    rows, items, failed = scan_log(validated, scans_root, fetch, plan)
    write_csv(out / "per_scan_log.csv", rows)
    (out / "per_scan_log.md").write_text("# Per-scan log (both stage orders)\n\n" + scan_log_md(rows))
    write_csv(out / "per_item_both_orders.csv", items)
    write_csv(out / "failed_scans.csv", failed, ["scan_folder", "plate_id", "mode", "order", "reason"])
    (out / "failed_scans.md").write_text("# Scans that failed, and why\n\n" + failed_md(failed))
    summary = summary_md(tabs, a3, label, validated, rows, failed, rehearsal, coordination)
    (out / "SUMMARY.md").write_text(summary)
    return {"tables": tabs, "rows": rows, "failed": failed}


def summary_md(tabs: dict, a3: dict, label: str, validated: dict, rows: list[dict], failed: list[dict], rehearsal: bool, coordination: Path) -> str:
    s = validated["summary"]
    L = [f"# Real session: {label}", ""]
    if rehearsal:
        L += ["**REHEARSAL: not the registered session.** The sheets are the SAMPLE sheets (handbook-density volumes, not displacement; neither scan used the guide); the A2 / A3 gates were not applied; "
              "no verdict below is a result.", ""]
    L += [f"Sheets: {s['food_items']} food items on {len({i['plate_id'] for i in validated['items'] if i['kind'] == 'food'})} plates, {s['valid_volume_food_items']} valid for volume; "
          f"{s['scans']} scans ({s['valid_scans']} valid); sheet warnings {s['warnings']}, errors {s['errors']}.",
          f"Stage order of amendment A3: " + (f"**primary = {a3['primary']}**; the other order is the labelled secondary result." if a3.get("registered") else
                                             "**NOT REGISTERED**: neither order is labelled primary here; both are computed with the same code and shown side by side."), ""]
    L += ["## P1 by stage order (cluster-robust t decision interval, plates as clusters; amendment A1 bands)", "",
          "| order | role | items | plates | mean signed volume error, % [95 % CI] | PRIMARY (+-5 %) | SECONDARY (+-3 %) | procedure check |", "|---|---|---|---|---|---|---|---|"]
    for name, _ in ORDERS:
        p1 = tabs[name]["P1"]
        role = "PRIMARY order" if a3.get("primary") == name else ("secondary order" if a3.get("registered") else "-")
        L.append(f"| {name} | {role} | {p1['n_items']} | {p1['n_plates']} | {RS.fmt_ci(p1['ci'])} | {p1['bands'][0]['verdict']} | {p1['bands'][1]['verdict']} | {p1['procedure_gate']} |")
    L += ["", "Full tables (S0-S5, P2, controls, calibration): `tables/automatic/tables.md`, `tables/masks-first/tables.md` (and `tables_all.md` when `parts.csv` was given).", ""]
    L += ["## Per scan and item, both orders (volumes in mL, pipeline items as found)", "", "| scan | mode | items, automatic order | items, masks-first order |", "|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scan_folder']} | {r['mode_sheet']} | {r['items_auto']} | {r['items_m']} |")
    L += ["", f"## Failed scans: {len(failed)} row(s)", "", failed_md(failed), f"Decision log read: `{coordination}`.", "",
          "Per-scan log: `per_scan_log.md` / `.csv` (frames, coverage summary, guided or free, refinement accepted or refused, estimator, names, volume, mass, kcal in both orders); "
          "items of both orders: `per_item_both_orders.csv`.", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------------------------------------
# Rehearsal check against the existing real tables
# ----------------------------------------------------------------------------------------------------------------------------

def reproduce(fetch: Path, frozen_json: Path, famm_json: Path, tol_ml: float = 1e-6) -> dict:
    """The rehearsal's four item measurements (2 scans x 2 items) against results/frozen/real/real_table.json (automatic order, arm FROZEN1) and results/famm/real/famm_real.json (masks-first,
    arm FROZEN1): items are paired with the reference rows by volume rank within a scan (as those tables pair them), volume / mass / kcal compared."""
    ref_auto = [r for r in json.loads(frozen_json.read_text())["rows"] if r["arm"] == ARM and "vol" in r and r.get("true")]
    ref_m = [r for r in json.loads(famm_json.read_text())["rows"] if r["arm"] == ARM and r.get("true")]
    out: dict = {"orders": {}, "pass": True}
    for name, root, ref, vkey, mkey in (("automatic", "root", ref_auto, "vol", "mass"), ("masks-first", "root_m", ref_m, "vol_m", "mass_m")):
        got = _run_files(fetch, root)
        rows = []
        for scan in sorted({r["scan"] for r in ref}):
            res = got.get(scan) or {}
            its = sorted(res.get("items") or [], key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0))
            rr = sorted([r for r in ref if r["scan"] == scan], key=lambda r: -r[vkey])
            for i, r in enumerate(rr):
                it = its[i] if i < len(its) else None
                v = None if it is None else it.get("volume_pipeline_ml", it.get("volume_ml"))
                rows.append({"scan": scan, "true": r["true"], "ref_name": r.get("pred") or r.get("name_m" if name == "masks-first" else "name_auto"), "name": None if it is None else it.get("name"),
                             "ref_vol_ml": r[vkey], "vol_ml": v, "d_vol_ml": None if v is None else v - r[vkey], "ref_mass_g": r[mkey], "mass_g": None if it is None else it.get("mass_g"),
                             "d_mass_g": None if it is None or it.get("mass_g") is None else it["mass_g"] - r[mkey], "ref_kcal": r.get("kcal") if name == "automatic" else r.get("kcal_m"),
                             "kcal": None if it is None else it.get("kcal")})
        ok = bool(rows) and all(r["vol_ml"] is not None and abs(r["d_vol_ml"]) <= tol_ml * max(1.0, abs(r["ref_vol_ml"])) for r in rows)
        out["orders"][name] = {"rows": rows, "n": len(rows), "max_abs_dvol_ml": max((abs(r["d_vol_ml"]) for r in rows if r["d_vol_ml"] is not None), default=None), "pass": ok}
        out["pass"] = out["pass"] and ok
    return out


def reproduce_md(res: dict) -> str:
    f = lambda x, d=3: "n/a" if x is None else f"{x:.{d}f}"           # noqa: E731
    L = ["# Rehearsal against the existing real tables", ""]
    for name, o in res["orders"].items():
        L += [f"## {name} order: {'PASS' if o['pass'] else 'FAIL'} ({o['n']} item measurements, max |d volume| {f(o['max_abs_dvol_ml'], 6)} mL)", "",
              "| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |", "|---|---|---|---|---|---|---|---|---|"]
        for r in o["rows"]:
            L.append(f"| {r['scan']} | {r['true']} | {r['ref_name']} | {r['name']} | {f(r['ref_vol_ml'])} | {f(r['vol_ml'])} | {f(r['d_vol_ml'], 6)} | {f(r['ref_mass_g'], 2)} / {f(r['mass_g'], 2)} | {f(r['ref_kcal'], 2)} / {f(r['kcal'], 2)} |")
        L.append("")
    return "\n".join(L)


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
        by.setdefault(r["stage"], []).append((float(r["seconds"]), frames.get(r["scan"], 0)))
    stages = {}
    for st, v in by.items():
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


def project(cost: dict, n_guided: int = 41, n_free: int = 15, frames_guided: float = 1125.0, frames_free: float = 450.0, gpu_jobs: int = 12, cpu_tasks: int = 56,
            queue_wait_s: float = 0.0, upload_gb: float = 0.0, upload_mb_s: float = 50.0) -> dict:
    """Hours from 'the last scan is on this machine' to 'the tables exist' for a session, from per-frame costs (critical path through the chain's stages; concurrency = what the account allows:
    12 GPU jobs (QOS part_gpu MaxJobsPerUser) and a CPU array of up to 56 tasks, with the largest scan setting the CPU stage length)."""
    n = n_guided + n_free
    frames_total = n_guided * frames_guided + n_free * frames_free
    big = max(frames_guided, frames_free)
    shards = max(1, min(gpu_jobs, n))
    per_shard_frames = frames_total / shards
    per_shard_scans = n / shards
    cpu_waves = math.ceil(n / cpu_tasks)
    t = {"upload": upload_gb * 1024.0 / upload_mb_s,
         "prep": cpu_waves * big * cost["prep"],
         "gpu_a": cost["gpu_start_overhead_s"] + per_shard_scans * cost["namer_per_scan_s"] + per_shard_frames * cost["dump_a"],
         "mid": cpu_waves * big * (cost["lift_a"] + cost["bundle"]),
         "gpu_b": cost["gpu_start_overhead_s"] + per_shard_scans * cost["a5_per_scan_s"] + per_shard_frames * cost["dump_b"],
         "run": cpu_waves * big * cost["run"], "run_m": cpu_waves * big * cost["run_m"], "kfb": cost["kfb_s"], "collect_and_fetch": 120.0}
    total = sum(t.values()) + 6 * queue_wait_s
    return {"inputs": {"n_guided": n_guided, "n_free": n_free, "frames_guided": frames_guided, "frames_free": frames_free, "frames_total": frames_total, "gpu_jobs": shards, "cpu_tasks": cpu_tasks,
                       "queue_wait_s_per_stage": queue_wait_s, "queued_stages": 6},
            "seconds": {k: round(v, 0) for k, v in t.items()}, "total_hours": round(total / 3600.0, 2),
            "gpu_hours": round((shards * (2 * cost["gpu_start_overhead_s"]) + frames_total * (cost["dump_a"] + cost["dump_b"]) + n * (cost["namer_per_scan_s"] + cost["a5_per_scan_s"]) + cost["kfb_s"]) / 3600.0, 2)}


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
    r = sub.add_parser("reproduce")
    r.add_argument("--fetch", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--frozen", type=Path, default=REPO / "results" / "frozen" / "real" / "real_table.json")
    r.add_argument("--famm", type=Path, default=REPO / "results" / "famm" / "real" / "famm_real.json")
    c = sub.add_parser("cost")
    c.add_argument("--fetch", type=Path, required=True)
    c.add_argument("--plan", type=Path)
    c.add_argument("--out", type=Path, required=True)
    q = sub.add_parser("project")
    q.add_argument("--cost-model", type=Path)
    q.add_argument("--gpu-jobs", type=int, default=12)
    q.add_argument("--queue-wait-s", type=float, default=0.0)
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
        print(f"A3 stage order: {a3['message']}")
        if a.rehearsal:
            print("REHEARSAL: the gates are reported, not enforced")
            return 0
        if not mk["ok"]:
            return EXIT_MARKER
        if not a3["registered"]:
            return EXIT_A3
        return 0
    if a.cmd == "plan":
        v = json.loads(a.validated.read_text())
        plan = plan_session(v, a.scans_root, a.id, a.remote_session, a.gpu_shards, load_cost(a.cost_model))
        write_plan(plan, a.out)
        print(f"plan: {plan['n_scans']} scans to run ({plan['total_frames']} frames, {plan['total_bytes'] / 1024 ** 3:.2f} GB), {len(plan['caps'])} GPU shard(s), CPU arrays of {plan['nsh']}, "
              f"{len(plan['skipped'])} skipped, limits {plan['limits']}")
        return 0
    if a.cmd == "disk":
        res = disk_checks(a.out, a.scans_root, a.scans_bytes, a.remote_free_kb, a.min_out_gb)
        for r in res:
            print(f"{'ok  ' if r['ok'] else 'FAIL'} {r['name']}: {r['free_gb']} GB free" + ("" if r["need_gb"] is None else f", needs {r['need_gb']} GB"))
        return 0 if all(r["ok"] for r in res) else EXIT_DISK
    if a.cmd == "score":
        a3 = a3_gate(a.prereg)
        plan = json.loads(a.plan.read_text()) if a.plan and a.plan.is_file() else None
        run_scoring(Path("."), a.out, a.fetch, a.scans_root, a.coordination, a.label, a.boot, a.seed, a3, plan, a.items, a.scans, a.plates, a.parts, a.rehearsal)
        print(f"tables, per-scan log, failed list and SUMMARY.md written to {a.out}")
        return 0
    if a.cmd == "reproduce":
        res = reproduce(a.fetch, a.frozen, a.famm)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "reproduce.json").write_text(json.dumps(res, indent=1))
        (a.out / "reproduce.md").write_text(reproduce_md(res))
        print(reproduce_md(res))
        return 0 if res["pass"] else 1
    if a.cmd == "cost":
        plan = json.loads(a.plan.read_text()) if a.plan and a.plan.is_file() else None
        res = cost_report(a.fetch, plan)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "accounting"}, indent=1))
        return 0
    if a.cmd == "project":
        res = project(load_cost(a.cost_model), gpu_jobs=a.gpu_jobs, queue_wait_s=a.queue_wait_s, upload_gb=a.upload_gb, upload_mb_s=a.upload_mb_s)
        print(json.dumps(res, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
