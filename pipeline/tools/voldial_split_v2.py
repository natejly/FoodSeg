"""voldial_split_v2: the category-level DEV / TEST split of EASY-single (docs/VOL_DIAL.md amendment A3, item 1).  Pure python.

    python -m tools.voldial_split_v2 make  --categories results/mf3d/easy_categories.tsv --objects results/mf3d/easy_objects.tsv --out results/voldial/easy_split_v2.tsv
    python -m tools.voldial_split_v2 check --categories results/mf3d/easy_categories.tsv --objects results/mf3d/easy_objects.tsv --file results/voldial/easy_split_v2.tsv

Rule (A3 item 1): sort the 33 EASY categories (rows of the categories table whose `final` is EASY, names as written there) by
sha256((category name + "easy-split-v2").encode("utf-8")).hexdigest(), ascending, no separator between name and salt (the convention of the
void object-level split `easy-split-v1` of tools.mf3_plan); the first 11 are TEST, the other 22 are DEV; every object follows its category.
Output columns: category, object, scene_id, split (rows ordered by scene id).

Only the columns `sid`, `object` and `category` of the objects table are read; no truth column (volume, mass, kcal) is touched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

SALT = "easy-split-v2"
N_TEST = 11
HEADER = ("category", "object", "scene_id", "split")


def category_key(name: str) -> str:
    return hashlib.sha256((name + SALT).encode("utf-8")).hexdigest()


def read_easy_categories(path) -> list[str]:
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return [r["category"] for r in rows if r["final"] == "EASY"]


def read_objects(path) -> list[dict]:
    """(sid, object, category) of every scene of the objects table: the only three columns read."""
    with open(path, newline="") as fh:
        return [{"sid": r["sid"], "object": r["object"], "category": r["category"]} for r in csv.DictReader(fh, delimiter="\t")]


def category_split(categories: list[str]) -> dict[str, str]:
    if len(set(categories)) != len(categories):
        raise ValueError("duplicate category names")
    if len(categories) <= N_TEST:
        raise ValueError(f"{len(categories)} categories: not enough for {N_TEST} TEST categories")
    order = sorted(categories, key=category_key)
    return {c: ("TEST" if i < N_TEST else "DEV") for i, c in enumerate(order)}


def split_rows(categories: list[str], objects: list[dict]) -> list[dict]:
    split = category_split(categories)
    unknown = sorted({o["category"] for o in objects} - set(split))
    if unknown:
        raise ValueError(f"objects of categories that are not EASY categories: {unknown}")
    ids = [o["sid"] for o in objects]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate scene ids")
    names = [o["object"] for o in objects]
    if len(set(names)) != len(names):
        raise ValueError("an object appears in two scenes")
    return [{"category": o["category"], "object": o["object"], "scene_id": o["sid"], "split": split[o["category"]]} for o in sorted(objects, key=lambda o: o["sid"])]


def to_text(rows: list[dict]) -> str:
    return "\n".join(["\t".join(HEADER)] + ["\t".join(r[h] for h in HEADER) for r in rows]) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("make", "check"))
    ap.add_argument("--categories", required=True)
    ap.add_argument("--objects", required=True)
    ap.add_argument("--out")
    ap.add_argument("--file")
    a = ap.parse_args(argv)
    rows = split_rows(read_easy_categories(a.categories), read_objects(a.objects))
    text = to_text(rows)
    n_dev = sum(r["split"] == "DEV" for r in rows)
    cats = {r["category"]: r["split"] for r in rows}
    summary = f"{len(rows)} objects, {len(cats)} categories ({sum(v == 'DEV' for v in cats.values())} DEV, {sum(v == 'TEST' for v in cats.values())} TEST), DEV objects {n_dev}, TEST objects {len(rows) - n_dev}"
    if a.cmd == "make":
        if not a.out:
            ap.error("make needs --out")
        Path(a.out).write_text(text)
        print(f"wrote {a.out}: {summary}")
        return 0
    if not a.file:
        ap.error("check needs --file")
    if Path(a.file).read_text() != text:
        print(f"MISMATCH: {a.file} differs from the file the rule derives ({summary})", file=sys.stderr)
        return 1
    print(f"OK: {a.file} equals the derived file ({summary})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
