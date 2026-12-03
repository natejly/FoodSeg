"""Frame-subset scans of a pool scan (symlink directories), for the stock volume stage on a chosen set of frames (bayesfuse C1).

    python -m eval.bayes_subset --sel SEL.json --pool POOL_SCAN_DIR --out SUBSET_ROOT --list LIST.txt [--set dense]

`make_subset(src, out, idx)` is `eval.tdsim_views.make_subset` for an arbitrary index list: per-frame files are symlinked under a new frame number, `frames.jsonl` keeps the exported
poses of the chosen frames, `gt.json` gets `gt_frame_map` (frame number in the generator spec) and `views_subset`, so `eval.gsr_common.gt_poses` returns the exact GT poses for any subset.
`check_gt(sub)` verifies once per scene that the spec-based poses of a subset agree with the exported ones to within drift (and prints the harness reconstruction's error).
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np

PER_FRAME_GT = {"masks": "png", "seg_ids": "png", "container": "png", "depth_clean": "f32", "depth_hr": "f32", "amodal": "npz"}
PER_FRAME = {"rgb": "jpg", "depth": "f32", "smooth_depth": "f32", "conf": "u8"}


def make_subset(src: Path, out: Path, idx: list[int]) -> None:
    src, out = Path(src), Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    gt = json.loads((src / "gt.json").read_text())
    rows = [json.loads(ln) for ln in (src / "frames.jsonl").read_text().splitlines() if ln.strip()]
    idx = [int(i) for i in idx]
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
    if (src / "gt" / "masks" / "instances.json").exists():
        (out / "gt" / "masks" / "instances.json").symlink_to((src / "gt" / "masks" / "instances.json").resolve())
    new = []
    for k, i in enumerate(idx):
        r = dict(rows[i])
        r["index"] = k
        new.append(r)
    (out / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in new))
    meta = json.loads((src / "meta.json").read_text())
    meta["savedFrames"] = len(idx)
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    base_map = gt.get("gt_frame_map") or list(range(len(rows)))
    ds = dict(gt.get("depth_sensor") or {})
    ds.setdefault("source_scan", str(src))
    gt["depth_sensor"] = ds
    gt["gt_frame_map"] = [base_map[i] for i in idx]
    gt["views_subset"] = {"n": len(idx), "from": str(src), "idx": idx}
    (out / "gt.json").write_text(json.dumps(gt, indent=1))


def check_gt(sub: Path) -> dict:
    """Spec-based GT poses of a subset vs its exported poses (should differ by the simulated drift only, a few mm / deg) and vs the harness reconstruction (known wrong for subsets)."""
    from eval import gsr_common as G
    rows = [json.loads(ln) for ln in (Path(sub) / "frames.jsonl").read_text().splitlines() if ln.strip()]
    Gs = G.gt_poses(sub)
    E = np.array([r["transform"] for r in rows], float)
    t = np.linalg.norm(Gs[:, :3, 3] - E[:, :3, 3], axis=1)
    out = {"n": len(rows), "spec_vs_exported_t_mm_median": float(1e3 * np.median(t)), "spec_vs_exported_t_mm_max": float(1e3 * t.max())}
    try:
        from eval import posefix_harness as H
        h = np.array(H.scene_poses(sub)["G"], float)
        out["harness_vs_spec_t_mm_max"] = float(1e3 * np.linalg.norm(h[:, :3, 3] - Gs[:, :3, 3], axis=1).max())
    except Exception as e:                                                              # noqa: BLE001
        out["harness_error"] = repr(e)[:80]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sel", type=Path, required=True, help="selection json of eval.bayes_select plan: {'subsets': {name: [frame idx]}}")
    ap.add_argument("--pool", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True, help="append '<set>\\t<subset dir>' lines")
    ap.add_argument("--set", default="pool")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", default=None, help="regex: build only the subsets whose name matches")
    a = ap.parse_args(argv)
    sel = json.loads(a.sel.read_text())
    scene = a.pool.name
    lines = []
    import re
    items = [(n, ix) for n, ix in sorted(sel["subsets"].items()) if a.only is None or re.search(a.only, n)]
    for i, (name, idx) in enumerate(items):
        d = a.out / f"{scene}__{name}"
        make_subset(a.pool, d, idx)
        if a.check and i == 0:
            print(json.dumps({"scene": scene, "subset": name, **check_gt(d)}))
        lines.append(f"{a.set}\t{d}\n")
    with open(a.list, "a") as f:
        f.writelines(lines)
    print(scene, len(lines), "subsets")


if __name__ == "__main__":
    main()
