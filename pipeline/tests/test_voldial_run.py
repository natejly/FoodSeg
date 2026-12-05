"""The control flow of eval.voldial_run.run_cell (docs/VOL_DIAL.md 0.3) with the pipeline replaced by fakes: which runs are made (stock gate, forced carve, the forced rung NP), which keywords and module overrides each
knob set produces, how the item rows and the budgets are assembled, error cells, the scene and TEST guards.  The numerical identity of the real runs is the cluster gate (section 1 of the doc), not this file."""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import corrfit_dual_run as DR  # noqa: E402
from eval import corrfit_run as R  # noqa: E402
from eval import surfbias_run as SB  # noqa: E402
from eval import szp_run as SZ  # noqa: E402
from eval import voldial_common as C  # noqa: E402
from eval import voldial_knobs as K  # noqa: E402
from eval import voldial_run as V  # noqa: E402


SCAN_ROOT = {"dir": Path("/x")}                 # the fixture points this at a temporary directory that holds fake scans (the runner checks that GT masks exist)


def _cell(rung="B", knob="stock", masks="gt", scene="s998010", split="DEV", budget=True):
    sd = SCAN_ROOT["dir"] / scene
    if SCAN_ROOT["dir"] != Path("/x"):
        (sd / "gt/masks").mkdir(parents=True, exist_ok=True)
        (sd / "gt/masks/instances.json").write_text("{}")
        (sd / "gt/masks/m.png").write_bytes(b"")
    return C.Cell(C.celltag_of("EASY", "T2", "ip", rung, masks, knob), "EASY", str(sd), "T2", "ip", rung, masks, "-", knob, budget, split)


class Fake:
    """Replaces the pipeline: every call of the entry is recorded; the result depends on the requested volume mode."""

    def __init__(self, gate_used=True, fail_run2=False):
        self.calls, self.gate_used, self.fail_run2 = [], gate_used, fail_run2

    def entry(self, sd, cell, kw, work):
        self.calls.append(dict(kw))
        vol = kw.get("volume", "carve" if "N" in cell.rung else "auto")
        if vol == "carve" and self.fail_run2 and len(self.calls) > 1:
            raise RuntimeError("carving impossible")
        used = (vol == "carve") or self.gate_used
        v = 100.0 if used else 90.0
        return {"support": {"carve": {"used": used, "why": "x", "sigma_mm": 2.0, "margin_mm": 2.0, "mode": vol}}, "frames": 32, "pipeline_version": "pv", "items": [{"id": 1}],
                "_rows": [{"item_id": 1, "name": "apple", "rm_kind": "single", "asset": "a", "true_vol_ml": 95.0, "n_gt": 1, "gt_ids": [1], "scored": True, "touch": 0.0, "geom_vol_ml": v, "v_final": v,
                           "v_plane": 92.0, "v_env": 110.0, "v_carved": (v + 5.0 if used else None), "x": {"height_med_mm": 30.0}, "f": {}}]}


@pytest.fixture
def fake(monkeypatch, tmp_path):
    f = Fake()
    monkeypatch.setattr(SZ, "captures", lambda: contextlib.nullcontext())
    monkeypatch.setattr(DR, "_rows", lambda r, scene, meta, split_tab: (r["_rows"], {"n_items_kept": 1, "n_gt_items": 1, "n_orphans": 0, "n_unmatched": 0}))
    monkeypatch.setattr(SB, "install_capture", lambda rec: (lambda: None))
    monkeypatch.setattr(SB, "score_scene", lambda sd, rung, res, rec: {"items": [{"id": 1, "total_ml": 5.0, "area_cm2": 80.0, "top": 5.0}], "reg_mode": "identity", "skipped": []})
    monkeypatch.setattr(SZ, "gt_convexity", lambda sd: {})
    monkeypatch.setattr(R, "fingerprint_ok", lambda pv: True)
    monkeypatch.setitem(V.ENTRIES, "gt", f.entry)
    monkeypatch.setitem(V.ENTRIES, "sam", f.entry)
    f.tmp = tmp_path
    SCAN_ROOT["dir"] = tmp_path / "scans"
    yield f
    SCAN_ROOT["dir"] = Path("/x")


KNOBS = {"stock": {}, "ss2": {"shell_scale": 2.0}, "ro-other": {"refine_order": "other"}}


def test_gate_on_scan_makes_one_run_and_stock_equals_carve(fake):
    res = V.run_cell(_cell(), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" not in res and len(fake.calls) == 1 and fake.calls[0] == {"volume": "auto"}      # the stock call is exactly the szp call: only the volume keyword
    assert res["has_run2"] is False and res["gate"]["used"] is True and res["knob_stock"] is True
    r = res["rows"][0]
    assert r["v_stock"] == 100.0 and r["v_carve"] == 105.0 and r["v_plane"] == 92.0 and r["budget"]["top"] == 5.0 and r["budget_carve"] is None
    assert (fake.tmp / "out" / _cell().celltag / "s998010.json").exists()


def test_gate_off_scan_makes_the_forced_carve_run_and_scores_both_budgets(fake):
    fake.gate_used = False
    res = V.run_cell(_cell(), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert len(fake.calls) == 2 and [c["volume"] for c in fake.calls] == ["auto", "carve"] and res["has_run2"] is True
    r = res["rows"][0]
    assert r["v_stock"] == 90.0 and r["v_carve"] == 105.0 and r["budget"] is not None and r["budget_carve"] is not None
    assert res["gate"]["carve2_why"] == "x"


def test_forced_carve_failure_keeps_the_stock_rows(fake):
    fake.gate_used, fake.fail_run2 = False, True
    res = V.run_cell(_cell(), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" not in res and res["has_run2"] is False and "carve2_error" in res["gate"] and res["rows"][0]["v_carve"] is None and res["rows"][0]["v_stock"] == 90.0


def test_rung_np_forces_carve_through_the_rung_and_makes_no_second_run(fake):
    fake.gate_used = False
    res = V.run_cell(_cell(rung="NP"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert len(fake.calls) == 1 and "volume" not in fake.calls[0] and res["gate"]["forced_rung"] is True and res["has_run2"] is False


def test_knob_keywords_reach_the_call(fake):
    V.run_cell(_cell(knob="ss2"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert fake.calls[0] == {"volume": "auto", "carve_shell_model_scale": 2.0}
    fake.calls.clear()
    res = V.run_cell(_cell(knob="ro-other"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert fake.calls[0]["support_local"] is False and fake.calls[0]["pose_refine_kw"] == K.MASKLESS_REFINE and res["knobs"]["refine_order"] == "automatic" and res["knob_stock"] is False
    fake.calls.clear()
    res = V.run_cell(_cell(rung="P", knob="ro-other"), KNOBS, fake.tmp / "out", fake.tmp / "w")      # refine order has no meaning at P: an error cell naming why
    assert "error" in res and "not applicable" in res["error"]


def test_sam_replay_native_order_is_automatic(fake):
    res = V.run_cell(_cell(masks="sam"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" not in res and fake.calls[0] == {"volume": "auto"} and res["knobs"]["refine_order"] == "automatic"
    res = V.run_cell(_cell(masks="sam", knob="ro-other"), KNOBS, fake.tmp / "out", fake.tmp / "w")      # masks first on the replay entry needs the saved-mask entry
    assert "error" in res and "samdir" in res["error"]


def test_error_cells_forbidden_scenes_and_unknown_knobs_are_written_not_raised(fake):
    res = V.run_cell(_cell(scene="s996100"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" in res and "forbidden" in res["error"] and not fake.calls
    res = V.run_cell(_cell(knob="nope"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" in res and "nope" in res["error"]
    assert json.loads((fake.tmp / "out" / _cell(knob="nope").celltag / "s998010.json").read_text())["error"] == res["error"]


def test_budget_off_and_budget_error_are_recorded(fake, monkeypatch):
    res = V.run_cell(_cell(budget=False), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert res["rows"][0]["budget"] is None
    monkeypatch.setattr(SB, "score_scene", lambda *a: (_ for _ in ()).throw(RuntimeError("no gt points")))
    res = V.run_cell(_cell(scene="s998011"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert "error" not in res and res["rows"][0]["budget"] is None and "no gt points" in res["budget_scene"]["budget_error"]


def test_the_cells_command_enforces_the_test_gate_and_skips_done_cells(fake, tmp_path, monkeypatch):
    cells = [_cell(scene="s998020"), _cell(scene="s998021", split="TEST")]
    C.write_cells(tmp_path / "cells.tsv", cells)
    (tmp_path / "knobs.json").write_text(json.dumps(KNOBS))
    args = V.argparse.Namespace(cells=tmp_path / "cells.tsv", knobs=tmp_path / "knobs.json", out=tmp_path / "out", claim=False, retry_errors=False, shuffle_seed=None, deadline_min=None,
                                force_all=False, only=None, shard=None, limit=None, allow_test=None)
    with pytest.raises(PermissionError):
        V.cmd_cells(args)
    args.cells = tmp_path / "dev.tsv"
    C.write_cells(args.cells, cells[:1])
    V.cmd_cells(args)
    assert len(fake.calls) == 1
    V.cmd_cells(args)                                                           # done cells are skipped
    assert len(fake.calls) == 1


def test_load_knobs_requires_an_empty_stock(tmp_path):
    p = tmp_path / "k.json"
    p.write_text(json.dumps({"ss2": {"shell_scale": 2}}))
    with pytest.raises(ValueError):
        V.load_knobs(p)
    p.write_text(json.dumps({"stock": {"shell_scale": 2}}))
    with pytest.raises(ValueError):
        V.load_knobs(p)
    p.write_text(json.dumps({"stock": {}, "x": {"hidden_scale": 0.5}}))
    assert V.load_knobs(p)["x"] == {"hidden_scale": 0.5}


def test_flat_budget_keeps_scalars_and_the_fp_fn_parts():
    row = {"id": 1, "top": 1.0, "n_vox": {"top": 3}, "fp": {"top": 2.0, "side": 0.5}, "fn": {"top": -1.0, "side": 0.0}, "hf": {"a": 1}, "path": "carve", "window": [1, 2, 3]}
    out = V.flat_budget(row)
    assert out["top"] == 1.0 and out["fp_top"] == 2.0 and out["fn_top"] == -1.0 and out["path"] == "carve" and "hf" not in out and "window" not in out and "n_vox" not in out
    assert V.flat_budget(None) is None


def test_budget_rows_follow_the_items_not_the_ground_truth_ids(fake, monkeypatch):
    """With SAM masks the pipeline item ids are unrelated to the ground-truth ids that label the budget rows: the rows are re-keyed by the order of the kept items, and a row that is not the item's own volume is never attached."""
    def entry(sd, cell, kw, work):
        fake.calls.append(dict(kw))
        rows = [{"item_id": i, "name": f"item{i}", "rm_kind": "single", "asset": "a", "true_vol_ml": 50.0 + i, "n_gt": 1 if i != 4 else 0, "gt_ids": [g] if g else [], "scored": i != 4, "touch": 0.0,
                 "geom_vol_ml": 100.0 + i, "v_final": 100.0 + i, "v_plane": 90.0, "v_env": 110.0, "v_carved": 101.0 + i, "x": {}, "f": {}} for i, g in ((7, 3), (4, 0), (3, 5))]
        return {"support": {"carve": {"used": True, "why": "x", "sigma_mm": 2.0, "margin_mm": 2.0}}, "frames": 32, "pipeline_version": "pv", "items": [{"id": 7}, {"id": 4}, {"id": 3}], "_rows": rows}
    monkeypatch.setitem(V.ENTRIES, "gt", entry)
    # budget rows as surfbias_run.score_scene writes them: labelled with the GT id, in the order of the kept items; item 4 (no owner) is skipped
    monkeypatch.setattr(SB, "score_scene", lambda sd, rung, res, rec: {"items": [{"id": 3, "v_final_ml": 107.0, "total_ml": 1.0, "area_cm2": 10.0}, {"id": 5, "v_final_ml": 103.0, "total_ml": 2.0, "area_cm2": 10.0}],
                                                                       "skipped": [{"id": 4, "why": "n_gt=0"}], "reg_mode": "identity"})
    res = V.run_cell(_cell(), KNOBS, fake.tmp / "out", fake.tmp / "w")
    by = {r["item_id"]: r for r in res["rows"]}
    assert by[7]["budget"]["total_ml"] == 1.0 and by[3]["budget"]["total_ml"] == 2.0 and by[4]["budget"] is None
    assert by[7]["budget"]["id"] == 3 and by[3]["budget"]["id"] == 5                              # the ground-truth id is kept as b_id
    # a budget list that does not belong to the items (wrong lengths) is an error note, never a silent attach
    monkeypatch.setattr(SB, "score_scene", lambda sd, rung, res, rec: {"items": [{"id": 3, "v_final_ml": 107.0, "total_ml": 1.0, "area_cm2": 10.0}], "skipped": [{"id": 4, "why": "n_gt=0"}]})
    res2 = V.run_cell(_cell(scene="s998012"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert all(r["budget"] is None for r in res2["rows"]) and "budget rows" in res2["budget_scene"]["budget_error"]
    # a row whose volume is not the item's own is dropped and counted
    monkeypatch.setattr(SB, "score_scene", lambda sd, rung, res, rec: {"items": [{"id": 3, "v_final_ml": 999.0, "total_ml": 1.0, "area_cm2": 10.0}, {"id": 5, "v_final_ml": 103.0, "total_ml": 2.0, "area_cm2": 10.0}],
                                                                       "skipped": [{"id": 4, "why": "n_gt=0"}]})
    res3 = V.run_cell(_cell(scene="s998013"), KNOBS, fake.tmp / "out", fake.tmp / "w")
    by3 = {r["item_id"]: r for r in res3["rows"]}
    assert by3[7]["budget"] is None and by3[3]["budget"] is not None and res3["budget_scene"]["budget_item_mismatch"] == 1


def test_the_sam_replay_entry_creates_the_directory_run_one_writes_its_lift_file_into(tmp_path, monkeypatch):
    """The real eval.volseg_run.run_one saves <root>/<tag>/<rung>/<set>/<scene>.lift.npz and does not create that directory (its own driver does): the first cluster batch of this entry died on it."""
    import types
    seen = {}

    def fake_run_one(sd, sset, rung, masks, dump, root, tag, kw_extra, ckpt, seg_dir, joint_base, joint_mm):
        out = Path(root) / tag / rung / sset
        assert out.is_dir(), f"{out} does not exist"
        seen.update(masks=masks, dump=str(dump), sset=sset, kw=dict(kw_extra))
        return {"kw": kw_extra, "items": []}

    fake_mod = types.ModuleType("eval.volseg_run")
    fake_mod.run_one = fake_run_one
    monkeypatch.setitem(sys.modules, "eval.volseg_run", fake_mod)
    cell = C.Cell("segbench_T0_ip_B_sam_stock", "segbench", "/x/s901000", "T0", "ip", "B", "sam", "/dump/T0", "stock", True, "DEV")
    r = V.run_sam(Path("/x/s901000"), cell, {"volume": "auto"}, tmp_path)
    assert seen == {"masks": "sam", "dump": "/dump/T0", "sset": "segbench", "kw": {"volume": "auto"}} and "kw" not in r
