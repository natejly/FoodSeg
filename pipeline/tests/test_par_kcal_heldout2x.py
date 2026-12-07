"""Tests of pipeline/eval/par_kcal_heldout2x.py (stage K9a3 of track PAR/kcal): the path test of the held-out scorer on the 243 development objects and the leave-one-object-out endpoint Q2x.

Everything here runs on SYNTHETIC fixtures with temporary paths (the fake pool, split file, id lists and tables of test_par_kcal_heldout2.py, which are imported).  Real files are read only for
metadata and committed results: the `id`, `origin`, `category` and `name` columns of the frozen residual file of version 2 (the 243 allowed objects), the two frozen tables, and the committed
census and path-test files.  No test calls a real mode on real paths: every mode test has its own temporary paths, so creating GO.txt cannot make pytest score the 102 objects.
"""
import csv
import dataclasses
import hashlib
import importlib.util
import json
import math
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

import test_par_kcal_heldout2 as T2
from test_par_kcal_heldout2 import HW1, HW2, STAND_INS, TABLE1, TABLE2, X_OBJECTS, ledger, no_read, tree_bytes, vfreeze, world      # noqa: F401  (fixtures)

from eval import par_kcal_heldout as H
from eval import par_kcal_heldout2 as S2
from eval import par_kcal_heldout2x as X
from eval import par_kcal_price as P
from eval import par_kcal_v2 as V

ORIGINS = ["development", "G1", "G2", "G3", "G3"]                                                   # origins of the five stand-ins in the made-up "243 list"


def write_resid(path, ids, origins):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "origin"])
        for i, o in zip(ids, origins):
            w.writerow([i, o])


def xctx(w, ids=None, origins=None, **kw):
    """The scorer's context of the `world` fixture as a CtxX whose 243 list is the five stand-ins (made-up resid file, sha256 and counts) and whose outputs are in the temporary directory."""
    ids = list(ids if ids is not None else w.stand_ins)
    origins = list(origins if origins is not None else ORIGINS[:len(ids)])
    resid = w.tmp / "resid_true_volume.csv"
    write_resid(resid, ids, origins)
    base = {f.name: getattr(w.ctx, f.name) for f in dataclasses.fields(S2.Ctx)}
    base.update(resid_path=resid, allowed_sha256=V.ids_sha256(ids), expected_counts=dict(Counter(origins)), out_dry243=w.tmp / "dry243", out_loo_dry=w.tmp / "loo_dry", out_loo=w.tmp / "loo")
    base.update(kw)
    return X.CtxX(**base)


def load_census():
    p = Path(S2.ROOT) / "results" / "par_kcal" / "scripts" / "k9_census.py"
    spec = importlib.util.spec_from_file_location("k9_census_under_test", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------------------------------------------------------------------ (a) the path test on the 243
def test_dry243_runs_the_scorer_path_on_the_made_up_list_and_reads_only_its_ids(world, ledger):
    w = world
    ctx = xctx(w)
    assert X.run_dry243(ctx) == 0
    asked = {i for lst in ledger["records"] + ledger["flags"] for i in lst}
    assert asked == set(w.stand_ins) and not (asked & set(w.ids)) and "other_mesh" not in asked and V.requested_ids() == frozenset(w.stand_ins)           # the ledger: exactly the list
    first = tree_bytes(ctx.out_dry243)
    assert set(first) == {*S2.OUTPUT_FILES, S2.SUMS}
    assert X.NOTICE_243 == "path test on development objects, not a result: both versions were fitted on these objects"
    assert all(first[n].decode().splitlines()[0] == f"# {X.NOTICE_243}" for n in first if n.endswith(".csv"))
    assert json.loads(first["run.json"])["notice"] == X.NOTICE_243 == json.loads(first["endpoints.json"])["notice"] and first["tables.md"].decode().startswith(f"> **{X.NOTICE_243}**")
    run = json.loads(first["run.json"])
    g_d = run["gates_internal"]["g_d"]
    assert run["mode"] == "dry243" and g_d["pass"] and g_d["ids_requested_that_are_among_the_102"] == 0 and g_d["ids_of_the_102_in_the_list"] == len(X_OBJECTS) and g_d["ids_allowed"] == len(STAND_INS)
    assert run["ids243"]["sha256_of_sorted_ids"] == V.ids_sha256(w.stand_ins) and run["ids243"]["counts_by_origin"] == dict(Counter(ORIGINS))
    assert {"par_kcal_heldout2x.py", "par_kcal_heldout2.py", "resid_true_volume.csv"} <= set(run["inputs_sha256"])                                          # this module, the scorer, the list of the 243
    rows = list(csv.DictReader(first["objects.csv"].decode().splitlines()[1:]))
    assert {r["group"] for r in rows} == {"DEV", "G1", "G2", "G3"} and len(rows) == len(STAND_INS)                                                      # development objects carry the label DEV
    assert Counter(r["status"] for r in rows) == {"R12": 2, "R2": 1, "R0": 2}
    assert X.run_dry243(ctx, out=str(w.tmp / "dry243b")) == 0
    assert tree_bytes(w.tmp / "dry243b") == first                                                                                                    # a second run is byte-identical


def test_dry243_refuses_before_the_pool_is_opened(world, monkeypatch):
    w = world
    no_read(monkeypatch)
    ids = w.stand_ins + ["x_apple_0"]                                                                       # one of the (made-up) 102 ids in the list of the 243
    ctx = xctx(w, ids=ids, origins=ORIGINS + ["G3"])
    with pytest.raises(S2.Refused, match="among the 102"):
        X.run_dry243(ctx)
    assert X.main(["dry243"], ctx=ctx) == 2 and not ctx.out_dry243.exists()
    ctx = xctx(w)
    ctx.allowed_sha256 = "0" * 64                                                                          # not the allow-list of version 2
    with pytest.raises(S2.Refused, match="allow-list"):
        X.run_dry243(ctx)
    ctx = xctx(w)
    ctx.expected_counts = {"development": 2, "G1": 1, "G2": 1, "G3": 1}                                    # the origins do not count as expected
    with pytest.raises(S2.Refused, match="by origin"):
        X.run_dry243(ctx)
    ctx = xctx(w)
    ctx.resid_path = w.tmp / "missing.csv"
    with pytest.raises(S2.Refused, match="missing"):
        X.run_dry243(ctx)
    ctx = xctx(w)
    ctx.ids_sha256 = "1" * 64                                                                              # the id file of the 102 is not the declared one
    with pytest.raises(S2.Refused, match="not the one that was declared"):
        X.run_dry243(ctx)
    ctx = xctx(w)

    def bad_freeze():
        raise H.FreezeError("1 file(s) differ from FREEZE.json")

    ctx.guards = bad_freeze
    assert X.main(["dry243"], ctx=ctx) == 2 and not ctx.out_dry243.exists()


def test_the_forbidden_list_stops_the_scorers_assembly_before_the_pool_is_opened(world, monkeypatch):
    w = world
    no_read(monkeypatch)
    with pytest.raises(PermissionError, match="forbidden"):
        S2.assemble_objects(w.stand_ins + ["x_kiwi_0"], {}, w.ctx, forbidden=w.ids)


def test_ledger_gate():
    allowed, forbidden = ["a", "b"], ["z"]
    assert X.ledger_gate({"a", "b"}, allowed, forbidden, "r")["pass"]
    assert not X.ledger_gate({"a"}, allowed, forbidden, "r")["pass"]                                       # an allowed id was not requested
    assert not X.ledger_gate({"a", "b", "c"}, allowed, forbidden, "r")["pass"]                             # an id outside the list was requested
    g = X.ledger_gate({"a", "b", "z"}, allowed, forbidden, "r")
    assert not g["pass"] and g["ids_requested_that_are_among_the_102"] == 1


def test_scaled_diff_and_csv_edit(tmp_path):
    assert X.scaled_diff(100.0, 100.5) == pytest.approx(0.5 / 100.5) and X.scaled_diff(0.0, 1e-12) == pytest.approx(1e-12) and X.scaled_diff(-2.0, -2.0) == 0.0
    p = tmp_path / "t.csv"
    p.write_text("# notice, with a comma\na,b,c\n1,,x\n2,3.5,\"y,z\"\n")
    j, old, new = X.change_csv_value(p, "b", lambda v: repr(float(v) * 2))                                  # the first non-empty value: row 1, the empty one is skipped
    assert (j, old, new) == (1, "3.5", "7.0")
    assert p.read_text() == "# notice, with a comma\na,b,c\n1,,x\n2,7.0,\"y,z\"\n"
    with pytest.raises(ValueError):
        X.change_csv_value(p, "c", lambda v: v, row=2)


def test_compare_batch_catches_a_changed_value_a_missing_row_and_a_changed_text():
    rows = [{"id": "a", "mass_F2": "100", "kcal_e0_S": "50", "mass_S": "90", "src_F2": "row", "kcal_e0_F2": "", "d_F2": "0.5", "kcal_e1_F2": "", "kcal_e1_S": "", "step_F2": "a", "row_n_F2": "3"},
            {"id": "b", "mass_F2": "200", "kcal_e0_S": "10", "mass_S": "180", "src_F2": "shipped rule", "kcal_e0_F2": "", "d_F2": "0.7", "kcal_e1_F2": "", "kcal_e1_S": "", "step_F2": "", "row_n_F2": ""}]
    num = (("mass", X._col("mass_g"), "mass_F2"), ("S mass", X._col("shipped_mass_g"), "mass_S"), ("S kcal", X._s_kcal("e0"), "kcal_e0_S"), ("S kcal e1", X._s_kcal("e1"), "kcal_e1_S"))
    txt = (("src", X._col("density_source"), "src_F2"), ("row_n", X._col("row_n"), "row_n_F2"))
    batch = [{"id": "a", "mass_g": "100.0", "shipped_mass_g": "90.0", "kcal100_e0": "55.5555555555556", "kcal100_e1": "", "density_source": "row", "row_n": "3"},
             {"id": "b", "mass_g": "200.0", "shipped_mass_g": "180.0", "kcal100_e0": "5.5555555555556", "kcal100_e1": "", "density_source": "shipped rule", "row_n": ""}]
    g = X.compare_batch(rows, batch, num, txt)
    assert g["pass"] and g["values_compared"] == 6 and g["text_values_compared"] == 4 and g["max_scaled_difference"] < 1e-12 and g["tolerance"] == 1e-9
    assert X._s_kcal("e1")(batch[0]) == ""                                                                  # no E1 value: empty on both sides is equal
    bad = [dict(batch[0], mass_g="100.5"), batch[1]]
    assert not X.compare_batch(rows, bad, num, txt)["pass"]
    assert not X.compare_batch(rows, batch[:1], num, txt)["pass"]                                         # a batch row is missing
    assert not X.compare_batch(rows, [batch[0], dict(batch[1], density_source="row")], num, txt)["pass"]  # a text differs
    assert not X.compare_batch(rows, [dict(batch[0], shipped_mass_g=""), batch[1]], num, txt)["pass"]     # a value that is empty on one side only


def test_status_table_needs_cells_for_every_status_that_occurs_and_forgives_r0_without_pairs():
    def obj(i, s, fam, ok="1"):
        return {"id": i, "status": s, "family": fam, "category": fam, "mass_ok": ok}

    rows = [obj("1", "R12", "a"), obj("2", "R2", "b"), obj("3", "R0", "c"), obj("4", "R0", "d", "0")]
    cells = [{"stratum": s} for s in ("all", "seen", "R12", "R2", "R0")]
    cov = [{"stratum": s} for s in ("all", "seen", "R12", "R2", "R0")]
    paired = [{"stratum": s} for s in ("all", "seen", "R12", "R2")]
    t = X.status_table(rows, cells, paired, cov)
    assert t["pass"] and t["by_status"]["R0"]["paired_rows"] == 0 and t["by_status"]["R0"]["families"] == 2 and t["by_status"]["R0"]["mass_ok_objects"] == 1 and t["by_status"]["R1"]["objects"] == 0
    assert not X.status_table(rows, [c for c in cells if c["stratum"] != "R2"], paired, cov)["pass"]       # R2 occurs and has no cells
    assert not X.status_table(rows, cells, [c for c in paired if c["stratum"] != "R12"], cov)["pass"]       # R12 occurs and has no paired rows
    assert not X.status_table(rows + [obj("5", "R1", "e")], cells, paired, cov)["pass"]                     # R1 has no stratum
    assert X.status_table(rows[:3], cells, paired, [c for c in cov if c["stratum"] != "R0"])["pass"] is False


def test_same_rows_gate_skips_the_family_label():
    a = [{"id": "1", "x": "5", "family": "A+B"}, {"id": "2", "x": "6", "family": "C"}]
    b = [{"id": "1", "x": "5", "family": "A"}]
    assert X.same_rows_gate(a, b, "t")["pass"]
    assert not X.same_rows_gate(a, [{"id": "1", "x": "7", "family": "A"}], "t")["pass"]
    assert not X.same_rows_gate(a, [{"id": "9", "x": "5", "family": "A"}], "t")["pass"]


def test_gate_indep_needs_zero_mismatches_on_the_clean_copy_and_some_on_the_changed_one(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    (d / "objects.csv").write_text("# n\nid,mass_F2\na,10\nb,20\n")
    (d / "cells.csv").write_text("# n\nline,n\nx,5\n")
    (d / "evidence").mkdir()
    (d / "evidence" / "keep.txt").write_text("not copied")
    original = {n: (d / n).read_text() for n in ("objects.csv", "cells.csv")}

    def fake(cmd, **kw):                                                                                    # a stand-in for the independent script: it compares the directory with the original
        where = Path(cmd[cmd.index("--dir") + 1])
        bad = sum((where / n).read_text() != t for n, t in original.items())
        return SimpleNamespace(returncode=1 if bad else 0, stdout=f"independent check of {where}: 40 checks, {bad} mismatches\n", stderr="")

    edits = [("objects.csv", "mass_F2", lambda x: str(float(x) * 1.01)), ("cells.csv", "n", lambda x: str(int(x) + 1))]
    g, t1, t2 = X.gate_indep(d, "k9_indep.py", tmp_path, tmp_path / "scratch", edits, runner=fake)
    assert g["pass"] and g["clean"] == {"exit_status": 0, "checks": 40, "mismatches": 0} and g["tampered_copy"]["mismatches"] == 2 and "evidence" not in {p.name for p in (tmp_path / "scratch" / "tamper").iterdir()}
    assert [c["new"] for c in g["changes_in_the_copy"]] == ["10.1", "6"] and (d / "objects.csv").read_text() == original["objects.csv"]       # the original is untouched
    always_clean = lambda cmd, **kw: SimpleNamespace(returncode=0, stdout="independent check of x: 40 checks, 0 mismatches\n", stderr="")      # noqa: E731  a checker that cannot see a change
    assert not X.gate_indep(d, "k9_indep.py", tmp_path, tmp_path / "scratch", edits, runner=always_clean)[0]["pass"]
    assert X.parse_indep("nothing") == {"checks": None, "mismatches": None}


def test_gate_second_run_compares_every_file_byte_for_byte(world):
    w = world
    ctx = xctx(w)
    assert X.run_dry243(ctx) == 0 and X.run_dry243(ctx, out=str(w.tmp / "second")) == 0
    g = X.gate_second_run(ctx.out_dry243, w.tmp / "second", ["dry243"], S2.OUTPUT_FILES)
    assert g["pass"] and g["files_compared"] == len(S2.OUTPUT_FILES) and g["differing"] == [] and g["second_run"] is None
    (w.tmp / "second" / "objects.csv").write_bytes((w.tmp / "second" / "objects.csv").read_bytes() + b" ")
    assert not X.gate_second_run(ctx.out_dry243, w.tmp / "second", ["dry243"], S2.OUTPUT_FILES)["pass"]                       # same SHA256SUMS.txt, different bytes
    ran = []
    fake = lambda cmd, **kw: ran.append(cmd) or SimpleNamespace(returncode=1, stdout="", stderr="boom")                          # noqa: E731
    g = X.gate_second_run(ctx.out_dry243, w.tmp / "nothing_here", ["dry243"], S2.OUTPUT_FILES, runner=fake)
    assert not g["pass"] and ran and ran[0][-3:-1] == ["dry243", "--out"] and g["second_run"]["exit_status"] == 1


def test_gate_batch_runs_both_batch_commands_and_compares(world, tmp_path):
    """The batch commands are replaced by a fake subprocess that writes what the real ones would for the made-up objects (exact copies of the objects' own values)."""
    w = world
    ctx = xctx(w)
    assert X.run_dry243(ctx) == 0
    rows = S2.read_csv_rows(ctx.out_dry243 / "objects.csv")

    def fake(cmd, **kw):
        v = cmd[cmd.index("--version") + 1]
        inp, out = Path(cmd[cmd.index("--in") + 1]), Path(cmd[cmd.index("--out") + 1])
        by = {r["id"]: r for r in rows}
        with open(out, "w", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(["id", "name", "volume_ml", "mass_g", "density_g_ml", "density_source", "row_n", "resolve_step", "shipped_mass_g", "kcal100_e0", "kcal_e0", "kcal100_e1", "kcal_e1"])
            for b in S2.read_csv_rows(inp):
                r = by[b["id"]]
                f_ = "F" + v
                wr.writerow([b["id"], b["name"], b["volume_ml"], r[f"mass_{f_}"], r[f"d_{f_}"], r[f"src_{f_}"], r[f"row_n_{f_}"], r["step_F2"] if v == "2" else ("a" if r["src_F1"] == "row" else ""),
                             r["mass_S"], r["kcal100_e0"], r[f"kcal_e0_{f_}"], r["kcal100_e1"], r[f"kcal_e1_{f_}"]])
        return SimpleNamespace(returncode=0, stdout="priced", stderr="")

    g = X.gate_batch(rows, tmp_path / "scratch", tmp_path / "evidence", runner=fake)
    assert g["pass"] and g["version_2"]["values_compared"] > 0 and g["version_1"]["values_compared"] > 0 and (tmp_path / "evidence" / "batch_in.csv").is_file()
    assert {p.name for p in (tmp_path / "evidence").iterdir()} == {"batch_in.csv", "batch_out_v1.csv", "batch_out_v2.csv"}
    rows[0]["mass_S"] = str(float(rows[0]["mass_S"]) * 1.001)                                              # a shipped-rule mass that differs from the batch output: caught
    assert not X.gate_batch(rows, tmp_path / "scratch2", tmp_path / "evidence2", runner=fake)["pass"]
    failing = lambda cmd, **kw: SimpleNamespace(returncode=2, stdout="", stderr="refused")                 # noqa: E731
    assert not X.gate_batch(rows, tmp_path / "scratch3", tmp_path / "evidence3", runner=failing)["pass"]


# ------------------------------------------------------------------------------------------------------------------------------ the census (to-do items of STATUS_K9a2.md)
def test_the_census_decision_equals_the_status_of_the_pricers_on_made_up_tables(world):
    census = load_census()
    pr = S2.Pricers(TABLE1, HW1, TABLE2, HW2)
    names = ["apple", "Apple", " APPLE ", "banana", "Banana", "kiwi", "mango", "carrot", "green apple", "bananas", "apple pie", "plum"]
    seen = Counter()
    with H.heldout_guards_lifted(world.fz):
        for n in names:
            res = pr.price(n, 100.0)
            want = S2.status_of(res["F1"], res["F2"])
            got = census.decide(n, TABLE1, TABLE2)
            assert got["status"] == want, n
            assert got["row_v1"] == int(res["F1"]["density_source"] == "row") and got["row_v2"] == int(res["F2"]["density_source"] == "row")
            seen[want] += 1
    assert set(seen) == {"R12", "R2", "R0"}                                                                 # every status that the made-up tables can give was exercised
    assert census.name_of("Chicken_Wings") == "chicken wings" and census.name_of(" Bell_Pepper ") == "bell pepper"


def test_the_name_rule_of_the_census_holds_on_the_243_allowed_objects():
    census = load_census()
    fields, rows = V._read_csv(V.V2_RESID_CSV)                                                              # the frozen file of version 2: the 243 allowed objects, categories and names only
    assert len(rows) == V.EXPECTED_TOTAL == 243 and V.ids_sha256([r["id"] for r in rows]) == V.ALLOWED_SHA256
    bad = [(r["id"], r["category"], r["name"]) for r in rows if census.name_of(r["category"]) != r["name"].strip().lower()]
    assert not bad, bad[:3]
    names = {}
    for r in rows:
        names.setdefault(r["category"], set()).add(r["name"])
    assert len(names) == 55 and all(len(v) == 1 for v in names.values())                                    # one name per category: the table builder asserts it


def test_the_census_status_equals_the_scorers_status_for_every_category_of_the_243():
    p = X.OUT_DRY243 / "objects.csv"
    if not p.is_file():
        pytest.skip("the path test on the 243 objects has not been committed yet")
    census = load_census()
    table1 = json.loads(H.TABLE_JSON.read_text())
    table2 = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA)
    status = {}
    for r in S2.read_csv_rows(p):
        status.setdefault(r["category"], set()).add(r["status"])
    assert len(status) == 55 and all(len(s) == 1 for s in status.values())
    for cat, st in status.items():
        assert census.decide(census.name_of(cat), table1, table2)["status"] == next(iter(st)), cat


# ============================================================================================================================ (b) the endpoint Q2x
PRICERS = lambda: S2.Pricers(TABLE1, HW1, TABLE2, HW2)                                                    # noqa: E731
GO_TEXT = "the owner's words and the time\n"


def loo_world(w):
    """(training objects, scored objects, left-out list of the 102) of the made-up 345: the 12 X objects are the scored ones (family labels of the id file), the X objects and the five stand-ins train."""
    ids243 = list(w.stand_ins)
    ids345 = sorted(set(w.ids) | set(ids243))
    objs, left = S2.assemble_objects(ids345, {**{i: "G" for i in ids243}, **{i: "U102" for i in w.ids}}, w.ctx)
    train, scored = X.relabel_scored(objs, S2.load_ids(w.ctx))
    return train, scored, [d for d in left if d["id"] in set(w.ids)]


def load_indep():
    p = Path(S2.ROOT) / "results" / "par_kcal" / "scripts" / "k9x_indep.py"
    spec = importlib.util.spec_from_file_location("k9x_indep_under_test", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def indep_root(tmp, name="root_indep"):
    """A root with the two half-widths files that k9x_indep.py reads (the made-up HW1 and HW2)."""
    root = Path(tmp) / name
    for rel, hw in (("results/par_kcal/frozen/halfwidths.json", HW1), ("results/par_kcal/v2/halfwidths.json", HW2)):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(json.dumps(hw))
    return root


def run_indep(d, root, capsys):
    rc = load_indep().main(["--dir", str(d), "--root", str(root)])
    out = capsys.readouterr().out
    return rc, X.parse_indep(out), out


def resum(d):
    """Rewrites SHA256SUMS.txt of an output directory (so that a changed copy is caught by the recomputation itself, not by the hash list)."""
    d = Path(d)
    (d / S2.SUMS).write_text("".join(f"{H.sha256_file(d / n)}  {n}\n" for n in sorted(X.OUTPUT_FILES_X)))


FROZEN_COLS = ["id", "category", "name", "family", "origin", "mass_ok", "mass_suspect", "kind", "volume_ml", "mass_true_g", "kcal_true", "kcal100_e0", "kcal100_e1", "d_true", "d_s", "dens_seen_dsh",
               "dens_seen_d", "dens_new", "seen_source", "seen_row_n", "r_mass_seen_dsh", "r_mass_seen_d", "r_mass_new", "r_kcal_e0_seen_dsh", "r_kcal_e0_seen_d", "r_kcal_e0_new",
               "r_kcal_e1_seen_dsh", "r_kcal_e1_seen_d", "r_kcal_e1_new"]


def write_frozen(w, ctx):
    """Made-up "frozen" files of version 2 for the five stand-ins: the residual csv written from par_kcal_v2.residual_records (inside the lift of the TEST guard) with the column set and the 12-digit
    format of the real file, and table.json with its sha file from par_kcal_price.write_table (nothing is read from the real frozen files)."""
    ids = list(w.stand_ins)
    objs, _ = S2.assemble_objects(ids, {i: "G" for i in ids}, w.ctx)
    for o, org in zip(sorted(objs, key=lambda o: o["id"]), ORIGINS):
        o["origin"] = org
    with V.guards_lifted(w.fz):
        recs = V.residual_records(objs)
    with open(ctx.resid_path, "w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(FROZEN_COLS)
        for r in recs:
            wr.writerow([r[c] if isinstance(r[c], str) else H.fnum(r[c]) for c in FROZEN_COLS])
    ctx.table2_path, ctx.table2_sha_path = w.tmp / "table2.json", w.tmp / "table2.sha256.txt"
    P.write_table(V.build_table_v2(objs), ctx.table2_path, ctx.table2_sha_path)
    return recs


# ------------------------------------------------------------------------------------------------------------------------------ the core: the scored object never trains
def test_the_scored_object_never_trains_and_a_leaking_builder_is_caught(world):
    w = world
    train, scored, _ = loo_world(w)
    base = X.loo_predict(train, scored, w.fz)
    i = next(k for k, o in enumerate(train) if o["id"] == "x_apple_0")
    changed = list(train)
    changed[i] = dict(train[i], mass_g=train[i]["mass_g"] * 1.5, d_true=train[i]["d_true"] * 1.5)         # the weight and density of the scored object, in memory
    again = X.loo_predict(changed, scored, w.fz)
    for mode in ("dsh", "d"):
        assert again["x_apple_0"][mode]["mass_g"] == base["x_apple_0"][mode]["mass_g"]                    # its own prediction is bit-identical
    assert again["x_apple_1"]["d"]["mass_g"] != base["x_apple_1"]["d"]["mass_g"]                          # a category mate's does move (the control)
    g = X.leak_probe(train, scored, w.fz)
    assert g["pass"] and g["probes"] == 6 and g["eligible_objects"] == 8 and all(p["own_dsh_unchanged"] and p["own_d_unchanged"] and p["mate_d_moved"] for p in g["details"])
    assert len({p["category"] for p in g["details"]}) == 3                                               # the probes are spread over the categories

    def leaky(objects, exclude_ids=(), flag="mass_ok"):                                                   # a builder that ignores exclude_ids: the scored object trains on itself
        return V.build_table_v2(objects, exclude_ids=(), flag=flag)

    leak = X.leak_probe(train, scored, w.fz, builder=leaky)
    assert not leak["pass"] and not any(p["own_d_unchanged"] for p in leak["details"])
    never = X.leak_probe(train, [o for o in scored if o["id"] in ("x_carrot_0", "x_mango_0")], w.fz)      # no probe object (no mate, or not mass-ok): not a pass
    assert not never["pass"] and never["probes"] == 0
    assert X.loo_predict(train, scored, w.fz, builder=leaky)["x_apple_0"]["d"]["mass_g"] != base["x_apple_0"]["d"]["mass_g"]


def test_a_single_object_category_has_no_row_and_a_not_mass_ok_object_does_not_train(world):
    w = world
    train, scored, left = loo_world(w)
    res = X.compute_x(train, scored, left, PRICERS(), w.fz, 200)
    by = {r["id"]: r for r in res["rows"]}
    assert [d["id"] for d in left] == ["x_peach_0"] and len(res["rows"]) == 11
    for i in ("x_carrot_0", "x_plum_0"):                                                                  # one object in the category: no row, priced by S, listed
        r = by[i]
        assert (r["loo_row"], r["src_L"], r["row_n_L"], r["step_L"]) == (0, "shipped rule", None, "") and r["mass_L"] == r["mass_S"] and r["d_L"] == r["d_S"]
    assert {d["id"]: d["reason"] for d in res["no_loo"]} == {"x_carrot_0": "single-object category", "x_plum_0": "single-object category"}
    assert (by["x_mango_0"]["mass_ok"], by["x_mango_0"]["loo_row"], by["x_mango_0"]["row_n_L"]) == (0, 1, 1)   # x_mango_0 does not train: the mango row holds g3_mango_0 alone
    assert by["x_apple_0"]["row_n_L"] == 4 and by["x_banana_0"]["row_n_L"] == 3 and by["x_kiwi_0"]["row_n_L"] == 2           # the category mates of the scored object (5 apples, 4 bananas, 3 kiwis in all)
    assert by["x_apple_0"]["n_train_L"] == 14 and by["x_mango_0"]["n_train_L"] == 15 and by["x_carrot_0"]["n_train_L"] == 14       # mass-ok training objects, the scored object excluded
    assert by["x_apple_0"]["t2_L"] is not None and by["x_apple_0"]["s2_L"] > 0
    cnt = res["counts"]["loo"]
    assert (cnt["objects_with_loo_row"], cnt["objects_without_loo_row"], cnt["q2x_primary_objects"], cnt["training_objects"], cnt["training_mass_ok"]) == (9, 2, 8, 16, 15)
    c_primary = S2._one(res["cells"], line="mass_primary", stratum="all", function="L", measure="mass", kind="all")
    c_all = S2._one(res["cells"], line="mass_all", stratum="all", function="L", measure="mass", kind="all")
    assert c_primary["n"] == 8 and c_all["n"] == 9                                                         # mango is in the line of all weighed objects only; carrot and plum in neither
    cat = {c["category"]: c for c in res["categories"]}
    assert (cat["Carrot"]["n_q2x"], cat["Carrot"]["n_no_loo_row"], cat["Carrot"]["d_L_gmean"]) == (0, 1, None) and cat["Apple"]["n_q2x"] == 3 and cat["Mango"]["n_mass_ok"] == 0
    with pytest.raises(AssertionError, match="no leave-one-out row although"):
        X.no_loo_rows([dict(by["x_apple_0"], loo_row=0)], train)                                          # a row-less object with a mass-ok mate is a bookkeeping bug


def test_cells_pairs_and_coverage_equal_a_plain_python_recomputation(world):
    w = world
    train, scored, left = loo_world(w)
    res = X.compute_x(train, scored, left, PRICERS(), w.fz, 200)
    rows = res["rows"]
    q = [r for r in rows if r["mass_ok"] == 1 and r["loo_row"] == 1]
    assert len(q) == 8
    for f in ("L", "S", "F2"):
        c = S2._one(res["cells"], line="mass_primary", stratum="all", function=f, measure="mass", kind="all")
        ape = [100 * abs(r[f"mass_{f}"] / r["mass_g"] - 1) for r in q]
        assert c["n"] == 8 and c["n_fam"] == len({r["family"] for r in q}) == 3 and c["median_ape"] == pytest.approx(statistics.median(ape)) and c["mean_ape"] == pytest.approx(statistics.mean(ape))
        assert c["median_signed"] == pytest.approx(statistics.median([100 * (r[f"mass_{f}"] / r["mass_g"] - 1) for r in q]))
    p = S2._one(res["paired"], line="mass_primary", stratum="all", measure="mass", A="L", B="S")
    diffs = [100 * abs(r["mass_L"] / r["mass_g"] - 1) - 100 * abs(r["mass_S"] / r["mass_g"] - 1) for r in q]
    assert p["n"] == 8 and p["median_of_diffs"] == pytest.approx(statistics.median(diffs)) and p["word"] == S2.NOT_ASSESSED == p["word_md"]            # 3 families: no word
    cv = S2._one(res["coverage"], line="mass_primary", stratum="all", function="L", quantity="mass")
    n_cov = sum(r["mass_L"] * math.exp(-0.15) <= r["mass_g"] <= r["mass_L"] * math.exp(0.15) for r in q)                                                 # the frozen half-width of source row (HW2)
    assert cv["n"] == 8 and cv["n_covered"] == n_cov and cv["h"] == 0.15 and cv["source"] == "row" and cv["share"] == pytest.approx(n_cov / 8)
    assert S2._one(res["coverage"], line="mass_primary", stratum="all", function="F2", quantity="mass")["n"] == 8
    strata = {sk: [r for r in q if r["status"] == sk] for sk in ("R12", "R2", "R0")}
    assert {sk: len(v) for sk, v in strata.items()} == {"R12": 3, "R2": 3, "R0": 2}                                                                      # apples, bananas, kiwis
    for sk, funcs in (("R12", ("S", "L", "F1", "F2")), ("R2", ("S", "L", "F2")), ("R0", ("S", "L"))):
        assert {c["function"] for c in res["cells"] if c["stratum"] == sk and c["line"] == "mass_primary" and c["kind"] == "all"} == set(funcs)
    assert {(c["A"], c["B"]) for c in res["paired"] if c["stratum"] == "R12" and c["line"] == "mass_primary"} == {("L", "S"), ("L", "F1"), ("L", "F2")}
    assert {(c["A"], c["B"]) for c in res["paired"] if c["stratum"] == "R0" and c["line"] == "mass_primary"} == {("L", "S")}
    assert not [c for c in res["cells"] if c["stratum"] == "seen"] and not [c for c in res["cells"] if c["line"] in ("mass_v1def", "mass_flagged", "kcal_flagged")]
    kc = S2._one(res["cells"], line="kcal_primary", stratum="all", function="L", measure="kcal_e0", kind="all")
    assert kc["n"] == sum(1 for r in rows if r["mass_suspect"] == 0 and r["kcal"] is not None and r["loo_row"] == 1)
    assert {c["function"] for c in res["cells"] if c["kind"] != "all"} == {"S", "L", "F2"} and {c["line"] for c in res["cells"] if c["kind"] != "all"} <= {"mass_primary", "kcal_primary"}
    ex = res["expectations"]
    assert ex["Q2x_paired_BETTER_if_12_families"]["applies"] is False and ex["Q2x_paired_BETTER_if_12_families"]["holds"] is None
    assert ex["Q2x_S_between_10_and_18"]["value"] == S2._one(res["cells"], line="mass_primary", stratum="all", function="S", measure="mass", kind="all")["median_ape"]
    assert res["endpoints"]["Q2x"]["L"]["n"] == 8 and res["endpoints"]["R2"]["paired_L_minus_F2"]["n"] == 3


def test_relabel_scored_keeps_the_training_labels_and_checks_the_bijection():
    objs = [{"id": "a", "family": "A+B"}, {"id": "b", "family": "A+B"}, {"id": "c", "family": "C"}, {"id": "t", "family": "T"}]
    ids = {"ids": ["a", "b", "c", "gone"], "family": {"a": "A", "b": "A", "c": "C", "gone": "Z"}}
    train, scored = X.relabel_scored(objs, ids)
    assert [o["family"] for o in scored] == ["A", "A", "C"] and [o["family"] for o in train] == ["A+B", "A+B", "C", "T"] and objs[0]["family"] == "A+B"      # copies: the training objects are untouched
    with pytest.raises(AssertionError, match="same partition"):
        X.relabel_scored(objs, {"ids": ["a", "b", "c"], "family": {"a": "A", "b": "B", "c": "C"}})            # one family split in two
    with pytest.raises(AssertionError, match="same partition"):
        X.relabel_scored(objs, {"ids": ["a", "c"], "family": {"a": "A", "c": "A"}})                           # two families merged


# ------------------------------------------------------------------------------------------------------------------------------ the guards and the one read of the real mode
def test_loo_score_refuses_without_go_txt_reads_nothing_and_the_preflight_reads_and_writes_nothing(world, monkeypatch):
    no_read(monkeypatch)
    w = world
    ctx = xctx(w)
    with pytest.raises(S2.Refused, match="GO.txt"):
        X.run_loo_score(ctx, "abcdef1")
    (w.tmp / "GO.txt").write_text("  \n")                                                                   # an empty file is no word
    with pytest.raises(S2.Refused, match="GO.txt"):
        X.run_loo_score(ctx, "abcdef1")
    assert X.main(["loo-score", "--commit", "abcdef1"], ctx=ctx) == 2 and X.main(["loo-score", "--commit", "abcdef1", "--preflight"], ctx=ctx) == 2 and not ctx.out_loo.exists()
    (w.tmp / "GO.txt").write_text(GO_TEXT)
    assert X.main(["loo-score", "--commit", "abcdef1", "--preflight"], ctx=ctx) == 0 and not ctx.out_loo.exists()      # every guard passes: still no pool record read, nothing written
    ctx.ids_path.write_text(ctx.ids_path.read_text() + " ")                                                    # the id file of the 102 is not the declared one
    with pytest.raises(S2.Refused, match="sha256"):
        X.run_loo_score(ctx, "abcdef1", preflight=True)
    ctx.ids_path.write_text(ctx.ids_path.read_text()[:-1])
    ctx = xctx(w)
    with pytest.raises(S2.Refused, match="hash"):
        X.run_loo_score(ctx, "xyz", preflight=True)
    ctx = xctx(w, ids=w.stand_ins + ["x_apple_0"], origins=ORIGINS + ["G3"])                                  # one of the 102 ids among the 243
    with pytest.raises(S2.Refused, match="among the 102"):
        X.run_loo_score(ctx, "abcdef1", preflight=True)
    ctx = xctx(w, allowed_sha256="0" * 64)
    with pytest.raises(S2.Refused, match="allow-list"):
        X.run_loo_score(ctx, "abcdef1")
    ctx = xctx(w)
    ctx.out_loo.mkdir()
    (ctx.out_loo / "cells.csv").write_text("x")                                                                # outputs already exist: it runs once
    with pytest.raises(S2.Refused, match="runs once"):
        X.run_loo_score(ctx, "abcdef1", preflight=True)
    assert X.main(["loo-score", "--commit", "abcdef1", "--preflight", "--out", str(w.tmp / "elsewhere")], ctx=ctx) == 0
    ctx.guards = lambda: (_ for _ in ()).throw(H.FreezeError("1 file(s) differ from FREEZE.json"))
    assert X.main(["loo-score", "--commit", "abcdef1"], ctx=ctx) == 2 and X.main(["loo-dry"], ctx=ctx) == 2 and X.main(["dry243"], ctx=ctx) == 2


def test_the_commit_check_of_the_real_mode_covers_this_module_its_runner_and_the_independent_check():
    assert set(S2.COMMIT_PATHS) < set(X.COMMIT_PATHS_X) and {X.MODULE_REL, X.RUNNER_REL, X.INDEPX_REL} <= set(X.COMMIT_PATHS_X)
    assert all((Path(S2.ROOT) / p).is_file() for p in X.COMMIT_PATHS_X)
    assert X.CtxX().commit_paths == X.COMMIT_PATHS_X and set(S2.OUTPUT_FILES) <= set(X.OUTPUT_FILES_X) and len(X.OUTPUT_FILES_X) == 11


def test_every_dry_mode_refuses_an_id_of_the_102_before_the_pool_is_opened(world, monkeypatch):
    w = world
    no_read(monkeypatch)
    V.reset_requests()                                                                                         # the ledger is a process-wide set: start empty
    for cmd, run in (("dry243", X.run_dry243), ("loo-dry", X.run_loo_dry)):
        ctx = xctx(w, ids=w.stand_ins + ["x_apple_0"], origins=ORIGINS + ["G3"])
        with pytest.raises(S2.Refused, match="among the 102"):
            run(ctx)
        assert X.main([cmd], ctx=ctx) == 2 and not ctx.out_dry243.exists() and not ctx.out_loo_dry.exists()
        ctx = xctx(w, allowed_sha256="0" * 64)
        with pytest.raises(S2.Refused, match="allow-list"):
            run(ctx)
    assert V.requested_ids() == frozenset()


def test_loo_score_reads_exactly_the_345_ids_runs_once_and_is_deterministic(world, ledger):
    w = world
    ctx = xctx(w)
    (w.tmp / "GO.txt").write_text(GO_TEXT)
    assert X.run_loo_score(ctx, "abcdef1") == 0
    ids345 = sorted(set(w.ids) | set(w.stand_ins))
    assert ledger["records"] == [ids345] and ledger["flags"] == [ids345] and V.requested_ids() == frozenset(ids345)                      # one read, exactly the 243 and the 102
    assert "other_mesh" not in V.requested_ids() and len(ids345) == len(X_OBJECTS) + len(STAND_INS)
    first = tree_bytes(ctx.out_loo)
    assert set(first) == {*X.OUTPUT_FILES_X, S2.SUMS} and not ctx.out_dry243.exists() and not ctx.out_loo_dry.exists()
    run = json.loads(first["run.json"])
    gi = run["gates_internal"]
    assert run["mode"] == "loo-score" and "notice" not in run and run["commit"]["given"] == "abcdef1" and run["go_txt_sha256"] == H.sha256_file(w.tmp / "GO.txt")
    assert gi["g_ledger"]["pass"] and gi["g_ledger"]["ids_allowed"] == len(ids345) and gi["g_leak"]["pass"] and gi["g_a5_same_rows"] is None            # no scoring of A5 in that directory
    assert run["counts"]["objects_scored"] == len(X_OBJECTS) - 1 and run["ids345"]["count"] == len(ids345) and {"par_kcal_heldout2x.py", "par_kcal_heldout2.py", "resid_true_volume.csv"} <= set(run["inputs_sha256"])
    assert not any(k in first["run.json"].decode() for k in ("written_at", "seconds")) and first["objects.csv"].decode().startswith("id,group,")
    rows = csv.DictReader(first["objects.csv"].decode().splitlines())
    assert {r["group"] for r in rows} == {"U102"}
    train = list(csv.DictReader(first["train.csv"].decode().splitlines()))
    assert len(train) == 16 and sum(r["scored"] == "1" for r in train) == 11 and {r["id"] for r in train if r["scored"] == "0"} == set(w.stand_ins)
    sums = dict(ln.split("  ")[::-1] for ln in first[S2.SUMS].decode().splitlines())
    assert set(sums) == set(X.OUTPUT_FILES_X) and all(hashlib.sha256(first[n]).hexdigest() == h.strip() for n, h in sums.items())
    with pytest.raises(S2.Refused, match="runs once"):                                                         # the one-run rule
        X.run_loo_score(ctx, "abcdef1")
    assert tree_bytes(ctx.out_loo) == first
    assert X.run_loo_score(ctx, "abcdef1", out=str(w.tmp / "loo2")) == 0 and tree_bytes(w.tmp / "loo2") == first                         # a second run is byte-identical
    assert X.main(["loo-score", "--commit", "abcdef1", "--out", str(w.tmp / "loo3")], ctx=ctx) == 0 and tree_bytes(w.tmp / "loo3") == first


def test_loo_score_compares_its_shared_columns_with_the_scoring_of_a5(world):
    w = world
    ctx = xctx(w)
    (w.tmp / "GO.txt").write_text(GO_TEXT)
    assert S2.run_score(w.ctx, "abcdef1") == 0                                                                # the declared scoring of A5 in the made-up world (its out_real)
    assert X.run_loo_score(ctx, "abcdef1") == 0
    g = json.loads((ctx.out_loo / "run.json").read_text())["gates_internal"]["g_a5_same_rows"]
    assert g["pass"] and g["objects_compared"] == len(X_OBJECTS) - 1 and g["values_compared"] > 500 and g["columns_skipped"] == ["family"] and len(g["a5_objects_csv_sha256"]) == 64
    X.change_csv_value(w.ctx.out_real / "objects.csv", "mass_S", lambda v: repr(float(v) * 1.01))              # a value of the scoring of A5 differs: recorded, outputs written, exit status 1
    assert X.run_loo_score(ctx, "abcdef1", out=str(w.tmp / "loo_b")) == 1
    gb = json.loads((w.tmp / "loo_b" / "run.json").read_text())["gates_internal"]["g_a5_same_rows"]
    assert not gb["pass"] and gb["mismatches"] and (w.tmp / "loo_b" / S2.SUMS).is_file()
    assert X.run_loo_score(ctx, "abcdef1", out=str(w.tmp / "loo_c"), a5_dir=str(w.tmp / "no_such_dir")) == 0      # no scoring of A5 there: the comparison is skipped


def test_a_table_builder_error_stops_the_real_run_before_any_output_is_written(world, capsys):
    w = world
    ctx = xctx(w)
    (w.tmp / "GO.txt").write_text(GO_TEXT)
    pool = ctx.pool_path
    pool.write_text(pool.read_text().replace('"id": "g1_apple_1", "category": "Apple", "name": "apple"', '"id": "g1_apple_1", "category": "Apple", "name": "green apple"'))
    assert X.main(["loo-score", "--commit", "abcdef1"], ctx=ctx) == 1
    assert "stopped" in capsys.readouterr().err and not ctx.out_loo.exists()                                   # nothing was written: the run can be repeated
    assert X.main(["loo-dry"], ctx=ctx) == 1 and "more than one name" in capsys.readouterr().err and not ctx.out_loo_dry.exists()


# ------------------------------------------------------------------------------------------------------------------------------ loo-dry: the reproduction of the frozen files
def test_loo_dry_reproduces_a_made_up_frozen_residual_file_and_table(world, ledger):
    w = world
    ctx = xctx(w)
    write_frozen(w, ctx)
    assert X.run_loo_dry(ctx) == 0
    asked = {i for lst in ledger["records"] + ledger["flags"] for i in lst}
    assert asked == set(w.stand_ins) and V.requested_ids() == frozenset(w.stand_ins)                          # exactly the 243 (here five), none of the 102
    first = tree_bytes(ctx.out_loo_dry)
    assert set(first) == {*X.OUTPUT_FILES_X, S2.SUMS}
    assert all(first[n].decode().splitlines()[0] == f"# {X.NOTICE_243}" for n in first if n.endswith(".csv")) and json.loads(first["run.json"])["notice"] == X.NOTICE_243
    assert first["tables.md"].decode().startswith(f"> **{X.NOTICE_243}**") and json.loads(first["endpoints.json"])["notice"] == X.NOTICE_243
    gi = json.loads(first["run.json"])["gates_internal"]
    gr, gt = gi["g_repro_resid"], gi["g_repro_table"]
    assert gr["pass"] and gr["tolerance"] == 1e-9 and gr["objects"] == 5 and gr["max_scaled_difference_loo_columns"] < 1e-9 and gr["max_scaled_difference_object_columns"] < 1e-9
    assert gr["numeric_values_compared"] > 80 and gr["text_values_compared"] == 5 * 5 and set(gr["not_reproduced"]) == {"dens_new", "r_mass_new", "r_kcal_e0_new", "r_kcal_e1_new"}
    assert gt["pass"] and gt["tolerance"] == 1e-12 and gt["max_scaled_difference"] < 1e-12 and gt["rows_compared"] == gt["rows_here"] == gt["rows_frozen"] and gt["rows_here"] >= 2
    assert gi["g_ledger"]["pass"] and gi["g_leak"]["pass"] and gi["g_leak"]["probes"] == 2                    # the two apples are each other's category mates
    assert X.run_loo_dry(ctx, out=str(w.tmp / "loo_dry2")) == 0 and tree_bytes(w.tmp / "loo_dry2") == first    # a second run is byte-identical
    rows = list(csv.DictReader(first["objects.csv"].decode().splitlines()[1:]))
    assert {r["group"] for r in rows} == {"DEV", "G1", "G2", "G3"} and Counter(r["loo_row"] for r in rows) == {"1": 2, "0": 3}


def test_loo_dry_fails_when_a_frozen_value_or_a_frozen_table_row_differs(world):
    w = world
    ctx = xctx(w)
    write_frozen(w, ctx)
    resid = ctx.resid_path.read_text()
    X.change_csv_value(ctx.resid_path, "r_mass_seen_dsh", lambda v: repr(float(v) + 1e-6))                     # a leave-one-out residual of the frozen file differs by 1e-6
    assert X.run_loo_dry(ctx, out=str(w.tmp / "a")) == 1 and X.main(["loo-dry", "--out", str(w.tmp / "a2")], ctx=ctx) == 1
    g = json.loads((w.tmp / "a" / "run.json").read_text())["gates_internal"]
    assert not g["g_repro_resid"]["pass"] and g["g_repro_resid"]["max_scaled_difference_loo_columns"] > 1e-9 and g["g_repro_table"]["pass"] and (w.tmp / "a" / S2.SUMS).is_file()
    ctx.resid_path.write_text(resid)
    X.change_csv_value(ctx.resid_path, "category", lambda v: v + "x")                                          # a text differs
    assert not X.repro_resid(*_resid_args(w, ctx))["pass"]
    ctx.resid_path.write_text(resid)
    X.change_csv_value(ctx.resid_path, "kcal_true", lambda v: "")                                              # a number against a blank
    assert not X.repro_resid(*_resid_args(w, ctx))["pass"]
    ctx.resid_path.write_text(resid)
    assert X.repro_resid(*_resid_args(w, ctx))["pass"]
    tab = json.loads(ctx.table2_path.read_text())
    key = sorted(tab["rows"])[0]
    tab["rows"][key]["d_row"] *= 1.0000001                                                                     # a table row differs by 1e-7
    P.write_table(tab, ctx.table2_path, ctx.table2_sha_path)
    assert X.run_loo_dry(ctx, out=str(w.tmp / "b")) == 1
    g = json.loads((w.tmp / "b" / "run.json").read_text())["gates_internal"]
    assert g["g_repro_resid"]["pass"] and not g["g_repro_table"]["pass"] and g["g_repro_table"]["max_scaled_difference"] > 1e-12 and key in g["g_repro_table"]["largest_difference_at"]


def _resid_args(w, ctx):
    """(scored objects, leave-one-out prices, frozen rows) of the made-up five, for a direct call of repro_resid."""
    objs, _ = S2.assemble_objects(w.stand_ins, {i: "G" for i in w.stand_ins}, w.ctx)
    return objs, X.loo_predict(objs, objs, w.fz), V._read_csv(ctx.resid_path)[1]


def test_repro_table_compares_every_field():
    base = {"estimator": "e", "key_rule": "k", "built_from": "b", "n_objects": 3, "n_categories": 1, "object_ids": ["a", "b", "c"], "excluded_ids": [], "t2": 0.1, "s2": 0.2, "version": "x",
            "rows": {"apple": {"category": "Apple", "name": "apple", "n": 3, "d_row": 0.5, "d_s": 0.6, "m": 0.01, "w": 0.4, "d_shrunk": 0.7}}}
    clone = lambda **kw: json.loads(json.dumps({**base, **kw}))                                               # noqa: E731
    g = X.repro_table(clone(version="other"), base)
    assert g["pass"] and g["max_scaled_difference"] == 0.0 and g["rows_compared"] == 1 and g["numeric_values_compared"] == 7
    for edit in (lambda t: t["rows"]["apple"].update(w=0.4 + 1e-9), lambda t: t["rows"]["apple"].update(n=2), lambda t: t["rows"]["apple"].update(name="x"), lambda t: t.update(t2=None),
                 lambda t: t.update(object_ids=["a", "b"]), lambda t: t.update(built_from="c"), lambda t: t["rows"].update(pear=dict(t["rows"]["apple"])), lambda t: t["rows"].pop("apple")):
        t = clone()
        edit(t)
        assert not X.repro_table(t, base)["pass"]
    assert X.repro_table(clone(t2=0.1 * (1 + 1e-13)), base)["pass"]                                            # within 1e-12: the same table


def test_gates_of_loo_dry_assemble_every_gate_and_a_failing_one_fails_the_run(world):
    w = world
    ctx = xctx(w)
    write_frozen(w, ctx)
    assert X.run_dry243(ctx) == 0 and X.run_loo_dry(ctx) == 0
    script = w.tmp / X.INDEPX_REL
    script.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(S2.ROOT) / X.INDEPX_REL, script)
    indep_root(w.tmp, name=".")                                                                               # the two half-widths files next to the copied script (ctx.root is the temporary directory)
    shutil.copytree(ctx.out_loo_dry, w.tmp / "second", ignore=shutil.ignore_patterns("evidence", "gates.json"))   # the second run: a byte-identical copy (a real second run is a subprocess)

    def runner(cmd, **kw):                                                                                    # the independent script runs for real; the verify commands are canned
        if cmd[-1] == "verify":
            return SimpleNamespace(returncode=0, stdout="FREEZE.json valid\nFREEZE_V2.json OK\n", stderr="")
        return subprocess.run(cmd, **kw)

    ctx.runner = runner
    assert X.main(["gates", "--mode", "loo-dry", "--second-dir", str(w.tmp / "second"), "--scratch", str(w.tmp / "scratch")], ctx=ctx) == 0
    g = json.loads((ctx.out_loo_dry / "gates.json").read_text())
    assert g["all_pass"] and g["mode"] == "loo-dry" and g["notice"] == X.NOTICE_243 and all(g[k]["pass"] for k in ("g_repro_resid", "g_repro_table", "g_ledger", "g_leak", "g_indep", "g_second_run", "g_status", "verify"))
    assert g["g_same_rows_dryrun243"]["pass"] and g["g_same_rows_dryrun243"]["columns_skipped"] == [] and g["g_indep"]["tampered_copy"]["mismatches"] > 0 and g["g_indep"]["clean"]["mismatches"] == 0
    assert g["g_repro_resid"]["tolerance"] == 1e-9 and g["g_repro_table"]["tolerance"] == 1e-12 and {c["column"] for c in g["g_indep"]["changes_in_the_copy"]} == {"mass_L", "n"}
    ev = ctx.out_loo_dry / "evidence"
    assert (ev / "NOTICE.txt").read_text() == X.NOTICE_243 + "\n" and {p.name for p in ev.iterdir()} == {"NOTICE.txt", "indep.txt", "indep_tamper.txt", "second_run_SHA256SUMS.txt", "verify_v1.txt", "verify_v2.txt"}
    (w.tmp / "second" / "cells.csv").write_bytes((w.tmp / "second" / "cells.csv").read_bytes() + b" ")      # a second run that differs: the gate fails and so does the command
    assert X.main(["gates", "--mode", "loo-dry", "--second-dir", str(w.tmp / "second"), "--scratch", str(w.tmp / "scratch")], ctx=ctx) == 1
    assert json.loads((ctx.out_loo_dry / "gates.json").read_text())["g_second_run"]["pass"] is False


# ------------------------------------------------------------------------------------------------------------------------------ the independent recomputation
def test_k9x_indep_recomputes_the_made_up_output_and_catches_every_change(world, capsys, tmp_path):
    w = world
    ctx = xctx(w)
    (w.tmp / "GO.txt").write_text(GO_TEXT)
    assert X.run_loo_score(ctx, "abcdef1") == 0
    root = indep_root(w.tmp)
    rc, res, out = run_indep(ctx.out_loo, root, capsys)
    assert rc == 0 and res["mismatches"] == 0 and res["checks"] > 1000, out
    scratch = tmp_path / "copies"

    def tampered(name, edit):
        d = scratch / name
        shutil.copytree(ctx.out_loo, d)
        edit(d)
        resum(d)                                                                                              # the hash list is right: only the recomputation can see the change
        return run_indep(d, root, capsys)

    cases = {"a leave-one-out mass": lambda d: X.change_csv_value(d / "objects.csv", "mass_L", lambda v: repr(float(v) * 1.01)),
             "a count of cells.csv": lambda d: X.change_csv_value(d / "cells.csv", "n", lambda v: str(int(v) + 1)),
             "a density of train.csv": lambda d: X.change_csv_value(d / "train.csv", "d_true", lambda v: repr(float(v) * 1.3)),                      # the first training object: every apple's table moves
             "a family of train.csv": lambda d: X.change_csv_value(d / "train.csv", "family", lambda v: v + "_other"),
             "a reason of no_loo_row.csv": lambda d: X.change_csv_value(d / "no_loo_row.csv", "reason", lambda v: "because"),
             "a share of coverage.csv": lambda d: X.change_csv_value(d / "coverage.csv", "n_covered", lambda v: str(int(v) + 1)),
             "a category count": lambda d: X.change_csv_value(d / "categories.csv", "n_q2x", lambda v: str(int(v) + 1)),
             "a missing cell": lambda d: (d / "cells.csv").write_text("".join((d / "cells.csv").read_text().splitlines(keepends=True)[:-2])),
             "a changed source": lambda d: X.change_csv_value(d / "objects.csv", "src_L", lambda v: "shipped rule" if v == "row" else "row")}
    for name, edit in cases.items():
        rc, res, out = tampered(name, edit)
        assert rc == 1 and res["mismatches"] > 0, name
    rc, res, out = tampered("a n_train of objects.csv", lambda d: X.change_csv_value(d / "objects.csv", "n_train_L", lambda v: str(int(v) + 1)))
    assert rc == 1 and "n_train_L" in out
    rc, res, out = tampered("a leave-one-out density", lambda d: X.change_csv_value(d / "objects.csv", "d_L", lambda v: repr(float(v) * 1.0001)))
    assert rc == 1 and "d_L" in out
    rc, res, out = tampered("nothing", lambda d: None)
    assert rc == 0 and res["mismatches"] == 0                                                                  # a copy with a rewritten hash list but no change is clean


def test_k9x_indep_cov_state_and_variance_components():
    mod = load_indep()
    assert mod.cov_state(100.0, 100.0, 0.1) == "in" and mod.cov_state(100.0, 130.0, 0.1) == "out" and mod.cov_state(100.0, 100.0 * math.exp(0.1), 0.1) == "tie"
    assert mod.cov_state(100.0, 100.0 * math.exp(0.1) * (1 + 1e-12), 0.1) == "tie" and mod.cov_state(100.0, 1.0, math.inf) == "in"
    groups = {"a": [0.1, 0.2, 0.15], "b": [-0.1, -0.05], "c": [0.0]}
    t2, s2 = mod.variance_components(groups)
    n = [3, 2, 1]
    mean = sum(sum(v) for v in groups.values()) / 6
    ssw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in groups.values())
    ssb = sum(len(v) * (sum(v) / len(v) - mean) ** 2 for v in groups.values())
    n0 = (6 - sum(k * k for k in n) / 6) / 2
    assert s2 == pytest.approx(ssw / 3) and t2 == pytest.approx(max(0.0, (ssb / 2 - ssw / 3) / n0))
    assert mod.variance_components({"a": [0.1, 0.2]}) is None and mod.variance_components({"a": [0.1], "b": [0.2]}) is None            # one family; no replication
    assert mod.variance_components({"a": [0.0, 0.0], "b": [0.0, 0.0, 0.0]}) == (0.0, 0.0)
