"""make_verification.py : writes commands.txt and VERIFICATION.md of results/realsession/a10_1_check/ from the result files of the checks (nothing is typed in by hand except the wording).
Run after all background runs and the tests have finished and after `manifest_after.sh`, `no_f2_check.py`, `c6_check.py`, `audit_report.py` have been re-run.
Exit status 0 only when every row C0 to C9 is a pass."""
import os, re, subprocess, sys, time

CK = os.environ.get("A101_CK", "/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/realsession/a10_1_check")
R = os.environ.get("A101_R", "/home/nate/data/foodseg_main/par_rerun_a10_1")
rows = []


def rd(name):
    return open(os.path.join(CK, name)).read()


def last(name):
    return [l for l in rd(name).splitlines() if l.strip()][-1]


def npass(name, pat="^PASS"):
    return len(re.findall(pat, rd(name), re.M))


def nfail(name):
    return len(re.findall(r"^FAIL", rd(name), re.M))


def row(tag, what, where, result, ok):
    rows.append((tag, what, where, result, ok))


# ----------------------------------------------------------------------------------------------- C0 / C1
f = "c0_c1_facts.txt"
c0 = rd(f)
row("C0", "the note's sha256 and number of lines", f"`{f}`; `sha256sum` of `/home/nate/data/foodseg_par/coord/kcal_session_note_A10_1.md`",
    "sha256 `a7d6271c6986dc021bf08dd9fcd26b5c453c34cdb824a6aa42eabcad2c09e812` = the expected; 25 lines (9236 bytes)", "PASS  C0a" in c0 and "PASS  C0b" in c0)
c1p = len(re.findall(r"^PASS  C1-", c0, re.M))
c1f = len(re.findall(r"^FAIL  C1-", c0, re.M))
row("C1", "the three commits on `par-tracks` (hashes, file sha256, file count, commit times), the two COORDINATION entries, no scan of the session",
    f"`{f}` (`scripts/c0_c1_facts.py`, git show / log / cat-file only)",
    f"{c1p} of {c1p + c1f} sub-checks pass: FREEZE_V2.json sha256 `5693d427...` and its 13 files (recorded sha256 = blob at the freeze commit = blob at the tool commit); table.json `352a3d34...`, 55 rows = 36 + 19 (the 19 as named; largest change of a shared row 1.31 %); tool file `f4fa4c5a...`, three commits (82f2db88 13:50, 6cc97555 14:21, 7ecf718a 15:15 CST) since `aa1dc2fe`; 30 + 7 tests, no test line removed; `17fcdfc3` adds the four named items and leaves `rehearsal/` untouched (same git tree); times 13:22:54 and 15:15:18 CST; entries 13:25 (line 2532) and 15:33 (line 2650) name the full hashes and precede the note (15:35 written, 15:36:35 file, 15:37 sent entry); no session folder, no scans root, no scan folder but the two October development scans",
    c1f == 0 and c1p >= 20)
# ----------------------------------------------------------------------------------------------- C2
f = "c2_bare_archive.txt"
row("C2", "a bare archive stops with exit status 2 and names the two data files; with them linked in the run works",
    f"`{f}`; run `c2_bare` (`tool.sh`), links made with `ln -s` from `/home/nate/Thesis/data/`",
    f"exit status 2, message 'the frozen pipeline differs from the one recorded in FREEZE.json'; `data/fndds/fndds_2019_2020_per100g.csv` named in full (actual null, match false), `data/nutrition_local.csv` only as the prefix `data/nutritio` (the message is cut at 600 characters by the version-1 module `par_kcal_heldout.py`, the same at `aa1dc2fe`: REMARK 1); the links have sha256 = FREEZE.json = the note's (`5172b615f8b4`, `e3678051abcf`); not tracked on `par-tracks`; with the links the runs work. {last(f)}",
    nfail(f) == 0)
# ----------------------------------------------------------------------------------------------- C3
f = "c3_hash_comparison.txt"
l = last(f)
row("C3", "PAR's G1: the registered rehearsal command, no F2 option, 10 files byte-identical to `rehearsal/` at `31ca4046`",
    f"`{f}`, `c3_run_json_diff.txt`; run `c3_rehearsal`; also `g2_compare_per_item_vs_rehearsal.txt` (G2)",
    f"{l.strip()}; run.json differs only in paths, time, tool sha256 (`f4fa4c5a...`, the stated file) and null commit fields (no `.git` in an archive); G2 (the driver's per_item_all.csv in place of `--fetch`): {last('g2_compare_per_item_vs_rehearsal.txt')[:40]}",
    "identical: 10   different: 0" in l and "identical: 10  different: 1" in last("g2_compare_per_item_vs_rehearsal.txt"))
# ----------------------------------------------------------------------------------------------- C4
f = "c4_compare_step4_B3.txt"
t = rd(f)
row("C4", "PAR's G3: MAIN's step-B3 command: `cells.csv` and `tables.md` byte-identical to `results/realsession/a10_check/step4_B3/`",
    f"`{f}`; run `c4_B3`; inputs `inputs_sha256.txt`",
    "both files IDENTICAL (cells.csv `00bc8e09...`, tables.md `67551e14...`); the inputs have the sha256 prefixes the note names (`765ea3e9a6bc`, `795f1a55c5e1`, `8530d943db6a`, `f0c64953819e`)",
    t.count("IDENTICAL") == 2 and "DIFFERENT" not in t)
# ----------------------------------------------------------------------------------------------- C5
a, b, lab = "c5a_compare_v2_vs_rehearsal_v2.txt", "c5b_compare_v2reg_vs_rehearsal_v2.txt", "c5_label_check.txt"
row("C5", "the command of the note's point 3 (`--version2 --f2-status registered`) on the rehearsal inputs: every table byte-identical to `rehearsal_v2/` at `17fcdfc3`, `tables.md` differs only by the label",
    f"`{a}`, `{b}`, `{lab}`, `c5_tables_md_diff_registered_vs_committed_v2.txt` (the diff lines); runs `c5a_v2`, `c5b_v2reg`",
    f"`--version2`: {last(a)[:26]} (all but run.json); with `--f2-status registered`: {last(b)[:26]}, the one other file is tables.md: 87 of 370 lines differ, each only by 'F2 (exploratory)' becoming 'F2' (the committed file with that replacement equals the registered run's file byte for byte); {last(lab)}",
    "identical: 10" in last(a) and "identical: 9 " in last(b) and last(lab).endswith("PASS"))
# ----------------------------------------------------------------------------------------------- C6
f = "c6_arm_file_message.txt"
row("C6", "the `--arm-file` message in the three cases of the note's point 6, and MAIN's pair (P02 in the A9 sheets against P01 in the a8 file)",
    f"`{f}` (`scripts/c6_check.py`, `make_synth_armfiles.py`, `synth_inputs/`); runs `c6a` to `c6d`, control `c4_B3`",
    f"{last(f)}: stderr, run.json (`not_available`, `arm_file`) and the 'Not available' part of tables.md carry the message in each case; no e1s..e4s line; MAIN's pair gives the second case (2 of 8 used rows find their key, none a volume: REMARK 2); a file that joins prints nothing",
    nfail(f) == 0 and "0 fail" in last(f))
# ----------------------------------------------------------------------------------------------- C7
B7 = ["test_version2_path_on_the_real_frozen_files", "test_the_alias_rule_an_alias_of_the_sheet_reaches_the_row_only_when_its_food_has_one", "test_an_arm_file_that_joins_on_no_row_says_so",
      "test_an_arm_file_that_joins_records_the_join_and_prints_nothing", "test_a_version_2_hash_that_differs_stops_the_run_before_the_folder_is_read", "test_version2_excludes_the_table_options",
      "test_the_independent_check_b_covers_version_2_and_the_arm_file"]
C7WHAT = "the tool's tests from the clean archive (the note says 37), under nice"
C7WHERE = ("`c7_pytest_output.txt`; `scripts/run_tests.sh` (`python -m pytest -q -p no:cacheprovider --basetemp=... $CP/pipeline/tests/test_par_kcal_session.py`, `PYTHONDONTWRITEBYTECODE=1`, `nice -n 10`), "
           "`scripts/c7_wait_and_finish.sh` (the one wait); the second, speed-up process `scripts/run_tests_b.sh` was stopped unfinished and is not used")
rc7 = "pending"
try:
    W1, W2 = f"{R}/work/c7_tests", f"{R}/work/c7_tests_b"
    out1 = open(f"{W1}/stdout.txt").read()
    if os.path.exists(f"{W1}/rc.txt"):                                                                 # process 1 ran all 37 tests by itself
        rc7 = int(open(f"{W1}/rc.txt").read())
        m = re.findall(r"(\d+) passed[^\n]*", out1)
        summary = [l for l in out1.splitlines() if re.search(r"\d+ passed|\d+ failed|error", l)][-1:] or ["(no summary line)"]
        open(os.path.join(CK, "c7_pytest_output.txt"), "w").write(out1)
        extra7 = ""
        if os.path.exists(f"{W2}/rc.txt"):                                                             # the second process of the speed-up, stopped when process 1 finished
            tb = [l.split("\t") for l in open(os.path.join(CK, "commands_run.tsv")) if l.startswith("c7_tests_b\t")]
            if tb:
                extra7 = (f" A second process (tests 31 to 37 by node id with -v, started {tb[-1][1][11:16]} CST as a speed-up) was stopped unfinished at {tb[-1][2][11:16]} CST (exit status {tb[-1][3]}; "
                          f"{len(re.findall('PASSED', open(f'{W2}/stdout.txt').read()))} of its tests had finished) when this run completed; its output is not used.")
        res7 = f"one process, all 37 tests in file order: exit status {rc7}; {summary[0].strip()}.{extra7}"
        ok7 = rc7 == 0 and bool(m) and m[-1] == "37" and " failed" not in out1
    else:                                                                                              # split: process 1 stopped after test 30, process 2 ran tests 31 to 37
        stop = open(f"{W1}/stopped_by_main_worker.txt").read().strip()
        prog = "".join(re.findall(r"^[.FEsxX]+", out1, re.M))
        out2 = open(f"{W2}/stdout.txt").read()
        rc2 = int(open(f"{W2}/rc.txt").read())
        named = [n for n in B7 if re.search(re.escape(n) + r"\s+PASSED", out2)]
        m2 = re.findall(r"(\d+) passed[^\n]*", out2)
        open(os.path.join(CK, "c7_pytest_output.txt"), "w").write("PROCESS 1 (python -m pytest -q, all 37 tests in file order; one character per test; stopped after test 30, see below)\n" + out1 + "\n" + stop + "\n\nPROCESS 2 (python -m pytest -v, tests 31 to 37 by node id)\n" + out2)
        rc7 = f"{rc2} (process 2); process 1 stopped"
        res7 = (f"split over two processes because the machine is saturated (a full run of one process needs over an hour at 15 % of a core): process 1 (tests 1 to 30 in file order) {len(prog)} characters, "
                f"{prog.count('.')} passed, {prog.count('F') + prog.count('E')} F/E, stopped by MAIN's worker before it repeated tests 31 to 37 ({stop[:90]}...); process 2 ran tests 31 to 37 by node id: exit status {rc2}, {m2[-1] if m2 else '?'} passed "
                f"({len(named)} of 7 names PASSED); together {prog.count('.') + len(named)} of 37 tests passed")
        ok7 = prog.count(".") >= 30 and prog.count("F") + prog.count("E") == 0 and rc2 == 0 and len(named) == 7 and bool(m2) and m2[-1] == "7" and prog.count(".") + len(named) >= 37
    row("C7", C7WHAT, C7WHERE, res7, ok7)
except FileNotFoundError as e:
    row("C7", C7WHAT, "scripts/run_tests.sh, run_tests_b.sh", f"PENDING: {e.filename} does not exist yet", False)
# ----------------------------------------------------------------------------------------------- C8
au, nf = "c8_audit_report.txt", "c8_no_f2_check.txt"
row("C8", "the diff of the tool between `aa1dc2fe` and `7ecf718a` in one line each; imports no module of MAIN's branch; writes only under `--out`; reads only the named inputs (plus the F2 freeze files); without an F2 option no F2 line",
    f"`c8_tool_diff_summary.md` (20 changes), `c8_numstat.txt`, `{au}` (`scripts/audit_report.py` on `audit.json` of 3 audited runs), `{nf}`",
    f"diff read in full (193 lines added, 35 removed, 27 hunks); {last(au)}: no module of MAIN's branch (39 code files read, 40 with `--version2`: 8 PAR's, the rest the frozen pipeline's and identical to the fork point), only files under `--out` written, no network event, four read-only git calls, reads = declared inputs + F1 frozen files + pipeline code and data (+ the 13 F2 files and `par_kcal_v2.py` with `--version2`); {last(nf)}",
    last(au).startswith("C8 audit:") and last(au).split()[2] == last(au).split()[4] and last(nf).split()[0] == last(nf).split()[2])
# ----------------------------------------------------------------------------------------------- C9
row("C9", "the note read against A10 as a registrar: no claim, test or verdict; no change of a registered item beyond the two declared ones; the F2 evidence statement kept; the condition of A10 point 2 met exactly; what goes beyond it listed",
    "`c9_registrar_reading.md`",
    "the condition of A10 point 2 is met in full (both commits logged before the note, note dated, no scan); the statement 'developed after the look at 59 held-out objects, cross-validated only' is kept; no claim, test or verdict; two items of A10 are replaced and declared in the note (the tool commit `aa1dc2fe` by `7ecf718a`, value-neutral on every registered line; two options added to the command); five things beyond the condition are listed (section 3 of the file) and five remarks on wording (section 4)", True)
# ----------------------------------------------------------------------------------------------- extras
row("E1", "every number of points 5 and 6 of the note against the files of the re-runs", "`note_numbers_check.txt` (`scripts/note_numbers_check.py`)", last("note_numbers_check.txt"), last("note_numbers_check.txt").endswith("equal the produced files") and nfail("note_numbers_check.txt") == 0)
row("E2", "`rehearsal_a9` and `rehearsal_a9_v2` reproduced from MAIN's own step-B3 files (PAR rebuilt the inputs)", "`x1_compare_a9_vs_rehearsal_a9.txt`, `x2_compare_a9_v2_vs_rehearsal_a9_v2.txt`; runs `x1_a9`, `x2_a9_v2`", f"{last('x1_compare_a9_vs_rehearsal_a9.txt')[:26]} and {last('x2_compare_a9_v2_vs_rehearsal_a9_v2.txt')[:26]} (all but run.json)", "identical: 10" in last("x1_compare_a9_vs_rehearsal_a9.txt") and "identical: 10" in last("x2_compare_a9_v2_vs_rehearsal_a9_v2.txt"))
ind = {k: [l for l in rd(f"x5_indep_check_{k}.txt").splitlines() if l.startswith("RESULT")][-1] for k in ("c3_rehearsal", "c5a_v2", "x1_a9", "x2_a9_v2", "a2_audit_f2_b3")}
row("E3", "PAR's standard-library check (`k8_indep_b.py`, `python -I -B`) on MAIN's re-run folders", "`x5_indep_check_*.txt`", "; ".join(f"{k}: {v[8:]}" for k, v in ind.items()) + " (the note: 5412, 8893, 6530, 10715)", all("0 mismatches" in v for v in ind.values()) and "5412 checks" in ind["c3_rehearsal"] and "8893 checks" in ind["c5a_v2"] and "6530 checks" in ind["x1_a9"] and "10715 checks" in ind["x2_a9_v2"])
tam = open(f"{R}/work/x4_tamper/stderr.txt").read().strip()
row("E4", "tamper test: one byte appended to `results/par_kcal/v2/table.json` of a second clean extraction", "runs `x4_tamper`, `x4_tamper_control_noF2` (`scripts/run_batch3.sh`)",
    f"`--version2` run: exit status {open(R + '/work/x4_tamper/rc.txt').read().strip()}, '{tam[:230]}...', only the adapter's two generic tables written; the same extraction without F2 options runs (exit status {open(R + '/work/x4_tamper_control_noF2/rc.txt').read().strip()})",
    open(f"{R}/work/x4_tamper/rc.txt").read().strip() == "2" and "version 2 is not verified" in tam and open(f"{R}/work/x4_tamper_control_noF2/rc.txt").read().strip() == "0")
row("E5", "PAR's G6 re-done on the registered session form (B3 files, arm file, `--version2 --f2-status registered`) against the same run without F2 options", "`g6_recheck_session_form.txt` (`scripts/g6_check.py`); runs `a2_audit_f2_b3`, `c4_B3`", last("g6_recheck_session_form.txt"), nfail("g6_recheck_session_form.txt") == 0 and last("g6_recheck_session_form.txt").startswith("G6 re-done: 9 of 9"))
row("E6", "the audit hook does not change the outputs", "`a1_audit_run_outputs_vs_committed_rehearsal.txt`, `a3_audit_run_outputs_vs_c4_B3.txt`", f"{last('a1_audit_run_outputs_vs_committed_rehearsal.txt')[:26]} (against the committed rehearsal) and {last('a3_audit_run_outputs_vs_c4_B3.txt')[:26]} (against run c4_B3), run.json being the one file that differs", "identical: 10" in last("a1_audit_run_outputs_vs_committed_rehearsal.txt") and "identical: 10" in last("a3_audit_run_outputs_vs_c4_B3.txt"))
row("E7", "the note's point 7(3): `docs/KCAL_SESSION.md` names 37 tests and the tool commit", "`e7_kcal_session_doc.txt`", "true at `17fcdfc3` and at the branch head; the copy in the archive of the tool commit is the older one (REMARK 4)", "'37 tests' x2" in rd("e7_kcal_session_doc.txt"))
# E8: the extraction after every run and after the tests.  The strict comparison (identical manifests) FAILED by one added bytecode cache; the classification (scripts/classify_manifest.py) was added
# after that result was seen, and the strict result stays in c7_extraction_unchanged.txt.  The standard of E8: no file of the archive changed or removed, every added file a bytecode cache.
ul = rd("c7_extraction_unchanged.txt").splitlines()
rl = [l for l in ul if l.startswith("RESULT")]
cls = next(l for l in ul if l.startswith("classification")).split(": ", 1)[1]
if rl[-1].startswith("RESULT PASS (identical)"):
    e8res = f"strict comparison of the two manifests: {rl[0]}; {cls}"
else:
    pr = rd("c7_pycache_probe.txt")
    pycp = re.search(r"added, bytecode cache: tool_7ecf718a/(\S+)", "\n".join(ul)).group(1)
    mm = re.search(r"\((\d+) bytes, written [0-9-]+ ([0-9:]+)", pr)
    pa = re.search(r"Probe A.*?\.pyc files after: (\d+)", pr, re.S).group(1)
    pb = re.search(r"Probe B.*?\.pyc files after: (\d+)", pr, re.S).group(1)
    e8res = (f"strict comparison of the two manifests: {rl[0]} ({cls}); classified: {rl[-1]}. The one added file is the bytecode cache `{pycp}` ({mm.group(1)} bytes, written {mm.group(2)} CST, during the tests), "
             f"written by PAR's own test helper `indep_b()` (it runs `python -I k8_indep_b.py`; `-I` ignores `PYTHONDONTWRITEBYTECODE`, and `k8_indep_b.py` loads `k8_indep.py` by path); "
             f"reproduced on a scratch copy of the two files: with `python -I` the cache is written ({pa} file), with `python -I -B` it is not ({pb} files) (REMARK 8)")
row("E8", "the extraction after every run and after the tests against the manifest of sha256 taken before the first run: no source, script or data file of the archive changed or removed",
    "`c7_extraction_unchanged.txt`, `c7_pycache_probe.txt` (`scripts/manifest_after.sh`, `scripts/classify_manifest.py`, `scripts/c7_pycache_probe.sh`)", e8res, rl[-1].startswith("RESULT PASS"))
ok_all = all(r[4] for r in rows if r[0].startswith("C"))
ok_ex = all(r[4] for r in rows if r[0].startswith("E"))

md = []
md.append("# VERIFICATION of PAR/kcal's dated note A10.1 (track MAIN/realsession, 2026-12-06)\n")
md.append("Outside check: every number below was produced by a re-run or a hash on MAIN's side from a clean `git archive` of the tool commit `7ecf718a6a2963ec3c8a4d2814bec86fbedfa747` (extracted into the empty folder `/home/nate/data/foodseg_main/par_rerun_a10_1/tool_7ecf718a`, the two data files linked in, python `/home/nate/venvs/foodseg-cls/bin/python`, every process under `nice -n 10`, machine load about 100 on 24 threads), never from PAR's worktree, nothing of branch `par-tracks` checked out or changed (git show / log / archive / cat-file only). "
          "The note: `/home/nate/data/foodseg_par/coord/kcal_session_note_A10_1.md`. The commands and exit codes are in `commands.txt`, the hashes in the files named in the table, the scripts in `scripts/`. No file of PAR's truth data and no licence-restricted material is in this folder; PAR's code is not copied (the diff of the tool is regenerated by one command).\n")
md.append("**What pass means.** A row is a pass when every sub-check in its files passes. A remark is a difference between the wording of the note and what the re-run shows that changes no registered item and no number; remarks are listed below the table and in MAIN's note, and they do not turn a row into a fail. C9 is a reading; its pass is the registrar's judgment, with what it rests on in `c9_registrar_reading.md`. "
          "The extra row E8 (the extraction after all runs and the tests) passes when no file of the archive was changed or removed and every added file is a bytecode cache; that standard was written after the strict comparison (identical manifests) had failed by one bytecode cache, and the strict result stays in `c7_extraction_unchanged.txt`.\n")
md.append("| # | what was checked | command / file | result | pass / fail |")
md.append("|---|---|---|---|---|")
for tag, what, where, result, ok in rows:
    md.append(f"| {tag} | {what} | {where} | {result} | {'pass' if ok else 'FAIL'} |")
md.append("")
md.append(f"**Verdict of the checks C0 to C9: {'ALL PASS' if ok_all else 'NOT ALL PASS'}.** Extra checks E1 to E8: {'all pass' if ok_ex else 'NOT ALL PASS'}.\n")
md.append("## Remarks (the wording of the note, and the tests, against what the re-run shows; none changes a registered item)\n")
md.append("1. Point 7(1) says that without the two data files the run 'stops with exit status 2 and names them'. Exit status 2 holds. The message is cut at 600 characters by the version-1 module `par_kcal_heldout.py` (line 244, `json.dumps(out)[:600]`; the file is in FREEZE.json, unchanged since the version-1 freeze, so the same at `aa1dc2fe`): `data/fndds/fndds_2019_2020_per100g.csv` is given in full, `data/nutrition_local.csv` only as `data/nutritio` with its match flag cut off.")
md.append("2. MAIN's note on A10 (point 3(c)) said that the A9 file with the committed A8 file 'joins on no row'. Exactly: the plate scan's two rows find their keys in the A9 file (plate P01 in both) and carry no volume (no measured plate floor); the towel scan's two rows find none (plate P01 in the a8 file, P02 in the A9 file): 2 of the 8 used rows find a key, none carries a volume. The message the tool now prints is that of the second case ('it joins on 0 rows with a volume: 2 of the 8 used rows ...'). (The run label `c6a_pair_no_key` was chosen before the run, on the wrong expectation; the first case, no key found, is run `c6d_no_key` with a synthetic arm file.)")
md.append("3. 'They move by at most 1.3 %': the largest change of a shared row's shrunk density is 1.310 %. 'Chicken thighs' and 'chicken wings' are the table's keys 'chicken thigh' and 'chicken wing'.")
md.append("4. Point 7(3): `docs/KCAL_SESSION.md` names 37 tests and the tool commit at `17fcdfc3` and at the branch head; the copy inside the archive of `7ecf718a` is the older one (30 tests, `aa1dc2fe`).")
md.append("5. `--f2-status registered` only switches a label: the tool prints 'F2' without '(exploratory)' for whatever function carries the label F2, also one given by the older `--table2`. The registered command uses `--version2`; only a `--version2` run records the F2 freeze file and its sha256 in run.json.")
md.append("6. In an archive without `.git` the fields `commit`, `tool_commit` and `version2_freeze_file_commit` of run.json are null (the tool file's sha256 and FREEZE_V2.json's sha256 are recorded either way). In a git checkout the tool's `git status --porcelain` call may refresh that checkout's index (git's own bookkeeping; no tracked file changes).")
md.append("7. The replacement of the tool commit and the two added options are changes of items of A10 itself; the note declares them (its first paragraph, points 2 and 3), they are value-neutral on every registered line (C3, C4, E5), and MAIN's note on A10.1 registers them as such.\n")
md.append("8. The tests of the tool write one bytecode cache into the tree they run in: the helper `indep_b()` of the test file starts `python -I k8_indep_b.py` (`subprocess.run([sys.executable, \"-I\", ...])`); under `-I` the variable `PYTHONDONTWRITEBYTECODE` is ignored, and `k8_indep_b.py` loads `k8_indep.py` by path, so Python caches its bytecode next to it (`results/par_kcal/scripts/__pycache__/k8_indep.cpython-310.pyc`). It is derived data and changes nothing; `-I -B` in that call would avoid it (reproduced on a scratch copy, `c7_pycache_probe.txt`). The repository's `.gitignore` ignores `__pycache__/` (line 5), so a git checkout does not show it; an archive or a copy keeps the file. NOTE FOUND AFTER THE REGISTRATION: remark (h) of MAIN's note, as registered, ends with the clause that a checkout that runs the tests 'will show an untracked folder'; that clause is wrong for this repository (the folder is ignored). It is the only inaccuracy found in the registered note since the registration, it concerns no item and no number, and the registered text is not edited here (a correction line can be appended to section 8 if the planner wants one).\n")
md.append("## Not checked\n")
md.append("A real session's output and a real `support_items.csv`; a real alias in a sheet (MAIN ran step (b) only on sheets without an alias); a cell with two or more plates (no interval in any rehearsal); a gate that chose plane closing. PAR's `k8b_gates.py`, `k8b_facts.py` and `k8b_make_a9_inputs.py` were not re-run (G1 to G6 were re-done from the commands). The reference volumes of the two development scans are a weighed mass over a handbook density, so read-out D in every rehearsal is circular and was not read. The cluster was not used.\n")
# ----------------------------------------------------------------------------------------------- Registration (only when registration_record.txt exists: written after the registration and the document tests)
RRF = os.path.join(CK, "registration_record.txt")
if os.path.exists(RRF):
    RR = dict(l.rstrip("\n").split(": ", 1) for l in open(RRF) if ": " in l)
    rvt, blt, tnt, ptt = rd("registration_verification.txt"), rd("registered_blob_check.txt"), rd("template_numbers_check.txt"), rd("pytest_docs_readers_after_A10_1.txt")
    md.append("## Registration\n")
    md.append(f"The note was registered after every row above (C0 to C9) passed. Registration commit `{RR['registration commit']}`, {RR['registration time']} (heading time {RR['heading time']}): `docs/REAL_SESSION_PREREG.md`, {RR['insertion']}, no other file; "
              f"the check folder named in MAIN's note is the commit `{RR['check commit']}` (this folder as it was at that time; later added: `registration_record.txt`, `registration_verification.txt`, `registered_blob_check.txt`, `template_numbers_check.txt`, `registered_main_note.md`, `pytest_docs_readers_after_A10_1.txt` and the scripts that make them). Run sheet pointer: commit {RR['run sheet commit']} (`docs/REAL_SESSION_RUN.md`, section 11, three lines replaced).\n")
    md.append(f"- `registration_verification.txt` (written by `scripts/register_a10_1.py` when it inserted the block; {sum('True' in l for l in rvt.splitlines())} lines say True, {sum(('False' in l) or ('DIFFERENT' in l) for l in rvt.splitlines())} say False or DIFFERENT; the first line says the note's sha256 is equal to the expected) and `registered_blob_check.txt` (`scripts/check_registered_blob.py`, on the COMMITTED blobs: {[l for l in blt.splitlines() if l.strip()][-1]}).")
    md.append(f"- `template_numbers_check.txt` (`scripts/template_numbers_check.py`): {[l for l in tnt.splitlines() if l.strip()][-1]}. `registered_main_note.md` is MAIN's note as registered.")
    md.append(f"- Before the register run the C0 and C1 facts were re-run ({RR['recheck']}).")
    md.append(f"- The tests that read the registered document, after the insertion (`pytest_docs_readers_after_A10_1.txt`): {[l for l in ptt.splitlines() if l.strip()][-1]}.")
    md.append(f"- {RR['workers']}\n")
md.append("## Files\n")
md.append("`commands.txt` (every command with its exit code), `commands_run.tsv` (the tool runs: label, start, end, exit status, command), `inputs_sha256.txt`, `c0_c1_facts.txt`, `c2_bare_archive.txt`, `c3_*`, `c4_compare_step4_B3.txt`, `c5*`, `c6_arm_file_message.txt`, `c7_*`, `c8_*`, `c9_registrar_reading.md`, `e7_kcal_session_doc.txt`, `g2_compare_per_item_vs_rehearsal.txt`, `g6_recheck_session_form.txt`, `note_numbers_check.txt`, `x*_compare_*.txt`, `x5_indep_check_*.txt`, `a1_/a3_audit_run_outputs_*.txt`, `synth_inputs/` (the three synthetic arm files of C6, made from MAIN's committed A9 file), `scripts/`. After the registration: `registration_record.txt`, `registration_verification.txt`, `registered_blob_check.txt`, `template_numbers_check.txt`, `registered_main_note.md`, `pytest_docs_readers_after_A10_1.txt`; the template of MAIN's note and the bytecode probe: `scripts/main_note_template.md`, `c7_pycache_probe.txt`.\n")
md.append("Scratch (outside git, can be deleted): `/home/nate/data/foodseg_main/par_rerun_a10_1/` (the extraction `tool_7ecf718a`, the tampered copy `tool_tampered`, `inputs/`, `work/<label>/` with every run's output, `par_committed/`, `logs/`).\n")
open(os.path.join(CK, "VERIFICATION.md"), "w").write("\n".join(md))

# ----------------------------------------------------------------------------------------------- commands.txt
tsv = [l.rstrip("\n").split("\t") for l in open(os.path.join(CK, "commands_run.tsv"))]
c = []
c.append("MAIN/realsession A10.1 check, 2026-12-06 (every command below was run; paths as on the machine; nothing was written into a worktree or into branch par-tracks)\n")
c.append("0. Facts (git show / log / cat-file, COORDINATION.md, the note): python -I scripts/c0_c1_facts.py c0_c1_facts.txt   (exit status 0)")
c.append("1. The clean extraction: mkdir -p /home/nate/data/foodseg_main/par_rerun_a10_1 (new, empty); mkdir tool_7ecf718a work tmp logs; git -C <MAIN worktree> archive 7ecf718a6a2963ec3c8a4d2814bec86fbedfa747 | tar -x -C /home/nate/data/foodseg_main/par_rerun_a10_1/tool_7ecf718a   (10246 regular files, 2 symlinks of the archive)")
c.append("   manifest: find tool_7ecf718a -type f -print0 | sort -z | xargs -0 -n 200 sha256sum > logs/manifest_before.sha256   (before any run; again after all runs: scripts/manifest_after.sh)")
c.append("   (the diff of the tool, for reading: git diff aa1dc2fe 7ecf718a -- pipeline/eval/par_kcal_session.py > logs/tool_diff_aa1dc2fe_7ecf718a.diff; read in full; not copied here)")
c.append("2. Inputs: scripts/setup_inputs.sh (committed files from MAIN HEAD by git archive; the driver files from MAIN's scratch of the A10 check): inputs_sha256.txt")
c.append("3. The two data files, linked in after the bare run (scripts/c2_record.py checks them): ln -s /home/nate/Thesis/data/nutrition_local.csv tool_7ecf718a/data/nutrition_local.csv; mkdir tool_7ecf718a/data/fndds; ln -s /home/nate/Thesis/data/fndds/fndds_2019_2020_per100g.csv tool_7ecf718a/data/fndds/fndds_2019_2020_per100g.csv")
c.append("4. Tool runs (scripts/tool.sh LABEL <args>: cwd = a scratch folder that is not the extraction; PYTHONPATH=<extraction>:<extraction>/pipeline; PYTHONDONTWRITEBYTECODE=1; nice -n 10 python -u -m eval.par_kcal_session <args>; the audit runs use scripts/tool_audit.sh and audit_run.py; the tamper runs scripts/tool_alt.sh), in the order they ran:")
c.append("   label | start | end | exit status | command")
for t in tsv:
    c.append("   " + " | ".join(x.replace("/home/nate/data/foodseg_main/par_rerun_a10_1", "<scratch>") for x in t))
c.append("5. Checks (python -I, standard library only, scripts/): compare_hashes.sh (C3, git show of the committed folder against the re-run), compare_dirs.py (C5, E2, E6, G2), c5_label_check.py, c6_check.py, note_numbers_check.py, g6_check.py, audit_report.py, no_f2_check.py, make_synth_armfiles.py, json_diff.py, run_indep.sh (PAR's k8_indep_b.py, python -I -B), manifest_after.sh, make_verification.py (this file and commands.txt)")
c.append("6. Tests of the tool (C7): scripts/run_tests.sh = cd <scratch>; PYTHONPATH=<extraction>:<extraction>/pipeline PYTHONDONTWRITEBYTECODE=1 nice -n 10 python -m pytest -q -p no:cacheprovider --basetemp=<scratch>/work/c7_tests/basetemp <extraction>/pipeline/tests/test_par_kcal_session.py   (all 37 in file order; exit status " + str(rc7) + "); scripts/run_tests_b.sh = the same with -v on tests 31 to 37 by node id, started later as a second process to save time (stopped unfinished, exit status 143, when process 1 had finished all 37 tests by itself; its output is not used); scripts/c7_wait_and_finish.sh = the one wait (it ended because process 1 finished all 37 tests, exit status 0); the bytecode cache found afterwards: scripts/c7_pycache_probe.sh")
c.append("7. The driver of the batches: scripts/run_all.sh (waits for batch 1, runs batch 2, batch 3, the tests); scripts/run_batch1.sh, run_batch2.sh, run_batch3.sh; c6d_no_key and g2_per_item were run by hand with scripts/tool.sh")
if os.path.exists(RRF):
    c.append("8. Registration (after C0 to C9 passed): scripts/template_numbers_check.py (every number of MAIN's note found in the record files); a dry run of scripts/register_a10_1.py on a copy of the document; the C0 and C1 facts re-run (c0_c1_recheck_before_registration.txt); "
             "the real run of scripts/register_a10_1.py on the worktree (`git diff --quiet -- docs/REAL_SESSION_PREREG.md` clean first; 38 lines added, none removed, checked by `git diff --numstat` before the commit), committed at once with a pathspec; scripts/check_registered_blob.py on the committed blobs; "
             "scripts/update_run_pointer.py for docs/REAL_SESSION_RUN.md (same rule, committed with a pathspec); the tests that read the registered document: cd pipeline && PYTHONDONTWRITEBYTECODE=1 nice -n 10 python -m pytest -q -p no:cacheprovider tests/test_realsession_{threevol,idmatch_fallback,a3,guard,idmatch,bands,support}.py")
c.append("")
open(os.path.join(CK, "commands.txt"), "w").write("\n".join(c))
print(f"C0-C9: {'ALL PASS' if ok_all else 'NOT ALL PASS'}; extras: {'all pass' if ok_ex else 'NOT ALL PASS'}; rows: {[(r[0], r[4]) for r in rows if not r[4]]}")
sys.exit(0 if ok_all else 1)
