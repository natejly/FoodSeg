"""s3e_test_fit_gates: the gates of the TEST fits before the rows are built (docs/S3D_EASY.md A3.w, A4.w 6): counts only, no volume is printed or compared with any truth.

    python -m tools.s3e_test_fit_gates --fits DIR --freeze results/s3deasy/frozen_s3d.json [--expect 112] --out results/s3deasy/checks/test_fit_summary.json

The gates of the DEV fits (`tools.s3deasy_fit_summary.summarise`: cells found, error files, leak receipts audited again, meshes per cell, cells below 3 meshes, arms without a volume, S_hid fallbacks) and, for the TEST mode:
every cell JSON is a TEST cell of this freeze (split TEST, `freeze_sha256` = the freeze file's, rung B), holds only the arms the freeze needs (no S_raw, no S_ext, no per-view raw / extent_matched / aligned), and its `usable` flags
add up to `n_meshes`.  S_hid errors (`hid_error`: the vendored ICP fails on an empty above-table set of a thin item, as in three DEV scenes) are COUNTED and listed by scene, they do not fail the gate and nothing is re-run or
repaired.  Exit code 0 iff the expected number of cells is there, there is no error file, every receipt is clean and every TEST-mode condition holds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from tools import s3deasy_fit_summary as FS

FORBIDDEN_ARMS = ("S_raw", "S_ext")
FORBIDDEN_PER_VIEW = ("raw", "extent_matched", "aligned")
ALLOWED_ARMS = ("S_fuse", "f", "S_mid", "S_hid")


def summarise_test(fits: list[dict], freeze_sha: str, expect: int | None, n_error_files: int = 0) -> dict:
    base = FS.summarise(fits, [], expect, n_error_files)
    out = {k: v for k, v in base.items() if k not in ("oracle_receipts_bad", "oracle_without_volume", "oracle_register_resid_mm_max", "n_oracle_cells")}
    hid_scene, hid_msgs, forbidden, not_test, bad_hash, usable_bad, extra_arms = Counter(), Counter(), [], [], [], [], []
    by_cell_hid = []
    for j in fits:
        tag = f"{j.get('celltag')}/{j.get('scene')}"
        pv = j.get("per_view") or {}
        n_hid = sum(1 for v in pv.values() if "hid_error" in v)
        if n_hid:
            hid_scene[j["scene"]] += n_hid
            by_cell_hid.append([tag, n_hid])
            for v in pv.values():
                if "hid_error" in v:
                    hid_msgs[str(v["hid_error"])[:60]] += 1
        bad = [a for a in FORBIDDEN_ARMS if a in (j.get("arms") or {})] + sorted({p for v in pv.values() for p in FORBIDDEN_PER_VIEW if p in v})
        if bad:
            forbidden.append([tag, bad])
        extra = sorted(set(j.get("arms") or {}) - set(ALLOWED_ARMS))
        if extra:
            extra_arms.append([tag, extra])
        if j.get("split") != "TEST" or j.get("rung") != "B":
            not_test.append(tag)
        if j.get("freeze_sha256") != freeze_sha:
            bad_hash.append(tag)
        if sum(1 for v in pv.values() if v.get("usable")) != j.get("n_meshes"):
            usable_bad.append(tag)
    out.update(hid_errors_by_scene=dict(sorted(hid_scene.items())), hid_error_cells=by_cell_hid, hid_error_messages=dict(hid_msgs), forbidden_outputs=forbidden, arms_outside_the_freeze=extra_arms, not_test_cells=not_test,
               wrong_freeze_hash=bad_hash, usable_flags_inconsistent=usable_bad, freeze_sha256=freeze_sha)
    out["ok"] = bool((expect is None or len(fits) == expect) and n_error_files == 0 and not base["leak_receipts_bad"] and not forbidden and not extra_arms and not not_test and not bad_hash and not usable_bad)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fits", type=Path, required=True)
    ap.add_argument("--freeze", type=Path, default=Path("results/s3deasy/frozen_s3d.json"))
    ap.add_argument("--expect", type=int, default=112)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    fits, nerr = FS.load(a.fits)
    res = summarise_test(fits, hashlib.sha256(a.freeze.read_bytes()).hexdigest(), a.expect, nerr)
    files = {str(p.relative_to(a.fits)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(a.fits).glob("*/*.json")) if not p.parent.name.startswith("_")}
    res["files_sha256"] = files                                                                                    # the fit JSONs (volumes: kept outside git) are traced to the rows by these hashes
    res["manifest_sha256"] = hashlib.sha256("\n".join(f"{k} {v}" for k, v in files.items()).encode()).hexdigest()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("cells_below_3_meshes", "leak_receipts_bad", "hid_error_cells", "files_sha256")}, default=float))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
