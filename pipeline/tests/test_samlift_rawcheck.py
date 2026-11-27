import numpy as np

from eval.samlift_rawcheck import class_2d, item_2d


def test_item_2d_clean_merged_missing():
    g = np.zeros((40, 80), np.uint8)
    g[:, :20], g[:, 20:40], g[:, 40:60] = 1, 2, 3              # three items, 800 px each
    r = np.zeros((40, 80), np.uint16)
    r[:, :20] = 1000                                           # item 1: own clean mask
    r[:, 20:60] = 1001                                         # items 2 and 3 share one mask
    st = item_2d({0: r}, {0: g})
    assert class_2d(st[1]) == "clean_2d"
    assert class_2d(st[2]) == "merged_2d" and class_2d(st[3]) == "merged_2d"
    r[:, 40:60] = 0                                            # item 3 loses its mask entirely
    r[:, 20:40] = 1001
    assert class_2d(item_2d({0: r}, {0: g})[3]) == "no_mask"
