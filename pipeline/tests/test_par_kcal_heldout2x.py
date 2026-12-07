"""Tests of pipeline/eval/par_kcal_heldout2x.py (stage K9a3 of track PAR/kcal): the path test of the held-out scorer on the 243 development objects and the leave-one-object-out endpoint Q2x.

Everything here runs on SYNTHETIC fixtures with temporary paths (the fake pool, split file, id lists and tables of test_par_kcal_heldout2.py, which are imported).  Real files are read only for
metadata and committed results: the `id`, `origin`, `category` and `name` columns of the frozen residual file of version 2 (the 243 allowed objects), the two frozen tables, and the committed
census and path-test files.  No test calls a real mode on real paths: every mode test has its own temporary paths, so creating GO.txt cannot make pytest score the 102 objects.
"""
import csv
import dataclasses
import importlib.util
import json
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
