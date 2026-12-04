"""INDEPENDENT recomputation of the FROZEN-1 scoring statistics from the PUBLISHED ROW TABLES (docs/CONFIRM_PREREG.md 8.2 item 6, docs/FROZEN_AUDIT.md).

numpy, csv and json only: this file imports NOTHING from eval.frozen_score / eval.kcal_e2e_plated / eval.honest_metric.  It re-implements, from the text of
docs/CONFIRM_PREREG.md sections 3.5, 4, 7 (not from the scorer's code), the single-arm and paired statistics, the Holm family, the labels, the harm flags and the shipping rule.

    python pipeline/tools/audit_recompute.py --rows results/frozen/dev --summary results/frozen/dev/summary.json --out results/frozen/audit/recompute [--boot 10000]

Inputs: rows_items.csv (one row per arm x scene x scored GT item) and rows_scenes.csv (one row per arm x scene).  Per-scan totals (per-scan volume APE, per-plate kcal APE) include
extra items and absorbed fragments that are not item rows, so for those two quantities the scene table's totals are taken as given (everything computed from them is recomputed).
Per-item APE / signed error are RECOMPUTED from V_g, V_hat and the found flag and compared with the table's own columns.
Bootstrap: scenes sorted, drawn with replacement (G draws of G), np.random.default_rng(0) afresh per statistic (the resampled scene indices depend only on G, so they are generated once per G).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

B_DEFAULT = 10000
_IDX_CACHE: dict = {}


def draws(G: int, B: int) -> np.ndarray:
    """B x G matrix of scene indices: row b = rng.integers(0, G, G) of a freshly seeded default_rng(0), consecutive rows (the stream a loop of B calls would give)."""
    k = (G, B)
    if k not in _IDX_CACHE:
        rng = np.random.default_rng(0)
        _IDX_CACHE[k] = np.stack([rng.integers(0, G, G) for _ in range(B)])
    return _IDX_CACHE[k]


def groups(labels) -> list[np.ndarray]:
    lab = np.asarray(labels, object)
    return [np.flatnonzero(lab == s) for s in sorted(set(lab.tolist()))]


def boot_vals(stat, vals_list, labels, B) -> np.ndarray:
    """stat applied to each resample of the (aligned) value arrays; returns the B resampled statistics (stat takes one array per input)."""
    g = groups(labels)
    D = draws(len(g), B)
    out = np.empty(B)
    for b in range(B):
        idx = np.concatenate([g[i] for i in D[b]])
        out[b] = stat(*[v[idx] for v in vals_list])
    return out


def ci1(vals, labels, stat=np.median, B=B_DEFAULT):
    vals = np.asarray(vals, float)
    if not len(vals):
        return (float("nan"),) * 3
    d = boot_vals(lambda x: stat(x), [vals], labels, B)
    return float(stat(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def ci2(a, b, labels, stat=np.median, B=B_DEFAULT):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = boot_vals(lambda x, y: stat(x) - stat(y), [a, b], labels, B)
    p = min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1))
    return {"point": float(stat(a) - stat(b)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": float(p)}


def holm(ps: dict) -> dict:
    order = sorted(ps, key=lambda k: ps[k])
    m = len(order)
    out, run = {}, 0.0
    for r, k in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[k]))
        out[k] = run
    return out


def fnum(x):
    return float("nan") if x in ("", None) else float(x)


class Tab:
    def __init__(self, rows_dir: Path):
        items = list(csv.DictReader(open(Path(rows_dir) / "rows_items.csv")))
        scenes = list(csv.DictReader(open(Path(rows_dir) / "rows_scenes.csv")))
        self.arms = sorted({r["arm"] for r in items})
        self.items, self.scenes = {}, {}
        self.check = {"rows": 0, "ape_col_vs_recomputed_max": 0.0, "signed_col_vs_recomputed_max": 0.0, "missed_scene_share_max_diff": 0.0}
        for a in self.arms:
            rs = sorted([r for r in items if r["arm"] == a], key=lambda r: (r["scene"], int(r["gid"])))
            vg = np.array([fnum(r["V_g"]) for r in rs])
            vh = np.array([fnum(r["V_hat"]) for r in rs])
            found = np.array([int(float(r["found"])) for r in rs])
            vh = np.where(found == 1, vh, 0.0)                                     # a missed item has no estimate (estimate 0)
            ape, sgn = 100 * np.abs(vh / vg - 1), 100 * (vh / vg - 1)              # M5 / M6 (missed: V_hat = 0 -> 100 / -100)
            self.check["rows"] += len(rs)
            self.check["ape_col_vs_recomputed_max"] = max(self.check["ape_col_vs_recomputed_max"], float(np.max(np.abs(ape - np.array([fnum(r["ape"]) for r in rs])))))
            self.check["signed_col_vs_recomputed_max"] = max(self.check["signed_col_vs_recomputed_max"], float(np.max(np.abs(sgn - np.array([fnum(r["signed"]) for r in rs])))))
            self.items[a] = {"family": np.array([str(r.get("family") or "(none)") for r in rs], object), "scene": np.array([r["scene"] for r in rs], object), "gid": np.array([int(r["gid"]) for r in rs]), "ape": ape, "signed": sgn, "found": found,
                             "exact": np.array([int(float(r["exact"])) for r in rs]), "price": np.array([int(float(r["price"])) for r in rs])}
            ss = sorted([r for r in scenes if r["arm"] == a], key=lambda r: r["scene"])
            sc = np.array([r["scene"] for r in ss], object)
            ms_items = np.array([1.0 - self.items[a]["found"][self.items[a]["scene"] == s].mean() for s in sc])
            ms_col = np.array([fnum(r["missed_share"]) for r in ss])
            self.check["missed_scene_share_max_diff"] = max(self.check["missed_scene_share_max_diff"], float(np.max(np.abs(ms_items - ms_col))))
            self.scenes[a] = {"scene": sc, "tot_v_ape": np.array([fnum(r["tot_v_ape"]) for r in ss]), "tot_k_ape": np.array([fnum(r["tot_k_ape"]) for r in ss]),
                              "tot_k_sgn": np.array([fnum(r["tot_k_sgn"]) for r in ss]), "kcal_pop": np.array([int(float(r["kcal_pop"])) for r in ss]), "extras": np.array([fnum(r["extras"]) for r in ss]),
                              "missed": ms_items, "crash": np.array([float(r["status"] != "ok") for r in ss])}

    def iv(self, a, k, mask=None):
        d = self.items[a]
        m = np.ones(len(d["ape"]), bool) if mask is None else mask
        return d[k][m], d["scene"][m]

    def sv(self, a, k, pop=False):
        d = self.scenes[a]
        m = (d["kcal_pop"] == 1) & ~np.isnan(d[k]) if pop else np.ones(len(d[k]), bool)
        return d[k][m], d["scene"][m]


def absolute(T: Tab, a: str, B: int) -> dict:
    ape, sc = T.iv(a, "ape")
    sg, _ = T.iv(a, "signed")
    fo, _ = T.iv(a, "found")
    ex, _ = T.iv(a, "exact")
    pr, _ = T.iv(a, "price")
    fm = fo == 1
    out = {"n_items": len(ape), "n_scenes": len(set(sc.tolist())), "median_ape": ci1(ape, sc, np.median, B), "median_ape_family_clustered": ci1(ape, T.items[a]["family"], np.median, B), "median_signed_found": ci1(sg[fm], sc[fm], np.median, B), "median_signed_all": ci1(sg, sc, np.median, B),
           "missed_share_items": float(1 - fm.mean()), "share_ape_le_10": float((ape <= 10).mean()), "mean_ape_cap100": float(np.minimum(ape, 100).mean()), "p90_ape": float(np.percentile(ape, 90)),
           "rnri_exact": ci1(ex, sc, np.mean, B), "rnri_price": ci1(pr, sc, np.mean, B), "name_acc_found_exact": ci1(ex[fm], sc[fm], np.mean, B), "name_acc_found_price": ci1(pr[fm], sc[fm], np.mean, B)}
    v, s = T.sv(a, "tot_v_ape")
    out["per_scan_volume_ape"] = ci1(v, s, np.median, B)
    k, ks = T.sv(a, "tot_k_ape", pop=True)
    out["per_plate_kcal_ape"] = ci1(k, ks, np.median, B)
    kg, kgs = T.sv(a, "tot_k_sgn", pop=True)
    out["per_plate_kcal_signed"] = ci1(kg, kgs, np.median, B)
    out["extras_per_scene"] = float(T.scenes[a]["extras"].mean())
    out["missed_share_scene_mean"] = float(T.scenes[a]["missed"].mean())
    out["crashed_scenes"] = int(T.scenes[a]["crash"].sum())
    return out


def contrast(T: Tab, b: str, a: str, B: int) -> dict:
    out = {}
    x, sc = T.iv(b, "ape")
    y, _ = T.iv(a, "ape")
    assert (T.items[b]["scene"] == T.items[a]["scene"]).all() and (T.items[b]["gid"] == T.items[a]["gid"]).all()
    out["median_ape"] = {**ci2(x, y, sc, np.median, B), "median_of_item_diffs": float(np.median(x - y)), "share_improved": float(np.mean(x < y)), "share_worse": float(np.mean(x > y))}
    for f in ("exact", "price"):
        x, sc = T.iv(b, f)
        y, _ = T.iv(a, f)
        out[f"rnri_{f}"] = ci2(x, y, sc, np.mean, B)
    fam = T.items[b]["family"]
    out["median_ape_family_clustered"] = ci2(*[T.iv(z, "ape")[0] for z in (b, a)], fam, np.median, B)
    for f in ("exact", "price"):
        out[f"rnri_{f}_family_clustered"] = ci2(*[T.iv(z, f)[0] for z in (b, a)], fam, np.mean, B)
    x, sc = T.iv(b, "signed")
    y, _ = T.iv(a, "signed")
    out["median_signed_all"] = ci2(x, y, sc, np.median, B)
    for f, key, pop in (("tot_v_ape", "per_scan_volume_ape", False), ("tot_k_ape", "per_plate_kcal_ape", True)):
        db, dsa = T.scenes[b], T.scenes[a]
        keep = (np.ones(len(db[f]), bool) if not pop else (db["kcal_pop"] == 1)) & ~np.isnan(db[f]) & ~np.isnan(dsa[f])
        out[key] = ci2(db[f][keep], dsa[f][keep], db["scene"][keep], np.median, B)
    for f, key in (("missed", "missed_share_scene_mean"), ("extras", "extras_per_scene"), ("crash", "crash_share")):
        out[key] = ci2(T.scenes[b][f], T.scenes[a][f], T.scenes[b]["scene"], np.mean, B)
    return out


CONTRASTS = {"C1": ("FROZEN1", "BASE"), "C2": ("CAP", "BASE"), "C3": ("SEG", "BASE"), "C4": ("FROZEN1", "CAP"), "C5": ("FROZEN1", "SEG"), "C6": ("GTM_T2", "GTM_T0"), "C7": ("FROZEN1", "NAM8"), "C9": ("NAM8", "BASE")}


def labels(T: Tab, ab: dict, ct: dict) -> dict:
    """Sections 4.1, 7.1, 7.2, 7.3, 7.4 applied to the recomputed intervals."""
    n_sc = len({s for s in T.scenes["BASE"]["scene"]})
    H = {"n_scenes": n_sc}
    c1 = ct["C1"]["median_ape"]
    lab = "SUPPORTED" if c1["hi"] < 0 else ("NOT SUPPORTED" if c1["lo"] > -2.0 else "INCONCLUSIVE")
    if lab == "NOT SUPPORTED" and n_sc < 100:
        lab = "INCONCLUSIVE"
    H["H1"] = {"label": lab, "point": c1["point"], "lo": c1["lo"], "hi": c1["hi"]}
    ps = {"H2": ct["C6"]["median_ape"]["p"], "H3a": ct["C3"]["rnri_price"]["p"], "H4": ct["C7"]["rnri_price"]["p"], "H5": ct["C1"]["per_plate_kcal_ape"]["p"]}
    adj = holm(ps)
    src = {"H2": (ct["C6"]["median_ape"], -1), "H3a": (ct["C3"]["rnri_price"], +1), "H4": (ct["C7"]["rnri_price"], +1), "H5": (ct["C1"]["per_plate_kcal_ape"], -1)}
    for h, (d, sign) in src.items():
        good = d["point"] * sign > 0
        L = "SUPPORTED" if (adj[h] < 0.05 and good) else ("REVERSED" if (adj[h] < 0.05 and not good) else "NOT SHOWN")
        if h == "H4" and L == "SUPPORTED":
            e = ct["C7"]["rnri_exact"]
            if (e["hi"] < 0 or e["lo"] > 0) and e["point"] < 0:
                L = "SUPPORTED WITH CAVEAT (exact reverses)"
        H[h] = {"label": L, "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "p_holm": adj[h]}
    H["H3b"] = {"label": "NO HARM" if ct["C3"]["median_ape"]["hi"] < 2.0 else "HARM POSSIBLE", "upper": ct["C3"]["median_ape"]["hi"]}
    harm = {}
    for arm, c in (("FROZEN1", "C1"), ("CAP", "C2"), ("SEG", "C3")):
        d = ct[c]
        crit = {1: d["median_ape"]["lo"] > 0, 2: d["per_plate_kcal_ape"]["lo"] > 0, 3: d["rnri_price"]["hi"] < 0,
                4: d["missed_share_scene_mean"]["lo"] > 0 and d["missed_share_scene_mean"]["point"] > 0.02,
                5: d["extras_per_scene"]["lo"] > 0 and d["extras_per_scene"]["point"] > 0.25, 6: d["crash_share"]["point"] > 0.02}
        harm[arm] = [k for k, v in crit.items() if v]
    H["harm"] = harm
    ship = "BASE"
    if H["H1"]["label"] == "SUPPORTED" and not harm["FROZEN1"]:
        ship = "FROZEN1"
    else:
        cand = []
        if ct["C2"]["median_ape"]["hi"] < 0 and not harm["CAP"]:
            cand.append((ab["CAP"]["median_ape"][0], 0, "CAP"))
        if H["H3a"]["label"] == "SUPPORTED" and H["H3b"]["label"] == "NO HARM" and ct["C3"]["per_plate_kcal_ape"]["hi"] < 3.0 and not harm["SEG"]:
            cand.append((ab["SEG"]["median_ape"][0], 1, "SEG"))
        if cand:
            ship = sorted(cand)[0][2]
    H["ships"] = ship
    return H


def flatten(d, pre=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from flatten(v, f"{pre}/{k}")
    elif isinstance(d, (list, tuple)) and d and all(isinstance(x, (int, float)) for x in d):
        for i, x in enumerate(d):
            yield f"{pre}[{i}]", float(x)
    elif isinstance(d, (int, float)) and not isinstance(d, bool):
        yield pre, float(d)
    elif isinstance(d, (str, bool)):
        yield pre, d


def run(rows_dir: Path, summary_path: Path | None, out: Path, B: int) -> dict:
    T = Tab(rows_dir)
    ab = {a: absolute(T, a, B) for a in T.arms}
    ct = {}
    for cid, (b, a) in CONTRASTS.items():
        if b in T.arms and a in T.arms:
            ct[cid] = contrast(T, b, a, B)
    # C8: (FROZEN1 - SEG) - (CAP - BASE), difference of medians of the four arms resampled jointly
    g = groups(T.items["FROZEN1"]["scene"])
    D = draws(len(g), B)
    f1, s0, c0, b0 = (T.items[a]["ape"] for a in ("FROZEN1", "SEG", "CAP", "BASE"))
    d = np.array([(np.median(f1[i]) - np.median(s0[i])) - (np.median(c0[i]) - np.median(b0[i])) for i in (np.concatenate([g[j] for j in D[b]]) for b in range(B))])
    ct["C8"] = {"median_ape": {"point": float((np.median(f1) - np.median(s0)) - (np.median(c0) - np.median(b0))), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5))}}
    H = labels(T, ab, ct)
    res = {"B": B, "absolute": ab, "contrasts": ct, "hypotheses": H, "row_checks": T.check}
    cmp_rows, n_bad = [], 0
    if summary_path is not None and Path(summary_path).exists():
        S = json.loads(Path(summary_path).read_text())
        theirs = dict(flatten({k: S[k] for k in ("absolute", "contrasts", "hypotheses")}))
        mine = dict(flatten({k: res[k] for k in ("absolute", "contrasts", "hypotheses")}))
        for k, v in sorted(mine.items()):
            t = theirs.get(k)
            if t is None:
                cmp_rows.append((k, v, None, "not in summary"))
                continue
            if isinstance(v, str) or isinstance(t, str):
                ok = v == t or (isinstance(v, str) and isinstance(t, str) and v.split(" below")[0] == t.split(" below")[0])
                cmp_rows.append((k, v, t, "ok" if ok else "DISAGREE"))
                n_bad += (not ok)
            elif np.isnan(v) and np.isnan(t):
                cmp_rows.append((k, v, t, "ok"))
            else:
                ok = abs(v - t) <= 1e-9 * max(1.0, abs(t))
                cmp_rows.append((k, v, t, "ok" if ok else f"DISAGREE ({v - t:+.3g})"))
                n_bad += (not ok)
        only_theirs = sorted(set(theirs) - set(mine))
        res["compare"] = {"n_compared": len(cmp_rows), "n_disagree": n_bad, "in_summary_not_recomputed": [k for k in only_theirs if not k.startswith("/hypotheses/harm") and "/runtime_s_median" not in k][:60]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float))
    with open(out.with_suffix(".compare.tsv"), "w") as f:
        f.write("quantity\trecomputed\tsummary\tstatus\n")
        for k, v, t, s in cmp_rows:
            f.write(f"{k}\t{v}\t{t}\t{s}\n")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--summary", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=B_DEFAULT)
    a = ap.parse_args()
    res = run(a.rows, a.summary, a.out, a.boot)
    print("row checks:", res["row_checks"])
    if "compare" in res:
        c = res["compare"]
        print(f"compared {c['n_compared']} quantities; disagreements: {c['n_disagree']}; in summary but not recomputed: {len(c['in_summary_not_recomputed'])}")
    H = res["hypotheses"]
    print("H1", H["H1"]["label"], round(H["H1"]["point"], 3), [round(H["H1"]["lo"], 3), round(H["H1"]["hi"], 3)], "| ships", H["ships"])


if __name__ == "__main__":
    main()
