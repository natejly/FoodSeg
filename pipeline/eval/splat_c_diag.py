"""splatfuse stage C diagnostic (docs/SPLAT_FUSION.md C.6, synthetic only): how close is the aligned SAM 3D surface to the TRUE surface, on the visible samples and on the hidden-underside samples, per input condition.

    python -m eval.splat_c_diag --fit DIR[,DIR...] --out DIR [--boot 2000]

From the per-view records of eval.splat_c_fit (`hid_med_mm` / `hid_p90_mm` = median / 90th percentile distance from the item's GT hidden-underside + contact samples to the aligned mesh surface, `vis_med_mm` the same for
all the item's GT samples, `resid_mm` the alignment residual to the observed points).  Per item: median over the item's captured views (not the canonical view); per condition median over items [scene-clustered CI];
paired differences between conditions on the items present in both.  GT is used for this diagnostic only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.splat_c_score import boot_stat, fmt, load_fits

KEYS = ("resid_mm", "vis_med_mm", "hid_med_mm", "hid_p90_mm")


def item_values(fits: dict, cond: str, rung: str, key: str) -> dict:
    out = {}
    for sc, items in fits.items():
        for iid, conds in items.items():
            fr = (conds.get(cond) or {})
            vals = [v[rung][key] for f, v in fr.items() if f != "canon" and v.get(rung) and v[rung].get(key) is not None]
            if vals:
                out[(sc, int(iid))] = float(np.median(vals))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    fits = load_fits(a.fit)
    conds = [c for c in ("R", "Rref", "Idish", "Iitem", "Isam") if any(c in conds_ for items in fits.values() for conds_ in items.values())]
    res: dict = {}
    L = ["# Stage C diagnostic: distance of the true surface to the aligned SAM 3D mesh (mm), per input condition, per item = median over the captured views", "",
         "| rung | condition | n items | alignment residual to the observed points | visible GT samples to mesh (median) | hidden-underside samples to mesh (median) | hidden-underside samples to mesh (p90) |", "|---|---|---|---|---|---|---|"]
    for rung in ("B", "NP"):
        res[rung] = {}
        vals = {c: {k: item_values(fits, c, rung, k) for k in KEYS} for c in conds}
        for c in conds:
            row = []
            for k in KEYS:
                d = vals[c][k]
                row.append(fmt(boot_stat(list(d.values()), [x[0] for x in d], np.median, a.boot), 2))
            res[rung][c] = {k: boot_stat(list(vals[c][k].values()), [x[0] for x in vals[c][k]], np.median, a.boot) for k in KEYS}
            L.append(f"| {rung} | {c} | {len(vals[c]['hid_med_mm'])} | " + " | ".join(row) + " |")
        L.append("")
        for aa, bb in (("R", "Idish"), ("R", "Iitem"), ("Iitem", "Idish"), ("R", "Rref")):
            if aa in conds and bb in conds:
                for k in ("hid_med_mm", "vis_med_mm"):
                    da, db = vals[aa][k], vals[bb][k]
                    keys = sorted(set(da) & set(db))
                    if len(keys) >= 3:
                        d = np.array([db[x] - da[x] for x in keys])
                        res[rung][f"{bb}-{aa}:{k}"] = boot_stat(d, [x[0] for x in keys], np.median, a.boot)
                        L.append(f"{rung}: paired {bb} - {aa}, {k}: {fmt(res[rung][f'{bb}-{aa}:{k}'], 2)} mm (n={len(keys)})")
        L.append("")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "C_diag.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "C_diag.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
