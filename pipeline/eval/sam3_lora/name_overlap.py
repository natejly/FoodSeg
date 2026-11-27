"""PREREG section 12: eval-vs-train name-string overlap.   python -m eval.sam3_lora.name_overlap --splits results/sam3_lora/splits

Prompt string of an item = segment.simplify(name, False) (what the benchmark sends; the per-scene 12-prompt cap is not applied here, so this is an
upper bound on what is trained on). Reports, per eval split, distinct strings, how many also occur among train strings, and the item-weighted share."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from foodscan import segment


def names_of(listfile: Path) -> Counter:
    c: Counter = Counter()
    for ln in listfile.read_text().splitlines():
        if ln.strip():
            inst = json.loads((Path(ln.split("\t")[1].strip()) / "gt/masks/instances.json").read_text())
            c.update(v["name"] for k, v in inst.items() if int(k) < 252)
    return c


def overlap(train: Counter, ev: Counter) -> dict:
    out = {}
    for label, f in (("raw_name", lambda n: " ".join(n.replace("_", " ").lower().split())), ("prompt", lambda n: segment.simplify(n, False))):
        tr = {f(n) for n in train}
        e = Counter()
        for n, k in ev.items():
            e[f(n)] += k
        hit = [s for s in e if s in tr]
        out[label] = {"eval_distinct": len(e), "in_train": len(hit), "not_in_train": sorted(set(e) - tr),
                      "item_share_in_train": sum(e[s] for s in hit) / max(sum(e.values()), 1), "eval_items": sum(e.values()), "train_distinct": len(tr)}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", type=Path, required=True)
    a = ap.parse_args(argv)
    tr = names_of(a.splits / "train.txt")
    print(json.dumps({s: overlap(tr, names_of(a.splits / f"{s}.txt")) for s in ("val", "dev", "test")}, indent=1))


if __name__ == "__main__":
    main()
