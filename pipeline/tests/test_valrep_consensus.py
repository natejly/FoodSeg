"""eval.valrep_consensus (docs/VAL_REPEAT.md section 8): the pre-declared consensus rule on SYNTHETIC rows (a six-scene world written in the layouts of results/frozen/val and of a vrs_fetch.sh root;
no cluster data, no pipeline run)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eval import frozen_score as FS  # noqa: E402
from eval import valrep_consensus as VC  # noqa: E402

# ------------------------------------------------------------------------------------------------------------------------------ the synthetic world
SCENES = ["s1", "s2", "s3", "s4", "s5", "s6"]
GIDS = [0, 1]
REP_OK = {2: ["s1", "s2", "s3", "s4", "s5"], 3: ["s1", "s2", "s3", "s4", "s6"]}            # s6 has no valid rep2, s5 no valid rep3
LISTS = {"rep2_ok": REP_OK[2], "rep3_ok": REP_OK[3], "3valid": ["s1", "s2", "s3", "s4"], "ge2valid": SCENES}
SYNTH_EXPECTED = {"3valid": (4, 8), "ge2valid": (6, 12), "rep2_ok": (5, 10), "rep3_ok": (5, 10), "all": (6, 12)}
POP = {"s1": 1, "s2": 1, "s3": 1, "s4": 0, "s5": 1, "s6": 0}                              # kcal_pop (a property of the truth: the same in every capture and arm)
CAP_GAIN = {1: 1.20, 2: 0.95, 3: 1.05}                                                    # each capture over- / under-estimates the volume by its own factor
ITEM_GAIN = {"FROZEN1": 1.0, "CAP": 0.97}
M_GAIN = 0.9                                                                              # family M (masks first) differs from the automatic order
EXTRA_KCAL = 5.0


def true_vol(s, g):
    return 100.0 + 10.0 * SCENES.index(s) + 5.0 * g


def true_mass(s, g):
    return true_vol(s, g) * 1.1


def true_kcal(s, g):
    return true_mass(s, g) * 2.0


def vhat(cap, arm, fam, s, g, miss=()):
    if (cap, s, g) in miss:
        return 0.0
    return true_vol(s, g) * CAP_GAIN[cap] * ITEM_GAIN[arm] * (M_GAIN if fam == "M" else 1.0) * (1.0 + 0.03 * g + 0.01 * SCENES.index(s))


def pmass(cap, v):
    return v * (1.0 + 0.02 * cap)


def pkcal(cap, v):
    return 1.5 * pmass(cap, v)


def scorer_items(cap, fam, scenes, miss=()):
    rows = []
    for arm in ("FROZEN1", "CAP", "BASE"):                                               # BASE: an arm the script must ignore
        for s in scenes:
            for g in GIDS:
                v = vhat(cap, arm if arm != "BASE" else "CAP", fam, s, g, miss) if arm != "BASE" else 1.0
                vg = true_vol(s, g)
                rows.append({"arm": arm, "scene": s, "gid": g, "V_g": repr(vg), "V_hat": repr(v), "ape": repr(100 * abs(v / vg - 1)), "signed": repr(100 * (v / vg - 1)), "found": int(v > 0)})
    return rows


def scorer_scenes(scenes):
    return [{"arm": a, "scene": s, "status": "ok", "failure_reason": ""} for a in ("FROZEN1", "CAP", "BASE") for s in scenes]


def collector_items(cap, fam, scenes, miss=()):
    rows = []
    for arm in VC.ARMS:
        carm = VC.collector_arm(arm, fam)
        for s in scenes:
            for g in GIDS:
                v = vhat(cap, arm, fam, s, g, miss)
                found = v > 0
                m = pmass(cap, v) if found else 0.0
                vg, tm = true_vol(s, g), true_mass(s, g)
                rows.append({"label": fam, "arm": carm, "cap": "T2", "scene": s, "role": "scored", "gid": g, "found": int(found), "kcal_pop": POP[s], "true_volume_ml": repr(vg), "true_mass_g": repr(tm),
                             "true_kcal": repr(true_kcal(s, g)), "pred_volume_ml": repr(v) if found else "", "pred_mass_g": repr(m) if found else "", "vol_ape": repr(100 * abs(v / vg - 1)),
                             "mass_ape": repr(100 * abs(m / tm - 1))})
            rows.append({"label": fam, "arm": carm, "cap": "T2", "scene": s, "role": "extra", "gid": "", "found": 1, "kcal_pop": POP[s], "pred_volume_ml": "999", "pred_mass_g": "999"})    # must be ignored
    return rows


def collector_scenes(cap, fam, scenes, miss=()):
    rows = []
    for arm in VC.ARMS:
        carm = VC.collector_arm(arm, fam)
        for s in scenes:
            tk = sum(true_kcal(s, g) for g in GIDS)
            pk = sum(pkcal(cap, vhat(cap, arm, fam, s, g, miss)) for g in GIDS) + EXTRA_KCAL
            rows.append({"label": fam, "arm": carm, "cap": "T2", "scene": s, "status": "ok", "kcal_pop": POP[s], "true_kcal": repr(tk), "pred_kcal_all": repr(pk), "tot_k_ape": repr(100 * abs(pk / tk - 1))})
    return rows


def wcsv(path: Path, rows: list[dict], cols: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = cols or (list(rows[0]) if rows else ["arm", "scene", "status", "failure_reason"])
    cols = list(dict.fromkeys(cols + [c for r in rows for c in r]))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_world(root: Path, miss=()) -> dict:
    """The six roots in the layouts of the real data; returns the arguments of VC.run."""
    root = Path(root)
    ex = root / "existing"
    wcsv(ex / "rows_items.csv", scorer_items(1, "auto", SCENES, miss))
    wcsv(ex / "rows_scenes.csv", scorer_scenes(SCENES))
    wcsv(ex / "crash_rows.csv", [], ["arm", "scene", "status", "failure_reason", "log"])
    wcsv(ex / "kcal_inputs.csv", collector_items(1, "auto", SCENES, miss) + collector_items(1, "M", SCENES, miss))             # merged: arms CAP FROZEN1 CAP_M FROZEN1_M
    wcsv(ex / "kcal_scenes.csv", collector_scenes(1, "auto", SCENES, miss) + collector_scenes(1, "M", SCENES, miss))
    wcsv(ex / "famm" / "m_rows" / "rows_items.csv", scorer_items(1, "M", SCENES, miss))
    wcsv(ex / "famm" / "m_rows" / "rows_scenes.csv", scorer_scenes(SCENES))
    wcsv(ex / "famm" / "m_rows" / "crash_rows.csv", [], ["arm", "scene", "status", "failure_reason", "log"])
    for cap in (2, 3):
        for fam, name in (("auto", f"rep{cap}"), ("M", f"rep{cap}_m")):
            r = root / name
            wcsv(r / "score_rows" / "rows_items.csv", scorer_items(cap, fam, REP_OK[cap], miss))
            wcsv(r / "score_rows" / "rows_scenes.csv", scorer_scenes(REP_OK[cap]))
            wcsv(r / "score_rows" / "crash_rows.csv", [], ["arm", "scene", "status", "failure_reason", "log"])
            wcsv(r / "kcal" / "kcal_inputs.csv", collector_items(cap, fam, REP_OK[cap], miss))
            wcsv(r / "kcal" / "kcal_scenes.csv", collector_scenes(cap, fam, REP_OK[cap], miss))
    lists = root / "lists"
    lists.mkdir(parents=True, exist_ok=True)
    for k, fn in VC.LIST_FILES.items():
        (lists / fn).write_text("\n".join(LISTS[k]) + "\n\n")
    return dict(existing=ex, rep2=root / "rep2", rep3=root / "rep3", rep2_m=root / "rep2_m", rep3_m=root / "rep3_m", lists_dir=lists)


@pytest.fixture()
def world(tmp_path):
    return write_world(tmp_path)


def load(w):
    caps, crash, inputs = VC.load_all(w["existing"], w["rep2"], w["rep3"], w["rep2_m"], w["rep3_m"])
    return caps, crash, inputs, VC.read_lists(w["lists_dir"])


# ------------------------------------------------------------------------------------------------------------------------------ the rule
def test_median_of_three_mean_of_two_and_a_miss_counts_as_zero():
    nan = np.nan
    pred = np.array([[90.0, 130.0, 100.0],            # the middle value is 100
                     [0.0, 90.0, 110.0],              # a miss is a 0, not dropped: the middle value is 90
                     [0.0, 0.0, 110.0],               # two misses: the consensus misses too
                     [100.0, 120.0, nan],             # two valid captures: their mean
                     [nan, 80.0, 100.0]])
    med = VC.consensus_values(pred, None, "median")
    assert med.tolist() == [100.0, 90.0, 0.0, 110.0, 90.0]
    assert VC.ape_of(med, 100.0).tolist() == pytest.approx([0.0, 10.0, 100.0, 10.0, 10.0])         # a consensus of 0 is the scorer's miss: APE 100
    assert VC.signed_of(med, 100.0).tolist() == pytest.approx([0.0, -10.0, -100.0, 10.0, -10.0])
    assert VC.consensus_values(pred[:3], (1, 2, 3), "mean").tolist() == pytest.approx([320 / 3, 200 / 3, 110 / 3])
    assert VC.consensus_values(pred[:3], (1, 2), "mean").tolist() == [110.0, 45.0, 0.0]
    assert VC.consensus_values(pred[:3], (1, 3), "median").tolist() == [95.0, 55.0, 55.0]        # the median of two is their mean
    with pytest.raises(ValueError):
        VC.consensus_values(pred, (1, 2, 3), "median")                                           # asking for a capture that is not valid for a unit
    with pytest.raises(ValueError):
        VC.consensus_values(np.full((1, 3), np.nan), None, "median")


def test_a_crashed_scene_contributes_zero_for_all_its_items_and_nothing_is_dropped(tmp_path):
    crash = {(2, s, g) for s in ("s1", "s2") for g in GIDS}                                       # capture 2 crashed on s1 and s2: the scorer's crash rows are all-missed rows (V_hat 0, ape 100)
    w = write_world(tmp_path, miss=crash)
    caps, _, _, lists = load(w)
    valid = VC.valid_captures(lists, SCENES)
    tabs = caps[("auto", "FROZEN1")]
    pop = VC.build_pop("vol", tabs, valid, set(lists["3valid"]))
    assert len(pop["keys"]) == 8                                                                  # the same eight items as without the crash
    cons = VC.consensus_values(pop["pred"], (1, 2, 3), "median")
    i = pop["keys"].index(("s1", 0))
    v1, v3 = vhat(1, "FROZEN1", "auto", "s1", 0), vhat(3, "FROZEN1", "auto", "s1", 0)
    assert pop["pred"][i].tolist() == [v1, 0.0, v3] and cons[i] == min(v1, v3)                    # median (v1, 0, v3) = the smaller of the two real values
    assert VC.run_checks(caps, lists, SYNTH_EXPECTED)                                             # a crashed scene is a legitimate input of the rule, not a violation


def test_lists_select_the_right_scenes_and_the_valid_captures(world):
    caps, _, _, lists = load(world)
    valid = VC.valid_captures(lists, SCENES)
    assert valid == {"s1": (1, 2, 3), "s2": (1, 2, 3), "s3": (1, 2, 3), "s4": (1, 2, 3), "s5": (1, 2), "s6": (1, 3)}
    tabs = caps[("auto", "FROZEN1")]
    p3, p2 = VC.build_pop("vol", tabs, valid, set(lists["3valid"])), VC.build_pop("vol", tabs, valid, set(lists["ge2valid"]))
    assert sorted({k[0] for k in p3["keys"]}) == ["s1", "s2", "s3", "s4"] and len(p3["keys"]) == 8 and not np.isnan(p3["pred"]).any()
    assert len(p2["keys"]) == 12 and np.isnan(p2["pred"][:, 2][[k[0] == "s5" for k in p2["keys"]]]).all() and np.isnan(p2["pred"][:, 1][[k[0] == "s6" for k in p2["keys"]]]).all()
    # the mass population is the kcal_pop plates (s4 and s6 are out), the kcal population is one unit per plate
    pm3, pk3 = VC.build_pop("mass", tabs, valid, set(lists["3valid"])), VC.build_pop("kcal", tabs, valid, set(lists["3valid"]))
    assert sorted({k[0] for k in pm3["keys"]}) == ["s1", "s2", "s3"] and len(pm3["keys"]) == 6
    assert pk3["keys"] == ["s1", "s2", "s3"]
    assert VC.build_pop("kcal", tabs, valid, set(lists["ge2valid"]))["keys"] == ["s1", "s2", "s3", "s5"]


def test_contrast_sign_and_paired_structure(world):
    caps, _, _, lists = load(world)
    valid = VC.valid_captures(lists, SCENES)
    pop = VC.build_pop("vol", caps[("auto", "FROZEN1")], valid, set(lists["3valid"]))
    a = VC.ape_of(VC.consensus_values(pop["pred"], (1, 2, 3), "median"), pop["truth"])           # the consensus (the middle capture, +5 %)
    b = VC.ape_of(pop["pred"][:, 0], pop["truth"])                                                # the existing capture alone (+20 %)
    c = VC.contrast(a, b, pop["labels"], 200)
    assert c["n"] == len(a) == len(b) == 8 and c["n_scenes"] == 4                                  # the same items in both columns
    assert c["point"] < 0 and c["hi"] < 0                                                          # negative = the consensus is better
    assert c["point"] == pytest.approx(float(np.median(a) - np.median(b)))
    assert c["n_improved"] + c["n_worse"] + c["n_tied"] == 8 and c["n_improved"] == 8 and c["improved"] == 1.0
    r = VC.contrast(b, a, pop["labels"], 200)                                                      # the roles swapped: the sign flips
    assert r["point"] == pytest.approx(-c["point"]) and r["worse"] == 1.0
    with pytest.raises(ValueError):
        VC.contrast(a[:-1], b, pop["labels"][:-1], 50)                                             # not the same units
    t = VC.contrast(a, a, pop["labels"], 100)                                                      # a consensus equal to the existing capture: every item tied, difference exactly 0
    assert t["tied"] == 1.0 and t["point"] == 0.0


def test_bootstrap_is_the_scorers_boot1_and_boot2():
    assert VC.boot1 is FS.boot1 and VC.boot2 is FS.boot2                                           # imported, not re-implemented
    rng = np.random.default_rng(3)
    labels = np.repeat([f"s{i}" for i in range(12)], 3)
    a, b = rng.gamma(2.0, 5.0, 36), rng.gamma(2.0, 6.0, 36)
    ref = FS.boot2(a, b, labels, np.median, 300)
    got = VC.contrast(a, b, labels, 300)
    assert (got["point"], got["lo"], got["hi"], got["p"], got["n"], got["n_scenes"]) == (ref["point"], ref["lo"], ref["hi"], ref["p"], ref["n"], ref["n_scenes"])
    p, lo, hi = FS.boot1(a, labels, np.median, 300)
    assert VC.summarize(a, labels, 300) == {"point": p, "lo": lo, "hi": hi}


def test_arm_name_mapping_family_m_is_not_mixed_into_the_automatic_rows():
    assert VC.collector_arm("CAP", "M") == "CAP_M" and VC.collector_arm("FROZEN1", "M") == "FROZEN1_M"
    assert VC.collector_arm("CAP", "auto") == "CAP" and VC.collector_arm("FROZEN1", "auto") == "FROZEN1"
    kin = collector_items(1, "auto", ["s1"]) + collector_items(1, "M", ["s1"])
    ksc = collector_scenes(1, "auto", ["s1"]) + collector_scenes(1, "M", ["s1"])
    items = scorer_items(1, "auto", ["s1"])
    auto = VC.parse_capture("auto", items, scorer_scenes(["s1"]), kin, ksc)
    mrows = VC.parse_capture("M", scorer_items(1, "M", ["s1"]), scorer_scenes(["s1"]), kin, ksc)
    k = ("s1", 0)
    assert auto["CAP"]["mass"][k]["pred_mass"] == pytest.approx(pmass(1, vhat(1, "CAP", "auto", "s1", 0)))
    assert mrows["CAP"]["mass"][k]["pred_mass"] == pytest.approx(pmass(1, vhat(1, "CAP", "M", "s1", 0)))      # the _M rows, not the automatic ones
    assert mrows["CAP"]["mass"][k]["pred_mass"] != auto["CAP"]["mass"][k]["pred_mass"]
    assert mrows["FROZEN1"]["plate"]["s1"]["pred"] == pytest.approx(sum(pkcal(1, vhat(1, "FROZEN1", "M", "s1", g)) for g in GIDS) + EXTRA_KCAL)
    assert set(auto) == {"FROZEN1", "CAP"}                                                         # the BASE arm and the extra rows are not read
    assert len(auto["CAP"]["mass"]) == 2 and ("s1", 0) in auto["CAP"]["vol"]


def test_the_declared_words_of_the_ten_percent_question():
    assert VC.ten_percent_reading(9.5, 9.99) == "yes"
    assert VC.ten_percent_reading(9.5, 10.0) == "below in the point estimate only"                 # the upper limit must be BELOW 10.0
    assert VC.ten_percent_reading(9.99, 12.0) == "below in the point estimate only"
    assert VC.ten_percent_reading(10.0, 10.5) == "no"                                              # exactly 10.0 is not below
    assert VC.ten_percent_reading(11.0, 12.0) == "no"


def test_between_capture_spread_is_the_sd_of_the_three_vhat_as_percent_of_the_true_volume():
    pop = {"pred": np.array([[90.0, 100.0, 110.0], [0.0, 100.0, 100.0]]), "truth": np.array([100.0, 100.0]), "found": np.array([[1, 1, 1], [0, 1, 1]])}
    s = VC.spread(pop)
    assert s["all_items"]["n"] == 2 and s["found_in_all_three"]["n"] == 1
    sd2 = np.std([0.0, 100.0, 100.0], ddof=1)
    assert s["found_in_all_three"]["sd_pct_median"] == pytest.approx(10.0) and s["found_in_all_three"]["sd_pct_rms"] == pytest.approx(10.0)
    assert s["all_items"]["sd_pct_median"] == pytest.approx((10.0 + sd2) / 2) and s["all_items"]["sd_pct_rms"] == pytest.approx(np.sqrt((100.0 + sd2 ** 2) / 2))
    assert s["found_in_all_three"]["range_pct_median"] == pytest.approx(20.0)
    # the tail block (exploratory): quantiles, counts over thresholds, the variance share of the top 5 % of items (at least one item)
    rel2 = 100.0 * sd2 / 100.0
    assert s["all_items"]["sd_pct_quantiles"]["p50"] == pytest.approx((10.0 + rel2) / 2) and s["all_items"]["sd_pct_quantiles"]["max"] == pytest.approx(rel2)
    assert s["all_items"]["n_sd_pct_over"] == {"10": 1, "20": 1, "30": 1, "50": 1} and s["found_in_all_three"]["n_sd_pct_over"] == {"10": 0, "20": 0, "30": 0, "50": 0}
    assert s["all_items"]["top5pct_variance_share"] == pytest.approx(rel2 ** 2 / (rel2 ** 2 + 100.0))
    c = VC.correlations({"pred": np.array([[90.0, 90.0, 80.0], [110.0, 110.0, 130.0], [100.0, 100.0, 100.0]]), "truth": np.full(3, 100.0)})
    assert c["1-2"]["pearson"] == pytest.approx(1.0) and c["1-3"]["pearson"] == pytest.approx(np.corrcoef([-10, 10, 0], [-20, 30, 0])[0, 1]) and c["1-2"]["n"] == 3


# ------------------------------------------------------------------------------------------------------------------------------ the checks
def test_checks_pass_on_a_consistent_world_and_catch_every_kind_of_inconsistency(world):
    caps, _, _, lists = load(world)
    names = [c["name"] for c in VC.run_checks(caps, lists, SYNTH_EXPECTED)]
    assert any("count 3valid" in n for n in names) and any("rows for exactly the scenes" in n for n in names) and any("V_g equals" in n for n in names)

    def fresh():
        c, _, _, l = load(world)
        return c, l
    c, l = fresh()
    with pytest.raises(AssertionError, match="count 3valid"):
        VC.run_checks(c, l, VC.EXPECTED_COUNTS)                                                    # the real counts (92 / 366 ...) do not hold on the synthetic world
    c, l = fresh()
    t = c[("auto", "FROZEN1")][3]                                                                  # the truth differs in one capture (made consistent inside that capture: only the cross-capture check can see it)
    r, m = t["vol"][("s2", 1)], t["mass"][("s2", 1)]
    r["V_g"] += 1.0
    r["ape"], r["signed"] = float(VC.ape_of(r["V_hat"], r["V_g"])), float(VC.signed_of(r["V_hat"], r["V_g"]))
    m["V_g"], m["vol_ape"] = r["V_g"], r["ape"]
    with pytest.raises(AssertionError, match="V_g equals"):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    c[("M", "CAP")][2]["vol"][("s1", 0)]["ape"] += 0.5                                             # the scorer's ape differs from its recomputation
    with pytest.raises(AssertionError, match="ape / signed"):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    del c[("auto", "CAP")][3]["vol"][("s6", 1)]                                                    # a row missing in a capture the scene is valid in
    with pytest.raises(AssertionError):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    c[("auto", "FROZEN1")][2]["mass"][("s1", 0)]["mass_ape"] = 50.0                                # the collector's mass APE differs from its recomputation
    with pytest.raises(AssertionError, match="mass_ape"):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    c[("auto", "FROZEN1")][3]["plate"]["s3"]["ape"] = 1.0
    with pytest.raises(AssertionError, match="tot_k_ape"):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    c[("M", "FROZEN1")][2]["plate"]["s1"]["pop"] = 0                                               # kcal_pop must be the same in every capture
    for t in (c[("M", "FROZEN1")][2],):
        for k in t["mass"]:
            if k[0] == "s1":
                t["mass"][k]["pop"] = 0
    with pytest.raises(AssertionError, match="kcal_pop"):
        VC.run_checks(c, l, SYNTH_EXPECTED)
    c, l = fresh()
    l["3valid"] = l["3valid"][:-1]                                                                 # lists that contradict each other
    with pytest.raises(AssertionError, match="3valid = rep2_ok and rep3_ok"):
        VC.run_checks(c, l, None)


# ------------------------------------------------------------------------------------------------------------------------------ end to end
def test_end_to_end_tables_match_an_independent_recomputation(world, tmp_path):
    out = tmp_path / "out"
    doc = VC.run(world["existing"], world["rep2"], world["rep3"], world["rep2_m"], world["rep3_m"], world["lists_dir"], out, B=100, expected=SYNTH_EXPECTED, log=lambda *_: None)
    for f in ("consensus.md", "consensus.json", "consensus_items.csv", "consensus_scenes.csv"):
        assert (out / f).exists()
    js = json.loads((out / "consensus.json").read_text())
    assert js["results"]["B"] == 100 and all(c["ok"] for c in js["checks"]) and js["lists"]["3valid"] == 4
    S3 = LISTS["3valid"]
    for fam in VC.FAMILIES:
        for arm in VC.ARMS:
            res = js["results"]["rows"][f"{fam}/{arm}"]
            # volume: the primary rule by hand (middle of three), the existing capture alone
            cons, one = [], []
            for s in S3:
                for g in GIDS:
                    v = sorted(vhat(c, arm, fam, s, g) for c in (1, 2, 3))
                    vg = true_vol(s, g)
                    cons.append(100 * abs(v[1] / vg - 1))
                    one.append(100 * abs(vhat(1, arm, fam, s, g) / vg - 1))
            m = res["vol"]["variants"]["med3"]
            assert m["cons"]["point"] == pytest.approx(np.median(cons)) and m["base"]["point"] == pytest.approx(np.median(one)) and m["paired"]["point"] == pytest.approx(np.median(cons) - np.median(one))
            assert m["n"] == 8 and m["n_scenes"] == 4 and m["reading"] in ("yes", "below in the point estimate only", "no")
            assert js["results"]["rows"][f"{fam}/{arm}"]["vol"]["variants"]["mean3"]["cons"]["point"] == pytest.approx(
                np.median([100 * abs(np.mean([vhat(c, arm, fam, s, g) for c in (1, 2, 3)]) / true_vol(s, g) - 1) for s in S3 for g in GIDS]))
            # mass (kcal_pop plates s1-s3) and per-plate kcal by hand
            mc = [100 * abs(sorted(pmass(c, vhat(c, arm, fam, s, g)) for c in (1, 2, 3))[1] / true_mass(s, g) - 1) for s in ("s1", "s2", "s3") for g in GIDS]
            assert res["mass"]["variants"]["med3"]["cons"]["point"] == pytest.approx(np.median(mc)) and res["mass"]["variants"]["med3"]["n"] == 6
            kc = [100 * abs(sorted(sum(pkcal(c, vhat(c, arm, fam, s, g)) for g in GIDS) + EXTRA_KCAL for c in (1, 2, 3))[1] / sum(true_kcal(s, g) for g in GIDS) - 1) for s in ("s1", "s2", "s3")]
            assert res["kcal"]["variants"]["med3"]["cons"]["point"] == pytest.approx(np.median(kc)) and res["kcal"]["variants"]["med3"]["n"] == 3
            # the 94-scene analogue: scenes with two valid captures use the mean of two
            assert res["vol"]["variants"]["ge2"]["n"] == 12 and res["vol"]["variants"]["ge2"]["n_scenes"] == 6
    # family M and the automatic order are different rows of different values
    a, b = js["results"]["rows"]["auto/FROZEN1"]["vol"]["variants"]["med3"]["cons"]["point"], js["results"]["rows"]["M/FROZEN1"]["vol"]["variants"]["med3"]["cons"]["point"]
    assert a != b
    rows = list(csv.DictReader(open(out / "consensus_items.csv")))
    assert len(rows) == 4 * 12 and set(r["family"] for r in rows) == {"auto", "M"} and set(r["arm"] for r in rows) == {"FROZEN1", "CAP"}
    r5 = next(r for r in rows if (r["family"], r["arm"], r["scene"], r["gid"]) == ("auto", "FROZEN1", "s5", "0"))
    assert r5["valid_caps"] == "1+2" and r5["V_hat_3"] == "" and float(r5["V_med"]) == pytest.approx((vhat(1, "FROZEN1", "auto", "s5", 0) + vhat(2, "FROZEN1", "auto", "s5", 0)) / 2) and r5["V_sd_pct"] == ""
    r1 = next(r for r in rows if (r["family"], r["arm"], r["scene"], r["gid"]) == ("M", "CAP", "s1", "1"))
    v = [vhat(c, "CAP", "M", "s1", 1) for c in (1, 2, 3)]
    assert float(r1["V_med"]) == sorted(v)[1] and float(r1["V_sd_pct"]) == pytest.approx(100 * np.std(v, ddof=1) / true_vol("s1", 1)) and r1["mass_pop"] == "1" and r1["M_med"] != ""
    r4 = next(r for r in rows if (r["family"], r["arm"], r["scene"], r["gid"]) == ("auto", "CAP", "s4", "0"))
    assert r4["mass_pop"] == "0" and r4["M_med"] == "" and r4["mass_ape_med"] == ""                  # s4 is not in the mass population
    srows = list(csv.DictReader(open(out / "consensus_scenes.csv")))
    assert len(srows) == 4 * 6 and next(r for r in srows if (r["family"], r["arm"], r["scene"]) == ("auto", "FROZEN1", "s4"))["kape_med"] == ""
    md = (out / "consensus.md").read_text()
    assert "The question (8.3)" in md and "Exploratory (not pre-declared)" in md and "Crash accounting" in md
    assert doc["crash_accounting"]["auto/FROZEN1/capture2"]["crash_rows"] == 0 and doc["crash_accounting"]["auto/FROZEN1/capture2"]["scenes"] == 5


def test_the_real_count_assertion_stops_the_script_before_any_table_is_written(world, tmp_path):
    out = tmp_path / "never"
    with pytest.raises(AssertionError, match="count"):
        VC.main(["--existing", str(world["existing"]), "--rep2", str(world["rep2"]), "--rep3", str(world["rep3"]), "--rep2-m", str(world["rep2_m"]), "--rep3-m", str(world["rep3_m"]),
                 "--lists", str(world["lists_dir"]), "--out", str(out), "--boot", "50"])
    assert not (out / "consensus.md").exists()
