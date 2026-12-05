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
    assert [(e, c) for e, _, c in T.ESTIMATORS[3:]] == [("p3", "err_p3_pct"), ("p5", "err_p5_pct")]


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
