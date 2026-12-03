"""Download one Hugging Face repo into its own directory and verify every LFS file against the Hub's sha256 (docs/NAME_3D.md section 3).

    python -m eval.name3d_download --repo Qwen/Qwen3-VL-4B-Instruct --out DIR [--allow PATTERN ...]

Only weights as safetensors plus json / text / tokenizer / template files are fetched by default (no pickles, no python code, no gguf / onnx); pass --allow to add an
explicit pattern (e.g. a single Uni3D .pt file).  Writes DIR/MANIFEST.json = [{file, size, sha256, hub_sha256, ok}] and exits non-zero if any LFS hash differs.
Nothing downloaded is executed or imported here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_ALLOW = ["*.safetensors", "*.safetensors.index.json", "*.json", "*.txt", "*.model", "*.jinja", "tokenizer*", "merges.txt", "vocab.*", "README.md"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None) -> int:
    from huggingface_hub import HfApi, snapshot_download
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--allow", nargs="*", default=None, help="patterns that REPLACE the default allow list")
    a = ap.parse_args(argv)
    allow = a.allow if a.allow else DEFAULT_ALLOW
    a.out.mkdir(parents=True, exist_ok=True)
    info = HfApi().model_info(a.repo, files_metadata=True)
    print("repo", a.repo, "sha", info.sha, "license", getattr(info, "card_data", None) and info.card_data.get("license"), flush=True)
    snapshot_download(a.repo, local_dir=str(a.out), allow_patterns=allow, max_workers=4)
    import fnmatch
    man, bad = [], 0
    for s in info.siblings:
        if not any(fnmatch.fnmatch(s.rfilename, pat) for pat in allow):
            continue
        p = a.out / s.rfilename
        if not p.exists():
            man.append({"file": s.rfilename, "ok": False, "why": "missing"})
            bad += 1
            continue
        hub = s.lfs.sha256 if getattr(s, "lfs", None) else None
        loc = sha256(p) if hub else None
        ok = (loc == hub) if hub else (p.stat().st_size == s.size)
        bad += 0 if ok else 1
        man.append({"file": s.rfilename, "size": p.stat().st_size, "sha256": loc, "hub_sha256": hub, "ok": bool(ok)})
    (a.out / "MANIFEST.json").write_text(json.dumps({"repo": a.repo, "hub_sha": info.sha, "files": man}, indent=1))
    print("verified", len(man), "files,", bad, "bad", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
