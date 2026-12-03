"""Bundles of the overnight synthetic set ("nightgen", docs/NIGHTGEN.md) for the larger DEV-like naming check of docs/NAME_3D.md.  CPU, cluster.

    python -m eval.name3d_ng_prep --scans $S/nightgen/gen/scans --manifest $P/nightgen/manifest.jsonl --split val --out OUT [--worker I --nworkers N] [--limit N]

GT-instance condition only (the SAM-lifted instances of nightgen need the full pipeline and are not built here).  Per accepted scene of the split (category-disjoint from the train split):
instances = the scored GT items (gt.json volume_ml > 1 and not off_container, masks gt/masks), as in eval.cropname_crops mask-src gt.  Writes
OUT/b0/crops/gt/<scene>/ (the crop-naming study's 4 views, `dim` 896 px, via eval.cropname_crops.build_scene), OUT/n3d/gt/<scene>/ (eval.name3d_prep, 5 views + geometry + points),
OUT/truth_<worker>.json = {"gt": {scene: {gid: true name}}}.  Merge step: --merge writes OUT/b0/{scenes_ng.txt,vocab.json} and OUT/truth.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from eval import cropname_crops as CC
from eval import name3d_prep as PR


def scenes_of(manifest: Path, split: str) -> list[str]:
    out = []
    for ln in manifest.read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("status") == "accepted" and r.get("split") == split:
                out.append(r["scene"])
    return sorted(set(out))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--split", default="val")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--vocab", type=Path, default=None)
    a = ap.parse_args(argv)
    scenes = scenes_of(a.manifest, a.split)[: a.limit]
    if a.merge:
        truth = {"gt": {}}
        for f in sorted(a.out.glob("truth_*.json")):
            truth["gt"].update(json.loads(f.read_text())["gt"])
        done = sorted(truth["gt"])
        (a.out / "truth.json").write_text(json.dumps(truth))
        (a.out / "b0").mkdir(exist_ok=True)
        (a.out / "b0" / "scenes_ng.txt").write_text("\n".join(done) + "\n")
        if a.vocab:
            shutil.copy(a.vocab, a.out / "b0" / "vocab.json")
        print("merged", len(done), "scenes")
        return
    CC.SIDE = 896
    mine = scenes[a.worker::a.nworkers]
    truth = {"gt": {}}
    for s in mine:
        sd = a.scans / s
        gt = json.loads((sd / "gt.json").read_text())
        items = [it for it in gt["items"] if float(it["volume_ml"]) > 1.0 and not it.get("off_container")]
        if not items:
            continue
        inst = {int(it["id"]): [int(it["id"])] for it in items}
        nfr = len(CC.load_frames(sd))
        mdir = sd / "gt" / "masks"
        if not (a.out / "n3d" / "gt" / s / "meta.json").exists():
            PR.build_scene3d(Path("."), Path("."), a.out / "n3d", s, "gt", 5, 896, True, override=(sd, inst, mdir))
        if not (a.out / "b0" / "crops" / "gt" / s / "meta.json").exists():
            CC.build_instances = lambda data, scene_, src, sd=sd, inst=inst, mdir=mdir, nfr=nfr: (sd, nfr, inst, mdir)
            CC.build_scene(Path("."), a.out / "b0" / "crops", s, "gt", 4)
            for f in list((a.out / "b0" / "crops" / "gt" / s).glob("*_plain.jpg")) + list((a.out / "b0" / "crops" / "gt" / s).glob("*_mark.jpg")) + list((a.out / "b0" / "crops" / "gt" / s).glob("overview_?.jpg")):
                f.unlink()
        truth["gt"][s] = {str(it["id"]): it["name"] for it in items}
        print(s, len(items), flush=True)
        (a.out / f"truth_{a.worker}.json").write_text(json.dumps(truth))


if __name__ == "__main__":
    main()
