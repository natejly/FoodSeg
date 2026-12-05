"""s3deasy_meshcheck: did SAM 3D produce a usable mesh for every view?  numpy only (it runs in the SAM 3D environment at the end of the smoke job).

    python s3deasy_meshcheck.py --views DIR --out DIR [--min-frac 0.95] [--json FILE]

For every view file DIR/<stem>.npz the runner's output OUT/<stem>__pm.npz must exist and hold finite vertices, at least 100 faces, finite positive pose scale and a nonzero signed volume (sum of the signed tetrahedra over
the faces; a SAM 3D mesh is closed but may carry inner shells, so this is a sanity number and NOT the volume of any arm).  Exit 0 iff at least `min-frac` of the views pass.  Nothing here reads a truth.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def signed_volume(v: np.ndarray, f: np.ndarray) -> float:
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def check_one(path: Path) -> dict:
    if not path.exists():
        return {"ok": False, "why": "no output"}
    try:
        z = np.load(path)
        v, f = z["verts"].astype(float), z["faces"].astype(np.int64)
        scale = float(np.mean(z["scale"]))
        vol = signed_volume(v, f)
        ok = bool(np.isfinite(v).all() and len(f) >= 100 and np.isfinite(scale) and scale > 0 and np.isfinite(vol) and abs(vol) > 0 and f.min() >= 0 and f.max() < len(v))
        return {"ok": ok, "n_verts": int(len(v)), "n_faces": int(len(f)), "scale": scale, "signed_volume_local": vol, "raw_ml_signed": abs(vol) * scale ** 3 * 1e6, "sec": float(z["sec"]) if "sec" in z.files else None}
    except Exception as e:                                                                  # noqa: BLE001
        return {"ok": False, "why": repr(e)[:200]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--min-frac", type=float, default=0.95)
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    stems = sorted(p.stem for p in a.views.glob("*.npz"))
    res = {s: check_one(a.out / f"{s}__pm.npz") for s in stems}
    n_ok = sum(1 for r in res.values() if r["ok"])
    frac = n_ok / max(len(stems), 1)
    summary = {"n_views": len(stems), "n_ok": n_ok, "frac_ok": frac, "min_frac": a.min_frac, "pass": bool(stems) and frac >= a.min_frac,
               "failed": sorted(s for s, r in res.items() if not r["ok"])[:50]}
    if a.json:
        a.json.write_text(json.dumps({"summary": summary, "views": res}, indent=1))
    print(json.dumps(summary))
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
