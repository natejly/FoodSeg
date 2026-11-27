"""Score naming configs (mf3d_naming_exp names output) with the e2e scorer's synonym-aware matcher, split into dev / held-out halves.

    python -m eval.mf3d_naming_report EXP_DIR [EXP_DIR ...] --out results/metafood3d/e2e/runs/naming_v2/naming_table.md

EXP_DIR holds <config>/names/<variant>/<key>.json (and boxes/); a bare names dir (names/<variant>/...) is scored as config 'names'.
Categories (bowl and non-bowl pooled by base name, all scans) sorted alphabetically: even index = dev, odd = held-out (as eval.mf3d_geom_select).
Match = top (first) item's name tokens meet the category or food-type tokens; 'any' = any item does; empty = no item.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from eval.mf3d_e2e_report import toks


def cat_of(key: str) -> str:
    return re.sub(r"\(bowl\)", "", key.split("__")[0]).strip().lower()


def load(d: Path) -> dict[str, dict[tuple, list[str]]]:
    """{config: {(variant, key): names}} for every <d>/<config>/names/<variant>/<key>.json (d itself may be one config)."""
    roots = {p.parent.name: p for p in d.glob("*/names")} or {d.name: d / "names"}
    return {c: {(f.parent.name, json.loads(f.read_text())["key"]): json.loads(f.read_text()).get("names", []) for f in r.glob("*/*.json")}
            for c, r in roots.items()}


def score(names: dict, cats: list[str]):
    dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    res = {}
    for (variant, key), nm in names.items():
        ct = toks(cat_of(key)) | toks(key.split("__")[1])
        top = bool(nm and toks(nm[0]) & ct)
        anyok = bool(nm and set().union(*[toks(n) for n in nm]) & ct)
        res[(variant, key)] = dict(half="dev" if cat_of(key) in dev else "test", top=top, any=anyok, empty=not nm, n=len(nm))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", type=Path); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    cfgs = {}
    for d in a.dirs:
        for k, v in load(d).items():
            cfgs[f"{d.name}/{k}"] = v
    cats = sorted({cat_of(k) for v in cfgs.values() for _, k in v})
    md = ["| config | variant | half | n | top match | any match | empty | items/scan |", "|---|---|---|---|---|---|---|---|"]
    for name, v in cfgs.items():
        r = score(v, cats)
        for variant in ("orbit", "top1"):
            for half in ("dev", "test", "all"):
                g = [x for (vv, _), x in r.items() if vv == variant and (half == "all" or x["half"] == half)]
                if g:
                    md.append(f"| {name} | {variant} | {half} | {len(g)} | {100 * np.mean([x['top'] for x in g]):.1f}% | "
                              f"{100 * np.mean([x['any'] for x in g]):.1f}% | {100 * np.mean([x['empty'] for x in g]):.1f}% | {np.mean([x['n'] for x in g]):.2f} |")
    a.out.write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
