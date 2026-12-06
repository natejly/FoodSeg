"""The table cutter of section 7 of docs/S3D_EASY.md (tools.s3e_test_doc_tables): a row of the document is one row of the scorer's wide table, with its numbers rounded to one decimal and empty cells where a comparison does not exist."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3e_test_doc_tables as DT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DEV = pd.read_csv(REPO / "results/s3deasy/checks/dev_tables.csv")


def row_of(arm, masks="gt", pop="all", group="all", basis="event"):
    d = DEV[(DEV.group == group) & (DEV.basis == basis) & (DEV.masks == masks) & (DEV["pop"] == pop) & (DEV.arm == arm)]
    assert len(d) == 1
    return d.iloc[0]


def test_the_readout_table_is_cut_from_the_wide_table_row_by_row():
    md, facts = DT.render(DEV, "readouts")
    assert facts == {"n_items": 46, "n_ip": 46, "n_v3b": 46, "n_scenes": 46, "n_categories": 21}
    lines = md.splitlines()
    assert len(lines) == 2 + 5 and lines[0].count("|") == lines[1].count("|") == lines[2].count("|") == 10
    t1, f = row_of("T1"), row_of("RO_f")
    assert t1.score == pytest.approx(5.829466374)
    assert f"| {DT.ci(t1.score, t1.score_lo, t1.score_hi)} | {DT.ci(t1.median_ip, t1.lo_ip, t1.hi_ip)} | {DT.ci(t1.median_v3b, t1.lo_v3b, t1.hi_v3b)} |" in lines[2]
    assert lines[2].startswith("| T1 = S_mid, w 0.75 |") and "5.8 [3.9, 11.1]" in lines[2] and lines[2].rstrip().endswith("|  |")                     # T1 has no difference to itself
    assert DT.ci(f.d_t1, f.d_t1_lo, f.d_t1_hi) in lines[3] and DT.ci(f.d_c2, f.d_c2_lo, f.d_c2_hi) in lines[3] and f"{DT.f1(f.signed_ip)} / {DT.f1(f.signed_v3b)}" in lines[3]


def test_the_arms_and_refs_tables_have_empty_cells_where_there_is_no_comparison():
    md, _ = DT.render(DEV, "arms", masks="sam", pop="ge20")
    lines = md.splitlines()
    assert [ln.split("|")[1].strip() for ln in lines[2:]] == ["C1 (owner's blend)", "C2 (plane closing)", "R0 (shipped gate)", "T1 = S_mid, w 0.75", "T2 = S_hid", "T3 = S_mid"]
    cells = [c.strip() for c in lines[2].split("|")[1:-1]]
    assert cells[6] == "" and cells[7] != "" and cells[8] != ""                                                                                  # C1: no difference to itself, but to C2 and R0
    cells = [c.strip() for c in lines[4].split("|")[1:-1]]
    assert cells[6] == "" and cells[7] == "" and cells[8] == ""                                                                                  # R0 has none of the three
    r, facts = DT.render(DEV, "refs", masks="gt", pop="all")
    assert len(r.splitlines()) == 2 + 3 and facts["n_items"] == 46


def test_an_unknown_context_is_an_error():
    with pytest.raises(ValueError):
        DT.render(DEV, "arms", group="III")
    with pytest.raises(ValueError):
        DT.render(DEV, "arms", masks="oracle")
