"""The TEST rows builder (eval.s3deasy_test_rows): the join of the TEST fit JSONs with the first event's per-item file by (scene, gt_id, sensor, masks) and item id, the arms of the freeze (T1 = log-blend of S_mid with plane
closing at 0.75 on plane closing, T2 = S_hid, T3 = S_mid), the rule of fewer than 3 usable meshes, the category of the SCENE, the absence of any true volume, and the checks that stop a build."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_test_rows as TR  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FREEZE_PATH = REPO / "results/s3deasy/frozen_s3d.json"
FREEZE = json.loads(FREEZE_PATH.read_text())
SHA = TR.sha256_file(FREEZE_PATH)
SCENES = {"s998005": {"category": "avocado", "split": "TEST"}, "s998006": {"category": "bagel", "split": "TEST"}, "s998001": {"category": "apple", "split": "DEV"}}
SAM_ITEMS = {"s998005": 1, "s998006": 3}
SC_IDX, MK_IDX, SE_IDX = {"s998005": 0, "s998006": 1}, {"gt": 0, "sam": 1}, {"ip": 0, "v3b": 1}


def base(scene, masks, sensor) -> float:
    return 1000.0 * SC_IDX[scene] + 100.0 * MK_IDX[masks] + 10.0 * SE_IDX[sensor]            # every cell has its own volumes: a wrong join, a swapped sensor or a swapped mask source shows


def first_rows(**over) -> pd.DataFrame:
    rows = []
    for scene in ("s998005", "s998006"):
        for masks in ("gt", "sam"):
            for sensor in ("ip", "v3b"):
                b = base(scene, masks, sensor)
                r = {"scene": scene, "category": SCENES[scene]["category"], "split": "TEST", "item_id": 1 if masks == "gt" else SAM_ITEMS[scene], "gt_id": 1, "capture": "T0", "sensor": sensor, "rung": "B", "masks": masks,
                     "v_plane": 80.0 + b / 100, "v_carve": 90.0 + b / 100, "v_stock": 95.0 + b / 100, "C1": 85.0 + b / 100, "C2": 80.0 + b / 100, "R0": 95.0 + b / 100}
                rows.append(r)
    d = pd.DataFrame(rows)
    for k, v in over.items():
        d[k] = v
    return d


def fit_json(scene, masks, sensor, iid, n_meshes=11, split="TEST", sha=SHA, leak_ok=True, with_forbidden=False, carve_shift=0.0, v_carve=None, hid_fallback=False):
    b = base(scene, masks, sensor)
    first = first_rows()
    r = first[(first.scene == scene) & (first.masks == masks) & (first.sensor == sensor)].iloc[0]
    j = {"scene": scene, "masks": masks, "iid": iid, "rung": "B", "sensor": sensor, "celltag": f"EASY_T0_{sensor}_B_{masks}_stock", "n_views": 12, "n_meshes": n_meshes, "split": split, "freeze_sha256": sha,
         "arms": {"S_fuse": {"volume_ml": 50.0 + b + 1, "n": n_meshes}, "f": {"volume_ml": 60.0 + b + 2, "n_views": 22}, "S_mid": {"volume_ml": ((50.0 + b + 1) + (60.0 + b + 2)) / 2, "n": n_meshes},
                  "S_hid": {"volume_ml": 70.0 + b + 3, "n": n_meshes, "fallback": hid_fallback, "why": "fewer than 2 meshes" if hid_fallback else "", "v_carve_ml": (float(r.v_carve) if v_carve is None else v_carve) + carve_shift, "hidden_ml": 3.0}},
         "per_view": {"0": {"usable": True, "placed_ml": 1.0}}, "leak": {"guard": "on" if leak_ok else "off", "masks": masks, "violations": 0, "files_read": [f"/x/views/{masks}__{scene}__i{iid}__f000000.npz"]}}
    if n_meshes < 3:
        for a in ("S_fuse", "S_mid", "S_hid"):
            j["arms"][a] = {"volume_ml": None, "n": n_meshes, "why": "fewer than 3 usable meshes"}
    if with_forbidden:
        j["arms"]["S_ext"] = {"volume_ml": 1.0}
    return j


def all_fits(**kw) -> list[dict]:
    return [fit_json(s, m, se, 1 if m == "gt" else SAM_ITEMS[s], **kw) for s in ("s998005", "s998006") for m in ("gt", "sam") for se in ("ip", "v3b")]


def build(first=None, fits=None, scenes=SCENES, sam_items=SAM_ITEMS, freeze=FREEZE, sha=SHA):
    return TR.build_test_rows(first_rows() if first is None else first, all_fits() if fits is None else fits, scenes, sam_items, freeze, sha)


def row(df, scene, masks, sensor):
    return df[(df.scene == scene) & (df.masks == masks) & (df.sensor == sensor)].iloc[0]


def test_every_row_carries_the_volumes_of_its_own_cell_whatever_the_order_of_the_files():
    fits = all_fits()
    first = first_rows().sample(frac=1.0, random_state=3).reset_index(drop=True)
    df, chk = build(first=first, fits=list(reversed(fits)))
    assert chk["ok"] and len(df) == 8 and chk["n_items"] == 2 and chk["items_without_S"] == [] and chk["n_rows_with_all_S"] == 8
    for scene in ("s998005", "s998006"):
        for masks in ("gt", "sam"):
            for sensor in ("ip", "v3b"):
                r, b = row(df, scene, masks, sensor), base(scene, masks, sensor)
                assert (r.S_fuse, r.f, r.S_hid) == (50.0 + b + 1, 60.0 + b + 2, 70.0 + b + 3), (scene, masks, sensor)
                assert r.item_id == (1 if masks == "gt" else SAM_ITEMS[scene]) and r.gt_id == 1 and r.celltag == f"EASY_T0_{sensor}_B_{masks}_stock"


def test_the_arms_of_the_freeze_are_formed_from_plane_closing_and_s_mid():
    df, _ = build()
    for r in df.itertuples():
        smid = (r.S_fuse + r.f) / 2.0
        assert r.S_mid == smid and r.T3 == smid and r.T2 == r.S_hid
        assert r.T1 == pytest.approx(float(np.exp(0.75 * np.log(max(r.C2, 1.0)) + 0.25 * np.log(max(smid, 1.0)))), rel=1e-13)          # weight 0.75 on plane closing, 0.25 on S_mid
        assert r.T1 == pytest.approx(float(R.log_blend(np.array([r.C2]), np.array([smid]), 0.75)[0]), rel=1e-13) and abs(r.T1 - r.C2) < abs(smid - r.C2)
    assert FREEZE["arms"]["T1"]["blend_w_plane"] == 0.75 and FREEZE["arms"]["T1"]["arm"] == "S_mid" and FREEZE["arms"]["T2"]["arm"] == "S_hid" and FREEZE["arms"]["T3"]["blend_w_plane"] is None


def test_the_one_ml_floor_of_the_blend():
    first = first_rows()
    first["C2"] = 0.2
    fits = all_fits()
    for j in fits:
        j["arms"]["S_fuse"]["volume_ml"], j["arms"]["f"]["volume_ml"], j["arms"]["S_mid"]["volume_ml"] = 0.4, 0.6, 0.5
    df, _ = build(first=first, fits=fits)
    assert (df.T1 == 1.0).all()                                                                         # exp(0.75 ln 1 + 0.25 ln 1)


def test_a_cell_with_fewer_than_three_usable_meshes_has_no_s_value_and_is_counted():
    fits = all_fits()
    bad = next(j for j in fits if (j["scene"], j["masks"], j["sensor"]) == ("s998006", "gt", "v3b"))
    bad["n_meshes"] = 2
    bad["arms"]["S_fuse"]["volume_ml"], bad["arms"]["S_hid"]["volume_ml"] = 55.0, 66.0                  # even a stray value in the JSON does not give the row an S value
    df, chk = build(fits=fits)
    r = row(df, "s998006", "gt", "v3b")
    assert not r.has_S and np.isnan([r.S_fuse, r.S_hid, r.S_mid, r.T1, r.T2, r.T3]).all() and np.isfinite(r.f) and r.n_meshes == 2
    assert chk["items_without_S"] == [["s998006", "gt", "v3b", 2]] and chk["n_rows_with_all_S"] == 7 and chk["missing_by_arm_sensor"]["S_fuse/v3b"] == 1 and chk["ok"]
    assert all(row(df, "s998005", "gt", "ip").has_S for _ in [0]) and TR.MIN_MESHES == 3
    ok = fit_json("s998006", "gt", "v3b", 1, n_meshes=3)                                                # exactly 3 usable meshes is enough
    fits[[i for i, j in enumerate(fits) if (j["scene"], j["masks"], j["sensor"]) == ("s998006", "gt", "v3b")][0]] = ok
    df, chk = build(fits=fits)
    assert row(df, "s998006", "gt", "v3b").has_S and chk["items_without_S"] == []


def test_the_min_meshes_constant_is_the_one_of_the_fits():
    pytest.importorskip("trimesh")
    from eval import s3deasy_fit as F
    assert TR.MIN_MESHES == F.MIN_MESHES


def test_the_category_is_the_scenes_not_the_rows():
    first = first_rows()
    first.loc[(first.scene == "s998005") & (first.masks == "sam"), "category"] = "food"
    df, chk = build(first=first)
    assert chk["category_mismatch"] == 2 and chk["ok"] is False
    assert (df[df.scene == "s998005"].category == "avocado").all() and (df[df.scene == "s998006"].category == "bagel").all()


def test_a_dev_or_sealed_or_unknown_scene_is_refused():
    first = first_rows()
    first.loc[first.scene == "s998006", "scene"] = "s998001"                                                # a DEV scene of the split file
    with pytest.raises(PermissionError):
        build(first=first)
    first = first_rows()
    first.loc[first.scene == "s998006", "scene"] = "s996500"
    with pytest.raises(PermissionError):
        build(first=first, scenes={**SCENES, "s996500": {"category": "x", "split": "TEST"}})
    first = first_rows()
    first.loc[first.scene == "s998006", "scene"] = "s999999"
    with pytest.raises(PermissionError):
        build(first=first)


def test_a_true_volume_column_in_the_first_events_rows_stops_the_build():
    with pytest.raises(ValueError):
        build(first=first_rows(true_vol_ml=100.0))


def test_the_first_events_file_is_read_without_its_truth_column(tmp_path, monkeypatch):
    f = first_rows()
    f["true_vol_ml"] = 123.456
    f["C3"] = 1.0
    f["item_name"] = "kiwi"
    p = tmp_path / "first.csv"
    f.to_csv(p, index=False)
    seen = {}
    orig = pd.read_csv

    def spy(*a, **k):
        seen["usecols"] = k.get("usecols")
        return orig(*a, **k)
    monkeypatch.setattr(pd, "read_csv", spy)
    d = TR.read_first(p)
    assert "true_vol_ml" not in (seen["usecols"] or []) and seen["usecols"] is not None and "true_vol_ml" not in d.columns and len(d) == 8
    assert "true_vol_ml" not in TR.FIRST_COLS and "true_vol_ml" not in TR.COLS


def test_the_rows_hold_no_truth_and_no_error(tmp_path):
    df, _ = build()
    assert "true_vol_ml" not in df.columns and not any("ape" in c.lower() or "err" in c.lower() or "true" in c.lower() for c in df.columns) and list(df.columns) == TR.COLS


def test_the_join_needs_the_item_id_of_the_cell():
    fits = all_fits()
    next(j for j in fits if (j["scene"], j["masks"], j["sensor"]) == ("s998006", "sam", "ip"))["iid"] = 1            # the chain's item of s998006 is 3, not 1
    df, chk = build(fits=fits)
    assert chk["ok"] is False and chk["first_rows_without_fit"] == [["s998006", "sam", "ip", 3]] and chk["fits_without_first_row"] == [["s998006", "sam", "ip", 1]]
    assert not row(df, "s998006", "sam", "ip").has_S and np.isnan(row(df, "s998006", "sam", "ip").T1)


def test_the_chain_masks_item_id_must_be_the_one_of_the_item_file():
    df, chk = build(sam_items={"s998005": 1, "s998006": 4})
    assert chk["ok"] is False and sorted(x[0] for x in chk["id_mismatch"]) == ["s998006", "s998006"]
    first = first_rows()
    first.loc[(first.scene == "s998005") & (first.masks == "gt") & (first.sensor == "ip"), "item_id"] = 2          # gt masks: item id and gt id must agree
    _, chk = build(first=first)
    assert chk["ok"] is False and chk["id_mismatch"] and chk["first_rows_without_fit"]


def test_a_missing_duplicate_or_extra_fit_stops_the_build():
    fits = all_fits()
    _, chk = build(fits=fits[1:])
    assert chk["ok"] is False and len(chk["first_rows_without_fit"]) == 1
    _, chk = build(fits=fits + [fits[0]])
    assert chk["ok"] is False and chk["duplicate_fits"]
    extra = fit_json("s998005", "gt", "ip", 7)
    _, chk = build(fits=fits + [extra])
    assert chk["ok"] is False and chk["fits_without_first_row"] == [["s998005", "gt", "ip", 7]]


def test_the_fits_must_be_test_fits_of_this_freeze_without_forbidden_outputs_and_with_clean_receipts():
    for kw, key in (({"split": "DEV"}, "not_test_fits"), ({"sha": "0" * 64}, "wrong_freeze_hash"), ({"with_forbidden": True}, "forbidden_outputs_found")):
        _, chk = build(fits=all_fits(**kw))
        assert chk["ok"] is False and chk[key], key
    _, chk = build(fits=all_fits(leak_ok=False))
    assert chk["ok"] is False and chk["leak_receipts"]["ok"] == 0 and chk["leak_receipts"]["checked"] == 8
    fits = all_fits()
    fits[0]["per_view"]["0"]["raw"] = 1.0                                                                    # a per-view raw volume is S_raw
    _, chk = build(fits=fits)
    assert chk["ok"] is False and chk["forbidden_outputs_found"]
    fits = all_fits()
    fits[0]["per_view"]["0"]["extent_matched"] = 1.0
    assert build(fits=fits)[1]["ok"] is False


def test_the_forced_carve_volume_of_the_fit_must_be_the_first_events():
    _, chk = build(fits=all_fits(carve_shift=1e-3))
    assert chk["ok"] is False and chk["v_carve_max_abs_diff"] == pytest.approx(1e-3) and chk["n_carve_compared"] == 8
    _, chk = build(fits=all_fits(carve_shift=5e-7))
    assert chk["ok"] is True and chk["v_carve_max_abs_diff"] == pytest.approx(5e-7)


def test_s_hid_is_dropped_where_the_first_event_has_no_forced_carve_volume():
    first = first_rows()
    first.loc[(first.scene == "s998005") & (first.masks == "gt") & (first.sensor == "ip"), "v_carve"] = np.nan
    df, chk = build(first=first)
    r = row(df, "s998005", "gt", "ip")
    assert np.isnan(r.S_hid) and np.isnan(r.T2) and np.isfinite(r.T3) and chk["s_hid_without_first_carve"] == [["s998005", "gt", "ip"]] and "forced-carve" in r.note


def test_s_mid_of_the_fit_must_be_the_mean_of_its_two_inputs():
    fits = all_fits()
    fits[0]["arms"]["S_mid"]["volume_ml"] += 1e-3
    _, chk = build(fits=fits)
    assert chk["ok"] is False and chk["s_mid_max_rel_diff"] > TR.S_MID_RTOL
    fits = all_fits()
    fits[0]["arms"]["S_mid"]["volume_ml"] = None
    assert build(fits=fits)[1]["ok"] is False


def test_s_hid_fallbacks_are_counted_and_kept():
    df, chk = build(fits=all_fits(hid_fallback=True))
    assert chk["s_hid_fallbacks"] == 8 and (df.S_hid_why == "fewer than 2 meshes").all() and df.S_hid.notna().all()


def test_command_line_writes_rows_and_checks_and_the_rows_round_trip(tmp_path):
    first = first_rows()
    first["true_vol_ml"] = 99.0
    first.to_csv(tmp_path / "first.csv", index=False)
    (tmp_path / "split.tsv").write_text("category\tobject\tscene_id\tsplit\navocado\to1\ts998005\tTEST\nbagel\to2\ts998006\tTEST\napple\to3\ts998001\tDEV\n")
    (tmp_path / "items.csv").write_text("scene,item_id,scan_dir\ns998005,1,/x\ns998006,3,/y\n")
    for j in all_fits():
        j["freeze_sha256"] = SHA
        d = tmp_path / "fits" / j["celltag"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{j['scene']}.json").write_text(json.dumps(j))
    (tmp_path / "fits" / "_errors").mkdir()
    args = ["--fits", str(tmp_path / "fits"), "--first", str(tmp_path / "first.csv"), "--split", str(tmp_path / "split.tsv"), "--sam-items", str(tmp_path / "items.csv"), "--freeze", str(FREEZE_PATH), "--out", str(tmp_path / "rows.csv")]
    assert TR.main(args) == 0
    d = pd.read_csv(tmp_path / "rows.csv", float_precision="round_trip")
    ref, _ = build()
    assert len(d) == 8 and "true_vol_ml" not in d.columns and (d.sort_values(["scene", "masks", "sensor"]).reset_index(drop=True)[["T1", "T2", "T3", "C1"]].to_numpy() == ref.sort_values(["scene", "masks", "sensor"]).reset_index(drop=True)[["T1", "T2", "T3", "C1"]].to_numpy()).all()
    chk = json.loads((tmp_path / "test_rows_checks.json").read_text())
    assert chk["ok"] is True and chk["rows_sha256"] == TR.sha256_file(tmp_path / "rows.csv") and chk["inputs_sha256"]["freeze"] == SHA and chk["has_truth_column"] is False
    j0 = json.loads((tmp_path / "fits" / "EASY_T0_ip_B_gt_stock" / "s998005.json").read_text())
    j0["arms"]["S_raw"] = {"volume_ml": 1.0}
    (tmp_path / "fits" / "EASY_T0_ip_B_gt_stock" / "s998005.json").write_text(json.dumps(j0))
    assert TR.main(args) == 1                                                                                # a forbidden output stops the build (exit 1)
