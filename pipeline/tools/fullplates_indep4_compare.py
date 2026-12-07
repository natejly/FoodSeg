#!/usr/bin/env python3
"""fullplates_indep4_compare: number-by-number comparison of my independent numbers of stage 4 (pipeline/tools/fullplates_indep4.py, committed
before this script was written, its own_* files in results/fullplates/indep_stage4/) with the committed results of the stage
(results/fullplates/thin/rows_thin.csv.gz, score4.json, decision4.json).

My side is recomputed by importing the committed tool (same readings, `DEFAULT_RD`); nothing of the other side is used for a number of mine.
Every pair is classed: 'eq1e9' (equal to 1e-9, absolute or relative), 'eq1e6' (equal only at 1e-6), 'diff' (different); strings and booleans
are 'eq' or 'diff'.  A pair where both sides are NaN is equal.

    python3 pipeline/tools/fullplates_indep4_compare.py [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fullplates_indep4 as me  # noqa: E402

REPO = me.REPO
THIN = REPO / "results/fullplates/thin"
ARM_MAP = {"T_C1": "T(C1)", "T_C2": "T(C2)", "T2_C1": "T2(C1)", "T2_C2": "T2(C2)"}
CELL_MAP = {"G/ip": "G_ip", "G/v3b": "G_v3b", "K/ip": "K_ip", "K/v3b": "K_v3b"}
SENS_OF = {"ip": "ip", "v3b": "v3b"}


class Rec:
    def __init__(self) -> None:
        self.rows: list = []

    def add(self, group: str, key: str, mine, theirs) -> None:
        self.rows.append((group, key, mine, theirs))

    def frame(self) -> pd.DataFrame:
        out = []
        for g, k, a, b in self.rows:
            cat, d = classify(a, b)
            out.append(dict(group=g, key=k, mine=str(a), theirs=str(b), abs_diff=d, category=cat))
        return pd.DataFrame(out)


def _isnum(x) -> bool:
    return isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, (bool, np.bool_))


def classify(a, b):
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
        return ("eq" if bool(a) == bool(b) else "diff"), float("nan")
    if _isnum(a) and _isnum(b):
        a, b = float(a), float(b)
        if math.isnan(a) and math.isnan(b):
            return "eq1e9", 0.0
        if math.isnan(a) or math.isnan(b):
            return "diff", float("nan")
        d = abs(a - b)
        for tol, cat in ((1e-9, "eq1e9"), (1e-6, "eq1e6")):
            if d <= tol or d <= tol * max(abs(a), abs(b)):
                return cat, d
        return "diff", d
    if (a is None or (isinstance(a, float) and math.isnan(a))) and (b is None or (isinstance(b, float) and math.isnan(b))):
        return "eq", float("nan")
    return ("eq" if str(a) == str(b) else "diff"), float("nan")


def fam_interval(P: dict, cell: str, arm: str, rd: dict):
    """Family-clustered interval of the affected-items difference (the first worker reports one; it decides nothing)."""
    c = P["cell"][cell]
    X = arm[arm.index("(") + 1:-1]
    aff = c["aff"][arm]
    fam = c["f"]["family"].values
    labs = sorted(set(fam))
    pos = {l: i for i, l in enumerate(labs)}
    ci = np.array([pos[x] for x in fam[aff]])
    if aff.sum() == 0:
        return float("nan"), float("nan"), 0
    cnt = me.draws(len(labs), rd["B"], rd["seed_family"])
    d = me.wmedian(cnt, ci, c["ape"][arm][aff]) - me.wmedian(cnt, ci, c["ape"][X][aff])
    lo, hi = me.interval_of(d, rd)
    return lo, hi, int(np.isnan(d).sum())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(me.OUT))
    out = Path(ap.parse_args(argv).out)
    rd = dict(me.DEFAULT_RD)
    data = me.Data()
    P = me.prepare(data, rd)
    r06 = me.rule06(P, rd)
    a2 = me.a2_eval(P, rd)
    ex = me.expectations(data, P, rd, r06, a2)
    rows = pd.read_csv(THIN / "rows_thin.csv.gz", low_memory=False)
    score = json.load(open(THIN / "score4.json"))
    dec = json.load(open(THIN / "decision4.json"))
    R = Rec()

    # ---------------------------------------------------------------- 1. per-item rows
    cellsall = dict(CELL_MAP)
    cellsall.update({"G/val": "G_val", "K/val": "K_val"})
    for theirs_cell, mine_cell in cellsall.items():
        t = rows[rows["cell"] == theirs_cell].copy().reset_index(drop=True)
        if mine_cell.endswith("_val"):
            kind = mine_cell[0]
            v = P["val"][kind]
            f = v["f"].copy()
            vol, aff = v["vol"], v["aff"]
        else:
            c = P["cell"][mine_cell]
            f, vol, aff = c["f"].copy(), c["vol"], c["aff"]
        f = f.reset_index(drop=True)
        f["key"] = f["scene"].astype(str) + "|" + f["Vg"].round(6).astype(str)
        t["key"] = t["scene"].astype(str) + "|" + t["vt"].astype(float).round(6).astype(str)
        g = mine_cell
        R.add(f"items/{g}", "n_rows", len(f), len(t))
        R.add(f"items/{g}", "key_unique_mine", not f["key"].duplicated().any(), True)
        R.add(f"items/{g}", "key_unique_theirs", not t["key"].duplicated().any(), True)
        m = f.reset_index().merge(t.reset_index(), on="key", how="outer", suffixes=("_m", "_t"), indicator=True)
        R.add(f"items/{g}", "keys_only_in_one_side", int((m["_merge"] != "both").sum()), 0)
        m = m[m["_merge"] == "both"]
        im, it = m["index_m"].astype(int).values, m["index_t"].astype(int).values
        for i_m, i_t in zip(im, it):
            sc = f.at[i_m, "scene"]
            key = f"{sc}|{f.at[i_m, 'Vg']:.6f}"
            R.add(f"items/{g}/Vg", key, f.at[i_m, "Vg"], t.at[i_t, "vt"])
            R.add(f"items/{g}/found", key, bool(f.at[i_m, "found"] == 1), bool(t.at[i_t, "found"]))
            R.add(f"items/{g}/name", key, f.at[i_m, "name"] if isinstance(f.at[i_m, "name"], str) else "", t.at[i_t, "name"] if isinstance(t.at[i_t, "name"], str) else "")
            R.add(f"items/{g}/area", key, f.at[i_m, "A"], t.at[i_t, "area"])
            R.add(f"items/{g}/height", key, f.at[i_m, "h"], t.at[i_t, "height"])
            if "V_R0" in f:
                R.add(f"items/{g}/R0", key, f.at[i_m, "V_R0"], t.at[i_t, "R0"])
            for X in ("C1", "C2"):
                R.add(f"items/{g}/{X}", key, vol[X][i_m], t.at[i_t, X])
            for a_t, a_m in ARM_MAP.items():
                R.add(f"items/{g}/{a_t}", key, vol[a_m][i_m], t.at[i_t, a_t])
                R.add(f"items/{g}/aff_{a_t}", key, bool(aff[a_m][i_m]), bool(t.at[i_t, "aff_" + a_t]))

    # ---------------------------------------------------------------- 2. cmp[arm][cell] of score4.json
    for a_t, a_m in ARM_MAP.items():
        X = a_m[a_m.index("(") + 1:-1]
        for theirs_cell, mine_cell in cellsall.items():
            s = score["cmp"][a_t][theirs_cell]
            if mine_cell.endswith("_val"):
                v = P["val"][mine_cell[0]]
                f, ape, vol, aff = v["f"], v["ape"], v["vol"], v["aff"][a_m]
                sgn = {a: me.sgn_of(vol[a], f["Vg"].values) for a in (X, a_m)}
            else:
                c = P["cell"][mine_cell]
                f, ape, vol, aff = c["f"], c["ape"], c["vol"], c["aff"][a_m]
                sgn = c["sgn"]
            fnd = f["found"].values == 1
            g = f"cmp/{a_t}/{theirs_cell}"
            R.add(g, "n", len(f), s["n"])
            R.add(g, "n_found", int(fnd.sum()), s["n_found"])
            R.add(g, "n_affected", int(aff.sum()), s["n_affected"])
            R.add(g, "share_affected", aff.sum() / len(f), s["share_affected"])
            R.add(g, "med_x", me.med(ape[X]), s["med_x"])
            R.add(g, "med_t", me.med(ape[a_m]), s["med_t"])
            R.add(g, "mean_x", float(np.mean(ape[X])), s["mean_x"])
            R.add(g, "mean_t", float(np.mean(ape[a_m])), s["mean_t"])
            R.add(g, "p90_x", float(np.percentile(ape[X], 90)), s["p90_x"])
            R.add(g, "p90_t", float(np.percentile(ape[a_m], 90)), s["p90_t"])
            R.add(g, "signed_x", me.med(sgn[X][fnd]), s["signed_x"])
            R.add(g, "signed_t", me.med(sgn[a_m][fnd]), s["signed_t"])
            ax, at = ape[X][aff], ape[a_m][aff]
            R.add(g, "aff_med_x", me.med(ax), s["aff_med_x"])
            R.add(g, "aff_med_t", me.med(at), s["aff_med_t"])
            R.add(g, "aff_mean_x", float(np.mean(ax)) if aff.sum() else float("nan"), s["aff_mean_x"])
            R.add(g, "aff_mean_t", float(np.mean(at)) if aff.sum() else float("nan"), s["aff_mean_t"])
            R.add(g, "aff_diff", me.med(at) - me.med(ax), s["aff_diff"])
            R.add(g, "n_worse10", int((at - ax > 10.0).sum()), s["n_worse10"])
            if theirs_cell in CELL_MAP:
                c1 = r06[a_m]["cond1"][mine_cell]
                R.add(g, "aff_diff_scene_lo", c1["lo"], s["aff_diff_scene_lo"])
                R.add(g, "aff_diff_scene_hi", c1["hi"], s["aff_diff_scene_hi"])
                R.add(g, "nan_draws_scene", c1.get("n_draws_empty", 0), s["nan_draws_scene"])
                flo, fhi, fn = fam_interval(P, mine_cell, a_m, rd)
                R.add(g, "aff_diff_family_lo", flo, s["aff_diff_family_lo"])
                R.add(g, "aff_diff_family_hi", fhi, s["aff_diff_family_hi"])
                R.add(g, "nan_draws_family", fn, s["nan_draws_family"])
            if mine_cell.startswith("K") and "n_affected_true_in_class" in s:
                tn = f["true_name"].values[aff]
                cls = "in_S" if a_m.startswith("T(") else "in_S2"
                tab = P["table"].set_index("name")
                in_cls = int(sum(bool(tab.loc[n, cls]) if n in tab.index else False for n in tn))
                R.add(g, "n_affected_true_in_class", in_cls, s["n_affected_true_in_class"])
                chips = int(np.sum(tn == "tortilla chips"))
                R.add(g, "n_affected_chips_by_truth", chips, s["n_affected_chips_by_truth"])
                R.add(g, "n_affected_not_chips", int(aff.sum()) - chips, s["n_affected_not_chips"])

    # ---------------------------------------------------------------- 3. validation block of score4.json (per arm: R0, C2, C1 and the T arms)
    for a_t in ["R0", "C2", "C1"] + list(ARM_MAP):
        a_m = ARM_MAP.get(a_t, a_t)
        for kind in ("G", "K"):
            if a_t == "R0" and kind == "G":
                continue          # my G rows hold R0 only through dual_v_stock, which no condition reads
            v = P["val"][kind]
            s = score["val"][a_t][kind]
            g = f"val/{a_t}/{kind}"
            R.add(g, "med_item", me.med(v["ape"][a_m]), s["med_item"])
            R.add(g, "med_plate", me.med(v["plate"][a_m].values), s["med_plate"])
            R.add(g, "n_items", len(v["f"]), s["n_items"])
            R.add(g, "n_plates", len(v["plate"][a_m]), s["n_plates"])
            if a_t in ARM_MAP:
                R.add(g, "n_affected", int(v["aff"][a_m].sum()), s["n_affected"])
                if kind == "K":
                    R.add(g, "n_affected_extras", int(v["aff_kept"][a_m].sum() - v["aff"][a_m].sum()), s["n_affected_extras"])

    # ---------------------------------------------------------------- 4. decision4.json: rule 0.6 and amendment A2
    for a_t, a_m in ARM_MAP.items():
        r = dec["rules"][a_t]
        mine = r06[a_m]
        for cell in ("G/ip", "G/v3b", "K/ip", "K/v3b"):
            m1, t1 = mine["cond1"][CELL_MAP[cell]], r["cond1"][cell]
            g = f"rule06/{a_t}/cond1/{cell}"
            R.add(g, "n_affected", m1["n_affected"], t1["n_affected"])
            R.add(g, "med_x", m1["median_X"], t1["med_x"])
            R.add(g, "med_t", m1["median_T"], t1["med_t"])
            R.add(g, "diff", m1["diff"], t1["diff"])
            R.add(g, "hi", m1["hi"], t1["hi"])
            R.add(g, "n_ok", m1["enough"], t1["n_ok"])
            R.add(g, "lower", m1["lower"], t1["lower"])
            R.add(g, "below_0", m1["upper_below_0"], t1["below_0"])
            R.add(g, "pass", m1["passed"], t1["pass"])
            m2, t2 = mine["cond2"][CELL_MAP[cell]], r["cond2"]["cells"][cell]
            g = f"rule06/{a_t}/cond2/{cell}"
            R.add(g, "med_x", m2["median_X"], t2["med_x"])
            R.add(g, "med_t", m2["median_T"], t2["med_t"])
            R.add(g, "mean_x", m2["mean_X"], t2["mean_x"])
            R.add(g, "mean_t", m2["mean_T"], t2["mean_t"])
            R.add(g, "pass", m2["passed"], t2["pass"])
        for kind in ("G", "K"):
            mv, tv = mine["cond2"]["val_" + kind], r["cond2"]["val"][kind]
            vv = P["val"][kind]
            X = a_m[a_m.index("(") + 1:-1]
            g = f"rule06/{a_t}/cond2/val_{kind}"
            R.add(g, "med_x", me.med(vv["ape"][X]), tv["med_x"])
            R.add(g, "med_t", me.med(vv["ape"][a_m]), tv["med_t"])
            R.add(g, "plate_med_x", me.med(vv["plate"][X].values), tv["plate_med_x"])
            R.add(g, "plate_med_t", me.med(vv["plate"][a_m].values), tv["plate_med_t"])
            R.add(g, "median_diff", mv["d_median"], tv["median_diff"])
            R.add(g, "plate_diff", mv["d_plate_median"], tv["plate_diff"])
            R.add(g, "pass", mv["passed"], tv["pass"])
        for cell in ("K/ip", "K/v3b"):
            m3, t3 = mine["cond3"][CELL_MAP[cell]], r["cond3"][cell]
            g = f"rule06/{a_t}/cond3/{cell}"
            R.add(g, "n_affected", m3["n_affected"], t3["n_affected"])
            R.add(g, "n_worse", m3["n_worse"], t3["n_worse"])
            R.add(g, "share", m3["share"], t3["share"])
            R.add(g, "pass", m3["passed"], t3["pass"])
        R.add(f"rule06/{a_t}", "holds", mine["holds"], r["holds"])
        R.add(f"rule06/{a_t}", "failing", ",".join(c[1] for c in mine["fail"]), ",".join(str(x) for x in r["failing"]))
    # stage 2's five conditions
    for a_t, a_m in list(ARM_MAP.items()) + [("C1", "C1"), ("C2", "C2")]:
        s = dec["stage2_conditions"][a_t] if a_t in dec["stage2_conditions"] else dec["stage2_base_arms"][a_t]
        mi = a2[a_m]
        g = f"a2/{a_t}"
        R.add(g + "/cond1", "diff", mi["c1"]["point"], s["cond1"]["diff"])
        R.add(g + "/cond1", "lo", mi["c1"]["lo"], s["cond1"]["lo"])
        R.add(g + "/cond1", "hi", mi["c1"]["hi"], s["cond1"]["hi"])
        R.add(g + "/cond1", "margin", mi["c1"]["margin"], s["cond1"]["margin"])
        R.add(g + "/cond1", "pass", mi["c1"]["passed"], s["cond1"]["pass"])
        v = P["val"]["K"]
        x2, r2 = me.med(v["ape"][a_m]), me.med(v["ape"]["R0"])
        R.add(g + "/cond2", "x", x2, s["cond2"]["x"])
        R.add(g + "/cond2", "r0", r2, s["cond2"]["r0"])
        R.add(g + "/cond2", "diff", mi["c2"]["value"], s["cond2"]["diff"])
        R.add(g + "/cond2", "pass", mi["c2"]["passed"], s["cond2"]["pass"])
        for sk, tk in (("ip", "main"), ("v3b", "v3b_nom")):
            cc = P["cell"]["K_" + sk]
            big = cc["f"]["Vg"].values >= 80.0
            R.add(g + f"/cond3/{tk}", "x", me.med(cc["ape"][a_m][big]), s["cond3"][tk]["x"])
            R.add(g + f"/cond3/{tk}", "r0", me.med(cc["ape"]["R0"][big]), s["cond3"][tk]["r0"])
            R.add(g + f"/cond3/{tk}", "diff", mi["c3"]["value"][sk], s["cond3"][tk]["diff"])
            fnd = cc["f"]["found"].values == 1
            R.add(g + f"/cond4/{tk}", "signed_x", me.med(cc["sgn"][a_m][fnd]), s["cond4"][tk]["signed_x"])
            R.add(g + f"/cond4/{tk}", "signed_r0", me.med(cc["sgn"]["R0"][fnd]), s["cond4"][tk]["signed_r0"])
        R.add(g + "/cond3", "pass", mi["c3"]["passed"], s["cond3"]["pass"])
        R.add(g + "/cond4", "pass", mi["c4"]["passed"], s["cond4"]["pass"])
        R.add(g + "/cond3", "margin", mi["c3"]["margin"], s["cond3"]["margin"])
        R.add(g + "/cond4", "margin", mi["c4"]["margin"], s["cond4"]["margin"])
        R.add(g + "/cond5", "x", me.med(v["plate"][a_m].values), s["cond5"]["x"])
        R.add(g + "/cond5", "r0", me.med(v["plate"]["R0"].values), s["cond5"]["r0"])
        R.add(g + "/cond5", "diff", mi["c5"]["value"], s["cond5"]["diff"])
        R.add(g + "/cond5", "pass", mi["c5"]["passed"], s["cond5"]["pass"])
        R.add(g, "holds", mi["holds"], s["holds"])
        R.add(g, "failing", ",".join(c[1] for c in mi["fail"]), ",".join(str(x) for x in s["failing"]))
    for a_t, a_m in ARM_MAP.items():
        A = dec["arms"][a_t]
        R.add(f"verdict/{a_t}", "holds_0_6", r06[a_m]["holds"], A["holds_0_6"])
        R.add(f"verdict/{a_t}", "meets_stage2_five", a2[a_m]["holds"], A["meets_stage2_five"])
        R.add(f"verdict/{a_t}", "offered_before_hold", bool(r06[a_m]["holds"] and a2[a_m]["holds"]), A["offered_as_primary_before_hold"])

    # ---------------------------------------------------------------- 5. expectations
    for arm_lab, arm_t, c_arm in (("T", "T", "T(C2)"), ("T2", "T2", "T2(C2)")):
        e = dec["expectations"][arm_t]
        for sk, nm in (("ip", "iphone_v2"), ("v3b", "lidar_v3b")):
            R.add(f"expect/{arm_t}/c", sk, ex["c_G_chips_median_ape"][f"{c_arm}/{nm}"]["median_ape_chips_T"], e["c"]["values"][sk])
            d = ex["d_K_chips"][nm]
            tp = e["d"]["parts"][sk]
            R.add(f"expect/{arm_t}/d", f"{sk}/n_found_chips", d["n_true_chips_found"], tp["n_found_chips"])
            R.add(f"expect/{arm_t}/d", f"{sk}/share_in_class", d["share_name_in_S" if arm_t == "T" else "share_name_in_S2"], tp["share_in_class"])
            R.add(f"expect/{arm_t}/d", f"{sk}/share_named_chips", d["share_named_tortilla_chips"], tp["share_named_chips"])
            R.add(f"expect/{arm_t}/d", f"{sk}/n_affected", d[f"n_affected/{arm_t}(C1)"], tp["n_affected"])
            R.add(f"expect/{arm_t}/d", f"{sk}/share_affected_not_chips", d[f"share_affected_not_chips/{arm_t}(C1)"], tp["share_affected_not_chips"])
            for X in ("C1", "C2"):
                ee = ex["e_K_fit_falls_T2"][f"T2({X})/{nm}"] if arm_t == "T2" else None
                if ee is not None:
                    R.add(f"expect/{arm_t}/e", f"{X}/{sk}/mean_fall", ee["mean_fall"], e["e"]["parts"][X][sk]["mean_fall"])
                    R.add(f"expect/{arm_t}/e", f"{X}/{sk}/median_fall", ee["median_fall"], e["e"]["parts"][X][sk]["median_fall"])
        if arm_t == "T2":
            R.add("expect/T2/c", "held", ex["c_T2C2_holds_in_10_35_both_sensors"], e["c"]["held"])
            R.add("expect/T2/e", "held", bool(ex["e_all_falls_in_range"] and all(ex["e_T2_hold_by_rule06"].values())), e["e"]["held"])
            R.add("expect/T2/f", "held", ex["f_T2_at_most_3"], e["f"]["held"])
    # T falls of the mean and median (the first worker judges (e) of T by 5 to 18 / 0.5 to 2.5)
    eT = dec["expectations"]["T"]["e"]["parts"]
    for X in ("C1", "C2"):
        for sk, nm in (("ip", "iphone_v2"), ("v3b", "lidar_v3b")):
            cc = P["cell"]["K_" + sk]
            R.add("expect/T/e", f"{X}/{sk}/mean_fall", float(np.mean(cc["ape"][X]) - np.mean(cc["ape"][f"T({X})"])), eT[X][sk]["mean_fall"])
            R.add("expect/T/e", f"{X}/{sk}/median_fall", me.med(cc["ape"][X]) - me.med(cc["ape"][f"T({X})"]), eT[X][sk]["median_fall"])

    df = R.frame()
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "compare_numbers.csv.gz", index=False)
    df["grp"] = df["group"].str.split("/").str[0]
    summ = {"total_pairs": int(len(df)), "by_category": df["category"].value_counts().to_dict(), "by_group": {}}
    for g, d in df.groupby("grp"):
        summ["by_group"][g] = d["category"].value_counts().to_dict()
    diffs = df[df["category"] == "diff"]
    loose = df[df["category"] == "eq1e6"]
    summ["n_diff"], summ["n_loose_only"] = int(len(diffs)), int(len(loose))
    summ["max_abs_diff_among_eq1e9_numeric"] = float(pd.to_numeric(df.loc[df["category"] == "eq1e9", "abs_diff"], errors="coerce").max())
    summ["max_abs_diff_among_eq1e6"] = float(pd.to_numeric(loose["abs_diff"], errors="coerce").max()) if len(loose) else None
    summ["tool_sha256"] = me.sha256_file(HERE / "fullplates_indep4.py")
    summ["compare_sha256"] = me.sha256_file(Path(__file__))
    summ["their_files_sha256"] = {f: me.sha256_file(THIN / f) for f in ("rows_thin.csv.gz", "score4.json", "decision4.json")}
    me.dump_json(out / "compare_summary.json", summ)
    diffs.drop(columns=["grp"]).to_csv(out / "compare_differences.csv", index=False)
    loose.drop(columns=["grp"]).to_csv(out / "compare_loose_only.csv", index=False)
    print(json.dumps(summ["by_category"]), "diff:", len(diffs), "loose only:", len(loose))
    print(json.dumps(summ["by_group"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
