"""The identity check of the TEST stock replay with the first event (tools.s3e_test_identity) and the gates of the TEST fits (tools.s3e_test_fit_gates): the extraction keeps the pipeline's own item volumes and nothing of the
run's truth record, the carve source follows the harness (run 2 when it exists), the comparison with the first event's file is by (scene, sensor, mask source) with ids and the 1e-6 mL tolerance, and the fit gates count the
S_hid errors without failing on them and fail on everything else."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3e_test_fit_gates as G  # noqa: E402
from tools import s3e_test_identity as ID  # noqa: E402

CANARY = 98765.4321


def make_stock(tmp: Path, scenes=("s998005", "s998006"), carve_in_run2=("s998006",)):
    stock, views = tmp / "stock", tmp / "views"
    views.mkdir(parents=True)
    lines, expect = [], {}
    for si, sc in enumerate(scenes):
        for masks in ("gt", "sam"):
            for sensor in ("ip", "v3b"):
                tag = f"EASY_T0_{sensor}_B_{masks}_stock"
                iid = 1 if masks == "gt" else 3
                cap = stock / "captures" / tag / sc
                (cap / "run1").mkdir(parents=True)
                (cap / "DONE").write_text("{}")
                b = 100.0 * si + (10.0 if sensor == "v3b" else 0.0) + (1.0 if masks == "sam" else 0.0)
                it1 = {"id": iid, "name": "x", "volume_ml": 120.0 + b, "volume_plane_ml": 95.0 + b, "volume_carved_ml": None if sc in carve_in_run2 else 80.0 + b}
                other = {"id": 9, "volume_ml": 5.0, "volume_plane_ml": 4.0, "volume_carved_ml": 3.0}
                gt_match = {"items": {str(iid): {"target_ml": CANARY}}}
                (cap / "run1" / "run.json").write_text(json.dumps({"items": [other, it1], "gt_match": gt_match}))
                carve = it1["volume_carved_ml"]
                if sc in carve_in_run2:
                    (cap / "run2").mkdir()
                    carve = 77.0 + b
                    (cap / "run2" / "run.json").write_text(json.dumps({"items": [{**it1, "volume_ml": 1.0, "volume_carved_ml": carve}], "gt_match": gt_match}))
                (views / f"{masks}__{sc}__i{iid}__f000000.npz").write_text("x")
                (views / f"{masks}__{sc}__i{iid}__f000002.npz").write_text("x")
                lines.append(f"{tag}\tEASY\t/x/scans/{sc}\tT0\t{sensor}\tB\t{masks}\t-\tstock\t1\tTEST")
                expect[(sc, sensor, masks)] = (it1["volume_ml"], it1["volume_plane_ml"], carve, iid)
    (tmp / "cells.tsv").write_text("\n".join(lines) + "\n")
    first = pd.DataFrame([{"scene": sc, "item_id": iid, "gt_id": 1, "capture": "T0", "sensor": se, "rung": "B", "masks": m, "v_stock": vs, "v_plane": vp, "v_carve": vc} for (sc, se, m), (vs, vp, vc, iid) in expect.items()])
    return stock, views, first, {"s998005": 3, "s998006": 3}


def test_the_extraction_keeps_the_pipelines_item_volumes_and_nothing_of_the_truth_record(tmp_path):
    stock, views, first, sam = make_stock(tmp_path)
    ex = ID.extract(ID.read_cells(tmp_path / "cells.tsv"), stock, views)
    text = json.dumps(ex)
    assert str(CANARY) not in text and "gt_match" not in text and "target_ml" not in text and ex["n_cells"] == 8
    c = ex["cells"]["EASY_T0_ip_B_gt_stock/s998005"]
    assert c["view_item_ids"] == [1] and c["done"] and not c["has_run2"] and c["v_stock"] == 120.0 and c["v_plane"] == 95.0 and c["v_carve"] == 80.0 and c["n_items_run1"] == 2
    assert ex["cells"]["EASY_T0_v3b_B_sam_stock/s998005"]["view_item_ids"] == [3]
    assert ID.run_items(stock / "captures/EASY_T0_ip_B_gt_stock/s998005/run1/run.json") == {9: {"volume_ml": 5.0, "volume_plane_ml": 4.0, "volume_carved_ml": 3.0}, 1: {"volume_ml": 120.0, "volume_plane_ml": 95.0, "volume_carved_ml": 80.0}}


def test_the_forced_carve_volume_comes_from_run_2_when_the_stock_gate_chose_plane_closing(tmp_path):
    stock, views, first, sam = make_stock(tmp_path)
    ex = ID.extract(ID.read_cells(tmp_path / "cells.tsv"), stock, views)
    c = ex["cells"]["EASY_T0_ip_B_gt_stock/s998006"]
    assert c["has_run2"] and c["v_carve"] == 177.0 and c["v_stock"] == 220.0                           # run 1's volume_ml, run 2's volume_carved_ml
    assert ex["cells"]["EASY_T0_ip_B_gt_stock/s998005"]["v_carve"] == 80.0


def test_the_stock_volume_of_an_item_without_a_volume_is_zero_like_the_harness(tmp_path):
    stock, views, first, sam = make_stock(tmp_path)
    p = stock / "captures/EASY_T0_ip_B_gt_stock/s998005/run1/run.json"
    j = json.loads(p.read_text())
    j["items"][1]["volume_ml"] = None
    p.write_text(json.dumps(j))
    ex = ID.extract(ID.read_cells(tmp_path / "cells.tsv"), stock, views)
    assert ex["cells"]["EASY_T0_ip_B_gt_stock/s998005"]["v_stock"] == 0.0


def run_compare(tmp_path, mutate=None, first_mutate=None, sam_override=None):
    stock, views, first, sam = make_stock(tmp_path)
    if mutate:
        mutate(stock, views)
    ex = ID.extract(ID.read_cells(tmp_path / "cells.tsv"), stock, views)
    if first_mutate:
        first = first_mutate(first)
    return ID.compare(ex, first, sam if sam_override is None else sam_override)


def test_the_comparison_passes_on_the_same_volumes_and_ids(tmp_path):
    r = run_compare(tmp_path)
    assert r["ok"] and r["n_cells"] == 8 == r["n_first_rows"] and r["max_abs_diff_ml"] == 0.0 and r["cells_with_run2"] == 4


def test_a_volume_difference_above_1e_6_ml_is_a_mismatch_and_below_it_is_not(tmp_path):
    def f(first, col, d):
        first = first.copy()
        first.loc[first.index[3], col] += d
        return first
    for col in ("v_stock", "v_plane", "v_carve"):
        assert not run_compare(tmp_path / f"a{col}", first_mutate=lambda x, c=col: f(x, c, 2e-6))["ok"]
        assert run_compare(tmp_path / f"b{col}", first_mutate=lambda x, c=col: f(x, c, 5e-7))["ok"]


def test_nan_is_compared_with_nan_only(tmp_path):
    def nan_first(first):
        first = first.copy()
        first.loc[first.index[0], "v_carve"] = np.nan
        return first
    r = run_compare(tmp_path, first_mutate=nan_first)
    assert not r["ok"] and r["volume_mismatch"] and r["volume_mismatch"][0][1] == "v_carve"


def test_item_ids_must_agree_for_both_mask_sources(tmp_path):
    def other_id(first):
        first = first.copy()
        first.loc[(first.scene == "s998005") & (first.masks == "sam"), "item_id"] = 4
        return first
    r = run_compare(tmp_path / "a", first_mutate=other_id)
    assert not r["ok"] and len(r["id_mismatch"]) == 2
    r = run_compare(tmp_path / "b", sam_override={"s998005": 2, "s998006": 3})                            # the item file names another instance
    assert not r["ok"] and len(r["id_mismatch"]) == 2
    r = run_compare(tmp_path / "c", first_mutate=lambda f: f.assign(gt_id=f.gt_id.where(f.scene != "s998006", 2)))   # gt masks: the true item is not the views' item
    assert not r["ok"] and len(r["id_mismatch"]) == 2


def test_missing_cells_unfinished_captures_and_extra_rows_are_not_ok(tmp_path):
    def unfinish(stock, views):
        (stock / "captures/EASY_T0_ip_B_gt_stock/s998005/DONE").unlink()
    r = run_compare(tmp_path / "a", mutate=unfinish)
    assert not r["ok"] and r["not_done"] == ["EASY_T0_ip_B_gt_stock/s998005"]

    def add_row(first):
        return pd.concat([first, first.iloc[:1].assign(scene="s998007")], ignore_index=True)
    r = run_compare(tmp_path / "b", first_mutate=add_row)
    assert not r["ok"] and r["first_rows_without_cell"] == [["s998007", "ip", "gt"]]

    def two_item_views(stock, views):
        (views / "gt__s998005__i2__f000000.npz").write_text("x")
    r = run_compare(tmp_path / "c", mutate=two_item_views)
    assert not r["ok"] and r["id_mismatch"]


def test_only_t0_rung_b_rows_of_the_first_event_are_used(tmp_path):
    def extra(first):
        return pd.concat([first, first.assign(capture="T2", v_stock=1.0), first.assign(rung="NP", v_stock=2.0)], ignore_index=True)
    assert run_compare(tmp_path, first_mutate=extra)["ok"]


def test_command_line_extract_and_compare(tmp_path):
    stock, views, first, sam = make_stock(tmp_path)
    assert ID.main(["extract", "--cells", str(tmp_path / "cells.tsv"), "--stock", str(stock), "--views", str(views), "--out", str(tmp_path / "ex.json")]) == 0
    first_full = first.assign(true_vol_ml=55.5, category="x")
    first_full.to_csv(tmp_path / "first.csv", index=False)
    (tmp_path / "items.csv").write_text("scene,item_id,scan_dir\ns998005,3,/a\ns998006,3,/b\n")
    assert ID.main(["compare", "--extract", str(tmp_path / "ex.json"), "--first", str(tmp_path / "first.csv"), "--sam-items", str(tmp_path / "items.csv"), "--out", str(tmp_path / "chk.json")]) == 0
    assert json.loads((tmp_path / "chk.json").read_text())["ok"] is True
    assert "true_vol_ml" not in ID.FIRST_COLS
    (tmp_path / "cells2.tsv").write_text((tmp_path / "cells.tsv").read_text().replace("TEST", "DEV", 1))
    with pytest.raises(PermissionError):
        ID.main(["extract", "--cells", str(tmp_path / "cells2.tsv"), "--stock", str(stock), "--views", str(views), "--out", str(tmp_path / "ex2.json")])


# ---------------------------------------------------------------------------------------------------------------- the gates of the TEST fits
SHA = "f" * 64


def fit(scene="s998005", masks="gt", sensor="ip", n_meshes=3, hid_errors=0, **kw):
    pv = {str(i): {"usable": True, "placed_ml": 1.0} for i in range(n_meshes)}
    for i in range(hid_errors):
        pv[str(i)]["hid_error"] = "IndexError('index -1 is out of bounds')"
    j = {"scene": scene, "masks": masks, "sensor": sensor, "iid": 1, "rung": "B", "celltag": f"EASY_T0_{sensor}_B_{masks}_stock", "split": "TEST", "freeze_sha256": SHA, "n_meshes": n_meshes, "n_views": 12,
         "arms": {"S_fuse": {"volume_ml": 1.0}, "f": {"volume_ml": 2.0}, "S_mid": {"volume_ml": 1.5}, "S_hid": {"volume_ml": 3.0, "fallback": bool(hid_errors), "why": "fewer than 2 meshes" if hid_errors else ""}},
         "per_view": pv, "leak": {"guard": "on", "masks": masks, "violations": 0, "files_read": []}}
    j.update(kw)
    return j


def cells(**kw):
    return [fit(s, m, se, **kw) for s in ("s998005", "s998006") for m in ("gt", "sam") for se in ("ip", "v3b")]


def test_the_gates_pass_on_clean_test_fits_and_count_hid_errors_without_failing():
    r = G.summarise_test(cells(), SHA, 8)
    assert r["ok"] and r["hid_errors"] == 0 and r["hid_errors_by_scene"] == {}
    fits = cells()
    fits[0] = fit("s998005", "gt", "ip", hid_errors=2)
    fits[5] = fit("s998006", "sam", "ip", hid_errors=1)
    r = G.summarise_test(fits, SHA, 8)
    assert r["ok"] and r["hid_errors"] == 3 and r["hid_errors_by_scene"] == {"s998005": 2, "s998006": 1} and len(r["hid_error_cells"]) == 2 and r["s_hid_fallbacks"] == {"fewer than 2 meshes": 2}
    assert list(r["hid_error_messages"].values()) == [3]


@pytest.mark.parametrize("make,why", [
    (lambda: cells()[1:], "a cell is missing"),
    (lambda: [fit(split="DEV")] + cells()[1:], "not a TEST cell"),
    (lambda: [fit(rung="P")] + cells()[1:], "not rung B"),
    (lambda: [fit(freeze_sha256="0" * 64)] + cells()[1:], "wrong freeze hash"),
    (lambda: [{**fit(), "arms": {**fit()["arms"], "S_ext": {"volume_ml": 1.0}}}] + cells()[1:], "S_ext written"),
    (lambda: [{**fit(), "arms": {**fit()["arms"], "S_raw": {"volume_ml": 1.0}}}] + cells()[1:], "S_raw written"),
    (lambda: [fit(per_view={"0": {"usable": True, "raw": 1.0}}, n_meshes=1)] + cells()[1:], "per-view raw written"),
    (lambda: [fit(per_view={"0": {"usable": True, "extent_matched": 1.0}}, n_meshes=1)] + cells()[1:], "per-view extent_matched written"),
    (lambda: [fit(n_meshes=4, per_view={"0": {"usable": True}})] + cells()[1:], "usable flags do not add up"),
    (lambda: [fit(leak={"guard": "off", "masks": "gt", "violations": 0, "files_read": []})] + cells()[1:], "leak guard off"),
    (lambda: [fit(leak={"guard": "on", "masks": "gt", "violations": 1, "files_read": []})] + cells()[1:], "leak violation"),
    (lambda: [{**fit(), "arms": {**fit()["arms"], "S_surprise": {"volume_ml": 1.0}}}] + cells()[1:], "an arm outside the freeze"),
])
def test_the_gates_fail_on_what_the_test_mode_forbids(make, why):
    fits = make()
    if len(fits) == 8:
        fits = fits[:1] + [f for f in fits[1:] if (f["scene"], f["masks"], f["sensor"]) != ("s998005", "gt", "ip")]
    assert G.summarise_test(fits, SHA, 8)["ok"] is False, why


def test_error_files_fail_the_gates_and_the_command_line_writes_the_summary(tmp_path):
    assert G.summarise_test(cells(), SHA, 8, n_error_files=1)["ok"] is False
    for j in cells():
        d = tmp_path / "fits" / j["celltag"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{j['scene']}.json").write_text(json.dumps({**j, "freeze_sha256": G.hashlib.sha256(Path("results/s3deasy/frozen_s3d.json").read_bytes()).hexdigest()}))
    out = tmp_path / "sum.json"
    assert G.main(["--fits", str(tmp_path / "fits"), "--expect", "8", "--out", str(out)]) == 0 and json.loads(out.read_text())["ok"] is True
    j = json.loads(out.read_text())
    assert len(j["files_sha256"]) == 8 and all(len(v) == 64 for v in j["files_sha256"].values()) and len(j["manifest_sha256"]) == 64
    (tmp_path / "fits" / "_errors").mkdir()
    (tmp_path / "fits" / "_errors" / "x__y.json").write_text("{}")
    assert G.main(["--fits", str(tmp_path / "fits"), "--expect", "8", "--out", str(out)]) == 1
