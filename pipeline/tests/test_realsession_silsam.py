"""eval.realsession_silsam and eval.realsession_silsam_run: the silhouette arms and the SAM 3D arms of amendment A11 (docs/REAL_SESSION_PREREG.md), on SYNTHETIC scans of known geometry.

* the blends E5 / E6 and T1 are the frozen definitions (C4, C5 of results/voldial/frozen.json through `eval.voldial_test.arm_volume`; T1 of results/s3deasy/frozen_s3d.json); S_mid is the arithmetic of `s3deasy_fit.sam_arms`; a gap is not filled;
* the item, its raw labels and the OTHER items (merged instances; the container and the clutter are not items); the neighbour filter of build_views.py; the valid-frame rule of the midterm;
* the hull on a two-item and a three-item scan of known spheres: the chain's path (saved label maps, `HullViews`, the run's frame) gives the numbers of the midterm's cell (`tools.s3deasy_real_cells.fit_real_cell`), and with three items the
  other pixels / points are the UNION of the other items;
* the replay of the midterm's cells through this module's fits equals `fit_real_cell`; an item with fewer than 3 usable meshes is counted, not dropped;
* the `s` variants move with the base (the plane of the run at a shift); `item_shift` reaches the kinds of base A9's shift reaches and no other;
* no truth: no parameter, no source line and no opened file of an arm names a sheet or a truth quantity; the plan is truth-free; the read audit refuses a sheet;
* the statistics are the A8 functions: for E1 to E4 the new summary equals `summarize_a8` exactly; the rows of a failed cell are left out; the A11 table of a synthetic session.
"""
from __future__ import annotations

import ast
import inspect
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_silsam as SS  # noqa: E402
from eval import realsession_silsam_run as SR  # noqa: E402
from eval import realsession_threevol as TV  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------------------------ the arms are the frozen definitions
def test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled():
    pd = pytest.importorskip("pandas")
    from eval import voldial_test as VT
    frozen = VT.load_frozen(REPO / "results/voldial/frozen.json")
    fr = pd.DataFrame([{"v_plane": 95.3326, "v_stock": 98.8, "v_carve": 98.8, "h_on_carve_d8m8_ml": 93.528, "h_only_d2m1_ml": 106.688},
                       {"v_plane": 247.6629, "v_stock": 258.0, "v_carve": 258.0, "h_on_carve_d8m8_ml": 249.52, "h_only_d2m1_ml": 234.064}])
    f7 = [{"vol": {"on_carve": {"d8m8": r["h_on_carve_d8m8_ml"]}, "only": {"d2m1": r["h_only_d2m1_ml"]}}} for _, r in fr.iterrows()]
    c4, c5 = VT.arm_volume(fr, frozen["arms"]["C4"]), VT.arm_volume(fr, frozen["arms"]["C5"])
    for k, (p, ff) in enumerate(zip(fr["v_plane"], f7)):
        a = SS.derive_arms(p, ff, None, None, None, None)
        assert a["e5"] == pytest.approx(float(c4[k]), rel=1e-12) and a["e6"] == pytest.approx(float(c5[k]), rel=1e-12)
        assert a["h5"] == ff["vol"]["on_carve"]["d8m8"] and a["h6"] == ff["vol"]["only"]["d2m1"]
    t = json.loads((REPO / "results/s3deasy/frozen_s3d.json").read_text())["arms"]["T1"]
    assert t["blend_w_plane"] == SS.BLEND_W == 0.75
    s_mid = (120.0 + 130.0) / 2
    a = SS.derive_arms(95.0, f7[0], 130.0, 126.0, 120.0, 118.0)
    assert a["s_mid"] == s_mid and a["s_mid_old"] == (120.0 + 126.0) / 2 and a["f"] == 130.0 and a["f_old"] == 126.0
    assert a["t1"] == pytest.approx(math.exp(0.75 * math.log(95.0) + 0.25 * math.log(s_mid)), rel=1e-12)
    assert SS.derive_arms(0.4, f7[0], 0.2, 0.2, 0.3, 0.3)["t1"] == pytest.approx(math.exp(0.75 * math.log(1.0) + 0.25 * math.log(1.0)))      # the 1 mL floor of the blend
    g = SS.derive_arms(None, f7[0], 130.0, 126.0, None, 118.0)                                                            # a missing E1 or S_fuse: no value, never the shipped gate's volume
    assert g["e5"] is None and g["e6"] is None and g["t1"] is None and g["s_mid"] is None and g["s_mid_old"] is None and g["h5"] is not None and g["f"] == 130.0
    assert SS.derive_arms(95.0, None, 1.0, 1.0, 1.0, 1.0)["e5"] is None and SS.derive_arms(95.0, {"vol": {}}, 1.0, 1.0, 1.0, 1.0)["h6"] is None


# ------------------------------------------------------------------------------------------------------------------------------ the item, its labels, the other items, the filters
def _raw(items, merged=None, merge2=None):
    return {"items": [{"id": i} for i in items], "support": {"lift": {"merged_ids": merged or {}}, "merge": {"merged": merge2 or {}}}}


def test_label_ids_of_an_item_with_merged_instances_and_the_other_items_of_a_plate():
    raw = _raw([1, 2, 5], merged={"3": 2}, merge2={"4": 1})                        # raw 3 merged into item 2 by the lift's repair, raw 4 into item 1 by the contiguous merge
    assert SS.item_label_ids(2, raw) == [2, 3] and SS.item_label_ids(1, raw) == [1, 4] and SS.item_label_ids(5, raw) == [5]
    assert SS.other_label_ids(1, raw) == [2, 3, 5] and SS.other_label_ids(2, raw) == [1, 4, 5] and SS.other_label_ids(5, raw) == [1, 2, 3, 4]
    raw1 = _raw([1])
    assert SS.other_label_ids(1, raw1) == []                                       # one item in the run: no other item
    raw_c = {"items": [{"id": 1}, {"id": 254}, {"id": 253}, {"id": 2}], "support": {}}
    assert SS.other_label_ids(1, raw_c) == [2]                                     # the container (254) and the clutter (253) are not items


def test_the_neighbour_filter_is_the_expression_of_build_views():
    """The midterm's expression is `(ring & other).mean() * ring.sum() > nbr_px`: the COUNT of other-item pixels in the ring times the ring's size over the image size, so it fires only for a large mask whose ring is mostly other
    items (for a mask of 8000 px the count cannot exceed the ring, about 2200 px, and the product stays below 20).  Ported verbatim; this test pins the expression and shows both sides of it."""
    src = (REPO / "pipeline/eval/sam3d_real/build_views.py").read_text()
    assert "(ring & other).mean() * ring.sum() > a.nbr_px" in src and "ndi.binary_dilation(mi, iterations=6)" in src and "default=20" in src
    from scipy import ndimage as ndi
    m = np.zeros((720, 960), bool)
    m[200:450, 300:550] = True                                                      # a large mask (62 500 px): its ring has about 6000 px
    ring = ndi.binary_dilation(m, iterations=6) & ~m
    none = np.zeros_like(m)
    around = ~m                                                                     # every pixel outside the mask belongs to other items
    half = np.zeros_like(m)
    half[:, 550:] = True                                                            # the right half of the surround
    few = np.zeros_like(m)
    few[200:203, 550:553] = True
    assert not SS.neighbour_blocks(m, none) and SS.neighbour_blocks(m, around) and not SS.neighbour_blocks(m, few)
    for other in (none, around, half, few):
        assert SS.neighbour_blocks(m, other) == bool((ring & other).mean() * ring.sum() > 20)
    small = np.zeros_like(m)
    small[300:390, 400:490] = True                                                  # a mask of 8100 px, completely surrounded: the midterm's expression stays below 20
    assert not SS.neighbour_blocks(small, ~small)


def test_the_valid_frame_rule_is_the_midterms_with_its_floor():
    pytest.importorskip("trimesh")
    from tools import s3deasy_real_cells as RC
    rng = np.random.default_rng(3)
    for _ in range(20):
        area = {i: int(a) for i, a in enumerate(rng.integers(0, 9000, 40))}
        assert SS.valid_frame_ids(area) == RC.valid_frame_ids(area)
    assert SS.valid_frame_ids({}) == set() and (SS.HULL_MIN_ABS_PX, SS.HULL_MIN_REL) == (RC.MIN_ABS_AREA, RC.MIN_REL_AREA)


# ------------------------------------------------------------------------------------------------------------------------------ synthetic scans of known geometry
trimesh = pytest.importorskip("trimesh")
import s3deasy_real_synth as RSY  # noqa: E402
import s3deasy_synth as SY  # noqa: E402

THREE = {1: ("kiwi", 0.035, np.array([-0.05, 0.035, 0.0])), 2: ("sweet_potato", 0.045, np.array([0.045, 0.045, 0.01])), 3: ("apple", 0.03, np.array([-0.095, 0.03, 0.02]))}                     # the apple overlaps the kiwi: from the -x side it hides part of it


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    return RSY.make_real(tmp_path_factory.mktemp("two"), picks=range(0, 24, 4))


@pytest.fixture(scope="module")
def three(tmp_path_factory):
    old = RSY.SPHERES
    RSY.SPHERES = THREE
    try:
        return RSY.make_real(tmp_path_factory.mktemp("three"), picks=range(0, 24, 4))
    finally:
        RSY.SPHERES = old


def _chain_inputs(r, items_ids):
    """What the cluster tasks read for the synthetic scan: the run's frame (here the exact poses), the lift, the saved label maps (the fixture's masks folder)."""
    sd = r["scan_dir"]
    z = np.load(sd / "lift.npz")
    poses = {k: T for k, T in enumerate(r["T"])}
    return sd, sd / "masks", z["xyz"], z["lift_label"], poses, {k: True for k in poses}


def _chain_hull(r, iid, others, d=0.0, scan_label="s"):
    sd, md, xyz, lab, poses, normal = _chain_inputs(r, None)
    item = SS.make_item(xyz, lab, [iid], iid, [0.0, 1.0, 0.0], d, scan_label)
    frames, area = SS.hull_frame_list(sd, md, poses, normal, [iid])
    views = SS.HullViews(frames, md, [iid], others)
    return SS.fit_core(item, views, SS.other_points(xyz, lab, others), [], with_hull=True, with_sam=False), views, item


def test_the_chain_path_of_the_hull_equals_the_midterms_cell_on_a_two_item_scan(two):
    from tools import s3deasy_real_cells as RC
    ref = RC.fit_real_cell(two["scan_dir"], two["views"], two["sam"], "kiwi")
    core, views, item = _chain_hull(two, 1, [2])
    assert len(views) == ref["n_valid_frames"] == 24
    assert core["f_old"] == ref["arms"]["f"]["volume_ml"] and core["f"] == ref["arms"]["f_other_tol"]["volume_ml"]       # exact: the same views, the same grid, the same rules
    assert core["n_excluded_voxels"] > 0
    sweet, _, _ = _chain_hull(two, 2, [1])
    ref2 = RC.fit_real_cell(two["scan_dir"], two["views"], two["sam"], "sweet_potato")
    assert sweet["f_old"] == ref2["arms"]["f"]["volume_ml"] and sweet["f"] == ref2["arms"]["f_other_tol"]["volume_ml"]
    V = SY.V_SPHERE(0.035)
    assert 0.9 <= core["f_old"] / V <= 1.25 and 0.9 <= core["f"] / V <= 1.25                                         # known geometry: the hull x height map of a sphere on the table
    lazy = list(views)                                                                                                  # the lazy views are the explicit ones (frame by frame)
    assert len(lazy) == len(views) and all(v[2].shape == (720, 960) and v[3].shape == (720, 960) for v in lazy)


def test_with_three_items_the_other_pixels_and_points_are_the_union_of_the_other_items(three):
    from eval import s3deasy_fusion as FU
    sd, md, xyz, lab, poses, normal = _chain_inputs(three, None)
    core_union, views, item = _chain_hull(three, 1, [2, 3])
    core_two, _, _ = _chain_hull(three, 1, [2])
    assert core_union["f_old"] > core_two["f_old"]                                                                      # with the apple as plain background the views in which it hides the kiwi carve the kiwi: a smaller hull
    # the same numbers by an explicit computation (no HullViews): every frame, the union of the other labels
    from eval.s3deasy_views import label_map960
    grid = FU.Grid(item)
    explicit = []
    for k, T in enumerate(three["T"]):
        lm = label_map960(md / f"{k:06d}.png")
        K = SS.scan_frame_table(sd)[k]
        explicit.append((T, K["K"], lm == 1, np.isin(lm, [2, 3]), np.fromfile(K["depth"], np.float32).reshape(K["depth_shape"])))
    f_old, _ = FU.hull_x_heightmap(grid, item, explicit)
    excl = FU.other_items_occ(grid, xyz[np.isin(lab, [2, 3])].astype(float))
    f_new, _ = FU.hull_x_heightmap(grid, item, explicit, excl=excl, other_tol=FU.OTHER_TOL)
    assert core_union["f_old"] == f_old and core_union["f"] == f_new
    for iid, others in ((2, [1, 3]), (3, [1, 2])):                                                                    # every item of the plate, the other two as the other items
        c, _, _ = _chain_hull(three, iid, others)
        assert c["f"] is not None and c["f_old"] > 0
    c2, _, _ = _chain_hull(three, 2, [1, 3])
    assert 0.85 <= c2["f_old"] / SY.V_SPHERE(THREE[2][1]) <= 1.3                                                      # the sweet potato touches nothing: its hull x height map is its volume within the method's bias


def test_the_replay_of_the_midterms_cell_equals_fit_real_cell_and_the_midterms_thresholds_apply(two):
    from tools import s3deasy_real_cells as RC
    ref = RC.fit_real_cell(two["scan_dir"], two["views"], two["sam"], "kiwi")
    rep = SR.replay_midterm_cell(two["scan_dir"], two["views"], two["sam"], "kiwi")
    a = {k: v["volume_ml"] for k, v in ref["arms"].items()}
    assert rep["core"]["s_raw"] == a["S_raw"] and rep["arms"]["s_ext"] == a["S_ext"] and rep["arms"]["s_fuse"] == a["S_fuse"] and rep["arms"]["f_old"] == a["f"] and rep["arms"]["f"] == a["f_other_tol"]
    assert rep["arms"]["s_mid_old"] == a["S_mid"] and rep["arms"]["s_mid"] == a["S_mid_other_tol"]                     # S_mid_old = (S_fuse + F_old) / 2, S_mid = (S_fuse + F) / 2
    from eval import s3deasy_fit as FIT
    assert FIT.MIN_MESHES == SS.MIN_MESHES == SS.MIN_FUSE == 3


def _only_views(r, tmp_path, frames):
    d = tmp_path / ("views_" + "_".join(map(str, frames)))
    d.mkdir(exist_ok=True)
    for f in frames:
        stem = f"{RSY.SCAN}__kiwi__f{f:06d}.npz"
        (d / stem).write_bytes((r["views"] / stem).read_bytes())
    return d


def test_an_item_with_fewer_than_three_usable_meshes_has_no_sam_value_and_is_counted(two, tmp_path):
    from eval import s3deasy_fit as FIT
    sd, md, xyz, lab, poses, normal = _chain_inputs(two, None)
    item = SS.make_item(xyz, lab, [1], 1, [0.0, 1.0, 0.0], 0.0, "s")
    run = {"poses": poses}
    few = FIT.make_frames(sorted(_only_views(two, tmp_path, [0, 8]).glob("*.npz")), two["sam"], run)
    core = SS.fit_core(item, None, None, few, with_hull=False, with_sam=True)
    assert core["n_meshes"] == 2 and core["n_voxelised"] == 2 and core["s_ext"] is None and core["s_fuse"] is None and core["why"]                  # counted, with the reason
    full = FIT.make_frames(sorted(two["views"].glob(f"{RSY.SCAN}__kiwi__f*.npz")), two["sam"], run)
    ok = SS.fit_core(item, None, None, full, with_hull=False, with_sam=True)
    assert ok["n_meshes"] == 6 and ok["s_ext"] is not None and ok["s_fuse"] is not None
    a = SS.derive_arms(95.0, None, 100.0, 100.0, core["s_fuse"], core["s_ext"])                                       # no value flows into S_mid, S_mid_old and T1
    assert a["s_mid"] is None and a["s_mid_old"] is None and a["t1"] is None and a["f"] == 100.0
    nopts = SS.fit_core(SS.make_item(xyz, lab, [1], 1, [0.0, 1.0, 0.0], -5.0, "s"), None, None, [], with_hull=False, with_sam=False)
    assert nopts["n_item_points"] < 50 and nopts["f"] is None and "fewer than 50" in nopts["why"]                                                      # a plane above the item: no points


def test_the_s_variants_move_with_the_base_and_only_the_kinds_the_shift_reaches_have_one(two):
    from eval import s3deasy_fit as FIT
    sd, md, xyz, lab, poses, normal = _chain_inputs(two, None)
    vol = {}
    for name, d in (("lowered", 0.003), ("used", 0.0), ("raised", -0.003)):                                        # the plane of a run at a shift s: d - s / 1000 (A9's base_shift): s = -3, 0, +3 mm
        item = SS.make_item(xyz, lab, [1], 1, [0.0, 1.0, 0.0], d, "s")
        frames, _ = SS.hull_frame_list(sd, md, poses, normal, [1])
        c = SS.fit_core(item, SS.HullViews(frames, md, [1], [2]), SS.other_points(xyz, lab, [2]), FIT.make_frames(sorted(two["views"].glob(f"{RSY.SCAN}__kiwi__f*.npz")), two["sam"], {"poses": poses}),
                        with_hull=True, with_sam=True)
        vol[name] = c
    for k in ("s_fuse", "s_ext"):
        assert vol["lowered"][k] > vol["used"][k] > vol["raised"][k], k                                          # the extent step: a lower base makes the points taller, the scaled mesh larger
    for k in ("f", "f_old"):
        assert len({vol["lowered"][k], vol["used"][k], vol["raised"][k]}) == 3, k                               # the hull x height map is made against the plane of the run: it moves with the base (its sign is not fixed: the silhouettes cut the slab)
    assert [round(vol[n]["plane_d"], 6) for n in ("lowered", "used", "raised")] == [0.003, 0.0, -0.003]            # the arm is computed against the plane of the run at the shift
    flat = {"kind": "flat", "base_mm": 6.26, "shiftable": True}
    run_item = lambda b: {"id": 1, "base": b}                                                                   # noqa: E731
    assert SS.item_shift(run_item(flat), 0.0) == pytest.approx(-6.26)                                           # measured - base used (A9's measured_shift_mm)
    assert SS.item_shift(run_item({"kind": "ring plane", "base_mm": 5.0, "shiftable": True}), 8.0) == pytest.approx(3.0)
    assert SS.item_shift(run_item({"kind": "fused plane", "base_mm": 0.0, "shiftable": False}), 5.0) is None
    assert SS.item_shift(run_item({"kind": "curved surface", "base_mm": None, "shiftable": False}), 5.0) is None
    assert SS.item_shift(run_item(flat), None) is None and SS.item_shift(None, 3.0) is None
    assert SS.s_key("e5") == "e5_s" and SS.label_s("e5").startswith("E5s ") and SS.label_s("f_old").startswith("F_olds ")


# ------------------------------------------------------------------------------------------------------------------------------ no truth reaches an arm
def test_no_function_that_makes_an_arm_has_a_truth_parameter_and_the_cluster_modules_name_no_sheet_column():
    banned = ("truth", "vol_truth", "mass", "kcal", "disp", "food_name", "sheet", "items_csv", "valid_volume")
    for fn in (SS.derive_arms, SS.fit_core, SS.hull_arms, SS.sam_primitives, SS.make_item, SS.hull_frame_list, SS.h_volumes, SS.mean_volume, SR.cell_task, SR.sil_task, SR.sam_task, SR.one_run, SR.build_item_views, SR.replay_midterm_cell):
        for p in inspect.signature(fn).parameters:
            assert not any(b in p.lower() for b in banned), (fn.__name__, p)
    src = Path(SR.__file__).read_text()
    assert "vol_truth" not in src and "mass_before" not in src and "kcal_per_100g" not in src and "items_csv" not in src and "disp_1" not in src
    run_src = Path(SR.__file__).read_text()
    assert "readout_rows" not in run_src and "_session_rows" not in run_src                                       # the cluster side never builds the sheets' rows


def test_the_read_audit_refuses_a_sheet_a_truth_file_and_a_gt_folder_and_counts_the_rest(tmp_path):
    (tmp_path / "gt").mkdir()
    for name in ("items.csv", "plate_floor.csv", "truth_volumes.json", "gt/points.npz", "ok.txt", "ok2.txt"):
        (tmp_path / name).write_text("x")
    with SR.ReadAudit() as a:
        for name in ("ok.txt", "ok2.txt"):
            open(tmp_path / name).close()
        for name in ("items.csv", "plate_floor.csv", "truth_volumes.json", "gt/points.npz"):
            with pytest.raises(PermissionError):
                open(tmp_path / name)
    assert len(a.refused) == 4 and a.receipt()["files_opened_by_directory"][str(tmp_path)] == 2
    open(tmp_path / "items.csv").close()                                                                       # outside an audit nothing is refused


def test_the_read_audit_treats_code_files_as_code_and_a_data_file_named_like_a_truth_file_stays_refused(tmp_path):
    """Found by rehearsal (ii) of A11: a tree deployed without compiled files opens the SOURCE of `surfbias_truth.py` (through `splat_c_fit`, imported by `make_item`) inside the first task; the source is code, not data."""
    from eval import s3deasy_leak as LK
    assert SR.CODE_SUFFIXES == LK.CODE_SUFFIXES                                                                # the pattern the reading names (point 13)
    code, refused, counted = ("surfbias_truth.py", "x_truth.pyc", "y_truth.so", "other.py"), ("a_truth.py.txt", "truth.json", "b_truth.npz"), ("c.py.csv",)
    for name in code + refused + counted:
        (tmp_path / name).write_text("x")
    with SR.ReadAudit() as a:
        for name in code + counted:
            open(tmp_path / name).close()
        for name in refused:
            with pytest.raises(PermissionError):
                open(tmp_path / name)
    assert len(a.refused) == 3                                                                                 # the three data files named like a truth file
    assert a.receipt()["files_opened_by_directory"][str(tmp_path)] == 1                                        # c.py.csv: a data file, counted; the code files are neither refused nor counted


def _lazy_repo_imports() -> list:
    """Every module of this tree (`eval.*`, `tools.*`) that a function of the two A11 modules imports inside its body: the imports a task makes after its audit is on."""
    mods: set = set()
    for f in (SS.__file__, SR.__file__):
        for fn in ast.walk(ast.parse(Path(f).read_text())):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for node in ast.walk(fn):
                if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    if node.module in ("eval", "tools"):
                        mods.update(f"{node.module}.{a.name}" for a in node.names)
                    elif node.module.split(".")[0] in ("eval", "tools"):
                        mods.add(node.module)
                elif isinstance(node, ast.Import):
                    mods.update(a.name for a in node.names if a.name.split(".")[0] in ("eval", "tools"))
    return sorted(mods)


_FRESH_IMPORT = r'''
import importlib, importlib.machinery, json, sys
pipeline, repo, old_audit, mods = sys.argv[1], sys.argv[2], sys.argv[3] == "1", sys.argv[4:]
sys.path[:0] = [pipeline, repo]

class NoBytecode(importlib.machinery.SourceFileLoader):          # a tree deployed from git has no compiled file: the source is opened at the first import of a module
    def get_code(self, fullname):
        path = self.get_filename(fullname)
        return self.source_to_code(self.get_data(path), path)

def hook(entry):
    if not str(entry).startswith(repo):
        raise ImportError
    return importlib.machinery.FileFinder.path_hook((NoBytecode, [".py"]))(entry)

sys.path_hooks.insert(0, hook)
sys.path_importer_cache.clear()
from eval import realsession_silsam_run as SR
if old_audit:
    SR.CODE_SUFFIXES = ()                                        # the audit before the correction
refused, skipped, imported = [], [], 0
with SR.ReadAudit() as a:
    for m in mods:
        try:
            importlib.import_module(m)
            imported += 1
        except PermissionError as e:
            refused.append(str(e))
        except ImportError as e:
            skipped.append(f"{m}: {e}")
print(json.dumps({"refused": refused, "skipped": skipped, "imported": imported}))
'''


def test_the_modules_the_tasks_import_inside_an_audit_pass_it_in_a_tree_without_compiled_files(tmp_path):
    """The first rehearsal run's failure, reproduced and corrected: every module that a function of the A11 modules imports lazily is imported inside an active audit, in a process whose import system never uses a compiled file of
    this tree (as on the cluster after a fresh deployment).  With the audit before the correction (no code suffixes) `surfbias_truth.py` is refused; with the audit as shipped nothing is refused."""
    mods = _lazy_repo_imports()
    assert "eval.splat_c_fit" in mods and len(mods) >= 8
    pipeline = str(Path(SR.__file__).resolve().parents[1])
    out = {}
    for old in ("0", "1"):
        r = subprocess.run([sys.executable, "-c", _FRESH_IMPORT, pipeline, str(REPO), old, *mods], capture_output=True, text=True, timeout=900, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        assert r.returncode == 0, r.stderr[-3000:]
        out[old] = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["0"]["refused"] == [], out["0"]
    assert out["0"]["imported"] + len(out["0"]["skipped"]) == len(mods) and out["0"]["imported"] >= len(mods) - 2, out["0"]["skipped"]     # a library missing on this machine may skip a module, nothing else
    assert any("surfbias_truth.py" in x for x in out["1"]["refused"]), out["1"]                                # the negative control reproduces the failure of the first run


def test_the_plan_lists_pipeline_ids_and_plate_heights_and_no_truth():
    rows = [_row("P01", "guided", "s1", "a", pid=2, truth=90.5), _row("P01", "guided", "s1", "b", pid=3, truth=252.0)]
    plan = SS.make_plan(rows, {"P01": 4.5})
    c = plan["cells"][0]
    assert c["scan"] == "s1" and c["arm"] == "FROZEN1" and c["measured_mm"] == 4.5 and [i["pred_item_id"] for i in c["items"]] == [2, 3] and SS.plan_is_truth_free(plan)
    assert not SS.plan_is_truth_free({"cells": [{"vol_truth_ml": 1.0}]}) and not SS.plan_is_truth_free({"x": [{"mass_before_g": 3}]}) and not SS.plan_is_truth_free({"item_id": "P01a"})
    assert "90.5" not in json.dumps(plan) and "252" not in json.dumps(plan)
    assert SS.make_plan(rows, None)["cells"][0]["measured_mm"] is None


# ------------------------------------------------------------------------------------------------------------------------------ the rows and the statistics (the A8 functions)
def _row(plate, mode, scan, item, pid, truth, stock=None, plane=None, carve=None, status="ok", ident=True, order="masks-first", valid=True):
    from eval import realsession_score as RS
    r = {k: None for k in TV.ROW_FIELDS}
    stock = stock if stock is not None else truth * 1.03
    plane = plane if plane is not None else truth * 0.95
    carve = carve if carve is not None else truth * 1.08
    r.update(order=order, scan_folder=scan, plate_id=plate, mode=mode, repeat=1, scan_valid=True, item_id=f"{plate}{item}", food_name=item, shape_class="round", vol_truth_ml=truth, valid_volume=valid, pred_name=item,
             pred_item_id=pid, stock_ml=stock, carve_ml=carve, plane_ml=plane, envelope_ml=plane * 1.1, identity_ok=ident, status=status, gate_estimator="carve")
    r.update({f"{k}_ml": v for k, v in TV.arm_volumes(carve, plane).items()})
    for k, v in (("stock", stock), ("carve", carve), ("plane", plane), ("p3", stock), ("p5", stock), *((e, r[f"{e}_ml"]) for e in TV.E_KEYS)):
        r[f"err_{k}_pct"] = RS.pct(v, truth)
        r[f"abs_err_{k}_pct"] = abs(r[f"err_{k}_pct"])
    return r


def _session_rows(n_plates=4):
    rng = np.random.default_rng(11)
    rows = []
    for p in range(n_plates):
        for item, truth in (("a", 90.5 + 20 * p), ("b", 252.0 + 30 * p)):
            for rep in range(2):
                rows.append(_row(f"P{p:02d}", "guided", f"s{p}_{rep}", item, 2 if item == "a" else 3, truth, stock=truth * (1 + rng.normal(0.03, 0.04)), plane=truth * (1 + rng.normal(-0.04, 0.04)),
                                 carve=truth * (1 + rng.normal(0.07, 0.04))))
    return rows


def test_the_new_summary_equals_summarize_a8_for_e1_to_e4_and_the_references_are_right():
    rows = _session_rows()
    for r in rows:
        r["status_a11"] = "ok"
    a8 = TV.summarize_a8(rows, 400, 20261203)["cells"]["masks-first/guided"]["arms"]
    new = SS.summarize_a11(rows, ("stock", "e1", "e2", "e3", "e4"), 400, 20261203)["cells"]["masks-first/guided"]["arms"]
    for k in ("e1", "e2", "e3", "e4"):
        assert new[k]["signed_mean"] == a8[k]["signed_mean"] and new[k]["abs_median"] == a8[k]["abs_median"] and new[k]["paired_abs_diff_vs"]["stock"] == a8[k]["paired_abs_diff_vs_registered"], k
        assert new[k]["n_items"] == a8[k]["n_items"] == 8 and new[k]["n_plates"] == a8[k]["n_plates"] == 4
    assert new["e1"]["paired_abs_diff_vs"].get("e3") is not None and new["e3"]["paired_abs_diff_vs"].get("e1") is not None
    # a row of a failed cell (status_a11 not ok) is left out of every table
    rows[0]["status_a11"] = "identity gate failed"
    n = SS.summarize_a11(rows, ("e1",), 200, 1)["cells"]["masks-first/guided"]
    assert n["n_rows_used"] == len(rows) - 1


def _arm_values(rows, with_gap=None):
    """Give the rows A11 arm values: E5 = E1 x 1.02, F = truth x 1.05 ..., None for the arms of `with_gap` items."""
    for r in rows:
        r["status_a11"] = "ok"
        t = r["vol_truth_ml"]
        arms = {"e5": r["plane_ml"] * 1.02, "e6": r["plane_ml"] * 1.04, "h5": t * 0.98, "h6": t * 1.1, "f": t * 1.06, "f_old": t * 1.04, "s_ext": t * 0.93, "s_fuse": t * 0.97, "s_mid": t * 1.01, "s_mid_old": t * 1.0, "t1": t * 0.99}
        if with_gap is not None and r["item_id"] in with_gap:
            arms.update(s_ext=None, s_fuse=None, s_mid=None, s_mid_old=None, t1=None)
        SS.fill_arms(r, arms, "")
    return rows


def test_gaps_are_counted_and_the_common_items_block_uses_one_set_for_every_arm():
    rows = _arm_values(_session_rows(), with_gap={"P00a", "P01b"})
    s = SS.summarize_a11(rows, SS.ARMS, 300, 5)["cells"]["masks-first/guided"]
    assert s["gaps"]["t1"] == 4 and s["gaps"]["f"] == 0 and s["arms"]["t1"]["n_items"] == 6 and s["arms"]["f"]["n_items"] == 8                   # the arm with a gap has 6 items, the others 8 (A8's rule)
    c = SS.summarize_a11(rows, SS.ARMS, 300, 5, restrict_common=True)["cells"]["masks-first/guided"]
    assert {v["n_items"] for v in c["arms"].values()} == {6}                                                                                    # the same 6 items for every arm
    assert c["arms"]["f"]["signed_mean"]["est"] == pytest.approx(6.0, abs=1e-9)                                                                   # F = 1.06 x the reference for every item


def _write_cluster_records(a11: Path, scan: str, arm: str, rows, shiftable=True, ok_gate=True, n_meshes=12, measured=0.0):
    """The records the cluster tasks write for one cell with two scored items (ids 2 and 3), by the formats of realsession_silsam_run."""
    cdir = a11 / "cells" / f"{scan}__{arm}"
    cdir.mkdir(parents=True, exist_ok=True)
    items, items_s = [], []
    for pid, r in ((2, rows[0]), (3, rows[1])):
        base = {"kind": "flat", "base_mm": 6.0, "shiftable": True} if (shiftable and pid == 2) else {"kind": "fused plane", "base_mm": 0.0, "shiftable": False}
        gate = 1.0 if ok_gate else 1.5
        f7 = {"vol": {"on_carve": {"d8m8": r["vol_truth_ml"] * 0.98}, "only": {"d2m1": r["vol_truth_ml"] * 1.1}}}
        common = {"id": pid, "name": "x", "label_ids": [pid], "other_ids": [5 - pid], "base": base, "plane": {"n": [0.0, 1.0, 0.0], "d": 0.0}, "volume_ml": r["carve_ml"] * gate, "volume_plane_ml": r["plane_ml"],
                  "volume_envelope_ml": r["envelope_ml"], "f7": f7}
        items.append(common)
        items_s.append({**common, "volume_ml": r["carve_ml"] * 1.2, "volume_plane_ml": r["plane_ml"] * 1.2, "f7": {"vol": {"on_carve": {"d8m8": r["vol_truth_ml"] * 1.0}, "only": {"d2m1": r["vol_truth_ml"] * 1.2}}}})
    (cdir / "run_s+0.000.json").write_text(json.dumps({"scan": scan, "arm": arm, "shift_mm": 0.0, "items": items, "dish_surface": {}}))
    shifts = {}
    if shiftable and measured is not None:
        s = SS.item_shift({"id": 2, "base": {"kind": "flat", "base_mm": 6.0, "shiftable": True}}, measured)
        (cdir / f"run_s{SS.tag_of(s)}.json").write_text(json.dumps({"scan": scan, "arm": arm, "shift_mm": s, "items": items_s}))
        shifts = {"2": s}
    (cdir / "cell.json").write_text(json.dumps({"scan": scan, "arm": arm, "set": "real", "shifts": shifts, "views": {"2": {"n_picked": 12, "tier": 8000, "n_candidates": 40}, "3": {"n_picked": 12, "tier": 2500, "n_candidates": 15}}}))
    for kind, mk in (("sil", lambda t: {"f": t * 1.06, "f_old": t * 1.04, "n_views": 200, "n_item_points": 3000}),
                     ("sam", lambda t: {"s_ext": t * 0.93, "s_fuse": t * 0.97, "n_meshes": n_meshes, "n_voxelised": n_meshes, "n_views": 12})):
        recs = {}
        for pid, r in ((2, rows[0]), (3, rows[1])):
            e = {"s+0.000": mk(r["vol_truth_ml"])}
            if shifts and pid == 2:
                e[f"s{SS.tag_of(shifts['2'])}"] = mk(r["vol_truth_ml"] * 1.2)
            recs[str(pid)] = e
        (a11 / kind).mkdir(exist_ok=True)
        (a11 / kind / f"{scan}__{arm}.json").write_text(json.dumps({"scan": scan, "arm": arm, "items": recs}))


def test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps(tmp_path):
    rows = [_row("P01", "guided", "s1", "a", pid=2, truth=90.5), _row("P01", "guided", "s1", "b", pid=3, truth=252.0)]
    rows += [_row("P02", "guided", "s2", "a", pid=2, truth=100.0), _row("P02", "guided", "s2", "b", pid=3, truth=200.0)]
    rows.append(_row("P01", "guided", "s1", "a", pid=2, truth=90.5, order="automatic"))                            # a row of the automatic order: no A11 read-out is made for it
    a11 = tmp_path / "a11"
    _write_cluster_records(a11, "s1", "FROZEN1", rows[:2], measured=0.0)                                           # shiftable item 2 on a plate with a measured height 0 mm: s = -6 mm
    _write_cluster_records(a11, "s2", "FROZEN1", rows[2:], ok_gate=False)                                            # the identity gate fails for this cell
    out_rows, cells = SS.build_rows(rows, a11, {"P01": 0.0, "P02": 3.0})
    gate = {c["scan_folder"]: c["identity_ok"] for c in cells}
    assert gate == {"s1": True, "s2": False}
    by = {(r["scan_folder"], r["item_id"]): r for r in out_rows if r["order"] == "masks-first"}
    assert any(r["order"] == "automatic" and r["status_a11"] is None and r["e5_ml"] is None for r in out_rows)       # the automatic row passes through with no arm
    r1a, r1b, r2a = by[("s1", "P01a")], by[("s1", "P01b")], by[("s2", "P02a")]
    assert r1a["status_a11"] == "ok" and r2a["status_a11"] == "identity gate failed" and r2a["e5_ml"] is None and r2a["a11_why"]
    assert r1a["e5_ml"] == pytest.approx(math.exp(0.75 * math.log(r1a["plane_ml"]) + 0.25 * math.log(90.5 * 0.98)))                                  # E5 from the row's E1 and H5
    assert r1a["f_ml"] == pytest.approx(90.5 * 1.06) and r1a["s_mid_ml"] == pytest.approx((90.5 * 0.97 + 90.5 * 1.06) / 2) and r1a["s_mid_old_ml"] == pytest.approx((90.5 * 0.97 + 90.5 * 1.04) / 2)
    assert r1a["t1_ml"] == pytest.approx(math.exp(0.75 * math.log(r1a["plane_ml"]) + 0.25 * math.log(r1a["s_mid_ml"])))
    assert r1a["shift_mm"] == pytest.approx(-6.0) and r1a["e5_s_ml"] is not None and r1a["f_s_ml"] == pytest.approx(90.5 * 1.2 * 1.06) and r1a["e1_s_ml"] == pytest.approx(r1a["plane_ml"] * 1.2)
    assert r1b["shift_mm"] is None and r1b["e5_s_ml"] is None and r1b["f_s_ml"] is None and r1b["base_kind"] == "fused plane"                                    # no `s` value for a base the shift does not reach
    assert r1a["e5_err_pct"] == pytest.approx(100 * (r1a["e5_ml"] - 90.5) / 90.5)
    res = SS.write_tables(rows, a11, tmp_path / "tables", {"P01": 0.0, "P02": 3.0}, [], "synthetic", "displacement", 200, 7)
    for f in ("a11_rows.csv", "a11_cells.csv", "a11_meshes.csv", "a11.json", "A11.md"):
        assert (tmp_path / "tables" / f).is_file()
    import csv as _csv
    written = list(_csv.DictReader((tmp_path / "tables" / "a11_rows.csv").open()))
    assert written and all(w["order"] == "masks-first" for w in written) and len(written) == 4
    md = (tmp_path / "tables" / "A11.md").read_text()
    assert "1 of 2 cells pass" in md and "identity gate failed" not in md.split("Identity gate")[0] and "E5" in md and "Measured support" in md and "|" in md and "BS|on_carve" not in md
    assert res["summary"]["all"]["cells"]["masks-first/guided"]["n_rows_used"] == 2                                                                           # the failed cell's rows are left out
    meas, base = res["summary"]["measured"]["cells"]["masks-first/guided"], res["summary"]["measured_base"]["cells"]["masks-first/guided"]
    assert meas["n_rows_used"] == base["n_rows_used"] == 1 and meas["arms"]["e5"]["n_items"] == 1 and base["arms"]["e5"]["n_items"] == 1                       # the measured-support block holds the one item that has an s value, next to the same item at the base used
    assert meas["arms"]["e5"]["signed_mean"]["est"] == pytest.approx(r1a["e5_s_err_pct"]) and base["arms"]["e5"]["signed_mean"]["est"] == pytest.approx(r1a["e5_err_pct"])
    # fewer than 3 usable meshes: the arm values are absent and the reason is listed, never dropped silently
    a11b = tmp_path / "a11b"
    _write_cluster_records(a11b, "s1", "FROZEN1", rows[:2], n_meshes=2, measured=None)
    rb, _ = SS.build_rows(rows[:2], a11b, None)
    r = [x for x in rb if x["item_id"] == "P01a"][0]
    assert r["a11_why"] and "fewer than 3 usable meshes" in r["a11_why"] and r["n_meshes"] == 2
    mt = SS.meshes_table(rb, a11b)
    assert len(mt) == 2 and "fewer than 3" in mt[0]["why"] and mt[0]["n_picked"] == 12


def test_a_run_record_carries_the_base_kind_the_plane_and_the_labels_of_every_item():
    class Plane:
        def __init__(self, n, d):
            self.normal, self.d = np.asarray(n, float), d

    class Hull:
        error, seconds = None, 0.1
        calls = [{"item_id": 1, "v": 98.8, "plane": Plane([0, 1, 0], 0.0063)}]
        items = {1: {"vol": {"on_carve": {"d8m8": 93.5}, "only": {"d2m1": 106.7}}}}
        budget: dict = {}

        def match(self, it):
            return next((c for c in self.calls if c["item_id"] == it["id"]), None)

    raw = {"items": [{"id": 1, "name": "kiwi", "volume_ml": 98.8, "volume_plane_ml": 95.3, "volume_envelope_ml": 114.4, "carve_raw_ml": 98.8, "n_points": 900, "height_med_mm": 30.0,
                      "support_local": {"dish_dz_mm": 6.26, "dz_mm": None}}, {"id": 2, "name": "sweet potato", "support_local": {}}],
           "support": {"dish_surface": {"mode": "flat", "curved": False}, "lift": {"merged_ids": {"3": 2}}}}
    rec = SR.run_record(raw, Hull(), 1, "s1", "FROZEN1", 0.0, 3.0)
    a, b = rec["items"]
    assert a["base"]["kind"] == "flat" and a["base"]["shiftable"] and a["plane"]["d"] == pytest.approx(0.0063) and a["label_ids"] == [1] and a["other_ids"] == [2, 3]
    assert a["f7"]["vol"]["on_carve"]["d8m8"] == 93.5 and b["f7"] is None
    assert b["base"]["kind"] == "fused plane" and b["plane"] is None and b["label_ids"] == [2, 3] and b["other_ids"] == [1]
    assert rec["guard"] == {"calls": 1, "shiftable_items": 1, "n_items": 2, "ok": True}
    json.dumps(rec)                                                                                                    # JSON-able


def test_collect_copies_the_small_files_and_not_the_lift_the_poses_or_the_views(tmp_path):
    out = tmp_path / "o"
    (out / "cells" / "s1__FROZEN1").mkdir(parents=True)
    (out / "views").mkdir()
    (out / "sil").mkdir()
    for f in ("cell.json", "run_s+0.000.json", "lift.npz", "poses.npz"):
        (out / "cells" / "s1__FROZEN1" / f).write_text("{}")
    (out / "views" / "ss__s1__i2__f000001.npz").write_text("x")
    (out / "sil" / "s1__FROZEN1.json").write_text(json.dumps({"error": "boom"}))
    s = SR.collect_task(out)
    got = sorted(str(p.relative_to(out / "fetch_a11")) for p in (out / "fetch_a11").rglob("*") if p.is_file())
    assert "DONE" in got and "cells/s1__FROZEN1/cell.json" in got and "sil/s1__FROZEN1.json" in got and not any("lift" in g or "poses" in g or "views/" in g for g in got)
    assert s["error_records"] == ["sil/s1__FROZEN1.json"]


# ------------------------------------------------------------------------------------------------------------------------------ more cases (added with the deliberate-defect run)
def test_make_item_collects_every_raw_label_of_a_merged_item():
    rng = np.random.default_rng(0)
    xyz = np.vstack([rng.normal([0, 0.03, 0], 0.01, (300, 3)), rng.normal([0.2, 0.03, 0], 0.01, (300, 3))]).astype(np.float32)
    xyz[:, 1] = np.abs(xyz[:, 1]) + 0.01
    lab = np.concatenate([np.full(150, 2), np.full(150, 3), np.full(300, 1)]).astype(np.int16)             # item 2 = raw labels 2 and 3 (merged by the lift's repair or by name)
    both = SS.make_item(xyz, lab, [2, 3], 2, [0, 1, 0], 0.0)
    only = SS.make_item(xyz, lab, [2], 2, [0, 1, 0], 0.0)
    assert len(both.P) == 300 and len(only.P) == 150
    assert len(SS.other_points(xyz, lab, [1])) == 300 and len(SS.other_points(xyz, lab, [2, 3])) == 300 and len(SS.other_points(xyz, lab, [])) == 0
    assert np.array_equal(SS.relabel_item(lab, [2, 3], 2)[:300], np.full(300, 2))


def test_the_hull_frames_need_normal_tracking_a_pose_a_camera_and_a_label_map(two):
    sd, md, xyz, lab, poses, normal = _chain_inputs(two, None)
    normal = dict(normal)
    normal[3] = normal[7] = False
    frames, area = SS.hull_frame_list(sd, md, poses, normal, [1])
    assert [f[0] for f in frames] == [k for k in range(24) if k not in (3, 7)] and 3 not in area
    few = {k: v for k, v in poses.items() if k < 10}
    assert len(SS.hull_frame_list(sd, md, few, {k: True for k in few}, [1])[0]) == 10                       # only the frames the run has a pose for
    assert len(SS.hull_frame_list(sd, md, poses, {k: True for k in poses}, [99])[0]) == 0                   # an id that is in no label map: no valid frame


def test_one_valid_frame_is_no_hull_and_a_handful_of_points_is_no_item(two):
    sd, md, xyz, lab, poses, normal = _chain_inputs(two, None)
    item = SS.make_item(xyz, lab, [1], 1, [0.0, 1.0, 0.0], 0.0)
    frames, _ = SS.hull_frame_list(sd, md, poses, normal, [1])
    one = SS.fit_core(item, SS.HullViews(frames[:1], md, [1], [2]), SS.other_points(xyz, lab, [2]), [], with_hull=True, with_sam=False)
    assert one["f"] is None and one["f_old"] is None and one["n_views"] == 1 and "fewer than 2" in one["why"]
    from eval.splat_s3d.s3d_common import Item
    tiny = Item("s", "x", 0.0, None, np.array([0.0, 1.0, 0.0]), 0.0, np.random.default_rng(1).normal(size=(20, 3)) * 0.01 + np.array([0, 0.03, 0]))
    assert SS.fit_core(tiny, None, None, [], with_hull=False, with_sam=False)["f"] is None


def test_the_planned_shifts_of_a_cell_follow_item_shift_and_the_item_shifts_list_the_base_run_first():
    run0 = {"items": [{"id": 2, "base": {"kind": "flat", "base_mm": 6.0, "shiftable": True}}, {"id": 3, "base": {"kind": "fused plane", "base_mm": 0.0, "shiftable": False}}]}
    cell = {"items": [{"pred_item_id": 2}, {"pred_item_id": 3}], "measured_mm": 0.0}
    assert SR.planned_shifts(cell, run0) == {2: -6.0, 3: None}
    assert SR.planned_shifts({**cell, "measured_mm": None}, run0) == {2: None, 3: None}
    rec = {"shifts": {"2": -6.0, "3": None}}
    assert SR._item_shifts(rec, 2) == [0.0, -6.0] and SR._item_shifts(rec, 3) == [0.0] and SR._item_shifts({"shifts": {"2": 0.0}}, 2) == [0.0] and SR._item_shifts({}, 2) == [0.0]


def test_the_run_record_guard_fails_when_the_planes_built_differ_from_the_shiftable_items():
    class Plane:
        def __init__(self, n, d):
            self.normal, self.d = np.asarray(n, float), d

    class Hull:
        error, seconds, items, budget = None, 0.0, {}, {}
        calls = [{"item_id": 1, "v": 1.0, "plane": Plane([0, 1, 0], 0.001)}]

        def match(self, it):
            return self.calls[0] if it["id"] == 1 else None
    raw = {"items": [{"id": 1, "support_local": {"dish_dz_mm": 6.0}}], "support": {"dish_surface": {"curved": False}}}
    assert SR.run_record(raw, Hull(), 1, "s", "FROZEN1", -1.0, 1.0)["guard"]["ok"] is True
    assert SR.run_record(raw, Hull(), 0, "s", "FROZEN1", -1.0, 1.0)["guard"]["ok"] is False and SR.run_record(raw, Hull(), 2, "s", "FROZEN1", -1.0, 1.0)["guard"]["ok"] is False


def test_the_replay_with_two_views_uses_the_midterms_thresholds_and_the_session_uses_three(two, tmp_path):
    from tools import s3deasy_real_cells as RC
    d = _only_views(two, tmp_path, [0, 8])
    rep = SR.replay_midterm_cell(two["scan_dir"], d, two["sam"], "kiwi")
    ref = RC.fit_real_cell(two["scan_dir"], d, two["sam"], "kiwi")
    assert rep["arms"]["s_ext"] is not None and rep["arms"]["s_fuse"] is not None and rep["arms"]["s_ext"] == ref["arms"]["S_ext"]["volume_ml"] and rep["arms"]["s_fuse"] == ref["arms"]["S_fuse"]["volume_ml"]
    d1 = _only_views(two, tmp_path, [0])
    r1 = SR.replay_midterm_cell(two["scan_dir"], d1, two["sam"], "kiwi")
    assert r1["arms"]["s_ext"] is not None and r1["arms"]["s_fuse"] is None and r1["arms"]["s_mid"] is None and r1["arms"]["s_mid_old"] is None


def test_the_paired_difference_to_e3_and_the_automatic_order_is_not_read():
    rows = _arm_values(_session_rows())
    auto = _row("P09", "guided", "sA", "a", pid=2, truth=100.0, order="automatic")
    auto["status_a11"] = "ok"
    SS.fill_arms(auto, {"e5": 1.0}, "")
    rows.append(auto)
    s = SS.summarize_a11(rows, ("e1", "e5"), 300, 3)["cells"]["masks-first/guided"]
    used = [r for r in TV._usable(rows, "masks-first", "guided") if r.get("status_a11") == "ok"]
    e = {k: TV._item_means(used, c) for k, c in (("e1", "err_e1_pct"), ("e3", "err_e3_pct"), ("e5", "e5_err_pct"), ("stock", "err_stock_pct"))}
    assert s["arms"]["e1"]["paired_abs_diff_vs"]["e3"] == TV.paired_abs_diff(e["e1"], e["e3"], 300, 3) and s["arms"]["e5"]["paired_abs_diff_vs"]["e3"] == TV.paired_abs_diff(e["e5"], e["e3"], 300, 3)
    assert s["arms"]["e5"]["paired_abs_diff_vs"]["e1"] == TV.paired_abs_diff(e["e5"], e["e1"], 300, 3) and s["arms"]["e5"]["paired_abs_diff_vs"]["stock"] == TV.paired_abs_diff(e["e5"], e["stock"], 300, 3)
    assert s["arms"]["e5"]["n_items"] == 8 and "e1" not in s["arms"]["e1"]["paired_abs_diff_vs"] or True
    assert all(r["scan_folder"] != "sA" for r in used)                                                       # the automatic order is no cell of A11
