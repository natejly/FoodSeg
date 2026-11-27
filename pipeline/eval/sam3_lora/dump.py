"""SAM 3 dump for the LoRA benchmark (spec "Evaluation"): one script for both arms, so only the weights differ.

    python -m eval.sam3_lora.dump --arm stock|lora [--adapter ckpt.pt] --out ROOT --list LIST [--seed N] [--deadline-min M]

Same dump format, prompts and detection floor as eval.samlift_dump (reused), with the generic key "food" := detections of "single food item" (the `fsmn` config of
results/samprompt/README.md; eval.samprompt_dump `--variant food:single food item` did the same by CPU post-processing of a base dump). Prompt names come from segment.prompt_names
(simplify_names=False) of the code in use, so both arms and the replay see the same strings.
Every dump index records mask_source (sam3 | sam3_lora), git commit, arm, adapter path, weights sha256 and the numerics (TF32, autocast); eval.samlift_run copies them into each result row.
Numerics policy (PREREG Amendment 4): sam3's model_builder turns TF32 on at import; set_numerics() sets it explicitly after the model is built, identically for both arms.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import time
import traceback
from pathlib import Path

from eval.runmeal_learned_run import claim
from eval.samlift_dump import dump_scene
from foodscan import segment

GENERIC = "single food item"
TF32 = True     # production default: what stock inference gets from the sam3 import


def set_numerics(tf32: bool = TF32) -> dict:
    import torch
    seen = {"matmul": bool(torch.backends.cuda.matmul.allow_tf32), "cudnn": bool(torch.backends.cudnn.allow_tf32)}
    torch.backends.cuda.matmul.allow_tf32 = tf32
    torch.backends.cudnn.allow_tf32 = tf32
    return {"tf32_matmul": tf32, "tf32_cudnn": tf32, "tf32_after_sam3_import": seen, "matmul_precision": torch.get_float32_matmul_precision(),
            "autocast": "fp16 (Sam3ImageBackend.set_image/detect)", "backbone": "half", "torch": torch.__version__}


def git_commit() -> str:
    c = os.environ.get("SAM3_LORA_COMMIT")
    if c:
        return c
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, text=True).strip()
    except Exception:                                                                     # noqa: BLE001
        return "unknown"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


class GenericBackend:
    """Backend whose generic key "food" is answered by the prompt "single food item"; everything else is passed through."""

    def __init__(self, inner):
        self.inner = inner

    def set_image(self, img):
        return self.inner.set_image(img)

    def detect(self, state, prompt):
        return self.inner.detect(state, GENERIC if prompt == segment.FOOD else prompt)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["stock", "lora"])
    ap.add_argument("--adapter", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--generic", choices=["single", "food"], default="single",
                    help="single (default, the LoRA benchmark): key \"food\" := detections of \"single food item\"; food: the plain \"food\" prompt (the main path, seg-upgrade arm C0)")
    ap.add_argument("--min-thresh", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    a = ap.parse_args(argv)
    if (a.arm == "lora") != (a.adapter is not None):
        raise SystemExit("--adapter is required for arm lora and forbidden for arm stock")
    scenes = [(ln.split("\t")[0], Path(ln.split("\t")[1])) for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(scenes)
    backend, meta, t0 = None, None, time.time()
    for sset, sd in scenes:
        f = a.out / sset / f"{sd.name}.npz"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if not claim(a.out, "dump", f"{sset}_{sd.name}"):
            continue
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            if backend is None:
                inner = segment.Sam3ImageBackend(min_thresh=a.min_thresh, cap=60, lora_ckpt=a.adapter)
                backend = GenericBackend(inner) if a.generic == "single" else inner
                import sam3
                if (inner.lora_modules > 0) != (a.arm == "lora"):      # mask_source comes from what was loaded, --arm must agree
                    raise SystemExit(f"--arm {a.arm} but the backend merged {inner.lora_modules} adapter modules")
                meta = {"mask_source": "sam3_lora" if inner.lora_modules > 0 else "sam3", "lora_modules": inner.lora_modules, "arm": a.arm, "git_commit": git_commit(),
                        "numerics": set_numerics(), "generic_prompt": GENERIC if a.generic == "single" else segment.FOOD, "sam3_version": getattr(sam3, "__version__", "unknown"),
                        "adapter": str(a.adapter) if a.adapter else None, "adapter_sha256": sha256(a.adapter) if a.adapter else None,
                        "weights_sha256": os.environ.get("SAM3_WEIGHTS_SHA256")}
                print("meta", meta, flush=True)
            print("ok", sd.name, f"{dump_scene(sd, f, backend, a.min_thresh, meta):.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()
        shutil.rmtree(a.out / ".claim" / "dump" / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
