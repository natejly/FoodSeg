import numpy as np

from eval import heat_core as H
from eval.heat_h3 import split_instances


def _blob(cx, cy, n=400, r=0.02, h=0.02, seed=0):
    rng = np.random.default_rng(seed)
    a = rng.random(n) * 2 * np.pi
    rr = r * np.sqrt(rng.random(n))
    x, y = cx + rr * np.cos(a), cy + rr * np.sin(a)
    z = h * (1 - (rr / r) ** 2)
    return np.c_[x, y, z]


def _graph(P, r=0.004):
    ii, jj, _ = H.knn_graph(P, k=8, radius=r)
    return ii, jj


def test_count_components_joined_and_split():
    # name 0 = two separate blobs but count 1 -> one instance; name 1 = one merged blob (two touching lumps) but count 2 -> watershed split
    A, B = _blob(0.00, 0.0, seed=1), _blob(0.10, 0.0, seed=2)
    C = np.r_[_blob(0.00, 0.12, r=0.02, h=0.03, seed=3), _blob(0.035, 0.12, r=0.02, h=0.03, seed=4)]
    P = np.r_[A, B, C]
    name = np.r_[np.zeros(len(A) + len(B), int), np.ones(len(C), int)]
    ii, jj = _graph(P)
    inst, names_of = split_instances(name, 2, [1, 2], P, P[:, 2], ii, jj, min_pts=40)
    assert names_of.count(0) == 1 and names_of.count(1) == 2
    assert len(np.unique(inst[name == 0])) == 1 and len(np.unique(inst[name == 1])) == 2
    assert (inst > 0).all()


def test_small_fragment_joins_nearest_instance_and_background_stays_zero():
    A, B = _blob(0.0, 0.0, seed=5), _blob(0.12, 0.0, seed=6)
    frag = _blob(0.025, 0.0, n=30, r=0.003, seed=7)                # tiny piece next to A, disconnected at this radius
    P = np.r_[A, B, frag, _blob(0.3, 0.3, seed=8)]
    name = np.r_[np.zeros(len(A) + len(B) + len(frag), int), np.full(400, 2)]   # 2 = background (n_names = 2)
    ii, jj = _graph(P, 0.003)
    inst, names_of = split_instances(name, 2, [2, 1], P, P[:, 2], ii, jj, min_pts=20)
    assert names_of == [0, 0]                                       # two instances of name 0, none for the empty name 1 or the background
    assert (inst[name == 2] == 0).all()
    assert len(np.unique(inst[len(A) + len(B):len(A) + len(B) + len(frag)])) == 1 and inst[len(A) + len(B)] == inst[0]
