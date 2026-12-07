"""Fallback logic with mocks (no GPU, no VLM): empty VLM answer -> retry, SAM 3 miss / volume <= 0 -> relaxed retry, flags.

    python tests/test_robust_fallback.py        (or pytest; needs the `thesis` env: run_meal imports open3d)
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np                                    # noqa: E402

from foodscan import naming, run_meal as rm           # noqa: E402

FR = [np.zeros((4, 4, 3), np.uint8)] * 3
ITEM = {"name": "apple", "ingredients": [], "container": "table"}


def test_empty_vlm_answer_is_retried(monkeypatch=None):
    calls = []

    def fake(frames, backend, model, prompt="base", **kw):
        calls.append((prompt, len(frames)))
        return [] if len(calls) < 3 else [ITEM]        # empty on 'specific' and on the first '_empty' (3 views)

    old, naming.name_foods = naming.name_foods, fake
    try:
        assert naming.name_scan(FR) == [ITEM]
        assert calls == [("specific", 3), ("_empty", 3), ("_empty", 1)]    # then the overhead view alone
        assert "no plate or bowl" in naming.PROMPTS["_empty"] and naming.PROMPTS["_empty"].endswith(naming.PROMPT_SPECIFIC)
        calls.clear()
        naming.name_foods = lambda *a, **k: calls.append(1) or []
        assert naming.name_scan(FR) == [] and len(calls) == 5              # still empty after both hints: [] (caller prompts "food"), no raise
        naming.name_foods = lambda *a, **k: (_ for _ in ()).throw(ValueError("runaway json"))
        assert naming.name_scan(FR) == []                                  # unparseable VLM output is an empty answer, no raise
    finally:
        naming.name_foods = old


def test_prompt_does_not_assume_a_plate():
    p = naming.PROMPT_SPECIFIC
    assert "on the plate or in the bowl" not in p and "any surface" in p   # no plate assumed; the empty-answer retries carry the "there is food" nudge
    assert "never return an empty list" in naming.EMPTY_HINT2


def item(vol, fp=10.0, h=20.0):
    return {"name": "x", "volume_envelope_ml": vol, "footprint_cm2": fp, "height_mm": h}


def res(*items, names=("apple",)):
    return {"items": list(items), "prompt_names": list(names), "status": rm.sam_miss({"items": list(items)}) or "ok"}


def test_sam_miss_rules():
    assert rm.sam_miss({"items": []}) == "no food"
    assert rm.sam_miss({"items": [item(-3.0)]}) == "no usable volume"             # volume <= 0
    assert rm.sam_miss({"items": [item(0.7, 4.7, 53.0)]}) == "no usable volume"   # Apple_2: 0.7 mL in a 25 mL box
    assert rm.sam_miss({"items": [item(-3.0), item(80.0)]}) is None               # one good item is enough
    assert rm.sam_miss({"items": [item(100.0)]}) is None


def test_sam_miss_retries_with_relaxed_thresholds_and_same_names():
    seen = []
    seq = iter([res(), res(item(100.0))])

    def fake(scan_dir, *a, **kw):
        seen.append(kw)
        return next(seq)

    old, rm._run = rm._run, fake
    try:
        r = rm.run(Path("s"), segment=True, vlm_names=True)
        assert len(seen) == 2 and not seen[0].get("relax_sam") and seen[1]["relax_sam"] is True
        assert seen[1]["names"] == ["apple"] and seen[1]["vlm_names"] is False       # VLM not asked twice
        assert r["items"] and r["first_pass_status"] == "no food"
        seen.clear()
        seq = iter([res(item(100.0))])
        rm.run(Path("s"), segment=True)
        assert len(seen) == 1                                                        # good first pass: no retry
        seen.clear()
        seq = iter([res(item(-2.0)), res(item(-1.0))])
        r = rm.run(Path("s"), segment=True)
        assert len(seen) == 2 and r["status"] == "no usable volume" and r["relaxed_status"] == "no usable volume"
        seen.clear()
        seq = iter([res()])
        rm.run(Path("s"), segment=False)
        assert len(seen) == 1                                                        # no SAM -> nothing to relax
    finally:
        rm._run = old


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
