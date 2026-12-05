"""The item-rows builder (eval.s3deasy_rows): the join of the fits to the round-1 rows, the category of the SCENE, the baselines, the oracles and the checks that stop a build."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import s3deasy_leak as L  # noqa: E402
from eval import s3deasy_rows as RW  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402

SCENES = {"s998000": {"category": "apple", "object": "obj_a", "split": "DEV"}, "s998001": {"category": "apple", "object": "obj_b", "split": "DEV"}, "s998005": {"category": "avocado", "object": "obj_c", "split": "TEST"}}


def r1_row(scene="s998001", masks="sam", rung="B", sensor="ip", item_id=2, gt_id=1, name="food", category="apple", v_carve=80.0, **kw):
    d = {"celltag": f"EASY_T0_{sensor}_{rung}_{masks}_stock", "scene": scene, "capture": "T0", "sensor": sensor, "rung": rung, "masks": masks, "knob": "stock", "split": "DEV", "item_id": item_id, "gt_id": gt_id, "name": name,
         "category": category, "true_vol_ml": 100.0, "n_gt": 1, "scored": True, "v_stock": 120.0, "v_carve": v_carve, "v_plane": 95.0, "v_env": 110.0, "gt_convexity": 0.9, "b2_hidden_model": -3.0}
    d.update(kw)
    return d


def r1_df(*rows):
    return pd.DataFrame(list(rows))


def fit_json(scene="s998001", masks="sam", rung="B", sensor="ip", iid=2, v_carve=80.0, hidden=3.0, leak=None):
    return {"scene": scene, "masks": masks, "iid": iid, "rung": rung, "sensor": sensor, "celltag": f"EASY_T0_{sensor}_{rung}_{masks}_stock", "n_views": 12, "n_meshes": 11, "frames_picked": [0, 2, 4],
            "arms": {"S_raw": {"volume_ml": 50.0, "n": 11}, "S_ext": {"volume_ml": 90.0, "n": 11}, "S_fuse": {"volume_ml": 99.0, "n": 11}, "f": {"volume_ml": 101.0, "n_views": 22, "frames": [1, 2, 3]},
                     "S_mid": {"volume_ml": 100.0, "n": 11}, "S_hid": {"volume_ml": 77.0, "n": 11, "fallback": False, "why": "", "v_carve_ml": v_carve, "hidden_ml": hidden}},
            "leak": leak if leak is not None else {"guard": "on", "masks": masks, "violations": 0, "files_read": ["/x/views/sam__s998001__i2__f000000.npz"]}}


def build(r1, fits=(), oexts=(), items=None):
    return RW.build_rows(RW.r1_frame(r1), SCENES, list(fits), list(oexts), items)


def test_baseline_rows_are_the_round_one_volumes_with_the_scene_category_even_for_a_row_named_food():
    r1 = r1_df(r1_row(category="not-the-scene-category"))
    df, chk = build(r1)
    b = df[df["kind"] == "baseline"].set_index("arm")
    assert set(b.index) == {"stock|stock", "carve|stock", "plane|stock", "blend|w0.75"}
    assert b.loc["stock|stock", "volume_ml"] == 120.0 and b.loc["carve|stock", "volume_ml"] == 80.0 and b.loc["plane|stock", "volume_ml"] == 95.0
    assert b.loc["blend|w0.75", "volume_ml"] == pytest.approx(float(R.log_blend(np.array([95.0]), np.array([80.0]), 0.75)[0]), rel=1e-12)
    assert (df["category"] == "apple").all() and (df["object"] == "obj_b").all()                      # the SCENE's category, whatever the row carries (and the row's name was 'food')
    assert chk["category_mismatch"] == 1 and chk["named_food_rows"] == 1 and chk["ok"] is False        # the disagreement is counted and stops the build


def test_a_missing_carve_or_plane_volume_takes_the_stock_volume_like_the_committed_estimators():
    df, _ = build(r1_df(r1_row(v_carve=np.nan, v_plane=np.nan)))
    b = df.set_index("arm")["volume_ml"]
    assert b["carve|stock"] == 120.0 and b["plane|stock"] == 120.0 and b["blend|w0.75"] == pytest.approx(120.0)


def test_s_arm_rows_carry_the_arm_the_meshes_the_frames_and_the_fallback():
    df, chk = build(r1_df(r1_row()), [fit_json()])
    s = df[df["kind"].isin(["S", "ref"])].set_index("arm")
    assert set(s.index) == {"S_raw", "S_ext", "S_fuse", "f", "S_mid", "S_hid"}
    assert s.loc["S_ext", "volume_ml"] == 90.0 and s.loc["S_ext", "kind"] == "S" and s.loc["S_raw", "kind"] == "ref" and s.loc["f", "kind"] == "ref"
    assert s.loc["S_ext", "n_meshes"] == 11 and s.loc["S_ext", "n_views"] == 12 and s.loc["S_ext", "frames_used"] == "0;2;4"
    assert s.loc["f", "frames_used"] == "1;2;3" and s.loc["f", "n_views"] == 22 and pd.isna(s.loc["f", "n_meshes"])
    assert s.loc["S_hid", "fallback"] in (False, "False") and (s["gt_id"] == 1).all() and (s["item_id"] == 2).all() and (s["true_vol_ml"] == 100.0).all()
    assert chk["ok"] is True
    assert chk["n_carve_compared"] == 1 and chk["v_carve_max_abs_diff"] == 0.0 and chk["hidden_ml_max_abs_diff"] == 0.0


def test_the_fits_own_carve_and_hidden_model_must_equal_round_ones_to_a_millionth_of_a_ml():
    ok = build(r1_df(r1_row()), [fit_json(v_carve=80.0 + 5e-7)])[1]
    assert ok["ok"] and ok["v_carve_max_abs_diff"] == pytest.approx(5e-7)
    assert not build(r1_df(r1_row()), [fit_json(v_carve=80.0 + 2e-6)])[1]["ok"]
    assert not build(r1_df(r1_row()), [fit_json(hidden=3.0 + 2e-6)])[1]["ok"]


def test_a_leak_receipt_that_is_missing_off_or_dirty_stops_the_build():
    assert build(r1_df(r1_row()), [fit_json()])[1]["ok"]
    for leak in ({"guard": "off", "masks": "sam", "violations": 0, "files_read": []}, {"guard": "on", "masks": "sam", "violations": 1, "files_read": []},
                 {"guard": "on", "masks": "sam", "violations": 0, "files_read": ["/x/scans/s998001/gt/masks/000001.png"]}, {"guard": "on", "masks": "gt", "violations": 0, "files_read": []}):
        j = fit_json(leak=leak)
        chk = build(r1_df(r1_row()), [j])[1]
        assert chk["ok"] is False and chk["leak_receipts"]["bad"], leak
    j = fit_json()
    del j["leak"]
    assert build(r1_df(r1_row()), [j])[1]["leak_receipts"]["ok"] == 0


def test_a_test_scene_is_never_read_and_a_fit_without_a_round_one_row_is_listed():
    with pytest.raises(PermissionError):
        build(r1_df(r1_row(scene="s998005")))
    df, chk = build(r1_df(r1_row()), [fit_json(scene="s998000")])
    assert chk["fits_without_r1_row"] == [["sam", "B", "ip", "s998000", 2]] and not (df["kind"].isin(["S", "ref"])).any()


def test_the_oracle_o_ext_is_a_row_labelled_oracle_and_its_true_volume_must_equal_round_ones():
    o = {"scene": "s998001", "rung": "B", "sensor": "ip", "iid": 2, "celltag": "EASY_T0_ip_B_sam_stock", "volume_ml": 96.0, "v_true_ml": 100.0, "leak": {"guard": "on", "masks": "oracle", "violations": 0, "files_read": ["/x/s/gt/points.npz"]}}
    df, chk = build(r1_df(r1_row()), [], [o])
    r = df[df["arm"] == "O_ext"].iloc[0]
    assert r["kind"] == "oracle" and r["volume_ml"] == 96.0 and r["masks"] == "sam"
    assert chk["true_volume_max_abs_diff"] == 0.0
    assert not build(r1_df(r1_row()), [], [{**o, "v_true_ml": 100.1}])[1]["ok"]
    assert not build(r1_df(r1_row()), [], [{**o, "leak": {"guard": "on", "masks": "oracle", "violations": 0, "files_read": ["/x/results/voldial/round1/r1_items.csv"]}}])[1]["ok"]


def test_the_columns_and_one_row_per_item_sensor_masks_rung_arm():
    r1 = r1_df(r1_row(), r1_row(sensor="v3b"), r1_row(masks="gt", item_id=1, name="apple"))
    df, _ = build(r1, [fit_json(), fit_json(sensor="v3b")])
    assert list(df.columns) == RW.COLS
    assert not df.duplicated(["scene", "gt_id", "sensor", "masks", "rung", "arm"]).any()
    assert set(df["masks"]) == {"sam", "gt"} and set(df["sensor"]) == {"ip", "v3b"}


def test_the_cli_writes_the_rows_and_the_checks(tmp_path):
    r1 = r1_df(r1_row(), r1_row(sensor="v3b"))
    items = tmp_path / "items.csv"
    r1.to_csv(items, index=False)
    split = tmp_path / "split.tsv"
    pd.DataFrame([{"category": v["category"], "object": v["object"], "scene_id": k, "split": v["split"]} for k, v in SCENES.items()]).to_csv(split, sep="\t", index=False)
    for sensor in ("ip", "v3b"):
        p = tmp_path / "fits" / f"EASY_T0_{sensor}_B_sam_stock"
        p.mkdir(parents=True)
        (p / "s998001.json").write_text(json.dumps(fit_json(sensor=sensor)))
    (tmp_path / "fits" / "_errors").mkdir()
    rc = RW.main(["--items", str(items), "--split", str(split), "--fits", str(tmp_path / "fits"), "--out", str(tmp_path / "rows" / "item_rows.csv")])
    df = pd.read_csv(tmp_path / "rows" / "item_rows.csv")
    chk = json.loads((tmp_path / "rows" / "rows_checks.json").read_text())
    assert rc == 0 and chk["ok"] is True and chk["category_mismatch"] == 0
    assert len(df) == 2 * (4 + 6) and chk["leak_receipts"]["checked"] == 2


def test_an_item_without_a_round_one_forced_carve_volume_has_no_s_hid():
    """0.9.9: V_hid = v_carve + hidden_ml - X with v_carve round 1's forced-carve volume; where round 1 has none (the second run failed) the item has no S_hid, and the baselines fall back to the stock volume."""
    df, chk = build(r1_df(r1_row(v_carve=np.nan)), [fit_json()])
    h = df[(df["arm"] == "S_hid")].iloc[0]
    assert np.isnan(h["volume_ml"]) and "no forced-carve volume" in h["note"] and chk["s_hid_without_r1_carve"] == [["sam", "B", "ip", "s998001", 2]]
    assert df[df["arm"] == "S_ext"].iloc[0]["volume_ml"] == 90.0 and df[df["arm"] == "carve|stock"].iloc[0]["volume_ml"] == 120.0
    ok, chk2 = build(r1_df(r1_row()), [fit_json()])
    assert chk2["s_hid_without_r1_carve"] == [] and ok[ok["arm"] == "S_hid"].iloc[0]["volume_ml"] == 77.0


def test_round_one_rows_that_no_fit_covers_are_counted():
    r1 = r1_df(r1_row(), r1_row(sensor="v3b"))
    _, chk = build(r1, [fit_json()])
    assert chk["r1_rows_without_fit"] == {"n": 1, "first": [["sam", "B", "v3b", "s998001", 2]]}
    assert build(r1, [fit_json(), fit_json(sensor="v3b")])[1]["r1_rows_without_fit"]["n"] == 0
    assert "r1_rows_without_fit" not in build(r1)[1]                                                  # no fits at all (baselines only): nothing to count
