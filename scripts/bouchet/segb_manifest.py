"""Benchmark manifest of the segmentation stress benchmark: per scene stratum, dish, items (asset id, ground-truth volume),
contact graph (item pairs whose settled GT surface samples come within CONTACT_MM) and QA result.

  python segb_manifest.py --plan plan.json --scenes ROOT/scans --qa QA_DIR --out manifest.json [--ids s902000 ...] [--attempts attempts.json]

Contact graph: gt/points.npz holds dense surface samples of every item at its settled pose (world frame); a pair touches when the
nearest sample pair is < CONTACT_MM apart (sample spacing is ~1-2 mm, so the distance is an upper bound of the true surface gap by about that).
Needs numpy + scipy (+ synth.qa_common for the world frame); run in the thesis env with PYTHONPATH=<code>/pipeline.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from synth.qa_common import SceneData

CONTACT_MM = 2.0


def contacts(sd: SceneData, ids: list[int]) -> list[dict]:
    X, lab = sd.points()
    trees = {i: cKDTree(X[lab == i]) for i in ids if (lab == i).sum() > 10}
    out = []
    for a in sorted(trees):
        for b in sorted(trees):
            if b <= a:
                continue
            d = float(trees[a].query(trees[b].data, k=1)[0].min()) * 1e3
            out.append({"a": a, "b": b, "dist_mm": round(d, 2), "touch": bool(d < CONTACT_MM)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=None, help="plan.json (segbench); omit for non-planned scenes (pilot)")
    ap.add_argument("--stratum", default="sparse", help="stratum for scenes not in the plan")
    ap.add_argument("--scenes", required=True, help="dir holding the scene dirs")
    ap.add_argument("--qa", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--attempts", default=None, help="json {scene: {seed, round, ...}} written by the driver")
    a = ap.parse_args()
    plan = json.load(open(a.plan)) if a.plan else {"strata": {}, "scenes": {}}
    strata = {sid: name for name, ids in plan["strata"].items() for sid in ids}
    att = json.load(open(a.attempts)) if a.attempts else {}
    root = Path(a.scenes)
    ids = a.ids or sorted(p.name for p in root.iterdir() if (p / "gt.json").exists())
    man = {}
    for sid in ids:
        d = root / sid
        gt = json.load(open(d / "gt.json"))
        qa_f = Path(a.qa) / f"{sid}.json"
        qa = json.load(open(qa_f)) if qa_f.exists() else {}
        items = [{"id": it["id"], "name": it["name"], "category": it.get("category"), "asset": it.get("asset_id"), "asset_id": it.get("asset_id"),
                  "volume_ml": round(float(it["volume_ml"]), 2), "mass_g": it.get("mass_g")} for it in gt["items"]]
        pairs = contacts(SceneData(d), [it["id"] for it in items])
        prov = gt.get("provenance", {})
        planned = plan["scenes"].get(sid)
        kind = gt["container"]["kind"]
        man[sid] = {"stratum": strata.get(sid) or a.stratum, "kind": kind, "dish": kind, "scan_dir": str(d.resolve()),
                    "contacts": [[p["a"], p["b"]] for p in pairs if p["touch"]], "n_items": len(items),
                    "n_kinds": len({it["category"] for it in items}), "items": items,
                    "total_volume_ml": round(float(gt["total_volume_ml"]), 2),
                    "contact_pairs": [[p["a"], p["b"]] for p in pairs if p["touch"]], "pair_distances_mm": pairs,
                    "n_contact_pairs": sum(p["touch"] for p in pairs), "contact_mm": CONTACT_MM,
                    "planned_items": [i["asset_id"] if "asset_id" in i else i["id"] for i in planned["items"]] if planned else None,
                    "colour_spread_dE": planned["colour_spread_dE"] if planned else None,
                    "layout": (prov.get("mesh_only") or {}).get("layout"), "seed": prov.get("seed"),
                    "scene_index": prov.get("scene_index"), "generation": att.get(sid),
                    "qa": "pass" if qa.get("status") == "pass" else str(qa.get("status")),
                    "qa_detail": {"failed": qa.get("failed"), "warned": qa.get("warned")}}
    Path(a.out).write_text(json.dumps({"contact_mm": CONTACT_MM, "scenes": man}, indent=1))
    print(len(man), "scenes ->", a.out)


if __name__ == "__main__":
    main()
