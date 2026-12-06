# C9: PAR's note A10.1 read against the registered A10 (the registrar's reading, MAIN/realsession, 2026-12-06)

Read: `/home/nate/data/foodseg_par/coord/kcal_session_note_A10_1.md` (sha256 `a7d6271c6986dc021bf08dd9fcd26b5c453c34cdb824a6aa42eabcad2c09e812`, 25 lines) against A10 and MAIN's note on A10 in `docs/REAL_SESSION_PREREG.md` (heading `### A10, 2026-12-06 12:56 CST`), and against the rest of the document (A1 to A11.1, the planner's note of 15:03 CST).

## 1. The condition of point 2 of A10, element by element

Point 2 of A10 (the bullet on F2): "Its lines count as stated in advance only if its freeze commit, and the commit of the tool that reads it, are logged in COORDINATION.md and added to this addendum by a dated note before the first scan. Otherwise every F2 line is printed with the label 'exploratory'."

| element of the condition | what the note does | checked |
|---|---|---|
| the freeze commit of F2 is logged in COORDINATION.md | names `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12` (13:22:54 CST), "logged at 13:25 CST" | the entry exists (line 2532, PAR/kcal, 13:25 CST) and names the full hash: `c0_c1_facts.txt` |
| the commit of the tool that reads it is logged | names `7ecf718a6a2963ec3c8a4d2814bec86fbedfa747` (15:15:18 CST), "logged at 15:33 CST, before this note was sent" | the entry exists (line 2650, PAR/kcal, 15:33 CST), names the full hash, the file sha256 and the replaced tool: `c0_c1_facts.txt` |
| both are added to the addendum by a dated note | the note is dated ("written 2026-12-06 15:35 CST by the clock read before writing"); MAIN registers it as A10.1 with its own time from `date` | note file time 15:36:35, PAR's "sent" entry 15:37 CST (line 2657): both after the two entries |
| before the first scan | "no scan of the session exists" | `/home/nate/Thesis/data/real_session/session1` (S1) and `/home/nate/Thesis/data/scans` do not exist; the only scan folders are the two October development scans |
| the F2 evidence statement stays (developed after the look at 59 held-out objects, cross-validated only) | point 1, last sentence: "developed after the look at 59 formerly held-out objects; its figures are cross-validated development figures (`docs/KCAL_STAGE.md` sections 7 and 8) and are never called held-out" | text read: the statement is kept and sharpened (never called held-out) |

The condition is met in full. The note also states the converse of the condition (point 3: without registration the second option is left out and every F2 line is labelled "exploratory"), which is point 2 of A10 again.

## 2. No claim, test or verdict

The note opens with "Descriptive, no claim. ... it attaches no claim, test or verdict to anything." Read point by point (1 to 9): point 1 names and describes F2 (a frozen function, no result); 2 names the tool; 3 gives the command; 4 and 5 and 6 report gates, rehearsals and numbers of development scans ("nothing here is a result", "As in A10: ... nothing here is a result"); 7 answers MAIN's four points; 8 is the author's expectation for F2 (see 3 below); 9 lists limits. No threshold is attached to a number, no line is called better, worse, passed or failed, and no number of the note enters a registered claim, band or table of the pre-registration. Nothing selected from a rehearsal.

## 3. What the note contains beyond the condition of point 2 (listed, not judged)

1. **The tool commit of A10 is replaced.** Point 2 of the note: `7ecf718a` "replaces `aa1dc2fef3037a150333ec52c7df287efb10cc93` as the tool of point 7 of A10 for every run on the session". That is a change of an item of A10 (its Source line, the bullet "The tool" of its point 2 and the tool commit of its point 7 name `aa1dc2fe`), for the S and F1 lines as well as for F2. It is declared in the note's first paragraph ("except as stated in points 2 and 3"), and its effect on every registered line was tested: the registered rehearsal command without any F2 option gives 10 of 10 files byte-identical to the files committed at `31ca4046` (C3), MAIN's step-B3 command gives `cells.csv` and `tables.md` byte-identical to MAIN's committed files (C4), and F2 adds lines only (G6 re-done, 9 of 9 tables). The numbers of the registered lines do not move; the replacement is a change of the commit, not of a number or a rule.
2. **The command of A10 point 7 gets two options** (`--version2 --f2-status registered`), valid as "registered" only if the note is registered before the first scan (point 3). Without the options the command is A10's.
3. **F2's name resolution is described** (point 1): (a) equality of the normalised names, (b) an alias map built from the sheet (an alias in `name_aliases` of a food item points to that item's `food_name`, used only when that food name has a row); a step (c) was removed by a rule written before its numbers existed. A10 described F2 only as "more rows". This is a description of what the freeze commit holds (13 files, hashed), not a change of S or F1; the tool reads the sheet's alias column that it already read.
4. **New text with no registered counterpart:** the rehearsal with F2 (point 5), the rehearsal of the A9 arms (point 6) and the gates G1 to G6 (point 4), all on development scans (nothing is selected from them; the numbers of points 5 and 6 equal MAIN's re-runs, 25 of 25); the answers to MAIN's four points of the registration entry (point 7); limits in addition to point 10 of A10 (point 9).
5. **A new expectation, point 8** ("Stated before any scan exists (the author's expectation for F2)": F2 equals F1 within 1.3 % of the density where F1 has a row; for the 19 new rows D for F2 is at or below D for F1; without such a food the F2 lines repeat the F1 lines). It has the form of point 8 of A10, which MAIN registered as "the author's expectation" and not as a claim; it carries no threshold with a verdict and attaches nothing to a table. MAIN registers it in that form and does not judge it.

Nothing else: no other registered item of A10 (columns read, rows-used rule, truth rule, arms, read-outs D, M, K, R, statistics, the bootstrap, the output files, the expectation of A10 point 8, the limits of A10 point 10) is changed, and no item of the rest of the document is touched (A1 to A9.2, A11, A11.1, the planner's note of 15:03 CST).

## 4. Statements of the note that do not hold to the letter (remarks, none changes a registered item)

- Point 7(1), "without them the run stops with exit status 2 and names them": exit status 2 holds; the message names `data/fndds/fndds_2019_2020_per100g.csv` in full and `data/nutrition_local.csv` only as the prefix `data/nutritio`, because the version-1 module `par_kcal_heldout.py` cuts the message at 600 characters (`c2_bare_archive.txt`). The same at `aa1dc2fe`.
- Point 1, "they move by at most 1.3 %": the largest change of a shared row's shrunk density is 1.310 %, which is 1.3 % to the one decimal of the note.
- Point 1 writes "chicken thighs" and "chicken wings"; the table's keys are the normalised singular strings "chicken thigh" and "chicken wing".
- Point 7(3), "`docs/KCAL_SESSION.md` names 37 tests and the tool commit of point 2": true at the rehearsal commit `17fcdfc3` and at the branch head; the copy inside the archive of the tool commit is the older one (30 tests, `aa1dc2fe`), because the document was updated by the later commit (`e7_kcal_session_doc.txt`).
- Point 6 ("the plate scan has no measured floor and gives no line") and MAIN's pair: MAIN's note on A10 said that the A9 file combined with the committed A8 file "joins on no row". Exactly: the plate scan's two rows find their keys and carry no volume, the towel scan's two rows find none (plate P01 in the a8 file, P02 in the A9 file): 2 of the 8 used rows find a key, none carries a volume; the new message says so (`c6_arm_file_message.txt`).

Verdict of the registrar: the note meets the condition of point 2 of A10; it adds no claim, test or verdict; the two changes of A10 items (the tool commit and the two command options) are declared in the note itself, are value-neutral for every registered line (re-run), and are registered as such in MAIN's note; the points of section 3 are listed there.
