"""voldial_test_section5: writes section 5 of docs/VOL_DIAL.md, the TEST scoring of the frozen arms (A7), from the committed files of the one TEST event.

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_section5 --doc docs/VOL_DIAL.md --write        # replaces / inserts section 5 before "## A. Amendments (dated)"
    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_section5 > /tmp/section5.md                      # prints it

Every table is produced from the files named above it (`results/voldial/test/arms.csv`, `comparisons.csv`, `statements.json`, `report.md`, `gates_before_scoring.json`, `dev_frozen_arms/arms.csv`, `dev_added/arms.csv`, `real_cells_arms.md`,
`posthoc_*.csv`, and for Table 5.8a the files of the independent check under `results/voldial/test/indep/`); a table is preceded by a machine-readable marker line (an HTML comment) that `tools.voldial_test_numcheck` reads.
The prose is written here by hand and verified by the number checker, which parses the written document, not this module.
Nothing is computed here: no estimate, no interval, no choice; the only arithmetic is a count of seeds (rows of `many_seeds_c1_r0.csv` whose interval excludes 0) in Table 5.8a.  The label "(primary)" of a comparison row
is printed for the rows that statements.json marks as the primary statement (b) (GT masks, rung B, capture T0), not from the column `primary` of comparisons.csv, which is true in all eight C1 - R0 rows.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

T = "results/voldial/test"
POP = {"all": "all items", "ge20": "20 mL and above"}
SENS = ("ip", "v3b")
T0_ARMS = ("C1", "C2", "C3", "C4", "C5", "R0", "R1")
RO_ARMS = ("R0", "RO_plane", "RO_BL075")
IN_SAMPLE = ("C1", "C4", "C5", "RO_BL075")      # picked by a rule on the DEV categories (A7 items 2 and 4): the DEV numbers of these arms are in-sample
ARM_HEAD = ["arm", "label", "items / categories", "score [95 %]", "median ip [95 %]", "median v3b [95 %]", "signed ip / v3b", "p90 ip / v3b", "mean ip / v3b", "G1", "G2 viol."]

# the one sentence about the two all-items rows of statement (b) that stands next to the registered verdicts wherever they are quoted (5.3, 5.4, 5.8 item 3); every number of it is bound to a file by a claim of tools.voldial_test_numcheck
EDGE = ("The two all-items rows of C1 - R0 (rung B, T0) are one borderline case, not a contrast between the mask sources: the exact bootstrap probability that the score difference is at or above 0 is 0.02513 with GT masks and 0.02501 with the chain's masks, "
        "against the tail of 0.025 that a 95 % interval leaves on each side (`results/voldial/test/indep/exact_comparisons.csv`), and a fresh run of 10 000 draws with another seed excludes 0 in about half of the seeds with both mask sources "
        "(98 of 200 further seeds with GT masks and 109 of 200 with the chain's masks; 6 of 20 and 7 of 20 in the first 20 seeds); the 20 mL and above rows are not borderline (their intervals include 0 in all 20 and all 200 seeds).")


def f1(x: float, signed: bool = False) -> str:
    return f"{x:+.1f}" if signed else f"{x:.1f}"


def ci(p: float, lo: float, hi: float, signed: bool = False) -> str:
    return f"{f1(p, signed)} [{f1(lo, signed)}, {f1(hi, signed)}]"


def table(head: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def marker(kind: str, **kw) -> str:
    return f"<!-- numcheck {kind} " + " ".join(f"{k}={v}" for k, v in kw.items()) + " -->"


def arm_cells(arms: pd.DataFrame, masks: str, rung: str, capture: str, pop: str, arm: str) -> list[str]:
    q = arms[(arms.masks == masks) & (arms.rung == rung) & (arms.capture == capture) & (arms["pop"] == pop) & (arms.arm == arm)]
    ip, v3 = q[q.sensor == "ip"].iloc[0], q[q.sensor == "v3b"].iloc[0]
    return [arm, str(ip.label).replace("|", "/"), f"{int(ip.n)} / {int(ip.n_categories)}", ci(ip.score, ip.score_lo, ip.score_hi),
            ci(ip.median_ape, ip.median_ape_lo, ip.median_ape_hi), ci(v3.median_ape, v3.median_ape_lo, v3.median_ape_hi),
            f"{f1(ip.signed_median, True)} / {f1(v3.signed_median, True)}", f"{f1(ip.p90_ape)} / {f1(v3.p90_ape)}", f"{f1(ip.mean_ape)} / {f1(v3.mean_ape)}",
            "yes" if bool(ip.g1) else "no", str(int(ip.g2_violations))]


def arms_block(arms: pd.DataFrame, relfile: str, masks: str, specs: list[tuple[str, str, str, str]]) -> str:
    """specs: (rung, capture, pop, arm) rows; a constant rung / capture / pop goes into the marker, a varying one becomes a column."""
    vary = {k: len({s[i] for s in specs}) > 1 for i, k in enumerate(("rung", "capture", "pop"))}
    head = [n for n, k in (("rung", "rung"), ("capture", "capture"), ("population", "pop")) if vary[k]] + ARM_HEAD
    params = {"file": relfile, "masks": masks}
    for i, k in enumerate(("rung", "capture", "pop")):
        if not vary[k]:
            params[k] = specs[0][i]
    rows = []
    for rung, cap, pop, arm in specs:
        pre = ([rung] if vary["rung"] else []) + ([cap] if vary["capture"] else []) + ([POP[pop]] if vary["pop"] else [])
        rows.append(pre + arm_cells(arms, masks, rung, cap, pop, arm))
    return marker("arms", **params) + "\n" + table(head, rows)


def primary_rows(stm: list[dict]) -> set[tuple[str, str]]:
    """(masks, population) of the primary statement (b) of A7 item 5: the records of statements.json with statement b and `primary` true (GT masks, rung B, capture T0)."""
    return {(s["masks"], s["pop"]) for s in stm if s["statement"] == "b" and s.get("primary")}


def is_primary(prim: set[tuple[str, str]], masks: str, rung: str, capture: str, pop: str, name: str) -> bool:
    """The label "(primary)" is printed only for the rows that ARE the primary statement (b): C1 - R0 at rung B and capture T0 in a (masks, population) that statements.json marks primary.
    The column `primary` of comparisons.csv is true in all eight C1 - R0 rows (also with the chain's masks and at rungs P and NP) and is not what the label means, so it is not used."""
    return name == "C1-R0" and rung == "B" and capture == "T0" and (masks, pop) in prim


def comp_cells(c: pd.DataFrame, masks: str, rung: str, capture: str, pop: str, name: str, prim: set[tuple[str, str]]) -> list[str]:
    r = c[(c.masks == masks) & (c.rung == rung) & (c.capture == capture) & (c["pop"] == pop) & (c.name == name)].iloc[0]
    star = "*" if (r.hi < 0 or r.lo > 0) else ""
    label = name.replace("-", " - ") + (" (primary)" if is_primary(prim, masks, rung, capture, pop, name) else "")
    return [label, ci(r["diff"], r.lo, r.hi, True) + star, ci(r.diff_ip, r.diff_ip_lo, r.diff_ip_hi, True), ci(r.diff_v3b, r.diff_v3b_lo, r.diff_v3b_hi, True)]


def comp_block(c: pd.DataFrame, arms: pd.DataFrame, relfile: str, masks: str, specs: list[tuple[str, str, str]], prim: set[tuple[str, str]]) -> str:
    """specs: (rung, pop, name) rows at T0; n items and n categories of a context are those of arms.csv."""
    vary = {k: len({s[i] for s in specs}) > 1 for i, k in enumerate(("rung", "pop"))}
    head = [n for n, k in (("rung", "rung"), ("population", "pop")) if vary[k]] + ["items / categories", "comparison", "difference of scores [95 %]", "ip median difference [95 %]", "v3b median difference [95 %]"]
    params = {"file": relfile, "arms": f"{T}/arms.csv", "statements": f"{T}/statements.json", "masks": masks, "capture": "T0"}
    for i, k in enumerate(("rung", "pop")):
        if not vary[k]:
            params[k] = specs[0][i]
    rows = []
    for rung, pop, name in specs:
        pre = ([rung] if vary["rung"] else []) + ([POP[pop]] if vary["pop"] else [])
        a = arms[(arms.masks == masks) & (arms.rung == rung) & (arms.capture == "T0") & (arms["pop"] == pop)].iloc[0]
        rows.append(pre + [f"{int(a.n)} / {int(a.n_categories)}"] + comp_cells(c, masks, rung, "T0", pop, name, prim))
    return marker("comparisons", **params) + "\n" + table(head, rows)


def dev_test_block(dev: pd.DataFrame, test: pd.DataFrame, masks: str, pop: str) -> str:
    specs = [("T0", a) for a in T0_ARMS] + [(cap, a) for cap in ("T2", "T6") for a in RO_ARMS]
    head = ["capture", "arm", "DEV basis", "DEV items / categories", "DEV score [95 %]", "DEV signed ip / v3b", "TEST items / categories", "TEST score [95 %]", "TEST signed ip / v3b"]
    rows = []
    for cap, arm in specs:
        d, t = arm_cells(dev, masks, "B", cap, pop, arm), arm_cells(test, masks, "B", cap, pop, arm)
        rows.append([cap, arm, "in-sample" if arm in IN_SAMPLE else "fixed", d[2], d[3], d[6], t[2], t[3], t[6]])
    return marker("devtest", dev="results/voldial/test/dev_frozen_arms/arms.csv", test=f"{T}/arms.csv", masks=masks, rung="B", pop=pop) + "\n" + table(head, rows)


def gates_table(g: dict) -> str:
    b = g["batches"]
    spec = [("cells in the lists (`inputs_check.json`)", "cells_in_inputs_check"), ("cell JSONs collected (rows of `_scenes.csv`)", "scenes_csv_rows"), ("scenes", "scenes"), ("categories", "categories_in_inputs_check"),
            ("cells in every scene", "cells_per_scene_min"), ("cell tags (groups of cells)", "celltags"), ("error cells", "n_error_cells"), ("missing cells", "missing_cells"), ("error groups", "error_groups"),
            ("TEST rows dropped by the collector", "test_rows_dropped"), ("unjoined scenes", "unjoined_scenes"), ("rows with a split mismatch", "split_mismatch_rows"),
            ("item rows collected", "n_items_collected"), ("item rows scored", "n_items_scored")]
    rows = [[lab, str(b["tst_gt"][k]), str(b["tst_sam"][k])] for lab, k in spec]
    rows += [["code commit in every cell", b["tst_gt"]["commit_values"][0], b["tst_sam"]["commit_values"][0]], ["harness in every cell", b["tst_gt"]["harness_values"][0], b["tst_sam"]["harness_values"][0]],
             ["knob set in every cell", b["tst_gt"]["knob_values"][0], b["tst_sam"]["knob_values"][0]], ["fingerprint_ok in every cell", b["tst_gt"]["fingerprint_ok_values"][0], b["tst_sam"]["fingerprint_ok_values"][0]],
             ["frozen_sha256 in every cell (first 12 characters)", b["tst_gt"]["frozen_sha256_values"][0][:12], b["tst_sam"]["frozen_sha256_values"][0][:12]]]
    return marker("gates", file=f"{T}/gates_before_scoring.json") + "\n" + table(["gate", "tst_gt (GT masks)", "tst_sam (the chain's masks)"], rows)


def statements_block(report_md: str) -> str:
    lines = report_md.splitlines()
    i = lines.index("## Statements (A7 item 5)")
    st = [ln for ln in lines[i + 1:] if ln.startswith("* (")]
    return marker("statements", file=f"{T}/report.md", json=f"{T}/statements.json") + "\n" + "\n".join(st)


def real_cells_blocks(md: str) -> tuple[str, str, str]:
    lines = md.splitlines()
    cap = next(ln for ln in lines if ln.startswith("Signed error in %"))
    tab = [ln for ln in lines if ln.startswith("|")]
    ident = [ln for ln in lines if ln.startswith("Identity of") or ln.startswith("C1, C2, C3 and R0 against")]
    f = f"{T}/real_cells_arms.md"
    return marker("verbatim", file=f) + "\n" + cap, marker("verbatim", file=f) + "\n" + "\n".join(tab), marker("verbatim", file=f) + "\n" + "\n".join(ident)


def posthoc_cat_block(cm: pd.DataFrame) -> str:
    head = ["category", "items", "C1 median APE ip / v3b", "C2 median APE ip / v3b", "R0 median APE ip / v3b", "C1 signed median ip / v3b", "C2 signed median ip / v3b", "R0 signed median ip / v3b"]
    rows = []
    for _, r in cm.iterrows():
        rows.append([r.category, str(int(r.n_items))] + [f"{f1(r[f'{a}_median_ape_ip'])} / {f1(r[f'{a}_median_ape_v3b'])}" for a in ("c1", "c2", "r0")]
                    + [f"{f1(r[f'{a}_signed_median_ip'], True)} / {f1(r[f'{a}_signed_median_v3b'], True)}" for a in ("c1", "c2", "r0")])
    return marker("posthoc_categories", file=f"{T}/posthoc_category_medians.csv") + "\n" + table(head, rows)


def posthoc_top_block(top: pd.DataFrame, ranking: str) -> str:
    head = ["rank", "scene", "object", "category", "true volume (mL)", "C1 APE ip / v3b", "C1 signed ip / v3b", "C1 absolute error (mL) ip / v3b", "C2 APE ip / v3b", "R0 APE ip / v3b"]
    rows = []
    for _, r in top[top.ranking == ranking].sort_values("rank").iterrows():
        rows.append([str(int(r["rank"])), r.scene, r.object, r.category, f1(r.true_vol_ml), f"{f1(r.c1_ape_ip)} / {f1(r.c1_ape_v3b)}", f"{f1(r.c1_signed_ip, True)} / {f1(r.c1_signed_v3b, True)}",
                     f"{f1(r.c1_abs_error_ml_ip)} / {f1(r.c1_abs_error_ml_v3b)}", f"{f1(r.c2_ape_ip)} / {f1(r.c2_ape_v3b)}", f"{f1(r.r0_ape_ip)} / {f1(r.r0_ape_v3b)}"])
    return marker("posthoc_top", file=f"{T}/posthoc_c1_largest_errors.csv", ranking=ranking) + "\n" + table(head, rows)


INDEP = f"{T}/indep"
MASK_LABEL = {"gt": "GT masks", "sam": "the chain's masks"}


def indep_block(comp: pd.DataFrame, arms: pd.DataFrame, ex: pd.DataFrame, sp: pd.DataFrame, many: pd.DataFrame) -> str:
    """Table 5.8a: for C1 - R0 (statement (b)), C1 - C2 (statement (c)) and C2 - R0 in the four contexts, rung B, capture T0: the committed interval (comparisons.csv), the seeds of the independent bootstrap
    whose 10 000-draw interval excludes 0 (comparisons_spread.csv: 20 seeds; many_seeds_c1_r0.csv: 200 further seeds, C1 - R0 only; the only arithmetic of this module is that count of rows),
    the exact probability that the difference is at or above 0 and the exact 95 % interval (exact_comparisons.csv)."""
    head = ["comparison", "masks", "population", "items / categories", "difference of scores [committed 95 %]", "20 seeds: intervals excluding 0", "200 further seeds: intervals excluding 0",
            "exact P(difference >= 0)", "exact 95 % interval (B = infinity)"]
    rows = []
    for name in ("C1-R0", "C1-C2", "C2-R0"):
        for masks in ("gt", "sam"):
            for pop in ("all", "ge20"):
                c = comp[(comp.masks == masks) & (comp.rung == "B") & (comp.capture == "T0") & (comp["pop"] == pop) & (comp.name == name)].iloc[0]
                a = arms[(arms.masks == masks) & (arms.rung == "B") & (arms.capture == "T0") & (arms["pop"] == pop)].iloc[0]
                e = ex[(ex.masks == masks) & (ex.rung == "B") & (ex["pop"] == pop) & (ex.name == name)].iloc[0]
                q = sp[(sp.masks == masks) & (sp.rung == "B") & (sp["pop"] == pop) & (sp.name == name)].iloc[0]
                if name == "C1-R0":
                    m = many[(many.masks == masks) & (many.rung == "B") & (many["pop"] == pop) & (many.name == name)]
                    more = f"{int(((m.hi < 0) | (m.lo > 0)).sum())} of {int(m.seed.nunique())}"
                else:
                    more = "not run"
                rows.append([name.replace("-", " - "), MASK_LABEL[masks], POP[pop], f"{int(a.n)} / {int(a.n_categories)}", f"{c['diff']:+.3f} [{c.lo:+.3f}, {c.hi:+.3f}]",
                             f"{int(q.seeds_excluding_0)} of {int(q.n_seeds)}", more, f"{e.P_diff_ge0:.5f}", f"[{e.exact_lo:+.3f}, {e.exact_hi:+.3f}]"])
    return marker("indep", exact=f"{INDEP}/exact_comparisons.csv", spread=f"{INDEP}/comparisons_spread.csv", seeds=f"{INDEP}/comparisons_seeds.csv", many=f"{INDEP}/many_seeds_c1_r0.csv",
                  comparisons=f"{T}/comparisons.csv", arms=f"{T}/arms.csv") + "\n" + table(head, rows)


def build(root: Path) -> str:
    d = root / T
    arms, comp = pd.read_csv(d / "arms.csv"), pd.read_csv(d / "comparisons.csv")
    dev, added = pd.read_csv(d / "dev_frozen_arms/arms.csv"), pd.read_csv(d / "dev_added/arms.csv")
    g = json.loads((d / "gates_before_scoring.json").read_text())
    report_md, real_md = (d / "report.md").read_text(), (d / "real_cells_arms.md").read_text()
    prim = primary_rows(json.loads((d / "statements.json").read_text()))
    cm, top = pd.read_csv(d / "posthoc_category_medians.csv"), pd.read_csv(d / "posthoc_c1_largest_errors.csv")
    ex, sp, many = (pd.read_csv(d / "indep" / f) for f in ("exact_comparisons.csv", "comparisons_spread.csv", "many_seeds_c1_r0.csv"))
    A = f"{T}/arms.csv"
    P: list[str] = []
    w = P.append

    w("## 5. TEST scoring of the frozen arms (A7): one event (written 2026-12-05 by the TEST scoring worker; the scorer ran once on the TEST rows and its output is committed unchanged; every number comes from a file under `results/voldial/test/` "
      "that is named where it is used; no arm, definition, population, item, option or seed was chosen, changed, dropped or added after a TEST row was read, and the scorer was not re-run on the TEST rows (for the window from 08:07 to 08:52 CST on 2026-12-05 "
      "that statement rests on the session's log and not on git: section 5.1); sections 5.8a and 5.9 are written after the scoring and are descriptive only; the text of 5.1, 5.3, 5.4 and 5.8 and the labels of Tables 5.3b and 5.5e were corrected after the independent check reported in 5.8a, and no number of the result was changed)")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, "
      "`results/voldial/test/gates_before_scoring.json`, `results/voldial/test/report.md`. The tables are written by `pipeline/tools/voldial_test_section5.py` from these files (Table 5.8a from the files of the independent check in "
      "`results/voldial/test/indep/`); the numbers of this section are checked by `pipeline/tools/voldial_test_numcheck.py` (output `results/voldial/test/numcheck_section5.json`).")

    # ------------------------------------------------------------------------------------------------ 5.1
    w("### 5.1 What was scored, and the gates")
    w("Sources: `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, `results/voldial/test/gates_before_scoring.json`, `results/voldial/test/export_check.json`.")
    w("**What was scored.** The 28 TEST scenes of `results/voldial/easy_split_v2.tsv`: one item each, 28 objects in the 11 TEST categories (among them the three re-drawn scenes s998010, s998019 and s998023). The 11 categories were not used for any choice of this track "
      "(section 0.2, A7 items 6 and 9); what \"held-out\" means here, and its limits, are in section 5.8. The arms, populations, endpoints, comparisons and statements are those of `results/voldial/frozen.json` (commit `9885bb87`, amendment A7), and nothing else. "
      "The one scoring run (`python3 -m tools.voldial_test_run score --split TEST`, B = 10 000, seed 20261206, categories as clusters) ran from 08:53:09 to 08:53:12 CST on 2026-12-05 (the time is in the message of commit `77e7ce37`) on the collected rows of the two TEST batches. "
      "It finished on its first run without a crash, so the scorer was not run again on the TEST rows and no definition, option, population or seed was changed after a TEST row was read (for the window between the scorer's last commit and the collection of the rows "
      "that rests on the session's log and not on git: see \"Order of events\" below). It printed 24 contexts and 0 empty contexts. "
      "In none of the 24 contexts was an item dropped for a missing F7 volume or a volume imputed with the stock volume (`contexts.json`: `n_dropped_missing_f7` 0, `counts` empty). The scorer's files are `arms.csv`, `comparisons.csv`, `statements.json`, `contexts.json`, "
      "`per_item.csv`, `meta.json` and `report.md` (the scorer's own rendering of the same tables), committed in `77e7ce37` as the scorer wrote them.")
    w("**Checks before the scoring.** `results/voldial/frozen.json` was byte-identical to its state in the freeze commit (the diff against `9885bb87` is empty; sha256 starting with `216ba49195b1`, the full hash is `frozen_sha256` in `meta.json`) and the scorer module "
      "`pipeline/eval/voldial_test.py` is the committed one (its sha256 is the one recorded in `results/voldial/test/mutants.json`, no uncommitted difference). Both batches met the gates of the hand-off (no error cell, no missing cell, the cell counts of "
      "`results/voldial/test/inputs/inputs_check.json`, no split mismatch); the values are in `gates_before_scoring.json`, which repeats the checks on the unchanged collected files (the items files have the sha256 of `meta.json`) and says when it was written "
      "(`checked_at` 09:41:10 CST); the first run of the same checks was made at 08:52 CST, before the scorer ran (that time is known from the session's log and the file times of the collected rows, not from a file of its own: see \"Order of events\" below):")
    w(gates_table(g))
    w("The chain's masks: the collector found 203 item rows in the 168 SAM-mask cells, 168 of them scored (every context has one scored item per scene and sensor; the scorer stops on a duplicate). The other 35 are chain detections that match no ground-truth item "
      "(`n_gt` = 0, in 5 of the 28 scenes; `gates_before_scoring.json`): they are not scored (`rows_unscored_or_dropped` 35 in `contexts.json`), are in no table, and nothing is imputed for them, so the tables of the chain's masks score the matched items and an extra detection costs nothing in them. "
      "Six of the scored SAM-mask rows carry the pipeline's item name `food`; the category of every row is the category of its scene "
      "(`category_check` in `contexts.json`: 672 rows, 28 scenes, 11 categories, 6 rows named food). At T0 the shipped gate used the carve in all 168 GT-mask cells (including those of rung NP, where the carve is forced, section 0.3) and in all 56 chain-mask cells "
      "(`gate_used` in `gates_before_scoring.json`), so R0 and R1 are the same estimate there.")
    w("**Independent recomputation of the point estimates.** For every context (GT masks and the chain's masks, rungs B, P and NP, captures T0, T2 and T6), population (all items, 20 mL and above), arm and sensor of `arms.csv`, the median APE, the signed median, the 90th percentile "
      "and the mean APE, and for every arm the score, were recomputed with numpy from the per-item export `results/voldial/test/test_arm_volumes.csv` (`pipeline/tools/voldial_test_export_check.py`): 1144 values, largest absolute difference 2.1e-14, no mismatch "
      "(`results/voldial/test/export_check.json`; the values include n). The export is written by the run tool with the scorer's own arm formulas and population rule, so those are not recomputed, and neither are the bootstrap intervals "
      "(the scorer's tests carry a brute-force oracle for them, `pipeline/tests/test_voldial_test.py`).")
    w("**Order of events: what git shows** (commit times, CST, 2026-12-05). The freeze `9885bb87` at 07:33:49 (A7 and `results/voldial/frozen.json`); the scorer's first commit `c2235a71` at 07:43:12; the TEST cells files `67a4433b` at 07:50:02; "
      "the scorer's last commit `6886ad12` at 08:07:24; the run tool's per-item export of the arm volumes `2ed70548` at 08:34:26; the scoring commit `77e7ce37` at 08:57:01. `9885bb87` is an ancestor of `67a4433b` and of `77e7ce37`, and `67a4433b` is an ancestor of `77e7ce37`. "
      "`results/voldial/frozen.json` is byte-identical to its state in the freeze commit; `pipeline/eval/voldial_test.py` was changed only by `c2235a71` (its first version) and `6886ad12`; when the independent check ran, no commit after `77e7ce37` had changed the scorer, the run tool, `results/voldial/frozen.json`, "
      "the split table `results/voldial/easy_split_v2.tsv` or a file the scorer wrote (`results/voldial/test/indep/order_of_events.json`, section 5.8a). "
      "The only commits after `77e7ce37` that touched a voldial path before the check are the write-up of this section and its checks: `d62695ad` at 09:16:23, `01b271e6` at 09:18:24 and `6689efcd` at 09:46:10.")
    w("**Order of events: what rests on the session's log, not on git.** One window cannot be shown by git: the one between the scorer's last commit `6886ad12` and the collection of the item rows. That commit adds the check that the category of a row is its scene's category "
      "(29 lines added and 1 deleted, the old signature of `score_items`, in `pipeline/eval/voldial_test.py`; no arm, population, statistic, bootstrap or statement code). It was made after both TEST batches had finished (done markers at 08:05:46 for tst_sam and 08:07:06 for tst_gt, file times) "
      "and before the item rows were collected (08:52:15 and 08:52:20, file times). That no TEST row was read in between, and the time of the first run of the gate checks (08:52), rest on the session's log (the shared coordination log, outside the repository: "
      "its entries of 07:34 CST, written before any TEST list, scan, cell or row was opened, and of 08:49 CST, which says that no TEST row was opened or scored) and on those file times, not on git; `gates_before_scoring.json` is a later repetition of the checks "
      "(`checked_at` 09:41:10 CST) and says so in its note. The headings of the two log entries and the file times are recorded in `results/voldial/test/indep/order_of_events.json`.")

    # ------------------------------------------------------------------------------------------------ 5.2
    w("### 5.2 The TEST table at the standard capture (T0)")
    w("Sources: `results/voldial/test/arms.csv`.")
    w("Rung B, capture T0, both sensors (ip = iphone_v2, v3b = lidar_v3b); the five claim arms C1 to C5 and the references R0 and R1 (A7 item 4). Terms (section 0.3 of this file): rung B = the scan's exported poses with the shipped pose refinement and the scan's own depth, "
      "P = ground-truth poses, NP = ground-truth poses and noise-free depth with the carve forced (the two sensors give identical values at NP by construction); T0 = the stock capture (24 frames), T2 = T0 plus 8 low frames (32 frames), T6 = 64 frames of complete coverage. "
      "\"20 mL and above\" is by true volume: the four items below 20 mL are two bell pepper items (s998013, s998014) and both shrimp items (s998062, s998063), so that population has 24 items in 10 categories and no shrimp. "
      "The score is the larger of the two sensors' median APE (the interval of a score is the percentile interval of the "
      "per-replicate larger median); then the per-sensor medians of the APE with their intervals, the signed medians (V - V_true over V_true, in %), the 90th percentile and the mean of the APE; G1 = the signed median within +-2 % under both sensors (yes = met); "
      "G2 viol. = the number of (sensor, category) pairs whose median APE under R0 (same context) was below 10 % and ends above 15 % under the arm (printed and overridden by A7 item 3). Every interval is a 95 % percentile interval of the category-clustered bootstrap "
      "(B = 10 000; 11 clusters for all items, 10 for 20 mL and above), with the same draws for every arm, sensor and statistic. The column `items / categories` gives n items and n categories of every row (`arms.csv`: `n`, `n_categories`). "
      "The intervals of the signed medians, the 90th percentiles and the means are in `arms.csv` (`signed_median_lo`, `signed_median_hi`, and so on) and are not printed in the tables; the intervals of the signed medians of C1 and C2 include 0 in all eight rows "
      "(four contexts, two sensors), those of R0 in four of the eight (they exclude 0 for iphone_v2 in all four contexts). "
      "The four tables are the four contexts of statement (a): GT masks (the target of 0.1) and the chain's masks (the pipeline as it runs), all items and 20 mL and above.")
    for i, (masks, pop, cap) in enumerate((("gt", "all", "GT masks, all items: 28 items in 28 scenes and 11 categories"), ("gt", "ge20", "GT masks, 20 mL and above: 24 items in 24 scenes and 10 categories"),
                                           ("sam", "all", "the chain's masks, all items: 28 items in 28 scenes and 11 categories"), ("sam", "ge20", "the chain's masks, 20 mL and above: 24 items in 24 scenes and 10 categories"))):
        w(f"**Table 5.2{'abcd'[i]}.** TEST, rung B, capture T0, {cap} (`results/voldial/test/arms.csv`).")
        w(arms_block(arms, A, masks, [("B", "T0", pop, a) for a in T0_ARMS]))

    # ------------------------------------------------------------------------------------------------ 5.3
    w("### 5.3 The six paired comparisons at T0")
    w("Sources: `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`.")
    w("Differences of scores, first minus second, on the same items with the same draws; a negative difference means the first arm has the smaller score; `*` after the interval of the score difference means that it excludes 0 (the per-sensor intervals carry no star; "
      "those that exclude 0 are listed below the tables). The per-sensor differences of the medians are printed next to the score difference as read-outs (A7, worker's reading item 3). Rung B, capture T0; "
      "all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories). The label \"(primary)\" is printed only for the two rows that are the primary statement (b) of A7 item 5, C1 - R0 with GT masks at rung B "
      "(`results/voldial/test/statements.json`: `primary` true for both populations); the column `primary` of `comparisons.csv` is true in all eight C1 - R0 rows (both mask sources, rungs B, P and NP) and is not what the label means here.")
    names = ("C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1")
    w("**Table 5.3a.** TEST, GT masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "gt", [("B", p, n) for p in ("all", "ge20") for n in names], prim))
    w("**Table 5.3b.** TEST, the chain's masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "sam", [("B", p, n) for p in ("all", "ge20") for n in names], prim))
    w("`comparisons.csv` holds 48 score-difference intervals (8 contexts x 6 comparisons: rungs B, P and NP with GT masks and rung B with the chain's masks, at T0, both populations; 24 of them are in Tables 5.3a and b, the other 24 in Table 5.5e). "
      "A7 declares C1 - R0 as the statement (b) in four rows (GT masks and the chain's masks, all items and 20 mL and above, rung B); the other 44 are read-outs, and the counts that follow describe the file, they are not a correction for multiple looks. "
      "As committed, the interval of C1 - R0 with the chain's masks, rung B, all items (28 items in 11 categories) excludes 0 (-6.7 [-10.3, -0.1]; the upper end is -0.146 in `comparisons.csv`) and the interval of C1 - R0 with GT masks, rung B, all items "
      "(28 items in 11 categories) includes 0 (the upper end is +0.066); no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts. "
      "Among the per-sensor differences of the medians (`diff_ip_lo`, `diff_ip_hi`), 4 of 48 intervals exclude 0 for iphone_v2 and none for lidar_v3b; "
      "the four are C1 - R0 with GT masks (all items, and 20 mL and above), C1 - R0 with the chain's masks (all items) and C2 - R0 with GT masks (all items), all at rung B.")
    w(EDGE + " The registered verdicts stand as committed; Table 5.8a gives these numbers for C1 - R0, C1 - C2 and C2 - R0 in the four contexts.")

    # ------------------------------------------------------------------------------------------------ 5.4
    w("### 5.4 The statements (a), (b) and (c), as the scorer printed them")
    w("Sources: `results/voldial/test/statements.json`, `results/voldial/test/report.md`.")
    w("The lines are copied from `report.md` (the scorer's own printing of `statements.json`, the machine-readable form); the statements are A7 item 5 as `results/voldial/frozen.json` fixes them: (a) the target of 0.1 for C1 with GT masks: \"met\" when the median is at most 5 % "
      "and the signed median is within +-2 % under both sensors, \"met with confidence\" when the upper end of the interval of the score is also at most 5 %, otherwise \"not met\"; the same statement for C1 with the chain's masks, labelled \"the pipeline as it runs\"; "
      "(b) \"C1 is better than the shipped gate at the standard capture on held-out categories\" is not stated unless the interval of the score difference C1 - R0 excludes 0 on the improving side, the primary statement being the one with GT masks; "
      "(c) no statement of the form \"C1 is better than C2\" (or the reverse) unless the interval of their difference excludes 0. Every statement is printed for rung B, capture T0, all items (28 items in 28 scenes and 11 categories) "
      "and 20 mL and above (24 items in 24 scenes and 10 categories). For (b), \"does not hold\" is the scorer's label for: the statement is not made because the interval of C1 - R0 includes 0; it is not a finding that C1 is no better than R0.")
    w(statements_block(report_md))
    w("Read as printed: (a) is \"not met\" in all four rows; (b) \"does not hold\" with GT masks for both populations (the primary statement) and with the chain's masks for 20 mL and above, and \"holds\" with the chain's masks for all items only; (c) is \"no statement\" in all four rows. "
      "These are the registered verdicts and they stand as committed. " + EDGE)

    # ------------------------------------------------------------------------------------------------ 5.5
    w("### 5.5 Read-outs without a claim (T2 and T6; rungs P and NP)")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`.")
    w("No T2 or T6 arm is a claim arm (A7 item 1; the worker's reading of A7 says what the declared procedure returns there), no paired comparison is declared for them and none is made here. **T2 and T6, rung B:** R0 and the two read-outs RO_plane "
      "(`plane|stock`) and RO_BL075 (`BL|w0.75`), each on the rows of its own capture.")
    for i, (masks, cap) in enumerate((("gt", "GT masks"), ("sam", "the chain's masks"))):
        w(f"**Table 5.5{'ab'[i]}.** TEST, {cap}, rung B, capture T2 and T6, all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories) (`results/voldial/test/arms.csv`).")
        w(arms_block(arms, A, masks, [("B", c, p, a) for p in ("all", "ge20") for c in ("T2", "T6") for a in RO_ARMS]))
    w("**Rungs P and NP (GT masks):** the arms of A7 item 4 at T0, then the read-outs at T2 and T6, then the six comparisons at T0; at rung NP the iphone_v2 and lidar_v3b columns are equal by construction.")
    w("**Table 5.5c.** TEST, GT masks, rungs P and NP, capture T0, all items and 20 mL and above (`results/voldial/test/arms.csv`).")
    w(arms_block(arms, A, "gt", [(r, "T0", p, a) for r in ("P", "NP") for p in ("all", "ge20") for a in T0_ARMS]))
    w("**Table 5.5d.** TEST, GT masks, rungs P and NP, capture T2 and T6, all items and 20 mL and above (`results/voldial/test/arms.csv`).")
    w(arms_block(arms, A, "gt", [(r, c, p, a) for r in ("P", "NP") for p in ("all", "ge20") for c in ("T2", "T6") for a in RO_ARMS]))
    w("**Table 5.5e.** TEST, GT masks, rungs P and NP, capture T0, the six comparisons (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "gt", [(r, p, n) for r in ("P", "NP") for p in ("all", "ge20") for n in names], prim))

    # ------------------------------------------------------------------------------------------------ 5.6
    w("### 5.6 DEV next to TEST, and the five DEV scenes added after the freeze")
    w("Sources: `results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`, `results/voldial/test/dev_added/arms.csv`, `results/voldial/round2a/tables/ranked_all.csv`, `results/voldial/round1/r1_items.csv`.")
    w("DEV = the 46 DEV scenes in 21 categories of rounds 1 to 2b, scored by the same scorer with `--split DEV` (`results/voldial/test/dev_frozen_arms.md`, table file `results/voldial/test/dev_frozen_arms/arms.csv`). "
      "The scorer's identity gate on DEV (`results/voldial/test/identity_dev.json`) compares 28 of its tables with committed round tables (12 required, 16 informative) and they agree to 1e-14; the other DEV rows below are produced by the same code and have no committed counterpart. "
      "A7 fixed every arm before any TEST row was read, but not on the same footing: C1 is the owner's choice with the weight picked by the rule of section 0.7 on the DEV categories, and C4 and C5 are the round-2b rule picks, so their DEV numbers (and those of RO_BL075, "
      "the same weight at T2 and T6) are in-sample (column `DEV basis`); C2 is the planner's proposal before the owner's decision, C3 is the blend with the smallest worst-case error on the four real cells (A7 item 4), and R0 and R1 are the shipped estimators. "
      "The number A7 item 3 states for C1 under leave-one-category-out on DEV is 8.5 [5.1, 14.8] and its in-sample value is 7.0 [4.9, 14.8] (`results/voldial/round2a/tables/ranked_all.csv`: `loco_score`, `insample_score`). "
      "Rung B, GT masks and the chain's masks; the interval of every score is the 95 % percentile interval of the category-clustered bootstrap of its own set (21 or 18 clusters on DEV, 11 or 10 on TEST). The tables show the score with its interval and the signed medians "
      "(ip / v3b); per-sensor medians, p90, mean and G1 / G2 of both sets are in `dev_frozen_arms.md` and `report.md`.")
    for i, (masks, pop, cap) in enumerate((("gt", "all", "GT masks, all items"), ("gt", "ge20", "GT masks, 20 mL and above"), ("sam", "all", "the chain's masks, all items"), ("sam", "ge20", "the chain's masks, 20 mL and above"))):
        w(f"**Table 5.6{'abcd'[i]}.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, {cap} (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).")
        w(dev_test_block(dev, arms, masks, pop))
    w("**DEV scenes added after the freeze** (A7 item 7; they enter no choice): the five DEV scenes restored by the re-draw, s998044 kiwi, s998050 mango, s998053 melons, s998054 onion and s998064 strawberry, run under the arms of A7 item 4 after the freeze commit "
      "(`results/voldial/test/dev_added/arms.csv`, `results/voldial/test/dev_added/report.md`). They are 5 items in 5 categories (4 items in 4 categories for 20 mL and above), so an interval is a cluster bootstrap over five clusters and is wide. "
      "Only mango is a category that rounds 1 to 2b did not have (A7 item 7); kiwi, melons, onion and strawberry already had two DEV scenes each among the 46 (`results/voldial/round1/r1_items.csv`), so four of the five scenes are new objects of known categories. "
      "The 20 mL and above contexts and the other captures and rungs are in `dev_added/report.md`.")
    for i, (masks, cap) in enumerate((("gt", "GT masks"), ("sam", "the chain's masks"))):
        w(f"**Table 5.6{'ef'[i]}.** DEV scenes added after the freeze, {cap}, rung B, capture T0, all items: 5 items in 5 categories (`results/voldial/test/dev_added/arms.csv`).")
        w(arms_block(added, f"{T}/dev_added/arms.csv", masks, [("B", "T0", "all", a) for a in T0_ARMS]))

    # ------------------------------------------------------------------------------------------------ 5.7
    w("### 5.7 The four real cells under every arm")
    w("Sources: `results/voldial/test/real_cells_arms.md`.")
    c1, c2, c3 = real_cells_blocks(real_md)
    w(c1)
    w(c2)
    w(c3)
    w("G3 = each of the four real cells not worse than the shipped gate by more than 2 points of APE against the weighed truth (`results/voldial/frozen.json`, `guards`); it is printed for every arm and, like G1 and G2, overridden for the arms of A7 by the owner's decision "
      "(A7 item 3): the column `G3` reads `fail` for every arm except R0 and R1.")

    # ------------------------------------------------------------------------------------------------ 5.8
    w("### 5.8 What the result does and does not show")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/dev_frozen_arms/arms.csv`, `results/mf3d/mesh_exposure.tsv`, "
      "`results/voldial/test/indep/exact_comparisons.csv`.")
    w("In the words of A7 item 9: the TEST objects are scanned by the same simulator as the DEV objects. TEST can confirm, on food categories never used for a choice, the size of each arm's error and its difference to the shipped gate under the simulator's capture and noise model. "
      "It cannot show which estimator is right on real food at the owner's real standard capture: that is the question of the weighed session (`docs/REAL_SESSION_PREREG.md`), where the arms of A7 item 4 are added as descriptive secondary arms by a dated amendment before the first scan.")
    w("**The limits of \"held-out\".** TEST is held out at the level of food categories and of the choices of this track (section 0.2): no round chose anything from these 11 categories. It is not held out in the sense of unseen assets: section 0.10 lists \"simulated scans of assets "
      "that development has used\" among the limits, and `docs/MF3D_SINGLE.md` calls the meshes development-exposed. Of the 28 TEST objects, 27 are listed in `results/mf3d/mesh_exposure.tsv`. Of those 27, 18 were used as an item in at least one of the three earlier scene sets that were built "
      "(`in_dev21`, the older development set of 21 plates; `in_val95`, the validation set of 95 scenes; `in_sealed285`, the first sealed set), and 26 if the train development plan is counted as well "
      "(`in_train150_plan`, the 150 train scenes planned in `results/traindev/selection.json`, on which `docs/TRAIN_DEV.md` records that no pipeline arm had been run); 8 of the 27 are in the plan only. "
      "The constants of the shared pipeline (for example `UNDERSIDE_K` 0.20 and `CARVE_SHELL_MM` 0.7) were fitted on MF3D development data (`docs/STATE_OF_WORK.md`, its list of constants fitted on the data they are evaluated on).")
    w("What the numbers of sections 5.2 to 5.6 say under that reading (nothing is chosen or recommended here):")
    w("1. *Size of the error.* At T0 with GT masks the score of C1 is 10.2 [6.7, 20.3] over all 28 items in 11 categories and 7.5 [6.7, 17.9] for 20 mL and above (24 items in 10 categories) (`arms.csv`); with the chain's masks 9.3 [7.1, 19.6] and 8.0 [7.0, 18.9]. "
      "The shipped gate R0 scores 17.1 [8.9, 30.1] and 16.6 [7.4, 25.8] with GT masks, 16.0 [8.3, 30.9] and 15.6 [7.9, 27.7] with the chain's masks (`arms.csv`).")
    w("2. *The target of 0.1* (statement (a)) is not met by C1 in any of the four rows (`statements.json`). The signed medians of C1 at T0 with GT masks are positive as point estimates under both sensors (+10.2 [-4.3, +20.3] and +6.1 [-6.7, +13.0] over all items, `arms.csv`) "
      "and their intervals include 0; G1 is a rule on the point estimates and is not met by C1 in the TEST table with GT masks. The iphone_v2 signed median of R0 over all items is +17.1 [8.9, 30.1], an interval that excludes 0 (as in the other three contexts).")
    w("3. *Difference to the shipped gate* (statement (b), `comparisons.csv`): with GT masks the interval of C1 - R0 includes 0, for all items (28 items in 11 categories: -6.8 [-10.3, +0.1]) and for 20 mL and above (24 items in 10 categories: -9.1 [-10.3, +1.0]), "
      "so statement (b) is not made on TEST with GT masks (the scorer prints \"does not hold\"); the upper end for all items is +0.066. With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1]) and includes 0 for 20 mL and above (-7.6 [-10.2, +1.1]). "
      "These are the intervals as the scorer printed them and as A7 fixed the statements, and the registered verdicts stand. " + EDGE + " *Plain reading:* on the held-out foods the owner's blend C1 scores about 7 points below the shipped gate R0 over all items "
      "(-6.8 with GT masks and -6.7 with the chain's masks, in percentage points of APE), which is at the edge of the 95 % threshold with both mask sources; the registered statement (b) is not established.")
    w("4. *C1 against plane closing* (statement (c)): no statement; C1 - C2 = +0.2 [-3.4, +3.7] with GT masks over all items (`comparisons.csv`). The arms C3, C4 and C5 are not separated from C1 either: no interval of C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts.")
    w("5. *TEST next to DEV* (section 5.6, GT masks, T0; the DEV figures of C1 are in-sample): over all items the score of C1 is 10.2 [6.7, 20.3] on TEST (28 items, 11 categories) and 7.0 [4.9, 14.8] on DEV (46 items, 21 categories), and 8.5 [5.1, 14.8] "
      "under leave-one-category-out on DEV (A7 item 3, `results/voldial/round2a/tables/ranked_all.csv`); that of C2 is 10.0 [8.1, 17.3] and 7.7 [4.1, 12.1]; that of R0 is 17.1 [8.9, 30.1] and 16.1 [10.9, 22.7] (`arms.csv`, `dev_frozen_arms/arms.csv`). "
      "For 20 mL and above the scores of C1, C2 and R0 are 7.5 [6.7, 17.9], 9.3 [7.8, 15.3] and 16.6 [7.4, 25.8] on TEST (24 items, 10 categories) and 5.9 [4.4, 10.6], 5.9 [3.1, 11.2] and 12.9 [10.5, 19.1] on DEV (37 items, 18 categories). "
      "The signed medians of C2 (plane closing) over all items are +8.2 [-7.3, +17.2] and +3.5 [-8.4, +14.8] on TEST and +0.7 [-2.8, +8.0] and -0.1 [-3.0, +3.4] on DEV (ip and v3b); for 20 mL and above they are +0.9 and +0.5 on TEST and +0.7 and +0.5 on DEV. "
      "The all-items figures of TEST include the four items below 20 mL (two bell pepper, two shrimp); the 20 mL and above figures do not.")
    w("6. *What is not shown.* Which estimator is right on real food. The four real cells of section 5.7 are two scans of two foods with a density-derived truth; they are development data and select nothing. A8 of `docs/REAL_SESSION_PREREG.md` (2026-12-05 08:14 CST) "
      "adds E1 to E4 (plane closing, the forced carve and two blends) as descriptive arms of the weighed session; the silhouette-vote blends C4 and C5 are not in it (A8 item 7 there). Every TEST row has now been read: an arm or definition that is chosen after this section "
      "is not tested by these rows.")

    # ------------------------------------------------------------------------------------------------ 5.8a
    w("### 5.8a Independent re-derivation (all contexts of the scoring: rungs B, P and NP, captures T0, T2 and T6; GT masks and the chain's masks; all items and 20 mL and above; written after the scoring, descriptive only)")
    w("Sources: `results/voldial/test/comparisons.csv`, `results/voldial/test/indep/points_three_sources_summary.json`, `results/voldial/test/indep/comparison_points_summary.json`, `results/voldial/test/indep/replay_summary.json`, "
      "`results/voldial/test/indep/calibration_summary.json`, `results/voldial/test/indep/exact_comparisons.csv`, `results/voldial/test/indep/comparisons_spread.csv`, `results/voldial/test/indep/many_seeds_c1_r0.csv`, "
      "`results/voldial/test/indep/sanity.json`, `results/voldial/test/indep/order_of_events.json`, `results/voldial/test/indep/section5_checks.json`.")
    w("**What was re-derived, and how.** After the first version of this section was committed (`6689efcd` is the version reviewed), an independent check re-derived the one TEST scoring from the collected item rows and from the per-item export "
      "`results/voldial/test/test_arm_volumes.csv`, with its own code and without the project's scorer. `pipeline/tools/voldial_test_indep.py` uses the standard library, numpy and pandas only and imports none of `eval.voldial_test`, `eval.voldial_stats`, "
      "`eval.voldial_r2a`, `eval.voldial_r2b`, `eval.voldial_score` and `tools.voldial_test_run`; its author wrote the point estimates and the bootstrap before reading the scorer's code and read the project's bootstrap module (`voldial_stats.py`) only afterwards, "
      "to replay the registered seed (`results/voldial/test/indep/indep_report.md`). Its test `pipeline/tests/test_voldial_test_indep.py` catches 13 of 13 deliberately broken copies of the tool (`results/voldial/test/indep/mutation_check.json`). "
      "The tool, the report and the csv and json files behind it are committed in `a6171f95` (directory `results/voldial/test/indep/`). The check only reports: it changed no result file, no scorer file and nothing in this document, and its list of disagreements "
      "is empty (`results/voldial/test/indep/disagreements.json`). It also compared 3442 table cells of this section as committed in `6689efcd` and 263 cells of the post hoc tables with its own numbers, and checked 22 prose claims against the files: "
      "no mismatch (`results/voldial/test/indep/section5_checks.json`).")
    w("**Point estimates.** From the item rows and, separately, from the export, the check recomputed n, scenes, categories, the median APE, the signed median, the 90th percentile, the mean, the score and the number of G2 violations of all 208 "
      "(arm, sensor, context) rows of `arms.csv`: the largest absolute difference among its two sets of values and `arms.csv` is 2.1e-14, and no value differs by more than 1e-9 "
      "(`results/voldial/test/indep/points_three_sources_summary.json`). The point differences of the 48 rows of `comparisons.csv` agree to 2.8e-14 (`results/voldial/test/indep/comparison_points_summary.json`).")
    w("**Intervals.** With the registered seed and number of draws (20261206 and 10 000) the check's bootstrap reproduces all 2368 interval ends of `arms.csv` (2080) and `comparisons.csv` (288), largest absolute difference 1.2e-13 "
      "(`results/voldial/test/indep/replay_summary.json`): the committed intervals are what the registered procedure gives. Its exact bootstrap distribution lists every multiset of drawn categories with its multinomial probability "
      "(352 716 for 11 categories and 92 378 for 10; `results/voldial/test/indep/exact_comparisons.csv`, column `n_count_vectors`); no committed end is farther than 2.94 Monte-Carlo standard errors from the exact quantile "
      "(`results/voldial/test/indep/calibration_summary.json`). The committed verdicts of statements (a), (b) and (c) follow from the numbers by the registered rules in all 12 rows (`results/voldial/test/indep/statements_indep.json`).")
    w("**Seed sensitivity.** Table 5.8a gives, for C1 - R0 (statement (b)), C1 - C2 (statement (c)) and C2 - R0 in the four contexts, the committed interval of the score difference and what the independent bootstrap says about it. "
      "At B = infinity the upper end of a 95 % interval of the score difference is below 0 only if the exact probability that the difference is at or above 0 is at most the tail of 0.025 that the interval leaves on each side; "
      "with 10 000 draws the interval of another seed is close to that rule but not equal to it, which is why a probability near 0.025 leaves the verdict to the seed.")
    w("**Table 5.8a.** Seed sensitivity of the score-difference intervals, rung B, capture T0, GT masks and the chain's masks, all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories): the committed interval "
      "(`results/voldial/test/comparisons.csv`); the number of 20 other seeds (1 to 20) and of 200 further seeds (1000 to 1199, C1 - R0 only) whose interval of 10 000 draws excludes 0 "
      "(`results/voldial/test/indep/comparisons_spread.csv`, `results/voldial/test/indep/many_seeds_c1_r0.csv`); the exact probability that the score difference is at or above 0 and the exact 95 % interval at B = infinity "
      "(`results/voldial/test/indep/exact_comparisons.csv`). C1 - R0 is statement (b), C1 - C2 is statement (c), C2 - R0 is a read-out.")
    w(indep_block(comp, arms, ex, sp, many))
    w("**Reading of Table 5.8a.** The two all-items rows of C1 - R0, statement (b), are on the edge of the rule with both mask sources. The exact probability that the score difference is at or above 0 is 0.02513 with GT masks and 0.02501 with the chain's masks, "
      "against the tail of 0.025, and the exact upper ends of the 95 % interval are +0.0031 and +0.0222: at B = infinity neither interval excludes 0 (`results/voldial/test/indep/exact_comparisons.csv`). The probability that a fresh run of 10 000 draws excludes 0 "
      "is 0.46 to 0.48 with GT masks and 0.49 to 0.51 with the chain's masks (the columns `P_improves_B10000_low` and `P_improves_B10000_high` give its two bounds), and the seeds agree: 6 of 20 and 7 of 20, 98 of 200 and 109 of 200. "
      "The committed \"does not hold\" with GT masks and \"holds\" with the chain's masks are therefore each one of two nearly equally likely outcomes of the seed; the registered verdicts stand, and the difference between them is not a finding about the mask sources. "
      "The 20 mL and above rows of C1 - R0 are not borderline: the exact probability is 0.03691 with GT masks and 0.04180 with the chain's masks, and their intervals include 0 in all 20 and all 200 seeds. "
      "C1 - C2 (statement (c)) is no statement in all four contexts: its exact interval includes 0 in each, and none of the 20 seeds excludes 0. No interval of C2 - R0 excludes 0 in any of the 20 seeds.")
    w("**Row sanity** (`results/voldial/test/indep/sanity.json`; no check failed). The rows are the 28 TEST scenes in 11 categories of `results/voldial/easy_split_v2.tsv`, with no row from a DEV scene and no duplicate row. "
      "Each of the 24 contexts has exactly one scored item per scene (672 scene-context cells, none with another number of scored rows); no item was dropped for a missing arm volume and none was replaced by the stock volume. "
      "The true volumes are identical for the two mask sources and equal those of `results/mf3d/easy_objects.tsv` to its 6 decimals (largest absolute difference 4.9e-07 mL). The 35 rows outside every population are chain detections with `n_gt` 0 (section 5.1); "
      "the six scored rows of the chain's masks that carry the item name food all belong to scene s998013 (bell pepper), whose category they carry. One finding concerns the F7 volume of the chain's masks (`h_only_d2m1_ml`): it is exactly 0 mL in three rows "
      "of the populations, and the blend floors it at 1 mL. In one of the three rows it enters an arm: C5 at T0 for lidar_v3b in scene s998022 (cauliflower, true volume 79.2 mL), where the C5 volume is 17.2 mL, an APE of 78.3 %; "
      "the other two (scene s998011, baked potato, T6, both sensors) are on a capture without a C4 or C5 arm and enter no table. A volume of 0 is finite, so it is not a missing volume and the loss rule neither drops nor replaces it; "
      "the check did not recompute the tables without that row.")
    w("**Order of events.** The check found the order of events clean (`results/voldial/test/indep/order_of_events.json`), with one caveat that git cannot settle: the window described under \"Order of events\" in section 5.1, for which only the session's log says "
      "that no TEST row was read.")
    w("**Corrected after the check.** The check flagged four sentences of the first version as stronger than, or different from, what the files support (`results/voldial/test/indep/indep_report.md`, its section 5; none of them is a number). They are corrected in this version: "
      "the contrast between the mask sources in statement (b) (5.3, 5.4 and 5.8), the count of earlier uses of the TEST objects (5.8), the claims that rest on the log (heading and 5.1) and the label \"(primary)\" (Tables 5.3b and 5.5e).")

    # ------------------------------------------------------------------------------------------------ 5.9
    w("### 5.9 POST HOC (descriptive only: written after the scoring; no interval, no test, no choice, no recommendation)")
    w("Sources: `results/voldial/test/posthoc_category_medians.csv`, `results/voldial/test/posthoc_c1_largest_errors.csv`.")
    w("Population: GT masks, rung B, capture T0, all 28 items (the first TEST table). The two files are written by `pipeline/tools/voldial_test_posthoc.py` from `results/voldial/test/per_item.csv` (the scorer's per-item table; the tool stops if its medians of C1, C2 or R0 "
      "differ from `arms.csv`). **Per category** (11 categories; a category has one to three items; the median of one item is that item's value and the median of two items is their mean, so a signed median of two items can hide opposite signs):")
    w("**Table 5.9a.** TEST, GT masks, rung B, capture T0: per-category median APE and signed median of C1, C2 and R0, per sensor, with the number of items (`results/voldial/test/posthoc_category_medians.csv`; 28 items in 11 categories).")
    w(posthoc_cat_block(cm))
    w("**The five items with the largest error of C1.** \"Largest absolute error\" is read in two ways, both listed (the column `ranking` of `posthoc_c1_largest_errors.csv`): by the larger of the two sensors' APE of C1 (APE is the unit of the whole analysis), and by the larger of "
      "the two sensors' absolute error in mL.")
    w("**Table 5.9b.** TEST, GT masks, rung B, capture T0: the five items with the largest APE of C1 (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ape).")
    w(posthoc_top_block(top, "ape"))
    w("**Table 5.9c.** TEST, GT masks, rung B, capture T0: the five items with the largest absolute error of C1 in mL (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ml).")
    w(posthoc_top_block(top, "ml"))
    w("The two lists have no item in common. Three of the five items of Table 5.9b are the three bell pepper items of the TEST set, ranks 1, 3 and 4 (true volumes 13.1, 12.7 and 21.2 mL); the items of Table 5.9c have true volumes of 79.2 to 218.5 mL.")
    return "\n\n".join(P) + "\n"


def insert(doc: str, section: str) -> str:
    lines = doc.splitlines(keepends=True)
    start = next((i for i, ln in enumerate(lines) if re.match(r"## 5\. ", ln)), None)
    end_marker = next(i for i, ln in enumerate(lines) if re.match(r"## A\. Amendments", ln))
    if start is None:
        start = end_marker
    return "".join(lines[:start]) + section.rstrip("\n") + "\n\n" + "".join(lines[end_marker:])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--doc", type=Path, default=Path("docs/VOL_DIAL.md"))
    ap.add_argument("--write", action="store_true", help="replace or insert section 5 in --doc")
    a = ap.parse_args(argv)
    sec = build(a.root)
    if a.write:
        a.doc.write_text(insert(a.doc.read_text(), sec))
        print(f"section 5 written to {a.doc}: {len(sec.splitlines())} lines")
    else:
        print(sec, end="")


if __name__ == "__main__":
    main()
