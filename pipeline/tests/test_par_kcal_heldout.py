"""Tests of pipeline/eval/par_kcal_heldout.py (stage K4 of track PAR/kcal): the scorer of the one held-out scoring.

Everything here runs on SYNTHETIC fixtures (a fake pool, fake ids, fake arm-volume files, made-up objects) and on the frozen input files of part A; no held-out pool record,
TEST row or weight is read.  Names that are priced are development foods (apple, banana, ...), so the development guard stays on.
"""
import csv
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

ROOT = T.ROOT
FROZEN = ROOT / "results" / "par_kcal" / "frozen"
INDEP = ROOT / "results" / "par_kcal" / "scripts" / "k4_indep.py"


# ------------------------------------------------------------------------------------------------------------------------------ fixtures
def write_pool(path: Path, ids):
    with open(path, "w") as f:
        for i in ids:
            f.write(json.dumps({"id": i, "category": "Foo", "name": "foo", "mass_g": 100.0, "volume_ml": 120.0, "kcal": 150.0, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0,
                                "fndds_code": 123, "density_g_ml": 0.83, "mass_suspect": False, "status": "ok", "source": "fake", "extra_field": "never kept"}) + "\n")
            if i == ids[0]:
                f.write("\n")                                                  # a blank line is skipped


@pytest.fixture
def vfreeze(tmp_path):
    (tmp_path / "f1.txt").write_text("a")
    d = tmp_path / "results" / "par_kcal" / "frozen"
    d.mkdir(parents=True)
    (d / "FREEZE.json").write_text(json.dumps({"files": {"f1.txt": H.sha256_file(tmp_path / "f1.txt")}}))
    return H.validate_freeze(root=tmp_path, required=())


@pytest.fixture(scope="module")
def frozen():
    return H.load_frozen_inputs()


NAMES = ["apple", "banana", "broccoli", "carrot", "kiwi", "mango"]          # development foods: the frozen S prices them with the guard on


def synth_objs(table):
    objs = []
    for fi, nm in enumerate(NAMES):
        for k in range(5):
            vol = 100.0 + 25 * fi + 7 * k
            dens = 0.6 + 0.05 * fi + 0.02 * k
            o = {"id": f"syn_{nm}_{k}", "category": nm.capitalize(), "name": nm, "family": f"fam{fi}", "mesh_split": "train", "mass_suspect": int(fi == 0 and k == 4), "has_truth": True,
                 "mass_g": vol * dens, "volume_ml": vol, "kcal": vol * dens * 1.1, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0, "fndds_code": None, "food_group": "NA",
                 "d_true": dens, "group": "DEV"}
            objs.append(o)
    E.prepare(objs)
    H.add_truth_side(objs)
    H.price_objects(objs, table)
    return objs


def synth_arm_rows(objs, drop_c2_of=None):
    rows = []
    for i, o in enumerate(objs):
        for sensor in H.SENSORS:
            for masks in H.MASKS:
                v = o["volume_ml"]
                f = 1.0 + 0.03 * ((i % 5) - 2) + (0.01 if sensor == "v3b" else 0.0) + (0.02 if masks == "sam" else 0.0)
                r = {c: "" for c in H.ARM_HEADER.split(",")}
                r.update(scene=f"s9{i:05d}", object=o["id"], category=o["name"], split="DEV", item_id="1", gt_id="1", capture="T0", sensor=sensor, rung="B", masks=masks,
                         true_vol_ml=repr(v), C1=repr(v * f), C2=repr(v * f * 1.05), R0=repr(v * f * 1.1), R1=repr(v * f * 0.9), item_name=o["name"])
                if drop_c2_of == o["id"] and sensor == "ip" and masks == "gt":
                    r["C2"] = ""
                rows.append(r)
    return rows


def write_arm_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(H.ARM_HEADER.split(","))
        for r in rows:
            w.writerow([r[c] for c in H.ARM_HEADER.split(",")])


def select(rows_path, objs, counts):
    rows = H.read_arm_file(rows_path)
    group_of = {o["id"]: "DEV" for o in objs}
    scene_of = {r["object"]: r["scene"] for r in rows}
    cat_of = {r["object"]: r["category"] for r in rows}
    return H.select_arm_rows(rows, "dev", group_of, set(), scene_of, cat_of, counts)


# ------------------------------------------------------------------------------------------------------------------------------ the pool loader
def test_loader_returns_only_allowed_ids_and_raises_on_any_other(tmp_path):
    pool = tmp_path / "pool.jsonl"
    write_pool(pool, ["A1", "A2", "HELD1", "HELD2"])
    recs = H.read_pool_records(pool, ["A2", "A1"], ["A1", "A2"])
    assert [r["id"] for r in recs] == ["A1", "A2"]                                     # sorted, exactly the requested ones
    assert set(recs[0]) == set(T._KEEP) and "extra_field" not in recs[0]                  # only the kept fields
    with pytest.raises(PermissionError):
        H.read_pool_records(pool, ["A1", "HELD1"], ["A1", "A2"])                        # a held-out id that is not on the allowed list
    with pytest.raises(KeyError):
        H.read_pool_records(pool, ["A1", "NOPE"], ["A1", "NOPE"])                       # allowed but not in the file
    dup = tmp_path / "dup.jsonl"
    write_pool(dup, ["A1", "A1"])
    with pytest.raises(ValueError):
        H.read_pool_records(dup, ["A1"], ["A1"])


def test_build_objects_uses_the_development_helpers(tmp_path):
    pool = tmp_path / "pool.jsonl"
    write_pool(pool, ["A1", "A2"])
    sp = tmp_path / "split.json"
    sp.write_text(json.dumps({"meshes": [{"id": "A1", "split": "test"}, {"id": "A2", "split": "val"}], "families": [["Foo", "Bar"]]}))
    recs = H.read_pool_records(pool, ["A1", "A2"], ["A1", "A2"])
    objs, no_truth = H.build_objects(recs, split_path=sp, group_of={"A1": "G1", "A2": "G2"})
    assert not no_truth and [o["id"] for o in objs] == ["A1", "A2"]
    o = objs[0]
    assert o["group"] == "G1" and o["mesh_split"] == "test" and o["family"] == "Foo" and o["d_true"] == pytest.approx(100.0 / 120.0)
    assert o["kcal100_own"] == pytest.approx(150.0) and "mass_ship" in o and "kind" in o                  # name-side fields from the frozen calls (E.prepare)


# ------------------------------------------------------------------------------------------------------------------------------ FREEZE.json and the guards
def test_freeze_validation(tmp_path):
    (tmp_path / "f1.txt").write_text("a")
    (tmp_path / "f2.txt").write_text("b")
    d = tmp_path / "results" / "par_kcal" / "frozen"
    d.mkdir(parents=True)
    fp = d / "FREEZE.json"
    with pytest.raises(H.FreezeError, match="missing"):
        H.validate_freeze(root=tmp_path, required=())
    rec = {"files": {"f1.txt": H.sha256_file(tmp_path / "f1.txt"), "f2.txt": H.sha256_file(tmp_path / "f2.txt")}}
    fp.write_text(json.dumps(rec))
    v = H.validate_freeze(root=tmp_path, required=("f1.txt",))
    assert isinstance(v, H.ValidatedFreeze) and v.n_files == 2 and v.sha256 == H.sha256_file(fp)
    with pytest.raises(H.FreezeError, match="does not list"):
        H.validate_freeze(root=tmp_path, required=("f3.txt",))
    (tmp_path / "f2.txt").write_text("changed")
    with pytest.raises(H.FreezeError, match="f2.txt"):
        H.validate_freeze(root=tmp_path, required=())
    (tmp_path / "f2.txt").unlink()
    with pytest.raises(H.FreezeError, match="missing"):
        H.validate_freeze(root=tmp_path, required=())
    fp.write_text("{not json")
    with pytest.raises(H.FreezeError, match="json"):
        H.validate_freeze(root=tmp_path, required=())
    fp.write_text(json.dumps({"files": {}}))
    with pytest.raises(H.FreezeError, match="no files"):
        H.validate_freeze(root=tmp_path, required=())
    with pytest.raises(PermissionError):
        H.ValidatedFreeze(object(), {}, "x", 0)                                           # only validate_freeze can create one


def test_the_real_freeze_lists_every_required_file_when_it_exists():
    fp = ROOT / H.FREEZE_REL
    if not fp.is_file():
        pytest.skip("FREEZE.json does not exist before the freeze commit")
    v = H.validate_freeze()
    assert set(H.REQUIRED_FILES) <= set(v.record["files"])


def test_real_mode_refusals(tmp_path, monkeypatch):
    def no_pool(*a, **k):
        raise AssertionError("the pool index must not be read before every guard has passed")

    monkeypatch.setattr(H, "read_pool_records", no_pool)
    with pytest.raises(SystemExit, match="--event"):
        H.main(["run", "--freeze-commit", "abc1234", "--test-rows", "x", "--dev-rows", "y"])
    with pytest.raises(SystemExit, match="--freeze-commit"):
        H.main(["run", "--event", "--test-rows", "x", "--dev-rows", "y"])
    with pytest.raises(SystemExit, match="--test-rows"):
        H.main(["run", "--event", "--freeze-commit", "abc1234"])
    monkeypatch.setattr(H, "ROOT", tmp_path)                                              # a root without FREEZE.json
    with pytest.raises(SystemExit, match="FREEZE.json is missing"):
        H.main(["run", "--event", "--freeze-commit", "abc1234", "--test-rows", "x", "--dev-rows", "y"])
    with pytest.raises(SystemExit, match="exclude"):
        H.main(["run", "--dry-run-dev", "--event", "--dev-rows", "y"])
    with pytest.raises(SystemExit, match="--dev-rows"):
        H.main(["run", "--dry-run-dev"])
    with pytest.raises(SystemExit, match="FREEZE.json is missing"):
        H.main(["verify"])


def test_check_freeze_commit_with_a_fake_git(tmp_path):
    full = "0123456789abcdef0123456789abcdef01234567"

    def ok(*a, **k):
        return subprocess.CompletedProcess(a, 0, stdout=full + "\n", stderr="")

    def fail(*a, **k):
        return subprocess.CompletedProcess(a, 128, stdout="", stderr="not a repo")

    assert H.check_freeze_commit(full[:10], root=tmp_path, runner=ok)["git_checkout"] is False        # not a checkout: only recorded
    (tmp_path / ".git").mkdir()
    r = H.check_freeze_commit(full[:10].upper(), root=tmp_path, runner=ok)
    assert r["match"] is True and r["last_commit_of_FREEZE_json"] == full
    with pytest.raises(H.FreezeError, match="not the commit"):
        H.check_freeze_commit("deadbeef", root=tmp_path, runner=ok)
    with pytest.raises(H.FreezeError, match="cannot name"):
        H.check_freeze_commit(full[:10], root=tmp_path, runner=fail)
    for bad in ("", "abc", "zzzzzzzz"):
        with pytest.raises(H.FreezeError, match="hash"):
            H.check_freeze_commit(bad, root=tmp_path, runner=ok)


def test_guard_context_manager_lifts_and_restores(vfreeze):
    E100.check_name("apple")                                                              # loads the guard
    old = E100._GUARD["g"]
    with pytest.raises(ValueError):
        E100.check_name("bagel")                                                          # a TEST name is refused
    with pytest.raises(PermissionError):
        with H.heldout_guards_lifted(object()):
            pass                                                                          # no validated FREEZE.json: no lift
    with pytest.raises(ValueError):
        E100.check_name("bagel")
    with H.heldout_guards_lifted(vfreeze):
        E100.check_name("bagel")                                                          # lifted inside
        assert P.price_modes("bagel", 100.0, {"rows": {}})["s"]["density_source"] == "shipped rule"
    assert E100._GUARD["g"] is old                                                        # restored
    with pytest.raises(ValueError):
        E100.check_name("bagel")
    with pytest.raises(RuntimeError, match="boom"):
        with H.heldout_guards_lifted(vfreeze):
            raise RuntimeError("boom")
    assert E100._GUARD["g"] is old                                                        # restored after an exception too
    E100._GUARD.pop("g")                                                                  # the guard was never loaded: nothing may be left behind
    with H.heldout_guards_lifted(vfreeze):
        E100.check_name("bagel")
    assert "g" not in E100._GUARD
    E100.check_name("apple")                                                              # reloads for the other tests
    with pytest.raises(ValueError):
        E100.check_name("bagel")


def test_every_mode_assertion(frozen):
    table = frozen[0]
    peach = {"id": "p1", "name": "peach", "modes": P.price_modes("peach", 150.0, table)}
    H.assert_every_mode_is_S([peach])                                                     # no row for peach: every mode is S
    apple = {"id": "a1", "name": "apple", "modes": P.price_modes("apple", 150.0, table)}
    with pytest.raises(AssertionError, match="a1"):
        H.assert_every_mode_is_S([apple])                                                 # apple has a row


# ------------------------------------------------------------------------------------------------------------------------------ the frozen inputs
def test_frozen_files_are_the_byte_copies_and_the_ids_are_metadata_only():
    pairs = {"table.json": ROOT / "results/par_kcal/frozen_candidate/table.json", "halfwidths.json": ROOT / "results/par_kcal/k3/halfwidths.json",
             "resid_true_volume.csv": ROOT / "results/par_kcal/k3/resid_true_volume.csv"}
    for n, src in pairs.items():
        assert (FROZEN / n).read_bytes() == src.read_bytes()
    assert H.sha256_file(FROZEN / "table.json") == "c1508b1539ceffc66e1170aeea59d492fbc705e98363862e755022ede61cc8ea"
    ids = H.load_heldout_ids()
    c = ids["counts"]
    assert (c["G1"], c["G1_train_val"], c["G1_test"], c["G2"], c["G3"], c["OL"]) == (27, 13, 14, 19, 13, 1)
    assert c["G3_by_category"] == {"Bagel": 7, "Baked_Potato": 3, "Cauliflower": 1, "Tomato": 2} and ids["h2_categories"] == ["Bagel", "Baked_Potato", "Cauliflower", "Tomato"]
    allp = H.all_pool_ids(ids)
    assert len(allp) == 59 == c["union_pool_objects"]
    table = json.loads((FROZEN / "table.json").read_text())
    assert not set(allp) & set(table["object_ids"])                                       # no held-out object built a row of the table
    assert not {e["category"] for g in ("G1", "G2", "G3") for e in ids[g]} & {r["category"] for r in table["rows"].values()}
    assert not any(k in e for g in ("G1", "G2", "G3") for e in ids[g] for k in ("mass_g", "kcal", "volume_ml", "density_g_ml"))      # metadata only
    with open(FROZEN / "vol_logerr_dev.csv", newline="") as f:
        vol = list(csv.DictReader(f))
    assert set(vol[0]) == {"masks", "capture", "sensor", "arm", "scene", "object", "item_id", "true_vol_ml", "vol_ml", "ln_ratio"}      # volume truth only: no weight column
    assert {r["arm"] for r in vol} == set(H.ARMS) and {r["masks"] for r in vol} == set(H.MASKS) and {r["capture"] for r in vol} == {"T0"}


# ------------------------------------------------------------------------------------------------------------------------------ H2
def test_h2_arithmetic_with_made_up_numbers():
    t2, s2 = 0.0216, 0.0152

    def mk(i, cat, name, d_true, d_eff, susp=0):
        return {"id": i, "category": cat, "name": name, "family": cat, "mass_suspect": susp, "d_true": d_true, "d_eff": d_eff}

    objs = [mk("a1", "Apple", "apple", 0.80, 0.85), mk("a2", "Apple", "apple", 0.90, 0.85), mk("a3", "Apple", "apple", 0.70, 0.85), mk("a4", "Apple", "apple", 9.99, 0.85, susp=1),
            mk("b1", "Banana", "banana", 0.95, 0.60)]
    rows = H.h2_build_rows(objs, t2, s2)
    a, b = rows["apple"], rows["banana"]
    assert a["n"] == 3                                                                    # the suspect object builds nothing
    assert a["w"] == pytest.approx(3 * t2 / (3 * t2 + s2)) and a["w"] == pytest.approx(0.81)
    m = (math.log(0.80 / 0.85) + math.log(0.90 / 0.85) + math.log(0.70 / 0.85)) / 3
    assert a["m"] == pytest.approx(m, rel=1e-12) and a["d_s"] == 0.85
    assert a["d_row"] == pytest.approx(math.exp((math.log(0.80) + math.log(0.90) + math.log(0.70)) / 3), rel=1e-12)
    assert a["d_shrunk"] == pytest.approx(0.85 * math.exp(0.81 * m), rel=1e-12)
    assert b["n"] == 1 and b["w"] == pytest.approx(t2 / (t2 + s2)) and b["d_shrunk"] == pytest.approx(0.60 * math.exp(b["w"] * math.log(0.95 / 0.60)), rel=1e-12)
    assert set(a) == set(P.ROW_FIELDS)                                                    # the same row fields as the frozen table
    # the same weight as the function of par_kcal_est with a fit that has these variances
    assert a["w"] == E.shrink_weight(H._FrozenVar(t2, s2), "S", 3)


def test_h2_score_modes_counts_and_skips():
    t2, s2 = 0.0216, 0.0152
    V = 150.0
    s_density = T.price_true_volume("apple", V)["mass_ship"] / V
    src = [{"id": f"s{i}", "category": "Apple", "name": "apple", "family": "Apple", "mass_suspect": 0, "d_true": s_density * 1.10, "d_eff": s_density} for i in range(3)]
    rows = H.h2_build_rows(src, t2, s2)
    scored = [{"id": "x1", "category": "Apple", "name": "apple", "family": "Apple", "mass_suspect": 0, "volume_ml": V, "mass_g": V * s_density * 1.10},
              {"id": "x2", "category": "Apple", "name": "apple", "family": "Apple", "mass_suspect": 0, "volume_ml": V, "mass_g": V * s_density * 0.80},
              {"id": "x3", "category": "Banana", "name": "banana", "family": "Banana", "mass_suspect": 0, "volume_ml": V, "mass_g": 100.0}]
    skipped = []
    out = H.h2_score(rows, scored, t2, s2, skipped)
    assert skipped == ["x3"] and [r["id"] for r in out] == ["x1", "x2"]
    r1, r2 = out
    assert r1["mass_s"] == pytest.approx(V * s_density) and r1["mass_d"] == pytest.approx(V * rows["apple"]["d_row"]) and r1["mass_dsh"] == pytest.approx(V * rows["apple"]["d_shrunk"])
    assert r1["improves_dsh"] == 1 and r1["improves_d"] == 1                              # the row (true density 10 % above S) moves the mass towards x1's truth
    assert r2["improves_dsh"] == 0 and r2["improves_d"] == 0                              # and away from x2's
    assert r1["diff_dsh_minus_s"] == pytest.approx(r1["ape_dsh"] - r1["ape_s"])
    summ = H.h2_summary(rows, out, t2, s2, "test")
    assert summ["lines"]["primary"]["n_improve_dsh"] == 1 and summ["lines"]["primary"]["n_worse_dsh"] == 1 and "no interval" in summ["descriptive_only"]


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def test_cell_stats_conventions_and_not_assessed():
    pred = [10.0, 12.0, 9.0, 15.0, 8.0, None, 11.0]
    truth = [10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 0.0]                                    # one missing prediction and one non-positive truth
    fam = ["a", "a", "b", "c", "d", "e", "f"]
    c = H.cell_stats(pred, truth, fam, 300)                                               # K0a convention: the families of the valid items
    ok = [i for i in range(7) if pred[i] is not None and truth[i] > 0]
    ape = np.array([100 * abs(pred[i] / truth[i] - 1) for i in ok])
    sg = np.array([100 * (pred[i] / truth[i] - 1) for i in ok])
    ref = T.boot_cell(ape, sg, [fam[i] for i in ok], 300)
    assert c["n"] == 5 and c["n_fam"] == 4 == c["n_fam_draw"] and c["assessed"] == H.NOT_ASSESSED
    pt = T.point_stats(ape, sg)
    for k in H.STATS:
        assert c[k] == pt[k] and (c[k + "_lo"], c[k + "_hi"]) == ref[k]
    draws = H.share_draws(fam, 300)                                                       # K3 convention: the families of every item of the cell
    c2 = H.cell_stats(pred, truth, fam, 300, draws)
    assert c2["n"] == 5 and c2["n_fam"] == 4 and c2["n_fam_draw"] == 6 and c2["median_ape"] == c["median_ape"]
    big = H.cell_stats([1.0, 1.2, 0.9, 1.5, 0.8], [1.0] * 5, list("abcde"), 200)
    assert big["assessed"] == "yes" and H.cell_stats([None], [1.0], ["a"], 50) is None


def test_paired_cell_words():
    truth = [100.0] * 12
    fam = [f"f{i // 2}" for i in range(12)]                                               # 6 families
    a = [101.0 + 0.1 * i for i in range(12)]
    b = [130.0 + 0.1 * i for i in range(12)]
    p = H.paired_cell(a, b, truth, fam, H.share_draws(fam, 400))
    assert p["word"] == "BETTER" == p["rule_word"] and p["diff_of_medians"] < 0 and p["median_of_diffs"] < 0 and p["assessed"] == "yes"
    w = H.paired_cell(b, a, truth, fam, H.share_draws(fam, 400))
    assert w["word"] == "WORSE"
    same = H.paired_cell(a, a, truth, fam, H.share_draws(fam, 400))
    assert same["word"] == "NO RESOLVABLE DIFFERENCE" and same["n_same_value"] == 12
    fam3 = [f"f{i // 4}" for i in range(12)]                                              # 3 families: no word
    q = H.paired_cell(a, b, truth, fam3, H.share_draws(fam3, 400))
    assert q["rule_word"] == "BETTER" and q["word"] == H.NOT_ASSESSED and q["n_fam"] == 3


def test_coverage_stats_and_number_formats():
    c = H.coverage_stats([True, True, False, True, True, True], list("aabbcd"), 300)
    assert (c["n"], c["n_covered"], c["n_fam"]) == (6, 5, 4) and c["share"] == pytest.approx(5 / 6) and c["assessed"] == H.NOT_ASSESSED and c["ci_lo"] <= c["share"] <= c["ci_hi"]
    assert H.fnum(None) == "" and H.fnum(float("nan")) == "" and H.fnum(-0.0) == "0" and H.fnum(True) == "1" and H.fnum(np.int64(7)) == "7"
    assert H.fnum(1 / 3) == "0.333333333333" and H.fnum(123456789.123456789) == "123456789.123"
    assert H.fmt(-0.04) == "0.0" and H.fmt(None) == "" and H.fmt(12.34) == "12.3"
    assert json.loads(H.jdump({"a": np.float64(0.1 + 0.2), "b": float("nan"), "c": (1, np.int64(2))})) == {"a": 0.3, "b": None, "c": [1, 2]}


# ------------------------------------------------------------------------------------------------------------------------------ H3 rows
def test_arm_file_selection_rules(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("scene,object\ns1,x\n")
    with pytest.raises(ValueError, match="header"):
        H.read_arm_file(bad)
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    with pytest.raises(ValueError, match="empty"):
        H.read_arm_file(empty)
    base = {c: "" for c in H.ARM_HEADER.split(",")}
    base.update(scene="s1", object="G2OBJ", category="peach", split="DEV", item_id="1", capture="T0", sensor="ip", rung="B", masks="gt", true_vol_ml="100", C1="100")
    other = dict(base, object="OTHER", scene="s2")
    p = tmp_path / "a.csv"
    write_arm_csv(p, [base, other, dict(base, rung="P"), dict(base, capture="T2"), dict(base, masks="gt", sensor="zz")])
    rows = H.read_arm_file(p)
    counts = Counter()
    sel = H.select_arm_rows(rows, "dev", {"G2OBJ": "G2"}, set(), {"G2OBJ": "s1"}, {"G2OBJ": "peach"}, counts)
    assert len(sel) == 1 and sel[0][0] == "G2" and counts["rows_ignored_other_objects"] == 1 and counts["rows_other_rung_capture_masks_sensor"] == 3
    with pytest.raises(ValueError, match="neither in G1"):
        H.select_arm_rows([dict(other, split="TEST")], "test", {"G2OBJ": "G1"}, set(), {"G2OBJ": "s1"}, {"G2OBJ": "peach"}, counts)      # an unexpected object in the TEST file
    t = [dict(base, split="TEST"), dict(other, split="TEST")]
    sel = H.select_arm_rows(t, "test", {"G2OBJ": "G1"}, {"OTHER"}, {"G2OBJ": "s1", "OTHER": "s2"}, {"G2OBJ": "peach", "OTHER": "peach"}, counts)
    assert [g for g, _ in sel] == ["G1", "OL"]                                           # the open-licence object is taken for its volume lines
    with pytest.raises(ValueError, match="split"):
        H.select_arm_rows([base], "test", {"G2OBJ": "G1"}, set(), {"G2OBJ": "s1"}, {"G2OBJ": "peach"}, counts)                   # a DEV row in the TEST file
    with pytest.raises(ValueError, match="scene"):
        H.select_arm_rows([base], "dev", {"G2OBJ": "G2"}, set(), {"G2OBJ": "s9"}, {"G2OBJ": "peach"}, counts)                    # scene differs from the frozen id list
    with pytest.raises(ValueError, match="category"):
        H.select_arm_rows([base], "dev", {"G2OBJ": "G2"}, set(), {"G2OBJ": "s1"}, {"G2OBJ": "cucumber"}, counts)                 # category differs: item_name is never used


def test_empty_arm_cells_are_counted_and_left_out(tmp_path, frozen):
    table = frozen[0]
    objs = synth_objs(table)
    target = objs[3]["id"]
    p = tmp_path / "arms.csv"
    write_arm_csv(p, synth_arm_rows(objs, drop_c2_of=target))
    counts = Counter()
    sel = select(p, objs, counts)
    items = H.h3_items(sel, {o["id"]: o for o in objs}, "s", table, counts)
    assert counts["empty_arm_cells|C2|gt|ip"] == 1 and sum(v for k, v in counts.items() if k.startswith("empty_arm_cells")) == 1
    gone = [it for it in items if it["object"] == target and it["masks"] == "gt" and it["sensor"] == "ip"][0]
    assert gone["arms"]["C2"] is None and gone["arms"]["C1"] is not None
    cells, paired = H.h3_cells(items, [("DEV", ("DEV",))], 200, "s")
    n = {(c["arm"], c["quantity"]): c["n"] for c in cells if c["masks"] == "gt" and c["sensor"] == "ip" and c["line"] == "with_suspect"}
    assert n[("C1", "mass")] == 30 and n[("C2", "mass")] == 29 and n[("C2", "volume")] == 29 and n[("R0", "mass")] == 30
    assert all(c["n"] >= 1 for c in paired)
    long_rows = H.h3_item_rows(items)
    assert not [r for r in long_rows if r["object"] == target and r["masks"] == "gt" and r["sensor"] == "ip" and r["arm"] == "C2"]      # the empty cell has no item row


def test_function_fed_with_an_arm_volume_is_the_frozen_price(tmp_path, frozen):
    table = frozen[0]
    objs = synth_objs(table)
    p = tmp_path / "arms.csv"
    write_arm_csv(p, synth_arm_rows(objs))
    counts = Counter()
    items = H.h3_items(select(p, objs, counts), {o["id"]: o for o in objs}, "dsh", table, counts)
    it = [x for x in items if x["object"] == "syn_apple_1" and x["masks"] == "gt" and x["sensor"] == "ip"][0]
    ref = P.price("apple", it["arms"]["C1"]["vol"], table, "dsh")
    assert it["arms"]["C1"]["mass"] == ref["mass_g"] and it["arms"]["C1"]["kcal_e0"] == ref["kcal_e0"] and it["arms"]["C1"]["density_source"] == "row"
    assert it["name"] == "apple" and it["family"] == "fam0"                              # name and family come from the object, never from the row's item_name
    assert counts["max_rel_diff_true_vol_vs_pool"] == pytest.approx(0.0, abs=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ the whole scoring is deterministic
def run_synthetic(tmp_path, out, frozen):
    table, hw, resid, volerr = frozen
    objs = synth_objs(table)
    p = tmp_path / "arms.csv"
    if not p.exists():
        write_arm_csv(p, synth_arm_rows(objs))
    counts = Counter()
    sel = select(p, objs, counts)
    src, scored = H.h2_standin_split(objs)
    sets = [("DEV", ("DEV",))]
    res = H.compute(objs, table, hw, resid, volerr, sel, sets, sets, "DEV", "s", src, scored, "synthetic", 200, counts, False)
    meta = {"together": "DEV", "B": 200, "sets_h1": sets, "sets_h3": sets}
    return res, H.write_outputs(out, res, H.NOTICE_DRY, meta, {"mode": "synthetic", "counts": dict(counts), "written_at_utc": "x", "seconds": 0})


def test_two_runs_are_byte_identical_and_the_independent_check_agrees(tmp_path, frozen):
    res1, h1 = run_synthetic(tmp_path, tmp_path / "o1", frozen)
    res2, h2 = run_synthetic(tmp_path, tmp_path / "o2", frozen)
    assert {k: v for k, v in h1.items() if k != "run.json"} == {k: v for k, v in h2.items() if k != "run.json"}
    for f in (tmp_path / "o1").iterdir():
        assert f.read_bytes() == (tmp_path / "o2" / f.name).read_bytes() or f.name == "run.json"
    first = (tmp_path / "o1" / "h1_cells.csv").read_text().splitlines()[0]
    assert first == f"# {H.NOTICE_DRY}" and json.loads((tmp_path / "o1" / "endpoints.json").read_text())["notice"] == H.NOTICE_DRY
    assert (tmp_path / "o1" / "tables.md").read_text().splitlines()[0] == f"# {H.NOTICE_DRY}"
    assert set(h1) == {"h1_objects.csv", "h1_cells.csv", "h1_categories.csv", "h2_objects.csv", "h2_summary.json", "h3_items.csv", "h3_cells.csv", "h3_paired.csv", "h4_coverage.csv",
                       "endpoints.json", "tables.md", "tables.json", "run.json"}
    cp = subprocess.run([sys.executable, "-I", str(INDEP), "--out", str(tmp_path / "o1")], capture_output=True, text=True)
    assert cp.returncode == 0 and " 0 mismatches" in cp.stdout, cp.stdout[-800:]
    # a changed number in an item file is found by the independent check
    f = tmp_path / "o1" / "h3_items.csv"
    lines = f.read_text().splitlines(True)
    cols = lines[1].rstrip("\n").split(",")
    k = cols.index("mass_g")
    j = next(i for i in range(2, len(lines)) if lines[i].split(",")[k] != "")
    parts = lines[j].rstrip("\n").split(",")
    parts[k] = str(float(parts[k]) * 1.5)
    lines[j] = ",".join(parts) + "\n"
    f.write_text("".join(lines))
    cp2 = subprocess.run([sys.executable, "-I", str(INDEP), "--out", str(tmp_path / "o1")], capture_output=True, text=True)
    assert cp2.returncode == 1 and "MISMATCH" in cp2.stdout


def test_endpoints_are_the_named_cells(tmp_path, frozen):
    res, _ = run_synthetic(tmp_path, tmp_path / "o1", frozen)
    ep = res["endpoints"]
    p1 = [c for c in res["h1_cells"] if c["group"] == "DEV" and c["line"] == "primary" and c["kind"] == "all" and c["measure"] == "mass"][0]
    assert ep["P1"]["cell"]["median_ape"] == p1["median_ape"] and ep["P1"]["cell"]["n"] == 29                      # 30 objects, one suspect
    for s in H.SENSORS:
        c = [x for x in res["h3_cells"] if x["group"] == "DEV" and x["line"] == "primary" and x["masks"] == "gt" and x["sensor"] == s and x["arm"] == "C1" and x["quantity"] == "kcal_e0"][0]
        assert ep["P2"]["cells"][s]["median_ape"] == c["median_ape"]
    p3 = [r for r in res["h4"] if r["basis"] == "true volume" and r["line"] == "primary" and r["quantity"] == "mass"][0]
    assert ep["P3"]["cell"]["share"] == p3["share"] and 0.0 <= p3["share"] <= 1.0 and set(ep) == {"P1", "P2", "P3", "planner_expectation"}
    md = H.render_md(res, None, {"together": "DEV", "B": 200, "sets_h1": [("DEV", ("DEV",))], "sets_h3": [("DEV", ("DEV",))]})
    assert md.index("Primary endpoints") < md.index("## H1") < md.index("## H2") < md.index("## H3") < md.index("## H4")
    conv = [r for r in res["h4"] if r["basis"].startswith("C1 T0 gt") and r["quantity"] == "mass" and r["line"] == "primary"]
    assert len(conv) == 2 and all(r["h"] is not None and r["h"] > 0.2 for r in conv)


def test_conv_halfwidth_uses_the_frozen_arm_errors(frozen):
    table, hw, resid, volerr = frozen
    for s in H.SENSORS:
        L = volerr[("C1", s, "gt")]
        assert len(L) == 46
        h = H.conv_h(hw, resid, volerr, s, "mass", "shipped rule")
        col = hw["half_widths"]["mass|shipped rule"]["residual_column"]
        assert col == "r_mass_new" and h == P.conv_halfwidth(L, resid[col], 0.8) and h > 0
        assert H.conv_h(hw, resid, volerr, s, "kcal_e0", "shipped rule") == P.conv_halfwidth(L, resid["r_kcal_e0_new"], 0.8)
    assert P.conv_halfwidth([0.0], resid["r_mass_new"], 0.8) == pytest.approx(hw["half_widths"]["mass|shipped rule"]["h"], rel=1e-12)     # with no volume error: the stage's own


# ------------------------------------------------------------------------------------------------------------------------------ the REAL-mode code path on a synthetic world
def make_world(tmp_path):
    """A fake pool, fake split, fake id list and fake arm-volume files.  The objects carry TEST names (bagel, tomato, avocado), so the lifted guard is really needed."""
    def rec(i, cat, name, vol, dens):
        mass = vol * dens
        return {"id": i, "category": cat, "name": name, "mass_g": mass, "volume_ml": vol, "kcal": mass * 2.5, "protein_g": 3.0, "fat_g": 1.0, "carb_g": 20.0, "fndds_code": 12345,
                "density_g_ml": dens, "mass_suspect": False, "status": "ok", "source": "fake"}

    plan = {"G1": [("Bagel", "bagel", 2), ("Tomato", "tomato", 2), ("Avocado", "avocado", 2)], "G2": [("Peach", "peach", 3), ("Cucumber", "cucumber", 3)],
            "G3": [("Bagel", "bagel", 4), ("Tomato", "tomato", 4)]}
    recs, meshes, n = [], [], 0
    ids = {"G1": [], "G2": [], "G3": [], "OL": [], "h2_categories": ["Bagel", "Tomato"]}
    for g, lst in plan.items():
        for cat, name, k in lst:
            for j in range(k):
                n += 1
                oid, vol, dens = f"fake_{g}_{cat}_{j}", 80.0 + 13.0 * n, 0.35 + 0.04 * (n % 7)
                recs.append(rec(oid, cat, name, vol, dens))
                split = "test" if g != "G3" and j % 2 == 0 else "train"
                meshes.append({"id": oid, "category": cat, "split": split, "name": name})
                ent = {"id": oid, "category": cat, "pool_split": split}
                if g != "G3":
                    ent.update(easy_category=name, scene_id=f"s99{n:04d}")
                ids[g].append(ent)
    ids["OL"].append({"id": "fake_OL_lychee", "category": None, "easy_category": "lychee", "pool_split": None, "scene_id": "s990999"})
    recs += [rec("decoy_1", "Decoy", "decoy", 100.0, 0.5), rec("decoy_2", "Decoy", "decoy", 100.0, 0.5)]          # on the pool but on no list: must never be returned
    (tmp_path / "pool.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    (tmp_path / "split.json").write_text(json.dumps({"meshes": meshes, "families": []}))
    (tmp_path / "ids.json").write_text(json.dumps(ids))
    vol_of = {r["id"]: r["volume_ml"] for r in recs}

    def arm_rows(entries, split):
        rows = []
        for e in entries:
            vol = vol_of.get(e["id"], 50.0)
            for sensor in H.SENSORS:
                for masks in H.MASKS:
                    r = {c: "" for c in H.ARM_HEADER.split(",")}
                    r.update(scene=e["scene_id"], object=e["id"], category=e["easy_category"], split=split, item_id="1", gt_id="1", capture="T0", sensor=sensor, rung="B", masks=masks,
                             true_vol_ml=repr(vol), C1=repr(vol * 0.97), C2=repr(vol * 0.93), R0=repr(vol * 1.02), R1=repr(vol * 0.90), item_name="food")
                    rows.append(r)
        return rows

    other = [{"id": "dev_other_1", "easy_category": "apple", "scene_id": "s980001"}]
    write_arm_csv(tmp_path / "test_rows.csv", arm_rows(ids["G1"] + ids["OL"], "TEST"))
    write_arm_csv(tmp_path / "dev_rows.csv", arm_rows(ids["G2"] + other, "DEV"))
    return ids


def test_real_mode_end_to_end_on_a_synthetic_world(tmp_path, monkeypatch, frozen):
    ids = make_world(tmp_path)
    (tmp_path / "f1.txt").write_text("a")
    d = tmp_path / "results" / "par_kcal" / "frozen"
    d.mkdir(parents=True)
    (d / "FREEZE.json").write_text(json.dumps({"files": {"f1.txt": H.sha256_file(tmp_path / "f1.txt")}}))
    vf = H.validate_freeze(root=tmp_path, required=())
    monkeypatch.setattr(H, "ROOT", tmp_path)
    monkeypatch.setattr(H, "HELDOUT_IDS", tmp_path / "ids.json")
    monkeypatch.setattr(H, "POOL_INDEX", tmp_path / "pool.jsonl")
    monkeypatch.setattr(H, "SPLIT_V2", tmp_path / "split.json")
    monkeypatch.setattr(H, "validate_freeze", lambda: vf)
    monkeypatch.setattr(H, "verify_pipeline", lambda rec: {"all_match": True, "stub": "tested separately"})
    E100.check_name("apple")
    guard_before = E100._GUARD["g"]
    out = tmp_path / "out"
    rc = H.main(["run", "--event", "--freeze-commit", "abc1234", "--test-rows", str(tmp_path / "test_rows.csv"), "--dev-rows", str(tmp_path / "dev_rows.csv"), "--out", str(out), "--boot", "200"])
    assert rc == 0
    assert E100._GUARD["g"] is guard_before
    with pytest.raises(ValueError):
        E100.check_name("bagel")                                                          # the guard is back after the scoring
    run = json.loads((out / "run.json").read_text())
    assert run["mode"] == "real" and run["freeze_commit_given"] == "abc1234" and run["freeze_json_sha256"] == vf.sha256 and "notice" not in run
    assert run["counts"]["h1_every_mode_equals_S"] is True and run["counts"]["objects"] == {"G1": 6, "G2": 6, "G3": 8}                   # the decoys were never read into objects
    assert run["counts"]["G1_objects_without_rows"] == [] and run["counts"]["G2_objects_without_rows"] == [] and run["counts"]["rows_ignored_other_objects"] == 4
    h1 = list(csv.DictReader(open(out / "h1_objects.csv", newline="")))                   # no notice line in a real run
    assert len(h1) == 20 and {r["fn_mode"] for r in h1} == {"dsh"} and {r["density_source"] for r in h1} == {"shipped rule"}
    assert all(r["mass_fn"] == r["mass_s"] == r["mass_dsh"] == r["mass_d"] for r in h1) and not any(r["id"].startswith("decoy") for r in h1)
    cells = list(csv.DictReader(open(out / "h1_cells.csv", newline="")))
    assert {c["group"] for c in cells} == {"G1", "G2", "G1+G2", "G3"}
    h2 = list(csv.DictReader(open(out / "h2_objects.csv", newline="")))
    assert {r["category"] for r in h2} == {"Bagel", "Tomato"} and len(h2) == 4 and all(r["n_rows"] == "4" for r in h2)       # G1 objects of the G3 categories only
    assert json.loads((out / "h2_summary.json").read_text())["scored_objects_without_a_row"] == []
    h3c = list(csv.DictReader(open(out / "h3_cells.csv", newline="")))
    assert {c["quantity"] for c in h3c if c["group"] == "OL"} == {"volume"} and {c["group"] for c in h3c} == {"G1", "G2", "G1+G2", "OL"}
    items = list(csv.DictReader(open(out / "h3_items.csv", newline="")))
    assert {r["group"] for r in items} == {"G1", "G2", "OL"} and not any(r["object"] == "dev_other_1" for r in items) and not any(r["name"] == "food" for r in items)
    ep = json.loads((out / "endpoints.json").read_text())
    assert ep["P1"]["cell"]["n"] == 12 and ep["P3"]["cell"]["n"] == 12 and set(ep["P2"]["cells"]) == {"ip", "v3b"} and ep["P1"]["cell"]["n_fam"] == 5
    cp = subprocess.run([sys.executable, "-I", str(INDEP), "--out", str(out)], capture_output=True, text=True)
    assert cp.returncode == 0 and " 0 mismatches" in cp.stdout, cp.stdout[-800:]
    # a second scoring of the same inputs is byte-identical (run.json carries the time)
    out2 = tmp_path / "out2"
    assert H.main(["run", "--event", "--freeze-commit", "abc1234", "--test-rows", str(tmp_path / "test_rows.csv"), "--dev-rows", str(tmp_path / "dev_rows.csv"), "--out", str(out2),
                   "--boot", "200"]) == 0
    for f in out.iterdir():
        assert f.read_bytes() == (out2 / f.name).read_bytes() or f.name == "run.json"
    # an unexpected object in the TEST rows stops the scoring, and the guard is restored even then
    bad = list(csv.reader(open(tmp_path / "test_rows.csv", newline="")))
    row = list(bad[1])
    row[bad[0].index("object")] = "not_a_g1_object"
    with open(tmp_path / "test_rows_bad.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(bad + [row])
    with pytest.raises(ValueError, match="neither in G1"):
        H.main(["run", "--event", "--freeze-commit", "abc1234", "--test-rows", str(tmp_path / "test_rows_bad.csv"), "--dev-rows", str(tmp_path / "dev_rows.csv"), "--out",
                str(tmp_path / "out3"), "--boot", "200"])
    assert E100._GUARD["g"] is guard_before
    # an id outside the frozen lists cannot be read from the pool, and a held-out id cannot enter a dry run's loader call
    recs = H.read_pool_records(tmp_path / "pool.jsonl", ["fake_G1_Bagel_0"], H.all_pool_ids(ids))
    assert [r["id"] for r in recs] == ["fake_G1_Bagel_0"]
    with pytest.raises(PermissionError):
        H.read_pool_records(tmp_path / "pool.jsonl", ["decoy_1"], H.all_pool_ids(ids))


def test_verify_pipeline_against_the_record_of_stage_k0a():
    g = json.loads((ROOT / "results" / "par_kcal" / "k0a" / "gates.json").read_text())
    rec = {"pipeline": {"fingerprint": g["fingerprint"]["expected"], "data_sha256": {h["path"]: h["expected_sha256"] for h in g["hash_checks"]}}}
    out = H.verify_pipeline(rec)                                                          # the live fingerprint and data files equal the frozen configuration
    assert out["all_match"] and out["fingerprint"]["match"] and len(out["data"]) == 4
    bad = {"pipeline": {"fingerprint": "0" * 64, "data_sha256": rec["pipeline"]["data_sha256"]}}
    with pytest.raises(H.FreezeError, match="frozen pipeline differs"):
        H.verify_pipeline(bad)
    bad2 = {"pipeline": {"fingerprint": rec["pipeline"]["fingerprint"], "data_sha256": dict(rec["pipeline"]["data_sha256"], **{"data/nutrition_local.csv": "0" * 64})}}
    with pytest.raises(H.FreezeError, match="frozen pipeline differs"):
        H.verify_pipeline(bad2)
    with pytest.raises(H.FreezeError):
        H.verify_pipeline({})                                                             # a FREEZE.json without the pipeline record is refused
