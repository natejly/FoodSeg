"""MAIN's note on A10.1: every number and hash that the note states, looked up in the record file that produces it (nothing typed from memory).  usage: python -I template_numbers_check.py CHECKDIR NOTE.md OUT.txt EXTRACTION
A claim passes when its regular expression occurs in the named file AND its literal text occurs in the note."""
import hashlib, re, sys
D, NOTEF, OUT, EXT = sys.argv[1:5]
note = open(NOTEF, encoding="utf-8").read()
cache = {}
def rd(f):
    if f not in cache:
        cache[f] = open(f"{D}/{f}", encoding="utf-8", errors="replace").read()
    return cache[f]
# (what, text as it stands in the note, file, regex that must occur in the file)
C = [
 ("C0 sha256 prefix", "a7d6271c...e812", "c0_c1_facts.txt", r"a7d6271c6986dc021bf08dd9fcd26b5c453c34cdb824a6aa42eabcad2c09e812"),
 ("C0 25 lines", "it has 25 lines", "c0_c1_facts.txt", r"\b25 lines"),
 ("C1 FREEZE_V2 sha256", "5693d427...90df", "c0_c1_facts.txt", r"5693d427\w*90df"),
 ("C1 FREEZE_V2 lists 13 files", "lists 13 files", "c0_c1_facts.txt", r"\b13 files"),
 ("C1 table.json 55 rows", "55 rows", "c0_c1_facts.txt", r"\b55 rows"),
 ("C1 36 + 19 rows", "the 36 of F1 and the 19 named", "c0_c1_facts.txt", r"\b36\b.*\b19\b"),
 ("C1 largest change 1.31 %", "1.31 %", "c0_c1_facts.txt", r"1\.31"),
 ("C1 tool file sha256", "f4fa4c5a...b794", "c0_c1_facts.txt", r"f4fa4c5a\w*b794"),
 ("C1 three commits since aa1dc2fe", "82f2db88, 6cc97555, 7ecf718a", "c0_c1_facts.txt", r"82f2db88[\s\S]*6cc97555[\s\S]*7ecf718a"),
 ("C1 freeze commit time", "committed 13:22:54 CST", "c0_c1_facts.txt", r"13:22:54"),
 ("C1 tool commit time", "committed 15:15:18 CST", "c0_c1_facts.txt", r"15:15:18"),
 ("C1 COORDINATION entries 13:25 and 15:33", "13:25 CST", "c0_c1_facts.txt", r"13:25"),
 ("C1 COORDINATION entry 15:33", "logged at 15:33 CST", "c0_c1_facts.txt", r"15:33"),
 ("C1 note written 15:35", "the note was written (15:35 CST)", "c0_c1_facts.txt", r"15:35"),
 ("C1 rehearsal commit 17fcdfc3", "17fcdfc3", "c0_c1_facts.txt", r"17fcdfc3"),
 ("C2 exit status 2 and message", "the frozen pipeline differs from the one recorded in FREEZE.json", "c2_bare_archive.txt", r"the frozen pipeline differs from the one recorded in FREEZE\.json"),
 ("C2 data file hash 1", "5172b615f8b4", "c2_bare_archive.txt", r"5172b615f8b4"),
 ("C2 data file hash 2", "e3678051abcf", "c2_bare_archive.txt", r"e3678051abcf"),
 ("C3 10 of 10 files, rehearsal", "10 of 10 files other than `run.json` byte-identical", "c3_hash_comparison.txt", r"identical: 10\b|10 of 10"),
 ("C3 G2 10 of 10", "the same with the driver's `per_item_all.csv` in place of `--fetch` (G2): 10 of 10", "g2_compare_per_item_vs_rehearsal.txt", r"identical: 10\b|10 of 10"),
 ("C4 cells.csv and tables.md identical", "`cells.csv` and `tables.md` byte-identical", "c4_compare_step4_B3.txt", r"cells\.csv[\s\S]*tables\.md|identical"),
 ("C5 a: 10 of 10 equal rehearsal_v2", "10 of 10 files equal to `rehearsal_v2/`", "c5a_compare_v2_vs_rehearsal_v2.txt", r"identical: 10\b|10 of 10"),
 ("C5 b: nine files equal", "nine files equal", "c5b_compare_v2reg_vs_rehearsal_v2.txt", r"identical: 9\b|9 of 10|nine"),
 ("C5 87 of 370 lines", "87 of its 370 lines", "c5_label_check.txt", r"\b87\b[\s\S]*\b370\b|\b370\b[\s\S]*\b87\b"),
 ("C5 9 of 9 tables", "(9 of 9 tables)", "g6_recheck_session_form.txt", r"9 of 9"),
 ("C6 2 of the 8 used rows", "2 of the 8 used rows find their key", "c6_arm_file_message.txt", r"2 of the 8 used rows"),
 ("C8 193 added 35 removed", "193 lines added, 35 removed", "c8_numstat.txt", r"\b193\b[\s\S]*\b35\b|\b35\b[\s\S]*\b193\b"),
 ("C8 20 changes listed (rows 1 to 20 of the table)", "20 changes listed one line each", "c8_tool_diff_summary.md", r"^\| 20 \|[\s\S]*\Z"),
 ("C8 audit 25 of 25", "25 of 25 tests", "c8_audit_report.txt", r"25 of 25"),
 ("C8 39 code files read", "39 code files read", "c8_audit_report.txt", r"\b39\b"),
 ("C8 40 with --version2", "40 with `--version2`", "c8_audit_report.txt", r"\b40\b"),
 ("C8 11 files written", "writes only under `--out` (11 files)", "c8_audit_report.txt", r"\b11\b"),
 ("C8 no-F2 runs", "(11 runs, `c8_no_f2_check.txt`)", "c8_no_f2_check.txt", r"15 of 15 runs as expected"),
 ("E3 5412 checks", "5412, 8893, 6530 and 10715 checks", "x5_indep_check_c3_rehearsal.txt", r"5412 checks"),
 ("E3 8893 checks", "8893", "x5_indep_check_c5a_v2.txt", r"8893 checks"),
 ("E3 6530 checks", "6530", "x5_indep_check_x1_a9.txt", r"6530 checks"),
 ("E3 10715 checks", "10715", "x5_indep_check_x2_a9_v2.txt", r"10715 checks"),
 ("E2 a9 reproduced 10 of 10", "10 of 10 files each", "x1_compare_a9_vs_rehearsal_a9.txt", r"identical: 10\b"),
 ("E2 a9_v2 reproduced 10 of 10", "10 of 10 files each", "x2_compare_a9_v2_vs_rehearsal_a9_v2.txt", r"identical: 10\b"),
 ("E1 25 numbers", "the 25 numbers of points 5 and 6 of the note equal", "note_numbers_check.txt", r"25 of 25 equal the produced files"),
 ("E7 KCAL_SESSION.md 37 tests", "`docs/KCAL_SESSION.md` names 37 tests", "e7_kcal_session_doc.txt", r"37 tests"),
 ("C7 37 passed", "37 passed in 2416.72 s (0:40:16)", "c7_pytest_output.txt", r"37 passed in 2416\.72s \(0:40:16\)"),
 ("E8 manifest regular files", "no file of the clean extraction is changed or removed, and one file is added", "c7_extraction_unchanged.txt", r"changed 0, removed 0, added 1 \(bytecode caches 1, any other kind 0\)"),
 ("E8 probe: -I writes, -I -B does not", "`-I` writes the cache, `-I -B` does not", "c7_pycache_probe.txt", r"Probe A[\s\S]*\.pyc files after: 1[\s\S]*Probe B[\s\S]*\.pyc files after: 0"),
]
# the three hashes the note abbreviates, computed here from the files of the clean extraction (not from a record text)
H = [("C1 FREEZE_V2.json sha256 computed from the extraction", "5693d427...90df", "results/par_kcal/v2/FREEZE_V2.json", "5693d427", "90df"),
     ("C1 table.json sha256 computed from the extraction", "352a3d34...3ee2", "results/par_kcal/v2/table.json", "352a3d34", "3ee2"),
     ("C1 tool file sha256 computed from the extraction", "f4fa4c5a...b794", "pipeline/eval/par_kcal_session.py", "f4fa4c5a", "b794")]
lines, bad = [], 0
for what, text, path, pre, suf in H:
    h = hashlib.sha256(open(f"{EXT}/{path}", "rb").read()).hexdigest()
    ok = text in note and h.startswith(pre) and h.endswith(suf)
    bad += (not ok)
    lines.append(f"{'PASS' if ok else 'FAIL'}  {what}: {path} sha256 {h}; note has the text {text in note}")
for what, text, f, rx in C:
    in_note = text in note
    try:
        in_file = re.search(rx, rd(f), re.M) is not None
    except FileNotFoundError:
        in_file = False
    ok = in_note and in_file
    bad += (not ok)
    lines.append(f"{'PASS' if ok else 'FAIL'}  {what}: note has the text {in_note}; {f} has the number {in_file}")
lines.append(f"{len(C) + len(H) - bad} of {len(C) + len(H)} claims of MAIN's note found in the record files" + ("" if not bad else f" ({bad} FAIL)"))
open(OUT, "w").write("\n".join(lines) + "\n")
print("\n".join(l for l in lines if not l.startswith("PASS")))
