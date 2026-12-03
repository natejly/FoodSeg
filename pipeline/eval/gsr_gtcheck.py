"""gsrecon: where does the harness GT-pose reconstruction (eval.sam3d_synth_drift.gt_poses, behind posefix_poseerr.load_scene / posefix_harness.scene_poses / volseg_run rung P) disagree with the true
poses of the generator spec?

    python -m eval.gsr_gtcheck --list LIST [--list LIST ...] --out DIR

Per scene: max / median translation (mm) and rotation (deg) difference between the harness G (the stored exported pose with the regenerated drift removed) and the spec truth (world_to_arkit @ true c2w
picked with gt_frame_map).  `gt_poses` regenerates the random-walk drift with perturb_poses for len(rows) frames and the noise parameters of gt.json; that equals the exported drift only when the rows
are ALL frames of the generator's scan and the exported poses used those parameters (the tdsim_views `_resc` variants scale the steps; strided subsets index the walk by row number, not by frame).
"""
from __future__ import annotations

import argparse
import json
import sys
import types
from pathlib import Path

import numpy as np

from eval import gsr_common as C


def old_gt(sd: Path) -> np.ndarray:
    try:
        import pipeline.synth.lidar  # noqa: F401
    except ImportError:                       # same alias trick as eval.zoo_pose
        import synth.lidar as _lidar
        pk = types.ModuleType("pipeline")
        pk.__path__ = []
        sys.modules["pipeline"], sys.modules["pipeline.synth"], sys.modules["pipeline.synth.lidar"] = pk, types.ModuleType("pipeline.synth"), _lidar
    from eval.sam3d_synth_drift import gt_poses, load_rows
    rows = load_rows(sd)
    return np.array(gt_poses(sd, rows), float)


def compare(sd: Path) -> dict:
    new = C.spec_gt_poses(sd)
    if new is None:
        return {"scene": sd.name, "spec": False}
    old = old_gt(sd)
    if len(old) != len(new):
        return {"scene": sd.name, "spec": True, "n_old": len(old), "n_new": len(new), "error": "frame count differs"}
    dt = np.linalg.norm(old[:, :3, 3] - new[:, :3, 3], axis=1) * 1e3
    M = np.einsum("nji,njk->nik", old[:, :3, :3], new[:, :3, :3])
    dr = np.degrees(np.arccos(np.clip((np.trace(M, axis1=1, axis2=2) - 1) / 2, -1, 1)))
    return {"scene": sd.name, "spec": True, "n": int(len(new)), "dt_mm_max": float(dt.max()), "dt_mm_med": float(np.median(dt)), "dr_deg_max": float(dr.max()), "dr_deg_med": float(np.median(dr))}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    allres = {}
    for lst in a.list:
        name = Path(lst).stem
        res = []
        for ln in Path(lst).read_text().splitlines():
            if ln.strip():
                res.append(compare(Path(ln.split("\t")[1])))
        allres[name] = res
        ok = [r for r in res if r.get("spec") and "n" in r]
        nospec = [r["scene"] for r in res if not r.get("spec")]
        bad = [r for r in ok if r["dt_mm_max"] > 0.01 or r["dr_deg_max"] > 1e-4]
        print(f"{name}: {len(res)} scenes, spec found {len(ok)}, no spec {len(nospec)}, differ (>0.01 mm or >1e-4 deg) {len(bad)}; "
              f"max dt {max([r['dt_mm_max'] for r in ok], default=float('nan')):.3f} mm, median-over-scenes of median dt {np.median([r['dt_mm_med'] for r in ok]) if ok else float('nan'):.3f} mm, "
              f"max dr {max([r['dr_deg_max'] for r in ok], default=float('nan')):.4f} deg", flush=True)
        if bad:
            print("   examples:", [(r["scene"], round(r["dt_mm_max"], 1), round(r["dr_deg_max"], 2)) for r in bad[:3]])
        if nospec:
            print("   no spec:", nospec[:3])
    (a.out / "gtcheck.json").write_text(json.dumps(allres, indent=1))


if __name__ == "__main__":
    main()
