"""v5 (held-out test) freeze marker (PREREG Amendment 5).

FREEZE.json = {"commit": "<full git sha frozen>", "adapter_sha256": "<sha256 of the frozen adapter file>"}.
Any v5 stage (dump, run, score) must present it: check_freeze raises unless the marker exists, names the commit about to run and, for the lora arm, the adapter's sha256.

    python -m eval.sam3_lora.freeze --marker FREEZE.json --commit SHA [--adapter adapter.pt]     # exit 0 = valid, used by scripts/bouchet/sam3_lora_eval.sbatch
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def file_sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def check_freeze(marker, commit: str, adapter_sha256: str | None) -> dict:
    if not marker or not Path(marker).is_file():
        raise ValueError(f"v5 needs a freeze marker (FREEZE.json); {marker!r} does not exist")
    m = json.loads(Path(marker).read_text())
    if not m.get("commit") or not m.get("adapter_sha256"):
        raise ValueError("freeze marker must hold 'commit' and 'adapter_sha256'")
    if m["commit"] != commit:
        raise ValueError(f"freeze marker commit {m['commit']} != code commit {commit}")
    if adapter_sha256 is not None and m["adapter_sha256"] != adapter_sha256:
        raise ValueError(f"freeze marker adapter_sha256 {m['adapter_sha256']} != adapter {adapter_sha256}")
    return m


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--adapter", type=Path, default=None)
    a = ap.parse_args(argv)
    check_freeze(a.marker, a.commit, file_sha256(a.adapter) if a.adapter else None)
    print("freeze marker valid")


if __name__ == "__main__":
    main()
