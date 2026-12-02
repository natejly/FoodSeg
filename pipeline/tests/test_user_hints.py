"""E1 user-hint study: simulator determinism, budget accounting, H0 reproducing the stored pipeline numbers (MASS_BUDGET.md)."""
import csv
import itertools

import numpy as np

from _data_gate import E2E_GT, require_or_skip_module
from eval.user_hints import e1

require_or_skip_module(E2E_GT)   # RECS below reads results/metafood3d/e2e/gt at import time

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
    from foodscan import matching
    matching.set_level("L0")                                          # the stored numbers are L0; a run_meal in an earlier test leaves the process at SETTINGS["matching"]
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


# ---------------------------------------------------------------- E1b (fusion + selection), see results/user_hints/E1B_PLAN.md
def _e1b_dev():
    from eval.user_hints import e1b
    dev, held = e1b.split()
    return e1b, e1b.add_signals(dev), e1b.add_signals(held)


def test_e1b_split_and_simulator_frozen():
    e1b, dev, held = _e1b_dev()
    assert len(dev) == 139 and len(held) == 151 and not {r["key"] for r in dev} & {r["key"] for r in held}
    assert not {r["cat"] for r in dev} & {r["cat"] for r in held}
    r = dev[4]
    a = e1b.answers(r, 1, 1.0)
    base = e1.answers(r, 1, 1.0)
    assert all(a[k] == base[k] for k in base) and a == e1b.answers(r, 1, 1.0)     # E1 draws untouched, new channel deterministic
    for x in dev[:30]:
        rk = e1b.ranked(x["name_v"])
        f = e1.fndds_per100g(x["name_v"]) if e1b.eff(x["name_v"]) != "food" else None
        assert (rk[0][1]["code"] if rk else None) == (f["food_code"] if f else None)   # top-k list starts at the pipeline's FNDDS match


def test_e1b_fusion_rules():
    e1b, _, _ = _e1b_dev()
    F = e1b.fuse
    assert F("F0", "broccoli", "vegetable") == ("vegetable", None)                 # E1 override
    for f in ("F1", "F2", "F3"):
        assert F(f, "broccoli", "vegetable") == ("broccoli", None)                  # generic answer is evidence, not an override
        assert F(f, "cucumber", "fruit") == ("cucumber", None)
    assert F("F1", "chicken breast", "chicken")[0] == "chicken"                     # F1 has no hypernym test
    for f in ("F2", "F3"):
        assert F(f, "chicken breast", "chicken") == ("chicken breast", None)        # less specific term keeps the VLM name
        assert F(f, "chicken", "chicken breast")[0] == "chicken breast"             # more specific user term wins
    assert F("F2", "salmon", "steak") == ("steak", None)                            # specific conflict: user wins
    assert F("F3", "salmon", "steak") == ("steak", "salmon")                        # ... or hedges in F3
    assert F("F3", "food", "steak") == ("steak", None)                              # unnamed VLM item: any resolvable answer wins


def test_e1b_dont_know_and_budgets():
    e1b, dev, held = _e1b_dev()
    e1b.fit_pwrong(dev, held)
    for r in dev[:25]:
        for seed in range(2):
            ans = e1b.answers(r, seed, 1.0)
            ans["name"] = ("omit", None); ans["topk"] = None; ans["portion"] = None; ans["confirm_dk"] = True
            h0 = e1b.outcome(r, frozenset(), ans, "F0")
            for f in e1b.FUSIONS:                                                   # "don't know" everywhere leaves H0 unchanged
                assert e1b.outcome(r, frozenset(e1b.QS), ans, f)["kcal"] == h0["kcal"]
            o = e1b.arm_outcomes(r, seed, 1.0)
            for f in e1b.FUSIONS:
                for b in (1, 2, 3):
                    assert o[f"RAND-B{b}|{f}"]["n"] == b
                    for p in e1b.POLICIES:
                        assert o[f"{p}-B{b}|{f}"]["n"] <= b
                    assert o[f"HIND-B{b}|{f}"]["kcal"] <= o["H0"]["kcal"] + 1e-9
                assert o[f"HIND-B3|{f}"]["kcal"] <= o[f"HIND-B2|{f}"]["kcal"] + 1e-9 <= o[f"HIND-B1|{f}"]["kcal"] + 1e-9


def test_e1b_learned_pwrong_is_out_of_fold_and_pick_rule():
    e1b, dev, held = _e1b_dev()
    e1b.fit_pwrong(dev, held)
    assert all(0 <= r["p_learn"] <= 1 for r in dev + held)
    res = {p: {"key": np.array(["a", "b"] * 5, object), "H0": {"kcal": np.full(10, 30.0)}} for p in ("MED", "HIGH")}
    for f in e1b.FUSIONS:
        for p in e1b.POLICIES:
            for prof in ("MED", "HIGH"):
                res[prof][f"{p}-B1|{f}"] = {"kcal": np.full(10, 25.0), "n": np.full(10, 1.0)}
    res["MED"]["S2-B1|F1"] = {"kcal": np.full(10, 20.0), "n": np.full(10, 1.0)}
    res["MED"]["S3-B1|F2"] = {"kcal": np.full(10, 19.9), "n": np.full(10, 0.5)}      # within the tie band, fewer questions -> wins
    res["HIGH"]["S0-B1|F3"] = {"kcal": np.full(10, 40.0), "n": np.full(10, 1.0)}     # HIGH guard excludes it
    res["MED"]["S0-B1|F3"] = {"kcal": np.full(10, 5.0), "n": np.full(10, 1.0)}
    pk = e1b.pick(res)
    assert (pk["policy"], pk["fusion"]) == ("S3", "F2") and ("S0", "F3", 10.0) in pk["excluded"]


if __name__ == "__main__":
    test_simulator_deterministic(); test_budget_accounting(); test_h0_reproduces_stored_pipeline(); test_e1b_split_and_simulator_frozen(); test_e1b_fusion_rules(); test_e1b_dont_know_and_budgets(); test_e1b_learned_pwrong_is_out_of_fold_and_pick_rule(); print("ok")
