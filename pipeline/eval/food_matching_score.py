"""Score the VLM arms (V1-V5) from the cluster outputs; writes markdown to stdout. TEST is scored once.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_score OUT_DIR tune|test
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from eval import food_matching as fm
from eval.mass_budget import mass_for
from eval.user_hints import e1
from foodscan import matching as M
from foodscan import nutrition as N


def nk(x):
    """kcal per g from the model's field: Qwen sometimes copied the kcal/100 g number of the candidate list into kcal_per_g (value > 9.5, impossible per g)."""
    return None if not x else (x / 100 if x > 9.5 else x)


def recombine(comps):
    """V4 combination recomputed with unit-normalised component values (fraction-weighted kcal/g, mass-weighted harmonic density)."""
    s = sum(c["fraction"] for c in comps) or 1.0
    ks = [(c["fraction"] / s, nk(c.get("kcal_g"))) for c in comps if nk(c.get("kcal_g"))]
    ds = [(c["fraction"] / s, c["dens"]) for c in comps if c.get("dens")]
    return dict(kcal_g=sum(w * k for w, k in ks) / sum(w for w, _ in ks) if ks else None,
                dens=sum(w for w, _ in ds) / sum(w / d for w, d in ds) if ds else None)


def step_finals(comps, steps):
    """kcal/g of the dish after 0, 1, 2 ... answered questions (a step replaces the component it asked about)."""
    cur = [dict(c) for c in comps]
    out = [recombine(cur)["kcal_g"]]
    for st in steps:
        for i, c in enumerate(cur):
            if c["name"].lower().strip() == st["comp"]:
                cur[i] = dict(st["res"], fraction=c["fraction"]); break
        out.append(recombine(cur)["kcal_g"])
    return out


def lk(name, rec, level):
    M.set_level(level)
    f = N.local_per100g(name) if name != "food" else N.generic_per100g()
    return (f["kcal"] if f else None), mass_for(name, rec["V"], rec["fp"], rec["hh"])["mass_g"]


def get(res, arm):
    """(code or None, kcal/100 g, bulk density, pick kcal/100, pick density, cand codes) for an arm's result dict, or None when unusable."""
    if arm.startswith("V1"):
        a = res.get(arm)
        if not a or "error" in a:
            return None
        k, d = a.get("kcal_per_g"), a.get("bulk_density_g_ml")
        try:
            return (None, nk(float(k)) * 100, float(d), None, None, [])
        except (TypeError, ValueError):
            return None
    r = res.get(arm) if arm in ("V2_vlm", "V2_oracle", "V3") else None
    if arm.startswith("V2p"):                                      # the picked candidates' own values, adjustments ignored
        x = res.get("V2_" + arm.split("_")[1])
        return (x["pick"], x["pick_kcal100"], x["dens_pick_val"], x["pick_kcal100"], x["dens_pick_val"], [c["code"] for c in x["cands"]["fn"]]) \
            if x and x.get("pick_kcal100") and x.get("dens_pick_val") else None
    if arm == "V4":
        v4 = res.get("V4")
        if not v4:
            return None
        if v4.get("composite"):
            f = recombine(v4["components"])
            if f["kcal_g"] and f["dens"]:
                return (None, f["kcal_g"] * 100, f["dens"], None, None, [])
            return None
        r = v4.get("V4_single")
    if arm == "V5":
        st = (res.get("V5") or {}).get("steps") or []
        r = st[-1]["res"] if st else (res.get("V4") or {}).get("V4_single")
        if (res.get("V4") or {}).get("composite"):
            return get(res, "V4")
    if not r or not nk(r.get("kcal_g")) or not r.get("dens"):
        return None
    return (r["pick"], nk(r["kcal_g"]) * 100, r["dens"], r["pick_kcal100"], r["dens_pick_val"], [c["code"] for c in r["cands"]["fn"]])


def mf3d(out: Path, split: str):
    recs = {r["key"]: r for r in fm.records(split)}
    res = {k: json.loads((out / "mf3d" / f"{k}.json").read_text()) for k in recs if (out / "mf3d" / f"{k}.json").exists()}
    print(f"## MF3D, {split.upper()}: {len(res)} of {len(recs)} objects have VLM outputs (the rest: generic name -> no VLM arm)\n")
    arms = ["V1_vlm", "V1_oracle", "V2_vlm", "V2_oracle", "V2p_vlm", "V2p_oracle", "V3", "V4", "V5"]
    rows = {}
    M.set_level("L1")
    for lvl in ("L0", "L1"):
        for nm, tag in (("vlm", "V0-" + lvl + "_vlm"), ("oracle", "V0-" + lvl + "_oracle")):
            M.set_level(lvl)
            rows[tag] = {x["key"]: x for x in fm.per_object([recs[k] for k in res], "v0", nm)}
    from foodscan import density_table as dtb
    for nm in ("vlm", "oracle"):                    # lookup under the same plain V x d formula the VLM arms use (no kind rules / scales)
        M.set_level("L1")
        pl = {}
        for k in res:
            base = rows["V0-L1_" + nm].get(k)
            if base is None:
                continue
            n = res[k] and recs[k]["name_o" if nm == "oracle" else "name_v"]
            n = e1.eff(n)
            d = dtb.default_table().lookup("food" if n == "food" else n)[0]
            pl[k] = dict(base, dape=abs(recs[k]["V"] * d / recs[k]["w"] - 1) * 100)
        rows["V0-L1plain_" + nm] = pl
    fallback = {a: 0 for a in arms}
    for a in arms:
        rr = {}
        for k, r in res.items():
            t = N.fndds_by_code(r_t := e1_target(recs[k]))
            g = get(r, a)
            base = rows["V0-L1_" + ("oracle" if a.endswith("oracle") else "vlm")].get(k)
            if base is None or t is None:
                continue
            if g is None:                                         # VLM unavailable / unparsable: the lookup anchors the answer
                fallback[a] += 1
                rr[k] = dict(base); continue
            code, k100, d, pk, pd, cc = g
            rec = recs[k]
            rr[k] = dict(base, top1=float(code is not None and str(code) == str(r_t)), top5=float(str(r_t) in [str(c) for c in cc]) if cc else base["top5"],
                         kape=abs(k100 / t["kcal"] - 1) * 100, dape=abs(rec["V"] * d / rec["w"] - 1) * 100, code=code)
            if a.startswith("V1"):
                rr[k]["top1"] = float("nan"); rr[k]["top5"] = float("nan")
        if a.startswith("V1"):
            for x in rr.values():
                x["top1"] = x["top5"] = float("nan")
        rows[a] = rr
    print("| arm | n | top-1 % | top-5 % (candidate recall for V2+) | kcal/100 g APE med / mean | density APE med / mean | VLM fallbacks |\n|---|---|---|---|---|---|---|")
    for a, rr in rows.items():
        v = list(rr.values()); ok = [x for x in v if not x["noise"]]
        t1 = [x["top1"] for x in v if not math.isnan(x["top1"])]; t5 = [x["top5"] for x in v if not math.isnan(x["top5"])]
        print(f"| {a} | {len(v)} | {100*np.mean(t1):.1f} | {100*np.mean(t5):.1f} | {np.nanmedian([x['kape'] for x in v]):.1f} / {np.nanmean([x['kape'] for x in v]):.1f} | "
              f"{np.median([x['dape'] for x in ok]):.1f} / {np.mean([x['dape'] for x in ok]):.1f} | {fallback.get(a, '')} |" if t1 else
              f"| {a} | {len(v)} | n/a | n/a | {np.nanmedian([x['kape'] for x in v]):.1f} / {np.nanmean([x['kape'] for x in v]):.1f} | {np.median([x['dape'] for x in ok]):.1f} / {np.mean([x['dape'] for x in ok]):.1f} | {fallback.get(a, '')} |")
    print("\nPaired difference vs V0-L1 (same name condition; cluster bootstrap by category; top-1 in points, APE as difference of medians)\n")
    print("| arm | top-1 | kcal/100 g APE | density APE |\n|---|---|---|---|")
    for a in arms:
        nm = "oracle" if a.endswith("oracle") else "vlm"
        ref = rows["V0-L1_" + nm]
        ks = sorted(set(rows[a]) & set(ref))
        A = [rows[a][k] for k in ks]; B = [ref[k] for k in ks]
        Bp = [rows["V0-L1plain_" + nm][k] for k in ks]
        f = lambda d: f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"      # noqa: E731
        c = [x["cat"] for x in A]
        t = "n/a" if a.startswith("V1") else f(fm.boot_diff([x["top1"] for x in A], [x["top1"] for x in B], c, lambda v: 100 * v.mean()))
        ko = [i for i in range(len(A))]
        kd = f(fm.boot_diff([x["kape"] for x in A], [x["kape"] for x in B], c, np.nanmedian))
        dd = [i for i in range(len(A)) if not A[i]["noise"]]
        dn = f(fm.boot_diff([A[i]["dape"] for i in dd], [B[i]["dape"] for i in dd], [c[i] for i in dd], np.median)) + " (vs plain V x d lookup: " + f(fm.boot_diff([A[i]["dape"] for i in dd], [Bp[i]["dape"] for i in dd], [c[i] for i in dd], np.median)) + ")"
        print(f"| {a} | {t} | {kd} | {dn} |")
    # calibration: adjustments that moved the value away from truth
    print("\nCalibration of adjustments (V2 vlm names; adjustment = final differs from the picked candidate by > 3 %)\n")
    for what in ("kcal", "density"):
        n = worse = 0
        for k, r in res.items():
            x = r.get("V2_vlm")
            t = N.fndds_by_code(e1_target(recs[k]))
            if not x or not t or not nk(x.get("kcal_g")) or not x.get("dens"):
                continue
            if what == "kcal":
                cand, fin, tru = x["pick_kcal100"], nk(x["kcal_g"]) * 100, t["kcal"]
            else:
                cand, fin, tru = x["dens_pick_val"], x["dens"], recs[k]["w"] / recs[k]["V"]
                if recs[k]["noise"]:
                    continue
            if not cand or abs(fin / cand - 1) <= 0.03:
                continue
            n += 1; worse += abs(math.log(fin / tru)) > abs(math.log(cand / tru))
        if n:
            lo, hi = wilson(worse, n)
            print(f"- {what}: {n} adjusted values; {worse} ({100*worse/n:.0f} %, 95 % Wilson CI {100*lo:.0f}-{100*hi:.0f} %) landed further from truth than the candidate they adjusted")
    # V5: error vs number of questions
    print("\nV5: kcal/100 g APE (median / mean, objects with a V2 result) by number of questions asked\n")
    steps = {k: (r.get("V5") or {}).get("steps", []) for k, r in res.items()}
    print("| questions allowed | n | kcal APE med / mean | share asked >= that many |\n|---|---|---|---|")
    for q in (0, 1, 2):
        v = []
        for k, r in res.items():
            t = N.fndds_by_code(e1_target(recs[k]))
            st = steps[k]
            x = (st[min(q, len(st)) - 1]["res"] if q and st else (r.get("V4") or {}).get("V4_single"))
            if (r.get("V4") or {}).get("composite") or not x or not nk(x.get("kcal_g")) or not t:
                continue
            v.append(abs(nk(x["kcal_g"]) * 100 / t["kcal"] - 1) * 100)
        print(f"| {q} | {len(v)} | {np.median(v):.1f} / {np.mean(v):.1f} | {100*np.mean([len(s) >= q for s in steps.values()]):.0f} % |")
    comp = [r["V4"]["composite"] for r in res.values() if r.get("V4")]
    print(f"\nV4 called {sum(comp)} of {len(comp)} MF3D items composite (components logged in the output files).")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def e1_target(rec) -> str:
    return str(int(rec["fndds"]))


def n5k(out: Path, split: str):
    from eval import food_matching_vlm as V
    D = {d["id"]: d for d in json.loads((out / "n5k_sample.json").read_text()) if d["split"] == split}
    res = {k: json.loads((out / "n5k" / f"{k}.json").read_text()) for k in D if (out / "n5k" / f"{k}.json").exists()}
    print(f"\n## Nutrition5k composites, text only, {split.upper()}: {len(res)} of {len(D)} dishes\n")
    ape = lambda p, t: abs(p / t - 1) * 100      # noqa: E731
    tab = {}
    for did, r in res.items():
        d = D[did]; t = d["kcal"] / d["mass"]
        look = {}
        for lvl in ("L0", "L1"):
            M.set_level(lvl)
            ks = []
            for i in d["ing"]:
                f = N.local_per100g(i["name"]); ks.append(f["kcal"] / 100 if f else None)
            if None in ks:
                continue
            tot = sum(i["g"] for i in d["ing"])
            look[lvl] = (np.mean(ks), sum(k * i["g"] for k, i in zip(ks, d["ing"])) / tot)
        if len(look) < 2:
            continue
        for lvl in ("L0", "L1"):
            tab.setdefault(f"C0 equal weights, lookup {lvl}", {})[did] = ape(look[lvl][0], t)
            tab.setdefault(f"C* true masses, lookup {lvl}", {})[did] = ape(look[lvl][1], t)
        for cond in ("names", "noisy", "full"):
            c = r.get(cond, {}).get("V4", {})
            fin = recombine(c["components"])["kcal_g"] if c.get("composite") else None
            tab.setdefault(f"V4 {cond}", {})[did] = ape(fin, t) if fin else ape(look["L1"][0], t)       # unusable / homogeneous call: lookup anchor
            tab.setdefault(f"V4 {cond} (VLM used)", {})[did] = ape(fin, t) if fin else float("nan")
            v5 = r.get(cond, {}).get("V5")
            if v5 and v5["steps"] and fin:
                f5 = step_finals(c["components"], v5["steps"])[-1]
                tab.setdefault(f"V5 {cond}", {})[did] = ape(f5, t) if f5 else ape(fin, t)
            elif fin:
                tab.setdefault(f"V5 {cond}", {})[did] = ape(fin, t)
            else:
                tab.setdefault(f"V5 {cond}", {})[did] = ape(look["L1"][0], t)
    print("| method | n | dish kcal/g APE median / mean |\n|---|---|---|")
    for m, v in tab.items():
        x = np.array(list(v.values()))
        print(f"| {m} | {int((~np.isnan(x)).sum())} | {np.nanmedian(x):.1f} / {np.nanmean(x):.1f} |")
    print("\nPaired median difference vs C0 lookup L1 (bootstrap over dishes)\n\n| method | diff [95 % CI] |\n|---|---|")
    ref = tab["C0 equal weights, lookup L1"]
    for m in tab:
        if m.startswith(("V4 ", "V5 ")) and "(VLM used)" not in m or m.startswith("C*"):
            ks = sorted(tab[m]); d = fm.boot_diff([tab[m][k] for k in ks], [ref[k] for k in ks], ks, np.nanmedian)
            print(f"| {m} | {d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}] |")
    comp = [(len(D[k]["ing"]), r["names"]["V4"]["composite"]) for k, r in res.items() if "names" in r]
    print("\nHomogeneous / composite call vs ingredient count (condition: names only; truth: composite for >= 2 ingredients)\n\n| ingredients | n | called composite % |\n|---|---|---|")
    for lo, hi in ((2, 2), (3, 4), (5, 99)):
        s = [c for n_, c in comp if lo <= n_ <= hi]
        if s:
            print(f"| {lo}{'-' + str(hi) if hi != lo and hi < 99 else ('+' if hi == 99 else '')} | {len(s)} | {100*np.mean(s):.0f} |")
    print("\nV5: dish kcal/g APE by number of component questions asked (all three conditions pooled; objects the VLM called composite)\n\n| questions allowed | n | APE med / mean |\n|---|---|---|")
    for q in (0, 1, 2):
        v = []
        for did, r in res.items():
            d = D[did]; t = d["kcal"] / d["mass"]
            for cond in ("names", "noisy", "full"):
                c = r.get(cond, {}).get("V4", {})
                if not c.get("composite") or not recombine(c["components"])["kcal_g"]:
                    continue
                st = (r[cond].get("V5") or {}).get("steps", [])
                fs = step_finals(c["components"], st)
                v.append(ape(fs[min(q, len(fs) - 1)] or fs[0], t))
        if v:
            print(f"| {q} | {len(v)} | {np.median(v):.1f} / {np.mean(v):.1f} |")


def main(out: Path, split: str = "tune"):
    mf3d(out, split)
    n5k(out, split)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
