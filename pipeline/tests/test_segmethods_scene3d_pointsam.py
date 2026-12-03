import numpy as np
from eval.segmethods import scene3d_pointsam as sp


def toy():
    rng = np.random.default_rng(0)
    # table plane y=0 (ARKit up = +y), plate disc y 0..0.01, two blobs
    tab = np.c_[rng.uniform(-.5, .5, 4000), rng.normal(0, .001, 4000), rng.uniform(-.5, .5, 4000)]
    th = rng.uniform(0, 2 * np.pi, 1500); rr = .08 * np.sqrt(rng.uniform(0, 1, 1500))
    plate = np.c_[rr * np.cos(th), rng.uniform(.0, .01, 1500), rr * np.sin(th)]
    a = rng.normal([-.03, .03, 0], .01, (400, 3)); b = rng.normal([.03, .03, 0], .01, (400, 3))
    xyz = np.concatenate([tab, plate, a, b]).astype(np.float32)
    lab = np.concatenate([np.zeros(4000), np.full(1500, 254), np.full(400, 1), np.full(400, 2)]).astype(np.int32)
    return xyz, lab


def test_crop_drops_table_and_far():
    xyz, lab = toy()
    keep, centre, th = sp.crop_dish(xyz, lab)
    assert keep[5500:].mean() > .95
    assert keep[:4000].sum() < 100
    assert abs(centre[0]) < .02


def test_prompts_interior_and_negatives():
    xyz, lab = toy()
    keep, _, _ = sp.crop_dish(xyz, lab)
    cx, cl = xyz[keep], lab[keep]
    pr = sp.select_prompts(cx, cl, [1, 2])
    assert set(pr) == {1, 2}
    pos, neg = pr[1]
    assert abs(pos[0, 0] - cx[cl == 1][:, 0].mean()) < .02 and len(neg) == 4
    # negatives never come from the instance itself
    assert not any(np.isclose(n, cx[cl == 1]).all(1).any() for n in neg)


def _cam():
    # camera at (0,0.5,0) looking down (-y): OpenCV z along world -y, x along world +x, y along world +z
    T = np.eye(4); T[:3, :3] = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T[:, [0, 1, 2]]
    T[:3, :3] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # columns: cam x,y,z in world
    T[:3, 3] = [0, .5, 0]
    return T


def test_project_color_depth_gate():
    T = _cam()
    # camera z axis (col 2) in world = (0,-1,0)
    assert np.allclose(T[:3, 2], [0, -1, 0])
    H, W, h, w = 40, 40, 20, 20
    K = np.array([[40., 0, 20], [0, 40., 20], [0, 0, 1]])
    img = np.zeros((H, W, 3), np.uint8); img[..., 0] = 200
    depth = np.full((h, w), .5, np.float32)           # surface at y=0 -> camera depth .5
    xyz = np.array([[0, 0, 0], [0, .2, 0]], np.float32)   # second point is in front of the surface (depth .3 != .5)
    rgb, n = sp.project_color(xyz, [dict(T_cw=T, K=K, rgb=img, depth=depth)], tol=.015)
    assert n[0] == 1 and n[1] == 0
    assert abs(rgb[0, 0] - 200 / 255) < 1e-3 and rgb[1, 0] == .5


def test_assemble_variants():
    xyz, lab = toy()
    keep, _, _ = sp.crop_dish(xyz, lab)
    ci = np.flatnonzero(keep)
    m1 = (lab[ci] == 1); m2 = np.zeros(len(ci), bool)  # instance 2 not segmented
    cfg = dict(sp.DEFAULTS)
    pure = sp.assemble(len(xyz), ci, [1, 2], np.stack([m1, m2]), np.array([.9, .1]), lab, xyz, cfg, "none")
    assert (pure == 1).sum() == m1.sum() and (pure == 2).sum() == 0
    pt = sp.assemble(len(xyz), ci, [1, 2], np.stack([m1, m2]), np.array([.9, .1]), lab, xyz, cfg, "point")
    assert (pt == 2).sum() == 400
    inst = sp.assemble(len(xyz), ci, [1, 2], np.stack([m1, m2]), np.array([.9, .1]), lab, xyz, cfg, "inst")
    assert (inst == 1).sum() == m1.sum() and (inst == 2).sum() == 400
    assert (inst[lab == 254] == 0).all()
