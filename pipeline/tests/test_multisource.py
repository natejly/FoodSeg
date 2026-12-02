"""Z3 multi-source density levels (L1z / L1dz / L1zf): default L1 untouched, exact-head rule, parser (results/mass_model/ZEROSHOT_PREREG.md)."""
import pytest

from eval.fndds_cup_density import parse_portion
from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import multisource as ms
from _data_gate import needs_fndds  # noqa: E402


@pytest.fixture(autouse=True)
def _level():
    yield
    M.set_level("L1")


def test_default_level_unchanged():
    M.set_level("L1")
    assert M.ext_sources() == frozenset()
    d, src, _ = dt.default_table().lookup("apple", "pieces")
    assert "replaced proxy" not in src and "multi-source" not in src


@needs_fndds
def test_z3_replaces_proxy_and_keeps_provenance():
    M.set_level("L1z")
    d, src, _ = dt.default_table().lookup("apple", "pieces")
    assert "FNDDS Apple" in src and 0.3 < d < 0.8


def test_exact_head_rule_rejects_near_names():
    M.set_level("L1z")
    assert ms.external("cinnamon roll") is None          # FNDDS head differs (bun): never matched through a fuzzy path
    assert ms.external("food") is None


def test_portion_parser(monkeypatch):
    from eval import fndds_cup_density as F
    assert parse_portion("1 cup")[0] == pytest.approx(236.588)
    assert parse_portion("1 1/2 cup, diced") is None                 # as run: "ice" matched as a substring of "diced" (deviation, ZEROSHOT.md)
    monkeypatch.setattr(F, "WORDS", True)
    assert parse_portion("1 1/2 cup, diced")[0] == pytest.approx(1.5 * 236.588)
    assert parse_portion("1 cup, dry, yields") is None and parse_portion("1 can (12 fl oz)") is None and parse_portion("1 slice") is None
