"""eval.lowring_agg on synthetic surfbias rows: the pre-declared split, the paired bootstrap, the frac variants and the decision rule do what docs/LOW_RING.md section 0 says."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import lowring_agg as L  # noqa: E402

SCENES = [f"s9020{n:02d}" for n in (0, 1, 4, 5, 8, 9, 12, 13, 16, 17, 20, 21, 24, 28, 29, 32, 33, 36, 40, 41)]


def _rows(rng, arm, effect=0.0, frac_scale=1.0, shift=0.0):
    out = {g: [] for g in L.RUNGS}
    base = np.random.default_rng(5)                          # item truth / base errors shared by every arm
    for s in SCENES:
        kind = "plate" if L.scene_num(s) % 2 == 0 else "bowl"
        for i in (1, 2, 3):
            gt = float(base.uniform(20, 80))
            hid = float(base.uniform(0.04, 0.12)) * gt
            far = float(base.uniform(0.0, 0.08)) * gt
            frac = float(base.uniform(0.03, 0.09)) * gt
            noise = float(base.normal(0, 0.03)) * gt
            for g in L.RUNGS:
                h2, f2 = hid * (1 - effect), far * (1 - effect)
                fr = frac * frac_scale
                tot = h2 + f2 - fr + noise + shift * gt
                out[g].append({"id": i, "gt_ml": gt, "total_ml": tot, "hidden": h2, "far": f2, "bottom_vis": 0.0, "hidden_model": -fr, "shell": 0.0, "kind": kind,
                               "convexity": 0.7 + 0.25 * (i % 2), "path": "carve", "name": "x"})
    return out


def _write(root, arm, rows):
    for g, items in rows.items():
        d = root / arm / g / arm
        d.mkdir(parents=True, exist_ok=True)
        i = 0
        for s in SCENES:
            (d / f"{s}.json").write_text(json.dumps({"scene": s, "set": arm, "rung": g, "items": items[i:i + 3], "skipped": []}))
            i += 3


def test_split_and_helpers():
    assert L.half_of("s902000") == "A" and L.half_of("s902001") == "A" and L.half_of("s902004") == "B" and L.half_of("s902005") == "B" and L.half_of("s902008") == "A"
    assert L.half_of("s901000") == "A" and L.half_of("s901004") == "B" and L.half_of("s901008") == "A"
    kinds = {h: {("plate" if L.scene_num(s) % 2 == 0 else "bowl") for s in SCENES if L.half_of(s) == h} for h in "AB"}
    assert kinds["A"] == kinds["B"] == {"plate", "bowl"}                       # each half holds both dishes
    r = {"total_ml": -2.0, "gt_ml": 40.0, "hidden": 1.0, "far": 0.5, "bottom_vis": 0.25, "hidden_model": -3.0, "path": "carve"}
    assert abs(L.ape(r) - 5.0) < 1e-12 and abs(L.signed(r) + 5.0) < 1e-12 and abs(L.mech(r) - 3.75) < 1e-12 and abs(L.mech(r, True) - 4.375) < 1e-12
    assert L.frac_ml(r) == 3.0 and L.frac_ml({**r, "path": "plane"}) == 0.0
    assert L.v_prime_err(r, 1.0) == -2.0 and L.v_prime_err(r, 0.0) == 1.0 and L.v_prime_err(r, 2.0) == -5.0
    rows = [{"total_ml": 2.0 - 3.0 * 0.0, "gt_ml": 50.0, "hidden_model": -3.0, "path": "carve"} for _ in range(5)]
    assert abs(L.fit_k(rows) - (1 + 2 / 3)) < 0.03                               # error +2 mL, f = 3 mL: 2 + (1 - k) 3 = 0 at k = 1 + 2/3
    rows = [{"total_ml": -2.0, "gt_ml": 50.0, "hidden_model": -3.0, "path": "carve"} for _ in range(5)]
    assert abs(L.fit_k(rows) - (1 - 2 / 3)) < 0.03


def test_paired_bootstrap_and_decision(tmp_path):
    rng = np.random.default_rng(0)
    _write(tmp_path, "T0", _rows(rng, "T0"))
    _write(tmp_path, "T2", _rows(rng, "T2", effect=0.6))                         # hidden + far cut by 60 %: a real, large gain
    _write(tmp_path, "T3", _rows(rng, "T3", effect=0.0))                         # identical to T0: null
    _write(tmp_path, "T4", _rows(rng, "T4", effect=-1.5, shift=0.04))            # worse: more hidden / far, positive bias
    res = L.study(tmp_path, ("T0", "T2", "T3", "T4"), L.RUNGS, tmp_path / "out", boot=300)
    assert res["scenes_excluded"] == [] and len(res["scenes_complete"]) == len(SCENES)
    d2 = res["paired"]["T2"]["B"]["ape"]
    assert d2["n"] == 3 * len(SCENES) and d2["delta"][2] < 0 and d2["delta"][0] < d2["base"][0] - d2["arm"][0] + 1e-9 + 1e-6 and d2["share_improved"] > 0.5
    assert res["paired"]["T2"]["NP"]["mech"]["delta"][2] < 0
    dnull = res["paired"]["T3"]["B"]["ape"]["delta"]
    assert abs(dnull[0]) < 1e-9 and dnull[1] <= 0 <= dnull[2]
    assert res["paired"]["T4"]["B"]["ape"]["delta"][1] > 0
    dec = res["decision"]
    assert dec["T2"]["label"] in ("ADOPT", "ADOPT WITH FRAC REFIT") and dec["T3"]["label"] == "NULL" and dec["T4"]["label"] == "HARMFUL"
    assert (tmp_path / "out" / "summary.md").exists() and (tmp_path / "out" / "items.csv").exists()
    assert res["paired"]["T2"]["strata"]["plate"]["ape@B"]["n"] > 0
    md = (tmp_path / "out" / "summary.md").read_text()
    assert "Decision rule" in md and "frac interaction" in md


def test_frac_study_recovers_scale_out_of_fold(tmp_path):
    rng = np.random.default_rng(1)
    _write(tmp_path, "T0", _rows(rng, "T0"))
    _write(tmp_path, "T2", _rows(rng, "T2", effect=0.6, frac_scale=2.0))        # frac over-subtracts by 2x: fitted k < 1 should help
    R = L.load_all(tmp_path, ("T0", "T2"), L.RUNGS)
    sc = set(SCENES)
    F = L.frac_study(R, ("T0", "T2"), "B", sc, "T0", n=200)
    t = F["T2"]["pooled out-of-fold"]
    assert F["T2"]["k_fit_on_A"] < 1.0 and F["T2"]["k_fit_on_B"] < 1.0
    assert t["delta_c_vs_a"][2] < 0                                              # held-out refit beats the stock frac for this arm
    assert t["c_fitted"]["ape"][0] < t["a_stock"]["ape"][0]
    assert "fit A -> check B" in F["T2"] and "fit B -> check A" in F["T2"]
    assert "delta_c_vs_T0a" in t
