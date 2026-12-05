"""The size-policy study's stage-1 tools (docs/SIZE_POLICY.md): HOLD list, cell runner, collector, identity gate, real-cell check.  Synthetic fixtures only (no cluster data, no open3d)."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import szp_collect as SC  # noqa: E402
from eval import szp_identity as SI  # noqa: E402
from eval import szp_meta as SM  # noqa: E402
from eval import szp_real as SR  # noqa: E402
from eval import szp_run as SZ  # noqa: E402
from tools import szp_hold as H  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------ HOLD list
def test_hold_rule_is_sha256_of_name_plus_salt_and_takes_the_eleven_smallest():
    fams = [f"fam{i:02d}" for i in range(27)]
    ranked = H.rank_families(fams)
    digs = [hashlib.sha256((f + "frozen2-hold-v1").encode()).hexdigest() for f in fams]
    assert [d for _, d in ranked] == sorted(digs)
    hold = H.hold_families(fams)
    assert len(hold) == 11 and set(hold) == {f for f, d in zip(fams, digs) if d in sorted(digs)[:11]}
    assert H.hold_families(list(reversed(fams))) == hold                                  # order of the input does not matter
    assert H.hold_families(fams + fams) == hold                                           # nor duplicates
    with pytest.raises(ValueError):
        H.hold_families(fams[:5])


def test_committed_hold_list_equals_the_rule_on_the_sealed_families():
    fams, counts = H.sealed_families(REPO / "results/confirm/sealed/META.json", REPO / "results/confirm/main/rows_items.csv")
    assert len(fams) == 27 and sum(counts.values()) == 1209
    got = (REPO / "results/frozen2/hold_families.txt").read_text().splitlines()
    assert got == H.hold_families(fams) and len(got) == 11
    assert H.main(["--check"]) == 0


# ------------------------------------------------------------------ captured quantities
class _Ref:
    def __init__(self, h):
        self.h = np.asarray(h, float)

    def relative_height(self, pts):
        return self.h[:len(pts)]


class _Plane:
    def __init__(self, h):
        self.h = np.asarray(h, float)

    def height(self, pts):
        return self.h[:len(pts)]


def test_height_stats_median_and_mean_in_mm_for_both_support_kinds():
    pts = np.zeros((5, 3))
    for ref in (_Ref([0.002, 0.004, 0.010, 0.012, 0.030]), _Plane([0.002, 0.004, 0.010, 0.012, 0.030])):
        s = SZ.height_stats(pts, ref)
        assert s["height_med_mm"] == pytest.approx(10.0) and s["height_mean_mm"] == pytest.approx(11.6)
    assert SZ.height_stats(np.zeros((0, 3)), _Ref([]))["height_med_mm"] == 0.0
    assert np.isnan(SZ.height_stats(pts, object())["height_med_mm"])                    # a support without a height method: NaN, never an exception


@pytest.fixture
def fake_run_meal(monkeypatch):
    """A stand-in for foodscan.run_meal with an item_volume_result like volume.item_volume_result (plane path: volume_ml = underside-corrected envelope, carved path: volume_ml = carved)."""
    pkg, mod = types.ModuleType("foodscan"), types.ModuleType("foodscan.run_meal")

    def ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        out = {"volume_envelope_ml": float(volume_envelope_ml), "volume_ml": float(volume_envelope_ml) * 0.8, "footprint_cm2": 10.0, "height_mm": 20.0, "height_max_mm": 25.0}
        if carved_ml is not None:
            out.update(volume_carved_ml=float(carved_ml), volume_ml=float(carved_ml))
        return out

    mod.item_volume_result = ivr
    pkg.run_meal = mod
    monkeypatch.setitem(sys.modules, "foodscan", pkg)
    monkeypatch.setitem(sys.modules, "foodscan.run_meal", mod)
    return mod


def test_captures_add_height_and_plane_and_restore(fake_run_meal):
    orig = fake_run_meal.item_volume_result
    pts, ref = np.zeros((3, 3)), _Ref([0.01, 0.02, 0.03])
    with SZ.captures():
        carved = fake_run_meal.item_volume_result(100.0, pts, ref, "x", None, 70.0)
        plane = fake_run_meal.item_volume_result(100.0, pts, ref, "x", None, None)
    assert carved["volume_ml"] == 70.0 and carved["volume_plane_ml"] == 80.0               # the carved volume is untouched, the plane volume is the no-carve call of the same function
    assert plane["volume_ml"] == 80.0 and plane["volume_plane_ml"] == 80.0
    assert carved["height_med_mm"] == pytest.approx(20.0) and carved["height_mean_mm"] == pytest.approx(20.0)
    assert fake_run_meal.item_volume_result is orig                                       # restored


# ------------------------------------------------------------------ fake rung-B runs for run_cell
def fake_result(scan: str, gate_used: bool, vols: dict, volume: str):
    """A run_meal-style result for two items; `volume` = 'auto' -> the stock numbers, 'carve' -> forced-carve numbers."""
    items = []
    for iid, (vs, vc, vp) in vols.items():
        v = vc if (volume == "carve" or gate_used) else vp
        items.append({"id": iid, "name": f"food{iid}", "kind": "single", "volume_ml": v, "volume_envelope_ml": vp * 1.2, "footprint_cm2": 10.0 * iid, "height_mm": 30.0, "height_max_mm": 36.0,
                      "volume_plane_ml": vp, "volume_carved_ml": (vc if (volume == "carve" or gate_used) else None), "height_med_mm": 12.0 * iid, "height_mean_mm": 13.0 * iid})
    return {"scan": scan, "items": items, "extras": {}, "pipeline_version": "fp", "frames": 24,
            "support": {"carve": {"used": bool(gate_used or volume == "carve"), "why": "24 views", "sigma_mm": 3.1, "margin_mm": 3.1}, "pose_correct": {"refine": {"mode": "accepted", "gain_all": 0.5, "note": {"x": 1}}}},
            "gt_match": {"items": {str(i): {"n_gt": 1, "target_ml": 20.0 * i, "gt_ids": [i], "gt_names": [f"food{i}"], "touch": 0.0, "asset": ""} for i in vols}, "gt_items": [], "unmatched": [],
                         "scored_total_ml": 60.0, "container": "plate"}}


def make_scan(tmp_path, name="s990001") -> Path:
    sd = tmp_path / "scans" / name
    (sd / "gt/masks").mkdir(parents=True)
    (sd / "gt/masks/instances.json").write_text("{}")
    (sd / "gt/masks/0000.png").write_bytes(b"x")
    return sd


def patch_entry(monkeypatch, gate_used: bool, vols: dict, fail_carve: bool = False):
    calls = []

    def entry(sd, celltag, volume, work):
        calls.append(volume)
        if volume == "carve" and fail_carve:
            raise RuntimeError("carving impossible")
        return fake_result(sd.name, gate_used, vols, volume)

    monkeypatch.setattr(SZ, "run_meal_entry", entry)
    monkeypatch.setattr(SZ, "gt_convexity", lambda sd: {"1": 0.9, "2": 0.5})
    return calls


VOLS = {1: (50.0, 50.0, 44.0), 2: (9.0, 11.0, 8.0)}      # item: (unused, forced carve, plane closing)


def test_run_cell_gate_on_makes_one_run_and_the_stock_is_the_carve_volume(tmp_path, monkeypatch, fake_run_meal):
    sd = make_scan(tmp_path)
    calls = patch_entry(monkeypatch, True, VOLS)
    res = SZ.run_cell("A_T2_ip", "confirm", sd, tmp_path / "out", "meal", work=tmp_path / "w", commit="abc")
    assert calls == ["auto"] and "error" not in res and res["rows_carve"] is None and res["gate"]["used"] is True
    assert res["entry"] == "meal" and res["commit"] == "abc" and res["refine"] == {"mode": "accepted", "gain_all": 0.5}
    rows = res["rows_stock"]
    assert [r["geom_vol_ml"] for r in rows] == [50.0, 11.0] and [r["v_plane"] for r in rows] == [44.0, 8.0] and rows[0]["x"]["height_med_mm"] == 12.0
    assert (tmp_path / "out/A_T2_ip/s990001.json").exists()


def test_run_cell_gate_off_runs_the_forced_carve_and_force_all_does_it_for_gate_on(tmp_path, monkeypatch, fake_run_meal):
    sd = make_scan(tmp_path)
    calls = patch_entry(monkeypatch, False, VOLS)
    res = SZ.run_cell("A_T0_ip", "confirm", sd, tmp_path / "out", "meal", work=tmp_path / "w")
    assert calls == ["auto", "carve"] and res["gate"]["used"] is False
    assert [r["geom_vol_ml"] for r in res["rows_stock"]] == [44.0, 8.0]                  # stock = plane closing on this scene
    assert [r["v_carved"] for r in res["rows_carve"]] == [50.0, 11.0]
    calls = patch_entry(monkeypatch, True, VOLS)
    res = SZ.run_cell("A_T2_ip", "confirm", sd, tmp_path / "out", "meal", force_all=True, work=tmp_path / "w")
    assert calls == ["auto", "carve"] and res["rows_carve"] is not None


def test_run_cell_a_failed_forced_carve_keeps_the_stock_rows_and_a_failed_stock_run_is_an_error_json(tmp_path, monkeypatch, fake_run_meal):
    sd = make_scan(tmp_path)
    patch_entry(monkeypatch, False, VOLS, fail_carve=True)
    res = SZ.run_cell("A_T0_ip", "confirm", sd, tmp_path / "out", "meal", work=tmp_path / "w")
    assert "error" not in res and res["rows_carve"] is None and "carving impossible" in res["gate"]["carve2_error"] and len(res["rows_stock"]) == 2
    bad = tmp_path / "scans" / "s990002"
    bad.mkdir(parents=True)
    res = SZ.run_cell("A_T0_ip", "confirm", bad, tmp_path / "out", "meal", work=tmp_path / "w")
    assert "no GT masks" in res["error"] and json.loads((tmp_path / "out/A_T0_ip/s990002.json").read_text())["error"] == res["error"]
    res = SZ.run_cell("A_T0_ip", "confirm", sd, tmp_path / "out", "nope", work=tmp_path / "w")
    assert "entry must be" in res["error"]


# ------------------------------------------------------------------ driver
def test_driver_reads_cells_claims_resumes_and_resolves_the_entry(tmp_path, monkeypatch):
    cells = tmp_path / "cells.tsv"
    cells.write_text("# comment\nA_T0_ip\tconfirm\t/x/s1\nA_T2_ip\tconfirm\t/x/s1\nA_T2_ip\tconfirm\t/x/s2\n")
    assert [c[0] for c in SZ.read_cells(cells)] == ["A_T0_ip", "A_T2_ip", "A_T2_ip"]
    (tmp_path / "bad.tsv").write_text("a\tb\n")
    with pytest.raises(ValueError):
        SZ.read_cells(tmp_path / "bad.tsv")
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(SystemExit):
        SZ.resolve_entry("auto", out)
    (out / "ENTRY").write_text("main PASS_DRIFT\n")
    assert SZ.resolve_entry("auto", out) == "main" and SZ.resolve_entry("meal", out) == "meal"
    ran = []

    def fake(celltag, sset, sd, out_root, entry, force_all=False, work=None, commit=""):
        ran.append((celltag, sd.name, entry))
        (Path(out_root) / celltag).mkdir(parents=True, exist_ok=True)
        (Path(out_root) / celltag / f"{sd.name}.json").write_text(json.dumps({"gate": {"used": True}, "rows_stock": [], "rows_carve": None}))
        return {"gate": {"used": True}, "rows_stock": [], "rows_carve": None}

    monkeypatch.setattr(SZ, "run_cell", fake)
    SZ.main(["--cells", str(cells), "--out", str(out), "--entry", "auto", "--claim", "--shuffle-seed", "0"])
    assert sorted(ran) == [("A_T0_ip", "s1", "main"), ("A_T2_ip", "s1", "main"), ("A_T2_ip", "s2", "main")]
    SZ.main(["--cells", str(cells), "--out", str(out), "--entry", "auto", "--claim"])       # everything is done: nothing runs again
    assert len(ran) == 3
    assert SZ.claim(out, "A_T2_ip", "s2") is False                                       # a claimed cell cannot be claimed twice
    SZ.main(["--cells", str(cells), "--out", str(out), "--entry", "meal", "--only", "A_T0_ip", "--retry-errors"])
    assert len(ran) == 3


# ------------------------------------------------------------------ collector
def write_cell_json(root: Path, celltag: str, scene: str, entry="meal", gate_used=True, vols=VOLS, refine_mode="accepted", scale=1.0):
    rows = []
    for iid, (vs, vc, vp) in vols.items():
        stock = vc if gate_used else vp
        rows.append({"scene": scene, "split": "confirm", "recipe": "", "item_id": iid, "name": f"food{iid}", "rm_kind": "single", "category": "", "family": "", "mesh": "", "mesh_split": "", "shape_kind": "",
                     "dish": "", "true_vol_ml": 20.0 * iid, "geom_vol_ml": stock * scale, "y": 0.0, "y_unclipped": 0.0, "n_gt": 1, "gt_ids": [iid], "gt_names": [f"food{iid}"], "touch": 0.0, "asset": "",
                     "container": "plate", "scored": True, "n_kept": 2, "gate": True, "f": {"footprint_cm2": 10.0 * iid, "height_mm": 30.0, "carve_raw_ml": vc * 1.05, "carve_model_ml": vc}, "x": {"height_med_mm": 12.0 * iid, "height_mean_mm": 13.0},
                     "v_final": stock * scale, "v_plane": vp, "v_env": vp * 1.2, "v_carved": (vc if gate_used else None)})
    rows_carve = None if gate_used else [{**r, "v_carved": vols[r["item_id"]][1], "f": {"carve_raw_ml": vols[r["item_id"]][1] * 1.05, "carve_model_ml": vols[r["item_id"]][1]}} for r in rows]
    j = {"scene": scene, "celltag": celltag, "set": "confirm", "scan_dir": f"/x/{scene}", "entry": entry, "commit": "abc", "gate": {"used": gate_used, "why": "w", "sigma_mm": 3.1, "margin_mm": 3.1, "has_carve_info": True,
         "forced_rung": False}, "scene_row": {"scene": scene, "frames": 24, "split": "confirm"}, "scene_row_carve": None, "rows_stock": rows, "rows_carve": rows_carve,
         "refine": {"mode": refine_mode}, "carve_info": {}, "gt_convexity": {"1": 0.9, "2": 0.5}, "seconds": 1.0}
    (root / celltag).mkdir(parents=True, exist_ok=True)
    (root / celltag / f"{scene}.json").write_text(json.dumps(j))


def test_collect_adds_celltag_columns_extras_and_lists_error_cells(tmp_path):
    write_cell_json(tmp_path, "A_T2_v3b", "s990001")
    write_cell_json(tmp_path, "A_T2_v3b", "s990002", gate_used=False)
    (tmp_path / "A_T2_v3b" / "s990003.json").write_text(json.dumps({"scene": "s990003", "error": "boom"}))
    it, sc, vr, rep = SC.collect_cells(tmp_path)
    assert len(it) == 4 and rep["n_error_cells"] == 1 and rep["errors"] == {"A_T2_v3b/s990003": "boom"}
    r = it[(it.scene == "s990002") & (it.item_id == 2)].iloc[0]
    assert (r.set, r.capture, r.sensor, r.celltag) == ("A", "T2", "v3b", "A_T2_v3b")
    assert r.dual_v_carve == 11.0 and r.dual_v_plane == 8.0 and r.dual_path_plane == 1 and r.dual_sigma_mm == pytest.approx(3.1)
    assert r.height_med_mm == 24.0 and r.gt_convexity == 0.5 and r.refine_mode == "accepted" and r.forced_ok == 1 and r.n_frames == 24
    g = it[(it.scene == "s990001") & (it.item_id == 1)].iloc[0]
    assert g.dual_path_plane == 0 and g.dual_v_carve == 50.0 and g.dual_v_stock == 50.0
    assert len(sc) == 2 and set(sc["scene"]) == {"s990001", "s990002"}
    cells = tmp_path / "cells.tsv"
    cells.write_text("A_T2_v3b\tconfirm\t/x/s990001\nA_T2_v3b\tconfirm\t/x/s990004\n")
    assert SC.cells_missing(cells, tmp_path) == ["A_T2_v3b/s990004"]
    SC.main(["--root", str(tmp_path), "--out-prefix", str(tmp_path / "res"), "--lists", str(cells)])
    assert len(pd.read_csv(tmp_path / "res_items.csv")) == 4 and json.loads((tmp_path / "res_report.json").read_text())["missing_cells"] == ["A_T2_v3b/s990004"]


# ------------------------------------------------------------------ identity gate
def pub_rows(tmp_path, arm="GTM_T2", carve_used=True, v=None, scale=1.0):
    """Published rows of one arm for scene s990001 (items 1, 2) in the frozen runner's CSV format."""
    ri, rs = tmp_path / "rows_items.csv", tmp_path / "rows_scenes.csv"
    v = v or {1: 50.0, 2: 11.0}
    with open(ri, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "scene", "gid", "V_g", "found", "row_item", "V_hat"])
        for g, x in v.items():
            w.writerow([arm, "s990001", g, 20.0 * g, 1, g, x * scale])
    with open(rs, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "scene", "carve_used", "refine_mode", "refine_gain_all", "refine_gain_obj"])
        w.writerow([arm, "s990001", str(carve_used), "accepted", 0.5, 0.4])
    return ri, rs


def new_rows(tmp_path, scale=1.0, gate_used=True, mode="accepted", tag="A_T2_ip"):
    root = tmp_path / "new"
    write_cell_json(root, tag, "s990001", gate_used=gate_used, refine_mode=mode, scale=scale)
    it, sc, vr, _ = SC.collect_cells(root)
    return it, sc, vr


def grade(tmp_path, scale_new=1.0, scale_pub=1.0, gate_new=True, gate_pub=True, mode="accepted", expect=("s990001",)):
    ri, rs = pub_rows(tmp_path, carve_used=gate_pub, scale=scale_pub)
    it, sc, _ = new_rows(tmp_path, scale=scale_new, gate_used=gate_new, mode=mode)
    return SI.compare(it, sc, SI.load_sealed(ri, rs, "GTM_T2"), expect_scenes=expect)


def test_identity_pass_pass_drift_and_stop(tmp_path):
    assert grade(tmp_path)["status"] == "PASS"
    r = grade(tmp_path, scale_new=1.0 + 5e-9)
    assert r["status"] == "PASS" and r["max_abs_ml"] < 1e-6                              # 5e-9 relative of 50 mL = 2.5e-7 mL
    r = grade(tmp_path, scale_new=1.0005)
    assert r["status"] == "PASS_DRIFT" and r["max_rel"] == pytest.approx(5e-4)
    assert grade(tmp_path, scale_new=1.002)["status"] == "STOP"
    assert grade(tmp_path, gate_new=False, gate_pub=True)["status"] == "STOP"           # the gate path differs
    assert grade(tmp_path, mode="rejected")["status"] == "STOP"                          # the refinement decision differs
    r = grade(tmp_path, expect=("s990001", "s990009"))
    assert r["status"] == "STOP" and r["scenes_without_new_rows"] == ["s990009"]         # a submitted cell without rows can never pass silently


def test_identity_missing_item_and_unpublished_item_are_reported(tmp_path):
    ri, rs = pub_rows(tmp_path, v={1: 50.0, 2: 11.0, 3: 5.0})
    it, sc, _ = new_rows(tmp_path)
    r = SI.compare(it, sc, SI.load_sealed(ri, rs, "GTM_T2"), expect_scenes=["s990001"])
    assert r["status"] == "STOP" and r["missing"] == ["s990001:3"]
    ri, rs = pub_rows(tmp_path, v={1: 50.0})
    r = SI.compare(it, sc, SI.load_sealed(ri, rs, "GTM_T2"), expect_scenes=["s990001"])
    assert r["status"] == "PASS" and r["unpublished_new_items"] == ["s990001:2"]          # listed, left out of the grade


def test_preflight_chooses_the_first_passing_entry_and_writes_entry_or_nothing(tmp_path):
    ri, rs = pub_rows(tmp_path, arm="GTM_T2")
    with open(ri, "a", newline="") as f:                                                   # a T0 arm with the same numbers
        w = csv.writer(f)
        for g, x in {1: 50.0, 2: 11.0}.items():
            w.writerow(["GTM_T0", "s990001", g, 20.0 * g, 1, g, x])
    with open(rs, "a", newline="") as f:
        csv.writer(f).writerow(["GTM_T0", "s990001", "True", "accepted", 0.5, 0.4])
    cells = tmp_path / "cells.tsv"
    cells.write_text("A_T0_ip\tconfirm\t/x/s990001\nA_T2_ip\tconfirm\t/x/s990001\n")
    pre, out = tmp_path / "pre", tmp_path / "out"
    for entry, scale in (("meal", 1.01), ("main", 1.0)):                                   # meal is off by 1 %, main reproduces
        for tag in ("A_T0_ip", "A_T2_ip"):
            write_cell_json(pre / entry, tag, "s990001", entry=entry, scale=scale)
    res = SI.preflight(pre, out, ri, rs, cells)
    assert res["chosen"] == {"entry": "main", "status": "PASS"} and (out / "ENTRY").read_text() == "main PASS\n"
    assert res["entries"]["meal"]["status"] == "STOP"
    out2 = tmp_path / "out2"
    for tag in ("A_T0_ip", "A_T2_ip"):
        write_cell_json(pre / "main", tag, "s990001", entry="main", scale=1.01)
    res = SI.preflight(pre, out2, ri, rs, cells)
    assert res["chosen"] is None and not (out2 / "ENTRY").exists()
    out3 = tmp_path / "out3"
    for tag in ("A_T0_ip", "A_T2_ip"):
        write_cell_json(pre / "meal", tag, "s990001", entry="meal", scale=1.0)
    res = SI.preflight(pre, out3, ri, rs, cells)
    assert res["chosen"]["entry"] == "meal"                                                # meal is tried first


def test_forced_carve_must_equal_the_stock_volume_on_gate_on_scenes():
    ok = pd.DataFrame({"gate_used": [True, True, False], "v_stock": [50.0, 11.0, 8.0], "v_carve": [50.0, 11.0, 30.0]})
    assert SI.forced_equals_stock(ok)["status"] == "PASS"
    bad = ok.copy()
    bad.loc[1, "v_carve"] = 11.5
    assert SI.forced_equals_stock(bad)["status"] == "STOP"
    assert SI.forced_equals_stock(ok.iloc[:0])["status"] == "NO_DATA"


# ------------------------------------------------------------------ real cells
def test_real_cell_check_against_the_committed_cells(tmp_path):
    cells = tmp_path / "real_cells.csv"
    with open(cells, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scan", "n", "phase", "item", "truth_ml", "stock_ml", "carve_ml", "plane_ml"])
        w.writerow(["20261017_212836", "all", 0, "kiwi", 90.5, 98.8, 98.8, 95.3])
        w.writerow(["20261017_212836", 48, 0, "kiwi", 90.5, 98.1, 98.1, 94.7])           # a subset cell: ignored by the check
    runs = tmp_path / "runs"
    runs.mkdir()
    for mode, v in (("auto", 98.8), ("carve", 98.8)):
        (runs / f"20261017_212836_scan__nall_p0_{mode}.json").write_text(json.dumps({"items": [{"name": "kiwi", "volume_ml": v, "volume_plane_ml": 95.3}]}))
    assert SR.check(runs, cells)["status"] == "PASS"
    (runs / "20261017_212836_scan__nall_p0_carve.json").write_text(json.dumps({"items": [{"name": "kiwi", "volume_ml": 98.9, "volume_plane_ml": 95.3}]}))
    r = SR.check(runs, cells)
    assert r["status"] == "STOP" and len(r["bad"]) == 1


def test_mark_writes_done_or_incomplete_and_counts_error_cells(tmp_path):
    write_cell_json(tmp_path, "A_T2_ip", "s990001")
    (tmp_path / "A_T2_ip" / "s990002.json").write_text(json.dumps({"scene": "s990002", "error": "boom"}))
    (tmp_path / "A_T2_ip" / "s990003.json").write_text("{not json")
    cells = tmp_path / "cells.tsv"
    cells.write_text("A_T2_ip\tconfirm\t/x/s990001\nA_T2_ip\tconfirm\t/x/s990002\nA_T2_ip\tconfirm\t/x/s990003\n")
    st = SC.mark(tmp_path, cells, "main")
    assert st["ok"] == 1 and st["error_cells"] == ["A_T2_ip/s990002"] and st["missing"] == ["A_T2_ip/s990003"]
    assert (tmp_path / "INCOMPLETE_main").read_text().startswith("INCOMPLETE cells=3 ok=1 error=1 missing=1") and not (tmp_path / "DONE_main").exists()
    write_cell_json(tmp_path, "A_T2_ip", "s990003")
    st = SC.mark(tmp_path, cells, "main")
    assert not st["missing"] and (tmp_path / "DONE_main").read_text().startswith("DONE cells=3 ok=2 error=1 missing=0") and not (tmp_path / "INCOMPLETE_main").exists()
    SC.main(["--root", str(tmp_path), "--lists", str(cells), "--mark", "main"])


def test_meta_join_on_the_committed_summaries_and_the_hold_flag():
    meta = SM.load_meta(REPO)
    hold = SM.hold_list(REPO)
    assert len(hold) == 11 and len({v["family"] for v in meta["A"].values()}) == 27
    assert meta["A"][("s990000", 1)]["family"] == "Green_Bean+Green_beans"                    # a HOLD family
    assert meta["C"][("s992200", 1)]["family"] == "Kiwi" and meta["D"][("s901000", 1)]["family"] == "cauliflower"
    items = pd.DataFrame({"set": ["A", "A", "C", "D", "A"], "scene": ["s990000", "s990000", "s992200", "s901000", "s990000"], "item_id": [1, 2, 1, 1, 99],
                          "scored": [True, True, True, True, False]})
    out = SM.join_meta(items, meta, hold)
    assert list(out["family"][:4]) == ["Green_Bean+Green_beans", "Edamame", "Kiwi", "cauliflower"] and list(out["hold"]) == [1, 1, 0, 0, 0]
    assert out["family"].iloc[4] is None or pd.isna(out["family"].iloc[4])                      # an unscored row without metadata is kept, not an error
    bad = items.copy()
    bad.loc[4, "scored"] = True
    with pytest.raises(KeyError):
        SM.join_meta(bad, meta, hold)
    wide = items.copy()                                                                           # the collector's rows already have empty family / category / mesh / recipe columns
    for c in ("family", "category", "mesh", "recipe"):
        wide[c] = ""
    out = SM.join_meta(wide, meta, hold)
    assert list(out.columns).count("family") == 1 and list(out["family"][:2]) == ["Green_Bean+Green_beans", "Edamame"] and list(out["recipe"][:1]) == ["v1"]


def test_real_cells_frame_for_the_real_guard(tmp_path):
    cells = tmp_path / "real_cells.csv"
    with open(cells, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scan", "n", "phase", "item", "truth_ml", "stock_ml", "carve_ml", "plane_ml"])
        w.writerow(["20261017_212836", "all", 0, "kiwi", 90.5, 98.8, 98.8, 95.3])
        w.writerow(["20261017_212836", 48, 0, "kiwi", 90.5, 98.1, 98.1, 94.7])
    runs = tmp_path / "runs"
    runs.mkdir()
    for mode, v in (("auto", 98.8), ("carve", 98.9)):
        (runs / f"20261017_212836_scan__nall_p0_{mode}.json").write_text(json.dumps({"items": [{"name": "kiwi", "volume_ml": v, "volume_plane_ml": 95.3, "height_med_mm": 21.0}]}))
    df = SR.real_cells(runs, cells)
    assert len(df) == 1 and df.iloc[0].to_dict() == {"scan": "20261017_212836", "item": "kiwi", "vs": 98.8, "vc": 98.9, "vp": 95.3, "hmed": 21.0, "truth_ml": 90.5}
    (runs / "20261017_212836_scan__nall_p0_carve.json").write_text(json.dumps({"error": "x"}))
    with pytest.raises(RuntimeError):
        SR.real_cells(runs, cells)


# ------------------------------------------------------------------ HOLD list and family units in every set (A4 (3), review findings 2)
def hold_repo(tmp_path, names, newline="\n"):
    (tmp_path / "results/frozen2").mkdir(parents=True, exist_ok=True)
    (tmp_path / "results/frozen2/hold_families.txt").write_bytes(newline.join(names).encode() + newline.encode())
    return tmp_path


def test_hold_list_is_read_with_stripped_names_and_must_have_eleven_distinct_units(tmp_path):
    names = [f"Fam{i}" for i in range(11)]
    assert SM.hold_list(hold_repo(tmp_path, names)) == names
    dirty = names[:3] + ["Fam3 ", " Fam4"] + names[5:]                                            # trailing / leading spaces
    assert SM.hold_list(hold_repo(tmp_path, dirty)) == names
    assert SM.hold_list(hold_repo(tmp_path, dirty, "\r\n")) == names                              # CRLF line ends
    assert SM.hold_list(hold_repo(tmp_path, names[:5] + [""] + names[5:])) == names               # blank lines are ignored
    with pytest.raises(ValueError, match="exactly 11"):
        SM.hold_list(hold_repo(tmp_path, names[:10]))
    with pytest.raises(ValueError, match="exactly 11"):
        SM.hold_list(hold_repo(tmp_path, names + ["Extra"]))
    with pytest.raises(ValueError, match="duplicate"):
        SM.hold_list(hold_repo(tmp_path, names[:10] + [names[0]]))
    assert SM.hold_list(hold_repo(tmp_path, names[:4]), expect=None) == names[:4]


def test_the_committed_hold_list_is_eleven_clean_units_of_the_sealed_set_and_leaves_sixteen_fit_units():
    hold = SM.hold_list(REPO)
    meta = SM.load_meta(REPO)
    assert len(hold) == 11 and all(h == h.strip() and h for h in hold)
    counts = SM.check_hold(hold, meta)
    assert counts == {"sealed_units": 27, "hold_units": 11, "fit_units_sealed": 16}
    with pytest.raises(ValueError, match="not family units of the sealed set"):
        SM.check_hold(hold[:10] + ["Not_a_family"], meta)
    with pytest.raises(ValueError, match="exactly 11"):
        SM.check_hold(hold[:10], meta)


def synthetic_meta():
    one = lambda fam, cat: {"family": fam, "category": cat, "mesh": None, "family_fresh": None, "mass_suspect": None, "recipe": "v1", "layout": None, "stratum": None}      # noqa: E731
    return {"A": {("s1", 1): one("Peach", "Peach"), ("s1", 2): one("Green_Bean+Green_beans", "Green_Bean"), ("s1", 3): one("Kiwi_A", "Kiwi_A")},
            "B": {("t1", 1): one("Apple", "Apple"), ("t1", 2): one("Baked_Potato+Sweet Potato", "Sweet Potato")},
            "C": {("c1", 1): one("Tomato+Tomato_slice", "Tomato_slice"), ("c1", 2): one("Green_Bean+Green_beans", "Green_beans"), ("c1", 3): one("Peach", "Peach")},        # a HOLD family item in the validation set
            "D": {("d1", 1): one("peach", "peach"), ("d1", 2): one("tomato slice", "tomato slice"), ("d1", 3): one("green bean", "green bean"), ("d1", 4): one("apple", "apple"),
                  ("d1", 5): one("quince", "quince")}}


def test_the_family_unit_is_the_same_function_in_every_set_and_hold_applies_to_every_set():
    meta = synthetic_meta()
    um = SM.unit_map(meta)
    assert um["peach"] == "Peach" and um["tomato slice"] == "Tomato+Tomato_slice" and um["green beans"] == "Green_Bean+Green_beans" and um["green bean"] == "Green_Bean+Green_beans"
    items = pd.DataFrame({"set": ["A", "A", "A", "B", "B", "C", "C", "C", "D", "D", "D", "D", "D"], "scene": ["s1", "s1", "s1", "t1", "t1", "c1", "c1", "c1", "d1", "d1", "d1", "d1", "d1"],
                          "item_id": [1, 2, 3, 1, 2, 1, 2, 3, 1, 2, 3, 4, 5], "scored": True})
    out = SM.join_meta(items, meta, ["Peach", "Green_Bean+Green_beans"], expect_hold=None)
    assert list(out["family"]) == ["Peach", "Green_Bean+Green_beans", "Kiwi_A", "Apple", "Baked_Potato+Sweet Potato", "Tomato+Tomato_slice", "Green_Bean+Green_beans", "Peach",
                                   "Peach", "Tomato+Tomato_slice", "Green_Bean+Green_beans", "Apple", "quince"]                                   # the older plates' food names land in the unit of the same food
    assert list(out["hold"]) == [1, 1, 0, 0, 0, 0, 1, 1, 1, 0, 1, 0, 0]                                                                            # a HOLD item of the validation (c1:2, c1:3) and of the older plates (d1:1, d1:3)
    assert dict(out.groupby("set")["hold"].sum()) == {"A": 2, "B": 0, "C": 2, "D": 2}


def test_a_hold_name_that_is_not_a_sealed_unit_and_a_category_in_two_units_are_errors():
    meta = synthetic_meta()
    items = pd.DataFrame({"set": ["A"], "scene": ["s1"], "item_id": [1], "scored": True})
    with pytest.raises(ValueError, match="not family units of the sealed set"):
        SM.join_meta(items, meta, ["Peach", "Peaches"], expect_hold=None)
    with pytest.raises(ValueError, match="exactly 11"):
        SM.join_meta(items, meta, ["Peach"])
    meta["B"][("t1", 3)] = {"family": "Fruit", "category": "Peach", "mesh": None, "family_fresh": None, "mass_suspect": None, "recipe": "v1", "layout": None, "stratum": None}
    with pytest.raises(ValueError, match="family unit conflict"):
        SM.unit_map(meta)                                                                         # the same food in two units across sets
    assert SM.norm_name("Chicken_tender") == SM.norm_name("chicken tender") == "chicken tender" and SM.norm_name("  Cereal  bars ") == "cereal bars"


def test_the_committed_summaries_and_the_older_plates_give_peach_as_a_hold_item_of_the_older_set():
    meta = SM.load_meta(REPO)
    hold = SM.hold_list(REPO)
    d_names = {m["family"] for m in meta["D"].values()}
    assert "peach" in d_names                                                                      # the older plates hold peaches: a food of the HOLD unit "Peach"
    items = pd.DataFrame([{"set": "D", "scene": sc, "item_id": iid, "scored": True} for (sc, iid) in meta["D"]])
    out = SM.join_meta(items, meta, hold)
    assert set(out[out["hold"] == 1]["family"]) == {"Peach"} and (out["family"] == "Peach").sum() >= 1
    assert out[out["hold"] == 0]["family"].isin(hold).sum() == 0


def test_a_food_name_equal_to_a_family_name_that_is_not_a_category_lands_in_that_unit():
    one = lambda fam, cat: {"family": fam, "category": cat, "mesh": None, "family_fresh": None, "mass_suspect": None, "recipe": "v1", "layout": None, "stratum": None}      # noqa: E731
    meta = {"A": {("s1", 1): one("Fruit_mix", "A1"), ("s1", 2): one("Fruit_mix", "A2")}, "B": {}, "C": {}, "D": {("d1", 1): one("fruit mix", "fruit mix")}}
    assert SM.unit_map(meta)["fruit mix"] == "Fruit_mix" and SM.unit_map(meta)["a1"] == "Fruit_mix"
    out = SM.join_meta(pd.DataFrame({"set": ["D"], "scene": ["d1"], "item_id": [1], "scored": True}), meta, ["Fruit_mix"], expect_hold=None)
    assert list(out["family"]) == ["Fruit_mix"] and list(out["hold"]) == [1]
