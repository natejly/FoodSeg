"""H3 consensus optimisation: global name labelling of a supervoxel (surface patch) graph from the heatmap, oracle constraints, per-name instance split.

    python -m eval.heat_h3 --heat DIR --lift-root RUNS --manifest M --out OUT [--kw JSON] [--variant NAME] [--scenes LIST]

Reads OUT-of eval.heat_field (`<scene>.heat.npz`), writes OUT/<variant>/<scene>.seg.npz (xyz = the baseline lift cloud, label int32, 0 = background) and
`.seg.json` (instances -> name), the contract of eval.segbench_score / eval.volseg_run --masks seg.  Oracle names / counts from the manifest only.

kw: beta eps c_t (posterior), cand 0.2 (a point is a candidate food point when 1 - p_bg >= cand; the rest is background), n_patch 400, lam 1.0,
min_share 0.15, count true|false, k_nn 10, w_color 0.0 (superpoint colour weight), min_inst_pts 40.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import heat_core as H

DEFAULTS = dict(beta=1.0, eps=0.02, c_t=0.3, cand=0.2, n_patch=400, lam=1.0, min_share=0.15, count=True, k_nn=10, w_color=0.0, min_inst_pts=40,
                rescale=False, use_generic=True, use_bg=True)


def split_instances(name_lab: np.ndarray, n_names: int, counts: list[int], local: np.ndarray, hs: np.ndarray, ii, jj, min_pts: int = 40):
    """Per-name instance labels.  name_lab (n,) in 0..n_names (n_names = background).  For name k with count c: connected components on the surface graph;
    >= c components -> the c largest are the instances and every smaller one joins the nearest kept component (nearest point); fewer -> the largest is split
    (watershed on the dish-relative height) until c.  count 1 = one instance (disconnected pieces are joined).  Returns (inst (n,) int32, 0 = none; names list)."""
    from scipy.spatial import cKDTree
    from eval.segmethods.geom_stages import do_split
    inst = np.zeros(len(name_lab), np.int32)
    names_of: list[int] = []
    nxt = 1
    for k in range(n_names):
        idx = np.nonzero(name_lab == k)[0]
        if len(idx) < min_pts:
            continue
        c = max(int(counts[k]), 1)
        comp = H.components_on_graph(name_lab == k, ii, jj)[idx]
        ids, sz = np.unique(comp, return_counts=True)
        order = np.argsort(-sz)
        ids = ids[order]
        groups = [idx[comp == i] for i in ids]
        if len(groups) >= c:
            keep, rest = groups[:c], groups[c:]
            tree = cKDTree(local[np.concatenate(keep)][:, :3])
            owner_of = np.concatenate([np.full(len(g), n) for n, g in enumerate(keep)])
            parts = [list(g) for g in keep]
            for g in rest:
                d, j = tree.query(local[g][:, :3])
                for gi, jn in zip(g, j):
                    parts[owner_of[jn]].append(gi)
            groups = [np.array(p) for p in parts]
        else:
            guard = 0
            while len(groups) < c and guard < 10:
                guard += 1
                big = max(range(len(groups)), key=lambda t: len(groups[t]))
                g = groups[big]
                if len(g) < 2 * min_pts:
                    break
                part = do_split(local[g], hs[g], 2, "watershed")
                if len(np.unique(part)) < 2:
                    break
                groups[big] = g[part == 0]
                groups.append(g[part == 1])
        for g in groups:
            inst[g] = nxt
            names_of.append(k)
            nxt += 1
    return inst, names_of


def solve_scene(Z: dict, kw: dict):
    """-> (inst labels over the ROI points, instance name list, info)."""
    from eval.heat_volume import posterior_cfg
    from foodscan.labels import compute_superpoints
    names, counts = Z["names"], [int(c) for c in Z["counts"]]
    K = len(names)
    p = posterior_cfg(Z, kw)
    cand = (1.0 - p[:, -1]) >= kw["cand"]
    info = {"n_cand": int(cand.sum()), "K": K}
    if cand.sum() < 200:
        return np.zeros(len(p), np.int32), [], info
    cidx = np.nonzero(cand)[0]
    pts = Z["xyz"][cidx].astype(np.float64)
    sp = compute_superpoints(pts, Z["normals"][cidx].astype(np.float64), Z["rgb"][cidx] if kw["w_color"] > 0 else None,
                             n_target=int(min(kw["n_patch"], max(len(cidx) // 60, K + 2))), w_color=kw["w_color"])
    ii, jj, _ = H.knn_graph(pts, k=kw["k_nn"], radius=0.008)
    w = H.edge_weights(pts, Z["normals"][cidx], Z["rgb"][cidx], ii, jj)
    ei, ej, pw = H.patch_graph(sp, ii, jj, w)
    U, size = H.patch_log_unary(p[cidx], sp)
    plab, sinfo = H.solve_names(U, size, ei, ej, pw, kw["lam"], kw["min_share"], n_names=K, counts=counts)
    info.update(n_patch=int(sp.max()) + 1, solve=sinfo, area={n: int((plab[sp] == k).sum()) for k, n in enumerate(names)})
    name_lab = plab[sp]
    if kw["count"]:
        inst, names_of = split_instances(name_lab, K, counts, Z["local"][cidx], Z["h_dish"][cidx], ii, jj, kw["min_inst_pts"])
    else:
        inst = np.zeros(len(cidx), np.int32)
        names_of = []
        for k in range(K):
            m = name_lab == k
            if m.sum() >= kw["min_inst_pts"]:
                inst[m] = len(names_of) + 1
                names_of.append(k)
    out = np.zeros(len(p), np.int32)
    out[cidx] = inst
    info["n_inst"] = len(names_of)
    return out, [names[k] for k in names_of], info


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--heat", type=Path, required=True)
    ap.add_argument("--lift-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--variant", default="H3")
    ap.add_argument("--scenes", type=Path, help="LIST (set<TAB>dir) or one scene id per line")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    kw = {**DEFAULTS, **json.loads(a.kw)}
    out = a.out / a.variant
    out.mkdir(parents=True, exist_ok=True)
    (out / "kw.json").write_text(json.dumps(kw))
    if a.scenes:
        scenes = [Path(ln.split("\t")[-1]).name for ln in a.scenes.read_text().splitlines() if ln.strip()]
    else:
        scenes = sorted(p.name[:-len(".heat.npz")] for p in a.heat.glob("*.heat.npz"))
    from eval.heat_volume import load_scene
    for sc in scenes[a.shard::a.nshards]:
        if (out / f"{sc}.seg.npz").exists():
            continue
        t = time.time()
        try:
            Z, _ = load_scene(a.heat, sc)
            lab_roi, inst_names, info = solve_scene(Z, kw)
            lz = np.load(a.lift_root / f"{sc}.lift.npz", allow_pickle=True)
            xyz = lz["xyz"].astype(np.float32)
            full = np.zeros(len(xyz), np.int32)
            assert int(Z["full_n"]) == len(xyz), "cloud length differs from the baseline lift"
            full[Z["roi_idx"]] = lab_roi
            np.savez_compressed(out / f"{sc}.seg.tmp.npz", xyz=xyz, label=full)
            (out / f"{sc}.seg.tmp.npz").replace(out / f"{sc}.seg.npz")
            (out / f"{sc}.seg.json").write_text(json.dumps({"instances": {str(i + 1): {"name": n} for i, n in enumerate(inst_names)}, "info": info, "kw": kw}, default=float))
            print("ok", sc, info.get("n_inst"), info.get("area"), round(time.time() - t, 1), "s", flush=True)
        except Exception:                                                             # noqa: BLE001
            print("FAIL", sc, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
