"""poolwide step 1b: closedness / volume census of EVERY object in 3D_Mesh.tar.gz (637 objects, 108 categories), from the staged .obj files.

    python -m eval.poolwide_census --geom S/poolwide/repair/geom --out S/poolwide/repair/census.jsonl --work S/poolwide/repair/work --workers 16

The earlier selection (mf3dplate_select_extract) only looked at the 299 objects that have an e2e orbit gt.json; the archive and the
sheet hold 637. One JSON line per object: raw extent, faces, welded closedness, volume, boundary edges, a guess of the up axis from where the
boundary lies, and (with --work) a welded working mesh (<=300k faces) as float32 npz for the repair study.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from . import poolwide_repair as R


def read_obj(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    vs, fs = [], []
    with open(path, "rb") as f:
        for line in f:
            if line[:2] == b"v ":
                p = line.split()
                vs.append((float(p[1]), float(p[2]), float(p[3])))
            elif line[:2] == b"f ":
                idx = [int(t.split(b"/")[0]) for t in line.split()[1:]]
                for k in range(1, len(idx) - 1):
                    fs.append((idx[0], idx[k], idx[k + 1]))
    V = np.asarray(vs, np.float64)
    F = np.asarray(fs, np.int64)
    F = np.where(F > 0, F - 1, len(V) + F)
    return V, F


def up_guess(V: np.ndarray, F: np.ndarray) -> dict:
    """Where does the open boundary lie? fraction of boundary-edge vertices in the lowest / highest 25 % of each axis."""
    be = R.boundary_directed_edges(F)
    if len(be) == 0:
        return {}
    bv = np.unique(be)
    out = {}
    for k, ax in enumerate("xyz"):
        z = V[:, k]
        span = z.max() - z.min() + 1e-12
        t = (V[bv, k] - z.min()) / span
        out[ax] = {"lo": float((t < 0.25).mean()), "hi": float((t > 0.75).mean())}
    return out


def census_one(args) -> dict:
    path, work = args
    p = Path(path)
    cat = p.parent.name
    obj = p.name.split("__")[0]
    t0 = time.time()
    rec = {"category": cat, "inst": obj, "file": str(p), "bytes": p.stat().st_size}
    try:
        V0, F0 = read_obj(p)
        rec.update(n_verts_raw=int(len(V0)), n_faces_raw=int(len(F0)), extent_raw=(V0.max(0) - V0.min(0)).tolist())
        V, F = R.weld(V0, F0)
        st = R.edge_stats(F)
        lab = R.components(F, len(V))
        rec.update(n_verts=int(len(V)), n_faces=int(len(F)), edge_stats=st, closed_weld=bool(st["closed"]), n_components=int(lab.max() + 1))
        o = R.bottom_origin(V, 2)
        rec["volume_div_bottomz_ml"] = R.divergence_volume(V, F, o) * 1e6
        if st["closed"]:
            rec["volume_closed_ml"] = abs(R.divergence_volume(V, F)) * 1e6
        rec["up_guess"] = up_guess(V, F)
        try:
            rec["hull_ml"] = R.hull_ml(V)
        except Exception:
            rec["hull_ml"] = None
        if work:
            Vw, Fw = R.decimate(V, F, 300000)
            rec["work_faces"] = int(len(Fw))
            out = Path(work) / f"{cat}__{obj}.npz"
            out.parent.mkdir(parents=True, exist_ok=True)
            np.savez(out, V=Vw.astype(np.float32), F=Fw.astype(np.int32))
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)[:300]
    rec["seconds"] = time.time() - t0
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--geom", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", default=None)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    files = sorted(Path(a.geom).glob("*/*.obj"), key=lambda p: -p.stat().st_size)
    done = set()
    if Path(a.out).exists():
        done = {json.loads(l)["file"] for l in open(a.out) if l.strip()}
    todo = [(str(f), a.work) for f in files if str(f) not in done]
    print(f"{len(files)} files, {len(todo)} to do", flush=True)
    with Pool(a.workers) as pool, open(a.out, "a") as fo:
        for i, r in enumerate(pool.imap_unordered(census_one, todo)):
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            if i % 20 == 0:
                print(i, r["category"], r["inst"], round(r["seconds"], 1), r.get("error"), flush=True)


if __name__ == "__main__":
    main()
