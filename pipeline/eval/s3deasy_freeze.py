"""s3deasy_freeze: the freeze of the SAM 3D arms of the second TEST event (docs/S3D_EASY.md amendment A3 and the worker's reading A3.w).

    python -m eval.s3deasy_freeze --score results/s3deasy/score --rows results/s3deasy/item_rows.csv --a3-commit SHA --out results/s3deasy/frozen_s3d.json [--force]

The DEV scorer (`eval.s3deasy_score`) has written `tables.csv` and `summary.json`.  This module reads from `tables.csv` the score of the 16 candidate configurations of the primary context (masks gt, rung B, capture T0, set
all46, population all: the in-sample DEV score of A3 item 2), applies the tie rule of A3 (`t1_choice` below: THE rule, as code), and writes `frozen_s3d.json`: T1, T2 and T3 with their machine-readable definitions, the
comparisons and the statement of A3 item 3, the two category groups, the commit of A3 and the hashes of the DEV files it was made from.  It computes no TEST quantity, reads no TEST file and no truth.

The scorer's own in-sample choice with the guards off (`selection.insample_unguarded` of `summary.json`, `voldial_score.pick`: tolerance 0.3, fewest changed constants, plan order) is the same rule; the freeze records it
next to its own and stops (exit 3, nothing written) if the two differ, unless `--force` is given after a look.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

ARMS = ("S_ext", "S_fuse", "S_mid", "S_hid")           # the tie order of A3: S_ext, S_fuse, S_mid, S_hid
WEIGHTS = (0.75, 0.5, 0.25)                             # w = the weight on plane closing; a larger w is preferred in a tie between blends
TOL = 0.3                                               # points of the score (the worse sensor's median APE)
PRIMARY = {"masks": "gt", "rung": "B", "set": "all46", "pop": "all"}
GROUP_I = ("bell pepper", "cabbage", "cauliflower", "chicken wings", "shrimp")             # hollow or irregular (A3 item 3)
GROUP_II = ("avocado", "bagel", "baked potato", "egg", "lychee", "tomato")                 # compact (A3 item 3)

STATEMENT = "T_k is better than the owner's blend on held-out foods"


# ------------------------------------------------------------------------------------------------------------------------------ the rule (A3 item 2, as code)
def candidate_names() -> list[str]:
    """The 16 configurations of A3 item 2: S_ext, S_fuse, S_mid, S_hid alone, then each blended with plane closing at w = 0.75, 0.5, 0.25 (names as the scorer's `config` column)."""
    return list(ARMS) + [f"{a}|w{w:g}" for w in WEIGHTS for a in ARMS]


def parse(name: str) -> tuple[str, float | None]:
    arm, _, tail = name.partition("|w")
    if arm not in ARMS or (tail and float(tail) not in WEIGHTS) or (not tail and "|" in name):
        raise ValueError(f"not one of the 16 configurations of A3: {name!r}")
    return arm, (float(tail) if tail else None)


def tie_key(name: str) -> tuple[int, float, int]:
    """A tie goes to an arm alone before a blend, then to the larger w, then in the order S_ext, S_fuse, S_mid, S_hid: the smallest key wins."""
    arm, w = parse(name)
    return (0 if w is None else 1, 0.0 if w is None else -w, ARMS.index(arm))


def t1_choice(scores: dict[str, float], tol: float = TOL) -> dict:
    """T1 = the configuration with the lowest in-sample DEV score; every configuration within `tol` points of the lowest (a difference of exactly 0.3 is a tie; 1e-12 only absorbs float rounding, as
    `voldial_score.pick`) is tied, and the tie is broken by `tie_key`.  `scores` = name -> score of the primary context; all 16 names must be present and finite (guards off: no configuration is excluded)."""
    names = candidate_names()
    bad = [n for n in names if n not in scores or not math.isfinite(float(scores[n]))]
    if bad:
        raise ValueError(f"no finite in-sample score for {bad}")
    best = min(float(scores[n]) for n in names)
    tied = sorted((n for n in names if float(scores[n]) <= best + tol + 1e-12), key=tie_key)
    lowest = min(names, key=lambda n: (float(scores[n]), tie_key(n)))
    return {"t1": tied[0], "lowest": lowest, "best_score": best, "tied": tied, "tolerance": tol}


# ------------------------------------------------------------------------------------------------------------------------------ definitions
def arm_definition(label: str, name: str, why: str) -> dict:
    arm, w = parse(name)
    s_parts = {"S_ext": ["S_ext"], "S_fuse": ["S_fuse"], "S_mid": ["S_fuse", "f"], "S_hid": ["S_hid"]}[arm]
    return {"label": label, "scorer_name": name, "arm": arm, "blend_w_plane": w,
            "kind": "S arm alone" if w is None else "log-blend of the S arm with plane closing, w on plane closing",
            "formula": f"V = {arm}" if w is None else f"V = exp({w:g} * ln max(V_plane, 1) + {1 - w:g} * ln max({arm}, 1)), V_plane = plane closing (v_plane, 'plane|stock' / C2) of the same sensor, mask source and rung",
            "fit_outputs_needed": s_parts, "chosen_by": why}


def read_primary(tables_csv: Path) -> tuple[dict[str, float], dict]:
    import pandas as pd
    t = pd.read_csv(tables_csv, low_memory=False)
    m = (t["kind"] == "candidate")
    for k, v in PRIMARY.items():
        m &= (t[k] == v)
    p = t[m]
    if len(p) != 16 or set(p["config"]) != set(candidate_names()):
        raise ValueError(f"the primary context of {tables_csv} has {len(p)} candidate rows, not the 16 configurations of A3: {sorted(p['config'])}")
    meta = {k: int(p[k].iloc[0]) for k in ("n_ip", "n_v3b", "n_scenes", "n_categories")}
    return {str(c): float(s) for c, s in zip(p["config"], p["score"])}, meta


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(scores: dict[str, float], meta: dict, files: dict[str, dict], a3_commit: str, scorer_pick: str | None, date: str) -> dict:
    from eval import s3deasy_views as V
    from eval import voldial_stats as S
    ch = t1_choice(scores)
    t1, t2, t3 = ch["t1"], "S_hid", "S_mid"
    arms = {"T1": arm_definition("T1", t1, "the lowest in-sample DEV score among the 16 configurations (GT masks, rung B, T0, guards off), ties by the rule of A3 item 2"),
            "T2": arm_definition("T2", t2, "A3 item 2: S_hid alone (the completion arm)"),
            "T3": arm_definition("T3", t3, "A3 item 2: S_mid alone (the midterm's reported best method)")}
    distinct: list[str] = []
    for lab in ("T1", "T2", "T3"):
        if arms[lab]["scorer_name"] not in distinct:
            distinct.append(arms[lab]["scorer_name"])
    same = {lab: [o for o in ("T1", "T2", "T3") if o != lab and arms[o]["scorer_name"] == arms[lab]["scorer_name"]] for lab in ("T1", "T2", "T3")}
    needs = sorted({x for lab in arms for x in arms[lab]["fit_outputs_needed"]}, key=lambda x: (["S_ext", "S_fuse", "f", "S_hid"].index(x) if x in ("S_ext", "S_fuse", "f", "S_hid") else 9))
    return {
        "frozen": True,
        "name": "s3deasy A3: the SAM 3D arms of the second TEST event",
        "date": date,
        "amendment": "A3 of docs/S3D_EASY.md (planner, 2026-12-05); the worker's reading A3.w of the same document",
        "commit_a3": a3_commit,
        "rule": {"text": "T1 = the single S configuration (S_ext, S_fuse, S_mid, S_hid, alone or log-blended with plane closing at w in {0.25, 0.5, 0.75}) with the lowest in-sample DEV score (GT masks, rung B, T0, all items of the "
                         "context, guards off); configurations within 0.3 points of the lowest are tied; a tie goes to an arm alone before a blend, then to the larger w, then in the order S_ext, S_fuse, S_mid, S_hid. "
                         "T2 = S_hid alone. T3 = S_mid alone. If T1 equals T2 or T3 the event has two S arms.",
                 "code": "eval.s3deasy_freeze.t1_choice / tie_key", "tolerance": TOL, "score": "the worse sensor's median APE (percent) of the scorer's table"},
        "dev_scoring": {"context": {**PRIMARY, "capture": "T0", "population_note": "the scorer's context all46 / all: the items that have a finite value of every candidate arm under both sensors"},
                        **meta, "scores": {n: scores[n] for n in candidate_names()}, "lowest": ch["lowest"], "best_score": ch["best_score"], "tied_within_tolerance": ch["tied"],
                        "scorer_insample_unguarded": scorer_pick, "agrees_with_scorer_pick": (scorer_pick == ch["t1"]) if scorer_pick is not None else None, "files": files},
        "arms": arms,
        "event_arms": distinct,
        "same_as": same,
        "fit_outputs_needed": needs,
        "n_event_arms": len(distinct),
        "views": {"K": V.K_FRAMES, "frame_rule": "eval.s3deasy_views.select_frames: the midterm's --even rule over the candidate frames (tracking normal, non-empty item mask, mask not within 12 px of the border, camera elevation in [15, 80] degrees, "
                                                    "area >= the first of the tiers that leaves K candidates; K picks evenly spaced in frame index: byi[int(round(j))] for j in linspace(0, n - 1, K))",
                  "elevation_deg": list(V.ELEV), "border_px": V.BORDER, "area_tiers_px": list(V.TIERS), "size_px": [V.W, V.H], "capture": "T0 (the standard capture, 24 frames)",
                  "scenes": "the 28 scenes with split TEST in results/voldial/easy_split_v2.tsv (11 categories); list results/s3deasy/test_inputs/gt_list_test.tsv"},
        "mask_sources": {"gt": "the scan's gt/masks/<frame>.png equal to the scene's item id, nearest-resized to 960 x 720 (the views 'gt__<scene>__i<item>__f<frame>.npz')",
                         "chain": "the SAM 3 dump of this morning ($S/voldial/sam_dump_tst/T0), replayed through the stock cell EASY_T0_ip_B_sam_stock of the harness (eval.s3deasy_stock, TEST mode); the item = the pipeline instance the "
                                  "harness scores as the one true item of the scene (only its id is read; tools.s3deasy_test_items); the views 'sam__<scene>__i<item>__f<frame>.npz'"},
        "entry_points": {"views": "python -m eval.s3deasy_views gt|sam --k 12", "stock_cells": "python -m eval.s3deasy_stock --split TEST --allow-test results/voldial/frozen.json (cells EASY_T0_{ip,v3b}_B_{gt,sam}_stock, 28 scenes)",
                         "meshes": "pipeline/eval/splat_s3d/run_sam3d.py --modes pm (unmodified; seed 42; iphone_v2 pointmap depth), scripts/bouchet/s3e_gpu_test.sbatch",
                         "arms": "eval.s3deasy_fit.fit_cell (S_raw, S_ext, S_fuse, f, S_mid, S_hid per cell) with the leak guard eval.s3deasy_leak", "blend": "eval.voldial_r2a.log_blend(plane, S, w)",
                         "statistics": "eval.voldial_stats (Boot, interval, pct): category-clustered percentile intervals, B = 10000, seed %d" % S.SEED},
        "rung": "B", "capture": "T0", "sensors": ["ip", "v3b"], "mask_sets": ["gt", "chain"],
        "populations": {"all": "all items", "ge20": "true volume of 20 mL and above (eval.voldial_r2a.SMALL_ML)"},
        "metrics": "docs/S3D_EASY.md 0.5: median APE per sensor, the score = the worse sensor's median, signed median, p90; category-clustered bootstrap, B = 10000",
        "references": {"file": "results/voldial/test/test_arm_volumes.csv", "C1": {"column": "C1", "label": "BL|w0.75, the owner's blend"}, "C2": {"column": "C2", "label": "plane closing (plane/stock)"},
                       "R0": {"column": "R0", "label": "stock/stock, the shipped gate"}, "item_key": ["scene", "gt_id", "sensor", "masks"], "truth_column": "true_vol_ml", "category_source": "the SCENE (results/voldial/easy_split_v2.tsv), never the row's name"},
        "comparisons": {"arms": ["T1", "T2", "T3"], "against": ["C1", "C2", "R0"], "paired_differences": ["T_k - C1", "T_k - C2", "T_k - R0"],
                        "interval": {"clusters": "category", "B": S.B_DEFAULT, "seed": S.SEED, "level": 0.95, "kind": "percentile"}, "contexts": [{"masks": "gt", "rung": "B", "capture": "T0"}, {"masks": "sam", "rung": "B", "capture": "T0"}]},
        "statement": {"text": STATEMENT, "rule": "the 95 % interval of T_k - C1 excludes 0 on the improving side (upper end < 0), GT masks, population all; printed also for the chain's masks (which does not decide the statement)"},
        "groups": {"I_hollow_or_irregular": list(GROUP_I), "II_compact": list(GROUP_II), "label": "descriptive (small n)", "defined": "A3 item 3, from the first event's errors of the geometric arms, before any S-arm TEST volume existed"},
        "planner_expectation": "A3 item 4: no T arm is better than the owner's blend over all TEST items by the statement of item 3; if SAM 3D helps anywhere it is in group I",
        "discipline": "no setting is chosen on TEST; T1, T2, T3 are fixed from DEV only; the event is reported as 'second TEST event (SAM 3D arms)', separate from the registered result of docs/VOL_DIAL.md A7",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--score", type=Path, required=True, help="the scorer's output directory (tables.csv, summary.json, report.md)")
    ap.add_argument("--rows", type=Path, required=True, help="the DEV item rows the scorer read (hashed into the freeze)")
    ap.add_argument("--a3-commit", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--date", required=True, help="timestamp from `date`")
    ap.add_argument("--force", action="store_true", help="write the freeze although the scorer's own in-sample choice differs from the A3 rule (after a look)")
    a = ap.parse_args(argv)
    scores, meta = read_primary(a.score / "tables.csv")
    summ = json.loads((a.score / "summary.json").read_text())
    scorer_pick = (summ.get("selection", {}).get("gt/B/all46/all") or {}).get("insample_unguarded")
    files = {k: {"path": str(p), "sha256": sha256(p)} for k, p in (("item_rows", a.rows), ("tables", a.score / "tables.csv"), ("summary", a.score / "summary.json"), ("report", a.score / "report.md"))}
    fz = build(scores, meta, files, a.a3_commit, scorer_pick, a.date)
    ch = t1_choice(scores)
    print(f"T1 = {ch['t1']} (lowest {ch['lowest']} at {ch['best_score']:.3f}; tied within {TOL}: {', '.join(ch['tied'])}); the scorer's in-sample unguarded pick: {scorer_pick}")
    if scorer_pick != ch["t1"] and not a.force:
        print("the scorer's in-sample choice differs from the A3 rule: nothing written (exit 3)")
        return 3
    a.out.write_text(json.dumps(fz, indent=1) + "\n")
    print(f"wrote {a.out}: event arms {fz['event_arms']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
