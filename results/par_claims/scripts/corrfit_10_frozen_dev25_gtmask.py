"""corrfit claims audit, script 10: the premise check of CORRECTION_REFIT.md B.5 / B.8.1 ("the harm of the frozen stack is specific to the SAM-mask lift features, not to the plated
domain as such").  The SAM-mask figure (25 DEV scenes, 78 matched items, median 14.8 -> 17.9) and the GT-mask figure (40 DEV scenes, 121 items, 16.6 -> 13.4) are on DIFFERENT scene
sets.  DEV-25 is the first 25 scenes of the DEV-40 list (s901000-s901011 and s902000 ... s902024, the list of results/gsr/dev25).  Here the frozen stack (stack_sam_v2.pkl, correction
applied to the committed GT-mask feature rows) is scored on exactly those 25 scenes, on the other 15, and on plate rows.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_10_frozen_dev25_gtmask.py

Reads results/corrfit/dev_items.csv (GT masks, rung B, 119 pipeline features per item) and the shipped checkpoint (read through a stubbing unpickler: the file was pickled under numpy 2).
Writes results/par_claims/corrfit_recompute/10_frozen_dev25_gtmask.json.
"""
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

REPO = K.REPO
sys.path.insert(0, str(REPO / "pipeline" / "eval"))
sys.path.insert(0, str(REPO / "pipeline"))


class _Stub:
    def __init__(self, *a, **k):
        pass

    def __setstate__(self, s):
        self.s = s


class _U(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "numpy.random._pickle":
            return lambda *a, **k: _Stub()
        return super().find_class(module, name)


pickle.load = lambda f, *a, **k: _U(f).load()
import corrfit_fit as C  # noqa: E402

R = K.RES
dev = C.load_items(R / "corrfit/dev_items.csv")
dev25 = [f"s901{n:03d}" for n in range(12)] + [f"s9020{n:02d}" for n in (0, 1, 4, 5, 8, 9, 12, 13, 16, 17, 20, 21, 24)]
assert set(dev25) <= set(dev["scene"]), "DEV-25 scenes missing from the table"
fz = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT)
yh = fz.predict(dev)
out = {"dev25_scenes": dev25}
for tag, msk in (("DEV40", np.ones(len(dev), bool)), ("DEV25 (first 25 scenes)", dev["scene"].isin(dev25).to_numpy()), ("other 15 DEV scenes", ~dev["scene"].isin(dev25).to_numpy())):
    for scope in ("all", "plate"):
        m = msk & (np.ones(len(dev), bool) if scope == "all" else (dev["dish"] == "plate").to_numpy())
        sub = dev[m].reset_index(drop=True)
        A = {"none": K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], np.zeros(len(sub))), "frozen_old": K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], yh[m])}
        r = K.cluster_boot(A, sub["scene"], pairs=[("frozen_old", "none")], refs=())
        out[f"{tag} | {scope}"] = {"n_items": r["n_items"], "n_scenes": r["n_clusters"], "none": r["models"]["none"], "frozen_old": r["models"]["frozen_old"], "delta": r["pairs"]["frozen_old - none"]}
        e = out[f"{tag} | {scope}"]
        print(f"{tag:26s} {scope:5s} N {e['n_items']:3d}/{e['n_scenes']:2d} sc: none mean {e['none']['mean']:.1f} median {e['none']['median']:.1f} -> frozen_old mean {e['frozen_old']['mean']:.1f} median {e['frozen_old']['median']:.1f} | d mean {K.fmt_pair(e['delta'], 'mean', 1)} d median {K.fmt_pair(e['delta'], 'median', 1)}")
p = K.dump(out, "10_frozen_dev25_gtmask.json")
print("wrote", p)
