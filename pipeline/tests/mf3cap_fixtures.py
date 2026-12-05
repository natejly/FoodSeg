"""Synthetic scan trees for the mf3cap tests: tiny frames (4 x 3 depth, 8 x 6 RGB), realistic keys.  Nothing here renders; `build_scene` writes what `python -m synth.batch` would leave under
ROOT/{gen,T2,T6}/{specs,raw,scans}/<sid> for one EASY scene (the stock capture, the T2 replay and the T6 replay of the same settled scene) so that the real eval.confirmcap checks run on it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

DW, DH, IW, IH = 4, 3, 8, 6
H_DISH, R_DISH, RIM_W = 0.02, 0.09, 0.01
ARM_DIR = {"T0": "gen", "T2": "T2", "T6": "T6"}
N_FRAMES = {"T0": 24, "T2": 32, "T6": 64}
ASSET = "metafood3d_Apple_apple_1"
FLAGS = ["rot", "traj"]


def _pose(az_deg: float, el_deg: float, d: float):
    az, el = math.radians(az_deg), math.radians(el_deg)
    T = np.eye(4)
    T[:3, 3] = [d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), H_DISH * 0.5 + d * math.sin(el)]
    return T.tolist()


def stock_poses(n=24):
    return [_pose(15.0 * i, 55.0, 0.35) for i in range(n)]


def low_poses(n=8):
    return [_pose(45.0 * j, 20.0, 0.40) for j in range(n)]


def t6_poses(n=64):
    els = [15.0] * 14 + [30.0] * 14 + [50.0] * 14 + [70.0] * 12 + [80.0] * 10
    return [_pose(7.0 * i, els[i % 64], 0.35) for i in range(n)]


def sid_num(sid: str) -> int:
    return int(sid.lstrip("s"))


def base_gt(sid: str, seed: int, flags, n_items: int, asset: str, kind: str):
    return {"scene_id": sid, "synthetic": True, "preset": "hard", "distractors": [], "phone_camera": {"fx": 1607.0}, "container": {"kind": kind, "R": R_DISH, "H": H_DISH, "rim_w": RIM_W, "square": 0.0},
            "table_plane_arkit": {"normal": [0, 1, 0], "point": [0, 0, 0]}, "world_to_arkit": np.eye(4).tolist(), "total_volume_ml": 100.0 * n_items,
            "lidar_params": {"field_seed": 7, "bias_amp_m": 0.0015}, "pose_noise": {"rot_step_deg": 0.1, "trans_step_m": 0.001, "jump_p": 0.01},
            "items": [{"id": i + 1, "name": "apple", "asset_id": asset, "volume_ml": 100.0, "frames_visible": 20, "visible_surface_frac": 0.5} for i in range(n_items)],
            "provenance": {"seed": seed, "scene_index": sid_num(sid), "res_scale": 1.0, "spp": 128, "physics": "mpm", "preset_args": {"preset": "hard"}, "noise_profile": "iphone_v2",
                           "mesh_only": {"attempt": 0}, "generator_version": "g1", **({"recipe": {"name": "custom", "flags": list(flags)}} if flags else {})}}


def base_spec(sid: str, n_items: int, asset: str, scale: float, kind: str):
    return {"scene_id": sid, "preset": "hard", "style": "home", "container": {"kind": kind, "R": R_DISH, "H": H_DISH, "rim_w": RIM_W, "square": 0.0}, "distractors": [], "table": {"t": 1}, "mat": None,
            "lighting": {"hdri": "x"}, "look": {"hdr": True}, "world_to_arkit": np.eye(4).tolist(), "mesh_only": {"attempt": 0},
            "items": [{"id": i + 1, "name": "apple", "asset_id": asset, "scale": scale} for i in range(n_items)],
            "camera": {"K": [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1]], "width": IW, "height": IH, "res_scale": 1.0, "dof": {"fstop": 8.0}}}


def write_frames(scan: Path, n: int, shared: int, tag: int = 0, pose_shift: float = 0.0):
    """n frames; the first `shared` carry the stock content (same pixels, same exported poses), the others content of their own."""
    for sub in ("rgb", "depth", "smooth_depth", "conf", "gt/depth_clean", "gt/masks"):
        (scan / sub).mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(n):
        rng = np.random.default_rng(i if i < shared else 1000 * (tag + 1) + i)
        nm = f"{i:06d}"
        Image.fromarray(rng.integers(0, 255, (IH, IW, 3), dtype=np.uint8)).save(scan / "rgb" / f"{nm}.jpg", quality=95)
        for sub in ("depth", "smooth_depth", "gt/depth_clean"):
            (rng.random(DW * DH) * 0.5 + 0.2).astype("<f4").tofile(scan / sub / f"{nm}.f32")
        rng.integers(0, 3, DW * DH, dtype=np.uint8).tofile(scan / "conf" / f"{nm}.u8")
        Image.fromarray((rng.integers(0, 3, (IH, IW)) * 100).astype(np.uint8)).save(scan / "gt" / "masks" / f"{nm}.png")
        tr = np.eye(4)
        tr[:3, 3] = [0.001 * i, 0.002 * i, 0.3 + (0.0 if i < shared else pose_shift)]
        rows.append({"index": i, "depthWidth": DW, "depthHeight": DH, "imageWidth": IW, "imageHeight": IH, "timestamp": 0.5 * i, "transform": tr.reshape(-1).tolist()})
    (scan / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (scan / "meta.json").write_text(json.dumps({"savedFrames": n}))


def write_capture(root, arm: str, sid: str, *, seed: int, flags=FLAGS, n_items: int = 1, n_frames: int | None = None, kind: str = "plate", scale: float = 1.0, asset: str = ASSET,
                  physics: str | None = None, dropped: int = 0, el_low: float = 20.0):
    """One capture of the scene (T0 stock, T2, T6) under root/<dir>/{scans,specs,raw}/<sid>."""
    root = Path(root)
    n = n_frames if n_frames is not None else N_FRAMES[arm]
    d = root / ARM_DIR[arm]
    gt = base_gt(sid, seed, flags, n_items, asset, kind)
    spec = base_spec(sid, n_items, asset, scale, kind)
    if arm == "T0":
        poses = stock_poses(24)
        shared = 24
        if physics:
            gt["provenance"]["physics"] = physics
    elif arm == "T2":
        poses = stock_poses(24) + low_poses(8)[: n - 24]
        shared = 24
        gt["provenance"]["physics"] = "reused_settled"
        gt["provenance"]["lowring"] = {"arm": "T2", "stock_frames_equal": True, "n_frames": n, "from_settled": "x", "stock_attempt": 0}
        spec["lowring"] = {"arm": "T2", "mode": "add", "el_deg": el_low, "n_low": 8, "n_stock": 24, "n_frames": n, "replaced_slots": [], "n_dropped": 8 - (n - 24), "n_raised_for_rim": 0,
                           "frames": [{"j": j, "el_deg": el_low} for j in range(n - 24)]}
    else:
        poses = t6_poses(64)[:n]
        shared = 0
        gt["provenance"]["physics"] = "reused_settled"
        gt["provenance"]["lowring"] = {"arm": "T6", "hemi": True, "recipe_equals_settled": True, "n_frames": n, "from_settled": "x", "stock_attempt": 0}
        spec["lowring"] = {"arm": "T6", "mode": "hemi", "el_deg": None, "n_low": 64, "n_stock": 24, "n_frames": n, "replaced_slots": [], "rings": [14, 14, 14, 12, 10], "n_dropped": dropped,
                           "n_raised_for_rim": 0, "frames": []}
    spec["camera"]["c2w"] = poses
    spec["camera"]["timestamps"] = [0.5 * i for i in range(len(poses))]
    for sub in ("scans", "specs", "raw"):
        (d / sub / sid).mkdir(parents=True, exist_ok=True)
    scan = d / "scans" / sid
    write_frames(scan, n, shared, tag={"T0": 0, "T2": 1, "T6": 2}[arm])
    (scan / "gt.json").write_text(json.dumps(gt, indent=1))
    (d / "specs" / sid / "spec.json").write_text(json.dumps(spec, indent=1))
    (d / "raw" / sid / "frame_000000.npz").write_bytes(b"raw")


def build_scene(root, sid: str, seed: int, arms=("T0", "T2", "T6"), **kw):
    for arm in arms:
        write_capture(root, arm, sid, seed=seed, **{k: v for k, v in kw.items() if k not in ("t6_frames", "t2_frames")},
                      **({"n_frames": kw["t6_frames"]} if arm == "T6" and "t6_frames" in kw else {}), **({"n_frames": kw["t2_frames"]} if arm == "T2" and "t2_frames" in kw else {}))


def write_variant(root, sid: str, arm: str, n: int | None = None, variant: str = "v3b_nom"):
    root = Path(root)
    base = root / ARM_DIR[arm] / "scans" / sid
    n = n if n is not None else sum(1 for ln in (base / "frames.jsonl").read_text().splitlines() if ln.strip())
    label = {"T0": "stock", "T2": "T2", "T6": "T6"}[arm]
    d = root / "var" / variant / label / sid
    for sub, ext in (("depth", "f32"), ("smooth_depth", "f32"), ("conf", "u8")):
        (d / sub).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            (d / sub / f"{i:06d}.{ext}").write_bytes(b"\0" * 4)
    (d / "gt.json").write_text("{}")


def write_plan(root, sids, splits=None, seed=999, open_sids=(), plan_dir=None):
    """plan/{plan.json, rows.tsv, ids.txt, assets_easy.jsonl} for the scenes (splits: sid -> DEV|TEST; open_sids: scenes of an open-licence asset `polyhaven_<sid>`, the others use ASSET)."""
    root = Path(root)
    plan = Path(plan_dir) if plan_dir else root / "plan"
    plan.mkdir(parents=True, exist_ok=True)
    splits = splits or {s: ("DEV" if i % 2 == 0 else "TEST") for i, s in enumerate(sids)}
    item = lambda s: f"polyhaven_{s}" if s in open_sids else ASSET      # noqa: E731
    scenes = {s: {"dish": "plate", "items": [{"id": item(s), "name": "apple", "category": "Apple", "family": "Apple", "scale": 1.0}], "split": "easy", "set": "easy",
                  "recipe": "v2:rot,traj", "stratum": "single", "layout": "crowded", "seed": seed, "obj_split": splits[s]} for s in sids}
    (plan / "plan.json").write_text(json.dumps({"seed": seed, "set": "easy", "scenes": scenes}, indent=1) + "\n")
    rows = ["\t".join([s, "mf3", f"{root}/gen", f"{root}/plan/assets_easy.jsonl", f"{root}/plan/plan.json", f"{root}/collision", "/nfs/poolwide/v2/asset_rejects_v2.json", str(seed), "crowded", "0.1 0.4",
                      "v2:rot,traj", "easy"]) for s in sids]
    (plan / "rows.tsv").write_text("".join(r + "\n" for r in rows))
    (plan / "ids.txt").write_text("".join(s + "\n" for s in sids))
    (plan / "assets_easy.jsonl").write_text("".join(json.dumps({"id": item(s), "source": "polyhaven" if s in open_sids else "metafood3d", "volume_ml": 100.0}) + "\n" for s in sids))
    return plan
