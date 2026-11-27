"""Why did SAM 3 find no food on some MF3D B runs? Re-run segment on the failing scans with a probe that records every
raw detection down to score 0.05 (the pipeline floor is 0.2-0.3), plus the linker stats.

    python -m eval.mf3d_robust_diag SCANS OUT.json KEY:VARIANT[,KEY:VARIANT...]   (or @file with one per line)
"""
import json
import sys
from pathlib import Path

import numpy as np


def main():
    scans, out, keys = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    keys = [l.strip() for l in open(keys[1:])] if keys.startswith("@") else keys.split(",")
    from foodscan import segment as S
    from foodscan.loader import Scan
    res = {}
    for kv in keys:
        key, variant = kv.split(":")
        scan = scans / variant / key
        rows = []   # (frame, prompt, kind, n_det, max_score, top_area_frac)

        def probe(fi, prompt, kind, ms, ss):
            rows.append((fi, prompt, kind, len(ss), float(ss.max()), float(ms[int(ss.argmax())].mean())))
        backend = S.Sam3ImageBackend(min_thresh=0.05)
        names = []
        nf = Path(sys.argv[2]).parent / "names" / f"{key}__{variant}.json"
        g = scan / "masks"
        import shutil
        shutil.rmtree(g, ignore_errors=True)
        pts_scan = Scan(scan, poses="arkit")
        from foodscan.fuse import fuse
        from foodscan.labels import estimate_normals
        _, pcd = fuse(pts_scan, voxel=0.0015, stride=2)
        pts = np.asarray(pcd.points)
        meta = S.segment_scan(scan, names, mode="image", out_dir=g, predictor=backend, probe=probe,
                              linker=S.make_linker(scan, pts, estimate_normals(pts), method="covote"))
        food = [r for r in rows if r[1] == "food"]
        mx = [r[4] for r in food]
        res[kv] = {"frames": len(set(r[0] for r in rows)), "food_max_by_frame": [round(x, 3) for x in mx],
                   "frames_ge03": int(sum(x >= 0.3 for x in mx)), "frames_ge01": int(sum(x >= 0.1 for x in mx)),
                   "area_frac_top": [round(r[5], 3) for r in food], "n_instances": len(meta),
                   "link": json.loads((g / "concepts.json").read_text()).get("link")}
        print(kv, {k: v for k, v in res[kv].items() if k != "area_frac_top"}, flush=True)
        out.write_text(json.dumps(res))


if __name__ == "__main__":
    main()
