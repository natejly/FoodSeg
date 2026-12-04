"""pipeline/eval/realsession_bands.py: primary +-5 % and secondary +-3 % claim bands (amendment A1 of docs/REAL_SESSION_PREREG.md)."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_bands as B  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write, score, synthetic_session  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def test_registered_bands():
    assert B.PRIMARY_BAND_PCT == 5.0 and B.SECONDARY_BAND_PCT == 3.0


def test_band_verdict_rule_per_band():
    def p1(lo, hi, gate="PASS"):
        return {"ci": {"lo": lo, "hi": hi}, "procedure_gate": gate}
    # inside +-3: confirmed for both bands
    assert B.band_verdict(p1(-1.0, 2.0), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(-1.0, 2.0), 3.0).startswith("CONFIRMED")
    # inside +-5 but crossing +3: primary confirmed, secondary not decided
    assert B.band_verdict(p1(0.5, 4.0), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(0.5, 4.0), 3.0).startswith("NOT DECIDED")
    # wholly above +3 but inside +5: primary confirmed, secondary refuted
    assert B.band_verdict(p1(3.5, 4.5), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(3.5, 4.5), 3.0).startswith("REFUTED")
    # crossing +5: primary not decided; wholly above +5: refuted for both
    assert B.band_verdict(p1(2.0, 6.0), 5.0).startswith("NOT DECIDED")
    assert B.band_verdict(p1(5.5, 8.0), 5.0).startswith("REFUTED") and B.band_verdict(p1(5.5, 8.0), 3.0).startswith("REFUTED")
    assert B.band_verdict(p1(None, None), 5.0).startswith("NOT ESTIMABLE")
    # a failed procedure gate turns a confirmation into NOT CONFIRMABLE, a refutation stands
    assert B.band_verdict(p1(-1.0, 2.0, "FAIL"), 5.0).startswith("NOT CONFIRMABLE")
    assert B.band_verdict(p1(5.5, 8.0, "FAIL"), 5.0).startswith("REFUTED")


def test_apply_bands_rejects_inverted_or_equal_bands():
    T = {"P1": {"ci": {"lo": 0.0, "hi": 1.0}, "procedure_gate": "PASS"}}
    for p, s in ((3.0, 5.0), (5.0, 5.0), (5.0, 0.0)):
        with pytest.raises(ValueError):
            B.apply_bands(T, p, s)


@pytest.mark.parametrize("g_err", [1.0, 4.0, 6.0, -4.0])
def test_apply_bands_agrees_with_the_unchanged_scorer_at_its_own_margin(tmp_path, g_err):
    ip, sp, rp = synthetic_session(tmp_path, g_err=g_err)
    session, rows, T = score(ip, sp, rp, tmp_path)
    own_margin, own_verdict = T["P1"]["margin_pct"], T["P1"]["verdict"]       # what realsession_score itself decided
    B.apply_bands(T)
    assert B.band_verdict(T["P1"], own_margin) == own_verdict                  # same rule, same text, same gate handling
    assert T["P1"]["margin_pct"] == 5.0 and T["P1"]["verdict"] == T["P1"]["bands"][0]["verdict"]
    assert [b["role"] for b in T["P1"]["bands"]] == ["PRIMARY", "SECONDARY"]
    assert T["P1"]["ci"]["lo"] is not None                                    # the interval itself is untouched
    v5, v3 = T["P1"]["verdict"], T["P1"]["verdict_secondary"]
    if g_err == 1.0:
        assert v5.startswith("CONFIRMED") and v3.startswith("CONFIRMED")
    if g_err in (4.0, -4.0):
        assert v5.startswith("CONFIRMED") and v3.startswith("REFUTED")
    if g_err == 6.0:
        assert v5.startswith("REFUTED") and v3.startswith("REFUTED")


def test_gate_failure_blocks_confirmation_in_both_bands(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0)
    items = list(csv.DictReader(ip.open()))
    g = round(180 * R.water_density_g_ml(20.0), 4)
    items.append(dict(plate_id="C01", item_id="C01a", kind="calibration", food_name="ball", shape_class="round", bagged="no", mass_before_g=150, mass_after_g=150,
                      disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0, known_volume_ml=200.0))     # 10 % off geometry
    _write(ip, R.ITEM_COLUMNS, items)
    session, rows, T = score(ip, sp, rp, tmp_path)
    B.apply_bands(T)
    assert T["P1"]["procedure_gate"] == "FAIL"
    assert T["P1"]["verdict"].startswith("NOT CONFIRMABLE") and T["P1"]["verdict_secondary"].startswith("NOT CONFIRMABLE")


def test_cli_prints_both_bands_and_leaves_the_scorer_untouched(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=4.0)
    out = tmp_path / "out"
    before = S.PRIMARY_MARGIN_PCT
    rc = B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(out), "--boot", "200"])
    assert rc == 0 and S.PRIMARY_MARGIN_PCT == before                          # the module-level margin is restored
    T = json.loads((out / "tables.json").read_text())
    md = (out / "tables.md").read_text()
    assert T["P1"]["n_items"] == 24 and T["P1"]["margin_pct"] == 5.0
    assert T["P1"]["verdict"].startswith("CONFIRMED") and T["P1"]["verdict_secondary"].startswith("REFUTED")
    assert "Claim 'within +-5 %': **CONFIRMED" in md                           # the P1 sentence names the primary band
    assert "| PRIMARY | mean signed volume bias within +-5 % | CONFIRMED" in md
    assert "| SECONDARY | mean signed volume bias within +-3 % | REFUTED" in md
    assert md.index("### P1 by claim band") < md.index("## P2. PRIMARY")
    # bands are parameters
    out2 = tmp_path / "out2"
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(out2), "--boot", "200",
                   "--primary-band", "3", "--secondary-band", "2"]) == 0
    T2 = json.loads((out2 / "tables.json").read_text())
    assert [b["band_pct"] for b in T2["P1"]["bands"]] == [3.0, 2.0] and T2["P1"]["verdict"].startswith("REFUTED")
    # sheet errors stop everything, as in the scorer
    bad = list(csv.DictReader(ip.open()))
    bad[0]["mass_before_g"] = "95 g"
    _write(ip, R.ITEM_COLUMNS, bad)
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(tmp_path / "o3")]) == 2


def test_sample_dry_run_lists_both_bands(tmp_path):
    d = REPO / "data" / "real_session" / "sample"
    runs, t2 = REPO / "results" / "realcheck" / "tables_runs.csv", REPO / "results" / "realcheck" / "tables.json"
    if not (d / "items_sample.csv").exists() or not runs.exists():
        pytest.skip("sample or realcheck results not present")
    out = tmp_path / "sample"
    assert B.main(["score", "--items", str(d / "items_sample.csv"), "--scans", str(d / "scans_sample.csv"), "--results", str(runs),
                   "--compare-realcheck", str(t2), "--out", str(out), "--boot", "200"]) == 0
    T = json.loads((out / "tables.json").read_text())
    md = (out / "tables.md").read_text()
    assert T["compare_realcheck_T2"]["match"] and T["compare_realcheck_T2"]["n_compared"] == 4
    assert T["P1"]["verdict"].startswith("NOT ESTIMABLE") and T["P1"]["verdict_secondary"].startswith("NOT ESTIMABLE")      # one plate: no interval
    assert "BELOW THE MINIMUM" in md and "| PRIMARY | mean signed volume bias within +-5 %" in md and "| SECONDARY | mean signed volume bias within +-3 %" in md
    assert sorted(round(r["err_vol_pct"], 1) for r in T["S0"]) == [-1.3, -0.5, 2.4, 9.2]


# ---------------------------------------------------------------------------------------------------------------- amendment A2: two parts

def _two_part(tmp_path, g1=3.5, f2=1 / 1.035, plates=24, calibration=None):
    """P01-P12 = part 1, the other plates part 2.  The generator's error is g1 % on every plate; the predicted volumes of part 2 are multiplied by f2, so
    part 1 has the error g1 and part 2 (1 + g1 / 100) f2 - 1 (the defaults: +3.5 % and 0 %).  `calibration` = {plate: displaced mL} for calibration
    objects of 200 mL geometric volume (C01 is part 1, any other part 2).  Returns the items, scans and results csv and the parts csv."""
    ip, sp, rp = synthetic_session(tmp_path, g_err=g1, plates=plates)
    res = list(csv.DictReader(rp.open()))
    for r in res:
        if int(re.search(r"_p(\d\d)_", r["scan"]).group(1)) > 12:
            for k in ("raw", "corr", "mass_raw", "mass_corr", "kcal_corr"):
                r[k] = float(r[k]) * f2
    _write(rp, list(res[0]), res)
    labels = {f"P{p:02d}": 1 if p <= 12 else 2 for p in range(1, plates + 1)}
    if calibration:
        items = list(csv.DictReader(ip.open()))
        for cid, shown in calibration.items():
            g = round(shown * R.water_density_g_ml(20.0), 4)
            items.append(dict(plate_id=cid, item_id=cid + "a", kind="calibration", food_name="ball", shape_class="round", bagged="no", mass_before_g=150,
                              mass_after_g=150, disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0, known_volume_ml=200.0))
            labels[cid] = 1 if cid == "C01" else 2
        _write(ip, R.ITEM_COLUMNS, items)
    pp = _write(tmp_path / "parts.csv", ["plate_id", "part"], [dict(plate_id=k, part=v) for k, v in labels.items()])
    return ip, sp, rp, pp


def _log(tmp_path, *headings):
    """An append-only log: an unrelated entry, then one entry per heading text, in the order given."""
    L = ["# COORDINATION", "", "## 2026-12-04 10:23 CST MAIN/realkit - something else", "- body of an entry"]
    for h in headings:
        L += ["", f"## 2026-12-05 09:00 CST MAIN/realkit - {h}", "- body"]
    p = tmp_path / "COORDINATION.md"
    p.write_text("\n".join(L) + "\n")
    return p


RUN, NO, START = f"{B.MARK_DECISION} RUN", f"{B.MARK_DECISION} NO", B.MARK_SCORING


def _cli(tmp_path, ip, sp, rp, pp, log, out="out"):
    rc = B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(tmp_path / out), "--boot", "200",
                 "--parts", str(pp), "--coordination", str(log)])
    assert rc == 0
    o = tmp_path / out
    return json.loads((o / "tables.json").read_text()), (json.loads((o / "tables_all.json").read_text()) if (o / "tables_all.json").exists() else None), o


def test_read_parts_checks_every_plate_and_every_label(tmp_path):
    ids = ["P01", "P02", "E01"]
    ok = _write(tmp_path / "p.csv", ["plate_id", "part"], [dict(plate_id="P01", part=1), dict(plate_id="p02", part=2), dict(plate_id="E01", part=1), dict(plate_id="P13", part=2)])
    assert B.read_parts(ok, ids) == {"P01": 1, "P02": 2, "E01": 1}                 # lower case accepted; a label for a plate that is not in the sheets is ignored
    bad = _write(tmp_path / "b.csv", ["plate_id", "part"], [dict(plate_id="P01", part=3), dict(plate_id="P01", part=1), dict(plate_id="P01", part=1)])
    with pytest.raises(ValueError) as e:
        B.read_parts(bad, ids)
    assert "must be 1 or 2" in str(e.value) and "listed twice" in str(e.value) and "no part for plate(s) ['E01', 'P02']" in str(e.value)
    with pytest.raises(ValueError):
        B.read_parts(_write(tmp_path / "n.csv", ["plate", "p"], [dict(plate="P01", p=1)]), ids)


def test_decision_state_reads_the_order_of_the_log(tmp_path):
    st = B.decision_state(_log(tmp_path, NO, RUN, START))
    assert st["decision"] == "RUN" and st["scoring_start_line"] > st["decision_line"] and st["late_decisions"] == []       # the last entry above the start counts
    st = B.decision_state(_log(tmp_path, RUN, START, NO))
    assert st["decision"] == "RUN" and [d["decision"] for d in st["late_decisions"]] == ["NO"]                              # a later entry is ignored, and reported
    st = B.decision_state(_log(tmp_path, START, RUN))
    assert st["decision"] is None and [d["decision"] for d in st["late_decisions"]] == ["RUN"]
    st = B.decision_state(_log(tmp_path, RUN))
    assert st["decision"] == "RUN" and st["scoring_start_line"] is None                                                       # the order cannot be verified
    (tmp_path / "x.md").write_text(f"{B.MARK_DECISION} RUN in a body line, no heading\n- {START}\n")
    assert B.decision_state(tmp_path / "x.md")["decision"] is None and B.decision_state(tmp_path / "x.md")["scoring_start_line"] is None     # only headings count
    assert B.decision_state(tmp_path / "missing.md")["log_found"] is False


def test_subset_session_is_the_session_of_those_plates_alone(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    ip, sp, rp, pp = _two_part(tmp_path / "a")
    session = R.validate_session(ip, sp)
    parts = B.read_parts(pp, session["summary"]["plate_kinds"])
    s1 = B.subset_session(session, {p for p, k in parts.items() if k == 1})
    rows1 = [r for r in S.build_rows(session, S.read_runner_results(rp)) if r["plate_id"] in s1["summary"]["plate_kinds"]]
    ip2, sp2, rp2 = synthetic_session(tmp_path / "b", g_err=3.5, plates=12)
    alone = R.validate_session(ip2, sp2)
    T_alone = S.tables(alone, S.build_rows(alone, S.read_runner_results(rp2)), B=200, seed=1)
    T_sub = S.tables(s1, rows1, B=200, seed=1)
    assert s1["summary"]["valid_volume_food_items"] == alone["summary"]["valid_volume_food_items"] == 24
    assert T_sub["P1"]["ci"] == T_alone["P1"]["ci"] and T_sub["status"] == T_alone["status"]


def test_foods_check_minimum_over_both_parts():
    def build(p2_names, p2_shapes=B.SHAPES):
        items, parts = [], {}
        for k, names, shapes in ((1, [f"f{i}" for i in range(8)], B.SHAPES), (2, p2_names, p2_shapes)):
            for i, n in enumerate(names):
                items.append(dict(plate_id=f"P{k}{i}", kind="food", food_name=n, shape_class=shapes[i % len(shapes)]))
                parts[f"P{k}{i}"] = k
        return {"items": items}, parts
    s, p = build([f"f{i}" for i in range(8)])                                              # part 2 repeats part 1: 8 foods in all
    fc = B.foods_check(s, p)
    assert (fc["foods_both_parts"], fc["new_in_part2"], fc["ok"]) == (8, 0, False)
    s, p = build([f"f{i}" for i in range(4)] + [f"g{i}" for i in range(4)])                # 4 new foods in part 2: 12 in all
    fc = B.foods_check(s, p)
    assert (fc["foods_both_parts"], fc["new_in_part2"], fc["ok"]) == (12, 4, True)
    s, p = build([f"f{i}" for i in range(4)] + [f"g{i}" for i in range(4)], p2_shapes=("round", "pile", "undercut"))
    fc = B.foods_check(s, p)
    assert fc["ok"] is False and fc["missing_shape_classes"] == {"1": [], "2": ["thin"]}


def test_two_part_rule_registered_run(tmp_path):
    ip, sp, rp, pp = _two_part(tmp_path)
    T1, Tall, out = _cli(tmp_path, ip, sp, rp, pp, _log(tmp_path, RUN, START))
    p1 = T1["P1"]
    # part 1 alone: +3.5 % on every plate: +-5 % confirmed (final); +-3 % refuted, but only descriptive now
    assert p1["n_plates"] == 12 and p1["n_items"] == 24 and p1["margin_pct"] == 5.0 and p1["verdict"].startswith("CONFIRMED")
    assert p1["verdict_secondary"].startswith(B.LABEL_DESCRIPTIVE) and "REFUTED" in p1["verdict_secondary"]
    # all plates: part 2 has 0 %, the pooled interval (mean 1.75) lies inside +-3 %: decided once, pre-registered; there is no +-5 % verdict on all plates
    pooled = Tall["P1"]
    assert pooled["n_plates"] == 24 and pooled["n_items"] == 48 and pooled["registered"] is True and pooled["margin_pct"] == 3.0
    assert pooled["verdict"].startswith("CONFIRMED") and [b["band_pct"] for b in pooled["bands"]] == [3.0]
    assert pooled["ci"]["est"] == pytest.approx(1.75, abs=1e-3) and 0.9 < pooled["ci"]["lo"] < 1.1 and 2.4 < pooled["ci"]["hi"] < 2.6
    assert pooled["procedure_gate"] == "NOT RUN"                                                    # no calibration plate in this session: said, not blocking
    d = T1["two_part"]["part_difference"]
    assert d["part1"]["est"] == pytest.approx(3.5, abs=1e-3) and d["part2"]["est"] == pytest.approx(0.0, abs=1e-3)
    assert d["part1_minus_part2"]["est"] == pytest.approx(3.5, abs=1e-3)
    md, mda = (out / "tables.md").read_text(), (out / "tables_all.md").read_text()
    assert "## Two-part design (amendment A2)" in md and "FINAL: decided on part 1 alone, never re-tested" in md and "pre-registered: the RUN decision was logged" in md
    assert B.LABEL_POST_HOC not in md and "this file decides the SECONDARY claim only" in mda and "## P1 on all plates" in mda
    assert T1["two_part"]["foods"]["ok"] is False and T1["two_part"]["foods"]["foods_both_parts"] == 8        # the synthetic foods repeat in part 2: below the food minimum
    assert "BELOW THE FOOD MINIMUM" in md


@pytest.mark.parametrize("headings, why", [
    ((START, RUN), "only after scoring started"),
    ((), "no " + START),
    ((RUN,), "no " + START),
    ((START,), "no part-2 decision entry above"),
    ((NO, START), "the decision logged before scoring was NO"),
])
def test_two_part_post_hoc_continuation(tmp_path, headings, why):
    ip, sp, rp, pp = _two_part(tmp_path)
    T1, Tall, _ = _cli(tmp_path, ip, sp, rp, pp, _log(tmp_path, *headings))
    v = Tall["P1"]["verdict"]
    assert v.startswith(B.LABEL_POST_HOC) and why in v and "CONFIRMED" in v          # the raw verdict stays visible, behind the label
    assert Tall["P1"]["registered"] is False and T1["two_part"]["secondary_pooled"]["registered"] is False
    assert T1["P1"]["verdict"].startswith("CONFIRMED") and not T1["P1"]["verdict"].startswith(B.LABEL_POST_HOC)     # the primary claim is not touched


def test_missing_log_is_post_hoc_and_a_bad_parts_file_stops_the_run(tmp_path):
    ip, sp, rp, pp = _two_part(tmp_path)
    T1, Tall, _ = _cli(tmp_path, ip, sp, rp, pp, tmp_path / "no_such_log.md")
    assert Tall["P1"]["verdict"].startswith(B.LABEL_POST_HOC) and "was not found" in Tall["P1"]["verdict"]
    _write(pp, ["plate_id", "part"], list(csv.DictReader(pp.open()))[:-1])                         # the label of P24 is missing
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(tmp_path / "o2"), "--parts", str(pp)]) == 2


def test_primary_verdict_is_decided_on_part_1_whatever_part_2_does(tmp_path):
    ip, sp, rp, pp = _two_part(tmp_path, f2=1.2)                      # part 2: +24.2 %
    T1, Tall, _ = _cli(tmp_path, ip, sp, rp, pp, _log(tmp_path, RUN, START))
    assert T1["P1"]["verdict"].startswith("CONFIRMED") and T1["P1"]["ci"]["est"] == pytest.approx(3.5, abs=1e-3)       # part 1 alone: unchanged
    assert Tall["P1"]["verdict"].startswith("REFUTED") and [b["band_pct"] for b in Tall["P1"]["bands"]] == [3.0]      # +-3 % on all plates; no +-5 % on all plates


def test_procedure_check_must_pass_in_both_parts(tmp_path):
    ip, sp, rp, pp = _two_part(tmp_path, calibration={"C01": 200.0, "C02": 180.0})       # C02 reads 10 % low
    T1, Tall, _ = _cli(tmp_path, ip, sp, rp, pp, _log(tmp_path, RUN, START))
    assert T1["P1"]["procedure_gate"] == "PASS" and T1["P1"]["verdict"].startswith("CONFIRMED")      # part 1: its own check passed
    assert T1["two_part"]["secondary_pooled"]["gate_by_part"] == {"part1": "PASS", "part2": "FAIL"}
    assert Tall["P1"]["procedure_gate"] == "FAIL" and Tall["P1"]["verdict"].startswith("NOT CONFIRMABLE")
    assert B.pooled_gate(["PASS", "NOT RUN"]) == "NOT RUN" and B.pooled_gate(["PASS", "PASS"]) == "PASS" and B.pooled_gate(["NOT RUN", "FAIL"]) == "FAIL"


def test_part_2_absent_or_below_the_minimum_leaves_the_secondary_claim_on_part_1(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    ip, sp, rp, pp = _two_part(tmp_path / "a", plates=12)                # no plate of part 2: the result of A1, plus the note on a logged RUN that was not carried out
    T1, Tall, out = _cli(tmp_path / "a", ip, sp, rp, pp, _log(tmp_path / "a", RUN, START))
    assert Tall is None and not (out / "tables_all.md").exists() and T1["two_part"]["plan"]["part2_present"] is False
    assert T1["P1"]["verdict"].startswith("CONFIRMED") and T1["P1"]["verdict_secondary"].startswith("REFUTED")      # +-5 % and +-3 % on the 12 plates, as A1
    assert "a RUN decision is logged, not carried out" in (out / "tables.md").read_text()
    ip, sp, rp, pp = _two_part(tmp_path / "b", plates=16)                # 4 plates of part 2 (8 items): below 20 items on 10 plates, descriptive; the claim stays on part 1
    T1, Tall, out = _cli(tmp_path / "b", ip, sp, rp, pp, _log(tmp_path / "b", RUN, START))
    plan = T1["two_part"]["plan"]
    assert Tall is None and plan["part2_complete"] is False and plan["secondary_basis"] == "part 1" and plan["part2_valid_items"] == 8
    assert T1["P1"]["verdict_secondary"].startswith("REFUTED") and "below the minimum of section 6" in (out / "tables.md").read_text()
    assert T1["two_part"]["part_difference"]["part2"]["n_clusters"] == 4                  # reported, descriptive
