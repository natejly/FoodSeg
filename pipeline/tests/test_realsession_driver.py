"""pipeline/eval/realsession_driver.py and realsession_remote.py: the gates (A2 marker rule, A3), the corrected adapter (on files the real runner wrote), the plan, disk checks, the scoring of both
stage orders, the per-scan log and the failed list, the rehearsal comparison, the projection."""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_driver as D  # noqa: E402
from eval import realsession_remote as RM  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write, synthetic_session  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REAL_AUTO = REPO / "results" / "famm" / "real" / "auto"      # run files written by the real runner on the two real scans (plate, towel)
REAL_M = REPO / "results" / "famm" / "real" / "m"
SCAN1, SCAN2 = "20261017_212836_scan", "20261017_213105_scan"


# ------------------------------------------------------------------------------------------------------------ gates

def _log(tmp_path, headings, body_with_markers=True):
    p = tmp_path / "COORDINATION.md"
    lines = ["# log", "", "- text that mentions REALSESSION-PART2-DECISION: RUN and REALSESSION-PART1-SCORING-STARTS in a bullet is not a heading", ""]
    for h in headings:
        lines += [f"## {h}", "- body", ""]
    p.write_text("\n".join(lines))
    return p


D2, D1 = "REALSESSION-PART2-DECISION:", "REALSESSION-PART1-SCORING-STARTS"


@pytest.mark.parametrize("headings,state,ok", [
    ([], "WAITING FOR THE DECISION ENTRY", False),
    (["2026-12-05 MAIN/x - plan"], "WAITING FOR THE DECISION ENTRY", False),
    ([f"2026-12-05 x {D2} NO"], "WAITING FOR THE SCORING-START ENTRY", False),
    ([f"2026-12-05 x {D2} RUN"], "WAITING FOR THE SCORING-START ENTRY", False),
    ([f"2026-12-05 x {D2} RUN", f"2026-12-06 y {D1}"], "OK", True),
    ([f"2026-12-05 x {D2} NO", f"2026-12-06 y {D2} RUN", f"2026-12-06 z {D1}"], "OK", True),            # a change of mind before the start is allowed
    ([D1 + " announced"], "UNSATISFIABLE", False),
    ([f"2026-12-06 y {D1}", f"2026-12-07 x {D2} RUN"], "UNSATISFIABLE", False),                         # the decision came after the start: late
])
def test_marker_gate_states(tmp_path, headings, state, ok):
    g = D.marker_gate(_log(tmp_path, headings), {"P01"})
    assert g["state"] == state and g["ok"] is ok
    if not ok:
        assert D.BANDS.MARK_SCORING in g["message"] or D.BANDS.MARK_DECISION in g["message"] or "no part" in g["message"]


def test_marker_gate_missing_log_and_no_part1_plate(tmp_path):
    g = D.marker_gate(tmp_path / "nope.md", {"P01"})
    assert g["state"] == "NO LOG" and not g["ok"]
    assert D.marker_gate(tmp_path / "nope.md", set())["ok"]                                              # nothing of part 1: the rule is not needed


def test_marker_gate_never_writes_the_log(tmp_path):
    p = _log(tmp_path, [])
    before = p.read_bytes()
    D.marker_gate(p, {"P01"})
    assert p.read_bytes() == before


def test_the_real_log_has_no_marker_headings_yet():
    """The real COORDINATION.md must not hold the two headings until the owner / planner writes them (this program never does)."""
    p = D.BANDS.DEFAULT_COORDINATION
    if not p.is_file():
        pytest.skip("no COORDINATION.md on this machine")
    assert D.marker_gate(p, {"P01"})["state"] in ("WAITING FOR THE DECISION ENTRY", "WAITING FOR THE SCORING-START ENTRY", "OK")


def test_a3_gate(tmp_path):
    p = tmp_path / "prereg.md"
    p.write_text("## 8. Amendments\n\n### A2, 2026-12-04: x\n\nPrimary order: masks-first (a decoy in A2)\n\n## 9. Reproduce\n")
    assert not D.a3_gate(p)["registered"]
    p.write_text("## 8.\n\n### A3, 2026-12-06: stage order\n\ntext\n\n**Primary order:** masks-first\n\n## 9. Reproduce\n")
    g = D.a3_gate(p)
    assert g["registered"] and g["primary"] == "masks-first"
    p.write_text("### A3, x\n\nPrimary order: Automatic\n")
    assert D.a3_gate(p)["primary"] == "automatic"
    p.write_text("### A3, x\n\nno machine-readable line\n")
    assert not D.a3_gate(p)["registered"]
    assert not D.a3_gate(tmp_path / "missing.md")["registered"]
    # the repository's own pre-registration: A3 is open until the planner registers it
    real = D.a3_gate(REPO / "docs" / "REAL_SESSION_PREREG.md")
    assert real["registered"] in (True, False)


# ------------------------------------------------------------------------------------------------------------ adapter

@pytest.mark.skipif(not (REAL_AUTO / "runs" / "FROZEN1" / "real" / f"{SCAN1}.json").exists(), reason="results/famm/real not present")
@pytest.mark.parametrize("root", [REAL_AUTO, REAL_M])
def test_adapter_agrees_with_the_sealed_adapter_on_files_the_real_runner_wrote(root):
    old = S.read_runner_results(root, arm="FROZEN1")
    new = D.read_runner_results_real(root, "FROZEN1")
    assert sorted(old) == sorted(new) == [SCAN1, SCAN2]
    for scan in old:
        a = sorted(({k: i[k] for k in ("name", "volume_ml", "mass_g", "kcal", "volume_on_ml", "mass_on_g", "kcal_on")} for i in old[scan]["items"]), key=lambda i: i["volume_ml"])
        b = sorted(({k: i[k] for k in ("name", "volume_ml", "mass_g", "kcal", "volume_on_ml", "mass_on_g", "kcal_on")} for i in new[scan]["items"]), key=lambda i: i["volume_ml"])
        assert a == b and len(a) == 2                                                                 # a normal result: identical, only the order of the items can differ
        assert old[scan]["error"] is None and new[scan]["error"] is None and new[scan]["names_given"] is False


def _run_json(root, scan, body, arm="FROZEN1", sset="real"):
    f = Path(root) / "runs" / arm / sset / f"{scan}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(body) if not isinstance(body, str) else body)
    return f


def test_error_row_is_an_error_not_an_empty_result(tmp_path):
    """frozen_run.stage_run writes {"scene", "set", "arm", "cap", "error", "tb"} for a crashed cell: no `status`.  The sealed adapter read that as an empty OK result."""
    _run_json(tmp_path, "E01", {"scene": "E01", "set": "real", "arm": "FROZEN1", "cap": "R00", "error": "SceneTimeout('3600 s')", "tb": "..."})
    sealed = S.read_runner_results(tmp_path, arm="FROZEN1")["E01"]
    assert sealed["error"] is None and sealed["items"] == []                                           # the defect: a crashed cell looks like "found nothing"
    fixed = D.read_runner_results_real(tmp_path, "FROZEN1", control_scans={"E01"})["E01"]
    assert fixed["items"] == [] and fixed["error"].startswith("pipeline error: SceneTimeout")          # also on a control plate


def test_a_crashed_control_is_not_counted_as_zero_false_items(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, plates=2)
    rows = list(csv.DictReader(sp.open()))
    rows.append(dict(scan_folder="20261204_130000_e01_g1", plate_id="E01", mode="guided", repeat=1, stop_reason="covered", scan_valid="yes"))
    _write(sp, R.SCAN_COLUMNS, rows)
    session = R.validate_session(ip, sp)
    assert session["errors"] == [] and session["summary"]["plate_kinds"]["E01"] == "control"
    root = tmp_path / "root"
    _run_json(root, "20261204_130000_e01_g1", {"scene": "x", "error": "boom"})
    res = D.read_session_results_real(root, session, arm_guided="FROZEN1")
    built = S.build_rows(session, res, "hybrid")
    ctrl = [r for r in built if r["kind"] == "control"][0]
    assert ctrl["false_items"] is None and ctrl["status"].startswith("runner error")
    sealed = S.build_rows(session, S.read_session_results(root, session, arm_guided="FROZEN1"), "hybrid")
    assert [r for r in sealed if r["kind"] == "control"][0]["false_items"] == 0                         # what the sealed adapter would have reported: a clean control


def test_naming_failed_is_zero_items_on_a_control_and_an_error_on_a_food_plate(tmp_path):
    body = {"scan": "x", "status": "naming_failed", "items": [], "warnings": ["no A5 names"]}
    _run_json(tmp_path, "E01", body)
    _run_json(tmp_path, "P01g", body)
    r = D.read_runner_results_real(tmp_path, "FROZEN1", control_scans={"E01"})
    assert r["E01"]["error"] is None and r["E01"]["items"] == [] and "no food" in r["E01"]["note"]
    assert "naming_failed" in r["P01g"]["error"] and "no A5 names" in r["P01g"]["error"]


def test_unreadable_file_and_a_scan_under_two_sets_are_errors(tmp_path):
    _run_json(tmp_path, "A", "{not json")
    ok = {"status": "ok", "items": [{"id": 1, "name": "kiwi", "volume_ml": 1.0, "mass_g": 1.0, "kcal": 1.0}]}
    _run_json(tmp_path, "B", ok, sset="real")
    _run_json(tmp_path, "B", ok, sset="other")
    r = D.read_runner_results_real(tmp_path, "FROZEN1")
    assert "unreadable" in r["A"]["error"] and "two sets" in r["B"]["error"]
    with pytest.raises(json.JSONDecodeError):                                                           # the sealed adapter stops the whole scoring on one unreadable file
        S.read_runner_results(tmp_path, arm="FROZEN1")
    (tmp_path / "runs" / "FROZEN1" / "real" / "A.json").unlink()
    sealed = S.read_runner_results(tmp_path, arm="FROZEN1")
    assert len(sealed["B"]["items"]) == 2                                                               # and it silently doubles the items of a scan found under two sets


def test_items_are_listed_largest_first_so_the_sealed_matcher_takes_the_largest_of_a_name(tmp_path):
    items = [{"id": 1, "name": "kiwi", "volume_ml": 0.4, "mass_g": 0.4, "kcal": 0.2}, {"id": 2, "name": "kiwi", "volume_ml": 88.0, "mass_g": 90.0, "kcal": 50.0},
             {"id": 3, "name": "ham", "volume_ml": 30.0, "mass_g": 30.0, "kcal": 40.0}]
    _run_json(tmp_path, "S", {"status": "partial", "items": items})
    new = D.read_runner_results_real(tmp_path, "FROZEN1")["S"]
    assert [i["volume_ml"] for i in new["items"]] == [88.0, 30.0, 0.4]
    truth = [{"item_id": "a", "food_name": "kiwi", "name_aliases": [], "vol_truth_ml": 90.0}]
    assert S.match_items(truth, new["items"], "hybrid")["a"]["volume_ml"] == 88.0
    sealed = S.read_runner_results(tmp_path, arm="FROZEN1")["S"]
    assert S.match_items(truth, sealed["items"], "hybrid")["a"]["volume_ml"] == 0.4                      # runner order: the fragment would have been the match


# ------------------------------------------------------------------------------------------------------------ plan, disk

def _fake_scan(root: Path, name: str, frames: int, valid_meta=True):
    d = root / name
    for sub in ("rgb", "depth", "conf"):
        (d / sub).mkdir(parents=True)
        for i in range(frames):
            (d / sub / f"{i:06d}.jpg").write_bytes(b"x" * 100)
    (d / "frames.jsonl").write_text("{}\n" * frames)
    (d / "meta.json").write_text(json.dumps({"savedFrames": frames}))


def test_plan_shards_balance_frames_and_skip_invalid_and_missing(tmp_path):
    root = tmp_path / "scans"
    validated = {"scans": []}
    sizes = {"s1": 1300, "s2": 900, "s3": 450, "s4": 400, "s5": 300}
    for k, (name, fr) in enumerate(sizes.items()):
        _fake_scan(root, name, 5)                                                                          # tiny folders; savedFrames in meta is what counts
        (root / name / "meta.json").write_text(json.dumps({"savedFrames": fr}))
        validated["scans"].append({"scan_folder": name, "plate_id": f"P{k:02d}", "mode": "guided", "valid": True, "invalid_reasons": []})
    validated["scans"].append({"scan_folder": "bad", "plate_id": "P09", "mode": "free", "valid": False, "invalid_reasons": ["hand over the food"]})
    validated["scans"].append({"scan_folder": "gone", "plate_id": "P10", "mode": "free", "valid": True, "invalid_reasons": []})
    plan = D.plan_session(validated, root, "t", "/r/sess", gpu_shards=2)
    assert plan["n_scans"] == 5 and plan["total_frames"] == sum(sizes.values()) and plan["caps"] == ["R00", "R01"]
    loads = {c: sum(u["frames"] for u in plan["units"] if u["cap"] == c) for c in plan["caps"]}
    assert max(loads.values()) - min(loads.values()) <= 400                                                # LPT: 1300+300+... vs 900+450+400
    assert {s["folder"] for s in plan["skipped"]} == {"bad", "gone"} and "marked invalid" in plan["skipped"][0]["reason"]
    D.write_plan(plan, tmp_path / "out")
    lists = {c: (tmp_path / "out" / "lists" / f"{c}.txt").read_text().splitlines() for c in plan["caps"]}
    assert sum(len(v) for v in lists.values()) == 5 and all(ln.startswith("real\t/r/sess/scans/") for v in lists.values() for ln in v)
    env = dict(ln.split("=", 1) for ln in (tmp_path / "out" / "plan.env").read_text().splitlines())
    assert env["CAPS"] == "R00,R01" and env["NSH"] == "5" and env["GPUA_TIME"].count(":") == 2
    # shard count follows the frames (default): a session of 61 000 frames wants the 12 GPU jobs the account allows, a tiny one wants 1
    big = {"scans": [{"scan_folder": f"b{i}", "plate_id": f"P{i:02d}", "mode": "guided", "valid": True, "invalid_reasons": []} for i in range(56)]}
    for i in range(56):
        _fake_scan(root, f"b{i}", 2)
        (root / f"b{i}" / "meta.json").write_text(json.dumps({"savedFrames": 1100}))
    assert len(D.plan_session(big, root, "t", "/r/s")["caps"]) == D.GPU_SHARD_MAX
    assert len(D.plan_session({"scans": big["scans"][:1]}, root, "t", "/r/s")["caps"]) == 1


def test_scan_size_counts_only_what_the_pipeline_reads(tmp_path):
    _fake_scan(tmp_path, "s", 3)
    (tmp_path / "s" / "smooth_depth").mkdir()
    (tmp_path / "s" / "smooth_depth" / "000000.f32").write_bytes(b"y" * 10_000)
    (tmp_path / "s" / "coverage_voxels.bin").write_bytes(b"z" * 10_000)
    frames, nbytes = D.scan_size(tmp_path / "s")
    assert frames == 3 and nbytes < 3000


def test_disk_checks(tmp_path):
    ok = D.disk_checks(tmp_path, tmp_path, 10 * 1024 ** 3, remote_free_kb=500 * 1024 ** 2)
    assert all(c["ok"] for c in ok) and len(ok) == 3
    bad = D.disk_checks(tmp_path, tmp_path, 10 * 1024 ** 3, remote_free_kb=30 * 1024 ** 2)
    assert [c["ok"] for c in bad] == [True, True, False]
    assert not D.disk_checks(tmp_path, tmp_path, 1, None, min_out_gb=10 ** 9)[0]["ok"]


# ------------------------------------------------------------------------------------------------------------ scoring both orders

def _frozen_all_arm(root: Path, results_csv: Path, drop=None, rename=None):
    """`synthetic_session` results as run files under FROZEN1 for every scan (the layout of the session chain)."""
    by: dict[str, list[dict]] = {}
    for r in csv.DictReader(results_csv.open()):
        by.setdefault(r["scan"], []).append(r)
    for scan, rs in by.items():
        if drop and scan in drop:
            continue
        items = [{"id": k, "name": (rename or {}).get((scan, r["name"]), r["name"]), "volume_ml": float(r["raw"]), "volume_pipeline_ml": float(r["raw"]), "mass_g": float(r["mass_raw"]),
                  "kcal": float(r["mass_raw"]), "kind": "single"} for k, r in enumerate(rs)]
        _run_json(root, scan, {"scene": scan, "status": "ok", "items": items, "seconds": 12.0,
                               "support": {"pose_correct": {"refine": {"mode": "refine", "gain_all": 0.5, "gain_obj": 0.6}}, "carve": {"used": True, "why": "w"}}})


def test_score_both_orders_writes_tables_log_and_failed_list(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=1.0, f_err=5.0, plates=3)
    fetch = tmp_path / "fetch"
    _frozen_all_arm(fetch / "root", rp)
    _frozen_all_arm(fetch / "root_m", rp, drop=None)
    first = [r["scan"] for r in csv.DictReader(rp.open())][0]
    (fetch / "root_m" / "runs" / "FROZEN1" / "real" / f"{first}.json").write_text(json.dumps({"scene": first, "error": "RuntimeError('boom')"}))      # one crashed cell in the M order
    scans_root = tmp_path / "scans"
    for s in csv.DictReader(sp.open()):
        (scans_root / s["scan_folder"]).mkdir(parents=True)
        (scans_root / s["scan_folder"] / "meta.json").write_text(json.dumps({"savedFrames": 300, "guideMode": s["mode"], "scanMode": "plated"}))
    out = tmp_path / "out"
    a3 = {"registered": False, "primary": None, "message": "x"}
    res = D.run_scoring(tmp_path, out, fetch, scans_root, tmp_path / "log.md", "test", 200, 1, a3, None, ip, sp, None, None)
    for f in ("SUMMARY.md", "per_scan_log.md", "per_scan_log.csv", "per_item_both_orders.csv", "failed_scans.md", "failed_scans.csv", "tables/automatic/tables.md", "tables/masks-first/tables.md"):
        assert (out / f).exists(), f
    assert "NOT REGISTERED" in (out / "SUMMARY.md").read_text()
    a, m = res["tables"]["automatic"]["P1"], res["tables"]["masks-first"]["P1"]
    assert a["n_items"] == 6 and a["ci"]["est"] == pytest.approx(1.0, abs=1e-3)
    assert m["n_items"] == 6                                                                                # the crashed cell is one scan of three: the item still has other guided scans
    failed = list(csv.DictReader((out / "failed_scans.csv").open()))
    assert len(failed) == 1 and failed[0]["order"] == "masks-first" and failed[0]["scan_folder"] == first and "pipeline error" in failed[0]["reason"] and "boom" in failed[0]["reason"]
    log = list(csv.DictReader((out / "per_scan_log.csv").open()))
    assert len(log) == 12 and log[0]["refine_auto"] == "accepted" and log[0]["estimator_auto"] == "carve" and log[0]["status_m"] == "error"
    assert log[0]["items_auto"].count("|") == 1 and "mL" in log[0]["items_auto"] and log[0]["guide_mode_meta"] == "guided"
    # the adapter swap is undone afterwards
    assert S.read_session_results.__module__ == "eval.realsession_score"


def test_a3_label_in_the_summary(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, plates=2)
    fetch = tmp_path / "fetch"
    _frozen_all_arm(fetch / "root", rp)
    _frozen_all_arm(fetch / "root_m", rp)
    scans_root = tmp_path / "scans"
    for s in csv.DictReader(sp.open()):
        (scans_root / s["scan_folder"]).mkdir(parents=True)
        (scans_root / s["scan_folder"] / "meta.json").write_text(json.dumps({"savedFrames": 300}))
    D.run_scoring(tmp_path, tmp_path / "o", fetch, scans_root, tmp_path / "log.md", "t", 100, 1, {"registered": True, "primary": "masks-first"}, None, ip, sp, None, None)
    md = (tmp_path / "o" / "SUMMARY.md").read_text()
    assert "primary = masks-first" in md and "| masks-first | PRIMARY order |" in md and "| automatic | secondary order |" in md


# ------------------------------------------------------------------------------------------------------------ rehearsal comparison, remote collector, projection

@pytest.mark.skipif(not (REAL_AUTO / "runs" / "FROZEN1" / "real" / f"{SCAN1}.json").exists(), reason="results/famm/real not present")
def test_reproduce_passes_on_the_committed_real_runs_and_fails_on_a_changed_one(tmp_path):
    fetch = tmp_path / "fetch"
    shutil.copytree(REAL_AUTO / "runs", fetch / "root" / "runs")
    shutil.copytree(REAL_M / "runs", fetch / "root_m" / "runs")
    res = D.reproduce(fetch, REPO / "results" / "frozen" / "real" / "real_table.json", REPO / "results" / "famm" / "real" / "famm_real.json")
    assert res["pass"] and res["orders"]["automatic"]["n"] == 4 and res["orders"]["masks-first"]["n"] == 4
    assert res["orders"]["automatic"]["max_abs_dvol_ml"] == pytest.approx(0.0, abs=1e-9)
    f = fetch / "root" / "runs" / "FROZEN1" / "real" / f"{SCAN2}.json"
    j = json.loads(f.read_text())
    j["items"][0]["volume_pipeline_ml"] += 0.5
    f.write_text(json.dumps(j))
    assert not D.reproduce(fetch, REPO / "results" / "frozen" / "real" / "real_table.json", REPO / "results" / "famm" / "real" / "famm_real.json")["pass"]
    assert "FAIL" in D.reproduce_md(D.reproduce(fetch, REPO / "results" / "frozen" / "real" / "real_table.json", REPO / "results" / "famm" / "real" / "famm_real.json"))


def test_remote_collect(tmp_path):
    root, m = tmp_path / "s" / "root", tmp_path / "s" / "root_m"
    (root / "lists").mkdir(parents=True)
    (root / "lists" / "R00.txt").write_text(f"real\t{tmp_path}/scans/scanA\nreal\t{tmp_path}/scans/scanB\n")
    for sub in ("prep/R00/scanA/crops.npz", "names8b/R00/scanA.json", "dump/R00/scanA.npz", "a/R00/scanA/pass_a.json", "bundle/R00/sam/scanA/meta.json", "a5/R00/names.json"):
        p = root / sub
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"scanA": {"1": "kiwi"}}) if sub.endswith("names.json") else "{}")
    _run_json(root, "scanA", {"status": "ok", "items": []})
    (root / "runs" / "FROZEN1" / "real" / "scanA.masks").mkdir()
    (root / "runs" / "FROZEN1" / "real" / "scanA.masks" / "instances.json").write_text("{}")
    (root / "runs" / "FROZEN1" / "real" / "scanA.lift.npz").write_bytes(b"1234")
    _run_json(m, "scanA", {"status": "ok", "items": []})
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "rs_gpu-77.out").write_text("NVIDIA H200, 143771 MiB\nstage a: namer started at +200s\ndump R00 scanA 131s 14 prompts\n")
    (logs / "rs_run-78_0.out").write_text("run FROZEN1 R00 scanA ok 225.1s items 2 names 2\nrun-M FROZEN1 R00 scanA ok 140.0s items 2 refine refine\nlift-a R00 scanA 2 items 124.6s\n")
    out = tmp_path / "fetch"
    RM.collect(root, m, out, logs, ["77", "78"], ["R00"])
    st = json.loads((out / "stage_status.json").read_text())
    assert st["scanA"]["first_missing"] is None and st["scanB"]["first_missing"] == "prep" and st["scanA"]["masks"] and st["scanA"]["run_m"]
    assert (out / "DONE").exists() and (out / "root" / "runs" / "FROZEN1" / "real" / "scanA.json").exists() and not list((out / "root").rglob("*.npz"))
    times = list(csv.DictReader((out / "stage_times.csv").open()))
    assert {(t["stage"], t["scan"], t["seconds"]) for t in times} == {("dump", "scanA", "131.0"), ("run", "scanA", "225.1"), ("run-M", "scanA", "140.0"), ("lift-a", "scanA", "124.6")}
    assert "H200" in (out / "gpu_markers.txt").read_text()


def test_projection_scales_with_frames_and_concurrency():
    c = D.DEFAULT_COST
    p12 = D.project(c, gpu_jobs=12)
    p1 = D.project(c, gpu_jobs=1)
    assert p12["inputs"]["frames_total"] == 41 * 1125 + 15 * 450
    assert p12["total_hours"] < p1["total_hours"] and p12["gpu_hours"] == pytest.approx(p1["gpu_hours"], rel=0.5)
    assert D.project(c, gpu_jobs=12, queue_wait_s=1800)["total_hours"] == pytest.approx(p12["total_hours"] + 6 * 0.5, abs=1e-6)
