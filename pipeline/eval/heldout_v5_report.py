"""Tables for run_meal on the v5 held-out scenes: per-item median APE with scene-clustered bootstrap CIs, dish total, matched counts, paired differences.

    python -m eval.heldout_v5_report OUT.md --runs RUNS_ROOT --base LABEL LABEL=TAG/COND[:FIELD] ... [--json OUT.json]

RUNS_ROOT/TAG/COND/<set>/<scene>.json = eval.runmeal_learned_run outputs (or synth_learn.apply outputs: FIELD=volume_learned_ml reads the corrected volume).
Per kept item with >= 1 scored GT item it owns (gt_match): APE = |volume / target_ml - 1|.  Matched = scored GT items whose owner is a kept item.
Dish total per scene: |sum of kept-item volumes / scored GT total - 1|.  CIs: bootstrap over scenes (10000 draws, seed 0, percentile 2.5 / 97.5); paired differences
(config minus base, negative = better) on the (scene, item id) rows both configs have, resampling scenes.  'unmatched = 100 %' adds every scored GT item with no kept owner as 100 % error.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

B, SEED = 10000, 0


def load(root: Path, tag_cond: str, field: str):
    d = root / tag_cond
    out = {}
    for f in sorted(d.rglob("*.json")):
        r = json.loads(f.read_text())
        if "error" in r or not r.get("gt_match"):
            out[f.stem] = {"error": r.get("error", "no gt_match")[:80]}
            continue
        gm = r["gt_match"]
        vol = {int(it["id"]): it.get(field) if it.get(field) is not None else it.get("volume_ml") for it in r["items"]}
        rows = {}
        for k, m in gm["items"].items():
            k = int(k)
            if m["n_gt"] >= 1 and k in vol and vol[k] is not None and m["target_ml"] > 0:
                rows[k] = (float(vol[k]), float(m["target_ml"]), int(m["n_gt"]))
        scored = [g for g in gm["gt_items"] if g["scored"]]
        out[f.stem] = {"rows": rows, "n_scored": len(scored), "n_matched": sum(g["status"] == "matched" for g in scored),
                       "unmatched_gt_ml": [g["volume_ml"] for g in scored if g["status"] != "matched"],
                       "dish_est": float(sum(v for v in vol.values() if v is not None)), "dish_gt": float(gm["scored_total_ml"]),
                       "n_items": len(r["items"]), "seconds": r.get("seconds")}
    return out


def boot(scene_vals: list[np.ndarray], stat=np.median, B=B):
    """scene_vals: one array per scene. -> (point estimate, lo, hi)."""
    rng = np.random.default_rng(SEED)
    n = len(scene_vals)
    pt = float(stat(np.concatenate(scene_vals)))
    draws = np.empty(B)
    for b in range(B):
        draws[b] = stat(np.concatenate([scene_vals[i] for i in rng.integers(0, n, n)]))
    return pt, float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def fmt(t, pct=True, sign=False):
    s = "%+.1f [%+.1f, %+.1f]" if sign else "%.1f [%.1f, %.1f]"
    return s % tuple(100 * x for x in t)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--strict", action="store_true", help="append the strict metric of eval.honest_metric (unmatched / blob-covered GT items = 100 %%, group-sum, %% GT missed; pick='largest' proxy, no overlap data)")
    ap.add_argument("cfgs", nargs="+")
    a = ap.parse_args()
    D, order = {}, []
    for c in a.cfgs:
        label, spec = c.split("=", 1)
        tag, _, field = spec.partition(":")
        D[label] = load(a.runs, tag, field or "volume_ml")
        order.append(label)
    errs = {l: sum("error" in v for v in D[l].values()) for l in order}
    L = ["| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for l in order:
        S = {s: v for s, v in D[l].items() if "error" not in v}
        sc = sorted(S)
        per_scene = [np.array([abs(v / t - 1) for v, t, _ in S[s]["rows"].values()]) for s in sc]
        per_scene_nz = [x for x in per_scene if len(x)] or [np.array([np.nan])]
        allr = np.concatenate(per_scene_nz)
        sgn = np.concatenate([np.array([v / t - 1 for v, t, _ in S[s]["rows"].values()]) for s in sc if len(S[s]["rows"])])
        um = [np.concatenate([x, np.ones(len(S[s]["unmatched_gt_ml"]))]) for x, s in zip(per_scene, sc)]
        dish = [np.array([abs(S[s]["dish_est"] / S[s]["dish_gt"] - 1)]) for s in sc if S[s]["dish_gt"] > 0]
        med = boot(per_scene_nz); dm = boot(dish)
        sec = float(np.nanmedian([S[s]["seconds"] or np.nan for s in sc]))
        res[l] = {"n_scenes": len(sc), "n_items": int(len(allr)), "med_ape": med, "dish_med_ape": dm}
        L.append("| %s | %d (%d errors) | %d | %d | %d / %d | %s | %.1f | %+.1f | %.1f | %s | %.0f |" % (
            l, len(sc), errs[l], len(allr), sum(len(S[s]["rows"]) for s in sc), sum(S[s]["n_matched"] for s in sc), sum(S[s]["n_scored"] for s in sc),
            fmt(med), 100 * np.nanmean(allr), 100 * np.median(sgn), 100 * float(np.median(np.concatenate(um))), fmt(dm), sec))
    L += ["", "Paired differences vs `%s` (negative = better), on rows both configs have; scene-clustered bootstrap:" % a.base, "",
          "| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |", "|---|---|---|---|---|---|"]
    for l in order:
        if l == a.base:
            continue
        sa = {s: v for s, v in D[l].items() if "error" not in v}; sb = {s: v for s, v in D[a.base].items() if "error" not in v}
        sc = sorted(set(sa) & set(sb))
        d_med, d_mean, n = [], [], 0
        for s in sc:
            ks = sorted(set(sa[s]["rows"]) & set(sb[s]["rows"]))
            ks = [k for k in ks if abs(sa[s]["rows"][k][1] - sb[s]["rows"][k][1]) < 1e-6]
            ea = np.array([abs(sa[s]["rows"][k][0] / sa[s]["rows"][k][1] - 1) for k in ks]); eb = np.array([abs(sb[s]["rows"][k][0] / sb[s]["rows"][k][1] - 1) for k in ks])
            d_med.append(np.stack([ea, eb], 1) if len(ks) else np.zeros((0, 2))); n += len(ks)
        stat = lambda M_: np.median(M_[:, 0]) - np.median(M_[:, 1])        # noqa: E731
        rng = np.random.default_rng(SEED)
        dr = np.empty(B)
        for b in range(B):
            dr[b] = stat(np.concatenate([d_med[i] for i in rng.integers(0, len(sc), len(sc))]))
        pt = stat(np.concatenate(d_med)); cat = np.concatenate(d_med)
        dd = [np.array([[abs(sa[s]["dish_est"] / sa[s]["dish_gt"] - 1), abs(sb[s]["dish_est"] / sb[s]["dish_gt"] - 1)]]) for s in sc if sa[s]["dish_gt"] > 0]
        rng = np.random.default_rng(SEED)
        dr2 = np.empty(B)
        for b in range(B):
            dr2[b] = stat(np.concatenate([dd[i] for i in rng.integers(0, len(dd), len(dd))]))
        res[l]["paired"] = {"d_med": [pt, *np.percentile(dr, [2.5, 97.5])], "d_dish": [stat(np.concatenate(dd)), *np.percentile(dr2, [2.5, 97.5])]}
        L.append("| %s | %d | %s | %+.1f | %d | %s |" % (l, n, fmt((pt, *np.percentile(dr, [2.5, 97.5])), sign=True), 100 * (cat[:, 0].mean() - cat[:, 1].mean()), len(sc),
                                                         fmt((stat(np.concatenate(dd)), *np.percentile(dr2, [2.5, 97.5])), sign=True)))
    if a.strict:
        from eval import honest_metric as H
        R, spec = {}, {}
        for c in a.cfgs:
            label, sp = c.split("=", 1)
            tag, _, field = sp.partition(":")
            spec[label] = (tag, field or "volume_ml")
            rows, grows = [], []
            for f in sorted((a.runs / tag).rglob("*.json")):
                j = json.loads(f.read_text())
                if "error" in j or not j.get("gt_match"):
                    continue
                r_, g_ = H.scene_rows(j, f.stem, spec[label][1], None, "largest")
                rows += r_; grows += g_
            R[label] = (rows, grows)
        L += ["", "## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)", "",
              H.MD_HEAD.replace("| set |", "| config |")]
        for l in order:
            L.append(H.md_rows(l, H.summary(*R[l])))
        L += ["", "Strict paired difference vs `%s` (per scored GT item, strict APE with missed = 100 %%; change in median, points, scene-clustered bootstrap):" % a.base, "", "| config | paired GT items | change [95% CI] |", "|---|---|---|"]
        base = {(r["scene"], r["gid"]): r for r in R[a.base][0]}
        for l in order:
            if l == a.base:
                continue
            sc, dv = [], []
            for r in R[l][0]:
                b = base.get((r["scene"], r["gid"]))
                if b is None:
                    continue
                ea = 100.0 if r["missed"] else float(H.ape(r["est"], r["vol"])); eb = 100.0 if b["missed"] else float(H.ape(b["est"], b["vol"]))
                sc.append(r["scene"]); dv.append((ea, eb))
            dv = np.array(dv); sc = np.array(sc, object); u, inv = np.unique(sc, return_inverse=True)
            per = [dv[inv == k] for k in range(len(u))]
            rng = np.random.default_rng(SEED)
            st = lambda M_: np.median(M_[:, 0]) - np.median(M_[:, 1])        # noqa: E731
            dr = np.array([st(np.concatenate([per[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(B)])
            L.append("| %s | %d | %+.1f [%+.1f, %+.1f] |" % (l, len(dv), st(dv), *np.percentile(dr, [2.5, 97.5])))
    a.out.write_text("\n".join(L) + "\n")
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
