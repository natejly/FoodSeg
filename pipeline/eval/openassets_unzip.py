"""Bounded extraction of an untrusted zip with Python's zipfile (used for the Foodkit archive, which `unzip` refuses
as "overlapped components").

    python -m eval.openassets_unzip ARCHIVE.zip DEST_DIR [--max-ratio 20] [--max-total-gb 12]

Checks first (reports, then proceeds only if sane): entries whose local headers coincide or overlap, per-entry and total
compression ratio, total declared size, names with absolute paths or '..'. Extraction streams each member with a hard cap
of its declared size (zipfile verifies CRC at the end), never runs anything, refuses a non-empty DEST_DIR.
"""
from __future__ import annotations

import argparse
import json
import os
import zipfile
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("dest")
    ap.add_argument("--max-ratio", type=float, default=20.0)
    ap.add_argument("--max-total-gb", type=float, default=12.0)
    ap.add_argument("--report", default=None)
    a = ap.parse_args()
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise SystemExit("dest not empty")
    z = zipfile.ZipFile(a.archive)
    infos = [i for i in z.infolist() if not i.is_dir()]
    tot_u, tot_c = sum(i.file_size for i in infos), sum(i.compress_size for i in infos)
    by_off: dict[int, list[str]] = {}
    for i in infos:
        by_off.setdefault(i.header_offset, []).append(i.filename)
    shared = {o: n for o, n in by_off.items() if len(n) > 1}
    spans = sorted((i.header_offset, i.header_offset + 30 + len(i.filename) + i.compress_size, i.filename) for i in infos)
    overlaps = [(spans[k][2], spans[k + 1][2]) for k in range(len(spans) - 1) if spans[k][1] > spans[k + 1][0]]
    worst = max((i.file_size / max(i.compress_size, 1), i.filename) for i in infos)
    bad_names = [i.filename for i in infos if i.filename.startswith("/") or ".." in Path(i.filename).parts]
    rep = {"entries": len(infos), "uncompressed_gb": round(tot_u / 1e9, 3), "compressed_gb": round(tot_c / 1e9, 3),
           "ratio_total": round(tot_u / max(tot_c, 1), 3), "worst_entry_ratio": [round(worst[0], 1), worst[1]],
           "shared_header_offsets": len(shared), "overlapping_spans": len(overlaps), "overlap_examples": overlaps[:5],
           "shared_examples": list(shared.values())[:3], "bad_names": bad_names[:5]}
    print(json.dumps(rep, indent=1))
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1))
    if bad_names or tot_u > a.max_total_gb * 1e9 or tot_u / max(tot_c, 1) > a.max_ratio or worst[0] > a.max_ratio * 50:
        raise SystemExit("refusing: failed sanity limits")
    n = 0
    for i in infos:
        out = dest / i.filename
        out.parent.mkdir(parents=True, exist_ok=True)
        got = 0
        with z.open(i) as src, open(out, "wb") as dst:
            while True:
                b = src.read(1 << 20)
                if not b:
                    break
                got += len(b)
                if got > i.file_size:
                    raise SystemExit(f"{i.filename}: more data than declared")
                dst.write(b)
        os.chmod(out, 0o644)
        n += 1
    print("extracted", n)


if __name__ == "__main__":
    main()
