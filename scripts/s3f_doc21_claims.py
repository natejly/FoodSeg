#!/usr/bin/env python3
"""The integer claims of docs/S3D_FIT.md section 2.1 (results/s3dfit/stage2/numcheck_claims_21.json), for the number check (tools.s3deasy_numcheck --claims).

Each claim's `value` is READ FROM THE TEXT of the section by a regular expression (one group per integer; the match must be unique), and its `doc` string is the matched text.  The number check then recomputes
the value from the committed file the claim names (a json path, a row count, a count with a condition) and requires the doc string to be in the document: a wrong integer in the text, or one put in the wrong place,
is caught by the check, not by this script.  Integers that the claims engine cannot compute (the numbers of HELD and FAILED verdicts, the 4140 TRUEfit rows, the cells with equal errors, the split of the mutants by file,
the picks per fold of the read-out run) are not claims; they are checked by pipeline/tests/test_s3f_doc21.py.

Run from the repository root:  python3 scripts/s3f_doc21_claims.py [DOC [OUT]]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

S2 = "stage2"
X = f"{S2}/readouts_a42/readouts_a42.json"
V = f"{S2}/fit_verdict.json"
PROC = f"{S2}/fit_procedures.csv"
GP = f"{S2}/readouts_a42/group_procedures.csv"
E0I = f"{S2}/readouts_a42/e0i_two_inputs.csv"
PC = f"{S2}/readouts_a42/e0i_per_cell.csv"
GATES = f"{S2}/fit_gates_run2.json"
MUT = "checks/mutants_s3f_readouts.json"
PRIMARY = {"masks": "gt", "rung": "B", "set": "all46", "pop": "all"}


def P(file, path):
    return {"file": file, "path": path}


def L(file, path):
    return {"file": file, "path": path, "agg": "len"}


def N(file, **where):
    return {"file": file, "agg": "nrows", "where": where} if where else {"file": file, "agg": "nrows"}


def MX(file, col, **where):
    return {"file": file, "agg": "max", "col": col, "where": where}


def CT(file, agg, col, thr, **where):
    key = {"count_gt": "gt", "count_lt": "lt", "count_le": "le"}[agg]
    return {"file": file, "agg": agg, "col": col, key: thr, "where": where}


def specs() -> list[tuple[str, str, list]]:
    s: list[tuple[str, str, list]] = [
        ("n_items", r"fitted volumes of the (\d+) DEV foods", [MX(PROC, "n_scenes", **PRIMARY)]),
        ("cells_run2", r"and the (\d+) cell files of run 2 \(stage2/run2_cells_manifest.csv\)", [N(f"{S2}/run2_cells_manifest.csv")]),
        ("cells_run2_b", r"recomputation from the (\d+) cell files of run 2 reproduces", [N(f"{S2}/run2_cells_manifest.csv")]),
        ("rows_run2", r"scored the (\d+) rows of run 2", [N(f"{S2}/fit_rows_run2.csv")]),
        ("rows_cand_input", r"(\d+) rows in all", [N(f"{S2}/fit_rows_run1.csv")]),
        ("rows_run1", r"scored the (\d+) rows of run 1 whole", [N(f"{S2}/fit_rows_run1.csv")]),
        ("cands_json", r"the scorer read stage2/candidates.json \(the (\d+) frozen candidates\)", [P(f"{S2}/candidates.json", "n_candidates")]),
        ("mutants", r"(\d+) of (\d+) deliberate defects were caught", [P(MUT, "n_caught"), P(MUT, "n_mutants")]),
        ("rec_rows", r"all (\d+) committed rows of E0i, R7 and R8", [P(X, "precheck/reconstruction/arms_compared")]),
        ("guard_pre", r"the guard replaces (\d+) views of R7 and (\d+) views of R8 of the (\d+) valid views of each \(in (\d+) and (\d+) cells\)",
         [P(X, "precheck/guard_counts/R7/views_replaced"), P(X, "precheck/guard_counts/R8/views_replaced"), P(X, "precheck/guard_counts/R7/usable_views"),
          P(X, "precheck/guard_counts/R7/cells_with_a_replaced_view"), P(X, "precheck/guard_counts/R8/cells_with_a_replaced_view")]),
        ("views", r"Of the (\d+) views of the 276 cells, (\d+) are not valid by the rule of A4 item 4 \((\d+) distinct meshes",
         [P(GATES, "run2/validity/n_views"), P(GATES, "run2/validity/n_invalid"), P(GATES, "run2/validity/n_invalid_distinct_meshes")]),
        ("guard_repro", r"reproduced the (\d+) rows of the scorer's own plain tables", [P(X, "guard/reproduces_the_scorers_tables/rows_compared")]),
        ("groups_part_c", r"the two groups hold (\d+) and (\d+) scenes", [P(X, "precheck/groups/inflating5/scenes"), P(X, "precheck/groups/others/scenes")]),
        ("v_cands", r"over the (\d+) candidates picked", [P(V, "n_candidates")]),
        ("v_folds", r"in all (\d+) folds \(its pick on all items", [L(V, "procedure_primary/chosen_per_fold")]),
        ("populations", r"(\d+) items of 20 mL and above, (\d+) items without the six flagged scenes of the earlier track \(the rows whose flagged mark is set\), and (\d+) items for both",
         [MX(PROC, "n_scenes", **{**PRIMARY, "pop": "ge20"}), MX(PROC, "n_scenes", **{**PRIMARY, "set": "without6"}), MX(PROC, "n_scenes", **{**PRIMARY, "set": "without6", "pop": "ge20"})]),
        ("groups_2a", r"edamame, (\d+) scenes in all; the other (\d+) categories hold (\d+) scenes",
         [P(X, "precheck/groups/inflating5/scenes"), L(X, "precheck/groups/others/categories"), P(X, "precheck/groups/others/scenes")]),
        ("group_folds", r"has (\d+) folds \((\d+) folds for the (\d+) scenes of 20 mL and above\)",
         [MX(GP, "folds", group="inflating5", masks="gt", rung="B", set="all_in_group", pop="all"), MX(GP, "folds", group="inflating5", masks="gt", rung="B", set="all_in_group", pop="ge20"),
          MX(GP, "n_scenes", group="inflating5", masks="gt", rung="B", set="all_in_group", pop="ge20")]),
        ("guard_2b", r"The guard replaces (\d+) of the (\d+) valid views of R7 \(in (\d+) cells\) and (\d+) of the (\d+) valid views of R8 \(in (\d+) cells\)",
         [P(X, "precheck/guard_counts/R7/views_replaced"), P(X, "precheck/guard_counts/R7/usable_views"), P(X, "precheck/guard_counts/R7/cells_with_a_replaced_view"),
          P(X, "precheck/guard_counts/R8/views_replaced"), P(X, "precheck/guard_counts/R8/usable_views"), P(X, "precheck/guard_counts/R8/cells_with_a_replaced_view")]),
        ("e0i_arms", r"for the (\d+) E0i arms \(5 compositions x 4 aggregates\)", [N(E0I, **PRIMARY)]),
        ("e0i_rows", r"e0i_two_inputs.csv, (\d+) rows", [N(E0I)]),
        ("percell_n", r"e0i_per_cell.csv, (\d+) cells of both sensors", [N(PC)]),
        ("percell_lt_gt", r"lower than run 1's in (\d+) of the 276 cells, higher in (\d+) of the 276 cells",
         [CT(PC, "count_lt", "ape_run2_minus_run1", 0), CT(PC, "count_gt", "ape_run2_minus_run1", 0)]),
        ("categories", r"46 items in (\d+) categories \(the (\d+) folds of the leave-one-category-out procedure\)", [MX(PROC, "folds", **PRIMARY), MX(PROC, "folds", **PRIMARY)]),
        ("candidates_limits", r"a verdict with one degree of freedom of selection \((\d+) candidates", [P(V, "n_candidates")]),
        ("groups_limits", r"The two groups of categories \((\d+) and (\d+) scenes\)", [P(X, "precheck/groups/inflating5/scenes"), P(X, "precheck/groups/others/scenes")]),
    ]
    # the descriptive paragraphs of Tables 2.1a to 2.1c: the counts of candidates by the side of 0 their paired differences lie on, and above the shipped gate
    for letter, ctx in (("a", "gt_B"), ("b", "gt_NP"), ("c", "sam_B")):
        f = f"{S2}/fit_table_{ctx}_all46_all.csv"
        gate = float(pd.read_csv(Path("results/s3dfit") / f).query("config == 'stock|stock'")["score"].iloc[0])
        for ref, base in (("the blend", "d_c1"), ("plane closing", "d_plane")):
            rx = (rf"Against {ref} \(Table 2\.1{letter}\), the interval of the paired difference lies wholly above 0 for (\d+) of the 18 candidates, wholly below 0 for (\d+) of the 18 and includes 0 for (\d+) of the 18; "
                  rf"a score below {ref} \(point estimate\) for (\d+) of the 18")
            s.append((f"{ctx}_{base}", rx, [CT(f, "count_gt", f"{base}_lo", 0, kind="candidate"), CT(f, "count_lt", f"{base}_hi", 0, kind="candidate"), None, CT(f, "count_lt", base, 0, kind="candidate")]))
        s.append((f"{ctx}_gate", rf"A score above the shipped gate \(Table 2\.1{letter}\): (\d+) of the 18 candidates", [CT(f, "count_gt", "score", gate, kind="candidate")]))
    # numbers written as words in the section 2.1.9
    for cid, rx, loc, val in (
        ("w_e2", r"E2 FAILED: the four pure V_mesh arms score", L(X, "expectations/E2_pure_v_mesh_above_15/scores"), 4),
        ("w_e3", r"the differences to C1 of the three pure V_close arms", L(X, "expectations/E3_pure_v_close_within_1_5_of_the_blend/differences_to_c1"), 3),
        ("w_e4", r"the differences to C2 of the nine blended candidates", L(X, "expectations/E4_blended_within_1_of_plane_closing/differences_to_c2"), 9),
        ("w_e5", r"E5 FAILED: the guard's effect on the four pure V_mesh arms", L(X, "expectations/E5_guard_improves_v_mesh_by_more_than_2/gains"), 4),
        ("w_e6", r"the guarded minus the unguarded score of the two pure V_close arms", L(X, "expectations/E6_guard_leaves_v_close_within_0_5/differences"), 2),
        ("w_e7", r"the lowest score of the nine pure candidates", L(X, "expectations/E7_five_categories_every_pure_arm_worse_than_plane_closing/scores"), 9),
        ("w_t1", r"the smallest of the (\d+) TRUE x FIT scores", L(X, "expectations/T1_true_x_fit_r7_v_mesh_below_5/all_true_x_fit_scores"), None),
    ):
        s.append((cid, rx, [{**loc, "_word_value": val}]))
    return s


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", ""))


def section(doc_text: str) -> str:
    i = doc_text.index("\n## 2.1 ") + 1
    j = doc_text.find("\n## ", i + 5)
    return normalise(doc_text[i:j if j != -1 else len(doc_text)])


def build(doc_path: Path) -> list[dict]:
    sec = section(doc_path.read_text())
    claims, errors = [], []
    for cid, rx, locs in specs():
        ms = list(re.finditer(rx, sec))
        if len(ms) != 1:
            errors.append(f"claim {cid}: the pattern matches {len(ms)} times in section 2.1 (it must match once): {rx}")
            continue
        m = ms[0]
        for k, loc in enumerate(locs):
            if loc is None:
                continue
            loc = dict(loc)
            word = loc.pop("_word_value", "absent")
            if word != "absent" and word is not None:
                value = word
            else:
                value = int(m.group(k + 1))
            claims.append({"id": cid if len(locs) == 1 else f"{cid}_{k + 1}", **loc, "value": value, "doc": m.group(0)})
    if errors:
        raise SystemExit("\n".join(errors))
    return claims


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    doc = Path(argv[0]) if argv else Path("docs/S3D_FIT.md")
    out = Path(argv[1]) if len(argv) > 1 else Path("results/s3dfit/stage2/numcheck_claims_21.json")
    claims = build(doc)
    out.write_text(json.dumps(claims, indent=1) + "\n")
    print(f"{len(claims)} integer claims written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
