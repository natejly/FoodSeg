"""One-shot scoring of the FROZEN amodal model (results/sam3d_synth/v3/amodal_frozen.json) on nvpilot_v4_test.

    python -m amodal.heldout MODEL_PT FEAT_TEST.npz ORACLE_TEST_DIR [FEAT_NOVEL.npz ORACLE_NOVEL_DIR] OUT.md
No selection of anything happens here: thr / kcal come from the checkpoint. Tables via amodal.report.tables, plus bootstrap CIs.
"""
import json
import sys

import numpy as np
import torch

from amodal.report import join, tables
from amodal.train import UNet, dev, predict, tens


def rows_for(models, ck, D):
    P = predict(models, tens(D), ck["kcal"])[ck["thr"]]; va, ad, au, ao = P
    return [dict(scene=str(D["scene"][k]), id=int(D["id"][k]), name=str(D["name"][k]), source=str(D["source"][k]), gt_ml=float(D["gt_ml"][k]),
                 auto_ml=float(D["auto_ml"][k]), stk=float(D["stk"][k]), model_ml=float(va[k]), added_ml=float(ad[k]), hybrid_ml=float(D["auto_ml"][k] + ad[k]),
                 hybrid_ungated_ml=float(D["auto_ml"][k] + au[k]), hybrid_occl_ml=float(D["auto_ml"][k] + ao[k])) for k in range(len(va))]


def boot(rows, a, b, n=10000, seed=0, by_scene=True):
    """95% CI of median APE(a) - median APE(b); resample scenes (clusters) or items."""
    ape = lambda k: np.array([abs(r[k] / r["gt_ml"] - 1) * 100 for r in rows])               # noqa: E731
    A, B = ape(a), ape(b); rng = np.random.default_rng(seed); d = []
    sc = np.array([r["scene"] for r in rows]); us = np.unique(sc); idx = {s: np.where(sc == s)[0] for s in us}
    for _ in range(n):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))]) if by_scene else rng.integers(0, len(rows), len(rows))
        d.append(np.median(A[i]) - np.median(B[i]))
    return float(np.median(A) - np.median(B)), np.percentile(d, [2.5, 97.5]).tolist()


def section(title, rows):
    L = tables(title, rows, None, 1.0)
    subs = [("all", rows), ("stacked >=10%", [r for r in rows if r["stacked"]]), ("isolated", [r for r in rows if not r["stacked"]]), ("soft", [r for r in rows if r["soft"]]),
            ("rigid", [r for r in rows if not r["soft"]]), ("leafy excluded", [r for r in rows if not r["leafy"]])]
    L += [f"Bootstrap 95% CI (10000 resamples) of the difference in median APE, percentage points (negative = hybrid better). Scene-cluster resampling first, item-level in brackets.", "",
          "| subset | n | hybrid - p10 | hybrid - B2 auto |", "|---|---|---|---|"]
    for nm, sel in subs:
        if len(sel) < 3:
            continue
        c = []
        for k in ("p10", "auto_ml"):
            d, ci = boot(sel, "hybrid_ml", k); d2, ci2 = boot(sel, "hybrid_ml", k, by_scene=False)
            c.append(f"{d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] ([{ci2[0]:+.1f}, {ci2[1]:+.1f}])")
        L.append(f"| {nm} | {len(sel)} | {c[0]} | {c[1]} |")
    return L + [""]


def main():
    a = sys.argv[1:]; out = a[-1]; ck = torch.load(a[0], map_location=dev); models = []
    for s in ck["sds"]:
        m = UNet(c=ck["c"]).to(dev); m.load_state_dict(s); models.append(m)
    L = [f"Frozen checkpoint thr={ck['thr']} kcal={ck['kcal']:.6f} ({len(models)} nets)", ""]
    for name, feat, od in [("test", a[1], a[2])] + ([("novel", a[3], a[4])] if len(a) > 6 else []):
        D = {k: v for k, v in np.load(feat, allow_pickle=True).items()}
        rows = join(rows_for(models, ck, D), od); json.dump(rows, open(out + f".rows_{name}.json", "w"))
        L += section(f"v4 {name}", rows)
    open(out, "w").write("\n".join(L)); print("\n".join(L))


if __name__ == "__main__":
    main()
