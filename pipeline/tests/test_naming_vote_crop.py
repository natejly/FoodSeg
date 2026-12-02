"""Naming helpers: multi-view vote, tight crop geometry, projected food box, FNDDS vocabulary."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan import naming  # noqa: E402
from _data_gate import needs_fndds  # noqa: E402


def it(*names):
    return [{"name": n, "ingredients": [], "container": "table"} for n in names]


def test_vote_majority_and_ties():
    # joint says egg, two of three views say tuna salad -> 2 of 4 voters: tie, joint (first) wins ordering
    out = naming.vote_items([it("egg"), it("tuna salad"), it("tuna salads"), it("egg")])
    assert [o["name"] for o in out] == ["egg", "tuna salad"] and out[0]["votes"] == 0.5
    # majority drops the minority item
    out = naming.vote_items([it("kiwi", "sweet potato"), it("kiwi", "sweet potato"), it("kiwi")])
    assert [o["name"] for o in out] == ["kiwi", "sweet potato"]
    out = naming.vote_items([it("kiwi", "sweet potato"), it("kiwi"), it("kiwi"), it("kiwi")])
    assert [o["name"] for o in out] == ["kiwi"]
    # no name reaches the threshold -> still one answer (most voted, first-seen on ties); empty answers are ignored
    assert [o["name"] for o in naming.vote_items([it("a"), it("b"), it("c")], min_frac=0.9)] == ["a"]
    assert naming.vote_items([[], []]) == []


def test_project_box_and_crop():
    T = np.eye(4)   # camera at the origin looking along +Z
    f = SimpleNamespace(T_wc=T, K_rgb=np.array([[500.0, 0, 480], [0, 500.0, 360], [0, 0, 1]]), rgb_size=(960, 720))
    rng = np.random.default_rng(0)
    pts = np.c_[rng.uniform(-0.05, 0.05, (500, 2)), np.full(500, 0.5)]   # 10 cm square at 50 cm: ~100 px wide, centred
    x0, y0, x1, y1 = naming.project_box(f, pts)
    assert 420 < x0 < 440 and 520 < x1 < 540 and 300 < y0 < 320
    assert naming.project_box(f, pts[:5]) is None and naming.project_box(f, pts - [0, 0, 1.0]) is None   # too few / behind camera
    rgb = np.zeros((720, 960, 3), np.uint8)
    c = naming.crop_view(rgb, (x0, y0, x1, y1), side=400)
    assert max(c.shape[:2]) == 400 and abs(c.shape[0] - c.shape[1]) <= 2    # square, min size 0.2 x frame width, upscaled
    assert naming.crop_view(rgb, None) is rgb


@needs_fndds
def test_fndds_vocab_maps_and_excludes():
    v = naming.fndds_vocab()
    assert len(v) > 1000 and "steak" in v and "sweet potato" in v          # 'tea' must not eat 'steak'
    assert not [x for x in v if x in naming.GENERIC or "juice" in x.split() or "formula" in x.split()]
    s = naming._schema(naming.PROMPT_SPECIFIC, ["a", "b"])
    assert s["properties"]["items"]["items"]["properties"]["name"]["enum"] == ["a", "b"]
