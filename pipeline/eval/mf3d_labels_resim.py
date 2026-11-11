"""CPU re-score of the labelling fix from the masks SAM 3 already wrote (no GPU, no SAM): the B scans' masks/ + instances.json
are copied into a symlink view of the scan, `segment.name_generic` (single VLM name -> generic "food" takes it; the old
instances.json carries no name_px, so the multi-name pixel rule is not replayed) is applied to the names, then the new run_meal
(labels.merge_contiguous after the lift) runs. Output = mf3d_e2e_run B-format JSON in OUT/B/<variant>/<key>.json.

    python -m eval.mf3d_labels_resim SCANS PROMPTS_RAW OUT VIEWS [--shard K --nshards N] [--pairs FILE] [--no-merge]
PROMPTS_RAW = a finished run's raw/ (B/<variant>/<key>.json supplies the VLM prompts).  Resumable."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path


def view(src: Path, dst: Path, masks: Path | None = None) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for n in ("rgb", "depth", "conf", "frames.jsonl", "meta.json", "gt", "gt.json"):
        if (src / n).exists() and not (dst / n).exists():
            os.symlink((src / n).resolve(), dst / n)
    shutil.rmtree(dst / "masks", ignore_errors=True)
    shutil.copytree((masks or src) / "masks", dst / "masks", ignore=shutil.ignore_patterns("raw"))
    (dst / "lift.npz").unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("prompts_raw", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("views", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--pairs", default="", help="KEY:VARIANT lines")
    ap.add_argument("--masks-alt", type=Path, default=None, help="scan root whose masks/ (with name_px) win where present (e2e_scans_labels: the 251 GPU re-run scans)")
    ap.add_argument("--no-merge", action="store_true")
    ap.add_argument("--no-rename", action="store_true", help="skip segment.name_generic (isolates the merge)")
    a = ap.parse_args()
    from eval.mf3d_e2e_run import mask_iou
    from foodscan import run_meal as rm
    from foodscan.segment import _choose_name, name_generic
    rm.MERGE_ITEMS = not a.no_merge
    todo = sorted((v, p.stem) for v in ("orbit", "top1") for p in (a.prompts_raw / "B" / v).glob("*.json"))
    if a.pairs:
        want = {tuple(l.strip().split(":")[::-1]) for l in open(a.pairs) if l.strip()}
        todo = [t for t in todo if t in want]
    for i, (variant, key) in enumerate(todo):
        if i % a.nshards != a.shard:
            continue
        dst = a.out / "B" / variant / f"{key}.json"
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads((a.prompts_raw / "B" / variant / f"{key}.json").read_text())
        t = time.time()
        try:
            prompts = old.get("prompts") or []
            src, vd = a.scans / variant / key, a.views / a.out.parent.name / variant / key   # one view tree per OUT (parallel runs)
            alt = a.masks_alt / variant / key if a.masks_alt else None
            view(src, vd, alt if alt and (alt / "masks" / "instances.json").exists() else None)
            ij = vd / "masks" / "instances.json"
            meta = json.loads(ij.read_text())
            origin = {" ".join(p.replace("_", " ").lower().split()): p for p in prompts}
            # SAM prompt strings (as in name_generic); with name_px the saved name may already be a rename (labels_v1 run): re-choose it
            m2 = {k: {**v, "name": _choose_name(v["name_px"]) if "name_px" in v else v.get("prompt", v["name"])} for k, v in meta.items()}
            for v in m2.values():
                v.pop("name_source", None)
            if not a.no_rename:
                name_generic(m2, list(origin))
            for v in m2.values():                                       # back to the original item names
                v["name"] = origin.get(v["name"], v["name"])
                if v.get("name_candidates"):
                    v["name_candidates"] = [origin.get(c, c) for c in v["name_candidates"]]
            ij.write_text(json.dumps(m2))
            res = rm._run(vd, names=prompts, segment=False, nutrition=False, poses="arkit", pose_refine=False, support_local=False, dish_surface="off", fuse_stride=2, fuse_min_conf=2)
            out = {"key": key, "variant": variant, "mode": "B", "vlm_empty": not prompts, "prompts": prompts, **mask_iou(vd), "result": res}
        except Exception as e:                                          # noqa: BLE001
            out = {"key": key, "variant": variant, "mode": "B", "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        out["seconds"] = round(time.time() - t, 1)
        dst.write_text(json.dumps(out, default=float))
        print(f"[resim] {variant}/{key}: {'ERR ' + out['error'] if 'error' in out else 'ok %ss' % out['seconds']}", flush=True)


if __name__ == "__main__":
    main()
