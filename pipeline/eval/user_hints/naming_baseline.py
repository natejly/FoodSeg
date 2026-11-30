"""Baseline wrong-name AUROC on stored signals (NAMING_RUN_DESIGN s.5 point 5). CPU only.
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.naming_baseline
B0 = E1b's learned P(wrong) (dev out-of-fold GroupKFold(5) by category; held-out = model fit on all dev), plus its raw single signals."""
import json

import numpy as np
from sklearn.metrics import roc_auc_score

from eval.user_hints import e1b
from eval.user_hints.e1 import UH, eff, name_ok


def boot_auc(s, y, g, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    cats = sorted(set(g)); idx = {c: np.where(np.array(g) == c)[0] for c in cats}
    out = []
    for _ in range(n):
        ii = np.concatenate([idx[c] for c in rng.choice(cats, len(cats))])
        if 0 < y[ii].sum() < len(ii):
            out.append(roc_auc_score(y[ii], s[ii]))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def main():
    dev, held = e1b.split()
    e1b.add_signals(dev); e1b.add_signals(held)
    e1b.fit_pwrong(dev, held)
    res = {}
    for nm, recs in (("dev", dev), ("heldout", held)):
        y = np.array([float(not name_ok(r, r["name_v"])) for r in recs]); g = [r["cat"] for r in recs]
        sig = {"B0_learned_pwrong": [r["p_learn"] for r in recs], "vote_share": [1 - r["votes"] for r in recs],
               "fndds_margin": [-r["margin"] for r in recs], "density_fallback": [r["fallback"] for r in recs],
               "name_is_food": [float(eff(r["name_v"]) == "food") for r in recs]}
        res[nm] = dict(n=len(y), n_wrong=int(y.sum()), n_cat=len(set(g)))
        for k, v in sig.items():
            v = np.array(v, float)
            res[nm][k] = dict(auroc=float(roc_auc_score(y, v)), ci95_cat_boot=boot_auc(v, y, g))
    (UH / "naming" / "baseline_auroc.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
