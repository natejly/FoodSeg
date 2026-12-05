"""Tests of tools.covgap_numcheck: the committed sections of docs/COV_GAP.md pass, and deliberate mutations of a copy are caught (a changed decimal in a paragraph, an interval end, a table cell, a derived number, an integer claim, a
verbatim table row), so that a pass means something."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools import covgap_numcheck as N
from tools import voldial_r2a_numcheck as R

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/COV_GAP.md"


@pytest.fixture(scope="module")
def sections():
    text, heads = N.split_sections(DOC.read_text())
    if not any("## 4." in h for h in heads):
        pytest.skip("section 4 not written")
    return text


@pytest.fixture(scope="module")
def checker():
    return R.Checker(ROOT, ROOT / "results/covgap")


def test_committed_sections_pass(sections, checker):
    res = N.check_text(sections, ROOT, checker=checker)
    assert res["not_found_count"] == 0 and not res["units_without_source"] and not res["unresolved_files"] and not res["derived_failed"] and not res["a1_table"]["bad"], \
        (res["not_found"][:3], res["units_without_source"][:2], res["a1_table"])
    assert res["a1_table"]["rows"] == 4 and res["derived_verified"]
    cl = N.check_claims_on(sections, ROOT)
    assert not cl["failed"] and cl["verified"] == cl["checked"] > 8
    assert all(N.check_renders(ROOT).values())
    pe = N.check_point_estimates(ROOT)
    assert pe["ok"] and pe["score_rows"] == 120 and pe["change_rows"] == 90
    si = N.check_support_independent(ROOT)
    assert si["ok"] and si["csv_rows"] == 56 and set(si["d_mm"]) == {"kiwi", "sweet potato"}


def _mutate_token(text: str, tok, shift: int) -> str:
    """Change the last digit of one number by `shift` (mod 10) in place."""
    digits = [i for i in range(tok.start, tok.end) if text[i].isdigit()]
    i = digits[-1]
    return text[:i] + str((int(text[i]) + shift) % 10) + text[i + 1:]


def test_mutated_numbers_are_caught(sections, checker):
    masked, _ = N.preprocess(sections)                         # blanks labels and declared contexts one character for one: positions are those of `sections`
    toks = [t for t in R.tokens(R.mask_refs(sections)) if masked[t.start:t.end] == sections[t.start:t.end]]
    a1_lines = [m.span() for m in N.A1_TABLE_ROW.finditer(sections)]
    toks = [t for t in toks if not any(s <= t.start < e for s, e in a1_lines)]          # the A1.w2 table has its own mutation test below
    # every 61st remaining decimal (prose, interval ends, verbatim table cells), deterministic; try several digit shifts and require that the mutation is caught for at least one of them
    picks = toks[7::61]
    assert len(picks) >= 20
    missed = []
    for tok in picks:
        caught = False
        for shift in (3, 5, 7, 4):
            res = N.check_text(_mutate_token(sections, tok, shift), ROOT, checker=checker)
            if res["not_found_count"] > 0 or res["a1_table"]["bad"] or res["derived_failed"]:
                caught = True
                break
        if not caught:
            missed.append(tok.text)
    assert not missed, missed


def test_mutated_integer_claims_and_derived_numbers_and_table_rows_are_caught(sections, checker):
    cl = N.check_claims_on(sections.replace("2378 item rows", "2377 item rows"), ROOT)
    assert cl["failed"] and cl["failed"][0]["id"] == "item rows"
    assert N.check_claims_on(sections.replace("12 of the 1840", "13 of the 1840"), ROOT)["failed"]
    bad = sections.replace("18.82", "18.83", 1)
    res = N.check_text(bad, ROOT, checker=checker)
    assert res["not_found_count"] > 0 or res["derived_failed"]
    row = next(l for l in sections.splitlines() if l.startswith("| plate (20261017_212836) | kiwi |"))
    res = N.check_text(sections.replace(row, row.replace("114.38", "114.39")), ROOT, checker=checker)
    assert res["a1_table"]["bad"]
    vrow = next(l for l in sections.splitlines() if re.match(r"^\| 180 \| 179 / 179 \| 5 / 5 \|", l))
    mut = re.sub(r"(\d+\.\d)", lambda m: f"{float(m.group(1)) + 0.7:.1f}", vrow, count=1)          # one cell of a verbatim table row changed
    assert mut != vrow
    res = N.check_text(sections.replace(vrow, mut, 1), ROOT, checker=checker)
    assert res["table_rows"]["not_found"], "a changed cell of a verbatim table row must break the one-row check"
