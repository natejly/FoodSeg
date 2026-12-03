"""gsrecon: checks of eval.gsr_common / eval.gsr_diffvox on an analytic scene (textured table plane + sphere) with perturbed poses: se(3) maths, TSDF initialisation (surface at the right place),
ray-marched rendering, and the joint fit recovering the poses (depth-only and photometric)."""
import importlib.util
import tempfile
from pathlib import Path

import numpy as np
import pytest

torch_ok = importlib.util.find_spec("torch") is not None
needs_torch = pytest.mark.skipif(not torch_ok, reason="torch (cluster env)")
CVm = np.diag([1.0, -1.0, -1.0, 1.0])
W, H, DW, DH = 320, 240, 40, 30
FX = 300.0
KM = np.array([[FX, 0, W / 2], [0, FX, H / 2], [0, 0, 1.0]])
SPH_C, SPH_R = np.array([0.0, 0.03, 0.0]), 0.03


def tex(P):
    return 0.5 + 0.25 * np.sin(P[:, 0] * 170 + 1.0) * np.cos(P[:, 2] * 140) + 0.2 * np.sin((P[:, 0] + P[:, 1] * 1.3 + P[:, 2]) * 260 + 0.3) + 0.1 * np.sin(P[:, 1] * 400)


def look_at(eye, target=np.array([0.0, 0.02, 0.0])):
    z = target - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 1.0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, y, z], 1)
    T[:3, 3] = eye
    return T                                              # OpenCV c2w


def render(Tcv, w, h, K):
    """Analytic ray cast: depth (z) and gray."""
    v, u = np.mgrid[0:h, 0:w]
    rc = np.stack([(u + 0.5 - K[0, 2]) / K[0, 0], (v + 0.5 - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1).reshape(-1, 3)
    rw = rc @ Tcv[:3, :3].T
    o = Tcv[:3, 3]
    z = np.full(len(rw), np.inf)
    # plane y = 0
    with np.errstate(divide="ignore", invalid="ignore"):
        tp = -o[1] / rw[:, 1]
    z = np.where((tp > 0.05), tp, z)
    # sphere
    oc = o - SPH_C
    a = (rw * rw).sum(1)
    b = 2 * (rw @ oc)
    c = oc @ oc - SPH_R ** 2
    disc = b * b - 4 * a * c
    ts = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
    z = np.where((disc > 0) & (ts > 0.05) & (ts < z), ts, z)
    P = o + rw * z[:, None]
    g = np.where(np.isfinite(z), tex(np.where(np.isfinite(P), P, 0)), 0.0)
    return np.where(np.isfinite(z), z, 0).reshape(h, w).astype(np.float32), g.reshape(h, w).astype(np.float32)


def make_scene(root: Path, n=12, seed=0, t_noise=0.004, r_noise_deg=1.5, depth_noise=0.0):
    from PIL import Image
    rng = np.random.default_rng(seed)
    (root / "rgb").mkdir(parents=True)
    (root / "depth").mkdir()
    (root / "conf").mkdir()
    rows, G = [], []
    from scipy.spatial.transform import Rotation as Rot
    Kd = KM.copy()
    for i in range(n):
        ang = 2 * np.pi * i / n
        eye = np.array([0.3 * np.cos(ang), 0.22 + 0.03 * np.sin(3 * ang), 0.3 * np.sin(ang)])
        Tcv = look_at(eye)
        Gt = Tcv @ CVm                                     # ARKit c2w
        Gt = Gt.copy()
        z, g = render(Tcv, W, H, KM)
        zd, _ = render(Tcv, DW, DH, KM * np.array([[DW / W], [DH / H], [1.0]]))
        zd = zd + rng.normal(0, depth_noise, zd.shape).astype(np.float32) * (zd > 0)
        Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(root / "rgb" / f"{i:06d}.jpg", quality=97)
        zd.astype("<f4").tofile(root / "depth" / f"{i:06d}.f32")
        np.full((DH, DW), 2, np.uint8).tofile(root / "conf" / f"{i:06d}.u8")
        # perturbed exported pose
        dR = Rot.from_rotvec(rng.normal(0, np.radians(r_noise_deg) / np.sqrt(3), 3)).as_matrix()
        E = Gt.copy()
        E[:3, :3] = dR @ Gt[:3, :3]
        E[:3, 3] = Gt[:3, 3] + rng.normal(0, t_noise / np.sqrt(3), 3)
        rows.append({"index": i, "intrinsics": KM.tolist(), "transform": E.tolist(), "imageWidth": W, "imageHeight": H, "depthWidth": DW, "depthHeight": DH})
        G.append(Gt)
    import json
    (root / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return np.array(G)


def test_so3_exp_and_delta():
    if not torch_ok:
        pytest.skip("torch")
    import torch
    from eval import gsr_diffvox as D
    w = torch.tensor([[0.0, 0.0, 0.0], [0.3, -0.2, 0.1]], dtype=torch.float64)
    R = D.so3_exp(w)
    assert torch.allclose(R[0], torch.eye(3, dtype=torch.float64))
    assert torch.allclose(R[1] @ R[1].T, torch.eye(3, dtype=torch.float64), atol=1e-12)
    assert abs(float(torch.linalg.det(R[1])) - 1) < 1e-12
    th = float(w[1].norm())
    assert abs(float(torch.acos((R[1].trace() - 1) / 2)) - th) < 1e-9
    R0 = torch.eye(3, dtype=torch.float64)[None].repeat(2, 1, 1)
    t0 = torch.tensor([[1.0, 0, 0], [0, 1.0, 0]], dtype=torch.float64)
    xi = torch.zeros(2, 6, dtype=torch.float64)
    xi[:, 3:] = torch.tensor([0.01, 0.0, 0.0], dtype=torch.float64)
    R2, t2 = D.apply_delta(R0, t0, xi, torch.zeros(3, dtype=torch.float64))
    assert torch.allclose(t2 - t0, xi[:, 3:])


def test_common_geometry():
    from eval import gsr_common as C
    s, R, t = C.umeyama_sim3(np.random.default_rng(0).normal(size=(30, 3)), np.zeros((30, 3)))
    a = np.random.default_rng(1).normal(size=(40, 3))
    from scipy.spatial.transform import Rotation as Rot
    Rt = Rot.from_rotvec([0.1, 0.2, -0.1]).as_matrix()
    s, R, t = C.umeyama_sim3(a, 1.01 * a @ Rt.T + [0.1, 0, 0])
    assert abs(s - 1.01) < 1e-9 and np.allclose(R, Rt, atol=1e-9)
    P = np.tile(np.eye(4), (5, 1, 1))
    P[:, :3, 3] = a[:5]
    d = C.frame_drift(P, P)
    assert abs(d["scale_pct"]) < 1e-9 and d["up_drift_deg"] < 1e-6
    ids = C.subset_indices(96, 24)
    assert len(ids) == 24 and set(C.subset_indices(96, 12)) <= set(C.subset_indices(96, 24)) <= set(C.subset_indices(96, 48))


@needs_torch
def test_tsdf_render_and_fit():
    import torch
    from eval import gsr_common as C
    from eval import gsr_diffvox as D
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "scene"
        G = make_scene(root)
        sc = C.load_scene(root)
        lo, hi, info = C.analysis_box(sc, half_xz=0.12, below=0.02, above=0.06)
        assert abs(info["y_table"]) < 0.006, info
        # TSDF with the exact poses: surface at the right place
        scg = C.load_scene(root, poses=G)
        cfg = D.Cfg(vox=0.004, trunc=0.012, half_xz=0.12, levels=((0.5, 1),), w_photo=0)
        m = D.Recon(scg, cfg, lo, hi, dev, None)
        m.init_tsdf()
        rend = m.render_depth().cpu().numpy()
        ok = np.isfinite(rend) & (scg.depth > 0)
        assert ok.mean() > 0.2
        err = np.abs(rend[ok] - scg.depth[ok])
        assert np.median(err) < 0.0025, np.median(err)
        pe0 = C.pose_error(sc.T_arkit, G)
        # fit from the perturbed poses, depth only and photometric
        res = {}
        for name, wp in (("depth", 0.0), ("photo", 1.0)):
            cfg = D.Cfg(vox=0.004, trunc=0.012, half_xz=0.12, levels=((0.25, 200), (0.5, 200), (1.0, 150)), w_photo=wp, px_depth=3000, px_photo=3000, views_per_it=6,
                        lr_pose_t=4e-4, lr_pose_r=4e-4, w_prior=0.0, anchor="none")
            torch.manual_seed(0)
            m = D.Recon(sc, cfg, lo, hi, dev, D.prep_images(sc, cfg.levels, cfg.blur_sigma_px, cfg.tex_ref, dev) if wp > 0 else None)
            m.init_tsdf()
            m.fit()
            P = m.poses_arkit()
            res[name] = C.pose_error(P, G)
        print("initial", pe0["rigid_t_med"], pe0["rigid_r_med"], "depth", res["depth"], "photo", res["photo"])
        assert res["photo"]["rigid_t_med"] < 0.85 * pe0["rigid_t_med"], (pe0, res)
        assert res["photo"]["rigid_r_med"] < 0.5 * pe0["rigid_r_med"], (pe0, res)
        assert res["depth"]["rigid_r_med"] < pe0["rigid_r_med"], (pe0, res)
