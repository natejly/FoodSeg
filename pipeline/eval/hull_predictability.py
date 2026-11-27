"""How predictable is the hull excess on the DEV pool (MF3D dev 62 [+ analytic fit shapes F])? Variance explained by single features and by the fitted estimators.

    python -m eval.hull_predictability CSV_DIR [VAR=AC|C]

Excess y = est_d<VAR> / truth - 1. Prints per feature: Spearman rho, Pearson r^2 (MF3D dev; analytic F; pooled), leave-one-category-out R^2 for the
frozen-form estimators (frac: y = phi x fp_mm, reg: ridge) and the residual spread after each. Reads only dev / fit rows (never held-out, NV, H, S18).
"""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from eval import hull_fit as F
from eval.hull_common import err


def r2(y, p):
    return 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)


def main() -> None:
    d, var = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "AC")
    rows = F.pool(d, var)
    y = np.array([r[1] / r[2] - 1 for r in rows])
    mf = np.arange(len(rows)) < 62
    names = sorted(rows[0][0])
    print(f"== {var}: n MF3D dev {mf.sum()}, analytic F {(~mf).sum()}; excess % (MF dev) pcts 5/25/50/75/95:", np.percentile(100 * y[mf], [5, 25, 50, 75, 95]).round(1),
          "| analytic F:", np.percentile(100 * y[~mf], [5, 25, 50, 75, 95]).round(1))
    print(f"{'feature':16s} rho_MF  r2_MF  r2_anaF  r2_pooled")
    for n in names:
        x = np.array([r[0][n] for r in rows], float)
        if not np.isfinite(x).all() or x.std() == 0:
            continue
        c = lambda m: np.corrcoef(x[m], y[m])[0, 1] ** 2
        print(f"{n:16s} {spearmanr(x[mf], y[mf])[0]:+.2f}  {c(mf):.2f}   {c(~mf):.2f}    {c(np.ones(len(y), bool)):.2f}")
    for lab, fit, pred in (("frac fp_mm (1 par)", lambda r: F.fit_phi(r, "fp_mm"), lambda phi, r: F.predict_frac(r, "fp_mm", phi)),
                           ("reg ridge alpha 1", lambda r: F.fit_reg(r, 1.0), F.predict_reg)):
        cv = F.logo_cv(rows, fit, pred)
        print(f"LOCO-CV {lab}: R2 MF dev {r2(y[mf], cv[mf]):+.2f}, analytic F {r2(y[~mf], cv[~mf]):+.2f}, pooled {r2(y, cv):+.2f}; residual excess pcts (MF dev, 5/25/50/75/95)",
              np.percentile(100 * (y[mf] - cv[mf]), [5, 25, 50, 75, 95]).round(1))
    # the unobservable-zone volume as a bound: share of items where the hull volume in the band + deep interior exceeds the excess (trivially true), and how loose it is
    for n in ("fU_tot", "fU_b3", "fU_b2", "fU_b1"):
        x = np.array([r[0][n] for r in rows], float)
        print(f"bound check {n}: median excess/{n} on MF dev = {np.median(y[mf] / np.maximum(x[mf], 1e-9)):.3f} (excess is a fraction of {n}); all items excess <= {n}: {bool((y <= x).all())}")


if __name__ == "__main__":
    main()
