"""Candidate vocabularies of the closed-list arms (docs/CROP_NAMING.md).

    python -m eval.cropname_vocab --assets assets_mf3d.jsonl --out vocab.json

table   the reference table's OWN labels: density-table food names + synonyms (data/density/bulk_density.csv) and the first comma segment of each FNDDS description
        (foodscan.naming.fndds_vocab: drinks / infant foods / category words removed).  This is what a deployed closed-list namer may use.
oracle  the category names of the generator's whole MetaFood3D asset pool (the label space of the benchmark: NOT deployable, a ceiling that separates
        vocabulary from recognition).  Same lower-casing as the truth names.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def table_vocab() -> list[str]:
    from foodscan.naming import fndds_vocab
    names = set(fndds_vocab())
    for r in csv.DictReader(open(ROOT / "data/density/bulk_density.csv")):
        names.add(r["food"].strip().lower())
        names.update(s.strip().lower() for s in r["synonyms"].split(";") if s.strip())
    return sorted(n for n in names if n)


def oracle_vocab(assets: Path) -> list[str]:
    cats = {json.loads(ln)["name"].lower() for ln in assets.read_text().splitlines() if ln.strip()}
    return sorted(cats)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    v = {"table": table_vocab(), "oracle": oracle_vocab(a.assets)}
    a.out.write_text(json.dumps(v))
    print({k: len(x) for k, x in v.items()}, v["oracle"])


if __name__ == "__main__":
    main()
