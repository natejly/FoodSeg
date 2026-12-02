"""v7h confirmatory scoring of the frozen plated stack (results/v7/V7_PREREG.md "v7 run plan"). CPU only, ONE call per set.

    python -m eval.v7_score --ckpt stack_sam.pkl --runs RUNS --a0 C0 --a1 C1 --list LIST --sets v7h --out OUT [--boot 10000]

RUNS/<variant>/<set>/<scene>.json = eval.samlift_run results (run_meal replay, oracle names, poses arkit).  Arms:
  A0 = variant --a0 (C0: "food" prompt, merge by name), uncorrected          A1 = variant --a1 (C1: "single food item", merge none), uncorrected
  A2 = the A1 items with the frozen learned correction (rm_apply.predict_tables, gate >= 2 kept items); refuses if the pipeline fingerprint of the results != the checkpoint's.
Metrics (rm_pipeline convention): per-item strict APE = |est/target - 1| over kept items with a GT target (n_gt >= 1, target > 1 mL) plus one pseudo row with estimate 0 (APE 1.0) per
scored GT item that no pipeline item covers; dish total = |sum of the item volumes / GT total - 1| per scene (scene without a kept item: estimate 0). 95 % CIs and paired
differences: ONE scene-clustered bootstrap (same scene draws for every arm, seed 0), median of each arm's own rows in the drawn scenes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import rm_apply as A
from synth_learn import rm_data as D
from synth_learn import rm_eval as E
from synth_learn import rm_features as F
from synth_learn import rm_model as M

ARMS = ("A0", "A1", "A2")


def boot(per_scene: dict, scenes: list, B: int, seed: int = 0) -> dict:
    """per_scene[arm][scene] -> array of APEs. -> {arm: {med, lo, hi}, "A2-A1": .., "A2-A0": ..} (paired, same draws)."""
    rng = np.random.default_rng(seed)
    emp = np.zeros(0)
    arrs = {a: [per_scene[a].get(s, emp) for s in scenes] for a in per_scene}
    draws = rng.integers(0, len(scenes), (B, len(scenes)))
    samp = {a: np.empty(B) for a in arrs}
    for b in range(B):
        for a in arrs:
            cat = np.concatenate([arrs[a][i] for i in draws[b]])
            samp[a][b] = np.median(cat) if len(cat) else np.nan
    pt = {a: float(np.median(np.concatenate(arrs[a]))) if sum(len(x) for x in arrs[a]) else np.nan for a in arrs}
    out = {a: {"med": pt[a], "lo": float(np.nanpercentile(samp[a], 2.5)), "hi": float(np.nanpercentile(samp[a], 97.5)), "n": int(sum(len(x) for x in arrs[a]))} for a in arrs}
    for x, y in (("A2", "A1"), ("A2", "A0")):
        if x in arrs and y in arrs:
            d = samp[x] - samp[y]
            out[f"{x}-{y}"] = {"med": pt[x] - pt[y], "lo": float(np.nanpercentile(d, 2.5)), "hi": float(np.nanpercentile(d, 97.5))}
    return out


def strict_rows(items: pd.DataFrame, gts: pd.DataFrame, col: str) -> pd.DataFrame:
    sc = D.scored_items(items)[["scene", "container", "stacked", "target_ml", col]].rename(columns={col: "est"})
    um = gts[gts["status"] != "matched"]
    ps = pd.DataFrame({"scene": um["scene"].to_numpy(), "container": um["container"].to_numpy(), "stacked": um["stacked"].to_numpy(bool), "target_ml": um["gt_ml"].to_numpy(), "est": 0.0})
    r = pd.concat([sc, ps], ignore_index=True)
    r["ape"] = np.abs(r["est"] / r["target_ml"] - 1)
    return r


def by_scene(r: pd.DataFrame, mask=None) -> dict:
    r = r if mask is None else r[mask]
    return {s: g["ape"].to_numpy() for s, g in r.groupby("scene")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--a0", default="C0")
    ap.add_argument("--a1", default="C1")
    ap.add_argument("--list", required=True)
    ap.add_argument("--sets", default="v7h")
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--restamped-ckpt", action="store_true", help="post-hoc re-score of the existing runs with a checkpoint whose fingerprint is a later tree's (features verified bit-identical, results/plated_volume/ADOPTED_STACK.md): skip the fingerprint refusal")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sets = a.sets.split(",")
    want = [f"{t}:{Path(d).name}" for t, d in (ln.rstrip("\n").split("\t") for ln in open(a.list) if ln.strip()) if t in sets]
    models, meta = M.load_ckpt(a.ckpt)
    tab, bad = {}, {}
    for arm, var in (("A0", a.a0), ("A1", a.a1)):
        res, bad[arm] = D.load_results(a.runs, var, sets)
        items, scenes, classes, gts = D.build(res)
        tab[arm] = (items, scenes, gts)
        ver = {str(v) for v in scenes["pipeline_version"].dropna().unique()}
        print(arm, var, "scenes ok", len(res), "errored", bad[arm], "pipeline versions", [v[:12] for v in ver])
        if arm == "A1" and (not ver or not ver <= {meta["pipeline_version"], *F.FINGERPRINT_ALIASES.get(meta["pipeline_version"], {})}) and not a.restamped_ckpt:   # same acceptance rule as synth_learn.apply.check_version
            raise SystemExit(f"pipeline fingerprint of the A1 results {ver} != checkpoint {meta['pipeline_version']}: refusing (no --force)")
        missing = sorted(set(want) - set(scenes["scene"]))
        print(arm, "scenes expected", len(want), "missing", len(missing), missing[:10])
    items1, scenes1, gts1 = tab["A1"]
    io, co, so = A.predict_tables(models, meta, items1)
    print("A2: items corrected", int(io["v_learned_applied"].sum()), "of", len(io))
    items0, scenes0, gts0 = tab["A0"]
    rows = {"A0": strict_rows(items0, gts0, "v_pipe"), "A1": strict_rows(io, gts1, "v_pipe"), "A2": strict_rows(io, gts1, "v_learned")}
    # dish totals (GT is identical across arms; scenes without GT total or <= 1 mL excluded)
    gt_tot = scenes1.set_index("scene")["gt_total_ml"]
    tot = {"A0": scenes0.set_index("scene")["v_sum"], "A1": scenes1.set_index("scene")["v_sum"], "A2": so.set_index("scene")["v_item_sum"].reindex(scenes1["scene"]).fillna(scenes1.set_index("scene")["v_sum"])}
    ok = [s for s in gt_tot.index if gt_tot[s] > 1.0]
    dish = {arm: {s: np.array([abs(float(tot[arm].get(s, 0.0)) / gt_tot[s] - 1)]) for s in ok} for arm in ARMS}
    scn = sorted(set(want) & (set(scenes1["scene"]) | set(scenes0["scene"])))
    # strata thresholds on GT item volume (common to all arms)
    q = np.quantile(gts1["gt_ml"].to_numpy(float), 1 / 3)
    res = {"n_scenes_expected": len(want), "n_scenes_scored": {k: int(v[1]["scene"].nunique()) for k, v in tab.items()}, "errored": bad, "ckpt_pipeline_version": meta["pipeline_version"],
           "small_threshold_ml": float(q), "item_strict": boot({k: by_scene(v) for k, v in rows.items()}, scn, a.boot), "dish_total": boot(dish, [s for s in scn if s in ok], a.boot),
           "dish_n_scenes": len(ok), "strata": {}}
    for name, f in (("bowl", lambda r: r["container"] == "bowl"), ("plate", lambda r: r["container"] == "plate"), ("touching", lambda r: r["stacked"].astype(bool)),
                    ("isolated", lambda r: ~r["stacked"].astype(bool)), ("small", lambda r: r["target_ml"] <= q), ("not_small", lambda r: r["target_ml"] > q)):
        res["strata"][name] = boot({k: by_scene(v, f(v)) for k, v in rows.items()}, scn, min(a.boot, 5000))
    # secondary: matched items only (no pseudo rows)
    res["item_matched_only"] = boot({k: by_scene(v[v["est"] > 0]) for k, v in rows.items()}, scn, min(a.boot, 5000))
    res["a2_applied_items"] = int(io["v_learned_applied"].sum())
    res["a2_scenes_corrected"] = int(io[io["v_learned_applied"]]["scene"].nunique())
    res["bias_median_signed"] = {k: float(np.median((v["est"] / v["target_ml"] - 1)[v["est"] > 0])) for k, v in rows.items()}
    (out / "scores.json").write_text(json.dumps(res, indent=1))
    for k, v in rows.items():
        v.to_csv(out / f"rows_{k}.csv", index=False)
    pd.DataFrame({arm: pd.Series(tot[arm]) for arm in ARMS}).assign(gt_total_ml=gt_tot).to_csv(out / "dish_totals.csv")
    print(json.dumps({k: res[k] for k in ("item_strict", "dish_total")}, indent=1))


if __name__ == "__main__":
    main()
