"""Re-compute the amodal hidden-column add through foodscan.amodal_fill on a prep root and compare with the training-code rows.

    python -m eval.synth_hidden_repro CKPT PREP_ROOT SYNTH_SPLIT_DIR ROWS.json OUT.json
PREP_ROOT = eval.sam3d_synth_prep root (scans/<scene>/{lift.npz,result.json}); ROWS.json = amodal.heldout rows (added_ml per (scene, id)).
OUT.json rows: scene, id, name, kind (density_table.infer_kind), added_new, added_rows, plus max |new - rows| printed.
"""
import json
import sys
from pathlib import Path

import numpy as np

from foodscan.amodal_fill import hidden_added_ml, load_model
from foodscan.density_table import infer_kind
from foodscan.volume import Plane


def main():
    ck, root, sdir, rows_f, out = sys.argv[1:6]; root, sdir = Path(root), Path(sdir)
    ref = {(r["scene"], r["id"]): r for r in json.load(open(rows_f))}; model = load_model(ck); R = []
    for sc in sorted({k[0] for k in ref}):
        cl = root / "scans" / sc
        res = json.loads((cl / "result.json").read_text()); lz = np.load(cl / "lift.npz")
        pl = Plane(np.array(res["plane_normal"]), res["plane_d"])
        ids = [i for (s, i) in ref if s == sc]
        add = hidden_added_ml(lz["xyz"], lz["lift_label"].astype(int), pl, ids, model)
        for i in ids:
            r = ref[(sc, i)]; R.append(dict(scene=sc, id=i, name=r["name"], kind=infer_kind(r["name"])[0], added_new=add[i], added_rows=r["added_ml"]))
    d = np.array([abs(r["added_new"] - r["added_rows"]) for r in R])
    print(f"n={len(R)} max|new-rows|={d.max():.5f} mL, items differing >1e-3: {(d > 1e-3).sum()}")
    json.dump(R, open(out, "w"))


if __name__ == "__main__":
    main()
