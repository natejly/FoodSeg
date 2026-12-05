"""covgap_sim_prep: build the subset scan directories of E-sim (docs/COV_GAP.md 0.8.5) from the committed manifest.  Run as a CPU job on the cluster (never on the login node); numpy and json only.

    python -m eval.covgap_sim_prep --manifest subsets.tsv [--cells FILE ...] [--shard i/n] [--sub-root DIR]

For every manifest row (restricted to the subset directories the given cells files point at, when --cells is given): the source scan's frames.jsonl must have the recorded sha256, the kept frames re-derived here
(`eval.covgap_subset.subset` with the centre of the ground-truth item (docs/COV_GAP.md 0.8.11)) must equal the recorded list, then `eval.covgap_subset.make_subset_dir` writes the directory of links (idempotent; a directory that is not ours is
never touched).  Prints the counts; exit code 1 if any row failed (nothing is silently skipped).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from eval import covgap_subset as CS


def sealed_scene(scene: str) -> bool:
    """Scenes s996000 to s997999 (the sealed set of track MAIN/seal2) are never read or built (the rule of eval.voldial_common.FORBIDDEN_SCENE_RANGES; this tree does not carry that module)."""
    m = re.fullmatch(r"s(\d+)", str(scene))
    return m is not None and 996000 <= int(m.group(1)) <= 997999


def read_cells_dirs(paths) -> set[str]:
    out = set()
    for p in paths:
        for ln in Path(p).read_text().splitlines():
            if ln.strip() and not ln.startswith("#"):
                out.add(ln.split("\t")[2])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--cells", type=Path, nargs="*", default=[])
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--sub-root", default=None, help="every subset directory must lie below this directory (a guard: only a marked directory below it is ever rebuilt)")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.manifest), delimiter="\t"))
    if a.cells:
        want = read_cells_dirs(a.cells)
        rows = [r for r in rows if r["subset_dir"] in want]
        missing = want - {r["subset_dir"] for r in rows}
        if missing:
            print(f"ERROR {len(missing)} cells point at directories that are not in the manifest, e.g. {sorted(missing)[:3]}", flush=True)
            return 1
    bad = [r["subset_dir"] for r in rows if sealed_scene(r["scene"]) or sealed_scene(Path(r["src_dir"]).name) or (a.sub_root and not str(r["subset_dir"]).startswith(a.sub_root.rstrip("/") + "/"))]
    if bad:
        print(f"ERROR {len(bad)} rows are sealed scenes or lie outside --sub-root, e.g. {bad[:3]}", flush=True)
        return 1
    i0, n0 = (int(x) for x in a.shard.split("/"))
    rows = rows[i0::n0]
    built = skipped = 0
    errors = []
    cache: dict = {}
    for r in rows:
        try:
            src = Path(r["src_dir"])
            if r["src_dir"] not in cache:
                sha = CS.sha256_file(src / "frames.jsonl")
                if sha != r["src_frames_sha256"]:
                    raise RuntimeError(f"{src}/frames.jsonl has sha256 {sha[:12]}, the manifest recorded {r['src_frames_sha256'][:12]}")
                lines = CS.read_lines(src / "frames.jsonl")
                frames = [json.loads(x) for x in lines]
                cache[r["src_dir"]] = (lines, frames, CS.item_centre_from_gt(json.loads((src / "gt.json").read_text())))
            lines, frames, o = cache[r["src_dir"]]
            rec = CS.subset(frames, int(r["gap_deg"]), int(r["placement"]), CS.STEP_DEG["sim"], o)
            want_kept = [int(x) for x in r["kept"].split(",")] if r["kept"] else []
            if rec["kept"] != want_kept:
                raise RuntimeError(f"kept frames differ from the manifest: now {rec['kept']}, manifest {want_kept}")
            if CS.make_subset_dir(src, r["subset_dir"], rec, lines):
                built += 1
            else:
                skipped += 1
        except Exception as e:                                                              # noqa: BLE001
            errors.append(f"{r['subset_dir']}: {e!r}")
    print(f"covgap_sim_prep: {len(rows)} rows, built {built}, already there {skipped}, errors {len(errors)}", flush=True)
    for e in errors[:20]:
        print("ERROR", e, flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
