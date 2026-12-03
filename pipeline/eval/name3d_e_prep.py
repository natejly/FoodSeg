"""Arm E: bundle of ISOLATED-ITEM SPLAT RENDERS (sibling track splatfuse, docs/SPLAT_FUSION.md stage C) in the layout of eval.name3d_run.  CPU, cluster.

    python -m eval.name3d_e_prep --views $S/splat/c/views --cond Iitem --b0 $S/name3d/b0 --n3d $S/name3d/bundle_dev --out OUT

For every DEV GT item with renders (`<cond>__<scene>__i<gid>__f<frame>.npz`: rgb 720 x 960, bool mask, depth; the three captured viewpoints and one canonical 45 deg view) the crop
is built exactly like the study's `dim` crops (square box around the mask, 25 % margin, background blurred and darkened, 896 px) from the RENDER instead of the camera frame.  Writes
OUT/b0/crops/gt/<scene>/<gid>_<r>_dim.jpg + meta.json (views = the 4 renders, ordered captured viewpoints first, canonical last), OUT/b0/{vocab.json, scenes_dev.txt}, and
OUT/n3d/gt/<scene>/meta.json with the same views, `score` = mask area and the geometry of the camera-frame bundle (so the size text and the retrieval sets work unchanged); the crop files
of the n3d side are links to the same images.  Instances without renders are absent (they have no answer, as for any missing view).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from eval import cropname_crops as CC
from eval import name3d_prep as PR


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--cond", default="Iitem")
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--side", type=int, default=896)
    a = ap.parse_args(argv)
    scenes = (a.b0 / "scenes_dev.txt").read_text().split()
    files: dict = {}
    for f in a.views.iterdir():
        if f.name.startswith(a.cond + "__"):
            _, scene, item, fr = f.stem.split("__")
            files.setdefault((scene, int(item[1:])), []).append((fr, f))
    ob, on = a.out / "b0", a.out / "n3d"
    done = []
    for scene in scenes:
        mp = a.n3d / "gt" / scene / "meta.json"
        if not mp.exists():
            continue
        meta3 = json.loads(mp.read_text())
        mb = {"scene": scene, "mask_src": "gt", "instances": {}, "overview_frames": []}
        m3 = {"scene": scene, "mask_src": "gt", "plane": meta3.get("plane"), "side": a.side, "k": 4, "instances": {}}
        cd, nd = ob / "crops" / "gt" / scene, on / "gt" / scene
        cd.mkdir(parents=True, exist_ok=True)
        nd.mkdir(parents=True, exist_ok=True)
        for key, rec in meta3["instances"].items():
            fl = files.get((scene, int(key)))
            if not fl:
                continue
            fl = sorted(fl, key=lambda t: (t[0] == "fcanon", t[0]))
            views_b, views_n = [], []
            for r, (fr, f) in enumerate(fl[:4]):
                z = np.load(f, allow_pickle=True)
                rgb, m = Image.fromarray(z["rgb"]), z["mask"].astype(bool)
                st = CC.view_stats(None, m) if hasattr(CC, "view_stats") else None
                if st is None:
                    continue
                im = PR.render_dim(rgb, PR.blur_frame(rgb), m, st["box"], a.side)
                im.save(cd / f"{key}_{r}_dim.jpg", quality=92)
                if not (nd / f"{key}_{r}_dim.jpg").exists():
                    os.link(cd / f"{key}_{r}_dim.jpg", nd / f"{key}_{r}_dim.jpg")
                views_b.append({"frame": fr, "area": st["area"], "border": st["border"]})
                views_n.append({"frame": fr, "area": st["area"], "vf": 1.0, "border": st["border"], "score": float(st["area"]), "az": 0.0})
            if views_b:
                mb["instances"][key] = {"ids": [int(key)], "views": views_b, "n_visible_frames": len(views_b)}
                m3["instances"][key] = {"ids": [int(key)], "geom": rec.get("geom"), "views": views_n, "n_visible_frames": len(views_n)}
        (cd / "meta.json").write_text(json.dumps(mb))
        (nd / "meta.json").write_text(json.dumps(m3, default=float))
        done.append(scene)
        print(scene, {k: len(v["views"]) for k, v in mb["instances"].items()}, flush=True)
    shutil.copy(a.b0 / "vocab.json", ob / "vocab.json")
    (ob / "scenes_dev.txt").write_text("\n".join(done) + "\n")


if __name__ == "__main__":
    main()
