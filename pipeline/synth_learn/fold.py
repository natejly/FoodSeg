"""Train / val fold rule for the learned-estimator scenes (fixed before any generation).

Scenes are generated in blocks of BLOCK=10 consecutive scene indices (one Slurm array task). The fold is a
hash of the block id: val if sha1("synthlearn-fold-v1:<block>") mod 8 == 0, else train. Train-fold scenes draw
food meshes only from the train pool (batch.py --split train), val-fold scenes only from the val pool
(--split val); procedural pieces / toppings / leaves are unrestricted in both. Python prints the fold of a block:
    python -m synth_learn.fold 17
"""
from __future__ import annotations

import hashlib
import sys

BASE = 2000      # first scene index (v3: 0-299, v4: 1000-1079; rng stream = [seed 2, index], so disjoint)
BLOCK = 10
SEED = 2


def fold_of_block(b: int) -> str:
    return "val" if int(hashlib.sha1(f"synthlearn-fold-v1:{b}".encode()).hexdigest(), 16) % 8 == 0 else "train"


def fold_of_index(i: int) -> str:
    return fold_of_block((i - BASE) // BLOCK)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(fold_of_block(int(sys.argv[1])))
    else:
        print("val blocks among 0..99:", [b for b in range(100) if fold_of_block(b) == "val"])
