"""Smoke test of tools.writeup_numcheck_power on a toy repository: numbers that appear once in the named file are all caught."""
from __future__ import annotations

import subprocess

from tools import writeup_numcheck_power as P


def test_toy_document_every_mutation_is_caught(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "src.py").write_text("ALPHA = 0.37\nBETA = 12.5\nGAMMA = 0.91\nDELTA = 4.25\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    doc = tmp_path / "DOC.md"
    doc.write_text("# T\n\n## 1. A\n\nSources: `src.py`.\n\n| `ALPHA` 0.37 | `BETA` 12.5 | `GAMMA` 0.91 | `DELTA` 4.25 |\n")
    n, caught, missed = P.run(doc, 4, 0, root=tmp_path)
    assert n == 4 and caught == 4 and not missed
