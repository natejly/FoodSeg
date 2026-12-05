"""szp_meta: the metadata join of the size-policy rows (docs/SIZE_POLICY.md 0.2, 0.4): family, category, mesh, recipe, layout for every (set, scene, item_id), and the HOLD flag.

    python -m eval.szp_meta --items ITEMS.csv --out ITEMS_META.csv [--repo REPO] [--train-summary traincap_summary.json]

The collected rows (eval.szp_collect) carry no family: the scenes are read without a manifest.  Family / category / mesh come from the committed per-set summaries, read by (scene, item id):
  A (sealed)     results/confirm/sealed/META.json     items["scene:gid"], scenes[scene]
  C (validation) results/valcap/valcap_summary.json   scenes[scene]["items"] (list with "id"), the repeat captures of the same plates use the same rows
  B (train)      the traincap summary (--train-summary; results/traindev/capture/traincap_summary.json once committed, else $S/traincap/lists/traincap_summary.json)
  D (older dev)  results/lowring/dev/items.csv: family = the item's food name (the DEV convention of eval.frozen_score.dev_meta), recipe v1
`hold` = 1 for the items of the HOLD families of results/frozen2/hold_families.txt, in EVERY set (A4 (3)): the HOLD list is read with stripped names and must hold exactly 11 distinct family units,
all of them units of the sealed set; the family UNIT of a row is the same function for every set: the unit of the item's category (case, spaces and underscores ignored) in the sealed, validation
and train summaries (a category that two summaries put in different units is an error), so that the older plates' food names ("peach") land in the unit of the same food ("Peach").
A scored row without metadata is an error (the join never drops a row silently).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
COLS = ["family", "category", "mesh", "family_fresh", "mass_suspect", "recipe", "layout", "stratum"]
N_HOLD = 11                                                                                # docs/SIZE_POLICY.md 0.4: the 11 families with the smallest hash


def _items_of(summary: dict) -> dict:
    """{(scene, item_id): meta} of a capture summary (valcap / traincap / confirmcap format: scenes[scene]["items"] is a list of dicts with "id")."""
    out = {}
    for sc, s in summary["scenes"].items():
        for it in s.get("items", []):
            out[(sc, int(it["id"]))] = {"family": it.get("family"), "category": it.get("category"), "mesh": it.get("mesh"), "family_fresh": it.get("family_fresh"),
                                        "mass_suspect": it.get("mass_suspect"), "recipe": s.get("recipe"), "layout": s.get("layout"), "stratum": s.get("stratum")}
    return out


def load_meta(repo: Path = REPO, train_summary: Path | None = None) -> dict:
    """{set letter: {(scene, item_id): meta dict}}."""
    meta: dict = {"A": {}, "B": {}, "C": {}, "D": {}}
    m = json.loads((repo / "results/confirm/sealed/META.json").read_text())
    for key, it in m["items"].items():
        sc, gid = key.split(":")
        s = m["scenes"].get(sc, {})
        meta["A"][(sc, int(gid))] = {"family": it["family"], "category": it["category"], "mesh": it["mesh"], "family_fresh": it["family_fresh"], "mass_suspect": it["mass_suspect"],
                                    "recipe": s.get("recipe"), "layout": None, "stratum": None}
    meta["C"] = _items_of(json.loads((repo / "results/valcap/valcap_summary.json").read_text()))
    if train_summary is not None and Path(train_summary).exists():
        meta["B"] = _items_of(json.loads(Path(train_summary).read_text()))
    for r in csv.DictReader(open(repo / "results/lowring/dev/items.csv")):
        if r["arm"] == "T0" and r["rung"] == "B":
            meta["D"][(r["scene"], int(r["id"]))] = {"family": r["name"], "category": r["name"], "mesh": None, "family_fresh": None, "mass_suspect": None, "recipe": "v1", "layout": None, "stratum": None}
    return meta


def norm_name(name) -> str:
    """The key of a food / family name: case, spaces and underscores ignored ("Chicken_tender" and "chicken tender" are one key)."""
    return re.sub(r"[\s_]+", " ", str(name).strip().lower())


def hold_list(repo: Path = REPO, expect: int | None = N_HOLD) -> list[str]:
    """The HOLD family units of results/frozen2/hold_families.txt, read with stripped names (a trailing space or a CRLF would otherwise make a family silently not-HOLD): exactly `expect`
    distinct names (None = no count check)."""
    names = [ln.strip() for ln in (repo / "results/frozen2/hold_families.txt").read_text().splitlines() if ln.strip()]
    if len(set(names)) != len(names):
        raise ValueError(f"the HOLD list has duplicate names: {sorted(n for n in set(names) if names.count(n) > 1)}")
    if expect is not None and len(names) != expect:
        raise ValueError(f"the HOLD list must hold exactly {expect} distinct family units, it has {len(names)}")
    return names


def check_hold(hold: list[str], meta: dict, expect: int | None = N_HOLD) -> dict:
    """Every HOLD name must be a family unit of the sealed set (so that the FIT families of the sealed set are the others); returns the counts."""
    units = {v["family"] for v in meta["A"].values()}
    missing = sorted(set(hold) - units)
    if missing:
        raise ValueError(f"HOLD families that are not family units of the sealed set: {missing}")
    if expect is not None and len(set(hold)) != expect:
        raise ValueError(f"the HOLD list must hold exactly {expect} distinct family units, it has {len(set(hold))}")
    return {"sealed_units": len(units), "hold_units": len(set(hold)), "fit_units_sealed": len(units - set(hold))}


def unit_map(meta: dict) -> dict:
    """{norm_name(category or family): family unit} over the sealed, validation and train summaries (the same function for every set, A4 (3)); a key that two summaries put in different units
    is an error.  The older plates (set D) are not part of the map: their food names are looked up in it."""
    out: dict = {}
    for st in ("A", "C", "B"):
        for m in meta.get(st, {}).values():
            fam = m.get("family")
            if not fam:
                continue
            for name in (m.get("category"), fam):
                if not name:
                    continue
                k = norm_name(name)
                if out.setdefault(k, fam) != fam:
                    raise ValueError(f"family unit conflict for {name!r}: {out[k]!r} against {fam!r} (set {st})")
    return out


def join_meta(items: pd.DataFrame, meta: dict, hold: list[str], expect_hold: int | None = N_HOLD) -> pd.DataFrame:
    """Add family / category / mesh / ... and `hold` to the collected items by (set, scene, item_id).  Scored rows without metadata raise; unscored rows keep NaN.  `family` is the family UNIT
    (`unit_map`, the same for every set) and `hold` = 1 for the items of a HOLD unit in ANY set (A4 (3))."""
    check_hold(hold, meta, expect_hold)
    it = items.drop(columns=[c for c in COLS + ["hold"] if c in items.columns])            # the collector's empty family / category / mesh / recipe columns (no manifest was read) are replaced
    rows, missing = [], []
    for st, sc, iid, scored in zip(it["set"], it["scene"], it["item_id"].astype(int), it["scored"].astype(bool)):
        m = meta.get(st, {}).get((sc, iid))
        if m is None:
            if scored:
                missing.append(f"{st}:{sc}:{iid}")
            m = {c: None for c in COLS}
        rows.append(m)
    if missing:
        raise KeyError(f"{len(missing)} scored rows have no metadata, e.g. {missing[:5]}")
    add = pd.DataFrame(rows, index=it.index)[COLS]
    umap = unit_map(meta)
    unit = add["category"].map(lambda c: umap.get(norm_name(c)) if isinstance(c, str) else None)
    add["family"] = unit.where(unit.notna(), add["family"])                                  # a category outside the summaries keeps the set's own family
    out = pd.concat([it, add], axis=1)
    out["hold"] = out["family"].isin(set(hold)).astype(int)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--train-summary", type=Path, default=None)
    a = ap.parse_args(argv)
    items = pd.read_csv(a.items)
    out = join_meta(items, load_meta(a.repo, a.train_summary), hold_list(a.repo))
    out.to_csv(a.out, index=False)
    sc = out[out["scored"].astype(bool)]
    print(f"{len(out)} rows, {len(sc)} scored; hold items {int(sc['hold'].sum())} (by set {dict(sc.groupby('set')['hold'].sum().astype(int))}); families {sc['family'].nunique()}")


if __name__ == "__main__":
    main()
