"""corrfit step 3 + 5: score frozen in-domain corrections under other sensing conditions and on external (segbench DEV / TEST) scenes.

    python corrfit_cond.py --main main_items.csv --recipe v1 --cond B=main_items.csv NP=np_items.csv ap70=ap70_items.csv NPap70=npap70_items.csv \
        --ext DEV40=dev_items.csv [--ext-test TEST29=test_items.csv] --out DIR

Models are fitted on TRAIN rows of --main (pipeline sensing, stock dish), selected on VAL (corrfit_fit.select_model, pre-declared rule), then applied unchanged to
(a) the held-out ('test' split) rows of every --cond table (the correction was fitted on biased geometry; does it still help once geometry changes?),
(b) --ext tables (all rows, any number of times) and (c) --ext-test (scored ONCE: selected model + none + frozen_old only).
External rows have no SPLIT shape kind, so 'kind'-based models see the unseen-kind fallback (global bias) there.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import corrfit_fit as C


def _tabs(specs):
    return {k: v for k, v in (s.split("=", 1) for s in specs or [])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--recipe", default="v1", help="v1 | v2 | pooled")
    ap.add_argument("--cond", nargs="*", help="NAME=items.csv, held-out rows under other conditions")
    ap.add_argument("--ext", nargs="*", help="NAME=items.csv external sets scored with all models")
    ap.add_argument("--ext-test", nargs="*", help="NAME=items.csv external sets scored once, selected model + none + frozen_old only")
    ap.add_argument("--models", default="none,bias_global,bias_kind,two_param,small_gbm,frozen_recipe_refit,frozen_old")
    ap.add_argument("--ckpt", default=C.DEFAULT_CKPT)
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    df = C.load_items(a.main)
    if a.recipe != "pooled":
        df = df[df["recipe"] == a.recipe].reset_index(drop=True)
    tr, va = C.split_df(df, "train"), C.split_df(df, "val")
    names = list(dict.fromkeys(["none"] + a.models.split(",")))
    fitted = {}
    for n in names:
        if n == "frozen_old":
            if Path(a.ckpt).exists():
                fitted[n], _ = C.fit_with_calibration(C.factory(n, ckpt=a.ckpt), tr, "cv")
        elif n == "small_gbm":
            fitted[n], _ = C.fit_with_calibration(C.factory(n, features=list(C.SMALL_FEATURES)), tr, "cv")
        else:
            fitted[n], _ = C.fit_with_calibration(C.factory(n), tr, "cv")
    bv = C.Boot(va["scene"], a.B, a.seed)
    val = C.score_models(va, {n: m.predict(va) for n, m in fitted.items()}, bv, "none")
    sel = C.select_model(val, [n for n in fitted if fitted[n].refit])["selected"]
    out = {"recipe": a.recipe, "selected": sel, "val": val, "n_train_scenes": int(tr["scene"].nunique()), "cond": {}, "ext": {}, "ext_test": {}}
    for k, p in _tabs(a.cond).items():
        d = C.load_items(p)
        d = d if a.recipe == "pooled" else d[d["recipe"] == a.recipe]
        d = C.split_df(d.reset_index(drop=True), "test")
        out["cond"][k] = C.score_models(d, {n: m.predict(d) for n, m in fitted.items()}, C.Boot(d["scene"], a.B, a.seed), "none")
    for k, p in _tabs(a.ext).items():
        d = C.load_items(p)
        out["ext"][k] = C.score_models(d, {n: m.predict(d) for n, m in fitted.items()}, C.Boot(d["scene"], a.B, a.seed), "none")
    keep = [n for n in dict.fromkeys(["none", sel, "frozen_old"]) if n in fitted]
    for k, p in _tabs(a.ext_test).items():
        d = C.load_items(p)
        out["ext_test"][k] = C.score_models(d, {n: fitted[n].predict(d) for n in keep}, C.Boot(d["scene"], a.B, a.seed), "none")
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / f"cond_{a.recipe}.json").write_text(json.dumps(C._jsonable(out), indent=1))
    lines = [f"# corrfit conditions, recipe {a.recipe}, selected {sel}", ""]
    for sect in ("cond", "ext", "ext_test"):
        for k, sc in out[sect].items():
            lines.append(C.score_table(sc, f"{sect}: {k}"))
    (o / f"cond_{a.recipe}.md").write_text("\n".join(lines))
    print("selected", sel, "wrote", o)


if __name__ == "__main__":
    main()
