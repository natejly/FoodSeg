import numpy as np
import pytest

torch = pytest.importorskip("torch")
nn = torch.nn

from eval import name3d_uni3d as U


class StubVisual(nn.Module):
    """The attributes the point encoder uses from the timm EVA model."""

    def __init__(self, d=32):
        super().__init__()
        self.pos_drop = nn.Identity()
        self.blocks = nn.ModuleList([nn.Sequential(nn.Linear(d, d))])
        self.norm = nn.LayerNorm(d)
        self.fc_norm = nn.Identity()


def test_fps_starts_at_zero_and_spreads():
    g = torch.Generator().manual_seed(0)
    x = torch.rand(2, 300, 3, generator=g)
    idx = U.fps(x, 16)
    assert (idx[:, 0] == 0).all() and all(len(set(r.tolist())) == 16 for r in idx)
    d = torch.cdist(x[0][idx[0]], x[0][idx[0]]) + torch.eye(16) * 9
    rand = torch.cdist(x[0][:16], x[0][:16]) + torch.eye(16) * 9
    assert d.min() > rand.min()                                       # farthest-point samples are better spread than the first 16 points


def test_knn_matches_bruteforce():
    g = torch.Generator().manual_seed(1)
    x, c = torch.rand(1, 200, 3, generator=g), torch.rand(1, 5, 3, generator=g)
    idx = U.knn_point(7, x, c)
    brute = torch.cdist(c[0], x[0]).topk(7, largest=False).indices
    assert all(set(a.tolist()) == set(b.tolist()) for a, b in zip(idx[0], brute))


def test_point_encoder_shapes_and_state_dict_names():
    enc = U.PointcloudEncoder(StubVisual(32), 32, embed_dim=24, group_size=8, num_group=16, enc_dim=512)
    model = U.Uni3D(enc).eval()
    pc = torch.rand(2, 400, 6)
    out = model.encode_pc(pc)
    assert out.shape == (2, 24)
    keys = set(model.state_dict())
    for k in ("logit_scale", "point_encoder.encoder.first_conv.0.weight", "point_encoder.encoder.second_conv.3.bias", "point_encoder.encoder2trans.weight",
              "point_encoder.trans2embed.bias", "point_encoder.cls_token", "point_encoder.cls_pos", "point_encoder.pos_embed.0.weight", "point_encoder.visual.norm.weight"):
        assert k in keys, k


def test_load_points_normalisation_and_orientation(tmp_path):
    rng = np.random.default_rng(0)
    xyz = (rng.normal(size=(500, 3)) * [1.0, 2.0, 3.0] + [5.0, -2.0, 7.0]).astype(np.float32)
    np.savez(tmp_path / "p.npz", xyz=xyz, rgb=np.full((500, 3), 51, np.uint8))
    a = U.load_points(tmp_path / "p.npz", "asis", np.random.default_rng(1))
    assert a.shape == (U.NPOINTS, 6)                                  # fewer points than 10 000: resampled with replacement
    assert abs(np.linalg.norm(a[:, :3], axis=1).max() - 1.0) < 1e-5 and abs(a[:, :3].mean(0)).max() < 0.1
    assert np.allclose(a[:, 3:], 0.2)
    b = U.load_points(tmp_path / "p.npz", "swapyz", np.random.default_rng(1))
    assert np.allclose(b[:, 1].std(), a[:, 2].std(), rtol=1e-3)       # Y and Z swapped
