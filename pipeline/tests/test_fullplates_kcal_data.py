"""The independent recomputation of the headline numbers of docs/FULL_PLATES_KCAL.md (stage 5), in plain pandas / numpy.

Nothing here imports `eval.fullplates_kcal`, `eval.fullplates_thin`, `eval.fullplates_chain` or `tools.fullplates_kcal_convfactor`: the arms are rebuilt from stage 2's columns by the formulas of the declaration
(R0 = v_stock, CV = v_carve, C2 = v_plane, C1 = the log blend with 0.75 on the plane volume and 0.25 on the carve volume, a floor of 1 mL inside the blend, T2(X) = min(V_X, A t / 10) for the names of the class S2
that meet the two size conditions, with t, H, L the geometric means of the two models' typical thickness, height and dimension in the frozen prior table), the calories by the rules of 0.4 and the readings of
section 1.2, the per-plate and per-item errors by their definitions in 0.5, and the results are compared with `readout5.json` and `readout5_all.json` (1e-9).  The same file recomputes expectation (b) from the
kept items, the verdict words of the document against `expect5.json`, the two readings of 5.2, and the conversion-factor table of section 6 (record and document region).  The intervals are not recomputed
exactly (the module's draws are its own); a coarse bootstrap of the R0 intervals with other draws is compared with a tolerance of one point.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
KC = ROOT / "results/fullplates/kcal"
DOC = ROOT / "docs/FULL_PLATES_KCAL.md"
ARMS = ["R0", "CV", "C2", "C1", "T2_C1", "T2_C2"]
S2 = ["crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips"]
CELLS = [("fit", "val"), ("fit", "main"), ("fit", "v3b_nom"), ("all", "main"), ("all", "v3b_nom")]
READOUT = {"fit": "readout5.json", "all": "readout5_all.json"}
TOL = 1e-9


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(KC / name, dtype={"scene": str}, low_memory=False)


def rjson(name: str) -> dict:
    return json.loads((KC / name).read_text())


def loaded(step: str, root: str):
    """The kept items, scored items and plates of a root at an order step (step 2 adds the files of the plates that hold an item of a HOLD family)."""
    kept, scored, plates = read("kept_fit.csv.gz"), read("scored_fit.csv.gz"), read("plates_fit.csv")
    if step == "all":
        kept = pd.concat([kept, read("kept_holdplates.csv.gz")], ignore_index=True)
        scored = pd.concat([scored, read("scored_holdplates.csv.gz")], ignore_index=True)
        plates = pd.concat([plates, read("plates_holdplates.csv")], ignore_index=True)
    sel = lambda d: d[d["root"] == root].reset_index(drop=True)          # noqa: E731
    return sel(kept), sel(scored), sel(plates)


def stripped(series: pd.Series) -> np.ndarray:
    return series.fillna("").astype(str).str.strip().to_numpy()


def prior_s2() -> dict:
    t = pd.read_csv(ROOT / "results/fullplates/thin/prior_table.csv").set_index("name")
    return {n: tuple(float(np.sqrt(t.loc[n, f"j1_{f}"] * t.loc[n, f"j2_{f}"])) for f in ("thk_typ", "height_mm", "dim_mm")) for n in S2}


def volumes(k: pd.DataFrame) -> dict:
    vs, vc, vp = (k[c].to_numpy(float) for c in ("v_stock", "v_carve", "v_plane"))
    vol = {"R0": vs, "CV": vc, "C2": vp, "C1": np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0)))}
    name = stripped(k["name"])
    area, h = k["footprint_cm2"].to_numpy(float), k["height_med_mm"].to_numpy(float)
    cap, ok = np.full(len(k), np.nan), np.zeros(len(k), bool)
    for n, (t, hh, ll) in prior_s2().items():
        m = name == n
        cap[m] = area[m] * t / 10.0
        ok[m] = (h[m] <= hh) & (area[m] <= ll ** 2 / 100.0)
    use = ok & np.isfinite(cap)
    for x in ("C1", "C2"):
        vol["T2_" + x] = np.where(use, np.minimum(vol[x], cap), vol[x])
    return vol


def name_medians(k: pd.DataFrame) -> dict:
    ok = k["kcal"].notna() & (k["v_stock"] > 0)
    return (k.loc[ok, "kcal"] / k.loc[ok, "v_stock"]).groupby(stripped(k.loc[ok, "name"])).median().to_dict()


def calories_k(k: pd.DataFrame, vx: np.ndarray, arm: str, med: dict) -> np.ndarray:
    kcal, vs, name = k["kcal"].to_numpy(float), k["v_stock"].to_numpy(float), stripped(k["name"])
    if arm == "R0":
        return np.where(np.isnan(kcal), 0.0, kcal)
    out = np.zeros(len(k))
    for i in range(len(k)):
        if np.isnan(kcal[i]) or not (np.isfinite(vx[i]) and vx[i] > 0):
            continue
        out[i] = kcal[i] * vx[i] / vs[i] if vs[i] > 0 else med.get(name[i], 0.0) * vx[i]
    return out


def calories_e(k: pd.DataFrame, vx: np.ndarray, kk: np.ndarray) -> np.ndarray:
    tk, vg = k["true_kcal"].to_numpy(float), k["V_g"].to_numpy(float)
    ok = np.isfinite(tk) & np.isfinite(vg) & (vg > 0) & np.isfinite(vx) & (vx > 0)
    out = np.zeros(len(k))
    out[ok] = tk[ok] / vg[ok] * vx[ok]
    return np.where(k["is_row"].to_numpy(int) == 1, out, kk)


def plate_errors(kept, scored, plates, kv) -> np.ndarray:
    """100 (P / T - 1) per kcal_pop plate: P = the arm's calories over every kept item of the plate, T = the true calories over every scored item of the plate."""
    pop = plates.loc[plates["kcal_pop"] == 1, "scene"].to_numpy()
    T = scored.groupby("scene")["true_kcal"].sum().reindex(pop).to_numpy()
    P = pd.Series(np.asarray(kv, float)).groupby(kept["scene"].to_numpy()).sum().reindex(pop).fillna(0.0).to_numpy()
    return 100.0 * (P / T - 1.0)


def item_errors(kept, scored, plates, kv) -> tuple:
    """(100 |k / true - 1| over the scored items of the kcal_pop plates, a missed item 100; 100 (k / true - 1) of the found items)."""
    pop = set(plates.loc[plates["kcal_pop"] == 1, "scene"])
    sc = scored[scored["scene"].isin(pop)]
    where = {(s, int(i)): j for j, (s, i) in enumerate(zip(kept["scene"], kept["item"]))}
    k = np.array([kv[where[(s, int(r))]] if f == 1 else 0.0 for s, r, f in zip(sc["scene"], sc["row_item"], sc["found"])])
    t = sc["true_kcal"].to_numpy(float)
    found = sc["found"].to_numpy(int) == 1
    ok = t > 0
    return 100.0 * np.abs(k[ok] / t[ok] - 1.0), 100.0 * (k[found & ok] / t[found & ok] - 1.0)


def all_numbers(step: str, root: str) -> dict:
    kept, scored, plates = loaded(step, root)
    vol, med = volumes(kept), name_medians(kept)
    out = {}
    for path in ("K", "E"):
        for arm in ARMS:
            kk = calories_k(kept, vol[arm], arm, med)
            kv = kk if path == "K" else calories_e(kept, vol[arm], kk)
            e = plate_errors(kept, scored, plates, kv)
            ia, isg = item_errors(kept, scored, plates, kv)
            out[(path, arm)] = {"plate": e, "item_ape": ia, "item_signed_found": isg}
    return out


def close(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


@pytest.fixture(scope="module")
def numbers():
    return {(s, r): all_numbers(s, r) for s, r in CELLS}


@pytest.mark.parametrize("step,root", CELLS)
def test_the_headline_numbers_of_every_cell_path_and_arm_are_recomputed_independently(numbers, step, root):
    rec = rjson(READOUT[step])["cells"][root]
    mine = numbers[(step, root)]
    for path in ("K", "E"):
        for arm in ARMS:
            e = mine[(path, arm)]["plate"]
            ape = np.abs(e)
            p = rec["paths"][path]["plate"][arm]
            assert p["n_plates"] == len(e)
            assert close(float(np.median(ape)), p["median_ape"]), (path, arm, "median per-plate error")
            assert close(float(np.median(e)), p["signed_median"]), (path, arm, "signed median")
            assert close(float(np.mean(ape)), p["mean_ape"]), (path, arm, "mean")
            assert close(100.0 * float(np.mean(ape <= 20.0 + TOL)), p["share_within"]), (path, arm, "share within 20 %")
            it = rec["paths"][path]["item"][arm]
            assert it["n_items"] == len(mine[(path, arm)]["item_ape"])
            assert close(float(np.median(mine[(path, arm)]["item_ape"])), it["median_ape"]), (path, arm, "median per-item error")
            assert close(float(np.median(mine[(path, arm)]["item_signed_found"])), it["signed_median_found"]), (path, arm, "signed median of the found items")


@pytest.mark.parametrize("step,root", CELLS)
def test_r0_on_path_k_is_the_published_per_plate_error(numbers, step, root):
    """The arm R0 is the chain's own calories: its per-plate error equals the published tot_k_ape of the plate (rtol 1e-6, the gate's second point) and, for the first sealed set at order step 2, the median
    over the kcal_pop plates is the published 23.3 to the printed precision."""
    kept, scored, plates = loaded(step, root)
    pop = plates[plates["kcal_pop"] == 1]
    e = np.abs(numbers[(step, root)][("K", "R0")]["plate"])
    pub = pop["tot_k_ape"].to_numpy(float)
    assert np.all(np.abs(e - pub) <= 1e-6 * np.maximum(1.0, np.abs(pub)))
    if (step, root) == ("all", "main"):
        assert round(float(np.median(e)), 1) == 23.3


def test_expectation_b_is_recomputed_from_the_kept_items_of_order_step_1():
    """kcal / v_stock is not constant per name (the verdict FAILED), kcal / mass_volume is: counted per root from the kept items of order step 1 alone."""
    exp = {e["id"]: e for e in rjson("expect5.json")["expectations"]}["b"]
    kept = read("kept_fit.csv.gz")
    for root in ("val", "main", "v3b_nom"):
        k = kept[(kept["root"] == root) & kept["kcal"].notna() & (kept["v_stock"] > 0)].copy()
        k["n"] = stripped(k["name"])
        k["per_vs"], k["per_mv"] = k["kcal"] / k["v_stock"], k["kcal"] / k["mass_volume_ml"]
        dev = {}
        for col in ("per_vs", "per_mv"):
            g = k.groupby("n")[col].agg(["size", "min", "max"])
            g = g[g["size"] >= 2]
            dev[col] = int(((g["max"] - g["min"]) / g["min"] > 1e-9).sum())
        assert dev["per_mv"] == 0
        assert dev["per_vs"] == exp["deviating_names"][root] > 0
    assert exp["held"] is False


def test_the_verdict_words_of_the_document_equal_the_judged_expectations():
    judged = {e["id"]: ("HELD" if e["held"] else "FAILED") for e in rjson("expect5.json")["expectations"]}
    words = dict(re.findall(r"^\* \(([a-f])\) (HELD|FAILED)\.", DOC.read_text(), re.M))
    assert sorted(words) == list("abcdef") and sorted(judged) == list("abcdef")
    assert words == judged
    assert judged == {"a": "HELD", "b": "FAILED", "c": "HELD", "d": "HELD", "e": "FAILED", "f": "HELD"}
    exp = {e["id"]: e for e in rjson("expect5.json")["expectations"]}
    # the two statements of 5.1 that go beyond the word: (e) fails on the point estimate with an interval that contains zero; (f) on the step-1 plates is outside its limit with the other sign
    d = rjson("readout5.json")["cells"]["val"]["paths"]["K"]["plate"]["C1"]["diff_R0"]
    assert d["diff"] > 2.0 and d["lo"] < 0.0 < d["hi"]
    assert exp["f"]["step1"]["within_2"] is False and exp["f"]["step1"]["diff_t2c1_minus_r0"] < 0.0 < exp["f"]["diff_t2c1_minus_r0"]


def test_the_two_readings_of_section_5_2_hold():
    for step in ("fit", "all"):
        cells = rjson(READOUT[step])["cells"]
        for root, c in cells.items():
            for arm in ("C1", "T2_C1"):
                d = c["paths"]["K"]["plate"][arm]["diff_R0"]
                assert d["lo"] <= 0.0 <= d["hi"], (step, root, arm)
    for root, c in rjson("readout5_all.json")["cells"].items():
        for arm in ("C2", "C1", "T2_C1", "T2_C2"):
            d = c["paths"]["E"]["plate"][arm]["diff_R0"]
            assert d["hi"] < 0.0, (root, arm)


def _table_rows(text: str) -> list:
    m = re.search(r"<!-- convblock: kcal5_conv -->\n(.*?)<!-- end-convblock: kcal5_conv -->\n", text, re.S)
    assert m, "the document has no convblock region"
    rows = [r for r in m.group(1).split("\n") if r.startswith("|")][2:]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows]


def conv_numbers(step: str, root: str) -> dict:
    kept, _, _ = loaded(step, root)
    k = kept[kept["kcal"].notna() & (kept["v_stock"] > 0)]
    phi = pd.Series((k["mass_volume_ml"] / k["v_stock"]).to_numpy(), index=k["gate_path"].to_numpy())
    out = {"n": len(k), "n_priced": int(kept["kcal"].notna().sum())}
    for p in ("carve", "plane"):
        x = phi[phi.index == p]
        q = x.quantile([0.1, 0.9])
        out[p] = {"n": len(x), "share": len(x) / len(k), "median": float(x.median()), "p10": float(q.iloc[0]), "p90": float(q.iloc[1])}
    return out


def test_the_conversion_factor_table_is_recomputed_independently_in_record_and_document():
    rec = rjson("convfactor5.json")
    assert [(r["step"], r["root"]) for r in rec["rows"]] == CELLS
    doc_rows = _table_rows(DOC.read_text())
    assert len(doc_rows) == len(CELLS)
    num = r"(\d+) \((\d+\.\d) %\)"
    fac = r"(\d+\.\d{3}) \[(\d+\.\d{3}), (\d+\.\d{3})\]"
    for (step, root), r, cells in zip(CELLS, rec["rows"], doc_rows):
        mine = conv_numbers(step, root)
        assert r["n_with_factor"] == mine["n"] and r["n_priced"] == mine["n_priced"] and r["n_priced_without_factor"] == mine["n_priced"] - mine["n"]
        assert int(cells[2]) == mine["n"] and int(cells[3]) == mine["n_priced"] - mine["n"]
        for p, c_n, c_f in (("carve", cells[4], cells[5]), ("plane", cells[6], cells[7])):
            for key in ("n", "share", "median", "p10", "p90"):
                assert close(float(r["paths"][p][key]), mine[p][key], 1e-12), (step, root, p, key)
            n, share = re.fullmatch(num, c_n).groups()
            assert int(n) == mine[p]["n"] and abs(float(share) - 100.0 * mine[p]["share"]) <= 0.05 + 1e-9
            med, p10, p90 = (float(x) for x in re.fullmatch(fac, c_f).groups())
            assert abs(med - mine[p]["median"]) <= 0.0005 + 1e-9 and abs(p10 - mine[p]["p10"]) <= 0.0005 + 1e-9 and abs(p90 - mine[p]["p90"]) <= 0.0005 + 1e-9
        assert mine["carve"]["n"] + mine["plane"]["n"] == mine["n"]


def boot(x: np.ndarray, B: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    med = np.median(x[rng.integers(0, len(x), size=(B, len(x)))], axis=1)
    return np.percentile(med, [2.5, 97.5])


@pytest.mark.parametrize("step,root", CELLS)
def test_a_coarse_bootstrap_with_other_draws_agrees_with_the_intervals_of_the_median_error(numbers, step, root):
    """Not the module's draws: other seed, B = 4 000, plates resampled with replacement.  The median of a few dozen plates is a step function, so two sets of draws land on the same or the neighbouring plate
    values (the largest difference found with three other seeds was 0.42 points); the tolerance is 1 point.  It catches a wrong cluster unit or a wrong percentile, not a small difference."""
    rec = rjson(READOUT[step])["cells"][root]
    for path in ("K", "E"):
        x = np.abs(numbers[(step, root)][(path, "R0")]["plate"])
        lo, hi = boot(x, 4000, 7)
        p = rec["paths"][path]["plate"]["R0"]
        assert abs(lo - p["lo"]) <= 1.0 and abs(hi - p["hi"]) <= 1.0, (path, lo, hi, p["lo"], p["hi"])


def test_no_special_case_touches_a_kcal_pop_plate_and_the_gate_covered_the_plates_of_step_2():
    """Section 4.3 and 7.2 of the document: the median rule and the zero-volume rule act on no item of a kcal_pop plate (the counts of the kcal_pop columns are zero in both steps, both paths, every arm), and
    the identity gate's second point counted every plate with a published calorie error, the plates of order step 2 included."""
    for step in ("fit", "all"):
        for root, c in rjson(READOUT[step])["cells"].items():
            for path in ("K", "E"):
                for arm, cnt in c["paths"][path]["special_cases_pop"].items():
                    assert cnt["median_rule"] == 0 and cnt["median_rule_no_name"] == 0 and cnt["vx_not_positive"] == 0, (step, root, path, arm)
    ident = rjson("identity5.json")["roots"]
    for root in ("val", "main", "v3b_nom"):
        _, _, plates = loaded("all" if root != "val" else "fit", root)
        assert ident[root]["points"]["point2"]["n_plates"] == int(plates["tot_k_ape"].notna().sum())
    n_fit_main = len(loaded("fit", "main")[2])
    assert ident["main"]["points"]["point2"]["n_plates"] > n_fit_main


def test_the_calorie_population_is_the_preregistered_one_and_the_flagged_plates_are_the_larger_part_of_the_sealed_set():
    """Section 7.2 of the document: kcal_pop = kcal_ok and no mass_suspect item on every plate of the three roots; on the first sealed set the flagged plates are more than half of the plates."""
    pl = pd.concat([read("plates_fit.csv"), read("plates_holdplates.csv")], ignore_index=True)
    assert ((pl["kcal_ok"] == 1) & (pl["any_mass_suspect"] == 0)).astype(int).equals(pl["kcal_pop"].astype(int))
    for root in ("main", "v3b_nom"):
        p = pl[pl["root"] == root]
        assert p["any_mass_suspect"].sum() > len(p) / 2
