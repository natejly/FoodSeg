import numpy as np
from PIL import Image

from eval import samprompt_dump as sd
from eval import samprompt_critic as sc
from eval.samprompt_score import compare, frame_rows


def blobs():
    m = np.zeros((120, 200), bool)
    a, b = m.copy(), m.copy()
    a[20:100, 20:95] = True
    b[20:100, 105:180] = True
    return a, b


def test_phrase():
    assert sd.phrase("toast-with-strawberry-jam", "nat") == "toast with strawberry jam"
    assert sd.phrase("blueberries", "sing") == "blueberry" and sd.phrase("hummus", "sing") == "hummus"
    assert sd.phrase("and cheese", "full", {"and cheese": "mac and cheese"}) == "mac and cheese"
    assert sd.phrase("costco-salad-sushi-roll-2", "nat") == "costco salad sushi roll"
    assert sd.phrase("chicken-wings", "sing") == "chicken wing"


def test_frame_rows_own_multi_missed():
    a, b = blobs()
    gt = np.zeros(a.shape, np.uint8)
    gt[a], gt[b] = 1, 2
    raw = np.zeros(a.shape, np.uint16)
    raw[a | b] = 1000                                   # one instance over both items -> multi
    assert {r["status"] for r in frame_rows({0: raw}, {0: gt})} == {"multi"}
    raw[:] = 0
    raw[a], raw[b] = 1000, 1001                         # clean
    assert {r["status"] for r in frame_rows({0: raw}, {0: gt})} == {"own"}
    raw[b] = 0                                          # item 2 has no instance
    assert sorted(r["status"] for r in frame_rows({0: raw}, {0: gt})) == ["missed", "own"]


def test_compare_identical_is_zero():
    d = {f"s{i}": {"frames": {"own": i % 3}, "n": 4} for i in range(8)}
    assert compare(d, d)[0] == 0.0


def test_resolve_accept_rule():
    a, b = blobs()
    parent = a | b
    out = sd.resolve([(0.9, a), (0.8, b)], parent, 0.7)
    assert len(out) == 2
    assert sd.resolve([(0.9, a)], parent, 0.7) is None                      # one piece only
    assert sd.resolve([(0.9, a), (0.8, a)], parent, 0.7) is None            # second piece fully overlapped
    tiny = np.zeros_like(a)
    tiny[20:22, 20:22] = True
    assert sd.resolve([(0.9, a), (0.8, tiny)], parent, 0.7) is None          # piece < 10 %


def test_seeds_find_two_blobs():
    a, b = blobs()
    img = np.zeros((*a.shape, 3), np.uint8)
    img[a] = (200, 40, 40)
    img[b] = (40, 200, 40)
    xs = sorted(x for x, _ in sd.seeds_dt(a | b, Image.fromarray(img))[:2])
    assert xs[0] < 100 < xs[1]
    xs = sorted(x for x, _ in sd.seeds_col(a | b, Image.fromarray(img)))
    assert len(xs) == 2 and xs[0] < 100 < xs[1]


def test_multi_label_and_features():
    a, b = blobs()
    gt = np.zeros(a.shape, np.uint8)
    gt[a], gt[b] = 1, 2
    assert sc.multi_label(a | b, gt) == 1 and sc.multi_label(a, gt) == 0
    img = np.zeros((*a.shape, 3), np.uint8)
    img[a], img[b] = (200, 40, 40), (40, 200, 40)
    lab, grad = sc.frame_inputs(Image.fromarray(img))
    two = sc.features(lab, grad, sc._small(a | b), 0.9, "food", [("rice", sc._small(a))])
    one = sc.features(lab, grad, sc._small(a), 0.9, "food", [])
    assert len(two) == len(sc.FEATURES) == len(one)
    k = sc.FEATURES.index("c_dist")
    assert two[k] > one[k] + 20                       # colour bimodality separates the two-item mask


def test_union_drops_duplicates():
    a, b = blobs()
    d1 = (np.stack([a]), np.array([0.9], np.float32))
    d2 = (np.stack([a, b]), np.array([0.8, 0.7], np.float32))
    ms, ss = sd.union(d1, d2)
    assert len(ms) == 2 and ss[0] > ss[1]                                   # a (duplicate) dropped, b added


def _run(items):                                  # items: [(gid, name, owner)]
    gi = [dict(id=g, name=n, scored=True, status="matched" if o else "dropped", owner=o, volume_ml=10.0, touch=0.0) for g, n, o in items]
    owners = {}
    for g, n, o in items:
        owners[str(o)] = owners.get(str(o), dict(n_gt=0, target_ml=10.0)) | {"n_gt": owners.get(str(o), dict(n_gt=0))["n_gt"] + 1}
    return {"items": [{"id": o, "volume_ml": 1.0} for o in {o for _, _, o in items if o}], "gt_match": {"gt_items": gi, "items": {k: v for k, v in owners.items() if k != "0"}}}


def test_taxo():
    from eval.samprompt_taxo import taxo
    c = taxo({"a": _run([(1, "rice", 1), (2, "Rice", 1), (3, "dal", 2), (4, "egg", 2), (5, "pea", 3), (6, "x", 0)])})
    assert (c["same-name"], c["other-name"], c["alone"], c["unmatched"]) == (2, 2, 1, 1)
