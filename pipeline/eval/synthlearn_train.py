"""CLI of the learned-volume pilot.  Run from pipeline/ with PYTHONPATH=.:  python -m eval.synthlearn_train <cmd> ...

  pilot --train DIR [DIR ...] --val DIR [DIR ...] --out OUT [--stages select,tab,lc,nn,cnn]   (all experiments; DIR = feature dir with features.csv + grids.npz)
  fit   --train DIR [DIR ...] --out CKPT_PREFIX [--selection OUT/selection.json --which best|best_clean | --base v_r2_ml --no-class --drop-amodal]
        -> CKPT_PREFIX.pkl (point + q10/q50/q90 + 10-member scene bag) and CKPT_PREFIX.json (spec, columns, sha256, train dirs, n items)
  score --ckpt CKPT_PREFIX.pkl --feats DIR [--out preds.csv]   (prints summary + breakdown vs GT; scoring a held-out set counts as ONE look: do not tune on it)
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import metrics as M
from synth_learn import train as T
from synth_learn.data import load
from synth_learn.model import Spec, fit_bundle, load_bundle, save_bundle


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pilot")
    p.add_argument("--train", nargs="+", required=True)
    p.add_argument("--val", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--stages", default="select,tab,lc,nn,cnn")
    p.add_argument("--reps", type=int, default=5)
    p.add_argument("--B", type=int, default=10000)
    p.add_argument("--epochs", type=int, default=60)
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--redo", action="store_true")
    z = sub.add_parser("freeze")
    z.add_argument("--train", nargs="+", required=True)
    z.add_argument("--val", nargs="*", default=[])
    z.add_argument("--with-val", action="store_true", help="also fit on the val dirs (default: train only)")
    z.add_argument("--selection", required=True)
    z.add_argument("--out", required=True)
    dc = sub.add_parser("decide")
    dc.add_argument("--run", required=True)
    lw = sub.add_parser("lowcmp")
    lw.add_argument("--std", nargs="+", required=True)
    lw.add_argument("--low", required=True)
    lw.add_argument("--selection", required=True)
    lw.add_argument("--out", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("--run", required=True)
    lk = sub.add_parser("look")
    lk.add_argument("--frozen", required=True)
    lk.add_argument("--name", required=True)
    lk.add_argument("--dir", default="")
    lk.add_argument("--out", required=True)
    lk.add_argument("--force", action="store_true")
    sc = sub.add_parser("score-final")
    sc.add_argument("--frozen", required=True)
    sc.add_argument("--sets", nargs="+", required=True, help="name=featdir ...; each set is scored once (marker file), --force counts a further look")
    sc.add_argument("--out", required=True)
    sc.add_argument("--force", action="store_true")
    sc.add_argument("--B", type=int, default=10000)
    f = sub.add_parser("fit")
    f.add_argument("--train", nargs="+", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--selection")
    f.add_argument("--which", default="best")
    f.add_argument("--base", default="v_stack_ml")
    f.add_argument("--no-class", action="store_true")
    f.add_argument("--drop-amodal", action="store_true")
    f.add_argument("--n-bag", type=int, default=10)
    s = sub.add_parser("score")
    s.add_argument("--ckpt", required=True)
    s.add_argument("--feats", nargs="+", required=True)
    s.add_argument("--out")
    a = ap.parse_args(argv)

    if a.cmd == "pilot":
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        df, g = load(a.train)
        dv, gv = load(a.val)
        print(f"train {len(df)} items / {df.scene.nunique()} scenes; val {len(dv)} items / {dv.scene.nunique()} scenes", flush=True)
        for st in a.stages.split(","):
            if (out / f".done_{st}").exists() and not a.redo:
                print("== stage", st, "already done (use --redo)", flush=True)
                continue
            print("== stage", st, flush=True)
            if st == "select":
                T.stage_select(df, dv, out)
            elif st == "tab":
                T.stage_tab(df, dv, out, B=a.B)
            elif st == "lc":
                T.stage_lc(df, dv, out, reps=a.reps)
            elif st == "nn":
                T.stage_nn(df, dv, out)
            elif st == "cnn":
                T.stage_cnn(df, g, dv, gv, out, seeds=a.seeds, epochs=a.epochs)
            else:
                sys.exit(f"unknown stage {st}")
            (out / f".done_{st}").write_text("ok\n")
    elif a.cmd == "decide":
        from synth_learn import final
        final.cnn_decision(a.run)
    elif a.cmd == "lowcmp":
        from synth_learn import lowcmp
        lowcmp.run(a.std, a.low, a.out, a.selection)
    elif a.cmd == "report":
        from synth_learn import report
        report.main(a.run)
    elif a.cmd == "look":
        from synth_learn import final
        sys.exit(0 if final.claim_look(a.frozen, a.name, a.dir, a.out, a.force) else 3)
    elif a.cmd == "freeze":
        from synth_learn import final
        final.freeze(a.train, a.selection, a.out, a.val, a.with_val)
    elif a.cmd == "score-final":
        from synth_learn import final
        final.score(a.frozen, dict(s.split("=", 1) for s in a.sets), a.out, a.force, a.B)
    elif a.cmd == "fit":
        df, _ = load(a.train)
        if a.selection:
            d = json.loads(Path(a.selection).read_text())[a.which]
            sp = Spec(**{k: d[k] for k in asdict(Spec())})
        else:
            sp = Spec(base=None if a.base == "direct" else a.base, use_class=not a.no_class, drop_amodal=a.drop_amodal)
        b = fit_bundle(sp, df, quantiles=T.QS, n_bag=a.n_bag)
        sha = save_bundle(b, a.out + ".pkl")
        Path(a.out + ".json").write_text(json.dumps({"spec": asdict(sp), "n_cols": len(b.cols), "cols": b.cols, "sha256": sha, "train_dirs": a.train, "n_items": len(df),
                                                     "n_scenes": int(df.scene.nunique())}, indent=1))
        print("saved", a.out + ".pkl", sha)
    else:
        b = load_bundle(a.ckpt)
        dv, _ = load(a.feats)
        pv = b.predict(dv)
        res = pd.DataFrame({"scene": dv["scene"], "item_id": dv["item_id"], "kind": dv["kind"], "gt_ml": dv["lbl_gt_ml"], "vol_ml": pv["vol"], "vol_bag_ml": pv.get("vol_bag"),
                            "q10_ml": pv.get("q10"), "q50_ml": pv.get("q50"), "q90_ml": pv.get("q90"), "width": pv.get("width"), "base_ml": pv["base"]})
        if a.out:
            res.to_csv(a.out, index=False)
        print(json.dumps({"point": M.summarize(pv["vol"], dv["lbl_gt_ml"]), "base": M.summarize(pv["base"], dv["lbl_gt_ml"]) if b.spec.base else None,
                          "ci_med_ape_B10000": M.med_ape_ci(pv["vol"], dv["lbl_gt_ml"], dv["scene"])}, indent=1))
        print(M.breakdown(dv, pv["vol"], "model").to_string(index=False))


if __name__ == "__main__":
    main()
