"""pipeline/eval/realsession_kcal.py: the reference mass-to-kcal lookup at an explicit matching level, and the proof that the session's scorer has no order dependence of its own.

Background (COORDINATION.md 2026-12-04 13:11 CST, PAR/testtriage): the sealed eval.frozen_score.real_table prices a scan's reference kcal before anything sets the matching level, so in a fresh
process the first scan is priced at L0 and later ones at L1b; for a name that is not an exact row of data/nutrition_local.csv the two levels disagree ("french fries": 273 vs 225 kcal / 100 g).
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO = Path(__file__).resolve().parents[2]
PIPELINE = REPO / "pipeline"

try:
    from foodscan import matching, nutrition                      # noqa: E402
    HAVE_TABLES = (Path(nutrition.DEFAULT_DATA_DIR) / "nutrition_local.csv").exists()
except Exception:                                                  # noqa: BLE001
    HAVE_TABLES = False
needs_tables = pytest.mark.skipif(not HAVE_TABLES, reason="data/nutrition_local.csv and the FNDDS table (gitignored) are not present")

from eval import realsession_kcal as K  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write, synthetic_session  # noqa: E402

NOT_AN_EXACT_ROW = "french fries"            # L0: 273 kcal ("French toast, NFS"), L1b: 225 kcal ("Potato, french fries, NFS")


def _run(code: str) -> dict:
    """Run `code` in a FRESH process (default matching level, nothing looked up before) and return its JSON result."""
    p = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], cwd=PIPELINE, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stderr[-800:]
    return json.loads(p.stdout.strip().splitlines()[-1])


@needs_tables
def test_the_level_is_explicit_and_state_is_restored():
    matching.set_level("L0")
    try:
        r = K.reference_per100g(NOT_AN_EXACT_ROW)
        assert r["kcal"] == 225.0 and r["matched"] == "Potato, french fries, NFS"          # L1b, whatever the process level was
        assert matching.LEVEL["v"] == "L0"                                                  # restored: nothing leaks out
        assert K.reference_per100g(NOT_AN_EXACT_ROW, level="L0")["kcal"] == 273.0           # an explicit other level still works
        matching.set_level("L1b")
        assert K.reference_per100g(NOT_AN_EXACT_ROW)["kcal"] == 225.0 and matching.LEVEL["v"] == "L1b"
    finally:
        matching.set_level("L0")
    assert K.LEVEL == "L1b"
    try:
        from foodscan import main as M
    except Exception:                                                                       # noqa: BLE001
        M = None
    if M is not None:
        assert M.SETTINGS["matching"] == K.LEVEL                                            # the level the pipeline prices at


@needs_tables
def test_a_name_that_is_not_an_exact_row_is_scored_first_and_second_alike():
    """The same two names in both orders, each order in a fresh process: identical answers."""
    code = """
        import json, sys
        from eval import realsession_kcal as K
        names = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {names}
        print(json.dumps({{n: (K.reference_per100g(n) or {{}}).get("kcal") for n in names}}))
    """
    first = _run(code.format(names=[NOT_AN_EXACT_ROW, "kiwi", "sweet potato"]))
    second = _run(code.format(names=["kiwi", "sweet potato", NOT_AN_EXACT_ROW]))
    third = _run(code.format(names=["sweet potato", NOT_AN_EXACT_ROW, "kiwi"]))
    assert first == second == third
    assert first[NOT_AN_EXACT_ROW] == 225.0 and first["kiwi"] == 61.0 and first["sweet potato"] == 86.0


@needs_tables
def test_the_sealed_call_pattern_depends_on_order_and_this_module_does_not():
    """The pattern of frozen_score.real_table: local_per100g first (nothing has set the level: L0), `price_key` / `match_level` later (they set L1b).  Reproduced on foodscan itself, so that the
    test still means something when the sealed file is fixed after the sealed analyses."""
    naive = _run("""
        import json
        from foodscan.nutrition import local_per100g
        from eval import cropname_core as CC
        first = local_per100g("french fries")["kcal"]          # scan 1: the level is still the default
        CC.match_level("kiwi", "kiwi")                           # a later call sets L1b as a side effect
        second = local_per100g("french fries")["kcal"]         # scan 2
        print(json.dumps([first, second]))
    """)
    assert naive == [273.0, 225.0]                               # the same name, two answers, by position
    ours = _run("""
        import json
        from eval import realsession_kcal as K
        from eval import cropname_core as CC
        first = K.reference_per100g("french fries")["kcal"]
        CC.match_level("kiwi", "kiwi")
        second = K.reference_per100g("french fries")["kcal"]
        print(json.dumps([first, second]))
    """)
    assert ours == [225.0, 225.0]


@needs_tables
def test_lookup_and_check_of_a_sheet(tmp_path):
    rows = [dict(plate_id="P01", item_id="P01a", kind="food", food_name="kiwi", shape_class="round", bagged="no", mass_before_g=95, mass_after_g=95, disp_1_g=90, disp_2_g=90, disp_3_g=90,
                 holder_blank_g=0, water_temp_c=20, kcal_per_100g=61),
            dict(plate_id="P01", item_id="P01b", kind="food", food_name=NOT_AN_EXACT_ROW, shape_class="thin", bagged="no", mass_before_g=100, mass_after_g=100, disp_1_g=100, disp_2_g=100,
                 disp_3_g=100, holder_blank_g=0, water_temp_c=20, kcal_per_100g=225),
            dict(plate_id="P02", item_id="P02a", kind="food", food_name="sweet potato", shape_class="round", bagged="no", mass_before_g=270, mass_after_g=270, disp_1_g=250, disp_2_g=250,
                 disp_3_g=250, holder_blank_g=0, water_temp_c=20, kcal_per_100g=90),
            dict(plate_id="P02", item_id="P02b", kind="food", food_name="kiwi", shape_class="round", bagged="no", mass_before_g=95, mass_after_g=95, disp_1_g=90, disp_2_g=90, disp_3_g=90,
                 holder_blank_g=0, water_temp_c=20),
            dict(plate_id="C01", item_id="C01a", kind="calibration", food_name="ball", shape_class="other", bagged="no", mass_before_g=100, mass_after_g=100, disp_1_g=100, disp_2_g=100,
                 disp_3_g=100, holder_blank_g=0, water_temp_c=20, known_volume_ml=100)]
    p = _write(tmp_path / "items.csv", R.ITEM_COLUMNS, rows)
    out = {r["item_id"]: r for r in K.check_items(p)}
    assert set(out) == {"P01a", "P01b", "P02a", "P02b"}                                     # food items only
    assert out["P01a"]["verdict"] == "OK" and out["P01a"]["matched_row"] == "kiwi"
    assert out["P01b"]["verdict"].startswith("NOTE") and out["P01b"]["matched_row"] == "Potato, french fries, NFS" and not out["P01b"]["exact_local_row"]
    assert out["P02a"]["verdict"].startswith("WARNING: typed 90, table 86")
    assert out["P02b"]["verdict"] == "EMPTY"
    text = K.check_text(list(out.values()))
    assert "1 OK, 1 NOTE, 1 WARNING, 1 EMPTY" in text and "cannot tell whether the table row is the right food" in text
    assert K.main(["check", "--items", str(p), "--out", str(tmp_path / "chk.txt")]) == 0
    assert K.main(["check", "--items", str(p), "--strict"]) == 1
    assert (tmp_path / "chk.txt").exists() and json.loads((tmp_path / "chk.json").read_text())[0]["item_id"] == "P01a"
    assert K.reference_kcal("kiwi", 95.0) == pytest.approx(57.95)                           # the reference of results/frozen/real/real_table.md (58.0)
    assert K.reference_kcal("sweet potato", 270.0) == pytest.approx(232.2)


# ------------------------------------------------------------------------------------------------------------ the session's scorer has no such dependence

def test_session_scorer_never_looks_a_name_up_and_its_kcal_truth_ignores_row_order(tmp_path):
    src = {m: (PIPELINE / "eval" / f"{m}.py").read_text() for m in ("realsession_score", "realsession_bands", "realsession_sheet")}
    for m, text in src.items():
        for token in ("local_per100g", "foodscan", "price_key", "set_level", "match_level"):
            assert token not in text, f"{m} uses {token}: it would depend on the process-wide matching level"
    ip, sp, rp = synthetic_session(tmp_path, plates=3)
    kcal1 = [(i["item_id"], i["kcal_truth"]) for i in R.validate_session(ip, sp)["items"] if i["kind"] == "food"]
    rows = list(csv.DictReader(ip.open()))
    _write(tmp_path / "items_rev.csv", R.ITEM_COLUMNS, rows[::-1])
    srows = list(csv.DictReader(sp.open()))
    _write(tmp_path / "scans_rev.csv", R.SCAN_COLUMNS, srows[::-1])
    kcal2 = [(i["item_id"], i["kcal_truth"]) for i in R.validate_session(tmp_path / "items_rev.csv", tmp_path / "scans_rev.csv")["items"] if i["kind"] == "food"]
    assert sorted(kcal1) == sorted(kcal2) and all(v is not None for _, v in kcal1)
    results = S.read_runner_results(rp)
    t1 = S.tables(R.validate_session(ip, sp), S.build_rows(R.validate_session(ip, sp), results), B=100, seed=1)
    t2 = S.tables(R.validate_session(tmp_path / "items_rev.csv", tmp_path / "scans_rev.csv"), S.build_rows(R.validate_session(tmp_path / "items_rev.csv", tmp_path / "scans_rev.csv"), results), B=100, seed=1)
    assert t1["S2"]["kcal"]["signed"] == t2["S2"]["kcal"]["signed"] and t1["P1"]["ci"] == t2["P1"]["ci"]
