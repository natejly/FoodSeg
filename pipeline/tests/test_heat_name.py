import numpy as np

from eval import heat_name as N


def _sd(K, counts, n_inst):
    sd = N.SceneData()
    sd.names = [f"n{k}" for k in range(K)]
    sd.counts = list(counts)
    sd.items = {i + 1: {"vol": 10.0 * (i + 1), "idx": np.zeros(0, int), "name_own": "x", "own_name": None} for i in range(n_inst)}
    return sd


def _st(n, S, bg=None):
    return {"ids": list(range(1, n + 1)), "bg": np.zeros(n) if bg is None else np.asarray(bg, float), "share": np.asarray(S, float), "lnv": np.log(10.0 * np.arange(1, n + 1)),
            "lab": np.zeros((n, 3))}


def test_hungarian_respects_counts_over_argmax():
    # both instances prefer name 0, but each name has one slot: the weaker one goes to name 1
    S = np.array([[0.9, 0.1], [0.6, 0.5]])
    a, d = N.solve(_sd(2, [1, 1], 2), S, _st(2, S), {})
    assert a[1][0][0] == "n0" and a[2][0][0] == "n1" and d["extra"] == []


def test_extra_instance_joins_best_name_or_is_nonfood():
    S = np.array([[0.9, 0.0], [0.0, 0.9], [0.2, 0.7]])
    sd = _sd(2, [1, 1], 3)
    a, d = N.solve(sd, S, _st(3, S), {})
    assert len(d["extra"]) == 1 and a[3][0][0] == "n1" and a[1][0][0] == "n0" and a[2][0][0] == "n1"
    a, d = N.solve(sd, S, _st(3, S, bg=[0, 0, 0.9]), {"tau_bg": 0.5})
    assert a[3] is None and d["nonfood"] == [3]


def test_bimodal_instance_takes_two_names_only_when_name_unfilled():
    S = np.array([[0.6, 0.5, 0.0]])
    share = np.array([[0.5, 0.4, 0.1]])
    sd = _sd(3, [1, 1, 0], 1)
    a, d = N.solve(sd, S, _st(1, share) | {"share": share}, {"f_bi": 0.35})
    assert len(a[1]) == 2 and abs(sum(f for _, f in a[1]) - 1) < 1e-9 and d["bimodal"]
    a, d = N.solve(sd, S, _st(1, share) | {"share": share}, {})
    assert len(a[1]) == 1


def test_evaluate_name_totals_and_accuracy():
    sd = _sd(2, [1, 1], 2)
    sd.gt_names = {"n0": 10.0, "n1": 20.0}
    sd.gt = {1: {"name": "n0", "vol": 10.0, "item": 1, "missed": False}, 2: {"name": "n1", "vol": 20.0, "item": 2, "missed": False}}
    e = N.evaluate(sd, {1: [("n0", 1.0)], 2: [("n0", 1.0)]})
    assert e["names"]["n0"][1] == 30.0 and e["names"]["n1"][1] == 0.0
    assert e["acc"] == {1: True, 2: False} and e["item_ape_named"][2] == 100.0 and e["tot"][1] == 30.0
    e = N.evaluate(sd, {1: None, 2: [("n1", 1.0)]})
    assert e["tot"][1] == 20.0 and e["acc"][1] is False


def test_lab_of_grey_and_white():
    lab = N.rgb_to_lab(np.array([[255, 255, 255], [0, 0, 0]], np.uint8))
    assert abs(lab[0, 0] - 100) < 0.5 and abs(lab[1, 0]) < 0.5 and abs(lab[0, 1]) < 0.5
