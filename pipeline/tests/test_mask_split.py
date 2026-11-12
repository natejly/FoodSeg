import numpy as np

from foodscan.mask_split import SplitOpts, split_mask, split_raw, _merge_similar


def frame(h=60, w=80, dz=0.02, dlab=30.0):
    z = np.full((h, w), 0.4, np.float32)
    z[:, w // 2:] += dz
    lab = np.zeros((h, w, 3), np.float32)
    lab[..., 0] = 50
    lab[:, w // 2:, 0] += dlab
    nrm = np.zeros((h, w, 3), np.float32)
    nrm[..., 2] = 1
    return dict(lab=lab, z=z, nrm=nrm), np.ones((h, w), bool)


def test_two_items_split():
    L, m = frame()
    part = split_mask(m, L, SplitOpts())
    assert part is not None and len(set(np.unique(part)) - {0}) == 2
    assert len(set(part[:, :30].ravel())) == 1 and part[0, 0] != part[0, -1]


def test_same_colour_crease_not_split():
    L, m = frame(dlab=0.0)            # depth step only, same colour: one food
    assert split_mask(m, L, SplitOpts()) is None


def test_flat_uniform_not_split():
    L, m = frame(dz=0.0, dlab=0.0)
    assert split_mask(m, L, SplitOpts()) is None


def test_colour_only_split():
    L, m = frame(dz=0.0)
    assert split_mask(m, L, SplitOpts(seeds="colour")) is not None


def test_merge_similar():
    L, _ = frame(dlab=3.0)
    part = np.ones(L["z"].shape, np.int32)
    part[:, 40:] = 2
    assert len(set(np.unique(_merge_similar(part, L, 10.0))) - {0}) == 1


def test_freed_buckets():
    from eval.samlift_freed import buckets
    ov = {"cnt": {"1,5": 100, "2,6": 100, "2,7": 80, "3,8": 40, "3,5": 40}}
    assert buckets(ov, 1, 5)[0] == "contaminated"      # label 5 holds 140 pts, 100 on item 1 (0.71)
    assert buckets(ov, 2, 6)[0] == "fragmented"        # item 2 split across 6 and 7
    assert buckets(ov, 3, 8)[0] == "fragmented"
    assert buckets({"cnt": {"1,5": 100}}, 1, 5)[0] == "clean"
