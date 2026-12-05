"""eval.mfa_leakcheck: the outside look at the table for PAR (track MAIN/mf3d-arms).  Synthetic rows; a planted leak must be found, a clean table must pass."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import mfa_leakcheck as L  # noqa: E402


def rows(n: int = 60, seed: int = 0):
    rng = np.random.default_rng(seed)
    mass = rng.uniform(50, 400, n)
    vol = mass / rng.uniform(0.6, 1.1, n)                                       # correlated with the mass, but not a function of it
    kcal = mass * rng.uniform(0.5, 3.0, n)
    truth, par = [], []
    for i in range(n):
        key = {"arm": "BASE", "scene": f"s{i}", "role": "scored", "gid": "1", "pred_item": "1"}
        truth.append({**key, "true_mass_g": mass[i], "true_kcal": kcal[i], "true_density_g_ml": 1.0, "true_kcal_per_g": 2.0, "mass_ape": rng.uniform(0, 50), "mass_signed": rng.uniform(-30, 30),
                      "kcal_ape": rng.uniform(0, 50), "kcal_signed": rng.uniform(-30, 30), "mass_suspect": 0, "kcal_ok": 1, "kcal_pop": 1, "any_mass_suspect": 0})
        par.append({**key, "true_volume_ml": vol[i], "pred_volume_ml": vol[i] * rng.uniform(0.8, 1.2), "vol_ape": rng.uniform(0, 40), "vol_signed": rng.uniform(-20, 20), "pred_mass_g": mass[i] * rng.uniform(0.7, 1.3), "pred_name": "apple"})
    return par, truth


def test_a_clean_table_passes_and_the_volume_correlates_without_being_flagged():
    par, truth = rows()
    r = L.leakcheck(par, truth)
    assert r["ok"] and r["flags"] == [] and set(r["header_matches_of_forbidden_patterns"]) == {"vol_ape", "vol_signed"}
    assert r["closest_by_rank_correlation"]["true_mass_g"][0]["column"] in ("true_volume_ml", "pred_mass_g", "pred_volume_ml")


@pytest.mark.parametrize("name,fn,relation", [("leak_copy", lambda m, k: m, "equal"), ("leak_ratio", lambda m, k: 3.0 * m, "constant ratio"), ("leak_offset", lambda m, k: m + 17.0, "constant offset"),
                                              ("leak_monotone", lambda m, k: np.sqrt(k), "identical ranks")])
def test_a_planted_leak_is_found(name, fn, relation):
    par, truth = rows()
    for p, t in zip(par, truth):
        p[name] = fn(t["true_mass_g"], t["true_kcal"])
    r = L.leakcheck(par, truth)
    assert not r["ok"] and any(f["column"] == name and f["relation"].startswith(relation) for f in r["flags"]), r["flags"]


def test_a_forbidden_header_name_fails_even_when_the_values_are_harmless():
    par, truth = rows()
    for p in par:
        p["kcal_ok"] = 1
        p["sheet_note"] = np.random.default_rng(1).uniform()
    r = L.leakcheck(par, truth)
    assert not r["ok"] and "kcal_ok" in r["columns_named_like_a_truth_column"] and "sheet_note" in r["header_matches_of_forbidden_patterns"]


def test_the_two_tables_must_hold_the_same_rows():
    par, truth = rows()
    with pytest.raises(SystemExit, match="same rows"):
        L.leakcheck(par[:-1], truth)
