"""c2tv_rehearsal_seal: a REHEARSAL seal, of the schema of results/confirm/sealed/SEAL.json, for ONE existing development chain root, so that the sealed-mode replay (`eval.c2_threevol`) can be rehearsed on
development data when no seal of the second test exists.  It is NOT a seal of any test: it hashes the code tree it is run in (the deployed tree), the root's lists T0 and T2 and a META.json it writes, and names the
root's scenes; nothing else.  Run it on the cluster inside the deployed code dir (a Slurm job: python never runs on the login node):

    PYTHONPATH=$CODE:$CODE/pipeline python -m tools.c2tv_rehearsal_seal --root ROOT --name NAME --out SEALDIR [--commit SHA]

writes SEALDIR/SEAL2.json and SEALDIR/META.json (SEALDIR must not exist).  The code tree is `eval.frozen_config.ROOT`; its `files` are `defining_files(code, data_tree=True)`; the commit is --commit or CODE/COMMIT.
The tool refuses the second sealed set exactly as the development replay does (scene ids s996000 to s997999, the roots seal2 / confirm2cap).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from eval import frozen_config as C
from eval import plates_threevol as P


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build(root, name: str, out, commit: str | None = None) -> dict:
    root, out = Path(root), Path(out)
    P.guard_path(root, "chain root")
    P.guard_path(out, "output root")
    if out.exists():
        raise SystemExit(f"REFUSED: {out} exists: a seal is written once")
    raw = {c: (root / "lists" / f"{c}.txt").read_bytes() for c in ("T0", "T2")}
    sets: set[str] = set()
    ids: dict[str, list[str]] = {}
    for c, b in raw.items():
        ids[c] = []
        for ln in b.decode().splitlines():
            if ln.strip():
                sset, d = ln.split("\t")[:2]
                sets.add(sset)
                ids[c].append(Path(d.strip()).name)
        for s in ids[c]:
            P.guard_scene(s, f" (in {root}/lists/{c}.txt)")
    if set(ids["T0"]) != set(ids["T2"]) or len(set(ids["T2"])) != len(ids["T2"]) or not ids["T2"]:
        raise SystemExit("REFUSED: the T0 and T2 lists of the root must hold the same, non-empty, unrepeated scenes")
    scenes = sorted(ids["T2"])
    code = Path(C.ROOT)
    if commit is None:
        f = code / "COMMIT"
        commit = f.read_text().strip() if f.is_file() else "unknown"
    out.mkdir(parents=True)
    meta = {"rehearsal": True, "root": name, "note": "rehearsal seal of the sealed-mode replay on development data; not a seal of any test", "scene_ids": scenes}
    (out / "META.json").write_text(json.dumps(meta, sort_keys=True))
    seal = {"files": C.defining_files(code, data_tree=True), "lists": {name: {"n": len(scenes), "T0": sha(raw["T0"]), "T2": sha(raw["T2"])}}, "scene_ids": scenes,
            "scene_list_sha256": sha(("\n".join(scenes) + "\n").encode()), "meta_sha256": sha((out / "META.json").read_bytes()), "commit": commit, "n_scenes": len(scenes), "sset": sorted(sets)[0] if sets else "",
            "underpowered": True, "rehearsal": True, "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "command": "rehearsal seal for the replay only (pipeline/tools/c2tv_rehearsal_seal.py)"}
    (out / "SEAL2.json").write_text(json.dumps(seal, indent=1, sort_keys=True))
    return seal


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--commit", default=None)
    a = ap.parse_args(argv)
    try:
        s = build(a.root, a.name, a.out, a.commit)
    except P.ForbiddenScene as e:
        print(str(e), file=sys.stderr)
        return 2
    print(f"rehearsal seal written: {a.out}/SEAL2.json ({len(s['files'])} files hashed, {s['n_scenes']} scenes of root {a.name}, commit {s['commit']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
