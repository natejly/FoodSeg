"""Analytic tests of eval.bayes_belief / eval.bayes_ig on a synthetic mushroom (stem + wide cap) and a cylinder resting on a plane: no foodscan data, ray-cast depth maps."""
from __future__ import annotations

import numpy as np
import pytest

from eval import bayes_belief as BB
from eval import bayes_ig as IG

VOX = 0.002
H, W = 96, 128
K = np.array([[110.0, 0, 63.5 + 0.0], [0, 110.0, 47.5], [0, 0, 1]])        # pixel centres on integer indices (K_depth convention)


def _cyl_hit(o, d, r, z0, z1):
    """Smallest t > 0 of the ray o + t d with a solid vertical cylinder (axis x = y = 0, z in [z0, z1]); inf when missed."""
    best = np.full(len(d), np.inf)
    a = d[:, 0] ** 2 + d[:, 1] ** 2
    b = 2 * (o[0] * d[:, 0] + o[1] * d[:, 1])
    c = o[0] ** 2 + o[1] ** 2 - r * r
    disc = b * b - 4 * a * c
    ok = (disc >= 0) & (a > 1e-12)
    sq = np.sqrt(np.where(ok, disc, 0.0))
    for sgn in (-1, 1):
        t = (-b + sgn * sq) / (2 * np.where(a > 1e-12, a, 1.0))
        z = o[2] + t * d[:, 2]
        good = ok & (t > 0) & (z >= z0) & (z <= z1)
        best = np.where(good & (t < best), t, best)
    for zc in (z0, z1):
        t = (zc - o[2]) / np.where(np.abs(d[:, 2]) > 1e-12, d[:, 2], 1e-12)
        x, y = o[0] + t * d[:, 0], o[1] + t * d[:, 1]
        good = (t > 0) & (x * x + y * y <= r * r)
        best = np.where(good & (t < best), t, best)
    return best


def render(T, shape_kind: str) -> np.ndarray:
    ray = BB.pixel_rays(K, (H, W)).reshape(-1, 3)
    d = ray @ T[:3, :3].T
    o = T[:3, 3]
    t = np.full(len(d), np.inf)
    tp = -o[2] / np.where(np.abs(d[:, 2]) > 1e-12, d[:, 2], -1e-12)
    t = np.where(tp > 0, tp, t)
    parts = [(0.025, 0.020, 0.030)] + ([(0.010, 0.0, 0.020)] if shape_kind == "mushroom" else [(0.025, 0.0, 0.020)])
    for r, z0, z1 in parts:
        t = np.minimum(t, _cyl_hit(o, d, r, z0, z1))
    return np.where(np.isfinite(t), t, 0.0).reshape(H, W).astype(np.float32)


def make_cap(r_fp=0.025, h_top=0.030):
    n = np.array([0.0, 0.0, 1.0])
    u, v = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    nc = int(np.ceil(2 * r_fp / VOX)) + 6
    uv0 = np.array([-nc * VOX / 2, -nc * VOX / 2])
    I, J = np.meshgrid(np.arange(nc), np.arange(nc), indexing="ij")
    a, b = uv0[0] + (I + 0.5) * VOX, uv0[1] + (J + 0.5) * VOX
    fp = np.hypot(a, b) <= r_fp
    ii, jj = I[fp], J[fp]
    nh = int(np.ceil(h_top / VOX))
    hs = (np.arange(nh) + 0.5) * VOX
    cand = np.ones((len(ii), nh), bool) & (hs[None, :] <= h_top)
    return {"ii": ii.astype(np.int32), "jj": jj.astype(np.int32), "nh": nh, "uv0": uv0, "vox": VOX, "cand": cand, "keep": np.ones(int(cand.sum()), bool), "u": u, "v": v, "n": n, "d": 0.0,
            "floor_big": None, "m": 20, "shape": (nc, nc)}


def views(kind, els, dist=0.30, n_az=8):
    Ts, D = [], []
    for el in els:
        for k in range(n_az):
            T = IG.lookat(np.array([0, 0, 0.015]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 360.0 * k / n_az + 7.0, el, dist)
            Ts.append(T)
            D.append(render(T, kind))
    n = len(Ts)
    return BB.ViewSet(np.repeat(K[None], n, 0), np.array(Ts), np.array(D), np.full((n, H, W), 2, np.uint8), np.arange(n) * 1.28)


def belief_for(kind, els, par=None, corr="indep"):
    nm = BB.NoiseModel("t", 0.001, edge_gain=1.0)
    vs = BB.prepare_views(views(kind, els), nm, 0.001)
    cap = make_cap()
    Ec, Eb, geo = BB.item_evidence(cap, vs, 0.003)
    par = par or BB.Params(lam_f=1.5, lam_o=1.0, theta_A=3.0, prior="half")
    b = BB.build_belief(cap, Ec, Eb, geo, BB.temper_weight(vs.times, corr), par)
    return b, vs, cap, Ec, Eb, geo


def test_temper_weight():
    t = np.arange(24) * 1.28
    assert BB.temper_weight(t, "indep") == 1.0
    w = BB.temper_weight(t, "doc")
    assert 0.15 < w < 0.45
    assert BB.temper_weight(np.arange(96) * 0.32, "doc") < w                      # denser frames: less evidence per frame
    assert BB.temper_weight(np.array([0.0]), "doc") == 1.0


def test_evidence_semantics_flat_wall():
    """Voxels in front of the surface carry free evidence, at the surface occupied evidence, behind nothing."""
    T = IG.lookat(np.array([0, 0, 0.0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 0.0, 89.0, 0.30)     # looking straight down at the plane z = 0
    depth = render(T, "cyl")
    nm = BB.NoiseModel("t", 0.001, edge_gain=1.0)
    vs = BB.prepare_views(BB.ViewSet(K[None], T[None], depth[None], np.full((1, H, W), 2, np.uint8), np.zeros(1)), nm, 0.001)
    Xs = np.array([[0.06, 0.0, 0.010], [0.06, 0.0, 0.0], [0.06, 0.0, -0.010]])     # 10 mm above the plane, on it, below it (the plane is out of the food cylinder)
    cf, bb = BB.view_evidence(Xs, K, T, depth, vs.sigma[0], None, VOX / 2)
    assert cf[0] > 0.99 and bb[0] < 0.01
    assert cf[1] < 0.5 and bb[1] > 0.3
    assert cf[2] < 0.01 and bb[2] < 0.01
    sup = np.ones((H, W), bool)                                                    # support pixels give no occupied evidence
    cf2, bb2 = BB.view_evidence(Xs, K, T, depth, vs.sigma[0], sup, VOX / 2)
    assert (bb2 == 0).all() and np.allclose(cf2, cf)


def test_mushroom_cavity_is_unobserved_from_high_views_and_ig_prefers_low_views():
    b_hi, vs_hi, cap, Ec, Eb, geo = belief_for("mushroom", [55.0])
    s_hi = BB.summarize(b_hi)
    b_lo, *_ = belief_for("mushroom", [55.0, 15.0])
    s_lo = BB.summarize(b_lo)
    assert s_hi["unobs_hull_ml"] > s_lo["unobs_hull_ml"]                           # low views observe more of the hull
    assert s_lo["v_exp_ml"] < s_hi["v_exp_ml"]                                     # and carve cavity voxels away (half prior in zone B)
    assert s_hi["zoneB_hull_ml"] > 5.0                                             # a visible rim above an unseen underside: a real zone B
    # information gain of candidate cameras, belief from the high views only
    plan = IG.ItemPlan(cap, Ec, Eb, geo, b_hi.par, vs_hi.times, "indep", None, (H, W), K)
    for i in range(len(vs_hi)):
        plan.add(i)
    cen, n = np.array([0, 0, 0.015]), np.array([0, 0, 1.0])
    u, v = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    g_low = np.mean([plan.gain(IG.lookat(cen, n, u, v, a, 15.0, 0.30), K) for a in (0, 90, 180, 270)])
    g_mid = np.mean([plan.gain(IG.lookat(cen, n, u, v, a, 55.0, 0.30), K) for a in (0, 90, 180, 270)])
    g_top = np.mean([plan.gain(IG.lookat(cen, n, u, v, a, 85.0, 0.30), K) for a in (0, 90, 180, 270)])
    assert g_low > 2.0 * max(g_mid, g_top) > 0


def test_cylinder_has_little_to_gain():
    b, vs, cap, Ec, Eb, geo = belief_for("cyl", [55.0])
    s = BB.summarize(b)
    bm, *_ = belief_for("mushroom", [55.0])
    sm = BB.summarize(bm)
    assert s["zoneB_hull_ml"] < 0.25 * sm["zoneB_hull_ml"]


def test_mc_intervals_cover_and_widen_with_uncertainty():
    b, *_ = belief_for("mushroom", [55.0])
    d1 = BB.mc_volumes(b, 0.006, 0.0, 80, seed=1)
    d2 = BB.mc_volumes(b, 0.006, 1.5, 80, seed=1)
    assert d2.std() > d1.std() > 0
    assert abs(d1.mean() - BB.summarize(b)["v_exp_ml"]) < 0.1 * BB.summarize(b)["v_exp_ml"] + 1.0
    cov = BB.interval_coverage(d2, float(d2.mean()))
    assert cov["cover_50"] and cov["cover_95"]


def test_matches_stock_carve_where_both_are_certain():
    pytest.importorskip("foodscan.volume")
    from foodscan.volume import carve_survivors
    nm = BB.NoiseModel("t", 0.0005, edge_gain=1.0)
    vs = BB.prepare_views(views("mushroom", [55.0, 20.0]), nm, 0.0005)
    cap = make_cap()
    Ec, Eb, geo = BB.item_evidence(cap, vs, 0.003)
    keep = carve_survivors(geo["X"], [(vs.K[i], vs.T[i], vs.depth[i]) for i in range(len(vs))], margin=0.001, min_votes=2)
    nF = Ec.astype(np.float32).sum(0)
    carved_soft = nF >= 2.0
    agree = (carved_soft == ~keep).mean()
    assert agree > 0.97, agree


def test_sequential_equals_batch():
    """Recursive Bayes view by view (log-odds increments) equals the batch belief of the same views, in any order."""
    b_all, vs, cap, Ec, Eb, geo = belief_for("mushroom", [55.0, 20.0])
    par = b_all.par
    L_batch = b_all.logodds()
    L = b_all.L_prior.copy()
    rng = np.random.default_rng(0)
    for i in rng.permutation(len(vs)):
        L = L - b_all.w * par.lam_f * Ec[i].astype(np.float32) + b_all.w * par.lam_o * Eb[i].astype(np.float32)
    assert np.allclose(L, L_batch, atol=1e-3)
    # the sub-belief of a view subset is the same object the greedy selection uses
    sub = BB.build_belief(cap, Ec, Eb, geo, b_all.w, par, view_idx=[0, 3, 9])
    L2 = sub.L_prior - b_all.w * par.lam_f * sum(Ec[i].astype(np.float32) for i in (0, 3, 9)) + b_all.w * par.lam_o * sum(Eb[i].astype(np.float32) for i in (0, 3, 9))
    # the zone (rim) depends on the subset, so only the evidence part is compared
    ev = lambda b: b.logodds() - b.L_prior
    assert np.allclose(ev(sub), L2 - sub.L_prior, atol=1e-3)
