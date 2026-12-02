"""Generic-'food' naming + contiguous-fragment merge (no GPU / VLM): segment.name_generic and labels.merge_contiguous.

    python tests/test_label_merge.py        (or pytest)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np                                    # noqa: E402

from foodscan import segment as S                     # noqa: E402
from foodscan.labels import merge_contiguous          # noqa: E402
from _data_gate import needs_fndds  # noqa: E402


def blob(x0, n=10, y0=0.0):
    """n x n x n grid of points at 2 mm spacing, corner at (x0, y0, 0) metres."""
    g = np.arange(n) * 0.002
    return np.stack(np.meshgrid(g + x0, g + y0, g, indexing="ij"), -1).reshape(-1, 3)


def test_generic_food_takes_the_vlm_name_only_with_sam_support():
    meta = lambda: {1: {"name": "food", "name_px": {"food": 900, "apple": 60}}, 2: {"name": "apple", "name_px": {"apple": 5}},
                    3: {"name": "food", "name_px": {"food": 100, "apple": 1}}, 4: {"name": "food"}}
    m = meta()
    S.name_generic(m, ["apple"])                       # one VLM food: takes it where its prompt covers >= NAME_EVIDENCE of the instance
    assert [m[i]["name"] for i in (1, 2, 3, 4)] == ["apple", "apple", "food", "food"] and m[1]["name_source"] == "vlm_single"
    assert m[3]["name_candidates"] == ["apple"] and m[4]["name_candidates"] == ["apple"] and "name_candidates" not in m[1]
    m = meta()
    m[1]["name_px"] = {"food": 900, "rice": 60, "egg": 3}
    S.name_generic(m, ["rice", "egg"])                 # several: the prompt with pixel agreement, else it stays generic
    assert m[1]["name"] == "rice" and m[3]["name"] == "food" and m[2]["name"] == "apple"
    m = meta()
    S.name_generic(m, [])                              # VLM empty -> nothing to give
    assert m[1]["name"] == "food"


def test_relative_names_broad_prompt_does_not_win_everywhere():
    # real demo scan 2: the "kiwi" prompt fires on both objects (6.0 M / 3.3 M px), "sweet potato" mostly on the potato (1.7 M / 0.12 M)
    m = {1: {"name": "kiwi", "name_px": {"kiwi": 6046691, "sweet potato": 1714074, "food": 60145}},
         2: {"name": "kiwi", "name_px": {"kiwi": 3279198, "sweet potato": 122327, "food": 327310}},
         3: {"name": "carrot", "name_px": {"carrot": 500, "kiwi": 40}}}      # a stray 7 % co-fire: no rival, unchanged
    S.relative_names(m)
    assert [m[i]["name"] for i in (1, 2, 3)] == ["sweet potato", "kiwi", "carrot"] and m[1]["name_source"] == "relative"


def test_contiguous_fragments_merge_and_separate_pieces_stay():
    # label 1: big carrot, 2: same-name fragment wrapped against it, 3: same name 5 cm away (a separate strip),
    # 4: generic touching the named 5 (-> takes its name), 6: generic touching nothing, 7: other name touching 1 (never merged)
    P = [blob(0), blob(0.020, n=4), blob(0.10), blob(0.20), blob(0.2205), blob(0.40), blob(0.0, y0=0.0205)]
    pts = np.concatenate(P)
    lab = np.concatenate([np.full(len(p), l) for p, l in zip(P, (1, 2, 3, 5, 4, 6, 7))]).astype(np.int32)
    names = {1: "carrot", 2: "carrot", 3: "carrot", 4: "food", 5: "bacon", 6: "food", 7: "egg"}
    out, nm, remap = merge_contiguous(pts, lab, names)
    assert remap == {2: 1, 4: 5} and set(np.unique(out)) == {1, 3, 5, 6, 7}, (remap, np.unique(out))
    assert nm == {1: "carrot", 3: "carrot", 5: "bacon", 6: "food", 7: "egg"}
    out, nm, remap = merge_contiguous(pts, lab, names, contact=0.99)       # two touching same-name ITEMS (face contact 0.2) stay apart
    assert 2 not in remap and 5 not in remap and remap == {4: 5}, remap
    out, nm, remap = merge_contiguous(pts, lab, names)
    assert (out[lab == 4] == 5).all() and (out[lab == 2] == 1).all() and (out[lab == 3] == 3).all()


def test_two_touching_same_name_items_are_not_fragments():
    P = [blob(0), blob(0.020)]                         # side by side, face contact 0.2 of the smaller: two items (real kiwi/kiwi-like pair)
    pts = np.concatenate(P)
    lab = np.concatenate([np.full(len(p), l) for p, l in zip(P, (1, 2))]).astype(np.int32)
    assert merge_contiguous(pts, lab, {1: "bacon", 2: "bacon"})[2] == {}


def test_generic_between_two_names_joins_only_one():
    P = [blob(0), blob(0.020), blob(0.040)]            # 1 'rice' | 2 'food' | 3 'egg', each touching the next
    pts = np.concatenate(P)
    lab = np.concatenate([np.full(len(p), l) for p, l in zip(P, (1, 2, 3))]).astype(np.int32)
    out, nm, remap = merge_contiguous(pts, lab, {1: "rice", 2: "food", 3: "egg"})
    assert len(remap) == 1 and sorted(nm.values()) == ["egg", "rice"] and len(np.unique(out)) == 2


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)


@needs_fndds
def test_generic_nutrition_fallback_is_flagged():
    from foodscan.nutrition import generic_per100g
    g = generic_per100g()
    assert g["source"] == "generic_fallback" and 20 < g["kcal"] < 400 and g["protein_g"] >= 0
