"""poolwide step 3b: write a CLOSED copy of an open textured MetaFood3D OBJ: every original face is kept, the faces pymeshfix adds to close the holes are appended.

    python -m eval.poolwide_patch --src-root S/poolwide/rep/meshes --sel selection.json --dst-root S/poolwide/rep/closed --report report.jsonl [--workers 8]

Why not just keep the open mesh: render.py takes the GT volume from the rendered mesh (`world_volume_ml`) and batch.py rejects a scene whose simulated
volume differs from the spec volume, so the OBJ the generator loads has to be closed. Keeping the original faces (and their UVs / normals) keeps the
texture; new faces reuse the vt / vn of the nearest original vertex, so the patches carry the colour of their rim.
dst layout = src layout (3D_Mesh/<category>/<object>/<object>.obj); mtl and textures are symlinked.
Report line: closed (re-read, welded, every edge in two consistently oriented faces), volume_ml of the written file, meshfix volume, n new / removed faces.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

from . import poolwide_repair as R


def parse_obj(path) -> dict:
    v, vt, vn, faces, mats, header = [], [], [], [], [], []
    cur = 0
    matnames: list[str] = []
    with open(path, "r", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                v.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("vt "):
                p = line.split()
                vt.append((float(p[1]), float(p[2])))
            elif line.startswith("vn "):
                p = line.split()
                vn.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("f "):
                cs = []
                for t in line.split()[1:]:
                    q = t.split("/")
                    a = int(q[0])
                    b = int(q[1]) if len(q) > 1 and q[1] else 0
                    c = int(q[2]) if len(q) > 2 and q[2] else 0
                    cs.append((a, b, c))
                for k in range(1, len(cs) - 1):
                    faces.append((cs[0], cs[k], cs[k + 1]))
                    mats.append(cur)
            elif line.startswith("usemtl"):
                nm = line.split(None, 1)[1].strip()
                if nm not in matnames:
                    matnames.append(nm)
                cur = matnames.index(nm)
            elif line.startswith("mtllib"):
                header.append(line.strip())
    V = np.asarray(v, float)
    F = np.asarray(faces, np.int64).reshape(-1, 3, 3)
    n, nt, nn = len(V), len(vt), len(vn)
    for j, cnt in ((0, n), (1, nt), (2, nn)):          # relative (negative) indices -> absolute 1-based; 0 stays 'missing'
        x = F[:, :, j]
        F[:, :, j] = np.where(x < 0, cnt + x + 1, x)
    return {"V": V, "VT": np.asarray(vt, float).reshape(-1, 2), "VN": np.asarray(vn, float).reshape(-1, 3), "F": F - 0,
            "mat": np.asarray(mats, np.int64), "matnames": matnames, "header": header}


def close_mesh(V, F):
    """pymeshfix first; when its result is still not closed (it can leave a few tiny holes on large scans) a centroid fan per remaining boundary
    group, then trimesh's winding fix. info['how'] records which steps were needed."""
    Vm, Fm, info = R.meshfix(V, F)
    how = ["meshfix"]
    if not info["closed"]:
        Vm, Fm, info = R.fan_cap(Vm, Fm)
        how.append("fan_cap")
    if not info["closed"]:
        import trimesh
        t = trimesh.Trimesh(Vm, Fm, process=False)
        trimesh.repair.fix_normals(t)
        Vm, Fm = np.asarray(t.vertices), np.asarray(t.faces)
        info = R._info("fix_normals", Vm, Fm, 0.0)
        how.append("fix_normals")
    info["how"] = "+".join(how)
    return Vm, Fm, info


def _fkey(F: np.ndarray, B: int) -> np.ndarray:
    s = np.sort(F, axis=1)
    return (s[:, 0] * B + s[:, 1]) * B + s[:, 2]


def patch(src: Path, dst: Path, up: int = 2) -> dict:
    """Closed copy of src (an .obj) at dst; returns the report dict."""
    from scipy.spatial import cKDTree
    m = parse_obj(src)
    V, F = m["V"], m["F"]
    pos_idx = F[:, :, 0] - 1                                           # (nf, 3) original vertex ids
    q = np.round(V / R.UM).astype(np.int64)
    uq, first_v, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    Wpos = V[first_v]
    wf = inv[pos_idx]                                                  # welded face ids
    ok = (wf[:, 0] != wf[:, 1]) & (wf[:, 1] != wf[:, 2]) & (wf[:, 0] != wf[:, 2])
    B = len(Wpos) + 10
    keys = _fkey(wf, B)
    _, ui = np.unique(np.where(ok, keys, -1 - np.arange(len(keys))), return_index=True)   # first of each duplicate key
    keep0 = np.zeros(len(F), bool)
    keep0[ui] = True
    keep0 &= ok
    Wf = wf[keep0]
    used = np.unique(Wf)
    rm = -np.ones(len(Wpos), np.int64)
    rm[used] = np.arange(len(used))
    Vw, Fw = Wpos[used], rm[Wf]
    open_stats = R.edge_stats(Fw)
    Vm, Fm, info = close_mesh(Vw, Fw)
    # map meshfix vertices back to welded ones by position
    qw = {tuple(r): i for i, r in enumerate(np.round(Vw / R.UM).astype(np.int64))}
    qm = np.round(Vm / R.UM).astype(np.int64)
    mid = np.array([qw.get(tuple(r), -1) for r in qm])
    new_vertex = np.where(mid < 0)[0]
    allpos = np.vstack([Vw, Vm[new_vertex]])
    remap = mid.copy()
    remap[new_vertex] = len(Vw) + np.arange(len(new_vertex))
    Fm2 = remap[Fm]
    B2 = len(allpos) + 10
    kw, km = _fkey(Fw, B2), _fkey(Fm2, B2)
    in_m = np.isin(kw, km)
    in_w = np.isin(km, kw)
    new_faces = Fm2[~in_w]
    # orientation of meshfix output relative to the original: compare shared faces by cyclic order
    shared_w = Fw[in_m]
    sh_m = Fm2[in_w]
    order_map = {k: i for i, k in enumerate(_fkey(sh_m, B2))}
    same = tot = 0
    for f, k in zip(shared_w[:20000], _fkey(shared_w[:20000], B2)):
        g = sh_m[order_map[k]]
        a = list(g)
        r = [list(np.roll(a, s)) for s in range(3)]
        same += list(f) in r
        tot += 1
    flip = tot > 0 and same < tot / 2
    if flip:
        new_faces = new_faces[:, ::-1]
    # per welded vertex: the (v, vt, vn) triple of its first original corner; new vertices borrow from the nearest welded vertex
    corner = F.reshape(-1, 3)
    cw = inv[pos_idx.reshape(-1)]
    _, fc = np.unique(cw, return_index=True)
    first_corner = np.full(len(Wpos), -1, np.int64)
    first_corner[np.unique(cw)] = fc
    wid_of_used = used
    tree = cKDTree(Vw)
    VT, VN = m["VT"], m["VN"]
    vt_extra, vn_extra, v_extra = [], [], []
    ntot_v, ntot_vt, ntot_vn = len(V), len(VT), len(VN)
    new_tri = np.zeros((len(allpos), 3), np.int64)
    for i in range(len(Vw)):
        c = corner[first_corner[wid_of_used[i]]]
        new_tri[i] = c
    for j in range(len(new_vertex)):
        p = allpos[len(Vw) + j]
        _, nn = tree.query(p)
        c = new_tri[nn].copy()
        v_extra.append(p)
        c[0] = ntot_v + len(v_extra)
        new_tri[len(Vw) + j] = c
    # write
    dst.parent.mkdir(parents=True, exist_ok=True)
    has_vt, has_vn = len(VT) > 0 and (F[:, :, 1] > 0).all(), len(VN) > 0 and (F[:, :, 2] > 0).all()
    kept_idx = np.where(keep0)[0]
    removed = ~np.isin(_fkey(rm[wf[kept_idx]], B2), km)
    kept_idx = kept_idx[~removed]

    def fmt(c):
        if has_vt and has_vn:
            return f"{c[0]}/{c[1]}/{c[2]}"
        if has_vt:
            return f"{c[0]}/{c[1]}"
        return f"{c[0]}"
    with open(dst, "w") as f:
        for h in m["header"]:
            f.write(h + "\n")
        np.savetxt(f, np.vstack([V, np.asarray(v_extra).reshape(-1, 3)]), fmt="v %.6f %.6f %.6f")
        if len(VT):
            np.savetxt(f, VT, fmt="vt %.6f %.6f")
        if len(VN):
            np.savetxt(f, VN, fmt="vn %.6f %.6f %.6f")
        # faces are written in original order below (usemtl switches tracked while writing)
        cur = -1
        out = []
        for fi in kept_idx:
            if m["matnames"] and m["mat"][fi] != cur:
                cur = m["mat"][fi]
                out.append(f"usemtl {m['matnames'][cur]}")
            out.append("f " + " ".join(fmt(c) for c in F[fi]))
        if m["matnames"]:
            out.append(f"usemtl {m['matnames'][m['mat'][kept_idx[0]] if len(kept_idx) else 0]}")
        for nf in new_faces:
            out.append("f " + " ".join(fmt(new_tri[i]) for i in nf))
        f.write("\n".join(out) + "\n")
    # verify by re-reading the written file
    chk = parse_obj(dst)
    Vc, Fc = R.weld(chk["V"], chk["F"][:, :, 0] - 1)
    st = R.edge_stats(Fc)
    return {"closed": bool(st["closed"]), "volume_ml": R.abs_volume_ml(Vc, Fc) if st["closed"] else None, "meshfix_volume_ml": info.get("volume_ml"), "close_how": info.get("how"),
            "open_boundary_edges": open_stats["n_boundary"], "open_nonmanifold_edges": open_stats["n_nonmanifold"],
            "n_new_faces": int(len(new_faces)), "n_removed_faces": int(removed.sum()), "n_new_vertices": int(len(new_vertex)), "flipped_new": bool(flip),
            "edge_stats_final": st, "n_faces_out": int(len(kept_idx) + len(new_faces)),
            "open_div_ml": abs(R.divergence_volume(Vw, Fw, R.bottom_origin(Vw, up))) * 1e6}


def repatch(obj: Path, rounds: int = 3) -> dict:
    """The first pass can leave a few boundary edges (pymeshfix removes / re-triangulates faces next to a hole); patch the written file again in place."""
    rep = None
    for k in range(rounds):
        tmp = obj.with_name(obj.stem + f"_r{k}.tmp.obj")
        rep = patch(obj, tmp)
        os.replace(tmp, obj)
        rep["repatch_rounds"] = k + 1
        if rep["closed"]:
            break
    return rep


def fix_failed(src_root, dst_root, report_in: Path, report_out: Path) -> None:
    rows = [json.loads(l) for l in open(report_in)]
    with open(report_out, "w") as fo:
        for r in rows:
            if not r.get("closed") and not r.get("error"):
                obj = next((Path(dst_root) / "3D_Mesh" / r["category"] / r["inst"]).glob("*.obj"))
                try:
                    r2 = repatch(obj)
                    r = {**r, **r2, "first_pass_closed": False, "first_pass_boundary_edges": r["edge_stats_final"]["n_boundary"]}
                except Exception as e:  # noqa: BLE001
                    r = {**r, "repatch_error": repr(e)[:200]}
            fo.write(json.dumps(r) + "\n")


def one(args) -> dict:
    src_root, dst_root, c = args
    d = Path(src_root) / "3D_Mesh" / c["category"] / c["inst"]
    objs = sorted(d.glob("*.obj"))
    rec = {"category": c["category"], "inst": c["inst"]}
    if not objs:
        return {**rec, "error": "no obj"}
    out_d = Path(dst_root) / "3D_Mesh" / c["category"] / c["inst"]
    try:
        r = patch(objs[0], out_d / objs[0].name)
        for p in d.iterdir():                                    # mtl + textures: symlinks
            if p.suffix.lower() != ".obj" and not (out_d / p.name).exists():
                os.symlink(p, out_d / p.name)
        return {**rec, **r}
    except Exception as e:  # noqa: BLE001
        return {**rec, "error": repr(e)[:300]}


def main() -> None:
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-root", required=True)
    ap.add_argument("--sel", required=True)
    ap.add_argument("--dst-root", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--fix-failed", default=None, help="report to read; re-patch its not-closed rows in place and write --report")
    a = ap.parse_args()
    if a.fix_failed:
        fix_failed(a.src_root, a.dst_root, Path(a.fix_failed), Path(a.report))
        return
    sel = json.loads(Path(a.sel).read_text())["extra"]
    with ProcessPoolExecutor(a.workers, mp_context=mp.get_context("fork")) as ex, open(a.report, "w") as fo:
        for r in ex.map(one, [(a.src_root, a.dst_root, c) for c in sel]):
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            print(r["category"], r["inst"], r.get("closed"), r.get("error"), flush=True)


if __name__ == "__main__":
    main()
