"""Per-dish predictions from saved n5k_train runs (<run>/best.pt + summary.json), optionally ensembled.

    python -m eval.n5k_predict RUN [RUN ...] --root <N5k root> --cache <cache> --split val --out preds.csv

Same 4-flip TTA and target decoding as n5k_train. Several runs -> equal-weight mean of their predictions
(the ensemble); each run and the ensemble are scored as MAE % of the split's mean. `--split val` is the
10 % held out by the run's own split-seed/val-frac (not available for --full runs). `--split test`
(depth_test_ids) refuses to run without --i-am-phase3.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

from eval.n5k_train import EXTRA, TARGETS, Data, build_model, flips
from eval.nutrition5k import read_metadata, read_split


def run_ids(args: dict, root: Path, data: Data, meta: dict, split: str) -> list[str]:
    if split == "test":
        return [d for d in read_split(root, "depth_test_ids") if d in data.index and d in meta]
    assert args["full"] != "True", "--split val is undefined for a --full run (its val is training data)"
    tr_all = [d for d in read_split(root, "depth_train_ids") if d in data.index and d in meta]
    perm = np.random.default_rng(int(args["split_seed"])).permutation(len(tr_all))
    return [tr_all[i] for i in perm[:int(len(tr_all) * float(args["val_frac"]))]]


def train_ids(args: dict, root: Path, data: Data, meta: dict) -> list[str]:
    tr_all = [d for d in read_split(root, "depth_train_ids") if d in data.index and d in meta]
    perm = np.random.default_rng(int(args["split_seed"])).permutation(len(tr_all))
    n_val = 0 if args["full"] == "True" else int(len(tr_all) * float(args["val_frac"]))
    return [tr_all[i] for i in perm[n_val:]]


@torch.no_grad()
def predict_run(run: Path, root: Path, data: Data, meta: dict, ids: list[str], eval_bs: int) -> np.ndarray:
    a = json.load(open(run / "summary.json"))["args"]
    assert not a["arch_depth"] and float(a["ingr_aux"]) == 0, "dual-branch / ingredient-aux runs not supported"
    comp = a["comp"] == "True"

    def encode(d):
        m = meta[d]
        if not comp:
            return [math.log1p(m[t]) for t in TARGETS]
        return [math.log1p(m["mass"])] + [math.log((m[t] + 0.1) / (m["mass"] + 1.0)) for t in TARGETS[1:]]

    y = torch.tensor([encode(d) for d in train_ids(a, root, data, meta)])
    mu, sd = y.mean(0), y.std(0)
    img_size = (int(data.rgb.shape[1]), int(data.rgb.shape[2]))
    model = build_model(a["arch"], EXTRA[a["channels"]], float(a["drop_path"]), img_size, len(TARGETS), pretrained=False)
    model.load_state_dict(torch.load(run / "best.pt", map_location="cpu"))
    model = model.cuda().to(memory_format=torch.channels_last).eval()
    out = []
    for b in range(0, len(ids), eval_bs):
        x = data.batch([data.index[d] for d in ids[b:b + eval_bs]], "cuda").contiguous(memory_format=torch.channels_last)
        with torch.autocast("cuda", dtype=torch.float16):
            p = torch.stack([model(v).float()[:, :len(TARGETS)] for v in flips(x)]).mean(0)
        out.append(p.cpu() * sd + mu)
    z = torch.cat(out)
    if comp:
        mass = torch.expm1(z[:, :1])
        z = torch.cat([mass, torch.exp(z[:, 1:]) * (mass + 1.0) - 0.1], 1)
    else:
        z = torch.expm1(z)
    return z.clamp(min=0).numpy()


def pct(pred: np.ndarray, true: np.ndarray) -> list[float]:
    return list(100 * np.abs(pred - true).mean(0) / true.mean(0))


def fmt(p: list[float]) -> str:
    return "  ".join(f"{t} {v:.2f}" for t, v in zip(TARGETS, p)) + f"  | mass+kcal {np.mean(p[:2]):.2f}  mean5 {np.mean(p):.2f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", type=Path, nargs="+")
    ap.add_argument("--root", type=Path, required=True, help="Nutrition5k root")
    ap.add_argument("--cache", type=Path, required=True, help="the cache the runs trained on (summary.json holds a staged /tmp path)")
    ap.add_argument("--split", choices=["val", "test"], required=True)
    ap.add_argument("--i-am-phase3", action="store_true", help="required for --split test")
    ap.add_argument("--eval-bs", type=int, default=16)
    ap.add_argument("--out", type=Path, help="csv: dish_id, true_*, pred_* (mean over runs)")
    args = ap.parse_args()
    if args.split == "test" and not args.i_am_phase3:
        sys.exit("refusing --split test without --i-am-phase3")

    meta = read_metadata(args.root)
    data = Data(args.cache, "rgbd_thick")     # all runs here use rgbd_thick; build_model checks channel count
    ids = None
    preds = []
    for run in args.runs:
        a = json.load(open(run / "summary.json"))["args"]
        assert a["channels"] == "rgbd_thick", a["channels"]
        r_ids = run_ids(a, args.root, data, meta, args.split)
        assert ids is None or r_ids == ids, f"{run}: different {args.split} dishes than the first run (split-seed?)"
        ids = r_ids
        preds.append(predict_run(run, args.root, data, meta, ids, args.eval_bs))
    if ids is None:
        sys.exit("no run dirs given")
    true = np.array([[meta[d][t] for t in TARGETS] for d in ids])
    for run, p in zip(args.runs, preds):
        print(f"{run.name:<24}{fmt(pct(p, true))}", flush=True)
    ens = np.mean(preds, 0)
    if len(preds) > 1:
        print(f"{'ENSEMBLE x' + str(len(preds)):<24}{fmt(pct(ens, true))}", flush=True)
    if args.out:
        with open(args.out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["dish_id"] + [f"true_{t}" for t in TARGETS] + [f"pred_{t}" for t in TARGETS])
            for d, t, p in zip(ids, true, ens):
                w.writerow([d] + list(t) + [f"{x:.2f}" for x in p])


if __name__ == "__main__":
    main()
