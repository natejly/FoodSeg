"""voldial_a7_check: every number of the planner's text of amendment A7 (docs/VOL_DIAL.md) checked against the committed DEV-side files, and what the declared procedure of 0.7 returns at T2 and T6.

Run from the repo root:  PYTHONPATH=pipeline:. python3 -m tools.voldial_a7_check [--out results/voldial/a7_checks.json] [--md results/voldial/a7_checks.md]

Reads only: results/voldial/round2a/tables/{ranked_all,ranked,g3,g3_f5_sets,families_best,union_loco}.csv, results/voldial/round2b/tables/f7_bs_best.csv, results/voldial/easy_split_v2.tsv (counts of the committed
split file only), results/voldial/round1/r1_items.csv (the category column, DEV rows) and results/corrfit_real/real_cells.csv.  No TEST scan, list, cell or row is read.
Every check is (A7 item, the claim as printed, the A7 value as a string, the file and row it comes from, the file's value formatted the way A7 prints it, match yes / no); a number that does not match is listed with
the file's value and nothing is changed in the planner's text.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

R2A = "results/voldial/round2a/tables"
R2B = "results/voldial/round2b/tables"


def f1(v, sign=False) -> str:
    return (f"{float(v):+.1f}" if sign else f"{float(v):.1f}")


class Checker:
    def __init__(self):
        self.rows: list[dict] = []

    def add(self, item: str, claim: str, a7: str, source: str, file_value: str, ok: bool | None = None):
        ok = (a7 == file_value) if ok is None else bool(ok)
        self.rows.append({"a7_item": item, "claim": claim, "a7_value": a7, "file_and_row": source, "file_value": file_value, "match": "yes" if ok else "no"})


def pick(df: pd.DataFrame, **kw) -> pd.Series:
    m = np.ones(len(df), bool)
    for k, v in kw.items():
        m &= (df[k].astype(str) == str(v)).to_numpy()
    if m.sum() != 1:
        raise ValueError(f"{kw}: {int(m.sum())} rows, expected 1")
    return df[m].iloc[0]


def check(root: Path) -> dict:
    ra = pd.read_csv(root / R2A / "ranked_all.csv")
    rk = pd.read_csv(root / R2A / "ranked.csv")
    g3 = pd.read_csv(root / R2A / "g3.csv")
    g3f = pd.read_csv(root / R2A / "g3_f5_sets.csv")
    fb = pd.read_csv(root / R2A / "families_best.csv")
    ul = pd.read_csv(root / R2A / "union_loco.csv")
    bs = pd.read_csv(root / R2B / "f7_bs_best.csv")
    sp = pd.read_csv(root / "results/voldial/easy_split_v2.tsv", sep="\t")
    rc = pd.read_csv(root / "results/corrfit_real/real_cells.csv")
    r1 = pd.read_csv(root / "results/voldial/round1/r1_items.csv", usecols=["scene", "split", "category"], low_memory=False)
    C = Checker()
    base = dict(masks="gt", context="T0", pop="all")
    pl = pick(ra, **base, kind="reference", config="plane|stock")
    bl = pick(ra, **base, kind="family best", family="BL", config="blend|w0.75")
    gt = pick(ra, **base, kind="reference", config="stock|stock")
    cv = pick(ra, **base, kind="reference", config="carve|stock")
    src = "round2a/tables/ranked_all.csv (gt, T0, all, "

    # ---- item 1: the guards of the T0 candidates (on the LOCO predictions)
    C.add("1", "plane closing at T0 passes G1", "True", src + "reference plane|stock) g1_loco", str(bool(pl.g1_loco)))
    C.add("1", "plane closing at T0 fails G2", "False", src + "reference plane|stock) g2_loco", str(bool(pl.g2_loco)))
    C.add("1", "plane closing at T0 fails G3", "False", src + "reference plane|stock) g3_real", str(bool(pl.g3_real)))
    C.add("1", "the blend of plane closing and the carve at T0 fails G1", "False", src + "BL blend|w0.75) g1_loco", str(bool(bl.g1_loco)))
    C.add("1", "the blend of plane closing and the carve at T0 fails G3", "False", src + "BL blend|w0.75) g3_real", str(bool(bl.g3_real)))
    C.add("1", "(not claimed in A7, for the record) the blend passes G2 under LOCO", "True", src + "BL blend|w0.75) g2_loco", str(bool(bl.g2_loco)))

    t0 = ra[(ra.masks == "gt") & (ra.context == "T0") & (ra["pop"] == "all")]
    t0 = t0[~((t0.config == "stock|stock") & (t0.kind == "reference"))]
    t0 = t0[~((t0.config == "stock|stock") & (t0.family == "F5"))]
    bad = [r.config for r in t0.itertuples() if not (bool(r.g1_loco) and bool(r.g2_loco) and (False if (pd.isna(r.g3_real)) else bool(r.g3_real)))]
    C.add("1", "every T0 candidate of ranked_all.csv other than the shipped gate fails G1, G2 or G3 (guards on the LOCO predictions; G3 not computable counts as not passed)", "True", src + "all rows other than the gate) g1_loco, g2_loco, g3_real: " + str(len(t0)) + " rows, failing " + str(len(bad)) + ": " + ", ".join(sorted(set(bad))), str(len(bad) == len(t0)))

    # ---- item 2: the weight and the comparison of the blends at T0
    fam = pick(fb, masks="gt", context="T0", pop="all", family="BL")
    C.add("2", "inside the family the rule's pick on all DEV categories (in sample) is w = 0.75", "blend|w0.75", "round2a/tables/families_best.csv (gt, T0, all, BL) best", str(fam["best"]))
    C.add("2", "the family's candidates: the grid w in {0.25, 0.5, 0.75} plus plane closing (w = 1), the forced carve (w = 0) and the shipped gate", "6", "round2a/tables/families_best.csv (gt, T0, all, BL) candidates", str(int(fam["candidates"])))
    b = bs[(bs.capture == "T0") & (bs.rung == "B") & (bs.population == "all") & (bs.masks == "gt") & (bs.family == "BS")].set_index("variant")
    ins = {"BS on_carve d8m8 w0.75": float(b.loc["on_carve", "pick_score"]), "BS only d2m1 w0.75": float(b.loc["only", "pick_score"]), "BS deep d8m5 w0.75 (not an arm)": float(b.loc["deep", "pick_score"]), "BL w0.75 (C1)": float(bl.insample_score)}
    lo_ = {"BS on_carve d8m8 w0.75": float(b.loc["on_carve", "loco_score"]), "BS only d2m1 w0.75": float(b.loc["only", "loco_score"]), "BS deep d8m5 w0.75 (not an arm)": float(b.loc["deep", "loco_score"]), "BL w0.75 (C1)": float(bl.loco_score)}
    C.add("2", "in-sample score of the blends with either carve: lower end 6.5", "6.5", "round2b/tables/f7_bs_best.csv (T0, B, all, gt) pick_score and round2a ranked_all insample_score: min " + str({k: round(v, 3) for k, v in ins.items()}), f1(min(ins.values())))
    C.add("2", "in-sample score of the blends with either carve: upper end 7.1", "7.1", "same: max", f1(max(ins.values())))
    C.add("2", "plane closing in sample 7.7", "7.7", src + "reference plane|stock) insample_score", f1(pl.insample_score))
    C.add("2", "LOCO score of the blends with either carve: lower end 7.1", "7.1", "round2b/tables/f7_bs_best.csv loco_score and round2a ranked_all loco_score: min " + str({k: round(v, 3) for k, v in lo_.items()}), f1(min(lo_.values())))
    C.add("2", "LOCO score of the blends with either carve: upper end 8.5", "8.5", "same: max", f1(max(lo_.values())))
    C.add("2", "plane closing under LOCO 7.7", "7.7", src + "reference plane|stock) loco_score", f1(pl.loco_score))
    ivs = {"BS on_carve": (b.loc["on_carve", "loco_minus_plane_lo"], b.loc["on_carve", "loco_minus_plane_hi"]), "BS only": (b.loc["only", "loco_minus_plane_lo"], b.loc["only", "loco_minus_plane_hi"]),
           "BS deep": (b.loc["deep", "loco_minus_plane_lo"], b.loc["deep", "loco_minus_plane_hi"]), "BL w0.75": (bl.d_plane_lo, bl.d_plane_hi)}
    C.add("2", "every interval of the LOCO difference to plane closing includes 0", "True", "round2b f7_bs_best.csv loco_minus_plane_lo/hi and round2a ranked_all d_plane_lo/hi: " + str({k: (round(float(x), 2), round(float(y), 2)) for k, (x, y) in ivs.items()}),
          str(all(float(x) < 0 < float(y) for x, y in ivs.values())))

    # ---- item 3: the 46 DEV items
    C.add("3", "46 DEV items", "46", src + "BL blend|w0.75) n_items", str(int(bl.n_items)))
    C.add("3", "(categories of the 46 items, for the record)", "21", src + "BL blend|w0.75) n_cats", str(int(bl.n_cats)))
    C.add("3", "in-sample score of C1 7.0", "7.0", src + "BL blend|w0.75) insample_score", f1(bl.insample_score))
    C.add("3", "in-sample score of plane closing 7.7", "7.7", src + "reference plane|stock) insample_score", f1(pl.insample_score))
    C.add("3", "in-sample score of the shipped gate 16.1", "16.1", src + "reference stock|stock) insample_score", f1(gt.insample_score))
    C.add("3", "C1 under LOCO 8.5", "8.5", src + "BL blend|w0.75) loco_score", f1(bl.loco_score))
    C.add("3", "C1 under LOCO, interval lower end 5.1", "5.1", src + "BL blend|w0.75) loco_lo", f1(bl.loco_lo))
    C.add("3", "C1 under LOCO, interval upper end 14.8", "14.8", src + "BL blend|w0.75) loco_hi", f1(bl.loco_hi))
    C.add("3", "paired difference to plane closing +0.8", "+0.8", src + "BL blend|w0.75) d_plane", f1(bl.d_plane, True))
    C.add("3", "... its interval lower end -0.6", "-0.6", src + "BL blend|w0.75) d_plane_lo", f1(bl.d_plane_lo, True))
    C.add("3", "... its interval upper end +3.3", "+3.3", src + "BL blend|w0.75) d_plane_hi", f1(bl.d_plane_hi, True))
    C.add("3", "paired difference to the shipped gate -7.6", "-7.6", src + "BL blend|w0.75) d_gate", f1(bl.d_gate, True))
    C.add("3", "... its interval lower end -10.9", "-10.9", src + "BL blend|w0.75) d_gate_lo", f1(bl.d_gate_lo, True))
    C.add("3", "... its interval upper end -2.4", "-2.4", src + "BL blend|w0.75) d_gate_hi", f1(bl.d_gate_hi, True))
    C.add("3", "signed median of C1 +3.6 % (iphone_v2), LOCO", "+3.6", src + "BL blend|w0.75) loco_signed_ip", f1(bl.loco_signed_ip, True))
    C.add("3", "signed median of C1 +1.0 % (lidar_v3b), LOCO", "+1.0", src + "BL blend|w0.75) loco_signed_v3b", f1(bl.loco_signed_v3b, True))
    C.add("3", "G1 fails for C1 (signed median outside +-2 %)", "False", src + "BL blend|w0.75) g1_loco", str(bool(bl.g1_loco)))
    C.add("3", "with the chain's masks C1 scores 8.1", "8.1", src + "BL blend|w0.75) sam_score", f1(bl.sam_score))
    C.add("3", "with the chain's masks plane closing scores 7.9", "7.9", src + "reference plane|stock) sam_score", f1(pl.sam_score))
    C.add("3", "forced carve signed median +12.9 % (iphone_v2), at T0", "+12.9", src + "reference carve|stock) loco_signed_ip", f1(cv.loco_signed_ip, True))
    C.add("3", "forced carve signed median +10.7 % (lidar_v3b), at T0", "+10.7", src + "reference carve|stock) loco_signed_v3b", f1(cv.loco_signed_v3b, True))
    C.add("3", "plane closing signed median +0.7 % (iphone_v2)", "+0.7", src + "reference plane|stock) loco_signed_ip", f1(pl.loco_signed_ip, True))
    C.add("3", "plane closing signed median -0.1 % (lidar_v3b)", "-0.1", src + "reference plane|stock) loco_signed_v3b", f1(pl.loco_signed_v3b, True))

    # ---- item 3: the four real cells (order kiwi A, sweet potato A, sweet potato B, kiwi B)
    A, B = "20261017_212836", "20261017_213105"
    cells = [f"{A}:kiwi", f"{A}:sweet potato", f"{B}:sweet potato", f"{B}:kiwi"]
    arms = {"shipped gate": ("stock|stock", "9.2 / 2.4 / 1.3 / 0.5"), "plane closing": ("plane|stock", "5.3 / 1.7 / 12.2 / 11.3"), "C1 (blend w0.75)": ("blend|w0.75", "6.3 / 0.7 / 9.6 / 8.7"), "blend w0.5": ("blend|w0.5", "7.2 / 0.3 / 6.9 / 6.1")}
    for nm, (cfg, a7) in arms.items():
        r = pick(g3, config=cfg)
        C.add("3", f"real cells APE in %, order kiwi A / sweet potato A / sweet potato B / kiwi B: {nm}", a7, f"round2a/tables/g3.csv (config {cfg}) ape_<scan>:<item>", " / ".join(f1(r[f"ape_{c}"]) for c in cells))
    for cfg, a7 in (("plane|stock", "10.9"), ("blend|w0.75", "8.3"), ("blend|w0.5", "5.6")):
        r = pick(g3, config=cfg)
        C.add("3", f"G3 worst excess over the gate in points: {cfg}", a7, f"round2a/tables/g3.csv (config {cfg}) worst_excess_points", f1(r.worst_excess_points))
        C.add("3", f"G3 fails for {cfg}", "False", f"round2a/tables/g3.csv (config {cfg}) g3", str(bool(r.g3)))
    truth = rc[rc["n"].astype(str) == "all"]
    car = {f"{r.scan}:{r['item']}": 100 * abs(r.carve_ml - r.truth_ml) / r.truth_ml for _, r in truth.iterrows()}
    pla = {f"{r.scan}:{r['item']}": 100 * abs(r.plane_ml - r.truth_ml) / r.truth_ml for _, r in truth.iterrows()}
    C.add("3", "on real scan A plane closing is the closer one for both foods", "True", "results/corrfit_real/real_cells.csv (n = all) |carve_ml| and |plane_ml| against truth_ml, scan 20261017_212836: carve " + str({k: round(v, 2) for k, v in car.items() if k.startswith(A)}) + " plane " + str({k: round(v, 2) for k, v in pla.items() if k.startswith(A)}),
          str(all(pla[c] < car[c] for c in cells[:2])))
    C.add("3", "on real scan B the carve is within 1.3 %", "True", "same, scan 20261017_213105: carve APE " + str({k: round(v, 2) for k, v in car.items() if k.startswith(B)}), str(all(car[c] <= 1.3 + 0.05 for c in cells[2:])))
    C.add("3", "on real scan B plane closing is off by 11 to 12 %", "True", "same: plane APE " + str({k: round(v, 2) for k, v in pla.items() if k.startswith(B)}), str(all(11.0 <= round(pla[c], 0) <= 12.0 for c in cells[2:])))
    C.add("3", "(for the record) on the real cells the shipped gate chose the carve everywhere, so the forced carve equals the shipped gate there", "True", "results/corrfit_real/real_cells.csv (n = all) stock_ml == carve_ml", str(bool((truth.stock_ml == truth.carve_ml).all())))

    # ---- item 6 and 7: the sets
    tst, dev = sp[sp.split == "TEST"], sp[sp.split == "DEV"]
    C.add("6", "TEST: 11 categories", "11", "results/voldial/easy_split_v2.tsv", str(tst.category.nunique()))
    C.add("6", "TEST: 28 objects", "28", "results/voldial/easy_split_v2.tsv", str(len(tst)))
    C.add("6", "TEST: in 28 scenes", "28", "results/voldial/easy_split_v2.tsv", str(tst.scene_id.nunique()))
    C.add("6", "the three re-drawn scenes s998010, s998019, s998023 are TEST scenes", "True", "results/voldial/easy_split_v2.tsv", str(set(tst.scene_id) >= {"s998010", "s998019", "s998023"}))
    five = ["s998044", "s998050", "s998053", "s998054", "s998064"]
    C.add("7", "the five restored scenes are DEV scenes", "True", "results/voldial/easy_split_v2.tsv", str(set(dev.scene_id) >= set(five)))
    r1dev = r1[r1.split == "DEV"]
    C.add("7", "the 46 DEV scenes of rounds 1 to 2b do not contain any of the five restored scenes", "True", "results/voldial/round1/r1_items.csv scene column (DEV rows)", str(not (set(r1dev.scene) & set(five))))
    C.add("7", "DEV: 51 scenes in 22 categories (46 in 21 before the re-draw)", "51 / 22 / 46 / 21", "results/voldial/easy_split_v2.tsv; round1/r1_items.csv", f"{len(dev)} / {dev.category.nunique()} / {r1dev.scene.nunique()} / {r1dev.category.nunique()}")
    mango = dev[dev.category == "mango"]
    C.add("7", "mango is a DEV category that rounds 1 to 2b did not have", "True", "easy_split_v2.tsv (mango: " + str(list(mango.scene_id)) + ") and round1/r1_items.csv categories", str(len(mango) == 1 and "mango" not in set(r1dev.category)))

    # ---- item 8 and item 5
    bsn = [c for c in list(g3.config) + list(g3f.config) if str(c).startswith("BS|")]
    C.add("8", "C4 and C5 have not been run on the real cells before (no BS configuration in g3.csv or g3_f5_sets.csv)", "True", "round2a/tables/g3.csv and g3_f5_sets.csv config column", str(len(bsn) == 0))
    from eval import voldial_stats as S
    C.add("5", "bootstrap: B = 10 000", "10000", "pipeline/eval/voldial_stats.py B_DEFAULT", str(S.B_DEFAULT))
    C.add("1", "(for the record) the arms at T0 of the F7 blends are the rule picks of round 2b: BS on_carve d8m8 w0.75 and BS only d2m1 w0.75", "d8m8|w0.75 / d2m1|w0.75", "round2b/tables/f7_bs_best.csv (T0, B, all, gt) pick_setting", f"{b.loc['on_carve', 'pick_setting']} / {b.loc['only', 'pick_setting']}")

    out = {"checks": C.rows, "n_checks": len(C.rows), "n_mismatch": int(sum(r["match"] != "yes" for r in C.rows)), "mismatches": [r for r in C.rows if r["match"] != "yes"]}
    out["procedure_t2_t6"] = procedure(ra, rk, g3, ul)
    return out


def procedure(ra: pd.DataFrame, rk: pd.DataFrame, g3: pd.DataFrame, ul: pd.DataFrame) -> dict:
    """What the declared procedure of 0.7 returns at T2 and T6 (ground-truth masks, all items and 20 mL and above): from ranked_all.csv (the best setting of every family and the references, guards in sample on all DEV items), from ranked.csv (the first three candidates of the rule with
    the guards, `rule_guarded`), from g3.csv (G3 of the named configurations) and from union_loco.csv (the whole procedure over every configuration, nested leave-one-category-out)."""
    g3m = g3.set_index("config")
    res = {}
    for cap in ("T2", "T6"):
        for pop in ("all", "ge20"):
            x = ra[(ra.masks == "gt") & (ra.context == cap) & (ra["pop"] == pop)]
            adm = x[(x.g1_insample.astype(bool)) & (x.g2_insample.astype(bool))]
            rg = rk[(rk.masks == "gt") & (rk.context == cap) & (rk["pop"] == pop) & (rk.rule_guarded > 0)].sort_values("rule_guarded")
            u = ul[(ul.masks == "gt") & (ul.context == cap) & (ul["pop"] == pop)].iloc[0]
            def g3of(cfg):
                if cfg in g3m.index and pd.notna(g3m.loc[cfg, "g3"]):
                    return {"g3": bool(g3m.loc[cfg, "g3"]), "worst_excess_points": round(float(g3m.loc[cfg, "worst_excess_points"]), 2)}
                return {"g3": None}
            res[f"{cap}|{pop}"] = {
                "ranked_all_rows": int(len(x)),
                "ranked_all_rows_passing_g1_and_g2_in_sample": [{"config": r.config, "kind": r.kind, "insample_score": round(float(r.insample_score), 3), **g3of(r.config)} for r in adm.itertuples()],
                "ranked_all_rows_passing_g1_in_sample": int(x.g1_insample.astype(bool).sum()),
                "rule_with_guards_first_candidates_ranked_csv": [{"position": int(r.rule_guarded), "config": r.config, "changes": int(r.changes), "score": round(float(r.score), 3), "g1": bool(r.g1), "g2": bool(r.g2), **g3of(r.config)} for r in rg.itertuples()],
                "union_loco": {"configs": int(u.configs), "loco_without_guards": round(float(u.unguarded_score), 3), "loco_with_g1_g2": (None if pd.isna(u.guarded_score) else round(float(u.guarded_score), 3)), "folds_not_stock_guarded": (None if pd.isna(u.guarded_folds_not_stock) else int(u.guarded_folds_not_stock))},
            }
    return res


def to_md(res: dict) -> str:
    out = ["| A7 item | claim | A7 value | file and row | file value | match |", "|---|---|---|---|---|---|"]
    for r in res["checks"]:
        out.append("| " + " | ".join(str(r[k]).replace("|", "/") for k in ("a7_item", "claim", "a7_value", "file_and_row", "file_value", "match")) + " |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("results/voldial/a7_checks.json"))
    ap.add_argument("--md", type=Path, default=None)
    a = ap.parse_args(argv)
    res = check(a.root)
    a.out.write_text(json.dumps(res, indent=1, default=str))
    if a.md:
        a.md.write_text(to_md(res))
    print(json.dumps({k: res[k] for k in ("n_checks", "n_mismatch")}))
    for m in res["mismatches"]:
        print("MISMATCH:", json.dumps(m))
    return 0 if res["n_mismatch"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
