"""Toy checks of eval.tdsim_score on hand-made rows."""
import numpy as np

from eval.tdsim_score import arm_stats, paired, split_rows


def rows(scale, n_scenes=12, per=3, noise=0.0):
    out = []
    rng = np.random.default_rng(0)
    for s in range(n_scenes):
        for g in range(per):
            vol = 10.0 * (g + 1)
            out.append({"scene": f"tdsim:s{903000 + s}", "gid": g + 1, "vol": vol, "est": vol * scale * (1 + noise * rng.normal()), "missed": False,
                        "container": "bowl" if s % 2 else "plate", "scene_n": 903000 + s})
    return out


def test_paired_delta_and_strict_missed():
    a, b = rows(1.10), rows(1.30)
    p = paired(a, b, B=200)
    assert p["n"] == 36 and abs(p["delta_median"][0] - (-20.0)) < 1e-6 and p["delta_median"][1] <= -20 + 1e-6 and p["delta_median"][2] >= -20 - 1e-6
    b[0]["missed"] = True
    assert paired(b, a, B=50)["delta_mean"][0] > 0                                   # a missed item counts 100 %


def test_stats_and_splits():
    r = rows(0.9)
    dish = [{"scene": f"tdsim:s{903000 + s}", "gt": 60.0, "est": 54.0} for s in range(12)]
    st = arm_stats(r, dish, B=200)
    assert abs(st["strict_median_ape"][0] - 10) < 1e-6 and abs(st["signed_bias_median"][0] + 10) < 1e-6 and abs(st["dish_median_ape"][0] - 10) < 1e-6
    sp = split_rows(r, 903006, (15.0, 25.0))
    assert len(sp["plate"]) == len(sp["bowl"]) == 18 and len(sp["sparse"]) == len(sp["crowded"]) == 18
    assert len(sp["small (GT vol tertile 1)"]) == 12 and len(sp["large (tertile 3)"]) == 12
