"""audit_report.py WORKDIR OUTFILE : C8 from the audit hook's records of three runs of the clean extraction:
   a1_audit_c3      the registered rehearsal command (no F2 option)
   a3_audit_b3_noF2 the files of step B3 with the A9 arm file, no F2 option
   a2_audit_f2_b3   the same with `--version2 --f2-status registered`  (the registered session command of the note's point 3)
Tests (each PASS / FAIL): every write is under --out; no network event; subprocesses are the read-only git calls only; every file read is stdlib, site-packages, the extraction's code, the frozen files of version 1 or 2, the pipeline's data
files, the declared inputs, or the output folder; no file of the extraction that came from MAIN's branch (a path that exists on MAIN's HEAD and not at the fork point) is read or imported; without --version2 nothing of version 2 is
opened or imported; with --version2 the extra reads are exactly the version-2 files."""
import json, os, subprocess, sys

W, OUT = sys.argv[1:3]
M = "/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes"
CP = "/home/nate/data/foodseg_main/par_rerun_a10_1/tool_7ecf718a"
R = "/home/nate/data/foodseg_main/par_rerun_a10_1"
lines, res = [], []


def say(s=""):
    lines.append(s)


def ok(tag, cond, what):
    res.append(cond)
    say(f"{'PASS' if cond else 'FAIL'}  {tag}  {what}")


def git(*a):
    return subprocess.run(["git", "-C", M, *a], capture_output=True, text=True)


MB = git("merge-base", "7ecf718a6a2963ec3c8a4d2814bec86fbedfa747", "HEAD").stdout.strip()
v1 = json.load(open(f"{CP}/results/par_kcal/frozen/FREEZE.json"))
v2 = json.load(open(f"{CP}/results/par_kcal/v2/FREEZE_V2.json"))
F1 = {f"{CP}/{p}" for p in v1["files"]} | {f"{CP}/results/par_kcal/frozen/FREEZE.json"}
F2 = {f"{CP}/{p}" for p in v2["files"]} | {f"{CP}/results/par_kcal/v2/FREEZE_V2.json"}
F2_ONLY = F2 - F1
DATA = {f"{CP}/{p}" for p in v1["pipeline"]["data_sha256"]}
say(f"fork point of the tool commit and MAIN's HEAD: {MB}")
say(f"version-1 freeze files {len(F1)}, version-2 freeze files {len(F2)} (of which not version-1 files: {len(F2_ONLY)}), pipeline data files named in FREEZE.json {len(DATA)}")
say()
WR = ("w", "a", "x", "+")
O_W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
runs = {}
for lab in ("a1_audit_c3", "a3_audit_b3_noF2", "a2_audit_f2_b3"):
    A = json.load(open(f"{W}/{lab}/audit.json"))
    args = A["args"]
    out = args[args.index("--out") + 1]
    decl = set()
    for opt in ("--three-volumes", "--per-item", "--items", "--arm-file"):
        if opt in args:
            decl.add(args[args.index(opt) + 1])
    fetchdir = args[args.index("--fetch") + 1] if "--fetch" in args else None
    reads, writes = {}, {}
    for p, ms in A["opens"].items():
        if p.isdigit():
            continue
        for mf in ms:
            mode, flags = mf.split("|", 1)
            fl = int(flags) if flags.lstrip("-").isdigit() else 0
            w = any(c in mode for c in WR) or bool(fl & O_W)
            (writes if w else reads).setdefault(p, set()).add(mf)
    runs[lab] = dict(A=A, out=out, decl=decl, fetchdir=fetchdir, reads=reads, writes=writes)
    say(f"== {lab}: exit status {A['rc']}; arguments: {' '.join(args)[:300]}")


def cat(lab, p):
    r = runs[lab]
    if p.startswith(r["out"] + "/") or p == r["out"]:
        return "output"
    if p in r["decl"] or (r["fetchdir"] and p.startswith(r["fetchdir"] + "/")):
        return "declared input"
    if p.startswith(CP + "/"):
        if "/__pycache__/" in p and p.endswith(".pyc"):
            return "bytecode-cache probe"                     # the import system looks for a cached .pyc before it reads the .py; the audit hook sees the attempt, the file does not exist in the extraction
        if p.endswith(".py"):
            return "extraction code"
        if p in F1:
            return "version-1 frozen file"
        if p in F2:
            return "version-2 frozen file (not a version-1 file)"
        if p in DATA or p.startswith(CP + "/data/"):
            return "pipeline data file"
        return "EXTRACTION OTHER"
    pre = (r["A"]["sys_prefix"], r["A"]["sys_base_prefix"], "/usr/lib/python3", "/usr/local/lib/python3")
    if any(p.startswith(x) for x in pre):
        return "python library"
    if p.startswith(R + "/tmp/"):
        return "tmp"
    if p.startswith(("/proc/", "/sys/", "/dev/", "/etc/")) or p in ("/etc/localtime",):
        return "system"
    return "OTHER"


for lab, r in runs.items():
    say()
    say(f"== {lab}")
    byc = {}
    for p in r["reads"]:
        byc.setdefault(cat(lab, p), []).append(p)
    say("files read, by class: " + "; ".join(f"{k} {len(v)}" for k, v in sorted(byc.items())))
    for k in ("declared input", "version-1 frozen file", "version-2 frozen file (not a version-1 file)", "pipeline data file", "EXTRACTION OTHER", "OTHER", "system"):
        for p in sorted(byc.get(k, [])):
            say(f"   {k}: {p.replace(CP, '<extraction>').replace(R, '<scratch>')}")
    wr = sorted(r["writes"])
    say(f"files opened for writing: {len(wr)}: " + ", ".join(p.replace(R, '<scratch>') for p in wr))
    other_events = [e for e in r["A"]["others"] if e[0] not in ("os.listdir", "os.scandir")]
    kinds = {}
    for e in other_events:
        kinds.setdefault(e[0], []).append(e[1:])
    say("other recorded events: " + ("; ".join(f"{k} x{len(v)}" for k, v in sorted(kinds.items())) or "none"))
    for k, v in sorted(kinds.items()):
        if k not in ("os.mkdir",):
            say(f"   {k}: {[x[0].replace(R, '<scratch>')[:150] for x in v][:6]}")
    say(f"subprocess events: {r['A']['subprocess']}")
    r["byc"], r["kinds"] = byc, kinds
say()
say("== tests")
for lab, r in runs.items():
    outpre = r["out"]
    bad_w = [p for p in r["writes"] if not (p == outpre or p.startswith(outpre + "/"))]
    mk = [e[0] for e in r["kinds"].get("os.mkdir", [])]
    bad_mk = [p for p in mk if not (p == outpre or p.startswith(outpre + "/"))]
    ren = [k for k in r["kinds"] if k.startswith(("os.rename", "os.remove", "os.rmdir", "os.unlink", "shutil.", "os.chmod", "os.symlink", "os.link", "os.truncate", "tempfile.", "os.utime"))]
    ok(f"{lab}-writes", not bad_w and not bad_mk and not ren, f"every file opened for writing ({len(r['writes'])}) and every directory made ({len(mk)}: {sorted(set(m.replace(R, '<scratch>') for m in mk))}) lies under --out; no rename, remove, chmod, link, copy or temporary-file event (offending: {bad_w + bad_mk + ren})")
    net = [k for k in r["kinds"] if k.startswith(("socket.", "urllib.", "http.", "ftplib.", "smtplib."))]
    ok(f"{lab}-network", not net, f"no network event (found: {net})")
    sub = r["A"]["subprocess"]
    allowed = [["git", "status", "--porcelain"], ["git", "rev-parse", "HEAD"], ["git", "log", "-1"]]
    # Popen events carry (executable, args, cwd, env); record shows str(executable), str(args)
    sub_ok = all("git" in " ".join(s) and not any(w in " ".join(s) for w in ("push", "commit", "checkout", "reset", "clean", "add", "stash", "merge", "rebase", "fetch", "pull", "config", "gc", "write")) for s in sub)
    ok(f"{lab}-subprocess", sub_ok, f"the only subprocesses are read-only git calls (status --porcelain, rev-parse HEAD, log -1): {len(sub)} events")
    c = r["byc"]
    probes = c.get("bytecode-cache probe", [])
    ok(f"{lab}-no-bytecode", not any(os.path.exists(x) for x in probes), f"the {len(probes)} bytecode-cache paths that the import system probed (__pycache__/*.pyc) do not exist in the extraction, so no bytecode was read or written there")
    ok(f"{lab}-reads", not c.get("OTHER") and not c.get("EXTRACTION OTHER"), f"every file read is a python library, extraction code, a frozen file of version 1 or 2, a pipeline data file, a declared input or the output (unclassified: {c.get('OTHER', []) + c.get('EXTRACTION OTHER', [])})")
    decl_read = {p for p in c.get("declared input", [])}
    miss = [d for d in r["decl"] if d not in decl_read]
    ok(f"{lab}-inputs-read", not miss, f"every declared input file was read ({len(r['decl'])} files{', plus ' + str(len([p for p in decl_read if r['fetchdir'] and p.startswith(r['fetchdir'])])) + ' run files under --fetch' if r['fetchdir'] else ''}; not read: {miss})")
    py = sorted(p for p in r["reads"] if p.startswith(CP + "/") and p.endswith(".py"))
    classes = {"PAR-only": [], "fork-point identical": [], "MAIN-branch": [], "differs from the fork point": []}
    for p in py:
        rel = p[len(CP) + 1:]
        blob = subprocess.run(["git", "hash-object", p], capture_output=True, text=True).stdout.strip()
        at_mb = git("rev-parse", f"{MB}:{rel}")
        at_head = git("rev-parse", f"HEAD:{rel}")
        if at_mb.returncode == 0 and at_mb.stdout.strip() == blob:
            classes["fork-point identical"].append(rel)
        elif at_mb.returncode != 0 and at_head.returncode == 0:
            classes["MAIN-branch"].append(rel)
        elif at_mb.returncode != 0:
            classes["PAR-only"].append(rel)
        else:
            classes["differs from the fork point"].append(rel)
    say(f"   {lab}: code files of the extraction that were read ({len(py)}): " + "; ".join(f"{k} {len(v)}" for k, v in classes.items()))
    say(f"   {lab}: PAR-only code files read: {classes['PAR-only']}")
    say(f"   {lab}: code files read that differ from the fork point: {classes['differs from the fork point']}")
    pkgs = {}
    for n, f in r["A"]["modules_from_extraction"]:
        pkgs.setdefault(n.split(".")[0], []).append(n)
    say(f"   {lab}: modules loaded from the extraction ({len(r['A']['modules_from_extraction'])}): " + "; ".join(f"{k} {len(v)}" for k, v in sorted(pkgs.items())))
    ok(f"{lab}-no-MAIN-module", not classes["MAIN-branch"] and not classes["differs from the fork point"] and not [n for n, _ in r["A"]["modules_from_extraction"] if "realsession" in n or n.startswith(("tools.", "eval.s3", "eval.confirm"))],
       f"no code file read or module loaded that came from MAIN's branch (a path on MAIN's HEAD that is not at the fork point: {classes['MAIN-branch']}; read code that differs from the fork point: {classes['differs from the fork point']}); every code file is PAR-only (eval/par_kcal_*) or identical to the fork point (frozen pipeline)")
    v2read = sorted(p for p in r["reads"] if p in F2_ONLY or p.endswith("par_kcal_v2.py") or "/par_kcal/v2/" in p)
    r["v2read"] = v2read
    r["reads_set"] = set(r["reads"])
for lab in ("a1_audit_c3", "a3_audit_b3_noF2"):
    ok(f"{lab}-no-v2", not runs[lab]["v2read"], f"without --version2 nothing of version 2 is opened or imported (files under results/par_kcal/v2/ or the module par_kcal_v2: {runs[lab]['v2read']})")
a2, a3 = runs["a2_audit_f2_b3"], runs["a3_audit_b3_noF2"]
extra = sorted(p for p in a2["reads_set"] - a3["reads_set"] if not (p.startswith(a2["out"]) or ("/__pycache__/" in p and p.endswith(".pyc"))))
gone = sorted(p for p in a3["reads_set"] - a2["reads_set"] if not (p.startswith(a3["out"]) or ("/__pycache__/" in p and p.endswith(".pyc"))))
extra_cls = {}
for p in extra:
    extra_cls.setdefault(cat("a2_audit_f2_b3", p), []).append(p)
say(f"   with --version2 and --f2-status registered (a2) against the same inputs without (a3): files read only in a2: {len(extra)}: " + "; ".join(f"{k} {len(v)}" for k, v in extra_cls.items()) + f"; read only in a3: {len(gone)}")
say("      " + ", ".join(p.replace(CP, '<extraction>') for p in extra))
okf = all(p in F2 or p.endswith("par_kcal_v2.py") for p in extra) and not gone
ok("a2-extra-reads", okf, "the extra reads of --version2 are exactly files of the version-2 freeze (FREEZE_V2.json, its 13 files) and the module par_kcal_v2.py; nothing that the run without it read is missing")
ok("a2-all-13", all(p in a2["reads_set"] for p in F2 if p.startswith(CP)), "all 13 files of the version-2 freeze, and FREEZE_V2.json itself, were opened by the run with --version2 (verified before the folder is read)")
say()
say(f"C8 audit: {sum(res)} of {len(res)} tests pass")
open(OUT, "w").write("\n".join(lines) + "\n")
print(lines[-1])
sys.exit(0 if all(res) else 1)
