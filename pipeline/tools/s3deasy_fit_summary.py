"""s3deasy_fit_summary: the gates of the CPU fits before anything is scored (docs/S3D_EASY.md 0.10): counts only, no volume is compared with any truth.

    python -m tools.s3deasy_fit_summary --fits DIR [--oext DIR] [--expect 368] [--out results/s3deasy/checks/fit_summary.json]

Per cell JSON of `eval.s3deasy_fit_run`: the cells found against the number expected (368 = 46 DEV scenes x 8 cell tags), cells with an error entry or in `_errors/`, cells whose leak guard was not on or recorded a violation (the receipts are audited
again with `eval.s3deasy_leak.audit_receipt`), views without a usable mesh (`error`), fusion errors, S_hid errors (`hid_error`, must be 0), the number of usable meshes per cell (items below 3 have no SAM 3D arm), arms without a volume and the S_hid
fallbacks with their reasons, the seconds per cell.  Exit code 0 iff the expected number of cells is there, there is no error and every receipt is clean.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from eval import s3deasy_leak as L


def summarise(fits: list[dict], oexts: list[dict], expect: int | None, n_error_files: int = 0) -> dict:
    c = Counter()
    out: dict = {"n_cells": len(fits), "n_oracle_cells": len(oexts), "expected": expect, "error_files": n_error_files}
    bad_receipts, no_arm, fallbacks, few = [], Counter(), Counter(), []
    meshes = Counter()
    secs = []
    for j in fits:
        tag = f"{j.get('celltag')}/{j.get('scene')}"
        aud = L.audit_receipt(j.get("leak"), j.get("masks", ""))
        if not aud["ok"]:
            bad_receipts.append([tag, aud.get("why")])
        pv = j.get("per_view") or {}
        c["views"] += len(pv)
        c["views_without_mesh"] += sum(1 for v in pv.values() if "error" in v)
        c["fuse_errors"] += sum(1 for v in pv.values() if "fuse_error" in v)
        c["hid_errors"] += sum(1 for v in pv.values() if "hid_error" in v)
        n = j.get("n_meshes")
        meshes[n] += 1
        if n is None or n < 3:
            few.append([tag, n])
        for arm, a in (j.get("arms") or {}).items():
            if a.get("volume_ml") is None:
                no_arm[arm] += 1
        h = (j.get("arms") or {}).get("S_hid") or {}
        if h.get("fallback"):
            fallbacks[h.get("why") or "?"] += 1
        if j.get("seconds_total") is not None:
            secs.append(float(j["seconds_total"]))
    out.update(views=c["views"], views_without_mesh=c["views_without_mesh"], fuse_errors=c["fuse_errors"], hid_errors=c["hid_errors"], meshes_per_cell={str(k): v for k, v in sorted(meshes.items(), key=lambda x: (x[0] is None, x[0]))},
               cells_below_3_meshes=few, arms_without_volume=dict(no_arm), s_hid_fallbacks=dict(fallbacks), leak_receipts_bad=bad_receipts, seconds_max=max(secs) if secs else None, seconds_mean=sum(secs) / len(secs) if secs else None)
    bad_o = [[f"{o.get('celltag')}/{o.get('scene')}", L.audit_receipt(o.get("leak"), "oracle").get("why")] for o in oexts if not L.audit_receipt(o.get("leak"), "oracle")["ok"]]
    out["oracle_receipts_bad"] = bad_o
    out["oracle_without_volume"] = [f"{o.get('celltag')}/{o.get('scene')}" for o in oexts if o.get("volume_ml") is None]
    out["oracle_register_resid_mm_max"] = max((o["register_resid_mm"] for o in oexts if o.get("register_resid_mm") is not None), default=None)
    out["ok"] = bool((expect is None or len(fits) == expect) and (expect is None or not oexts or len(oexts) == expect) and n_error_files == 0 and not bad_receipts and not bad_o and c["hid_errors"] == 0)
    return out


def load(d: Path | None) -> tuple[list[dict], int]:
    if d is None or not Path(d).exists():
        return [], 0
    js = [json.loads(p.read_text()) for p in sorted(Path(d).glob("*/*.json")) if not p.parent.name.startswith("_")]
    return js, len(list((Path(d) / "_errors").glob("*.json"))) if (Path(d) / "_errors").exists() else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fits", type=Path, required=True)
    ap.add_argument("--oext", type=Path, default=None)
    ap.add_argument("--expect", type=int, default=None)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    fits, nerr = load(a.fits)
    oexts, nerr_o = load(a.oext)
    res = summarise(fits, oexts, a.expect, nerr + nerr_o)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("cells_below_3_meshes", "leak_receipts_bad")}, default=float))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
