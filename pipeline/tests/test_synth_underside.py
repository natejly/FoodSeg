"""Hidden-underside / contact GT on a sphere resting on a plane, plus the object-disjoint split writer."""
import json

import numpy as np

from synth.finalize import CONTACT_EPS_M, mark_visible
from synth.manifest import split_pool, write_splits


def _depth(K, c2w, P_sphere_c, r, w=320, h=240):
    """Analytic z-depth of a sphere (centre c, radius r) over the plane z = 0, camera Blender axes."""
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    d_cam = np.stack([(u - K[0, 2]) / K[0, 0], -(v - K[1, 2]) / K[1, 1], -np.ones_like(u)], -1)   # z = -1 rays
    d = d_cam @ c2w[:3, :3].T
    o = c2w[:3, 3]
    with np.errstate(all="ignore"):
        t_plane = np.where(d[..., 2] < 0, -o[2] / d[..., 2], np.inf)
        b = ((o - P_sphere_c) * d).sum(-1)
        disc = b ** 2 - (d * d).sum(-1) * (((o - P_sphere_c) ** 2).sum() - r ** 2)
        t_s = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (d * d).sum(-1), np.inf)
    return np.minimum(t_plane, t_s)       # |d_cam z| = 1, so ray parameter = z-depth


def test_sphere_underside_hidden_and_contact():
    r, c = 0.03, np.array([0.0, 0.0, 0.03])
    rng = np.random.default_rng(0)
    u = rng.normal(size=(20000, 3))
    P = c + r * u / np.linalg.norm(u, axis=1, keepdims=True)
    K = np.array([[300.0, 0, 160], [0, 300.0, 120], [0, 0, 1]])
    vis = np.zeros(len(P), bool)
    for az in np.linspace(0, 2 * np.pi, 8, endpoint=False):     # orbit at 45 deg elevation, 0.3 m
        cam = np.array([0.3 * np.cos(az) * 0.707, 0.3 * np.sin(az) * 0.707, 0.3 * 0.707 + 0.03])
        z = (c - cam) / np.linalg.norm(c - cam)                  # forward
        x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x)
        y = np.cross(x, z)
        c2w = np.eye(4); c2w[:3, :3] = np.stack([x, y, -z], 1); c2w[:3, 3] = cam
        mark_visible(vis, P, c2w, K, _depth(K, c2w, c, r))
    low = P[:, 2] < 0.007                                        # the cap touching the plane
    assert not vis[low].any(), "underside cap must be hidden"
    assert vis[P[:, 2] > 0.04].mean() > 0.95, "upper hemisphere must be seen"
    assert 0.6 < vis.mean() < 0.95                              # upper hemisphere plus the sides; not the cap
    assert (P[:, 2] <= CONTACT_EPS_M).sum() > 0 and ((P[:, 2] <= CONTACT_EPS_M) <= low).all()


def test_splits_object_disjoint_and_written_once(tmp_path):
    rng = np.random.default_rng(1)
    rows = [{"scan": f"s{i}", "ok": True, "categories": [f"c{rng.integers(30)}"],
             "assets": [f"a{rng.integers(60)}", f"a{rng.integers(60)}"]} for i in range(300)]
    p = tmp_path / "splits.json"
    sp = write_splits(rows, p)
    assert write_splits(rows, p) is None and json.loads(p.read_text()) == sp
    by = {r["scan"]: r for r in rows}
    A = {k: {a for s in sp[k] for a in by[s]["assets"]} for k in ("train", "val", "test")}
    H = {k: set(v) for k, v in sp["heldout_assets"].items()}
    assert H["val"] and H["test"] and not (H["val"] & H["test"])
    assert not (A["train"] & (H["val"] | H["test"])) and not (A["val"] & H["test"]) and not (A["test"] & H["val"])
    assert sum(len(sp[k]) for k in ("train", "val", "test", "novel")) == 300
    assert len(sp["novel_categories"]) == 10 and all(len(sp[k]) for k in ("train", "val", "test", "novel"))

    food = [{"id": f"a{i}", "category": f"c{i % 30}"} for i in range(60)]
    pools = {k: {a["id"] for a in split_pool(food, sp, k)} for k in ("train", "val", "test", "novel")}
    assert pools["val"] == set(sp["heldout_assets"]["val"]) and not pools["val"] & pools["train"]
    assert not pools["test"] & (pools["train"] | pools["val"]) and not pools["novel"] & pools["train"]


def test_leaf_mass_uses_bulk_density_on_envelope():
    """A procedural leaf stack's as-served density multiplies the GT envelope, not the 0.6 mm solid sheets (was ~6x too small)."""
    from synth.density import density_for
    from synth.itemstats import item_gt_stats
    rng = np.random.default_rng(0)
    xy = rng.uniform(-0.04, 0.04, (4000, 2)); z = rng.uniform(0.0, 0.03, 4000)
    xyz = np.c_[xy, z].astype(np.float32); lab = np.full(4000, 1)
    it = {"id": 1, "category": "kale", "volume_ml": 5.0, "mass_g": 5.0 * 0.2, "mass_source": "density", "density_g_ml": density_for("kale"),
          "shape": {"kind": "leaves"}}
    item_gt_stats({"items": [it], "world_to_arkit": np.eye(4).tolist()}, xyz, lab)
    assert density_for("kale") == 0.089                       # USDA / mf3d table, not an unsourced 0.20
    assert it["volume_envelope_ml"] > 30 and it["mass_source"] == "density_envelope"
    assert abs(it["mass_g"] - it["volume_envelope_ml"] * 0.089) < 1e-9 and it["mass_g"] > 5.0 * 0.089 * 3
