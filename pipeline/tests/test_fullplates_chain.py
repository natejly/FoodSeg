"""eval.fullplates_chain (docs/FULL_PLATES_CHAIN.md, stage 2): the arms with the chain's masks, amendment A1, the identity gate, the join of the published rows with the chain rows, the per-plate totals over
all kept items, the five conditions of 0.6 at their limits, the separation of FIT and HOLD, the refusals, the expectations, and an end-to-end run of every stage on hand-made rows.

`test_unit_*` run on hand-made numbers only (the mutation check of results/fullplates/stage2/mutants_chain.json runs these); `test_data_*` read the committed files of results/fullplates/stage2/ and skip
while those do not exist.  `FULLPLATES_CHAIN_FILE=<path>` loads that file instead of the module (the mutation harness, pipeline/tools/fullplates_chain_mutants.py).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import fullplates_blend as FB  # noqa: E402
from eval import size_policy as SP  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402


def _load_module():
    p = os.environ.get("FULLPLATES_CHAIN_FILE")
    if p:
        spec = importlib.util.spec_from_file_location("eval.fullplates_chain", p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["eval.fullplates_chain"] = mod
        spec.loader.exec_module(mod)
        return mod
    from eval import fullplates_chain
    return fullplates_chain


CH = _load_module()
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/stage2"
HOLD_NAMES = [f"H{i}" for i in range(1, 12)]
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


# ------------------------------------------------------------------ toy inputs: the files `join` reads, in their own formats
def tv_row(scene, cid, vs, vc, vp, env, path, **kw):
    r = {"arm": "FROZEN1", "capture": "T2", "scene": scene, "chain_item_id": cid, "item_name": f"item{cid}", "v_stock": vs, "v_carve": vc, "v_plane": vp, "v_env": env, "gate_path": path, "gate_sigma_mm": 5.0,
         "gate_forced_sigma_mm": 5.0, "carve_available": True, "footprint_cm2": 20.0, "height_med_mm": 10.0, "identity_pass": True, "identity_conflict": False, "inputs_ok": True, "row_status": "ok",
         "cell_status": "ok"}
    r.update(kw)
    return r


def toy_inputs(seed: int = 0, n_scenes: int = 12) -> dict:
    """{root: (tv, items, scenes, slim)} in the formats of the chain rows, the published rows (arm FROZEN1) and stage 1's slim rows.  Per sealed root: FIT families F0..F3, HOLD families H1, H2 (every second
    plate holds a HOLD item), one missed item (main: plate 2 item 2; v3b_nom: plate 5 item 1), A1 rows among the kept items that are no row (plane path: plate 3; carve path: plate 4), extras on plates 1 mod 4."""
    rng = np.random.default_rng(seed)
    U = rng.uniform
    out = {}
    for root in CH.ROOTS:
        tv, items, scenes, slim = [], [], [], []
        base = 992200 if root == "val" else 990000
        for s in range(n_scenes):
            scene = f"s{base + s}"
            path = "plane" if s % 3 == 0 else "carve"
            kept, cid = [], 0
            for g in range(1, 4):
                hold = int(root != "val" and g == 3 and s % 2 == 0)
                fam = f"V{(s + g) % 3}" if root == "val" else (f"H{1 + s % 2}" if hold else f"F{(s + g) % 4}")
                vg = float(U(5, 120))
                missed = (root == "main" and s == 2 and g == 2) or (root == "v3b_nom" and s == 5 and g == 1)
                slim.append({"scene": scene, "item_id": g, "family": fam, "hold": hold, "true_vol_ml": vg, "geom_vol_ml": vg * U(0.7, 1.5), "dual_v_carve": vg * U(0.8, 1.6), "dual_v_plane": vg * U(0.6, 1.2)})
                if missed:
                    items.append({"arm": "FROZEN1", "scene": scene, "gid": g, "true_name": f"food{g}", "V_g": vg, "found": 0, "row_item": -1, "V_hat": 0.0, "ape": 100.0, "signed": -100.0, "family": fam})
                    continue
                cid += 1
                vc, vp = vg * U(0.8, 1.6), vg * U(0.6, 1.2)
                vs = vp if path == "plane" else vc
                kept.append(vs)
                tv.append(tv_row(scene, cid, vs, vc, vp, vp * 1.1, path))
                items.append({"arm": "FROZEN1", "scene": scene, "gid": g, "true_name": f"food{g}", "V_g": vg, "found": 1, "row_item": cid, "V_hat": vs, "ape": 100 * abs(vs / vg - 1), "signed": 100 * (vs / vg - 1),
                              "family": fam})
            if s % 4 == 1:                                                    # an extra
                cid += 1
                vp, vc = float(U(1, 5)), float(U(1, 5))
                vs = vp if path == "plane" else vc
                kept.append(vs)
                tv.append(tv_row(scene, cid, vs, vc, vp, vp * 1.1, path))
            if s == 3 or (s == 4 and root != "val"):                          # A1 extras: an empty plane volume and an envelope below 0
                cid += 1
                vc = float(U(0.5, 2))
                env = -float(U(0.1, 1))
                path_ = path
                vs = env if path_ == "plane" else vc
                kept.append(vs)
                tv.append(tv_row(scene, cid, vs, vc, np.nan, env, path_, identity_pass=(path_ != "plane"), identity_ok=(path_ != "plane"), audit_ok=(path_ != "plane")))
            vg_sum = sum(i["V_g"] for i in items if i["scene"] == scene)
            nonrow = sum(1 for r in tv if r["scene"] == scene) - sum(1 for i in items if i["scene"] == scene and i["found"] == 1)
            scenes.append({"arm": "FROZEN1", "scene": scene, "status": "ok", "n_items": len(kept), "extras": nonrow, "absorbed": 0, "tot_v_ape": 100 * abs(sum(kept) / vg_sum - 1),
                           "extra_vol_share": float(sum(v for v in kept[len(kept) - nonrow:]) / sum(kept)) if nonrow else 0.0})
        out[root] = (pd.DataFrame(tv), pd.DataFrame(items), pd.DataFrame(scenes), pd.DataFrame(slim))
    return out


def toy_join(seed: int = 0, n_scenes: int = 12):
    """(rows, nonrow, inputs): the join of the toy inputs of the three roots."""
    inp = toy_inputs(seed, n_scenes)
    rows, non = [], []
    for root, (tv, items, scenes, slim) in inp.items():
        r, n, _ = CH.join_root(root, tv, items, slim, derive=lambda m: pd.DataFrame({"family": "H1", "hold": 1}, index=m.index))
        rows.append(r)
        non.append(n)
    return pd.concat(rows, ignore_index=True), pd.concat(non, ignore_index=True), inp


def toy_ident(rows, non, inp, **kw):
    return {r: CH.identity_root(r, rows[rows["root"] == r], non[non["root"] == r], inp[r][1], inp[r][2]) for r in CH.ROOTS}


def toy_chain(tmp_path, rows, non, left=None, repo=None):
    """Writes rows_chain files and an identity record into tmp_path/out and loads the chain as the stages do (the HOLD list of the toy repo has the names H1..H11)."""
    out = Path(tmp_path) / "out"
    out.mkdir(exist_ok=True)
    CH.write_gz_csv(rows, out / "rows_chain.csv.gz")
    CH.write_gz_csv(non, out / "rows_chain_nonrow.csv.gz")
    repo = repo or toy_repo_dir(tmp_path)
    ident = {"passed": True, "left_out_scenes": left or {r: [] for r in CH.ROOTS}, "code": {}}
    (out / "identity2.json").write_text(json.dumps(ident))
    return out, ident, repo


def toy_repo_dir(tmp_path) -> Path:
    repo = Path(tmp_path) / "repo"
    (repo / "results/frozen2").mkdir(parents=True, exist_ok=True)
    (repo / "results/frozen2/hold_families.txt").write_text("\n".join(HOLD_NAMES) + "\n")
    return repo


def fit_val(rows, non, tmp_path, **kw):
    out, ident, repo = toy_chain(tmp_path, rows, non, **kw)
    return CH.load_chain(out, ident, repo), out, ident, repo


# ------------------------------------------------------------------ arms and statistics
def test_unit_arms_follow_the_declaration_and_floor_only_inside_the_blends():
    vs = np.array([10.0, 0.5, 3.0, -0.3])
    vc = np.array([12.0, 0.0, 0.4, 2.0])
    vp = np.array([8.0, -0.3, 2.0, -0.2])
    a = CH.arm_volumes(vs, vc, vp)
    assert np.array_equal(a["R0"], vs) and np.array_equal(a["CV"], vc) and np.array_equal(a["C2"], vp)       # R0, CV, C2 unfloored: negative volumes stay
    expect = np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0)))
    assert np.allclose(a["C1"], expect, rtol=1e-12, atol=0)
    assert np.allclose(a["BL25"], log_blend(vp, vc, 0.25)) and np.allclose(a["BL50"], log_blend(vp, vc, 0.5))
    assert abs(a["C1"][1] - 1.0) < 1e-12                                                                   # both terms floored at 1 mL: exp(0) = 1 mL
    assert CH.W_C1 == 0.75 and CH.W_BL25 == 0.25 and CH.W_BL50 == 0.5


def test_unit_arms_equal_stage_ones_arms_on_random_volumes():
    rng = np.random.default_rng(1)
    vs, vc, vp = rng.uniform(-1, 100, 50), rng.uniform(-1, 100, 50), rng.uniform(-1, 100, 50)
    a, b = CH.arm_volumes(vs, vc, vp), FB.arm_volumes(vs, vc, vp)
    for k in b:
        assert np.array_equal(a[k], b[k]), k


def test_unit_arms_refuse_non_finite_volumes():
    with pytest.raises(ValueError):
        CH.arm_volumes([1.0, np.nan], [1.0, 1.0], [1.0, 1.0])
    with pytest.raises(ValueError):
        CH.arm_volumes([1.0], [np.inf], [1.0])


def test_unit_a_missed_item_has_volume_zero_in_every_arm_and_ape_100():
    df = pd.DataFrame({"found": [1, 0, 1], "v_stock": [10.0, np.nan, 5.0], "v_carve": [12.0, np.nan, 6.0], "v_plane": [9.0, np.nan, 4.0]})
    o = CH.item_arms(df)
    for a in CH.ALL_ARMS:
        assert o[a][1] == 0.0
    assert np.allclose(SP.ape(o["C1"], [10.0, 20.0, 5.0])[1], 100.0) and SP.ape(o["R0"], [10.0, 20.0, 5.0])[1] == 100.0
    assert o["R0"][0] == 10.0 and o["CV"][2] == 6.0 and o["C2"][0] == 9.0
    r0 = CH.item_arms(df.assign(v_carve=np.nan, v_plane=np.nan), ("R0",))                                  # the identity gate reads v_stock only
    assert list(r0) == ["R0"] and r0["R0"].tolist() == [10.0, 0.0, 5.0]


def test_unit_stats_row_counts_missed_as_100_in_the_median_and_leaves_them_out_of_the_signed_median():
    v = np.array([10.0, 0.0, 30.0, 8.0, 0.0])
    vt = np.array([10.0, 50.0, 20.0, 10.0, 10.0])
    found = np.array([1, 0, 1, 1, 0])
    s = CH.stats_row(v, vt, found)
    assert s["n"] == 5 and s["n_found"] == 3
    assert s["median_ape"] == 100.0 or abs(s["median_ape"] - np.median([0, 100, 50, 20, 100])) < 1e-12
    assert abs(s["median_signed"] - np.median([0.0, 50.0, -20.0])) < 1e-12                                  # found items only
    assert abs(s["share_ape_le_10"] - 0.2) < 1e-12 and abs(s["mean_ape"] - 54.0) < 1e-12


def test_unit_the_score_is_the_larger_of_the_two_root_medians():
    assert CH.chain_score([12.5, 14.0]) == 14.0 and CH.chain_score([15.0, 14.0]) == 15.0


def test_unit_bands_edges_go_to_the_upper_band():
    assert list(CH.band_of([9.99, 10.0, 19.99, 20.0, 39.99, 40.0, 79.99, 80.0, 500.0])) == ["<10", "10-20", "10-20", "20-40", "20-40", "40-80", "40-80", ">=80", ">=80"]
    assert CH.BIG_ML == 80.0 and CH.SMALL_ML == 10.0


# ------------------------------------------------------------------ amendment A1 and the identity of a chain row
def test_unit_a1_applies_only_to_an_empty_plane_volume_with_an_envelope_not_above_zero():
    vp = np.array([np.nan, np.nan, np.nan, np.nan, 5.0, 5.0])
    ve = np.array([-0.3, 0.0, 0.2, np.nan, -0.3, 3.0])
    assert CH.a1_flag(vp, ve).tolist() == [True, True, False, False, False, False]                          # an envelope of exactly 0 counts; a positive or missing one does not
    used = CH.plane_used(vp, ve)
    assert used[0] == -0.3 and used[1] == 0.0 and np.isnan(used[2]) and np.isnan(used[3]) and used[4] == 5.0 and used[5] == 5.0   # a positive envelope is never put in the place of v_plane


def row_frame(**kw):
    base = {"v_stock": 1.5, "v_carve": 1.5, "v_plane": np.nan, "v_env": -0.4, "gate_path": "carve", "identity_pass": True, "identity_conflict": False, "inputs_ok": True, "row_status": "ok", "cell_status": "ok"}
    base.update(kw)
    return pd.DataFrame([base])


def test_unit_row_verdict_a1_row_on_a_plane_path_plate_needs_v_stock_equal_to_the_envelope():
    ok = CH.row_verdict(row_frame(gate_path="plane", v_stock=-0.4, v_env=-0.4, identity_pass=False))
    assert bool(ok["id_pass"][0]) and bool(ok["a1"][0]) and ok["v_plane_used"][0] == -0.4
    bad = CH.row_verdict(row_frame(gate_path="plane", v_stock=-0.5, v_env=-0.4, identity_pass=False))
    assert not bool(bad["id_pass"][0])
    near = CH.row_verdict(row_frame(gate_path="plane", v_stock=-0.4 * (1 + 5e-7), v_env=-0.4, identity_pass=False))
    far = CH.row_verdict(row_frame(gate_path="plane", v_stock=-0.4 * (1 + 5e-6), v_env=-0.4, identity_pass=False))
    assert bool(near["id_pass"][0]) and not bool(far["id_pass"][0])                                         # 1e-6 relative


def test_unit_row_verdict_a1_row_on_a_carve_path_plate_needs_v_stock_equal_to_the_carve_volume():
    assert bool(CH.row_verdict(row_frame())["id_pass"][0])
    assert not bool(CH.row_verdict(row_frame(v_stock=1.6))["id_pass"][0])
    assert not bool(CH.row_verdict(row_frame(v_stock=-0.4, v_carve=1.5))["id_pass"][0])                       # the envelope is the wrong reference on a carve-path plate
    assert not bool(CH.row_verdict(row_frame(gate_path="plane", v_stock=1.5, v_env=-0.4, identity_pass=False))["id_pass"][0])   # and v_carve is the wrong one on a plane-path plate


def test_unit_row_verdict_a1_row_other_flags_must_pass():
    for kw in ({"inputs_ok": False}, {"identity_conflict": True}, {"row_status": "error"}, {"cell_status": "error"}, {"gate_path": "none"}, {"v_carve": np.nan}):
        assert not bool(CH.row_verdict(row_frame(**kw))["id_pass"][0]), kw


def test_unit_row_verdict_an_empty_plane_volume_with_a_positive_envelope_is_not_covered():
    v = CH.row_verdict(row_frame(v_env=0.5))
    assert not bool(v["id_pass"][0]) and not bool(v["a1"][0]) and "not covered" in v["id_why"][0]
    v = CH.row_verdict(row_frame(v_env=np.nan))
    assert not bool(v["id_pass"][0])


def test_unit_row_verdict_a_row_with_a_plane_volume_follows_the_collector_flag():
    assert bool(CH.row_verdict(row_frame(v_plane=2.0, v_env=3.0, identity_pass=True))["id_pass"][0])
    assert not bool(CH.row_verdict(row_frame(v_plane=2.0, v_env=3.0, identity_pass=False))["id_pass"][0])
    v = CH.row_verdict(row_frame(v_plane=2.0, v_env=-0.4, identity_pass=True))                                # a plane volume exists: A1 does not apply, v_plane is kept
    assert not bool(v["a1"][0]) and v["v_plane_used"][0] == 2.0 and bool(v["id_pass"][0])


def test_unit_rel_equal_is_relative_and_false_for_non_finite_values():
    assert CH.rel_equal(100.0, 100.00005).item() and not CH.rel_equal(100.0, 100.001).item()
    assert CH.rel_equal(0.0, 0.0).item() and not CH.rel_equal(0.0, 1e-6).item()
    assert not CH.rel_equal(np.nan, np.nan).item() and not CH.rel_equal(np.inf, np.inf).item()


# ------------------------------------------------------------------ join
def test_unit_join_found_items_take_the_chain_row_volumes_and_missed_items_are_empty():
    rows, non, inp = toy_join()
    tv, items, scenes, slim = inp["main"]
    r = rows[rows["root"] == "main"].reset_index(drop=True)
    assert len(r) == len(items) and int(r["found"].sum()) == int(items["found"].sum())
    for _, x in r[r["found"] == 1].iterrows():
        c = tv[(tv["scene"] == x["scene"]) & (tv["chain_item_id"] == x["row_item"])].iloc[0]                  # the chain item row_item of the SAME scene
        assert x["v_stock"] == c["v_stock"] and x["v_carve"] == c["v_carve"] and x["v_env"] == c["v_env"] and (x["v_plane"] == c["v_plane"])
    miss = r[r["found"] == 0]
    assert len(miss) == 1 and miss[["v_stock", "v_carve", "v_plane", "v_env", "id_pass"]].isna().all().all() and miss["row_item"].isna().all()
    o = CH.item_arms(r)
    for a in CH.ALL_ARMS:
        assert (o[a][(r["found"] == 0).to_numpy()] == 0).all()


def test_unit_join_a_found_item_takes_the_chain_item_of_its_own_plate():
    rows, non, inp = toy_join()
    tv = inp["main"][0].copy()
    tv.loc[(tv["scene"] != "s990000") & (tv["chain_item_id"] == 1), "v_stock"] += 1000.0                       # the same chain item number on other plates must not leak in
    items, slim = inp["main"][1], inp["main"][3]
    r, _, _ = CH.join_root("main", tv, items, slim)
    x = r[(r["scene"] == "s990000") & (r["found"] == 1)]
    assert (x["v_stock"] < 500).all()


def test_unit_join_kept_chain_items_that_are_no_row_go_to_the_non_row_table_only():
    rows, non, inp = toy_join()
    tv = inp["main"][0]
    r, n = rows[rows["root"] == "main"], non[non["root"] == "main"]
    is_row = set(zip(r.loc[r["found"] == 1, "scene"], r.loc[r["found"] == 1, "row_item"].astype(int)))
    assert len(n) == len(tv) - len(is_row) and len(n) > 0
    assert all((s, int(i)) not in is_row for s, i in zip(n["scene"], n["chain_item_id"]))
    assert len(r) == 36 and int(n["a1"].sum()) == 2                                                          # three items per plate; the A1 extras of plates 3 and 4


def test_unit_join_applies_a1_to_the_chain_rows_and_keeps_the_replay_volume_elsewhere():
    rows, non, inp = toy_join()
    a1 = non[non["a1"] == 1]
    assert len(a1) == 2 + 2 + 1                                                                              # main 2, v3b_nom 2, validation 1
    assert (a1["v_plane"] == a1["v_env"]).all() and (a1["v_plane"] < 0).all() and a1["v_plane_replay"].isna().all() and (a1["id_pass"] == 1).all()
    plane = a1[a1["gate_path"] == "plane"]
    assert len(plane) == 3 and (plane["collector_identity_pass"] == 0).all()                                 # the collector's flag is False there; the gate passes them through A1
    carve = a1[a1["gate_path"] == "carve"]
    assert len(carve) == 2 and (carve["collector_identity_pass"] == 1).all()
    others = rows[rows["found"] == 1]
    assert (others["v_plane"] == others["v_plane_replay"]).all()                                             # no row with a replay plane volume is touched, a positive envelope included


def test_unit_join_gate_path_and_sigma_belong_to_the_plate_for_every_item_including_a_missed_one():
    rows, non, inp = toy_join()
    r = rows[(rows["root"] == "main") & (rows["scene"] == "s990002")]
    assert set(r["gate_path"]) == {"carve"} and set(r["gate_sigma_mm"]) == {5.0} and int((r["found"] == 0).sum()) == 1


def test_unit_join_takes_family_and_hold_from_stage_ones_rows_and_derives_the_missing_ones():
    inp = toy_inputs()
    tv, items, scenes, slim = inp["main"]
    gone = slim[(slim["scene"] == "s990000") & (slim["item_id"] == 1)].index
    asked = []

    def derive(m):
        asked.append(list(zip(m["scene"], m["gid"])))
        return pd.DataFrame({"family": "H1", "hold": 1}, index=m.index)

    r, _, f = CH.join_root("main", tv, items, slim.drop(gone), derive=derive)
    assert asked == [[("s990000", 1)]]
    x = r[(r["scene"] == "s990000") & (r["gid"] == 1)].iloc[0]
    assert x["in_slim"] == 0 and x["family"] == "H1" and x["hold"] == 1 and np.isnan(x["tm_v_stock"])
    y = r[(r["scene"] == "s990000") & (r["gid"] == 2)].iloc[0]
    assert y["in_slim"] == 1 and y["family"] == slim[(slim["scene"] == "s990000") & (slim["item_id"] == 2)]["family"].iloc[0]
    assert f["items_without_a_stage1_row"] == [{"scene": "s990000", "gid": 1, "true_name": "food1", "family": "H1", "hold": 1}]


def test_unit_join_flags_a_found_item_whose_chain_row_is_absent_and_refuses_duplicates():
    inp = toy_inputs()
    tv, items, scenes, slim = inp["main"]
    r, _, _ = CH.join_root("main", tv[~((tv["scene"] == "s990000") & (tv["chain_item_id"] == 1))], items, slim)
    x = r[(r["scene"] == "s990000") & (r["found"] == 1)]
    assert int(x["chain_row_missing"].sum()) == 1 and x["id_pass"].isna().sum() == 1
    dup = items.copy()
    dup.loc[dup.index[1], "row_item"] = dup.loc[dup.index[0], "row_item"]
    dup.loc[dup.index[1], "scene"] = dup.loc[dup.index[0], "scene"]
    with pytest.raises(ValueError):
        CH.join_root("main", tv, dup, slim)


def test_unit_join_refuses_a_plate_with_chain_items_on_two_gate_paths():
    inp = toy_inputs()
    tv, items, scenes, slim = inp["main"]
    tv = tv.copy()
    tv.loc[tv.index[0], "gate_path"] = "plane" if tv.loc[tv.index[0], "gate_path"] == "carve" else "carve"
    with pytest.raises(ValueError):
        CH.join_root("main", tv, items, slim)


def test_unit_join_refuses_a_plate_whose_chain_items_carry_different_gate_sigmas():
    inp = toy_inputs()
    tv, items, scenes, slim = inp["main"]
    tv = tv.copy()
    tv.loc[tv.index[0], "gate_sigma_mm"] = 9.0
    with pytest.raises(ValueError):
        CH.join_root("main", tv, items, slim)


def test_unit_the_chain_rows_reader_refuses_duplicate_keys_and_a_missing_column(tmp_path):
    tv = inp_tv = toy_inputs()["main"][0]
    p = tmp_path / "tv.csv"
    pd.concat([tv, tv.iloc[:1]]).to_csv(p, index=False)
    with pytest.raises(ValueError):
        CH.read_chain_rows(p, "main")
    tv.drop(columns=["v_env"]).to_csv(p, index=False)
    with pytest.raises(KeyError):
        CH.read_chain_rows(p, "main")


def test_unit_the_rows_file_round_trips_through_gzip_with_empty_cells(tmp_path):
    rows, non, inp = toy_join()
    CH.write_gz_csv(rows, tmp_path / "r.csv.gz")
    back = CH.read_rows(tmp_path / "r.csv.gz")
    for c in ("V_g", "v_stock", "v_carve", "v_plane", "v_env", "tm_v_stock"):
        assert np.array_equal(back[c].to_numpy(float), rows[c].to_numpy(float), equal_nan=True), c
    assert back["family"].tolist() == rows["family"].tolist() and (back["found"] == rows["found"]).all()
    h1 = CH.write_gz_csv(rows, tmp_path / "a.csv.gz")["sha256"]
    h2 = CH.write_gz_csv(rows, tmp_path / "b.csv.gz")["sha256"]
    assert h1 == h2                                                                                          # gzip mtime 0: the file is reproducible


# ------------------------------------------------------------------ per-plate totals over ALL kept items
def test_unit_plate_totals_cover_all_kept_chain_items_and_all_scored_items():
    items = pd.DataFrame({"scene": ["a", "a", "a", "b"], "V_g": [10.0, 20.0, 30.0, 5.0], "found": [1, 0, 1, 1], "gate_path": ["carve", "carve", "carve", "plane"]})
    outs = {"R0": np.array([12.0, 0.0, 28.0, 4.0])}
    non = pd.DataFrame({"scene": ["a", "b", "b"]})
    pf = CH.plate_frame(items, outs, non, {"R0": np.array([3.0, 1.0, 0.5])}, arms=("R0",))
    a, b = pf.set_index("scene").loc["a"], pf.set_index("scene").loc["b"]
    assert a["R0_v"] == 43.0 and a["vt_sum"] == 60.0 and abs(a["R0_ape"] - 100 * abs(43 / 60 - 1)) < 1e-12        # rows 12 + 0 (missed) + 28, extra 3; the missed item's 20 mL is in the denominator
    assert b["R0_v"] == 5.5 and abs(b["R0_ape"] - 10.0) < 1e-12 and abs(b["R0_signed"] - 10.0) < 1e-12
    assert a["n_scored"] == 3 and a["n_missed"] == 1 and a["n_extras"] == 1 and b["n_extras"] == 2 and a["R0_extra_v"] == 3.0 and b["R0_extra_v"] == 1.5
    assert pf["path"].tolist() == ["carve", "plane"]


def test_unit_plate_totals_floor_the_blends_per_kept_item_before_the_sum():
    items = pd.DataFrame({"scene": ["a"], "V_g": [10.0], "found": [1], "gate_path": ["carve"]})
    outs = CH.arm_volumes([10.0], [10.0], [10.0])
    non = pd.DataFrame({"scene": ["a"], "v_stock": [-0.4], "v_carve": [0.8], "v_plane": [-0.4]})
    no = CH.nonrow_arms(non)
    pf = CH.plate_frame(items, outs, non, no)
    assert abs(pf["R0_v"][0] - 9.6) < 1e-12 and abs(pf["C2_v"][0] - 9.6) < 1e-12                               # R0 and C2 unfloored: the negative extra is subtracted
    assert abs(pf["C1_v"][0] - 11.0) < 1e-9 and abs(pf["CV_v"][0] - 10.8) < 1e-12                             # C1: the extra counts 1 mL (both terms floored); CV unfloored


def test_unit_plate_frame_refuses_a_plate_on_two_gate_paths():
    items = pd.DataFrame({"scene": ["a", "a"], "V_g": [10.0, 20.0], "found": [1, 1], "gate_path": ["carve", "plane"]})
    with pytest.raises(ValueError):
        CH.plate_frame(items, {"R0": np.array([1.0, 2.0])}, pd.DataFrame({"scene": []}), {"R0": np.zeros(0)}, arms=("R0",))


def toy_pf(n=9, seed=3):
    rng = np.random.default_rng(seed)
    pf = pd.DataFrame({"scene": [f"p{i}" for i in range(n)], "path": ["plane" if i % 3 == 0 else "carve" for i in range(n)], "n_scored": 3, "n_missed": 0, "n_extras": 1, "vt_sum": 100.0})
    for a in CH.ALL_ARMS:
        v = 100 * rng.uniform(0.6, 1.5, n)
        pf[f"{a}_v"], pf[f"{a}_ape"], pf[f"{a}_signed"], pf[f"{a}_extra_v"] = v, np.abs(v - 100), v - 100, v * 0.1
    return pf


def test_unit_plates_table_reports_the_median_with_scene_cluster_intervals_and_paired_differences():
    pf = toy_pf()
    t = CH.plates_table(pf, B=200)
    r = t[(t["group"] == "all") & (t["arm"] == "R0")].iloc[0]
    assert abs(r["median_ape"] - np.median(pf["R0_ape"])) < 1e-12 and r["n_plates"] == 9
    draws = SS.Draws(pf["scene"].to_numpy(), 200, CH.SEED_SCENE)
    ci = SS.median_ci(pf["R0_ape"].to_numpy(), draws.index(pf["scene"].to_numpy()), draws)
    assert abs(r["ape_scn_lo"] - ci["lo"]) < 1e-12 and abs(r["ape_scn_hi"] - ci["hi"]) < 1e-12
    c = t[(t["group"] == "all") & (t["arm"] == "C1")].iloc[0]
    assert abs(c["d_R0"] - (np.median(pf["C1_ape"]) - np.median(pf["R0_ape"]))) < 1e-12
    assert set(t["group"]) == {"all", "carve plates", "plane plates"} and int(t[(t["group"] == "plane plates") & (t["arm"] == "R0")]["n_plates"].iloc[0]) == 3
    same = pf.copy()
    for k in ("ape", "signed", "v", "extra_v"):
        same[f"C2_{k}"] = same[f"R0_{k}"]
    t2 = CH.plates_table(same, B=200)
    z = t2[(t2["group"] == "all") & (t2["arm"] == "C2")].iloc[0]
    assert z["d_R0"] == 0 and z["d_R0_scn_lo"] == 0 and z["d_R0_scn_hi"] == 0                                 # the same draws serve both arms


def test_unit_extras_table_shares_are_per_plate_means_and_pooled():
    pf = pd.DataFrame({"scene": ["a", "b", "c"], "n_scored": [3, 3, 2], "n_missed": [0, 1, 0], "n_extras": [1, 0, 2], "R0_v": [10.0, 20.0, -5.0], "R0_extra_v": [2.0, 0.0, -1.0]})
    e = CH.extras_table(pf, arms=("R0",)).iloc[0]
    assert e["plates"] == 3 and e["scored_items"] == 8 and e["missed_items"] == 1 and abs(e["missed_share_pct"] - 12.5) < 1e-12
    assert e["extras"] == 3 and abs(e["extras_per_plate"] - 1.0) < 1e-12 and e["plates_with_an_extra"] == 2
    assert abs(e["extra_vol_share_mean_pct"] - 100 * np.mean([0.2, 0.0])) < 1e-12 and e["plates_with_positive_total"] == 2   # a plate whose kept volume is not positive has no share
    assert abs(e["extra_vol_share_pooled_pct"] - 100 * (1.0 / 25.0)) < 1e-12


# ------------------------------------------------------------------ the rule of 0.6 at its limits
def rinp(**kw):
    base = {"cond1": {"diff": -2.0, "lo": -3.0, "hi": -1.0}, "val": {"C1": 9.0, "R0": 9.5}, "big": {"main": {"C1": 8.0, "R0": 8.5}, "v3b_nom": {"C1": 7.0, "R0": 7.5}},
            "bias": {"main": {"C1": 5.0, "R0": 6.0}, "v3b_nom": {"C1": -3.0, "R0": 4.0}}, "val_plate": {"C1": 6.0, "R0": 6.5}}
    for k, v in kw.items():
        base[k] = v
    return base


def test_unit_rule_all_five_conditions_pass():
    r = CH.evaluate_rule(rinp(), "C1")
    assert r["holds"] and r["failing"] == [] and r["sentence"] == "C1 holds with the chain's masks."
    assert abs(r["cond1"]["margin"] - 1.0) < 1e-12 and abs(r["cond2"]["margin"] - 1.5) < 1e-12 and abs(r["cond3"]["margin"] - 1.5) < 1e-12
    assert abs(r["cond4"]["margin"] - 1.0) < 1e-12 and abs(r["cond5"]["margin"] - 1.5) < 1e-12


def test_unit_rule_condition_one_needs_the_upper_end_below_zero_strictly():
    assert CH.evaluate_rule(rinp(cond1={"diff": -1.0, "lo": -2.0, "hi": -1e-12}), "C1")["cond1"]["pass"]
    assert not CH.evaluate_rule(rinp(cond1={"diff": -1.0, "lo": -2.0, "hi": 0.0}), "C1")["cond1"]["pass"]
    assert not CH.evaluate_rule(rinp(cond1={"diff": -1.0, "lo": -2.0, "hi": 0.5}), "C1")["cond1"]["pass"]
    assert CH.evaluate_rule(rinp(cond1={"diff": -9.0, "lo": -50.0, "hi": -0.1}), "C1")["cond1"]["pass"]       # the lower end does not matter


@pytest.mark.parametrize("key,mk", [("val", lambda x: {"C1": 10.0 + x, "R0": 9.0}), ("val_plate", lambda x: {"C1": 7.0 + x, "R0": 6.0})])
def test_unit_rule_conditions_two_and_five_are_inclusive_at_one_point_with_the_tolerance(key, mk):
    n = {"val": "cond2", "val_plate": "cond5"}[key]
    assert CH.evaluate_rule(rinp(**{key: mk(0.0)}), "C1")[n]["pass"]                                         # exactly 1.0 worse
    assert CH.evaluate_rule(rinp(**{key: mk(5e-10)}), "C1")[n]["pass"]                                       # inside the 1e-9 tolerance
    assert not CH.evaluate_rule(rinp(**{key: mk(2e-9)}), "C1")[n]["pass"]
    assert not CH.evaluate_rule(rinp(**{key: mk(0.5)}), "C1")[n]["pass"]
    assert CH.evaluate_rule(rinp(**{key: mk(-3.0)}), "C1")[n]["pass"]                                        # better is fine


def test_unit_rule_condition_three_is_per_root_and_inclusive():
    ok = {"main": {"C1": 9.0, "R0": 8.0}, "v3b_nom": {"C1": 7.0, "R0": 7.5}}
    assert CH.evaluate_rule(rinp(big=ok), "C1")["cond3"]["pass"]
    bad = {"main": {"C1": 9.0, "R0": 8.0}, "v3b_nom": {"C1": 8.6, "R0": 7.5}}
    r = CH.evaluate_rule(rinp(big=bad), "C1")
    assert not r["cond3"]["pass"] and r["cond3"]["main"]["pass"] and not r["cond3"]["v3b_nom"]["pass"] and r["failing"] == [3]
    assert abs(r["cond3"]["margin"] - (1.0 - 1.1)) < 1e-12                                                    # the thinner of the two roots


def test_unit_rule_condition_four_compares_absolute_signed_medians_per_root():
    r = CH.evaluate_rule(rinp(bias={"main": {"C1": -5.0, "R0": 5.0}, "v3b_nom": {"C1": 4.0, "R0": -4.0}}), "C1")
    assert r["cond4"]["pass"]                                                                                # equal absolute values pass whatever the sign
    r = CH.evaluate_rule(rinp(bias={"main": {"C1": 5.0, "R0": 6.0}, "v3b_nom": {"C1": -4.5, "R0": 4.0}}), "C1")
    assert not r["cond4"]["pass"] and r["cond4"]["main"]["pass"] and not r["cond4"]["v3b_nom"]["pass"]       # |-4.5| > |4.0| although -4.5 < 4.0
    assert CH.evaluate_rule(rinp(bias={"main": {"C1": 4.0 + 5e-10, "R0": 4.0}, "v3b_nom": {"C1": 1.0, "R0": 4.0}}), "C1")["cond4"]["pass"]
    assert not CH.evaluate_rule(rinp(bias={"main": {"C1": 4.0 + 2e-9, "R0": 4.0}, "v3b_nom": {"C1": 1.0, "R0": 4.0}}), "C1")["cond4"]["pass"]


def test_unit_rule_names_every_failing_condition_and_the_consequence():
    r = CH.evaluate_rule(rinp(cond1={"diff": 1.0, "lo": -1.0, "hi": 2.0}, val={"C1": 12.0, "R0": 9.0}), "C1")
    assert r["failing"] == [1, 2] and not r["holds"]
    assert r["sentence"] == "C1 does not hold with the chain's masks; failing: condition 1, condition 2." and "not named primary" in r["consequence"]
    assert "does not rank the arms" in CH.evaluate_rule(rinp(), "C1")["consequence"]


def test_unit_rule_is_applied_to_each_arm_separately():
    inp = rinp()
    inp["val"], inp["val_plate"] = {"C1": 9.0, "C2": 12.0, "R0": 9.5}, {"C1": 6.0, "C2": 6.0, "R0": 6.5}
    inp["big"] = {"main": {"C1": 8.0, "C2": 8.0, "R0": 8.5}, "v3b_nom": {"C1": 7.0, "C2": 7.0, "R0": 7.5}}
    inp["bias"] = {"main": {"C1": 5.0, "C2": 5.0, "R0": 6.0}, "v3b_nom": {"C1": -3.0, "C2": -3.0, "R0": 4.0}}
    assert CH.evaluate_rule(inp, "C1")["holds"] and not CH.evaluate_rule(inp, "C2")["holds"] and CH.evaluate_rule(inp, "C2")["failing"] == [2]


def test_unit_rule_inputs_read_the_family_clustered_interval_the_validation_items_and_the_found_signed_medians():
    arms = ("C1", "R0")
    core = {"score": {"diff": {"family": {"C1-R0": {"diff": -2.0, "lo": -3.0, "hi": -1.0}}, "scene": {"C1-R0": {"diff": -2.0, "lo": -9.0, "hi": 9.0}}}},
            "val": {"stats": {a: {"median_ape": v} for a, v in zip(arms, (1.0, 2.0))}, "plate": {a: {"median_ape": v} for a, v in zip(arms, (3.0, 4.0))}},
            "roots": {r: {"big": {"C1": 5.0, "R0": 6.0}, "median_signed": {"C1": 7.0, "R0": 8.0}} for r in CH.SEALED}}
    i = CH.rule_inputs(core, "C1")
    assert i["cond1"] == {"diff": -2.0, "lo": -3.0, "hi": -1.0} and i["val"] == {"C1": 1.0, "R0": 2.0} and i["val_plate"] == {"C1": 3.0, "R0": 4.0}
    assert i["big"]["main"] == {"C1": 5.0, "R0": 6.0} and i["bias"]["v3b_nom"] == {"C1": 7.0, "R0": 8.0}


# ------------------------------------------------------------------ expectations (a) to (e) of 0.8
def exp_world(**kw):
    """(ident, core, rules) for hand-made numbers; every expectation holds unless a keyword changes it."""
    ident = {"passed": True, "roots": {r: {"left_out_share": 0.0, "plates_left_out": 0, "plates": 95} for r in CH.ROOTS}}
    core = {"b": {"val": {a: {"diff": 0.4} for a in CH.ARMS}, "main": {a: {"diff": -0.5} for a in CH.ARMS}, "v3b_nom": {a: {"diff": 2.0} for a in CH.ARMS}},
            "score": {"diff": {"family": {"C1-R0": {"diff": -2.0, "lo": -3.0, "hi": -1.0}, "C2-R0": {"diff": -4.0, "lo": -6.0, "hi": -1.0}}}, "score": {"C1": 16.0, "C2": 14.0}},
            "val": {"stats": {"C1": {"median_ape": 7.5}, "C2": {"median_ape": 9.0}}}}
    ident.update(kw.get("ident", {}))
    for k, v in kw.get("core", {}).items():
        core[k] = v
    r1 = {"holds": False, "failing": [4], "cond1": {"pass": True, "margin": 1.0}, "cond2": {"pass": True, "margin": 2.5}, "cond3": {"pass": True, "margin": 3.0}, "cond4": {"pass": False, "margin": -0.5, "main": {"pass": True}, "v3b_nom": {"pass": False}},
          "cond5": {"pass": True, "margin": 2.0}}
    r2 = {"holds": True, "failing": [], "cond1": {"pass": True, "margin": 1.0}, "cond2": {"pass": True, "margin": 0.7}, "cond3": {"pass": True, "margin": 3.0}, "cond4": {"pass": True, "margin": 1.0},
          "cond5": {"pass": True, "margin": 2.0}}
    rules = {"C1": r1, "C2": r2}
    for k, v in kw.get("rules", {}).items():
        rules[k] = v
    return ident, core, rules


def run_exp(**kw):
    ident, core, rules = exp_world(**kw)
    return {e["id"]: e for e in CH.expectations(ident, core, rules, {})}


def test_unit_expectations_all_held_on_the_declared_ranges():
    e = run_exp()
    assert [k for k in "abcde" if e[k]["held"] is not True] == []
    assert e["d"]["parts"] == {"c1_fails_cond4_v3b_and_passes_1_2_3_5": True, "c2_passes_all": True, "c2_validation_margin_is_the_thinnest": True}


def test_unit_expectation_a_reads_one_percent_inclusive_and_the_gate():
    def share(x):
        return {"roots": {r: {"left_out_share": (x if r == "main" else 0.0), "plates_left_out": 0, "plates": 285} for r in CH.ROOTS}}
    assert run_exp(ident=share(0.01))["a"]["held"] and run_exp(ident=share(0.01 + 5e-10))["a"]["held"]
    assert not run_exp(ident=share(0.0100001))["a"]["held"] and not run_exp(ident={"passed": False})["a"]["held"]


def test_unit_expectation_b_is_per_root_and_per_arm_with_the_declared_limits():
    def b(root, arm, d):
        core_b = {r: {a: {"diff": v} for a, v in zip(CH.ARMS, (0.4,) * 4)} for r in CH.ROOTS}
        core_b["main"] = {a: {"diff": -0.5} for a in CH.ARMS}
        core_b["v3b_nom"] = {a: {"diff": 2.0} for a in CH.ARMS}
        core_b[root][arm] = {"diff": d}
        return run_exp(core={"b": core_b})["b"]["held"]
    assert b("main", "C2", 1.5) and b("main", "C2", -1.5) and not b("main", "C2", 1.51) and not b("main", "C2", -1.51)
    assert b("val", "R0", 1.5) and not b("val", "R0", 1.6) and not b("val", "CV", -1.6)
    assert b("v3b_nom", "C1", 1.0) and b("v3b_nom", "C1", 3.5) and not b("v3b_nom", "C1", 0.99) and not b("v3b_nom", "C1", 3.51) and not b("v3b_nom", "C1", -0.5)
    assert b("v3b_nom", "R0", 3.5 + 5e-10)                                                                   # the 1e-9 tolerance


def test_unit_expectation_c_needs_the_declared_range_and_an_interval_that_excludes_zero():
    def c(a, diff, lo, hi):
        fam = {"C1-R0": {"diff": -2.0, "lo": -3.0, "hi": -1.0}, "C2-R0": {"diff": -4.0, "lo": -6.0, "hi": -1.0}}
        fam[f"{a}-R0"] = {"diff": diff, "lo": lo, "hi": hi}
        return run_exp(core={"score": {"diff": {"family": fam}, "score": {"C1": 16.0, "C2": 14.0}}})["c"]["held"]
    assert c("C1", -3.5, -5.0, -1.0) and c("C1", -0.5, -2.0, -0.1) and not c("C1", -3.6, -5.0, -1.0) and not c("C1", -0.4, -2.0, -0.1)
    assert not c("C1", -2.0, -3.0, 0.0) and not c("C1", -2.0, -3.0, 0.5)                                       # the interval must not touch 0
    assert c("C2", -6.5, -8.0, -1.0) and c("C2", -2.5, -3.0, -1.0) and not c("C2", -6.6, -8.0, -1.0) and not c("C2", -2.4, -3.0, -1.0)
    assert c("C1", -0.5, 0.1, 0.9) is True and c("C2", -4.0, 1.0, 2.0) is True                                 # reading: 'excludes 0' = both ends on the same side of 0, as in 3.5 of CONFIRM_PREREG


def test_unit_expectation_d_has_three_parts_and_each_can_fail():
    r1 = exp_world()[2]["C1"]
    r2 = exp_world()[2]["C2"]
    assert not run_exp(rules={"C1": {**r1, "cond4": {"pass": True, "margin": 0.3, "main": {"pass": True}, "v3b_nom": {"pass": True}}}})["d"]["held"]       # C1 must fail condition 4 under lidar_v3b
    assert not run_exp(rules={"C1": {**r1, "cond2": {"pass": False, "margin": -1.0}}})["d"]["held"]                                                   # and pass 1, 2, 3, 5
    assert not run_exp(rules={"C2": {**r2, "holds": False, "failing": [3]}})["d"]["held"]                                                             # C2 passes all five
    thin = run_exp(rules={"C2": {**r2, "cond2": {"pass": True, "margin": 1.2}, "cond5": {"pass": True, "margin": 1.0}}})["d"]
    assert not thin["held"] and thin["parts"]["c2_validation_margin_is_the_thinnest"] is False                                                        # another margin of C2 is thinner
    wide = run_exp(rules={"C1": {**r1, "cond2": {"pass": True, "margin": 0.5}}})["d"]
    assert not wide["held"] and wide["parts"]["c2_validation_margin_is_the_thinnest"] is False                                                        # C1's validation margin is thinner than C2's


def test_unit_expectation_e_reads_score_and_validation_differences_inclusively():
    def e(c1, c2, v1, v2):
        return run_exp(core={"score": {"diff": exp_world()[1]["score"]["diff"], "score": {"C1": c1, "C2": c2}}, "val": {"stats": {"C1": {"median_ape": v1}, "C2": {"median_ape": v2}}}})["e"]["held"]
    assert e(15.0, 14.0, 7.0, 8.0) and e(17.5, 14.0, 7.0, 9.5) and not e(14.9, 14.0, 7.0, 8.5) and not e(17.6, 14.0, 7.0, 8.5)
    assert not e(16.0, 14.0, 7.0, 7.9) and not e(16.0, 14.0, 7.0, 9.6) and not e(14.0, 16.0, 8.0, 7.0)


def test_unit_declared_expectations_are_read_from_the_declaration_part_of_the_document():
    t = CH.declared_expectations((REPO / "docs/FULL_PLATES_CHAIN.md").read_text())
    assert sorted(t) == list("abcde") and t["a"].startswith("The identity gate passes") and t["e"].startswith("C2 is better than C1")


# ------------------------------------------------------------------ seeds, score block, core numbers
def test_unit_the_100_seeds_are_the_declared_ones():
    assert CH.SEEDS_100 == tuple(range(20270001, 20270101)) == FB.SEEDS_100 and len(CH.SEEDS_100) == 100
    assert (CH.SEED_FAMILY, CH.SEED_SCENE) == (20261204, 20261205) and CH.B_DEFAULT == 10000


def ref_score_interval(fit, outs, a, b, cluster, seed, B, tables=(("T2", "ip"), ("T2", "v3b"))):
    labels = sorted(set(fit[cluster].astype(str)))
    pos = {x: i for i, x in enumerate(labels)}
    n = len(labels)
    picks = np.random.default_rng(seed).integers(0, n, (B, n))
    li = np.array([pos[str(x)] for x in fit[cluster]])
    vt = fit["true_vol_ml"].to_numpy(float)
    d = []
    for k in range(B):
        w = np.bincount(picks[k], minlength=n)[li]
        sc = []
        for name in (a, b):
            meds = []
            for cap, sen in tables:
                m = ((fit["capture"] == cap) & (fit["sensor"] == sen)).to_numpy()
                e = 100.0 * np.abs(outs[name][m] - vt[m]) / vt[m]
                meds.append(np.median(np.repeat(e, w[m])))
            sc.append(max(meds))
        d.append(sc[0] - sc[1])
    d = np.array(d)
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def test_unit_core_numbers_use_both_sealed_roots_for_the_score_and_the_declared_draws(tmp_path):
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    core = CH.core_numbers(chain.fit, chain.val, chain.nonrow_val, B=120)
    fit, outs = chain.fit, CH.item_arms(chain.fit)
    vt = fit["true_vol_ml"].to_numpy(float)
    for a in ("R0", "C1"):
        meds = [float(np.median(SP.ape(outs[a][(fit["root"] == r).to_numpy()], vt[(fit["root"] == r).to_numpy()]))) for r in CH.SEALED]
        assert abs(core["score"]["score"][a] - max(meds)) < 1e-12                                              # the larger of the two roots
        assert abs(core["score"]["table_medians"][a]["T2/ip"] - meds[0]) < 1e-12 and abs(core["score"]["table_medians"][a]["T2/v3b"] - meds[1]) < 1e-12
    for cl, seed in (("family", CH.SEED_FAMILY), ("scene", CH.SEED_SCENE)):
        lo, hi = ref_score_interval(fit, outs, "C1", "R0", cl, seed, 120)
        d = core["score"]["diff"][cl]["C1-R0"]
        assert abs(d["lo"] - lo) < 1e-12 and abs(d["hi"] - hi) < 1e-12, cl
    assert core["score"]["seeds"] == {"family": 20261204, "scene": 20261205}
    assert "val" not in set(fit["root"])                                                                      # the validation plates are not in the score


def test_unit_core_numbers_signed_median_is_over_found_items_and_80_ml_is_in_the_upper_band(tmp_path):
    rows, non, inp = toy_join()
    rows = rows.copy()
    m = (rows["root"] == "main") & (rows["hold"] == 0)
    idx = rows[m].index[:4]
    rows.loc[idx, "V_g"] = [80.0, 79.99, 80.0, 10.0]
    for c in ("tm_true_vol_ml",):
        rows.loc[idx, c] = rows.loc[idx, "V_g"]
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    core = CH.core_numbers(chain.fit, chain.val, chain.nonrow_val, B=40)
    f = chain.fit[chain.fit["root"] == "main"].reset_index(drop=True)
    o = CH.item_arms(f)
    vt = f["true_vol_ml"].to_numpy(float)
    found = f["found"].to_numpy() == 1
    assert core["roots"]["main"]["big"]["n"] == int((vt >= 80.0).sum()) and int((vt == 80.0).sum()) >= 2
    assert abs(core["roots"]["main"]["median_signed"]["R0"] - float(np.median(SP.signed(o["R0"][found], vt[found])))) < 1e-12
    assert core["roots"]["main"]["n_missed"] == int((~found).sum()) == 1
    allsigned = float(np.median(SP.signed(o["R0"], vt)))
    assert abs(core["roots"]["main"]["median_signed"]["R0"] - allsigned) > 1e-9                               # a missed item (-100) would move it
    assert core["roots"]["main"]["small"]["n"] == int((vt < 10.0).sum())


def test_unit_core_numbers_validation_numbers_and_the_a1_plate_readout(tmp_path, monkeypatch):
    monkeypatch.setattr(CH, "A1_PLATE", "s992203")
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    core = CH.core_numbers(chain.fit, chain.val, chain.nonrow_val, B=40)
    v = chain.val
    o = CH.item_arms(v)
    assert abs(core["val"]["stats"]["C2"]["median_ape"] - float(np.median(SP.ape(o["C2"], v["true_vol_ml"])))) < 1e-12
    pf = CH.plate_frame(v, o, chain.nonrow_val, CH.nonrow_arms(chain.nonrow_val))
    assert abs(core["val"]["plate"]["R0"]["median_ape"] - float(np.median(pf["R0_ape"]))) < 1e-12 and core["val"]["plates"] == 12
    w = core["val"]["without_a1_plate"]
    assert w["scene"] == "s992203" and w["in_validation"] is True and w["plates"] == 11 and w["n_items"] == len(v) - 3
    assert abs(w["stats"]["R0"]["median_ape"] - float(np.median(SP.ape(o["R0"][(v["scene"] != "s992203").to_numpy()], v["true_vol_ml"].to_numpy()[(v["scene"] != "s992203").to_numpy()])))) < 1e-12


def test_unit_seed_readout_equals_stage_ones_for_one_arm_and_pairs_the_arms():
    rows, non, inp = toy_join()
    f = CH.prepare_frame(rows[(rows["root"].isin(CH.SEALED)) & (rows["hold"] == 0)])
    outs = CH.item_arms(f)
    seeds = (20270001, 20270002, 20270003)
    mine = CH.seed_readout(f, outs, "family", seeds, 60, arms=("C1", "C2"))
    ref = FB.seed_readout(f, outs, "family", seeds, 60, "C1", "R0")
    m1 = mine[mine["arm"] == "C1"].reset_index(drop=True)
    for c in ("seed", "diff", "lo", "hi", "upper_below_0", "excludes_0"):
        assert m1[c].tolist() == ref[c].tolist(), c
    assert set(mine["arm"]) == {"C1", "C2"} and len(mine) == 6
    cnt = CH.seed_counts(mine, "C1")
    assert cnt["n_seeds"] == 3 and cnt["upper_below_0"] == int(ref["upper_below_0"].sum())


# ------------------------------------------------------------------ the identity gate
@pytest.fixture
def no_printed(monkeypatch):
    monkeypatch.setattr(CH, "PRINTED", {})
    monkeypatch.setattr(CH, "PRINTED_EXTRA", {})


def test_unit_printed_numbers_are_compared_to_the_printed_precision():
    assert CH.printed_ok(19.5964, 19.6, 1) and CH.printed_ok(15.1941, 15.2, 1) and CH.printed_ok(14.0732, 14.1, 1) and CH.printed_ok(9.6221, 9.6, 1)
    assert CH.printed_ok(19.65, 19.6, 1) and not CH.printed_ok(19.66, 19.6, 1) and not CH.printed_ok(19.54, 19.6, 1)
    assert CH.printed_ok(29.78, 30, 0) and not CH.printed_ok(30.6, 30, 0) and not CH.printed_ok(np.nan, 1.0, 1)
    assert CH.PRINTED["main"] == {"median_ape": (19.6, 1), "median_signed": (15.2, 1), "plate_total_median": (14.1, 1)} and CH.PRINTED["val"] == {"median_ape": (9.6, 1)}


def test_unit_identity_gate_passes_on_consistent_rows_and_computes_r0_only(no_printed):
    rows, non, inp = toy_join()
    res = toy_ident(rows, non, inp)
    for r, v in res.items():
        assert v["passed"] and v["plates_left_out"] == 0 and v["point1"]["passed"] and v["point2"]["passed"] and v["point3"]["passed"], r
        assert v["point1"]["found_items"] == int((rows["root"] == r).sum() - (rows[rows["root"] == r]["found"] == 0).sum())
        assert v["informational"]["absorbed_total"] == 0 and v["informational"]["extra_vol_share_plates_equal_1e6"] == v["plates"]
        assert abs(v["point2"]["joined"]["median_ape"] - v["point2"]["published"]["median_ape"]) < 1e-9
    assert res["main"]["a1"]["rows"] == 2 and res["main"]["a1"]["plane_path"] == 1 and res["main"]["a1"]["carve_path"] == 1 and res["val"]["a1"]["plates"] == ["s992203"]
    flat = json.dumps(res, default=str)
    assert "C1" not in flat and "BL25" not in flat                                                           # no other arm is computed by the gate


def test_unit_identity_gate_leaves_out_a_plate_with_a_failing_row_and_names_the_reason(no_printed):
    rows, non, inp = toy_join(n_scenes=60)
    rows = rows.copy()
    i = rows[(rows["root"] == "main") & (rows["scene"] == "s990010") & (rows["found"] == 1)].index[0]
    rows.loc[i, "id_pass"] = 0
    v = CH.identity_root("main", rows[rows["root"] == "main"], non[non["root"] == "main"], inp["main"][1], inp["main"][2])
    assert v["left_out_scenes"] == ["s990010"] and "fails the identity flags" in v["left_out"][0]["reasons"][0] and v["plates_left_out"] == 1
    assert abs(v["left_out_share"] - 1 / 60) < 1e-12 and not v["stops_above_2_percent"] and v["passed"]       # 1 of 60 is under 2 percent
    nr = non.copy()
    j = nr[(nr["root"] == "main") & (nr["scene"] == "s990013")].index[0]                                       # a kept item that is no row also decides its plate
    nr.loc[j, "id_pass"] = 0
    v2 = CH.identity_root("main", rows[rows["root"] == "main"], nr[nr["root"] == "main"], inp["main"][1], inp["main"][2])
    assert v2["left_out_scenes"] == ["s990010", "s990013"] and v2["plates_left_out"] == 2


def test_unit_identity_gate_two_percent_is_the_stop_limit_and_it_is_strict(no_printed):
    rows, non, inp = toy_join(n_scenes=50)
    rows = rows.copy()
    r = rows[(rows["root"] == "main") & (rows["found"] == 1)]
    rows.loc[r[r["scene"] == "s990010"].index[0], "id_pass"] = 0
    v = CH.identity_root("main", rows[rows["root"] == "main"], non[non["root"] == "main"], inp["main"][1], inp["main"][2])
    assert abs(v["left_out_share"] - 0.02) < 1e-12 and not v["stops_above_2_percent"] and v["passed"]         # exactly 2 percent: not above
    rows.loc[r[r["scene"] == "s990011"].index[0], "id_pass"] = 0
    v = CH.identity_root("main", rows[rows["root"] == "main"], non[non["root"] == "main"], inp["main"][1], inp["main"][2])
    assert v["stops_above_2_percent"] and not v["passed"]
    assert CH.LEFT_OUT_STOP == 0.02 and CH.LEFT_OUT_EXPECT == 0.01


def test_unit_identity_gate_a_found_item_without_a_chain_row_and_a_plate_without_rows_are_left_out(no_printed):
    rows, non, inp = toy_join(n_scenes=60)
    rows = rows.copy()
    i = rows[(rows["root"] == "main") & (rows["scene"] == "s990010") & (rows["found"] == 1)].index[0]
    rows.loc[i, ["id_pass", "chain_row_missing"]] = [np.nan, 1]
    v = CH.identity_root("main", rows[rows["root"] == "main"], non[non["root"] == "main"], inp["main"][1], inp["main"][2])
    assert "s990010" in v["left_out_scenes"]
    r2 = rows[~((rows["root"] == "main") & (rows["scene"] == "s990020") & (rows["found"] == 1))].copy()
    r2.loc[(r2["root"] == "main") & (r2["scene"] == "s990020"), "found"] = 0
    n2 = non[~((non["root"] == "main") & (non["scene"] == "s990020"))]
    v2 = CH.identity_root("main", r2[r2["root"] == "main"], n2[n2["root"] == "main"], inp["main"][1], inp["main"][2])
    assert "s990020" in v2["left_out_scenes"] and any("no kept chain row" in x for x in v2["left_out"][-1]["reasons"])


def test_unit_identity_gate_point_one_two_and_three_fail_on_their_own_differences(no_printed):
    rows, non, inp = toy_join()
    tv, items, scenes, slim = inp["main"]
    rm, nm = rows[rows["root"] == "main"], non[non["root"] == "main"]
    base = CH.identity_root("main", rm, nm, items, scenes)
    assert base["passed"]
    it = items.copy()
    k = it[it["found"] == 1].index[0]
    it.loc[k, "V_hat"] *= 1 + 5e-6
    v = CH.identity_root("main", rm, nm, it, scenes)
    assert not v["point1"]["passed"] and not v["passed"] and v["point1"]["max_rel_diff"] > 1e-6                 # 1e-6 relative on the volume
    it = items.copy()
    it["signed"] = it["signed"] + 1e-6
    v = CH.identity_root("main", rm, nm, it, scenes)
    assert not v["point2"]["passed"] and not v["point2"]["equal_1e9"]["median_signed"] and v["point2"]["equal_1e9"]["median_ape"]
    it = items.copy()
    it["ape"] = it["ape"] + 1e-6
    v = CH.identity_root("main", rm, nm, it, scenes)
    assert not v["point2"]["equal_1e9"]["median_ape"] and not v["passed"]
    sc = scenes.copy()
    sc.loc[sc.index[3], "tot_v_ape"] *= 1 + 5e-6
    v = CH.identity_root("main", rm, nm, items, sc)
    assert not v["point3"]["passed"] and v["point3"]["n_equal"] == v["point3"]["plates"] - 1 and not v["passed"]


def test_unit_identity_gate_requires_the_printed_numbers_and_only_reports_the_extra_ones(monkeypatch):
    rows, non, inp = toy_join()
    rm, nm = rows[rows["root"] == "main"], non[non["root"] == "main"]
    j = CH.identity_root("main", rm, nm, inp["main"][1], inp["main"][2])["point2"]["joined"]
    monkeypatch.setattr(CH, "PRINTED", {"main": {"median_ape": (round(j["median_ape"], 1), 1), "median_signed": (round(j["median_signed"], 1), 1), "plate_total_median": (round(j["plate_total_median"], 1), 1)}})
    monkeypatch.setattr(CH, "PRINTED_EXTRA", {"main": {"p90_ape": (j["p90_ape"] + 5.0, 1)}})
    v = CH.identity_root("main", rm, nm, inp["main"][1], inp["main"][2])
    assert v["point2"]["passed"] and v["passed"] and [x for x in v["point2"]["printed"] if not x["equal"]][0]["required"] is False
    monkeypatch.setattr(CH, "PRINTED", {"main": {"median_ape": (round(j["median_ape"], 1) + 0.3, 1)}})
    v = CH.identity_root("main", rm, nm, inp["main"][1], inp["main"][2])
    assert not v["point2"]["passed"] and not v["passed"]


def test_unit_an_a1_row_that_is_not_covered_leaves_its_plate_out_at_the_join_level(no_printed):
    inp = toy_inputs(n_scenes=60)
    tv, items, scenes, slim = inp["main"]
    tv = tv.copy()
    k = tv[tv["v_plane"].isna()].index[0]
    tv.loc[k, "v_env"] = 0.7                                                                                   # an empty plane volume with an envelope above 0
    r, n, _ = CH.join_root("main", tv, items, slim)
    v = CH.identity_root("main", r, n, items, scenes)
    assert len(v["left_out_scenes"]) == 1 and not bool(n[(n["scene"] == tv.loc[k, "scene"]) & (n["chain_item_id"] == tv.loc[k, "chain_item_id"])]["id_pass"].iloc[0])


# ------------------------------------------------------------------ rows after the gate: left-out plates, HOLD separation, plate groups
def test_unit_the_plates_left_out_leave_every_table_of_their_root_only(tmp_path):
    rows, non, inp = toy_join()
    left = {"main": ["s990001"], "v3b_nom": [], "val": ["s992200"]}
    chain, out, ident, repo = fit_val(rows, non, tmp_path, left=left)
    assert "s990001" not in set(chain.fit.loc[chain.fit["root"] == "main", "scene"]) and "s990001" in set(chain.fit.loc[chain.fit["root"] == "v3b_nom", "scene"])
    assert "s992200" not in set(chain.val["scene"]) and "s992200" not in set(chain.nonrow_val["scene"]) and chain.summary["plates_left_out"] == {"val": 1, "main": 1, "v3b_nom": 0}


def test_unit_load_chain_drops_the_hold_items_and_keeps_only_counts(tmp_path):
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    assert chain.hold is None and chain.sealed_all is None and chain.nonrow_sealed is None
    assert (chain.fit["hold"] == 0).all() and not set(chain.fit["family"]) & set(HOLD_NAMES) and set(chain.fit["root"]) == {"main", "v3b_nom"}
    assert chain.summary["hold_items"] == {"main": int(((rows["root"] == "main") & (rows["hold"] == 1)).sum()), "v3b_nom": int(((rows["root"] == "v3b_nom") & (rows["hold"] == 1)).sum())}
    assert set(chain.nonrow_val["root"]) == {"val"}                                                              # the non-row items of the sealed plates are not here
    h = CH.load_chain(out, ident, repo, keep_hold=True)
    assert len(h.hold) == sum(chain.summary["hold_items"].values()) and set(h.hold["family"]) <= set(HOLD_NAMES)
    assert len(h.sealed_all) == len(chain.fit) + len(h.hold) and set(h.nonrow_sealed["root"]) == {"main", "v3b_nom"}


def test_unit_load_chain_refuses_a_hold_flag_that_disagrees_and_a_hold_family_in_validation(tmp_path):
    rows, non, inp = toy_join()
    bad = rows.copy()
    bad.loc[bad[(bad["root"] == "main") & (bad["hold"] == 1)].index[0], "hold"] = 0
    (tmp_path / "a").mkdir()
    out, ident, repo = toy_chain(tmp_path / "a", bad, non)
    with pytest.raises(ValueError):
        CH.load_chain(out, ident, repo)
    bad = rows.copy()
    j = bad[bad["root"] == "val"].index[0]
    bad.loc[j, "family"] = "H1"
    bad.loc[j, "hold"] = 1
    (tmp_path / "b").mkdir()
    out, ident, repo = toy_chain(tmp_path / "b", bad, non)
    with pytest.raises(ValueError):
        CH.load_chain(out, ident, repo)


def test_unit_a_plate_with_a_missed_item_is_judged_on_the_items_of_the_table_only(tmp_path):
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    f = chain.fit
    x = f[(f["root"] == "main") & (f["scene"] == "s990002")]
    y = f[(f["root"] == "v3b_nom") & (f["scene"] == "s990002")]
    assert set(x["plate_missed"]) == {"plate with a missed item"} and set(y["plate_missed"]) == {"plate without a missed item"}
    r2 = rows.copy()                                                                                             # a missed item of a HOLD family must not label its plate in the FIT table
    k = r2[(r2["root"] == "main") & (r2["hold"] == 1) & (r2["scene"] == "s990004")].index[0]
    r2.loc[k, "found"] = 0
    for c in ("v_stock", "v_carve", "v_plane", "v_env", "row_item", "id_pass"):
        r2.loc[k, c] = np.nan
    (tmp_path / "c").mkdir()
    chain2, *_ = fit_val(r2, non, tmp_path / "c")
    g = chain2.fit
    assert (g.loc[(g["root"] == "main") & (g["scene"] == "s990004"), "plate_missed"] == "plate without a missed item").all()


def test_unit_prepare_frame_sets_the_columns_the_stage_one_functions_read():
    rows, non, inp = toy_join()
    d = CH.prepare_frame(rows[rows["root"] != "val"], "FIT_{root}")
    assert set(d["capture"]) == {"T2"} and set(d["sensor"]) == {"ip", "v3b"} and (d.loc[d["root"] == "main", "sensor"] == "ip").all() and (d.loc[d["root"] == "v3b_nom", "sensor"] == "v3b").all()
    assert (d["true_vol_ml"] == d["V_g"]).all() and list(d["band"].cat.categories) == list(SS.BAND_LABELS) and set(d["unit"]) == {"FIT_main", "FIT_v3b_nom"}
    assert d["band"].astype(str).tolist() == CH.band_of(d["V_g"]).tolist()


def test_unit_chain_interval_table_takes_the_signed_median_over_found_items_and_counts_missed():
    rows, non, inp = toy_join()
    d = CH.prepare_frame(rows[(rows["root"] == "main") & (rows["hold"] == 0)], "FIT_{root}")
    o = CH.item_arms(d)
    t = CH.chain_interval_table(d, o, ["unit"], B=40)
    r = t[t["arm"] == "R0"].iloc[0]
    found = (d["found"] == 1).to_numpy()
    assert r["n"] == len(d) and r["n_found"] == int(found.sum()) and r["n_missed"] == 1
    assert abs(r["median_signed"] - float(np.median(SP.signed(o["R0"][found], d["true_vol_ml"].to_numpy()[found])))) < 1e-12
    assert abs(r["median_ape"] - float(np.median(SP.ape(o["R0"], d["true_vol_ml"])))) < 1e-12
    assert {"ape_scn_lo", "ape_fam_lo", "d_R0_fam_hi", "d_C2_scn_lo"} <= set(t.columns)
    b = CH.chain_interval_table(d, o, ["unit", "band"], B=40)
    assert int(b[b["arm"] == "R0"]["n"].sum()) == len(d) and int(b[b["arm"] == "R0"]["n_missed"].sum()) == 1


def test_unit_mask_cost_pairs_found_items_with_a_stage_one_row_and_reports_both_statistics():
    x = pd.DataFrame({"root": "main", "scene": ["a", "b", "c", "d", "e"], "family": ["f1", "f2", "f3", "f4", "f5"], "found": [1, 1, 1, 1, 1], "in_slim": [1, 1, 1, 1, 0], "band": "20-40",
                      "true_vol_ml": 100.0, "tm_true_vol_ml": 100.0, "v_stock": [110.0, 120.0, 130.0, 150.0, 9999.0], "tm_v_stock": [109.0, 135.0, 128.0, 110.0, 1.0]})
    for k in ("v_carve", "v_plane"):
        x[k] = x["v_stock"]
        x["tm_" + k] = x["tm_v_stock"]
    c = CH.mask_cost(x, B=60)
    r = c[(c["band"] == "20-40") & (c["arm"] == "R0")].iloc[0]
    assert r["n"] == 4 and r["median_ape_chain"] == 25.0 and r["median_ape_true"] == 19.0 and r["diff_of_medians"] == 6.0                      # the item without a stage-1 row is not paired
    assert abs(r["median_of_paired_diffs"] - 1.5) < 1e-12 and abs(r["share_chain_worse"] - 0.75) < 1e-12                                       # a difference of medians is not a median of differences
    assert set(c["arm"]) == set(CH.ARMS) and (c["band"] == "all").sum() == 4 and set(c["root"]) == {"main"}
    y = x.copy()
    y.loc[0, "found"] = 0
    assert CH.mask_cost(y, B=20).query("band == 'all' and arm == 'R0'")["n"].iloc[0] == 3                                                       # a missed item has no chain APE to pair


def test_unit_b_numbers_count_missed_as_100_and_compare_with_the_true_masks_on_the_same_items():
    x = pd.DataFrame({"root": "main", "found": [1, 0, 1, 1], "in_slim": [1, 1, 1, 0], "true_vol_ml": 100.0, "tm_true_vol_ml": 100.0, "v_stock": [110.0, np.nan, 130.0, 500.0],
                      "tm_v_stock": [105.0, 108.0, 120.0, 1.0]})
    for k in ("v_carve", "v_plane"):
        x[k] = x["v_stock"]
        x["tm_" + k] = x["tm_v_stock"]
    b = CH.b_numbers(x)["main"]["R0"]
    assert b["n"] == 3 and b["chain"] == 30.0 and b["true"] == 8.0 and b["diff"] == 22.0                       # chain APEs 10, 100 (missed), 30; true 5, 8, 20


# ------------------------------------------------------------------ the separation of FIT and HOLD, and the stages after the gate
def strip_run(d: dict) -> dict:
    d = json.loads(json.dumps(d, default=str))
    for k in ("seconds", "rows_chain_sha256", "rows_chain_nonrow_sha256"):
        d.pop(k, None)
    return d


def test_unit_score_and_decide_cannot_see_a_hold_item_or_a_sealed_plate_total(tmp_path, no_printed, monkeypatch):
    monkeypatch.setattr(CH, "B_DEFAULT", 30)
    rows, non, inp = toy_join()
    ident_rec = {"passed": True, "roots": toy_ident(rows, non, inp), "left_out_scenes": {r: [] for r in CH.ROOTS}, "code": {}}
    for tag in ("clean", "poison"):
        (tmp_path / tag).mkdir()
    r2, n2 = rows.copy(), non.copy()
    h = (r2["root"].isin(CH.SEALED)) & (r2["hold"] == 1)
    assert h.sum() > 0
    for c in ("V_g", "v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "tm_v_stock", "tm_v_carve", "tm_v_plane", "tm_true_vol_ml"):
        r2.loc[h, c] = np.nan if c in ("v_env", "footprint_cm2") else 1e9
    r2.loc[h, "found"] = 0                                                                                       # even the found flag of a HOLD item must not matter
    sealed_non = n2["root"].isin(CH.SEALED)
    for c in ("v_stock", "v_carve", "v_plane", "v_env"):
        n2.loc[sealed_non, c] = 1e9
    res = {}
    for tag, (R, N) in (("clean", (rows, non)), ("poison", (r2, n2))):
        chain, out, ident, repo = fit_val(R, N, tmp_path / tag)
        (out / "SOURCES.json").write_text(json.dumps({"hold_families": HOLD_NAMES}))
        (out / "identity2.json").write_text(json.dumps(ident_rec, default=str))
        score = CH.stage_score(chain, out, 30, allow_dirty=True, repo=repo)
        for cl in ("family", "scene"):
            CH.stage_seeds(chain, out, cl, 6, allow_dirty=True, repo=repo)
        files = {f: (out / f).read_bytes() for f in ("cells2.csv", "strata2_band.csv", "strata2_path.csv", "strata2_missed.csv", "plates2_val.csv", "extras2_val.csv", "cost2.csv", "seeds2_family.csv", "seeds2_scene.csv")}
        dec = CH.stage_decide(out, DOCFILE, allow_dirty=True, repo=repo)
        res[tag] = (strip_run(score), files, strip_run({k: v for k, v in dec.items() if k != "inputs_sha256"}))
    assert res["clean"][0] == res["poison"][0]
    for f in res["clean"][1]:
        assert res["clean"][1][f] == res["poison"][1][f], f
    assert res["clean"][2] == res["poison"][2]


DOCFILE = REPO / "docs/FULL_PLATES_CHAIN.md"


def test_unit_the_validation_plate_totals_do_not_see_the_sealed_non_row_items(tmp_path, no_printed):
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    assert set(chain.nonrow_val["scene"]) <= set(chain.val["scene"]) and len(chain.nonrow_val) == int((non["root"] == "val").sum())


def test_unit_score_refuses_before_the_identity_gate_has_passed_and_after_the_hold_stage(tmp_path):
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    (out / "SOURCES.json").write_text("{}")                                                                      # every other file is there: only the verdict of the gate can refuse
    (out / "identity2.json").write_text(json.dumps({"passed": False, "left_out_scenes": {}, "code": {}}))
    with pytest.raises(SystemExit):
        CH.stage_score(chain, out, 10, allow_dirty=True, repo=repo)
    assert not (out / "score2.json").exists()
    (out / "identity2.json").write_text(json.dumps({"passed": True, "left_out_scenes": {}, "code": {}}))
    (out / "hold2.json").write_text("{}")
    with pytest.raises(SystemExit):
        CH.stage_score(chain, out, 10, allow_dirty=True, repo=repo)
    (out / "identity2.json").unlink()
    with pytest.raises(SystemExit):
        CH.require_identity(out, repo, True)


def git_repo(tmp_path) -> Path:
    repo = Path(tmp_path) / "g"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def commit_all(repo: Path, msg="c"):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(GIT + ["-C", str(repo), "commit", "-q", "-m", msg], check=True)


def test_unit_the_declaration_check_needs_the_planners_text_in_the_file_and_in_head(tmp_path):
    real = (REPO / "docs/FULL_PLATES_CHAIN.md").read_bytes()
    assert CH.doc_prefix_ok(real) and CH.doc_prefix_ok(real + b"\n## 1. Readings\nmore text\n")
    n = CH.DECL_BYTES
    for pos in (0, n // 2, n - 1, n, n + 1, n + 1 + CH.AMEND_BYTES - 1):
        b = bytearray(real)
        b[pos] ^= 0x01
        assert not CH.doc_prefix_ok(bytes(b)), pos                                                              # a changed byte of the declaration, the separator or the amendment
    assert not CH.doc_prefix_ok(real[: n + 1 + CH.AMEND_BYTES - 1]) and not CH.doc_prefix_ok(real[:n] + b"\n\n" + real[n + 1:])
    assert hashlib.sha256(real[:n]).hexdigest() == CH.DECL_SHA256 and hashlib.sha256(real[n + 1:n + 1 + CH.AMEND_BYTES]).hexdigest() == CH.AMEND_SHA256
    repo = git_repo(tmp_path)
    (repo / "docs").mkdir()
    (repo / "docs/FULL_PLATES_CHAIN.md").write_bytes(real)
    doc = repo / "docs/FULL_PLATES_CHAIN.md"
    with pytest.raises(SystemExit):
        CH.require_declaration(repo, doc, allow_dirty=False)                                                    # not committed
    CH.require_declaration(repo, doc, allow_dirty=True)
    commit_all(repo)
    CH.require_declaration(repo, doc, allow_dirty=False)
    doc.write_bytes(real + b"\nlater section\n")                                                                 # the working tree may grow after the committed prefix
    CH.require_declaration(repo, doc, allow_dirty=False)
    doc.write_bytes(b"x" + real[1:])
    with pytest.raises(SystemExit):
        CH.require_declaration(repo, doc, allow_dirty=True)                                                     # a changed declaration is refused even for a dry run


def test_unit_clean_code_is_required_unless_a_dry_run_is_asked_for(tmp_path):
    repo = git_repo(tmp_path)
    for f in CH.CODE_FILES:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text("x = 1\n")
    with pytest.raises(SystemExit):
        CH.require_clean_code(False, repo)                                                                      # untracked
    commit_all(repo)
    assert CH.require_clean_code(False, repo)["code_dirty"] is False
    (repo / CH.CODE_FILES[0]).write_text("x = 2\n")
    with pytest.raises(SystemExit):
        CH.require_clean_code(False, repo)
    assert CH.require_clean_code(True, repo)["code_dirty"] is True


def decision_repo(tmp_path, with_block=True):
    repo = git_repo(tmp_path)
    out = repo / "results/fullplates/stage2"
    out.mkdir(parents=True)
    for f in CH.DECISION_FILES:
        (out / f).write_text(json.dumps({"rules": {}}) if f == "decision2.json" else "x\n")
    (repo / "docs").mkdir()
    (repo / "docs/FULL_PLATES_CHAIN.md").write_text("intro\n" + (f"<!-- block: {CH.RESULT_BLOCK} -->\nx\n<!-- end: {CH.RESULT_BLOCK} -->\n" if with_block else ""))
    commit_all(repo)
    return repo, out, repo / "docs/FULL_PLATES_CHAIN.md"


def test_unit_the_hold_stage_refuses_before_the_decision_record_is_committed(tmp_path):
    repo, out, doc = decision_repo(tmp_path)
    CH.hold_preconditions(out, repo, doc, allow_dirty=False)
    (out / "score2.json").write_text("changed\n")
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out, repo, doc, allow_dirty=False)                                                # a file of the record differs from HEAD
    CH.hold_preconditions(out, repo, doc, allow_dirty=True)
    commit_all(repo)
    (out / "seeds2_scene.csv").unlink()
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out, repo, doc, allow_dirty=True)                                                 # a file is missing


def test_unit_the_hold_stage_refuses_to_run_twice_without_a_result_block_or_a_verdict(tmp_path):
    repo, out, doc = decision_repo(tmp_path)
    (out / "hold2.json").write_text("{}")
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out, repo, doc, allow_dirty=True)
    (out / "hold2.json").unlink()
    (out / "hold2_cells.csv").write_text("x")
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out, repo, doc, allow_dirty=True)
    (out / "hold2_cells.csv").unlink()
    (out / "decision2.json").write_text("{}")
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out, repo, doc, allow_dirty=True)                                                 # no verdict in the decision record
    (tmp_path / "n").mkdir()
    repo2, out2, doc2 = decision_repo(tmp_path / "n", with_block=False)
    with pytest.raises(SystemExit):
        CH.hold_preconditions(out2, repo2, doc2, allow_dirty=True)                                              # the document has no result block


def test_unit_the_decision_files_the_hold_stage_waits_for_are_the_ones_decide_reads():
    needed = {"score2.json", "identity2.json", "rows_chain.csv.gz", "rows_chain_nonrow.csv.gz", "SOURCES.json", "cells2.csv", "strata2_band.csv", "strata2_path.csv", "strata2_missed.csv", "plates2_val.csv",
              "extras2_val.csv", "cost2.csv", "seeds2_family.csv", "seeds2_scene.csv"}
    assert needed <= set(CH.DECISION_FILES) and "decision2.json" in CH.DECISION_FILES and "TABLES_CHAIN.md" in CH.DECISION_FILES


def test_unit_blocks_are_pasted_verbatim_the_declaration_stays_and_a_missing_block_is_an_error(tmp_path):
    real = DOCFILE.read_bytes()[:CH.DECL_BYTES + 1 + CH.AMEND_BYTES].decode()                                   # the declaration and the amendment alone (the real document holds block regions of its own)
    doc = tmp_path / "d.md"
    doc.write_text(real + "\n## 1. Text\n<!-- block: a -->\n<!-- end: a -->\n\nprose\n<!-- block: b -->\nold\n<!-- end: b -->\n")
    out = tmp_path / "o"
    out.mkdir()
    (out / "TABLES_CHAIN.md").write_text(CH.tables_md({"a": CH.block("a", "| x |\n|---|\n| 1 |"), "b": CH.block("b", "new")}))
    CH.stage_doc(out, doc)
    t = doc.read_text()
    assert "| x |" in t and "\nnew\n" in t and "\nold\n" not in t and t.startswith(real) and "prose" in t
    (out / "TABLES_CHAIN.md").write_text(CH.tables_md({"a": CH.block("a", "z"), "c": CH.block("c", "n")}))
    with pytest.raises((KeyError, ValueError)):
        CH.stage_doc(out, doc)
    doc.write_text("not the declaration\n<!-- block: a -->\n<!-- end: a -->\n")
    with pytest.raises(SystemExit):
        CH.stage_doc(out, doc)


# ------------------------------------------------------------------ every stage end to end on hand-made inputs
def write_toy_repo(tmp_path, n_scenes: int = 12):
    """A scratch repository holding the files `join` reads, in the formats of the real ones, built from toy_inputs; returns (repo, slim_path)."""
    repo = toy_repo_dir(tmp_path)
    inp = toy_inputs(0, n_scenes)
    slims = []
    for root, cfg in CH.SRC.items():
        tv, items, scenes, slim = inp[root]
        (repo / cfg["tv"]).parent.mkdir(parents=True, exist_ok=True)
        tv.to_csv(repo / cfg["tv"], index=False)
        (repo / cfg["manifest"]).write_text("{}")
        pub = repo / cfg["pub"]
        pub.mkdir(parents=True, exist_ok=True)
        items.to_csv(pub / "rows_items.csv", index=False)
        scenes.to_csv(pub / "rows_scenes.csv", index=False)
        s = slim.copy()
        s["celltag"], s["set"], s["capture"], s["sensor"] = cfg["cell"], cfg["set"], "T2", ("v3b" if root == "v3b_nom" else "ip")
        slims.append(s)
    slim = pd.concat(slims, ignore_index=True)
    for c in FB.SLIM_COLS:
        if c not in slim.columns:
            slim[c] = {"scored": True, "n_gt": 1, "recipe": "v1", "category": "c", "name": "n", "dual_v_stock": 1.0, "dual_path_plane": 0}.get(c, 1.0)
    slim = slim[list(FB.SLIM_COLS)]
    sp = repo / "results/fullplates/stage1/rows_slim.csv.gz"
    sp.parent.mkdir(parents=True, exist_ok=True)
    CH.write_gz_csv(slim, sp)
    for f in ("results/confirm/sealed/META.json", "results/valcap/valcap_summary.json"):
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text("{}")
    return repo, sp


def test_unit_the_join_stage_writes_the_rows_and_sources_and_refuses_without_the_committed_declaration(tmp_path, no_printed):
    repo, sp = write_toy_repo(tmp_path)
    out = repo / "results/fullplates/stage2"
    with pytest.raises(SystemExit):
        CH.stage_join(out, repo, allow_dirty=False, slim_path=sp)                                               # the toy repo holds no committed declaration
    rec = CH.stage_join(out, repo, allow_dirty=True, slim_path=sp)
    rows, non = CH.read_rows(out / "rows_chain.csv.gz"), CH.read_rows(out / "rows_chain_nonrow.csv.gz")
    inp = toy_inputs()
    assert len(rows) == sum(len(inp[r][1]) for r in CH.ROOTS) == rec["rows_chain"]["rows"] and len(non) == rec["rows_chain_nonrow"]["rows"]
    assert rec["rows_chain"]["sha256"] == CH.sha256_file(out / "rows_chain.csv.gz") and set(rec["facts"]) == set(CH.ROOTS)
    assert rec["facts"]["main"]["missed"] == 1 and rec["facts"]["main"]["items_without_a_stage1_row"] == [] and rec["hold_families"] == HOLD_NAMES
    assert rec["sources"]["val"]["chain_rows"]["sha256"] == CH.sha256_file(repo / CH.SRC["val"]["tv"]) and rec["facts"]["val"]["hold_items"] == 0
    j = json.loads((out / "SOURCES.json").read_text())
    assert j["facts"]["main"]["a1_rows"] and all(x["id_pass"] for x in j["facts"]["main"]["a1_rows"])
    again = CH.stage_join(out, repo, allow_dirty=True, slim_path=sp)
    assert again["rows_chain"]["sha256"] == rec["rows_chain"]["sha256"]                                         # reproducible byte for byte


def test_unit_every_stage_runs_end_to_end_on_hand_made_rows(tmp_path, no_printed, monkeypatch):
    monkeypatch.setattr(CH, "B_DEFAULT", 24)
    repo, sp = write_toy_repo(tmp_path)
    out = repo / "results/fullplates/stage2"
    CH.stage_join(out, repo, allow_dirty=True, slim_path=sp)
    ident = CH.stage_identity(out, repo, allow_dirty=True)
    assert ident["passed"] and all(not v["left_out_scenes"] for v in ident["roots"].values())
    chain = CH.load_chain(out, CH.require_identity(out, repo, True), repo)
    CH.stage_score(chain, out, 24, allow_dirty=True, repo=repo)
    for cl in ("family", "scene"):
        sd = CH.stage_seeds(chain, out, cl, 6, allow_dirty=True, repo=repo)
        assert sd["seed"].nunique() == 100 and set(sd["arm"]) == {"C1", "C2"}
    dec = CH.stage_decide(out, DOCFILE, allow_dirty=True, repo=repo)
    assert set(dec["rules"]) == {"C1", "C2"} and [e["id"] for e in dec["expectations"]] == list("abcde") and "no layer arm" in dec["no_layer_arm"]
    for a in CH.RULE_ARMS:
        r = dec["rules"][a]
        assert r["holds"] == (not r["failing"]) and set(r) >= {"cond1", "cond2", "cond3", "cond4", "cond5", "sentence", "consequence"}
        assert dec["seeds_100"]["family"][a]["n_seeds"] == 100 and dec["seeds_100"]["scene"][a]["n_seeds"] == 100
    blocks = CH.stage_tables(out, allow_dirty=True, repo=repo)
    assert {"rows", "identity", "a1_rows", CH.RESULT_BLOCK, "rule_C1", "rule_C2", "score", "big_bias", "val", "expectations", "sources", "cells", "plates_val", "extras_val", "cost_val", "cost_main", "cost_v3b_nom",
            "strata_band_main", "strata_path_v3b_nom", "strata_missed_val"} <= set(blocks)
    assert not any(k.startswith("hold_") for k in blocks)                                                       # nothing of the HOLD stage before it has run
    for k, text in blocks.items():                                                                              # no table cell holds a pipe: every row of a table has as many as its header
        tab = []
        for ln in text.splitlines() + [""]:
            if ln.startswith("|"):
                tab.append(ln.count("|"))
            elif tab:
                assert len(set(tab)) == 1, k
                tab = []
    text = DOCFILE.read_bytes()[:CH.DECL_BYTES + 1 + CH.AMEND_BYTES].decode() + "\n## 1. Results\n" + "".join(f"<!-- block: {k} -->\n<!-- end: {k} -->\n" for k in blocks)
    doc = tmp_path / "doc.md"
    doc.write_text(text)
    CH.stage_doc(out, doc)
    t = doc.read_text()
    assert all(b in t for b in blocks.values()) and CH.doc_prefix_ok(t.encode())
    first = blocks[CH.RESULT_BLOCK]
    assert dec["rules"]["C1"]["sentence"] in first and dec["rules"]["C2"]["sentence"] in first and CH.LIMIT_SENTENCE in first and "layer arm" in first
    # the HOLD stage: once, after the decision record
    chain_h = CH.load_chain(out, CH.require_identity(out, repo, True), repo, keep_hold=True)
    hrec = CH.stage_hold(chain_h, out, 24, allow_dirty=True, repo=repo, doc=doc)
    assert hrec["label"] == CH.HOLD_LABEL and hrec["n_hold_items"]["main"] == chain.summary["hold_items"]["main"] and set(hrec["score"]["score"]) >= set(CH.ALL_ARMS)
    for f in ("hold2_cells.csv", "hold2_band.csv", "hold2_path.csv", "hold2_plates.csv", "hold2_extras.csv", "hold2_plate_totals.csv", "hold2_cost.csv", "hold2.json"):
        assert (out / f).exists(), f
    pt = pd.read_csv(out / "hold2_plate_totals.csv")
    assert set(pt["root"]) == set(CH.SEALED) and len(pt[pt["root"] == "main"]) == 12                           # every plate of the first sealed set, all items of it
    with pytest.raises(SystemExit):
        CH.stage_hold(chain_h, out, 24, allow_dirty=True, repo=repo, doc=doc)                                    # it runs once
    blocks2 = CH.stage_tables(out, allow_dirty=True, repo=repo)
    assert {k for k in blocks2 if k.startswith("hold_")} >= {"hold_rows", "hold_cells", "hold_score", "hold_band", "hold_path", "hold_plates", "hold_extras", "hold_cost_main"}
    for k in blocks:
        assert blocks2[k] == blocks[k], k                                                                        # the decision-phase blocks do not change when the HOLD blocks are added
    doc.write_text(t + "".join(f"<!-- block: {k} -->\n<!-- end: {k} -->\n" for k in blocks2 if k.startswith("hold_")))
    CH.stage_doc(out, doc)
    assert all(b in doc.read_text() for b in blocks2.values())
    with pytest.raises(SystemExit):
        CH.stage_score(chain, out, 24, allow_dirty=True, repo=repo)                                              # the scoring record is final once the HOLD stage has run
    with pytest.raises(SystemExit):
        CH.stage_decide(out, DOCFILE, allow_dirty=True, repo=repo)


def test_unit_the_per_plate_totals_of_the_hold_stage_cover_the_hold_items_and_the_sealed_extras(tmp_path, no_printed, monkeypatch):
    monkeypatch.setattr(CH, "B_DEFAULT", 24)
    rows, non, inp = toy_join()
    chain, out, ident, repo = fit_val(rows, non, tmp_path)
    h = CH.load_chain(out, ident, repo, keep_hold=True)
    items = h.sealed_all[h.sealed_all["root"] == "main"].reset_index(drop=True)
    nr = h.nonrow_sealed[h.nonrow_sealed["root"] == "main"].reset_index(drop=True)
    pf = CH.plate_frame(items, CH.item_arms(items), nr, CH.nonrow_arms(nr))
    r = rows[rows["root"] == "main"]
    n = non[non["root"] == "main"]
    exp = np.where(r["found"] == 1, r["v_stock"], 0.0)
    for s in ("s990000", "s990001", "s990004"):
        m = (r["scene"] == s).to_numpy()
        want = exp[m].sum() + n.loc[n["scene"] == s, "v_stock"].sum()
        assert abs(pf.set_index("scene").loc[s, "R0_v"] - want) < 1e-9, s                                      # the HOLD item of a plate and its extras are in the total
        assert abs(pf.set_index("scene").loc[s, "vt_sum"] - r.loc[m, "V_g"].sum()) < 1e-9
    assert len(pf) == 12
