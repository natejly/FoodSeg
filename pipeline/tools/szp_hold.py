#!/usr/bin/env python3
"""HOLD families of FROZEN-2 (docs/SIZE_POLICY.md section 0.4): a fixed, seeded choice of food families of the spent sealed set that no fit and no selection of FROZEN-2 may use.

    python3 pipeline/tools/szp_hold.py [--meta results/confirm/sealed/META.json] [--items results/confirm/main/rows_items.csv] [--out results/frozen2]

Rule (declared in the note before any dual-estimator row existed): take the food families of the sealed set (the `family` unit of the sealed metadata: merged categories such as
"Green_Bean+Green_beans" are ONE family), sort them by name, compute h(f) = sha256(f + "frozen2-hold-v1") for every family, and the N_HOLD = 11 families with the smallest h
(as a hexadecimal digest, which orders like the 256-bit number) are HOLD.  Ties (never seen) would go to the earlier name.  The family list is read from two published files that
must agree (the sealed META.json and the scored rows of the published run); nothing about any estimate is read.

Writes OUT/hold_families.txt (the 11 names, one per line, in hash order) and OUT/hold_derivation.tsv (every family: name, sha256, rank by hash, HOLD flag, items in the published rows).
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

SALT = "frozen2-hold-v1"
N_HOLD = 11
REPO = Path(__file__).resolve().parents[2]


def family_hash(name: str, salt: str = SALT) -> str:
    return hashlib.sha256((name + salt).encode("utf-8")).hexdigest()


def rank_families(families, salt: str = SALT) -> list[tuple[str, str]]:
    """[(family, digest)] sorted by digest (ties by name); the family list is de-duplicated and sorted by name first."""
    fams = sorted(set(families))
    return sorted(((f, family_hash(f, salt)) for f in fams), key=lambda t: (t[1], t[0]))


def hold_families(families, n: int = N_HOLD, salt: str = SALT) -> list[str]:
    """The n families with the smallest digest, in digest order."""
    ranked = rank_families(families, salt)
    if n > len(ranked):
        raise ValueError(f"asked for {n} HOLD families but only {len(ranked)} families exist")
    return [f for f, _ in ranked[:n]]


def sealed_families(meta_json: Path, items_csv: Path | None = None) -> tuple[list[str], Counter]:
    """(sorted family names of the sealed metadata, items per family in the published scored rows).  When items_csv is given the two family sets must be equal."""
    meta = json.loads(Path(meta_json).read_text())
    fams = sorted({v["family"] for v in meta["items"].values()})
    counts: Counter = Counter()
    if items_csv is not None:
        rows = [r for r in csv.DictReader(open(items_csv)) if r["arm"] == "GTM_T2"]
        counts = Counter(r["family"] for r in rows)
        if set(counts) != set(fams):
            raise AssertionError(f"family sets differ: META only {sorted(set(fams) - set(counts))}, published rows only {sorted(set(counts) - set(fams))}")
    return fams, counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--meta", type=Path, default=REPO / "results/confirm/sealed/META.json")
    ap.add_argument("--items", type=Path, default=REPO / "results/confirm/main/rows_items.csv")
    ap.add_argument("--out", type=Path, default=REPO / "results/frozen2")
    ap.add_argument("--check", action="store_true", help="do not write: verify that OUT/hold_families.txt equals the rule's output (exit 1 otherwise)")
    a = ap.parse_args(argv)
    fams, counts = sealed_families(a.meta, a.items)
    ranked = rank_families(fams)
    hold = [f for f, _ in ranked[:N_HOLD]]
    hold_txt = "".join(f + "\n" for f in hold)
    tsv = "family\tsha256\trank_by_hash\thold\titems_in_published_scored_rows\n" + "".join(
        f"{f}\t{h}\t{i + 1}\t{int(i < N_HOLD)}\t{counts.get(f, 0)}\n" for i, (f, h) in enumerate(ranked))
    if a.check:
        ok = (a.out / "hold_families.txt").read_text() == hold_txt and (a.out / "hold_derivation.tsv").read_text() == tsv
        print("hold list matches the rule" if ok else "HOLD LIST DIFFERS FROM THE RULE")
        return 0 if ok else 1
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "hold_families.txt").write_text(hold_txt)
    (a.out / "hold_derivation.tsv").write_text(tsv)
    print(f"{len(fams)} sealed families, {N_HOLD} HOLD, {sum(counts.get(f, 0) for f in hold)} of {sum(counts.values())} published scored items in HOLD families")
    for f in hold:
        print("HOLD", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
