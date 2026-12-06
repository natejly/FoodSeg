"""realsession_a11_projection: the costs MEASURED on rehearsal (ii) of A11 (the cluster chain, track MAIN/realsession A11) and a PROJECTION for the registered session from those numbers only.

    PYTHONPATH=pipeline:. python3 -m tools.realsession_a11_projection --run DIR [--out DIR]

DIR (results/realsession/a11_rehearsal/rehearsal_ii) holds the files the run sheet's fetch step and the stage-2 records wrote: sacct_cost.psv (every job and step of both attempts, TotalCPU, MaxRSS), CHAIN_JOBS_attempt1 and _attempt2,
plan/cells.json, scan_frames.csv, fetch_a11/ (cell.json, run_s*.json, sil/*.json, sam/*.json), sam_attempt1/*.json (the SAM-stage result files of the first, cold-cache attempt), gpu_summary.json, sam3d_run_log.jsonl,
mesh_sizes_cluster.txt, disk_cluster.txt, deploy_bytes*.txt, time_deploy*.txt, fetch_bytes.txt, sacct_submit.psv.  Writes costs.csv, projection_scenarios.csv, projection.json and projection.md under --out.

The projection is arithmetic on the measured numbers, nothing else: no scan of session length was run (the two development scans have 292 and 207 frames, the registered session's scans have up to 1125), so every frame-dependent figure is an
extrapolation beyond the measured range and is given under two models (proportional to the frames; linear through the two measured scans).  The session parameters are those of the planner's brief and the run sheet: 12 plates, 56 cells,
about 1344 views and meshes (12 views per scored item, so 2 items per cell), scans up to 1125 frames, the SAM 3D cap of 8 GPU-hours, `--cpu-mem 40G` as the default of rs_ss_submit.sh, 24.2 to 34.1 GiB per cell projected in
section 11 of docs/REAL_SESSION_RUN.md for the cells of the readout."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

SESSION = {"plates": 12, "cells": 56, "views": 1344, "views_per_item": 12, "max_frames": 1125, "gpu_cap_h": 8.0, "cpu_mem_default_gib": 40.0, "sheet_cell_peak_gib": [24.2, 34.1], "a3_run_s": [261, 313], "a3_run_gib": [4.6, 6.3]}
STAGES = {"rs_ss_cell": "cell", "rs_ss_sil": "sil", "rs_ss_gpu": "gpu", "rs_ss_sam": "sam", "rs_ss_collect": "collect"}
GIB = 1024.0 ** 2          # kB per GiB


def secs(s: str) -> float:
    """Slurm times: [D-][[HH:]MM:SS[.mmm]] (two fields = MM:SS)."""
    s = (s or "").strip()
    if not s:
        return 0.0
    d = 0.0
    if "-" in s:
        dd, s = s.split("-", 1)
        d = float(dd) * 86400
    f = [float(x) for x in s.split(":")]
    if len(f) == 2:
        f = [0.0] + f
    return d + f[0] * 3600 + f[1] * 60 + f[2]


def kb(s: str) -> float:
    m = re.fullmatch(r"\s*([\d.]+)\s*([KMG]?)\s*", s or "")
    if not m:
        return 0.0
    return float(m.group(1)) * {"": 1 / 1024, "K": 1.0, "M": 1024.0, "G": 1024.0 ** 2}[m.group(2)]


def _psv(p: Path, names=None) -> list[dict]:
    """A pipe-separated sacct table; `names` is the header to use when the file has none (sacct -n)."""
    with open(p, newline="") as f:
        rows = list(csv.reader(f, delimiter="|"))
    if names and rows and rows[0][0] != names[0]:
        rows.insert(0, list(names))
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def _json(p: Path):
    return json.loads(Path(p).read_text())


def _read_sizes(p: Path) -> list[int]:
    return [int(l.split()[0]) for l in Path(p).read_text().splitlines() if l.strip()]


def _du(p: Path) -> dict:
    out = {}
    for l in Path(p).read_text().splitlines():
        parts = l.split(None, 1)
        if len(parts) == 2:
            out[parts[1].strip().rsplit("/", 1)[-1]] = int(parts[0])
    return out


def _wall(p: Path) -> float:
    m = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): (\S+)", Path(p).read_text())
    return secs(m.group(1)) if m else 0.0


def cost_rows(run: Path) -> list[dict]:
    att = {}
    for i in (1, 2):
        for j in Path(run / f"CHAIN_JOBS_attempt{i}").read_text().strip().split(","):
            att[j.strip()] = i
    rows = _psv(run / "sacct_cost.psv")
    rss = {r["JobID"]: kb(r["MaxRSS"]) for r in rows if r["JobID"].endswith(".batch")}
    plan = _json(run / "plan" / "cells.json")["cells"]
    frames = {r["scan"]: int(r["frames_jsonl_lines"]) for r in csv.DictReader(open(run / "scan_frames.csv"))}
    out = []
    for r in rows:
        jid = r["JobID"]
        if "." in jid:
            continue
        base = jid.split("_")[0]
        stage = STAGES.get(r["JobName"], r["JobName"])
        k = int(jid.split("_")[1]) if "_" in jid else None                                  # array task k = cell k of the plan (one task per cell)
        scan = plan[k]["scan"] if (k is not None and stage in ("cell", "sil", "sam") and k < len(plan)) else ""
        out.append({"attempt": att.get(base, 0), "stage": stage, "job_id": jid, "scan": scan, "frames": frames.get(scan, "") if scan else "", "state": r["State"], "exit_code": r["ExitCode"], "partition": r["Partition"], "alloc_cpus": r["AllocCPUS"],
                    "req_mem": r["ReqMem"], "elapsed_s": secs(r["Elapsed"]), "total_cpu_s": round(secs(r["TotalCPU"]), 3), "user_cpu_s": round(secs(r["UserCPU"]), 3), "system_cpu_s": round(secs(r["SystemCPU"]), 3),
                    "max_rss_kb": rss.get(jid + ".batch", 0.0), "max_rss_gib": round(rss.get(jid + ".batch", 0.0) / GIB, 3), "start": r["Start"], "end": r["End"]})
    return sorted(out, key=lambda x: (x["attempt"], ["cell", "sil", "gpu", "sam", "collect"].index(x["stage"]) if x["stage"] in STAGES.values() else 9, x["job_id"]))


def compute(run: Path) -> dict:
    run = Path(run)
    plan = _json(run / "plan" / "cells.json")
    frames = {r["scan"]: int(r["frames_jsonl_lines"]) for r in csv.DictReader(open(run / "scan_frames.csv"))}
    costs = cost_rows(run)
    S = SESSION
    items_per_cell = S["views"] / S["views_per_item"] / S["cells"]
    m: dict = {"session": S, "items_per_cell": items_per_cell}
    # ---- the cell stage of the first attempt: task k = cell k of the plan (rs_ss_submit.sh: one array task per cell)
    ok1 = [c for c in costs if c["attempt"] == 1 and c["stage"] == "cell"]
    cells = []
    for k, c in enumerate(plan["cells"]):
        stem = f"{c['scan']}__{c['arm']}"
        runs = {p.stem[5:]: _json(p) for p in sorted((run / "fetch_a11" / "cells" / stem).glob("run_s*.json"))}
        t = next(x for x in ok1 if x["job_id"].endswith(f"_{k}"))
        cells.append({"scan": c["scan"], "frames": frames[c["scan"]], "runs": len(runs), "run_seconds": {k2: v["seconds"] for k2, v in runs.items()}, "elapsed_s": t["elapsed_s"], "total_cpu_s": t["total_cpu_s"],
                      "max_rss_kb": t["max_rss_kb"], "other_s": round(t["elapsed_s"] - sum(v["seconds"] for v in runs.values()), 1)})
    m["cells"] = cells
    sum_run, sum_fr = sum(sum(c["run_seconds"].values()) for c in cells), sum(c["frames"] * c["runs"] for c in cells)
    m["run_rate_s_per_frame"] = sum_run / sum_fr
    zero = [(c["frames"], c["run_seconds"]["+0.000"]) for c in cells if "+0.000" in c["run_seconds"]]
    (f1, t1), (f2, t2) = zero[0], zero[1]
    b = (t1 - t2) / (f1 - f2) if f1 != f2 else 0.0
    m["run_linear"] = {"slope_s_per_frame": b, "intercept_s": t1 - b * f1, "points": [[f1, t1], [f2, t2]]}
    m["other_rate_s_per_frame"] = sum(c["other_s"] for c in cells) / sum(c["frames"] for c in cells)
    m["cpu_over_elapsed"] = sum(c["total_cpu_s"] for c in cells) / sum(c["elapsed_s"] for c in cells)
    (g1, r1), (g2, r2) = [(c["frames"], c["max_rss_kb"]) for c in cells[:2]]
    sl = (r1 - r2) / (g1 - g2) if g1 != g2 else 0.0
    m["rss_linear"] = {"slope_kb_per_frame": sl, "intercept_kb": r1 - sl * g1}
    m["rss_prop_kb_per_frame"] = sum(c["max_rss_kb"] for c in cells) / sum(c["frames"] for c in cells)
    # ---- sil (the repaired attempt: the first attempt failed after 4 s): seconds per fit and frame
    fits, vws = [], []
    for c in plan["cells"]:
        r = _json(run / "fetch_a11" / "sil" / f"{c['scan']}__{c['arm']}.json")
        for e in r["items"].values():
            for v in e.values():
                if isinstance(v, dict) and "seconds" in v:
                    fits.append(v["seconds"])
                    vws.append(v["n_views"])
    m["sil"] = {"fits": len(fits), "fit_seconds": sum(fits), "frames_sum": sum(vws), "rate_s_per_fit_frame": sum(fits) / sum(vws),
                "max_rss_kb": max(c["max_rss_kb"] for c in costs if c["attempt"] == 2 and c["stage"] == "sil")}
    # ---- sam, first (cold) attempt: the first fit of an item pays the meshes' loading and voxelising, a later shift only the fit
    first, later, task_s = [], [], []
    for c in plan["cells"]:
        r = _json(run / "sam_attempt1" / f"{c['scan']}__{c['arm']}.json")
        task_s.append(r["seconds"])
        for e in r["items"].values():
            ent = [v["seconds"] for k, v in sorted(e.items(), key=lambda kv: (kv[0] != "s+0.000", kv[0])) if isinstance(v, dict) and "seconds" in v]
            first.append(ent[0])
            later += ent[1:]
    m["sam"] = {"first_fit_mean_s": sum(first) / len(first), "n_first": len(first), "later_fit_mean_s": (sum(later) / len(later)) if later else None, "n_later": len(later), "task_seconds": task_s,
                "max_rss_kb": max(c["max_rss_kb"] for c in costs if c["attempt"] == 1 and c["stage"] == "sam")}
    # ---- the GPU job
    gs = _json(run / "gpu_summary.json")
    log = [json.loads(l) for l in (run / "sam3d_run_log.jsonl").read_text().splitlines() if l.strip()]
    gpu = next(c for c in costs if c["stage"] == "gpu")
    per = [x["sec"] for x in log]
    m["gpu"] = {"views": gs["views"], "wall_s": gs["wall_s"], "elapsed_s": gpu["elapsed_s"], "view_seconds_sum": sum(per), "first_view_s": per[0], "other_view_mean_s": sum(per[1:]) / (len(per) - 1),
                "gpu_hours": gs["wall_s"] / 3600.0, "overhead_s": gs["wall_s"] - sum(per), "peak_alloc_gb": max(x["peak_alloc_gb"] for x in log), "peak_reserved_gb": max(x["peak_reserved_gb"] for x in log), "max_rss_kb": gpu["max_rss_kb"], "gpu": gs["gpu"]}
    # ---- sizes and transfers
    mesh = _read_sizes(run / "mesh_sizes_cluster.txt")
    du = _du(run / "disk_cluster.txt")
    m["sizes"] = {"meshes": len(mesh), "mesh_total_b": sum(mesh), "mesh_total_mb": sum(mesh) / 1e6, "mesh_mean_b": sum(mesh) / len(mesh), "mesh_mean_mb": sum(mesh) / len(mesh) / 1e6, "mesh_min_b": min(mesh), "mesh_max_b": max(mesh), "views_b": du["views"], "views_per_view_b": du["views"] / gs["views"],
                  "cells_b": du["cells"], "sil_b": du["sil"], "sam_b": du["sam"], "fetch_a11_b": du["fetch_a11"], "sam3d_out_b": du["sam3d_out"], "work_b": du.get("a11_rehearsal", 0)}
    m["transfers"] = {"deploy1_bytes": int((run / "deploy_bytes.txt").read_text().split()[0]), "deploy1_s": _wall(run / "time_deploy.txt"), "deploy2_bytes": int((run / "deploy_bytes_attempt2.txt").read_text().split()[0]),
                      "deploy2_s": _wall(run / "time_deploy_attempt2.txt"), "submit1_s": _wall(run / "time_submit.txt"), "fetch_bytes": int(Path(run / "fetch_bytes.txt").read_text().split()[0])}
    m["queue"] = [{"job": r["JobID"], "name": r["JobName"], "submit": r["Submit"], "start": r["Start"]} for r in _psv(run / "sacct_submit.psv", ("JobID", "JobName", "Submit", "Eligible", "Start", "End"))] if (run / "sacct_submit.psv").is_file() else []
    # ---- the projection
    P: dict = {}
    fr = S["max_frames"]
    lin = m["run_linear"]
    P["run_s_prop"] = m["run_rate_s_per_frame"] * fr
    P["run_s_lin"] = lin["intercept_s"] + lin["slope_s_per_frame"] * fr
    P["other_s"] = m["other_rate_s_per_frame"] * fr
    P["scen"] = {}
    for name, runs_n, fits_n in (("A no plate floor file", 1, items_per_cell), ("B plate floor file, one measured shift per cell (as the rehearsal)", 2, 2 * items_per_cell), ("C plate floor file, a measured shift per item", 1 + items_per_cell, 2 * items_per_cell)):
        d = {"runs": runs_n, "fits": fits_n}
        for model in ("prop", "lin"):
            d[f"cell_task_s_{model}"] = runs_n * P[f"run_s_{model}"] + P["other_s"]
        d["sil_task_s"] = fits_n * m["sil"]["rate_s_per_fit_frame"] * fr
        d["sam_task_s"] = items_per_cell * m["sam"]["first_fit_mean_s"] + (fits_n - items_per_cell) * (m["sam"]["later_fit_mean_s"] or 0.0)
        for model in ("prop", "lin"):
            d[f"cpu_h_{model}"] = S["cells"] * (d[f"cell_task_s_{model}"] * m["cpu_over_elapsed"] + d["sil_task_s"] + d["sam_task_s"]) / 3600.0
        P["scen"][name] = d
    P["gpu_job_s"] = m["gpu"]["overhead_s"] + (m["gpu"]["first_view_s"] - m["gpu"]["other_view_mean_s"]) + S["views"] * m["gpu"]["other_view_mean_s"]
    P["gpu_h"] = P["gpu_job_s"] / 3600.0
    P["gpu_cap_fraction"] = P["gpu_h"] / S["gpu_cap_h"]
    P["cell_rss_gib_prop"] = m["rss_prop_kb_per_frame"] * fr / GIB
    P["cell_rss_gib_lin"] = (m["rss_linear"]["intercept_kb"] + m["rss_linear"]["slope_kb_per_frame"] * fr) / GIB
    P["sil_rss_gib"] = m["sil"]["max_rss_kb"] * (fr / max(c["frames"] for c in cells)) / GIB
    P["sam_rss_gib"] = m["sam"]["max_rss_kb"] / GIB
    P["bytes"] = {"views": S["views"] * m["sizes"]["views_per_view_b"], "meshes": S["views"] * m["sizes"]["mesh_mean_b"],
                  "cells_upper": S["cells"] * fr * m["sizes"]["cells_b"] / sum(c["frames"] for c in cells), "sil_sam_fetch": S["cells"] / len(plan["cells"]) * (m["sizes"]["sil_b"] + m["sizes"]["sam_b"] + m["sizes"]["fetch_a11_b"]),
                  "fetch": S["cells"] / len(plan["cells"]) * m["transfers"]["fetch_bytes"], "deploy": m["transfers"]["deploy2_bytes"]}
    P["units"] = {"views_gb": P["bytes"]["views"] / 1e9, "meshes_gb": P["bytes"]["meshes"] / 1e9, "cells_upper_mb": P["bytes"]["cells_upper"] / 1e6, "fetch_mb": P["bytes"]["fetch"] / 1e6, "deploy_mb": P["bytes"]["deploy"] / 1e6}
    P["upload_rate_mb_s_lower"] = m["transfers"]["deploy2_bytes"] / 1e6 / m["transfers"]["deploy2_s"]
    m["projection"] = P
    return m


def render(m: dict, costs: list[dict]) -> str:
    S, P, g, sz, tr = m["session"], m["projection"], m["gpu"], m["sizes"], m["transfers"]
    L = ["# Costs of rehearsal (ii) of A11 (measured, cluster chain) and a projection for the registered session", "",
         "Measured numbers are read from `costs.csv`, `projection.json` and the files named in `tools.realsession_a11_projection`.  Everything under 'Projection' is arithmetic on those numbers and nothing else; no scan of session length was run "
         "(the two development scans have 292 and 207 frames, the session's up to 1125), so the frame-dependent figures extrapolate beyond the measured range and are given under two models.", "",
         "## Measured: the stages of the chain (Slurm accounting: Elapsed, TotalCPU, MaxRSS of the batch step; MaxRSS is sampled by Slurm and can miss a short peak)", "",
         "| attempt | stage | job id | scan | frames | state | elapsed s | CPU s | peak RSS GiB |", "|---|---|---|---|---|---|---|---|---|"]
    for c in costs:
        L.append(f"| {c['attempt']} | {c['stage']} | {c['job_id']} | {c['scan'][9:15]} | {c['frames']} | {c['state']} | {c['elapsed_s']:.0f} | {c['total_cpu_s']:.1f} | {c['max_rss_gib']:.2f} |")
    L += ["", "## Measured: the cell stage (first attempt; one array task per cell) and the runs", "", "| scan | frames | runs | seconds per run | elapsed s | CPU s | peak RSS kB | seconds outside the runs |", "|---|---|---|---|---|---|---|---|"]
    for c in m["cells"]:
        L.append(f"| {c['scan']} | {c['frames']} | {c['runs']} | {', '.join(f'{v:.1f}' for v in c['run_seconds'].values())} | {c['elapsed_s']:.0f} | {c['total_cpu_s']:.1f} | {c['max_rss_kb']:.0f} | {c['other_s']:.1f} |")
    L += ["", f"Seconds per frame of a run: {sum(sum(c['run_seconds'].values()) for c in m['cells']):.1f} s over {sum(c['frames'] * c['runs'] for c in m['cells'])} frame-runs = {m['run_rate_s_per_frame']:.4f} s per frame (proportional model); "
          f"through the two shift-0 runs {m['run_linear']['points'][0]} and {m['run_linear']['points'][1]} (frames, seconds): slope {m['run_linear']['slope_s_per_frame']:.4f} s per frame, intercept {m['run_linear']['intercept_s']:.1f} s (linear model).  "
          f"Seconds outside the runs per frame: {m['other_rate_s_per_frame']:.4f}.  CPU seconds over elapsed seconds of the cell tasks: {m['cpu_over_elapsed']:.3f}.", "",
          f"Peak RSS of the cell task: {m['rss_prop_kb_per_frame']:.1f} kB per frame (proportional); linear through the two scans: slope {m['rss_linear']['slope_kb_per_frame']:.1f} kB per frame, intercept {m['rss_linear']['intercept_kb']:.0f} kB.", "",
          "## Measured: sil, sam, the GPU job", "",
          f"* sil (repaired attempt): {m['sil']['fits']} fits, {m['sil']['fit_seconds']:.1f} s in all over {m['sil']['frames_sum']} hull frames = {m['sil']['rate_s_per_fit_frame']:.4f} s per fit and frame; peak RSS {m['sil']['max_rss_kb']:.0f} kB.",
          f"* sam (first, cold attempt; the meshes are loaded and voxelised by the first fit of an item): first fit of an item {m['sam']['first_fit_mean_s']:.1f} s on average over {m['sam']['n_first']} items; a later shift of the same item "
          f"{m['sam']['later_fit_mean_s']:.1f} s on average over {m['sam']['n_later']} fits; task seconds {', '.join(f'{x:.1f}' for x in m['sam']['task_seconds'])}; peak RSS {m['sam']['max_rss_kb']:.0f} kB.",
          f"* GPU job on {g['gpu']}: {g['views']} views in {g['wall_s']} s of job wall time = {g['wall_s'] / 3600:.4f} GPU-hours (cap of the rehearsal 0.5); per-view seconds summed {g['view_seconds_sum']:.1f} s; first view {g['first_view_s']:.2f} s, the other views "
          f"{g['other_view_mean_s']:.2f} s on average; start-up and model load = {g['wall_s']} - {g['view_seconds_sum']:.1f} = {g['overhead_s']:.1f} s; peak GPU memory allocated {g['peak_alloc_gb']:.1f} GB, reserved {g['peak_reserved_gb']:.1f} GB; host peak RSS {g['max_rss_kb']:.0f} kB.", "",
          "## Measured: sizes and transfers", "",
          f"* meshes: {sz['meshes']} files, {sz['mesh_total_b']} bytes in all, mean {sz['mesh_mean_b']:.0f} bytes, smallest {sz['mesh_min_b']}, largest {sz['mesh_max_b']} (from `ls -l` on the cluster; they stay on scratch).",
          f"* views: {sz['views_b']} bytes for {g['views']} = {sz['views_per_view_b']:.0f} bytes per view; cells (lift and poses) {sz['cells_b']} bytes; sil {sz['sil_b']}; sam {sz['sam_b']}; fetch_a11 {sz['fetch_a11_b']}; sam3d_out folder {sz['sam3d_out_b']} (du -sb).",
          f"* deploy: {tr['deploy1_bytes']} bytes in {tr['deploy1_s']:.2f} s (first, includes the cluster-side copy of the data folder) and {tr['deploy2_bytes']} bytes in {tr['deploy2_s']:.2f} s (second); submit {tr['submit1_s']:.2f} s; fetch: {tr['fetch_bytes']} bytes (du -sb of the fetched folder).", ""]
    L += ["## Projection for the registered session (arithmetic on the numbers above; a PROJECTION, not a measurement)", "",
          f"Parameters (planner's brief, run sheet): {S['plates']} plates, {S['cells']} cells, {S['views']} views = {S['views']} / {S['views_per_item']} views per item = {S['views'] // S['views_per_item']} items = {m['items_per_cell']:.0f} items per cell, scans up to {S['max_frames']} frames, "
          f"GPU cap {S['gpu_cap_h']:.0f} GPU-hours, `--cpu-mem` default {S['cpu_mem_default_gib']:.0f}G, run sheet section 11: {S['sheet_cell_peak_gib'][0]} to {S['sheet_cell_peak_gib'][1]} GiB per cell.", "",
          f"* Seconds per run at {S['max_frames']} frames: proportional {m['run_rate_s_per_frame']:.4f} x {S['max_frames']} = {P['run_s_prop']:.0f} s; linear {m['run_linear']['intercept_s']:.1f} + {m['run_linear']['slope_s_per_frame']:.4f} x {S['max_frames']} = {P['run_s_lin']:.0f} s.  "
          f"Outside the runs: {m['other_rate_s_per_frame']:.4f} x {S['max_frames']} = {P['other_s']:.0f} s per cell.",
          "* Runs per cell: shift 0, plus one per distinct measured shift (the hull run is inside the run's time).  Fits per cell: one per item and run of the item (an item has its own shift at most).", "",
          "| scenario | runs per cell | fits per cell | cell task s (proportional) | cell task s (linear) | sil task s | sam task s | CPU hours, 56 cells (proportional) | CPU hours, 56 cells (linear) |", "|---|---|---|---|---|---|---|---|---|"]
    for name, d in P["scen"].items():
        L.append(f"| {name} | {d['runs']:.0f} | {d['fits']:.0f} | {d['cell_task_s_prop']:.0f} | {d['cell_task_s_lin']:.0f} | {d['sil_task_s']:.0f} | {d['sam_task_s']:.0f} | {d['cpu_h_prop']:.1f} | {d['cpu_h_lin']:.1f} |")
    L += ["", f"CPU hours = 56 x (cell task s x {m['cpu_over_elapsed']:.3f} + sil task s + sam task s) / 3600.  Wall time with all 56 tasks of a stage running at once = the longest task of the stage; queue time is not in these numbers "
          "(measured here: the cell and sil tasks started within 4 s of being eligible, the GPU job within 1 s of the last cell; the queue was light).", "",
          f"* GPU: {g['overhead_s']:.1f} s start-up + ({g['first_view_s']:.2f} - {g['other_view_mean_s']:.2f}) s for the first view + {S['views']} x {g['other_view_mean_s']:.2f} s = {P['gpu_job_s']:.0f} s = {P['gpu_h']:.2f} GPU-hours = {100 * P['gpu_cap_fraction']:.0f} % of the cap of {S['gpu_cap_h']:.0f}.",
          f"* Peak memory of a cell task at {S['max_frames']} frames: proportional {m['rss_prop_kb_per_frame']:.1f} x {S['max_frames']} / {GIB:.0f} = {P['cell_rss_gib_prop']:.2f} GiB; linear {P['cell_rss_gib_lin']:.2f} GiB; against `--cpu-mem` {S['cpu_mem_default_gib']:.0f}G and "
          f"the {S['sheet_cell_peak_gib'][0]} to {S['sheet_cell_peak_gib'][1]} GiB of section 11 (a larger figure: keep it as the safe value for the request).  For comparison, quoted from docs/REAL_SESSION_RUN.md and not measured here: a run of "
          f"the same two scans in the A3 rehearsal took {S['a3_run_s'][0]} to {S['a3_run_s'][1]} s and {S['a3_run_gib'][0]} to {S['a3_run_gib'][1]} GiB, so the sampled peaks above ({m['cells'][0]['max_rss_kb'] / GIB:.2f} and {m['cells'][1]['max_rss_kb'] / GIB:.2f} GiB for the cell tasks) are lower than that measurement by a factor of {S['a3_run_gib'][0] / (max(c['max_rss_kb'] for c in m['cells']) / GIB):.1f} to {S['a3_run_gib'][1] / (min(c['max_rss_kb'] for c in m['cells']) / GIB):.1f} and the request must follow the larger figure.  sil task {P['sil_rss_gib']:.2f} GiB (proportional to frames), sam task {P['sam_rss_gib']:.2f} GiB (independent of frames).",
          f"* Scratch bytes: views {S['views']} x {sz['views_per_view_b']:.0f} = {P['bytes']['views']:.0f}; meshes {S['views']} x {sz['mesh_mean_b']:.0f} = {P['bytes']['meshes']:.0f}; cells (lift, poses; proportional to frames, every scan at {S['max_frames']} frames) {P['bytes']['cells_upper']:.0f}; sil + sam + fetch folder {P['bytes']['sil_sam_fetch']:.0f}.",
          f"* Bytes fetched: {tr['fetch_bytes']} x {S['cells'] // len(m['cells'])} = {P['bytes']['fetch']:.0f}; bytes uploaded per deploy: {P['bytes']['deploy']} at {P['upload_rate_mb_s_lower']:.2f} MB/s or better ({tr['deploy2_bytes']} / {tr['deploy2_s']:.2f} s, includes the cluster-side copy).", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    out = a.out or a.run
    out.mkdir(parents=True, exist_ok=True)
    m = compute(a.run)
    costs = cost_rows(a.run)
    with open(out / "costs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(costs[0].keys()))
        w.writeheader()
        w.writerows(costs)
    with open(out / "projection_scenarios.csv", "w", newline="") as f:
        cols = ["scenario", "runs", "fits", "cell_task_s_prop", "cell_task_s_lin", "sil_task_s", "sam_task_s", "cpu_h_prop", "cpu_h_lin"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for name, d in m["projection"]["scen"].items():
            w.writerow({"scenario": name, **{k: d[k] for k in cols[1:]}})
    (out / "projection.json").write_text(json.dumps(m, indent=1, default=float))
    (out / "projection.md").write_text(render(m, costs))
    print(f"wrote costs.csv, projection.json, projection.md under {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
