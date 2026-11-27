"""foodscan.amodal_fill: inert without neighbours, skips leaf/topping kinds, adds >= 0 and records the pre-add volume (random-weight checkpoint)."""
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from amodal.train import UNet  # noqa: E402
from foodscan.amodal_fill import apply_amodal_fill, hidden_added_ml, load_model  # noqa: E402
from foodscan.volume import Plane  # noqa: E402


def blob(cx, cy, r, h, n=4000, seed=0):
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * np.pi, n); rr = r * np.sqrt(rng.uniform(0, 1, n))
    x, y = cx + rr * np.cos(a), cy + rr * np.sin(a)
    return np.c_[x, y, h * (1 - (rr / r) ** 2) + 0.004]


@pytest.fixture(scope="module")
def ckpt(tmp_path_factory):
    torch.manual_seed(0)
    p = tmp_path_factory.mktemp("ck") / "m.pt"
    torch.save(dict(sds=[UNet(c=4).state_dict()], thr=0.3, kcal=0.85, c=4), p)
    return p


plane = Plane(np.array([0.0, 0.0, 1.0]), 0.0)


def test_single_item_adds_exactly_zero(ckpt):
    xyz = blob(0, 0, 0.04, 0.03); lab = np.ones(len(xyz), int)
    assert hidden_added_ml(xyz, lab, plane, [1], load_model(ckpt)) == {1: 0.0}


def test_neighbour_nonnegative_and_skip_kinds(ckpt):
    xyz = np.r_[blob(0, 0, 0.04, 0.03, seed=1), blob(0.06, 0, 0.04, 0.06, seed=2)]; lab = np.r_[np.ones(4000, int), np.full(4000, 2)]
    items = [{"id": 1, "kind": "pile", "volume_ml": 50.0, "mass_volume_ml": 50.0}, {"id": 2, "kind": "leaf", "volume_ml": 70.0}]
    info = apply_amodal_fill(items, xyz, lab, plane, ckpt)
    assert items[1]["amodal_added_ml"] == 0.0 and items[1]["volume_ml"] == 70.0 and "volume_ml_before_amodal" not in items[1]
    a = items[0]["amodal_added_ml"]
    assert a >= 0.0 and np.isfinite(a) and info["added_ml_total"] == a
    assert items[0]["volume_ml"] == pytest.approx(50.0 + a) and items[0]["mass_volume_ml"] == pytest.approx(50.0 + a)
