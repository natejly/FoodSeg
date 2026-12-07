#!/usr/bin/env python3
"""Deliberate-defect run for the push tool: each MUTANT is a hand-made defect of the new logic (redaction, owner check, pinned allow list,
verification, reserved domains, fail-closed owner list, map file name and its no-overwrite refusal). The mutated copy of the tool is put under PC_TOOLS_SRC and the toy-repository
suite (test_push_clean.py) runs against it with -f (stop at the first failure). A mutant is KILLED when the suite fails.

    python3 scripts/tools/tests/run_mutants.py [--jobs N] [--only NAME_PART] [--list]

Exit 0 when the unmutated control run passes and every valid mutant is killed. Prints one line per mutant and the counts.
The mutants are exact text replacements; a replacement that does not match exactly once makes the mutant INVALID (counted separately).
"""
import argparse
import ast
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
LIB, SH = "push_clean_lib.py", "push_clean.sh"
# fast classes first: most mutants die in the first seconds
CLASSES = ["OwnerAddressScan", "OwnerList", "ReservedDomains", "PinnedAllowList", "VerifyRedaction", "EndToEnd", "TrackedFiles"]

M = []


def mutant(name, what, *edits):
    M.append((name, what, edits))


mutant("redaction-skipped", "the redaction returns the blob unchanged",
       (LIB, "    return rx.sub(REDACTED, data)", "    return data"))
mutant("only-first-occurrence-redacted", "the redaction replaces one occurrence per blob",
       (LIB, "    return rx.sub(REDACTED, data)", "    return rx.sub(REDACTED, data, count=1)"))
mutant("redaction-literal-lower-case", "the replacement literal is 'redacted'",
       (LIB, 'REDACTED = b"REDACTED"', 'REDACTED = b"redacted"'))
mutant("case-sensitive-owner-match", "the owner regex lost re.I",
       (LIB, "key=lambda x: (-len(x), x))), re.I)", "key=lambda x: (-len(x), x))))"))
mutant("fail-open-on-empty-owner-list", "an empty owner list continues with a dummy owner instead of refusing",
       (LIB, "    if not out:\n        raise Refused(", '    if not out:\n        return [b"nobody@invalid.invalid"]\n        raise Refused('))
mutant("refusal-exit-code-zero", "the scan returns 0 when it refuses",
       (LIB, '        print("scan: REFUSED: %s" % e, file=sys.stderr)\n        return EXIT_REFUSED', '        print("scan: REFUSED: %s" % e, file=sys.stderr)\n        return 0'))
mutant("unreadable-list-is-empty", "a missing or unreadable tracked list counts as an empty list",
       (LIB, '        raise Refused("cannot read the %s %s (%s)" % (what, path, type(e).__name__))', "        return []"))
mutant("allow-by-path-only", "an allow entry matches on kind and path, the token hash is ignored",
       (LIB, "        return (kind, hashlib.sha256(token).hexdigest(), path) in self.rows",
        "        return any(k == kind and p == path for (k, _h, p) in self.rows)"))
mutant("allow-by-token-only", "an allow entry matches on kind and token hash, the path is ignored",
       (LIB, "        return (kind, hashlib.sha256(token).hexdigest(), path) in self.rows",
        "        return any(k == kind and h == hashlib.sha256(token).hexdigest() for (k, h, _p) in self.rows)"))
mutant("allow-any-path-instead-of-all", "a blob at several paths is allowed when ONE path has an entry",
       (LIB, "        return bool(where) and all(allow.allowed(kind, token, p) for p in where)",
        "        return bool(where) and any(allow.allowed(kind, token, p) for p in where)"))
mutant("email-pin-case-sensitive", "the e-mail token is not lower-cased before it is hashed",
       (LIB, '        if kind == "email":\n            token = token.lower()', '        if False:\n            token = token.lower()'),
       (LIB, 'elif pinned("email", low, real_paths):', 'elif pinned("email", em, real_paths):'))
mutant("reserved-domain-suffix-without-dot", "example.com matches notexample.com",
       (LIB, '    return (any(d == r or d.endswith("." + r) for r in RESERVED_DOMAINS)', '    return (any(d == r or d.endswith(r) for r in RESERVED_DOMAINS)'))
mutant("reserved-tld-suffix-without-dot", ".test matches attest",
       (LIB, '            or any(d == t or d.endswith("." + t) for t in RESERVED_TLDS))', '            or any(d == t or d.endswith(t) for t in RESERVED_TLDS))'))
mutant("listed-by-path-only", "the scan exempts any blob at a listed path",
       (LIB, "        unlisted = [p for p in where if (sha, p) not in redact]",
        "        unlisted = [p for p in where if p not in set(q for _, q in redact)]"))
mutant("listed-by-blob-id-only", "the scan exempts a listed blob id at any path",
       (LIB, "        unlisted = [p for p in where if (sha, p) not in redact]",
        "        unlisted = [p for p in where if sha not in set(b for b, _ in redact)]"))
mutant("scan-owner-check-skips-binary-blobs", "the scan's owner check ignores blobs with NUL bytes",
       (LIB, "        if has_owner(data, owner_rx):", '        if has_owner(data, owner_rx) and b"\\0" not in data[:8000]:'))
mutant("scan-commit-objects-not-checked", "the scan does not look for the owner in author, committer, message",
       (LIB, "        for part in owner_parts_of_commit(raw, owner_rx):", "        for part in []:"))
mutant("scan-path-names-not-checked", "the scan does not look for the owner in path names",
       (LIB, "        if has_owner(name, owner_rx):", "        if False:"))
mutant("output-not-scrubbed", "an owner address in a path name is printed",
       (LIB, '        return rx.sub(b"[owner address]", s.encode("utf-8", "replace")).decode("utf-8", "replace")', "        return s"))
mutant("index-filter-does-nothing", "the filter-branch index filter swaps no blob",
       (LIB, "    if upd:", "    if False:"))
mutant("final-scan-skipped", "verify does not scan the rewritten range",
       (LIB, "    found, nblobs, ncommits, nnames = owner_scan_range(gd, base, a.new_tip, rx)", "    found, nblobs, ncommits, nnames = [], 0, 0, 0"))
mutant("final-scan-skips-binary-blobs", "the final scan ignores blobs with NUL bytes",
       (LIB, "        if has_owner(data, rx):\n            found.append(", '        if has_owner(data, rx) and b"\\0" not in data[:8000]:\n            found.append('))
mutant("final-scan-skips-commit-objects", "the final scan ignores author, committer, message",
       (LIB, "        for part in owner_parts_of_commit(raw, rx):", "        for part in []:"))
mutant("final-scan-skips-path-names", "the final scan ignores path names",
       (LIB, "        if has_owner(name, rx):", "        if False:"))
mutant("tree-comparison-skipped", "verify does not diff the local and the public tree",
       (LIB, "        if otree != ntree:", "        if False:"))
mutant("public-blob-content-not-compared", "verify accepts any public blob at a listed path",
       (LIB, 'if st == "M" and om == nm and (oid, p) in self.redact and self.blob(nid) == self.expected(oid):',
        'if st == "M" and om == nm and (oid, p) in self.redact:'))
mutant("unredacted-listed-entry-not-checked", "verify does not require the listed blob to be redacted in the public tree",
       (LIB, "        for p in self.paths:\n            oid = self.bc.sha(", "        for p in []:\n            oid = self.bc.sha("))
mutant("earlier-maps-not-read", "verify ignores the earlier maps",
       (LIB, "        for pm in a.prev_map or []:", "        for pm in []:"))
mutant("earlier-map-missing-pairs-tolerated", "an earlier pair that is not in the range passes",
       (LIB, "            if missing:\n                fails.append(", "            if False:\n                fails.append("))
mutant("earlier-map-changed-pairs-tolerated", "an earlier pair with another public id passes",
       (LIB, "            if bad:\n                fails.append(", "            if False:\n                fails.append("))
mutant("shell-no-earlier-maps-for-verify", "push_clean.sh does not hand the earlier maps to verify",
       (SH, '--redact-list "$REDACT_LIST" ${PREV[@]+"${PREV[@]}"} \\', '--redact-list "$REDACT_LIST" \\'))
mutant("shell-no-index-filter", "push_clean.sh runs filter-branch without the redacting index filter",
       (SH, "git filter-branch -f --index-filter \"python3 -I '$LIB' indexfilter --map '$CLONE/redact_map.tsv'\" \\", "git filter-branch -f \\"))
mutant("shell-ignores-the-refusal-code", "push_clean.sh does not tell a refusal (exit 4) from blockers",
       (SH, '[ "$rc" != 4 ] || die "the scan refused to run (no owner e-mail address configured, or a tracked list is unusable: see the message above); nothing was pushed"\n', ''))
# the map file: UTC date + first 8 digits of the public tip in its name, and a map is never overwritten
MAP_DIE = 'if map_clash; then die "map $MAP already exists with different content'
MAP_NAME = 'MAPNAME="commit_map_${DAY}_${NEWTIP:0:8}.tsv"'
MAP_POST = 'if map_clash; then die "map $MAP appeared with other content'
mutant("map-name-local-date", "the map name carries the machine's local date instead of the UTC date",
       (SH, 'DAY="$(date -u +%Y%m%d)"', 'DAY="$(date +%Y%m%d)"'))
mutant("map-name-local-tip", "the map name carries the first 8 digits of the LOCAL tip instead of the public tip",
       (SH, MAP_NAME, 'MAPNAME="commit_map_${DAY}_${TIP:0:8}.tsv"'))
mutant("map-name-date-only", "the map name is the old commit_map_<date>.tsv: a second publication of the day meets the first map",
       (SH, MAP_NAME, 'MAPNAME="commit_map_${DAY}.tsv"'))
mutant("map-refusal-removed", "an existing map of that name with other content does not refuse the run before the push",
       (SH, MAP_DIE, 'if false; then die "map $MAP already exists with different content'))
mutant("map-refusal-not-in-dry-run", "the refusal is checked on the real run only, not in a --dry-run",
       (SH, MAP_DIE, 'if [ "$DRY" = 0 ] && map_clash; then die "map $MAP already exists with different content'))
mutant("map-dangling-link-not-seen", "a dangling symbolic link of the map's name does not count as an existing file",
       (SH, ' || [ -L "$MAP" ]', ''))
mutant("map-identical-content-refused", "the same tip run again is refused although its map holds exactly the same content",
       (SH, '&& ! cmp -s "$MAPTMP" "$MAP"; }', '; }'))
mutant("map-post-push-check-removed", "a map that appears during the push is not noticed (no second check before the write)",
       (SH, MAP_POST, 'if false; then die "map $MAP appeared with other content'))
mutant("map-identical-content-rewritten", "an existing identical map is written again instead of being left untouched",
       (SH, 'if [ -e "$MAP" ]; then echo "push_clean: map $MAP already holds exactly this content (left untouched)"; else cp "$MAPTMP" "$MAP"; fi',
        'cp "$MAPTMP" "$MAP"'))
mutant("map-readme-names-the-old-pattern", "the README written next to the maps names the old file name pattern",
       (SH, 'commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv: local commit id', 'commit_map_<YYYYMMDD>.tsv: local commit id'))


def run_suite(tools_dir, work):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PUSH_CLEAN_"))}
    env["PC_TOOLS_SRC"] = tools_dir
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [sys.executable, "-m", "unittest", "-f"] + ["test_push_clean.%s" % c for c in CLASSES]
    r = subprocess.run(cmd, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = r.stdout.decode("utf-8", "replace")
    first = re.search(r"^(?:FAIL|ERROR): (\S+) \(([\w.]+)\)", out, re.M)
    return r.returncode, ("%s.%s" % (first.group(2).split(".")[-1], first.group(1)) if first else ""), out


def prepare(name, edits, root):
    d = os.path.join(root, name)
    os.makedirs(d)
    for f in (LIB, SH, "push_clean_redact.tsv", "push_clean_allow.tsv"):
        shutil.copy2(os.path.join(TOOLS, f), d)
    for fname, old, new in edits:
        p = os.path.join(d, fname)
        s = open(p).read()
        if s.count(old) != 1:
            return d, "snippet found %d times in %s: %r" % (s.count(old), fname, old[:50])
        open(p, "w").write(s.replace(old, new))
    try:
        ast.parse(open(os.path.join(d, LIB)).read())
    except SyntaxError as e:
        return d, "mutated library does not parse: %s" % e
    if subprocess.run(["bash", "-n", os.path.join(d, SH)]).returncode:
        return d, "mutated script does not parse"
    return d, None


def one(item, root):
    name, what, edits = item
    d, problem = prepare(name, edits, root)
    if problem:
        return name, what, "INVALID", problem
    rc, first, _ = run_suite(d, d)
    return name, what, ("KILLED" if rc else "SURVIVED"), first


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    items = [m for m in M if a.only in m[0]]
    if a.list:
        for n, w, _ in items:
            print("%-40s %s" % (n, w))
        return 0
    root = tempfile.mkdtemp(prefix="pcmut.")
    try:
        d, _ = prepare("control", [], root)
        rc, first, out = run_suite(d, d)
        print("control run (unmutated copy): %s" % ("passed" if rc == 0 else "FAILED, the kill counts below mean nothing: %s" % first))
        if rc:
            print(out[-1500:])
            return 1
        res = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            for r in ex.map(lambda it: one(it, root), items):
                res.append(r)
                print("%-9s %-40s %s | first failing test: %s" % (r[2], r[0], r[1], r[3]), flush=True)
        killed = sum(1 for r in res if r[2] == "KILLED")
        surv = [r[0] for r in res if r[2] == "SURVIVED"]
        inval = [r[0] for r in res if r[2] == "INVALID"]
        print("mutants: %d, killed %d, survived %d%s, invalid %d%s" % (len(res), killed, len(surv), (" (%s)" % ", ".join(surv)) if surv else "", len(inval), (" (%s)" % ", ".join(inval)) if inval else ""))
        return 0 if not surv and not inval else 1
    finally:
        shutil.rmtree(root, True)


if __name__ == "__main__":
    sys.exit(main())
