"""Paired per-item volume scoring of depth-sensor variants (strict conventions of eval.v7_rescore_strict / eval.honest_metric).

    python -m eval.tdsim_score --runs RUNS --set tdsim --arms lidar_sam,td_sam,tdclean_sam,lidclean_sam --base lidar_sam [--ckpt stack_sam_v2.pkl]
                               [--crowded-from 903030] --out OUT [--boot 10000]

RUNS/<arm>/<set>/<scene>.json are eval.tdsim_run outputs. Per arm and correction mode (raw = uncorrected pipeline volume; corr = frozen learned correction, which was trained on
LiDAR-simulated scans and is therefore off-distribution for TrueDepth) one row per scored GT item: strict APE (a missed / merged-away item = 100 %), signed error est/gt - 1
(items with a prediction only), and per dish total APE (sum of kept-item volumes vs sum of scored GT volumes; missed items add 0). Medians carry scene-clustered bootstrap CIs
(seed 0). Paired deltas (arm - base) are over the SAME (scene, GT item) rows: difference of medians and mean of per-item differences, scenes resampled together.
Splits: all / plate-bowl / sparse-crowded (scene number >= --crowded-from) / item size (tertiles of pooled GT volume).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def rows_from_runs(runs: Path, arm: str, sset: str, ckpt: str | None = None, mode: str = "raw") -> tuple[list[dict], list[dict]]:
    """-> (gt rows, dish rows). mode 'corr' needs ckpt (pandas / sklearn env)."""
    from eval import honest_metric as H
    files = sorted((Path(runs) / arm / sset).glob("*.json"))
    js = {f"{sset}:{f.stem}": json.loads(f.read_text()) for f in files}
    ov = {}
    if mode == "corr":
        from synth_learn import rm_apply as A, rm_data as D, rm_model as M
        models, meta = M.load_ckpt(ckpt)
        res, _ = D.load_results(runs, arm, [sset])
        items, _, _, _ = D.build(res)
        io, _, _ = A.predict_tables(models, meta, items)
        for r in io.itertuples():
            ov.setdefault(r.scene, {})[int(r.item_id)] = float(r.v_learned)
    rows, dish = [], []
    for sc, j in js.items():
        if "error" in j or not j.get("gt_match"):
            continue
        g, gr = H.scene_rows(j, sc, override=ov.get(sc) if mode == "corr" else None, pick="largest")
        kind = j["gt_match"].get("container")
        nm = {int(x["id"]): x.get("name") for x in j["gt_match"].get("gt_items", [])}
        for r in g:
            r["container"] = kind
            r["name"] = nm.get(int(r["gid"]))
            r["scene_n"] = int("".join(c for c in sc.split(":")[1] if c.isdigit()) or 0)
        rows += g
        dish.append({"scene": sc, "container": kind, "scene_n": g[0]["scene_n"] if g else 0, "gt": float(sum(r["vol"] for r in g)),
                     "est": float(sum(x["est"] for x in gr))})
    return rows, dish


def _ape(r) -> float:
    return 100.0 if r["missed"] else 100.0 * abs(r["est"] / r["vol"] - 1)


def _med_ci(vals, scenes, B, seed=0):
    from eval.honest_metric import boot_median
    return boot_median(np.asarray(vals, float), np.asarray(scenes, object), B=B, seed=seed)


def _clustered(keys, scenes):
    u, inv = np.unique(np.asarray(scenes, object), return_inverse=True)
    return [np.flatnonzero(inv == k) for k in range(len(u))]


def arm_stats(rows: list[dict], dish: list[dict], B: int = 10000) -> dict:
    ape = [_ape(r) for r in rows]
    sc = [r["scene"] for r in rows]
    pred = [r for r in rows if not r["missed"]]
    sgn = [100.0 * (r["est"] / r["vol"] - 1) for r in pred]
    d_ape = [100.0 * abs(d["est"] / d["gt"] - 1) for d in dish if d["gt"] > 0]
    d_sgn = [100.0 * (d["est"] / d["gt"] - 1) for d in dish if d["gt"] > 0]
    byname: dict = {}
    for r in rows:
        e = byname.setdefault((r["scene"], r.get("name")), [0.0, 0.0])
        e[0] += 0.0 if r["missed"] else r["est"]
        e[1] += r["vol"]
    n_ape = [100.0 * abs(e / v - 1) for (sc_, nm_), (e, v) in byname.items()]
    n_sc = [sc_ for (sc_, nm_) in byname]
    out = {"name_median_ape": _med_ci(n_ape, n_sc, B) if n_ape else (float("nan"),) * 3, "n_items": len(rows), "n_scenes": len(set(sc)), "missed_pct": 100.0 * sum(r["missed"] for r in rows) / max(len(rows), 1),
           "strict_median_ape": _med_ci(ape, sc, B) if rows else (float("nan"),) * 3,
           "signed_bias_median": _med_ci(sgn, [r["scene"] for r in pred], B) if pred else (float("nan"),) * 3,
           "dish_median_ape": _med_ci(d_ape, [d["scene"] for d in dish if d["gt"] > 0], B) if d_ape else (float("nan"),) * 3,
           "dish_signed_median": _med_ci(d_sgn, [d["scene"] for d in dish if d["gt"] > 0], B) if d_sgn else (float("nan"),) * 3}
    return out


def paired(rows_a: list[dict], rows_b: list[dict], B: int = 10000, seed: int = 0) -> dict:
    """a - b over common (scene, gid) rows: difference of medians and mean difference of strict APE, scene-clustered bootstrap."""
    ka = {(r["scene"], r["gid"]): _ape(r) for r in rows_a}
    kb = {(r["scene"], r["gid"]): _ape(r) for r in rows_b}
    keys = sorted(set(ka) & set(kb))
    if not keys:
        return {"n": 0}
    a = np.array([ka[k] for k in keys])
    b = np.array([kb[k] for k in keys])
    groups = _clustered(keys, [k[0] for k in keys])
    rng = np.random.default_rng(seed)
    dm, dmean = [], []
    for _ in range(B):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        dm.append(np.median(a[idx]) - np.median(b[idx]))
        dmean.append((a[idx] - b[idx]).mean())
    ci = lambda x, p: (float(p), float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))      # noqa: E731
    return {"n": len(keys), "n_scenes": len(groups), "median_a": float(np.median(a)), "median_b": float(np.median(b)),
            "delta_median": ci(dm, np.median(a) - np.median(b)), "delta_mean": ci(dmean, (a - b).mean())}


def split_rows(rows: list[dict], crowded_from: int, tert: tuple[float, float]) -> dict[str, list[dict]]:
    s = {"all": rows}
    for k in ("plate", "bowl"):
        s[k] = [r for r in rows if r.get("container") == k]
    s["sparse"] = [r for r in rows if r["scene_n"] < crowded_from]
    s["crowded"] = [r for r in rows if r["scene_n"] >= crowded_from]
    s["small (GT vol tertile 1)"] = [r for r in rows if r["vol"] <= tert[0]]
    s["medium (tertile 2)"] = [r for r in rows if tert[0] < r["vol"] <= tert[1]]
    s["large (tertile 3)"] = [r for r in rows if r["vol"] > tert[1]]
    return s


def fmt(t) -> str:
    return "%.1f [%.1f, %.1f]" % t


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--set", default="tdsim")
    ap.add_argument("--arms", required=True, help="comma list of variant names under RUNS")
    ap.add_argument("--base", required=True, help="paired baseline arm (the LiDAR one)")
    ap.add_argument("--unpaired", default="", help="comma list of arms with a different pose source (e.g. td_nopose_gt): shown, never in paired sensor deltas")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--crowded-from", type=int, default=903030)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args(argv)
    arms = a.arms.split(",")
    modes = ["raw"] + (["corr"] if a.ckpt else [])
    R = {(m, v): rows_from_runs(a.runs, v, a.set, a.ckpt, m) for m in modes for v in arms}
    common = None                       # every arm is summarised on the scenes ALL arms have (no arm gets a different scene set)
    for (m, v), (rr, dd) in R.items():
        sc = {r["scene"] for r in rr}
        common = sc if common is None else common & sc
    R = {k: ([r for r in rr if r["scene"] in common], [d for d in dd if d["scene"] in common]) for k, (rr, dd) in R.items()}
    unpaired = set(filter(None, a.unpaired.split(",")))
    pooled = [r["vol"] for m, v in R for r in R[(m, v)][0]]
    tert = tuple(np.percentile(pooled, [100 / 3, 200 / 3])) if pooled else (0.0, 0.0)
    res: dict = {"common_scenes": sorted(common or []), "unpaired_arms": sorted(unpaired), "tertiles_ml": tert, "crowded_from": a.crowded_from, "arms": {}, "paired": {}}
    md = [f"All arms are summarised on the {len(common or [])} scenes every arm has. Arms in --unpaired ({', '.join(sorted(unpaired)) or 'none'}) use another pose source and are not sensor comparisons.", "",
          f"GT volume tertile cut points: {tert[0]:.1f} / {tert[1]:.1f} mL; crowded = scene number >= {a.crowded_from}. APE %, median [95 % scene-clustered bootstrap CI].", ""]
    for m in modes:
        md += [f"## {m}: " + ("uncorrected pipeline volume" if m == "raw" else "frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)"), "",
               "| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |", "|---|---|---|---|---|---|---|---|"]
        for v in arms:
            s = arm_stats(*R[(m, v)], B=a.boot)
            res["arms"].setdefault(m, {})[v] = s
            md.append(f"| {v} | {s['n_items']} / {s['n_scenes']} | {fmt(s['strict_median_ape'])} | {fmt(s['name_median_ape'])} | {fmt(s['signed_bias_median'])} | {fmt(s['dish_median_ape'])} | {fmt(s['dish_signed_median'])} | {s['missed_pct']:.1f} |")
        md += ["", f"Paired difference vs {a.base} (arm - base; negative = arm better), strict item APE, by split:", "",
               "| arm | split | n | median base -> arm | delta of medians | mean per-item delta |", "|---|---|---|---|---|---|"]
        sb = split_rows(R[(m, a.base)][0], a.crowded_from, tert)
        for v in arms:
            if v == a.base or v in unpaired:
                continue
            sv = split_rows(R[(m, v)][0], a.crowded_from, tert)
            for k in sb:
                pr = paired(sv[k], sb[k], B=a.boot)
                res["paired"].setdefault(m, {}).setdefault(v, {})[k] = pr
                if pr["n"]:
                    md.append(f"| {v} | {k} | {pr['n']} | {pr['median_b']:.1f} -> {pr['median_a']:.1f} | {fmt(pr['delta_median'])} | {fmt(pr['delta_mean'])} |")
        md.append("")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
