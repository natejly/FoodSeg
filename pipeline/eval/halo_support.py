"""What does the food sit on?  Height (above the fitted table plane, refined or raw poses) of the pixels around the food by mask label and distance.

  OMP_NUM_THREADS=1 python -m eval.halo_support SCAN     (from pipeline/)  -> results/error_budget/halo_diag/<scan>.support.json
Label 254 = plate (212836), 253 = paper towel (213105), 0 = table. Reports median / quartile height (mm) of pixels of each label within distance bands
of the food mask (native depth px), per pose set (the plate-floor height estimate used by halo_carve's plane-raise variants).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

os.environ.setdefault("EB_WORK", "/tmp/halo/work")
from eval import errbudget_real_run as R  # noqa: E402
from eval.halo_diag import LABELS, frame_geom, load_masks  # noqa: E402
from foodscan.loader import Scan  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "results/error_budget/halo_diag"
BANDS = [(3, 6), (6, 10), (10, 20), (20, 40), (40, 80)]
ITEM_BANDS = [(1, 2), (2, 4), (4, 8), (6, 10), (8, 14), (12, 20)]

if __name__ == "__main__":
    scan = sys.argv[1]
    prep = np.load(Path("/tmp/halo") / scan / "prep.npz")
    sc = Scan(R.scan_dir_for(scan, 0), poses="arkit")
    res = {}
    for tag in ("raw", "ref"):
        P = {int(i): prep["P_" + tag][k] for k, i in enumerate(prep["idx"])}
        n, dd = prep["n_" + tag], float(prep["d_" + tag])
        acc, iacc = {}, {}
        for f in sc.good_frames():
            f.T_cw = P[f.index]
            d, h, zp, valid, h0, wray = frame_geom(f, n, dd)
            lab = np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.index:06d}.png").resize((256, 192), Image.NEAREST))
            food = (lab > 0) & (lab < 253)
            D = ndimage.distance_transform_edt(~food)
            M = load_masks(scan, f)
            for it in LABELS[scan]:
                m = M[it]
                oth = np.zeros_like(m)
                for o in LABELS[scan]:
                    if o != it:
                        oth |= M[o]
                Do = ndimage.distance_transform_edt(~oth)
                Dm = ndimage.distance_transform_edt(~m)
                for a, b in ITEM_BANDS:
                    s2 = valid & ~m & (Dm > a) & (Dm <= b) & (Do > max(b + 2, 4))
                    if s2.sum() > 20:
                        iacc.setdefault((it, a, b), []).append(1e3 * h[s2][::2])
            for name, sel0 in (("table(0)", lab == 0), ("plate254", lab == 254), ("towel253", lab == 253)):
                for a, b in BANDS:
                    s = sel0 & valid & (D > a) & (D <= b)
                    if s.sum():
                        acc.setdefault((name, a, b), []).append(1e3 * h[s][::4])
        res[tag] = {f"{k[0]}|{k[1]}-{k[2]}px": {"median_mm": round(float(np.median(np.concatenate(v))), 2),
                                              "p25_p75": [round(float(np.percentile(np.concatenate(v), q)), 2) for q in (25, 75)],
                                              "n": int(sum(len(x) for x in v)) * 4} for k, v in acc.items()}
        res[tag]["per_item_ring_height_mm"] = {f"{k[0]}|{k[1]}-{k[2]}px": {"median": round(float(np.median(np.concatenate(v))), 2), "p25_p75": [round(float(np.percentile(np.concatenate(v), q)), 2) for q in (25, 75)],
                                                                          "n_frames": len(v)} for k, v in iacc.items()}
        print(scan, tag, json.dumps(res[tag]["per_item_ring_height_mm"]), flush=True)
    (OUT / f"{scan}.support.json").write_text(json.dumps(res, indent=1))
