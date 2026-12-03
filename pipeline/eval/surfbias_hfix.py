"""Shape-aware hidden-volume and noise-aware shell corrections of the carved volume, fitted on surfbias_run rows (numpy / scipy only).  Pre-declared in docs/SURFACE_BIAS.md section 0.7.

Per carve-path item (rows with path != "plane"; plane-closing items are left unchanged), the reported volume is

    V = carve_model - hidden_ml            carve_model = carve_raw + shell,   hidden_ml = phi x footprint x 1 mm (`frac`, hull_excess.py)

and a fix replaces the two pipeline terms by models of observable features only (nothing from the truth at inference):

    V' = V_final + hidden_ml - H(x) - shell + S(x)            H >= 0 (mL, clipped to [0, 0.5 x survivors]),  S signed (mL, as applied)

Hidden models H (parameters >= 0; fp = survivors footprint x 0.1 so that a parameter is a clearance in mm, V = survivors volume):
  H0   t1 fp                                   the stock form with a re-fitted phi (control)
  Hc   t1 fp + t2 V (1 - min(conv, 1))         convexity of the survivors (conv = V / hull volume): concave items hide more
  Hw   t1 fp + t2 wedge                        taper volume under the widest layer: the overhang / undercut cue (the visible wall dropped vertically)
  Hs   t1 fp + t2 P h^2 cot(e)                 geometric undercut extrapolation: a camera at elevation e cannot see a band of width h cot(e) behind a wall of height h
                                               (P = footprint perimeter 2 sqrt(pi A), h = survivor height, e = lowest camera elevation `hf.elev_lo`, degrees)
  Hk   t_kind fp                               per food kind (density_table kinds)
  Hb   t_plate fp + t_bowl fp                  per dish type
  Hcw  t1 fp + t2 V (1 - conv) + t3 wedge
  Hcs  t1 fp + t2 V (1 - conv) + t3 wedge + t4 P h^2 cot(e)
Shell models S (carve rows): Sscale s x shell (s in [0, 3]); Soff 0; Ssig iface x (c0 + c1 sigma_mm) / 10 (carve interface area cm^2, noise sigma mm; signed constants).

Fit: Huber loss (delta 0.10) of the relative error (V' - V_gt) / V_gt by IRLS on a bounded least-squares step (scipy lsq_linear).  Group k-fold by food name (the same name never in train and test).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import lsq_linear

from eval.surfbias_agg import boot_ci

KINDS = ("single", "pieces", "pile", "solid", "other")
H_MODELS = ("H0", "Hc", "Hw", "Hs", "Hk", "Hb", "Hcw", "Hcs")


def is_carve(r: dict) -> bool:
    return r.get("path", "carve") != "plane" and r.get("ft_v_ml") is not None


def _f(r, k, d=0.0):
    v = r.get(k)
    return d if v is None else float(v)


def hidden_old(r: dict) -> float:
    return -_f(r, "hidden_model")


def features(r: dict) -> dict[str, float]:
    fp = 0.1 * _f(r, "footprint_surv_cm2")
    V = _f(r, "ft_v_ml")
    conv = min(_f(r, "ft_conv", 1.0), 1.0)
    per = 2.0 * np.sqrt(np.pi * max(_f(r, "footprint_surv_cm2"), 0.0) * 1e-4)          # m
    h = 1e-3 * _f(r, "ft_h_mm")
    el = _f(r.get("hf") or {}, "elev_lo", 25.0)
    cot = 1.0 / np.tan(np.radians(np.clip(el, 5.0, 80.0)))
    kind = r.get("food_kind") if r.get("food_kind") in KINDS else "other"
    return {"fp": fp, "vconc": V * (1.0 - conv), "wedge": _f(r, "ft_wedge_ml"), "geo": per * h * h * cot * 1e6, "bowl": float(r.get("kind") == "bowl"), "kind": kind}


def design_h(rows: list[dict], model: str) -> np.ndarray:
    F = [features(r) for r in rows]
    col = lambda k: np.array([f[k] for f in F])               # noqa: E731
    fp = col("fp")
    if model == "H0":
        return fp[:, None]
    if model == "Hc":
        return np.stack([fp, col("vconc")], 1)
    if model == "Hw":
        return np.stack([fp, col("wedge")], 1)
    if model == "Hs":
        return np.stack([fp, col("geo")], 1)
    if model == "Hk":
        return np.stack([fp * np.array([f["kind"] == k for f in F]) for k in KINDS], 1)
    if model == "Hb":
        b = col("bowl")
        return np.stack([fp * (1 - b), fp * b], 1)
    if model == "Hcw":
        return np.stack([fp, col("vconc"), col("wedge")], 1)
    if model == "Hcs":
        return np.stack([fp, col("vconc"), col("wedge"), col("geo")], 1)
    raise ValueError(model)


def _irls(X, y, lo, hi, huber=0.10, iters=40):
    w = np.ones(len(y))
    th = np.zeros(X.shape[1])
    for _ in range(iters):
        sw = np.sqrt(w)
        res = lsq_linear(X * sw[:, None], y * sw, bounds=(lo, hi), method="bvls")
        new = res.x
        r = np.abs(y - X @ new)
        w = np.where(r <= huber, 1.0, huber / np.maximum(r, 1e-12))
        if np.allclose(new, th, atol=1e-9):
            th = new
            break
        th = new
    return th


def fit_h(rows: list[dict], model: str, huber: float = 0.10) -> np.ndarray:
    rows = [r for r in rows if is_carve(r)]
    gt = np.array([r["gt_ml"] for r in rows])
    e_base = np.array([r["v_final_ml"] + hidden_old(r) - r["gt_ml"] for r in rows])        # error with no hidden subtraction at all
    X = design_h(rows, model) / gt[:, None]
    return _irls(X, e_base / gt, np.zeros(X.shape[1]), np.full(X.shape[1], np.inf), huber)


def shell_new(r: dict, shell: tuple) -> float:
    if shell[0] == "off":
        return 0.0
    if shell[0] == "scale":
        return shell[1] * _f(r, "shell")
    return 0.1 * _f(r, "iface_cm2") * (shell[1] + shell[2] * _f(r, "sigma_mm"))


def v_after(rows: list[dict], theta_h: np.ndarray | None, model: str | None, shell: tuple | None = None) -> np.ndarray:
    """V' of every row (plane-path rows unchanged).  shell = None (keep) | ("scale", s) | ("off",) | ("sig", c0, c1)."""
    out = np.array([r["v_final_ml"] for r in rows], float)
    car = np.array([is_carve(r) for r in rows])
    if model is not None and car.any():
        idx = np.nonzero(car)[0]
        sub = [rows[i] for i in idx]
        H = design_h(sub, model) @ theta_h
        H = np.clip(H, 0.0, 0.5 * np.array([_f(r, "ft_v_ml") for r in sub]))
        out[idx] = out[idx] + np.array([hidden_old(r) for r in sub]) - H
    if shell is not None and car.any():
        for i in np.nonzero(car)[0]:
            out[i] += shell_new(rows[i], shell) - _f(rows[i], "shell")
    return out


def fit_shell(rows: list[dict], theta_h, model, kind: str, huber: float = 0.10):
    """Fit the shell model on the residual after the (fixed) hidden model."""
    rows = [r for r in rows if is_carve(r)]
    gt = np.array([r["gt_ml"] for r in rows])
    base = v_after(rows, theta_h, model, ("off",))
    e = (base - gt) / gt                      # error with the shell removed
    if kind == "scale":
        x = np.array([_f(r, "shell") for r in rows]) / gt
        s = _irls(x[:, None], -e, np.zeros(1), np.full(1, 3.0), huber)[0]
        return ("scale", float(s))
    X = np.stack([0.1 * np.array([_f(r, "iface_cm2") for r in rows]), 0.1 * np.array([_f(r, "iface_cm2") * _f(r, "sigma_mm") for r in rows])], 1) / gt[:, None]
    c = _irls(X, -e, np.full(2, -np.inf), np.full(2, np.inf), huber)
    return ("sig", float(c[0]), float(c[1]))


def group_folds(rows: list[dict], k: int = 5, seed: int = 0):
    names = sorted({str(r.get("name")) for r in rows})
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(names))
    fold = {names[i]: j % k for j, i in enumerate(perm)}
    f = np.array([fold[str(r.get("name"))] for r in rows])
    for j in range(k):
        yield [r for r, q in zip(rows, f) if q != j], [r for r, q in zip(rows, f) if q == j], np.nonzero(f == j)[0]


def ape(rows, v) -> np.ndarray:
    gt = np.array([r["gt_ml"] for r in rows])
    return 100 * np.abs(v - gt) / gt


def cv_h(rows: list[dict], model: str, k: int = 5) -> dict:
    """Out-of-fold APE of hidden model `model` (pooled rungs; rows of the same name stay together)."""
    v = np.array([r["v_final_ml"] for r in rows], float)
    for tr, te, idx in group_folds(rows, k):
        th = fit_h(tr, model)
        v[idx] = v_after(te, th, model)
    return {"v": v, "ape_median": float(np.median(ape(rows, v))), "ape_mean": float(np.mean(ape(rows, v)))}


def component_after(rows: list[dict], theta_h, model, shell=None) -> list[dict]:
    """Rows with hidden_model / shell / total / residual replaced by the fixed ones (the voxel components are unchanged, the sum stays exact)."""
    v = v_after(rows, theta_h, model, shell)
    out = []
    for r, vv in zip(rows, v):
        q = dict(r)
        q["v_final_ml"] = float(vv)
        q["total_ml"] = float(r["total_ml"] + vv - r["v_final_ml"])
        if is_carve(r):
            if model is not None:
                q["hidden_model"] = -float(np.clip(design_h([r], model) @ theta_h, 0.0, 0.5 * _f(r, "ft_v_ml"))[0])
            if shell is not None:
                q["shell"] = float(shell_new(r, shell))
        out.append(q)
    return out


def evaluate(rows: list[dict], v: np.ndarray, boot: int = 1000) -> dict:
    gt = np.array([r["gt_ml"] for r in rows])
    sc = [r["scene"] for r in rows]
    v0 = np.array([r["v_final_ml"] for r in rows])
    a, a0 = ape(rows, v), ape(rows, v0)
    return {"n": len(rows), "ape": boot_ci(a, sc, np.median, boot), "signed": boot_ci(100 * (v - gt) / gt, sc, np.median, boot), "delta_ape": boot_ci(a - a0, sc, np.median, boot)}
