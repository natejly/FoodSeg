"""The TEST-mode pieces of the second TEST event (docs/S3D_EASY.md A3.w 3 / 4): the input lists built from the split file only, the gates of `eval.s3deasy_stock --split TEST`, the chain-mask item picker that reads one instance id and no
truth, and the scripts of the batch (syntax, and that the GPU job cannot overwrite the DEV job's outputs or markers)."""
from __future__ import annotations

import json
import subprocess
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_freeze as FZ  # noqa: E402
from eval import s3deasy_stock as ST  # noqa: E402
from eval import voldial_common as C  # noqa: E402
from tools import s3deasy_test_inputs as TI  # noqa: E402
from tools import s3deasy_test_items as TIT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FROZEN = REPO / "results/voldial/frozen.json"
KNOBS = REPO / "results/voldial/round1/inputs/knobs.json"


# ---------------------------------------------------------------------------------------------------------------- the input lists
def test_inputs_from_the_real_split_file(tmp_path):
    chk = TI.build(REPO, tmp_path)
    assert chk["n_scenes"] == 28 and chk["n_categories"] == 11 and chk["dev_overlap"] == [] and chk["in_forbidden_block"] == [] and chk["n_cells"] == 112
    scenes = (tmp_path / "scenes_test.txt").read_text().split()
    assert scenes == sorted(scenes) and len(scenes) == 28
    split = {r["scene_id"]: r for r in TI.read_split(REPO / "results/voldial/easy_split_v2.tsv")}
    assert all(split[s]["split"] == "TEST" for s in scenes) and len({split[s]["category"] for s in scenes}) == 11
    dev = set((REPO / "results/voldial/round1/inputs/dev_sids.txt").read_text().split())
    assert not set(scenes) & dev and all(int(s[1:]) not in range(996000, 998000) for s in scenes)
    assert [ln.split("\t")[0] for ln in (tmp_path / "gt_list_test.tsv").read_text().splitlines()] == scenes
    cells = C.read_cells(tmp_path / "cells_stock_T0_test.tsv")
    assert len(cells) == 112 and {c.split for c in cells} == {"TEST"} and {c.knob for c in cells} == {"stock"} and {c.budget for c in cells} == {True}
    assert {c.celltag for c in cells} == {f"EASY_T0_{s}_B_{m}_stock" for s in ("ip", "v3b") for m in ("gt", "sam")}
    assert {(c.capture, c.rung, c.set) for c in cells} == {("T0", "B", "EASY")} and {c.masks_src for c in cells if c.masks == "sam"} == {TI.DUMP} and {c.masks_src for c in cells if c.masks == "gt"} == {"-"}
    assert all(c.scene in scenes for c in cells) and sum(1 for c in cells if c.celltag == "EASY_T0_ip_B_sam_stock") == 28


def test_the_cell_lines_have_the_dev_cell_format():
    dev = [ln.split("\t") for ln in (REPO / "results/s3deasy/inputs/cells_stock_T0.tsv").read_text().splitlines()]
    for masks in ("gt", "sam"):
        d = next(x for x in dev if x[0] == f"EASY_T0_ip_B_{masks}_stock")
        t = TI.cell_line("s998005", "ip", masks).split("\t")
        assert len(t) == len(d) == 11
        assert [t[i] for i in (0, 1, 3, 4, 5, 6, 8, 9)] == [d[i] for i in (0, 1, 3, 4, 5, 6, 8, 9)] and t[10] == "TEST" and d[10] == "DEV"
        assert Path(t[2]).parent == Path(d[2]).parent and (t[7] == "-") == (d[7] == "-") and Path(t[7]).name == Path(d[7]).name == ("T0" if masks == "sam" else "-")


def test_the_v3b_cell_lines_use_the_v3b_nominal_scan_folders_of_the_dev_cells():
    """The defect of stage 2b (7f76d854): scan_dir() wrote the iphone_v2 folder into the v3b lines.  For each sensor and mask source the parent of the scan dir equals the DEV cell line's parent; ip and v3b differ; no default sensor."""
    dev = [ln.split("\t") for ln in (REPO / "results/s3deasy/inputs/cells_stock_T0.tsv").read_text().splitlines()]
    parents = {"ip": set(), "v3b": set()}
    for sensor in ("ip", "v3b"):
        for masks in ("gt", "sam"):
            d = next(x for x in dev if x[0] == f"EASY_T0_{sensor}_B_{masks}_stock")
            t = TI.cell_line("s998005", sensor, masks).split("\t")
            assert Path(t[2]).parent == Path(d[2]).parent and Path(t[2]).name == "s998005" and t[4] == sensor
            parents[sensor].add(Path(t[2]).parent)
    assert all(len(v) == 1 for v in parents.values()) and parents["ip"] != parents["v3b"]
    assert TI.scan_dir("s998005", "ip") == f"{TI.S}/mf3d/gen/scans/s998005" and TI.scan_dir("s998005", "v3b") == f"{TI.S}/mf3d/var/v3b_nom/stock/s998005"
    with pytest.raises(TypeError):
        TI.scan_dir("s998005")                                                                           # no default sensor: one folder for every sensor was the defect
    with pytest.raises(KeyError):
        TI.scan_dir("s998005", "lidar")


FIRST_EVENT_CELLS = (REPO / "results/voldial/test/inputs/cells_tst_gt.tsv", REPO / "results/voldial/test/inputs/cells_tst_sam.tsv")
COMMITTED_CELLS = REPO / "results/s3deasy/test_inputs/cells_stock_T0_test.tsv"
SAME_AS_FIRST_EVENT = {"celltag": 0, "set": 1, "scan_dir": 2, "capture": 3, "sensor": 4, "rung": 5, "masks": 6, "masks_src": 7, "knob": 8, "split": 10}   # field 9, the budget flag, is the one that differs


def first_event_lines():
    """(celltag, scene) -> the first event's cell line as fields; the scene is the last component of the scan folder."""
    out = {}
    for p in FIRST_EVENT_CELLS:
        for ln in p.read_text().splitlines():
            f = ln.split("\t")
            if len(f) == 11:
                out[(f[0], Path(f[2]).name)] = f
    return out


@pytest.mark.parametrize("which", ["built", "committed"])
def test_every_cell_line_equals_the_first_events_line_for_the_same_celltag_and_scene(which, tmp_path):
    """All 112 lines (the 56 ip and the 56 v3b), freshly built by the tool and as committed, equal the first event's line of the same (celltag, scene) in celltag, set, scan_dir, capture, sensor, rung, masks, masks_src, knob and split; the budget flag is 1 as in the DEV cells."""
    if which == "built":
        TI.build(REPO, tmp_path)
        path = tmp_path / "cells_stock_T0_test.tsv"
    else:
        path = COMMITTED_CELLS
    first = first_event_lines()
    lines = [ln.split("\t") for ln in path.read_text().splitlines()]
    assert len(lines) == 112 and len({(f[0], Path(f[2]).name) for f in lines}) == 112
    for f in lines:
        ref = first[(f[0], Path(f[2]).name)]                                                              # KeyError = a cell the first event never had
        for name, i in SAME_AS_FIRST_EVENT.items():
            assert f[i] == ref[i], (f[0], Path(f[2]).name, name, f[i], ref[i])
        assert f[9] == "1"
    assert sum(1 for f in lines if f[4] == "v3b" and "/mf3d/var/v3b_nom/stock/" in f[2]) == 56 and sum(1 for f in lines if f[4] == "ip" and "/mf3d/gen/scans/" in f[2]) == 56


def test_the_committed_lists_are_what_the_tool_writes_and_the_views_stay_on_the_iphone_scans(tmp_path):
    TI.build(REPO, tmp_path)
    for name in ("scenes_test.txt", "gt_list_test.tsv", "cells_stock_T0_test.tsv", "inputs_check.json"):
        assert (tmp_path / name).read_text() == (REPO / "results/s3deasy/test_inputs" / name).read_text(), name
    first_ip = {Path(f[2]).name: f[2] for (tag, _), f in first_event_lines().items() if tag == "EASY_T0_ip_B_gt_stock"}
    rows = [ln.split("\t") for ln in (tmp_path / "gt_list_test.tsv").read_text().splitlines()]
    assert len(rows) == 28 and all(r[1] == first_ip[r[0]] and "/mf3d/gen/scans/" in r[1] for r in rows)    # the views and the SAM 3D meshes are built from the iphone_v2 scans for both sensors (A3.w 3)


def make_split(tmp_path, dev_overlap=False, n_test=28):
    root = tmp_path / "root"
    (root / "results/voldial/round1/inputs").mkdir(parents=True)
    cats = ["avocado", "bagel", "baked potato", "bell pepper", "cabbage", "cauliflower", "chicken wings", "egg", "lychee", "shrimp", "tomato"]
    lines = ["category\tobject\tscene_id\tsplit"]
    for i in range(n_test):
        lines.append(f"{cats[i % 11]}\tobj{i}\ts{998100 + i}\tTEST")
    lines.append("apple\tobjd\ts998000\tDEV")
    (root / "results/voldial/easy_split_v2.tsv").write_text("\n".join(lines) + "\n")
    (root / "results/voldial/round1/inputs/dev_sids.txt").write_text("s998000\n" + ("s998100\n" if dev_overlap else ""))
    return root


def test_inputs_refuse_a_dev_scene_among_the_test_scenes_or_a_wrong_count(tmp_path):
    TI.build(make_split(tmp_path), tmp_path / "ok")                                                  # the synthetic split itself is accepted
    with pytest.raises(AssertionError):
        TI.build(make_split(tmp_path / "a", dev_overlap=True), tmp_path / "a" / "out")
    with pytest.raises(AssertionError):
        TI.build(make_split(tmp_path / "b", n_test=27), tmp_path / "b" / "out")


# ---------------------------------------------------------------------------------------------------------------- the gates of the TEST mode of the stock runner
def cells_file(tmp_path, lines):
    p = tmp_path / "cells.tsv"
    p.write_text("\n".join(lines) + "\n")
    return p


def run_main(tmp_path, cells, *extra):
    return ST.main(["--cells", str(cells), "--knobs", str(KNOBS), "--out", str(tmp_path / "out"), "--work", str(tmp_path / "w"), *extra])


TEST_LINE = TI.cell_line("s998005", "ip", "gt")
DEV_LINE = (REPO / "results/s3deasy/inputs/cells_stock_T0.tsv").read_text().splitlines()[0]


def test_a_test_cell_is_refused_in_the_default_mode_and_without_the_frozen_file(tmp_path):
    cells = cells_file(tmp_path, [TEST_LINE])
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells)                                                                    # default mode: the harness gate wants --allow-test
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells, "--split", "TEST")                                                 # TEST mode without the frozen file
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells_file(tmp_path, [DEV_LINE]), "--allow-test", str(FROZEN))            # a DEV run never opens the TEST gate


def test_a_dev_cell_is_refused_in_test_mode(tmp_path):
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells_file(tmp_path, [DEV_LINE]), "--split", "TEST", "--allow-test", str(FROZEN))
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells_file(tmp_path, [TEST_LINE, DEV_LINE]), "--split", "TEST", "--allow-test", str(FROZEN))


def test_a_non_stock_knob_or_a_sealed_scene_is_refused_in_test_mode(tmp_path):
    t = TEST_LINE.split("\t")
    t[8] = "d8m8"
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells_file(tmp_path, ["\t".join(t)]), "--split", "TEST", "--allow-test", str(FROZEN))
    sealed = TI.cell_line("s996500", "ip", "gt")
    with pytest.raises(PermissionError):
        run_main(tmp_path, cells_file(tmp_path, [sealed]), "--split", "TEST", "--allow-test", str(FROZEN))


@pytest.fixture()
def stubs(monkeypatch):
    """The capture wrapper imports foodscan.run_meal (open3d): a stub module, as in test_s3deasy_stock.py."""
    stub = types.ModuleType("foodscan.run_meal")
    stub.depth_views = lambda scan, *a, **k: ["views"]
    monkeypatch.setitem(sys.modules, "foodscan.run_meal", stub)
    import foodscan
    monkeypatch.setattr(foodscan, "run_meal", stub, raising=False)
    return stub


def test_test_mode_passes_the_frozen_hash_to_the_harness_and_dev_mode_does_not(tmp_path, monkeypatch, stubs):
    from eval import voldial_run as VR
    seen = []

    def fake(cell, knobs, out_root, work=None, commit="", frozen_sha="", **kw):
        seen.append((cell.split, cell.celltag, frozen_sha))
        return {"error": "stub"}
    monkeypatch.setattr(VR, "run_cell", fake)
    assert run_main(tmp_path, cells_file(tmp_path, [TEST_LINE]), "--split", "TEST", "--allow-test", str(FROZEN)) == 0
    assert seen == [("TEST", "EASY_T0_ip_B_gt_stock", C.load_frozen(FROZEN)["sha256"])] and len(seen[0][2]) == 64
    seen.clear()
    assert run_main(tmp_path / "d", cells_file(tmp_path, [DEV_LINE])) == 0
    assert seen[0][0] == "DEV" and seen[0][2] == ""


# ---------------------------------------------------------------------------------------------------------------- the chain-mask item picker
def cell(rows=None, **kw):
    return {"celltag": "EASY_T0_ip_B_sam_stock", "rows": rows if rows is not None else [], **kw}


def row(item_id, scored=True, n_gt=1, v_stock=12.5):
    return {"item_id": item_id, "scored": scored, "n_gt": n_gt, "v_stock": v_stock, "true_vol_ml": 99.0, "gt_ids": [1], "name": "kiwi"}


def test_pick_item_follows_the_scored_rule():
    assert TIT.pick_item(cell([row(1, scored=False, n_gt=0), row(2)]))[:2] == ("ok", 2)
    assert TIT.pick_item(cell([row(3)]))[:2] == ("ok", 3)
    assert TIT.pick_item(cell([row(1, scored=False, n_gt=0)]))[:2] == ("no_scored_item", None)
    assert TIT.pick_item(cell([row(1, n_gt=2)]))[:2] == ("no_scored_item", None)                      # a row owned by two true items is not a scored single-owner row
    assert TIT.pick_item(cell([row(1, v_stock=float("nan"))]))[:2] == ("no_scored_item", None)
    assert TIT.pick_item(cell([row(1), row(2)]))[:2] == ("several_scored", None)
    assert TIT.pick_item(cell([row(1)], error="boom"))[:2] == ("error", None)
    assert TIT.pick_item(cell(None))[:2] == ("no_scored_item", None)


def test_the_item_file_and_the_check_hold_ids_and_counts_only(tmp_path):
    d = tmp_path / "cells"
    d.mkdir()
    (d / "s1.json").write_text(json.dumps(cell([row(1, scored=False, n_gt=0), row(2)])))
    (d / "s2.json").write_text(json.dumps(cell([row(1, scored=False, n_gt=0)])))
    (tmp_path / "scenes.txt").write_text("s1\ns2\n")
    args = ["--scenes", str(tmp_path / "scenes.txt"), "--cells-dir", str(d), "--scan-root", "/scans", "--out", str(tmp_path / "items.csv"), "--check", str(tmp_path / "check.json")]
    assert TIT.main(args) == 0                                                                        # a scene without a matching chain instance is a result, not a stop
    assert (tmp_path / "items.csv").read_text() == "scene,item_id,scan_dir\ns1,2,/scans/s1\n"
    chk = json.loads((tmp_path / "check.json").read_text())
    assert chk["tally"] == {"ok": 1, "no_scored_item": 1} and chk["per_scene"]["s1"] == {"status": "ok", "item_id": 2, "n_rows": 2, "n_scored": 1}
    text = (tmp_path / "check.json").read_text() + (tmp_path / "items.csv").read_text()
    assert not any(w in text for w in ("true_vol", "99.0", "gt_ids", "12.5", "kiwi"))                 # no volume, no truth column, no name is carried over
    (d / "s3.json").write_text(json.dumps(cell([row(1), row(2)])))
    (tmp_path / "scenes.txt").write_text("s1\ns2\ns3\ns4\n")
    assert TIT.main(args) == 1                                                                        # several scored rows and a missing cell stop the batch
    assert json.loads((tmp_path / "check.json").read_text())["tally"] == {"ok": 1, "no_scored_item": 1, "several_scored": 1, "missing": 1}


# ---------------------------------------------------------------------------------------------------------------- the scripts
@pytest.mark.parametrize("name", ["s3e_gpu_test.sbatch", "s3e_deploy_test.sh", "s3e_test_submit.sh", "s3e_test_rerun_v3b.sh"])
def test_scripts_parse(name):
    assert subprocess.run(["bash", "-n", str(REPO / "scripts/bouchet" / name)], capture_output=True).returncode == 0


def test_the_v3b_rerun_script_runs_the_unchanged_harness_on_the_two_v3b_tags_only():
    """The re-run command (after the repair of the cell lists) is the harness command of s3e_test_submit.sh with `--only` the two v3b tags, one CPU array of 28 tasks, and it refuses to submit while the wrong captures are in place."""
    rerun = (REPO / "scripts/bouchet/s3e_test_rerun_v3b.sh").read_text()
    sub = (REPO / "scripts/bouchet/s3e_test_submit.sh").read_text()
    code = "\n".join(ln for ln in rerun.splitlines() if not ln.lstrip().startswith("#"))
    stock = next(ln for ln in sub.splitlines() if ln.startswith("STOCK="))
    assert stock in code                                                                                  # the same harness command line, character for character
    assert '--only EASY_T0_v3b_B_gt_stock,EASY_T0_v3b_B_sam_stock --shard \\$SLURM_ARRAY_TASK_ID/28' in code and "--array=0-27" in code
    assert "EASY_T0_ip" not in code and "views" not in code and "sam3d" not in code and "gpu" not in code.lower()
    assert "still exists: move the wrong captures aside first" in code and "exit 3" in code and "/mf3d/var/v3b_nom/stock/" in code and "= 56" in code
    assert "rm -rf" not in code and "rm " not in code.replace("--nice", "")                              # deletes nothing


def test_the_gpu_job_cannot_touch_the_dev_jobs_outputs_or_markers():
    s = (REPO / "scripts/bouchet/s3e_gpu_test.sbatch").read_text()
    code = "\n".join(ln for ln in s.splitlines() if not ln.lstrip().startswith("#"))
    for forbidden in ("DONE_s3e_full", "FAILED_s3e_full", "DONE_s3e_smoke", "$S/s3deasy/sam3d_out", "smoke_out", "rm -rf"):
        assert forbidden not in code, forbidden
    assert "--modes pm" in code and "OUT=$T/sam3d_out" in code and "T=$S/s3deasy/test" in code and "--nice=500" in s and "$T/DONE_s3e_test" in code
    sub = (REPO / "scripts/bouchet/s3e_test_submit.sh").read_text()
    assert "--nice=500" in sub and "gpu_h100,gpu_h200" in sub and "--split TEST --allow-test" in sub and "afterok:$GT:$SAM" in sub and "afterok:$REP" in sub
    dep = (REPO / "scripts/bouchet/s3e_deploy_test.sh").read_text()
    assert "--exclude='results/voldial/test'" in dep and "test ! -e $S/s3deasy/code_$C/results/voldial/test" in dep


def test_the_freeze_module_and_the_inputs_agree_on_the_groups():
    cats = {r["category"] for r in TI.read_split(REPO / "results/voldial/easy_split_v2.tsv") if r["split"] == "TEST"}
    assert cats == set(FZ.GROUP_I) | set(FZ.GROUP_II)
