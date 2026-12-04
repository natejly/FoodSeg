"""TRAIN capture: the per-scene table and the per-item table of the development set (docs/TRAIN_DEV.md section 4) from `traincap_summary.json` and `e2_causes.json` (numbers, ids and names only).
    python -m tools.traincap_scene_table --summary traincap_summary.json --e2cause e2_causes.json --out-scenes scene_table.tsv --out-items item_table.tsv [--plan-order results/traindev/selection.json] [--out-families family_table_achieved.md]
scene_table.tsv  one line per accepted plate train scene: verdict, recipe, layout, stratum, items, families, mesh origins (`pool_origin` of every item), identity, closest low-frame depth, E2 cause, sensitivity flags;
                 with --plan-order also `planned` (1 when the scene is one of the 150 chosen by tools.traindev_select, 0 when it came from the reserve).
family_table_achieved.md   the family table of what was generated: per family the items of all accepted scenes, of the scenes with both captures passing, their shares, scenes, meshes (compare with results/traindev/family_table_plan.md).
item_table.tsv   one line per item: scene, item id, mesh, category, family, family_fresh, mesh_origin (pool_origin), mesh_in_old_pool, mass_suspect, volume_source, volume_ml, mass_g, kcal, scene verdict.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

SCENE_COLS = ("scene", "recipe", "layout", "stratum", "n_items", "verdict", "in_both_list", "in_strict_list", "identity_exact", "min_depth_low_frames_m", "min_depth_stock_frames_m", "e2_offending_low_frames",
              "e2_cause", "e2_objects", "families", "n_families", "mesh_origins", "family_status", "any_mass_suspect", "any_mesh_in_old_pool", "planned")
ITEM_COLS = ("scene", "item", "mesh", "category", "family", "family_fresh", "mesh_origin", "mesh_in_old_pool", "mass_suspect", "volume_source", "volume_ml", "mass_g", "kcal", "scene_verdict")


def scene_rows(summary: dict, e2: dict, chosen: set[str] | None = None) -> list[list]:
    out = []
    for sid in sorted(summary["scenes"]):
        s, e = summary["scenes"][sid], e2["scenes"].get(sid, {}) if e2 else {}
        fd = (summary.get("failure_detail") or {}).get(sid, {})
        pf = [f for f in e.get("frames", []) if f["level"] == "fail"]
        low = ",".join(str(f["frame"]) for f in pf if f["kind"] == "low_frame")
        obj = ",".join(sorted({(f["object"] or {}).get("name") or "" for f in pf}))
        fams = sorted({it.get("family") for it in s.get("items") or [] if it.get("family")})
        origins = ",".join(f"{k}:{v}" for k, v in sorted(Counter(it.get("pool_origin") or "?" for it in s.get("items") or []).items()))
        out.append([sid, s["recipe"], s["layout"], s["stratum"], s["n_items"], "pass" if s["in_both_list"] else fd.get("class", "?"), int(s["in_both_list"]), int(bool(s["in_both_list"] and s.get("identity_exact") is True)),
                    {True: "exact", False: "roundoff", None: ""}[s.get("identity_exact")], f"{e['min_depth_low_frames_m']:.4f}" if e.get("min_depth_low_frames_m") is not None else "",
                    f"{e['min_depth_stock_frames_m']:.4f}" if e.get("min_depth_stock_frames_m") is not None else "", low, e.get("primary_cause") or "", obj, ";".join(fams), len(fams), origins,
                    s["family_status"], int(s["any_mass_suspect"]), int(s["any_mesh_in_old_pool"]), "" if chosen is None else int(sid in chosen)])
    return out


def item_rows(summary: dict) -> list[list]:
    out = []
    for sid in sorted(summary["scenes"]):
        s = summary["scenes"][sid]
        fd = (summary.get("failure_detail") or {}).get(sid, {})
        for it in s.get("items") or []:
            out.append([sid, it.get("id"), it.get("mesh"), it.get("category"), it.get("family"), int(bool(it.get("family_fresh"))), it.get("pool_origin") or "", int(bool(it.get("mesh_in_old_pool"))),
                        int(bool(it.get("mass_suspect"))), it.get("volume_source") or "", it.get("volume_ml") if it.get("volume_ml") is not None else "", it.get("mass_g") if it.get("mass_g") is not None else "",
                        it.get("kcal") if it.get("kcal") is not None else "", "pass" if s["in_both_list"] else fd.get("class", "?")])
    return out


def family_table_md(summary: dict) -> str:
    """Per family: items / scenes / meshes of ALL accepted scenes and of the scenes with both captures passing."""
    fam: dict = {}
    for sid, s in summary["scenes"].items():
        for it in s.get("items") or []:
            d = fam.setdefault(it.get("family"), {"fresh": bool(it.get("family_fresh")), "all": 0, "both": 0, "scenes_all": set(), "scenes_both": set(), "meshes_both": set()})
            d["all"] += 1
            d["scenes_all"].add(sid)
            if s["in_both_list"]:
                d["both"] += 1
                d["scenes_both"].add(sid)
                d["meshes_both"].add(it.get("mesh"))
    na, nb = sum(d["all"] for d in fam.values()), sum(d["both"] for d in fam.values())
    L = ["| family | fresh | items, all accepted scenes | share | items, both captures pass | share | scenes (both pass) | meshes (both pass) |", "|---|---|---|---|---|---|---|---|"]
    for f, d in sorted(fam.items(), key=lambda kv: (-kv[1]["both"], -kv[1]["all"], str(kv[0]))):
        L.append(f"| {f} | {'yes' if d['fresh'] else 'no'} | {d['all']} | {100 * d['all'] / max(na, 1):.1f} % | {d['both']} | {100 * d['both'] / max(nb, 1):.1f} % | {len(d['scenes_both'])} | {len(d['meshes_both'])} |")
    n_sc_a = len(summary["scenes"])
    n_sc_b = sum(1 for s in summary["scenes"].values() if s["in_both_list"])
    L.append(f"| **total** ({len(fam)} families) | | **{na}** ({n_sc_a} scenes) | | **{nb}** ({n_sc_b} scenes) | | | |")
    return "\n".join(L) + "\n"


def write_tsv(path, cols, rows) -> None:
    Path(path).write_text("\t".join(cols) + "\n" + "".join("\t".join(str(x) for x in r) + "\n" for r in rows))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--e2cause", default=None)
    ap.add_argument("--out-scenes", required=True)
    ap.add_argument("--out-items", required=True)
    ap.add_argument("--plan-order", default=None, help="results/traindev/selection.json: marks the scenes of the chosen 150")
    ap.add_argument("--out-families", default=None, help="markdown family table of the achieved set")
    a = ap.parse_args(argv)
    sm = json.loads(Path(a.summary).read_text())
    e2 = json.loads(Path(a.e2cause).read_text()) if a.e2cause and Path(a.e2cause).exists() else None
    chosen = set(json.loads(Path(a.plan_order).read_text())["chosen"]) if a.plan_order else None
    sr, ir = scene_rows(sm, e2, chosen), item_rows(sm)
    write_tsv(a.out_scenes, SCENE_COLS, sr)
    write_tsv(a.out_items, ITEM_COLS, ir)
    if a.out_families:
        Path(a.out_families).write_text(family_table_md(sm))
    print(f"{len(sr)} scenes -> {a.out_scenes}; {len(ir)} items -> {a.out_items}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
