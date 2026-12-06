"""tools.realsession_a11_projection: the costs and the projection of rehearsal (ii) on a SYNTHETIC folder whose numbers make every figure computable by hand (two cells of 100 and 50 frames, a run rate of 1 s per frame)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_projection as PJ  # noqa: E402

HEAD = "JobID|JobName|Partition|AllocCPUS|ReqMem|Elapsed|TotalCPU|UserCPU|SystemCPU|MaxRSS|MaxVMSize|State|ExitCode|Start|End"


def _job(jid, name, elapsed, cpu, rss, state="COMPLETED", part="day"):
    t = f"{jid}|{name}|{part}|2|40G|{elapsed}|{cpu}|{cpu}|00:00.000|||{state}|0:0|2026-12-06T10:00:00|2026-12-06T10:10:00"
    b = f"{jid}.batch|batch||2||{elapsed}|{cpu}|{cpu}|00:00.000|{rss}K|0|{state}|0:0|2026-12-06T10:00:00|2026-12-06T10:10:00"
    return [t, b]


def _make(tmp: Path) -> Path:
    r = tmp / "r"
    for d in ("plan", "fetch_a11/sil", "fetch_a11/sam", "sam_attempt1", "fetch_a11/cells/s1__ARM", "fetch_a11/cells/s2__ARM"):
        (r / d).mkdir(parents=True)
    plan = {"k_views": 12, "cells": [{"scan": "s1", "arm": "ARM", "plate_id": "P1", "mode": "g", "measured_mm": None, "items": [{"pred_item_id": 1}, {"pred_item_id": 2}]},
                                    {"scan": "s2", "arm": "ARM", "plate_id": "P2", "mode": "f", "measured_mm": 0.0, "items": [{"pred_item_id": 1}, {"pred_item_id": 2}]}]}
    (r / "plan" / "cells.json").write_text(json.dumps(plan))
    (r / "CHAIN_JOBS_attempt1").write_text("11,12,13,14,15\n")
    (r / "CHAIN_JOBS_attempt2").write_text("21,22,23,24\n")
    (r / "scan_frames.csv").write_text("scan,frames_jsonl_lines,depth_files,rgb_files\ns1,100,100,100\ns2,50,50,50\n")
    rows = [HEAD]
    rows += _job("11_0", "rs_ss_cell", "00:01:50", "02:01.000", 1000000) + _job("11_1", "rs_ss_cell", "00:02:00", "02:12.000", 600000)
    rows += _job("12_0", "rs_ss_sil", "00:00:04", "00:02.000", 80000, "FAILED") + _job("12_1", "rs_ss_sil", "00:00:04", "00:02.000", 80000, "FAILED")
    rows += _job("13", "rs_ss_gpu", "00:00:30", "00:25.000", 5000000, part="gpu_h100") + _job("14_0", "rs_ss_sam", "00:02:00", "02:00.000", 2000000) + _job("14_1", "rs_ss_sam", "00:02:00", "02:00.000", 2100000)
    rows += _job("15", "rs_ss_collect", "00:00:02", "00:01.000", 40000)
    rows += _job("21_0", "rs_ss_cell", "00:00:01", "00:00.800", 37000) + _job("21_1", "rs_ss_cell", "00:00:01", "00:00.800", 37000)
    rows += _job("22_0", "rs_ss_sil", "00:01:00", "01:00.000", 250000) + _job("22_1", "rs_ss_sil", "00:01:00", "01:00.000", 240000)
    rows += _job("23_0", "rs_ss_sam", "00:00:40", "00:40.000", 1800000) + _job("23_1", "rs_ss_sam", "00:00:40", "00:40.000", 1800000) + _job("24", "rs_ss_collect", "00:00:02", "00:01.000", 40000)
    (r / "sacct_cost.psv").write_text("\n".join(rows) + "\n")
    for stem, runs in (("s1__ARM", {"+0.000": 100.0}), ("s2__ARM", {"+0.000": 50.0, "-5.000": 50.0})):
        for tag, sec in runs.items():
            (r / "fetch_a11/cells" / stem / f"run_s{tag}.json").write_text(json.dumps({"seconds": sec, "hull_seconds": 5.0, "items": []}))
    sil = {"s1__ARM": {"1": {"s+0.000": 10, "n": 100}, "2": {"s+0.000": 20, "n": 100}}, "s2__ARM": {"1": {"s+0.000": 5, "s-5.000": 5, "n": 50}, "2": {"s+0.000": 5, "s-5.000": 5, "n": 50}}}
    for stem, items in sil.items():
        (r / "fetch_a11/sil" / f"{stem}.json").write_text(json.dumps({"items": {pid: {k: {"seconds": v, "n_views": e["n"]} for k, v in e.items() if k != "n"} for pid, e in items.items()}, "seconds": 1.0}))
    sam = {"s1__ARM": {"1": {"s+0.000": 60}, "2": {"s+0.000": 80}}, "s2__ARM": {"1": {"s+0.000": 40, "s-5.000": 10}, "2": {"s+0.000": 100, "s-5.000": 20}}}
    for stem, items in sam.items():
        (r / "sam_attempt1" / f"{stem}.json").write_text(json.dumps({"items": {pid: {k: {"seconds": v, "n_meshes": 12} for k, v in e.items()} for pid, e in items.items()}, "seconds": 100.0}))
    (r / "gpu_summary.json").write_text(json.dumps({"job": "13", "views": 3, "meshes": 3, "rc": 0, "wall_s": 30, "gpu": "H100"}))
    (r / "sam3d_run_log.jsonl").write_text("\n".join(json.dumps({"name": f"v{i}", "sec": s, "peak_alloc_gb": 17.0 + i, "peak_reserved_gb": 20.0}) for i, s in enumerate((10.0, 4.0, 4.0))) + "\n")
    (r / "mesh_sizes_cluster.txt").write_text("100 a.npz\n200 b.npz\n300 c.npz\n")
    (r / "disk_cluster.txt").write_text("3000\tviews\n700\tsam3d_out\n1500\tcells\n100\tsil\n100\tsam\n500\tfetch_a11\n9\t/nfs/x/work/a11_rehearsal\n")
    (r / "deploy_bytes.txt").write_text("1000\n")
    (r / "deploy_bytes_attempt2.txt").write_text("2000000\n")
    (r / "time_deploy.txt").write_text("\tElapsed (wall clock) time (h:mm:ss or m:ss): 2:00.00\n")
    (r / "time_deploy_attempt2.txt").write_text("\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:40.00\n")
    (r / "time_submit.txt").write_text("\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:20.00\n")
    (r / "fetch_bytes.txt").write_text("500\t/x/fetch_a11\n")
    return r


def test_slurm_times_and_sizes_parse():
    assert PJ.secs("00:04:37") == 277 and PJ.secs("05:31.263") == pytest.approx(331.263) and PJ.secs("1-00:00:01") == 86401 and PJ.secs("") == 0.0
    assert PJ.kb("2237284K") == 2237284 and PJ.kb("2G") == 2 * 1024 ** 2 and PJ.kb("") == 0.0


def test_costs_are_split_by_attempt_and_stage_and_the_batch_step_gives_the_peak(tmp_path):
    r = _make(tmp_path)
    c = PJ.cost_rows(r)
    assert [(x["attempt"], x["stage"]) for x in c][:4] == [(1, "cell"), (1, "cell"), (1, "sil"), (1, "sil")]
    cell0 = next(x for x in c if x["job_id"] == "11_0")
    assert cell0["elapsed_s"] == 110 and cell0["total_cpu_s"] == 121.0 and cell0["max_rss_kb"] == 1000000
    assert {x["state"] for x in c if x["attempt"] == 1 and x["stage"] == "sil"} == {"FAILED"} and len(c) == 15
    assert (cell0["scan"], cell0["frames"]) == ("s1", 100)                                                         # array task 0 is the first cell of the plan
    assert next(x for x in c if x["job_id"] == "13")["frames"] == "" and next(x for x in c if x["job_id"] == "14_1")["frames"] == 50


def test_the_projection_equals_the_arithmetic_done_by_hand(tmp_path):
    r = _make(tmp_path)
    m = PJ.compute(r)
    assert m["run_rate_s_per_frame"] == pytest.approx(1.0) and m["run_linear"]["slope_s_per_frame"] == pytest.approx(1.0) and m["run_linear"]["intercept_s"] == pytest.approx(0.0)
    assert m["other_rate_s_per_frame"] == pytest.approx(30 / 150) and m["cpu_over_elapsed"] == pytest.approx(253 / 230)
    assert m["rss_linear"]["slope_kb_per_frame"] == pytest.approx(8000) and m["rss_linear"]["intercept_kb"] == pytest.approx(200000) and m["rss_prop_kb_per_frame"] == pytest.approx(1600000 / 150)
    assert m["sil"]["fits"] == 6 and m["sil"]["rate_s_per_fit_frame"] == pytest.approx(50 / 400) and m["sam"]["first_fit_mean_s"] == pytest.approx(70) and m["sam"]["later_fit_mean_s"] == pytest.approx(15)
    P = m["projection"]
    assert P["run_s_prop"] == pytest.approx(1125) and P["run_s_lin"] == pytest.approx(1125) and P["other_s"] == pytest.approx(225)
    a, b, c = (P["scen"][k] for k in P["scen"])
    ratio = 253 / 230
    assert a["runs"] == 1 and a["fits"] == 2 and a["cell_task_s_prop"] == pytest.approx(1350) and a["sil_task_s"] == pytest.approx(2 * 0.125 * 1125) and a["sam_task_s"] == pytest.approx(140)
    assert a["cpu_h_prop"] == pytest.approx(56 * (1350 * ratio + 281.25 + 140) / 3600)
    assert b["runs"] == 2 and b["fits"] == 4 and b["cell_task_s_prop"] == pytest.approx(2475) and b["sam_task_s"] == pytest.approx(170) and b["cpu_h_prop"] == pytest.approx(56 * (2475 * ratio + 562.5 + 170) / 3600)
    assert c["runs"] == 3 and c["cell_task_s_prop"] == pytest.approx(3600) and c["cpu_h_prop"] == pytest.approx(56 * (3600 * ratio + 562.5 + 170) / 3600)
    assert P["gpu_job_s"] == pytest.approx(12 + 6 + 1344 * 4) and P["gpu_h"] == pytest.approx((12 + 6 + 1344 * 4) / 3600) and P["gpu_cap_fraction"] == pytest.approx(P["gpu_h"] / 8)
    assert P["cell_rss_gib_prop"] == pytest.approx(1600000 / 150 * 1125 / 1024 ** 2) and P["cell_rss_gib_lin"] == pytest.approx((200000 + 8000 * 1125) / 1024 ** 2)
    assert P["bytes"]["meshes"] == pytest.approx(1344 * 200) and P["bytes"]["views"] == pytest.approx(1344 * 1000) and P["bytes"]["fetch"] == pytest.approx(500 * 28)
    assert P["upload_rate_mb_s_lower"] == pytest.approx(2.0 / 100)


def test_the_files_and_the_markdown_carry_the_numbers_and_the_label(tmp_path):
    r = _make(tmp_path)
    assert PJ.main(["--run", str(r)]) == 0
    md = (r / "projection.md").read_text()
    assert "a PROJECTION, not a measurement" in md and "no scan of session length was run" in md and "1.0000 x 1125 = 1125 s" in md and "= 1.50 GPU-hours" in md
    sc = list(csv.DictReader(open(r / "projection_scenarios.csv")))
    assert len(sc) == 3 and float(sc[0]["cpu_h_prop"]) == pytest.approx(56 * (1350 * 253 / 230 + 281.25 + 140) / 3600) and float(sc[1]["runs"]) == 2
    j = json.loads((r / "projection.json").read_text())
    assert j["gpu"]["gpu_hours"] == pytest.approx(30 / 3600) and j["sizes"]["mesh_mean_mb"] == pytest.approx(200 / 1e6) and j["projection"]["units"]["meshes_gb"] == pytest.approx(1344 * 200 / 1e9)
    rows = list(csv.DictReader(open(r / "costs.csv")))
    assert len(rows) == 15 and json.loads((r / "projection.json").read_text())["projection"]["gpu_h"] == pytest.approx(5394 / 3600)
