"""Tests of pipeline/tools/writeup_dataset_stats.py: the tables of docs/writeup/DATASET.md section 10 are what the committed source files render.

The marked blocks of the document and the files docs/writeup/tables/dataset_*.csv / .tex must equal a fresh rendering; the key numbers are
re-derived here with plain csv / gzip / json / numpy code (not the tool's code) from the same committed files; the tool must read no file of a
sealed or held-out set beyond the lists and the committed document; and one-line mutations of the rendering (a band edge, a set filter) must be
seen by the comparison."""
from __future__ import annotations

import csv
import gzip
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from tools import writeup_dataset_stats as W  # noqa: E402

DOC = ROOT / "docs" / "writeup" / "DATASET.md"
TAB = ROOT / "docs" / "writeup" / "tables"


@pytest.fixture(scope="module")
def rendered():
    return W.blocks(), W.files()


def test_blocks_of_the_document_are_what_the_sources_render(rendered):
    bl, _ = rendered
    doc = DOC.read_text()
    for name, text in bl.items():
        assert doc.count(f"<!-- block: dstats_{name} -->") == 1 and doc.count(f"<!-- end: dstats_{name} -->") == 1, name
        assert text in doc, f"block {name} differs: python3 pipeline/tools/writeup_dataset_stats.py --write"
    assert W.replace_blocks(doc, bl) == doc


def test_table_files_are_what_the_sources_render(rendered):
    _, fl = rendered
    for name, text in fl.items():
        assert (TAB / name).read_text() == text, f"{name} differs: python3 pipeline/tools/writeup_dataset_stats.py --write"
    assert {p.name for p in TAB.glob("dataset_*")} == set(fl)


def _rows(set_name: str):
    out = {}
    with gzip.open(ROOT / W.SRC["rows"], "rt") as f:
        for r in csv.DictReader(f):
            if r["set"] == set_name:
                out[(r["scene"], r["item_id"])] = r              # union over the cells of the set
    return out


def test_set_counts_rederived_with_plain_code():
    n = {s: _rows(s) for s in "ABCD"}
    assert {s: len({k[0] for k in v}) for s, v in n.items()} == {"A": 285, "B": 118, "C": 95, "D": 21}
    assert {s: len(v) for s, v in n.items()} == {"A": 1209, "B": 397, "C": 381, "D": 66}
    hold = [l.strip() for l in (ROOT / W.SRC["hold"]).read_text().splitlines() if l.strip()]
    assert len(hold) == 11
    a_hold = [r for r in n["A"].values() if r["family"] in hold]
    assert len(a_hold) == 514 and all(r["hold"] == "1" for r in a_hold)
    assert sum(1 for r in n["A"].values() if r["hold"] == "1") == 514
    # items per plate of the first sealed set
    per = Counter(k[0] for k in n["A"])
    assert min(per.values()) == 2 and max(per.values()) == 7 and float(np.median(list(per.values()))) == 4.0


def test_volume_bands_rederived_with_plain_code(rendered):
    A = _rows("A")
    v = np.array([float(r["true_vol_ml"]) for r in A.values()])
    edges = [0, 10, 20, 40, 80, np.inf]
    c = [int(((v >= edges[i]) & (v < edges[i + 1])).sum()) for i in range(5)]
    assert sum(c) == 1209
    t = next(t for t in W.tables() if t.name == "bands")
    row = next(r for r in t.rows if r[0].startswith("First sealed set [A], all items"))
    assert row[1] == 1209 and row[7:12] == c
    hold = np.array([float(r["true_vol_ml"]) for r in A.values() if r["hold"] == "1"])
    ch = [int(((hold >= edges[i]) & (hold < edges[i + 1])).sum()) for i in range(5)]
    row = next(r for r in t.rows if "held-out families [HOLD]" in r[0])
    assert row[1] == 514 and row[7:12] == ch
    assert next(r for r in t.rows if r[0].startswith("Second sealed set"))[1] == W.NR            # no per-item volume of the sealed set is tabulated


def test_second_sealed_set_counts_come_from_lists_and_the_document():
    lists = ROOT / "results" / "confirm2cap" / "lists"
    n = {p.name: len([l for l in p.read_text().splitlines() if l.strip()]) for p in lists.glob("confirm2_*.txt")}
    assert n["confirm2_plates_all4.txt"] == 253 and n["confirm2_plates_primary.txt"] == 200
    assert n["confirm2_t2_both.txt"] == 261 and n["confirm2_rep2_ok.txt"] == 261 and n["confirm2_rep3_ok.txt"] == 265
    c2 = W.confirm2()
    ips = {int(k.split()[-1]): v for k, v in c2["groups"].items() if k.startswith("items per scene")}
    assert sum(v[2] for v in ips.values()) == 200 and sum(k * v[2] for k, v in ips.items()) == 829
    assert sum(f[3] for f in c2["families"]) == 829 and sum(f[2] for f in c2["families"]) == 1041       # the family table of section 4.1 and the per-plate counts agree
    assert sum(1 for f in c2["families"] if f[1]) == 21 and len(c2["families"]) == 27
    ids = [l.strip() for l in (lists / "confirm2_plates_primary.txt").read_text().splitlines() if l.strip()]
    assert all(i.startswith("s99") for i in ids) and len(set(ids)) == 200
    assert set(ids) <= {l.strip() for l in (lists / "confirm2_plates_all4.txt").read_text().splitlines() if l.strip()}


def test_pool_and_single_food_counts_rederived():
    sp = json.loads((ROOT / W.SRC["pool"]).read_text())
    by = defaultdict(int)
    for m in sp["meshes"]:
        by[m["split"]] += 1
    assert dict(by) == {"train": 176, "val": 34, "test": 135} and sum(by.values()) == 345
    with open(ROOT / W.SRC["easy_split"]) as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert Counter(r["split"] for r in rows) == {"DEV": 51, "TEST": 28}
    assert len({r["category"] for r in rows if r["split"] == "DEV"}) == 22 and len({r["category"] for r in rows if r["split"] == "TEST"}) == 11
    assert len({r["category"] for r in rows if r["split"] == "DEV"} & {r["category"] for r in rows if r["split"] == "TEST"}) == 0       # the split is by category


def test_sources_never_touch_sealed_or_held_out_content():
    allowed_c2 = {"docs/CONFIRM2_CAPTURE.md"} | {v for k, v in W.SRC.items() if k.startswith("c2_")}
    for k, v in W.SRC.items():
        assert "seal2" not in v and "mirror_" not in v and "/test" not in v and "s3deasy" not in v, (k, v)
        if "confirm2cap" in v:
            assert v in allowed_c2 and v.endswith(".txt"), (k, v)              # list files only: ids and counts
    src = Path(W.__file__).read_text()
    assert "summary.json" not in src.split("SRC = {")[1].split("}")[0] and "confirm2cap_summary" not in src.split("SRC = {")[1].split("}")[0]


def test_mutations_are_seen(monkeypatch, rendered):
    bl, _ = rendered
    doc = DOC.read_text()
    # a band edge moved by one mL changes the band table and the comparison fails
    monkeypatch.setattr(W, "BANDS", [("below 10", 0.0, 11.0), ("10 to 20", 11.0, 20.0)] + W.BANDS[2:])
    assert W.blocks()["bands"] not in doc
    monkeypatch.undo()
    # a wrong family file for HOLD is refused by the tool
    monkeypatch.setitem(W.SRC, "hold", "results/frozen2/hold_derivation.tsv")
    with pytest.raises(AssertionError):
        W.tables()
    monkeypatch.undo()
    # a changed number in a block is found by the document comparison
    tampered = doc.replace("| First sealed set [A, CONFIRM-1] | sealed test, scored once; development since | 285 | 1209 |", "| First sealed set [A, CONFIRM-1] | sealed test, scored once; development since | 285 | 1210 |")
    assert tampered != doc and bl["sets"] not in tampered
    # the replacement keeps the text around the markers
    assert W.replace_blocks("a\n<!-- block: dstats_sets -->\nold\n<!-- end: dstats_sets -->\nb", {"sets": "NEW"}) == "a\nNEW\nb"


def test_tex_tables_use_booktabs(rendered):
    _, fl = rendered
    for name, text in fl.items():
        if name.endswith(".tex"):
            assert text.count("\\toprule") == 1 and text.count("\\midrule") == 1 and text.count("\\bottomrule") == 1, name
            assert "%" not in text.split("\n", 1)[1].replace("\\%", ""), name       # every percent sign in the body is escaped
