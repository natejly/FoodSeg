"""eval.mf3cap and the mf3_* cluster scripts (MF3D EASY-single capture).  Synthetic fixtures only (tiny scan trees, pipeline/tests/mf3cap_fixtures.py); no cluster, no GPU, no real scene.

Covered: the generator arguments of T0 / T2 / T6 against their reference (the real ng2_worker.sbatch command text, confirmcap.render_args), row refusals, the stock check right after generation, the state
files (done / dead / attempts, plan-step), the stage records, reject, the QA aggregator (all three captures must pass), variants, finish, the lists / summary / FINAL_OK, `status`, the shell scripts
(`bash -n`, mf3_prep.sh, mf3_submit.sh with DRY=1) and the whole mf3_scene.sbatch / mf3_final.sbatch flow on a FAKE code tree (stub synth.batch, synth.qa_gate and sensor-variant builder; the real
mf3cap and confirmcap run).  NOT covered here: a real render, the real synth.qa_gate on a T6 scan, the real lidar_v3b variants, Slurm, the real ssh."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
PIPE = TESTS.parent
REPO = PIPE.parent
sys.path.insert(0, str(PIPE))
sys.path.insert(0, str(TESTS))

import mf3cap_fixtures as fx  # noqa: E402
from eval import confirmcap as cc  # noqa: E402
from eval import mf3cap as M  # noqa: E402

SIDS = ["s998000", "s998001", "s998002", "s998003"]
NEW_FILES = ["pipeline/eval/mf3cap.py", "pipeline/tests/test_mf3cap.py", "pipeline/tests/mf3cap_fixtures.py", "scripts/bouchet/mf3_scene.sbatch", "scripts/bouchet/mf3_final.sbatch",
             "scripts/bouchet/mf3_smoke.sbatch", "scripts/bouchet/mf3_prep.sh", "scripts/bouchet/mf3_deploy.sh", "scripts/bouchet/mf3_submit.sh"]
GATE_PASS = lambda scan, assets, out: {"scene": Path(scan).name, "status": "pass", "failed": [], "warned": ["H1_colour"]}      # noqa: E731
POSE_OK = lambda scan: {"ok": True, "problems": []}      # noqa: E731


def gate_failing(arm_dir: str, seed=None):
    def g(scan, assets, out):
        gt = json.loads((Path(scan) / "gt.json").read_text())
        bad = Path(scan).parent.parent.name == arm_dir and (seed is None or gt["provenance"]["seed"] == seed)
        return {"scene": Path(scan).name, "status": "fail" if bad else "pass", "failed": ["E2_near_plane"] if bad else [], "warned": []}
    return g


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "s" / "mf3d"
    fx.write_plan(r, SIDS)
    return r


def row_of(root, sid="s998000"):
    return M.load_row(Path(root) / "plan" / "rows.tsv", sid)


# ------------------------------------------------------------------------------------------------------------------------ arguments
def ng2_worker_tokens(row, attempt):
    """The `python -m synth.batch` command of scripts/bouchet/ng2_worker.sbatch gen_one with its shell variables filled in for a crowded plan scene (the real text of the sealed-era script)."""
    txt = (REPO / "scripts/bouchet/ng2_worker.sbatch").read_text()
    i = txt.index("python -m synth.batch")
    cmd = txt[i: txt.index(" > $LOGS", i)].replace("\\\n", " ")
    env = {"PLAN": os.path.dirname(row["assets"]), "set": row["set"], "GEN": os.path.dirname(row["stock_root"]) + "/gen", "id": str(int(row["sid"][1:])), "seed": str(int(row["seed"]) + 1000 * attempt),
           "COLL": row["collision"], "P": cc.P, "POOLDIR": os.path.dirname(row["rejects"]), "GAP": "0.1 0.4", "LAY": "--mesh-layout crowded --mesh-gap-mm 0.1 0.4", "RECIPE": row["recipe"]}
    cmd = re.sub(r"\$\{(\w+):\+([^}]*)\}", lambda m: m.group(2) if env.get(m.group(1)) else "", cmd)
    cmd = re.sub(r"\$\{(\w+)\}", lambda m: env[m.group(1)], cmd)
    cmd = re.sub(r"\$(\w+)", lambda m: env[m.group(1)], cmd)
    toks = shlex.split(cmd)
    assert toks[:3] == ["python", "-m", "synth.batch"]
    return toks[3:]


@pytest.mark.parametrize("attempt", [0, 1])
def test_t0_args_equal_the_ng2_worker_command(root, attempt):
    row = row_of(root)
    row = dict(row, rejects=f"{cc.S}/poolwide/v2/asset_rejects_v2.json")
    mine = M.command_args(row, "T0", attempt, root, "/code")
    ref = ng2_worker_tokens(row, attempt)
    assert mine == ref, [(a, b) for a, b in zip(mine, ref) if a != b]
    assert mine[mine.index("--seed") + 1] == str(999 + 1000 * attempt)
    assert "--open-index" not in mine and "--asset-pool" not in mine          # open foods are rows of the assets file, not the open-pool flags
    assert mine[mine.index("--recipe") + 1] == "v2:rot,traj" and "--keep-raw" in mine and "--no-amodal" in mine
    assert mine[mine.index("--root") + 1] == f"{root}/gen"


@pytest.mark.parametrize("arm", ["T2", "T6"])
@pytest.mark.parametrize("attempt", [0, 1])
@pytest.mark.parametrize("settle_only", [False, True])
def test_replay_args_equal_confirmcap_render_args(root, arm, attempt, settle_only):
    row = row_of(root)
    ref_row = dict(row, seed=str(999 + 1000 * attempt), stock_root=f"{root}/gen")
    ref = cc.render_args(ref_row, arm, root, "/code", M.BLENDER, settle_only=settle_only)
    mine = M.command_args(row, arm, attempt, root, "/code", settle_only=settle_only)
    assert mine == ref
    assert mine[mine.index("--lowring") + 1] == arm and mine[mine.index("--from-settled") + 1] == f"{root}/gen"
    assert mine[mine.index("--root") + 1] == f"{root}/{arm}" and mine[mine.index("--recipe") + 1] == "v2:rot,traj"
    assert mine[mine.index("--seed") + 1] == str(999 + 1000 * attempt) and "--keep-raw" in mine and "--no-amodal" in mine and ("--settle-only" in mine) == settle_only


def test_replay_stock_root_is_always_the_out_dir_gen(root, tmp_path):
    """The smoke runs in ROOT/smoke with the real rows: the stock root of its replays is smoke/gen, not the row's."""
    sm = tmp_path / "other"
    a = M.command_args(row_of(root), "T6", 0, sm, "/code")
    assert a[a.index("--from-settled") + 1] == f"{sm}/gen" and a[a.index("--root") + 1] == f"{sm}/T6"


def test_cmd_cli_is_nul_separated(root, capsys):
    rc = M.main(["cmd", "--row", str(root / "plan" / "rows.tsv"), "--sid", "s998001", "--arm", "T6", "--attempt", "1", "--out", str(root), "--code", "/c", "--settle-only"])
    out = capsys.readouterr().out
    assert rc == 0 and out.endswith("\0")
    args = out.split("\0")[:-1]
    assert args == M.command_args(row_of(root, "s998001"), "T6", 1, root, "/c", settle_only=True)
    assert "--settle-only" in args and args[args.index("--seed") + 1] == "1999"


def test_row_parsing_follows_the_confirmcap_columns(root):
    row = row_of(root, "s998002")
    assert tuple(row) == cc.COLS and row["sid"] == "s998002" and row["pool"] == "mf3" and row["stock_root"] == f"{root}/gen" and row["assets"] == f"{root}/plan/assets_easy.jsonl"
    assert row["plan"] == f"{root}/plan/plan.json" and row["collision"] == f"{root}/collision" and row["seed"] == "999" and row["layout"] == "crowded" and row["gap"] == "0.1 0.4"
    assert row["recipe"] == "v2:rot,traj" and row["set"] == "easy"
    with pytest.raises(M.Refused):
        M.load_row(root / "plan" / "rows.tsv", "s998777")                   # no such row


def test_t0_settle_only_and_spp(root):
    with pytest.raises(M.Refused):
        M.command_args(row_of(root), "T0", 0, root, "/c", settle_only=True)
    a = M.command_args(row_of(root), "T0", 0, root, "/c", spp=8)
    assert a[a.index("--spp") + 1] == "8"


@pytest.mark.parametrize("col,val", [("recipe", "v2"), ("recipe", ""), ("layout", "sparse"), ("set", "val"), ("sid", "s997999"), ("sid", "s999000"), ("assets", "")])
def test_row_refusals(root, col, val, capsys):
    row = dict(row_of(root), **{col: val})
    with pytest.raises(M.Refused):
        M.check_row(row)
    lines = (root / "plan" / "rows.tsv").read_text().splitlines()
    cols = list(cc.COLS)
    f = lines[0].split("\t")
    f[cols.index(col)] = val
    bad = root / "bad.tsv"
    bad.write_text("\t".join(f) + "\n")
    rc = M.main(["cmd", "--row", str(bad), "--sid", f[0], "--arm", "T2", "--attempt", "0", "--out", str(root), "--code", "/c"])
    assert rc == 2 and "REFUSED" in capsys.readouterr().err


def test_sealed_confirm2_ids_are_refused():
    for s in ("s996000", "s997999", "s990000", "s998999x"):
        with pytest.raises(M.Refused):
            M.sid_ok(s)
    assert M.sid_ok("s998000") == "s998000" and M.sid_ok("s998999") == "s998999"


# ------------------------------------------------------------------------------------------------------------------------ the stock scene right after generation
def test_check_stock_pass_and_failures(root):
    fx.build_scene(root, "s998000", 999, arms=("T0",))
    assert M.check_stock(row_of(root), 0, root)["ok"]
    # zero items (the planned item was not placed): caught before any replay
    fx.build_scene(root, "s998001", 999, arms=("T0",), n_items=0)
    r = M.check_stock(row_of(root, "s998001"), 0, root)
    assert not r["ok"] and any("0 items" in p and "not placed" in p for p in r["problems"])
    # two items
    fx.build_scene(root, "s998002", 999, arms=("T0",), n_items=2)
    assert any("2 items" in p for p in M.check_stock(row_of(root, "s998002"), 0, root)["problems"])
    # scale, flags, physics, bowl, seed of the attempt, planned asset
    for kw, frag in ((dict(scale=1.03), "scales"), (dict(flags=["fx", "rot", "traj"]), "recipe flags"), (dict(physics="bullet (mpm failed)"), "physics"), (dict(kind="bowl"), "plate"),
                     (dict(asset="metafood3d_Pear_pear_1"), "planned")):
        fx.build_scene(root, "s998003", 999, arms=("T0",), **kw)
        r = M.check_stock(row_of(root, "s998003"), 0, root)
        assert not r["ok"] and any(frag in p for p in r["problems"]), (kw, r)
    fx.build_scene(root, "s998003", 999, arms=("T0",))
    assert any("seed" in p for p in M.check_stock(row_of(root, "s998003"), 1, root)["problems"])          # attempt 1 expects seed 1999
    # unplaced items recorded by the sampler
    sp = root / "gen" / "specs" / "s998003" / "spec.json"
    d = json.loads(sp.read_text())
    d["mesh_only"] = {"unplaced": ["x"]}
    sp.write_text(json.dumps(d))
    assert any("unplaced" in p for p in M.check_stock(row_of(root, "s998003"), 0, root)["problems"])
    assert not M.check_stock(row_of(root, "s998003"), 0, root, physics=False)["ok"]


def test_check_stock_missing_scan(root, capsys):
    assert not M.check_stock(row_of(root), 0, root)["ok"]
    assert M.main(["check-stock", "--sid", "s998000", "--attempt", "0", "--out", str(root)]) == 1
    assert capsys.readouterr().out.startswith("FAIL")


# ------------------------------------------------------------------------------------------------------------------------ state files
def test_plan_step_and_dead(root):
    sid = "s998000"
    assert M.plan_step(root, sid) == "run 0"
    M.begin(root, sid, 0, row_of(root), "j1")
    assert M.plan_step(root, sid) == "run 0"                      # an open attempt resumes
    M.begin(root, sid, 0, row_of(root), "j2")                      # idempotent
    assert M.read_attempt(root, sid, 0)["job"] == "j1" and M.read_attempt(root, sid, 0)["seed"] == 999
    with pytest.raises(M.Refused):
        M.mark_dead(root, sid)                                     # attempt 0 has not failed
    M.reject_attempt(root, sid, 0, "boom")
    assert M.plan_step(root, sid) == "run 1"
    M.begin(root, sid, 1, row_of(root), "j3")
    assert M.read_attempt(root, sid, 1)["seed"] == 1999
    M.reject_attempt(root, sid, 1, "boom again")
    assert M.plan_step(root, sid) == "dead"                        # two failed attempts, no marker yet
    d = M.mark_dead(root, sid)
    assert d["reason"] == "boom again" and [a["seed"] for a in d["attempts"]] == [999, 1999]
    assert M.plan_step(root, sid) == "dead" and M.scene_state(root, sid) == "dead"
    with pytest.raises(M.Refused):
        M.begin(root, sid, 0, row_of(root), "j4")                  # a failed attempt is never reopened


def test_done_marker_skips(root):
    sid = "s998001"
    M.write_json(M.done_file(root, sid), {"sid": sid, "attempt": 0})
    assert M.plan_step(root, sid) == "done" and M.scene_state(root, sid) == "done"


def test_record_stage_and_stage_ok(root):
    sid = "s998000"
    M.begin(root, sid, 0, row_of(root), "j")
    # a generation that exited 0 but left no scan (synth.batch exits 0 on a failed scene): the failure log gives the reason
    (root / "gen" / "failed").mkdir(parents=True)
    (root / "gen" / "failed" / f"{sid}.log").write_text("Traceback...\nRuntimeError: render exit 1\n")
    ok, why = M.record_stage(root, row_of(root), sid, 0, "gen", 0, 12.4, "node1", "RTX PRO 6000", "j")
    assert not ok and "RuntimeError: render exit 1" in why and not M.stage_ok(root, sid, 0, "gen")
    # zero items: rc 0, a scan, but the stock check fails
    fx.build_scene(root, sid, 999, arms=("T0",), n_items=0)
    ok, why = M.record_stage(root, row_of(root), sid, 0, "gen", 0, 300, "node1", "RTX PRO 6000", "j")
    assert not ok and "stock check" in why and "0 items" in why and not M.stage_ok(root, sid, 0, "gen")
    # a good stock scene
    fx.build_scene(root, sid, 999, arms=("T0",))
    assert M.record_stage(root, row_of(root), sid, 0, "gen", 0, 301, "node1", "RTX PRO 6000", "j") == (True, "")
    assert M.stage_ok(root, sid, 0, "gen")
    (root / "gen" / "scans" / sid / "gt.json").unlink()
    assert not M.stage_ok(root, sid, 0, "gen")                      # the scan is gone: redo
    # timeout of a replay: rc 124, no scan
    ok, why = M.record_stage(root, None, sid, 0, "T2", 124, 2700, "node1", "H100", "j")
    assert not ok and "exit 124" in why
    rt = M.read_render_times(root)
    assert [(t["stage"], t["secs"], t["host"], t["gpu"], t["attempt"], t["rc"]) for t in rt][-1] == ("T2", 2700.0, "node1", "H100", 0, 124)
    assert (root / "state" / "render_times.tsv").read_text().splitlines()[2] == f"{sid}\tgen\t301\tnode1\tRTX_PRO_6000\t0\t0"
    assert M.record_stage(root, None, sid, 0, "qa", 0, 5)[0] and not M.record_stage(root, None, sid, 0, "variants", 1, 5)[0]


# ------------------------------------------------------------------------------------------------------------------------ QA
def qa(root, sid="s998000", attempt=0, gate=GATE_PASS):
    return M.qa_scene(row_of(root, sid), root, attempt, gate_fn=gate, gt_pose_fn=POSE_OK)


def test_qa_all_three_pass(root):
    fx.build_scene(root, "s998000", 999)
    res = qa(root)
    assert res["ok"] and M.qa_summary_line(res) == "qa pass s998000"
    for lab in ("stock", "T2", "T6"):
        q = json.loads(M.qa_file(root, lab, "s998000").read_text())
        assert q["status"] == "pass" and q["failed"] == [] and q["recipe_flags"] == ["rot", "traj"] and q["attempt"] == 0 and q["seed"] == 999 and q["label"] == lab
        assert q["warned"] == ["gate:H1_colour"]                   # a warn-only gate passes and is recorded
        assert q["identity_tolerance"] == {"rel": 1e-12, "abs": 1e-12}
    assert set(json.loads(M.qa_file(root, "T2", "s998000").read_text())["checks"]) >= {"files", "pose_identity", "sensor_identity", "provenance", "shared_frames", "gt_pose", "recipe_flags", "gate"}
    assert set(json.loads(M.qa_file(root, "T6", "s998000").read_text())["checks"]) >= {"files", "sensor_identity", "provenance", "same_scene", "hemi_path", "gt_pose", "recipe_flags", "gate"}
    assert set(json.loads(M.qa_file(root, "stock", "s998000").read_text())["checks"]) >= {"files", "stock_gen", "gt_pose", "recipe_flags", "gate"}


def test_qa_t6_with_63_frames_fails(root):
    fx.build_scene(root, "s998000", 999, t6_frames=63)
    res = qa(root)
    assert not res["ok"] and res["records"]["stock"]["status"] == "pass" and res["records"]["T2"]["status"] == "pass"
    q = res["records"]["T6"]
    assert q["status"] == "fail" and "files" in q["failed"] and "hemi_path" in q["failed"] and any("63 frames, expected 64" in r for r in q["reasons"])
    assert "T6: " in M.qa_summary_line(res) and "stock" not in M.qa_summary_line(res)


def test_qa_t6_dropped_frames_fail(root):
    fx.build_scene(root, "s998000", 999, dropped=2)
    q = qa(root)["records"]["T6"]
    assert q["status"] == "fail" and "hemi_path" in q["failed"] and any("dropped" in r for r in q["reasons"])


def test_qa_t2_with_31_frames_fails(root):
    fx.build_scene(root, "s998000", 999, t2_frames=31)
    q = qa(root)["records"]["T2"]
    assert q["status"] == "fail" and "files" in q["failed"] and "pose_identity" in q["failed"]


def test_qa_gate_failure_names_the_gate_and_one_capture_fails_the_scene(root):
    fx.build_scene(root, "s998000", 999)
    res = qa(root, gate=gate_failing("T2"))
    assert not res["ok"] and res["records"]["T2"]["failed"] == ["gate:E2_near_plane"] and res["records"]["stock"]["status"] == "pass" and res["records"]["T6"]["status"] == "pass"
    res = qa(root, gate=gate_failing("T6"))
    assert not res["ok"] and res["records"]["T6"]["failed"] == ["gate:E2_near_plane"]
    res = qa(root, gate=gate_failing("gen"))
    assert not res["ok"] and res["records"]["stock"]["failed"] == ["gate:E2_near_plane"]


def test_qa_recipe_flags_and_seed(root):
    fx.build_scene(root, "s998000", 999, arms=("T0", "T6"))
    fx.build_scene(root, "s998000", 999, arms=("T2",), flags=["fx", "rot", "traj"])
    res = qa(root)
    q = res["records"]["T2"]
    assert not res["ok"] and "recipe_flags" in q["failed"] and q["recipe_flags"] == ["fx", "rot", "traj"] and "sensor_identity" in q["failed"]
    assert res["records"]["T6"]["status"] == "pass" and res["records"]["stock"]["status"] == "pass"
    # scans of another attempt (seed 1999) under the attempt-0 expectation
    fx.build_scene(root, "s998001", 1999)
    res = qa(root, "s998001", 0)
    assert all(r["status"] == "fail" and "seed" in r["failed"] for r in res["records"].values())
    assert qa(root, "s998001", 1)["ok"]


def test_qa_stock_zero_items_and_missing_captures(root):
    fx.build_scene(root, "s998000", 999, arms=("T0",), n_items=0)
    res = qa(root)
    assert not res["ok"] and "stock_gen" in res["records"]["stock"]["failed"]
    assert res["records"]["T2"]["status"] == "fail" and res["records"]["T2"]["failed"] == ["scan_present"] and res["records"]["T6"]["recipe_flags"] is None


def test_qa_cli_exit_codes(root, monkeypatch, capsys):
    monkeypatch.setattr(M, "run_gate", lambda scan, assets, out: {"status": "pass", "failed": [], "warned": []})
    monkeypatch.setattr(cc, "check_gt_pose", POSE_OK)
    fx.build_scene(root, "s998000", 999)
    assert M.main(["qa", "--sid", "s998000", "--attempt", "0", "--out", str(root)]) == 0
    out = capsys.readouterr().out
    assert "stock PASS" in out and "T2 PASS" in out and "T6 PASS" in out and out.strip().endswith("qa pass s998000")
    fx.build_scene(root, "s998001", 999, t6_frames=63)
    assert M.main(["qa", "--sid", "s998001", "--attempt", "0", "--out", str(root)]) == 1
    assert "T6 FAIL" in capsys.readouterr().out


def qa_cli(root, sid="s998000", *extra):
    return M.main(["qa", "--sid", sid, "--attempt", "0", "--out", str(root), *extra])


def test_qa_crash_is_exit_3_and_a_failed_gate_is_exit_1(root, monkeypatch, capsys):
    """An exception inside a check is a BUG (a systematic one would reject every scene): exit 3, record status `crash`, one stderr line naming the exception.  A failed gate is a verdict: exit 1."""
    gate_ok = lambda scan, assets, out: {"status": "pass", "failed": [], "warned": []}      # noqa: E731
    gate_bad = lambda scan, assets, out: {"status": "fail", "failed": ["E2_near_plane"], "warned": []}      # noqa: E731
    real_hemi = M.check_hemi_path
    monkeypatch.setattr(M, "run_gate", gate_ok)
    monkeypatch.setattr(cc, "check_gt_pose", POSE_OK)
    fx.build_scene(root, "s998000", 999)
    assert qa_cli(root) == 0
    capsys.readouterr()

    def crash(spec, n_expected=64):
        raise KeyError("rings")

    monkeypatch.setattr(M, "check_hemi_path", crash)                                           # a key missing from a real T6 record
    assert qa_cli(root) == 3
    cap = capsys.readouterr()
    assert "T6 CRASH: hemi_path" in cap.out and "stock PASS" in cap.out and "qa CRASHED s998000: T6/hemi_path" in cap.out
    assert cap.err.strip().splitlines()[-1] == "QA CRASHED s998000: T6/hemi_path: KeyError: 'rings'"
    q = json.loads(M.qa_file(root, "T6", "s998000").read_text())
    assert q["status"] == "crash" and q["crashed"] == ["hemi_path"] and q["failed"] == ["hemi_path"] and q["crash_errors"] == {"hemi_path": "KeyError: 'rings'"}
    assert q["checks"]["hemi_path"]["crashed"] is True and "trace" in q["checks"]["hemi_path"]
    ok, probs = M.finish_scene(root, "s998000", 0)                                              # a crash record is never a pass: the scene cannot be finished on it
    assert not ok and any("QA T6: crash" in p_ for p_ in probs)
    # a crash wins over a failed verdict in the same run (nothing may be rejected on a QA that did not complete)
    monkeypatch.setattr(M, "run_gate", gate_bad)
    assert qa_cli(root) == 3
    assert "T6/hemi_path" in capsys.readouterr().err
    # the same QA without the crash: the failed gate is exit 1, status fail, nothing crashed
    monkeypatch.setattr(M, "check_hemi_path", real_hemi)
    assert qa_cli(root) == 1
    cap = capsys.readouterr()
    assert "stock FAIL: gate:E2_near_plane" in cap.out and cap.err == ""
    for lab in ("stock", "T2", "T6"):
        q = json.loads(M.qa_file(root, lab, "s998000").read_text())
        assert q["status"] == "fail" and q["crashed"] == [] and q["failed"] == ["gate:E2_near_plane"]
    # an exception that escapes the checks (a missing file under qa/, an import error) would exit 1 like a verdict: it is exit 3 as well
    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(M, "qa_scene", boom)
    assert qa_cli(root) == 3
    assert capsys.readouterr().err.strip().splitlines()[-1] == "QA CRASHED s998000: RuntimeError: boom"


def test_qa_crashes_inside_the_gate_and_the_pose_gate_are_crashes_too(root):
    """synth.qa_gate.run_scene never raises (a crashing check becomes a FAIL `<fn>_crashed`) and confirmcap.check_gt_pose turns an exception into a failed check: both are crashes, not verdicts."""
    fx.build_scene(root, "s998000", 999)
    gate_cr = lambda scan, assets, out: {"status": "fail", "failed": ["check_x_crashed", "E2_near_plane"], "warned": [],      # noqa: E731
                                         "checks": {"check_x_crashed": {"status": "fail", "msg": "check crashed: KeyError: 'rim_w'"}, "E2_near_plane": {"status": "fail", "msg": "near plane"}}}
    res = qa(root, gate=gate_cr)
    assert res["crashed"] == ["stock/gate:check_x_crashed", "T2/gate:check_x_crashed", "T6/gate:check_x_crashed"] and not res["ok"]
    q = res["records"]["T6"]
    assert q["status"] == "crash" and q["crashed"] == ["gate:check_x_crashed"] and "gate:E2_near_plane" in q["failed"] and "KeyError: 'rim_w'" in q["crash_errors"]["gate:check_x_crashed"]
    assert "gate:check_x_crashed" in M.crash_line(res) and M.qa_summary_line(res).startswith("qa CRASHED s998000")
    res = qa(root, gate=gate_failing("T2"))                                                     # a plain failed gate: a verdict
    assert res["crashed"] == [] and res["records"]["T2"]["status"] == "fail" and res["records"]["T2"]["crashed"] == []
    pose_crash = lambda scan: {"ok": False, "problems": ["GT pose gate crashed: ImportError: cannot import name check_scan"]}      # noqa: E731
    res = M.qa_scene(row_of(root), root, 0, gate_fn=GATE_PASS, gt_pose_fn=pose_crash)
    assert res["crashed"] == ["stock/gt_pose", "T2/gt_pose", "T6/gt_pose"] and all(r["status"] == "crash" for r in res["records"].values())
    pose_bad = lambda scan: {"ok": False, "problems": ["GT pose gate: 0.5 m, 3 deg"]}      # noqa: E731
    res = M.qa_scene(row_of(root), root, 0, gate_fn=GATE_PASS, gt_pose_fn=pose_bad)             # a real pose verdict
    assert res["crashed"] == [] and all(r["status"] == "fail" and r["failed"] == ["gt_pose"] for r in res["records"].values())


def test_qa_arms_t0_checks_the_stock_scan_alone_with_the_same_gate(root, monkeypatch, capsys):
    """`qa --arms T0` right after generation: the stock checks and the SAME gate call as the full QA, record qa/stock/<sid>.json only; the full QA later runs everything and overwrites it."""
    gate_calls: list = []

    def gate(scan, assets, out):
        gate_calls.append((Path(scan).parent.parent.name, str(assets), str(out)))
        return {"status": "pass", "failed": [], "warned": ["H1_colour"]}

    monkeypatch.setattr(M, "run_gate", gate)
    monkeypatch.setattr(cc, "check_gt_pose", POSE_OK)
    sid = "s998000"
    fx.build_scene(root, sid, 999, arms=("T0",))                                                # only the generation exists: no T2 / T6 scan, no replay spec
    assert qa_cli(root, sid, "--arms", "T0") == 0
    out = capsys.readouterr().out
    assert "stock PASS" in out and "T2" not in out and "T6" not in out and out.strip().splitlines()[-1] == "qa pass s998000 (stock only)"
    assert M.qa_file(root, "stock", sid).exists() and not M.qa_file(root, "T2", sid).exists() and not M.qa_file(root, "T6", sid).exists()
    first = json.loads(M.qa_file(root, "stock", sid).read_text())
    assert first["status"] == "pass" and set(first["checks"]) >= {"files", "seed", "recipe_flags", "stock_gen", "gt_pose", "gate"} and first["warned"] == ["gate:H1_colour"]
    assert len(gate_calls) == 1 and gate_calls[0][0] == "gen" and gate_calls[0][1].endswith("assets_easy.jsonl") and gate_calls[0][2] == str(root / "qa_gate" / "stock")
    fx.build_scene(root, sid, 999, arms=("T2", "T6"))                                           # the replays are rendered later: the full QA covers all three and overwrites the stock record
    assert qa_cli(root, sid) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == "qa pass s998000"
    full = json.loads(M.qa_file(root, "stock", sid).read_text())
    assert [c[0] for c in gate_calls] == ["gen", "gen", "T2", "T6"] and gate_calls[1] == gate_calls[0]          # the full QA applies the identical gate call to the stock scan
    assert {k: full[k] for k in ("status", "failed", "warned", "crashed", "reasons", "seed", "attempt")} == {k: first[k] for k in ("status", "failed", "warned", "crashed", "reasons", "seed", "attempt")}
    assert set(full["checks"]) == set(first["checks"]) and M.qa_file(root, "T2", sid).exists() and M.qa_file(root, "T6", sid).exists()
    # a stock verdict failure: exit 1 with the reason on the last line; a crash: exit 3
    fx.build_scene(root, "s998001", 999, arms=("T0",), n_items=0)
    assert qa_cli(root, "s998001", "--arms", "T0") == 1
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith("qa FAIL s998001 (stock only): stock: stock_gen")
    monkeypatch.setattr(M, "run_gate", lambda scan, assets, out: (_ for _ in ()).throw(RuntimeError("gate bug")))
    assert qa_cli(root, "s998000", "--arms", "T0") == 3
    assert capsys.readouterr().err.strip().splitlines()[-1] == "QA CRASHED s998000: stock/gate: RuntimeError: gate bug"
    # arms are validated; a subset in any spelling keeps the fixed order
    assert qa_cli(root, "s998000", "--arms", "T9") == 2 and qa_cli(root, "s998000", "--arms", "") == 2
    assert M.parse_arms("T6,T0") == ("T0", "T6") and M.parse_arms(("T0",)) == ("T0",) and M.parse_arms("T0 T2 T6") == M.ARMS


# ------------------------------------------------------------------------------------------------------------------------ variants, finish, reject
def fake_make(short=None, calls=None):
    def make(gen_root, label, sids, var_root, variants, delete_raw=False, log=print):
        if calls is not None:
            calls.append((str(gen_root), label, list(sids), list(variants), delete_raw))
        arm = {"stock": "T0", "T2": "T2", "T6": "T6"}[label]
        root = Path(var_root).parent
        n = None if short != label else 3
        for s in sids:
            if not (root / fx.ARM_DIR[arm] / "scans" / s / "frames.jsonl").exists():
                continue
            for v in variants:
                if not Path(var_root, v, label, s, "gt.json").exists():
                    fx.write_variant(root, s, arm, n, v)
        return {"made": [(s, v) for s in sids for v in variants], "skipped": [], "failed": {}}
    return make


def test_variants_built_for_the_three_captures_and_verified(root):
    fx.build_scene(root, "s998000", 999)
    calls: list = []
    r = M.build_variants(root, "s998000", make=fake_make(calls=calls))
    assert r["ok"] and [(Path(c[0]).name, c[1]) for c in calls] == [("gen", "stock"), ("T2", "T2"), ("T6", "T6")]
    assert all(c[3] == ["v3b_nom"] and c[4] is False for c in calls)                    # never delete the raw frames
    for arm, lab in (("T0", "stock"), ("T2", "T2"), ("T6", "T6")):
        assert M.var_dir(root, "v3b_nom", arm, "s998000") == root / "var" / "v3b_nom" / lab / "s998000"
    assert M.verify_variants(root, "s998000") == []
    r = M.build_variants(root, "s998001", make=fake_make())
    assert not r["ok"]                                                               # no scans to build from -> missing variants reported


def test_variants_frame_count_mismatch_is_reported(root):
    fx.build_scene(root, "s998000", 999)
    r = M.build_variants(root, "s998000", make=fake_make(short="T6"))
    assert not r["ok"] and any("T6" in p and "3 depth frames, the base scan has 64" in p for p in r["problems"])


def test_variants_exit_3_on_a_crash_and_1_on_a_problem(root, monkeypatch, capsys):
    """`failed` of build_variants = an exception inside the variant builder (confirmcap.make_variants catches it per variant): a crash, exit 3.  A frame-count problem is a verdict: exit 1."""
    sid = "s998000"
    fx.build_scene(root, sid, 999)
    args = ["variants", "--sid", sid, "--out", str(root)]
    monkeypatch.setattr(cc, "make_variants", lambda *a, **k: {"made": [], "skipped": [], "failed": {f"{sid}:v3b_nom": "KeyError: 'rim_w'"}})
    assert M.main(args) == 3
    cap = capsys.readouterr()
    assert f"variant FAILED {sid}:v3b_nom: KeyError: 'rim_w'" in cap.out
    assert cap.err.strip().splitlines()[-1] == f"VARIANTS CRASHED {sid}: {sid}:v3b_nom: KeyError: 'rim_w'"

    def boom(*a, **k):
        raise ImportError("no module named eval.lidarsim_make")                                # escapes build_variants

    monkeypatch.setattr(cc, "make_variants", boom)
    assert M.main(args) == 3
    assert capsys.readouterr().err.strip().splitlines()[-1] == f"VARIANTS CRASHED {sid}: ImportError: no module named eval.lidarsim_make"
    monkeypatch.setattr(cc, "make_variants", fake_make(short="T6"))
    assert M.main(args) == 1                                                                 # the T6 variant has 3 frames instead of 64: a verdict
    cap = capsys.readouterr()
    assert "variant problem: v3b_nom/T6: 3 depth frames, the base scan has 64" in cap.out and cap.err == ""
    shutil.rmtree(root / "var" / "v3b_nom" / "T6" / sid)
    monkeypatch.setattr(cc, "make_variants", fake_make())
    assert M.main(args) == 0 and capsys.readouterr().err == ""


def test_finish_scene_writes_done_marker_only_for_a_fully_passing_scene(root):
    sid = "s998000"
    fx.build_scene(root, sid, 999)
    M.begin(root, sid, 0, row_of(root), "j")
    M.record_stage(root, row_of(root), sid, 0, "gen", 0, 300, "n1", "RTX", "j")
    ok, probs = M.finish_scene(root, sid, 0)
    assert not ok and any("no QA record" in p for p in probs) and not M.done_file(root, sid).exists()
    qa(root, sid)
    ok, probs = M.finish_scene(root, sid, 0)
    assert not ok and any("variant" in p or "no variant" in p for p in probs)
    for arm in ("T0", "T2", "T6"):
        fx.write_variant(root, sid, arm)
    ok, probs = M.finish_scene(root, sid, 1)                                         # the QA records are of attempt 0
    assert not ok and any("attempt 0, not 1" in p for p in probs)
    ok, probs = M.finish_scene(root, sid, 0)
    assert ok and probs == []
    d = json.loads(M.done_file(root, sid).read_text())
    assert d["attempt"] == 0 and d["seed"] == 999 and d["host"] == "n1" and d["recipe_flags"] == {"stock": ["rot", "traj"], "T2": ["rot", "traj"], "T6": ["rot", "traj"]}
    assert M.read_attempt(root, sid, 0)["status"] == "done"


def test_reject_moves_every_output(root):
    sid = "s998000"
    fx.build_scene(root, sid, 999)
    qa(root, sid, gate=gate_failing("T6"))
    for arm in ("T0", "T2", "T6"):
        fx.write_variant(root, sid, arm)
    M.begin(root, sid, 0, row_of(root), "j")
    (root / "T6" / "failed").mkdir()
    (root / "T6" / "failed" / f"{sid}.log").write_text("x")
    keep = root / "gen" / "scans" / "s998001"
    fx.build_scene(root, "s998001", 999, arms=("T0",))
    dest = M.reject_attempt(root, sid, 0, "qa FAIL s998000: T6: gate:E2_near_plane")
    assert dest == root / "rejected" / f"{sid}.a0" and "gate:E2_near_plane" in (dest / "reason.txt").read_text()
    for arm_dir in ("gen", "T2", "T6"):
        assert not (root / arm_dir / "scans" / sid).exists() and not (root / arm_dir / "specs" / sid).exists() and not (root / arm_dir / "raw" / sid).exists()
        assert (dest / arm_dir / "scans" / sid / "gt.json").exists() and (dest / arm_dir / "raw" / sid / "frame_000000.npz").exists()
    assert not (root / "var" / "v3b_nom" / "T6" / sid).exists() and (dest / "var" / "v3b_nom" / "T6" / sid / "gt.json").exists()
    assert not M.qa_file(root, "T6", sid).exists() and (dest / "qa" / "T6" / f"{sid}.json").exists() and (dest / "T6" / "failed" / f"{sid}.log").exists()
    assert keep.exists()                                                              # another scene is untouched
    m = M.read_attempt(root, sid, 0)
    assert m["status"] == "failed" and m["qa"]["T6"]["failed"] == ["gate:E2_near_plane"] and m["qa"]["stock"]["status"] == "pass"


# ------------------------------------------------------------------------------------------------------------------------ lists, summary, status
def make_done(root, sid, attempt=0, seed=999, host="gpu01", gpu="H100"):
    fx.build_scene(root, sid, seed)
    for arm in ("T0", "T2", "T6"):
        fx.write_variant(root, sid, arm)
    M.begin(root, sid, attempt, row_of(root, sid), "job9")
    for st, secs in (("gen", 300), ("T2", 400), ("T6", 900)):
        M.record_stage(root, row_of(root, sid) if st == "gen" else None, sid, attempt, st, 0, secs, host, gpu, "job9")
    qa(root, sid, attempt)
    M.record_stage(root, None, sid, attempt, "qa", 0, 60, host, gpu, "job9")
    M.record_stage(root, None, sid, attempt, "variants", 0, 120, host, gpu, "job9")
    ok, probs = M.finish_scene(root, sid, attempt)
    assert ok, probs


def test_lists_summary_and_final_ok(root):
    make_done(root, "s998000")                                        # DEV
    make_done(root, "s998001", attempt=1, seed=1999)                 # TEST, second attempt
    M.begin(root, "s998001", 0, row_of(root, "s998001"), "j")
    sid = "s998002"                                                   # DEV, dead after two failures
    for k in (0, 1):
        M.begin(root, sid, k, row_of(root, sid), "j")
        M.reject_attempt(root, sid, k, f"qa FAIL {sid}: T6: gate:E2_near_plane")
    M.mark_dead(root, sid)
    # attempt 0 of s998001 is rejected with a recorded gate failure
    M.update_attempt(root, "s998001", 0, status="failed", reason="qa FAIL", qa={"T2": {"status": "fail", "failed": ["gate:E2_near_plane"], "warned": [], "recipe_flags": ["rot", "traj"]}})
    summary, problems = M.build_lists(root, root / "plan" / "plan.json")
    assert problems == []
    # s998003 has no marker: pending -> no FINAL_OK
    assert not (root / "lists" / "FINAL_OK").exists() and summary["counts"] == {"done": 2, "dead": 1, "in_progress": 0, "pending": 1, "total": 4}
    for subset, want in (("all", ["s998000", "s998001"]), ("dev", ["s998000"]), ("test", ["s998001"])):
        for cap in M.CAPTURES:
            lines = (root / "lists" / subset / f"{cap}.txt").read_text().splitlines()
            assert [ln.split("\t")[0] for ln in lines] == want, (subset, cap)                    # paired: the same scenes in every file
    t0 = dict(ln.split("\t") for ln in (root / "lists" / "all" / "T0.txt").read_text().splitlines())
    assert t0["s998000"] == f"{root}/gen/scans/s998000"
    assert dict(ln.split("\t") for ln in (root / "lists" / "all" / "T2.txt").read_text().splitlines())["s998001"] == f"{root}/T2/scans/s998001"
    assert dict(ln.split("\t") for ln in (root / "lists" / "all" / "T6.txt").read_text().splitlines())["s998000"] == f"{root}/T6/scans/s998000"
    for cap, lab in (("v3b_nom_T0", "stock"), ("v3b_nom_T2", "T2"), ("v3b_nom_T6", "T6")):
        assert dict(ln.split("\t") for ln in (root / "lists" / "all" / f"{cap}.txt").read_text().splitlines())["s998000"] == f"{root}/var/v3b_nom/{lab}/s998000"
    s = summary["scenes"]
    assert s["s998000"]["status"] == "done" and s["s998000"]["attempt_used"] == 0 and s["s998000"]["seed_used"] == 999 and s["s998000"]["listed"] and s["s998000"]["obj_split"] == "DEV"
    assert s["s998001"]["attempt_used"] == 1 and s["s998001"]["seed_used"] == 1999 and s["s998001"]["attempts"]["0"]["failed_gates"] == {"T2": ["gate:E2_near_plane"]}
    assert s["s998001"]["attempts"]["0"]["recipe_flags"] == {"T2": ["rot", "traj"]} and s["s998001"]["attempts"]["0"]["seed"] == 999 and s["s998001"]["attempts"]["1"]["seed"] == 1999
    assert s["s998000"]["recipe_flags"] == {"stock": ["rot", "traj"], "T2": ["rot", "traj"], "T6": ["rot", "traj"]}
    assert s["s998000"]["seconds"] == {"gen": 300.0, "T2": 400.0, "T6": 900.0, "qa": 60.0, "variants": 120.0} and s["s998000"]["gpu_host"] == "gpu01" and s["s998000"]["gpu"] == "H100"
    assert s["s998002"]["status"] == "dead" and "E2_near_plane" in s["s998002"]["dead_reason"] and s["s998003"]["status"] == "pending"
    assert summary["failed_gate_counts_rejected_attempts"]["T2:gate:E2_near_plane"] >= 1
    assert json.loads((root / "lists" / "summary.json").read_text())["n_listed"] == 2
    # the last scene dies too: complete -> FINAL_OK
    for k in (0, 1):
        M.begin(root, "s998003", k, row_of(root, "s998003"), "j")
        M.reject_attempt(root, "s998003", k, "gen failed")
    M.mark_dead(root, "s998003")
    summary, problems = M.build_lists(root, root / "plan" / "plan.json")
    assert problems == [] and (root / "lists" / "FINAL_OK").exists() and json.loads((root / "lists" / "FINAL_OK").read_text())["n_listed"] == 2
    # a later inconsistency removes FINAL_OK and is reported
    M.qa_file(root, "T6", "s998000").write_text(json.dumps({"status": "fail", "failed": ["x"], "attempt": 0}))
    summary, problems = M.build_lists(root, root / "plan" / "plan.json")
    assert len(problems) == 1 and "s998000" in problems[0] and not (root / "lists" / "FINAL_OK").exists()
    assert [ln.split("\t")[0] for ln in (root / "lists" / "all" / "T0.txt").read_text().splitlines()] == ["s998001"]
    assert M.main(["lists", "--out", str(root)]) == 1


def test_status_counts_and_check(root, capsys):
    make_done(root, "s998000")
    M.begin(root, "s998001", 0, row_of(root, "s998001"), "j")
    assert M.main(["status", "--out", str(root)]) == 0
    assert capsys.readouterr().out.strip() == "done=1 dead=0 in_progress=1 pending=2 total=4"
    assert M.main(["status", "--out", str(root), "--check"]) == 1
    assert "INCOMPLETE: 3 scenes" in capsys.readouterr().out
    assert M.main(["status", "--out", str(root), "--sids", "s998000", "--check"]) == 0


# ------------------------------------------------------------------------------------------------------------------------ smoke
def test_smoke_line(root):
    sid = "s998000"
    fx.build_scene(root, sid, 999, arms=("T0",))
    for arm in ("T2", "T6"):                                                  # composed specs of the --settle-only replays
        fx.write_capture(root, arm, sid, seed=999)
        for sub in ("scans", "raw"):
            shutil.rmtree(root / arm / sub)
    g = root / "qa_gate"
    g.mkdir()
    (g / f"{sid}.json").write_text(json.dumps({"status": "fail", "failed": ["F5_texture"], "warned": []}))
    ok, line = M.smoke_scene(root, sid, g)
    assert not ok and "items=1" in line and "scale=1.0" in line and "recipe_flags=rot,traj" in line and "T2=ok(32 frames, 0 dropped)" in line and "T6=ok(64 frames, 0 dropped)" in line and "F5_texture" in line
    assert M.smoke_scene(root, sid, g, gate_strict=False)[0]
    (g / f"{sid}.json").write_text(json.dumps({"status": "pass", "failed": [], "warned": []}))
    assert M.smoke_scene(root, sid, g)[0]
    (root / "T6" / "failed").mkdir()
    (root / "T6" / "failed" / f"{sid}.log").write_text("RuntimeError: lowring replay does not reproduce the settled scene: container\n")
    ok, line = M.smoke_scene(root, sid, g)
    assert not ok and "T6=FAIL(RuntimeError: lowring replay does not reproduce" in line


def test_smoke_line_reports_the_t6_camera_path_verdict_without_failing_on_it(root):
    sid = "s998000"
    fx.build_scene(root, sid, 999, arms=("T0",))
    for arm in ("T2", "T6"):
        fx.write_capture(root, arm, sid, seed=999)
        for sub in ("scans", "raw"):
            shutil.rmtree(root / arm / sub)
    ok, line = M.smoke_scene(root, sid)
    assert ok and re.search(r"T6=ok\(64 frames, 0 dropped\) hemi=ok\(camera z>=0\.\d{3} m, rim clearance>=0\.\d{3} m, distance<=0\.\d{3} m\) => OK", line), line
    spec_p = root / "T6" / "specs" / sid / "spec.json"
    good = json.loads(spec_p.read_text())
    bad = json.loads(spec_p.read_text())
    bad["lowring"]["rings"] = [1, 2, 3]                                                         # a camera-path problem that the replay checks (frame count, dropped) do not see
    spec_p.write_text(json.dumps(bad))
    ok, line = M.smoke_scene(root, sid)
    assert ok and "T6=ok(64 frames, 0 dropped) hemi=FAIL(ring layout [1, 2, 3] != [14, 14, 14, 12, 10]) => OK" in line     # reported, the smoke is not failed on it
    broken = json.loads(json.dumps(good))
    broken["container"] = {}                                                                    # a spec the check cannot read: reported as a crash of the check, still not a smoke failure
    spec_p.write_text(json.dumps(broken))
    ok, line = M.smoke_scene(root, sid)
    assert ok and "hemi=CRASH(KeyError: 'H')" in line and line.endswith("=> OK")
    spec_p.unlink()                                                                             # no composed T6 spec: no hemi verdict, the replay check fails the line as before
    ok, line = M.smoke_scene(root, sid)
    assert not ok and "hemi=" not in line and "T6=FAIL(no composed spec)" in line


# ------------------------------------------------------------------------------------------------------------------------ the scripts
def test_bash_n_on_every_new_script():
    for f in NEW_FILES:
        if f.endswith((".sh", ".sbatch")):
            r = subprocess.run(["bash", "-n", str(REPO / f)], capture_output=True, text=True)
            assert r.returncode == 0, (f, r.stderr)


def test_sbatch_headers():
    sc = (REPO / "scripts/bouchet/mf3_scene.sbatch").read_text()
    for line in ("#SBATCH --job-name=mf3_scene", "#SBATCH --partition=gpu_rtx6000,gpu_h100", "#SBATCH --gpus=1", "#SBATCH --cpus-per-task=6", "#SBATCH --mem=32G", "#SBATCH --time=03:00:00",
                 "#SBATCH --nice=0", "#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%A_%a.out"):
        assert line in sc.splitlines()
    fin = (REPO / "scripts/bouchet/mf3_final.sbatch").read_text()
    for line in ("#SBATCH --job-name=mf3_final", "#SBATCH --partition=day", "#SBATCH --cpus-per-task=2", "#SBATCH --mem=8G", "#SBATCH --time=01:00:00"):
        assert line in fin.splitlines()
    sm = (REPO / "scripts/bouchet/mf3_smoke.sbatch").read_text()
    assert "#SBATCH --job-name=mf3_smoke" in sm.splitlines() and "#SBATCH --partition=day" in sm.splitlines() and "--gpus" not in sm.split("set -uo")[0]


def test_scene_sbatch_has_no_sbatch_call_and_no_other_job_prefix():
    lines = [re.sub(r"\s#.*$", "", ln) for ln in (REPO / "scripts/bouchet/mf3_scene.sbatch").read_text().splitlines() if not ln.lstrip().startswith("#")]
    assert not [ln for ln in lines if re.search(r"(^|[;&|(]|\$\()\s*(sbatch|scancel|squeue)\b", ln)]               # no sbatch call inside the task
    for f in NEW_FILES:
        if f.startswith("scripts/"):
            assert not re.search(r"job-name=(?!mf3_)", (REPO / f).read_text()), f


def test_new_files_are_not_sealed():
    sealed = set(json.loads((REPO / "results/confirm/sealed/SEAL.json").read_text())["files"])
    assert not (set(NEW_FILES) & sealed)


def run_sh(args, env, cwd=None):
    e = dict(os.environ, **env)
    return subprocess.run(["bash", *map(str, args)], capture_output=True, text=True, env=e, cwd=cwd)


def make_code_with_plan(tmp_path, sids, open_sids=()):
    code = tmp_path / "code_abc12345"
    (code / "results" / "mf3d").mkdir(parents=True)
    (code / "scripts").symlink_to(REPO / "scripts")
    (code / "COMMIT").write_text("abc12345\n")
    fx.write_plan(tmp_path / "x" / "mf3d", sids, open_sids=open_sids, plan_dir=code / "results" / "mf3d" / "plan")
    return code


def test_submit_dry_run_prints_the_chain(tmp_path):
    code = make_code_with_plan(tmp_path, SIDS, open_sids=["s998002"])
    S = tmp_path / "S"
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"DRY": "1", "S": str(S), "SMOKE": "1"})
    out = r.stdout + r.stderr
    assert r.returncode == 0, out
    root = S / "mf3d"
    assert f"DRY: bash {code}/scripts/bouchet/mf3_prep.sh {code}" in out
    assert f"DRY: sbatch --parsable --export=ALL {code}/scripts/bouchet/mf3_smoke.sbatch" in out
    # a failed smoke cancels the pending array (--kill-on-invalid-dep=yes); the final job (afterany the array) then runs and writes an INCOMPLETE ctl/DONE
    assert f"DRY: sbatch --parsable --export=ALL --array=0-3%12 --dependency=afterok:<smoke_job> --kill-on-invalid-dep=yes {code}/scripts/bouchet/mf3_scene.sbatch" in out
    assert f"DRY: sbatch --parsable --export=ALL --dependency=afterany:<array_job> {code}/scripts/bouchet/mf3_final.sbatch" in out
    assert out.count("--kill-on-invalid-dep") == 1                                               # on the array only: not on the smoke, not on the final job
    assert "scenes 4" in out and "(s998000 s998002)" in out                                  # the first MetaFood3D scene and the first open-licence scene
    assert f'bash scripts/tools/cluster_wait.sh --prefix mf3_ --marker "{root}/ctl/DONE" --fail-marker "{root}/FAILED"' in out
    assert out.count("sbatch --parsable") == 3 and not root.exists()                           # nothing created, nothing submitted
    # modes
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"DRY": "1", "S": str(S), "SMOKE": "0", "THROTTLE": "5"})
    out = r.stdout + r.stderr
    assert "mf3_smoke" not in out.replace("smoke 0", "") and f"--array=0-3%5 {code}/scripts/bouchet/mf3_scene.sbatch" in out and "afterok" not in out
    assert "kill-on-invalid-dep" not in out                                                      # no smoke dependency, nothing to kill on
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"DRY": "1", "S": str(S), "SIDS": "s998001 s998003", "SMOKE_SIDS": "s998001 s998002"})
    out = r.stdout + r.stderr
    assert "--array=0-1%12" in out and "(s998001 s998002)" in out and "canary: s998001 s998003" in out
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"DRY": "1", "S": str(S), "SIDS": "s996000"})
    assert r.returncode != 0 and "REFUSED" in r.stderr


def test_submit_refuses_without_plan_files(tmp_path):
    code = tmp_path / "code"
    code.mkdir()
    (code / "scripts").symlink_to(REPO / "scripts")
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"S": str(tmp_path / "S"), "SMOKE": "0"})
    assert r.returncode != 0 and "no plan files" in r.stderr


def collision_world(tmp_path, names):
    src = tmp_path / "srccoll"
    src.mkdir()
    lines = ["object\tsource\tlink"]
    for n in names:
        (src / f"{n}.v2.npz").write_bytes(b"x")
        lines.append(f"{n}\t{src}/{n}.v2.npz\t{n}.v2.npz")
    return src, "\n".join(lines) + "\n"


def test_prep_creates_layout_links_and_refuses_changes(tmp_path):
    code = make_code_with_plan(tmp_path, SIDS)
    names = ["metafood3d_Apple_apple_1", "metafood3d_Mac (and) Cheese_x 1", "polyhaven_sweet potato"]
    src, links = collision_world(tmp_path, names)
    (code / "results/mf3d/plan/collision_links.tsv").write_text(links)
    S = tmp_path / "S"
    env = {"S": str(S)}
    r = run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], env)
    assert r.returncode == 0, r.stderr + r.stdout
    root = S / "mf3d"
    for d in ("plan", "collision", "gen", "T2", "T6", "var", "qa", "qa_gate", "lists", "ctl", "logs", "rejected", "state/done", "state/dead", "state/attempts"):
        assert (root / d).is_dir(), d
    for f in ("plan.json", "assets_easy.jsonl", "rows.tsv", "ids.txt", "collision_links.tsv"):
        assert (root / "plan" / f).read_bytes() == (code / "results/mf3d/plan" / f).read_bytes()
    for n in names:
        assert (root / "collision" / f"{n}.v2.npz").is_symlink() and os.readlink(root / "collision" / f"{n}.v2.npz") == f"{src}/{n}.v2.npz"
    assert run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], env).returncode == 0              # idempotent
    # a changed plan is never overwritten
    (code / "results/mf3d/plan/plan.json").write_text('{"scenes": {"s998000": {}}}\n')
    r = run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], env)
    assert r.returncode == 1 and "different content" in r.stderr
    assert json.loads((root / "plan" / "plan.json").read_text())["set"] == "easy"


def test_prep_refuses_missing_collision_target_and_bad_ids(tmp_path):
    code = make_code_with_plan(tmp_path, SIDS)
    src, links = collision_world(tmp_path, ["a b", "c"])
    (src / "c.v2.npz").unlink()
    (code / "results/mf3d/plan/collision_links.tsv").write_text(links)
    S = tmp_path / "S"
    r = run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], {"S": str(S)})
    assert r.returncode == 1 and "missing collision file" in r.stderr and "c.v2.npz" in r.stderr
    assert not (S / "mf3d" / "collision").exists()                                                 # nothing was created
    (src / "c.v2.npz").write_bytes(b"x")
    (code / "results/mf3d/plan/ids.txt").write_text("s998000\ns998001\ns998002\ns998004\n")
    r = run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], {"S": str(S)})
    assert r.returncode == 1 and "ids.txt differs" in r.stderr
    (code / "results/mf3d/plan/ids.txt").write_text("s998000\ns998001\ns998002\ns998003\n")
    assert run_sh([REPO / "scripts/bouchet/mf3_prep.sh", code], {"S": str(S)}).returncode == 0


# ------------------------------------------------------------------------------------------------------------------------ the whole scene / final flow on a fake code tree
FAKE_BATCH = '''
import argparse, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["MF3_TEST_FIXTURES"])
import mf3cap_fixtures as fx
ap = argparse.ArgumentParser()
for o in ("--assets", "--root", "--n", "--start", "--seed", "--spp", "--views", "--preset", "--physics", "--mpm-time", "--collision-cache", "--online-dir", "--noise-profile", "--mesh-dish",
          "--asset-rejects", "--mesh-plan", "--mesh-layout", "--blender", "--recipe", "--lowring", "--from-settled", "--max-attempts", "--render-timeout"):
    ap.add_argument(o)
ap.add_argument("--mesh-scale", nargs=2)
ap.add_argument("--mesh-gap-mm", nargs=2)
for f in ("--mesh-only", "--keep-raw", "--no-amodal", "--settle-only"):
    ap.add_argument(f, action="store_true")
a = ap.parse_args()
root = Path(a.root)
arm = {"gen": "T0", "T2": "T2", "T6": "T6"}[root.name]
sid, seed = f"s{int(a.start):06d}", int(a.seed)
import json
asset = json.load(open(a.mesh_plan))["scenes"][sid]["items"][0]["id"]          # the planned item is what the fake generator places
mode = os.environ.get("MF3_FAKE", "").split(",")
hit = lambda n: f"{n}@{sid}@{seed}" in mode
with open(os.environ["MF3_FAKE_LOG"], "a") as f:
    f.write(f"{arm} {sid} {seed} lowring={a.lowring} recipe={a.recipe} from={a.from_settled} render_timeout={a.render_timeout}\\n")
if a.settle_only:                       # a replay with --settle-only leaves the composed spec only
    import shutil
    if arm != "T0":
        fx.build_scene(root.parent, sid, seed, arms=(arm,), asset=asset)
        shutil.rmtree(root / "scans"), shutil.rmtree(root / "raw")
        if hit("replay_fail"):
            shutil.rmtree(root / "specs" / sid)
            (root / "failed").mkdir(exist_ok=True)
            (root / "failed" / f"{sid}.log").write_text("Traceback\\nRuntimeError: lowring replay does not reproduce the settled scene: container\\n")
    sys.exit(0)
if arm == "T0":
    fx.build_scene(root.parent, sid, seed, arms=("T0",), n_items=0 if hit("zero_items") else 1, asset=asset)
elif arm == "T2":
    if hit("fail_t2"):
        sys.exit(1)
    fx.build_scene(root.parent, sid, seed, arms=("T2",), asset=asset)
else:
    fx.build_scene(root.parent, sid, seed, arms=("T6",), asset=asset, **({"t6_frames": 63} if hit("t6short") else {}))
'''
FAKE_GATE = '''
import json, os
from pathlib import Path
def load_assets(p):
    return {}
def run_scene(scan_dir, assets=None, thresh=None, checks=None):
    gt = json.loads((Path(scan_dir) / "gt.json").read_text())
    key = f"{Path(scan_dir).parent.parent.name}@{Path(scan_dir).name}@{gt['provenance']['seed']}"
    mode = os.environ.get("MF3_FAKE", "").split(",")
    if f"gate_crash@{key}" in mode:                       # an exception inside the gate: a crash of the QA, not a verdict
        raise RuntimeError("fake gate crash")
    bad = f"gate@{key}" in mode
    return {"scene": Path(scan_dir).name, "status": "fail" if bad else "pass", "failed": ["E2_near_plane"] if bad else [], "warned": ["H1_colour"]}
def main():
    import sys
    argv = sys.argv[1:]
    out = Path(argv[argv.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    for d in [a for a in argv if not a.startswith("--") and Path(a).exists() and Path(a).parent.name == "scans"]:
        r = run_scene(d)
        (out / f"{Path(d).name}.json").write_text(json.dumps(r))
        print("[qa_gate] 1 scenes,", int(r["status"] == "fail"), "failed ->", out)
if __name__ == "__main__":
    main()
'''
FAKE_POSE = '''
def check_scan(sd):
    return {"ok": True, "max_t_err_m": 0.0, "max_rot_err_deg": 0.0, "drift_t_mm_med": 0.0, "drift_t_mm_max": 0.0, "drift_rot_deg_med": 0.0}
'''
FAKE_LIDAR_MAKE = 'VARIANTS = {"v3b_nom": (None, [])}\n'
FAKE_REFINALIZE = '''
import json, os
from pathlib import Path
def build(scan_dir, raw_dir, out, seed=0, sets=None):
    if f"variants_crash@{Path(scan_dir).name}" in os.environ.get("MF3_FAKE", "").split(","):
        raise RuntimeError("fake variants crash")
    assert Path(raw_dir, "frame_000000.npz").exists()          # the kept raw frames are the input
    n = sum(1 for ln in (Path(scan_dir) / "frames.jsonl").read_text().splitlines() if ln.strip())
    for sub, ext in (("depth", "f32"), ("smooth_depth", "f32"), ("conf", "u8")):
        Path(out, sub).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            Path(out, sub, f"{i:06d}.{ext}").write_bytes(b"\\0" * 4)
    Path(out, "gt.json").write_text("{}")
'''


def make_fake_code(tmp_path):
    code = tmp_path / "fakecode"
    ev, sy = code / "pipeline" / "eval", code / "pipeline" / "synth"
    ev.mkdir(parents=True)
    sy.mkdir(parents=True)
    for f in ("__init__.py", "mf3cap.py", "confirmcap.py", "lowring_qa.py"):
        (ev / f).symlink_to(PIPE / "eval" / f)
    (sy / "__init__.py").write_text("")
    for d, f, t in ((sy, "batch.py", FAKE_BATCH), (sy, "qa_gate.py", FAKE_GATE), (ev, "lowring_run.py", FAKE_POSE), (ev, "lidarsim_make.py", FAKE_LIDAR_MAKE), (ev, "lidarsim_refinalize.py", FAKE_REFINALIZE)):
        (d / f).write_text(t)
    (code / "scripts").symlink_to(REPO / "scripts")
    (code / "COMMIT").write_text("fakecommit0\n")
    return code


def scene_env(tmp_path, code, k, fake="", extra=None):
    S = tmp_path / "S"
    e = {"CODE": str(code), "MF3_LOCAL": "1", "MF3_PYTHON": sys.executable, "MF3_S": str(S), "MF3_ROOT": str(S / "mf3d"), "SLURM_ARRAY_TASK_ID": str(k), "SLURM_ARRAY_JOB_ID": "77", "MF3_FAKE": fake,
         "MF3_FAKE_LOG": str(tmp_path / "calls.log"), "MF3_TEST_FIXTURES": str(TESTS), "SLURM_JOB_PARTITION": "gpu_test"}
    e.update(extra or {})
    return e


def calls(tmp_path):
    p = tmp_path / "calls.log"
    return p.read_text().splitlines() if p.exists() else []


def test_scene_and_final_flow_on_a_fake_code_tree(tmp_path):
    sids = ["s998000", "s998001", "s998002", "s998003"]
    S = tmp_path / "S"
    root = S / "mf3d"
    fx.write_plan(root, sids)
    code = make_fake_code(tmp_path)
    fake = "zero_items@s998001@999,gate@T6@s998002@999,gate@T6@s998002@1999,fail_t2@s998003@999"
    # task 0: happy path; task 1: zero items at seed 999 (caught before any replay) -> attempt 1 done; task 2: the T6 gate fails for both seeds -> dead; task 3: T2 render fails on attempt 0 -> attempt 1 done
    procs = [subprocess.Popen(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, k, fake)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
             for k in range(4)]
    outs = [p.communicate(timeout=120)[0] for p in procs]
    assert [p.returncode for p in procs] == [0, 0, 0, 0], outs
    st = {s: M.scene_state(root, s) for s in sids}
    assert st == {"s998000": "done", "s998001": "done", "s998002": "dead", "s998003": "done"}, (st, outs)
    attempt_of = {s: json.loads(M.done_file(root, s).read_text())["attempt"] for s in ("s998000", "s998001", "s998003")}
    assert attempt_of == {"s998000": 0, "s998001": 1, "s998003": 1}
    assert not (root / "rejected" / "s998000.a0").exists()
    assert "0 items" in (root / "rejected" / "s998001.a0" / "reason.txt").read_text() and "T2" in (root / "rejected" / "s998003.a0" / "reason.txt").read_text()
    assert (root / "rejected" / "s998002.a0").is_dir() and (root / "rejected" / "s998002.a1").is_dir() and M.dead_file(root, "s998002").exists()
    assert "E2_near_plane" in json.loads(M.dead_file(root, "s998002").read_text())["reason"]
    assert (root / "rejected" / "s998002.a1" / "T6" / "scans" / "s998002" / "gt.json").exists() and not (root / "T6" / "scans" / "s998002").exists()
    # zero-item scenes never reach a replay at seed 999; the failed T2 of s998003 never reaches T6
    cl = calls(tmp_path)
    assert [c.split()[0] for c in cl if c.split()[1:3] == ["s998001", "999"]] == ["T0"]
    assert [c.split()[0] for c in cl if c.split()[1:3] == ["s998003", "999"]] == ["T0", "T2"]
    assert [c.split()[0] for c in cl if c.split()[1:3] == ["s998000", "999"]] == ["T0", "T2", "T6"]
    # replays use the recipe and the render timeout, from the settled stock root
    t6 = [c for c in cl if c.startswith("T6 s998001 1999")][0]
    assert f"lowring=T6 recipe=v2:rot,traj from={root}/gen render_timeout=2200" in t6
    assert [c for c in cl if c.startswith("T0 s998001 999")] and [c for c in cl if c.startswith("T0 s998001 1999")]
    # the done scenes carry everything
    for s in ("s998000", "s998001", "s998003"):
        for arm in ("gen", "T2", "T6"):
            assert (root / arm / "scans" / s / "gt.json").exists() and (root / arm / "raw" / s / "frame_000000.npz").exists()
        assert M.verify_variants(root, s) == [] and all(M.qa_file(root, lab, s).exists() for lab in M.LABELS)
    rt = (root / "state" / "render_times.tsv").read_text().splitlines()
    assert any(ln.startswith("s998001\tgen\t") and ln.endswith("\t0\t0") for ln in rt) and any(ln.startswith("s998001\tgen\t") and ln.endswith("\t1\t0") for ln in rt)
    assert any(ln.startswith("s998000\tvariants\t") for ln in rt) and any(ln.startswith("s998003\tT2\t") and ln.endswith("\t0\t1") for ln in rt)
    # idempotent: a re-run of a done / dead scene starts nothing
    n0 = len(calls(tmp_path))
    for k in (0, 2):
        r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, k, fake)), capture_output=True, text=True)
        assert r.returncode == 0 and ("done marker present" in r.stdout or "dead" in r.stdout), r.stdout
    assert len(calls(tmp_path)) == n0
    # a canary SIDS run takes the k-th id of SIDS
    r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, 1, fake, {"SIDS": "s998003 s998002"})), capture_output=True, text=True)
    assert "mf3_scene s998002" in r.stdout and len(calls(tmp_path)) == n0
    r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, 0, fake, {"SIDS": "s996000"})), capture_output=True, text=True)
    assert r.returncode == 2 and "REFUSED" in r.stdout
    # the final job: lists + the completion marker (s998000 / 01 / 03 done, s998002 dead -> COMPLETE)
    fe = scene_env(tmp_path, code, 0, fake)
    r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_final.sbatch")], env=dict(os.environ, **fe), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    done = (root / "ctl" / "DONE").read_text()
    assert done.split()[0] == "COMPLETE" and "done=3 dead=1" in done and not (root / "FAILED").exists()
    assert (root / "lists" / "FINAL_OK").exists()
    assert [ln.split("\t")[0] for ln in (root / "lists" / "all" / "T6.txt").read_text().splitlines()] == ["s998000", "s998001", "s998003"]
    assert [ln.split("\t")[0] for ln in (root / "lists" / "dev" / "v3b_nom_T2.txt").read_text().splitlines()] == ["s998000"]            # plan split: even index DEV
    assert [ln.split("\t")[0] for ln in (root / "lists" / "test" / "T0.txt").read_text().splitlines()] == ["s998001", "s998003"]
    # an incomplete run is reported with its reason, not as COMPLETE
    M.done_file(root, "s998003").unlink()
    subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_final.sbatch")], env=dict(os.environ, **fe), capture_output=True, text=True)
    assert (root / "ctl" / "DONE").read_text().split()[0] == "INCOMPLETE:" and not (root / "lists" / "FINAL_OK").exists()
    # a failing lists step writes FAILED
    M.qa_file(root, "T6", "s998000").write_text(json.dumps({"status": "fail", "failed": ["x"], "attempt": 1}))
    subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_final.sbatch")], env=dict(os.environ, **fe), capture_output=True, text=True)
    assert (root / "FAILED").exists() and (root / "ctl" / "DONE").read_text().split()[0] == "LISTS_FAILED"


def test_scene_flow_happy_path_and_resume(tmp_path):
    root = tmp_path / "S" / "mf3d"
    fx.write_plan(root, ["s998000", "s998001"])
    code = make_fake_code(tmp_path)
    r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, 0)), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and M.scene_state(root, "s998000") == "done", r.stdout
    assert json.loads(M.done_file(root, "s998000").read_text())["attempt"] == 0
    assert [c.split()[0] for c in calls(tmp_path)] == ["T0", "T2", "T6"]                                    # one render at a time, in order, one attempt
    assert not (root / "rejected").exists() or not list((root / "rejected").iterdir())
    assert all(M.read_attempt(root, "s998000", 0)["stages"][st]["ok"] for st in ("gen", "T2", "T6", "qa", "variants"))
    # resume: attempt 0 of s998001 stopped after a good generation (job killed): only the replays are run, the stock scan is kept
    sid = "s998001"
    fx.build_scene(root, sid, 999, arms=("T0",))
    M.begin(root, sid, 0, row_of(root, sid), "old")
    assert M.record_stage(root, row_of(root, sid), sid, 0, "gen", 0, 100, "n0", "RTX", "old")[0]
    stock_gt = (root / "gen" / "scans" / sid / "gt.json").stat().st_mtime_ns
    n0 = len(calls(tmp_path))
    r = subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, 1)), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and M.scene_state(root, sid) == "done" and "gen of s998001 a0 already finished: skipped" in r.stdout, r.stdout
    assert [c.split()[0] for c in calls(tmp_path)[n0:]] == ["T2", "T6"] and (root / "gen" / "scans" / sid / "gt.json").stat().st_mtime_ns == stock_gt
    assert json.loads(M.done_file(root, sid).read_text())["attempt"] == 0


def scene_run(tmp_path, code, k=0, fake="", extra=None):
    """One mf3_scene.sbatch task on the fake code tree (see scene_env) -> CompletedProcess (stdout holds the log)."""
    return subprocess.run(["bash", str(REPO / "scripts/bouchet/mf3_scene.sbatch")], env=dict(os.environ, **scene_env(tmp_path, code, k, fake, extra)), capture_output=True, text=True, timeout=120)


def scene_calls(tmp_path, sid):
    return [c.split()[0] + "@" + c.split()[2] for c in calls(tmp_path) if c.split()[1] == sid]


def test_stock_qa_runs_before_the_replays_and_a_failed_stock_scan_costs_no_replay(tmp_path):
    root = tmp_path / "S" / "mf3d"
    fx.write_plan(root, ["s998000", "s998001"])
    code = make_fake_code(tmp_path)
    # the stock scan of attempt 0 (seed 999) fails the gate: rejected right after generation, attempt 1 (seed 1999) renders T0, T2, T6
    r = scene_run(tmp_path, code, 0, "gate@gen@s998000@999")
    assert r.returncode == 0 and M.scene_state(root, "s998000") == "done", r.stdout
    assert scene_calls(tmp_path, "s998000") == ["T0@999", "T0@1999", "T2@1999", "T6@1999"]        # no T2 / T6 render for the failed stock scan
    reason = (root / "rejected" / "s998000.a0" / "reason.txt").read_text()
    assert "qa FAIL s998000 (stock only): stock: gate:E2_near_plane" in reason
    rej = root / "rejected" / "s998000.a0"
    assert (rej / "gen" / "scans" / "s998000" / "gt.json").exists() and (rej / "qa" / "stock" / "s998000.json").exists() and (rej / "qa_gate" / "stock" / "s998000.json").exists()       # the stock outputs moved
    assert not (rej / "T2").exists() and not (rej / "T6").exists()                                # nothing of the replays ever existed
    assert json.loads((rej / "qa" / "stock" / "s998000.json").read_text())["failed"] == ["gate:E2_near_plane"]
    assert "qa0 s998000 a0: rc=1" in r.stdout and "qa0 s998000 a1: rc=0" in r.stdout and "attempt 0 FAILED: qa FAIL s998000 (stock only)" in r.stdout
    assert json.loads(M.done_file(root, "s998000").read_text())["attempt"] == 1 and not (root / "state" / "STOP").exists()
    a1 = M.read_attempt(root, "s998000", 1)
    assert set(a1["stages"]) == {"gen", "T2", "T6", "qa", "variants"} and all(v["ok"] for v in a1["stages"].values())       # no extra stage name: the resume logic is untouched
    assert all(json.loads(M.qa_file(root, lab, "s998000").read_text())["attempt"] == 1 for lab in M.LABELS)                  # the full QA overwrote the stock record
    # both attempts fail the stock gate: dead after two T0 renders and no replay at all
    r = scene_run(tmp_path, code, 1, "gate@gen@s998001@999,gate@gen@s998001@1999")
    assert r.returncode == 0 and M.scene_state(root, "s998001") == "dead" and scene_calls(tmp_path, "s998001") == ["T0@999", "T0@1999"], r.stdout
    assert "E2_near_plane" in json.loads(M.dead_file(root, "s998001").read_text())["reason"]


def test_a_crashed_qa_or_variants_step_stops_the_array_and_rejects_nothing(tmp_path):
    root = tmp_path / "S" / "mf3d"
    sids = ["s998000", "s998001", "s998002", "s998003"]
    fx.write_plan(root, sids)
    code = make_fake_code(tmp_path)
    stop = root / "state" / "STOP"

    def open_scene(sid, stages):
        """nothing rejected, nothing done / dead, the attempt is still running at the stages given, the next plan step is the same attempt"""
        assert not (root / "rejected").exists() and not M.done_file(root, sid).exists() and not M.dead_file(root, sid).exists()
        m = M.read_attempt(root, sid, 0)
        assert m["status"] == "running" and M.plan_step(root, sid) == "run 0" and M.scene_state(root, sid) == "in_progress"
        assert {k for k, v in m["stages"].items() if v["ok"]} == set(stages)

    # (a) the QA of the stock scan crashes (the gate raises): no replay is rendered, STOP is written, the scene stays open
    r = scene_run(tmp_path, code, 0, "gate_crash@gen@s998000@999")
    assert r.returncode == 0 and stop.exists() and scene_calls(tmp_path, "s998000") == ["T0@999"], r.stdout
    assert "qa0 s998000 a0 CRASHED (rc=3): QA CRASHED s998000: stock/gate: RuntimeError: fake gate crash" in r.stdout and "STOP written" in r.stdout and "FAILED" not in r.stdout
    open_scene("s998000", ["gen"])
    # a task that starts while STOP exists touches nothing
    r = scene_run(tmp_path, code, 1)
    assert r.returncode == 0 and "STOP file present" in r.stdout and scene_calls(tmp_path, "s998001") == [] and not (root / "state" / "attempts" / "s998001.0.json").exists()
    # the resubmission (STOP removed, bug fixed) resumes: the generation is not rendered again, the stock QA runs, then the replays and the rest
    stop.unlink()
    r = scene_run(tmp_path, code, 0)
    assert M.scene_state(root, "s998000") == "done" and scene_calls(tmp_path, "s998000") == ["T0@999", "T2@999", "T6@999"], r.stdout
    assert "gen of s998000 a0 already finished: skipped" in r.stdout and "qa0 s998000 a0: rc=0" in r.stdout and json.loads(M.done_file(root, "s998000").read_text())["attempt"] == 0
    # (b) the full QA crashes after the replays were rendered: STOP, the scene stays open with its renders; the resubmission redoes only the QA and the variants
    r = scene_run(tmp_path, code, 1, "gate_crash@T6@s998001@999")
    assert r.returncode == 0 and stop.exists() and scene_calls(tmp_path, "s998001") == ["T0@999", "T2@999", "T6@999"], r.stdout
    assert "qa s998001 a0 CRASHED (rc=3): QA CRASHED s998001: T6/gate: RuntimeError: fake gate crash" in r.stdout
    open_scene("s998001", ["gen", "T2", "T6"])
    assert json.loads(M.qa_file(root, "T6", "s998001").read_text())["status"] == "crash" and (root / "T6" / "scans" / "s998001" / "gt.json").exists()
    stop.unlink()
    r = scene_run(tmp_path, code, 1)
    assert M.scene_state(root, "s998001") == "done" and scene_calls(tmp_path, "s998001") == ["T0@999", "T2@999", "T6@999"], r.stdout          # no render was repeated
    assert json.loads(M.done_file(root, "s998001").read_text())["attempt"] == 0 and all(json.loads(M.qa_file(root, lab, "s998001").read_text())["status"] == "pass" for lab in M.LABELS)
    # (c) the variant builder crashes: STOP, open, the QA records are kept; the resubmission builds the variants
    r = scene_run(tmp_path, code, 2, "variants_crash@s998002")
    assert r.returncode == 0 and stop.exists() and "variants s998002 a0 CRASHED (rc=3): VARIANTS CRASHED s998002: s998002:v3b_nom: RuntimeError: fake variants crash" in r.stdout, r.stdout
    open_scene("s998002", ["gen", "T2", "T6", "qa"])
    stop.unlink()
    r = scene_run(tmp_path, code, 2)
    assert M.scene_state(root, "s998002") == "done" and scene_calls(tmp_path, "s998002") == ["T0@999", "T2@999", "T6@999"] and M.verify_variants(root, "s998002") == [], r.stdout
    # a verdict failure keeps its behaviour: the failed gate of a replay is rejected and retried, no STOP
    r = scene_run(tmp_path, code, 3, "gate@T2@s998003@999")
    assert M.scene_state(root, "s998003") == "done" and json.loads(M.done_file(root, "s998003").read_text())["attempt"] == 1 and not stop.exists(), r.stdout
    assert "gate:E2_near_plane" in (root / "rejected" / "s998003.a0" / "reason.txt").read_text()


def make_timeout_shim(tmp_path):
    """A `timeout` that is the real one for everything but the replay renders (`--lowring` in the command): those 'are killed' at once with the exit code of $FAKE_TIMEOUT_RC (124 by default) after
    logging the command line (with the timeout they were given)."""
    bindir = tmp_path / "shim"
    bindir.mkdir()
    shim = bindir / "timeout"
    shim.write_text(f"""#!/bin/bash
case " $* " in
  *" --lowring "*) echo "$*" >> "{tmp_path}/timeouts.log"; exit ${{FAKE_TIMEOUT_RC:-124}};;
esac
exec {shutil.which("timeout")} "$@"
""")
    shim.chmod(0o755)
    return f"{bindir}:{os.environ['PATH']}"


def timeouts_given(tmp_path):
    p = tmp_path / "timeouts.log"
    return [int(m.group(1)) for m in re.finditer(r"--kill-after=60 (\d+)m", p.read_text())] if p.exists() else []


def test_a_kill_by_a_timeout_cut_short_by_the_wall_time_leaves_the_scene_open(tmp_path):
    root = tmp_path / "S" / "mf3d"
    fx.write_plan(root, ["s998000", "s998001", "s998002"])
    code = make_fake_code(tmp_path)
    path = make_timeout_shim(tmp_path)
    user = {"USER": os.environ.get("USER") or "tester"}
    # WALL_MIN=40: the remaining wall time cuts the stage timeout below TMAX_MIN (45): the kill is out of wall time, not a failure of the attempt
    r = scene_run(tmp_path, code, 0, "", {"PATH": path, "WALL_MIN": "40", **user})
    tm = timeouts_given(tmp_path)
    assert r.returncode == 0 and len(tm) == 1 and 8 <= tm[0] < 45, (tm, r.stdout)
    assert "T2 s998000 a0: rc=124" in r.stdout and f"out of wall time (timeout {tm[0]}m < TMAX_MIN 45m)" in r.stdout and "FAILED" not in r.stdout
    m = M.read_attempt(root, "s998000", 0)
    assert m["status"] == "running" and set(m["stages"]) == {"gen"} and M.plan_step(root, "s998000") == "run 0"        # the killed stage is not recorded, nothing is rejected
    assert not (root / "rejected").exists() and not (root / "state" / "STOP").exists() and scene_calls(tmp_path, "s998000") == ["T0@999"]
    r = scene_run(tmp_path, code, 0)                                                              # the resubmission (no kill this time) resumes at T2
    assert M.scene_state(root, "s998000") == "done" and scene_calls(tmp_path, "s998000") == ["T0@999", "T2@999", "T6@999"], r.stdout
    # the full wall time: the timeout IS TMAX_MIN, a kill is a failure of the attempt as before (rejected, retried, dead after two)
    n0 = len(timeouts_given(tmp_path))
    r = scene_run(tmp_path, code, 1, "", {"PATH": path, **user})
    assert M.scene_state(root, "s998001") == "dead" and timeouts_given(tmp_path)[n0:] == [45, 45], r.stdout
    assert "T2: no scan (exit 124)" in (root / "rejected" / "s998001.a0" / "reason.txt").read_text()
    # a 137 after a short run (killed from outside, e.g. out of memory) is a real failure even with a shortened timeout
    r = scene_run(tmp_path, code, 2, "", {"PATH": path, "WALL_MIN": "40", "FAKE_TIMEOUT_RC": "137", **user})
    assert M.scene_state(root, "s998002") == "dead" and "out of wall time" not in r.stdout, r.stdout


def test_run_gate_calls_the_real_synth_qa_gate(root):
    pytest.importorskip("synth.qa_gate")
    fx.build_scene(root, "s998000", 999, arms=("T0",))
    r = M.run_gate(root / "gen" / "scans" / "s998000", str(root / "plan" / "assets_easy.jsonl"), root / "qa_gate" / "stock")
    assert r["status"] in ("pass", "fail") and "failed" in r and "warned" in r             # the tiny synthetic scan itself is expected to fail the real gate
    assert json.loads((root / "qa_gate" / "stock" / "s998000.json").read_text())["scene"] == "s998000"


def smoke_launch(tmp_path, code, tag, fake="", sids="s998000 s998002", strict=None):
    """One CPU-smoke run in its own root (tmp/<tag>/S/mf3d) and call log, started in the background; -> (Popen, root, call log)."""
    root = tmp_path / tag / "S" / "mf3d"
    fx.write_plan(root, SIDS, open_sids=["s998002"])
    env = dict(os.environ, CODE=str(code), MF3_LOCAL="1", MF3_PYTHON=sys.executable, MF3_S=str(tmp_path / tag / "S"), MF3_ROOT=str(root), MF3_FAKE=fake, MF3_FAKE_LOG=str(tmp_path / tag / "calls.log"),
               MF3_TEST_FIXTURES=str(TESTS), SMOKE_SIDS=sids, SPP="4")
    if strict is not None:
        env["SMOKE_GATE_STRICT"] = strict
    p = subprocess.Popen(["bash", str(REPO / "scripts/bouchet/mf3_smoke.sbatch")], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p, root, tmp_path / tag / "calls.log"


def test_smoke_flow_on_a_fake_code_tree(tmp_path):
    code = make_fake_code(tmp_path)
    runs = {"ok": smoke_launch(tmp_path, code, "ok"),
            "bad": smoke_launch(tmp_path, code, "bad", "zero_items@s998002@999,replay_fail@s998000@999"),
            "gate": smoke_launch(tmp_path, code, "gate", "gate@gen@s998000@999"),
            "gate0": smoke_launch(tmp_path, code, "gate0", "gate@gen@s998000@999", strict="0"),
            "refused": smoke_launch(tmp_path, code, "refused", sids="s996500")}
    outs = {k: (v[0].communicate(timeout=120)[0], v[0].returncode) for k, v in runs.items()}
    out, rc = outs["ok"]
    assert rc == 0 and "SMOKE OK" in out, out
    lines = [ln for ln in out.splitlines() if ln.startswith(("s998000 items", "s998002 items"))]
    assert len(lines) == 2 and all("items=1 scale=1.0 plate=plate" in ln and "recipe_flags=rot,traj" in ln and "T2=ok(32 frames, 0 dropped)" in ln and "T6=ok(64 frames, 0 dropped)" in ln
                                   and "hemi=ok(camera z>=" in ln and "=> OK" in ln for ln in lines), lines
    root, log = runs["ok"][1], runs["ok"][2]
    assert not (root / "smoke").exists()                                                         # deleted on success
    cl = log.read_text().splitlines()
    assert [c.split()[0] for c in cl] == ["T0", "T2", "T6"] * 2 and all(c.split()[2] == "999" for c in cl)
    assert all("lowring=None" in c for c in cl if c.startswith("T0")) and all(f"from={root}/smoke/gen" in c for c in cl if not c.startswith("T0"))
    # a failure keeps the outputs and exits 1: zero items in the second scene, a replay that does not reproduce the settled scene in the first
    out, rc = outs["bad"]
    assert rc == 1 and "SMOKE FAILED" in out and "2 of 2 scenes failed" in out, out
    assert "0 items" in out and "T2=FAIL(RuntimeError: lowring replay does not reproduce" in out and (runs["bad"][1] / "smoke" / "gen" / "scans" / "s998002").exists()
    # the gate verdict fails the smoke unless SMOKE_GATE_STRICT=0
    out, rc = outs["gate"]
    assert rc == 1 and "gate=fail['E2_near_plane']" in out and "1 of 2 scenes failed" in out, out
    out, rc = outs["gate0"]
    assert rc == 0 and "gate=fail['E2_near_plane']" in out and "SMOKE OK" in out
    # a sealed or foreign id is refused
    out, rc = outs["refused"]
    assert rc == 2 and "REFUSED" in out


def test_every_sbatch_puts_the_code_root_on_pythonpath():
    """The first GPU task crashed in the stock QA with `No module named 'pipeline'`: eval.gsr_gtcheck (the ground-truth pose gate of confirmcap.check_gt_pose) imports `pipeline.*`, so the CODE root must be
    on PYTHONPATH next to CODE/pipeline, as scripts/bouchet/traincap_cpu.sbatch does."""
    root = Path(__file__).resolve().parents[2] / "scripts" / "bouchet"
    for f in ("mf3_scene.sbatch", "mf3_smoke.sbatch", "mf3_final.sbatch", "mf3_foot.sbatch"):
        txt = (root / f).read_text()
        assert "export PYTHONPATH=$CODE:$CODE/pipeline" in txt, f
        assert "export PYTHONPATH=$CODE/pipeline" not in txt, f


# ------------------------------------------------------------------------------------------------------------------------ stage 2a: further attempts (a re-draw of the scenes that failed their first two attempts)
def test_attempts_from_env_default_and_limits():
    assert M.ORIGINAL_ATTEMPTS == 2 and M.MAX_ATTEMPTS == 2                     # the default of the first pass is unchanged
    assert M.attempts_from_env({}) == 2 and M.attempts_from_env({"MF3_MAX_ATTEMPTS": ""}) == 2 and M.attempts_from_env({"MF3_MAX_ATTEMPTS": " 6 "}) == 6 and M.attempts_from_env({"MF3_MAX_ATTEMPTS": "9"}) == 9
    for bad in ("1", "0", "10", "-3", "six", "2.5"):
        with pytest.raises(M.Refused):
            M.attempts_from_env({"MF3_MAX_ATTEMPTS": bad})
    assert [M.attempt_seed({"seed": "999"}, k) for k in range(2, 6)] == [2999, 3999, 4999, 5999]       # the chain's own rule gives the further seeds


def two_failed(root, sid):
    """The state the first pass left: two failed attempts and a dead marker (written while the limit was the default of two attempts)."""
    keep, M.MAX_ATTEMPTS = M.MAX_ATTEMPTS, 2
    try:
        for k in (0, 1):
            M.begin(root, sid, k, row_of(root, sid), "j")
            M.reject_attempt(root, sid, k, f"qa FAIL {sid}: T6: gate:E2_near_plane")
        M.mark_dead(root, sid)
    finally:
        M.MAX_ATTEMPTS = keep


def test_reopen_moves_the_dead_marker_and_opens_attempt_two(root, monkeypatch):
    sid = "s998002"
    two_failed(root, sid)
    assert M.plan_step(root, sid) == "dead"
    with pytest.raises(M.Refused, match="needs more|more than the first"):
        M.reopen_scene(root, sid)                                                 # the default of 2 attempts: nothing to add, the dead marker stays
    assert M.dead_file(root, sid).exists()
    monkeypatch.setattr(M, "MAX_ATTEMPTS", 6)
    r = M.reopen_scene(root, sid)
    assert r["action"] == "reopened" and r["next_attempt"] == 2 and r["max_attempts"] == 6 and not M.dead_file(root, sid).exists()
    moved = root / "state" / "dead_first_pass" / f"{sid}.json"
    assert json.loads(moved.read_text())["attempts"][1]["seed"] == 1999 and json.loads((root / "state" / "reopened" / f"{sid}.json").read_text())["next_attempt"] == 2
    assert M.plan_step(root, sid) == "run 2" and M.scene_state(root, sid) == "in_progress"
    M.begin(root, sid, 2, row_of(root, sid), "j")
    assert M.read_attempt(root, sid, 2)["seed"] == 2999
    assert M.reopen_scene(root, sid)["action"] == "not_dead" and M.plan_step(root, sid) == "run 2"       # idempotent: a resumed task calls it again
    # the further attempts fail too: dead after six, nothing left to reopen
    M.reject_attempt(root, sid, 2, "again")
    for k in (3, 4, 5):
        M.begin(root, sid, k, row_of(root, sid), "j")
        M.reject_attempt(root, sid, k, f"again {k}")
    assert M.plan_step(root, sid) == "dead"
    d = M.mark_dead(root, sid)
    assert [a["seed"] for a in d["attempts"]] == [999, 1999, 2999, 3999, 4999, 5999]
    with pytest.raises(M.Refused, match="no attempt left"):
        M.reopen_scene(root, sid)
    assert M.dead_file(root, sid).exists()
    # a done scene and a scene whose first attempts did not fail are refused
    make_done(root, "s998000")
    with pytest.raises(M.Refused, match="done marker"):
        M.reopen_scene(root, "s998000")
    M.write_json(M.dead_file(root, "s998001"), {"sid": "s998001"})                    # a dead marker without two failed attempts (cannot happen in the chain)
    with pytest.raises(M.Refused, match="has not failed"):
        M.reopen_scene(root, "s998001")
    assert M.reopen_scene(root, "s998003")["action"] == "not_dead"                    # never started: left alone


def test_a_redraw_is_recorded_in_the_done_marker_and_the_lists(root, monkeypatch):
    monkeypatch.setattr(M, "MAX_ATTEMPTS", 6)
    sid = "s998002"                                                                 # DEV by the plan's void object split
    two_failed(root, sid)
    M.reopen_scene(root, sid)
    make_done(root, sid, attempt=2, seed=2999)
    d = json.loads(M.done_file(root, sid).read_text())
    assert d["attempt"] == 2 and d["seed"] == 2999 and d["redraw"] is True
    assert [(e["attempt"], e["seed"], e["status"]) for e in d["earlier_attempts"]] == [(0, 999, "failed"), (1, 1999, "failed")] and "E2_near_plane" in d["earlier_attempts"][1]["reason"]
    make_done(root, "s998000")
    make_done(root, "s998001", attempt=1, seed=1999)
    summary, problems = M.build_lists(root, root / "plan" / "plan.json")
    assert problems == [] and summary["counts"]["dead"] == 0 and summary["counts"]["done"] == 3
    s = summary["scenes"]
    assert s[sid]["redraw"] is True and s[sid]["attempt_used"] == 2 and s[sid]["seed_used"] == 2999 and s[sid]["reopened"] is True and s[sid]["listed"]
    assert [s[sid]["attempts"][str(k)]["status"] for k in range(3)] == ["failed", "failed", "done"] and [s[sid]["attempts"][str(k)]["seed"] for k in range(3)] == [999, 1999, 2999]
    assert s["s998000"]["redraw"] is False and s["s998001"]["redraw"] is False and s["s998001"]["attempt_used"] == 1 and s["s998000"]["reopened"] is False      # a second attempt is not a re-draw
    assert summary["n_redrawn"] == 1 and summary["redrawn_scenes"] == [sid] and summary["max_attempts"] == 6 and summary["original_attempts"] == 2
    assert summary["attempt_used_counts"] == {"0": 1, "1": 1, "2": 1} and "VOID" in summary["redraw_rule"] and "easy_split_v2" in summary["redraw_rule"]
    assert sid in [ln.split("\t")[0] for ln in (root / "lists" / "all" / "T6.txt").read_text().splitlines()]
    # with the default of two attempts a scene's attempt 2 is not even looked at: the summary then lists attempts 0 and 1 only
    monkeypatch.setattr(M, "MAX_ATTEMPTS", 2)
    s2, _ = M.build_lists(root, root / "plan" / "plan.json")
    assert sorted(s2["scenes"][sid]["attempts"]) == ["0", "1"] and s2["scenes"][sid]["redraw"] is True and s2["redrawn_scenes"] == [sid]


def test_redraw_of_a_dead_scene_through_the_sbatch(tmp_path):
    root = tmp_path / "S" / "mf3d"
    fx.write_plan(root, ["s998000", "s998001"])
    code = make_fake_code(tmp_path)
    # first pass (the defaults): both attempts of s998001 fail the stock gate -> dead after two renders
    r = scene_run(tmp_path, code, 1, "gate@gen@s998001@999,gate@gen@s998001@1999")
    assert M.scene_state(root, "s998001") == "dead" and scene_calls(tmp_path, "s998001") == ["T0@999", "T0@1999"], r.stdout
    assert "max attempts 2 reopen 0" in r.stdout
    # the re-draw: MF3_MAX_ATTEMPTS=6 and MF3_REOPEN=1 for that scene only; seed 2999 fails the stock gate once more, seed 3999 passes
    ex = {"MF3_MAX_ATTEMPTS": "6", "MF3_REOPEN": "1"}
    r = scene_run(tmp_path, code, 1, "gate@gen@s998001@2999", ex)
    assert r.returncode == 0 and M.scene_state(root, "s998001") == "done", r.stdout
    assert scene_calls(tmp_path, "s998001") == ["T0@999", "T0@1999", "T0@2999", "T0@3999", "T2@3999", "T6@3999"], scene_calls(tmp_path, "s998001")
    assert "max attempts 6 reopen 1" in r.stdout and "reopened s998001: next attempt 2" in r.stdout and "attempt 2 FAILED" in r.stdout and "s998001: DONE (attempt 3)" in r.stdout
    assert not M.dead_file(root, "s998001").exists() and (root / "state" / "dead_first_pass" / "s998001.json").exists()
    d = json.loads(M.done_file(root, "s998001").read_text())
    assert d["attempt"] == 3 and d["seed"] == 3999 and d["redraw"] is True and [e["seed"] for e in d["earlier_attempts"]] == [999, 1999, 2999]
    assert all(json.loads(M.qa_file(root, lab, "s998001").read_text())["attempt"] == 3 for lab in M.LABELS)
    for k in (0, 1, 2):
        assert (root / "rejected" / f"s998001.a{k}" / "reason.txt").exists()
    # a finished scene is never touched by the same switch (its task ends at the refused reopen, nothing is rendered)
    n0 = len(calls(tmp_path))
    r = scene_run(tmp_path, code, 1, "", ex)
    assert r.returncode == 0 and "reopen of s998001 refused" in r.stdout and len(calls(tmp_path)) == n0 and M.scene_state(root, "s998001") == "done"
    # a scene that was never started simply runs (not_dead): s998000 is done by its first attempt
    r = scene_run(tmp_path, code, 0, "", ex)
    assert r.returncode == 0 and M.scene_state(root, "s998000") == "done" and scene_calls(tmp_path, "s998000") == ["T0@999", "T2@999", "T6@999"] and "is not dead" in r.stdout
    # all six attempts fail: dead again, with the six seeds on record, and the task does not run a seventh round
    root2 = tmp_path / "S2" / "mf3d"
    fx.write_plan(root2, ["s998000"])
    env2 = {"MF3_S": str(tmp_path / "S2"), "MF3_ROOT": str(root2)}
    fail_all = ",".join(f"gate@gen@s998000@{s}" for s in (999, 1999, 2999, 3999, 4999, 5999))
    r = scene_run(tmp_path, code, 0, fail_all, dict(ex, **env2))
    assert r.returncode == 0 and M.scene_state(root2, "s998000") == "dead", r.stdout
    assert [a["seed"] for a in json.loads(M.dead_file(root2, "s998000").read_text())["attempts"]] == [999, 1999, 2999, 3999, 4999, 5999] and "too many rounds" not in r.stdout


def test_the_cli_reopen_command(tmp_path, monkeypatch, capsys):
    root = tmp_path / "S" / "mf3d"
    fx.write_plan(root, ["s998000", "s998001"])
    monkeypatch.setattr(M, "MAX_ATTEMPTS", 6)
    two_failed(root, "s998000")
    assert M.main(["reopen", "--sid", "s998000", "--out", str(root)]) == 0
    assert "reopened s998000: next attempt 2 (max attempts 6)" in capsys.readouterr().out
    assert M.main(["reopen", "--sid", "s998000", "--out", str(root)]) == 0 and "not dead" in capsys.readouterr().out
    make_done(root, "s998001")
    assert M.main(["reopen", "--sid", "s998001", "--out", str(root)]) == 2 and "REFUSED" in capsys.readouterr().err
