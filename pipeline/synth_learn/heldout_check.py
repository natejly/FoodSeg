"""Leakage / provenance check of the FRESH held-out scene set (exit 1 on any violation; the cluster chain aborts on it).

    python -m synth_learn.heldout_check ROOT [ROOT ...] [--seed 3 --min-index 3000]

ROOT holds {test,novel}/scans/<sid>/gt.json (the fresh root) or is such a fold dir.  Fails if
  * the pools are not pairwise disjoint (assets.assert_disjoint),
  * any food asset_id of a scene is in the TRAIN / VAL pool, in no known pool, or (dir `test`) not in the TEST pool, (dir `novel`) not in the NOVEL pool,
  * provenance.seed != seed or provenance.scene_index < min_index (the fresh range), or the scene id disagrees with the index.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from synth_learn.assets import NOVEL_POOL_ASSETS, TEST_POOL_ASSETS, TRAIN_ASSETS, VAL_ASSETS, assert_disjoint


def check_root(root: Path, kind: str | None, seed: int, min_index: int) -> tuple[int, int, list[str]]:
    allowed = {"test": TEST_POOL_ASSETS, "novel": NOVEL_POOL_ASSETS, None: TEST_POOL_ASSETS | NOVEL_POOL_ASSETS}[kind]
    bad, ns, ni = [], 0, 0
    for f in sorted(root.glob("scans/*/gt.json")):
        if f.parent.name.endswith(".tmp"):
            continue
        g = json.loads(f.read_text())
        ns += 1
        pv = g.get("provenance", {})
        if pv.get("seed") != seed or int(pv.get("scene_index", -1)) < min_index or f.parent.name != f"s{int(pv.get('scene_index', -1)):06d}":
            bad.append(f"{f.parent.name}: provenance seed={pv.get('seed')} index={pv.get('scene_index')}")
        for it in g["items"]:
            ni += 1
            a = it.get("asset_id")
            if a is None or a in allowed:
                continue
            why = ("TRAIN pool" if a in TRAIN_ASSETS else "VAL pool" if a in VAL_ASSETS
                   else "other held-out pool" if a in TEST_POOL_ASSETS | NOVEL_POOL_ASSETS else "unknown")
            bad.append(f"{f.parent.name}: {a} ({why})")
    return ns, ni, bad


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--min-index", type=int, default=3000)
    a = ap.parse_args(argv)
    assert_disjoint()
    fail = False
    for r in a.roots:
        folds = [(r, r.name if r.name in ("test", "novel") else None)] if (r / "scans").exists() else [(r / k, k) for k in ("test", "novel") if (r / k / "scans").exists()]
        for root, kind in folds:
            ns, ni, bad = check_root(root, kind, a.seed, a.min_index)
            print(f"{root}: kind={kind} scenes={ns} items={ni} violations={len(bad)}")
            for b in bad[:20]:
                print("  VIOLATION", b)
            fail |= bool(bad)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
