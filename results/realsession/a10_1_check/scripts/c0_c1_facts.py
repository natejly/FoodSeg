"""MAIN/realsession A10.1 check, C0 and C1: the note's hash and length; the three commits, their file hashes, counts and times on branch par-tracks;
the two COORDINATION entries; no scan of the session.  Reads only: the note, git objects of MAIN's repository (git show / git log / git cat-file, never a checkout),
COORDINATION.md, and the existence of the session folders.  Writes one text file (argv[1]).  Run with: python -I c0_c1_facts.py OUTFILE
"""
import hashlib, json, os, subprocess, sys, time

M = "/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes"
NOTE = "/home/nate/data/foodseg_par/coord/kcal_session_note_A10_1.md"
COORD = "/home/nate/Thesis/COORDINATION.md"
FREEZE_C = "c0c9754d0bbbba63eee680f52e3b3df6e7d42d12"
TOOL_C = "7ecf718a6a2963ec3c8a4d2814bec86fbedfa747"
REH_C = "17fcdfc35f98a2fdd0fb81c346a4a65da260ab99"
OLD_C = "aa1dc2fef3037a150333ec52c7df287efb10cc93"
REG_C = "31ca4046c1b558260f09d13fb9161bc67f163898"
TOOL_F = "pipeline/eval/par_kcal_session.py"
OUT = sys.argv[1]
lines, results = [], []


def say(s=""):
    lines.append(s)


def git(*a, check=True, text=True):
    r = subprocess.run(["git", "-C", M, *a], capture_output=True, text=text)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(a)} failed: {r.stderr}")
    return r


def blob(c, p):
    return git("show", f"{c}:{p}", text=False).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verdict(tag, ok, what):
    results.append((tag, ok))
    say(f"{'PASS' if ok else 'FAIL'}  {tag}  {what}")


say("MAIN/realsession A10.1 check: C0 and C1 (facts read with git show / git log / git cat-file from MAIN's object store; nothing of branch par-tracks was checked out or changed)")
say(f"run at {time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
say()
# ---------------------------------------------------------------- C0
say("== C0 the note")
nb = open(NOTE, "rb").read()
nsha = sha(nb)
say(f"file {NOTE}")
say(f"sha256 {nsha}")
NL = b"\n"
say(f"bytes {len(nb)}; newline characters {nb.count(NL)}; ends with a newline: {nb.endswith(NL)}; lines as an editor counts them {len(nb.decode().splitlines())}")
say(f"modification time {time.strftime('%Y-%m-%d %H:%M:%S %Z', time.localtime(os.stat(NOTE).st_mtime))}")
verdict("C0a", nsha == "a7d6271c6986dc021bf08dd9fcd26b5c453c34cdb824a6aa42eabcad2c09e812", "note sha256 equals the expected a7d6271c...e812")
verdict("C0b", len(nb.decode().splitlines()) == 25, "note has 25 lines")
say()
# ---------------------------------------------------------------- C1 commits
say("== C1 the three commits (and the two they are measured against)")
fmt = "%H|%an|%cI|%s"
times = {}
for tag, c in (("freeze", FREEZE_C), ("tool", TOOL_C), ("rehearsal", REH_C), ("A10 tool (old)", OLD_C), ("A10 rehearsal (old)", REG_C),
               ("82f2db88", "82f2db88"), ("6cc97555", "6cc97555")):
    typ = git("cat-file", "-t", c).stdout.strip()
    h, an, ci, subj = git("show", "-s", f"--format={fmt}", c).stdout.strip().split("|", 3)
    anc = git("merge-base", "--is-ancestor", c, "par-tracks", check=False).returncode == 0
    ct = subprocess.run(["git", "-C", M, "show", "-s", "--format=%cd", "--date=format-local:%Y-%m-%d %H:%M:%S %Z", c], capture_output=True, text=True,
                        env=dict(os.environ, TZ="America/Chicago")).stdout.strip()
    times[tag] = ct
    say(f"{tag:22s} {h}  type {typ}  on branch par-tracks: {anc}  commit time {ct} (iso {ci})")
    say(f"{'':22s} {subj[:230]}")
    if tag in ("freeze", "tool", "rehearsal"):
        verdict(f"C1-{tag}-exists", typ == "commit" and anc and h == c, f"{tag} commit exists on par-tracks with the stated full hash")
verdict("C1-time-freeze", times["freeze"].startswith("2026-12-06 13:22:54"), f"freeze commit time {times['freeze']} (note: 2026-12-06 13:22:54 CST)")
verdict("C1-time-tool", times["tool"].startswith("2026-12-06 15:15:18"), f"tool commit time {times['tool']} (note: 2026-12-06 15:15:18 CST)")
say(f"rehearsal commit time {times['rehearsal']} (the note gives no time for it)")
say()
# ---------------------------------------------------------------- freeze file
say("== C1 the freeze commit: results/par_kcal/v2/FREEZE_V2.json")
fz = blob(FREEZE_C, "results/par_kcal/v2/FREEZE_V2.json")
say(f"sha256 at the freeze commit {sha(fz)}")
verdict("C1-freeze-sha", sha(fz) == "5693d4272dee67fa3f21128173d27bb1091d20822b3ae42a3139388cfdc590df", "FREEZE_V2.json sha256 equals the stated 5693d427...90df")
rec = json.loads(fz)
files = rec["files"]
verdict("C1-freeze-13", len(files) == 13, f"FREEZE_V2.json lists {len(files)} files (note: 13)")
bad = []
for p, h in sorted(files.items()):
    at_freeze, at_tool = sha(blob(FREEZE_C, p)), sha(blob(TOOL_C, p))
    same = at_freeze == h == at_tool
    say(f"  {'ok ' if same else 'BAD'} {h[:16]} {p}  (git blob at the freeze commit {at_freeze[:16]}, at the tool commit {at_tool[:16]})")
    if not same:
        bad.append(p)
verdict("C1-freeze-files", not bad, "each of the 13 files: recorded sha256 = blob at the freeze commit = blob at the tool commit (so the clean archive of the tool commit holds the frozen files)")
tb = blob(FREEZE_C, "results/par_kcal/v2/table.json")
verdict("C1-table-sha", sha(tb) == "352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2", f"table.json sha256 {sha(tb)[:16]}... equals the stated 352a3d34...")
names = git("diff-tree", "--no-commit-id", "--name-status", "-r", FREEZE_C).stdout.strip().splitlines()
TAB = "\t"
say(f"files of the freeze commit itself ({len(names)}): " + "; ".join(n.replace(TAB, ' ') for n in names[:20]))
dq = git("diff", "--quiet", FREEZE_C, TOOL_C, "--", *sorted(files), check=False).returncode
verdict("C1-freeze-unchanged", dq == 0, "git diff --quiet freeze-commit..tool-commit over the 13 files: no difference")
# the table
t2, t1 = json.loads(tb), json.loads(blob(FREEZE_C, "results/par_kcal/frozen/table.json"))
r2, r1 = t2["rows"], t1["rows"]
new = sorted(set(r2) - set(r1))
note_new = sorted("asparagus, avocado, bagel, baked potato, bell pepper, cabbage, cauliflower, chicken breast, chicken thighs, chicken wings, corn stick, cucumber, edamame, egg, green bean, peach, pork chop, shrimp, tomato".split(", "))
mx = max(abs(r2[k]["d_shrunk"] / r1[k]["d_shrunk"] - 1) for k in r1 if k in r2)
say(f"F2 table rows {len(r2)}, F1 table rows {len(r1)}; rows only in F2: {len(new)}; F1 rows missing in F2: {sorted(set(r1) - set(r2))}")
say(f"largest relative change of d_shrunk over the {len([k for k in r1 if k in r2])} shared rows: {100 * mx:.3f} %")
say("rows only in F2: " + ", ".join(new))
verdict("C1-table-55", len(r2) == 55 and len(r1) == 36 and len(new) == 19 and set(r1) <= set(r2), "F2 table has 55 rows = the 36 of F1 + 19 new")
PLURAL = {"chicken thigh": "chicken thighs", "chicken wing": "chicken wings"}      # the table keys are the normalised (singular) strings; the note writes the plain plural
new_as_written = sorted(PLURAL.get(k, k) for k in new)
say(f"the two keys that the note writes in the plural: {sorted(PLURAL)}; all other 17 keys are written identically")
verdict("C1-table-names", new_as_written == note_new, "the 19 new rows are exactly the 19 foods of the note's point 1 (the table keys 'chicken thigh' and 'chicken wing' are the normalised singular of the note's 'chicken thighs' and 'chicken wings')")
verdict("C1-table-1.3pct", round(100 * mx, 1) <= 1.3, f"the 36 shared rows move by at most 1.3 % of d_shrunk (largest {100 * mx:.3f} %, which is 1.3 % to the one decimal of the note's 'at most 1.3 %')")
say()
# ---------------------------------------------------------------- tool
say("== C1 the tool commit: pipeline/eval/par_kcal_session.py")
tb_ = blob(TOOL_C, TOOL_F)
say(f"sha256 at the tool commit {sha(tb_)}  ({len(tb_.splitlines())} lines)")
say(f"sha256 at the old tool commit {sha(blob(OLD_C, TOOL_F))}  ({len(blob(OLD_C, TOOL_F).splitlines())} lines)")
verdict("C1-tool-sha", sha(tb_) == "f4fa4c5a5eceb12174e911254694adc4efcb4a6a027563c6193b4eaa1270b794", "tool file sha256 equals the stated f4fa4c5a...b794")
chg = git("log", "--format=%h %H %cd", "--date=format-local:%Y-%m-%d %H:%M:%S", f"{OLD_C}..{TOOL_C}", "--", TOOL_F).stdout.strip().splitlines()
for c in chg:
    say(f"  commit that changed the file between the old and the new tool commit: {c}")
verdict("C1-tool-3commits", sorted(c.split()[0] for c in chg) == sorted(["82f2db88", "6cc97555", "7ecf718a"]), "exactly three commits changed the file (82f2db88, 6cc97555, 7ecf718a)")
verdict("C1-old-ancestor", git("merge-base", "--is-ancestor", OLD_C, TOOL_C, check=False).returncode == 0, "the old tool commit aa1dc2fe is an ancestor of the new one")
last = git("log", "-1", "--format=%H", "par-tracks", "--", TOOL_F).stdout.strip()
say(f"last commit of branch par-tracks (HEAD {git('rev-parse', 'par-tracks').stdout.strip()[:8]}) that touched the tool file: {last}")
verdict("C1-tool-last", last == TOOL_C, "the tool commit is the last commit of the branch that changed the tool file")
tests_old = blob(OLD_C, "pipeline/tests/test_par_kcal_session.py").decode().count("\ndef test_") + 0
tests_new = blob(TOOL_C, "pipeline/tests/test_par_kcal_session.py").decode().count("\ndef test_")
numstat = git("diff", "--numstat", OLD_C, TOOL_C, "--", "pipeline/tests/test_par_kcal_session.py").stdout.strip()
say(f"test functions in pipeline/tests/test_par_kcal_session.py: old {tests_old}, new {tests_new}; numstat (added, removed, file): {numstat}")
verdict("C1-tests-30+7", tests_old == 30 and tests_new == 37 and numstat.split()[1] == "0", "the test file has 30 test functions at aa1dc2fe and 37 at 7ecf718a, no line removed (30 unchanged + 7 new)")
say()
# ---------------------------------------------------------------- rehearsal commit
say("== C1 the rehearsal commit")
ch = git("diff-tree", "--no-commit-id", "--name-status", "-r", REH_C).stdout.strip().splitlines()
tops = sorted({"/".join(x.split("\t")[1].split("/")[:4]) for x in ch})
say(f"files changed by the rehearsal commit: {len(ch)}; by folder or file: {tops}")
need = ["results/par_kcal/k8/rehearsal_v2", "results/par_kcal/k8/rehearsal_a9", "results/par_kcal/k8/rehearsal_a9_v2", "results/par_kcal/k8/gates_b.json"]
verdict("C1-rehearsal-adds", all(any(x.split("\t")[1].startswith(n) and x.startswith("A") for x in ch) for n in need), "the rehearsal commit ADDS results/par_kcal/k8/{rehearsal_v2, rehearsal_a9, rehearsal_a9_v2, gates_b.json}")
t_old = git("rev-parse", f"{REG_C}:results/par_kcal/k8/rehearsal").stdout.strip()
t_new = git("rev-parse", f"{REH_C}:results/par_kcal/k8/rehearsal").stdout.strip()
t_par = git("rev-parse", f"{REH_C}^:results/par_kcal/k8/rehearsal").stdout.strip()
say(f"git tree hash of results/par_kcal/k8/rehearsal/: at 31ca4046 {t_old}; at the parent of the rehearsal commit {t_par}; at the rehearsal commit {t_new}")
verdict("C1-rehearsal-untouched", t_old == t_new == t_par and not any(x.split("\t")[1].startswith("results/par_kcal/k8/rehearsal/") for x in ch), "rehearsal/ is untouched (same git tree at 31ca4046 and at 17fcdfc3, no file of it in the commit)")
dq2 = git("diff", "--quiet", TOOL_C, REH_C, "--", TOOL_F, "pipeline/eval/par_kcal_v2.py", "results/par_kcal/v2", "results/par_kcal/frozen", check=False).returncode
verdict("C1-rehearsal-tool-same", dq2 == 0 and git("merge-base", "--is-ancestor", TOOL_C, REH_C, check=False).returncode == 0, "the rehearsal commit descends from the tool commit and changes neither the tool, par_kcal_v2.py, nor results/par_kcal/{v2,frozen}")
say()
# ---------------------------------------------------------------- COORDINATION
say("== C1 the COORDINATION.md entries (append-only log outside git)")
cl = open(COORD, encoding="utf-8", errors="replace").read().splitlines()
heads = [(i + 1, l) for i, l in enumerate(cl) if l.startswith("## ")]


def entry(h):
    return [(n, l) for n, l in heads if h in l]


e1, e2 = entry(FREEZE_C), entry(TOOL_C)
for tag, e in (("freeze", e1), ("tool", e2)):
    for n, l in e:
        say(f"line {n}: {l[:260]}")
sent = [(n, l) for n, l in heads if "kcal_session_note_A10_1.md" in l]
for n, l in sent:
    say(f"line {n}: {l[:300]}")
verdict("C1-coord-freeze", len(e1) == 1 and "PAR/kcal" in e1[0][1] and e1[0][1].startswith("## 2026-12-06 13:25 CST"), "one heading of PAR/kcal at 13:25 CST names the full freeze commit hash")
verdict("C1-coord-tool", len(e2) == 1 and "PAR/kcal" in e2[0][1] and e2[0][1].startswith("## 2026-12-06 15:33 CST"), "one heading of PAR/kcal at 15:33 CST names the full tool commit hash")
sent_ok = bool(sent) and sent[0][1].startswith("## 2026-12-06 15:37 CST") and "a7d6271c6986dc021bf08dd9fcd26b5c453c34cdb824a6aa42eabcad2c09e812" in sent[0][1]
verdict("C1-coord-sent", sent_ok, "a heading of PAR/kcal at 15:37 CST announces the note with its sha256")
body2 = "\n".join(cl[e2[0][0] - 1: e2[0][0] + 8])
verdict("C1-coord-tool-body", "f4fa4c5a5eceb12174e911254694adc4efcb4a6a027563c6193b4eaa1270b794" in body2 and "aa1dc2fef3037a150333ec52c7df287efb10cc93" in body2, "the 15:33 entry also gives the tool file sha256 and names the replaced tool aa1dc2fe")
mt = os.stat(NOTE).st_mtime
t_e1 = time.mktime(time.strptime("2026-12-06 13:25", "%Y-%m-%d %H:%M"))
t_e2 = time.mktime(time.strptime("2026-12-06 15:33", "%Y-%m-%d %H:%M"))
t_write = time.mktime(time.strptime("2026-12-06 15:35", "%Y-%m-%d %H:%M"))
verdict("C1-order", t_e1 < t_e2 < t_write <= mt and e1[0][0] < e2[0][0] < sent[0][0], "entry times 13:25 < 15:33 < the note's stated writing time 15:35 <= the note file's modification time; and the entries stand in that order in the log")
say()
# ---------------------------------------------------------------- no scan
say("== C1 no scan of the session exists")
S1 = "/home/nate/Thesis/data/real_session/session1"
SC = "/home/nate/Thesis/data/scans"
say("docs/REAL_SESSION_DAY.md line 3 defines S1 = /home/nate/Thesis/data/real_session/session1 (step 6 creates it with mkdir -p; the scans are pulled from the phone into /home/nate/Thesis/data/scans, linked as $S1/scans);")
say("docs/REAL_SESSION_RUN.md section 11 names the remote folder .../realready/sessions/session1, which run_session.sh creates only from $S1 (not looked at: no ssh)")
say(f"exists {S1}: {os.path.exists(S1)}")
say(f"exists {SC}: {os.path.exists(SC)}")
r = subprocess.run(["find", "/home/nate/Thesis/data", "/home/nate/Thesis/lidarsim_data", "/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/data", "-maxdepth", "3", "(", "-name", "*_scan", "-o", "-name", "session*", "-o", "-name", "scans.csv", ")",
                    "-newermt", "2026-12-05 00:00:00"], capture_output=True, text=True)
found = [x for x in r.stdout.splitlines() if x]
say(f"scan folders / session folders / scans.csv under data/ and lidarsim_data/ modified since 2026-12-05 00:00: {found if found else 'none'}")
r2_ = subprocess.run(["find", "/home/nate/Thesis/data", "/home/nate/Thesis/lidarsim_data", "-maxdepth", "2", "-name", "*_scan"], capture_output=True, text=True)
scans_all = sorted(x for x in r2_.stdout.splitlines() if x)
say(f"all folders named *_scan within two levels of data/ and lidarsim_data/ ({len(scans_all)}): {[os.path.basename(x) for x in scans_all]}")
say("the two development scans are 20261017_212836_scan and 20261017_213105_scan (the October iPad build, docs/REAL_CHECK.md); anything else would be new")
verdict("C1-no-scan", (not os.path.exists(S1)) and (not os.path.exists(SC)) and not found and all(os.path.basename(x) in ("20261017_212836_scan", "20261017_213105_scan") for x in scans_all), "S1 and the scans root do not exist; no scan folder other than the two October development scans exists")
say()
say("== summary")
for t, ok in results:
    say(f"{'PASS' if ok else 'FAIL'} {t}")
say(f"C0/C1 sub-checks: {sum(1 for _, o in results if o)} pass, {sum(1 for _, o in results if not o)} fail")
open(OUT, "w").write("\n".join(lines) + "\n")
print("\n".join(lines[-3:]))
sys.exit(0 if all(o for _, o in results) else 1)
