"""Tests of pipeline/eval/par_blindscore.py (the blind second scorer).

Every expected number below was worked out by hand from docs/CONFIRM_PREREG.md
and the small synthetic tables defined here; none comes from the official
scorer or from any published result.  The module under test is loaded by file
path, so these tests depend on nothing else in the repository.

The synthetic list "HAND" (6 plate scenes, 12 scored GT items, every item has
V_g = 100 mL and true kcal 100):

  scene  gids   notes
  s1     1 2 3  three items
  s2     1      a scene with a SINGLE item (BASE misses it)
  s3     1 2    FROZEN1 crashes here (crash row: both items missed)
  s4     1 2
  s5     1 2    mass_suspect scene (out of the kcal population, in S7)
  s6     1 2    kcal_ok = 0 (out of both kcal populations)

BASE   V_hat: s1 110 80 130 | s2 missed | s3 100 150 | s4 90 90 | s5 120 missed | s6 100 140
FROZEN V_hat: s1 105 95 115 | s2 120    | s3 crash   | s4 100 110 | s5 100 130 | s6 100 120
CAP = BASE except that the row (s6, 2) is ABSENT from the item file (arm with a missing item).
"""
import importlib.util
import json
import math
import os
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

_P = pathlib.Path(__file__).resolve().parents[1] / "eval" / "par_blindscore.py"
_spec = importlib.util.spec_from_file_location("par_blindscore", _P)
pb = importlib.util.module_from_spec(_spec)
sys.modules["par_blindscore"] = pb
_spec.loader.exec_module(pb)

ITEM_COLS = ["arm", "scene", "gid", "true_name", "V_g", "convexity", "convex", "family", "family_fresh",
             "mesh_in_old_pool", "recipe", "variant", "found", "row_item", "V_hat", "ape", "signed", "pred_name",
             "exact", "price", "true_kcal", "pred_kcal", "k_ape", "mass_suspect", "volume_source"]
SCENE_COLS = ["arm", "scene", "status", "failure_reason", "n_items", "extras", "absorbed", "tot_v_ape", "tot_v_sgn",
              "tot_k_ape", "tot_k_sgn", "kcal_ok", "any_mass_suspect", "kcal_pop", "missed_share", "runtime_s",
              "n_scored", "recipe", "hm_strict_diff_items"]

# (scene, gid) -> (true name, convexity, family)
TRUTH = {
    ("s1", 1): ("apple", 0.95, "apple"), ("s1", 2): ("pear", 0.70, "pear"), ("s1", 3): ("ice-cream", 0.90, "icecream"),
    ("s2", 1): ("cookie", 0.84, "cookie"),
    ("s3", 1): ("rice", 0.8411, "rice"), ("s3", 2): ("peas", 0.50, "peas"),
    ("s4", 1): ("bread", 0.99, "bread"), ("s4", 2): ("grapes", 0.60, "grapes"),
    ("s5", 1): ("tomato", 0.88, "tomato"), ("s5", 2): ("egg", 0.97, "egg"),
    ("s6", 1): ("kiwi", 0.30, "kiwi"), ("s6", 2): ("glass", 0.90, "glass"),
}
SCENES = ["s1", "s2", "s3", "s4", "s5", "s6"]
RECIPE = {"s1": "v1", "s2": "v1", "s3": "v1", "s4": "v2", "s5": "v2", "s6": "v2"}
KCAL_OK = {"s1": 1, "s2": 1, "s3": 1, "s4": 1, "s5": 1, "s6": 0}
SUSPECT = {"s1": 0, "s2": 0, "s3": 0, "s4": 0, "s5": 1, "s6": 0}
VG = 100.0

# arm -> {(scene, gid): None (missed) | (V_hat, predicted name, exact, price)}
BASE = {
    ("s1", 1): (110, "Apple", 1, 1), ("s1", 2): (80, "pears", 1, 1), ("s1", 3): (130, "ice cream", 1, 1),
    ("s2", 1): None,
    ("s3", 1): (100, "rice", 1, 1), ("s3", 2): (150, "pea", 1, 1),
    ("s4", 1): (90, "toast", 0, 1), ("s4", 2): (90, "grape", 1, 1),
    ("s5", 1): (120, "tomatoes", 0, 1), ("s5", 2): None,
    ("s6", 1): (100, "kiwi", 1, 1), ("s6", 2): (140, "glasses", 0, 0),
}
FROZEN = {
    ("s1", 1): (105, "apple", 1, 1), ("s1", 2): (95, "pear", 1, 1), ("s1", 3): (115, "ice cream", 1, 1),
    ("s2", 1): (120, "cookies", 1, 1),
    ("s3", 1): None, ("s3", 2): None,
    ("s4", 1): (100, "bread", 1, 1), ("s4", 2): (110, "grapes", 1, 1),
    ("s5", 1): (100, "tomato", 1, 1), ("s5", 2): (130, "egg", 1, 1),
    ("s6", 1): (100, "kiwi", 1, 1), ("s6", 2): (120, "glass", 1, 1),
}
CAP = {k: v for k, v in BASE.items() if k != ("s6", 2)}
# extras (count, volume) per scene and arm; None = crash cell
EXTRAS_BASE = {"s1": (0, 0), "s2": (1, 70), "s3": (0, 0), "s4": (2, 40), "s5": (0, 0), "s6": (1, 10)}
EXTRAS_FROZEN = {"s1": (0, 0), "s2": (0, 0), "s3": None, "s4": (0, 0), "s5": (1, 10), "s6": (0, 0)}
EXTRAS_CAP = dict(EXTRAS_BASE)
RUNTIME = {"BASE": 100.0, "FROZEN1": 200.0, "CAP": 100.0}


def _items_of(scene, cells):
    return [(g, cells.get((scene, g), "absent")) for g in sorted({g for (s, g) in TRUTH if s == scene})]


def make_arm_rows(arm, cells, extras, variant="iphone_v2", item_extra=None, runtime0=None):
    """Item rows and scene rows of one arm, derived columns consistent with the primitives."""
    irows, srows = [], []
    for scene in SCENES:
        crash = extras[scene] is None
        found_n, vh_sum, pk_sum = 0, 0.0, 0.0
        n_scored = 0
        for gid, pred in _items_of(scene, cells):
            n_scored += 1
            tn, conv, fam = TRUTH[(scene, gid)]
            if pred == "absent":
                continue                                    # no row at all for this item
            row = dict(arm=arm, scene=scene, gid=gid, true_name=tn, V_g=VG, convexity=conv,
                       convex=str(conv >= 0.8411), family=fam, family_fresh="", mesh_in_old_pool="",
                       recipe=RECIPE[scene], variant=variant, true_kcal=100.0, mass_suspect=SUSPECT[scene],
                       volume_source="")
            if pred is None:
                row.update(found=0, row_item="", V_hat="", ape=100.0, signed=-100.0, pred_name="", exact=0, price=0,
                           pred_kcal="", k_ape=100.0)
            else:
                vh, pn, ex, pr = pred
                found_n += 1
                vh_sum += vh
                pk_sum += vh
                row.update(found=1, row_item=str(found_n), V_hat=float(vh), ape=100.0 * abs(vh / VG - 1.0),
                           signed=100.0 * (vh / VG - 1.0), pred_name=pn, exact=ex, price=pr, pred_kcal=float(vh),
                           k_ape=100.0 * abs(vh / 100.0 - 1.0))
            if item_extra:
                row.update(item_extra.get((scene, gid), {}))
            irows.append(row)
        sum_vg = VG * n_scored
        if crash:
            srows.append(dict(arm=arm, scene=scene, status="pipeline_failure", failure_reason="timeout", n_items=0,
                              extras=0, absorbed=0, tot_v_ape=100.0, tot_v_sgn=-100.0,
                              tot_k_ape=100.0 if KCAL_OK[scene] else "", tot_k_sgn=-100.0 if KCAL_OK[scene] else "",
                              kcal_ok=KCAL_OK[scene], any_mass_suspect=SUSPECT[scene],
                              kcal_pop=int(KCAL_OK[scene] and not SUSPECT[scene]), missed_share=1.0, runtime_s=999.0,
                              n_scored=n_scored, recipe=RECIPE[scene], hm_strict_diff_items=0))
            continue
        ne, ev = extras[scene]
        tv = 100.0 * ((vh_sum + ev) / sum_vg - 1.0)
        tk = 100.0 * ((pk_sum + ev) / (100.0 * n_scored) - 1.0)
        ok = KCAL_OK[scene]
        srows.append(dict(arm=arm, scene=scene, status="ok", failure_reason="", n_items=found_n + ne, extras=ne,
                          absorbed=0, tot_v_ape=abs(tv), tot_v_sgn=tv, tot_k_ape=abs(tk) if ok else "",
                          tot_k_sgn=tk if ok else "", kcal_ok=ok, any_mass_suspect=SUSPECT[scene],
                          kcal_pop=int(ok and not SUSPECT[scene]), missed_share=(n_scored - found_n) / n_scored,
                          runtime_s=(runtime0 if runtime0 is not None else RUNTIME.get(arm, 100.0)) + 10.0 * SCENES.index(scene),
                          n_scored=n_scored, recipe=RECIPE[scene], hm_strict_diff_items=0))
    return irows, srows


def write_root(path, arms, item_extra=None, extra_cols=()):
    """arms: list of (arm, cells, extras[, variant]) tuples; writes rows_items.csv / rows_scenes.csv / crash_rows.csv."""
    os.makedirs(path, exist_ok=True)
    it, sc = [], []
    for spec in arms:
        arm, cells, extras = spec[0], spec[1], spec[2]
        variant = spec[3] if len(spec) > 3 else "iphone_v2"
        i, s = make_arm_rows(arm, cells, extras, variant=variant, item_extra=item_extra)
        it += i
        sc += s
    pd.DataFrame(it, columns=ITEM_COLS + list(extra_cols)).to_csv(os.path.join(path, "rows_items.csv"), index=False, na_rep="")
    pd.DataFrame(sc, columns=SCENE_COLS).to_csv(os.path.join(path, "rows_scenes.csv"), index=False, na_rep="")
    cr = [dict(arm=r["arm"], scene=r["scene"], status=r["status"], failure_reason=r["failure_reason"], log="x.log")
          for r in sc if r["status"] != "ok"]
    pd.DataFrame(cr, columns=["arm", "scene", "status", "failure_reason", "log"]).to_csv(
        os.path.join(path, "crash_rows.csv"), index=False)
    return path


def hand_root(tmp_path, name="hand", extra_arms=(), item_extra=None, extra_cols=()):
    arms = [("BASE", BASE, EXTRAS_BASE), ("FROZEN1", FROZEN, EXTRAS_FROZEN), ("CAP", CAP, EXTRAS_CAP)]
    arms += list(extra_arms)
    return write_root(str(tmp_path / name), arms, item_extra=item_extra, extra_cols=extra_cols)


def tamper(path, fname, fn):
    """Rewrite a CSV of a row directory through fn(DataFrame of strings) -> DataFrame."""
    p = os.path.join(path, fname)
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    fn(df).to_csv(p, index=False)


def tables_of(path, **cfgkw):
    cfg = pb.Cfg(**cfgkw)
    root = pb.Root(path)
    return pb.build_tables(root, cfg), cfg


def records_of(path, boot=400, seed=0, **cfgkw):
    cfg = pb.Cfg(boot=boot, seed=seed, **cfgkw)
    root = pb.Root(path)
    T = pb.build_tables(root, cfg)
    eng = pb.Engine(cfg.boot, cfg.seed)
    recs, summary = pb.score_root(T, cfg, eng)
    return T, recs, summary


def pick(recs, section_prefix, arm, subset, stat):
    out = [r for r in recs if r["section"].startswith(section_prefix) and r["arm_or_contrast"] == arm
           and r["subset"] == subset and r["statistic"] == stat]
    assert len(out) == 1, (section_prefix, arm, subset, stat, len(out))
    return out[0]


def val(recs, arm, stat, subset="all", section=""):
    out = [r for r in recs if r["arm_or_contrast"] == arm and r["subset"] == subset and r["statistic"] == stat
           and r["section"].startswith(section)]
    assert len(out) >= 1, (arm, stat, subset)
    return out[0]["value"]


# ----------------------------------------------------------------------
# registered helpers
# ----------------------------------------------------------------------
def test_norm_name_rules():
    n = pb.norm_name
    assert n("Apple") == "apple"
    assert n("ice_cream") == "ice cream" and n("ice-cream") == "ice cream" and n("ice cream") == "ice cream"
    assert n("pears") == "pear" and n("peas") == "pea" and n("pea") == "pea"
    assert n("glass") == "glass" and n("glasses") == "glasse"          # 'ss' kept, plural 's' of 'glasses' dropped
    assert n("fish & chips!") == "fish  chip"                          # punctuation dropped, blanks kept (literal)
    assert pb.norm_name("fish & chips!", mode="collapse") == "fish chip"
    assert n("") == "" and n(None) == "" and n(float("nan")) == ""
    assert n("tomatoes") == "tomatoe" and n("tomato") == "tomato"


def test_numbers_are_parsed_exactly():
    # pandas' default float parser (to_numeric, read_csv) misreads the last bit of about one 17-digit number in five;
    # equal medians would then differ by 1e-15 and the bootstrap tie counts would change
    import random
    random.seed(5)
    vals = [random.random() * 300 for _ in range(3000)] + [4.0000000000000036, 86.52144052734211]
    df = pd.DataFrame({"x": [repr(v) for v in vals] + ["", " 12.5 ", "nan", "bad", "inf"]})
    got = pb._num(df, "x")
    assert (got[: len(vals)] == np.array(vals)).all()
    assert np.isnan(got[len(vals)]) and got[len(vals) + 1] == 12.5 and np.isnan(got[len(vals) + 2]) and np.isnan(got[len(vals) + 3])
    assert got[len(vals) + 4] == np.inf
    assert np.isnan(pb._num(pd.DataFrame({"y": ["1"]}), "missing_column")).all()


def test_pvalue_by_hand():
    d = np.array([-2, -1, 0, 0, 1, 2, 3, 4, 5, 6], float)               # B = 10
    # #{d <= 0} = 4, #{d >= 0} = 8 -> 2 (1 + 4) / 11
    assert pb.boot_pvalue(d) == pytest.approx(10.0 / 11.0)
    assert pb.boot_pvalue(np.arange(1, 11, dtype=float)) == pytest.approx(2.0 / 11.0)   # all positive
    assert pb.boot_pvalue(np.zeros(10)) == 1.0                                          # ties at 0 count on both sides, capped at 1
    assert pb.boot_pvalue(-np.arange(1, 10001, dtype=float)) == pytest.approx(2.0 / 10001.0)
    assert math.isnan(pb.boot_pvalue(np.array([np.nan])))


def test_holm_by_hand():
    # p = H2 .01, H3a .04, H4 .03, H5 .5 -> sorted .01 .03 .04 .5 -> 4*.01 = .04, 3*.03 = .09, 2*.04 = .08 -> max(.09) , 1*.5
    adj = pb.holm_adjust([0.01, 0.04, 0.03, 0.5])
    assert adj == pytest.approx([0.04, 0.09, 0.09, 0.5])
    assert pb.holm_adjust([0.3, 0.3, 0.3, 0.3]) == pytest.approx([1.0, 1.0, 1.0, 1.0])
    # an untested hypothesis enters with p = 1 and cannot make the others look better
    # sorted .01 .02 .04 1.0 -> .04, .06, .08, 1.0
    assert pb.holm_adjust([0.01, 0.02, 1.0, 0.04]) == pytest.approx([0.04, 0.06, 1.0, 0.08])


def test_label_h1_table():
    f = pb.label_h1
    assert f(-5, -1, 285) == "SUPPORTED"
    assert f(-5, -1, 50) == "SUPPORTED"                      # a SUPPORTED result stands when underpowered
    assert f(-1.5, -0.5, 285) == "SUPPORTED"                 # both conditions hold: SUPPORTED listed first
    assert f(-1.5, -0.5, 285, precedence="not_supported") == "NOT SUPPORTED"
    assert f(-1.5, 0.5, 285) == "NOT SUPPORTED"
    assert f(-1.5, 0.5, 99) == "INCONCLUSIVE"                # N < 100: would-be NOT SUPPORTED becomes INCONCLUSIVE
    assert f(-1.5, 0.5, 100) == "NOT SUPPORTED"
    assert f(-3, 1, 285) == "INCONCLUSIVE"
    assert f(-2.0, 1, 285) == "INCONCLUSIVE"                 # L = -2.0 is not > -2.0
    assert f(0.2, 3, 285) == "NOT SUPPORTED"                 # significantly worse
    assert f(float("nan"), 1, 285) == "NOT COMPUTABLE"
    assert f(-3, -0.0001, 285) == "SUPPORTED"
    assert f(-3, 0.0, 285) == "INCONCLUSIVE"                 # U < 0 is strict


def test_label_secondary_and_h3b():
    s = pb.label_secondary
    assert s(-1.0, 0.049, -1) == "SUPPORTED"
    assert s(+1.0, 0.049, -1) == "REVERSED"
    assert s(-1.0, 0.05, -1) == "NOT SHOWN"                  # adjusted p must be < 0.05
    assert s(+0.2, 0.01, +1) == "SUPPORTED"
    assert s(0.0, 0.01, +1) == "NOT SHOWN"
    assert s(0.2, 1.0, +1, tested=False) == "NOT TESTED"
    assert pb.label_h3b(1.99) == "NO HARM" and pb.label_h3b(2.0) == "HARM POSSIBLE"
    assert pb.label_h3b(-3) == "NO HARM"


def test_harm_flags_boundaries():
    f = pb.harm_flags
    none = dict(vol=(-1, -3, 0.5), kcal=(1, -2, 4), rnri=(0.1, 0.0, 0.2), missed=(0.02, 0.001, 0.05),
                extras=(0.25, 0.01, 0.5), crash=0.02)
    assert f(none) == []                                    # every boundary value is NOT a flag
    assert len(f(dict(none, vol=(1, 0.0001, 3)))) == 1       # L > 0
    assert len(f(dict(none, kcal=(5, 0.5, 9)))) == 1
    assert len(f(dict(none, rnri=(-0.1, -0.2, -0.0001)))) == 1   # U < 0
    assert len(f(dict(none, missed=(0.0201, 0.001, 0.05)))) == 1
    assert len(f(dict(none, missed=(0.03, 0.0, 0.05)))) == 0     # L must be > 0 as well
    assert len(f(dict(none, extras=(0.26, 0.01, 0.5)))) == 1
    assert len(f(dict(none, crash=0.0201))) == 1
    allf = f(dict(vol=(1, 1, 2), kcal=(1, 1, 2), rnri=(-1, -2, -1), missed=(0.1, 0.1, 0.2), extras=(1, 1, 2), crash=0.5))
    assert len(allf) == 6


def test_component_rule_admission_boundaries():
    # 7.4: CAP iff C2 U < 0 and no harm flag; SEG iff H3a SUPPORTED, H3b NO HARM, C3 kcal U < +3.0, no harm flag
    assert pb.admit_cap(-0.01, []) and not pb.admit_cap(0.0, []) and not pb.admit_cap(0.5, [])
    assert not pb.admit_cap(-5.0, ["1 ..."]) and not pb.admit_cap(None, []) and not pb.admit_cap(float("nan"), [])
    ok = ("SUPPORTED", "NO HARM")
    assert pb.admit_seg(*ok, 2.99, [])
    assert not pb.admit_seg(*ok, 3.0, [])                       # U < +3.0 is strict
    assert not pb.admit_seg(*ok, 3.5, [])
    assert not pb.admit_seg("NOT SHOWN", "NO HARM", 0.0, [])
    assert not pb.admit_seg("SUPPORTED", "HARM POSSIBLE", 0.0, [])
    assert not pb.admit_seg(*ok, 0.0, ["2 ..."])
    assert not pb.admit_seg(*ok, None, []) and not pb.admit_seg(*ok, float("nan"), [])


def test_ship_decision():
    ship = pb.ship_decision
    adm = dict(CAP=dict(admitted=True, median=10.0), SEG=dict(admitted=True, median=8.0))
    assert ship("SUPPORTED", [], adm)[0] == "FROZEN1"
    assert ship("SUPPORTED", ["1 ..."], adm)[0] == "SEG"                 # harm flag: component rule, lower median wins
    assert ship("INCONCLUSIVE", [], adm)[0] == "SEG"
    adm_tie = dict(CAP=dict(admitted=True, median=9.0), SEG=dict(admitted=True, median=9.0))
    assert ship("NOT SUPPORTED", [], adm_tie)[0] == "CAP"                # exact tie: CAP
    adm_one = dict(CAP=dict(admitted=False, median=1.0), SEG=dict(admitted=True, median=99.0))
    assert ship("INCONCLUSIVE", [], adm_one)[0] == "SEG"
    adm_none = dict(CAP=dict(admitted=False, median=1.0), SEG=dict(admitted=False, median=2.0))
    assert ship("SUPPORTED", ["x"], adm_none)[0] == "BASE"
    assert ship("NOT TESTED", [], {})[0] == "BASE"


# ----------------------------------------------------------------------
# the bootstrap engine against a naive loop (same generator, same draws)
# ----------------------------------------------------------------------
def _naive(x, cl, n, stat, B, seed):
    rng = np.random.default_rng(seed)
    by = [np.flatnonzero(cl == c) for c in range(n)]
    out = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, n, n)
        sel = np.concatenate([by[i] for i in idx])
        out[b] = stat(sel) if sel.size else np.nan
    return out


def _data(seed=1, n=9, empty=()):
    rs = np.random.RandomState(seed)
    sizes = rs.randint(1, 5, n)
    for e in empty:
        sizes[e] = 0
    cl = np.repeat(np.arange(n), sizes)
    x = np.round(rs.rand(len(cl)) * 20)              # integers: many ties
    return x, cl, n


@pytest.mark.parametrize("empty", [(), (2, 5)])
def test_engine_median_mean_ratio_match_naive(empty):
    x, cl, n = _data(empty=empty)
    den = (np.arange(len(x)) % 3 != 0).astype(float)
    B, seed = 300, 5
    eng = pb.Engine(B=B, seed=seed, chunk=64)           # chunk < B exercises the chunking
    np.testing.assert_array_equal(eng.dist("median", x, cl, n), _naive(x, cl, n, lambda s: np.median(x[s]), B, seed))
    np.testing.assert_allclose(eng.dist("mean", x, cl, n), _naive(x, cl, n, lambda s: np.mean(x[s]), B, seed), rtol=1e-12)
    np.testing.assert_allclose(eng.dist("ratio", x, cl, n, den=den),
                               _naive(x, cl, n, lambda s: x[s].sum() / den[s].sum() if den[s].sum() > 0 else np.nan, B, seed),
                               rtol=1e-12, equal_nan=True)


def test_engine_matches_naive_at_the_size_of_the_sealed_list():
    rs = np.random.RandomState(9)
    n = 285
    sizes = rs.randint(1, 8, n)
    cl = np.repeat(np.arange(n), sizes)
    x = np.round(rs.gamma(2.0, 8.0, len(cl)), 1)                  # skewed, with ties, like APE values
    B, seed = 120, 0
    eng = pb.Engine(B=B, seed=seed)
    np.testing.assert_array_equal(eng.dist("median", x, cl, n), _naive(x, cl, n, lambda s: np.median(x[s]), B, seed))
    np.testing.assert_allclose(eng.dist("quantile", x, cl, n, q=0.9), _naive(x, cl, n, lambda s: np.percentile(x[s], 90), B, seed), rtol=1e-12)
    np.testing.assert_allclose(eng.dist("mean", x, cl, n), _naive(x, cl, n, lambda s: np.mean(x[s]), B, seed), rtol=1e-12)
    # a paired difference of medians uses one set of draws for both arms
    y = x * 0.8 + rs.randn(len(x))
    dd = eng.dist("median", y, cl, n) - eng.dist("median", x, cl, n)
    np.testing.assert_array_equal(dd, _naive(x, cl, n, lambda s: np.median(y[s]) - np.median(x[s]), B, seed))


def test_engine_quantile_matches_naive():
    x, cl, n = _data(seed=3, n=12)
    B, seed = 200, 0
    eng = pb.Engine(B=B, seed=seed, chunk=50)
    np.testing.assert_allclose(eng.dist("quantile", x, cl, n, q=0.9),
                               _naive(x, cl, n, lambda s: np.percentile(x[s], 90), B, seed), rtol=1e-12, atol=1e-12)
    for method in ("lower", "higher", "nearest", "midpoint"):
        np.testing.assert_allclose(eng.dist("quantile", x, cl, n, q=0.9, method=method),
                                   _naive(x, cl, n, lambda s: np.percentile(x[s], 90, method=method), B, seed), rtol=1e-12)


def test_engine_stream_is_the_fresh_generator_draw():
    # 3.5: default_rng(seed) created afresh; scenes drawn with replacement; one (B, n) draw
    eng = pb.Engine(B=20, seed=7)
    idx = np.random.default_rng(7).integers(0, 11, size=(20, 11))
    cnt = eng.counts(11)
    for b in range(20):
        np.testing.assert_array_equal(cnt[b], np.bincount(idx[b], minlength=11))
    c1, c2 = eng.two_sample_counts(4, 6)
    g = np.random.default_rng(7)
    i1 = g.integers(0, 4, size=(20, 4))
    i2 = g.integers(0, 6, size=(20, 6))
    for b in range(20):
        np.testing.assert_array_equal(c1[b], np.bincount(i1[b], minlength=4))
        np.testing.assert_array_equal(c2[b], np.bincount(i2[b], minlength=6))


def test_engine_degenerate_cases():
    eng = pb.Engine(B=50, seed=0)
    # one cluster: every resample is the data themselves -> interval collapses to the point
    x = np.array([3.0, 9.0, 4.0])
    cl = np.zeros(3, int)
    d = eng.dist("median", x, cl, 1)
    assert np.all(d == 4.0)
    assert pb.percentile_ci(d) == (4.0, 4.0)
    # no units at all -> NaN
    assert np.all(np.isnan(eng.dist("median", np.array([]), np.array([], int), 3)))
    # a statistic with no valid unit in a resample is NaN and is skipped by the interval
    d = eng.dist("ratio", np.array([1.0, 1.0]), np.array([0, 1]), 5, den=np.array([1.0, 1.0]))
    assert np.isfinite(d).any()
    # point estimate and the engine at unit weights agree
    x2, cl2, n2 = _data(seed=4)
    ones = np.ones((1, n2), np.int32)
    e2 = pb.Engine(B=1, seed=0)
    assert e2.dist_order(x2, cl2, n2, counts=ones)[0] == np.median(x2)
    assert e2.dist_order(x2, cl2, n2, q=0.9, counts=ones)[0] == pytest.approx(np.percentile(x2, 90), rel=1e-12)


# ----------------------------------------------------------------------
# tables: recomputation from primitives, crash rows, missing items
# ----------------------------------------------------------------------
def test_tables_hand_root(tmp_path):
    path = hand_root(tmp_path)
    T, cfg = tables_of(path)
    assert T.errors == []
    assert T.arms == ["BASE", "CAP", "FROZEN1"]
    assert T.scenes == SCENES and T.S == 6 and T.m == 12
    assert list(zip(T.master.scene, T.master.gid))[:4] == [("s1", "1"), ("s1", "2"), ("s1", "3"), ("s2", "1")]
    np.testing.assert_array_equal(T.n_scored, [3, 1, 2, 2, 2, 2])
    # M8: convex iff convexity >= 0.8411 (s3/1 is exactly at the cut; s2/1 = 0.84 is below)
    assert bool(T.convex[4]) is True and bool(T.convex[3]) is False
    # M5 / M6 recomputed from V_hat and V_g; a missed item is APE 100, signed -100
    b = T.I["BASE"]
    np.testing.assert_allclose(b["ape"], [10, 20, 30, 100, 0, 50, 10, 10, 20, 100, 0, 40], atol=1e-9)
    np.testing.assert_allclose(b["signed_all"], [10, -20, 30, -100, 0, 50, -10, -10, 20, -100, 0, 40], atol=1e-9)
    assert np.isnan(b["signed"][3]) and np.isnan(b["signed"][9])
    np.testing.assert_array_equal(b["found"], [1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1])
    # crash row: FROZEN1 / s3 -> its items are missed whatever the item file says
    f = T.I["FROZEN1"]
    np.testing.assert_array_equal(f["found"], [1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1])
    np.testing.assert_allclose(f["ape"], [5, 5, 15, 20, 100, 100, 0, 10, 0, 30, 0, 20], atol=1e-9)
    assert T.C["FROZEN1"]["crash"].tolist() == [False, False, True, False, False, False]
    assert T.C["FROZEN1"]["tot_v_ape"][2] == 100.0 and T.C["FROZEN1"]["tot_v_sgn"][2] == -100.0
    assert T.C["FROZEN1"]["extras"][2] == 0.0
    assert not T.C["BASE"]["crash"].any()
    # arm with a missing item: CAP has no row for (s6, 2) -> a missed row (APE 100)
    c = T.I["CAP"]
    assert not c["present"][11] and c["found"][11] == 0 and c["ape"][11] == 100.0
    assert c["present"][:11].all()
    assert not T.C["CAP"]["synthetic"].any()                 # the scene cell exists
    # kcal population: kcal_ok and not any_mass_suspect (s5 suspect, s6 not kcal_ok)
    assert T.kcal_pop.tolist() == [True, True, True, True, False, False]
    assert T.kcal_ok.tolist() == [True, True, True, True, True, False]
    # recomputed exact flags agree with the hand labels
    np.testing.assert_array_equal(b["exact_rec"], b["exact_pub"])
    np.testing.assert_array_equal(b["exact_rec"], [1, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0])
    # every published derived column of this self-consistent table agrees with the recomputation
    bad = [(c_["id"], c_["n_disagree"]) for c_ in T.checks if c_["n_disagree"]]
    assert bad == [("item_rows_absent", 1)]                   # only CAP's absent row (s6, 2), scored as a missed item
    assert "CAP s6/2" in [c_ for c_ in T.checks if c_["id"] == "item_rows_absent"][0]["examples"][0]


def test_missing_cell_is_a_crash_row(tmp_path):
    path = hand_root(tmp_path)
    for fn in ("rows_items.csv", "rows_scenes.csv"):
        df = pd.read_csv(os.path.join(path, fn), dtype=str, keep_default_na=False)
        df = df[~((df.arm == "FROZEN1") & (df.scene == "s4"))]
        df.to_csv(os.path.join(path, fn), index=False)
    T, _ = tables_of(path)
    assert T.synth_cells == [("FROZEN1", "s4")]
    assert T.C["FROZEN1"]["crash"][3] and T.C["FROZEN1"]["synthetic"][3]
    assert T.I["FROZEN1"]["ape"][6] == 100.0 and T.I["FROZEN1"]["ape"][7] == 100.0
    _, recs, _ = records_of(path)
    assert val(recs, "FROZEN1", "crashed_scenes") == 2.0          # s3 (status) + s4 (absent)
    assert val(recs, "FROZEN1", "cells_absent_from_rows") == 1.0
    assert val(recs, "FROZEN1", "crash_share") == pytest.approx(2.0 / 6.0)
    # APE of the FROZEN1 list now: s1 5 5 15 | s2 20 | s3 100 100 | s4 100 100 | s5 0 30 | s6 0 20 -> median 20
    assert val(recs, "FROZEN1", "vol_ape_median") == pytest.approx(20.0)
    # per-scan volume APE: s1 5 | s2 20 | s3 100 | s4 100 (crash) | s5 20 | s6 10 -> sorted 5 10 20 20 100 100 -> median 20
    assert val(recs, "FROZEN1", "scan_vol_ape_median") == pytest.approx(20.0)


# ----------------------------------------------------------------------
# registered quantities, worked by hand on the HAND list
# ----------------------------------------------------------------------
EXP_BASE = {
    "vol_ape_median": 20.0,                    # 12 APEs 0 0 10 10 10 20 20 30 40 50 100 100: tie at the median (20, 20)
    "signed_found_median": 5.0,                # 10 found: -20 -10 -10 0 0 10 20 30 40 50
    "signed_all_median": 0.0,                  # two missed (-100): -100 -100 -20 -10 -10 0 0 10 20 30 40 50
    "ape_le10_share": 5 / 12, "ape_capped_mean": 32.5, "ape_p90": 95.0,   # idx 9.9 -> 50 + .9 (100 - 50)
    "missed_share_items": 2 / 12, "missed_share_scenes": 0.25,             # s2 1.0, s5 0.5 over 6 scenes
    "rnri_exact": 7 / 12, "rnri_price": 9 / 12, "name_acc_found_exact": 0.7, "name_acc_found_price": 0.9,
    "kcal_item_ape_median": 15.0, "kcal_item_ape_mean": 27.0,              # s5 items are mass_suspect: 10 items left
    "scan_vol_ape_median": 25.0, "scan_vol_ape_mean": (20 / 3 + 30 + 25 + 10 + 40 + 25) / 6,
    "extras_per_scene": 4 / 6, "crash_share": 0.0, "crashed_scenes": 0.0,
    "runtime_mean_s": 125.0, "runtime_median_s": 125.0,
}
EXP_BASE_KCAL = {"kcal_scan_ape_median": 17.5, "kcal_scan_ape_mean": (20 / 3 + 30 + 25 + 10) / 4,
                 "kcal_scan_sgn_median": (20 / 3 + 10) / 2}
EXP_FROZEN = {
    "vol_ape_median": 12.5, "signed_found_median": 7.5, "signed_all_median": 2.5,
    "ape_le10_share": 0.5, "ape_capped_mean": 305 / 12, "ape_p90": 93.0,
    "missed_share_items": 2 / 12, "missed_share_scenes": 1 / 6,
    "rnri_exact": 10 / 12, "rnri_price": 10 / 12, "name_acc_found_exact": 1.0, "name_acc_found_price": 1.0,
    "kcal_item_ape_median": 12.5, "kcal_item_ape_mean": 27.5,
    "scan_vol_ape_median": 15.0, "scan_vol_ape_mean": 160 / 6,
    "extras_per_scene": 1 / 6, "crash_share": 1 / 6, "crashed_scenes": 1.0,
    "runtime_mean_s": 2129 / 6, "runtime_median_s": 235.0,
}
EXP_FROZEN_KCAL = {"kcal_scan_ape_median": 12.5, "kcal_scan_ape_mean": 32.5, "kcal_scan_sgn_median": 5.0}


def test_single_arm_quantities_by_hand(tmp_path):
    T, recs, summary = records_of(hand_root(tmp_path), tie_tol=1e-9)
    for arm, exp, expk in (("BASE", EXP_BASE, EXP_BASE_KCAL), ("FROZEN1", EXP_FROZEN, EXP_FROZEN_KCAL)):
        for stat, v in exp.items():
            assert val(recs, arm, stat) == pytest.approx(v, rel=1e-9, abs=1e-9), (arm, stat)
        for stat, v in expk.items():
            assert val(recs, arm, stat, subset="kcal_pop") == pytest.approx(v, rel=1e-9, abs=1e-9), (arm, stat)
    # CAP: the missing row (s6, 2) is a missed item
    assert val(recs, "CAP", "vol_ape_median") == pytest.approx(20.0)
    assert val(recs, "CAP", "missed_share_items") == pytest.approx(3 / 12)
    assert val(recs, "CAP", "missed_share_scenes") == pytest.approx(2 / 6)
    assert val(recs, "CAP", "scan_vol_ape_median") == pytest.approx(27.5)
    assert val(recs, "CAP", "n_missed_items") == 3.0
    # sizes recorded next to the values
    r = pick(recs, "3.2", "BASE", "all", "vol_ape_median")
    assert (r["n_scenes"], r["n_items"]) == (6, 12) and r["ci_low"] <= r["ci_high"]
    r = pick(recs, "3.4 M10", "BASE", "kcal_pop", "kcal_scan_ape_median")
    assert (r["n_scenes"], r["n_items"]) == (4, 8)
    assert val(recs, "list", "N_scenes", section="6.4") == 6.0
    assert val(recs, "list", "UNDERPOWERED", section="6.4") == "UNDERPOWERED"
    assert val(recs, "list", "N_scenes_kcal_population", subset="kcal_pop") == 4.0


def test_contrasts_by_hand(tmp_path):
    T, recs, summary = records_of(hand_root(tmp_path), tie_tol=1e-9)
    c1 = "C1: FROZEN1 - BASE"
    exp = {"vol_ape_median_delta": -7.5,               # 12.5 - 20: a difference of medians ...
           "signed_found_median_delta": -2.5,          # items found in BOTH arms: 5 -> 2.5
           "signed_all_median_delta": 2.5,
           "rnri_exact_delta": 0.25, "rnri_price_delta": 1 / 12,
           "missed_share_scenes_delta": 1 / 6 - 0.25, "missed_share_items_delta": 0.0,
           "extras_per_scene_delta": -0.5, "crash_share_delta": 1 / 6,
           "scan_vol_ape_median_delta": -10.0}
    for stat, v in exp.items():
        assert val(recs, c1, stat, section="2.2") == pytest.approx(v, abs=1e-9), stat
    assert val(recs, c1, "kcal_scan_ape_median_delta", subset="kcal_pop", section="2.2") == pytest.approx(-5.0)
    assert val(recs, c1, "kcal_scan_sgn_median_delta", subset="kcal_pop", section="2.2") == pytest.approx(5.0 - (20 / 3 + 10) / 2)
    # ... and not a median of differences: the paired item differences are
    # -5 -15 -15 -80 100 50 -10 0 -20 -70 0 -20, median -12.5; 8 improved, 2 worse, 2 tied
    assert val(recs, c1, "vol_ape_paired_item_diff_median", section="3.5") == pytest.approx(-12.5)
    assert val(recs, c1, "share_items_improved", section="3.5") == pytest.approx(8 / 12)
    assert val(recs, c1, "share_items_worse", section="3.5") == pytest.approx(2 / 12)
    assert val(recs, c1, "share_items_tied", section="3.5") == pytest.approx(2 / 12)
    # per-scan kcal, kcal population: F - B = -5/3, -10, +75, -5 -> median -10/3
    assert val(recs, c1, "kcal_scan_ape_paired_diff_median", subset="kcal_pop", section="3.5") == pytest.approx(-10 / 3)
    assert val(recs, c1, "kcal_scan_share_scenes_improved", subset="kcal_pop", section="3.5") == pytest.approx(0.75)
    # C2 = CAP - BASE: only the item (s6, 2) differs (APE 100 against 40)
    c2 = "C2: CAP - BASE"
    assert val(recs, c2, "vol_ape_median_delta", section="2.2") == pytest.approx(0.0)
    assert val(recs, c2, "vol_ape_paired_item_diff_median", section="3.5") == pytest.approx(0.0)
    assert val(recs, c2, "share_items_worse", section="3.5") == pytest.approx(1 / 12)
    assert val(recs, c2, "share_items_tied", section="3.5") == pytest.approx(11 / 12)
    assert val(recs, c2, "missed_share_items_delta", section="2.2") == pytest.approx(3 / 12 - 2 / 12)
    assert val(recs, c2, "scan_vol_ape_median_delta", section="2.2") == pytest.approx(2.5)
    # C4 = FROZEN1 - CAP
    assert val(recs, "C4: FROZEN1 - CAP", "vol_ape_median_delta", section="2.2") == pytest.approx(-7.5)
    # contrasts whose arms are absent are reported as not computed
    assert any("C3" in n and "absent" in n for n in summary["notes"])
    assert not [r for r in recs if r["arm_or_contrast"].startswith("C6")]
    # H1 is C1 on the median strict APE; labels follow section 7
    h = summary["H"]["H1"]
    assert h["est"] == pytest.approx(-7.5)
    assert h["label"] == pb.label_h1(h["lo"], h["hi"], 6)
    assert h["underpowered"] is True
    assert summary["H"]["H2"]["label"] == "NOT TESTED" and summary["H"]["H4"]["label"] == "NOT TESTED"
    assert summary["H"]["H3a"]["label"] == "NOT TESTED" and summary["H"]["H3b"]["label"] == "NOT TESTED"
    # an untested hypothesis enters the Holm family with p = 1
    assert summary["H"]["H2"]["p_boot"] == 1.0 and summary["H"]["H2"]["p_holm"] == 1.0
    assert summary["H"]["H5"]["est"] == pytest.approx(-5.0)


def test_ci_is_scene_clustered_bootstrap_of_the_difference_of_medians(tmp_path):
    # the C1 interval of the HAND list recomputed with a naive loop on the published rows
    T, recs, _ = records_of(hand_root(tmp_path), boot=300, seed=11)
    bb, ff = T.I["BASE"]["ape"], T.I["FROZEN1"]["ape"]
    cl = T.item_scene
    d = _naive(bb, cl, 6, lambda s: np.median(ff[s]) - np.median(bb[s]), 300, 11)
    lo, hi = np.percentile(d, [2.5, 97.5])
    r = pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "vol_ape_median_delta")
    assert (r["ci_low"], r["ci_high"]) == (lo, hi)
    assert r["p_boot"] == pb.boot_pvalue(d)
    assert r["p_boot"] == min(1.0, 2 * (1 + min((d <= 0).sum(), (d >= 0).sum())) / 301)
    # single arm
    d1 = _naive(bb, cl, 6, lambda s: np.median(bb[s]), 300, 11)
    r = pick(recs, "3.2", "BASE", "all", "vol_ape_median")
    assert (r["ci_low"], r["ci_high"]) == tuple(np.percentile(d1, [2.5, 97.5]))
    # the seed changes interval ends and p-values, never point estimates
    _, recs2, _ = records_of(hand_root(tmp_path, name="hand2"), boot=300, seed=12)
    assert [a["quantity_id"] for a in recs] == [b["quantity_id"] for b in recs2]
    for a, b in zip(recs, recs2):
        if isinstance(a["value"], float) and not a["statistic"].startswith(("p_", "ci_")):
            assert a["value"] == pytest.approx(b["value"], abs=1e-12), a["quantity_id"]


# ----------------------------------------------------------------------
# a generic list for the decision rule (N, labels, harm, what ships)
# ----------------------------------------------------------------------
def generic_root(path, n_scenes, specs, per_scene=2, family=None, variant="iphone_v2", prefix="s", true_name=None):
    """specs: arm -> dict(v=f(i, g) -> V_hat | None, name=f(i, g) -> str, crash=f(i) -> bool); V_g = 100,
    true kcal 100, predicted kcal = V_hat, no extras, scene totals derived from the rows.
    per_scene may be a function of the scene index."""
    os.makedirs(path, exist_ok=True)
    it, sc = [], []
    for arm, sp in specs.items():
        for i in range(n_scenes):
            scene = f"{prefix}{i:03d}"
            ps_i = per_scene(i) if callable(per_scene) else per_scene
            crash = sp.get("crash", lambda i: False)(i)
            vsum, found_n = 0.0, 0
            for g in range(1, ps_i + 1):
                tn = true_name(g) if true_name else f"food{g}"
                fam = family(i, g) if family else f"fam{g}"
                row = dict(arm=arm, scene=scene, gid=g, true_name=tn, V_g=100.0, convexity=0.9 if g == 1 else 0.5,
                           convex=str(g == 1), family=fam, family_fresh="", mesh_in_old_pool="", recipe="v1",
                           variant=variant, true_kcal=100.0, mass_suspect=0, volume_source="")
                v = None if crash else sp["v"](i, g)
                if v is None:
                    row.update(found=0, row_item="", V_hat="", ape=100.0, signed=-100.0, pred_name="", exact=0, price=0,
                               pred_kcal="", k_ape=100.0)
                else:
                    pn = sp["name"](i, g) if "name" in sp else tn
                    ex = int(pn == tn)
                    found_n += 1
                    vsum += v
                    row.update(found=1, row_item=str(found_n), V_hat=float(v), ape=100.0 * abs(v / 100.0 - 1.0),
                               signed=100.0 * (v / 100.0 - 1.0), pred_name=pn, exact=ex, price=(int(sp["price"](i, g)) if "price" in sp else ex), pred_kcal=float(v),
                               k_ape=100.0 * abs(v / 100.0 - 1.0))
                it.append(row)
            tot = 100.0 * (vsum / (100.0 * ps_i) - 1.0)
            if crash:
                sc.append(dict(arm=arm, scene=scene, status="pipeline_failure", failure_reason="timeout", n_items=0, extras=0,
                               absorbed=0, tot_v_ape=100.0, tot_v_sgn=-100.0, tot_k_ape=100.0, tot_k_sgn=-100.0, kcal_ok=1,
                               any_mass_suspect=0, kcal_pop=1, missed_share=1.0, runtime_s=1.0, n_scored=ps_i, recipe="v1",
                               hm_strict_diff_items=0))
            else:
                sc.append(dict(arm=arm, scene=scene, status="ok", failure_reason="", n_items=found_n, extras=0, absorbed=0,
                               tot_v_ape=abs(tot), tot_v_sgn=tot, tot_k_ape=abs(tot), tot_k_sgn=tot, kcal_ok=1,
                               any_mass_suspect=0, kcal_pop=1, missed_share=(ps_i - found_n) / ps_i, runtime_s=1.0,
                               n_scored=ps_i, recipe="v1", hm_strict_diff_items=0))
    pd.DataFrame(it, columns=ITEM_COLS).to_csv(os.path.join(path, "rows_items.csv"), index=False, na_rep="")
    pd.DataFrame(sc, columns=SCENE_COLS).to_csv(os.path.join(path, "rows_scenes.csv"), index=False, na_rep="")
    return path


def _better_specs(crash_frozen=lambda i: False):
    right = lambda i, g: f"food{g}"
    wrong = lambda i, g: "wrong"
    return {
        "BASE": dict(v=lambda i, g: 150, name=wrong),                       # APE 50, names wrong
        "CAP": dict(v=lambda i, g: 120, name=wrong),                        # APE 20
        "SEG": dict(v=lambda i, g: 150, name=right),                        # APE 50, names right
        "FROZEN1": dict(v=lambda i, g: 105, name=right, crash=crash_frozen),     # APE 5
        "NAM8": dict(v=lambda i, g: 105, name=wrong),
        "GTM_T0": dict(v=lambda i, g: 150, name=right),
        "GTM_T2": dict(v=lambda i, g: 105, name=right),
        "ORN_T0": dict(v=lambda i, g: 150, name=right),
        "ORN_T2": dict(v=lambda i, g: 105, name=right),
    }


def test_decision_rule_everything_better_ships_frozen1(tmp_path):
    path = generic_root(str(tmp_path / "g"), 100, _better_specs())
    T, recs, s = records_of(path, boot=400)
    assert T.S == 100 and not s["underpowered"]
    H = s["H"]
    assert H["H1"]["est"] == pytest.approx(-45.0) and (H["H1"]["lo"], H["H1"]["hi"]) == (pytest.approx(-45.0), pytest.approx(-45.0))
    assert H["H1"]["label"] == "SUPPORTED"
    p = 2.0 / 401.0                                   # every resample favours the arm: #{d* <= 0} = B, #{d* >= 0} = 0
    for h in ("H2", "H3a", "H4", "H5"):
        assert H[h]["p_boot"] == pytest.approx(p), h
        assert H[h]["p_holm"] == pytest.approx(4 * p), h        # four equal p-values: the smallest is multiplied by 4
        assert H[h]["label"] == "SUPPORTED", h
    assert H["H2"]["est"] == pytest.approx(-45.0) and H["H3a"]["est"] == pytest.approx(1.0)
    assert H["H4"]["est"] == pytest.approx(1.0) and H["H5"]["est"] == pytest.approx(-45.0)
    assert H["H3b"]["est"] == pytest.approx(0.0) and H["H3b"]["label"] == "NO HARM"
    assert s["harm"] == {"FROZEN1": [], "CAP": [], "SEG": []}
    assert s["ship"] == "FROZEN1"
    assert val(recs, "ship", "ships", section="7.4") == "FROZEN1"
    assert s["candidates"]["CAP"]["admitted"] and s["candidates"]["SEG"]["admitted"]
    # C8: the interaction of arms built as exact additive halves is computed (FROZEN1 - SEG) - (CAP - BASE) = -45 + 30
    assert val(recs, "C8: (FROZEN1 - SEG) - (CAP - BASE)", "vol_ape_median_interaction", section="2.2") == pytest.approx(-45.0 - (-30.0))


def test_decision_rule_harm_flag_sends_to_component_rule(tmp_path):
    # FROZEN1 crashes in 5 of 100 scenes: H1 still SUPPORTED (median APE 5) but the crash share is +5 pp > 2 pp
    path = generic_root(str(tmp_path / "g"), 100, _better_specs(crash_frozen=lambda i: i < 5))
    T, recs, s = records_of(path, boot=400)
    assert s["H"]["H1"]["label"] == "SUPPORTED"
    assert any(f.startswith("6 ") for f in s["harm"]["FROZEN1"])
    assert val(recs, "FROZEN1", "crashed_scenes") == 5.0
    assert val(recs, "FROZEN1", "crash_share") == pytest.approx(0.05)
    # component rule: CAP (C2 U < 0, no harm) and SEG (H3a SUPPORTED, H3b NO HARM, kcal U < +3, no harm) are admitted;
    # CAP has the lower median strict APE (20 against 50)
    assert s["candidates"]["CAP"]["admitted"] and s["candidates"]["SEG"]["admitted"]
    assert s["ship"] == "CAP"


def test_underpowered_turns_not_supported_into_inconclusive(tmp_path):
    same = {"BASE": dict(v=lambda i, g: 130), "FROZEN1": dict(v=lambda i, g: 130)}
    T, recs, s = records_of(generic_root(str(tmp_path / "a"), 100, same), boot=200)
    assert s["H"]["H1"]["est"] == 0.0 and s["H"]["H1"]["label"] == "NOT SUPPORTED"          # N = 100: L = 0 > -2
    T, recs, s = records_of(generic_root(str(tmp_path / "b"), 99, same), boot=200)
    assert s["underpowered"] and s["H"]["H1"]["label"] == "INCONCLUSIVE"                      # N = 99 < 100
    better = {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)}
    T, recs, s = records_of(generic_root(str(tmp_path / "c"), 99, better), boot=200)
    assert s["underpowered"] and s["H"]["H1"]["label"] == "SUPPORTED"                         # a SUPPORTED result stands
    # absent arms: nothing else is tested, BASE ships when H1 is not SUPPORTED
    assert s["H"]["H4"]["label"] == "NOT TESTED"


def _two(extra_frozen=None, extra_base=None, n=100, **kw):
    spec = {"BASE": dict(v=lambda i, g: 110, name=lambda i, g: f"food{g}"),
            "FROZEN1": dict(v=lambda i, g: 110, name=lambda i, g: f"food{g}")}
    spec["FROZEN1"].update(extra_frozen or {})
    spec["BASE"].update(extra_base or {})
    return spec


@pytest.mark.parametrize("crit,frozen,tam", [
    ("1", dict(v=lambda i, g: 150), None),                                              # median strict APE worse (L > 0)
    ("2", dict(), lambda df: df.assign(tot_k_ape=df.tot_k_ape.where(df.arm != "FROZEN1", "80.0"),
                                       tot_k_sgn=df.tot_k_sgn.where(df.arm != "FROZEN1", "80.0"))),   # per-plate kcal worse only
    ("3", dict(name=lambda i, g: "wrong"), None),                                       # RNRI-price: U < 0
    ("4", dict(v=lambda i, g: None if i % 3 == 0 else 110), None),                      # missed share +33 pp, L > 0
    ("5", dict(), "extras"),                                                            # +1 extra per scene
    ("6", dict(crash=lambda i: i < 10), None),                                          # crash share +10 pp
])
def test_each_harm_criterion_fires_through_the_whole_chain(tmp_path, crit, frozen, tam):
    spec = _two(extra_frozen=frozen)
    path = generic_root(str(tmp_path / "h"), 100, spec)
    if tam == "extras":
        tamper(path, "rows_scenes.csv", lambda df: df.assign(extras=df.extras.where(df.arm != "FROZEN1", "1")))
    elif tam is not None:
        tamper(path, "rows_scenes.csv", tam)
    T, recs, s = records_of(path, boot=300)
    flags = s["harm"]["FROZEN1"]
    assert any(f.startswith(crit + " ") for f in flags), (crit, flags)
    if crit in ("2", "5"):
        assert [f[0] for f in flags] == [crit], flags                      # nothing else fires: the other metrics are identical
    # an arm identical to BASE never fires anything
    spec0 = _two()
    p0 = generic_root(str(tmp_path / "h0"), 100, spec0)
    assert records_of(p0, boot=100)[2]["harm"]["FROZEN1"] == []


def test_exact_level_is_reported_for_h3a_and_h4_and_shown_in_the_table(tmp_path, capsys):
    path = generic_root(str(tmp_path / "g"), 100, _better_specs())
    T, recs, s = records_of(path, boot=200)
    assert s["H"]["H3a"]["exact_est"] == pytest.approx(1.0) and s["H"]["H4"]["exact_est"] == pytest.approx(1.0)
    assert val(recs, "H3a", "estimate_exact_level", section="4 / 7") == pytest.approx(1.0)
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "200"]) == 0
    md = (tmp_path / "o" / "blind.md").read_text().splitlines()
    row = [ln for ln in md if ln.startswith("| H3a |")][0]
    assert "| 1.000 [1.000, 1.000] | SUPPORTED |" in row and "| 1.000 | [1.000, 1.000] |" in row   # price and exact level side by side


def test_family_and_scene_intervals_can_disagree_about_the_sign_of_h1(tmp_path):
    # two families: famA items improve a lot, famB items get a little worse; every scene holds one item of each
    fam = lambda i, g: "famA" if g == 1 else "famB"
    spec = {"BASE": dict(v=lambda i, g: 150 if g == 1 else 110), "FROZEN1": dict(v=lambda i, g: 105 if g == 1 else 115)}
    path = generic_root(str(tmp_path / "f"), 40, spec, family=fam)
    T, recs, s = records_of(path, boot=400)
    h = s["H"]["H1"]
    assert h["est"] == pytest.approx(-20.0)
    assert h["sign_class"] == "negative"                  # every scene resample keeps both families in equal numbers: -20
    assert h["family_sign_class"] == "undetermined"       # a family resample can hold famB alone (+5)
    assert h["family_sign_disagrees"] is True
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "400"]) == 0
    md = (tmp_path / "o" / "blind.md").read_text().splitlines()
    assert any("disagree about its sign (B2)" in ln for ln in md[:10])


def test_h4_caveat_when_the_exact_level_reverses(tmp_path):
    # NAM8 names half of the items exactly (exact = price = 1) and misses the rest; FROZEN1 names every item with the
    # same table row but never exactly (price = 1, exact = 0): price +0.5 (SUPPORTED), exact -0.5 with an interval below 0
    half = lambda i, g: (i + g) % 2 == 0
    spec = {
        "FROZEN1": dict(v=lambda i, g: 105, name=lambda i, g: "rice", price=lambda i, g: 1),
        "NAM8": dict(v=lambda i, g: 105, name=lambda i, g: f"food{g}" if half(i, g) else "rice", price=lambda i, g: int(half(i, g))),
    }
    path = generic_root(str(tmp_path / "h4"), 100, spec)
    T, recs, s = records_of(path, boot=400)
    h4 = s["H"]["H4"]
    assert h4["est"] == pytest.approx(0.5) and h4["exact_est"] == pytest.approx(-0.5) and h4["exact_hi"] < 0
    assert h4["p_holm"] < 0.05
    assert h4["label"] == "SUPPORTED WITH CAVEAT (exact reverses)"
    assert val(recs, "H4", "label", section="4 / 7") == "SUPPORTED WITH CAVEAT (exact reverses)"
    # without the reversal the label is plain SUPPORTED
    spec["FROZEN1"]["name"] = lambda i, g: f"food{g}"
    path = generic_root(str(tmp_path / "h4b"), 100, spec)
    T, recs, s = records_of(path, boot=400)
    assert s["H"]["H4"]["label"] == "SUPPORTED"


def test_overestimates_are_capped_in_the_capped_mean_only(tmp_path):
    spec = {"BASE": dict(v=lambda i, g: 300), "FROZEN1": dict(v=lambda i, g: 150)}        # APE 200 and 50
    T, recs, s = records_of(generic_root(str(tmp_path / "o"), 6, spec), boot=40)
    assert val(recs, "BASE", "vol_ape_median") == pytest.approx(200.0)                  # the median is not capped
    assert val(recs, "BASE", "ape_capped_mean") == pytest.approx(100.0)                 # the capped mean is
    assert val(recs, "FROZEN1", "ape_capped_mean") == pytest.approx(50.0)
    assert val(recs, "BASE", "ape_le10_share") == 0.0 and val(recs, "BASE", "ape_p90") == pytest.approx(200.0)


def test_crash_cell_extras_and_absorbed_are_forced_to_zero_and_absorbed_enters_n_items(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "rows_scenes.csv", lambda df: df.assign(
        extras=df.extras.where(~((df.arm == "FROZEN1") & (df.scene == "s3")), "4"),
        absorbed=df.absorbed.where(~((df.arm == "FROZEN1") & (df.scene == "s3")), "2")))
    T, recs, _ = records_of(path, boot=40)
    assert val(recs, "FROZEN1", "extras_per_scene") == pytest.approx(1 / 6)               # the crash cell has no extras
    assert T.C["FROZEN1"]["extras"][2] == 0.0 and T.C["FROZEN1"]["absorbed"][2] == 0.0
    # a scene with absorbed fragments: n_items = found rows + absorbed + extras
    p2 = hand_root(tmp_path, name="abs")
    tamper(p2, "rows_scenes.csv", lambda df: df.assign(
        absorbed=df.absorbed.where(~((df.arm == "BASE") & (df.scene == "s1")), "1"),
        n_items=df.n_items.where(~((df.arm == "BASE") & (df.scene == "s1")), "4")))
    T2, recs2, _ = records_of(p2, boot=40)
    chk = {c["id"]: c for c in T2.checks}
    assert chk["n_items"]["n_disagree"] == 0
    # the extra volume share is not derivable from the rows where fragments were absorbed: 5 of 6 BASE cells are defined
    assert pick(recs2, "B9.2", "BASE", "all", "extra_volume_share_mean")["n_scenes"] == 5


def test_small_supported_effect_carries_the_one_point_sentence(tmp_path):
    spec = {"BASE": dict(v=lambda i, g: 108), "FROZEN1": dict(v=lambda i, g: 107.5)}       # APE 8 -> 7.5
    T, recs, s = records_of(generic_root(str(tmp_path / "a"), 100, spec), boot=200)
    h = s["H"]["H1"]
    assert h["est"] == pytest.approx(-0.5) and h["label"] == "SUPPORTED"
    assert "below the 1-point threshold" in h["note"]
    r = pick(recs, "4 / 7", "H1", "all", "label")
    assert r["value"] == "SUPPORTED" and "below the 1-point threshold" in r["note"]


def test_single_item_scene_and_single_scene(tmp_path):
    spec = {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 110)}
    path = generic_root(str(tmp_path / "one"), 1, spec, per_scene=1)               # one scene holding one item
    T, recs, s = records_of(path, boot=100)
    r = pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "vol_ape_median_delta")
    assert r["n_scenes"] == 1 and r["n_items"] == 1
    assert r["value"] == pytest.approx(-40.0) and r["ci_low"] == r["ci_high"] == r["value"]
    assert r["p_boot"] == pytest.approx(2.0 / 101.0)
    r = pick(recs, "3.2", "BASE", "all", "vol_ape_median")
    assert r["value"] == pytest.approx(50.0) and r["ci_low"] == r["ci_high"] == r["value"]


# ----------------------------------------------------------------------
# the named switches (alternative readings of ambiguous text)
# ----------------------------------------------------------------------
def test_switch_rnri_basis(tmp_path):
    path = hand_root(tmp_path)
    _, recs, _ = records_of(path)                                  # default: pooled share over items
    assert val(recs, "BASE", "rnri_exact") == pytest.approx(7 / 12)
    _, recs, _ = records_of(path, rnri_basis="scenes")             # mean over scenes of the per-scene share
    # BASE per-scene exact shares 1, 0, 1, 1/2, 0, 1/2 -> 1/2 ; FROZEN1 1, 1, 0 (crash), 1, 1, 1 -> 5/6
    assert val(recs, "BASE", "rnri_exact") == pytest.approx(0.5)
    assert val(recs, "FROZEN1", "rnri_exact") == pytest.approx(5 / 6)
    assert val(recs, "C1: FROZEN1 - BASE", "rnri_exact_delta", section="2.2") == pytest.approx(1 / 3)
    # price: BASE 1, 0, 1, 1, 1/2, 1/2 -> 2/3 ; FROZEN1 5/6
    assert val(recs, "C1: FROZEN1 - BASE", "rnri_price_delta", section="2.2") == pytest.approx(5 / 6 - 2 / 3)


def test_switch_percentile_method(tmp_path):
    path = hand_root(tmp_path)
    # BASE APEs sorted 0 0 10 10 10 20 20 30 40 50 100 100, virtual index 9.9
    for method, want in (("linear", 95.0), ("lower", 50.0), ("higher", 100.0), ("nearest", 100.0), ("midpoint", 75.0)):
        _, recs, _ = records_of(path, boot=60, pct_method=method)
        assert val(recs, "BASE", "ape_p90") == pytest.approx(want, abs=1e-9), method


def test_switch_name_norm_and_exact_source(tmp_path):
    spec = {"BASE": dict(v=lambda i, g: 110, name=lambda i, g: "fish  chips"), "FROZEN1": dict(v=lambda i, g: 105)}
    path = generic_root(str(tmp_path / "n"), 4, spec, true_name=lambda g: "fish chips")
    # literal: 'fish  chip' != 'fish chip'; the published flag was written as an exact string comparison (0)
    _, recs, _ = records_of(path, boot=50)
    assert val(recs, "BASE", "rnri_exact") == 0.0
    _, recs, _ = records_of(path, boot=50, name_norm="collapse")
    assert val(recs, "BASE", "rnri_exact") == 1.0
    # the published flag overrides the recomputation on request, and the disagreement is listed in the checks
    path2 = hand_root(tmp_path, name="tam")
    tamper(path2, "rows_items.csv", lambda df: df.assign(exact=df.exact.where(~((df.arm == "BASE") & (df.scene == "s1") & (df.gid == "1")), "0")))
    T, cfg = tables_of(path2)
    chk = {c["id"]: c for c in T.checks}
    assert chk["exact"]["n_disagree"] == 1 and "Apple" in chk["exact"]["examples"][0]
    _, recs, _ = records_of(path2)
    assert val(recs, "BASE", "rnri_exact") == pytest.approx(7 / 12)                 # recomputed from the names
    _, recs, _ = records_of(path2, exact_source="published")
    assert val(recs, "BASE", "rnri_exact") == pytest.approx(6 / 12)                 # the published flag
    assert val(recs, "BASE", "rnri_price") == pytest.approx(9 / 12)                 # price flag as published


def test_switch_item_values_published(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "rows_items.csv", lambda df: df.assign(ape=df.ape.where(~((df.arm == "BASE") & (df.scene == "s5") & (df.gid == "1")), "25.0")))
    T, _ = tables_of(path)
    assert {c["id"]: c for c in T.checks}["ape"]["n_disagree"] == 1               # listed, but the recomputation is used
    _, recs, _ = records_of(path, boot=40)
    assert val(recs, "BASE", "vol_ape_median") == pytest.approx(20.0)             # 0 0 10 10 10 20 20 30 40 50 100 100
    _, recs, _ = records_of(path, boot=40, item_values="published")
    assert val(recs, "BASE", "vol_ape_median") == pytest.approx(22.5)             # 0 0 10 10 10 20 25 30 40 50 100 100


def test_price_is_closed_under_exact(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "rows_items.csv", lambda df: df.assign(price=df.price.where(~((df.arm == "BASE") & (df.scene == "s1") & (df.gid == "1")), "0")))
    T, _ = tables_of(path)
    chk = {c["id"]: c for c in T.checks}
    assert chk["price_ge_exact"]["n_disagree"] == 1 and chk["price_closure"]["n_disagree"] == 1
    assert T.I["BASE"]["price"][0] == 1.0                      # exact implies price (3.3 M9)


def test_switch_found_only_clusters(tmp_path):
    path = hand_root(tmp_path)
    _, recs, _ = records_of(path, boot=80)
    r = pick(recs, "3.2 M6", "BASE", "all", "signed_found_median")
    assert (r["n_scenes"], r["n_items"]) == (6, 10) and r["value"] == pytest.approx(5.0)
    _, recs, _ = records_of(path, boot=80, found_only_clusters="nonempty")
    r = pick(recs, "3.2 M6", "BASE", "all", "signed_found_median")
    assert (r["n_scenes"], r["n_items"]) == (5, 10) and r["value"] == pytest.approx(5.0)   # s2 holds no found BASE item
    r = pick(recs, "3.2 M6", "FROZEN1", "all", "signed_found_median")
    assert r["n_scenes"] == 5                                                  # the crashed scene s3 holds none


def test_switch_mass_suspect_source_and_item_kcal_scope(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "rows_scenes.csv", lambda df: df.assign(any_mass_suspect=df.any_mass_suspect.where(df.scene != "s5", "0"),
                                                         kcal_pop=df.kcal_pop.where(df.scene != "s5", "1")))
    T, _ = tables_of(path)
    assert T.kcal_pop.tolist() == [True, True, True, True, True, False]          # the published scene flag says s5 is clean
    T, _ = tables_of(path, mass_suspect_source="items")
    assert T.kcal_pop.tolist() == [True, True, True, True, False, False]         # the items of s5 are flagged mass_suspect
    # per-item kcal APE: all non-suspect items (default) against the kcal-population scenes only
    p2 = hand_root(tmp_path, name="h2")
    _, recs, _ = records_of(p2, boot=50)
    assert val(recs, "BASE", "kcal_item_ape_mean") == pytest.approx(27.0)
    _, recs, _ = records_of(p2, boot=50, item_kcal_scope="kcal_pop")
    # s1..s4 items: 10 20 30 | 100 (missed) | 0 50 | 10 10 -> mean 230 / 8
    assert val(recs, "BASE", "kcal_item_ape_mean") == pytest.approx(230 / 8)
    assert val(recs, "BASE", "kcal_item_ape_median") == pytest.approx(15.0)


def test_switch_missed_share_basis_changes_harm_criterion_4(tmp_path):
    # 100 scenes: the 8 crashed FROZEN1 scenes hold one item each, the others ten
    spec = {"BASE": dict(v=lambda i, g: 110), "FROZEN1": dict(v=lambda i, g: 105, crash=lambda i: i < 8)}
    path = generic_root(str(tmp_path / "m"), 100, spec, per_scene=lambda i: 1 if i < 8 else 10)
    _, recs, s = records_of(path, boot=300)
    assert val(recs, "C1: FROZEN1 - BASE", "missed_share_scenes_delta", section="2.2") == pytest.approx(0.08)
    assert val(recs, "C1: FROZEN1 - BASE", "missed_share_items_delta", section="2.2") == pytest.approx(8 / 928)
    assert any(f.startswith("4 ") for f in s["harm"]["FROZEN1"])                   # mean over scenes: +8 pp
    _, recs, s = records_of(path, boot=300, missed_share_basis="items")
    assert not any(f.startswith("4 ") for f in s["harm"]["FROZEN1"])               # pooled: +0.9 pp
    assert any(f.startswith("6 ") for f in s["harm"]["FROZEN1"])                   # the crash share is +8 pp either way


# ----------------------------------------------------------------------
# section 5: sensitivity rows (manifest columns present)
# ----------------------------------------------------------------------
MANIFEST = {
    ("s1", 1): (True, False, "mesh_weld", True), ("s1", 2): (True, False, "mesh_weld", True), ("s1", 3): (True, False, "mesh_weld", True),
    ("s2", 1): (False, True, "mesh_repaired_meshfix", True),
    ("s3", 1): (True, False, "mesh_weld", True), ("s3", 2): (False, False, "mesh_weld", True),
    ("s4", 1): (False, False, "mesh_repaired_meshfix", True), ("s4", 2): (False, True, "mesh_weld", True),
    ("s5", 1): (True, False, "mesh_weld", False), ("s5", 2): (True, False, "mesh_weld", False),
    ("s6", 1): (True, False, "mesh_weld", False), ("s6", 2): (False, False, "mesh_weld", False),
}


def manifest_root(tmp_path, name="man"):
    extra = {k: dict(family_fresh=str(v[0]), mesh_in_old_pool=str(v[1]), volume_source=v[2], identity_exact=str(v[3]))
             for k, v in MANIFEST.items()}
    return hand_root(tmp_path, name=name, item_extra=extra, extra_cols=("identity_exact",))


def test_sensitivity_rows_by_hand(tmp_path):
    T, recs, s = records_of(manifest_root(tmp_path), boot=120)
    assert T.has_fresh and T.has_old and T.has_vsrc and T.has_identity
    assert not any("FAILED" in n for n in s["notes"])
    exp = {  # subset: (n scenes, n items, BASE median, FROZEN1 median, delta)
        "S3_fresh_families": (4, 7, 20.0, 5.0, -15.0),
        "S3_seen_families": (4, 5, 40.0, 20.0, -20.0),
        "S4_scenes_without_old_pool_mesh": (4, 9, 20.0, 15.0, -5.0),
        "S5_convex_items": (5, 7, 20.0, 15.0, -5.0),
        "S5_concave_items": (5, 5, 20.0, 10.0, -10.0),
        "S6_recipe_v1": (3, 6, 25.0, 17.5, -7.5),
        "S6_recipe_v2": (3, 6, 15.0, 5.0, -10.0),
        "S8_scenes_with_repaired_mesh_item": (2, 3, 10.0, 10.0, 0.0),
        "S8_welded_only_scenes": (4, 9, 20.0, 15.0, -5.0),
        "S11_identity_bit_exact_scenes": (4, 8, 15.0, 12.5, -2.5),
        "S11_identity_roundoff_only_scenes": (2, 4, 30.0, 10.0, -20.0),
    }
    for subset, (ns, ni, b, f, d) in exp.items():
        rb = [r for r in recs if r["subset"] == subset and r["arm_or_contrast"] == "BASE" and r["statistic"] == "vol_ape_median"]
        rf = [r for r in recs if r["subset"] == subset and r["arm_or_contrast"] == "FROZEN1" and r["statistic"] == "vol_ape_median"]
        rd = [r for r in recs if r["subset"] == subset and r["arm_or_contrast"].startswith("C1") and r["statistic"] == "vol_ape_median_delta"]
        assert len(rb) == len(rf) == len(rd) == 1, subset
        assert rb[0]["value"] == pytest.approx(b, abs=1e-9), subset
        assert rf[0]["value"] == pytest.approx(f, abs=1e-9), subset
        assert rd[0]["value"] == pytest.approx(d, abs=1e-9), subset
        assert (rd[0]["n_scenes"], rd[0]["n_items"]) == (ns, ni), subset
    # S7: per-plate kcal on every kcal_ok scene (s1..s5, mass_suspect included): BASE 25, FROZEN1 20
    rs = [r for r in recs if r["subset"] == "S7_kcal_ok_scenes_incl_mass_suspect"]
    got = {(r["arm_or_contrast"].split(" ")[0], r["statistic"]): r for r in rs}
    assert got[("BASE", "kcal_scan_ape_median")]["value"] == pytest.approx(25.0)
    assert got[("FROZEN1", "kcal_scan_ape_median")]["value"] == pytest.approx(20.0)
    assert got[("C1:", "kcal_scan_ape_median_delta")]["value"] == pytest.approx(-5.0)
    assert got[("C1:", "kcal_scan_ape_median_delta")]["n_scenes"] == 5
    # S4 under the other reading of unset flags: every flag is set here, so the same scenes qualify and the same row results
    _, recs_x, _ = records_of(manifest_root(tmp_path, name="man_x"), boot=120, s4_unknown="exclude")
    s4a = [r for r in recs if r["subset"] == "S4_scenes_without_old_pool_mesh"]
    s4b = [r for r in recs_x if r["subset"] == "S4_scenes_without_old_pool_mesh"]
    assert len(s4a) == len(s4b) == 3 and [(r["value"], r["n_scenes"]) for r in s4a] == [(r["value"], r["n_scenes"]) for r in s4b]
    # S3 family status, counts only
    cnt = {r["subset"]: r["value"] for r in recs if r["section"] == "5 S3" and r["statistic"] == "n_scenes"}
    assert cnt == {"family_status=fresh_only": 2.0, "family_status=mixed": 2.0, "family_status=seen_only": 2.0}


def test_sensitivity_rows_skipped_when_the_manifest_is_empty(tmp_path):
    T, recs, s = records_of(hand_root(tmp_path), boot=50)           # DEV-like: family_fresh, mesh_in_old_pool, volume_source empty
    subsets = {r["subset"] for r in recs}
    assert not any(x.startswith(("S3_", "S8_", "S11_")) for x in subsets)
    assert {"S5_convex_items", "S6_recipe_v1", "S7_kcal_ok_scenes_incl_mass_suspect"} <= subsets
    for tag in ("S3", "S8", "S11"):
        assert any(n.startswith(tag + " not computed") for n in s["notes"]), tag
    # S4 (A28): an unset flag is not true, so every scene qualifies and the row equals the primary contrast
    s4 = [r for r in recs if r["subset"] == "S4_scenes_without_old_pool_mesh" and r["statistic"] == "vol_ape_median_delta"][0]
    c1 = pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "vol_ape_median_delta")
    assert (s4["value"], s4["ci_low"], s4["ci_high"], s4["n_scenes"], s4["n_items"]) == (c1["value"], c1["ci_low"], c1["ci_high"], 6, 12)
    assert any(n.startswith("S4: mesh_in_old_pool is empty") for n in s["notes"])
    # the alternative reading leaves such scenes out (and then S4 cannot be computed without a manifest)
    _, recs2, s2 = records_of(hand_root(tmp_path, name="h2"), boot=50, s4_unknown="exclude")
    assert not any(r["subset"].startswith("S4_") for r in recs2)
    assert any(n.startswith("S4 not computed") for n in s2["notes"])


def test_strict_comparisons_by_default_and_the_tie_tolerance_switch(tmp_path):
    # BASE predicts 110 / 90 (APE 10.000000000000009 / 9.999999999999998: equal as numbers, unequal as floats) and, for
    # the third item, the same volume as FROZEN1 (an exact tie)
    spec = {"BASE": dict(v=lambda i, g: 110 if g == 1 else (90 if g == 2 else 120)),
            "FROZEN1": dict(v=lambda i, g: 90 if g == 1 else (110 if g == 2 else 120))}
    path = generic_root(str(tmp_path / "t"), 4, spec, per_scene=3)
    _, recs, _ = records_of(path, boot=30)                                 # strict: g=1 'improved', g=2 'worse', g=3 tied
    c1 = "C1: FROZEN1 - BASE"
    assert val(recs, c1, "share_items_improved", section="3.5") == pytest.approx(1 / 3)
    assert val(recs, c1, "share_items_worse", section="3.5") == pytest.approx(1 / 3)
    assert val(recs, c1, "share_items_tied", section="3.5") == pytest.approx(1 / 3)
    assert val(recs, "BASE", "ape_le10_share") == pytest.approx(1 / 3)      # 10.000000000000009 is not <= 10, 9.999999999999998 is
    _, recs, _ = records_of(path, boot=30, tie_tol=1e-9)                    # tolerant: float noise is a tie, <= 10 holds for both
    assert val(recs, c1, "share_items_improved", section="3.5") == 0.0
    assert val(recs, c1, "share_items_worse", section="3.5") == 0.0
    assert val(recs, c1, "share_items_tied", section="3.5") == 1.0
    assert val(recs, "BASE", "ape_le10_share") == pytest.approx(2 / 3)
    assert pb.Cfg().tie_tol == 0.0


def test_variant_roots_s1_s2_and_s9(tmp_path):
    main = generic_root(str(tmp_path / "main"), 20, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)})
    # variant root: only 10 of the scenes, both arms present; a scene with one arm only (s019) is left out
    var = generic_root(str(tmp_path / "v1"), 10, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 108)}, variant="v3b_nom")
    s9 = generic_root(str(tmp_path / "s9"), 7, {"BASE": dict(v=lambda i, g: 180)}, prefix="x")
    cfg = pb.Cfg(boot=100)
    T = pb.build_tables(pb.Root(main), cfg)
    V = pb.build_tables(pb.Root(var), cfg, restrict_arms=("BASE", "FROZEN1"))
    S9 = pb.build_tables(pb.Root(s9), cfg, restrict_arms=("BASE",))
    recs, summ = pb.score_root(T, cfg, pb.Engine(100, 0), variants=[V], s9=S9)
    assert not any("FAILED" in n for n in summ["notes"])
    v = lambda arm, stat, subset, sec: [r for r in recs if r["section"] == sec and r["arm_or_contrast"] == arm and r["subset"] == subset and r["statistic"] == stat]
    sub = "S1_v3b_nom_scenes_with_both_arms"
    assert v("BASE [v3b_nom]", "vol_ape_median", sub, "5 S1")[0]["value"] == pytest.approx(50.0)
    assert v("FROZEN1 [v3b_nom]", "vol_ape_median", sub, "5 S1")[0]["value"] == pytest.approx(8.0)
    d = v("C1: FROZEN1 - BASE [v3b_nom]", "vol_ape_median_delta", sub, "5 S1")[0]
    assert d["value"] == pytest.approx(-42.0) and (d["n_scenes"], d["n_items"]) == (10, 20)
    same = "S1_iphone_v2_numbers_of_the_same_scenes"            # the main root restricted to the variant's scenes
    d = v("C1: FROZEN1 - BASE [iphone_v2]", "vol_ape_median_delta", same, "5 S1")[0]
    assert d["value"] == pytest.approx(-45.0) and (d["n_scenes"], d["n_items"]) == (10, 20)
    # S9: BASE on the excluded scenes (APE 80) against BASE on the included ones (APE 50); unpaired, resampled independently
    r = v("S9 - included: BASE", "vol_ape_median_delta", "S9_excluded_vs_included", "5 S9")[0]
    assert r["value"] == pytest.approx(30.0) and r["ci_low"] == pytest.approx(30.0) and r["ci_high"] == pytest.approx(30.0)
    assert v("BASE", "vol_ape_median", "S9_excluded_scenes", "5 S9")[0]["n_scenes"] == 7


def test_cli_variant_and_s9_arguments(tmp_path):
    main = generic_root(str(tmp_path / "main"), 12, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)})
    v1 = generic_root(str(tmp_path / "a"), 6, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 108)})   # variant column says iphone_v2 ...
    v2 = generic_root(str(tmp_path / "b"), 5, {"BASE": dict(v=lambda i, g: 160), "FROZEN1": dict(v=lambda i, g: 112)}, variant="v3b_high")
    s9 = generic_root(str(tmp_path / "c"), 4, {"BASE": dict(v=lambda i, g: 190)}, prefix="y")
    out = tmp_path / "o"
    rc = pb.main(["--rows", main, "--out", str(out), "--boot", "40", "--variant-rows", "v3b_nom=" + v1, "--variant-rows", v2,
                  "--s9-rows", s9, "--label", "S1-S2-S9"])
    assert rc == 0
    js = _strict_json(str(out / "blind.json"))
    secs = {(r["section"], r["subset"]) for r in js["records"]}
    assert ("5 S1", "S1_v3b_nom_scenes_with_both_arms") in secs       # NAME=DIR overrides the variant column
    assert ("5 S2", "S2_v3b_high_scenes_with_both_arms") in secs      # the variant column of the directory is used
    assert ("5 S9", "S9_excluded_vs_included") in secs
    d = [r for r in js["records"] if r["subset"] == "S2_v3b_high_scenes_with_both_arms" and r["statistic"] == "vol_ape_median_delta"][0]
    assert d["value"] == pytest.approx(12.0 - 60.0) and d["n_scenes"] == 5
    d = [r for r in js["records"] if r["subset"] == "S9_excluded_vs_included"][0]
    assert d["value"] == pytest.approx(90.0 - 50.0)


def test_variant_rows_missing_an_arm_scene_are_left_out(tmp_path):
    base_only = {"BASE": dict(v=lambda i, g: 150)}
    var = generic_root(str(tmp_path / "v"), 5, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)}, variant="v3b_high")
    tamper(var, "rows_scenes.csv", lambda df: df[~((df.arm == "FROZEN1") & (df.scene == "s004"))])
    tamper(var, "rows_items.csv", lambda df: df[~((df.arm == "FROZEN1") & (df.scene == "s004"))])
    V = pb.build_tables(pb.Root(var), pb.Cfg(), restrict_arms=("BASE", "FROZEN1"))
    assert V.S == 4 and V.dropped_variant == ["s004"] and not V.synth_cells       # not a crash row: the variant has no such cell
    assert pb.Root(var).variant == "v3b_high"
    # a variant root that lacks BASE altogether cannot make an S row
    only = generic_root(str(tmp_path / "w"), 3, {"FROZEN1": dict(v=lambda i, g: 105)}, variant="v3b_nom")
    with pytest.raises(pb.ScoreError):
        pb.build_tables(pb.Root(only), pb.Cfg(), restrict_arms=("BASE", "FROZEN1"))
    del base_only


# ----------------------------------------------------------------------
# extra volume share (B9.2), family clustering (B2), contrast plumbing
# ----------------------------------------------------------------------
def test_extra_volume_share_derived_from_the_rows(tmp_path):
    T, recs, _ = records_of(hand_root(tmp_path), boot=50)
    # BASE kept volume K = (1 + tot_v_sgn / 100) sum V_g: s1 0 | s2 K = 70, extras 70 -> 1 | s3 0 | s4 40 / 220 | s5 0 | s6 10 / 250
    assert val(recs, "BASE", "extra_volume_share_mean") == pytest.approx((1 + 40 / 220 + 10 / 250) / 6)
    # FROZEN1: s3 is a crash cell (not defined); s5 holds one extra of volume 10 in K = 240
    assert val(recs, "FROZEN1", "extra_volume_share_mean") == pytest.approx((10 / 240) / 5)
    r = pick(recs, "B9.2", "FROZEN1", "all", "extra_volume_share_mean")
    assert r["n_scenes"] == 5 and "derived" in r["note"]
    # a published column is used when present and checked against the rows
    path = hand_root(tmp_path, name="pub")
    tamper(path, "rows_scenes.csv", lambda df: df.assign(extra_vol_share=df.extras.map(lambda e: "0.5" if e not in ("0",) else "0.0")))
    T2, _ = tables_of(path)
    chk = {c["id"]: c for c in T2.checks}
    assert chk["extra_vol_share"]["n_disagree"] >= 1
    _, recs2, _ = records_of(path, boot=50)
    assert pick(recs2, "B9.2", "BASE", "all", "extra_volume_share_mean")["note"].startswith("source: published")


def test_family_clustered_interval_matches_naive(tmp_path):
    spec = {"BASE": dict(v=lambda i, g: 100 + 7 * ((i * 5 + g * 3) % 11)), "FROZEN1": dict(v=lambda i, g: 100 + 3 * ((i * 2 + g) % 7))}
    path = generic_root(str(tmp_path / "f"), 30, spec, per_scene=3, family=lambda i, g: f"fam{(i * 2 + g) % 11}")
    T, recs, _ = records_of(path, boot=200, seed=2)
    fam = T.master.family.to_numpy()
    code = {f: k for k, f in enumerate(sorted(set(fam)))}
    clf = np.array([code[f] for f in fam])
    bb, ff = T.I["BASE"]["ape"], T.I["FROZEN1"]["ape"]
    d = _naive(bb, clf, 11, lambda s: np.median(ff[s]) - np.median(bb[s]), 200, 2)
    r = pick(recs, "B2 C1", "C1: FROZEN1 - BASE", "all/family-clustered", "vol_ape_median_delta__family_clustered")
    assert (r["ci_low"], r["ci_high"]) == tuple(np.percentile(d, [2.5, 97.5])) and r["p_boot"] == pb.boot_pvalue(d)
    assert r["n_scenes"] == 11 and r["n_items"] == 90 and r["value"] == pytest.approx(np.median(ff) - np.median(bb))
    # the scene-clustered interval of the same statistic uses the scene draws
    ds = _naive(bb, T.item_scene, 30, lambda s: np.median(ff[s]) - np.median(bb[s]), 200, 2)
    r = pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "vol_ape_median_delta")
    assert (r["ci_low"], r["ci_high"]) == tuple(np.percentile(ds, [2.5, 97.5]))
    # single-arm family interval and the RNRI differences exist as well
    pick(recs, "B2", "BASE", "all/family-clustered", "vol_ape_median__family_clustered")
    pick(recs, "B2 C1", "C1: FROZEN1 - BASE", "all/family-clustered", "rnri_price_delta__family_clustered")
    # no family-clustered interval is made when the switch is off
    _, recs, _ = records_of(path, boot=50, family=False)
    assert not [r for r in recs if "family" in r["statistic"]]


def test_contrast_plumbing_with_exact_copies(tmp_path):
    # arms built as exact copies make the contrasts equal by construction:
    # SEG = GTM_T2 = ORN_T2 = FROZEN1, CAP = NAM8 = GTM_T0 = ORN_T0 = BASE
    arms = [("BASE", BASE, EXTRAS_BASE), ("CAP", BASE, EXTRAS_BASE), ("SEG", FROZEN, EXTRAS_FROZEN),
            ("FROZEN1", FROZEN, EXTRAS_FROZEN), ("NAM8", BASE, EXTRAS_BASE), ("GTM_T0", BASE, EXTRAS_BASE),
            ("GTM_T2", FROZEN, EXTRAS_FROZEN), ("ORN_T0", BASE, EXTRAS_BASE), ("ORN_T2", FROZEN, EXTRAS_FROZEN)]
    path = write_root(str(tmp_path / "copies"), arms)
    T, recs, s = records_of(path, boot=300, seed=4)
    assert T.arms == ["BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]
    names = {"C1": "C1: FROZEN1 - BASE", "C3": "C3: SEG - BASE", "C4": "C4: FROZEN1 - CAP", "C6": "C6: GTM_T2 - GTM_T0",
             "C7": "C7: FROZEN1 - NAM8"}
    for m in pb.CONTRAST_METRICS:
        base_rec = [r for r in recs if r["arm_or_contrast"] == names["C1"] and r["statistic"] == m + "_delta" and r["section"].startswith("2.2")]
        assert len(base_rec) == 1, m
        for c in ("C3", "C4", "C6", "C7"):
            other = [r for r in recs if r["arm_or_contrast"] == names[c] and r["statistic"] == m + "_delta" and r["section"].startswith("2.2")]
            assert len(other) == 1, (c, m)
            for k in ("value", "ci_low", "ci_high", "p_boot", "n_scenes", "n_items"):
                assert other[0][k] == base_rec[0][k], (c, m, k)
    for cz in ("C2: CAP - BASE", "C5: FROZEN1 - SEG"):          # identical arms: zero difference, interval [0, 0], p = 1
        r = pick(recs, "2.2", cz, "all", "vol_ape_median_delta")
        assert (r["value"], r["ci_low"], r["ci_high"], r["p_boot"]) == (0.0, 0.0, 0.0, 1.0)
    r = pick(recs, "2.2 / 3.5 C8", "C8: (FROZEN1 - SEG) - (CAP - BASE)", "all", "vol_ape_median_interaction")
    assert (r["value"], r["ci_low"], r["ci_high"]) == (0.0, 0.0, 0.0)
    H = s["H"]
    # each hypothesis reads its own contrast: H2 = C6, H3a = C3, H3b = C3, H4 = C7, H5 = C1 (kcal)
    assert H["H2"]["est"] == pytest.approx(-7.5) and H["H3b"]["est"] == pytest.approx(-7.5)
    assert H["H3a"]["est"] == pytest.approx(1 / 12) and H["H4"]["est"] == pytest.approx(1 / 12)
    assert H["H5"]["est"] == pytest.approx(-5.0)
    assert H["H4"]["exact_est"] == pytest.approx(0.25)
    # Holm over the four raw bootstrap p-values
    raw = [H[h]["p_boot"] for h in ("H2", "H3a", "H4", "H5")]
    order = sorted(range(4), key=lambda i: raw[i])
    run, want = 0.0, [0.0] * 4
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (4 - rank) * raw[i]))
        want[i] = run
    assert [H[h]["p_holm"] for h in ("H2", "H3a", "H4", "H5")] == pytest.approx(want)
    # nothing is declared SUPPORTED unless the adjusted p is below 0.05 and the sign is right
    for h, direction in (("H2", -1), ("H3a", 1), ("H4", 1), ("H5", -1)):
        ok = H[h]["p_holm"] < 0.05 and H[h]["est"] * direction > 0
        assert (H[h]["label"].startswith("SUPPORTED")) == ok, h
    # wiring on non-degenerate intervals (the HAND list has real variance): labels, harm flags and admissions are
    # recomputed from the published records with the registered rules; swapping L and U anywhere would show
    cn = dict(names, C2="C2: CAP - BASE", C5="C5: FROZEN1 - SEG")

    def rec_of(c, stat, subset="all"):
        sec = "2.2"
        return pick(recs, sec, cn[c], subset, stat + "_delta")

    def tri(c, stat, subset="all"):
        r = rec_of(c, stat, subset)
        return (r["value"], r["ci_low"], r["ci_high"])

    r1 = rec_of("C1", "vol_ape_median")
    assert H["H1"]["label"] == pb.label_h1(r1["ci_low"], r1["ci_high"], 6)
    assert H["H3b"]["label"] == pb.label_h3b(rec_of("C3", "vol_ape_median")["ci_high"])
    assert r1["ci_low"] < 0 < r1["ci_high"] or r1["ci_high"] < 0 or r1["ci_low"] > 0       # an interval, not a point
    assert r1["ci_low"] != r1["ci_high"]
    for arm, c in (("FROZEN1", "C1"), ("CAP", "C2"), ("SEG", "C3")):
        want = pb.harm_flags(dict(vol=tri(c, "vol_ape_median"), kcal=tri(c, "kcal_scan_ape_median", "kcal_pop"),
                                  rnri=tri(c, "rnri_price"), missed=tri(c, "missed_share_scenes"),
                                  extras=tri(c, "extras_per_scene"), crash=rec_of(c, "crash_share")["value"]))
        assert s["harm"][arm] == want, arm
    want_cap = pb.admit_cap(rec_of("C2", "vol_ape_median")["ci_high"], s["harm"]["CAP"])
    want_seg = pb.admit_seg(H["H3a"]["label"], H["H3b"]["label"], rec_of("C3", "kcal_scan_ape_median", "kcal_pop")["ci_high"], s["harm"]["SEG"])
    assert s["candidates"]["CAP"]["admitted"] == want_cap and s["candidates"]["SEG"]["admitted"] == want_seg
    # B2: the sign classes of the two H1 intervals are those of the published records
    rf = pick(recs, "B2 C1", cn["C1"], "all/family-clustered", "vol_ape_median_delta__family_clustered")
    assert H["H1"]["sign_class"] == pb.sign_class(r1["ci_low"], r1["ci_high"])
    assert H["H1"]["family_sign_class"] == pb.sign_class(rf["ci_low"], rf["ci_high"])
    assert H["H1"]["family_sign_disagrees"] == (H["H1"]["sign_class"] != H["H1"]["family_sign_class"])
    # 2.1: GTM / ORN rows are diagnostics, labelled so in every table
    diag = [r for r in recs if r.get("diagnostic")]
    assert diag and all(any(a in r["arm_or_contrast"] for a in ("GTM_", "ORN_")) or r["arm_or_contrast"] == "H2" for r in diag)
    assert any(r["arm_or_contrast"] == "GTM_T0" for r in diag) and any(r["arm_or_contrast"].startswith("C6") for r in diag)
    assert not any(r.get("diagnostic") for r in recs if r["arm_or_contrast"] in ("BASE", "FROZEN1", "C1: FROZEN1 - BASE"))


def test_sign_class():
    assert pb.sign_class(-3, -0.1) == "negative" and pb.sign_class(0.1, 3) == "positive"
    assert pb.sign_class(-1, 1) == "undetermined" and pb.sign_class(0.0, 3) == "undetermined" and pb.sign_class(-3, 0.0) == "undetermined"
    assert pb.sign_class(float("nan"), 1) == "n/a"


# ----------------------------------------------------------------------
# command line, outputs, assertions, statuses
# ----------------------------------------------------------------------
def _strict_json(path):
    def bad(c):
        raise ValueError("non-finite constant " + c)
    with open(path) as fh:
        return json.loads(fh.read(), parse_constant=bad)


def test_cli_end_to_end_is_deterministic_and_well_formed(tmp_path):
    path = manifest_root(tmp_path)
    args = ["--rows", path, "--boot", "200", "--seed", "3"]
    assert pb.main(args + ["--out", str(tmp_path / "o1")]) == 0
    assert pb.main(args + ["--out", str(tmp_path / "o2")]) == 0
    for fn in ("blind.json", "blind.md"):
        assert (tmp_path / "o1" / fn).read_bytes() == (tmp_path / "o2" / fn).read_bytes()
    js = _strict_json(str(tmp_path / "o1" / "blind.json"))
    assert set(js) == {"meta", "summary", "records"}
    need = {"quantity_id", "section", "arm_or_contrast", "subset", "statistic", "value", "ci_low", "ci_high", "n_scenes", "n_items"}
    ids = [r["quantity_id"] for r in js["records"]]
    assert len(ids) == len(set(ids)) and all(need <= set(r) for r in js["records"])
    assert js["meta"]["seed"] == 3 and js["meta"]["B"] == 200 and js["meta"]["n_scenes"] == 6
    assert {a["id"] for a in js["meta"]["ambiguities"]} >= {"A01", "A06", "A20"}
    assert js["summary"]["H"]["H1"]["est"] == pytest.approx(-7.5)
    md = (tmp_path / "o1" / "blind.md").read_text()
    for token in ("## Hypotheses", "UNDERPOWERED", "## All quantities", "## Data checks", "| H1 |", "vol_ape_median_delta"):
        assert token in md, token
    # another seed: same point estimates, different interval ends allowed
    assert pb.main(["--rows", path, "--boot", "200", "--seed", "4", "--out", str(tmp_path / "o3")]) == 0
    j3 = _strict_json(str(tmp_path / "o3" / "blind.json"))
    for a, b in zip(js["records"], j3["records"]):
        assert a["quantity_id"] == b["quantity_id"]
        if isinstance(a["value"], float) and not a["statistic"].startswith(("p_", "ci_")):
            assert a["value"] == pytest.approx(b["value"], abs=1e-12)


def test_assertion_failures_print_no_metric(tmp_path, capsys):
    path = hand_root(tmp_path)
    tamper(path, "rows_items.csv", lambda df: df.assign(V_g=df.V_g.where(~((df.arm == "FROZEN1") & (df.scene == "s1") & (df.gid == "1")), "101.0")))
    out = tmp_path / "o"
    assert pb.main(["--rows", path, "--out", str(out), "--boot", "50"]) == 2
    err = capsys.readouterr()
    assert "ASSERTION FAILED" in err.err and "V_g" in err.err and not out.exists() and "H1" not in err.out
    # --force goes on and keeps the failure in the notes
    assert pb.main(["--rows", path, "--out", str(out), "--boot", "50", "--force"]) == 0
    js = _strict_json(str(out / "blind.json"))
    assert any("data assertion overridden" in n for n in js["summary"]["notes"])


def test_duplicate_rows_and_unknown_status_are_assertions(tmp_path, capsys):
    p1 = hand_root(tmp_path, name="d1")
    tamper(p1, "rows_items.csv", lambda df: pd.concat([df, df.iloc[[0]]], ignore_index=True))
    assert pb.main(["--rows", p1, "--out", str(tmp_path / "o1"), "--boot", "20"]) == 2
    assert "repeat" in capsys.readouterr().err
    p2 = hand_root(tmp_path, name="d2")
    tamper(p2, "rows_scenes.csv", lambda df: df.assign(status=df.status.where(~((df.arm == "BASE") & (df.scene == "s1")), "weird")))
    assert pb.main(["--rows", p2, "--out", str(tmp_path / "o2"), "--boot", "20"]) == 2
    assert "unknown status" in capsys.readouterr().err
    p3 = hand_root(tmp_path, name="d3")
    tamper(p3, "rows_scenes.csv", lambda df: df[~((df.arm == "BASE") & (df.scene == "s1"))])
    assert pb.main(["--rows", p3, "--out", str(tmp_path / "o3"), "--boot", "20"]) == 2       # items without a scene row
    assert "no rows_scenes row" in capsys.readouterr().err
    with pytest.raises(pb.ScoreError):
        pb.Root(str(tmp_path / "nothing_here"))


def test_infra_rerun_ok_is_not_a_crash(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "rows_scenes.csv", lambda df: df.assign(status=df.status.where(~((df.arm == "FROZEN1") & (df.scene == "s3")), "infra_rerun_ok")))
    T, recs, _ = records_of(path, boot=50)
    assert val(recs, "FROZEN1", "crashed_scenes") == 0.0 and val(recs, "FROZEN1", "infra_rerun_ok_cells") == 1.0
    assert val(recs, "FROZEN1", "crash_share") == 0.0
    # and the crash_rows.csv cross-check lists the disagreement is absent (the cell is still non-ok there)
    assert not [c for c in T.checks if c["id"] == "crash_rows_csv" and c["n_disagree"]]


def test_crash_rows_csv_cross_check(tmp_path):
    path = hand_root(tmp_path)
    tamper(path, "crash_rows.csv", lambda df: df.iloc[0:0])
    T, _ = tables_of(path)
    assert [c for c in T.checks if c["id"] == "crash_rows_csv"][0]["n_disagree"] == 1


def test_loader_edge_cases(tmp_path, capsys):
    # items.csv is used when rows_items.csv is absent; a root of two arms only runs and tests nothing else
    spec = {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)}
    path = generic_root(str(tmp_path / "two"), 5, spec)
    os.rename(os.path.join(path, "rows_items.csv"), os.path.join(path, "items.csv"))
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "30"]) == 0
    js = _strict_json(str(tmp_path / "o" / "blind.json"))
    assert js["meta"]["arms"] == ["BASE", "FROZEN1"] and js["summary"]["H"]["H1"]["est"] == pytest.approx(-45.0)
    assert js["summary"]["H"]["H2"]["label"] == "NOT TESTED" and js["summary"]["ship"] == "FROZEN1"
    # a found row without a volume is an assertion, not a silent zero
    p2 = generic_root(str(tmp_path / "nov"), 3, spec)
    tamper(p2, "rows_items.csv", lambda df: df.assign(V_hat=df.V_hat.where(~((df.arm == "BASE") & (df.scene == "s000") & (df.gid == "1")), "")))
    assert pb.main(["--rows", p2, "--out", str(tmp_path / "o2"), "--boot", "30"]) == 2
    assert "without a usable V_hat" in capsys.readouterr().err
    # one root = one variant
    p3 = generic_root(str(tmp_path / "mix"), 3, spec)
    tamper(p3, "rows_items.csv", lambda df: df.assign(variant=df.variant.where(df.arm != "FROZEN1", "v3b_nom")))
    with pytest.raises(pb.ScoreError):
        pb.Root(p3)
    # scenes of rows_scenes without any scored item are left out and noted
    p4 = generic_root(str(tmp_path / "empty"), 3, spec)
    tamper(p4, "rows_scenes.csv", lambda df: pd.concat([df, pd.DataFrame([dict(df.iloc[0].to_dict(), scene="s999")])], ignore_index=True))
    T, recs, s = records_of(p4, boot=30)
    assert T.S == 3 and T.no_item_scenes == ["s999"] and any("no scored GT item" in w for w in T.warns)
    assert val(recs, "list", "N_scenes", section="6.4") == 3.0


def test_randomized_cross_check_against_a_naive_recomputation(tmp_path):
    # random list with missed items and a crash cell; the reference reads the published columns of the CSV files
    # with plain loops (no engine, no master table) and one fresh default_rng(seed) per statistic
    rs = np.random.RandomState(123)
    n, k = 40, 3
    miss_b, miss_f = rs.rand(n, k) < 0.10, rs.rand(n, k) < 0.05
    crash_f = rs.rand(n) < 0.06
    vb, vf = 100 + rs.randint(-60, 80, (n, k)), 100 + rs.randint(-30, 50, (n, k))
    right_b, right_f = rs.rand(n, k) < 0.5, rs.rand(n, k) < 0.8
    spec = {
        "BASE": dict(v=lambda i, g: None if miss_b[i, g - 1] else int(vb[i, g - 1]),
                     name=lambda i, g: f"food{g}" if right_b[i, g - 1] else "wrong"),
        "FROZEN1": dict(v=lambda i, g: None if miss_f[i, g - 1] else int(vf[i, g - 1]),
                        name=lambda i, g: f"food{g}" if right_f[i, g - 1] else "wrong", crash=lambda i: bool(crash_f[i])),
    }
    path = generic_root(str(tmp_path / "r"), n, spec, per_scene=k)
    B, seed = 150, 7
    T, recs, s = records_of(path, boot=B, seed=seed)
    it = pd.read_csv(os.path.join(path, "rows_items.csv"), float_precision="round_trip")
    sc = pd.read_csv(os.path.join(path, "rows_scenes.csv"), float_precision="round_trip")
    scenes = sorted(set(it.scene))
    assert len(scenes) == n

    def boot(stat_by_scene, fn):
        # fn(list of per-scene payloads of the drawn scenes) -> number; fresh generator, scenes drawn with replacement
        g = np.random.default_rng(seed)
        out = np.empty(B)
        for b in range(B):
            idx = g.integers(0, n, n)
            out[b] = fn([stat_by_scene[i] for i in idx])
        return out

    def items_of(arm, col):
        d = it[it.arm == arm]
        return [d[d.scene == sc_][col].to_numpy(float) for sc_ in scenes]

    def scene_vals(arm, col):
        d = sc[sc.arm == arm].set_index("scene")
        return [np.array([d.loc[sc_, col]], float) for sc_ in scenes]

    def med(parts):
        return float(np.median(np.concatenate(parts)))

    def mean(parts):
        return float(np.mean(np.concatenate(parts)))

    def expect(point, dist):
        lo, hi = np.percentile(dist, [2.5, 97.5])
        return point, lo, hi, pb.boot_pvalue(dist)

    def check(rec, want, p=True):
        assert rec["value"] == pytest.approx(want[0], rel=1e-9, abs=1e-9), rec["quantity_id"]
        assert rec["ci_low"] == pytest.approx(want[1], rel=1e-9, abs=1e-9), rec["quantity_id"]
        assert rec["ci_high"] == pytest.approx(want[2], rel=1e-9, abs=1e-9), rec["quantity_id"]
        if p:
            assert rec["p_boot"] == pytest.approx(want[3], abs=1e-12), rec["quantity_id"]

    ape_b, ape_f = items_of("BASE", "ape"), items_of("FROZEN1", "ape")
    pr_b, pr_f = items_of("BASE", "price"), items_of("FROZEN1", "price")
    kb, kf = scene_vals("BASE", "tot_k_ape"), scene_vals("FROZEN1", "tot_k_ape")
    sb, sf = scene_vals("BASE", "tot_v_ape"), scene_vals("FROZEN1", "tot_v_ape")
    miss_sb, miss_sf = scene_vals("BASE", "missed_share"), scene_vals("FROZEN1", "missed_share")
    crash_sf = [np.array([float(sc[(sc.arm == "FROZEN1") & (sc.scene == x)].status.iloc[0] == "pipeline_failure")]) for x in scenes]
    zero = [np.array([0.0])] * n
    pair = [(a, b_) for a, b_ in zip(ape_f, ape_b)]
    # C1 median strict APE
    d = boot(pair, lambda ps: med([a for a, _ in ps]) - med([b_ for _, b_ in ps]))
    point = med(ape_f) - med(ape_b)
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "vol_ape_median_delta"), expect(point, d))
    # RNRI-price difference (pooled items)
    pp = list(zip(pr_f, pr_b))
    d = boot(pp, lambda ps: mean([a for a, _ in ps]) - mean([b_ for _, b_ in ps]))
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "rnri_price_delta"), expect(mean(pr_f) - mean(pr_b), d))
    # per-plate kcal APE (kcal population = every scene here), per-scan volume APE
    kk = list(zip(kf, kb))
    d = boot(kk, lambda ps: med([a for a, _ in ps]) - med([b_ for _, b_ in ps]))
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "kcal_pop", "kcal_scan_ape_median_delta"), expect(med(kf) - med(kb), d))
    vv = list(zip(sf, sb))
    d = boot(vv, lambda ps: med([a for a, _ in ps]) - med([b_ for _, b_ in ps]))
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "scan_vol_ape_median_delta"), expect(med(sf) - med(sb), d))
    # missed share (mean over scenes) and crash share: differences of means over scenes
    mm = list(zip(miss_sf, miss_sb))
    d = boot(mm, lambda ps: mean([a for a, _ in ps]) - mean([b_ for _, b_ in ps]))
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "missed_share_scenes_delta"), expect(mean(miss_sf) - mean(miss_sb), d))
    cc = list(zip(crash_sf, zero))
    d = boot(cc, lambda ps: mean([a for a, _ in ps]) - mean([b_ for _, b_ in ps]))
    check(pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "crash_share_delta"), expect(mean(crash_sf), d))
    # single arm: median strict APE with its interval, share of APE <= 10, p90 point estimate
    d = boot(ape_b, med)
    check(pick(recs, "3.2", "BASE", "all", "vol_ape_median"), expect(med(ape_b), d), p=False)
    allb = np.concatenate(ape_b)
    assert val(recs, "BASE", "ape_le10_share") == pytest.approx(np.mean(allb <= 10))
    assert val(recs, "FROZEN1", "ape_p90") == pytest.approx(np.percentile(np.concatenate(ape_f), 90))
    assert val(recs, "FROZEN1", "crashed_scenes") == float(crash_f.sum())
    assert val(recs, "FROZEN1", "n_missed_items") == float((it[it.arm == "FROZEN1"].found == 0).sum())


@pytest.mark.parametrize("trial", range(10))
def test_fuzz_small_lists_against_a_naive_recomputation(tmp_path, trial):
    # random sizes (one scene upwards), crash cells, missed items, coarse volumes (ties), random kcal population and
    # extras; point estimates, intervals and bootstrap p-values against plain loops over the published columns
    rs = np.random.RandomState(1000 + trial)
    n = int(rs.choice([1, 2, 3, 5, 8, 20, 35]))
    k = int(rs.choice([1, 2, 3, 4]))
    pm, pc = float(rs.choice([0.0, 0.1, 0.3, 0.6])), float(rs.choice([0.0, 0.1, 0.4]))
    step = int(rs.choice([1, 10]))
    miss_b, miss_f = rs.rand(n, k) < pm, rs.rand(n, k) < pm
    crash_b, crash_f = rs.rand(n) < pc * 0.5, rs.rand(n) < pc
    vb, vf = 100 + step * rs.randint(-6, 8, (n, k)), 100 + step * rs.randint(-4, 6, (n, k))
    rb, rf = rs.rand(n, k) < 0.5, rs.rand(n, k) < 0.8
    spec = {
        "BASE": dict(v=lambda i, g: None if miss_b[i, g - 1] else int(vb[i, g - 1]),
                     name=lambda i, g: f"food{g}" if rb[i, g - 1] else "wrong", crash=lambda i: bool(crash_b[i])),
        "FROZEN1": dict(v=lambda i, g: None if miss_f[i, g - 1] else int(vf[i, g - 1]),
                        name=lambda i, g: f"food{g}" if rf[i, g - 1] else "wrong", crash=lambda i: bool(crash_f[i])),
    }
    path = generic_root(str(tmp_path / "f"), n, spec, per_scene=k)
    scn = sorted(set(pd.read_csv(os.path.join(path, "rows_scenes.csv"), dtype=str).scene))
    kok = {s: int(rs.rand() > 0.2) for s in scn}
    sus = {s: int(rs.rand() < 0.25) for s in scn}
    ext = {(a, s): int(rs.randint(0, 3)) for a in ("BASE", "FROZEN1") for s in scn}

    def mod(df):
        df = df.copy()
        df["kcal_ok"] = df.scene.map(kok).astype(str)
        df["any_mass_suspect"] = df.scene.map(sus).astype(str)
        df["kcal_pop"] = [str(int(kok[s] and not sus[s])) for s in df.scene]
        df.loc[df.kcal_ok == "0", ["tot_k_ape", "tot_k_sgn"]] = ""
        df["extras"] = [str(ext[(a, s)]) if st == "ok" else "0" for a, s, st in zip(df.arm, df.scene, df.status)]
        return df
    tamper(path, "rows_scenes.csv", mod)
    B, seed = 60, int(rs.randint(0, 4))
    cfg = pb.Cfg(boot=B, seed=seed)
    T = pb.build_tables(pb.Root(path), cfg)
    assert not T.errors
    recs, s = pb.score_root(T, cfg, pb.Engine(B, seed))
    it = pd.read_csv(os.path.join(path, "rows_items.csv"), float_precision="round_trip")
    sc = pd.read_csv(os.path.join(path, "rows_scenes.csv"), float_precision="round_trip")

    def items_of(arm, col, scenes_=scn):
        d = it[it.arm == arm]
        return [d[d.scene == x][col].to_numpy(float) for x in scenes_]

    def vals(arm, col, scenes_=scn):
        d = sc[sc.arm == arm].set_index("scene")
        return [np.array([float(d.loc[x, col])]) for x in scenes_]

    def boot(parts, fn, nn):
        g = np.random.default_rng(seed)
        out = np.empty(B)
        for b in range(B):
            idx = g.integers(0, nn, nn)
            out[b] = fn([parts[i] for i in idx])
        return out

    def med(ps):
        a = np.concatenate(ps)
        return float(np.median(a)) if a.size else np.nan

    def mean(ps):
        a = np.concatenate(ps)
        return float(np.mean(a)) if a.size else np.nan

    def get(sec, arm, subset, stat):
        r = [x for x in recs if x["section"].startswith(sec) and x["arm_or_contrast"].startswith(arm) and x["subset"] == subset and x["statistic"] == stat]
        assert len(r) == 1, (sec, arm, subset, stat, len(r))
        return r[0]

    def cmp(rec, point, dist, p=True):
        dist = dist[~np.isnan(dist)]
        lo, hi = np.percentile(dist, [2.5, 97.5])
        assert rec["value"] == pytest.approx(point, rel=1e-9, abs=1e-9), rec["quantity_id"]
        assert rec["ci_low"] == pytest.approx(lo, rel=1e-9, abs=1e-9), rec["quantity_id"]
        assert rec["ci_high"] == pytest.approx(hi, rel=1e-9, abs=1e-9), rec["quantity_id"]
        if p:
            assert rec["p_boot"] == pytest.approx(pb.boot_pvalue(dist), abs=1e-12), rec["quantity_id"]

    def paired(a, b, f, nn):
        return boot(list(zip(a, b)), lambda ps: f([x for x, _ in ps]) - f([y for _, y in ps]), nn)

    ab, af = items_of("BASE", "ape"), items_of("FROZEN1", "ape")
    cmp(get("2.2", "C1", "all", "vol_ape_median_delta"), med(af) - med(ab), paired(af, ab, med, n))
    pb_, pf_ = items_of("BASE", "price"), items_of("FROZEN1", "price")
    cmp(get("2.2", "C1", "all", "rnri_price_delta"), mean(pf_) - mean(pb_), paired(pf_, pb_, mean, n))
    sv_b, sv_f = vals("BASE", "tot_v_ape"), vals("FROZEN1", "tot_v_ape")
    cmp(get("2.2", "C1", "all", "scan_vol_ape_median_delta"), med(sv_f) - med(sv_b), paired(sv_f, sv_b, med, n))
    ms_b, ms_f = vals("BASE", "missed_share"), vals("FROZEN1", "missed_share")
    cmp(get("2.2", "C1", "all", "missed_share_scenes_delta"), mean(ms_f) - mean(ms_b), paired(ms_f, ms_b, mean, n))
    ex_b, ex_f = vals("BASE", "extras"), vals("FROZEN1", "extras")
    cmp(get("2.2", "C1", "all", "extras_per_scene_delta"), mean(ex_f) - mean(ex_b), paired(ex_f, ex_b, mean, n))
    found_b = [a[~np.isnan(a)] for a in [np.where(it[(it.arm == "BASE") & (it.scene == x)].found.to_numpy() == 1, g_, np.nan)
                                         for x, g_ in zip(scn, items_of("BASE", "signed"))]]
    if sum(a.size for a in found_b):
        cmp(get("3.2 M6", "BASE", "all", "signed_found_median"), med(found_b), boot(found_b, med, n), p=False)
    for subset, sec, scenes_ in (("kcal_pop", "2.2", [x for x in scn if kok[x] and not sus[x]]),
                                 ("S7_kcal_ok_scenes_incl_mass_suspect", "5 S7", [x for x in scn if kok[x]])):
        if scenes_:
            kb, kf = vals("BASE", "tot_k_ape", scenes_), vals("FROZEN1", "tot_k_ape", scenes_)
            cmp(get(sec, "C1", subset, "kcal_scan_ape_median_delta"), med(kf) - med(kb), paired(kf, kb, med, len(scenes_)))
    # signed error of found items: common units (found in both arms) and each arm's own found items, all scenes clustered
    fb = [it[(it.arm == "BASE") & (it.scene == x)].sort_values("gid") for x in scn]
    ff = [it[(it.arm == "FROZEN1") & (it.scene == x)].sort_values("gid") for x in scn]
    com_b = [d1.signed.to_numpy(float)[(d1.found.to_numpy() == 1) & (d2.found.to_numpy() == 1)] for d1, d2 in zip(fb, ff)]
    com_f = [d2.signed.to_numpy(float)[(d1.found.to_numpy() == 1) & (d2.found.to_numpy() == 1)] for d1, d2 in zip(fb, ff)]
    if sum(a.size for a in com_b):
        cmp(get("2.2", "C1", "all", "signed_found_median_delta"), med(com_f) - med(com_b), paired(com_f, com_b, med, n))
    own_b = [d1.signed.to_numpy(float)[d1.found.to_numpy() == 1] for d1 in fb]
    own_f = [d2.signed.to_numpy(float)[d2.found.to_numpy() == 1] for d2 in ff]
    if sum(a.size for a in own_b) and sum(a.size for a in own_f):
        cmp(get("2.2", "C1", "all", "signed_found_median_delta_ownset"), med(own_f) - med(own_b), paired(own_f, own_b, med, n))
    assert get("8.4", "FROZEN1", "all", "crashed_scenes")["value"] == float(crash_f.sum())
    assert [r for r in recs if r["statistic"] == "N_scenes_kcal_population"][0]["value"] == len([x for x in scn if kok[x] and not sus[x]])


def test_s11_sign_disagreement_is_reported_in_the_first_paragraph(tmp_path):
    # primary: FROZEN1 much better (-48); on the 3 bit-exact scenes it is worse (+20): B19.7 wants the report to say so
    spec = {"BASE": dict(v=lambda i, g: 110 if i < 3 else 150), "FROZEN1": dict(v=lambda i, g: 130 if i < 3 else 102)}
    path = generic_root(str(tmp_path / "s11"), 10, spec)
    tamper(path, "rows_items.csv", lambda df: df.assign(identity_exact=["True" if int(x[1:]) < 3 else "False" for x in df.scene]))
    T, recs, s = records_of(path, boot=100)
    assert s["H"]["H1"]["est"] == pytest.approx(-48.0)
    assert s["H"]["H1"]["s11_est"] == pytest.approx(20.0) and s["H"]["H1"]["s11_sign_disagrees"] is True
    assert "disagrees in sign" in s["s11_sign_note"]
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "100"]) == 0
    md = (tmp_path / "o" / "blind.md").read_text().splitlines()
    first = [ln for ln in md[:12] if "S11" in ln]
    assert first and "B19.7" in first[0]
    # no disagreement -> no sentence
    spec2 = {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 102)}
    p2 = generic_root(str(tmp_path / "s11b"), 10, spec2)
    tamper(p2, "rows_items.csv", lambda df: df.assign(identity_exact=["True" if int(x[1:]) < 3 else "False" for x in df.scene]))
    _, _, s2 = records_of(p2, boot=100)
    assert s2["H"]["H1"]["s11_sign_disagrees"] is False and s2["s11_sign_note"] is None


def test_exploratory_roots_print_no_label(tmp_path, capsys):
    path = generic_root(str(tmp_path / "e"), 10, {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)})
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "50", "--exploratory", "--label", "e2only"]) == 0
    out = capsys.readouterr().out
    assert "exploratory root" in out and "H1:" not in out and "ships:" not in out
    md = (tmp_path / "o" / "blind.md").read_text()
    assert "EXPLORATORY ROOT" in md and "no label (exploratory)" in md
    js = _strict_json(str(tmp_path / "o" / "blind.json"))
    labels = [r for r in js["records"] if r["section"] == "4 / 7" and "label" in r["statistic"]]
    assert labels and all("exploratory root: no label" in r["note"] for r in labels)
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o2"), "--boot", "50"]) == 0
    assert "H1: " in capsys.readouterr().out                       # the primary root prints its labels


def test_missing_columns_and_non_finite_cells_are_assertions(tmp_path, capsys):
    spec = {"BASE": dict(v=lambda i, g: 150), "FROZEN1": dict(v=lambda i, g: 105)}
    p1 = generic_root(str(tmp_path / "a"), 4, spec)
    tamper(p1, "rows_items.csv", lambda df: df.drop(columns=["price"]))
    assert pb.main(["--rows", p1, "--out", str(tmp_path / "o1"), "--boot", "20"]) == 2
    assert "price" in capsys.readouterr().err
    p2 = generic_root(str(tmp_path / "b"), 4, spec)
    tamper(p2, "rows_items.csv", lambda df: df.drop(columns=["mass_suspect"]))
    tamper(p2, "rows_scenes.csv", lambda df: df.drop(columns=["any_mass_suspect"]))
    assert pb.main(["--rows", p2, "--out", str(tmp_path / "o2"), "--boot", "20"]) == 2
    assert "kcal population" in capsys.readouterr().err
    # only one of the two sources is enough
    tamper(p2, "rows_items.csv", lambda df: df.assign(mass_suspect="0"))
    assert pb.main(["--rows", p2, "--out", str(tmp_path / "o2b"), "--boot", "20"]) == 0
    # a cell that is not a crash cell must carry its per-scan numbers (8.4: no scene leaves a denominator)
    p3 = generic_root(str(tmp_path / "c"), 4, spec)
    tamper(p3, "rows_scenes.csv", lambda df: df.assign(tot_v_ape=df.tot_v_ape.where(~((df.arm == "BASE") & (df.scene == "s001")), "")))
    assert pb.main(["--rows", p3, "--out", str(tmp_path / "o3"), "--boot", "20"]) == 2
    assert "tot_v_ape" in capsys.readouterr().err
    p4 = generic_root(str(tmp_path / "d"), 4, spec)
    tamper(p4, "rows_scenes.csv", lambda df: df.assign(extras=df.extras.where(~((df.arm == "FROZEN1") & (df.scene == "s002")), "")))
    assert pb.main(["--rows", p4, "--out", str(tmp_path / "o4"), "--boot", "20"]) == 2
    assert "extras" in capsys.readouterr().err


def test_secondary_row_failure_keeps_the_outputs_and_exits_3(tmp_path, capsys, monkeypatch):
    path = manifest_root(tmp_path)

    def boom(*a, **k):
        raise RuntimeError("synthetic failure")
    monkeypatch.setattr(pb, "_sensitivity", boom)
    rc = pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "30"])
    assert rc == 3
    cap = capsys.readouterr()
    assert "SECONDARY ROWS FAILED" in cap.err and "synthetic failure" in cap.err
    js = _strict_json(str(tmp_path / "o" / "blind.json"))                     # the primary results are still written
    assert js["summary"]["H"]["H1"]["est"] == pytest.approx(-7.5)
    assert any(n.startswith("section 5 rows FAILED") for n in js["summary"]["notes"])


def test_switch_subset_clusters_and_s7_metrics(tmp_path):
    path = manifest_root(tmp_path)
    _, recs, _ = records_of(path, boot=80)
    sub = [r for r in recs if r["subset"] == "S3_fresh_families" and r["statistic"] == "vol_ape_median_delta"][0]
    assert sub["n_scenes"] == 4                                              # scenes holding a fresh item
    _, recs2, _ = records_of(path, boot=80, subset_clusters="all_scenes")
    sub2 = [r for r in recs2 if r["subset"] == "S3_fresh_families" and r["statistic"] == "vol_ape_median_delta"][0]
    assert sub2["n_scenes"] == 6 and sub2["value"] == sub["value"] == pytest.approx(-15.0)   # same units, other cluster set
    sub3 = [r for r in recs2 if r["subset"] == "S4_scenes_without_old_pool_mesh" and r["statistic"] == "vol_ape_median_delta"][0]
    assert sub3["n_scenes"] == 4                                             # scene-level subsets are unchanged
    # S7 carries the signed median and the mean next to the median per-plate kcal APE (3.4: "the same metrics")
    s7 = {(r["arm_or_contrast"].split(" ")[0], r["statistic"]): r["value"] for r in recs if r["subset"] == "S7_kcal_ok_scenes_incl_mass_suspect"}
    assert s7[("BASE", "kcal_scan_sgn_median")] == pytest.approx(20 / 3)        # -40 -30 6.67 10 25
    assert s7[("FROZEN1", "kcal_scan_sgn_median")] == pytest.approx(5.0)        # -100 5 5 20 20
    assert s7[("BASE", "kcal_scan_ape_mean")] == pytest.approx((20 / 3 + 30 + 25 + 10 + 40) / 5)
    assert s7[("FROZEN1", "kcal_scan_ape_mean")] == pytest.approx(30.0)


def test_nonempty_clusters_keep_the_arms_jointly_resampled(tmp_path):
    # both arms crash on scene s000: under A09(b) that scene is no cluster of a found-only statistic, in either arm
    spec = {"BASE": dict(v=lambda i, g: 100 + 3 * ((i * 7 + g) % 9) + 10, crash=lambda i: i in (0, 3)),
            "FROZEN1": dict(v=lambda i, g: 100 - 2 * ((i * 5 + g) % 7) + 6, crash=lambda i: i in (0, 5))}
    path = generic_root(str(tmp_path / "ne"), 9, spec)
    B, seed = 120, 3
    T, recs, _ = records_of(path, boot=B, seed=seed, found_only_clusters="nonempty")
    it = pd.read_csv(os.path.join(path, "rows_items.csv"), float_precision="round_trip")
    keep = [x for x in sorted(set(it.scene)) if ((it[(it.scene == x)].found == 1)).any()]
    assert "s000" not in keep and len(keep) == 8                              # union over the two arms: s003, s005 stay (found in the other arm)
    own_b = [it[(it.arm == "BASE") & (it.scene == x) & (it.found == 1)].signed.to_numpy(float) for x in keep]
    own_f = [it[(it.arm == "FROZEN1") & (it.scene == x) & (it.found == 1)].signed.to_numpy(float) for x in keep]

    def stat(ps_f, ps_b):
        return float(np.median(np.concatenate(ps_f)) - np.median(np.concatenate(ps_b)))
    g = np.random.default_rng(seed)
    dist = np.array([stat([own_f[i] for i in idx], [own_b[i] for i in idx]) for idx in (g.integers(0, len(keep), len(keep)) for _ in range(B))])
    r = pick(recs, "2.2", "C1: FROZEN1 - BASE", "all", "signed_found_median_delta_ownset")
    assert (r["ci_low"], r["ci_high"]) == tuple(np.percentile(dist, [2.5, 97.5])) and r["n_scenes"] == len(keep)
    assert r["p_boot"] == pb.boot_pvalue(dist)


def test_nonempty_clusters_apply_to_the_found_only_ratio_statistics(tmp_path):
    # sealed E2-only root, arm NAM8: a live cell whose items are all missed holds no unit of 'name accuracy among found items'
    # (a ratio over the found items).  A09(b) 'nonempty': that scene is no cluster; the default keeps it (0 / 0 in a resample).
    spec = {"BASE": dict(v=lambda i, g: None if i == 2 else 100 + 3 * ((i * 7 + g) % 9) + 10,
                         name=lambda i, g: f"food{g}" if (i * 3 + g) % 4 else "other",
                         price=lambda i, g: 1 if (i * 3 + g) % 4 else (i + g) % 2)}      # price >= exact, as published rows have it
    path = generic_root(str(tmp_path / "ratio"), 9, spec)
    B, seed = 120, 3
    it = pd.read_csv(os.path.join(path, "rows_items.csv"), float_precision="round_trip")
    scenes = sorted(set(it.scene))
    held = [x for x in scenes if (it[it.scene == x].found == 1).any()]
    assert len(scenes) == 9 and "s002" not in held and len(held) == 8

    def expected(cluster_scenes, col):
        f = it[it.found == 1]
        num = np.array([(f[f.scene == x][col]).sum() for x in cluster_scenes], float)
        den = np.array([(f.scene == x).sum() for x in cluster_scenes], float)
        g = np.random.default_rng(seed)
        n = len(cluster_scenes)
        dist = np.array([num[idx].sum() / den[idx].sum() for idx in (g.integers(0, n, n) for _ in range(B))])
        return np.percentile(dist, [2.5, 97.5])
    for kw, cluster_scenes in (({}, scenes), ({"found_only_clusters": "nonempty"}, held)):
        _, recs, _ = records_of(path, boot=B, seed=seed, **kw)
        for stat, col in (("name_acc_found_exact", "exact"), ("name_acc_found_price", "price")):
            r = pick(recs, "3.3 M9", "BASE", "all", stat)
            lo, hi = expected(cluster_scenes, col)
            assert r["n_scenes"] == len(cluster_scenes), (kw, stat)
            assert r["ci_low"] == pytest.approx(lo, rel=1e-12, abs=1e-15) and r["ci_high"] == pytest.approx(hi, rel=1e-12, abs=1e-15), (kw, stat)
    # the two cluster sets give different intervals on this root (the switch is not a no-op)
    assert not np.allclose(expected(scenes, "exact"), expected(held, "exact"))


def test_a_root_with_a_single_arm_scores_without_contrasts(tmp_path):
    path = generic_root(str(tmp_path / "solo"), 8, {"BASE": dict(v=lambda i, g: 150 - i)})
    T, recs, s = records_of(path, boot=50)
    assert T.arms == ["BASE"] and s["ship"] == "BASE"
    assert all(s["H"][h]["label"] == "NOT TESTED" for h in ("H1", "H2", "H3a", "H3b", "H4", "H5"))
    assert not any(r["section"].startswith("2.2") for r in recs)
    assert val(recs, "BASE", "vol_ape_median") == pytest.approx(np.median([abs(150 - i - 100) for i in range(8) for _ in range(2)]))
    assert any("not computed" in n for n in s["notes"])


def test_no_sensitivity_switch_and_markdown_sections(tmp_path):
    path = manifest_root(tmp_path)
    _, recs, s = records_of(path, boot=40, sensitivity=False)
    assert not [r for r in recs if r["section"].startswith("5") and r["statistic"] != "N_scenes_kcal_ok"]
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o"), "--boot", "40"]) == 0
    md = (tmp_path / "o" / "blind.md").read_text()
    for token in ("## Harm criteria", "Ships:", "## Ambiguities", "S3_fresh_families", "family_status=mixed"):
        assert token in md, token
    # the label field of the run is carried into the metadata (for example S10, the E2-only root)
    assert pb.main(["--rows", path, "--out", str(tmp_path / "o2"), "--boot", "40", "--label", "e2only"]) == 0
    assert _strict_json(str(tmp_path / "o2" / "blind.json"))["meta"]["label"] == "e2only"


def test_family_m_decision_agreement(tmp_path):
    prim = hand_root(tmp_path, name="prim")
    mroot = hand_root(tmp_path, name="mroot")
    tamper(prim, "rows_scenes.csv", lambda df: df.assign(refine_mode="accepted", carve_used="True", refine_gain_all="0.5", refine_gain_obj="0.6"))

    def to_m(df):
        df = df.assign(refine_mode="accepted", carve_used="True", refine_gain_all="0.5", refine_gain_obj="0.6")
        base = df.arm == "BASE"
        df.loc[base & df.scene.isin(["s1", "s2"]), "refine_mode"] = "refused"
        df.loc[base & (df.scene == "s3"), "carve_used"] = "False"
        return df
    tamper(mroot, "rows_scenes.csv", to_m)

    def vol(df):
        df = df.copy()
        df.loc[(df.arm == "BASE") & (df.scene == "s1") & (df.gid == "1"), "V_hat"] = "120.0"     # +9.1 % against 110
        df.loc[(df.arm == "BASE") & (df.scene == "s3") & (df.gid == "1"), "V_hat"] = "101.0"     # +1 % against 100
        return df
    tamper(mroot, "rows_items.csv", vol)
    cfg = pb.Cfg(boot=30)
    T = pb.build_tables(pb.Root(prim), cfg)
    TM = pb.build_tables(pb.Root(mroot), cfg)
    recs, summ = pb.score_root(T, cfg, pb.Engine(30, 0), mroot=TM)
    b15 = {(r["arm_or_contrast"], r["statistic"]): r["value"] for r in recs if r["section"] == "B15"}
    assert b15[("BASE", "refine_mode_differs_share")] == pytest.approx(2 / 6)
    assert b15[("BASE", "refine_mode_differs_count")] == 2.0
    assert b15[("BASE", "refine_accepted_in_one_order_only_share")] == pytest.approx(2 / 6)
    assert b15[("BASE", "refine_mode accepted -> accepted")] == 4.0 and b15[("BASE", "refine_mode accepted -> refused")] == 2.0
    assert b15[("BASE", "carve_used_differs_share")] == pytest.approx(1 / 6)
    assert b15[("BASE", "items_volume_changed_gt_2pct_count")] == 1.0           # 10 found items, one changed by more than 2 %
    assert b15[("BASE", "items_volume_changed_gt_2pct_share")] == pytest.approx(1 / 10)
    assert b15[("FROZEN1", "refine_mode_differs_share")] == 0.0 and b15[("FROZEN1", "items_volume_changed_gt_2pct_count")] == 0.0
    # through the command line
    assert pb.main(["--rows", prim, "--m-rows", mroot, "--out", str(tmp_path / "o"), "--boot", "30"]) == 0
    js = _strict_json(str(tmp_path / "o" / "blind.json"))
    assert any(r["section"] == "B15" for r in js["records"])


def test_refine_accepted_vocabulary():
    # the validation rows publish 'refine' (applied) and 'refused'; the text names no vocabulary
    for v in ("refine", "Refine", "refined", "accepted", "ACCEPT", " accept "):
        assert pb.refine_accepted(v), v
    for v in ("refused", "none", "skipped", "", "nan", "rejected"):
        assert not pb.refine_accepted(v), v


def test_family_m_decision_agreement_with_the_vocabulary_of_the_validation_rows(tmp_path):
    prim = hand_root(tmp_path, name="prim")
    mroot = hand_root(tmp_path, name="mroot")
    def modes(df, spec):
        """spec: {(arm, scene): value}; every other cell is 'refine'"""
        df = df.assign(refine_mode="refine", carve_used="True", refine_gain_all="0.5", refine_gain_obj="0.6")
        for (arm, scene), v in spec.items():
            df.loc[(df.arm == arm) & (df.scene == scene), "refine_mode"] = v
        return df
    # primary: FROZEN1 s5 refused (as in M), FROZEN1 s6 refused (refine in M)
    tamper(prim, "rows_scenes.csv", lambda df: modes(df, {("FROZEN1", "s5"): "refused", ("FROZEN1", "s6"): "refused"}))
    # masks-first: BASE s1 and s2 refused, CAP s4 refused, FROZEN1 s5 refused
    tamper(mroot, "rows_scenes.csv", lambda df: modes(df, {("BASE", "s1"): "refused", ("BASE", "s2"): "refused",
                                                           ("CAP", "s4"): "refused", ("FROZEN1", "s5"): "refused"}))
    cfg = pb.Cfg(boot=30)
    T = pb.build_tables(pb.Root(prim), cfg)
    TM = pb.build_tables(pb.Root(mroot), cfg)
    recs, _ = pb.score_root(T, cfg, pb.Engine(30, 0), mroot=TM)
    b15 = {(r["arm_or_contrast"], r["statistic"]): r["value"] for r in recs if r["section"] == "B15"}
    assert b15[("BASE", "refine_accepted_in_one_order_only_share")] == pytest.approx(2 / 6)
    assert b15[("BASE", "refine_mode refine -> refused")] == 2.0 and b15[("BASE", "refine_mode refine -> refine")] == 4.0
    assert b15[("CAP", "refine_accepted_in_one_order_only_share")] == pytest.approx(1 / 6)
    # refused in both orders (s5) is a difference of neither kind; refused -> refine (s6) is accepted in exactly one order
    assert b15[("FROZEN1", "refine_mode_differs_count")] == 1.0
    assert b15[("FROZEN1", "refine_mode refused -> refused")] == 1.0 and b15[("FROZEN1", "refine_mode refused -> refine")] == 1.0
    assert b15[("FROZEN1", "refine_accepted_in_one_order_only_share")] == pytest.approx(1 / 6)


def test_markdown_tables_are_well_formed(tmp_path):
    import re
    assert pb.main(["--rows", manifest_root(tmp_path), "--out", str(tmp_path / "o"), "--boot", "40"]) == 0
    lines = (tmp_path / "o" / "blind.md").read_text().splitlines()
    tables, cur = [], []
    for ln in lines + [""]:
        if ln.startswith("|"):
            cur.append(ln)
        elif cur:
            tables.append(cur)
            cur = []
    assert len(tables) >= 3
    for tb in tables:
        counts = {len(re.findall(r"(?<!\\)\|", ln)) for ln in tb}
        assert len(counts) == 1, tb[:3]                      # every row has the cell count of the header (no stray pipe)


def test_record_ids_are_unique_and_values_finite_or_null(tmp_path):
    T, recs, s = records_of(manifest_root(tmp_path), boot=60)
    ids = [r["quantity_id"] for r in recs]
    assert len(ids) == len(set(ids))
    for r in recs:
        for k in ("value", "ci_low", "ci_high"):
            v = r[k]
            assert v is None or isinstance(v, str) or math.isfinite(v), (r["quantity_id"], k)
        if r["ci_low"] is not None and r["ci_high"] is not None and math.isfinite(r["ci_low"]):
            assert r["ci_low"] <= r["ci_high"], r["quantity_id"]
