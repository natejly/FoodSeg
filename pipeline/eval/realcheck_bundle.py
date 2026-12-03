"""realcheck 3(f): crop-naming bundle of the REAL scans in the layout eval.cropname_run reads (docs/CROP_NAMING.md frozen configuration: Qwen3-VL-8B, 4 views, dim rendering at 896 px).

    python -m eval.realcheck_bundle --scans DIR ... --masks-from ROOT --out BUNDLE [--k 4]

Scenes are named r<scan time> (r212836, r213105); an INSTANCE per weighed item, key = 1-based item index in the order kiwi, sweet potato, mask ids of the stored real SAM 3 run
(eval.realcheck_run NAMES).  Writes BUNDLE/crops/sam/<scene>/{key_view_variant.jpg, overview_*.jpg, meta.json}, BUNDLE/vocab.json (table vocabulary as cropname_vocab, empty oracle space),
BUNDLE/scenes_real.txt and BUNDLE/truth.json ({scene: {key: name}}).  Crops are built with eval.cropname_crops.build_scene (SIDE = 896), the instances replaced by the real ones.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import cropname_crops as CC
from eval.realcheck_run import NAMES


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--vocab", type=Path, default=None, help="vocab.json of the crop-naming study (its table list is used; the oracle label space is emptied); default: build it (needs data/fndds)")
    a = ap.parse_args(argv)
    CC.SIDE = 896
    truth, scenes = {}, []
    for sc in a.scans:
        scene = "r" + sc.name[9:15]
        order = ["kiwi", "sweet potato"]
        inst = {str(i + 1): [int(k) for k, v in NAMES[sc.name].items() if v == nm] for i, nm in enumerate(order)}
        inst = {int(k): v for k, v in inst.items()}
        m = a.masks_from / sc.name
        mdir = m / "masks" if (m / "masks").is_dir() else m
        nfr = len(CC.load_frames(sc))
        CC.build_instances = lambda data, scene_, src, sc=sc, inst=inst, mdir=mdir, nfr=nfr: (sc, nfr, inst, mdir)
        CC.build_scene(a.out, a.out / "crops", scene, "sam", a.k)
        truth[scene] = {str(i + 1): nm for i, nm in enumerate(order)}
        scenes.append(scene)
    if a.vocab:
        table = json.loads(a.vocab.read_text())["table"]
    else:
        from eval.cropname_vocab import table_vocab
        table = table_vocab()
    (a.out / "vocab.json").write_text(json.dumps({"table": table, "oracle": []}))
    (a.out / "scenes_real.txt").write_text("\n".join(scenes) + "\n")
    (a.out / "truth.json").write_text(json.dumps(truth))
    print("bundle", a.out, scenes)


if __name__ == "__main__":
    main()
