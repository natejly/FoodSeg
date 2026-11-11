"""Real iPad scans (kiwi, sweet potato; data/demo_truth.json): plane closing vs fixed 2 mm carving vs the adaptive/auto rule.

    python -m eval.real_adaptive SCANS_ROOT MASKS_ROOT OUT.json     (a held-out check: nothing here was tuned on these scans)
"""
import json
import sys
from pathlib import Path

from eval.real_geom_regress import TRUTH


def main() -> None:
    scans, masks, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    from foodscan import run_meal as RM
    from foodscan import volume as V
    rows = []
    for scan in sorted(TRUTH):
        for cfg, kw, legacy in (("plane", dict(volume="plane"), False), ("fixed 2 mm", dict(volume="carve", carve_margin_mm=2.0), True),
                                ("auto (adaptive)", dict(volume="auto"), False)):
            V.CARVE_VOTE_FRAC, V.CARVE_MIN_VOTES = (0.0, 1) if legacy else (0.05, 2)
            res = RM.run(scans / scan, masks_dir=masks / scan / "masks", nutrition=False, carve_legacy=True, **kw)
            for it in res["items"]:
                gv, gm = TRUTH[scan].get(it["name"], (None, None))
                rows.append({"scan": scan, "config": cfg, "item": it["name"], "gt_ml": gv, "gt_g": gm, "envelope_ml": it["volume_envelope_ml"],
                             "volume_ml": it["volume_ml"], "carved_ml": it.get("volume_carved_ml"), "mass_g": it.get("mass_g"),
                             "carve": res["support"].get("carve")})
                r = rows[-1]
                print(f"{scan[-13:]} {cfg:16s} {it['name']:13s} vol {r['volume_ml']:6.1f} (gt {gv}) mass {r['mass_g']:6.1f} (gt {gm}) {r['carve']}", flush=True)
    out.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
