"""T6s: the 48-frame subset of every T6 scan (docs/LOW_RING.md amendment of 2026-12-03 evening), built without re-rendering.

    python -m eval.lowring_subset --src ARMS/T6/scans/<sid> --out ARMS/T6s/scans/<sid> [--rule t6s]       (also: --specs-link so ARMS/T6s/specs/<sid> -> ARMS/T6/specs/<sid>)

A symlink scan (the layout of eval.tdsim_views.make_subset, arbitrary index list instead of a stride): frames renumbered 0..n-1, exported poses / noisy depth / confidence / masks / clean depth of the kept
frames unchanged (same noise draws, same pose drift as the parent scan), `gt.json` carries `gt_frame_map` (new frame -> index in the parent's generator spec) so that the spec-based GT poses of
`eval.gsr_common.spec_gt_poses` are exact, and `gt/underside.npz` is REBUILT for the subset: the budget's `hidden` class is defined by the surface samples seen in no frame, and the parent's file describes
what the 64 frames saw.  The rebuilt hidden set uses the clean 256 x 192 depth of the kept frames with the coverage test of `eval.lowring_oracle` (3 mm tolerance; finalize used the render-resolution depth
at 2 mm), so the subset's hidden set = the parent's own hidden samples (the file) + the samples the parent's frames saw but none of the kept frames did (same LR test on both sides):
the render-resolution definition is kept for what the parent never saw, the increment is measured with the LR test.  The LR shares (subset, parent) and the parent's file share are recorded in `gt.json["views_subset"]["underside_check"]`.
The rule: `t6s` keeps the frames with index % 4 != 3 (48 of 64).
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np

PER_FRAME_GT = {"masks": "png", "seg_ids": "png", "container": "png", "depth_clean": "f32", "depth_hr": "f32", "amodal": "npz"}
PER_FRAME = {"rgb": "jpg", "depth": "f32", "smooth_depth": "f32", "conf": "u8"}


def rule_indices(rule: str, n: int) -> list[int]:
    if rule == "t6s":
        from synth.lowring import t6s_indices
        return t6s_indices(n)
    raise ValueError(rule)


def _observed(sd: Path, P_arkit: np.ndarray, frames: list[int], tol: float = 0.003) -> np.ndarray:
    """bool per sample: seen by the clean depth of the listed frames of scan `sd` (frame positions in its frames.jsonl), GT poses from the spec."""
    from eval.gsr_common import spec_gt_poses
    from synth.finalize import mark_visible
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    G = spec_gt_poses(sd)
    seen = np.zeros(len(P_arkit), bool)
    for k in frames:
        r = rows[k]
        K = np.array(r["intrinsics"], float)
        dw, dh = int(r["depthWidth"]), int(r["depthHeight"])
        Kd = np.diag([dw / r["imageWidth"], dh / r["imageHeight"], 1.0]) @ K
        d = np.fromfile(sd / "gt" / "depth_clean" / f"{int(r['index']):06d}.f32", dtype="<f4").reshape(dh, dw)
        mark_visible(seen, P_arkit, np.asarray(G[k], float), Kd, d, tol=tol)
    return seen


def make_subset(src: Path, out: Path, idx: list[int], rule: str = "") -> dict:
    from eval.surfbias_truth import arkit_to_world
    src, out = Path(src), Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    gt = json.loads((src / "gt.json").read_text())
    rows = [json.loads(ln) for ln in (src / "frames.jsonl").read_text().splitlines() if ln.strip()]
    for sub, ext in PER_FRAME.items():
        if (src / sub).is_dir():
            (out / sub).mkdir()
            for k, i in enumerate(idx):
                (out / sub / f"{k:06d}.{ext}").symlink_to((src / sub / f"{int(rows[i]['index']):06d}.{ext}").resolve())
    (out / "gt").mkdir()
    for e in (src / "gt").iterdir():
        if e.name in PER_FRAME_GT:
            if e.is_dir():
                (out / "gt" / e.name).mkdir()
                for k, i in enumerate(idx):
                    f = e / f"{int(rows[i]['index']):06d}.{PER_FRAME_GT[e.name]}"
                    if f.exists():
                        (out / "gt" / e.name / f"{k:06d}.{PER_FRAME_GT[e.name]}").symlink_to(f.resolve())
        elif e.name != "underside.npz":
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
    ds = dict(gt.get("depth_sensor") or {})
    ds.setdefault("source_scan", str(src))
    gt["depth_sensor"] = ds
    base_map = gt.get("gt_frame_map") or list(range(len(rows)))
    gt["gt_frame_map"] = [base_map[i] for i in idx]
    # rebuilt underside (hidden set of the kept frames), contact set unchanged
    chk = {}
    z = np.load(src / "gt" / "points.npz")
    xyz, lab = z["xyz"].astype(float), z["label"].astype(int)
    A = np.array(gt["world_to_arkit"])
    und = np.load(src / "gt" / "underside.npz") if (src / "gt" / "underside.npz").exists() else None
    arrs = {}
    if und is not None:
        for it in gt["items"]:
            i = int(it["id"])
            m = lab == i
            if not m.any():
                continue
            P = xyz[m]
            sub = P[:: max(len(P) // 40000, 1)]
            seen_sub = _observed(src, sub, idx)
            seen_all = _observed(src, sub, list(range(len(rows))))
            extra = sub[seen_all & ~seen_sub]                      # seen by the parent's frames but by none of the kept ones (same LR test on both sides)
            n_par = len(und[f"hidden_{i}"]) if f"hidden_{i}" in und.files else 0
            chk[str(i)] = {"hidden_share_subset_lr": float(1 - seen_sub.mean()), "hidden_share_parent_lr": float(1 - seen_all.mean()), "hidden_share_parent_file": float(n_par / max(m.sum(), 1))}
            # the file stores hidden samples in the dish (world) frame; keep that convention
            arrs[f"hidden_{i}"] = np.concatenate([und[f"hidden_{i}"], arkit_to_world(extra, A)]) if f"hidden_{i}" in und.files else arkit_to_world(extra, A)
            if f"contact_{i}" in und.files:
                arrs[f"contact_{i}"] = und[f"contact_{i}"]
            it["visible_surface_frac"] = float(seen_sub.mean())
        np.savez_compressed(out / "gt" / "underside.npz", **arrs)
    gt["views_subset"] = {"n": len(idx), "rule": rule, "from": str(src), "indices": idx, "underside_check": chk}
    (out / "gt.json").write_text(json.dumps(gt, indent=1))
    return chk


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rule", default="t6s")
    ap.add_argument("--specs-link", action="store_true", help="link <out root>/specs/<sid> -> <src root>/specs/<sid>")
    a = ap.parse_args(argv)
    n = len([ln for ln in (a.src / "frames.jsonl").read_text().splitlines() if ln.strip()])
    idx = rule_indices(a.rule, n)
    chk = make_subset(a.src, a.out, idx, a.rule)
    if a.specs_link:
        sl = a.out.parent.parent / "specs" / a.out.name
        sl.parent.mkdir(parents=True, exist_ok=True)
        if sl.is_symlink() or sl.exists():
            sl.unlink() if sl.is_symlink() else shutil.rmtree(sl)
        sl.symlink_to((a.src.parent.parent / "specs" / a.src.name).resolve())
    d = [abs(v["hidden_share_subset_lr"] - v["hidden_share_parent_lr"]) for v in chk.values()]
    p = [abs(v["hidden_share_parent_lr"] - v["hidden_share_parent_file"]) for v in chk.values()]
    print(a.out.name, "frames", len(idx), "hidden share: subset vs parent (same LR test) max |diff| %.3f; parent LR test vs parent file max |diff| %.3f" % (max(d) if d else 0, max(p) if p else 0))


if __name__ == "__main__":
    main()
