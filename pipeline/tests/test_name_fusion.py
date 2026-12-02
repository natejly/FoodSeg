"""E1b rule F1 as shared production code (foodscan.name_fusion) and its exact reproduction of the offline e1b fusion."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from foodscan.name_fusion import USER, VLM_KEPT, cset, lookup_name  # noqa: E402
from _data_gate import needs_e2e_gt, needs_fndds  # noqa: E402


@needs_fndds
def test_generic_and_unresolvable_keep_vlm_name():
    for u in ("vegetable", "fruit", "food", "zzz unknown", "don't know"):
        assert lookup_name("broccoli", u) == ("broccoli", VLM_KEPT)


@needs_fndds
def test_specific_or_conflicting_user_name_wins():
    assert lookup_name("salmon", "steak") == ("steak", USER)                 # specific conflict
    assert lookup_name("rice", "kiwi") == ("kiwi", USER)
    assert lookup_name("food", "steak") == ("steak", USER)                   # unnamed VLM item
    assert lookup_name("chicken breast", "chicken") == ("chicken", USER)     # F1 has no hypernym test (that is F2, not adopted)


def test_empty_user_name_is_generic():
    assert cset("") == frozenset() and lookup_name("broccoli", "") == ("broccoli", VLM_KEPT)


@needs_e2e_gt
def test_e1b_f1_is_the_shared_rule():
    """e1b.fuse('F1') must equal the shared function on every (VLM name, typed name) pair the simulator can produce."""
    from eval.user_hints import e1, e1b
    dev, held = e1b.split()
    vs = {r["name_v"] for r in dev + held} | {"food"}
    us = set(e1.NAMES) | {n for names in e1.NAMES.values() for n in names}
    us |= {"vegetable", "fruit", "zzz unknown", "steak", "chicken"}
    for v in sorted(vs):
        for u in sorted(us):
            assert e1b.fuse("F1", v, u) == (lookup_name(v, u)[0], None)
