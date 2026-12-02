"""Skip gates for tests that need data which is gitignored or too large to commit.

A gate skips only while the named path is really absent, with a reason that names it; on a machine that has the data the tests run
unchanged. Use `@needs_fndds` / `@needs_e2e_gt` on a test (or `pytestmark = needs_fndds` for a whole module), and
`require_or_skip_module(path)` before module-level code that reads the data at import time.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FNDDS_CSV = ROOT / "data" / "fndds" / "fndds_2019_2020_per100g.csv"
E2E_GT = ROOT / "results" / "metafood3d" / "e2e" / "gt"


def _gate(path: Path):
    rel = path.relative_to(ROOT)
    return pytest.mark.skipif(not path.exists(), reason=f"needs {rel}, not in this clone")


needs_fndds = _gate(FNDDS_CSV)
needs_e2e_gt = _gate(E2E_GT)


def require_or_skip_module(path: Path):
    """Call at module level before code that reads `path` while the module is imported (otherwise collection errors)."""
    if not path.exists():
        pytest.skip(f"needs {path.relative_to(ROOT)}, not in this clone", allow_module_level=True)
