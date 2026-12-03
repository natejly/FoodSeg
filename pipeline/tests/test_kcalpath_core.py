"""Unit tests of the kcal-path study core (toy data, no reference tables, no network)."""
import math
import types

import numpy as np

from eval import kcalpath_core as K
from eval import kcalpath_n5k as N5
from eval import kcalpath_plated as PL
from tools import kcalpath_tables as T


def test_classify_portions():
    assert T.classify("1 cup")[0] == "volume"
    assert T.classify("1 fl oz")[0] == "volume"
    assert T.classify("1 medium (2-3/4\" dia)")[0] == "unit"
    assert T.classify("1 slice")[0] == "unit"
    assert T.classify("2 large")[1] == 2.0
    assert T.classify("Quantity not specified")[0] == "other"
    assert T.classify("1 package")[0] == "other"
    assert T.classify("1/2 cup")[1] == 0.5 and T.classify("1 1/2 cup")[1] == 1.5 and T.classify("2.5 oz")[1] == 2.5


def test_bootstrap_and_paired():
    x = np.array([10.0, 20, 30, 40, 50, 60])
    cats = ["a", "a", "b", "b", "c", "c"]
    m, lo, hi = K.boot_median(x, cats, n=200)
    assert m == 35 and lo <= m <= hi
    d, lo, hi, n = K.paired_diff(x + 5, x, cats, n=200)
    assert abs(d - 5) < 1e-9 and n == 6 and lo <= 5 <= hi
    assert K.paired_diff([np.nan], [1.0], ["a"], n=10)[3] == 0
    assert math.isnan(K.spearman([1, 2], [1, 2]))
    assert abs(K.spearman(np.arange(10), np.arange(10)) - 1) < 1e-9


class FakeDT:
    ENVELOPE_RATIO = {"pile": 1.18, "single": 1.28, "pieces": 1.08}

    def estimate_mass(self, name, kind, env, fp, hh):
        d = {"pile": 0.6, "single": 0.9, "pieces": 0.5}[kind]
        return dict(mass_g=env * d if kind != "single" else env / 1.28 * d, mass_rule="envelope_bulk" if kind != "single" else "solid_material")


def fake_ctx(kind="pile", unit_g=None, code=None, kstrict=True):
    c = types.SimpleNamespace(name="x", generic=False, fp=None, hh=None, code=code, k100=200.0, kind=kind, rule="solid" if kind == "single" else "bulk", kstrict=kstrict,
                              unit_g=unit_g, unit_ok=bool(unit_g) and kind in K.UNIT_KINDS, dt=FakeDT(), N=None, M=None)
    for f in ("vol_eff", "p1_mass", "thin"):
        setattr(c, f, getattr(K.Ctx, f).__get__(c))
    return c


def test_price_p1_and_p5_interpolation():
    c = fake_ctx("pieces", unit_g=100.0)
    m1 = K.price(c, 200.0, "P1")
    assert abs(m1["mass"] - 200 * 1.0 * 0.5) < 1e-9 or abs(m1["mass"] - 200 * 0.5) < 1e-9
    p0 = K.price(c, 200.0, "P5", alpha=0.0)
    p1 = K.price(c, 200.0, "P5", alpha=1.0)
    assert abs(p0["mass"] - 100.0) < 1e-9 and abs(p1["mass"] - m1["mass"]) < 1e-9 and p0["used"] == "P5"
    ph = K.price(c, 200.0, "P5", alpha=0.5)
    assert abs(ph["mass"] - math.sqrt(100.0 * m1["mass"])) < 1e-9
    nc = fake_ctx("pile")                                      # not a discrete kind: P5 falls back to P1, reported
    assert K.price(nc, 100.0, "P5")["used"] == "P1"


def test_p6_composite_solid_rule_keeps_material_mass():
    c = fake_ctx("single")
    comp = dict(d=0.3, k100=100.0, e=0.3)
    r = K.price(c, 128.0, "P1", comp=comp)
    assert r["used"] == "P1+P6k" and abs(r["mass"] - 128 * 0.9) < 1e-9 and abs(r["kcal"] - r["mass"]) < 1e-9
    b = fake_ctx("pile")
    r2 = K.price(b, 100.0, "P1", comp=comp)
    assert abs(r2["mass"] - 100 * 0.3) < 1e-9 and r2["used"].endswith("+P6")
    r3 = K.price(b, 100.0, "P2", comp=comp)
    assert abs(r3["kcal"] - 100 * 0.3) < 1e-9


def test_plated_energy_view_pure_misallocation():
    mk = lambda n, v, k: PL.Item(n, v, None, None, 0, None, k)      # noqa: E731
    truth = [mk("a", 100.0, 100.0), mk("b", 100.0, 300.0)]
    pred = [mk("a", 150.0, None), mk("b", 50.0, None)]            # same total volume, 50 mL moved from b (3 kcal/mL) to a (1 kcal/mL)
    ev = PL.energy_view(pred, truth)
    assert abs(ev["gross"] - 100 * (50 * 1 + 50 * 3) / 400) < 1e-9
    assert abs(ev["net"] - 100 * abs(50 * 1 - 50 * 3) / 400) < 1e-9 and abs(ev["misalloc"] - ev["net"]) < 1e-9
    assert abs(ev["cancel"] - 0.5) < 1e-9


def test_plated_split_rule_and_n5k_weights():
    assert PL.split_of("s902000") == "dev" and PL.split_of("s902002") == "test"
    assert abs(N5.wavg([100, 200], [1, 1]) - 150) < 1e-9 and abs(N5.wavg([100, 200], [3, 1]) - 125) < 1e-9
    assert math.isnan(N5.wavg([1], [0]))
