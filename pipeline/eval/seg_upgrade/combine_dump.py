"""Build the hybrid ("split") SAM dump on CPU from a stock dump and an adapter dump of the same scenes (seg-upgrade arms C4 / C4m, grid).

    python -m eval.seg_upgrade.combine_dump --stock ROOT --lora ROOT --out ROOT --list LIST --params '{"min_frac":..,"min_px":..,"iou_same":..}' [--seed N]

Per scene and frame, every prompt (aux prompts plate/bowl/cup/fork/... stay stock, segment.SPLIT_SKIP_PROMPTS) is combined with segment.combine_split, the function
Sam3ImageBackend(lora_mode="split") uses live; instances below segment.NAME_THRESH (the lowest threshold segment_scan applies, hence the live backend's floor) are dropped
first. Output in the dump format (eval.samlift_dump) with provenance copied from the two inputs, which must agree on git commit, numerics, weights sha256 and prompt set:
mask_source sam3_lora, adapter sha of the lora dump, arm "split", split_params, and counts (stock masks kept, stock masks replaced by a split, adapter masks in the output = split pieces + added).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import time
from pathlib import Path

import numpy as np

from eval.runmeal_learned_run import claim
from foodscan import segment
from foodscan.sam_replay import ReplayBackend, frame_entry

PARAM_KEYS = ("min_frac", "min_px", "iou_same")
AGREE = ("git_commit", "numerics", "weights_sha256", "generic_prompt")


def combine_commit() -> str:
    from eval.samlift_run import replay_commit
    c = replay_commit()
    if not c:
        raise RuntimeError("cannot determine the combining tree's commit (set SAM3_LORA_COMMIT, add a COMMIT file, or run from a git checkout)")
    return c


def combine_scene(stock: Path, lora: Path, out: Path, params: dict, min_score: float = segment.SPLIT_DEFAULT["min_score"]) -> dict:
    a, b = ReplayBackend(stock), ReplayBackend(lora)
    if a.idx["prompts"] != b.idx["prompts"] or set(a.idx["frames"]) != set(b.idx["frames"]):
        raise ValueError(f"{stock.name}: stock and lora dumps differ in prompts or frames")
    if a.idx.get("mask_source") != "sam3" or b.idx.get("mask_source") != "sam3_lora":
        raise ValueError(f"{stock.name}: expected a stock and an adapter dump, got {a.idx.get('mask_source')} / {b.idx.get('mask_source')}")
    for k in AGREE:
        if a.idx.get(k) != b.idx.get(k):
            raise ValueError(f"{stock.name}: dumps disagree on {k}: {a.idx.get(k)!r} vs {b.idx.get(k)!r}")
    prompts, arrs, idx = a.idx["prompts"], {}, {k: v for k, v in a.idx.items() if k != "frames"}
    idx.update({k: b.idx.get(k) for k in ("adapter", "adapter_sha256", "lora_modules")}, mask_source="sam3_lora", arm="split", split_params={**params, "min_score": min_score},
               frames={})
    cnt = {"stock_kept": 0, "stock_split": 0, "lora_out": 0, "home_ties": 0}
    for fi in sorted(a.idx["frames"], key=int):
        dets = {}
        for p in prompts:
            sm, ss = a.detect(int(fi), p)
            if p in segment.SPLIT_SKIP_PROMPTS:
                dets[p] = (sm, ss)
                continue
            lm, ls = b.detect(int(fi), p)
            mk = lambda m, s: [{"mask": m[i], "score": float(s[i]), "prompt": p} for i in range(len(s))]   # noqa: E731
            st, lo = [x for x in mk(sm, ss) if x["score"] >= min_score], mk(lm, ls)
            res = segment.combine_split(st, lo, min_score=min_score, stats=cnt, **params)
            kept = sum(any(r is s for r in res) for s in st)
            cnt["stock_kept"] += kept
            cnt["stock_split"] += len(st) - kept
            cnt["lora_out"] += sum(not any(r is s for s in st) for r in res)
            h, w = a.idx["frames"][fi]["hw"]
            dets[p] = (np.stack([r["mask"] for r in res]) if res else np.zeros((0, h, w), bool), np.array([r["score"] for r in res], np.float32))
        idx["frames"][fi] = frame_entry(prompts, dets, int(fi), arrs, a.idx["frames"][fi]["hw"])
    idx["split_counts"] = cnt
    idx["combine_commit"] = combine_commit()        # code that built this dump (git_commit stays the SAM-dump commit of the inputs)
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, index=np.array(json.dumps(idx)), **arrs)
    os.replace(tmp, out)
    return cnt


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--lora", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    params = json.loads(a.params)
    if set(params) != set(PARAM_KEYS):
        raise SystemExit(f"--params needs exactly {PARAM_KEYS}")
    scenes = [(ln.split("\t")[0], Path(ln.split("\t")[1])) for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        random.Random(a.seed).shuffle(scenes)
    for sset, sd in scenes:
        f = a.out / sset / f"{sd.name}.npz"
        if f.exists() or not claim(a.out, "combine", f"{sset}_{sd.name}"):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        t = time.time()
        c = combine_scene(a.stock / sset / f"{sd.name}.npz", a.lora / sset / f"{sd.name}.npz", f, params)
        print("ok", sd.name, f"{time.time() - t:.0f}s", c, flush=True)
        shutil.rmtree(a.out / ".claim" / "combine" / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
