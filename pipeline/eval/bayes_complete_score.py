"""bayesfuse C3 scoring (docs/BAYES_FUSION.md Amendments 5-6): stop rules (a) density, (b) density + direction bins, (c) belief completeness, thresholds fixed on EVEN-numbered DEV scenes, checked on ODD ones.

    python -m eval.bayes_complete_score select --chains DIR --out DIR [--chain U]
    python -m eval.bayes_complete_score report --chains DIR --sel SEL.json --t0 ROOT0 --tag0 bay --t2 ROOT2 --tag2 lr_T2 --out DIR

select: per rule family and grid combination, the stop frame of every scene (the first prefix at which EVERY item satisfies the rule) along the chosen sequence, the gap of every item at that stop
(U_empty_unobs(stop) - U_empty_unobs(full pool), % of V_gt), the criterion median gap <= 1.0 and p90 <= 3.0 on the even scenes, the combination with the fewest median frames.
report: the odd-scene check, blind-spot cases, floors, predictors at the stock 24 frames, accuracy of the belief expected volume at the stop set and the prior spread.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import bayes_complete as BC
from eval import bayes_stats as S

GAP_MED, GAP_P90 = 1.0, 3.0
THETAS = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)            # Amendment 7 (declared: 0.80 .. 0.98)
TAUS = (0.02, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25)      # Amendment 7 (declared: 0.005 .. 0.08)
FIRE_MIN = 0.8


def scene_num(s: str) -> int:
    return int(s.lstrip("s"))


def is_even(s: str) -> bool:
    return scene_num(s) % 2 == 0


def load_chains(d: Path) -> dict:
    return {f.name.replace(".chain.json", ""): json.loads(f.read_text()) for f in sorted(d.glob("*.chain.json"))}


def rule_list() -> list[dict]:
    out = []
    for N in BC.N_GRID:
        for th in THETAS:
            out.append({"family": "a", "N": N, "D": 1, "theta": th, "name": f"a:N{N}:th{th}"})
    for N in BC.N_GRID:
        for D in BC.D_GRID[1:]:
            for th in THETAS:
                out.append({"family": "b", "N": N, "D": D, "theta": th, "name": f"b:N{N}:D{D}:th{th}"})
    for tau in TAUS:
        out.append({"family": "c", "tau": tau, "name": f"c:tau{tau}"})
    return out


def item_ok(rule: dict, it: dict) -> bool:
    if rule["family"] == "c":
        return it["C"] < rule["tau"]
    return it["green"][f"{rule['N']}_{rule['D']}"] >= rule["theta"]


def stop_index(rule: dict, steps: list[dict]) -> int:
    """Index of the first step at which every item satisfies the rule (len(steps) - 1 when never)."""
    for i, st in enumerate(steps):
        if all(item_ok(rule, it) for it in st["items"].values()):
            return i
    return len(steps) - 1


def gaps_at(ch: dict, chain: str, idx: int, meta: dict) -> dict:
    steps = ch["chains"][chain]["steps"]
    full = steps[-1]["items"]
    cur = steps[idx]["items"]
    return {g: 100.0 * (cur[g]["U_empty_unobs_ml"] - full[g]["U_empty_unobs_ml"]) / meta[g]["gt_ml"] for g in cur}


def evaluate_rules(chains: dict, chain: str, scenes: list[str]) -> dict:
    res = {}
    for rule in rule_list():
        frames, gaps, fired = [], [], []
        for sc in scenes:
            ch = chains[sc]
            steps = ch["chains"][chain]["steps"]
            idx = stop_index(rule, steps)
            ok = all(item_ok(rule, it) for it in steps[idx]["items"].values())
            frames.append(steps[idx]["k"])
            fired.append(ok)
            gaps += list(gaps_at(ch, chain, idx, ch["items"]).values())
        gaps = np.array(gaps)
        res[rule["name"]] = {**rule, "frames_median": float(np.median(frames)), "frames_q": [float(np.percentile(frames, 25)), float(np.percentile(frames, 75))], "fired_share": float(np.mean(fired)),
                             "gap_median": float(np.median(gaps)), "gap_p90": float(np.percentile(gaps, 90)), "n_items": int(len(gaps)), "n_scenes": len(scenes)}
    return res


def select(chains: dict, chain: str) -> dict:
    even = [s for s in chains if is_even(s)]
    ev = evaluate_rules(chains, chain, even)
    sel = {}
    for fam in ("a", "b", "c"):
        cand = [r for r in ev.values() if r["family"] == fam]
        fires = [r for r in cand if r["fired_share"] >= FIRE_MIN]
        qual = [r for r in fires if r["gap_median"] <= GAP_MED and r["gap_p90"] <= GAP_P90]
        if qual:
            def keyf(r):
                return (r["frames_median"], r.get("N", 0), r.get("D", 0), -r.get("tau", 0), r.get("theta", 0))
            best = min(qual, key=keyf)
            best = {**best, "qualified": True}
        else:
            pool = fires or cand
            best = {**min(pool, key=lambda r: (r["gap_median"], r["gap_p90"])), "qualified": False}
        sel[fam] = best
    return {"chain": chain, "even_scenes": len(even), "selected": sel, "all_even": ev}


def md_rule(r: dict) -> str:
    if r["family"] == "c":
        return f"C < {100 * r['tau']:.1f} %"
    return f"count >= {r['N']}" + (f" and >= {r['D']} direction bins" if r["family"] == "b" else "") + f", >= {100 * r['theta']:.0f} % of surface blocks green"


def rows_of(root: Path, tag: str, rung: str) -> dict:
    out = {}
    for jf in sorted((root / tag / rung).glob("*/s*.json")):
        js = json.loads(jf.read_text())
        if "error" in js:
            continue
        for r in js["items"]:
            out[(jf.stem, int(r["id"]))] = r
    return out


def stop_frames(chains: dict, sel: dict, chain: str) -> dict:
    """{(family, scene): (idx, k, frame list)} at the selected rules."""
    out = {}
    for fam, rule in sel["selected"].items():
        for sc, ch in chains.items():
            steps = ch["chains"][chain]["steps"]
            idx = stop_index(rule, steps)
            order = ch["chains"][chain]["order"]
            out[(fam, sc)] = (idx, steps[idx]["k"], [int(x) for x in order[:steps[idx]["k"]]])
    return out


def write_stopsets(chains: dict, sel: dict, chain: str, out: Path, extra_chains=("G24",)) -> None:
    """Stop-set frame lists of the selected rules (selected on `chain`) along `chain` and the extra chains, one json per scene for eval.bayes_subset."""
    out.mkdir(parents=True, exist_ok=True)
    for sc in chains:
        subs = {}
        for ch_name in (chain,) + tuple(extra_chains):
            for fam in sel["selected"]:
                idx, k, frames = stop_frames_one(chains[sc], sel["selected"][fam], ch_name)
                subs[f"stop_{fam}_{ch_name}"] = sorted(frames)
        (out / f"{sc}.sel.json").write_text(json.dumps({"subsets": subs}))


def stop_frames_one(ch: dict, rule: dict, chain: str):
    steps = ch["chains"][chain]["steps"]
    idx = stop_index(rule, steps)
    order = ch["chains"][chain]["order"]
    return idx, steps[idx]["k"], [int(x) for x in order[:steps[idx]["k"]]]


def report(a) -> str:
    chains = load_chains(a.chains)
    sel = json.loads(a.sel.read_text())
    chain = sel["chain"]
    t0 = {r: rows_of(a.t0, a.tag0, r) for r in ("B", "P", "NP")}
    t2 = {r: rows_of(a.t2, a.tag2, r) for r in ("B", "P", "NP")}
    L = [f"# bayesfuse C3 report (generated by eval.bayes_complete_score; sequence {chain}; pool = T2, {len(chains)} scenes)", ""]
    res: dict = {}
    # ---- proxy validation
    L += ["## 1. Truth proxies vs the stock-run hidden + far (all DEV items, chain U)", "", "| frame set | stock rung | n | proxy | Spearman rho with stock hidden + far | median proxy / median stock (% of V_gt) |", "|---|---|---|---|---|---|"]
    for label, k, ref in (("T0 (24 stock frames)", 24, t0), ("T2 (32 frames)", None, t2)):
        for rung in ("B", "NP"):
            for prox in ("U_empty_unobs_ml", "U_surv_ml"):
                xs, ys, gts = [], [], []
                for sc, ch in chains.items():
                    steps = ch["chains"]["U"]["steps"]
                    st = steps[-1] if k is None else next(s for s in steps if s["k"] == k)
                    for g, it in st["items"].items():
                        r = ref[rung].get((sc, int(g)))
                        if r:
                            xs.append(it[prox]); ys.append(r["hidden"] + r["far"]); gts.append(r["gt_ml"])
                if len(xs) > 10:
                    rho = S.spearman(xs, ys)
                    res[f"proxy|{label}|{rung}|{prox}"] = {"rho": rho, "n": len(xs), "med_x": float(np.median(100 * np.array(xs) / np.array(gts))), "med_y": float(np.median(100 * np.array(ys) / np.array(gts)))}
                    L.append(f"| {label} | {rung} | {len(xs)} | {prox.replace('_ml', '')} | {rho:.2f} | {np.median(100 * np.array(xs) / np.array(gts)):.1f} / {np.median(100 * np.array(ys) / np.array(gts)):.1f} |")
    # ---- selected rules, check on odd scenes
    odd = [s for s in chains if not is_even(s)]
    even = [s for s in chains if is_even(s)]
    L += ["", f"## 2. Selected rules (fixed on the {len(even)} even scenes, sequence {chain}); check on the {len(odd)} odd scenes", "", "| family | rule | scenes | median frames [IQR] | fired share | gap median / p90 (% V_gt) | blind-spot items (gap > 1 %) |", "|---|---|---|---|---|---|---|"]
    blind = {}
    for fam, rule in sel["selected"].items():
        for part, scn in (("even (selection)", even), ("odd (check)", odd)):
            ev = evaluate_rules(chains, chain, scn)[rule["name"]]
            bs = []
            for sc in scn:
                ch = chains[sc]
                idx = stop_index(rule, ch["chains"][chain]["steps"])
                gp = gaps_at(ch, chain, idx, ch["items"])
                bs += [(sc, g, ch["items"][g].get("name"), ch["items"][g].get("kind"), round(v, 1)) for g, v in gp.items() if v > 1.0]
            blind[(fam, part)] = bs
            res[f"rule|{fam}|{part}"] = {**ev, "n_blind": len(bs)}
            L.append(f"| {fam} | {md_rule(rule)} ({'qualified' if rule['qualified'] else 'NO rule qualified'}) | {part} {len(scn)} | {ev['frames_median']:.0f} [{ev['frames_q'][0]:.0f}, {ev['frames_q'][1]:.0f}] | {ev['fired_share']:.2f} | {ev['gap_median']:.2f} / {ev['gap_p90']:.2f} | {len(bs)} of {ev['n_items']} |")
    L += ["", "Blind-spot items on the odd scenes (the rule fired but the true unseen-empty volume is still > 1 % of V_gt above its full-pool floor), scene / item id / name / dish / gap %:", ""]
    for fam in sel["selected"]:
        bs = blind[(fam, "odd (check)")]
        L.append(f"* rule {fam}: {len(bs)} items: " + "; ".join(f"{b[0]}/{b[1]} {b[2]} ({b[3]}) {b[4]}" for b in bs[:25]) + (" ..." if len(bs) > 25 else ""))
    # ---- the same rules on the other sequences
    L += ["", "## 3. The selected rules along the other sequences (all scenes, information only)", "", "| sequence | family | median frames [IQR] | fired share | gap median / p90 (% V_gt) |", "|---|---|---|---|---|"]
    for ch_name in ("U", "G", "G24"):
        for fam, rule in sel["selected"].items():
            ev = evaluate_rules(chains, ch_name, list(chains))[rule["name"]]
            res[f"seq|{ch_name}|{fam}"] = ev
            L.append(f"| {ch_name} | {fam} | {ev['frames_median']:.0f} [{ev['frames_q'][0]:.0f}, {ev['frames_q'][1]:.0f}] | {ev['fired_share']:.2f} | {ev['gap_median']:.2f} / {ev['gap_p90']:.2f} |")
    # ---- floor at the full pool
    L += ["", "## 4. The floor: what the full pool (32 frames) still leaves (all scenes)", "", "| stratum | items | R_floor / V_E (belief, median %) | R_reach / V_E (median %) | true unseen-empty U_empty_unobs / V_gt (median %) | p90 % | items with floor > 5 % |", "|---|---|---|---|---|---|---|"]
    rowsf = []
    for sc, ch in chains.items():
        st = ch["chains"]["U"]["steps"][-1]
        for g, it in st["items"].items():
            m = ch["items"][g]
            rowsf.append({"scene": sc, "gid": g, "kind": m["kind"], "food_kind": m.get("food_kind"), "name": m.get("name"), "floor_b": 100 * it["R_floor_ml"] / max(it["v_exp_fit"], 1e-9), "reach_b": 100 * it["R_reach_ml"] / max(it["v_exp_fit"], 1e-9),
                          "floor_t": 100 * it["U_empty_unobs_ml"] / m["gt_ml"], "convexity": m.get("convexity")})
    for name, f in (("all", lambda r: True), ("plate", lambda r: r["kind"] == "plate"), ("bowl", lambda r: r["kind"] == "bowl")):
        rr = [r for r in rowsf if f(r)]
        if rr:
            L.append(f"| {name} | {len(rr)} | {np.median([r['floor_b'] for r in rr]):.1f} | {np.median([r['reach_b'] for r in rr]):.1f} | {np.median([r['floor_t'] for r in rr]):.1f} | {np.percentile([r['floor_t'] for r in rr], 90):.1f} | {sum(1 for r in rr if r['floor_t'] > 5)} |")
    fk = {}
    for r in rowsf:
        fk.setdefault(r["food_kind"], []).append(r)
    for k_, rr in sorted(fk.items(), key=lambda kv: str(kv[0])):
        if len(rr) >= 4:
            L.append(f"| food kind {k_} | {len(rr)} | {np.median([r['floor_b'] for r in rr]):.1f} | {np.median([r['reach_b'] for r in rr]):.1f} | {np.median([r['floor_t'] for r in rr]):.1f} | {np.percentile([r['floor_t'] for r in rr], 90):.1f} | {sum(1 for r in rr if r['floor_t'] > 5)} |")
    big = sorted([r for r in rowsf if r["floor_t"] > 5], key=lambda r: -r["floor_t"])
    L += ["", "Items whose true floor exceeds 5 % of V_gt: " + "; ".join(f"{r['scene']}/{r['gid']} {r['name']} ({r['kind']}) {r['floor_t']:.0f} %" for r in big[:30]) + (" ..." if len(big) > 30 else "")]
    res["floor"] = {"n_items": len(rowsf), "n_over5": len(big)}
    # ---- belief accuracy at the stop set, prior spread
    L += ["", "## 5. Belief expected volume at the stop set vs 24 stock frames vs full pool (odd scenes, chain U; APE / signed, medians; scene-clustered CI)", "", "| frame set | prior | n | APE | signed | prior spread (max - min of V_E over fit / half / frac, % V_gt, median) |", "|---|---|---|---|---|---|"]
    for fam, rule in sel["selected"].items():
        sets = {"24 stock frames": lambda ch: next(s for s in ch["chains"]["U"]["steps"] if s["k"] == 24), "stop: " + md_rule(rule): lambda ch, rule=rule: ch["chains"]["U"]["steps"][stop_index(rule, ch["chains"]["U"]["steps"])],
                "full pool (32)": lambda ch: ch["chains"]["U"]["steps"][-1]}
        for lab, fn in sets.items():
            for pr in ("fit", "half", "frac"):
                est, gt, scs = [], [], []
                spread = []
                for sc in odd:
                    ch = chains[sc]
                    st = fn(ch)
                    for g, it in st["items"].items():
                        est.append(it[f"v_exp_{pr}"]); gt.append(ch["items"][g]["gt_ml"]); scs.append(sc)
                        v = [it["v_exp_fit"], it["v_exp_half"], it["v_exp_frac"]]
                        spread.append(100 * (max(v) - min(v)) / ch["items"][g]["gt_ml"])
                est, gt = np.array(est), np.array(gt)
                ap = S.boot(np.array(scs), {"e": est, "g": gt}, lambda e, g: np.median(S.ape(e, g)), a.boot)
                sg = S.boot(np.array(scs), {"e": est, "g": gt}, lambda e, g: np.median(S.signed(e, g)), a.boot)
                res[f"belief|{fam}|{lab}|{pr}"] = {"ape": ap, "signed": sg, "spread": float(np.median(spread)), "n": len(gt)}
                if pr == "fit" or lab != "24 stock frames":
                    L.append(f"| {lab} (rule {fam}) | {pr} | {len(gt)} | {S.fmt(ap)} | {S.fmt(sg)} | {np.median(spread):.1f} |")
    # ---- predictors at the stock 24 frames
    L += ["", "## 6. Per-item predictors at the stock 24 frames (all DEV items, rung B stock rows of T0): Spearman rho [CI] / AUROC for the worst 20 % by APE", "", "| predictor | rho with APE | AUROC worst-20 % | rho with true U = hidden + far (% V_gt) |", "|---|---|---|---|"]
    xs = {"C (belief reachable-unseen share)": [], "R_floor / V_E": []}
    for fam, rule in sel["selected"].items():
        if fam != "c":
            xs[f"not-green share, rule {fam} ({md_rule(rule)})"] = []
    ape_l, u_l, sc_l = [], [], []
    for sc, ch in chains.items():
        st = next(s for s in ch["chains"]["U"]["steps"] if s["k"] == 24)
        for g, it in st["items"].items():
            r = t0["B"].get((sc, int(g)))
            if not r:
                continue
            ape_l.append(100 * abs(r["total_ml"]) / r["gt_ml"]); u_l.append(100 * (r["hidden"] + r["far"]) / r["gt_ml"]); sc_l.append(sc)
            xs["C (belief reachable-unseen share)"].append(it["C"])
            xs["R_floor / V_E"].append(it["R_floor_ml"] / max(it["v_exp_fit"], 1e-9))
            for fam, rule in sel["selected"].items():
                if fam != "c":
                    xs[f"not-green share, rule {fam} ({md_rule(rule)})"].append(1 - it["green"][f"{rule['N']}_{rule['D']}"])
    ape_a, u_a, sc_a = np.array(ape_l), np.array(u_l), np.array(sc_l)
    worst = ape_a >= np.percentile(ape_a, 80)
    for name, x in xs.items():
        x = np.array(x)
        r1 = S.boot(sc_a, {"x": x, "y": ape_a}, lambda x, y: S.spearman(x, y), a.boot)
        r2 = S.boot(sc_a, {"x": x, "y": u_a}, lambda x, y: S.spearman(x, y), a.boot)
        au = S.boot(sc_a, {"x": x, "y": worst}, lambda x, y: S.auroc(x, y), a.boot)
        res[f"pred|{name}"] = {"rho_ape": r1, "rho_U": r2, "auroc": au, "n": len(x)}
        L.append(f"| {name} | {S.fmt(r1, 2)} | {S.fmt(au, 2)} | {S.fmt(r2, 2)} |")
    # ---- which viewpoints do the greedy captures use
    L += ["", "## 7. Which viewpoints the guided capture uses (elevation of the frames added, mean over the items of a scene)", "", "| sequence | frames added | mean elevation of added frames (deg) | share below 30 deg | share 30-55 deg | share >= 55 deg |", "|---|---|---|---|---|---|"]
    for ch_name in ("G24", "G", "U"):
        els = []
        for sc, ch in chains.items():
            order = ch["chains"][ch_name]["order"]
            added = order[ch["start"]:] if ch_name in ("G24", "U") else order[:ch["start"]]
            elm = np.mean([ch["el_all"][g] for g in ch["el_all"]], axis=0)
            els += [float(elm[i]) for i in added]
        els = np.array(els)
        if len(els):
            L.append(f"| {ch_name} | {len(els)} | {els.mean():.1f} | {np.mean(els < 30):.2f} | {np.mean((els >= 30) & (els < 55)):.2f} | {np.mean(els >= 55):.2f} |")
    # ---- validation against the low-ring track's oracle (visibility from any direction)
    if getattr(a, "oracle", None):
        orc = {}
        for f in sorted(Path(a.oracle).glob("s*.json")):
            j = json.loads(f.read_text())
            for it in j["items"]:
                orc[(j["scene"], int(it["id"]))] = it
        rows_o = []
        for sc, ch in chains.items():
            st24 = next(x for x in ch["chains"]["U"]["steps"] if x["k"] == 24)
            stf = ch["chains"]["U"]["steps"][-1]
            for g in stf["items"]:
                o = orc.get((sc, int(g)))
                if not o:
                    continue
                gt = ch["items"][g]["gt_ml"]
                rows_o.append({"scene": sc, "gid": g, "cls": o["cls"], "kind": ch["items"][g]["kind"], "oracle15": o["residual_el15_pct"], "oracle0": o["residual_el0_pct"], "floor_full": 100 * stf["items"][g]["U_empty_unobs_ml"] / gt,
                               "floor_24": 100 * st24["items"][g]["U_empty_unobs_ml"] / gt, "Rfloor_full": 100 * stf["items"][g]["R_floor_ml"] / max(stf["items"][g]["v_exp_fit"], 1e-9), "C_full": 100 * stf["items"][g]["C"]})
        L += ["", "## 10. Against the oracle floor of the low-ring track (envelope of the item seen from every direction at elevation >= 15 deg; residual = overcount of that envelope, % of V_true)", "",
              "| stratum | items | oracle residual el15 (median %) | true unseen-empty of the 32-frame pool (median %) | of the 24 stock frames (median %) | rho (pool floor, oracle) | rho (R_floor, oracle) | rho (C, oracle) |", "|---|---|---|---|---|---|---|---|"]
        for name, f in (("all", lambda r: True), ("plate", lambda r: r["kind"] == "plate"), ("bowl", lambda r: r["kind"] == "bowl")) + tuple((c_, (lambda r, c_=c_: r["cls"] == c_)) for c_ in sorted({r["cls"] for r in rows_o})):
            rr = [r for r in rows_o if f(r)]
            if len(rr) < 5:
                continue
            o15 = np.array([r["oracle15"] for r in rr]); ff = np.array([r["floor_full"] for r in rr])
            res[f"oracle|{name}"] = {"n": len(rr), "oracle_med": float(np.median(o15)), "floor_full_med": float(np.median(ff)), "floor_24_med": float(np.median([r["floor_24"] for r in rr])),
                                    "rho_floor": S.spearman(ff, o15), "rho_Rfloor": S.spearman([r["Rfloor_full"] for r in rr], o15), "rho_C": S.spearman([r["C_full"] for r in rr], o15)}
            L.append(f"| {name} | {len(rr)} | {np.median(o15):.1f} | {np.median(ff):.1f} | {np.median([r['floor_24'] for r in rr]):.1f} | {S.spearman(ff, o15):.2f} | {S.spearman([r['Rfloor_full'] for r in rr], o15):.2f} | {S.spearman([r['C_full'] for r in rr], o15):.2f} |")
        gap = np.array([r["floor_full"] - r["oracle15"] for r in rows_o])
        L += ["", f"Pool floor minus oracle residual (percentage points of V_true) over {len(rows_o)} items: median {np.median(gap):.1f}, 25-75 % [{np.percentile(gap, 25):.1f}, {np.percentile(gap, 75):.1f}], 90th percentile {np.percentile(gap, 90):.1f}; items within 2 points of the oracle: {np.mean(np.abs(gap) <= 2):.2f}; "
              f"items where the 32-frame pool still leaves > 5 points more than the oracle floor: {int(np.sum(gap > 5))}."]
        res["oracle|gap"] = {"median": float(np.median(gap)), "q": [float(np.percentile(gap, 25)), float(np.percentile(gap, 75))], "n": len(rows_o), "n_over5": int(np.sum(gap > 5)), "within2": float(np.mean(np.abs(gap) <= 2))}
    # ---- the low frames chosen by the greedy capture from scratch
    L += ["", "## 7b. Does the greedy capture from scratch (G) pick the low frames? Share of the first k picks that are the 8 appended low-ring frames (random expectation 8 / 32 = 0.25)", "", "| k | mean share of low-ring frames among the picks | scenes |", "|---|---|---|"]
    for k in (8, 12, 16, 24):
        sh = [np.mean([i >= ch["start"] for i in ch["chains"]["G"]["order"][:k]]) for ch in chains.values()]
        res[f"lowpick|{k}"] = float(np.mean(sh))
        L.append(f"| {k} | {np.mean(sh):.2f} | {len(sh)} |")
    # ---- stock volume stage at the stop sets
    if getattr(a, "stop", None):
        stp = {r: rows_of(a.stop, "stop", r) for r in ("B", "P", "NP")}
        L += ["", "## 9. The stock volume stage at the stop sets (odd scenes; per-item APE / signed bias, medians, paired against the 24 stock frames T0 and the full 32-frame pool T2; scene-clustered CI)", "",
              "| sequence | rule | rung | n items | frames median | APE stop | APE T0 | APE T2 | d APE stop - T0 | d APE stop - T2 | signed stop | signed T0 | signed T2 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for ch_name in ("U", "G24"):
            for fam, rule in sel["selected"].items():
                for rung in ("B", "P", "NP"):
                    keys, frs = [], []
                    for sc in odd:
                        for g in chains[sc]["items"]:
                            k_ = (f"{sc}__stop_{fam}_{ch_name}", int(g))
                            r_stop = None
                            # stop rows are keyed by the subset scene name
                            r_stop = stp[rung].get(k_)
                            r0, r2 = t0[rung].get((sc, int(g))), t2[rung].get((sc, int(g)))
                            if r_stop and r0 and r2:
                                keys.append((sc, g, r_stop, r0, r2))
                        frs.append(len(stop_frames_one(chains[sc], rule, ch_name)[2]))
                    if len(keys) < 8:
                        continue
                    scs = np.array([x[0] for x in keys])
                    gt = np.array([x[2]["gt_ml"] for x in keys])
                    est = {n: np.array([x[i]["v_final_ml"] for x in keys]) for n, i in (("stop", 2), ("T0", 3), ("T2", 4))}
                    ap = {n: S.ape(v, gt) for n, v in est.items()}
                    sg = {n: S.signed(v, gt) for n, v in est.items()}
                    cells = {n: S.boot(scs, {"x": ap[n]}, lambda x: np.median(x), a.boot) for n in ap}
                    sgc = {n: S.boot(scs, {"x": sg[n]}, lambda x: np.median(x), a.boot) for n in sg}
                    d0 = S.boot(scs, {"a": ap["stop"], "b": ap["T0"]}, lambda a, b: np.median(a) - np.median(b), a.boot)
                    d2 = S.boot(scs, {"a": ap["stop"], "b": ap["T2"]}, lambda a, b: np.median(a) - np.median(b), a.boot)
                    res[f"stock_stop|{ch_name}|{fam}|{rung}"] = {"ape": cells, "signed": sgc, "d_vs_T0": d0, "d_vs_T2": d2, "n": len(keys), "frames_median": float(np.median(frs))}
                    L.append(f"| {ch_name} | {fam} | {rung} | {len(keys)} | {np.median(frs):.0f} | {S.fmt(cells['stop'])} | {S.fmt(cells['T0'])} | {S.fmt(cells['T2'])} | {S.fmt(d0)} | {S.fmt(d2)} | {S.fmt(sgc['stop'])} | {S.fmt(sgc['T0'])} | {S.fmt(sgc['T2'])} |")
    # ---- trajectories along the three sequences (rule independent)
    L += ["", "## 8. Trajectories along the sequences (median over all items; the true unseen-empty volume U_empty_unobs as % of V_gt, belief C as %, surface blocks with >= 10 points (%), V_E error)", "",
          "| sequence | k | U_empty_unobs % V_gt (median) | p90 | belief C % (median) | blocks >= 10 pts % | belief V_E APE % (median) | belief V_E signed % |", "|---|---|---|---|---|---|---|---|"]
    for ch_name, ks_ in (("U", (6, 12, 18, 24, 28, 32)), ("G", (6, 12, 18, 24, 28, 32)), ("G24", (24, 26, 28, 30, 32))):
        for k in ks_:
            ue, cc, g10, ve = [], [], [], []
            for sc, ch in chains.items():
                steps = ch["chains"][ch_name]["steps"]
                st = next((x for x in steps if x["k"] == k), None)
                if st is None:
                    continue
                for g, it in st["items"].items():
                    gt = ch["items"][g]["gt_ml"]
                    ue.append(100 * it["U_empty_unobs_ml"] / gt); cc.append(100 * it["C"]); g10.append(100 * it["green"]["10_1"]); ve.append(100 * (it["v_exp_fit"] - gt) / gt)
            if ue:
                res[f"traj|{ch_name}|{k}"] = {"Ueu_med": float(np.median(ue)), "Ueu_p90": float(np.percentile(ue, 90)), "C_med": float(np.median(cc)), "g10_med": float(np.median(g10)), "ve_ape_med": float(np.median(np.abs(ve))), "ve_signed_med": float(np.median(ve)), "n": len(ue)}
                L.append(f"| {ch_name} | {k} | {np.median(ue):.1f} | {np.percentile(ue, 90):.1f} | {np.median(cc):.1f} | {np.median(g10):.0f} | {np.median(np.abs(ve)):.1f} | {np.median(ve):+.1f} |")
    # oracle stop: smallest prefix with true gap <= 1 % of V_gt, for items of each scene (scene-level: all items), vs the rules
    L += ["", "Oracle stop (smallest recorded-order prefix at which every item of the scene is within 1 % of V_gt of its full-pool unseen-empty volume): median frames " + str(int(np.median([next((st["k"] for st in ch["chains"]["U"]["steps"] if all(100 * (st["items"][g]["U_empty_unobs_ml"] - ch["chains"]["U"]["steps"][-1]["items"][g]["U_empty_unobs_ml"]) / ch["items"][g]["gt_ml"] <= 1.0 for g in st["items"])), 32) for ch in chains.values()]))) + " (scenes: " + str(len(chains)) + ")"]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "c3_report.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "c3_report.md").write_text("\n".join(L))
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("select")
    s1.add_argument("--chains", type=Path, required=True)
    s1.add_argument("--chain", default="U")
    s1.add_argument("--out", type=Path, required=True)
    s2 = sub.add_parser("report")
    s2.add_argument("--chains", type=Path, required=True)
    s2.add_argument("--sel", type=Path, required=True)
    s2.add_argument("--t0", type=Path, required=True)
    s2.add_argument("--tag0", default="bay")
    s2.add_argument("--t2", type=Path, required=True)
    s2.add_argument("--tag2", default="lr_T2")
    s2.add_argument("--boot", type=int, default=S.B_DEFAULT)
    s2.add_argument("--stop", type=Path, default=None, help="root of the stock runs at the stop sets (tag 'stop')")
    s2.add_argument("--oracle", type=Path, default=None, help="the low-ring oracle directory (per-scene json: items with residual_el15_pct)")
    s2.add_argument("--out", type=Path, required=True)
    s3 = sub.add_parser("stopsets")
    s3.add_argument("--chains", type=Path, required=True)
    s3.add_argument("--sel", type=Path, required=True)
    s3.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "report":
        print(report(a))
        return
    if a.cmd == "stopsets":
        sel = json.loads(a.sel.read_text())
        write_stopsets(load_chains(a.chains), sel, sel["chain"], a.out)
        return
    if a.cmd == "select":
        chains = load_chains(a.chains)
        out = select(chains, a.chain)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / f"selection_{a.chain}.json").write_text(json.dumps(out, indent=1))
        L = [f"# stop-rule selection on the even scenes ({out['even_scenes']}), sequence {a.chain}", "", "| family | selected rule | qualified | median frames [IQR] | fired share | gap median / p90 (% V_gt, even scenes) |", "|---|---|---|---|---|---|"]
        for fam, r in out["selected"].items():
            L.append(f"| {fam} | {md_rule(r)} | {r['qualified']} | {r['frames_median']:.0f} [{r['frames_q'][0]:.0f}, {r['frames_q'][1]:.0f}] | {r['fired_share']:.2f} | {r['gap_median']:.2f} / {r['gap_p90']:.2f} |")
        (a.out / f"selection_{a.chain}.md").write_text("\n".join(L))
        print("\n".join(L))


if __name__ == "__main__":
    main()
