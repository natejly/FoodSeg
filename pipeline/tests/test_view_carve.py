import sys
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parents[1] / "eval/sam3d_real/improve")]
import fusion as FU


def test_other_item_pixel_carved_only_in_front_of_its_depth():
    T = np.eye(4); K = np.array([[500., 0, 480], [0, 500, 360], [0, 0, 1]])
    lab = np.zeros((720, 960), np.uint8); lab[:, :480] = 1; lab[:, 480:] = 2     # item 1 left, item 2 right
    depth = np.full((192, 256), 0.50, np.float32)
    X = np.array([[0.05, 0, 0.40], [0.05, 0, 0.60]])                              # both project onto item 2's pixels
    ok, _, oth = FU.view_carve(X, T, K, lab, 1, [2], depth)
    assert oth.all() and ok.tolist() == [True, False]                              # front: free space, behind: unknown
    FU.OTHER_TOL, old = None, FU.OTHER_TOL
    try:
        assert not FU.view_carve(X, T, K, lab, 1, [2], depth)[0].any()           # old rule: never carved
    finally:
        FU.OTHER_TOL = old


def test_other_items_occ_only_under_observed_top():
    class G:                                   # tiny grid, plane frame = world, 1 cm voxels
        n = np.array([0, 0, 1.]); d = 0.0; u2 = np.array([1., 0, 0]); v2 = np.array([0, 1., 0]); p = 0.01
        o = np.zeros(3); shape = (10, 10, 10)
        to_uvh = lambda self, X: np.stack([X[:, 0], X[:, 1], X[:, 2]], 1)
    P = np.array([[0.025, 0.025, 0.035]] * 3)
    occ = FU.other_items_occ(G(), P)
    assert occ[2, 2, :4].all() and not occ[2, 2, 4:].any() and occ.sum() == occ[2, 2].sum() and not occ[8, 8].any()
