"""docs/NAMER2.md section 2 is rendered from the committed result files by eval.namer2_doc_tables: the document must hold exactly that text (no number of the section is typed by hand), and section 0 of the
document, the declaration, must still be the text of the commit that declared it (06510e3d; amendments go into section A only)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from eval import namer2_doc_tables as D

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "docs" / "NAMER2.md"


def section0(text: str) -> str:
    return text[text.index("## 0. Declared before any new arm was scored"):text.index("## A. Amendments")]


def test_section_2_of_the_document_is_what_the_result_files_render():
    doc = DOC.read_text()
    assert doc.count(D.BEGIN) == 1 and doc.count(D.END) == 1
    block = doc[doc.index(D.BEGIN):doc.index(D.END) + len(D.END)]
    assert block == D.section2(), "regenerate: python3 -I pipeline/eval/namer2_doc_tables.py --write docs/NAMER2.md"
    assert doc.index("## 1. Stage 1 log") < doc.index(D.BEGIN)                                # section 2 follows section 1 (and the amendments before it are not touched)


def test_the_rendered_section_names_its_facts_and_uses_the_committed_files(tmp_path):
    text = D.section2()
    for needle in ("decision `n0_stays`", "Table 2.1.", "Table 2.7.", "### 2.9 Reproduce", "not yet", "N0 median per-plate APE", "nm2_redo_score.sh"):
        assert needle in text, needle
    assert D.replace_in("a\n" + D.BEGIN + "\nold\n" + D.END + "\nb", "NEW") == "a\nNEW\nb"          # the replacement keeps the text around the markers


def test_section_0_of_the_document_is_the_declared_text():
    ref = subprocess.run(["git", "show", "06510e3d:docs/NAMER2.md"], cwd=REPO, capture_output=True, text=True)
    if ref.returncode != 0:
        pytest.skip("commit 06510e3d (the declaration) is not in this checkout")
    assert section0(DOC.read_text()) == section0(ref.stdout)
