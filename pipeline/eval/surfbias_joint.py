"""Joint-target unseen-volume model: predict hidden + far (and hidden + far-cavity) from inference-time features; docs/SURFACE_BIAS.md section 0.8.

    python -m eval.surfbias_joint --runs ROOT --train-tag ng2 --dev-tag f2 --far-items far_items.csv --out DIR [--freeze-only]

The unseen volume U = `hidden` + `far` components of the budget (mL; survivors that are not food and lie in the visual hull's blind spot, on either side of the 4 mm line).  A model X(x) of U from
features of the carve survivors, the views and the margin replaces the stock `frac` subtraction: V' = V_final + hidden_ml - clip(X, 0, 0.5 V_surv) (carve-path items; plane-closing items unchanged).
Columns (mL, parameters >= 0, one clearance / weight each; fp = footprint x 0.1, V = survivors volume, P = footprint perimeter):
  fp       footprint (the stock form)         conc  V (1 - min(conv, 1))      wedge  taper volume under the widest layer
  ov       V max(A_max / A_lowest_visible - 1, 0)   wfrac  V x (height of the widest layer / height)   ext  extrapolation of the visible wall slope to the support (excess of the survivors below the lowest visible layer)
  noview   V (1 - share of the 12 perimeter sectors seen from a camera below 40 deg)   minel  V x lowest camera elevation / 90   marg  P x h x carve margin
  fU3 / fUlow / audn   hull_excess unobservable fractions (band within 3 voxels, lowest third) x V and the unobservable downward face area
Models: stock (hidden_ml), scale (s x hidden_ml), fp, hc (fp, conc), ov (fp, ov, wfrac), ext (fp, ext), view (fp, noview, minel, marg), hull (fp, fU3, fUlow, audn), all (every column), two (two-stage:
logistic undercut classifier at the train 75th percentile of U / V, then `all` fitted per class).  Fit: Huber (0.10) of the relative error of U (bounded least squares, IRLS), folds grouped by food name.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import spearmanr

from eval import surfbias_agg as AG
from eval import surfbias_hfix as H

MODELS = ("stock", "scale", "fp", "hc", "ov", "ext", "view", "hull", "all", "two")
COLS = {"fp": ("fp",), "hc": ("fp", "conc"), "ov": ("fp", "ov", "wfrac"), "ext": ("fp", "ext"), "view": ("fp", "noview", "minel", "marg"), "hull": ("fp", "fU3", "fUlow", "audn"),
        "all": ("fp", "conc", "wedge", "ov", "wfrac", "ext", "noview", "minel", "marg", "fU3", "fUlow", "audn"), "scale": ("stock",)}
CLS_FEATS = ("conc", "ov", "wfrac", "noview", "minel", "fU3", "fUlow", "audn", "slope", "aspect")
TIE = 0.3


def f(r, k, d=0.0):
    v = r.get(k)
    return d if v is None else float(v)


def hid_stock(r):
    return -f(r, "hidden_model")


def unseen(r):
    return f(r, "hidden") + f(r, "far")


def cols(r: dict) -> dict[str, float]:
    V = f(r, "ft_v_ml")
    fpc = f(r, "footprint_surv_cm2")
    per = 2.0 * np.sqrt(np.pi * max(fpc, 0.0) * 1e-4)
    h = 1e-3 * f(r, "ft_h_mm")
    hf = r.get("hf") or {}
    return {"stock": hid_stock(r), "fp": 0.1 * fpc, "conc": V * (1.0 - min(f(r, "ft_conv", 1.0), 1.0)), "wedge": f(r, "ft_wedge_ml"),
            "ov": V * max(f(r, "ft_ov_ratio", 1.0) - 1.0, 0.0), "wfrac": V * f(r, "ft_wfrac"), "ext": f(r, "ft_extrap_ml"),
            "noview": V * (1.0 - f(r, "v_frac40", 0.5)), "minel": V * f(r, "v_minel", 30.0) / 90.0, "marg": per * h * 1e-3 * f(r, "margin_mm") * 1e6,
            "fU3": V * f(hf, "fU_b3"), "fUlow": V * f(hf, "fU_low"), "audn": 0.1 * f(hf, "au_dn_cm2"),
            "slope": f(r, "ft_slope_kv"), "aspect": f(r, "ft_h_mm") / max(np.sqrt(fpc * 100.0), 1.0)}


def design(rows, names):
    C = [cols(r) for r in rows]
    return np.array([[c[n] for n in names] for c in C]).reshape(len(rows), len(names))


def join_cavity(rows: list[dict], csv_path: Path) -> tuple[dict, float]:
    """cavity mL (c_cavity_dish + c_cavity_open of the FARFIX per-item table, masks gt) keyed by (rung, scene, id); join rate over the carve rows of the rungs the table has."""
    tab = {}
    for r in csv.DictReader(open(csv_path)):
        if r["masks"] == "gt" and r["path"] == "carve":
            tab[(r["rung"], r["scene"], int(r["item_id"]))] = float(r["c_cavity_dish"]) + float(r["c_cavity_open"])
    rungs = {k[0] for k in tab}
    cand = [x for x in rows if x["rung"] in rungs and H.is_carve(x)]
    hit = [x for x in cand if (x["rung"], x["scene"], x["id"]) in tab]
    return tab, len(hit) / max(len(cand), 1)


class Model:
    def __init__(self, name: str):
        self.name = name
        self.theta: dict = {}

    def fit(self, rows: list[dict], target=unseen):
        g = np.array([r["gt_ml"] for r in rows])
        y = np.array([target(r) for r in rows]) / g
        if self.name == "stock":
            return self
        if self.name == "two":
            u = np.array([target(r) for r in rows]) / g
            self.tau = float(np.percentile(u, 75))
            lab = (u > self.tau).astype(float)
            Z = np.array([[cols(r)[k] / max(f(r, "ft_v_ml"), 1e-9) if k in ("conc", "ov", "wfrac", "noview", "fU3", "fUlow") else cols(r)[k] for k in CLS_FEATS] for r in rows])
            self.mu, self.sd = Z.mean(0), Z.std(0) + 1e-9
            Zs = (Z - self.mu) / self.sd

            def nll(w):
                z = Zs @ w[:-1] + w[-1]
                return float(np.sum(np.logaddexp(0, z) - lab * z) + 1.0 * np.sum(w[:-1] ** 2))
            self.w = minimize(nll, np.zeros(Zs.shape[1] + 1), method="L-BFGS-B").x
            p = Zs @ self.w[:-1] + self.w[-1] > 0
            self.sub = {}
            for c in (0, 1):
                m = p == bool(c)
                if m.sum() < 8:
                    m = np.ones(len(rows), bool)
                X = design([r for r, k in zip(rows, m) if k], COLS["all"]) / g[m][:, None]
                self.sub[c] = H._irls(X, y[m], np.zeros(X.shape[1]), np.full(X.shape[1], np.inf))
            return self
        names = COLS[self.name]
        X = design(rows, names) / g[:, None]
        self.th = H._irls(X, y, np.zeros(X.shape[1]), np.full(X.shape[1], np.inf))
        return self

    def predict(self, rows: list[dict]) -> np.ndarray:
        if self.name == "stock":
            return np.array([hid_stock(r) for r in rows])
        if self.name == "two":
            Z = np.array([[cols(r)[k] / max(f(r, "ft_v_ml"), 1e-9) if k in ("conc", "ov", "wfrac", "noview", "fU3", "fUlow") else cols(r)[k] for k in CLS_FEATS] for r in rows])
            cls = ((Z - self.mu) / self.sd) @ self.w[:-1] + self.w[-1] > 0
            X = design(rows, COLS["all"])
            return np.where(cls, X @ self.sub[1], X @ self.sub[0])
        return design(rows, COLS[self.name]) @ self.th

    def n_params(self) -> int:
        if self.name == "stock":
            return 0
        return 2 * len(COLS["all"]) + len(CLS_FEATS) + 1 if self.name == "two" else len(COLS[self.name])

    def dump(self) -> dict:
        d = {"name": self.name}
        if self.name == "two":
            d.update(tau=self.tau, w=self.w.tolist(), mu=self.mu.tolist(), sd=self.sd.tolist(), sub={str(k): v.tolist() for k, v in self.sub.items()})
        elif self.name != "stock":
            d["theta"] = dict(zip(COLS[self.name], self.th.tolist()))
        return d


def metrics(rows, pred, target=unseen) -> dict:
    y = np.array([target(r) for r in rows])
    g = np.array([r["gt_ml"] for r in rows])
    e = np.abs(pred - y) / g * 100
    return {"n": len(rows), "median": float(np.median(e)), "p90": float(np.percentile(e, 90)), "mean": float(e.mean()), "signed": float(np.median((pred - y) / g * 100)),
            "spearman": float(spearmanr(pred, y).correlation)}


def cv_pred(rows, name, target=unseen, k=5) -> np.ndarray:
    pred = np.zeros(len(rows))
    for trf, te, idx in H.group_folds(rows, k):
        pred[idx] = Model(name).fit(trf, target).predict(te)
    return pred


def v_with(rows, X) -> np.ndarray:
    """V' = V_final + hidden_ml - clip(X, 0, 0.5 V_surv) on carve-path rows (X is aligned with `rows`; plane rows unchanged)."""
    out = np.array([r["v_final_ml"] for r in rows], float)
    for i, r in enumerate(rows):
        if H.is_carve(r):
            out[i] += hid_stock(r) - float(np.clip(X[i], 0.0, 0.5 * f(r, "ft_v_ml")))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--train-tag", default="ng2")
    ap.add_argument("--dev-tag", default="f2")
    ap.add_argument("--far-items", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--freeze-only", action="store_true")
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    rungs = a.rungs.split(",")
    tr = [x for rg in rungs for x in AG.load_rows(a.runs, a.train_tag, rg) if H.is_carve(x)]
    cvm = {}
    for m in MODELS:
        p = cv_pred(tr, m)
        cvm[m] = {**metrics(tr, p), "n_params": Model(m).n_params()}
    best = min(cvm, key=lambda m: cvm[m]["mean"])
    sel = min([m for m in cvm if cvm[m]["mean"] <= cvm[best]["mean"] + TIE], key=lambda m: (cvm[m]["n_params"], cvm[m]["mean"]))
    model = Model(sel).fit(tr)
    frozen = {"train_tag": a.train_tag, "n_train": len(tr), "n_scenes": len({x["scene"] for x in tr}), "cv": cvm, "selected": sel, "model": model.dump()}
    (a.out / "joint_cv.json").write_text(json.dumps(frozen, indent=1, default=float))
    print("CV (mean / median / p90 abs err of U, % of V):", {m: (round(c["mean"], 2), round(c["median"], 2), round(c["p90"], 2)) for m, c in cvm.items()}, "\nselected:", sel, model.dump())
    if a.freeze_only:
        return
    dev = {rg: [x for x in AG.load_rows(a.runs, a.dev_tag, rg) if H.is_carve(x)] for rg in rungs}
    allrows = {rg: AG.load_rows(a.runs, a.dev_tag, rg) for rg in rungs}
    tab, jr = (None, None)
    if a.far_items:
        flat = [x for rg in rungs for x in allrows[rg]]
        tab, jr = join_cavity(flat, a.far_items)
    models = {m: Model(m).fit(tr) for m in MODELS}
    js, md = {"selected": sel, "join_rate": jr}, [f"### Frozen joint model: {sel} (nightgen train {len(tr)} carve items, {frozen['n_scenes']} scenes); far-items join rate over DEV carve rows at B / NP: {None if jr is None else round(jr, 3)}\n"]
    for tname in ("T1 = hidden + far", "T2 = hidden + far cavity (FARFIX)"):
        if tname.startswith("T2") and tab is None:
            continue
        rg_t = [rg for rg in rungs if not tname.startswith("T2") or rg in {k[0] for k in tab}]
        md.append(f"#### target {tname}: out-of-sample error of the predicted unseen volume on DEV-40, % of V_true (median / p90 / mean abs error, signed median, Spearman)")
        md.append("| model | " + " | ".join(f"{rg}: n: med / p90 / mean / signed / rho" for rg in rg_t) + " |\n|---|" + "---|" * len(rg_t))
        for m in MODELS:
            cells = []
            for rg in rg_t:
                rows = dev[rg]
                if tname.startswith("T2"):
                    rows = [x for x in rows if (rg, x["scene"], x["id"]) in tab]
                    tgt = lambda r, rg=rg: f(r, "hidden") + tab[(rg, r["scene"], r["id"])]          # noqa: E731
                else:
                    tgt = unseen
                mt = metrics(rows, models[m].predict(rows), tgt)
                js[f"{tname[:2]}/{m}/{rg}"] = mt
                cells.append(f"{mt['n']}: {mt['median']:.1f} / {mt['p90']:.1f} / {mt['mean']:.1f} / {mt['signed']:+.1f} / {mt['spearman']:.2f}")
            md.append(f"| {m}{' (frozen)' if m == sel else ''} | " + " | ".join(cells) + " |")
        md.append("paired change of the frozen model's abs error vs stock (percentage points of V_true; mean over items, scene-clustered 95 % CI): " + "; ".join(
            f"{rg}: " + AG.fmt(AG.boot_ci(*_paired_err(dev[rg], models[sel], models['stock'], tab if tname.startswith('T2') else None, rg), np.mean, a.boot), 2) for rg in rg_t))
        md.append("")
    md.append("#### per-item APE with the unseen-volume model replacing `frac` (carve-path items; plane items unchanged), paired vs stock, scene-clustered 95 % CI\n")
    md.append("| rung | model | per-item APE stock -> model | paired change | signed % stock -> model | per-scan APE | top-10 far items: share of far mass removed by the extra subtraction |\n|---|---|---|---|---|---|---|")
    verdict = {}
    for rg in rungs:
        rows = allrows[rg]
        carve_idx = [i for i, x in enumerate(rows) if H.is_carve(x)]
        far = np.array([f(rows[i], "far") for i in carve_idx])
        top = np.argsort(-far)[:10]
        for m in ("scale", sel) if sel != "scale" else ("scale",):
            X = np.zeros(len(rows))
            X[carve_idx] = models[m].predict([rows[i] for i in carve_idx])
            v = v_with(rows, X)
            ev = H.evaluate(rows, v, a.boot)
            v0 = np.array([x["v_final_ml"] for x in rows])
            gt = np.array([x["gt_ml"] for x in rows])
            removed = float(sum(max(X[carve_idx[i]] - hid_stock(rows[carve_idx[i]]), 0.0) for i in top) / max(far[top].sum(), 1e-9))
            js[f"ape/{m}/{rg}"] = {**ev, "removed_top10": removed, "top10_far_ml": float(far[top].sum())}
            verdict.setdefault(m, {})[rg] = ev["delta_ape"]
            md.append(f"| {rg} | {m} | {np.median(H.ape(rows, v0)):.1f} -> {ev['ape'][0]:.1f} [{ev['ape'][1]:.1f}, {ev['ape'][2]:.1f}] | {AG.fmt(ev['delta_ape'])} | {np.median(100 * (v0 - gt) / gt):.1f} -> {ev['signed'][0]:.1f} | {H_per_scan(rows, v):.1f} | {removed * 100:.0f} % of {far[top].sum():.0f} mL |")
    md.append("\ncompensation rule (improvement at >= 2 of 3 rungs with the CI excluding 0 and no rung significantly worse; else a compensation): " + "; ".join(
        f"{m}: " + ", ".join(f"{rg} {'better' if v[2] < 0 else 'worse' if v[1] > 0 else 'ns'}" for rg, v in vv.items()) for m, vv in verdict.items()))
    (a.out / "joint_dev.md").write_text("\n".join(md) + "\n")
    (a.out / "joint_dev.json").write_text(json.dumps(js, default=float, indent=1))
    print("\n".join(md))


def _paired_err(rows, m, s0, tab, rg):
    if tab is not None:
        rows = [x for x in rows if (rg, x["scene"], x["id"]) in tab]
        tgt = np.array([f(x, "hidden") + tab[(rg, x["scene"], x["id"])] for x in rows])
    else:
        tgt = np.array([unseen(x) for x in rows])
    g = np.array([x["gt_ml"] for x in rows])
    d = (np.abs(m.predict(rows) - tgt) - np.abs(s0.predict(rows) - tgt)) / g * 100
    return d, [x["scene"] for x in rows]


def H_per_scan(rows, v) -> float:
    grp: dict = {}
    for r, vv in zip(rows, v):
        a = grp.setdefault(r["scene"], [0.0, 0.0])
        a[0] += vv
        a[1] += r["gt_ml"]
    return float(np.median([100 * abs(a - b) / b for a, b in grp.values() if b > 0]))


if __name__ == "__main__":
    main()
