"""Analysis for results/user_hints/PLATED_NAMING_VALIDATE_PREREG.md (CPU). cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.plated_validate_analysis -> plated_validate/analysis.json"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

from eval.mf3d_e2e_report import toks
from eval.user_hints.plated_validate import MN, PN, V, prefix_match

J = json.loads((V / "judged.json").read_text())
INV = {(k, r["scene"]): r for k, v in json.loads((V.parents[1] / "synth_v5" / "inventory_existing.json").read_text()).items() for r in v}
verdict = lambda a, b: J.get(f"{a}\t{b}", "no")    # noqa: E731
SC = {
    "token": lambda a, b: bool(toks(a) & toks(b)),
    "prefix": lambda a, b: bool(toks(a) & toks(b)) or prefix_match(a, b),
    "judge_yes": lambda a, b: verdict(a, b) == "yes",
    "judge_lenient": lambda a, b: verdict(a, b) in ("yes", "partial"),
}


def boot(units, f, n=2000, seed=0):
    """units: list of per-cluster lists; f(list of units) -> float."""
    rng = np.random.default_rng(seed); v = [f([units[i] for i in rng.integers(0, len(units), len(units))]) for _ in range(n)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def plated():
    S = []
    for f in sorted(PN.glob("*.json")):
        d = json.loads(f.read_text()); m = d["meta"]
        names = [i["name"] for i in d["h0"]["items"]] if "err" not in d["h0"] else []
        src = {}
        for it in INV[(m["set"], m["scene"])]["items"]:
            src.setdefault(it["name"], set()).add("nv3d" if it["source"] == "nv3d" else "procedural")
        S.append(dict(id=f.stem, names=names, gt=m["oracle"], src={g: ("mixed" if len(src.get(g, {"?"})) > 1 else next(iter(src.get(g, {"unknown"})))) for g in m["oracle"]}))
    return S


def mf3d():
    from eval.mf3d_density_v2 import cat_of
    M = []
    for sub in ("signals_dev", "signals_heldout"):
        for f in sorted((MN / sub).glob("*.json")):
            d = json.loads(f.read_text()); key = f.stem
            names = [i["name"] for i in d["h0"]["items"]] if "err" not in d["h0"] else []
            M.append(dict(id=key, names=names, gt=[cat_of(key)], tok_gt=toks(cat_of(key)) | toks(key.split("__")[1])))
    return M


def sc_metrics(units, sc):
    """per unit: recall, precision, top; sc(a, b) -> bool; GT list per unit, names list per unit."""
    for u in units:
        tk = u.get("tok_gt")
        m = (lambda a, b: bool(toks(a) & tk)) if (sc == "token" and tk is not None) else SC[sc]
        u["rec"] = [any(m(n, g) for n in u["names"]) for g in u["gt"]]
        u["cor"] = [any(m(n, g) for g in u["gt"]) for n in u["names"]]


def summarize(units, key="recall"):
    rec = [np.mean(u["rec"]) for u in units]; pre = [np.mean(u["cor"]) if u["names"] else 0.0 for u in units]
    top = [float(bool(u["cor"]) and u["cor"][0]) for u in units]
    ni = sum(len(u["gt"]) for u in units); nn = sum(len(u["names"]) for u in units)
    out = dict(n=len(units), recall_macro=float(np.mean(rec)), precision_macro=float(np.mean(pre)), recall_micro=sum(sum(u["rec"]) for u in units) / ni,
               precision_micro=sum(sum(u["cor"]) for u in units) / max(nn, 1), top=float(np.mean(top)))
    out["recall_macro_ci"] = boot(list(zip(rec)), lambda us: float(np.mean([u[0] for u in us])))
    out["precision_macro_ci"] = boot(list(zip(pre)), lambda us: float(np.mean([u[0] for u in us])))
    out["top_ci"] = boot(list(zip(top)), lambda us: float(np.mean([u[0] for u in us])))
    mi = [(sum(u["rec"]), len(u["gt"])) for u in units]
    out["recall_micro_ci"] = boot(mi, lambda us: sum(a for a, _ in us) / sum(b for _, b in us))
    return out


def diff_ci(a, b, n=4000, seed=0):
    """unpaired bootstrap of mean(a)-mean(b), a and b arrays of 0/1."""
    rng = np.random.default_rng(seed); a = np.array(a, float); b = np.array(b, float)
    v = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean() for _ in range(n)]
    return float(a.mean() - b.mean()), [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [float((c - h) / d), float((c + h) / d)]


def main():
    R = {}
    # ---- calibration
    S = json.loads((V / "calib_sample.json").read_text()); H = json.loads((V / "calib_hand.json").read_text())
    h = [H[str(x["id"])] for x in S]; j = [verdict(x["a"], x["b"]) for x in S]
    L = ["yes", "partial", "no"]
    R["calib"] = dict(agree=float(np.mean([a == b for a, b in zip(h, j)])), kappa3=float(cohen_kappa_score(h, j)), kappa_bin=float(cohen_kappa_score([a == "yes" for a in h], [b == "yes" for b in j])),
                      confusion_hand_rows_judge_cols={a: {b: sum(x == a and y == b for x, y in zip(h, j)) for b in L} for a in L},
                      by_stratum={s: float(np.mean([h[i] == j[i] for i, x in enumerate(S) if x["stratum"] == s])) for s in ("token", "prefix_only", "none")},
                      gate_pass=bool(cohen_kappa_score(h, j) >= 0.7), judge_dist=dict(Counter(j)), hand_dist=dict(Counter(h)))
    P, M = plated(), mf3d()
    R["n_unparsed"] = sum(not v in ("yes", "no", "partial") for v in J.values())
    # ---- scorers
    R["plated"], R["mf3d"], R["plated_single"] = {}, {}, {}
    for sc in SC:
        sc_metrics(P, sc); R["plated"][sc] = summarize(P)
        sc_metrics(M, sc); R["mf3d"][sc] = summarize(M)
        R["plated_single"][sc] = summarize([u for u in P if len(u["gt"]) == 1])
        if sc == "judge_yes":
            tp = [float(bool(u["cor"]) and u["cor"][0]) for u in P if len(u["gt"]) == 1]; ta = [float(bool(u["cor"]) and u["cor"][0]) for u in P]
            tm = [float(bool(u["cor"]) and u["cor"][0]) for u in M]
            R["diff_top_single_vs_mf3d"] = diff_ci(tp, tm); R["diff_top_all_vs_mf3d"] = diff_ci(ta, tm)
            ip = [float(r) for u in P for r in u["rec"]]; im = [float(r) for u in M for r in u["rec"]]
            R["diff_recall_micro_vs_mf3d"] = diff_ci(ip, im)
    # token MF3D: original-style scorer (cat tokens | key suffix tokens) handled in sc_metrics via tok_gt
    # ---- failure breakdown on judge_yes misses
    sc_metrics(P, "judge_yes")
    rows = []
    for u in P:
        for g, r in zip(u["gt"], u["rec"]):
            if r:
                continue
            best = "partial" if any(verdict(n, g) == "partial" for n in u["names"]) else "no"
            gen = bool(re.search(r"[-\d]|procedural", g))
            rows.append(dict(scene=u["id"], gt=g, src=u["src"][g], label="generator" if gen else "natural", best=best, n_names=len(u["names"]), n_gt=len(u["gt"])))
    R["n_missed_judge"] = len(rows); R["n_gt_items"] = sum(len(u["gt"]) for u in P)
    tab = defaultdict(int)
    for r in rows:
        tab[f'{r["src"]}|{r["label"]}|{r["best"]}'] += 1
    R["miss_table"] = dict(sorted(tab.items()))
    tot_by = Counter(); 
    for u in P:
        for g in u["gt"]:
            tot_by[u["src"][g]] += 1
    R["gt_by_src"] = dict(tot_by)
    R["miss_by_src"] = dict(Counter(r["src"] for r in rows))
    R["recall_by_src"] = {s: 1 - R["miss_by_src"].get(s, 0) / n for s, n in tot_by.items()}
    R["miss_by_label"] = dict(Counter(r["label"] for r in rows))
    gl = Counter(); 
    for u in P:
        for g in u["gt"]:
            gl["generator" if re.search(r"[-\d]|procedural", g) else "natural"] += 1
    R["gt_by_label"] = dict(gl); R["recall_by_label"] = {k: 1 - R["miss_by_label"].get(k, 0) / n for k, n in gl.items()}
    R["miss_partial_share"] = sum(r["best"] == "partial" for r in rows) / len(rows)
    # name side: VLM names judged yes / partial / no against best GT
    nm = Counter()
    for u in P:
        for n in u["names"]:
            vs = [verdict(n, g) for g in u["gt"]]
            nm["yes" if "yes" in vs else "partial" if "partial" in vs else "no"] += 1
    R["names_by_verdict"] = dict(nm)
    # most frequent missed items with best verdict
    R["miss_top"] = Counter(r["gt"] for r in rows).most_common(15)
    R["nohit_top_names"] = Counter(n for u in P for n in u["names"] if not any(verdict(n, g) != "no" for g in u["gt"])).most_common(12)
    # undercount: names fewer than GT
    R["undercount_scenes"] = sum(len(u["names"]) < len(u["gt"]) for u in P)
    # ---- audit
    K = json.loads((V / "audit_key.json").read_text()); A = json.loads((V / "audit_ratings.json").read_text())
    aud = defaultdict(Counter)
    for x in K:
        aud[x["status"]][A[x["id"]]] += 1
    R["audit"] = {s: {str(k): v for k, v in sorted(c.items())} for s, c in aud.items()}
    nm_ = sum(aud["missed"].values())
    R["audit_missed_unrecognizable_share"] = [aud["missed"][0] / nm_, *wilson(aud["missed"][0], nm_)]
    R["audit_missed_recognizable_share"] = [aud["missed"][2] / nm_, *wilson(aud["missed"][2], nm_)]
    R["audit_missed_ge1_share"] = [(aud["missed"][1] + aud["missed"][2]) / nm_, *wilson(aud["missed"][1] + aud["missed"][2], nm_)]
    # audit items under the judge: were token-missed audit items recalled by the judge, and rating vs judge status
    rec_j = {(u["id"], g): r for u in P for g, r in zip(u["gt"], u["rec"])}
    al = []
    for x in K:
        al.append(dict(id=x["id"], gt=x["gt"], scene=x["scene"], status=x["status"], rating=A[x["id"]], judge_recalled=bool(rec_j[(x["scene"], x["gt"])]), src=[u for u in P if u["id"] == x["scene"]][0]["src"][x["gt"]]))
    R["audit_rows"] = al
    R["audit_judge_cross"] = {f'{a["status"]}|rating{a["rating"]}|judge_{"yes" if a["judge_recalled"] else "no"}': 0 for a in al}
    for a in al:
        R["audit_judge_cross"][f'{a["status"]}|rating{a["rating"]}|judge_{"yes" if a["judge_recalled"] else "no"}'] += 1
    # judge-missed audit items only
    jm = [a for a in al if not a["judge_recalled"]]
    R["audit_judge_missed_rating"] = dict(Counter(a["rating"] for a in jm))
    (V / "analysis.json").write_text(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    (V / "missed_rows.json").write_text(json.dumps(rows, indent=0))
    print(json.dumps({k: v for k, v in R.items() if k not in ("audit_rows",)}, indent=1, default=str))


if __name__ == "__main__":
    main()
