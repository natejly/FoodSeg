"""A vague prompt ("fruit", the SAM 3 prompt for kiwi) must not out-name a specific one ("sweet potato")
on the same mask, whichever prompt scores higher or comes first."""
import numpy as np

from foodscan.segment import _choose_name, prompt_origin, refine_frame


def demo():
    m = np.zeros((40, 40), bool); m[5:35, 5:35] = True
    for order in (("fruit", "sweet potato"), ("sweet potato", "fruit")):
        dets = [(10 + i, nm, 0.95 if nm == "fruit" else 0.9, m.copy()) for i, nm in enumerate(order)]
        out = refine_frame({1: (0.9, m.copy())}, dets)
        assert [r[2] for r in out.values()] == ["sweet potato"], (order, out.keys())
    for names in (["kiwi", "sweet potato"], ["sweet potato", "kiwi"]):
        o = prompt_origin(names)
        assert o == {"fruit": "kiwi", "sweet potato": "sweet potato"} or o == {"sweet potato": "sweet potato", "fruit": "kiwi"}, o
    assert _choose_name({"fruit": 900, "sweet potato": 400}) == "sweet potato"
    assert _choose_name({"fruit": 900, "sweet potato": 50}) == "fruit"
    assert _choose_name({"fruit": 900, "sweet potato": 150}) == "sweet potato"


if __name__ == "__main__":
    demo(); print("ok")
