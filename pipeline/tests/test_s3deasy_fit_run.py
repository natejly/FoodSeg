"""The cluster runner of the CPU fits (eval.s3deasy_fit_run): the cells file, the DEV-only and sealed-block refusals, the grouping of the shards, an end-to-end run on the synthetic scene (resumable, receipts, the
oracle mode) and the stop on a leak."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_fit_run as R  # noqa: E402
from eval import s3deasy_leak as L  # noqa: E402


def cells_file(path: Path, scan_dir: Path, masks="sam", celltag=None, split="DEV", capture="T0", rung="B") -> Path:
    celltag = celltag or f"EASY_{capture}_ip_{rung}_{masks}_stock"
    path.write_text(f"{celltag}\tEASY\t{scan_dir}\t{capture}\tip\t{rung}\t{masks}\t-\tstock\t1\t{split}\n")
    return path


def test_the_cells_file_is_read_and_non_dev_sealed_and_other_cells_are_refused(tmp_path):
    f = cells_file(tmp_path / "c.tsv", Path("/x/scans/s998001"))
    (c,) = R.read_cells(f)
    assert c == {"celltag": "EASY_T0_ip_B_sam_stock", "scan_dir": "/x/scans/s998001", "capture": "T0", "sensor": "ip", "rung": "B", "masks": "sam", "split": "DEV", "scene": "s998001"}
    R.check_cell(c)
    with pytest.raises(PermissionError):
        R.check_cell({**c, "split": "TEST"})
    with pytest.raises(PermissionError):
        R.check_cell({**c, "scene": "s996500"})                    # the sealed block
    with pytest.raises(PermissionError):
        R.check_cell({**c, "scene": "s997999"})
    R.check_cell({**c, "scene": "s995999"})
    R.check_cell({**c, "scene": "s998000"})
    with pytest.raises(ValueError):
        R.check_cell({**c, "capture": "T2"})


def test_cells_of_a_scene_and_mask_source_go_to_one_task():
    cells = [{"scene": s, "masks": m, "celltag": f"{s}_{m}_{i}"} for s in ("s1", "s2", "s3") for m in ("gt", "sam") for i in range(3 if m == "gt" else 2)]
    groups = R.groups_of(cells)
    assert len(groups) == 6 and all(len({(c["scene"], c["masks"]) for c in g}) == 1 for g in groups)
    shards = [[c["celltag"] for gi, g in enumerate(groups) if gi % 4 == i for c in g] for i in range(4)]
    assert sorted(x for s in shards for x in s) == sorted(c["celltag"] for c in cells)


def run_main(sc, tmp, mode="fit", **kw):
    cells = cells_file(tmp / "cells.tsv", sc["scan"], masks=kw.pop("masks", "sam"))
    out = tmp / ("fits" if mode == "fit" else "oext")
    argv = ["--mode", mode, "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--out", str(out), "--shard", "0/1"]
    if mode == "fit":
        argv += ["--sam3d", str(sc["sam"]), "--cache", str(tmp / "meshvol"), "--no-hid"]
    return R.main(argv + [x for k, v in kw.items() for x in (k, v)]), out


def test_end_to_end_on_the_synthetic_scene_resumable_with_receipts_and_the_oracle(tmp_path):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])
    rc, out = run_main(sc, tmp_path)
    assert rc == 0
    j = json.loads((out / sc["celltag"] / f"{sc['scene']}.json").read_text())
    assert j["mode"] == "fit" and j["rung"] == "B" and j["sensor"] == "ip" and j["masks"] == "sam" and j["iid"] == 1 and j["n_meshes"] == 3
    assert j["leak"]["violations"] == 0 and L.audit_receipt(j["leak"], "sam")["ok"]
    assert all(j["arms"][a]["volume_ml"] is not None for a in ("S_raw", "S_ext", "S_fuse", "f", "S_mid")) and j["arms"]["S_hid"]["volume_ml"] is None          # --no-hid
    direct = F.fit_cell(scene=sc["scene"], masks="sam", iid=1, run_dir=sc["run_dir"], carve_dir=None, views_dir=sc["views"], sam_dir=sc["sam"], scan_dir=sc["scan"])
    assert j["arms"]["S_ext"]["volume_ml"] == direct["arms"]["S_ext"]["volume_ml"] and j["arms"]["f"]["volume_ml"] == direct["arms"]["f"]["volume_ml"]
    assert any((tmp_path / "meshvol").glob("*.json"))                                                       # the mesh volumes were cached
    t0 = (out / sc["celltag"] / f"{sc['scene']}.json").stat().st_mtime_ns
    assert run_main(sc, tmp_path)[0] == 0 and (out / sc["celltag"] / f"{sc['scene']}.json").stat().st_mtime_ns == t0          # a finished cell is skipped
    rc, oo = run_main(sc, tmp_path, mode="oext")
    o = json.loads((oo / sc["celltag"] / f"{sc['scene']}.json").read_text())
    assert rc == 0 and o["mode"] == "oext" and o["gt_id"] == 1 and o["volume_ml"] == pytest.approx(SY.V_SPHERE(SY.R_TRUE) * 0.99 ** 1.5, rel=0.02)
    assert o["leak"]["violations"] == 0 and any(f.endswith("points.npz") for f in o["leak"]["files_read"]) and L.audit_receipt(o["leak"], "oracle")["ok"]


def test_a_cell_without_a_finished_capture_is_an_error_not_a_silent_skip(tmp_path):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])
    (sc["run_dir"].parent / "DONE").unlink()
    rc, out = run_main(sc, tmp_path)
    assert rc == 1 and not list(out.glob("*/*.json"))


def test_a_ground_truth_read_on_a_chain_mask_cell_stops_the_job(tmp_path, monkeypatch):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])

    def leaky(**kw):
        np.load(kw["scan_dir"] / "gt" / "points.npz")
        return {}
    monkeypatch.setattr(F, "fit_cell", leaky)
    rc, out = run_main(sc, tmp_path)
    assert rc == 4 and not list(out.glob("*/*.json"))


def test_a_cell_with_a_forced_carve_run_takes_the_completion_from_run_2(tmp_path):
    sc = SY.make_scene(tmp_path / "scene", picks=[0, 8, 16])
    run2 = SY.make_run2(sc)
    cells = cells_file(tmp_path / "cells.tsv", sc["scan"], masks="sam")
    out = tmp_path / "fits"
    argv = ["--mode", "fit", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--out", str(out), "--sam3d", str(sc["sam"]), "--cache", str(tmp_path / "meshvol")]
    assert R.main(argv) == 0
    j = json.loads((out / sc["celltag"] / f"{sc['scene']}.json").read_text())
    h = j["arms"]["S_hid"]
    assert h["carve_run"] == "run2" and j["diag"]["carve_dir"] == str(run2) and h["v_carve_ml"] == 240.0 and h["hidden_ml"] == 4.0 and not h["fallback"]
    assert j["leak"]["violations"] == 0 and any("run2" in f and f.endswith("caps.npz") for f in j["leak"]["files_read"])
