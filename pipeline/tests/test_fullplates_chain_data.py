"""Data tests of docs/FULL_PLATES_CHAIN.md (stage 2): the committed files of results/fullplates/stage2/ re-derived with plain numpy / pandas (not with the functions of eval.fullplates_chain, except the
block helpers), the number check of the document, and the order of the commits.  A test skips while the file it reads does not exist yet (the HOLD tests until the HOLD stage has run).
The unit tests of the module (hand-made numbers, mutation check) are in test_fullplates_chain.py.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import fullplates_chain as CH  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/stage2"
DOC = REPO / "docs/FULL_PLATES_CHAIN.md"
ROOTS = {"val": ("results/fullplates/stage2/tv_rows_val.csv", "results/frozen/val", "C_T2_ip"),
         "main": ("results/fullplates/stage2/tv_rows_s1_main.csv", "results/confirm/main", "A_T2_ip"),
         "v3b_nom": ("results/fullplates/stage2/tv_rows_s1_v3b.csv", "results/confirm/v3b_nom", "A_T2_v3b")}
ARMS = ("R0", "CV", "C2", "C1", "BL25", "BL50")


def need(*names):
    miss = [n for n in names if not (OUT / n).exists()]
    if miss:
        pytest.skip(f"not produced yet: {miss}")


def rows_plain() -> pd.DataFrame:
    need("rows_chain.csv.gz")
    return pd.read_csv(OUT / "rows_chain.csv.gz", low_memory=False, float_precision="round_trip", dtype={"scene": str, "family": str, "root": str})


def nonrow_plain() -> pd.DataFrame:
    need("rows_chain_nonrow.csv.gz")
    return pd.read_csv(OUT / "rows_chain_nonrow.csv.gz", low_memory=False, float_precision="round_trip", dtype={"scene": str, "root": str})


def published(root: str):
    _, pub, _ = ROOTS[root]
    it = pd.read_csv(REPO / pub / "rows_items.csv", low_memory=False, float_precision="round_trip", dtype={"scene": str})
    sc = pd.read_csv(REPO / pub / "rows_scenes.csv", low_memory=False, float_precision="round_trip", dtype={"scene": str})
    return it[it["arm"] == "FROZEN1"].reset_index(drop=True), sc[sc["arm"] == "FROZEN1"].reset_index(drop=True)


def plain_arms(v_stock, v_carve, v_plane, found, nonrow_like: bool = False) -> dict:
    """The arms written out: R0, CV, C2 unfloored; C1 = exp(0.75 ln max(vp, 1) + 0.25 ln max(vc, 1)); a missed item has 0."""
    vs, vc, vp = (np.asarray(x, float) for x in (v_stock, v_carve, v_plane))
    f = np.ones(len(vs), bool) if nonrow_like else (np.asarray(found, float) == 1)
    out = {}
    with np.errstate(invalid="ignore"):
        blend = {"C1": 0.75, "BL25": 0.25, "BL50": 0.5}
        base = {"R0": vs, "CV": vc, "C2": vp}
        for w_name, w in blend.items():
            base[w_name] = np.exp(w * np.log(np.maximum(vp, 1.0)) + (1 - w) * np.log(np.maximum(vc, 1.0)))
    for a, v in base.items():
        x = np.zeros(len(vs))
        x[f] = v[f]
        out[a] = x
    return out


def ape(v, vg):
    return 100.0 * np.abs(np.asarray(v, float) / np.asarray(vg, float) - 1.0)


def sealed_fit(rows):
    return {r: rows[(rows["root"] == r) & (rows["hold"] == 0)].reset_index(drop=True) for r in ("main", "v3b_nom")}


# ------------------------------------------------------------------ the joined rows
def test_data_rows_chain_has_one_row_per_published_scored_item_with_the_chain_item_volumes():
    rows, non = rows_plain(), nonrow_plain()
    for root, (tv, pub, cell) in ROOTS.items():
        it, sc = published(root)
        tvd = pd.read_csv(REPO / tv, low_memory=False, float_precision="round_trip", dtype={"scene": str})
        r = rows[rows["root"] == root]
        assert len(r) == len(it) and set(zip(r["scene"], r["gid"])) == set(zip(it["scene"], it["gid"])) and int(r["found"].sum()) == int(it["found"].sum())
        m = r.merge(it[["scene", "gid", "V_g", "V_hat", "row_item"]], on=["scene", "gid"], suffixes=("", "_pub"))
        assert np.array_equal(m["V_g"].to_numpy(float), m["V_g_pub"].to_numpy(float))
        f = m[m["found"] == 1].merge(tvd, left_on=["scene", "row_item"], right_on=["scene", "chain_item_id"], suffixes=("", "_tv"))
        assert len(f) == int(m["found"].sum())
        assert np.array_equal(f["v_stock"].to_numpy(float), f["V_hat"].to_numpy(float)) and np.array_equal(f["v_stock"].to_numpy(float), f["v_stock_tv"].to_numpy(float))
        assert np.array_equal(f["v_carve"].to_numpy(float), f["v_carve_tv"].to_numpy(float))
        n = non[non["root"] == root]
        assert len(n) == len(tvd) - int(it["found"].sum()) and (n["scene"].isin(set(it["scene"]))).all()
        assert set(sc["scene"]) == set(it["scene"]) and int(sc["absorbed"].sum()) == 0 and int(sc["extras"].sum()) == len(n)
        assert not r[r["found"] == 0][["v_stock", "v_carve", "v_plane"]].notna().any().any()                    # a missed item has no chain volume


def test_data_family_unit_and_hold_flag_equal_stage_ones_rows_where_one_exists():
    rows = rows_plain()
    slim = pd.read_csv(REPO / "results/fullplates/stage1/rows_slim.csv.gz", low_memory=False, dtype={"scene": str, "family": str})
    for root, (tv, pub, cell) in ROOTS.items():
        r = rows[rows["root"] == root].merge(slim[slim["celltag"] == cell][["scene", "item_id", "family", "hold"]], left_on=["scene", "gid"], right_on=["scene", "item_id"], how="left", suffixes=("", "_s1"))
        has = r["item_id"].notna()
        assert (r.loc[has, "family"] == r.loc[has, "family_s1"]).all() and (r.loc[has, "hold"] == r.loc[has, "hold_s1"].astype(int)).all()
        assert int((~has).sum()) == {"val": 0, "main": 1, "v3b_nom": 2}[root] and (r.loc[~has, "family"] == "Edamame").all() and (r.loc[~has, "hold"] == 1).all()
        assert (r["in_slim"] == has.astype(int)).all()
    hold_names = [x.strip() for x in (REPO / "results/frozen2/hold_families.txt").read_text().splitlines() if x.strip()]
    assert len(hold_names) == 11 and (rows["hold"] == rows["family"].isin(hold_names).astype(int)).all() and rows.loc[rows["root"] == "val", "hold"].sum() == 0


def test_data_amendment_a1_rows_use_the_envelope_and_nothing_else_changes():
    rows, non = rows_plain(), nonrow_plain()
    allr = pd.concat([rows[rows["found"] == 1].assign(kind="row"), non.assign(kind="nonrow")], ignore_index=True)
    a1 = allr[allr["a1"] == 1]
    assert len(a1) == 24 and (a1["kind"] == "nonrow").all() and a1["v_plane_replay"].isna().all() and (a1["v_plane"] == a1["v_env"]).all() and (a1["v_env"] <= 0).all()
    rest = allr[allr["a1"] == 0]
    assert rest["v_plane_replay"].notna().all() and (rest["v_plane"] == rest["v_plane_replay"]).all()
    assert (allr["id_pass"] == 1).all()
    plane = a1[a1["gate_path"] == "plane"]
    carve = a1[a1["gate_path"] == "carve"]
    assert (plane["v_stock"] == plane["v_env"]).all() and (carve["v_stock"] == carve["v_carve"]).all()
    assert {r: int((a1["root"] == r).sum()) for r in ("val", "main", "v3b_nom")} == {"val": 3, "main": 11, "v3b_nom": 10}


# ------------------------------------------------------------------ the identity record
def test_data_identity_record_passed_and_equals_a_plain_recomputation_from_the_published_rows():
    need("identity2.json")
    j = json.loads((OUT / "identity2.json").read_text())
    assert j["passed"] and all(not v["left_out_scenes"] for v in j["roots"].values())
    for root in ROOTS:
        it, sc = published(root)
        v = j["roots"][root]["point2"]
        assert abs(v["published"]["median_ape"] - float(np.median(it["ape"]))) < 1e-12
        assert abs(v["published"]["median_signed"] - float(np.median(it.loc[it["found"] == 1, "signed"]))) < 1e-12
        assert abs(v["published"]["plate_total_median"] - float(np.median(sc["tot_v_ape"]))) < 1e-12
        assert v["joined"]["median_ape"] == v["published"]["median_ape"] or abs(v["joined"]["median_ape"] - v["published"]["median_ape"]) < 1e-9
    main = j["roots"]["main"]["point2"]["joined"]
    assert (round(main["median_ape"], 1), round(main["median_signed"], 1), round(main["plate_total_median"], 1)) == (19.6, 15.2, 14.1)
    assert round(j["roots"]["val"]["point2"]["joined"]["median_ape"], 1) == 9.6
    text = (REPO / "docs/CONFIRM_RESULTS.md").read_text()
    assert "19.6 [17.8, 21.8]" in text and "+15.2 [+13.0, +17.6]" in text and "14.1 [12.2, 16.1]" in text
    assert "9.6 [8.3, 10.5]" in (REPO / "results/frozen/val/summary.md").read_text()


def test_data_identity_gate_was_run_before_any_other_arm_on_committed_code():
    need("identity2.json")
    j = json.loads((OUT / "identity2.json").read_text())
    assert j["code"]["code_dirty"] is False and j["declaration_sha256"] == CH.DECL_SHA256 and j["amendment_sha256"] == CH.AMEND_SHA256
    flat = json.dumps(j["roots"])
    assert "C1" not in flat and "BL25" not in flat and "C2" not in flat


# ------------------------------------------------------------------ the scoring record re-derived
def fit_numbers(rows):
    fits = sealed_fit(rows)
    res = {}
    for r, d in fits.items():
        o = plain_arms(d["v_stock"], d["v_carve"], d["v_plane"], d["found"])
        vg = d["V_g"].to_numpy(float)
        f = d["found"].to_numpy() == 1
        res[r] = {"n": len(d), "median": {a: float(np.median(ape(o[a], vg))) for a in ARMS}, "signed": {a: float(np.median(100 * (o[a][f] / vg[f] - 1))) for a in ARMS},
                  "big": {a: float(np.median(ape(o[a][vg >= 80], vg[vg >= 80]))) for a in ARMS}, "small": {a: float(np.median(ape(o[a][vg < 10], vg[vg < 10]))) for a in ARMS}, "o": o, "vg": vg, "d": d}
    return res


def test_data_score2_json_agrees_with_a_plain_numpy_recomputation_of_the_fit_and_validation_numbers():
    need("score2.json")
    rows, non = rows_plain(), nonrow_plain()
    j = json.loads((OUT / "score2.json").read_text())
    fn = fit_numbers(rows)
    for r in ("main", "v3b_nom"):
        assert j["roots"][r]["n"] == fn[r]["n"] == 695
        for a in ARMS:
            for key in ("median", "signed", "big", "small"):
                got = j["roots"][r][{"median": "median_ape", "signed": "median_signed", "big": "big", "small": "small"}[key]][a]
                assert abs(got - fn[r][key][a]) < 1e-9, (r, a, key)
    for a in ARMS:
        assert abs(j["score"]["score"][a] - max(fn["main"]["median"][a], fn["v3b_nom"]["median"][a])) < 1e-9
        assert abs(j["score"]["table_medians"][a]["T2/ip"] - fn["main"]["median"][a]) < 1e-9 and abs(j["score"]["table_medians"][a]["T2/v3b"] - fn["v3b_nom"]["median"][a]) < 1e-9
    v = rows[rows["root"] == "val"]
    nv = non[non["root"] == "val"]
    ov = plain_arms(v["v_stock"], v["v_carve"], v["v_plane"], v["found"])
    on = plain_arms(nv["v_stock"], nv["v_carve"], nv["v_plane"], np.ones(len(nv)), nonrow_like=True)
    for a in ARMS:
        assert abs(j["val"]["stats"][a]["median_ape"] - float(np.median(ape(ov[a], v["V_g"])))) < 1e-9
        tot = pd.Series(np.concatenate([ov[a], on[a]])).groupby(np.concatenate([v["scene"].to_numpy(), nv["scene"].to_numpy()])).sum()
        vt = v.groupby("scene")["V_g"].sum().reindex(tot.index)
        assert abs(j["val"]["plate"][a]["median_ape"] - float(np.median(100 * np.abs(tot / vt - 1)))) < 1e-9, a
    vw = v[v["scene"] != CH.A1_PLATE]
    ow = plain_arms(vw["v_stock"], vw["v_carve"], vw["v_plane"], vw["found"])
    assert abs(j["val"]["without_a1_plate"]["stats"]["C1"]["median_ape"] - float(np.median(ape(ow["C1"], vw["V_g"])))) < 1e-9


def test_data_the_family_clustered_interval_of_condition_one_reproduces_with_a_plain_bootstrap():
    need("score2.json")
    rows = rows_plain()
    j = json.loads((OUT / "score2.json").read_text())
    fn = fit_numbers(rows)
    fam = sorted(set(fn["main"]["d"]["family"]) | set(fn["v3b_nom"]["d"]["family"]))
    pos = {f: i for i, f in enumerate(fam)}
    n = len(fam)
    picks = np.random.default_rng(20261204).integers(0, n, (10000, n))
    idx = {r: np.array([pos[f] for f in fn[r]["d"]["family"]]) for r in fn}
    err = {(r, a): ape(fn[r]["o"][a], fn[r]["vg"]) for r in fn for a in ("R0", "C1", "C2")}
    diff = {"C1": [], "C2": []}
    for b in range(10000):
        w = np.bincount(picks[b], minlength=n)
        sc = {a: max(np.median(np.repeat(err[(r, a)], w[idx[r]])) for r in ("main", "v3b_nom")) for a in ("R0", "C1", "C2")}
        diff["C1"].append(sc["C1"] - sc["R0"])
        diff["C2"].append(sc["C2"] - sc["R0"])
    for a in ("C1", "C2"):
        lo, hi = np.percentile(diff[a], [2.5, 97.5])
        d = j["score"]["diff"]["family"][f"{a}-R0"]
        assert abs(d["lo"] - lo) < 1e-9 and abs(d["hi"] - hi) < 1e-9, a
        assert abs(d["diff"] - (j["score"]["score"][a] - j["score"]["score"]["R0"])) < 1e-12


def test_data_decision2_json_is_the_rule_applied_to_score2_json_in_plain_python():
    need("decision2.json", "score2.json")
    s = json.loads((OUT / "score2.json").read_text())
    d = json.loads((OUT / "decision2.json").read_text())
    tol = 1e-9
    for a in ("C1", "C2"):
        hi = s["score"]["diff"]["family"][f"{a}-R0"]["hi"]
        c = [hi < 0,
             s["val"]["stats"][a]["median_ape"] - s["val"]["stats"]["R0"]["median_ape"] <= 1.0 + tol,
             all(s["roots"][r]["big"][a] - s["roots"][r]["big"]["R0"] <= 1.0 + tol for r in ("main", "v3b_nom")),
             all(abs(s["roots"][r]["median_signed"][a]) <= abs(s["roots"][r]["median_signed"]["R0"]) + tol for r in ("main", "v3b_nom")),
             s["val"]["plate"][a]["median_ape"] - s["val"]["plate"]["R0"]["median_ape"] <= 1.0 + tol]
        rule = d["rules"][a]
        assert [rule[f"cond{k}"]["pass"] for k in range(1, 6)] == c and rule["holds"] == all(c) and rule["failing"] == [k + 1 for k, x in enumerate(c) if not x]
        assert rule["sentence"] in (OUT / "TABLES_CHAIN.md").read_text()
    assert "no layer arm" in d["no_layer_arm"]
    b = {e["id"]: e["held"] for e in d["expectations"]}
    assert list(b) == list("abcde")
    for k in ("score2.json", "identity2.json", "rows_chain.csv.gz", "seeds2_family.csv", "seeds2_scene.csv", "cells2.csv", "cost2.csv"):
        assert hashlib.sha256((OUT / k).read_bytes()).hexdigest() == d["inputs_sha256"][k], k


def test_data_the_seed_files_hold_the_declared_seeds_and_their_counts_are_in_the_decision_record():
    need("decision2.json", "seeds2_family.csv", "seeds2_scene.csv")
    d = json.loads((OUT / "decision2.json").read_text())
    for cl in ("family", "scene"):
        sd = pd.read_csv(OUT / f"seeds2_{cl}.csv")
        for a in ("C1", "C2"):
            x = sd[sd["arm"] == a]
            assert x["seed"].tolist() == list(range(20270001, 20270101)) and set(x["cluster"]) == {cl}
            assert d["seeds_100"][cl][a]["upper_below_0"] == int((x["hi"] < 0).sum()) and d["seeds_100"][cl][a]["excludes_0"] == int(((x["hi"] < 0) | (x["lo"] > 0)).sum())


def test_data_no_hold_item_enters_the_scoring_tables():
    need("score2.json", "cells2.csv")
    j = json.loads((OUT / "score2.json").read_text())
    assert j["counts"]["fit_items"] == {"main": 695, "v3b_nom": 695} and j["counts"]["hold_items"] == {"main": 514, "v3b_nom": 514}
    for f in ("cells2.csv", "strata2_band.csv", "strata2_path.csv", "strata2_missed.csv"):
        t = pd.read_csv(OUT / f)
        assert set(t["unit"]) == {"FIT_main", "FIT_v3b_nom", "VAL"}, f
        assert t[(t["unit"] == "FIT_main") & (t["arm"] == "R0")]["n"].sum() == 695 and t[(t["unit"] == "VAL") & (t["arm"] == "R0")]["n"].sum() == 381, f
    ex = pd.read_csv(OUT / "extras2_val.csv")
    assert set(ex["plates"]) == {95}


def test_data_cost_table_equals_a_plain_recomputation_for_the_all_band():
    need("cost2.csv")
    rows = rows_plain()
    c = pd.read_csv(OUT / "cost2.csv")
    for root in ROOTS:
        x = rows[(rows["root"] == root) & (rows["found"] == 1) & (rows["in_slim"] == 1)]
        if root != "val":
            x = x[x["hold"] == 0]
        ch = plain_arms(x["v_stock"], x["v_carve"], x["v_plane"], x["found"])
        tm = plain_arms(x["tm_v_stock"], x["tm_v_carve"], x["tm_v_plane"], x["found"])
        for a in ("R0", "CV", "C2", "C1"):
            r = c[(c["root"] == root) & (c["band"] == "all") & (c["arm"] == a)].iloc[0]
            e_c, e_t = ape(ch[a], x["V_g"]), ape(tm[a], x["tm_true_vol_ml"])
            assert r["n"] == len(x) and abs(r["median_ape_chain"] - np.median(e_c)) < 1e-9 and abs(r["median_ape_true"] - np.median(e_t)) < 1e-9
            assert abs(r["diff_of_medians"] - (np.median(e_c) - np.median(e_t))) < 1e-9 and abs(r["median_of_paired_diffs"] - np.median(e_c - e_t)) < 1e-9


# ------------------------------------------------------------------ the HOLD stage re-derived (after it has run)
def test_data_hold_numbers_equal_a_plain_recomputation():
    need("hold2.json", "hold2_plate_totals.csv")
    rows, non = rows_plain(), nonrow_plain()
    h = json.loads((OUT / "hold2.json").read_text())
    assert h["label"] == CH.HOLD_LABEL and "no L*" in h["no_layer_arm"]
    hold_names = [x.strip() for x in (REPO / "results/frozen2/hold_families.txt").read_text().splitlines() if x.strip()]
    for r in ("main", "v3b_nom"):
        d = rows[(rows["root"] == r) & (rows["hold"] == 1)].reset_index(drop=True)
        assert set(d["family"]) <= set(hold_names) and len(d) == h["n_hold_items"][r] == 514
        o = plain_arms(d["v_stock"], d["v_carve"], d["v_plane"], d["found"])
        f = d["found"].to_numpy() == 1
        for a in ARMS:
            assert abs(h["roots"][r]["median_ape"][a] - float(np.median(ape(o[a], d["V_g"])))) < 1e-9
            assert abs(h["roots"][r]["median_signed"][a] - float(np.median(100 * (o[a][f] / d["V_g"].to_numpy()[f] - 1)))) < 1e-9
        allr = rows[rows["root"] == r]
        oa = plain_arms(allr["v_stock"], allr["v_carve"], allr["v_plane"], allr["found"])
        nr = non[non["root"] == r]
        on = plain_arms(nr["v_stock"], nr["v_carve"], nr["v_plane"], np.ones(len(nr)), nonrow_like=True)
        pt = pd.read_csv(OUT / "hold2_plate_totals.csv")
        pt = pt[pt["root"] == r].set_index("scene")
        for a in ("R0", "C2", "C1"):
            tot = pd.Series(np.concatenate([oa[a], on[a]])).groupby(np.concatenate([allr["scene"].to_numpy(), nr["scene"].to_numpy()])).sum()
            assert np.allclose(pt.loc[tot.index, f"{a}_v"].to_numpy(), tot.to_numpy(), rtol=1e-12, atol=1e-9), (r, a)
            vt = allr.groupby("scene")["V_g"].sum().reindex(tot.index)
            assert np.allclose(pt.loc[tot.index, f"{a}_ape"].to_numpy(), (100 * np.abs(tot / vt - 1)).to_numpy(), rtol=1e-9, atol=1e-9)
        assert len(pt) == 285


def test_data_hold_numbers_never_appear_before_the_decision_record_is_committed():
    need("hold2.json", "decision2.json")
    dec, hold = git_first_commit("results/fullplates/stage2/decision2.json"), git_first_commit("results/fullplates/stage2/hold2.json")
    if not (dec and hold):
        pytest.skip("the files are not committed with history in this checkout")
    assert is_ancestor(dec, hold) and dec != hold


# ------------------------------------------------------------------ the document
def git_first_commit(path: str):
    r = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=%H", "--", path], capture_output=True, text=True)
    lines = r.stdout.split()
    return lines[-1] if lines else None


def is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", a, b]).returncode == 0


def test_data_the_document_starts_with_the_declaration_and_the_amendment_byte_for_byte():
    b = DOC.read_bytes()
    assert CH.doc_prefix_ok(b)
    d = (Path("/home/nate/data/foodseg_main/fullplates/DECL_STAGE2.md"), Path("/home/nate/data/foodseg_main/fullplates/AMEND_STAGE2_A1.md"))
    if all(p.exists() for p in d):
        assert b.startswith(d[0].read_bytes() + b"\n" + d[1].read_bytes())
    first = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=%H", "--", "docs/FULL_PLATES_CHAIN.md"], capture_output=True, text=True).stdout.split()
    if first:
        blob = subprocess.run(["git", "-C", str(REPO), "show", f"{first[-1]}:docs/FULL_PLATES_CHAIN.md"], capture_output=True).stdout
        assert blob == b[:len(blob)] and len(blob) == CH.DECL_BYTES + 1 + CH.AMEND_BYTES                          # the first commit holds the two blocks alone and they have not changed since


def test_data_the_document_contains_every_generated_block_byte_for_byte():
    need("TABLES_CHAIN.md")
    doc = DOC.read_text()
    blocks = CH.parse_blocks((OUT / "TABLES_CHAIN.md").read_text())
    assert len(blocks) >= 26
    for name, b in blocks.items():
        assert b in doc, name
    assert set(CH.parse_blocks(doc)) == set(blocks)
    assert CH.paste_blocks(doc, blocks) == doc


def test_data_the_document_has_no_hand_typed_numbers_outside_the_rules_the_declaration_the_amendment_and_the_blocks():
    need("TABLES_CHAIN.md")
    doc = DOC.read_text()
    rest = doc[CH.DECL_BYTES + 1 + CH.AMEND_BYTES:]
    i, j = rest.index("\n## 1. Readings fixed before the numbers"), rest.index("\n## 2. Rows and identity gate")
    rest = rest[:i] + rest[j:]                                                                                  # section 1 states the rules (limits, not results), as the declaration does
    rest = CH.BLOCK_RE.sub("", rest)
    rest = re.sub(r"```.*?```", "", rest, flags=re.S)
    rest = re.sub(r"`[^`\n]*`", "", rest)
    text = "\n".join(line for line in rest.splitlines() if not line.startswith("#"))
    assert re.findall(r"(?<![\w.])\d+(?:[.,]\d+)+(?![\w])|(?<![\w.])\d{2,}(?![\w])", text) == []


def test_data_the_document_has_the_declared_layout_the_result_sentences_and_no_forbidden_words():
    need("decision2.json")
    doc = DOC.read_text()
    d = json.loads((OUT / "decision2.json").read_text())
    heads = ["## 0. Declaration", "## 1. Readings fixed before the numbers", "## 2. Rows and identity gate", "## 3. Results", "## 4. The cost of the masks"]
    if "## 5. " in doc:
        heads += ["## 5. HOLD families", "## 6. Reproduce (stage 2)", "## 7. Not verified / limits"]
    pos = [doc.index(h) for h in heads]
    assert pos == sorted(pos)
    tail = doc[doc.index("## 3. Results"):]
    first_lines = tail.split("\n", 8)[2:8]
    assert any("What the rule of 0.6 returned" in x or "block: rule_outcome" in x for x in first_lines)              # the first lines of the results are what the rule returned
    for a in ("C1", "C2"):
        assert d["rules"][a]["sentence"] in doc
    assert CH.LIMIT_SENTENCE in doc
    for word in ("significant", "proves", "proven"):
        assert word not in doc[doc.index("\n## 1. "):].lower()


def test_data_the_commits_follow_the_order_of_the_brief():
    paths = ["docs/FULL_PLATES_CHAIN.md", "pipeline/eval/fullplates_chain.py", "results/fullplates/stage2/rows_chain.csv.gz", "results/fullplates/stage2/identity2.json", "results/fullplates/stage2/score2.json",
             "results/fullplates/stage2/decision2.json"]
    c = [git_first_commit(p) for p in paths]
    if not all(c):
        pytest.skip("the files are not committed with history in this checkout")
    for a, b in zip(c, c[1:]):
        assert is_ancestor(a, b)
    assert len(set(c[:2])) == 2 and c[0] != c[1]                                                                 # the declaration is committed alone, before the code
    first = subprocess.run(["git", "-C", str(REPO), "show", "--stat", "--format=", c[0]], capture_output=True, text=True).stdout
    assert "FULL_PLATES_CHAIN.md" in first and first.count("|") == 1


def test_data_the_mutation_record_names_the_committed_module_and_every_mutant_was_killed():
    need("mutants_chain.json")
    j = json.loads((OUT / "mutants_chain.json").read_text())
    assert j["module_sha256"] == hashlib.sha256((REPO / "pipeline/eval/fullplates_chain.py").read_bytes()).hexdigest()
    assert j["mutants"] >= 15 and j["killed"] == j["mutants"] and j["survived"] == [] and len(j["rows"]) == j["mutants"]
