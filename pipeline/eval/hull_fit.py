"""Fit the hull-excess estimators (one-parameter `frac`, small ridge `reg`) on MF3D dev + analytic fit shapes only; leave-group-out CV inside that
pool for model selection. Never reads the MF3D held-out keys, NV-3D, the analytic held-out set (H) or the stock 18 shapes (S18).

    python -m eval.hull_fit CSV_DIR OUT.json [--cv-only]

Excess y = est_d<VAR> / truth - 1 (the A+C or C hull with the derived shell, no hidden correction). The corrected estimate is est / (1 + yhat), yhat >= 0.
`frac`: yhat from delta (mm) x footprint / V, or phi x another hull fraction; feature and constant chosen by CV median APE.
`reg`: ridge on a handful of standardized features, alpha by CV.
Two artefacts per camera set (VAR = AC with all views, C with every 2nd view) are written under keys "AC" / "C".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from eval.hull_common import T, err

REG_FEATURES = ["fp_mm", "aspect", "contact_ratio", "convexity", "fullness", "fU_b3", "fU_low", "au_frac"]
FRAC_CANDIDATES = ["fp_mm", "fU_b2", "fU_b3", "fU_low", "au_frac"]
CAP = 0.30


def pool(csv_dir: Path, var: str):
    """Rows (features dict arrays, est, truth, group) of MF3D dev + analytic F."""
    m = T(csv_dir / "mf3d.csv")
    m = m.where((m["watertight"] == 1) & (m["dev"] == 1))
    a = T(csv_dir / "analytic.csv")
    a = a.where(a["set"] == "F")
    rows = []
    for t, grp in ((m, [str(c) for c in m["category"]]), (a, [str(k).split("_")[-1] for k in a["key"]])):
        for i in range(len(t)):
            f = {k[len(f"fd{var}_"):]: t[k][i] for k in t.c if k.startswith(f"fd{var}_")}
            f["fp_mm"] = f["footprint_cm2"] * 0.1 / f["V_ml"]
            rows.append((f, t[f"est_d{var}"][i], t["truth"][i], grp[i]))
    return rows


def X_of(rows, names):
    return np.array([[r[0][n] for n in names] for r in rows], float)


def med_ape(est, truth):
    return float(np.median(abs(err(est, truth))))


def predict_frac(f_rows, feat, phi):
    v = np.array([r[0][feat] for r in f_rows])
    return np.clip(phi * v, 0, CAP)


def fit_phi(rows, feat):
    """phi minimising the mean |log(est/(1+yhat)/truth)| on rows (LAD in log space; a grid, deterministic)."""
    v = np.array([r[0][feat] for r in rows])
    est = np.array([r[1] for r in rows])
    tr = np.array([r[2] for r in rows])
    grid = np.linspace(0, 6 * (0.12 / max(np.median(v), 1e-9)), 600)
    cost = [np.mean(abs(np.log(est / (1 + np.clip(p * v, 0, CAP)) / tr))) for p in grid]
    return float(grid[int(np.argmin(cost))])


def fit_reg(rows, alpha, names=REG_FEATURES):
    X = X_of(rows, names)
    y = np.array([r[1] / r[2] - 1 for r in rows])
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    yc = y - y.mean()
    # robust: IRLS with Huber weights (outliers with +50 % excess would otherwise dominate)
    w = np.ones(len(y))
    for _ in range(10):
        W = np.diag(w)
        coef = np.linalg.solve(Z.T @ W @ Z + alpha * np.eye(Z.shape[1]), Z.T @ W @ yc)
        res = yc - Z @ coef
        s = 1.4826 * np.median(abs(res)) + 1e-9
        w = np.minimum(1, 1.345 * s / np.maximum(abs(res), 1e-9))
    return {"features": list(names), "mean": mu.tolist(), "scale": sd.tolist(), "coef": coef.tolist(), "intercept": float(y.mean()), "cap": CAP}


def predict_reg(m, rows):
    X = (X_of(rows, m["features"]) - np.array(m["mean"])) / np.array(m["scale"])
    return np.clip(m["intercept"] + X @ np.array(m["coef"]), 0, m["cap"])


def logo_cv(rows, fit, pred):
    """Leave-one-group-out predictions, MF3D categories and analytic families as groups."""
    groups = np.array([r[3] for r in rows])
    out = np.zeros(len(rows))
    for g in np.unique(groups):
        te = groups == g
        tr = [r for r, t in zip(rows, te) if not t]
        out[te] = pred(fit(tr), [r for r, t in zip(rows, te) if t])
    return out


def main() -> None:
    csv_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    art = {}
    for var in ("AC", "C"):
        rows = pool(csv_dir, var)
        est = np.array([r[1] for r in rows])
        tr = np.array([r[2] for r in rows])
        is_mf = np.array([i < 62 for i in range(len(rows))])
        print(f"== {var}: pool n={len(rows)} (MF3D dev {is_mf.sum()}, analytic F {(~is_mf).sum()}); no correction: medAPE MF dev {med_ape(est[is_mf], tr[is_mf]):.2f} analytic {med_ape(est[~is_mf], tr[~is_mf]):.2f}")
        best = None
        for feat in FRAC_CANDIDATES:
            cv = logo_cv(rows, lambda r, f=feat: fit_phi(r, f), lambda phi, r, f=feat: predict_frac(r, f, phi))
            e = est / (1 + cv)
            s = (med_ape(e[is_mf], tr[is_mf]), med_ape(e[~is_mf], tr[~is_mf]), med_ape(e, tr))
            print(f"  frac {feat:8s} CV medAPE MF {s[0]:.2f} analytic {s[1]:.2f} pooled {s[2]:.2f}  phi(all)={fit_phi(rows, feat):.4g}")
            if best is None or s[2] < best[0]:
                best = (s[2], feat)
        feat = best[1]
        phi = fit_phi(rows, feat)
        art.setdefault(var, {})["frac"] = {"feature": feat, "phi": phi}
        print(f"  -> frac: {feat}, phi={phi:.4g} (1 parameter; fp_mm phi is delta in mm)")
        bestr = None
        for alpha in (1, 3, 10, 30, 100, 300):
            cv = logo_cv(rows, lambda r, a=alpha: fit_reg(r, a), predict_reg)
            e = est / (1 + cv)
            s = (med_ape(e[is_mf], tr[is_mf]), med_ape(e[~is_mf], tr[~is_mf]), med_ape(e, tr))
            print(f"  reg alpha {alpha:5g} CV medAPE MF {s[0]:.2f} analytic {s[1]:.2f} pooled {s[2]:.2f}")
            if bestr is None or s[2] < bestr[0]:
                bestr = (s[2], alpha)
        art[var]["reg"] = fit_reg(rows, bestr[1])
        art[var]["reg"]["alpha"] = bestr[1]
        print(f"  -> reg alpha={bestr[1]}, coef", dict(zip(art[var]["reg"]["features"], np.round(art[var]["reg"]["coef"], 4))))
    art["_meta"] = {"fit_on": "MF3D dev 62 watertight + 35 procedural analytic shapes (set F), group-CV model selection", "n_params_frac": 1,
                    "n_params_reg": len(REG_FEATURES) + 1, "target": "est/truth - 1 of the A+C (AC) or C hull with the derived shell"}
    out.write_text(json.dumps(art, indent=1))


if __name__ == "__main__":
    main()
