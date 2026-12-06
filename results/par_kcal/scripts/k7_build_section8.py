#!/usr/bin/env python3
"""Builds section 8 of docs/KCAL_STAGE.md (stage K7b) from a template, results/par_kcal/k7/tables_b.md, the planner's freeze text and the result files (standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_build_section8.py --template PATH --code-commit HASH --results-commit HASH
The template is prose with the placeholders {{TABLE:<id>}} (a table block of tables_b.md, copied verbatim, its heading lowered by two levels), {{FREEZE_TEXT}} (the file
/home/nate/data/foodseg_par/coord/kcal_freeze_v2.md, byte for byte: section 8.4), {{FILE:<name>}} (a file of results/par_kcal/k7/ in a code fence), {{F:<key>}} (a figure computed here from the
result files; every one of them is recomputed by k7_doccheck_b.py with its own code), {{CODE_COMMIT}} and {{RESULTS_COMMIT}}.  The section is inserted before '## Amendments' (or replaces
section 8 in place when it is already there).  Nothing else of the document is touched.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs" / "KCAL_STAGE.md"
K7 = WT / "results" / "par_kcal" / "k7"
CAND = WT / "results" / "par_kcal" / "v2_candidate"
V2 = WT / "results" / "par_kcal" / "v2"
FREEZE_TEXT = Path("/home/nate/data/foodseg_par/coord/kcal_freeze_v2.md")
ITEMS = Path("/home/nate/data/foodseg_par/kcal/k6/dev_items_for_par.csv")
START = "## 8. Version 2, developed after the look: names, the pipeline as it runs, and the freeze (stage K7b)"
END = "## Amendments\n"


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def f1(x):
    s = f"{float(x):.1f}"
    return "0.0" if s == "-0.0" else s


def blocks(text):
    L = text.split("\n")
    idx = [i for i, l in enumerate(L) if l.startswith("## ")]
    out = {}
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(L)
        blk = L[i:j]
        while blk and blk[-1] == "":
            blk.pop()
        m = re.match(r"## Table (\w+) \(", blk[0])
        if m:
            out[m.group(1)] = ["#### " + blk[0][3:]] + blk[1:]
    return out


def facts() -> dict:
    """The figures quoted in the prose, as strings, from the result files."""
    F = {}
    fx = json.loads((K7 / "b_facts.json").read_text())
    rule = json.loads((K7 / "b_names_rule.json").read_text())
    n1 = rd(K7 / "b_names_n1.csv")
    tot = {k: sum(int(r[k]) for r in n1) for k in ("items", "a_true", "a_other", "a_none", "ac_true", "ac_other", "ac_none", "guard_blocked", "c_adds_true", "c_adds_other")}
    for k, v in tot.items():
        F[f"n1_{k}"] = str(v)
    F["rule_not_resolved_items"], F["rule_not_resolved_pairs"] = str(rule["names_not_resolved_by_a_items"]), str(rule["names_not_resolved_by_a_distinct_pairs"])
    F["rule_right_items"], F["rule_wrong_items"] = str(rule["c_to_row_of_true_category_items"]), str(rule["c_to_row_of_another_category_items"])
    F["rule_right_pairs"], F["rule_wrong_pairs"] = str(rule["c_to_row_of_true_category_distinct_pairs"]), str(rule["c_to_row_of_another_category_distinct_pairs"])
    F["c_changes_items"] = str(tot["c_adds_true"] + tot["c_adds_other"])
    lo = lambda k: min(int(r[k]) for r in n1)  # noqa: E731
    hi = lambda k: max(int(r[k]) for r in n1)  # noqa: E731
    F["main_exact_range"], F["main_price_range"], F["main_both_range"] = f"{lo('main_exact')} to {hi('main_exact')}", f"{lo('main_price')} to {hi('main_price')}", f"{lo('main_both_judges_accept')} to {hi('main_both_judges_accept')}"
    F["a_true_range"] = f"{lo('a_true')} to {hi('a_true')}"
    n2 = rd(K7 / "b_names_n2.csv")
    c_names = [r for r in n2 if r["c_resolved"] == "1"]
    F["c_names"] = ", ".join(f"`{r['chain_name']}` ({r['n_items']} {'item' if r['n_items'] == '1' else 'items'}, true category {r['true_category']}, {'right' if r['ac_class'] == 'true' else 'wrong'})" for r in c_names)
    pairs = rd(K7 / "b_names_pairs.csv")
    oth = [p for p in pairs if p["a_class"] == "other"]
    F["a_other_names"] = "; ".join(f"`{p['chain_name']}` for {p['true_category']}" for p in oth)
    table = json.loads((CAND / "table.json").read_text())
    keys = set(table["rows"])
    items = [r for r in rd(ITEMS) if r["role"] == "scored" and r["arm"] == "BASE"]
    cats = sorted({r["category"] for r in items})
    F["categories_without_a_row"] = " and ".join(c for c in cats if c.lower() not in {table["rows"][k]["category"].lower().replace("_", " ") for k in keys} and c not in keys and c.rstrip("s") not in keys)
    F["n_true_categories"] = str(len(cats))
    # lines
    e = fx["expectation_mass_true_name_c1_BASE_W46"]
    F["true_c1_all_v1"], F["true_c1_all_v2"] = f1(e["all_weighed"]["version_1"]), f1(e["all_weighed"]["version_2"])
    F["true_c1_pri_v1"], F["true_c1_pri_v2"] = f1(e["primary"]["version_1"]), f1(e["primary"]["version_2"])
    F["true_c1_inside"] = "inside" if e["all_weighed"]["inside_12_to_15"] else "outside"
    kk = fx["expectation_kcal_E0_chain_name_change_W46"]
    k, k9 = kk["automatic_arms"], kk["all_nine_arms"]
    for line, tag in (("primary", "pri"), ("all_weighed", "all")):
        F[f"kcal_chg_{tag}"] = f1(k[line]["largest_abs_change_of_the_median_kcal_E0_APE"])
        F[f"kcal_chg_{tag}_arm"] = f"{k[line]['arm']}, {'own' if k[line]['volume'] == 'own' else 'C1'} volume"
        F[f"kcal_chg_{tag}_v1"], F[f"kcal_chg_{tag}_v2"] = f1(k[line]["version_1"]), f1(k[line]["version_2"])
        F[f"kcal_chg_{tag}_series"] = str(k[line]["series_compared"])
        F[f"kcal_ok_{tag}"] = "met" if k[line]["less_than_3_points"] else "not met"
        F[f"kcal9_chg_{tag}"] = f1(k9[line]["largest_abs_change_of_the_median_kcal_E0_APE"])
        F[f"kcal9_chg_{tag}_arm"] = f"{k9[line]['arm']}, {'own' if k9[line]['volume'] == 'own' else 'C1'} volume"
    m = fx["mass_chain_name_change_version_2_minus_version_1_W46"]["primary"]
    F["mass_up_arm"] = f"{m['largest_increase']['arm']}, {'own' if m['largest_increase']['volume'] == 'own' else 'C1'} volume"
    F["mass_up_v1"], F["mass_up_v2"], F["mass_up_chg"] = f1(m["largest_increase"]["version_1"]), f1(m["largest_increase"]["version_2"]), f1(m["largest_increase"]["change"])
    F["mass_down_arm"] = f"{m['largest_decrease']['arm']}, {'own' if m['largest_decrease']['volume'] == 'own' else 'C1'} volume"
    F["mass_down_v1"], F["mass_down_v2"], F["mass_down_chg"] = f1(m["largest_decrease"]["version_1"]), f1(m["largest_decrease"]["version_2"]), f1(abs(m["largest_decrease"]["change"]))
    F["mass_n_lower"], F["mass_n_higher"], F["mass_n_series"] = str(m["n_lower_with_version_2"]), str(m["n_higher_with_version_2"]), str(m["series_compared"])
    w = fx["words_c2_W46"]

    def wtxt(d):
        order = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")
        return ", ".join(f"{d['words'][x]} {x}" for x in order if x in d["words"])
    for pre in ("PA", "PB", "PC"):
        for line, tag in (("primary", "pri"), ("all_weighed", "all")):
            F[f"w_{pre}_{tag}_lines"], F[f"w_{pre}_{tag}"] = str(w[f"{pre}|{line}"]["lines"]), wtxt(w[f"{pre}|{line}"])
    def lines_not_nrd(pre, line):
        out = []
        for e in w[f"{pre}|{line}"]["not_no_resolvable_difference"]:
            parts = e.split("|")
            out.append(f"{parts[0]} {parts[2]} {parts[3]} {parts[4]} ({parts[-1]})")
        return ", ".join(out) or "none"
    for pre in ("PA", "PB"):
        F[f"w_{pre}_others_pri"], F[f"w_{pre}_others_all"] = lines_not_nrd(pre, "primary"), lines_not_nrd(pre, "all_weighed")
    wb = fx["words_b2_W46_gt"]
    for pre in ("B1", "B2", "B3"):
        F[f"w_{pre}_lines"], F[f"w_{pre}"] = str(wb[pre]["lines"]), wtxt(wb[pre])
    r = fx["range_mass_W46"]
    for line, lt in (("all_weighed", "all"), ("primary", "pri")):
        for sensor in ("ip", "v3b"):
            for ver, vt in (("V1L", "v1"), ("V2La", "v2")):
                x = r[f"{line}|{sensor}|{ver}"]
                F[f"rng_{lt}_{sensor}_{vt}"] = f"{x['n_covered']} of {x['n']} ({f1(x['share_percent'])} %)"
    g = json.loads((K7 / "gates_b.json").read_text())
    v = g["lines"]["v1f_vs_k6_c_cells"]
    F["g_v1f_cells"], F["g_v1f_notident"], F["g_v1f_max"] = str(v["cells_recomputed"]), str(v["values_not_textually_identical"]), f"{v['largest_scaled_difference']:.1e}"
    F["g_v1f_groups"] = ", ".join(f"{k} {n}" for k, n in sorted(v["not_identical_by_group"].items()))
    b = g["lines"]
    F["freeze_steps_rule"] = ", ".join(rule["steps_in_force"])
    F["g_truth_kcal"] = f"{b['truth']['max_relative_difference_kcal_vs_k6_items']:.1e}"
    assert b["truth"]["max_relative_difference_mass_and_volume_vs_k6_items"] == 0.0
    F["g_b2_cells"], F["g_b2_pairs"] = str(b["b2_vs_k6_b_cells"]["cells_recomputed"]), str(b["b2_vs_k6_b_paired"]["cells_recomputed"])
    F["g_label_u2"] = str(b["labels"]["labels_differ_from_the_u2_labels"])
    F["g_cells"], F["g_paired"] = str(b["c2_cells"]["cells"]), str(b["c2_cells"]["paired"])
    ind = (K7 / "indep_b.txt").read_text()
    t = (K7 / "indep_b_tamper.txt").read_text()
    m1, m2 = re.search(r"(\d+) checks, (\d+) mismatches", ind), re.search(r"(\d+) checks, (\d+) mismatches", t)
    F["indep_checks"], F["indep_mismatches"], F["tamper_mismatches"] = m1.group(1), m1.group(2), m2.group(2)
    pt = (K7 / "pytest_b.txt").read_text()
    F["pytest_passed"] = re.search(r"(\d+) passed", pt).group(1)
    if "batch" in g:
        bt = g["batch"]
        F["gb2_values"], F["gb2_max"] = str(bt["GB2_version_1_reproduces_h1_objects"]["values_compared"]), f"{bt['GB2_version_1_reproduces_h1_objects']['largest_scaled_difference']:.1e}"
        F["gb3_rows"] = str(bt["GB3_version_2_reproduces_price_v2"]["without_aliases"]["rows"])
        F["gb3_steps_alias"] = ", ".join(f"{k} {n}" for k, n in sorted(bt["GB3_version_2_reproduces_price_v2"]["with_aliases"]["resolve_steps"].items()))
        ac = bt["GB3_version_2_reproduces_price_v2"]["alias_cases"]["Meat_on_a_stick"]
        F["gb3_kind_name"], F["gb3_kind_row"] = ac["kind_of_the_name"], ac["kind_of_the_row_name"]
    fz = V2 / "FREEZE_V2.json"
    if fz.exists():
        rec = json.loads(fz.read_text())
        F["freeze_files"] = str(len(rec["files"]))
        F["freeze_clock"] = rec["clock"]["local"]
        F["freeze_modules"] = ", ".join(Path(x).name for x in rec["version_1_modules_imported"])
        F["freeze_steps"] = ", ".join(rec["steps_in_force"])
    return F


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--code-commit", required=True)
    ap.add_argument("--results-commit", required=True)
    ap.add_argument("--facts-commit", required=True)
    a = ap.parse_args(argv)
    blk = blocks((K7 / "tables_b.md").read_text())
    F = facts()
    tpl = Path(a.template).read_text().replace("{{CODE_COMMIT}}", a.code_commit).replace("{{RESULTS_COMMIT}}", a.results_commit).replace("{{FACTS_COMMIT}}", a.facts_commit)
    used = []

    def fill_table(m):
        used.append(m.group(1))
        return "\n".join(blk[m.group(1)]) + "\n\n"

    sec = re.sub(r"\{\{TABLE:(\w+)\}\}\n", fill_table, tpl)
    ft = FREEZE_TEXT.read_text()
    assert "{{FREEZE_TEXT}}\n" in sec
    sec = sec.replace("{{FREEZE_TEXT}}\n", ft.rstrip("\n") + "\n\n")
    sec = re.sub(r"\{\{FILE:([\w.]+)\}\}\n", lambda m: "```\n" + (K7 / m.group(1)).read_text().rstrip("\n") + "\n```\n\n", sec)
    sec = re.sub(r"\{\{F:(\w+)\}\}", lambda m: F[m.group(1)], sec)
    assert "{{" not in sec, "unfilled placeholder: " + sec[sec.index("{{"):sec.index("{{") + 40]
    assert sorted(used) == sorted(blk), f"table blocks used {sorted(used)} differ from the blocks of tables_b.md {sorted(blk)}"
    if not sec.endswith("\n\n"):
        sec = sec.rstrip("\n") + "\n\n"
    doc = DOC.read_text()
    assert doc.count(END) == 1, "'## Amendments' not found exactly once"
    if START in doc:
        a0 = doc.index(START)
        b0 = doc.index(END, a0)
        doc = doc[:a0] + sec + doc[b0:]
    else:
        b0 = doc.index(END)
        doc = doc[:b0] + sec + doc[b0:]
    DOC.write_text(doc)
    print(f"section 8 written: {len(sec.splitlines())} lines, {len(used)} table blocks, {len(F)} figures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
