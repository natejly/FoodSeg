"""Number-of-views study: nested frame subsets (12 / 24 / 48 / 96, stride 8 / 4 / 2 / 1, so 12 in 24 in 48 in 96) of dense 96-view scenes, per depth sensor and pose model.

    python -m eval.tdsim_views --gen GEN96 --scenes LIST --out VIEWS --shard I/N

Per scene it builds the full-96 sensor scans (lidar = the batch's iphone_v2 scan; tdm = truedepth_v1 with the matched error structure; tdclean / lidclean = noise-free) and then,
without re-simulating anything (same per-scan sensor draws, same frames), the subsets as symlink directories:
  <sensor>_n<N>_orig   exported poses as the generator wrote them (the pose-drift random walk is per FRAME: 96 frames drift sqrt(96/24) = 2x further in total)
  <sensor>_n<N>_resc   the drift re-generated with the per-frame steps scaled by sqrt(24 / n_full) (jump probability by 24 / n_full), so the total drift over the orbit equals
                       the 24-frame scan's: the physically consistent comparison (real ARKit drift accumulates per unit time, not per frame)
  tdmnp_n<N>           tdm with poseSource none (identity transforms): depth odometry
The un-scaled regeneration is checked to reproduce the exported poses exactly.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np

from synth.lidar import PoseNoiseParams, perturb_poses
from synth.truedepth_scan import build

PER_FRAME_GT = {"masks": "png", "seg_ids": "png", "container": "png", "depth_clean": "f32", "depth_hr": "f32", "amodal": "npz"}
PER_FRAME = {"rgb": "jpg", "depth": "f32", "smooth_depth": "f32", "conf": "u8"}


def exported_rows(scan: Path, gen: Path, scale: float | None) -> list[list]:
    """Camera transforms (ARKit) for every frame; scale None = as exported; else the drift regenerated with steps scaled (see module doc)."""
    gt = json.loads((scan / "gt.json").read_text())
    rows = [json.loads(l) for l in (scan / "frames.jsonl").read_text().splitlines() if l.strip()]
    sid = gt["scene_id"]
    spec = json.loads((gen / "specs" / sid / "spec.json").read_text())
    W2A = np.array(gt["world_to_arkit"])
    pn = dict(gt["pose_noise"])
    pn["jump_m"] = tuple(pn["jump_m"])
    seed, sidn = int(gt["provenance"]["seed"]), int(sid.lstrip("s"))
    true = [np.array(c) for c in spec["camera"]["c2w"]]
    ref = [W2A @ t for t in perturb_poses(true, np.random.default_rng([seed, sidn, 7]), PoseNoiseParams(**pn))]
    dev = max(np.abs(np.array(r["transform"]) - T).max() for r, T in zip(rows, ref))
    assert dev < 1e-9, f"regenerated exported poses differ by {dev}"
    if scale is None:
        return [r["transform"] for r in rows]
    pn2 = dict(pn, trans_step_m=pn["trans_step_m"] * scale, rot_step_deg=pn["rot_step_deg"] * scale, jump_p=pn["jump_p"] * scale ** 2)
    return [(W2A @ t).tolist() for t in perturb_poses(true, np.random.default_rng([seed, sidn, 7]), PoseNoiseParams(**pn2))]


def make_subset(src: Path, out: Path, step: int, transforms: list | None = None, nopose: bool = False) -> None:
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    gt = json.loads((src / "gt.json").read_text())
    rows = [json.loads(l) for l in (src / "frames.jsonl").read_text().splitlines() if l.strip()]
    idx = list(range(0, len(rows), step))
    for sub, ext in PER_FRAME.items():
        if (src / sub).is_dir():
            (out / sub).mkdir()
            for k, i in enumerate(idx):
                (out / sub / f"{k:06d}.{ext}").symlink_to((src / sub / f"{i:06d}.{ext}").resolve())
    (out / "gt").mkdir()
    for e in (src / "gt").iterdir():
        if e.name in PER_FRAME_GT:
            if e.is_dir():
                (out / "gt" / e.name).mkdir()
                for k, i in enumerate(idx):
                    f = e / f"{i:06d}.{PER_FRAME_GT[e.name]}"
                    if f.exists():
                        (out / "gt" / e.name / f"{k:06d}.{PER_FRAME_GT[e.name]}").symlink_to(f.resolve())
        else:
            (out / "gt" / e.name).symlink_to(e.resolve())
    if (src / "gt" / "masks" / "instances.json").exists():          # per-frame dir was rebuilt: bring the instance table along
        (out / "gt" / "masks" / "instances.json").symlink_to((src / "gt" / "masks" / "instances.json").resolve())
    new = []
    for k, i in enumerate(idx):
        r = dict(rows[i])
        r["index"] = k
        if transforms is not None:
            r["transform"] = transforms[i]
        if nopose:
            r["transform"] = np.eye(4).tolist()
        new.append(r)
    (out / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in new))
    meta = json.loads((src / "meta.json").read_text())
    meta["savedFrames"] = len(idx)
    if nopose:
        meta["poseSource"] = "none"
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    base_map = gt.get("gt_frame_map") or list(range(len(rows)))
    ds = dict(gt.get("depth_sensor") or {})
    ds.setdefault("source_scan", str(src))
    gt["depth_sensor"] = ds
    gt["gt_frame_map"] = [base_map[i] for i in idx]
    gt["views_subset"] = {"n": len(idx), "step": step, "from": str(src), "nopose": nopose}
    (out / "gt.json").write_text(json.dumps(gt, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--ns", default="12,24,48,96")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    gen, out = Path(a.gen), Path(a.out)
    ns = [int(x) for x in a.ns.split(",")]
    ids = [s.strip() for s in open(a.scenes) if s.strip()]
    i0, n0 = map(int, a.shard.split("/"))
    for k, sid in enumerate(ids):
        if k % n0 != i0:
            continue
        if (out / "tdmnp_n12" / sid / "gt.json").exists():
            continue
        lidar = gen / "scans" / sid
        nfull = sum(1 for _ in open(lidar / "frames.jsonl"))
        full = {"lidar": lidar}
        for name, kind, sets in (("tdm", "td", ['structure="matched"']), ("tdclean", "td_clean", None), ("lidclean", "lidar_clean", None)):
            d = out / "_full" / name / sid
            if not (d / "gt.json").exists():
                build(lidar, gen / "raw" / sid, d, kind=kind, seed=a.seed, sets=sets)
            full[name] = d
        orig = exported_rows(lidar, gen, None)
        resc = exported_rows(lidar, gen, float(np.sqrt(24 / nfull)))
        for n in ns:
            step = nfull // n
            for sensor, src in full.items():
                make_subset(src, out / f"{sensor}_n{n}_orig" / sid, step, transforms=orig if sensor != "lidar" else None)
                make_subset(src, out / f"{sensor}_n{n}_resc" / sid, step, transforms=resc)
            make_subset(full["tdm"], out / f"tdmnp_n{n}" / sid, step, nopose=True)
        print(sid, "done", flush=True)


if __name__ == "__main__":
    main()
