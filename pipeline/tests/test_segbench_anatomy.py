import numpy as np
from scipy.spatial import cKDTree

from eval import segbench_anatomy as A


def _toy(shift=(0.003, -0.002, 0.002)):
    rng = np.random.default_rng(0)
    table = np.c_[rng.uniform(0, .3, 60000), rng.uniform(0, .3, 60000), np.zeros(60000)]
    th = rng.uniform(0, 2 * np.pi, 30000)                  # curved item surface (cylinder wall + dome) so lateral shifts are observable
    z = rng.uniform(0, .03, 30000)
    item = np.c_[.15 + (.04 + 20 * z ** 2) * np.cos(th), .15 + (.04 + 20 * z ** 2) * np.sin(th), z]
    gx = np.vstack([table, item]).astype(np.float32)
    gl = np.r_[np.full(60000, 252), np.full(30000, 1)].astype(np.int32)
    px = (gx + np.asarray(shift, np.float32)).astype(np.float32)
    return gx, gl, px


def test_fit_shift_recovers_translation():
    gx, gl, px = _toy()
    sh = A.fit_shift(gx, gl, px)
    assert np.allclose(sh, (0.003, -0.002, 0.002), atol=5e-4)


def test_decompose_sums_to_loss():
    gx, gl, px = _toy(shift=(0, 0, 0))
    raw = np.where(gl == 1, 0, 0).astype(np.int32)
    raw[(gl == 1) & (gx[:, 0] < 0.15)] = 1          # half of the item labelled, rest background
    plab = A.seg_label(raw)
    d, nn = cKDTree(px).query(gx)
    r = A.decompose(gl, d, nn, plab, raw, 0.006, 1, 1)
    loss = 1 - r["iou"]
    parts = sum(r[c] for c in A.BASE_CATS)
    assert abs(loss - parts) < 1e-9
    assert r["fn_bg0"] > 0.3 and r["fp_item"] == 0
