"""CONFIRM: check the metadata join of the pre-registered scorer on the REAL scene list before sealing (metadata only: gt.json item ids and asset ids, the capture summary; no image, no method, no number of any scan).

`frozen_score` joins every scored ground-truth item to META.json by the key `<scene>:<item id>` and ASSERTS that the item's gt.json `asset_id` equals the metadata's `mesh` (docs/CONFIRM_PREREG.md B9.4);
the assertion aborts the whole scoring.  The first version of that join was tested on synthetic scenes and on DEV (whose metadata carries no mesh ids) only, so this check replays it on the listed CONFIRM scenes:
for every scene of the list and for BOTH captures (stock gt.json, T2 gt.json) every gt item must have a summary item with the same id and the same mesh / asset id, the summary must not hold extra items,
and every item must carry the fields the sensitivity rows read (family, family_fresh, mesh_in_old_pool, mass_suspect, volume_source in {mesh_weld, mesh_repaired_meshfix}).
    python -m tools.confirmcap_meta_join_check --ids LIST --summary SUMMARY.json --stock-root R0 --t2-root R2 --out OUT.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

REQUIRED = ("family", "family_fresh", "mesh_in_old_pool", "mass_suspect", "volume_source")
VOLUME_SOURCES = ("mesh_weld", "mesh_repaired_meshfix")


def check_scene(sid: str, summary_scene: dict | None, gt_items: dict[str, list[dict]]) -> list[str]:
    """Problems of one scene: gt_items = {"stock": gt.json items, "T2": gt.json items}."""
    if not summary_scene:
        return ["scene missing from the summary"]
    probs = []
    meta = {int(i["id"]): i for i in summary_scene.get("items") or []}
    for cap, items in gt_items.items():
        ids = {int(i["id"]): i.get("asset_id") for i in items}
        if set(ids) != set(meta):
            probs.append(f"{cap}: gt item ids {sorted(ids)} != summary item ids {sorted(meta)}")
        for g, a in ids.items():
            if g in meta and a != meta[g].get("mesh"):
                probs.append(f"{cap}: item {g} asset_id {a!r} != summary mesh {meta[g].get('mesh')!r}")
    for g, it in meta.items():
        for k in REQUIRED:
            if it.get(k) is None:
                probs.append(f"item {g}: field {k} missing")
        if it.get("volume_source") not in (None,) + VOLUME_SOURCES:
            probs.append(f"item {g}: volume_source {it.get('volume_source')!r} not in {VOLUME_SOURCES}")
    return probs


def run(ids: list[str], summary: dict, stock_root, t2_root) -> dict:
    bad, vs, n_items = {}, Counter(), 0
    for sid in ids:
        sc = summary.get("scenes", {}).get(sid)
        gts = {}
        for cap, root in (("stock", stock_root), ("T2", t2_root)):
            f = Path(root) / sid / "gt.json"
            gts[cap] = json.loads(f.read_text()).get("items") or [] if f.is_file() else []
        pr = check_scene(sid, sc, gts)
        if not gts["stock"] or not gts["T2"]:
            pr.append("gt.json missing or without items")
        if pr:
            bad[sid] = pr[:4]
        for it in (sc or {}).get("items") or []:
            vs[it.get("volume_source")] += 1
            n_items += 1
    return {"n_scenes": len(ids), "n_items": n_items, "n_problem_scenes": len(bad), "problems": bad, "volume_source_items": dict(vs), "ok": not bad}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--stock-root", required=True)
    ap.add_argument("--t2-root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    ids = [ln.split()[0] for ln in Path(a.ids).read_text().splitlines() if ln.strip()]
    res = run(ids, json.loads(Path(a.summary).read_text()), a.stock_root, a.t2_root)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print({k: v for k, v in res.items() if k != "problems"}, list(res["problems"])[:5])
    return 0 if res["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
