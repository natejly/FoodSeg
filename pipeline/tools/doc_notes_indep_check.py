#!/usr/bin/env python3
"""Number check of the three dated notes that a documentation worker of session MAIN wrote on 2026-12-06 from the three independent re-derivations:
docs/S3D_EASY.md 3.8 (the DEV scoring), docs/S3D_EASY.md 7.10 (the second TEST event) and docs/S3D_FIT.md 1A (the ceilings of section 1).

The text of each note is a TEMPLATE in this file. Every number of it is a placeholder <<name>> that is bound to a cell of a committed result file of the independent check
(results/s3deasy/indep_dev, results/s3deasy/indep_test, results/s3dfit/indep_ceil), computed by a stated rule and printed with a stated format; a few numbers that the reports print
only in prose are bound to the report text and marked so. The tool renders the template and requires that the note in its document equals the render (the time in the heading is the only
free part), lints the template (no digit may stay in the literal text except in an explicit short list: dates, section numbers, names, the constants of the registered rules), and checks the
facts that the wording relies on (a verdict, a class, a count, a sentence quoted from a document). Exit status 1 on any mismatch.

Outputs (--check --out DIR): check.json (per note: found, equal to the render, the time of its heading; the facts that failed; the lint leftovers) and claims.csv (one row per placeholder: printed text, source file, key or column, rule,
kind = file / report text, status; and one row per fact; the column found_in_report only says whether the printed text occurs verbatim in the independent report, it is information, the asserted check is the file value).
It reads only the independent checks' files, the three documents and git. It opens none of the TEST result files (results/s3deasy/test_*, results/voldial/test*).

    PYTHONPATH=pipeline:. python3 -m tools.doc_notes_indep_check --write [--note n1|n2|n3]     # print the rendered note(s), the time left as HH:MM
    PYTHONPATH=pipeline:. python3 -m tools.doc_notes_indep_check --check [--out DIR]           # compare the documents with the render; writes check.json and claims.csv
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results/s3deasy/indep_notes_check"


def default_paths() -> dict:
    return dict(dev=ROOT / "results/s3deasy/indep_dev", test=ROOT / "results/s3deasy/indep_test", ceil=ROOT / "results/s3dfit/indep_ceil",
                easy=ROOT / "docs/S3D_EASY.md", fit=ROOT / "docs/S3D_FIT.md", vol=ROOT / "docs/VOL_DIAL.md", repo=ROOT)


# ----------------------------------------------------------------------------------------------- the three templates
N1 = """### 3.8 Independent re-derivation of the DEV scoring

Note of 2026-12-06 HH:MM CST, written by a documentation worker from the independent report, with the planner's reading. Nothing above this note is changed; the registered verdict stays as registered. Sources: `results/s3deasy/indep_dev/indep_report.md`, `verdict.json`, `freeze_check.json`, `mutation_check.json`, `label_stability.csv` and `readings_sensitivity.csv` (all under `results/s3deasy/indep_dev/`).

* **What was compared.** A second implementation (`pipeline/tools/s3deasy_dev_indep.py`), written from the registered text of this document and of `docs/VOL_DIAL.md` without opening the scorer or the freeze code, re-derived the DEV scoring from `results/s3deasy/item_rows.csv`. It compared <<d_n>> numbers and checks: the point statistics of every configuration in every context (<<d_p1>>), the freeze (<<d_p2>>), the verdict, the guards and the folds (<<d_p3>>), every interval end at the registered seed (<<d_p4>>), the numbers of 3.2 to 3.6 and 4 of this document (<<d_p5>>) and the order of events (<<d_p6>>). It found <<d_dis>> disagreements. Its <<d_tests>> tests pass and <<d_mc>> of <<d_mt>> deliberate defects are caught (<<d_mcode>> in copies of the tool, <<d_mdata>> in copies of the data).
* **The in-sample scores and the freeze are reproduced.** The <<d_n16>> in-sample scores agree. T1 = <<d_t1>> is the unique lowest (<<d_t1s>>; the runner-up is <<d_margin>> points higher), T2 = <<d_t2>> and T3 = <<d_t3>>, as section 4 states.
* **The registered label is reproduced, and it is fragile.** WORSE rests on a lower interval end of <<d_lo_reg>> at the registered seed. Over <<d_seeds>> other seeds (B = <<d_B>>) the lower end has mean <<d_lo_mean>> and sd <<d_lo_sd>>, and the interval includes 0 at <<d_null>> of the <<d_seeds>> seeds (NULL). Of <<d_pooled>> pooled replicates of the paired difference <<d_share>> % are below 0, more than the 2.5 % that would put the exact lower end above 0: the exact interval is about [<<d_ex_lo>>, <<d_ex_hi>>]. What does not depend on it: the score <<d_score>> against <<d_plane>>, the <<d_fb>> of <<d_folds>> folds that fall back to the shipped gate, <<d_adm>> of <<d_n16>> admissible candidates on the <<d_nitems>> GT rows, and a signed median of <<d_signed>> at ip (condition 2 fails whatever the interval).
* **One reading of the registered text decides the label.** Guard G2 says that no category whose median error was below 10 % at stock "(same capture and sensor)" may end above 15 %. Read per sensor, as the parenthesis says, it reproduces every committed pick and the label WORSE. Read as the worse sensor's median it changes <<d_g2c>> of <<d_g2t>> fold choices and <<d_g2l>> of the pooled scores, and the lower end of the paired interval becomes <<d_g2lo>> (<<d_g2lab>>). Reading any other boundary as inclusive or strict (<<d_tol>> points, +-2 %, 10 %, 15 %) changes no fold choice.
* **The planner's reading.** The label WORSE on DEV stays as registered. It is fragile: the lower end is <<d_lo_abs>> points above 0 at the registered seed, the interval includes 0 at <<d_null>> of <<d_seeds>> other seeds, and one reading of G2 turns it into NULL. The careful reading of the DEV result is "no gain was found by the registered rule", not "worse"; this is also what 3.5 (Q1) says in words. (The two labelled read-outs without the six flagged scenes print WORSE at all <<d_w6>> seeds; they decide nothing.)
* **Not covered.** The check starts from the committed item rows; the geometry behind the rows (fits, alignments, voxel volumes) was not re-run, and the sentences that interpret numbers are not checked, only their numbers. This note is outside the number check of section 6, which names the scorer's files; its own numbers are checked by `pipeline/tools/doc_notes_indep_check.py` (output in `results/s3deasy/indep_notes_check/`).
"""

N2 = """### 7.10 Independent re-derivation of the second TEST event

Note of 2026-12-06 HH:MM CST, written by a documentation worker from the independent report, with the planner's reading. Nothing above this note is changed; every registered statement stays as registered. Sources: `results/s3deasy/indep_test/indep_report.md`, `verdict.json`, `mutation_check.json`, `tests_summary.json`, `statements.csv`, `item3_intervals.csv`, `reading_table.csv` and `seed_summary.csv` (all under `results/s3deasy/indep_test/`).

**What was compared.** A second implementation (`pipeline/tools/s3deasy_test_indep.py`), written from the registered text without opening the scorer, re-derived this event from `results/s3deasy/test_rows.csv` (the S-arm volumes, no truth) and the first event's per-item file. It compared <<t_n>> numbers and checks: arms and point statistics (<<t_p1>>), every interval end at the registered seed (<<t_p2>>), the six statements and the intervals of item 3 (<<t_p3>>), counts and gates (<<t_p4>>), every number of this section 7 as it stood before this note (<<t_p5>>) and the order of events (<<t_p6>>). It found <<t_dis>> disagreements. Its <<t_tests>> tests pass and <<t_mc>> of <<t_mt>> deliberate defects are caught (<<t_mcode>> in copies of the tool, <<t_mdata>> in copies of the data). It also computed the exact bootstrap distribution (all multisets of the drawn categories: <<t_multi>> for <<t_K>> categories) and <<t_seeds>> other seeds of B = <<t_B>>.

**The six statements.** All six read "does not hold", as in 7.2, and at none of the <<t_seeds>> other seeds does any of them hold. The exact bootstrap probability that T_k - C1 is at or above 0 is <<s_gt1>> (T1), <<s_gt2>> (T2) and <<s_gt3>> (T3) with GT masks, and <<s_sam1>> (T1), <<s_sam2>> (T2) and <<s_sam3>> (T3) with the chain's masks; a statement would hold if that probability were below <<s_tail>>.

**The six intervals that the planner's reading below relies on** (item 3 of the report), each with the exact probability of the side that includes 0, the share of the <<t_seeds>> seeds at which the interval excludes 0, and the report's class:
* <<i0_label>>: <<i0_printed>>; <<i0_p>>; <<i0_share>> %; <<i0_class>>.
* <<i1_label>>: <<i1_printed>>; <<i1_p>>; <<i1_share>> %; <<i1_class>>.
* <<i2_label>>: <<i2_printed>>; <<i2_p>>; <<i2_share>> %; <<i2_class>>.
* <<i3_label>>: <<i3_printed>>; <<i3_p>>; <<i3_share>> %; <<i3_class>>.
* <<i4_label>>: <<i4_printed>>; <<i4_p>>; <<i4_share>> %; <<i4_class>>.
* <<i5_label>>: <<i5_printed>>; <<i5_p>>; <<i5_share>> %; <<i5_class>>.

At B = infinity an interval excludes 0 if and only if that probability is below <<s_tail>>.

**The planner's reading.** (i) The advantage of T1 over the shipped gate (R0) is on the edge by the report's class: both intervals that exclude 0 (all items; GT masks and the chain's masks) have <<i0_p>> and <<i1_p>> on the other side. Over plane closing (C2) the one all-groups interval that excludes 0 (the chain's masks, 20 mL and above) is also on the edge (<<i2_p>> on the other side); the other three all-groups contexts of T1 - C2 include 0. The three robust intervals are group readings on <<g_kmin>> to <<g_kmax>> categories, which 7.4 calls descriptive; among them T1 - C2 for group II with the chain's masks is robust (<<i4_printed>>; <<i4_p>> on the other side). (ii) The first event's own comparison of the owner's blend with the shipped gate, C1 - R0 over all items, which 7.3 carries as the column "minus R0" of its C1 rows, sits at the boundary of the exact bootstrap: the exact probability that the difference is at or above 0 is <<c_gt_p>> with GT masks and <<c_sam_p>> with the chain's masks, against the tail of <<s_tail>>. The point estimates stand (<<c_gt_pt>> and <<c_sam_pt>>). The registered interval includes 0 with GT masks (upper end <<c_gt_reg>>) and excludes it with the chain's masks (upper end <<c_sam_reg>>); at B = infinity neither excludes 0 (upper ends <<c_gt_ex>> and <<c_sam_ex>>), and another seed excludes 0 at <<c_gt_sh>> % and <<c_sam_sh>> % of the <<t_seeds>> seeds. The registered verdicts of the first event stay as registered. `docs/VOL_DIAL.md` (5.3, 5.4, 5.8 and 5.8a) already states this, from the first event's own independent check; the check of the second event reproduces it. (iii) The first decimal of a printed interval end is not stable under another seed: of the <<m_n>> interval ends that this section prints, <<m_same>> (<<m_same_pc>> %) print the same first decimal at every one of the <<t_seeds>> seeds and <<m_half>> (<<m_half_pc>> %) at fewer than half of them (mean share <<m_mean>>); the Monte-Carlo standard deviation of an end is <<m_sd_med>> points at the median and <<m_sd_max>> at most. The point estimates do not depend on the seed.

**Not covered.** The check starts from the committed rows (`test_rows.csv` and the first event's per-item file); the fits and stock captures behind them were not re-run. The layout of the committed tables and the wording of the six statement lines were taken from the committed files, not derived from the registered text. This note is outside the number check of 7.9, which names the scorer's files; its own numbers are checked by `pipeline/tools/doc_notes_indep_check.py` (output in `results/s3deasy/indep_notes_check/`).
"""

N3 = """## 1A. Independent check of section 1

Note of 2026-12-06 HH:MM CST, written by a documentation worker from the independent report, with the planner's reading. Nothing of section 1 is changed; its tables and sentences stay as registered. Sources: `indep_report.md`, `verdict.json`, `part2_interval_robustness.csv`, `part2_A2_pruning_robustness.csv`, `part2_single_median_robustness.csv`, `part6_sentences.csv`, `part7_git_facts.json`, `mutation_check.json` and `tests_summary.json`, all under `results/s3dfit/indep_ceil/`.

**What was compared.** A second implementation (`pipeline/tools/s3dfit_ceil_indep.py`), written from the registered text without opening the scorer, rows or placement code, re-derived section 1 from the committed rows (`item_rows.csv`, `align_rows.csv`, `extent_rows.csv` and `placement_rows.csv` in `results/s3dfit/ceil/`). It compared <<c_n>> numbers and checks: Q1 and Q2 point statistics, the item values rebuilt from the alignment rows and the references (<<c_p1>>), interval ends at the registered seed (<<c_p2>>), the category and convexity tables (<<c_p3>>), the extent tables (<<c_p4>>), the placement tables (<<c_p5>>), every number of section 1 and of items 1 and 4 of A2 (<<c_p6>>) and the order of events (<<c_p7>>). It found <<c_dis>> disagreements. Its <<c_tests>> tests passed and <<c_mc>> of <<c_mt>> deliberate defects were caught (<<c_mcode>> in copies of the tool, <<c_mdata>> in copies of the data). Not covered: the geometry that made the rows (alignments, voxel volumes) was not re-run; the checks start from the committed rows.

**How firm the readings that exclude 0 are.** Primary context: GT masks, rung B, all <<c_nitems>> items; <<c_seeds>> other seeds of B = <<c_B>>; "pooled" is the share of the <<c_pool>> pooled replicates on the other side of 0. The classes are the report's: robust (excluded at 99 % or more of the seeds and at most 1 % pooled), thin margin (99 % or more of the seeds, 1 % to 2.5 % pooled), seed-sensitive (80 % to 99 % of the seeds), fragile (below 80 %). The report's prose calls the thin-margin and the seed-sensitive readings "on the edge".
* robust, <<c_rob>> of <<c_prim>> readings: both against plane closing and against the blend, for <<c_roblist>>.
* thin margin, <<c_thin>> readings: TRUE/V_tight minus the blend <<k1>>; SAMbest/aligned minus the blend <<k2>>; SAMbest/aligned minus plane closing <<k3>>.
* seed-sensitive, <<c_seedsens>> reading: TRUE/V_tight minus plane closing <<k4>>.

Over all contexts <<c_all>> readings exclude 0: <<c_all_rob>> robust, <<c_all_thin>> thin margin, <<c_all_ss>> seed-sensitive and <<c_all_fr>> fragile.

**The planner's reading.**
* What stands. With SAM 3D's mesh at its best 8-parameter placement, the mesh's own volume (SAM8/aligned) beats plane closing, <<w1>>, and the blend, <<w2>>, at <<w1s>> % of the <<c_seeds>> seeds (<<w1p>> % and <<w2p>> % pooled). "Closing the scan with the shape" (V_close of the true shape) is not distinguishable from plane closing, <<w3>>, or from the blend, <<w4>>: the interval includes 0 at every one of the <<c_seeds>> seeds.
* Sentence S15 of 1.7 ("the registration ... dominates V_tight of the true shape for thin items") is withdrawn as written: <<q:S15>>rung B costs the nine items below 20 mL 13 to 26 points more than rung NP, but the V_tight error of those items at rung NP, which has no registration, is already 19 %, and B differs from NP in the depth noise and the pose error as well, so the rows cannot attribute the excess to the registration<</q>>.
* Sentences that hold only with a qualification, and one that cannot be checked (the report's words, one line each):
  * <<q:S03>>S03 (1.2, "the plane clip itself costs nothing"): true at the median; at rung NP 7 of 46 items lose more than 1 % and the worst loses 4.3 %.<</q>>
  * <<q:S07>>S07 (1.4, "the extent step moves the scale away from the oracle's, more under lidar_v3b"): clear at lidar_v3b (the distance of the scale to the oracle's, in absolute log ratio, goes from 0.027 to 0.102); at iphone_v2 it goes from 0.027 to 0.033, to the other side of the oracle's value, which is no movement away that the numbers can distinguish.<</q>>
  * <<q:S10>>S10 (1.5, "Coverage is not what drives it"): true for the azimuth gap (rho at most 0.09 in absolute value at T0, GT masks, rung B); not for the 2 mm coverage under lidar_v3b, rho 0.35 (p 0.016) with s_ext^3 and 0.30 (p 0.040) with r_h.<</q>>
  * <<q:S14>>S14 (1.7, "a residual of 1 to 2 mm"): typical, not a bound: the quartiles are 1.33 and 2.00 mm, a quarter of the cells exceed 2.0 mm and the largest is 4.47 mm.<</q>>
  * <<q:S18>>S18 (1.5, "T6 minus T0 of the median of s_ext^3", -0.051 [-0.071, -0.040]): the printed number is the median over scenes of the paired difference; the difference of the two medians is -0.062.<</q>>
  * <<q:S19>>S19 (1.0 and 0.4, "every row labelled oracle ... is an upper bound"): an oracle row is the best of one placement rule, not a bound on every placement; SAM8/V_close and SAM8/V_tight score below the TRUE rows in the primary context (6.68 against 6.98, 15.19 against 16.59), and the SAM oracle row is below the TRUE row in 20 of 108 cells.<</q>>
  * <<q:S06>>S06 (1.3, "the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes"): the number is reproduced; that `iou_e0` is the IoU of the polished E0 start is not defined in the committed rows or in the registered text.<</q>>
  * <<q:S16>>S16 (1.3, "The IoU of voxel solids has a noise floor of a few per cent"): not checkable from the rows; no repeated measurement of the same placement is committed.<</q>>
* Amendment A2 item 1: two readings are weaker than worded. The vertical stretch ratio of the 8-parameter fit, <<p_k8gt>> with GT masks (<<p_k8sam>> with the chain's masks), includes 1 at every one of the <<c_seeds>> seeds. The oracle scale ratio to SAM 3D's own pose scale, <<p_srgt>> with GT masks, excludes 1 at <<p_srgt_s>> % of the seeds (<<p_srsam>> with the chain's masks: at <<p_srsam_s>> %). Neither was used in a rule.
* Amendment A2 item 4 (the pruning), by the share of the <<c_pool>> pooled resamples of the categories in which the TRUE x ORACLE score is above plane closing's: V_tight <<a4_tight>> %, so V_tight out is stable; V_mesh <<a4_mesh>> %, so V_mesh in is stable; V_close <<a4_close>> %. V_close stays by the rule as written (<<a4_ct>> against <<a4_pl>>), but its place on the candidate list is close to a coin flip. The list is not changed: the rule was fixed before, and an extra candidate costs power, not validity.
* Order of events. It holds by commit time and by ancestry (all CST: declaration <<ev_decl>>, reading <<ev_read>>, rows <<ev_rows>>, tables <<ev_tab>>, A1 <<ev_a1>>, section 1 <<ev_s1>>). Two limits. Commit <<ev_ren_h>> (<<ev_ren>>), after A1 and <<ev_gap>> seconds before section 1, renamed the interval columns of <<ev_n_ren>> table files (header only, every number identical) and committed <<ev_n_new>> table files for the first time. And the repository cannot show that A1 was written before the planner read a ceiling number: the tables were committed at <<ev_tab>> CST, the planner's file of A1 is stamped <<ev_stamp>> CST; that the planner had not read them is the planner's statement.

Checker after the report. On 2026-12-06, after the report, the checker was changed (commit 1750548c) so that section 1 ends at the next heading of its level instead of at the end of the file, because a note or a later section added after section 1 made its document-number check and its comparison with the commit of section 1 fail; a test for this was added. The <<c_mt>> deliberate defects were run again on the changed checker: <<c_mc>> of <<c_mt>> caught, and `results/s3dfit/indep_ceil/mutation_check.json` is unchanged by the re-run.
"""

TEMPLATES = {"n1": dict(text=N1, doc="easy", head="### 3.8 Independent re-derivation", level=3),
             "n2": dict(text=N2, doc="easy", head="### 7.10 Independent re-derivation", level=3),
             "n3": dict(text=N3, doc="fit", head="## 1A. Independent check of section 1", level=2)}

# literal text that may hold a digit: the date, references to sections / items / sentences of the documents, the constants of the registered rules and of the report's classes, one commit.
# (every other digit of a note must come from a placeholder; a digit that touches a letter, as in T1, w0.75, lidar_v3b, SAM8, is a name and is ignored)
ALLOWED_LITERAL = [r"2026-12-06", r"^### (?:3\.8|7\.10)\b", r"\bcondition 2\b", r"\b10 %, 15 %", r"\b3\.5 \(Q1\)", r"\b(?:includes|excludes) 1\b",
                   r"\bsections? \d+[A-Za-z]?\b", r"\bitems? \d+(?: and \d+)?\b", r"\b[Aa]mendment A2\b",
                   r"\b(?:3\.2 to 3\.6 and 4|5\.3, 5\.4, 5\.8 and 5\.8a|7\.[2-4]|7\.9|1\.[0-7]|1\.0 and 0\.4)\b",       # sections of the documents and the labels of the sentences
                   r"\bthe 2\.5 % that would\b", r"\bbelow 10 % at stock\b", r"\babove 15 %", r"\+-2 %",                                   # the registered rules of the DEV guards
                   r"\b20 mL\b", r"\b8-parameter\b", r"\b2 mm\b", r"\bT_k\b",
                   r"\b99 % or more of the seeds\b", r"\bat most 1 % pooled\b", r"\b1 % to 2\.5 % pooled\b", r"\b80 % to 99 % of the seeds\b", r"\bbelow 80 %",      # the classes of the report
                   r"\bthe nine items below 20 mL 13 to 26 points\b", r"\bis already 19 %",                                              # inside the S15 quote block (checked against the sentence)
                   r"\bcommit 1750548c\b"]

SENTENCE_IDS = ["S03", "S06", "S07", "S10", "S14", "S15", "S16", "S18", "S19"]


# ----------------------------------------------------------------------------------------------- formatting
def fi(x) -> str:
    return str(int(round(float(x))))


def fsp(x) -> str:
    return f"{int(round(float(x))):,}".replace(",", " ")


def ff(x, n: int) -> str:
    s = f"{float(x):.{n}f}"
    return s[1:] if s.startswith("-") and float(s) == 0 else s


def fs(x, n: int) -> str:
    return f"{float(x):+.{n}f}"


def fpc(x, n: int = 1) -> str:
    return ff(100.0 * float(x), n)


def iv(p, lo, hi, n: int = 1) -> str:
    return f"{ff(p, n)} [{ff(lo, n)}, {ff(hi, n)}]"


def jload(p) -> dict:
    return json.loads(Path(p).read_text())


def rcsv(p) -> pd.DataFrame:
    return pd.read_csv(p, keep_default_na=False)


def tokens(text: str) -> list[str]:
    return re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?", text)


def has_token(text: str, tok: str) -> bool:
    return re.search(r"(?<![\w.])" + re.escape(tok) + r"(?![\d])", text) is not None


class Reg:
    """The bound values (placeholder -> printed text, source, key, rule) and the facts the wording relies on."""

    def __init__(self):
        self.v: dict[str, dict] = {}
        self.facts: list[dict] = []
        self.report_of: dict[str, str] = {}

    def put(self, name, printed, source, key, rule="", kind="file", report=None):
        assert name not in self.v, name
        self.v[name] = dict(name=name, printed=str(printed), source=source, key=key, rule=rule, kind=kind, report=report)

    def fact(self, name, ok, source, key, rule=""):
        self.facts.append(dict(name=name, ok=bool(ok), source=source, key=key, rule=rule))


def rel(p, P) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path(P["repo"]).resolve()))
    except ValueError:
        return str(p)


def block(text: str, head_re: str, level: int) -> str | None:
    """From the first heading line that matches head_re to the next heading of the same or a higher level (or the end of the text)."""
    lines = text.split("\n")
    i0 = next((i for i, ln in enumerate(lines) if re.match(head_re, ln)), None)
    if i0 is None:
        return None
    stop = re.compile(r"^#{1,%d} " % level)
    i1 = next((i for i in range(i0 + 1, len(lines)) if stop.match(lines[i])), len(lines))
    return "\n".join(lines[i0:i1])


def git(P, *args) -> tuple[int, str]:
    r = subprocess.run(["git", *args], cwd=P["repo"], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


# ----------------------------------------------------------------------------------------------- the values of the three notes
def values_dev(R: Reg, P: dict) -> None:
    D = Path(P["dev"])
    vd, fc, mc = jload(D / "verdict.json"), jload(D / "freeze_check.json"), jload(D / "mutation_check.json")
    ls, rs = rcsv(D / "label_stability.csv"), rcsv(D / "readings_sensitivity.csv")
    report = (D / "indep_report.md").read_text()
    S = rel(D / "verdict.json", P)
    parts = vd["per_part"]
    keys = ["1_point_statistics_vs_tables_csv", "2_freeze", "3_verdict_and_selection", "4_intervals", "5_doc", "6_order_of_events"]
    R.put("d_n", fi(vd["n_compared"]), S, "n_compared", "integer")
    for i, k in enumerate(keys, 1):
        R.put(f"d_p{i}", fi(parts[k]["n_compared"]), S, f"per_part.{k}.n_compared", "integer")
    R.fact("dev parts sum to n_compared", sum(parts[k]["n_compared"] for k in keys) == vd["n_compared"], S, "per_part", "sum of the six parts")
    R.put("d_dis", fi(vd["n_disagreements"]), S, "n_disagreements", "integer")
    R.fact("dev: no disagreement", vd["n_disagreements"] == 0 and all(parts[k]["n_disagreements"] == 0 for k in keys), S, "n_disagreements", "total and every part 0")
    m = re.match(r"(\d+) passed", vd["tests"]["summary"])
    R.put("d_tests", m.group(1), S, "tests.summary", "count before 'passed'")
    R.fact("dev: tests all passed", bool(m) and "failed" not in vd["tests"]["summary"] and vd["tests"]["returncode"] == 0, S, "tests", "no 'failed', returncode 0")
    SM = rel(D / "mutation_check.json", P)
    for name, key in (("d_mc", "caught"), ("d_mt", "mutants"), ("d_mcode", "code_mutants"), ("d_mdata", "data_mutants")):
        R.put(name, fi(mc[key]), SM, key, "integer")
    R.fact("dev: every deliberate defect caught, verdict.json agrees with mutation_check.json", mc["caught"] == mc["mutants"] and mc["survived"] == []
           and all(vd["mutation_check"][k] == mc[k] for k in ("mutants", "caught", "code_mutants", "data_mutants")), SM, "caught, survived", "caught == mutants, no survivor, same numbers in verdict.json")
    SF = rel(D / "freeze_check.json", P)
    sc16 = fc["scores_16"]
    R.put("d_n16", fi(len(sc16)), SF, "scores_16", "number of entries")
    R.fact("dev: the 16 in-sample scores agree with the committed tables and the freeze file", all(x["agrees_tables"] and x["agrees_frozen"] for x in sc16.values()) and fc["frozen_arm_point_scores_reproduced"], SF, "scores_16.*.agrees_*", "all true")
    t1 = fc["t1_recomputed"]
    R.put("d_t1", t1["name"], SF, "t1_recomputed.name", "text")
    R.put("d_t2", fc["frozen_arms"]["T2"]["name"], SF, "frozen_arms.T2.name", "text")
    R.put("d_t3", fc["frozen_arms"]["T3"]["name"], SF, "frozen_arms.T3.name", "text")
    R.fact("dev: T1 is the unique lowest, as frozen", t1["tied_within_tolerance"] == [t1["name"]] and fc["frozen_arms"]["T1"]["name"] == t1["name"] and fc["t1_choice_reproduced"] and vd["freeze"]["t1"] == t1["name"], SF, "t1_recomputed.tied_within_tolerance", "one name, equal to the frozen T1")
    R.put("d_t1s", ff(t1["best_score"], 2), SF, "t1_recomputed.best_score", "2 decimals")
    R.put("d_margin", ff(t1["margin_to_runner_up"], 2), SF, "t1_recomputed.margin_to_runner_up", "2 decimals", report=report)
    R.fact("dev: margin = runner-up score minus best score", abs(t1["margin_to_runner_up"] - (t1["runner_up_score"] - t1["best_score"])) < 1e-9, SF, "t1_recomputed", "difference of the two scores")
    R.put("d_tol", ff(t1["tolerance"], 1), SF, "t1_recomputed.tolerance", "1 decimal (the tie tolerance of A3 item 2)")
    v6 = vd["verdict_0_6"]
    R.fact("dev: the registered label WORSE is reproduced", vd["verdict_0_6_reproduced"] is True and v6["label"] == "WORSE" == v6["committed_label"], S, "verdict_0_6.label", "WORSE, equal to the committed label")
    R.put("d_lo_reg", fs(v6["diff_interval_registered_seed"][0], 4), S, "verdict_0_6.diff_interval_registered_seed[0]", "signed, 4 decimals")
    R.put("d_lo_abs", ff(v6["diff_interval_registered_seed"][0], 4), S, "verdict_0_6.diff_interval_registered_seed[0]", "4 decimals")
    row = ls[(ls["context"] == "gt/B/all46/all") & (ls["procedure"] == "loco")].iloc[0]
    L = v6["label_stability"]
    SL = rel(D / "label_stability.csv", P)
    R.put("d_seeds", fi(row["seeds"]), SL, "gt/B/all46/all loco: seeds", "integer")
    R.put("d_lo_mean", ff(row["lo_mean"], 4), SL, "gt/B/all46/all loco: lo_mean", "4 decimals")
    R.put("d_lo_sd", ff(row["lo_sd"], 4), SL, "gt/B/all46/all loco: lo_sd", "4 decimals")
    R.put("d_null", fi(row["seeds_null"]), SL, "gt/B/all46/all loco: seeds_null", "integer")
    R.fact("dev: label_stability.csv agrees with verdict.json", int(row["seeds"]) == L["seeds"] and int(row["seeds_null"]) == L["seeds_with_lo_at_or_below_0"] and int(row["seeds_worse"]) == L["seeds_with_lo_above_0"]
           and abs(row["lo_mean"] - L["lo_mean"]) < 1e-9 and abs(row["lo_sd"] - L["lo_sd"]) < 1e-9, SL, "row gt/B/all46/all loco", "seeds, seeds_null, seeds_worse, lo_mean, lo_sd")
    R.put("d_B", fsp(L["pooled_replicates"] / L["seeds"]), S, "verdict_0_6.label_stability.pooled_replicates / seeds", "pooled replicates over seeds, thousands with a space")
    R.put("d_pooled", fsp(L["pooled_replicates"]), S, "verdict_0_6.label_stability.pooled_replicates", "integer, thousands with a space")
    R.put("d_share", fpc(L["share_below_0"], 2), S, "verdict_0_6.label_stability.share_below_0", "percent, 2 decimals")
    R.fact("dev: more than 2.5 % of the pooled replicates are below 0 (the exact lower end is not above 0)", L["share_below_0"] > 0.025, S, "verdict_0_6.label_stability.share_below_0", "> 0.025")
    R.put("d_ex_lo", ff(L["lo_mean"], 3), S, "verdict_0_6.label_stability.lo_mean", "3 decimals; the report calls the exact interval 'about [-0.008, 10.92]'", kind="file + report text", report=report)
    R.put("d_ex_hi", ff(L["hi_mean"], 2), S, "verdict_0_6.label_stability.hi_mean", "2 decimals", kind="file + report text", report=report)
    R.fact("dev: the report states the exact interval about [-0.008, 10.92] (NULL)", "[-0.008, 10.92] (NULL)" in report, rel(D / "indep_report.md", P), "text", "the phrase is in the report")
    R.put("d_score", ff(v6["score"], 1), S, "verdict_0_6.score", "1 decimal")
    R.put("d_plane", ff(v6["plane_score"], 1), S, "verdict_0_6.plane_score", "1 decimal")
    R.put("d_fb", fi(v6["folds_no_candidate"]), S, "verdict_0_6.folds_no_candidate", "integer")
    R.put("d_folds", fi(v6["folds"]), S, "verdict_0_6.folds", "integer")
    R.put("d_adm", fi(v6["n_admissible_on_all_rows"]), S, "verdict_0_6.n_admissible_on_all_rows", "integer")
    R.put("d_nitems", re.search(r"all(\d+)", v6["label_stability"]["context"]).group(1), S, "verdict_0_6.label_stability.context", "the number in 'all46' (the GT rows of the context)")
    R.put("d_signed", fs(v6["signed_ip_v3b"][0], 1), S, "verdict_0_6.signed_ip_v3b[0]", "signed, 1 decimal")
    R.fact("dev: condition 2 fails", v6["condition_2"] is False, S, "verdict_0_6.condition_2", "false")
    SR = rel(D / "readings_sensitivity.csv", P)
    g2 = rs[rs["reading"].str.startswith("G2: a category's median read as the worse sensor's median")].iloc[0]
    R.put("d_g2c", fi(g2["fold_choices_changed"]), SR, "G2 worse-sensor row: fold_choices_changed", "integer")
    R.put("d_g2t", fi(g2["fold_choices_total"]), SR, "G2 worse-sensor row: fold_choices_total", "integer")
    R.put("d_g2l", fi(g2["loco_scores_changed"]), SR, "G2 worse-sensor row: loco_scores_changed", "integer")
    R.put("d_g2lo", ff(g2["primary_diff_lo"], 2), SR, "G2 worse-sensor row: primary_diff_lo", "2 decimals")
    R.put("d_g2lab", g2["primary_label"], SR, "G2 worse-sensor row: primary_label", "text")
    others = rs[rs["reading"].str.match(r"^(G1: |G2: 'below|G2: 'above|rule: 'within 0\.3)")]
    R.fact("dev: the four boundary readings (G1 +-2, G2 10 and 15, 0.3 strict) change no fold choice and no label", len(others) == 4 and (others["fold_choices_changed"] == 0).all() and (others["primary_label"] == "WORSE").all(),
           SR, "rows G1, G2 below 10, G2 above 15, rule 0.3", "four rows, fold_choices_changed 0, primary_label WORSE")
    R.fact("dev: the primary row changes nothing and the label is WORSE", rs[rs["reading"] == "primary"]["fold_choices_changed"].iloc[0] == 0 and g2["primary_label"] == "NULL", SR, "primary row", "0 changed; and the G2 row prints NULL")
    w6 = ls[(ls["context"].isin(["gt/B/without6/all", "gt/B/without6/ge20"])) & (ls["procedure"] == "loco")]
    R.put("d_w6", fi(w6["seeds_worse"].iloc[0]), SL, "gt/B/without6/all loco: seeds_worse", "integer")
    R.fact("dev: the two read-outs without the six flagged scenes print WORSE at every seed", len(w6) == 2 and (w6["seeds_worse"] == w6["seeds"]).all() and (w6["seeds"] == row["seeds"]).all(), SL, "gt/B/without6/{all,ge20} loco", "seeds_worse == seeds == 100")


def values_test(R: Reg, P: dict) -> None:
    T = Path(P["test"])
    vt, mt, ts = jload(T / "verdict.json"), jload(T / "mutation_check.json"), jload(T / "tests_summary.json")
    st, it, rt, ss = rcsv(T / "statements.csv"), rcsv(T / "item3_intervals.csv"), rcsv(T / "reading_table.csv"), rcsv(T / "seed_summary.csv")
    report = (T / "indep_report.md").read_text()
    S = rel(T / "verdict.json", P)
    keys = ["1_arms_and_point_statistics", "2_intervals", "3_statements_and_item3_intervals", "4_counts_and_gates", "5_doc", "6_order_of_events"]
    R.put("t_n", fi(vt["n_compared"]), S, "n_compared", "integer")
    for i, k in enumerate(keys, 1):
        R.put(f"t_p{i}", fi(vt["parts"][k]["n_compared"]), S, f"parts.{k}.n_compared", "integer")
    R.fact("test parts sum to n_compared", sum(vt["parts"][k]["n_compared"] for k in keys) == vt["n_compared"], S, "parts", "sum of the six parts")
    R.put("t_dis", fi(vt["n_disagreements"]), S, "n_disagreements", "integer")
    R.fact("test: no disagreement", vt["n_disagreements"] == 0 and all(vt["parts"][k]["n_disagreements"] == 0 for k in keys), S, "n_disagreements", "total and every part 0")
    R.put("t_tests", fi(ts["passed"]), rel(T / "tests_summary.json", P), "passed", "integer")
    R.fact("test: tests all passed", ts["failed"] == 0 and ts["returncode"] == 0 and vt["tests"]["passed"] == ts["passed"], rel(T / "tests_summary.json", P), "failed, returncode", "0, 0, same count in verdict.json")
    SM = rel(T / "mutation_check.json", P)
    for name, key in (("t_mc", "caught"), ("t_mt", "mutants"), ("t_mcode", "code_mutants"), ("t_mdata", "data_mutants")):
        R.put(name, fi(mt[key]), SM, key, "integer")
    R.fact("test: every deliberate defect caught, verdict.json agrees with mutation_check.json", mt["caught"] == mt["mutants"] and mt["survived"] == [] and all(vt["mutation_check"][k] == mt[k] for k in ("mutants", "caught", "code_mutants", "data_mutants")), SM, "caught, survived", "caught == mutants, no survivor")
    R.put("t_seeds", fi(vt["seed_flip_rates"]["n_seeds"]), S, "seed_flip_rates.n_seeds", "integer")
    R.put("t_B", fsp(vt["seed_flip_rates"]["B"]), S, "seed_flip_rates.B", "integer, thousands with a space")
    k11 = rt[rt["K"] == 11]
    R.put("t_multi", fsp(k11["n_multisets"].iloc[0]), rel(T / "reading_table.csv", P), "n_multisets (K = 11)", "integer, thousands with a space", report=report)
    R.put("t_K", fi(11), rel(T / "reading_table.csv", P), "K", "the largest number of categories of a context (all items)")
    R.fact("test: one multiset count for K = 11, the report prints it", k11["n_multisets"].nunique() == 1 and "352 716 for 11 categories" in report and int(k11["n_multisets"].iloc[0]) == 352716, rel(T / "indep_report.md", P), "text", "352 716 for 11 categories")
    R.fact("test: the largest K of the table is 11", int(rt["K"].max()) == 11, rel(T / "reading_table.csv", P), "K", "max 11")
    SS = rel(T / "statements.csv", P)
    for arm in ("T1", "T2", "T3"):
        for mk, tag in (("gt", "gt"), ("sam", "sam")):
            r = st[(st["arm"] == arm) & (st["masks"] == mk)].iloc[0]
            R.put(f"s_{tag}{arm[1]}", ff(r["p_diff_ge0"], 5), SS, f"{arm} {mk}/all: p_diff_ge0", "5 decimals")
    R.put("s_tail", ff(st["p_holds_needs_p_ge0_below"].iloc[0], 3), SS, "p_holds_needs_p_ge0_below", "3 decimals")
    R.fact("test: six statements, all 'does not hold', at no seed does one hold", len(st) == 6 and st["verdict"].str.startswith("does not hold").all() and (st["seed_share_holds"] == 0).all() and vt["statements_reproduced"]["n"] == 6 == vt["statements_reproduced"]["of"],
           SS, "verdict, seed_share_holds", "six rows, verdict starts with 'does not hold', seed_share_holds 0")
    R.fact("test: every statement needs p_diff_ge0 below the tail (none does)", (st["p_diff_ge0"] > st["p_holds_needs_p_ge0_below"]).all(), SS, "p_diff_ge0", "> 0.025 in all six rows")
    SI = rel(T / "item3_intervals.csv", P)
    for i, r in it.iterrows():
        R.put(f"i{i}_label", r["label"], SI, f"row {i}: label", "text")
        R.put(f"i{i}_printed", r["printed"], SI, f"row {i}: printed", "text (as printed in the committed table)")
        R.put(f"i{i}_p", ff(r["p_other_side"], 5), SI, f"row {i}: p_other_side", "5 decimals")
        R.put(f"i{i}_share", fpc(r["seed_share_excludes0"], 1), SI, f"row {i}: seed_share_excludes0", "percent, 1 decimal")
        R.put(f"i{i}_class", r["label_robust"], SI, f"row {i}: label_robust", "text")
        q = rt[(rt["group"] == r["group"]) & (rt["masks"] == r["masks"]) & (rt["pop"] == r["pop"]) & (rt["name"] == r["name"])]
        R.fact(f"test: item-3 row {i} equals its row of reading_table.csv", len(q) == 1 and q["label"].iloc[0] == r["label_robust"] and abs(float(q["p_other_side"].iloc[0]) - float(r["p_other_side"])) < 1e-12 and bool(r["matches_quoted"]),
               SI, f"row {i}", "label, p_other_side and matches_quoted agree with reading_table.csv")
    R.fact("test: the six intervals are the report's order: T1-R0 gt, T1-R0 sam, T1-C2 sam ge20, group I T1-C1, group II T1-C2, group I C1-C2", [(r["group"], r["masks"], r["pop"], r["name"]) for _, r in it.iterrows()]
           == [("all", "gt", "all", "T1-R0"), ("all", "sam", "all", "T1-R0"), ("all", "sam", "ge20", "T1-C2"), ("I", "gt", "ge20", "T1-C1"), ("II", "sam", "all", "T1-C2"), ("I", "gt", "all", "C1-C2")], SI, "group, masks, pop, name", "the order of the rows")
    R.fact("test: the classes of the six intervals are edge, edge, edge, robust, robust, robust", list(it["label_robust"]) == ["edge", "edge", "edge", "robust", "robust", "robust"], SI, "label_robust", "as listed")
    RT = rel(T / "reading_table.csv", P)
    t1c2 = rt[(rt["group"] == "all") & (rt["name"] == "T1-C2")]
    R.fact("test: of the four all-groups contexts of T1 - C2 only the chain's masks at 20 mL and above exclude 0", len(t1c2) == 4 and list(t1c2[t1c2["reg_reading"] != "includes 0"][["masks", "pop"]].itertuples(index=False, name=None)) == [("sam", "ge20")], RT, "T1-C2, group all: reg_reading", "exactly one row excludes 0")
    g = it.iloc[3:6]
    R.put("g_kmin", fi(rt[(rt["group"].isin(["I", "II"]))].merge(g[["group", "masks", "pop", "name"]], on=["group", "masks", "pop", "name"])["K"].min()), RT, "K of the three group rows", "smallest K")
    R.put("g_kmax", fi(rt[(rt["group"].isin(["I", "II"]))].merge(g[["group", "masks", "pop", "name"]], on=["group", "masks", "pop", "name"])["K"].max()), RT, "K of the three group rows", "largest K")
    c1 = rt[(rt["name"] == "C1-R0") & (rt["group"] == "all") & (rt["pop"] == "all")].set_index("masks")
    for mk, tag in (("gt", "gt"), ("sam", "sam")):
        r = c1.loc[mk]
        R.put(f"c_{tag}_p", ff(r["p_ge0"], 5), RT, f"C1-R0 {mk}/all/all: p_ge0", "5 decimals")
        R.put(f"c_{tag}_pt", ff(r["point"], 1), RT, f"C1-R0 {mk}/all/all: point", "1 decimal")
        R.put(f"c_{tag}_reg", fs(r["reg_hi"], 3), RT, f"C1-R0 {mk}/all/all: reg_hi", "signed, 3 decimals")
        R.put(f"c_{tag}_ex", fs(r["exact_hi"], 4), RT, f"C1-R0 {mk}/all/all: exact_hi", "signed, 4 decimals")
        R.put(f"c_{tag}_sh", fpc(float(r["share_improving"]) + float(r["share_worsening"]), 1), RT, f"C1-R0 {mk}/all/all: share_improving + share_worsening", "percent, 1 decimal")
    R.fact("test: C1 - R0, all items: the registered interval includes 0 with GT masks and excludes it with the chain's masks; at B = infinity neither excludes 0; both probabilities are above the tail",
           c1.loc["gt", "reg_reading"] == "includes 0" and c1.loc["sam", "reg_reading"] == "improving" and c1.loc["gt", "exact_reading"] == "includes 0" == c1.loc["sam", "exact_reading"]
           and float(c1.loc["gt", "p_ge0"]) > 0.025 and float(c1.loc["sam", "p_ge0"]) > 0.025 and float(c1.loc["gt", "exact_hi"]) > 0 and float(c1.loc["sam", "exact_hi"]) > 0 and float(c1.loc["gt", "reg_hi"]) > 0 > float(c1.loc["sam", "reg_hi"]),
           RT, "C1-R0 rows", "reg_reading, exact_reading, p_ge0, exact_hi, reg_hi")
    # the first event's own check states the same: the four subsections of docs/VOL_DIAL.md that carry the two probabilities
    vol = Path(P["vol"]).read_text()
    for sec, extra in (("5.3", []), ("5.4", []), ("5.8", ["+0.066", "-6.7 [-10.3, -0.1]", "-6.8 [-10.3, +0.1]"]), ("5.8a", ["+0.0031", "+0.0222", "-0.146"])):
        b = block(vol, r"^### %s " % re.escape(sec), 3) or ""
        R.fact(f"VOL_DIAL {sec} carries 0.02513 and 0.02501 (and {', '.join(extra) if extra else 'nothing else'})", all(s in b for s in ["0.02513", "0.02501"] + extra), rel(P["vol"], P), f"### {sec}", "the strings are in the subsection")
    R.fact("VOL_DIAL: the exact probabilities of the second event's check round to the same two numbers", ff(c1.loc["gt", "p_ge0"], 5) == "0.02513" and ff(c1.loc["sam", "p_ge0"], 5) == "0.02501", RT, "p_ge0", "0.02513, 0.02501")
    easy = Path(P["easy"]).read_text()
    b74 = block(easy, r"^### 7\.4 ", 3) or ""
    R.fact("S3D_EASY 7.4 calls the groups descriptive", "descriptive" in b74.split("\n")[0], rel(P["easy"], P), "### 7.4 heading", "the word is in the heading")
    b73 = block(easy, r"^### 7\.3 ", 3) or ""
    R.fact("S3D_EASY 7.3 has the column 'minus R0'", "minus R0" in b73, rel(P["easy"], P), "### 7.3", "the string is in the subsection")
    # the stability of the printed first decimals, from seed_summary.csv (the rows that section 7 prints) and the report
    six = {"C1", "C2", "R0", "T1", "T2", "T3"}
    parts = ss["name"].str.split("-", n=1, expand=True)
    arm_ok = ss["kind"].eq("arm") & ss["field"].isin(["score", "median_ip", "median_v3b"]) & ((ss["group"] == "all") | ss["name"].isin(six))
    cmp_ok = ss["kind"].eq("cmp") & ss["field"].eq("diff") & ((ss["group"] == "all") | (parts[0].isin(six) & parts[1].isin(six)))
    m = ss[arm_ok | cmp_ok]
    n, same, half = len(m), int((m["share_same_print"] >= 0.999).sum()), int((m["share_same_print"] < 0.5).sum())
    SSn = rel(T / "seed_summary.csv", P)
    R.put("m_n", fi(n), SSn, "rows of section 7's printed ends", "count of the masked rows", report=report)
    R.put("m_same", fi(same), SSn, "share_same_print >= 0.999", "count", report=report)
    R.put("m_same_pc", fpc(same / n, 0), SSn, "share_same_print >= 0.999", "percent of the printed ends, 0 decimals")
    R.put("m_half", fi(half), SSn, "share_same_print < 0.5", "count", report=report)
    R.put("m_half_pc", fpc(half / n, 0), SSn, "share_same_print < 0.5", "percent of the printed ends, 0 decimals")
    R.put("m_mean", ff(m["share_same_print"].mean(), 2), SSn, "share_same_print", "mean, 2 decimals", report=report)
    R.put("m_sd_med", ff(m["seed_sd"].median(), 3), SSn, "seed_sd", "median, 3 decimals", report=report)
    R.put("m_sd_max", ff(m["seed_sd"].max(), 2), SSn, "seed_sd", "maximum, 2 decimals", report=report)
    R.fact("test: the report prints the same stability numbers (912, 373, 185, 0.78, 0.028, 1.35)", all(s in report for s in (f"Of the {n} interval ends", f"{same} print the same first decimal at every seed", f"{half} at fewer than half", "mean share 0.78", "0.028 points at the median and 1.35 at most")),
           rel(T / "indep_report.md", P), "section 3 (c)", "the numbers are in the paragraph")


def values_ceil(R: Reg, P: dict) -> None:
    C = Path(P["ceil"])
    vc, mc, ts = jload(C / "verdict.json"), jload(C / "mutation_check.json"), jload(C / "tests_summary.json")
    ir = rcsv(C / "part2_interval_robustness.csv")
    a2 = rcsv(C / "part2_A2_pruning_robustness.csv")
    sm = rcsv(C / "part2_single_median_robustness.csv")
    se = rcsv(C / "part6_sentences.csv")
    gf = jload(C / "part7_git_facts.json")
    report = (C / "indep_report.md").read_text()
    S = rel(C / "verdict.json", P)
    R.put("c_n", fi(vc["n_compared"]), S, "n_compared", "integer")
    for i in range(1, 8):
        R.put(f"c_p{i}", fi(vc["parts"][str(i)]["n_compared"]), S, f"parts.{i}.n_compared", "integer")
    R.fact("ceil parts sum to n_compared", sum(vc["parts"][str(i)]["n_compared"] for i in range(1, 8)) == vc["n_compared"], S, "parts", "sum of the seven parts")
    R.put("c_dis", fi(vc["n_disagreements"]), S, "n_disagreements", "integer")
    R.fact("ceil: no disagreement", vc["n_disagreements"] == 0 and all(vc["parts"][str(i)]["n_disagreements"] == 0 for i in range(1, 8)), S, "n_disagreements", "total and every part 0")
    m = re.match(r"(\d+) passed", ts["summary"])
    R.put("c_tests", m.group(1), rel(C / "tests_summary.json", P), "summary", "count before 'passed'")
    R.fact("ceil: the report's tests all passed", ts["returncode"] == 0 and "failed" not in ts["summary"] and vc["tests"]["summary"] == ts["summary"], rel(C / "tests_summary.json", P), "summary, returncode", "no 'failed', returncode 0")
    SM = rel(C / "mutation_check.json", P)
    for name, key in (("c_mc", "caught"), ("c_mt", "mutants"), ("c_mcode", "code_mutants"), ("c_mdata", "data_mutants")):
        R.put(name, fi(mc[key]), SM, key, "integer")
    R.fact("ceil: every deliberate defect caught (the report's run and the re-run give the same file), verdict.json agrees", mc["caught"] == mc["mutants"] == 93 and mc["survived"] == [] and all(vc["mutants"][k] == mc[k] for k in ("mutants", "caught", "code_mutants", "data_mutants")),
           SM, "caught, survived", "93 of 93, no survivor, same numbers in verdict.json")
    rc, _ = git(P, "diff", "--quiet", "--", "results/s3dfit/indep_ceil/mutation_check.json")
    R.fact("ceil: mutation_check.json is unchanged in the worktree (the re-run on the changed checker wrote the same file)", rc == 0, SM, "git diff --quiet", "no difference to HEAD")
    rc1, typ = git(P, "cat-file", "-t", "1750548c")
    rc2, files = git(P, "show", "--name-only", "--format=", "1750548c")
    R.fact("ceil: commit 1750548c exists and touches the checker and its test only", rc1 == 0 and typ == "commit" and sorted(files.split("\n")) == ["pipeline/tests/test_s3dfit_ceil_indep.py", "pipeline/tools/s3dfit_ceil_indep.py"], "git", "1750548c", "commit, two files")
    row_files_ok = all((Path(P["repo"]) / "results/s3dfit/ceil" / f).exists() for f in ("item_rows.csv", "align_rows.csv", "extent_rows.csv", "placement_rows.csv"))
    R.fact("ceil: the four row files named in the note exist", row_files_ok, "results/s3dfit/ceil", "item_rows, align_rows, extent_rows, placement_rows", "exist")
    # the classes
    summ = vc["interval_robustness"]["summary"]
    SI = rel(C / "verdict.json", P)
    R.put("c_prim", fi(summ["n_readings_primary_context"]), SI, "interval_robustness.summary.n_readings_primary_context", "integer")
    R.put("c_rob", fi(summ["by_label_primary_context"]["robust"]), SI, "interval_robustness.summary.by_label_primary_context.robust", "integer")
    R.put("c_thin", fi(summ["by_label_primary_context"]["thin margin"]), SI, "interval_robustness.summary.by_label_primary_context.thin margin", "integer")
    R.put("c_seedsens", fi(summ["by_label_primary_context"]["seed-sensitive"]), SI, "interval_robustness.summary.by_label_primary_context.seed-sensitive", "integer")
    R.put("c_all", fi(summ["n_readings_all_contexts"]), SI, "interval_robustness.summary.n_readings_all_contexts", "integer")
    for name, key in (("c_all_rob", "robust"), ("c_all_thin", "thin margin"), ("c_all_ss", "seed-sensitive"), ("c_all_fr", "fragile")):
        R.put(name, fi(summ["by_label_all_contexts"][key]), SI, f"interval_robustness.summary.by_label_all_contexts.{key}", "integer")
    design = vc["interval_robustness"]["design"]
    R.put("c_seeds", fi(design["own_seeds"]), SI, "interval_robustness.design.own_seeds", "integer")
    R.put("c_B", fsp(design["B"]), SI, "interval_robustness.design.B", "integer, thousands with a space")
    R.put("c_pool", fsp(a2["n_replicates"].iloc[0]), rel(C / "part2_A2_pruning_robustness.csv", P), "n_replicates", "integer, thousands with a space")
    R.fact("ceil: the pooled replicates are seeds times B", int(a2["n_replicates"].iloc[0]) == design["own_seeds"] * design["B"] and int(summ["n_readings_primary_context"]) == sum(summ["by_label_primary_context"].values()) and int(summ["n_readings_all_contexts"]) == sum(summ["by_label_all_contexts"].values()), SI, "design, summary", "200 x 10 000; the labels sum to the readings")
    R.put("c_nitems", re.search(r"all(\d+)", "gt/B/all46/all").group(1), rel(C / "part2_interval_robustness.csv", P), "context gt/B/all46/all", "the number in 'all46'")
    SC = rel(C / "part2_interval_robustness.csv", P)
    plist = vc["interval_robustness"]["primary_context_gt_B_all46_all"]
    parsed = [dict(zip(("table", "context", "config", "stat"), e["reading"].split(" ")), label=e["label"]) for e in plist]
    prim = pd.DataFrame(parsed).merge(ir, on=["table", "context", "config", "stat"], how="left")
    R.fact("ceil: the 26 readings of the verdict's primary context are rows of part2_interval_robustness.csv that exclude 0, with the verdict's class and its class counts",
           len(prim) == len(plist) == summ["n_readings_primary_context"] and bool(prim["robustness"].notna().all()) and bool((prim["robustness"] == prim["label"]).all()) and bool((prim["committed_reading"] != "includes 0").all())
           and prim["robustness"].value_counts().to_dict() == summ["by_label_primary_context"], SC, "verdict primary_context_gt_B_all46_all", "26 rows; robust 22, thin margin 3, seed-sensitive 1")
    allx = ir[ir["committed_reading"] != "includes 0"]
    R.fact("ceil: over all contexts 376 readings exclude 0 with the verdict's class counts", len(allx) == summ["n_readings_all_contexts"] and allx["robustness"].value_counts().to_dict() == summ["by_label_all_contexts"], SC, "committed_reading != includes 0", "376 rows; 314, 53, 6, 3")
    both = [c for c in dict.fromkeys(prim["config"]) if set(prim[(prim["config"] == c)]["robustness"]) == {"robust"} and len(prim[prim["config"] == c]) == 2]
    R.put("c_roblist", ", ".join(c.replace("|", "/") for c in both), SC, "primary context: configs with both comparisons robust", "in file order, '|' written '/'")
    R.fact("ceil: the robust readings are exactly the two comparisons of each listed configuration (11 configurations, 22 readings)", len(both) == 11 and int((prim["robustness"] == "robust").sum()) == 2 * len(both) == 22, SC, "primary context", "11 configs, 22 readings")

    def cell(cfg, stat):
        r = prim[(prim["config"] == cfg) & (prim["stat"] == stat)]
        assert len(r) == 1, (cfg, stat)
        return r.iloc[0]

    def reading(name, cfg, stat, cls):
        r = cell(cfg, stat)
        assert r["robustness"] == cls, (cfg, stat, r["robustness"])
        R.put(name, f"{iv(r['point'], r['committed_lo'], r['committed_hi'])} ({fpc(r['share_seeds_committed_side'])} %; {fpc(r['pooled_other_side_ge0'], 2)} %)", SC, f"{cfg} {stat}: point, committed_lo, committed_hi, share_seeds_committed_side, pooled_other_side_ge0",
              "'point [lo, hi] (share of seeds %; pooled other side %)', 1 decimal for the interval, 1 decimal and 2 decimals for the two shares")

    reading("k1", "TRUE|V_tight", "d_bl75", "thin margin")
    reading("k2", "SAMbest|aligned", "d_bl75", "thin margin")
    reading("k3", "SAMbest|aligned", "d_plane", "thin margin")
    reading("k4", "TRUE|V_tight", "d_plane", "seed-sensitive")
    for name, cfg, stat in (("w1", "SAM8|aligned", "d_plane"), ("w2", "SAM8|aligned", "d_bl75")):
        r = cell(cfg, stat)
        R.put(name, iv(r["point"], r["committed_lo"], r["committed_hi"]), SC, f"{cfg} {stat}: point, committed_lo, committed_hi", "1 decimal")
        R.put(name + "p", fpc(r["pooled_other_side_ge0"], 2), SC, f"{cfg} {stat}: pooled_other_side_ge0", "percent, 2 decimals")
        R.fact(f"ceil: {cfg} {stat} is robust and excluded at every seed", r["robustness"] == "robust" and float(r["share_seeds_committed_side"]) == 1.0, SC, f"{cfg} {stat}", "robust, share 1.0")
    R.put("w1s", fpc(cell("SAM8|aligned", "d_plane")["share_seeds_committed_side"]), SC, "SAM8|aligned d_plane: share_seeds_committed_side", "percent, 1 decimal")
    R.fact("ceil: SAM8/aligned minus the blend is also at 100.0 % of the seeds", fpc(cell("SAM8|aligned", "d_bl75")["share_seeds_committed_side"]) == "100.0", SC, "SAM8|aligned d_bl75", "100.0")
    incl = ir[(ir["context"] == "gt/B/all46/all") & (ir["table"] == "Q1") & (ir["config"] == "TRUE|V_close")]
    for name, stat in (("w3", "d_plane"), ("w4", "d_bl75")):
        r = incl[incl["stat"] == stat].iloc[0]
        R.put(name, iv(r["point"], r["committed_lo"], r["committed_hi"]), SC, f"TRUE|V_close {stat}: point, committed_lo, committed_hi", "1 decimal")
        R.fact(f"ceil: TRUE/V_close {stat} includes 0 at every seed", r["committed_reading"] == "includes 0" and float(r["share_seeds_below0"]) == 0.0 and float(r["share_seeds_above0"]) == 0.0 and int(r["n_seeds"]) == design["own_seeds"], SC, f"TRUE|V_close {stat}", "includes 0; no seed below or above 0")
    # A2 item 4
    SA = rel(C / "part2_A2_pruning_robustness.csv", P)
    A = a2.set_index("composition")
    R.put("a4_tight", fpc(A.loc["V_tight", "share_of_replicates_above_plane"]), SA, "V_tight: share_of_replicates_above_plane", "percent, 1 decimal")
    R.put("a4_mesh", fpc(A.loc["V_mesh", "share_of_replicates_above_plane"]), SA, "V_mesh: share_of_replicates_above_plane", "percent, 1 decimal")
    R.put("a4_close", fpc(A.loc["V_close", "share_of_replicates_above_plane"]), SA, "V_close: share_of_replicates_above_plane", "percent, 1 decimal")
    R.put("a4_ct", ff(A.loc["V_close", "true_score"], 2), SA, "V_close: true_score", "2 decimals")
    R.put("a4_pl", ff(A.loc["V_close", "plane_score"], 2), SA, "V_close: plane_score", "2 decimals")
    R.fact("ceil: by the point rule V_tight is pruned and V_mesh and V_close are not; V_close is within 0.4 to 0.6", bool(A.loc["V_tight", "point_rule_prunes"]) is True and bool(A.loc["V_mesh", "point_rule_prunes"]) is False and bool(A.loc["V_close", "point_rule_prunes"]) is False
           and 0.4 <= float(A.loc["V_close", "share_of_replicates_above_plane"]) <= 0.6, SA, "point_rule_prunes", "True, False, False; V_close share 0.40")
    # A2 item 1
    SS = rel(C / "part2_single_median_robustness.csv", P)

    def smr(masks, field):
        r = sm[sm["name"] == f"placement_vs_1 / e0 / {masks} / ip / {field}"]
        assert len(r) == 1, (masks, field)
        return r.iloc[0]

    for masks, tag in (("gt", "gt"), ("sam", "sam")):
        r = smr(masks, "k8")
        R.put(f"p_k8{tag}", iv(1 + float(r["point"]), 1 + float(r["committed_lo"]), 1 + float(r["committed_hi"]), 3), SS, f"{masks} k8: point, committed_lo, committed_hi (ratio - 1)", "1 + value, 3 decimals")
        R.fact(f"ceil: the k8 ratio ({masks} masks) includes 1 at every seed", float(r["share_seeds_below0"]) == 0.0 and float(r["share_seeds_above0"]) == 0.0 and int(r["n_seeds"]) == design["own_seeds"] and r["committed_reading"] == "includes 0", SS, f"{masks} k8", "includes 0 at every seed")
        r = smr(masks, "scale_ratio_pose")
        R.put(f"p_sr{tag}", iv(1 + float(r["point"]), 1 + float(r["committed_lo"]), 1 + float(r["committed_hi"]), 3), SS, f"{masks} scale_ratio_pose: point, committed_lo, committed_hi (ratio - 1)", "1 + value, 3 decimals")
        R.put(f"p_sr{tag}_s", fpc(r["share_seeds_committed_side"]), SS, f"{masks} scale_ratio_pose: share_seeds_committed_side", "percent, 1 decimal")
    # the sentences: the verdicts of the report and the quotes of the template (checked in check())
    SP = rel(C / "part6_sentences.csv", P)
    v = se.set_index("id")["verdict"]
    R.fact("ceil: S15 is 'not supported as written', S03 S06 S07 S10 S14 S18 S19 'supported with qualification', S16 'not checkable from the rows'",
           v["S15"] == "not supported as written" and all(v[k] == "supported with qualification" for k in ("S03", "S06", "S07", "S10", "S14", "S18", "S19")) and v["S16"] == "not checkable from the rows", SP, "verdict", "as listed")
    R.fact("ceil: the report's prose calls the thin-margin and the seed-sensitive readings 'on the edge', and has the class thresholds", "with a handful on the edge" in report and "99 % or more of 200 other seeds with at most 1 %" in report and "1 % to 2.5 %" in report,
           rel(C / "indep_report.md", P), "text", "phrases of the summary")
    R.fact("ceil: the report's seed-sensitive and fragile thresholds are 80 % and 99 % (report text)", "80 %" in report, rel(C / "indep_report.md", P), "text", "'80 %' is in the report")
    # order of events
    ev = gf["events"]
    SG = rel(C / "part7_git_facts.json", P)
    for name, key in (("ev_decl", "declaration"), ("ev_read", "reading"), ("ev_rows", "rows"), ("ev_tab", "tables"), ("ev_a1", "amendment_A1"), ("ev_s1", "section_1"), ("ev_ren", "summary_tables_renamed")):
        R.put(name, ev[key]["commit_time"][11:19], SG, f"events.{key}.commit_time", "the time of day of the commit time")
    R.put("ev_ren_h", ev["summary_tables_renamed"]["short"], SG, "events.summary_tables_renamed.short", "text")
    R.put("ev_gap", fi(ev["section_1"]["epoch"] - ev["summary_tables_renamed"]["epoch"]), SG, "events.section_1.epoch - events.summary_tables_renamed.epoch", "seconds")
    R.put("ev_n_ren", fi(len(gf["tables_changed_since_tables_commit"])), SG, "tables_changed_since_tables_commit", "number of files")
    R.put("ev_n_new", fi(len(set(gf["files_of"]["summary_tables_renamed"]) - set(gf["files_of"]["tables"]))), SG, "files_of.summary_tables_renamed minus files_of.tables", "number of files")
    R.put("ev_stamp", "13:17:51", rel(C / "indep_report.md", P), "section 8, note 2", "the stamp of the planner's file AMEND_A1.md", kind="report text", report=report)
    ck = gf["checks"]
    R.fact("ceil: the order of events holds by time and by ancestry; the rename commit lies between A1 and section 1; the renamed tables are header-only changes",
           ck["times_strictly_increasing_chain"] and ck["ancestry_chain"] and ck["summary_tables_after_A1_before_section_1"] and ck["changed_tables_header_only_numbers_identical"] and ck["late_files_in_summary_commit"], SG, "checks", "true")
    R.fact("ceil: the report states the stamp 13:17:51 of the planner's file", "13:17:51" in report, rel(C / "indep_report.md", P), "text", "the stamp is in the report")


def sentence_blocks(R: Reg, P: dict, rendered: str) -> list[dict]:
    """The quote blocks <<q:Sxx>>...<</q>> of note 3: the quoted sentence is in the doc's own words (part6_sentences.csv, column sentence), and every number of the block is in the row's text."""
    C = Path(P["ceil"])
    se = rcsv(C / "part6_sentences.csv").set_index("id")
    out = []
    for m in re.finditer(r"<<q:(S\d\d)>>(.*?)<</q>>", rendered, re.S):
        sid, body = m.group(1), m.group(2)
        row = se.loc[sid]
        pool = " ".join(str(row[c]) for c in ("where", "sentence", "evidence", "note"))
        toks = tokens(body)
        missing = [t for t in toks if not has_token(pool, t) and not has_token(pool, t.lstrip("+"))]
        quotes = re.findall(r'"([^"]+)"', body)
        q_missing = []
        for q in quotes:
            frags = [f.strip() for f in q.split(" ... ")]
            if not all(f.lower() in str(row["sentence"]).lower() for f in frags):
                q_missing.append(q)
        out.append(dict(note="n3", placeholder=f"q:{sid}", printed=" ".join(body.split())[:160], occurrences=1, source=rel(C / "part6_sentences.csv", P), key=f"{sid}: where, sentence, evidence, note",
                        rule="every number of the block is a token of the row's text; each quoted string is in the sentence", kind="report text",
                        status="ok" if not missing and not q_missing else f"MISSING numbers {missing} quotes {q_missing}", found_in_report=""))
    return out


# ----------------------------------------------------------------------------------------------- render, lint, check
def build(P: dict) -> Reg:
    R = Reg()
    values_dev(R, P)
    values_test(R, P)
    values_ceil(R, P)
    return R


def render(tmpl: str, R: Reg) -> str:
    def sub(m):
        name = m.group(1)
        if name.startswith("q:"):
            return ""
        if name not in R.v:
            raise KeyError(f"placeholder <<{name}>> is not bound")
        return R.v[name]["printed"]
    t = re.sub(r"<<(q:S\d\d)>>|<</q>>", "", tmpl)
    return re.sub(r"<<(\w+)>>", sub, t)


def lint(tmpl: str) -> list[str]:
    """The numbers of the literal text that no placeholder binds and no allowed phrase covers (quote blocks are checked against their sentences instead)."""
    t = re.sub(r"<<q:S\d\d>>.*?<</q>>", " ", tmpl, flags=re.S)
    t = re.sub(r"<<\w+>>", " ", t)
    for pat in ALLOWED_LITERAL:
        t = re.sub(pat, " ", t)
    t = re.sub(r"(?<=[A-Za-z_|^])\d[\d.]*|\d[\d.]*(?=[A-Za-z_])", " ", t)
    t = re.sub(r"\bHH:MM\b", " ", t)
    return [x for x in re.findall(r"[-+]?\d[\d.,:]*", t) if x.rstrip(".,:;)") != "0"]          # a bare 0 is the origin of the scale (includes 0, above 0), not a result


def normalise_note(text: str) -> tuple[str, str | None]:
    m = re.search(r"Note of 2026-12-06 (\d\d:\d\d) CST", text)
    return re.sub(r"(Note of 2026-12-06 )\d\d:\d\d( CST)", r"\1HH:MM\2", text), (m.group(1) if m else None)


def check(P: dict, out: Path | None = None, verbose: bool = True) -> dict:
    R = build(P)
    claims: list[dict] = []
    res = dict(notes={}, facts_failed=[], lint_leftovers={}, ok=True)
    reports = {"n1": (Path(P["dev"]) / "indep_report.md").read_text(), "n2": (Path(P["test"]) / "indep_report.md").read_text(), "n3": (Path(P["ceil"]) / "indep_report.md").read_text()}
    for nid, spec in TEMPLATES.items():
        text = spec["text"]
        rendered = render(text, R)
        left = lint(text)
        res["lint_leftovers"][nid] = left
        used = {}
        for m in re.finditer(r"<<(\w+)>>", text):
            if not m.group(1).startswith("q"):
                used[m.group(1)] = used.get(m.group(1), 0) + 1
        for name, n in used.items():
            v = R.v[name]
            printed = v["printed"]
            claims.append(dict(note=nid, placeholder=name, printed=printed, occurrences=n, source=v["source"], key=v["key"], rule=v["rule"], kind=v["kind"], status="ok",
                               found_in_report="yes" if printed in reports[nid] else "no"))
        claims += [c for c in sentence_blocks(R, P, text)] if nid == "n3" else []
        doc = Path(P[spec["doc"]]).read_text()
        found = block(doc, "^" + re.escape(spec["head"]), spec["level"])
        info = dict(document=rel(P[spec["doc"]], P), found=found is not None, equal=False, time=None, placeholders=len(used), chars=len(rendered))
        if found is not None:
            norm, tm = normalise_note(found)
            info["time"] = tm
            want = rendered.strip()
            info["equal"] = norm.strip() == want
            if not info["equal"]:
                info["diff"] = "\n".join(list(difflib.unified_diff(want.split("\n"), norm.strip().split("\n"), "render", "document", lineterm="", n=0))[:30])
        res["notes"][nid] = info
        if left or not info["found"] or not info["equal"]:
            res["ok"] = False
    for c in claims:
        if c["status"] != "ok":
            res["ok"] = False
    res["facts_failed"] = [f["name"] for f in R.facts if not f["ok"]]
    if res["facts_failed"]:
        res["ok"] = False
    res["n_placeholders_bound"] = len(R.v)
    res["n_facts"] = len(R.facts)
    res["n_claims"] = len(claims)
    unused = sorted(set(R.v) - {c["placeholder"] for c in claims})
    res["unused_values"] = unused
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        rows = claims + [dict(note="", placeholder="fact: " + f["name"], printed="", occurrences="", source=f["source"], key=f["key"], rule=f["rule"], kind="fact", status="ok" if f["ok"] else "FAILED", found_in_report="") for f in R.facts]
        pd.DataFrame(rows).to_csv(out / "claims.csv", index=False)
        (out / "check.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    if verbose:
        for nid, i in res["notes"].items():
            print(f"{nid}: document {i['document']} found={i['found']} equal={i['equal']} time={i['time']} placeholders={i['placeholders']}")
            if i.get("diff"):
                print(i["diff"])
        print("lint leftovers:", {k: v for k, v in res["lint_leftovers"].items() if v})
        print("facts failed:", res["facts_failed"], "| claims:", res["n_claims"], "| facts:", res["n_facts"], "| unused values:", len(unused), "| ok:", res["ok"])
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true", help="print the rendered note(s), the time left as HH:MM")
    ap.add_argument("--check", action="store_true", help="compare the documents with the render; write check.json and claims.csv")
    ap.add_argument("--note", choices=["n1", "n2", "n3"], default=None)
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    a = ap.parse_args(argv)
    P = default_paths()
    if a.write:
        R = build(P)
        for nid, spec in TEMPLATES.items():
            if a.note in (None, nid):
                print(render(spec["text"], R))
                print("=" * 20, nid, "lint leftovers:", lint(spec["text"]), file=sys.stderr)
        return 0
    if a.check:
        return 0 if check(P, a.out)["ok"] else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
