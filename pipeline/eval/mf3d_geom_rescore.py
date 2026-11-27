"""Mass re-score of the MF3D run-A geometry runs under the two volume -> mass rules, with held-out scale fits.

    python3 -m eval.mf3d_geom_rescore RAW_FIX RAW_CARVE --out results/metafood3d/e2e/runs/geom_compare/mass_rescore.md

(a) plane closing: mass from the (support-plane-fixed) envelope, as shipped.
(b) carving: mass from the carved volume via volume.carved_mass_volume (single: carved x ENVELOPE_RATIO so solid = carved;
    every other kind: the carved volume replaces the envelope, no ratio involved for the bulk rule).
Each under three BULK_KIND_SCALE settings: none, as shipped in density_table, and the leave-one-category-out refit of
eval.mf3d_density_rescore (the scale for a held-out category is fitted on the other categories only). Numpy only.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from eval import mf3d_density_rescore as R
from foodscan import density_table as dt
from foodscan.volume import carved_mass_volume


def load(raw_root: Path, feed: str) -> list[dict]:
    base_rows = {(r["key"], r["variant"], r["mode"]): r for r in R.csv.DictReader(open(R.E2E / "per_object.csv"))}
    runs = []
    for variant in ("orbit", "top1"):
        for f in sorted((raw_root / "A" / variant).glob("*.json")):
            raw = json.loads(f.read_text())
            b = base_rows[(raw["key"], variant, "A")]
            if b["bowl"] != "False" or b["error"] or not raw.get("result") or not raw["result"]["items"]:
                continue
            gt = json.loads((R.E2E / "gt" / raw["key"] / "gt.json").read_text())
            items = [copy.deepcopy(i) for i in raw["result"]["items"] if i["volume_envelope_ml"] > 0] or copy.deepcopy(raw["result"]["items"])
            if feed == "carve":
                for i in items:
                    if i.get("volume_carved_ml") is not None:      # --volume auto: scans it kept on plane closing have none
                        i["volume_envelope_ml"] = carved_mass_volume(i["volume_carved_ml"], dt.infer_kind(i["name"])[0])
            runs.append(dict(key=raw["key"], mode="A", variant=variant, category=gt["category"], cat=R.base(gt["category"]),
                             gt=gt, items=items, base=b))
    return runs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("fix", type=Path)
    ap.add_argument("carve", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    md = ["Mass re-score, run A (oracle name + GT masks), non-bowl. median / mean APE % of mass_g vs sheet weight; kcal = oracle-name FNDDS.", ""]
    for label, root, feed in (("(a) plane closing, fixed plane", a.fix, "env"), ("(b) carved volume", a.carve, "carve")):
        runs = load(root, feed)
        cv, full = R.loco_cv(runs, ("solid",))
        with R.scales({}):
            none = [R.score(r) for r in runs]
        shipped = [R.score(r) for r in runs]
        a_orb = [r for r in none if r["variant"] == "orbit"]
        noisy = R.noise_flags(a_orb)
        md += [f"### {label}   (LOCO-fitted solid scale on all categories: {full})", "",
               "| scale | variant | n | mass APE | mass APE, sheet-noise dropped | kcal APE (oracle name) |", "|---|---|---|---|---|---|"]
        for sname, rows in (("none", none), ("shipped (solid 0.87)", shipped), ("LOCO refit (held out)", cv)):
            for v in ("orbit", "top1"):
                g = [r for r in rows if r["variant"] == v]
                md.append(f"| {sname} | {v} | {len(g)} | {R.stat(g, 'ape_mass_new')} | {R.stat([r for r in g if r['key'] not in noisy], 'ape_mass_new')} | {R.stat(g, 'ape_kcal_oracle')} |")
        md.append("")
    a.out.write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
