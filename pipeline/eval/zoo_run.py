"""Model-zoo replay: eval.volseg_run with an alternative depth directory per arm (rung name `Z<method>`), everything else = shipped pipeline.

    ZOO_DEPTH=ROOT python -m eval.zoo_run --list LIST --out OUT --rungs B,Zguided,Zpromptda_l --masks sam --dump DUMP --tag zoo --ckpt stack_sam_v2.pkl [--shard i --nshards n]

Rung B = unmodified scan (baseline).  Rung Z<m> = the same scan with depth/ and smooth_depth/ replaced by ZOO_DEPTH/<m>/<set>/<scene>/depth (eval.zoo_depth output, 256x192);
rgb, conf, gt, poses (ARKit, shipped pose-refinement gate), masks (SAM 3 replay), volume="auto" and the learned correction are untouched.  Score with eval.volseg_score
(arm spec `LABEL=zoo:Z<m>:corr`).  Optional env ZOO_POSES=ROOT: rung `Z<m>` also reads poses_refined.json from ROOT/<m>/<set>/<scene>/ when present (family B).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from eval import volseg_run as V

_setup, _spec = V.setup, V.rung_spec


def setup(sd: Path, cl: Path, rung: str) -> None:
    if not rung.startswith("Z"):
        return _setup(sd, cl, rung)
    _setup(sd, cl, "B")
    m = rung[1:]
    sset = cl.name.split("_", 1)[0]
    src = Path(os.environ["ZOO_DEPTH"]) / m / sset / sd.name / "depth"
    assert src.is_dir(), src
    for sub in ("depth", "smooth_depth"):
        (cl / sub).unlink()
        (cl / sub).symlink_to(src)


def rung_spec(name: str) -> dict:
    return {} if name.startswith("Z") else _spec(name)


V.setup, V.rung_spec = setup, rung_spec

if __name__ == "__main__":
    V.main(sys.argv[1:])
