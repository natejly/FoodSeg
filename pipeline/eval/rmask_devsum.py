"""MAIN/realmask: summary of eval.rmask_dev (DEV plate scenes, GT masks + GT names, shipped main path, learned correction OFF).

    python -m eval.rmask_devsum --dev DIR [DIR ...] --items results/frozen/dev/items.csv --out results/realmask/dev_vp_summary.json

Variants (one record per scene and capture; several DIRs are merged by scene): stored = masks exist before pose refinement (the GTM_* arm of FROZEN-1, object refinement rule,
support_local ON), live = what the live arms do (no mask yet: depth refinement rule, support_local skipped), sl_off = only support_local off, rf_off = only the maskless refinement.
Per capture (T0 stock / T2 low-ring) and variant: n items, median signed error and median APE against the mesh volume V_g (66 plate items), the paired relative change against
`stored` (median, quartiles, 10 / 90 %, share of |change| > 2 %), the number of scenes whose refinement decision differs from `stored`, and (for `stored`) the largest difference
to the V_hat of the GTM arm in items.csv (a validity check, ~1e-11 mL).  Numpy / csv / json only.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", type=Path, nargs="+", required=True)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    gtm = {}
    for r in csv.DictReader(open(a.items)):
        if r["arm"] in ("GTM_T0", "GTM_T2") and r["found"] == "1":
            gtm[(r["arm"][-2:], r["scene"], int(r["gid"]))] = (float(r["V_g"]), float(r["V_hat"]))
    recs: dict = {}
    for d in a.dev:
        for f in sorted(d.glob("*.json")):
            r = json.loads(f.read_text())
            if r.get("ok"):
                recs.setdefault((r["cap"], r["scene"]), {}).update({k: v for k, v in r.items() if k in ("stored", "live", "sl_off", "rf_off")})
    out: dict = {}
    for cap in ("T0", "T2"):
        scenes = {s: v for (c, s), v in recs.items() if c == cap and "stored" in v}
        o: dict = {"n_scenes": len(scenes)}
        for var in ("stored", "live", "sl_off", "rf_off"):
            have = {s: v for s, v in scenes.items() if var in v}
            if not have:
                continue
            se, ape, rel, flips, chk = [], [], [], [], []
            modes: dict = {}
            for s, v in have.items():
                modes[v[var]["refine_mode"]] = modes.get(v[var]["refine_mode"], 0) + 1
                if v[var]["refine_mode"] != v["stored"]["refine_mode"]:
                    flips.append(s)
                sv = {i["gid"]: i["volume_ml"] for i in v["stored"]["items"] if i["gid"] is not None and i["n_mask_ids"] == 1}
                xv = {i["gid"]: i["volume_ml"] for i in v[var]["items"] if i["gid"] is not None and i["n_mask_ids"] == 1}
                for gid, vol in xv.items():
                    if (cap, s, gid) in gtm and vol is not None:
                        vg, vh = gtm[(cap, s, gid)]
                        se.append(100 * (vol / vg - 1))
                        ape.append(abs(100 * (vol / vg - 1)))
                        if var == "stored":
                            chk.append(abs(vol - vh))
                    if gid in sv and sv[gid] and vol is not None and var != "stored":
                        rel.append(100 * (vol / sv[gid] - 1))
            rel = np.array(rel)
            o[var] = {"n_scenes": len(have), "n_items": len(se), "refine_modes": modes, "signed_median": float(np.median(se)), "ape_median": float(np.median(ape)),
                      "decision_differs_from_stored": flips}
            if var == "stored":
                o[var]["max_abs_diff_to_GTM_Vhat_ml"] = float(max(chk)) if chk else None
            elif len(rel):
                o[var].update(rel_change_median=float(np.median(rel)), rel_change_q25=float(np.percentile(rel, 25)), rel_change_q75=float(np.percentile(rel, 75)),
                              rel_change_p10=float(np.percentile(rel, 10)), rel_change_p90=float(np.percentile(rel, 90)), rel_change_min=float(rel.min()), rel_change_max=float(rel.max()),
                              share_abs_change_gt_2pct=float((np.abs(rel) > 2).mean()), n_paired=int(len(rel)))
        out[cap] = o
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
