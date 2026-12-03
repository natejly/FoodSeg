"""Nightgen scenes -> heatmap chain lists (resumable; rerun whenever the nightgen manifest has grown).

    python -m eval.heat_ng lists --manifest MANIFEST.jsonl --scans SCANS_ROOT --out OUTDIR [--dump-root D] [--field-root F]

Writes OUTDIR/{val,test,train,all}.txt (`ngen\\t<scan dir>`, accepted scenes only, last accepted attempt per scene; order val, test, train),
OUTDIR/todo_dump.txt (accepted scenes without a SAM 3 dump under D/ngen/<scene>.npz), OUTDIR/todo_field.txt (dump exists, no heat.json under F),
and OUTDIR/manifest.json ({"scenes": {scene: {"items": [{"name": ...}], "split": ..}}}, the format eval.heat_field reads).
Splits follow the scene id: s91xxxx train, s92xxxx val, s93xxxx held-out test (docs/NIGHTGEN.md).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

SPLIT = {"s91": "train", "s92": "val", "s93": "test", "s95": "train", "s96": "val", "s97": "test"}      # s95-s97 = recipe v2 (train / val / held-out)


def accepted(manifest: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for ln in manifest.read_text().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if r.get("status") == "accepted":
            out[r["scene"]] = r
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lists"])
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dump-root", type=Path)
    ap.add_argument("--field-root", type=Path)
    a = ap.parse_args(argv)
    acc = accepted(a.manifest)
    a.out.mkdir(parents=True, exist_ok=True)
    by = {"val": [], "test": [], "train": []}
    acc = {sc: r for sc, r in acc.items() if sc[:3] in SPLIT}          # other scene-id ranges in the manifest (not train / val / held-out) are not ours
    for sc in sorted(acc):
        by[SPLIT[sc[:3]]].append(sc)
    line = lambda sc: f"ngen\t{a.scans / sc}"       # noqa: E731
    for k, v in by.items():
        (a.out / f"{k}.txt").write_text("".join(line(s) + "\n" for s in v))
    order = by["val"] + by["test"] + by["train"]
    (a.out / "all.txt").write_text("".join(line(s) + "\n" for s in order))
    if a.dump_root is not None:
        todo = [s for s in order if not (a.dump_root / "ngen" / f"{s}.npz").exists()]
        (a.out / "todo_dump.txt").write_text("".join(line(s) + "\n" for s in todo))
        if a.field_root is not None:
            tf = [s for s in order if (a.dump_root / "ngen" / f"{s}.npz").exists() and not (a.field_root / f"{s}.heat.json").exists()]
            (a.out / "todo_field.txt").write_text("".join(line(s) + "\n" for s in tf))
    man = {"scenes": {sc: {"split": SPLIT[sc[:3]], "stratum": r.get("stratum"), "kind": (r.get("container") or {}).get("kind"), "n_items": r.get("n_items"), "recipe": r.get("recipe") or "v1",
                           "items": [{"name": it["name"]} for it in r["items"]]} for sc, r in acc.items()}}
    (a.out / "manifest.json").write_text(json.dumps(man))
    print({k: len(v) for k, v in by.items()})


if __name__ == "__main__":
    main()
