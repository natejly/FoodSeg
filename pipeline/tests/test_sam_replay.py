import numpy as np
import pytest
from PIL import Image

from foodscan.sam_replay import ReplayBackend, save_dump


def test_roundtrip(tmp_path):
    rng = np.random.default_rng(0)
    prompts = ["food", "egg"]
    frames = [{"food": (rng.random((3, 7, 9)) > 0.5, np.array([.9, .5, .2], np.float32)),
               "egg": (np.zeros((0, 7, 9), bool), np.zeros(0, np.float32))} for _ in range(2)]
    save_dump(tmp_path / "d.npz", prompts, frames)
    b = ReplayBackend(tmp_path / "d.npz")
    for fi in range(2):
        st = b.set_image(Image.new("RGB", (9, 7)))
        m, s = b.detect(st, "food")
        assert (m == frames[fi]["food"][0]).all() and (s == frames[fi]["food"][1]).all()
        m, s = b.detect(st, "egg")
        assert m.shape == (0, 7, 9) and len(s) == 0
    with pytest.raises(KeyError, match="not in the SAM dump"):
        b.detect(st, "pizza")
    with pytest.raises(IndexError):
        b.set_image(Image.new("RGB", (9, 7)))
