"""eval.surfbias_run.score_scene on a synthetic scene directory (box on a plate) with a stubbed foodscan.volume (open3d-free) and a fake run result."""
import json
import sys
import types
from dataclasses import dataclass

import numpy as np

from tests.test_surfbias_budget import BOX, VOX, box_points, capture


@dataclass
class _Plane:
    normal: np.ndarray
    d: float

    def height(self, pts):
        return pts @ self.normal + self.d

    def basis(self):
        n = self.normal
        a = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        u = np.cross(n, a)
        u /= np.linalg.norm(u)
        return u, np.cross(n, u)

    def project_2d(self, pts):
        u, v = self.basis()
        return np.stack([pts @ u, pts @ v], axis=-1)


def _scene(tmp_path):
    n = np.array([0.0, 1.0, 0.0])
    pl = _Plane(n, 0.0)
    u, v = pl.basis()
    bp = box_points()
    item = bp[:, 0:1] * u + bp[:, 1:2] * v + bp[:, 2:3] * n                      # box in plane coords -> ARKit (y up)
    rng = np.random.default_rng(1)
    r = 0.1 * np.sqrt(rng.uniform(0, 1, 40000))
    th = rng.uniform(0, 2 * np.pi, 40000)
    y = np.where(r > 0.09, (r - 0.09) / 0.01 * 0.01, 0.0)
    dish = np.stack([r * np.cos(th) + 0.02, y, r * np.sin(th) + 0.02], 1)
    table = np.stack([rng.uniform(-0.2, 0.2, 20000), np.full(20000, -0.005), rng.uniform(-0.2, 0.2, 20000)], 1)
    sd = tmp_path / "scene"
    (sd / "gt").mkdir(parents=True)
    xyz = np.concatenate([item, dish, table])
    lab = np.concatenate([np.full(len(item), 1), np.full(len(dish), 254), np.full(len(table), 252)])
    np.savez(sd / "gt/points.npz", xyz=xyz.astype(np.float32), label=lab)
    np.savez(sd / "gt/underside.npz")
    vol = float(np.prod(BOX) * 1e6)
    (sd / "gt.json").write_text(json.dumps({"scene_id": "s1", "world_to_arkit": np.eye(4).tolist(), "container": {"kind": "plate"},
                                            "items": [{"id": 1, "name": "box", "volume_ml": vol}]}))
    return sd, pl, vol


def test_score_scene_synthetic(tmp_path, monkeypatch):
    stub = types.ModuleType("foodscan.volume")
    stub.Plane = _Plane
    monkeypatch.setitem(sys.modules, "foodscan.volume", stub)
    from eval import surfbias_run as R
    sd, pl, vol = _scene(tmp_path)
    cap = capture(top=0.022)
    cap.update(u=pl.basis()[0], v=pl.basis()[1], n=pl.normal, id=1, carve_min_votes=2, n_pts=100, v_ml=0.0)
    vs = cap["keep"].sum() * VOX ** 3 * 1e6
    res = {"items": [{"id": 1, "name": "box", "volume_ml": vs, "carve_raw_ml": vs, "carve_model_ml": vs, "hidden_ml": 0.0}],
           "gt_match": {"gt_items": [{"id": 1, "scored": True, "volume_ml": vol}], "items": {"1": {"gt_ids": [1], "touch": 0.0}}}}
    out = R.score_scene(sd, "P", res, {"caps": [cap]})
    assert len(out["items"]) == 1, out
    row = out["items"][0]
    assert abs(row["check_sum"]) < 1e-6
    assert abs(row["top"] - 3.2) < 0.9 and abs(row["support"]) < 0.8
    assert row["kind"] == "plate" and row["true_height_mm"] > 15


def test_caps_roundtrip(tmp_path):
    from eval import surfbias_run as R
    cap = capture()
    cap.update(id=3, carve_min_votes=2, n_pts=10, v_ml=1.0)
    R.save_caps(tmp_path / "c.npz", [cap])
    back = R.load_caps(tmp_path / "c.npz")[0]
    assert back["id"] == 3 and back["shape"] == cap["shape"] and np.array_equal(back["keep"], cap["keep"])
    assert back["floor_big"].shape == cap["floor_big"].shape


def _plane_res(vol_pipeline, vol_final, env, applied):
    it = {"id": 1, "name": "box", "volume_ml": vol_final, "volume_envelope_ml": env, "n_points": 100}
    if applied:
        it.update(volume_pipeline_ml=vol_pipeline, learned_applied=True)
    return {"items": [it], "gt_match": {"gt_items": [{"id": 1, "scored": True, "volume_ml": float(np.prod(BOX) * 1e6)}], "items": {"1": {"gt_ids": [1], "touch": 0.0}}}}


def test_plane_path_budget_is_scored_on_the_pipeline_volume_with_a_correction_on(tmp_path, monkeypatch):
    """Regression (FARFIX bug report): with a learned correction applied, plane-path rows used the corrected volume_ml while carve rows used volume_pipeline_ml."""
    stub = types.ModuleType("foodscan.volume")
    stub.Plane = _Plane
    monkeypatch.setitem(sys.modules, "foodscan.volume", stub)
    from eval import surfbias_run as R
    sd, pl, vol = _scene(tmp_path)

    def plane_rec():
        cap = capture(top=0.022)
        env = float(cap["keep"].sum() * VOX ** 3 * 1e6) + 1.5
        cap.update(u=pl.basis()[0], v=pl.basis()[1], n=pl.normal, id=-1, carve_min_votes=0, n_pts=100, v_ml=0.0, key=(round(env, 6), 100), vol_ml=env)
        return cap, env
    cap, env = plane_rec()
    v_pipe = env - 2.0                                              # the underside-corrected pipeline volume
    off = R.score_scene(sd, "B", _plane_res(v_pipe, v_pipe, env, False), {"caps": [], "plane_caps": [cap]})["items"][0]
    cap2, _ = plane_rec()
    on = R.score_scene(sd, "B", _plane_res(v_pipe, v_pipe * 1.07, env, True), {"caps": [], "plane_caps": [cap2]})["items"][0]       # correction ON: volume_ml = 1.07 x pipeline
    assert on["total_ml"] == off["total_ml"] and on["v_final_ml"] == off["v_final_ml"] == v_pipe
    assert on["hidden_model"] == off["hidden_model"] and abs(on["check_sum"]) < 1e-6
    assert on["scored_volume_field"] == "volume_pipeline_ml" and off["scored_volume_field"] == "volume_ml"
    assert on["learned_applied"] is True and off["learned_applied"] is False
    assert R.pipeline_volume({"volume_ml": 57.7, "volume_pipeline_ml": 54.0}) == (54.0, "volume_pipeline_ml")
