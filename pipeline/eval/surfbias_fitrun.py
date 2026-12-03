"""Driver of the pre-declared hidden / shell fix arms (docs/SURFACE_BIAS.md 0.7): CV on nightgen train, freeze, check on DEV-40.

    python -m eval.surfbias_fitrun --runs ROOT --train-tag ng --dev-tag f1 --out DIR [--rungs B,P,NP] [--freeze-only]

Writes DIR/cv.json, DIR/frozen.json (the selected models and constants, written BEFORE the DEV rows are read) and, unless --freeze-only, DIR/dev_check.md / dev_check.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import surfbias_agg as AG
from eval import surfbias_hfix as H

TIE = 0.3


def load(root: Path, tag: str, rungs: list[str]) -> dict[str, list[dict]]:
    return {r: AG.load_rows(root, tag, r) for r in rungs}


def pooled(rows_by: dict[str, list[dict]], carve_only=True) -> list[dict]:
    return [x for r, rs in rows_by.items() for x in rs if (H.is_carve(x) or not carve_only)]


def select(cv: dict, nparams: dict) -> str:
    best = min(cv, key=lambda m: cv[m]["ape_median"])
    ok = [m for m in cv if cv[m]["ape_median"] <= cv[best]["ape_median"] + TIE]
    return min(ok, key=lambda m: (nparams[m], cv[m]["ape_median"]))


def per_group(rows, v, key):
    grp: dict = {}
    for r, vv in zip(rows, v):
        k = (r["scene"], r.get("name")) if key == "name" else r["scene"]
        a = grp.setdefault(k, [0.0, 0.0])
        a[0] += vv
        a[1] += r["gt_ml"]
    return float(np.median([100 * abs(a - b) / b for a, b in grp.values() if b > 0]))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--train-tag", default="ng")
    ap.add_argument("--dev-tag", default="f1")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--freeze-only", action="store_true")
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    rungs = a.rungs.split(",")
    tr = pooled(load(a.runs, a.train_tag, rungs))
    n_scenes = len({r["scene"] for r in tr})
    cv = {}
    for m in H.H_MODELS:
        c = H.cv_h(tr, m)
        per = {rg: float(np.median(H.ape([x for x in tr if x["rung"] == rg], c["v"][[i for i, x in enumerate(tr) if x["rung"] == rg]]))) for rg in rungs}
        cv[m] = {"ape_median": c["ape_median"], "ape_mean": c["ape_mean"], "per_rung": per, "n_params": int(H.design_h(tr[:1], m).shape[1])}
    stock = float(np.median(H.ape(tr, np.array([x["v_final_ml"] for x in tr]))))
    sel = select(cv, {m: cv[m]["n_params"] for m in cv})
    th = H.fit_h(tr, sel)
    # shell given the chosen H: out-of-fold selection among Sscale / Soff / Ssig (+ keep)
    shell_cv = {}
    for name, spec in (("keep", None), ("Soff", ("off",)), ("Sscale", "scale"), ("Ssig", "sig")):
        v = np.array([x["v_final_ml"] for x in tr], float)
        for trf, te, idx in H.group_folds(tr, 5):
            thf = H.fit_h(trf, sel)
            if spec is None:
                v[idx] = H.v_after(te, thf, sel)
            elif spec == ("off",):
                v[idx] = H.v_after(te, thf, sel, spec)
            else:
                v[idx] = H.v_after(te, thf, sel, H.fit_shell(trf, thf, sel, spec))
        shell_cv[name] = float(np.median(H.ape(tr, v)))
    nsh = {"keep": 0, "Soff": 0, "Sscale": 1, "Ssig": 2}
    best = min(shell_cv, key=shell_cv.get)
    sel_sh = min([m for m in shell_cv if shell_cv[m] <= shell_cv[best] + TIE], key=lambda m: (nsh[m], shell_cv[m]))
    shell = None if sel_sh == "keep" else ("off",) if sel_sh == "Soff" else H.fit_shell(tr, th, sel, "scale" if sel_sh == "Sscale" else "sig")
    frozen = {"train_tag": a.train_tag, "n_train_items": len(tr), "n_train_scenes": n_scenes, "stock_train_ape_median": stock, "cv_h": cv, "H_model": sel, "theta_h": th.tolist(),
              "shell_cv": shell_cv, "shell_model": sel_sh, "shell_params": None if shell is None else list(shell)}
    (a.out / "cv.json").write_text(json.dumps(frozen, default=float, indent=1))
    (a.out / "frozen.json").write_text(json.dumps({k: frozen[k] for k in ("H_model", "theta_h", "shell_model", "shell_params")}, default=float))
    print("stock train APE", stock, "\nCV:", {m: round(c["ape_median"], 2) for m, c in cv.items()}, "\nselected H", sel, th, "\nshell CV", shell_cv, "->", sel_sh, shell)
    if a.freeze_only:
        return
    dev = load(a.runs, a.dev_tag, rungs)
    md = [f"### Frozen: H = {sel} theta = {np.round(th, 4).tolist()}, shell = {sel_sh} {None if shell is None else shell}",
          f"(fit on nightgen train: {len(tr)} carve items in {n_scenes} scenes, rungs {rungs} pooled; stock train APE {stock:.1f} %; CV out-of-fold median APE by H model: "
          + ", ".join(f"{m} {c['ape_median']:.1f}" for m, c in cv.items()) + "; shell CV " + ", ".join(f"{k} {v:.1f}" for k, v in shell_cv.items()) + ")\n"]
    js = {}
    for rg in rungs:
        rows = dev[rg]
        v = H.v_after(rows, th, sel, shell)
        ev = H.evaluate(rows, v, a.boot)
        js[rg] = {"all": ev}
        v0 = np.array([x["v_final_ml"] for x in rows])
        md.append(f"#### DEV-40 rung {rg}: {len(rows)} items ({sum(H.is_carve(x) for x in rows)} carve-path, fixed; the rest unchanged)")
        md.append(f"| arm | per-item APE | signed % | paired change | per-name APE | per-scan APE |\n|---|---|---|---|---|---|\n| stock | {AG.fmt(AG.boot_ci(H.ape(rows, v0), [x['scene'] for x in rows], np.median, a.boot))} | {AG.fmt(AG.boot_ci(100 * (v0 - np.array([x['gt_ml'] for x in rows])) / np.array([x['gt_ml'] for x in rows]), [x['scene'] for x in rows], np.median, a.boot))} | ref | {per_group(rows, v0, 'name'):.1f} | {per_group(rows, v0, 'scene'):.1f} |\n| fixed | {AG.fmt(ev['ape'])} | {AG.fmt(ev['signed'])} | {AG.fmt(ev['delta_ape'])} | {per_group(rows, v, 'name'):.1f} | {per_group(rows, v, 'scene'):.1f} |")
        after = H.component_after(rows, th, sel, shell)
        tb, ta = AG.table(rows, max(a.boot // 2, 200)), AG.table(after, max(a.boot // 2, 200))
        md.append("\ncomponent before -> after (median % of V_true): " + "; ".join(f"{c} {tb[c]['pct'][0]:.1f} -> {ta[c]['pct'][0]:.1f}" for c in ("top", "side", "hidden", "far", "shell", "hidden_model")) + "; groups: " + "; ".join(f"{g.split(' (')[0]} {tb['groups'][g][0]:.1f} -> {ta['groups'][g][0]:.1f}" for g in AG.GROUPS) + f"; total {tb['signed_pct'][0]:.1f} -> {ta['signed_pct'][0]:.1f}")
        js[rg]["components"] = {"before": {c: tb[c]["pct"][0] for c in AG.ORDER}, "after": {c: ta[c]["pct"][0] for c in AG.ORDER}}
        md.append("\n| stratum | n | stock APE | fixed APE | stock signed | fixed signed |\n|---|---|---|---|---|---|")
        for name, mk in AG.strata(rows).items():
            if name == "all" or mk.sum() < 5:
                continue
            idx = np.nonzero(mk)[0]
            sub = [rows[i] for i in idx]
            g = np.array([x["gt_ml"] for x in sub])
            md.append(f"| {name} | {len(sub)} | {np.median(H.ape(sub, v0[idx])):.1f} | {np.median(H.ape(sub, v[idx])):.1f} | {np.median(100 * (v0[idx] - g) / g):.1f} | {np.median(100 * (v[idx] - g) / g):.1f} |")
        md.append("")
    (a.out / "dev_check.md").write_text("\n".join(md) + "\n")
    (a.out / "dev_check.json").write_text(json.dumps(js, default=float))
    print("\n".join(md))


if __name__ == "__main__":
    main()
