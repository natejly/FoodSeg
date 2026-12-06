"""c2_record.py OUTFILE : check C2 (a bare archive of the tool commit stops with exit status 2 and names the two data files; with the two files linked in the run works).
Reads the record of the bare run (work/c2_bare), git ls-tree of the tool commit, FREEZE.json of the extraction and the sha256 of the two linked files."""
import hashlib, json, os, subprocess, sys

OUT = sys.argv[1]
R = "/home/nate/data/foodseg_main/par_rerun_a10_1"
CP = f"{R}/tool_7ecf718a"
M = "/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes"
L, res = [], []


def say(s=""):
    L.append(s)


def ok(tag, c, what):
    res.append(c)
    say(f"{'PASS' if c else 'FAIL'}  {tag}  {what}")


sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
say("C2: the extraction, the bare run, the two data files")
say(f"extraction: git -C {M} archive 7ecf718a6a2963ec3c8a4d2814bec86fbedfa747 | tar -x -C {CP}  (an empty folder before)")
man = open(f"{R}/logs/manifest_before.sha256").read().splitlines()
say(f"files in the extraction before any run: {len(man)} regular files (sha256 manifest, itself {hashlib.sha256(open(f'{R}/logs/manifest_before.sha256','rb').read()).hexdigest()}); symlinks of the archive itself: 2 (capture-app/CoverageCore/Sources/CoverageCore, results/metafood3d/e2e/runs/robust_v1/raw/A)")
tr = subprocess.run(["git", "-C", M, "ls-tree", "-r", "--name-only", "7ecf718a6a2963ec3c8a4d2814bec86fbedfa747", "--", "data/nutrition_local.csv", "data/fndds"], capture_output=True, text=True).stdout.strip()
tr2 = subprocess.run(["git", "-C", M, "ls-tree", "-r", "--name-only", "par-tracks", "--", "data/nutrition_local.csv", "data/fndds"], capture_output=True, text=True).stdout.strip()
ok("C2a", tr == "" and tr2 == "", f"the two data files are not tracked on par-tracks (git ls-tree of the tool commit and of the branch head: '{tr}' / '{tr2}')")
say()
say("bare run: " + open(f"{R}/work/c2_bare/cmd.txt").read().strip().replace(R, "<scratch>")[:600])
rc = int(open(f"{R}/work/c2_bare/rc.txt").read())
err = open(f"{R}/work/c2_bare/stderr.txt").read()
say(f"exit status {rc}; stderr ({len(err)} characters):")
say("   " + err.strip())
ok("C2b", rc == 2, "the bare archive stops with exit status 2")
ok("C2c", "the frozen pipeline differs from the one recorded in FREEZE.json" in err and '"data/fndds/fndds_2019_2020_per100g.csv": {"expected": "e3678051abcf' in err and '"actual": null, "match": false' in err, "the message says the frozen pipeline differs from FREEZE.json and gives data/fndds/fndds_2019_2020_per100g.csv in full with actual null and match false")
cut = err.strip().endswith("data/nutritio")
say(f"REMARK: the message ends '...{err.strip()[-30:]}': it is cut at 600 characters by the version-1 module (pipeline/eval/par_kcal_heldout.py line 244: json.dumps(out)[:600], a file listed in FREEZE.json, unchanged since the version-1 freeze); "
    f"the second data file, data/nutrition_local.csv, therefore appears only as the prefix 'data/nutritio' with its match flag cut off: {cut}. The same message came at aa1dc2fe (the module is the same).")
say()
fz = json.load(open(f"{CP}/results/par_kcal/frozen/FREEZE.json"))["pipeline"]["data_sha256"]
say("FREEZE.json data_sha256: " + json.dumps({k: v[:12] for k, v in fz.items()}))
for rel, pre in (("data/nutrition_local.csv", "5172b615f8b4"), ("data/fndds/fndds_2019_2020_per100g.csv", "e3678051abcf")):
    p = f"{CP}/{rel}"
    link = os.path.islink(p)
    h = sha(p)
    say(f"linked in: {rel} -> {os.readlink(p)}; sha256 {h}")
    ok(f"C2d-{os.path.basename(rel)}", link and h.startswith(pre) and h == fz[rel], f"{rel} is a link, its sha256 starts with the note's {pre} and equals FREEZE.json's data_sha256")
    m = subprocess.run(["sha256sum", f"{M}/{rel}"], capture_output=True, text=True).stdout.split()[0]
    ok(f"C2e-{os.path.basename(rel)}", m == h, "the same file in MAIN's worktree (tracked there since 43d19897) has the same sha256")
rc3 = int(open(f"{R}/work/c3_rehearsal/rc.txt").read())
ok("C2f", rc3 == 0, "with the two files linked in, the registered rehearsal command runs (exit status 0; C3)")
say()
say(f"C2: {sum(res)} of {len(res)} sub-checks pass; remark on the cut message above")
open(OUT, "w").write("\n".join(L) + "\n")
print(L[-1])
sys.exit(0 if all(res) else 1)
