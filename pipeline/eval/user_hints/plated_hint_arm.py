"""Plated user-hint arm (OPTIMISTIC, CPU): PLATED_NAMING_VALIDATE_PREREG section 6. cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.plated_hint_arm -> plated_validate/hint_arm.json
Volumes = arm C1 oracle-name SAM replay (matched kept items); names = VLM names assigned to items (judge verdicts) vs E1-simulated typed names fused with F1 / F0; reference = same volume priced under the GT name."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "results" / "robustness"))
import strata                                                       # noqa: E402
from strata import DEV, ov_for                                      # noqa: E402

from eval.honest_metric import scene_rows                           # noqa: E402
from eval.mass_budget import mass_for                               # noqa: E402
from eval.mf3d_e2e_report import toks                               # noqa: E402
from eval.user_hints import e1                                      # noqa: E402
from eval.user_hints.plated_validate import PN, V                   # noqa: E402
from foodscan import name_fusion as NFu                             # noqa: E402
from foodscan.nutrition import generic_per100g, local_per100g      # noqa: E402

J = json.loads((V / "judged.json").read_text())
verdict = lambda a, b: J.get(f"{a}\t{b}", "no")                      # noqa: E731
RANK = {"yes": 2, "partial": 1, "no": 0}
SEEDS = range(5)


def kcal(name, vol, fp, hh):
    n = e1.eff(name)
    m = mass_for(n, vol, fp, hh)["mass_g"]
    per = generic_per100g() if n == "food" else (local_per100g(n) or generic_per100g())
    return m * per["kcal"] / 100.0


def assign(vlm_names, gts):
    """GT name -> (VLM name or 'food', best verdict). Best judge verdict first; unmatched GT names take unused VLM names in listed order."""
    a, used = {}, set()
    for g in gts:
        best = max(vlm_names, key=lambda n: RANK[verdict(n, g)], default=None)
        if best is not None and RANK[verdict(best, g)] > 0:
            a[g] = (best, verdict(best, g)); used.add(best)
    for g in gts:
        if g not in a:
            free = [n for n in vlm_names if n not in used]
            if free:
                a[g] = (free[0], "no"); used.add(free[0])
            else:
                a[g] = ("food", "no")
    return a


def main():
    rows = []
    for f in sorted(PN.glob("*.json")):
        d = json.loads(f.read_text()); m = d["meta"]; scn = f"{m['set']}:{m['scene']}"
        rf = sorted((DEV / "runs" / "C1").glob(f"{m['set']}/{m['scene']}.json"))
        if not rf:
            continue
        j = json.loads(rf[0].read_text()); ov = ov_for(DEV / "ov", "C1", scn)
        rws, _ = scene_rows(j, scn, ov=ov, require_source=True)
        vlm = [i["name"] for i in d["h0"]["items"]] if "err" not in d["h0"] else []
        A = assign(vlm, m["oracle"])
        gname = {g["id"]: g["name"] for g in j["gt_match"]["gt_items"]}
        kept = {int(i["id"]): i for i in j["items"]}
        for r in rws:
            if r["missed"] or r["item"] not in kept:
                continue
            it = kept[r["item"]]; g = gname[r["gid"]]
            vol = float(it.get("volume_carved_ml") if it.get("volume_carved_ml") is not None else it["volume_ml"])
            fp, hh = it.get("footprint_cm2"), it.get("height_mm")
            v, vv = A[g]
            rec = dict(key=f"{scn}:{r['gid']}", name_o=g, tok_gt=toks(g))
            ko = kcal(g, vol, fp, hh); kv = kcal(v, vol, fp, hh)
            row = dict(scene=scn, g=g, vlm=v, vlm_verdict=vv, ko=ko, kv=kv, src=j["gt_match"]["gt_items"][[x["id"] for x in j["gt_match"]["gt_items"]].index(r["gid"])]["source"], arms={})
            for prof, s in e1.PROFILES.items():
                for seed in SEEDS:
                    kind, t = e1.draw_name(rec, seed, s)
                    k1 = kcal(NFu.f1(v, t), vol, fp, hh) if t else kv
                    k0 = kcal(t, vol, fp, hh) if t else kv
                    row["arms"][f"{prof}|{seed}"] = [k1, k0, kind, (NFu.f1(v, t) != v) if t else False]
            rows.append(row)
    n0 = len(rows); rows = [r for r in rows if r["ko"] > 0]; print("dropped ko<=0 rows:", n0 - len(rows))
    print(len(rows), "matched item rows", len({r["scene"] for r in rows}), "scenes")
    ape = lambda k, o: 100 * abs(k / o - 1)                           # noqa: E731
    sc_ids = sorted({r["scene"] for r in rows}); by_sc = defaultdict(list)
    for r in rows:
        by_sc[r["scene"]].append(r)
    out = {"dropped_ko_zero": n0 - len(rows), "n_items": len(rows), "n_scenes": len(sc_ids), "vlm_verdict": {k: sum(r["vlm_verdict"] == k for r in rows) for k in RANK}}

    def stat(scenes, prof, arm):          # arm: 'vlm' | 'f1' | 'f0'
        it, dish = [], []
        for sc in scenes:
            R = by_sc[sc]; ks, ko = 0.0, 0.0
            for r in R:
                if arm == "vlm":
                    a = [r["kv"]]
                else:
                    a = [r["arms"][f"{prof}|{s}"][0 if arm == "f1" else 1] for s in SEEDS]
                it += [ape(x, r["ko"]) for x in a]
            for s in (SEEDS if arm != "vlm" else [0]):
                ks = sum((r["kv"] if arm == "vlm" else r["arms"][f"{prof}|{s}"][0 if arm == "f1" else 1]) for r in R); ko = sum(r["ko"] for r in R)
                dish.append(ape(ks, ko))
        return float(np.median(it)), float(np.mean(it)), float(np.median(dish))

    rng = np.random.default_rng(0); idx = [rng.integers(0, len(sc_ids), len(sc_ids)) for _ in range(300)]
    res = {}
    for prof in e1.PROFILES:
        res[prof] = {}
        base = stat(sc_ids, prof, "vlm")
        res[prof]["vlm"] = dict(item_median=base[0], item_mean=base[1], dish_median=base[2])
        for arm in ("f1", "f0"):
            pt = stat(sc_ids, prof, arm)
            dl = [tuple(np.array(stat([sc_ids[i] for i in ix], prof, arm)) - np.array(stat([sc_ids[i] for i in ix], prof, "vlm"))) for ix in idx]
            dl = np.array(dl)
            res[prof][arm] = dict(item_median=pt[0], item_mean=pt[1], dish_median=pt[2],
                                  delta_item_median=[pt[0] - base[0], *np.percentile(dl[:, 0], [2.5, 97.5]).tolist()],
                                  delta_item_mean=[pt[1] - base[1], *np.percentile(dl[:, 1], [2.5, 97.5]).tolist()],
                                  delta_dish_median=[pt[2] - base[2], *np.percentile(dl[:, 2], [2.5, 97.5]).tolist()])
    out["by_profile"] = res
    # strata at MED, F1: items whose VLM name was judged yes / partial / no
    st = {}
    for v in ("yes", "partial", "no"):
        R = [r for r in rows if r["vlm_verdict"] == v]
        if R:
            a_v = [ape(r["kv"], r["ko"]) for r in R]; a_f = [ape(r["arms"][f"MED|{s}"][0], r["ko"]) for r in R for s in SEEDS]
            st[v] = dict(n=len(R), vlm_median=float(np.median(a_v)), f1_median=float(np.median(a_f)), vlm_mean=float(np.mean(a_v)), f1_mean=float(np.mean(a_f)))
    out["strata_med_f1_by_vlm_verdict"] = st
    # how often did F1 switch the lookup name vs VLM; typed kinds at MED
    from collections import Counter
    out["med_typed_kinds"] = dict(Counter(r["arms"][f"MED|{s}"][2] for r in rows for s in SEEDS))
    out["med_f1_switched_share"] = float(np.mean([r["arms"][f"MED|{s}"][3] for r in rows for s in SEEDS]))
    # fraction of items where the typed name equals the GT name or where g not in NAMES table
    out["gt_name_in_E1_NAMES_share"] = float(np.mean([r["g"] in e1.NAMES for r in rows]))
    (V / "hint_arm.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
