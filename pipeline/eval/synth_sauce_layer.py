"""Sauce / topping as a thin layer: V = A_obs x t, t fitted on v3 TRAIN items only (cluster; reads amodal feat_*.npz).

    python synth_sauce_layer.py FEAT_DIR_V3 FEAT_V4_TEST.npz OUT.json
Class = foodscan.density_table.infer_kind(name) == 'topping' (the pipeline's own name rule; no GT class). A_obs = observed item footprint (3 mm cells,
amodal.features channel 2). Fit: t = median(gt_ml / A_obs) over train topping-kind items (1 parameter). Reports, for val/test/v4 topping-kind items,
APE of B2 auto (auto_ml), of A_obs x t, and of min(auto, A_obs x t_cap) with t_cap = 90th percentile of the train gt_ml / A_obs (1 more parameter).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.density_table import infer_kind  # noqa: E402

CELL = 0.003


def load(f):
    z = np.load(f, allow_pickle=True)
    return dict(name=z["name"], gt=z["gt_ml"].astype(float), auto=z["auto_ml"].astype(float), area=(z["x"][:, 2] > 0.5).sum((1, 2)) * CELL ** 2 * 1e6,
                scene=z["scene"], id=z["id"], source=z["source"])


def kinds(D):
    return np.array([infer_kind(str(n))[0] for n in D["name"]])


def main():
    d3, f4, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    T = load(d3 / "feat_train.npz"); kt = kinds(T); m = (kt == "topping") & (T["gt"] > 1)
    r = T["gt"][m] / (T["area"][m] / 100.0)                 # mL per cm^2 = cm thickness
    t_med, t_p90 = float(np.median(r)), float(np.percentile(r, 90))
    res = dict(n_train_topping=int(m.sum()), t_med_mm=10 * t_med, t_p90_mm=10 * t_p90, sets={})
    for nm, f in (("v3_val", d3 / "feat_val.npz"), ("v3_test", d3 / "feat_test.npz"), ("v4_test", f4)):
        D = load(f); k = kinds(D); s = (k == "topping") & (D["gt"] > 1) & np.isfinite(D["auto"]); layer = D["area"] / 100.0 * t_med
        est = {"auto": D["auto"], "layer": layer, "min(auto,layer_p90)": np.minimum(D["auto"], D["area"] / 100.0 * t_p90)}
        res["sets"][nm] = dict(n=int(s.sum()), **{c: dict(med_ape=float(np.median(np.abs(e[s] / D["gt"][s] - 1) * 100)), med_signed=float(np.median((e[s] / D["gt"][s] - 1) * 100)))
                                                 for c, e in est.items()}, rows=[dict(scene=str(a), id=int(b), name=str(c), gt=float(g), auto=float(au), layer=float(ly)) for a, b, c, g, au, ly in
                                                                             zip(D["scene"][s], D["id"][s], D["name"][s], D["gt"][s], D["auto"][s], layer[s])])
    json.dump(res, open(out, "w"), indent=1); print(json.dumps({k: v for k, v in res.items() if k != "sets"}), {k: {c: v[c] for c in v if c != "rows"} for k, v in res["sets"].items()})


if __name__ == "__main__":
    main()
