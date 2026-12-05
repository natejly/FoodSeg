"""tools.seal2_finalize (docs/CONFIRM2_CAPTURE.md): the consistency checks of the final files and the FINAL_OK marker, on a synthetic CONFIRM-2 output tree (no cluster data, no Blender)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import seal2cap as S2  # noqa: E402
from test_confirmcap import _mrow, _qa_rec  # noqa: E402
from test_seal2cap import TOL, _put, _rep_rec, crow, write_queue  # noqa: E402
from tools import seal2_finalize as F  # noqa: E402

SIDS = ["s996000", "s997000", "s996001", "s997001"]


def _variants(root: Path, sid: str, labels=("stock", "T2", "rep2", "rep3")):
    for v in ("v3b_nom", "v3b_high"):
        for lab in labels:
            d = root / v / lab / sid
            (d / "depth").mkdir(parents=True, exist_ok=True)
            for i in range(24 if lab == "stock" else 32):
                (d / "depth" / f"{i:06d}.f32").write_bytes(b"")
            (d / "gt.json").write_text(json.dumps({"lidar_params": {"profile": v}}))


@pytest.fixture()
def tree(tmp_path, monkeypatch):
    out = tmp_path / "root"
    monkeypatch.setattr(S2, "OUT_DEFAULT", str(out))
    monkeypatch.setattr(S2, "ND_DEFAULT", str(out / "ng"))
    monkeypatch.setattr(S2, "PLAN_DEFAULT", str(out / "plan"))
    (out / "plan").mkdir(parents=True)
    (out / "ng").mkdir()
    write_queue(out / "plan/queue.jsonl", SIDS)
    rows = [crow(s, recipe=("v2" if s.startswith("s997") else "v1"), seed=(998 if s.startswith("s997") else 997)) for s in SIDS]
    live = out / "ng/manifest.jsonl"
    live.write_text("".join(json.dumps(r) + "\n" for r in rows))
    (out / "plan/families.json").write_text(json.dumps({"fam0": {"split": "test", "fresh": True}, "fam1": {"split": "test", "fresh": False}}))
    (out / "ng/lists").mkdir()
    (out / "ng/lists/confirm_plate_accepted.txt").write_text("".join(s + "\n" for s in SIDS))
    for s in SIDS:
        _put(out, f"qa/{s}.json", dict(_qa_rec(s, ok=True), identity_tolerance=TOL, identity_exact=True))
        for k in (2, 3):
            _put(out, f"qa_rep/rep{k}/{s}.json", _rep_rec(s, k))
        _variants(out / "var", s)
    assert S2.main(["snapshot"]) == 0
    (out / "DO_NOT_SCORE").write_text("sealed\n")
    lists = out / "lists"
    return {"out": out, "lists": lists, "live": live, "rows": rows}


def make_lists(t, n_primary=2):
    out, lists = t["out"], t["lists"]
    assert S2.main(["lists", "--dest", str(lists), "--var", str(out / "var"), "--ng2-list", str(out / "ng/lists/confirm_plate_accepted.txt"), "--n-primary", str(n_primary)]) == 0
    assert S2.main(["e2only", "--dest", str(lists)]) == 0
    (lists / "readiness.json").write_text(json.dumps({"ok": True, "n_scans_checked": 12, "problems": {}}))
    for lab in ("T2", "rep2", "rep3"):
        (lists / f"meta_join_check_{lab}.json").write_text(json.dumps({"ok": True, "n_scenes": 4}))


def fin(t, **kw):
    return F.check(t["out"], t["lists"], t["out"] / "manifest_c2.jsonl", t["live"], t["out"] / "plan/queue.jsonl", t["out"] / "plan/families.json", **kw)


def test_consistent_final_files_give_final_ok_and_the_target_flag(tree):
    make_lists(tree, n_primary=2)
    r = fin(tree, n_primary=2)
    assert r["ok"] is True, r["problems"]
    assert r["n_accepted"] == 4 and r["n_all4"] == 4 and r["n_primary"] == 2 and r["target_met"] is True and set(r["sha256"]) >= {"confirm2_plates_all4.txt", "confirm2cap_summary.json"}
    assert (tree["lists"] / "confirm2_plates_primary.txt").read_text().split() == ["s996000", "s997000"]            # the first two in QUEUE order, listed by id
    rc = F.main(["--out", str(tree["out"]), "--lists", str(tree["lists"]), "--manifest", str(tree["out"] / "manifest_c2.jsonl"), "--live", str(tree["live"]), "--queue", str(tree["out"] / "plan/queue.jsonl"),
                 "--families", str(tree["out"] / "plan/families.json"), "--n-primary", "2"])
    assert rc == 0 and (tree["lists"] / "FINAL_OK").exists() and not (tree["lists"] / "FINAL_FAILED.json").exists()
    assert json.loads((tree["lists"] / "FINAL_OK").read_text())["target_met"] is True
    make_lists(tree, n_primary=9)                                                                                    # fewer scenes than the target: consistent, but the flag says so
    r2 = fin(tree, n_primary=9)
    assert r2["ok"] is True and r2["target_met"] is False and r2["n_primary"] == 4


@pytest.mark.parametrize("what", ["readiness", "do_not_score", "variants", "primary", "pending", "foreign_id", "join", "e2only_file", "live_manifest", "ng2_list", "family"])
def test_every_inconsistency_blocks_final_ok(tree, what):
    out, lists = tree["out"], tree["lists"]
    if what == "pending":
        (out / "qa_rep/rep3/s997001.json").unlink()
    if what == "variants":
        import shutil
        shutil.rmtree(out / "var/v3b_high/rep2/s996001")
    if what == "live_manifest":
        tree["live"].write_text(tree["live"].read_text() + json.dumps(crow("s996002")) + "\n")
    if what == "ng2_list":
        (out / "ng/lists/confirm_plate_accepted.txt").write_text("s996000\n")
    if what == "family":
        (out / "plan/families.json").write_text(json.dumps({"fam0": {"split": "train"}, "fam1": {"split": "test"}}))
    make_lists(tree, n_primary=2)
    if what == "readiness":
        (lists / "readiness.json").write_text(json.dumps({"ok": False, "problems": {"rep2/s996000": ["x"]}}))
    if what == "do_not_score":
        (out / "DO_NOT_SCORE").unlink()
    if what == "primary":
        (lists / "confirm2_plates_primary.txt").write_text("s996001\ns997001\n")
    if what == "foreign_id":
        (lists / "confirm2_plates_all4.txt").write_text((lists / "confirm2_plates_all4.txt").read_text() + "s990001\n")
    if what == "join":
        (lists / "meta_join_check_rep3.json").write_text(json.dumps({"ok": False}))
    if what == "e2only_file":
        (lists / "confirm2_e2only_rep2.txt").unlink()
    r = fin(tree, n_primary=2)
    assert r["ok"] is False and r["problems"], what
    rc = F.main(["--out", str(out), "--lists", str(lists), "--manifest", str(out / "manifest_c2.jsonl"), "--live", str(tree["live"]), "--queue", str(out / "plan/queue.jsonl"), "--families", str(out / "plan/families.json"), "--n-primary", "2"])
    assert rc == 1 and (lists / "FINAL_FAILED.json").exists() and not (lists / "FINAL_OK").exists()


def test_a_crash_is_a_failed_final_not_a_traceback(tree):
    rc = F.main(["--out", str(tree["out"]), "--lists", str(tree["lists"]), "--manifest", str(tree["out"] / "manifest_c2.jsonl")])      # no summary written yet
    assert rc == 1 and "finalize crashed" in (tree["lists"] / "FINAL_FAILED.json").read_text()


def test_a_scene_left_open_after_the_chain_ended_is_reported_not_a_failure(tree):
    out = tree["out"]
    tree["live"].write_text(tree["live"].read_text() + json.dumps(dict(crow("s996005"), status="rejected")) + "\n")       # a rejected first attempt whose retry was never run
    assert S2.main(["snapshot"]) == 0
    make_lists(tree, n_primary=2)
    (out / "ng/sets_done").write_text("val\ntrain\n")
    r = fin(tree, n_primary=2)                                                                                       # the chain has NOT ended: an open scene is a problem
    assert r["ok"] is False and any("still open" in p for p in r["problems"])
    (out / "ng/sets_done").write_text("val\ntrain\nconfirm\n")                                                       # target reached: the chain has ended
    r = F.check(out, tree["lists"], out / "manifest_c2.jsonl", tree["live"], out / "plan/queue.jsonl", out / "plan/families.json", n_primary=2, nd=out / "ng")
    assert r["ok"] is True and r["open_scenes_after_the_chain_ended"] == 1
    (out / "ng/sets_done").write_text("val\ntrain\n")
    (out / "ng/STOP").write_text("")                                                                                 # or a STOP file
    r = F.check(out, tree["lists"], out / "manifest_c2.jsonl", tree["live"], out / "plan/queue.jsonl", out / "plan/families.json", n_primary=2, nd=out / "ng")
    assert r["ok"] is True
