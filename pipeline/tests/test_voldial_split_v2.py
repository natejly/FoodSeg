"""The category-level DEV / TEST split of EASY-single (docs/VOL_DIAL.md amendment A3 item 1): rule, invariants, and the committed file against the rule.
Synthetic fixtures for the rule; the committed split file is compared with the id columns of the objects table (no truth column is read)."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import voldial_split_v2 as SP  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def _cats(n=33):
    return [f"cat{i:02d}" for i in range(n)]


def test_rule_is_sha256_of_name_plus_salt_ascending_first_eleven_test():
    cats = _cats()
    split = SP.category_split(cats)
    order = sorted(cats, key=lambda c: hashlib.sha256((c + "easy-split-v2").encode("utf-8")).hexdigest())
    assert [c for c in order if split[c] == "TEST"] == order[:11]
    assert [c for c in order if split[c] == "DEV"] == order[11:]
    assert sum(v == "TEST" for v in split.values()) == 11 and sum(v == "DEV" for v in split.values()) == 22


def test_order_of_the_input_does_not_matter():
    cats = _cats()
    assert SP.category_split(cats) == SP.category_split(list(reversed(cats)))


def test_every_object_follows_its_category_and_rows_are_in_scene_order():
    cats = _cats(33)
    objs = [{"sid": f"s{998000 + i}", "object": f"o{i}", "category": cats[i % 33]} for i in range(79)]
    rows = SP.split_rows(cats, list(reversed(objs)))
    split = SP.category_split(cats)
    assert [r["scene_id"] for r in rows] == sorted(o["sid"] for o in objs)
    assert all(r["split"] == split[r["category"]] for r in rows)
    assert len(rows) == 79


def test_refuses_unknown_category_duplicate_scene_and_duplicate_object_and_too_few_categories():
    cats = _cats()
    with pytest.raises(ValueError):
        SP.split_rows(cats, [{"sid": "s1", "object": "o1", "category": "not-a-category"}])
    with pytest.raises(ValueError):
        SP.split_rows(cats, [{"sid": "s1", "object": "o1", "category": "cat00"}, {"sid": "s1", "object": "o2", "category": "cat00"}])
    with pytest.raises(ValueError):
        SP.split_rows(cats, [{"sid": "s1", "object": "o1", "category": "cat00"}, {"sid": "s2", "object": "o1", "category": "cat01"}])
    with pytest.raises(ValueError):
        SP.category_split(_cats(11))
    with pytest.raises(ValueError):
        SP.category_split(["a", "a"] + _cats(20))


def test_text_roundtrip_has_header_and_four_columns():
    rows = SP.split_rows(_cats(), [{"sid": "s2", "object": "b", "category": "cat01"}, {"sid": "s1", "object": "a", "category": "cat00"}])
    lines = SP.to_text(rows).splitlines()
    assert lines[0] == "category\tobject\tscene_id\tsplit"
    assert all(len(ln.split("\t")) == 4 for ln in lines) and lines[1].split("\t")[2] == "s1"


def test_committed_split_file_equals_the_rule():
    f = ROOT / "results" / "voldial" / "easy_split_v2.tsv"
    cat = ROOT / "results" / "mf3d" / "easy_categories.tsv"
    obj = ROOT / "results" / "mf3d" / "easy_objects.tsv"
    if not (f.exists() and cat.exists() and obj.exists()):
        pytest.skip("committed split or its inputs not present")
    rows = SP.split_rows(SP.read_easy_categories(cat), SP.read_objects(obj))
    assert f.read_text() == SP.to_text(rows)
    cats = {r["category"]: r["split"] for r in rows}
    assert len(cats) == 33 and sum(v == "TEST" for v in cats.values()) == 11 and sum(v == "DEV" for v in cats.values()) == 22
    assert len(rows) == 79
