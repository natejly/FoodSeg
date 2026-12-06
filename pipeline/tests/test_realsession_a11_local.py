"""Tests of tools/realsession_a11_local.py (records and comparisons of stage 2 of amendment A11): synthetic inputs only, no scan, no mesh."""
import copy
import hashlib

import pytest

from tools import realsession_a11_local as L

TIME_V = """\tCommand being timed: "python -m something"
\tUser time (seconds): 120.50
\tSystem time (seconds): 4.25
\tPercent of CPU this job got: 17%
\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:12:03.50
\tMaximum resident set size (kbytes): 6291456
\tExit status: 0
"""


def _doc(offset: float = 0.0):
    cell = {"arms": {k: 10.0 + i + offset for i, (k, _) in enumerate(L.SARMS) if k != "s_raw"}, "s_raw": 9.0 + offset}
    item = {k: 20.0 + offset for k, _ in L.F7ARMS}
    return {"sarms": {"scanA/kiwi": cell}, "f7": {"scanA": {"items": {"kiwi": item}}}}


def test_parse_time_v_reads_wall_cpu_and_peak_memory():
    r = L.parse_time_v(TIME_V)
    assert r["wall_s"] == 1 * 3600 + 12 * 60 + 3.5
    assert r["cpu_s"] == pytest.approx(124.75)
    assert r["max_rss_gib"] == pytest.approx(6.0)
    assert r["exit_status"] == 0
    assert r["cpu_over_wall"] == pytest.approx(124.75 / 4323.5)
    with pytest.raises(ValueError):
        L.parse_time_v("no record here")


def test_parse_time_v_minutes_and_seconds_format():
    r = L.parse_time_v(TIME_V.replace("1:12:03.50", "4:51.25"))
    assert r["wall_s"] == pytest.approx(4 * 60 + 51.25)


def test_identical_values_are_counted_identical_and_within():
    rows = L.compare_rows(_doc(), _doc())
    by = L.per_arm(rows)
    assert len(rows) == (len(L.SARMS) + len(L.F7ARMS))
    assert all(d["n"] == d["n_identical"] == d["n_within"] and d["max_abs_diff_ml"] == 0 for d in by.values())


def test_the_pass_mark_is_half_a_percent_or_a_fifth_of_a_millilitre():
    ref = _doc()
    loc = copy.deepcopy(ref)
    loc["sarms"]["scanA/kiwi"]["arms"]["s_ext"] += 0.15                # 0.15 mL on about 11 mL: within by the absolute mark
    loc["f7"]["scanA"]["items"]["kiwi"]["h5"] = 400.0 * 1.004          # 0.4 % of 400 mL = 1.6 mL: within by the relative mark
    loc["f7"]["scanA"]["items"]["kiwi"]["h6"] = 400.0 * 1.006          # 0.6 % and 2.4 mL: outside
    ref["f7"]["scanA"]["items"]["kiwi"]["h5"] = 400.0
    ref["f7"]["scanA"]["items"]["kiwi"]["h6"] = 400.0
    by = L.per_arm(L.compare_rows(loc, ref))
    assert by["S_ext"]["n_within"] == 1 and by["S_ext"]["n_identical"] == 0 and by["S_ext"]["max_abs_diff_ml"] == pytest.approx(0.15)
    assert by["H5"]["n_within"] == 1
    assert by["H6"]["n_within"] == 0 and by["H6"]["max_abs_rel_diff_pct"] == pytest.approx(0.6)
    assert by["H6"]["max_abs_diff_ml"] == pytest.approx(2.4)


def test_a_missing_local_value_is_not_within_and_an_extra_local_value_is_an_error():
    ref, loc = _doc(), _doc()
    loc["sarms"]["scanA/kiwi"]["arms"]["f"] = None
    by = L.per_arm(L.compare_rows(loc, ref))
    assert by["F"]["n_within"] == 0 and by["F"]["max_abs_diff_ml"] == float("inf")
    loc2 = _doc()
    loc2["sarms"]["scanB/kiwi"] = loc2["sarms"]["scanA/kiwi"]
    with pytest.raises(ValueError):
        L.compare_rows(loc2, ref)


def test_merge_needs_both_parts():
    a, b = {"sarms": {"x": 1}, "audit": {"n": 1}}, {"f7": {"y": 2}, "audit": {"n": 2}}
    m = L.merge(a, b)
    assert m["sarms"] == {"x": 1} and m["f7"] == {"y": 2} and m["audit_sarms"] == {"n": 1} and m["audit_f7"] == {"n": 2}
    with pytest.raises(ValueError):
        L.merge({"sarms": {}}, b)


def test_environment_hash_is_the_sha256_of_the_listed_packages():
    rec, text = L.environment("t")
    assert rec["packages_sha256"] == hashlib.sha256(text.encode()).hexdigest()
    assert rec["n_packages"] == len(text.strip().split("\n"))
    assert rec["python"] and "numpy" in rec
