import numpy as np

from eval import name3d_bayes as B


def test_info_order_prefers_quality_then_novelty():
    q = np.array([0.5, 1.0, 0.9, 0.9])
    rho = np.eye(4)
    rho[2, 1] = rho[1, 2] = 0.95                       # view 2 is almost a copy of the best view 1
    order = B.info_order(q, rho)
    assert order[0] == 1 and order[1] == 3             # view 3 (novel) before view 2 (redundant)


def test_deflation_downweights_correlated_views_and_first_view_keeps_quality():
    q = np.array([1.0, 1.0, 1.0])
    rho = np.array([[1, 0.9, 0.0], [0.9, 1, 0.0], [0.0, 0.0, 1]])
    w = B.view_weights(q, rho, [0, 1, 2])
    assert abs(w[0] - 1.0) < 1e-9 and abs(w[1] - 0.1) < 1e-9 and abs(w[2] - 1.0) < 1e-9
    w2 = B.view_weights(q, rho, [0, 1, 2], deflate=False)
    assert np.allclose(w2, 1.0)
    assert np.allclose(B.view_weights(np.array([0.2, 0.4, 0.6]), rho, [0, 1, 2], deflate=False, use_q=False), 1.0)


def test_posterior_moves_towards_the_evidence_and_is_normalised():
    L = 6
    img = np.zeros((2, L)); img[:, 3] = 0.1             # both views favour label 3
    txt = np.zeros((2, L)); txt[0, 1] = 1.0              # the VLM name of view 0 favours label 1
    w, order = np.array([1.0, 1.0]), [0, 1]
    p_img = B.softmax(B.log_post(img, txt, w, order, tau=0.02, kappa=0.0, img=True, vlm=False))
    assert abs(p_img.sum() - 1) < 1e-9 and p_img.argmax() == 3
    p_vlm = B.softmax(B.log_post(img, txt, w, order, tau=1.0, kappa=20.0, img=False, vlm=True))
    assert p_vlm.argmax() == 1
    p_one = B.softmax(B.log_post(img, txt, w, order, tau=0.02, kappa=0.0, img=True, vlm=False, upto=1))
    assert p_one[3] < p_img[3]                           # a second agreeing view raises the confidence


def test_ece_and_auroc():
    conf = np.array([0.9, 0.9, 0.9, 0.9, 0.1, 0.1, 0.1, 0.1])
    ok = np.array([1, 1, 1, 1, 0, 0, 0, 0], float)
    e, tab = B.ece(conf, ok, bins=2)
    assert abs(e - 0.1) < 1e-9 and len(tab) == 2        # |0.9 - 1| and |0.1 - 0|
    assert B.auroc(np.array([0.9, 0.8, 0.2, 0.1]), np.array([1, 1, 0, 0], bool)) == 1.0
    assert B.auroc(np.array([0.5, 0.5]), np.array([1, 0], bool)) == 0.5
