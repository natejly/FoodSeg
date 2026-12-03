"""Few-constant, physically parameterised post-hoc corrections of the carved volume, fitted and scored on surfbias_run rows (numpy only).

Every correction is LINEAR in a handful of constants applied to quantities the pipeline already reports per item (nothing is edited in foodscan; the run_meal hooks
`carve_shell_model_scale` and the recorded `hidden_ml` / `carve_model_ml` make each term exact):

    V' = V_final - k_top * A_up - k_side * A_lat - z * F_surv + (s_shell - 1) * shell + (s_hid - 1) * hidden_model            (mL; areas in cm^2, k in mL / cm^2 = 10 x mm)

    A_up, A_lat   exposed up-facing / lateral voxel-face area of the carve survivors (row fields surv_area_up_cm2, surv_area_lat_cm2)
    F_surv        plan footprint of the survivors (footprint_surv_cm2): z is a global support offset (mm / 10), the "post hoc +2 mm support" of docs/DISH_SURFACE.md
    shell         carve_model_ml - carve_raw_ml (<= 0: the derived margin-shell correction already applied); s_shell scales it (run_meal `carve_shell_model_scale`)
    hidden_model  - hidden_ml (<= 0: the `frac` hidden-volume subtraction); s_hid scales it

Arms are subsets of the constants (`WHICH`).  `fit_theta` minimises a Huber loss of the relative error (V' - V_gt) / V_gt by IRLS (the loss is the smooth stand-in for the median APE).
`evaluate` reports strict per-item median APE, signed median %, and the scene-clustered paired change against the stock volume.
"""
from __future__ import annotations

import numpy as np

from eval.surfbias_agg import boot_ci

NAMES = ("k_top", "k_side", "z", "s_shell", "s_hid")
WHICH = {"stock": (), "surf_top": ("k_top",), "surf": ("k_top", "k_side"), "support": ("z",), "shell": ("s_shell",), "hidden": ("s_hid",),
         "surf_support": ("k_top", "k_side", "z"), "all": NAMES, "scales": ("s_shell", "s_hid")}


def _col(rows, key):
    return np.array([float(r.get(key) or 0.0) for r in rows])


def design(rows: list[dict], names: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(e0, F, gt): e0 = V_final - V_gt; V' - V_gt = e0 - F @ theta  with the columns of F for `names` (s_* enter as theta = s - 1)."""
    gt = _col(rows, "gt_ml")
    e0 = _col(rows, "v_final_ml") - gt
    feat = {"k_top": _col(rows, "surv_area_up_cm2"), "k_side": _col(rows, "surv_area_lat_cm2"), "z": _col(rows, "footprint_surv_cm2") * 0.1,
            "s_shell": -_col(rows, "shell"), "s_hid": -_col(rows, "hidden_model")}
    F = np.stack([feat[n] for n in names], 1) if names else np.zeros((len(rows), 0))
    return e0, F, gt


def fit_theta(rows: list[dict], names: tuple[str, ...], huber: float = 0.10, iters: int = 50, ridge: float = 1e-6) -> dict:
    """theta (dict name -> constant; s_* returned as the scale, k in mL / cm^2, z in mm) minimising Huber((e0 - F theta) / gt)."""
    if not names:
        return {}
    e0, F, gt = design(rows, names)
    X, y = F / gt[:, None], e0 / gt
    w = np.ones(len(y))
    th = np.zeros(len(names))
    for _ in range(iters):
        W = X.T @ (X * w[:, None]) + ridge * np.eye(len(names))
        th_new = np.linalg.solve(W, X.T @ (w * y))
        r = np.abs(y - X @ th_new)
        w = np.where(r <= huber, 1.0, huber / np.maximum(r, 1e-12))
        if np.allclose(th_new, th, atol=1e-10):
            th = th_new
            break
        th = th_new
    out = {}
    for n, t in zip(names, th):
        out[n] = float(1.0 + t) if n.startswith("s_") else float(t)
    return out


def apply(rows: list[dict], theta: dict) -> np.ndarray:
    """V' (mL) of every row."""
    names = tuple(n for n in NAMES if n in theta)
    if not names:
        return _col(rows, "v_final_ml")
    th = np.array([theta[n] - 1.0 if n.startswith("s_") else theta[n] for n in names])
    e0, F, gt = design(rows, names)
    return gt + e0 - F @ th


def evaluate(rows: list[dict], vprime: np.ndarray, boot: int = 1000) -> dict:
    gt = _col(rows, "gt_ml")
    sc = [r["scene"] for r in rows]
    v0 = _col(rows, "v_final_ml")
    ape = 100 * np.abs(vprime - gt) / gt
    ape0 = 100 * np.abs(v0 - gt) / gt
    return {"n": len(rows), "ape": boot_ci(ape, sc, np.median, boot), "signed": boot_ci(100 * (vprime - gt) / gt, sc, np.median, boot),
            "delta_ape": boot_ci(ape - ape0, sc, np.median, boot),
            "per_name_total_ape": _per_group(rows, vprime, "name"), "per_scan_total_ape": _per_group(rows, vprime, "scene")}


def _per_group(rows, vprime, key) -> float:
    gt = _col(rows, "gt_ml")
    grp: dict = {}
    for r, v, g in zip(rows, vprime, gt):
        k = (r["scene"], r.get("name")) if key == "name" else r["scene"]
        a = grp.setdefault(k, [0.0, 0.0])
        a[0] += v
        a[1] += g
    return float(np.median([100 * abs(a - b) / b for a, b in grp.values() if b > 0])) if grp else float("nan")
