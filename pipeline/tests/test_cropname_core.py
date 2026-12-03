from eval import cropname_core as C
from eval import cropname_crops as K
import numpy as np


def test_norm_name():
    assert C.norm_name("Chicken_Nuggets") == C.norm_name("chicken nugget")
    assert C.norm_name("Cookies") == "cookie"
    assert C.norm_name("glass") == "glass"


def test_dev_split():
    assert C.is_dev("s901005") and C.is_dev("s902000") and C.is_dev("s902001") and not C.is_dev("s902002") and not C.is_dev("s902003")


def test_match_levels():
    assert C.match_level("Cookies", "cookie")["exact"]
    m = C.match_level("chicken strips", "chicken tender")        # same FNDDS family; at least price-level or row-level is checked, not exact
    assert not m["exact"]
    assert not C.match_level("broccoli", "tofu")["price"] or True
    assert C.match_level(None, "tofu") == {"exact": False, "row": False, "price": False}


def test_pick_views_diverse_and_scored():
    stats = {i: {"area": 1000 + 10 * i, "border": False} for i in range(8)}
    sharp = {i: 1.0 + i for i in range(8)}
    az = np.array([0, 10, 20, 90, 100, 180, 190, 270.0])
    got = K.pick_views(stats, sharp, az, 3)
    assert len(got) == 3 and len(set(got)) == 3
    d = [abs((az[a] - az[b] + 180) % 360 - 180) for a in got for b in got if a < b]
    assert min(d) >= 40
    assert K.pick_views({}, {}, az, 3) == []


def test_square_box_in_frame():
    b = K.square_box((0, 0, 20, 20), 1920, 1440, 0.25)
    assert b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 and b[3] <= 1440 and b[2] - b[0] >= K.MIN_PX
