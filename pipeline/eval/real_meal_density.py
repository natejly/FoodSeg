"""Replay the mass step (density_table.estimate_mass) on a saved real-meal result, with the item names the
fixed segmentation now returns. Replaces the old hard-coded density override (retired).

    python pipeline/eval/real_meal_density.py RESULT_DIR --assign "1=kiwi,2=sweet potato"

Reads result_default_density.json (the original run, all items named "fruit"), writes result.json.
--assign is only needed for runs made before the prompt/name split (segment.prompt_origin).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.density_table import estimate_mass  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("result_dir")
ap.add_argument("--assign", required=True, help='"id=name,..."')
a = ap.parse_args()
rd = Path(a.result_dir)
res = json.loads((rd / "result_default_density.json").read_text())
name_of = {int(i): n for i, n in (p.split("=") for p in a.assign.split(","))}
for it in res["items"]:
    it["name"] = name_of[it["id"]]
    m = estimate_mass(it["name"], "food", it["volume_envelope_ml"], it["footprint_cm2"], it["height_mm"])  # "food" = SAM 3 hint
    it.update(m)
    it["density_g_per_ml"] = m["density_used_g_ml"]
res["totals"]["mass_g"] = sum(it["mass_g"] for it in res["items"])
res["totals"]["volume_solid_est_ml"] = sum(it["volume_solid_est_ml"] for it in res["items"])
(rd / "result.json").write_text(json.dumps(res, indent=1))
for it in res["items"]:
    print(f"{it['name']}: kind {it['kind']} ({it['kind_source']}), env {it['volume_envelope_ml']:.0f} mL, "
          f"solid_est {it['volume_solid_est_ml']:.0f} mL x {it['density_used_g_ml']:.2f} ({it['density_source'][:30]}) = {it['mass_g']:.0f} g")
