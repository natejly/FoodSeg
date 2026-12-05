"""eval.mfa_pop2: the MASS tables on two populations (track MAIN/mf3d-arms).  Synthetic fixtures: 8 scenes, 2 arms; the flags are chosen so that the two populations differ by exactly one scene (atwater only)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import mfa_pop2 as P  # noqa: E402

# scene -> (category, object id, source, audit flags, chain mass_suspect, kcal_ok, BASE mass APE, X mass APE)
SC = {
    "s1": ("a", "metafood3d_Cat_o1", "metafood3d", [], 0, 1, 10.0, 15.0),                      # no flag
    "s2": ("a", "metafood3d_Cat_o2", "metafood3d", ["atwater"], 1, 1, 20.0, 25.0),             # atwater only: in (ii), out of (i)
    "s3": ("b", "metafood3d_Cat_o3", "metafood3d", ["cat_density"], 1, 1, 30.0, 35.0),         # cat_density only: out of both
    "s4": ("b", "metafood3d_Cat_o4", "metafood3d", ["atwater", "cat_density"], 1, 1, 40.0, 45.0),   # both flags: out of both
    "s5": ("c", "polyhaven_x", "polyhaven", [], 1, 0, None, None),                             # open licence: no truth, out of both
    "s6": ("d", "metafood3d_Cat_o6", "metafood3d", [], 0, 1, 50.0, 100.0),                     # arm X misses this one (APE 100)
    "s7": ("e", "metafood3d_Cat_o7", "metafood3d", ["fill"], 0, 1, 60.0, 65.0),                # another flag only: not mass_suspect
    "s8": ("f", "metafood3d_Cat_o8", "metafood3d", [], 0, 0, None, None),                      # truth incomplete (kcal_ok 0)
}
CMAP = {s: v[0] for s, v in SC.items()}
ARMS = ("BASE", "X")


def _write(p: Path, header, rows):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def make_src(tmp: Path) -> Path:
    src = tmp / "src"
    src.mkdir()
    ki, ks = [], []
    for arm, ai in zip(ARMS, (6, 7)):
        for s, v in SC.items():
            ape = v[ai]
            found = 0 if (arm == "X" and s == "s6") else 1
            ki.append({"label": "auto", "arm": arm, "scene": s, "role": "scored", "gid": 1, "true_asset": v[1], "mass_suspect": v[4], "kcal_ok": v[5], "kcal_pop": int(v[5] == 1 and v[4] == 0),
                       "any_mass_suspect": v[4], "mass_ape": "" if ape is None else ape, "mass_signed": "" if (ape is None or not found) else ape, "kcal_ape": "" if ape is None else ape, "found": found})
            ki.append({"label": "auto", "arm": arm, "scene": s, "role": "extra", "gid": "", "true_asset": "", "mass_suspect": "", "kcal_ok": v[5], "kcal_pop": int(v[5] == 1 and v[4] == 0),
                       "any_mass_suspect": v[4], "mass_ape": "", "mass_signed": "", "kcal_ape": "", "found": ""})
            ks.append({"label": "auto", "arm": arm, "scene": s, "kcal_ok": v[5], "any_mass_suspect": v[4], "kcal_pop": int(v[5] == 1 and v[4] == 0), "true_mass_g": "" if ape is None else 100.0,
                       "pred_mass_g_all": 0.0 if not found else (0.0 if ape is None else 100.0 * (1 + ape / 100.0))})
    _write(src / "kcal_inputs.csv", list(ki[0].keys()), ki)
    _write(src / "kcal_scenes.csv", list(ks[0].keys()), ks)
    return src


def make_audit(tmp: Path, plan_flags=None) -> tuple[Path, Path]:
    plan, audit = tmp / "plan.jsonl", tmp / "audit.csv"
    with open(plan, "w") as f:
        f.write("THIS LINE IS NOT JSON AND HOLDS NO DEV OBJECT: a TEST-category decoy that must never be parsed\n")
        for s, v in SC.items():
            f.write(json.dumps({"id": v[1], "source": v[2], "category": "Cat", "object": v[1].split("_")[-1], "audit_flags": (plan_flags or {}).get(s, v[3]) if v[2] == "metafood3d" else None,
                                "mass_suspect": bool(v[4])}) + "\n")
    with open(audit, "w", newline="") as f:
        f.write("key,category,in_pool_51,flags\n")
        f.write("Decoy__never_parsed,Decoy,False,\"unterminated\n")          # an unparsable decoy row for a non-DEV object
        for s, v in SC.items():
            if v[2] == "metafood3d":
                f.write(f"Cat__{v[1].split('_')[-1]},Cat,False,{'|'.join(v[3])}\n")
    return plan, audit


def test_flags_counts_and_the_two_populations(tmp_path):
    src = make_src(tmp_path)
    plan, audit = make_audit(tmp_path)
    rows = P.build_flags(P.FS.read_csv(src / "kcal_inputs.csv"), CMAP, plan, audit)
    by = {r["scene"]: r for r in rows}
    assert by["s2"]["atwater"] == 1 and by["s2"]["cat_density"] == 0 and by["s2"]["mass_suspect_chain"] == 1 and by["s2"]["mass_suspect_ii"] == 0
    assert by["s4"]["atwater"] == 1 and by["s4"]["cat_density"] == 1 and by["s4"]["mass_suspect_ii"] == 1
    assert by["s5"]["open_licence"] == 1 and by["s5"]["mass_suspect_ii"] == 1 and by["s5"]["kcal_ok"] == 0
    assert by["s7"]["other_flags"] == "fill" and by["s7"]["mass_suspect_chain"] == 0 and by["s7"]["mass_suspect_ii"] == 0
    C = P.flag_counts(rows)
    assert (C["cat_density"], C["atwater"], C["both_flags"], C["atwater_only"], C["cat_density_only"], C["open_licence"]) == (2, 2, 1, 1, 1, 1)
    assert (C["removed_by_the_chain_rule"], C["removed_in_population_ii"], C["kept_in_i"], C["kept_in_ii"]) == (4, 3, 4, 5)
    assert C["mass_population_i"] == {"n_items": 3, "n_categories": 3}                         # s1, s6, s7 (s8 has no complete truth)
    assert C["mass_population_ii"] == {"n_items": 4, "n_categories": 3}                        # + s2 (category a, as s1)
    assert C["mass_population_all"]["n_items"] == 6 and C["objects"]["atwater_only"] == ["metafood3d_Cat_o2"]


def test_only_the_dev_objects_lines_are_parsed(tmp_path, monkeypatch):
    plan, audit = make_audit(tmp_path)
    ids = {v[1] for v in SC.values()}
    assert set(P.read_plan(plan, ids)) == ids                                                # the non-JSON decoy line would raise if it were parsed
    calls = []
    real = P.csv.reader
    monkeypatch.setattr(P.csv, "reader", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    keys = {f"Cat__{v[1].split('_')[-1]}" for v in SC.values() if v[2] == "metafood3d"}
    got = P.read_audit(audit, keys)
    assert set(got) == keys and len(calls) == 1 + len(keys)                                  # the header and the 7 DEV lines only; the decoy row of another object is never parsed


def test_the_audit_files_must_agree_and_the_chain_flag_must_follow_the_flags(tmp_path):
    src = make_src(tmp_path)
    kc = P.FS.read_csv(src / "kcal_inputs.csv")
    plan, audit = make_audit(tmp_path, plan_flags={"s2": ["cat_density"]})                     # plan file and audit.csv disagree on s2
    with pytest.raises(SystemExit, match="audit.csv says"):
        P.build_flags(kc, CMAP, plan, audit)
    plan, audit = make_audit(tmp_path, plan_flags={"s2": []})
    with pytest.raises(SystemExit, match="REFUSED"):                                         # plan says no flag (and audit.csv says atwater): refused before the chain-flag rule
        P.build_flags(kc, CMAP, plan, audit)
    kc2 = [dict(r) for r in kc]
    for r in kc2:                                                                            # the chain called s1 suspect although it carries no flag
        if r["scene"] == "s1" and r["role"] == "scored":
            r["mass_suspect"] = "1"
    plan, audit = make_audit(tmp_path)
    with pytest.raises(SystemExit, match="chain's mass_suspect"):
        P.build_flags(kc2, CMAP, plan, audit)
    with pytest.raises(SystemExit, match="not the DEV scenes"):
        P.build_flags(kc, {k: v for k, v in CMAP.items() if k != "s8"}, plan, audit)


def test_with_flag_follows_the_population_rule_and_keeps_blanks(tmp_path):
    src = make_src(tmp_path)
    kc = P.FS.read_csv(src / "kcal_inputs.csv")
    chain = {s: v[4] for s, v in SC.items()}
    again = P.with_flag(kc, chain)
    assert [(r["mass_suspect"], r["any_mass_suspect"], r["kcal_pop"]) for r in again] == [(r["mass_suspect"], r["any_mass_suspect"], r["kcal_pop"]) for r in kc]     # (i) reproduces the chain's rows
    ii = dict(chain, s2=0)
    new = P.with_flag(kc, ii)
    s2 = [r for r in new if r["scene"] == "s2"]
    assert all(r["any_mass_suspect"] == "0" and r["kcal_pop"] == "1" for r in s2) and [r["mass_suspect"] for r in s2 if r["arm"] == "BASE"] == ["0", ""]
    s5 = [r for r in new if r["scene"] == "s5"]
    assert all(r["kcal_pop"] == "0" for r in s5)                                             # no complete truth: never in a population


def test_mass_tables_ii_adds_exactly_the_atwater_only_scene(tmp_path):
    src = make_src(tmp_path)
    kc, sc = P.FS.read_csv(src / "kcal_inputs.csv"), P.FS.read_csv(src / "kcal_scenes.csv")
    chain = {s: v[4] for s, v in SC.items()}
    ii = dict(chain, s2=0)
    Ti = P.mass_tables(P.with_flag(kc, chain), P.with_flag(sc, chain), CMAP, 40)
    Tii = P.mass_tables(P.with_flag(kc, ii), P.with_flag(sc, ii), CMAP, 40)
    assert Ti["mass"]["n_items"] == 3 and Tii["mass"]["n_items"] == 4 and Tii["mass_incl_suspect"]["n_items"] == 6
    assert Ti["mass"]["arms"]["BASE"]["median_mass_ape"][0] == pytest.approx(np.median([10, 50, 60]))
    assert Tii["mass"]["arms"]["BASE"]["median_mass_ape"][0] == pytest.approx(np.median([10, 20, 50, 60]))
    assert Tii["mass"]["arms"]["X"]["median_mass_ape"][0] == pytest.approx(np.median([15, 25, 100, 65]))     # the missed item counts APE 100
    assert Tii["mass"]["arms"]["X"]["median_mass_signed_found"][0] == pytest.approx(np.median([15, 25, 65]))     # signed error over found items only
    assert Tii["plate_mass"]["arms"]["X"]["median_plate_mass_ape"][0] == pytest.approx(np.median([15, 25, 100, 65]))
    assert Tii["mass"]["arms"]["BASE"]["n_scenes"] == 3 and Ti["mass"]["arms"]["BASE"]["n_scenes"] == 3     # clusters = categories a, d, e (s1 and s2 share a)
    # the same rows give the same point values with the scene as the cluster
    Ts = P.mass_tables(P.with_flag(kc, ii), P.with_flag(sc, ii), None, 40)
    assert Ts["mass"]["arms"]["X"]["median_mass_ape"][0] == pytest.approx(Tii["mass"]["arms"]["X"]["median_mass_ape"][0])


def test_by_category_mass(tmp_path):
    src = make_src(tmp_path)
    kc = P.FS.read_csv(src / "kcal_inputs.csv")
    chain = {s: v[4] for s, v in SC.items()}
    ii = dict(chain, s2=0)
    ri = {(r["category"], r["arm"]): r for r in P.by_category_mass(P.with_flag(kc, chain), CMAP)}
    rii = {(r["category"], r["arm"]): r for r in P.by_category_mass(P.with_flag(kc, ii), CMAP)}
    assert ri[("a", "BASE")]["n_mass_pop"] == 1 and ri[("a", "BASE")]["median_mass_ape"] == 10.0        # s2 (atwater only) is out of (i)
    assert rii[("a", "BASE")]["n_mass_pop"] == 2 and rii[("a", "BASE")]["median_mass_ape"] == 15.0
    assert ri[("b", "BASE")]["n_mass_pop"] == 0 and rii[("b", "BASE")]["median_mass_ape"] is None      # cat_density (and both flags) out of both


def _json_for(src: Path, flags: list[dict], B: int = 30) -> dict:
    kc, sc = P.FS.read_csv(src / "kcal_inputs.csv"), P.FS.read_csv(src / "kcal_scenes.csv")
    ms = {"i": {r["scene"]: r["mass_suspect_chain"] for r in flags}, "ii": {r["scene"]: r["mass_suspect_ii"] for r in flags}}
    J = {"category": {}, "scene": {}, "by_category": {}}
    for clus, cm in (("category", CMAP), ("scene", None)):
        for w in P.POPS:
            J[clus][w] = P.mass_tables(P.with_flag(kc, ms[w]), P.with_flag(sc, ms[w]), cm, B)
    for w in P.POPS:
        J["by_category"][w] = P.by_category_mass(P.with_flag(kc, ms[w]), CMAP)
    return J


def test_check_recomputes_independently_and_detects_a_tampered_value(tmp_path):
    src = make_src(tmp_path)
    plan, audit = make_audit(tmp_path)
    flags = P.build_flags(P.FS.read_csv(src / "kcal_inputs.csv"), CMAP, plan, audit)
    out = tmp_path / "pop2"
    out.mkdir()
    with open(out / "flags.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=P.FLAG_COLS)
        w.writeheader()
        w.writerows(flags)
    J = _json_for(src, flags)
    (out / "mass_two_populations.json").write_text(json.dumps(J, default=float))
    ns = argparse.Namespace(src=src, flags=out / "flags.csv", pop2=out)
    P.cmd_check(ns)
    res = json.loads((out / "check.json").read_text())
    assert res["ok"] and res["point_values_compared"] > 50 and res["population_i_reproduces_the_chains_tables"] == {"category": "not checked (file missing)", "scene": "not checked (file missing)"}
    J = json.loads((out / "mass_two_populations.json").read_text())
    J["category"]["ii"]["mass"]["arms"]["X"]["median_mass_ape"][0] += 0.5                      # tamper with one point value
    (out / "mass_two_populations.json").write_text(json.dumps(J, default=float))
    with pytest.raises(SystemExit):
        P.cmd_check(ns)
    assert not json.loads((out / "check.json").read_text())["ok"]


def test_markdown_has_both_populations_and_the_counts(tmp_path):
    src = make_src(tmp_path)
    plan, audit = make_audit(tmp_path)
    flags = P.build_flags(P.FS.read_csv(src / "kcal_inputs.csv"), CMAP, plan, audit)
    J = _json_for(src, flags)
    T = {w: J["category"][w] for w in P.POPS}
    md = P.overall_md(T, flags, "Overall", "food category")
    assert "Population (i): n = 3 items (= plates), 3 categories" in md and "Population (ii): n = 4 items (= plates), 3 categories" in md
    assert "| BASE |" in md and "| X |" not in md                                       # the arm order is the declared one: an unknown arm is not listed
    cm = P.counts_md(P.flag_counts(flags))
    assert "flag `atwater`" in cm and "removed in population (ii)" in cm
