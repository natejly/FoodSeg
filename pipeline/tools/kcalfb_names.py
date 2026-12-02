"""Calorie-fallback diagnosis (results/kcal_fallback/README.md): which food names does the nutrition table price at the shipped matching level?

  collect  --out names.json     distinct names (and item counts) of the synthetic plated sets + the Nutrition5k ingredient vocabulary
  coverage --names names.json --data DIR [--level L1b] --out cov.json
                                local_per100g(name) per distinct name with DIR as the data dir (DIR/nutrition_local.csv, DIR/fndds/): matched or None, fraction of names / items
Cluster-only (needs the scan dirs and the FNDDS csv); no network, CPU only.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
S = Path("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36")


def scene_names(scan: Path) -> list[str]:
    try:
        return [i["name"] for i in json.loads((scan / "gt.json").read_text())["items"]]
    except (OSError, ValueError, KeyError):
        return []


def collect(out: Path) -> None:
    sets: dict[str, list[Path]] = {"heldout": sorted((S / "synthv7/heldout/scans").glob("s*"))}
    for tag, lst in (("dev", P / "sam3_lora/splits/dev.txt"), ("pool", S / "stack/pool.txt")):
        sets[tag] = [Path(ln.split("\t")[-1].strip()) for ln in lst.read_text().splitlines() if ln.strip()]
    res: dict = {"synthetic": {}, "n5k": {}}
    seen: set[Path] = set()
    for tag, scans in sets.items():
        c = Counter()
        for sc in scans:
            c.update(scene_names(sc))
        res["synthetic"][tag] = {"n_scenes": len(scans), "n_scenes_with_gt": sum(1 for sc in scans if (sc / "gt.json").exists()), "names": dict(c)}
        seen.update(scans)
    allc = Counter()
    for sc in sorted(seen):
        allc.update(scene_names(sc))
    res["synthetic"]["all"] = {"n_scenes": len(seen), "names": dict(allc)}
    md = P / "datasets/Nutrition5k/metadata"
    vocab = {}
    with open(md / "ingredients_metadata.csv") as f:
        for r in csv.DictReader(f):
            vocab[r["ingr"].strip()] = {"kcal_per_100g": float(r["cal/g"]) * 100}
    occ, grams = Counter(), Counter()
    for fn in ("dish_metadata_cafe1.csv", "dish_metadata_cafe2.csv"):
        for row in csv.reader(open(md / fn)):
            for k in range(6, len(row) - 6, 7):
                occ[row[k + 1].strip()] += 1
                grams[row[k + 1].strip()] += float(row[k + 2])
    res["n5k"] = {"vocab": vocab, "occurrences": dict(occ), "total_grams": dict(grams)}
    out.write_text(json.dumps(res, indent=1))
    print({t: (d["n_scenes"], len(d["names"])) for t, d in res["synthetic"].items()}, "n5k vocab", len(vocab), "n5k used", len(occ))


def coverage(names_json: Path, data: Path, level: str, out: Path) -> None:
    from foodscan import matching, nutrition as N
    matching.set_level(level)
    d = json.loads(names_json.read_text())
    sets = {**{f"synthetic:{t}": v["names"] for t, v in d["synthetic"].items()}, "n5k_vocab": {n: d["n5k"]["occurrences"].get(n, 0) or 1 for n in d["n5k"]["vocab"]},
            "n5k_used": d["n5k"]["occurrences"]}
    cache: dict = {}

    def match(n):
        if n not in cache:
            p = N.local_per100g(n, data) if n != "food" else None
            cache[n] = None if p is None else {"kcal": round(p["kcal"], 1), "matched": p["matched"], "source": p["source"][:60]}
        return cache[n]
    res = {"level": level, "data": str(data), "sets": {}}
    for tag, names in sets.items():
        un = {n: c for n, c in names.items() if match(n) is None}
        res["sets"][tag] = {"n_names": len(names), "n_unmatched_names": len(un), "frac_names_none": len(un) / max(len(names), 1),
                            "n_items": sum(names.values()), "n_unmatched_items": sum(un.values()), "frac_items_none": sum(un.values()) / max(sum(names.values()), 1),
                            "unmatched": dict(sorted(un.items(), key=lambda kv: -kv[1]))}
    res["probe"] = {n: match(n) for n in ("orzo", "farro", "chana masala", "watercress", "spaghetti", "pasta", "couscous")}
    out.write_text(json.dumps(res, indent=1))
    for tag, r in res["sets"].items():
        print(f"{tag:22s} names {r['n_unmatched_names']}/{r['n_names']} = {r['frac_names_none']:.3f}   items {r['n_unmatched_items']}/{r['n_items']} = {r['frac_items_none']:.3f}")
    print("probe", json.dumps(res["probe"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("collect", "coverage"))
    ap.add_argument("--names", type=Path)
    ap.add_argument("--data", type=Path)
    ap.add_argument("--level", default="L1b")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    collect(a.out) if a.cmd == "collect" else coverage(a.names, a.data, a.level, a.out)
