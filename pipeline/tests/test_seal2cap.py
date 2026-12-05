"""eval.seal2cap, tools.seal2_plan (docs/CONFIRM2_CAPTURE.md): the three low-ring captures of the new sealed plate set as a thin wrapper over eval.confirmcap and eval.valrep.  Synthetic fixtures only (no cluster data, no Blender)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import confirmcap as C  # noqa: E402
from eval import seal2cap as S2  # noqa: E402
from eval import valrep as V  # noqa: E402
from test_confirmcap import _mrow, _qa_rec, _stock  # noqa: E402

TOL = {"rel": 1e-12, "abs": 1e-12}


def crow(sid, **kw):
    kw.setdefault("seed", 997 if sid.startswith("s9960") or sid.startswith("s996") else 998)
    return _mrow(sid, **kw)


def write_queue(path, sids):
    path.write_text("".join(json.dumps({"n": i, "sid": s, "set": "confirm"}) + "\n" for i, s in enumerate(sids)))


# ------------------------------------------------------------------------------------------------------------------------ ids, patching
def test_ids_and_selection_accept_only_the_new_range():
    assert S2.is_c2_sid("s996000") and S2.is_c2_sid("s997149") and S2.is_c2_sid("s997999")
    assert not any(S2.is_c2_sid(s) for s in ("s990000", "s991999", "s992200", "s995369", "s998000", "s950000", "s902000"))
    rows = [crow("s996001"), crow("s996000", status="rejected"), crow("s996000", attempt=1, seed=1997), crow("s996002", kind="bowl"), crow("s997000", recipe="v2", seed=998), crow("s996003", status="gen_failed")]
    with S2.patched():
        acc = C.accepted_plate_confirm(rows)
        assert [r["scene"] for r in acc] == ["s996000", "s996001", "s997000"] and [r["attempt"] for r in acc] == [1, 0, 0]
        with pytest.raises(ValueError):
            C.accepted_plate_confirm([_mrow("s990001")])                         # a row of the FIRST sealed set is a data error here
        with pytest.raises(ValueError):
            C.accepted_plate_confirm([_mrow("s992200", setname="confirm")])
        assert C.accepted_plate_confirm([_mrow("s992200", setname="val"), _mrow("s994200", setname="train")]) == []
    with pytest.raises(ValueError):
        C.accepted_plate_confirm([crow("s996001")])                              # restored: confirmcap itself still refuses a c2 id
    assert C.CONFIRM_SID_RANGE == (990000, 992000) and C.NG2.endswith("nightgen2") and C.NG2_CFG["stock_root"].endswith("nightgen2/gen")
    with pytest.raises(RuntimeError):
        with S2.patched():
            raise RuntimeError("x")
    assert C.CONFIRM_SID_RANGE == (990000, 992000)
    with pytest.raises(SystemExit, match="REFUSED"):
        S2.refuse_ids(["s996001", "s990001"])


def test_rows_use_the_c2_roots_and_the_plan_order(tmp_path, monkeypatch):
    monkeypatch.setattr(S2, "ND_DEFAULT", str(tmp_path / "ng"))
    monkeypatch.setattr(S2, "PLAN_DEFAULT", str(tmp_path / "plan"))
    (tmp_path / "plan").mkdir()
    write_queue(tmp_path / "plan" / "queue.jsonl", ["s997000", "s996000", "s997001", "s996001"])
    rows = S2.rows_c2([crow("s996001"), crow("s996000"), crow("s997001", recipe="v2", seed=998), crow("s997000", recipe="v2", seed=998), crow("s996005")], queue=None)
    assert [r["sid"] for r in rows] == ["s997000", "s996000", "s997001", "s996001", "s996005"]        # queue order, ids not in the queue last
    r = rows[0]
    assert r["stock_root"] == str(tmp_path / "ng" / "gen") and r["plan"] == str(tmp_path / "plan" / "plan.json") and r["assets"] == str(tmp_path / "plan" / "assets_confirm.jsonl")
    assert r["recipe"] == "v2" and r["seed"] == "998" and r["pool"] == "c2" and r["set"] == "confirm"
    assert S2.plan_order(tmp_path / "plan" / "queue.jsonl")["s996001"] == 3 and S2.plan_order(tmp_path / "none.jsonl") == {}


# ------------------------------------------------------------------------------------------------------------------------ the live manifest snapshot
def test_snapshot_complete_lines_only_atomic_and_never_goes_backwards(tmp_path):
    src, dst = tmp_path / "manifest.jsonl", tmp_path / "snap" / "manifest_c2.jsonl"
    good = [json.dumps(crow("s996000")), json.dumps(crow("s996001", status="rejected")), json.dumps(crow("s997000", recipe="v2", seed=998))]
    src.write_text("\n".join([good[0], good[1], "{broken line that mentions confirm", '{"set": "confirm", "scene": "s99', good[2]]) + "\n" + good[0][:30])
    r = S2.snapshot_manifest(src, dst)
    assert r["confirm_rows"] == 3 and r["skipped_partial"] == 1 and r["lines_without_the_marker"] == 1
    assert r["accepted_plate"] == 2 and r["kept_old"] is False and dst.read_text().splitlines() == good and not list(dst.parent.glob("*.tmp*"))
    src.write_text(good[0] + "\n")                                                 # the source is being rewritten: fewer accepted rows -> keep the old snapshot
    assert S2.snapshot_manifest(src, dst)["kept_old"] and dst.read_text().splitlines() == good
    src.write_text("\n".join(good + [json.dumps(crow("s996002"))]) + "\n")
    assert S2.snapshot_manifest(src, dst)["accepted_plate"] == 3
    src.write_text(json.dumps(_mrow("s990009")) + "\n")                          # a row of the first sealed set: refused, nothing written
    with pytest.raises(ValueError, match="refuses"):
        S2.snapshot_manifest(src, tmp_path / "other.jsonl")
    assert not (tmp_path / "other.jsonl").exists()
    # the live manifest does not exist yet (the chain has not accepted a scene): an empty snapshot, no error; an existing snapshot is kept
    r0 = S2.snapshot_manifest(tmp_path / "nothing_yet.jsonl", tmp_path / "e" / "snap.jsonl")
    assert r0["source_missing"] and r0["accepted_plate"] == 0 and (tmp_path / "e" / "snap.jsonl").read_text() == ""
    assert S2.snapshot_manifest(tmp_path / "nothing_yet.jsonl", dst)["kept_old"] and dst.read_text().splitlines()[:3] == good and len(dst.read_text().splitlines()) == 4
    src.write_text(json.dumps(dict(crow("s996002"), set="val")) + "\n" + good[0] + "\n")    # a val row inside the c2 manifest is ignored (no marker), counted as a line without the marker
    assert S2.snapshot_manifest(src, tmp_path / "c.jsonl")["lines_without_the_marker"] == 1


# ------------------------------------------------------------------------------------------------------------------------ claims and commands
def _setup_stock(tmp_path, sids, seed=997):
    for s in sids:
        _stock(tmp_path, s, seed=seed)
    return {s: dict(C.row_from_manifest(crow(s), S2.c2_cfg(str(tmp_path / "ng"), str(tmp_path / "plan"))), stock_root=str(tmp_path / "stock")) for s in sids}


def test_claim_is_scene_major_in_plan_order_and_a_repeat_does_not_need_capture_1(tmp_path, monkeypatch):
    rows = _setup_stock(tmp_path, ["s996000", "s996001", "s996002"])
    order = {"s996002": 0, "s996000": 1, "s996001": 2}
    monkeypatch.setitem(S2.VALIDATORS, "rep2", lambda r: None)         # the sensor replay needs the real settled spec: tested elsewhere
    monkeypatch.setitem(S2.VALIDATORS, "rep3", lambda r: None)
    out = tmp_path / "out"
    seq = []
    for _ in range(9):
        got = S2.claim_next_c2(list(rows.values()), out, ["T2", "rep2", "rep3"], "j1", order=order)
        seq.append((got[0]["sid"], got[1]))
    assert seq == [(s, a) for s in ("s996002", "s996000", "s996001") for a in ("T2", "rep2", "rep3")]
    assert S2.claim_next_c2(list(rows.values()), out, ["T2", "rep2", "rep3"], "j1", order=order) is None
    # a finished scan / a dead marker / a live claim are skipped; the T2 scan of scene 1 never existed, yet its repeats are claimable
    out2 = tmp_path / "out2"
    (out2 / "T2" / "scans" / "s996002").mkdir(parents=True)
    (out2 / "T2" / "scans" / "s996002" / "gt.json").write_text("{}")
    first = S2.claim_next_c2(list(rows.values()), out2, ["T2", "rep2", "rep3"], "j2", order=order)
    assert first[0]["sid"] == "s996002" and first[1] == "rep2"
    with pytest.raises(ValueError):
        S2.claim_next_c2(list(rows.values()), out2, ["T2", "bogus"], "j2", order=order)


def test_claim_marks_a_failing_row_dead_per_capture(tmp_path, monkeypatch):
    rows = _setup_stock(tmp_path, ["s996000"])
    monkeypatch.setitem(S2.VALIDATORS, "rep2", lambda r: "sensor replay differs")
    monkeypatch.setitem(S2.VALIDATORS, "rep3", lambda r: None)
    out = tmp_path / "out"
    seq = []
    while True:
        got = S2.claim_next_c2(list(rows.values()), out, ["T2", "rep2", "rep3"], "j", order={})
        if got is None:
            break
        seq.append(got[1])
    assert seq == ["T2", "rep3"] and C.dead_path(out, "rep2", "s996000").exists() and "sensor replay differs" in json.loads(C.dead_path(out, "rep2", "s996000").read_text())["reason"]
    assert "REFUSED" in S2.check_row_t2(dict(rows["s996000"], sid="s990001")) and S2.check_row_t2(rows["s996000"]) is None
    assert "seed mismatch" in S2.check_row_t2(dict(rows["s996000"], seed="5"))


def test_check_row_rep_uses_the_stock_scan_only(tmp_path, monkeypatch):
    rows = _setup_stock(tmp_path, ["s996000"])
    seen = {}

    def fake(gt, sid, seed, profile, flags, ts, tol=None):
        seen.update(sid=sid, seed=seed, profile=profile, ts=ts)
        return None
    monkeypatch.setattr(V, "check_sensor_replay", fake)
    import synth.simv2 as simv2
    monkeypatch.setattr(simv2, "flags_of_spec", lambda spec: ())
    (tmp_path / "stock" / "specs" / "s996000" / "spec.json").write_text(json.dumps({"camera": {"timestamps": [0.0, 1.0]}}))
    assert S2.check_row_rep(rows["s996000"]) is None and seen == {"sid": "s996000", "seed": 997, "profile": "iphone_v2", "ts": [0.0, 1.0]}     # no T2 capture exists anywhere
    monkeypatch.setattr(V, "check_sensor_replay", lambda *a, **k: "replayed LiDAR parameters differ from the recorded ones")
    assert "LiDAR" in S2.check_row_rep(rows["s996000"])


def test_commands_for_the_three_captures(tmp_path):
    row = dict(C.row_from_manifest(crow("s997003", recipe="v2", seed=998), S2.c2_cfg("/nd", "/pl")))
    t2 = S2.build_cmd(row, "T2", "/o", "/c", "/b")
    r2 = S2.build_cmd(row, "rep2", "/o", "/c", "/b")
    r3 = S2.build_cmd(row, "rep3", "/o", "/c", "/b", keep_raw=False)

    def opt(a, flag):
        return a[a.index(flag) + 1]
    assert opt(t2, "--root") == "/o/T2" and opt(r2, "--root") == "/o/rep2" and opt(r3, "--root") == "/o/rep3"
    for a in (t2, r2, r3):
        assert opt(a, "--start") == "997003" and opt(a, "--seed") == "998" and opt(a, "--lowring") == "T2" and opt(a, "--from-settled") == "/nd/gen" and opt(a, "--recipe") == "v2"
        assert opt(a, "--assets") == "/pl/assets_confirm.jsonl" and opt(a, "--mesh-plan") == "/pl/plan.json"
    assert "--keep-raw" in t2 and "--keep-raw" in r2 and "--keep-raw" not in r3
    assert r2 == V.render_args_rep(row, 2, "/o", "/c", "/b") and t2 == C.render_args(row, "T2", "/o", "/c", "/b")
    with pytest.raises(SystemExit, match="REFUSED"):
        S2.build_cmd(dict(row, sid="s990001"), "T2", "/o", "/c", "/b")
    with pytest.raises(ValueError):
        S2.build_cmd(row, "rep9x", "/o", "/c", "/b")


def test_batch_guards(tmp_path, monkeypatch):
    base = ["--n", "1", "--start", "996001", "--root", str(S2.OUT_DEFAULT) + "/rep2", "--lowring", "T2", "--from-settled", "/x"]
    for rep, args, why in ((4, base, "repeat index"), (2, ["--n", "2", "--start", "996001"], "one scene"), (2, [a if a != "996001" else "990001" for a in base], "CONFIRM-2"),
                           (2, [a if not a.endswith("/rep2") else "/tmp/elsewhere" for a in base], "--root"), (2, [a for a in base if a != "--from-settled" and a != "/x"], "--lowring T2")):
        with pytest.raises(SystemExit, match=why):
            S2.batch_main(rep, args)
    called = {}
    import synth.batch as B
    monkeypatch.setattr(B, "main", lambda: called.update(argv=list(sys.argv)))
    assert S2.batch_main(2, base) == 0 and called["argv"][0] == "synth.batch" and "--lowring" in called["argv"]
    assert S2.main(["batch", "--rep", "3", "--"] + [a.replace("/rep2", "/rep3") for a in base]) == 0 and called["argv"][called["argv"].index("--root") + 1].endswith("/rep3")


# ------------------------------------------------------------------------------------------------------------------------ QA of a repeat without capture 1, classes
def test_qa_rep_without_capture_1_is_a_failing_record_not_a_crash(tmp_path):
    row = {"sid": "s996000", "recipe": ""}
    q = S2.qa_rep_c2(row, tmp_path, 2, identity_tol=TOL)
    assert q["ok"] is False and q["no_reference"] and S2.rep_class(q) == "no_reference" and q["identity_tolerance"] == TOL
    assert S2.rep_class(None) == "pending" and S2.rep_class(None, True) == "no_scan"
    assert S2.rep_class({"ok": True}) == "pass"
    e2 = {"ok": False, "reasons": ["qa_gate: x"], "checks": {"qa_gate": {"ok": False, "failed": ["E2_near_plane"]}}}
    assert S2.rep_class(e2) == "e2_only" and S2.rep_class(dict(e2, reasons=["a", "b"])) == "e2_plus_other"
    assert S2.qa_paths("/o", "T2", "s1") == Path("/o/qa/s1.json") and S2.qa_paths("/o", "rep3", "s1") == Path("/o/qa_rep/rep3/s1.json")
    assert S2.gate_dir_for("/g", "T2") == "/g" and S2.gate_dir_for("/g", "rep2") == "/g/rep2" and S2.gate_dir_for(None, "rep2") is None


# ------------------------------------------------------------------------------------------------------------------------ lists
def _rep_rec(sid, rep, ok=True, gates=None, extra=()):
    reasons = ([f"qa_gate: synth.qa_gate on the repeat scan: {gates!r}"] if gates else []) + list(extra)
    return {"sid": sid, "rep": rep, "arm": f"rep{rep}", "ok": ok and not gates and not extra, "reasons": reasons, "identity_tolerance": TOL,
            "checks": {"qa_gate": {"ok": not gates, "status": "fail" if gates else "pass", "failed": list(gates or [])}}}


def _put(root, rel, obj):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj))


def test_lists_all4_primary_rule_failures_and_pending(tmp_path):
    out = tmp_path / "out"
    sids = ["s996000", "s997000", "s996001", "s997001", "s996002", "s997002", "s996003"]
    rows = [crow(s, recipe=("v2" if s.startswith("s997") else "v1"), seed=(998 if s.startswith("s997") else 997)) for s in sids]
    rows += [crow("s996009", status="rejected"), crow("s996009", attempt=1, seed=1997, status="rejected"), crow("s996010", status="gen_failed", attempt=1, seed=1997)]
    write_queue(tmp_path / "queue.jsonl", sids)
    q = {s: dict(_qa_rec(s, ok=True), identity_tolerance=TOL, identity_exact=True) for s in sids}
    q["s996001"] = dict(_qa_rec("s996001", ok=False, stock_ok=False, extra_reasons=["files_stock: x"]), identity_tolerance=TOL)          # stock fails
    q["s997001"] = dict(_qa_rec("s997001", ok=False, gates=["E2_near_plane"]), identity_tolerance=TOL)                                  # capture 1: E2 only
    del q["s996003"]                                                                                                                  # capture 1 not judged yet: pending
    for s, v in q.items():
        _put(out, f"qa/{s}.json", v)
    rep = {2: {s: _rep_rec(s, 2) for s in sids}, 3: {s: _rep_rec(s, 3) for s in sids}}
    rep[3]["s996000"] = _rep_rec("s996000", 3, gates=["E2_near_plane"])                                                                 # a repeat fails only E2
    rep[2]["s997002"] = _rep_rec("s997002", 2, extra=["gt_pose: x"])                                                                     # a repeat fails another gate
    del rep[2]["s996003"]
    for k in (2, 3):
        for s, v in rep[k].items():
            _put(out, f"qa_rep/rep{k}/{s}.json", v)
    lists, sm = S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, tmp_path / "queue.jsonl", None, None, None, TOL, n_primary=2, n_queue=7)
    assert lists["confirm2_t2_both.txt"] == ["s996000", "s996002", "s997000", "s997002"]
    assert lists["confirm2_rep2_ok.txt"] == ["s996000", "s996001", "s996002", "s997000", "s997001"] and lists["confirm2_rep3_ok.txt"] == ["s996001", "s996002", "s996003", "s997000", "s997001", "s997002"]
    assert lists["confirm2_plates_all4.txt"] == ["s996002", "s997000"]
    assert lists["confirm2_plates_primary.txt"] == ["s996002", "s997000"] and sm["target_met"] is True and sm["n_all4"] == 2
    t = sm["acceptance_table"]
    assert t["generation_accepted_plate_scenes"] == 7 and t["stock_pass"] == 5 and t["T2_pass"] == 4 and t["stock_and_T2_pass"] == 4 and t["rep2_pass"] == 5 and t["rep3_pass"] == 6
    assert t["rep2_pass_given_stock_and_T2_pass"] == 3 and t["rep3_pass_given_stock_and_T2_pass"] == 3 and t["both_repeats_pass_given_stock_and_T2_pass"] == 2 and t["pending"] == 1
    assert sm["pending"] == ["s996003"] and sm["n_pending"] == 1
    assert sm["generation"]["scenes_with_a_manifest_row"] == 9 and sm["generation"]["accepted_first_attempt"] == 7 and sm["generation"]["failed"] == 2 and sm["generation"]["open"] == 0
    fl = {(f["scene"], f["capture"]): f["class"] for f in sm["failures"]}
    assert fl[("s996001", "T2+stock")] == "other" and fl[("s997001", "T2+stock")] == "e2_only" and fl[("s996000", "rep3")] == "e2_only" and fl[("s997002", "rep2")] == "other"
    assert sm["scenes"]["s996002"]["plan_index"] == 4 and sm["scenes"]["s996002"]["in_primary"] and not sm["scenes"]["s996000"]["all4"] and sm["by_recipe_all4"] == {"v1": 1, "v2": 1}
    txt = S2.summary_markdown(sm)
    assert "all four captures pass: 2" in txt and "NOT MET" not in txt and S2.failures_tsv(sm).startswith("scene\tcapture\tclass\treason")
    # the primary rule: the first N in QUEUE order, not in id order
    write_queue(tmp_path / "queue2.jsonl", ["s997000", "s996002"] + [s for s in sids if s not in ("s997000", "s996002")])
    lists2, sm2 = S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, tmp_path / "queue2.jsonl", None, None, None, TOL, n_primary=1)
    assert lists2["confirm2_plates_primary.txt"] == ["s997000"] and lists2["confirm2_plates_all4.txt"] == ["s996002", "s997000"] and not sm2["scenes"]["s996002"]["in_primary"]
    _, sm3 = S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, tmp_path / "queue2.jsonl", None, None, None, TOL, n_primary=5)
    assert sm3["target_met"] is False and sm3["n_primary"] == 2                                   # fewer than N pass: the primary list is all of them and the shortfall is stated
    # a record made with another identity tolerance refuses the list
    with pytest.raises(ValueError):
        S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, None, None, None, None, None)
    # determinism
    _, sm4 = S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, tmp_path / "queue.jsonl", None, None, None, TOL, n_primary=2, n_queue=7)
    assert sm4["inputs_digest"] == sm["inputs_digest"]


def test_dead_repeat_and_dead_capture_1_are_failures_with_reasons(tmp_path):
    out = tmp_path / "out"
    rows = [crow("s996000"), crow("s996001")]
    _put(out, "qa/s996000.json", dict(_qa_rec("s996000", ok=True), identity_tolerance=TOL))
    _put(out, "qa_rep/rep2/s996000.json", _rep_rec("s996000", 2))
    C.write_dead(out, "rep3", "s996000", rc=1, reason="render exit 1")
    C.write_dead(out, "T2", "s996001", rc=1, reason="CUDA out of memory")
    C.write_dead(out, "rep3", "s996001", rc=1, reason="render exit 1")
    _put(out, "qa_rep/rep2/s996001.json", S2.qa_rep_c2({"sid": "s996001"}, out, 2, identity_tol=TOL))
    lists, sm = S2.build_c2_lists(rows, out / "qa", out / "qa_rep", out, None, None, None, None, None, TOL)
    assert lists["confirm2_plates_all4.txt"] == [] and sm["pending"] == []
    f = {(x["scene"], x["capture"]): (x["class"], x["reasons"]) for x in sm["failures"]}
    assert f[("s996000", "rep3")][0] == "no_scan" and "render exit 1" in f[("s996000", "rep3")][1][0]
    assert f[("s996001", "T2+stock")][0] == "render_failed" and f[("s996001", "rep2")][0] == "no_reference"


# ------------------------------------------------------------------------------------------------------------------------ the variants of the repeats: device held, noise fresh
def test_repeat_variants_hold_the_device_and_draw_fresh_noise(tmp_path):
    from test_lidar_v3 import _fixture
    sid = "s996001"
    scan1, raw1 = _fixture(tmp_path / "T2src", sid=sid)
    scan2, raw2 = _fixture(tmp_path / "rep2src", sid=sid)
    scan3, raw3 = _fixture(tmp_path / "rep3src", sid=sid)
    for scan, seed in ((scan1, 997), (scan2, 997 + 1000003 * 2), (scan3, 997 + 1000003 * 3)):
        g = json.loads((scan / "gt.json").read_text())
        g["provenance"] = {"seed": seed}
        (scan / "gt.json").write_text(json.dumps(g))
    var = tmp_path / "var"
    r1 = C.make_variants(tmp_path / "T2src", "T2", [sid], var, ["v3b_nom", "v3b_high"], log=lambda *a: None)
    r2 = S2.make_variants_rep(tmp_path / "rep2src", "rep2", [sid], var, ["v3b_nom", "v3b_high"], log=lambda *a: None)
    r3 = S2.make_variants_rep(tmp_path / "rep3src", "rep3", [sid], var, ["v3b_nom", "v3b_high"], log=lambda *a: None)
    assert not r1["failed"] and not r2["failed"] and not r3["failed"] and len(r2["made"]) == 2
    for v in ("v3b_nom", "v3b_high"):
        g = {lab: json.loads((var / v / lab / sid / "gt.json").read_text()) for lab in ("T2", "rep2", "rep3")}
        assert g["T2"]["lidar_params"] == g["rep2"]["lidar_params"] == g["rep3"]["lidar_params"]              # the device (persistent bias field, amplitude, ...) is held
        assert g["rep2"]["depth_sensor"]["seed"] == 997 + 1000003 * 2 and g["rep3"]["depth_sensor"]["seed"] == 997 + 1000003 * 3 and g["T2"]["depth_sensor"]["seed"] == 0
        d = {lab: np.fromfile(var / v / lab / sid / "depth" / "000000.f32", "<f4") for lab in ("T2", "rep2", "rep3")}
        assert not np.array_equal(d["rep2"], d["rep3"]) and not np.array_equal(d["T2"], d["rep2"])           # same raw frames, independent per-frame noise
    nom, high = json.loads((var / "v3b_nom" / "rep2" / sid / "gt.json").read_text())["lidar_params"], json.loads((var / "v3b_high" / "rep2" / sid / "gt.json").read_text())["lidar_params"]
    assert nom != high                                                                                            # the two presets differ (persistent bias 1.5 vs 4.8 mm)
    again = S2.make_variants_rep(tmp_path / "rep2src", "rep2", [sid], var, ["v3b_nom"], log=lambda *a: None)      # existing variants are skipped
    assert again["skipped"] == [(sid, "v3b_nom")] and not again["made"]
    vs = S2.variant_status_c2(var, [sid], ("v3b_nom",), ("T2", "rep2", "rep3"))
    assert vs["v3b_nom/lidar_params_equal"] == [sid] and vs["v3b_nom/lidar_params_differ"] == []
    assert vs["v3b_nom/T2"] == [] and vs["v3b_nom/rep2"] == []                                                    # the 3-frame fixture does not have the 32 frames a capture must have: counted as incomplete


def test_variant_status_requires_the_frame_count(tmp_path):
    sid = "s996001"
    for lab, n in (("stock", 24), ("T2", 32), ("rep2", 31)):
        d = tmp_path / "v3b_nom" / lab / sid
        (d / "depth").mkdir(parents=True)
        for i in range(n):
            (d / "depth" / f"{i:06d}.f32").write_bytes(b"")
        (d / "gt.json").write_text(json.dumps({"lidar_params": {"a": 1}}))
    vs = S2.variant_status_c2(tmp_path, [sid], ("v3b_nom",), ("stock", "T2", "rep2"))
    assert vs["v3b_nom/stock"] == [sid] and vs["v3b_nom/T2"] == [sid] and vs["v3b_nom/rep2"] == [] and vs["v3b_nom/lidar_params_equal"] == [sid]


# ------------------------------------------------------------------------------------------------------------------------ CLI
def test_cli_rows_claim_cmd_snapshot(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(S2, "OUT_DEFAULT", str(tmp_path / "root"))
    monkeypatch.setattr(S2, "ND_DEFAULT", str(tmp_path / "root" / "ng"))
    monkeypatch.setattr(S2, "PLAN_DEFAULT", str(tmp_path / "root" / "plan"))
    (tmp_path / "root" / "plan").mkdir(parents=True)
    write_queue(tmp_path / "root" / "plan" / "queue.jsonl", ["s996001", "s996000"])
    live = tmp_path / "root" / "ng" / "manifest.jsonl"
    live.parent.mkdir(parents=True)
    live.write_text("".join(json.dumps(r) + "\n" for r in (crow("s996000"), crow("s996001"))))
    assert S2.main(["snapshot"]) == 0 and json.loads(capsys.readouterr().out)["accepted_plate"] == 2
    man = tmp_path / "root" / "manifest_c2.jsonl"
    assert man.exists()
    assert S2.main(["rows", "--out-file", str(tmp_path / "rows.tsv")]) == 0
    assert [ln.split("\t")[0] for ln in (tmp_path / "rows.tsv").read_text().splitlines()] == ["s996001", "s996000"]
    row = (tmp_path / "rows.tsv").read_text().splitlines()[0]
    assert S2.main(["cmd", "--row", row, "--arm", "rep3", "--out", str(tmp_path / "root"), "--code", "/c"]) == 0
    args = capsys.readouterr().out.split("\0")
    assert args[args.index("--root") + 1] == str(tmp_path / "root" / "rep3") and args[args.index("--start") + 1] == "996001"
    with pytest.raises(SystemExit, match="REFUSED"):                                   # a root outside the CONFIRM-2 tree (the first set's included) is refused by every command
        S2.main(["cmd", "--row", row, "--arm", "rep3", "--out", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2", "--code", "/c"])
    with pytest.raises(SystemExit, match="REFUSED"):
        S2.main(["finish", "--sid", "s990001", "--arm", "T2", "--out", str(tmp_path / "root"), "--rc", "1"])
    for s in ("s996000", "s996001"):
        _stock(tmp_path / "root" / "ng", s, seed=997)
    (tmp_path / "root" / "ng" / "stock").rename(tmp_path / "root" / "ng" / "gen")
    monkeypatch.setitem(S2.VALIDATORS, "rep2", lambda r: None)
    monkeypatch.setitem(S2.VALIDATORS, "rep3", lambda r: None)
    assert S2.main(["claim", "--out", str(tmp_path / "root"), "--arms", "T2 rep2", "--job", "j7"]) == 0
    assert capsys.readouterr().out.rstrip("\n").split("\t")[0] == "s996001"
    assert S2.main(["finish", "--sid", "s996001", "--arm", "T2", "--out", str(tmp_path / "root"), "--rc", "1"]) == 0 and capsys.readouterr().out.strip() == "retry"


def test_a_stale_failure_log_is_moved_aside_when_a_retry_succeeds(tmp_path):
    out = tmp_path / "out"
    log = out / "T2" / "failed" / "s996000.log"
    log.parent.mkdir(parents=True)
    log.write_text("RuntimeError: CUDA out of memory\n")
    assert S2.finish_c2(out, "T2", "s996000", 1) == "retry" and log.exists()                       # the first attempt failed: the log stays (a deterministic failure keeps it)
    scan = out / "T2" / "scans" / "s996000"
    scan.mkdir(parents=True)
    (scan / "gt.json").write_text("{}")
    assert S2.finish_c2(out, "T2", "s996000", 0) == "done"                                           # the retry rendered the scan
    assert not log.exists() and (out / "state/retried_logs/T2_s996000.log").read_text().startswith("RuntimeError")
    assert C.check_error_rows(out, "T2", "s996000")["ok"] is True                                    # the first set's error-rows gate no longer fails the valid capture
    with pytest.raises(SystemExit, match="REFUSED"):
        S2.finish_c2(out, "T2", "s990001", 0)


def test_one_unreadable_repeat_scan_does_not_stop_the_other_scenes_of_a_shard(tmp_path):
    from test_lidar_v3 import _fixture
    scan, raw = _fixture(tmp_path / "rep2src", sid="s996001")
    g = json.loads((scan / "gt.json").read_text())
    g["provenance"] = {"seed": 997 + 2000006}
    (scan / "gt.json").write_text(json.dumps(g))
    (tmp_path / "rep2src" / "scans" / "s996002").mkdir(parents=True)
    (tmp_path / "rep2src" / "scans" / "s996002" / "gt.json").write_text("{not json")
    r = S2.make_variants_rep(tmp_path / "rep2src", "rep2", ["s996002", "s996001"], tmp_path / "var", ["v3b_nom"], log=lambda *a: None)
    assert "s996002:gt.json" in r["failed"] and r["made"] == [("s996001", "v3b_nom")]
