"""writeup_dataset_scenestyle: the scene-style parameters of the 21 older development plates (set D of docs/writeup/DATASET.md), one row per plate.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_dataset_scenestyle.py SPEC_DIR [--out results/dataset_scenestyle/D_plates.csv]

SPEC_DIR holds `<scene>/spec.json`, the scene specifications of the 40 first development scenes (a local copy outside the repository; the
specification files of the other sets stay on the university cluster and were not copied).  The scene ids of set D are the scenes of set D in
`results/fullplates/stage3/rows_slim3.csv.gz`; every one of them must have a specification whose dish is a plate.  The output holds only the
generator's own scene parameters (style, plate outline, key light, table, rig, table objects): no mesh, no truth, no render.  It is committed so that the
realised counts of DATASET.md (section 2.3 and Table 10.10, written by `writeup_dataset_stats.py`) have a source file.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
ROWS = REPO / "results" / "fullplates" / "stage3" / "rows_slim3.csv.gz"
OUT = REPO / "results" / "dataset_scenestyle" / "D_plates.csv"
COLUMNS = ["scene", "style", "plate_outline", "hard_key", "key_window_pattern", "hand_shadow", "glass_pane_rig", "table_surface", "mat_under_plate",
           "table_objects", "second_dish"]


def features(scene: str, spec: dict) -> dict:
    """The scene-style parameters of one specification (keys of `spec_hard._sample_scene_hard`)."""
    cont, light = spec["container"], spec.get("lighting") or {}
    sun = light.get("sun")
    dist = spec.get("distractors") or []
    mat = spec.get("mat")
    return {
        "scene": scene,
        "style": spec["style"],
        "plate_outline": "rounded square" if float(cont.get("square", 0.0)) > 0 else "round",
        "hard_key": "yes" if sun else "no",
        "key_window_pattern": "yes" if (sun or {}).get("gobo") else "no",
        "hand_shadow": "yes" if light.get("hand") else "no",
        "glass_pane_rig": "yes" if spec.get("rig") else "no",
        "table_surface": "photographed texture" if (spec.get("table") or {}).get("pbr") else "plain colour",
        "mat_under_plate": mat["kind"] if mat else "none",
        "table_objects": len(dist),
        "second_dish": "yes" if any(d.get("name") == "plate2" for d in dist) else "no",
    }


def plate_scenes() -> list[str]:
    rows = pd.read_csv(ROWS, usecols=["set", "scene"])
    return sorted(rows[rows["set"] == "D"]["scene"].unique())


def build(spec_dir: Path, scenes: list[str]) -> list[dict]:
    out = []
    for sc in scenes:
        p = spec_dir / sc / "spec.json"
        if not p.exists():
            raise SystemExit(f"{p}: no specification for scene {sc} of set D")
        spec = json.loads(p.read_text())
        if spec["container"]["kind"] != "plate":
            raise SystemExit(f"scene {sc} of set D is not a plate in its specification")
        out.append(features(sc, spec))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("spec_dir", type=Path)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    rows = build(a.spec_dir, plate_scenes())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
