"""eval.valcap / tools.valcap_e2cause / tools.valcap_finalize (docs/VAL_CAPTURE.md): the low-ring second capture of the NON-sealed validation plate scenes as a thin wrapper over eval.confirmcap.
Synthetic fixtures only (no cluster data, no Blender)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import confirmcap as C  # noqa: E402
from eval import valcap as V  # noqa: E402
from test_confirmcap import _depth_clean, _mrow, _qa_rec, _row, _stock, _write_manifest  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def vrow(sid, **kw):
    kw.setdefault("setname", "val")
    kw.setdefault("seed", 993)
    return _mrow(sid, **kw)


# ------------------------------------------------------------------------------------------------------------------------ selection, patching
def test_selection_is_accepted_plate_val_only_and_never_confirm():
    rows = [vrow("s992202"), vrow("s992201", status="rejected"), vrow("s992201", attempt=1, seed=1993), vrow("s992203", kind="bowl"), _mrow("s990001"),            # CONFIRM row: ignored, not selected
            vrow("s993200", recipe="v2", seed=994), vrow("s992204", status="gen_failed"), _mrow("s994000", setname="train"), _mrow("s991000", recipe="v2", seed=992)]
    acc = V.accepted_plate_val(rows)
    assert [r["scene"] for r in acc] == ["s992201", "s992202", "s993200"] and [r["attempt"] for r in acc] == [1, 0, 0]
    assert V.accepted_plate_val(list(reversed(rows))) == acc
    with pytest.raises(ValueError, match="REFUSED"):
        V.accepted_plate_val([vrow("s990005")])                                           # a row that says val but carries a CONFIRM id
    with pytest.raises(ValueError, match="outside the validation range"):
        V.accepted_plate_val([vrow("s994005")])
    with pytest.raises(ValueError):
        V.accepted_plate_val([dict(vrow("s992209"), dish="bowl")])
    assert V.accepted_plate_val([_mrow(f"s990{k:03d}") for k in range(5)]) == []         # a CONFIRM-only manifest selects nothing
    assert C.accepted_plate_confirm([vrow("s992202")]) == []                              # confirmcap itself is untouched: its selection still means CONFIRM only


def test_patched_installs_and_restores():
    orig = C.accepted_plate_confirm
    rows = [vrow("s992202"), _mrow("s990001")]
    assert [r["scene"] for r in C.accepted_plate_confirm(rows)] == ["s990001"]
    with V.patched():
        assert [r["scene"] for r in C.accepted_plate_confirm(rows)] == ["s992202"]
        r = C.rows_from_manifest(rows)[0]
        assert r["sid"] == "s992202" and r["set"] == "val" and r["assets"].endswith("plan/assets_val.jsonl") and r["seed"] == "993" and r["stock_root"].endswith("nightgen2/gen")
        assert C.LOW_CAMERA_NOTE == V.VAL_LOW_CAMERA_NOTE
    assert C.accepted_plate_confirm is orig and C.PRIMARY_STATEMENT != V.VAL_PRIMARY_STATEMENT
    with pytest.raises(RuntimeError):
        with V.patched():
            raise RuntimeError("x")
    assert C.accepted_plate_confirm is orig                                                # restored after an error too


def test_render_args_of_a_val_row_are_the_stock_generation_command():
    row = C.row_from_manifest(vrow("s993200", recipe="v2", seed=994))
    a = C.render_args(row, "T2", "/o", "/c", "/b")
    assert a[a.index("--assets") + 1].endswith("plan/assets_val.jsonl") and a[a.index("--start") + 1] == "993200" and a[a.index("--seed") + 1] == "994" and "--recipe" in a and "--keep-raw" in a
    assert a[a.index("--root") + 1] == "/o/T2" and "--from-settled" in a and a[a.index("--lowring") + 1] == "T2"


def test_claim_validates_plate_for_every_set_and_refuses_confirm(tmp_path):
    _stock(tmp_path, "s992202")
    _stock(tmp_path, "s992203", kind="bowl")
    r_ok = _row(tmp_path, "s992202", seed=991, set="val")
    r_bowl = _row(tmp_path, "s992203", seed=991, set="val")
    assert C.check_row_vs_stock(r_bowl) is None                                            # confirmcap's own check does not look at the container kind for set val ...
    assert "plates only" in V.check_row_vs_stock_val(r_bowl)                               # ... the wrapper does
    assert V.check_row_vs_stock_val(r_ok) is None
    assert "REFUSED" in V.check_row_vs_stock_val(_row(tmp_path, "s990001", seed=991))
    out = tmp_path / "out"
    got = C.claim_next([r_bowl, r_ok], out, ["T2"], "j1", validate=V.check_row_vs_stock_val)
    assert got[0]["sid"] == "s992202" and C.dead_path(out, "T2", "s992203").exists()       # the bowl row is marked dead with the reason, never rendered


def test_cli_claim_rows_and_cmd(tmp_path, capsys):
    man = _write_manifest(tmp_path, [vrow("s992202"), vrow("s993200", recipe="v2", seed=994), _mrow("s990001")])
    assert V.main(["rows", "--manifest", str(man)]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert [ln.split("\t")[0] for ln in lines] == ["s992202", "s993200"]
    assert lines[0].split("\t")[-1] == "val" and lines[1].split("\t")[10] == "v2"
    assert V.main(["cmd", "--row", lines[1], "--arm", "T2", "--out", "/o", "--code", "/c"]) == 0
    assert "--recipe\0v2" in capsys.readouterr().out
    rows_file = tmp_path / "rows.tsv"
    rows_file.write_text("s990001\tng2\t/x\n")
    with pytest.raises(SystemExit, match="REFUSED"):
        V.main(["claim", "--rows", str(rows_file), "--out", str(tmp_path / "o")])             # a rows file with a CONFIRM id is refused (confirmcap's rule, still active)


# ------------------------------------------------------------------------------------------------------------------------ lists, e2only (val names)
def test_lists_e2only_and_strict_with_val_names(tmp_path):
    mrows = [vrow("s992200", fresh=(True, True)), vrow("s992201", recipe="v2", seed=994, fresh=(False, False)), vrow("s992202"), vrow("s992203"), vrow("s992204"), _mrow("s990001")]
    out, qa, gate = tmp_path / "out", tmp_path / "qa", tmp_path / "gate"
    qa.mkdir()
    gate.mkdir()
    tol = {"rel": 1e-12, "abs": 1e-12}

    def rec(sid, exact, **kw):
        q = _qa_rec(sid, **kw)
        q.update(identity_tolerance=tol, identity_exact=exact)
        return q
    recs = {"s992200": rec("s992200", True, ok=True), "s992201": rec("s992201", False, ok=True, recipe="v2"), "s992202": rec("s992202", True, gates=["E2_near_plane"]),
            "s992203": rec("s992203", True, gates=["E2_near_plane", "F3_depth_vs_clean"])}
    for s, q in recs.items():
        (qa / f"{s}.json").write_text(json.dumps(q))
    (qa / "s990001.json").write_text(json.dumps(rec("s990001", True, ok=True)))            # a stray CONFIRM record is never read
    _depth_clean(out, "s992202", {27: 0.041})
    (gate / "s992202.json").write_text(json.dumps({"checks": {"E2_near_plane": {"depth_clean_min_m": 0.041}}}))
    man = _write_manifest(tmp_path, mrows)
    dest = tmp_path / "dest"
    base = ["--manifest", str(man), "--out", str(out), "--qa-dir", str(qa), "--dest", str(dest)]
    assert V.main(["lists"] + base) == 0
    assert (dest / "val_plates_both.txt").read_text() == "s992200\ns992201\n" and (dest / "val_plates_strict.txt").read_text() == "s992200\n"
    sm = json.loads((dest / "valcap_summary.json").read_text())
    assert sm["set"] == "val" and sm["n_accepted_plate_confirm"] == 5 and sm["n_both_pass"] == 2 and sm["n_pending"] == 1 and sm["pending"] == ["s992204"] and "s990001" not in sm["scenes"]
    assert sm["identity"]["in_list_exact"] == 1 and sm["identity"]["in_list_roundoff_only"] == 1 and sm["identity_tolerance"] == tol
    assert sm["failure_breakdown"]["classes"] == {"e2_only": 1, "e2_plus_other": 1, "pass": 2} and "val_plates_both.txt" in sm["failure_breakdown"]["primary_list_statement"]
    assert "VAL capture" in (dest / "valcap_summary.md").read_text() and "CONFIRM capture" not in (dest / "valcap_summary.md").read_text()
    assert C.accepted_plate_confirm.__module__ == "eval.confirmcap" and C.PRIMARY_STATEMENT != V.VAL_PRIMARY_STATEMENT          # nothing stays patched
    assert V.main(["e2only"] + base + ["--gate-dir", str(gate)]) == 0
    assert (dest / "val_plates_e2only.txt").read_text() == "s992202\t27\n" and not (dest / "confirm_plates_e2only.txt").exists()
    # a QA record made with another tolerance is refused (the list never mixes rules)
    with pytest.raises(ValueError):
        V.main(["lists"] + base + ["--identity-tol-rel", "0", "--identity-tol-abs", "0"])


# ------------------------------------------------------------------------------------------------------------------------ the cause analysis
def _lookat_c2w(eye, target, up=(0, 0, 1)):
    eye, target, up = (np.array(x, float) for x in (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = r, u, -f, eye          # camera axes +X right, +Y up, -Z forward
    return T


W_IMG, H_IMG, DW, DH = 640, 480, 64, 48


def _synthetic_scan(tmp_path, sid="s992202", n_frames=3):
    """Three frames of a made-up scene: frame 1 has a pixel 0.05 m from the camera on a distractor (label 253, 'bottle'), frame 2 has one 0.08 m away on a food item, frame 0 is clear (0.30 m)."""
    scan = tmp_path / "scans" / sid
    (scan / "gt" / "depth_clean").mkdir(parents=True)
    K = [[500.0, 0, 320.0], [0, 500.0, 240.0], [0, 0, 1.0]]
    base = [_lookat_c2w((0.30, 0.0, 0.12), (0.0, 0.0, 0.02)), _lookat_c2w((0.0, 0.30, 0.12), (0.0, 0.0, 0.02)), _lookat_c2w((-0.30, 0.0, 0.12), (0.0, 0.0, 0.02))]
    c2w = [base[i % 3] for i in range(n_frames)]
    frames, blocks = [], []                                           # blocks: (points (n, 3), label)
    for i in range(n_frames):
        frames.append({"index": i, "transform": np.eye(4).tolist(), "intrinsics": K, "imageWidth": W_IMG, "imageHeight": H_IMG, "depthWidth": DW, "depthHeight": DH})
    (scan / "frames.jsonl").write_text("".join(json.dumps(f) + "\n" for f in frames))
    depths = [np.full((DH, DW), 0.30, "<f4") for _ in range(n_frames)]
    depths[1][20, 30] = 0.05
    depths[2][10, 40] = 0.08
    for i, d in enumerate(depths):
        d.tofile(scan / "gt" / "depth_clean" / f"{i:06d}.f32")
    from tools import valcap_e2cause as E
    for i, (px, lab) in {1: ((30, 20), 253), 2: ((40, 10), 1)}.items():
        only = np.zeros((DH, DW), bool)
        only[px[1], px[0]] = True
        P, _ = E.backproject(depths[i], np.array(K), c2w[i], (W_IMG, H_IMG), mask=only)
        assert len(P) == 1
        blocks.append((P + np.array([[0.0, 0.0, 0.0], [0.001, 0.0, 0.0], [0.0, 0.001, 0.0]]), lab))
    # the rest of the scene: the dish (254), the item (1), table points (252)
    th = np.linspace(0, 2 * np.pi, 200)
    blocks.append((np.stack([0.11 * np.cos(th), 0.11 * np.sin(th), np.full(200, 0.016)], 1), 254))
    blocks.append((np.stack([0.02 * np.cos(th), 0.02 * np.sin(th), np.full(200, 0.03)], 1), 1))
    gx, gy = np.meshgrid(np.linspace(-0.4, 0.4, 40), np.linspace(-0.4, 0.4, 40))
    blocks.append((np.stack([gx.ravel(), gy.ravel(), np.zeros(1600)], 1), 252))
    X = np.concatenate([b[0] for b in blocks])
    lab = np.concatenate([np.full(len(b[0]), b[1], np.uint8) for b in blocks])
    np.savez(scan / "gt" / "points.npz", xyz=X.astype(np.float32), label=lab)
    (scan / "gt.json").write_text(json.dumps({"world_to_arkit": np.eye(4).tolist(), "items": [{"id": 1, "name": "kiwi", "category": "Kiwi"}], "container": {"kind": "plate"}}))
    spec = {"camera": {"c2w": [c.tolist() for c in c2w]}, "container": {"kind": "plate", "R": 0.12, "H": 0.018, "rim_w": 0.009, "well_r": 0.065},
            "distractors": [{"name": "bottle", "location": [0.25, 0.0, 0.0], "glass": True}], "mat": None, "table": {}}
    return scan, spec


def test_backproject_and_cause_of_the_closest_pixel(tmp_path):
    pytest.importorskip("scipy")
    from tools import valcap_e2cause as E
    scan, spec = _synthetic_scan(tmp_path)
    rec = E.scene_record("s992202", scan, spec, thr=0.10)
    fr = {f["frame"]: f for f in rec["frames"]}
    assert sorted(fr) == [1, 2] and rec["min_depth_stock_frames_m"] == pytest.approx(0.05, abs=1e-6)
    assert fr[1]["level"] == "fail" and fr[1]["cause"] == "table_object" and fr[1]["object"]["name"] == "bottle" and fr[1]["min_depth_m"] == pytest.approx(0.05, abs=1e-6)
    assert fr[1]["camera"]["height_m"] == pytest.approx(0.12) and fr[1]["camera"]["radius_m"] == pytest.approx(0.30) and fr[1]["nearest_gt_sample_to_camera"]["dist_m"] > 0.04
    assert fr[2]["level"] == "warn" and fr[2]["cause"] == "food_item" and fr[2]["object"]["name"] == "kiwi"
    assert fr[1]["kind"] == "stock_frame"                                                    # (3 frames only: all below the 24-frame stock boundary)
    assert rec["distractors"][0]["name"] == "bottle" and rec["items"][0]["name"] == "kiwi" and rec["dish"]["R_m"] == 0.12


def test_low_camera_nearest_gt_and_kind_boundary(tmp_path):
    pytest.importorskip("scipy")
    from tools import valcap_e2cause as E
    scan, spec = _synthetic_scan(tmp_path, n_frames=26)
    rec = E.scene_record("s992202", scan, spec, thr=0.10)
    assert [x["frame"] for x in rec["low_camera_nearest_gt"]] == [24, 25] and all(x["dist_m"] > 0.0 and x["what"] for x in rec["low_camera_nearest_gt"])
    assert rec["min_depth_low_frames_m"] == pytest.approx(0.30, abs=1e-6) and rec["n_frames"] == 26
    assert {f["frame"]: f["kind"] for f in rec["frames"]} == {1: "stock_frame", 2: "stock_frame"}
    # a close pixel on a LOW frame is a low_frame record
    d = np.fromfile(scan / "gt" / "depth_clean" / "000025.f32", "<f4").reshape(DH, DW)
    d[5, 5] = 0.04
    d.tofile(scan / "gt" / "depth_clean" / "000025.f32")
    rec = E.scene_record("s992202", scan, spec, thr=0.10)
    f25 = [f for f in rec["frames"] if f["frame"] == 25][0]
    assert f25["kind"] == "low_frame" and f25["level"] == "fail" and f25["min_depth_m"] == pytest.approx(0.04, abs=1e-6) and f25["px_uv_depth_grid"] == [5, 5]
    assert E.primary(rec)["frame"] == 25 and rec["min_depth_low_frames_m"] == pytest.approx(0.04, abs=1e-6)


def test_classify_dish_table_mat_and_unlabelled(tmp_path):
    pytest.importorskip("scipy")
    from tools import valcap_e2cause as E
    scan, spec = _synthetic_scan(tmp_path)
    spec["mat"] = {"thickness": 0.006}
    g = E.SceneGeo(scan, spec)
    th = 0.3
    rim = [0.11 * np.cos(th), 0.11 * np.sin(th), 0.016]
    out = g.classify(np.array([rim, [0.2, 0.2, 0.0005], [0.45, 0.45, 0.002], [0.45, -0.45, 0.006], [0.0, 0.0, 0.2]]))
    assert [o["cause"] for o in out] == ["dish_rim", "table", "table", "mat", "unlabelled"]
    assert out[0]["object"]["kind"] == "plate" and out[3]["object"]["thickness_m"] == 0.006
    well = g.classify(np.array([[0.02 * np.cos(1.0), 0.02 * np.sin(1.0), 0.03]]))
    assert well[0]["cause"] == "food_item" and well[0]["object"]["name"] == "kiwi"


def test_run_over_scenes_counts_causes_and_checks_qa_tolerance(tmp_path):
    pytest.importorskip("scipy")
    from tools import valcap_e2cause as E
    out = tmp_path / "out"
    for sid in ("s992202", "s992203"):
        scan, spec = _synthetic_scan(out / "T2", sid)
        (out / "T2" / "specs" / sid).mkdir(parents=True)
        (out / "T2" / "specs" / sid / "spec.json").write_text(json.dumps(spec))
    qa = tmp_path / "qa"
    qa.mkdir()
    tol = {"rel": 1e-12, "abs": 1e-12}
    q1 = dict(_qa_rec("s992202", gates=["E2_near_plane"]), identity_tolerance=tol)
    q2 = dict(_qa_rec("s992203", ok=True), identity_tolerance=tol)
    (qa / "s992202.json").write_text(json.dumps(q1))
    (qa / "s992203.json").write_text(json.dumps(q2))
    acc = V.accepted_plate_val([vrow("s992202"), vrow("s992203")])
    res = E.run(acc, qa, out, "T2", identity_tol=tol)
    assert res["n_scenes_with_t2_scan"] == 2 and res["n_scenes"] == 1 and res["scene_cause_counts"] == {"table_object": 1} and res["frame_cause_counts"] == {"table_object": 1}
    assert res["e2_only_scene_cause_counts"] == {"table_object": 1} and res["primary_cause_by_scene"] == {"s992202": "table_object"}
    assert res["near_miss_low_frames_warn_level"]["n_frames"] == 0                          # the synthetic scans have only 3 frames: no low frames
    assert res["scenes"]["s992203"]["e2_failed"] is False and "s992203" not in res["primary_cause_by_scene"]          # the verdict is the QA record's; only E2-failed scenes enter the counts
    md = E.markdown(res)
    assert "table_object" in md and "bottle" in md and "s992202" in md
    with pytest.raises(ValueError):
        E.run(acc, qa, out, "T2", identity_tol=None)                                        # a QA record made with another tolerance is refused


def test_e2cause_thresholds_are_the_gates_own():
    pytest.importorskip("scipy")
    from synth.qa_geom import GEOM_THRESH
    from tools import valcap_e2cause as E
    assert E.FAIL_M == GEOM_THRESH["E2_near_m"]["fail"] == C.E2_FAIL_M and E.WARN_M == GEOM_THRESH["E2_near_m"]["warn"]


# ------------------------------------------------------------------------------------------------------------------------ files
def test_scripts_use_only_the_val_root_and_job_prefix():
    for n in ("valcap_render.sbatch", "valcap_cpu.sbatch", "valcap_chain.sh", "valcap_ctl.sh", "valcap_deploy.sh"):
        t = (REPO / "scripts" / "bouchet" / n).read_text()
        code = "\n".join(ln for ln in t.splitlines() if not ln.lstrip().startswith("#"))
        assert "confirmcap/" not in code and "frozen/" not in code and "eval.confirmcap" not in code, n          # never the CONFIRM roots or the CONFIRM module entry point
        assert "$S/valcap" in code or "valcap" in code
    for n, pre in (("valcap_render.sbatch", "vcap_render"), ("valcap_ctl.sh", "vcap_ctl")):
        assert f"--job-name={pre}" in (REPO / "scripts" / "bouchet" / n).read_text()
    assert "--nice=200" in (REPO / "scripts" / "bouchet" / "valcap_chain.sh").read_text() and "GPU_H_BUDGET=${GPU_H_BUDGET:-33}" in (REPO / "scripts" / "bouchet" / "valcap_ctl.sh").read_text()


def test_nothing_in_the_new_modules_writes_pictures_except_the_overlay():
    t = (REPO / "pipeline" / "eval" / "valcap.py").read_text()
    assert "PIL" not in t and "contact_sheet" not in t and "--sheet" not in t


def test_e2report_object_level_approach_and_aggregates(tmp_path):
    pytest.importorskip("scipy")
    from tools import valcap_e2cause as E
    from tools import valcap_e2report as R
    out = tmp_path / "out"
    scan, spec = _synthetic_scan(out / "T2", "s992202", n_frames=26)
    (out / "T2" / "specs" / "s992202").mkdir(parents=True)
    (out / "T2" / "specs" / "s992202" / "spec.json").write_text(json.dumps(spec))
    # the bottle's only samples sit 0.05 m in front of frame 1's camera (0, 0.30, 0.12); frame 25 has the same pose (25 % 3 == 1): its low camera passes 0.05 m from the bottle
    d = np.fromfile(scan / "gt" / "depth_clean" / "000025.f32", "<f4").reshape(DH, DW)
    d[20, 30] = 0.05
    d.tofile(scan / "gt" / "depth_clean" / "000025.f32")
    qa = tmp_path / "qa"
    qa.mkdir()
    (qa / "s992202.json").write_text(json.dumps(dict(_qa_rec("s992202", gates=["E2_near_plane"]), identity_tolerance=None)))
    acc = V.accepted_plate_val([vrow("s992202")])
    ec = E.run(acc, qa, out, "T2", identity_tol=None)
    assert ec["scenes"]["s992202"]["e2_failed"] and any(f["kind"] == "low_frame" and f["cause"] == "table_object" for f in ec["scenes"]["s992202"]["frames"])
    rep = R.run(acc, out, ec)
    s = rep["scenes"]["s992202"]["distractors"][0]
    assert s["name"] == "bottle" and s["approach_3d_m"] == pytest.approx(0.05, abs=2e-3) and s["approach_frame"] in (25,) and s["decided_e2_failure"] is True
    assert s["cam_height_at_approach_m"] == pytest.approx(0.12) and rep["n_distractors"] == 1 and rep["low_camera_ring"]["radius_m"]["median"] == pytest.approx(0.30)
    assert rep["by_kind"]["bottle"] == {"n": 1, "decided_e2_failure": 1, "approach_lt_0.10": 1}
    md = R.markdown(rep)
    assert "bottle" in md and "by kind" in md.lower()
    assert R._bin(0.07, R.APPROACH_BINS) == "0.06-0.10" and R._bin(1.0, R.APPROACH_BINS) == ">=0.25"
