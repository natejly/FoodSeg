"""Recipe v2 (synth.simv2): defaults unchanged (bit-identical to the code before the recipe existed), flags do what they say."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from synth import simv2, spec as S

PIPELINE = Path(__file__).resolve().parent.parent
REF_COMMIT = "738607df"          # last commit before recipe v2 (HEAD when the work started)


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    monkeypatch.delenv("SYNTH_RECIPE", raising=False)
    simv2.configure("none")
    yield
    simv2.configure("none")


def _h(a):
    return hashlib.sha256(np.ascontiguousarray(np.asarray(a, float)).tobytes()).hexdigest()[:16]


CAM_CHILD = r"""
import sys, hashlib
import numpy as np
sys.path.insert(0, sys.argv[1])
from synth import spec as S
def h(a): return hashlib.sha256(np.ascontiguousarray(np.asarray(a, float)).tobytes()).hexdigest()[:16]
for seed in (1, 2, 3):
    for dr in (None, 0.12):
        rng = np.random.default_rng([seed, 5])
        p, t = S.orbit_poses(rng, 24, np.array([0, 0, 0.02]), dr)
        K, w, hh = S.intrinsics(rng, 1.0)
        print(seed, dr, h(p), h(t), h(K), repr(float(rng.random())))
"""


@pytest.fixture(scope="module")
def ref_root(tmp_path_factory):
    d = tmp_path_factory.mktemp("refsrc")
    git = subprocess.run(["git", "rev-parse", "--verify", REF_COMMIT + "^{commit}"], capture_output=True, text=True, cwd=str(PIPELINE))
    if git.returncode != 0:
        pytest.skip(f"reference commit {REF_COMMIT} not available")
    tar = subprocess.run(f"git archive {REF_COMMIT} pipeline/synth pipeline/foodscan | tar -x -C {d}", shell=True, cwd=str(PIPELINE.parent))
    assert tar.returncode == 0
    return d / "pipeline"


def test_default_camera_bit_identical(ref_root):
    """orbit poses, timestamps, intrinsics and the stream state after them: same output as the pre-v2 code, no flag active"""
    out = [subprocess.run([sys.executable, "-c", CAM_CHILD, str(r)], capture_output=True, text=True, timeout=300).stdout for r in (ref_root, PIPELINE)]
    assert out[0].count("\n") == 6 and out[0] == out[1]


def test_v2_camera_is_draw_neutral_and_realistic():
    el, fx, sweeps = [], [], []
    for seed in range(40):
        r1, r2 = np.random.default_rng([seed, 9]), np.random.default_rng([seed, 9])
        p1, _ = S.orbit_poses(r1, 24, np.array([0, 0, 0.02]), 0.12)
        K1, _, _ = S.intrinsics(r1, 1.0)
        simv2.configure("v2")
        p2, _ = S.orbit_poses(r2, 24, np.array([0, 0, 0.02]), 0.12)
        K2, _, _ = S.intrinsics(r2, 1.0)
        simv2.configure("none")
        assert r1.random() == r2.random()                         # the main stream is consumed identically
        assert abs(K2[0, 0] / K1[0, 0] - 1607.0 / 1440.0) < 1e-9  # same jitter draw, new nominal fx
        fx.append(K2[0, 0])
        for T in p2:
            fwd = -T[:3, 2]
            el.append(np.degrees(np.arcsin(-fwd[2])))                 # Blender world: z up
    el = np.array(el)
    assert 62 <= np.median(el) <= 74
    assert np.percentile(el, 5) < 58 and np.percentile(el, 95) > 78 and el.min() > 40
    assert 1500 < np.mean(fx) < 1700


def test_flags_parse():
    assert simv2.parse(None) == frozenset() and simv2.parse("none") == frozenset()
    assert simv2.parse("v2") == frozenset(simv2.BUNDLE)
    assert simv2.parse("v2:fx,rot") == {"fx", "rot"}
    with pytest.raises(ValueError):
        simv2.parse("bogus")
    assert simv2.spec_record() is None
    simv2.configure("v2:fx")
    assert simv2.spec_record() == {"name": "custom", "flags": ["fx"]}


def test_pose_noise_scaling():
    from synth.lidar import PoseNoiseParams, perturb_poses
    pn = PoseNoiseParams(trans_step_m=0.002, rot_step_deg=0.6, momentum=0.5, jump_p=0.05)
    assert simv2.scale_pose_noise(pn, frozenset()) is pn
    out = simv2.scale_pose_noise(pn, frozenset({"rot"}))
    assert out.rot_step_deg == pytest.approx(0.3) and out.trans_step_m == pn.trans_step_m
    # drift per unit time: the end-of-capture rotation / translation spread does not depend on the frame count
    T = [np.eye(4) for _ in range(96)]

    def spread(n, flags):
        ts = np.linspace(0, 30.0, n)
        q = simv2.scale_pose_noise(pn, flags, ts)
        e = []
        for s in range(300):
            P = perturb_poses(T[:n], np.random.default_rng(s), replace_nojump(q))
            e.append(np.linalg.norm(P[-1][:3, 3]))
        return np.sqrt(np.mean(np.square(e)))

    a, b = spread(24, frozenset({"traj"})), spread(96, frozenset({"traj"}))
    assert 0.8 < a / b < 1.25
    legacy = spread(24, frozenset()), spread(96, frozenset())
    assert legacy[1] / legacy[0] > 1.7                         # legacy: per-frame steps, 4x frames -> 2x drift


def replace_nojump(pn):
    from dataclasses import replace
    return replace(pn, jump_p=0.0)


def test_conf_and_meta_hooks():
    from synth.lidar import LidarParams
    p = LidarParams.iphone_v2(np.random.default_rng(1))
    assert simv2.tune_lidar(p, frozenset()) is p
    q = simv2.tune_lidar(p, frozenset({"conf"}))
    assert q.conf_logit[2] == pytest.approx(p.conf_logit[2] + simv2.CONF_LOGIT_SHIFT) and q.conf_logit[:2] == p.conf_logit[:2]
    assert simv2.tune_lidar(LidarParams.sample(np.random.default_rng(1)), frozenset({"conf"})).profile == "legacy"
    assert simv2.frame_meta(frozenset(), 0, 3, 5) == [(0.01, 0.0)] * 5
    m = simv2.frame_meta(frozenset({"meta"}), 0, 3, 50)
    assert all(abs(d - 1 / 60) < 1e-12 for d, _ in m) and max(abs(o) for _, o in m) <= 0.2 + 1e-9 and np.std([o for _, o in m]) > 0.01
    assert simv2.frame_meta(frozenset({"meta"}), 0, 3, 50) == m


def test_bowl_cap_and_clutter_spec():
    assert simv2.bowl_scale(1.45, 1.2, 1.5) == 1.45                     # off: untouched
    simv2.configure("v2")
    assert simv2.bowl_scale(1.2, 1.2, 1.5) == pytest.approx(1.2) and simv2.bowl_scale(1.5, 1.2, 1.5) == pytest.approx(1.3)
    spec = {"table": {"wear": {"crumbs": {"d": 1}, "scratch": 0.8, "smudge": 0.4}}, "container": {"glaze": {"crumbs": {"d": 1}, "smudge": 0.4, "prints": [1], "wear": 0.3}}}
    simv2.apply_spec(spec)
    assert spec["recipe"]["name"] == "v2" and spec["table"]["wear"]["crumbs"] is None and spec["table"]["wear"]["scratch"] == pytest.approx(0.2)
    assert spec["container"]["glaze"]["crumbs"] is None and spec["container"]["glaze"]["prints"] == []
    simv2.configure("none")
    s2 = {"table": {"wear": {"crumbs": 1, "scratch": 0.8}}}
    assert simv2.apply_spec(dict(s2)) == s2                             # off: the spec is untouched, no "recipe" key


def test_colour_correction_bounded():
    from synth.colour_audit import chroma, srgb_to_lab
    rng = np.random.default_rng(0)
    lab = np.stack([rng.uniform(40, 80, 5000), rng.normal(10, 20, 5000), rng.normal(50, 15, 5000)], 1)   # a yellow-ish item with a wide chroma tail
    c0 = chroma(lab)
    out = simv2._lab_correct(lab, float(np.median(c0)), 80.0, 62.0)
    c1 = chroma(out)
    assert np.allclose(out[:, 0], lab[:, 0])                            # lightness untouched
    assert np.median(c1) <= np.median(c0) + 1e-6 and np.percentile(c1, 99) < np.percentile(c0, 99)
    assert np.percentile(c1, 50) > 0.7 * np.percentile(c0, 50)          # no wholesale de-saturation of a normal item
    mid = lab[c0 < np.median(c0)]                                       # below the knee the chroma is unchanged (hue pull only)
    assert np.allclose(chroma(simv2._lab_correct(mid, float(np.median(c0)), 80.0, 62.0)), chroma(mid), atol=1e-6)


# ---------------------------------------------------------------------------- finalize level
CHILD = r"""
import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from synth.assets import build_primitives
from synth.spec import sample_scene
from synth.finalize import finalize
out = Path(sys.argv[2]); recipe = sys.argv[3] if len(sys.argv) > 3 else None
rng = np.random.default_rng(3)
spec = sample_scene(rng, build_primitives(out / "prims", n_per=1), out / "spec", "s000003", n_views=8, res_scale=0.25)
spec["preset"] = "hard"
(out / "spec" / "spec.json").write_text(json.dumps(spec))
cam = spec["camera"]; w, h = cam["width"], cam["height"]
r2 = np.random.default_rng(11)
(out / "raw").mkdir()
for i in range(len(cam["c2w"])):
    seg = np.zeros((h, w), np.uint8); seg[h // 3:2 * h // 3, w // 3:2 * w // 3] = 254; seg[2 * h // 5:3 * h // 5, 2 * w // 5:3 * w // 5] = 1
    lin = r2.uniform(0.02, 0.4, (h, w, 3)).astype(np.float32)
    y0, y1, x0, x1 = 2 * h // 5, 3 * h // 5, 2 * w // 5, 3 * w // 5
    lin[y0:y1, x0:x1] = np.array([0.5, 0.25, 0.01], np.float32) * r2.uniform(0.6, 1.4, (y1 - y0, x1 - x0, 1)).astype(np.float32)
    np.savez_compressed(out / "raw" / f"frame_{i:06d}.npz", rgb=(lin ** 0.45 * 255).astype(np.uint8), rgb_linear=lin, depth=np.full((h, w), 0.3, np.float32), seg=seg)
items = [{"id": it["id"], "local2world": np.eye(4).tolist(), "scene_volume_ml": it["volume_ml"], "radius_from_axis_m": 0.0} for it in spec["items"]]
(out / "raw" / "render_meta.json").write_text(json.dumps({"spp": 1, "timing_s": {}, "items": items}))
kw = {} if recipe is None else {"recipe": recipe}
finalize(out / "spec", out / "raw", out / "scan", seed=3, noise_profile="iphone_v2", provenance={"noise_profile": "iphone_v2"}, **kw)
"""


def _tree(d):
    from eval.simv2_make import tree_hashes
    h = tree_hashes(Path(d))
    gt = json.loads((Path(d) / "gt.json").read_text())
    gt["provenance"].pop("git_commit", None)
    h["gt.json"] = hashlib.sha256(json.dumps(gt, sort_keys=True).encode()).hexdigest()
    return h


def _run_child(root, out, recipe=None):
    out.mkdir(parents=True)
    cmd = [sys.executable, "-c", CHILD, str(root), str(out)] + ([recipe] if recipe else [])
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(out), timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    return _tree(out / "scan")


@pytest.fixture(scope="module")
def ref_tree(ref_root, tmp_path_factory):
    d = tmp_path_factory.mktemp("refout")
    return _run_child(ref_root, d / "out")


def test_finalize_off_is_bit_identical_to_pre_v2_code(ref_tree, tmp_path):
    new = _run_child(PIPELINE, tmp_path / "out")
    assert set(new) == set(ref_tree)
    diff = [k for k in new if new[k] != ref_tree[k]]
    assert not diff, diff[:5]


def test_finalize_flags_change_only_what_they_claim(ref_tree, tmp_path):
    rot = _run_child(PIPELINE, tmp_path / "rot", "rot")
    d = sorted(k for k in rot if rot[k] != ref_tree[k])
    assert d == ["frames.jsonl", "gt.json"], d                           # poses (and the recorded noise params) only: RGB, depth, conf, gt identical
    col = _run_child(PIPELINE, tmp_path / "col", "colour")
    d = sorted(k for k in col if col[k] != ref_tree[k])
    assert d and all(k.startswith("rgb/") or k == "gt.json" for k in d), d     # RGB only: the LiDAR depth is simulated from the uncorrected image
    conf = _run_child(PIPELINE, tmp_path / "conf", "conf")
    d = sorted(k for k in conf if conf[k] != ref_tree[k])
    assert d and all(k.split("/")[0] in ("conf", "depth", "smooth_depth", "gt.json") for k in d), d
    meta = _run_child(PIPELINE, tmp_path / "meta", "meta")
    d = sorted(k for k in meta if meta[k] != ref_tree[k])
    assert d == ["frames.jsonl", "gt.json"], d
    fr = [json.loads(l) for l in (tmp_path / "meta" / "scan" / "frames.jsonl").read_text().splitlines()]
    assert all(abs(f["exposureDuration"] - 1 / 60) < 1e-12 for f in fr)


def test_render_time_texture_correction_is_conservative_and_opt_in():
    from synth import tex_grade
    from synth.colour_audit import chroma, srgb_to_lab
    rng = np.random.default_rng(1)
    tex = np.clip(np.stack([rng.normal(215, 18, (96, 96)), rng.normal(230, 14, (96, 96)), rng.normal(40, 25, (96, 96))], -1), 0, 255).astype(np.uint8)   # neon yellow-green
    base, _ = tex_grade.prepare(tex, "nugget", grade=False)
    out, info = tex_grade.prepare(tex, "nugget", grade=False, conservative=True)
    assert (base == tex_grade.prepare(tex, "nugget", grade=False, conservative=False)[0]).all()      # off: the same texels as before
    c0, c1 = chroma(srgb_to_lab(base.reshape(-1, 3))), chroma(srgb_to_lab(out.reshape(-1, 3)))
    assert info.get("conservative") and np.median(c1) < np.median(c0) and np.median(c1) > 0.6 * np.median(c0)
