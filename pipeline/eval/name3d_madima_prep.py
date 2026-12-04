"""Mirror of the Madima23 real-food bundle (REALVAL track, n3d layout, one frame per scene) into the b0 layout eval.name3d_run reads; report-only (docs/NAME_3D.md).  CPU.

    python -m eval.name3d_madima_prep --bundle $S/realval/madima23_derived/bundle --vocab $S/name3d/b0/vocab.json --out OUT

The bundle holds <src>/<scene>/{<key>_0_dim.jpg, pts_<key>.npz, meta.json} (one real frame per scene, so every viewset has exactly one view); `truth_madima.json` = {"gt": {scene: {key: name}}}.
OUT/b0/crops/<src>/<scene>/ gets the same crop and a meta.json with the single view (viewset `c4` = the one crop), OUT/b0/{vocab.json, scenes_madima.txt}.  Nothing under the source bundle is modified.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--vocab", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    scenes = set()
    for src in ("gt", "sam"):
        for sd in sorted((a.bundle / src).iterdir()) if (a.bundle / src).exists() else []:
            m = json.loads((sd / "meta.json").read_text())
            od = a.out / "b0" / "crops" / src / sd.name
            od.mkdir(parents=True, exist_ok=True)
            meta = {"scene": sd.name, "mask_src": src, "instances": {}, "overview_frames": []}
            for key, rec in m["instances"].items():
                f = sd / f"{key}_0_dim.jpg"
                if not f.exists() or not rec.get("views"):
                    continue
                shutil.copy(f, od / f.name)
                v = rec["views"][0]
                meta["instances"][key] = {"ids": rec.get("ids", [int(key)]), "views": [{"frame": v.get("frame", 0), "area": v["area"], "border": v.get("border", False)}], "n_visible_frames": 1}
            (od / "meta.json").write_text(json.dumps(meta))
            scenes.add(sd.name)
    (a.out / "b0").mkdir(parents=True, exist_ok=True)
    shutil.copy(a.vocab, a.out / "b0" / "vocab.json")
    (a.out / "b0" / "scenes_madima.txt").write_text("\n".join(sorted(scenes)) + "\n")
    shutil.copy(a.bundle / "truth_madima.json", a.out / "truth_madima.json")
    print("scenes", len(scenes))


if __name__ == "__main__":
    main()
