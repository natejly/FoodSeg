"""Tests of pipeline/tools/bench_best_arm_s.py (section 2.4: population 4 of amendment A1 with the pipeline's masks and with the true masks) and of pipeline/tools/bench_best_arm_g.py (sections 5 and 6).
The live runs use a small B (the point values do not depend on B; the intervals are not compared); the identity checks run as tests, one per check; second routes use plain numpy on the committed rows."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import bench_best_arm as BB
from tools import bench_best_arm_g as BG
from tools import bench_best_arm_s as BS

OUT = BB.OUT
S_IDS = ["s.items_frozen1", "s.roles_frozen1", "s.items_base", "s.roles_base", "s.declared_counts", "s.r0_median_as_documented", "s.r0_interval_as_documented", "s.true_rows", "s.true_round1", "s.true_arms",
         "s.true_cap_footprint"]
G_IDS = [c["id"] for c in json.loads((OUT / "identity_g.json").read_text())["checks"]]
CELLS = (("T0", "ip"), ("T0", "v3b"), ("T2", "ip"), ("T2", "v3b"))


def quiet(*a, **k):
    return None


def _json(p):
    return json.loads(Path(p).read_text())


@pytest.fixture(scope="module")
def stub_git():
    """The bookkeeping of commits (`source_record`, `git`) is real in the working tree and stubbed where no git work tree exists (the defect harness runs a copy of pipeline/ in a temporary directory)."""
    mp = pytest.MonkeyPatch()
    if not (BB.REPO / ".git").exists():
        mp.setattr(BB, "source_record", lambda rel: {"path": rel, "sha256": BB.sha256_file(BB.REPO / rel), "commit": "n/a", "clean": True})
        mp.setattr(BB, "git", lambda *a, **k: "n/a")
    yield
    mp.undo()


@pytest.fixture(scope="module")
def s_run(tmp_path_factory, stub_git):
    out = tmp_path_factory.mktemp("s_run")
    blocks = BS.run("pop4", 200, out, None, log=quiet)
    return out, blocks


@pytest.fixture(scope="module")
def g_run(tmp_path_factory, stub_git):
    out = tmp_path_factory.mktemp("g_run")
    BG.run(200, out, None, log=quiet)
    return out


# ------------------------------------------------------------------------------------------------------------ population 4 (s)
def test_s_identity_check_ids_are_the_declared_ones(s_run):
    checks = _json(s_run[0] / "identity_s.json")["checks"]
    assert [c["id"] for c in checks] == S_IDS


@pytest.mark.parametrize("cid", S_IDS)
def test_identity_check_s(s_run, cid):
    c = {c["id"]: c for c in _json(s_run[0] / "identity_s.json")["checks"]}[cid]
    assert c["ok"], c


def test_s_true_masks_second_route_plain_numpy(s_run):
    d = pd.read_csv(BB.REPO / BS.TRUE_SRC, low_memory=False, dtype={"scene": str})
    tabs = (pd.read_csv(s_run[0] / "s_true_headline.csv"), pd.read_csv(OUT / "s_true_headline.csv"))
    for cap, sen in CELLS:
        g = d[(d["masks"] == "gt") & (d["rung"] == "B") & (d["knob"] == "stock") & (d["capture"] == cap) & (d["sensor"] == sen) & (d["split"] == "DEV")]
        g = g[g["scored"].astype(bool) & (g["n_gt"] == 1) & np.isfinite(g["v_stock"].astype(float)) & (g["true_vol_ml"].astype(float) > 0)]
        vs, vt = g["v_stock"].to_numpy(float), g["true_vol_ml"].to_numpy(float)
        vc = np.where(np.isfinite(g["v_carve"].to_numpy(float)), g["v_carve"].to_numpy(float), vs)
        vp = np.where(np.isfinite(g["v_plane"].to_numpy(float)), g["v_plane"].to_numpy(float), vs)
        c1 = np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0)))
        for arm, v in {"R0": vs, "C2": vp, "C1": c1, "T2_C1": c1}.items():     # no name of these items is in the class of the cap
            ape = 100.0 * np.abs(v - vt) / vt
            for tab in tabs:
                r = tab[(tab["capture"] == cap) & (tab["sensor"] == sen) & (tab["arm"] == arm) & (tab["cluster"] == "scene")].iloc[0]
                assert r["items"] == len(g) == 46 and r["scenes"] == 46
                assert r["median"] == pytest.approx(np.median(ape), abs=1e-9) and r["mean"] == pytest.approx(ape.mean(), abs=1e-9) and r["le10"] == pytest.approx((ape <= 10.0).mean(), abs=1e-12)


def test_s_expectation_g_is_the_committed_score(s_run):
    r = pd.read_csv(BB.REPO / BS.SCORES_SRC)
    r = r[(r["masks"] == "gt") & (r["context"] == "T0") & (r["pop"] == "all")]
    fresh = pd.read_csv(s_run[0] / "s_true_headline.csv")
    for arm, cfg in (("R0", "stock|stock"), ("C2", "plane|stock"), ("C1", "blend|w0.75")):
        score = r[r["config"] == cfg]["insample_score"].iloc[0]
        got = max(fresh[(fresh["capture"] == "T0") & (fresh["sensor"] == s) & (fresh["arm"] == arm) & (fresh["cluster"] == "scene")]["median"].iloc[0] for s in ("ip", "v3b"))
        assert got == pytest.approx(score, abs=1e-9)
    exps = {e["id"]: e for e in _json(s_run[0] / "bench_s_pop4.json")["expectations"]}
    assert exps["g"]["held"] is True and exps["g"]["verdict"].startswith("held")


def test_s_verdicts_h_failed_on_its_second_half_and_i_held(s_run):
    exps = {e["id"]: e for e in _json(s_run[0] / "bench_s_pop4.json")["expectations"]}
    v = exps["h"]["verdict"]
    assert exps["h"]["held"] is False and v.startswith("FAILED. Second half")
    assert "): FAILED: the blend's median is 10.79 %, ABOVE the declared range of 7 to 10 %" in v and "the condition 'between 7 and 10 %' fails" in v
    assert exps["i"]["held"] is True and exps["i"]["verdict"].startswith("held for the pipeline's masks")


def test_s_cluster_counts_and_parts(s_run):
    b = _json(s_run[0] / "bench_s_pop4.json")
    for cap, sen in CELLS:
        a = b["true_masks"][f"{cap}_{sen}"]["arms"]
        assert a["scene"]["R0"]["plates"] == 46 and a["category"]["R0"]["plates"] == 21
    t = b["tables"]
    for tag in ("frozen1", "base"):
        assert (t[tag]["all"]["scenes"], t[tag]["in46"]["scenes"], t[tag]["out5"]["scenes"]) == (51, 46, 5)
        assert t[tag]["all"]["arms"]["category"]["R0"]["plates"] == 22 and t[tag]["in46"]["arms"]["category"]["R0"]["plates"] == 21


def test_s_pipeline_mask_point_values_equal_the_committed_run(s_run):
    fresh, old = pd.read_csv(s_run[0] / "s_headline.csv"), pd.read_csv(OUT / "s_headline.csv")
    assert len(fresh) == len(old) == 48
    for c in ("capture", "part", "cluster", "arm", "scenes", "items", "cap_changes_items"):
        assert fresh[c].tolist() == old[c].tolist(), c
    for c in ("median", "mean", "le10", "p90"):
        assert np.allclose(fresh[c].to_numpy(float), old[c].to_numpy(float), atol=1e-9), c
    pub = pd.read_csv(BB.REPO / "results/mf3d/arms/rows_items.csv", low_memory=False)
    for tag, arm in (("frozen1", "FROZEN1"), ("base", "BASE")):                         # R0 from the benchmark's published rows alone
        ape = pub[pub["arm"] == arm]["ape"].to_numpy(float)
        r = fresh[(fresh["capture"] == tag) & (fresh["part"] == "all") & (fresh["cluster"] == "scene") & (fresh["arm"] == "R0")].iloc[0]
        assert r["median"] == pytest.approx(np.median(ape), abs=1e-9) and r["le10"] == pytest.approx((ape <= 10.0).mean(), abs=1e-12)


def _fake(c1_low, true_c1_t2, cap_n=0, v3b_t2=None):
    def part(c1, r0=12.61, n=0, scenes=51):
        return {"arms": {"scene": {"C1": {"median": c1}, "R0": {"median": r0}}}, "cap_changes_items": n, "scenes": scenes, "categories": 22}

    def tarm(c1, r0, c2):
        return {"arms": {"scene": {"R0": {"median": r0}, "C2": {"median": c2}, "C1": {"median": c1}}}, "cap_changes_items": 0}
    res = {"frozen1": {"all": part(c1_low, n=cap_n), "in46": part(c1_low - 0.4, scenes=46)}, "base": {"all": part(7.8), "in46": part(7.5, scenes=46)}}
    tr = {("T0", "ip"): tarm(7.0, 16.09, 7.67), ("T0", "v3b"): tarm(6.0, 12.3, 5.8), ("T2", "ip"): tarm(true_c1_t2, 9.4, 7.7), ("T2", "v3b"): tarm(true_c1_t2 if v3b_t2 is None else v3b_t2, 13.2, 6.8)}
    return res, tr, {"R0": {"score": 16.09}, "C2": {"score": 7.67}, "C1": {"score": 7.0}}


def test_s_expectations_by_hand_held_and_failed():
    e = {x["id"]: x for x in BS.expectations_s(*_fake(9.0, 8.0))}
    assert e["g"]["held"] and e["h"]["held"] is True and e["h"]["verdict"].startswith("held. Second half") and e["i"]["held"]
    e = {x["id"]: x for x in BS.expectations_s(*_fake(10.79, 8.0))}
    assert e["h"]["held"] is False and "ABOVE the declared range" in e["h"]["verdict"] and "'below R0' holds" in e["h"]["verdict"]
    e = {x["id"]: x for x in BS.expectations_s(*_fake(6.5, 6.0))}
    assert e["h"]["held"] is False and "BELOW the declared range" in e["h"]["verdict"]
    r, t, c = _fake(9.0, 8.0)
    c["C1"]["score"] = 7.2
    assert BS.expectations_s(r, t, c)[0]["held"] is False
    assert BS.expectations_s(*_fake(9.0, 8.0, cap_n=3))[2]["held"] is False
    v = {x["id"]: x for x in BS.expectations_s(*_fake(9.0, 5.0, v3b_t2=9.0))}["h"]
    assert v["held"] is False and "readings disagree: held on (" not in v["verdict"] and "readings disagree" in v["verdict"] and v["verdict"].startswith("FAILED. Second half")
    w = {x["id"]: x for x in BS.expectations_s(*_fake(9.0, 5.0))}["h"]
    assert w["held"] is False and "FAILED on every reading" in w["verdict"]


def test_s_fact_sentence_and_interval_note_by_hand():
    res, _, _ = _fake(10.79, 7.35)
    s = BS.fact_sentence(res)
    assert "median error is 7.8 % and at the low-ring capture 10.8 % on the same 51 scenes" in s and "was picked on 46 of them" in s and "amendment A7 item 2" in s
    r = {"frozen1": {"all": {"arms": {"scene": {"R0": {"median": 12.61, "lo": 8.355, "hi": 14.639}}, "category": {"R0": {"median": 12.61, "lo": 8.107, "hi": 14.874}}}}}}
    n = BS.interval_note(r, {"line": 242, "doc_median": "12.6", "doc_lo": "8.1", "doc_hi": "14.9"})
    assert "12.6 [8.4, 14.6] with scenes as clusters" in n and "12.6 [8.1, 14.9] with food categories as clusters" in n and "prints 12.6 [8.1, 14.9]" in n
    assert "[8.1, 14.6] (the lower end of the category-clustered interval" in n and "no difference to explain" in n


def test_s_prose_numbers_are_the_headline_means_at_one_decimal(s_run):
    h = pd.read_csv(OUT / "headline.csv")
    f = pd.read_csv(s_run[0] / "prose_numbers.csv")
    for label, arm in (("C1", "C1"), ("T2(C1)", "T2_C1"), ("R0", "R0")):
        m = h[(h["population"] == "P1_ip_all") & (h["arm"] == arm)]["mean"].iloc[0]
        md = h[(h["population"] == "P1_ip_all") & (h["arm"] == arm)]["median"].iloc[0]
        assert f[f["label"] == label]["full_mean"].iloc[0] == pytest.approx(m, rel=1e-12) and f[f["label"] == label]["full_median"].iloc[0] == pytest.approx(md, rel=1e-12)
    assert (s_run[0] / "prose_numbers.csv").read_text() == (OUT / "prose_numbers.csv").read_text()
    lines = (OUT / "prose_numbers.csv").read_text().splitlines()[1:]
    assert [x.split(",")[3] for x in lines] == ["34.1", "27.2", "36.9"] and [x.split(",")[4] for x in lines] == ["15.7", "15.1", "19.6"]


def test_s_the_document_is_written_only_at_the_full_B(tmp_path, stub_git):
    doc = tmp_path / "d.md"
    doc.write_text("x")
    with pytest.raises(BB.BenchError, match="written only from a run with B"):
        BS.run("pop4", 200, tmp_path / "o", doc, log=quiet)


def test_s_ensure_before_inserts_once_and_needs_the_anchor():
    t = BS.ensure_before("a\n## 3. Per plate\nb\n", "## 3. Per plate", "### 2.4 X", "bench_x", "intro")
    assert t.index("<!-- block: bench_x -->") < t.index("## 3. Per plate") and BS.ensure_before(t, "## 3. Per plate", "### 2.4 X", "bench_x", "intro") == t
    with pytest.raises(ValueError):
        BS.ensure_before("no anchor here", "## 3. Per plate", "### 2.4 X", "bench_x", "intro")


# ------------------------------------------------------------------------------------------------------------ sections 5 and 6 (g)
def test_g_identity_check_ids_are_the_committed_ones(g_run):
    assert [c["id"] for c in _json(g_run / "identity_g.json")["checks"]] == G_IDS and len(G_IDS) >= 8


@pytest.mark.parametrize("cid", G_IDS)
def test_identity_check_g(g_run, cid):
    c = {c["id"]: c for c in _json(g_run / "identity_g.json")["checks"]}[cid]
    assert c["ok"], c


def test_g_point_values_counts_and_clusters_equal_the_committed_run(g_run):
    fresh, old = pd.read_csv(g_run / "g_headline.csv"), pd.read_csv(OUT / "g_headline.csv")
    assert fresh["population"].tolist() == old["population"].tolist() and fresh["arm"].tolist() == old["arm"].tolist()
    for c in ("plates", "items", "found", "missed", "affected_by_cap"):
        assert fresh[c].tolist() == old[c].tolist(), c
    for c in ("median", "mean", "le10", "le20", "p90"):
        assert np.allclose(fresh[c].to_numpy(float), old[c].to_numpy(float), atol=1e-9), c
    a = fresh[(fresh["population"] == "G_A_ip") & (fresh["arm"] == "R0")].iloc[0]
    assert (a["plates"], a["items"]) == (285, 1208) and fresh[fresh["arm"] == "T2_C1"]["affected_by_cap"].max() > 0
    assert _json(g_run / "bench_g.json")["no_rows"] == []


def test_g_validation_cell_second_route_from_the_stage_1_rows(g_run):
    d = pd.read_csv(BB.REPO / "results/fullplates/stage3/rows_slim3.csv.gz", low_memory=False)
    d = d[d["celltag"] == "C_T2_ip"]
    vt, vs, vc, vp = (d[c].to_numpy(float) for c in ("true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane"))
    arms = {"R0": vs, "C2": vp, "C1": np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0)))}
    fresh = pd.read_csv(g_run / "g_headline.csv")
    for arm in ("R0", "C1"):
        ape = 100.0 * np.abs(arms[arm] - vt) / vt
        r = fresh[(fresh["population"] == "G_C_val") & (fresh["arm"] == arm)].iloc[0]
        assert r["items"] == len(d) and r["median"] == pytest.approx(np.median(ape), abs=1e-9) and r["mean"] == pytest.approx(ape.mean(), abs=1e-9)


def test_g_plate_frame_by_hand():
    f = pd.DataFrame({"scene": ["a", "a", "b"], "vt": [10.0, 20.0, 40.0]})
    outs = {"R0": np.array([12.0, 18.0, 30.0]), "C1": np.array([10.0, 20.0, 44.0]), "T2_C1": np.array([10.0, 20.0, 44.0])}
    pf = BG.plate_frame_g(f, outs).set_index("scene")
    assert pf.loc["a", "vt_sum"] == 30 and pf.loc["a", "R0_v"] == 30 and pf.loc["a", "R0_ape"] == 0
    assert pf.loc["b", "R0_ape"] == pytest.approx(25.0) and pf.loc["b", "R0_signed"] == pytest.approx(-25.0) and pf.loc["b", "C1_signed"] == pytest.approx(10.0) and pf.loc["b", "C1_ape"] == pytest.approx(10.0)


def test_g_ensure_block_needs_the_placeholder_right_after_the_heading():
    t = BG.ensure_block("## 5. X\n\nNot yet written in this version.\n", "## 5. X", "bench_x", "intro")
    assert "<!-- block: bench_x -->" in t and "Not yet written" not in t and BG.ensure_block(t, "## 5. X", "bench_x", "intro") == t
    with pytest.raises(BB.BenchError):
        BG.ensure_block("## 5. X\n" + "text " * 40 + "\nNot yet written in this version.\n", "## 5. X", "bench_y", "intro")


def test_g_formatting_helpers():
    assert BG.fmt(float("nan")) == "nan" and BG.fmt(None) == "nan" and BG.fmt(1.25, 2) == "1.25"
    assert BG.iv(1.234, 0.5, 2.0) == "1.2 [0.5, 2.0]" and BG.who({"kind": "G", "label": "x"}) == "true masks: x" and BG.who({"kind": "K", "label": "x"}) == "chain's masks: x"
