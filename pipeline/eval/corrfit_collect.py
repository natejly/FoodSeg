"""corrfit stage 1 collector: per-scene JSONs of eval.corrfit_run -> one items CSV + one per-scene CSV.  Tolerant of scenes still missing or failed (counted, listed).

    python -m eval.corrfit_collect --root DIR [--tag ptag] [--list FILE] [--out-prefix PATH] [--extra]

items CSV columns: scene, split, recipe, item_id, name, category, kind, dish, true_vol_ml, geom_vol_ml, y,
  then (meta) family, mesh, mesh_split, rm_kind, y_unclipped, n_gt, gt_ids, gt_names, touch, asset, container, scored, n_kept, gate,
  then f_<feature> for the 119 frozen stack_sam_v2 item features (corrfit_run.F_COLS order); with --extra also x_<col> for the other numeric item_table columns (written to a second file).
`kind` = the nightgen shape kind of the owned mesh (SPLIT.json: bulky / flat / piece / elongated / floret); `rm_kind` = run_meal's kind of the item (a feature, kind_* one-hots).
y = log(true / max(geom, 1 mL)) clipped to +-3 (the stack's target); NaN for orphans / unscored rows (n_gt = 0 or true <= 1 mL).  true_vol_ml is NaN for orphans.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from eval.corrfit_run import F_COLS

HEAD = ["scene", "split", "recipe", "item_id", "name", "category", "kind", "dish", "true_vol_ml", "geom_vol_ml", "y"]
META = ["family", "mesh", "mesh_split", "rm_kind", "y_unclipped", "n_gt", "gt_ids", "gt_names", "touch", "asset", "container", "scored", "n_kept", "gate"]


def collect(root, tag: str | None = None, scenes=None, extra: bool = False):
    """-> (items df, scene df, extra df | None, report dict).  root/<tag>/<scene>.json; tag None = the only tag directory."""
    root = Path(root)
    if tag is None:
        tags = sorted(d.name for d in root.iterdir() if d.is_dir() and d.name.startswith("p") and d.name not in ("_work", "claims"))
        assert len(tags) == 1, f"several tags {tags}: pass --tag"
        tag = tags[0]
    want = list(scenes) if scenes is not None else None
    files = sorted((root / tag).glob("s*.json"))
    items, srows, xrows, errors = [], [], [], {}
    seen = set()
    for f in files:
        if want is not None and f.stem not in want:
            continue
        j = json.loads(f.read_text())
        seen.add(f.stem)
        if "error" in j:
            errors[f.stem] = j["error"]
            srows.append({**j.get("scene_row", {"scene": f.stem}), "status": "error", "error": j["error"]})
            continue
        srows.append({**j["scene_row"], "status": "ok", "error": ""})
        for r in j["rows"]:
            d = {k: r.get(k) for k in HEAD if k not in ("kind",)}
            d["kind"] = r.get("shape_kind", "")
            for k in META:
                d[k] = r.get(k)
            d["gt_ids"] = " ".join(str(x) for x in (r.get("gt_ids") or []))
            d["gt_names"] = "|".join(r.get("gt_names") or [])
            d.update({f"f_{c}": (r["f"].get(c) if r.get("f") else None) for c in F_COLS})
            items.append(d)
            if extra:
                xrows.append({"scene": r["scene"], "item_id": r["item_id"], **{f"x_{k}": v for k, v in (r.get("x") or {}).items()}})
    cols = HEAD + META + [f"f_{c}" for c in F_COLS]
    it = pd.DataFrame(items, columns=cols)
    for c in ["true_vol_ml", "geom_vol_ml", "y", "y_unclipped", "touch"] + [f"f_{c}" for c in F_COLS]:
        it[c] = pd.to_numeric(it[c], errors="coerce")
    sc = pd.DataFrame(srows)
    xd = pd.DataFrame(xrows) if extra else None
    missing = sorted(set(want) - seen) if want is not None else []
    rep = {"tag": tag, "n_files": len(seen), "n_ok": int((sc["status"] == "ok").sum()) if len(sc) else 0, "n_error": len(errors), "errors": errors, "missing": missing,
           "n_items": int(len(it)), "n_scored": int(it["y"].notna().sum())}
    return it, sc, xd, rep


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--list", type=Path, help="scene list (missing scenes are reported, not an error)")
    ap.add_argument("--out-prefix", type=Path, default=None, help="default ROOT/corrfit_<tag>; writes <prefix>_items.csv, _scenes.csv, _report.json (and _extra.csv)")
    ap.add_argument("--extra", action="store_true")
    a = ap.parse_args(argv)
    scenes = [ln.split("\t")[0].strip() for ln in a.list.read_text().splitlines() if ln.strip()] if a.list else None
    it, sc, xd, rep = collect(a.root, a.tag, scenes, a.extra)
    pre = a.out_prefix or (a.root / f"corrfit_{rep['tag']}")
    it.to_csv(f"{pre}_items.csv", index=False)
    sc.to_csv(f"{pre}_scenes.csv", index=False)
    if xd is not None:
        xd.to_csv(f"{pre}_extra.csv", index=False)
    Path(f"{pre}_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "errors"}), "errors:", len(rep["errors"]))


if __name__ == "__main__":
    main()
