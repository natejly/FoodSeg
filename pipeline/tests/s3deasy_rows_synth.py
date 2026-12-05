"""Synthetic item rows (the schema of eval.s3deasy_rows) with errors that the tests dictate, for the scorer and the rows builder."""
from __future__ import annotations

import numpy as np
import pandas as pd

from eval import s3deasy_rows as RW
from eval import voldial_r2a as R

ARMS_S = ("S_ext", "S_fuse", "S_mid", "S_hid")


def make_rows(n_cat: int = 8, per_cat: int = 4, err: dict | None = None, contexts=(("gt", "B"), ("sam", "B")), sensors=("ip", "v3b"), flagged=(), vols=None, seed: int = 0) -> pd.DataFrame:
    """One block of rows per (masks, rung) context.  `err[arm]` = a function (item index, sensor, masks) -> relative error of that arm's volume (default: plane +10 %, carve +20 %, stock +40 %, the S arms exact, S_raw -50 %,
    f +5 %).  Item volumes are 30 + 7 i mL unless `vols` (a list indexed by the item index) is given."""
    base = {"plane|stock": lambda i, s, m: 0.10, "carve|stock": lambda i, s, m: 0.20, "stock|stock": lambda i, s, m: 0.40, "S_raw": lambda i, s, m: -0.5, "f": lambda i, s, m: 0.05, **{a: (lambda i, s, m: 0.0) for a in ARMS_S}}
    base.update(err or {})
    rng = np.random.default_rng(seed)
    out = []
    n = 0
    for c in range(n_cat):
        for k in range(per_cat):
            scene = f"sY{c:02d}{k}"
            V = float(vols[n]) if vols is not None else 30.0 + 7.0 * n
            conv = 0.9 if n % 2 == 0 else 0.6
            for masks, rung in contexts:
                for sensor in sensors:
                    e = {a: f(n, sensor, masks) for a, f in base.items()}
                    vp, vc, vs = (V * (1 + e[x]) for x in ("plane|stock", "carve|stock", "stock|stock"))
                    common = {"scene": scene, "gt_id": 1, "item_id": 1 if masks == "gt" else 2, "category": f"cat{c:02d}", "object": f"obj{c}_{k}", "sensor": sensor, "masks": masks, "rung": rung, "true_vol_ml": V,
                              "n_meshes": 12, "n_views": 12, "frames_used": "", "fallback": None, "note": "", "flagged": scene in flagged, "gt_convexity": conv, "v_stock": vs, "v_carve": vc, "v_plane": vp, "v_env": vp * 1.2,
                              "hidden_ml": 2.0, "celltag": f"EASY_T0_{sensor}_{rung}_{masks}_stock"}
                    vols_arm = {"stock|stock": vs, "carve|stock": vc, "plane|stock": vp, "blend|w0.75": float(R.log_blend(np.array([vp]), np.array([vc]), 0.75)[0])}
                    for a in (*ARMS_S, "S_raw", "f"):
                        vols_arm[a] = V * (1 + e[a])
                    for arm, v in vols_arm.items():
                        kind = "baseline" if arm in RW_BASE else ("S" if arm in ARMS_S else "ref")
                        out.append({**common, "arm": arm, "kind": kind, "volume_ml": v})
            n += 1
    df = pd.DataFrame(out)
    for col in RW.COLS:
        if col not in df.columns:
            df[col] = np.nan
    return df[RW.COLS]


RW_BASE = ("plane|stock", "carve|stock", "stock|stock", "blend|w0.75")
