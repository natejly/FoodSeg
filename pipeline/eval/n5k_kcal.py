"""N5k kcal/g and composition lever (results/n5k_e2e/KCAL.md, KCAL_PREREG.md). CPU only, stored seg + depth, no GPU, no OpenAI.

    python -m eval.n5k_kcal items N5K DEPTH_DIR SEGDIR IDS OUT [--workers 4]   per-item S0 / S1 records (names, mass, L1 kcal/100g) for arms B0 and ON
    python -m eval.n5k_kcal decomp N5K ITEMS.json OUT.json                     diagnostic decomposition of the true-mass kcal error (uses GT; no arm)
    python -m eval.n5k_kcal arms N5K ITEMS.json OUT.json                       pre-registered zero-shot arms K0..Kn, scored on TUNE
"""
from __future__ import annotations

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)

from eval.n5k_e2e import _price, ids_of
from eval.n5k_mass import Frame
from eval.n5k_scatter import height_map, item_geom_floor, local_floor
from eval.nutrition5k import load_depth_m, ring_plane
from foodscan import matching


def items_one(args):
    n5k, ddir, segdir, d = args
    matching.set_level("L1")
    depth = load_depth_m(Path(ddir) / d / "depth_raw.png")
    z = np.load(Path(segdir) / f"{d}.npz")
    fr = Frame(depth)
    out = {}
    for arm in ("B0", "ON"):
        lab = z[f"lab_{arm}"]
        if lab.shape != depth.shape:
            lab = cv2.resize(lab, depth.shape[::-1], interpolation=cv2.INTER_NEAREST)
        inst = {int(g): n for g, n in json.loads(str(z[f"meta_{arm}"])).items()}
        res = {"S0": [], "S1": []}
        if inst:
            union = np.isin(lab, list(inst))
            plane = ring_plane(depth, union)
            h = height_map(fr, plane)
            fl = local_floor(h, fr, union)
            for key, floor in (("S0", np.zeros_like(h)), ("S1", fl if fl is not None else np.zeros_like(h))):
                for g, n in inst.items():
                    x = item_geom_floor(fr, h, floor, lab == g)
                    if x["v"] <= 0:
                        continue
                    p = _price(n, x["v"], x["fp"], x["hh"])
                    res[key].append({"name": n, "px": x["px"], "fp": x["fp"], "mass": p["mass"], "k100": p["kcal100"], "kind": p["kind"], "src": p["src"]})
        out[arm] = res
    return d, out


def read_ingredients(root: Path) -> dict:
    """dish -> {kcal, mass, ing: [(name, grams, kcal)]} (per-ingredient kcal kept, unlike read_metadata)."""
    meta = {}
    for f in sorted((root / "metadata").glob("dish_metadata_cafe*.csv")):
        for r in csv.reader(open(f)):
            meta[r[0]] = {"kcal": float(r[1]), "mass": float(r[2]),
                          "ing": [(r[i + 1], float(r[i + 2]), float(r[i + 3])) for i in range(6, len(r) - 6, 7)]}
    return meta


def _kg_of(n, G):
    from foodscan.nutrition import local_per100g
    p = local_per100g(n) if n != "food" else None
    return p["kcal"] / 100 if p else G


def _wm(items, f=None):
    m = sum(i["mass"] for i in items)
    return sum(i["mass"] * (f(i) if f else i["k100"] / 100) for i in items) / m if m > 0 else float("nan")


def cmd_decomp(root, itemsf, outf, level="L1"):
    """Diagnostic (uses GT): ladder of oracle substitutions on the true-mass dish kcal/g (S1 floor, B0 segmentation).
    kcal APE of (true dish mass x kcal/g) vs GT dish kcal = APE of kcal/g vs GT kcal/g."""
    from foodscan.nutrition import generic_per100g
    matching.set_level(level)
    G = generic_per100g()["kcal"] / 100
    meta = read_ingredients(Path(root))
    it = json.load(open(itemsf))
    ids = sorted(it)
    rows = {}
    for d in ids:
        m = meta[d]
        t = m["kcal"] / m["mass"]
        ingk = {n: k / g for n, g, k in m["ing"] if g > 0}
        b0, on = it[d]["B0"]["S1"], it[d]["ON"]["S1"]
        mo = sum(i["mass"] for i in on)
        sh = {}
        for i in on:
            sh[i["name"]] = sh.get(i["name"], 0) + i["mass"] / mo if mo else 0
        cov = [(n, g) for n, g, _ in m["ing"] if n in sh]
        KA = sum(g * _kg_of(n, G) for n, g, _ in m["ing"]) / m["mass"]
        K1 = sum(g * _kg_of(n, G) for n, g in cov) / sum(g for _, g in cov) if cov else KA
        tr = {n: g / m["mass"] for n, g, _ in m["ing"]}
        rows[d] = {"t": t, "B0": _wm(b0), "ON": _wm(on), "O1": K1, "KA": KA,
                   "ON_n5kdb": _wm(on, lambda i: ingk.get(i["name"], i["k100"] / 100)),
                   "B0_named": _wm([i for i in b0 if i["name"] != "food"]) if any(i["name"] != "food" for i in b0) else float("nan"),
                   "cov_mass": sum(g for _, g in cov) / m["mass"], "tv": 0.5 * sum(abs(sh.get(n, 0) - tr.get(n, 0)) for n in set(sh) | set(tr)),
                   "n_ing": len(m["ing"]), "unnamed_B0": sum(i["mass"] for i in b0 if i["name"] == "food") / max(sum(i["mass"] for i in b0), 1e-9)}
    ape = lambda k: np.array([100 * abs(rows[d][k] - rows[d]["t"]) / rows[d]["t"] for d in ids])      # noqa: E731
    lg = lambda a, b: np.array([np.log(rows[d][a] / rows[d][b]) for d in ids])                          # noqa: E731
    mad = lambda x: float(1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x))))                           # noqa: E731
    out = {"level": level, "n": len(ids), "G": G, "ladder": {}, "terms": {}}
    for k in ("B0", "B0_named", "ON", "ON_n5kdb", "O1", "KA"):
        a = ape(k)
        out["ladder"][k] = {"med": float(np.nanmedian(a)), "mean": float(np.nanmean(a)), "w10": float(100 * np.nanmean(a <= 10)), "w20": float(100 * np.nanmean(a <= 20)), "nan": int(np.isnan(a).sum())}
    for name, (a, b) in {"naming+segment mix (B0 -> ON)": ("B0", "ON"), "allocation + unnamed (ON -> O1)": ("ON", "O1"),
                         "ingredients with no segment (O1 -> KA)": ("O1", "KA"), "database (KA -> truth)": ("KA", "t")}.items():
        x = lg(a, b)
        out["terms"][name] = {"med_abs_log": float(np.nanmedian(np.abs(x))), "robust_sd": mad(x), "sd": float(np.nanstd(x))}
    out["terms"]["total (B0 -> truth)"] = {"med_abs_log": float(np.median(np.abs(lg("B0", "t")))), "robust_sd": mad(lg("B0", "t")), "sd": float(np.std(lg("B0", "t")))}
    out["terms"]["ON database swap (ON -> ON with N5k kcal/g)"] = {"med_abs_log": float(np.median(np.abs(lg("ON", "ON_n5kdb")))), "robust_sd": mad(lg("ON", "ON_n5kdb")), "sd": float(np.std(lg("ON", "ON_n5kdb")))}
    cov = np.array([rows[d]["cov_mass"] for d in ids])
    b0 = ape("B0")
    out["by_cov"] = {f"{lo}-{hi}": {"n": int(((cov >= lo) & (cov < hi)).sum()), "B0_med": float(np.median(b0[(cov >= lo) & (cov < hi)]))} for lo, hi in ((0, .7), (.7, .9), (.9, 1.01))}
    out["tv_median"], out["cov_median"] = float(np.median([rows[d]["tv"] for d in ids])), float(np.median(cov))
    out["unnamed_B0_mass_frac_mean"] = float(np.mean([rows[d]["unnamed_B0"] for d in ids]))
    out["spread"] = {"true_log_sd": float(np.std(np.log([rows[d]["t"] for d in ids]))), "B0_log_sd": float(np.std(np.log([rows[d]["B0"] for d in ids]))),
                     "corr_log_B0_true": float(np.corrcoef(np.log([rows[d]["B0"] for d in ids]), np.log([rows[d]["t"] for d in ids]))[0, 1])}
    # database: per-ingredient (our L1 name lookup vs N5k's own kcal/g), mass-weighted
    dbr = [(n, g, k / g, _kg_of(n, G), local_per100g_matched(n)) for d in ids for n, g, k in meta[d]["ing"] if g > 0]
    lr = np.array([np.log(max(a, 1e-3) / max(b, 1e-3)) for _, _, a, b, _ in dbr])
    w = np.array([g for _, g, *_ in dbr])
    out["db"] = {"n_ingredients": len(dbr), "unmatched_generic": int(sum(1 for *_, mt in dbr if mt is None)), "med_abs_log": float(np.median(np.abs(lr))),
                 "mass_weighted_mean_abs_log": float(np.sum(w * np.abs(lr)) / w.sum()), "n5k_over_ours_bias_mass_weighted": float(np.sum(w * lr) / w.sum())}
    off = {}
    for n, g, a, b, mt in dbr:
        o = off.setdefault(n, [0, 0.0, 0.0, 0.0, mt])
        o[0] += 1; o[1] += g; o[2] += g * a; o[3] += g * b
    out["db_top_offenders"] = [{"name": n, "n": v[0], "grams": v[1], "n5k_kcal_g": v[2] / v[1], "ours_kcal_g": v[3] / v[1], "matched": v[4]}
                               for n, v in sorted(off.items(), key=lambda x: -abs(x[1][3] - x[1][2]))[:12]]
    Path(outf).parent.mkdir(parents=True, exist_ok=True)
    Path(outf).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("ladder", "terms", "by_cov", "db", "spread")}, indent=1))


P0, LAM, PRIOR = 500, 0.5, 1.4


def kcalg_arm(items, arm, p0=P0, lam=LAM, prior=PRIOR):
    """Dish kcal/g of one arm (KCAL_PREREG.md) from priced items [{name, px, mass, k100}]."""
    k0 = _wm(items)
    if arm == "K0" or not items:
        return k0
    named = [i for i in items if i["name"] != "food"]
    if not named:
        return k0
    if arm == "K1":
        return _wm(named)
    if arm == "K2":
        w = [i["mass"] * i["px"] / (i["px"] + p0) for i in named]
        return sum(a * i["k100"] / 100 for a, i in zip(w, named)) / sum(w)
    if arm == "K3":
        return float(np.exp(lam * np.log(_wm(named)) + (1 - lam) * np.log(prior)))
    raise KeyError(arm)


ARM_SPECS = {"K0": ("K0", {}), "K1": ("K1", {}), "K2": ("K2", {}), "K3": ("K3", {}),
             "K2_250": ("K2", {"p0": 250}), "K2_1000": ("K2", {"p0": 1000}), "K3_.25": ("K3", {"lam": 0.25}), "K3_.75": ("K3", {"lam": 0.75})}


def cmd_arms(root, itemsf, outf):
    from eval.n5k_mass_report import paired
    from foodscan.nutrition import generic_per100g
    matching.set_level("L1")
    assert abs(generic_per100g()["kcal"] / 100 - PRIOR) < 1e-9
    meta = read_ingredients(Path(root))
    it = json.load(open(itemsf))
    ids = sorted(it)
    gk, gm = np.array([meta[d]["kcal"] for d in ids]), np.array([meta[d]["mass"] for d in ids])
    st, out = {}, {}
    for fl in ("S0", "S1"):
        M = np.array([sum(i["mass"] for i in it[d]["B0"][fl]) for d in ids])
        for name, (arm, kw) in ARM_SPECS.items():
            kg = np.array([kcalg_arm(it[d]["B0"][fl], arm, **kw) for d in ids])
            kg = np.nan_to_num(kg, nan=0.0)      # a dish with no priced item predicts 0 (n5k_e2e convention)
            e2e = M * kg
            om = gm * kg
            ape = 100 * np.abs(e2e - gk) / gk
            apeo = 100 * np.abs(om - gk) / gk
            apem = 100 * np.abs(M - gm) / gm
            st[(fl, name)] = {"ape": ape, "apeo": apeo}
            out[f"{fl}_{name}"] = {"e2e_med": float(np.median(ape)), "e2e_mean": float(ape.mean()), "e2e_w10": float(100 * (ape <= 10).mean()),
                                   "e2e_bias": float(100 * (e2e.sum() / gk.sum() - 1)), "om_med": float(np.median(apeo)), "om_mean": float(apeo.mean()),
                                   "om_w10": float(100 * (apeo <= 10).mean()), "om_bias": float(100 * (om.sum() / gk.sum() - 1)), "mass_med": float(np.median(apem))}
    for fl in ("S0", "S1"):
        for name in ARM_SPECS:
            if name != "K0":
                out[f"{fl}_{name}"]["paired_e2e"] = paired(st[(fl, name)], st[(fl, "K0")], "ape")
                out[f"{fl}_{name}"]["paired_om"] = paired(st[(fl, name)], st[(fl, "K0")], "apeo")
    # K3-without-juice-cup etc. not computed; worst dish
    Path(outf).write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        pe = v.get("paired_e2e"); po = v.get("paired_om")
        print(f"{k:10s} e2e med {v['e2e_med']:5.1f} mean {v['e2e_mean']:5.1f} w10 {v['e2e_w10']:4.0f} bias {v['e2e_bias']:+6.1f} | Omass med {v['om_med']:5.1f} mean {v['om_mean']:5.1f} w10 {v['om_w10']:3.0f} bias {v['om_bias']:+6.1f}"
              + (f" | d_e2e mean {pe['mean']:+5.1f} {np.round(pe['mean_ci'],1).tolist()} med {pe['median']:+5.1f} | d_om mean {po['mean']:+5.1f} {np.round(po['mean_ci'],1).tolist()} med {po['median']:+5.1f}" if pe else ""))


def local_per100g_matched(n):
    from foodscan.nutrition import local_per100g
    p = local_per100g(n)
    return p["matched"] if p else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("c", nargs="?"); ap.add_argument("d", nargs="?"); ap.add_argument("e", nargs="?")
    ap.add_argument("--workers", type=int, default=4)
    x = ap.parse_args()
    if x.cmd == "items":
        ids = ids_of(x.d)
        with Pool(x.workers) as p:
            res = dict(p.imap_unordered(items_one, [(x.a, x.b, x.c, d) for d in ids], chunksize=2))
        Path(x.e).write_text(json.dumps(res))
        print("done", len(res))
    elif x.cmd == "arms":
        cmd_arms(x.a, x.b, x.c)
    elif x.cmd == "decomp":
        cmd_decomp(x.a, x.b, x.c, *( [x.d] if x.d else []))


if __name__ == "__main__":
    main()
