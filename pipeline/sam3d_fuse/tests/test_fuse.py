"""End-to-end check on an analytic scene: a sphere on a table seen by a rendered orbit. Carve -> capture -> fuse.
Checks: fused with an all-True prior reproduces the shell-only carve volume exactly; with the true sphere as prior the volume stays within a few % of truth;
a prior that is too small removes volume; the harmonic closure is a valid bool per unobservable voxel. Run: cd pipeline; python -m pytest sam3d_fuse/tests -q"""
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from foodscan import volume as V  # noqa: E402
from sam3d_fuse import fuse as F  # noqa: E402
from sam3d_fuse.sdf import MeshSDF  # noqa: E402

R0, C0 = 0.04, np.array([0.0, 0.0, 0.04])
TRUE_ML = 4 / 3 * np.pi * R0 ** 3 * 1e6


def render_views(n=20, elev=40.0, dist=0.35, w=160, h=120, f=200.0):
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
    views = []
    for k in range(n):
        az = 2 * np.pi * k / n
        e = np.radians(elev)
        cam = C0 + dist * np.array([np.cos(e) * np.cos(az), np.cos(e) * np.sin(az), np.sin(e)])
        z = (C0 - cam) / np.linalg.norm(C0 - cam)
        x = np.cross(z, [0, 0, 1.0])
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        Rm = np.stack([x, y, z], 1)
        T = np.eye(4)
        T[:3, :3], T[:3, 3] = Rm, cam
        v, u = np.mgrid[0:h, 0:w]
        d = np.stack([(u - K[0, 2]) / f, (v - K[1, 2]) / f, np.ones_like(u, float)], -1) @ Rm.T
        oc = cam - C0
        b = d @ oc
        a = (d * d).sum(-1)
        disc = b * b - a * (oc @ oc - R0 ** 2)
        ts = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / a, np.inf)
        tt = np.where(d[..., 2] < -1e-9, -cam[2] / d[..., 2], np.inf)
        depth = np.minimum(ts, tt)
        views.append((K, T, np.where(np.isfinite(depth), depth, 0.0)))
    return views


def build():
    views = render_views()
    sph = trimesh.creation.icosphere(subdivisions=4, radius=R0)
    sph.apply_translation(C0)
    pts = np.asarray(trimesh.sample.sample_surface(sph, 20000, seed=0)[0])
    pts = pts[pts[:, 2] > 0.004]
    plane = V.Plane(np.array([0.0, 0.0, 1.0]), 0.0)
    ps = {}
    orig = V.carve_interface

    def wrap(keep, keep0, *a, **k):
        ps["keep0"] = keep0.copy()
        return orig(keep, keep0, *a, **k)

    V.carve_interface = wrap
    try:
        _, info = V.carve_item_volume(pts, plane, views, None, None, margin=0.002, interface=True)
    finally:
        V.carve_interface = orig
    cap = dict(item_pts=pts, plane=plane, views=views, margin=0.002, min_votes=info["min_votes"], grid=info["grid"], iface_args={"keep0": ps["keep0"]})
    return cap, sph


def test_fuse_chain():
    cap, sph = build()
    ctx = F.make_ctx(cap, 0.0005)
    shell = F.shell_volume_ml(ctx, ctx.S)
    assert abs(shell / TRUE_ML - 1) < 0.08, (shell, TRUE_ML)
    assert ctx.U.sum() > 0 and (ctx.U & ~ctx.S).sum() == 0
    allp = np.ones(len(ctx.idxU), bool)
    assert abs(F.shell_volume_ml(ctx, F.fused_set(ctx, allp)) - shell) < 1e-6
    sd = MeshSDF(sph)
    fused = F.shell_volume_ml(ctx, F.fused_set(ctx, sd(ctx.posU) <= 0.001))
    assert abs(fused / TRUE_ML - 1) < 0.08, (fused, TRUE_ML)
    small = trimesh.creation.icosphere(subdivisions=4, radius=0.8 * R0)
    small.apply_translation(C0)
    f_small = F.shell_volume_ml(ctx, F.fused_set(ctx, MeshSDF(small)(ctx.posU) <= 0.0))
    assert f_small < 0.85 * shell                       # a too-small prior removes volume from the unobservable zone
    h = F.harmonic_completion(ctx)
    assert h.dtype == bool and len(h) == len(ctx.idxU)
    sd_free = F.SurvivorDist(ctx)
    assert sd_free(C0[None])[0] == 0.0 and sd_free(np.array([[0, 0, 0.3]]))[0] > 0.15
