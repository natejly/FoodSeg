"""namer2_doc_tables: section 2 of docs/NAMER2.md, rendered from the committed result files only (results/namer2: tables.json, selection.json, hold.json, pairs.json, identity/a4_*.json, stage1 and stage2
files, inputs/data), so that no number of the section is typed by hand.  Every number is a value of one of those files, formatted with the scorer's own formatters, or a quotient or sum of such values
(written out in the text).  The interpretation sentences are fixed text; they say what the numbers say and where the evidence is thin.

    python3 -I pipeline/eval/namer2_doc_tables.py [--results results/namer2]       prints the section (markdown, between the two marker lines of docs/NAMER2.md)
    python3 -I pipeline/eval/namer2_doc_tables.py --write docs/NAMER2.md           replaces the text between the markers of that file by it

tests/test_namer2_doc_tables.py checks that the document holds exactly the text this module renders from the committed files."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import name_judge as NJ  # noqa: E402
from eval import namer2_score as S  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BEGIN, END = "<!-- NM2-TABLES:begin (written by pipeline/eval/namer2_doc_tables.py from results/namer2/*.json; do not edit by hand) -->", "<!-- NM2-TABLES:end -->"
SETS = ("val", "dev", "sealed")


def _load(results: Path) -> dict:
    return {k: json.loads((results / f"{k}.json").read_text()) for k in ("tables", "selection", "hold", "pairs")}


def _yn(x) -> str:
    return "yes" if x else "no"


def calorie_table(T: dict) -> str:
    rows = []
    for a in [x for x in S.ARM_ORDER if x in T["arms"]]:
        A = T["arms"][a]
        sc = A["scopes"]
        q = A.get("qualification")
        rows.append([a, S.f_ape(sc["pooled"]["ape"])] + ["-"] * 4 + ["-"] * 3 if a == "N0" else
                    [a, S.f_ape(sc["pooled"]["ape"]), S.f_diff(sc["pooled"]["ape_diff"])] + [S.f_diff(sc[s]["ape_diff"]) for s in SETS]
                    + ([_yn(q["pooled_upper_below_0"]), f"{q['worst_set_diff']:+.1f} ({_yn(q['sets_within_tol'])})", "**yes**" if q["qualifies"] else "no"] if q else ["oracle", "oracle", "never selectable"]))
    n = {s: T["arms"]["N0"]["scopes"][s]["plates"] for s in SETS}
    n["pooled"] = T["arms"]["N0"]["scopes"]["pooled"]["plates"]
    return NJ.md_table(["arm", f"pooled median APE [interval] (n {n['pooled']})", "pooled diff to N0 [interval]", f"V diff (n {n['val']})", f"D diff (n {n['dev']})", f"S-FIT diff (n {n['sealed']})",
                        "(a) upper end < 0", "(b) worst set diff (within +2.0)", "qualifies"], rows)


def names_table(T: dict) -> str:
    rows = []
    for a in [x for x in S.ARM_ORDER if x in T["arms"]]:
        sc = T["arms"][a]["scopes"]
        lv = sc["pooled"]["levels"]
        rows.append([a, str(lv["items"]), S.f_pct(lv["exact"]), S.f_pct(lv["price"]), S.f_pct(lv["both"]), "-" if a == "N0" else S.f_pp(lv["d_both"])]
                    + [f"{100 * sc[s]['levels']['both'][0]:.1f}" for s in SETS])
    return NJ.md_table(["arm", "items", "exact", "price", "both judges", "both judges: diff to N0 (points)", "both judges V", "both judges D", "both judges S-FIT"], rows)


def secondaries_table(T: dict) -> str:
    rows = []
    for a in [x for x in S.ARM_ORDER if x in T["arms"]]:
        p = T["arms"][a]["scopes"]["pooled"]
        rows.append([a, S.f_diff(p["signed"]), "-" if a == "N0" else S.f_diff(p["signed_diff"]), S.f_ape(p["mean_ape"]), "-" if a == "N0" else S.f_diff(p["mean_ape_diff"])])
    return NJ.md_table(["arm", "signed median error, pooled (percent; negative = under-estimated)", "diff to N0 (points)", "mean APE, pooled (percent)", "diff to N0 (points)"], rows)


def hold_table(H: dict) -> str:
    rows = []
    for a in [x for x in S.ARM_ORDER if x in H["arms"]]:
        s = H["arms"][a]["scopes"]["sealed"]
        lv = s["levels"]
        rows.append([a, S.f_ape(s["ape"]), "-" if a == "N0" else S.f_diff(s["ape_diff"]), S.f_diff(s["signed"]), S.f_pct(lv["exact"]), S.f_pct(lv["price"]), S.f_pct(lv["both"]) if lv["both"] else "n/a (2 unjudged pairs)"])
    n = H["arms"]["N0"]["scopes"]["sealed"]
    return NJ.md_table(["arm", f"median APE [interval] (n {n['plates']} plates)", "diff to N0", "signed median", f"exact ({n['levels']['items']} items)", "price", "both judges"], rows)


def paid_open_table(P: dict) -> str:
    lab = {"val": "V", "dev": "D", "sealed": "S-FIT", "pooled": "pooled"}
    rows = []
    for r in P["pairs"]:
        if r["open"] != P["best_open_only_arm"]:
            continue
        cells = []
        for sc in list(SETS) + ["pooled"]:
            x = r["scopes"][sc]
            cells.append(f"{x['median_paid']:.1f} vs {x['median_open']:.1f}: {S.f_diff(x['diff_paid_minus_open'])}")
        rows.append([r["paid"], r["open"]] + cells)
    return NJ.md_table(["paid arm", "open arm"] + [f"{lab[s]} (paid vs open median: diff)" for s in list(SETS) + ["pooled"]], rows)


def cost_table(P: dict) -> str:
    rows = []
    for a, c in sorted(P["cost"].items(), key=lambda kv: S.SELECTABLE.index(kv[0]) if kv[0] in S.SELECTABLE else 99):
        rows.append([a, str(c["records"]), f"{c['usd']:.4f}" + (f" (with {c['includes_arm']})" if c["includes_arm"] else ""), "n/a" if c["usd_per_instance"] is None else f"{c['usd_per_instance']:.5f}",
                     "n/a" if c["usd_per_plate"] is None else f"{c['usd_per_plate']:.5f}", f"{c['prompt_tokens_per_instance']:.0f}", f"{c['completion_tokens_per_instance']:.0f}"])
    return NJ.md_table(["arm", "instances", "USD", "USD per instance", f"USD per FIT plate (paid arms; {P['cost']['N2']['plates']} plates)", "prompt tokens per instance", "completion tokens per instance"], rows)


def selection_table(Sel: dict) -> str:
    rows = []
    for a, q in Sel["arms"].items():
        rows.append([a, "open-only" if q["open_only"] else "paid", str(q["n_plates"]), S.f_diff(q["pooled_diff"]), _yn(q["pooled_upper_below_0"]),
                     " / ".join(f"{s} {v['diff']:+.2f}" for s, v in q["per_set"].items()), _yn(q["sets_within_tol"]), _yn(q["qualifies"])])
    return NJ.md_table(["arm", "kind", "plates", "pooled diff to N0 [interval]", "(a) upper end < 0", "difference of medians per set (point values; (b) needs at most +2.0 on each)", "(b)", "qualifies"], rows)


def _p(x, nd: int = 1) -> str:
    """Point value of a [point, lo, hi] triple."""
    return f"{x[0]:.{nd}f}"


def _pc(x) -> str:
    """Point value of a fraction triple, in percent."""
    return f"{100 * x[0]:.1f}"


def _facts(R: Path, repo: Path) -> dict:
    d = _load(R)
    F = dict(T=d["tables"], Sel=d["selection"], H=d["hold"], P=d["pairs"])
    ident = R / "identity"
    F["ai"], F["aii"], F["aiii"] = (json.loads((ident / f"{k}.json").read_text()) for k in ("a4_i_shim_vs_builtin", "a4_ii_new_names", "a4_iii_before_after"))
    F["tests"] = tuple(int(x) for x in re.search(r"(\d+) passed, (\d+) skipped", (ident / "a4_iv_tests.txt").read_text()).groups())
    done = (R / "stage1" / "DONE_open.txt").read_text()
    st = (R / "stage1" / "cluster_STATUS.log").read_text()
    F["wall"], F["server"], F["node"] = int(re.search(r"wall (\d+)s", done).group(1)), int(re.search(r"server up after (\d+)s", st).group(1)), re.search(r"node ([\w-]+)", st).group(1)
    F["open_arms"] = re.search(r"arms (\S+) wall", done).group(1).split(",")
    sb = (repo / "scripts" / "bouchet" / "nm2_gpu.sbatch").read_text()
    F["sbatch"] = {k: re.search(rf"#SBATCH --{k}=(\S+)", sb).group(1) for k in ("partition", "gpus", "cpus-per-task", "mem", "time")}
    plates, inst = {}, {}
    for s in SETS:
        rows = [json.loads(x) for x in (R / "inputs" / "data" / s / "instances.jsonl").read_text().splitlines() if x.strip()]
        plates[s], inst[s] = len({r["scene"] for r in rows}), len(rows)
    F["plates_all"], F["inst_all"] = plates, inst
    F["n_plates"], F["n_inst"] = sum(plates.values()), sum(inst.values())
    F["per_plate"] = F["n_inst"] / F["n_plates"]
    led = [json.loads(x) for x in (R / "stage2" / "ledger.jsonl").read_text().splitlines() if x.strip()]
    by = {}
    for r in led:
        k = r["tag"].split(":")[1] if r["tag"].startswith("nm2:") else r["tag"].split(":")[0]
        by[k] = by.get(k, 0.0) + r["usd"]
    F["ledger"] = {"lines": len(led), "usd": sum(r["usd"] for r in led), "by": by}
    F["spend"] = json.loads((R / "stage2" / "spend.json").read_text())
    jl = (R / "stage2" / "judge.log").read_text()
    F["judge"] = {"j1": float(re.search(r"nm2-j1\] done: .*?, ([\d.]+) USD", jl).group(1)), "j2": float(re.search(r"nm2-j2\] done: .*?, ([\d.]+) USD", jl).group(1)),
                  "unique": int(re.search(r"(\d+) unique pairs, (\d+) with both verdicts cached", jl).group(1)), "cached": int(re.search(r"(\d+) unique pairs, (\d+) with both verdicts cached", jl).group(2)),
                  "requests": int(re.search(r"(\d+) pairs in (\d+) requests to gpt-6-luna", jl).group(2)), "pairs": int(re.search(r"(\d+) pairs in (\d+) requests to gpt-6-luna", jl).group(1))}
    nf = lambda name: int(re.search(r"(\d+) name\(s\) need the fallback", (R / "stage2" / name).read_text()).group(1))      # noqa: E731
    F["need_before"], F["need_after"] = nf("prepare_before_A4.log"), nf("prepare_after_A4.log")
    F["redo"] = re.search(r"REPRODUCED: .*\(largest numeric difference ([\d.eE+-]+)\)", (R / "stage2" / "redo.log").read_text()).group(1)
    F["need_stage1"] = len([x for x in (R / "stage1" / "need_fallback.txt").read_text().splitlines() if x.strip()])
    import csv
    with open(R / "inputs" / "collect" / "sealed" / "kcal_inputs.csv", newline="") as fh:
        fam = {r["family"] for r in csv.DictReader(fh) if r["arm"] == "FROZEN1" and r["role"] == "scored" and r["family"]}
    hold = {x.strip() for x in (repo / "results" / "frozen2" / "hold_families.txt").read_text().splitlines() if x.strip()}
    F["fam_all"], F["fam_hold"], F["fam_fit"] = len(fam), len(hold & fam), len(fam - hold)
    return F


def section2(R: Path = REPO / "results" / "namer2", repo: Path = REPO) -> str:
    F = _facts(R, repo)
    T, Sel, H, P, ai, aii, aiii = F["T"], F["Sel"], F["H"], F["P"], F["ai"], F["aii"], F["aiii"]
    A = T["arms"]
    sc = lambda arm, scope="pooled": A[arm]["scopes"][scope]      # noqa: E731
    lv = lambda arm, scope="pooled": A[arm]["scopes"][scope]["levels"]      # noqa: E731
    dif = lambda arm, scope="pooled": S.f_diff(sc(arm, scope)["ape_diff"])      # noqa: E731
    n = {s: sc("N0", s)["plates"] for s in SETS}
    n["pooled"] = sc("N0")["plates"]
    items = lv("N0")["items"]
    qual = Sel["qualifying"]
    hs = H["arms"]["N0"]["scopes"]["sealed"]
    pair = {(r["paid"], r["open"]): r for r in P["pairs"]}
    cost, led, sp = P["cost"], F["ledger"], F["spend"]
    n2n1 = pair[("N2", "N1")]["scopes"]
    ar = aiii["sets"]
    fixed = {s: ar[s]["c"]["categories"]["fixed_by_the_shim"] for s in SETS}
    changed_equal = sum(ar[s]["c"]["categories"]["equal_before_changed_by_the_shim"] for s in SETS)
    perf = (F["wall"] - F["server"]) / (len(F["open_arms"]) * F["n_inst"])
    proj_total = sp["project_before_usd"] + led["usd"]
    why = []
    for a, q in Sel["arms"].items():
        bits = []
        bits.append(f"(a) {'met' if q['pooled_upper_below_0'] else 'not met'} (pooled interval {S.f_diff(q['pooled_diff'])})")
        bits.append(f"(b) {'met' if q['sets_within_tol'] else 'not met'} (worst set difference {q['worst_set_diff']:+.2f}: " + ", ".join(f"{s} {v['diff']:+.2f}" for s, v in q["per_set"].items()) + ")")
        why.append(f"* {a}: " + "; ".join(bits) + ".")
    L = [BEGIN, "",
         "## 2. Stage 2: results (worker MAIN/namer2 stage 2b, 2026-12-06; every number of this section is in a file of `results/namer2` or is a quotient or sum of such numbers, written out; the section is rendered from "
         "those files by `pipeline/eval/namer2_doc_tables.py` and a test checks it)", "",
         "### 2.1 In short", "",
         f"* **Selection (0.8; `results/namer2/selection.json`): decision `{Sel['decision']}`.** Of the seven selectable arms {len(qual)} qualify, so the shipped naming N0 (FROZEN-1: SigLIP 2 top-10 shortlist, MiniCPM-V choice) stays. "
         f"N1 (open chooser, Qwen3-VL-32B-FP8 over the pooled top-10 and `none of these`) is the closest: median per-plate calorie error {S.f_ape(sc('N1')['ape'])} against {S.f_ape(sc('N0')['ape'])} for N0 on the "
         f"{n['pooled']} FIT plates with a calorie truth (V {n['val']}, D {n['dev']}, S-FIT {n['sealed']}), difference {dif('N1')} points; it is better on V ({dif('N1', 'val')}) and S-FIT ({dif('N1', 'sealed')}) and worse on D "
         f"({dif('N1', 'dev')}, {n['dev']} plates), which breaks the guard (b) (at most +2.0 points on every set). N2 (paid chooser gpt-6.1-terra over the same list) is second, pooled {dif('N2')}, and breaks (b) on D "
         f"({dif('N2', 'dev')}). N3, N4, N5 and X1 have pooled intervals that include 0 ({dif('N3')}, {dif('N4')}, {dif('N5')}, {dif('X1')}); X2 is worse than N0 ({dif('X2')}).",
         f"* **Name accuracy does not follow the calorie error.** Items whose name both judges accept (or exact), pooled over V, D and S-FIT ({items} items): N0 {_pc(lv('N0')['both'])} %, "
         + ", ".join(f"{a} {_pc(lv(a)['both'])} % (difference to N0 {S.f_pp(lv(a)['d_both'])} points)" for a in ("N1", "N2", "N3", "N4", "N5", "X1", "X2"))
         + ". The paid arms (N2, N3, N4) name better than N0 at that level, the open arms worse; N1, with the lowest calorie error, also has lower exact-level and price-level accuracy than N0 "
         f"(exact {_pc(lv('N1')['exact'])} against {_pc(lv('N0')['exact'])} %, price {_pc(lv('N1')['price'])} against {_pc(lv('N0')['price'])} %; Table 2.2). N1's gain is therefore not a gain in right names "
         "by any name metric of this track.",
         f"* **The secondaries declared in 0.6.** Pooled signed median error of the plate total: N0 {S.f_diff(sc('N0')['signed'])} (under-estimate), N1 {S.f_diff(sc('N1')['signed'])}, "
         f"O2 (every item under its true name) {S.f_diff(sc('O2')['signed'])}; on the HOLD plates N0's is {S.f_diff(hs['signed'])}. Mean per-plate APE, pooled: N0 {S.f_ape(sc('N0')['mean_ape'])}, N1 {S.f_ape(sc('N1')['mean_ape'])} "
         f"({S.f_diff(sc('N1')['mean_ape_diff'])}), N2 {S.f_ape(sc('N2')['mean_ape'])} ({S.f_diff(sc('N2')['mean_ape_diff'])}), N3 {S.f_ape(sc('N3')['mean_ape'])} ({S.f_diff(sc('N3')['mean_ape_diff'])}): the declared primary "
         "(median) and this secondary do not rank the arms alike, and N1's median gain comes with a shift of the signed median towards zero.",
         f"* **HOLD (once, after the committed selection; families not used for fitting).** Because N0 stayed, only N0 and the oracles were scored: N0 median per-plate APE {S.f_ape(hs['ape'])} on {hs['plates']} plates "
         f"({hs['levels']['items']} items; names exact {_pc(hs['levels']['exact'])} %, price {_pc(hs['levels']['price'])} %, both judges {_pc(hs['levels']['both'])} %); the oracle O2 {S.f_diff(H['arms']['O2']['scopes']['sealed']['ape_diff'])} "
         "points against N0. No arm other than N0 has a HOLD result.",
         f"* **What a paid model adds over the best open arm.** N2 minus N1 (median per-plate APE, paired): pooled {S.f_diff(n2n1['pooled']['diff_paid_minus_open'])}, V {S.f_diff(n2n1['val']['diff_paid_minus_open'])}, "
         f"D {S.f_diff(n2n1['dev']['diff_paid_minus_open'])}, S-FIT {S.f_diff(n2n1['sealed']['diff_paid_minus_open'])}: every interval contains 0 and the point values favour the open arm. On the judged name level the paid arms are "
         f"better (N2 {_pc(lv('N2')['both'])} %, N1 {_pc(lv('N1')['both'])} %). Cost: N2 {cost['N2']['usd_per_instance']:.5f} USD per instance ({cost['N2']['usd_per_plate']:.5f} USD per FIT plate; with all "
         f"{F['n_inst']} instances on {F['n_plates']} plates, {F['per_plate']:.2f} per plate, about {cost['N2']['usd_per_instance'] * F['per_plate']:.4f} USD per plate); N3 + N4 {cost['N4']['usd_per_instance']:.5f} USD per instance.",
         "* **For the pre-registration of the second sealed set.** By the declared rule the arm to name in advance is **N0** (the shipped FROZEN-1 naming, nothing new to run). If the planner wants a challenger, the arms whose "
         "pooled interval lies below 0 are N1 (open, no API cost, the larger pooled gain) and N2 (paid, the better judged names); both break the guard (b) on D. What a run of N1 or N2 needs is in 2.7 and where the evidence for "
         "them is thin in 2.8.", "",
         "### 2.2 What was run in stage 2", "",
         f"* The cluster fallback job nm2_kfb priced the {F['need_stage1']} names without a table row ({aii['kinds_job'].get('llm_ingredients', 0)} from an LLM ingredient breakdown, {aii['kinds_job'].get('generic', 0)} by the flagged generic median); "
         f"merged into `inputs/caches/kcal_cache_all.json`. `prepare` then still reported **{F['need_before']}** name that needed the fallback (`macaron`, the arm name of three FIT rows of the sealed set: `stage2/prepare_before_A4.log`): "
         "the cause is the builtin `sum()` of the local CPython 3.10 against the pipeline of record's 3.12 (amendment A1's cause, here turning a priced name into an unpriceable one). The planner ruled amendment A4 (inserted verbatim, commit 66cb5442): "
         "`setup_pricing()` gives `foodscan.kcal_fallback` CPython 3.12's float `sum()` below 3.12 (`pipeline/eval/namer2_sum312.py`, commit cdab20c4; nothing under `pipeline/foodscan/` is edited).",
         f"* The conditions of A4 (`results/namer2/identity/a4_*`, command `bash scripts/nm2_a4_evidence.sh`): (i) the shim differs from the builtin `sum()` of CPython {ai['random']['python_312']} on "
         f"{ai['random']['shim_here_differs_from_builtin_312']} of {ai['random']['lists']} random float lists (under 3.10; {ai['random']['shim_in_312_differs_from_builtin_312']} when run by 3.12 itself) while the plain sum differs on "
         f"{ai['random']['plain_sum_differs_from_builtin_312']}, and on {ai['cache']['shim_differs_from_builtin_312']} of the {ai['cache']['sum_calls']} lists that the pricing of the merged cache passes to `sum` (the plain sum differs on "
         f"{ai['cache']['plain_sum_differs_from_builtin_312']}); (ii) {aii['bit_equal']} of {aii['names']} new names have the same kind, the same rounds and a price per 100 g bit for bit equal to the job's report "
         f"(without the shim {aii['without_shim_bit_equal']}; `macaron` changes kind); (iii) the identity checks of 0.7 re-run with the shim: (a) and (b) identical to the committed reports, and in (c) the rows that differed by one unit in "
         f"the last place are equal ({fixed['dev']} of D, {fixed['sealed']} of S) while {changed_equal} rows that were equal changed; (iv) the track's tests: {F['tests'][0]} passed, {F['tests'][1]} skipped (the opt-in real-key scan). "
         f"All four hold, so the shim was used. `prepare` then reported **{F['need_after']}** names that need the fallback (`stage2/prepare_after_A4.log`).",
         f"* Judge verdicts: J1 (gpt-6-luna) and J2 (gpt-6.2-sol) judged the {F['judge']['pairs']} pairs that the committed cache lacked ({F['judge']['unique']} unique pairs, {F['judge']['cached']} already cached; {F['judge']['requests']} requests each), "
         f"{F['judge']['j1']:.4f} + {F['judge']['j2']:.4f} USD (`stage2/judge.log`, commit 81d3fb73).",
         "* `score` (identity gate (a), (b), (c) PASS on V, D, S-FIT, `results/namer2/tables.md`), `select` and the descriptive `pairs` were run and committed (commit 313540ec) before any HOLD row was read; then `hold` once (commit 7242afc0). "
         "The first `score` run did not write the secondaries that 0.6 declares (signed median, mean APE); they were added to the scorer (tables B2 to B4) and `score` was run again: every primary number is bit-identical to the first run. "
         "`pairs` (paid against open arms, cost) was added as a descriptive subcommand: `select` does not read it.",
         f"* A redo from the repository alone (`bash scripts/nm2_redo_score.sh`, inputs in `results/namer2/inputs`) reproduced `tables.json`, `selection.json` and `pairs.json` (largest numeric difference {F['redo']}; `stage2/redo.log`).",
         "* The train development set T (150 plates targeted, 0.2 (iv)) is **not yet**: no FROZEN-1 chain run exists for it and the planner decided on 2026-12-06 not to wait for one, so every table here is V, D and S-FIT only.", "",
         "### 2.3 Tables", "",
         "**Table 2.1. Per-plate calorie error against N0 (FIT plates; median per-plate APE in percent; differences in percentage points, arm minus N0, paired; 95 % intervals; negative is better; T not yet).**", "",
         calorie_table(T), "",
         "**Table 2.2. Name accuracy on the scored FIT items of the covered plates (percent of items, pooled over V, D, S-FIT; both judges = exact or accepted by both judges).**", "",
         names_table(T), "",
         f"**Table 2.3. The secondaries declared in 0.6 (pooled over the {n['pooled']} FIT plates).**", "",
         secondaries_table(T), "",
         "**Table 2.4. Selection of 0.8 applied to the stored per-plate values (selection.json: decision `" + str(Sel["decision"]) + "`, selected `" + str(Sel["selected"]) + "`).**", "",
         selection_table(Sel), "",
         "**Table 2.5. HOLD, scored once after the selection was committed: families not used for fitting (N0 and the oracles; no arm was selected).**", "",
         hold_table(H), "",
         "**Table 2.6. What a paid model adds: each paid arm against the best open-only arm (" + str(P["best_open_only_arm"]) + "), paired difference of the median per-plate APE (paid minus open; negative = the paid arm is better).**", "",
         paid_open_table(P), "",
         "**Table 2.7. Cost of the arms (from the arms' output files; the paid arms were run on the FIT instances only, the open arms' files also hold the HOLD instances).**", "",
         cost_table(P), "",
         "### 2.4 The selection, arm by arm", "",
         f"The rule of 0.8 applied by `select` to the stored per-plate values (`selection.json`, sha256 of `tables.json` {Sel['tables_json']['sha256_16']}): an arm qualifies when (a) the upper end of its pooled paired interval is below 0 and "
         "(b) its difference of medians to N0 is at most +2.0 on every single set (point values). Seven arms are compared without correction for multiplicity: a development decision, not a confirmation.", "", *why, "",
         "### 2.5 HOLD", "",
         f"Scored once, after `selection.json` was committed unchanged (the tool refuses otherwise). The selection was `{Sel['decision']}`, so the arms scored are N0 and the oracles (`hold.md`, Table 2.5): "
         f"{hs['plates']} kcal-population plates with HOLD items, {hs['levels']['items']} items, {F['fam_hold']} families not used for fitting (0.2). The run ended with status 3: two (true, predicted) pairs of the oracle O1p have no judge verdict, "
         "so O1p's judged name level is n/a; `hold` was **not** run again (HOLD is scored once) and no paid call was made. HOLD numbers inform nothing chosen here.", "",
         "### 2.6 Cost, ledger, caps", "",
         f"* Ledger of this track (`stage2/ledger.jsonl`, the sum of `usd` over its {led['lines']} lines): **{led['usd']:.6f} USD** of the 15 USD cap: " + "; ".join(f"{k} {v:.6f}" for k, v in sorted(led["by"].items()))
         + f" (`nj` = judge calls). `stage2/spend.json` still says {sp['total_usd']} USD because the judge runner does not update it: {sp['total_usd']} + judges {led['by']['nj']:.6f} = {sp['total_usd'] + led['by']['nj']:.6f}.",
         f"* Project total: {sp['project_before_usd']} (recorded before this track) + {led['usd']:.6f} = **{proj_total:.6f} USD** of the {sp['project_cap_usd']:.0f} USD cap (computed here; `spend.json` says {sp['project_total_usd']}). "
         "Stage 2b made no paid call (the HOLD step needed none: no arm was selected); the judge calls of stage 2a cost "
         f"{F['judge']['j1'] + F['judge']['j2']:.4f} USD. The key was read at run time into process memory only (never printed, logged or committed).", "",
         "### 2.7 What a run of an arm on new plates needs", "",
         "* **N0 (the rule's choice):** nothing new; it is the shipped FROZEN-1 naming (`docs/FROZEN_CONFIG.md`). Nothing under `pipeline/foodscan/` was changed by this track.",
         f"* **N1 (the open challenger with the larger pooled gain; no API cost):** one GPU (`nm2_gpu.sbatch` asks partition `{F['sbatch']['partition']}`, {F['sbatch']['gpus']} GPU, {F['sbatch']['cpus-per-task']} CPUs, {F['sbatch']['mem']} memory, "
         f"limit {F['sbatch']['time']}) with vLLM serving `Qwen/Qwen3-VL-32B-Instruct-FP8` (34 GB). The run of record was one job on node {F['node']} (the stage-1 status file says one H100): wall {F['wall']} s for the {len(F['open_arms'])} open arms "
         f"({', '.join(F['open_arms'])}) over {F['n_inst']} instances, of which {F['server']} s to start the server; that is ({F['wall']} - {F['server']}) / ({len(F['open_arms'])} x {F['n_inst']}) = {perf:.2f} s per instance and arm on average "
         f"(N1's prompt is {cost['N1']['prompt_tokens_per_instance']:.0f} tokens per instance), so about {perf * F['per_plate']:.1f} s per plate at {F['per_plate']:.2f} instances per plate, plus the server start. Inputs: the instance table of the new plates "
         "(`pipeline/eval/namer2_data.py instances`: five 896 px crops per instance from the run tree's `bundle/T2/sam`, A5's pooled top-10 list), the crops root (`CROPS_EXTRA=<set>=<run root>/bundle/T2/sam`), the deployed code "
         "(`scripts/bouchet/nm2_deploy.sh`), then `export CODE=...; ARMS=N1 SETS=<set> sbatch --export=ALL $CODE/scripts/bouchet/nm2_gpu.sbatch`; output `out/<arm>/<set>.jsonl`; the collector rows of the new plates "
         "(`eval.valdev_kcal collect`) and `namer2_score.py` price the new names. These arms re-name FROZEN-1's items after the fact and re-price them (masks, volumes and densities stay); as a stage of a live pipeline "
         "N1 is **not integrated** (that would be a change under `pipeline/foodscan/`, not done here).",
         f"* **N2 (paid chooser, gpt-6.1-terra, this machine only; the key file is read at run time):** one call per instance, {cost['N2']['prompt_tokens_per_instance']:.0f} prompt and {cost['N2']['completion_tokens_per_instance']:.0f} completion tokens, "
         f"{cost['N2']['usd_per_instance']:.5f} USD per instance, about {cost['N2']['usd_per_instance'] * F['per_plate']:.4f} USD per plate ({F['per_plate']:.2f} instances per plate); `scripts/nm2_api_run.sh` / `pipeline/eval/namer2_api.py run --arm N2 --sets <set>`. "
         f"N3 + N4 (free naming, then the chooser over the list and the free names) cost {cost['N4']['usd_per_instance']:.5f} USD per instance with two calls.", "",
         "### 2.8 Where the evidence is thin", "",
         f"* Few plates: the calorie population is {n['pooled']} FIT plates (V {n['val']}, D {n['dev']}, S-FIT {n['sealed']}); the guard (b) uses point values of the difference of medians per set, and on D ({n['dev']} plates) N1's interval is "
         f"{S.f_diff(sc('N1', 'dev')['ape_diff'])} and N0's own median interval {S.f_ape(sc('N0', 'dev')['ape'])}. D is also the set where N0's naming is already good ({_pc(lv('N0', 'dev')['both'])} % judged) and N1's is not "
         f"({_pc(lv('N1', 'dev')['both'])} %).",
         f"* Families: the S-FIT plates come from {F['fam_fit']} of the {F['fam_all']} family units of the spent sealed set (the other {F['fam_hold']} are the HOLD families, which have a result for N0 only). No arm other than N0 was scored on families not used for fitting, so there is no "
         "out-of-family evidence for N1, N2 or any other arm.",
         "* N1 improves the median calorie error while its names are less accurate at every level: with these data one cannot tell better calorie-typical names from compensating errors (a shift of a systematic under-estimate that the FIT plates show "
         f"and the HOLD plates do not: N0's signed median {S.f_diff(sc('N0')['signed'])} on the FIT plates and {S.f_diff(hs['signed'])} on the HOLD plates). That is a reading of the secondaries, not a result of a test.",
         "* Seven arms were compared with N0 without a correction for multiplicity; the median of a per-plate error is the declared primary and the mean APE ranks the arms differently (2.1). The tables are conditional on FROZEN-1's masks and volumes.",
         "* T (the train development set) is not yet; the judged level uses two LLM judges and its verdicts for the new names are single-run.", "",
         "### 2.9 Reproduce", "",
         "From the repository alone (no data root, no network, no key, no GPU; the arms' outputs, the instance tables, the spent sealed set's collector tables and the merged fallback cache are copied into `results/namer2/inputs`):", "",
         "```", "bash scripts/nm2_redo_score.sh                    # FIT tables, selection and pairs again in /tmp/nm2_redo, compared with the committed files: prints REPRODUCED",
         "python3 -I pipeline/eval/namer2_doc_tables.py --write docs/NAMER2.md   # this section from the result files (a test checks it)",
         "cd pipeline && python3 -m pytest -q tests/test_namer2_core.py tests/test_namer2_open.py tests/test_namer2_api.py tests/test_namer2_price.py tests/test_namer2_a4_evidence.py \\",
         "    tests/test_namer2_judge.py tests/test_namer2_score.py tests/test_namer2_doc_tables.py tests/test_name_judge.py",
         "python3 -I pipeline/eval/namer2_score.py hold --out results/namer2   # re-writes hold.* identically; needs the committed selection (HOLD was scored once, 2.5)",
         "bash scripts/nm2_a4_evidence.sh                    # the evidence of A4 (needs the data root and the local CPython 3.12 of uv)", "```", "",
         "Producing the arms' outputs again needs the cluster job (`nm2_gpu.sbatch`, 2.7) for N1, N5, X1, X2 and the key and `scripts/nm2_api_run.sh` for N2, N3, N4; the commands are in the stage-1 status file and 1.2.", "",
         "### 2.10 Not done", "",
         "* The train development set T (above).", "* `hold` for any arm other than N0 (none was selected).", "* The judged level of the oracle O1p on HOLD (two unjudged pairs; `hold` is not run twice).",
         "* Integration of a naming arm into the live pipeline.", "* No second sealed set was run or read.", "", END]
    return "\n".join(L)


def replace_in(doc_text: str, block: str) -> str:
    i, j = doc_text.index(BEGIN), doc_text.index(END) + len(END)
    return doc_text[:i] + block + doc_text[j:]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=REPO / "results" / "namer2")
    ap.add_argument("--write", type=Path, default=None, help="a document with the two marker lines: the text between them is replaced")
    a = ap.parse_args(argv)
    block = section2(a.results, REPO)
    if a.write:
        a.write.write_text(replace_in(a.write.read_text(), block))
        print(f"wrote the tables into {a.write}")
    else:
        print(block)
    return 0


if __name__ == "__main__":
    sys.exit(main())
