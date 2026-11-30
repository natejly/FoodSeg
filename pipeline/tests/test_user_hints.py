"""E1 user-hint study: simulator determinism, budget accounting, H0 reproducing the stored pipeline numbers (MASS_BUDGET.md)."""
import csv
import itertools

import numpy as np

from eval.user_hints import e1

RECS = e1.load()
ROWS = {r["key"]: r for r in csv.DictReader(open(e1.MB / "rows_after.csv"))}


def test_simulator_deterministic():
    r = RECS[5]
    a, b = e1.answers(r, 2, 1.0), e1.answers(r, 2, 1.0)
    assert a == b
    assert e1.arm_outcomes(r, 2, 1.0)["P-unc-B2"] == e1.arm_outcomes(r, 2, 1.0)["P-unc-B2"]
    draws = {e1.draw_name(r, s, 1.0) for s in range(40)}
    assert len(draws) > 1                                            # seeds differ
    kinds = [e1.draw_name(x, s, 1.0)[0] for x in RECS[:60] for s in range(5)]
    assert 0.3 < kinds.count("exact") / len(kinds) < 0.5             # MED exact rate 0.40
    assert all(e1.draw_portion(x, 0, 1.0) is None or e1.draw_portion(x, 0, 1.0) in e1.PORT_GRID for x in RECS[:20])


def test_budget_accounting():
    for r in RECS[:40]:
        for seed in range(3):
            o = e1.arm_outcomes(r, seed, 1.0)
            assert o["H0"]["n"] == 0 and o["P-all"]["n"] == 3
            for b in (1, 2, 3):
                assert o[f"P-rand-B{b}"]["n"] == b                   # random asks exactly the budget
                assert o[f"P-unc-B{b}"]["n"] <= b                    # ask-when-uncertain never exceeds it (may stop early)
                assert o[f"P-hind-B{b}"]["n"] <= b
                assert o[f"P-hind-B{b}"]["kcal"] <= o["H0"]["kcal"] + 1e-9   # hindsight includes the empty set
            assert o["P-hind-B3"]["kcal"] <= o["P-hind-B2"]["kcal"] + 1e-9 <= o["P-hind-B1"]["kcal"] + 1e-9
    # outcome depends only on the set asked, not the order (the policies rely on it)
    r = RECS[7]
    ans = e1.answers(r, 0, 1.0)
    for perm in itertools.permutations(e1.QS):
        st = e1.new_state(r)
        for q in perm:
            e1.ask(r, st, q, ans)
        assert e1.outcome(r, frozenset(perm), ans)["name"] == st["name"]


def test_h0_reproduces_stored_pipeline():
    assert len(RECS) == 290
    for r in RECS:                                                   # H0 mass == mass_budget's stored recomputation, per object
        m = e1.mass_for(r["name_v"], r["carved"], r["fp"], r["hh"])["mass_g"]
        assert abs(m - float(ROWS[r["key"]]["m_pipe_p"])) < 1e-6 * max(m, 1)
    allr = e1.h0_check(RECS)
    assert abs(allr["mass"] - 19.9) < 0.05 and abs(allr["kcal"] - 29.7) < 0.05 and allr["n_kcal"] == 284   # MASS_BUDGET.md "after"
    sens = set(e1.split_keys(e1.UH / "e1_sensitivity_keys_massbudget147.txt"))
    c = e1.h0_check([r for r in RECS if r["key"] in sens])
    assert abs(c["mass"] - 21.5) < 0.05 and abs(c["kcal"] - 29.3) < 0.05                                  # MASS_BUDGET.md s.6 held-out
    before = [r for r in csv.DictReader(open(e1.MB / "rows_before.csv")) if r["bowl"] == "0"]            # HEAD-table numbers quoted as 21.1 / 31.9
    ape = [100 * abs(float(r["m_pipe_p"]) / float(r["w"]) - 1) for r in before]
    assert abs(np.median(ape) - 21.1) < 0.05
    held = set(e1.split_keys(e1.UH / "e1_heldout_keys.txt"))
    assert len(held) == 151 and len([r for r in RECS if r["key"] in held]) == 151


if __name__ == "__main__":
    test_simulator_deterministic(); test_budget_accounting(); test_h0_reproduces_stored_pipeline(); print("ok")
