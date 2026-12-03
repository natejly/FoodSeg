import itertools

import numpy as np

from eval import heat_core as H


def test_score_map_max_over_masks():
    ms = np.zeros((2, 3, 3), bool)
    ms[0, :, :2] = True
    ms[1, :, 1:] = True
    m = H.score_map(ms, np.array([0.4, 0.9]))
    assert np.allclose(m[0], [0.4, 0.9, 0.9])
    assert H.score_map(np.zeros((0, 3, 3), bool), np.zeros(0)).sum() == 0


def test_evidence_mean_is_weighted_and_counts_negative_views():
    acc = H.EvidenceAcc(3, 2)
    acc.add(np.array([0, 1]), np.array([1.0, 1.0]), np.array([[1.0, 0.0], [0.0, 0.0]]))   # view 1: point 0 fires on prompt 0, point 1 does not
    acc.add(np.array([0]), np.array([3.0]), np.array([[0.0, 0.5]]))                         # view 2 (3x quality)
    a = acc.mean()
    assert np.allclose(a[0], [0.25, 0.375]) and np.allclose(a[1], [0, 0]) and acc.nv.tolist() == [2, 1, 0]
    assert a[2].sum() == 0


def test_posterior_uniform_when_everything_fires_and_sharpening():
    r = np.array([[0.8, 0.8, 0.8], [0.9, 0.2, 0.1], [0.5, 0.4, 0.1]])
    p, h = H.posterior(r, beta=1.0)
    assert np.allclose(p[0], 1 / 3) and np.isclose(h[0], np.log(3), atol=1e-5)          # no information
    assert h[1] < h[0] and np.allclose(p.sum(1), 1)
    p3, _ = H.posterior(r, beta=3.0)
    assert p3[2, 0] > p[2, 0] > 0.34                                                       # sharpening raises the winner, never the loser
    assert p3.argmax(1).tolist() == p.argmax(1).tolist()


def test_class_scores_background_and_missing_prompt():
    prompts = ["food", "apple", "plate"]
    ev = np.array([[0.9, 0.8, 0.0], [0.0, 0.0, 0.7], [0.0, 0.0, 0.0]], np.float32)
    r = H.class_scores(ev, prompts, ["apple", "rice"], c_t=0.3)
    assert r.shape == (3, 3)
    assert np.allclose(r[:, 1], 0)                                                         # rice has no prompt in the dump
    assert np.allclose(r[:, 2], [0.3 * 0.1, 0.7, 0.3])                                    # background = max(plate, c_t (1 - food))
    assert np.allclose(H.class_scores(ev, prompts, ["apple"], use_generic=False)[:, -1], [0, 0.7, 0])


def _brute(U, ei, ej, w):
    best = None
    for lab in itertools.product(range(U.shape[1]), repeat=U.shape[0]):
        e = H.potts_energy(U, np.array(lab), ei, ej, w)
        best = e if best is None or e < best else best
    return best


def test_alpha_expansion_near_optimal_on_random_graphs():
    rng = np.random.default_rng(0)
    gap = []
    for _ in range(15):
        n, L = 7, 3
        U = rng.random((n, L)) * 2
        ei, ej = np.triu_indices(n, 1)
        keep = rng.random(len(ei)) < 0.5
        ei, ej = ei[keep], ej[keep]
        w = rng.random(len(ei)) * 1.5
        lab = H.alpha_expansion(U, ei, ej, w)
        e = H.potts_energy(U, lab, ei, ej, w)
        opt = _brute(U, ei, ej, w)
        assert e >= opt - 1e-9 and e <= H.potts_energy(U, U.argmin(1), ei, ej, w) + 1e-9
        gap.append(e - opt)
    assert np.mean(gap) < 0.15                                                             # alpha-expansion is within a small factor of optimal on Potts


def test_alpha_expansion_smoothing_removes_isolated_flip():
    n = 9                                                                                  # chain; node 4 weakly prefers label 1, neighbours strongly label 0
    U = np.array([[0.0, 3.0]] * n)
    U[4] = [0.6, 0.4]
    ei, ej = np.arange(n - 1), np.arange(1, n)
    lab = H.alpha_expansion(U, ei, ej, np.full(n - 1, 1.0))
    assert lab.tolist() == [0] * n
    assert H.alpha_expansion(U, ei, ej, np.full(n - 1, 0.0))[4] == 1                       # no smoothing: the unary wins


def test_allocate_columns_conserves_volume_and_splits_boundary_column():
    shape, vox = (4, 2), 0.002
    uv0 = np.array([0.0, 0.0])
    # two columns each side; points of column (1, *) are 50 / 50 between the names
    uv = np.array([[0.001, 0.001], [0.003, 0.001], [0.003, 0.003], [0.005, 0.001], [0.007, 0.001]])
    q = np.array([[1, 0], [0.5, 0.5], [0.5, 0.5], [0, 1], [0, 1]], float)
    vox_ij = np.array([[0, 0], [0, 0], [1, 0], [1, 1], [2, 0], [3, 0]])
    v = H.allocate_columns(q, uv, vox_ij, uv0, vox, shape, 1.0)
    assert np.isclose(v.sum(), len(vox_ij))
    assert np.allclose(v, [2 + 0.5 + 0.5, 0.5 + 0.5 + 1 + 1])


def test_allocate_voxels_and_hard():
    pts = np.array([[0, 0, 0], [0.01, 0, 0.0]], float)
    q = np.array([[1.0, 0], [0, 1.0]])
    vox = np.array([[0.001, 0, 0], [0.009, 0, 0], [0.0095, 0, 0.0]])
    v = H.allocate_voxels(q, pts, vox, 1.0, k=1)
    assert np.allclose(v, [1, 2])
    assert H.allocate_hard(np.array([0, 1]), pts, vox, 2.0, 2).tolist() == [2.0, 4.0]


def test_diffusion_respects_edges():
    # 6 points on a line, two groups; one weak edge between them
    n = 6
    p0 = np.array([[1, 0]] * 3 + [[0, 1]] * 3, float)
    ii = np.array([0, 1, 3, 4, 2])
    jj = np.array([1, 2, 4, 5, 3])
    strong = H.diffuse(p0, ii, jj, np.array([1, 1, 1, 1, 1.0]), alpha=0.9, iters=30)
    weak = H.diffuse(p0, ii, jj, np.array([1, 1, 1, 1, 1e-3]), alpha=0.9, iters=30)
    assert abs(weak[2, 0] - 1) < abs(strong[2, 0] - 1)                                     # a cut edge keeps the evidence of its side
    assert np.allclose(H.diffuse(p0, np.zeros(0, int), np.zeros(0, int), np.zeros(0)), p0)


def test_edge_weights_cut_creases_and_colour_edges():
    pts = np.array([[0, 0, 0], [0.002, 0, 0], [0.004, 0, 0.0]], float)
    nrm = np.array([[0, 0, 1], [0, 0, 1], [1, 0, 0.0]])                                    # point 2 sits on a fold
    rgb = np.array([[0.5] * 3, [0.5] * 3, [0.5] * 3])
    w = H.edge_weights(pts, nrm, rgb, np.array([0, 1]), np.array([1, 2]))
    assert w[0] > 0.9 and w[1] < 0.01
    rgb2 = rgb.copy()
    rgb2[1] = [0.9, 0.2, 0.2]
    w2 = H.edge_weights(pts, np.tile([0, 0, 1.0], (3, 1)), rgb2, np.array([0]), np.array([1]))
    assert w2[0] < 0.05


def test_solve_names_enforces_min_share():
    # two names + background, 12 patches on a chain; name 1 is weakly evidenced everywhere (p = 0.05) but the oracle says it exists
    n, L = 12, 3
    p = np.tile([0.9, 0.05, 0.05], (n, 1))
    p[8:] = [0.5, 0.45, 0.05]
    U = -np.log(p)
    ei, ej = np.arange(n - 1), np.arange(1, n)
    lab, info = H.solve_names(U, np.ones(n), ei, ej, np.ones(n - 1), lam=1.0, min_share=0.5)
    assert (lab == 1).sum() >= 2 and (lab == 0).sum() >= 2 and (lab == 1).sum() < n
    lab0, _ = H.solve_names(U, np.ones(n), ei, ej, np.ones(n - 1), lam=1.0, min_share=0.0)
    assert (lab0 == 1).sum() == 0
    c = H.components_on_graph(np.array([1, 1, 0, 1], bool), np.array([0, 1, 2]), np.array([1, 2, 3]))
    assert c[0] == c[1] and c[2] == -1 and c[3] not in (-1, c[0])
