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


def _scene(shift, mode):
    from eval import segbench_score as SB
    gx, gl, _ = _toy(shift=(0, 0, 0))
    lab = np.where(gl == 1, 1, 0).astype(np.int32)
    gt = {"xyz": gx, "label": gl, "items": [{"id": 1, "name": "x"}]}
    px = (gx + np.asarray(shift, np.float32)).astype(np.float32)
    pred = {"xyz": px, "label": lab, "instances": {}}
    al = None
    if mode != "none":
        al = SB.estimate_alignment(gx, px, mode, glab=gl)
        pred = SB.apply_alignment(pred, al)
    return SB.score_scene(gt, pred, 6.0, auto_contacts=False)["scene"]["miou"], al


def test_align_makes_shifted_cloud_score_like_unshifted():
    base, _ = _scene((0, 0, 0), "none")
    shifted, _ = _scene((0.009, -0.006, 0.004), "none")
    assert shifted < base - 0.2                      # the offset really hurts the unaligned score
    for mode in ("translation", "rigid"):
        fixed, al = _scene((0.009, -0.006, 0.004), mode)
        assert abs(fixed - base) < 0.02, (mode, fixed, base)
        assert al["res_med_mm"] < 1.0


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
