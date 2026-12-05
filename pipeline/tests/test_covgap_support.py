"""Tests of eval.covgap_support (amendment A1 of the coverage-gap track, docs/COV_GAP.md section A): the run-time base override (shift 0 = identity, the sign convention, restoration, call counting), the response of the
plane-closing prism to a base shift on a synthetic surface (exact for a fixed set of triangles; within the declared 15 % when a thin skirt crosses the 1 mm threshold), the guard of `run_cell`, the interpolation of d, the
slopes, the mechanical verdict on H3, the job lists and file names, the gate on fake run files, the row builder and the markdown."""
from __future__ import annotations

import json
import types
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest

from eval import covgap_real as CR
from eval import covgap_support as S

A, B = S.SCAN_A[:15], S.SCAN_B[:15]
REPO = Path(__file__).resolve().parents[2]
N_UP = np.array([0.0, 0.0, 1.0])


@dataclass
class FakePlane:
    normal: np.ndarray
    d: float

    def height(self, pts):
        return pts @ self.normal + self.d


# ------------------------------------------------------------------------------------------------------------------------------ the override
def test_zero_shift_is_the_identity_and_counts_calls():
    m = types.SimpleNamespace(Plane=FakePlane)
    with S.base_shift(0.0, m) as rec:
        p = m.Plane(N_UP, -0.0123456789)
        q = m.Plane(N_UP, 0.25)
    assert p.d == -0.0123456789 and q.d == 0.25                                   # d - 0.0 is d exactly
    assert isinstance(p, FakePlane) and rec["calls"] == 2 and rec["shift_mm"] == 0.0
    assert m.Plane is FakePlane                                                   # restored


def test_sign_convention_negative_is_the_base_lowered():
    m = types.SimpleNamespace(Plane=FakePlane)
    x = np.array([[0.0, 0.0, 0.020]])                                             # a point 20 mm above the fused plane (d = 0)
    shipped = FakePlane(N_UP, -0.005)                                             # the shipped base: 5 mm above the fused plane
    with S.base_shift(-3.0, m):
        lowered = m.Plane(N_UP, -0.005)
    with S.base_shift(+2.0, m):
        raised = m.Plane(N_UP, -0.005)
    assert shipped.height(x)[0] == pytest.approx(0.015)
    assert lowered.height(x)[0] == pytest.approx(0.018)                           # base 3 mm lower: the point is 3 mm higher above it (base at 2 mm)
    assert raised.height(x)[0] == pytest.approx(0.013)                            # base 2 mm higher (7 mm)
    assert lowered.d == pytest.approx(-0.002) and raised.d == pytest.approx(-0.007)
    # the planner's d (mm of lowering) is minus the shift
    with S.base_shift(-5.742, m):
        assert m.Plane(N_UP, 0.0).d == pytest.approx(+0.005742)


def test_restored_after_an_exception_and_nesting_restores_in_order():
    m = types.SimpleNamespace(Plane=FakePlane)
    with pytest.raises(RuntimeError):
        with S.base_shift(-1.0, m):
            raise RuntimeError("boom")
    assert m.Plane is FakePlane
    with S.base_shift(-1.0, m):
        outer = m.Plane
        with S.base_shift(-2.0, m):
            assert m.Plane(N_UP, 0.0).d == pytest.approx(0.003)                   # the two shifts add: the inner wrapper wraps the outer one
        assert m.Plane is outer
    assert m.Plane is FakePlane


def test_the_override_acts_on_the_real_run_meal_module_and_restores_it():
    pytest.importorskip("open3d")
    import foodscan.run_meal as RM
    from foodscan.volume import Plane
    assert RM.Plane is Plane
    with S.base_shift(-2.0) as rec:
        assert RM.Plane is not Plane
        p = RM.Plane(N_UP, -0.005)
        assert isinstance(p, Plane) and p.d == pytest.approx(-0.003) and rec["calls"] == 1
    assert RM.Plane is Plane


# ------------------------------------------------------------------------------------------------------------------------------ the prism response
def _surface(w=0.04, n=40, h=0.03, skirt=0.0, skirt_h=0.003):
    """Open top surface (no bottom face, like a fused scan): a w x w square at constant height h above the fused plane (z = 0), optionally surrounded by a flat skirt of width `skirt` at height skirt_h.
    Returns (mesh, projected area of the square in m2, projected area of the skirt in m2)."""
    import open3d as o3d
    outer = w + 2 * skirt
    xs = np.linspace(-skirt, w + skirt, n + 1) if skirt > 0 else np.linspace(0.0, w, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    inside = (X >= -1e-12) & (X <= w + 1e-12) & (Y >= -1e-12) & (Y <= w + 1e-12)
    Z = np.where(inside, h, skirt_h)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    T = []
    for i in range(n):
        for j in range(n):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i, j + 1], idx[i + 1, j + 1]
            T += [[a, b, c], [b, d, c]]                                           # counter-clockwise seen from +z: upward-facing
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(V)
    mesh.triangles = o3d.utility.Vector3iVector(np.array(T))
    return mesh, w * w, outer * outer - w * w


def _prism(mesh, shift_mm, base_mm=5.0):
    from foodscan.volume import Plane, mesh_prism_volume
    m = types.SimpleNamespace(Plane=Plane)
    with S.base_shift(shift_mm, m):
        plane = m.Plane(N_UP, -base_mm / 1000.0)                                  # what run_meal builds: the fused plane (d = 0) raised by the dish lift
    return mesh_prism_volume(mesh, plane)


def test_prism_volume_changes_by_footprint_times_shift_exactly_for_a_fixed_set_of_triangles():
    pytest.importorskip("open3d")
    mesh, area, _ = _surface()                                                    # every triangle stays above the 1 mm threshold for every shift tested
    v0 = _prism(mesh, 0.0)
    assert v0 == pytest.approx(area * (0.030 - 0.005) * 1e6, rel=1e-9)            # 16 cm2 x 25 mm = 40 mL
    for s in (-10.0, -8.0, -3.0, -1.0, +1.0, +2.0):
        # lowering the base (negative shift) adds footprint x |shift|; the tolerance is machine precision: the prism sum is exactly linear in the plane offset for a fixed set of kept triangles
        assert _prism(mesh, s) - v0 == pytest.approx(area * (-s / 1000.0) * 1e6, rel=1e-9, abs=1e-9)


def test_a_thin_skirt_crossing_the_1_mm_threshold_stays_inside_the_declared_tolerance_and_a_wide_one_does_not():
    pytest.importorskip("open3d")
    for skirt, inside in ((0.001, True), (0.02, False)):
        mesh, area, skirt_area = _surface(skirt=skirt, n=82 if skirt == 0.001 else 100)
        v = {s: _prism(mesh, s) for s in (0.0, -5.0)}
        slab = area * 5.0e-3 * 1e6                                                # footprint x 5 mm, in mL
        ratio = (v[-5.0] - v[0.0]) / slab                                         # the skirt (3 mm above the fused plane: below the 6 mm base, above 1 mm once the base is at 2 mm or lower) joins when the base is lowered
        assert (abs(ratio - 1.0) <= S.SLAB_TOL) is inside, (skirt, ratio)


# ------------------------------------------------------------------------------------------------------------------------------ the guard of run_cell
def _fake_scan(tmp_path: Path):
    scan = tmp_path / "scans" / S.SCAN_A
    (scan / "rgb").mkdir(parents=True)
    rows = []
    for i in range(6):
        ang = np.radians(60.0 * i)
        cam = np.array([0.15 * np.cos(ang), 0.2, 0.15 * np.sin(ang)])
        fwd = -cam / np.linalg.norm(cam)
        z = -fwd
        y = np.array([0.0, 1.0, 0.0]) - (np.array([0.0, 1.0, 0.0]) @ z) * z
        y /= np.linalg.norm(y)
        x = np.cross(y, z)
        T = np.eye(4)
        T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, cam
        rows.append({"index": i, "trackingState": "normal", "transform": T.tolist()})
    (scan / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (scan / "meta.json").write_text("{}")
    masks = tmp_path / "masks" / S.SCAN_A
    masks.mkdir(parents=True)
    (masks / "instances.json").write_text(json.dumps({"1": {"name": "fruit"}, "2": {"name": "fruit"}}))
    return scan, tmp_path / "masks"


def _fake_run(n_planes: int, lifts=(6.3, 5.4)):
    import foodscan.run_meal as RM

    def run(work, **kw):
        for _ in range(n_planes):
            RM.Plane(N_UP, -0.005)                                                # what the flat-dish branch of run_meal does for each item
        items = [{"name": nm, "volume_ml": 10.0 + k, "volume_plane_ml": 9.0 + k, "volume_envelope_ml": 12.0 + k, "footprint_cm2": 30.0, "height_mm": 40.0, "support_local": {"dish_dz_mm": lz}}
                 for k, (nm, lz) in enumerate(zip(S.FOODS, lifts))]
        return {"items": items, "support": {"carve": {"used": True, "why": "292 views, azimuth gap 6 deg, sigma 2.3 mm", "sigma_mm": 2.3, "margin_mm": 2.3, "mode": kw["volume"]}, "dish_surface": {"mode": "flat", "status": "ok"}},
                "pipeline_version": "x"}
    return run


def test_run_cell_records_the_shift_and_refuses_an_unshifted_item(tmp_path, monkeypatch):
    pytest.importorskip("open3d")
    import foodscan.run_meal as RM
    scan, masks = _fake_scan(tmp_path)
    plane_cls = RM.Plane
    monkeypatch.setattr(RM, "run", _fake_run(2))
    r = S.run_cell(scan, masks, -4.0, "carve", tmp_path / "work")
    assert r["shift_mm"] == -4.0 and r["guard"]["ok"] and r["guard"]["calls"] == 2 and r["n_frames"] == 6 and r["gate"]["why"].startswith("292 views")
    assert [i["dish_dz_mm"] for i in r["items"]] == [6.3, 5.4] and r["reported_gap_deg"] == 6 and RM.Plane is plane_cls
    monkeypatch.setattr(RM, "run", _fake_run(1))                                  # only one of the two items went through the flat-dish branch: the shift was not applied to the other
    with pytest.raises(RuntimeError, match="guard"):
        S.run_cell(scan, masks, -4.0, "carve", tmp_path / "work")
    assert RM.Plane is plane_cls                                                  # restored after the failed run
    monkeypatch.setattr(RM, "run", _fake_run(1, lifts=(6.3, 0.0)))               # the second item fell back to the fused plane (lift 0): one call for one flat item is consistent
    assert S.run_cell(scan, masks, -4.0, "auto", tmp_path / "work")["guard"]["items_with_flat_base"] == 1
    out = tmp_path / "out"
    monkeypatch.setattr(RM, "run", _fake_run(0))
    line = S._job((S.SCAN_A, -4.0, "carve", str(scan.parent), str(masks), str(out), str(tmp_path / "work")))
    assert "ERROR" in line and "error" in json.loads(S.run_path(out, S.SCAN_A, -4.0, "carve").read_text())


# ------------------------------------------------------------------------------------------------------------------------------ interpolation, slopes, verdict
def test_interp_d_linear_between_bracketing_points_none_outside_and_exact_hits():
    sh = list(range(-10, 3))
    ev = [100.0 - 3.28 * s for s in sh]                                           # envelope grows 3.28 mL per mm of lowering
    x = S.interp_d(sh, ev, 100.0 + 3.28 * 5.74)
    assert x == pytest.approx(-5.74, abs=1e-9)
    assert S.interp_d(sh, ev, 100.0 + 3.28 * 10.5) is None and S.interp_d(sh, ev, 100.0 - 3.28 * 2.5) is None
    assert S.interp_d(sh, ev, 100.0 + 3.28 * 4.0) == pytest.approx(-4.0)           # a hit on a grid point (counted once)
    assert S.interp_d(sh[::-1], ev[::-1], 100.0 + 3.28 * 5.74) == pytest.approx(-5.74)   # order does not matter
    assert S.interp_d([-2, -1, 0, 1, 2], [5.0, 3.0, 4.0, 3.0, 5.0], 3.5) in (-1.5, -0.5, 0.5, 1.5)   # non-monotone: the crossing closest to 0 wins
    assert S.interp_d([-2, -1, 0, 1, 2], [5.0, 3.0, 4.0, 3.0, 5.0], 3.5) == pytest.approx(-0.5)


def test_slopes_are_per_millimetre_of_lowering_and_secant_at_zero():
    sh = list(range(-8, 3))
    v = [100.0 - 3.28 * s for s in sh]
    assert S.lowering_slope(sh, v) == pytest.approx(3.28) and S.secant_at_zero(sh, v) == pytest.approx(3.28)
    assert S.lowering_slope(sh, [100.0 + 2.0 * s for s in sh]) == pytest.approx(-2.0)      # a value that falls when the base is lowered has a negative slope
    assert S.secant_at_zero([-8, 0, 2], [1.0, 2.0, 3.0]) is None


def test_h3_verdict_is_the_mechanical_rule():
    def v(k, s):
        return S.h3_verdict({"kiwi": {"d_mm": k}, "sweet potato": {"d_mm": s}})["label"]
    assert v(5.74, 5.14) == "not rejected"
    assert v(1.0, 9.0) == "rejected"                                              # inside 1 to 9 (inclusive) but 8 mm apart
    assert v(1.0, 3.99) == "not rejected" and v(1.0, 4.0) == "rejected"           # a difference of exactly 3 mm rejects
    assert v(0.99, 1.5) == "rejected" and v(8.0, 9.01) == "rejected" and v(9.0, 7.0) == "not rejected"
    assert v(None, 5.0) == "rejected" and v(5.0, None) == "rejected"
    s = S.verdict_sentence(S.h3_verdict({"kiwi": {"d_mm": 5.74}, "sweet potato": {"d_mm": 5.14}}))
    assert "NOT rejected" in s and "5.74" in s and "5.14" in s and "0.60" in s and "not proof" in s
    assert "REJECTED" in S.verdict_sentence(S.h3_verdict({"kiwi": {"d_mm": 12.0}, "sweet potato": {"d_mm": 5.0}}))
    assert "outside the grid" in S.verdict_sentence(S.h3_verdict({"kiwi": {"d_mm": None}, "sweet potato": {"d_mm": 5.0}}))


# ------------------------------------------------------------------------------------------------------------------------------ jobs and names
def test_job_lists_names_and_kinds():
    assert len(S.stage_jobs("gate")) == 4 and len(S.stage_jobs("grid")) == 48 and len(S.stage_jobs("all")) == 52
    assert {s for s, sh, m in S.stage_jobs("gate")} == {S.SCAN_A, S.SCAN_B} and {sh for s, sh, m in S.stage_jobs("gate")} == {0.0}
    assert sorted({sh for s, sh, m in S.stage_jobs("all")}) == [float(x) for x in range(-10, 3)] and {m for *_, m in S.stage_jobs("all")} == {"auto", "carve"}
    assert S.GRID_PLANNER == tuple(range(-8, 3)) and S.GRID_EXTENSION == (-10, -9)
    assert S.tag(0.0) == "+0.000" and S.tag(-0.0) == "+0.000" and S.tag(-8) == "-8.000" and S.tag(-5.7423) == "-5.742" and S.tag(2) == "+2.000"
    f = S.run_path(Path("o"), S.SCAN_B, -5.7423, "carve")
    assert f.name == f"{S.SCAN_B}__s-5.742_carve.json"
    m = S._RUN_RE.match(f.name)
    assert m["scan"] == S.SCAN_B and float(m["shift"]) == -5.742 and m["mode"] == "carve"
    assert [S.row_kind(x) for x in (0, -8, -9, -10, 2, -5.742, -5.0004)] == ["grid", "grid", "extension", "extension", "grid", "exact", "grid"]


# ------------------------------------------------------------------------------------------------------------------------------ rows, gate, markdown
def _write_runs(out: Path, committed: dict, lifts: dict, shift: float, delta_ml: float = 0.0, scans=(S.SCAN_A, S.SCAN_B), modes=S.MODES, stage1: bool = False):
    for scan in scans:
        for mode in modes:
            items = []
            for (s, name), c in committed.items():
                if s != scan[:15]:
                    continue
                items.append({"name": name, "volume_ml": float(c["stock_ml"] if mode == "auto" else c["carve_ml"]) + delta_ml, "volume_plane_ml": float(c["plane_ml"]) + delta_ml,
                              "volume_envelope_ml": float(c["envelope_ml"]) + delta_ml, "footprint_cm2": 33.0, "height_mm": 40.0, "dish_dz_mm": lifts[(s, name)]})
            f = CR.run_path(out, scan, 0, 0, mode) if stage1 else S.run_path(out, scan, shift, mode)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"scan": scan, "mode": mode, "shift_mm": shift, "n_frames": 292, "items": items, "gate": {"why": "292 views, azimuth gap 6 deg, sigma 2.3 mm", "used": True, "sigma_mm": 2.3},
                                     "reported_gap_deg": 6, "subset": {"full_gap_deg": 5.0}, "guard": {"ok": True, "calls": len(items)}}))


def test_gate_on_fake_runs(tmp_path, monkeypatch):
    """The gate compares the shift-0 runs with the committed rows (1e-6 mL), stage 1's files (1e-9 mL) and the committed base heights (0.005 mm)."""
    monkeypatch.chdir(REPO)
    committed, lifts = CR.read_committed(), S.committed_lifts()
    monkeypatch.setattr(S, "GATE_FILE", tmp_path / "gates" / "identity_support.json")
    monkeypatch.setattr(CR, "OUT_DIR", tmp_path / "stage1")
    _write_runs(tmp_path / "stage1", committed, lifts, 0.0, stage1=True)

    class A_:
        pass
    a = A_()
    a.out = tmp_path / "ok"
    _write_runs(a.out, committed, lifts, 0.0)
    assert S.cmd_gate(a) == 0
    g = json.loads(S.GATE_FILE.read_text())
    assert g["status"] == "PASS" and g["n_numbers"] == 16 and g["n_stage1_numbers"] == 20 and g["n_lifts"] == 4 and g["max_abs_diff_ml_committed"] == 0.0
    a.out = tmp_path / "off_stage1"
    _write_runs(a.out, committed, lifts, 0.0, delta_ml=5e-9)                       # inside 1e-6 of the committed rows, outside 1e-9 of stage 1's files
    assert S.cmd_gate(a) == 1 and json.loads(S.GATE_FILE.read_text())["status"] == "STOP"
    a.out = tmp_path / "off_committed"
    _write_runs(a.out, committed, lifts, 0.0, delta_ml=2e-6)
    assert S.cmd_gate(a) == 1
    a.out = tmp_path / "off_lift"
    bad = {k: v + (0.02 if k[1] == "kiwi" else 0.0) for k, v in lifts.items()}
    _write_runs(a.out, committed, bad, 0.0)
    assert S.cmd_gate(a) == 1
    a.out = tmp_path / "missing"
    _write_runs(a.out, committed, lifts, 0.0, scans=(S.SCAN_A,))
    assert S.cmd_gate(a) == 1 and S.SCAN_B in json.loads(S.GATE_FILE.read_text())["missing"]


def _rows(towel_slab=(3.28, 6.76), d=(5.74, 5.14), foods=S.FOODS, shifts=range(-10, 3)):
    """Synthetic complete rows: the plate scan has its envelope at every shift, the towel curve is E0 + slab x (-shift) with E0 chosen so that the equalising lowering is `d`."""
    rows = []
    for fi, food in enumerate(foods):
        env_plate = 100.0 + 150.0 * fi
        for scan, kind, slab, e0, lift in ((A, "plate", 3.3 + fi * 3.4, env_plate, 6.0), (B, "towel", towel_slab[fi], env_plate - d[fi] * towel_slab[fi], 5.0)):
            for sh in shifts:
                env = e0 + slab * (-sh)
                plane = env - 0.2 * slab * (25.0 - sh)
                carve = env - 3.0
                truth = 90.5 + 161.5 * fi
                row = {"scan": scan, "kind": kind, "food": food, "shift_mm": float(sh), "row_kind": S.row_kind(sh), "n_frames": 292, "truth_ml": truth, "lift_mm": lift, "base_mm": lift + sh, "footprint_cm2": slab * 10.0,
                       "height_mm": 40.0, "envelope_ml": env, "plane_ml": plane, "underside_ml": env - plane, "carve_ml": carve, "stock_ml": carve, "bl075_ml": CR.blend(plane, carve, 0.75),
                       "plane_ml_carve_run": plane, "envelope_ml_carve_run": env, "gate_why": "292 views, azimuth gap 6 deg, sigma 2.3 mm", "gate_used": True, "sigma_mm": 2.3, "forced_gate_why": "forced", "shift_calls": 2}
                for k in ("envelope", "plane", "carve", "stock", "bl075"):
                    row[f"err_{k}_pct"] = 100.0 * (row[f"{k}_ml"] / truth - 1.0)
                rows.append(row)
    return rows


def test_equalising_shift_sensitivity_and_at_d_on_synthetic_rows():
    rows = _rows()
    dm = S.equalising_shifts(rows)
    assert dm["kiwi"]["d_mm"] == pytest.approx(5.74) and dm["sweet potato"]["d_mm"] == pytest.approx(5.14)
    assert dm["kiwi"]["first_order_mm"] == pytest.approx(5.74) and dm["kiwi"]["bracket"] == [-6.0, -5.0] and dm["kiwi"]["status"] == "ok"
    assert S.h3_verdict(dm)["label"] == "not rejected"
    sens = {(s["kind"], s["food"], s["estimator"]): s for s in S.sensitivity(rows)}
    e = sens[("towel", "kiwi", "envelope")]
    assert e["slope_ml_per_mm"] == pytest.approx(3.28) and e["slab_ml_per_mm"] == pytest.approx(3.28) and e["slope_over_slab"] == pytest.approx(1.0) and e["within_slab_tol"]
    assert e["slope_pct_truth_per_mm"] == pytest.approx(100 * 3.28 / 90.5) and e["secant0_ml_per_mm"] == pytest.approx(3.28)
    assert sens[("towel", "kiwi", "underside")]["slope_ml_per_mm"] == pytest.approx(0.2 * 3.28)      # the underside term grows by 0.2 x footprint per mm of lowering
    assert sens[("towel", "kiwi", "plane")]["slope_ml_per_mm"] == pytest.approx(0.8 * 3.28)
    # no bracket inside the grid: d is outside, the verdict rejects
    far = S.equalising_shifts(_rows(d=(11.0, 5.0)))
    assert far["kiwi"]["d_mm"] is None and far["kiwi"]["status"] == "outside the grid" and S.h3_verdict(far)["label"] == "rejected"
    # the runs at d: a towel row at the rounded shift -d reads as the check of the interpolation
    ex = [dict(r, row_kind="exact") for r in _rows(shifts=[-5.74, -5.14]) if r["scan"] == B and (r["food"], r["shift_mm"]) in (("kiwi", -5.74), ("sweet potato", -5.14))]
    rows2 = rows + ex
    out = S.at_d(rows2, S.equalising_shifts(rows2))
    assert [x["food"] for x in out] == ["kiwi", "sweet potato"] and all(abs(x["residual_ml"]) < 0.05 for x in out) and "err_plane_pct_at_d" in out[0] and "err_plane_pct_at_0" in out[0]
    assert out[0]["run_shift_mm"] == -5.74 and out[1]["run_shift_mm"] == -5.14 and out[0]["base_mm"] == pytest.approx(5.0 - 5.74)


def test_build_rows_from_fake_run_files_skips_errors_and_incomplete_pairs(tmp_path, monkeypatch):
    monkeypatch.chdir(REPO)
    committed, lifts = CR.read_committed(), S.committed_lifts()
    out = tmp_path / "out"
    _write_runs(out, committed, lifts, 0.0)
    _write_runs(out, committed, lifts, -3.0)
    _write_runs(out, committed, lifts, -9.0, scans=(S.SCAN_A,), modes=("auto",))              # one mode only: no row
    f = S.run_path(out, S.SCAN_B, -3.0, "carve")
    f.write_text(json.dumps({"error": "boom"}))                                                # an error run: that (scan, shift) is skipped
    rows = S.build_rows(out)
    assert {(r["scan"], r["shift_mm"]) for r in rows} == {(A, 0.0), (B, 0.0), (A, -3.0)}
    r = next(x for x in rows if x["scan"] == A and x["food"] == "kiwi" and x["shift_mm"] == -3.0)
    assert r["base_mm"] == pytest.approx(lifts[(A, "kiwi")] - 3.0) and r["row_kind"] == "grid" and r["kind"] == "plate"
    assert r["underside_ml"] == pytest.approx(r["envelope_ml"] - r["plane_ml"]) and r["err_plane_pct"] == pytest.approx(100 * (r["plane_ml"] / r["truth_ml"] - 1))


def test_markdown_has_no_pipe_inside_a_cell_and_carries_the_verdict(tmp_path):
    rows = _rows()
    md = S.to_markdown(rows)
    assert "H3 is NOT rejected" in md and "(a) Sensitivity tables" in md and "(c) Footprint" in md and "(b) The base lowering d" in md and "(d) Errors on the towel scan" in md
    width = None
    for line in md.splitlines() + [""]:
        if line.startswith("|"):
            width = line.count("|") if width is None else width
            assert line.count("|") == width, line                                      # every row of a table has the header's number of cells: no stray pipe inside a cell
        else:
            width = None


# ------------------------------------------------------------------------------------------------------------------------------ the committed results (skipped until they exist)
CSV = REPO / "results/covgap/support/support_shift.csv"


@pytest.mark.skipif(not CSV.exists(), reason="results/covgap/support/support_shift.csv not written yet")
def test_committed_results_follow_the_declared_relations():
    import csv
    rows = []
    for r in csv.DictReader(open(CSV)):
        for k in ("shift_mm", "truth_ml", "lift_mm", "base_mm", "footprint_cm2", "envelope_ml", "plane_ml", "underside_ml", "carve_ml", "stock_ml", "bl075_ml") + tuple(f"err_{k}_pct" for k in ("envelope", "plane", "carve", "stock", "bl075")):
            r[k] = float(r[k])
        r["gate_used"] = r["gate_used"] == "True"
        rows.append(r)
    sens = S.sensitivity(rows)
    assert len(sens) == 4 * len(S.EST)
    for scan in (A, B):
        for food in S.FOODS:
            g = S._sel(rows, scan, food, kinds=("grid", "extension"))
            env = [r["envelope_ml"] for r in g]
            assert all(env[i] >= env[i + 1] for i in range(len(env) - 1)), (scan, food)   # the envelope never grows when the base is raised (shifts sorted from -10 up)
            assert all(r["gate_used"] for r in g) and all(abs(r["stock_ml"] - r["carve_ml"]) < 1e-6 for r in g)   # the shift never changed the gate: the shipped gate IS the forced carve
    for s in sens:
        if s["estimator"] == "envelope":
            assert abs(s["slope_over_slab"] - 1.0) <= S.SLAB_TOL, s                   # the declared tolerance of A1.w6 for the exact response of the prism
        # the forced carve is held to the same band in A1.w6 only as a reported check ("a deviation is a result and not the failure of a gate"): the flag in the table is the rule applied to the slope
        assert s["within_slab_tol"] == (abs(s["slope_over_slab"] - 1.0) <= S.SLAB_TOL)


def test_markdown_is_a_pure_rendering_of_the_written_csv(tmp_path):
    """to_markdown(load_rows_csv(csv), gate) equals the md written from the same rows: nothing in the tables is typed in or recomputed."""
    import csv
    rows = _rows()
    cols = list(rows[0].keys())
    with open(tmp_path / "support_shift.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    again = S.load_rows_csv(tmp_path / "support_shift.csv")
    assert S.to_markdown(again) == S.to_markdown(rows)


@pytest.mark.skipif(not CSV.exists(), reason="results/covgap/support/support_shift.csv not written yet")
def test_committed_md_is_a_pure_rendering_of_the_committed_csv():
    gate = json.loads((REPO / "results/covgap/gates/identity_support.json").read_text())
    assert S.to_markdown(S.load_rows_csv(CSV), gate) == (REPO / "results/covgap/support/support_shift.md").read_text()


def test_disagreement_table_is_carve_minus_plane_closing_at_the_shipped_base_and_at_d():
    rows = _rows()
    ex = [dict(r, row_kind="exact") for r in _rows(shifts=[-5.74, -5.14]) if r["scan"] == B and (r["food"], r["shift_mm"]) in (("kiwi", -5.74), ("sweet potato", -5.14))]
    rows = rows + ex
    dm = S.equalising_shifts(rows)
    dis = S.disagreement(rows, dm)
    assert len(dis) == 4 + 2 and {x["where"] for x in dis} == {"shipped base", "at d"}
    for x in dis:
        assert x["carve_minus_plane_pts"] == pytest.approx(x["err_carve_pct"] - x["err_plane_pct"])
    k = next(x for x in dis if x["kind"] == "towel" and x["food"] == "kiwi" and x["where"] == "at d")
    r = next(r for r in rows if r["scan"] == B and r["food"] == "kiwi" and r["shift_mm"] == -5.74)
    assert k["shift_mm"] == -5.74 and k["err_carve_pct"] == pytest.approx(r["err_carve_pct"])
    assert "(e) The disagreement" in S.to_markdown(rows)
