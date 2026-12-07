"""tools.s3f_indep_score (the independent re-derivation of the s3dfit scoring event): the engine on toy data, a deliberate
defect for each of its parts (a mutant must be caught), and, where the committed files are present, the headline numbers
of the event against the committed ones.

`test_unit_*` use toy arrays; `test_mutant_*` break one part on purpose; `test_data_*` read the committed rows and outputs
(skipped when a file is not there)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import s3f_indep_score as T  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
S2 = REPO / "results" / "s3dfit" / "stage2"
META = [{"changes": 2, "distance": 0.0, "plan_order": 0}, {"changes": 1, "distance": 0.0, "plan_order": 1},
        {"changes": 1, "distance": 0.0, "plan_order": 2}, {"changes": 2, "distance": 0.0, "plan_order": 3}]


def test_unit_selftest():
    T.selftest()


def test_unit_weighted_median_equals_median_of_the_expanded_sample():
    rng = np.random.default_rng(3)
    x = rng.random(17)
    w = rng.integers(0, 5, size=(60, 17))
    w[w.sum(1) == 0, 0] = 1
    ref = np.array([np.median(np.repeat(x, w[b])) for b in range(60)])
    assert np.array_equal(T.wmedian(x, w), ref)


def test_unit_pick_rule_tolerance_constants_and_plan_order():
    k, within, thr = T.choose([5.0, 5.15, 5.4, 4.9], META)
    assert k == 1 and list(within) == [True, True, False, True] and abs(thr - 5.2) < 1e-12
    assert T.choose([5.0, 5.15, 5.4, 4.9], META, strict=True)[0] == 1
    assert T.choose([5.0, 5.31, 5.4, 4.9], META)[0] == 0            # outside the tolerance: the constants count is not reached
    assert T.choose([5.0, 5.15, 5.4, 4.9], META, tiebreak="changes_reverse_plan")[0] == 1
    assert T.choose([5.2, 5.0, 5.0, 5.1], META)[0] == 1             # equal constants and scores: the plan order decides


def test_unit_blend_floor_and_weight():
    a, b = np.array([100.0, 0.2]), np.array([400.0, 50.0])
    out = T.log_blend(a, b, 0.75)
    assert abs(out[0] - np.exp(0.75 * np.log(100.0) + 0.25 * np.log(400.0))) < 1e-9
    assert abs(out[1] - np.exp(0.25 * np.log(50.0))) < 1e-9          # 0.2 mL is floored at 1 mL


def test_unit_draws_and_clusters():
    d = T.draws(21, 50, T.SEED)
    assert d.shape == (50, 21) and np.array_equal(d, T.draws(21, 50, T.SEED))
    assert (T.counts_from_draws(d, 21).sum(1) == 21).all()
    cat = np.array(["b", "a", "b", "c"])
    idx, C = T.cluster_index(cat)
    assert C == 3 and list(idx) == [1, 0, 1, 2]                      # sorted category list
    assert T.cluster_index(cat, "scene")[1] == 4


def test_mutant_pick_rule_ignoring_the_constants_is_caught():
    scores = [5.0, 5.15, 5.4, 4.9]
    mutant = int(np.argmin(scores))
    assert mutant != T.choose(scores, META)[0]


def test_mutant_lower_median_is_caught():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    w = np.ones((1, 4), dtype=int)
    lower = x[(w.cumsum(1) > (w.sum(1) - 1) // 2).argmax(1)]          # a median that never averages the two middle values
    assert abs(T.wmedian(x, w)[0] - 2.5) < 1e-15 and lower[0] != 2.5


def test_mutant_swapped_blend_weight_is_caught():
    a, b = np.array([100.0]), np.array([400.0])
    assert abs(T.log_blend(a, b, 0.75)[0] - T.log_blend(b, a, 0.75)[0]) > 1.0


def test_mutant_wrong_interval_side_changes_the_label():
    n = 12
    rng = np.random.default_rng(5)
    cat = np.array(["c%d" % (i % 4) for i in range(n)])
    truth = np.linspace(20, 120, n)
    base = truth[:, None] * (1 + 0.05 * rng.standard_normal((n, 2)))
    gt = {"n": n, "cat": cat, "truth": truth, "vols": {"blend|w0.75": base, "plane|stock": base, "X": base * 1.6}, "kinds": {}, "scenes": list(range(n))}
    cands = {"candidates": [{"name": "X", "changes": 1, "distance": 0.0, "plan_order": 0}]}
    r = T.verdict_run(gt, None, cands, B=1000)
    assert r["label"] == "WORSE" and r["diff_to_c1_lo"] > 0
    gt["vols"]["X"] = base                                            # the other side: C1 is 50 % too large, the arm is the noisy truth
    gt["vols"]["blend|w0.75"] = base * 1.5
    r2 = T.verdict_run(gt, None, cands, B=1000)
    assert r2["excludes_zero_improving"] and not r2["excludes_zero_worse"] and r2["diff_to_c1_hi"] < 0


@pytest.mark.skipif(not (S2 / "fit_rows_run2.csv").exists() or not (S2 / "fit_verdict.json").exists(), reason="committed rows or outputs not there")
def test_data_headline_matches_the_committed_verdict():
    comb, d2, d1nt, cands, info = T.load_inputs()
    assert all(info["hash_ok"].values())
    gt = T.add_candidates(T.matrices(comb, "gt", "B"), cands)
    sam = T.add_candidates(T.matrices(comb, "sam", "B"), cands)
    T.recompute_c1(gt)
    T.recompute_c1(sam)
    r = T.verdict_run(gt, sam, cands, B=10000)
    cv = json.loads((S2 / "fit_verdict.json").read_text())["verdict"]
    assert r["label"] == cv["label"] == "NULL" and r["pick"] == cv["chosen_on_gt"]
    for mine, theirs in ((r["procedure_loco_score"], cv["score"]), (r["c1_score"], cv["c1_score"]), (r["diff_to_c1"], cv["diff"]),
                         (r["diff_to_c1_lo"], cv["diff_lo"]), (r["diff_to_c1_hi"], cv["diff_hi"]), (r["chain"]["diff_pick_minus_c1"], cv["chain_diff"])):
        assert abs(mine - theirs) <= 1e-9 * max(1.0, abs(theirs))
