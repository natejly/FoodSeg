"""Generator of the generated blocks of docs/S18_REHEARSAL.md (sections 1, 2 and 4 and the list of open choices).

    python3 -m eval.c2_s18_report --doc docs/S18_REHEARSAL.md

Reads results/s18/dev_<step>/builder.json and plates.csv, results/s18/<step>/<root>/gates.json and readout_*.csv (written by `c2_s18`), results/fullplates/kcal/readout5*.json (stage 5, for the
path-E column and the cross-check of the chain's own calories and of path K) and replaces the text between `<!-- block: NAME -->` and `<!-- end: NAME -->` in the document.  Nothing is computed here
except formatting and two comparisons (the script's own and path-K plate medians against stage 5's committed medians); every number is a number of those files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
RES = REPO / "results/s18"
STAGE5 = REPO / "results/fullplates/kcal"
COMBOS = (("fit", "val"), ("fit", "main"), ("fit", "v3b_nom"), ("all", "main"), ("all", "v3b_nom"))
LINES = ("v2", "loo")
VOLUMES = ("R0", "T2C1")
SUBSETS = ("all", "cell:carve|row", "cell:carve|shipped rule", "cell:plane|row", "cell:plane|shipped rule", "cell:not priced", "stratum:test_in_v2_33", "stratum:test_heldout_102", "stratum:dev_210",
           "cpg:agree")
BUCKETS = ("row of the true category", "row of another category", "shipped rule", "not priced")
STEP_TITLE = {"fit": "step 1, the plates outside the held-out families", "all": "step 2, all plates of the first sealed set (the held-out families enter; one more use of these rows)"}
ROOT_TITLE = {"val": "validation plates", "main": "first sealed set, iPhone model", "v3b_nom": "first sealed set, second sensor model"}
CAUTION = {"val": "Caution: on the validation plates the `v2` line is in-sample at object level (its rows were built from objects that include the development objects); `loo` is the line to read here.",
           "main": "Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).",
           "v3b_nom": "Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33)."}


def f1(x, sign: bool = False) -> str:
    if x is None or not np.isfinite(float(x)):
        return "-"
    return f"{float(x):+.1f}" if sign else f"{float(x):.1f}"


def pcell(r, sign: bool = False) -> str:
    return "-" if r is None else f"{f1(r['point'], sign)} [{f1(r['lo'], sign)}, {f1(r['hi'], sign)}]"


def pdiff(r) -> str:
    if r is None:
        return "-"
    p = r["p"]
    return f"{f1(r['point'], True)} [{f1(r['lo'], True)}, {f1(r['hi'], True)}]" + ("" if p is None or not np.isfinite(float(p)) else f", p = {float(p):.3f}")


def md(header, rows) -> str:
    esc = lambda c: str(c).replace("|", "\\|")
    out = ["| " + " | ".join(esc(h) for h in header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def load_json(path):
    return json.loads(Path(path).read_text())


def index_readout(df: pd.DataFrame) -> dict:
    ncol = next(c for c in ("n_items", "n_plates", "n") if c in df.columns)
    return {(r["line"], r["volume"], r["subset"], r["quantity"], r["what"]): {"n": r[ncol], "scenes": r.get("n_scenes"), "point": r["point"], "lo": r["lo"], "hi": r["hi"], "p": r.get("p")}
            for r in df.to_dict("records")}


def readout_table(idx: dict, quantity: str, with_k: bool, nlab: str = "n", slab: str = "scenes") -> str:
    rows = []
    for line in LINES:
        for vol in VOLUMES:
            for sub in SUBSETS:
                g = lambda w: idx.get((line, vol, sub, quantity, w))
                L = g("line")
                if L is None:
                    continue
                rows.append([line, vol, sub, int(L["n"]), "-" if L["scenes"] is None else int(L["scenes"]), pcell(L), pcell(g("own")), pcell(g("K")) if with_k else "-", pdiff(g("diff_own")),
                             pdiff(g("diff_K")) if with_k else "-"])
    return md(["line", "volume", "subset", nlab, slab, "line: median error %", "chain's own", "path K", "line minus own", "line minus path K"], rows)


def block_builder() -> str:
    rows = []
    for step, root in COMBOS:
        rec = load_json(RES / f"dev_{step}/builder.json")["roots"][root]
        pl = pd.read_csv(RES / f"dev_{step}/{root}/plates.csv")
        s5 = rec["stage5"]
        mx = max(v for k, v in s5.items() if k.startswith("max_rel"))
        meta = rec.get("meta")
        rows.append([step, root, rec["n_kept"], rec["n_found"], rec["n_joined"], rec["n_asset_empty"], len(pl), int(pl["kcal_pop"].sum()), rec["n_mass_suspect_found"],
                     f"{rec.get('n_chain_item_index_agrees', '-')} / {rec.get('n_final_name_agrees', '-')}", "not applicable" if meta is None else f"{meta['n_agree']} of {meta['n_checked']}", f"{mx:.2g}",
                     rec["max_rel_true_kcal"]])
    return md(["step", "root", "kept items", "found items", "joined to a truth row", "empty object id", "plates", "calorie population", "found items with mass_suspect", "collect row agrees: chain item / name",
               "object id = mesh of META.json", "largest relative difference to stage 5", "largest relative difference of true calories"], rows)


def block_gates() -> str:
    rows, rows2 = [], []
    for step, root in COMBOS:
        g = load_json(RES / step / root / "gates.json")
        ij, kc, w = g["id_join"], g["kind_counts"], g["wiring"]
        rows.append([step, root, ij["n_found"], ij["n_found"] - ij["n_empty"] - ij["n_unknown"], ij["n_distinct_ids"], g["self_test"]["last_line"], kc["n_carve_found"], kc["n_kind_differs"], kc["n_ratio_mismatch"],
                     f"{w['v2']['as_written']['n_population']} items, {w['v2']['as_written']['n_fail']} fail, max {w['v2']['as_written']['max_rel_diff']:.3g}",
                     f"{w['loo']['as_written']['n_population']} items, {w['loo']['as_written']['n_fail']} fail, max {w['loo']['as_written']['max_rel_diff']:.3g}",
                     f"R0 {g['loo_suffix']['n_priced']} priced, {g['loo_suffix']['n_fail']} fail; T2(C1) {g['loo_suffix_t2c1']['n_priced']} priced, {g['loo_suffix_t2c1']['n_fail']} fail", "passed" if g["passed"] else "FAILED",
                     g["module_sha256"][:12]])
        for line in LINES:
            ex = w[line]["excluded_by_kind"]
            rows2.append([step, root, line, w[line]["as_written"]["n_population"], w[line]["kind_consistent"]["n_population"], w[line]["kind_consistent"]["n_fail"], w[line]["kind_consistent"]["max_rel_diff"],
                          "; ".join(f"{e['name']} ({e['row_id']}: stored kind {e['stored_kind']}, kind of the name {e['name_kind']}, mass volume / v_stock {e['mass_volume_ml'] / e['v_stock']:.3f})" for e in ex) or "none"])
    t1 = md(["step", "root", "found items", "ids joined", "distinct ids", "self-test", "carve-path found items", "(i) stored kind differs from kind of the name", "(ii) factor 1.28 against the name's kind",
             "wiring identity `v2` as written", "wiring identity `loo` as written", "`loo` rule suffix", "gates", "script sha256 bound (first 12)"], rows)
    t2 = md(["step", "root", "line", "population as written", "population of the second evaluation", "fail", "largest relative difference", "items excluded by the kind condition"], rows2)
    return t1 + "\n\nThe second evaluation of the wiring identity (the further condition: the kind behind the stored mass volume is the kind of the name), recorded next to the one that stops the run:\n\n" + t2


def block_choices() -> str:
    g = load_json(RES / "fit" / "main" / "gates.json")
    oc = g["open_choices"]
    items = oc.items() if isinstance(oc, dict) else [(c[0], c[1]) for c in oc]
    return "\n".join(f"{n}. {t}" for n, t in items)


def block_readouts(step: str, root: str) -> str:
    d = RES / step / root
    cnt, unp, cpg = (pd.read_csv(d / f"readout_{k}.csv") for k in ("counts", "unpriced", "cpg"))
    tally = pd.read_csv(d / "readout_tally.csv")
    items = index_readout(pd.read_csv(d / "readout_items.csv"))
    plates = index_readout(pd.read_csv(d / "readout_plates.csv"))
    out = [f"{CAUTION[root]}\n"]
    out.append("**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):\n\n" + md(list(unp.columns), unp.values.tolist()) + "\n")
    out.append("**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):\n\n"
               + md(list(cnt.columns), cnt.values.tolist()) + "\n")
    out.append("**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):\n\n"
               + readout_table(items, "mass", False) + "\n")
    out.append("**Calories per item, median absolute error in percent** (`readout_items.csv`):\n\n" + readout_table(items, "kcal", True) + "\n")
    out.append("**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):\n\n"
               + readout_table(plates, "plate_kcal", True, "found items", "plates") + "\n")
    out.append("**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):\n\n" + md(list(cpg.columns), cpg.values.tolist()) + "\n")
    piv = tally.pivot_table(index=["line", "volume", "stratum"], columns="bucket", values="n", aggfunc="sum").reset_index()
    piv = piv[["line", "volume", "stratum"] + [b for b in BUCKETS if b in piv.columns]]
    out.append("**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):\n\n" + md(list(piv.columns), piv.values.tolist()) + "\n")
    return "\n".join(out)


def stage5(step: str):
    return load_json(STAGE5 / ("readout5.json" if step == "fit" else "readout5_all.json"))["cells"]


def block_table(step: str, root: str) -> tuple[str, dict]:
    idx = index_readout(pd.read_csv(RES / step / root / "readout_plates.csv"))
    s5 = stage5(step)[root]["paths"]
    g = lambda line, vol, w: idx.get((line, vol, "all", "plate_kcal", w))
    own, k = g("v2", "R0", "own"), g("v2", "T2C1", "K")
    e = s5["E"]["plate"]["T2_C1"]
    rows = [["(a) the chain's own calories", pcell(own), int(own["scenes"])],
            ["(b) path K with T2(C1)", pcell(k), int(k["scenes"])],
            ["(c) `v2` line on R0's volume", pcell(g("v2", "R0", "line")), int(g("v2", "R0", "line")["scenes"])],
            ["(d) `v2` line on T2(C1)'s volume", pcell(g("v2", "T2C1", "line")), int(g("v2", "T2C1", "line")["scenes"])],
            ["(e) `loo` line on T2(C1)'s volume", pcell(g("loo", "T2C1", "line")), int(g("loo", "T2C1", "line")["scenes"])],
            ["(f) path E (exact calories per mL), quoted from stage 5", f"{f1(e['median_ape'])} [{f1(e['lo'])}, {f1(e['hi'])}]", int(e["n_plates"])],
            ["(extra) `loo` line on R0's volume", pcell(g("loo", "R0", "line")), int(g("loo", "R0", "line")["scenes"])]]
    chk = {"own_vs_stage5_R0": float(own["point"]) - float(s5["K"]["plate"]["R0"]["median_ape"]), "K_vs_stage5_T2C1": float(k["point"]) - float(s5["K"]["plate"]["T2_C1"]["median_ape"]),
           "own_vs_K_other_line": float(own["point"]) - float(g("loo", "R0", "own")["point"]), "K_vs_K_other_line": float(k["point"]) - float(g("loo", "T2C1", "K")["point"])}
    pd_ = [(l, v, w, g(l, v, w)) for l in LINES for v, w in (("R0", "diff_own"), ("T2C1", "diff_K"))]
    n_ex = sum(1 for *_, d in pd_ if d["lo"] > 0 or d["hi"] < 0)
    paired = "Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), " + "; ".join(f"{l} {v}: {pdiff(d)}" for l, v, w, d in pd_) + f". Intervals that exclude 0: {n_ex} of {len(pd_)}."
    txt = (f"{CAUTION[root]}\n\n" + md(["calories per plate", "median absolute error % [95 % interval]", "plates"], rows) + "\n\n" + paired + "\n\n"
           f"Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by {chk['own_vs_stage5_R0']:+.2e} points and path K with T2(C1) by {chk['K_vs_stage5_T2C1']:+.2e} points "
           f"(the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values ({chk['own_vs_K_other_line']:+.1e} and {chk['K_vs_K_other_line']:+.1e}).")
    return txt, chk


# ---------------------------------------------------------------------------------------------------------------------------- the parallel session's expectations (section 3)
EXPECT_SHA256 = "02288268d08aa1ae8254f545b8b089df48d1262269c3eb047972202cd0f3356d"


def readouts_of(step: str, root: str) -> dict:
    d = RES / step / root
    return {"items": index_readout(pd.read_csv(d / "readout_items.csv")), "plates": index_readout(pd.read_csv(d / "readout_plates.csv")), "tally": pd.read_csv(d / "readout_tally.csv"),
            "unp": pd.read_csv(d / "readout_unpriced.csv"), "gates": load_json(d / "gates.json"), "step": step, "root": root}


def shares(tally: pd.DataFrame, line: str, vol: str, stratum: str = "all"):
    t = tally[(tally["line"] == line) & (tally["volume"] == vol) & (tally["stratum"] == stratum)].set_index("bucket")["n"]
    a, b, c = (int(t.get(k, 0)) for k in BUCKETS[:3])
    n = a + b + c
    return (100 * a / n, 100 * b / n, 100 * c / n, n) if n else (np.nan, np.nan, np.nan, 0)


def cell_frame(step: str, root: str, line: str) -> pd.DataFrame:
    from eval import c2_s18 as S
    found = S.found_rows(S.read_items(RES / f"dev_{step}/{root}/items.csv")).reset_index(drop=True)
    raw = S.read_priced(RES / step / root / f"priced_{line}_R0.csv", list(found["row_id"]))
    pf = S.priced_frame(raw)
    f = found.copy()
    f["line_mass"] = pd.to_numeric(raw["mass_g"], errors="coerce").to_numpy()
    f["status"] = pf["status"].to_numpy()
    f["cell"] = f["gate_path"].astype(str) + "|" + np.where(f["status"] == "row", "row", np.where(f["status"] == "shipped rule", "shipped rule", "not priced"))
    return f


def ratio_stats(step: str, root: str, line: str) -> dict:
    f = cell_frame(step, root, line)
    ok = np.isfinite(f["mass_g"]) & (f["mass_g"] > 0) & np.isfinite(f["line_mass"])
    pop = np.isfinite(f["true_mass_g"]) & (f["true_mass_g"] > 0) & np.isfinite(f["true_kcal"]) & (f["true_kcal"] > 0) & (f["mass_suspect"] == 0)
    ape = lambda x, t: 100 * np.abs(np.asarray(x, float) / np.asarray(t, float) - 1)
    out = {}
    for cell in ("carve|shipped rule", "plane|shipped rule", "carve|row", "plane|row"):
        for grp, gm in (("single", f["kind"] == "single"), ("bulk", f["kind"] != "single")):
            m = (f["cell"] == cell) & gm
            r, e = f.loc[m & ok], f.loc[m & ok & pop]
            out[(cell, grp)] = {"n": int(len(r)), "ratio": float(np.median(r["line_mass"] / r["mass_g"])) if len(r) else np.nan, "n_err": int(len(e)),
                                "err_diff": float(np.median(ape(e["line_mass"], e["true_mass_g"])) - np.median(ape(e["mass_g"], e["true_mass_g"]))) if len(e) else np.nan}
    return out


def _in(x, lo, hi) -> bool:
    return bool(np.isfinite(x) and lo <= x <= hi)


def _get(c, which, line, vol, sub, q, w):
    return c[which].get((line, vol, sub, q, w))


def ev_E1(c):
    w, n = c["gates"]["wiring"], c["gates"]["kind_counts"]["n_kind_differs"]
    fails = sum(w[l]["as_written"]["n_fail"] for l in LINES)
    return fails == 0 and n == 0, f"{fails} items beyond 1e-6; stored kind differs from the kind of the name on {n}"


def ev_E2(c):
    ok, txt = True, []
    for r in c["unp"].to_dict("records"):
        frac = 100 * r["n_invalid_volume"] / r["n_found"]
        good = r["n_invalid_name"] == 0 and ((r["volume"] == "R0" and frac <= 2.0) or (r["volume"] == "T2C1" and r["n_invalid_volume"] == 0))
        ok &= good
        txt.append(f"{r['line']} {r['volume']}: invalid volume {r['n_invalid_volume']} ({frac:.2f} %), invalid name {r['n_invalid_name']}")
    return ok, "; ".join(txt)


def _share_rule(c, line, bounds):
    ok, txt = True, []
    for vol in VOLUMES:
        t, o, s, n = shares(c["tally"], line, vol)
        ok &= all(_in(x, *bounds[k]) for k, x in (("true", t), ("other", o), ("ship", s)) if k in bounds)
        txt.append(f"{line} {vol}: true {t:.1f} %, other {o:.1f} %, shipped {s:.1f} % of {n} priced")
    return ok, "; ".join(txt)


def ev_E3a(c):
    return _share_rule(c, "loo", {"true": (20, 30), "other": (20, 32), "ship": (43, 55)}) if c["root"] == "val" else None


def ev_E3b(c):
    return _share_rule(c, "loo", {"true": (12, 28), "ship": (45, 65)}) if c["root"] != "val" else None


def ev_E3c(c):
    if c["root"] == "val":
        ok, txt = True, []
        for vol in VOLUMES:
            v, l = shares(c["tally"], "v2", vol)[0], shares(c["tally"], "loo", vol)[0]
            ok &= v >= l - 5
            txt.append(f"{vol}: true-category share v2 {v:.1f} %, loo {l:.1f} %")
        return ok, "; ".join(txt)
    return _share_rule(c, "v2", {"true": (5, 15), "ship": (55, 75)})


def _diff_rule(c, which, q, vol, w, lo, hi, loo_negative=False):
    ok, txt = True, []
    for line in LINES:
        d = _get(c, which, line, vol, "all", q, w)
        good = _in(d["point"], lo, hi) and d["lo"] <= 0 <= d["hi"] and (not loo_negative or line != "loo" or d["point"] < 0)
        ok &= good
        txt.append(f"{line} {d['point']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}]")
    return ok, "; ".join(txt)


def ev_E4(c):
    return _diff_rule(c, "items", "mass", "R0", "diff_own", -2, 4)


def ev_E4a(c):
    ok, txt = True, []
    for line in LINES:
        d = _get(c, "items", line, "R0", "cell:carve|shipped rule", "mass", "diff_own")
        if d is None:
            continue
        ok &= abs(d["point"]) < 1e-6
        txt.append(f"{line} {d['point']:+.2g}")
    return ok, "; ".join(txt) or "no items in the cell"


def _ratio_rule(c, cell, grp, rlo, rhi, elo=None, ehi=None):
    ok, txt = True, []
    for line in LINES:
        st = c["ratio"][line][(cell, grp)]
        if st["n"] == 0:
            continue
        good = _in(st["ratio"], rlo, rhi) and (elo is None or st["n_err"] == 0 or _in(st["err_diff"], elo, ehi))
        ok &= good
        txt.append(f"{line} {cell} {grp}: n {st['n']}, ratio {st['ratio']:.3f}" + ("" if elo is None else (f", error change {st['err_diff']:+.1f} (n {st['n_err']})" if st["n_err"] else ", error change not available (no item with a usable truth)")))
    return (ok, "; ".join(txt)) if txt else (None, "no item in the cell")


def _all(*rs):
    rs = [r for r in rs if r[0] is not None]
    return (all(r[0] for r in rs) if rs else None), "; ".join(r[1] for r in rs)


def ev_E4b(c):
    return _all(_ratio_rule(c, "plane|shipped rule", "bulk", 0.78, 0.85, 0, 10), _ratio_rule(c, "plane|shipped rule", "single", 1.00, 1.08, -10, -5))


def ev_E4c(c):
    return _all(_ratio_rule(c, "carve|row", "bulk", 1.10, 1.30), _ratio_rule(c, "carve|row", "single", 0.95, 1.05), _ratio_rule(c, "plane|row", "single", 0.95, 1.05))


def ev_E5(c):
    return _diff_rule(c, "items", "mass", "T2C1", "diff_own", -5, 1, loo_negative=True)


def ev_E6a(c):
    return _diff_rule(c, "plates", "plate_kcal", "R0", "diff_own", -2, 4)


def ev_E6b(c):
    ok, txt = _diff_rule(c, "plates", "plate_kcal", "T2C1", "diff_K", -4, 1)
    if c["root"] == "main":
        lv = {line: _get(c, "plates", line, "T2C1", "all", "plate_kcal", "line")["point"] for line in LINES}
        ok &= all(_in(x, 19, 24.5) for x in lv.values())
        txt += "; level " + ", ".join(f"{k} {v:.1f}" for k, v in lv.items())
    return ok, txt


def ev_E7(c):
    ok, txt = True, []
    for which, q in (("plates", "plate_kcal"), ("items", "kcal")):
        a, b = _get(c, which, "loo", "T2C1", "all", q, "diff_K")["point"], _get(c, which, "loo", "R0", "all", q, "diff_own")["point"]
        ok &= a < b
        txt.append(f"{which}: loo under T2(C1) minus path K {a:+.1f}, under R0 minus own {b:+.1f}")
    return ok, "; ".join(txt)


def _six(c):
    return [("items", "mass", "own"), ("items", "kcal", None), ("plates", "plate_kcal", None)]


def ev_E8(c):
    ok, txt, cnt = True, [], 0
    for which, q, _ in _six(c):
        for vol in VOLUMES:
            w = "diff_own" if (q == "mass" or vol == "R0") else "diff_K"
            v, l = _get(c, which, "v2", vol, "all", q, "line"), _get(c, which, "loo", vol, "all", q, "line")
            dv, dl = _get(c, which, "v2", vol, "all", q, w), _get(c, which, "loo", vol, "all", q, w)
            if c["root"] == "val":
                good = abs(v["point"] - l["point"]) <= 2
                txt.append(f"{q} {vol}: |v2 - loo| {abs(v['point'] - l['point']):.1f}")
            else:
                good = abs(dv["point"]) < abs(dl["point"])
                txt.append(f"{q} {vol}: |v2 diff| {abs(dv['point']):.1f}, |loo diff| {abs(dl['point']):.1f}")
            ok &= good
            cnt += good
    return ok, f"{cnt} of 6 read-outs; " + "; ".join(txt)


def ev_E9(c):
    if c["root"] == "val":
        return None
    ok, txt = True, []
    for vol in VOLUMES:
        t = c["tally"][(c["tally"]["line"] == "v2") & (c["tally"]["volume"] == vol) & c["tally"]["bucket"].isin(BUCKETS[:2])]
        n33 = int(t[t["stratum"] == "test_in_v2_33"]["n"].sum())
        nall = int(t[t["stratum"] == "all"]["n"].sum())
        ok &= nall > 0 and n33 / nall > 0.5
        txt.append(f"{vol}: {n33} of {nall} row-priced items in the 33-object stratum")
    return ok, "; ".join(txt)


FUNCS = {"E1": ev_E1, "E2": ev_E2, "E3a": ev_E3a, "E3b": ev_E3b, "E3c": ev_E3c, "E4": ev_E4, "E4a": ev_E4a, "E4b": ev_E4b, "E4c": ev_E4c, "E5": ev_E5, "E6a": ev_E6a, "E6b": ev_E6b, "E7": ev_E7, "E8": ev_E8,
         "E9": ev_E9}


def parse_expectations(path: Path) -> dict:
    import hashlib
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != EXPECT_SHA256:
        raise SystemExit("the expectations file is not the one whose sha256 was recorded before the first run")
    out = {}
    for line in Path(path).read_text(encoding="utf-8").split("\n"):
        if re.match(r"^\| E\d", line):
            cells = [x.strip() for x in line.strip().strip("|").split("|")]
            out[cells[0]] = cells
    return out


def evaluate(path: Path) -> tuple[dict, str]:
    exp = parse_expectations(path)
    data = {}
    for step, root in COMBOS:
        c = readouts_of(step, root)
        c["ratio"] = {line: ratio_stats(step, root, line) for line in LINES}
        data[f"{step} {root}"] = c
    rows, verdicts = [], {}
    for sid, cells in exp.items():
        if sid == "E10":
            rows.append([sid, cells[1], cells[2], "no expectation; the numbers are in sections 2 and 4", "no expectation"])
            verdicts[sid] = "no expectation"
            continue
        res = [(k, *FUNCS[sid](c)) for k, c in data.items() if FUNCS[sid](c) is not None]
        res = [r for r in res if r[1] is not None]
        v = "not applicable" if not res else ("held" if all(r[1] for r in res) else "failed")
        verdicts[sid] = v
        rows.append([sid, cells[1], cells[2], "<br>".join(f"{k}: {'held' if ok else 'FAILED'}: {t}" for k, ok, t in res), f"**{v}** (held on {sum(1 for r in res if r[1])} of {len(res)} root-step combinations)" if res else "**not applicable**"])
    summary = "Held: " + ", ".join(k for k, v in verdicts.items() if v == "held") + ". Failed: " + ", ".join(k for k, v in verdicts.items() if v == "failed") + ". No expectation: E10."
    return verdicts, summary + "\n\n" + md(["id", "read-out", "expectation (quoted from the file)", "what came out, per root and step", "held or failed"], rows)


def all_blocks(expectations: Path | None = None) -> tuple[dict, dict]:
    blocks = {"builder": block_builder(), "gates": block_gates(), "choices": block_choices()}
    if expectations is not None:
        verdicts, blocks["expectations"] = evaluate(expectations)
        print("verdicts:", verdicts)
    checks = {}
    for step, root in COMBOS:
        blocks[f"ro_{step}_{root}"] = block_readouts(step, root)
        blocks[f"tab_{step}_{root}"], checks[f"{step}_{root}"] = block_table(step, root)
    return blocks, checks


def splice(text: str, name: str, body: str) -> str:
    pat = re.compile(rf"(<!--\s*block:\s*{re.escape(name)}\s*-->\n)(.*?)(\n<!--\s*end:\s*{re.escape(name)}\s*-->)", re.S)
    if len(pat.findall(text)) != 1:
        raise SystemExit(f"the document has {len(pat.findall(text))} blocks named {name!r}, expected 1")
    return pat.sub(lambda m: m.group(1) + body + m.group(3), text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", type=Path, required=True)
    ap.add_argument("--expectations", type=Path, default=None)
    ap.add_argument("--dry", action="store_true", help="print the expectation table and the cross-checks, write nothing")
    a = ap.parse_args(argv)
    blocks, checks = all_blocks(a.expectations)
    if a.dry:
        print(blocks.get("expectations", "")); [print(k, {c: f"{x:+.2e}" for c, x in v.items()}) for k, v in checks.items()]; print(blocks["tab_all_main"][:1500]); return 0
    text = a.doc.read_text(encoding="utf-8")
    for name, body in blocks.items():
        text = splice(text, name, body)
    a.doc.write_text(text, encoding="utf-8")
    print("blocks written:", len(blocks))
    for k, v in checks.items():
        print(k, {c: f"{x:+.2e}" for c, x in v.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
