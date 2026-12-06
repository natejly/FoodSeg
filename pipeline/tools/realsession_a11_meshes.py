"""realsession_a11_meshes: sizes of the SAM 3D mesh files of the A11 chain and the test of a lossless geometry-only copy (stage 2 of amendment A11, track MAIN/realsession A11).

The meshes are the files `<view stem>__pm.npz` that `pipeline/eval/splat_s3d/run_sam3d.py` writes (arrays verts, faces, quat, trans, scale, sec) and that the chain's `Frame.sam` reads
(`verts` as float32, `faces`, `quat`, `trans`, `scale`, `sec`).  This tool measures; it changes nothing of the chain (a proposal for the planner, not a change).

  sizes   python -m tools.realsession_a11_meshes sizes --dir MESHES --out OUTDIR [--copies DIR_FOR_THE_COPIES] [--codec-files N]
            per file: the bytes on disk, the arrays with their raw and stored sizes, the geometry-only copy (the arrays verts, faces, quat, trans, scale, sec written again by np.savez_compressed,
            checked equal in dtype, shape and every value) and its size; on the first N files also the sizes of other lossless codecs (every one decoded and checked equal)
            -> OUTDIR/mesh_sizes.csv, mesh_codecs.csv, mesh_sizes.json
  compare python -m tools.realsession_a11_meshes compare --a DIR1 --b DIR2 --out FILE.csv
            the numbers of two result folders written by the same stage (e.g. sam/*.json of a run on the full files and of a run on the copies), every value of every file: equal or not
Nothing is selected from the output; no mesh, texture or render is written anywhere but the folder the caller names for the copies (licence-restricted material: never commit it).
"""
from __future__ import annotations

import argparse
import bz2
import csv
import json
import lzma
import sys
import time
import zipfile
import zlib
from pathlib import Path

import numpy as np

ARRAYS = ("verts", "faces", "quat", "trans", "scale", "sec")      # what the chain's loader reads


def load_arrays(path: Path) -> dict:
    with np.load(path) as z:
        return {k: np.array(z[k]) for k in z.files}


def stored_sizes(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        return {i.filename.removesuffix(".npy"): (i.file_size, i.compress_size, i.compress_type) for i in z.infolist()}


def same_arrays(a: dict, b: dict) -> bool:
    return set(a) == set(b) and all(a[k].dtype == b[k].dtype and a[k].shape == b[k].shape and np.array_equal(a[k], b[k]) for k in a)


def geometry_copy(src: Path, dst: Path) -> dict:
    """The arrays the chain reads, written again (np.savez_compressed) under the same name; read back and checked equal to the source's in dtype, shape and value."""
    a = load_arrays(src)
    missing = [k for k in ARRAYS if k not in a]
    if missing:
        raise ValueError(f"{src.name}: no array {missing}")
    extra = sorted(set(a) - set(ARRAYS))
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **{k: a[k] for k in ARRAYS})
    b = load_arrays(dst)
    if not same_arrays({k: a[k] for k in ARRAYS}, b):
        raise AssertionError(f"{dst.name}: the copy differs from the source")
    return {"extra_arrays_dropped": extra, "bytes": dst.stat().st_size}


# ------------------------------------------------------------------------------------------------------------------------------ other lossless codecs (a proposal's numbers, not used by the chain)
def _shuffle(b: bytes, width: int) -> bytes:
    a = np.frombuffer(b, np.uint8).reshape(-1, width)
    return a.T.tobytes()


def _unshuffle(b: bytes, width: int) -> bytes:
    a = np.frombuffer(b, np.uint8).reshape(width, -1)
    return a.T.tobytes()


def _enc_plain(arrs: dict, comp) -> bytes:
    return b"".join(comp(np.ascontiguousarray(arrs[k]).tobytes()) for k in ("verts", "faces"))


def codec_sizes(a: dict) -> dict:
    """Bytes of verts + faces (+ the four small arrays, stored raw) under several lossless codecs; each is decoded and compared with the source before its size is reported."""
    small = sum(a[k].nbytes for k in ("quat", "trans", "scale", "sec"))
    v, f = np.ascontiguousarray(a["verts"]), np.ascontiguousarray(a["faces"])
    out = {}
    t = time.time()
    s = len(zlib.compress(v.tobytes(), 6)) + len(zlib.compress(f.tobytes(), 6))
    assert zlib.decompress(zlib.compress(v.tobytes(), 6)) == v.tobytes()
    out["zlib6 (the npz's own)"] = (s + small, time.time() - t)
    for name, comp, dec in (("zlib9", lambda b: zlib.compress(b, 9), zlib.decompress), ("bz2-9", lambda b: bz2.compress(b, 9), bz2.decompress),
                            ("xz-6", lambda b: lzma.compress(b, preset=6), lzma.decompress)):
        t = time.time()
        cv, cf = comp(v.tobytes()), comp(f.tobytes())
        assert dec(cv) == v.tobytes() and dec(cf) == f.tobytes()
        out[name] = (len(cv) + len(cf) + small, time.time() - t)
    # byte planes of the float32 vertices, delta of the face indices (as a flat int32 stream, wraparound arithmetic) then byte planes, then xz-6
    t = time.time()
    cv = lzma.compress(_shuffle(v.tobytes(), 4), preset=6)
    flat = f.reshape(-1).astype(np.int64)
    d = np.diff(flat, prepend=0).astype(np.int32)
    cf = lzma.compress(_shuffle(d.tobytes(), 4), preset=6)
    v2 = np.frombuffer(_unshuffle(lzma.decompress(cv), 4), v.dtype).reshape(v.shape)
    d2 = np.frombuffer(_unshuffle(lzma.decompress(cf), 4), np.int32).astype(np.int64)
    f2 = np.cumsum(d2).astype(f.dtype).reshape(f.shape)
    assert np.array_equal(v2, v) and np.array_equal(f2, f) and v2.dtype == v.dtype and f2.dtype == f.dtype
    out["byte planes (verts) + delta and byte planes (faces) + xz-6"] = (len(cv) + len(cf) + small, time.time() - t)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ sizes
def cmd_sizes(a) -> int:
    files = sorted(Path(a.dir).glob("*__pm.npz"))
    if not files:
        print(f"no *__pm.npz in {a.dir}", file=sys.stderr)
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    rows, crow = [], []
    for i, p in enumerate(files):
        st = stored_sizes(p)
        arrs = load_arrays(p)
        r = {"file": p.name, "bytes_on_disk": p.stat().st_size, "verts_n": int(arrs["verts"].shape[0]), "faces_n": int(arrs["faces"].shape[0]),
             "verts_raw_bytes": st["verts"][0], "verts_stored_bytes": st["verts"][1], "faces_raw_bytes": st["faces"][0], "faces_stored_bytes": st["faces"][1],
             "other_arrays_stored_bytes": sum(v[1] for k, v in st.items() if k not in ("verts", "faces")), "extra_arrays": ";".join(sorted(set(arrs) - set(ARRAYS)))}
        dst = (Path(a.copies) / p.name) if a.copies else Path(a.out) / "_tmp_copy.npz"
        c = geometry_copy(p, dst)
        r["geometry_copy_bytes"] = c["bytes"]
        r["saving_bytes"] = r["bytes_on_disk"] - c["bytes"]
        r["saving_pct"] = 100.0 * r["saving_bytes"] / r["bytes_on_disk"]
        if not a.copies:
            dst.unlink()
        rows.append(r)
        if i < a.codec_files:
            for name, (nb, secs) in codec_sizes(arrs).items():
                crow.append({"file": p.name, "codec": name, "bytes": nb, "saving_vs_file_pct": 100.0 * (r["bytes_on_disk"] - nb) / r["bytes_on_disk"], "seconds": secs})
    for path, rs in (("mesh_sizes.csv", rows), ("mesh_codecs.csv", crow)):
        if rs:
            with (a.out / path).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rs[0]))
                w.writeheader()
                w.writerows(rs)
    by = {}
    for r in crow:
        d = by.setdefault(r["codec"], {"n": 0, "bytes": 0, "file_bytes": 0})
        d["n"] += 1
        d["bytes"] += r["bytes"]
        d["file_bytes"] += next(x["bytes_on_disk"] for x in rows if x["file"] == r["file"])
    tot = sum(r["bytes_on_disk"] for r in rows)
    summ = {"n_files": len(rows), "total_bytes_on_disk": tot, "mean_bytes_on_disk": tot / len(rows), "min_bytes": min(r["bytes_on_disk"] for r in rows), "max_bytes": max(r["bytes_on_disk"] for r in rows),
            "total_geometry_copy_bytes": sum(r["geometry_copy_bytes"] for r in rows), "arrays_other_than_the_six": sorted({x for r in rows for x in r["extra_arrays"].split(";") if x}),
            "codecs_on_first_files": {k: {"n_files": d["n"], "bytes": d["bytes"], "file_bytes_of_the_same_files": d["file_bytes"], "saving_pct": 100.0 * (d["file_bytes"] - d["bytes"]) / d["file_bytes"]} for k, d in by.items()}}
    summ["saving_of_the_geometry_copy_pct"] = 100.0 * (tot - summ["total_geometry_copy_bytes"]) / tot
    (a.out / "mesh_sizes.json").write_text(json.dumps(summ, indent=1) + "\n")
    print(json.dumps({k: summ[k] for k in ("n_files", "mean_bytes_on_disk", "saving_of_the_geometry_copy_pct")}))
    return 0


# ------------------------------------------------------------------------------------------------------------------------------ compare two folders of result files
def _flat(x, prefix=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _flat(v, f"{prefix}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _flat(v, f"{prefix}[{i}]")
    else:
        yield prefix, x


def compare_trees(a_dir: Path, b_dir: Path, skip=("seconds", "finished", "audit", "wall_s", "cpu_s", "peak")) -> list[dict]:
    rows = []
    names = sorted({str(p.relative_to(a_dir)) for p in Path(a_dir).rglob("*.json")} | {str(p.relative_to(b_dir)) for p in Path(b_dir).rglob("*.json")})
    for n in names:
        fa, fb = Path(a_dir) / n, Path(b_dir) / n
        if not fa.exists() or not fb.exists():
            rows.append({"file": n, "key": "(file)", "a": fa.exists(), "b": fb.exists(), "equal": False, "abs_diff": None})
            continue
        da, db = dict(_flat(json.loads(fa.read_text()))), dict(_flat(json.loads(fb.read_text())))
        for k in sorted(set(da) | set(db)):
            if any(s in k for s in skip):
                continue
            va, vb = da.get(k, "(missing)"), db.get(k, "(missing)")
            both_num = isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool)
            rows.append({"file": n, "key": k, "a": va, "b": vb, "equal": va == vb, "abs_diff": abs(va - vb) if both_num else None})
    return rows


def cmd_compare(a) -> int:
    rows = compare_trees(a.a, a.b)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "key", "a", "b", "equal", "abs_diff"])
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if not r["equal"]]
    nnum = [r for r in rows if r["abs_diff"] is not None]
    print(json.dumps({"values_compared": len(rows), "numeric": len(nnum), "not_equal": len(bad), "largest_abs_diff": max((r["abs_diff"] for r in nnum), default=None)}))
    return 0 if rows and not bad else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sizes")
    s.add_argument("--dir", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--copies", type=Path, help="folder for the geometry-only copies (kept, for the run of the stage on them); default: written and removed")
    s.add_argument("--codec-files", type=int, default=0, help="the number of files on which the other lossless codecs are measured (xz is slow)")
    c = sub.add_parser("compare")
    c.add_argument("--a", type=Path, required=True)
    c.add_argument("--b", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    return cmd_sizes(a) if a.cmd == "sizes" else cmd_compare(a)


if __name__ == "__main__":
    sys.exit(main())
