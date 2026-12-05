"""F7 in the harness (eval.voldial_run --hull, eval.voldial_collect): with the option off nothing of eval.voldial_hull runs and no key is added; with it on every existing field of a cell is unchanged and the `f7` entry follows
the carve run; the collector flattens it to h_* columns and a long budget table.  The pipeline is replaced by fakes as in tests/test_voldial_run.py (the numerical identity of the real runs is the cluster gate)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import voldial_collect as VC  # noqa: E402
from eval import voldial_hull as HU  # noqa: E402
from eval import voldial_run as V  # noqa: E402
from tests.test_voldial_run import KNOBS, _cell, fake  # noqa: E402,F401


class FakeHull:
    """Stands in for eval.voldial_hull.HullRun: records installs, gives one item summary (+ a budget) without touching foodscan."""
    made: list = []

    def __init__(self, cfg=None):
        self.cfg = cfg
        self.items = {1: {"n_views": 4, "n_views_used": 4, "n_cand": 10, "cell_ml": 0.008, "cand_ml": 0.08, "carve_ml": 0.07, "margin_mm": 2.0, "min_votes": 2, "in_image_mean": 1.0,
                          "vol": {"on_carve": {"d2m1": 0.06}, "only": {"d2m1": 0.05}, "deep": {"d2m1": 0.04}}}}
        self.budget = {1: {("only", "d2m1"): {"top": 1.0, "side": -2.0, "total_ml": -1.0, "check_sum": 0.0}}}
        self.seconds, self.error, self.computed = 0.1, None, False
        FakeHull.made.append(self)

    def install(self):
        return lambda: None

    def compute(self, res):
        self.computed = True


@pytest.fixture
def hull_fake(monkeypatch):
    FakeHull.made.clear()
    monkeypatch.setattr(HU, "HullRun", FakeHull)
    monkeypatch.setattr(HU, "budget_patch", __import__("contextlib").contextmanager(lambda run, store: (yield)))
    return FakeHull


def _strip(res):
    r = copy.deepcopy(res)
    r.pop("hull", None)
    r.pop("hull_info", None)
    r.pop("seconds", None)
    for row in r.get("rows", []):
        row.pop("f7", None)
    return r


def test_without_the_option_nothing_of_f7_runs_and_no_key_is_added(fake, hull_fake):
    res = V.run_cell(_cell(), KNOBS, fake.tmp / "out", fake.tmp / "w")
    assert not FakeHull.made and "hull" not in res and "hull_info" not in res and all("f7" not in r for r in res["rows"])
    assert "f7" not in (fake.tmp / "out" / _cell().celltag / "s998010.json").read_text()


@pytest.mark.parametrize("gate_used", [True, False])
def test_with_the_option_every_existing_field_is_unchanged(fake, hull_fake, gate_used):
    fake.gate_used = gate_used
    off = V.run_cell(_cell(scene="s998030"), KNOBS, fake.tmp / "off", fake.tmp / "w")
    on = V.run_cell(_cell(scene="s998030"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": True})
    assert _strip(on) == _strip(off)
    assert on["hull"]["budget"] is True and on["hull_info"]["error_run1"] is None
    assert [r["f7"]["vol"]["only"]["d2m1"] for r in on["rows"]] == [0.05]
    assert on["rows"][0]["f7"]["budget"] == {"only|d2m1": {"top": 1.0, "side": -2.0, "total_ml": -1.0, "check_sum": 0.0}}
    assert len(FakeHull.made) == (1 if gate_used else 2)                                       # one HullRun per run: the stock run, and the forced carve run when the gate chose plane closing


def test_f7_follows_the_carve_run(fake, hull_fake):
    fake.gate_used = False
    V.run_cell(_cell(scene="s998031"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    run1, run2 = FakeHull.made
    run1.items[1]["vol"]["only"]["d2m1"], run2.items[1]["vol"]["only"]["d2m1"] = 111.0, 222.0
    # the same cell again with the marked values: gate-off scan -> the f7 entry is the forced run's
    FakeHull.made.clear()
    orig = FakeHull.__init__

    def init(self, cfg=None):
        orig(self, cfg)
        self.items[1]["vol"]["only"]["d2m1"] = 100.0 * len(FakeHull.made)
    FakeHull.__init__ = init
    try:
        res = V.run_cell(_cell(scene="s998032"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    finally:
        FakeHull.__init__ = orig
    assert res["rows"][0]["f7"]["vol"]["only"]["d2m1"] == 200.0                                  # run 2 = the forced carve
    fake.gate_used = True
    FakeHull.made.clear()
    FakeHull.__init__ = init
    try:
        res = V.run_cell(_cell(scene="s998033"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    finally:
        FakeHull.__init__ = orig
    assert res["rows"][0]["f7"]["vol"]["only"]["d2m1"] == 100.0                                  # gate-on: the stock run is the carve run


def test_a_failing_hull_run_is_recorded_and_the_cell_survives(fake, hull_fake):
    def bad(self, res):
        self.error = "boom"
        self.items = {}
    FakeHull.compute = bad
    try:
        res = V.run_cell(_cell(scene="s998034"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    finally:
        FakeHull.compute = lambda self, res: setattr(self, "computed", True)
    assert "error" not in res and res["hull_info"]["error_run1"] == "boom" and res["rows"][0]["f7"] is None and res["rows"][0]["v_stock"] == 100.0


def test_the_runner_option_parses_a_spec(tmp_path, fake, hull_fake, monkeypatch):
    from eval import voldial_common as C
    C.write_cells(tmp_path / "cells.tsv", [_cell(scene="s998040")])
    (tmp_path / "knobs.json").write_text(json.dumps(KNOBS))
    seen = {}
    real = V.run_cell

    def spy(*a, **k):
        seen["hull"] = k.get("hull")
        return real(*a, **k)
    monkeypatch.setattr(V, "run_cell", spy)
    args = V.argparse.Namespace(cells=tmp_path / "cells.tsv", knobs=tmp_path / "knobs.json", out=tmp_path / "out", claim=False, retry_errors=False, shuffle_seed=None, deadline_min=None,
                                force_all=False, only=None, shard=None, limit=None, allow_test=None, hull='{"d": [4], "m": [1, 3], "budget": false}')
    V.cmd_cells(args)
    assert seen["hull"] == {**HU.DEFAULT_CFG, "d": [4.0], "m": [1, 3], "variants": ["on_carve", "only", "deep"], "free": False, "budget": False}
    with pytest.raises(ValueError):
        HU.load_cfg('{"d": [-1]}')
    with pytest.raises(ValueError):
        HU.load_cfg('{"nope": 1}')
    with pytest.raises(ValueError):
        HU.load_cfg('{"variants": ["only", "x"]}')
    assert HU.load_cfg(None) == HU.load_cfg("default") and HU.load_cfg(None)["d"] == [2.0, 4.0, 8.0] and HU.load_cfg(None)["m"] == [1, 2, 3]


def test_the_collector_flattens_f7_columns_and_the_budget_table(fake, hull_fake, tmp_path):
    on = V.run_cell(_cell(scene="s998050"), KNOBS, tmp_path / "root", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": True})
    off = V.run_cell(_cell(scene="s998051"), KNOBS, tmp_path / "root", fake.tmp / "w")
    rows_on, _ = VC.cell_items(on)
    rows_off, _ = VC.cell_items(off)
    assert rows_on[0]["h_only_d2m1_ml"] == 0.05 and rows_on[0]["h_on_carve_d2m1_ml"] == 0.06 and rows_on[0]["h_n_views_used"] == 4.0 and rows_on[0]["h_cand_ml"] == 0.08
    assert not any(k.startswith("h_") for k in rows_off[0])
    hb = HU.budget_table(tmp_path / "root")
    assert len(hb) == 1 and hb.iloc[0]["variant"] == "only" and hb.iloc[0]["setting"] == "d2m1" and hb.iloc[0]["top"] == 1.0 and hb.iloc[0]["scene"] == "s998050"
    VC.main(["--root", str(tmp_path / "root"), "--out-prefix", str(tmp_path / "col")])
    assert (tmp_path / "col_hullbudget.csv").exists() and (tmp_path / "col_items.csv").exists()
    import pandas as pd
    it = pd.read_csv(tmp_path / "col_items.csv")
    assert "h_only_d2m1_ml" in it.columns and it["h_only_d2m1_ml"].notna().sum() == 1             # the cell without F7 has no value
    only_off = tmp_path / "root_off"
    V.run_cell(_cell(scene="s998052"), KNOBS, only_off, fake.tmp / "w")
    VC.main(["--root", str(only_off), "--out-prefix", str(tmp_path / "col_off")])
    assert not (tmp_path / "col_off_hullbudget.csv").exists() and not any(c.startswith("h_") for c in pd.read_csv(tmp_path / "col_off_items.csv").columns)


def test_the_identity_check_compares_exactly_and_ignores_the_f7_columns():
    import numpy as np
    import pandas as pd

    from eval import voldial_hull_identity as HI
    ref = pd.DataFrame({"celltag": ["a", "a", "b"], "scene": ["s1", "s1", "s2"], "item_id": [1, 2, 1], "v_stock": [1.5, 2.5, np.nan], "gate_why": ["x", "y", "z"], "b_top": [0.1, 0.2, 0.3]})
    new = ref.copy()
    new["h_only_d2m1_ml"] = [9.0, 8.0, 7.0]                                                    # F7 columns are not compared
    assert HI.compare(new, ref)["pass"] is True
    bad = new.copy()
    bad.loc[1, "v_stock"] = 2.5 + 1e-12
    r = HI.compare(bad, ref)
    assert r["pass"] is False and r["different_columns"]["v_stock"]["n_different"] == 1
    bad = new.copy()
    bad.loc[0, "gate_why"] = "other"
    assert HI.compare(bad, ref)["pass"] is False and "gate_why" in HI.compare(bad, ref)["different_columns"]
    r = HI.compare(new.iloc[:2], ref)
    assert r["pass"] is False and r["n_rows_only_b"] == 1
    timed = new.assign(x_s_rf_timing_fit_solve_s=[1.0, 2.0, 3.0], x_s_rf_total_s=[1.0, 2.0, 3.0])
    ref2 = ref.assign(x_s_rf_timing_fit_solve_s=[1.1, 2.1, 3.1], x_s_rf_total_s=[5.0, 5.0, 5.0])
    r = HI.compare(timed, ref2)
    assert r["pass"] is True and r["ignored_columns"] == ["x_s_rf_timing_fit_solve_s", "x_s_rf_total_s"]           # wall-clock readings of the solver are listed, not compared
    extra = new.assign(new_col=1.0)
    r = HI.compare(extra, ref)
    assert r["pass"] is True and r["columns_only_a"] == ["new_col"]                            # reported, not a numerical difference


def test_the_shipped_spec_files_load():
    root = Path(__file__).resolve().parents[2] / "results/voldial/f7"
    assert HU.load_cfg(str(root / "hull_default.json")) == HU.load_cfg(None)
    assert HU.load_cfg(str(root / "hull_free.json"))["free"] is True and HU.load_cfg(str(root / "hull_free.json"))["budget"] is True
    assert HU.load_cfg(str(root / "hull_nobudget.json"))["budget"] is False and HU.load_cfg(str(root / "hull_nobudget.json"))["free"] is False


def test_the_wiring_summary_counts_entries_errors_and_mismatches(fake, hull_fake, tmp_path):
    from eval import voldial_hull_identity as HI
    V.run_cell(_cell(scene="s998060"), KNOBS, tmp_path / "r", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    w = HI.wiring([tmp_path / "r"])
    assert w["cells"] == 1 and w["rows"] == 1 and w["rows_with_f7"] == 1 and w["mismatch_rows"] == 1 and w["f7_error_rows"] == 0       # the fake summary carries no match flags
    V.run_cell(_cell(scene="s998061"), KNOBS, tmp_path / "r2", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    p = tmp_path / "r2" / _cell().celltag / "s998061.json"
    j = json.loads(p.read_text())
    j["rows"][0]["f7"].update(cand_count_matches_pipeline=True, carve_count_matches_pipeline=True, pts_outside_frac=0.01)
    p.write_text(json.dumps(j))
    w2 = HI.wiring([tmp_path / "r2"])
    assert w2["mismatch_rows"] == 0 and w2["pts_outside_frac"]["n"] == 1 and w2["f7_seconds_per_carve_run"]["n"] == 1
    off = V.run_cell(_cell(scene="s998062"), KNOBS, tmp_path / "r3", fake.tmp / "w")
    assert HI.wiring([tmp_path / "r3"])["no_f7_rows"] == 1


def test_a_failing_install_of_f7_never_stops_the_cell(fake, monkeypatch):
    class Boom:
        def __init__(self, cfg=None):
            pass

        def install(self):
            raise ImportError("foodscan.segment needs a library this node lacks")
    monkeypatch.setattr(HU, "HullRun", Boom)
    res = V.run_cell(_cell(scene="s998070"), KNOBS, fake.tmp / "on", fake.tmp / "w", hull={"d": [2.0], "m": [1], "variants": ["only"], "free": False, "budget": False})
    assert "error" not in res and res["rows"][0]["v_stock"] == 100.0 and res["rows"][0].get("f7") is None             # no F7 entry; the cell is the one without F7
    assert "needs a library" in res["hull_info"]["install_error_run1"]
