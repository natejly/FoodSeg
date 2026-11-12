"""Open-VLM critic (Qwen2-VL-2B-Instruct, weights cached under $QWEN_CACHE): "how many distinct foods are in this masked crop" -> P(multi).

    python -m eval.samprompt_vlm --dump D --list L --train-list LT --out J [--model MODEL.pkl] [--per-scene 25]

P(multi) = 1 - P("1") / sum_k P(str(k)), k = 1..5, from the next-token distribution after the question (continuous, so it thresholds like the learned critic).
Evaluation: the same randomly drawn candidate detections (--per-scene per scene, seed 0) are scored by the VLM and, with --model, by the learned critic;
the VLM threshold is the best-F1 one on the TRAIN list, accuracy is reported on --list (dev subset).  Reserved sets are refused.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

from eval.samlift_report import check_sets
from eval.samprompt_critic import Critic, iter_ctx, metrics, pick_threshold

MODEL = "Qwen/Qwen2-VL-2B-Instruct"
QUESTION = ("This image shows a region of a plate of food (the rest is grayed out). How many distinct foods are visible in the region? "
            "Count each different food, and each separate piece of a different food, once. Answer with a single digit.")


class VlmCritic:
    def __init__(self, model: str = MODEL, device: str = "cuda"):
        import torch
        from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
        self.proc = AutoProcessor.from_pretrained(model, cache_dir=os.environ.get("QWEN_CACHE"), min_pixels=128 * 28 * 28, max_pixels=448 * 28 * 28)
        self.m = Qwen2VLForConditionalGeneration.from_pretrained(model, cache_dir=os.environ.get("QWEN_CACHE"), dtype=torch.float16).to(device).eval()
        self.ids = [self.proc.tokenizer.convert_tokens_to_ids(str(k)) for k in range(1, 6)]
        self.device, self.torch = device, torch

    @staticmethod
    def crop(img: Image.Image, mask: np.ndarray) -> Image.Image:
        ys, xs = np.nonzero(mask)
        pad = 12
        x0, x1, y0, y1 = max(xs.min() - pad, 0), xs.max() + pad + 1, max(ys.min() - pad, 0), ys.max() + pad + 1
        a = np.asarray(img).copy()
        a[~mask] = (a[~mask] * 0.25 + 128 * 0.75).astype(np.uint8)
        return Image.fromarray(a[y0:y1, x0:x1])

    def prob(self, c: dict) -> float:
        img = self.crop(c["img"], c["mask"])
        msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": QUESTION}]}]
        text = self.proc.apply_chat_template(msgs, add_generation_prompt=True)
        inp = self.proc(text=[text], images=[img], return_tensors="pt").to(self.device)
        with self.torch.no_grad():
            lg = self.m(**inp).logits[0, -1].float()
        p = self.torch.softmax(lg[self.ids], 0).cpu().numpy()
        return float(1 - p[0])


def sample(dump: Path, lines: list, per_scene: int, vlm: VlmCritic, lr: Critic | None) -> dict:
    from foodscan.sam_replay import ReplayBackend
    rng = np.random.default_rng(0)
    y, pv, pl = [], [], []
    for sset, d in lines:
        sd = Path(d)
        f = dump / sset / f"{sd.name}.npz"
        if not f.exists():
            continue
        cs = list(iter_ctx(sd, ReplayBackend(f)))
        for k in rng.permutation(len(cs))[:per_scene]:
            y.append(cs[k]["label"])
            pv.append(vlm.prob(cs[k]))
            pl.append(lr.prob(cs[k]) if lr else np.nan)
        print("scored", sd.name, len(y), flush=True)
    return dict(y=np.array(y), vlm=np.array(pv), lr=np.array(pl))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--train-dump", type=Path, required=True)
    ap.add_argument("--train-list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", type=Path, default=None, help="samprompt_critic model.pkl to score on the same candidates")
    ap.add_argument("--per-scene", type=int, default=25)
    ap.add_argument("--train-scenes", type=int, default=30)
    a = ap.parse_args(argv)
    rd = lambda p: [ln.split("\t") for ln in p.read_text().splitlines() if ln.strip()]   # noqa: E731
    dev, tr = rd(a.list), rd(a.train_list)[:a.train_scenes]
    check_sets({x[0] for x in dev + tr})
    vlm, lr = VlmCritic(), (Critic(a.model) if a.model else None)
    t, d = sample(a.train_dump, tr, a.per_scene, vlm, lr), sample(a.dump, dev, a.per_scene, vlm, lr)
    thr = pick_threshold(t["y"], t["vlm"])
    rep = {"vlm_thr_from_train": thr, "vlm_train": metrics(t["y"], t["vlm"], thr), "vlm_dev": metrics(d["y"], d["vlm"], thr)}
    if lr:
        rep["lr_dev_same_candidates"] = metrics(d["y"], d["lr"], lr.thr)
    a.out.write_text(json.dumps(rep, indent=1))
    np.savez(a.out.with_suffix(".npz"), **{f"dev_{k}": v for k, v in d.items()}, **{f"train_{k}": v for k, v in t.items()})
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
