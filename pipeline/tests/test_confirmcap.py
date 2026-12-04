"""eval.confirmcap (docs/CONFIRM_CAPTURE.md): the T2 re-render of the accepted PLATE CONFIRM scenes, claims, QA gates, lists.  Synthetic fixtures only (no cluster data, no Blender)."""
from __future__ import annotations

import copy
import io
import json
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import confirmcap as C  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------------------ lowring_batch.compose with a recipe-v2 stock scene
def test_compose_recipe_v2_scene_checks_the_shared_frames(tmp_path):
    """A recipe-v2 stock scene replayed with the same recipe has the same orbit: compose must still check the shared stock frames (it used to skip every check when the replay carried a recipe).
    T4 / T5 on a v1 scene (a recipe the settled scene does not have) keep the old behaviour."""
    from synth import lowring_batch as LB
    from test_lowring import _spec
    base, _, _ = _spec(9, 0, tmp_path, None, "v2")
    t2, _, _ = _spec(9, 0, tmp_path, "T2", "v2")
    assert base["recipe"]["flags"] and base["recipe"] == t2["recipe"]
    out, rec = LB.compose(base, t2)
    assert rec["stock_frames_equal"] and rec["recipe_equals_settled"] and "recipe" not in rec and len(out["camera"]["c2w"]) == 32
    bad = copy.deepcopy(t2)
    bad["camera"]["c2w"][5][1][3] += 1e-9
    with pytest.raises(RuntimeError):
        LB.compose(base, bad)
    out0, rec0 = LB.compose(base, copy.deepcopy(base))                      # T0 on a v2 scene: bit for bit
    assert rec0["camera_replay_equals_stock"]
    v1, _, _ = _spec(9, 0, tmp_path)
    t5, _, _ = _spec(9, 0, tmp_path, "T5", "v2:traj")
    out5, rec5 = LB.compose(v1, t5)                                          # unchanged: a different orbit by design, nothing to compare
    assert rec5["recipe"]["flags"] == ["traj"] and "stock_frames_equal" not in rec5


# ------------------------------------------------------------------------------------------------------------------------ which scenes, rows, command
def _mrow(sid, attempt=0, status="accepted", kind="plate", setname="confirm", layout="crowded", seed=991, recipe="v1", gap="0.1 0.4", fresh=(True, False)):
    return {"scene": sid, "attempt": attempt, "status": status, "set": setname, "container": {"kind": kind}, "layout": layout, "seed_arg": seed, "gap_mm": gap if layout == "crowded" else None,
            "recipe_requested": recipe, "recipe": recipe, "gen": {"rc": 0}, "qa": {"status": "pass", "failed": [], "warned": []},
            "items": [{"id": k + 1, "family": f"fam{k}", "family_fresh": f} for k, f in enumerate(fresh)]}


def test_selection_is_accepted_plate_confirm_only():
    rows = [_mrow("s990002"), _mrow("s990001", status="rejected"), _mrow("s990001", attempt=1, seed=1991), _mrow("s990003", kind="bowl"), _mrow("s992001", setname="val"),
            _mrow("s991000", recipe="v2", seed=992), _mrow("s990004", status="gen_failed"), _mrow("s990005", attempt=0, status="rejected")]
    acc = C.accepted_plate_confirm(rows)
    assert [r["scene"] for r in acc] == ["s990001", "s990002", "s991000"]
    assert [r["attempt"] for r in acc] == [1, 0, 0]
    assert C.accepted_plate_confirm(list(reversed(rows))) == acc                       # order independent
    with pytest.raises(ValueError):
        C.accepted_plate_confirm([dict(_mrow("s990009"), dish="bowl")])                 # the chain's `dish` field disagrees with the rendered container kind
    with pytest.raises(ValueError):
        C.accepted_plate_confirm([_mrow("s992005")])                                    # a confirm row outside the CONFIRM id range is a data error, not a scene to render


def test_rows_and_command(tmp_path):
    r1 = C.row_from_manifest(_mrow("s990001", attempt=1, seed=1991))
    r2 = C.row_from_manifest(_mrow("s991010", layout="sparse", seed=992, recipe="v2"))
    assert r1["seed"] == "1991" and r1["recipe"] == "" and r1["gap"] == "0.1 0.4" and r1["assets"].endswith("plan/assets_confirm.jsonl") and r1["stock_root"].endswith("nightgen2/gen")
    assert r2["recipe"] == "v2" and r2["gap"] == "" and r2["layout"] == "sparse"
    assert C.parse_row(C.format_row(r2)) == r2
    a1 = C.render_args(r1, "T2", "/out", "/code", "/blender")
    a2 = C.render_args(r2, "T2", "/out", "/code", "/blender")
    def opt(a, flag, n=1):
        k = a.index(flag)
        return a[k + 1:k + 1 + n]
    assert opt(a1, "--root") == ["/out/T2"] and opt(a1, "--start") == ["990001"] and opt(a1, "--seed") == ["1991"] and opt(a1, "--lowring") == ["T2"] and opt(a1, "--max-attempts") == ["1"]
    assert opt(a1, "--from-settled") == [r1["stock_root"]] and "--keep-raw" in a1 and "--no-amodal" in a1 and "--recipe" not in a1
    assert opt(a1, "--mesh-layout") == ["crowded"] and opt(a1, "--mesh-gap-mm", 2) == ["0.1", "0.4"] and "--mesh-margin-mm" not in a1
    assert opt(a2, "--recipe") == ["v2"] and opt(a2, "--mesh-margin-mm") == ["7"] and opt(a2, "--mesh-items", 2) == ["2", "4"] and "--mesh-layout" not in a2
    assert "--keep-raw" not in C.render_args(r1, "T2", "/out", "/code", "/blender", keep_raw=False)
    assert C.render_args(r1, "T2", "/out", "/code", "/blender", settle_only=True)[-1] == "--settle-only" and "--settle-only" not in a1
    buf = io.StringIO()
    with redirect_stdout(buf):
        C.main(["cmd", "--row", C.format_row(r2), "--arm", "T0", "--out", "/o", "--code", "/c"])
    got = buf.getvalue().split("\0")[:-1]
    assert got == C.render_args(r2, "T0", "/o", "/c", f"{C.P}/blender/blender-4.2.1-linux-x64") and got[got.index("--lowring") + 1] == "T0"


def test_render_args_follow_the_stock_generation_command():
    """Every generator option of ng2_worker.sbatch's synth.batch call is passed to the re-render with the same value (drift guard: the replay must see the stock arguments)."""
    f = REPO / "scripts/bouchet/ng2_worker.sbatch"
    if not f.exists():
        pytest.skip("ng2_worker.sbatch not in this checkout")
    txt = f.read_text()
    cmd = txt[txt.index("python -m synth.batch"):]
    cmd = cmd[:cmd.index("> $LOGS")]
    stock_opts = set(re.findall(r"(--[a-z0-9-]+)", cmd))
    lay = {m.group(1): set(re.findall(r"(--[a-z0-9-]+)", m.group(2))) for m in re.finditer(r'if \[ "\$layout" = (\w+) \]; then LAY="([^"]*)"', txt)}
    lay["sparse"] = set(re.findall(r"(--[a-z0-9-]+)", re.search(r'else LAY="([^"]*)"', txt).group(1)))
    for layout in ("crowded", "sparse"):
        row = C.row_from_manifest(_mrow("s991010", seed=992, recipe="v2", layout=layout))
        ours = set(x for x in C.render_args(row, "T2", "/o", "/c", "/b") if x.startswith("--"))
        stock_all = stock_opts | lay[layout]
        assert stock_all - ours == set(), (layout, stock_all - ours)
        assert ours - stock_all == {"--lowring", "--from-settled", "--max-attempts"}, (layout, ours - stock_all)
    for fixed in ("--spp 128", "--views 24", "--preset hard", "--physics mpm", "--mpm-time 2.0", "--noise-profile iphone_v2", "--mesh-dish alternate", "--mesh-scale 0.95 1.05"):
        assert fixed in cmd


# ------------------------------------------------------------------------------------------------------------------------ claims
def _stock(tmp_path, sid, seed=991, kind="plate", recipe=None, make=True):
    root = tmp_path / "stock"
    if make:
        (root / "scans" / sid).mkdir(parents=True, exist_ok=True)
        (root / "specs" / sid).mkdir(parents=True, exist_ok=True)
        (root / "specs" / sid / "spec.json").write_text("{}")
        prov = {"seed": seed, "scene_index": C.sid_num(sid)}
        if recipe:
            prov["recipe"] = {"name": recipe, "flags": ["traj"]}
        (root / "scans" / sid / "gt.json").write_text(json.dumps({"container": {"kind": kind}, "provenance": prov}))
    return root


def _row(tmp_path, sid, seed=991, recipe="", **kw):
    r = C.row_from_manifest(_mrow(sid, seed=seed, recipe=recipe or "v1"))
    r["stock_root"] = str(tmp_path / "stock")
    r.update(kw)
    return r


def test_check_row_vs_stock(tmp_path):
    _stock(tmp_path, "s990001")
    assert C.check_row_vs_stock(_row(tmp_path, "s990001")) is None
    assert "seed mismatch" in C.check_row_vs_stock(_row(tmp_path, "s990001", seed=5))
    assert "missing" in C.check_row_vs_stock(_row(tmp_path, "s990002"))
    _stock(tmp_path, "s990003", kind="bowl")
    assert "plates only" in C.check_row_vs_stock(_row(tmp_path, "s990003"))
    _stock(tmp_path, "s991004", seed=992, recipe="v2")
    assert C.check_row_vs_stock(_row(tmp_path, "s991004", seed=992, recipe="v2")) is None
    assert "recipe mismatch" in C.check_row_vs_stock(_row(tmp_path, "s991004", seed=992))


def test_claims_are_exclusive_idempotent_and_reclaim_stale(tmp_path):
    out = tmp_path / "out"
    rows = [_row(tmp_path, f"s99000{k}") for k in (1, 2, 3)]
    for r in rows:
        _stock(tmp_path, r["sid"])
    got = [C.claim_next(rows, out, ["T2"], f"j{k}", now=1000.0) for k in range(4)]
    assert [g[0]["sid"] for g in got[:3]] == ["s990001", "s990002", "s990003"] and got[3] is None and got[0][1] == "T2"
    d = out / "T2" / "scans" / "s990002"
    d.mkdir(parents=True)
    (d / "gt.json").write_text("{}")                                                    # a finished scan is never claimed again, even after the claims went stale
    again = C.claim_next(rows, out, ["T2"], "late", now=1000.0 + C.STALE_S + 5)
    assert again[0]["sid"] == "s990001"                                                  # stale claim of a dead worker is reclaimed
    assert C.claim_next(rows, out, ["T2"], "late2", now=1000.0 + C.STALE_S + 6)[0]["sid"] == "s990003"
    assert C.claim_next(rows, out, ["T2"], "late3", now=1000.0 + C.STALE_S + 7) is None
    assert C.claim_next(rows, out, ["T0", "T2"], "x", now=1000.0 + 2 * C.STALE_S)[1] == "T0"   # arms are independent


def test_finish_failure_counting_dead_markers_and_retry(tmp_path):
    out = tmp_path / "out"
    r = _row(tmp_path, "s990001")
    _stock(tmp_path, "s990001")
    assert C.claim_next([r], out, ["T2"], "j", now=1.0)[0]["sid"] == "s990001"
    (out / "T2" / "failed").mkdir(parents=True)
    (out / "T2" / "failed" / "s990001.log").write_text("Traceback (most recent call last):\n  File x\nRuntimeError: lowring replay does not reproduce the settled scene: items\n--- subprocess output ---\n")
    assert C.finish(out, "T2", "s990001", rc=1) == "retry"
    assert C.claim_next([r], out, ["T2"], "j2", now=2.0)[0]["sid"] == "s990001"          # released: another worker may try
    assert C.finish(out, "T2", "s990001", rc=1) == "dead"
    assert "does not reproduce" in json.loads(C.dead_path(out, "T2", "s990001").read_text())["reason"]
    assert C.claim_next([r], out, ["T2"], "j3", now=3.0) is None
    assert C.retry_dead(out) == 1 and C.claim_next([r], out, ["T2"], "j4", now=4.0) is not None
    bad = _row(tmp_path, "s990009")                                                      # no stock scan: dead before any render
    assert C.claim_next([bad], out, ["T2"], "j5", now=5.0) is None and "missing" in json.loads(C.dead_path(out, "T2", "s990009").read_text())["reason"]


def test_rows_mode_refuses_confirm_ids(tmp_path):
    f = tmp_path / "rows.tsv"
    f.write_text(C.format_row(_row(tmp_path, "s990001")) + "\n")
    with pytest.raises(SystemExit):
        C.main(["claim", "--rows", str(f), "--out", str(tmp_path / "o")])
    f.write_text(C.format_row(_row(tmp_path, "s930000")) + "\n")
    _stock(tmp_path, "s930000", seed=991)
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = C.main(["claim", "--rows", str(f), "--out", str(tmp_path / "o"), "--arms", "T0 T2"])
    assert rc == 0 and buf.getvalue().rstrip("\n").split("\t")[-1] == "T0"


# ------------------------------------------------------------------------------------------------------------------------ QA on synthetic scans
W, H_, DW, DH = 16, 12, 4, 3


def _pose(centre, az, el, d):
    eye = centre + d * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    T = np.eye(4)
    T[:3, 3] = eye
    return T


def _write_scan(root, sid, c2w, n_total, lowring=None, seed=7, field_seed=123, kind="plate", spec_extra=None, noise=0.0):
    """A tiny scan (frames.jsonl, files, gt.json, meta.json) + spec under root/{scans,specs}/sid."""
    sd = root / "scans" / sid
    for sub in ("rgb", "depth", "smooth_depth", "conf", "gt/depth_clean", "gt/masks"):
        (sd / sub).mkdir(parents=True, exist_ok=True)
    rows = []
    rng = np.random.default_rng(seed)
    for i in range(n_total):
        T = np.array(c2w[i])
        rows.append({"index": i, "timestamp": 1.28 * i, "transform": T.tolist(), "intrinsics": [[100.0, 0, 8], [0, 100.0, 6], [0, 0, 1]], "imageWidth": W, "imageHeight": H_, "depthWidth": DW, "depthHeight": DH,
                     "exposureDuration": 0.01, "exposureOffset": 0.0})
        n = f"{i:06d}"
        Image.fromarray(rng.integers(0, 255, (H_, W, 3), dtype=np.uint8)).save(sd / "rgb" / f"{n}.jpg", quality=95)
        base = np.random.default_rng(100 + i)
        (base.uniform(0.2, 0.4, DW * DH).astype("<f4") + noise).tofile(sd / "depth" / f"{n}.f32")
        (base.uniform(0.2, 0.4, DW * DH).astype("<f4")).tofile(sd / "smooth_depth" / f"{n}.f32")
        base.uniform(0.2, 0.4, DW * DH).astype("<f4").tofile(sd / "gt" / "depth_clean" / f"{n}.f32")
        base.integers(0, 3, DW * DH, dtype=np.uint8).tofile(sd / "conf" / f"{n}.u8")
        Image.fromarray((np.arange(W * H_).reshape(H_, W) % 3).astype(np.uint8)).save(sd / "gt" / "masks" / f"{n}.png")
    (sd / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    gt = {"scene_id": sid, "synthetic": True, "preset": "hard", "distractors": [], "phone_camera": {"a": 1}, "container": {"kind": kind, "R": 0.12, "H": 0.015, "rim_w": 0.01},
          "table_plane_arkit": [0, 1, 0, 0], "world_to_arkit": np.eye(4).tolist(), "total_volume_ml": 50.0, "lidar_params": {"field_seed": field_seed, "bias_amp_m": 0.0015, "profile": "iphone_v2"},
          "pose_noise": {"enabled": True, "trans_step_m": 0.001}, "items": [{"id": 1, "name": "a", "volume_ml": 25.0, "frames_visible": 20 + n_total % 5, "visible_surface_frac": 0.5 + 0.01 * n_total}],
          "provenance": {"seed": 991, "scene_index": C.sid_num(sid), "res_scale": 1.0, "spp": 128, "preset_args": {"preset": "hard"}, "noise_profile": "iphone_v2", "mesh_only": {"attempt": 0}, "generator_version": "synth-2.2"}}
    if lowring:
        gt["provenance"].update({"physics": "reused_settled", "lowring": {"arm": "T2", "stock_frames_equal": True, "n_frames": n_total}})
    (sd / "gt.json").write_text(json.dumps(gt))
    (sd / "meta.json").write_text(json.dumps({"savedFrames": n_total, "device": "synthetic"}))
    spec = {"scene_id": sid, "container": {"kind": kind, "R": 0.12, "H": 0.015, "rim_w": 0.01}, "camera": {"c2w": [np.asarray(T).tolist() for T in c2w], "timestamps": [1.28 * i for i in range(n_total)]}}
    if lowring:
        spec["lowring"] = lowring
    spec.update(spec_extra or {})
    (root / "specs" / sid).mkdir(parents=True, exist_ok=True)
    (root / "specs" / sid / "spec.json").write_text(json.dumps(spec))
    return sd


def _fixture(tmp_path, sid="s990001", n_low=8):
    centre = np.array([0, 0, 0.0075])
    stock_c2w = [_pose(centre, 0.2 * i, np.deg2rad(50 + (i % 5)), 0.3) for i in range(24)]
    low = [_pose(centre, 0.7 * j, np.deg2rad(20 + (j % 3) - 1), 0.34) for j in range(n_low)]
    lowring = {"arm": "T2", "mode": "add", "n_stock": 24, "n_frames": 24 + n_low, "n_dropped": 0, "n_raised_for_rim": 3,
               "frames": [{"j": j, "el_deg": 20.0 + (j % 3) - 1, "dropped": False, "az_shift_deg": 0.0} for j in range(n_low)]}
    stock_root, out = tmp_path / "stock", tmp_path / "out"
    _write_scan(stock_root, sid, stock_c2w, 24)
    _write_scan(out / "T2", sid, stock_c2w + low, 24 + n_low, lowring=lowring)
    row = C.row_from_manifest(_mrow(sid))
    row["stock_root"] = str(stock_root)
    return row, out, stock_root


def test_qa_passes_a_consistent_pair(tmp_path):
    row, out, _ = _fixture(tmp_path)
    q = C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False)
    assert q["ok"], q["reasons"]
    assert q["stock_ok"] and q["t2_ok"] and q["checks"]["pose_identity"]["exported_pose_max_abs_diff"] == 0.0
    assert q["checks"]["files_t2"]["n_frames"] == 32 and q["checks"]["sensor_identity"]["lidar_params_equal"]
    assert 14 < q["checks"]["pose_identity"]["geometry"]["el_min"] and q["checks"]["pose_identity"]["geometry"]["rim_clear_min"] >= C.RIM_CLEAR_MIN_M
    assert "luminance_ratio_t2_over_stock_mean" in q["checks"]["shared_frames"]


def _fails(q, check, text):
    return (not q["ok"]) and any(check in r and text in r for r in q["reasons"])


def test_qa_catches_each_failure_mode(tmp_path):
    row, out, stock = _fixture(tmp_path)
    sd = out / "T2" / "scans" / "s990001"
    # 31 frames instead of 32 (a dropped low frame): frames.jsonl is cut, the file checks and the pose checks both say so
    lines = (sd / "frames.jsonl").read_text().splitlines()
    (sd / "frames.jsonl").write_text("\n".join(lines[:-1]) + "\n")
    q = C.qa_scene(row, out, "T2", gt_pose=False)
    assert _fails(q, "files_t2", "31 frames, expected 32")
    (sd / "frames.jsonl").write_text("\n".join(lines) + "\n")
    # unreadable image
    (sd / "rgb" / "000030.jpg").write_bytes(b"not a jpeg")
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "files_t2", "frame 30: unreadable")
    Image.fromarray(np.zeros((H_, W, 3), np.uint8)).save(sd / "rgb" / "000030.jpg")
    (sd / "depth" / "000031.f32").write_bytes(b"\0" * 8)
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "files_t2", "frame 31: depth has 8 bytes")
    (sd / "conf" / "000002.u8").unlink()
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "files_t2", "frame 2: conf missing")
    # persistent bias / sensor record differs
    row, out, stock = _fixture(tmp_path / "b")
    p = out / "T2" / "scans" / "s990001" / "gt.json"
    g = json.loads(p.read_text())
    g["lidar_params"]["field_seed"] = 999
    p.write_text(json.dumps(g))
    q = C.qa_scene(row, out, "T2", gt_pose=False)
    assert _fails(q, "sensor_identity", "'lidar_params' differs") and not q["checks"]["sensor_identity"]["lidar_params_equal"]
    # shared pose differs (spec and exported)
    row, out, stock = _fixture(tmp_path / "c")
    sp = out / "T2" / "specs" / "s990001" / "spec.json"
    s = json.loads(sp.read_text())
    s["camera"]["c2w"][3][0][3] += 1e-4
    sp.write_text(json.dumps(s))
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "pose_identity", "spec c2w of the shared frames differ")
    # low frame outside the elevation range / too close to the rim
    row, out, stock = _fixture(tmp_path / "d")
    sp = out / "T2" / "specs" / "s990001" / "spec.json"
    s = json.loads(sp.read_text())
    s["camera"]["c2w"][26] = _pose(np.array([0, 0, 0.0075]), 1.0, np.deg2rad(40), 0.34).tolist()
    sp.write_text(json.dumps(s))
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "pose_identity", "low frame elevation")
    row, out, stock = _fixture(tmp_path / "e")
    s = json.loads((out / "T2" / "specs" / "s990001" / "spec.json").read_text())
    s["camera"]["c2w"][25] = _pose(np.array([0, 0, 0.0075]), 1.0, np.deg2rad(20), 0.15).tolist()
    (out / "T2" / "specs" / "s990001" / "spec.json").write_text(json.dumps(s))
    assert _fails(C.qa_scene(row, out, "T2", gt_pose=False), "pose_identity", "from a low camera")
    # a bowl is never accepted; a missing T2 scan and a dead scene are reported with the reason
    row, out, stock = _fixture(tmp_path / "f")
    p = out / "T2" / "scans" / "s990001" / "gt.json"
    g = json.loads(p.read_text())
    g["container"]["kind"] = "bowl"
    p.write_text(json.dumps(g))
    q = C.qa_scene(row, out, "T2", gt_pose=False)
    assert _fails(q, "provenance", "not a plate scene")
    row, out, stock = _fixture(tmp_path / "g")
    import shutil
    shutil.rmtree(out / "T2" / "scans" / "s990001")
    C.write_dead(out, "T2", "s990001", rc=1, reason="RuntimeError: replay diverged")
    q = C.qa_scene(row, out, "T2", gt_pose=False)
    assert not q["ok"] and q["stock_ok"] and any("replay diverged" in r for r in q["reasons"])


def test_shared_frames_flags_gross_divergence_not_noise(tmp_path):
    row, out, stock = _fixture(tmp_path)
    r = C.shared_frame_stats(stock / "scans" / "s990001", out / "T2" / "scans" / "s990001")
    assert r["ok"] and r["clean_depth_worst_px_share_gt_1mm"] == 0.0 and r["mask_worst_diff_px"] == 0
    f = out / "T2" / "scans" / "s990001" / "gt" / "depth_clean" / "000004.f32"
    a = np.fromfile(f, "<f4")
    a[:] += 0.05
    a.tofile(f)
    r = C.shared_frame_stats(stock / "scans" / "s990001", out / "T2" / "scans" / "s990001")
    assert not r["ok"] and "clean depth" in r["problems"][0]


def test_gt_pose_gate_wrapper_reports_failure(tmp_path, monkeypatch):
    import eval.lowring_run as LR
    monkeypatch.setattr(LR, "check_scan", lambda sd: {"ok": False, "max_t_err_m": 2e-3, "max_rot_err_deg": 0.0, "drift_t_mm_med": 1.0, "drift_t_mm_max": 2.0, "drift_rot_deg_med": 0.1})
    r = C.check_gt_pose(tmp_path)
    assert not r["ok"] and "GT pose gate" in r["problems"][0]
    monkeypatch.setattr(LR, "check_scan", lambda sd: (_ for _ in ()).throw(FileNotFoundError("no spec")))
    r = C.check_gt_pose(tmp_path)
    assert not r["ok"] and "crashed" in r["problems"][0]


# ------------------------------------------------------------------------------------------------------------------------ variants
def test_variants_layout_skip_and_raw_cleanup(tmp_path, monkeypatch):
    import eval.lidarsim_refinalize as R
    calls = []

    def fake_build(scan_dir, raw_dir, out, seed=0, sets=None, **kw):
        import os
        calls.append((Path(scan_dir).name, Path(out), os.environ.get("LIDAR_V3_PRESET"), seed))
        Path(out).mkdir(parents=True)
        (Path(out) / "gt.json").write_text("{}")
    monkeypatch.setattr(R, "build", fake_build)
    gen = tmp_path / "t2"
    for s in ("s990001", "s990002"):
        (gen / "raw" / s).mkdir(parents=True)
        (gen / "raw" / s / "frame_000000.npz").write_bytes(b"x")
    var = tmp_path / "var"
    r = C.make_variants(gen, "T2", ["s990001", "s990002"], var, ["v3b_nom", "v3b_high"], delete_raw=True, log=lambda *a: None)
    assert len(r["made"]) == 4 and not r["failed"]
    assert (var / "v3b_high" / "T2" / "s990002" / "gt.json").exists() and [c[2] for c in calls] == ["v3b_nom", "v3b_high", "v3b_nom", "v3b_high"] and all(c[3] == 0 for c in calls)
    assert not (gen / "raw" / "s990001").exists()                                           # raw removed once every variant of the scene exists
    import os
    assert "LIDAR_V3_PRESET" not in os.environ
    r2 = C.make_variants(gen, "T2", ["s990001"], var, ["v3b_nom"], log=lambda *a: None)
    assert r2["made"] == [] and len(r2["skipped"]) == 1 and len(calls) == 4                  # idempotent
    for v, sids in (("v3b_nom", ("s990001",)), ("v3b_high", ())):
        for sid in sids:
            (tmp_path / "ng2var" / v / sid).mkdir(parents=True)
            (tmp_path / "ng2var" / v / sid / "gt.json").write_text("{}")
    lk = C.link_stock_variants(var, ["s990001", "s990002"], nightgen2_var=str(tmp_path / "ng2var" / "v3b_nom"))
    assert lk == {"linked": {"v3b_nom": ["s990001"], "v3b_high": []}, "missing": {"v3b_nom": ["s990002"], "v3b_high": ["s990001", "s990002"]}}
    assert (var / "v3b_nom" / "stock" / "s990001" / "gt.json").exists() and (var / "v3b_nom" / "stock" / "s990001").is_symlink()


# ------------------------------------------------------------------------------------------------------------------------ lists
def test_lists_are_deterministic_and_report_every_scene(tmp_path):
    mrows = [_mrow("s990001", fresh=(True, True)), _mrow("s990002", recipe="v2", seed=992, fresh=(False, False)), _mrow("s990003", fresh=(True, False)), _mrow("s990004"), _mrow("s990005"),
             _mrow("s990006", kind="bowl"), _mrow("s990007", status="rejected")]
    out, qa = tmp_path / "out", tmp_path / "qa"
    qa.mkdir()
    ok = {"ok": True, "stock_ok": True, "t2_ok": True, "reasons": []}
    for s in ("s990001", "s990002", "s990003"):
        (qa / f"{s}.json").write_text(json.dumps({"sid": s, **ok}))
    (qa / "s990004.json").write_text(json.dumps({"sid": "s990004", "ok": False, "stock_ok": True, "t2_ok": False, "reasons": ["pose_identity: x"]}))
    C.write_dead(out, "T2", "s990005", rc=1, reason="RuntimeError: boom")
    both, s1 = C.build_lists(mrows, qa, out)
    assert both == ["s990001", "s990002", "s990003"]
    assert s1["n_accepted_plate_confirm"] == 5 and s1["n_both_pass"] == 3 and s1["n_failed"] == 2 and s1["n_pending"] == 0 and s1["n_qa_run"] == 4 and s1["n_stock_pass"] == 4 and s1["n_t2_pass"] == 3
    assert s1["by_recipe"] == {"v1": 2, "v2": 1} and s1["by_family_status"]["scenes"] == {"fresh_only": 1, "mixed": 1, "seen_only": 1}
    assert s1["by_family_status"]["items"] == {"fresh_family": 3, "seen_family": 3}
    assert s1["failures"] == {"s990004": ["pose_identity: x"], "s990005": ["render failed: RuntimeError: boom"]}
    _, sx = C.build_lists(mrows, qa, out, None, "T2", ["s990001", "s990002", "s990003", "s990004", "s990005", "s990099"])
    assert sx["cross_check_ng2_list"] == {"n_chain_list": 6, "only_in_manifest_rule": [], "only_in_chain_list": ["s990099"]}
    assert s1["scenes"]["s990003"]["family_status"] == "mixed" and s1["scenes"]["s990003"]["in_both_list"] and not s1["scenes"]["s990004"]["in_both_list"] and s1["scenes"]["s990002"]["recipe"] == "v2"
    assert set(s1["scenes"]["s990001"]["items"][0]) == set(C.META_ITEM_KEYS) and s1["scenes"]["s990001"]["fresh_item_share"] == 1.0 and "items" in s1["scenes"]["s990002"]
    assert s1["capture_pair_stats"]["n_scenes"] == 0
    assert s1["sensitivity_counts"]["items_mass_suspect"] == 0 and s1["join_check"]["checked_against"] == []
    both2, s2 = C.build_lists(list(reversed(mrows)), qa, out)
    assert both2 == both and json.dumps(s1, sort_keys=True) == json.dumps(s2, sort_keys=True)          # deterministic, order independent
    (qa / "s990004.json").unlink()
    _, s3 = C.build_lists(mrows, qa, out)
    assert s3["pending"] == ["s990004"] and s3["inputs_digest"] != s1["inputs_digest"]
    dest = tmp_path / "dest"
    assert C.main(["lists", "--manifest", str(_write_manifest(tmp_path, mrows)), "--out", str(out), "--qa-dir", str(qa), "--dest", str(dest)]) == 0
    assert (dest / "confirm_plates_both.txt").read_text() == "s990001\ns990002\ns990003\n"
    md = (dest / "confirmcap_summary.md").read_text()
    assert "both pass: 3" in md and "s990004" in md and "boom" in md and "v1 2, v2 1" in md


def _write_manifest(tmp_path, rows):
    p = tmp_path / "manifest.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return p


def test_nothing_in_the_module_writes_pictures():
    """The sealed-set rule: the module neither calls the contact-sheet writers nor saves an image."""
    import ast
    tree = ast.parse(Path(C.__file__).read_text())
    called = {(n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    imported = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    consts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 40}
    assert not ({"contact_sheet", "save", "imshow", "show"} & (called | imported)) and "--sheet" not in consts


def test_compare_scans_and_specs(tmp_path, monkeypatch):
    row, out, stock = _fixture(tmp_path)
    a, b = stock / "scans" / "s990001", out / "T2" / "scans" / "s990001"
    r = C.compare_scans(a, a)
    assert r["records_equal"] and r["max_abs_diff_depth_clean"] == 0.0 and r["mask_px_diff"] == 0 and r["items_equal"] and r["lidar_params_equal"]
    r = C.compare_scans(b, a, 24)                                         # shared frames of a variant pair: 32-frame scan vs the 24-frame one
    assert r["n_compared"] == 24 and r["records_equal"] and r["gt_same_keys_equal"] and not r["items_equal"]     # frames_visible differs with the frame set: by design
    assert C.compare_scans(a, b)["n_compared"] == 24
    sa, sb = (json.loads((root / "specs" / "s990001" / "spec.json").read_text()) for root in (stock, out / "T2"))
    assert C.compare_specs(sb, sb)["c2w_equal"] and not C.compare_specs(sa, sb)["c2w_equal"]
    with pytest.raises(ValueError):
        C.validate_row(row, out)                                           # s990001 is a sealed CONFIRM id: the validation path refuses it
    row2, out2, _ = _fixture(tmp_path / "v", sid="s930000")
    monkeypatch.setattr(C, "check_gt_pose", lambda scan: {"ok": True, "problems": []})
    v = C.validate_row(row2, out2, None, None)
    assert v["t2_qa"]["ok"] and "t0_vs_stock" not in v


def test_join_check_against_pool_index_and_families():
    rows = [dict(_mrow("s990001"), items=[{"id": 1, "mesh": "m1", "category": "Gyoza", "family": "Gyoza", "family_fresh": False, "mass_suspect": False},
                                          {"id": 2, "mesh": "m2", "category": "Shrimp", "family": "Shrimp", "family_fresh": True, "mass_suspect": True}])]
    pool = {"m1": {"category": "Gyoza", "mass_suspect": False}, "m2": {"category": "Shrimp", "mass_suspect": True}}
    fam = {"Gyoza": {"fresh": False}, "Shrimp": {"fresh": True}}
    j = C.join_check(rows, pool, fam)
    assert j["ok"] and j["n_items"] == 2 and j["checked_against"] == ["pool_v2_index", "families.json"]
    pool["m2"]["mass_suspect"] = False
    fam["Gyoza"]["fresh"] = True
    del pool["m1"]
    j = C.join_check(rows, pool, fam)
    assert not j["ok"] and j["mesh_not_in_pool_index"] == ["s990001#1"] and j["mass_suspect_mismatch"] == ["s990001#2"] and j["family_fresh_mismatch"] == ["s990001#1"]


def test_capture_pair_stats_quantiles():
    recs = [{"sid": f"s{k}", "checks": {"shared_frames": {"luminance_ratio_t2_over_stock_mean": 1.0 + 0.01 * k, "luminance_ratio_min": 0.99, "luminance_ratio_max": 1.1, "noisy_depth_px_diff_share_mean": 0.1 * k,
                                                          "conf_px_diff_share_mean": 0.0, "rgb_mean_abs_diff_mean": float(k), "clean_depth_worst_px_share_gt_1mm": 0.0, "mask_worst_diff_px": k},
                                        "gt_pose_stock": {"drift_t_mm_med": 10.0 + k, "drift_rot_deg_med": 2.0}, "gt_pose_t2": {"drift_t_mm_med": 14.0 + k, "drift_rot_deg_med": 2.5}}} for k in range(5)]
    r = C.capture_pair_stats(recs)
    assert r["n_scenes"] == 5 and abs(r["luminance_ratio_t2_over_stock_scene_mean"]["median"] - 1.02) < 1e-12 and r["mask_worst_diff_px"]["max"] == 4
    assert r["drift_t_mm_median_t2"]["min"] == 14.0 and C.capture_pair_stats([])["luminance_ratio_t2_over_stock_scene_mean"] is None


# ------------------------------------------------------------------------------------------------------------------------ E2-only list and failure breakdown
def _qa_rec(sid, *, ok=False, stock_ok=True, gates=None, extra_reasons=(), recipe="v1", t2_present=True):
    reasons = ([f"qa_gate_t2: synth.qa_gate on the T2 scan: {gates!r}"] if gates else []) + list(extra_reasons)
    return {"sid": sid, "ok": ok, "stock_ok": stock_ok, "t2_ok": ok, "recipe": recipe, "reasons": reasons,
            "checks": {"t2_scan_present": {"ok": t2_present, "problems": []}, "qa_gate_t2": {"ok": not gates, "status": "fail" if gates else "pass",
                                                                                       "problems": [f"synth.qa_gate on the T2 scan: {gates!r}"] if gates else []}}}


def _depth_clean(out, sid, per_frame_min, n=32, arm="T2"):
    d = out / arm / "scans" / sid / "gt" / "depth_clean"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        a = np.full(12, 0.30, dtype="<f4")
        a[3] = per_frame_min.get(i, 0.25)
        a[5] = np.nan                      # non-finite and non-positive samples are ignored, as in the gate
        a[6] = 0.0
        a.tofile(d / f"{i:06d}.f32")


def test_failed_gates_and_failure_class():
    assert C.failed_gates(_qa_rec("s990001", gates=["E2_near_plane", "F3_depth_vs_clean"])) == ["E2_near_plane", "F3_depth_vs_clean"]
    assert C.failed_gates(_qa_rec("s990001", ok=True)) == []
    assert C.failure_class(_qa_rec("s990001", ok=True)) == "pass"
    assert C.failure_class(_qa_rec("s990001", gates=["E2_near_plane"])) == "e2_only"
    assert C.failure_class(_qa_rec("s990001", gates=["E2_near_plane", "F3_depth_vs_clean"])) == "e2_plus_other"
    assert C.failure_class(_qa_rec("s990001", gates=["E2_near_plane"], extra_reasons=["pose_identity: x"])) == "e2_plus_other"
    assert C.failure_class(_qa_rec("s990001", gates=["E2_near_plane"], stock_ok=False)) == "other"        # the stock capture must pass for the sensitivity list
    assert C.failure_class(_qa_rec("s990001", gates=["F3_depth_vs_clean"])) == "other"
    assert C.failure_class(_qa_rec("s990001", extra_reasons=["t2 scan missing"], t2_present=False)) == "no_t2_scan"
    assert C.failure_class(None, dead=True) == "render_failed" and C.failure_class(None) == "pending"


def test_e2_threshold_is_the_gates_own():
    pytest.importorskip("scipy")
    from synth.qa_geom import GEOM_THRESH
    assert C.E2_FAIL_M == GEOM_THRESH["E2_near_m"]["fail"]


def test_e2only_list_and_failure_breakdown(tmp_path):
    mrows = [_mrow("s990001"), _mrow("s990002", recipe="v2", seed=992, layout="sparse"), _mrow("s990003"), _mrow("s990004"), _mrow("s990005"), _mrow("s990006"), _mrow("s990007")]
    out, qa, gate = tmp_path / "out", tmp_path / "qa", tmp_path / "gate"
    qa.mkdir()
    gate.mkdir()
    recs = {"s990001": _qa_rec("s990001", ok=True), "s990002": _qa_rec("s990002", gates=["E2_near_plane"], recipe="v2"), "s990003": _qa_rec("s990003", gates=["E2_near_plane"]),
            "s990004": _qa_rec("s990004", gates=["E2_near_plane", "F3_depth_vs_clean"]), "s990005": _qa_rec("s990005", gates=["E2_near_plane"], stock_ok=False)}
    for s, q in recs.items():
        (qa / f"{s}.json").write_text(json.dumps(q))
    C.write_dead(out, "T2", "s990006", rc=124, reason="timeout")          # dead, no QA record; s990007 is pending
    _depth_clean(out, "s990002", {26: 0.035, 30: 0.0599, 7: 0.05})
    _depth_clean(out, "s990003", {31: 0.0451})
    for s, m in (("s990002", 0.035), ("s990003", 0.0451)):
        (gate / f"{s}.json").write_text(json.dumps({"checks": {"E2_near_plane": {"depth_clean_min_m": m}}}))
    acc = C.accepted_plate_confirm(mrows)
    ids, sm = C.e2only_scenes(acc, qa, out, "T2", gate)
    assert ids == ["s990002", "s990003"] and sm["n_scenes"] == 2 and sm["threshold_m"] == 0.06
    a = sm["scenes"]["s990002"]
    assert [(o["frame"], o["kind"]) for o in a["offending_frames"]] == [(7, "shared_stock_frame"), (26, "low_frame"), (30, "low_frame")]
    assert [o["min_clean_depth_m"] for o in a["offending_frames"]] == pytest.approx([0.05, 0.035, 0.0599], abs=1e-6)
    assert a["n_offending_frames"] == 3 and a["n_offending_low_frames"] == 2 and a["recipe"] == "v2" and a["layout"] == "sparse" and a["gate_min_matches_frames"] and a["n_frames"] == 32
    assert sm["scenes"]["s990003"]["offending_frames"][0]["file"] == "000031" and sm["gate_min_mismatch"] == [] and sm["scenes_without_offending_frame"] == []
    ids2, sm2 = C.e2only_scenes(list(reversed(acc)), qa, out, "T2", gate)
    assert ids2 == ids and json.dumps(sm, sort_keys=True) == json.dumps(sm2, sort_keys=True)
    # the primary list and the breakdown
    both, s1 = C.build_lists(mrows, qa, out)
    assert both == ["s990001"]
    fb = s1["failure_breakdown"]
    assert fb["n_with_verdict"] == 6 and fb["n_pass"] == 1 and fb["n_fail"] == 5 and fb["fail_rate"] == round(5 / 6, 4)
    assert fb["classes"] == {"e2_only": 2, "e2_plus_other": 1, "other": 1, "pass": 1, "render_failed": 1} and fb["e2_only_scenes"] == ["s990002", "s990003"]
    assert fb["by_recipe"]["v2"] == {"n": 1, "fail": 1, "e2_only": 1, "fail_rate": 1.0} and fb["by_layout"]["sparse"]["n"] == 1 and fb["by_layout"]["crowded"]["n"] == 5
    assert fb["low_camera_object_identity_recorded"] is False and "CONDITIONAL ON A CLEAR LOW-RING PATH" in fb["primary_list_statement"]
    md = C.summary_markdown(s1)
    assert "## Failure rate" in md and "CONDITIONAL ON A CLEAR LOW-RING PATH" in md and "by recipe" in md and "E2 only 1" in md
    # an E2-only scene never enters the primary list, and the CLI writes both files
    dest = tmp_path / "dest"
    assert C.main(["e2only", "--manifest", str(_write_manifest(tmp_path, mrows)), "--out", str(out), "--qa-dir", str(qa), "--gate-dir", str(gate), "--dest", str(dest)]) == 0
    assert (dest / "confirm_plates_e2only.txt").read_text() == "s990002\t26,30\ns990003\t31\n"          # kit format: scene<TAB>offending LOW frames (0-based position in the 32-frame scan), ascending
    assert sm["scenes_with_offending_shared_frame"] == ["s990002"] and sm["scenes_without_offending_low_frame"] == []
    try:
        from eval.frozen_seal import read_e2only            # the audit's sealing kit parses the file we write
    except Exception:                                       # noqa: BLE001
        read_e2only = None
    if read_e2only is not None:
        assert read_e2only(dest / "confirm_plates_e2only.txt") == {"s990002": [26, 30], "s990003": [31]}
    assert json.loads((dest / "confirm_plates_e2only.json").read_text())["n_scenes"] == 2
    assert not set(ids) & set(both)


# ------------------------------------------------------------------------------------------------------------------------ identity tolerance (amendment B19 of docs/CONFIRM_PREREG.md)
TOL = {"rel": 1e-12, "abs": 1e-12}


def test_close_comparator_accepts_roundoff_only():
    ulp = lambda x: float(np.nextafter(x, np.inf))                                                          # noqa: E731
    assert C._close(0.001, ulp(0.001), None) is False and C._close(0.001, ulp(0.001), TOL)                  # tolerance None = bit for bit (the production rule)
    assert C._close({"a": [1.0, 2.0], "b": "x"}, {"a": [1.0, ulp(2.0)], "b": "x"}, TOL)
    assert C._close(1.0e6, 1.0e6 + 1e-7, TOL) and not C._close(1.0e6, 1.0e6 + 1e-5, TOL)                    # the relative term: 1e-13 of 1e6 is 1e-7, the absolute term alone (1e-12) would refuse
    assert C._close(0.0, 5e-13, TOL) and not C._close(0.0, 5e-9, TOL)                                       # the absolute term near zero
    assert not C._close(1.0, 1.0 + 1e-9, TOL)                                                                 # anything above round-off is a real difference
    assert not C._close({"a": 1.0}, {"a": 1.0, "b": 2.0}, TOL) and not C._close([1.0], [1.0, 1.0], TOL)      # key sets and lengths are exact
    assert not C._close("a", "b", TOL) and not C._close("1", 1, TOL) and not C._close(True, 1, TOL) and not C._close(None, 0.0, TOL)
    assert C._close(True, True, TOL) and C._close(None, None, TOL) and C._close("s", "s", TOL) and C._close(1, 1.0, TOL)
    assert not C._close(float("nan"), float("nan"), TOL)                                                     # NaN is never "close" (the exact rule treats the same JSON text as equal)
    assert C._close(float("inf"), float("inf"), TOL) and not C._close(float("inf"), 1e308, TOL) and not C._close(float("nan"), 1.0, TOL)
    assert C._close(np.array([1.0, 2.0]), np.array([1.0, ulp(2.0)]), TOL)
    assert C.make_tol(None, None) is None and C.make_tol(1e-12, 1e-12) == TOL
    with pytest.raises(ValueError):
        C.make_tol(1e-12, None)
    with pytest.raises(ValueError):
        C.make_tol(-1.0, 1e-12)


def test_qa_identity_tolerance_roundoff_passes_and_real_differences_fail(tmp_path):
    ulp = lambda x: float(np.nextafter(x, np.inf))                                                          # noqa: E731
    row, out, stock = _fixture(tmp_path)
    q0 = C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False, identity_tol=TOL)
    assert q0["ok"] and q0["identity_exact"] is True and q0["identity_tolerance"] == TOL                     # an exact pair stays exact and ok
    assert C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False)["identity_tolerance"] is None
    # pose_noise differs in the last bit + one shared exported pose and its record differ at 1 ulp (what the 41 production scenes show)
    g_path = out / "T2" / "scans" / "s990001" / "gt.json"
    g = json.loads(g_path.read_text())
    g["pose_noise"]["trans_step_m"] = ulp(g["pose_noise"]["trans_step_m"])
    g_path.write_text(json.dumps(g))
    f_path = out / "T2" / "scans" / "s990001" / "frames.jsonl"
    lines = f_path.read_text().splitlines()
    r5 = json.loads(lines[5])
    r5["transform"][0][3] = ulp(r5["transform"][0][3])
    lines[5] = json.dumps(r5)
    f_path.write_text("\n".join(lines) + "\n")
    qs = C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False)                                         # strict (production rule): fails on exactly these two
    assert _fails(qs, "sensor_identity", "'pose_noise' differs") and _fails(qs, "pose_identity", "exported poses of the shared frames differ") and qs["identity_exact"] is False
    qt = C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False, identity_tol=TOL)                       # tolerant: round-off accepted, and the record says it was not exact
    assert qt["ok"], qt["reasons"]
    assert qt["identity_exact"] is False and qt["identity_tolerance"] == TOL and not qt["checks"]["pose_identity"]["exact"] and not qt["checks"]["sensor_identity"]["exact"]
    assert qt["checks"]["pose_identity"]["exported_pose_max_abs_diff"] > 0.0
    # a real difference (1e-9 in the pose-noise model, 1e-6 in a pose) still fails under the tolerance
    g["pose_noise"]["trans_step_m"] += 1e-9
    g_path.write_text(json.dumps(g))
    assert _fails(C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False, identity_tol=TOL), "sensor_identity", "'pose_noise' differs")
    g["pose_noise"]["trans_step_m"] = 0.001
    g["lidar_params"]["profile"] = "iphone_v3"                                                                # a non-numeric difference is never round-off
    g_path.write_text(json.dumps(g))
    assert _fails(C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False, identity_tol=TOL), "sensor_identity", "'lidar_params' differs")
    g["lidar_params"]["profile"] = "iphone_v2"
    g_path.write_text(json.dumps(g))
    r5["transform"][0][3] += 1e-6
    lines[5] = json.dumps(r5)
    f_path.write_text("\n".join(lines) + "\n")
    assert _fails(C.qa_scene(row, out, "T2", _mrow("s990001"), gt_pose=False, identity_tol=TOL), "pose_identity", "exported poses of the shared frames differ")


def test_lists_and_e2only_refuse_qa_records_of_another_identity_tolerance(tmp_path):
    mrows = [_mrow("s990001"), _mrow("s990002", recipe="v2", seed=992), _mrow("s990003", seed=993), _mrow("s990004", seed=994)]
    out, qa = tmp_path / "out", tmp_path / "qa"
    qa.mkdir()
    base = {"ok": True, "stock_ok": True, "t2_ok": True, "reasons": [], "identity_tolerance": TOL}
    (qa / "s990001.json").write_text(json.dumps({"sid": "s990001", **base, "identity_exact": True}))
    (qa / "s990002.json").write_text(json.dumps({"sid": "s990002", **base, "identity_exact": False}))
    (qa / "s990003.json").write_text(json.dumps({"sid": "s990003", **base, "identity_exact": True}))
    (qa / "s990004.json").write_text(json.dumps({"sid": "s990004", **_qa_rec("s990004", gates=["E2_near_plane"]), "identity_tolerance": TOL, "identity_exact": False}))
    both, sm = C.build_lists(mrows, qa, out, identity_tol=TOL)
    assert both == ["s990001", "s990002", "s990003"] and sm["identity_tolerance"] == TOL
    assert sm["identity"] == {"in_list_exact": 2, "in_list_roundoff_only": 1, "in_list_unknown": 0, "roundoff_only_scenes": ["s990002"]}
    assert [sm["scenes"][s]["identity_exact"] for s in ("s990001", "s990002", "s990003", "s990004")] == [True, False, True, False]
    assert sm["failure_detail"] == {"s990004": {"class": "e2_only", "stock_ok": True, "t2_ok": False, "dead": False}}
    assert "round-off accepted (relative 1e-12, absolute 1e-12)" in C.summary_markdown(sm) and "within round-off only 1" in C.summary_markdown(sm)
    with pytest.raises(ValueError, match="identity tolerance"):
        C.build_lists(mrows, qa, out)                                                                       # records made with a tolerance, builder asked for bit for bit
    with pytest.raises(ValueError, match="identity tolerance"):
        C.build_lists(mrows, qa, out, identity_tol={"rel": 1e-9, "abs": 1e-9})
    with pytest.raises(ValueError, match="identity tolerance"):
        C.e2only_scenes(C.accepted_plate_confirm(mrows), qa, out, "T2", None)
    _depth_clean(out, "s990004", {27: 0.05})
    ids, e2 = C.e2only_scenes(C.accepted_plate_confirm(mrows), qa, out, "T2", None, identity_tol=TOL)
    assert ids == ["s990004"] and e2["identity_tolerance"] == TOL and C.e2only_txt(e2) == "s990004\t27\n"
    dest = tmp_path / "dest"
    mf = _write_manifest(tmp_path, mrows)
    assert C.main(["lists", "--manifest", str(mf), "--out", str(out), "--qa-dir", str(qa), "--dest", str(dest), "--identity-tol-rel", "1e-12", "--identity-tol-abs", "1e-12"]) == 0
    assert (dest / "confirm_plates_both.txt").read_text() == "s990001\ns990002\ns990003\n"
    with pytest.raises(SystemExit, match="REFUSED"):
        C.main(["lists", "--manifest", str(mf), "--out", str(out), "--qa-dir", str(qa), "--dest", str(dest), "--identity-tol-rel", "1e-12"])      # one tolerance alone is refused
    with pytest.raises(ValueError, match="identity tolerance"):
        C.main(["lists", "--manifest", str(mf), "--out", str(out), "--qa-dir", str(qa), "--dest", str(dest)])                                      # records tolerant, request strict
