"""Tests of eval.s3dfit_ceil_score (docs/S3D_FIT.md 0.12 (f)) on SYNTHETIC rows with known errors: the metrics (per-sensor median APE, score = the worse sensor's, signed median, p90), the paired differences,
the pairing and the populations, the alignment / category / convexity summaries and the extent summaries."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_ceil_score as SS  # noqa: E402

CATS = ["a", "b", "c", "d"]
FACTOR = {"stock|stock": 1.10, "plane|stock": 1.08, "blend|w0.75": 1.05, "S_hid": 0.95, "S_ext": 0.80, "O_ext": 0.85, "O_hid1": 1.02, "O_hid2": 1.01, "TRUE|V_close": 1.03, "TRUE|V_tight": 0.97,
          "TRUE|V_mesh": 1.0, "TRUE|V_close_unclipped": 1.04, "TRUE|V_tight_shell": 0.99, "SAM|aligned": 1.06, "SAM|V_close": 1.07, "SAM|V_tight": 0.93, "SAM|V_mesh": 1.04, "SAMbest|aligned": 1.02, "SAMbest|V_close": 1.03,
          "SAMbest|V_tight": 0.98, "SAMbest|V_mesh": 1.01, "SAM8|aligned": 1.01, "SAM8|V_close": 1.02, "SAM8|V_tight": 0.99, "SAM8|V_mesh": 1.0, "SAM|V_close_unclipped": 1.08, "SAM|V_tight_shell": 0.96}


def synth_rows(n_scenes=12, drop=None):
    rows = []
    for i in range(n_scenes):
        scene, cat = f"s{i:03d}", CATS[i % 4]
        vt = 10.0 + 12.0 * i                                                                 # 10 .. 142 mL: the first two scenes are below 20 mL
        for masks, rung in SS.CONTEXTS:
            for sensor, off in (("ip", 0.00), ("v3b", 0.02)):
                base = dict(scene=scene, gt_id=1, item_id=1, category=cat, object=f"o{i}", sensor=sensor, masks=masks, rung=rung, true_vol_ml=vt, flagged=scene in ("s000", "s001"), gt_convexity=0.5 + 0.05 * i,
                            v_stock=vt * 1.1, v_carve=vt, v_plane=vt, v_env=vt, hidden_ml=1.0, celltag=f"EASY_T0_{sensor}_{rung}_{masks}_stock", n_meshes=np.nan, n_views=np.nan, frames_used="", fallback="", note="")
                for arm, f in FACTOR.items():
                    if drop and (scene, arm) == drop:
                        continue
                    rows.append({**base, "arm": arm, "kind": SS.kind_of(arm), "volume_ml": vt * (f + off), "iou": np.nan, "chamfer_mm": np.nan, "vol_ratio": np.nan, "spread_pct": np.nan, "best_frame": np.nan})
    return pd.DataFrame(rows)


def test_the_table_metrics_follow_the_known_errors():
    t = SS.table(synth_rows(), "Q1", SS.Q1_ARMS, B=200)
    g = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all46") & (t["pop"] == "all")].set_index("config")
    assert set(SS.Q1_ARMS) | {"stock|stock"} == set(g.index) and (g["n_items"] == 12).all() and (g["n_dropped"] == 0).all()
    for arm, f in FACTOR.items():
        if arm in g.index:
            assert g.loc[arm, "median_ip"] == pytest.approx(100 * abs(f - 1), abs=1e-9) and g.loc[arm, "median_v3b"] == pytest.approx(100 * abs(f + 0.02 - 1), abs=1e-9)
            assert g.loc[arm, "signed_ip"] == pytest.approx(100 * (f - 1), abs=1e-9)
            assert g.loc[arm, "score"] == pytest.approx(max(g.loc[arm, "median_ip"], g.loc[arm, "median_v3b"]))                     # the worse sensor's
            assert g.loc[arm, "score_lo"] <= g.loc[arm, "score"] <= g.loc[arm, "score_hi"] or g.loc[arm, "score_lo"] == g.loc[arm, "score_hi"]
    assert g.loc["TRUE|V_close", "d_plane"] == pytest.approx(g.loc["TRUE|V_close", "score"] - g.loc["plane|stock", "score"], abs=1e-9)
    assert g.loc["TRUE|V_close", "d_bl75"] == pytest.approx(g.loc["TRUE|V_close", "score"] - g.loc["blend|w0.75", "score"], abs=1e-9)
    assert g.loc["plane|stock", "d_plane"] == 0.0 and g.loc["TRUE|V_tight", "kind"] == "oracle" and g.loc["S_hid", "kind"] == "S" and g.loc["plane|stock", "kind"] == "baseline"
    ge = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all46") & (t["pop"] == "ge20")]
    assert (ge["n_items"] == 11).all()                                                                                              # 20 mL and above: 11 of the 12 (the true volumes are 10, 22, 34, ... mL)
    wo = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "without6") & (t["pop"] == "all")]
    assert (wo["n_items"] == 10).all()                                                                                              # without the two flagged scenes
    assert set(map(tuple, t[["masks", "rung"]].drop_duplicates().to_numpy())) == set(SS.CONTEXTS)


def test_the_budget_ceilings_may_be_absent_from_a_context():
    r = synth_rows()
    r = r[~((r["masks"] == "sam") & r["arm"].isin(["O_hid1", "O_hid2"]))]                                                          # the chain's masks have no O_hid rows
    t = SS.table(r, "Q1", SS.Q1_ARMS, B=100)
    sam = t[(t["masks"] == "sam") & (t["set"] == "all46") & (t["pop"] == "all")]
    gt = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all46") & (t["pop"] == "all")]
    assert "TRUE|V_close" in set(sam["config"]) and not ({"O_hid1", "O_hid2"} & set(sam["config"])) and {"O_hid1", "O_hid2"} <= set(gt["config"]) and (sam["n_items"] == 12).all()
    r2 = r[~((r["masks"] == "sam") & (r["arm"] == "TRUE|V_close"))]                                                                 # any other absent arm still empties the context
    assert "sam" not in set(SS.table(r2, "Q1", SS.Q1_ARMS, B=100)["masks"])


def test_the_tables_are_paired_on_the_items_every_arm_has():
    t = SS.table(synth_rows(drop=("s005", "TRUE|V_tight")), "Q1", SS.Q1_ARMS, B=100)
    g = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all46") & (t["pop"] == "all")]
    assert (g["n_items"] == 11).all() and (g["n_dropped"] == 1).all()
    t2 = SS.table(synth_rows(drop=("s005", "SAM|V_tight")), "Q1", SS.Q1_ARMS, B=100)                                                # an arm of the other table: not needed here
    assert (t2[(t2["masks"] == "gt") & (t2["rung"] == "B") & (t2["set"] == "all46") & (t2["pop"] == "all")]["n_items"] == 12).all()


def synth_align(n=12):
    r = []
    rng = np.random.default_rng(0)
    for i in range(n):
        for masks in ("gt", "sam"):
            for k in range(4):
                iou = 0.9 - 0.01 * i - 0.005 * k
                r.append({"scene": f"s{i:03d}", "masks": masks, "frame": f"f{k}", "category": CATS[i % 4], "object": f"o{i}", "true_ml": 100.0, "iou": iou, "chamfer_mm": 1.0 + 0.1 * i, "vol_ratio": 1.0 + 0.02 * (k - 1.5),
                          "start": "e0i" if k == 0 else "e0_yaw0_up", "iou_e0": iou - (0.05 if k == 3 else 0.0), "iou_e0i": iou - 0.01, "iou_icp_best": iou - 0.02, "n_polished": 3, "e0i_resid_mm": 1.0, "seconds": 5.0,
                          "iou8": iou + 0.01, "chamfer8_mm": 0.9, "vol_ratio8": 1.0, "k8": 1.05})
    return pd.DataFrame(r)


def test_the_alignment_summaries():
    s = SS.align_summary(synth_align(), B=100)
    m = s[(s["level"] == "mesh") & (s["masks"] == "gt") & (s["quantity"] == "iou")].iloc[0]
    iou = synth_align()
    iou = iou[iou["masks"] == "gt"]["iou"]
    assert m["n"] == 48 and m["median"] == pytest.approx(iou.median()) and m["p10"] == pytest.approx(np.percentile(iou, 10)) and m["p90"] == pytest.approx(np.percentile(iou, 90))
    it = s[(s["level"] == "item_median_over_views") & (s["masks"] == "gt") & (s["quantity"] == "iou")].iloc[0]
    assert it["n"] == 12 and it["median_lo"] <= it["median"] <= it["median_hi"]
    best = s[(s["level"] == "item_best_view") & (s["masks"] == "gt") & (s["quantity"] == "iou")].iloc[0]
    assert best["median"] == pytest.approx(np.median([0.9 - 0.01 * i for i in range(12)]))                                         # the best view of item i has k = 0
    st = s[(s["level"] == "starts") & (s["masks"] == "gt")].set_index("quantity")
    assert st.loc["share_best_start_is_e0i", "median"] == pytest.approx(0.25) and st.loc["share_e0_start_alone_misses_by_over_0.02", "median"] == pytest.approx(0.25)
    assert st.loc["iou_minus_iou_e0i_start_only", "median"] == pytest.approx(0.01)
    assert s[(s["level"] == "mesh_8_parameters") & (s["quantity"] == "iou8_minus_iou7")].iloc[0]["median"] == pytest.approx(0.01)


def test_the_category_and_convexity_tables():
    rows, ar = synth_rows(), synth_align()
    c = SS.by_group(rows, ar, "category")
    assert set(c["category"]) == set(CATS) and (c["n_items"] == 3).all()
    row = c[c["category"] == "a"].iloc[0]
    assert row["ape_plane|stock"] == pytest.approx(8.0 - 0.0, abs=1.1) and row["ape_SAM|V_close"] == pytest.approx(100 * np.median([0.07, 0.09]), abs=1e-9)    # both sensors pooled: ip 7 %, v3b 9 %
    assert row["signed_SAM|V_tight"] == pytest.approx(100 * np.median([-0.07, -0.05]), abs=1e-9)
    assert row["n_meshes"] == 12 and row["iou_median"] == pytest.approx(np.median([0.9 - 0.01 * i - 0.005 * k for i in (0, 4, 8) for k in range(4)]))
    cv = SS.by_group(rows, ar, "convex")
    assert set(cv["convex"]) == {"concave", "convex"} and cv["n_items"].sum() == 12
    assert cv[cv["convex"] == "convex"]["n_items"].iloc[0] == sum(1 for i in range(12) if 0.5 + 0.05 * i >= SS.CONVEX_CUT)


def synth_extent():
    r = []
    for cap, r_L in (("T0", 0.8), ("T6", 0.97)):
        for i in range(12):
            for sensor in ("ip", "v3b"):
                r.append({"capture": cap, "celltag": "x", "scene": f"s{i:03d}", "sensor": sensor, "masks": "gt", "rung": "B", "category": CATS[i % 4], "true_vol_ml": 100.0, "r_h": 0.95, "r_L": r_L + 0.001 * i, "r_W": 1.0,
                          "s_ext": np.sqrt(0.95 * (r_L + 0.001 * i)), "s_ext_cubed": (0.95 * (r_L + 0.001 * i)) ** 1.5, "cover_2mm": 0.6 if cap == "T0" else 0.9, "az_gap_deg": 80.0 + i if cap == "T0" else 12.0,
                          "n_cams": 24})
    return pd.DataFrame(r)


def test_the_extent_summaries_and_the_paired_t6_against_t0():
    ext = synth_extent()
    s = SS.extent_summary(ext, B=100)
    g = s[(s["capture"] == "T0") & (s["sensor"] == "ip")].set_index("quantity")
    assert g.loc["r_L", "median"] == pytest.approx(0.8 + 0.001 * 5.5) and g.loc["r_L", "n"] == 12 and g.loc["r_L", "median_lo"] <= g.loc["r_L", "median"] <= g.loc["r_L", "median_hi"]
    assert g.loc["signed_cube_pct", "median"] == pytest.approx(100 * (np.median((0.95 * (0.8 + 0.001 * np.arange(12))) ** 1.5) - 1))
    assert g.loc["long_cube_pct", "median"] == pytest.approx(100 * (np.median((0.8 + 0.001 * np.arange(12)) ** 1.5) - 1)) and g.loc["height_cube_pct", "median"] == pytest.approx(100 * (0.95 ** 1.5 - 1))
    assert g.loc["width_cube_pct", "median"] == pytest.approx(0.0)
    p = SS.extent_paired(ext, B=100).set_index(["sensor", "quantity"])
    assert p.loc[("ip", "r_L"), "median_diff"] == pytest.approx(0.97 - 0.8) and p.loc[("ip", "r_L"), "n"] == 12 and p.loc[("ip", "az_gap_deg"), "median_T6"] == pytest.approx(12.0)
    c = SS.extent_corr(ext)
    assert {"az_gap_deg"} <= set(c["x"]) and c[(c["capture"] == "T0") & (c["x"] == "az_gap_deg") & (c["y"] == "r_L")]["spearman"].iloc[0] == pytest.approx(1.0)       # az gap and r_L both rise with the scene index at T0


def test_main_writes_every_table(tmp_path):
    rows, ar, ext = synth_rows(), synth_align(), synth_extent()
    rows.to_csv(tmp_path / "item_rows.csv", index=False)
    ar.to_csv(tmp_path / "align_rows.csv", index=False)
    ext.to_csv(tmp_path / "extent_rows.csv", index=False)
    assert SS.main(["--rows", str(tmp_path), "--out", str(tmp_path / "o"), "--B", "100"]) == 0
    assert {p.name for p in (tmp_path / "o").iterdir()} == {"q1_tables.csv", "q2_tables.csv", "align_summary.csv", "by_category.csv", "by_convexity.csv", "extent_summary.csv", "extent_paired.csv", "extent_corr.csv"}
    q2 = pd.read_csv(tmp_path / "o" / "q2_tables.csv")
    assert {"SAM|aligned", "SAMbest|V_close", "SAM8|V_tight"} <= set(q2["config"])
