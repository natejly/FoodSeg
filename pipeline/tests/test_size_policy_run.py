"""eval.size_policy_report / size_policy_run / size_policy_par: the report frames, the driver stages (select, tables, hold) and the matched-pose stage (C0 cross-check first, then RF and G) on synthetic rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from eval import size_policy as SP  # noqa: E402
from eval import size_policy_par as PR  # noqa: E402
from eval import size_policy_report as RP  # noqa: E402
from eval import size_policy_run as RUN  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from test_size_policy_study import REAL, synth, validation  # noqa: E402


def joined(seed=0):
    """Synthetic rows of the sets A (with HOLD families), B, C (T2 and the two repeat captures) and D in the layout of the collected + joined items."""
    d = synth("size", seed, n_scenes_a=50, n_scenes_b=40)
    rng = np.random.default_rng(seed + 11)
    d["n_gt"] = 1
    d["gate_used"] = (d["geom_vol_ml"] == d["dual_v_carve"])
    scene_no = d["scene"].str[1:].astype(int)
    d["recipe"] = np.where(scene_no % 2 == 0, "v1", "v2")
    conv = {}
    d["gt_convexity"] = [conv.setdefault((s, i), float(rng.uniform(0.6, 1.0))) for s, i in zip(d["scene"], d["item_id"])]
    parts = [d]
    v = validation("size", seed + 1, 40)
    v["scene"] = "c" + v["scene"]
    v["n_gt"], v["gate_used"], v["recipe"], v["gt_convexity"] = 1, True, "v1", 0.9
    c_parts = [v]
    for cap in ("R2", "R3"):
        r = v.copy()
        r["capture"], r["celltag"] = cap, f"C_{cap}_ip"
        for col in ("geom_vol_ml", "dual_v_carve", "dual_v_plane"):
            r[col] = r[col] * np.exp(rng.normal(0, 0.03, len(r)))
        c_parts.append(r)
    parts += c_parts
    o = synth("size", seed + 2, n_scenes_a=8, n_scenes_b=1)
    o = o[(o["set"] == "A") & (o["sensor"] == "ip") & (o["capture"].isin(["T0", "T2"]))].copy()
    o["set"], o["scene"], o["hold"] = "D", "d" + o["scene"], 0
    o["n_gt"], o["gate_used"], o["recipe"], o["gt_convexity"] = 1, True, "v1", 0.9
    o["family"] = "food" + o["item_id"].astype(str)
    parts.append(o)
    df = pd.concat(parts, ignore_index=True)
    df["celltag"] = df["set"] + "_" + df["capture"] + "_" + df["sensor"]
    return df


@pytest.fixture(scope="module")
def world():
    return RUN.build_world(joined(), REAL)


def test_world_summary_roles_and_groups(world):
    s = world.summary
    assert s["rows_dropped"] == 0 and set(s["roles"]) == {"FIT", "HOLD", "CHECK"} and s["roles"]["HOLD"] > 0
    assert {"A:v1", "A:v2", "B:v1", "B:v2"} <= set(s["plates_by_recipe"])
    assert set(world.fit["set"]) == {"A", "B"} and (world.fit["hold"] == 0).all() and set(world.hold["set"]) == {"A"} and set(world.val["celltag"]) == {"C_T2_ip"}
    d = world.df
    assert set(d["band_true"]) <= set(SS.BAND_LABELS) and set(d["path"]) == {"carve", "plane"} and set(d["convex"]) == {"convex", "concave"}
    big = d["true_vol_ml"] >= 80
    assert (d.loc[big, "band_true"] == ">=80").all() and (d.loc[d["true_vol_ml"] < 10, "band_true"] == "<10").all()
    assert (d["band_s"] == [SS.BAND_LABELS[i] for i in SS.band_index(SP.floor(d["dual_v_carve"]))]).all()


def test_world_refuses_incomplete_fit_rows(tmp_path):
    p = tmp_path / "items.csv"
    joined().query("set == 'A'").to_csv(p, index=False)
    with pytest.raises(SystemExit, match="FIT rows are incomplete"):
        RUN.load_world([p], None)


def test_world_rejects_a_scene_in_two_sets_and_duplicates():
    d = joined()
    d.loc[d["set"] == "D", "scene"] = d.loc[d["set"] == "A", "scene"].iloc[0]
    with pytest.raises(ValueError, match="two sets"):
        RUN.build_world(d, REAL)
    d = joined()
    with pytest.raises(ValueError, match="duplicate"):
        RUN.build_world(pd.concat([d, d.iloc[:3]], ignore_index=True), REAL)


def test_error_stats_with_all_and_intervals(world):
    fit = world.fit
    outs = SS.lofo_outputs(fit, ("P0", "P2", "P3"))
    d2, o2 = RP.with_all(fit, "recipe"), RP.tile_outs(outs)
    st = RP.error_stats(d2, o2, ("P0", "P2", "P3"), ["recipe", "capture", "sensor", "band_true"])
    assert set(st["recipe"]) == {"v1", "v2", "all"}
    pooled = st[(st["recipe"] == "all") & (st["policy"] == "P0")]
    assert pooled["n"].sum() == len(fit)                                                         # the pooled cells partition the rows
    split = st[(st["recipe"] != "all") & (st["policy"] == "P0")]
    assert split["n"].sum() == len(fit)
    row = st[(st["recipe"] == "all") & (st["capture"] == "T2") & (st["sensor"] == "ip") & (st["band_true"] == "<10") & (st["policy"] == "P3")].iloc[0]
    sub = fit[(fit["capture"] == "T2") & (fit["sensor"] == "ip") & (fit["true_vol_ml"] < 10)]
    m = ((fit["capture"] == "T2") & (fit["sensor"] == "ip") & (fit["true_vol_ml"] < 10)).to_numpy()
    assert row["n"] == len(sub) and row["median_ape"] == pytest.approx(np.median(SP.ape(outs["P3"][m], sub["true_vol_ml"])))
    draws = SS.Draws(d2["scene"].astype(str), 100, 5)
    st2 = RP.add_intervals(st, d2, o2, ["recipe", "capture", "sensor", "band_true"], ("P0", "P3"), draws, "scene")
    r = st2[(st2["recipe"] == "all") & (st2["capture"] == "T2") & (st2["sensor"] == "ip") & (st2["band_true"] == "<10") & (st2["policy"] == "P3")].iloc[0]
    assert r["ape_lo"] <= r["median_ape"] <= r["ape_hi"] + 1e-9 and r["d_P0_hi"] < 0 and np.isnan(st2[st2["policy"] == "P2"]["ape_lo"]).all()


def test_stage_select_tables_hold_write_the_declared_files(world, tmp_path):
    out = tmp_path / "res"
    r = RUN.stage_select(world, out, 60)
    for f in ("rows_summary.json", "lofo_folds.csv", "selection.json", "scores.csv", "band_balanced.csv", "guards.csv", "deployed_params.json", "decision.txt"):
        assert (out / f).exists(), f
    sel = json.loads((out / "selection.json").read_text())
    assert sel["primary_reading"] == "R2" and set(sel["decisions"]) == {"R1", "R2"} and sel["decisions"]["R2"]["result"] == r["R2"]["result"]
    sc = pd.read_csv(out / "scores.csv")
    assert list(sc["policy"]) == list(SP.POLICIES) and {"score", "score_fam_lo", "score_scn_hi", "d_P0_fam_hi", "d_P2_scn_lo"} <= set(sc.columns)
    bb = pd.read_csv(out / "band_balanced.csv")
    assert set(bb["table"]) == {"T2/ip", "T2/v3b", "worse"} and bb[bb["table"] != "worse"][[f"n_{lab}" for lab in SS.BAND_LABELS]].notna().all().all()
    gd = pd.read_csv(out / "guards.csv")
    assert list(gd["policy"]) == list(SP.POLICIES) and gd["all_ok"].dtype == bool and "g3_cell1_diff" in gd.columns
    folds = pd.read_csv(out / "lofo_folds.csv")
    assert set(folds["family"]) == set(world.fit["family"])
    RUN.stage_tables(world, out, 40, plates3=sorted(world.val["scene"].unique()))
    for f in ("fit_by_band", "fit_by_band_s", "fit_by_path", "fit_by_capture", "fit_by_convexity", "fit_by_family", "fit_by_family_T2_ip", "validation_by_band", "validation_by_path",
              "validation_overall", "older_by_band", "older_overall", "validation_three_capture", "real_cells"):
        assert (out / f"{f}.csv").exists(), f
    tc = pd.read_csv(out / "validation_three_capture.csv")
    assert (tc["n_items"] > 0).all() and {"T2_median_ape", "R2_median_ape", "R3_median_ape", "median3_median_ape"} <= set(tc.columns)
    rc = pd.read_csv(out / "real_cells.csv")
    assert len(rc) == 4 and "P3_ape" in rc.columns
    assert not (out / "hold.json").exists()                                                      # the HOLD items are not read before the HOLD stage
    RUN.stage_hold(world, out, 40)
    h = json.loads((out / "hold.json").read_text())
    pol = sel["decisions"]["R2"]["hold_policy"]
    assert pol in h["scoring"] and set(h["scoring"][pol]["tables"]) == {"T0/ip", "T2/ip", "T2/v3b"} and h["labels"]["R2"][0] == pol
    assert set(pd.read_csv(out / "hold_by_family.csv")["family"]) == set(world.hold["family"])
    assert not set(world.fit["family"]) & set(pd.read_csv(out / "hold_by_family.csv")["family"])


def test_three_capture_median_uses_only_items_in_all_three_captures(world):
    params = SS.fit_params(world.fit, ("P0", "P2", "P3"))
    rep = world.rep.copy()
    drop = rep[(rep["capture"] == "R3")].index[:5]                                                # five items lose their third capture
    rep = rep.drop(drop).reset_index(drop=True)
    t = RP.three_capture(rep, params, ("P0", "P3"))
    full = RP.three_capture(world.rep, params, ("P0", "P3"))
    assert int(t["n_items"].iloc[0]) == int(full["n_items"].iloc[0]) - 5
    one = t[t["policy"] == "P0"].iloc[0]
    assert one["median3_median_ape"] >= 0 and np.isfinite(one["T2_median_ape"])
    only = RP.three_capture(world.rep, params, ("P0",), plates=sorted(world.val["scene"].unique())[:3])
    assert int(only["n_plates"].iloc[0]) == 3


def test_real_table_and_params_text(world):
    params = SS.fit_params(world.fit)
    rt = RP.real_table(REAL, params, SP.POLICIES)
    assert len(rt) == 4 and rt["P0_ape"].iloc[0] == pytest.approx(100 * abs(98.8 - 90.5) / 90.5)
    assert RP.params_text("P0", {}) == "none" and "tau = " in RP.params_text("P3", params["P3"]) and "factor" in RP.params_text("P2", params["P2"])


# ------------------------------------------------------------------ the matched-pose stage
def par_rows(world, cond, n_plates=None, scale=1.0, sets=("S285",), caps=("T0", "T2")):
    """PAR-format rows built from this study's own rows (same volumes times `scale`), so the C0 cross-check is exact when scale = 1."""
    m = world.df[(world.df["set"] == "A") & (world.df["sensor"] == "ip")]
    plates = sorted(m["scene"].unique())[:n_plates]
    rows = []
    for _, r in m[m["scene"].isin(plates)].iterrows():
        if r["capture"] not in caps:
            continue
        rows.append({"set": "S285", "capture": r["capture"], "condition": cond, "scene": r["scene"], "item_id": int(r["item_id"]), "true_vol_ml": r["true_vol_ml"], "v_stock_ml": r["geom_vol_ml"] * scale,
                     "v_carve_ml": r["dual_v_carve"] * scale, "v_plane_ml": r["dual_v_plane"] * scale, "gate_path": "carve" if r["gate_used"] else "plane", "n_gt": 1, "scored": 1, "eligible": 1})
    return pd.DataFrame(rows)


def test_crosscheck_c0_passes_on_equal_rows_and_reports_differences(world):
    par = par_rows(world, "C0", 6)
    s, items, rec = PR.crosscheck_c0(par, world.df)
    assert rec["status"] == "PASS" and rec["n_items_differing"] == 0 and len(items) == 0 and s["n_compared"].min() > 0
    bad = par.copy()
    bad.loc[bad.index[2], "v_carve_ml"] += 0.5
    bad = bad.drop(bad.index[4])
    s, items, rec = PR.crosscheck_c0(bad, world.df)
    assert rec["status"] == "DIFFERENCES" and rec["n_items_differing"] == 1 and len(items) == 1 and items.iloc[0]["column"] == "carve" and s["n_only_mine"].max() >= 1


def test_load_par_filters_to_the_eligible_single_owner_items(tmp_path, world):
    par = par_rows(world, "RF", 4)
    par.loc[par.index[0], "eligible"] = 0
    par.loc[par.index[1], "n_gt"] = 2
    (tmp_path / "items_S285.csv").parent.mkdir(exist_ok=True)
    par.to_csv(tmp_path / "items_S285.csv", index=False)
    got = PR.load_par(tmp_path)
    assert len(got) == len(par) - 2
    assert PR.load_par(tmp_path / "nothing") is None
    par.drop(columns=["gate_path"]).to_csv(tmp_path / "items_S285.csv", index=False)
    with pytest.raises(ValueError, match="lacks columns"):
        PR.load_par(tmp_path)


def test_stage_par_flag_and_order(world, tmp_path):
    out = tmp_path / "res"
    RUN.stage_select(world, out, 60)
    pd_dir = tmp_path / "par"
    pd_dir.mkdir()
    PR.stage_par(world, out, 40, pd_dir)                                                          # no rows at all: a note, no flag
    assert "undecided" in (out / "matched_poses.md").read_text() and not (out / "par_flag.json").exists()
    rf = par_rows(world, "RF", None, 0.97)
    rf = rf[rf["scene"].isin(sorted(world.df[(world.df["recipe"] == "v1") & (world.df["set"] == "A")]["scene"].unique()))]                 # RF only on the recipe-v1 plates
    g = par_rows(world, "G", None, 1.0)
    c0 = par_rows(world, "C0", 6)
    pd.concat([rf, g, c0], ignore_index=True).to_csv(pd_dir / "items_S285.csv", index=False)
    PR.stage_par(world, out, 40, pd_dir)
    pf = json.loads((out / "par_flag.json").read_text())
    assert pf["crosscheck"]["status"] == "PASS" and pf["flag"]["policy"] == json.loads((out / "selection.json").read_text())["decisions"]["R2"]["hold_policy"]
    assert isinstance(pf["flag"]["simulator_poses_only"], bool) and pf["flag"]["plates"] > 0
    t = pd.read_csv(out / "par_matched_tables.csv")
    assert set(t["condition"]) == {"RF", "G"} and set(t[t["condition"] == "RF"]["plates_of"]) == {"all", "v1"} and set(t[t["condition"] == "G"]["plates_of"]) == {"all", "v1", "v2"}
    assert "P5" not in set(t["policy"])
    own = pd.read_csv(out / "par_own_rows_T2_ip.csv")
    assert set(own["rows_of"]) == {"all", "v1", "v2"}
