"""Tests of pipeline/eval/par_kcal_lines.py (stage K10a of track PAR/kcal): the batch pricing command for MAIN's sealed evaluation (lines v1, v2, loo).

Everything that concerns the packs and the real mode runs on SYNTHETIC fixtures with temporary paths: a fake pool, a fake split file, made-up id lists, and GO.txt, run.json and the endpoint's
object file in a temporary directory.  Real frozen files are read for versions 1 and 2 only (tables, half-widths, the freeze checks) and for the committed self-test.  No test reads the real
pool index; no test calls `pack --real` on the real paths (the only call of `pack_real` uses a context whose paths are all temporary).  The file of the 102 ids is only hashed, once.
"""
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

from eval import par_kcal_heldout as H
from eval import par_kcal_lines as L
from eval import par_kcal_price as P
from eval import par_kcal_v2 as V

GROUPS = [["Kiwi", "Mango"]]
# id, category, name, volume, mass (None: no sheet weight), mass_suspect, audit flags
DEV = [("d_apple_1", "Apple", "apple", 200.0, 120.0, False, None), ("d_apple_2", "Apple", "apple", 220.0, 160.0, False, None), ("d_apple_3", "Apple", "apple", 180.0, 100.0, False, None),
       ("d_banana_1", "Banana", "banana", 150.0, 140.0, False, None), ("d_banana_2", "Banana", "banana", 160.0, 150.0, False, None), ("d_banana_3", "Banana", "banana", 170.0, 120.0, False, None),
       ("d_kiwi_1", "Kiwi", "kiwi", 100.0, 95.0, False, None), ("d_kiwi_2", "Kiwi", "kiwi", 110.0, 100.0, False, None),
       ("d_mango_1", "Mango", "mango", 300.0, 250.0, True, ["cat_density"]), ("d_carrot_1", "Carrot", "carrot", 100.0, 70.0, False, None),
       ("d_plum_1", "Plum", "plum", 90.0, 80.0, True, "atwater"), ("d_peach_1", "Peach", "peach", 100.0, None, False, None)]
HELD = [("g1_apple_0", "Apple", "apple", 200.0, 110.0, False, None), ("g1_apple_1", "Apple", "apple", 210.0, 130.0, False, None), ("g2_banana_0", "Banana", "banana", 150.0, 130.0, False, None),
        ("g3_kiwi_0", "Kiwi", "kiwi", 100.0, 90.0, False, None), ("g3_pear_0", "Pear", "pear", 120.0, 100.0, False, None)]
H102 = [("h_apple_0", "Apple", "apple", 190.0, 115.0, False, None), ("h_banana_0", "Banana", "banana", 155.0, 135.0, False, None), ("h_carrot_0", "Carrot", "carrot", 110.0, 75.0, False, None),
        ("h_grape_0", "Grape", "grape", 80.0, 60.0, False, None), ("h_peach_0", "Peach", "peach", 90.0, None, False, None)]


def rec(i, cat, name, vol, mass, susp, flags):
    return {"id": i, "category": cat, "name": name, "mass_g": mass, "volume_ml": vol, "kcal": None if mass is None else mass * 1.1, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0,
            "fndds_code": 123, "density_g_ml": None if mass is None else mass / vol, "mass_suspect": susp, "status": "ok", "source": "fake", "audit_flags": flags, "extra_field": "never kept"}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    td = tmp_path_factory.mktemp("lines_world")
    recs = [rec(*o) for o in DEV + HELD + H102]
    pool = td / "pool.jsonl"
    with open(pool, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
            if r["id"] == "d_apple_1":
                f.write("\n")
    split = td / "split.json"
    split.write_text(json.dumps({"meshes": [{"id": r["id"], "category": r["category"], "split": "train" if r["id"].startswith("d_") else "test"} for r in recs], "families": GROUPS}))
    held = td / "heldout_ids.json"
    held.write_text(json.dumps({"G1": [{"id": "g1_apple_0"}, {"id": "g1_apple_1"}], "G2": [{"id": "g2_banana_0"}], "G3": [{"id": "g3_kiwi_0"}, {"id": "g3_pear_0"}], "OL": []}))
    resid = td / "resid.csv"
    with open(resid, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "origin"])
        for o in DEV:
            w.writerow([o[0], "development"])
        for o in HELD:
            w.writerow([o[0], o[0][:2].upper()])
    ids = td / "ids_102.json"
    ids.write_text(json.dumps({"objects": [{"id": o[0], "category": o[1]} for o in H102]}))
    ctx = L.Ctx(pool_path=pool, split_path=split, heldout_path=held, resid_csv=resid, ids102_path=ids, ids102_sha256=None, ids102_count=None, allowed_sha256=None, expected_counts=None,
                go_path=td / "GO.txt", run_json_path=td / "run.json", loo_dir=td / "loo")
    return {"td": td, "ctx": ctx, "ids102": [o[0] for o in H102], "allowed": [o[0] for o in DEV + HELD]}


@pytest.fixture(scope="module")
def dry(world):
    V.reset_requests()
    rep = L.pack_dry(world["ctx"], world["td"] / "pack_dry.json")
    rep["ledger_after"] = sorted(V.requested_ids())
    return rep


def write_items(path, rows, cols=L.IN_COLS):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(r)
    return path


def read_rows(path):
    return L._read_csv(path)[1]


# ================================================================ the stand-in for open3d ==========================================================
def test_placeholder_fails_loudly_on_use_but_not_on_module_machinery():
    stub = L._Open3dPlaceholder("open3d")
    with pytest.raises(RuntimeError) as e:
        stub.geometry
    assert "par_kcal_lines: open3d placeholder; the pricing path must not use open3d" in str(e.value)
    with pytest.raises(RuntimeError):
        stub.io.read_triangle_mesh
    with pytest.raises(AttributeError) as a:
        stub.__path__
    assert L.O3D_MESSAGE in str(a.value)
    assert hasattr(stub, "__file__") is False and getattr(stub, "__wrapped__", None) is None          # the probes of inspect, pytest and the import machinery stay quiet


def test_placeholder_is_installed_only_when_the_import_fails(monkeypatch):
    monkeypatch.delenv(L.FORCE_PLACEHOLDER_ENV, raising=False)
    fake = types.ModuleType("open3d")
    monkeypatch.setitem(sys.modules, "open3d", fake)
    assert L.install_open3d_placeholder() is False and sys.modules["open3d"] is fake              # the package imports: nothing is replaced, off by default
    monkeypatch.setitem(sys.modules, "open3d", None)                                              # `import open3d` now fails
    assert L.install_open3d_placeholder() is True
    assert isinstance(sys.modules["open3d"], L._Open3dPlaceholder)
    monkeypatch.setitem(sys.modules, "open3d", fake)
    assert L.install_open3d_placeholder(force=True) is True and isinstance(sys.modules["open3d"], L._Open3dPlaceholder)       # forced although the package imports
    monkeypatch.setitem(sys.modules, "open3d", fake)
    monkeypatch.setenv(L.FORCE_PLACEHOLDER_ENV, "1")
    assert L.install_open3d_placeholder() is True and isinstance(sys.modules["open3d"], L._Open3dPlaceholder)                  # the switch of gate 8
    monkeypatch.setenv(L.FORCE_PLACEHOLDER_ENV, "0")
    monkeypatch.setitem(sys.modules, "open3d", fake)
    assert L.install_open3d_placeholder() is False


def test_hermetic_removes_the_endpoint_and_points_the_cache_at_a_path_that_does_not_exist(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:1")
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    monkeypatch.setenv("KCAL_FALLBACK_CACHE", str(tmp_path / "other.json"))
    info = L.hermetic()
    assert "OPENAI_BASE_URL" not in os.environ and "OPENAI_API_KEY" not in os.environ
    assert os.environ["KCAL_FALLBACK_CACHE"] == str(L.T.KCAL_CACHE_UNUSED) == info["KCAL_FALLBACK_CACHE"] and not Path(info["KCAL_FALLBACK_CACHE"]).exists()
    existing = tmp_path / "cache.json"
    existing.write_text("{}")
    monkeypatch.setattr(L.T, "KCAL_CACHE_UNUSED", existing)
    with pytest.raises(L.LinesError, match="must not exist"):
        L.hermetic()


def test_the_command_imports_neither_pandas_nor_the_pandas_module_par_kcal_rows():
    import ast
    mods = set()
    for node in ast.walk(ast.parse(Path(L.__file__).read_text())):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module or "")
            mods.update(a.name for a in node.names)
    assert "par_kcal_rows" not in mods and "pandas" not in mods


def test_environment_line_names_interpreter_and_placeholder_state():
    line = L.environment_line()
    assert line.startswith("par_kcal_lines: python ") and "numpy" in line and "stand-in" in line


# ================================================================ small functions ==================================================================
def test_number_format_is_twelve_significant_digits():
    assert L._num(None) == "" and L._num(float("inf")) == "" and L._num(float("nan")) == ""
    assert L._num(212.2921173940001) == "212.292117394" and L._num(150) == "150" and L._num(-0.0) == "0" and L._num(1e-7) == "1e-07"
    assert L._num(212.29211739400001) == L._num(212.2921173940001)                                  # a last-bit difference does not change the text


@pytest.mark.parametrize("text,want", [("250", 250.0), (" 12.5 ", 12.5), ("1e2", 100.0), (".5", 0.5), ("+3", 3.0), ("", None), (None, None), ("abc", None), ("nan", None), ("inf", None),
                                       ("-5", None), ("0", None), ("1,5", None), ("1_0", None), ("1e400", None), ("0x10", None)])
def test_parse_volume(text, want):
    assert L.parse_volume(text) == want


def test_read_items_refuses_bad_inputs(tmp_path):
    ok = write_items(tmp_path / "ok.csv", [["a", "apple", "100", ""], ["b", "pear", "50", "x"]])
    assert [i["row_id"] for i in L.read_items(ok, "v1")] == ["a", "b"] and L.read_items(ok, "loo")[1]["object_id"] == "x"
    no_obj = write_items(tmp_path / "no_obj.csv", [["a", "apple", "100"]], cols=("row_id", "name", "volume_ml"))
    assert L.read_items(no_obj, "v2")[0]["object_id"] == ""
    with pytest.raises(L.LinesError, match="object_id"):                                              # a missing column would silently give every item the full table
        L.read_items(no_obj, "loo")
    with pytest.raises(L.LinesError, match="missing column"):
        L.read_items(write_items(tmp_path / "bad.csv", [["a", "100"]], cols=("row_id", "volume_ml")), "v1")
    with pytest.raises(L.LinesError, match="not unique"):
        L.read_items(write_items(tmp_path / "dup.csv", [["a", "apple", "1", ""], ["a", "pear", "2", ""]]), "v1")
    with pytest.raises(L.LinesError, match="empty row_id"):
        L.read_items(write_items(tmp_path / "empty.csv", [[" ", "apple", "1", ""]]), "v1")
    bom = tmp_path / "bom.csv"
    bom.write_bytes("﻿row_id,name,volume_ml,object_id\r\na,apple,100,\r\n".encode("utf-8"))
    assert L.read_items(bom, "v1")[0]["name"] == "apple"


def test_compact_entries_expand_to_the_table_they_stand_for():
    full = {"rows": {"a": {"n": 3, "d": 1.0, "w": 0.5}, "b": {"n": 1, "d": 2.0, "w": 0.5}, "c": {"n": 2, "d": 3.0, "w": 0.5}}, "t2": 0.1, "s2": 0.2, "n_objects": 6, "n_categories": 3}
    t = {"rows": {"a": {"n": 2, "d": 1.1, "w": 0.4}, "c": {"n": 2, "d": 3.0, "w": 0.4}, "z": {"n": 1, "d": 9.0, "w": 0.4}}, "t2": 0.15, "s2": 0.2, "n_objects": 5, "n_categories": 3}
    e = L.table_entry(full, t)
    assert e["drop"] == ["b"] and set(e["rows"]) == {"a", "c", "z"} and e["rows"]["c"] == {"w": 0.4} and e["t2"] == 0.15 and "s2" not in e
    assert L.expand_table(full, e) == t
    assert L.expand_table(full, {}) == full and L.table_entry(full, full) == {}
    assert L.expand_rows(full["rows"], {}) is not full["rows"] and full["rows"]["a"]["n"] == 3        # expansion works on copies


# ================================================================ lines v1 and v2 on the real frozen tables ========================================
def test_v2_and_v1_rows_rules_ranges_and_invalid_rows(tmp_path):
    t2 = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA)
    hw2 = json.loads(V.V2_HALFWIDTHS_JSON.read_text())
    items = [{"row_id": "1", "name": "apple", "volume_text": "250", "object_id": ""}, {"row_id": "2", "name": "bread slice", "volume_text": "180", "object_id": ""},
             {"row_id": "3", "name": "pizza", "volume_text": "400", "object_id": "ignored"}, {"row_id": "4", "name": "unknown thing", "volume_text": "90", "object_id": ""},
             {"row_id": "5", "name": "banana", "volume_text": "abc", "object_id": ""}, {"row_id": "6", "name": "", "volume_text": "10", "object_id": ""},
             {"row_id": "7", "name": "avocado", "volume_text": "-1", "object_id": ""}]
    out = L.price_items(items, "v2", [("bread slice", "Yeast_bread")])
    row = t2["rows"]["apple"]
    assert out[0]["mass"] == 250.0 * row["d_shrunk"] and out[0]["rule"] == f"row:apple|step:a|n:{row['n']}"
    h = hw2["half_widths"]["kcal_e0|row"]["h"]
    assert math.isclose(out[0]["kcal_lo"], out[0]["kcal"] * math.exp(-h), rel_tol=1e-15) and math.isclose(out[0]["kcal_hi"], out[0]["kcal"] * math.exp(h), rel_tol=1e-15)
    assert out[1]["rule"].startswith("row:yeast bread|step:b|") and out[2]["rule"].startswith("row:pizza|step:a|")
    assert out[3]["rule"] == "shipped rule" and out[3]["mass"] > 0 and math.isclose(out[3]["kcal_lo"], out[3]["kcal"] * math.exp(-hw2["half_widths"]["kcal_e0|shipped rule"]["h"]), rel_tol=1e-15)
    assert [o["rule"] for o in out[4:]] == ["invalid volume", "invalid name", "invalid volume"] and all(o["mass"] is None and o["kcal"] is None for o in out[4:])
    assert L.price_items(items[1:2], "v2")[0]["rule"] == "shipped rule"                             # no alias map: a different spelling has no row
    o1 = L.price_items([items[0], dict(items[6], volume_text="120")], "v1")
    assert o1[0]["rule"].startswith("row:apple|step:a|n:") and o1[1]["rule"] == "shipped rule"       # version 1 has no avocado row, version 2 has
    assert L.price_items([dict(items[6], volume_text="120")], "v2")[0]["rule"].startswith("row:avocado|")
    with pytest.raises(L.LinesError, match="exact match only"):
        L.price_items(items[:1], "v1", [("a", "b")])
    with pytest.raises(L.LinesError, match="two different row names"):                                # the frozen alias map's ValueError becomes a refusal before anything is priced
        L.price_items(items[:1], "v2", [("x y", "Apple"), ("x y", "Banana")])


def test_selftest_input_exercises_every_kind_of_row():
    items = L.read_items(L.SELFTEST_IN, "loo")
    aliases = L.V.read_alias_pairs(L.SELFTEST_ALIASES)
    assert len(items) == 31 and len({i["row_id"] for i in items}) == 31
    v2 = [p["rule"] for p in L.price_items(items, "v2", aliases)]
    assert any("|step:a|" in r for r in v2) and any("|step:b|" in r for r in v2) and "shipped rule" in v2 and "invalid volume" in v2 and "invalid name" in v2
    by_id = {i["row_id"]: r for i, r in zip(items, v2)}
    assert by_id["st26"] == "shipped rule"                                                            # the alias `meat on a stick` -> Sausages is blocked by the guard of A4 item 6
    assert any(i["object_id"] for i in items) and any(not i["object_id"] and i["volume_text"] for i in items)
    loo = [p["rule"] for p in L.price_items(items, "loo", aliases, L.load_pack(L.LINES_DIR / "pack_dry_243.json"))]
    assert any(r.endswith("|table:full") for r in loo) and any("|table:without:" in r for r in loo) and any(r.startswith("shipped rule|table:without:") for r in loo)
    v1 = [p["rule"] for p in L.price_items(items, "v1")]
    assert v1 != v2 and all(r.startswith("row:") or r in ("shipped rule", "invalid volume", "invalid name") for r in v1)


def test_lines_equal_the_frozen_batch_function_cell_by_cell():
    names = [("apple", 250.0), ("Apples", 99.5), ("pizza", 400.0), ("avocado", 120.0), ("green beans", 300.0), ("tomato", 130.0), ("cake", 160.0), ("unknown thing", 90.0), ("food", 150.0),
             ("grilled chicken breast", 250.0), ("chicken breast", 200.0), ("salmon, grilled", 200.0)]
    items = [{"row_id": str(i), "name": n, "volume_text": repr(v), "object_id": ""} for i, (n, v) in enumerate(names)]
    fz = H.validate_freeze()
    V.verify_v2()
    from eval import par_kcal_rows as R
    R.hermetic(None)
    for ver, line, table, hw in ((2, "v2", P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA), json.loads(V.V2_HALFWIDTHS_JSON.read_text())),
                                 (1, "v1", json.loads(H.TABLE_JSON.read_text()), json.loads(H.HALFWIDTHS_JSON.read_text()))):
        with H.heldout_guards_lifted(fz):
            frozen = V.price_rows([{"name": n, "volume_ml": repr(v)} for n, v in names], ver, table, hw)
        mine = L.price_items(items, line)
        for f, m in zip(frozen, mine):
            assert L._scaled(float(f["mass_g"]), m["mass"]) <= 1e-12
            assert (f["kcal_e0"] == "") == (m["kcal"] is None)
            if f["kcal_e0"] != "":
                assert L._scaled(float(f["kcal_e0"]), m["kcal"]) <= 1e-12
            assert m["rule"].startswith("row:") == (f["density_source"] == "row")


# ================================================================ the packs on a fake world ========================================================
def test_dry_pack_reads_only_the_allowed_ids_and_proves_every_entry(world, dry):
    ctx = world["ctx"]
    assert dry["ledger_after"] == sorted(world["allowed"]) and not set(dry["ledger_after"]) & set(world["ids102"]) and dry["forbidden_in_ledger"] == 0
    assert dry["n_ids"] == len(world["allowed"]) and dry["no_truth"] == ["d_peach_1"] and dry["proof"]["tables_proved_equal"] == len(world["allowed"])
    pack = L.load_pack(dry["out"])
    assert pack.ids == frozenset(world["allowed"]) and pack.data["kind"] == "dry" and pack.sha256 == dry["sha256"]
    objs, _ = L.assemble_objects(L.origin_of_allowed(ctx, world["ids102"]), ctx)
    for o in objs:
        rows, tag = pack.rows_for(o["id"])
        assert rows == V.build_table_v2(objs, exclude_ids=[o["id"]])["rows"] and tag == f"without:{o['id']}"
    assert pack.rows_for("")[1] == "full" and pack.rows_for("")[0] == V.build_table_v2(objs)["rows"]
    w = pack.data["without"]
    assert w["d_mango_1"] == {} and w["d_peach_1"] == {}                                              # not in the training population: its table is the full table
    assert w["d_carrot_1"]["drop"] == ["carrot"]                                                      # the only object of its category: the row disappears
    n_full = pack.data["full"]["rows"]["apple"]["n"]
    assert n_full == 5 and w["d_apple_1"]["rows"]["apple"]["n"] == n_full - 1 and "t2" in w["d_apple_1"]       # three development apples and two held-out ones train the full table
    assert "plum" in pack.data["full"]["rows"] and pack.data["train_object_ids"] and "d_mango_1" not in pack.data["train_object_ids"]


def test_pack_text_is_deterministic_and_has_its_sha256_beside_it(world, dry):
    p = Path(dry["out"])
    text = p.read_text()
    assert text.endswith("\n") and "\n" not in text[:-1] and json.dumps(json.loads(text), sort_keys=True, separators=(",", ":")) + "\n" == text
    assert L.sidecar_path(p).read_text() == f"{hashlib.sha256(text.encode()).hexdigest()}  {p.name}\n"
    V.reset_requests()
    again = L.pack_dry(world["ctx"], world["td"] / "pack_dry_again.json")
    assert again["sha256"] == dry["sha256"] and (world["td"] / "pack_dry_again.json").read_bytes() == p.read_bytes()


def test_pack_refuses_a_changed_file_or_a_missing_sha256_file(world, dry, tmp_path):
    p = tmp_path / "pack.json"
    p.write_bytes(Path(dry["out"]).read_bytes())
    with pytest.raises(L.LinesError, match="sha256 file"):
        L.load_pack(p)
    L.sidecar_path(p).write_text(f"{dry['sha256']}  pack.json\n")
    assert L.load_pack(p).sha256 == dry["sha256"]
    p.write_bytes(Path(dry["out"]).read_bytes().replace(b"apple", b"appla", 1))
    with pytest.raises(L.LinesError, match="does not match"):
        L.load_pack(p)
    with pytest.raises(L.LinesError, match="does not exist"):
        L.load_pack(tmp_path / "none.json")
    q = tmp_path / "other.json"
    q.write_text("{}\n")
    L.sidecar_path(q).write_text(f"{hashlib.sha256(b'{}' + bytes([10])).hexdigest()}  other.json\n")
    with pytest.raises(L.LinesError, match="not a pack"):
        L.load_pack(q)


def test_forbidden_ids_are_refused_before_the_pool_is_opened(world, tmp_path):
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"objects": [{"id": "g1_apple_0"}, {"id": "h_apple_0"}]}))
    ctx = L.Ctx(**{**world["ctx"].__dict__, "pool_path": tmp_path / "no_such_pool.jsonl", "ids102_path": ids})
    V.reset_requests()
    with pytest.raises(PermissionError, match="forbidden list"):
        L.pack_dry(ctx, tmp_path / "p.json")                                                          # FileNotFoundError would mean that the pool was opened first
    assert not V.requested_ids() and not (tmp_path / "p.json").exists()


def test_pack_dry_refuses_a_wrong_allow_list_or_id_file(world, tmp_path):
    ctx = world["ctx"]
    with pytest.raises(L.LinesError, match="expected"):
        L.pack_dry(L.Ctx(**{**ctx.__dict__, "expected_counts": {"development": 1}}), tmp_path / "p.json")
    with pytest.raises(L.LinesError, match="sha256"):
        L.pack_dry(L.Ctx(**{**ctx.__dict__, "allowed_sha256": "0" * 64}), tmp_path / "p.json")
    with pytest.raises(L.LinesError, match="not the list of amendment A5"):
        L.pack_dry(L.Ctx(**{**ctx.__dict__, "ids102_sha256": "0" * 64}), tmp_path / "p.json")
    with pytest.raises(L.LinesError, match="expected 102"):
        L.pack_dry(L.Ctx(**{**ctx.__dict__, "ids102_count": 102}), tmp_path / "p.json")
    assert not (tmp_path / "p.json").exists()


def test_the_id_list_constant_is_the_sha256_of_the_committed_file():
    assert hashlib.sha256(L.IDS_102_JSON.read_bytes()).hexdigest() == L.IDS_102_SHA256


# ================================================================ line loo ==========================================================================
def test_loo_prices_with_the_table_without_the_item_s_object(world, dry):
    ctx = world["ctx"]
    pack = L.load_pack(dry["out"])
    objs, _ = L.assemble_objects(L.origin_of_allowed(ctx, world["ids102"]), ctx)
    items = [{"row_id": "1", "name": "apple", "volume_text": "200", "object_id": "d_apple_1"}, {"row_id": "2", "name": "apple", "volume_text": "200", "object_id": ""},
             {"row_id": "3", "name": "carrot", "volume_text": "100", "object_id": "d_carrot_1"}, {"row_id": "4", "name": "apple", "volume_text": "200", "object_id": "d_mango_1"},
             {"row_id": "5", "name": "banana", "volume_text": "0", "object_id": "d_banana_1"}, {"row_id": "6", "name": "mango", "volume_text": "300", "object_id": "d_mango_1"}]
    out = L.price_items(items, "loo", None, pack)
    fz = H.validate_freeze()
    with H.heldout_guards_lifted(fz):
        want0 = V.price_v2("apple", 200.0, V.build_table_v2(objs, exclude_ids=["d_apple_1"]), mode="dsh")
        want1 = V.price_v2("apple", 200.0, V.build_table_v2(objs), mode="dsh")
        want2 = V.price_v2("carrot", 100.0, V.build_table_v2(objs, exclude_ids=["d_carrot_1"]), mode="dsh")
    n_full = pack.data["full"]["rows"]["apple"]["n"]
    assert out[0]["mass"] == want0["mass_g"] and out[0]["kcal"] == want0["kcal_e0"] and out[0]["rule"] == f"row:apple|step:a|n:{n_full - 1}|table:without:d_apple_1"
    assert out[1]["mass"] == want1["mass_g"] and out[1]["rule"] == f"row:apple|step:a|n:{n_full}|table:full"
    assert out[0]["mass"] != out[1]["mass"]                                                           # the table without the object differs from the full table
    assert out[2]["mass"] == want2["mass_g"] and out[2]["rule"] == "shipped rule|table:without:d_carrot_1" and want2["density_source"] == "shipped rule"
    assert out[3]["mass"] == want1["mass_g"] and out[3]["rule"] == f"row:apple|step:a|n:{n_full}|table:without:d_mango_1"             # a flagged object never trained: its table is the full table
    assert out[4]["rule"] == "invalid volume" and out[5]["rule"] == "shipped rule|table:without:d_mango_1"                                # the only mango is flagged: no mango row exists


def test_loo_with_an_unknown_id_is_an_error_and_never_the_full_table(world, dry, tmp_path):
    pack = L.load_pack(dry["out"])
    items = [{"row_id": "1", "name": "apple", "volume_text": "200", "object_id": "d_apple_1"}, {"row_id": "2", "name": "apple", "volume_text": "200", "object_id": "no_such_object"},
             {"row_id": "3", "name": "apple", "volume_text": "bad", "object_id": "h_apple_0"}]
    with pytest.raises(L.LinesError, match="no_such_object") as e:
        L.price_items(items, "loo", None, pack)
    assert "h_apple_0" in str(e.value)                                                                # an id of the 102 is not in the DRY pack, even on a row with an invalid volume
    with pytest.raises(L.LinesError, match="needs a pack"):
        L.price_items(items, "loo")
    inp = write_items(tmp_path / "in.csv", [["1", "apple", "200", "no_such_object"]])
    out = tmp_path / "out.csv"
    assert L.main(["price", "--line", "loo", "--in", str(inp), "--out", str(out), "--pack", dry["out"]]) == 2 and not out.exists()


def test_a_pack_built_under_other_frozen_files_is_refused(world, dry, tmp_path):
    data = json.loads(Path(dry["out"]).read_text())
    data["frozen"]["par_kcal_v2.py_sha256"] = "0" * 64
    L.write_pack(tmp_path / "other.json", L.pack_text(data))
    items = [{"row_id": "1", "name": "apple", "volume_text": "200", "object_id": "d_apple_1"}]
    with pytest.raises(L.LinesError, match="other frozen files"):
        L.price_items(items, "loo", None, L.load_pack(tmp_path / "other.json"))
    assert L.price_items(items, "loo", None, L.load_pack(dry["out"]))[0]["rule"].endswith("|table:without:d_apple_1")


def test_loo_with_aliases_uses_the_alias_map_on_the_table_without_the_object(world, dry):
    pack = L.load_pack(dry["out"])
    items = [{"row_id": "1", "name": "granny", "volume_text": "200", "object_id": "d_apple_1"}]
    assert L.price_items(items, "loo", None, pack)[0]["rule"] == "shipped rule|table:without:d_apple_1"
    n = pack.data["full"]["rows"]["apple"]["n"] - 1
    r = L.price_items(items, "loo", [("granny", "Apple")], pack)[0]["rule"]
    assert r in (f"row:apple|step:b|n:{n}|table:without:d_apple_1", "shipped rule|table:without:d_apple_1")        # the guard of A4 item 6 may block a name of another kind


# ================================================================ the real mode (temporary paths only) =============================================
def real_ctx(world, tmp_path, **kw):
    ctx = L.Ctx(**{**world["ctx"].__dict__, "go_path": tmp_path / "GO.txt", "run_json_path": tmp_path / "run.json", "loo_dir": tmp_path / "loo", **kw})
    return ctx


def test_pack_real_refuses_unless_every_condition_holds_and_reads_nothing(world, tmp_path):
    ctx = real_ctx(world, tmp_path, pool_path=tmp_path / "no_such_pool.jsonl")                          # opening the pool would raise FileNotFoundError, not LinesError
    out = tmp_path / "pack_345.json"
    V.reset_requests()

    def refused(match, existing=None):
        with pytest.raises(L.LinesError, match=match):
            L.pack_real(ctx, out)
        assert not V.requested_ids()
        assert (out.read_text() == existing) if existing is not None else not out.exists()               # nothing written, an existing file untouched

    refused("GO.txt does not exist")
    (tmp_path / "GO.txt").write_text("")
    refused("is empty")
    (tmp_path / "GO.txt").write_text(" \n\t\n")
    refused("is empty")
    (tmp_path / "GO.txt").write_text("the owner's words, time\n")
    refused("run.json does not exist")
    (tmp_path / "run.json").write_text(json.dumps({"mode": "dry-run"}))
    refused("does not say mode real")
    (tmp_path / "run.json").write_text("not json")
    refused("does not say mode real")
    (tmp_path / "run.json").write_text(json.dumps({"mode": "real"}))
    refused("leave-one-out endpoint is missing")
    (tmp_path / "loo").mkdir()
    refused("object file")
    (tmp_path / "loo" / "objects.csv").write_text("id,other\nh_apple_0,1\n")
    refused("no column")
    (tmp_path / "loo" / "objects.csv").write_text("id,mass_L\nh_apple_0,1\n")
    out.write_text("x")
    refused("already exists", existing="x")                                                            # a pack is never overwritten
    out.unlink()
    with pytest.raises(FileNotFoundError):                                                              # every condition holds now: only then is the pool opened
        L.pack_real(ctx, out)


def endpoint_rows(world, ctx, factor=None):
    origin = L.origin_of_allowed(ctx, ())
    origin.update({i: "H2" for i in world["ids102"]})
    objs, no_truth = L.assemble_objects(origin, ctx)
    by = {o["id"]: o for o in objs}
    rows = []
    with H.heldout_guards_lifted(H.validate_freeze()):
        for i in world["ids102"]:
            if i in by:
                m = V.price_v2(by[i]["name"], by[i]["volume_ml"], V.build_table_v2(objs, exclude_ids=[i]), mode="dsh")["mass_g"]
                rows.append([i, by[i]["name"], repr(m * (factor if (factor and i == "h_banana_0") else 1.0))])
    return rows, no_truth


def test_pack_real_success_consistency_gate_and_failed_gate(world, tmp_path):
    ctx = real_ctx(world, tmp_path)
    (tmp_path / "GO.txt").write_text("the owner's words, time\n")
    (tmp_path / "run.json").write_text(json.dumps({"mode": "real"}))
    (tmp_path / "loo").mkdir()
    rows, no_truth = endpoint_rows(world, ctx)
    assert no_truth == ["d_peach_1", "h_peach_0"]
    write_items(tmp_path / "loo" / "objects.csv", rows, cols=("id", "name", "mass_L"))
    V.reset_requests()
    rep = L.pack_real(ctx, tmp_path / "pack_345.json")
    assert rep["consistency_gate"]["pass"] and rep["consistency_gate"]["compared"] == 4 and rep["consistency_gate"]["missing_in_endpoint_file"] == 0
    assert rep["consistency_gate"]["largest_scaled_difference"] <= 1e-9
    assert set(V.requested_ids()) == set(world["allowed"]) | set(world["ids102"]) and rep["n_ids"] == 22
    pack = L.load_pack(tmp_path / "pack_345.json")
    assert pack.data["kind"] == "real" and "h_apple_0" in pack.ids and pack.data["without"]["h_peach_0"] == {} and set(pack.data["no_truth_ids"]) == {"d_peach_1", "h_peach_0"}
    # the pack prices a held-out object the way the endpoint does, and the families come from ONE map over all categories present
    rows2, _ = endpoint_rows(world, ctx, factor=1.001)
    write_items(tmp_path / "loo2.csv", rows2, cols=("id", "name", "mass_L"))
    (tmp_path / "loo" / "bad.csv").write_text((tmp_path / "loo2.csv").read_text())
    V.reset_requests()
    with pytest.raises(L.GateFailure, match="consistency gate"):
        L.pack_real(ctx, tmp_path / "pack_bad.json", loo_file="bad.csv")
    assert (tmp_path / "pack_bad.json.failed").exists() and not (tmp_path / "pack_bad.json").exists() and not L.sidecar_path(tmp_path / "pack_bad.json").exists()
    with pytest.raises(L.LinesError):
        L.load_pack(tmp_path / "pack_bad.json")                                                        # a failed pack cannot be used by `price`
    (tmp_path / "loo" / "garbled.csv").write_text("id,name,mass_L\nh_apple_0,apple,not-a-number\n")
    V.reset_requests()
    with pytest.raises(L.GateFailure, match="ValueError"):                                              # an unreadable endpoint file is a failed gate too
        L.pack_real(ctx, tmp_path / "pack_garbled.json", loo_file="garbled.csv")
    assert (tmp_path / "pack_garbled.json.failed").exists() and not (tmp_path / "pack_garbled.json").exists()


# ================================================================ self-test and the command line ===================================================
def test_selftest_committed_constants_hold_for_v1_v2_and_the_dry_pack():
    rep = L.run_selftest(None)
    assert rep["ok"] and rep["lines"]["v1"]["status"] == "ok" and rep["lines"]["v2"]["status"] == "ok" and "loo" not in rep["lines"]
    pack = L.LINES_DIR / "pack_dry_243.json"
    rep = L.run_selftest(pack)
    assert rep["ok"] and rep["lines"]["loo"]["status"] == "ok"
    assert rep["lines"]["v1"]["rows"] == 31


def test_selftest_detects_a_changed_input_and_records_without_overwriting(tmp_path):
    dry = {"out": str(L.LINES_DIR / "pack_dry_243.json")}                                                # the committed dry pack: the self-test input names real pool ids
    inp = tmp_path / "in.csv"
    inp.write_text(L.SELFTEST_IN.read_text().replace("st01,apple,250,", "st01,apple,251,"))
    paths = L.SelfPaths(inp=inp, aliases=L.SELFTEST_ALIASES, hashes=L.SELFTEST_HASHES)
    rep = L.run_selftest(None, paths=paths)
    assert not rep["ok"] and rep["lines"]["v2"]["status"] == "DIFFERS" and rep.get("input_file")
    hashes = tmp_path / "hashes.json"
    paths = L.SelfPaths(inp=L.SELFTEST_IN, aliases=L.SELFTEST_ALIASES, hashes=hashes)
    assert not L.run_selftest(None, paths=paths)["ok"]                                                  # no committed hash: a failure for v1 and v2
    rep = L.run_selftest(dry["out"], record=True, paths=paths)
    assert rep["ok"] and set(rep["recorded"]) == {"input", "aliases", "v1", "v2", "loo"}
    committed = json.loads(L.SELFTEST_HASHES.read_text())
    mine = json.loads(hashes.read_text())
    assert mine["lines"] == committed["lines"] and mine["input"] == committed["input"]               # the same constants as the committed ones
    assert L.run_selftest(dry["out"], paths=paths)["ok"]
    mine["lines"]["v1"] = "0" * 64
    hashes.write_text(json.dumps(mine))
    rep = L.run_selftest(dry["out"], record=True, paths=paths)
    assert not rep["ok"] and json.loads(hashes.read_text())["lines"]["v1"] == "0" * 64                 # an existing entry is never changed
    rep = L.run_selftest(None, paths=L.SelfPaths(inp=L.SELFTEST_IN, aliases=L.SELFTEST_ALIASES, hashes=L.SELFTEST_HASHES))
    assert rep["ok"]


def test_command_line_price_and_summary_exit_codes(tmp_path):
    inp = write_items(tmp_path / "in.csv", [["a", "apple", "250", ""], ["b", "unknown thing", "90", ""], ["c", "banana", "x", ""]])
    out = tmp_path / "sub" / "out.csv"
    assert L.main(["price", "--line", "v2", "--in", str(inp), "--out", str(out)]) == 0
    assert out.read_bytes() == L.price_bytes("v2", L.read_items(inp, "v2"))
    rows = read_rows(out)
    assert list(rows[0].keys()) == list(L.OUT_COLS) and [r["row_id"] for r in rows] == ["a", "b", "c"] and rows[2]["rule"] == "invalid volume" and rows[2]["mass_g"] == ""
    assert out.read_bytes().endswith(b"\n") and b"\r" not in out.read_bytes()
    assert L.main(["price", "--line", "loo", "--in", str(inp), "--out", str(tmp_path / "o2.csv"), "--pack", str(tmp_path / "none.json")]) == 2
    assert L.main(["price", "--line", "v1", "--in", str(inp), "--out", str(tmp_path / "o3.csv"), "--aliases", str(tmp_path / "a.csv")]) == 2
    assert L.main(["self-test", "--pack", str(tmp_path / "none.json")]) == 2


def test_script_mode_without_pythonpath_and_forced_stand_in_give_the_committed_bytes(tmp_path):
    committed = json.loads(L.SELFTEST_HASHES.read_text())["lines"]["v2"]
    script = Path(L.__file__)
    for forced in (False, True):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH" and k != L.FORCE_PLACEHOLDER_ENV}
        if forced:
            env[L.FORCE_PLACEHOLDER_ENV] = "1"
        out = tmp_path / f"v2_{forced}.csv"
        r = subprocess.run([sys.executable, str(script), "price", "--line", "v2", "--in", str(L.SELFTEST_IN), "--aliases", str(L.SELFTEST_ALIASES), "--out", str(out)],
                           capture_output=True, text=True, env=env, cwd=str(tmp_path))
        assert r.returncode == 0, r.stderr[-1500:]
        assert hashlib.sha256(out.read_bytes()).hexdigest() == committed
        assert ("INSTALLED" in r.stderr) if forced else True
