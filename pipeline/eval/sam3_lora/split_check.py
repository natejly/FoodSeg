"""Leakage-proof train / val / dev / test scene lists for the SAM 3 LoRA benchmark (results/sam3_lora/PREREG.md).

    python -m eval.sam3_lora.split_check --lists-all ALL.txt --dev dev.txt --test v5h.txt [--out results/sam3_lora/splits]

List files: lines `tag<TAB>scan_dir` (as eval.v5_split). A scene id is `tag/<scan dir name>` (scene names repeat across sets).
  train = (gtrain + v3train + nvtrain) - dev - val        val = (gval + v3val) - dev        dev = lists/dev.txt        test = v5 held-out
check() raises LeakageError on scene overlap among the four lists and on mesh / procedural-generator / meal-template overlap between
train+val and test (reuses eval.v5_split keys); the dev-vs-train overlap is reported only (dev is drawn from train-side sets).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from eval import v5_split

TRAIN_TAGS = ("gtrain", "v3train", "nvtrain")
VAL_TAGS = ("gval", "v3val")


class LeakageError(RuntimeError):
    pass


def read_list(p: Path) -> list[tuple[str, str]]:
    return [tuple(l.split("\t")) for l in Path(p).read_text().splitlines() if l.strip()]


def sid(tag: str, d: str) -> str:
    return f"{tag}/{Path(d).name}"


def build_splits(lists_all: Path, dev: Path, test: Path | None = None) -> dict[str, list[tuple[str, str]]]:
    """-> {"train","val","dev","test": [(tag, dir)]}"""
    allr, devr = read_list(lists_all), read_list(dev)
    devset = {sid(*r) for r in devr}
    val = [r for r in allr if r[0] in VAL_TAGS and sid(*r) not in devset]
    tr = [r for r in allr if r[0] in TRAIN_TAGS and sid(*r) not in devset]
    return {"train": tr, "val": val, "dev": devr, "test": read_list(test) if test else []}


def build_train_list(lists_all: Path, dev: Path) -> list[str]:
    return [sid(*r) for r in build_splits(lists_all, dev)["train"]]


def check(train: list[str], val: list[str], dev: list[str], test: list[str], inv: dict | None = None) -> dict:
    """inv: scene id -> eval.v5_split.scene_record dict (needed for the asset / generator / template checks)."""
    S = {"train": train, "val": val, "dev": dev, "test": test}
    names = list(S)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = set(S[a]) & set(S[b])
            if both:
                raise LeakageError(f"scene overlap {a}/{b}: {sorted(both)[:5]} ({len(both)})")
    for k, v in S.items():
        if len(set(v)) != len(v):
            raise LeakageError(f"duplicate scenes in {k}")
    out = {"n": {k: len(v) for k, v in S.items()}, "asset_checked": inv is not None}
    if inv is None:
        return out
    g = lambda ids: [inv[i] for i in ids]                                        # noqa: E731
    tags = {"train": g(train + val), "dev": g(dev), "test": g(test)}
    _, test_res = v5_split.overlap_report(tags, ["train"], ["test"])
    _, dev_res = v5_split.overlap_report(tags, ["train"], ["dev"])
    _, td_res = v5_split.overlap_report(tags, ["dev"], ["test"])                 # dev is outside `train`, so test vs dev is checked on its own
    for k, label in (("mesh", "mesh asset"), ("proc", "procedural generator"), ("template", "meal template")):
        out[f"test_train_{k}_overlap"] = len(test_res[k]["overlap"])
        out[f"dev_train_{k}_overlap"] = len(dev_res[k]["overlap"])
        out[f"dev_train_{k}_items_covered"] = f'{dev_res[k]["covered"]}/{dev_res[k]["total"]}'
        out[f"test_dev_{k}_overlap"] = len(td_res[k]["overlap"])
        if td_res[k]["overlap"]:
            raise LeakageError(f"{label} overlap dev / test: {td_res[k]['overlap'][:10]} ({len(td_res[k]['overlap'])})")
        if test_res[k]["overlap"]:
            raise LeakageError(f"{label} overlap train+val / test: {test_res[k]['overlap'][:10]} ({len(test_res[k]['overlap'])})")
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lists-all", type=Path, required=True, help="all train-side sets (gtrain gval v3train v3val nvtrain), lines tag<TAB>dir")
    ap.add_argument("--dev", type=Path, required=True)
    ap.add_argument("--test", type=Path, required=True, help="v5 held-out list (results/synth_v5/lists_heldout.txt)")
    ap.add_argument("--out", type=Path, default=Path("../results/sam3_lora/splits"))
    n = ap.parse_args(argv)
    sp = build_splits(n.lists_all, n.dev, n.test)
    inv = {}
    for rows in sp.values():
        for r in rows:
            inv[sid(*r)] = v5_split.scene_record(Path(r[1]))
    try:
        res = check(*[[sid(*r) for r in sp[k]] for k in ("train", "val", "dev", "test")], inv=inv)
    except LeakageError as e:
        print("LEAKAGE:", e)
        sys.exit(1)
    n.out.mkdir(parents=True, exist_ok=True)
    for k, rows in sp.items():
        (n.out / f"{k}.txt").write_text("".join(f"{t}\t{d}\n" for t, d in rows))
    (n.out / "check.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), "\nRESULT: pass")


if __name__ == "__main__":
    main()
