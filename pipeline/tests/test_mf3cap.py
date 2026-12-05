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
    assert f"DRY: sbatch --parsable --export=ALL --array=0-3%12 --dependency=afterok:<smoke_job> {code}/scripts/bouchet/mf3_scene.sbatch" in out
    assert f"DRY: sbatch --parsable --export=ALL --dependency=afterany:<array_job> {code}/scripts/bouchet/mf3_final.sbatch" in out
    assert "scenes 4" in out and "(s998000 s998002)" in out                                  # the first MetaFood3D scene and the first open-licence scene
    assert f'bash scripts/tools/cluster_wait.sh --prefix mf3_ --marker "{root}/ctl/DONE" --fail-marker "{root}/FAILED"' in out
    assert out.count("sbatch --parsable") == 3 and not root.exists()                           # nothing created, nothing submitted
    # modes
    r = run_sh([REPO / "scripts/bouchet/mf3_submit.sh", code], {"DRY": "1", "S": str(S), "SMOKE": "0", "THROTTLE": "5"})
    out = r.stdout + r.stderr
    assert "mf3_smoke" not in out.replace("smoke 0", "") and f"--array=0-3%5 {code}/scripts/bouchet/mf3_scene.sbatch" in out and "afterok" not in out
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
    bad = f"gate@{Path(scan_dir).parent.parent.name}@{Path(scan_dir).name}@{gt['provenance']['seed']}" in os.environ.get("MF3_FAKE", "").split(",")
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
                                   and "=> OK" in ln for ln in lines), lines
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
