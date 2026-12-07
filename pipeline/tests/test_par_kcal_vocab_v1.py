"""K10n (track PAR/kcal): tests of results/par_kcal/vocab/aliases_v1.csv, the vocabulary map after the logged rule of the names-only check of v0.

The check (results/par_kcal/scripts/k10_vocab_check.py, outputs in results/par_kcal/vocab/check_v0/) applied one rule, logged before any name pair was opened: the 59 aliases of v0
whose `relation` is not `kind-of` and the 190 `kind-of` aliases are judged as two blocks; counted over the rows whose pipeline name step (a) does not resolve (both files, all arms),
a block stays unless it sends more rows to WRONG than to RIGHT; a block that fails is removed.  v1 is v0 without the block(s) that fail: same columns, same order, nothing added,
nothing else removed.  These tests read repository files only: v0, v1, the files of the check folder and the frozen alias reader of pipeline/eval/par_kcal_v2.py.  Nothing is written.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import pytest

from eval import par_kcal_v2 as V2

ROOT = Path(__file__).resolve().parents[2]
VOCAB = ROOT / "results" / "par_kcal" / "vocab"
V0 = VOCAB / "aliases_v0.csv"
V1 = VOCAB / "aliases_v1.csv"
CHECK = VOCAB / "check_v0"
RULE_FILE = Path("/home/nate/data/foodseg_par/coord/entry_57_kcal_vocab_rule.md")
PAIR_FILES = ["/home/nate/data/foodseg_main/for_par/name_pairs/dev.csv", "/home/nate/data/foodseg_main/for_par/name_pairs/val.csv"]

V1_SHA256 = "4e58a9c7c3663a814e75a71a0321d7efd4552a48c3c46e51df184e66cce4f931"
BLOCK_NAME = {"nonko": "non-kind-of", "ko": "kind-of"}


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lines_of(path) -> list:
    return Path(path).read_bytes().splitlines(keepends=True)


def record(line: bytes) -> list:
    recs = list(csv.reader([line.decode("utf-8")]))
    assert len(recs) == 1 and len(recs[0]) == 4
    return recs[0]


def block_of(line: bytes) -> str:
    return "ko" if record(line)[2] == "kind-of" else "nonko"


def read_csv(path) -> tuple:
    rd = csv.DictReader(io.StringIO(Path(path).read_bytes().decode("utf-8"), newline=""))
    rows = list(rd)
    return list(rd.fieldnames or []), rows


def problems(v0_lines: list, v1_lines: list) -> list:
    """What makes v1_lines not 'v0 without some lines': a different header, a line that is not a line of v0, a line out of v0's order, or a duplicate."""
    out = []
    if v1_lines[:1] != v0_lines[:1]:
        out.append("header differs")
    pos = {ln: i for i, ln in enumerate(v0_lines)}
    last = 0
    for ln in v1_lines[1:]:
        if ln not in pos:
            out.append(("not a line of v0", ln))
        elif pos[ln] <= last:
            out.append(("out of order or duplicate", ln))
        else:
            last = pos[ln]
    return out


@pytest.fixture(scope="module")
def summary():
    return json.loads((CHECK / "summary.json").read_text(encoding="utf-8"))


def failing_blocks(summary) -> list:
    return [b for b in ("nonko", "ko") if summary["verdict"][b]["verdict"] == "fails"]


def test_v1_is_pinned(summary):
    assert sha256(V1) == V1_SHA256
    assert summary["v1"]["sha256"] == V1_SHA256


def test_v0_is_the_file_that_was_checked(summary):
    assert sha256(V0) == summary["inputs"]["aliases_v0"]["sha256"]


def test_the_rule_recomputed_from_the_counts_of_the_summary(summary):
    for b in ("nonko", "ko"):
        v = summary["verdict"][b]
        assert v["block"] == BLOCK_NAME[b]
        assert v["verdict"] == ("fails" if v["wrong"] > v["right"] else "stays")
        sc = summary["scopes"]["both"]["all"]["rows"]
        assert (sc[b + "_right"], sc[b + "_wrong"]) == (v["right"], v["wrong"])
    assert summary["v1"]["written"] == bool(failing_blocks(summary))
    assert summary["v1"]["removed_blocks"] == [BLOCK_NAME[b] for b in failing_blocks(summary)]


def test_v1_has_the_columns_of_v0_and_is_a_subset_of_v0_in_the_same_order():
    v0, v1 = lines_of(V0), lines_of(V1)
    assert problems(v0, v1) == []
    assert len(v1) <= len(v0)
    f0, _ = read_csv(V0)
    f1, _ = read_csv(V1)
    assert f1 == f0 == ["alias", "row_name", "relation", "note"]


def test_v1_is_v0_without_exactly_the_failing_blocks(summary):
    v0, v1 = lines_of(V0), lines_of(V1)
    fail = failing_blocks(summary)
    assert len(v0) - 1 == summary["inputs"]["aliases_v0"]["aliases"] == 249
    expected = b"".join([v0[0]] + [ln for ln in v0[1:] if block_of(ln) not in fail])
    assert V1.read_bytes() == expected
    removed = [ln for ln in v0[1:] if block_of(ln) in fail]
    assert len(v1) - 1 == len(v0) - 1 - len(removed) == summary["v1"]["aliases"]
    assert len(removed) == summary["v1"]["removed_aliases"]
    assert all(block_of(ln) not in fail for ln in v1[1:])                    # no alias of a removed block is left
    kept_blocks = {b for b in ("nonko", "ko") if b not in fail}
    for b in kept_blocks:                                                    # a block that stays keeps every one of its aliases
        assert [ln for ln in v1[1:] if block_of(ln) == b] == [ln for ln in v0[1:] if block_of(ln) == b]


def test_v1_parses_with_the_frozen_reader_and_adds_nothing():
    p0, p1 = V2.read_alias_pairs(V0), V2.read_alias_pairs(V1)
    assert all(p in p0 for p in p1)
    assert p1 == [(a, r) for a, r in p0 if (a, r) in set(p1)]
    assert len(V2._alias_map(p1)) == len(p1)                                 # raises ValueError on two row names for one normalised alias; empty map gives {}


def test_cases_and_per_alias_files_agree_with_the_verdict(summary):
    _, cases = read_csv(CHECK / "cases.csv")
    _, per = read_csv(CHECK / "per_alias.csv")
    v0_aliases = {r["alias"]: r for r in read_csv(V0)[1]}
    assert {r["alias"] for r in per} == set(v0_aliases) and len(per) == len(v0_aliases)
    for b in ("nonko", "ko"):
        for res, key in (("RIGHT", "right"), ("WRONG", "wrong")):
            n_cases = sum(1 for r in cases if r["block"] == BLOCK_NAME[b] and r["result"] == res)
            n_per = sum(int(r[key]) for r in per if r["block"] == BLOCK_NAME[b])
            assert n_cases == n_per == summary["verdict"][b][key]
    assert all(r["alias"] in v0_aliases and r["relation"] == v0_aliases[r["alias"]]["relation"] for r in cases)
    assert all(per_row["relation"] == v0_aliases[per_row["alias"]]["relation"] and per_row["target"] == v0_aliases[per_row["alias"]]["row_name"] for per_row in per)


def test_the_check_opened_only_the_two_allowed_pair_files(summary):
    assert summary["opened_under_foodseg_main"] == sorted(PAIR_FILES)
    assert sorted(v["path"] for v in summary["inputs"]["pairs"].values()) == sorted(PAIR_FILES)
    text = (CHECK / "summary.md").read_text(encoding="utf-8")
    assert ("No `aliases_v1.csv` is written" in text) == (not summary["v1"]["written"])      # the first sentence of summary.md says what the rule did


def test_readme_holds_the_rule_word_for_word():
    if not RULE_FILE.exists():
        pytest.skip("the planner's rule file is outside the repository and is not on this machine")
    rule = RULE_FILE.read_text(encoding="utf-8").strip("\n")
    assert rule and rule in (CHECK / "README.md").read_text(encoding="utf-8")


def test_the_checker_catches_planted_errors():
    v0 = lines_of(V0)
    ok = [v0[0]] + v0[1:4]
    assert problems(v0, ok) == []
    assert problems(v0, ok + [b"new alias,Apple,synonym,planted\n"]) != []             # a line that v0 does not have
    assert problems(v0, [v0[0]] + [v0[2], v0[1]]) != []                                # same lines, other order
    assert problems(v0, [v0[0]] + [v0[1], v0[1]]) != []                                # a duplicate
    assert problems(v0, [b"alias,row_name,relation,notes\n"] + v0[1:3]) != []          # another header
    assert problems(v0, [v0[0], v0[1].replace(b",", b";", 1)]) != []                   # a changed line
