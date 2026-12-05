#!/usr/bin/env python3
"""Stage K6: builds section 6 of docs/KCAL_STAGE.md from the files of results/par_kcal/k6/ and inserts it in place before '## Amendments' (standard library only).

Run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k6_build_section6.py [--results-commit HASH]
The tables are copied block by block, verbatim, from a_tables.md, b_tables.md, c_tables.md (heading level lowered by two); every sentence of the readings is generated from the cell
files (a_cells.csv, b_cells.csv, b_paired.csv, c_cells.csv, c_paired.csv, gates.json), so that each number is tied to its cell.  The generated number strings are written to
results/par_kcal/k6/section6_claims.txt for the document check.  An older section 6 is replaced; everything else of the document is left byte-identical.
"""
import csv
import json
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs/KCAL_STAGE.md"
K6 = WT / "results/par_kcal/k6"
K3 = WT / "results/par_kcal/k3"
START = "## 6. After the look: the density flag, the restored DEV scenes, and the pipeline as it runs"
END = "## Amendments\n"
CHAIN_ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
ORACLE_ARMS = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
WORDS = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")
TABLES_A = ("Table A0,", "Table A1,", "Table A2,", "Table A3,", "Table A4,", "Table A5,")
TABLES_B = ("Table B0,", "Table B1.1,", "Table B2.1,", "Table B1.2,", "Table B2.2,", "Table B3.1,")
TABLES_C = ("Table C0,", "Table C0b,", "Table C1.1,", "Table C1.2,", "Table C2.1,", "Table C2.2,", "Table C3.1,", "Table C3.2,", "Table C4.1,", "Table C4.2,")
CLAIMS = []


def rd(p):
    with open(p, newline="") as f:
        return [r for r in csv.DictReader(f)]


A, AF = rd(K6 / "a_cells.csv"), rd(K6 / "a_flags.csv")
BC, BP = rd(K6 / "b_cells.csv"), rd(K6 / "b_paired.csv")
CC, CP = rd(K6 / "c_cells.csv"), rd(K6 / "c_paired.csv")
G = json.loads((K6 / "gates.json").read_text())
K3P = rd(K3 / "dev_paired.csv")


def one(rows, **kw):
    r = [x for x in rows if all(x[k] == v for k, v in kw.items())]
    assert len(r) == 1, (kw, len(r))
    return r[0]


def f1(x):
    s = f"{float(x):.1f}"
    return "0.0" if s == "-0.0" else s


def ci(r, k="median_ape"):
    s = f"{f1(r[k])} [{f1(r[k + '_lo'])}, {f1(r[k + '_hi'])}]"
    CLAIMS.append(s)
    return s


def pt(r, k):
    return f1(r[k])


def an(r):
    return f"{int(float(r['n']))} objects in {int(float(r['n_fam']))} families"


def ni(r):
    return int(float(r["n"]))


def pc(r):
    s = f"{f1(100 * float(r['share']))} % [{f1(100 * float(r['ci_lo']))}, {f1(100 * float(r['ci_hi']))}] ({int(float(r['n_covered']))} of {int(float(r['n']))})"
    CLAIMS.append(s)
    return s


def dm(p):
    s = f"{f1(p['diff_of_medians'])} [{f1(p['diff_of_medians_lo'])}, {f1(p['diff_of_medians_hi'])}]"
    CLAIMS.append(s)
    return s


def ac(part, pop, group, kind="", masks="", sensor=""):
    return one(A, part=part, population=pop, group=group, kind=kind, masks=masks, sensor=sensor)


def bc(line, masks, sensor, series):
    return one(BC, line=line, masks=masks, sensor=sensor, series=series)


def bp(line, masks, sensor, pair):
    return one(BP, line=line, masks=masks, sensor=sensor, pair=pair)


def cc(group, line, arm, subset, series):
    return one(CC, group=group, line=line, arm=arm, subset=subset, series=series)


def cp(group, line, arm, subset, pair):
    return one(CP, group=group, line=line, arm=arm, subset=subset, pair=pair)


def block(name, title):
    L = (K6 / name).read_text().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("## " + title))
    j = next((k for k in range(i + 1, len(L)) if L[k].startswith("## ")), len(L))
    out = L[i:j]
    while out and out[-1] == "":
        out.pop()
    out[0] = "#### " + out[0][3:]
    return "\n".join(out)


def blocks(name, titles):
    return "\n\n".join(block(name, t) for t in titles)


def wc(rows):
    c = {w: 0 for w in WORDS}
    for r in rows:
        c[r["word"]] += 1
    return c


def wtxt(c):
    parts = [f"{c[w]} {w}" for w in WORDS if c[w]]
    return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1] if parts else "none"


def rng(vals_arms):
    """vals_arms: [(value, arm)] -> 'from X (arm) to Y (arm)'."""
    lo, hi = min(vals_arms), max(vals_arms)
    s = f"from {f1(lo[0])} ({lo[1]}) to {f1(hi[0])} ({hi[1]})"
    CLAIMS.append(f"{f1(lo[0])} ({lo[1]})")
    CLAIMS.append(f"{f1(hi[0])} ({hi[1]})")
    return s


def section(results_commit):
    ga, gb, gc, gm = G["a"], G["b"], G["c"], G["meta"]
    S = [START, "",
         "Written by worker K6 on 2026-12-05, from the files of `results/par_kcal/k6/`, after the held-out scoring of section 5 and amendment A3. **Everything in this section is after the look.** "
         "The scoring of section 5 has read the sheet weights of G1, G2 and G3, and these analyses are made with that knowledge: they are descriptive, nothing was tuned, nothing frozen was "
         "changed (the 17 files of `FREEZE.json` still have their frozen sha256), and no figure of this section replaces a figure of section 5 or an endpoint of 4.4. They are readings for the "
         "owner and for MAIN's new sealed set, not results of this track. The reading rule of amendment A3 holds throughout: a MASS figure is read on the line with all weighed objects next to "
         "the declared primary line (no `mass_suspect` object), and the text says which is which; a KCAL figure keeps the declared restriction first and shows the all-objects line second. Every "
         "table title carries the words \"after the look\". The sentences of the readings are generated from the cell files by `results/par_kcal/scripts/k6_build_section6.py`, so that each number "
         "is tied to its cell; `results/par_kcal/scripts/k6_doccheck.py` checks every number, every table block and that the rest of the document is unchanged.", "",
         "### 6.1 What was run (after the look)", "",
         "Everything in this subsection is after the look. **Commits.** Amendment A3 was appended to the end of this document verbatim, before any computation of this stage (`09d75d95`). The "
         f"results and the scripts of this stage are in `{results_commit}`; this section is added by the commit that follows it. Nothing under `pipeline/foodscan/` and no frozen file was edited; "
         "the scorer and the other earlier modules are imported, not copied.", "",
         "**Inputs.** Read-only exports from MAIN's branch `worktree-state-of-work-and-fixes` with plain `git show`, kept in the scratch folder: "
         + "; ".join(f"`{v['path_in_the_other_branch']}` at commit `{v['commit']}`, sha256 `{v['sha256']}`" for v in gm["inputs_exported_from_the_other_branch"].values())
         + ". The sha256 of the reference-arm table is the one the brief named. The files of the scoring that the analyses read are those of `results/par_kcal/heldout/` (their sha256 equal "
         "`SHA256SUMS.txt` of the scoring). Truth: the 27 weighed development objects through the sanctioned loader of the earlier stages; the 19 held-out meshes of group G2 and the 46 objects "
         "of G1 and G2 through the files of the scoring; the `audit_flags` of the pool records of the 46 objects of G1 and G2 (no other pool record is kept). Not read: `test_arm_volumes.csv` "
         "(not needed), any other file of `results/mf3d/arms/`, any scene of the sealed range of section 0.3, any other held-out pool mesh.", "",
         "**Statistics.** The scorer's own functions (`cell_stats`, `paired_cell`, `share_draws`, `coverage_stats`, `h1_cells`, `h3_cells`, `h4_true_volume` of `par_kcal_heldout.py`), imported: "
         "measures of 0.4, 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell, the "
         "draws of a cell shared by every line and both arms of a pair; the words BETTER, WORSE, DISAGREE and NO RESOLVABLE DIFFERENCE are those of stage K1, and a cell with fewer than 5 "
         "families is marked as not assessed.", "",
         "**Commands** (through the wrapper, from the worktree): `run_py.sh script results/par_kcal/scripts/k6_a.py` "
         f"({ga['seconds']} seconds), `k6_c.py` ({gc['seconds']} seconds), `k6_b.py` ({gb['seconds']} seconds), then `run_py.sh scripti results/par_kcal/scripts/k6_indep.py`, "
         "`k6_meta.py`, `k6_doccheck.py`. Outputs: `a_cells.csv`, `a_flags.csv`, `a_tables.md`; `b_items.csv`, `b_cells.csv`, `b_paired.csv`, `b_tables.md`; `c_items.csv`, `c_cells.csv`, "
         "`c_paired.csv`, `c_tables.md`; `gates.json`, `indep_check.txt`, `indep_tamper_test.txt`, `SHA256SUMS.txt`.", "",
         "**Gates** (`gates.json`; all parts pass).",
         f"- Part (a): the first two populations reproduce the cells of the scoring: {ga['gate_h1_cells']['compared']} H1 cells of `h1_cells.csv`, {ga['gate_h3_cells']['compared']} H3 cells of "
         f"`h3_cells.csv`, {ga['gate_h3_paired']['compared']} paired lines of `h3_paired.csv` and {ga['gate_h4_true_volume']['compared']} coverage cells of `h4_coverage.csv` (points and interval "
         f"ends; largest scaled difference {max(ga[k]['max_scaled_diff'] for k in ('gate_h1_cells', 'gate_h3_cells', 'gate_h3_paired', 'gate_h4_true_volume')):.1e}, which is the 12-digit rounding "
         f"of the item files of the scoring; no missing cell, no mismatch of a count or of a word). `mass_suspect` equals the union of the flags `atwater` and `cat_density` for "
         f"{ga['flags']['mass_suspect_equals_union_of_the_two_flags']} of {ga['flags']['objects']} objects; among the {ga['flags']['suspect_objects']} suspect objects "
         f"{ga['flags']['counts_among_suspect']['only_atwater']} carry only `atwater`, {ga['flags']['counts_among_suspect']['both']} both and "
         f"{ga['flags']['counts_among_suspect']['only_cat_density']} only `cat_density`, as amendment A3 states.",
         f"- Part (b): on the objects of stage K3 ({gb['population']['k3_objects_primary']} primary, {gb['population']['k3_objects_incl_suspect']} with the two of suspect weight) the C1 / T0 "
         f"cells in modes dsh, d and s (volume, mass, kcal E0, kcal E1; both mask sources, both sensors) equal `results/par_kcal/k3/dev_cells.csv`: {gb['gate_k3_cells']['compared']} cells, "
         f"points and interval ends, largest scaled difference {gb['gate_k3_cells']['max_scaled_diff']:.1e}.",
         f"- Part (c): the truth join gives {gc['truth_join']['dev27']} development objects, {gc['truth_join']['g2']} held-out objects of G2 and {gc['truth_join']['open_licence_counted_only']} "
         f"open-licence objects that are only counted; the true name equals the pool name for every row and the true volume equals the pool volume to "
         f"{gc['truth_join']['max_rel_diff_true_volume_vs_pool']:.1e}; the owner's arm C1 is joined for {gc['c1_join']['joined']} of {gc['c1_join']['scenes']} scenes (none could not be joined); "
         f"no arm missed an item ({gc['no_missed_item']['missed_items_in_all_arms']} missed). The frozen shipped call (`foodscan.main._price` with the chain's name and the mass volume of the "
         f"row) reproduces the chain's own mass for {gc['gate_reprice_chain_mass']['agree_no_footprint_height']} of {gc['gate_reprice_chain_mass']['rows_in_gate']} rows with `derive_ok` 1 and a "
         f"table-priced nutrition row (kcal for {gc['gate_reprice_chain_mass']['kcal_agree_with_footprint_and_height']}); the "
         f"{gc['gate_reprice_chain_mass']['rows_outside_the_gate']['total']} rows outside the gate are the rows named `food` priced by the generic nutrition "
         f"({', '.join(k + ' ' + str(v) for k, v in gc['gate_reprice_chain_mass']['rows_outside_the_gate']['arms_of_generic_rows'].items())}; LLM fallback "
         f"{gc['gate_reprice_chain_mass']['rows_outside_the_gate']['llm_fallback']}, crash rows "
         f"{gc['gate_reprice_chain_mass']['rows_outside_the_gate']['crash_rows']}); the function in mode s fed with the chain's name and volume equals the chain's mass on "
         f"{gc['gate_mode_s_equals_chain_on_carve_path']['agree']} of {gc['gate_mode_s_equals_chain_on_carve_path']['rows']} carve-path rows. The TEST-name guard would have refused the names "
         f"{', '.join('`' + n + '`' for n in gc['test_name_guard']['names_refused_without_lifting'])} (chain names on {gc['test_name_guard']['rows_with_a_refused_chain_name']} rows); it is lifted by "
         "the scorer's own context manager with the validated `FREEZE.json`, which is allowed now that section 5 has read the TEST foods, and no truth is involved in pricing a name.",
         "- Independent check: `results/par_kcal/scripts/k6_indep.py` (standard library only) recomputes every n, number of families, median, mean, 90th percentile and signed median of the cells "
         "files of the three parts from the item files, the points of the paired lines (the word is re-derived from the printed interval ends), the coverage counts and relations inside the item "
         "files: " + open(K6 / "indep_check.txt").read().split("independent check of results/par_kcal/k6: ")[1].split(" (cells")[0] + " (`indep_check.txt`). A copy of the files with three item values "
         "changed gives " + open(K6 / "indep_tamper_test.txt").read().split("checks, ")[1].split(" mismatches")[0] + " mismatches (`indep_tamper_test.txt`): the check can fail.", ""]
    # ------------------------------------------------------------------------------------------------------------------------------ (a)
    ap, aa, an_ = ac("H1", "primary", "G1+G2", "all"), ac("H1", "all_weighed", "G1+G2", "all"), ac("H1", "no_cat_density", "G1+G2", "all")
    cov_p, cov_a, cov_n = ac("H4", "primary", "G1+G2"), ac("H4", "all_weighed", "G1+G2"), ac("H4", "no_cat_density", "G1+G2")
    pk = {k: (ac("H1", "all_weighed", "G1+G2", k), ac("H1", "primary", "G1+G2", k), ac("H1", "no_cat_density", "G1+G2", k)) for k in ("pieces", "single", "solid")}
    flags_at = {}
    for r in AF:
        if r["atwater"] == "1" and r["cat_density"] == "0":
            flags_at[r["category"]] = flags_at.get(r["category"], 0) + 1
    flags_cd = {}
    for r in AF:
        if r["cat_density"] == "1":
            flags_cd[r["category"]] = flags_cd.get(r["category"], 0) + 1
    n_at_only = sum(flags_at.values())
    removed = [r for r in AF if r["mass_suspect"] == "1"]
    neg = sum(1 for r in removed if float(r["mass_signed"]) < 0)
    order_ip = [ac("H3", p, "G1+G2", "", "gt", "ip") for p in ("primary", "no_cat_density", "all_weighed")]
    order_v3 = [ac("H3", p, "G1+G2", "", "gt", "v3b") for p in ("primary", "no_cat_density", "all_weighed")]
    same_order = all(float(x[0]["median_ape"]) < float(x[1]["median_ape"]) < float(x[2]["median_ape"]) for x in (order_ip, order_v3))
    g2 = {p: ac("H1", p, "G2", "all") for p in ("all_weighed", "primary", "no_cat_density")}
    g1 = {p: ac("H1", p, "G1", "all") for p in ("all_weighed", "primary", "no_cat_density")}
    S += ["### 6.2 Part (a): the held-out mass with the density flag alone (after the look)", "",
          "Everything in this subsection is after the look. Amendment A3 notes that `mass_suspect` is the union of two audit flags and that `atwater` questions the sheet's kcal, not its weight. "
          "This part re-reads the mass lines of the scoring on three populations side by side: the **declared primary** line (no `mass_suspect` object), **all weighed objects**, and "
          "**no cat_density flag** (only the objects with the density flag are left out; objects with the `atwater` flag alone are kept). H1 is the mass at true volume (the function equals the "
          "shipped rule S, since no held-out name has a row), by shipped kind and per group G1, G2 and together; H3 is the mass with the owner's arm C1 at T0, ground-truth masks, each sensor; "
          "H4 is the coverage of the 80 % mass range at true volume. The first two populations are the lines of section 5, recomputed (gate above).", "",
          blocks("a_tables.md", TABLES_A), "",
          "#### Reading of part (a), after the look", "",
          f"Mass at true volume, G1 and G2 together, median APE: on all weighed objects {ci(aa)} ({an(aa)}); on the declared primary line {ci(ap)} ({an(ap)}), which is endpoint P1 of section 5; "
          f"with only the cat_density objects left out {ci(an_)} ({an(an_)}). The point estimate rises from the primary line to the third line by {f1(float(an_['median_ape']) - float(ap['median_ape']))} "
          f"points when the {n_at_only} objects that carry `atwater` alone are put back ({', '.join(f'{k} {v}' for k, v in sorted(flags_at.items()))}), and by a further "
          f"{f1(float(aa['median_ape']) - float(an_['median_ape']))} points when the {sum(flags_cd.values())} cat_density objects ({', '.join(f'{k} {v}' for k, v in sorted(flags_cd.items()))}) "
          f"follow. The lower ends of the intervals are {f1(ap['median_ape_lo'])}, {f1(an_['median_ape_lo'])} and {f1(aa['median_ape_lo'])} and the upper ends {f1(ap['median_ape_hi'])}, "
          f"{f1(an_['median_ape_hi'])} and {f1(aa['median_ape_hi'])}: the lines that keep the `atwater`-only objects have a much higher upper end. By group: G1 {ci(g1['all_weighed'])} on all weighed "
          f"objects against {ci(g1['primary'])} on the primary line and {ci(g1['no_cat_density'])} on the third line ({ni(g1['all_weighed'])}, {ni(g1['primary'])} and {ni(g1['no_cat_density'])} "
          f"objects); G2 {ci(g2['all_weighed'])} against {ci(g2['primary'])} and {ci(g2['no_cat_density'])} ({ni(g2['all_weighed'])}, {ni(g2['primary'])} and {ni(g2['no_cat_density'])} objects).", "",
          f"The flag acts through the shipped kind. Of the {len(removed)} objects the declared restriction removes, {ni(pk['pieces'][0]) - ni(pk['pieces'][1])} are of kind pieces and "
          f"{ni(pk['single'][0]) - ni(pk['single'][1])} of kind single; {neg} of the {len(removed)} have a negative signed error, the shipped rule's mass being too low (Table A5). The shipped rule's "
          f"median error at true volume is {ci(pk['pieces'][0])} for the kind pieces on all weighed objects ({an(pk['pieces'][0])}; the primary line keeps {ni(pk['pieces'][1])} of these "
          f"{ni(pk['pieces'][0])} objects, {ci(pk['pieces'][1])}, not assessed), {ci(pk['single'][0])} for the kind single ({ni(pk['single'][0])} objects; {ci(pk['single'][1])} on the primary "
          f"line) and {ci(pk['solid'][0])} for the kind solid ({an(pk['solid'][0])}, not assessed, unchanged by any restriction). The median of a kind hardly changes between the declared "
          f"primary line and the line with all weighed objects (pieces {f1(pk['pieces'][1]['median_ape'])} against {f1(pk['pieces'][0]['median_ape'])}, single "
          f"{f1(pk['single'][1]['median_ape'])} against {f1(pk['single'][0]['median_ape'])}), but the mix of kinds does: the declared primary line holds {ni(pk['pieces'][1])} objects of kind "
          f"pieces among {ni(ap)}, the line with all weighed objects {ni(pk['pieces'][0])} among {ni(aa)}. The difference between the lines is therefore mainly a difference in the "
          "share of the kind pieces, on which the shipped rule is far from the sheet weights; P1 should be read next to the other two lines.", "",
          f"Coverage of the 80 % mass range at true volume (half-width of the shipped rule, 0.260): all weighed objects {pc(cov_a)}, the declared primary line {pc(cov_p)} (endpoint P3), "
          f"no cat_density flag {pc(cov_n)}. The planner's expectation for P3 was 65 to 90 % (4.4): the declared line and the third line lie inside, the line with all weighed objects below "
          "65 %.", "",
          f"With the owner's arm C1 at T0 and ground-truth masks the median mass error of the function, G1 and G2 together, is at sensor ip {ci(order_ip[2])} on all weighed objects, "
          f"{ci(order_ip[0])} on the declared primary line and {ci(order_ip[1])} on the third line; at sensor v3b {ci(order_v3[2])}, {ci(order_v3[0])} and {ci(order_v3[1])} "
          + ("(the same order as at true volume: the declared line lowest, all weighed objects highest). " if same_order else "(the order of the lines differs from the one at true volume). ")
          + "What the flag changes, in plain words: the figure of P1 is the figure of the lowest of the three lines; with the twelve objects whose weights the `atwater` flag does not question "
          "put back, the shipped rule's median error at true volume and the share of true masses inside its range are worse, and the intervals are wider; the cat_density objects, three of 46, "
          "move the figures little.", ""]
    # ------------------------------------------------------------------------------------------------------------------------------ (b)
    po = gb["population"]
    k3w = {}
    for r in K3P:
        if r["block"].startswith("primary") and r["masks"] == "gt" and r["pair"] in ("1a", "1b"):
            k3w[(r["pair"], r["sensor"])] = r["word"]
    k3n = {r["n_items"] for r in K3P if r["block"].startswith("primary") and r["masks"] == "gt" and r["pair"] in ("1a", "1b")}
    bl = []
    for sensor in ("ip", "v3b"):
        v1a, v1p = bc("all_weighed", "gt", sensor, "vol_C1"), bc("primary", "gt", sensor, "vol_C1")
        v0a, v0p = bc("all_weighed", "gt", sensor, "vol_R0"), bc("primary", "gt", sensor, "vol_R0")
        m1a, m1p = bc("all_weighed", "gt", sensor, "mass_C1_dsh"), bc("primary", "gt", sensor, "mass_C1_dsh")
        m0a, m0p = bc("all_weighed", "gt", sensor, "mass_R0_s"), bc("primary", "gt", sensor, "mass_R0_s")
        k1p, k1a = bc("primary", "gt", sensor, "kcal_e0_C1_dsh"), bc("all_weighed", "gt", sensor, "kcal_e0_C1_dsh")
        k0p, k0a = bc("primary", "gt", sensor, "kcal_e0_R0_s"), bc("all_weighed", "gt", sensor, "kcal_e0_R0_s")
        pm_a, pm_p = bp("all_weighed", "gt", sensor, "M1"), bp("primary", "gt", sensor, "M1")
        pk_p, pk_a = bp("primary", "gt", sensor, "M2"), bp("all_weighed", "gt", sensor, "M2")
        bl.append(f"Ground-truth masks, sensor {sensor}. Volume, median APE: the owner's arm C1 {ci(v1a)} on all {ni(v1a)} weighed objects and {ci(v1p)} on the {ni(v1p)} primary ones; "
                  f"the shipped gate R0 {ci(v0a)} and {ci(v0p)}. Mass: the function in mode dsh on C1 {ci(m1a)} (all weighed objects) and {ci(m1p)} (declared primary); the shipped rule on the "
                  f"shipped gate's volume (mode s on R0) {ci(m0a)} and {ci(m0p)}. Paired, mass, function dsh on C1 minus mode s on R0 (negative = C1 lower): all weighed objects {dm(pm_a)}, "
                  f"{pm_a['word']}; declared primary {dm(pm_p)}, {pm_p['word']}. kcal E0, declared primary line first: {ci(k1p)} for the function on C1 against {ci(k0p)} for mode s on R0 "
                  f"(all weighed objects {ci(k1a)} against {ci(k0a)}); paired, declared primary {dm(pk_p)}, {pk_p['word']}; all weighed objects {dm(pk_a)}, {pk_a['word']}.")
    gtlines = [bp(l, "gt", s, p) for s in ("ip", "v3b") for p in ("M1", "M2") for l in ("primary", "all_weighed")]
    samlines = [bp(l, "sam", s, p) for s in ("ip", "v3b") for p in ("M1", "M2") for l in ("primary", "all_weighed")]
    ext = {(s, p): bp("primary", "gt", s, p) for s in ("ip", "v3b") for p in ("X1", "X2", "X3", "X4")}
    S += ["### 6.3 Part (b): the development table with the five restored DEV scenes (after the look)", "",
          "Everything in this subsection is after the look. Stage K3 measured the function on the 22 weighed development objects that had a scored round-1 row; MAIN restored five more DEV scenes "
          "after round 1 (kiwi, mango, melons, onion, strawberry: development objects of the table, not held out; section 4.5 asked for a separate labelled re-run). This part adds them, with "
          "the volume taken from the arm columns of MAIN's files `dev_arm_volumes.csv` and `dev_added_arm_volumes.csv` (rung B, capture T0, arms C1, C2 and R0). The population is the "
          f"{len(set(r['object'] for r in rd(K6 / 'b_items.csv')))} weighed development objects that are pool meshes of split train or val ({po['objects_in_universe_with_rows'] - po['mass_suspect_objects']} "
          f"primary, {po['mass_suspect_objects']} `mass_suspect`; {po['objects_without_kcal']} without a sheet kcal value), each priced with a table built without itself; ground-truth masks are "
          "the primary mask source, the chain's SAM masks the second (the SAM tables are in `b_tables.md`). The function is fed the arm's volume in modes dsh, d and s on C1, mode dsh on C2 and "
          "mode s on R0 (\"the shipped rule on the shipped gate's volume\"); the paired comparison is the function in mode dsh on C1 minus mode s on R0, for mass and for kcal E0, with two extra "
          "pairs that are not in the brief.", "",
          blocks("b_tables.md", TABLES_B), "",
          "#### Reading of part (b), after the look", "", *bl, "",
          f"Section 3 compared the function on the volume of the owner's arm with the shipped chain's own mass on its gate path on the {max(int(x) for x in k3n)} objects of that table (pairs 1a and 1b, "
          "ground-truth masks, capture T0): the lines read " + ", ".join(f"{p} at {s}: {w}" for (p, s), w in sorted(k3w.items())) + ". Mode s on R0 equals the chain's own mass whenever the gate "
          "takes the carve path, which it did for every weighed development item of round 1 at T0 (4.4); the gate path of the five restored scenes is not recorded in the files read here, so "
          "for them the equality is assumed, not checked. The comparison here is otherwise the same one, with the five restored objects added. "
          f"Over the {len(gtlines)} ground-truth lines (mass and kcal E0, two sensors, the declared primary line and the line with all weighed objects) the words are {wtxt(wc(gtlines))}; "
          f"with the chain's SAM masks the {len(samlines)} lines read {wtxt(wc(samlines))}. The point estimate of the function on C1 "
          f"is lower than that of mode s on R0 in {sum(1 for r in gtlines if float(r['diff_of_medians']) < 0)} of the {len(gtlines)} ground-truth lines. The extra lines show where the "
          f"difference comes from (declared primary line, ground-truth masks): mode dsh against mode s on the same C1 volume (the measured rows alone), mass {bp('primary', 'gt', 'ip', 'X3')['word']} "
          f"at ip and {bp('primary', 'gt', 'v3b', 'X3')['word']} at v3b, kcal E0 {bp('primary', 'gt', 'ip', 'X4')['word']} at ip and {bp('primary', 'gt', 'v3b', 'X4')['word']} at v3b; mode s on "
          f"C1 against mode s on R0 (the volume arm alone), mass {bp('primary', 'gt', 'ip', 'X1')['word']} at ip and {bp('primary', 'gt', 'v3b', 'X1')['word']} at v3b, kcal E0 "
          f"{bp('primary', 'gt', 'ip', 'X2')['word']} at ip and {bp('primary', 'gt', 'v3b', 'X2')['word']} at v3b. In plain words: with the five restored scenes the function on the owner's "
          f"arm has the lower point estimate than the shipped rule on the shipped gate in {sum(1 for r in gtlines if float(r['diff_of_medians']) < 0)} of the {len(gtlines)} ground-truth lines; "
          "the paired interval resolves it (BETTER) in: "
          + (", ".join(f"{'mass' if r['pair'] == 'M1' else 'kcal E0'} at {r['sensor']} ({'declared primary' if r['line'] == 'primary' else 'all weighed objects'})" for r in gtlines
                       if r["word"] == "BETTER") or "none")
          + ". These are exploratory readings of a table that was built from the same objects (each priced without itself), at object level, not at family level.", ""]
    # ------------------------------------------------------------------------------------------------------------------------------ (c)
    cn = gc["counts"]
    ex = [(cn[a]["exact"], a) for a in CHAIN_ARMS]
    pr = [(cn[a]["price"], a) for a in CHAIN_ARMS]
    exg2 = [(cn[a]["exact_G2"], a) for a in CHAIN_ARMS]
    exd = [(cn[a]["exact_DEV27"], a) for a in CHAIN_ARMS]
    names_txt = ", ".join(f"{a} {cn[a]['exact']} of {cn[a]['found']} ({f1(100 * cn[a]['exact'] / cn[a]['found'])} %)" for a in sorted(CHAIN_ARMS, key=lambda a: cn[a]["exact"]))
    price_txt = ", ".join(f"{a} {cn[a]['price']} ({f1(100 * cn[a]['price'] / cn[a]['found'])} %)" for a in sorted(CHAIN_ARMS, key=lambda a: cn[a]["price"]))
    for s_ in names_txt.split(", ") + price_txt.split(", "):
        CLAIMS.append(s_)

    def mrange(group, line, series):
        return rng([(float(cc(group, line, a, "all", series)["median_ape"]), a) for a in CHAIN_ARMS])

    p12 = {l: [cp("W46", l, a, "all", p) for a in CHAIN_ARMS for p in ("P1", "P2")] for l in ("all_weighed", "primary")}
    p34 = {l: [cp("W46", l, a, "all", p) for a in ("BASE", "SEG") for p in ("P3", "P4")] for l in ("all_weighed", "primary")}
    lower12 = {l: sum(1 for r in p12[l] if float(r["median_ape_A"]) < float(r["median_ape_B"])) for l in p12}
    lower34 = {l: sum(1 for r in p34[l] if float(r["median_ape_A"]) < float(r["median_ape_B"])) for l in p34}
    wrong = {}
    for sub in ("not_exact", "price_wrong"):
        for q in ("X1", "X2"):
            wrong[(sub, q)] = wc([cp("W46", l, a, sub, q) for l in ("all_weighed", "primary") for a in CHAIN_ARMS])
    chain_ex = {a: (cc("W46", "all_weighed", a, "exact", "chain|mass"), cc("W46", "all_weighed", a, "not_exact", "chain|mass"), cc("W46", "all_weighed", a, "price_wrong", "chain|mass"),
                    cc("W46", "primary", a, "exact", "chain|kcal"), cc("W46", "primary", a, "not_exact", "chain|kcal"), cc("W46", "primary", a, "price_wrong", "chain|kcal")) for a in CHAIN_ARMS}
    base_kc = [chain_ex["BASE"][3], chain_ex["BASE"][4], chain_ex["BASE"][5]]
    ru = gc["row_use"]
    extras_txt = ", ".join(a + " " + str(cn[a]["extras"]) for a in ARMS_ORDER)
    gate_carve = {cn[a]["gate_used"].get("carve", 0) for a in ARMS_ORDER}
    gate_plane = {cn[a]["gate_used"].get("plane_closing", 0) for a in ARMS_ORDER}
    assert len(gate_carve) == 1 and len(gate_plane) == 1, "the gate path counts differ between arms"
    gate_carve, gate_plane = gate_carve.pop(), gate_plane.pop()
    pq = p12["all_weighed"] + p12["primary"] + p34["all_weighed"] + p34["primary"]
    pq_words = wc(pq)
    x2w = wrong[("price_wrong", "X2")]
    c1v ={a: cc("W46", "all_weighed", a, "all", "c1|volume") for a in ("BASE", "SEG")}
    chv = {a: cc("W46", "all_weighed", a, "all", "chain|volume") for a in ("BASE", "SEG")}
    pb = {(a, p, l): cp("W46", l, a, "all", p) for a in ("BASE", "SEG") for p in ("P1", "P2", "P3", "P4") for l in ("all_weighed", "primary")}
    S += ["### 6.4 Part (c): the pipeline as it runs on the 51 DEV scenes (after the look)", "",
          "Everything in this subsection is after the look. MAIN's reference arms are the frozen chain run on the 51 DEV scenes of the EASY single-food set (`results/mf3d/arms/dev_items_for_par.csv`, "
          "507 rows, one food alone on a plate): BASE and CAP (the shipped chain at capture T0 and T2), SEG and FROZEN1 (MAIN's segmentation changes at T0 and T2), NAM8 (T2, 8B names), GTM_T0 "
          "and GTM_T2 (ground-truth masks and names) and ORN_T0 and ORN_T2 (oracle names); each row holds the chain's own name, reported volume, mass and kcal and the true name and volume, and no "
          "truth mass or kcal. The sheet weight and kcal are joined by `object`: 27 weighed development objects through the sanctioned loader, the 19 held-out meshes of G2 (new foods; their "
          "weights were read by the scoring of section 5) through the files of the scoring, and the 5 open-licence objects, which have no weight, only enter the name counts. For every arm, on "
          "the rows with role `scored`: the counts and the share of items whose chain name equals the true name (`exact`) and whose name is at the price level (`price`); the chain as it runs "
          "(`pred_mass_g` and `pred_kcal` against the sheet values, the volume error next to it, the gate path counts); the frozen function (`par_kcal_price.price_modes`, mode dsh with the shipped "
          "rule S for a name without a row, mode s) fed with the chain's NAME and (i) the chain's reported volume and (ii) for the arms that read T0 the owner's arm C1 at T0 of the same scene "
          "(masks sam, sensor ip, rung B), and the same with the TRUE name; paired lines, per arm, of the function minus the chain as it runs, and of the function on C1 minus the chain for BASE and "
          "SEG; the errors split by whether the name is exact. A development object is priced with a table built without itself (as in stage K3), a held-out object with the frozen table; "
          "the groups are the 46 weighed objects (W46), the 27 development objects and the 19 held-out ones. The two extra pairs X1 / X2 (the true name against the chain's name) and X3 / X4 "
          "(C1 against the own volume, with the chain's name) are not in the brief.", "",
          blocks("c_tables.md", TABLES_C), "",
          "#### Reading of part (c), after the look", "",
          f"**How often the chain names the food right.** On the 51 scenes the five arms that run the chain give the true name (exact) in {names_txt}; at the price level the names are right for "
          f"{price_txt}. The arms with ground-truth masks or oracle names have the true name in all 51 scenes by construction. On the held-out foods (G2, new foods) the chain names the food "
          f"right in {min(exg2)[0]} to {max(exg2)[0]} of {cn['BASE']['n_G2']} scenes ({min(exg2)[1]} the fewest), on the development objects in {min(exd)[0]} to {max(exd)[0]} of "
          f"{cn['BASE']['n_DEV27']} ({min(exd)[1]} the fewest). No arm missed an item (51 of 51 found in every arm), so the line in which a missed item counts as 100 % equals the first line; the "
          f"extras are {extras_txt}. The gate path was the carve path for {gate_carve} of 51 scenes and plane closing for {gate_plane} in every arm.", "",
          f"**The chain as it runs.** On all 46 weighed objects (line with all weighed objects) the chain's median mass APE is {mrange('W46', 'all_weighed', 'chain|mass')} over the five chain arms "
          f"and on the declared primary line {mrange('W46', 'primary', 'chain|mass')}; its median kcal E0 APE, declared primary line first, is {mrange('W46', 'primary', 'chain|kcal')} and on all "
          f"weighed objects {mrange('W46', 'all_weighed', 'chain|kcal')}; its median volume APE is {mrange('W46', 'all_weighed', 'chain|volume')}.", "",
          f"**What a wrong name costs.** In mass little: on all weighed objects the chain's median mass APE is {f1(chain_ex['BASE'][0]['median_ape'])} when the name is exact, "
          f"{f1(chain_ex['BASE'][1]['median_ape'])} when it differs and {f1(chain_ex['BASE'][2]['median_ape'])} when it is not at the price level for BASE, and the function with the true name "
          f"minus the function with the chain's name (extra pair X1, mass) reads {wtxt(wrong[('not_exact', 'X1')])} over the five chain arms and both lines on the items whose name differs, "
          f"and {wtxt(wrong[('price_wrong', 'X1')])} on the items whose name is not at the price level. In kcal a lot: for BASE the chain's median kcal E0 APE on the declared primary line is "
          f"{ci(base_kc[0])} when the name is exact, {ci(base_kc[1])} when it differs and {ci(base_kc[2])} when it is not at the price level; the function with the true name (X2, kcal E0) reads "
          f"{wtxt(wrong[('not_exact', 'X2')])} on the not exact items and {wtxt(wrong[('price_wrong', 'X2')])} on the items at a different price. The pattern is consistent with a wrong "
          "name moving the kcal per 100 g much more than the density that the mass rule takes. "
          f"The function found a table row for the chain's name in {ru['BASE']['chain_name_has_a_row']} of {ru['BASE']['weighed_items']} weighed BASE items "
          f"({ru['BASE']['row_of_the_true_food']} the row of the true food, {ru['BASE']['row_of_another_food']} the row of another food; {ru['BASE']['g2_with_a_row']} of them held-out items), "
          "so for the other items the function priced the chain's name by the shipped rule (Table C0b).", "",
          f"**What the frozen function changes, with the chain's own volume.** The function in mode dsh fed with the chain's name and the volume the arm reported has a point estimate of the median "
          f"APE below the chain as it runs in {lower12['all_weighed']} of the {len(p12['all_weighed'])} paired lines (P1 and P2, five chain arms) on the line with all weighed objects and in "
          f"{lower12['primary']} of {len(p12['primary'])} on the declared primary line; the words are {wtxt(wc(p12['all_weighed']))} (all weighed objects) and {wtxt(wc(p12['primary']))} (declared "
          f"primary). For BASE, mass: {dm(pb[('BASE', 'P1', 'all_weighed')])} ({pb[('BASE', 'P1', 'all_weighed')]['word']}), kcal E0: {dm(pb[('BASE', 'P2', 'primary')])} on the primary line "
          f"({pb[('BASE', 'P2', 'primary')]['word']}). In mode s the function reproduces the chain's own mass on every carve-path row (gate above); mode dsh differs from it through the measured "
          f"rows (the chain's name found one for {ru['BASE']['chain_name_has_a_row']} of {ru['BASE']['weighed_items']} BASE items), on the plane-closing path through the volume convention, "
          "and for a name `food` through the nutrition. By group, on the line with all weighed objects, the chain's median mass APE is "
          f"{rng([(float(cc('DEV27', 'all_weighed', a, 'all', 'chain|mass')['median_ape']), a) for a in CHAIN_ARMS])} over the five chain arms on the 27 development objects and "
          f"{rng([(float(cc('G2', 'all_weighed', a, 'all', 'chain|mass')['median_ape']), a) for a in CHAIN_ARMS])} on the 19 held-out foods; the function with the chain's name and the "
          f"arm's own volume (mode dsh) {rng([(float(cc('DEV27', 'all_weighed', a, 'all', 'f_chain_own_dsh_mass')['median_ape']), a) for a in CHAIN_ARMS])} and "
          f"{rng([(float(cc('G2', 'all_weighed', a, 'all', 'f_chain_own_dsh_mass')['median_ape']), a) for a in CHAIN_ARMS])} (Tables C1.3 to C1.6 of `c_tables.md`).", "",
          f"**With the owner's arm C1.** The owner's arm C1 at T0 (masks sam, sensor ip) has a median volume APE of {ci(c1v['BASE'])} against {ci(chv['BASE'])} for the chain's own volume at BASE "
          f"(SEG {ci(chv['SEG'])}). The function with the chain's name on C1 minus the chain as it runs, BASE: mass {dm(pb[('BASE', 'P3', 'all_weighed')])} on all weighed objects "
          f"({pb[('BASE', 'P3', 'all_weighed')]['word']}) and {dm(pb[('BASE', 'P3', 'primary')])} on the primary line ({pb[('BASE', 'P3', 'primary')]['word']}), kcal E0 "
          f"{dm(pb[('BASE', 'P4', 'primary')])} on the primary line ({pb[('BASE', 'P4', 'primary')]['word']}); SEG: mass {dm(pb[('SEG', 'P3', 'all_weighed')])} "
          f"({pb[('SEG', 'P3', 'all_weighed')]['word']}) on all weighed objects, kcal E0 {dm(pb[('SEG', 'P4', 'primary')])} on the primary line ({pb[('SEG', 'P4', 'primary')]['word']}). Of the "
          f"{len(p34['all_weighed'])} paired lines (BASE and SEG, mass and kcal E0) of each of the two lines the point estimate is lower for the function in {lower34['all_weighed']} on the "
          f"line with all weighed objects and in {lower34['primary']} on the declared primary line; the words are {wtxt(wc(p34['all_weighed']))} on the first and "
          f"{wtxt(wc(p34['primary']))} on the second.", "",
          f"**In plain words.** Over the {len(pq)} paired lines of the brief on the 46 weighed objects (P1 to P4, both lines) the words are {wtxt(pq_words)}"
          + (": no paired line of the brief resolves a better or a worse, " if not (pq_words['BETTER'] or pq_words['WORSE']) else ": the lines that resolve are marked in Tables C3.1 and C3.2, ")
          + f"with 46 weighed objects in 19 families and no multiplicity correction. The owner's volume has the lower volume error ({ci(c1v['BASE'])} against {ci(chv['BASE'])} for the chain's own "
          f"volume at BASE), and the mass and kcal lines move with it only within wide intervals. The cost that does resolve is the kcal cost of a name at another price: the function with the "
          f"true name is BETTER than with the chain's name in {x2w['BETTER']} of {sum(x2w.values())} lines on the items whose name is not at the price level.", ""]
    # ------------------------------------------------------------------------------------------------------------------------------ not verified
    S += ["### 6.5 What is not verified (after the look)", "",
          "Everything in this subsection is after the look.",
          "- All three analyses are made after the weights of G1, G2 and G3 were read; the choice of the three populations in (a) was made by amendment A3 after the objects that the flag removes were known. "
          "The lines are descriptions, not tests, and the order of the three lines in (a) is not a result about new foods until MAIN's sealed set is scored (A3 item 3).",
          "- Part (a) reads the flag as the pool records hold it; the `atwater` flag is a statement about the sheet's kcal, and no check of the weights of the twelve `atwater`-only objects was made here.",
          f"- Part (b): every object is priced with a table built without itself, leave-one-object-out ({gb['items']['C1_priced_from_a_row']} of {gb['items']['rows']} item rows were priced from a "
          "row of the object's own category built from the other objects of that category): this is a cross-validation at object level, not a held-out figure, and the 12 families (11 on the "
          "primary line) make the intervals wide. No multiplicity correction is applied to the paired lines.",
          "- Part (c): the arms are single runs of the chain, one per scene and arm (no repeated run, no noise estimate); the true name is the category of the scene and `exact` and `price` are MAIN's "
          "definitions, not this track's. The 46 weighed objects are 27 development objects (the table's own foods, each priced without itself) and 19 held-out foods with no row, so the two groups "
          "answer different questions and the pooled figures mix them; the groups are in `c_tables.md`. Most cells of the exact-name split have fewer than 5 families and are marked.",
          "- The function with the owner's arm C1 uses C1 of the chain's SAM masks at sensor ip for every arm that reads T0, also for the arms with ground-truth masks, whose own masks would give "
          "another C1 volume; these rows are descriptive.",
          f"- {gc['truth_join']['open_licence_counted_only']} open-licence scenes have no weight and are not scored; {gc['gate_reprice_chain_mass']['rows_outside_the_gate']['generic_nutrition']} rows named `food` "
          "are priced by the generic nutrition in the chain and in the function alike; the kcal truth is the sheet kcal, which is the dataset's FNDDS table times the weight (0.9), so every kcal figure "
          "is agreement with that table.",
          "- The reference-arm table has no container column: the plate or bowl status of the 51 scenes was not checked (the scope rule is plates only).",
          "- No range (80 % interval) is computed here; the half-widths of the freeze apply to the scoring of section 5 only. Nothing of this section is pushed; the item files carry sheet weights and "
          "kcal of MetaFood3D objects, whose licence terms must be checked before any push of this branch (public repository).", ""]
    return "\n".join(S) + "\n"


ARMS_ORDER = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")


def main():
    rc = "<results commit>"
    if "--results-commit" in sys.argv:
        rc = sys.argv[sys.argv.index("--results-commit") + 1]
    sec = section(rc)
    doc = DOC.read_text()
    if START in doc:
        a = doc.index(START)
        b = doc.index(END, a)
        doc = doc[:a] + doc[b:]
    i = doc.index(END)
    doc = doc[:i] + sec + "\n" + doc[i:]
    DOC.write_text(doc)
    (K6 / "section6_claims.txt").write_text("\n".join(sorted(set(CLAIMS))) + "\n")
    print(f"section 6 written: {len(sec.splitlines())} lines; {len(set(CLAIMS))} generated number strings")


if __name__ == "__main__":
    main()
