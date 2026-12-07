"""Tests of the corrected shape input of the fits on SAM 3D's meshes (docs/S3D_FIT.md amendment A4 items 3 to 5, stage 2d of track MAIN/s3dfit): the committed file `results/s3dfit/stage2/shape_input.json` equals what A4
states and what the code does (eight and more deliberate changes are refused), the validity rule and its bounds, what the library is handed on the synthetic mirror of tests/s3f_testkit.py (E0 on the raw mesh, E0i / R7 / R8
on the corrected surface, R7 / R8 started from E0's placement), that E0 and TRUE x FIT are untouched, that a view that is not valid is not fitted, the tag of every cell file, the SAM x FIT only mode (no truth file is
opened), the refusal of an output folder that holds the cells of another run, and the gates and rows on such cells.  No DEV, TEST or sealed file.  The explicit switch of the old behaviour (`--raw-mesh`) is checked
against a REAL cell of run 1 in `test_the_raw_mesh_switch_reproduces_a_cell_of_run_1` (skipped when the local mirror or run 1's fetched cells are absent)."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3f_testkit as TK  # noqa: E402
from test_s3f_fitrun import FAST, jl, payload, ran, synthetic_s3e  # noqa: E402,F401

from eval import s3dfit_ceil_run as RUN  # noqa: E402
from eval import s3dfit_data as D  # noqa: E402
from eval import s3dfit_fit as FIT  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from eval import s3f_fitrun as FR  # noqa: E402
from eval import s3f_rows as RW  # noqa: E402
from eval import s3f_shapein as SI  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SHAPE_INPUT = ROOT / "results" / "s3dfit" / "stage2" / "shape_input.json"
DOC = ROOT / "docs" / "S3D_FIT.md"
N_RAW_FACES = 1280                                                                                               # the synthetic SAM 3D mesh: an icosphere of subdivision 3 (642 vertices, 1280 faces)


def is_raw(shape) -> bool:
    return len(shape.faces) == N_RAW_FACES and len(shape.verts) == 642


def a4_text() -> str:
    t = DOC.read_text()
    i = t.index("### A4. Planner's amendment of 2026-12-06 21:14 CST")
    return t[i:t.index("\n## 0.12 ", i)]


def strip(o, keys=("time_s", "seconds", "written_epoch")):
    """A record without its run times (everything else of a deterministic run is identical)."""
    if isinstance(o, dict):
        return {k: strip(v, keys) for k, v in o.items() if k not in keys}
    if isinstance(o, list):
        return [strip(v, keys) for v in o]
    return o


# ------------------------------------------------------------------------------------------------------------------------------ the committed file
def test_the_committed_file_equals_what_a4_states_and_what_the_code_does():
    si = FR.load_shape_input(SHAPE_INPUT)                                                                        # also runs check_shape_input: version, constants of eval.s3f_shapein, module sha256
    c, v = si["candidate"], si["validity"]
    assert si["applies_to"] == {"E0": "raw", "E0i": "candidate", "R7": "candidate", "R8": "candidate"} == FR.SHAPE_APPLIES_TO          # E0 on the raw mesh; the fits on SAM 3D's mesh get the corrected surface
    assert (c["function"], c["match"], c["smooth"], c["level"], c["k_max"], c["level_bracket"], c["binary"], c["iters"]) == ("eval.s3f_shapein.solid_mesh", "auto", SI.SMOOTH, SI.LEVEL, SI.K_MAX, list(SI.LEVEL_BRACKET), False, 16)
    assert (v["lo"], v["hi"], v["invalid"], v["min_valid_views_per_cell"], v["max_invalid_share"]) == (0.95, 1.05, "skip", 3, 0.01) == (*FR.VALID_RATIO, "skip", K.MIN_VIEWS, 0.01)
    assert si["sha256"] == hashlib.sha256(SHAPE_INPUT.read_bytes()).hexdigest() and si["tag"] == "single-wall-solid-auto-v1"
    rec = FR.shape_record(si)
    assert rec["tag"] == si["tag"] and rec["sha256"] == si["sha256"] and rec["module_sha256"] == FR.module_sha256() and rec["applies_to"]["E0"] == "raw" and rec["validity"] == [0.95, 1.05]
    assert FR.shape_record(None) == {"tag": "raw", "sha256": None, "module_sha256": None}
    r = si["run2"]                                                                                               # run 2 has its OWN folders: none of run 1's names
    assert r["out"].endswith("/fits_run2") and r["logs"].endswith("/logs_run2") and r["gate_out"].endswith("/gate_run2") and r["tests_out"].endswith("/tests_run2") and r["mutants_out"].endswith("/mut_run2")
    assert all(x.endswith(("/fits", "/logs", "/gate", "/tests", "/mut", "/STATUS.log")) for x in r["run1_folders_never_touched"]) and not any(r[k].endswith(("/fits", "/logs")) for k in ("out", "logs"))


def test_the_committed_file_is_the_one_the_amendment_describes():
    if not DOC.exists():
        pytest.skip("docs/ is not deployed")
    a4 = a4_text()
    si = json.loads(SHAPE_INPUT.read_text())
    c, v = si["candidate"], si["validity"]
    assert 'eval.s3f_shapein.solid_mesh(match="auto")' in a4 and c["match"] == "auto"                          # item 3
    assert "marching cubes of the smoothed solid at level 0.5" in a4 and c["level"] == 0.5
    assert "where that scaling would exceed 1.05" in a4 and c["k_max"] == 1.05
    assert "(ratio in [0.95, 1.05])" in a4 and (v["lo"], v["hi"]) == (0.95, 1.05)                                 # item 4
    assert "a view that is not valid is not fitted, is left out of every aggregate of the fitted candidates" in a4.replace("A view that is not valid", "a view that is not valid")
    assert "run 2 stops if any cell is in that state or if more than 1 % of the views are not valid" in a4 and v["max_invalid_share"] == 0.01 and v["min_valid_views_per_cell"] == 3
    assert "For every FIT on a SAM 3D mesh (E0i, R7, R8)" in a4 and "E0 (the midterm extent placement, which is also the start of R7 and R8) is computed from the raw mesh exactly as before" in a4          # item 3
    assert "SAM x FIT only" in a4 and "in its OWN output and log folders" in a4                                  # item 5
    assert "78c3f927" in a4 and "78c3f927" in c["module_commit_note"]                                          # the commit A4 cites; the blob of the module is the same there as at the commit that last changed it


def test_the_file_names_the_module_it_was_made_for():
    si = json.loads(SHAPE_INPUT.read_text())
    assert si["candidate"]["module_sha256"] == hashlib.sha256((ROOT / "pipeline" / "eval" / "s3f_shapein.py").read_bytes()).hexdigest()
    try:
        last = subprocess.run(["git", "log", "-1", "--format=%H", "--", "pipeline/eval/s3f_shapein.py"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.strip()
        cited = subprocess.run(["git", "rev-parse", "78c3f927:pipeline/eval/s3f_shapein.py", f"{si['candidate']['module_commit']}:pipeline/eval/s3f_shapein.py"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    except Exception:                                                                                          # noqa: BLE001
        pytest.skip("git is not available")
    if not last or cited.returncode != 0:
        pytest.skip("no git history here (a deployed tree)")
    blobs = cited.stdout.split()
    assert last == si["candidate"]["module_commit"] and len(blobs) == 2 and blobs[0] == blobs[1]            # the recorded commit is the last that changed the module; the cited commit has the same blob


def _changes():
    def c(f):
        return f
    return [("match rescale", lambda s: s["candidate"].update(match="rescale")), ("smooth 1.0", lambda s: s["candidate"].update(smooth=1.0)), ("level 0.4", lambda s: s["candidate"].update(level=0.4)),
            ("k_max 1.1", lambda s: s["candidate"].update(k_max=1.1)), ("bracket", lambda s: s["candidate"].update(level_bracket=[0.1, 0.5])), ("binary", lambda s: s["candidate"].update(binary=True)),
            ("iters 8", lambda s: s["candidate"].update(iters=8)), ("function", lambda s: s["candidate"].update(function="eval.s3f_core.true_mesh")),
            ("lower bound 0.90", lambda s: s["validity"].update(lo=0.90)), ("upper bound 1.10", lambda s: s["validity"].update(hi=1.10)), ("invalid -> raw mesh", lambda s: s["validity"].update(invalid="raw")),
            ("R7 on the raw mesh", lambda s: s["applies_to"].update(R7="raw")), ("R8 on the raw mesh", lambda s: s["applies_to"].update(R8="raw")), ("E0i on the raw mesh", lambda s: s["applies_to"].update(E0i="raw")),
            ("E0 on the corrected shape", lambda s: s["applies_to"].update(E0="candidate")), ("module sha", lambda s: s["candidate"].update(module_sha256="0" * 64)), ("version 2", lambda s: s.update(version=2)),
            ("no tag", lambda s: s.update(tag=""))]


@pytest.mark.parametrize("name,change", _changes(), ids=[n for n, _ in _changes()])
def test_a_deliberate_change_of_the_file_is_refused(name, change, tmp_path):
    si = json.loads(SHAPE_INPUT.read_text())
    FR.check_shape_input(si)                                                                                   # the committed text passes
    bad = copy.deepcopy(si)
    change(bad)
    with pytest.raises(ValueError):
        FR.check_shape_input(bad)
    p = tmp_path / "shape_input.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        FR.load_shape_input(p)


def test_an_unchanged_copy_of_the_file_loads_and_none_means_the_old_behaviour(tmp_path):
    p = tmp_path / "copy.json"
    p.write_bytes(SHAPE_INPUT.read_bytes())
    a, b = FR.load_shape_input(p), FR.load_shape_input(SHAPE_INPUT)
    assert a == b and a["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest() and FR.load_shape_input(None) is None


# ------------------------------------------------------------------------------------------------------------------------------ the validity rule
def fake_fit(vol_c, u=1.0, raises=False):
    def Shape(V, Fc):
        if raises:
            raise RuntimeError("boom")
        return NS(vol_c=vol_c, u=u, faces=Fc, verts=V)
    return NS(Shape=Shape)


def fake_solid_mesh(calls):
    def solid_mesh(ms, **kw):
        calls.append(kw)
        return np.zeros((4, 3)), np.zeros((4, 3), int), {"branch": "level", "rescale": 1.0, "level": 0.31, "mesh_volume": 0.97, "solid_volume": 1.0, "watertight": True, "n_faces": 4}
    return solid_mesh


@pytest.mark.parametrize("ratio,valid", [(0.9499, False), (0.95, True), (0.97, True), (1.0, True), (1.03, True), (1.05, True), (1.0501, False), (0.2, False), (0.14, False), (2.0, False), (float("nan"), False), (float("inf"), False)])
def test_the_validity_rule_is_the_closed_interval_of_a4(monkeypatch, ratio, valid):
    calls: list = []
    monkeypatch.setattr(FR.SI, "solid_mesh", fake_solid_mesh(calls))
    si = FR.load_shape_input(SHAPE_INPUT)
    r = FR.build_candidate(fake_fit(ratio * 1.0), NS(vol_local_m3=1.0), si)                                      # ratio = vol_c u^3 / solid volume
    assert r["valid"] is valid and r["record"]["valid"] is valid and (r["shape"] is not None) is valid
    assert (r["record"]["reason"] is None) is valid
    assert (r["record"]["ratio"] == ratio or not np.isfinite(ratio)) and r["record"]["branch"] == "level" and r["record"]["level"] == 0.31
    json.dumps(r["record"])                                                                                    # the record goes into the cell file


def test_the_ratio_is_the_librarys_volume_over_the_solids_and_the_construction_gets_the_parameters_of_the_file(monkeypatch):
    calls: list = []
    monkeypatch.setattr(FR.SI, "solid_mesh", fake_solid_mesh(calls))
    si = FR.load_shape_input(SHAPE_INPUT)
    r = FR.build_candidate(fake_fit(vol_c=0.5, u=2.0), NS(vol_local_m3=4.0), si)                                 # 0.5 x 2^3 / 4 = 1
    assert r["record"]["ratio"] == pytest.approx(1.0) and r["valid"]
    r = FR.build_candidate(fake_fit(vol_c=0.5, u=2.0), NS(vol_local_m3=2.0), si)                                 # 0.5 x 8 / 2 = 2: not valid (a volume that ignores u^3 would give 0.25 either way)
    assert r["record"]["ratio"] == pytest.approx(2.0) and not r["valid"]
    assert calls[0] == {"smooth": 0.7, "binary": False, "level": 0.5, "match": "auto", "iters": 16}              # exactly the parameters of A4 item 3 (match "auto": the plain rescale is not what A4 states)
    assert r["record"]["mesh_over_solid"] == pytest.approx(0.97) and r["record"]["watertight"] is True and r["record"]["n_faces"] == 4


def test_a_construction_that_fails_is_a_view_that_is_not_valid_and_never_an_exception(monkeypatch):
    monkeypatch.setattr(FR.SI, "solid_mesh", fake_solid_mesh([]))
    si = FR.load_shape_input(SHAPE_INPUT)
    r = FR.build_candidate(fake_fit(1.0, raises=True), NS(vol_local_m3=1.0), si)
    assert not r["valid"] and r["shape"] is None and "construction failed" in r["record"]["reason"] and r["record"]["ratio"] is None
    monkeypatch.setattr(FR.SI, "solid_mesh", lambda ms, **kw: (_ for _ in ()).throw(ValueError("no surface")))
    r = FR.build_candidate(fake_fit(1.0), NS(vol_local_m3=1.0), si)
    assert not r["valid"] and "construction failed" in r["record"]["reason"]


def test_the_corrected_surface_of_a_real_solid_has_the_solids_volume_and_the_same_frame(tmp_path):
    import trimesh
    mesh = trimesh.creation.icosphere(subdivisions=3, radius=0.5)
    V, Fc = np.asarray(mesh.vertices, np.float32).astype(float), np.asarray(mesh.faces)
    ms = D.SolidCache(tmp_path / "c").solid(V, Fc)
    si = FR.load_shape_input(SHAPE_INPUT)
    r = FR.build_candidate(FIT, ms, si)
    assert r["valid"] and 0.99 < r["record"]["ratio"] < 1.01 and r["record"]["branch"] == "rescale" and r["record"]["watertight"] and not is_raw(r["shape"])
    assert np.allclose(r["shape"].c, ms.centroid, atol=0.2 * ms.pitch) and abs(r["shape"].u - 1.0) < 0.05                       # the same local frame as the cached solid (so E0's placement applies unchanged), a sphere of diameter 1


# ------------------------------------------------------------------------------------------------------------------------------ the runner on the synthetic mirror
@pytest.fixture(scope="module")
def cand(ran, tmp_path_factory):
    """The corrected shape input on the SAME synthetic cell as the raw run of the `ran` fixture (the ip cell of the sam group, TRUE x FIT included), with spies on what the library is handed."""
    out = tmp_path_factory.mktemp("cand") / "out"
    cell = [c for c in ran["cells"] if c["sensor"] == "ip"]
    calls = {"e0": [], "e0i": [], "fit": []}
    o_e0, o_e0i, o_fit = FIT.fit_e0, FIT.fit_e0i, FIT.fit_r
    with pytest.MonkeyPatch.context() as mp:
        def e0(shape, start, scan, *a, **k):
            r = o_e0(shape, start, scan, *a, **k)
            calls["e0"].append((shape, start, r))
            return r

        def e0i(shape, start, scan, *a, **k):
            calls["e0i"].append((shape, start))
            return o_e0i(shape, start, scan, *a, **k)

        def fit(shape, start, scan, **k):
            calls["fit"].append((shape, start, k))
            return o_fit(shape, start, scan, **k)
        mp.setattr(FIT, "fit_e0", e0)
        mp.setattr(FIT, "fit_e0i", e0i)
        mp.setattr(FIT, "fit_r", fit)
        t0 = time.time()
        msg = FR.work_group(payload(ran["mk"], out, cell, ran["specs"], truefit=True, shape_input=SHAPE_INPUT))
        t1 = time.time()
    rec = json.loads((out / "cells" / cell[0]["celltag"] / f"{TK.SCENE}.json").read_text())
    return {"out": out, "cell": cell, "msg": msg, "calls": calls, "rec": rec, "t": (t0, t1)}


def test_the_library_is_handed_the_raw_mesh_for_e0_and_the_corrected_surface_for_e0i_r7_r8(cand, ran):
    c = cand["calls"]
    n = 3                                                                                                      # views of the synthetic cell; the SAM x FIT part comes first, TRUE x FIT after it
    raw_e0, inner_e0 = c["e0"][0:2 * n:2], c["e0"][1:2 * n:2]                                                  # per view: E0 directly (raw), then the extent step inside E0i
    assert all(is_raw(s) for s, _, _ in raw_e0)                                                                # E0 is computed on the raw mesh exactly as before
    assert all(not is_raw(s) for s, _, _ in inner_e0) and all(not is_raw(s) for s, _ in c["e0i"][:n])           # E0i is given the corrected surface
    fits = c["fit"][:2 * n]
    assert len(fits) == 2 * n and all(not is_raw(s) for s, _, _ in fits)                                       # R7 and R8
    for (s, start, k), (rs, rstart, r0) in zip(fits[0::2], raw_e0):                                            # R7 starts from E0's placement, computed on the RAW mesh
        assert np.array_equal(start.A, r0.placement.A) and np.array_equal(start.t, r0.placement.t) and k["mode"] == "r1"
    for (s, start, k), (rs, rstart, r0) in zip(fits[1::2], raw_e0):
        assert np.array_equal(start.A, r0.placement.A) and k["mode"] == "r2" and len(k["extra_starts"]) == 1
    solid = D.SolidCache(ran["mk"]["mirror"] / "s3dfit" / "solidcache").load_key(cand["rec"]["views"]["000000"]["mesh_key"])
    for s, _, _ in inner_e0:                                                                                   # the library's volume of what it was given is the solid's (the validity ratio, within 5 %)
        assert 0.95 <= s.vol_c * s.u ** 3 / solid.vol_local_m3 <= 1.05


def test_every_cell_file_and_every_record_carries_the_shape_input(cand, ran):
    rec = cand["rec"]
    si = FR.load_shape_input(SHAPE_INPUT)
    assert rec["shape_input"] == FR.shape_record(si) and rec["shape_input"]["tag"] == "single-wall-solid-auto-v1" and rec["shape_input"]["sha256"] == hashlib.sha256(SHAPE_INPUT.read_bytes()).hexdigest()
    assert rec["shape_input"]["module_sha256"] == FR.module_sha256()
    assert cand["t"][0] < rec["written_epoch"] < cand["t"][1] + 1.0 and rec["truefit_run"] is True                # the time the file was written, on the clock of the machine that wrote it
    assert (rec["n_usable"], rec["n_valid"], rec["n_invalid"]) == (3, 3, 0)
    for fid, v in rec["views"].items():
        s = v["shape_input"]
        assert s["valid"] is True and 0.95 <= s["ratio"] <= 1.05 and s["branch"] in ("rescale", "level") and s["reason"] is None and s["watertight"] is True
        assert v["E0"]["shape_input"] == "raw" and all(v[f]["shape_input"] == "candidate" for f in ("E0i", "R7", "R8"))
    raw = jl(ran, cand["cell"][0]["celltag"])                                                                  # the same cell of the raw run: the old behaviour is tagged `raw`
    assert raw["shape_input"] == {"tag": "raw", "sha256": None, "module_sha256": None} and all(v["E0"]["shape_input"] == "raw" and all(v[f]["shape_input"] == "raw" for f in ("E0i", "R7", "R8")) for v in raw["views"].values())
    assert "shape_input" not in next(iter(raw["truefit"]["seeds"].values()))["fits"]["R7"] and "shape_input" not in rec["truefit"]["seeds"]["0"]["fits"]["R7"]      # TRUE x FIT records are not tagged: untouched


def test_e0_is_exactly_the_raw_mesh_e0_and_true_x_fit_is_untouched(cand, ran):
    raw, new = jl(ran, cand["cell"][0]["celltag"]), cand["rec"]
    assert set(raw["views"]) == set(new["views"])
    for fid in raw["views"]:
        assert strip(raw["views"][fid]["E0"]) == strip(new["views"][fid]["E0"])                                  # E0 (placement, S_sil, info incl. v_ext_ml): identical, it is computed on the raw mesh
        assert raw["views"][fid]["s_ext_ml"] == new["views"][fid]["s_ext_ml"] and raw["views"][fid]["mesh_key"] == new["views"][fid]["mesh_key"]
    assert strip(raw["identities"]) == strip(new["identities"]) and raw["same_frame"] == new["same_frame"] and raw["f"] == new["f"] and raw["scan"] == new["scan"]
    assert strip(raw["truefit"]) == strip(new["truefit"]) and strip(raw["registration"]) == strip(new["registration"])   # TRUE x FIT: the same Shape, the same fits, the same starts
    assert set(new["views"][sorted(new["views"])[0]]) == set(raw["views"][sorted(raw["views"])[0]]) | {"shape_input"}


def test_the_fits_on_the_corrected_shape_are_not_those_of_the_raw_mesh(cand, ran):
    """The raw run and this one differ in E0i / R7 / R8 (the library was given another surface) while the scored solid is the same cached one."""
    raw, new = jl(ran, cand["cell"][0]["celltag"]), cand["rec"]
    for fid in raw["views"]:
        for f in ("E0i", "R7", "R8"):
            a, b = raw["views"][fid][f], new["views"][fid][f]
            assert a["lib"]["v_shape_ml"] != b["lib"]["v_shape_ml"] or a["objective"] != b["objective"]
            assert b["lib"]["v_shape_ml"] > 0 and b["comps"]["V_mesh"] > 0 and b["centroid_gap_mm"] is not None and abs(b["centroid_gap_mm"]) < 2.0       # the corrected surface sits on the solid's centroid


def test_the_librarys_volume_at_every_fitted_placement_equals_the_constructions_ratio(cand, ran):
    from eval import s3f_gates2b as G
    rec = cand["rec"]
    vol = G.solid_volumes([rec], ran["mk"]["mirror"], cand["out"])
    chk = G.run2_fit_ratio([rec], vol)
    assert chk["ok"] and chk["n_fits"] == 9 and chk["max_rel_diff"] < 1e-9 and chk["n_fit_tag_mismatches"] == 0
    raw = jl(ran, cand["cell"][0]["celltag"])                                                                    # the raw mesh's fits do not carry the tag: the check refuses them
    bad = G.run2_fit_ratio([{**raw, "views": {f: {**v, "shape_input": rec["views"][f]["shape_input"]} for f, v in raw["views"].items()}}], vol)
    assert not bad["ok"] and bad["n_fit_tag_mismatches"] == 9


@pytest.fixture(scope="module")
def inv(tmp_path_factory):
    """One view of three has a mesh of its own and its corrected shape is declared not valid (the second call of build_candidate): that view must get E0 only.  SAM x FIT only (`truefit=False`); every
    truth entry point is replaced by a function that fails the test."""
    root = tmp_path_factory.mktemp("inv")
    mk = TK.make_mirror(root)
    p = mk["sc"]["sam"] / f"sam__{TK.SCENE}__i1__f000008__pm.npz"
    z = dict(np.load(p))
    z["verts"] = (z["verts"].astype(np.float64) * 1.0003).astype(np.float32)
    np.savez(p, **z)
    specs = root / "specs.json"
    specs.write_text(json.dumps(FAST))
    cells = [c for c in RUN.t0_cells(K.read_cells(mk["cells"], mk["mirror"])) if c["masks"] == "sam" and c["sensor"] == "ip"]
    out = root / "out"
    seen = {"n": 0, "keys": [], "e0": [], "fit": []}
    o_e0, o_fit, real = FIT.fit_e0, FIT.fit_r, FR.build_candidate
    with pytest.MonkeyPatch.context() as mp:
        def boom(*a, **k):
            raise AssertionError("a truth entry point was called on the SAM x FIT only path")
        mp.setattr(D, "true_shape", boom)
        mp.setattr(D, "registration", boom)
        mp.setattr(K, "truth_dir", boom)
        mp.setattr(K, "registered", boom)

        def bc(FIT_, ms, si):
            seen["n"] += 1
            r = real(FIT_, ms, si)
            if seen["n"] == 2:
                r = {"shape": None, "valid": False, "record": dict(r["record"], valid=False, ratio=0.2, reason="library volume over solid volume 0.2000 outside [0.95, 1.05]")}
            return r

        def e0(shape, start, scan, *a, **k):
            seen["e0"].append(is_raw(shape))
            return o_e0(shape, start, scan, *a, **k)

        def fit(shape, start, scan, **k):
            seen["fit"].append(k["mode"])
            return o_fit(shape, start, scan, **k)
        mp.setattr(FR, "build_candidate", bc)
        mp.setattr(FIT, "fit_e0", e0)
        mp.setattr(FIT, "fit_r", fit)
        msg = FR.work_group(payload(mk, out, cells, specs, truefit=False, shape_input=SHAPE_INPUT))
    rec = json.loads((out / "cells" / cells[0]["celltag"] / f"{TK.SCENE}.json").read_text())
    return {"mk": mk, "out": out, "cells": cells, "rec": rec, "seen": seen, "msg": msg, "specs": specs}


def test_a_view_that_is_not_valid_is_not_fitted_and_is_counted(inv):
    rec = inv["rec"]
    ids = sorted(rec["views"])
    bad = rec["views"][ids[1]]
    assert (rec["n_usable"], rec["n_valid"], rec["n_invalid"]) == (3, 2, 1)
    assert set(bad) == {"E0", "shape_input", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml"}                    # E0 on the raw mesh is kept; no E0i, R7 or R8
    assert bad["shape_input"]["valid"] is False and bad["shape_input"]["ratio"] == 0.2 and "outside [0.95, 1.05]" in bad["shape_input"]["reason"] and bad["E0"]["shape_input"] == "raw"
    for f in (ids[0], ids[2]):
        assert all(k in rec["views"][f] for k in ("E0", "E0i", "R7", "R8")) and rec["views"][f]["shape_input"]["valid"] is True
    assert inv["seen"]["fit"] == ["r1", "r2", "r1", "r2"] and inv["seen"]["e0"].count(True) == 3 and inv["seen"]["e0"].count(False) == 2        # fits for the two valid views only; E0 on the raw mesh for all three
    assert "usable 3 valid 2" in inv["msg"]


def test_the_sam_x_fit_only_mode_opens_no_truth_file(inv):
    rec = inv["rec"]
    assert "truefit" not in rec and "leak_oracle" not in rec and rec["truefit_run"] is False and "registration" not in rec         # no TRUE x FIT, no oracle scope: nothing of the truth set was entered
    r = rec["leak_inputs"]
    assert r["masks"] == "sam" and r["violations"] == 0 and not [f for f in r["files_read"] if "/gt/" in f or f.endswith("gt.json")]
    assert not (inv["out"] / "_errors").exists()


def test_the_gates_and_the_rows_on_cells_with_an_invalid_view(inv):
    from eval import s3f_gates2b as G
    rec = inv["rec"]
    s3e = pd.DataFrame([{"scene": TK.SCENE, "gt_id": 1, "item_id": 1, "category": "apple", "object": "o", "sensor": "ip", "masks": "sam", "rung": "B", "arm": arm, "kind": "S", "volume_ml": v, "true_vol_ml": 1.0, "n_meshes": np.nan, "n_views": np.nan,
                         "frames_used": np.nan, "fallback": np.nan, "note": "", "flagged": False, "gt_convexity": 0.9, "v_stock": 250.0, "v_carve": rec["identities"]["v_carve"], "v_plane": 240.0, "v_env": 300.0,
                         "hidden_ml": rec["identities"]["hidden_ml"], "celltag": inv["cells"][0]["celltag"]}
                        for arm, v in (("stock|stock", 250.0), ("plane|stock", 240.0), ("S_ext", float(np.median([v["s_ext_ml"] for v in rec["views"].values()]))), ("f", rec["f"]["f_ml"]))])
    g = RW.gates(inv["out"], inv["cells"], s3e, run2=True)
    assert g["i1_e0_max_rel"] <= 1e-8 and g["i1_mode"].startswith("relative") and g["few_meshes"] and "2" in g["few_meshes"][0]            # S_ext counts all three views; the cell keeps 2 valid views: fewer than 3
    old = RW.gates(inv["out"], inv["cells"], s3e)                                                              # run 1's gate on the same cells: E0 over the views that have an E0i fit (two): another median
    assert old["i1_e0_max_abs_ml"] > 0 and old["i1_mode"].startswith("absolute")
    rows, _, _ = RW.build_rows(inv["out"], s3e, inv["cells"], None, "none")
    arms = set(rows["arm"])
    assert "E0|v_ext|MED" in arms and not any(a.startswith(("R7|", "R8|", "E0i|")) for a in arms)              # E0 is a read-out over all three views; two valid views give no fitted aggregate
    e0 = rows[rows["arm"] == "E0|v_ext|MED"].iloc[0]
    assert e0["n_meshes"] == 3 and e0["volume_ml"] == pytest.approx(float(s3e[s3e["arm"] == "S_ext"].iloc[0]["volume_ml"]), rel=1e-8)
    v = G.run2_validity([rec], G.view_rows([rec], FR.load_shape_input(SHAPE_INPUT), {TK.SCENE: "apple"}), ("E0i", "R7", "R8"))
    assert v["n_invalid"] == 1 and v["n_views"] == 3 and v["invalid_views"][0]["category"] == "apple" and v["invalid_views"][0]["scene"] == TK.SCENE and v["cells_below_3_valid"] and not v["ok"]
    assert G.run2_completeness([rec], ("E0i", "R7", "R8"), 1)["ok"] and G.run2_completeness([rec], ("E0i", "R7", "R8"), 1)["views_invalid"] == 1


# ------------------------------------------------------------------------------------------------------------------------------ the refusal of a folder that holds the cells of another run
def test_a_folder_with_a_cell_of_another_run_is_refused(ran, tmp_path):
    si = FR.load_shape_input(SHAPE_INPUT)
    raw_cell = next((ran["out"] / "cells").glob("*/*.json"))
    FR.check_cell_tags([raw_cell], None)                                                                       # a raw-mesh cell in a raw-mesh run: fine
    with pytest.raises(RuntimeError, match="do not carry the shape-input tag"):
        FR.check_cell_tags([raw_cell], si)                                                                     # run 2 pointed at a raw-mesh folder
    old = tmp_path / "old.json"                                                                                # a cell of run 1: no shape_input at all
    r = json.loads(raw_cell.read_text())
    r.pop("shape_input")
    old.write_text(json.dumps(r))
    for s in (si, None):
        with pytest.raises(RuntimeError):
            FR.check_cell_tags([old], s)
    other = tmp_path / "other.json"                                                                            # the right tag but another file's sha256
    r["shape_input"] = dict(FR.shape_record(si), sha256="0" * 64)
    other.write_text(json.dumps(r))
    with pytest.raises(RuntimeError):
        FR.check_cell_tags([other], si)
    junk = tmp_path / "junk.json"
    junk.write_text("not json")
    with pytest.raises(RuntimeError):
        FR.check_cell_tags([junk], si)
    mine = tmp_path / "mine.json"
    r["shape_input"] = FR.shape_record(si)
    mine.write_text(json.dumps(r))
    FR.check_cell_tags([mine], si)
    FR.check_cell_tags([], si)


def test_work_group_and_the_command_refuse_a_folder_of_run_1_before_anything_is_written(ran, tmp_path):
    out = tmp_path / "run1_like"
    (out / "cells").mkdir(parents=True)
    for p in (ran["out"] / "cells").glob("*/*.json"):                                                          # run 1's cells (raw mesh): copy of the raw run of the fixture
        (out / "cells" / p.parent.name).mkdir(exist_ok=True)
        r = json.loads(p.read_text())
        r.pop("shape_input")                                                                                   # as run 1 wrote them: without a tag
        (out / "cells" / p.parent.name / p.name).write_text(json.dumps(r))
    before = sorted(str(p) for p in out.rglob("*"))
    cells = [c for c in ran["cells"] if (out / "cells" / c["celltag"] / f"{TK.SCENE}.json").exists()]
    with pytest.raises(RuntimeError, match="refusing to run"):
        FR.work_group(payload(ran["mk"], out, cells, ran["specs"], truefit=False, shape_input=SHAPE_INPUT))
    with pytest.raises(RuntimeError, match="refusing to run"):
        FR.work_group(payload(ran["mk"], out, cells, ran["specs"], truefit=False))                              # the raw-mesh behaviour refuses untagged cells too
    argv = ["run", "--cells", str(ran["mk"]["cells"]), "--root", str(ran["mk"]["mirror"]), "--out", str(out), "--specs", str(ran["specs"]), "--workers", "1", "--no-truefit", "--shape-input", str(SHAPE_INPUT)]
    with pytest.raises(RuntimeError, match="refusing to run"):
        FR.main(argv)
    with pytest.raises(RuntimeError, match="refusing to run"):
        FR.main(argv[:-2] + ["--raw-mesh"])
    assert sorted(str(p) for p in out.rglob("*")) == before                                                    # nothing was written, nothing was skipped as finished: the run-1 cells are untouched


def test_the_command_runs_one_cell_with_the_corrected_input_and_the_old_behaviour_is_the_explicit_switch(ran, tmp_path):
    argv = ["run", "--cells", str(ran["mk"]["cells"]), "--root", str(ran["mk"]["mirror"]), "--specs", str(ran["specs"]), "--workers", "1", "--no-truefit", "--only", "EASY_T0_ip_B_sam_stock"]
    new = tmp_path / "new"
    assert FR.main(argv + ["--out", str(new), "--shape-input", str(SHAPE_INPUT)]) == 0
    used = json.loads((new / "shape_input_used.json").read_text())
    assert used["record"]["tag"] == "single-wall-solid-auto-v1" and used["file"]["sha256"] == hashlib.sha256(SHAPE_INPUT.read_bytes()).hexdigest() and (new / "fit_specs_used.json").exists()
    rec = json.loads((new / "cells" / "EASY_T0_ip_B_sam_stock" / f"{TK.SCENE}.json").read_text())
    assert rec["shape_input"]["tag"] == "single-wall-solid-auto-v1" and "truefit" not in rec and rec["n_valid"] == 3
    again = FR.main(argv + ["--out", str(new), "--shape-input", str(SHAPE_INPUT)])                              # the same command again: the finished cell is skipped (it carries the tag)
    assert again == 0
    old = tmp_path / "old"
    assert FR.main(argv + ["--out", str(old), "--raw-mesh"]) == 0                                              # the explicit switch: the raw mesh to every fit
    rr = json.loads((old / "cells" / "EASY_T0_ip_B_sam_stock" / f"{TK.SCENE}.json").read_text())
    assert rr["shape_input"] == {"tag": "raw", "sha256": None, "module_sha256": None} and json.loads((old / "shape_input_used.json").read_text()) == {"record": rr["shape_input"], "file": None}
    with pytest.raises(RuntimeError, match="refusing to run"):
        FR.main(argv + ["--out", str(old), "--shape-input", str(SHAPE_INPUT)])                                  # a folder is one shape input's: the raw-mesh cells are refused by the corrected run
    strip_e = lambda r: {f: strip(v["E0"]) for f, v in r["views"].items()}                                       # noqa: E731
    assert strip_e(rec) == strip_e(rr)                                                                         # E0 is the same either way


# ------------------------------------------------------------------------------------------------------------------------------ gates and rows: hand-made records
def test_the_fitted_aggregates_leave_out_the_invalid_views_and_the_e0_row_does_not():
    rec = TK.hand_cell(5, bad=(1,))
    assert RW.usable_views(rec, "R7") == ["000000", "000004", "000006", "000008"] and RW.e0_views(rec) == ["000000", "000002", "000004", "000006", "000008"]
    e = RW.effective(rec, "R7", "V_mesh", "none", None)
    assert list(e["ids"]) == ["000000", "000004", "000006", "000008"] and len(e["values"]) == 4 and e["n_usable"] == 4
    assert RW.is_candidate_cell(rec) and not RW.is_candidate_cell({"views": {}}) and not RW.is_candidate_cell({"shape_input": {"tag": "raw"}})
    assert RW.NONFIT_VIEW == ("E0", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml", "shape_input")


def test_identity_i1_of_run_2_is_relative_and_over_all_views_run_1s_stays_absolute(tmp_path):
    rec = TK.hand_cell(5, bad=(1,))                                                                               # E0 volumes 100 110 120 130 140: the median over all five is 120, over the four valid ones 125
    out, cells = TK.write_cells(tmp_path, rec)
    g = RW.gates(out, cells, TK.s3e_for(rec, 120.0), run2=True)
    assert g["i1_e0_max_rel"] == 0.0 and g["i1_e0_max_abs_ml"] == 0.0 and g["ok"] is True and g["few_meshes"] == [] and g["usable"]["EASY_T0_ip_B_sam_stock/s998000"] == 4      # four valid views
    assert g["i1_mode"] == "relative 1e-06" and RW.TOL_E0_REL == 1e-6 and RW.TOL_E0 == 1e-6
    off = RW.gates(out, cells, TK.s3e_for(rec, 125.0), run2=True)                                                 # the median of the VALID views is not S_ext: the gate must see it
    assert off["i1_e0_max_abs_ml"] == pytest.approx(5.0) and off["i1_e0_max_rel"] == pytest.approx(5.0 / 125.0) and off["ok"] is False
    big = TK.hand_cell(5)
    for v in big["views"].values():
        v["E0"]["info"]["v_ext_ml"] *= 1e3                                                                      # volumes 1e5 .. 1.4e5 mL: 5e-7 relative is 0.06 mL
    out2, cells2 = TK.write_cells(tmp_path / "b", big)
    pub = 120.0e3 * (1 + 5e-7)
    r2, a2 = RW.gates(out2, cells2, TK.s3e_for(big, pub), run2=True), RW.gates(out2, cells2, TK.s3e_for(big, pub))
    assert r2["i1_e0_max_rel"] == pytest.approx(5e-7, rel=1e-3) and r2["ok"] is True                           # run 2: a relative 5e-7 passes (4.84e-07 was run 1's worst)
    assert a2["i1_e0_max_abs_ml"] > 1e-6 and a2["ok"] is False and a2["i1_mode"].startswith("absolute")        # run 1's rule on the same cell: the absolute 1e-6 mL fails, as in the record of run 1
    over = RW.gates(out2, cells2, TK.s3e_for(big, 120.0e3 * (1 + 2e-6)), run2=True)
    assert over["i1_e0_max_rel"] > 1e-6 and over["ok"] is False
    few = TK.hand_cell(5, bad=(0, 1, 2))                                                                           # two valid views are not enough
    out3, cells3 = TK.write_cells(tmp_path / "c", few)
    assert RW.gates(out3, cells3, TK.s3e_for(few, 120.0), run2=True)["few_meshes"] and not RW.gates(out3, cells3, TK.s3e_for(few, 120.0), run2=True)["ok"]
    assert RW.gates(out3, cells3, TK.s3e_for(few, 120.0))["few_meshes"] == []                                     # run 1's count is the usable (E0) views, n_usable 5: unchanged


# ------------------------------------------------------------------------------------------------------------------------------ the gates of run 2 as a command, on the synthetic cell of the corrected shape input
def test_the_run2_command_on_the_synthetic_cell_and_its_stop_codes(cand, ran, tmp_path):
    from eval import s3f_gates2b as G
    cell, mk = cand["cell"][0], ran["mk"]
    out = tmp_path / "fits_run2"                                                                                 # the cell of the `cand` run as a SAM x FIT only run leaves it: without TRUE x FIT (run 2 does not re-run it)
    p = out / "cells" / cell["celltag"] / f"{TK.SCENE}.json"
    p.parent.mkdir(parents=True)
    only = {k: v for k, v in cand["rec"].items() if k not in ("truefit", "registration", "leak_oracle")}
    only["truefit_run"] = False
    p.write_text(json.dumps(only))
    (out / "fit_specs_used.json").write_text(json.dumps(FAST))
    cells_file = tmp_path / "cells.tsv"
    cells_file.write_text("\n".join(ln for ln in mk["cells"].read_text().splitlines() if ln.split("\t")[0] == cell["celltag"]) + "\n")
    rec = only
    s_ext = float(np.median([v["s_ext_ml"] for v in rec["views"].values()]))

    def s3e_csv(name, factor=1.0):
        p = tmp_path / name
        TK.s3e_for(rec, s_ext * factor).to_csv(p, index=False)
        return p
    split = tmp_path / "split.tsv"
    split.write_text("category\tobject\tscene_id\tsplit\napple\tapple_1\t" + TK.SCENE + "\tDEV\npear\tpear_1\ts998999\tTEST\n")
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"ok": True, "expected": 1, "missing": [], "errors": [], "env_gate": {"ok": True, "mode": "gate", "limit_rel": 1e-9, "rel_max_all": 4.5e-10}}))
    submitted = tmp_path / "run2_submitted_fits.json"
    submitted.write_text(json.dumps({"submitted_epoch": cand["t"][0] - 5.0, "kind": "fits", "job": "1"}))

    def run(rows_out, *extra, items=None, sub=submitted, summ=summary):
        argv = ["--run2", "--out", str(out), "--cells", str(cells_file), "--root", str(mk["mirror"]), "--item-rows", str(items or s3e_csv("item_rows.csv")), "--rows-out", str(rows_out), "--workers", "1", "--shape-input", str(SHAPE_INPUT),
                "--run1", str(ran["out"]), "--split", str(split), "--label", "RUN 2 test", *extra]
        if sub is not None:
            argv += ["--submitted", str(sub)]
        if summ is not None:
            argv += ["--gate-summary", str(summ)]
        return G.main(argv)
    rows1 = tmp_path / "rows1"
    assert run(rows1) == 0
    assert (rows1 / "fit_gates_run2.json").exists() and not (rows1 / "fit_gates.json").exists()                 # the record of run 2 has its own name: run 1's fit_gates.json / fit_gates_run1.json are never the target
    g = json.loads((rows1 / "fit_gates_run2.json").read_text())
    x = g["run2"]
    assert g["ok_base"] and g["ok_all"] and not x["stop"]["triggered"] and g["label"] == "RUN 2 test" and x["label"] == "RUN 2 test" and "stage2b_extra" not in g
    assert x["ratio"]["gate_a_ok"] and x["ratio"]["gate_b_ok"] and x["validity"]["ok"] and x["gate_c"]["ok"] and x["freshness"]["ok"] and x["environment_gate"]["ok"] and x["fit_ratio"]["ok"] and x["completeness"]["ok"]
    assert 0.99 <= x["ratio"]["per_mesh"]["ratio"]["median"] <= 1.01 and x["ratio"]["pooled"]["in_band"]["share"] == 1.0 and x["validity"]["n_invalid"] == 0 and x["validity"]["n_views"] == 3
    assert x["freshness"]["n_tagged"] == 1 and x["freshness"]["n_written_after_submission"] == 1 and x["freshness"]["oldest_margin_s"] > 0 and x["cells"]["foreign_files"] == []
    assert x["fit_ratio"]["n_fits"] == 9 and x["completeness"]["fits_ok"] == 9 and x["completeness"]["views_valid"] == 3
    ro = x["readouts"]["run2_over_run1_per_cell"]["R7"]
    assert ro["V_mesh"]["n"] == 1 and ro["placed_solid"]["n"] == 1 and "do_no_harm_rate" in x["readouts"] and x["readouts"]["do_no_harm_rate"]["R7"]["run1"]["n"] == 3 and x["readouts"]["do_no_harm_rate"]["R7"]["run2"]["n"] == 3
    assert x["readouts"]["e0i_extent_step_on_the_corrected_shape_against_e0"]["relative_difference_of_s_ext"]["n"] == 3
    # (c) is RELATIVE: S_ext of the earlier track off by 5e-7 of its value (4.84e-07 was run 1's worst) is 1e-4 mL here, far above run 1's absolute 1e-6 mL, and passes; 2e-6 does not
    rows2 = tmp_path / "rows2"
    assert run(rows2, items=s3e_csv("item_rows_b.csv", 1 + 5e-7)) == 0
    g2 = json.loads((rows2 / "fit_gates_run2.json").read_text())
    assert g2["run2"]["gate_c"]["ok"] and g2["i1_e0_max_abs_ml"] > 1e-6 and g2["run2"]["gate_c"]["i1_e0_max_rel"] < 1e-6 and g2["ok_all"]
    rows3 = tmp_path / "rows3"
    assert run(rows3, items=s3e_csv("item_rows_c.csv", 1 + 2e-6)) == 6
    g3 = json.loads((rows3 / "fit_gates_run2.json").read_text())
    assert not g3["run2"]["gate_c"]["ok"] and g3["run2"]["stop"]["triggered"] and any("gate (c)" in r for r in g3["run2"]["stop"]["reasons"]) and not g3["ok_all"]       # the record is written before the exit code 6
    # (d): a submission after the cell files were written, no submission time at all, no tag
    late = tmp_path / "late.json"
    late.write_text(json.dumps({"submitted_epoch": cand["t"][1] + 100.0}))
    rows4 = tmp_path / "rows4"
    assert run(rows4, sub=late) == 6 and not json.loads((rows4 / "fit_gates_run2.json").read_text())["run2"]["freshness"]["ok"]
    assert run(tmp_path / "rows5", sub=None) == 6
    # (e): no summary of the gate array of run 2
    rows6 = tmp_path / "rows6"
    assert run(rows6, summ=None) == 6
    g6 = json.loads((rows6 / "fit_gates_run2.json").read_text())["run2"]
    assert not g6["environment_gate"]["ok"] and any("gate (e)" in r for r in g6["stop"]["reasons"])
    # a cell that holds a TRUE x FIT (run 2 does not re-run it) closes the gate: the completeness
    p.write_text(json.dumps(cand["rec"]))
    rows8 = tmp_path / "rows8"
    assert run(rows8) == 6 and not json.loads((rows8 / "fit_gates_run2.json").read_text())["run2"]["completeness"]["ok"]
    p.write_text(json.dumps(only))
    # a foreign cell file in the folder and a cell file of another run
    (out / "cells" / "EASY_T0_ip_B_gt_stock").mkdir(exist_ok=True)
    (out / "cells" / "EASY_T0_ip_B_gt_stock" / f"{TK.SCENE}.json").write_text(json.dumps({"celltag": "x"}))
    try:
        rows7 = tmp_path / "rows7"
        assert run(rows7) == 6 and json.loads((rows7 / "fit_gates_run2.json").read_text())["run2"]["cells"]["foreign_files"]
    finally:
        (out / "cells" / "EASY_T0_ip_B_gt_stock" / f"{TK.SCENE}.json").unlink()
    assert not (rows1 / "fit_gates.json").exists() and not (tmp_path / "rows2" / "fit_gates.json").exists()
