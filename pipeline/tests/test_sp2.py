import numpy as np

from eval import sp2_dump as D
from eval import sp2_metrics2d as M


def box_mask(h, w, x0, y0, x1, y1):
    m = np.zeros((h, w), bool)
    m[y0:y1, x0:x1] = True
    return m


def test_crop_rect_and_canvas_roundtrip():
    rect = D.crop_rect_native((100, 100, 400, 300), (1008, 756), (1920, 1440))
    x0, y0, s = rect
    assert 0 <= x0 and x0 + s <= 1920 and 0 <= y0 and y0 + s <= 1440 and s >= D.CROP_MIN
    m = np.zeros((1, s, s), bool)
    m[0, s // 4:3 * s // 4, s // 4:3 * s // 4] = True
    c = D.to_canvas(m, rect, (1920, 1440), (756, 1008))
    assert c.shape == (1, 756, 1008)
    ys, xs = np.nonzero(c[0])
    assert abs(xs.min() - (x0 + s / 4) * 0.525) < 3 and abs(ys.max() - (y0 + 3 * s / 4) * 0.525) < 3


def test_crop_none_box_is_full_short_side():
    assert D.crop_rect_native(None, (1008, 756), (1920, 1440))[2] == 1440


def test_pick_exemplars_touching_neighbour_only():
    h = w = 60
    a = box_mask(h, w, 5, 5, 25, 25)
    b = box_mask(h, w, 26, 5, 45, 25)      # touches a
    c = box_mask(h, w, 5, 50, 20, 58)      # far
    dets = {"a": (a[None], np.array([0.9])), "b": (b[None], np.array([0.8])), "c": (c[None], np.array([0.7]))}
    pb, nb = D.pick_exemplars("a", dets, ["a", "b", "c"], 3)
    assert pb == (5.0, 5.0, 25.0, 25.0) and nb == [(26.0, 5.0, 45.0, 25.0)]
    pb, nb = D.pick_exemplars("a", dets, ["a", "b", "c"], 3, use_neg=False)
    assert nb == []
    dets["a"] = (a[None], np.array([0.1]))
    assert D.pick_exemplars("a", dets, ["a", "b", "c"], 3)[0] is None


def test_merge_candidates_drops_fragment_and_unions_cuts():
    h = w = 40
    whole = box_mask(h, w, 5, 5, 35, 20)
    frag = box_mask(h, w, 5, 5, 20, 20)
    ms, ss = D.merge_candidates([(whole, 0.9, False, True), (frag, 0.6, True, False)])
    assert len(ss) == 1
    l = box_mask(h, w, 0, 25, 20, 35)
    r = box_mask(h, w, 12, 25, 38, 35)
    ms, ss = D.merge_candidates([(l, 0.8, True, False), (r, 0.7, True, False)])
    assert len(ss) == 1 and ms[0].sum() == (l | r).sum()


def test_union_generic_keeps_uncovered():
    h = w = 40
    r = box_mask(h, w, 0, 0, 15, 15)[None]
    o = np.stack([box_mask(h, w, 0, 0, 16, 16), box_mask(h, w, 25, 25, 38, 38)])
    m, s = D.union_generic((r, np.array([0.8])), (o, np.array([0.9, 0.5])))
    assert len(s) == 2


def test_frame_stats_merged_and_name_fire():
    h = w = 40
    gt = np.zeros((h, w), np.int32)
    gt[5:20, 5:20] = 1
    gt[5:20, 20:35] = 2
    blob = box_mask(h, w, 5, 5, 35, 20)
    gname = {1: "a", 2: "b"}
    S = M.frame_stats(blob[None], np.array([0.9]), gt, gname, {"a": (blob[None], np.array([0.9]))}, 0.3, 0.2)
    assert S["items"] == 2 and S["merged"] == 2 and S["clean"] == 0 and S["masks_merged"] == 1
    assert abs(S["n_wrong"] - S["n_right"]) < 1e-6
    m1 = box_mask(h, w, 5, 5, 20, 20)
    m2 = box_mask(h, w, 20, 5, 35, 20)
    S = M.frame_stats(np.stack([m1, m2]), np.array([0.9, 0.8]), gt, gname, {"a": (m2[None], np.array([0.9]))}, 0.3, 0.2)
    assert S["clean"] == 2 and S["n_wrong"] > 0 and S["n_right"] == 0 and S["top1_wrong"] == 1


def test_render_and_lift_toy():
    from eval import sp2_p5 as P
    rng = np.random.default_rng(0)
    a = rng.normal([0.0, 0.0, 0.0], 0.004, (3000, 3)) + [-0.03, 0.01, 0]
    b = rng.normal([0.0, 0.0, 0.0], 0.004, (3000, 3)) + [0.03, 0.01, 0]
    pts = np.concatenate([a, b])
    rgb = np.zeros((len(pts), 3), np.uint8)
    rgb[:3000] = [255, 0, 0]
    img, idm = P.render(pts, rgb, np.array([0, 0.01, 0.0]), 0.1, 90, 0)
    assert img.shape == (1008, 1008, 3) and (idm >= 0).sum() > 100
    ids = idm[idm >= 0]
    assert (ids < 3000).any() and (ids >= 3000).any()
    s1 = np.zeros(6000, bool); s1[:3000] = True
    s2 = np.zeros(6000, bool); s2[:2900] = True
    s3 = np.zeros(6000, bool); s3[3000:] = True
    cl = P.cluster_masks([s1, s2, s3], [0.9, 0.8, 0.7], [0, 1, 0])
    assert sorted(len(c) for c in cl) == [1, 2]
    lab, keep = P.lift_labels(6000, [s1, s2, s3], [0.9, 0.8, 0.7], cl)
    assert len(keep) == 2 and set(np.unique(lab)) == {1, 2}


def test_topk_names():
    from eval import sp2_filter as F
    h = w = 20
    ms = np.stack([box_mask(h, w, 0, 0, 5, 5), box_mask(h, w, 6, 6, 10, 10), box_mask(h, w, 12, 12, 18, 18)])
    d = {"food": (ms, np.array([0.9, 0.8, 0.7])), "a": (ms, np.array([0.9, 0.5, 0.2]))}
    o = F.filter_dets(d, ["a"], {"topk": "count"}, {"a": 2})
    assert len(o["a"][1]) == 2 and len(o["food"][1]) == 3
    o = F.filter_dets(d, ["a"], {"topk": 1})
    assert len(o["a"][1]) == 1
    o = F.filter_dets(d, ["a"], {"topk": "count", "rel": 0.7}, {"a": 3})
    assert len(o["a"][1]) == 1
