import numpy as np

from eval.real_defaults_stats import paired_stats


def test_paired_stats():
    ref = np.array([10.0, -10, 10, -10, 10, -10, 10, -10])
    e = ref * 0.5                               # every item halves its error: -5 pp APE each
    r = paired_stats(e, ref)
    assert r["n"] == 8 and r["med_ape"] == 5 and r["frac_u5"] == 0
    assert r["d_med_ape"] == -5 and r["d_med_hi"] < 0 and r["better2"] == 8 and r["worse2"] == 0
    assert abs(r["d_mean_signed"]) < 1e-9
    assert "d_med_ape" not in paired_stats(e, None)
