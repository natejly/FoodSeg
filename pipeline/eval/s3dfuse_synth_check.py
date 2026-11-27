"""GT-mesh placement check on synth items: median NN distance of labelled GT points to the placed mesh surface, mesh volume vs stored gt_ml.

    python -u pipeline/eval/s3dfuse_synth_check.py v3|v4 scene:id [scene:id ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path[:] = [str(Path(__file__).resolve().parents[1])] + [p for p in sys.path if p not in ("", str(Path(__file__).resolve().parent))]
from eval.s3dfuse_synth import R2ROOT, paths  # noqa: E402

from sam3d_fuse.synth_gt import build_gt, check  # noqa: E402

ds = sys.argv[1]
for tok in sys.argv[2:]:
    scene, iid = tok.split(":")
    P = paths(ds, scene)
    res = json.loads((P["cl"] / "result.json").read_text())
    it = next(i for i in res["items"] if int(i["id"]) == int(iid))
    gt, info = build_gt(P["raw"], P["spec"], int(iid), res["reg_R"], res["reg_t"], it["gt_ml"], allow_open=True)
    if gt is None:
        print(tok, it["name"], info, flush=True)
        continue
    c = check(gt)
    print(tok, it["name"], it["source"], f"gt_ml {it['gt_ml']:.2f} mesh_ml {c['mesh_ml']:.2f} ({100 * (c['mesh_ml'] / it['gt_ml'] - 1):+.1f}%)",
          f"nn_med {c['nn_med_mm']:.2f}mm p90 {c['nn_p90_mm']:.2f} rev_med {c['rev_med_mm']:.2f} wt {info['watertight']} hidden {None if gt['hidden'] is None else int(gt['hidden'].sum())}/{info['n_surf']}", flush=True)
