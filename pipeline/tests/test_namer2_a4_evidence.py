"""eval.namer2_a4_evidence (docs/NAMER2.md amendment A4): the evidence tool can FAIL.  With the real shim its parts pass; with a stand-in shim that is only the plain left-to-right sum they are reported as FAIL
(random lists against the builtin of a real CPython 3.12, the new names against the cluster job's report).  Needs the local CPython 3.12 (uv) and, for the names, the files of the track under
/home/nate/data/foodseg_main/namer2/caches (skipped when absent)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from eval import namer2_a4_evidence as E
from eval import namer2_price as P
from eval import namer2_sum312 as S3

PY312 = Path("/home/nate/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12")
CACHES = Path("/home/nate/data/foodseg_main/namer2/caches")


@pytest.fixture(autouse=True)
def _clean_shim_state():
    yield
    from foodscan import kcal_fallback as KF
    P._STATE.clear()
    KF.reset()
    P.install_sum_shim(KF)                                                       # whatever a test patched, the real shim is back (a no-op from 3.12 on)


def _plain(iterable, /, start=0):
    return S3.plain_sum(iterable) if start == 0 else S3.plain_sum([start, *iterable])


@pytest.mark.skipif(not PY312.exists(), reason="the local CPython 3.12 (uv) is not installed")
def test_random_lists_part_passes_with_the_shim_and_fails_with_a_plain_sum(monkeypatch):
    ok = E.random_part(PY312, 600, 11)
    assert ok["status"] == "PASS" and ok["shim_here_differs_from_builtin_312"] == 0 and ok["shim_in_312_differs_from_builtin_312"] == 0 and ok["same_lists_in_both_interpreters"]
    assert ok["plain_sum_differs_from_builtin_312"] > 0 and ok["lists"] == 600 and ok["length_max"] <= 50
    with monkeypatch.context() as m:
        m.setattr(S3, "sum312", _plain)                                          # a shim that does not compensate
        bad = E.random_part(PY312, 600, 11)
    assert bad["status"] == "FAIL" and bad["shim_here_differs_from_builtin_312"] > 0 and bad["examples_of_difference"]
    assert bad["shim_in_312_differs_from_builtin_312"] == 0                      # the 3.12 process runs the module file itself, which the stand-in does not touch


@pytest.mark.skipif(not (CACHES / "kcal_cache_all.json").exists() or not (CACHES / "kcal_cache_new.report.json").exists(), reason="the merged cache and the cluster job's report are not in the namer2 caches directory")
def test_names_part_passes_with_the_shim_and_fails_with_a_plain_sum(monkeypatch):
    args = (CACHES / "kcal_cache_all.json", CACHES / "kcal_cache_new.report.json", CACHES / "kcal_cache_new.json", CACHES / "kcal_cache_all.pre_kfb.json")
    ok = E.names32(*args)
    assert ok["status"] == "PASS" and ok["names"] == 32 and ok["bit_equal"] == 32 and ok["same_kind"] == 32 and ok["same_rounds"] == 32 and not ok["missing_from_cache"]
    if sys.version_info < (3, 12):          # below 3.12 only: from 3.12 on the builtin sum is already the reference and no shim is installed
        assert any(x["name"] == "macaron" for x in ok["without_shim_differs"]) and ok["without_shim_same_kind"] < 32       # without the shim macaron changes kind
        with monkeypatch.context() as m:
            m.setattr(S3, "sum312", _plain)
            bad = E.names32(*args)
        assert bad["status"] == "FAIL" and "macaron" in bad["failing_names"] and bad["bit_equal"] < 32
