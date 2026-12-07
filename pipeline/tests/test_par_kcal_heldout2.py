"""Tests of pipeline/eval/par_kcal_heldout2.py (stage K9a of track PAR/kcal): the scorer of the one scoring of the frozen versions 1 and 2 on the 102 held-out pool meshes.

Everything here runs on SYNTHETIC fixtures (a fake pool, a fake split file, made-up id lists, made-up tables and half-widths).  The only test on real files reads ids and split labels
(metadata): the id list, heldout_ids.json and the id, category and split fields of SPLIT_v2.json.  No test calls the real mode on real paths: every real-mode test uses a context
whose paths are in a temporary directory.
"""
import csv
import hashlib
import json
import math
import statistics
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from eval import par_kcal_heldout as H
from eval import par_kcal_heldout2 as S2
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

GROUPS = [["Kiwi", "Mango"]]
# id, category, name, volume, mass (None: no sheet weight), mass_suspect, audit flags, kcal (None: no sheet kcal)
X_OBJECTS = [("x_apple_0", "Apple", "apple", 200.0, 120.0, False, None, "d"), ("x_apple_1", "Apple", "apple", 220.0, 160.0, False, None, "d"), ("x_apple_2", "Apple", "apple", 180.0, 100.0, False, None, "d"),
             ("x_banana_0", "Banana", "banana", 150.0, 140.0, False, None, "d"), ("x_banana_1", "Banana", "banana", 160.0, 150.0, False, None, "d"),
             ("x_banana_2", "Banana", "banana", 170.0, 120.0, False, None, "d"), ("x_kiwi_0", "Kiwi", "kiwi", 100.0, 95.0, False, None, "d"), ("x_kiwi_1", "Kiwi", "kiwi", 110.0, 100.0, False, None, "d"),
             ("x_mango_0", "Mango", "mango", 300.0, 250.0, True, ["cat_density"], "d"), ("x_carrot_0", "Carrot", "carrot", 100.0, 70.0, False, None, None),
             ("x_plum_0", "Plum", "plum", 90.0, 80.0, True, "atwater", "d"), ("x_peach_0", "Peach", "peach", 100.0, None, False, None, "d")]
STAND_INS = [("g1_apple_0", "Apple", "apple", 200.0, 110.0), ("g1_apple_1", "Apple", "apple", 210.0, 130.0), ("g2_banana_0", "Banana", "banana", 150.0, 130.0),
             ("g3_kiwi_0", "Kiwi", "kiwi", 100.0, 90.0), ("g3_mango_0", "Mango", "mango", 250.0, 200.0)]


def rec(i, cat, name, vol, mass, susp=False, flags=None, kcal="d"):
    k = None if (kcal is None or mass is None) else mass * 1.1
    return {"id": i, "category": cat, "name": name, "mass_g": mass, "volume_ml": vol, "kcal": k, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0, "fndds_code": 123,
            "density_g_ml": None if mass is None else mass / vol, "mass_suspect": susp, "status": "ok", "source": "fake", "audit_flags": flags, "extra_field": "never kept"}


def table_row(cat, name, n, d):
    return {"category": cat, "name": name, "n": n, "d_row": d, "d_s": 0.5, "m": 0.0, "w": 0.5, "d_shrunk": d}


def hw(row, shipped):
    return {"half_widths": {f"{q}|{s}": {"h": h} for q in ("mass", "kcal_e0", "kcal_e1") for s, h in (("row", row), ("shipped rule", shipped))}}


TABLE1 = {"version": "fake 1", "rows": {"apple": table_row("Apple", "apple", 3, 0.80)}, "t2": 0.02, "s2": 0.01}
TABLE2 = {"version": "fake 2", "rows": {"apple": table_row("Apple", "apple", 3, 0.70), "banana": table_row("Banana", "banana", 4, 0.95)}, "t2": 0.02, "s2": 0.01}
HW1, HW2 = hw(0.10, 0.25), hw(0.15, 0.30)


@pytest.fixture
def vfreeze(tmp_path):
    (tmp_path / "f1.txt").write_text("a")
    d = tmp_path / "results" / "par_kcal" / "frozen"
    d.mkdir(parents=True)
    (d / "FREEZE.json").write_text(json.dumps({"files": {"f1.txt": H.sha256_file(tmp_path / "f1.txt")}}))
    return H.validate_freeze(root=tmp_path, required=())


@pytest.fixture
def world(tmp_path, vfreeze):
    recs = [rec(*o[:7], kcal=o[7]) for o in X_OBJECTS] + [rec(i, c, n, v, m) for i, c, n, v, m in STAND_INS] + [rec("other_mesh", "Peach", "peach", 100.0, 80.0)]
    pool = tmp_path / "pool.jsonl"
    with open(pool, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
            if r["id"] == "x_apple_0":
                f.write("\n")
    meshes = [{"id": r["id"], "category": r["category"], "split": "train" if r["id"].startswith("g3") else "test", "volume_ml": 1.0} for r in recs]
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"meshes": meshes, "families": GROUPS}))
    held = tmp_path / "heldout_ids.json"
    held.write_text(json.dumps({"G1": [{"id": "g1_apple_0"}, {"id": "g1_apple_1"}], "G2": [{"id": "g2_banana_0"}], "G3": [{"id": "g3_kiwi_0"}, {"id": "g3_mango_0"}], "OL": []}))
    fam = T.family_map({o[1] for o in X_OBJECTS}, GROUPS)
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"objects": [{"id": o[0], "category": o[1], "family": fam[o[1]], "split": "test"} for o in X_OBJECTS]}, indent=1) + "\n")
    info = {"freeze_v1": {"file": "f", "sha256": "x", "files_validated": 1}, "freeze_v2": {"file": "g", "files": 1}, "pipeline_check": {}}
    ctx = S2.Ctx(root=tmp_path, pool_path=pool, split_path=split, heldout_path=held, ids_path=ids, ids_sha256=H.sha256_file(ids), ids_count=len(X_OBJECTS), go_path=tmp_path / "GO.txt",
                 out_real=tmp_path / "out", out_dry=tmp_path / "dry", committed_dir=None, boot=200, guards=lambda: (vfreeze, info), pricers=lambda: S2.Pricers(TABLE1, HW1, TABLE2, HW2))
    return SimpleNamespace(ctx=ctx, tmp=tmp_path, fz=vfreeze, ids=[o[0] for o in X_OBJECTS], stand_ins=[s[0] for s in STAND_INS])


@pytest.fixture
def ledger(monkeypatch):
    """An instrumented reader: the ids that reach the pool readers (records and flags)."""
    seen = {"records": [], "flags": []}
    orig_rec, orig_flags = H.read_pool_records, V._read_flags

    def rec_wrap(pool_path, ids, allowed):
        seen["records"].append(sorted(str(i) for i in ids))
        return orig_rec(pool_path, ids, allowed)

    def flag_wrap(pool_path, want):
        seen["flags"].append(sorted(str(i) for i in want))
        return orig_flags(pool_path, want)

    monkeypatch.setattr(H, "read_pool_records", rec_wrap)
    monkeypatch.setattr(V, "_read_flags", flag_wrap)
    return seen


def no_read(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the pool must not be read before every guard has passed")

    monkeypatch.setattr(H, "read_pool_records", boom)
    monkeypatch.setattr(V, "_read_flags", boom)


def tree_bytes(d):
    d = Path(d)
    return {p.name: p.read_bytes() for p in sorted(d.iterdir()) if p.is_file()}


# ------------------------------------------------------------------------------------------------------------------------------ row status, populations, values
def test_row_status_populations_and_the_values_of_the_three_functions(world):
    w = world
    objs, left = S2.assemble_objects(w.ids, {i: "U102" for i in w.ids}, w.ctx)
    rows = S2.score_objects(objs, S2.Pricers(TABLE1, HW1, TABLE2, HW2), w.fz)
    by = {r["id"]: r for r in rows}
    assert [d["id"] for d in left] == ["x_peach_0"] and left[0]["reason"] == "no_weight" and len(rows) == len(X_OBJECTS) - 1
    assert {k: by[k]["status"] for k in ("x_apple_0", "x_banana_0", "x_kiwi_0", "x_mango_0")} == {"x_apple_0": "R12", "x_banana_0": "R2", "x_kiwi_0": "R0", "x_mango_0": "R0"}
    a = by["x_apple_0"]
    assert a["mass_F1"] == pytest.approx(200.0 * 0.80) and a["mass_F2"] == pytest.approx(200.0 * 0.70) and a["src_F1"] == "row" and a["src_F2"] == "row" and a["row_n_F1"] == 3
    b = by["x_banana_0"]
    assert b["mass_F1"] == b["mass_S"] and b["src_F1"] == "shipped rule" and b["mass_F2"] == pytest.approx(150.0 * 0.95) and b["step_F2"] == "a"
    k = by["x_kiwi_0"]
    assert k["mass_F1"] == k["mass_S"] == k["mass_F2"] and k["src_F2"] == "shipped rule" and k["d_true"] == pytest.approx(0.95)
    assert a["ape_mass_F2"] == pytest.approx(100 * abs(140.0 / 120.0 - 1)) and a["sgn_mass_F1"] == pytest.approx(100 * (160.0 / 120.0 - 1))
    # populations: the flags decide
    assert (by["x_mango_0"]["mass_ok"], by["x_mango_0"]["cat_density"], by["x_mango_0"]["mass_suspect"]) == (0, 1, 1)
    assert (by["x_plum_0"]["mass_ok"], by["x_plum_0"]["cat_density"], by["x_plum_0"]["mass_suspect"]) == (1, 0, 1)             # atwater only: mass-ok, not in the kcal line
    assert by["x_carrot_0"]["kcal"] is None and by["x_carrot_0"]["kcal_e0_S"] is not None
    cnt = S2.make_counts(rows, left)
    assert cnt["objects_in_list"] == len(X_OBJECTS) and cnt["populations"]["mass_ok"]["n"] == 10 and cnt["populations"]["no_mass_suspect"]["n"] == 9
    assert cnt["status"] == {"R12": 3, "R2": 3, "R0": 5, "R1": 0} and cnt["populations"]["flag_cat_density"]["n"] == 1 and cnt["populations"]["flag_mass_suspect"]["n"] == 2
    assert cnt["status_by_population"]["mass_ok"] == {"R12": 3, "R2": 3, "R0": 4, "R1": 0}
    assert S2.status_of({"density_source": "row"}, {"density_source": "shipped rule"}) == "R1"


def test_cells_paired_and_coverage_equal_a_plain_python_recomputation(world):
    w = world
    objs, left = S2.assemble_objects(w.ids, {i: "U102" for i in w.ids}, w.ctx)
    rows = S2.score_objects(objs, S2.Pricers(TABLE1, HW1, TABLE2, HW2), w.fz)
    cells, paired, cov = S2.build_cells(rows, 200), S2.build_paired(rows, 200), S2.build_coverage(rows, 200)
    seen = [r for r in rows if r["status"] in ("R12", "R2") and r["mass_ok"] == 1]
    c = S2._one(cells, line="mass_primary", stratum="seen", function="F2", measure="mass", kind="all")
    ape = [100 * abs(r["mass_F2"] / r["mass_g"] - 1) for r in seen]
    assert c["n"] == len(seen) == 6 and c["n_fam"] == 2 and c["assessed"] == S2.NOT_ASSESSED
    assert c["median_ape"] == pytest.approx(statistics.median(ape)) and c["mean_ape"] == pytest.approx(statistics.mean(ape))
    assert c["median_signed"] == pytest.approx(statistics.median([100 * (r["mass_F2"] / r["mass_g"] - 1) for r in seen]))
    p = S2._one(paired, line="mass_primary", stratum="seen", measure="mass", A="F2", B="S")
    diffs = [100 * abs(r["mass_F2"] / r["mass_g"] - 1) - 100 * abs(r["mass_S"] / r["mass_g"] - 1) for r in seen]
    assert p["median_of_diffs"] == pytest.approx(statistics.median(diffs)) and p["n"] == 6 and p["word"] == S2.NOT_ASSESSED == p["word_md"]       # 2 families: no word
    assert S2._one(paired, line="mass_primary", stratum="R0", measure="mass", A="F2", B="S") is None                                            # R0: every function is S, no pair
    kc = S2._one(cells, line="kcal_primary", stratum="all", function="F2", measure="kcal_e0", kind="all")
    assert kc["n"] == sum(1 for r in rows if r["mass_suspect"] == 0 and r["kcal"] is not None) == 8
    assert S2._one(cells, line="mass_primary", stratum="R0", function="F1", measure="mass", kind="all") is None and S2._one(cells, line="mass_primary", stratum="R0", function="S", measure="mass", kind="all")
    for f, hws in (("F1", HW1), ("F2", HW2)):                                                                                                   # Q3: lo <= sheet weight <= hi, own density source
        q3 = S2._one(cov, line="mass_primary", stratum="all", function=f, quantity="mass")
        ok = [r for r in rows if r["mass_ok"] == 1]
        n_cov = 0
        for r in ok:
            h = hws["half_widths"][f"mass|{r['src_' + f]}"]["h"]
            n_cov += r[f"mass_{f}"] * math.exp(-h) <= r["mass_g"] <= r[f"mass_{f}"] * math.exp(h)
        assert q3["n"] == len(ok) == 10 and q3["n_covered"] == n_cov and q3["share"] == pytest.approx(n_cov / len(ok))
    assert {c["kind"] for c in cells if c["kind"] != "all"} <= {r["kind"] for r in rows} and all(c["line"] in ("mass_primary", "kcal_primary") for c in cells if c["kind"] != "all")


def test_words_with_enough_families_and_without():
    def mk(fam, truth, s, f1, f2):
        return {"family": fam, "status": "R12", "kind": "solid", "mass_ok": 1, "mass_suspect": 0, "cat_density": 0, "mass_g": truth, "mass_S": s, "mass_F1": f1, "mass_F2": f2, "kcal": None,
                "kcal_e0_S": None, "kcal_e0_F1": None, "kcal_e0_F2": None, "kcal_e1_S": None, "kcal_e1_F1": None, "kcal_e1_F2": None}

    def find(rows, stratum="R12", a="F2", b="S"):
        return S2._one(S2.build_paired(rows, 300), line="mass_primary", stratum=stratum, measure="mass", A=a, B=b)

    better = [mk(f"fam{i}", 100.0, 130.0, 130.0, 105.0) for i in range(8) for _ in range(3)]               # F2 is 5 % off, S 30 % off, in 8 families
    p = find(better)
    assert (p["n"], p["n_fam"], p["word"], p["word_md"]) == (24, 8, "BETTER", "BETTER") and p["median_of_diffs"] == pytest.approx(-25.0) and p["rule_word"] == "BETTER"
    assert find(better, a="F2", b="F1")["word"] == "BETTER" and find(better, a="F1", b="S")["word"] == "NO RESOLVABLE DIFFERENCE"
    worse = [mk(f"fam{i}", 100.0, 105.0, 105.0, 130.0) for i in range(8) for _ in range(3)]
    assert find(worse)["word"] == "WORSE" == find(worse)["word_md"]
    few = [mk(f"fam{i}", 100.0, 130.0, 130.0, 105.0) for i in range(3) for _ in range(4)]
    q = find(few)
    assert q["n_fam"] == 3 and q["word"] == S2.NOT_ASSESSED and q["rule_word"] == "BETTER" and q["word_md"] == S2.NOT_ASSESSED             # fewer than 5 families: printed, no word
    c = S2._one(S2.build_cells(few, 300), line="mass_primary", stratum="all", function="F2", measure="mass", kind="all")
    assert c["assessed"] == S2.NOT_ASSESSED and c["median_ape"] == pytest.approx(5.0)


# ------------------------------------------------------------------------------------------------------------------------------ the refusals of the real mode
def test_real_mode_refuses_without_go_txt_and_reads_nothing(world, monkeypatch):
    no_read(monkeypatch)
    w = world
    with pytest.raises(S2.Refused, match="GO.txt"):
        S2.run_score(w.ctx, "abcdef1")
    assert not w.ctx.out_real.exists()
    (w.tmp / "GO.txt").write_text("  \n")                                                                  # an empty file is no word
    with pytest.raises(S2.Refused, match="GO.txt"):
        S2.run_score(w.ctx, "abcdef1")
    assert S2.main(["score", "--commit", "abcdef1"], ctx=w.ctx) == 2 and not w.ctx.out_real.exists()


def test_real_mode_refuses_a_changed_id_file_a_bad_commit_and_a_failing_freeze(world, monkeypatch):
    no_read(monkeypatch)
    w = world
    (w.tmp / "GO.txt").write_text("the owner's words and the time\n")
    w.ctx.ids_path.write_text(w.ctx.ids_path.read_text() + " ")
    with pytest.raises(S2.Refused, match="sha256"):
        S2.run_score(w.ctx, "abcdef1")
    w.ctx.ids_path.write_text(w.ctx.ids_path.read_text()[:-1])
    w.ctx.ids_count = 11                                                                                   # the list does not hold the declared number of ids
    with pytest.raises(S2.Refused, match="expected 11"):
        S2.run_score(w.ctx, "abcdef1")
    w.ctx.ids_count = len(X_OBJECTS)
    with pytest.raises(S2.Refused, match="hash"):
        S2.run_score(w.ctx, "xyz")
    d = json.loads(w.ctx.heldout_path.read_text())
    d["G1"].append({"id": "x_apple_0"})                                                                    # the two populations must be disjoint
    w.ctx.heldout_path.write_text(json.dumps(d))
    with pytest.raises(S2.Refused, match="disjoint"):
        S2.run_score(w.ctx, "abcdef1")

    def bad_freeze():
        raise H.FreezeError("1 file(s) differ from FREEZE.json")

    w.ctx.guards = bad_freeze
    assert S2.main(["score", "--commit", "abcdef1"], ctx=w.ctx) == 2 and S2.main(["dry-run"], ctx=w.ctx) == 2 and S2.main(["verify"], ctx=w.ctx) == 2
    assert not w.ctx.out_real.exists() and not w.ctx.out_dry.exists()


def test_real_run_reads_exactly_the_listed_ids_runs_once_and_is_deterministic(world, ledger):
    w = world
    (w.tmp / "GO.txt").write_text("the owner's words and the time\n")
    assert S2.run_score(w.ctx, "abcdef1") == 0
    assert ledger["records"] == [sorted(w.ids)] and ledger["flags"] == [sorted(w.ids)] and V.requested_ids() == frozenset(w.ids)             # exactly the list, nothing else
    assert "other_mesh" not in V.requested_ids() and not (V.requested_ids() & set(w.stand_ins))
    first = tree_bytes(w.ctx.out_real)
    assert set(first) == {*S2.OUTPUT_FILES, S2.SUMS}
    run = json.loads(first["run.json"])
    assert run["mode"] == "real" and "notice" not in run and run["commit"]["given"] == "abcdef1" and run["go_txt_sha256"] == H.sha256_file(w.tmp / "GO.txt")
    assert run["ids_file"]["count"] == len(X_OBJECTS) and run["reader"]["ids_requested_count"] == len(X_OBJECTS) and run["counts"]["objects_scored"] == len(X_OBJECTS) - 1
    assert not any(k in first["run.json"].decode() for k in ("written_at", "seconds")) and first["objects.csv"].decode().startswith("id,group,")
    sums = dict(ln.split("  ")[::-1] for ln in first[S2.SUMS].decode().splitlines())
    assert all(hashlib.sha256(first[n]).hexdigest() == h.strip() for n, h in sums.items())
    with pytest.raises(S2.Refused, match="runs once"):                                                      # the one-run rule
        S2.run_score(w.ctx, "abcdef1")
    assert tree_bytes(w.ctx.out_real) == first
    assert S2.run_score(w.ctx, "abcdef1", out=str(w.tmp / "out2")) == 0
    assert tree_bytes(w.tmp / "out2") == first                                                              # a second run is byte-identical
    ep = json.loads(first["endpoints.json"])
    assert ep["endpoints"]["Q1"]["F2"]["n"] == 6 and ep["endpoints"]["Q3"]["F2"]["n"] == 10 and ep["counts"]["status"]["R12"] == 3


def test_allow_list_and_forbidden_list_refuse_before_the_pool_is_opened(world, monkeypatch):
    w = world
    no_read(monkeypatch)
    with pytest.raises(PermissionError, match="forbidden"):
        S2.assemble_objects(["g1_apple_0", "x_apple_0"], {}, w.ctx, forbidden=w.ids)
    with pytest.raises(PermissionError, match="allow-list"):
        V.read_pool_v2(["x_apple_0", "other_mesh"], set(w.ids), w.ctx.pool_path)
    assert "other_mesh" not in V.requested_ids()


def test_dry_run_uses_the_stand_ins_never_opens_the_listed_ids_and_is_deterministic(world, ledger):
    w = world
    assert S2.run_dry(w.ctx) == 0
    asked = {i for lst in ledger["records"] + ledger["flags"] for i in lst}
    assert asked == set(w.stand_ins) and not (asked & set(w.ids)) and "other_mesh" not in asked and V.requested_ids() == frozenset(w.stand_ins)
    first = tree_bytes(w.ctx.out_dry)
    assert set(first) == {*S2.OUTPUT_FILES, S2.SUMS}
    notice = "path test on stand-ins, not a result"
    assert S2.NOTICE_DRY == notice and all(first[n].decode().splitlines()[0] == f"# {notice}" for n in first if n.endswith(".csv"))
    assert json.loads(first["run.json"])["notice"] == notice and json.loads(first["endpoints.json"])["notice"] == notice and first["tables.md"].decode().startswith(f"> **{notice}**")
    g5 = json.loads(first["run.json"])["gates_internal"]["g5"]
    assert g5["pass"] and g5["ids_requested_that_are_among_the_102"] == 0 and g5["stand_ins"] == len(STAND_INS)
    rows = list(csv.DictReader(first["objects.csv"].decode().splitlines()[1:]))
    assert {r["group"] for r in rows} == {"G1", "G2", "G3"} and len(rows) == len(STAND_INS)
    assert S2.run_dry(w.ctx, out=str(w.tmp / "dry2")) == 0
    assert tree_bytes(w.tmp / "dry2") == first
    d = json.loads(w.ctx.heldout_path.read_text())                                                          # a stand-in list that holds one of the 102 ids is refused before any read
    d["G3"].append({"id": "x_kiwi_0"})
    w.ctx.heldout_path.write_text(json.dumps(d))
    ledger["records"].clear()
    with pytest.raises(S2.Refused, match="disjoint"):
        S2.run_dry(w.ctx)
    assert ledger["records"] == []


# ------------------------------------------------------------------------------------------------------------------------------ git check, id file, gates
def test_check_commit_with_a_fake_git(tmp_path):
    full = "0123456789abcdef0123456789abcdef01234567"
    st = {"ancestor": True, "paths": list(S2.COMMIT_PATHS), "dirty": False, "known": True}

    def fake(args, **kw):
        cmd = args[1]
        if cmd == "rev-parse":
            return subprocess.CompletedProcess(args, 0 if st["known"] else 1, stdout=full + "\n" if st["known"] else "", stderr="")
        if cmd == "merge-base":
            return subprocess.CompletedProcess(args, 0 if st["ancestor"] else 1, stdout="", stderr="")
        if cmd == "ls-tree":
            return subprocess.CompletedProcess(args, 0, stdout="\n".join(st["paths"]) + "\n", stderr="")
        return subprocess.CompletedProcess(args, 1 if st["dirty"] else 0, stdout="", stderr="")

    assert S2.check_commit(full[:10], tmp_path, fake) == {"given": full[:10], "git_checkout": False, "commit": None}                # not a checkout: only recorded
    (tmp_path / ".git").mkdir()
    assert S2.check_commit(full[:10].upper(), tmp_path, fake)["commit"] == full
    for key, val, msg in (("ancestor", False, "ancestor"), ("dirty", True, "differs"), ("known", False, "not a commit")):
        st[key] = val
        with pytest.raises(S2.Refused, match=msg):
            S2.check_commit(full[:10], tmp_path, fake)
        st[key] = not val
    st["paths"] = st["paths"][1:]
    with pytest.raises(S2.Refused, match="does not hold"):
        S2.check_commit(full[:10], tmp_path, fake)
    for bad in ("", "abc", "zzzzzzzz"):
        with pytest.raises(S2.Refused, match="hash"):
            S2.check_commit(bad, tmp_path, fake)


def test_the_real_id_file_is_the_declared_one_and_is_rebuilt_from_metadata():
    if not S2.IDS_JSON.is_file():
        pytest.skip("the id list is not committed yet")
    assert H.sha256_file(S2.IDS_JSON) == S2.IDS_SHA256
    assert S2.build_ids_text() == S2.IDS_JSON.read_text()                                                   # rebuilt from ids, categories and split labels of SPLIT_v2.json only
    doc = json.loads(S2.IDS_JSON.read_text())
    ids = [o["id"] for o in doc["objects"]]
    ho = H.load_heldout_ids()
    listed = {e["id"] for k in ("G1", "G2", "G3", "OL") for e in ho[k]}
    assert len(ids) == len(set(ids)) == S2.IDS_COUNT == doc["count"] and not (set(ids) & listed) and {o["split"] for o in doc["objects"]} == {"test"}
    assert doc["n_test_meshes_in_split_file"] - doc["n_excluded_as_listed_in_heldout_ids"] == S2.IDS_COUNT and doc["ids_sha256"] == V.ids_sha256(ids)
    assert set(S2.OUTPUT_FILES) and S2.GO_TXT == S2.OUT_DIR / "GO.txt" and S2.OUT_DRY == S2.OUT_DIR / "dryrun"


def test_batch_gate_compares_every_value_and_catches_a_difference(tmp_path):
    rows = [{"id": "a", "mass_F2": "100", "kcal_e0_F2": "50", "kcal_e1_F2": "", "d_F2": "0.5"}, {"id": "b", "mass_F2": "200", "kcal_e0_F2": "90", "kcal_e1_F2": "", "d_F2": "0.7"}]
    pairs = (("mass_g", "mass_F2"), ("kcal_e0", "kcal_e0_F2"), ("kcal_e1", "kcal_e1_F2"), ("density_g_ml", "d_F2"))
    p = tmp_path / "batch.csv"
    p.write_text("id,name,volume_ml,mass_g,density_g_ml,kcal_e0,kcal_e1\na,x,1,100.0,0.5,50.0,\nb,y,1,200.0,0.7,90.0,\n")
    g = S2._batch_gate(rows, p, pairs)
    assert g["pass"] and g["values_compared"] == 6 and g["max_scaled_difference"] == 0.0
    p.write_text("id,name,volume_ml,mass_g,density_g_ml,kcal_e0,kcal_e1\na,x,1,100.5,0.5,50.0,\nb,y,1,200.0,0.7,90.0,\n")
    assert not S2._batch_gate(rows, p, pairs)["pass"]
    p.write_text("id,name,volume_ml,mass_g,density_g_ml,kcal_e0,kcal_e1\na,x,1,100.0,0.5,50.0,\n")
    assert not S2._batch_gate(rows, p, pairs)["pass"]
