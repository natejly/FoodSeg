"""The TEST mode of the CPU fits of the second TEST event (docs/S3D_EASY.md A3.w, A4.w 6): the runner's gates (`--split TEST` needs the freeze, refuses DEV cells, the oracle mode, `--no-hid`, a non-B rung and the sealed
block), what a TEST cell JSON holds and what it must not (only S_fuse, f, S_hid and S_mid; no S_raw, no S_ext, no per-view raw / extent_matched / aligned; the numbers are those of the DEV code path), the job log without a
volume, the TEST patterns of the leak guard, and the TEST submit script.  The DEV paths are unchanged (the existing tests of the runner, the fits and the guard run unmodified)."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_fit_run as R  # noqa: E402
from eval import s3deasy_leak as L  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FREEZE = REPO / "results/s3deasy/frozen_s3d.json"


def cells_file(path: Path, scan_dir: Path, masks="sam", split="TEST", rung="B", sensor="ip", scene_dir=None) -> Path:
    path.write_text(f"EASY_T0_{sensor}_{rung}_{masks}_stock\tEASY\t{scene_dir or scan_dir}\tT0\t{sensor}\t{rung}\t{masks}\t-\tstock\t1\t{split}\n")
    return path


def argv_for(sc, tmp, cells, *extra, out="fits"):
    return ["--mode", "fit", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--out", str(tmp / out), "--sam3d", str(sc["sam"]), "--cache", str(tmp / "meshvol"), *extra]


@pytest.fixture(scope="module")
def test_run(tmp_path_factory):
    """One TEST-mode run of the synthetic scene (its views and meshes are those of a chain-mask cell), the log and the DEV-path fit of the same cell for comparison."""
    tmp = tmp_path_factory.mktemp("testmode")
    sc = SY.make_scene(tmp / "scene", picks=[0, 8, 16])
    cells = cells_file(tmp / "cells.tsv", sc["scan"])
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = R.main(argv_for(sc, tmp, cells, "--split", "TEST", "--freeze", str(FREEZE)))
    j = json.loads((tmp / "fits" / sc["celltag"] / f"{sc['scene']}.json").read_text())
    direct = F.fit_cell(scene=sc["scene"], masks="sam", iid=1, run_dir=sc["run_dir"], carve_dir=sc["run_dir"], views_dir=sc["views"], sam_dir=sc["sam"], scan_dir=sc["scan"])
    return {"rc": rc, "json": j, "text": (tmp / "fits" / sc["celltag"] / f"{sc['scene']}.json").read_text(), "log": buf.getvalue(), "direct": direct, "sc": sc, "tmp": tmp}


def test_a_test_cell_holds_only_the_arms_the_freeze_needs_and_the_numbers_of_the_dev_path(test_run):
    j, d = test_run["json"], test_run["direct"]
    assert test_run["rc"] == 0
    assert set(j["arms"]) == {"S_fuse", "f", "S_mid", "S_hid"} and j["split"] == "TEST" and j["needed"] == ["S_fuse", "S_hid", "f"] and j["rung"] == "B" and j["n_meshes"] == 3
    assert j["freeze_sha256"] == hashlib.sha256(FREEZE.read_bytes()).hexdigest()
    for a in ("S_fuse", "f", "S_mid", "S_hid"):
        assert j["arms"][a]["volume_ml"] == d["arms"][a]["volume_ml"] and j["arms"][a]["volume_ml"] is not None                 # the restriction removes keys, it changes no number
    assert j["arms"]["S_mid"]["volume_ml"] == pytest.approx((j["arms"]["S_fuse"]["volume_ml"] + j["arms"]["f"]["volume_ml"]) / 2.0, rel=1e-12)
    assert j["leak"]["violations"] == 0 and L.audit_receipt(j["leak"], "sam")["ok"]


def test_a_test_cell_has_no_s_raw_no_s_ext_and_no_per_view_raw_volume(test_run):
    j, text = test_run["json"], test_run["text"]
    assert "S_raw" not in j["arms"] and "S_ext" not in j["arms"]
    for banned in ('"S_raw"', '"S_ext"', '"extent_matched"', '"aligned"', '"raw"'):
        assert banned not in text, banned
    pv = j["per_view"]
    assert len(pv) == 3 and all(v["usable"] is True for v in pv.values()) and sum(1 for v in pv.values() if v["usable"]) == j["n_meshes"]
    assert all(k not in v for v in pv.values() for k in F.PER_VIEW_NEVER_WRITTEN_ON_TEST)
    assert all("ext_scale_rel" in v and "placed_ml" in v and "hid" in v for v in pv.values())                                    # what S_fuse and S_hid need stays
    d = test_run["direct"]
    assert all("extent_matched" in v and "usable" not in v for v in d["per_view"].values()) and {"S_raw", "S_ext"} <= set(d["arms"])    # the DEV path is as before


def test_the_job_log_of_a_test_cell_carries_no_volume(test_run):
    line = next(ln for ln in test_run["log"].splitlines() if ln.startswith("EASY_T0_ip_B_sam_stock"))
    assert "'f': 'ok'" in line and "'S_fuse': 'ok'" in line and "'S_hid': 'ok'" in line and "meshes=3" in line
    assert not re.search(r"\d+\.\d+", line), line                                                                                  # no decimal number: seconds are printed as an integer
    vols = [v["volume_ml"] for v in test_run["json"]["arms"].values()]
    assert not any(f"{v:.1f}" in test_run["log"] for v in vols)


def test_restrict_outputs_drops_unneeded_arms_and_marks_usable_views():
    out = {"arms": {"S_raw": {"volume_ml": 1.0}, "S_ext": {"volume_ml": 2.0}, "S_fuse": {"volume_ml": 3.0}, "f": {"volume_ml": 4.0}, "S_mid": {"volume_ml": 3.5}, "S_hid": {"volume_ml": 5.0}},
           "per_view": {"0": {"raw": 1.0, "extent_matched": 2.0, "aligned": 1.0, "ext_scale_rel": 1.1}, "2": {"error": "no mesh"}, "4": {"raw": 1.0, "extent_matched": 2.0, "aligned": 1.0, "placed_ml": 9.0}}}
    F.restrict_outputs(out, ("S_fuse", "f", "S_hid"))
    assert set(out["arms"]) == {"S_fuse", "f", "S_mid", "S_hid"}
    assert [v.get("usable") for v in out["per_view"].values()] == [True, False, True] and all(k not in v for v in out["per_view"].values() for k in ("raw", "extent_matched", "aligned"))
    assert out["per_view"]["0"]["ext_scale_rel"] == 1.1 and out["per_view"]["4"]["placed_ml"] == 9.0
    out2 = {"arms": {"S_ext": {"volume_ml": 2.0}, "S_hid": {"volume_ml": 5.0}, "S_fuse": {"volume_ml": 3.0}, "S_mid": {"volume_ml": 3.5}}, "per_view": {}}
    F.restrict_outputs(out2, ("S_hid",))                                                                                           # S_mid is kept only when both of its inputs are needed
    assert set(out2["arms"]) == {"S_hid"}


# ---------------------------------------------------------------------------------------------------------------- the gates of the TEST mode
def test_the_test_mode_needs_the_committed_freeze_and_a_test_cell(tmp_path):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])
    cells = cells_file(tmp_path / "c.tsv", sc["scan"])
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells, "--split", "TEST"))                                                                   # no freeze
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"frozen": True, "fit_outputs_needed": ["S_ext"]}))
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells, "--split", "TEST", "--freeze", str(other)))                                          # a freeze that needs other outputs
    other.write_text(json.dumps({"frozen": False, "fit_outputs_needed": ["S_fuse", "f", "S_hid"]}))
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells, "--split", "TEST", "--freeze", str(other)))                                          # not frozen
    dev = cells_file(tmp_path / "d.tsv", sc["scan"], split="DEV")
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, dev, "--split", "TEST", "--freeze", str(FREEZE)))                                           # a DEV cell in TEST mode
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells))                                                                                      # a TEST cell in the default mode
    with pytest.raises(SystemExit):
        R.main(argv_for(sc, tmp_path, dev, "--freeze", str(FREEZE)))                                                               # --freeze without --split TEST
    assert not list((tmp_path / "fits").glob("*/*.json"))


def test_the_test_mode_refuses_the_oracle_mode_no_hid_a_non_b_rung_and_the_sealed_block(tmp_path):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])
    cells = cells_file(tmp_path / "c.tsv", sc["scan"])
    ok = ["--split", "TEST", "--freeze", str(FREEZE)]
    with pytest.raises(PermissionError):
        R.main(["--mode", "oext", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--out", str(tmp_path / "o"), *ok])
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells, *ok, "--no-hid"))
    with pytest.raises(ValueError):
        R.main(argv_for(sc, tmp_path, cells_file(tmp_path / "p.tsv", sc["scan"], rung="P"), *ok))
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells_file(tmp_path / "s.tsv", sc["scan"], scene_dir="/x/scans/s996500"), *ok))
    with pytest.raises(PermissionError):
        R.main(argv_for(sc, tmp_path, cells_file(tmp_path / "s2.tsv", sc["scan"], scene_dir="/x/scans/s997999"), *ok))
    c = {"celltag": "t", "scene": "s998005", "split": "TEST", "rung": "B", "sensor": "ip", "masks": "gt", "capture": "T0"}
    R.check_cell(c, "TEST")
    for bad, exc in (({"split": "DEV"}, PermissionError), ({"rung": "NP"}, ValueError), ({"sensor": "x"}, ValueError), ({"capture": "T2"}, ValueError), ({"masks": "oracle"}, ValueError), ({"scene": "s996000"}, PermissionError)):
        with pytest.raises(exc):
            R.check_cell({**c, **bad}, "TEST")
    with pytest.raises(PermissionError):
        R.check_cell({**c, "split": "TEST"})                                                                                       # the default (DEV) check refuses a TEST cell


def test_the_freeze_loader_wants_exactly_the_three_outputs():
    j = R.load_freeze(FREEZE)
    assert j["sha256"] == hashlib.sha256(FREEZE.read_bytes()).hexdigest() and sorted(j["fit_outputs_needed"]) == sorted(R.TEST_NEEDED) == ["S_fuse", "S_hid", "f"]
    assert R.TEST_NEEDED == tuple(json.loads(FREEZE.read_text())["fit_outputs_needed"])


# ---------------------------------------------------------------------------------------------------------------- the leak guard's TEST patterns
TEST_PATHS = ["/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3deasy/test/stock/cells/EASY_T0_ip_B_gt_stock/s998005.json",
              "/x/worktree/results/voldial/test/test_arm_volumes.csv", "/x/worktree/results/voldial/test/arms.csv", "/x/worktree/results/voldial/test/comparisons.csv", "/x/worktree/results/voldial/test/per_item.csv",
              "results/voldial/test/report.md", "/y/anywhere/test_arm_volumes.csv", "/y/anywhere/dev_arm_volumes.csv", "/y/anywhere/dev_added_arm_volumes.csv"]


@pytest.mark.parametrize("masks", ["gt", "sam", "oracle"])
@pytest.mark.parametrize("path", TEST_PATHS)
def test_the_first_events_files_and_the_test_cell_jsons_are_forbidden_on_every_s_arm_path(path, masks):
    why = L.classify(path, masks)
    assert why is not None and ("TEST" in why or "first event" in why), (path, masks, why)


def test_the_test_patterns_stand_alone_and_leave_the_dev_paths_alone(monkeypatch):
    monkeypatch.setattr(L, "TRUTH_ALWAYS", ())                                                                                     # without the general patterns the TEST ones still forbid every TEST truth path
    for p in TEST_PATHS:
        assert L.classify(p, "sam") is not None, p
    for ok in ("/s/s3deasy/test/stock/captures/EASY_T0_ip_B_gt_stock/s998005/run1/run.json", "/s/s3deasy/test/views/sam__s998005__i1__f000000.npz", "/s/s3deasy/test/sam3d_out/sam__s998005__i1__f000000__pm.npz",
               "/s/s3deasy/test/fits/EASY_T0_ip_B_gt_stock/s998005.json", "/s/mf3d/gen/scans/s998005/frames.jsonl", "/s/voldial/sam_dump_tst/T0/EASY/s998005.npz"):
        assert L.classify(ok, "sam") is None, ok
    assert L.classify("/s/mf3d/gen/scans/s998005/gt/masks/000000.png", "gt") is None and L.classify("/s/mf3d/gen/scans/s998005/gt/masks/000000.png", "sam") is not None
    assert L.classify("/s/s3deasy/test/views/gt__s998005__i1__f000000.npz", "gt") is None and L.classify("/s/s3deasy/test/views/gt__s998005__i1__f000000.npz", "sam") is not None      # a GT view on a chain-mask cell


def test_dev_paths_are_classified_as_before():
    for p, m, want in (("/s/s3deasy/stock/cells/EASY_T0_ip_B_gt_stock/s998001.json", "gt", True), ("/s/s3deasy/stock/captures/EASY_T0_ip_B_gt_stock/s998001/run1/run.json", "gt", False),
                       ("/x/results/voldial/round1/r1_items.csv", "sam", True), ("/x/results/voldial/frozen.json", "gt", True), ("/s/scans/s998001/gt.json", "gt", True), ("/s/scans/s998001/gt/points.npz", "gt", True)):
        assert (L.classify(p, m) is not None) == want, (p, m)


# ---------------------------------------------------------------------------------------------------------------- the submit script
def test_the_test_submit_script_parses_and_uses_the_test_paths_only():
    p = REPO / "scripts/bouchet/s3e_fit_test_submit.sh"
    assert subprocess.run(["bash", "-n", str(p)], capture_output=True).returncode == 0
    s = p.read_text()
    code = "\n".join(ln for ln in s.splitlines() if not ln.lstrip().startswith("#"))
    for must in ("--split TEST", "--freeze $CODE/results/s3deasy/frozen_s3d.json", "cells_stock_T0_test.tsv", "T=$S/s3deasy/test", "$T/stock", "$T/views", "$T/sam3d_out", "--out $T/fits", "--cache $T/meshvol", "--array=0-55",
                 "--job-name=s3e_tfit", "--job-name=s3e_tid", "tools.s3e_test_identity extract", "--mode fit", "\\$SLURM_ARRAY_TASK_ID/\\$SLURM_ARRAY_TASK_COUNT"):
        assert must in code, must
    for forbidden in ("$S/s3deasy/stock", "$S/s3deasy/views", "$S/s3deasy/sam3d_out", "$S/s3deasy/fits", "cells_stock_T0.tsv", "--mode oext", "results/voldial", "--no-hid", "python3 "):
        assert forbidden not in code, forbidden
    assert subprocess.run(["bash", str(p), "/x", "bogus"], capture_output=True).returncode == 2


def test_the_fit_deploy_script_ships_no_voldial_file():
    s = (REPO / "scripts/bouchet/s3e_deploy_fit.sh").read_text()
    assert "git archive \"$C\" pipeline scripts results/s3deasy" in s and "results/voldial" not in "\n".join(ln for ln in s.splitlines() if not ln.lstrip().startswith("#"))
    arc = subprocess.run(["git", "archive", "HEAD", "results/s3deasy/frozen_s3d.json", "results/s3deasy/test_inputs/cells_stock_T0_test.tsv"], cwd=REPO, capture_output=True)
    assert arc.returncode == 0 and len(arc.stdout) > 0                                                                             # the two files the TEST fits read from the deployed tree are committed
