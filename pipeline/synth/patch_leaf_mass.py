"""Rewrite leaf-stack GT mass in finished nvpilot_v3 gt.json files without re-rendering (same rule as itemstats.bulk_envelope_mass).

    python -m synth.patch_leaf_mass SPLIT_DIR... [--dry-run] [--log patch_leaf_mass.jsonl]    e.g. .../nvpilot_v3/train .../val .../test

mass_g = volume_envelope_ml x density_for(category, 'leaves') (kale now 0.089); density_g_ml, bulk_density_g_ml, mass_source updated.
Each changed gt.json is first copied to gt.json.bak_mass (never overwritten); every changed value is logged as one JSON line.
Idempotent; scenes whose render has not finished have no gt.json and are skipped (rerun later). Nutrition is asset-derived, not mass-derived, so untouched.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synth.density import density_for  # noqa: E402


def patch(gt_path: Path, dry: bool, log) -> int:
    gt = json.loads(gt_path.read_text()); n = 0
    for it in gt["items"]:
        if (it.get("shape") or {}).get("kind") != "leaves" or it.get("mass_source") not in ("density", "density_envelope") or not (it.get("volume_envelope_ml") or 0) > 0:
            continue
        d = density_for(it["category"], "leaves"); m = it["volume_envelope_ml"] * d
        if abs(m - it["mass_g"]) < 1e-9 and it["mass_source"] == "density_envelope":
            continue
        log.write(json.dumps(dict(scan=str(gt_path.parent), id=it["id"], name=it["name"], mass_g=[it["mass_g"], m], density_g_ml=[it.get("density_g_ml"), d],
                                  bulk_density_g_ml=[it.get("bulk_density_g_ml"), d], mass_source=[it["mass_source"], "density_envelope"])) + "\n")
        it["mass_g"], it["density_g_ml"], it["bulk_density_g_ml"], it["mass_source"] = m, d, d, "density_envelope"; n += 1
    if n and not dry:
        bak = gt_path.with_name("gt.json.bak_mass")
        if not bak.exists():
            shutil.copy2(gt_path, bak)
        gt_path.write_text(json.dumps(gt))
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("dirs", nargs="+", type=Path); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--log", type=Path, default=Path("patch_leaf_mass.jsonl")); a = ap.parse_args()
    tot = scans = 0
    with open(a.log, "a") as log:
        for d in a.dirs:
            for p in sorted(d.glob("scans/*/gt.json")):
                k = patch(p, a.dry_run, log); tot += k; scans += bool(k)
    print(f"{'would change' if a.dry_run else 'changed'} {tot} items in {scans} scans")
