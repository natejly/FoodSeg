"""eval.namer2_score (docs/NAMER2.md 0.2, 0.6, 0.8): from the arms' output files to the per-row names, the FIT tables, the selection and the HOLD scoring.

Offline.  Pure tests (the shared bootstrap against numpy and the scorer's boot1, select_arms on planted per-plate values), synthetic collector tables (a planted set with HOLD rows), the real val and dev
tables with synthetic arm files in a temporary NM2 (K.NM2 is redirected; no real NM2 file is read except the instance tables copied for the oracles, none is written): an arm that never changes a name, that
returns A5's name, that answers 'none' everywhere equals N0 to the last bit; an arm that returns the true name reaches 100 % exact and the plate values of O2; coverage of a plate subset; the HOLD rows never
enter a FIT table; hold refuses without a committed selection; the identity gate (check (c) under amendment A1)."""
from __future__ import annotations

import copy
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from eval import cropname_core as CC
from eval import frozen_score as FS
from eval import name_judge as NJ
from eval import namer2_core as K
from eval import namer2_judge as NJJ
from eval import namer2_price as P
from eval import namer2_score as S

REPO = Path(__file__).resolve().parents[2]
REAL_NM2 = K.NM2                                         # captured before any test redirects it


# ------------------------------------------------------------------------------------------------------------------------------ fixtures and helpers
@pytest.fixture(autouse=True)
def _isolated(monkeypatch, tmp_path):
    """No test reads or writes the real NM2: K.NM2 (read at call time by namer2_score) points into the test's temporary directory.  setup_pricing writes os.environ and process-wide pipeline state; both
    come back after each test."""
    for k in ("KCAL_FALLBACK_CACHE", "NAMING_MODEL", "OPENAI_BASE_URL"):
        monkeypatch.setenv(k, "placeholder")
    monkeypatch.delenv("NAMER2_NM2", raising=False)
    monkeypatch.setattr(K, "NM2", tmp_path / "nm2")
    yield
    from foodscan import kcal_fallback as KF
    P._STATE.clear()
    KF.reset()


def write_cache(path, entries: dict[str, str] | None = None):
    """A kcal fallback cache in the pipeline's own format: {name or 'name|repair': raw answer}."""
    from foodscan import kcal_fallback as KF
    ent = {}
    for key, raw in (entries or {}).items():
        name, _, variant = key.partition("|")
        ent[KF.cache_key(KF.DEFAULT_MODEL, name, variant)] = {"raw": raw}
    path.write_text(json.dumps({"prompt_version": KF.PROMPT_VERSION, "entries": ent}))
    return path


@pytest.fixture()
def cache(tmp_path):
    """An empty fallback cache: every name of these tests has a table row (a name that has none is 'missing')."""
    return write_cache(tmp_path / "cache.json")


def quiet_boot(B: int = 300) -> S.Boot:
    return S.Boot(B)


def write_out(arm: str, sname: str, recs: list[dict]) -> Path:
    p = S.out_path(arm, sname)
    K.write_jsonl(p, recs)
    return p


def rec(sname, scene, inst, arm, status="ok", choice=None, names=None, **kw):
    r = {"set": sname, "scene": scene, "inst": str(inst), "arm": arm, "status": status, "choice": choice, "names": names, "list": None, "pt": 0, "ct": 0, "usd": None}
    r.update(kw)
    return r


def plant_identity(out, sname: str, table: P.SetTables, a="PASS", b="PASS", c="PASS", c_extra=None, sha=None, error=None) -> Path:
    """An identity file in the shape namer2_price writes, with the sha of the table it 'read'."""
    d = {"set": sname, "status": "PASS", "a": {"status": a}, "b": {"status": b}, "c": {"status": c, "failing": [], "failing_rows": 0, **(c_extra or {})},
         "tables": {"kcal_inputs": {"path": str(table.paths["kcal_inputs"]), "sha256_16": sha or P._sha(table.paths["kcal_inputs"])}}}
    if error:
        d["error"] = error
    p = Path(out) / "identity" / f"identity_{sname}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d))
    return p


# ---- a planted collector set
def srow(scene, gid, true, n0, *, a5=None, family="Taco", found=1, tk=100.0, pk=80.0, kcal_pop=1, kind="pile", vol=100.0, inst=None):
    """One FROZEN1 scored row of a collector table (strings, as in kcal_inputs.csv); a5 defaults to the N0 name, the instance to the gid; a missed item (found 0) has no predicted item and no link."""
    return {"arm": "FROZEN1", "role": "scored", "scene": scene, "gid": str(gid), "found": str(found), "pred_item": str(gid) if found else "", "volume_envelope_ml": "120" if found else "",
            "pred_volume_ml": str(vol) if found else "", "mass_volume_ml": str(vol) if found else "", "footprint_cm2": "30", "height_mm": "20", "pred_kind": kind,
            "pred_name": n0 if found else "", "true_name": true, "true_volume_ml": str(vol), "true_mass_g": str(tk / 2), "true_kcal": str(tk), "pred_mass_g": str(pk / 2) if found else "",
            "pred_kcal": str(pk) if found else "", "family": family, "a5_inst": (str(gid) if inst is None else str(inst)) if found else "", "a5_name": ((n0 if a5 is None else a5) if found else ""),
            "kcal_pop": str(kcal_pop)}


def xrow(scene, pk=30.0):
    return {"arm": "FROZEN1", "role": "extra", "scene": scene, "gid": "", "found": "", "pred_item": "9", "volume_envelope_ml": "50", "pred_volume_ml": "50", "mass_volume_ml": "50", "footprint_cm2": "10",
            "height_mm": "10", "pred_kind": "pile", "pred_name": "rice", "true_name": "", "true_volume_ml": "", "true_mass_g": "", "true_kcal": "", "pred_mass_g": str(pk / 2), "pred_kcal": str(pk),
            "family": "", "a5_inst": "", "a5_name": "", "kcal_pop": ""}


def write_set(root: Path, rows: list[dict], extras: list[dict] | None = None, tag: str = "set") -> tuple[Path, Path]:
    """The collector directory (kcal_inputs.csv, kcal_scenes.csv) and the published directory (rows_items.csv, rows_scenes.csv, summary.json) of a planted set."""
    cd, pd = root / tag / "collect", root / tag / "pub"
    cd.mkdir(parents=True, exist_ok=True)
    pd.mkdir(parents=True, exist_ok=True)
    allrows = rows + (extras or [])
    cols = sorted({k for r in allrows for k in r})
    with open(cd / "kcal_inputs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(allrows)
    scenes = {}
    for r in rows:
        scenes.setdefault(r["scene"], r["kcal_pop"])
    for name, data in (("kcal_scenes.csv", [{"arm": "FROZEN1", "scene": sc, "kcal_pop": kp, "kcal_ok": "1"} for sc, kp in scenes.items()]),
                       ("rows_items.csv", [{"arm": "FROZEN1", "scene": r["scene"], "gid": r["gid"], "exact": "0", "price": "0"} for r in rows]),
                       ("rows_scenes.csv", [{"arm": "FROZEN1", "scene": sc, "kcal_pop": kp, "tot_k_ape": "1.0"} for sc, kp in scenes.items()])):
        d = cd if name == "kcal_scenes.csv" else pd
        with open(d / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=sorted(data[0]))
            w.writeheader()
            w.writerows(data)
    (pd / "summary.json").write_text(json.dumps({"B": 10, "absolute": {}}))
    return cd, pd


def synth_set(root: Path, sname: str = "val", tag: str | None = None):
    """Plates: A (g1 true kiwi, N0 apple; g2 true rice, N0 rice; one extra), B (g1 true pizza, N0 bread, A5 toast), C (not in the kcal population: true banana, N0 banana), D (g1 orange; g2 missed)."""
    rows = [srow("A", 1, "kiwi", "apple", tk=100, pk=80), srow("A", 2, "rice", "rice", tk=200, pk=190), srow("B", 1, "pizza", "bread", a5="toast", tk=300, pk=150),
            srow("C", 1, "banana", "banana", tk=90, pk=90, kcal_pop=0), srow("D", 1, "orange", "orange", tk=60, pk=60), srow("D", 2, "tomato", "", found=0, tk=40)]
    for r in rows:
        if r["scene"] == "D":
            r["kcal_pop"] = "1"
    cd, pd = write_set(root, rows, [xrow("A")], tag=tag or sname)
    return S.load_table(sname, cd, pd), cd, pd


def world_of(tables: dict, cache) -> S.World:
    P.setup_pricing(cache)
    return S.World(tables, Path(cache))


def ape(pred: float, true: float) -> float:
    return 100.0 * abs(pred / true - 1.0)


# ------------------------------------------------------------------------------------------------------------------------------ constants and parsing
def test_arm_constants_match_the_shared_core():
    assert set(S.SELECTABLE) == set(K.ARMS) and len(S.SELECTABLE) == 7
    assert set(S.OPEN_ONLY) == {a for a, v in K.ARMS.items() if v[2] == "open"} == {"N1", "N5", "X1", "X2"}
    assert set(S.PAID) == {a for a, v in K.ARMS.items() if v[2] == "api"}
    assert S.ARM_ORDER[0] == "N0" and set(S.ARM_ORDER) == {"N0", *S.ORACLES, *S.SELECTABLE} and set(S.ARM_DESC) == set(S.ARM_ORDER)
    assert S.B_DEFAULT == 10000 and K.SEED_BOOT == 20261205


def test_parse_arms_and_pairs():
    assert S.parse_arms(["N1,N2", "X1", "N1"]) == ["N1", "N2", "X1"]
    assert S.parse_arms(["N0", "O2"], allow_n0=False) == ["O2"]
    with pytest.raises(ValueError):
        S.parse_arms(["N1,N9"])
    assert S.parse_kv(["sealed=/a/b", "train=/c"]) == {"sealed": "/a/b", "train": "/c"}
    with pytest.raises(ValueError):
        S.parse_kv(["sealed"])


# ------------------------------------------------------------------------------------------------------------------------------ arm names
def test_free_arm_name_is_the_choice_or_the_first_name_and_only_ok_records_count():
    # the open runner writes choice = the first name, the API runner writes only `names`
    assert S.arm_name_of("X2", rec("val", "s", 1, "X2", choice="Kiwi", names=["Kiwi", "apple"])) == "Kiwi"
    assert S.arm_name_of("N3", rec("val", "s", 1, "N3", choice=None, names=["pear", "apple"])) == "pear"
    assert S.arm_name_of("N3", rec("val", "s", 1, "N3", choice=None, names=[])) is None
    assert S.arm_name_of("N1", rec("val", "s", 1, "N1", choice="rice")) == "rice"
    assert S.arm_name_of("N1", rec("val", "s", 1, "N1", choice=None, names=["pear"])) is None          # a chooser arm has no first free name
    for st in ("none", "bad", "error"):
        assert S.arm_name_of("N1", rec("val", "s", 1, "N1", status=st, choice="rice")) is None
    assert S.arm_name_of("N1", None) is None and S.arm_name_of("N1", rec("val", "s", 1, "N1", choice="  ")) is None


def test_read_arm_takes_the_last_record_and_checks_set_and_arm(tmp_path):
    assert S.read_arm("N1", "val") is None                                       # not run
    write_out("N1", "val", [rec("val", "s1", 1, "N1", status="error"), rec("val", "s1", 2, "N1", choice="rice"), rec("val", "s1", 1, "N1", choice="kiwi")])
    got = S.read_arm("N1", "val")
    assert set(got) == {("s1", "1"), ("s1", "2")} and got[("s1", "1")]["choice"] == "kiwi" and got[("s1", "1")]["status"] == "ok"
    write_out("N2", "val", [rec("dev", "s1", 1, "N2", choice="rice")])
    with pytest.raises(ValueError):
        S.read_arm("N2", "val")
    write_out("N3", "val", [rec("val", "s1", 1, "N1", choice="rice")])
    with pytest.raises(ValueError):
        S.read_arm("N3", "val")


def test_oracle_names_on_a_planted_list(cache):
    P.setup_pricing(cache)
    lst = ["apple", "pears", "white rice", "kiwi", "banana"]
    row = {"true_name": "Kiwi"}
    assert S.oracle_name("O1", row, lst) == "kiwi" and S.oracle_name("O1p", row, lst) == "kiwi" and S.oracle_name("O2", row, lst) == "Kiwi"
    # the true name is not in the list: O1 has nothing to choose, O1p takes the first price-equivalent entry (an exact entry anywhere beats it)
    assert CC.match_level("pears", "pear")["exact"] and not CC.match_level("white rice", "pear")["price"]
    assert S.oracle_name("O1", {"true_name": "pear"}, lst) == "pears"            # exact level: pears == pear after the scorer's normalisation
    row = {"true_name": "cooked rice"}
    pe = next((e for e in lst if CC.match_level(e, "cooked rice")["price"]), None)
    assert S.oracle_name("O1", row, lst) is None and S.oracle_name("O1p", row, lst) == pe
    assert S.oracle_name("O1", {"true_name": "tomato"}, lst) is None
    assert S.oracle_name("O1p", {"true_name": "tomato"}, ["kiwi"]) == next((e for e in ["kiwi"] if CC.match_level(e, "tomato")["price"]), None)
    assert S.oracle_name("O1", row, None) is None and S.oracle_name("O1p", row, None) is None


def test_oracle_arms_read_the_instance_lists_and_need_no_arm_file(tmp_path, cache):
    t, cd, pd = synth_set(tmp_path)
    w0 = world_of({"val": t}, cache)
    assert w0.lists == {"val": None}                                                                          # no instance table: the list oracles cover nothing, O2 needs none
    rows = S.name_rows(w0, "O1", "val")
    assert [r["covered"] for r in rows if r["renamable"]] == [0, 0, 0, 0, 0] and all(r["new_name"] == r["n0_name"] for r in rows)
    assert [r["new_name"] for r in S.name_rows(w0, "O2", "val") if r["changed"]] == ["kiwi", "pizza"] and all(r["status"] == "oracle" for r in S.name_rows(w0, "O2", "val") if r["renamable"])
    K.write_jsonl(S.nm2() / "data" / "val" / "instances.jsonl", [
        {"set": "val", "scene": "A", "inst": "1", "list10": ["apple", "pear", "Kiwi"]}, {"set": "val", "scene": "A", "inst": "2", "list10": ["rice"]},
        {"set": "val", "scene": "B", "inst": "1", "list10": ["toast", "bread", "salad"]}, {"set": "val", "scene": "C", "inst": "1", "list10": ["banana"]}])        # D / 1 has no instance row
    w = S.World({"val": t}, cache)
    o1 = {(r["scene"], r["gid"]): r for r in S.name_rows(w, "O1", "val")}
    assert o1[("A", 1)]["new_name"] == "Kiwi" and o1[("A", 1)]["changed"] == 1 and o1[("A", 1)]["arm_name"] == "Kiwi" and o1[("A", 1)]["covered"] == 1      # the list entry equal to the true name
    assert o1[("B", 1)]["changed"] == 0 and o1[("B", 1)]["arm_name"] == "" and o1[("B", 1)]["covered"] == 1                                        # pizza is not in B's list: N0 stays
    assert o1[("D", 1)]["covered"] == 0 and S.covered_plates(list(o1.values())) == {"A", "B", "C"}                                                  # an instance without a list row is not covered
    o1p = {(r["scene"], r["gid"]): r for r in S.name_rows(w, "O1p", "val")}
    exp = next((e for e in ["toast", "bread", "salad"] if CC.match_level(e, "pizza")["price"]), None)
    assert o1p[("B", 1)]["arm_name"] == (exp or "")
    if exp:                                                                                                    # the row rule applies to the oracle choosers: A5 said toast, so 'toast' keeps N0's name
        assert o1p[("B", 1)]["changed"] == int(CC.norm_name(exp) != CC.norm_name("toast"))
    R = S.compute(w, S.ORACLES, ["val"], "fit", judge=False, boot=quiet_boot())
    assert R["arms"]["O1"]["covered"]["val"]["covered_plates"] == 3 and R["arms"]["O2"]["covered"]["val"]["covered_plates"] == 4


def test_the_nm2_root_can_be_set_through_the_environment(tmp_path, monkeypatch):
    other = tmp_path / "other_nm2"
    monkeypatch.setenv("NAMER2_NM2", str(other))
    assert S.nm2() == other and S.out_path("N1", "val") == other / "out" / "N1" / "val.jsonl" and S.scored_dir() == other / "scored" and S.default_collect_dir("sealed") == other / "collect" / "sealed"
    monkeypatch.delenv("NAMER2_NM2")
    assert S.nm2() == K.NM2 == tmp_path / "nm2"


# ------------------------------------------------------------------------------------------------------------------------------ the shared bootstrap
def test_bootstrap_is_numpy_default_rng_with_the_declared_seed_and_deterministic():
    v = np.random.default_rng(3).normal(25, 8, 61)
    B = 2000
    b = S.Boot(B)
    got = b.median(v)
    ix = np.random.default_rng(20261205).integers(0, len(v), size=(B, len(v)))      # docs/NAMER2.md 0.1: seed 20261205, plate = cluster
    d = np.median(v[ix], axis=1)
    assert got == (float(np.median(v)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))
    assert S.Boot(B).median(v) == got and S.Boot(B).median(v.copy()) == got        # deterministic, a fresh object gives the same draws
    assert b.idx(61) is b.idx(61) and np.array_equal(b.idx(61), ix)                # one set of draws per plate count, cached
    assert not np.array_equal(S.Boot(B, seed=7).idx(61), b.idx(61)) and S.Boot(B, seed=7).seed == 7           # another seed, other draws (a median's interval can coincide: the draws are what is compared)


def test_bootstrap_statistic_is_the_scorers_boot1_and_boot2(monkeypatch):
    v = np.random.default_rng(5).normal(30, 9, 40)
    w = v - np.abs(np.random.default_rng(6).normal(3, 2, 40))
    b0 = S.Boot(1000, seed=0)                                                         # the scorer draws with default_rng(0): same statistic, same numbers
    labels = np.array([f"{i:03d}" for i in range(40)], object)                       # one cluster per plate, labels that sort like the plates
    assert b0.median(v) == FS.boot1(v, labels, np.median, 1000)
    d = FS.boot2(w, v, labels, np.median, 1000)
    assert b0.diff(w, v) == (d["point"], d["lo"], d["hi"])


def test_paired_difference_uses_the_same_draws_and_is_zero_against_itself():
    v = np.random.default_rng(1).normal(25, 8, 50)
    w = v - 2.0
    b = quiet_boot(500)
    assert b.diff(v, v) == (0.0, 0.0, 0.0)
    assert b.diff(w, v) == pytest.approx((-2.0, -2.0, -2.0))                          # same plates, same draws: a constant shift has no spread
    assert b.diff([], []) is None and b.median([]) is None and b.ratio([], []) is None
    k, n = np.array([1.0, 0.0, 2.0, 1.0]), np.array([2.0, 1.0, 2.0, 1.0])
    r = b.ratio(k, n)
    ix = b.idx(4)
    d = k[ix].sum(1) / n[ix].sum(1)
    assert r == (float(k.sum() / n.sum()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))


# ------------------------------------------------------------------------------------------------------------------------------ qualification and selection on planted per-plate values
def keys_of(nv: int = 40, nd: int = 20) -> list[tuple]:
    return [("val", f"v{i:03d}") for i in range(nv)] + [("dev", f"d{i:03d}") for i in range(nd)]


def vals(keys, fn) -> dict:
    return {S.key_str(k): float(fn(k)) for k in keys}


N0_30 = lambda k: 30.0                                                                   # noqa: E731  (constant: every difference below is exact)


def planted(**arms):
    """values for select_arms: N0 = 30 on every plate of keys_of(); each arm = (function of the key, subset of keys or None)."""
    ks = keys_of()
    out = {"N0": vals(ks, N0_30)}
    for a, spec in arms.items():
        fn, sub = spec if isinstance(spec, tuple) else (spec, None)
        out[a] = vals([k for k in ks if sub is None or k in sub], fn)
    return out


def test_qualify_needs_the_upper_end_below_zero_and_no_set_above_plus_two():
    b = quiet_boot()
    ks = keys_of()
    n0 = {k: 30.0 for k in ks}
    q = S.qualify({k: 20.0 for k in ks}, n0, b)                                          # -10 everywhere
    assert q["qualifies"] and q["pooled_upper_below_0"] and q["sets_within_tol"] and q["pooled_diff"] == pytest.approx([-10.0, -10.0, -10.0]) and q["n_plates"] == 60
    assert not S.qualify({k: 30.0 for k in ks}, n0, b)["qualifies"]                       # no change: the upper end is 0, not below 0
    q = S.qualify({k: 31.0 for k in ks}, n0, b)
    assert not q["qualifies"] and not q["pooled_upper_below_0"] and q["worst_set_diff"] == pytest.approx(1.0)
    # a set above +2.0 (point value) disqualifies, exactly +2.0 does not
    bad = {k: (20.0 if k[0] == "val" else 32.5) for k in ks}
    q = S.qualify(bad, n0, b)
    assert q["pooled_upper_below_0"] and not q["sets_within_tol"] and not q["qualifies"] and q["per_set"]["dev"]["diff"] == pytest.approx(2.5) and q["per_set"]["val"]["n"] == 40
    edge = {k: (20.0 if k[0] == "val" else 32.0) for k in ks}
    q = S.qualify(edge, n0, b)
    assert q["per_set"]["dev"]["diff"] == pytest.approx(2.0) and q["sets_within_tol"] and q["qualifies"]
    assert S.qualify({}, n0, b)["qualifies"] is False
    with pytest.raises(ValueError):
        S.qualify({("val", "zzz"): 1.0}, n0, b)


def test_select_arm_that_qualifies_is_selected():
    sel = S.select_arms(planted(N1=lambda k: 20.0), {"B": 300})
    assert sel["decision"] == "open_only_selected" and sel["selected"] == "N1" and sel["qualifying"] == ["N1"] and sel["best_arm"] == "N1" and sel["best_open_arm"] == "N1"
    assert sel["arms"]["N1"]["qualifies"] and sel["arms"]["N1"]["open_only"] and not sel["arms"]["N1"]["paid"] and sel["common_plates"] == 60
    assert sel["selectable_not_scored"] == ["N2", "N3", "N4", "N5", "X1", "X2"] and sel["B"] == 300 and sel["seed"] == K.SEED_BOOT
    assert sel["paid_adds"] is None and "Open-only arm N1 is selected" in sel["text"] and "multiplicity" in sel["text"]
    assert sel["medians_on_common_plates"] == {"N0": 30.0, "N1": 20.0}


def test_select_arm_that_does_not_qualify_leaves_n0():
    for fn in (lambda k: 31.0, lambda k: 30.0):                                              # worse, and unchanged (upper end 0 is not below 0)
        sel = S.select_arms(planted(N1=fn, N2=fn), {"B": 300})
        assert sel["decision"] == "n0_stays" and sel["selected"] == "N0" and sel["qualifying"] == [] and sel["best_arm"] is None and "N0 stays" in sel["text"]
    assert S.select_arms(planted(), {"B": 300})["decision"] == "n0_stays"                  # nothing scored at all


def test_select_two_point_set_rule_in_the_selection():
    over = lambda k: 20.0 if k[0] == "val" else 32.5                                          # pooled upper < 0, dev +2.5
    on_edge = lambda k: 20.0 if k[0] == "val" else 32.0                                       # dev exactly +2.0
    assert S.select_arms(planted(N1=over), {"B": 300})["decision"] == "n0_stays"
    sel = S.select_arms(planted(N1=on_edge), {"B": 300})
    assert sel["selected"] == "N1" and sel["arms"]["N1"]["worst_set_diff"] == pytest.approx(2.0)


def test_select_open_only_arm_within_two_points_of_the_best_is_selected_and_the_paid_arm_reported():
    for n1, expect in ((21.5, "N1"), (22.0, "N1"), (22.2, None), (23.0, None)):              # N2 (paid) = 20; inside means at most 2.0 above (inclusive)
        sel = S.select_arms(planted(N1=lambda k, v=n1: v, N2=lambda k: 20.0), {"B": 300})
        assert sel["qualifying"] == ["N1", "N2"] and sel["best_arm"] == "N2" and sel["best_open_arm"] == "N1" and sel["best_paid_arm"] == "N2"
        if expect:
            assert sel["decision"] == "open_only_selected" and sel["selected"] == "N1"
            pa = sel["paid_adds"]
            assert pa["arm"] == "N2" and pa["versus"] == "N1" and pa["qualifies"] and pa["plates"] == 60 and pa["diff_paid_minus_open"][0] == pytest.approx(20.0 - n1) and "paid model would add" in sel["text"]
        else:
            assert sel["decision"] == "best_reported_for_planner" and sel["selected"] is None and sel["planner_choice"] is None and sel["paid_adds"] is None
            assert "planner decides" in sel["text"] and "N2" in sel["text"]


def test_select_paid_arm_that_wins_by_a_lot_is_only_reported_when_the_open_arm_is_far_behind():
    sel = S.select_arms(planted(N1=lambda k: 25.0, N5=lambda k: 24.0, N2=lambda k: 15.0, N3=lambda k: 14.0), {"B": 300})
    assert sel["best_arm"] == "N3" and sel["best_open_arm"] == "N5" and sel["decision"] == "best_reported_for_planner" and sel["selected"] is None
    sel = S.select_arms(planted(N1=lambda k: 25.0, X2=lambda k: 24.0, N4=lambda k: 23.0), {"B": 300})   # best open X2 is 1.0 behind N4: the lowest open-only median is selected
    assert sel["best_arm"] == "N4" and sel["selected"] == "X2" and sel["best_open_arm"] == "X2" and sel["paid_adds"]["arm"] == "N4"


def test_select_paid_arm_on_a_plate_subset_is_ranked_on_the_common_plates():
    ks = keys_of(30, 30)                                                                       # easy = val plates, hard = dev plates
    n0 = lambda k: 10.0 if k[0] == "val" else 50.0                                            # noqa: E731
    easy = {k for k in ks if k[0] == "val"}
    values = {"N0": vals(ks, n0), "N1": vals(ks, lambda k: 6.5 if k[0] == "val" else 40.0), "N2": vals(sorted(easy), lambda k: 5.0)}
    sel = S.select_arms(values, {"B": 300})
    # on its own plates N1's median is far above N2's (about 23 against 5); on the 30 plates both cover it is 1.5 above: within 2.0, so the open arm is selected
    assert sel["qualifying"] == ["N1", "N2"] and sel["common_plates"] == 30
    assert sel["medians_on_common_plates"] == {"N0": 10.0, "N1": 6.5, "N2": 5.0}
    assert sel["decision"] == "open_only_selected" and sel["selected"] == "N1" and sel["paid_adds"]["plates"] == 30 and sel["paid_adds"]["diff_paid_minus_open"][0] == pytest.approx(-1.5)
    assert sel["arms"]["N2"]["n_plates"] == 30 and sel["arms"]["N1"]["n_plates"] == 60
    values["N1"] = vals(ks, lambda k: 8.0 if k[0] == "val" else 40.0)                          # 3.0 above on the common plates: outside
    sel = S.select_arms(values, {"B": 300})
    assert sel["decision"] == "best_reported_for_planner" and sel["best_arm"] == "N2" and sel["selected"] is None


def test_select_is_a_pure_function_of_the_stored_values_and_checks_its_input():
    v = planted(N1=lambda k: 21.0, N2=lambda k: 20.0, N3=lambda k: 31.0)
    before = copy.deepcopy(v)
    a, b = S.select_arms(v, {"B": 300}), S.select_arms(v, {"B": 300})
    assert a == b and v == before and a["qualifying"] == ["N1", "N2"]
    assert json.loads(json.dumps(a)) == a                                                      # plain JSON
    with pytest.raises(ValueError):
        S.select_arms({"N1": v["N1"]})
    bad = copy.deepcopy(v)
    bad["N1"]["val|nowhere"] = 1.0
    with pytest.raises(ValueError):
        S.select_arms(bad)
    assert S.select_arms(v, {"B": 300}, selectable=("N1", "N2"))["selectable_not_scored"] == []


# ------------------------------------------------------------------------------------------------------------------------------ the committed selection (hold's gate)
def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True)


needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


@needs_git
def test_selection_committed_states(tmp_path):
    repo = tmp_path / "repo"
    (repo / "results").mkdir(parents=True)
    git(repo, "init", "-q")
    f = repo / "results" / "selection.json"
    ok, why = S.selection_committed(f)
    assert not ok and "does not exist" in why
    f.write_text('{"a": 1}')
    ok, why = S.selection_committed(f)
    assert not ok and "not tracked" in why                                                   # untracked
    git(repo, "add", "results/selection.json")
    ok, why = S.selection_committed(f)
    assert not ok and "HEAD" in why                                                           # staged, never committed
    git(repo, "commit", "-q", "-m", "x")
    assert S.selection_committed(f) == (True, "committed and unchanged")
    f.write_text('{"a": 2}')
    ok, why = S.selection_committed(f)
    assert not ok and "differs from git HEAD" in why                                          # changed after the commit
    git(repo, "checkout", "-q", "--", "results/selection.json")
    assert S.selection_committed(f)[0]
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "selection.json").write_text("{}")
    assert not S.selection_committed(plain / "selection.json")[0]                             # not in a repository


@needs_git
def test_hold_refuses_without_a_committed_selection_and_loads_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(S, "_load_world", lambda *a, **k: pytest.fail("the tables were read before the selection was checked"))
    out = tmp_path / "repo" / "results"
    out.mkdir(parents=True)
    git(tmp_path / "repo", "init", "-q")
    args = ["hold", "--out", str(out), "--no-judge"]
    assert S.main(args) == S.EXIT_REFUSED and "does not exist" in capsys.readouterr().out
    (out / "selection.json").write_text(json.dumps(S.select_arms(planted(N1=lambda k: 20.0), {"B": 300})))
    assert S.main(args) == S.EXIT_REFUSED and "not tracked" in capsys.readouterr().out
    git(tmp_path / "repo", "add", "results/selection.json")
    assert S.main(args) == S.EXIT_REFUSED
    git(tmp_path / "repo", "commit", "-q", "-m", "selection")
    (out / "selection.json").write_text(json.dumps({"changed": True}))
    assert S.main(args) == S.EXIT_REFUSED and "differs from git HEAD" in capsys.readouterr().out
    assert not (out / "hold.md").exists() and not (out / "hold.json").exists()


def test_hold_arm_follows_the_committed_decision():
    assert S.hold_arm({"selected": "N1", "decision": "open_only_selected"})[0] == "N1"
    assert S.hold_arm({"selected": "N0", "decision": "n0_stays"})[0] is None
    assert S.hold_arm({"selected": None, "decision": "best_reported_for_planner", "planner_choice": "N2"})[0] == "N2"
    with pytest.raises(ValueError):
        S.hold_arm({"selected": None, "decision": "best_reported_for_planner", "planner_choice": None})


# ------------------------------------------------------------------------------------------------------------------------------ the identity gate (amendment A1)
def test_identity_gate_demands_a_file_with_every_check_passing(tmp_path, cache):
    t, _, _ = synth_set(tmp_path)
    out = tmp_path / "res"
    assert "no identity file" in S.identity_gate(out, "val", t)[0]
    plant_identity(out, "val", t)
    assert S.identity_gate(out, "val", t) == []
    for kw in ({"a": "FAIL"}, {"b": "FAIL"}, {"c": "FAIL"}):
        plant_identity(out, "val", t, **kw)
        why = S.identity_gate(out, "val", t)
        assert len(why) == 1 and f"({next(iter(kw))})" in why[0]
    plant_identity(out, "val", t, error="tables not found")
    assert "records an error" in S.identity_gate(out, "val", t)[0]
    plant_identity(out, "val", t, sha="0" * 16)
    assert "another kcal_inputs.csv" in S.identity_gate(out, "val", t)[0]                   # the identity run read different collector tables
    (out / "identity" / "identity_val.json").write_text("{not json")
    assert "not valid JSON" in S.identity_gate(out, "val", t)[0]
    plant_identity(out, "dev", t)
    (out / "identity" / "identity_val.json").write_text((out / "identity" / "identity_dev.json").read_text())      # the file of another set
    assert "identity file of set 'dev'" in S.identity_gate(out, "val", t)[0]


def test_identity_check_c_is_re_evaluated_under_a1(tmp_path):
    t, _, _ = synth_set(tmp_path)
    out = tmp_path / "res"
    ulp = {"scene": "s", "gid": 1, "role": "scored", "pred_name": "potstickers", "provenance": "llm_ingredients", "price_provenance": "llm_ingredients", "rel_diff": 1.68e-16, "ulp_only": True}
    old_dev = {"c": "FAIL", "c_extra": {"failing": [ulp, dict(ulp, gid=2)], "failing_rows": 2}}
    plant_identity(out, "val", t, **old_dev)                                                    # the first stored dev file: FAIL by equality, 2 fallback rows off by one ulp
    assert S.identity_gate(out, "val", t) == []
    for change in ({"rel_diff": 2e-12}, {"provenance": "table"}, {"rel_diff": None}):          # above 1e-12, a table row, no re-price: still a failure
        plant_identity(out, "val", t, c="FAIL", c_extra={"failing": [ulp, dict(ulp, **change)], "failing_rows": 2})
        assert "(c)" in S.identity_gate(out, "val", t)[0]
    plant_identity(out, "val", t, c="FAIL", c_extra={"failing": [], "failing_rows": 0})
    assert S.identity_gate(out, "val", t)                                                       # FAIL with no row to excuse it
    assert S.c_passes_a1({"status": "PASS"}) and not S.c_passes_a1({"status": "FAIL", "failing": [ulp], "failing_rows": 3})


def test_the_stored_identity_files_of_val_and_dev_pass_the_gate():
    for s in ("val", "dev"):
        f = REPO / "results" / "namer2" / "identity" / f"identity_{s}.json"
        if not f.exists() or not S.default_collect_dir(s).exists():
            pytest.skip("stored identity file or collector tables not present")
        assert S.identity_gate(REPO / "results" / "namer2", s, S.load_table(s)) == [], f"{s}: the stored identity file does not pass"


# ------------------------------------------------------------------------------------------------------------------------------ names and coverage on a planted set
def test_name_rows_follow_the_declared_rule(tmp_path, cache):
    t, _, _ = synth_set(tmp_path)
    w = world_of({"val": t}, cache)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", status="none"), rec("val", "B", 1, "N1", choice="toast"), rec("val", "C", 1, "N1", choice="BANANA"),
                            rec("val", "D", 1, "N1", status="error")])
    rows = {(r["scene"], r["gid"]): r for r in S.name_rows(w, "N1", "val")}
    assert list(rows) == [("A", 1), ("A", 2), ("B", 1), ("C", 1), ("D", 1), ("D", 2)]                  # every scored row, sorted
    r = rows[("A", 1)]
    assert (r["arm_name"], r["new_name"], r["changed"], r["covered"], r["status"]) == ("kiwi", "kiwi", 1, 1, "ok") and r["n0_name"] == "apple" and r["true_name"] == "kiwi"
    r = rows[("A", 2)]
    assert (r["arm_name"], r["new_name"], r["changed"], r["covered"], r["status"]) == ("", "rice", 0, 1, "none")      # none: N0's name stays
    r = rows[("B", 1)]
    assert (r["arm_name"], r["new_name"], r["changed"]) == ("toast", "bread", 0) and r["a5_name"] == "toast"        # the arm agrees with A5: N0's name stays (A1's choice is not undone)
    r = rows[("C", 1)]
    assert (r["arm_name"], r["new_name"], r["changed"]) == ("BANANA", "banana", 0)                                 # equal to N0's name at the exact level: N0's name, never re-priced
    r = rows[("D", 1)]
    assert (r["new_name"], r["changed"], r["covered"], r["status"]) == ("orange", 0, 1, "error")
    r = rows[("D", 2)]                                                                               # a missed item has no instance, no name, nothing to cover
    assert (r["inst"], r["found"], r["renamable"], r["new_name"], r["changed"], r["covered"]) == ("", 0, 0, "", 0, 1)
    assert [r["scene"] for r in S.name_rows(w, "N0", "val") if r["changed"]] == [] and all(r["covered"] for r in S.name_rows(w, "N0", "val"))
    assert S.covered_plates(list(rows.values())) == {"A", "B", "C", "D"}


def test_a_plate_is_covered_only_when_all_its_rows_have_an_answer(tmp_path, cache):
    t, _, _ = synth_set(tmp_path)
    w = world_of({"val": t}, cache)
    write_out("N2", "val", [rec("val", "A", 1, "N2", choice="kiwi"), rec("val", "B", 1, "N2", choice="pizza")])      # plate A: g2's instance has no record; plate B complete; C, D absent
    rows = S.name_rows(w, "N2", "val")
    assert [(r["scene"], r["gid"]) for r in rows if not r["covered"]] == [("A", 2), ("C", 1), ("D", 1)]
    assert S.covered_plates(rows) == {"B"}
    assert S.name_rows(w, "N3", "val") and all(r["covered"] == 0 for r in S.name_rows(w, "N3", "val") if r["renamable"])       # no file at all: nothing covered
    R = S.compute(w, ["N2"], ["val"], "fit", judge=False, boot=quiet_boot())
    a = R["arms"]["N2"]
    assert a["covered"]["val"] == {"fit_plates": 4, "covered_plates": 1, "kcal_pop_plates": 3, "kcal_pop_covered": 1}
    assert set(a["plate_values"]) == {"val|B"} and a["scopes"]["val"]["plates"] == 1 and a["counts"]["rows_to_name"] == 5
    assert a["counts"]["rows_covered"] == 2 and a["counts"]["changed"] == 2 and a["counts"]["status_ok"] == 2   # the counts are per row with an answer: A/1 (apple -> kiwi) and B/1 (bread -> pizza; A5 said toast)
    n0 = R["arms"]["N0"]
    assert a["scopes"]["val"]["ape_n0"][0] == n0["plate_values"]["val|B"] == pytest.approx(ape(150, 300)) and set(n0["plate_values"]) == {"val|A", "val|B", "val|D"}
    assert a["scopes"]["val"]["levels"]["items"] == 1                                                  # name levels on the items of the covered plate only
    # the arm's value on B: bread -> pizza priced on B's own volume
    assert a["plate_values"]["val|B"] == pytest.approx(ape(P.price_row(t.scored[("B", 1)], "pizza"), 300))


def test_plate_values_levels_and_counts_of_a_planted_arm(tmp_path, cache):
    t, _, _ = synth_set(tmp_path)
    w = world_of({"val": t}, cache)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="toast"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="tomato")])
    R = S.compute(w, ["N1"], ["val"], "fit", judge=False, boot=quiet_boot())
    kiwi = P.price_row(t.scored[("A", 1)], "kiwi")
    tomato = P.price_row(t.scored[("D", 1)], "tomato")
    pv = R["arms"]["N1"]["plate_values"]
    assert pv["val|A"] == pytest.approx(ape(kiwi + 190 + 30, 300)) and pv["val|B"] == pytest.approx(ape(150, 300)) and pv["val|D"] == pytest.approx(ape(tomato, 100))
    assert set(pv) == {"val|A", "val|B", "val|D"}                                                      # C is not in the kcal population
    c = R["arms"]["N1"]["counts"]
    assert c["rows_to_name"] == 5 and c["rows_covered"] == 5 and c["changed"] == 2 and c["status_ok"] == 5 and c["agrees_with_a5"] == 3
    # D/1 orange -> tomato: wrong at the exact level of 'orange' vs 'orange' (right) -> 'tomato' (wrong); A/1 apple -> kiwi: wrong -> right
    assert c["exact_wrong_to_right"] == 1 and c["exact_right_to_wrong"] == 1
    lv = R["arms"]["N1"]["scopes"]["pooled"]["levels"]
    assert lv["items"] == 6 and lv["plates"] == 4 and lv["exact"][0] == pytest.approx(3 / 6)           # kiwi, rice, banana right; bread(pizza), tomato(orange), missed: wrong
    assert R["arms"]["N0"]["scopes"]["pooled"]["levels"]["exact"][0] == pytest.approx(3 / 6)           # N0: rice, banana, orange
    assert lv["d_exact"][0] == pytest.approx(0.0) and R["arms"]["N0"]["scopes"]["pooled"]["levels"]["d_exact"] == [0.0, 0.0, 0.0]
    assert lv["both"] is None and R["meta"]["judge"] is False


def test_the_declared_secondaries_signed_median_and_mean_ape_are_computed_on_the_same_plates(tmp_path, cache):
    """docs/NAMER2.md 0.6 declares the signed median and the mean APE as secondaries.  Planted plates: N0 has A 0 (80 + 190 + extra 30 against 300), B -50 (150 against 300), D -40 (60 against 100); N1 renames A/1
    to kiwi and D/1 to tomato (B/1 'toast' is A5's choice: N0's name stays)."""
    import statistics
    t, _, _ = synth_set(tmp_path)
    w = world_of({"val": t}, cache)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="toast"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="tomato")])
    R = S.compute(w, ["N1"], ["val"], "fit", judge=False, boot=quiet_boot())
    kiwi, tomato = P.price_row(t.scored[("A", 1)], "kiwi"), P.price_row(t.scored[("D", 1)], "tomato")
    sg = [100 * ((kiwi + 190 + 30) / 300 - 1), -50.0, 100 * (tomato / 100 - 1)]
    for scope in ("val", "pooled"):
        n0, x = R["arms"]["N0"]["scopes"][scope], R["arms"]["N1"]["scopes"][scope]
        assert n0["signed"][0] == pytest.approx(-40.0) and n0["mean_ape"][0] == pytest.approx(30.0) and n0["plates"] == x["plates"] == 3
        assert x["signed"][0] == pytest.approx(statistics.median(sg)) and x["mean_ape"][0] == pytest.approx(sum(abs(v) for v in sg) / 3)
        assert x["signed_n0"] == n0["signed"] and x["mean_ape_n0"] == n0["mean_ape"]                    # N0's value on the plates the arm covers is N0's own
        assert x["signed_diff"][0] == pytest.approx(x["signed"][0] - n0["signed"][0]) and x["mean_ape_diff"][0] == pytest.approx(x["mean_ape"][0] - n0["mean_ape"][0])
        assert n0["signed_diff"] == [0.0, 0.0, 0.0] and n0["mean_ape_diff"] == [0.0, 0.0, 0.0]          # N0 against itself, paired
        assert all(len(x[k]) == 3 and x[k][1] <= x[k][2] for k in ("signed", "mean_ape", "signed_diff", "mean_ape_diff"))
    md, rows = S.render(R, "fit")
    assert "## B2." in md and "## B3." in md and "## B4." in md and md.index("## B2.") < md.index("## B3.") < md.index("## B4.") < md.index("## C. ")
    assert {r["table"] for r in rows} >= {"A_plate_ape", "B2_signed_median", "B3_mean_ape", "B4_signed_diff", "B4_mean_ape_diff"}
    assert not [r for r in rows if r["arm"] == "N0" and r["table"].startswith("B4")]                      # no difference row for N0 itself
    # the primary (median APE) is what it was: the secondaries added nothing to the selection input
    assert R["arms"]["N1"]["plate_values"]["val|B"] == pytest.approx(ape(150, 300))


def planted_tables_json() -> dict:
    cov = {"val": {"covered_plates": 2}, "dev": {"covered_plates": 1}}
    mk = lambda pv, usd, pt: {"plate_values": pv, "covered": cov, "stream": {"usd": usd, "records": 5, "pt": pt, "ct": 10}}      # noqa: E731
    return {"meta": {"sets": ["val", "dev"], "B": 200, "seed": 7}, "arms": {
        "N1": mk({"val|A": 10.0, "val|B": 20.0, "dev|C": 30.0}, 0.0, 100), "X2": mk({"val|A": 50.0, "val|B": 60.0, "dev|C": 70.0}, 0.0, 100),
        "N2": mk({"val|A": 12.0, "val|B": 15.0, "dev|C": 33.0}, 0.30, 3000), "N3": mk({"val|A": 40.0, "val|B": 41.0, "dev|C": 42.0}, 0.60, 3000),
        "N4": mk({"val|A": 11.0, "val|B": 14.0, "dev|C": 13.0}, 0.45, 3000), "O2": mk({"val|A": 1.0, "val|B": 1.0, "dev|C": 1.0}, 0.0, 0)}}


def test_pairs_report_paid_against_open_and_the_cost_per_plate():
    """Descriptive pairs (not the selection): paid minus open per-plate APE on the plates both cover with the shared draws, and the USD per plate of the paid arms (N4 with the N3 call it needs)."""
    R = S.pairs_report(planted_tables_json(), S.Boot(200, 7))
    assert R["best_open_only_arm"] == "N1" and R["best_paid_arm"] == "N4" and set(R["median_pooled_own_plates"]) == {"N1", "X2", "N2", "N3", "N4"}      # oracles are not selectable arms
    assert [(r["paid"], r["open"]) for r in R["pairs"]] == [(p, o) for p in ("N4", "N2", "N3") for o in ("N1", "X2")]                                   # ordered by pooled median within each group
    r = next(x for x in R["pairs"] if (x["paid"], x["open"]) == ("N2", "N1"))
    assert r["plates"] == 3 and r["scopes"]["pooled"]["median_paid"] == 15.0 and r["scopes"]["pooled"]["median_open"] == 20.0 and r["scopes"]["pooled"]["diff_paid_minus_open"][0] == -5.0
    assert r["scopes"]["val"]["plates"] == 2 and r["scopes"]["dev"]["plates"] == 1 and r["scopes"]["dev"]["diff_paid_minus_open"][0] == 3.0
    assert R["cost"]["N2"]["plates"] == 3 and R["cost"]["N2"]["usd_per_plate"] == pytest.approx(0.10) and R["cost"]["N3"]["usd_per_plate"] == pytest.approx(0.20)
    assert R["cost"]["N2"]["usd_per_instance"] == pytest.approx(0.06) and R["cost"]["N2"]["prompt_tokens_per_instance"] == pytest.approx(600) and R["cost"]["N2"]["completion_tokens_per_instance"] == pytest.approx(2)
    assert R["cost"]["N4"]["usd"] == pytest.approx(1.05) and R["cost"]["N4"]["includes_arm"] == "N3" and R["cost"]["N4"]["usd_per_plate"] == pytest.approx(0.35) and R["cost"]["N4"]["usd_per_instance"] == pytest.approx(0.21)
    assert R["cost"]["N1"]["usd"] == 0.0 and R["cost"]["N1"]["prompt_tokens_per_instance"] == pytest.approx(20) and R["cost"]["N1"]["usd_per_plate"] is None and "O2" not in R["cost"]    # no per-plate figure for an open arm
    md = S.pairs_md(R)
    assert "not part of the selection" in md and "| N2 | N1 |" in md and "N4 | 5 | 1.0500 (with N3) | 0.21000 | 0.35000 (3 FIT plates)" in md.replace("  ", " ")


def test_the_pairs_command_writes_files_and_refuses_without_tables(tmp_path):
    assert S.main(["pairs", "--out", str(tmp_path)]) == S.EXIT_REFUSED
    (tmp_path / "tables.json").write_text(json.dumps(planted_tables_json()))
    assert S.main(["pairs", "--out", str(tmp_path)]) == 0
    R = json.loads((tmp_path / "pairs.json").read_text())
    assert R["tables_json"]["file"] == "tables.json" and len(R["pairs"]) == 6 and (tmp_path / "pairs.md").read_text().startswith("# NAMER2: paid against open arms")


def test_an_arm_that_never_changes_a_name_equals_n0_to_the_last_bit(tmp_path, cache):
    t, _, _ = synth_set(tmp_path)
    w = world_of({"val": t}, cache)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="APPLE"), rec("val", "A", 2, "N1", choice="Rice"), rec("val", "B", 1, "N1", choice="Toast"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="orange")])
    write_out("N3", "val", [rec("val", "A", 1, "N3", names=["Apple", "pear"]), rec("val", "A", 2, "N3", names=["rice"]), rec("val", "B", 1, "N3", status="none"),
                            rec("val", "C", 1, "N3", status="bad"), rec("val", "D", 1, "N3", status="error")])
    R = S.compute(w, ["N1", "N3"], ["val"], "fit", judge=False, boot=quiet_boot())
    for a in ("N1", "N3"):
        assert R["arms"][a]["plate_values"] == R["arms"]["N0"]["plate_values"]                         # equal floats, not approximately
        assert R["arms"][a]["counts"].get("changed", 0) == 0
        for sc, x in R["arms"][a]["scopes"].items():
            y = R["arms"]["N0"]["scopes"][sc]
            assert x["ape"] == y["ape"] and x["levels"] == y["levels"] and x["ape_diff"] == [0.0, 0.0, 0.0]


# ------------------------------------------------------------------------------------------------------------------------------ a planted sealed set with HOLD rows
def sealed_rows(hold_scale: float = 1.0, hold_true: tuple = ("orange", "apple")):
    """Plates: P1 (g1 FIT Taco: true kiwi, N0 apple; g2 HOLD Sushi: true orange, N0 pizza), P2 (g1 FIT Pizza: true pizza, N0 pizza), P3 (g1 HOLD Burrito only: true apple, N0 bread), P4 (not in the kcal population:
    g1 FIT, g2 HOLD), P5 (g1 FIT: true rice, N0 bread).  hold_scale moves every HOLD value; hold_true renames the HOLD true names."""
    rows = [srow("P1", 1, "kiwi", "apple", tk=100, pk=80, family="Taco"), srow("P1", 2, hold_true[0], "pizza", tk=200 * hold_scale, pk=260 * hold_scale, family="Sushi"),
            srow("P2", 1, "pizza", "pizza", tk=300, pk=290, family="Pizza"), srow("P3", 1, hold_true[1], "bread", tk=40 * hold_scale, pk=30 * hold_scale, family="Burrito"),
            srow("P4", 1, "banana", "banana", tk=90, pk=90, family="Taco", kcal_pop=0), srow("P4", 2, hold_true[0], "bread", tk=50 * hold_scale, pk=45 * hold_scale, family="Sushi", kcal_pop=0),
            srow("P5", 1, "rice", "bread", tk=200, pk=120, family="Taco")]
    return rows


def synth_sealed(tmp_path, tag="sealed", **kw):
    rows = sealed_rows(**kw)
    cd, pd = write_set(tmp_path, rows, [xrow("P1", 30.0), xrow("P3", 500.0)], tag=tag)
    return S.load_table("sealed", cd, pd), cd, pd


def write_sealed_arm(arm="N1"):
    """The arm answers the true name of every row."""
    write_out(arm, "sealed", [rec("sealed", "P1", 1, arm, choice="kiwi"), rec("sealed", "P1", 2, arm, choice="orange"), rec("sealed", "P2", 1, arm, choice="pizza"),
                              rec("sealed", "P3", 1, arm, choice="apple"), rec("sealed", "P4", 1, arm, choice="banana"), rec("sealed", "P4", 2, arm, choice="orange"),
                              rec("sealed", "P5", 1, arm, choice="rice")])


def test_hold_rows_never_enter_the_fit_tables(tmp_path, cache, capsys):
    t, cd, pd = synth_sealed(tmp_path)
    assert {k: r["hold"] for k, r in t.scored.items()} == {("P1", 1): 0, ("P1", 2): 1, ("P2", 1): 0, ("P3", 1): 1, ("P4", 1): 0, ("P4", 2): 1, ("P5", 1): 0}
    write_sealed_arm()
    w = world_of({"sealed": t}, cache)
    rows = S.name_rows(w, "N1", "sealed", "fit")
    assert [(r["scene"], r["gid"]) for r in rows] == [("P1", 1), ("P2", 1), ("P4", 1), ("P5", 1)] and all(r["hold"] == 0 for r in rows)
    assert [(r["scene"], r["gid"]) for r in S.name_rows(w, "N1", "sealed", "hold")] == [("P1", 2), ("P3", 1), ("P4", 2)]
    R = S.compute(w, ["N1", *S.ORACLES], ["sealed"], "fit", judge=False, boot=quiet_boot())
    assert R["sets"]["sealed"] == {"plates": 4, "kcal_pop_plates": 3, "items": 4}                          # P3 has no FIT row; P4 is not in the kcal population
    n0 = R["arms"]["N0"]["plate_values"]
    assert n0 == pytest.approx({"sealed|P1": ape(80 + 30, 100), "sealed|P2": ape(290, 300), "sealed|P5": ape(120, 200)})
    assert R["arms"]["N1"]["scopes"]["pooled"]["levels"]["items"] == 4
    # everything about the HOLD rows can change without touching one FIT number (the oracles included: O2 prices the FIT rows under their true names only)
    t2, cd2, pd2 = synth_sealed(tmp_path, tag="sealed2", hold_scale=7.0, hold_true=("hold true A", "hold true B"))
    w2 = world_of({"sealed": t2}, cache)
    R2 = S.compute(w2, ["N1", *S.ORACLES], ["sealed"], "fit", judge=False, boot=quiet_boot())
    assert R2["arms"] == R["arms"] and R2["sets"] == R["sets"] and R2["arms"]["O2"]["counts"]["changed"] == 2
    # the written tables and the printed lines carry no HOLD text: the CLI on the planted set with HOLD families renamed to recognisable strings
    t3, cd3, pd3 = synth_sealed(tmp_path, tag="sealed3", hold_true=("zzholdfoodzz", "zzholdfoodtwozz"))     # names no table and no cache can price: scoring the FIT rows never prices a HOLD row
    plant_identity(tmp_path / "res", "sealed", t3)
    write_out("N1", "sealed", [rec("sealed", "P1", 1, "N1", choice="kiwi"), rec("sealed", "P1", 2, "N1", choice="zzholdfoodzz"), rec("sealed", "P2", 1, "N1", choice="pizza"),
                               rec("sealed", "P3", 1, "N1", choice="zzholdfoodtwozz"), rec("sealed", "P4", 1, "N1", choice="banana"), rec("sealed", "P4", 2, "N1", choice="zzholdfoodzz"),
                               rec("sealed", "P5", 1, "N1", choice="rice")])
    rc = S.main(["score", "--arms", "N1", "--sets", "sealed", "--out", str(tmp_path / "res"), "--no-judge", "--B", "200", "--cache", str(cache), "--collect-dir", f"sealed={cd3}", "--published-dir", f"sealed={pd3}"])
    printed = capsys.readouterr().out
    assert rc == 0
    for f in ("tables.md", "tables.csv", "tables.json"):
        txt = (tmp_path / "res" / f).read_text()
        assert "zzholdfood" not in txt and "Sushi" not in txt and "Burrito" not in txt, f
    assert "zzholdfood" not in printed and "HOLD rows are not scored, counted or printed" in (tmp_path / "res" / "tables.md").read_text()
    names = json.loads((tmp_path / "res" / "tables.json").read_text())
    assert names["sets"]["sealed"]["items"] == 4 and names["meta"]["which"] == "fit"


def test_prepare_writes_names_for_every_row_and_keeps_hold_pairs_until_a_selection_exists(tmp_path, cache, capsys):
    t, cd, pd = synth_sealed(tmp_path)
    write_out("N1", "sealed", [rec("sealed", "P1", 1, "N1", choice="kiwi"), rec("sealed", "P1", 2, "N1", choice="zzyzx blorf"), rec("sealed", "P2", 1, "N1", choice="pizza"),
                               rec("sealed", "P3", 1, "N1", choice="apple"), rec("sealed", "P4", 1, "N1", choice="apple"), rec("sealed", "P4", 2, "N1", status="none"), rec("sealed", "P5", 1, "N1", choice="rice")])
    res = tmp_path / "res"
    args = ["prepare", "--arms", "N1", "N2", "--sets", "sealed", "--collect-dir", f"sealed={cd}", "--published-dir", f"sealed={pd}", "--cache", str(cache), "--results", str(res)]
    assert S.main(args) == 0
    out = capsys.readouterr().out
    sd = S.scored_dir()
    rows = list(csv.DictReader(open(sd / "N1_sealed_names.csv")))
    assert list(rows[0]) == ["set", "scene", "gid", "inst", "hold", "kcal_pop", "true_name", "n0_name", "a5_name", "arm_name", "status", "new_name", "changed", "covered"]
    assert len(rows) == 7 and {r["hold"] for r in rows} == {"0", "1"}                                  # FIT and HOLD rows both
    by = {(r["scene"], r["gid"]): r for r in rows}
    assert by[("P1", "1")]["new_name"] == "kiwi" and by[("P1", "1")]["changed"] == "1" and by[("P1", "1")]["n0_name"] == "apple" and by[("P1", "1")]["status"] == "ok"
    assert by[("P4", "2")]["status"] == "none" and by[("P4", "2")]["changed"] == "0" and by[("P4", "2")]["arm_name"] == "" and by[("P4", "2")]["covered"] == "1"
    # a name without a table row and without a cached answer: listed, HOLD rows included (P1 g2 is a HOLD row)
    assert (sd / "need_fallback.txt").read_text().splitlines() == ["zzyzx blorf"]
    assert not (sd / "N2_sealed_names.csv").exists() and "no output file" in out                      # N2 has no output yet
    assert (sd / "O2_sealed_names.csv").exists() and (sd / "O1_sealed_names.csv").exists() and (sd / "O1p_sealed_names.csv").exists()   # the oracles are always prepared
    assert {r["new_name"] for r in csv.DictReader(open(sd / "O2_sealed_names.csv")) if r["changed"] == "1"} == {"kiwi", "orange", "apple", "rice"}
    pairs = [ln.split("\t") for ln in (sd / "judge_pairs_fit.tsv").read_text().splitlines()]
    assert [tuple(p) for p in pairs] == sorted(set(map(tuple, pairs))) and all(len(p) == 2 and _nn(p[0]) != _nn(p[1]) for p in pairs)       # unique, sorted, never an exact pair
    assert ["banana", "apple"] in pairs and all(t in ("kiwi", "pizza", "banana", "rice") for t, _ in pairs)                              # N1's wrong name on a FIT row; FIT rows only
    assert not (sd / "judge_pairs_hold.tsv").exists() and "not written (no selection.json yet)" in out
    cov = {(c["arm"], c["set"]): c for c in json.loads((sd / "coverage.json").read_text())}
    assert cov[("N1", "sealed")]["rows_to_name"] == 4 and cov[("N1", "sealed")]["rows_covered"] == 4 and cov[("N1", "sealed")]["plates"] == 4 and cov[("N1", "sealed")]["kcal_plates"] == 3
    assert cov[("N2", "sealed")]["file"] is False
    # with a selection.json the HOLD pairs are written too
    res.mkdir()
    (res / "selection.json").write_text("{}")
    assert S.main(args) == 0
    hp = [ln.split("\t") for ln in (sd / "judge_pairs_hold.tsv").read_text().splitlines()]
    assert ["orange", "zzyzx blorf"] in hp and all(t in ("orange", "apple") for t, _ in hp) and ["apple", "apple"] not in hp          # HOLD rows only, never an exact pair
    assert ["orange", "bread"] in hp                                                                      # P4 g2: N1 said none, N0's name stays


def test_prepare_skips_a_set_whose_tables_are_not_there_yet(tmp_path, cache, capsys):
    t, cd, pd = synth_set(tmp_path)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi")])
    base = ["prepare", "--arms", "N1", "--cache", str(cache), "--results", str(tmp_path / "res"), "--published-dir", f"val={pd}"]
    assert S.main(base + ["--sets", "val", "sealed", "--collect-dir", f"val={cd}", f"sealed={tmp_path / 'nowhere'}"]) == S.EXIT_INCOMPLETE
    assert "SKIPPED" in capsys.readouterr().out and (S.scored_dir() / "N1_val_names.csv").exists()
    assert S.main(base + ["--sets", "sealed", "--collect-dir", f"sealed={tmp_path / 'nowhere'}"]) == S.EXIT_REFUSED


# ------------------------------------------------------------------------------------------------------------------------------ the judged level
def judge_world(tmp_path, monkeypatch, table: dict):
    """A synthetic committed verdict cache: table[(reference, predicted)] = (J1 relation, J2 relation); judges.json with the roles J1 and J2."""
    lines = []
    for (ref, pred), (r1, r2) in table.items():
        for run, model, rel in (("j1a", "gpt-6-luna", r1), ("j2", "gpt-6.2-sol", r2)):
            lines.append({"ref": ref, "pred": pred, "relation": rel, "confidence": "high", "model": model, "req_model": model, "rubric": NJ.RUBRIC_HASH, "run": run})
    (tmp_path / "judgments.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))
    role = lambda run, model, seed: {"effort": "low", "model": model, "models_returned": [model], "pairs": len(table), "rubric": NJ.RUBRIC_HASH, "run": run, "seed": seed}   # noqa: E731
    (tmp_path / "judges.json").write_text(json.dumps({"J1": role("j1a", "gpt-6-luna", 1), "J2": role("j2", "gpt-6.2-sol", 3)}))
    monkeypatch.setattr(NJ, "JUDG", tmp_path / "judgments.jsonl")
    monkeypatch.setattr(NJ, "JUDGES", tmp_path / "judges.json")


def test_judged_level_is_exact_or_both_judges_and_missing_verdicts_are_reported_not_defaulted(tmp_path, cache, monkeypatch, capsys):
    t, cd, pd = synth_set(tmp_path)
    # N0's pairs: (kiwi, apple), (pizza, bread), (tomato, -) ; N1 answers: pizza -> toast
    judge_world(tmp_path, monkeypatch, {("kiwi", "apple"): ("different", "different"), ("pizza", "bread"): ("same", "different"), ("pizza", "toast"): ("narrower", "broader")})
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="toast"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="orange")])
    w = world_of({"val": t}, cache)
    rows = S.name_rows(w, "N0", "val")
    lv, miss = S.item_levels(rows, True)
    assert miss is None
    both = {(r["scene"], r["gid"]): l["both"] for r, l in zip(rows, lv)}
    assert both == {("A", 1): 0, ("A", 2): 1, ("B", 1): 0, ("C", 1): 1, ("D", 1): 1, ("D", 2): 0}      # (pizza, bread): J1 ok, J2 not -> not both; exact rows need no verdict; the missed item is wrong
    # N1's name for B/1 is 'toast' only through A5's name: the rule keeps 'bread', so use a different arm name to get a pair into play
    write_out("N2", "val", [rec("val", "B", 1, "N2", choice="pizza slice"), rec("val", "A", 1, "N2", choice="kiwi"), rec("val", "A", 2, "N2", choice="rice"), rec("val", "C", 1, "N2", choice="banana"),
                            rec("val", "D", 1, "N2", choice="orange")])
    R = S.compute(w, ["N2"], ["val"], "fit", judge=True, boot=quiet_boot())
    assert R["meta"]["missing_pairs"] == {"N2": [["pizza", "pizza slice"]]}                              # no verdict: reported, not defaulted
    lvl = R["arms"]["N2"]["scopes"]["pooled"]["levels"]
    assert lvl["both"] is None and lvl["d_both"] is None and lvl["exact"] is not None                    # the other levels are there
    assert R["arms"]["N0"]["scopes"]["pooled"]["levels"]["both"][0] == pytest.approx(3 / 6)
    judge_world(tmp_path, monkeypatch, {("kiwi", "apple"): ("different", "different"), ("pizza", "bread"): ("same", "different"), ("pizza", "pizza slice"): ("narrower", "same")})
    R = S.compute(w, ["N2"], ["val"], "fit", judge=True, boot=quiet_boot())
    assert R["meta"]["missing_pairs"] == {} and R["arms"]["N2"]["scopes"]["pooled"]["levels"]["both"][0] == pytest.approx(5 / 6)       # B/1 is now accepted by both judges
    assert R["arms"]["N2"]["scopes"]["pooled"]["levels"]["d_both"][0] == pytest.approx(2 / 6)
    # --no-judge never touches the verdict cache
    monkeypatch.setattr(NJJ, "levels", lambda rows: pytest.fail("namer2_judge.levels was called with --no-judge"))
    R = S.compute(w, ["N2"], ["val"], "fit", judge=False, boot=quiet_boot())
    assert R["arms"]["N2"]["scopes"]["pooled"]["levels"]["both"] is None


def test_score_exits_incomplete_and_names_the_judge_step_when_verdicts_are_missing(tmp_path, cache, monkeypatch, capsys):
    t, cd, pd = synth_set(tmp_path)
    judge_world(tmp_path, monkeypatch, {("kiwi", "apple"): ("different", "different"), ("pizza", "bread"): ("same", "different")})
    write_out("N2", "val", [rec("val", "B", 1, "N2", choice="pizza slice"), rec("val", "A", 1, "N2", choice="kiwi"), rec("val", "A", 2, "N2", choice="rice"), rec("val", "C", 1, "N2", choice="banana"),
                            rec("val", "D", 1, "N2", choice="orange")])
    out = tmp_path / "res"
    plant_identity(out, "val", t)
    rc = S.main(["score", "--arms", "N2", "--sets", "val", "--out", str(out), "--B", "200", "--cache", str(cache), "--collect-dir", f"val={cd}", "--published-dir", f"val={pd}"])
    txt = capsys.readouterr().out
    assert rc == S.EXIT_INCOMPLETE and "JUDGE VERDICTS MISSING: 1" in txt and "namer2_judge.py judge --names" in txt and "judge_pairs_fit.tsv" in txt
    md = (out / "tables.md").read_text()
    assert "Judge verdicts missing" in md and "N2: 1 pair(s)" in md and (out / "tables.json").exists()      # the other tables are written


# ------------------------------------------------------------------------------------------------------------------------------ the score command
def run_score(tmp_path, cache, sets_dirs: dict, arms: list[str], extra=(), B=200):
    out = tmp_path / "res"
    sets = list(sets_dirs)
    args = ["score", "--arms", *arms, "--sets", *sets, "--out", str(out), "--no-judge", "--B", str(B), "--cache", str(cache), "--collect-dir", *[f"{s}={c}" for s, (c, _) in sets_dirs.items()],
            "--published-dir", *[f"{s}={p}" for s, (_, p) in sets_dirs.items()], *extra]
    return S.main(args), out


def test_score_refuses_without_identity_and_writes_nothing(tmp_path, cache, capsys):
    t, cd, pd = synth_set(tmp_path)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi")])
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd)}, ["N1"])
    msg = capsys.readouterr().out
    assert rc == S.EXIT_REFUSED and "REFUSED" in msg and "no identity file" in msg and not (out / "tables.md").exists()
    plant_identity(out, "val", t, b="FAIL")
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd)}, ["N1"])
    assert rc == S.EXIT_REFUSED and "(b)" in capsys.readouterr().out and not (out / "tables.md").exists()
    plant_identity(out, "val", t)
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd)}, ["N1"])
    assert rc == 0 and (out / "tables.md").exists()
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd), "sealed": (tmp_path / "nowhere", pd)}, ["N1"])      # a requested set without tables: refused as a whole
    assert rc == S.EXIT_REFUSED and "tables not found" in capsys.readouterr().out


def test_score_refuses_names_that_cannot_be_priced(tmp_path, cache, capsys):
    t, cd, pd = synth_set(tmp_path)
    plant_identity(tmp_path / "res", "val", t)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="zzyzx blorf"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="pizza"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="orange")])
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd)}, ["N1"])
    msg = capsys.readouterr().out
    assert rc == S.EXIT_REFUSED and "zzyzx blorf" in msg and "namer2_fallback" in msg and not (out / "tables.md").exists()
    # with the answer in the cache the same run goes through
    cache2 = write_cache(tmp_path / "cache2.json", {"zzyzx blorf": json.dumps({"ingredients": [{"name": "kiwi", "fraction": 1.0}]})})
    rc, out = run_score(tmp_path, cache2, {"val": (cd, pd)}, ["N1"])
    assert rc == 0 and json.loads((out / "tables.json").read_text())["arms"]["N1"]["counts"]["changed"] == 2


def test_score_writes_tables_csv_json_and_select_reads_them(tmp_path, cache, capsys):
    t, cd, pd = synth_set(tmp_path)
    plant_identity(tmp_path / "res", "val", t)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="pizza"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="orange", pt=900, ct=5, usd=0.5)])
    write_out("N5", "val", [rec("val", "A", 1, "N5", choice="apple")])                                   # partial: only plate A's first row
    rc, out = run_score(tmp_path, cache, {"val": (cd, pd)}, ["N1", "N5", "N4"])
    txt = capsys.readouterr().out
    assert rc == 0 and "arm N4: no output file for any requested set yet: not scored" in txt
    md = (out / "tables.md").read_text()
    for h in ("## A. ", "## B. ", "## C. ", "## C2. ", "## D. ", "## E. ", "PROPOSAL", "T (train development set): not yet", "| N1 | open-only |", "(never selectable)"):
        assert h in md, h
    assert "| N4 " not in md and "| O1 " in md and "| O1p " in md and "| O2 " in md                          # an arm without output is absent, the oracles are always there
    T = json.loads((out / "tables.json").read_text())
    assert T["meta"]["arms"] == ["N0", "O1", "O1p", "O2", "N1", "N5"] and T["meta"]["B"] == 200 and T["meta"]["seed"] == K.SEED_BOOT and T["meta"]["arms_not_available"] == ["N4"]
    assert T["meta"]["identity"]["val"]["a"] == "PASS" and T["arms"]["N1"]["stream"] == {"files": 1, "records": 5, "pt": 900, "ct": 5, "usd": 0.5}
    assert T["arms"]["N5"]["covered"]["val"]["covered_plates"] == 0 and T["arms"]["N5"]["plate_values"] == {} and T["arms"]["N5"]["scopes"]["pooled"]["ape"] is None
    rows = list(csv.DictReader(open(out / "tables.csv")))
    assert {r["table"] for r in rows} >= {"A_plate_ape", "B_diff_to_n0", "C_levels", "C2_levels_diff", "D_counts", "E_qualification"}
    assert {r["scope"] for r in rows if r["table"] == "A_plate_ape"} == {"V"}                         # one set in play: no separate pooled column
    a_n1 = next(r for r in rows if r["table"] == "A_plate_ape" and r["arm"] == "N1" and r["scope"] == "V")
    assert float(a_n1["value"]) == pytest.approx(T["arms"]["N1"]["scopes"]["pooled"]["ape"][0]) and a_n1["n"] == "3"
    # select reads only the stored per-plate values
    assert S.main(["select", "--out", str(out)]) == 0
    sel = json.loads((out / "selection.json").read_text())
    values = {a: A["plate_values"] for a, A in T["arms"].items() if a == "N0" or a in S.SELECTABLE}
    expect = S.select_arms(values, {"B": 200, "seed": K.SEED_BOOT})
    expect["tables_json"] = sel["tables_json"]
    assert sel == expect and sel["tables_json"]["file"] == "tables.json" and sel["selectable_scored"] == ["N1"]
    assert S.main(["select", "--out", str(tmp_path / "empty")]) == S.EXIT_REFUSED


def test_qualification_in_the_tables_is_the_selection_function(tmp_path, cache):
    t, cd, pd = synth_set(tmp_path)
    write_out("N1", "val", [rec("val", "A", 1, "N1", choice="kiwi"), rec("val", "A", 2, "N1", choice="rice"), rec("val", "B", 1, "N1", choice="pizza"), rec("val", "C", 1, "N1", choice="banana"),
                            rec("val", "D", 1, "N1", choice="orange")])
    w = world_of({"val": t}, cache)
    R = S.compute(w, ["N1", *S.ORACLES], ["val"], "fit", judge=False, boot=quiet_boot())
    n0 = {S.key_of(k): v for k, v in R["arms"]["N0"]["plate_values"].items()}
    assert R["arms"]["N1"]["qualification"] == S.qualify({S.key_of(k): v for k, v in R["arms"]["N1"]["plate_values"].items()}, n0, quiet_boot())
    assert "qualification" not in R["arms"]["N0"] and "qualification" not in R["arms"]["O2"]            # oracles are never selectable


# ------------------------------------------------------------------------------------------------------------------------------ hold, end to end on the planted sealed set
@needs_git
def test_hold_scores_the_hold_rows_once_after_a_committed_selection(tmp_path, cache, capsys):
    t, cd, pd = synth_sealed(tmp_path)
    repo = tmp_path / "repo"
    out = repo / "results"
    out.mkdir(parents=True)
    git(repo, "init", "-q")
    plant_identity(out, "sealed", t)
    write_sealed_arm("N1")
    common = ["--no-judge", "--B", "200", "--cache", str(cache), "--collect-dir", f"sealed={cd}", "--published-dir", f"sealed={pd}"]
    assert S.main(["score", "--arms", "N1", "--sets", "sealed", "--out", str(out), *common]) == 0
    sel = S.select_arms(planted(N1=lambda k: 20.0), {"B": 300})                                              # a selection of arm N1, written by the planner's select run
    (out / "selection.json").write_text(json.dumps(sel))
    capsys.readouterr()
    assert S.main(["hold", "--out", str(out), *common]) == S.EXIT_REFUSED and not (out / "hold.md").exists()      # selection.json exists but is not committed
    git(repo, "add", "results/selection.json")
    git(repo, "commit", "-q", "-m", "selection")
    idf = out / "identity" / "identity_sealed.json"
    keep = idf.read_text()
    idf.unlink()                                                                                          # committed selection, but the identity of the sealed set is not established
    assert S.main(["hold", "--out", str(out), *common]) == S.EXIT_REFUSED and "no identity file" in capsys.readouterr().out and not (out / "hold.md").exists()
    idf.write_text(keep)
    assert S.main(["hold", "--out", str(out), *common]) == 0
    H = json.loads((out / "hold.json").read_text())
    assert H["meta"]["which"] == "hold" and H["meta"]["arms"] == ["N0", "O1", "O1p", "O2", "N1"] and H["meta"]["selection"]["arm"] == "N1"
    # HOLD plates with a kcal population: P1 (g2) and P3; P4 is not in it.  Values: HOLD rows and their fragments only, no extras
    assert H["sets"]["sealed"] == {"plates": 3, "kcal_pop_plates": 2, "items": 3}
    assert H["arms"]["N0"]["plate_values"] == pytest.approx({"sealed|P1": ape(260, 200), "sealed|P3": ape(30, 40)})
    orange = P.price_row(t.scored[("P1", 2)], "orange")
    apple = P.price_row(t.scored[("P3", 1)], "apple")
    assert H["arms"]["O2"]["plate_values"] == pytest.approx({"sealed|P1": ape(orange, 200), "sealed|P3": ape(apple, 40)})
    assert H["arms"]["N1"]["plate_values"] == H["arms"]["O2"]["plate_values"]                              # N1 answered the true names
    assert H["arms"]["N1"]["scopes"]["sealed"]["levels"]["exact"][0] == pytest.approx(1.0) and H["arms"]["N0"]["scopes"]["sealed"]["levels"]["exact"][0] == 0.0
    md = (out / "hold.md").read_text()
    assert "families not used for fitting" in md and "S-HOLD" in md and "## E." not in md
    # the FIT tables never carried a HOLD value: the stored FIT result has none of these plates
    F = json.loads((out / "tables.json").read_text())
    assert set(F["arms"]["N0"]["plate_values"]) == {"sealed|P1", "sealed|P2", "sealed|P5"} and "sealed|P3" not in F["arms"]["N1"]["plate_values"]
    # a selection that keeps N0 scores N0 and the oracles only; a best-arm report without a recorded choice is refused
    for dec in ({"decision": "n0_stays", "selected": "N0"},):
        (out / "selection.json").write_text(json.dumps({**sel, **dec}))
        git(repo, "add", "results/selection.json")
        git(repo, "commit", "-q", "-m", "selection N0")
        assert S.main(["hold", "--out", str(out), *common]) == 0 and json.loads((out / "hold.json").read_text())["meta"]["arms"] == ["N0", "O1", "O1p", "O2"]
    # the selected arm has not been run on the HOLD instances yet: the rest is scored, the exit status says it is incomplete
    S.out_path("N1", "sealed").unlink()
    (out / "selection.json").write_text(json.dumps(sel))
    git(repo, "add", "results/selection.json")
    git(repo, "commit", "-q", "-m", "selection N1 again")
    assert S.main(["hold", "--out", str(out), *common]) == S.EXIT_INCOMPLETE and "INCOMPLETE" in capsys.readouterr().out
    assert json.loads((out / "hold.json").read_text())["meta"]["arms"] == ["N0", "O1", "O1p", "O2"] and "Arms without an output file" in (out / "hold.md").read_text()
    (out / "selection.json").write_text(json.dumps({**sel, "decision": "best_reported_for_planner", "selected": None, "planner_choice": None}))
    git(repo, "add", "results/selection.json")
    git(repo, "commit", "-q", "-m", "selection report")
    assert S.main(["hold", "--out", str(out), *common]) == S.EXIT_REFUSED and "planner_choice" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------------------------------------ the real val and dev tables with synthetic arm files
REAL_SETS = ("val", "dev")
_REAL: dict = {}


@pytest.fixture(scope="module")
def real_cache(tmp_path_factory):
    """The per-run kcal fallback caches of the collector merged into one (as namer2_price does): the true names of val and dev (gyoza, quickbread, ...) are priced from it."""
    have = [P.SET_CACHES[s] for s in K.SETS if P.SET_CACHES[s].exists()]
    if not all(P.SET_CACHES[s].exists() for s in ("val", "dev")):
        pytest.skip("the per-run kcal fallback caches (val, dev) are not in /home/nate/data/foodseg_main/namer2/caches")
    out = tmp_path_factory.mktemp("kcache") / "kcal_cache_all.json"
    rep = P.merge_caches(have, out)
    assert rep["conflicts"] == []
    return out


def real_tables():
    """The real val and dev collector tables (read once; never modified)."""
    for s in REAL_SETS:
        if s not in _REAL:
            if not S.default_collect_dir(s).joinpath("kcal_inputs.csv").exists() or not (REAL_NM2 / "data" / s / "instances.jsonl").exists():
                pytest.skip(f"the collector tables or the instance table of set {s} are not there")
            _REAL[s] = S.load_table(s)
    return dict(_REAL)


def real_world(tmp_path, real_cache) -> S.World:
    tables = real_tables()
    for s in REAL_SETS:                                                                   # the oracles' lists: a read-only copy of the real instance tables
        (S.nm2() / "data" / s).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REAL_NM2 / "data" / s / "instances.jsonl", S.nm2() / "data" / s / "instances.jsonl")
    return world_of(tables, real_cache)


def write_real_arm(arm: str, namefn, tables=None, status_of=None):
    """An arm file per real set with one record per linked instance: namefn(row) -> name (or None: status none)."""
    tables = tables or real_tables()
    for s, t in tables.items():
        recs, seen = [], set()
        for (sc, g), r in sorted(t.scored.items()):
            if not S.renamable(r) or (sc, S._inst(r)) in seen:
                continue
            seen.add((sc, S._inst(r)))
            nm = namefn(r)
            free = K.ARMS[arm][0] == "free"
            st = "ok" if nm else (status_of or "none")
            recs.append(rec(s, sc, S._inst(r), arm, status=st, choice=(nm if not free else (nm or None)), names=([nm, "second", "third"] if (free and nm) else None)))
        write_out(arm, s, recs)


def same_as_n0(R, arm):
    a, n = R["arms"][arm], R["arms"]["N0"]
    assert a["plate_values"] == n["plate_values"]                                              # equal floats, not approximately
    assert a["counts"].get("changed", 0) == 0
    for sc, x in a["scopes"].items():
        assert x["ape"] == n["scopes"][sc]["ape"] and x["levels"] == n["scopes"][sc]["levels"] and x["ape_diff"] == [0.0, 0.0, 0.0]


def test_real_tables_arms_that_change_no_name_equal_n0_exactly(tmp_path, real_cache):
    w = real_world(tmp_path, real_cache)
    t = real_tables()
    rows = [r for s in REAL_SETS for r in t[s].scored.values()]
    assert sum(1 for r in rows if S.renamable(r) and _nn(r["a5_name"]) != _nn(r["pred_name"])) > 20       # the A5 rule has something to do on these rows (A1 reassigned some names)
    write_real_arm("N1", lambda r: r["a5_name"])                                                 # (1) A5's own name for every instance
    write_real_arm("N2", lambda r: r["pred_name"].upper())                                       # (2) N0's name at the exact level, other spelling
    write_real_arm("N3", lambda r: None)                                                         # (3) status none everywhere
    write_real_arm("N4", lambda r: None, status_of="error")                                      # (4) failures everywhere
    write_real_arm("X2", lambda r: None, status_of="bad")                                        # (5) unparseable answers everywhere
    R = S.compute(w, ["N1", "N2", "N3", "N4", "X2"], list(REAL_SETS), "fit", judge=False, boot=quiet_boot(150))
    for a in ("N1", "N2", "N3", "N4", "X2"):
        same_as_n0(R, a)
        assert R["arms"][a]["counts"]["rows_covered"] == R["arms"][a]["counts"]["rows_to_name"] == 447
        assert R["arms"][a]["covered"]["val"]["kcal_pop_covered"] == 55 and R["arms"][a]["covered"]["dev"]["kcal_pop_covered"] == 21
    assert R["arms"]["N1"]["counts"]["agrees_with_a5"] == 447 and R["arms"]["N3"]["counts"]["status_none"] == 447 and R["arms"]["N4"]["counts"]["status_error"] == 447
    # N0 itself is the published FROZEN-1: 55 and 21 kcal-population plates, exact level 29.1 % on V (docs/NAMER2.md 0.2, results/frozen/val)
    assert R["sets"]["val"] == {"plates": 95, "kcal_pop_plates": 55, "items": 381} and R["sets"]["dev"] == {"plates": 21, "kcal_pop_plates": 21, "items": 66}
    assert R["arms"]["N0"]["scopes"]["val"]["levels"]["exact"][0] == pytest.approx(111 / 381)


def _nn(x):
    return CC.norm_name(x) if x else ""


def blank_a5(tmp_path, s: str) -> Path:
    """A copy of the real collector directory of set s whose a5_name column is empty (so the A5 rule cannot apply), for the arms that must reproduce O2 to the last bit."""
    src = S.default_collect_dir(s)
    dst = tmp_path / f"blank_{s}"
    dst.mkdir()
    shutil.copyfile(src / "kcal_scenes.csv", dst / "kcal_scenes.csv")
    with open(src / "kcal_inputs.csv", newline="") as fh, open(dst / "kcal_inputs.csv", "w", newline="") as out:
        rd = csv.DictReader(fh)
        w = csv.DictWriter(out, fieldnames=rd.fieldnames)
        w.writeheader()
        for r in rd:
            r["a5_name"] = ""
            w.writerow(r)
    return dst


def test_real_tables_an_arm_that_returns_the_true_name_reaches_100_percent_and_the_o2_plate_values(tmp_path, real_cache):
    tables = {s: S.load_table(s, blank_a5(tmp_path, s)) for s in real_tables()}                  # a5_name blanked: the true-name arm is then O2 exactly
    for s in REAL_SETS:
        (S.nm2() / "data" / s).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REAL_NM2 / "data" / s / "instances.jsonl", S.nm2() / "data" / s / "instances.jsonl")
    w = world_of(tables, real_cache)
    write_real_arm("N1", lambda r: r["true_name"], tables)
    R = S.compute(w, ["N1", *S.ORACLES], list(REAL_SETS), "fit", judge=False, boot=quiet_boot(150))
    a, o2 = R["arms"]["N1"], R["arms"]["O2"]
    assert a["scopes"]["pooled"]["levels"]["exact"] == o2["scopes"]["pooled"]["levels"]["exact"] and a["scopes"]["pooled"]["levels"]["exact"][0] == 1.0     # 100 % exact (every row is found here)
    assert a["scopes"]["pooled"]["levels"]["price"][0] == 1.0
    assert a["plate_values"] == o2["plate_values"] and len(a["plate_values"]) == 76                  # the plate values of the O2 oracle, bit for bit
    assert a["counts"]["changed"] == o2["counts"]["changed"] and a["counts"]["changed"] > 250
    assert a["scopes"]["pooled"]["ape"] == o2["scopes"]["pooled"]["ape"]
    assert o2["scopes"]["val"]["ape"][0] < R["arms"]["N0"]["scopes"]["val"]["ape"][0] / 2             # perfect names more than halve the median error on V


def test_real_tables_the_a1_corner_rows_keep_n0_s_name_under_the_a5_rule(tmp_path, real_cache):
    """With the real a5_name column the true-name arm is NOT O2 on the rows where A5 chose the true name but A1 reassigned another name to the instance: the arm agrees with A5, so the row keeps N0's name
    (docs/NAMER2.md 0.2).  The plates without such a row are O2's to the last bit."""
    w = real_world(tmp_path, real_cache)
    t = real_tables()
    corner = {(s, sc, g) for s in REAL_SETS for (sc, g), r in t[s].scored.items() if S.renamable(r) and _nn(r["a5_name"]) == _nn(r["true_name"]) != _nn(r["pred_name"])}
    assert len(corner) > 0
    write_real_arm("N1", lambda r: r["true_name"])
    R = S.compute(w, ["N1", *S.ORACLES], list(REAL_SETS), "fit", judge=False, boot=quiet_boot(150))
    rows = {(r["set"], r["scene"], r["gid"]): r for s in REAL_SETS for r in S.name_rows(w, "N1", s)}
    assert {k for k, r in rows.items() if r["found"] and _nn(r["new_name"]) != _nn(r["true_name"])} == corner
    ex = R["arms"]["N1"]["scopes"]["pooled"]["levels"]["exact"][0]
    assert ex == pytest.approx(1 - len(corner) / 447)
    bad = {(s, sc) for s, sc, g in corner}
    a, o2 = R["arms"]["N1"]["plate_values"], R["arms"]["O2"]["plate_values"]
    same = [k for k in a if S.key_of(k) not in bad]
    assert same and all(a[k] == o2[k] for k in same)
    # an arm that follows A5 on those rows and the truth elsewhere: the oracle O1 over the top-10 is the same rule, so it cannot beat the true-name arm
    assert R["arms"]["O1"]["scopes"]["pooled"]["levels"]["exact"][0] <= ex


def test_real_tables_coverage_of_a_plate_subset(tmp_path, real_cache):
    w = real_world(tmp_path, real_cache)
    t = real_tables()
    n0 = {s: P.plate_values(t[s], None, "drop") for s in REAL_SETS}
    pick = sorted(n0["val"])[:12]                                                                # 12 kcal-population plates of V, whole plates
    multi = [sc for sc in sorted(n0["val"])[12:] if sum(1 for (s2, g) in t["val"].scored if s2 == sc) >= 2]
    half = multi[0]                                                                              # a further plate with several rows, only its first row answered
    names = ["kiwi", "white rice", "apple", "pizza", "banana"]
    recs = []
    for (sc, g), r in sorted(t["val"].scored.items()):
        if S.renamable(r) and (sc in pick or (sc == half and g == min(gg for (s2, gg) in t["val"].scored if s2 == sc))):
            recs.append(rec("val", sc, S._inst(r), "N2", choice=names[g % len(names)]))
    write_out("N2", "val", recs)
    R = S.compute(w, ["N2"], list(REAL_SETS), "fit", judge=False, boot=quiet_boot(200))
    a = R["arms"]["N2"]
    covered_val = {S.key_of(k)[1] for k in a["plate_values"]}
    assert covered_val == set(pick) and half not in covered_val                                     # a partly answered plate is not covered
    assert a["covered"]["dev"]["covered_plates"] == 0 and a["scopes"]["dev"]["plates"] == 0 and a["scopes"]["dev"]["ape"] is None
    assert a["scopes"]["pooled"]["plates"] == 12 == a["scopes"]["val"]["plates"]
    n0_on = [n0["val"][sc] for sc in sorted(pick)]
    assert a["scopes"]["val"]["ape_n0"][0] == pytest.approx(float(np.median(n0_on))) and a["scopes"]["pooled"]["ape_n0"] == a["scopes"]["val"]["ape_n0"]    # N0 on the SAME 12 plates
    assert a["scopes"]["val"]["levels"]["plates"] <= 12 + 0 and a["scopes"]["val"]["levels"]["items"] == sum(1 for (sc, g), r in t["val"].scored.items() if sc in pick)
    q = a["qualification"]
    assert q["n_plates"] == 12 and set(q["per_set"]) == {"val"}                                      # the 0.8 comparison is on the covered plates only
    # the unchanged plates of the covered set: any plate none of whose answers changed keeps N0's value to the last bit
    rows = S.name_rows(w, "N2", "val")
    for sc in pick:
        if not any(r["changed"] for r in rows if r["scene"] == sc):
            assert a["plate_values"][f"val|{sc}"] == n0["val"][sc]


def test_real_tables_run_through_the_command_line_and_are_deterministic(tmp_path, real_cache, capsys):
    w = real_world(tmp_path, real_cache)
    t = real_tables()
    write_real_arm("N1", lambda r: r["a5_name"])
    names5 = ["kiwi", "white rice", "apple", "pizza", "banana"]
    write_real_arm("N5", lambda r: names5[int(r["gid"]) % 5])
    out = tmp_path / "res"
    for s in REAL_SETS:
        plant_identity(out, s, t[s])
    args = ["score", "--arms", "N1", "N5", "--sets", "val", "dev", "--out", str(out), "--no-judge", "--cache", str(real_cache)]
    assert S.main(args) == 0                                                                    # the default B = 10 000 and seed 20261205
    first = {f: (out / f).read_bytes() for f in ("tables.md", "tables.csv", "tables.json")}
    assert S.main(args) == 0
    assert {f: (out / f).read_bytes() for f in first} == first                                   # byte for byte
    T = json.loads(first["tables.json"])
    assert T["meta"]["B"] == 10000 and T["meta"]["seed"] == 20261205 and T["arms"]["N1"]["scopes"]["pooled"]["ape_diff"] == [0.0, 0.0, 0.0]
    assert T["arms"]["N0"]["scopes"]["pooled"]["plates"] == 76 and T["arms"]["N5"]["counts"]["changed"] > 100
    # arms with the same plate set get the same draws: N0's interval is the interval of numpy's draws on its 76 plate values
    pv = T["arms"]["N0"]["plate_values"]
    v = np.array([pv[k] for k in sorted(pv, key=lambda k: (S._rank(k.split("|")[0]), k.split("|")[1]))])
    ix = np.random.default_rng(20261205).integers(0, 76, size=(10000, 76))
    d = np.median(v[ix], axis=1)
    assert T["arms"]["N0"]["scopes"]["pooled"]["ape"] == [float(np.median(v)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
    assert S.main(["select", "--out", str(out)]) == 0
    assert json.loads((out / "selection.json").read_text())["selectable_scored"] == ["N1", "N5"]


def test_real_tables_prepare_lists_the_names_that_need_the_fallback(tmp_path, real_cache, capsys):
    real_world(tmp_path, real_cache)
    write_real_arm("N1", lambda r: "sourdough")                                                  # a SigLIP vocabulary name that has neither a table row nor a cached answer
    args = ["prepare", "--arms", "N1", "--sets", "val", "dev", "--cache", str(real_cache), "--results", str(tmp_path / "res")]
    assert S.main(args) == 0
    sd = S.scored_dir()
    need = (sd / "need_fallback.txt").read_text().splitlines()
    assert ("sourdough" in need) == P.needs_fallback("sourdough")
    rows = list(csv.DictReader(open(sd / "N1_val_names.csv")))
    assert len(rows) == 381 and sum(int(r["changed"]) for r in rows) > 300 and all(r["covered"] == "1" for r in rows)
    for r in rows[:5]:
        assert r["set"] == "val" and r["inst"] and r["true_name"] and r["n0_name"]


# ------------------------------------------------------------------------------------------------------------------------------ the train development set and the real sealed tables
def test_the_train_set_loads_from_the_directories_it_is_given_and_leaves_the_known_sets_alone(tmp_path, cache):
    rows = [srow("T1", 1, "kiwi", "apple", tk=100, pk=80), srow("T2", 1, "rice", "rice", tk=200, pk=190)]
    cd, pd = write_set(tmp_path, rows, tag="train")
    before = tuple(K.SETS)
    t = S.load_table("train", cd, pd)
    assert t.name == "train" and set(t.scored) == {("T1", 1), ("T2", 1)} and tuple(K.SETS) == before and all(r["hold"] == 0 for r in t.scored.values())
    with pytest.raises(FileNotFoundError):
        S.load_table("train", cd)                                                             # its published output is unknown unless it is given
    with pytest.raises(ValueError):
        S.load_table("test", cd, pd)
    write_out("N1", "train", [rec("train", "T1", 1, "N1", choice="kiwi"), rec("train", "T2", 1, "N1", choice="rice")])
    w = world_of({"train": t}, cache)
    R = S.compute(w, ["N1"], ["train"], "fit", judge=False, boot=quiet_boot())
    assert R["arms"]["N1"]["counts"]["changed"] == 1 and set(R["arms"]["N1"]["plate_values"]) == {"train|T1", "train|T2"} and R["sets"]["train"]["kcal_pop_plates"] == 2
    assert S.SET_LABEL["train"] == "T"
    md, _ = S.render(R, "fit")
    assert "T (train development set): not yet" not in md and "| T |" in md


def test_real_sealed_tables_hold_split_matches_the_declaration_when_they_exist(tmp_path, real_cache):
    """docs/NAMER2.md 0.2: the spent sealed set has 1209 scored items, 695 FIT items (225 of them on 91 kcal-population plates) and 514 HOLD items.  Skipped until the collector tables are there."""
    cd = REAL_NM2 / "collect" / "sealed"
    if not (cd / "kcal_inputs.csv").exists():
        pytest.skip(f"the sealed collector tables are not there yet ({cd})")
    assert S.default_collect_dir("sealed") == S.nm2() / "collect" / "sealed" and S.default_collect_dir("val") == REPO / "results" / "frozen" / "val"
    t = S.load_table("sealed", cd)
    holds = [r["hold"] for r in t.scored.values()]
    assert len(holds) == 1209 and sum(holds) == 514 and len(holds) - sum(holds) == 695
    w = world_of({"sealed": t}, real_cache)
    fit = S.name_rows(w, "N0", "sealed", "fit")
    assert len(fit) == 695 and all(r["hold"] == 0 for r in fit) and len(S.name_rows(w, "N0", "sealed", "hold")) == 514
    vals = P.plate_values(t, None, "drop")
    assert len(vals) == 91 and sum(1 for r in fit if r["scene"] in vals) == 225
    R = S.compute(w, [], ["sealed"], "fit", judge=False, boot=quiet_boot(100))
    assert R["sets"]["sealed"] == {"plates": len({r["scene"] for r in fit}), "kcal_pop_plates": 91, "items": 695}


# ------------------------------------------------------------------------------------------------------------------------------ the command line reports data problems in one line
def test_command_line_reports_data_problems_without_a_traceback(tmp_path, cache, capsys):
    base = ["--cache", str(cache), "--results", str(tmp_path / "res")]
    assert S.main(["prepare", "--arms", "N9", "--sets", "val", *base]) == S.EXIT_REFUSED and "unknown arm 'N9'" in capsys.readouterr().out
    assert S.main(["prepare", "--arms", "N1", "--sets", "val", "--collect-dir", "val", *base]) == S.EXIT_REFUSED and "expected SET=PATH" in capsys.readouterr().out
    assert S.main(["prepare", "--arms", "N1", "--sets", "val", "--cache", str(tmp_path / "no_cache.json")]) == S.EXIT_REFUSED and "kcal fallback cache" in capsys.readouterr().out
    out = tmp_path / "res"
    out.mkdir()
    (out / "tables.json").write_text(json.dumps({"meta": {"which": "fit", "B": 10, "seed": 1}, "arms": {"N1": {"plate_values": {"val|a": 1.0}}}}))      # no N0 in the stored tables
    assert S.main(["select", "--out", str(out)]) == S.EXIT_REFUSED and "N0" in capsys.readouterr().out and not (out / "selection.json").exists()
    (out / "tables.json").write_text(json.dumps({"meta": {"which": "hold", "B": 10, "seed": 1}, "arms": {}}))
    assert S.main(["select", "--out", str(out)]) == S.EXIT_REFUSED and "not a FIT table file" in capsys.readouterr().out
