"""End-to-end test of eval.s3dfit_ceil_run (docs/S3D_FIT.md 0.12) on the synthetic scene of tests/s3deasy_synth.py (a sphere of known size resting on a plane; a toy carve capture whose survivors contain the whole sphere):
the alignment of the SAM 3D meshes, the compositions of the true shape and of the aligned meshes, the identities, the extent diagnostics, the leak receipts, the DEV-only gate and the resume."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3dfit_ceil_run as R  # noqa: E402
from eval import s3dfit_leak as L  # noqa: E402

V_TRUE = SY.V_SPHERE(SY.R_TRUE)
H_CUT = 2 * SY.R_TRUE - 30 * 0.002                                             # the toy capture has 30 layers of 2 mm: the sphere above 60 mm is outside the capture
V_CAPPED = V_TRUE - np.pi * H_CUT ** 2 * (3 * SY.R_TRUE - H_CUT) / 3 * 1e6      # the sphere below that height (the spherical cap above is cut off)
TAGS = {"EASY_T0_ip_B_sam_stock": ("ip", "B", "sam"), "EASY_T0_v3b_B_sam_stock": ("v3b", "B", "sam"), "EASY_T0_ip_B_gt_stock": ("ip", "B", "gt"), "EASY_T0_ip_NP_gt_stock": ("ip", "NP", "gt")}


def cells_file(path: Path, scan: Path, split="DEV", scene_dir=None) -> Path:
    lines = [f"{tag}\tEASY\t{scene_dir or scan}\tT0\t{s}\t{r}\t{m}\t-\tstock\t1\t{split}" for tag, (s, r, m) in TAGS.items()]
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    root = tmp_path_factory.mktemp("e2e")
    sc = SY.make_scene(root, picks=range(0, 24, 8))
    for tag in TAGS:
        if tag != sc["celltag"]:
            shutil.copytree(sc["stock"] / "captures" / sc["celltag"], sc["stock"] / "captures" / tag)
    cells = cells_file(root / "cells.tsv", sc["scan"])
    out = root / "out"
    argv = ["ceil", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--sam3d", str(sc["sam"]), "--out", str(out), "--cache", str(root / "solidcache"), "--fast"]
    rc = R.main(argv)
    return {"sc": sc, "out": out, "rc": rc, "argv": argv, "root": root, "cells": cells}


def jl(p: Path) -> dict:
    return json.loads(p.read_text())


def test_the_run_finishes_and_writes_every_output(ran):
    assert ran["rc"] == 0
    out = ran["out"]
    for m in ("gt", "sam"):
        assert (out / "align" / m / "sTEST1.json").exists()
    for tag in TAGS:
        assert (out / "cells" / tag / "sTEST1.json").exists()
    assert not (out / "_errors").exists()


def test_the_oracle_alignment_of_a_sphere_mesh(ran):
    al = jl(ran["out"] / "align" / "sam" / "sTEST1.json")
    assert al["n_views"] == 3 and al["n_aligned"] == 3 and al["true"]["gt_id"] == 1
    assert al["true"]["grid_ml"] == pytest.approx(V_TRUE, rel=2e-4)
    for v in al["views"].values():
        assert v["iou"] > 0.85 and 0.9 < v["vol_ratio"] < 1.1 and v["chamfer_mm"] < 3.0
        assert len(v["starts"]) == 9 and {s["name"] for s in v["starts"]} >= {"e0i", "e0_yaw0_up", "e0_yaw270_down"} and v["mesh_key"]
    assert al["leak"]["violations"] == 0 and L.audit_receipt(al["leak"])["ok"]


def test_the_compositions_of_the_true_shape_and_the_identities(ran):
    for tag in TAGS:
        rec = jl(ran["out"] / "cells" / tag / "sTEST1.json")
        comps = rec["comps"]
        assert comps["identities"]["I1_all_space_diff"] == 0.0 and abs(comps["identities"]["I2_empty_diff"]) < 1e-9
        assert comps["identities"]["I1_tight_all_diff"] == pytest.approx(0.0, abs=1e-9) and comps["identities"]["I2_tight_empty"] == 0.0
        t = comps["TRUE"]
        assert t["V_tight"] == pytest.approx(V_CAPPED, rel=0.03)                               # the survivors contain the sphere below the capture's top layer
        wedge = np.pi * SY.R_TRUE ** 3 / 3 * 1e6                                                # the prism under the sphere, outside it: pi r^3 / 3 = 67 mL; the 4 mm shell round the sphere's surface is not far
        assert 0.3 * wedge < t["X_raw_ml"] < wedge
        assert t["V_close"] == pytest.approx(comps["identities"]["v_carve"] + comps["identities"]["hidden_ml"] - t["X_ml"])
        assert t["V_mesh"] == pytest.approx(V_TRUE, rel=0.03)                                  # the sphere rests on the plane y = 0: all of it is above
        for fid, v in comps["views"].items():
            assert v["7"]["V_tight"] == pytest.approx(V_CAPPED, rel=0.06) and v["7"]["aligned_ml"] == pytest.approx(V_TRUE, rel=0.08) and v["7"]["V_mesh"] == pytest.approx(V_TRUE, rel=0.08)


def test_the_extent_diagnostics_of_a_cell(ran):
    e = jl(ran["out"] / "cells" / "EASY_T0_ip_NP_gt_stock" / "sTEST1.json")["extent"]
    assert e["hM"] == pytest.approx(2 * SY.R_TRUE, rel=0.01) and e["LM"] == pytest.approx(2 * SY.R_TRUE, rel=0.01)       # the true sphere
    assert 0.9 < e["r_h"] <= 1.05 and e["s_ext_cubed"] == pytest.approx(e["s_ext"] ** 3) and 0.0 < e["cover_2mm"] <= 1.0
    assert e["n_cams"] == 24 and e["az_gap_deg"] == pytest.approx(15.0, abs=0.5)               # 24 cameras on a full ring
    assert e["registration"]["frame"].startswith("ground-truth")
    eb = jl(ran["out"] / "cells" / "EASY_T0_ip_B_gt_stock" / "sTEST1.json")["extent"]
    assert eb["registration"]["frame"] == "registered"


def test_every_receipt_is_clean_and_oracle_cells_read_only_the_two_truth_files(ran):
    for tag in TAGS:
        rec = jl(ran["out"] / "cells" / tag / "sTEST1.json")
        assert rec["leak"]["violations"] == 0 and L.audit_receipt(rec["leak"])["ok"] and rec["leak"]["masks"] == "oracle"
        gt_files = [f for f in rec["leak"]["files_read"] if "/gt/" in f or f.endswith("gt.json")]
        assert all(f.endswith("gt/points.npz") or f.endswith("gt.json") for f in gt_files)


def test_a_second_run_skips_everything_and_a_non_dev_or_sealed_cell_stops_the_run(ran, tmp_path):
    before = sorted(str(p) for p in ran["out"].rglob("*.json"))
    assert R.main(ran["argv"]) == 0 and sorted(str(p) for p in ran["out"].rglob("*.json")) == before
    bad = cells_file(tmp_path / "t.tsv", ran["sc"]["scan"], split="TEST")
    with pytest.raises(PermissionError):
        R.main(["ceil", "--cells", str(bad), "--stock", "x", "--views", "x", "--sam3d", "x", "--out", str(tmp_path / "o")])
    sealed = cells_file(tmp_path / "s.tsv", ran["sc"]["scan"], scene_dir="/x/mf3d/gen/scans/s997000")
    with pytest.raises(PermissionError):
        R.main(["ceil", "--cells", str(sealed), "--stock", "x", "--views", "x", "--sam3d", "x", "--out", str(tmp_path / "o")])


def test_the_diag_mode_on_a_capture(ran, tmp_path):
    argv = ["diag", "--cells", str(ran["cells"]), "--stock", str(ran["sc"]["stock"]), "--out", str(tmp_path / "d"), "--only", "EASY_T0_ip_NP_gt_stock"]
    assert R.main(argv) == 0
    rec = jl(tmp_path / "d" / "diag" / "EASY_T0_ip_NP_gt_stock" / "sTEST1.json")
    assert rec["iid"] == 1 and rec["extent"]["s_ext"] > 0 and L.audit_receipt(rec["leak"])["ok"]
    ref = jl(ran["out"] / "cells" / "EASY_T0_ip_NP_gt_stock" / "sTEST1.json")["extent"]
    assert {k: v for k, v in rec["extent"].items() if k != "registration"} == {k: v for k, v in ref.items() if k != "registration"}      # the same diagnostics from either mode


def test_the_midterm_placements_of_every_sensor_are_saved_next_to_the_oracle_placement(ran):
    from eval import s3dfit_data as D
    al = jl(ran["out"] / "align" / "sam" / "sTEST1.json")
    assert set(al["registrations"]) == {"ip", "v3b"}
    sc = ran["sc"]
    cell = D.load_cell(sc["stock"], "EASY_T0_ip_B_sam_stock", "sTEST1", 1)
    Rg, tg, _ = D.registration(sc["scan"], "B", D.run_cloud(cell.dirs["run1"]), cell.run1["n"], cell.run1["d"])
    from eval import s3deasy_fit as F
    cache = D.SolidCache(ran["root"] / "solidcache")
    frames = {f.id: f for f in F.make_frames(D.view_files(sc["views"], "sam", "sTEST1", 1), sc["sam"], cell.run1)}
    with D.solid_cache(cache):
        for fid, v in al["views"].items():
            assert set(v["placements"]) == {"ip", "v3b"} and len(v["c_local"]) == 3
            pl = D.midterm_placement(frames[fid], cell.item, cache)
            p = v["placements"]["ip"]
            assert np.allclose(p["e0"]["A"], Rg @ pl.A_e0, atol=1e-9) and np.allclose(p["e0"]["b"], Rg @ pl.b_e0 + tg, atol=1e-9)           # E0 of the (ip, B) run in the true frame
            assert np.allclose(p["e0i"]["A"], Rg @ pl.A_e0i, atol=1e-9) and np.allclose(p["e0i"]["b"], Rg @ pl.b_e0i + tg, atol=1e-9)
            assert np.linalg.norm(p["up"]) == pytest.approx(1.0) and np.allclose(p["up"], Rg @ (cell.item.n / np.linalg.norm(cell.item.n)))
            assert p["ext_scale_rel"] == pytest.approx(pl.ext_scale_rel) and v["ext_scale_rel"] == pytest.approx(pl.ext_scale_rel)
            assert np.allclose(v["c_local"], pl.ms.centroid)
            Ao, bo = np.array(v["A"]), np.array(v["b"])
            c = np.array(v["c_local"])
            assert np.linalg.norm((Ao @ c + bo) - (np.array(p["e0"]["A"]) @ c + np.array(p["e0"]["b"]))) < 0.05                        # both placements are near the sphere (the same frame)
            F._release(frames[fid])
    gt = jl(ran["out"] / "align" / "gt" / "sTEST1.json")
    assert set(gt["registrations"]) == {"ip"} and all(set(v["placements"]) == {"ip"} for v in gt["views"].values())                       # the group has the ip cells only


def test_the_starts_are_nine_and_eight_when_the_icp_onto_p_failed():
    from eval import s3dfit_data as D
    ms = D.MeshSolid(np.zeros((1, 1, 1), np.float32), np.zeros(3), 1.0, 0.0, np.zeros(3))
    kw = dict(frame="0", ms=ms, mesh=None, conv="R", ext_scale_rel=1.0, A_e0=0.05 * np.eye(3), b_e0=np.zeros(3), A_e0i=0.05 * np.eye(3), b_e0i=np.zeros(3), resid_mm=0.0)
    R_, t_ = np.eye(3), np.zeros(3)
    nine = R.make_starts(D.Placed(**kw, icp_ok=True), np.array([0.0, 1.0, 0.0]), R_, t_)
    assert len(nine) == 9 and nine[-1][0] == "e0i" and [n for n, _, _ in nine[:8]] == [f"e0_yaw{y}_{u}" for u in ("up", "down") for y in (0, 90, 180, 270)]
    eight = R.make_starts(D.Placed(**kw, icp_ok=False), np.array([0.0, 1.0, 0.0]), R_, t_)
    assert len(eight) == 8 and "e0i" not in [n for n, _, _ in eight]
    A_up, A_dn = dict((n, A) for n, A, _ in nine)["e0_yaw0_up"], dict((n, A) for n, A, _ in nine)["e0_yaw0_down"]
    assert np.allclose(A_up, 0.05 * np.eye(3)) and np.allclose(A_dn @ A_dn.T, 0.0025 * np.eye(3)) and np.linalg.det(A_dn) > 0 and (A_dn @ np.array([0, 1.0, 0]))[1] < 0      # upside down: the vertical is reversed, still a rotation


def test_a_failure_of_another_sensors_placement_never_discards_the_alignment(ran, tmp_path, monkeypatch):
    from eval import s3dfit_data as D
    calls, orig = {}, D.midterm_placement

    def flaky(f, item, cache, with_icp=True):
        n = calls.get(f.id, 0)
        calls[f.id] = n + 1
        if n >= 1:                                                                                # the second call of a view is the other sensor's
            raise IndexError("index -1 is out of bounds for axis 0 with size 0")
        return orig(f, item, cache, with_icp)
    monkeypatch.setattr(D, "midterm_placement", flaky)
    out = tmp_path / "o"
    argv = ["ceil", "--cells", str(ran["cells"]), "--stock", str(ran["sc"]["stock"]), "--views", str(ran["sc"]["views"]), "--sam3d", str(ran["sc"]["sam"]), "--out", str(out), "--cache", str(ran["root"] / "solidcache"),
            "--fast", "--only", "EASY_T0_ip_B_sam_stock,EASY_T0_v3b_B_sam_stock"]
    assert R.main(argv) == 0
    al = jl(out / "align" / "sam" / "sTEST1.json")
    assert al["n_aligned"] == 3 and all("iou" in v and "error" in v["placements"]["v3b"] and "e0" in v["placements"]["ip"] for v in al["views"].values())


def test_the_cell_modules_name_no_truth_file_but_the_two():
    """A source scan (the guard sees what Python opens, not what a module could open): the modules of the cell path (geometry, loaders, runner) name no truth file other than `gt/points.npz` and `gt.json`."""
    import re
    root = Path(__file__).resolve().parents[1] / "eval"
    bad = re.compile(r"underside|r1_items|easy_split|easy_objects|stock/cells|arm_volumes|results/voldial|gt/masks|container|instances\.json|dish_pts|gt_dish")
    for name in ("s3dfit_ceil.py", "s3dfit_data.py", "s3dfit_ceil_run.py"):
        text = (root / name).read_text()
        assert not bad.search(text), (name, bad.search(text).group(0))
        assert set(re.findall(r"gt/[\w.]+|gt\.json", text)) <= {"gt/points.npz", "gt.json"}
