"""K10v (track PAR/kcal): tests of the vocabulary map results/par_kcal/vocab/aliases_v0.csv.

The map is a vocabulary mapping onto the density table's rows (alias -> row name), written blind from the row names alone.  These tests read only the allowed files: the
version-2 table (row keys, categories and names), the census of the categories that get rows later, the three vocab csv files and the README.  They call the frozen lookup of
pipeline/eval/par_kcal_v2.py (resolve_row, resolve_trace, shipped_kind, _alias_map, read_alias_pairs) and its normaliser (par_kcal_price.norm_name).  Nothing is written.

The check table is built in memory: the rows of the version-2 table plus one placeholder row (key = frozen normaliser of the category, name = the census name) for every census
category without a row.  On the real version-2 table alone an alias of a census-only row finds no row (it is inert until the row exists).
"""
from __future__ import annotations

import csv
import functools
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from eval import par_kcal_price as P
from eval import par_kcal_v2 as V2

ROOT = Path(__file__).resolve().parents[2]
VOCAB = ROOT / "results" / "par_kcal" / "vocab"
ALIASES = VOCAB / "aliases_v0.csv"
BLOCKED = VOCAB / "blocked_by_guard_v0.csv"
REMOVED = VOCAB / "removed_v0.csv"
README = VOCAB / "README.md"
TABLE = ROOT / "results" / "par_kcal" / "v2" / "table.json"
CENSUS = ROOT / "results" / "par_kcal" / "heldout2" / "census_names.csv"

ALIASES_SHA256 = "57ebf6f34b0fd040011dd4db3a6783665edc8bcaec51440877f1ba520d8d0b7b"
RELATIONS = {"synonym", "regional", "spelling", "menu", "abbrev", "kind-of"}
LABEL = "a vocabulary mapping onto the table's rows; not learned from any pipeline output"


def _read(path):
    rd = csv.DictReader(io.StringIO(Path(path).read_bytes().decode("utf-8"), newline=""))
    return list(rd.fieldnames or []), list(rd)


@pytest.fixture(scope="module", autouse=True)
def _cached_normaliser():
    """The frozen normaliser is a pure function; the frozen lookup normalises the whole alias map on every call, so a cache of the same function (restored afterwards) keeps the
    run short.  Values are those of the frozen normaliser."""
    real = P.norm_name
    P.norm_name = functools.lru_cache(maxsize=None)(real)
    yield
    P.norm_name = real


@pytest.fixture(scope="module")
def world():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    rows = dict(table["rows"])
    table_cats = {r["category"] for r in rows.values()}
    text = CENSUS.read_text(encoding="utf-8")
    census = list(csv.DictReader(io.StringIO("".join(ln for ln in text.splitlines(True) if not ln.startswith("#")), newline="")))
    census_keys = {}
    for r in census:
        key = P.norm_name(r["category"])
        census_keys[r["category"]] = key
        if key not in rows:
            rows[key] = {"category": r["category"], "name": r["name"], "placeholder": True}
    return {"check": {"rows": rows, "version": "in-memory check table"}, "real": {"rows": table["rows"], "version": "version 2 table"}, "table_cats": table_cats,
            "cats": table_cats | {r["category"] for r in census}, "census": census, "census_keys": census_keys}


def problems(pairs, w):
    """Every violation of the map rules by a list of (alias, row_name) pairs, by the frozen lookup; [] for a clean map."""
    out = []
    norms = Counter(P.norm_name(a) for a, _ in pairs)
    seen, use = set(), []
    for a, r in pairs:                       # the frozen alias map refuses two targets for one normalised alias: resolve with the first
        k = P.norm_name(a)
        if k not in seen:
            seen.add(k)
            use.append((a, r))
    for a, r in pairs:
        k = P.norm_name(a)
        if r not in w["cats"]:
            out.append(("unknown row name", a, r))
        if norms[k] > 1:
            out.append(("duplicate normalised alias", a, r))
        if k in w["check"]["rows"]:
            out.append(("equals a row key", a, r))
        if k in w["census_keys"].values():
            out.append(("equals a census category", a, r))
        row, step = V2.resolve_row(a, w["check"], use)
        if step != "b" or row is None or row["category"] != r:
            out.append(("does not resolve to its target by step b", a, r))
    return out


def test_world_is_the_expected_one(world):
    assert len(world["census"]) == 30
    assert len(world["check"]["rows"]) == len(world["cats"])          # one key per category, no two categories share a key
    assert {P.norm_name(c) for c in world["cats"]} == set(world["check"]["rows"])


def test_file_is_pinned():
    assert hashlib.sha256(ALIASES.read_bytes()).hexdigest() == ALIASES_SHA256


def test_columns_relations_and_plain_text():
    fields, rows = _read(ALIASES)
    assert fields == ["alias", "row_name", "relation", "note"]
    assert rows
    assert {r["relation"] for r in rows} <= RELATIONS
    for r in rows:
        assert r["alias"].strip() == r["alias"] and r["alias"]
        assert r["row_name"].strip() == r["row_name"] and r["row_name"]
        assert r["alias"].isascii() and r["row_name"].isascii() and r["note"].isascii()


def test_parses_with_the_frozen_reader():
    pairs = V2.read_alias_pairs(ALIASES)
    _, rows = _read(ALIASES)
    assert pairs == [(r["alias"], r["row_name"]) for r in rows]
    amap = V2._alias_map(pairs)                                       # raises ValueError when one normalised alias has two different row names
    assert len(amap) == len(pairs)                                    # and one entry per alias: the normalised aliases are unique


def test_every_target_is_a_row_name_of_the_table_or_the_census(world):
    _, rows = _read(ALIASES)
    assert {r["row_name"] for r in rows} <= world["cats"]


def test_normalised_aliases_collide_with_no_row_key_and_no_census_category(world):
    norms = [P.norm_name(a) for a, _ in V2.read_alias_pairs(ALIASES)]
    assert all(norms)
    assert len(set(norms)) == len(norms)
    assert not set(norms) & set(world["check"]["rows"])               # no key of the table, no key of a census category
    assert not set(norms) & set(world["census_keys"].values())


def test_every_alias_resolves_to_its_target_by_step_b(world):
    pairs = V2.read_alias_pairs(ALIASES)
    for a, r in pairs:
        row, step = V2.resolve_row(a, world["check"], pairs)
        assert step == "b", (a, r, step)
        assert row["category"] == r, (a, r, row["category"])
        tr = V2.resolve_trace(a, world["check"], pairs)
        assert not tr["blocked"] and tr["kind"] == tr["row_kind"], (a, r)
    assert problems(pairs, world) == []


def test_on_the_real_table_table_targets_resolve_and_census_only_targets_are_inert(world):
    pairs = V2.read_alias_pairs(ALIASES)
    n_table = n_inert = 0
    for a, r in pairs:
        row, step = V2.resolve_row(a, world["real"], pairs)
        if r in world["table_cats"]:
            assert step == "b" and row["category"] == r, (a, r)
            n_table += 1
        else:
            assert (row, step) == (None, None), (a, r)
            n_inert += 1
    assert n_table > 0 and n_inert > 0


def test_blocked_list_holds_exactly_aliases_the_guard_blocks(world):
    fields, rows = _read(BLOCKED)
    assert fields == ["alias", "row_name", "relation", "kind_alias", "kind_row", "note"]
    assert rows
    map_norms = {P.norm_name(a) for a, _ in V2.read_alias_pairs(ALIASES)}
    seen = set()
    for r in rows:
        a, t = r["alias"], r["row_name"]
        k = P.norm_name(a)
        assert k not in map_norms and k not in seen, a
        seen.add(k)
        assert t in world["cats"] and r["relation"] in RELATIONS
        assert k not in world["check"]["rows"] and k not in world["census_keys"].values(), a
        tr = V2.resolve_trace(a, world["check"], [(a, t)])
        assert tr["blocked"] is True and tr["blocked_step"] == "b" and tr["step"] is None, a
        assert tr["candidate"]["category"] == t, a
        assert r["kind_alias"] == V2.shipped_kind(a) == tr["kind"], a
        assert r["kind_row"] == tr["row_kind"] and r["kind_alias"] != r["kind_row"], a
        assert V2.resolve_row(a, world["check"], [(a, t)]) == (None, None), a


def test_removed_and_excluded_strings_are_not_in_the_map(world):
    fields, rows = _read(REMOVED)
    assert fields == ["alias", "row_name", "stage", "reason"]
    assert {r["stage"] for r in rows} <= {"critic", "excluded"}
    map_norms = {P.norm_name(a) for a, _ in V2.read_alias_pairs(ALIASES)}
    for r in rows:
        assert P.norm_name(r["alias"]) not in map_norms, r
        assert r["reason"].strip() and r["row_name"] in world["cats"], r


def test_readme_label_and_counts():
    text = README.read_text(encoding="utf-8")
    assert LABEL in text
    want = {"aliases": r"^- aliases: (\d+)$", "rows": r"^- rows with at least one alias: (\d+)$", "critic": r"^- removed in the critic pass: (\d+)$",
            "excluded": r"^- considered and excluded before listing: (\d+)$", "blocked": r"^- blocked by the guard: (\d+)$"}
    got = {}
    for key, pat in want.items():
        m = re.search(pat, text, re.M)
        assert m, key
        got[key] = int(m.group(1))
    _, a = _read(ALIASES)
    _, b = _read(BLOCKED)
    _, rm = _read(REMOVED)
    assert got == {"aliases": len(a), "rows": len({r["row_name"] for r in a}), "critic": sum(r["stage"] == "critic" for r in rm),
                   "excluded": sum(r["stage"] == "excluded" for r in rm), "blocked": len(b)}


def test_the_check_has_teeth_it_catches_planted_errors(world):
    good = V2.read_alias_pairs(ALIASES)[:5]                                  # a small clean base; the checker's logic is what is tested here
    assert problems(good, world) == []
    kinds = lambda extra: {p[0] for p in problems(good + extra, world)}      # noqa: E731
    assert "equals a row key" in kinds([("apple", "Banana")])
    assert "equals a census category" in kinds([("tacos", "Sandwich")])
    assert "duplicate normalised alias" in kinds([("Asparagus Spears", "Cabbage")])                     # the same normalised alias as 'asparagus spear' of the base
    assert "unknown row name" in kinds([("tofu cube", "Tofu block")])
    assert "does not resolve to its target by step b" in kinds([("capsicum", "Bell Pepper")])         # blocked by the guard (kinds differ)
    assert "does not resolve to its target by step b" in kinds([("zebra dish", "Taco")])              # kinds differ (shipped kind of an unknown string)
