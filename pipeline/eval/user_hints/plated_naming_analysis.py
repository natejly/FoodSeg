"""Analysis of the plated naming run per results/user_hints/PLATED_NAMING_PREREG.md. CPU only.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.plated_naming_analysis      # reads results/user_hints/plated_naming/signals/*.json, writes results.json
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from eval.mass_budget import mass_for
from eval.mf3d_e2e_report import toks
from eval.samlift_dump import EXTRA_PROMPTS
from eval.user_hints import e1b
from eval.user_hints import naming_analysis as NA
from eval.user_hints import naming_features as NF
from eval.user_hints.e1 import UH, eff
from foodscan import segment
from foodscan.naming import GENERIC

D = UH / "plated_naming"


def match(n: str, g: str) -> bool:          # == e1.name_ok(rec with tok_gt = toks(g), n)
    return bool(toks(n) & toks(g))


def prompts(oracle):
    out = []
    for p in [segment.FOOD, *segment.prompt_names(oracle, 0, False), *segment.CONTAINER_PROMPTS, *segment.CLUTTER_PROMPTS, *EXTRA_PROMPTS]:
        if p not in out:
            out.append(p)
    return out


def hy(s):
    return s.replace("-", " ")


def cluster_boot(y, g, f, n=2000, seed=0):
    rng = np.random.default_rng(seed); g = np.array(g); cs = sorted(set(g)); idx = {c: np.where(g == c)[0] for c in cs}; v = []
    for _ in range(n):
        ii = np.concatenate([idx[c] for c in rng.choice(cs, len(cs))])
        r = f(ii)
        if r is not None:
            v.append(r)
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def main():
    files = sorted((D / "signals").glob("*.json"))
    scenes = []
    for f in files:
        d = json.loads(f.read_text()); m = d["meta"]
        ok = "err" not in d.get("h0", {"err": 1})
        items = d["h0"]["items"] if ok else []
        scenes.append(dict(id=f.stem, d=d, ok=ok, items=items, names=[i["name"] for i in items], gt=m["oracle"], n_gt=len(m["oracle"]), n_inst=len(m["items"])))
    S = len(scenes)
    # ---- per scene matching
    for s in scenes:
        s["rec_gt"] = [any(match(n, g) for n in s["names"]) for g in s["gt"]]
        s["corr"] = [any(match(n, g) for g in s["gt"]) for n in s["names"]]
        s["merged"] = [n for n in s["names"] if sum(match(n, g) for g in s["gt"]) >= 2]
        s["missed"] = [g for g, r in zip(s["gt"], s["rec_gt"]) if not r]
        s["halluc"] = [n for n, c in zip(s["names"], s["corr"]) if not c]
        s["recall"] = np.mean(s["rec_gt"]); s["prec"] = np.mean(s["corr"]) if s["names"] else 0.0
        s["cerr"] = len(s["names"]) - s["n_gt"]
    ids = [s["id"] for s in scenes]
    boot = lambda vals: cluster_boot(None, ids, lambda ii: float(np.mean([vals[i] for i in ii])))   # noqa: E731
    R = {"n_scenes": S, "n_failed": sum(not s["ok"] for s in scenes), "n_gt_items": sum(s["n_gt"] for s in scenes), "n_gt_instances": sum(s["n_inst"] for s in scenes),
         "n_names": sum(len(s["names"]) for s in scenes)}
    rec, pre = [s["recall"] for s in scenes], [s["prec"] for s in scenes]
    R["recall_macro"] = [float(np.mean(rec)), *boot(rec)]; R["precision_macro"] = [float(np.mean(pre)), *boot(pre)]
    R["recall_micro"] = sum(sum(s["rec_gt"]) for s in scenes) / R["n_gt_items"]
    R["precision_micro"] = sum(sum(s["corr"]) for s in scenes) / max(R["n_names"], 1)
    R["scene_perfect"] = float(np.mean([s["recall"] == 1 and s["prec"] == 1 for s in scenes]))
    R["scene_full_recall"] = float(np.mean([s["recall"] == 1 for s in scenes]))
    by_n = {}
    for k in sorted({s["n_gt"] for s in scenes}):
        ss = [s for s in scenes if s["n_gt"] == k]
        by_n[k] = {"scenes": len(ss), "items": sum(s["n_gt"] for s in ss), "recall": float(np.mean([s["recall"] for s in ss])), "precision": float(np.mean([s["prec"] for s in ss])), "mean_names": float(np.mean([len(s["names"]) for s in ss]))}
    R["by_n_gt"] = by_n
    ce = [s["cerr"] for s in scenes]
    R["count_err"] = {"mean_signed": [float(np.mean(ce)), *boot(ce)], "mean_abs": float(np.mean(np.abs(ce))), "exact": float(np.mean(np.array(ce) == 0)), "hist": dict(sorted(Counter(ce).items()))}
    R["merged_names"] = sum(len(s["merged"]) for s in scenes); R["scenes_with_merged"] = sum(bool(s["merged"]) for s in scenes)
    R["missed_items"] = sum(len(s["missed"]) for s in scenes); R["halluc_names"] = sum(len(s["halluc"]) for s in scenes)
    R["generic_names"] = sum(eff(n) == "food" for s in scenes for n in s["names"])
    first = [bool(s["names"]) and s["corr"][0] for s in scenes]
    R["first_name_correct"] = float(np.mean(first))
    R["first_name_correct_n_gt1"] = float(np.mean([f for f, s in zip(first, scenes) if s["n_gt"] == 1])) if any(s["n_gt"] == 1 for s in scenes) else None
    # ---- replayable fraction
    tot = rep = rep_h = n_or = n_gen = 0; sc_all = 0; sc_all_h = 0; sc_nonempty = 0
    for s in scenes:
        P = set(prompts(s["gt"])); Ph = {hy(p) for p in P}; Po = {segment.simplify(g, False) for g in s["gt"]}
        cl = [segment.simplify(n, False) for n in s["names"]]
        a = [c in P for c in cl]; b = [hy(c) in Ph for c in cl]
        tot += len(cl); rep += sum(a); rep_h += sum(b)
        n_or += sum(c in Po for c in cl); n_gen += sum((c in P) and c not in Po for c in cl)
        s["replay"] = a
        if cl:
            sc_nonempty += 1; sc_all += all(a); sc_all_h += all(b)
    R["replay"] = {"names": tot, "exact": rep, "frac": rep / max(tot, 1), "exact_hyphen_as_space": rep_h, "frac_hyphen": rep_h / max(tot, 1), "equal_oracle_name": n_or, "equal_generic_container_clutter_extra": n_gen,
                   "scenes_all_replayable": sc_all, "scenes_all_replayable_hyphen": sc_all_h, "scenes_nonempty": sc_nonempty,
                   "distinct_unreplayable": Counter(segment.simplify(n, False) for s in scenes for n, a in zip(s["names"], s["replay"]) if not a).most_common(25)}
    # ---- frozen detector, out of domain, per VLM name
    fz = json.loads((UH / "naming" / "frozen_model.json").read_text())
    recs, y, g, first_flag = [], [], [], []
    for s in scenes:
        for j, (it, c) in enumerate(zip(s["items"], s["corr"])):
            d2 = dict(s["d"]); d2["h0"] = dict(s["d"]["h0"], items=[it] + [x for x in s["items"] if x is not it])
            r = dict(name_v=it["name"], votes=float(it.get("votes", 0.5)), nf=NF.features(d2))
            r["margin"] = e1b.margin(r["name_v"]) if eff(r["name_v"]) != "food" else 0.0
            r["fallback"] = float(mass_for(r["name_v"], 100.0, 50.0, 20.0).get("mass_confidence", 1.0) <= 0.35)
            recs.append(r); y.append(float(not c)); g.append(s["id"]); first_flag.append(j == 0)
    y = np.array(y); g = np.array(g); first_flag = np.array(first_flag)
    p = NA.override(recs, NA.apply_frozen(fz, recs, ["s3", "s4"]))
    vs = np.array([1.0 if eff(r["name_v"]) == "food" else 1 - r["votes"] for r in recs])
    det = {"n_names": len(y), "n_wrong": int(y.sum()), "base_rate": float(y.mean())}
    if 0 < y.sum() < len(y):
        auc = lambda sc, m=slice(None): roc_auc_score(y[m], sc[m])      # noqa: E731
        det["auroc"] = [float(auc(p)), *cluster_boot(y, g, lambda ii: roc_auc_score(y[ii], p[ii]) if 0 < y[ii].sum() < len(ii) else None)]
        det["auprc"] = float(average_precision_score(y, p))
        det["votes_only_auroc"] = [float(auc(vs)), *cluster_boot(y, g, lambda ii: roc_auc_score(y[ii], vs[ii]) if 0 < y[ii].sum() < len(ii) else None)]
        fm = first_flag
        if 0 < y[fm].sum() < fm.sum():
            det["first_name"] = {"n": int(fm.sum()), "n_wrong": int(y[fm].sum()), "auroc": float(roc_auc_score(y[fm], p[fm])), "votes_only": float(roc_auc_score(y[fm], vs[fm]))}
        det["mean_p_wrong"] = float(p[y == 1].mean()), float(p[y == 0].mean())
        det["informative"] = bool(y.sum() >= 20)
    R["detector"] = det
    # ---- failure examples: first 6 by sorted scene id per category
    ex = lambda key, fn: [fn(s) for s in scenes if s[key]][:6]      # noqa: E731
    R["examples"] = {"merged": ex("merged", lambda s: {"scene": s["id"], "gt": s["gt"], "names": s["names"], "merged": s["merged"]}),
                     "missed": ex("missed", lambda s: {"scene": s["id"], "gt": s["gt"], "names": s["names"], "missed": s["missed"]}),
                     "halluc": ex("halluc", lambda s: {"scene": s["id"], "gt": s["gt"], "names": s["names"], "halluc": s["halluc"]})}
    R["missed_gt_names"] = Counter(g for s in scenes for g in s["missed"]).most_common(15)
    R["halluc_name_counts"] = Counter(n for s in scenes for n in s["halluc"]).most_common(15)
    (D / "results.json").write_text(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


if __name__ == "__main__":
    main()
