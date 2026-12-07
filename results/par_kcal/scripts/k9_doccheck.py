#!/usr/bin/env python3
"""Document check for section 9 of docs/KCAL_STAGE.md (track PAR/kcal, worker K9c). Standard library only.

Run (the output file is made by redirecting stdout):
  bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/scripts/k9_doccheck.py [--doc PATH] [--save-planted DIR] > results/par_kcal/heldout2/doccheck.txt

What it checks (the report names every check; exit status 0 only when the section passes and every planted change is reported):
 1. Structure. The heading of section 9 stands once and section 9 is the last section. The document before it is the document as it was
    before section 9 was appended (sha256 and line count below). The planner's reading is inserted byte for byte: the block stands once,
    its sha256 equals the file's, and the sha256 written in the text is that one.
 2. The files of the run are the run's: every line of the two SHA256SUMS.txt equals the sha256 of the file on disk.
 3. Tables. Every line of section 9 that starts with '|' belongs to a block of consecutive such lines. A block is either a verbatim copy
    of consecutive lines of results/par_kcal/heldout2/tables.md or of results/par_kcal/heldout2/loo/tables.md (every number of it then
    stands in the cell of the line it came from; every table of the two files must be copied exactly once), or one of three composed
    tables (census, words, expectations) whose every cell is compared with the json or csv field it comes from. A row that is not a
    line of the files is traced to the nearest line, and the numbers that its cell does not hold are listed as not found.
 4. Quotes (lines that start with '> ') are lines of the two tables.md.
 5. Prose. Every number outside tables, headings, code, quotes and the reading is a number token of the corpus (the output files of the
    run, the gates files of the two path tests, GO.txt, the census, and the status files of K9a3 and K9b that the brief names); every
    'value [lo, hi]' phrase of the prose is a phrase of one of the two tables.md.
 6. Hashes. Every sha256, commit hash and short hash of the text is found in the corpus (a commit hash also by its first 8 characters);
    the sha256 of the files that the text names are recomputed.
 7. Seal scan: no scene id of the sealed range and no forbidden path in the text.
 8. Claims generated from the files: sentences of the prose that tie numbers to the cell they come from (built here from cells.csv, paired.csv,
    coverage.csv, the json files and the status file of K9b, and required to stand in the text as written), words that agree, files that hold
    a header line only, categories without a mass-ok object, and the check that each value of an expectation lies inside its band exactly
    when the file says it holds.
 Not repeated here: the agreement of the two tables.md with the csv and json files of the run; k9_indep.py and k9x_indep.py made it
 (6070 and 8736 checks, 0 mismatches, section 9.1) and check 2 shows that the files are the run's.
 Then four planted changes, each one number changed in a copy of the section (a table row, a composed table, a prose number, a phrase):
 the check is run on each copy and must report it.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
P1 = WT / "results/par_kcal/heldout2"
P2 = P1 / "loo"
COORD = Path("/home/nate/data/foodseg_par/coord")
KCAL = Path("/home/nate/data/foodseg_par/kcal")
READING = COORD / "kcal_section9_reading.md"
HEADING = "## 9. The second held-out scoring: 102 pool objects, one run (A5, A5.1, A5.2)"
PRE_SHA256 = "f335c6b76b3237fc1432b04bfc6af89c8e8c07564a6fd86d46e8ab8daaabf66a"   # docs/KCAL_STAGE.md before section 9 was appended
PRE_LINES = 3428
CENSUS_HDR = "| status | objects (census) | categories (census) | families (census) | objects (run) |"
WORDS_HDR = "| endpoint | part | line | stratum | A minus B | n | n fam | word | literal A5 word |"
EXPECT_HDR = "| note | what | band | value | cell | inside or outside |"
SRC = {"first": P1 / "tables.md", "second": P2 / "tables.md"}
CORPUS = [P1 / "tables.md", P1 / "run.json", P1 / "endpoints.json", P1 / "GO.txt", P1 / "census_names.json",
          P1 / "dryrun243/gates.json", P1 / "loo_dry243/gates.json", P2 / "tables.md", P2 / "run.json", P2 / "endpoints.json",
          KCAL / "STATUS_K9b.md", KCAL / "STATUS_K9a3.md"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:[eE]-?\d+)?(?![\w])")
PHRASE = re.compile(r"-?\d+(?:\.\d+)?(?: %)? \[-?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?\]")
HEX64 = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
HEX40 = re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")
HEX8 = re.compile(r"`([0-9a-f]{8})`")
FORBIDDEN = ["foodseg_main", "state-of-work-and-fixes", ".env.mac", "llm_cache"]
PLANTS = [
    ("P1 a table row copied from the files", "| Q2x | L, median APE of the mass | 9.6 [5.2, 14.1] (n 96, 23 fam) |",
     "| Q2x | L, median APE of the mass | 9.7 [5.2, 14.1] (n 96, 23 fam) |"),
    ("P2 a composed table (expectations)", "| A5.2 point 4 | Q2x: S on the objects of Q2x | 10 to 18 | 17.7 | n 96, 23 fam | inside |",
     "| A5.2 point 4 | Q2x: S on the objects of Q2x | 10 to 18 | 17.8 | n 96, 23 fam | inside |"),
    ("P3 a number of the prose", "`k9_indep.py` on the first part, 6070 checks", "`k9_indep.py` on the first part, 6071 checks"),
    ("P4 a value phrase of the prose", "L 9.6 [5.2, 14.1], S 17.7 [11.1, 25.0] and F2", "L 9.6 [5.2, 14.2], S 17.7 [11.1, 25.0] and F2"),
]


def read(p):
    return Path(p).read_text()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


class Report:
    def __init__(self):
        self.lines = []
        self.problems = []

    def ok(self, msg):
        self.lines.append("ok   " + msg)

    def info(self, msg):
        self.lines.append("     " + msg)

    def bad(self, msg):
        self.lines.append("FAIL " + msg)
        self.problems.append(msg)

    def check(self, cond, msg_ok, msg_bad):
        (self.ok if cond else self.bad)(msg_ok if cond else msg_bad)


def src_lines():
    return {k: read(p).split("\n") for k, p in SRC.items()}


def table_runs(lines):
    """maximal runs of consecutive lines that start with '|': list of (first index, last index)"""
    runs, start = [], None
    for i, l in enumerate(lines + [""]):
        if l.startswith("|"):
            start = i if start is None else start
        elif start is not None:
            runs.append((start, i - 1))
            start = None
    return runs


def blocks_of(text):
    lines = text.split("\n")
    return [lines[a:b + 1] for a, b in table_runs(lines)]


def locate(block, src, used):
    """hits of an exact copy of the block in the two tables.md: (key, first line, last line), 1-based; the first free one is preferred"""
    hits = []
    n = len(block)
    for key, sl in src.items():
        for a in range(len(sl) - n + 1):
            if sl[a] == block[0] and sl[a:a + n] == block:
                hits.append((key, a + 1, a + n))
    free = [h for h in hits if not any(used[h[0]][i] for i in range(h[1] - 1, h[2]))]
    return (free or hits or [None])[0], len(hits)


def diagnose(block, src):
    """for every row that is not a line of the files: the nearest line and the numbers its cell does not hold"""
    allrows = [(k, l) for k, sl in src.items() for l in sl if l.startswith("|")]
    out = []
    for r in block:
        if any(r == l for _, l in allrows):
            continue
        cr = cells(r)
        cand = [(k, l, cells(l)) for k, l in allrows if len(cells(l)) == len(cr)]
        if not cand:
            out.append(f"row with {len(cr)} cells is near no line of the files: {r[:90]}")
            continue
        k, l, cl = min(cand, key=lambda c: sum(a != b for a, b in zip(cr, c[2])))
        for i, (a, b) in enumerate(zip(cr, cl)):
            if a != b:
                miss = [t for t in NUM.findall(a) if t not in NUM.findall(b)]
                out.append(f"row '{cr[0]}', cell {i + 1}: text '{a}' but the nearest line of tables.md ({k} part) has '{b}'; numbers not found in that cell: {miss}")
    return out


def compare_rows(expected, doc_rows, name, rep):
    """composed table: every cell against the value derived from the files"""
    n_num, bad = 0, []
    if len(expected) != len(doc_rows):
        rep.bad(f"{name}: {len(doc_rows)} rows in the text, {len(expected)} expected from the files")
        return 0
    for i, (e, d) in enumerate(zip(expected, doc_rows)):
        if len(e) != len(d):
            bad.append(f"row {i + 1}: {len(d)} cells, expected {len(e)}")
            continue
        for j, (ec, dc) in enumerate(zip(e, d)):
            n_num += len(NUM.findall(dc))
            if ec != dc:
                bad.append(f"row {i + 1} cell {j + 1}: text '{dc}', the files give '{ec}'; numbers not found: {[t for t in NUM.findall(dc) if t not in NUM.findall(ec)]}")
    if bad:
        for b in bad:
            rep.bad(f"{name}: {b}")
    else:
        rep.ok(f"{name}: {len(doc_rows)} rows, {n_num} numbers, every cell equals the value derived from the json/csv fields")
    return n_num


def census_rows():
    cen = json.loads(read(P1 / "census_names.json"))["summary"]
    run = json.loads(read(P1 / "run.json"))["counts"]
    rows = [[st, str(cen["by_status"][st]["objects"]), str(cen["by_status"][st]["categories"]), str(cen["by_status"][st]["families"]),
             str(run["status"][st])] for st in ("R12", "R2", "R0", "R1")]
    rows.append(["all", str(cen["objects"]), str(cen["categories"]), str(cen["families"]), str(run["objects_scored"])])
    return rows


def paired(part):
    d = P1 if part == "first" else P2
    with open(d / "paired.csv", newline="") as fh:
        return list(csv.DictReader(fh))


def words_rows(doc_rows):
    out = []
    for d in doc_rows:
        ep, part, line, stratum, ab, *_ = d
        a, b = [x.strip() for x in ab.split(" - ")]
        r = [x for x in paired(part) if x["line"] == line and x["stratum"] == stratum and x["A"] == a and x["B"] == b]
        if len(r) != 1:
            out.append([ep, part, line, stratum, ab, "no row", "no row", "no row", "no row"])
        else:
            r = r[0]
            out.append([ep, part, line, stratum, ab, str(int(r["n"])), str(int(r["n_fam"])), r["word"], r["word_md"]])
    return out


def expect_rows():
    e1, e2 = json.loads(read(P1 / "endpoints.json")), json.loads(read(P2 / "endpoints.json"))
    x1, x2 = e1["expectations"], e2["expectations"]
    q1, q3, nf, q2x = e1["endpoints"]["Q1"], e1["endpoints"]["Q3"], e1["endpoints"]["NEW_FOOD"], e2["endpoints"]["Q2x"]
    r12 = e1["counts"]["status"]["R12"]

    def one(v):
        return f"{v:.1f}"

    def band(key):
        lo, hi = re.search(r"between_(\d+)_and_(\d+)", key).groups()
        return f"{lo} to {hi}" + (" %" if "percent" in key else "")

    def flag(k):
        return "inside" if k["holds"] is True else "outside"

    def cell(q):
        return f"n {q['n']}, {q['n_fam']} fam"

    c = x1["counts_most_have_a_row"]
    p = x1["Q1_paired_BETTER_if_12_families"]
    p2 = x2["Q2x_paired_BETTER_if_12_families"]
    t12 = re.search(r"if_(\d+)_families", "Q1_paired_BETTER_if_12_families").group(1)
    t12x = re.search(r"if_(\d+)_families", "Q2x_paired_BETTER_if_12_families").group(1)
    nfk = "NEW_FOOD_S_between_8_and_14_if_10_objects"
    t10 = re.search(r"if_(\d+)_objects", nfk).group(1)
    k = x1[nfk]
    rows = [
        ["A5 item 6", "counts: objects in a category with a row (R12 or R2)", f"most of the {c['n_objects']} objects", str(c["n_R12_or_R2"]),
         f"{c['n_objects']} objects", flag(c)],
        ["A5 item 6", "Q1: F2, median APE of the mass", band("Q1_F2_between_5_and_9"), one(x1["Q1_F2_between_5_and_9"]["value"]), cell(q1["F2"]),
         flag(x1["Q1_F2_between_5_and_9"])],
        ["A5 item 6", "Q1: S on the same objects", band("Q1_S_between_9_and_14"), one(x1["Q1_S_between_9_and_14"]["value"]), cell(q1["S"]),
         flag(x1["Q1_S_between_9_and_14"])],
        ["A5 item 6", "Q1: paired difference F2 minus S", f"BETTER if at least {t12} families", p["word"], f"{p['n_fam']} fam",
         "does not apply" if p["applies"] is False else flag(p)],
        ["A5.2 (ii)", "Q1: paired difference F2 minus S", f"no resolvable word with {p['n_fam']} families", p["word"], f"{p['n_fam']} fam",
         "inside" if p["word"] == "NO RESOLVABLE DIFFERENCE" else "outside"],
        ["A5 item 6", "Q2: F1, median APE of the mass", band("Q2_F1_between_5_and_9"),
         "no value" if x1["Q2_F1_between_5_and_9"]["value"] is None else "value", f"{r12} objects", "no value" if x1["Q2_F1_between_5_and_9"]["holds"] is None else "?"],
        ["A5 item 6", "Q2: F1 minus S", "BETTER", "no word" if x1["Q2_paired_BETTER"]["word"] is None else "word", f"{r12} objects",
         "no value" if x1["Q2_paired_BETTER"]["holds"] is None else "?"],
        ["A5 item 6", "Q3: F2, share inside the 80 % mass range", band("Q3_F2_between_68_and_82_percent"),
         one(x1["Q3_F2_between_68_and_82_percent"]["value_percent"]) + " %", cell(q3["F2"]), flag(x1["Q3_F2_between_68_and_82_percent"])],
        ["A5 item 6", "NEW FOOD: S on the R0 objects", band(nfk) + f" if at least {t10} objects", one(k["value"]), f"n {k['n']}, {nf['S']['n_fam']} fam", flag(k)],
        ["A5.2 point 4", "Q2x: S on the objects of Q2x", band("Q2x_S_between_10_and_18"), one(x2["Q2x_S_between_10_and_18"]["value"]), cell(q2x["S"]),
         flag(x2["Q2x_S_between_10_and_18"])],
        ["A5.2 point 4", "Q2x: L, median APE of the mass", band("Q2x_L_between_5_and_10"), one(x2["Q2x_L_between_5_and_10"]["value"]), cell(q2x["L"]),
         flag(x2["Q2x_L_between_5_and_10"])],
        ["A5.2 point 4", "Q2x: L minus S", f"BETTER if at least {t12x} families", p2["word"], f"{p2['n_fam']} fam", flag(p2)],
        ["A5.2 point 4", "Q2x: coverage of the 80 % range of L", band("Q2x_coverage_L_between_65_and_82_percent"),
         one(x2["Q2x_coverage_L_between_65_and_82_percent"]["value_percent"]) + " %", cell(q2x["coverage_L"]),
         flag(x2["Q2x_coverage_L_between_65_and_82_percent"])],
    ]
    return rows


def csv_rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def crow(part, line, stratum, function, measure, kind="all"):
    d = P1 if part == "first" else P2
    r = [x for x in csv_rows(d / "cells.csv") if x["line"] == line and x["stratum"] == stratum and x["function"] == function
         and x["measure"] == measure and x["kind"] == kind]
    if len(r) != 1:
        raise KeyError(f"cells.csv ({part}): {len(r)} rows for {line}, {stratum}, {function}, {measure}, {kind}")
    return r[0]


def med(r):
    return f"{float(r['median_ape']):.1f} [{float(r['median_ape_lo']):.1f}, {float(r['median_ape_hi']):.1f}]"


def two(v, lo, hi):
    return f"{float(v):.2f} [{float(lo):.2f}, {float(hi):.2f}]"


def prow(part, line, stratum, a, b):
    r = [x for x in paired(part) if x["line"] == line and x["stratum"] == stratum and x["A"] == a and x["B"] == b]
    if len(r) != 1:
        raise KeyError(f"paired.csv ({part}): {len(r)} rows for {line}, {stratum}, {a} - {b}")
    return r[0]


def pdiff(r):
    """the two difference phrases of a paired row: (median of per-object differences, difference of medians)"""
    return (two(r["median_of_diffs"], r["median_of_diffs_lo"], r["median_of_diffs_hi"]),
            two(r["diff_of_medians"], r["diff_of_medians_lo"], r["diff_of_medians_hi"]))


def crowcov(part, line, stratum, function):
    d = P1 if part == "first" else P2
    r = [x for x in csv_rows(d / "coverage.csv") if x["line"] == line and x["stratum"] == stratum and x["function"] == function]
    if len(r) != 1:
        raise KeyError(f"coverage.csv ({part}): {len(r)} rows for {line}, {stratum}, {function}")
    return r[0]


def pct(r):
    return f"{float(r['share']) * 100:.1f} % [{float(r['ci_lo']) * 100:.1f}, {float(r['ci_hi']) * 100:.1f}]"


def frag_list():
    """sentences of the prose that tie numbers to the cell they come from; each is built from the csv/json files and must stand in the text"""
    fr = []
    fam = lambda r: f"{int(r['n'])} objects in {int(r['n_fam'])} families"
    # first part
    f2, s = crow("first", "mass_primary", "seen", "F2", "mass"), crow("first", "mass_primary", "seen", "S", "mass")
    fr.append(("Q1 cell", f"F2 {med(f2)} and S {med(s)} on {fam(f2)}"))
    md, dm = pdiff(prow("first", "mass_primary", "seen", "F2", "S"))
    fr.append(("Q1 paired", f"has the median of per-object APE differences {md} and the difference of medians {dm}"))
    r0, r0a = crow("first", "mass_primary", "R0", "S", "mass"), crow("first", "mass_all", "R0", "S", "mass")
    fr.append(("NEW FOOD", f"S {med(r0)} on {int(r0['n'])} mass-ok objects in {int(r0['n_fam'])} families, and {med(r0a)} on all {int(r0a['n'])} weighed objects in {int(r0a['n_fam'])} families"))
    v1 = crow("first", "mass_v1def", "R0", "S", "mass")
    fr.append(("NEW FOOD on the line of section 5", f"S on R0 is {med(v1)} on {fam(v1)}"))
    c2, c1 = crowcov("first", "mass_primary", "all", "F2"), crowcov("first", "mass_primary", "all", "F1")
    fr.append(("Q3", f"F2 {pct(c2)} ({c2['n_covered']} of {c2['n']}) and F1 {pct(c1)} ({c1['n_covered']} of {c1['n']}, h {float(c1['h']):.3f})"))
    cen = json.loads(read(P1 / "census_names.json"))["summary"]
    ca = cen["cells_at_most"]
    q1c, nfc = crow("first", "mass_primary", "seen", "S", "mass"), crow("first", "mass_primary", "R0", "S", "mass")
    fr.append(("census upper bounds", f"{ca['Q1_seen_R12_plus_R2']['objects']} objects in {ca['Q1_seen_R12_plus_R2']['families']} families for Q1, "
               f"{ca['Q2_R12']['objects']} objects for Q2 and {ca['NEW_FOOD_R0']['objects']} objects in {ca['NEW_FOOD_R0']['families']} families for the NEW FOOD cell"))
    fr.append(("cells of the run", f"{int(q1c['n'])} objects in {int(q1c['n_fam'])} families for Q1 and {int(nfc['n'])} objects in {int(nfc['n_fam'])} families for NEW FOOD"))
    fr.append(("families in two statuses", f"(`families_with_more_than_one_status` {cen['families_with_more_than_one_status']} in the census)"))
    # second part
    L, S, F = (crow("second", "mass_primary", "all", f, "mass") for f in ("L", "S", "F2"))
    fr.append(("Q2x cell", f"L {med(L)}, S {med(S)} and F2 {med(F)} on {fam(L)}"))
    a1, a2 = pdiff(prow("second", "mass_primary", "all", "L", "S")), pdiff(prow("second", "mass_primary", "all", "L", "F2"))
    fr.append(("Q2x paired", f"L minus S has the median of per-object APE differences {a1[0]} and the difference of medians {a1[1]}; L minus F2 has {a2[0]} and {a2[1]}"))
    L2, S2, F2r = (crow("second", "mass_primary", "R2", f, "mass") for f in ("L", "S", "F2"))
    fr.append(("Q2x stratum R2", f"R2 ({int(L2['n'])} objects in {int(L2['n_fam'])} families), L {med(L2)} against S {med(S2)} and F2 {med(F2r)}"))
    L0, S0 = (crow("second", "mass_primary", "R0", f, "mass") for f in ("L", "S"))
    fr.append(("Q2x stratum R0", f"R0 ({int(L0['n'])} objects in {int(L0['n_fam'])} families; A5.2 point 2: rows built from held-out objects only), L {med(L0)} against S {med(S0)}"))
    cl, cf = crowcov("second", "mass_primary", "all", "L"), crowcov("second", "mass_primary", "all", "F2")
    fr.append(("Q2x coverage", f"{pct(cl)} ({cl['n_covered']} of {cl['n']}, h {float(cl['h']):.3f}); F2 on the same objects {pct(cf)}"))
    kp = {k: (crow("second", "mass_primary", "all", "L", "mass", k), crow("second", "mass_primary", "all", "S", "mass", k)) for k in ("pieces", "pile", "single", "solid")}
    fr.append(("Q2x by kind", f"pieces {med(kp['pieces'][0])} against {med(kp['pieces'][1])} ({fam(kp['pieces'][0])}); the kinds pile ({kp['pile'][0]['n_fam']} families), "
               f"single ({kp['single'][0]['n_fam']}) and solid ({kp['solid'][0]['n_fam']}) are marked as not assessed (fewer than 5 families)"))
    k0 = {f: crow("second", "kcal_primary", "all", f, "kcal_e0") for f in ("L", "S")}
    fr.append(("Q2x kcal", f"E0: L {med(k0['L'])} against S {med(k0['S'])} on {fam(k0['L'])}; E1 gives the same median APE with the same interval"))
    # run.json, gates, status
    ri = json.loads(read(P2 / "run.json"))["gates_internal"]
    lg, lk, sm = ri["g_ledger"], ri["g_leak"], ri["g_a5_same_rows"]
    fr.append(("ledger", f"the ledger of the pool reader ({lg['ids_allowed']} ids allowed, {lg['ids_requested_from_the_pool_reader']} requested, "
               f"{lg['ids_requested_that_are_not_allowed']} requested that are not allowed, {lg['ids_allowed_but_not_requested']} allowed but not requested)"))
    fr.append(("leak probe", f"the leak probe ({lk['probes']} probes on the {lk['eligible_objects']} eligible objects, weight and density multiplied by {lk['factor']} in memory"))
    fr.append(("shared columns", f"({sm['values_compared']} values compared, no mismatch, the family label skipped)"))
    fr.append(("reader", f"The first part read {json.loads(read(P1 / 'run.json'))['reader']['ids_requested_count']} pool records (`reader.ids_requested_count`) and the second part "
               f"{json.loads(read(P2 / 'run.json'))['reader']['ids_requested_count']}"))
    g1, g2 = json.loads(read(P1 / "dryrun243/gates.json")), json.loads(read(P1 / "loo_dry243/gates.json"))
    v2, v1d = g1["g_a"]["version_2"], g1["g_a"]["version_1"]
    fr.append(("dryrun243 a", f"{v2['values_compared']} numeric values each, largest scaled differences {v2['max_scaled_difference']} (version 2) and "
               f"{v1d['max_scaled_difference']} (version 1) against the tolerance {v2['tolerance']}"))
    fr.append(("dryrun243 b", f"`k9_indep.py` {g1['g_b']['clean']['checks']} checks, {g1['g_b']['clean']['mismatches']} mismatches ({g1['g_b']['tampered_copy']['mismatches']} "
               f"in a copy with two values changed); a second run gives {g1['g_c']['files_compared']} equal files"))
    rr, rt = g2["g_repro_resid"], g2["g_repro_table"]
    fr.append(("loo_dry243 residuals", f"{rr['numeric_values_compared']} numeric values, largest scaled difference {rr['max_scaled_difference_loo_columns']} "
               f"(object-side columns {rr['max_scaled_difference_object_columns']}) against the tolerance {rr['tolerance']}"))
    fr.append(("loo_dry243 table", f"{rt['numeric_values_compared']} numeric values in {rt['rows_compared']} rows, largest scaled difference {rt['max_scaled_difference']} "
               f"against the tolerance {rt['tolerance']}"))
    fr.append(("loo_dry243 indep", f"`k9x_indep.py` {g2['g_indep']['clean']['checks']} checks, {g2['g_indep']['clean']['mismatches']} mismatches "
               f"({g2['g_indep']['tampered_copy']['mismatches']} in a copy with two values changed); a second run gives {g2['g_second_run']['files_compared']} equal files"))
    st = read(KCAL / "STATUS_K9b.md")
    ic = re.findall(r"independent check of (\S+?): (\d+) checks, (\d+) mismatches", st)
    if len(ic) == 4:
        fr.append(("independent checks of the run", f"`k9_indep.py` on the first part, {ic[0][1]} checks, {ic[0][2]} mismatches; `k9x_indep.py` on the second part, "
                   f"{ic[1][1]} checks, {ic[1][2]} mismatches"))
        fr.append(("independent checks of the second run", f"the two recomputations give the same counts ({ic[2][1]} and {ic[3][1]} checks, {ic[2][2]} mismatches)"))
    rd = re.search(r"coverage flags decided by rounding[^:]*: (\d+)", st)
    if rd:
        fr.append(("boundary flags", f"coverage flags decided by rounding (the sheet value on the boundary of its range within 1e-9): {rd.group(1)}"))
    return fr


def bool_claims():
    """claims that are not sentences: (description, truth)"""
    out = []
    cf = {r["line"] + "|" + r["stratum"] + "|" + r["function"]: r for r in csv_rows(P1 / "coverage.csv")}
    a, b, c = cf["mass_primary|all|F2"], cf["mass_primary|seen|F2"], cf["mass_primary|R0|F2"]
    out.append(("coverage.csv: F2 on the whole cell has source row+shipped rule and an empty h, on the R2 objects source row, on the R0 objects source shipped rule",
                a["source"] == "row+shipped rule" and a["h"] == "" and b["source"] == "row" and c["source"] == "shipped rule"))
    e0 = {f: crow("second", "kcal_primary", "all", f, "kcal_e0") for f in ("L", "S")}
    e1 = {f: crow("second", "kcal_primary", "all", f, "kcal_e1") for f in ("L", "S")}
    out.append(("loo cells.csv: kcal_primary, L and S, E1 has the same median APE and interval as E0",
                all(med(e0[f]) == med(e1[f]) for f in ("L", "S"))))
    for part, d in (("first", P1), ("second", P2)):
        zero = sorted(r["category"] for r in csv_rows(d / "categories.csv") if int(r["n_mass_ok"]) == 0)
        out.append((f"categories.csv ({part}): French_Fry is the only category with no mass-ok object (found: {zero})", zero == ["French_Fry"]))
    kinds = [crow("second", "mass_primary", "all", "L", "mass", k) for k in ("pile", "single", "solid")]
    out.append(("loo cells.csv: the kinds pile, single and solid are not assessed", all(k["assessed"] != "yes" for k in kinds)))
    out.append(("loo cells.csv: the kind pieces is assessed", crow("second", "mass_primary", "all", "L", "mass", "pieces")["assessed"] == "yes"))
    c = json.loads(read(P1 / "census_names.json"))["summary"]
    fams = c["by_status"]["R2"]["families"] + c["by_status"]["R0"]["families"]
    out.append((f"census: the families of R2 and R0 ({fams}) add to more than the {c['families']} families of the list", fams > c["families"]))
    nl = csv_rows(P2 / "no_loo_row.csv")
    out.append((f"no_loo_row.csv lists 2 objects: {[r['category'] for r in nl]}", len(nl) == 2))
    sm = json.loads(read(P2 / "run.json"))["gates_internal"]["g_a5_same_rows"]
    out.append(("loo/run.json: the columns of the 102 objects equal those of the first part, no mismatch, only the family label skipped",
                sm["pass"] is True and sm["mismatches"] == [] and sm["columns_skipped"] == ["family"] and sm["objects_compared"] == 102))
    st9b = read(KCAL / "STATUS_K9b.md")
    ic = re.findall(r"independent check of (\S+?): (\d+) checks, (\d+) mismatches", st9b)
    out.append(("STATUS_K9b.md: the second run gives the same counts of checks and mismatches as the first, for both parts",
                len(ic) == 4 and ic[2][1:] == ic[0][1:] and ic[3][1:] == ic[1][1:]))
    out.append(("STATUS_K9b.md: the log of the run was born at 21:17:02 and its exit file at 21:17:42, the run took about 40 s, exit status 0",
                "run1.log born 21:17:02" in st9b and "run1.exit 21:17:42" in st9b and "about 40 s" in st9b and "exit=0" in st9b))
    r1, r2 = json.loads(read(P1 / "run.json")), json.loads(read(P2 / "run.json"))
    out.append(("both run.json: go_txt_sha256 equals the sha256 of GO.txt, ids file sha256 equals ids_102.json, run commit equals the commit given",
                r1["go_txt_sha256"] == r2["go_txt_sha256"] == sha(P1 / "GO.txt") and r1["ids_file"]["sha256"] == sha(P1 / "ids_102.json")
                and r1["commit"]["commit"] == r1["commit"]["given"] == r2["commit"]["commit"] and r1["freeze"]["pipeline_check"]["all_match"] and r2["freeze"]["pipeline_check"]["all_match"]))
    return out


def expect_consistency():
    """the files' own holds against the band written in the key: a value inside its band holds"""
    bad = []
    for p in (P1, P2):
        for key, k in json.loads(read(p / "endpoints.json"))["expectations"].items():
            m = re.search(r"between_(\d+)_and_(\d+)", key)
            if not m or not isinstance(k, dict):
                continue
            v = k.get("value", k.get("value_percent"))
            if v is None:
                continue
            if (int(m.group(1)) <= v <= int(m.group(2))) != k["holds"]:
                bad.append(f"{key}: value {v}, holds {k['holds']}")
    return bad


def prose_of(sec):
    out, fence = [], False
    for l in sec.split("\n"):
        if l.startswith("```"):
            fence = not fence
            continue
        if fence or l.startswith(("#", "|", ">")):
            continue
        out.append(l)
    return re.sub(r"`[^`]*`", " ", "\n".join(out))


def strip_refs(t):
    t = re.sub(r"\d{4}-\d{2}-\d{2}", " ", t)
    t = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\b", " ", t)
    t = re.sub(r"\b(?:[Ss]ub)?[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", t)
    t = re.sub(r"\b(?:items?|points?)\s+\d+", " ", t)
    return t


def corpus_text():
    return {p.name if p.parent == P1 else p.parent.name + "/" + p.name: read(p) for p in CORPUS}


def check_section(sec, ctx):
    """checks 3 to 8 on the text of section 9 (the reading replaced by a placeholder line); returns a Report"""
    rep = Report()
    src = ctx["src"]
    used = {k: [0] * len(v) for k, v in src.items()}
    n_verb_rows = n_verb_nums = n_blocks = 0
    composed = {CENSUS_HDR: "census", WORDS_HDR: "words", EXPECT_HDR: "expectations"}
    n_comp_nums = 0
    seen_composed = set()
    # 3. tables
    for block in blocks_of(sec):
        n_blocks += 1
        if block[0] in composed:
            name = composed[block[0]]
            seen_composed.add(name)
            body = [cells(r) for r in block[2:]]
            if name == "census":
                n_comp_nums += compare_rows(census_rows(), body, "composed table census", rep)
            elif name == "words":
                n_comp_nums += compare_rows(words_rows(body), body, "composed table words", rep)
            else:
                n_comp_nums += compare_rows(expect_rows(), body, "composed table expectations", rep)
            continue
        hit, nhits = locate(block, src, used)
        if hit is None:
            rep.bad(f"block {n_blocks} (first row '{block[0][:70]}'): not a verbatim copy of lines of the two tables.md")
            for m in diagnose(block, src):
                rep.bad("   " + m)
            continue
        key, a, b = hit
        for i in range(a - 1, b):
            used[key][i] += 1
        rows = len(block) - 2
        nums = sum(len(NUM.findall(r)) for r in block[2:])
        n_verb_rows += rows
        n_verb_nums += nums
        rep.ok(f"block {n_blocks}: lines {a} to {b} of tables.md ({key} part): {rows} rows, {nums} numbers, each in the cell of the line it was copied from"
               + ("" if nhits == 1 else f" ({nhits} identical places in the files, the first free one is named)"))
    for name in composed.values():
        rep.check(name in seen_composed, f"composed table {name} present", f"composed table {name} missing from the text")
    for key, sl in src.items():
        runs = table_runs(sl)
        miss = [(a + 1, b + 1) for a, b in runs if not all(used[key][i] == 1 for i in range(a, b + 1))]
        rep.check(not miss, f"{key} part: all {len(runs)} tables of tables.md are copied, each once",
                  f"{key} part: tables of tables.md not copied exactly once (lines): {miss}")
    rep.info(f"numbers in the tables: {n_verb_nums} in {n_verb_rows} verbatim rows and {n_comp_nums} in the composed tables; "
             f"{sum(1 for r in rep.problems if r.startswith(('block', 'composed')))} table problems")
    # 4. quotes
    flat = {l for sl in src.values() for l in sl}
    quotes = [l[2:] for l in sec.split("\n") if l.startswith("> ")]
    badq = [q[:60] for q in quotes if q not in flat]
    rep.check(not badq and quotes, f"{len(quotes)} quoted lines are lines of the two tables.md", f"quoted lines not found in tables.md: {badq}")
    # 5. prose
    prose = prose_of(sec)
    phrases = PHRASE.findall(prose)
    all_tables_text = "\n".join("\n".join(sl) for sl in src.values())
    badp = sorted({p for p in phrases if p not in all_tables_text})
    rep.check(not badp, f"prose: {len(phrases)} value phrases ('x [lo, hi]'), all found in tables.md", f"prose: value phrases not found in tables.md: {badp}")
    toks = NUM.findall(strip_refs(prose))
    ctok = ctx["tokens"]
    miss = sorted({t for t in toks if (t not in ctok if t.startswith("-") else (t not in ctok and "-" + t not in ctok))})
    rep.check(not miss, f"prose: {len(toks)} number tokens ({len(set(toks))} distinct), all found in the corpus",
              f"prose: numbers not found in the corpus: {miss}")
    for t in miss:
        i = strip_refs(prose).find(t)
        rep.info("   not found: " + t + " | " + strip_refs(prose)[max(0, i - 50):i + 20].replace("\n", " "))
    # 6. hashes
    textall = sec
    bad = []
    n64 = n40 = n8 = 0
    for h in set(HEX64.findall(textall)):
        n64 += 1
        if h not in ctx["hash64"]:
            bad.append("sha256 " + h)
    for h in set(HEX40.findall(textall)):
        n40 += 1
        if h not in ctx["hashtext"] and h[:8] not in ctx["hashtext"]:
            bad.append("commit " + h)
    for h in set(HEX8.findall(textall)):
        n8 += 1
        if h not in ctx["hashtext"]:
            bad.append("short " + h)
    rep.check(not bad, f"hashes: {n64} sha256, {n40} commit hashes, {n8} short hashes, all found in the corpus (sha256 also recomputed from the files)",
              f"hashes not found in the corpus: {bad}")
    # 7. seal scan
    hits = re.findall(r"s99[67]\d{3}", textall) + re.findall(r"(?<![\w])c2_", textall) + [f for f in FORBIDDEN if f in textall]
    rep.check(not hits, "seal scan: no scene id s996000 to s997999, no prefix c2_, no forbidden path in the text", f"seal scan hits: {hits}")
    # 8. claims
    m = re.search(r"on (\d+) of the (\d+) rows of the line `mass_primary` of the second part", textall)
    rows2 = [r for r in paired("second") if r["line"] == "mass_primary"]
    agree = sum(1 for r in rows2 if r["word"] == r["word_md"])
    rep.check(m is not None and (int(m.group(1)), int(m.group(2))) == (agree, len(rows2)),
              f"claim: the two words agree on {agree} of the {len(rows2)} rows of the line mass_primary of the second part",
              f"claim about agreeing words not as the file: text {m.groups() if m else None}, paired.csv {(agree, len(rows2))}")
    q1 = [r for r in paired("first") if r["line"] == "mass_primary" and r["stratum"] == "seen" and r["A"] == "F2" and r["B"] == "S"]
    rep.check(len(q1) == 1 and q1[0]["word"] == q1[0]["word_md"], "claim: the two words are the same on the Q1 row (paired.csv, first part)",
              "claim about the Q1 words is not as the file")
    for part, d in (("first", P1), ("second", P2)):
        n = len(read(d / "left_out.csv").strip().split("\n"))
        rep.check(n == 1, f"claim: left_out.csv of the {part} part holds its header line only", f"left_out.csv of the {part} part has {n} lines")
    # 8b. sentences of the prose built from the files, and claims that are not sentences
    fr = frag_list()
    badf = [(n, t[:80]) for n, t in fr if t not in textall]
    rep.check(not badf, f"prose claims: {len(fr)} sentences built from the csv, json and status files stand in the text as written",
              f"prose claims not found in the text as built from the files: {badf}")
    for d, truth in bool_claims():
        rep.check(truth, "claim: " + d, "claim fails: " + d)
    ex = expect_consistency()
    rep.check(not ex, "expectations: in both endpoints.json every value lies inside its band exactly when the file says holds true", f"inconsistent expectations: {ex}")
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default=str(WT / "docs/KCAL_STAGE.md"))
    ap.add_argument("--save-planted", default=None)
    a = ap.parse_args()
    doc = read(a.doc)
    rep = Report()
    print("k9_doccheck.py: document check of section 9 of docs/KCAL_STAGE.md (standard library only)")
    try:
        shown = str(Path(a.doc).resolve().relative_to(WT))
    except ValueError:
        shown = a.doc
    print(f"document: {shown}, {doc.count(chr(10))} lines")
    # 1. structure
    rep.check(doc.count("\n" + HEADING + "\n") == 1, "the heading of section 9 stands once", "the heading of section 9 is missing or stands more than once")
    i = doc.find("\n" + HEADING + "\n") + 1
    j = doc.find("\n## ", i + len(HEADING))
    sec = doc[i:] if j < 0 else doc[i:j + 1]
    later = "" if j < 0 else doc[j + 1:]
    pre = doc[:i]
    rep.check(pre.endswith("\n\n"), "one blank line before the heading", "no single blank line before the heading")
    pre_image = pre[:-1]
    rep.check(sha_text(pre_image) == PRE_SHA256 and pre_image.count("\n") == PRE_LINES,
              f"the document before section 9 is the document as it was: {PRE_LINES} lines, sha256 {PRE_SHA256}",
              f"the document before section 9 differs from the document as it was (sha256 {sha_text(pre_image)}, {pre_image.count(chr(10))} lines)")
    if later:
        rep.info(f"{later.count(chr(10))} lines of later sections follow section 9 (not checked here)")
    else:
        rep.ok("section 9 is the last section of the document")
    rep.info(f"section 9: {sec.count(chr(10))} lines")
    reading = read(READING)
    rep.check(sec.count(reading) == 1, "the planner's reading stands once in section 9", f"the planner's reading stands {sec.count(reading)} times in section 9")
    rd_sha = sha(READING)
    rep.check(sha_text(reading) == rd_sha and rd_sha in sec,
              f"the inserted block equals the file kcal_section9_reading.md byte for byte (sha256 {rd_sha}; the same sha256 is written in the text)",
              "the inserted block or the sha256 in the text is not the file's")
    sec_wo = sec.replace(reading, "\n(the planner's reading, checked above)\n", 1)
    # 2. SHA256SUMS
    for part, d in (("first", P1), ("second", P2)):
        lines = [l for l in read(d / "SHA256SUMS.txt").split("\n") if l.strip()]
        badf = []
        for l in lines:
            h, name = l.split(None, 1)
            f = d / name.strip()
            if not f.is_file() or sha(f) != h:
                badf.append(name.strip())
        rep.check(not badf, f"{part} part: SHA256SUMS.txt lists {len(lines)} files, every one on disk with that sha256 (the files are the run's)",
                  f"{part} part: files that differ from SHA256SUMS.txt: {badf}")
    # corpus
    texts = corpus_text()
    ctx = {"src": src_lines(), "tokens": set()}
    for t in texts.values():
        ctx["tokens"] |= set(NUM.findall(t))
    htext = "\n".join(texts.values()) + "\n" + pre
    ctx["hashtext"] = htext
    ctx["hash64"] = set(HEX64.findall(htext)) | {sha(P1 / "GO.txt"), sha(P1 / "ids_102.json"), sha(P1 / "SHA256SUMS.txt"), sha(P2 / "SHA256SUMS.txt"), rd_sha}
    rep.info(f"corpus: {len(texts)} files, {len(ctx['tokens'])} distinct number tokens: " + ", ".join(sorted(texts)))
    r3 = check_section(sec_wo, ctx)
    rep.lines += r3.lines
    rep.problems += r3.problems
    for l in rep.lines:
        print(l)
    print("RESULT of the document check:", "OK" if not rep.problems else f"{len(rep.problems)} problem(s)")
    # planted changes
    print()
    print("planted changes: each is one number changed in a copy of the section; the check is run on the copy and must report it")
    miss = 0
    for n, (name, old, new) in enumerate(PLANTS, 1):
        if sec_wo.count(old) != 1:
            print(f"FAIL {name}: the string to change stands {sec_wo.count(old)} times in the section")
            miss += 1
            continue
        copy = sec_wo.replace(old, new, 1)
        if a.save_planted:
            Path(a.save_planted).mkdir(parents=True, exist_ok=True)
            (Path(a.save_planted) / f"section9_planted_P{n}.md").write_text(copy)
        rp = check_section(copy, ctx)
        got = bool(rp.problems)
        miss += 0 if got else 1
        print(f"{'ok  ' if got else 'FAIL'} {name}: '{old[:70]}' -> '{new[:70]}': {len(rp.problems)} problem(s) reported" if got else
              f"FAIL {name}: the change was not reported")
        for p in rp.problems[:3]:
            print("       reported: " + p[:230])
    print("RESULT of the planted changes:", "all reported" if miss == 0 else f"{miss} not reported")
    sys.exit(0 if not rep.problems and miss == 0 else 1)


def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()


if __name__ == "__main__":
    main()
