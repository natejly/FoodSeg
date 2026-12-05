"""pipeline/eval/realsession_threevol.py: the three-volume readout of the real session (amendment A3 point 6; track MAIN/a3).

The cluster stage re-runs each cell's volume stage under the forced carve; what is tested here is everything around that call that can be tested without the cluster: the setting is forced and
restored, the identity check ties every item of the re-run to the chain's own number (and says why when it cannot), a cell writes one file and a failing cell an error row that the readout keeps, the
stage is a resumable stride like the chain's other stages, the collector brings the files back, the table joins the REGISTERED matcher's matched item with its three volumes (and leaves out, with a
reason, every row that cannot be trusted), and the chain scripts call the stage with the frozen arm of each capture tag.  The re-run itself (the real `run_meal` on real scans) is not exercised here: it
is checked by the cluster rehearsal listed in docs/REAL_SESSION_RUN.md section 11."""
from __future__ import annotations

import contextlib
import csv
import json
import os
import stat
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_driver as D  # noqa: E402
from eval import realsession_remote as RM  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from eval import realsession_threevol as T  # noqa: E402
from test_famm import FakeRunMeal, make_auto_root, make_scan  # noqa: E402
from test_realsession_driver import NO_A3, _frozen_all_arm, _scans_root  # noqa: E402
from test_realsession_score import synthetic_session  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------ fixtures
def chain(items, used=True):
    return {"status": "ok", "items": items, "support": {"carve": {"used": used, "why": "292 views, sigma 2.3 mm", "sigma_mm": 2.3, "margin_mm": 2.3, "mode": "auto"}}}


def citem(i, name, vol, env):
    """an item of the CHAIN's result file (converted by foodscan.main)"""
    return {"id": i, "name": name, "volume_ml": vol, "volume_pipeline_ml": vol, "volume_envelope_ml": env}


def ritem(i, carve, plane, env, carved=True, **kw):
    """a RAW run_meal item of the forced re-run, with the captured plane-closing volume and heights"""
    return {"id": i, "volume_ml": carve, "volume_plane_ml": plane, "volume_envelope_ml": env, "volume_carved_ml": carve if carved else None, "carve_raw_ml": carve - 4.0, "carve_model_ml": carve,
            "hidden_ml": 3.0, "footprint_cm2": 40.0, "height_mm": 30.0, "height_med_mm": 12.0, "height_mean_mm": 13.0, "kind": "single", **kw}


def write_chain(root: Path, arm: str, scan: str, body: dict, sset: str = "real") -> None:
    f = Path(root) / "runs" / arm / sset / f"{scan}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(body))


def make_lists(root: Path, cap: str, scans: list[str]) -> list[Path]:
    (root / "lists").mkdir(parents=True, exist_ok=True)
    dirs = [root.parent / "scans" / s for s in scans]
    (root / "lists" / f"{cap}.txt").write_text("".join(f"real\t{d}\n" for d in dirs))
    return dirs


def good_rerun(arm, cap, sset, sd, root, poses, work):
    """what a re-run of the chain's own cell returns: the forced carve equals the chain's volume where the gate chose carving"""
    j = json.loads((Path(root) / "runs" / arm / sset / f"{sd.name}.json").read_text())
    return {"items": [ritem(it["id"], it["volume_ml"], 0.9 * it["volume_ml"], it["volume_envelope_ml"]) for it in j["items"]], "support": {"carve": {"used": True, "why": "forced"}}}


# ------------------------------------------------------------------------------------------------------------ the forced carve and the keys
def test_the_raw_keys_are_the_ones_of_the_dual_study():
    from eval import corrfit_dual_real as CD
    from eval import szp_run as SZ
    assert T.RAW_KEYS == CD.ITEM_KEYS + SZ.CAPTURE_KEYS


def test_forced_carve_sets_the_volume_setting_for_the_calls_inside_and_restores_it(monkeypatch):
    from foodscan import main as M
    events = []

    @contextlib.contextmanager
    def fake_captures():
        events.append(("in", M.SETTINGS["volume"]))
        try:
            yield
        finally:
            events.append(("out", M.SETTINGS["volume"]))

    stub = types.ModuleType("eval.szp_run")
    stub.captures = fake_captures
    monkeypatch.setitem(sys.modules, "eval.szp_run", stub)
    assert M.SETTINGS["volume"] == "auto"                                                       # the chain's own setting
    with T.forced_carve():
        assert M.SETTINGS["volume"] == "carve"
    assert M.SETTINGS["volume"] == "auto" and events == [("in", "carve"), ("out", "carve")]     # the capture wrapper lives inside the forced setting
    with pytest.raises(RuntimeError):
        with T.forced_carve():
            raise RuntimeError("the re-run failed")
    assert M.SETTINGS["volume"] == "auto"


# ------------------------------------------------------------------------------------------------------------ the identity check of a cell
def test_identity_holds_where_the_gate_chose_carving_and_where_it_chose_plane_closing():
    res = chain([citem(0, "kiwi", 100.0, 120.0), citem(1, "potato", 250.0, 300.0)], used=True)
    raw = {"items": [ritem(0, 100.0, 90.0, 120.0), ritem(1, 250.0, 230.0, 300.0), ritem(7, 7.0, 6.0, 8.0)]}     # an item only the re-run has (the chain dropped it) is ignored
    items, chk = T.cell_items(res, raw)
    assert chk == {"n_chain": 2, "n_rerun": 3, "identity_ok": True}
    k = items[0]
    assert (k["stock_ml"], k["carve_ml"], k["plane_ml"], k["identity_ok"], k["carve_available"]) == (100.0, 100.0, 90.0, True, True)
    assert (k["height_med_mm"], k["footprint_cm2"], k["envelope_ml"], k["kind"], k["carve_raw_ml"], k["hidden_ml"]) == (12.0, 40.0, 120.0, "single", 96.0, 3.0)
    # the gate chose plane closing: the chain's number is the plane-closing volume, the forced carve is the OTHER number
    res = chain([citem(0, "kiwi", 90.0, 120.0)], used=False)
    items, chk = T.cell_items(res, {"items": [ritem(0, 110.0, 90.0, 120.0)]})
    assert chk["identity_ok"] and (items[0]["stock_ml"], items[0]["carve_ml"], items[0]["plane_ml"]) == (90.0, 110.0, 90.0)
    items, _ = T.cell_items(chain([citem(0, "kiwi", 100.0, 120.0)]), {"items": [ritem(0, 100.0, 90.0, 120.0, carved=False)]})
    assert items[0]["carve_available"] is False                                                                    # carving was not possible: the forced run fell back, and says so


@pytest.mark.parametrize("res,raw,why", [
    (chain([citem(0, "kiwi", 100.0, 120.0)]), {"items": [ritem(0, 101.0, 90.0, 120.0)]}, "forced carve"),             # the chain's volume is not the forced carve although the gate chose carving
    (chain([citem(0, "kiwi", 100.0, 120.0)], used=False), {"items": [ritem(0, 100.0, 90.0, 120.0)]}, "plane-closing"),   # gate chose plane closing but the chain's number is not the plane volume
    (chain([citem(0, "kiwi", 100.0, 120.0)]), {"items": [ritem(0, 100.0, 90.0, 130.0)]}, "envelope volume differs"),     # not the same lift
    (chain([citem(0, "kiwi", 100.0, 120.0), citem(1, "potato", 250.0, 300.0)]), {"items": [ritem(0, 100.0, 90.0, 120.0)]}, "not in the re-run"),
    (chain([citem(0, "kiwi", 100.0, 120.0)], used=None), {"items": [ritem(0, 100.0, 90.0, 120.0)]}, "no gate decision"),
])
def test_identity_failures_are_flagged_with_their_reason(res, raw, why):
    items, chk = T.cell_items(res, raw)
    assert chk["identity_ok"] is False and any(not i["identity_ok"] and why in i["identity_why"] for i in items)


def test_an_empty_rerun_or_chain_is_not_an_identity_pass():
    assert T.cell_items(chain([citem(0, "kiwi", 1.0, 2.0)]), {})[1]["identity_ok"] is False
    assert T.cell_items(chain([]), {"items": [ritem(0, 1.0, 1.0, 1.0)]})[1]["identity_ok"] is False


REAL_RUNS = REPO / "results" / "famm" / "real"


@pytest.mark.skipif(not (REAL_RUNS / "auto" / "runs" / "FROZEN1" / "real" / "20261017_212836_scan.json").exists(), reason="results/famm/real not present")
@pytest.mark.parametrize("sub", ["auto", "m"])
def test_the_identity_check_reads_the_files_the_real_runner_wrote(sub):
    """The field names the readout joins on (item id, volume_pipeline_ml, volume_envelope_ml, support.carve.used) are those of the committed result files of the two real scans, both orders: a re-run that
    reproduces the chain (the forced carve = the chain's volume, where the committed gate chose carving) passes, one envelope off by 1 % does not."""
    for scan in ("20261017_212836_scan", "20261017_213105_scan"):
        j = json.loads((REAL_RUNS / sub / "runs" / "FROZEN1" / "real" / f"{scan}.json").read_text())
        assert j["support"]["carve"]["used"] is True                                          # the committed gate chose carving on both real scans (docs/CORRECTION_REFIT.md F.3)
        raw = {"items": [ritem(it["id"], it["volume_pipeline_ml"], 0.9 * it["volume_envelope_ml"], it["volume_envelope_ml"]) for it in j["items"]]}
        items, chk = T.cell_items(j, raw)
        assert chk["identity_ok"] and chk["n_chain"] == len(j["items"]) == 2 and [i["stock_ml"] for i in items] == [it["volume_pipeline_ml"] for it in j["items"]]
        raw["items"][0]["volume_envelope_ml"] *= 1.01
        assert T.cell_items(j, raw)[1]["identity_ok"] is False


# ------------------------------------------------------------------------------------------------------------ the two re-runs: which inputs, under which setting
@pytest.fixture
def rerun_env(tmp_path, monkeypatch):
    """The chain's helpers replaced by recorders (the real ones need a scan, dumps and open3d): what is checked is WHICH inputs the re-run hands them and that the forced carve is on while they run."""
    from eval import famm_run as FAMM
    from eval import frozen_run as FR
    from foodscan import main as M
    seen: dict = {"volume_during": []}

    @contextlib.contextmanager
    def fake_captures():
        seen["captures"] = seen.get("captures", 0) + 1
        yield

    stub = types.ModuleType("eval.szp_run")
    stub.captures = fake_captures
    monkeypatch.setitem(sys.modules, "eval.szp_run", stub)

    def run_main(sd, cl, out, poses, names_fn, dump):
        seen["volume_during"].append(M.SETTINGS["volume"])
        seen["run_main"] = (sd, cl, out, poses, names_fn([]), dump)
        return {"items": []}, {"items": [ritem(0, 100.0, 90.0, 120.0)]}

    def run_main_masks(sd, cl, out, poses, msrc, names):
        seen["volume_during"].append(M.SETTINGS["volume"])
        seen["run_main_masks"] = (sd, cl, out, poses, msrc, names)
        return {"items": []}, {"items": [ritem(0, 100.0, 90.0, 120.0)]}

    monkeypatch.setattr(FR, "_run_main", run_main)
    monkeypatch.setattr(FR, "a5_name_list", lambda root, cap, scene: (["kiwi", "potato"], {"kiwi": 1, "potato": 1}, {}))
    monkeypatch.setattr(FR, "build_p8_dump", lambda a, b, out, names, counts: seen.update(p8=(a, b, out, names, counts)))
    monkeypatch.setattr(FAMM, "load_auto", lambda root, arm, sset, sd: ({"prompt_names": ["kiwi", "potato"]}, tmp_path / "masks_saved", None))
    monkeypatch.setattr(FAMM, "run_main_masks", run_main_masks)
    return seen, FAMM, tmp_path


def test_the_automatic_rerun_of_the_frozen_chain_uses_the_chains_own_name_set_and_dumps(rerun_env):
    seen, _, tmp = rerun_env
    root, work, sd = tmp / "root", tmp / "tv" / "work" / "automatic" / "FROZEN1" / "s1", tmp / "scans" / "s1"
    raw = T.rerun_automatic("FROZEN1", "G00", "real", sd, root, "arkit", work)
    assert raw["items"][0]["id"] == 0 and seen["volume_during"] == ["carve"] and seen["captures"] == 1
    a, b, out, names, counts = seen["p8"]
    assert (a, b, names, counts) == (root / "dump" / "G00" / "s1.npz", root / "dumpb" / "G00" / "s1.npz", ["kiwi", "potato"], {"kiwi": 1, "potato": 1}) and out == work / "dump_p8.npz"
    sd_, cl, out_, poses, names_fn_result, dump = seen["run_main"]
    assert (sd_, cl, out_, poses, dump) == (sd, work / "scan", work / "out", "arkit", work / "dump_p8.npz") and names_fn_result == [{"name": "kiwi"}, {"name": "potato"}]
    assert not work.exists() and not root.exists()                                                 # the work folder is removed and nothing is written under the chain's root
    from foodscan import main as M
    assert M.SETTINGS["volume"] == "auto"


def test_the_automatic_rerun_of_the_shipped_chain_uses_the_stored_8b_names_and_the_dump(rerun_env):
    seen, _, tmp = rerun_env
    root = tmp / "root"
    (root / "names8b" / "G00").mkdir(parents=True)
    (root / "names8b" / "G00" / "s1.json").write_text(json.dumps({"items": [{"name": "kiwi"}], "names": ["kiwi"]}))
    T.rerun_automatic("CAP", "G00", "real", tmp / "scans" / "s1", root, "arkit", tmp / "w")
    sd_, cl, out, poses, names, dump = seen["run_main"]
    assert names == [{"name": "kiwi"}] and dump == root / "dump" / "G00" / "s1.npz" and "p8" not in seen


def test_the_automatic_rerun_refuses_what_the_chain_could_not_run(rerun_env, monkeypatch):
    seen, _, tmp = rerun_env
    from eval import frozen_run as FR
    monkeypatch.setattr(FR, "a5_name_list", lambda root, cap, scene: ([], {}, {}))
    with pytest.raises(RuntimeError, match="no A5 names"):
        T.rerun_automatic("FROZEN1", "G00", "real", tmp / "scans" / "s1", tmp / "root", "arkit", tmp / "w")
    with pytest.raises(ValueError, match="frozen and the shipped chain"):
        T.rerun_automatic("GTM_T2", "G00", "real", tmp / "scans" / "s1", tmp / "root", "arkit", tmp / "w")
    assert seen["volume_during"] == []                                                              # nothing ran


def test_the_masks_first_rerun_gives_the_automatic_runs_saved_masks_and_prompt_names_first(rerun_env, monkeypatch):
    seen, FAMM, tmp = rerun_env
    root, work, sd = tmp / "root", tmp / "tv" / "work" / "masks-first" / "FROZEN1" / "s1", tmp / "scans" / "s1"
    raw = T.rerun_masks_first("FROZEN1", "G00", "real", sd, root, "arkit", work)
    assert raw["items"][0]["id"] == 0 and seen["volume_during"] == ["carve"]
    assert seen["run_main_masks"] == (sd, work / "scan", work / "out", "arkit", tmp / "masks_saved", ["kiwi", "potato"]) and not work.exists()
    monkeypatch.setattr(FAMM, "load_auto", lambda root, arm, sset, sd: (None, None, "no saved masks at x"))
    with pytest.raises(RuntimeError, match="no saved masks"):
        T.rerun_masks_first("FROZEN1", "G00", "real", sd, root, "arkit", work)


# ------------------------------------------------------------------------------------------------------------ end to end on a stand-in for run_meal
class FakeRef:
    def relative_height(self, pts):
        return np.linspace(0.004, 0.02, len(pts))


class VolRunMeal(FakeRunMeal):
    """run_meal stand-in whose item volumes follow the `volume` keyword like the real stage does: 'carve' (forced) -> the carved volume; 'auto' -> the carved volume when the gate is on, plane closing (0.9 x
    the envelope, the underside correction) when it is off.  It calls `self.item_volume_result` by attribute, so the capture wrappers of eval.szp_run (the real ones) see every item."""

    def __init__(self, gate_on: bool):
        super().__init__()
        self.gate_on = gate_on

    def item_volume_result(self, volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        return {"volume_envelope_ml": volume_envelope_ml, "volume_ml": 0.9 * volume_envelope_ml if carved_ml is None else carved_ml, "volume_carved_ml": carved_ml}

    def run(self, scan_dir, *a, **kw):
        base = super().run(scan_dir, *a, **kw)                                                        # masks, lift file, names, recorder
        mode = kw.get("volume", "auto")
        on = mode == "carve" or (mode == "auto" and self.gate_on)
        items = []
        for it, carve in zip(base["items"], (100.0, 250.0)):
            r = self.item_volume_result(it["volume_envelope_ml"], np.zeros((5, 3)), FakeRef(), it["name"], "single", carved_ml=carve if on else None)
            items.append({**it, **r, "carve_raw_ml": None if not on else carve - 4.0, "carve_model_ml": None if not on else carve, "hidden_ml": 3.0 if on else None})            # like run_meal: the whole item_volume_result dict
        base["items"] = items
        base["support"]["carve"] = {"used": on, "why": f"fake gate {mode}", "sigma_mm": 2.3, "margin_mm": 2.3, "mode": mode}
        return base


@pytest.fixture
def vol_fake(monkeypatch):
    def install(gate_on):
        import foodscan
        import foodscan.main as M
        fm = VolRunMeal(gate_on)
        monkeypatch.setitem(sys.modules, "foodscan.run_meal", fm)
        monkeypatch.setattr(foodscan, "run_meal", fm, raising=False)
        monkeypatch.setattr(M, "render_overlay", lambda *a, **k: None)
        return fm
    return install


@pytest.mark.parametrize("gate_on", [True, False])
def test_end_to_end_on_a_stand_in_for_run_meal_both_orders(tmp_path, vol_fake, gate_on):
    """The REAL cell code (`frozen_run.run_shipped`, `famm_run.run_shipped_m`, `foodscan.main.run`, `forced_carve`, `szp_run.captures`, the identity check, the stage) on a run_meal that obeys the `volume`
    keyword: the chain's cell is produced in both orders, the stage re-runs them under the forced carve, and the three volumes come out tied to the chain's number (gate on: stock = forced carve;
    gate off: stock = plane closing and the forced carve is the other number)."""
    from eval import famm_run as FM
    from eval import frozen_run as FR
    fm = vol_fake(gate_on)
    sd = make_scan(tmp_path)
    root = make_auto_root(tmp_path, sd, cap="G00")
    res_a = FR.run_shipped("CAP", "G00", "segbench", sd, root, "arkit")
    auto, msrc, why = FM.load_auto(root, "CAP", "segbench", sd)
    assert why is None
    m_root = tmp_path / "m"
    (m_root / "lists").mkdir(parents=True)
    res_m = FM.run_shipped_m("CAP", "G00", "segbench", sd, m_root, root, "arkit", auto, msrc)
    chain_calls = len(fm.calls)
    assert [i["volume_ml"] for i in res_a["items"]] == ([100.0, 250.0] if gate_on else [99.0, 234.0]) and res_a["support"]["carve"]["used"] is gate_on
    tv = tmp_path / "tv"
    snap = lambda r: sorted((str(p), p.stat().st_mtime_ns) for p in Path(r).rglob("*"))      # noqa: E731
    before = (snap(root), snap(m_root))
    n = T.stage_tv(root, m_root, tv, ["CAP"], "G00", "arkit", 0, 1)
    assert n == {"cells": 2, "done_before": 0, "ok": 2, "skipped": 0, "error": 0, "identity_failed": 0}, n
    assert (snap(root), snap(m_root)) == before                                                  # the chain's two roots are only READ: no file added, none touched
    assert not (tv / "work" / "automatic" / "CAP" / "s1").exists() and not (tv / "work" / "masks-first" / "CAP" / "s1").exists()        # the work folders are removed
    assert len(fm.calls) == chain_calls + 2 and all(c["kw"].get("volume") == "carve" for c in fm.calls[chain_calls:])                  # the re-runs, and only they, forced the carve
    assert all(c["kw"].get("volume", "auto") == "auto" for c in fm.calls[:chain_calls])
    from foodscan import main as M
    assert M.SETTINGS["volume"] == "auto"
    for order, res in (("automatic", res_a), ("masks-first", res_m)):
        rec = json.loads((tv / order / "CAP" / "segbench" / "s1.json").read_text())
        assert rec["status"] == "ok" and rec["identity_ok"] is True and rec["gate_stock"]["used"] is gate_on and rec["gate_forced"]["used"] is True
        k = {i["name"]: i for i in rec["items"]}["kiwi"]
        assert (k["stock_ml"], k["carve_ml"], k["plane_ml"]) == ((100.0, 100.0, 99.0) if gate_on else (99.0, 100.0, 99.0))               # the three volumes of the SAME run
        assert k["envelope_ml"] == 110.0 and k["carve_available"] is True and k["height_med_mm"] == pytest.approx(12.0) and k["carve_raw_ml"] == 96.0
        assert [i["stock_ml"] for i in rec["items"]] == [i["volume_ml"] for i in res["items"]]                                           # the chain's numbers, read back


def test_end_to_end_a_cell_whose_rerun_does_not_reproduce_the_chain_is_flagged(tmp_path, vol_fake):
    from eval import famm_run as FM
    from eval import frozen_run as FR
    fm = vol_fake(True)
    sd = make_scan(tmp_path)
    root = make_auto_root(tmp_path, sd, cap="G00")
    FR.run_shipped("CAP", "G00", "segbench", sd, root, "arkit")
    m_root = tmp_path / "m"
    (m_root / "lists").mkdir(parents=True)
    auto, msrc, _ = FM.load_auto(root, "CAP", "segbench", sd)
    FM.run_shipped_m("CAP", "G00", "segbench", sd, m_root, root, "arkit", auto, msrc)
    # another GPU type or another code state would move the lift: the re-run's envelope differs from the chain's
    orig_item = fm.item_volume_result
    fm.item_volume_result = lambda env, pts, ref, name, kind=None, carved_ml=None: orig_item(env * 1.01 if carved_ml is not None else env, pts, ref, name, kind, carved_ml)
    n = T.stage_tv(root, m_root, tmp_path / "tv", ["CAP"], "G00", "arkit", 0, 1)
    assert n["ok"] == 2 and n["identity_failed"] == 2


# ------------------------------------------------------------------------------------------------------------ one cell and the stage
def test_run_cell_reads_the_chains_result_of_its_order_and_writes_one_file(tmp_path):
    root, m_root, tv = tmp_path / "root", tmp_path / "root_m", tmp_path / "root_tv"
    (sd,) = make_lists(root, "G00", ["s1"])
    write_chain(root, "FROZEN1", "s1", chain([citem(0, "kiwi", 100.0, 120.0)]))
    write_chain(m_root, "FROZEN1", "s1", chain([citem(0, "kiwi", 105.0, 121.0)]))                    # the masks-first result of the same scan differs
    seen = []

    def rerun(arm, cap, sset, sd_, root_, poses, work):
        seen.append((arm, cap, sset, sd_.name, Path(root_), poses, Path(work)))
        j = json.loads((Path(root_) / "runs" / arm / sset / f"{sd_.name}.json").read_text())
        return {"items": [ritem(0, 100.0, 90.0, 120.0)], "support": {"carve": {"used": True}}} if "100" in json.dumps(j) else {"items": [ritem(0, 105.0, 95.0, 121.0)], "support": {"carve": {"used": True}}}

    rec_a = T.run_cell("automatic", "FROZEN1", "G00", "real", sd, root, m_root, tv, "arkit", rerun=rerun)
    assert rec_a["status"] == "ok" and rec_a["identity_ok"] and rec_a["items"][0]["stock_ml"] == 100.0
    assert (tv / "automatic" / "FROZEN1" / "real" / "s1.json").exists() and json.loads((tv / "automatic" / "FROZEN1" / "real" / "s1.json").read_text()) == json.loads(json.dumps(rec_a))
    assert rec_a["gate_stock"]["used"] is True and rec_a["gate_stock"]["sigma_mm"] == 2.3 and rec_a["chain_result"].endswith("root/runs/FROZEN1/real/s1.json")
    # the masks-first cell reads the masks-first result for the stock volume, but the re-run's INPUTS (names, dumps, saved masks) are the automatic root's
    rerun_m = lambda *a: {"items": [ritem(0, 105.0, 95.0, 121.0)], "support": {"carve": {"used": True}}}      # noqa: E731
    rec_m = T.run_cell("masks-first", "FROZEN1", "G00", "real", sd, root, m_root, tv, "arkit", rerun=rerun_m)
    assert rec_m["status"] == "ok" and rec_m["items"][0]["stock_ml"] == 105.0 and rec_m["chain_result"].endswith("root_m/runs/FROZEN1/real/s1.json")
    assert seen[0][4] == root and seen[0][6] == tv / "work" / "automatic" / "FROZEN1" / "s1" and seen[0][5] == "arkit"          # nothing is written under the chain's roots


def test_run_cell_skips_what_the_chain_has_nothing_to_read_in_and_keeps_the_reason(tmp_path):
    root, m_root, tv = tmp_path / "root", tmp_path / "root_m", tmp_path / "root_tv"
    sds = make_lists(root, "G00", ["a", "b", "c", "d"])
    write_chain(root, "FROZEN1", "b", {"scene": "b", "error": "RuntimeError('pipeline failed')", "tb": "x"})
    write_chain(root, "FROZEN1", "c", {"scene": "c", "status": "naming_failed", "items": []})
    write_chain(root, "FROZEN1", "d", chain([citem(0, "kiwi", 1.0, 2.0)]))
    boom = lambda *a: (_ for _ in ()).throw(AssertionError("the re-run must not be called for a skipped cell"))      # noqa: E731
    reasons = {}
    for sd in sds[:3]:
        rec = T.run_cell("automatic", "FROZEN1", "G00", "real", sd, root, m_root, tv, "arkit", rerun=boom)
        assert rec["status"] == "skipped"
        reasons[sd.name] = rec["reason"]
    assert "absent" in reasons["a"] and "error row" in reasons["b"] and "kept no item" in reasons["c"] and "naming_failed" in reasons["c"]
    with pytest.raises(RuntimeError):                                                                                   # an exception of the re-run is the caller's to record
        T.run_cell("automatic", "FROZEN1", "G00", "real", sds[3], root, m_root, tv, "arkit", rerun=lambda *a: (_ for _ in ()).throw(RuntimeError("out of memory")))


def test_stage_tv_is_a_resumable_stride_that_records_a_failing_cell_and_goes_on(tmp_path, monkeypatch, capsys):
    root, m_root, tv = tmp_path / "root", tmp_path / "root_m", tmp_path / "root_tv"
    scans = ["s1", "s2", "s3"]
    make_lists(root, "G00", scans)
    for s in scans:
        write_chain(root, "FROZEN1", s, chain([citem(0, "kiwi", 100.0, 120.0)]))
        write_chain(m_root, "FROZEN1", s, chain([citem(0, "kiwi", 100.0, 120.0)]))
    failing = {"s2"}
    calls = []

    def rerun(arm, cap, sset, sd, root_, poses, work):
        calls.append(sd.name)
        if sd.name in failing:
            raise RuntimeError("killed")
        return good_rerun(arm, cap, sset, sd, root_, poses, work)

    monkeypatch.setitem(T.RERUN, "automatic", rerun)
    monkeypatch.setitem(T.RERUN, "masks-first", rerun)
    n = T.stage_tv(root, m_root, tv, ["FROZEN1"], "G00", "arkit", 0, 1)
    assert n == {"cells": 6, "done_before": 0, "ok": 4, "skipped": 0, "error": 2, "identity_failed": 0}
    err = json.loads((tv / "automatic" / "FROZEN1" / "real" / "s2.json").read_text())
    assert err["status"] == "error" and "killed" in err["error"] and (tv / "masks-first" / "FROZEN1" / "real" / "s3.json").exists()
    assert "tv automatic FROZEN1 G00 s1 ok" in capsys.readouterr().out
    # again: everything is done (an error row is a result and stays); retry-errors redoes only the error rows
    calls.clear()
    assert T.stage_tv(root, m_root, tv, ["FROZEN1"], "G00", "arkit", 0, 1)["done_before"] == 6 and calls == []
    failing.clear()
    n3 = T.stage_tv(root, m_root, tv, ["FROZEN1"], "G00", "arkit", 0, 1, retry_errors=True)
    assert n3["ok"] == 2 and n3["done_before"] == 4 and sorted(calls) == ["s2", "s2"]
    assert json.loads((tv / "automatic" / "FROZEN1" / "real" / "s2.json").read_text())["status"] == "ok"
    # shards: every cell is in exactly one shard
    tv2 = tmp_path / "root_tv2"
    calls.clear()
    for shard in range(4):
        T.stage_tv(root, m_root, tv2, ["FROZEN1"], "G00", "arkit", shard, 4)
    assert sorted(calls) == sorted(scans * 2) and len(list(tv2.glob("*/FROZEN1/real/*.json"))) == 6


def test_stage_tv_counts_a_cell_that_fails_the_identity_check(tmp_path, monkeypatch):
    root, m_root, tv = tmp_path / "root", tmp_path / "root_m", tmp_path / "root_tv"
    make_lists(root, "G00", ["s1"])
    write_chain(root, "FROZEN1", "s1", chain([citem(0, "kiwi", 100.0, 120.0)]))
    write_chain(m_root, "FROZEN1", "s1", chain([citem(0, "kiwi", 100.0, 120.0)]))
    monkeypatch.setitem(T.RERUN, "automatic", lambda *a: {"items": [ritem(0, 99.0, 90.0, 120.0)]})            # a re-run that does not reproduce the chain's number
    monkeypatch.setitem(T.RERUN, "masks-first", good_rerun)
    n = T.stage_tv(root, m_root, tv, ["FROZEN1"], "G00", "arkit", 0, 1)
    assert n["ok"] == 2 and n["identity_failed"] == 1
    assert json.loads((tv / "automatic" / "FROZEN1" / "real" / "s1.json").read_text())["identity_ok"] is False


def test_the_cli_refuses_the_chains_own_root_as_the_readout_root(tmp_path):
    root = tmp_path / "root"
    make_lists(root, "G00", ["s1"])
    with pytest.raises(SystemExit):
        T.main(["run", "--root", str(root), "--m-root", str(tmp_path / "root_m"), "--tv-root", str(root), "--arms", "FROZEN1", "--cap", "G00"])


# ------------------------------------------------------------------------------------------------------------ the collector
def test_the_collector_brings_the_readout_files_back_and_not_the_work_folder(tmp_path):
    root, m_root, tv, out = tmp_path / "root", tmp_path / "root_m", tmp_path / "root_tv", tmp_path / "fetch"
    (root / "lists").mkdir(parents=True)
    (m_root / "runs").mkdir(parents=True)
    for rel in ("automatic/FROZEN1/real/s1.json", "masks-first/SEG/real/s2.json", "work/automatic/FROZEN1/s1/x.json", "work/masks-first/SEG/s2/scan/y.json", "automatic/FROZEN1/real/s1.lift.npz"):
        f = tv / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("{}")
    assert RM.collect_tv(tv, out) == 2
    got = sorted(str(p.relative_to(out / "tv")) for p in (out / "tv").rglob("*.json"))
    assert got == ["automatic/FROZEN1/real/s1.json", "masks-first/SEG/real/s2.json"]
    assert RM.collect_tv(None, out) == 0 and not list((out / "tv").rglob("*.json"))                      # no readout root: the folder is empty, never stale
    s = RM.collect(root, m_root, out, tmp_path / "logs", [], ["G00"], tv)
    assert (out / "DONE").exists() and (out / "tv" / "automatic" / "FROZEN1" / "real" / "s1.json").exists() and s["scans"] == 0
    RM.collect(root, m_root, out, tmp_path / "logs", [], ["G00"])                                          # the old signature still works
    assert not list((out / "tv").rglob("*.json"))


# ------------------------------------------------------------------------------------------------------------ the table
def build_fetch(tmp_path, plates=3):
    """a synthetic session (guided scans 0 / +1 / +2 % off the truth, one free scan +5 %), the chain's result files of both orders, and the readout files of the frozen pipeline."""
    ip, sp, rp = synthetic_session(tmp_path, g_err=1.0, f_err=5.0, plates=plates)
    fetch = tmp_path / "fetch"
    for r in ("root", "root_m"):
        _frozen_all_arm(fetch / r, rp)
        for f in (fetch / r / "runs").glob("*/*/*.json"):
            j = json.loads(f.read_text())
            for it in j["items"]:
                it["volume_envelope_ml"] = it["volume_ml"] * 1.2
            j["support"]["carve"].update(sigma_mm=2.3, margin_mm=2.3, mode="auto")
            f.write_text(json.dumps(j))
    session = R.validate_session(ip, sp, None, _scans_root(tmp_path, sp))
    assert session["errors"] == []
    return session, fetch, ip, sp


def make_tv(session, fetch, rerun=good_rerun):
    for sc in session["scans"]:
        arm = T.ARM_OF_MODE[sc["mode"]]
        for order in T.ORDERS:
            T.run_cell(order, arm, "G00" if sc["mode"] == "guided" else "F00", "real", Path(sc["scan_folder"]), fetch / "root", fetch / "root_m", fetch / "tv", "arkit", rerun=rerun)


def test_the_table_joins_the_matched_item_with_its_three_volumes(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    out = tmp_path / "out"
    res = T.write_readout(session, fetch, out, "synthetic", boot=300, seed=1, primary_order="masks-first")
    rows = res["rows"]
    assert len(rows) == 3 * 2 * 4 * 2 and {r["status"] for r in rows} == {"ok"} and all(r["identity_ok"] for r in rows)
    r0 = next(r for r in rows if r["order"] == "masks-first" and r["mode"] == "guided" and r["repeat"] == 2)
    assert r0["carve_ml"] == pytest.approx(r0["stock_ml"]) and r0["plane_ml"] == pytest.approx(0.9 * r0["stock_ml"]) and r0["gate_estimator"] == "carve" and r0["sigma_mm"] == 2.3
    assert r0["err_stock_pct"] == pytest.approx(1.0, abs=0.01) and r0["err_carve_pct"] == pytest.approx(1.0, abs=0.01) and r0["err_plane_pct"] == pytest.approx(0.9 * 1.01 * 100 - 100, abs=0.01)
    s = res["summary"]["cells"]
    for order in T.ORDERS:
        g = {e: s[f"{order}/guided/{e}"] for e in ("stock", "carve", "plane")}
        f = {e: s[f"{order}/free/{e}"] for e in ("stock", "carve", "plane")}
        assert g["stock"]["n_items"] == 6 and g["stock"]["n_plates"] == 3 and f["stock"]["n_items"] == 6
        assert g["stock"]["signed_mean"]["est"] == pytest.approx(1.0, abs=0.01) and g["carve"]["signed_mean"]["est"] == pytest.approx(1.0, abs=0.01)
        assert g["plane"]["signed_mean"]["est"] == pytest.approx(0.9 * 1.01 * 100 - 100, abs=0.01) and g["plane"]["abs_median"]["est"] == pytest.approx(9.1, abs=0.01)
        assert f["stock"]["signed_mean"]["est"] == pytest.approx(5.0, abs=0.01) and f["plane"]["signed_mean"]["est"] == pytest.approx(0.9 * 1.05 * 100 - 100, abs=0.01)
    assert res["summary"]["counts"]["masks-first/guided"]["gate_carve"] == 18 and res["summary"]["counts"]["masks-first/guided"]["gate_plane_closing"] == 0
    md = (out / "THREE_VOLUMES.md").read_text()
    assert "no claim attached" in md and "## masks-first order (primary order (A3))" in md and "## automatic order (sensitivity order (A3))" in md and "exploratory" in md
    lines = list(csv.DictReader((out / "three_volumes.csv").open()))
    assert len(lines) == 48 and set(T.ROW_FIELDS) >= {"stock_ml", "carve_ml", "plane_ml", "height_med_mm", "identity_ok", "status", "abs_err_stock_pct", "abs_err_carve_pct", "abs_err_plane_pct"}
    assert float(lines[0]["abs_err_plane_pct"]) == pytest.approx(abs(float(lines[0]["err_plane_pct"])))                 # the signed and the absolute error of every estimator are columns
    assert json.loads((out / "three_volumes.json").read_text())["counts"]["automatic/free"]["used"] == 6


def test_a_row_that_cannot_be_trusted_is_kept_with_its_reason_and_left_out_of_the_summary(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    folders = [s["scan_folder"] for s in session["scans"] if s["mode"] == "guided"]
    tvf = lambda order, arm, scan: next((fetch / "tv" / order / arm).glob(f"*/{scan}.json"))      # noqa: E731
    tvf("automatic", "FROZEN1", folders[0]).unlink()                                                # readout missing
    j = json.loads(tvf("automatic", "FROZEN1", folders[1]).read_text())
    j["items"][0]["identity_ok"], j["items"][0]["identity_why"] = False, "envelope volume differs"       # identity failed (one item of the cell)
    tvf("automatic", "FROZEN1", folders[1]).write_text(json.dumps(j))
    tvf("automatic", "FROZEN1", folders[2]).write_text(json.dumps({"scan": folders[2], "status": "error", "error": "RuntimeError('killed')"}))
    tvf("automatic", "FROZEN1", folders[3]).write_text(json.dumps({"scan": folders[3], "status": "skipped", "reason": "the chain's cell is an error row"}))
    j = json.loads(tvf("automatic", "FROZEN1", folders[4]).read_text())
    j["items"][0]["stock_ml"] += 5.0                                                                 # a readout row that is not the matched item's (stock volume differs)
    tvf("automatic", "FROZEN1", folders[4]).write_text(json.dumps(j))
    rows = T.readout_rows(session, fetch)
    by = lambda scan, order="automatic": [r for r in rows if r["scan_folder"] == scan and r["order"] == order]      # noqa: E731
    assert {r["status"] for r in by(folders[0])} == {"readout missing (no tv file)"}
    assert any(r["status"].startswith("identity check failed: envelope volume differs") for r in by(folders[1])) and any(r["status"] == "ok" for r in by(folders[1]))
    assert all(r["status"].startswith("readout error: RuntimeError") for r in by(folders[2])) and all(r["status"].startswith("readout skipped: the chain's cell is an error row") for r in by(folders[3]))
    assert any(r["status"].startswith("readout row does not belong") for r in by(folders[4]))
    assert all(r["status"] == "ok" for r in by(folders[0], "masks-first"))                           # the other order is untouched
    for r in rows:
        if r["status"] != "ok":
            assert r["stock_ml"] is None or r["carve_ml"] is None or r["status"].startswith(("identity", "readout row"))
    summ = T.summarize(rows, 100, 1)
    k = summ["counts"]["automatic/guided"]
    assert k["rows"] == 18 and k["readout_missing_or_skipped_or_error"] == 6 and k["identity_failed"] == 2 and k["used"] == 18 - 8
    # the volumes of the left-out rows do not reach the summary: the six remaining guided scans of the other plates still give +1 % for the shipped gate
    assert summ["cells"]["automatic/guided/stock"]["signed_mean"]["est"] == pytest.approx(1.0, abs=0.5)


def test_no_result_and_item_not_found_are_rows_with_their_status(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    folders = [s["scan_folder"] for s in session["scans"] if s["mode"] == "guided"]
    next((fetch / "root" / "runs" / "FROZEN1").glob(f"*/{folders[0]}.json")).unlink()                          # the chain has no result for this scan
    f = next((fetch / "root" / "runs" / "FROZEN1").glob(f"*/{folders[1]}.json"))
    j = json.loads(f.read_text())
    j["items"] = j["items"][:1]                                                                                # the pipeline missed one item of the scan
    f.write_text(json.dumps(j))
    rows = T.readout_rows(session, fetch)
    a = [r for r in rows if r["order"] == "automatic"]
    assert {r["status"] for r in a if r["scan_folder"] == folders[0]} == {"no result"}
    assert sorted(r["status"] for r in a if r["scan_folder"] == folders[1]) == ["item not found", "ok"]
    assert all(r["err_stock_pct"] is None and r["err_plane_pct"] is None for r in a if r["scan_folder"] == folders[0])


def test_the_table_command_line(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    out = tmp_path / "out_cli"
    assert T.main(["table", "--fetch", str(fetch), "--items", str(ip), "--scans", str(sp), "--scans-root", str(_scans_root(tmp_path, sp)), "--out", str(out), "--boot", "100",
                   "--primary-order", "masks-first"]) == 0
    assert (out / "THREE_VOLUMES.md").exists() and len(list(csv.DictReader((out / "three_volumes.csv").open()))) == 48


# ------------------------------------------------------------------------------------------------------------ the two policy arms of amendment A7
def test_the_frozen_parameters_of_the_policy_arms_are_the_values_the_study_fitted():
    deployed = json.loads((REPO / "results" / "sizepolicy" / "deployed_params.json").read_text())
    assert T.POLICY_PARAMS["P3"]["tau"] == deployed["P3"]["tau"] == 80.0 and T.POLICY_PARAMS["P5"]["h"] == deployed["P5"]["h"] == 20.0 and deployed["P3"]["n"] == deployed["P5"]["n"] == 3673
    assert [(e, c) for e, _, c in T.ESTIMATORS[3:5]] == [("p3", "err_p3_pct"), ("p5", "err_p5_pct")]                 # the two A7 rows; the two A8 rows (e3, e4) follow them


@pytest.mark.parametrize("stock,carve,plane,h,p3,p5", [
    (100.0, 79.99, 70.0, 30.0, 70.0, 100.0),        # forced carve just below 80: plane closing (P3); the height is above 20: the shipped volume (P5)
    (100.0, 80.0, 70.0, 30.0, 100.0, 100.0),        # exactly 80 mL: the shipped volume (the switch is "below")
    (260.0, 262.0, 250.0, 40.0, 260.0, 260.0),      # a large item: the shipped volume under both
    (100.0, 120.0, 70.0, 19.99, 100.0, 70.0),       # height just below 20 mm: plane closing (P5)
    (100.0, 120.0, 70.0, 20.0, 100.0, 100.0),       # exactly 20 mm: the shipped volume
    (50.0, None, 40.0, None, 40.0, 50.0),           # no forced-carve volume: replaced by the shipped one (50 < 80: plane closing); no height: the shipped volume
    (50.0, 45.0, None, 5.0, 50.0, 50.0),            # no plane-closing volume: replaced by the shipped one, so both switches give the shipped volume
    (0.4, 0.3, 0.2, 3.0, 1.0, 1.0),                 # everything is floored at 1 mL
    (60.0, float("nan"), 55.0, float("inf"), 55.0, 60.0),   # non-finite values are treated like missing ones
])
def test_each_policy_switches_on_its_own_quantity_and_follows_the_studys_rules(stock, carve, plane, h, p3, p5):
    assert T.policy_volumes(stock, carve, plane, h) == pytest.approx((p3, p5))


def test_the_policies_are_applied_through_the_studys_function_not_re_implemented(monkeypatch):
    from eval import size_policy as SP
    calls = []
    real = SP.apply

    def spy(policy, params, vs, vc, vp, hmed=None):
        calls.append((policy, dict(params), list(vs), list(vc), list(vp), None if hmed is None else list(hmed)))
        return real(policy, params, vs, vc, vp, hmed)
    monkeypatch.setattr(SP, "apply", spy)
    assert T.policy_volumes(100.0, 70.0, 60.0, 30.0) == (60.0, 100.0)
    assert [c[0] for c in calls] == ["P3", "P5"] and calls[0][1] == {"tau": 80.0} and calls[1][1] == {"h": 20.0}
    assert calls[1][5] == [30.0] and calls[0][2:5] == ([100.0], [70.0], [60.0])


def test_the_readout_rows_carry_the_policy_volumes_and_their_errors_and_the_older_columns_do_not_move(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    before = T.readout_rows(session, fetch)
    folders = [s["scan_folder"] for s in session["scans"] if s["mode"] == "guided"]
    f = next((fetch / "tv" / "automatic" / "FROZEN1").glob(f"*/{folders[0]}.json"))
    j = json.loads(f.read_text())
    j["items"][0]["carve_ml"], j["items"][0]["height_med_mm"] = 60.0, 25.0                  # item 0 of this cell: a forced carve below 80 mL, a height above 20 mm
    j["items"][1]["height_med_mm"] = None                                                   # item 1: no height
    f.write_text(json.dumps(j))
    rows = T.readout_rows(session, fetch)
    assert len(rows) == len(before)
    edited = lambda r: r["scan_folder"] == folders[0] and r["order"] == "automatic"          # noqa: E731
    for r, b in zip(rows, before):                                                          # every column that existed before is the same, but in the edited cell
        if not edited(r):
            assert {k: v for k, v in r.items() if k in b} == {k: v for k, v in b.items()}
        else:
            assert all(r[k] == b[k] for k in ("stock_ml", "plane_ml", "err_stock_pct", "err_plane_pct", "status", "item_id"))
    r0 = [r for r in rows if edited(r)]
    ok = [r for r in r0 if r["status"] == "ok"]
    assert ok and all(r["p3_ml"] is not None and r["p5_ml"] is not None for r in ok)
    for r in ok:
        want3, want5 = T.policy_volumes(r["stock_ml"], r["carve_ml"], r["plane_ml"], r["height_med_mm"])
        assert (r["p3_ml"], r["p5_ml"]) == (want3, want5)
        assert r["err_p3_pct"] == pytest.approx(100.0 * (want3 - r["vol_truth_ml"]) / r["vol_truth_ml"]) and r["abs_err_p5_pct"] == pytest.approx(abs(r["err_p5_pct"]))
    # the synthetic items have a median height of 12 mm: P5 = plane closing everywhere except where a height above 20 mm or none was given; the volumes are above 80 mL: P3 = the shipped volume except for the edited item
    other = [r for r in rows if r["status"] == "ok" and not edited(r)]
    assert all(r["p5_ml"] == pytest.approx(r["plane_ml"]) and r["p3_ml"] == pytest.approx(r["stock_ml"]) for r in other)
    nothing = [r for r in rows if r["status"] != "ok"]
    assert all(r["p3_ml"] is None and r["err_p3_pct"] is None for r in nothing)


def test_the_policy_arms_are_in_the_csv_the_json_and_the_text_labelled_as_descriptive(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    out = tmp_path / "out"
    res = T.write_readout(session, fetch, out, "synthetic", boot=200, seed=1, primary_order="masks-first")
    lines = list(csv.DictReader((out / "three_volumes.csv").open()))
    assert set(lines[0]) >= {"p3_ml", "p5_ml", "err_p3_pct", "err_p5_pct", "abs_err_p3_pct", "abs_err_p5_pct"} and all(float(r["p5_ml"]) == pytest.approx(0.9 * float(r["stock_ml"])) for r in lines)
    cells = json.loads((out / "three_volumes.json").read_text())["cells"]
    for order in T.ORDERS:
        for mode in ("guided", "free"):
            for est in ("stock", "carve", "plane", "p3", "p5"):
                assert cells[f"{order}/{mode}/{est}"]["n_items"] > 0
            assert cells[f"{order}/{mode}/p3"]["signed_mean"]["est"] == pytest.approx(cells[f"{order}/{mode}/stock"]["signed_mean"]["est"])           # the items are above 80 mL: P3 is the shipped volume
            assert cells[f"{order}/{mode}/p5"]["signed_mean"]["est"] == pytest.approx(cells[f"{order}/{mode}/plane"]["signed_mean"]["est"])           # the median height of the synthetic items is 12 mm: P5 is plane closing
    md = (out / "THREE_VOLUMES.md").read_text()
    assert "P3 size switch, tau = 80 mL (A7)" in md and "P5 height switch, h = 20 mm (A7)" in md and "amendment A7" in md
    assert "not adopted by the development study" in md and "descriptive secondary arms: signed and absolute error per item next to the shipped volume, no claim, no band" in md


def test_p3_equals_the_shipped_volume_wherever_the_forced_carve_volume_is_80_ml_or_more_on_the_rehearsal_rows():
    """The committed rehearsal readout (the two real scans, both orders; references are weighed mass over handbook density): P3 is the shipped volume in every row whose forced-carve volume is 80 mL or more and the
    plane-closing volume in the rows below; P5 is the shipped volume in every row (the median heights are 26 to 41 mm)."""
    f = REPO / "results" / "realsession" / "a3_tv_rehearsal" / "three_volumes.csv"
    if not f.is_file():
        pytest.skip("rehearsal readout not available")
    rows = list(csv.DictReader(f.open()))
    assert len(rows) == 8
    below = []
    for r in rows:
        p3, p5 = T.policy_volumes(float(r["stock_ml"]), float(r["carve_ml"]), float(r["plane_ml"]), float(r["height_med_mm"]))
        if float(r["carve_ml"]) >= 80.0:
            assert p3 == pytest.approx(float(r["stock_ml"]))
        else:
            below.append((r["order"], r["scan_folder"], r["food_name"]))
            assert p3 == pytest.approx(float(r["plane_ml"]))
        assert p5 == pytest.approx(float(r["stock_ml"]))
    assert below == [("automatic", "20261017_213105_scan", "kiwi")]                           # the one row in which carving gave less than 80 mL for a food whose reference volume is 90.5 mL


# ------------------------------------------------------------------------------------------------------------ the driver's hook
def test_the_scoring_writes_the_readout_next_to_the_tables_and_says_when_it_could_not(tmp_path, monkeypatch):
    session, fetch, ip, sp = build_fetch(tmp_path)
    root = _scans_root(tmp_path, sp)
    a3 = {"registered": True, "primary": "masks-first", "primary_order": "masks-first", "primary_pipeline": "FROZEN1", "family": "frozen", "mode": "guided", "message": "ok"}
    # no readout files: the registered tables are produced, SUMMARY.md says so
    D.run_scoring(tmp_path, tmp_path / "o1", fetch, root, tmp_path / "log.md", "t", 100, 1, a3, None, ip, sp, None, None)
    md1 = (tmp_path / "o1" / "SUMMARY.md").read_text()
    assert "Three-volume readout" in md1 and "NOT PRODUCED" in md1 and not (tmp_path / "o1" / "THREE_VOLUMES.md").exists() and (tmp_path / "o1" / "tables" / "frozen" / "masks-first" / "tables.md").exists()
    # with the files: the readout is written and announced
    make_tv(session, fetch)
    D.run_scoring(tmp_path, tmp_path / "o2", fetch, root, tmp_path / "log.md", "t", 100, 1, a3, None, ip, sp, None, None)
    md2 = (tmp_path / "o2" / "SUMMARY.md").read_text()
    assert "`THREE_VOLUMES.md` and `three_volumes.csv`" in md2 and "48 rows, 48 with all three volumes" in md2 and "primary order (A3)" in (tmp_path / "o2" / "THREE_VOLUMES.md").read_text()
    # a failure of the readout never stops the registered tables
    monkeypatch.setattr(T, "write_readout", lambda *a, **k: (_ for _ in ()).throw(ValueError("boom")))
    D.run_scoring(tmp_path, tmp_path / "o3", fetch, root, tmp_path / "log.md", "t", 100, 1, NO_A3, None, ip, sp, None, None)
    assert "NOT PRODUCED" in (tmp_path / "o3" / "SUMMARY.md").read_text() and "boom" in (tmp_path / "o3" / "THREE_VOLUMES.md").read_text()
    assert (tmp_path / "o3" / "tables" / "frozen" / "automatic" / "tables.md").exists()


# ------------------------------------------------------------------------------------------------------------ the chain scripts
def _exe(path: Path, text: str) -> Path:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def _run_cpu_stage(tmp_path, stage, caps, nsh, task, lines):
    """scripts/bouchet/rs_cpu.sbatch with a stub `python` that only records its command line (no conda, no cluster)."""
    stub = tmp_path / "stubbin"
    stub.mkdir(exist_ok=True)
    calls = tmp_path / f"calls_{stage}_{task}.txt"
    _exe(stub / "python", '#!/bin/bash\necho "$@" >> "$CALLS"\n')
    root = tmp_path / "S" / "realready" / "sessions" / "x" / "root"
    (root / "lists").mkdir(parents=True, exist_ok=True)
    for cap, n in lines.items():
        (root / "lists" / f"{cap}.txt").write_text("".join(f"real\t/scans/{cap}_{i}\n" for i in range(n)))
    (tmp_path / "code" / "pipeline").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}", CALLS=str(calls), CODE=str(tmp_path / "code"), ROOT=str(root), STAGE=stage, CAPS=caps, NSH=str(nsh), SLURM_ARRAY_TASK_ID=str(task))
    p = subprocess.run(["bash", str(REPO / "scripts" / "bouchet" / "rs_cpu.sbatch")], env=env, capture_output=True, text=True, timeout=120)
    return p, (calls.read_text().splitlines() if calls.exists() else []), root


def test_rs_cpu_tv_stage_runs_the_readout_with_the_frozen_arm_of_each_capture_tag(tmp_path):
    p, calls, root = _run_cpu_stage(tmp_path, "tv", "G00,F00", 3, 1, {"G00": 2, "F00": 1})
    assert p.returncode == 0, p.stderr[-500:]
    assert len(calls) == 2
    assert calls[0].startswith("-u -m eval.realsession_threevol run") and f"--root {root} --m-root {root}_m --tv-root {root}_tv" in calls[0]
    assert "--arms FROZEN1 --cap G00 --poses arkit --shard 1 --nshards 3" in calls[0]
    assert "--arms SEG --cap F00 --poses arkit --shard 2 --nshards 3" in calls[1]            # the free tag's offset is the 2 units of G00: ((1 - 2) mod 3) = 2
    assert "STAGE=tv rc=0" in (root / "STATUS.log").read_text()
    # the other stages are unchanged: run still calls the frozen runner with both arms of the mode
    p, calls, root = _run_cpu_stage(tmp_path, "run", "G00", 2, 0, {"G00": 1})
    assert calls == [f"-u -m eval.frozen_run run --root {root} --arms FROZEN1,CAP --cap G00 --poses arkit --shard 0 --nshards 2"]


def test_rs_cpu_collect_stage_passes_the_readout_root(tmp_path):
    p, calls, root = _run_cpu_stage(tmp_path, "collect", "G00", 1, 0, {"G00": 1})
    assert len(calls) == 1 and f"-m eval.realsession_remote collect --root {root} --m-root {root}_m --tv-root {root}_tv --out" in calls[0]


# ------------------------------------------------------------------------------------------------------------ the reference method is named correctly (owner's request of 2026-12-05, CODEX 22:49 CST)
def test_the_rehearsal_readout_calls_its_references_density_derived_and_the_session_readout_keeps_the_displacement_wording(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    root = _scans_root(tmp_path, sp)
    a3 = {"registered": True, "primary": "masks-first", "primary_order": "masks-first", "primary_pipeline": "FROZEN1", "family": "frozen", "mode": "guided", "message": "ok"}
    D.run_scoring(tmp_path, tmp_path / "session", fetch, root, tmp_path / "log.md", "t", 100, 1, a3, None, ip, sp, None, None, rehearsal=False)
    D.run_scoring(tmp_path, tmp_path / "rehearsal", fetch, root, tmp_path / "log.md", "t", 100, 1, a3, None, ip, sp, None, None, rehearsal=True)
    ses, reh = (tmp_path / "session" / "THREE_VOLUMES.md").read_text(), (tmp_path / "rehearsal" / "THREE_VOLUMES.md").read_text()
    assert "next to the displacement truth" in ses and "density" not in ses and "REHEARSAL" not in ses                         # the registered session: unchanged wording
    assert "next to the displacement truth" not in reh and "density-derived" in reh and "not water-displacement volumes" in reh and "not** a displacement measurement" in reh
    assert reh.startswith("# Three-volume readout: t\n\n**REHEARSAL:") and "no claim attached" in reh
    # only the wording differs: the numbers and the csv are the same
    body = lambda t: t.split("## automatic order")[1]                                                                          # noqa: E731
    assert body(ses) == body(reh)
    assert (tmp_path / "session" / "three_volumes.csv").read_bytes() == (tmp_path / "rehearsal" / "three_volumes.csv").read_bytes()
    with pytest.raises(ValueError):
        T.markdown([], {"cells": {}, "counts": {}}, "x", None, reference="volume")
    assert T.main(["table", "--fetch", str(fetch), "--items", str(ip), "--scans", str(sp), "--scans-root", str(root), "--out", str(tmp_path / "cli"), "--boot", "50", "--reference", "density"]) == 0
    assert "density-derived" in (tmp_path / "cli" / "THREE_VOLUMES.md").read_text()


# ------------------------------------------------------------------------------------------------------------ the descriptive arms E1 to E4 and the estimator question of amendment A8
def srow(order, mode, plate, item, scan, stock=None, e1=None, e2=None, e3=None, e4=None, **kw):
    """a synthetic readout row with only the keys the A8 read-outs use (the item errors in %)"""
    r = {"order": order, "mode": mode, "plate_id": plate, "item_id": item, "food_name": f"food {item}", "scan_folder": scan, "scan_valid": True, "valid_volume": True, "status": "ok", "identity_ok": True,
         "err_stock_pct": stock, "err_e1_pct": e1, "err_e2_pct": e2, "err_e3_pct": e3, "err_e4_pct": e4}
    r.update(kw)
    return r


def test_the_blend_formula_with_the_floor_and_its_pin_to_the_studys_log_blend():
    from eval import size_policy as SP
    from eval import voldial_r2a as R2A
    from eval import voldial_r2b as R2B
    assert T.E_WEIGHT == {"e3": 0.75, "e4": 0.5} and T.E_FLOOR_ML == SP.FLOOR_ML == 1.0
    assert T.blend_volume(100.0, 50.0, 0.75) == pytest.approx(np.exp(0.75 * np.log(100.0) + 0.25 * np.log(50.0)))          # the weight is on plane closing
    assert T.blend_volume(100.0, 50.0, 0.5) == pytest.approx(np.sqrt(100.0 * 50.0))                                        # w = 0.5: the geometric mean
    assert T.blend_volume(0.25, 200.0, 0.75) == pytest.approx(200.0 ** 0.25)                                                # F(0.25 mL) = 1 mL: only the carve counts
    assert T.blend_volume(200.0, 0.0, 0.5) == pytest.approx(np.sqrt(200.0))                                                 # a zero carve is floored to 1 mL
    assert T.blend_volume(-5.0, 0.0, 0.75) == 1.0                                                                           # a negative and a zero volume: log 1 = 0
    assert T.blend_volume(0.5, 0.5, 0.75) == pytest.approx(1.0)                                                             # the floor acts inside the blend: 0.5 mL comes out as 1 mL
    for v in (1.0, 12.5, 252.0):
        for w in (0.75, 0.5):
            assert T.blend_volume(v, v, w) == pytest.approx(v)                                                              # equal inputs give back the input
    for bad in (None, float("nan"), float("inf"), float("-inf"), "x"):
        assert T.blend_volume(bad, 50.0, 0.75) is None and T.blend_volume(50.0, bad, 0.75) is None                          # a gap is not filled
    grid = [0.0, 0.3, 1.0, 1.5, 12.0, 90.5, 252.0]
    for w in (0.5, 0.75):                                                                                                   # the formula of the study that chose the blend (C1, C3 of docs/VOL_DIAL.md A7)
        for p in grid:
            for c in grid:
                assert T.blend_volume(p, c, w) == pytest.approx(float(R2A.log_blend(p, c, w)), rel=1e-12) == pytest.approx(float(R2B.log_blend(p, c, w)), rel=1e-12)


def test_arm_volumes_are_the_two_plain_estimators_raw_and_the_two_blends():
    v = T.arm_volumes(carve=100.0, plane=80.0)
    assert v["e1"] == 80.0 and v["e2"] == 100.0 and v["e3"] == pytest.approx(80.0 ** 0.75 * 100.0 ** 0.25) and v["e4"] == pytest.approx(np.sqrt(80.0 * 100.0))
    v = T.arm_volumes(carve=0.5, plane=0.25)
    assert v["e1"] == 0.25 and v["e2"] == 0.5                                                                               # E1 and E2 are not floored (they are the w = 1 and w = 0 cases of the blend)
    assert T.arm_volumes(carve=100.0, plane=None) == {"e1": None, "e2": 100.0, "e3": None, "e4": None}
    assert T.arm_volumes(carve=float("nan"), plane=80.0) == {"e1": 80.0, "e2": None, "e3": None, "e4": None}
    assert T.arm_volumes(carve=None, plane=None) == {"e1": None, "e2": None, "e3": None, "e4": None}


def test_the_readout_rows_carry_e1_to_e4_and_every_older_column_stays_where_it_was(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    rows = T.readout_rows(session, fetch)
    assert len(rows) == 48 and {r["status"] for r in rows} == {"ok"}
    for r in rows:                                                                                                          # synthetic cell: forced carve = shipped volume, plane closing = 0.9 x that
        want = T.arm_volumes(r["carve_ml"], r["plane_ml"])
        assert (r["e1_ml"], r["e2_ml"], r["e3_ml"], r["e4_ml"]) == (want["e1"], want["e2"], want["e3"], want["e4"])
        assert r["e1_ml"] == r["plane_ml"] and r["e2_ml"] == r["carve_ml"]                                                  # E1 and E2 are the existing columns
        assert r["e3_ml"] == pytest.approx(r["stock_ml"] * 0.9 ** 0.75) and r["e4_ml"] == pytest.approx(r["stock_ml"] * 0.9 ** 0.5)
        assert r["err_e1_pct"] == r["err_plane_pct"] and r["err_e2_pct"] == r["err_carve_pct"]                              # the same signed error, the same truth
        assert r["err_e3_pct"] == pytest.approx(100.0 * (r["e3_ml"] - r["vol_truth_ml"]) / r["vol_truth_ml"]) and r["err_e4_pct"] == pytest.approx(100.0 * (r["e4_ml"] - r["vol_truth_ml"]) / r["vol_truth_ml"])
        for k in T.E_KEYS:
            assert r[f"abs_err_{k}_pct"] == pytest.approx(abs(r[f"err_{k}_pct"]))
    # the columns are appended after `status`: the older ones keep their position
    tail = [f"{k}_ml" for k in T.E_KEYS] + [f"err_{k}_pct" for k in T.E_KEYS] + [f"abs_err_{k}_pct" for k in T.E_KEYS]
    assert T.ROW_FIELDS[T.ROW_FIELDS.index("status") + 1:] == tail and T.ROW_FIELDS[-len(tail) - 1] == "status"
    assert not any(c.startswith(("e5", "e6", "err_e5", "err_e6", "abs_err_e5", "abs_err_e6")) for c in T.ROW_FIELDS)        # E5 and E6 are not computed (worker's reading, point 7)
    assert T.ROW_FIELDS[:T.ROW_FIELDS.index("status") + 1].count("p5_ml") == 1 and "err_p5_pct" in T.ROW_FIELDS[:T.ROW_FIELDS.index("status")]


def test_a_row_that_cannot_be_trusted_has_no_arm_and_a_gap_in_the_forced_carve_or_plane_volume_leaves_only_that_arm_out(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    folders = [s["scan_folder"] for s in session["scans"] if s["mode"] == "guided"]
    tvf = lambda order, arm, scan: next((fetch / "tv" / order / arm).glob(f"*/{scan}.json"))      # noqa: E731
    tvf("automatic", "FROZEN1", folders[0]).unlink()                                                # readout missing: no arm
    j = json.loads(tvf("automatic", "FROZEN1", folders[1]).read_text())
    j["items"][0]["identity_ok"], j["items"][0]["identity_why"] = False, "envelope volume differs"       # identity failed: no arm
    j["items"][1]["plane_ml"] = None                                                                 # no plane-closing volume: no E1, E3, E4; E2 stays
    tvf("automatic", "FROZEN1", folders[1]).write_text(json.dumps(j))
    j = json.loads(tvf("automatic", "FROZEN1", folders[2]).read_text())
    j["items"][0]["carve_ml"] = None                                                                 # no forced-carve volume: no E2, E3, E4; E1 stays (the identity check was made at the stage)
    tvf("automatic", "FROZEN1", folders[2]).write_text(json.dumps(j))
    rows = T.readout_rows(session, fetch)
    by = lambda scan, order="automatic": [r for r in rows if r["scan_folder"] == scan and r["order"] == order]      # noqa: E731
    assert all(r["status"] != "ok" and all(r[f"{k}_ml"] is None and r[f"err_{k}_pct"] is None for k in T.E_KEYS) for r in by(folders[0]))
    assert any(r["status"].startswith("identity check failed") and all(r[f"{k}_ml"] is None for k in T.E_KEYS) for r in by(folders[1]))
    gap_p = [r for r in by(folders[1]) if r["status"] == "ok" and r["plane_ml"] is None]
    assert len(gap_p) == 1 and gap_p[0]["e1_ml"] is None and gap_p[0]["e3_ml"] is None and gap_p[0]["e4_ml"] is None and gap_p[0]["e2_ml"] == gap_p[0]["carve_ml"] is not None
    gap_c = [r for r in by(folders[2]) if r["status"] == "ok" and r["carve_ml"] is None]
    assert len(gap_c) == 1 and gap_c[0]["e2_ml"] is None and gap_c[0]["e3_ml"] is None and gap_c[0]["e4_ml"] is None and gap_c[0]["e1_ml"] == gap_c[0]["plane_ml"] is not None
    assert gap_c[0]["err_e2_pct"] is None and gap_c[0]["abs_err_e3_pct"] is None
    assert all(r["status"] == "ok" and r["e3_ml"] is not None for r in by(folders[0], "masks-first"))             # the other order is untouched
    a8 = T.summarize_a8(rows, 100, 1)
    c = a8["cells"]["automatic/guided"]["arms"]
    used = [r for r in rows if r["order"] == "automatic" and r["mode"] == "guided" and r["status"] == "ok" and r["identity_ok"]]
    for arm, col in (("stock", "err_stock_pct"), ("e1", "err_e1_pct"), ("e2", "err_e2_pct"), ("e3", "err_e3_pct"), ("e4", "err_e4_pct")):
        assert c[arm]["n_items"] == len({(r["plate_id"], r["item_id"]) for r in used if r[col] is not None}), arm          # a gap leaves out its own scan of that arm and counts nothing it did not have: nothing is filled in
    assert c["e3"]["n_items"] == c["e4"]["n_items"] <= min(c["e1"]["n_items"], c["e2"]["n_items"]) and len(used) == 15
    assert a8["cells"]["automatic/guided"]["gaps"] == {"stock": 0, "e1": 1, "e2": 1, "e3": 2, "e4": 2}                       # the rows with a gap are counted, per arm
    assert a8["cells"]["masks-first/guided"]["gaps"] == {"stock": 0, "e1": 0, "e2": 0, "e3": 0, "e4": 0}
    assert "Used rows without a value for the arm" in "\n".join(T.a8_markdown(a8, "masks-first")) and "guided: registered 0, E1 1, E2 1, E3 2, E4 2" in "\n".join(T.a8_markdown(a8, "masks-first"))


def test_the_paired_difference_is_the_arm_minus_the_registered_arm_on_absolute_item_errors():
    """negative = the arm is closer to the measured volume; the item error is the mean over the item's scans BEFORE the absolute value"""
    reg = {("P1", "a"): 10.0, ("P2", "a"): -8.0, ("P3", "a"): 6.0}
    closer = {("P1", "a"): 4.0, ("P2", "a"): -3.0, ("P3", "a"): 1.0}              # |.| = 4, 3, 1: smaller than 10, 8, 6 by 6, 5, 5
    d = T.paired_abs_diff(closer, reg, 200, 1)
    assert d["est"] == pytest.approx((-6.0 - 5.0 - 5.0) / 3) and d["n"] == 3 and d["n_clusters"] == 3 and d["lo"] <= d["est"] <= d["hi"] and d["hi"] < 0
    farther = {("P1", "a"): -12.0, ("P2", "a"): 9.0, ("P3", "a"): 7.0}            # signs differ from the registered arm: only the size counts
    d = T.paired_abs_diff(farther, reg, 200, 1)
    assert d["est"] == pytest.approx((2.0 + 1.0 + 1.0) / 3) and d["lo"] > 0 and d["hi"] >= d["est"]
    assert T.paired_abs_diff(reg, reg, 200, 1)["est"] == 0.0
    d = T.paired_abs_diff({("P1", "a"): 5.0, ("P1", "b"): 2.0}, {("P1", "a"): 1.0}, 50, 1)                      # only the items that have both
    assert d["n"] == 1 and d["est"] == pytest.approx(4.0) and d["lo"] is None                                      # one plate: no interval
    assert T.paired_abs_diff({}, reg, 50, 1)["est"] is None
    rows = [srow("masks-first", "guided", p, "a", f"s{p}{k}", stock=s0 + k, e3=e0 + k) for p, s0, e0 in (("P1", 10.0, 4.0), ("P2", -8.0, -3.0), ("P3", 6.0, 1.0)) for k in (0, 0)]   # two identical scans per item
    cell = T.summarize_a8(rows, 200, 1)["cells"]["masks-first/guided"]["arms"]["e3"]
    assert cell["paired_abs_diff_vs_registered"]["est"] == pytest.approx(-16.0 / 3) and cell["signed_mean"]["est"] == pytest.approx((4.0 - 3.0 + 1.0) / 3)
    # two scans of one item with errors +10 and -10: the item error is 0, not 10
    rows = [srow("masks-first", "guided", "P1", "a", "s1", stock=10.0, e3=1.0), srow("masks-first", "guided", "P1", "a", "s2", stock=-10.0, e3=-1.0),
            srow("masks-first", "guided", "P2", "a", "s3", stock=5.0, e3=5.0)]
    a = T.summarize_a8(rows, 100, 1)["cells"]["masks-first/guided"]["arms"]
    assert a["stock"]["signed_mean"]["est"] == pytest.approx((0.0 + 5.0) / 2) and a["e3"]["paired_abs_diff_vs_registered"]["est"] == pytest.approx((0.0 + 0.0) / 2)
    assert a["stock"]["abs_median"]["est"] == pytest.approx(2.5) and "paired_abs_diff_vs_registered" in a["stock"] and a["stock"]["paired_abs_diff_vs_registered"] is None     # the registered arm has no difference to itself


@pytest.mark.parametrize("ci,label", [
    ({"est": 3.0, "lo": 1e-9, "hi": 9.0}, "the carve is closer"),                  # |E1| - |E2| > 0: E1's error is larger, the carve is closer
    ({"est": 3.0, "lo": 1e-300, "hi": 9.0}, "the carve is closer"),
    ({"est": 1.0, "lo": 0.0, "hi": 9.0}, "not separable in this session"),         # a bound exactly at 0 includes 0
    ({"est": -1.0, "lo": -9.0, "hi": 0.0}, "not separable in this session"),
    ({"est": 0.0, "lo": -2.0, "hi": 2.0}, "not separable in this session"),
    ({"est": 0.0, "lo": 0.0, "hi": 0.0}, "not separable in this session"),
    ({"est": -3.0, "lo": -9.0, "hi": -1e-9}, "plane closing is closer"),
    ({"est": -3.0, "lo": -9.0, "hi": -1e-300}, "plane closing is closer"),
    ({"est": 4.0, "lo": None, "hi": None}, "not estimable (fewer than 2 plates)"),
    ({"est": None, "lo": None, "hi": None}, "no scored items"),
    (None, "no scored items"),
])
def test_the_three_labelled_outcomes_of_q_e_at_the_interval_boundaries(ci, label):
    assert T.qe_outcome(ci) == label
    assert {"the carve is closer", "plane closing is closer", "not separable in this session"} <= set(T.QE_OUTCOMES.values())


def test_q_e_from_item_errors_gives_each_outcome_and_the_direction_of_the_difference():
    def cell(spec, n_plates=6):
        rows = [srow("masks-first", "guided", f"P{i}", "a", f"s{i}", stock=0.0, e1=e1, e2=e2) for i, (e1, e2) in enumerate(spec[:n_plates])]
        return T.summarize_a8(rows, 500, 7)["cells"]["masks-first/guided"]
    c = cell([(12.0, 3.0)] * 6)                                                   # E1 is 9 points farther than E2 on every plate
    assert c["qe"]["abs_diff_e1_minus_e2"]["est"] == pytest.approx(9.0) and c["qe"]["outcome"] == "the carve is closer" and c["qe"]["n_items"] == 6 and c["qe"]["n_plates"] == 6
    c = cell([(-2.0, 11.0)] * 6)                                                  # E1 is 9 points closer on every plate (and the two estimators are on opposite sides of 0)
    assert c["qe"]["abs_diff_e1_minus_e2"]["est"] == pytest.approx(-9.0) and c["qe"]["outcome"] == "plane closing is closer"
    assert c["arms"]["e1"]["signed_mean"]["est"] == pytest.approx(-2.0) and c["arms"]["e2"]["signed_mean"]["est"] == pytest.approx(11.0)
    c = cell([(12.0, 3.0), (2.0, 11.0)] * 3)                                      # plates disagree: the interval covers 0
    assert c["qe"]["abs_diff_e1_minus_e2"]["lo"] < 0 < c["qe"]["abs_diff_e1_minus_e2"]["hi"] and c["qe"]["outcome"] == "not separable in this session"
    c = cell([(-8.0, 8.0)] * 6)                                                   # opposite sides of 0, equal size: d = 0 on every plate
    assert c["qe"]["abs_diff_e1_minus_e2"]["est"] == 0.0 and c["qe"]["outcome"] == "not separable in this session"
    c = cell([(12.0, 3.0)] * 6, n_plates=1)                                       # one plate: no interval, no label of the three
    assert c["qe"]["outcome"] == "not estimable (fewer than 2 plates)" and c["qe"]["abs_diff_e1_minus_e2"]["est"] == pytest.approx(9.0)
    assert T.summarize_a8([], 10, 1)["cells"]["masks-first/guided"]["qe"]["outcome"] == "no scored items"


def test_q_e_uses_only_the_items_that_have_both_estimators_and_only_rows_that_enter_the_summary():
    rows = [srow("masks-first", "guided", f"P{i}", "a", f"s{i}", stock=1.0, e1=10.0, e2=2.0) for i in range(4)]
    rows += [srow("masks-first", "guided", "P4", "a", "s4", stock=1.0, e1=None, e2=2.0), srow("masks-first", "guided", "P5", "a", "s5", stock=1.0, e1=10.0, e2=None)]         # a gap in one estimator
    rows += [srow("masks-first", "guided", "P6", "a", "s6", e1=-50.0, e2=50.0, scan_valid=False), srow("masks-first", "guided", "P7", "a", "s7", e1=-50.0, e2=50.0, valid_volume=False),
             srow("masks-first", "guided", "P8", "a", "s8", e1=-50.0, e2=50.0, identity_ok=False), srow("masks-first", "guided", "P9", "a", "s9", e1=-50.0, e2=50.0, status="item not found")]
    rows += [srow("automatic", "free", "P1", "a", "s1f", stock=1.0, e1=-50.0, e2=50.0)]                                                                       # another cell
    c = T.summarize_a8(rows, 100, 1)["cells"]
    q = c["masks-first/guided"]["qe"]
    assert q["n_items"] == 4 and q["n_plates"] == 4 and q["abs_diff_e1_minus_e2"]["est"] == pytest.approx(8.0)
    assert c["masks-first/guided"]["arms"]["e1"]["n_items"] == 5 and c["masks-first/guided"]["arms"]["e2"]["n_items"] == 5 and c["automatic/free"]["qe"]["n_items"] == 1 and c["masks-first/free"]["qe"]["n_items"] == 0


def test_the_per_scan_and_per_plate_means_and_the_standard_deviations_between_them():
    rows = []
    for plate, items in (("P1", ((4.0, 2.0), (6.0, 4.0))), ("P2", ((-2.0, -6.0), (-4.0, 0.0))), ("P3", ((10.0, 10.0), (0.0, 0.0)))):             # per plate: two items x two guided scans, (scan 1, scan 2) errors
        for k, scan in enumerate(("1", "2")):
            for it, (a, b) in zip("ab", items):
                v = (a, b)[k]
                rows.append(srow("masks-first", "guided", plate, it, f"{plate}-g{scan}", stock=v, e1=v + 1.0, e2=2.0 * v))
    rows += [srow("masks-first", "free", p, "a", f"{p}-f", stock=v, e1=-v, e2=v) for p, v in (("P1", 7.0), ("P2", -5.0), ("P3", 1.0))]
    eff = T.summarize_a8(rows, 50, 1)["scan_effect"]["masks-first"]
    sc = {s["scan_folder"]: s for s in eff["scans"]}
    assert len(sc) == 9 and sc["P1-g1"]["n_items"] == 2 and sc["P1-g1"]["mean_err_stock_pct"] == pytest.approx(5.0) and sc["P1-g2"]["mean_err_stock_pct"] == pytest.approx(3.0)
    assert sc["P1-g1"]["mean_err_e1_pct"] == pytest.approx(6.0) and sc["P1-g1"]["mean_err_e2_pct"] == pytest.approx(10.0) and sc["P2-f"]["mean_err_e1_pct"] == pytest.approx(5.0) and sc["P1-f"]["n_items"] == 1
    pm = eff["plate_means"]["guided"]["stock"]                                         # plate mean = mean over the plate's items of the item errors (each over its two scans)
    assert pm == {"P1": pytest.approx(4.0), "P2": pytest.approx(-3.0), "P3": pytest.approx(5.0)}
    assert eff["plate_means"]["guided"]["e1"]["P2"] == pytest.approx(-2.0) and eff["plate_means"]["free"]["stock"]["P2"] == pytest.approx(-5.0)
    sd = eff["sd"]
    assert sd["plates_guided"]["stock"] == {"n": 3, "sd": pytest.approx(float(np.std([4.0, -3.0, 5.0], ddof=1)))}                  # sample SD (n - 1)
    assert sd["plates_guided"]["e1"]["sd"] == pytest.approx(float(np.std([5.0, -2.0, 6.0], ddof=1)))
    scan_means = [5.0, 3.0, -3.0, -3.0, 5.0, 5.0]
    assert sd["scans_guided"]["stock"] == {"n": 6, "sd": pytest.approx(float(np.std(scan_means, ddof=1)))}
    assert sd["scans_all"]["stock"]["n"] == 9 and sd["scans_free"]["stock"] == {"n": 3, "sd": pytest.approx(float(np.std([7.0, -5.0, 1.0], ddof=1)))} and sd["plates_free"]["e2"]["n"] == 3
    # the rehearsal's configuration: two scans of ONE plate, one guided and one free: the spread between the two scans exists, the spread between plates does not
    two = [srow("masks-first", "guided", "P01", i, "A", stock=v, e1=v / 2, e2=v) for i, v in (("a", 11.0), ("b", 3.0))] + [srow("masks-first", "free", "P01", i, "B", stock=v, e1=v * 2, e2=v) for i, v in (("a", 0.0), ("b", -2.0))]
    s2 = T.summarize_a8(two, 50, 1)["scan_effect"]["masks-first"]["sd"]
    assert s2["scans_all"]["stock"] == {"n": 2, "sd": pytest.approx(float(np.std([7.0, -1.0], ddof=1)))} and s2["scans_all"]["e1"]["sd"] == pytest.approx(float(np.std([3.5, -2.0], ddof=1)))
    assert s2["scans_guided"]["stock"] == {"n": 1, "sd": None} and s2["plates_guided"]["stock"] == {"n": 1, "sd": None} and s2["plates_free"]["e1"] == {"n": 1, "sd": None}


def test_the_two_orders_and_the_two_modes_do_not_mix():
    rows = [srow("masks-first", "guided", "P1", "a", "s1", stock=1.0, e1=2.0, e2=3.0), srow("masks-first", "free", "P1", "a", "s2", stock=10.0, e1=20.0, e2=30.0),
            srow("automatic", "guided", "P1", "a", "s3", stock=100.0, e1=200.0, e2=300.0)]
    c = T.summarize_a8(rows, 20, 1)["cells"]
    assert c["masks-first/guided"]["arms"]["e1"]["signed_mean"]["est"] == 2.0 and c["masks-first/free"]["arms"]["e2"]["signed_mean"]["est"] == 30.0 and c["automatic/guided"]["arms"]["stock"]["signed_mean"]["est"] == 100.0
    assert c["automatic/free"]["arms"]["stock"]["n_items"] == 0 and c["automatic/free"]["arms"]["stock"]["signed_mean"] is None


def test_the_a8_intervals_are_the_registered_bootstrap_of_the_scorer():
    """plate-clustered percentile bootstrap, `realsession_score.cluster_bootstrap`, with the B and seed given: the same call the older summary makes"""
    from eval import realsession_score as RS
    rows = [srow("masks-first", "guided", f"P{i}", "a", f"s{i}", stock=float(i), e1=float(2 * i + 1), e2=float(-i), e3=float(i) / 2) for i in range(8)]
    a = T.summarize_a8(rows, 400, 11)["cells"]["masks-first/guided"]["arms"]
    want = RS.cluster_bootstrap([float(2 * i + 1) for i in range(8)], [f"P{i}" for i in range(8)], np.mean, 400, 11)
    assert a["e1"]["signed_mean"] == want
    assert a["e1"]["abs_median"] == RS.cluster_bootstrap([abs(float(2 * i + 1)) for i in range(8)], [f"P{i}" for i in range(8)], np.median, 400, 11)
    older = T.summarize(rows_for_summarize(rows), 400, 11)["cells"]["masks-first/guided/plane"]["signed_mean"]            # the older table's plane-closing row is E1 (same values, same call)
    assert older == want


def rows_for_summarize(rows):
    """the synthetic A8 rows with the keys of the older summary added (E1 is the plane-closing row)"""
    out = []
    for r in rows:
        r = dict(r)
        r.update(gate_estimator="carve", err_carve_pct=r["err_e2_pct"], err_plane_pct=r["err_e1_pct"], err_p3_pct=None, err_p5_pct=None, err_e3_pct=r["err_e3_pct"], err_e4_pct=r["err_e4_pct"])
        out.append(r)
    return out


def test_the_end_to_end_readout_has_the_a8_section_the_two_files_and_the_q_e_label(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    out = tmp_path / "out"
    res = T.write_readout(session, fetch, out, "synthetic", boot=300, seed=1, primary_order="masks-first")
    lines = list(csv.DictReader((out / "three_volumes.csv").open()))
    assert list(lines[0])[-12:] == [f"{k}_ml" for k in T.E_KEYS] + [f"err_{k}_pct" for k in T.E_KEYS] + [f"abs_err_{k}_pct" for k in T.E_KEYS]
    assert all(float(r["e3_ml"]) == pytest.approx(float(r["stock_ml"]) * 0.9 ** 0.75) for r in lines)
    a8 = json.loads((out / "three_volumes.json").read_text())["a8"]
    assert a8 == json.loads(json.dumps(res["summary"]["a8"], default=float)) and a8["arms"] == ["stock", "e1", "e2", "e3", "e4"]
    cells = json.loads((out / "three_volumes.json").read_text())["cells"]
    for order in T.ORDERS:
        for mode in ("guided", "free"):
            assert cells[f"{order}/{mode}/e3"]["n_items"] == 6 and cells[f"{order}/{mode}/e4"]["signed_mean"]["est"] is not None
    g = 100.0 * (np.mean([0.9 ** 0.75 * (1 + e / 100.0) for e in (0.0, 1.0, 2.0)]) - 1.0)                       # the guided scans are 0 / +1 / +2 % off the truth, the free scan +5 %
    cg = a8["cells"]["masks-first/guided"]
    assert cg["arms"]["e3"]["signed_mean"]["est"] == pytest.approx(g) and cg["arms"]["e2"]["signed_mean"]["est"] == pytest.approx(1.0, abs=0.01) and cg["arms"]["e1"]["signed_mean"]["est"] == pytest.approx(0.9 * 1.01 * 100 - 100, abs=0.01)
    assert cg["qe"]["n_items"] == 6 and cg["qe"]["n_plates"] == 3 and cg["qe"]["abs_diff_e1_minus_e2"]["est"] == pytest.approx(9.1 - 1.0, abs=0.01) and cg["qe"]["outcome"] == "the carve is closer"
    assert cg["arms"]["e3"]["paired_abs_diff_vs_registered"]["est"] == pytest.approx(abs(g) - 1.0, abs=0.01)         # the blend is farther from the truth than the registered (shipped) volume here: positive
    assert a8["cells"]["automatic/free"]["qe"]["outcome"] == "the carve is closer" and len(a8["scans"]) == 2 * 12 and len(a8["items"]) == 2 * 12
    md = (out / "THREE_VOLUMES.md").read_text()
    assert "## Amendment A8: descriptive secondary arms E1 to E4 and the estimator question Q_E" in md and "no claim, no band, no verdict" in md and "E5 and E6 (blends with the silhouette-vote carve) are not computed" in md
    assert md.count("| guided (**Q_E read-out**) |") == 1 and md.count("(descriptive) |") == 3 and "### A8, masks-first order (primary order (A3))" in md and "### A8, automatic order (sensitivity order (A3))" in md
    assert "E3 blend, w = 0.75 (A8)" in md and "E4 blend, w = 0.5 (A8)" in md and "negative = the arm is closer to the measured volume than the registered arm" in md
    items = list(csv.DictReader((out / "a8_arms_items.csv").open()))
    scans = list(csv.DictReader((out / "a8_arms_scans.csv").open()))
    assert list(items[0]) == T.A8_ITEM_FIELDS and list(scans[0]) == T.A8_SCAN_FIELDS and len(items) == 24 and len(scans) == 24
    i0 = next(r for r in items if r["order"] == "masks-first" and r["mode"] == "guided" and r["plate_id"] == items[0]["plate_id"])
    assert int(i0["n_scans"]) == 3 and float(i0["item_err_e3_pct"]) == pytest.approx(g)


def test_markdown_tables_keep_their_cells_in_the_a8_section(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    res = T.write_readout(session, fetch, tmp_path / "o", "synthetic", boot=100, seed=1, primary_order="masks-first")
    sec = (tmp_path / "o" / "THREE_VOLUMES.md").read_text().split("## Amendment A8")[1]
    width = None
    for ln in sec.splitlines():
        if ln.startswith("|"):
            n = ln.count("|")
            if width is None:
                width = n
            assert n == width, ln                                                                                # a "|" inside a cell would show up as an extra column
        else:
            width = None
    assert res["summary"]["a8"]["cells"]["masks-first/guided"]["n_rows_used"] == 18


def test_the_arms_are_empty_and_nothing_breaks_when_no_row_can_be_used(tmp_path):
    a8 = T.summarize_a8([], 10, 1)
    assert a8["items"] == [] and a8["scans"] == [] and all(c["arms"]["e1"]["n_items"] == 0 and c["qe"]["outcome"] == "no scored items" for c in a8["cells"].values())
    md = "\n".join(T.a8_markdown(a8, "masks-first"))
    assert "no scored items" in md and "n/a" in md
    assert "## Amendment A8" in T.markdown([], {"cells": {f"{o}/{m}/{e}": {"label": e, "n_items": 0, "n_plates": 0, "signed_mean": None, "abs_median": None} for o in T.ORDERS for m in ("guided", "free") for e, _, _ in T.ESTIMATORS},
                                                "counts": {f"{o}/{m}": {"rows": 0, "used": 0, "gate_carve": 0, "gate_plane_closing": 0, "no_result_or_not_found": 0, "readout_missing_or_skipped_or_error": 0, "identity_failed": 0}
                                                           for o in T.ORDERS for m in ("guided", "free")}, "a8": a8}, "x", None)


def test_the_text_of_amendment_a8_is_the_planners_and_names_what_the_code_has():
    import hashlib
    doc = (REPO / "docs" / "REAL_SESSION_PREREG.md").read_text()
    i, j, k = doc.index("### A8, 2026-12-05"), doc.index("*Worker's reading of A8"), doc.index("## 9. Reproduce")
    assert i < j < k and doc.count("### A8,") == 1 and doc.index("### A5.2.1 and A6.1") < i
    planner = doc[doc.index("**A8 (2026-12-05, planner, before the first scan of the session)"):j].rstrip("\n")
    assert hashlib.sha256(planner.encode()).hexdigest() == "8edd51096c928da78ef3249b77e9acd16b8b398ee71eb6f0215ae5deb596892c"        # the planner's text, verbatim, as committed
    reading = doc[j:k]
    for name in ("arm_volumes", "blend_volume", "readout_rows", "realsession_guard.match_items", "stock_ml", "carve_ml", "plane_ml", "`e1_ml` to `e4_ml`", "`err_e1_pct` to `err_e4_pct`", "`abs_err_e1_pct` to `abs_err_e4_pct`",
                 "a8_arms_items.csv", "a8_arms_scans.csv", "three_volumes.json", "cluster_bootstrap", "10000 and 20261203", "not estimable (fewer than 2 plates)", "E5 and E6 are not included"):
        assert name in reading, name
    for fn in ("arm_volumes", "blend_volume", "readout_rows", "summarize_a8", "qe_outcome", "paired_abs_diff"):
        assert callable(getattr(T, fn))
    from eval import realsession_score as RS
    assert RS.BOOT_B == 10000 and RS.BOOT_SEED == 20261203 and T.E_WEIGHT == {"e3": 0.75, "e4": 0.5}
    assert "0.75" in doc[i:j] and "0.5" in doc[i:j]


def _f3_g3_cells():
    from tools import realsession_a8_check as CK
    f3p, g3p = REPO / CK.F3_CSV, REPO / CK.G3_CSV
    if not (f3p.is_file() and g3p.is_file()):
        pytest.skip("results/corrfit_real/real_cells.csv or results/voldial/round2a/tables/g3.csv not present")
    return CK, CK.read_f3(f3p), CK.read_g3(g3p)


def test_the_wrappers_arms_reproduce_the_four_real_cells_of_g3_to_the_digit_on_their_own_volumes():
    """The four item-scan cells of docs/VOL_DIAL.md A7 item 3 (g3.csv) are the all-frame rows of results/corrfit_real/real_cells.csv: the stored masks.  E1 = plane|stock, E3 = blend|w0.75, E4 = blend|w0.5; E2 = the forced
    carve = the shipped gate there (the gate carved in all four cells), compared with stock|stock."""
    CK, f3, g3 = _f3_g3_cells()
    assert len(f3) == 4 and set(f3) == set(CK.CELLS)
    rows = CK.formula_check(f3, g3)
    assert len(rows) == 20 and all(abs(r["diff_points"]) < 1e-9 for r in rows) and all(r["note"] == "" for r in rows)
    quoted = {"R0": [9.2, 2.4, 1.3, 0.5], "E1": [5.3, 1.7, 12.2, 11.3], "E3": [6.3, 0.7, 9.6, 8.7], "E4": [7.2, 0.3, 6.9, 6.1]}              # the numbers of the planner's context (A7 item 3), as printed
    for arm, vals in quoted.items():
        got = [r["value_ape"] for r in rows if r["arm"] == arm]
        assert [round(v, 1) for v in got] == vals, arm


def test_the_committed_a8_rehearsal_moves_no_older_value_of_the_a3_rehearsal_and_its_arms_follow_the_functions():
    """results/realsession/a8_rehearsal/three_volumes.csv is the A3 rehearsal readout of the two real scans regenerated with the A8 columns: every older column is the same in every row (position and value), the
    new columns are the arm functions of the row's own forced-carve and plane-closing volumes (references: weighed mass over handbook density, not displacement)."""
    old_f, new_f = REPO / "results" / "realsession" / "a3_tv_rehearsal" / "three_volumes.csv", REPO / "results" / "realsession" / "a8_rehearsal" / "three_volumes.csv"
    if not (old_f.is_file() and new_f.is_file()):
        pytest.skip("rehearsal readouts not available")
    old, new = list(csv.DictReader(old_f.open())), list(csv.DictReader(new_f.open()))
    oc, nc = list(old[0]), list(new[0])
    assert len(old) == len(new) == 8 and nc[:len(oc)] == oc and nc[len(oc):] == [f"{k}_ml" for k in T.E_KEYS] + [f"err_{k}_pct" for k in T.E_KEYS] + [f"abs_err_{k}_pct" for k in T.E_KEYS]
    assert all(a[c] == b[c] for a, b in zip(old, new) for c in oc)
    for r in new:
        v = T.arm_volumes(float(r["carve_ml"]), float(r["plane_ml"]))
        truth = float(r["vol_truth_ml"])
        for k in T.E_KEYS:
            assert float(r[f"{k}_ml"]) == pytest.approx(v[k], rel=1e-12) and float(r[f"err_{k}_pct"]) == pytest.approx(100.0 * (v[k] - truth) / truth, rel=1e-9) and float(r[f"abs_err_{k}_pct"]) == pytest.approx(abs(float(r[f"err_{k}_pct"])), rel=1e-12)
        assert float(r["err_e1_pct"]) == float(r["err_plane_pct"]) and float(r["err_e2_pct"]) == float(r["err_carve_pct"])
    cells = json.loads((new_f.parent / "three_volumes.json").read_text())
    older = json.loads((old_f.parent / "three_volumes.json").read_text())
    assert all(older["cells"][k] == cells["cells"][k] for k in older["cells"]) and older["counts"] == cells["counts"]                 # no older cell and no count moved
    q = {k: c["qe"]["outcome"] for k, c in cells["a8"]["cells"].items()}
    assert set(q.values()) == {"not estimable (fewer than 2 plates)"}                                                              # the SAMPLE sheets put both scans on one plate: no interval
    g3 = list(csv.DictReader((new_f.parent / "g3_check.csv").open()))
    assert sum(1 for r in g3 if r["section"] == "formula") == 20 and sum(1 for r in g3 if r["section"] == "rehearsal") == 40
    assert all(abs(float(r["diff_points"])) < 1e-9 for r in g3 if r["section"] == "formula")


def test_the_drivers_note_names_the_a8_files():
    import inspect
    src = inspect.getsource(D.readout_note)
    assert "amendment A8" in src and "a8_arms_items.csv" in src and "a8_arms_scans.csv" in src and "amendment A7" in src
