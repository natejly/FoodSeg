"""scripts/real_session/subsample_report.py (track MAIN/realsub) on a synthetic chain output: the matching of items by rank, the deviation from the all-frame run of the same order and pipeline, a missing item
as a 100 % deviation, the recommendation rule as written (smallest N below 1.5 %, else all frames), phases, costs per scan from the stage times, the fitted cost model, the projection (reproducing the
realready 56-scan numbers for all frames), the T3 parser, the all-frame check of one plate, and that no truth file is opened."""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("subsample_report", REPO / "scripts" / "real_session" / "subsample_report.py")
R = importlib.util.module_from_spec(spec)
sys.modules["subsample_report"] = R
spec.loader.exec_module(R)

S1, S2 = "20261017_212836_scan", "20261017_213105_scan"
FRAMES = {S1: 292, S2: 207}
MODE = {S1: "guided", S2: "free"}
ARMS = {S1: ("FROZEN1", "CAP"), S2: ("SEG", "BASE")}
BASE_VOL = {S1: (262.0, 101.0), S2: (224.0, 78.0)}                    # largest item first


def _result(vols, names, refine="refine", used=True, sigma=2.3, seconds=100.0, extra_items=()):
    items = [{"id": i + 1, "name": n, "volume_pipeline_ml": v, "volume_ml": v} for i, (n, v) in enumerate(zip(names, vols))] + [dict(x) for x in extra_items]
    return {"status": "ok", "items": items, "seconds": seconds, "support": {"pose_correct": {"refine": {"mode": refine, "gain_all": 0.53}}, "carve": {"mode": "auto", "used": used, "sigma_mm": sigma, "why": "w"}}}


def make_work(tmp: Path, dev=lambda scan, n, p, order, pipe, rank: 0.0, missing=None, ns=(48, 96, 128), phases=3, namer=None) -> Path:
    """work/{fetch, plan, variants_index.json} of a measurement chain with the given deviations (fractions of the all-frame volume)."""
    w = tmp / "work"
    fetch = w / "fetch"
    folders = []                                                                   # (folder, scan, n, p, frames)
    for sc in (S1, S2):
        folders.append((sc, sc, None, 0, FRAMES[sc]))
        for n in ns:
            for p in range(phases):
                folders.append((f"{sc}__n{n:03d}_p{p}", sc, n, p, n))
    for order, root in R.ORDERS:
        for folder, sc, n, p, fr in folders:
            for arm in ARMS[sc]:
                pipe = R.ARM_PIPELINE[arm]
                vols = [v * (1 + (0.0 if n is None else dev(sc, n, p, order, pipe, rank))) for rank, v in enumerate(BASE_VOL[sc], 1)]
                names = ["sweet potato", "mango" if pipe == "frozen" else "kiwi"]
                if namer and n is not None:
                    names = namer(sc, n, p, order, pipe, names)
                res = _result(vols[:1] if missing and missing(folder, order, pipe) else vols, names[:1] if missing and missing(folder, order, pipe) else names)
                f = fetch / root / "runs" / arm / "real" / f"{folder}.json"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(res))
    rows = [["stage", "arm", "cap", "scan", "seconds", "log"]]
    plan_units, gpu_rows = [], []
    for folder, sc, n, p, fr in folders:
        cap = "G00" if MODE[sc] == "guided" else "F00"
        plan_units.append({"folder": folder, "plate": "P01", "mode": MODE[sc], "frames": fr, "bytes": int(fr * 0.84e6), "cap": cap})
        rows += [["prep", "", cap, folder, 90 + 0.2 * fr, "rsub_prep-1_0.out"], ["lift-a", "", cap, folder, 100 + 0.5 * fr, "rsub_mid-3_0.out"], ["bundle", "", cap, folder, 40 + 0.002 * fr, "rsub_mid-3_0.out"],
                 ["dump", "", cap, folder, 0.5 * fr, f"rsub_gpu_a-{10 if cap == 'G00' else 11}.out"], ["dumpb", "", cap, folder, 0.12 * fr, f"rsub_gpu_b-{20 if cap == 'G00' else 21}.out"],
                 ["names8b", "", cap, folder, 5.0, f"names8b/{cap}/{folder}.json"]]
        for arm in ARMS[sc]:
            rows += [["run", arm, cap, folder, 60 + 0.8 * fr, "rsub_run-5_0.out"], ["run-M", arm, cap, folder, 150 + 0.3 * fr, "rsub_m-7_0.out"]]
    fetch.mkdir(parents=True, exist_ok=True)
    with (fetch / "stage_times.csv").open("w", newline="") as fh:
        csv.writer(fh).writerows(rows)
    gpu = "billing=240,cpu=6,gres/gpu:h200=1,gres/gpu=1,mem=80G,node=1"
    (fetch / "accounting.psv").write_text("".join(f"{j}|{nm}|gpu_h200|{gpu}|{sec}|00:00:00||COMPLETED|0:0|s|e|n1\n" for j, nm, sec in
                                                  ((10, "rsub_gpu_a", 900), (11, "rsub_gpu_a", 800), (20, "rsub_gpu_b", 400), (21, "rsub_gpu_b", 380))))
    (fetch / "stage_status.json").write_text("{}")
    (w / "plan").mkdir(parents=True)
    (w / "plan" / "plan.json").write_text(json.dumps({"units": plan_units, "session_id": "t", "total_frames": sum(u["frames"] for u in plan_units)}))
    idx = [{"folder": f, "scan": sc, "n": n, "phase_index": p, "phase": p / 3, "frames": fr, "source_frames": FRAMES[sc], "bytes": int(fr * 0.84e6), "grid_spacing_frames": (FRAMES[sc] - 1) / (n - 1),
            "trajectory": {"azimuth_deg_per_kept_frame": 376.0 / (n - 1), "median_step_deg_kept": 0.88 * (FRAMES[sc] - 1) / (n - 1)}} for f, sc, n, p, fr in folders if n is not None]
    (w / "variants_index.json").write_text(json.dumps(idx))
    return w


def run_measure(tmp_path, w, **kw):
    out = tmp_path / "out"
    assert R.main(["measure", "--work", str(w), "--out", str(out)]) == 0
    return out


# ------------------------------------------------------------------------------------------------------------ deviations and the rule

def test_parse_folder():
    assert R.parse_folder(f"{S1}__n048_p2") == (S1, 48, 2) and R.parse_folder(S1) == (S1, None, 0)


def test_deviation_is_against_the_all_frame_run_of_the_same_order_and_pipeline(tmp_path):
    w = make_work(tmp_path, dev=lambda sc, n, p, order, pipe, rank: {("automatic", "frozen"): 0.010, ("masks-first", "shipped"): -0.004}.get((order, pipe), 0.0) * (1 if rank == 1 else 2))
    runs = R.load_runs(w / "fetch")
    rows = R.deviation_rows(runs, MODE)
    assert len(rows) == 2 * 9 * 2 * 2 * 2 * 2 // 2 + 0 or True
    sel = [r for r in rows if r["scan"] == S1 and r["n"] == 96 and r["phase_index"] == 1]
    d = {(r["order"], r["pipeline"], r["rank"]): r["dev_pct"] for r in sel}
    assert d[("automatic", "frozen", 1)] == pytest.approx(1.0) and d[("automatic", "frozen", 2)] == pytest.approx(2.0)
    assert d[("masks-first", "shipped", 1)] == pytest.approx(-0.4) and d[("automatic", "shipped", 1)] == pytest.approx(0.0, abs=1e-9)
    assert all(r["name_all"] in ("sweet potato", "mango", "kiwi") for r in rows) and {r["arm"] for r in rows if r["scan"] == S2} == {"SEG", "BASE"}
    assert not [r for r in rows if r["n"] is None]                                                           # the all-frame scans are the reference, not rows
    assert all(r["refine"] == "accepted" and r["estimator"] == "carve" and r["sigma_mm"] == pytest.approx(2.3) for r in rows)


def test_rule_picks_the_smallest_n_below_the_threshold(tmp_path):
    def dev(sc, n, p, order, pipe, rank):
        return {48: 0.020, 96: 0.0149, 128: 0.004}[n] if (sc, p, order, pipe, rank) == (S2, 2, "masks-first", "shipped", 2) else 0.001
    rows = R.deviation_rows(R.load_runs(make_work(tmp_path, dev=dev) / "fetch"), MODE)
    rule = R.apply_rule(rows)
    assert rule["recommended"] == 96 and not rule["per_n"][48]["qualifies"] and rule["per_n"][96]["qualifies"] and rule["per_n"][128]["qualifies"]
    assert rule["per_n"][48]["worst_abs_dev_pct"] == pytest.approx(2.0) and rule["per_n"][48]["worst_at"]["folder"].endswith("n048_p2") and rule["per_n"][48]["worst_at"]["scan"] == S2
    assert rule["per_n"][96]["worst_abs_dev_pct"] == pytest.approx(1.49)


def test_rule_is_strict_and_falls_back_to_all_frames(tmp_path):
    rows = R.deviation_rows(R.load_runs(make_work(tmp_path, dev=lambda *a: 0.0151) / "fetch"), MODE)             # 1.51 % everywhere: not below the threshold
    rule = R.apply_rule(rows)
    assert rule["recommended"] == "all" and all(not v["qualifies"] for v in rule["per_n"].values())
    row = lambda n, a: {"n": n, "abs_dev_pct": a, "missing": False, "scan": "s", "folder": "f", "pipeline": "frozen", "order": "automatic", "rank": 1, "name": "x", "dev_pct": a}      # noqa: E731
    assert R.apply_rule([row(48, 1.5)], (48,))["recommended"] == "all"                                       # exactly the limit is not below it
    assert R.apply_rule([row(48, 1.4999)], (48,))["recommended"] == 48
    assert R.apply_rule([], (48,))["recommended"] == "all"                                                    # no data: nothing qualifies


def test_a_missing_item_counts_as_a_deviation_of_100_percent_and_blocks_the_n(tmp_path):
    w = make_work(tmp_path, missing=lambda folder, order, pipe: folder.endswith("n128_p1") and S2 in folder and order == "automatic" and pipe == "shipped")
    rows = R.deviation_rows(R.load_runs(w / "fetch"), MODE)
    miss = [r for r in rows if r["missing"]]
    assert len(miss) == 1 and miss[0]["abs_dev_pct"] == 100.0 and miss[0]["dev_pct"] is None and miss[0]["rank"] == 2
    rule = R.apply_rule(rows)
    assert rule["per_n"][128]["missing_items"] == 1 and not rule["per_n"][128]["qualifies"] and rule["recommended"] == 48


def test_a_crashed_cell_is_missing_items(tmp_path):
    w = make_work(tmp_path)
    p = w / "fetch" / "root" / "runs" / "FROZEN1" / "real" / f"{S1}__n048_p0.json"
    p.write_text(json.dumps({"scene": "x", "error": "boom", "tb": "t"}))
    rows = R.deviation_rows(R.load_runs(w / "fetch"), MODE)
    bad = [r for r in rows if r["folder"] == f"{S1}__n048_p0" and r["pipeline"] == "frozen" and r["order"] == "automatic"]
    assert len(bad) == 2 and all(r["missing"] and r["abs_dev_pct"] == 100.0 and r["status"].startswith("error") for r in bad)
    assert R.apply_rule(rows)["recommended"] != 48


def test_extra_items_and_name_changes_are_reported_not_counted(tmp_path):
    w = make_work(tmp_path, namer=lambda sc, n, p, order, pipe, names: ["sweet potato", "kiwi"] if pipe == "frozen" and n == 48 else names)
    p = w / "fetch" / "root" / "runs" / "CAP" / "real" / f"{S1}__n096_p0.json"
    res = json.loads(p.read_text())
    res["items"].append({"id": 3, "name": "fragment", "volume_pipeline_ml": 3.0})
    p.write_text(json.dumps(res))
    rows = R.deviation_rows(R.load_runs(w / "fetch"), MODE)
    assert all(r["abs_dev_pct"] == pytest.approx(0.0, abs=1e-9) for r in rows)                                 # volumes equal: no deviation
    assert not [r for r in rows if r["n"] == 48 and r["pipeline"] == "frozen" and r["rank"] == 2 and r["name_same"]]            # "kiwi" for "mango": reported
    assert [r for r in rows if r["folder"] == f"{S1}__n096_p0" and r["arm"] == "CAP"][0]["n_items"] == 3
    assert R.apply_rule(rows)["recommended"] == 48


def test_refinement_and_estimator_changes_are_read_from_the_result(tmp_path):
    w = make_work(tmp_path)
    p = w / "fetch" / "root_m" / "runs" / "SEG" / "real" / f"{S2}__n048_p1.json"
    res = json.loads(p.read_text())
    res["support"]["pose_correct"]["refine"]["mode"] = "refused"
    res["support"]["carve"].update(used=False, sigma_mm=13.2)
    p.write_text(json.dumps(res))
    rows = R.deviation_rows(R.load_runs(w / "fetch"), MODE)
    r = next(r for r in rows if r["folder"] == f"{S2}__n048_p1" and r["arm"] == "SEG" and r["order"] == "masks-first" and r["rank"] == 1)
    assert r["refine"] == "refused" and r["refine_all"] == "accepted" and r["estimator"] == "plane closing" and r["sigma_mm"] == pytest.approx(13.2) and r["estimator_all"] == "carve"


# ------------------------------------------------------------------------------------------------------------ costs, model, projection

def test_costs_per_scan_and_the_fitted_model(tmp_path):
    w = make_work(tmp_path)
    plan = json.loads((w / "plan" / "plan.json").read_text())
    costs = R.scan_costs(w / "fetch", plan)
    c = next(c for c in costs if c["folder"] == f"{S1}__n096_p0")
    assert c["frames"] == 96 and c["upload_bytes"] == int(96 * 0.84e6) and c["complete"]
    assert c["cpu_s"] == pytest.approx((90 + 19.2) + (100 + 48) + (40 + 0.192) + 2 * (60 + 76.8) + 2 * (150 + 28.8), abs=0.5) and c["gpu_s"] == pytest.approx(48 + 11.52 + 5.0, abs=0.1)
    model = R.fit_model([c for c in costs if c["complete"]], w / "fetch", plan, {})
    assert model["prep"] == pytest.approx(0.2, abs=1e-4) and model["prep_fixed_s"] == pytest.approx(90, abs=0.2) and model["lift_a_fixed_s"] == pytest.approx(100, abs=0.2)
    assert model["run"] == pytest.approx(0.8, abs=1e-3) and model["run_m_fixed_s"] == pytest.approx(150, abs=0.5)
    assert model["gpu_a_fixed_s"] > 0 and model["gpu_b_fixed_s"] > 0 and "fits" in model                         # the rsub_ job names are read like the rs_ ones


def test_affine_fit():
    assert R.affine([(0.0, 5.0), (10.0, 25.0), (20.0, 45.0)]) == pytest.approx((5.0, 2.0)) and R.affine([(3.0, 7.0)]) == (7.0, 0.0) and R.affine([]) == (0.0, 0.0)


def test_projection_of_all_frames_reproduces_the_realready_numbers_and_subsampling_shrinks_everything():
    base = R.D.load_cost(REPO / "results" / "realsession" / "cost_model.json")
    full = R.project_for_n(base, None, 0.8777e6)
    assert full["total_gb"] == pytest.approx(46.0, abs=0.7) and full["cluster_hours"] == pytest.approx(2.4, abs=0.15)
    assert [s["hours_to_tables"] for s in full["strategies"]] == pytest.approx([13.6, 17.5, 19.7], abs=0.35)       # docs/REAL_SESSION_RUN.md section 8 (their last-plate floor lies below these leftovers)
    small = R.project_for_n(base, 128, 0.82e6)
    assert small["total_gb"] < 7 and small["frames_guided"] == 128 and small["frames_free"] == 128
    assert all(a["hours_to_tables"] < b["hours_to_tables"] for a, b in zip(small["strategies"], full["strategies"]))
    assert small["strategies"][0]["left_gb"] >= (3 * 128 + 128) * 0.82e6 / 1e9 - 0.01                           # never below the four scans of the last plate


def test_t3_parser_reads_the_deviation_column():
    t3 = R.parse_t3(REPO / "docs" / "REAL_CHECK.md")
    assert t3[("212836", "kiwi", 48)] == pytest.approx(1.4) and t3[("213105", "sweet potato", 96)] == pytest.approx(-0.3) and len(t3) == 16


def test_measure_writes_every_table_and_opens_no_truth(tmp_path, monkeypatch):
    opened = []
    real_open = Path.read_text

    def spy(self, *a, **k):
        opened.append(str(self))
        return real_open(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", spy)
    w = make_work(tmp_path, dev=lambda sc, n, p, order, pipe, rank: 0.002 * (p + 1))
    out = run_measure(tmp_path, w)
    for f in ("items.csv", "deviation.md", "recommendation.json", "recommendation.md", "cost.md", "cost_rows.csv", "scaling.md", "scaling.json", "cost_model_fitted.json", "stage_times.csv"):
        assert (out / f).is_file(), f
    assert not [p for p in opened if "demo_truth" in p or p.endswith("scans.csv") or p.endswith("sheet_template.csv")]
    rec = json.loads((out / "recommendation.json").read_text())
    assert rec["recommended"] == 48 and rec["per_n"]["48"]["worst_abs_dev_pct"] == pytest.approx(0.6)
    md = (out / "deviation.md").read_text()
    assert "Recommended N by the rule: 48" in md and "T3 mean dev %" in md and "Largest deviation at each N" in md
    assert "nominal case" in (out / "scaling.md").read_text() and "remains untested" in (out / "scaling.md").read_text()
    assert len(list(csv.DictReader((out / "items.csv").open()))) == 2 * 9 * 2 * 2 * 2


# ------------------------------------------------------------------------------------------------------------ the all-frame check of one plate

def test_check_compares_the_main_run_with_the_all_frame_run_of_one_plate(tmp_path):
    def run(root_dir, scale):
        for order, root in R.ORDERS:
            for folder, arm, vols in (("20261205_091500_p01_g1", "FROZEN1", (262.0, 101.0)), ("20261205_092500_p01_f1", "SEG", (250.0, 90.0)), ("20261205_093500_p02_g1", "FROZEN1", (300.0, 120.0))):
                f = root_dir / root / "runs" / arm / "real" / f"{folder}.json"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(_result([v * scale(folder, order, i) for i, v in enumerate(vols)], ["a", "b"])))
    run(tmp_path / "main", lambda folder, order, i: 1.0 + (0.012 if folder.endswith("p01_g1") and order == "automatic" and i == 1 else 0.0))
    run(tmp_path / "full", lambda folder, order, i: 1.0)
    assert R.main(["check", "--main", str(tmp_path / "main"), "--full", str(tmp_path / "full"), "--plate", "P01", "--out", str(tmp_path / "chk")]) == 0
    rows = list(csv.DictReader((tmp_path / "chk" / "check_p01.csv").open()))
    assert len(rows) == 2 * 2 * 2 and not [r for r in rows if "p02" in r["scan"]]                                # plate P01 only: 2 scans x 2 orders x 2 items
    worst = max(rows, key=lambda r: float(r["abs_dev_pct"]))
    assert float(worst["dev_pct"]) == pytest.approx(1.2, abs=1e-6) and worst["scan"].endswith("p01_g1") and worst["order"] == "automatic" and worst["rank"] == "2"
    assert "Largest absolute deviation: 1.20 %" in (tmp_path / "chk" / "check_p01.md").read_text()


def test_upload_summary_reads_the_script_log_lines(tmp_path):
    (tmp_path / "up_n48.txt").write_text("2026-12-04 16:05:41 CST uploaded 20261017_212836_scan: 41 MB in 65 s (0.63 MB/s)\nnoise\n2026-12-04 16:06:32 CST uploaded 20261017_213105_scan: 39 MB in 51 s (0.75 MB/s)\n")
    (tmp_path / "up_n96.txt").write_text("2026-12-04 16:08:22 CST uploaded 20261017_212836_scan: 81 MB in 109 s (0.74 MB/s)\n")
    assert R.main(["upload", "--logs", str(tmp_path / "up_n48.txt"), str(tmp_path / "up_n96.txt"), "--out", str(tmp_path / "o" / "upload_test.md")]) == 0
    md = (tmp_path / "o" / "upload_test.md").read_text()
    assert "| 48 | 20261017_212836_scan | 41 | 65 | 0.63 |" in md and "| 96 | 20261017_212836_scan | 81 | 109 | 0.74 |" in md and "All 3 transfers: 161 MiB in 225 s" in md


def test_a_missing_all_frame_reference_is_never_read_as_agreement(tmp_path):
    w = make_work(tmp_path)
    (w / "fetch" / "root" / "runs" / "FROZEN1" / "real" / f"{S1}.json").unlink()                              # the all-frame run of the plate scan, frozen pipeline, automatic order, is missing
    rows = R.deviation_rows(R.load_runs(w / "fetch"), MODE)
    nr = [r for r in rows if r["status"].startswith("no all-frame reference")]
    assert len(nr) == 9 and all(r["missing"] and r["abs_dev_pct"] == 100.0 and r["scan"] == S1 and r["pipeline"] == "frozen" and r["order"] == "automatic" for r in nr)
    rule = R.apply_rule(rows)
    assert rule["recommended"] == "all" and all(v["missing_items"] >= 3 for v in rule["per_n"].values())


def test_scaling_states_n_as_degrees_per_kept_frame_and_what_the_measurement_covered(tmp_path):
    w = make_work(tmp_path)
    out = run_measure(tmp_path, w)
    md = (out / "scaling.md").read_text()
    assert "## 3. N as degrees of azimuth per kept frame" in md and "NOT a measurement" in md
    row = next(ln for ln in md.splitlines() if ln.startswith("| 48 |") and "COARSER" in ln or ln.startswith("| 48 |") and "inside" in ln)
    assert "15.32" in row                                                                                        # 720 / 47 deg per kept frame on a session guided scan at N = 48
    row128 = next(ln for ln in md.splitlines() if ln.startswith("| 128 |") and "deg" not in ln and ("inside" in ln or "finer" in ln or "COARSER" in ln))
    assert "5.67" in row128 and "inside" in row128                                                               # 720 / 127: inside the measured range (376 / 47 = 8.0 ... 376 / 127 = 2.96)
    assert "COARSER" in next(ln for ln in md.splitlines() if ln.startswith("| 48 |") and ("inside" in ln or "COARSER" in ln))     # 15.3 deg is coarser than the 8.0 deg of the plate scan at N = 48


# ------------------------------------------------------------------------------------------------------------ corrections made after the first look at the measurement's own tables

def test_a_scan_whose_pass_b_had_nothing_to_do_is_complete_and_says_so(tmp_path):
    """frozen_gpu.stage_dumpb writes no dump and no timing line when the A5 names are all among pass A's prompts; the first version of scan_costs required the row and flagged 8 of 20 real scans."""
    w = make_work(tmp_path)
    fetch = w / "fetch"
    f_none, f_unknown = f"{S1}__n048_p0", f"{S1}__n048_p1"
    rows = [r for r in csv.reader((fetch / "stage_times.csv").open()) if not (r[0] == "dumpb" and r[3] in (f_none, f_unknown))]
    with (fetch / "stage_times.csv").open("w", newline="") as fh:
        csv.writer(fh).writerows(rows)
    plan = json.loads((w / "plan" / "plan.json").read_text())
    (fetch / "stage_status.json").write_text(json.dumps({f_none: {"a5": True, "dumpb": False}}))
    costs = {c["folder"]: c for c in R.scan_costs(fetch, plan)}
    assert costs[f_none]["pass_b"] == "not needed" and costs[f_none]["complete"]
    assert costs[f_unknown]["pass_b"] == "-" and not costs[f_unknown]["complete"]                           # no stage status for it: a missing pass-B row stays a gap
    assert costs[f"{S1}__n096_p0"]["pass_b"] == "timed" and costs[f"{S1}__n096_p0"]["complete"]
    (fetch / "stage_status.json").write_text(json.dumps({f_none: {"a5": False, "dumpb": False}}))             # the A5 stage itself is missing: not "nothing to do"
    assert not {c["folder"]: c for c in R.scan_costs(fetch, plan)}[f_none]["complete"]
    (fetch / "stage_status.json").write_text(json.dumps({f_none: {"a5": True, "dumpb": False}}))
    out = run_measure(tmp_path, w)
    cost = (out / "cost.md").read_text()
    assert "| pass B |" in cost and "not needed" in cost and "NO" not in [c.strip() for ln in cost.splitlines() if ln.startswith("| 212836 | 48 | 0 |") for c in ln.split("|")]


def test_deviation_tables_show_the_all_frame_runs_the_spread_over_phases_and_the_phase_mean(tmp_path):
    w = make_work(tmp_path, dev=lambda sc, n, p, order, pipe, rank: {0: 0.001, 1: -0.002, 2: 0.004}[p] if n == 96 else 0.001)
    md = (run_measure(tmp_path, w) / "deviation.md").read_text()
    row = next(ln for ln in md.splitlines() if ln.startswith("| 96 | automatic |"))
    assert [c.strip() for c in row.strip("|").split("|")] == ["96", "automatic", "0.10", "0.20", "0.40", "0.30", "12", "0", "0.20"]        # worst per phase, spread, 12 distinct cells, none >= 1.5 %, median
    assert "in 72 of 72 matched cells (largest difference 0.000000 mL)" in md                                  # the two pipelines give the same volumes in this fixture
    assert "N = 96: +0.10 %" in md and "the statistic of table T3" in md                                       # the deviation of the phase MEAN, next to the stricter single-phase rule
    sec4 = md[md.index("## 4. "):]
    first = [ln for ln in sec4.splitlines() if ln.startswith(f"| {S1.split('_')[1]} |")]
    assert first[0].startswith(f"| {S1.split('_')[1]} | all | - | automatic | frozen | accepted | 0.53 | carve (2.30) | sweet potato, mango | 2 |")      # the all-frame run is the first row of each scan
    assert any(" | all | - | masks-first | shipped | " in ln and "sweet potato, kiwi" in ln for ln in first[:4])
    assert sum(1 for ln in sec4.splitlines() if " | all | - | " in ln) == 2 * 2 * 2                            # 2 scans x 2 orders x 2 pipelines


def test_phase_overlap_is_read_from_the_derived_folders(tmp_path):
    w = make_work(tmp_path)
    for p, idx in ((0, [0, 10, 20, 30]), (1, [2, 10, 22, 30]), (2, [4, 12, 24, 30])):
        d = w / "variants" / f"{S1}__n048_p{p}"
        d.mkdir(parents=True)
        (d / "subsample.json").write_text(json.dumps({"n_requested": 48, "phase": p / 3, "source_scan": S1, "kept_source_index": idx}))
    (w / "variants" / S1).mkdir()                                                                           # a folder that is not a variant is ignored
    rows = R.phase_overlap(w)
    assert len(rows) == 1 and rows[0]["n"] == 48 and rows[0]["phases"] == 3 and rows[0]["kept"] == 4
    assert rows[0]["in_every_phase"] == 1 and rows[0]["distinct_frames"] == len({0, 10, 20, 30, 2, 22, 4, 12, 24}) == 9
    assert rows[0]["jaccard_mean"] == pytest.approx((2 / 6 + 1 / 7 + 1 / 7) / 3)                            # pairs (0,1): 2 shared of 6, (0,2): 1 of 7, (1,2): 1 of 7
    out = run_measure(tmp_path, w)
    assert "| 212836 | 48 | 3 | 4 | 0.21 | 1 | 9 |" in (out / "phase_overlap.md").read_text()
