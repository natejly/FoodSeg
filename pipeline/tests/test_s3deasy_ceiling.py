"""The oracle ceilings of docs/S3D_EASY.md 0.9.11 (eval.s3deasy_ceiling) on SYNTHETIC rows whose component budget adds up exactly, and, where the committed round-1 file exists, on its rows."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_ceiling as C  # noqa: E402

ROUND1 = Path(__file__).resolve().parents[2] / "results/voldial/round1/r1_items.csv"
COMPONENTS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual")


def synth(n=14, seed=0) -> pd.DataFrame:
    """Term frame with the columns the ceilings read; the components add up to v_carve - truth by construction."""
    rng = np.random.default_rng(seed)
    rows = []
    for sensor in ("ip", "v3b"):
        for i in range(n):
            true = float(rng.uniform(8, 200))
            comp = {"support": rng.normal(0, 0.5), "top": rng.normal(-1, 1.0), "side": rng.normal(-2, 1.5), "bottom_vis": rng.normal(-0.3, 0.3), "hidden": rng.normal(-0.5, 1.0),
                    "neighbour": 0.0, "far": abs(rng.normal(0, 1.5)) * true / 40, "deep": -abs(rng.normal(0, 0.5)), "shell": -abs(rng.normal(1, 0.5)), "mesh_closing": 0.0,
                    "hidden_model": -abs(rng.normal(0.05, 0.02)) * true, "residual": rng.normal(0, 0.1)}
            comp = {k: float(v) for k, v in comp.items()}
            vc = true + sum(comp.values())
            env = vc * float(rng.uniform(1.05, 1.4))
            row = {"scene": f"s{i}", "item_id": 1, "gt_id": 1, "sensor": sensor, "capture": "T0", "category": f"c{i % 5}", "object": f"o{i}", "true_vol_ml": true, "gate_used": True, "v_stock": vc, "v_carve": vc,
                   "v_plane": env * 0.85, "v_env": env, "x_height_med_mm": 30.0, "b2_carve_raw_ml": vc - comp["shell"] - comp["hidden_model"], "b2_survivors_ml": vc - comp["shell"] - comp["hidden_model"],
                   "b2_true_prism_waste_ml": float(rng.uniform(0, 0.25) * true), "b2_total_ml": vc - true, "b2_v_final_ml": vc, "b2_gt_ml": true, "b2_check_sum": 0.0}
            row.update({f"b2_{k}": v for k, v in comp.items()})
            rows.append(row)
    return pd.DataFrame(rows)


def test_oracle_errors_are_the_remaining_components():
    T = synth()
    O = C.ceilings(T)
    g = lambda c: T[c].to_numpy(float)                                                      # noqa: E731
    true = g("true_vol_ml")
    rest1 = sum(g(f"b2_{k}") for k in ("support", "top", "side", "bottom_vis", "neighbour", "deep", "shell", "mesh_closing", "residual"))
    rest2 = sum(g(f"b2_{k}") for k in ("support", "neighbour", "deep", "mesh_closing", "residual"))
    assert np.allclose(O["O_hid1"] - true, rest1, atol=1e-9)
    assert np.allclose(O["O_hid2"] - true, rest2, atol=1e-9)
    chk = C.check_identity(T)
    assert chk["ok"] and chk["O_hid1_error_vs_rest"] < 1e-9 and chk["O_hid2_error_vs_rest"] < 1e-9


def test_oracle_reaches_truth_when_only_hidden_far_and_model_are_present():
    """With every other component zero the first oracle IS the truth, the second too; O_plane is the envelope minus the prism waste."""
    T = synth()
    for k in ("support", "top", "side", "bottom_vis", "neighbour", "deep", "shell", "mesh_closing", "residual"):
        T[f"b2_{k}"] = 0.0
    T["v_carve"] = T["true_vol_ml"] + T["b2_hidden"] + T["b2_far"] + T["b2_hidden_model"]
    T["b2_v_final_ml"] = T["v_carve"]
    T["b2_total_ml"] = T["v_carve"] - T["true_vol_ml"]
    O = C.ceilings(T)
    assert np.allclose(O["O_hid1"], T["true_vol_ml"], atol=1e-9)
    assert np.allclose(O["O_hid2"], T["true_vol_ml"], atol=1e-9)
    assert np.allclose(O["O_plane"], T["v_env"] - T["b2_true_prism_waste_ml"], atol=1e-12)


def test_clipped_variants_respect_the_clip():
    T = synth()
    T.loc[0, "b2_hidden"], T.loc[0, "b2_far"] = -5.0, 0.0                                   # U < 0: the clipped oracle gives up (adds nothing)
    T.loc[1, "b2_hidden"], T.loc[1, "b2_far"] = 0.9 * T.loc[1, "b2_survivors_ml"], 0.0       # U above half the survivors: clipped to half
    O = C.ceilings(T)
    vc, hm = T["v_carve"].to_numpy(float), T["b2_hidden_model"].to_numpy(float)
    assert O["O_hid1c"][0] == pytest.approx(vc[0] - hm[0])
    assert O["O_hid1c"][1] == pytest.approx(vc[1] - hm[1] - 0.5 * T["b2_survivors_ml"].iloc[1])
    assert O["O_hid1"][0] == pytest.approx(vc[0] - hm[0] + 5.0)


def test_context_rows_have_every_configuration_and_a_zero_self_difference():
    T = synth()
    rows, chk = C.context_rows(T, "T0", "B", "all46", B=200)
    df = pd.DataFrame(rows)
    assert chk["ok"]
    for pop in C.POPS:
        names = set(df[df["pop"] == pop]["config"])
        assert set(C.BASELINES) | set(C.CEILINGS) <= names
    p = df[(df["pop"] == "all") & (df["config"] == "plane|stock")].iloc[0]
    assert p["d_plane"] == 0.0 and p["n_ip"] == 14 and p["n_v3b"] == 14
    o = df[(df["pop"] == "all") & (df["config"] == "O_hid2")].iloc[0]
    assert o["score"] < df[(df["pop"] == "all") & (df["config"] == "stock|stock")].iloc[0]["score"]


def test_flagged_scenes_are_removed_in_the_second_set():
    T = synth(n=14)
    T.loc[T["scene"].isin(["s0", "s1"]), "scene"] = ["s998000", "s998025"] * 2
    T2 = T[~T["scene"].isin(C.FLAGGED)].reset_index(drop=True)
    assert len(T2) == len(T) - 4
    rows, _ = C.context_rows(T2, "T0", "B", "without6", B=100)
    assert {r["set"] for r in rows} == {"without6"}


@pytest.mark.skipif(not ROUND1.exists(), reason="the committed round-1 rows are not present")
def test_round1_rows_satisfy_the_budget_identity_at_every_capture_and_rung():
    items = pd.read_csv(ROUND1, low_memory=False)
    for rung in C.RUNGS:
        for cap in C.CAPTURES:
            T = C.term_frame(items, cap, rung)
            assert len(T) == 92
            chk = C.check_identity(T)
            assert chk["ok"], (rung, cap, chk)
