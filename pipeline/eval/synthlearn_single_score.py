"""Stage 'single': median APE of the geometric default vs a frozen learned model on a SINGLE-ITEM feature dir (MF3D held-out 63 / NV-3D clean 99,
eval.synthlearn_single_extract).  These sets are held-out transfer tests: scoring a checkpoint is a LOOK and needs --confirm-look.

    python -m eval.synthlearn_single_score --feats FEATS [FEATS ...]                      # geometric baselines only (sanity check, no model)
    python -m eval.synthlearn_single_score --feats FEATS --ckpt model.pkl --confirm-look [--gate-contact [CM2]] [--gate-kinds a,b] [--flag-width W | --flag-keep K] [--out s.json]

Rows: geometric baselines (v_r0 = all views + 0.7 mm shell, v_r2 = shell model, v_geo = shell model - hidden frac = the run_meal default of this path, v_stack,
chk_runmeal_new / _legacy = frozen run_meal numbers when present) and, with a checkpoint, the model ungated, gated (--gate-*; on isolated single items a contact gate
leaves every item on the geometric default by construction), and on the not-flagged subset (model vs geometric on the same items).  Metric: median APE, signed
median, mean APE, p90, share < 5 % (synth_learn.metrics.summarize) + scene-bootstrap CI of the median.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from synth_learn import learned_volume as LV
from synth_learn import metrics as M
from synth_learn.data import load

BASELINES = ("v_r0_ml", "v_r2_ml", "v_geo_ml", "v_stack_ml", "chk_runmeal_new_ml", "chk_runmeal_legacy_ml")


def row(name, est, gt, scene, B):
    est, gt = np.asarray(est, float), np.asarray(gt, float)
    ok = np.isfinite(est) & np.isfinite(gt)
    s = M.summarize(est[ok], gt[ok])
    if s.get("n"):
        s["med_ape_ci"] = M.med_ape_ci(est[ok], gt[ok], np.asarray(scene)[ok], B)[1:]
    return {"name": name, **s}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--feats", nargs="+", required=True)
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--confirm-look", action="store_true", help="required with --ckpt: held-out set, one look")
    ap.add_argument("--gate-contact", nargs="?", const=0.0, type=float, default=None)
    ap.add_argument("--gate-kinds", default=None)
    ap.add_argument("--flag-width", type=float, default=None)
    ap.add_argument("--flag-keep", type=float, default=None)
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.ckpt and not a.confirm_look:
        raise SystemExit("refusing: scoring a model on a held-out single-item set is a look; pass --confirm-look when the owner has said to")
    df, _ = load(a.feats)
    gt = df["lbl_gt_ml"].to_numpy(float)
    rows = [row(c, df[c], gt, df["scene"], a.B) for c in BASELINES if c in df]
    if a.ckpt:
        kinds = a.gate_kinds.split(",") if a.gate_kinds else None
        full = LV.apply(df, a.ckpt, flag_width=a.flag_width, flag_keep=a.flag_keep)
        rows.append(row("model_all", full["model_ml"], gt, df["scene"], a.B))
        if a.gate_contact is not None or kinds:
            g = LV.apply(df, a.ckpt, a.gate_contact, kinds, a.flag_width, a.flag_keep)
            rows.append(row(f"model_gated(contact>{a.gate_contact},kinds={kinds}) applied={int(g['applied'].sum())}/{len(g)}", g["learned_ml"], gt, df["scene"], a.B))
        if full.attrs["flag_width_thr"] is not None:
            keep = ~full["flag_uncertain"].to_numpy()
            rows.append(row(f"model_all | not flagged (kept {int(keep.sum())}/{len(keep)})", full["model_ml"][keep], gt[keep], df["scene"][keep], a.B))
            rows.append(row("geometric default | same not-flagged items", full["fallback_ml"][keep], gt[keep], df["scene"][keep], a.B))
    cols = ["name", "n", "med_ape", "bias", "mean_ape", "p90_ape", "f5", "med_ape_ci"]
    print(f"{len(df)} items / {df['scene'].nunique()} scenes from {a.feats}")
    for r in rows:
        ci = r.get("med_ape_ci")
        print(f"{r['name']:<60} n={r.get('n')} medAPE {100 * r.get('med_ape', float('nan')):6.2f}%  signed {100 * r.get('bias', float('nan')):+6.2f}%  "
              f"mean {100 * r.get('mean_ape', float('nan')):6.2f}%  p90 {100 * r.get('p90_ape', float('nan')):6.2f}%  <5% {100 * r.get('f5', float('nan')):5.1f}%"
              + (f"  CI [{100 * ci[0]:.2f}, {100 * ci[1]:.2f}]" if ci else ""))
    if a.out:
        Path(a.out).write_text(json.dumps({"feats": a.feats, "ckpt": a.ckpt, "rows": rows}, indent=1, default=float))
    return rows


if __name__ == "__main__":
    main()
