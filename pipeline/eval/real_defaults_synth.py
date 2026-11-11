"""Synth v4 (multi-item, plate/bowl, distractors, drifting exported poses) through run_meal itself with the scene's GT masks: new default (D) vs the mask-evidence
flags (S, HS, ALL), refine off (r0) and on (r1, pose-refine kwargs of the drifted sets).  Read-only on the scene dirs; new harness, does not touch the v3/v4 scripts.

    python -m eval.real_defaults_synth SCENE_DIR [...] --out ROOT [--refine JSON]
Per scene OUT/res/<scene>.json: {cfg: {items: [{id, name, vol, env, support_local, gt_ml, off_container}], refine_mode}}.  No container template is passed, so the
plate floor is a plain table-plane support (the case support_local targets).
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

from PIL import Image

VARIANTS = {"D": {}, "S": {"support_local": True}, "HS": {"support_local": True, "halo_fix": True},
            "ALL": {"support_local": True, "halo_fix": True, "mask_carve": True}}


def setup(sd: Path, cl: Path) -> None:
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())


def main() -> None:
    from foodscan.run_meal import run
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--refine", default='{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}')
    a = ap.parse_args()
    (a.out / "res").mkdir(parents=True, exist_ok=True)
    rkw = json.loads(a.refine)
    for sd in a.scenes:
        f = a.out / "res" / f"{sd.name}.json"
        res = json.loads(f.read_text()) if f.exists() else {"scene": sd.name}
        gt = json.loads((sd / "gt.json").read_text())
        gti = {int(i["id"]): i for i in gt["items"]}
        t0 = time.time()
        cl = a.out / "scans" / sd.name
        setup(sd, cl)
        for r1 in (0, 1):
            for v, kw in VARIANTS.items():
                cfg = f"r{r1}_{v}"
                if cfg in res and "error" not in res[cfg]:
                    continue
                try:
                    r = run(cl, nutrition=False, poses="arkit", volume="auto", **{"pose_refine": False, "support_local": False, "dish_surface": "off", "fuse_stride": 2, "fuse_min_conf": 2, **kw},   # D/refine-off pinned explicitly (refine and S are run_meal defaults now)
                            **({"pose_refine": True, "pose_refine_kw": dict(rkw)} if r1 else {}))
                    items = [{"id": it["id"], "name": it["name"], "vol": it.get("volume_ml"), "env": it.get("volume_envelope_ml"), "support_local": it.get("support_local"),
                              "gt_ml": (gti.get(it["id"]) or {}).get("volume_ml"), "off_container": bool((gti.get(it["id"]) or {}).get("off_container"))}
                             for it in r.get("items", [])]
                    res[cfg] = {"items": items, "n_gt_items": len(gti), "refine": ((r.get("support") or {}).get("pose_correct") or {}).get("refine"),
                                "mask_evidence": (r.get("support") or {}).get("mask_evidence")}
                except Exception as e:                        # noqa: BLE001
                    res[cfg] = {"error": repr(e), "tb": traceback.format_exc()[-800:]}
                f.write_text(json.dumps(res, default=float))
        shutil.rmtree(cl / "masks" / "raw", ignore_errors=True)
        print(sd.name, [c for c, x in res.items() if isinstance(x, dict) and "error" in x] or "ok", round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
