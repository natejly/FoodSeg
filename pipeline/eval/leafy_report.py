"""Leafy / porous items in the synth eval: mass APE, GT packing fraction, non-GT porosity detector, solid vs envelope volume APE.

    python pipeline/eval/leafy_report.py            # reads results/sam3d_synth/v3/{rows_B2_*.json,leafy/*}, writes results/sam3d_synth/v3/leafy.md
Features come from eval/leafy_feats.py (run on the cluster); density lookups are read-only calls into foodscan.density_table.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from pipeline.foodscan.density_table import estimate_mass, infer_kind, lookup  # noqa: E402

# leafy = procedural_leaves source or a leaf-kind name (infer_kind == "leaf"); not name substrings ("salad-beef-strip", sushi rolls are not leafy)

V3 = ROOT / "results/sam3d_synth/v3"; LD = V3 / "leafy"
FEATS = ["rough", "ml_spread", "hstd", "pts_per_cell", "fill", "carve_plane", "occ", "area_cm2", "hmean"]
J = lambda p: json.loads(Path(p).read_text())  # noqa: E731


def stats(pred, gt):
    pred, gt = np.asarray(pred, float), np.asarray(gt, float); m = np.isfinite(pred) & (gt > 0)
    if m.sum() == 0:
        return "-"
    e = 100 * (pred[m] / gt[m] - 1)
    return f"{np.median(abs(e)):.1f} | {np.mean(abs(e)):.1f} | {np.median(e):+.1f} | {e.mean():+.1f} | {100 * (pred[m].sum() / gt[m].sum() - 1):+.1f}"


def tab(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def load_rows(rows, gt_items, feats, split_of):
    out = []
    for r in rows:
        k = f"{r['scene']}:{r['item']}"
        gi = next((i for i in gt_items.get(f"{r['split']}/{r['scene']}", []) if i["id"] == r["item"]), None)
        if gi is None or r["off_container"] or r["gt_ml"] <= 1:
            continue
        r = dict(r); r["leafy"] = r["source"] == "procedural_leaves" or infer_kind(r["name"])[0] == "leaf"; r["mass_stored"] = gi["mass_g"]; r["dens_gt"] = gi["density_g_ml"] or np.nan
        r["pack"] = r["gt_ml"] / r["gt_env_ml"] if r["gt_env_ml"] else np.nan
        r["mass_gt"] = gi["mass_g"]    # corrected GT (leaf stacks: envelope x bulk density), see section 0
        v = r.get("auto1.0_ml"); r["vol_auto"] = v if v is not None and np.isfinite(v) else r["env_ml"]; r["vol_plane"] = r["env_ml"]
        kind, _ = infer_kind(r["name"]); r["tkind"] = kind; r["bulk"] = lookup(r["name"], kind)[0]
        r["mass_auto"] = r["vol_auto"] * r["bulk"]; r["mass_plane"] = r["vol_plane"] * r["bulk"]
        r["mass_mf3d"] = estimate_mass(r["name"], r["kind"], r["vol_auto"])["mass_g"]
        r.update({k_: feats.get(k, {}).get(k_, np.nan) for k_ in FEATS}); r["has_f"] = k in feats
        out.append(r)
    return out


def main():
    gti = J(LD / "gt_items.json")
    vt = load_rows([x for s in ("val", "test") for x in J(V3 / f"rows_B2_{s}.json")], gti, J(LD / "feats_valtest.json"), None)
    tr = load_rows([x for p in sorted(glob.glob(str(LD / "rows_train_tr*.json"))) for x in J(p)], gti, J(LD / "feats_train.json"), None)
    old = {(Path(d["scan"]).name, d["id"]): d["mass_g"][0] for d in map(json.loads, (LD / "patch_leaf_mass.jsonl").read_text().splitlines())}
    for r in vt:
        r["mass_old"] = old.get((r["scene"], r["item"]), r["mass_gt"])
    L = ["# Leafy greens and porous foods in the synthetic eval (nvpilot_v3 val+test, B2 rows)", "",
         f"n = {len(vt)} items (true volume > 1 mL, on the container); leafy = {sum(r['leafy'] for r in vt)} (source procedural_leaves or `infer_kind(name) == 'leaf'`; "
         "the earlier name-substring list also caught 5-7 nv3d sushi-roll / beef-strip 'salad' items). Train rows for the detector: %d. GT mass here is the CORRECTED mass (section 0)." % len(tr), ""]
    L += ["## Summary (numbers from the tables below)", "",
          "- GT leaf mass was ~6x too small (solid x bulk density); fixed in synth and patched in all existing nvpilot_v3 gt.json. Leafy mass APE (auto carve x bulk): +475 % median before, 48 % after (signed -48 %: the carve under-measures the envelope); all-items mean APE 90 % -> 50 %.",
          "- Mass APE after the fix: all 37.0 median / 49.8 mean, leafy 48.1 / 48.6, non-leafy 36.2 / 49.9 (auto carve); plane volume is slightly better (leafy 43.0, all 34.8). The mf3d estimate_mass leaf rule is worse on leafy here (70.7, signed -70.7).",
          "- Packing fraction: leafy greens median 0.095 (0.04-0.12 per category), procedural piles/liquids ~1.0, nv3d scans 0.4-0.8, thin sauces/toppings 0.16-0.33.",
          "- Non-GT scan detector is weak (single-feature AUC <= ~0.72, logistic precision/recall ~0.3 on val+test); the name signal (`infer_kind == 'leaf'`) is 1.00/1.00 here. Use the name.",
          "- Headline: mass APE plus envelope-volume APE (leafy 39 % vs 540 % for solid volume); solid-volume APE only for non-porous items.",
          "- bulk_density.csv leafy rows are sensible (lettuce 0.199, mixed greens 0.118, spinach 0.127, kale 0.089; USDA cup weights); no row proposed.", ""]
    G = [("all", vt), ("leafy", [r for r in vt if r["leafy"]]), ("non-leafy", [r for r in vt if not r["leafy"]])]
    H = ["subset", "n", "median APE %", "mean APE %", "median signed %", "mean signed %", "total bias %"]

    # --- 0 generator finding
    pl = [r for r in vt if r["leafy"]]
    L += ["## 0. GT mass bug (fixed)", "",
          "Procedural leaves are 0.6 mm cloth sheets with `density_g_ml = density_for(name, 'leaves')` (as-served bulk density, air included). The generator stored "
          "`mass_g = solid sheet volume x bulk density`, about 1/6 of the physical value. Fixed in `synth/itemstats.py` (`density.bulk_envelope_mass`: leaf stacks get "
          "`mass_g = volume_envelope_ml x density`, `mass_source = density_envelope`); kale's generator density 0.20 (unsourced) is now 0.089 (USDA SR 168421, = data/density/bulk_density.csv). "
          "Existing nvpilot_v3 gt.json were patched in place by `synth/patch_leaf_mass.py` (backup `gt.json.bak_mass`, log `leafy/patch_leaf_mass.jsonl`): "
          f"{len(old)} items. On the {len(pl)} val+test leaf items median mass went {np.median([r['mass_old'] for r in pl]):.1f} g -> {np.median([r['mass_gt'] for r in pl]):.1f} g (median GT envelope "
          f"{np.median([r['gt_env_ml'] for r in pl]):.0f} mL). assets.py is not involved: `density_outlier` only covers the nv3d scans (dataset weight scaled by s^3). Toppings and sauces keep solid x density "
          "(their GT envelope also counts the dish bowl under a thin layer, so envelope x density would inflate them).", ""]

    # --- 1 mass
    L += ["## 1. Mass APE (predicted volume x bulk density from `density_table.lookup(name, infer_kind(name))`)", "",
          "Volume source: auto carve (`auto1.0_ml`, plane envelope fallback when missing). `plane` = plane envelope (`env_ml`). `mf3d estimate_mass` = the mf3d mass step as shipped (leaf kind: solid-material rule) on the auto-carve volume. Columns are APE vs the GT named in each heading.", ""]
    for title, gtk in (("vs corrected GT mass", "mass_gt"), ("vs OLD (pre-fix) GT mass, for reference", "mass_old")):
        rows_ = []
        for nm, s in G:
            for lab, k in (("auto carve x bulk", "mass_auto"), ("plane x bulk", "mass_plane"), ("mf3d estimate_mass", "mass_mf3d")):
                rows_.append([nm, len(s), lab] + stats([r[k] for r in s], [r[gtk] for r in s]).split(" | "))
        L += [f"### {title}", "", tab(["subset", "n", "predictor"] + H[2:], rows_), ""]
    rows_ = []
    for nm, s in G:
        rows_.append([nm, len(s), "solid vol (auto carve) vs gt_ml"] + stats([r["vol_auto"] for r in s], [r["gt_ml"] for r in s]).split(" | "))
        rows_.append([nm, len(s), "envelope vol (auto carve) vs gt_env_ml"] + stats([r["vol_auto"] for r in s], [r["gt_env_ml"] for r in s]).split(" | "))
        rows_.append([nm, len(s), "solid vol (plane) vs gt_ml"] + stats([r["vol_plane"] for r in s], [r["gt_ml"] for r in s]).split(" | "))
        rows_.append([nm, len(s), "envelope vol (plane) vs gt_env_ml"] + stats([r["vol_plane"] for r in s], [r["gt_env_ml"] for r in s]).split(" | "))
    L += ["## 4. Volume APE: solid vs envelope target", "", tab(["subset", "n", "metric"] + H[2:], rows_), ""]

    # --- bulk density table check
    L += ["## 1b. Bulk density entries for the leafy names (read-only check of data/density/bulk_density.csv)", ""]
    names = sorted({r["name"] for r in vt if r["leafy"]}); rows_ = []
    for n in names:
        k, how = infer_kind(n); b, src, conf = lookup(n, k)
        gtd = np.nanmedian([r["dens_gt"] for r in vt if r["name"] == n] or [np.nan])
        rows_.append([n, k, how, f"{b:.3f}", f"{gtd:.2f}", f"{conf:.2f}", src[:60]])
    L += [tab(["name", "kind", "how", "table bulk g/mL", "generator g/mL", "conf", "source"], rows_), ""]

    # --- 2 packing fraction
    allp = {}
    for k, its in gti.items():
        for i in its:
            if i["volume_envelope_ml"] and i["volume_ml"] > 1 and not i["off_container"]:
                allp.setdefault(i["category"] if i["source"] != "nv3d" else "(nv3d) " + i["category"], []).append(i["volume_ml"] / i["volume_envelope_ml"])
    rows_ = [[c, len(v), f"{np.median(v):.2f}", f"{np.percentile(v, 10):.2f}", f"{np.percentile(v, 90):.2f}"] for c, v in sorted(allp.items(), key=lambda kv: np.median(kv[1]))]
    pf = np.array([r["pack"] for r in vt]); lf = np.array([r["leafy"] for r in vt])
    L += ["## 2. GT packing fraction = solid volume (`volume_ml`) / GT envelope (`volume_envelope_ml`, the height map under the GT top surface to the contact/underside), train+val+test", "",
          f"val+test: leafy median {np.median(pf[lf]):.3f} (range {pf[lf].min():.3f}-{pf[lf].max():.3f}, n={lf.sum()}); non-leafy median {np.median(pf[~lf]):.2f} "
          f"(p10 {np.percentile(pf[~lf], 10):.2f}, p90 {np.percentile(pf[~lf], 90):.2f}, n={(~lf).sum()}). Non-leafy items with packing < 0.3: {int((pf[~lf] < 0.3).sum())}.", "",
          tab(["category", "n", "median", "p10", "p90"], rows_), ""]

    # --- 3 detector
    def XY(rs):
        rs = [r for r in rs if r["has_f"]]
        X = np.array([[r[f] for f in FEATS] for r in rs], float); X = np.nan_to_num(X, nan=np.nanmedian(X, 0)[None].repeat(len(X), 0)[0] if False else 0.0)
        return rs, X, np.array([r["source"] == "procedural_leaves" for r in rs])
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.preprocessing import StandardScaler
    trs, Xt, yt = XY(tr); vs, Xv, yv = XY(vt)
    # extra non-GT features available from the rows: carve-vs-plane disagreement
    L += [f"## 3. Non-GT porosity detector. Label = item is a procedural leaf stack (GT packing median 0.09; the other packing < 0.3 items are sauces / toppings, not porous) (train {int(yt.sum())}/{len(yt)} positive, val+test {int(yv.sum())}/{len(yv)}).", ""]
    rows_ = []; best = {}
    for j, f in enumerate(FEATS):
        a = roc_auc_score(yt, Xt[:, j]); sgn = 1 if a >= 0.5 else -1
        ths = np.unique(Xt[:, j]); sc = [(2 * ((p := ((sgn * Xt[:, j]) >= sgn * t)) & yt).sum() / max(p.sum() + yt.sum(), 1), t) for t in ths]
        f1, t = max(sc); best[f] = (sgn, t)
        p = (sgn * Xv[:, j]) >= sgn * t; tp = (p & yv).sum()
        rows_.append([f, f"{max(a, 1 - a):.3f}", f"{'>=' if sgn > 0 else '<='} {t:.3g}", f"{f1:.2f}", f"{tp / max(p.sum(), 1):.2f}", f"{tp / max(yv.sum(), 1):.2f}", f"{roc_auc_score(yv, Xv[:, j]) if sgn > 0 else 1 - roc_auc_score(yv, Xv[:, j]):.3f}"])
    L += ["Single features (threshold maximises F1 on train; AUC oriented):", "", tab(["feature", "train AUC", "rule", "train F1", "val+test precision", "val+test recall", "val+test AUC"], rows_), ""]
    sc = StandardScaler().fit(Xt); lr = LogisticRegression(class_weight="balanced", C=1.0, max_iter=2000).fit(sc.transform(Xt), yt)
    pt = lr.predict_proba(sc.transform(Xt))[:, 1]; pv = lr.predict_proba(sc.transform(Xv))[:, 1]
    ths = np.linspace(0.05, 0.95, 91); t = max(ths, key=lambda t: 2 * ((pt >= t) & yt).sum() / max((pt >= t).sum() + yt.sum(), 1))
    pr = pv >= t; tp = (pr & yv).sum()
    name_pred = np.array([r["tkind"] == "leaf" for r in vs]); tpn = (name_pred & yv).sum()
    L += [f"Logistic regression on all {len(FEATS)} features (standardised, balanced, threshold {t:.2f} = train-F1 optimum): train AUC {roc_auc_score(yt, pt):.3f}; "
          f"val+test AUC {roc_auc_score(yv, pv):.3f}, precision {tp / max(pr.sum(), 1):.2f}, recall {tp / max(yv.sum(), 1):.2f} (flagged {int(pr.sum())}, true {int(yv.sum())}). "
          "Coefficients: " + ", ".join(f"{f} {c:+.2f}" for f, c in zip(FEATS, lr.coef_[0])) + ".", "",
          f"Name-based signal (`infer_kind(name) == 'leaf'` via the density table): precision {tpn / max(name_pred.sum(), 1):.2f}, recall {tpn / max(yv.sum(), 1):.2f} on the same val+test items (flagged {int(name_pred.sum())}). "
          f"Name OR scan-logistic: precision {((name_pred | pr) & yv).sum() / max((name_pred | pr).sum(), 1):.2f}, recall {((name_pred | pr) & yv).sum() / max(yv.sum(), 1):.2f}.", ""]
    # effect: porosity-aware correction using the flag
    for lab, flag in (("name", name_pred), ("scan logistic", pr), ("name OR scan", name_pred | pr)):
        sol = np.array([r["vol_auto"] for r in vs]); env = np.array([r["gt_env_ml"] for r in vs]); gtv = np.array([r["gt_ml"] for r in vs])
        # flagged items: predicted solid volume = envelope x median leaf packing from train
        pk = np.median([r["pack"] for r, y in zip(trs, yt) if y]); adj = np.where(flag, sol * pk, sol)
        L.append(f"- {lab}-flagged: solid-volume APE with envelope x train-median leaf packing {pk:.3f} on flagged items: median {stats(adj, gtv).split(' | ')[0]} / mean {stats(adj, gtv).split(' | ')[1]} "
                 f"(unadjusted median {stats(sol, gtv).split(' | ')[0]} / mean {stats(sol, gtv).split(' | ')[1]}).")
    L.append("")
    (V3 / "leafy.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
