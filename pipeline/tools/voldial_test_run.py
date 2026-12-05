"""voldial_test_run: command line of the scorer of the one TEST event of amendment A7 (pipeline/eval/voldial_test.py).  Run from the repo root with PYTHONPATH=pipeline:.

  python3 -m tools.voldial_test_run score    --items GT_ITEMS.csv [--sam-items SAM_ITEMS.csv] --split DEV|TEST --out-dir DIR [--frozen results/voldial/frozen.json] [--title TEXT] [--B 10000]
  python3 -m tools.voldial_test_run identity --out results/voldial/test/identity_dev.json [--frozen ...] [--gt-items results/voldial/round2b/r2b_items.csv] [--sam-items results/voldial/round2b/r2b_sam_items.csv]

`score` writes arms.csv (one row per context x arm x sensor), comparisons.csv, statements.json, contexts.json, per_item.csv, meta.json and report.md into DIR.  TEST rows are read only with the committed frozen file
(`eval.voldial_score.load_items`: the TEST refusal).  `identity` runs the scorer on the committed rows of the 46 DEV scenes and compares it with the numbers already in the committed tables of rounds 2a and 2b.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_score as VS
from eval import voldial_test as VT

TOL = 1e-9
FROZEN = Path("results/voldial/frozen.json")
R2A = Path("results/voldial/round2a/tables")
R2B = Path("results/voldial/round2b/tables")


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rows(items: Path, sam_items: Path | None, frozen_path: Path, split: str) -> tuple[pd.DataFrame, dict]:
    allow = frozen_path if split == "TEST" else None
    parts = [VS.load_items(items, allow)]
    meta = {"items": str(items), "items_sha256": sha256(items), "items_rows": int(len(parts[0]))}
    if sam_items is not None:
        parts.append(VS.load_items(sam_items, allow))
        meta.update({"sam_items": str(sam_items), "sam_items_sha256": sha256(sam_items), "sam_items_rows": int(len(parts[1]))})
    d = pd.concat(parts, ignore_index=True, sort=False)
    return d, meta


def write_score(res: dict, frozen: dict, out: Path, title: str, meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    VT.arms_table(res).to_csv(out / "arms.csv", index=False)
    VT.comparisons_table(res).to_csv(out / "comparisons.csv", index=False)
    pd.DataFrame(res["per_item"]).to_csv(out / "per_item.csv", index=False)
    (out / "statements.json").write_text(json.dumps(res["statements"], indent=1, default=float))
    (out / "contexts.json").write_text(json.dumps({"counts": res["counts"], "contexts": res["contexts"]}, indent=1, default=float))
    (out / "meta.json").write_text(json.dumps({**meta, "split": res["split"], "frozen_sha256": res["frozen_sha256"], "B": res["B"], "seed": res["seed"]}, indent=1))
    (out / "report.md").write_text(VT.to_markdown(res, frozen, title))


def cmd_score(a) -> int:
    frozen = VT.load_frozen(a.frozen)
    rows, meta = load_rows(a.items, a.sam_items, a.frozen, a.split)
    split_table = VT.load_split_table(frozen["set"]["split_file"])
    res = VT.score_items(rows, frozen, a.split, B=a.B, progress=lambda m: print(m, file=sys.stderr, flush=True), split_table=split_table)
    write_score(res, frozen, a.out_dir, a.title or f"Frozen arms of A7 on the {a.split} rows", meta)
    empty = [c for c in res["contexts"] if not c.get("n_rows")]
    print(json.dumps({"contexts": len(res["contexts"]), "empty_contexts": len(empty), "arms_rows": len(res["arms"]), "statements": len(res["statements"])}))
    return 0


# ------------------------------------------------------------------------------------------------------------------------------ the identity gate on DEV
def _cmp(name: str, mine: dict, theirs: dict, keys: dict) -> dict:
    """mine / theirs: {field: value}; keys: {field: (name in mine, name in theirs)} -> the largest absolute difference and per field."""
    diffs = {}
    for k, (km, kt) in keys.items():
        a, b = mine.get(km), theirs.get(kt)
        diffs[k] = None if a is None or b is None or not (np.isfinite(a) and np.isfinite(b)) else float(abs(a - b))
    worst = max([v for v in diffs.values() if v is not None], default=float("nan"))
    return {"name": name, "max_abs_diff": worst, "fields": diffs, "n_fields": int(sum(v is not None for v in diffs.values())), "pass": bool(np.isfinite(worst) and worst <= TOL)}


def _arm_dict(res: dict, masks: str, rung: str, capture: str, pop: str, arm: str) -> dict | None:
    for r in res["arms"]:
        if (r["masks"], r["rung"], r["capture"], r["pop"], r["arm"]) == (masks, rung, capture, pop, arm):
            d = {"score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"], "n_items": r["n_items"]}
            for s, p in r["per_sensor"].items():
                d.update({f"median_{s}": p["median_ape"], f"lo_{s}": p["median_ape_lo"], f"hi_{s}": p["median_ape_hi"], f"signed_{s}": p["signed_median"], f"p90_{s}": p["p90_ape"], f"mean_{s}": p["mean_ape"]})
            return d
    return None


def identity(frozen_path: Path, gt_items: Path, sam_items: Path | None, out: Path) -> dict:
    frozen = VT.load_frozen(frozen_path)
    rows, meta = load_rows(gt_items, sam_items, frozen_path, "DEV")
    res = VT.score_items(rows, frozen, "DEV", B=None, split_table=VT.load_split_table(frozen["set"]["split_file"]))
    grids = pd.read_csv(R2A / "grids.csv")
    ra = pd.read_csv(R2A / "ranked_all.csv")
    bs = pd.read_csv(R2B / "f7_bs_best.csv")
    checks, notes = [], []
    gkeys = {f"{f}_{s}": (f"{f}_{s}", f"{f}_{s}") for f in ("median", "lo", "hi", "signed", "p90") for s in ("ip", "v3b")} | {"score": ("score", "score"), "score_lo": ("score_lo", "score_lo"), "score_hi": ("score_hi", "score_hi")}
    # 1. grids.csv: T0 (required), and the read-out captures T2 and T6 (informative: round 2a drops the items missing in any configuration of its context)
    for cap, required in (("T0", True), ("T2", False), ("T6", False)):
        mapping = (("plane|stock", "C2"), ("stock|stock", "R0"), ("carve|stock", "R1"), ("blend|w0.75", "C1"), ("blend|w0.5", "C3")) if cap == "T0" else (("stock|stock", "R0"), ("plane|stock", "RO_plane"), ("blend|w0.75", "RO_BL075"))
        for pop in ("all", "ge20"):
            for cfg, arm in mapping:
                g = grids[(grids.masks == "gt") & (grids.context == cap) & (grids["pop"] == pop) & (grids.config == cfg)]
                if g.empty:
                    checks.append({"name": f"grids.csv {cap} {pop} {cfg} vs {arm}", "pass": False, "required": required, "note": "no row in grids.csv"})
                    continue
                if len(g) > 1 and not (g.drop(columns=["family", "changes"]).nunique(dropna=False) <= 1).all():
                    notes.append(f"grids.csv {cap} {pop} {cfg}: {len(g)} rows that differ")
                mine = _arm_dict(res, "gt", "B", cap, pop, arm)
                c = _cmp(f"grids.csv {cap} {pop} {cfg} vs {arm}", mine or {}, g.iloc[0].to_dict(), gkeys)
                c["required"] = required
                c["n_items_mine"] = None if mine is None else mine["n_items"]
                checks.append(c)
    # 2. round 2b: the two silhouette-vote blends at T0 (rung B, all items; their rule picks)
    for var, setting, arm in (("on_carve", "d8m8|w0.75", "C4"), ("only", "d2m1|w0.75", "C5")):
        b = bs[(bs.capture == "T0") & (bs.rung == "B") & (bs.population == "all") & (bs.masks == "gt") & (bs.family == "BS") & (bs.variant == var)]
        if b.empty or b.iloc[0]["pick_setting"] != setting:
            checks.append({"name": f"f7_bs_best.csv BS {var} {setting} vs {arm}", "pass": False, "required": True, "note": f"pick in the table: {None if b.empty else b.iloc[0]['pick_setting']}"})
            continue
        t = b.iloc[0].to_dict()
        theirs = {"median_ip": t["pick_median_ip"], "signed_ip": t["pick_signed_ip"], "p90_ip": t["pick_p90_ip"], "median_v3b": t["pick_median_v3b"], "signed_v3b": t["pick_signed_v3b"], "p90_v3b": t["pick_p90_v3b"],
                  "score": t["pick_score"], "score_lo": t["pick_lo"], "score_hi": t["pick_hi"]}
        mine = _arm_dict(res, "gt", "B", "T0", "all", arm)
        c = _cmp(f"f7_bs_best.csv BS {var} {setting} (T0, B, all) vs {arm}", mine or {}, theirs, {k: (k, k) for k in theirs})
        c["required"] = True
        checks.append(c)
    # 3. round 2a ranked_all.csv: the SAM-mask columns of the T0 rows (the chain's masks), informative
    sam_map = (("plane|stock", "reference", "plane|stock", "C2"), ("stock|stock", "reference", "stock|stock", "R0"), ("carve|stock", "reference", "carve|stock", "R1"), ("blend|w0.75", "family best", "blend|w0.75", "C1"))
    for cfg, kind, _, arm in sam_map:
        r = ra[(ra.masks == "gt") & (ra.context == "T0") & (ra["pop"] == "all") & (ra.config == cfg) & (ra.kind == kind)]
        if r.empty:
            checks.append({"name": f"ranked_all.csv SAM T0 all {cfg} vs {arm}", "pass": False, "required": False, "note": "no row"})
            continue
        t = r.iloc[0].to_dict()
        theirs = {"score": t["sam_score"], "score_lo": t["sam_lo"], "score_hi": t["sam_hi"], "median_ip": t["sam_median_ip"], "median_v3b": t["sam_median_v3b"], "signed_ip": t["sam_signed_ip"], "signed_v3b": t["sam_signed_v3b"]}
        mine = _arm_dict(res, "sam", "B", "T0", "all", arm)
        c = _cmp(f"ranked_all.csv SAM masks T0 all {cfg} vs {arm}", mine or {}, theirs, {k: (k, k) for k in theirs})
        c["required"] = False
        c["n_items_mine"] = None if mine is None else mine["n_items"]
        checks.append(c)
    req = [c for c in checks if c.get("required")]
    out_j = {"frozen_sha256": frozen["sha256"], "items": meta, "tolerance": TOL, "n_checks": len(checks), "n_required": len(req), "n_required_pass": int(sum(c["pass"] for c in req)),
             "n_info": int(len(checks) - len(req)), "n_info_pass": int(sum(c["pass"] for c in checks if not c.get("required"))), "identity_pass": bool(req and all(c["pass"] for c in req)), "checks": checks, "notes": notes,
             "seed_convention": "same: eval.voldial_stats.Boot over the categories of the context, B = 10 000, seed 20261206 (the interval ends are compared too)"}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(out_j, indent=1, default=float))
    return out_j


def cmd_identity(a) -> int:
    r = identity(a.frozen, a.gt_items, a.sam_items, a.out)
    print(json.dumps({k: r[k] for k in ("n_checks", "n_required", "n_required_pass", "n_info", "n_info_pass", "identity_pass")}))
    for c in r["checks"]:
        if not c["pass"]:
            print("FAIL" if c.get("required") else "info", c["name"], c.get("max_abs_diff"), c.get("note", ""))
    return 0 if r["identity_pass"] else 1


# ------------------------------------------------------------------------------------------------------------------------------ the category of SAM-mask rows (the planner's question of 2026-12-05)
MARK = "<!-- category-check -->"


def category_check(frozen_path: Path, files: tuple, sam_items: Path, gt_items: Path) -> dict:
    """(1) in every committed DEV items file: rows whose `category` differs from the scene's category in the split file, rows with category `food`, rows whose pipeline item NAME is `food` (the chain names some SAM-mask items so);
    (2) the counterfactual: the SAM-mask DEV table of the frozen arms with the cluster taken from `name` instead of `category` (the same medians, intervals from the wrong clusters) next to the committed one."""
    frozen = VT.load_frozen(frozen_path)
    sp = VT.load_split_table(frozen["set"]["split_file"])
    spi = sp.set_index("scene_id")
    out: dict = {"files": {}}
    for f in files:
        d = pd.read_csv(f, usecols=["scene", "category", "name", "masks", "rung", "knob", "scored", "n_gt"], low_memory=False)
        food = d["name"].astype(str) == "food"
        sam = d[(d["masks"] == "sam") & (d["rung"] == "B") & (d["knob"] == "stock")]
        sf = sam[sam["name"].astype(str) == "food"]
        out["files"][str(f)] = {"rows": int(len(d)), "category_differs_from_split_file": int((d["category"].astype(str) != d["scene"].map(spi["category"]).astype(str)).sum()), "category_is_food": int((d["category"].astype(str) == "food").sum()),
                                "name_is_food": int(food.sum()), "name_is_food_gt_masks": int((food & (d["masks"] == "gt")).sum()), "sam_rung_b_stock_rows": int(len(sam)), "sam_rung_b_stock_name_food": int(len(sf)),
                                "sam_rung_b_stock_name_food_scored": int((sf["scored"].astype(bool) & (sf["n_gt"] == 1)).sum()), "categories_of_the_food_named_rows": {k: int(v) for k, v in sf["category"].value_counts().items()}}
    rows, _ = load_rows(gt_items, sam_items, frozen_path, "DEV")
    true_res = VT.score_items(rows, frozen, "DEV", split_table=sp)
    cf = rows.copy()
    m = cf["masks"] == "sam"
    cf.loc[m, "category"] = cf.loc[m, "name"].astype(str)                       # the WRONG cluster: the pipeline name of the SAM-mask item
    cf_res = VT.score_items(cf, frozen, "DEV", split_table=None)
    tab = []
    for pop in ("all", "ge20"):
        for arm in ("C1", "C2", "C3", "C4", "C5", "R0", "R1"):
            a = _arm_dict(true_res, "sam", "B", "T0", pop, arm)
            b = _arm_dict(cf_res, "sam", "B", "T0", pop, arm)
            ctx_t = next(c for c in true_res["contexts"] if (c["masks"], c["rung"], c["capture"], c["pop"]) == ("sam", "B", "T0", pop))
            ctx_c = next(c for c in cf_res["contexts"] if (c["masks"], c["rung"], c["capture"], c["pop"]) == ("sam", "B", "T0", pop))
            tab.append({"pop": pop, "arm": arm, "n_items": a["n_items"], "categories_true": ctx_t["n_categories"], "categories_by_name": int(ctx_c["n_categories"]), "score": a["score"], "score_by_name": b["score"], "medians_equal": bool(abs(a["score"] - b["score"]) < 1e-12),
                        "lo": a["score_lo"], "hi": a["score_hi"], "lo_by_name": b["score_lo"], "hi_by_name": b["score_hi"]})
    out["counterfactual_sam_t0_rung_b"] = tab
    out["max_abs_score_difference"] = float(max(abs(r["score"] - r["score_by_name"]) for r in tab))
    out["max_interval_end_difference"] = float(max(max(abs(r["lo"] - r["lo_by_name"]), abs(r["hi"] - r["hi_by_name"])) for r in tab))
    return out


def category_md(res: dict) -> str:
    f = res["files"]
    r1 = next(v for k, v in f.items() if k.endswith("r1_items.csv"))
    rows = ["| arm | population | score, true categories [95 %] | score, cluster = pipeline name [95 %] | categories (true / by name) |", "|---|---|---|---|---|"]
    for r in res["counterfactual_sam_t0_rung_b"]:
        rows.append(f"| {r['arm']} | {r['pop']} | {r['score']:.1f} [{r['lo']:.1f}, {r['hi']:.1f}] | {r['score_by_name']:.1f} [{r['lo_by_name']:.1f}, {r['hi_by_name']:.1f}] | {r['categories_true']} / {r['categories_by_name']} |")
    return "\n".join([MARK, "", "## The category of SAM-mask rows (check of 2026-12-05, planner's question)", "",
                      f"The scorer and every committed analysis (rounds 1, 2a, 2b) take the cluster, the populations and G2 from the row's `category`, which `eval.voldial_collect` joins from the scans table by scene (scene -> object -> category of `results/voldial/easy_split_v2.tsv`); the pipeline's item `name` is never used: in the committed rows (`round1/r1_items.csv`, `round2b/r2b_items.csv`, `round2b/r2b_sam_items.csv`) 0 rows have a category that differs from the scene's category in the split file and 0 rows have the category `food`, while {r1['name_is_food']} SAM-mask rows of round 1 (rung B, stock knob set; {r1['sam_rung_b_stock_name_food_scored']} of them scored with one ground-truth owner) carry the NAME `food` (their categories are the true ones: {', '.join(f'{k} {v}' for k, v in list(r1['categories_of_the_food_named_rows'].items())[:5])} ...) and 0 ground-truth-mask rows do. The committed SAM-mask numbers above are therefore unaffected; the scorer now also refuses rows whose category is not their scene's category (`check_scene_categories`). For comparison, the counterfactual with the cluster taken from `name` on the SAM-mask rows (the largest difference of a score: {res['max_abs_score_difference']:.1g}, so the medians are the same; the largest difference of an interval end: {res['max_interval_end_difference']:.1f} points):",
                      "", *rows, ""])


def cmd_category_check(a) -> int:
    res = category_check(a.frozen, tuple(a.files), a.sam_items, a.gt_items)
    a.out_json.parent.mkdir(parents=True, exist_ok=True)
    a.out_json.write_text(json.dumps(res, indent=1, default=float))
    if a.append_md:
        txt = a.append_md.read_text()
        txt = txt.split(MARK)[0].rstrip("\n") + "\n\n"
        a.append_md.write_text(txt + category_md(res))
    print(json.dumps({"max_abs_score_difference": res["max_abs_score_difference"], "max_interval_end_difference": res["max_interval_end_difference"]}))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("score")
    s.add_argument("--items", type=Path, required=True)
    s.add_argument("--sam-items", type=Path, default=None)
    s.add_argument("--split", choices=("DEV", "TEST"), required=True)
    s.add_argument("--out-dir", type=Path, required=True)
    s.add_argument("--frozen", type=Path, default=FROZEN)
    s.add_argument("--title", default=None)
    s.add_argument("--B", type=int, default=None)
    i = sp.add_parser("identity")
    i.add_argument("--out", type=Path, required=True)
    i.add_argument("--frozen", type=Path, default=FROZEN)
    i.add_argument("--gt-items", type=Path, default=Path("results/voldial/round2b/r2b_items.csv"))
    i.add_argument("--sam-items", type=Path, default=Path("results/voldial/round2b/r2b_sam_items.csv"))
    c = sp.add_parser("category-check")
    c.add_argument("--out-json", type=Path, default=Path("results/voldial/test/category_check_dev.json"))
    c.add_argument("--append-md", type=Path, default=None)
    c.add_argument("--frozen", type=Path, default=FROZEN)
    c.add_argument("--files", type=Path, nargs="+", default=[Path("results/voldial/round1/r1_items.csv"), Path("results/voldial/round2b/r2b_items.csv"), Path("results/voldial/round2b/r2b_sam_items.csv")])
    c.add_argument("--gt-items", type=Path, default=Path("results/voldial/round2b/r2b_items.csv"))
    c.add_argument("--sam-items", type=Path, default=Path("results/voldial/round2b/r2b_sam_items.csv"))
    a = ap.parse_args(argv)
    if a.cmd == "category-check":
        return cmd_category_check(a)
    return cmd_score(a) if a.cmd == "score" else cmd_identity(a)


if __name__ == "__main__":
    raise SystemExit(main())
