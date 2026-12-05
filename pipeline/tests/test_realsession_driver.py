"""pipeline/eval/realsession_driver.py and realsession_remote.py: the gates (A2 marker rule, A3), the corrected adapter (on files the real runner wrote), the plan, disk checks, the scoring of every
pipeline x stage order, the per-scan log and the failed list, the rehearsal comparison, the remote collector and its work check, the projection."""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_bands as B  # noqa: E402
from eval import realsession_driver as D  # noqa: E402
from eval import realsession_remote as RM  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write, synthetic_session  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REAL_AUTO = REPO / "results" / "famm" / "real" / "auto"      # run files written by the real runner on the two real scans (plate, towel): arms FROZEN1 and BASE
REAL_M = REPO / "results" / "famm" / "real" / "m"
SCAN1, SCAN2 = "20261017_212836_scan", "20261017_213105_scan"


# ------------------------------------------------------------------------------------------------------------ gates

def _log(tmp_path, headings):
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
        assert B.MARK_SCORING in g["message"] or B.MARK_DECISION in g["message"]


def test_marker_gate_missing_log_and_no_part1_plate(tmp_path):
    g = D.marker_gate(tmp_path / "nope.md", {"P01"})
    assert g["state"] == "NO LOG" and not g["ok"]
    assert D.marker_gate(tmp_path / "nope.md", set())["ok"]                                              # nothing of part 1: the rule is not needed


def test_marker_gate_never_writes_the_log(tmp_path):
    p = _log(tmp_path, [])
    before = p.read_bytes()
    D.marker_gate(p, {"P01"})
    assert p.read_bytes() == before


def test_this_program_never_appends_to_the_decision_log():
    """Whatever the real COORDINATION.md says, the gate only reads it: no code of the one-command path opens it for writing."""
    p = B.DEFAULT_COORDINATION
    if p.is_file():
        assert D.marker_gate(p, {"P01"})["state"] in ("WAITING FOR THE DECISION ENTRY", "WAITING FOR THE SCORING-START ENTRY", "OK", "UNSATISFIABLE")
    for f in (REPO / "pipeline" / "eval" / "realsession_driver.py", REPO / "scripts" / "real_session" / "run_session.sh", REPO / "scripts" / "bouchet" / "rs_chain.sh"):
        text = f.read_text()
        assert not re.search(r">>\s*\S*COORDINATION", text) and "open(a.coordination, \"w\"" not in text and "write_text" not in text.split("def marker_gate")[-1].split("def a3_gate")[0]


A3_OK = "## 8.\n\n### A3, 2026-12-06: stage order and pipeline\n\ntext\n\n**Primary pipeline:** {pipe}\n\n**Primary order:** {order}\n\n## 9. Reproduce\n"


@pytest.mark.parametrize("pipe,fam,mode", [("FROZEN1", "frozen", "guided"), ("CAP", "shipped", "guided"), ("SEG", "frozen", "free"), ("BASE", "shipped", "free")])
def test_a3_gate_reads_pipeline_and_order(tmp_path, pipe, fam, mode):
    p = tmp_path / "prereg.md"
    p.write_text(A3_OK.format(pipe=pipe, order="masks-first"))
    g = D.a3_gate(p)
    assert g["registered"] and g["primary_pipeline"] == pipe and g["family"] == fam and g["mode"] == mode and g["primary_order"] == "masks-first" and g["primary"] == "masks-first"


def test_a3_gate_refuses_drafts_decoys_and_ambiguity(tmp_path):
    p = tmp_path / "prereg.md"
    p.write_text("## 8. Amendments\n\n### A2, 2026-12-04: x\n\nPrimary order: masks-first (a decoy in A2)\nPrimary pipeline: CAP\n\n## 9. Reproduce\n")
    assert not D.a3_gate(p)["registered"]                                                                 # no A3 section
    p.write_text(A3_OK.format(pipe="FROZEN1", order="automatic").replace("2026-12-06", "2026-12-DD"))
    g = D.a3_gate(p)
    assert not g["registered"] and "placeholders" in g["message"]                                         # the draft was pasted without its date
    p.write_text(A3_OK.format(pipe="FROZEN1", order="automatic").replace("text\n", "text <<basis>>\n"))
    assert "placeholders" in D.a3_gate(p)["message"]
    p.write_text("### A3, 2026-12-06: x\n\n* **P-FROZEN1.** **Primary pipeline:** FROZEN1.\n* **P-CAP.** **Primary pipeline:** CAP.\n\n**Primary order:** automatic\n")
    g = D.a3_gate(p)
    assert not g["registered"] and "exactly one" in g["message"]                                          # four alternatives left in: refuse
    p.write_text("### A3, 2026-12-06: x\n\n**Primary order:** automatic\n")
    assert not D.a3_gate(p)["registered"]                                                                 # no pipeline line
    p.write_text("### A3, 2026-12-06: x\n\nPrimary pipeline: frozen1 \nPrimary order: Automatic\n")
    assert not D.a3_gate(p)["registered"]                                                                 # the pipeline names are the registered arm names, upper case
    assert not D.a3_gate(tmp_path / "missing.md")["registered"]
    # the drafts file is NOT the pre-registration: its alternatives must never satisfy the gate
    assert not D.a3_gate(REPO / "docs" / "REAL_SESSION_A3_DRAFTS.md")["registered"]


def test_the_draft_texts_become_valid_after_the_planner_picks_one_block(tmp_path):
    """Take each of the two drafted texts, keep one pipeline block, fill the placeholders: the gate must accept it (so that the drafts and the gate agree)."""
    text = (REPO / "docs" / "REAL_SESSION_A3_DRAFTS.md").read_text()
    for n, order in ((1, "automatic"), (2, "masks-first")):
        start = text.index(f"# Text {n}:")
        end = text.index("# Text 2:") if n == 1 else len(text)
        sec = text[start:end]
        sec = sec[sec.index("### A3"):]
        for keep in ("P-CAP", "P-SEG", "P-FROZEN1", "P-BASE"):
            out = [ln for ln in sec.splitlines() if not (ln.lstrip().startswith("* **P-") and f"**{keep}.**" not in ln)]
            body = "\n".join(out).replace("2026-12-DD", "2026-12-06")
            body = re.sub(r"`<<[^`]*>>`", "the verdict", body)
            body = body[:body.index("\n---")] if "\n---" in body else body
            p = tmp_path / f"prereg_{n}_{keep}.md"
            p.write_text("## 8. Amendments\n\n" + body + "\n\n## 9. Reproduce\n")
            g = D.a3_gate(p)
            assert g["registered"], (n, keep, g["message"])
            assert g["primary_order"] == order and g["primary_pipeline"] == keep.split("-")[1]


# ------------------------------------------------------------------------------------------------------------ adapter

@pytest.mark.skipif(not (REAL_AUTO / "runs" / "FROZEN1" / "real" / f"{SCAN1}.json").exists(), reason="results/famm/real not present")
@pytest.mark.parametrize("root", [REAL_AUTO, REAL_M])
@pytest.mark.parametrize("arm", ["FROZEN1", "BASE"])
def test_adapter_agrees_with_the_sealed_adapter_on_files_the_real_runner_wrote(root, arm):
    old = S.read_runner_results(root, arm=arm)
    new = D.read_runner_results_real(root, arm)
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
    _run_json(tmp_path, "E01", {"scene": "E01", "set": "real", "arm": "FROZEN1", "cap": "G00", "error": "SceneTimeout('3600 s')", "tb": "..."})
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


@pytest.mark.skipif(not (REAL_AUTO / "runs" / "FROZEN1" / "real" / f"{SCAN1}.json").exists(), reason="results/famm/real not present")
def test_adapter_check_reads_the_real_runs_identically_and_lists_what_differs(tmp_path):
    shutil.copytree(REAL_AUTO / "runs", tmp_path / "root" / "runs")
    shutil.copytree(REAL_M / "runs", tmp_path / "root_m" / "runs")
    res = D.adapter_check(tmp_path)
    assert res["cells"] == 8 and res["identical"] == 8 and res["differ"] == [] and res["sealed_failed"] == []
    _run_json(tmp_path / "root", "E01", {"scene": "E01", "error": "boom"}, arm="FROZEN1")                  # a crashed cell: the sealed adapter calls it an empty result
    bad = D.adapter_check(tmp_path)
    assert bad["cells"] == 9 and bad["identical"] == 8 and [d["scan"] for d in bad["differ"]] == ["E01"]
    assert bad["differ"][0]["sealed"]["error"] is None and bad["differ"][0]["corrected"]["error"].startswith("pipeline error")
    _run_json(tmp_path / "root", "U01", "{not json", arm="BASE")                                          # an unreadable file stops the sealed adapter for the whole arm
    worse = D.adapter_check(tmp_path)
    assert [f["arm"] for f in worse["sealed_failed"]] == ["BASE"] and "unreadable" in D.adapter_check_md(worse) or "stopped" in D.adapter_check_md(worse)


# ------------------------------------------------------------------------------------------------------------ plan, disk

def _fake_scan(root: Path, name: str, frames: int):
    d = root / name
    for sub in ("rgb", "depth", "conf"):
        (d / sub).mkdir(parents=True)
        for i in range(frames):
            (d / sub / f"{i:06d}.jpg").write_bytes(b"x" * 100)
    (d / "frames.jsonl").write_text("{}\n" * frames)
    (d / "meta.json").write_text(json.dumps({"savedFrames": frames}))


def _vs(name, mode, plate="P01", valid=True, why=()):
    return {"scan_folder": name, "plate_id": plate, "mode": mode, "valid": valid, "invalid_reasons": list(why)}


def test_plan_shards_hold_one_mode_each_and_balance_frames(tmp_path):
    root = tmp_path / "scans"
    validated = {"scans": []}
    sizes = {"g1": (1300, "guided"), "g2": (900, "guided"), "g3": (450, "guided"), "g4": (400, "guided"), "f1": (300, "free"), "f2": (320, "free")}
    for k, (name, (fr, mode)) in enumerate(sizes.items()):
        _fake_scan(root, name, 5)                                                                          # tiny folders; savedFrames in meta is what counts
        (root / name / "meta.json").write_text(json.dumps({"savedFrames": fr}))
        validated["scans"].append(_vs(name, mode, f"P{k:02d}"))
    validated["scans"].append(_vs("bad", "free", "P09", False, ["hand over the food"]))
    validated["scans"].append(_vs("gone", "free", "P10"))
    plan = D.plan_session(validated, root, "t", "/r/sess", gpu_shards=4)
    assert plan["n_scans"] == 6 and plan["n_guided"] == 4 and plan["n_free"] == 2 and plan["total_frames"] == sum(v[0] for v in sizes.values())
    assert all(c[0] in "GF" for c in plan["caps"]) and len(plan["caps"]) == 4
    for cap in plan["caps"]:                                                                               # a tag never mixes modes: the arms of a scan follow its mode
        assert {u["mode"] for u in plan["units"] if u["cap"] == cap} == {"guided" if cap[0] == "G" else "free"}
    gl = {c: sum(u["frames"] for u in plan["units"] if u["cap"] == c) for c in plan["caps"] if c[0] == "G"}
    assert max(gl.values()) - min(gl.values()) <= 450                                                      # LPT over the guided shards
    assert {s["folder"] for s in plan["skipped"]} == {"bad", "gone"} and "marked invalid" in plan["skipped"][0]["reason"]
    D.write_plan(plan, tmp_path / "out")
    lists = {c: (tmp_path / "out" / "lists" / f"{c}.txt").read_text().splitlines() for c in plan["caps"]}
    assert sum(len(v) for v in lists.values()) == 6 and all(ln.startswith("real\t/r/sess/scans/") for v in lists.values() for ln in v)
    env = dict(ln.split("=", 1) for ln in (tmp_path / "out" / "plan.env").read_text().splitlines())
    assert env["CAPS"] == ",".join(plan["caps"]) and env["NSH"] == "6" and env["GPUA_TIME"].count(":") == 2
    # one mode only: all shards of that mode; both modes: at least one shard each, even for a single shard asked for
    only = {"scans": [v for v in validated["scans"] if v["mode"] == "guided" and v["valid"]]}
    assert {c[0] for c in D.plan_session(only, root, "t", "/r/s", gpu_shards=2)["caps"]} == {"G"}
    both = D.plan_session(validated, root, "t", "/r/s", gpu_shards=1)
    assert sorted(c[0] for c in both["caps"]) == ["F", "G"]
    # shard count follows the frames (default): a session of 61 000 frames wants the 12 GPU jobs the account allows, a tiny one wants 1
    big = {"scans": [_vs(f"b{i}", "guided" if i < 41 else "free", f"P{i:02d}") for i in range(56)]}
    for i in range(56):
        _fake_scan(root, f"b{i}", 2)
        (root / f"b{i}" / "meta.json").write_text(json.dumps({"savedFrames": 1100}))
    pb = D.plan_session(big, root, "t", "/r/s")
    assert len(pb["caps"]) == D.GPU_SHARD_MAX and sum(1 for c in pb["caps"] if c[0] == "F") >= 1 and sum(1 for c in pb["caps"] if c[0] == "G") >= 1
    assert len(D.plan_session({"scans": big["scans"][:1]}, root, "t", "/r/s")["caps"]) == 1
    # CPU stages get at least 2 h and 4 x the estimate (rehearsal scale test: a stage ran 1.8 x slower than its single cells on a busy node); memory follows the largest scan
    h, m, sec = (int(x) for x in pb["limits"]["CPU_TIME"].split(":"))
    assert h * 3600 + m * 60 + sec >= max(7200, 4 * pb["estimate_s"]["cpu_largest_scan_stage"] - 1) and int(pb["limits"]["CPU_MEM"].rstrip("G")) >= 32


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


# ------------------------------------------------------------------------------------------------------------ scoring: every pipeline x order

def _frozen_all_arm(root: Path, results_csv: Path, drop=None, rename=None, scale=None):
    """`synthetic_session` results as run files in the layout of the session chain: a guided scan under FROZEN1 and CAP, a free scan under SEG and BASE; `scale` multiplies the volumes of an arm."""
    by: dict[str, list[dict]] = {}
    for r in csv.DictReader(results_csv.open()):
        by.setdefault(r["scan"], []).append(r)
    for scan, rs in by.items():
        if drop and scan in drop:
            continue
        for arm in (("SEG", "BASE") if scan.endswith("_f1") else ("FROZEN1", "CAP")):
            k = (scale or {}).get(arm, 1.0)
            items = [{"id": j, "name": (rename or {}).get((scan, r["name"]), r["name"]), "volume_ml": float(r["raw"]) * k, "volume_pipeline_ml": float(r["raw"]) * k, "mass_g": float(r["mass_raw"]) * k,
                      "kcal": float(r["mass_raw"]) * k, "kind": "single"} for j, r in enumerate(rs)]
            _run_json(root, scan, {"scene": scan, "status": "ok", "items": items, "seconds": 12.0,
                                   "support": {"pose_correct": {"refine": {"mode": "refine", "gain_all": 0.5, "gain_obj": 0.6}}, "carve": {"used": True, "why": "w"}}}, arm=arm)


def _scans_root(tmp_path, sp):
    root = tmp_path / "scans"
    for s in csv.DictReader(sp.open()):
        (root / s["scan_folder"]).mkdir(parents=True, exist_ok=True)
        (root / s["scan_folder"] / "meta.json").write_text(json.dumps({"savedFrames": 300, "guideMode": s["mode"], "scanMode": "plated"}))
    return root


NO_A3 = {"registered": False, "primary": None, "primary_order": None, "primary_pipeline": None, "family": None, "mode": None, "message": "x"}


def test_score_every_combination_writes_tables_log_and_failed_list(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=1.0, f_err=5.0, plates=3)
    fetch = tmp_path / "fetch"
    _frozen_all_arm(fetch / "root", rp)
    _frozen_all_arm(fetch / "root_m", rp)
    first = [r["scan"] for r in csv.DictReader(rp.open())][0]
    (fetch / "root_m" / "runs" / "FROZEN1" / "real" / f"{first}.json").write_text(json.dumps({"scene": first, "error": "RuntimeError('boom')"}))      # one crashed cell: frozen pipeline, M order
    out = tmp_path / "out"
    res = D.run_scoring(tmp_path, out, fetch, _scans_root(tmp_path, sp), tmp_path / "log.md", "test", 200, 1, NO_A3, None, ip, sp, None, None)
    for f in ("SUMMARY.md", "per_scan_log.md", "per_scan_log.csv", "per_item_all.csv", "failed_scans.md", "failed_scans.csv", "tables/frozen/automatic/tables.md", "tables/frozen/masks-first/tables.md",
              "tables/shipped/automatic/tables.md", "tables/shipped/masks-first/tables.md"):
        assert (out / f).exists(), f
    assert "NOT REGISTERED" in (out / "SUMMARY.md").read_text()
    fa, fm = res["tables"][("frozen", "automatic")]["P1"], res["tables"][("frozen", "masks-first")]["P1"]
    assert fa["n_items"] == 6 and fa["ci"]["est"] == pytest.approx(1.0, abs=1e-3) and fm["n_items"] == 6          # the crashed cell is one scan of three: the item still has other guided scans
    failed = list(csv.DictReader((out / "failed_scans.csv").open()))
    assert len(failed) == 1 and (failed[0]["pipeline"], failed[0]["order"], failed[0]["scan_folder"]) == ("frozen", "masks-first", first) and "pipeline error" in failed[0]["reason"] and "boom" in failed[0]["reason"]
    log = list(csv.DictReader((out / "per_scan_log.csv").open()))
    assert len(log) == 12 and log[0]["refine_fz_auto"] == "accepted" and log[0]["estimator_fz_auto"] == "carve" and log[0]["status_fz_m"] == "error" and log[0]["status_sh_m"] == "ok"
    assert log[0]["arm_fz_auto"] == "FROZEN1" and log[0]["arm_sh_auto"] == "CAP" and log[3]["mode_sheet"] == "free" and log[3]["arm_fz_auto"] == "SEG" and log[3]["arm_sh_auto"] == "BASE"
    assert log[0]["items_fz_auto"].count("; ") == 1 and "|" not in log[0]["items_fz_auto"] and "mL" in log[0]["items_fz_auto"] and log[0]["guide_mode_meta"] == "guided"
    assert S.read_session_results.__module__ == "eval.realsession_score"                                          # the sealed module was not patched
    for name in ("SUMMARY.md", "per_scan_log.md", "failed_scans.md"):                                             # every table row has as many cells as its header (no stray "|" in a cell)
        lines = (out / name).read_text().splitlines()
        for i, ln in enumerate(lines):
            if ln.startswith("|---"):
                n = ln.count("|")
                row = i + 1
                while row < len(lines) and lines[row].startswith("|"):
                    assert lines[row].count("|") == n, (name, lines[row][:120])
                    row += 1


def test_score_combo_equals_realsession_bands_main_for_the_normal_case(tmp_path):
    """The re-statement of the bands flow must give the registered tables byte for byte (files the sealed adapter reads identically)."""
    ip, sp, rp = synthetic_session(tmp_path, g_err=2.0, f_err=5.0, plates=4)
    fetch = tmp_path / "fetch" / "root"
    _frozen_all_arm(fetch, rp)
    session = R.validate_session(ip, sp)
    out1 = tmp_path / "mine"
    D.score_combo(session, fetch, "FROZEN1", "SEG", "guided", None, tmp_path / "log.md", "lbl", 300, 7, out1)
    out2 = tmp_path / "bands"
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(fetch), "--arm-guided", "FROZEN1", "--arm-free", "SEG", "--out", str(out2), "--label", "lbl", "--boot", "300",
                   "--seed", "7"]) == 0
    assert (out1 / "tables.json").read_text() == (out2 / "tables.json").read_text()
    assert (out1 / "tables.md").read_text() == (out2 / "tables.md").read_text()


def test_primary_mode_free_scores_the_free_scans_with_a_banner(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=1.0, f_err=5.0, plates=4)
    fetch = tmp_path / "fetch" / "root"
    _frozen_all_arm(fetch, rp)
    session = R.validate_session(ip, sp)
    g = D.score_combo(session, fetch, "FROZEN1", "SEG", "guided", None, tmp_path / "log.md", "lbl", 200, 1, tmp_path / "g")
    f = D.score_combo(session, fetch, "FROZEN1", "SEG", "free", None, tmp_path / "log.md", "lbl", 200, 1, tmp_path / "f", primary_pipeline="SEG")
    assert g["T"]["P1"]["ci"]["est"] == pytest.approx(1.0, abs=1e-3)                                      # guided scans: +1 % (the mean of repeats at 0, +1, +2 %)
    assert f["T"]["P1"]["ci"]["est"] == pytest.approx(5.0, abs=1e-3) and f["T"]["P1"]["n_items"] == 8      # free scans: +5 %, one scan per item, 4 plates x 2 items
    md = (tmp_path / "f" / "tables.md").read_text()
    assert "MODE SWAP" in md and "FREE" in md and "MODE SWAP" not in (tmp_path / "g" / "tables.md").read_text()
    assert f["T"]["S4"]["n_items"] == 0                                                                    # one scan per item: no repeatability
    assert f["T"]["S1"]["signed_free_minus_guided"]["est"] == pytest.approx(1.0 - 5.0, abs=1e-3)           # S1 now reads (guided-scan error) minus (free-scan error)
    sw = D.swap_modes(session)
    assert [s["mode"] for s in sw["scans"]] != [s["mode"] for s in session["scans"]] and {s["mode"] for s in sw["scans"]} == {"guided", "free"}
    assert sw["scans"][0]["mode"] == "free" and session["scans"][0]["mode"] == "guided"                    # the input session is not changed


def test_the_pipelines_are_read_under_their_own_arms(tmp_path):
    """Frozen pipeline = FROZEN1 / SEG, shipped pipeline = CAP / BASE: scaling one arm must move only that pipeline's table."""
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0, f_err=0.0, plates=3)
    fetch = tmp_path / "fetch"
    _frozen_all_arm(fetch / "root", rp, scale={"CAP": 1.10, "BASE": 1.10})
    _frozen_all_arm(fetch / "root_m", rp, scale={"CAP": 1.10, "BASE": 1.10})
    res = D.run_scoring(tmp_path, tmp_path / "o", fetch, _scans_root(tmp_path, sp), tmp_path / "log.md", "t", 100, 1, NO_A3, None, ip, sp, None, None)
    assert res["tables"][("frozen", "automatic")]["P1"]["ci"]["est"] == pytest.approx(0.0, abs=1e-3)
    assert res["tables"][("shipped", "automatic")]["P1"]["ci"]["est"] == pytest.approx(10.0, abs=1e-3)
    assert res["tables"][("shipped", "masks-first")]["P1"]["ci"]["est"] == pytest.approx(10.0, abs=1e-3)


def test_a3_label_and_primary_row_in_the_summary(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, plates=2)
    fetch = tmp_path / "fetch"
    _frozen_all_arm(fetch / "root", rp)
    _frozen_all_arm(fetch / "root_m", rp)
    root = _scans_root(tmp_path, sp)
    a3 = {"registered": True, "primary": "masks-first", "primary_order": "masks-first", "primary_pipeline": "CAP", "family": "shipped", "mode": "guided", "message": "ok"}
    D.run_scoring(tmp_path, tmp_path / "o", fetch, root, tmp_path / "log.md", "t", 100, 1, a3, None, ip, sp, None, None)
    md = (tmp_path / "o" / "SUMMARY.md").read_text()
    assert "primary pipeline = CAP" in md and "primary order = masks-first" in md
    assert "| shipped (CAP / BASE) | masks-first | **PRIMARY** |" in md and "| frozen (FROZEN1 / SEG) | masks-first | descriptive |" in md
    assert "| shipped (CAP / BASE) | automatic | sensitivity (A3) |" in md and "| frozen (FROZEN1 / SEG) | automatic | descriptive |" in md          # A3 point 2: the primary pipeline in the other order is the registered sensitivity analysis
    a3_fz = {**a3, "primary_pipeline": "FROZEN1", "family": "frozen", "mode": "guided"}                                                                  # the registered A3: frozen pipeline, masks first
    D.run_scoring(tmp_path, tmp_path / "o3", fetch, root, tmp_path / "log.md", "t", 100, 1, a3_fz, None, ip, sp, None, None)
    md3 = (tmp_path / "o3" / "SUMMARY.md").read_text()
    assert "| frozen (FROZEN1 / SEG) | masks-first | **PRIMARY** |" in md3 and "| frozen (FROZEN1 / SEG) | automatic | sensitivity (A3) |" in md3
    assert "| shipped (CAP / BASE) | masks-first | descriptive |" in md3 and "| shipped (CAP / BASE) | automatic | descriptive |" in md3 and "registered sensitivity analysis" in md3
    a3_free = {**a3, "primary_pipeline": "SEG", "family": "frozen", "mode": "free"}
    D.run_scoring(tmp_path, tmp_path / "o2", fetch, root, tmp_path / "log.md", "t", 100, 1, a3_free, None, ip, sp, None, None)
    md2 = (tmp_path / "o2" / "SUMMARY.md").read_text()
    assert "read on the **free** scans" in md2 and "MODE SWAP" in md2 and "| frozen (FROZEN1 / SEG) | masks-first | **PRIMARY** |" in md2


# ------------------------------------------------------------------------------------------------------------ rehearsal comparison, remote collector, projection

@pytest.mark.skipif(not (REAL_AUTO / "runs" / "FROZEN1" / "real" / f"{SCAN1}.json").exists(), reason="results/famm/real not present")
def test_reproduce_passes_on_the_committed_real_runs_and_fails_on_a_changed_one(tmp_path):
    fetch = tmp_path / "fetch"
    shutil.copytree(REAL_AUTO / "runs", fetch / "root" / "runs")
    shutil.copytree(REAL_M / "runs", fetch / "root_m" / "runs")
    fr, fm = REPO / "results" / "frozen" / "real" / "real_table.json", REPO / "results" / "famm" / "real" / "famm_real.json"
    res = D.reproduce(fetch, fr, fm)
    assert res["pass"] and set(res["combos"]) == {"frozen / automatic", "frozen / masks-first", "shipped / automatic", "shipped / masks-first"}
    assert all(o["n"] == 4 for o in res["combos"].values())
    assert res["combos"]["frozen / automatic"]["max_abs_dvol_ml"] == pytest.approx(0.0, abs=1e-9)
    rk = res["reference_kcal"]                                                                            # the explicit-level reference agrees with the sealed table for kiwi and sweet potato
    assert len(rk) in (0, 2) and all(abs(r["diff"]) < 1e-9 and r["exact_local_row"] for r in rk)
    f = fetch / "root" / "runs" / "FROZEN1" / "real" / f"{SCAN2}.json"
    j = json.loads(f.read_text())
    j["items"][0]["volume_pipeline_ml"] += 0.5
    f.write_text(json.dumps(j))
    bad = D.reproduce(fetch, fr, fm)
    assert not bad["pass"] and not bad["combos"]["frozen / automatic"]["pass"] and bad["combos"]["shipped / automatic"]["pass"]
    assert "FAIL" in D.reproduce_md(bad)


def test_remote_collect_and_stage_status(tmp_path):
    root, m = tmp_path / "s" / "root", tmp_path / "s" / "root_m"
    (root / "lists").mkdir(parents=True)
    (root / "lists" / "G00.txt").write_text(f"real\t{tmp_path}/scans/scanA\nreal\t{tmp_path}/scans/scanB\n")
    (root / "lists" / "F00.txt").write_text(f"real\t{tmp_path}/scans/scanF\n")
    for sub in ("prep/G00/scanA/crops.npz", "names8b/G00/scanA.json", "dump/G00/scanA.npz", "a/G00/scanA/pass_a.json", "bundle/G00/sam/scanA/meta.json", "a5/G00/names.json"):
        p = root / sub
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"scanA": {"1": "kiwi"}}) if sub.endswith("names.json") else "{}")
    for arm in ("FROZEN1", "CAP"):
        _run_json(root, "scanA", {"status": "ok", "items": []}, arm=arm)
        _run_json(m, "scanA", {"status": "ok", "items": []}, arm=arm)
        (root / "runs" / arm / "real" / "scanA.masks").mkdir()
        (root / "runs" / arm / "real" / "scanA.masks" / "instances.json").write_text("{}")
    (root / "runs" / "FROZEN1" / "real" / "scanA.lift.npz").write_bytes(b"1234")
    (root / "names8b" / "G00" / "scanA.json").write_text(json.dumps({"names": ["kiwi"], "items": [], "seconds": 4.2}))
    _run_json(root, "scanF", {"error": "boom"}, arm="SEG")                                                # a free scan: arms SEG / BASE
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "rs_gpu-77.out").write_text("NVIDIA H200, 143771 MiB\nstage a: namer started at +200s\ndump G00 scanA 131s 14 prompts\n")
    (logs / "rs_run-78_0.out").write_text("run FROZEN1 G00 scanA ok 225.1s items 2 names 2\nrun CAP G00 scanA ok 130.0s items 2 names 2\nrun-M FROZEN1 G00 scanA ok 140.0s items 2 refine refine\n"
                                          "lift-a G00 scanA 2 items 124.6s\n")
    out = tmp_path / "fetch"
    RM.collect(root, m, out, logs, ["77", "78"], ["G00", "F00"])
    st = json.loads((out / "stage_status.json").read_text())
    assert st["scanA"]["first_missing_frozen"] is None and st["scanA"]["first_missing_shipped"] is None and st["scanA"]["frozen"]["masks"] and st["scanA"]["shipped"]["run_m"]
    assert st["scanB"]["first_missing_frozen"] == "prep" and st["scanB"]["first_missing_shipped"] == "prep"
    assert st["scanF"]["frozen"]["arm"] == "SEG" and st["scanF"]["shipped"]["arm"] == "BASE" and st["scanF"]["frozen"]["run_status"] == "error" and not st["scanF"]["shipped"]["run"]
    assert (out / "DONE").exists() and (out / "root" / "runs" / "FROZEN1" / "real" / "scanA.json").exists() and not list((out / "root").rglob("*.npz"))
    times = list(csv.DictReader((out / "stage_times.csv").open()))
    assert {(t["stage"], t["arm"], t["scan"], t["seconds"]) for t in times} == {("dump", "", "scanA", "131.0"), ("run", "FROZEN1", "scanA", "225.1"), ("run", "CAP", "scanA", "130.0"),
                                                                              ("run-M", "FROZEN1", "scanA", "140.0"), ("lift-a", "", "scanA", "124.6"), ("names8b", "", "scanA", "4.2")}
    assert "H200" in (out / "gpu_markers.txt").read_text()
    cr = D.cost_report(out, {"units": [{"folder": "scanA", "frames": 292}]})                               # the cost report keeps the arms apart
    assert cr["stages"]["run FROZEN1"]["seconds_per_frame"] == pytest.approx(225.1 / 292, abs=1e-3) and "run CAP" in cr["stages"]


# ------------------------------------------------------------------------------------------------------------ frame handling (track MAIN/realsub)

def test_a3_gate_reads_the_optional_frame_handling_clause(tmp_path):
    base = A3_OK.format(pipe="FROZEN1", order="automatic")
    p = tmp_path / "prereg.md"
    for line, want in (("", None), ("**Frame handling:** N = 128 frames per scan, evenly in time", 128), ("**Frame handling:** N = all", "all"), ("Frame handling: N = 96", 96)):
        p.write_text(base.replace("**Primary order:** automatic", "**Primary order:** automatic\n\n" + line))
        g = D.a3_gate(p)
        assert g["registered"] and g["frame_n"] == want and (want is None or str(want) in g["message"])
    twice = base.replace("**Primary order:** automatic", "**Primary order:** automatic\n\n**Frame handling:** N = 128\n\nFrame handling: N = 128")
    p.write_text(twice)
    assert D.a3_gate(p)["registered"] and D.a3_gate(p)["frame_n"] == 128                                    # the same value twice is one choice
    p.write_text(base.replace("**Primary order:** automatic", "**Primary order:** automatic\n\n**Frame handling:** N = 128\n\n**Frame handling:** N = 96"))
    g = D.a3_gate(p)
    assert not g["registered"] and "several different" in g["message"]                                       # two alternatives left in: refused like the pipeline lines
    assert D.a3_gate(REPO / "docs" / "REAL_SESSION_A3_DRAFTS.md")["frame_n"] is None                         # the drafts are not registered


def test_frame_handling_auto_explicit_conflict_and_the_allframe_check():
    none = {"registered": False}
    reg = {"registered": True, "frame_n": 128}
    regall = {"registered": True, "frame_n": "all"}
    noclause = {"registered": True, "frame_n": None}
    assert D.frame_handling(none)["n"] is None and D.frame_handling(noclause)["n"] is None and "all frames" in D.frame_handling(noclause)["message"]
    assert D.frame_handling(reg)["n"] == 128 and D.frame_handling(reg)["source"] == "A3" and D.frame_handling(regall)["n"] is None
    assert D.frame_handling(reg, "128")["ok"] and D.frame_handling(none, "96")["n"] == 96 and D.frame_handling(none, "all")["n"] is None
    for bad in ("96", "all"):
        r = D.frame_handling(reg, bad)
        assert not r["ok"] and "conflicts with the registered amendment A3" in r["message"]
    assert not D.frame_handling(regall, "128")["ok"]
    assert D.frame_handling(reg, "all", check_run=True)["ok"] and D.frame_handling(reg, "all", check_run=True)["n"] is None               # the all-frame check of the first plate
    assert D.frame_handling(reg, "96", rehearsal=True)["ok"] and D.frame_handling(reg, "96", rehearsal=True)["n"] == 96
    for bad in ("1", "0", "-5", "many", ""):
        assert not D.frame_handling(none, bad)["ok"]


def test_frame_n_command_writes_the_value_and_refuses_a_conflict(tmp_path):
    p = tmp_path / "prereg.md"
    p.write_text(A3_OK.format(pipe="CAP", order="masks-first").replace("**Primary order:**", "**Frame handling:** N = 96\n\n**Primary order:**"))
    env = tmp_path / "frame_n.env"
    assert D.main(["frame-n", "--prereg", str(p), "--out", str(env)]) == 0 and env.read_text() == "FRAME_N=96\n"
    assert D.main(["frame-n", "--prereg", str(p), "--subsample", "128", "--out", str(env)]) == D.EXIT_A3
    assert D.main(["frame-n", "--prereg", str(p), "--subsample", "all", "--check-run", "--out", str(env)]) == 0 and env.read_text() == "FRAME_N=all\n"
    assert D.main(["frame-n", "--prereg", str(tmp_path / "missing.md"), "--out", str(env)]) == 0 and env.read_text() == "FRAME_N=all\n"


def test_plan_only_plates_and_the_per_scan_log_shows_kept_frames(tmp_path):
    root = tmp_path / "scans"
    validated = {"scans": []}
    for k, (name, mode, plate) in enumerate([("a1", "guided", "P01"), ("a2", "guided", "P01"), ("b1", "guided", "P02"), ("c1", "free", "p01")]):
        _fake_scan(root, name, 2)
        (root / name / "meta.json").write_text(json.dumps({"savedFrames": 100 + k}))
        validated["scans"].append(_vs(name, mode, plate))
    plan = D.plan_session(validated, root, "t", "/r/s", gpu_shards=2, only_plates=["P01"])
    assert sorted(u["folder"] for u in plan["units"]) == ["a1", "a2", "c1"] and plan["skipped"] == []                # the other plates are neither planned nor listed as skipped
    assert D.plan_session(validated, root, "t", "/r/s", gpu_shards=2)["n_scans"] == 4
    # per-scan log: `frames` stays the full scan, `frames_used` is what the pipeline ran on (only with a derived root)
    full, derived, fetch = tmp_path / "full", tmp_path / "derived", tmp_path / "fetch"
    for d, saved in ((full, 900), (derived, 128)):
        (d / "x1").mkdir(parents=True)
        (d / "x1" / "meta.json").write_text(json.dumps({"savedFrames": saved, "guideMode": "guided"}))
    (fetch / "root" / "runs").mkdir(parents=True)
    (fetch / "root_m" / "runs").mkdir(parents=True)
    v = {"scans": [{"scan_folder": "x1", "plate_id": "P01", "mode": "guided", "stop_reason": "covered", "valid": True, "invalid_reasons": [], "saved_frames": 900}]}
    rows, _, _ = D.scan_log(v, full, fetch, None, "frozen", derived)
    assert rows[0]["frames"] == 900 and rows[0]["frames_used"] == 128
    assert "900 (kept 128)" in D.scan_log_md(rows, "frozen")
    rows0, _, _ = D.scan_log(v, full, fetch, None, "frozen")
    assert "frames_used" not in rows0[0] and "(kept" not in D.scan_log_md(rows0, "frozen")                      # without subsampling the log is as before


def test_collector_reads_the_logs_of_both_job_prefixes_and_nothing_else(tmp_path):
    """The frame-subsampling measurement (track MAIN/realsub) runs the same chain under the job prefix rsub_ (rs_chain.sh JOB_PREFIX): its stage times and GPU markers are collected like those of rs_."""
    root, m = tmp_path / "s" / "root", tmp_path / "s" / "root_m"
    (root / "lists").mkdir(parents=True)
    (root / "lists" / "G00.txt").write_text(f"real\t{tmp_path}/scans/scanA\n")
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "rsub_gpu_a-77.out").write_text("NVIDIA H200, 143771 MiB\ndump G00 scanA 131s 14 prompts\n")
    (logs / "rsub_run-78_0.out").write_text("run FROZEN1 G00 scanA ok 225.1s items 2 names 2\n")
    (logs / "rs_gpu_a-79.out").write_text("NVIDIA H100 80GB HBM3, 81559 MiB\ndump G00 scanA 140s 14 prompts\n")
    (logs / "other-77.out").write_text("dump G00 scanA 999s 14 prompts\n")                                  # a log of the same job id under a foreign name is not read
    rows = RM.stage_times(logs, ["77", "78", "79"])
    assert sorted((r["stage"], r["seconds"], r["log"]) for r in rows) == [("dump", 131.0, "rsub_gpu_a-77.out"), ("dump", 140.0, "rs_gpu_a-79.out"), ("run", 225.1, "rsub_run-78_0.out")]
    mk = RM.gpu_markers(logs, ["77", "78", "79"])
    assert any("rsub_gpu_a-77.out: NVIDIA H200" in x for x in mk) and any("rs_gpu_a-79.out: NVIDIA H100" in x for x in mk) and not any("other" in x for x in mk)


def test_fit_cost_reads_per_frame_and_fixed_costs_from_a_collected_chain(tmp_path):
    fetch = tmp_path / "fetch"
    fetch.mkdir()
    rows = [("prep", "", "G00", "scanA", 100.0, "rs_cpu-1_0.out"), ("dump", "", "G00", "scanA", 200.0, "rs_gpu_a-77.out"), ("names8b", "", "G00", "scanA", 6.0, "names8b/G00/scanA.json"),
            ("lift-a", "", "G00", "scanA", 150.0, "rs_cpu-2_0.out"), ("dumpb", "", "G00", "scanA", 30.0, "rs_gpu_b-78.out"), ("run", "FROZEN1", "G00", "scanA", 250.0, "rs_cpu-3_0.out"),
            ("run", "CAP", "G00", "scanA", 100.0, "rs_cpu-3_0.out"), ("run-M", "FROZEN1", "G00", "scanA", 200.0, "rs_cpu-4_0.out"), ("run-M", "CAP", "G00", "scanA", 90.0, "rs_cpu-4_0.out")]
    with (fetch / "stage_times.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stage", "arm", "cap", "scan", "seconds", "log"])
        w.writerows(rows)
    gpu = "billing=240,cpu=6,gres/gpu:h200=1,gres/gpu=1,mem=80G,node=1"
    (fetch / "accounting.psv").write_text(f"77|rs_gpu_a|gpu_h200|{gpu}|400|00:00:00||COMPLETED|0:0|s|e|n1\n78|rs_gpu_b|gpu_h200|{gpu}|500|00:00:00||COMPLETED|0:0|s|e|n1\n"
                                          f"79|rs_kfb|gpu_h200|{gpu}|120|00:00:00||COMPLETED|0:0|s|e|n1\n")
    plan = {"units": [{"folder": "scanA", "frames": 100}], "total_frames": 100, "session_id": "t"}
    c = D.fit_cost(fetch, plan)
    assert c["prep"] == 1.0 and c["dump_a"] == 2.0 and c["lift_a"] == 1.5 and c["dump_b"] == 0.3 and c["run"] == 2.5 and c["run_shipped"] == 1.0 and c["run_m"] == 2.0 and c["run_shipped_m"] == 0.9
    assert c["namer_per_scan_s"] == 6.0 and c["gpu_a_fixed_s"] == pytest.approx(400 - 200 - 6) and c["gpu_b_fixed_s"] == pytest.approx(500 - 30) and c["kfb_s"] == 120.0
    assert "h200" in c["source"] and set(D.DEFAULT_COST) <= set(c)
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    assert D.main(["cost-fit", "--fetch", str(fetch), "--plan", str(tmp_path / "plan.json"), "--out", str(tmp_path / "cost_model.json")]) == 0
    assert json.loads((tmp_path / "cost_model.json").read_text())["dump_a"] == 2.0


def test_remote_needs_says_when_a_gpu_stage_has_work(tmp_path):
    root, m = tmp_path / "s" / "root", tmp_path / "s" / "root_m"
    (root / "lists").mkdir(parents=True)
    (root / "lists" / "G00.txt").write_text(f"real\t{tmp_path}/scans/scanA\n")
    assert RM.needs(root, m, ["G00"], "names8b")[0] is False and RM.needs(root, m, ["G00"], "a5")[0] is False        # nothing prepared yet: no crops, no bundle
    (root / "prep" / "G00" / "scanA").mkdir(parents=True)
    (root / "prep" / "G00" / "scanA" / "crops.npz").write_bytes(b"")
    assert RM.needs(root, m, ["G00"], "names8b")[0] is True
    (root / "dump" / "G00").mkdir(parents=True)
    (root / "dump" / "G00" / "scanA.npz").write_bytes(b"")
    assert RM.needs(root, m, ["G00"], "names8b")[0] is False                                                       # the dump exists: the namer has nothing to do
    (root / "bundle" / "G00" / "sam" / "scanA").mkdir(parents=True)
    (root / "bundle" / "G00" / "sam" / "scanA" / "meta.json").write_text("{}")
    assert RM.needs(root, m, ["G00"], "a5")[0] is True
    (root / "a5" / "G00").mkdir(parents=True)
    (root / "a5" / "G00" / "names.json").write_text(json.dumps({"scanA": {"1": "kiwi"}}))
    assert RM.needs(root, m, ["G00"], "a5")[0] is False
    item = {"name": "okra", "mass_g": 50.0, "nutrition_provenance": {"kind": "generic"}}
    _run_json(root, "scanA", {"status": "ok", "items": [item]}, arm="FROZEN1")
    assert RM.needs(root, m, ["G00"], "price")[0] is True
    _run_json(root, "scanA", {"status": "ok", "items": [dict(item, nutrition_provenance={"kind": "llm_ingredients"})]}, arm="FROZEN1")
    assert RM.needs(root, m, ["G00"], "price")[0] is False
    _run_json(m, "scanA", {"status": "ok", "items": [item]}, arm="CAP")
    assert RM.needs(root, m, ["G00"], "price")[0] is True                                                         # either root, either pipeline
    assert RM.main(["needs", "--root", str(root), "--m-root", str(m), "--caps", "G00", "--what", "price"]) == 0
    _run_json(m, "scanA", {"status": "ok", "items": []}, arm="CAP")
    assert RM.main(["needs", "--root", str(root), "--m-root", str(m), "--caps", "G00", "--what", "price"]) == 10


def test_projection_scales_with_frames_and_concurrency():
    c = D.DEFAULT_COST
    p12 = D.project(c, gpu_jobs=12)
    p1 = D.project(c, gpu_jobs=1)
    assert p12["inputs"]["frames_total"] == 41 * 1125 + 15 * 450
    assert p12["total_hours"] < p1["total_hours"] and p12["gpu_hours"] == pytest.approx(p1["gpu_hours"], rel=0.5)
    assert D.project(c, gpu_jobs=12, queue_wait_s=1800)["total_hours"] == pytest.approx(D.project(c, gpu_jobs=12, queue_wait_s=0.0)["total_hours"] + 6 * 0.5, abs=1e-6)
    # a fixed part per stage (fitted from the scale test) lowers the time of a long scan against a proportional model
    prop = D.project(c, gpu_jobs=12, queue_wait_s=0.0)["seconds"]["run"]
    fixed = D.project({**c, "run": c["run"] / 4, "run_fixed_s": 3 * c["run"] * 292 / 4 * 1.0}, gpu_jobs=12, queue_wait_s=0.0)["seconds"]["run"]
    assert fixed < prop and D.stage_s({**c, "run_fixed_s": 100.0}, "run", 10) == pytest.approx(100.0 + 10 * c["run"])


def test_scaletest_builds_a_repeated_scan_and_a_matching_dump(tmp_path):
    import numpy as np
    from eval import realsession_scaletest as ST
    from foodscan.sam_replay import ReplayBackend, save_dump
    scan = tmp_path / "scan"
    for sub, ext in (("rgb", "jpg"), ("depth", "f32"), ("conf", "u8")):
        (scan / sub).mkdir(parents=True)
        for i in range(3):
            (scan / sub / f"{i:06d}.{ext}").write_bytes(bytes([i]) * 8)
    (scan / "frames.jsonl").write_text("".join(json.dumps({"timestamp": 100.0 + i / 15.0, "n": i}) + "\n" for i in range(3)))
    (scan / "meta.json").write_text(json.dumps({"savedFrames": 3}))
    frames = [{"food": (np.ones((1, 4, 4), bool) * (i % 2 == 0), np.array([0.9 - 0.1 * i], np.float32)), "plate": (np.zeros((0, 4, 4), bool), np.zeros(0, np.float32))} for i in range(3)]
    save_dump(tmp_path / "d.npz", ["food", "plate"], frames)
    (tmp_path / "n.json").write_text(json.dumps({"names": ["kiwi"], "items": []}))
    sd = ST.build(scan, tmp_path / "d.npz", tmp_path / "n.json", tmp_path / "out", 4)
    assert len(list((sd / "rgb").glob("*.jpg"))) == 12 and (sd / "rgb" / "000007.jpg").read_bytes() == bytes([1]) * 8        # frame 7 = original frame 1
    fl = [json.loads(x) for x in (sd / "frames.jsonl").read_text().splitlines()]
    assert len(fl) == 12 and [f["n"] for f in fl[:6]] == [0, 1, 2, 0, 1, 2] and all(fl[i]["timestamp"] < fl[i + 1]["timestamp"] for i in range(11))
    assert json.loads((sd / "meta.json").read_text())["savedFrames"] == 12
    rb = ReplayBackend(tmp_path / "out" / "dump" / "RS" / f"{sd.name}.npz")
    assert len(rb.idx["frames"]) == 12
    for i in (0, 5, 11):
        st = rb.set_image(type("I", (), {"height": 4, "width": 4})()) if False else i
        m, s = rb.detect(st, "food")
        assert m.shape == (1, 4, 4) and bool(m.all()) == (i % 3 % 2 == 0) and s[0] == pytest.approx(0.9 - 0.1 * (i % 3), abs=1e-6)
    assert (tmp_path / "out" / "lists" / "RS.txt").read_text().startswith("real\t") and (tmp_path / "out" / "names8b" / "RS" / f"{sd.name}.json").exists()


def test_the_kcal_cache_merge_of_rs_gpu_completes_the_masks_first_cache_with_the_automatic_answers(tmp_path):
    """The inline python of rs_gpu.sbatch (mode kfb): the masks-first root asks only for names the automatic root's cache does not hold; for a name in both the automatic answer stands."""
    import subprocess
    text = (REPO / "scripts" / "bouchet" / "rs_gpu.sbatch").read_text()
    code = text.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    a, m = tmp_path / "auto" / "kcal_cache.json", tmp_path / "m" / "kcal_cache.json"
    a.parent.mkdir()
    a.write_text(json.dumps({"prompt_version": "v3", "entries": {"okra": {"kcal": 33}, "kiwi": {"kcal": 61}}}))
    m.parent.mkdir()
    m.write_text(json.dumps({"prompt_version": "v3", "entries": {"okra": {"kcal": 99}, "leek": {"kcal": 31}}}))
    p = subprocess.run([sys.executable, "-c", code, str(a), str(m)], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    merged = json.loads(m.read_text())
    assert merged["entries"] == {"kiwi": {"kcal": 61}, "leek": {"kcal": 31}, "okra": {"kcal": 33}} and merged["prompt_version"] == "v3"
    assert "3 entries" in p.stdout
    m.unlink()                                                                                          # no masks-first cache yet: it becomes a copy of the automatic one
    assert subprocess.run([sys.executable, "-c", code, str(a), str(m)], capture_output=True, text=True).returncode == 0 and set(json.loads(m.read_text())["entries"]) == {"okra", "kiwi"}


def test_score_combo_with_parts_equals_realsession_bands_main(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=2.0, f_err=5.0, plates=12)
    fetch = tmp_path / "fetch" / "root"
    _frozen_all_arm(fetch, rp)
    plates = sorted(R.validate_session(ip, sp)["summary"]["plate_kinds"])
    parts = tmp_path / "parts.csv"
    parts.write_text("plate_id,part\n" + "".join(f"{p},1\n" for p in plates))
    session = R.validate_session(ip, sp)
    log = _log(tmp_path, [f"2026-12-05 x {D2} NO", f"2026-12-06 y {D1}"])
    D.score_combo(session, fetch, "FROZEN1", "SEG", "guided", B.read_parts(parts, session["summary"]["plate_kinds"]), log, "lbl", 200, 3, tmp_path / "mine")
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(fetch), "--arm-guided", "FROZEN1", "--arm-free", "SEG", "--out", str(tmp_path / "bands"), "--label", "lbl",
                   "--boot", "200", "--seed", "3", "--parts", str(parts), "--coordination", str(log)]) == 0
    assert (tmp_path / "mine" / "tables.json").read_text() == (tmp_path / "bands" / "tables.json").read_text()
    assert (tmp_path / "mine" / "tables.md").read_text() == (tmp_path / "bands" / "tables.md").read_text()
    assert "Two-part design" in (tmp_path / "mine" / "tables.md").read_text()


def test_plan_memory_follows_the_longest_scan(tmp_path):
    root = tmp_path / "scans"
    for name, fr in (("short", 292), ("long", 1350)):
        _fake_scan(root, name, 2)
        (root / name / "meta.json").write_text(json.dumps({"savedFrames": fr}))
    one = D.plan_session({"scans": [_vs("short", "guided", "P01")]}, root, "t", "/r/s")
    two = D.plan_session({"scans": [_vs("short", "guided", "P01"), _vs("long", "guided", "P02")]}, root, "t", "/r/s")
    assert one["limits"]["CPU_MEM"] == "32G"                                                             # a rehearsal-sized scan: the default
    gb = int(two["limits"]["CPU_MEM"][:-1])
    assert gb >= 1350 * 0.0226 + 4 and gb > 40                                                           # measured 22.6 MB per frame for the whole cell, with a safety factor
    D.write_plan(two, tmp_path / "o")
    assert dict(ln.split("=", 1) for ln in (tmp_path / "o" / "plan.env").read_text().splitlines())["CPU_MEM"] == two["limits"]["CPU_MEM"]


def test_rehearsal_report_script_writes_the_cost_tables_and_the_fitted_model(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("rehearsal_report", REPO / "scripts" / "real_session" / "rehearsal_report.py")
    rr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rr)
    fetch = tmp_path / "fetch"
    fetch.mkdir()
    rows = [("prep", "", "G00", "scanA", 100.0, "rs_cpu-1_0.out"), ("dump", "", "G00", "scanA", 200.0, "rs_gpu_a-77.out"), ("run", "FROZEN1", "G00", "scanA", 250.0, "rs_cpu-3_0.out"),
            ("run", "CAP", "G00", "scanA", 100.0, "rs_cpu-3_0.out"), ("dumpb", "", "G00", "scanA", 30.0, "rs_gpu_b-78.out")]
    with (fetch / "stage_times.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stage", "arm", "cap", "scan", "seconds", "log"])
        w.writerows(rows)
    gpu = "billing=240,cpu=6,gres/gpu:h200=1,gres/gpu=1,mem=80G,node=1"
    (fetch / "accounting.psv").write_text(f"77|rs_gpu_a|gpu_h200|{gpu}|400|00:00:00||COMPLETED|0:0|s|e|n1\n77.batch|batch||{gpu}|400|00:00:00|1000K|COMPLETED|0:0|s|e|n1\n")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"units": [{"folder": "scanA", "frames": 100, "mode": "guided"}], "total_frames": 100, "session_id": "t"}))
    (tmp_path / "queue.psv").write_text("77|rs_gpu_a|gpu_h200|2026-12-04T14:10:11|2026-12-04T14:12:22|2026-12-04T14:16:28|246\n")
    scale = tmp_path / "RESULT.log"
    scale.write_text("".join(f'2026-12-04T15:00:00-05:00 job {j} k={k} arm=CAP src=s {{"seconds_wall": {c + 20}, "peak_rss_mb": {m}, "rc": 0, "line": "run CAP RS s_x{k} ok {c}s items 2 names 2", "stderr_tail": ""}}\n'
                             for j, (k, c, m) in enumerate(((1, 280.0, 3000), (2, 380.0, 5000), (4, 580.0, 9000)))))
    full = tmp_path / "FULL.log"
    full.write_text("".join(f'2026-12-04T15:00:00-05:00 job {j} k={k} stage=prep {{"args": "x", "seconds_wall": {s}, "peak_rss_mb": 1000.0, "rc": 0}}\n' for j, (k, s) in enumerate(((1, 170.0), (2, 210.0), (4, 250.0)))))
    out = tmp_path / "out"
    assert rr.main(["--fetch", str(fetch), "--plan", str(plan), "--queue", str(tmp_path / "queue.psv"), "--scale", str(scale), "--full", str(full), "--out", str(out),
                    "--cost-model-out", str(tmp_path / "cost_model.json")]) == 0
    md = (out / "COSTS.md").read_text()
    for h in ("## 1. Cost model", "## 2. Stage seconds", "## 3. Jobs of the chains", "## 4. Queue waits", "## 6. Scale test", "## 7. Projection"):
        assert h in md, h
    cm = json.loads((tmp_path / "cost_model.json").read_text())
    assert cm["prep_fixed_s"] == pytest.approx(150.0, abs=2.0) and cm["prep"] == pytest.approx(0.088, abs=0.004) and cm["queue_wait_s"] == 131.0 and cm["dump_a"] == 2.0
    assert D.project(cm, gpu_jobs=12)["seconds"]["prep"] == pytest.approx(150.0 + 0.088 * 1125, abs=10)         # the fixed part is used by the projection


def test_both_draft_texts_hold_the_same_frame_handling_clause_and_the_gate_reads_it(tmp_path):
    """Track MAIN/realsub: point 8 of A3 fixes the frames per scan; it is identical in Text 1 and Text 2 and, in a registered copy, exposes N to run_session.sh --subsample auto."""
    text = (REPO / "docs" / "REAL_SESSION_A3_DRAFTS.md").read_text()
    t1, t2 = text[text.index("# Text 1:"):text.index("# Text 2:")], text[text.index("# Text 2:"):]
    clause = lambda t: re.search(r"^8\. \*\*Frame handling\.\*\*.*$", t, re.M).group(0)                      # noqa: E731
    assert clause(t1) == clause(t2)
    m = re.search(r"Frame handling:?\*{0,2}\s*N\s*=\s*(\d+|all)", clause(t1))
    assert m and "Frame handling" in clause(t1)
    for n, order in ((1, "automatic"), (2, "masks-first")):
        sec = (t1 if n == 1 else t2)
        sec = sec[sec.index("### A3"):]
        out = [ln for ln in sec.splitlines() if not (ln.lstrip().startswith("* **P-") and "**P-CAP.**" not in ln)]
        body = "\n".join(out).replace("2026-12-DD", "2026-12-06")
        body = re.sub(r"`<<[^`]*>>`", "the verdict", body)
        body = body[:body.index("\n---")] if "\n---" in body else body
        p = tmp_path / f"prereg_{n}.md"
        p.write_text("## 8. Amendments\n\n" + body + "\n\n## 9. Reproduce\n")
        g = D.a3_gate(p)
        assert g["registered"] and g["frame_n"] == (m.group(1) if m.group(1) == "all" else int(m.group(1))), g["message"]
