"""pipeline/eval/realsession_sheet.py: units, ranges, duplicates, missing readings, displacement mean / SD, scan-to-item join."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import realsession_sheet as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def write_csv(path: Path, columns, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return path


def item(plate="P01", suffix="a", name="kiwi", vol=100.0, temp=20.0, mass=100.0, **kw):
    """An item row whose three readings are exactly `vol` mL at `temp` (reading = volume x density of water)."""
    g = round(vol * R.water_density_g_ml(temp), 4)
    row = dict(plate_id=plate, item_id=f"{plate}{suffix}", kind="food", food_name=name, name_aliases="", shape_class="round", bagged="no",
               mass_before_g=mass, mass_after_g=mass, disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=temp,
               known_volume_ml="", kcal_per_100g="", notes="")
    row.update(kw)
    return row


def scan(folder, plate="P01", mode="guided", repeat=1, **kw):
    row = dict(scan_folder=folder, plate_id=plate, mode=mode, repeat=repeat, stop_reason="free" if mode == "free" else "covered",
               scan_valid="yes", invalid_reason="", notes="")
    row.update(kw)
    return row


def run(tmp_path, items, scans, plates=None, scans_root=None):
    ip = write_csv(tmp_path / "items.csv", R.ITEM_COLUMNS, items)
    sp = write_csv(tmp_path / "scans.csv", R.SCAN_COLUMNS, scans)
    pp = write_csv(tmp_path / "plates.csv", R.PLATE_COLUMNS, plates) if plates else None
    return R.validate_session(ip, sp, pp, scans_root)


def msgs(res, level="errors"):
    return [f"{i['field']}: {i['msg']}" for i in res[level]]


# ---------------------------------------------------------------------------------------------------------------- physics

def test_water_density_matches_table_values():
    # standard table values of the density of air-free water (g/mL)
    for t, rho in [(4.0, 0.99997), (10.0, 0.99970), (20.0, 0.99821), (25.0, 0.99705), (30.0, 0.99565)]:
        assert R.water_density_g_ml(t) == pytest.approx(rho, abs=1.5e-5)


def test_displacement_volume_mean_sd_and_holder_blank(tmp_path):
    t = 22.0
    rho = R.water_density_g_ml(t)
    vols = [100.0, 100.4, 99.8]
    row = item(temp=t, vol=100.0, disp_1_g=round(vols[0] * rho + 3.0, 4), disp_2_g=round(vols[1] * rho + 3.0, 4),
               disp_3_g=round(vols[2] * rho + 3.0, 4), holder_blank_g=3.0, mass=95.0, mass_after_g=94.0)
    res = run(tmp_path, [row], [scan("20261204_100000_p01_g1")])
    it = res["items"][0]
    assert it["vol_mean_ml"] == pytest.approx(sum(vols) / 3, abs=1e-3)
    mean = sum(vols) / 3
    sd = (sum((v - mean) ** 2 for v in vols) / 2) ** 0.5
    assert it["vol_sd_ml"] == pytest.approx(sd, abs=1e-3)
    assert it["vol_cv_pct"] == pytest.approx(100 * sd / mean, abs=1e-3)
    assert it["vol_range_ml"] == pytest.approx(0.6, abs=1e-3)
    assert it["mass_truth_g"] == pytest.approx(94.5)
    assert it["mass_drift_pct"] == pytest.approx(100 * 1.0 / 95.0)
    assert it["valid_volume"] and it["valid_mass"]
    assert not res["errors"]


# ---------------------------------------------------------------------------------------------------------------- units / ranges

def test_units_ranges_decimal_comma(tmp_path):
    bad = [
        item(suffix="a", mass_before_g="95 g"),                      # unit text
        item(suffix="b", name="rice", mass_before_g="95,5"),         # decimal comma
        item(plate="P02", suffix="a", mass_before_g=0.27, mass_after_g=0.27),    # kg instead of g
        item(plate="P02", suffix="b", name="egg", water_temp_c=60),  # water temperature out of range
        item(plate="P03", suffix="a", name="nan", disp_1_g="nan"),   # not finite
    ]
    res = run(tmp_path, bad, [])
    m = "\n".join(msgs(res))
    assert "unit or text in numeric cell '95 g'" in m
    assert "decimal comma" in m
    assert "kg instead of g" in m
    assert "water_temp_c: 60 above the plausible maximum" in m
    assert "not finite" in m or "unit or text" in m          # 'nan' is rejected one way or the other


def test_bad_ids_kinds_and_duplicates(tmp_path):
    rows = [item(), item(), item(suffix="b", name="rice", kind="snack"),
            item(plate="E01", suffix="a", name="air"),                 # item on an empty-plate control
            item(plate="P02", suffix="a", item_id="P03a", name="egg")]
    res = run(tmp_path, rows, [])
    m = "\n".join(msgs(res))
    assert "duplicate item id" in m
    assert "kind 'snack' not in" in m
    assert "an empty-plate control (E..) cannot carry an item" in m
    assert "does not belong to plate" in m


def test_missing_readings_and_invalid_rules(tmp_path):
    rows = [
        item(suffix="a", name="a", disp_3_g=""),                                   # missing reading
        item(suffix="b", name="b", water_temp_c=""),                               # missing temperature
        item(plate="P02", suffix="a", name="c", disp_3_g=round(100 * 0.998 + 5, 3)),   # readings spread by 5 mL
        item(plate="P02", suffix="b", name="d", vol=10.0),                         # below the 20 mL floor
        item(plate="P03", suffix="a", name="e", mass_after_g=90.0),                # 10 % mass drift: mass invalid, volume valid
        item(plate="P03", suffix="b", name="f"),
    ]
    res = run(tmp_path, rows, [])
    by = {i["item_id"]: i for i in res["items"]}
    assert not res["errors"]
    assert not by["P01a"]["valid_volume"] and "missing displacement readings" in by["P01a"]["invalid_reasons"][0]
    assert not by["P01b"]["valid_volume"] and "water temperature missing" in by["P01b"]["invalid_reasons"][0]
    assert not by["P02a"]["valid_volume"] and "readings differ" in by["P02a"]["invalid_reasons"][0]
    assert not by["P02b"]["valid_volume"] and "floor" in by["P02b"]["invalid_reasons"][0]
    assert by["P03a"]["valid_volume"] and not by["P03a"]["valid_mass"]
    assert by["P03b"]["valid_volume"] and by["P03b"]["valid_mass"]
    assert res["summary"]["valid_volume_food_items"] == 2


def test_same_name_on_a_plate_is_an_error_and_similar_volumes_warn(tmp_path):
    rows = [item(suffix="a", name="Kiwi", vol=100), item(suffix="b", name="kiwis", vol=100),
            item(plate="P02", suffix="a", name="rice", vol=100), item(plate="P02", suffix="b", name="egg", vol=110)]
    res = run(tmp_path, rows, [])
    assert any("same name on one plate" in i["msg"] for i in res["errors"])
    assert any("differ by only" in i["msg"] and i["where"] == "plate P02" for i in res["warnings"])


def test_calibration_check(tmp_path):
    ok = item(plate="C01", name="ball", kind="calibration", vol=180.0, known_volume_ml=181.0)
    bad = item(plate="C02", name="cube", kind="calibration", vol=180.0, known_volume_ml=200.0)
    res = run(tmp_path, [ok, bad], [])
    by = {i["item_id"]: i for i in res["items"]}
    assert by["C01a"]["calibration_check_pct"] == pytest.approx(100 * (180 - 181) / 181, abs=1e-3)
    assert not any("C01a" in i["where"] and "geometric" in i["msg"] for i in res["warnings"])
    assert any("C02a" in i["where"] and "procedure is not validated" in i["msg"] for i in res["warnings"])


def test_design_warnings(tmp_path):
    res = run(tmp_path, [item(), item(suffix="b", name="rice")], [])
    m = "\n".join(msgs(res, "warnings"))
    assert "1 food plates (protocol: 12)" in m
    assert "no item of shape class 'pile'" in m
    assert res["summary"]["design"]["distinct_foods"] == 2


# ---------------------------------------------------------------------------------------------------------------- scans

def test_scan_checks_and_join(tmp_path):
    items = [item(suffix="a", name="kiwi", vol=100.0, mass=95.0), item(suffix="b", name="potato", vol=250.0, mass=270.0)]
    scans = [scan("20261204_100000_p01_g1"), scan("20261204_100200_p01_g2", repeat=2),
             scan("20261204_100500_p01_f1", mode="free"),
             scan("20261204_100000_p01_g1"),                                    # duplicate folder and slot
             scan("20261204_101000_p09_g1", plate="P09"),                        # plate without items
             scan("20261204_101200_p01_g3", repeat=4),                            # repeat out of range
             scan("20261204_101300_p02_g1"),                                      # name says p02, sheet says P01
             scan("20261204_101400_p01_g3", repeat=3, scan_valid="no", invalid_reason="plate bumped")]
    res = run(tmp_path, items, scans)
    m = "\n".join(f"{i['where']}: {i['msg']}" for i in res["errors"])
    assert "duplicate scan folder" in m and "duplicate (plate, mode, repeat)" in m
    assert "plate 'P09' has no row" in m
    assert "guided repeat 4 > 3" in m
    assert "folder name says plate P02" in m
    ok = [s for s in res["scans"] if s["valid"]]
    assert [s["scan_folder"] for s in ok if s["plate_id"] == "P01"][:3] == ["20261204_100000_p01_g1", "20261204_100200_p01_g2", "20261204_100500_p01_f1"]
    bumped = [s for s in res["scans"] if s["scan_folder"].endswith("101400_p01_g3")][0]
    assert not bumped["valid"] and bumped["invalid_reasons"] == ["plate bumped"]
    # join: every scan of plate P01 pairs with both items
    p01 = [p for p in res["pairs"] if p["scan_folder"] == "20261204_100000_p01_g1"]
    assert {p["item_id"] for p in p01} == {"P01a", "P01b"}
    kiwi = [p for p in p01 if p["item_id"] == "P01a"][0]
    assert kiwi["vol_truth_ml"] == pytest.approx(100.0, abs=1e-3) and kiwi["mass_truth_g"] == 95.0 and kiwi["valid_volume"]


def test_meta_json_cross_check(tmp_path):
    root = tmp_path / "scans"
    for folder, meta in {
        "20261204_100000_p01_g1": {"guideMode": "guided", "savedFrames": 400, "sensor": "lidar_rear"},
        "20261204_100200_p01_g2": {"guideMode": "free", "savedFrames": 400},                    # contradicts the sheet
        "20261204_100400_p01_g3": {"guideMode": "guided", "savedFrames": 50},                   # too short
        "20261204_100600_p01_f1": {"guideMode": "free", "savedFrames": 400, "trackingFailure": {"frame": 80, "reason": "x"}},
        "20261204_100800_p01_g4": {},
    }.items():
        (root / folder).mkdir(parents=True)
        (root / folder / "meta.json").write_text(json.dumps(meta))
    scans = [scan("20261204_100000_p01_g1"), scan("20261204_100200_p01_g2", repeat=2), scan("20261204_100400_p01_g3", repeat=3),
             scan("20261204_100600_p01_f1", mode="free"), scan("20261204_999999_p01_g1", repeat=1)]
    scans[4]["repeat"] = 1
    res = run(tmp_path, [item()], scans, scans_root=root)
    errs = "\n".join(f"{i['where']}: {i['msg']}" for i in res["errors"])
    assert "(20261204_100200_p01_g2): sheet says guided, meta.json guideMode is 'free'" in errs
    assert errs.count("meta.json guideMode is") == 1, "the free scan whose meta.json also says free is fine"
    assert "folder or meta.json not found" in errs
    by = {s["scan_folder"]: s for s in res["scans"]}
    assert by["20261204_100000_p01_g1"]["valid"]
    assert not by["20261204_100400_p01_g3"]["valid"] and "only 50 frames" in by["20261204_100400_p01_g3"]["invalid_reasons"][0]
    assert not by["20261204_100600_p01_f1"]["valid"] and "tracking failure" in by["20261204_100600_p01_f1"]["invalid_reasons"][0]


def test_scan_coverage_per_plate(tmp_path):
    scans = [scan("20261204_100000_p01_g1"), scan("20261204_100100_p01_g2", repeat=2)]
    res = run(tmp_path, [item(), item(suffix="b", name="rice")], scans)
    m = "\n".join(msgs(res, "warnings"))
    assert "2 guided scans (protocol: 3)" in m and "0 free scans (protocol: 1)" in m
    assert res["summary"]["scan_coverage"]["P01"]["guided"] == [1, 2]


def test_plates_only_rule(tmp_path):
    plates = [dict(plate_id="P01", plate_type="white dinner plate", diameter_cm=27, session_order=1, scan_sequence="g1 g2 g3 f"),
              dict(plate_id="P02", plate_type="bowl", diameter_cm=20, session_order=2),
              dict(plate_id="P03", plate_type="paper towel", diameter_cm=20, session_order=3)]
    res = run(tmp_path, [item()], [], plates=plates)
    m = "\n".join(msgs(res))
    assert m.count("out of scope: plates only") == 2


# ---------------------------------------------------------------------------------------------------------------- order / templates

def test_session_order_is_seeded_and_complete():
    ids = [f"P{i:02d}" for i in range(1, 13)] + ["E01", "E02", "C01"]
    a = R.session_order(ids, 20261203)
    assert a == R.session_order(list(reversed(ids)), 20261203)           # input order does not matter
    assert a != R.session_order(ids, 1)
    assert sorted(r["plate_id"] for r in a) == sorted(ids) and [r["session_order"] for r in a] == list(range(1, 16))
    for r in a:
        seq = r["scan_sequence"].split()
        assert sorted(seq) == (["f", "g1"] if r["plate_id"].startswith("E") else ["f", "g1", "g2", "g3"])
        assert [s for s in seq if s != "f"] == sorted(s for s in seq if s != "f")      # guided repeats stay in numeric order


def test_committed_templates_are_consistent_with_the_seed():
    d = REPO / "data" / "real_session"
    if not (d / "sheet_template.csv").exists():
        pytest.skip("templates not present")
    res = R.validate_session(d / "sheet_template.csv", d / "scans_template.csv", d / "plates_template.csv")
    assert res["errors"] == []
    assert res["summary"]["food_items"] == 24 and res["summary"]["items"] == 25
    assert res["summary"]["scans"] == 0                                        # blank folders = planned, not recorded
    ids = [f"P{i:02d}" for i in range(1, 13)] + ["E01", "E02", "C01"]
    want = {r["plate_id"]: r for r in R.session_order(ids, 20261203)}
    rows = list(csv.DictReader((d / "plates_template.csv").open()))
    assert len(rows) == 15
    for r in rows:
        assert int(r["session_order"]) == want[r["plate_id"]]["session_order"] and r["scan_sequence"] == want[r["plate_id"]]["scan_sequence"]
    planned = list(csv.DictReader((d / "scans_template.csv").open()))
    assert len(planned) == 56 and sum(1 for r in planned if r["mode"] == "free") == 15


def test_cli_validate_and_order(tmp_path, capsys):
    ip = write_csv(tmp_path / "i.csv", R.ITEM_COLUMNS, [item(), item(suffix="b", name="rice", vol=250)])
    sp = write_csv(tmp_path / "s.csv", R.SCAN_COLUMNS, [scan("20261204_100000_p01_g1")])
    out = tmp_path / "v.json"
    assert R.main(["validate", "--items", str(ip), "--scans", str(sp), "--out", str(out), "--allow-incomplete"]) == 0
    assert json.loads(out.read_text())["summary"]["pairs"] == 2
    assert R.main(["validate", "--items", str(ip), "--scans", str(sp)]) == 1          # warnings -> exit 1 without --allow-incomplete
    bad = write_csv(tmp_path / "b.csv", R.ITEM_COLUMNS, [item(mass_before_g="x")])
    assert R.main(["validate", "--items", str(bad), "--scans", str(sp)]) == 2
    assert R.main(["order", "--plates", "P01,P02,E01", "--seed", "5"]) == 0
    assert "session_order,plate_id,scan_sequence" in capsys.readouterr().out


def test_meta_scan_mode_must_be_plated_when_present(tmp_path):
    root = tmp_path / "scans"
    for folder, meta in {"20261204_100000_p01_g1": {"guideMode": "guided", "scanMode": "plated", "savedFrames": 300},
                         "20261204_100200_p01_g2": {"guideMode": "guided", "scanMode": "single", "savedFrames": 300}}.items():
        (root / folder).mkdir(parents=True)
        (root / folder / "meta.json").write_text(json.dumps(meta))
    res = run(tmp_path, [item()], [scan("20261204_100000_p01_g1"), scan("20261204_100200_p01_g2", repeat=2)], scans_root=root)
    w = [f"{i['where']}: {i['msg']}" for i in res["warnings"] if "scanMode" in i["msg"]]
    assert len(w) == 1 and "100200_p01_g2" in w[0] and "expected 'plated'" in w[0]
    assert not res["errors"]
