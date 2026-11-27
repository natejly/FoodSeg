import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from eval.mask_perturb import perturb_dir, perturb_label_map  # noqa: E402


def _m():
    m = np.zeros((80, 100), np.uint8)
    m[20:40, 20:40] = 1
    m[20:40, 41:60] = 2          # touching neighbour (1 px gap)
    m[60:70, 10:90] = 254        # container strip
    return m


def test_dilate_erode_and_labels():
    m = _m()
    for k in (-3, -2, -1, 1, 2, 3):
        p = perturb_label_map(m, {"dilate": k})
        a0, a1 = (m == 1).sum(), (p == 1).sum()
        assert (a1 > a0) == (k > 0) and (a1 < a0) == (k < 0)
        assert ((m == 254) & (p != 254)).sum() == 0 or k > 0          # the container only yields to a growing food label
        assert not ((p == 1) & (p == 2)).any()
    p = perturb_label_map(m, {"dilate": 3})
    assert (p[(m == 2)] == 2).all()                                    # growth never overwrites another food label
    assert np.array_equal(perturb_label_map(m, {}), m)


def test_noise_is_deterministic_and_seeded():
    m = _m()
    s = {"noise": 1.5, "seed": 3}
    a, b = perturb_label_map(m, s, "000001.png"), perturb_label_map(m, s, "000001.png")
    assert np.array_equal(a, b)
    assert not np.array_equal(a, perturb_label_map(m, {**s, "seed": 4}, "000001.png"))
    assert not np.array_equal(a, perturb_label_map(m, s, "000002.png"))
    assert 0.8 < (a == 1).sum() / (m == 1).sum() < 1.25 and set(np.unique(a)) <= set(np.unique(m))


def test_dir(tmp_path):
    src, dst = tmp_path / "s", tmp_path / "d" / "masks"
    src.mkdir()
    Image.fromarray(_m()).save(src / "000000.png")
    (src / "instances.json").write_text(json.dumps({"1": {"name": "a"}}))
    perturb_dir(src, dst, {"dilate": 1})
    assert (dst / "instances.json").exists() and (np.asarray(Image.open(dst / "000000.png")) == 1).sum() > 400
