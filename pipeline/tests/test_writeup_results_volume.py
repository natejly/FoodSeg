"""Tests of tools.writeup_results_volume: the generated blocks, CSV and booktabs files of docs/writeup/RESULTS_VOLUME.md equal a fresh rendering of the
committed result files; the numbers of the tables agree with the source files read without the generator's code; the prose numbers are in the files the
Sources lines name; the commits named in the Sources lines are current; deliberate defects are caught so that a pass means something."""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

import pytest

from tools import writeup_numcheck as N
from tools import writeup_results_volume as W

ROOT = W.ROOT
DOC = ROOT / "docs/writeup/RESULTS_VOLUME.md"


@pytest.fixture(scope="module")
def gen():
    return W.generate()


def rows_of(rel):
    with open(ROOT / rel, newline="") as fh:
        return list(csv.DictReader(fh))


def table_csv(gen, stem):
    return list(csv.DictReader(io.StringIO(gen["files"][f"docs/writeup/tables/{stem}.csv"])))


# ---------------------------------------------------------------------------- generated files equal the rendering

def test_generated_files_and_blocks_equal_a_fresh_rendering(gen):
    assert W.differences(gen) == []


def test_check_mode_exits_zero_on_the_committed_state():
    with pytest.raises(SystemExit) as e:
        W.main(["check"])
    assert e.value.code == 0


def test_every_block_is_present_once_and_in_order():
    text = DOC.read_text()
    for name in W.BLOCKS:
        assert len(re.findall(rf"<!-- block: {name} -->", text)) == 1
        assert len(re.findall(rf"<!-- end: {name} -->", text)) == 1
        assert text.index(f"<!-- block: {name} -->") < text.index(f"<!-- end: {name} -->")
    assert set(re.findall(r"<!-- block: ([\w.\-]+) -->", text)) == set(W.BLOCKS)


def test_a_changed_digit_in_a_block_or_a_changed_file_is_detected(gen, tmp_path, monkeypatch):
    text = DOC.read_text()
    m = re.search(r"\| shipped gate \| (\d+)\.(\d)", text)
    assert m
    bad = text[:m.start(2)] + str((int(m.group(2)) + 1) % 10) + text[m.end(2):]
    d2 = tmp_path / "RESULTS_VOLUME.md"
    d2.write_text(bad)
    monkeypatch.setattr(W, "DOC", d2)
    diff = W.differences(gen)
    assert any("block volume_t" in x for x in diff)
    monkeypatch.setattr(W, "DOC", DOC)
    tampered = dict(gen["files"])
    key = "docs/writeup/tables/volume_t1_true_masks_T2.csv"
    tampered[key] = tampered[key].replace("20.9", "21.9", 1) if "20.9" in tampered[key] else tampered[key] + "x"
    assert key in W.differences({"files": tampered, "blocks": gen["blocks"]})


def test_write_refuses_when_a_source_file_has_uncommitted_changes(monkeypatch):
    monkeypatch.setattr(W, "dirty", lambda p: True)
    with pytest.raises(SystemExit) as e:
        W.main(["write"])
    assert "refusing to write" in str(e.value)


# ---------------------------------------------------------------------------- the numbers equal the sources, read without the generator

def test_t1_rows_equal_the_cells_and_plates_files(gen):
    cells = {(r["unit"], r["arm"]): r for r in rows_of("results/fullplates/stage1/cells.csv")}
    plates = {(r["unit"], r["arm"]): r for r in rows_of("results/fullplates/stage1/plates.csv") if r["group"] == "all"}
    t2 = table_csv(gen, "volume_t1_true_masks_T2")
    assert len(t2) == 8 * 4 and len(table_csv(gen, "volume_t1_true_masks_T0")) == 6 * 4
    block = gen["blocks"]["volume_t1"]
    for d in t2:
        c, p = cells[(d["cell"], d["arm"])], plates[(d["cell"], d["arm"])]
        assert int(d["n_items"]) == int(c["n"]) and int(d["n_plates"]) == int(p["n_plates"])
        assert float(d["median_error_pct"]) == pytest.approx(float(c["median_ape"]), abs=1e-5)
        assert float(d["signed_median_pct"]) == pytest.approx(float(c["median_signed"]), abs=1e-5)
        assert float(d["plate_total_median_error_pct"]) == pytest.approx(float(p["median_ape"]), abs=1e-5)
        if c["ape_scn_lo"]:
            assert float(d["median_error_scene_lo"]) == pytest.approx(float(c["ape_scn_lo"]), abs=1e-5)
            s = f"{float(c['median_ape']):.1f} [{float(c['ape_scn_lo']):.1f}, {float(c['ape_scn_hi']):.1f}]"
            assert s in block
        else:
            assert d["median_error_scene_lo"] == ""        # space carving: the study published no interval, none is invented
    # the arms that carry no interval in the source carry none in the table
    assert {d["arm"] for d in t2 if d["median_error_scene_lo"] == ""} == {"CV"}


def test_t1_rule_rows_equal_decision_json(gen):
    d = json.loads((ROOT / "results/fullplates/stage1/decision.json").read_text())
    block = gen["blocks"]["volume_t1"]
    rule = block[block.index("T-V1c"):block.index("T-V1d")]
    rows = [r for r in rule.splitlines() if r.startswith("| ") and not r.startswith("| condition") and not r.startswith("|---")]
    verdicts = [r.split("|")[-2].strip() for r in rows]
    want = [d["cond1"]["pass"], d["q1"]["pass"], d["cond3"]["ip"]["pass"], d["cond3"]["v3b"]["pass"], d["cond4"]["ip"]["pass"], d["cond4"]["v3b"]["pass"]]
    assert verdicts[:6] == ["pass" if w else "fail" for w in want]
    assert verdicts[6] == ("carries over" if d["carries_over"] else "does not carry over")
    assert f"{d['cond1']['diff']:+.2f} [{d['cond1']['lo']:+.2f}, {d['cond1']['hi']:+.2f}]" in rule


def test_t2_rule_rows_equal_decision2_json(gen):
    d = json.loads((ROOT / "results/fullplates/stage2/decision2.json").read_text())
    block = gen["blocks"]["volume_t2"]
    rule = block[block.index("T-V2b"):block.index("T-V2c")]
    rows = [r for r in rule.splitlines() if r.startswith("| ") and not r.startswith("| condition") and not r.startswith("|---")]
    assert len(rows) == 8
    for arm, col in (("C1", 4), ("C2", 7)):
        R = d["rules"][arm]
        flat = [R["cond1"]["pass"], R["cond2"]["pass"], R["cond3"]["main"]["pass"], R["cond3"]["v3b_nom"]["pass"], R["cond4"]["main"]["pass"], R["cond4"]["v3b_nom"]["pass"], R["cond5"]["pass"]]
        got = [r.split("|")[col + 1].strip() for r in rows[:7]]
        assert got == ["pass" if x else "fail" for x in flat]
        assert rows[7].split("|")[col + 1].strip() == ("holds" if R["holds"] else "does not hold")
    # the verdicts as the study states them: blend fails condition 1; plane closing fails 3 and 5
    assert d["rules"]["C1"]["failing"] == [1] and d["rules"]["C2"]["failing"] == [3, 5]


def test_held_out_rows_are_the_committed_rows_quoted_unchanged(gen):
    for stem, rel in (("volume_t1_hold", "results/fullplates/stage1/hold_cells.csv"), ("volume_t2_hold", "results/fullplates/stage2/hold2_cells.csv")):
        src = {(r["unit"], r["arm"]): r for r in rows_of(rel)}
        for d in table_csv(gen, stem):
            key = (d["cell"], d["arm"])
            c = src[key]
            assert float(d["median_error_pct"]) == pytest.approx(float(c["median_ape"]), abs=1e-5)
            assert int(d["n_items"]) == int(c["n"])
    # no HOLD file other than the committed tables is read by the generator
    import inspect
    code = inspect.getsource(W)
    assert "hold_plates_all_items" not in code and "hold2_plate_totals" not in code and "rows_slim" not in code and "rows_chain" not in code


def test_sealed_test_tables_equal_summary_json(gen):
    d = json.loads((ROOT / "results/confirm/main/summary.json").read_text())
    hyp = {r["id"]: r for r in table_csv(gen, "volume_t4_hypotheses")}
    assert set(hyp) == {"H1", "H2", "H3a", "H3b", "H4", "H5"}
    for h in hyp:
        assert hyp[h]["label"] == d["hypotheses"][h]["label"]
    assert float(hyp["H1"]["estimate"]) == pytest.approx(d["hypotheses"]["H1"]["point"], abs=1e-5)
    assert float(hyp["H3a"]["estimate"]) == pytest.approx(100 * d["hypotheses"]["H3a"]["point"], abs=1e-4)
    arms = {r["arm"]: r for r in table_csv(gen, "volume_t4_arms")}
    assert set(arms) == set(d["arms"])
    for a in d["arms"]:
        assert float(arms[a]["median_error_pct"]) == pytest.approx(d["absolute"][a]["median_ape"][0], abs=1e-5)
        assert int(arms[a]["n_items"]) == d["absolute"][a]["n_items"]
    con = {r["contrast"]: r for r in table_csv(gen, "volume_t4_contrasts")}
    assert set(con) == set(d["contrasts"])
    for c in con:
        assert float(con[c]["estimate_points"]) == pytest.approx(d["contrasts"][c]["median_ape"]["point"], abs=1e-5)
    sens = table_csv(gen, "volume_t4_sensitivity")
    assert len(sens) == 3 + len(W.SENS_LABEL)


def test_band_tables_equal_the_strata_files(gen):
    src = {(r["unit"], r["band"], r["arm"]): r for r in rows_of("results/fullplates/stage1/strata_band.csv")}
    data = table_csv(gen, "volume_t3_band_true_masks")
    present = {(r["unit"], r["band"]) for r in src.values() if r["unit"] in {d["cell"] for d in data}}
    assert len(data) == len(present) == 18         # the validation and the older plates each lack one band
    assert not any(d["cell"] == "C_T2_ip" and d["band_ml"] == "<10" for d in data)     # the validation plates hold no item below 10 mL
    for d in data:
        for arm in W.ARMS4:
            s = src[(d["cell"], d["band_ml"], arm)]
            assert float(d[f"{arm}_median_error_pct"]) == pytest.approx(float(s["median_ape"]), abs=1e-5)
            assert int(d["n_items"]) == int(s["n"])


def test_pose_ladder_and_budget_equal_budget_json(gen):
    d = json.loads((ROOT / "results/surfbias/dev/budget.json").read_text())
    lad = {r["rung"]: r for r in table_csv(gen, "volume_t5_pose_ladder")}
    assert set(lad) == {"B", "P", "NP"}
    for k in lad:
        assert int(lad[k]["n_items"]) == d[k]["all"]["n_items"]
        assert float(lad[k]["strict_median_error_pct"]) == pytest.approx(d[k]["all"]["ape_pct"][0], abs=1e-5)
        assert float(lad[k]["signed_median_pct"]) == pytest.approx(d[k]["all"]["signed_pct"][0], abs=1e-5)
    # the ladder falls: shipped poses > true poses > true poses and clean depth (strict median error)
    assert float(lad["B"]["strict_median_error_pct"]) > float(lad["P"]["strict_median_error_pct"]) > float(lad["NP"]["strict_median_error_pct"])
    bud = {r["component"]: r for r in table_csv(gen, "volume_t5_error_budget")}
    for c, _ in W.COMPONENTS:
        assert float(bud[c]["median_pct_of_true"]) == pytest.approx(d["B"]["all"][c]["pct"][0], abs=1e-5)
    assert float(bud["TOTAL"]["median_pct_of_true"]) == pytest.approx(d["B"]["all"]["signed_pct"][0], abs=1e-5)
    chg = {r["group"]: r for r in table_csv(gen, "volume_t5_budget_change")}
    assert float(chg["support"]["B_to_P_median_pct"]) == pytest.approx(d["B->P"]["groups"]["support"][0], abs=1e-5)


def test_single_food_rows_equal_the_round_files(gen):
    src = rows_of("results/voldial/round2a/tables/ranked_all.csv")
    data = table_csv(gen, "volume_t6_single_food_dev")
    assert len(data) == 2 * 9 + 1          # three estimators at three captures for both populations, and the blend at the standard capture for all items
    for d in data:
        kind = "reference" if d["config"] != "blend|w0.75" else "family best"
        rows = [r for r in src if r["masks"] == "gt" and r["context"] == d["capture"] and r["pop"] == d["population"] and r["config"] == d["config"] and r["kind"] == kind
                and (kind == "reference" or r["family"] == "BL")]
        assert rows, d
        assert float(d["insample_score"]) == pytest.approx(float(rows[0]["insample_score"]), abs=1e-5)
        assert float(d["loco_score"]) == pytest.approx(float(rows[0]["loco_score"]), abs=1e-5)
    mf = json.loads((ROOT / "results/mf3d/arms/cat/summary.json").read_text())
    arms = {r["arm"]: r for r in table_csv(gen, "volume_t6_single_food_arms")}
    assert set(arms) == set(mf["absolute"])
    for a, r in arms.items():
        assert float(r["median_error_pct"]) == pytest.approx(mf["absolute"][a]["median_ape"][0], abs=1e-5)
        assert int(r["n_items"]) == 51 and int(r["n_categories"]) == 22


def test_no_held_out_single_food_file_is_read_by_the_generator():
    import inspect
    code = inspect.getsource(W)
    for forbidden in ("voldial/test", "s3deasy/test_", "mirror_test_sealed", "seal2", "confirm2cap/s99"):
        assert forbidden not in code


# ---------------------------------------------------------------------------- labels, names, prose

OPAQUE = re.compile(r"(?<![\[\w])(R0|C1|C2|CV|T0|T2|BL25|BL50|iphone_v2|lidar_v3b|FIT|HOLD|v3b_nom|FROZEN1)(?![\]\w])")


def test_generated_text_uses_the_readers_names_the_internal_label_only_in_brackets(gen):
    for name, text in gen["blocks"].items():
        hits = [(i + 1, m.group(0)) for i, line in enumerate(text.splitlines()) for m in OPAQUE.finditer(line)]
        # arm names of the sealed test table carry their registered label in brackets; anything else is a defect
        assert hits == [], (name, hits[:5])


def test_plain_replaces_internal_labels_mechanically():
    assert W.plain("C1 beats R0 under iphone_v2 on T2 FIT rows") == "the blend beats the shipped gate under iPhone LiDAR model on decision-cell items, low-ring capture"
    assert "R0" not in W.plain("score(C1) - score(R0), CV and C2 at T0 and T2: lidar_v3b nominal, v3b: R0 1")


def test_formatting_helpers():
    assert W.f(-0.04, 1) == "0.0" and W.f(0.04, 1, True) == "0.0" and W.f(2.345, 2, True) == "+2.35" and W.f(float("nan")) == "n/a"
    assert W.ci(19.64, 17.81, 21.83) == "19.6 [17.8, 21.8]" and W.ci(5.0, float("nan"), float("nan")) == "5.0" and W.ci(float("nan"), 1, 2) == "n/a"
    assert W.iv(-1.234, 0.5, 1, True) == "[-1.2, +0.5]" and W.iv(float("nan"), 1.0) == "n/a"


def test_tex_files_are_balanced_booktabs_tables(gen):
    for rel, text in gen["files"].items():
        if not rel.endswith(".tex"):
            continue
        lines = text.splitlines()
        spec = re.search(r"\\begin\{tabular\}\{(\w+)\}", text).group(1)
        assert "\\toprule" in text and "\\midrule" in text and "\\bottomrule" in text and text.rstrip().endswith("\\end{tabular}")
        body = [ln for ln in lines if ln.endswith("\\\\")]
        assert body and all(ln.count(" & ") == len(spec) - 1 for ln in body), rel


def test_sources_lines_name_the_current_commit_of_every_file():
    text = DOC.read_text()
    pairs = re.findall(r"`([\w./\-]+\.\w+)` \(`([0-9a-f]{8})`\)", text)
    assert len(pairs) > 20
    for path, h in pairs:
        assert W.commit_of(path) == h, (path, h, W.commit_of(path))


def test_every_number_of_the_prose_is_in_a_file_the_sources_lines_name():
    r = N.check(DOC, ROOT)
    assert r["not_found"] == [] and r["blocks_with_numbers_and_no_source"] == [] and r["source_problems"] == []
    assert r.get("unanchored", []) == []           # a number found only by chance in a large file is a defect
    assert r["numbers_checked"] > 100


def test_the_document_has_no_private_or_session_text():
    text = DOC.read_text() + "".join(W.generate()["files"].values())
    for bad in ("@gmail", "/home/", "/nfs/", "bouchet", "Co-Authored", "Generated with"):
        assert bad not in text
