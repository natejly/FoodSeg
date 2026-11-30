"""Plated-stack protocol helpers (results/plated_volume/STACK_PREREG.md): the asset-grouped TUNE / TEST split, the TUNE decision rule, the v7 overlap check.

    python -m synth_learn.stack_split split   --runs RUNS --out OUT     RUNS/{sam,gt}/<set>/<scene>.json  ->  OUT/split.json + OUT/runs_tune/{sam,gt}/ (TUNE as links, TEST as copies with set "fresh_test")
    python -m synth_learn.stack_split rule    --sel OUT/tune/sel --out OUT/decision.json                    R1 of the prereg on the TUNE out-of-fold tables
    python -m synth_learn.stack_split overlap --runs RUNS --out OUT/overlap.json                             training pool vs the v7h spec (novel meshes, indices 8000-8119, seed 7), v5 / v6 indices

Split: group key of a GT item = its mesh asset id, else "proc:<name>" (procedural generator). make_folds(strict, 5 folds, seed 0) over the GT items of the pool scenes; fold 4 = TEST groups.
TEST scenes = scenes holding a fold-4 item; TUNE scenes = scenes with no fold-4 item (strict train side); the rest are EXCLUDED. Groups of fold 4 never occur in TUNE;
TEST scenes also hold items of other groups (seen in TUNE): the share of TEST scored items whose group is unseen is reported.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

TEST_FOLD, K, SEED = 4, 5, 0
V7_INDEX, V6_INDEX, V5_INDEX = range(8000, 8120), range(7000, 7150), range(5000, 5150)
V7_SEED = 7
DEC_TOL_DISH = 0.01          # dish-total median APE may not worsen by more than 1.0 pp (fraction units)


def _load(runs: Path, cond: str) -> dict[str, dict]:
    from synth_learn.rm_pipeline import TRAIN_SETS
    out = {}
    for sset in TRAIN_SETS:
        for f in sorted((runs / cond / sset).glob("*.json")):
            r = json.loads(f.read_text())
            if "error" not in r and r.get("gt_match"):
                out[f"{sset}:{r['scene']}"] = {"file": f, "res": r}
    return out


def _key(g: dict) -> str:
    return g["asset"] if g.get("asset") else f"proc:{g['name']}"


def cmd_split(a) -> dict:
    from synth_learn.data import make_folds
    runs, out = Path(a.runs), Path(a.out)
    gt, sam = _load(runs, "gt"), _load(runs, "sam")
    scenes = sorted(set(gt) & set(sam))
    rows = [{"scene": s, "asset": _key(g)} for s in scenes for g in gt[s]["res"]["gt_match"]["gt_items"]]
    df = pd.DataFrame(rows)
    tr, te = make_folds(df, K, SEED, "strict")[TEST_FOLD]
    test = sorted(set(df["scene"].iloc[te]))
    tune = sorted(set(df["scene"].iloc[tr]) - set(test))
    excl = sorted(set(scenes) - set(test) - set(tune))
    key_tune = set(df[df["scene"].isin(tune)]["asset"])
    key_test_fold = set(df["asset"].iloc[te])
    assert not key_test_fold & key_tune, "a TEST-fold group occurs in TUNE"
    scored = [(s, g) for s in test for g in gt[s]["res"]["gt_match"]["gt_items"] if g.get("scored")]
    unseen = float(np.mean([_key(g) not in key_tune for _, g in scored])) if scored else float("nan")
    info = {"n_pool_scenes_with_both_runs": len(scenes), "n_tune": len(tune), "n_test": len(test), "n_excluded": len(excl), "test_fold": TEST_FOLD, "k": K, "seed": SEED,
            "test_scored_items": len(scored), "share_test_scored_items_with_group_unseen_in_tune": unseen, "n_groups": int(df["asset"].nunique()),
            "n_groups_test_fold": len(key_test_fold), "tune": tune, "test": test, "excluded": excl}
    out.mkdir(parents=True, exist_ok=True)
    (out / "split.json").write_text(json.dumps(info, indent=1))
    for cond, src in (("sam", sam), ("gt", gt)):
        for s in tune + test:
            sset, scene = s.split(":")
            dst_set = "fresh_test" if s in set(test) else sset
            dst = out / "runs_tune" / cond / dst_set / f"{scene}.json"
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst_set == "fresh_test":
                r = dict(src[s]["res"])
                r["set"] = "fresh_test"
                dst.write_text(json.dumps(r))
            elif not dst.exists():
                os.symlink(src[s]["file"].resolve(), dst)
    print({k: v for k, v in info.items() if not isinstance(v, list)})
    return info


def _row(df: pd.DataFrame, **kw):
    m = np.ones(len(df), bool)
    for k, v in kw.items():
        m &= (df[k] == v).to_numpy()
    return df[m].iloc[0]


def cmd_rule(a) -> dict:
    """R1: adopt the learned correction iff, on the TUNE out-of-fold SAM-mask (C1) rows, (a) the paired scene-clustered change in strict per-item median APE (learned - C1) has its
    95 % CI upper bound < 0, and (b) the sum-of-corrected-items dish-total median APE is not worse than C1's by more than 1.0 pp."""
    sel = Path(a.sel) / "sel_sam"
    it = pd.read_csv(sel / "oof_items.csv")
    r = _row(it, convention="unmatched counted as 100 % error", subset="all", estimator="v_learned")
    p = _row(it, convention="unmatched counted as 100 % error", subset="all", estimator="v_pipe")
    sc = pd.read_csv(sel / "oof_scene.csv")
    d_dish = float(_row(sc, estimator="v_item_sum(oof items)")["med_ape"] - _row(sc, estimator="v_pipe")["med_ape"])
    a_ok, b_ok = bool(r["d_med_hi"] < 0), bool(d_dish <= DEC_TOL_DISH)
    dec = {"rule": "R1", "adopt_learned_correction": bool(a_ok and b_ok), "a_item_d_med": [float(r["d_med"]), float(r["d_med_lo"]), float(r["d_med_hi"])], "a_pass": a_ok,
           "item_med_ape_c1": float(p["med_ape"]), "item_med_ape_learned": float(r["med_ape"]), "n_items": int(r["n"]),
           "b_dish_total_d_med": d_dish, "b_pass": b_ok, "dish_med_ape_c1": float(_row(sc, estimator="v_pipe")["med_ape"]),
           "dish_med_ape_learned_item_sum": float(_row(sc, estimator="v_item_sum(oof items)")["med_ape"])}
    Path(a.out).write_text(json.dumps(dec, indent=1))
    print(json.dumps(dec, indent=1))
    return dec


def cmd_overlap(a) -> dict:
    from synth_learn.assets import NOVEL_POOL_ASSETS, TEST_POOL_ASSETS
    pool = {}
    for cond in ("sam", "gt"):
        pool.update(_load(Path(a.runs), cond))
    assets, idx, seeds, missing = set(), set(), set(), 0
    for s, d in pool.items():
        r = d["res"]
        assets |= {g["asset"] for g in r["gt_match"]["gt_items"] if g.get("asset")}
        m = re.fullmatch(r"s(\d+)", r["scene"])
        if m:
            idx.add(int(m.group(1)))
        gj = Path(r.get("scene_dir", "")) / "gt.json"
        if gj.exists():
            pr = (json.loads(gj.read_text()).get("provenance") or {})
            if "seed" in pr:
                seeds.add(pr["seed"])
            if "scene_index" in pr:
                idx.add(int(pr["scene_index"]))
        else:
            missing += 1
    short = lambda x: {re.match(r"nv3d_id-(\d+)", t).group(1) if re.match(r"nv3d_id-(\d+)", t) else t for t in x}      # noqa: E731
    res = {"n_pool_scenes": len(pool), "n_pool_assets": len(assets), "gt_json_missing": missing, "pool_seeds": sorted(seeds), "pool_index_min_max": [min(idx), max(idx)] if idx else None,
           "overlap_with_v7_novel_meshes": sorted(assets & NOVEL_POOL_ASSETS), "overlap_with_test_pool_meshes(v5/v6)": sorted(assets & TEST_POOL_ASSETS),
           "v7_novel_mesh_ids": sorted(short(NOVEL_POOL_ASSETS), key=int), "overlap_indices_v7": sorted(idx & set(V7_INDEX)), "overlap_indices_v6": sorted(idx & set(V6_INDEX)),
           "overlap_indices_v5": sorted(idx & set(V5_INDEX)), "v7_seed_in_pool_seeds": V7_SEED in seeds}
    res["clean"] = not (res["overlap_with_v7_novel_meshes"] or res["overlap_with_test_pool_meshes(v5/v6)"] or res["overlap_indices_v7"] or res["overlap_indices_v6"] or res["overlap_indices_v5"] or res["v7_seed_in_pool_seeds"])
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("split")
    s.add_argument("--runs", required=True)
    s.add_argument("--out", required=True)
    r = sp.add_parser("rule")
    r.add_argument("--sel", required=True)
    r.add_argument("--out", required=True)
    o = sp.add_parser("overlap")
    o.add_argument("--runs", required=True)
    o.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    {"split": cmd_split, "rule": cmd_rule, "overlap": cmd_overlap}[a.cmd](a)


if __name__ == "__main__":
    main()
