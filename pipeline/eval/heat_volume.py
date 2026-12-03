"""H2 soft volume without boundaries: allocate the carved volume of the whole food region to names by p(name | column).  Local, numpy only
(inputs: OUT/<scene>.heat.npz + <scene>.vol.npz written by eval.heat_field).

    scene_alloc(Z, V, key, cfg) -> {"est": {name: mL}, "tot": mL, ...}

cfg keys: beta, eps, c_t, rescale (bool), use_generic, use_bg, method ("col" | "vox" | "hard"), smooth (None | {"iters", "alpha"}), fg ("h0" | "t0.3" | "t0.5" | "t0.7").
The corrected volume of the region (shell model + hidden 'frac' model of the adopted stage, applied to the region carve) is spread uniformly over the survivor
voxels: every survivor is worth corr_ml / n_vox, and `method` decides whose it is:  col = mean p of the 2 mm plan column, vox = p of the 3 nearest points in
(u, v, height above the dish), hard = the owner rule on the baseline's labels (an emulation check of the adopted stage, not a heatmap arm).
"""
from __future__ import annotations

import json

import numpy as np

from eval import heat_core as H

DEFAULT = dict(beta=1.0, eps=0.02, c_t=0.3, rescale=False, use_generic=True, use_bg=True, method="col", smooth=None, fg="t0.5", resid=False, tau_det=0.3)


def load_scene(heat_dir, scene: str) -> tuple[dict, dict]:
    Z = dict(np.load(f"{heat_dir}/{scene}.heat.npz", allow_pickle=False))
    V = dict(np.load(f"{heat_dir}/{scene}.vol.npz", allow_pickle=False))
    for k in ("prompts", "names"):
        Z[k] = [str(x) for x in Z[k]]
    return Z, V


def posterior_cfg(Z: dict, cfg: dict, fg_roi: np.ndarray | None = None) -> np.ndarray:
    if "p_override" in Z:                                  # diagnostics only (GT-label oracle arm in eval.heat_report)
        return Z["p_override"]
    names, prompts = Z["names"], Z["prompts"]
    ev = Z["ev"].astype(np.float32)
    resc = None
    if cfg.get("rescale"):
        sel = fg_roi if fg_roi is not None and fg_roi.any() else np.ones(len(ev), bool)
        pi = {p: i for i, p in enumerate(prompts)}
        resc = np.array([np.percentile(ev[sel, pi[n]], 95) if n in pi else 1.0 for n in names])
    r = H.class_scores(ev, prompts, names, cfg["c_t"], cfg["use_generic"], cfg["use_bg"], resc, cfg.get("resid", False), cfg.get("tau_det", 0.3))
    return H.posterior(r, cfg["beta"], cfg["eps"])[0]


_GRAPH: dict = {}


def smoothed(Z: dict, p: np.ndarray, fg_roi: np.ndarray, key: str, sm: dict) -> np.ndarray:
    """Edge-aware diffusion of p over the kNN surface graph of the region points (normals, colour, concavity / jump weights)."""
    ck = (id(Z), key)
    idx = np.nonzero(fg_roi)[0]
    if ck not in _GRAPH:
        pts = Z["xyz"][idx].astype(np.float64)
        ii, jj, _ = H.knn_graph(pts, k=10, radius=0.008)
        w = H.edge_weights(pts, Z["normals"][idx], Z["rgb"][idx], ii, jj)
        _GRAPH.clear()
        _GRAPH[ck] = (ii, jj, w)
    ii, jj, w = _GRAPH[ck]
    out = p.copy()
    out[idx] = H.diffuse(p[idx], ii, jj, w, alpha=sm.get("alpha", 0.8), iters=sm["iters"])
    return out


def scene_alloc(Z: dict, V: dict, key: str, cfg: dict | None = None) -> dict | None:
    c = {**DEFAULT, **(cfg or {})}
    key = c["fg"] if key is None else key
    if int(V[f"{key}__used"]) == 0:
        return None
    fg = V[f"{key}__fg_roi"].astype(bool)
    p = posterior_cfg(Z, c, fg)
    if c.get("smooth"):
        p = smoothed(Z, p, fg, key, c["smooth"])
    names = Z["names"]
    q = H.food_names(p)
    corr = float(V[f"{key}__corr_ml"])
    uv = Z["uv"].astype(np.float64)
    hr = V[f"{key}__h_rel"].astype(np.float64)
    plane_mode = str(V.get(f"{key}__mode", "carve")) == "plane"
    if plane_mode:           # the adopted stage fell back to plane closing (noisy depth): allocate the mesh-prism triangles, scaled to the underside-corrected total
        tuv, tml = V[f"{key}__tri_uvh"].astype(np.float64), V[f"{key}__tri_ml"].astype(np.float64)
        scale = corr / tml.sum() if tml.sum() > 0 else 0.0
        if c["method"] == "hard":
            lab, h0n = Z["h0_label"], json.loads(str(Z["h0_names"]))
            vl = V[f"{key}__tri_vlab"]
            maj = np.zeros(len(vl), np.int64)
            for t in range(3):
                for u in range(t + 1, 3):
                    pick = (vl[:, t] == vl[:, u]) & (vl[:, t] > 0)
                    maj = np.where(pick & (maj == 0), vl[:, t], maj)
            cls = np.full(len(maj), len(names), np.int64)
            for i in np.unique(maj[maj > 0]):
                if h0n.get(str(i)) in names:
                    cls[maj == i] = names.index(h0n[str(i)])
            alloc = np.bincount(cls, weights=tml * scale, minlength=len(names) + 1)
            v, un = alloc[:-1], float(alloc[-1])
        else:
            v = H.allocate_voxels(q[fg], np.c_[uv[fg], hr[fg]], tuv, tml * scale)
            un = 0.0
        ij = hv = None
    else:
        ij, hv = V[f"{key}__ij"], V[f"{key}__h"]
        uv0, vox, shape = V[f"{key}__uv0"], float(V[f"{key}__vox"]), tuple(int(s) for s in V[f"{key}__shape"])
        n_vox = int(V[f"{key}__n_vox"])
        vox_ml = corr / max(n_vox, 1)
    if plane_mode:
        pass
    elif c["method"] == "col":
        v = H.allocate_columns(q[fg], uv[fg], ij, uv0, vox, shape, vox_ml)
        un = 0.0
    elif c["method"] == "vox":
        vuv = uv0[None, :] + (ij + 0.5) * vox
        v = H.allocate_voxels(q[fg], np.c_[uv[fg], hr[fg]], np.c_[vuv, hv], vox_ml)
        un = 0.0
    elif c["method"] == "hard":
        lab = Z["h0_label"]
        h0n = json.loads(str(Z["h0_names"]))
        m = fg & (lab > 0) & (lab < 252)
        if not m.any():
            return None
        vuv = uv0[None, :] + (ij + 0.5) * vox
        ids = sorted(set(int(i) for i in lab[m]))
        cls = np.array([names.index(h0n[str(i)]) if h0n.get(str(i)) in names else len(names) for i in ids])
        remap = {i: cls[k] for k, i in enumerate(ids)}
        pl = np.array([remap[int(i)] for i in lab[m]])
        alloc = H.allocate_hard(pl, np.c_[uv[m], hr[m]], np.c_[vuv, hv], vox_ml, len(names) + 1)
        v, un = alloc[:-1], float(alloc[-1])
    else:
        raise ValueError(c["method"])
    # per-name calibration features: entropy and ambiguity of the points the name's volume comes from (column-mean weights)
    ent = Z["entropy"].astype(np.float64)
    amb = (q.max(1) < 0.7).astype(np.float64)
    wq = q[fg]
    tot_w = wq.sum(0)
    feats = {n: {"ent": float((wq[:, k] * ent[fg]).sum() / max(tot_w[k], 1e-9)), "amb": float((wq[:, k] * amb[fg]).sum() / max(tot_w[k], 1e-9)),
                 "n_eff": float(tot_w[k])} for k, n in enumerate(names)}
    return {"est": {n: float(v[k]) for k, n in enumerate(names)}, "tot": corr, "unassigned": un, "feats": feats, "carved_ml": float(V[f"{key}__carved_ml"])}


def alloc_labels(Z: dict, V: dict, key: str, lab_roi: np.ndarray, lab_names: list[str]) -> dict | None:
    """Hard labels (one per ROI point, 0 = none, k > 0 -> lab_names[k - 1]) -> per-name volume by the owner rule on the region carve `key` (the adopted stage's rule:
    every survivor voxel / mesh triangle belongs to the label of its nearest labelled point in (u, v, height)).  A fast stand-in for running run_meal on the labels
    (eval.heat_field verified that the per-item volumes of the baseline labels are reproduced exactly, and H2-hard checks the region proportional rule)."""
    if int(V[f"{key}__used"]) == 0:
        return None
    names = Z["names"]
    m = lab_roi > 0
    if not m.any():
        return None
    corr = float(V[f"{key}__corr_ml"])
    uv = Z["uv"].astype(np.float64)
    hr = V[f"{key}__h_rel"].astype(np.float64)
    ids = sorted(set(int(i) for i in lab_roi[m]))
    cls = {i: (names.index(lab_names[i - 1]) if lab_names[i - 1] in names else len(names)) for i in ids}
    pl = np.array([cls[int(i)] for i in lab_roi[m]])
    if str(V.get(f"{key}__mode", "carve")) == "plane":
        tuv, tml = V[f"{key}__tri_uvh"].astype(np.float64), V[f"{key}__tri_ml"].astype(np.float64)
        w = tml * (corr / tml.sum() if tml.sum() > 0 else 0.0)
        alloc = H.allocate_hard(pl, np.c_[uv[m], hr[m]], tuv, w, len(names) + 1)
    else:
        ij, hv = V[f"{key}__ij"], V[f"{key}__h"]
        uv0, vox = V[f"{key}__uv0"], float(V[f"{key}__vox"])
        vuv = uv0[None, :] + (ij + 0.5) * vox
        alloc = H.allocate_hard(pl, np.c_[uv[m], hr[m]], np.c_[vuv, hv], corr / max(int(V[f"{key}__n_vox"]), 1), len(names) + 1)
    return {"est": {n: float(alloc[k]) for k, n in enumerate(names)}, "tot": corr, "unassigned": float(alloc[-1]), "feats": {}, "carved_ml": float(V[f"{key}__carved_ml"])}
