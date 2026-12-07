"""The committed table of module dates equals the regenerated one (docs/writeup/tables/methods_module_dates.csv, tools.writeup_module_dates)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools import writeup_module_dates as M

ROOT = Path(__file__).resolve().parents[2]


def test_committed_table_equals_regenerated():
    if subprocess.run(["git", "cat-file", "-e", M.SEALED_COMMIT], cwd=ROOT, capture_output=True).returncode != 0:
        pytest.skip("the sealed commit is not in this clone")
    committed = ROOT / "docs/writeup/tables/methods_module_dates.csv"
    assert committed.exists()
    assert committed.read_text() == M.to_csv(M.rows(ROOT))


def test_every_module_exists_and_is_unchanged_since_the_seal():
    rs = M.rows(ROOT)
    assert len(rs) == len(M.MODULES) and all(r["date"] for r in rs)
    assert all(r["changed_after_seal"] == "no" for r in rs if r["path"].startswith("pipeline/foodscan/"))
