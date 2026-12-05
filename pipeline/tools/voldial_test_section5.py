"""voldial_test_section5: writes section 5 of docs/VOL_DIAL.md, the TEST scoring of the frozen arms (A7), from the committed files of the one TEST event.

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_section5 --doc docs/VOL_DIAL.md --write        # replaces / inserts section 5 before "## A. Amendments (dated)"
    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_section5 > /tmp/section5.md                      # prints it

Every table is produced from the files named above it (`results/voldial/test/arms.csv`, `comparisons.csv`, `statements.json`, `report.md`, `gates_before_scoring.json`, `dev_frozen_arms/arms.csv`, `dev_added/arms.csv`, `real_cells_arms.md`,
`posthoc_*.csv`); a table is preceded by a machine-readable marker line (an HTML comment) that `tools.voldial_test_numcheck` reads.  The prose is written here by hand and verified by the number checker, which parses the written document, not this module.
Nothing is computed here: no estimate, no interval, no choice.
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
ARM_HEAD = ["arm", "label", "items / categories", "score [95 %]", "median ip [95 %]", "median v3b [95 %]", "signed ip / v3b", "p90 ip / v3b", "mean ip / v3b", "G1", "G2 viol."]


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


def comp_cells(c: pd.DataFrame, masks: str, rung: str, capture: str, pop: str, name: str) -> list[str]:
    r = c[(c.masks == masks) & (c.rung == rung) & (c.capture == capture) & (c["pop"] == pop) & (c.name == name)].iloc[0]
    star = "*" if (r.hi < 0 or r.lo > 0) else ""
    label = name.replace("-", " - ") + (" (primary)" if bool(r.primary) else "")
    return [label, ci(r["diff"], r.lo, r.hi, True) + star, ci(r.diff_ip, r.diff_ip_lo, r.diff_ip_hi, True), ci(r.diff_v3b, r.diff_v3b_lo, r.diff_v3b_hi, True)]


def comp_block(c: pd.DataFrame, arms: pd.DataFrame, relfile: str, masks: str, specs: list[tuple[str, str, str]]) -> str:
    """specs: (rung, pop, name) rows at T0; n items and n categories of a context are those of arms.csv."""
    vary = {k: len({s[i] for s in specs}) > 1 for i, k in enumerate(("rung", "pop"))}
    head = [n for n, k in (("rung", "rung"), ("population", "pop")) if vary[k]] + ["items / categories", "comparison", "difference of scores [95 %]", "ip median difference [95 %]", "v3b median difference [95 %]"]
    params = {"file": relfile, "arms": f"{T}/arms.csv", "masks": masks, "capture": "T0"}
    for i, k in enumerate(("rung", "pop")):
        if not vary[k]:
            params[k] = specs[0][i]
    rows = []
    for rung, pop, name in specs:
        pre = ([rung] if vary["rung"] else []) + ([POP[pop]] if vary["pop"] else [])
        a = arms[(arms.masks == masks) & (arms.rung == rung) & (arms.capture == "T0") & (arms["pop"] == pop)].iloc[0]
        rows.append(pre + [f"{int(a.n)} / {int(a.n_categories)}"] + comp_cells(c, masks, rung, "T0", pop, name))
    return marker("comparisons", **params) + "\n" + table(head, rows)


def dev_test_block(dev: pd.DataFrame, test: pd.DataFrame, masks: str, pop: str) -> str:
    specs = [("T0", a) for a in T0_ARMS] + [(cap, a) for cap in ("T2", "T6") for a in RO_ARMS]
    head = ["capture", "arm", "DEV items / categories", "DEV score [95 %]", "DEV signed ip / v3b", "TEST items / categories", "TEST score [95 %]", "TEST signed ip / v3b"]
    rows = []
    for cap, arm in specs:
        d, t = arm_cells(dev, masks, "B", cap, pop, arm), arm_cells(test, masks, "B", cap, pop, arm)
        rows.append([cap, arm, d[2], d[3], d[6], t[2], t[3], t[6]])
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


def build(root: Path) -> str:
    d = root / T
    arms, comp = pd.read_csv(d / "arms.csv"), pd.read_csv(d / "comparisons.csv")
    dev, added = pd.read_csv(d / "dev_frozen_arms/arms.csv"), pd.read_csv(d / "dev_added/arms.csv")
    g = json.loads((d / "gates_before_scoring.json").read_text())
    report_md, real_md = (d / "report.md").read_text(), (d / "real_cells_arms.md").read_text()
    cm, top = pd.read_csv(d / "posthoc_category_medians.csv"), pd.read_csv(d / "posthoc_c1_largest_errors.csv")
    A = f"{T}/arms.csv"
    P: list[str] = []
    w = P.append

    w("## 5. TEST scoring of the frozen arms (A7): one event (written 2026-12-05 by the TEST scoring worker; the scorer ran once and its output is committed unchanged; every number comes from a file under `results/voldial/test/` that is named where it is used; "
      "nothing in this section was chosen, changed, dropped or added after a TEST row was read, and the scorer was not re-run)")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, "
      "`results/voldial/test/gates_before_scoring.json`, `results/voldial/test/report.md`. The tables are written by `pipeline/tools/voldial_test_section5.py` from these files; the numbers of this section are checked by "
      "`pipeline/tools/voldial_test_numcheck.py` (output `results/voldial/test/numcheck_section5.json`).")

    w("### 5.1 What was scored, and the gates")
    w("Sources: `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, `results/voldial/test/gates_before_scoring.json`, `results/voldial/test/export_check.json`.")
    w("**What was scored.** The 28 TEST scenes of `results/voldial/easy_split_v2.tsv`: one item each, 28 objects in the 11 TEST categories (among them the three re-drawn scenes s998010, s998019 and s998023). The 11 categories were not used for any choice "
      "in any round of this track (A3, A7 item 6). The arms, populations, endpoints, comparisons and statements are those of `results/voldial/frozen.json` (commit `9885bb87`, amendment A7), and nothing else. "
      "The one scoring run (`python3 -m tools.voldial_test_run score --split TEST`, B = 10 000, seed 20261206, categories as clusters) ran from 08:53:09 to 08:53:12 CST on 2026-12-05 (the time is in the message of commit `77e7ce37`) on the collected rows of the two TEST batches. "
      "It finished on its first run without a crash, so no run was repeated and no definition, option, population or seed was changed after a TEST row was read. It printed 24 contexts and 0 empty contexts. "
      "In none of the 24 contexts was an item dropped for a missing F7 volume or a volume imputed with the stock volume (`contexts.json`: `n_dropped_missing_f7` 0, `counts` empty). The scorer's files are `arms.csv`, `comparisons.csv`, `statements.json`, `contexts.json`, "
      "`per_item.csv`, `meta.json` and `report.md` (the scorer's own rendering of the same tables), committed in `77e7ce37` as the scorer wrote them.")
    w("**Checks before the scoring.** `results/voldial/frozen.json` was byte-identical to its state in the freeze commit (the diff against `9885bb87` is empty; sha256 starting with `216ba49195b1`, the full hash is `frozen_sha256` in `meta.json`) and the scorer module "
      "`pipeline/eval/voldial_test.py` is the committed one (its sha256 is the one recorded in `results/voldial/test/mutants.json`, no uncommitted difference). Both batches met the gates of the hand-off (no error cell, no missing cell, the cell counts of "
      "`results/voldial/test/inputs/inputs_check.json`, no split mismatch); the values are in `gates_before_scoring.json`, which repeats the checks on the unchanged collected files (the items files have the sha256 of `meta.json`) and says when it was written; "
      "the first run of the same checks was made at 08:52 CST, before the scorer ran:")
    w(gates_table(g))
    w("The chain's masks: the collector found 203 item rows in the 168 SAM-mask cells, 168 of them scored (every context has one scored item per scene and sensor; the scorer stops on a duplicate); the other 35 are not scored (`rows_unscored_or_dropped` 35 in "
      "`contexts.json`), are counted and are in no table, and nothing is imputed for them. Six of the scored SAM-mask rows carry the pipeline's item name `food`; the category of every row is the category of its scene "
      "(`category_check` in `contexts.json`: 672 rows, 28 scenes, 11 categories, 6 rows named food). At T0 the shipped gate used the carve in all 168 GT-mask cells and all 56 chain-mask cells (`gate_used` in `gates_before_scoring.json`), so R0 and R1 are the same estimate there.")

    w("**Independent recomputation of the point estimates.** For every context (GT masks and the chain's masks, rungs B, P and NP, captures T0, T2 and T6), population (all items, 20 mL and above), arm and sensor of `arms.csv`, the median APE, the signed median, the 90th percentile and the mean APE, and for every arm the score, were recomputed with numpy from the per-item export "
      "`results/voldial/test/test_arm_volumes.csv` (another code path from the scorer's, no bootstrap; `pipeline/tools/voldial_test_export_check.py`): 1144 values, largest absolute difference 2.1e-14, no mismatch (`results/voldial/test/export_check.json`). "
      "The bootstrap intervals are not recomputed there; the scorer's tests carry a brute-force oracle for them (`pipeline/tests/test_voldial_test.py`).")

    w("### 5.2 The TEST table at the standard capture (T0)")
    w("Sources: `results/voldial/test/arms.csv`.")
    w("Rung B, capture T0, both sensors (ip = iphone_v2, v3b = lidar_v3b); the five claim arms C1 to C5 and the references R0 and R1 (A7 item 4). The score is the larger of the two sensors' median APE (the interval of a score is the percentile interval of the "
      "per-replicate larger median); then the per-sensor medians of the APE with their intervals, the signed medians (V - V_true over V_true, in %), the 90th percentile and the mean of the APE; G1 = the signed median within +-2 % under both sensors (yes = met); "
      "G2 viol. = the number of (sensor, category) pairs whose median APE under R0 (same context) was below 10 % and ends above 15 % under the arm (printed and overridden by A7 item 3). Every interval is a 95 % percentile interval of the category-clustered bootstrap "
      "(B = 10 000; 11 clusters for all items, 10 for 20 mL and above), with the same draws for every arm, sensor and statistic. The column `items / categories` gives n items and n categories of every row (`arms.csv`: `n`, `n_categories`). "
      "The four tables are the four contexts of statement (a): GT masks (the target of 0.1) and the chain's masks (the pipeline as it runs), all items and 20 mL and above.")
    for i, (masks, pop, cap) in enumerate((("gt", "all", "GT masks, all items: 28 items in 28 scenes and 11 categories"), ("gt", "ge20", "GT masks, 20 mL and above: 24 items in 24 scenes and 10 categories"),
                                           ("sam", "all", "the chain's masks, all items: 28 items in 28 scenes and 11 categories"), ("sam", "ge20", "the chain's masks, 20 mL and above: 24 items in 24 scenes and 10 categories"))):
        w(f"**Table 5.2{'abcd'[i]}.** TEST, rung B, capture T0, {cap} (`results/voldial/test/arms.csv`).")
        w(arms_block(arms, A, masks, [("B", "T0", pop, a) for a in T0_ARMS]))

    w("### 5.3 The six paired comparisons at T0")
    w("Sources: `results/voldial/test/comparisons.csv`.")
    w("Differences of scores, first minus second, on the same items with the same draws; a negative difference means the first arm has the smaller score; `*` after an interval means that it excludes 0. The per-sensor differences of the medians are printed next to "
      "the score difference as read-outs (A7, worker's reading item 3). Rung B, capture T0; all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories).")
    names = ("C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1")
    w("**Table 5.3a.** TEST, GT masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "gt", [("B", p, n) for p in ("all", "ge20") for n in names]))
    w("**Table 5.3b.** TEST, the chain's masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "sam", [("B", p, n) for p in ("all", "ge20") for n in names]))
    w("`comparisons.csv` holds 48 score-difference intervals (8 contexts x 6 comparisons: rungs B, P and NP with GT masks and rung B with the chain's masks, at T0, both populations). One of them excludes 0: C1 - R0 with the chain's masks, rung B, all items "
      "(-6.7 [-10.3, -0.1]; the upper end is -0.146 in `comparisons.csv`). None of the other 47 does, among them every interval of C1 - C2, C3 - C1, C4 - C1 and C5 - C1 and the C1 - R0 intervals with GT masks (rung B, all items: the upper end is +0.066). "
      "Among the per-sensor differences of the medians, 4 of 48 intervals exclude 0 for iphone_v2 (`diff_ip_lo`, `diff_ip_hi`) and none for lidar_v3b.")

    w("### 5.4 The statements (a), (b) and (c), as the scorer printed them")
    w("Sources: `results/voldial/test/statements.json`, `results/voldial/test/report.md`.")
    w("The lines are copied from `report.md` (the scorer's own printing of `statements.json`, the machine-readable form); the statements are A7 item 5 as `results/voldial/frozen.json` fixes them: (a) the target of 0.1 for C1 with GT masks, and the same statement for C1 "
      "with the chain's masks, labelled \"the pipeline as it runs\"; (b) \"C1 is better than the shipped gate at the standard capture on held-out categories\" is not stated unless the interval of the score difference C1 - R0 excludes 0 on the improving side, the primary statement being the one with GT masks; (c) no statement of the form \"C1 is better than C2\" "
      "(or the reverse) unless the interval of their difference excludes 0. Every statement is printed for rung B, capture T0, all items (28 items in 28 scenes and 11 categories) and 20 mL and above (24 items in 24 scenes and 10 categories).")
    w(statements_block(report_md))
    w("Read as printed: (a) is \"not met\" in all four rows; (b) \"does not hold\" with GT masks for both populations (the primary statement) and with the chain's masks for 20 mL and above, and \"holds\" with the chain's masks for all items only; (c) is \"no statement\" in all four rows.")

    w("### 5.5 Read-outs without a claim (T2 and T6; rungs P and NP)")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`.")
    w("No T2 or T6 arm is a claim arm (A7 item 1; the worker's reading of A7 says what the declared procedure returns there), no paired comparison is declared for them and none is made here. **T2 and T6, rung B:** R0 and the two read-outs RO_plane "
      "(`plane|stock`) and RO_BL075 (`BL|w0.75`), each on the rows of its own capture.")
    for i, (masks, cap) in enumerate((("gt", "GT masks"), ("sam", "the chain's masks"))):
        w(f"**Table 5.5{'ab'[i]}.** TEST, {cap}, rung B, capture T2 and T6, all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories) (`results/voldial/test/arms.csv`).")
        w(arms_block(arms, A, masks, [("B", c, p, a) for p in ("all", "ge20") for c in ("T2", "T6") for a in RO_ARMS]))
    w("**Rungs P and NP (GT masks):** the arms of A7 item 4 at T0, then the read-outs at T2 and T6, then the six comparisons at T0.")
    w("**Table 5.5c.** TEST, GT masks, rungs P and NP, capture T0, all items and 20 mL and above (`results/voldial/test/arms.csv`).")
    w(arms_block(arms, A, "gt", [(r, "T0", p, a) for r in ("P", "NP") for p in ("all", "ge20") for a in T0_ARMS]))
    w("**Table 5.5d.** TEST, GT masks, rungs P and NP, capture T2 and T6, all items and 20 mL and above (`results/voldial/test/arms.csv`).")
    w(arms_block(arms, A, "gt", [(r, c, p, a) for r in ("P", "NP") for p in ("all", "ge20") for c in ("T2", "T6") for a in RO_ARMS]))
    w("**Table 5.5e.** TEST, GT masks, rungs P and NP, capture T0, the six comparisons (`results/voldial/test/comparisons.csv`).")
    w(comp_block(comp, arms, f"{T}/comparisons.csv", "gt", [(r, p, n) for r in ("P", "NP") for p in ("all", "ge20") for n in names]))

    w("### 5.6 DEV next to TEST, and the five DEV scenes added after the freeze")
    w("Sources: `results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`, `results/voldial/test/dev_added/arms.csv`.")
    w("DEV = the 46 DEV scenes in 21 categories of rounds 1 to 2b, scored by the same scorer with `--split DEV` (`results/voldial/test/dev_frozen_arms.md`, table file `results/voldial/test/dev_frozen_arms/arms.csv`; the scorer reproduces the committed round tables "
      "to 1e-14, `results/voldial/test/identity_dev.json`). For C1, C4 and C5 the DEV numbers are in-sample (the weight and the settings are the rule's picks on the DEV categories, A7 items 2 and 4); the other arms are fixed definitions. "
      "Rung B, GT masks and the chain's masks; the interval of every score is the 95 % percentile interval of the category-clustered bootstrap of its own set (21 or 18 clusters on DEV, 11 or 10 on TEST). The tables show the score with its interval and the signed medians "
      "(ip / v3b); per-sensor medians, p90, mean and G1 / G2 of both sets are in `dev_frozen_arms.md` and `report.md`.")
    for i, (masks, pop, cap) in enumerate((("gt", "all", "GT masks, all items"), ("gt", "ge20", "GT masks, 20 mL and above"), ("sam", "all", "the chain's masks, all items"), ("sam", "ge20", "the chain's masks, 20 mL and above"))):
        w(f"**Table 5.6{'abcd'[i]}.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, {cap} (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).")
        w(dev_test_block(dev, arms, masks, pop))
    w("**DEV scenes added after the freeze** (A7 item 7; they enter no choice): the five DEV scenes restored by the re-draw, s998044 kiwi, s998050 mango, s998053 melons, s998054 onion and s998064 strawberry, run under the arms of A7 item 4 after the freeze commit "
      "(`results/voldial/test/dev_added/arms.csv`, `results/voldial/test/dev_added/report.md`). They are 5 items in 5 categories (4 items in 4 categories for 20 mL and above), so an interval is a cluster bootstrap over five clusters and is wide; "
      "the 20 mL and above contexts and the other captures and rungs are in `dev_added/report.md`.")
    for i, (masks, cap) in enumerate((("gt", "GT masks"), ("sam", "the chain's masks"))):
        w(f"**Table 5.6{'ef'[i]}.** DEV scenes added after the freeze, {cap}, rung B, capture T0, all items: 5 items in 5 categories (`results/voldial/test/dev_added/arms.csv`).")
        w(arms_block(added, f"{T}/dev_added/arms.csv", masks, [("B", "T0", "all", a) for a in T0_ARMS]))

    w("### 5.7 The four real cells under every arm")
    w("Sources: `results/voldial/test/real_cells_arms.md`.")
    c1, c2, c3 = real_cells_blocks(real_md)
    w(c1)
    w(c2)
    w(c3)

    w("### 5.8 What the result does and does not show")
    w("Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/dev_frozen_arms/arms.csv`.")
    w("In the words of A7 item 9: the TEST objects are scanned by the same simulator as the DEV objects. TEST can confirm, on food categories never used for a choice, the size of each arm's error and its difference to the shipped gate under the simulator's capture and noise model. "
      "It cannot show which estimator is right on real food at the owner's real standard capture: that is the question of the weighed session (`docs/REAL_SESSION_PREREG.md`), where the arms of A7 item 4 are added as descriptive secondary arms by a dated amendment before the first scan.")
    w("What the numbers of sections 5.2 to 5.6 say under that reading (nothing is chosen or recommended here):")
    w("1. *Size of the error.* At T0 with GT masks the score of C1 is 10.2 [6.7, 20.3] over all 28 items in 11 categories and 7.5 [6.7, 17.9] for 20 mL and above (24 items in 10 categories) (`arms.csv`); with the chain's masks 9.3 [7.1, 19.6] and 8.0 [7.0, 18.9]. The shipped gate R0 scores 17.1 [8.9, 30.1] and 16.6 [7.4, 25.8] "
      "with GT masks, 16.0 [8.3, 30.9] and 15.6 [7.9, 27.7] with the chain's masks (`arms.csv`).")
    w("2. *The target of 0.1* (statement (a)) is not met by C1 in any of the four rows (`statements.json`). The signed medians of C1 at T0 with GT masks are positive under both sensors (+10.2 / +6.1 over all items, `arms.csv`), and G1 is not met by C1 in the TEST table with GT masks.")
    w("3. *Difference to the shipped gate* (statement (b), `comparisons.csv`): with GT masks the interval of C1 - R0 includes 0, for all items (-6.8 [-10.3, +0.1]) and for 20 mL and above (-9.1 [-10.3, +1.0]), so the primary statement does not hold on TEST; the upper end for all items is +0.066. "
      "With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1]) and includes 0 for 20 mL and above (-7.6 [-10.2, +1.1]). These are the intervals as the scorer printed them and as A7 fixed the statements; the table in section 5.3 shows that the interval of "
      "one comparison in 48 excludes 0.")
    w("4. *C1 against plane closing* (statement (c)): no statement; C1 - C2 = +0.2 [-3.4, +3.7] with GT masks over all items (`comparisons.csv`). The arms C3, C4 and C5 are not separated from C1 either: no interval of C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts.")
    w("5. *TEST next to DEV* (section 5.6, GT masks, all items, T0): the score of C1 is 10.2 [6.7, 20.3] on TEST (28 items, 11 categories) and 7.0 [4.9, 14.8] on DEV (46 items, 21 categories); that of C2 is 10.0 [8.1, 17.3] and 7.7 [4.1, 12.1]; that of R0 is 17.1 [8.9, 30.1] "
      "and 16.1 [10.9, 22.7] (`arms.csv`, `dev_frozen_arms/arms.csv`). The signed medians of C2 (plane closing) are +8.2 / +3.5 on TEST and +0.7 / -0.1 on DEV.")
    w("6. *What is not shown.* Which estimator is right on real food. The four real cells of section 5.7 are two scans of two foods with a density-derived truth; they are development data and select nothing. Every TEST row has now been read: an arm or definition that is "
      "chosen after this section is not tested by these rows.")

    w("### 5.9 POST HOC (descriptive only: written after the scoring; no interval, no test, no choice, no recommendation)")
    w("Sources: `results/voldial/test/posthoc_category_medians.csv`, `results/voldial/test/posthoc_c1_largest_errors.csv`.")
    w("Population: GT masks, rung B, capture T0, all 28 items (the first TEST table). The two files are written by `pipeline/tools/voldial_test_posthoc.py` from `results/voldial/test/per_item.csv` (the scorer's per-item table; the tool stops if its medians of C1, C2 or R0 "
      "differ from `arms.csv`). **Per category** (11 categories; a category has one to three items, and the median of one or two items is those items' values):")
    w("**Table 5.9a.** TEST, GT masks, rung B, capture T0: per-category median APE and signed median of C1, C2 and R0, per sensor, with the number of items (`results/voldial/test/posthoc_category_medians.csv`; 28 items in 11 categories).")
    w(posthoc_cat_block(cm))
    w("**The five items with the largest error of C1.** \"Largest absolute error\" is read in two ways, both listed (the column `ranking` of `posthoc_c1_largest_errors.csv`): by the larger of the two sensors' APE of C1 (the unit of the whole analysis), and by the larger of "
      "the two sensors' absolute error in mL.")
    w("**Table 5.9b.** TEST, GT masks, rung B, capture T0: the five items with the largest APE of C1 (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ape).")
    w(posthoc_top_block(top, "ape"))
    w("**Table 5.9c.** TEST, GT masks, rung B, capture T0: the five items with the largest absolute error of C1 in mL (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ml).")
    w(posthoc_top_block(top, "ml"))
    w("The two lists have no item in common. Three of the five items of Table 5.9b are the three bell pepper items of the TEST set, ranks 1, 3 and 4 (true volumes 13.1, 12.7 and 21.2 mL); the items of Table 5.9c are the larger items "
      "(true volumes 79.2 to 218.5 mL).")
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
