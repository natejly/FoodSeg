"""PAR/claims lowring audit, script 02: check the camera dry-run facts and the pilot QA numbers quoted in docs/LOW_RING.md
against results/lowring/pilot/*.json (committed).  Only json / numpy; reads the repo, writes results/par_claims/lowring_recompute/02_dry_pilot.json.

Facts checked (doc line in brackets):
  [17]  stock orbit median elevation 48 deg on the 40 DEV scenes, minimum 28 deg (T0 entries: el_med, el_min per scene)
  [120] at EL 20 deg the 0.20 m rim clearance raised 284 of 320 low frames; median low-frame distance 0.33 m vs 0.27 m stock;
        2 low frames moved for clutter, none dropped; conf-2 share 0.68 low vs 0.97 stock on s902000
  [115] T0 re-render vs stock scan on s902000 / s902004: clean depth max |diff| 8.0e-5 / 5.0e-5 m, masks identical
"""
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
PIL = REPO / "results" / "lowring" / "pilot"
OUT = REPO / "results" / "par_claims" / "lowring_recompute"
OUT.mkdir(parents=True, exist_ok=True)

dry = json.load(open(PIL / "dry_summary_partial.json"))
res = {"arms_in_dry_summary": {a: len(v) for a, v in dry.items()}}

t0 = dry["T0"]
res["T0_scenes"] = len(t0)
res["T0_el_med_median_over_scenes"] = float(np.median([s["el_med"] for s in t0]))
res["T0_el_min_min_over_scenes"] = float(np.min([s["el_min"] for s in t0]))
res["T0_el_min_median_over_scenes"] = float(np.median([s["el_min"] for s in t0]))
res["T0_dist_med_median_over_scenes_m"] = float(np.median([s["dist_med"] for s in t0]))

for arm in ("T1", "T2", "T3", "T5", "T4"):
    if arm not in dry:
        continue
    v = dry[arm]
    n_low = int(sum(s["n_low"] for s in v))
    res[arm] = {
        "scenes": len(v),
        "n_low_frames": n_low,
        "dropped": int(sum(s["dropped"] for s in v)),
        "blocked_first": int(sum(s["blocked_first"] for s in v)),
        "raised": int(sum(s["raised"] for s in v)),
        "dist_low_med_median_over_scenes_m": float(np.median([s["dist_low_med"] for s in v if s.get("dist_low_med") is not None])) if n_low else None,
        "dist_low_med_min_max_over_scenes_m": [float(np.min([s["dist_low_med"] for s in v if s.get("dist_low_med") is not None])),
                                               float(np.max([s["dist_low_med"] for s in v if s.get("dist_low_med") is not None]))] if n_low else None,
        "rim_clear_min_low_min_m": float(np.min([s["rim_clear_min_low"] for s in v if s.get("rim_clear_min_low") is not None])) if n_low else None,
        "cam_z_min_min_m": float(np.min([s["cam_z_min"] for s in v])),
        "kinds": {k: sum(1 for s in v if s["kind"] == k) for k in ("plate", "bowl")},
    }
# the plate subset of T2
if "T2" in dry:
    pl = [s for s in dry["T2"] if s["kind"] == "plate"]
    res["T2_plates"] = {"scenes": len(pl), "n_low": int(sum(s["n_low"] for s in pl)), "raised": int(sum(s["raised"] for s in pl)),
                        "dist_low_med_range_m": [float(min(s["dist_low_med"] for s in pl)), float(max(s["dist_low_med"] for s in pl))],
                        "dist_low_med_median_m": float(np.median([s["dist_low_med"] for s in pl])),
                        "dropped": int(sum(s["dropped"] for s in pl)), "blocked_first": int(sum(s["blocked_first"] for s in pl))}

# pilot QA files
qa = {}
for f in sorted(PIL.glob("qa_*.json")):
    d = json.load(open(f))
    vs = d.get("vs_stock", {})
    qa[f.stem] = {
        "n_frames": d["n_frames"], "kind": d["kind"],
        "depth_clean_max_abs_diff_m": vs.get("depth_clean_max_abs_diff_m"),
        "depth_clean_median_abs_diff_m": vs.get("depth_clean_median_abs_diff_m"),
        "mask_diff_pixels": vs.get("mask_diff_pixels"),
        "item_volume_max_abs_diff_ml": vs.get("item_volume_max_abs_diff_ml"),
        "exported_pose_max_abs_diff": vs.get("exported_pose_max_abs_diff"),
        "reproduces": vs.get("reproduces"),
        "conf2_share_stock_p50": (d.get("conf2_share_stock") or {}).get("p50"),
        "conf2_share_low_p50": (d.get("conf2_share_low") or {}).get("p50"),
        "n_raised_for_rim": (d.get("lowring") or {}).get("n_raised_for_rim"),
        "n_dropped": (d.get("lowring") or {}).get("n_dropped"),
        "n_blocked_first_choice": (d.get("lowring") or {}).get("n_blocked_first_choice"),
        "min_frames_visible": d.get("min_frames_visible"),
        "mean_visible_surface_frac": d.get("mean_visible_surface_frac"),
    }
res["pilot_qa"] = qa
json.dump(res, open(OUT / "02_dry_pilot.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "pilot_qa"}, indent=1)[:3500])
for k, v in qa.items():
    print(k, v)
