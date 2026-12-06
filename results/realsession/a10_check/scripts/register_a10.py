"""MAIN/realsession A10: register PAR/kcal's proposal verbatim as amendment A10 in docs/REAL_SESSION_PREREG.md, add the three-line pointer to docs/REAL_SESSION_RUN.md, and verify by script.

usage: python register_a10.py WORKTREE PROPOSAL.md EXPECTED_SHA256 CHECK_COMMIT VERIFICATION_OUT.txt
Only ever ADDS text: the old text of both documents is kept byte for byte (checked), PAR's text is copied line by line except that its first line, a heading, becomes a bold line.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

WT, PROP, EXPECT, CHK, VOUT = sys.argv[1:6]
WT, PROP = Path(WT), Path(PROP)
prereg, runsheet = WT / "docs" / "REAL_SESSION_PREREG.md", WT / "docs" / "REAL_SESSION_RUN.md"
V = []


def say(s):
    V.append(s)
    print(s)


raw = PROP.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
say(f"proposal {PROP}: sha256 {sha}; expected {EXPECT}: {'equal' if sha == EXPECT else 'DIFFERENT'}")
if sha != EXPECT:
    raise SystemExit("the proposal changed: stop")
text = raw.decode("utf-8")
assert "@" not in text, "an e-mail address or similar in the proposal"
plines = text.split("\n")
assert plines[-1] == "" and len(plines) == 48, len(plines)             # 47 lines, each ending in a newline
plines = plines[:-1]
assert plines[0].startswith("### Proposed addendum: ")
bold_first = "**" + plines[0][len("### "):] + "**"
ts = subprocess.check_output(["date", "+%Y-%m-%d %H:%M"], text=True).strip()
tz = subprocess.check_output(["date", "+%Z"], text=True).strip()
assert tz == "CST", tz
CHECK = "results/realsession/a10_check"
heading = f"### A10, {ts} CST: descriptive mass and density read-outs by the re-pricing function of track PAR/kcal (text by PAR/kcal; registered by MAIN before any scan of the session exists)"
source = (f"Source: `{PROP}` ({len(plines)} lines, sha256 `{sha}`), the text of PAR/kcal (branch `par-tracks`; tool commit `aa1dc2fef3037a150333ec52c7df287efb10cc93`). "
          "The text between this line and the line **MAIN's note on A10** is that file VERBATIM, line by line; the only change is that its first line, a heading (`###`) in the file, is a bold line here so that the heading levels of this document stay as they are "
          f"(checked by script: `{CHECK}/scripts/register_a10.py`, result in `{CHECK}/registration_verification.txt`).")
note = f"""**MAIN's note on A10** (not part of PAR's text; written by track MAIN/realsession at the time of the heading above, before any scan of the session exists; the files named are in `{CHECK}/` (commit `{CHK}`), their scripts in its `scripts/`)

1. *What A10 is for MAIN.* It adds read-outs only. It changes no registered claim, arm, table, exclusion, guard or command of MAIN (A1 to A9.2), adds no step to the owner's day (`docs/REAL_SESSION_DAY.md`) and attaches no claim to anything; MAIN's own scoring of a part is its reference line and its input, never its output. PAR/kcal's text is registered as written: MAIN has not edited it and does not judge its content, its expectation (point 8) or its statistics.
2. *Who runs it.* MAIN does not run it on session day. PAR/kcal runs the command of point 7 on branch `par-tracks` after MAIN's scoring of a part has been run and logged in `/home/nate/Thesis/COORDINATION.md` (pointer in `docs/REAL_SESSION_RUN.md` section 11); MAIN may re-run it from a clean `git archive` of the tool commit and compare the sha256 of every output but `run.json`. A bare `git archive` of `aa1dc2fe` lacks two data files that the tool's pipeline check compares with `FREEZE.json` (`data/nutrition_local.csv` and `data/fndds/fndds_2019_2020_per100g.csv`: tracked on MAIN's branch since commit `43d19897`, not on `par-tracks`, where PAR's worktree links them); without them the tool stops with exit status 2 and the message "the frozen pipeline differs from the one recorded in FREEZE.json". MAIN's re-run copies the two files from its own tree (sha256 equal to `FREEZE.json`).
3. *What MAIN checked on 2026-12-06, before registering (each in a file of the folder).* (a) `column_check.md`: the 20 columns of `three_volumes.csv` that point 3 names are exactly those the tool reads and are written by `eval.realsession_threevol` (`ROW_FIELDS`, with the A8 columns `e3_ml` and `e4_ml`); the 8 columns of `per_item_all.csv` are keys of the rows that `eval.realsession_driver.scan_log` writes; the 14 columns of the sheet are in `ITEM_COLUMNS` and in the template; A9's `support_items.csv` has the keys `order`, `scan_folder`, `item_id` and the columns `e1s_ml` to `e4s_ml`; the folders are `SESSION_DIR/out/results/` (the score step's `--out`) and `SESSION_DIR/out/a9/` (the run sheet's `table --out`). The joins use the right ids: `item_id` of `three_volumes.csv` and of `support_items.csv` is the sheet's id; `pred_item_id` is the pipeline's item id and is joined to `item_id` of `per_item_all.csv` by stage order, the arm of the scan mode (FROZEN1 guided, SEG free) and scan folder. `rows_used_rule_check.txt`: the rows the tool uses are exactly MAIN's usable rows (scan valid, status ok, identity ok, valid volume) on all 120 combinations of the stored values, every other row is counted under one reason. `sheet_differential.txt`: the tool's reading of the sheet (displacement volume, weighed mass, validity, kcal truth) equals MAIN's validator item by item on the real and template sheets and on 1890 random rows, edges included. `name_robustness.txt`: 59 odd name strings are priced without an exception. (b) `hash_comparison_rehearsal.txt`: PAR's rehearsal command re-run from the clean copy: 10 of 10 output files other than `run.json` are byte-identical to those committed at `31ca4046`; `indep_check_on_rerun_outputs.txt`: PAR's standard-library check on the re-run's files gives 5412 checks and 0 mismatches. (c) `step4_runs_summary.md`: the one command on the `per_item_all.csv` written by MAIN's driver (the file of 2026-12-04, byte-identical to what the current score step writes, `fresh_driver_files_check.txt`) and the `three_volumes.csv` of the A8 rehearsal (the same runs, `pair_consistency_a3out_vs_a8.txt`) runs: 8 of 8 rows used, none dropped, the chain's own mass and kcal found for 8 of 8, and the signed mass errors of the guided scan equal those of point 9; with `--per-item` in place of `--fetch` the 10 outputs of the rehearsal are byte-identical to PAR's (`hash_comparison_per_item_path.txt`). With A9's `support_items.csv` the arms e1s to e4s appear for the towel scan, the only scan of that file with a measured plate floor, when the three-volume file comes from the sheets of the A9 rehearsal (`step4_runs_summary.md`, run B3); the committed A9 rehearsal file belongs to those sheets (the towel scan is plate P02 there and P01 in `data/real_session/sample2`), so combined with the committed A8 file it joins on no row and the tool prints no e1s to e4s line (the counts are in `run.json`, there is no message).
4. *Not tested.* A real session's output. The tool has read only the two development scans (two items on one plate, October build), never the files of a session with 12 plates: every M and K cell of these runs holds one plate and has no interval (the intervals of read-out D ran on two plates); no gate chose plane closing in these files (0 of 8 rows), so the difference between S and the chain's own mass where the gate chose plane closing was not seen on driver output; the reference volumes of the two scans are a weighed mass over a handbook density, so read-out D in these runs is circular and is not read; a measured plate floor exists only as the A9 rehearsal's own file. MAIN did not re-run the tool's 30 tests.
5. *Version 2 (F2).* It is not registered: no freeze commit of F2 is logged in `COORDINATION.md` or named here, so every F2 line of the read-out is printed as "exploratory" (the tool's default) until a dated note with its freeze commit, and with the commit of the tool that reads it, is added to this amendment before the first scan.
"""
pointer = (
    "1. **A10, mass and density read-outs (text by track PAR/kcal, registered by MAIN in `docs/REAL_SESSION_PREREG.md` section 8 before any scan; made after the session; nothing changes for the owner or for the chain).** After MAIN's scoring of a part (the one command, `out/results/`, and A9's `out/a9/` if it was made) has been run, log it in `/home/nate/Thesis/COORDINATION.md` (a heading with the time, `MAIN/realsession`, the part and the session folder).\n"
    "2. PAR/kcal then runs its A10 read-out on branch `par-tracks` (point 7 of A10: `eval.par_kcal_session readout` on `SESSION_DIR/out/results/three_volumes.csv`, `SESSION_DIR/out/results/per_item_all.csv`, `SESSION_DIR/items.csv` and, if A9 was made, `--arm-file` its `support_items.csv`); it reads these files and nothing before them, and MAIN does not run it.\n"
    "3. MAIN's optional re-run for the hash comparison (every output but `run.json` is deterministic): `git archive aa1dc2fef3037a150333ec52c7df287efb10cc93` of `par-tracks` into an empty folder COPY, plus `data/nutrition_local.csv` and `data/fndds/fndds_2019_2020_per100g.csv` copied from MAIN's tree (a bare archive lacks them), then `PYTHONPATH=COPY:COPY/pipeline python -m eval.par_kcal_session readout ... --out OUT` from a scratch folder and `sha256sum` of OUT against PAR's files (done on the rehearsal: `results/realsession/a10_check/hash_comparison_rehearsal.txt`).\n")

# ------------------------------------------------------------------ PREREG
old = prereg.read_text(encoding="utf-8")
assert "### A10" not in old and old.count("\n## 9. Reproduce\n") == 1
idx = old.index("\n## 9. Reproduce\n") + 1
assert old[:idx].endswith("\n\n") and "### A9 rehearsal, " in old[:idx]
block_lines = [bold_first] + plines[1:]
ins = heading + "\n\n" + source + "\n\n" + "\n".join(block_lines) + "\n\n" + note + "\n"
new = old[:idx] + ins + old[idx:]
prereg.write_text(new, encoding="utf-8")

# ------------------------------------------------------------------ RUN sheet
rold = runsheet.read_text(encoding="utf-8")
assert "amendment A10" not in rold and rold.count("\n## 12. The added sensitivity row") == 1
ridx = rold.index("\n## 12. The added sensitivity row") + 1
assert rold[:ridx].endswith("\n\n")
rnew = rold[:ridx] + pointer + "\n" + rold[ridx:]
runsheet.write_text(rnew, encoding="utf-8")

# ------------------------------------------------------------------ verification (re-read from disk)
got = prereg.read_text(encoding="utf-8")
gl = got.split("\n")
say(f"heading written: {heading}")
say(f"PREREG: old text kept byte for byte before and after the inserted block (new == old[:i] + block + old[i:]): {got == old[:idx] + ins + old[idx:] and got.startswith(old[:idx]) and got.endswith(old[idx:])}")
say(f"PREREG: lines before {len(old[:idx].split(chr(10))) - 1}; inserted {len(ins.split(chr(10))) - 1}; after {len(old[idx:].split(chr(10))) - 1}; total {len(gl) - 1}")
i0 = gl.index(bold_first)
i1 = next(i for i, ln in enumerate(gl) if ln.startswith("**MAIN's note on A10**"))
reg = gl[i0:i1 - 1]                                                       # up to the line before the blank line that precedes MAIN's note
say(f"registered block: lines {i0 + 1} to {i1 - 1} of the document, {len(reg)} lines; blank line before the note: {gl[i1 - 1] == ''}")
say(f"registered block == proposal file modulo its first line (bold instead of '### '): {reg == [bold_first] + plines[1:]} ; lines 2..47 identical: {reg[1:] == plines[1:]}; first line is the proposal's first line without '### ' inside ** **: {reg[0] == '**' + plines[0][4:] + '**'}")
say(f"whole proposal text, with line 1 re-converted, equals the block: {(chr(10).join(['### ' + reg[0][2:-2]] + reg[1:]) + chr(10)) == text}")
say(f"'### A10' headings in the document: {sum(1 for ln in gl if ln.startswith('### A10'))}; A10 lies after the A9 rehearsal heading and before '## 9. Reproduce': {gl.index(heading) > max(i for i, ln in enumerate(gl) if ln.startswith('### A9 rehearsal'))  and gl.index(heading) < gl.index('## 9. Reproduce')}")
say(f"every earlier heading of the document unchanged: {[ln for ln in old.split(chr(10)) if ln.startswith('#')] == [ln for ln in gl if ln.startswith('#') and not ln.startswith('### A10')]}")
rgot = runsheet.read_text(encoding="utf-8")
say(f"RUN sheet: old text kept byte for byte: {rgot == rold[:ridx] + pointer + chr(10) + rold[ridx:]}; pointer lines added: {len(pointer.split(chr(10))) - 1} (three numbered lines)")
Path(VOUT).write_text("\n".join(V) + "\n")
