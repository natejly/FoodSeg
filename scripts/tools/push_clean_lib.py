#!/usr/bin/env python3
"""Helpers for scripts/tools/push_clean.sh (standard library only; see docs/PUSH.md).

Sub-commands
  msgfilter                       stdin -> stdout: drop Claude attribution lines from a commit message
  scan   --git-dir D --base B --tip T --out FILE
                                  safety scan of every object the range B..T introduces (exit 0 clean, 2 blocker)
  verify --git-dir D --base B --old-tip T --new-tip N --map FILE [--prev-map FILE ...]
                                  compare the original range with the rewritten one, write the id map (exit 0 ok, 3 failure)

Credentials are never printed in full: file, line and the first 6 characters only. E-mail addresses are printed masked.
"""
import argparse
import collections
import math
import os
import re
import subprocess
import sys

# ----------------------------------------------------------------------------------------------------------------------
# attribution lines (commit messages)
# ----------------------------------------------------------------------------------------------------------------------
ATTR = re.compile(rb"^[ \t]*(?:co-authored-by:[ \t]*claude\b.*|co-authored-by:.*<[^>]*@anthropic\.com>.*|.*generated with[ \t]*\[?claude.*)$",
                  re.I)
# verification regex (broader than the filter on purpose: anything left that looks like attribution fails the run)
ATTR_LEFT = re.compile(rb"co-authored-by:[ \t]*claude|noreply@anthropic\.com|generated with[ \t]*\[?claude", re.I)


def filter_message(data: bytes) -> bytes:
    lines = data.split(b"\n")
    kept = [l for l in lines if not ATTR.match(l)]
    if len(kept) == len(lines):
        return data  # untouched message: identical bytes, identical commit id
    while kept and not kept[-1].strip():
        kept.pop()
    return (b"\n".join(kept) + b"\n") if kept else b""


def cmd_msgfilter(_args):
    sys.stdout.buffer.write(filter_message(sys.stdin.buffer.read()))
    return 0


# ----------------------------------------------------------------------------------------------------------------------
# git helpers
# ----------------------------------------------------------------------------------------------------------------------
def git(gitdir, *a, inp=None, check=True):
    r = subprocess.run(["git", "--git-dir", gitdir, *a], input=inp, capture_output=True)
    if check and r.returncode:
        raise SystemExit("git %s failed: %s" % (" ".join(a), r.stderr.decode(errors="replace")[:500]))
    return r.stdout


def batch_read(gitdir, shas):
    """yield (sha, type, data) for each sha via one cat-file --batch process."""
    p = subprocess.Popen(["git", "--git-dir", gitdir, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for sha in shas:
            p.stdin.write((sha + "\n").encode())
            p.stdin.flush()
            hdr = p.stdout.readline().split()
            if len(hdr) < 3:
                raise SystemExit("object %s not found" % sha)
            n = int(hdr[2])
            data = p.stdout.read(n)
            p.stdout.read(1)
            yield sha, hdr[1].decode(), data
    finally:
        p.stdin.close()
        p.wait()


# ----------------------------------------------------------------------------------------------------------------------
# scan
# ----------------------------------------------------------------------------------------------------------------------
STRONG = {
    "hf_token": re.compile(rb"hf_[A-Za-z0-9]{30,}"),
    "openai_or_anthropic_sk": re.compile(rb"\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}"),
    "google_AIza": re.compile(rb"AIza[0-9A-Za-z_\-]{30,}"),
    "github_token": re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}"),
    "aws_access_key": re.compile(rb"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "aws_secret": re.compile(rb"aws_secret_access_key\s*[:=]\s*\S{20,}", re.I),
    "private_key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "slack_token": re.compile(rb"\bxox[baprs]-[A-Za-z0-9\-]{10,}"),
    "bearer_token": re.compile(rb"[Bb]earer[ \t]+[A-Za-z0-9_\-\.=]{24,}"),
    "cookie_header": re.compile(rb"(?i)\b(?:set-)?cookie[ \t]*:[ \t]*[A-Za-z0-9_\-]+=[A-Za-z0-9%_\-\.]{16,}"),
}
GENERIC_QUOTED = re.compile(
    rb"""(?i)[A-Z0-9_]*(api[_\-]?key|secret|token|passw(?:or)?d|passwd|credential)[A-Z0-9_]*["']?[ \t]*[:=][ \t]*["']([A-Za-z0-9_\-\./+=!@#$%^&*]{12,})["']""")
GENERIC_BARE = re.compile(
    rb"""(?i)[A-Z0-9_]*(api[_\-]?key|secret|token|passw(?:or)?d|passwd|credential)[A-Z0-9_]*[ \t]*=[ \t]*([A-Za-z0-9_\-\./+=]{12,})\b""")
PLACEHOLDER = re.compile(rb"(?i)fake|dummy|example|placeholder|xxxx|your[_\-]|changeme|sample|<|\$|\{|redacted|environ|getenv|none|null|true|false")
PLACEHOLDER_STRICT = re.compile(rb"(?i)fake|dummy|example|placeholder|xxxx|redacted")
EMAIL = re.compile(rb"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
IPV4 = re.compile(rb"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")
HOMEUSER = re.compile(rb"(?:/home|/Users)/([A-Za-z0-9_\.\-]{2,32})")
ACCT = re.compile(rb"/(?:nfs|gpfs|vast|scratch|project)/(?:[a-z]+/)?(?:scratch|project|home)/([A-Za-z0-9_\-]+)(?:/([A-Za-z0-9_\-]+))?")
PHONE = re.compile(rb"(?<![\d.\-])(?:\+?1[\-. ])?\(?[2-9]\d{2}\)?[\-. ]\d{3}[\-. ]\d{4}(?![\d])")

OK_EMAIL = re.compile(rb"(?i)@users\.noreply\.github\.com$|^noreply@(?:anthropic|github)\.com$")
VENDOR_PATH = re.compile(r"(^|/)(_vendor|vendor|third_party|licen[cs]es?|LICEN[CS]E[^/]*|NOTICE[^/]*|CITATION[^/]*|[^/]*\.bib)(/|$)", re.I)
FORBIDDEN_PATH = re.compile(
    r"(^|/)(\.env[^/]*|id_(rsa|dsa|ecdsa|ed25519)[^/]*|[^/]*\.(pem|key|p12|pfx|jks)|\.netrc|\.pypirc|\.npmrc|known_hosts|authorized_keys|"
    r"\.DS_Store|[^/]*\.pyc|[^/]*\.swp|graphify-out|\.venv|venv|__pycache__|\.pytest_cache|\.mypy_cache|node_modules|\.ipynb_checkpoints|"
    r"\.claude|DerivedData|Pods)(/|$)")
MADIMA_PATH = re.compile(r"madima|realval", re.I)
MADIMA_DATA_EXT = re.compile(r"\.(obj|mtl|npy|npz|xlsx|rcm|exr|tif|tiff|bin|pkl|zip|tar|tgz)$", re.I)
IMAGE_EXT = re.compile(r"\.(png|jpe?g|bmp|gif|webp|heic)$", re.I)
MESH_EXT = re.compile(r"\.(obj|glb|gltf|ply|stl|fbx|mtl|usd[a-z]?|dae|blend)$", re.I)
BINARY_DATA_EXT = re.compile(r"\.(npy|npz|exr|hdr|zip|tar|tgz|gz|pkl|pt|pth|ckpt|safetensors|onnx|mp4|mov|heic|xlsx)$", re.I)
SIZE_BLOCK = 50 * 1024 * 1024
SIZE_LIST = 10 * 1024 * 1024
MESH_BLOCK_COUNT = 3


def entropy(b: bytes) -> float:
    c = collections.Counter(b)
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def mask(b: bytes, n=6) -> str:
    s = b.decode("latin1")
    return "%s...(%d chars)" % (s[:n], len(s))


def mask_email(b: bytes) -> str:
    u, d = b.decode("latin1").split("@", 1)
    return u[:2] + "***@" + d


def cmd_scan(a):
    gd, base, tip = a.git_dir, a.base, a.tip
    owner_emails = [e.strip().lower().encode() for e in os.environ.get("PUSH_CLEAN_OWNER_EMAILS", "REDACTED").split(",") if e.strip()]
    allow_email_re = re.compile(os.environ.get("PUSH_CLEAN_ALLOW_EMAIL_RE", "^$").encode())
    blockers, warns, info = [], [], []

    # objects introduced by the range
    lst = git(gd, "rev-list", "--objects", "%s..%s" % (base, tip)).decode("utf-8", "replace").splitlines()
    paths = {}
    for l in lst:
        sha, _, p = l.partition(" ")
        if p:
            paths.setdefault(sha, []).append(p)
    types = git(gd, "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize)", inp="\n".join(paths).encode()).decode().splitlines()
    blobs = [(t.split()[1], int(t.split()[2])) for t in types if t.startswith("blob ")]
    base_blobs = set(l.split()[2] for l in git(gd, "ls-tree", "-r", base).decode().splitlines())
    ncommits = len(git(gd, "rev-list", "%s..%s" % (base, tip)).split())
    info.append("range %s..%s: %d commits, %d blobs (%.1f MB uncompressed)" % (base[:8], tip[:8], ncommits, len(blobs), sum(s for _, s in blobs) / 1e6))

    # path / size rules
    mesh_new, bin_new, madima_img = [], [], []
    for sha, size in blobs:
        for p in paths[sha][:1]:
            if FORBIDDEN_PATH.search(p):
                blockers.append("forbidden path in range: %s" % p)
            if MADIMA_PATH.search(p):
                if MADIMA_DATA_EXT.search(p):
                    blockers.append("Madima23-looking data file: %s" % p)
                elif IMAGE_EXT.search(p) and not re.search(r"(^|/)(plots|figures|figs)/", p):
                    blockers.append("image under a madima/realval path (not plots/ or figures/): %s" % p)
                elif IMAGE_EXT.search(p):
                    madima_img.append(p)
            if MESH_EXT.search(p) and sha not in base_blobs:
                mesh_new.append(p)
            if BINARY_DATA_EXT.search(p) and sha not in base_blobs:
                bin_new.append("%s (%.2f MB)" % (p, size / 1e6))
        if size > SIZE_BLOCK:
            blockers.append("blob over 50 MB: %s (%.1f MB)" % (paths[sha][0], size / 1e6))
        elif size > SIZE_LIST:
            warns.append("blob over 10 MB: %s (%.1f MB, blob %s)" % (paths[sha][0], size / 1e6, sha[:10]))
    if len(mesh_new) > MESH_BLOCK_COUNT:
        blockers.append("%d mesh/3D files not already public (limit %d), e.g. %s" % (len(mesh_new), MESH_BLOCK_COUNT, ", ".join(mesh_new[:3])))
    elif mesh_new:
        warns.append("mesh/3D files added: %s" % ", ".join(mesh_new))
    if bin_new:
        warns.append("binary/data archives added (review licence): %d, e.g. %s" % (len(bin_new), "; ".join(bin_new[:5])))
    if madima_img:
        warns.append("derived images under madima paths (plots/figures): %s" % ", ".join(madima_img))

    # content rules
    emails = collections.defaultdict(collections.Counter)
    ips = collections.defaultdict(collections.Counter)
    homes = collections.defaultdict(collections.Counter)
    accts = collections.defaultdict(collections.Counter)
    phones = collections.defaultdict(collections.Counter)
    nweak = 0
    for sha, typ, data in batch_read(gd, [s for s, _ in blobs]):
        path = paths[sha][0]
        binary = b"\0" in data[:8000]
        for name, rx in STRONG.items():
            if binary and name in ("bearer_token", "cookie_header"):
                continue
            for m in rx.finditer(data):
                val = m.group(0)
                ln = data.count(b"\n", 0, m.start()) + 1
                if name == "openai_or_anthropic_sk" and PLACEHOLDER_STRICT.search(val):
                    warns.append("fake-looking key (test fixture?): %s:%d %s" % (path, ln, mask(val)))
                else:
                    blockers.append("possible credential [%s]: %s:%d first 6 chars %r" % (name, path, ln, val[:6].decode("latin1")))
        if binary:
            continue
        for m in GENERIC_QUOTED.finditer(data):
            val = m.group(2)
            ln = data.count(b"\n", 0, m.start()) + 1
            if PLACEHOLDER.search(val) or entropy(val) < 3.0:
                nweak += 1
            else:
                blockers.append("literal secret-like assignment: %s:%d name=%s value first 6 chars %r" % (path, ln, m.group(1).decode("latin1"), val[:6].decode("latin1")))
        for m in GENERIC_BARE.finditer(data):
            val = m.group(2)
            if not PLACEHOLDER.search(val) and entropy(val) >= 3.5 and not re.search(rb"[(/.]", val):
                ln = data.count(b"\n", 0, m.start()) + 1
                warns.append("unquoted secret-like assignment: %s:%d name=%s value first 6 chars %r" % (path, ln, m.group(1).decode("latin1"), val[:6].decode("latin1")))
        for m in EMAIL.finditer(data):
            emails[m.group(0)][path] += 1
        for m in IPV4.finditer(data):
            ips[m.group(0).decode()][path] += 1
        for m in HOMEUSER.finditer(data):
            homes[m.group(0).decode("latin1")][path] += 1
        for m in ACCT.finditer(data):
            accts[m.group(0).decode("latin1")][path] += 1
        for m in PHONE.finditer(data):
            phones[mask(m.group(0), 4)][path] += 1
    if nweak:
        info.append("%d generic quoted assignments with placeholder / low-entropy values ignored" % nweak)

    for em, c in emails.items():
        low = em.lower()
        if OK_EMAIL.search(low) or allow_email_re.search(low):
            continue
        real_paths = [p for p in c if not VENDOR_PATH.search(p)]
        if any(low == o for o in owner_emails):
            blockers.append("owner's personal e-mail address in %s" % ", ".join(sorted(c)[:3]))
        elif real_paths:
            blockers.append("e-mail address %s outside vendor/licence paths: %s (set PUSH_CLEAN_ALLOW_EMAIL_RE to allow)" % (mask_email(em), ", ".join(sorted(real_paths)[:3])))
        else:
            info.append("third-party e-mail in vendor/licence file: %s (%s)" % (mask_email(em), ", ".join(sorted(c)[:2])))

    # commit metadata and messages
    fmt = "%H%x09%an%x09%ae%x09%cn%x09%ce"
    for l in git(gd, "log", "--format=" + fmt, "%s..%s" % (base, tip)).decode("utf-8", "replace").splitlines():
        h, an, ae, cn, ce = l.split("\t")
        for e in (ae, ce):
            if not re.search(r"@users\.noreply\.github\.com$", e):
                blockers.append("commit %s uses a non-noreply identity: %s" % (h[:8], mask_email(e.encode())))
    msgs = git(gd, "log", "--format=%B", "%s..%s" % (base, tip))
    for name, rx in STRONG.items():
        for m in rx.finditer(msgs):
            blockers.append("possible credential in a commit message [%s] first 6 chars %r" % (name, m.group(0)[:6].decode("latin1")))
    for em in set(EMAIL.findall(msgs)):
        if not OK_EMAIL.search(em.lower()):
            blockers.append("e-mail address in a commit message: %s" % mask_email(em))

    # non-blocking inventory, with "already public in the base tree?" for each distinct string
    def present(s: str) -> str:
        r = subprocess.run(["git", "--git-dir", gd, "grep", "-q", "-I", "-F", "--", s, base], capture_output=True)
        return "already in %s tree" % base[:8] if r.returncode == 0 else "NOT in base tree (new)"

    inv = []
    for title, d in (("ip addresses", ips), ("home directories", homes), ("cluster account paths", accts), ("phone numbers", phones)):
        for k, c in sorted(d.items(), key=lambda kv: -sum(kv[1].values())):
            where = ", ".join("%s(%d)" % (p, n) for p, n in c.most_common(2))
            inv.append("%s: %s  x%d in %d files; %s; e.g. %s" % (title, k if title != "phone numbers" else k, sum(c.values()), len(c),
                                                                  present(k) if title != "phone numbers" else "n/a", where))
    # net id: component after the project directory
    out = []
    out.append("# push_clean scan: %s..%s" % (base, tip))
    out.append("")
    out.append("## BLOCKERS (%d)" % len(blockers))
    out += ["- " + b for b in blockers] or ["- none"]
    out.append("")
    out.append("## Warnings (%d)" % len(warns))
    out += ["- " + w for w in warns] or ["- none"]
    out.append("")
    out.append("## Info")
    out += ["- " + i for i in info]
    out.append("")
    out.append("## Identifiers present in added content (non-blocking)")
    out += ["- " + i for i in inv] or ["- none"]
    open(a.out, "w").write("\n".join(out) + "\n")
    print("scan: %d blockers, %d warnings; report %s" % (len(blockers), len(warns), a.out))
    for b in blockers[:20]:
        print("  BLOCKER: " + b)
    return 2 if blockers else 0


# ----------------------------------------------------------------------------------------------------------------------
# verify
# ----------------------------------------------------------------------------------------------------------------------
def parse_commit(data: bytes):
    head, _, msg = data.partition(b"\n\n")
    hdr = collections.OrderedDict()
    cur = None
    for l in head.split(b"\n"):
        if l.startswith(b" ") and cur is not None:
            hdr[cur][-1] += b"\n" + l[1:]
        else:
            k, _, v = l.partition(b" ")
            cur = k
            hdr.setdefault(k, []).append(v)
    return hdr, msg


def cmd_verify(a):
    gd, base = a.git_dir, a.base
    fails = []

    def rl(tip):
        return git(gd, "rev-list", "--reverse", "--topo-order", "%s..%s" % (base, tip)).decode().split()

    old, new = rl(a.old_tip), rl(a.new_tip)
    print("commits: old %d, new %d" % (len(old), len(new)))
    if len(old) != len(new):
        fails.append("commit count differs: %d vs %d" % (len(old), len(new)))
    if git(gd, "rev-parse", a.old_tip + "^{tree}").strip() != git(gd, "rev-parse", a.new_tip + "^{tree}").strip():
        fails.append("tip tree differs")
    else:
        print("tip tree equal: %s" % git(gd, "rev-parse", a.new_tip + "^{tree}").decode().strip())
    mb_old = git(gd, "merge-base", base, a.old_tip).decode().strip()
    mb_new = git(gd, "merge-base", base, a.new_tip).decode().strip()
    if mb_old != mb_new:
        fails.append("merge base differs: %s vs %s" % (mb_old, mb_new))
    else:
        print("merge base unchanged: %s" % mb_old)
    if len(old) == len(new):
        og = dict((s, parse_commit(d)) for s, _, d in batch_read(gd, old))
        ng = dict((s, parse_commit(d)) for s, _, d in batch_read(gd, new))
        changed = 0
        removed_lines = 0
        dropped_hdr = set()
        left = 0
        prev_old, prev_new = mb_old, mb_new
        for o, n in zip(old, new):
            (oh, om), (nh, nm) = og[o], ng[n]
            if len(oh[b"parent"]) != 1 or len(nh.get(b"parent", [])) != 1:
                fails.append("merge or root commit in range at %s (not supported)" % o[:8])
                break
            if oh[b"parent"][0].decode() != prev_old or nh[b"parent"][0].decode() != prev_new:
                fails.append("parent chain differs at %s" % o[:8])
            for k in (b"tree", b"author", b"committer", b"encoding"):
                if oh.get(k) != nh.get(k):
                    fails.append("header %s differs at %s -> %s" % (k.decode(), o[:8], n[:8]))
            if set(nh) - set(oh) - {b"parent"}:
                fails.append("unexpected extra header in %s" % n[:8])
            if set(oh) - set(nh):
                dropped_hdr.update(set(oh) - set(nh))
            if nm != filter_message(om):
                fails.append("message of %s is not exactly the filtered original" % n[:8])
            if om != nm:
                changed += 1
                removed_lines += len([l for l in om.split(b"\n") if ATTR.match(l)])
            if ATTR_LEFT.search(nm):
                left += 1
                fails.append("attribution text left in %s" % n[:8])
            prev_old, prev_new = o, n
        if prev_old != a.old_tip and not fails:
            fails.append("old chain does not end at the old tip")
        if prev_new != a.new_tip and not fails:
            fails.append("new chain does not end at the new tip")
        if dropped_hdr:
            print("note: headers dropped by the rewrite (e.g. signatures): %s" % sorted(h.decode() for h in dropped_hdr))
        print("messages changed: %d commits, %d attribution lines removed, %d commits still with attribution text" % (changed, removed_lines, left))
        # global check over the whole range
        allmsg = git(gd, "log", "--format=%B", "%s..%s" % (base, a.new_tip))
        nleft = len(ATTR_LEFT.findall(allmsg))
        print("attribution matches in %s..newtip messages: %d" % (base[:8], nleft))
        if nleft:
            fails.append("%d attribution matches remain" % nleft)
        # identity / dates in the log, in order (belt and braces on top of the header comparison)
        f = "%an %ae %at %cn %ce %ct %T"
        lo = git(gd, "log", "--reverse", "--topo-order", "--format=" + f, "%s..%s" % (base, a.old_tip))
        ln = git(gd, "log", "--reverse", "--topo-order", "--format=" + f, "%s..%s" % (base, a.new_tip))
        if lo != ln:
            fails.append("author/committer/date/tree log differs")
        else:
            print("author, committer, dates, trees identical in all %d commits" % len(old))
        # reproducibility against earlier maps
        for pm in a.prev_map or []:
            prev = {}
            for l in open(pm):
                if l.startswith("#") or l.startswith("local_commit") or not l.strip():
                    continue
                x, y = l.split()[:2]
                prev[x] = y
            now = dict(zip(old, new))
            bad = [x for x in prev if x in now and now[x] != prev[x]]
            same = sum(1 for x in prev if x in now and now[x] == prev[x])
            print("reproducibility vs %s: %d earlier ids reproduced, %d differ, %d no longer in range" % (os.path.basename(pm), same, len(bad), sum(1 for x in prev if x not in now)))
            if bad:
                fails.append("rewrite is not reproducible: %d earlier mappings changed (e.g. %s)" % (len(bad), bad[0][:8]))
        if not fails and a.map:
            with open(a.map, "w") as fh:
                fh.write("local_commit\tpublic_commit\n")
                for o, n in zip(old, new):
                    fh.write("%s\t%s\n" % (o, n))
            print("map written: %s (%d rows)" % (a.map, len(old)))
    for f in fails:
        print("VERIFY FAIL: " + f)
    return 3 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("msgfilter")
    s = sp.add_parser("scan")
    s.add_argument("--git-dir", required=True)
    s.add_argument("--base", required=True)
    s.add_argument("--tip", required=True)
    s.add_argument("--out", required=True)
    v = sp.add_parser("verify")
    v.add_argument("--git-dir", required=True)
    v.add_argument("--base", required=True)
    v.add_argument("--old-tip", required=True)
    v.add_argument("--new-tip", required=True)
    v.add_argument("--map")
    v.add_argument("--prev-map", action="append")
    a = ap.parse_args()
    return {"msgfilter": cmd_msgfilter, "scan": cmd_scan, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
