"""Tables for ladder A / B from the per-scene JSONs of amodalscene_ceiling.py (or its SAM 3D twin).

    python eval/amodalscene_report.py DIR [DIR2 ...] --out tables.md [--pred pred.csv] [--ref-col ...]

Numpy only. Item set = items with a GT mesh (watertight or leak-robust-filled) and an item volume > 1 mL; `clean` = |mesh fill / gt_ml - 1| < 8 %.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

T_CM = 8.189281643514171 / 10.0
RULES = ("a", "b", "c")
ALL_ITEMS = False
ENVLEAF = False


def r4(it):
    r2 = it["ship_model_ml"] if it.get("ship_model_ml") is not None else it["ship_auto_ml"]
    k = it.get("kind")
    add = 0.0 if k in ("leaf", "topping") else float(it.get("amodal_add_ml") or 0.0)
    if k == "topping" and it.get("a_obs_cm2") is not None:
        return float(it["a_obs_cm2"]) * T_CM
    return r2 + add


def load(dirs):
    out = []
    for d in dirs:
        for f in sorted(Path(d).glob("s*.json")):
            out.append(json.loads(f.read_text()))
    return out


def stats(est, gt):
    est, gt = np.asarray(est, float), np.asarray(gt, float)
    e = est / gt - 1
    a = np.abs(e)
    return dict(n=len(e), med=float(np.median(a) * 100), sgn=float(np.median(e) * 100), mean=float(a.mean() * 100), p90=float(np.percentile(a, 90) * 100),
                lt5=int((a < .05).sum()), lt10=int((a < .10).sum()), lt20=int((a < .20).sum()))


def fmt(s):
    return f"{s['n']} | {s['med']:.1f} | {s['sgn']:+.1f} | {s['mean']:.1f} | {s['p90']:.1f} | {s['lt5']}/{s['lt10']}/{s['lt20']}"


def boot(a, b, scenes, n=4000, seed=0):
    """scene-clustered paired bootstrap CI of median(a) - median(b) (APE arrays, same items)."""
    a, b, scenes = np.asarray(a), np.asarray(b), np.asarray(scenes)
    u = np.unique(scenes)
    rng = np.random.default_rng(seed)
    idx = {s: np.nonzero(scenes == s)[0] for s in u}
    d = []
    for _ in range(n):
        pick = np.concatenate([idx[s] for s in rng.choice(u, len(u))])
        d.append(np.median(a[pick]) - np.median(b[pick]))
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def items(scenes, variant, skin, rule, need_est=True):
    rows = []
    for sc in scenes:
        v = sc["variants"].get(variant, {}).get(skin)
        if v is None:
            continue
        for iid, it in sc["items"].items():
            gt = it.get("gt_ml")
            if ENVLEAF and it.get("source") == "procedural_leaves" and it.get("volume_envelope_ml"):
                gt = it["volume_envelope_ml"]
            if not gt or gt <= 1 or (int(iid) not in sc["gt_ids"] and not ALL_ITEMS):
                continue
            est = v["vol"][rule].get(iid)
            if est is None:
                continue
            fill = it.get("mesh_fill_ml")
            fmt_ = (it.get("mesh_info") or {}).get("fmt")
            rows.append(dict(scene=sc["scene"], id=int(iid), gt=gt, est=est, r4=r4(it), kind=it.get("kind"), stack=it.get("stack_frac_any") or 0.0,
                             clean=bool(fill and abs(fill / gt - 1) < .08 and (it.get("place_nn_med_mm") or 99) < 4.0), rigid=(fmt_ == "obj"), topping=(it.get("kind") == "topping"),
                             wt=bool((it.get("mesh_info") or {}).get("watertight")), reg=it.get(f"reg_{variant}"), name=it.get("name")))
    return rows


def decomposition(scenes, variant, skin, rule):
    """per item: partition error and pile error as fractions of GT (voxel based), plus per-pair mis-assignment."""
    part, pile, tot, pairs = [], [], [], []
    for sc in scenes:
        v = sc["variants"].get(variant, {}).get(skin)
        if v is None or "conf" not in v:
            continue
        conf = {int(i): {int(j): x for j, x in m.items()} for i, m in v["conf"][rule].items()}
        gts = {int(i): x for i, x in v["gt_in_S_ml"].items()}
        for iid in gts:
            it = sc["items"][str(iid)]
            g = it.get("mesh_fill_ml")
            if not g or g < 1:
                continue
            ci = conf.get(iid, {})
            fp_o = sum(x for j, x in ci.items() if j not in (0, iid))
            fp_e = ci.get(0, 0.0)
            fn_o = sum(conf.get(k, {}).get(iid, 0.0) for k in conf if k != iid)
            fn_s = g - gts[iid]
            part.append((fp_o - fn_o) / g)
            pile.append((fp_e - fn_s) / g)
            tot.append(sum(ci.values()) / g - 1)
        ids = sorted(gts)
        for x in ids:
            for y in ids:
                if x < y and (v["iface"][rule].get(f"{x}-{y}", 0) > 0 or v["iface"]["a"].get(f"{x}-{y}", 0) > 0):
                    gx, gy = sc["items"][str(x)].get("mesh_fill_ml") or 0, sc["items"][str(y)].get("mesh_fill_ml") or 0
                    if gx < 1 or gy < 1:
                        continue
                    xy = conf.get(x, {}).get(y, 0.0)          # assigned x, GT y
                    yx = conf.get(y, {}).get(x, 0.0)
                    ix, iy = sc["items"][str(x)], sc["items"][str(y)]
                    cat = pair_cat(ix, iy)
                    pairs.append(dict(scene=sc["scene"], x=x, y=y, fx=yx / gx, fy=xy / gy, cat=cat, area=v["iface"][rule].get(f"{x}-{y}", 0)))
    return np.array(part), np.array(pile), np.array(tot), pairs


def pair_cat(a, b):
    def t(it):
        if it.get("kind") == "topping":
            return "sauce"
        return "rigid" if (it.get("mesh_info") or {}).get("fmt") == "obj" else "soft"
    k = sorted([t(a), t(b)])
    return "-".join(k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pred", default=None, help="csv scene_id,item_id,pred_ml (learned model)")
    ap.add_argument("--all-items", action="store_true", help="score every item with gt_ml > 1 mL (rules that need no mesh), not only items with a GT mesh")
    ap.add_argument("--env-leaf", action="store_true", help="leafy items (source procedural_leaves) scored against volume_envelope_ml instead of the solid gt_ml")
    a = ap.parse_args()
    global RULES, ALL_ITEMS, ENVLEAF
    ALL_ITEMS = a.all_items
    ENVLEAF = a.env_leaf
    S = load(a.dirs)
    RULES = tuple(S[0]["variants"][next(iter(S[0]["variants"]))][next(iter(next(iter(S[0]["variants"].values()))))]["vol"].keys())
    L = [f"# amodal_scene tables  ({len(S)} scenes from {', '.join(a.dirs)})", ""]
    variants = [v for v in S[0]["variants"]]
    skins = list(S[0]["variants"][variants[0]])
    hdr = "| n | med APE | signed | mean | p90 | <5/10/20 |"
    L += ["## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)", "", "| variant | skin | rule " + hdr, "|---|---|---|---|---|---|---|---|---|"]
    for v in variants:
        for sk in skins:
            for r in RULES:
                it = items(S, v, sk, r)
                if it:
                    L.append(f"| {v} | {sk} | {r} | {fmt(stats([x['est'] for x in it], [x['gt'] for x in it]))} |")
    L += ["", "## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)", "", "| variant | skin | rule " + hdr,
          "|---|---|---|---|---|---|---|---|---|"]
    for v in variants:
        for sk in skins:
            for r in RULES:
                it = [x for x in items(S, v, sk, r) if x["clean"]]
                if it:
                    L.append(f"| {v} | {sk} | {r} | {fmt(stats([x['est'] for x in it], [x['gt'] for x in it]))} |")
    for lab, flt in (("isolated (stack_frac<0.1)", lambda x: x["stack"] < 0.1), ("stacked (>=0.1)", lambda x: x["stack"] >= 0.1), ("rigid", lambda x: x["rigid"]),
                     ("soft", lambda x: not x["rigid"] and not x["topping"]), ("sauce/topping", lambda x: x["topping"])):
        L += ["", f"### clean subset: {lab}", "", "| variant | rule " + hdr, "|---|---|---|---|---|---|---|---|"]
        for v in variants:
            for r in RULES:
                it = [x for x in items(S, v, "skin4", r) if x["clean"] and flt(x)]
                if it:
                    L.append(f"| {v} | {r} | {fmt(stats([x['est'] for x in it], [x['gt'] for x in it]))} |")
        it = [x for x in items(S, variants[0], "skin4", "a") if x["clean"] and flt(x)]
        if it:
            L.append(f"| baseline R4 stack | - | {fmt(stats([x['r4'] for x in it], [x['gt'] for x in it]))} |")
    base = items(S, variants[0], skins[0], "a")
    L += ["", "Baselines on the same items: R4 stack " + fmt(stats([x['r4'] for x in base], [x['gt'] for x in base])), ""]
    it0 = [x for x in base if x["clean"]]
    L += ["Clean-mesh subset (|mesh/gt-1|<8%): R4 stack " + fmt(stats([x['r4'] for x in it0], [x['gt'] for x in it0])), ""]
    if a.pred:
        P = {}
        for r in csv.DictReader(open(a.pred)):
            P[(r.get("scene_id") or r["scene"]).split(":")[-1], int(r["item_id"])] = float(r.get("pred_ml") or r.get("vol_best") or r["vol_learned_model"])
        pm = [(x, P[(x["scene"], x["id"])]) for x in base if (x["scene"], x["id"]) in P]
        if pm:
            L += ["Learned model on the same items: " + fmt(stats([p for _, p in pm], [x['gt'] for x, _ in pm])), ""]
    L += ["## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)", "",
          "| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |", "|---|---|---|---|"]
    for v in variants:
        for r in RULES:
            it = items(S, v, "skin4", r)
            if not it:
                continue
            ape = np.array([abs(x["est"] / x["gt"] - 1) for x in it])
            ap4 = np.array([abs(x["r4"] / x["gt"] - 1) for x in it])
            sc_ = [x["scene"] for x in it]
            d1 = boot(ape, ap4, sc_)
            s2 = "n/a"
            if a.pred:
                k = [i for i, x in enumerate(it) if (x["scene"], x["id"]) in P]
                if len(k) > 5:
                    apl = np.array([abs(P[(it[i]["scene"], it[i]["id"])] / it[i]["gt"] - 1) for i in k])
                    d2 = boot(ape[k], apl, [sc_[i] for i in k])
                    s2 = f"{d2[0] * 100:+.1f} [{d2[1] * 100:+.1f}, {d2[2] * 100:+.1f}]"
            L.append(f"| {v} | {r} | {d1[0] * 100:+.1f} [{d1[1] * 100:+.1f}, {d1[2] * 100:+.1f}] | {s2} |")
    L += ["", "## Scene-total error (sum over ALL items of a scene, rule volumes vs sum of gt_ml; median over scenes of |est/gt - 1| and signed)", "", "| variant | rule | scenes | median abs | median signed |", "|---|---|---|---|---|"]
    for v in variants:
        for r in RULES:
            e = []
            for sc in S:
                vv = sc["variants"].get(v, {}).get("skin4")
                if vv is None:
                    continue
                gtt = sum((i.get("gt_ml") or 0) for i in sc["items"].values())
                est = sum(vv["vol"][r].get(k, 0.0) for k in sc["items"])
                if gtt > 0:
                    e.append(est / gtt - 1)
            if e:
                L.append(f"| {v} | {r} | {len(e)} | {np.median(np.abs(e)) * 100:.1f} | {np.median(e) * 100:+.1f} |")
    L += ["", "## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)", "",
          "| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |", "|---|---|---|---|---|---|---|---|---|"]
    for v in variants:
        for sk in skins:
            for r in RULES:
                p, q, t, _ = decomposition(S, v, sk, r)
                if len(p):
                    L.append(f"| {v} | {sk} | {r} | {len(p)} | {np.median(abs(p)) * 100:.1f} | {np.median(abs(q)) * 100:.1f} | {np.median(abs(t)) * 100:.1f} | "
                             f"{np.percentile(abs(p), 90) * 100:.1f} | {np.percentile(abs(q), 90) * 100:.1f} |")
    L += ["", "## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair", "",
          "| variant | skin | rule | pair kind | n item-sides | median | p90 |", "|---|---|---|---|---|---|---|"]
    for v in variants[:2] + variants[-1:]:
        for sk in skins[1:2]:
            for r in RULES:
                _, _, _, pr = decomposition(S, v, sk, r)
                for cat in ["all"] + sorted({x["cat"] for x in pr}):
                    f = np.array([y for x in pr if cat in ("all", x["cat"]) for y in (x["fx"], x["fy"])])
                    if len(f):
                        L.append(f"| {v} | {sk} | {r} | {cat} | {len(f)} | {np.median(f) * 100:.1f} | {np.percentile(f, 90) * 100:.1f} |")
    L += ["", "## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh", ""]
    for lv in ("L0", "L1", "L2"):
        rr = [x["reg"] for x in items(S, lv, skins[0], "a") if x["reg"]]
        if rr:
            L.append(f"- {lv}: n={len(rr)} cen_err med {np.median([r['cen_err_mm'] for r in rr]):.1f} (p90 {np.percentile([r['cen_err_mm'] for r in rr], 90):.1f}) mm, "
                     f"resid med {np.median([r['resid_mm'] for r in rr]):.2f} mm, scale med {np.median([r['s'] for r in rr]):.3f}, "
                     f"free-space violation med {np.median([r['free_viol'] for r in rr]):.3f}, sec med {np.median([r['sec'] for r in rr]):.0f}")
    L.append("")
    L.append("Scene budget: S volume vs sum GT per scene (median ratio) = " + f"{np.median([sc['S_ml'] / max(sum((i.get('gt_ml') or 0) for i in sc['items'].values()), 1e-9) for sc in S]):.3f}")
    L.append("Unclaimed fraction of S (b, skin4, L1) median: " + f"{np.median([sc['variants'].get('L1', sc['variants'][variants[0]]).get('skin4', {}).get('unclaimed_frac', np.nan) for sc in S]):.3f}")
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
