"""VAL capture: one line per accepted validation plate scene (verdict, recipe, layout, stratum, items, identity, closest low-frame depth, E2 cause) from valcap_summary.json and e2_causes.json.
    python -m tools.valcap_scene_table --summary S.json --e2cause E.json --out scene_table.tsv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

COLS = ("scene", "recipe", "layout", "stratum", "n_items", "verdict", "in_both_list", "in_strict_list", "identity_exact", "min_depth_low_frames_m", "min_depth_stock_frames_m", "e2_offending_low_frames", "e2_cause", "e2_object",
        "family_status", "any_mass_suspect", "any_mesh_in_old_pool")


def rows(summary: dict, e2: dict) -> list[list]:
    out = []
    for sid in sorted(summary["scenes"]):
        s, e = summary["scenes"][sid], e2["scenes"].get(sid, {})
        fd = (summary.get("failure_detail") or {}).get(sid, {})
        pf = [f for f in e.get("frames", []) if f["level"] == "fail"]
        low = ",".join(str(f["frame"]) for f in pf if f["kind"] == "low_frame")
        obj = ",".join(sorted({(f["object"] or {}).get("name") or "" for f in pf}))
        out.append([sid, s["recipe"], s["layout"], s["stratum"], s["n_items"], "pass" if s["in_both_list"] else fd.get("class", "?"), int(s["in_both_list"]), int(bool(s["in_both_list"] and s.get("identity_exact") is True)),
                    {True: "exact", False: "roundoff", None: ""}[s.get("identity_exact")], f"{e['min_depth_low_frames_m']:.4f}" if e.get("min_depth_low_frames_m") is not None else "",
                    f"{e['min_depth_stock_frames_m']:.4f}" if e.get("min_depth_stock_frames_m") is not None else "", low, e.get("primary_cause") or "", obj, s["family_status"], int(s["any_mass_suspect"]), int(s["any_mesh_in_old_pool"])])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--e2cause", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    r = rows(json.loads(Path(a.summary).read_text()), json.loads(Path(a.e2cause).read_text()))
    Path(a.out).write_text("\t".join(COLS) + "\n" + "".join("\t".join(str(x) for x in row) + "\n" for row in r))
    print(f"{len(r)} scenes -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
