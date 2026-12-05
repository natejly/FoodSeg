"""szp_collect: the per-cell JSONs of eval.szp_run -> one items CSV, one scene CSV, one report (docs/SIZE_POLICY.md section 0.2).

    python -m eval.szp_collect --root OUT [--cells TAG[,TAG...]] [--lists FILE] --out-prefix PATH

For every celltag directory OUT/<celltag>/ the items of eval.corrfit_dual_collect.collect (stock-run columns, the 119 f_ features, the dual_* columns: dual_v_stock, dual_v_carve = the FORCED-carve
volume (the stock volume on gate-on scenes), dual_v_plane, dual_v_env, dual_path_plane = 1 when the stock gate chose plane closing, dual_sigma_mm = the scene's depth-noise estimate, the carve block of the
forced run) plus
  celltag, set, capture (T0 / T2 / R2 / R3, the part of the celltag after the first underscore group), sensor (ip / v3b), entry, commit,
  height_med_mm, height_mean_mm   median / mean height of the item's points above the support (the stock run's item),
  gt_convexity                    the published scorer's convexity of the owned GT item (REPORTING ONLY, never a policy input),
  refine_mode / refine_gain_all / refine_gain_obj   the scene's pose-refinement record of the stock run,
  gate_used, n_frames             the stock gate's decision and the frame count of the scene,
  forced_ok                       1 when a forced-carve volume exists for the item.
`scored` (from corrfit_run.build_rows: exactly one GT owner and a true volume above 1 mL) is the population of every table; orphans and unscored rows stay in the file.  Cells that are errors or
missing are listed in the report (never silently dropped).  Family / recipe / mesh metadata are NOT in the rows (the scenes are read without a manifest): join them from the committed set summaries.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from eval import corrfit_dual_collect as DC


def split_celltag(tag: str) -> dict:
    """A_T2_v3b -> {set: A, capture: T2, sensor: v3b} (celltags are SET_CAPTURE_SENSOR)."""
    p = tag.split("_")
    return {"set": p[0], "capture": p[1] if len(p) > 1 else "", "sensor": p[2] if len(p) > 2 else ""}


def _extras(root: Path, tag: str) -> tuple[dict, dict]:
    """({(scene, item_id): x-extras of the stock row}, {scene: scene-level extras}) from the JSON files of one celltag."""
    xs, sc = {}, {}
    for f in sorted((root / tag).glob("s*.json")):
        j = json.loads(f.read_text())
        if "error" in j:
            continue
        conv = j.get("gt_convexity") or {}
        ref = j.get("refine") or {}
        sc[f.stem] = {"entry": j.get("entry"), "commit": j.get("commit"), "refine_mode": ref.get("mode"), "refine_gain_all": ref.get("gain_all"), "refine_gain_obj": ref.get("gain_obj"),
                      "gate_used": j["gate"].get("used"), "n_frames": (j.get("scene_row") or {}).get("frames"), "carve2_error": j["gate"].get("carve2_error"), "seconds": j.get("seconds")}
        for r in j["rows_stock"]:
            gids = r.get("gt_ids") or []
            xs[(f.stem, int(r["item_id"]))] = {"height_med_mm": (r.get("x") or {}).get("height_med_mm"), "height_mean_mm": (r.get("x") or {}).get("height_mean_mm"),
                                               "gt_convexity": conv.get(str(gids[0])) if gids and "error" not in conv else None}
    return xs, sc


def collect_cells(root, celltags=None):
    """-> (items df, scenes df, verify df, report dict) over the given celltag directories (default: every directory under root that holds scene JSONs)."""
    root = Path(root)
    tags = list(celltags) if celltags else sorted(d.name for d in root.iterdir() if d.is_dir() and d.name not in ("claims", "preflight", "_work") and any(d.glob("s*.json")))
    items, scenes, verifies, rep = [], [], [], {"celltags": {}, "n_error_cells": 0, "errors": {}}
    for tag in tags:
        it, sc, vr, r = DC.collect(root, tag)
        xs, scx = _extras(root, tag)
        keys = list(zip(it["scene"], it["item_id"].astype(int)))
        meta = split_celltag(tag)
        front = {"celltag": tag, "set": meta["set"], "capture": meta["capture"], "sensor": meta["sensor"]}
        back = {k: pd.to_numeric(pd.Series([(xs.get(kk) or {}).get(k) for kk in keys], index=it.index, dtype=object), errors="coerce") for k in ("height_med_mm", "height_mean_mm", "gt_convexity")}
        for k in ("entry", "commit", "refine_mode", "refine_gain_all", "refine_gain_obj", "gate_used", "n_frames"):
            back[k] = pd.Series([(scx.get(s) or {}).get(k) for s in it["scene"]], index=it.index, dtype=object)
        back["forced_ok"] = it["dual_v_carve"].notna().astype(int)
        it = pd.concat([pd.DataFrame({k: [v] * len(it) for k, v in front.items()}, index=it.index), it, pd.DataFrame(back, index=it.index)], axis=1)
        if len(sc):
            sc.insert(0, "celltag", tag)
            for k in ("entry", "commit", "refine_mode", "refine_gain_all", "refine_gain_obj", "n_frames", "carve2_error", "seconds"):
                sc[k] = [(scx.get(s) or {}).get(k) for s in sc["scene"]]
        if len(vr):
            vr.insert(0, "celltag", tag)
        items.append(it)
        scenes.append(sc)
        verifies.append(vr)
        rep["celltags"][tag] = {k: v for k, v in r.items() if k not in ("errors", "verify")} | {"verify": DC.verify(vr) if len(vr) else {}}
        rep["n_error_cells"] += int(r["n_error"])
        rep["errors"].update({f"{tag}/{s}": e for s, e in r["errors"].items()})
    it_all = pd.concat(items, ignore_index=True) if items else pd.DataFrame()
    sc_all = pd.concat([s for s in scenes if len(s)], ignore_index=True) if any(len(s) for s in scenes) else pd.DataFrame()
    vr_all = pd.concat([v for v in verifies if len(v)], ignore_index=True) if any(len(v) for v in verifies) else pd.DataFrame()
    rep["n_items"] = int(len(it_all))
    rep["n_scored"] = int(it_all["scored"].astype(bool).sum()) if len(it_all) else 0
    return it_all, sc_all, vr_all, rep


def cells_missing(cells_file: Path, root: Path) -> list[str]:
    """`celltag/scene` of every cell of the cells file that has no JSON under root (error JSONs count as present: they are in the report)."""
    miss = []
    for ln in Path(cells_file).read_text().splitlines():
        if ln.strip() and not ln.startswith("#"):
            tag, _, d = ln.split("\t")[:3]
            if not (Path(root) / tag / f"{Path(d.strip()).name}.json").exists():
                miss.append(f"{tag}/{Path(d.strip()).name}")
    return miss


def mark(root: Path, cells_file: Path, tag: str) -> dict:
    """Write root/DONE_<tag> when every cell of the cells file has a JSON (an error JSON counts as done: it is a result of that cell and is listed) and root/INCOMPLETE_<tag> otherwise; the
    counts and the lists go to root/status_<tag>.json and into the marker's first line.  A cell JSON that does not parse counts as missing."""
    root = Path(root)
    st = {"tag": tag, "cells": 0, "ok": 0, "error_cells": [], "missing": []}
    for ln in Path(cells_file).read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        ct, _, d = ln.split("\t")[:3]
        name = f"{ct}/{Path(d.strip()).name}"
        st["cells"] += 1
        f = root / ct / f"{Path(d.strip()).name}.json"
        try:
            j = json.loads(f.read_text()) if f.exists() else None
        except ValueError:
            j = None
        if j is None:
            st["missing"].append(name)
        elif "error" in j:
            st["error_cells"].append(name)
        else:
            st["ok"] += 1
    done = not st["missing"]
    (root / f"status_{tag}.json").write_text(json.dumps(st, indent=1))
    for m in (f"DONE_{tag}", f"INCOMPLETE_{tag}"):
        (root / m).unlink(missing_ok=True)
    (root / (f"DONE_{tag}" if done else f"INCOMPLETE_{tag}")).write_text(f"{'DONE' if done else 'INCOMPLETE'} cells={st['cells']} ok={st['ok']} error={len(st['error_cells'])} missing={len(st['missing'])}\n")
    return st


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--cells", default=None, help="comma-separated celltags (default: all)")
    ap.add_argument("--lists", type=Path, default=None, help="cells file: the report lists the cells that have no JSON yet")
    ap.add_argument("--mark", default=None, help="TAG: only write the marker root/DONE_<TAG> or root/INCOMPLETE_<TAG> for the cells file given with --lists, then exit")
    ap.add_argument("--out-prefix", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.mark:
        st = mark(a.root, a.lists, a.mark)
        print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in st.items()}))
        return
    if a.out_prefix is None:
        ap.error("--out-prefix is required unless --mark is given")
    it, sc, vr, rep = collect_cells(a.root, a.cells.split(",") if a.cells else None)
    if a.lists:
        rep["missing_cells"] = cells_missing(a.lists, a.root)
    pre = str(a.out_prefix)
    it.to_csv(f"{pre}_items.csv", index=False)
    sc.to_csv(f"{pre}_scenes.csv", index=False)
    vr.to_csv(f"{pre}_verify.csv", index=False)
    Path(f"{pre}_report.json").write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({k: (v if k not in ("celltags", "errors", "missing_cells") else len(v)) for k, v in rep.items()}, default=float))


if __name__ == "__main__":
    main()
