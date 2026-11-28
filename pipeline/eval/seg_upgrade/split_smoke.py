"""GPU smoke test of Sam3ImageBackend(lora_mode="split"): on a few frames its output must equal combine_split applied to two separately run backends (stock, adapter).

    python -m eval.seg_upgrade.split_smoke --adapter ADAPTER.pt --list LIST --scenes 3 --frames 4 [--params JSON] --out smoke.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from eval.samlift_dump import IMAGE_SIDE, prompts_for
from foodscan import segment


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--scenes", type=int, default=3)
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--params", default=None)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    kw = {**segment.SPLIT_DEFAULT, **(json.loads(a.params) if a.params else {})}
    mt = min([segment.FOOD_THRESH, segment.NAME_THRESH, *segment.AUX_THRESH.values()])    # segment_scan's production min_thresh
    stock = segment.Sam3ImageBackend(min_thresh=mt, cap=60)
    lora = segment.Sam3ImageBackend(min_thresh=mt, cap=60, lora_ckpt=a.adapter)
    split = segment.Sam3ImageBackend(min_thresh=mt, cap=60, lora_ckpt=a.adapter, lora_mode="split", split_kw=kw)   # live backend, production min_thresh and kwargs
    assert lora.lora_modules > 0 and split.lora_modules == lora.lora_modules
    rep = {"min_thresh": mt, "params": kw, "n_prompt_frames": 0, "n_equal": 0, "n_split_changed": 0, "max_score_diff": 0.0, "diffs": []}
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][:a.scenes]
    for sset, d in lines:
        sd = Path(d)
        prompts = [p for p in prompts_for(sd)]
        prompts = ["single food item" if p == segment.FOOD else p for p in prompts]
        for f in sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))[::6][:a.frames]:
            img = Image.open(f).convert("RGB")
            sc = IMAGE_SIDE / max(img.size)
            if sc < 1:
                img = img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR)
            ss, ls, sp = stock.set_image(img), lora.set_image(img), split.set_image(img)
            for p in prompts:
                sm, s_ = stock.detect(ss, p)
                lm, l_ = lora.detect(ls, p)
                em, es = segment.combine_split_arrays(sm, s_, lm, l_, prompt=p, **kw)
                gm, gs = split.detect(sp, p)
                rep["n_prompt_frames"] += 1
                same = gm.shape == em.shape and np.array_equal(gm, em) and np.allclose(gs, es, atol=1e-6)
                rep["n_equal"] += int(same)
                rep["n_split_changed"] += int(len(es) != len(s_) or not np.array_equal(em, sm))
                if gm.shape == em.shape:
                    rep["max_score_diff"] = max(rep["max_score_diff"], float(np.abs(gs - es).max()) if len(es) else 0.0)
                if not same:
                    rep["diffs"].append({"scene": sd.name, "frame": f.name, "prompt": p, "n_split": len(gs), "n_expected": len(es)})
            del ss, ls, sp
    a.out.write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    if rep["n_equal"] != rep["n_prompt_frames"]:
        raise SystemExit("split backend differs from combine_split on separate runs")


if __name__ == "__main__":
    main()
